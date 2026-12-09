"""Derive one diagnostic save by replacing only the exact scenario actor."""

import argparse
import copy
import hashlib
import json
from pathlib import Path
import zipfile


SOURCE_SHA256 = "93E8E7ACA2CC0D3EC74F7BE300DA67D9F65CED4222DD4DC9C4CF9977EBA0DB0B"
OLD_ACTOR_SHA256 = "3E20098B7A25A0D0761C35E27C61788496E9430CC74B34501392E22F99003371"
MEMBER = "provider-outgoing/control.lua"


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest().upper()


def derive_seed(source, actor, output, receipt, source_sha=SOURCE_SHA256,
                old_actor_sha=OLD_ACTOR_SHA256, actor_sha=None):
    source, actor, output, receipt = (Path(p).resolve() for p in (source, actor, output, receipt))
    if len({source, actor, output, receipt}) != 4 or output.exists() or receipt.exists():
        raise ValueError("Use distinct existing inputs and fresh output/receipt paths")
    if not actor_sha or sha256(source) != source_sha or sha256(actor) != actor_sha:
        raise ValueError("The reviewed source or replacement actor hash differs")
    replacement = actor.read_bytes()
    with zipfile.ZipFile(source) as original:
        names = original.namelist()
        if len(names) != len(set(names)) or names.count(MEMBER) != 1 or original.testzip() is not None:
            raise ValueError("The retained source archive is incomplete or ambiguous")
        if hashlib.sha256(original.read(MEMBER)).hexdigest().upper() != old_actor_sha:
            raise ValueError("The original scenario actor differs")
        with zipfile.ZipFile(output, "x") as changed:
            changed.comment = original.comment
            for info in original.infolist():
                changed.writestr(copy.copy(info), replacement if info.filename == MEMBER else original.read(info))
        with zipfile.ZipFile(output) as changed:
            if changed.namelist() != names or changed.testzip() is not None or changed.read(MEMBER) != replacement:
                raise ValueError("The derived save did not retain its complete member inventory")
            if any(changed.read(name) != original.read(name) for name in names if name != MEMBER):
                raise ValueError("A non-actor archive member changed")
    if sha256(source) != source_sha or sha256(actor) != actor_sha:
        raise ValueError("A protected input changed during derivation")
    result = {"kind": "MIRFerrumAbsenceActorSeedV1", "source": str(source),
              "source_sha256": source_sha, "source_member_sha256": old_actor_sha,
              "actor": str(actor), "actor_sha256": actor_sha, "member": MEMBER,
              "output": str(output), "output_sha256": sha256(output),
              "unchanged_members": len(names) - 1}
    with receipt.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, sort_keys=True, indent=2)
        stream.write("\n")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--actor", type=Path, required=True)
    parser.add_argument("--actor-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--receipt", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(derive_seed(args.source, args.actor, args.output, args.receipt,
                                 actor_sha=args.actor_sha256.upper()), sort_keys=True))
