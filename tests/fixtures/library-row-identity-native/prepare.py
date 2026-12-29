"""Prepare the exact Library row-identity native packet without running Factorio."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO / "tools"))
import package

HEAD = "d0fc76e8b5b0e5e9dae037254ce18c0b43756f75"
BASE = "2.0.77"
ENGINE = "D3BCFCA4DBEE407D472013B745CE2445D34AF6F021AACC5753EE0DAC54B56B0B"
BASE_SHA = "FE566A0B08B331D7CFBD13A5857D7F6F2414591EFA26723A6F8DBD3781AC4786"
MIR, VERSION = "more-infinite-research", "5.0.20066"
ACTOR, ACTOR_VERSION = "a-mir-fixture-library-row-identity", "0.1.2"
FILES = ("info.json", "rows.lua", "data.lua", "data-final-fixes.lua", "control.lua")
TOOLS = {
    "tools/Invoke-NativeFixture.ps1": "8890B1CC920E6C8F667DAA1266820E0FB4A185FF12347FD56E49E6488A17FE7C",
    "tools/Invoke-MultiplayerFixture.ps1": "E0CA6B7B668804A3D87684B093C7398E1222F0300BB3B88FFB5605D410305DD3",
    "tools/Invoke-LibraryNativeInput.ps1": "A4404BAE6ADCAD88ADFD0C949FA415DFA3D91DF916724ED186834D45F142B366",
    "tools/lib/validation/responsive-menu/OwnedMenuWindow.ps1": "16690F31241D232BF8161F40854EB33CCDE176ADA6AF11A11CA0ABE2CF344583",
    "tools/lib/validation/LoopbackRcon.ps1": "077C58CA71B28DB27B11C7DF2B0C0E12FA283F1E5512A19F6E3BB748F2D40ABF",
}


def digest(path):
    return sha256(path.read_bytes()).hexdigest().upper()


def write_json(path, value):
    with path.open("x", encoding="utf-8", newline="\n") as output:
        output.write(json.dumps(value, indent=2, sort_keys=True) + "\n")


def write_actor(output):
    name = f"{ACTOR}_{ACTOR_VERSION}"
    body = {f"{name}/{file}": (HERE / file).read_bytes() for file in FILES}
    archive_path = output / (name + ".zip")
    with ZipFile(archive_path, "x") as archive:
        for member, contents in body.items():
            entry = ZipInfo(member, date_time=(2026, 12, 30, 0, 0, 0))
            archive.writestr(entry, contents, compress_type=ZIP_DEFLATED)
    with ZipFile(archive_path) as archive:
        if archive.testzip() is not None or body != {name: archive.read(name) for name in archive.namelist()}:
            raise ValueError("fixture archive readback differs")
    return archive_path


def write_preview(output):
    source = REPO / "source"
    revision, raw = package.git_source(source, HEAD)
    if revision != HEAD:
        raise ValueError("preview requires the exact reviewed Library head")
    tree = subprocess.check_output(["git", "-C", str(REPO), "rev-parse", HEAD+":source"], text=True).strip()
    editions, edition_sha = package.read_editions(source, revision)
    info = json.loads(raw["info.json"])
    source_version = "5.0.21066"
    files = package.render_local_mir_target_version(raw, info["version"], source_version, info["name"])
    info["version"] = source_version
    files["info.json"] = (json.dumps(info, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    materialized, rows = package.members(source, committed_files=files, target="f200", editions=editions)
    if materialized["version"] != VERSION:
        raise ValueError("preview codec differs")
    root = f"{MIR}_{VERSION}"
    archive_path = output / (root + ".zip")
    record = package._write_build(archive_path, (root, rows, {
        "kind": "private-edition-preview", "archive": str(archive_path), "source_commit": revision, "source_tree": tree,
        "target": "f200", "edition_record_sha256": edition_sha, "version": VERSION, "source_version_override": source_version,
        "members": {name: {"sha256": package.digest(data), "bytes": len(data)} for name, data in rows},
    }))
    with ZipFile(archive_path) as archive:
        if archive.testzip() is not None or {f"{root}/{n}": d for n, d in rows} != {
            n: archive.read(n) for n in archive.namelist()
        }:
            raise ValueError("reviewed package readback differs")
    preview = output / (root + ".preview.json")
    write_json(preview, record)
    return archive_path, preview


def main(args):
    engine = args.engine.resolve(strict=True)
    base = engine.parents[2] / "data/base/info.json"
    if digest(engine) != ENGINE or digest(base) != BASE_SHA:
        raise ValueError("unexpected Windows Factorio 2.0.77 executable or Base data")
    if {file: digest(REPO / file) for file in TOOLS} != TOOLS:
        raise ValueError("one of the reviewed native tools differs")
    output = args.output.resolve()
    allowed = REPO / "build/tmp"
    if output == allowed or not output.is_relative_to(allowed):
        raise ValueError("choose a fresh directory below this checkout build/tmp")
    output.mkdir(parents=True, exist_ok=False)
    mir, preview = write_preview(output)
    fixture = write_actor(output)
    fixture_source = output / "fixture-source"
    fixture_source.mkdir()
    for name in FILES:
        (fixture_source / name).write_bytes((HERE / name).read_bytes())
    archives = {path.name: digest(path) for path in (mir, fixture)}
    profile = output / "seed-profile.json"
    write_json(profile, {"schema": 1, "kind": "mir-library-row-identity-native", "target": "f200",
                         "settings_mode": "Defaults", "engine": {"version": BASE, "sha256": ENGINE},
                         "mods": [{"name": name, "version": version, "enabled": True} for name, version in
                                  (("base", BASE), (ACTOR, ACTOR_VERSION), (MIR, VERSION))],
                         "archive_sha256": archives})
    prefix = "mirrowidentity-"
    a, b = prefix+"a", prefix+"b"
    long_161, long_200 = prefix+"c"*(161-len(prefix)), prefix+"d"*(200-len(prefix))
    packet = output / "packet.json"
    write_json(packet, {"kind": "MIRLibraryRowIdentityPreparedV1", "native_execution": False,
                        "reviewed_head": HEAD, "tools": TOOLS, "archives": archives,
                        "actor_members": {name: digest(HERE / name) for name in FILES},
                        "profile": {"path": str(profile), "sha256": digest(profile)},
                        "preview": {"path": str(preview), "sha256": digest(preview)},
                        "seed_runner_arguments": {"RepoRoot": str(REPO), "FactorioBin": str(engine), "ProfilePath": str(profile),
                                                  "CaseName": "library-row-identity-native", "FixtureSources": [str(fixture_source)],
                                                  "ActiveModsObserver": ACTOR, "ExpectedMIRArchiveSha256": archives[mir.name],
                                                  "ConsumerMarkers": ["MIR5_LIBRARY_IDENTITY_SEED"],
                                                  "CreateOnly": True, "Headless": True, "MaxNewOutputMiB": 64,
                                                  "ExpectedPeakMemoryMiB": 1024},
                        "client": {"locale": "en", "name": "MIR5English", "role": "client-en",
                                   "required": "independently admitted owned Windows interactive session"},
                        "expected_clicks": {"short": b, "161": long_161, "200": long_200, "queue": b, "persist": long_200},
                        "expected_queues": {"before_reorder": [a,b], "after_reorder": [b,a]},
                        "cold_focus": long_200})
    print(json.dumps({"path": str(packet), "sha256": digest(packet), "native_execution": False}, indent=2))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--engine", type=Path, required=True)
    cli.add_argument("--output", type=Path, required=True)
    main(cli.parse_args())
