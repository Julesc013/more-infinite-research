"""Owned Linux Library session affinity audit; no unrelated process is modified."""
import argparse
import json
import os
import re
from pathlib import Path
import time

ROLES = {"server": (1, 5), "client-en": (2, 6), "client-de": (3, 7)}
PROC = Path("/proc")
MARK = b"[MIR5_LIBRARY_PROFILE] "
JOIN = b"[MIR5_LIBRARY_PAIRED_BROWSER_JOIN] "
STAGE = re.compile(rb'\[MIR5_LIBRARY_PAIRED_BROWSER\] [^\r\n]*"stage"\s*:\s*"(restart-ready|completed)"')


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


def snapshot(pid, pair, joined, strict):
    """Bind known actor threads and read back every exact kernel mask."""
    tasks = PROC / str(pid) / "task"
    names = {int(t.name): (t / "comm").read_text().strip() for t in tasks.iterdir()}
    updates = [tid for tid, name in names.items() if name == "GameUpdate"]
    isolated = joined and len(updates) == 1
    if strict and not isolated:
        raise RuntimeError("GameUpdate identity not unique during measured phase")
    masks = {}
    for tid, name in names.items():
        expected = {pair[0] if tid == updates[0] else pair[1]} if isolated else set(pair)
        actual = os.sched_getaffinity(tid)
        if actual != expected:
            if strict:
                raise RuntimeError("measured thread affinity changed")
            os.sched_setaffinity(tid, expected)
        actual = os.sched_getaffinity(tid)
        if actual != expected:
            raise RuntimeError("thread affinity readback differs")
        masks[str(tid)] = {"name": name, "mask": sorted(actual)}
    if set(names) != {int(t.name) for t in tasks.iterdir()}:
        raise ProcessLookupError("thread set changed during readback")
    return isolated, masks


def monitor(args):
    owner_start = stat(args.owner)[1]
    session = args.session.resolve()
    engine = args.engine.resolve(strict=True)
    if os.sched_getaffinity(0) != {0, 4}:
        raise RuntimeError("controller CPU placement differs")
    for a, b in ROLES.values():
        core = Path(f"/sys/devices/system/cpu/cpu{a}/topology/thread_siblings_list")
        if set(core.read_text().strip().split(",")) != {str(a), str(b)}:
            raise RuntimeError("physical core topology differs")
    rows, errors = {}, []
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
                                      "phase": "initial" if ordinal == 1 else "restart",
                                      "first": None, "last": None, "markers": 0, "brackets": [], "closed": False}
                row = rows[identity]
                log = session / role / "factorio-current.log"
                # Immediately partition new process onto its own core; isolate
                # only after native join and GameUpdate initialization.
                log_bytes = (log.read_bytes() if log.exists() and
                             log.stat().st_mtime >= boot_epoch + identity[1] / hz else b"")
                observed = log_bytes.count(MARK)
                expected = 3 if row["phase"] == "initial" else 1
                closure = b"restart-ready" if row["phase"] == "initial" else b"completed"
                # Native game teardown legitimately removes GameUpdate. Stop
                # requiring live masks only after the real terminal actor
                # marker and all expected profiler brackets have been observed.
                if row["closed"]:
                    continue
                if row["markers"] == expected and observed == expected and closure in STAGE.findall(log_bytes):
                    row["closed"] = True
                    continue
                joined = JOIN in log_bytes
                strict = observed > 0 or row["markers"] > 0
                isolated, masks = snapshot(pid, ROLES[role], joined, strict)
                if isolated:
                    previous = row["last"]
                    current = {"time_ns": time.monotonic_ns(), "threads": masks,
                               "scheduler": {tid: (PROC / str(pid) / "task" / tid / "schedstat").read_text().split()
                                             for tid, data in masks.items() if data["name"] == "GameUpdate"}}
                    if observed > row["markers"]:
                        if previous is None:
                            raise RuntimeError("profile marker preceded verified isolation")
                        if row["first"] is None:
                            row["first"] = previous
                        row["brackets"].append({"from": row["markers"] + 1, "through": observed,
                                                "pre": previous, "post": current})
                        row["markers"] = observed
                    row["last"] = current
                elif observed:
                    raise RuntimeError("profile marker preceded verified isolation")
            except (FileNotFoundError, ProcessLookupError, PermissionError):
                continue
            except RuntimeError as exc:
                errors.append(str(exc))
        time.sleep(.05)
    # Exactly initial/restart for all three peers, each with a marker and
    # pre/post kernel readbacks. Independent native scorer verifies the markers.
    roles = [r["role"] for r in rows.values()]
    passed = (not errors and len(rows) == 6 and
              all(roles.count(role) == 2 for role in ROLES) and
              all(r["first"] and r["last"] and r["closed"] and
                  r["markers"] == (3 if r["phase"] == "initial" else 1) and
                  r["last"]["time_ns"] > r["first"]["time_ns"] for r in rows.values()))
    with args.result.open("x", encoding="utf8") as stream:
        json.dump({"status": "passed" if passed else "failed", "rows": list(rows.values()),
                   "errors": sorted(set(errors)), "roles": ROLES}, stream, indent=2)
    return 0 if passed else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--owner", type=int, required=True)
    for name in ("session", "engine", "stop", "result", "ready"):
        parser.add_argument("--" + name, type=Path, required=True)
    raise SystemExit(monitor(parser.parse_args()))
