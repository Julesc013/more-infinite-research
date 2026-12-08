"""Bind the fresh seed receipt to a new exact reviewed graphical packet.

Does not launch, activate the library or submit a dispatcher request.
Run only in the designated owned packet directory after seed qualification.
"""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import zipfile


ID = "mir558-library-mode-jules-r05"
SEAL = Path("/mnt/files/mir5-native/mir533-f210-views-jules-r01/verified-published-library-views.zip")
SEAL_SHA = "46C2E464A0CA068CD8A8B5F5DF2795489A93F97D6B81274314DCDD56BE5F2A0C"
RUNNER = Path("/home/jules/.local/state/mir/qualification/mir523-editor-cold-r02/checkout")
LIBRARY = Path("/home/shared/Projects/Factorio/MIR/testmods/2.1")
RESULT = Path("/home/jules/.local/state/mir/native-dispatch-results") / ID
MIR = "15BE14DCF6BF19A123CC5A663E99D3AF1D8F5AAACD3CEB46A05CA92B8879C7E2"
ACTIVE = {"base": "2.1.24", "mir-fixture-mir5-active-mods-observer": "0.1.0",
          "mir-fixture-library-mode-native": "0.1.0", "more-infinite-research": "5.0.21058"}
STEPS = [f"{role}-{step}" for role in ("en", "de")
         for step in ("intro", "library", "focus", "query", "mode-open", "mode-choice")] + ["en-restart", "de-restart"]


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()


def pin(p):
    p = p.resolve(strict=True)
    assert p.is_file() and not p.is_symlink()
    return {"path": str(p), "bytes": p.stat().st_size, "sha256": sha(p)}


def write(path, value):
    with path.open("x", encoding="utf8") as f:
        f.write(json.dumps(value, indent=2) + "\n")
    return pin(path)


def git(*args):
    return subprocess.check_output(["git", "-C", str(RUNNER), *args], text=True).strip()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seed-profile-only", action="store_true")
    p.add_argument("--seed", type=Path)
    p.add_argument("--seed-result", type=Path)
    p.add_argument("--review-reference")
    a = p.parse_args()
    root = Path(__file__).resolve().parent
    assert root == RUNNER / "build/p" / ID and sha(SEAL) == SEAL_SHA
    assert not any((root / n).exists() for n in ("packet.json", "profile.json", "storage.json", "Launch-Transient.sh", "policy.json"))
    assert not RESULT.exists() and not git("status", "--porcelain")
    candidate = root / "archives/more-infinite-research_5.0.21058.zip"
    fixture = root / "archives/mir-fixture-library-mode-native_0.1.0.zip"
    observer = LIBRARY / "mir-fixture-mir5-active-mods-observer_0.1.0.zip"
    assert sha(candidate) == MIR
    with zipfile.ZipFile(fixture) as z:
        members = {Path(n).name: z.read(n) for n in z.namelist() if not n.endswith("/")}
    assert members == {x.name: x.read_bytes() for x in (root / "seed").iterdir() if x.is_file()}
    with zipfile.ZipFile(SEAL) as z:
        old = json.loads(z.read("scheduler/packet.json"))
    reused = {}
    for name in ("engine", "base_info", "python", "probe_display", "xtigervnc", "xauth", "config_template",
                 "xwininfo", "xprop", "xwd", "display_cli", "input_cli", "capture_cli", "observe_command", "rcon_helper"):
        row = old[name]
        assert pin(Path(row["path"])) == row, f"retained {name} differs"
        reused[name] = row
    # Validate the actual retained leaf's text admission before any launch.
    # R04's exact-ID input was refused by its narrower historical alphabet.
    query = "gear"
    spec = importlib.util.spec_from_file_location("mir_retained_input_admission", reused["input_cli"]["path"])
    input_leaf = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(input_leaf)
    input_leaf.validate_spec({"schema": 1, "kind": "MIRLibraryNativeInputV1", "role": "client-en", "process_id": 1,
        "process_start_utc": "1970-01-01T00:00:00Z", "engine_sha256": reused["engine"]["sha256"],
        "action": "text", "client_width": 1280, "client_height": 720, "text": query})
    assert sha(observer) == "A15A7D628D66953D2E0C4D4FA288F47CBF9C5678327C7EB3D23ADB5DC78331C0"
    archives = [pin(candidate), pin(fixture), pin(observer)]
    profile_value = {"schema": 1, "kind": "mir558-library-mode-native",
        "target": "f210", "factorio_line": "2.1", "engine": {"version": "2.1.24", "sha256": reused["engine"]["sha256"]},
        "settings_mode": "Defaults", "mods": [{"name": k, "version": v, "enabled": True} for k, v in ACTIVE.items()],
        "archive_sha256": {Path(row["path"]).name: row["sha256"] for row in archives}}
    if a.seed_profile_only:
        assert not (a.seed or a.seed_result or a.review_reference)
        print(json.dumps(write(root / "seed-profile.json", profile_value)))
        return
    assert a.seed and a.seed_result and a.review_reference
    seed, receipt = pin(a.seed), pin(a.seed_result)
    observed = json.loads(a.seed_result.read_bytes())
    marker = observed["create"]["consumers"]["MIR5_LIBRARY_MODE_SEED"]
    assert observed["status"] == "passed-private-native-runtime-load-only" and observed["seed_sha256"] == seed["sha256"]
    assert marker["status"] == "passed" and marker["origin"] == "fixture-seeded-no-lab" and marker["row"] == "recipe-prod-research_gears-1"
    assert marker["engine"] == "2.1.24" and marker["mir"] == "5.0.21058" and abs(marker["progress"] - .27) < 1e-9
    for location, peak in (("/", 192), ("/home", 224)):
        usage = os.statvfs(location)
        assert usage.f_bavail * usage.f_frsize >= 3 * 1024**3 + peak * 1024**2, f"reserve unavailable {location}"
    profile = write(root / "profile.json", profile_value)
    context = RUNNER / "build/tmp" / ID
    data = RESULT / "data"
    mount = subprocess.check_output(["findmnt", "-T", str(RUNNER), "-n", "-o", "ID,MAJ:MIN,FSTYPE,TARGET"], text=True).split()
    assert mount == ["55", "8:3", "ext4", "/home"]
    storage = write(root / "storage.json", {"schema": 1, "execution_account": "jules", "roots": [
        {"role": role, "path": str(path), "mount_id": 55, "device": "8:3", "filesystem_type": "ext4", "mount_point": "/home",
         "peak_new_bytes": size * 1024**2, "reserve_bytes": 3 * 1024**3}
        for role, path, size in (("control", context, 32), ("data", data, 184), ("library", LIBRARY, 8))]})
    packet = {"schema": 1, "kind": "MIR558LibraryModePacketV1", "runner": str(RUNNER),
        "source_head": git("rev-parse", "HEAD"), "source_tree": git("rev-parse", "HEAD^{tree}"), "owner_sha256": sha(root / "Invoke-LibraryMode.ps1"),
        "player_archive_sha256": MIR, "context_root": str(context), "data_root": str(data), "root": str(data / "case"),
        "result": str(RESULT / "result.json"), "library": str(LIBRARY), "archive_root": str(root / "archives"),
        "profile": profile, "seed": seed, "seed_result": receipt, "storage_plan": storage,
        "active_mods": ACTIVE, "ordinary_steps": STEPS, "query": query,
        "staging_archives": archives[:2], "archives": [{**r, "path": str(LIBRARY / Path(r["path"]).name)} for r in archives],
        "display_module_sha256": old["display_module_sha256"], "window_module_sha256": old["window_module_sha256"], **reused}
    for key, name in (("actor", "Run-LibraryMode.py"), ("retained_actor", "Run-ImportedPersonalViews.py"),
                      ("retained_binder", "Bind-PersonalViews.py"), ("point_reviewer", "Review-Point.py"),
                      ("observe_lua", "Observe-Library.lua"), ("save_probe", "Save-Library.lua"),
                      ("confirm_console", "Confirm-LibraryConsole.ps1")):
        packet[key] = pin(root / name)
    packet["pins"] = list({row["path"]: row for row in [*reused.values(), *archives, profile, storage, seed, receipt,
        *(packet[k] for k in ("actor", "retained_actor", "retained_binder", "point_reviewer", "observe_lua", "save_probe", "confirm_console"))]}.values())
    packet_pin = write(root / "packet.json", packet)
    exit_recorder = RUNNER / "tools/commands/workspace/Record-MIRGunmetalNativeExit.sh"
    launcher = root / "Launch-Transient.sh"
    with launcher.open("x", encoding="utf8") as f:
        f.write(f'''#!/usr/bin/bash
set -euo pipefail
test "$(id -un)" = jules
if pgrep -x factorio >/dev/null; then exit 1; fi
printf '%s  %s\\n' {packet_pin['sha256']} {root/'packet.json'} {packet['owner_sha256']} {root/'Invoke-LibraryMode.ps1'} {sha(exit_recorder)} {exit_recorder} | sha256sum --check --strict -
mkdir -m 700 -- {RESULT}
exec systemd-run --user --unit=mir-native --collect --property=Type=exec --property=MemoryMax=infinity --property=TasksMax=256 --property=RuntimeMaxSec=1000 --property=TimeoutStopSec=15 --property=KillMode=control-group --setenv=MIR_NATIVE_USE_HOST_MEMORY=1 --setenv=LP_NUM_THREADS=2 --setenv=PYTHONDONTWRITEBYTECODE=1 "--property=ExecStopPost=/usr/bin/bash {exit_recorder} {packet_pin['sha256']}" /usr/bin/pwsh -NoLogo -NoProfile -NonInteractive -File {root/'Invoke-LibraryMode.ps1'} -PacketPath {root/'packet.json'} -ExpectedPacketSha256 {packet_pin['sha256']}
''')
    launcher.chmod(0o700)
    write(root / "policy.json", {"schema": 1, "kind": "MIRGunmetalNativeDispatcherPolicyV1", "execution_account": "jules",
        "native_unit": "mir-native.service", "allowed_checkout_root": str(RUNNER), "allowed_result_root": str(RESULT.parent),
        "spool_root": "/home/jules/.local/state/mir/cap523-native-dispatch-spool-r01", "shared_library_roots": [str(LIBRARY)],
        "approval": {"request_id": ID, "packet_relative_path": str((root / "packet.json").relative_to(RUNNER)),
            "packet_sha256": packet_pin["sha256"], "launcher_relative_path": str(launcher.relative_to(RUNNER)),
            "launcher_sha256": sha(launcher), "result_path": str(RESULT / "result.json"), "result_kind": "MIR558LibraryModeOwnerResultV1",
            "result_status": "passed", "owner": "jules", "execution_class": "functional-not-timing",
            "review_reference": a.review_reference, "reviewed_by": "MIR coordinator (Codex)"}})
    print(json.dumps(packet_pin))


if __name__ == "__main__":
    main()
