"""Project the committed actor and pin three profiles for the existing native runner."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
ACTOR = "mir-fixture-bob-electronics-paid-roundtrip"
PREVIOUS_ACTOR = "mir-fixture-bob-electronics-paid"
MIR = "more-infinite-research"
MIR_VERSION = "5.0.21067"
OBSERVER = "mir-fixture-mir5-active-mods-observer"
PHASES = {"source": "0.1.0", "hold": "0.2.0", "return": "0.3.0"}
REQUIRED = {"base": "2.1.23", "bobelectronics": "3.0.1", "bobtech": "3.0.0",
            "angelssmelting": "2.1.1", OBSERVER: "0.1.0"}


def require(value, explanation):
    if not value:
        raise ValueError(explanation)


def digest(raw):
    return sha256(raw).hexdigest().upper()


def verified(path, expected):
    raw = path.read_bytes()
    require(digest(raw) == expected.upper(), f"SHA-256 differs for {path}")
    return raw


def git(*args):
    return subprocess.check_output(["git", "-C", str(REPO), *args])


def write_json(path, value):
    data = (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()
    with path.open("xb") as output:
        output.write(data)
    return digest(data)


def make_projection(phase, revision, destination):
    root = HERE.relative_to(REPO).as_posix()
    mapping = {}
    destination.mkdir(parents=True)
    for output, source in {"info.json": f"phases/{phase}/info.json",
                           "control.lua": "control.lua", "data-final-fixes.lua": "data-final-fixes.lua"}.items():
        source = f"{root}/{source}"
        blob = f"{revision}:{source}"
        content = git("show", blob)
        mapping[output] = {"revision": revision, "path": source,
                           "blob": git("rev-parse", blob).decode().strip(),
                           "sha256": digest(content), "bytes": len(content)}
        (destination / output).write_bytes(content)
    info = json.loads((destination / "info.json").read_bytes())
    require(info["name"] == ACTOR and info["version"] == PHASES[phase], "unexpected fixture metadata")
    return mapping


def pack_actor(projection, path, mapping):
    subprocess.run([sys.executable, "-B", str(REPO / "tools/package.py"), "--source", str(projection),
                    "--output", str(path)], cwd=REPO, check=True, stdout=subprocess.DEVNULL)
    with ZipFile(path) as archive:
        require(set(archive.namelist()) == {f"{path.stem}/{name}" for name in mapping},
                "fixture ZIP member set differs")
        for name, item in mapping.items():
            content = archive.read(f"{path.stem}/{name}")
            require(digest(content) == item["sha256"] and len(content) == item["bytes"],
                    f"fixture ZIP differs from committed member {name}")
    return digest(path.read_bytes())


def prepare(args):
    revision = git("rev-parse", "--verify", f"{args.revision}^{{commit}}").decode().strip()
    require(revision == args.revision and re.fullmatch(r"[a-f0-9]{40}", revision), "provide the full committed revision")
    profile = json.loads(verified(args.profile, args.profile_sha256))
    require(profile.get("target") == "f210" and profile.get("factorio_line") == "2.1"
            and profile.get("settings_mode") == "Defaults", "requires an exact F210 Defaults profile")
    engine = profile["engine"]
    require(engine["version"] == "2.1.23" and re.fullmatch(r"[A-Fa-f0-9]{64}", engine["sha256"]),
            "requires exact Factorio 2.1.23 metadata")
    selected = [row for row in profile["mods"] if row["enabled"]]
    names = {row["name"]: row["version"] for row in selected}
    require(len(names) == len(selected) and all(names.get(name) == version for name, version in REQUIRED.items())
            and {"angelsbioprocessing", "angelspetrochem", "angelsrefining"} <= names.keys()
            and names.get("space-age", "2.1.23") == "2.1.23",
            "requires the known full Base or Space Age board selection")
    archive_pins = profile["archive_sha256"]
    for name, version in names.items():
        if name not in {"base", "space-age", "quality", "elevated-rails", MIR, PREVIOUS_ACTOR}:
            require(re.fullmatch(r"[A-Fa-f0-9]{64}", archive_pins.get(f"{name}_{version}.zip", "")),
                    f"missing archive digest for {name}")
    require(ACTOR not in names, "provide the original combined profile")
    mir_name = f"{MIR}_{MIR_VERSION}.zip"
    require(args.mir.name == mir_name, "MIR candidate filename differs")
    mir_hash = digest(verified(args.mir, args.mir_sha256))
    with ZipFile(args.mir) as archive:
        info = json.loads(archive.read(f"{args.mir.stem}/info.json"))
        require(info["name"] == MIR and info["version"] == MIR_VERSION, "MIR archive metadata differs")
    profile["kind"] = "bob-electronics-paid-roundtrip"
    profile["mods"] = [row for row in profile["mods"] if row["name"] not in {MIR, PREVIOUS_ACTOR}]
    profile["mods"].append({"name": MIR, "version": MIR_VERSION, "enabled": True})
    profile["archive_sha256"] = {name: value for name, value in archive_pins.items()
                                 if not name.startswith((MIR + "_", PREVIOUS_ACTOR + "_"))}
    profile["archive_sha256"][mir_name] = mir_hash
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    phases = {}
    previous = None
    for phase, version in PHASES.items():
        root = output / phase
        projection = root / "fixture"
        mapping = make_projection(phase, revision, projection)
        archive_path = root / f"{ACTOR}_{version}.zip"
        actor_hash = pack_actor(projection, archive_path, mapping)
        selection = deepcopy(profile)
        selection["mods"].append({"name": ACTOR, "version": version, "enabled": True})
        selection["archive_sha256"][archive_path.name] = actor_hash
        profile_path = root / "profile.json"
        phases[phase] = {"fixture": str(projection), "archive": str(archive_path), "archive_sha256": actor_hash,
                         "members": mapping, "profile": str(profile_path),
                         "profile_sha256": write_json(profile_path, selection), "previous_phase": previous}
        previous = phase
    path = output / "plan.json"
    record = {"kind": "MIRWoodenBoardPaidRoundtripPlanV1", "native_execution": False, "case": profile["kind"],
              "fixture_revision": revision, "profile_template_sha256": args.profile_sha256.upper(),
              "engine": engine, "mir_archive": str(args.mir.resolve()), "mir_sha256": mir_hash, "phases": phases}
    print(json.dumps({"plan": str(path), "sha256": write_json(path, record)}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--profile", type=Path, required=True)
    parser.add_argument("--profile-sha256", required=True)
    parser.add_argument("--mir", type=Path, required=True)
    parser.add_argument("--mir-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    prepare(parser.parse_args())
