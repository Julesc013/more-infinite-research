"""Compose and verify a late ceiling hold or return using the paid metals fixture."""
import argparse
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from types import SimpleNamespace
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import prepare as metals

CASE = "bob-angel-f210-metals-ceiling"
BASE_ACTOR = metals.ACTOR_VERSION
ACTORS = {"hold": "0.2.1", "return": "0.2.2"}
MIR = metals.CANDIDATE
TIN = metals.technology_id("tin")
need, digest, write_json = metals.need, metals.digest, metals.write_json
HERE = Path(__file__).resolve().parent
ROOT = metals.REPO


def checked_packet(path, sha):
    digest(path, sha.upper())
    return json.loads(path.read_bytes())


def checked_save(result_path, result):
    save = result_path.parent / "write-data/saves/mir5-native-complete.zip"
    return {"path": str(save), "sha256": digest(save, result["reloads"][-1]["save_sha256"])}


def score(evidence, form, phase):
    hold = phase == "hold"
    need((evidence["profile"], evidence["mode"], evidence["actor"], evidence["mir"]) ==
         (form, phase, ACTORS[phase], MIR), "native overlay identity differs")
    metals.score_outputs(evidence["previous_outputs"], False)
    metals.score_outputs(evidence["successor_outputs"], True)
    for key, level, reward in (("affected", 2, .02), ("unrelated", 1, 0)):
        state = evidence[key]
        metals.score_bonus(state["bonuses"], reward)
        metals.score_holders(state["historical_holders"], form)
        expected_caps = {route: (5 if hold and route.endswith("-2") else 3)
                         for metal in metals.METALS for route in metals.route_names(metal)}
        need(state["ceilings"] == expected_caps and state["rows"].keys() == set(metals.METALS),
             "actual final recipe caps or admitted technology set differs")
        for metal in metals.METALS:
            row = state["rows"][metal]
            expected = {"id": metals.technology_id(metal), "creator": metals.MIR, "enabled": not hold, "hidden": False,
                        "level": level, "price": 32 if level == 2 else 16, "max": 3}
            need(all(row[field] == value for field, value in expected.items()), "native research identity or cap flag differs")
            need(metals.near(row["saved"], 1 / 32 if metal == "tin" and level == 2 else 0),
                 "genuine paid tin fraction changed")
    player, foreign = evidence["player_queue"], evidence["foreign_queue"]
    need(player["names"] == ["landfill"] and metals.near(player["progress"], 0)
         and foreign["names"] == ["automation", "landfill"] and metals.near(foreign["progress"], .1),
         "unrelated queued work or real foreign payment differs")


def verify_result(plan, arm, result_path, expected_sha=None):
    result_sha = digest(result_path, expected_sha.upper() if expected_sha else None)
    result = json.loads(result_path.read_bytes())
    expected = plan["archives"][MIR]["sha256"]
    passive = plan["dependency_sha256"][f"{metals.PASSIVE}_{metals.availability.PASSIVE_VERSION}.zip"]
    predecessor = arm["protected_input"]
    need(result["status"] == "passed-private-native-fixture" and result["case"] == CASE
         and result["source_dirty"] is False and result["headless_requested"] is True
         and result["harness_sha256"] == plan["runner_sha256"] in metals.availability.RUNNERS and result["engine"]["sha256"] == plan["engine_sha256"]
         and result["profile"]["sha256"] == arm["profile_sha256"] and result["mir_archive"]["sha256"] == expected
         and len(result["fixtures"]) == 2 and {item["sha256"] for item in result["fixtures"]} == {plan["actor"]["sha256"], passive}
         and result["library_control_restoration"]["status"] == "restored-direct-library-controls"
         and result["input_save_byte_identical"] is True and result["input_save"]["sha256"] == predecessor["sha256"]
         and Path(result["input_save"]["path"]).samefile(predecessor["path"]), "custody or exact native input differs")
    digest(Path(predecessor["path"]), predecessor["sha256"])
    initial = result["initial"]
    need((initial["case"], initial["stage"], initial["status"], initial["on_load_read_only"]) ==
         (CASE, "initial", "passed", False), "initial native overlay observation differs")
    score(initial["witnesses"], arm["form"], arm["phase"])
    save = checked_save(result_path, result)
    stages = [result["production"]]
    need([row["ordinal"] for row in result["reloads"]] == [1, 2], "two independent cold loads required")
    for reload in result["reloads"]:
        reading = reload["result"]
        need(reload["save_byte_identical"] is True and reload["save_sha256"] == save["sha256"]
             and (reading["case"], reading["stage"], reading["status"], reading["on_load_read_only"]) ==
             (CASE, "reload", "passed", True) and reading["witnesses"] == initial["witnesses"],
             "cold read changed the overlay observation or save")
        stages.append(reload["stage"])
    need(len({stage["log"] for stage in stages}) == 3, "expected three independent native logs")
    for stage in stages:
        digest(Path(stage["log"]), stage["log_sha256"])
        need(stage["loaded_selection"] == arm["selected"], "a native stage loaded a different selected mod closure")
    return {"result_sha256": result_sha, "save": save["path"], "save_sha256": save["sha256"],
            "cold_reads": 2, "phase": arm["phase"], "form": arm["form"], "release_qualification": False}


def project_actor(root, base_actor, phase):
    archive = Path(base_actor["path"])
    digest(archive, base_actor["sha256"])
    actor_base = f"{metals.ACTOR}_{BASE_ACTOR}"
    need(archive.name == actor_base + ".zip", "expected the versioned paid casting observer")
    with ZipFile(archive) as z:
        need(set(z.namelist()) == {f"{actor_base}/{name}" for name in metals.MEMBERS}, "unexpected base observer members")
        members = {name: z.read(f"{actor_base}/{name}") for name in metals.MEMBERS}
    for name, raw in members.items():
        need(sha256(raw).hexdigest().upper() == base_actor["members"][name], "base actor raw member differs")
    metadata = json.loads(members["info.json"])
    need(metadata["version"] == BASE_ACTOR, "wrong source actor metadata")
    version = ACTORS[phase]
    metadata["version"] = version
    members["info.json"] = (json.dumps(metadata, indent=2) + "\n").encode()
    members["control.lua"] = (HERE / "ceiling_overlay_control.lua").read_text(encoding="utf-8").encode()
    if phase == "hold":
        members["data-final-fixes.lua"] = (HERE / "ceiling_overlay_data.lua").read_text(encoding="utf-8").encode()
    source = root / "actor"
    source.mkdir()
    actor_id = f"{metals.ACTOR}_{version}"
    output = root / (actor_id + ".zip")
    with ZipFile(output, "x") as z:
        for name, raw in members.items():
            (source / name).write_bytes(raw)
            item = ZipInfo(f"{actor_id}/{name}", date_time=(2026, 12, 31, 0, 0, 0))
            z.writestr(item, raw, compress_type=ZIP_DEFLATED)
    with ZipFile(output) as z:
        need({item: z.read(item) for item in z.namelist()} ==
             {f"{actor_id}/{name}": raw for name, raw in members.items()}, "overlay archive raw readback differs")
    return source, {"name": output.name, "path": str(output), "sha256": digest(output),
                    "members": {name: digest(source / name) for name in members}}


def prepare(args):
    previous = checked_packet(args.source_packet, args.source_packet_sha256)
    result = checked_packet(args.source_result, args.source_result_sha256)
    form, phase = args.form, args.phase
    name = form + ("-successor" if phase == "hold" else "-hold")
    arm = previous["arms"][name]
    if phase == "hold":
        need(previous["kind"] == "MIRBobAngelMetalsNativePlanV1", "hold needs an established paid casting plan")
        # Reuse the independent scored paid-source reader, including the
        # exact protected .65 origin and both cold logs in the pinned receipt.
        with redirect_stdout(StringIO()):
            metals.verify(SimpleNamespace(packet=args.source_packet, packet_sha256=args.source_packet_sha256,
                         arm=name, result=args.source_result, predecessor_sha256=result["input_save"]["sha256"]))
        actor_base = previous["actor"]
    else:
        need(previous["kind"] == "MIRBobAngelMetalsCeilingPlanV1" and arm["phase"] == "hold",
             "return needs a scored hold packet")
        verify_result(previous, arm, args.source_result, args.source_result_sha256)
        actor_base = previous["base_actor"]
    candidate = previous["archives"][MIR]
    digest(Path(candidate["path"]), candidate["sha256"])
    startup_profile = checked_packet(Path(arm["args"]["ProfilePath"]), arm["profile_sha256"])
    protected = checked_save(args.source_result.resolve(strict=True), result)
    root = args.output.resolve()
    allowed = ROOT / "build/tmp"
    need(root != allowed and root.is_relative_to(allowed), "use a fresh owned build/tmp output")
    root.mkdir(parents=True)
    source, actor = project_actor(root, actor_base, phase)
    for row in startup_profile["mods"]:
        if row["name"] == metals.ACTOR:
            need(row["version"] == (BASE_ACTOR if phase == "hold" else ACTORS["hold"]), "previous selected actor differs")
            row["version"] = ACTORS[phase]
    profile_pins = startup_profile["archive_sha256"]
    old_actor = previous["actor"]
    need(profile_pins.pop(old_actor["name"]) == old_actor["sha256"], "old actor profile pin differs")
    profile_pins[actor["name"]] = actor["sha256"]
    startup_profile["kind"] = CASE
    key = form + "-" + phase
    profile = root / (key + ".json")
    write_json(profile, startup_profile)
    previous_args = arm["args"]
    arguments = {**previous_args, "CaseName": CASE, "ProfilePath": str(profile),
                 "FixtureSources": [previous_args["FixtureSources"][0], str(source)],
                 "InputSavePath": protected["path"], "ExpectedInputSaveSha256": protected["sha256"]}
    selected = sorted(f"{row['name']}@{row['version']}" for row in startup_profile["mods"] if row["enabled"])
    packet = {"kind": "MIRBobAngelMetalsCeilingPlanV1", "runner_sha256": previous["runner_sha256"],
              "engine_sha256": previous["engine_sha256"], "native_execution": False, "library": previous["library"],
              "archives": {MIR: candidate}, "dependency_sha256": previous["dependency_sha256"], "actor": actor,
              "base_actor": actor_base, "arms": {key: {"version": MIR, "form": form, "phase": phase, "args": arguments,
              "profile_sha256": digest(profile), "archives": [f"{metals.MIR}_{MIR}.zip", actor["name"]],
              "predecessor": name, "selected": selected, "protected_input": protected}},
              "parent": {"packet": str(args.source_packet.resolve()), "packet_sha256": args.source_packet_sha256.upper(),
                         "result": str(args.source_result.resolve()), "result_sha256": args.source_result_sha256.upper()}}
    output = root / "packet.json"
    write_json(output, packet)
    print(json.dumps({"arm": key, "path": str(output), "sha256": digest(output), "actor": actor["sha256"],
                      "protected_save": protected, "native_execution": False}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    plan = commands.add_parser("prepare")
    plan.add_argument("--phase", choices=ACTORS, required=True)
    plan.add_argument("--form", choices=metals.availability.FORMS, required=True)
    for name in ("source-packet", "source-result", "output"):
        plan.add_argument("--" + name, type=Path, required=True)
    for name in ("source-packet-sha256", "source-result-sha256"):
        plan.add_argument("--" + name, required=True)
    read = commands.add_parser("verify")
    read.add_argument("--packet", type=Path, required=True)
    read.add_argument("--packet-sha256", required=True)
    read.add_argument("--arm", required=True)
    read.add_argument("--result", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "prepare":
        prepare(args)
    else:
        packet = checked_packet(args.packet, args.packet_sha256)
        print(json.dumps(verify_result(packet, packet["arms"][args.arm], args.result.resolve(strict=True))))


if __name__ == "__main__":
    main()
