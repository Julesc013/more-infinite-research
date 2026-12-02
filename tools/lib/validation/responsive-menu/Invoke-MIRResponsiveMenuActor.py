"""Observe an owned Linux Factorio main menu and its response to Settings."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import types


WIDTH, HEIGHT = 1280, 720
CLOCK = 1_000_000_000
POLL_SECONDS = 0.2
ROOT = Path(__file__).resolve().parents[4]
TOOL_NAMES = ("xtigervnc", "xauth", "probe_display", "xwd", "xwininfo", "xprop")
HELPERS = {
    "display": "tools/lib/validation/LinuxLibraryDisplay.py",
    "input": "tools/Invoke-LibraryNativeInputLinux.py",
    "window": "tools/lib/validation/LinuxLibraryWindow.py",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest().upper()


def sha(value):
    return isinstance(value, str) and re.fullmatch("[0-9A-F]{64}", value) is not None


def checked_bytes(path, expected, limit):
    require(path.is_absolute() and path.resolve(strict=True) == path and path.is_file(),
            "input path must be a resolved regular file")
    require(0 < path.stat().st_size <= limit, "input exceeds declared size")
    data = path.read_bytes()
    require(len(data) <= limit and digest(data) == expected, "input hash differs")
    return data


def load_helper(name, expected):
    path = ROOT / HELPERS[name]
    raw = checked_bytes(path, expected, 128 * 1024)
    module = types.ModuleType("mir_menu_" + name)
    module.__file__ = str(path)
    sys.modules[module.__name__] = module
    exec(compile(raw, str(path), "exec"), module.__dict__)
    return module


def tool_path(record):
    require(set(record) == {"path", "bytes", "sha256"}, "tool pin fields differ")
    path = Path(record["path"])
    require(path.is_absolute() and path.resolve(strict=True) == path and path.is_file(),
            "tool path must be a resolved regular file")
    with path.open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest().upper()
    require(path.stat().st_size == record["bytes"] and actual == record["sha256"],
            "tool bytes differ")
    return path


def validate_observer(observer, engine_sha):
    require(set(observer) == {"kind", "engine_sha256", "tools", "rectangles",
                             "main", "settings", "click"}, "observer fields differ")
    require(observer["kind"] == "MIRLinuxResponsiveMenuObserverV1"
            and sha(engine_sha) and observer["engine_sha256"] == engine_sha, "observer engine differs")
    require(set(observer["tools"]) == set(TOOL_NAMES), "observer tool set differs")
    require(len(observer["rectangles"]) == 3, "three label regions per screen required")
    for left, top, right, bottom, cutoff, light in observer["rectangles"]:
        require(all(type(v) is int for v in (left, top, right, bottom, cutoff))
                and 0 <= left < right <= WIDTH and 0 <= top < bottom <= HEIGHT
                and right - left <= 128 and bottom - top <= 48
                and 0 < cutoff < 255 and type(light) is bool, "invalid label region")
    for state in ("main", "settings"):
        require(len(observer[state]) == 3 and all(sha(value) for value in observer[state]),
                "invalid expected label hashes")
    require(all(a != b for a, b in zip(observer["main"], observer["settings"])),
            "menu and response labels must differ")
    x, y = observer["click"]
    require(type(x) is int and type(y) is int and 2 <= x < WIDTH-2 and 2 <= y < HEIGHT-2,
            "Settings click is outside the owned client")


def read_observer(pin, engine_sha):
    require(set(pin) == {"path", "sha256"}, "observer pin fields differ")
    observer = json.loads(checked_bytes(Path(pin["path"]), pin["sha256"], 32 * 1024))
    validate_observer(observer, engine_sha)
    return observer


def label_hashes(raw, window, rectangles):
    width, _, pixels = window.parse_xwd(raw, [0, 0, WIDTH, HEIGHT])
    hashes = []
    for left, top, right, bottom, cutoff, light in rectangles:
        ink = bytearray()
        for y in range(top, bottom):
            first = (y * width + left) * 4
            for offset in range(first, first + (right - left) * 4, 4):
                blue, green, red = pixels[offset:offset + 3]
                luma = (29 * blue + 150 * green + 77 * red + 128) >> 8
                ink.append(int((luma >= cutoff) == light))
        hashes.append(digest(ink))
    return hashes


def command(args, env):
    return subprocess.check_output(args, env=env, timeout=5)


def find_window(client, tools, env):
    tree = command([tools["xwininfo"], "-root", "-tree"], env).decode()
    owned = []
    for wid in re.findall(r'(?m)^\s*(0x[0-9a-f]+)\s+"Factorio[^"]*"', tree):
        prop = command([tools["xprop"], "-id", wid, "_NET_WM_PID"], env).decode()
        if prop.strip().endswith(f"= {client.pid}"):
            owned.append(int(wid, 16))
    require(len(owned) <= 1, "ambiguous owned Factorio window")
    return owned[0] if owned else None


def input_records(client, wid, engine, engine_sha, env, click):
    proc = Path(f"/proc/{client.pid}/stat").read_text().rsplit(")", 1)[1].split()
    require(int(proc[3]) == os.getsid(0), "Factorio left the governed session")
    boot = next(int(line.split()[1]) for line in Path("/proc/stat").read_text().splitlines()
                if line.startswith("btime "))
    started = datetime.fromtimestamp(boot + int(proc[19]) / os.sysconf("SC_CLK_TCK"), timezone.utc)
    started_utc = started.isoformat().replace("+00:00", "Z")
    binding = {"schema": 1, "kind": "MIRLinuxLibraryInputBindingV1", "role": "client-en",
               "process_id": client.pid, "session_id": int(proc[3]), "start_ticks": int(proc[19]),
               "engine_path": str(engine), "display": env["DISPLAY"], "xauthority": env["XAUTHORITY"],
               "window": wid, "bounds": [0, 0, WIDTH, HEIGHT]}
    spec = {"schema": 1, "kind": "MIRLibraryNativeInputV1", "action": "click", "role": "client-en",
            "process_id": client.pid, "process_start_utc": started_utc, "engine_sha256": engine_sha,
            "client_width": WIDTH, "client_height": HEIGHT, "x": click[0], "y": click[1]}
    return binding, spec


def retain_frame(root, name, raw, metadata, window, bounds):
    path = root / (name + ".png")
    png = window.xwd_to_png(raw, bounds)
    with path.open("xb") as stream:
        stream.write(png)
    metadata["capture"].update(path=str(path), sha256=digest(png))


def observe(client, launch, observer, tools, env, root, input_api, window, result):
    observation = {"status": "await-main-menu", "process_id": client.pid, "clock_frequency": CLOCK,
                   "launch_qpc": result["launch_before_qpc"], "claims_factorio_acceptance": False,
                   "poll_interval_milliseconds": round(POLL_SECONDS * 1000),
                   "observer_max_iteration_seconds": 0.0}
    result["observation"] = observation
    deadline = result["launch_before_qpc"] + launch["timeout_seconds"] * CLOCK
    x11 = None
    binding = None
    last = None
    try:
        while time.monotonic_ns() < deadline:
            require(client.poll() is None, "Factorio exited before Settings response")
            if binding is None:
                wid = find_window(client, tools, env)
                if wid is None:
                    time.sleep(POLL_SECONDS)
                    continue
                binding, click = input_records(client, wid, Path(launch["factorio_path"]),
                                               launch["factorio_sha256"], env, observer["click"])
                x11 = input_api.LinuxX11(binding)
                guard, final_hash = input_api.process_guard(click, binding)
                result.update(process_id=client.pid, process_start_utc=click["process_start_utc"])
                identity = {"process_id": client.pid, "handle": wid, "start_utc": click["process_start_utc"],
                            "width": WIDTH, "height": HEIGHT}
            input_api.verify_owned_window(click, binding, x11, guard)
            before = time.monotonic_ns()
            raw = command([tools["xwd"], "-id", hex(binding["window"])], env)
            after = time.monotonic_ns()
            input_api.verify_owned_window(click, binding, x11, guard)
            hashes = label_hashes(raw, window, observer["rectangles"])
            observed = time.monotonic_ns()
            observation["observer_max_iteration_seconds"] = max(
                observation["observer_max_iteration_seconds"], (observed-before)/CLOCK)
            frame = {"capture": {"window": identity, "method": "owned-x11-xwd-client",
                                 "capture_started_qpc": before, "capture_completed_qpc": after},
                     "label_sha256": hashes, "observed_qpc": observed}
            state = "settings" if "action" in observation else "main"
            if hashes != observer[state]:
                last = (raw, frame)
                time.sleep(POLL_SECONDS)
                continue
            require(observed <= deadline, "Settings observation exceeded timeout")
            retain_frame(root, state, raw, frame, window, binding["bounds"])
            if state == "main":
                observation["first_menu"] = frame
                events = input_api.perform(click, binding, x11, guard)
                observation["action"] = {"kind": "owned-window-settings-click", "process_id": client.pid,
                                         "window_handle": binding["window"], "posted_qpc": time.monotonic_ns(),
                                         "x": click["x"], "y": click["y"], "events": events}
                observation["status"] = "await-settings-response"
            else:
                final_hash()
                observation["response"] = frame
                observation["confirmed_response_seconds"] = (observed-result["launch_before_qpc"])/CLOCK
                observation["status"] = "owned-menu-settings-response-observed"
                input_api.request_owned_window_close(click, binding, x11, guard)
                require(client.wait(timeout=6) == 0, "Factorio did not close cleanly")
                return
        if last is not None:
            retain_frame(root, "unrecognized", *last, window, binding["bounds"])
            result["last_frame"] = last[1]
        raise TimeoutError("owned Settings response was not observed")
    finally:
        if x11 is not None:
            x11.close()


def run(launch, root, result):
    observer = read_observer(launch["linux_observer"], launch["factorio_sha256"])
    tools = {name: tool_path(pin) for name, pin in observer["tools"].items()}
    modules = {name: load_helper(name, launch["helper_sha256"][name]) for name in HELPERS}
    display = modules["display"]
    engine = Path(launch["factorio_path"])
    require(engine.is_absolute() and engine.resolve(strict=True) == engine,
            "engine path must be resolved")
    with engine.open("rb") as stream:
        require(hashlib.file_digest(stream, "sha256").hexdigest().upper() == launch["factorio_sha256"],
                "engine bytes differ")
    require(type(launch["timeout_seconds"]) is int and 1 <= launch["timeout_seconds"] <= 300,
            "launch timeout differs")

    # The existing display owner needs one short checkout-local directory.
    parent = ROOT / "build/p"
    parent.mkdir(parents=True, exist_ok=True)
    require(parent.resolve() == parent, "private display parent is aliased")
    with tempfile.TemporaryDirectory(prefix="menu-", dir=parent) as temp:
        role_root = Path(temp)
        role_root.chmod(0o700)
        plan = {"schema": 1, "kind": display.PLAN_KIND, "role": "client-en",
                "geometry": [WIDTH, HEIGHT], "role_root": str(role_root),
                "deadline_seconds": launch["timeout_seconds"] + 20,
                **{name: observer["tools"][name] for name in ("xtigervnc", "xauth", "probe_display")}}
        state = None
        client = None
        try:
            state = display.start_display(display.validate_plan(plan, ROOT))
            env = dict(os.environ, DISPLAY=state.plan.display, XAUTHORITY=str(state.plan.authority))
            with (root/"factorio.stdout").open("xb") as stdout, (root/"factorio.stderr").open("xb") as stderr:
                result["launch_before_qpc"] = time.monotonic_ns()
                # The existing governor accounts for children in the actor's session.
                client = subprocess.Popen([engine, *launch["arguments"]], env=env, stdin=subprocess.DEVNULL,
                                          stdout=stdout, stderr=stderr)
                result["launch_after_qpc"] = time.monotonic_ns()
            observe(client, launch, observer, tools, env, root, modules["input"], modules["window"], result)
        finally:
            try:
                if client is not None and client.poll() is None:
                    client.terminate()
                    try:
                        client.wait(timeout=3)
                    except subprocess.TimeoutExpired:
                        client.kill()
                        client.wait(timeout=3)
            finally:
                if state is not None:
                    result["display_cleanup"] = display.stop_display(state, "stop")
                log = role_root / "display.log"
                if log.is_file():
                    with log.open("rb") as stream:
                        (root/"display.log").write_bytes(stream.read(64 * 1024))
        require(result["display_cleanup"]["status"] == "stop"
                and not result["display_cleanup"]["cleanup_errors"], "private display cleanup failed")
    end = time.monotonic_ns()
    result["shutdown_cleanup_seconds"] = (end-result["observation"]["response"]["observed_qpc"])/CLOCK
    result["full_engine_cycle_seconds"] = (end-result["launch_before_qpc"])/CLOCK


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--launch-spec", type=Path, required=True)
    parser.add_argument("--expected-sha256", required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    args = parser.parse_args()
    output = args.output_root
    require(output.is_absolute() and output.parent.resolve(strict=True) == output.parent,
            "output root must have a resolved parent")
    output.mkdir(mode=0o700)
    result = {"kind": "MIRDirectLibraryOwnedMenuObservationV1", "status": "failed",
              "clock_frequency": CLOCK, "claims_library_selection_validation": False,
              "claims_final_acceptance": False, "launch_spec_sha256": args.expected_sha256}
    try:
        launch = json.loads(checked_bytes(args.launch_spec, args.expected_sha256, 32 * 1024))
        require(set(launch) == {"kind", "factorio_path", "factorio_sha256", "arguments", "engine_current_log",
                                "timeout_seconds", "linux_observer", "helper_sha256"}
                and launch["kind"] == "MIRDirectLibraryOwnedMenuLaunchV1", "launch spec differs")
        result["factorio_sha256"] = launch["factorio_sha256"]
        run(launch, output, result)
        result["status"] = "observed-response-awaiting-parent-selection-validation"
    except Exception as error:
        result["error"] = str(error)[:512]
    with (output/"actor-result.json").open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2)
    return int(result["status"] == "failed")


if __name__ == "__main__":
    sys.exit(main())
