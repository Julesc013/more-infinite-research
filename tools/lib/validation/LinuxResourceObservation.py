#!/usr/bin/env python3
"""Bounded Linux resource observations for the MIR native-process governor.

This helper reads procfs accounting, cgroup-v2 control files and metadata
under admitted storage roots. It never reads process command lines,
environments, open-file tables or Factorio data. JSON on stdout is the sole
interface. Callers refuse an unavailable required observation.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import posixpath
import re
import stat
import sys
import time
from pathlib import Path
from typing import Any, NamedTuple


# Linux task flags, include/linux/sched.h. This alone never waives a memory read.
PF_EXITING = 0x00000004


class ReleasedAddressSpace(NamedTuple):
    """A successful status snapshot without an address space, not measured RSS."""

    pid: int
    state: str


class ObservationFailure(Exception):
    """A stable failure code with optional bounded observation details."""

    def __init__(self, code: str, detail: dict[str, int | str | None] | None = None) -> None:
        super().__init__(code)
        self.code = code
        self.detail = detail


def fail(code: str) -> None:
    raise ObservationFailure(code)


def read_text(path: Path, code: str) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        fail(code)
    raise AssertionError("unreachable")


def parse_uint(value: str, code: str) -> int:
    if not re.fullmatch(r"[0-9]+", value):
        fail(code)
    try:
        return int(value)
    except ValueError:
        fail(code)
    raise AssertionError("unreachable")


def parse_device(value: str, code: str) -> str:
    match = re.fullmatch(r"([0-9]+):([0-9]+)", value)
    if match is None:
        fail(code)
    major = parse_uint(match.group(1), code)
    minor = parse_uint(match.group(2), code)
    return f"{major}:{minor}"


def read_meminfo(proc_root: Path) -> dict[str, int]:
    found: dict[str, int] = {}
    for line in read_text(proc_root / "meminfo", "mir441-linux-proc-meminfo").splitlines():
        match = re.fullmatch(r"(MemTotal|MemAvailable):\s*([0-9]+)\s+kB\s*", line)
        if match is None:
            continue
        key = match.group(1)
        if key in found:
            fail("mir441-linux-proc-meminfo")
        found[key] = parse_uint(match.group(2), "mir441-linux-proc-meminfo") * 1024
    if set(found) != {"MemTotal", "MemAvailable"} or found["MemAvailable"] > found["MemTotal"]:
        fail("mir441-linux-proc-meminfo")
    return {"total_bytes": found["MemTotal"], "available_bytes": found["MemAvailable"]}


def unescape_mount(value: str, code: str) -> str:
    def replacement(match: re.Match[str]) -> str:
        return chr(int(match.group(1), 8))

    try:
        return re.sub(r"\\([0-7]{3})", replacement, value)
    except ValueError:
        fail(code)
    raise AssertionError("unreachable")


def cgroup_self_path(proc_root: Path) -> str:
    selected: list[str] = []
    for line in read_text(proc_root / "self" / "cgroup", "mir441-linux-cgroup-v2").splitlines():
        fields = line.split(":", 2)
        if len(fields) == 3 and fields[0] == "0" and fields[1] == "":
            selected.append(fields[2])
    if len(selected) != 1 or not selected[0].startswith("/") or "\x00" in selected[0]:
        fail("mir441-linux-cgroup-v2")
    return selected[0]


def cgroup_mount(proc_root: Path) -> tuple[str, Path]:
    selected: list[tuple[str, Path]] = []
    for line in read_text(proc_root / "self" / "mountinfo", "mir441-linux-cgroup-v2").splitlines():
        pieces = line.split(" - ", 1)
        if len(pieces) != 2:
            fail("mir441-linux-cgroup-v2")
        before, after = pieces
        fields = before.split()
        trailer = after.split()
        if len(fields) < 5 or not trailer:
            fail("mir441-linux-cgroup-v2")
        if trailer[0] != "cgroup2":
            continue
        selected.append((unescape_mount(fields[3], "mir441-linux-cgroup-v2"), Path(unescape_mount(fields[4], "mir441-linux-cgroup-v2"))))
    if len(selected) != 1:
        fail("mir441-linux-cgroup-v2")
    return selected[0]


def mount_identity(proc_root: Path, path: str) -> dict[str, int | str]:
    if "\x00" in path or not path.startswith("/"):
        fail("mir441-linux-mount-identity")
    candidate = posixpath.normpath(path)
    matches: list[tuple[int, int, int, str, str, str]] = []
    for index, line in enumerate(read_text(proc_root / "self" / "mountinfo", "mir441-linux-mount-identity").splitlines()):
        pieces = line.split(" - ", 1)
        if len(pieces) != 2:
            fail("mir441-linux-mount-identity")
        before, after = pieces
        fields = before.split()
        trailer = after.split()
        if len(fields) < 5 or len(trailer) < 3:
            fail("mir441-linux-mount-identity")
        mount_id = parse_uint(fields[0], "mir441-linux-mount-identity")
        device = parse_device(fields[2], "mir441-linux-mount-identity")
        mount_point = unescape_mount(fields[4], "mir441-linux-mount-identity")
        if not mount_point.startswith("/") or "\x00" in mount_point:
            fail("mir441-linux-mount-identity")
        prefix = mount_point.rstrip("/") or "/"
        contained = candidate == prefix or (prefix != "/" and candidate.startswith(prefix + "/")) or prefix == "/"
        if contained:
            matches.append((len(prefix), index, mount_id, device, mount_point, trailer[0]))
    if not matches:
        fail("mir441-linux-mount-identity")
    _, _, mount_id, device, mount_point, filesystem_type = max(matches, key=lambda row: (row[0], row[1]))
    return {"mount_id": mount_id, "device": device, "mount_point": mount_point, "filesystem_type": filesystem_type}


def write_storage_usage(path: Path, device: str, library: bool) -> dict[str, Any]:
    usage = {"bytes": 0, "allocated_bytes": 0, "files": 0, "entries": 0,
             "complete": True, "stopped_by": None, "reparse_points": 0}
    deadline = time.monotonic() + 2
    visited_blocks: set[int] = set()

    def incomplete(reason: str) -> dict[str, Any]:
        usage.update(complete=False, stopped_by=reason, reparse_points=int(reason == "reparse-point"))
        return usage

    def allocate(info: os.stat_result) -> None:
        # Linux reports allocated blocks in units of 512 bytes. A hard-linked
        # inode consumes its blocks once. Logical output still counts every name.
        if info.st_nlink > 1:
            if info.st_ino in visited_blocks:
                return
            visited_blocks.add(info.st_ino)
        usage["allocated_bytes"] += info.st_blocks * 512

    try:
        root = path.lstat()
    except FileNotFoundError:
        return usage
    if stat.S_ISLNK(root.st_mode):
        return incomplete("reparse-point")
    if not stat.S_ISDIR(root.st_mode) or f"{os.major(root.st_dev)}:{os.minor(root.st_dev)}" != device:
        return incomplete("storage-root")

    pending: list[tuple[Path, os.stat_result]] = []
    if library:
        controls = ("mod-list.json", "mod-settings.dat", "mod-settings.json", ".mir-active-profile.json")
        entries = [path / (name + suffix) for name in controls for suffix in ("", ".mir-new")]
    else:
        allocate(root)
        entries = []
        pending.append((path, root))

    def visit(name: Path, info: os.stat_result) -> str | None:
        if stat.S_ISLNK(info.st_mode):
            return "reparse-point"
        if info.st_dev != root.st_dev:
            return "mount-changed"
        if stat.S_ISDIR(info.st_mode) and not library:
            pending.append((name, info))
        elif stat.S_ISREG(info.st_mode):
            usage["bytes"] += info.st_size
            usage["files"] += 1
        elif library or not (stat.S_ISSOCK(info.st_mode) or stat.S_ISFIFO(info.st_mode)):
            return "unexpected-entry"
        # Native controllers create Unix sockets and named pipes in job roots.
        # Charge any allocated blocks without opening the endpoint.
        allocate(info)
        return None

    for entry in entries:
        try:
            info = entry.lstat()
        except FileNotFoundError:
            continue
        if reason := visit(entry, info):
            return incomplete(reason)
    while pending:
        directory, discovered = pending.pop()
        if time.monotonic() >= deadline:
            return incomplete("time-limit")
        try:
            descriptor = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        except FileNotFoundError:
            # Preparers can retire an owned directory between samples.
            continue
        try:
            opened = os.fstat(descriptor)
            if (opened.st_dev, opened.st_ino) != (discovered.st_dev, discovered.st_ino):
                return incomplete("directory-changed")
            with os.scandir(descriptor) as children:
                for child in children:
                    usage["entries"] += 1
                    if time.monotonic() >= deadline:
                        return incomplete("time-limit")
                    try:
                        info = child.stat(follow_symlinks=False)
                    except FileNotFoundError:
                        continue
                    if reason := visit(directory / child.name, info):
                        return incomplete(reason)
                    if usage["files"] >= 10000:
                        return incomplete("file-limit")
        finally:
            os.close(descriptor)
    return usage


def cgroup_leaf(mount_root: str, mount_point: Path, cgroup_path: str) -> Path:
    root = mount_root.rstrip("/") or "/"
    if root == "/":
        relative = cgroup_path.lstrip("/")
    elif cgroup_path == root:
        relative = ""
    elif cgroup_path.startswith(root + "/"):
        relative = cgroup_path[len(root) + 1 :]
    else:
        fail("mir441-linux-cgroup-v2")
    if any(part in {"", ".", ".."} for part in relative.split("/") if relative):
        fail("mir441-linux-cgroup-v2")
    try:
        base = mount_point.resolve(strict=True)
        leaf = (base / relative).resolve(strict=True)
        if os.path.commonpath((str(base), str(leaf))) != str(base):
            fail("mir441-linux-cgroup-v2")
    except OSError:
        fail("mir441-linux-cgroup-v2")
    return leaf


def read_cgroup_limit(path: Path, code: str) -> int | None:
    value = read_text(path, code).strip()
    if value == "max":
        return None
    return parse_uint(value, code)


def read_cgroup_current(path: Path, code: str) -> int:
    return parse_uint(read_text(path, code).strip(), code)


def read_counter_map(path: Path, code: str) -> dict[str, int]:
    values: dict[str, int] = {}
    for line in read_text(path, code).splitlines():
        fields = line.split()
        if len(fields) != 2 or not re.fullmatch(r"[a-z_]+", fields[0]) or fields[0] in values:
            fail(code)
        values[fields[0]] = parse_uint(fields[1], code)
    required = {"low", "high", "max", "oom", "oom_kill"}
    if not required.issubset(values):
        fail(code)
    return values


def read_pressure(path: Path, code: str) -> dict[str, dict[str, int | float]]:
    output: dict[str, dict[str, int | float]] = {}
    for line in read_text(path, code).splitlines():
        fields = line.split()
        if len(fields) != 5 or fields[0] not in {"some", "full"} or fields[0] in output:
            fail(code)
        row: dict[str, int | float] = {}
        for field in fields[1:]:
            key, separator, value = field.partition("=")
            if separator != "=" or key in row or key not in {"avg10", "avg60", "avg300", "total"}:
                fail(code)
            if key == "total":
                row[key] = parse_uint(value, code)
            else:
                try:
                    parsed = float(value)
                except ValueError:
                    fail(code)
                if not math.isfinite(parsed) or parsed < 0:
                    fail(code)
                row[key] = parsed
        if set(row) != {"avg10", "avg60", "avg300", "total"}:
            fail(code)
        output[fields[0]] = row
    if set(output) != {"some", "full"}:
        fail(code)
    return output


def cgroup_snapshot(proc_root: Path) -> dict[str, Any]:
    group_path = cgroup_self_path(proc_root)
    mount_root, mount_point = cgroup_mount(proc_root)
    leaf = cgroup_leaf(mount_root, mount_point, group_path)
    try:
        mount_resolved = mount_point.resolve(strict=True)
    except OSError:
        fail("mir441-linux-cgroup-v2")

    ancestors: list[dict[str, Any]] = []
    current = leaf
    while True:
        controls = (
            current / "memory.current",
            current / "memory.max",
            current / "memory.high",
            current / "memory.events",
            current / "memory.events.local",
        )
        present = [path.exists() for path in controls]
        is_actual_hierarchy_root = current == mount_resolved and mount_root == "/"
        if is_actual_hierarchy_root and not any(present):
            relative = current.relative_to(mount_resolved).as_posix()
            ancestors.append(
                {
                    "relative_path": "/" if relative == "." else "/" + relative,
                    "control_applicability": "root-control-not-applicable",
                    "current_bytes": None,
                    "max_bytes": None,
                    "high_bytes": None,
                    "max_headroom_bytes": None,
                    "high_headroom_bytes": None,
                    "effective_headroom_bytes": None,
                    "events": None,
                    "events_local": None,
                    "pressure": read_pressure(current / "memory.pressure", "mir441-linux-cgroup-pressure"),
                }
            )
            break
        maximum = read_cgroup_limit(current / "memory.max", "mir441-linux-cgroup-memory")
        high = read_cgroup_limit(current / "memory.high", "mir441-linux-cgroup-memory")
        used = read_cgroup_current(current / "memory.current", "mir441-linux-cgroup-memory")
        if (maximum is not None and used > maximum) or (high is not None and used > high):
            fail("mir441-linux-cgroup-memory")
        max_headroom = None if maximum is None else maximum - used
        high_headroom = None if high is None else high - used
        finite = [value for value in (max_headroom, high_headroom) if value is not None]
        relative = current.relative_to(mount_resolved).as_posix()
        ancestors.append(
            {
                "relative_path": "/" if relative == "." else "/" + relative,
                "control_applicability": "applicable",
                "current_bytes": used,
                "max_bytes": maximum,
                "high_bytes": high,
                "max_headroom_bytes": max_headroom,
                "high_headroom_bytes": high_headroom,
                "effective_headroom_bytes": min(finite) if finite else None,
                "events": read_counter_map(current / "memory.events", "mir441-linux-cgroup-events"),
                "events_local": read_counter_map(current / "memory.events.local", "mir441-linux-cgroup-events"),
                "pressure": read_pressure(current / "memory.pressure", "mir441-linux-cgroup-pressure"),
            }
        )
        if current == mount_resolved:
            break
        parent = current.parent
        if parent == current:
            fail("mir441-linux-cgroup-v2")
        current = parent
    finite_headrooms = [row["effective_headroom_bytes"] for row in ancestors if row["effective_headroom_bytes"] is not None]
    return {
        "version": "v2",
        "self_path": group_path,
        "leaf_relative_path": ancestors[0]["relative_path"],
        "effective_headroom_bytes": min(finite_headrooms) if finite_headrooms else None,
        "ancestors": ancestors,
    }


def read_proc_stat(proc_root: Path, pid: int, *, missing_is_exit: bool) -> dict[str, Any] | None:
    path = proc_root / str(pid) / "stat"
    try:
        text = path.read_text(encoding="utf-8")
    except (FileNotFoundError, ProcessLookupError):
        # An opened procfs stat file can return ESRCH once its task is gone.
        if missing_is_exit:
            return None
        fail("mir441-linux-process-stat")
    except (OSError, UnicodeError):
        fail("mir441-linux-process-stat")
    close = text.rfind(")")
    if close < 3 or not text.startswith(str(pid) + " ("):
        fail("mir441-linux-process-stat")
    fields = text[close + 1 :].split()
    if len(fields) <= 19 or re.fullmatch(r"[A-Za-z]", fields[0]) is None:
        fail("mir441-linux-process-stat")
    return {
        "pid": pid,
        "state": fields[0],
        "ppid": parse_uint(fields[1], "mir441-linux-process-stat"),
        "session_id": parse_uint(fields[3], "mir441-linux-process-stat"),
        "flags": parse_uint(fields[6], "mir441-linux-process-stat"),
        "start_ticks": parse_uint(fields[19], "mir441-linux-process-stat"),
    }


def iter_proc_stats(proc_root: Path) -> list[dict[str, Any]]:
    try:
        entries = list(proc_root.iterdir())
    except OSError:
        fail("mir441-linux-process-stat")
    rows: list[dict[str, Any]] = []
    for entry in entries:
        if not entry.name.isascii() or not entry.name.isdecimal():
            continue
        pid = parse_uint(entry.name, "mir441-linux-process-stat")
        if pid <= 0:
            fail("mir441-linux-process-stat")
        row = read_proc_stat(proc_root, pid, missing_is_exit=True)
        if row is not None:
            rows.append(row)
    return rows


def read_status_rss(proc_root: Path, pid: int) -> int | ReleasedAddressSpace:
    """Read RSS or retain a validated R-state/no-address-space observation."""
    value: int | None = None
    lines = read_text(proc_root / str(pid) / "status", "mir441-linux-process-status").splitlines()
    for line in lines:
        match = re.fullmatch(r"VmRSS:\s*([0-9]+)\s+kB\s*", line)
        if line.lstrip().lower().startswith("vmrss"):
            if match is None or value is not None:
                fail("mir441-linux-process-status")
            value = parse_uint(match.group(1), "mir441-linux-process-status") * 1024
    if value is None:
        # proc_pid_status omits memory fields when get_task_mm returns no mm.
        # A malformed/present memory field is not that supported observation.
        if any(line.lstrip().lower().startswith(("vm", "rss", "hugetlb")) for line in lines):
            fail("mir441-linux-process-status")
        states = [re.fullmatch(r"State:\s*([A-Za-z])\s+\([^\n()]+\)\s*", line) for line in lines if line.startswith("State:")]
        pids = [re.fullmatch(r"Pid:\s*([0-9]+)\s*", line) for line in lines if line.startswith("Pid:")]
        if (len(states) != 1 or states[0] is None or states[0].group(1) != "R"
                or len(pids) != 1 or pids[0] is None
                or parse_uint(pids[0].group(1), "mir441-linux-process-status") != pid):
            fail("mir441-linux-process-status")
        return ReleasedAddressSpace(pid=pid, state="R")
    return value


def read_private_memory(proc_root: Path, pid: int) -> tuple[int, int]:
    code = "mir441-linux-process-smaps"
    wanted = {"Private_Clean", "Private_Dirty", "Private_Hugetlb", "Swap"}
    values: dict[str, int] = {}
    try:
        content = (proc_root / str(pid) / "smaps_rollup").read_text(encoding="utf-8")
    except OSError as error:
        raise ObservationFailure(code, {"pid": pid, "reason": "read-error", "errno": error.errno}) from error
    except UnicodeError as error:
        raise ObservationFailure(code, {"pid": pid, "reason": "invalid-encoding"}) from error
    for line in content.splitlines():
        match = re.fullmatch(r"([A-Za-z_]+):\s*([0-9]+)\s+kB\s*", line)
        if match is None or match.group(1) not in wanted:
            continue
        name = match.group(1)
        if name in values:
            raise ObservationFailure(code, {"pid": pid, "reason": "duplicate-counter", "counter": name})
        values[name] = parse_uint(match.group(2), code) * 1024
    if not {"Private_Clean", "Private_Dirty", "Swap"}.issubset(values):
        raise ObservationFailure(code, {"pid": pid, "reason": "missing-counter"})
    resident = values["Private_Clean"] + values["Private_Dirty"] + values.get("Private_Hugetlb", 0)
    return resident, values["Swap"]


def task_children(proc_root: Path, pid: int) -> set[int]:
    task_root = proc_root / str(pid) / "task"
    try:
        tasks = list(task_root.iterdir())
    except FileNotFoundError:
        return set()
    except OSError:
        fail("mir441-linux-process-children")
    output: set[int] = set()
    for task in tasks:
        if not task.name.isascii() or not task.name.isdecimal():
            fail("mir441-linux-process-children")
        children_path = task / "children"
        try:
            text = children_path.read_text(encoding="utf-8")
        except FileNotFoundError:
            continue
        except (OSError, UnicodeError):
            fail("mir441-linux-process-children")
        for value in text.split():
            child = parse_uint(value, "mir441-linux-process-children")
            if child <= 0:
                fail("mir441-linux-process-children")
            output.add(child)
    return output


def process_identity(proc_root: Path, pid: int) -> dict[str, int | bool]:
    if pid <= 0:
        fail("mir441-linux-process-stat")
    row = read_proc_stat(proc_root, pid, missing_is_exit=True)
    if row is None:
        return {"pid": pid, "exited": True}
    return {"pid": row["pid"], "start_ticks": row["start_ticks"], "session_id": row["session_id"]}


def process_tree(proc_root: Path, root_pid: int, root_start_ticks: int, session_id: int | None) -> dict[str, Any]:
    root = read_proc_stat(proc_root, root_pid, missing_is_exit=True)
    if root is not None and root["start_ticks"] != root_start_ticks:
        fail("mir441-owned-root-identity")
    if session_id is not None:
        if session_id <= 0 or session_id != root_pid:
            fail("mir441-owned-session-identity")
        if root is not None and root["session_id"] != session_id:
            fail("mir441-owned-session-identity")
        rows = iter_proc_stats(proc_root)
        scanned_root = next((row for row in rows if row["pid"] == root_pid), None)
        owned = {row["pid"]: row for row in rows if row["session_id"] == session_id}
        if scanned_root is not None:
            if scanned_root["start_ticks"] != root_start_ticks:
                fail("mir441-owned-root-identity")
            if scanned_root["session_id"] != session_id:
                fail("mir441-owned-session-identity")
            root = scanned_root
        elif root is not None:
            reread_root = read_proc_stat(proc_root, root_pid, missing_is_exit=True)
            if reread_root is None:
                root = None
            else:
                if reread_root["start_ticks"] != root_start_ticks:
                    fail("mir441-owned-root-identity")
                if reread_root["session_id"] != session_id:
                    fail("mir441-owned-session-identity")
                fail("mir441-owned-session-identity")
    elif root is None:
        return {
            "root_exited": True,
            "root_identity": {"pid": root_pid, "start_ticks": root_start_ticks},
            "working_set_bytes": 0,
            "private_resident_bytes": 0,
            "private_swap_bytes": 0,
            "private_bytes": 0,
            "private_measure": "smaps_rollup_private_resident_plus_swap",
            "children": [],
            "released_address_space_members": [],
        }
    else:
        queue = [root]
        owned = {root_pid: root}
        while queue:
            parent = queue.pop(0)
            for child_pid in task_children(proc_root, parent["pid"]):
                child = read_proc_stat(proc_root, child_pid, missing_is_exit=True)
                if child is None:
                    continue
                if child["ppid"] != parent["pid"] or child["start_ticks"] < root_start_ticks:
                    fail("mir441-owned-child-identity")
                prior = owned.get(child_pid)
                if prior is not None:
                    if prior["start_ticks"] != child["start_ticks"]:
                        fail("mir441-owned-child-identity")
                    continue
                owned[child_pid] = child
                queue.append(child)

    working = 0
    private_resident = 0
    private_swap = 0
    children: list[dict[str, int]] = []
    released_address_space_members: list[dict[str, int | str]] = []
    for pid in sorted(owned):
        row = owned[pid]
        current = read_proc_stat(proc_root, pid, missing_is_exit=True)
        if current is None:
            if pid == root_pid:
                root = None
            continue
        if current["start_ticks"] != row["start_ticks"] or (session_id is not None and current["session_id"] != session_id):
            fail("mir441-owned-child-identity")
        if pid == root_pid:
            root = current
        # A zombie still has a stat identity but has released its address space.
        # Its status may omit VmRSS and smaps_rollup is no longer available.
        # Continue accounting for every live member of the owned session.
        if current.get("state") in {"Z", "X", "x"}:
            continue
        memory_failure: ObservationFailure | None = None
        try:
            rss = read_status_rss(proc_root, pid)
            if isinstance(rss, ReleasedAddressSpace):
                # The status alone does not prove which owned lifecycle this
                # belongs to. Confirm it through the common boundary below.
                memory_failure = ObservationFailure("mir441-linux-process-status")
            else:
                resident, swap = read_private_memory(proc_root, pid)
        except ObservationFailure as failure:
            memory_failure = failure
        if memory_failure is not None:
            # Exit can occur between identity and either memory read. Only a
            # re-observed exit of that exact identity makes this sample absent;
            # a live malformed/unreadable process still retains the refusal.
            try:
                after = read_proc_stat(proc_root, pid, missing_is_exit=True)
            except ObservationFailure:
                raise memory_failure
            if after is not None and (after["start_ticks"] != row["start_ticks"]
                    or session_id is not None and after["session_id"] != session_id):
                fail("mir441-owned-child-identity")
            if after is None or after.get("state") in {"Z", "X", "x"}:
                if pid == root_pid:
                    root = after
                continue
            # Linux releases mm before exit_notify marks the task Z. A fresh
            # successful no-mm status bracketed by matching R/PF_EXITING stat
            # identities proves that lifecycle transition after either memory
            # read. Neither a read error nor PF_EXITING alone is such proof.
            if after["state"] == "R" and after["flags"] & PF_EXITING:
                try:
                    released = read_status_rss(proc_root, pid)
                    confirmed = (read_proc_stat(proc_root, pid, missing_is_exit=True)
                                 if isinstance(released, ReleasedAddressSpace) else after)
                except ObservationFailure:
                    raise memory_failure
                if confirmed is not None and (confirmed["start_ticks"] != row["start_ticks"]
                        or session_id is not None and confirmed["session_id"] != session_id):
                    fail("mir441-owned-child-identity")
                if confirmed is None or confirmed.get("state") in {"Z", "X", "x"}:
                    if pid == root_pid:
                        root = confirmed
                    continue
                if (isinstance(released, ReleasedAddressSpace) and released.pid == pid
                        and released.state == "R" and confirmed["state"] == "R"
                        and confirmed["flags"] & PF_EXITING):
                    released_address_space_members.append({
                        "pid": pid, "start_ticks": row["start_ticks"],
                        "session_id": row["session_id"], "state": "R",
                        "flags": confirmed["flags"], "reason": "exiting-address-space-released",
                    })
                    # No RSS/smaps value was measured for this member. Retain
                    # its explicit outcome and continue accounting for peers.
                    # A still-R root is not an observed process exit.
                    if pid == root_pid:
                        root = confirmed
                    continue
            raise memory_failure
        # Commit one complete sample, never an RSS fragment whose private
        # accounting became unavailable during a confirmed process exit.
        working += rss
        private_resident += resident
        private_swap += swap
        if pid != root_pid:
            children.append({"id": pid, "start_ticks": row["start_ticks"], "session_id": row["session_id"]})
    return {
        "root_exited": root is None or root.get("state") in {"Z", "X", "x"},
        "root_identity": {"pid": root_pid, "start_ticks": root_start_ticks, "session_id": session_id},
        "working_set_bytes": working,
        "private_resident_bytes": private_resident,
        "private_swap_bytes": private_swap,
        "private_bytes": private_resident + private_swap,
        "private_measure": "smaps_rollup_private_resident_plus_swap",
        "children": children,
        "released_address_space_members": released_address_space_members,
    }


def result(value: dict[str, Any]) -> int:
    print(json.dumps({"ok": True, "value": value}, separators=(",", ":"), sort_keys=True))
    return 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("snapshot", "mount-identity", "storage-usage", "process-identity", "process-tree"))
    parser.add_argument("--proc-root", default="/proc")
    parser.add_argument("--path")
    parser.add_argument("--storage-role", choices=("control", "data", "library"))
    parser.add_argument("--pid", type=int)
    parser.add_argument("--root-start-ticks", type=int)
    parser.add_argument("--session-id", type=int)
    args = parser.parse_args(argv)
    proc_root = Path(args.proc_root)
    try:
        if args.command == "snapshot":
            return result({"memory": read_meminfo(proc_root), "cgroup_v2": cgroup_snapshot(proc_root)})
        if args.command in ("mount-identity", "storage-usage"):
            if args.path is None:
                fail("mir441-linux-mount-identity")
            mount = mount_identity(proc_root, args.path)
            if args.command == "mount-identity":
                return result(mount)
            if args.storage_role is None:
                fail("mir441-linux-storage-usage")
            try:
                usage = write_storage_usage(Path(args.path), str(mount["device"]), args.storage_role == "library")
            except OSError:
                fail("mir441-linux-storage-usage")
            return result({"mount": mount, "usage": usage})
        if args.pid is None:
            fail("mir441-linux-process-stat")
        if args.command == "process-identity":
            return result(process_identity(proc_root, args.pid))
        if args.root_start_ticks is None or args.root_start_ticks < 0:
            fail("mir441-linux-process-stat")
        return result(process_tree(proc_root, args.pid, args.root_start_ticks, args.session_id))
    except ObservationFailure as error:
        failure: dict[str, Any] = {"ok": False, "code": error.code}
        if error.detail is not None:
            failure["detail"] = error.detail
        print(json.dumps(failure, separators=(",", ":"), sort_keys=True))
        return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
