"""Prepare exact F210 tin/zinc native inputs and score retained runner results."""
import argparse
import importlib.util
import json
from math import isclose
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
SIBLING = HERE.parent / "bob-angel-f210-availability-native" / "prepare.py"
SPEC = importlib.util.spec_from_file_location("availability_packet", SIBLING)
availability = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(availability)
REPO = availability.REPO
need, digest, write_json = availability.need, availability.digest, availability.write_json
MIR, STABLE, CANDIDATE = availability.MIR, availability.STABLE, availability.CANDIDATE
ACTOR = "mir-fixture-bob-angel-metals-native"
ACTOR_VERSION = "0.2.0"
PASSIVE = availability.PASSIVE
CASE = "bob-angel-f210-metals-native"
MARKER = "MIR5_BOB_ANGEL_METALS"
MEMBERS = ("info.json", "facts.lua", "settings-final-fixes.lua", "production.lua", "control.lua")
METALS = ("tin", "zinc")
PACKS = ("automation-science-pack", "logistic-science-pack")


def project(output, library, mods):
    actor = output / "actor"
    actor.mkdir()
    passive = output / "passive"
    passive.mkdir()
    passive_id = f"{PASSIVE}_{availability.PASSIVE_VERSION}"
    archive = library / (passive_id + ".zip")
    with ZipFile(archive) as zip_file:
        for name in ("info.json", "data-final-fixes.lua"):
            canonical = REPO / "tests/fixtures/active-mods-observer" / name
            raw = zip_file.read(f"{passive_id}/{name}")
            need(raw == canonical.read_bytes(), "passive observer member differs")
            (passive / name).write_bytes(raw)
    members = {name: (HERE / name).read_text(encoding="utf-8").encode("utf-8") for name in MEMBERS}
    metadata = json.loads(members["info.json"])
    version = metadata["version"]
    need(version == ACTOR_VERSION, "unexpected casting observer version")
    metadata["dependencies"].extend(f"? {row['name']} = {row['version']}" for row in mods if row["name"] != "base")
    members["info.json"] = (json.dumps(metadata, indent=2) + "\n").encode()
    actor_id = f"{ACTOR}_{version}"
    archive = output / (actor_id + ".zip")
    with ZipFile(archive, "x") as zip_file:
        for name, body in members.items():
            (actor / name).write_bytes(body)
            item = ZipInfo(f"{actor_id}/{name}", date_time=(2026, 12, 31, 0, 0, 0))
            zip_file.writestr(item, body, compress_type=ZIP_DEFLATED)
    with ZipFile(archive) as zip_file:
        need({item: zip_file.read(item) for item in zip_file.namelist()} ==
             {f"{actor_id}/{name}": body for name, body in members.items()}, "actor archive readback differs")
    return actor, passive, archive, version


def verify_previews(args):
    stable = args.published.resolve(strict=True)
    need(stable.name == f"{MIR}_{STABLE}.zip", "published archive version differs")
    houses = {STABLE: {"path": str(stable), "sha256": digest(stable, availability.STABLE_SHA)}}
    if args.candidate is None:
        need(not args.candidate_metadata and not args.candidate_sha256, "candidate metadata needs an archive")
        return houses
    need(args.candidate_metadata and args.candidate_sha256, "candidate archive needs its reviewed metadata and hash")
    candidate = args.candidate.resolve(strict=True)
    metadata = args.candidate_metadata.resolve(strict=True)
    version_hash = digest(candidate, args.candidate_sha256.upper())
    record = json.loads(metadata.read_bytes())
    need(candidate.name == f"{MIR}_{CANDIDATE}.zip" and record["kind"] == "private-edition-preview"
         and record["target"] == "f210" and record["version"] == CANDIDATE
         and record["sha256"].upper() == version_hash, "candidate preview details differ")
    _, tree, editions, members = availability.preview_members(record["source_commit"])
    need(tree == record["source_tree"] and editions == record["edition_record_sha256"], "candidate source tree differs")
    with ZipFile(candidate) as archive:
        need(len(archive.infolist()) == len(members)
             and {path: archive.read(path) for path in archive.namelist()} ==
             {f"{candidate.stem}/{name}": body for name, body in members}, "candidate members differ from committed source")
    houses[CANDIDATE] = {"path": str(candidate), "sha256": version_hash, "metadata": str(metadata),
                         "metadata_sha256": digest(metadata), "source_commit": record["source_commit"], "source_tree": tree}
    return houses


def prepare(args):
    engine = args.engine.resolve(strict=True)
    digest(engine, availability.ENGINE)
    runner = REPO / "tools/Invoke-NativeFixture.ps1"
    runner_sha = digest(runner)
    need(runner_sha in availability.RUNNERS, "unreviewed native runner")
    library = args.library.resolve(strict=True)
    need(library.is_dir() and library.name == "2.1", "use the one direct 2.1 library")
    artifacts = verify_previews(args)
    profiles, dependencies = {}, {}
    for form, (name, sha) in availability.FORMS.items():
        profile_path = REPO / "tests/profiles" / name
        digest(profile_path, sha)
        profile = json.loads(profile_path.read_bytes())
        expected_builtins = {"base"} if form == "base" else set(availability.BUILTINS)
        mods = profile["mods"]
        names = {row["name"] for row in mods}
        need(len(names) == len(mods) and all(row["enabled"] is True for row in mods)
             and names & availability.BUILTINS.keys() == expected_builtins, "selected profile closure differs")
        observed = set()
        for row in mods:
            uid = row["name"]
            if uid in expected_builtins:
                builtin = engine.parents[2] / "data" / uid / "info.json"
                digest(builtin, availability.BUILTINS[uid])
                need(row["version"] == json.loads(builtin.read_bytes())["version"] == availability.BASE,
                     "built-in version differs")
            else:
                archive = f"{uid}_{row['version']}.zip"
                observed.add(archive)
                if archive not in dependencies:
                    dependencies[archive] = digest(library / archive, profile["archive_sha256"][archive])
                need(dependencies[archive] == profile["archive_sha256"][archive], "dependency closure differs between profiles")
        need(observed == profile["archive_sha256"].keys(), "selected archive closure differs")
        profiles[form] = profile
    output = args.output.resolve()
    allowed = REPO / "build/tmp"
    need(output != allowed and output.is_relative_to(allowed), "use a fresh owned build/tmp directory")
    output.mkdir(parents=True)
    actor, passive, actor_zip, actor_version = project(output, library, profiles["space_age"]["mods"])
    actor_sha = digest(actor_zip)
    arms = {}
    for form, profile in profiles.items():
        for version, mir in artifacts.items():
            package_name = f"{MIR}_{version}.zip"
            mods = profile["mods"] + [{"name": name, "version": selected, "enabled": True}
                                      for name, selected in ((MIR, version), (ACTOR, actor_version))]
            pins = {**profile["archive_sha256"], package_name: mir["sha256"], actor_zip.name: actor_sha}
            arm = form + ("-published" if version == STABLE else "-successor")
            path = output / (arm + ".json")
            write_json(path, {"schema": 1, "kind": CASE, "target": "f210", "factorio_line": "2.1",
                              "settings_mode": "Defaults", "engine": {"version": availability.BASE, "sha256": availability.ENGINE},
                              "mods": mods, "archive_sha256": pins})
            arguments = {"RepoRoot": str(REPO), "FactorioBin": str(engine), "ProfilePath": str(path),
                         "CaseName": CASE, "FixtureSources": [str(passive), str(actor)], "ActiveModsObserver": PASSIVE,
                         "ExpectedMIRArchiveSha256": mir["sha256"], "Headless": True, "ExpectedPeakMemoryMiB": 4096,
                         "MaxNewOutputMiB": 128, "TimeoutSeconds": 180}
            arms[arm] = {"version": version, "form": form, "profile_sha256": digest(path), "archives": [package_name, actor_zip.name],
                         "selected": sorted(f"{row['name']}@{row['version']}" for row in mods), "args": arguments,
                         "predecessor": None if version == STABLE else form + "-published"}
            if version == CANDIDATE:
                fresh = {**arguments, "CreateOnly": True, "ConsumerMarkers": [MARKER]}
                arms[form+"-fresh"] = {**arms[arm], "args": fresh, "predecessor": None, "fresh_admission_only": True}
    result = output / "packet.json"
    facts = {"kind": "MIRBobAngelMetalsNativePlanV1", "runner_sha256": runner_sha, "engine_sha256": availability.ENGINE,
             "library": str(library), "native_execution": False, "archives": artifacts, "dependency_sha256": dependencies,
             "actor": {"name": actor_zip.name, "path": str(actor_zip), "sha256": actor_sha,
                       "members": {name: digest(actor / name) for name in MEMBERS}}, "arms": arms}
    write_json(result, facts)
    print(json.dumps({"path": str(result), "sha256": digest(result), "native_execution": False}))


def near(value, expected):
    return type(value) in (int, float) and isclose(value, expected, rel_tol=0, abs_tol=0.0001)


def technology_id(metal):
    return "recipe-prod-research_material_" + metal + "-casting-1"


def route_names(metal):
    return ("angels-plate-" + metal, "angels-plate-" + metal + "-2")


def score_rows(rows, level):
    need(rows.keys() == set(METALS), "material row set differs")
    for metal, packs in zip(METALS, (PACKS[:1], PACKS)):
        row = rows[metal]
        expected = {f"angels-{metal}-smelting-1", f"angels-{metal}-casting-2", *packs}
        need(row["id"] == technology_id(metal) and row["creator"] == MIR and row["enabled"] is True
             and row["hidden"] is False and row["level"] == level and row["max_level"] == 3 and row["energy"] == 60
             and row["price"] == 16 * 2 ** (level - 1) and len(row["prerequisites"]) == len(expected)
             and set(row["prerequisites"]) == expected and row["science"] == dict.fromkeys(packs, 1)
             and row["effects"].keys() == set(route_names(metal))
             and all(near(value, 0.02) for value in row["effects"].values()), f"native research terms differ for {metal}")


def score_holders(rows, form):
    need(form in {"base", "space_age"}, "expected a full Bob and Angel profile")
    metals = METALS if form == "base" else ("tin",)
    ids = {f"recipe-prod-research_material_{metal}-{level}" for metal in metals for level in (1, 4)}
    expected = dict.fromkeys(ids, {"creator": MIR, "hidden": True, "prototype_enabled": True,
                                 "enabled": False, "effect_count": 0})
    need(rows == expected, "dormant direct material identities or effects differ")


def score_outputs(rows, bonus):
    expected_names = tuple(name for metal in METALS for name in route_names(metal))
    need(tuple(row["recipe"] for row in rows) == expected_names, "physical casting route inventory differs")
    for index, row in enumerate(rows):
        direct = index % 2 == 0
        machine, feed = ("angels-casting-machine-4", 4040) if direct else ("assembling-machine-1", 101)
        need(row["machine"] == machine and row["input"] == feed and row["base_output"] == 404
             and row["output"] == (412 if bonus else 404) and row["bonus_crafts"] == (2 if bonus else 0)
             and near(row["progress"], .02 if bonus else 0) and near(row["entity_bonus"], 0),
             f"physical plate count or native productivity bar differs: {row['recipe']}")


def score_bonus(bonuses, value):
    names = {route for metal in METALS for route in route_names(metal)}
    need(bonuses.keys() == names and all(near(item, value) for item in bonuses.values()), "force recipe bonuses differ")


def score_witness(witness, version, form):
    need(witness["mir"] == version and witness["profile"] == form, "native witness profile differs")
    score_outputs(witness["previous_outputs"], False)
    unrelated = witness["unrelated"]
    need(unrelated["queue"]["names"] == ["automation", "landfill"] and near(unrelated["queue"]["progress"], 0.1)
         and near(unrelated["payment"]["normalized"], 0), "unrelated force's paid queue differs")
    score_bonus(unrelated["effects"], 0)
    public = version == STABLE
    score_bonus(witness["native_bonuses"], 0 if public else .02)
    queue = witness["player_queue"]
    if public:
        need(witness["native_rows"] is False and queue["names"] in ({}, []) and near(queue["progress"], 0),
             "public absence or empty queue differs")
        return
    score_rows(witness["native_rows"], 2)
    holders = witness["historical_holders"]
    need(holders.keys() == {"player", "unrelated"}, "both forces must preserve dormant direct material rows")
    for rows in holders.values():
        score_holders(rows, form)
    score_outputs(witness["successor_outputs"], True)
    need(witness["transition"] == {"old": STABLE, "new": CANDIDATE, "startup_changed": False},
         "upgrade changed a second package or settings")
    need(len(witness["payments"]) == 2, "exactly two native lab completions required")
    for metal, packs, paid in zip(METALS, (PACKS[:1], PACKS), witness["payments"], strict=True):
        need(paid["tech"] == technology_id(metal) and paid["first_price"] == 16 and paid["next_price"] == 32
             and paid["by_script"] is False and paid["science"].keys() == set(packs)
             and all(cell["inserted"] == 16 and near(cell["after"]["normalized"], 0)
                     for cell in paid["science"].values()), f"native pack bill differs for {metal}")
    need(queue["names"] == [technology_id("tin"), "landfill"] and near(queue["progress"], 1 / 32)
         and near(witness["followup_remaining"]["normalized"], 0), "paid follow-up tin queue differs")


def verify(args):
    digest(args.packet, args.packet_sha256.upper())
    plan = json.loads(args.packet.read_bytes())
    need(plan["kind"] == "MIRBobAngelMetalsNativePlanV1"
         and plan["actor"]["name"] == f"{ACTOR}_{ACTOR_VERSION}.zip", "expected the versioned casting observer packet")
    arm = plan["arms"][args.arm]
    result_path = args.result.resolve(strict=True)
    result = json.loads(result_path.read_bytes())
    version = arm["version"]
    expected = plan["archives"][version]["sha256"]
    passive = plan["dependency_sha256"][f"{PASSIVE}_{availability.PASSIVE_VERSION}.zip"]
    fresh = arm.get("fresh_admission_only", False)
    expected_status = "passed-private-native-runtime-load-only" if fresh else "passed-private-native-fixture"
    need(result["status"] == expected_status and result["case"] == CASE
         and result["source_dirty"] is False and result["headless_requested"] is True and len(result["fixtures"]) == 2
         and result["harness_sha256"] == plan["runner_sha256"] in availability.RUNNERS and result["engine"]["sha256"] == plan["engine_sha256"]
         and result["profile"]["sha256"] == arm["profile_sha256"] and result["mir_archive"]["sha256"] == expected
         and {row["sha256"] for row in result["fixtures"]} == {plan["actor"]["sha256"], passive}
         and result["library_control_restoration"]["status"] == "restored-direct-library-controls",
         "native result input or library restoration differs")
    status = {"arm": args.arm, "result_sha256": digest(result_path), "release_qualification": False}
    if fresh:
        stage = result["create"]
        need(stage["loaded_selection"] == arm["selected"], "fresh native selection differs")
        witness = stage["consumers"][MARKER]
        need((witness["stage"], witness["mir"], witness["profile"]) == ("init", version, arm["form"]),
             "fresh native observation identity differs")
        digest(Path(stage["log"]), stage["log_sha256"])
        digest(result_path.parent / "write-data/saves/seed.zip", result["seed_sha256"])
        score_rows(witness["native_rows"], 1)
        score_holders(witness["historical_holders"], arm["form"])
        status["fresh_prototype_admission"] = True
    else:
        if arm["predecessor"]:
            need(args.predecessor_sha256 and result["input_save_byte_identical"] is True
                 and result["input_save"]["sha256"] == args.predecessor_sha256.upper(), "protected .65 predecessor differs")
            digest(Path(result["input_save"]["path"]), args.predecessor_sha256.upper())
        else:
            need(result["input_save"] is None, "published arm must begin from a fresh map")
            digest(Path(result["create"]["log"]), result["create"]["log_sha256"])
            need(result["create"]["loaded_selection"] == arm["selected"], "published creation selection differs")
        initial = result["initial"]
        need(initial["case"] == CASE and initial["stage"] == "initial" and initial["on_load_read_only"] is False,
             "missing distinct native initial result")
        score_witness(initial["witnesses"], version, arm["form"])
        save = result_path.parent / "write-data/saves/mir5-native-complete.zip"
        save_hash = digest(save)
        stages = [result["production"]]
        need([row["ordinal"] for row in result["reloads"]] == [1, 2], "two independent cold reads required")
        for reload in result["reloads"]:
            reading = reload["result"]
            need(reload["save_sha256"] == save_hash and reload["save_byte_identical"] is True
                 and reading["case"] == CASE and reading["stage"] == "reload" and reading["on_load_read_only"] is True
                 and reading["witnesses"] == initial["witnesses"], "cold read changed the native witness or saved bytes")
            score_witness(reading["witnesses"], version, arm["form"])
            stages.append(reload["stage"])
        need(len({stage["log"] for stage in stages}) == 3, "retained stage logs must be independent")
        for stage in stages:
            digest(Path(stage["log"]), stage["log_sha256"])
            need(stage["loaded_selection"] == arm["selected"], "native selection differs between stages")
        status.update({"save": str(save), "save_sha256": save_hash, "cold_reads": 2})
    print(json.dumps(status))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    plan = commands.add_parser("prepare")
    for name in ("engine", "library", "published", "output"):
        plan.add_argument("--" + name, required=True, type=Path)
    plan.add_argument("--candidate", type=Path)
    plan.add_argument("--candidate-metadata", type=Path)
    plan.add_argument("--candidate-sha256")
    read = commands.add_parser("verify")
    read.add_argument("--arm", required=True)
    read.add_argument("--packet", type=Path, required=True)
    read.add_argument("--packet-sha256", required=True)
    read.add_argument("--result", type=Path, required=True)
    read.add_argument("--predecessor-sha256")
    args = parser.parse_args()
    (prepare if args.command == "prepare" else verify)(args)


if __name__ == "__main__":
    main()
