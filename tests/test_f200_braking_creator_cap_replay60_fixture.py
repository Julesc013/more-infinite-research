"""Static admission for the versioned F200 braking creator/cap replay actors.

The native chain separately verifies each materialized file against the supplied
``fixture_commit``.  This control keeps the tracked .60 projection narrow and
makes its actor/predecessor aliases explicit before a candidate is admitted.
"""

from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "f200-braking-creator-cap"
REPLAY = FIXTURE / "replay60"
MIR_VERSION = "5.0.20060"
FIXTURE_NAME = "mir-fixture-mir5-f200-braking-creator-cap"

EXPECTED = (
    ("mir-source", "mir", "source", 0, "0.1.2", None),
    ("mir-finite", "mir", "finite", 10, "0.2.2", "0.1.2"),
    ("mir-relaxed", "mir", "relaxed", 0, "0.3.2", "0.2.2"),
    ("foreign-source", "foreign", "source", 0, "0.4.2", None),
    ("foreign-finite", "foreign", "finite", 10, "0.5.2", "0.4.2"),
    ("foreign-relaxed", "foreign", "relaxed", 0, "0.6.2", "0.5.2"),
)


class F200BrakingCreatorCapReplay60FixtureTests(unittest.TestCase):
    maxDiff = None

    def test_manifest_has_only_the_sealed_six_stage_replay(self) -> None:
        manifest = json.loads((REPLAY / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(
            manifest,
            {
                "schema": 1,
                "kind": "MIRF200BrakingCreatorCapReplay60FixtureV1",
                "candidate": {"target": "f200", "version": MIR_VERSION},
                "shared_members": {
                    "fixture_control.lua": "tests/fixtures/f200-braking-creator-cap/fixture_control.lua",
                    "fixture_data.lua": "tests/fixtures/f200-braking-creator-cap/fixture_data.lua",
                },
                "phases": [
                    {
                        "name": name,
                        "topology": topology,
                        "stage": stage,
                        "cap": cap,
                        "version": version,
                        "predecessor_version": predecessor,
                    }
                    for name, topology, stage, cap, version, predecessor in EXPECTED
                ],
            },
        )

    def test_each_actor_only_rebinds_the_sealed_versioned_stage(self) -> None:
        for name, topology, stage, cap, version, predecessor in EXPECTED:
            with self.subTest(phase=name):
                actor = REPLAY / name
                info = json.loads((actor / "info.json").read_text(encoding="utf-8"))
                self.assertEqual(info["name"], FIXTURE_NAME)
                self.assertEqual(info["version"], version)
                self.assertEqual(info["factorio_version"], "2.0")
                self.assertEqual(
                    info["dependencies"],
                    ["base = 2.0.77", f"more-infinite-research = {MIR_VERSION}"],
                )
                self.assertEqual(
                    (actor / "data-final-fixes.lua").read_text(encoding="utf-8").strip(),
                    'require("__mir-fixture-mir5-f200-braking-creator-cap__/fixture_data").accelerate('
                    f'"{topology}", {cap}, "{version}", "{MIR_VERSION}")',
                )
                predecessor_literal = "nil" if predecessor is None else f'"{predecessor}"'
                self.assertEqual(
                    (actor / "control.lua").read_text(encoding="utf-8").strip(),
                    'require("__mir-fixture-mir5-f200-braking-creator-cap__/fixture_control").apply('
                    f'"{topology}", "{stage}", "{version}", {cap}, {predecessor_literal}, "{MIR_VERSION}")',
                )

    def test_replay_uses_the_existing_stage_logic_and_no_new_controller(self) -> None:
        shared = {
            "fixture_control.lua": "tests/fixtures/f200-braking-creator-cap/fixture_control.lua",
            "fixture_data.lua": "tests/fixtures/f200-braking-creator-cap/fixture_data.lua",
        }
        for name, *_ in EXPECTED:
            with self.subTest(phase=name):
                old = FIXTURE / name
                replay = REPLAY / name
                for member in ("data.lua", "settings-updates.lua"):
                    self.assertFalse((replay / member).exists(), member)
                    self.assertTrue((old / member).is_file(), member)
                self.assertFalse((replay / "fixture_control.lua").exists())
                self.assertFalse((replay / "fixture_data.lua").exists())
        manifest = json.loads((REPLAY / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["shared_members"], shared)

    def test_shared_actors_retain_59_default_and_admit_only_60_replay(self) -> None:
        data = (FIXTURE / "fixture_data.lua").read_text(encoding="utf-8")
        control = (FIXTURE / "fixture_control.lua").read_text(encoding="utf-8")
        self.assertIn('mir_version = mir_version or "5.0.20059"', data)
        self.assertIn('mir_version == "5.0.20059" or mir_version == "5.0.20060"', data)
        self.assertIn('mods["more-infinite-research"] == mir_version', data)
        self.assertIn('mir_version=mir_version or "5.0.20059"', control)
        self.assertIn('mir_version=="5.0.20059" or mir_version=="5.0.20060"', control)
        self.assertIn('[MIR]=mir_version', control)
        self.assertNotIn('or mir_version=="5.0.20061"', control)
        self.assertNotIn('or mir_version == "5.0.20061"', data)


if __name__ == "__main__":
    unittest.main()
