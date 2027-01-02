"""Add the committed foreign-choice companion to an existing exact round-trip packet."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from prepare import PHASES, REPO, digest, git, pack_actor, require, verified, write_json

NAME = "aaa-mir-board-foreign-choice"
VERSION = "0.1.0"


def prepare(args):
    revision = git("rev-parse", "--verify", f"{args.revision}^{{commit}}").decode().strip()
    require(revision == args.revision, "provide a full committed revision")
    plan = json.loads(verified(args.plan, args.plan_sha))
    require(plan["kind"] == "MIRWoodenBoardPaidRoundtripPlanV1" and not plan.get("foreign_choice"),
            "provide the unmodified paid round-trip packet")
    profiles = {}
    for phase in PHASES:
        arm = plan["phases"][phase]
        verified(Path(arm["archive"]), arm["archive_sha256"])
        profile = json.loads(verified(Path(arm["profile"]), arm["profile_sha256"]))
        names = {row["name"]: row["version"] for row in profile["mods"] if row["enabled"]}
        require(names.get("base") == "2.1.23" and names.get("angelsrefining") == "2.1.3"
                and NAME not in names, "unexpected exact Angel selection")
        profiles[phase] = profile
    verified(Path(plan["mir_archive"]), plan["mir_sha256"])
    output = args.output.resolve()
    projection = output / "companion"
    projection.mkdir(parents=True)
    mapping = {}
    for member in ("info.json", "control.lua"):
        source = (HERE / member).relative_to(REPO).as_posix()
        blob = f"{revision}:{source}"
        raw = git("show", blob)
        (projection / member).write_bytes(raw)
        mapping[member] = {"revision": revision, "path": source, "blob": git("rev-parse", blob).decode().strip(),
                           "sha256": digest(raw), "bytes": len(raw)}
    info = json.loads((projection / "info.json").read_bytes())
    require((info["name"], info["version"]) == (NAME, VERSION), "unexpected companion metadata")
    archive = output / f"{NAME}_{VERSION}.zip"
    archive_sha = pack_actor(projection, archive, mapping)
    for phase, profile in profiles.items():
        profile["mods"].append({"name": NAME, "version": VERSION, "enabled": True})
        profile["archive_sha256"][archive.name] = archive_sha
        profile_path = output / f"{phase}.json"
        plan["phases"][phase].update(profile=str(profile_path), profile_sha256=write_json(profile_path, profile))
    plan["foreign_choice"] = {"archive": str(archive), "sha256": archive_sha, "projection": str(projection),
                              "members": mapping, "original_plan_sha256": args.plan_sha.upper()}
    path = output / "plan.json"
    print(json.dumps({"plan": str(path), "sha256": write_json(path, plan)}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--plan-sha", required=True)
    parser.add_argument("--output", type=Path, required=True)
    prepare(parser.parse_args())
