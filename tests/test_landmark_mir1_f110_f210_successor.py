"""Focused source controls for the direct protected F110 -> F210 proposal.

These controls do not start Factorio or claim a migrated save was accepted.
"""
import hashlib
import json
from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import read_mod_settings_dat as reader
import write_mod_settings_dat as writer


class LandmarkMIR1F110F210SuccessorControls(unittest.TestCase):
    settings = {
        "ips-cost-base-research_character_mining_speed": 8,
        "ips-cost-growth-research_character_mining_speed": 2,
        "ips-research-time-research_character_mining_speed": 1,
    }

    def test_exact_profile_and_two_fixture_identities(self):
        profile = json.loads((ROOT / "tests/profiles/landmark-mir1-f110-f210-successor-r01.json").read_text(encoding="utf-8"))
        self.assertEqual((profile["kind"], profile["stage"], profile["target"], profile["factorio_line"]),
                         ("landmark-mir1-f110-f210-successor", "direct", "f210", "2.1"))
        self.assertEqual(profile["engine"], {"version": "2.1.26", "sha256": "41DB83B32D0818EA8B6097566ADE48E86DD7248B7E4995D3EDDEF9AE1CB3927D"})
        self.assertEqual(profile["source"]["protected_save_sha256"], "F7B5BF9CDBE9627963AB40533AF7621EA10EE1741AA9CAA05D78D9DBD0940388")
        self.assertEqual(profile["source"]["settings"]["sha256"], "48C07B22C82A8A646F4CB1F42BE8BC181A9891D75BD5F55593EF0AF0C097F3F9")
        self.assertEqual(profile["source"]["settings"]["startup"], self.settings)
        self.assertEqual(profile["successor_fixture"], {"name": "mir-fixture-mir5-historical-transition", "version": "0.1.2"})
        self.assertEqual(profile["archive_sha256"], {
            "more-infinite-research_5.0.21053.zip": "8A4C6EE3E6C5EAB3F4AB41096B85D31D311F6080C9573372E6C72FC5885E3684",
            "mir-fixture-mir5-active-mods-observer_0.1.0.zip": "A15A7D628D66953D2E0C4D4FA288F47CBF9C5678327C7EB3D23ADB5DC78331C0",
        })
        successor = json.loads((ROOT / "tests/fixtures/historical-transition/f210-successor/info.json").read_text(encoding="utf-8"))
        self.assertEqual(profile["source"]["source_fixture"]["version"], "0.1.1")
        self.assertEqual(successor["version"], "0.1.2")

    def test_old_and_successor_settings_are_exact_distinct_engine_encodings(self):
        vectors = {
            "1.1.110": "48C07B22C82A8A646F4CB1F42BE8BC181A9891D75BD5F55593EF0AF0C097F3F9",
            "2.1.26": "3FC40AC0F02C27D936081864BBBFA685F5068E898D674CBFB632BB0F1A2D999A",
        }
        for engine, expected in vectors.items():
            with self.subTest(engine=engine):
                body = writer.encode(engine, self.settings)
                self.assertEqual(len(body), 292)
                self.assertEqual(hashlib.sha256(body).hexdigest().upper(), expected)
                self.assertEqual(reader.decode(body), {"engine": engine, "startup": self.settings})

    def test_actor_preserves_identity_and_observes_before_writes(self):
        target = (ROOT / "tests/fixtures/historical-transition/f210-successor/target-literal.lua").read_text(encoding="utf-8")
        data = (ROOT / "tests/fixtures/historical-transition/f210-successor/data-final-fixes.lua").read_text(encoding="utf-8")
        control = (ROOT / "tests/fixtures/historical-transition/f210-successor/control.lua").read_text(encoding="utf-8")
        self.assertIn('direct="recipe-prod-research_character_mining_speed-1"', target)
        self.assertIn('queue_probe="braking-force-1"', target)
        self.assertIn('source_level=2, source_next_price=16, source_progress=.42', target)
        self.assertIn('unit.count_formula == "8*2^(L-1)" and unit.time == 1', data)
        self.assertNotIn("unit.count = ", data)
        self.assertLess(control.index("capture_pre_write(state)"), control.index("create_successor_lab(state)"))
        self.assertIn("state.f210_successor_saved = 0, false", control)
        self.assertIn('state.phase = "f210-successor-settling"', control)
        self.assertIn("count-excludes-stored", control)
        self.assertIn("count-includes-stored", control)
        self.assertNotIn("state.source_lab.active", control)
        self.assertNotIn("get_saved_technology_progress", control)

    def test_runner_has_only_the_named_modern_admission(self):
        runner = (ROOT / "tools/Invoke-NativeFixture.ps1").read_text(encoding="utf-8")
        self.assertIn("[switch]$LandmarkMIR1F110F210Successor", runner)
        self.assertIn("Read-LandmarkMIR1F110SourceSettings", runner)
        self.assertIn("-ceq '48C07B22C82A8A646F4CB1F42BE8BC181A9891D75BD5F55593EF0AF0C097F3F9'", runner)
        self.assertIn("-ceq 'F7B5BF9CDBE9627963AB40533AF7621EA10EE1741AA9CAA05D78D9DBD0940388'", runner)
        self.assertIn("native-fixture-production-and-two-cold-reloads", runner)
        self.assertIn("landmark F210 observer projection membership differs", runner)
        self.assertIn("(Get-FixtureSha $projected) -ceq (Get-FixtureSha (Join-Path $observerSource $member))", runner)
        self.assertNotIn("F100F110Forward", runner)


if __name__ == "__main__":
    unittest.main()
