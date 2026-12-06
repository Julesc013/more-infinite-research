#!/usr/bin/env python3
"""Create one owned POSIX session, receipt it, then exec an exact target.

This is intentionally a tiny Linux-only launch boundary, not a scheduler. The
governor supplies an already-admitted receipt path and exact executable/argv.
The launcher never searches PATH or invokes a shell. A separately opted-in
benchmark mode retains one exact child for the kernel's exit-time RSS counter.
"""

from __future__ import annotations

import json
import os
import secrets
import select
import stat
import sys
import time
from pathlib import Path


def start_ticks(pid: int) -> int:
    text = Path(f"/proc/{pid}/stat").read_text(encoding="utf-8")
    close = text.rfind(")")
    if close < 3 or not text.startswith(f"{pid} ("):
        raise ValueError("stat")
    fields = text[close + 1 :].split()
    if len(fields) <= 19 or not fields[19].isdigit():
        raise ValueError("stat")
    return int(fields[19])


def write_exclusive_json(path: Path, value: dict[str, int | str]) -> None:
    if not path.is_absolute() or "\x00" in str(path):
        raise ValueError("path")
    parent = path.parent
    parent_stat = os.lstat(parent)
    if not stat.S_ISDIR(parent_stat.st_mode) or stat.S_ISLNK(parent_stat.st_mode):
        raise ValueError("parent")
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if not hasattr(os, "O_NOFOLLOW"):
        raise ValueError("no-follow")
    # Publishing the final pathname with O_EXCL would expose an incomplete
    # receipt to the governor between open() and fsync().  Write a private
    # same-directory file, then link it into place atomically.  link() is both
    # no-replace and no-follow at the destination, while the temporary file
    # retains the exact exclusive/no-follow creation boundary.
    temporary = parent / f".{path.name}.{os.getpid()}.{secrets.token_hex(16)}.tmp"
    descriptor = os.open(temporary, flags | os.O_NOFOLLOW, 0o600)
    try:
        try:
            payload = (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
            written = 0
            while written < len(payload):
                count = os.write(descriptor, payload[written:])
                if count <= 0:
                    raise OSError("write")
                written += count
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
        os.link(temporary, path, follow_symlinks=False)
        directory_flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0)
        directory_descriptor = os.open(parent, directory_flags)
        try:
            os.fsync(directory_descriptor)
        finally:
            os.close(directory_descriptor)
    finally:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass


def valid_bound_value(value: object, kind: str) -> bool:
    if not isinstance(value, dict) or set(value) != {"kind", "pid", "session_id", "start_ticks"}:
        return False
    if value["kind"] != kind:
        return False
    return all(type(value[name]) is int and value[name] > 0 for name in ("pid", "session_id", "start_ticks")) and value["pid"] == value["session_id"]


def wait_for_ack(expected: dict[str, int | str], timeout_seconds: float = 2.0) -> bool:
    # Only the inherited parent pipe authorizes execution. Receipt-derived
    # values in a filesystem ACK cannot establish that the parent adopted us.
    deadline = time.monotonic() + timeout_seconds
    payload = bytearray()
    while time.monotonic() < deadline:
        remaining = deadline - time.monotonic()
        if remaining <= 0 or not select.select([0], [], [], remaining)[0]:
            return False
        byte = os.read(0, 1)
        if not byte or len(payload) >= 1024:
            return False
        if byte == b"\n":
            try:
                value = json.loads(payload.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                return False
            return valid_bound_value(value, "MIR441LinuxNativeAckV1") and value == expected
        payload.extend(byte)
    return False


def measure_child(receipt: Path, launch: dict[str, int | str], target_argv: list[str]) -> int:
    """Keep the same owned session, but wait for one measured executable."""
    child_path = receipt.with_name(receipt.stem + ".child.json")
    exit_path = receipt.with_name(receipt.stem + ".exit.json")
    if any(os.path.lexists(path) for path in (child_path, exit_path)):
        return 125
    # The child cannot enter the target until its PID/start identity is
    # published. The already-acknowledged launcher remains the session owner.
    read_gate, write_gate = os.pipe2(os.O_CLOEXEC)
    try:
        read_exec, write_exec = os.pipe2(os.O_CLOEXEC)
    except OSError:
        os.close(read_gate)
        os.close(write_gate)
        raise
    try:
        child = os.fork()
    except OSError:
        for descriptor in (read_gate, write_gate, read_exec, write_exec):
            os.close(descriptor)
        raise
    if child == 0:
        os.close(write_gate)
        os.close(read_exec)
        try:
            if os.read(read_gate, 1) == b"1":
                os.close(read_gate)
                os.execv(target_argv[0], target_argv)
        except (OSError, ValueError):
            pass
        # Successful exec closes this pipe. A failed exec must not yield a
        # seemingly valid executable RSS receipt for the Python fork stub.
        try:
            os.write(write_exec, b"1")
        except OSError:
            pass
        os._exit(125)
    os.close(read_gate)
    os.close(write_exec)
    admitted = False
    try:
        identity: dict[str, int | str] = {
            "kind": "MIR441LinuxMeasuredChildV1",
            "root_pid": launch["pid"],
            "root_start_ticks": launch["start_ticks"],
            "session_id": launch["session_id"],
            "child_pid": child,
            "child_start_ticks": start_ticks(child),
        }
        if os.getsid(child) != launch["session_id"]:
            raise ValueError("child session")
        write_exclusive_json(child_path, identity)
        if os.write(write_gate, b"1") != 1:
            raise OSError("child gate")
        admitted = True
    finally:
        os.close(write_gate)
        if not admitted:
            os.close(read_exec)
            os.waitpid(child, 0)
    try:
        waited, status, usage = os.wait4(child, 0)
        exec_failed = bool(os.read(read_exec, 1))
    finally:
        os.close(read_exec)
    if exec_failed or waited != child or usage.ru_maxrss <= 0:
        return 125
    if os.WIFEXITED(status):
        exit_status, signal = os.WEXITSTATUS(status), 0
    elif os.WIFSIGNALED(status):
        signal = os.WTERMSIG(status)
        exit_status = 128 + signal
    else:
        return 125
    write_exclusive_json(exit_path, dict(
        identity, kind="MIR441LinuxMeasuredChildExitV1", exit_status=exit_status,
        termination_signal=signal, maximum_rss_bytes=int(usage.ru_maxrss) * 1024,
    ))
    return exit_status


def main(argv: list[str]) -> int:
    if len(argv) < 4 or argv[0] != "--receipt":
        return 125
    receipt = Path(argv[1])
    measured = argv[2] == "--measure-child"
    separator = 3 if measured else 2
    if len(argv) <= separator + 1 or argv[separator] != "--":
        return 125
    target_argv = argv[separator + 1:]
    target = target_argv[0]
    if not os.path.isabs(target) or "\x00" in target:
        return 125
    try:
        os.setsid()
        pid = os.getpid()
        session_id = os.getsid(0)
        if session_id != pid:
            return 125
        receipt_value: dict[str, int | str] = {
            "kind": "MIR441LinuxNativeLaunchV1",
            "pid": pid,
            "session_id": session_id,
            "start_ticks": start_ticks(pid),
        }
        write_exclusive_json(
            receipt,
            receipt_value,
        )
        ack_value = dict(receipt_value)
        ack_value["kind"] = "MIR441LinuxNativeAckV1"
        if not wait_for_ack(ack_value):
            return 125
        if measured:
            return measure_child(receipt, receipt_value, target_argv)
        os.execv(target, target_argv)
    except (OSError, UnicodeError, ValueError):
        return 125
    raise AssertionError("unreachable")


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
