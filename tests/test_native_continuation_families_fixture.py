"""Portable fixture-source checks; native execution remains a separate gate."""
import argparse
import json
from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests/fixtures/native-continuation-families"


class NativeContinuationFamiliesFixtureTests(unittest.TestCase):
    def _data_world(self, base, factorio_plus=False):
        lua = LuaRuntime(unpack_returned_tuples=True)
        lua.globals().fixture_path = (FIXTURE / "data-updates.lua").as_posix()
        lua.globals().base_version = base
        lua.globals().factorio_plus = factorio_plus
        lua.execute(r'''
          function deep(value)
            if type(value) ~= "table" then return value end
            local out = {}
            for key, item in pairs(value) do out[key] = deep(item) end
            return out
          end
          table.deepcopy = deep
          local function technology(name, effect)
            return {type="technology", name=name, level=tonumber(name:match("(%d+)$")),
              effects={effect}, unit={count=100,time=60,ingredients={{"automation-science-pack",1}}},
              prerequisites={}}
          end
          local raw = {technology={
            ["braking-force-7"]=technology("braking-force-7", {type="train-braking-force-bonus",modifier=.1}),
            ["inserter-capacity-bonus-7"]=technology("inserter-capacity-bonus-7", {type="inserter-stack-size-bonus",modifier=1}),
            ["research-speed-6"]=technology("research-speed-6", {type="laboratory-speed",modifier=.1}),
            ["weapon-shooting-speed-6"]=technology("weapon-shooting-speed-6", {type="gun-speed",ammo_category="bullet",modifier=.1}),
            ["worker-robots-storage-3"]=technology("worker-robots-storage-3", {type="worker-robot-storage",modifier=1}),
            ["laser-shooting-speed-7"]=technology("laser-shooting-speed-7", {type="gun-speed",ammo_category="laser",modifier=.1}),
            ["laser-turret-speed-7"]=technology("laser-turret-speed-7", {type="gun-speed",ammo_category="laser-turret",modifier=.1}),
          }, lab={lab={type="lab",name="lab",researching_speed=1}}}
          data={raw=raw,extend=function(_, rows)
            for _, row in ipairs(rows) do assert(raw.technology[row.name] == nil and raw.lab[row.name] == nil); if row.type == "technology" then raw.technology[row.name]=row else raw.lab[row.name]=row end end
          end}
          mods={base=base_version}
          if factorio_plus then
            mods.factorioplus="test-provider"
            raw.technology["weapon-shooting-speed-7"]=technology("weapon-shooting-speed-7", {type="gun-speed",ammo_category="bullet",modifier=.1})
            raw.technology["weapon-shooting-speed-7"].unit={count=800,time=60,ingredients={{"automation-science-pack",1}}}
          end
          dofile(fixture_path)
          fixture_raw=raw
        ''')
        return lua

    def test_target_metadata_is_explicit_and_does_not_claim_a_player_surface(self):
        expected = {"info-f100.json": "1.0", "info-f110.json": "1.1", "info-f200.json": "2.0", "info.json": "2.1"}
        for name, line in expected.items():
            with self.subTest(name=name):
                item = json.loads((FIXTURE / name).read_text(encoding="utf-8"))
                self.assertEqual(item["name"], "mir-fixture-native-continuation-families")
                self.assertEqual(item["version"], "0.1.2")
                self.assertEqual(item["factorio_version"], line)
                self.assertIn("(?) more-infinite-research", item["dependencies"])

    def test_private_factorio_plus_install_actor_is_separate_from_frozen_fresh_actor(self):
        source = json.loads((FIXTURE / "info-provider-install.json").read_text(encoding="utf-8"))
        frozen = json.loads((FIXTURE / "info.json").read_text(encoding="utf-8"))
        self.assertEqual(frozen["version"], "0.1.2")
        self.assertEqual(source["name"], frozen["name"])
        self.assertEqual(source["version"], "0.1.3")
        self.assertEqual(source["factorio_version"], "2.1")
        self.assertEqual(source["dependencies"], ["base >= 2.1.25", "(?) more-infinite-research"])
        control = (FIXTURE / "control.lua").read_text(encoding="utf-8")
        self.assertIn('FRESH_ACTOR, PROVIDER_INSTALL_ACTOR = "0.1.2", "0.1.3"', control)
        self.assertIn('"provider-install successor must use its earned source save"', control)

    def test_data_updates_provider_constructs_six_independent_finite_stages_on_old_and_new_prefixes(self):
        expected = {
            "1.0.0": {
                "braking-force-8": [("train-braking-force-bonus", None, .15)],
                "inserter-capacity-bonus-8": [("inserter-stack-size-bonus", None, 2), ("stack-inserter-capacity-bonus", None, 4)],
                "laser-turret-speed-8": [("gun-speed", "laser-turret", .5)],
                "research-speed-7": [("laboratory-speed", None, .4)],
                "weapon-shooting-speed-7": [("gun-speed", "bullet", .1), ("gun-speed", "shotgun-shell", .1), ("gun-speed", "cannon-shell", .1), ("gun-speed", "rocket", .1)],
                "worker-robots-storage-4": [("worker-robot-storage", None, 1)],
            },
            "2.1.26": {
                "braking-force-8": [("train-braking-force-bonus", None, .15)],
                "inserter-capacity-bonus-8": [("inserter-stack-size-bonus", None, 2), ("bulk-inserter-capacity-bonus", None, 4)],
                "laser-shooting-speed-8": [("gun-speed", "laser", .5)],
                "research-speed-7": [("laboratory-speed", None, .4)],
                "weapon-shooting-speed-7": [("gun-speed", "bullet", .1), ("gun-speed", "shotgun-shell", .1), ("gun-speed", "cannon-shell", .1), ("gun-speed", "rocket", .1)],
                "worker-robots-storage-4": [("worker-robot-storage", None, 1)],
            },
        }
        for base, vectors in expected.items():
            with self.subTest(base=base):
                raw = self._data_world(base).globals().fixture_raw
                actual = {name for name in vectors if raw.technology[name] is not None}
                self.assertEqual(actual, set(vectors))
                for name, vector in vectors.items():
                    row = raw.technology[name]
                    self.assertEqual(row.max_level, None)
                    self.assertEqual(row.unit.count, 4)
                    self.assertEqual(row.unit.time, 1)
                    self.assertEqual(row.unit.ingredients[1][1], "automation-science-pack")
                    self.assertEqual(row.prerequisites[1], name.rsplit("-", 1)[0] + "-" + str(int(name.rsplit("-", 1)[1]) - 1))
                    observed = [(effect.type, effect.ammo_category, effect.modifier) for effect in row.effects.values()]
                    self.assertEqual(observed, vector)
                self.assertEqual(raw.lab["mir-native-continuation-families-lab"].researching_speed, 60)

    def test_factorio_plus_arm_adds_only_the_lab_and_cannot_mask_upstream_rows(self):
        raw = self._data_world("2.1.26", factorio_plus=True).globals().fixture_raw
        self.assertEqual(raw.technology["weapon-shooting-speed-7"].unit.count, 800)
        self.assertIsNone(raw.technology["braking-force-8"])
        self.assertEqual(raw.lab["mir-native-continuation-families-lab"].researching_speed, 14400)

    def test_only_synthetic_arms_select_existing_bounded_native_prices(self):
        for authentic in (False, True):
            lua = LuaRuntime(unpack_returned_tuples=True)
            lua.globals().path = (FIXTURE / "settings-updates.lua").as_posix()
            lua.globals().authentic = authentic
            count = lua.execute(r'''
              mods=authentic and {factorioplus="2.12.6"} or {}
              data={raw={["int-setting"]={},["double-setting"]={}}}
              local count=0
              local families={"braking-force","inserter-capacity-bonus","laser-shooting-speed",
                "research-speed","weapon-shooting-speed","worker-robots-storage"}
              local fields={{"int-setting","cost-base",8},{"int-setting","cost-linear-increment",8},
                {"double-setting","cost-growth",1},{"int-setting","research-time",1}}
              for _,family in ipairs(families) do for _,v in ipairs(fields) do
                data.raw[v[1]]["mir-"..v[2].."-"..family]={minimum_value=0,maximum_value=1000,default_value=99}
              end end
              assert(loadfile(path))()
              for _,family in ipairs(families) do for _,v in ipairs(fields) do
                assert(data.raw[v[1]]["mir-"..v[2].."-"..family].default_value==(authentic and 99 or v[3]))
                count=count+1
              end end
              return count
            ''')
            self.assertEqual(count, 24)

    def test_control_is_parseable_without_a_native_global_or_game_read(self):
        lua = LuaRuntime(unpack_returned_tuples=True)
        lua.globals().control_path = (FIXTURE / "control.lua").as_posix()
        self.assertTrue(lua.eval("function(path) return loadfile(path) ~= nil end")(lua.globals().control_path))

    def test_controller_declares_current_and_historical_factorio_plus_effect_vectors_and_payment_readback(self):
        control = (FIXTURE / "control.lua").read_text(encoding="utf-8")
        expected = {
            "0.1.1": '"bullet", "shotgun-shell", "cannon-shell", "rocket", "beltfed-bullet"',
            "0.2.99": '"bullet", "shotgun-shell", "cannon-shell", "rocket", "beltfed-bullet", "sniper-shell"',
            "2.7.7": '"bullet", "shotgun-shell", "cannon-shell", "rocket", "beltfed-bullet", "sniper-shell"',
            "2.12.6": '"bullet", "shotgun-shell", "cannon-shell", "rocket", "beltfed-bullet", "box-ammo", "sniper-shell"',
        }
        for version, categories in expected.items():
            self.assertIn(f'["{version}"]={{{categories}}}', control)
        self.assertIn('exact_effect_vector(provider, expected_provider_effects(row, value.target)', control)
        self.assertIn('local MIR_PRICES = {', control)
        self.assertIn('synthetic={8, 16}, authentic={1025, 1537}', control)
        self.assertIn('\\"native_effect_deltas\\"', control)
        self.assertIn('\\"paid_research\\"', control)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lua-runtime-dir", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.lua_runtime_dir.resolve(strict=True)))
    from lupa.lua52 import LuaRuntime
    result = unittest.TextTestRunner(verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(NativeContinuationFamiliesFixtureTests))
    sys.exit(0 if result.wasSuccessful() else 1)
