"""Require the native order and foreign flag outcome for both controlled transitions."""
import argparse
import json
from pathlib import Path

ORDER = ("angelsrefining", "aaa-mir-board-foreign-choice", "more-infinite-research",
         "mir-fixture-bob-electronics-paid-roundtrip")


def exactly_one(lines, fragment):
    matches = [i for i, line in enumerate(lines) if fragment in line]
    if len(matches) != 1:
        raise ValueError(f"expected one {fragment!r}, got {len(matches)}")
    return matches[0]


def audit(path, phase, version, cap):
    lines = path.read_text(encoding="utf-8").splitlines()
    order = [exactly_one(lines, f"Checksum for script __{mod}__/control.lua:") for mod in ORDER]
    if order != sorted(order):
        raise ValueError(f"{path}: incorrect script order {order}")
    tag = "[MIR5_BOARD_FOREIGN_CHOICE] "
    choice_at = exactly_one(lines, tag)
    choice = json.loads(lines[choice_at].split(tag, 1)[1])
    outcome = {"phase": phase, "actor": version, "force": "mir-board-foreign",
               "technology": "recipe-prod-research_bob_wooden_board-1", "ceiling": cap}
    if (any(choice.get(key) != value for key, value in outcome.items())
            or choice.get("incoming") is not True or choice.get("applied") is not False):
        raise ValueError(f"{path}: incorrect foreign choice {choice}")
    tag = "[MIR5_NATIVE_FIXTURE] RESULT "
    result_at = exactly_one(lines, tag)
    result = json.loads(lines[result_at].split(tag, 1)[1])
    witness = result["witnesses"]
    if (not order[-1] < choice_at < result_at or result.get("case") != "bob-electronics-paid-roundtrip"
            or result.get("stage") != "initial" or result.get("status") != "passed"
            or witness.get("role") != phase or witness.get("actor") != version
            or witness["foreign"].get("enabled") is not False):
        raise ValueError(f"{path}: paid actor did not verify the foreign flag after the companion")
    print(f"{phase}: verified Angel -> companion -> MIR -> paid actor, true -> false -> false")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hold-stdout", type=Path, required=True)
    parser.add_argument("--return-stdout", type=Path, required=True)
    args = parser.parse_args()
    audit(args.hold_stdout, "hold", "0.2.0", 0)
    audit(args.return_stdout, "return", "0.3.0", 3)
