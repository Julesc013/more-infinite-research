"""Published cost-family expectations through the named native-owner boundary; host only."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

from historical_sources import read_published_source
from generator_world import lua_table
from probe_native_continuation_boundaries import compare_cost_map, cost_map
import native_family_product_world as fixture

ROOT = Path(__file__).resolve().parents[1]
LEGACY = {
    "prototypes.mir.domain.native_owner.cost_model": "A74598753DD9E990BC23291010901ACE499725363967FB41E374CDCA34B37CE9",
    "prototypes.mir.domain.research_cost.classification": "6208A3BDBEE81D0B7391F2BB25CA8ABFDECC01527E3827D4B80C4431ED9139D1",
    "prototypes.mir.domain.research_cost.model": "89072B22B2ADE5D0DFEF8FAB60DFFC5B784466364F0D5E875B1BF18C90ABA32A",
    "prototypes.mir.domain.research_cost.formula": "574C8B3CD07E91A4ECFECD8259443E568940C27EC5FC137E2D25FF5A38F30627",
    "prototypes.mir.domain.research_cost.validation": "2A66484BB453D7C9BF18F29DB3DF54CF45404603004A0993463EC7553DFF28D0",
    "prototypes.mir.core.deepcopy": "D18F286FD1AAFA9648133B7E32217F6B4B1E7697B2590D7A793F165447F3524C",
    "prototypes.mir.core.fingerprint": "737FF86E4507177CA0986B92A0A8C383FF82EB00D3534A87AAD9FBCAE057F05A",
}
FORMULAS = [
    "1000", "1000+250*(L-1)", "250*L+750", "(L+3)*250", "1000/2+250*L",
    "1.5^L*1000", "1000*1.5^(L-1)", "2^(L+2)*1000",
    "(1000+250*(L-1))*1.25^(L-1)", "1.25^(L-1)*(1000+250*(L-1))",
    "1e3+2.5e2*(l-1)", "-(250-500*L)+1000", "2^(L-1)",
    "1^(L-1)", "L^0+999", "(L*L)^0*1000",
]
UNKNOWN = [
    "1000+100*L^2", "1000+0.5*(L-1)", "1000-250*(L-1)", "0", "1e301",
    "1000*0.9^(L-1)", "1000/0", "1000+sin(L)", "1000+L*L", "1000--comment",
]


class NativeOwnerCostTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.product_producer = fixture.read_product_producer(ROOT)
        # Exact complete modules from the published4.7.2 Git object; all seven
        # bodies are also identical at4.7.3. No live-source fallback or retired
        # compiler/controller is executed. These pure modules are host oracles.
        cls.originals = {name: read_published_source(ROOT, "source/" + name.replace(".", "/") + ".lua", sha).decode()
                         for name, sha in LEGACY.items()}

    def setUp(self):
        self.case = fixture.NativeFamilyProductWorld(
            LuaRuntime, source_root=ROOT / "source", producer=self.product_producer)
        self.lua = self.case.lua
        self.lua.globals().legacy_sources = lua_table(self.lua, self.originals)
        self.lua.execute('''
          for name,source in pairs(legacy_sources) do
            package.preload[name]=assert(load(source,"@published472/"..name,"t",_G))
          end
          original_cost=require("prototypes.mir.domain.native_owner.cost_model")
          function original_style(unit)
            local ok,model=pcall(original_cost.classify,unit,nil,{technology_name="processing-unit-productivity"})
            if not ok or model.style=="preserve-only" then return nil end
            return model.style=="fixed-count" and "fixed-count" or "formula"
          end
          function original_configured(unit,base,increment,growth)
            local model=original_cost.classify(unit,nil,{technology_name="processing-unit-productivity"})
            return assert(original_cost.configure(model,{base=base,linear_increment=increment,growth=growth}))
          end
        ''')

    def unit(self, cost):
        return {"count": cost} if isinstance(cost, (int, float)) else {"count_formula": cost}

    def configure(self, cost, values=(200, 3, 1.25)):
        for family in fixture.OWNERS:
            owner = self.case.owner(family)
            owner.unit["count"], owner.unit["count_formula"] = None, None
            for key, value in self.unit(cost).items():
                owner.unit[key] = value
            owner.unit["fixture_field"] = "retained"
            for prefix, value in zip(("ips-cost-base-", "ips-cost-linear-increment-", "ips-cost-growth-"), values):
                self.lua.globals().settings.startup[prefix + family].value = value

    def test_recognized_family_admission_matches_original_bounded_classifier(self):
        classifier = self.lua.eval('require("compatibility.native_owner_cost")')
        for cost in [1000, *FORMULAS]:
            with self.subTest(cost=cost):
                unit = lua_table(self.lua, self.unit(cost))
                original = self.lua.globals().original_style(unit)
                self.assertIsNotNone(original)
                self.assertEqual(classifier.classify(unit), original)

    def test_unrecognized_and_budgeted_formulas_match_original_safe_nonbinding(self):
        classifier = self.lua.eval('require("compatibility.native_owner_cost")')
        for text in [*UNKNOWN, "(" * 40 + "1000" + ")" * 40, "1+" * 80 + "1000", " " * 513 + "1000"]:
            with self.subTest(text=text[:70]):
                unit = lua_table(self.lua, self.unit(text))
                self.assertIsNone(self.lua.globals().original_style(unit))
                self.assertIsNone(classifier.classify(unit))

    def test_invalid_count_and_conflicting_fields_are_not_admitted(self):
        classifier = self.lua.eval('require("compatibility.native_owner_cost")')
        for unit in ({}, {"count": 0}, {"count": -1}, {"count": 1.5}, {"count": float("inf")},
                     {"count": 1000, "count_formula": "1000"}, {"count_formula": False}):
            self.assertIsNone(classifier.classify(lua_table(self.lua, unit)))

    def test_pipeline_configured_cost_accepts_each_recognized_model(self):
        for cost in (1000, "1000", "1000+250*(L-1)", "1.5^L*1000", "(1000+250*(L-1))*1.25^(L-1)"):
            with self.subTest(cost=cost):
                self.setUp()
                self.configure(cost)
                before = self.case.owner_rows()
                expected = self.lua.globals().original_configured(lua_table(self.lua, self.unit(cost)), 200, 3, 1.25)
                self.case.pipeline()
                for family, owner in self.case.owner_rows().items():
                    self.assertEqual(owner["unit"].get("count"), expected.count)
                    self.assertEqual(owner["unit"].get("count_formula"), expected.count_formula)
                    wanted = deepcopy(before[family]["unit"])
                    wanted.pop("count", None)
                    wanted["count_formula"] = "(200+3*(L-1))*1.25^(L-1)"
                    self.assertEqual(owner["unit"], wanted)

    def test_enabled_owner_accepts_omission_and_true_without_rewriting_the_flag(self):
        for price in (None, 1895):
            for enabled in (None, True):
                with self.subTest(price=price, enabled=enabled):
                    self.case.boot()
                    lua = self.case.lua
                    for family in fixture.OWNERS:
                        self.case.owner(family).enabled = enabled
                        if price is not None:
                            lua.globals().settings.startup["ips-cost-base-" + family].value = price
                    before = self.case.owner_rows()
                    self.case.pipeline()
                    for family, owner in self.case.owner_rows().items():
                        expected = before[family]
                        if price is not None:
                            expected["unit"]["count_formula"] = "1895*2^(L-1)"
                        expected["effects"].append({
                            "type": "change-recipe-productivity", "recipe": fixture.RECIPES[family], "change": .1,
                        })
                        self.assertEqual(owner, expected, family)

    def test_invalid_or_disabled_owner_is_refused_before_any_write(self):
        for price in (None, 1895):
            for value, reason in ((False, "owner is disabled"), ("true", "invalid enabled field")):
                with self.subTest(price=price, value=value):
                    self.case.boot()
                    lua = self.case.lua
                    if price is not None:
                        for family in fixture.OWNERS:
                            lua.globals().settings.startup["ips-cost-base-" + family].value = price
                    self.case.owner("research_steel").enabled = value
                    before = fixture.plain(lua.globals().data.raw)
                    with self.assertRaisesRegex(LuaError, reason):
                        self.case.pipeline()
                    self.assertEqual(lua.globals().data.writes, 0)
                    self.assertEqual(fixture.plain(lua.globals().data.raw), before)

    def test_fixed_output_preserves_numeric_versus_formula_representation(self):
        for cost in (1000, "1000", "1000+250*(L-1)"):
            with self.subTest(cost=cost):
                self.setUp()
                self.configure(cost, (200, 0, 1))
                expected = self.lua.globals().original_configured(lua_table(self.lua, self.unit(cost)), 200, 0, 1)
                self.case.pipeline()
                for owner in self.case.owner_rows().values():
                    self.assertEqual(owner["unit"].get("count"), expected.count)
                    self.assertEqual(owner["unit"].get("count_formula"), expected.count_formula)

    def check_owner_prices(self, edited=None):
        targets = json.loads((ROOT / "targets/editions.json").read_bytes())["targets"]
        for target in ("f200", "f210"):
            with self.subTest(target=target, edited=edited):
                self.case = fixture.NativeFamilyProductWorld(
                    LuaRuntime, source_root=ROOT / "source", producer=self.product_producer,
                    target=dict(targets[target], id=target))
                self.lua = self.case.lua
                self.assertEqual(self.lua.eval('require("platform.target").id'), target)
                self.assertEqual(self.lua.globals().mods.base, targets[target]["minimum_base"])
                # Pin all three old values independently of candidate declarations.
                self.configure("1.5^L*1000", (8000, 0, 2))
                if edited:
                    self.lua.globals().settings.startup["ips-cost-growth-" + edited].value = 1.5
                self.case.pipeline()
                for family, owner in self.case.owner_rows().items():
                    expected = "8000*1.5^(L-1)" if family == edited else "1.5^L*1000"
                    self.assertEqual(owner["unit"]["count_formula"], expected, family)

    def test_5063_explicit_native_defaults_preserve_all_owner_prices(self):
        self.check_owner_prices()

    def test_growth_only_edit_at_the_owners_ratio_reprices_only_the_edited_family(self):
        for family in fixture.OWNERS:
            self.check_owner_prices(family)

    def test_each_visible_knob_activates_the_whole_effective_tuple(self):
        for values in ((200, 0, 2), (8000, 3, 2), (8000, 0, 1.25)):
            with self.subTest(values=values):
                self.setUp()
                self.configure("1000+250*(L-1)", values)
                expected = self.lua.globals().original_configured(lua_table(self.lua, {"count_formula": "1000+250*(L-1)"}), *values)
                self.case.pipeline()
                for owner in self.case.owner_rows().values():
                    self.assertEqual(owner["unit"].get("count_formula"), expected.count_formula)

    def test_inherited_or_independent_time_effect_never_loads_cost_classifier(self):
        for values in ((None, None), (17, None), (None, 31), (17, 31)):
            with self.subTest(values=values):
                self.setUp()
                for family in fixture.OWNERS:
                    owner = self.case.owner(family)
                    owner.unit.count_formula = "1000+100*L^2"
                    if values[0] is not None:
                        self.lua.globals().settings.startup["ips-effect-per-level-" + family].value = values[0]
                    if values[1] is not None:
                        self.lua.globals().settings.startup["ips-research-time-" + family].value = values[1]
                self.lua.execute('package.preload["compatibility.native_owner_cost"]=function() error("inactive cost classifier imported") end')
                self.case.pipeline()
                for owner in self.case.owner_rows().values():
                    self.assertEqual(owner["unit"]["count_formula"], "1000+100*L^2")

    def test_late_unknown_cost_withholds_only_that_owner(self):
        self.configure(1000)
        self.case.owner("research_steel").unit.count = None
        self.case.owner("research_steel").unit.count_formula = "1000+100*L^2"
        before = self.case.owner_rows()
        self.case.pipeline()
        after = self.case.owner_rows()
        self.assertEqual(before["research_steel"], after["research_steel"])
        for family in fixture.OWNERS:
            if family != "research_steel":
                self.assertEqual("(200+3*(L-1))*1.25^(L-1)", after[family]["unit"]["count_formula"])
        self.assertEqual(1, self.lua.globals().data.writes)
        private = self.lua.globals().data.raw["mod-data"]["more-infinite-research-native-adoptions"].data
        self.assertTrue(private.withheld["steel-plate-productivity"].generated)


class CostMapTests(unittest.TestCase):
    def test_capture_compares_direct_and_native_terms_and_keeps_numeric_identity(self):
        rows = {"d": {"kind": "direct", "technology": "d", "formula": "8000*2^(L-1)",
                      "defaults": {"research_time": 60}},
                "n": {"kind": "native owner", "technology": "n", "expected_formula": "1.5^L*1000",
                      "expected_time": 60, "defaults": {"research_time": 90}},
                "f": {"kind": "continuation", "technology": "f", "count": 675, "time": 60},
                "unused": {"kind": "settings only"}}
        stock = {"d": {"unit": {"count_formula": "8000*2^(L-1)", "time": 60}},
                 "n": {"unit": {"count_formula": "1.5^L*1000", "time": 60}},
                 "f": {"unit": {"count": 675, "time": 60}}}
        self.assertEqual(3, compare_cost_map(rows, stock)["matched"])
        for name, replacement in (("d", {"count_formula": "8000*2^(L-1)", "time": 30}),
                                  ("d", {"count_formula": "1000", "time": 60}),
                                  ("n", {"count_formula": "1.5^L*1000", "time": 90}),
                                  ("f", {"count_formula": "675", "time": 60})):
            with self.assertRaisesRegex(ValueError, f"^{name} "):
                compare_cost_map(rows, {**stock, name: {"unit": replacement}})
        with self.assertRaisesRegex(ValueError, "^d "):
            compare_cost_map(rows, {})

    def test_declared_defaults_are_distinct_from_active_native_terms(self):
        base = cost_map(LuaRuntime, "f210")
        space = cost_map(LuaRuntime, "f210", space_age=True)
        self.assertEqual(base["research_steel"]["formula"], "8000*2^(L-1)")
        self.assertEqual(space["research_steel"]["expected_formula"], "1.5^L*1000")
        self.assertEqual(space["research_steel"]["defaults"]["base_cost"], 8000)
        self.assertNotIn("formula", space["research_steel"])
        self.assertEqual(base["research_cargo_landing_pad_count"]["kind"], "settings only")
        self.assertNotIn("formula", base["research_cargo_landing_pad_count"])
        self.assertEqual(space["research_cargo_landing_pad_count"]["formula"], "1000000*10^(L-1)")
        self.assertNotIn("research_cargo_landing_pad_count", cost_map(LuaRuntime, "f200", space_age=True))
        for rows in (base, space):
            self.assertEqual(rows["inserter-capacity-bonus"]["predecessor_counts"], [400, 600])
            self.assertEqual(rows["inserter-capacity-bonus"]["formula"], "914488.340211249*3.33333^(L-8)")
            self.assertEqual(rows["worker-robots-storage"]["first_level"], 4)
            self.assertEqual(rows["worker-robots-storage"]["formula"], "675*1.5^(L-4)")

    def test_older_numeric_setting_only_and_formula_boundaries(self):
        fixed = cost_map(LuaRuntime, "f013")["inserter-capacity-bonus"]
        self.assertEqual(fixed["count"], 914489)
        self.assertNotIn("defaults", fixed)
        self.assertNotIn("formula", fixed)
        self.assertEqual(cost_map(LuaRuntime, "f015")["weapon-shooting-speed"]["kind"], "settings only")
        self.assertEqual(cost_map(LuaRuntime, "f110")["worker-robots-storage"]["formula"], "1*(675*1.5^(L-4))")
        with self.assertRaisesRegex(ValueError, "modern target"):
            cost_map(LuaRuntime, "f110", space_age=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--lua-runtime-dir", type=Path, required=True)
    args, remaining = parser.parse_known_args()
    sys.path.insert(0, str(args.lua_runtime_dir.resolve(strict=True)))
    from lupa.lua52 import LuaRuntime, LuaError
    unittest.main(argv=[sys.argv[0], *remaining])
