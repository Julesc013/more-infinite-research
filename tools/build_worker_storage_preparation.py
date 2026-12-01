"""Build a private worker preparation mod for a witnessed legacy save."""

import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import zipfile
import zlib

from read_save_mod_checksums import PREPARATION_MOD, inspect_save, verify_save, verify_save_log


ROOT = Path(__file__).resolve().parents[1]
NAME = PREPARATION_MOD
VERSION = "0.1.0"
CHECKPOINT = "research/worker_storage_checkpoint.lua"
NATIVE_QUEUE = "research/native_research_queue.lua"
CREDIT_CONTRACTS = "research/native_credit_contracts.lua"
WORKER_CONTRACT = "research/worker_storage_contract.lua"
SPACE_AGE_MODS = ("base", "elevated-rails", "quality", "recycler", "space-age")


def build(save, witness_path, output, previous_formula=None, *, factorio_log=None, verify_at_startup=False):
    if sum((witness_path is not None, factorio_log is not None, verify_at_startup)) != 1:
        raise ValueError("choose a witness JSON file, a Factorio startup log or live startup verification")
    if verify_at_startup:
        if previous_formula is not None:
            raise ValueError("previous-formula preparation requires a verified predecessor")
        proof = inspect_save(save)
        evidence = {"evidence": "pending-live-startup"}
    elif factorio_log is not None:
        proof = verify_save_log(save, factorio_log)
        evidence = {"factorio_log_sha256": proof["factorio_log_sha256"]}
    else:
        witness_bytes = witness_path.read_bytes()
        proof = verify_save(save, json.loads(witness_bytes.decode("utf-8-sig")))
        evidence = {"witness_sha256": sha256(witness_bytes).hexdigest()}
    selection = {name: row["version"] for name, row in proof["mods"].items()}
    engine = proof["engine"]
    mir = selection.get("more-infinite-research")
    if engine == "2.0.77" and mir == "4.7.20002" and selection.get("space-exploration") == "0.7.57":
        factorio_version = "2.0"
        dependencies = ["base = 2.0.77", "more-infinite-research >= 4.7.20002", "space-exploration = 0.7.57"]
    elif (engine in ("2.1.24", "2.1.25") and mir == "4.7.21003"
          and "space-exploration" not in selection
          and all(selection.get(name) == engine for name in SPACE_AGE_MODS)):
        if previous_formula is not None:
            raise ValueError("previous-formula preparation is available only for Space Exploration on Factorio 2.0.77")
        factorio_version = "2.1"
        # Let the original 2.1.24 helper load on 2.1.25. The saved profile and
        # MIR's checkpoint reader still require the exact synchronized patch.
        operator = ">=" if engine == "2.1.24" else "="
        dependencies = [f"{name} {operator} {engine}" for name in SPACE_AGE_MODS]
        dependencies.append("more-infinite-research >= 4.7.21003")
    else:
        raise ValueError("expected the published MIR 4.7.20002 Space Exploration predecessor on Factorio 2.0.77 "
                         "or MIR 4.7.21003 with synchronized official Space Age mods on Factorio 2.1.24 or 2.1.25")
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
    info = {
        "name": NAME, "version": VERSION, "title": "MIR Worker Storage Preparation",
        "author": "Julesc013", "factorio_version": factorio_version, "dependencies": dependencies,
    }
    root = f"{NAME}_{VERSION}"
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
        if previous_formula is not None:
            formula = json.dumps(previous_formula, ensure_ascii=False)
            members["data.lua"] = (
                'local checkpoint = require("research.worker_storage_checkpoint")\n'
                'if checkpoint.decode_worker_version(mods["more-infinite-research"]) == "f200" then\n'
                f'  data:extend{{{{type="mod-data", name="{NAME}", data={{formula={formula}}}}}}}\n'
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
    args = parser.parse_args()
    try:
        result = build(args.save, args.witness, args.output_directory, args.previous_formula,
                       factorio_log=args.factorio_log, verify_at_startup=args.verify_at_startup)
    except (OSError, ValueError, zipfile.BadZipFile, zlib.error) as error:
        parser.exit(1, f"{error}\n")
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
