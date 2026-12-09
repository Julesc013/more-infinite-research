"""Owned Linux Library session affinity audit; no unrelated process is modified."""
import argparse
import hashlib
import json
import os
import re
from pathlib import Path
from stat import S_ISREG
import time

ROLES = {"server": (1, 5), "client-en": (2, 6), "client-de": (3, 7)}
UPDATE_POOL = {"server": 1, "client-en": 10, "client-de": 10}
CLIENT_NAMES = {"client-en": b"MIR5English", "client-de": b"MIR5Deutsch"}
CLIENT_RENDERER = {"client-en": 0, "client-de": 4}
FIXED_FIRST_OPEN = b"[MIR5_LIBRARY_FIXED_FIRST_OPEN_TICK] "
PROC = Path("/proc")
MARK = b"[MIR5_LIBRARY_PROFILE] "
JOIN = b"[MIR5_LIBRARY_PAIRED_BROWSER_JOIN] "
STAGE = re.compile(rb'\[MIR5_LIBRARY_PAIRED_BROWSER\] [^\r\n]*"stage"\s*:\s*"(restart-ready|completed)"')
INVOCATION = re.compile(rb'(?m)^[ \t]*[0-9]+\.[0-9]+ [0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}; Factorio 2\.0\.77 \(build ')


def invocation_body(log_bytes, ordinal):
    """No-log-rotation retains earlier processes; bind markers to this process.

    A newly observed restart PID can precede its header. Earlier join/profile
    lines do not make that new process measured or already joined.
    """
    starts = list(INVOCATION.finditer(log_bytes))
    if len(starts) < ordinal:
        return b""
    if len(starts) != ordinal:
        raise RuntimeError("unexpected additional native log invocation")
    return log_bytes[starts[-1].start():]


def sealed_invocation(log_bytes, ordinal):
    starts = list(INVOCATION.finditer(log_bytes))
    if len(starts) != 2 or ordinal not in (1, 2):
        raise RuntimeError("retained native invocation closure differs")
    return log_bytes[starts[ordinal - 1].start():starts[ordinal].start() if ordinal < 2 else len(log_bytes)]


def joined_role(role, own_body, server_body):
    if role == "server":
        return JOIN in own_body
    return re.search(re.escape(JOIN + CLIENT_NAMES[role]) + rb" [0-9]+(?:\r?\n|$)", server_body) is not None


def fixed_first_open(body, phase):
    """The recovered fixed tick marker is before the first actual action."""
    count = body.count(FIXED_FIRST_OPEN)
    if not count:
        return False
    ticks = re.findall(re.escape(FIXED_FIRST_OPEN) + rb"([0-9]+)(?:\r?\n|$)", body)
    if phase != "initial" or count != 1 or ticks != [b"6000"]:
        raise RuntimeError("fixed first-open tick identity differs")
    return True


def marker_gate(row, own_body, server_body, prior):
    observed = own_body.count(MARK)
    fixed = fixed_first_open(own_body, row["phase"]) if prior else False
    server_fixed = fixed_first_open(server_body, row["phase"]) if prior else False
    if prior and observed and row["phase"] == "initial" and not fixed:
        raise RuntimeError("initial profile marker without fixed first-open tick")
    if (fixed or server_fixed) and row["last"] is None:
        raise RuntimeError("fixed first-open marker preceded peer placement")
    return observed, fixed, server_fixed, observed > 0 or row["markers"] > 0 or fixed or server_fixed


def require_live_bracket(previous, current, label):
    if previous is None or current["time_ns"] <= previous["time_ns"] or current["time_ns"] - previous["time_ns"] > 1_000_000_000:
        raise RuntimeError(f"{label} lacks one timely complete live placement bracket")


def allocator_file(path, digest, size):
    """Bind the actual ordinary allocator body, not just its loader name."""
    if not (path.is_absolute() and path.resolve(strict=True) == path):
        raise RuntimeError("allocator path identity differs")
    before = path.lstat()
    with path.open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest().upper()
    after = path.lstat()
    fields = ("st_dev", "st_ino", "st_size", "st_mtime_ns", "st_ctime_ns")
    if (not S_ISREG(before.st_mode) or before.st_size != size or actual != digest or
            any(getattr(before, field) != getattr(after, field) for field in fields)):
        raise RuntimeError("allocator body identity differs")
    return {"path": str(path), "sha256": actual, "bytes": size,
            "device": [os.major(before.st_dev), os.minor(before.st_dev)], "inode": before.st_ino}


def allocator_maps(body, binding, role, scope="server-only"):
    """Check exact file-backed mappings for each real measured actor."""
    if scope not in ("server-only", "all-six") or role not in ROLES:
        raise RuntimeError("allocator mapping scope differs")
    if not body:
        raise ProcessLookupError("owned process mappings disappeared")
    found = []
    for line in body.splitlines():
        parts = line.split(None, 5)
        if len(parts) != 6:
            continue
        address, perms, offset, device, inode, path = parts
        device = [int(value, 16) for value in device.split(":")]
        inode = int(inode)
        same_file = device == binding["device"] and inode == binding["inode"]
        jemalloc = Path(path.removesuffix(" (deleted)")).name.startswith("libjemalloc.so")
        if same_file or jemalloc:
            if path != binding["path"] or not same_file:
                raise RuntimeError("unadmitted allocator mapping")
            found.append({"address": address, "perms": perms, "offset": offset,
                          "device": device, "inode": inode, "path": path})
    if role == "server" or scope == "all-six":
        if not found or not any("x" in item["perms"] for item in found):
            raise RuntimeError(f"{role} is missing the pinned executable allocator mapping")
    elif found:
        raise RuntimeError("stock client has the server allocator mapped")
    return found


def stat(pid):
    raw = (PROC / str(pid) / "stat").read_text()
    fields = raw[raw.rindex(")") + 2:].split()
    return int(fields[1]), int(fields[19])


def owned(pid, owner, started):
    while pid > 1:
        if pid == owner:
            return stat(pid)[1] == started
        parent, _ = stat(pid)
        if parent == pid:
            break
        pid = parent
    return False


def thread_names(tasks):
    names = {}
    for thread in tasks.iterdir():
        try:
            names[int(thread.name)] = (thread / "comm").read_text().strip()
        except (FileNotFoundError, ProcessLookupError):
            if thread.exists():
                raise
    return names


def diagnostic(pid):
    # Bounded, raw pre-mutation identity and affinity observations for the
    # unscored warmup. Never substitute diagnostics for a measured bracket.
    tasks = PROC / str(pid) / "task"
    rows = {}
    for tid, name in thread_names(tasks).items():
        task = tasks / str(tid)
        try:
            raw = (task / "stat").read_text()
            started = int(raw[raw.rindex(")") + 2:].split()[19])
            status = (task / "status").read_text().splitlines()
            allowed = next(line.split(":", 1)[1].strip() for line in status if line.startswith("Cpus_allowed_list:"))
            rows[str(tid)] = {"name": name, "start_ticks": started, "cpus_allowed_list": allowed,
                              "schedstat": (task / "schedstat").read_text().split()}
        except (FileNotFoundError, ProcessLookupError):
            if task.exists():
                raise
    return rows


def snapshot(pid, pair, joined, strict, expected_updates=1, startup_cpus=None, *, server_main=False,
             placement_mode="main-and-pool", renderer_cpu=None):
    """Bind all live owned threads and require a complete stable readback.

    Graphical workers may disappear during the enumeration. Retry a bounded
    observation only for a confirmed exited TID or changed live set; never
    repair a conflicting mask once profiling has started.
    """
    tasks = PROC / str(pid) / "task"
    for _ in range(4):
        names = thread_names(tasks)
        updates = [tid for tid, name in names.items() if name == "GameUpdate"]
        prior = placement_mode == "prior-rank1"
        if placement_mode not in ("main-and-pool", "prior-rank1"):
            raise RuntimeError("placement mode differs")
        main_valid = not (server_main or prior) or names.get(pid) == "factorio" and pid not in updates
        renderers = [tid for tid, name in names.items() if name.startswith("llvmpipe-")]
        declared_renderer = next((cpu for role, cpu in CLIENT_RENDERER.items() if pair == ROLES[role]), None)
        renderer_valid = not prior or server_main or (len(renderers) == 1 and declared_renderer is not None and renderer_cpu == declared_renderer)
        isolated = joined and len(updates) == expected_updates and main_valid and renderer_valid
        if strict and not main_valid:
            raise RuntimeError(f"{'server' if server_main else 'client'} main TID=PID identity differs during measured phase")
        if strict and not renderer_valid:
            raise RuntimeError("client renderer identity differs during measured phase")
        if strict and not isolated:
            raise RuntimeError(f"GameUpdate pool identity differs during measured phase: count={len(updates)}, expected={expected_updates}, joined={joined}")
        update_tids = (pid,) if server_main else ((min(updates),) if prior and isolated else updates)
        masks = {}
        for tid, name in names.items():
            try:
                if prior and server_main:
                    # The retained successful method starts the server on its
                    # entire physical pair. Do not collapse it onto one CPU.
                    expected = set(pair)
                elif prior and not isolated:
                    expected = set(startup_cpus or range(8))
                elif prior and tid in renderers:
                    expected = {renderer_cpu}
                else:
                    expected = {pair[0] if tid in update_tids else pair[1]} if isolated else set(pair if joined or startup_cpus is None else startup_cpus)
                actual = os.sched_getaffinity(tid)
                if actual != expected:
                    if strict:
                        raise RuntimeError(f"measured thread affinity changed: {tid} {name} expected={sorted(expected)} actual={sorted(actual)}")
                    if prior and (server_main or not isolated):
                        raise RuntimeError(f"pre-exec actor affinity differs: {tid} {name} expected={sorted(expected)} actual={sorted(actual)}")
                    os.sched_setaffinity(tid, expected)
                actual = os.sched_getaffinity(tid)
                if actual != expected:
                    raise RuntimeError(f"thread affinity readback differs: {tid} {name}")
                masks[str(tid)] = {"name": name, "mask": sorted(actual)}
            except (FileNotFoundError, ProcessLookupError):
                if (tasks / str(tid)).exists():
                    raise
        current = thread_names(tasks)
        if current == names and set(masks) == {str(tid) for tid in current}:
            return isolated, masks
    raise ProcessLookupError("thread set changed during four bounded readbacks")


def scheduler_thread(pid, tid, name, mask, expected_started=None):
    task = PROC / str(pid) / "task" / str(tid)
    raw = (task / "stat").read_text()
    if not raw.startswith(f"{tid} ("):
        raise RuntimeError("scheduler TID identity differs")
    actual_started = int(raw[raw.rindex(")") + 2:].split()[19])
    counters = (task / "schedstat").read_text().split()
    if len(counters) != 3 or any(not value.isascii() or not value.isdecimal() for value in counters):
        raise RuntimeError("scheduler counters differ")
    if (task / "comm").read_text().strip() != name or expected_started is not None and actual_started != expected_started:
        raise RuntimeError("scheduler thread identity changed")
    if os.sched_getaffinity(tid) != set(mask):
        raise RuntimeError("scheduler thread affinity changed")
    return {"tid": tid, "name": name, "start_ticks": actual_started, "schedstat": counters}


def server_scheduler_snapshot(pid, started, masks, *, server_pair=False):
    """Capture live main/worker identities and scheduler counters separately."""
    workers = [int(tid) for tid, row in masks.items() if row["name"] == "GameUpdate"]
    main_mask = list(ROLES["server"]) if server_pair else [ROLES["server"][0]]
    worker_mask = list(ROLES["server"]) if server_pair else [ROLES["server"][1]]
    if (len(workers) != 1 or workers[0] == pid or
            masks.get(str(pid)) != {"name": "factorio", "mask": main_mask}):
        raise RuntimeError("server main or named worker identity differs")
    if masks[str(workers[0])]["mask"] != worker_mask:
        raise RuntimeError("server named worker affinity differs")
    main = scheduler_thread(pid, pid, "factorio", main_mask, started)
    worker = scheduler_thread(pid, workers[0], "GameUpdate", worker_mask)
    return {"server_main": main, "server_named_worker": worker,
            "scheduler": {str(pid): main["schedstat"]}}


def client_rank1_snapshot(pid, started, masks, role):
    """Bind the selected rank, native renderer and leader to their live TIDs."""
    updates = sorted(int(tid) for tid, row in masks.items() if row["name"] == "GameUpdate")
    renderers = [int(tid) for tid, row in masks.items() if row["name"].startswith("llvmpipe-")]
    pair = ROLES[role]
    if len(updates) != 10 or len(renderers) != 1 or pid in updates:
        raise RuntimeError("prior client rank1 or renderer roster differs")
    rank1, renderer = updates[0], renderers[0]
    expected = {str(tid): {
        "name": row["name"],
        "mask": [pair[0] if int(tid) == rank1 else CLIENT_RENDERER[role] if int(tid) == renderer else pair[1]],
    } for tid, row in masks.items()}
    if masks != expected or masks.get(str(pid)) != {"name": "factorio", "mask": [pair[1]]}:
        raise RuntimeError("prior client role mask differs")
    return {
        "client_rank1": scheduler_thread(pid, rank1, "GameUpdate", [pair[0]]),
        "client_renderer": scheduler_thread(pid, renderer, masks[str(renderer)]["name"], [CLIENT_RENDERER[role]]),
        "client_leader": scheduler_thread(pid, pid, "factorio", [pair[1]], started),
    }


def record_prior_auxiliary_lifecycle(row, pre, post, *, marker):
    """Only the observed short-lived helpers may change across complete readbacks."""
    before, after = pre["threads"], post["threads"]
    if any(before[tid] != after[tid] for tid in before.keys() & after.keys()):
        raise RuntimeError("prior common thread identity or masks changed")
    removed = {tid: before[tid] for tid in before.keys() - after.keys()}
    added = {tid: after[tid] for tid in after.keys() - before.keys()}
    if not removed and not added:
        return
    # A complete live bracket can straddle an asynchronous screenshot
    # worker's retirement. Admit only the known correctly placed helper
    # classes. Both endpoints keep complete thread facts and the caller
    # still verifies critical identities/counters without post-marker repair.
    role = row["role"]
    approved = {"name": "factorio", "mask": list(ROLES["server"])} if role == "server" else {
        "name": "SpriteSaver", "mask": [ROLES[role][1]]}
    if any(tid == str(row["pid"]) or fact != approved
           for changes in (removed, added) for tid, fact in changes.items()):
        raise RuntimeError("prior unadmitted auxiliary thread lifecycle changed")
    events = row["auxiliary_lifecycle"]
    if len(events) >= 16:
        raise RuntimeError("prior auxiliary lifecycle observation bound exceeded")
    if pre["time_ns"] >= post["time_ns"]:
        raise RuntimeError("prior auxiliary lifecycle observation clock differs")
    events.append({"pre_time_ns": pre["time_ns"], "post_time_ns": post["time_ns"], "marker": bool(marker),
                   "removed": dict(sorted(removed.items())), "added": dict(sorted(added.items()))})


def assert_prior_client_continuity(pre, post):
    # The known auxiliary lifecycle check separately binds all common masks
    # and forbids changes to the complete ten-member GameUpdate roster.
    # The selected rank/renderer/leader additionally bind their birth ticks.
    for field in ("client_rank1", "client_renderer", "client_leader"):
        before, after = pre[field], post[field]
        keys = ("tid", "name", "start_ticks")
        if any(before[key] != after[key] for key in keys):
            raise RuntimeError("prior client selected thread identity changed")
        if any(int(a) < int(b) for b, a in zip(before["schedstat"], after["schedstat"])):
            raise RuntimeError("prior client scheduler counters moved backwards")


def assert_server_scheduler_progress(pre, post, pid, started, *, marker):
    """A real measured marker must bracket advancing main CPU runtime."""
    if pre["time_ns"] >= post["time_ns"]:
        raise RuntimeError("server scheduler observation clock differs")
    for field, name in (("server_main", "factorio"), ("server_named_worker", "GameUpdate")):
        first, last = pre[field], post[field]
        identity = (first["tid"], first["name"], first["start_ticks"])
        if identity != (last["tid"], last["name"], last["start_ticks"]) or identity[1] != name:
            raise RuntimeError("server scheduler thread identity changed across observation")
        if field == "server_main" and identity != (pid, name, started):
            raise RuntimeError("server scheduler main TID=PID identity differs")
        if field == "server_named_worker" and identity[0] == pid:
            raise RuntimeError("server named worker is not a separate thread")
        before, after = [int(value) for value in first["schedstat"]], [int(value) for value in last["schedstat"]]
        if len(before) != 3 or len(after) != 3 or any(a < b for b, a in zip(before, after)):
            raise RuntimeError("server scheduler counters moved backwards")
        if marker and field == "server_main" and after[0] <= before[0]:
            raise RuntimeError("measured server marker lacks advancing main runtime")


def monitor(args):
    owner_start = stat(args.owner)[1]
    session = args.session.resolve()
    engine = args.engine.resolve(strict=True)
    if os.sched_getaffinity(0) != {0, 4}:
        raise RuntimeError("controller CPU placement differs")
    prior = args.placement_mode == "prior-rank1"
    allocator = None
    pins = (args.server_allocator, args.allocator_sha256, args.allocator_bytes)
    if args.allocator_scope == "all-six" and not all(value is not None for value in pins):
        raise RuntimeError("all-six allocator requires the exact pinned file")
    if any(value is not None for value in pins):
        if not all(value is not None for value in pins):
            raise RuntimeError("incomplete server allocator pin")
        allocator = allocator_file(*pins)
    for a, b in ROLES.values():
        core = Path(f"/sys/devices/system/cpu/cpu{a}/topology/thread_siblings_list")
        if set(core.read_text().strip().split(",")) != {str(a), str(b)}:
            raise RuntimeError("physical core topology differs")
    rows, errors = {}, set()
    boot_epoch = time.time() - float((PROC / "uptime").read_text().split()[0])
    hz = os.sysconf("SC_CLK_TCK")
    args.ready.touch(exist_ok=False)
    while not args.stop.exists():
        if stat(args.owner)[1] != owner_start:
            raise RuntimeError("controller identity changed")
        for child in PROC.iterdir():
            if not child.name.isdecimal():
                continue
            pid = int(child.name)
            row = None
            try:
                if child.joinpath("exe").resolve(strict=True) != engine or not owned(pid, args.owner, owner_start):
                    continue
                argv = child.joinpath("cmdline").read_bytes().split(b"\0")
                if b"--config" not in argv:
                    continue
                config = Path(os.fsdecode(argv[argv.index(b"--config") + 1]))
                role = config.stem
                if config.parent != session or role not in ROLES:
                    continue
                if (role == "server" and b"--start-server" not in argv or
                        role != "server" and b"--mp-connect" not in argv):
                    raise RuntimeError("owned actor command differs")
                identity = (pid, stat(pid)[1])
                if identity not in rows:
                    ordinal = 1 + sum(row["role"] == role for row in rows.values())
                    rows[identity] = {"role": role, "pid": pid, "started": identity[1],
                                      "ordinal": ordinal,
                                      "expected_update_pool": UPDATE_POOL[role],
                                      "placement_role": (("server-physical-pair" if role == "server" else "client-rank1-renderer")
                                                         if prior else ("main-tid-equals-pid" if role == "server" else "complete-GameUpdate-pool")),
                                      "phase": "initial" if ordinal == 1 else "restart",
                                      "first": None, "last": None, "markers": 0, "brackets": [], "closed": False,
                                      "preplacement_diagnostic": [], "unstable_snapshots": 0, "last_diagnostic": None}
                    if prior:
                        rows[identity]["auxiliary_lifecycle"] = []
                row = rows[identity]
                if row["closed"]:
                    continue
                log = session / role / "factorio-current.log"
                # Immediately partition new process onto its own core; isolate
                # only after native join and GameUpdate initialization.
                retained_log = (log.read_bytes() if log.exists() and
                                log.stat().st_mtime >= boot_epoch + identity[1] / hz else b"")
                log_bytes = invocation_body(retained_log, row["ordinal"])
                server_log = session / "server" / "factorio-current.log"
                server_body = invocation_body(server_log.read_bytes(), row["ordinal"]) if role != "server" and server_log.exists() else log_bytes
                observed, fixed, server_fixed, strict = marker_gate(row, log_bytes, server_body, prior)
                expected = 3 if row["phase"] == "initial" else 1
                if observed > expected:
                    raise RuntimeError("unexpected additional native profile marker")
                closure = b"restart-ready" if row["phase"] == "initial" else b"completed"
                # Native game teardown legitimately removes GameUpdate. Stop
                # requiring live masks only after the real terminal actor
                # marker and all expected profiler brackets have been observed.
                if row["markers"] == expected and observed == expected and closure in STAGE.findall(log_bytes):
                    if allocator is not None:
                        row["allocator_at_close"] = allocator_maps(child.joinpath("maps").read_text(), allocator, role, args.allocator_scope)
                    row["closed"] = True
                    continue
                joined = joined_role(role, log_bytes, server_body)

                facts = row["preplacement_diagnostic"]
                moment = time.monotonic_ns()
                if not facts or joined and row["last"] is None and len(facts) < 16 and moment - facts[-1]["time_ns"] >= 250_000_000:
                    facts.append({"time_ns": moment, "joined": joined, "observed": observed, "threads": diagnostic(pid)})
                isolated, masks = snapshot(pid, ROLES[role], joined, strict, UPDATE_POOL[role],
                                           tuple(range(8)) if role != "server" else None, server_main=role == "server",
                                           placement_mode=args.placement_mode, renderer_cpu=CLIENT_RENDERER.get(role))
                if isolated:
                    previous = row["last"]
                    current = {"time_ns": time.monotonic_ns(), "threads": masks}
                    marker = (observed > row["markers"] or
                              fixed and "fixed_first_open" not in row or
                              server_fixed and "server_fixed_first_open" not in row)
                    if role == "server":
                        current.update(server_scheduler_snapshot(pid, identity[1], masks, server_pair=prior))
                        if previous is not None:
                            assert_server_scheduler_progress(previous, current, pid, identity[1], marker=observed > row["markers"])
                    else:
                        current["scheduler"] = {tid: (PROC / str(pid) / "task" / tid / "schedstat").read_text().split()
                                                for tid, data in masks.items() if data["name"] == "GameUpdate"}
                        if prior:
                            current.update(client_rank1_snapshot(pid, identity[1], masks, role))
                            if previous is not None:
                                assert_prior_client_continuity(previous, current)
                    if allocator is not None:
                        current["allocator_mapping"] = allocator_maps(child.joinpath("maps").read_text(), allocator, role, args.allocator_scope)
                    if prior and previous is not None:
                        record_prior_auxiliary_lifecycle(row, previous, current, marker=marker)
                    if server_fixed and "server_fixed_first_open" not in row:
                        require_live_bracket(previous, current, "server fixed first-open marker")
                        row["server_fixed_first_open"] = {"tick": 6000, "pre": previous, "post": current}
                    if fixed and "fixed_first_open" not in row:
                        require_live_bracket(previous, current, "fixed first-open marker")
                        row["fixed_first_open"] = {"tick": 6000, "pre": previous, "post": current}
                    if observed > row["markers"]:
                        require_live_bracket(previous, current, "profile marker")
                        if observed != row["markers"] + 1:
                            raise RuntimeError("unexpected profile marker count in one bracket")
                        if row["first"] is None:
                            row["first"] = previous
                        row["brackets"].append({"from": row["markers"] + 1, "through": observed,
                                                "pre": previous, "post": current})
                        row["markers"] = observed
                    row["last"] = current
                elif observed:
                    raise RuntimeError("profile marker preceded verified isolation")
            except (FileNotFoundError, ProcessLookupError):
                if row is not None:
                    row["unstable_snapshots"] += 1
                continue
            except RuntimeError as exc:
                errors.add(f"{row['role']}/{row['phase']}: {exc}" if row else str(exc))
                if row is not None:
                    try:
                        row["last_diagnostic"] = diagnostic(pid)
                    except (FileNotFoundError, ProcessLookupError):
                        pass
            except PermissionError as exc:
                if row is not None:
                    errors.add(f"{row['role']}/{row['phase']}: owned thread observation refused: {exc}")
        time.sleep(.05)
    # The real process can exit between the closure marker and the next poll.
    # Re-read the exact concatenated invocation segments for closure only;
    # measured pre/post brackets still have to come from the live process.
    for row in rows.values():
        try:
            body = sealed_invocation((session / row["role"] / "factorio-current.log").read_bytes(), row["ordinal"])
            count = 3 if row["phase"] == "initial" else 1
            closure = b"restart-ready" if row["phase"] == "initial" else b"completed"
            row["closed"] = row["markers"] == count and body.count(MARK) == count and closure in STAGE.findall(body)
            if prior and row["phase"] == "initial":
                row["closed"] = (row["closed"] and fixed_first_open(body, row["phase"]) and
                                 "fixed_first_open" in row and "server_fixed_first_open" in row)
            elif prior:
                fixed_first_open(body, row["phase"])
        except (FileNotFoundError, RuntimeError) as exc:
            errors.add(f"{row['role']}/{row['phase']}: retained closure {exc}")
    # Exactly initial/restart for all three peers, each with a marker and
    # pre/post kernel readbacks. Independent native scorer verifies the markers.
    roles = [r["role"] for r in rows.values()]
    passed = (not errors and len(rows) == 6 and
              all(roles.count(role) == 2 for role in ROLES) and
              all(r["first"] and r["last"] and r["closed"] and
                  r["markers"] == (3 if r["phase"] == "initial" else 1) and
                  r["last"]["time_ns"] > r["first"]["time_ns"] for r in rows.values()))
    if allocator is not None:
        if allocator_file(*pins) != allocator:
            errors.add("server allocator file changed during the measured session")
            passed = False
        # Each timing bracket, including the first pre-marker readback, must
        # contain its actual live mapping disposition, not an environment claim.
        if not all("allocator_mapping" in point for r in rows.values()
                   for interval in r["brackets"] for point in (interval["pre"], interval["post"])):
            errors.add("missing live allocator mapping bracket")
            passed = False
    with args.result.open("x", encoding="utf8") as stream:
        json.dump({"status": "passed" if passed else "failed", "rows": list(rows.values()),
                   "errors": sorted(errors), "roles": ROLES, "update_pool": UPDATE_POOL,
                   "server_allocator": allocator, "allocator_scope": args.allocator_scope,
                   "placement_mode": args.placement_mode,
                   "server_placement": "server-physical-pair" if prior else "main-tid-equals-pid",
                   "placement_scope": ("all server threads on physical pair with actual main runtime advancing; prior lowest numeric client GameUpdate rank1 alone and one renderer on its declared controller-core sibling"
                                       if prior else "actual server main TID=PID alone on update CPU with advancing runtime at each measured marker; complete native client GameUpdate pools, no individual executing-TID claim for clients")}, stream, indent=2)
    return 0 if passed else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--owner", type=int, required=True)
    parser.add_argument("--server-allocator", type=Path)
    parser.add_argument("--allocator-sha256")
    parser.add_argument("--allocator-bytes", type=int)
    parser.add_argument("--allocator-scope", choices=("server-only", "all-six"), default="server-only")
    parser.add_argument("--placement-mode", choices=("main-and-pool", "prior-rank1"), default="main-and-pool")
    for name in ("session", "engine", "stop", "result", "ready"):
        parser.add_argument("--" + name, type=Path, required=True)
    raise SystemExit(monitor(parser.parse_args()))
