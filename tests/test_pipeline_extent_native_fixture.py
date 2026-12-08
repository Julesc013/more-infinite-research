"""Projection/runner contract for the physical pipeline fixture, not native proof."""

import json
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests/fixtures/pipeline-extent-native"


class PipelineExtentFixtureTests(unittest.TestCase):
    def test_projection_identity_and_default_selectors(self):
        self.assertEqual({p.name for p in (FIXTURE / "core").iterdir()},
                         {"settings.lua", "data.lua", "data-final-fixes.lua", "control.lua"})
        for arm, setting, version in (("default", "100", "0.2.0"),
                                      ("experimental", "150", "0.2.1"), ("zero", "150", "0.2.2")):
            selector = (FIXTURE / "arms" / arm / "settings-updates.lua").read_text(encoding="utf8")
            self.assertEqual(selector.splitlines(), [
                'data.raw["string-setting"]["mir-fixture-pipeline-extent-case"].default_value = "' + arm + '"',
                'data.raw["string-setting"]["mir-pipeline-extent-multiplier"].default_value = "' + setting + '"',
            ])
            for target, line, minimum, mir in (("f200", "2.0", "2.0.77", "5.0.20058"),
                                              ("f210", "2.1", "2.1.23", "5.0.21058")):
                with self.subTest(arm=arm, target=target):
                    info = json.loads((FIXTURE / target / (arm + ".json")).read_text(encoding="utf8"))
                    self.assertEqual(info["name"], "mir-fixture-mir5-pipeline-extent-native")
                    self.assertEqual((info["version"], info["factorio_version"]), (version, line))
                    self.assertEqual(info["dependencies"], ["base >= " + minimum, "more-infinite-research = " + mir])

    def test_runner_markers_and_separate_zero_arm(self):
        actor = (FIXTURE / "core/control.lua").read_text(encoding="utf8")
        runner = (ROOT / "tools/Invoke-NativeFixture.ps1").read_text(encoding="utf8")
        self.assertEqual(re.findall(r'game\.server_save\("([^"]+)"\)', actor), ["mir5-native-complete"])
        self.assertIn("mir5-native-complete.zip", runner)
        self.assertIn("network.machine.active, network.pump.active = false, false", actor)
        self.assertIn("network.machine.disabled_by_script, network.pump.disabled_by_script = true, true", actor)
        self.assertIn('[MIR5_NATIVE_FIXTURE] RESULT ', actor)
        self.assertIn('marker("initial", state)', actor)
        self.assertIn('marker("reload", state)', actor)
        self.assertIn('[MIR5_PIPELINE_EXTENT_VALIDITY] RESULT ', actor)
        self.assertIn('physical_semantics=false', actor)
        self.assertIn('if MODE == "zero" then return end', actor)
        self.assertEqual(actor.count(".insert_fluid{"), 1)
        self.assertIn("supply.insert_fluid{", actor)


if __name__ == "__main__":
    unittest.main()
