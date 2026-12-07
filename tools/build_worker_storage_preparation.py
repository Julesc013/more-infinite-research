"""Build a private worker preparation mod for a witnessed legacy save."""

import argparse
from hashlib import sha256
from io import BytesIO
import json
import math
from pathlib import Path
import re
import zipfile
import zlib

from read_save_mod_checksums import PREPARATION_MOD, inspect_save, verify_save, verify_save_log


ROOT = Path(__file__).resolve().parents[1]
NAME = PREPARATION_MOD
VERSION = "0.1.0"
Q114_CURRENT_VERSION = "0.1.1"
FIXED_REMOVAL_VERSION = "0.1.2"
CHECKPOINT = "research/worker_storage_checkpoint.lua"
NATIVE_QUEUE = "research/native_research_queue.lua"
CREDIT_CONTRACTS = "research/native_credit_contracts.lua"
NATIVE_CREDIT_DEFINITIONS = "research/native_credit_definitions.lua"
WORKER_CONTRACT = "research/worker_storage_contract.lua"
BOB_SELECTION = "compatibility/bob_core_selection.lua"
# Early roster refusal mirrors the authoritative pure Lua BobTech/Core selector.
BOB_TECH_EXCLUDED = {"angelssmelting", "Krastorio2", "space-exploration", "Krastorio2-spaced-out", "pycoalprocessing"}
BOB_CORE_REQUIRED = {"boblibrary", "bobores", "bobplates", "bobelectronics"}
BOB_CORE_ANGEL = {"angelsbioprocessing", "angelsbioprocessinggraphics", "angelsrefining", "angelsrefininggraphics",
                  "angelspetrochem", "angelspetrochemgraphics", "angelssmelting", "angelssmeltinggraphics"}
SPACE_AGE_MODS = ("base", "elevated-rails", "quality", "recycler", "space-age")
PY_COAL_MODS = {"pycoalprocessing": "3.0.44", "pycoalprocessinggraphics": "3.0.9", "pypostprocessing": "3.0.42"}
RECIPE_WORK = "mir-prepared-recipe-work"


def recipe_work_lua(path):
    with path.open("rb") as stream:
        payload = stream.read(256 * 1024 + 1)
    if len(payload) > 256 * 1024:
        raise ValueError("prepared recipe work exceeds the export bound")
    rows = json.loads(payload)
    if not isinstance(rows, list):
        raise ValueError("expected a list of prepared recipe quotes")

    def positive_uint(value):
        return type(value) in (int, float) and 0 < value < 2**32 and value % 1 == 0

    def positive_number(value):
        return type(value) in (int, float) and 0 < value < math.inf

    seen = set()
    serialized = []
    for row in rows:
        fields = {"force", "id", "level", "terms"}
        repeated = {"count", "formula", "ignore_price", "multiplier"}
        if not isinstance(row, dict) or row.keys() not in (fields, fields | repeated):
            raise ValueError("invalid prepared recipe quote")
        force, tech, level, terms = (row[key] for key in ("force", "id", "level", "terms"))
        if (not positive_uint(force) or not positive_uint(level) or not isinstance(tech, str)
                or not re.fullmatch(r"recipe-prod-research_[a-z_]+-1", tech)
                or not isinstance(terms, list) or not 4 <= len(terms) <= 66 or len(terms) % 2
                or not positive_uint(terms[0]) or not positive_number(terms[1])):
            raise ValueError("invalid prepared recipe research identity or terms")
        for name, count in zip(terms[2::2], terms[3::2]):
            if not isinstance(name, str) or not name.isprintable() or not positive_number(count):
                raise ValueError("invalid prepared recipe science")
        if (force, tech) in seen or len(set(terms[2::2])) != len(terms[2::2]):
            raise ValueError("duplicate prepared recipe work or science")
        seen.add((force, tech))
        encoded_terms = ",".join(json.dumps(value, ensure_ascii=False) for value in [int(terms[0]), *terms[1:]])
        extra = ""
        if "count" in row:
            count, formula, ignore_price, multiplier = (row[key] for key in ("count", "formula", "ignore_price", "multiplier"))
            if (not positive_uint(count) or not 2 <= count <= 1000 or level + count >= 2**32
                    or not isinstance(formula, str) or not formula.isprintable() or len(formula.encode("utf-8")) > 1024
                    or type(ignore_price) is not bool or not positive_number(multiplier)
                    or ignore_price and multiplier != 1):
                raise ValueError("invalid repeated recipe research terms")
            formula = json.dumps(formula, ensure_ascii=False)
            extra = f',count={int(count)},formula={formula},ignore_price={str(ignore_price).lower()},multiplier={multiplier}'
        serialized.append((force, tech, f'{{force={int(force)},id="{tech}",level={int(level)},terms={{{encoded_terms}}}{extra}}}'))
    if not serialized:
        return None
    return "{" + ",\n".join(entry[2] for entry in sorted(serialized)) + "}"


def build(save, witness_path, output, previous_formula=None, *, factorio_log=None, verify_at_startup=False,
          recipe_work=None, q114_phase=None, fixed_credit_removal=False):
    if sum((witness_path is not None, factorio_log is not None, verify_at_startup)) != 1:
        raise ValueError("choose a witness JSON file, a Factorio startup log or live startup verification")
    if q114_phase is not None and (q114_phase not in ("old", "current") or recipe_work is None):
        raise ValueError("BobTech science preparation phase requires the verified old quote export")
    if fixed_credit_removal and (previous_formula is not None or recipe_work is not None or q114_phase is not None):
        raise ValueError("fixed-credit removal preparation cannot combine worker or BobTech preparation")
    if recipe_work is not None and (factorio_log is None or previous_formula is not None):
        raise ValueError("recipe work requires a verified legacy preparation log and no add-on formula")
    if verify_at_startup:
        if previous_formula is not None:
            raise ValueError("previous-formula preparation requires a verified predecessor")
        proof = inspect_save(save)
        evidence = {"evidence": "pending-live-startup"}
    elif factorio_log is not None:
        proof = verify_save_log(save, factorio_log, with_preparation=recipe_work is not None)
        evidence = {"factorio_log_sha256": proof["factorio_log_sha256"]}
    else:
        witness_bytes = witness_path.read_bytes()
        proof = verify_save(save, json.loads(witness_bytes.decode("utf-8-sig")))
        evidence = {"witness_sha256": sha256(witness_bytes).hexdigest()}
    selection = {name: row["version"] for name, row in proof["mods"].items()}
    engine = proof["engine"]
    mir = selection.get("more-infinite-research")
    q114 = (isinstance(mir, str) and re.fullmatch(r"5\.0\.210[0-9]{2}", mir)
            and int(mir[-2:]) <= 45 and isinstance(engine, str) and re.fullmatch(r"2\.1\.[0-9]+", engine)
            and isinstance(selection.get("bobtech"), str) and bool(selection.get("bobtech"))
            and all(selection.get(name) == engine for name in SPACE_AGE_MODS)
            and not BOB_TECH_EXCLUDED.intersection(selection)
            and (not BOB_CORE_REQUIRED.issubset(selection) or BOB_CORE_ANGEL.intersection(selection)))
    if q114_phase is not None and not q114:
        raise ValueError("BobTech science preparation requires its exact MIR5 F210 predecessor selection")
    fixed_removal_match = (re.fullmatch(r"5\.(0|[1-9][0-9]{0,4})\.200\d\d", mir)
                           if isinstance(mir, str) else None)
    fixed_removal_source = (engine == "2.0.77" and fixed_removal_match is not None
                            and int(fixed_removal_match.group(1)) <= 65535
                            and "space-exploration" not in selection
                            and all(selection.get(name) == engine
                                    for name in ("base", "elevated-rails", "quality", "space-age")))
    if fixed_credit_removal and not fixed_removal_source:
        raise ValueError("fixed-credit removal preparation requires an exact MIR5 F200 Factorio 2.0.77 Space Age predecessor")
    if fixed_credit_removal:
        factorio_version = "2.0"
        dependencies = ["base = 2.0.77", "elevated-rails = 2.0.77", "quality = 2.0.77",
                        f"more-infinite-research >= {mir}", "? space-age = 2.0.77"]
    elif engine == "2.0.77" and mir == "4.7.20002" and selection.get("space-exploration") == "0.7.57":
        factorio_version = "2.0"
        dependencies = ["base = 2.0.77", "more-infinite-research >= 4.7.20002", "space-exploration = 0.7.57"]
    elif (engine == "2.0.77" and mir == "4.7.20002" and selection.get("base") == engine
          and "space-exploration" not in selection
          and all(selection.get(name) == version for name, version in PY_COAL_MODS.items())):
        if previous_formula is not None:
            raise ValueError("previous-formula preparation is available only for Space Exploration on Factorio 2.0.77")
        factorio_version = "2.0"
        dependencies = ["base = 2.0.77", "more-infinite-research >= 4.7.20002"]
        dependencies.extend(f"{name} = {version}" for name, version in PY_COAL_MODS.items())
    elif (engine in ("2.1.23", "2.1.24", "2.1.25", "2.1.26") and mir == "4.7.21003"
          and "space-exploration" not in selection
          and all(selection.get(name) == engine for name in SPACE_AGE_MODS)):
        if previous_formula is not None:
            raise ValueError("previous-formula preparation is available only for Space Exploration on Factorio 2.0.77")
        if recipe_work is not None:
            raise ValueError("recipe work preparation is available only for supported Factorio 2.0.77 predecessors")
        factorio_version = "2.1"
        # Allow a witnessed forward destination. Capture still requires the
        # exact original selection, and MIR checks every saved frame and the
        # complete synchronized engine change before a transfer.
        dependencies = [f"{name} >= {engine}" for name in SPACE_AGE_MODS]
        dependencies.append("more-infinite-research >= 4.7.21003")
    elif q114:
        if previous_formula is not None or (recipe_work is not None and q114_phase is None):
            raise ValueError("BobTech science preparation requires an explicit old/current quote phase")
        factorio_version = "2.1"
        dependencies = [f"{name} = {engine}" for name in SPACE_AGE_MODS]
        dependencies.extend((f"more-infinite-research >= {mir}", f"bobtech = {selection['bobtech']}"))
    else:
        raise ValueError("expected the published MIR 4.7.20002 Space Exploration or exact Py Coal predecessor on Factorio 2.0.77 "
                         "or MIR 4.7.21003 with synchronized official Space Age mods on Factorio 2.1.23, 2.1.24, 2.1.25 or 2.1.26; "
                         "or a witnessed pre-correction MIR5 BobTech Space Age predecessor")
    if NAME in selection:
        raise ValueError("start with the original save before worker preparation")
    if not all(name.isprintable() and version.isprintable() for name, version in selection.items()):
        raise ValueError("the original mod selection cannot be serialized")
    if previous_formula is not None and (not previous_formula.isprintable() or len(previous_formula.encode("utf-8")) > 1024):
        raise ValueError("the observed worker formula cannot be serialized")
    profile = "return {\n" + "".join(
        f"  [{json.dumps(name, ensure_ascii=False)}] = {json.dumps(version)},\n"
        for name, version in sorted(selection.items())
    ) + "}\n"
    version = FIXED_REMOVAL_VERSION if fixed_credit_removal else Q114_CURRENT_VERSION if q114_phase == "current" else VERSION
    info = {
        "name": NAME, "version": version, "title": "MIR Worker Storage Preparation",
        "author": "Julesc013", "factorio_version": factorio_version, "dependencies": dependencies,
    }
    root = f"{NAME}_{version}"
    buffer = BytesIO()
    with zipfile.ZipFile(buffer, "w") as package:
        members = {
            "info.json": json.dumps(info, indent=2) + "\n",
            "control.lua": (ROOT / "tools/worker_storage_preparation.lua").read_text(encoding="utf-8"),
            "profile.lua": profile,
            CHECKPOINT: (ROOT / "source" / CHECKPOINT).read_bytes(),
            NATIVE_QUEUE: (ROOT / "source" / NATIVE_QUEUE).read_bytes(),
            CREDIT_CONTRACTS: (ROOT / "source" / CREDIT_CONTRACTS).read_bytes(),
            WORKER_CONTRACT: (ROOT / "source" / WORKER_CONTRACT).read_bytes(),
            "LICENSE": (ROOT / "source/LICENSE").read_bytes(),
        }
        if q114:
            members[BOB_SELECTION] = (ROOT / "source" / BOB_SELECTION).read_bytes()
        if fixed_credit_removal:
            members[NATIVE_CREDIT_DEFINITIONS] = (ROOT / "source" / NATIVE_CREDIT_DEFINITIONS).read_bytes()
            # A control-only helper is not identified by Factorio's native
            # data-stage selection log. Give this private archive a read-only
            # loading entry; do not create or change any prototypes.
            members["data.lua"] = 'log("[MIR fixed credit preparation] selected")\n'
        if previous_formula is not None:
            formula = json.dumps(previous_formula, ensure_ascii=False)
            members["data.lua"] = (
                'local checkpoint = require("research.worker_storage_checkpoint")\n'
                'if checkpoint.decode_worker_version(mods["more-infinite-research"]) == "f200" then\n'
                f'  data:extend{{{{type="mod-data", name="{NAME}", data={{formula={formula}}}}}}}\n'
                'end\n'
            )
        rows = recipe_work_lua(recipe_work) if recipe_work is not None else None
        if q114 and q114_phase is not None and rows is None:
            rows = "{}"  # Explicitly witnessed absence still needs the two-phase marker.
        if rows is not None:
            edition = "f210" if q114 else "f200"
            phase = f'q114_phase="{q114_phase}",' if q114 else ""
            members["data.lua"] = (
                'local checkpoint = require("research.worker_storage_checkpoint")\n'
                f'if checkpoint.decode_worker_version(mods["more-infinite-research"]) == "{edition}" then\n'
                f'  data:extend{{{{type="mod-data", name="{RECIPE_WORK}", data={{{phase}quotes={rows}}}}}}}\n'
                'end\n'
            )
        for name, value in members.items():
            package.writestr(zipfile.ZipInfo(f"{root}/{name}"), value, compress_type=zipfile.ZIP_DEFLATED)
    payload = buffer.getvalue()
    output.mkdir(parents=True, exist_ok=True)
    archive = output / f"{root}.zip"
    with archive.open("xb") as file:
        file.write(payload)
    return {
        "original_save_sha256": proof["save_sha256"],
        **evidence,
        "archive": str(archive),
        "archive_sha256": sha256(payload).hexdigest(),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("save", type=Path, help="Protected Factorio predecessor save")
    evidence = parser.add_mutually_exclusive_group(required=True)
    evidence.add_argument("--witness", type=Path, help="Mod versions and data checksums from the original native setup")
    evidence.add_argument("--factorio-log", type=Path, help="Startup log from the original mod selection")
    evidence.add_argument("--verify-at-startup", action="store_true",
                          help="Stage an archive for the local runner to verify before recording a checkpoint")
    parser.add_argument("--output-directory", type=Path, required=True, help="Private output outside the active mod library")
    parser.add_argument("--previous-formula", help="Exact worker price formula observed in the verified predecessor")
    parser.add_argument("--recipe-work", type=Path, help="Recipe quote export from the verified preparation run")
    parser.add_argument("--q114-phase", choices=("old", "current"), help="Private witnessed BobTech old/current science phase")
    parser.add_argument("--fixed-credit-removal", action="store_true",
                        help="Build the exact F200 Space Age empty fixed-credit removal witness")
    args = parser.parse_args()
    try:
        result = build(args.save, args.witness, args.output_directory, args.previous_formula,
                       factorio_log=args.factorio_log, verify_at_startup=args.verify_at_startup, recipe_work=args.recipe_work,
                       q114_phase=args.q114_phase, fixed_credit_removal=args.fixed_credit_removal)
    except (OSError, ValueError, zipfile.BadZipFile, zlib.error) as error:
        parser.exit(1, f"{error}\n")
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
