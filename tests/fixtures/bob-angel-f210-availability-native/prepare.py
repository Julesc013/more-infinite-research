"""Prepare and read back fresh native F210 Bob and Angel availability arms."""
import argparse
from hashlib import file_digest, sha256
import json
import math
from pathlib import Path
import subprocess
import sys
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO / "tools"))
import package

HEAD = "257471db090df79216d0f1bd28e95e620b64fd32"
ENGINE = "8DC3979B88784C111D51EC942F04345554635A1B93B7BD7CF536A1E7E903DB38"
# The original availability run and the later stable-anchor runner are
# distinct. A packet and all its results must name the same reviewed one.
RUNNERS = {
    "8890B1CC920E6C8F667DAA1266820E0FB4A185FF12347FD56E49E6488A17FE7C",
    "EBC9B4E2380C5FDAF0872BC31372838C384FEFB372A6760CA03B34C86665A9DC",
}
BASE = "2.1.23"
MIR, STABLE, CANDIDATE = "more-infinite-research", "5.0.21065", "5.0.21066"
STABLE_SHA = "3F193162F2F4F328E887012179DE5445AAEA9A385E6B27B26B4EAEAE8CCA629B"
ACTOR, PASSIVE = "mir-fixture-bob-angel-availability-native", "mir-fixture-mir5-active-mods-observer"
ACTOR_VERSION, PASSIVE_VERSION = "0.1.1", "0.1.0"
CASE, MARKER = "bob-angel-f210-availability-native", "MIR5_BOB_ANGEL_MATERIALS"
FORMS = {
    "base": ("bob-angel-full-base-f210-2123.json", "760945672E7D5F03BEBE25CA477A68C95D54AA359C62D34AE69D55BF9161372F"),
    "space_age": ("bob-angel-full-space-age-standalone-f210-2123.json", "05F2786E896B1F28C2E4239134BA370B0C2BCF6CCB1384E03999FB0E89C8B980"),
}
BUILTINS = {
    "base": "0DA4FCB137A0C38CD74EEB3A52462169F360F54B95AD0669270D08CFA9AA352F",
    "elevated-rails": "65CDEAAD31CAEB6E0563808DD38F48344B973269C51624C7AFF80A5EF4A16317",
    "quality": "DF4EBB16C00D6B0D933FED2E4AC3CE7425E57EBA31D06EFCD3CCCABB636D0DD0",
    "recycler": "EADDDD558BFA97F0D7D91E856A05674785BAA60E0D13D94647D9173F0508122A",
    "space-age": "D97C5AB5940F76C9710E7424EEACEDBB91F08A325F7491451C7269583973A7DD",
}
FAMILIES = ("aluminium", "brass", "bronze", "cobalt_steel", "copper_tungsten", "glycerol", "gold", "gunmetal",
            "hydrochloric_acid", "hydrofluoric_acid", "invar", "lead", "nickel", "nitinol", "nitric_acid", "platinum",
            "silver", "tin", "titanium", "zinc")
OLD_SPACE_AGE = ("aluminium", "brass", "bronze", "cobalt_steel", "copper_tungsten", "gold", "lead", "nickel",
                 "nitinol", "silver", "titanium")
SETTINGS = ("ips-enable-", "ips-cost-base-", "ips-cost-linear-increment-", "ips-cost-growth-",
            "ips-max-level-", "ips-research-time-", "ips-effect-per-level-")
COPPER_CHANGE = 0.02
RETAINED_PACKET = "A4E12A57E79F76C8DC6C1EA3DAF29A87193DD732CF715A11DA4C872A12C97BC2"
RETAINED_RESULTS = {
    "base-published": "D45B2A3037310564DBA588E6D54ABE29F1AF5579DB1876D2960589C2B57C89DB",
    "base-candidate": "AEFF893E3ECAB4C24FF795B48B105F5A4B1389366B255FB389C026E3E980CC75",
    "space_age-published": "6A1DCE1FD6CDC773239DD027AE446A662A6A0862EBE8C2329360EE14A46DF0C6",
    "space_age-candidate": "1FE6A49BC339D57FA19D3F5EEFA54EB5E3AF97C290EBD5E3FD982C033C615BF5",
}


def need(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path, expected=None):
    need(path.is_file() and not path.is_symlink(), f"expected a regular input: {path}")
    with path.open("rb") as stream:
        result = file_digest(stream, "sha256").hexdigest().upper()
    need(expected is None or result == expected, f"input hash differs: {path}")
    return result


def write_json(path, body):
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(body, indent=2, sort_keys=True) + "\n")


def preview_members(commit):
    root = REPO / "source"
    revision, raw = package.git_source(root, commit)
    need(revision == commit, "expected exact reviewed head")
    tree = subprocess.check_output(["git", "-C", str(REPO), "rev-parse", commit+":source"], text=True).strip()
    editions, editions_sha = package.read_editions(root, revision)
    info = json.loads(raw["info.json"])
    files = package.render_local_mir_target_version(raw, info["version"], CANDIDATE, info["name"])
    info["version"] = CANDIDATE
    files["info.json"] = (json.dumps(info, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    final, members = package.members(root, committed_files=files, target="f210", editions=editions)
    need(final["version"] == CANDIDATE, "candidate edition version differs")
    return revision, tree, editions_sha, members


def compose_preview(output):
    revision, tree, editions_sha, members = preview_members(HEAD)
    name = f"{MIR}_{CANDIDATE}"
    archive = output / (name+".zip")
    details = package._write_build(archive, (name, members, {
        "kind": "private-edition-preview", "archive": str(archive), "source_commit": revision, "source_tree": tree,
        "target": "f210", "version": CANDIDATE, "edition_record_sha256": editions_sha, "source_version_override": CANDIDATE,
        "members": {path: {"sha256": package.digest(data), "bytes": len(data)} for path, data in members},
    }))
    with ZipFile(archive) as probe:
        need(probe.testzip() is None and {f"{name}/{path}": contents for path, contents in members} ==
             {path: probe.read(path) for path in probe.namelist()}, "candidate ZIP readback differs")
    record = output / (name+".preview.json")
    write_json(record, details)
    return archive, record


def project_actor(output, library, full_selection):
    passive_root = f"{PASSIVE}_{PASSIVE_VERSION}"
    passive_archive = library / (passive_root+".zip")
    passive = output / "passive"
    passive.mkdir()
    names = ("info.json", "data-final-fixes.lua")
    canonical = REPO / "tests/fixtures/active-mods-observer"
    with ZipFile(passive_archive) as z:
        need(set(z.namelist()) == {f"{passive_root}/{n}" for n in names}, "passive observer ZIP differs")
        for n in names:
            data = (canonical / n).read_bytes()
            need(z.read(f"{passive_root}/{n}") == data, "passive observer member differs")
            (passive / n).write_bytes(data)
    actor_root = f"{ACTOR}_{ACTOR_VERSION}"
    archive = output / (actor_root+".zip")
    members = {name: (HERE / name).read_bytes() for name in
               ("info.json", "materials.lua", "settings-final-fixes.lua", "control.lua")}
    metadata = json.loads(members["info.json"])
    # Optional pins order the retained observer after the installed providers
    # on both closures, without adding Space Age to the Base selection.
    metadata["dependencies"].extend(f"? {row['name']} = {row['version']}" for row in full_selection
                                    if row["name"] != "base")
    members["info.json"] = (json.dumps(metadata, indent=2) + "\n").encode("utf-8")
    actor = output / "observer"
    actor.mkdir()
    with ZipFile(archive, "x") as z:
        for name, data in members.items():
            (actor / name).write_bytes(data)
            info = ZipInfo(f"{actor_root}/{name}", date_time=(2026, 12, 30, 0, 0, 0))
            z.writestr(info, data, compress_type=ZIP_DEFLATED)
    with ZipFile(archive) as z:
        need(z.testzip() is None and {f"{actor_root}/{n}": data for n, data in members.items()} ==
             {name: z.read(name) for name in z.namelist()}, "availability fixture ZIP differs")
    return passive, actor, archive, {name: sha256(data).hexdigest().upper() for name, data in members.items()}


def prepare(args):
    engine, library = args.engine.resolve(strict=True), args.library.resolve(strict=True)
    digest(engine, ENGINE)
    runner = digest(REPO / "tools/Invoke-NativeFixture.ps1")
    need(runner in RUNNERS, "unreviewed native runner")
    stable = args.published.resolve(strict=True)
    need(stable.name == f"{MIR}_{STABLE}.zip", "wrong published archive filename")
    digest(stable, STABLE_SHA)
    need(library.name == "2.1", "expected the direct 2.1 library")
    output = args.output.resolve()
    allowed = REPO / "build/tmp"
    need(output != allowed and output.is_relative_to(allowed), "use a fresh owned build/tmp directory")
    profiles, provider_pins = {}, {}
    for label, (name, sha) in FORMS.items():
        path = REPO / "tests/profiles" / name
        digest(path, sha)
        profile = json.loads(path.read_bytes())
        mods = profile["mods"]
        pins = profile["archive_sha256"]
        selected_builtins = BUILTINS.keys() if label == "space_age" else {"base"}
        need(all(row["enabled"] is True for row in mods) and len(mods) == len(pins) + len(selected_builtins)
             and {row["name"] for row in mods if row["name"] in BUILTINS} == selected_builtins
             and {f"{row['name']}_{row['version']}.zip" for row in mods if row["name"] not in BUILTINS} == pins.keys(),
             "captured closure changed")
        for row in mods:
            name, version = row["name"], row["version"]
            if name in selected_builtins:
                data = engine.parents[2] / "data" / name / "info.json"
                digest(data, BUILTINS[name])
                need(version == BASE and json.loads(data.read_bytes())["version"] == BASE, "built-in version differs")
            else:
                filename = f"{name}_{version}.zip"
                if filename not in provider_pins:
                    provider_pins[filename] = digest(library / filename, pins[filename])
                need(provider_pins[filename] == pins[filename], "captured pin differs between profiles")
        profiles[label] = profile
    output.mkdir(parents=True, exist_ok=False)
    candidate, preview = compose_preview(output)
    passive, observer, actor, actor_members = project_actor(output, library, profiles["space_age"]["mods"])
    artifact = {path.name: {"path": str(path), "sha256": digest(path)} for path in (stable, candidate, actor)}
    arms = {}
    for label, profile in profiles.items():
        for role, version in (("published", STABLE), ("candidate", CANDIDATE)):
            arm = label+"-"+role
            mir = f"{MIR}_{version}.zip"
            mods = profile["mods"] + [{"name": name, "version": release, "enabled": True}
                                      for name, release in ((MIR, version), (ACTOR, ACTOR_VERSION))]
            pins = {**profile["archive_sha256"], **{name: artifact[name]["sha256"] for name in (mir, actor.name)}}
            path = output / (arm+".json")
            write_json(path, {"schema": 1, "kind": CASE, "target": "f210", "factorio_line": "2.1",
                              "settings_mode": "Defaults", "engine": {"version": BASE, "sha256": ENGINE},
                              "mods": mods, "archive_sha256": pins})
            arms[arm] = {"profile": label, "mir": version, "archives_to_stage_if_absent": [mir, actor.name],
                         "selected": sorted(f"{row['name']}@{row['version']}" for row in mods),
                         "profile_sha256": digest(path), "runner_arguments":{
                             "RepoRoot": str(REPO), "FactorioBin": str(engine), "ProfilePath": str(path),
                             "CaseName": CASE, "FixtureSources": [str(passive), str(observer)], "ActiveModsObserver": PASSIVE,
                             "ConsumerMarkers": [MARKER], "ExpectedMIRArchiveSha256": pins[mir],
                             "CreateOnly": True, "Headless": True, "ExpectedPeakMemoryMiB": 4096,
                             "MaxNewOutputMiB": 128, "TimeoutSeconds": 150}}
    packet = output / "packet.json"
    write_json(packet, {"kind": "MIRBobAngelAvailabilityNativePlanV1", "native_execution": False, "head": HEAD,
                        "library": str(library), "runner_sha256": runner, "provider_pins": provider_pins,
                        "captured_profiles": FORMS, "actor_members": actor_members, "private_and_public": artifact,
                        "candidate_preview": {"path": str(preview), "sha256": digest(preview)}, "arms": arms})
    print(json.dumps({"path": str(packet), "sha256": digest(packet), "native_execution": False}, indent=2))


def verify_arm(result_path, plan, arm, retained=False):
    raw = result_path.read_bytes()
    result_sha = sha256(raw).hexdigest().upper()
    if retained:
        need(result_sha == RETAINED_RESULTS[arm], f"{arm} retained native body differs")
    result = json.loads(raw)
    row = plan["arms"][arm]
    mir_name = f"{MIR}_{row['mir']}.zip"
    version = "0.1.0" if retained else ACTOR_VERSION
    actor_sha = plan["private_and_public"][f"{ACTOR}_{version}.zip"]["sha256"]
    passive_sha = plan["provider_pins"][f"{PASSIVE}_{PASSIVE_VERSION}.zip"]
    creation = result["create"]
    need(result["status"] == "passed-private-native-runtime-load-only" and result["case"] == CASE
         and result["headless_requested"] is True and result["source_dirty"] is False
         and result["harness_sha256"] == plan["runner_sha256"] in RUNNERS and result["engine"]["sha256"] == ENGINE
         and result["profile"]["sha256"] == row["profile_sha256"]
         and result["mir_archive"]["sha256"] == plan["private_and_public"][mir_name]["sha256"]
         and {f["sha256"] for f in result["fixtures"]} == {actor_sha, passive_sha}
         and creation["loaded_selection"] == row["selected"]
         and result["library_control_restoration"]["status"] == "restored-direct-library-controls",
         f"{arm} native closure or custody differs")
    digest(Path(creation["log"]), creation["log_sha256"])
    digest(result_path.parent / "write-data/saves/seed.zip", result["seed_sha256"])
    witness = creation["consumers"][MARKER]
    need((witness["stage"], witness["profile"], witness["mir"], witness["base"], witness["force"])
         == ("init", row["profile"], row["mir"], BASE, "player"), f"{arm} observation identity differs")
    materials = witness["materials"]
    need(set(materials) == set(FAMILIES), f"{arm} did not observe exactly twenty material families")
    public = row["mir"] == STABLE
    base = row["profile"] == "base"
    changes = {}
    for name, material in materials.items():
        need(material["effective_enabled"] is True and material["settings"]["ips-enable-"] is True
             and set(material["settings"]) == set(SETTINGS), f"{arm} settings differ for {name}")
        for stage, level in (("early", 1), ("late", 4)):
            native = material[stage]
            if base and name == "copper_tungsten":
                need(native["name"] == f"recipe-prod-research_material_copper_tungsten-{level}"
                     and native["creator"] == MIR and native["enabled"] and native["prototype_enabled"]
                     and not native["hidden"] and native["level"] == level and len(native["effects"]) == 1
                     and material["settings"]["ips-effect-per-level-"] == 2,
                     f"{arm} early/late copper-tungsten differs")
                effect, = native["effects"]
                identity = {"type": "change-recipe-productivity", "recipe": "bob-copper-tungsten-alloy"}
                if retained:
                    need(effect == identity, f"{arm} original observation was expected to lack the amount")
                else:
                    change = effect.get("change")
                    need(effect == {**identity, "change": change} and type(change) in (int, float)
                         and math.isclose(change, COPPER_CHANGE, rel_tol=0, abs_tol=1e-7),
                         f"{arm} {stage} copper-tungsten must add 0.02 recipe productivity")
                    changes[stage] = change
            else:
                need(native is False, f"{arm} has an unexpected native stage {name}/{stage}")
    families = (() if base else OLD_SPACE_AGE) if public else tuple(
        name for name in FAMILIES if not (base and name == "copper_tungsten"))
    reason = "not-available-in-bobtech-angel-profile" if public else "not-available-in-bob-angel-profile"
    expected = [{"family": "research_material_"+name, "status": "not-added", "reason": reason} for name in families]
    need((witness["reasons"] or []) == expected, f"{arm} native material explanations differ")
    return materials, {"reasons": len(expected), "receipt_sha256": result_sha, "seed_sha256": result["seed_sha256"],
                       "copper_tungsten_change": changes or None, "retained_observer": retained}


def verify(args):
    packet_sha = digest(args.packet, args.packet_sha256.upper())
    plan = json.loads(args.packet.read_bytes())
    need(plan["kind"] == "MIRBobAngelAvailabilityNativePlanV1" and plan["native_execution"] is False, "wrong packet")
    old = packet_sha == RETAINED_PACKET
    need(bool(args.retained_packet) == bool(args.retained_run_root) and (not old or not args.retained_packet),
         "supply both retained inputs only when scoring the corrected packet")
    previous = None
    if args.retained_packet:
        digest(args.retained_packet, RETAINED_PACKET)
        previous = json.loads(args.retained_packet.read_bytes())
        need(previous["provider_pins"] == plan["provider_pins"]
             and all(previous["private_and_public"][f"{MIR}_{release}.zip"]["sha256"]
                     == plan["private_and_public"][f"{MIR}_{release}.zip"]["sha256"] for release in (STABLE, CANDIDATE)),
             "retained Space Age package or provider custody differs")
    result = {}
    for profile in FORMS:
        public, candidate = (f"{profile}-{kind}" for kind in ("published", "candidate"))
        retain_space_age = previous is not None and profile == "space_age"
        selected_root = args.retained_run_root if retain_space_age else args.run_root
        selected_plan = previous if retain_space_age else plan
        selected = {arm: verify_arm(selected_root / arm / "result.json", selected_plan, arm, old or retain_space_age)
                    for arm in (public, candidate)}
        need(selected[public][0] == selected[candidate][0], f"{profile} technology or settings changed between packages")
        result.update({arm: observation[1] for arm, observation in selected.items()})
    status = "verified-retained-availability-copper-quantity-unobserved" if old else "verified-native-observations"
    print(json.dumps({"status": status, "arms": result}, indent=2))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(required=True)
    compose = commands.add_parser("prepare")
    for name in ("engine", "library", "published", "output"):
        compose.add_argument("--"+name, type=Path, required=True)
    compose.set_defaults(action=prepare)
    readback = commands.add_parser("verify")
    readback.add_argument("--packet", type=Path, required=True)
    readback.add_argument("--packet-sha256", required=True)
    readback.add_argument("--run-root", type=Path, required=True)
    readback.add_argument("--retained-packet", type=Path)
    readback.add_argument("--retained-run-root", type=Path)
    readback.set_defaults(action=verify)
    args = cli.parse_args()
    args.action(args)
