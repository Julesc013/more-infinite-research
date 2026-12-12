"""Original five-owner recipe adoption controls; host only, no native claim."""
import argparse
from copy import deepcopy
from pathlib import Path
import sys
import unittest

from historical_sources import read_published_source
from generator_world import lua_table
from native_family_product_world import (NativeFamilyProductWorld, OWNERS, RECIPES, plain, read_product_producer)

ROOT = Path(__file__).resolve().parents[1]


class NativeFamilyProductTargetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.producer = read_product_producer(ROOT)
        oracle = read_published_source(ROOT,
            "fixtures/assert-vanilla-family-adoption/data-final-fixes.lua",
            "91EA8E7216095F4CF1905F859878392AEE0F2532F8FAA2779B572EC82FD72415").decode()
        # Preserve the original raw-absence oracle verbatim. Current MIG-01
        # controls distinguish public earning from private paid identities:
        # raw absence cannot preserve earned/partial/queued work on upgrade.
        assert oracle.count("local adoption_data =") == 1
        cls.player_oracle = oracle.split("local adoption_data =", 1)[0]

    def setUp(self):
        self.world = NativeFamilyProductWorld(LuaRuntime, source_root=ROOT / "source", producer=self.producer)

    def test_private_plastic_holder_keeps_historical_science_without_changing_public_fallback(self):
        self.world.pipeline()
        holder = self.world.lua.globals().data.raw.technology["recipe-prod-research_plastic-1"]
        expected = ["automation-science-pack", "logistic-science-pack",
                    "chemical-science-pack", "production-science-pack"]
        # The published Base/SIF plastic identity requires these four packs.
        # A private holder preserves invested work; it must not acquire the
        # agricultural prerequisite belonging to new public Space Age work.
        self.assertIs(True, holder.hidden)
        self.assertEqual(expected, plain(holder.prerequisites))
        self.assertEqual([[name, 1] for name in expected], plain(holder.unit.ingredients))
        self.world.lua.execute('''
          local catalogue=require("compatibility.modern_catalogue")
          local fallbacks=catalogue.native_owner_fallbacks(mods,
            {["plastic-bar-productivity"]={generated=false}})
          assert(#fallbacks==1 and fallbacks[1].definition.family=="research_plastic")
          assert(fallbacks[1].definition.science==
            "science_automation_logistic_chemical_production_agricultural",
            "private paid custody changed public fallback science")
        ''')

    def test_galore_one_public_owner_has_two_exact_private_paid_holders(self):
        producer = read_published_source(ROOT, "fixtures/space-age-galore-overlap/data.lua",
            "9BD30B996DDF4169674C00D7565220E1B251E584BBC3ECAFD1CDFFA8058BE00E").decode()
        oracle = read_published_source(ROOT, "fixtures/space-age-galore-overlap/data-final-fixes.lua",
            "B458F44E50023570113BF4C0E2764DA1015F0104E5C4C5E012F001BA210919DF").decode()
        self.world.lua.execute(producer)
        before = plain(self.world.lua.globals().data.raw.recipe["vgal-coal-crushing"])
        self.world.lua.globals().settings.startup["ips-effect-per-level-research_sulfur"].value = 17
        self.world.lua.execute("data.writes,data.emitted=0,nil")
        self.world.pipeline()
        self.assertEqual(before, plain(self.world.lua.globals().data.raw.recipe["vgal-coal-crushing"]))
        self.world.lua.globals().galore_oracle = oracle
        self.world.lua.execute('''
          local ids={}
          for _,direction in ipairs({"positive","negative"}) do
            local name="mir-native-credit-research_sulfur-vgal-coal-crushing-"..direction
            ids[name]=true
            local row=data.raw.technology[name]
            assert(row and row.hidden==true and row.enabled==false and #row.effects==1)
            assert(row.effects[1].recipe=="vgal-coal-crushing")
            assert(row.effects[1].change==(direction=="positive" and .17 or -.17))
          end
          -- MIG-01 requires earned private credit. Apply the unchanged original
          -- planned-owner oracle to the forward-earning projection, excluding
          -- only these two independently asserted dormant signed holders.
          local original=data.raw.technology;local forward={}
          for name,row in pairs(original) do if not ids[name] then forward[name]=row end end
          data.raw.technology=forward;assert(load(galore_oracle))();data.raw.technology=original
          assert(data.raw["mod-data"]["more-infinite-research-native-adoptions"].data.galore_sulfur_retired==true)
          assert(data.writes==1,"correction added a publication")
        ''')

    def test_full_pipeline_preserves_public_owner_denials_and_private_paid_identities(self):
        before = {n: plain(self.world.lua.globals().data.raw.recipe[n]) for n in RECIPES.values()}
        self.world.pipeline()
        all_rows = {name: plain(row) for name, row in self.world.lua.globals().data.raw.technology.items()}
        def owners(recipe, *, public):
            return sorted(name for name, row in all_rows.items()
                if row.get("max_level") == "infinite" and not (public and row.get("hidden") is True)
                and any(e.get("type") == "change-recipe-productivity" and e.get("recipe") == recipe
                        for e in row.get("effects", [])))
        for family, (owner, _) in OWNERS.items():
            self.assertEqual([owner], owners(RECIPES[family], public=True))
            retained = all_rows["recipe-prod-" + family + "-1"]
            self.assertIs(True, retained["hidden"])
            self.assertEqual({}, retained["effects"])
            for direction, scalar in (("positive", .1), ("negative", -.1)):
                carrier = all_rows[f"mir-native-credit-{family}-{RECIPES[family]}-{direction}"]
                self.assertIs(True, carrier["hidden"])
                self.assertIs(False, carrier["enabled"])
                self.assertIs(False, carrier["visible_when_disabled"])
                self.assertEqual([{"type":"change-recipe-productivity", "recipe":RECIPES[family],
                                  "change":scalar}], carrier["effects"])
        for recipe in ("mir-fixture-no-productivity-rocket-fuel", "mir-fixture-scrap-copper-plate-recovery",
                       "mir-fixture-scrap-iron-plate-recovery", "mir-fixture-scrap-steel-plate-recovery"):
            self.assertEqual([], owners(recipe, public=False))
        self.assertEqual(1, self.world.lua.globals().data.writes)
        for family in OWNERS:
            self.assertEqual([.1], self.world.changes(family))
        self.assertEqual(before, {n: plain(self.world.lua.globals().data.raw.recipe[n]) for n in RECIPES.values()})

    def test_nondefault_native_effects_extend_at_the_selected_value(self):
        for family in OWNERS:
            self.world.lua.globals().settings.startup["ips-effect-per-level-" + family].value = 20
        self.world.pipeline()
        for family, (_, recipes) in OWNERS.items():
            self.assertEqual([.2], self.world.changes(family))
            for recipe in recipes:
                self.assertEqual([.2], self.world.changes(family, recipe))

    def test_existing_foreign_effect_and_inherited_unit_are_preserved(self):
        owner = self.world.owner("research_steel")
        owner.unit.count_formula, owner.unit.time = "foreign-formula", 31
        owner.enabled = True
        self.world.lua.execute('''
          local owner=data.raw.technology["steel-plate-productivity"]
          owner.effects[#owner.effects+1]={type="character-crafting-speed",modifier=.33,foreign={keep=true}}
          owner.effects[#owner.effects+1]={type="unlock-recipe",recipe="mir-fixture-adopt-steel-plate"}
        ''')
        before = plain(owner)
        self.world.lua.globals().retained_effects = owner.effects
        self.world.pipeline()
        after = plain(owner)
        self.assertEqual(before["unit"], after["unit"])
        self.assertIs(True, after["enabled"])
        self.assertEqual(before["effects"], after["effects"][:-1])
        self.assertEqual([.1], self.world.changes("research_steel"))
        # Output arrays are detached from the retained input effect vector.
        self.assertEqual(before["effects"], plain(self.world.lua.globals().retained_effects))
        self.world.lua.execute('data.raw.technology["steel-plate-productivity"].effects[3].foreign.keep=false')
        self.assertEqual(before["effects"], plain(self.world.lua.globals().retained_effects))

    def test_existing_native_recipe_owner_is_tuned_once_in_the_declared_product_scope(self):
        self.world.lua.execute('''
          local effects=data.raw.technology["steel-plate-productivity"].effects
          effects[#effects+1]={type="change-recipe-productivity",recipe="mir-fixture-adopt-steel-plate",change=.33}
        ''')
        self.world.lua.globals().settings.startup["ips-effect-per-level-research_steel"].value = 20
        self.world.pipeline()
        self.assertEqual([.2], self.world.changes("research_steel"))

    def test_disabled_native_family_keeps_upstream_effects_without_new_adoption(self):
        before = plain(self.world.owner("research_steel"))
        self.world.lua.globals().settings.startup["ips-enable-research_steel"].value = False
        self.world.pipeline()
        self.assertEqual(before, plain(self.world.owner("research_steel")))
        self.assertEqual([], self.world.changes("research_steel"))
        self.assertEqual([.1], self.world.changes("research_plastic"))

    def test_missing_permission_and_bad_variants_do_not_gain_native_effects(self):
        for case in ("missing", "false", "zero-cap", "fluid", "hidden", "recycling", "productive-return", "bad-variant"):
            with self.subTest(case=case):
                self.world.boot()
                recipe = self.world.lua.globals().data.raw.recipe[RECIPES["research_steel"]]
                if case == "missing": recipe.allow_productivity = None
                if case == "false": recipe.allow_productivity = False
                if case == "zero-cap": recipe.maximum_productivity = 0
                if case == "fluid": recipe.results[1].type = "fluid"
                if case == "hidden": recipe.hidden = True
                if case == "recycling": recipe.categories = self.world.lua.table_from(["recycling"])
                if case == "productive-return": recipe.ingredients[1].name = "steel-plate"
                if case == "bad-variant":
                    payload = plain(recipe)
                    recipe.normal = lua_table(self.world.lua, deepcopy(payload))
                    payload["allow_productivity"] = False
                    recipe.expensive = lua_table(self.world.lua, payload)
                self.world.pipeline()
                self.assertEqual([], self.world.changes("research_steel"))

    def test_last_owner_preflight_and_generator_duplicate_fail_before_native_writes(self):
        for case in ("owner", "finite-owner", "disabled-owner", "duplicate"):
            with self.subTest(case=case):
                self.world.boot()
                if case == "owner": self.world.owner("research_steel").effects[1].change = .2
                elif case == "finite-owner": self.world.owner("research_steel").max_level = 3
                elif case == "disabled-owner": self.world.owner("research_steel").enabled = False
                else: self.world.lua.globals().data.raw.technology["recipe-prod-research_gears-1"] = self.world.lua.table()
                before = self.world.owner_rows()
                with self.assertRaises(LuaError) as raised:
                    self.world.pipeline()
                self.assertIn("duplicate technology" if case == "duplicate" else "native-owner preflight", str(raised.exception))
                self.assertEqual(0, self.world.lua.globals().data.writes)
                self.assertEqual(before, self.world.owner_rows())

    def test_known_native_overlap_uses_one_collector_and_existing_owner_precedence(self):
        self.world.lua.execute('''
          data.raw.recipe["multi-native"]={type="recipe",name="multi-native",category="crafting",enabled=false,allow_productivity=true,
            ingredients={{type="item",name="iron-plate",amount=5}},
            results={{type="item",name="low-density-structure",amount=1},
              {type="item",name="steel-plate",amount=1},{type="item",name="copper-plate",amount=1}}}
          local collector=require("compatibility.product_targets");local real=collector.collect
          collector_calls=0
          collector.collect=function(...) collector_calls=collector_calls+1;return real(...) end
          -- Continuation admission has one bounded pass over technology keys
          -- for its selected numbered namespaces. It must neither reread the
          -- collection nor dereference an unrelated foreign value.
          technology_key_passes,foreign_reads,foreign_writes=0,0,0
          data.raw.technology["unrelated-foreign-technology"]=setmetatable({}, {
            __index=function(_,key)
              foreign_reads=foreign_reads+1
              error("unexpected unrelated foreign read "..tostring(key))
            end,
            __newindex=function(_,key)
              foreign_writes=foreign_writes+1
              error("unexpected unrelated foreign write "..tostring(key))
            end,
          })
          setmetatable(data.raw.technology,{__pairs=function(rows)
            technology_key_passes=technology_key_passes+1
            assert(technology_key_passes==1,"technology keys collected more than once")
            return next,rows,nil
          end})
        ''')
        self.world.pipeline()
        self.assertEqual(1, self.world.lua.globals().collector_calls)
        self.assertEqual(1, self.world.lua.globals().technology_key_passes)
        self.assertEqual(0, self.world.lua.globals().foreign_reads)
        self.assertEqual(0, self.world.lua.globals().foreign_writes)
        self.assertEqual([.1], self.world.changes("research_low_density_structure", "multi-native"))
        self.assertEqual([], self.world.changes("research_steel", "multi-native"))
        copper = plain(self.world.lua.globals().data.raw.technology["recipe-prod-research_copper-1"].effects)
        self.assertFalse(any(r.get("recipe") == "multi-native" for r in copper))

    def test_existing_native_owner_precedes_another_family_even_when_disabled(self):
        for enabled in (True, False):
            with self.subTest(steel_enabled=enabled):
                self.world.boot()
                self.world.lua.execute('''
                  data.raw.recipe["existing-native"]={type="recipe",name="existing-native",category="crafting",enabled=false,allow_productivity=true,
                    ingredients={{type="item",name="iron-plate",amount=5}},
                    results={{type="item",name="low-density-structure",amount=1},
                      {type="item",name="steel-plate",amount=1}}}
                  local effects=data.raw.technology["steel-plate-productivity"].effects
                  effects[#effects+1]={type="change-recipe-productivity",recipe="existing-native",change=.1}
                ''')
                self.world.lua.globals().settings.startup["ips-enable-research_steel"].value = enabled
                self.world.pipeline()
                self.assertEqual([.1], self.world.changes("research_steel", "existing-native"))
                self.assertEqual([], self.world.changes("research_low_density_structure", "existing-native"))

    def test_new_native_claim_never_removes_an_existing_generated_effect(self):
        self.world.lua.execute('''
          local extend=require("research.product_target_extension").extend
          local owner=data.raw.technology["steel-plate-productivity"]
          native_row={family="research_steel",owner=owner,effects={},active=true}
          generated={name="recipe-prod-research_copper-1",effects={
            {type="change-recipe-productivity",recipe="mir-fixture-adopt-steel-plate",change=.31}}}
          extend_overlap=function()
            extend({generated},{streams={research_steel={effect_percent=10},research_copper={effect_percent=10}}},
              {raw=data.raw,mods=mods,native_owner_targets={native_row}})
          end
        ''')
        before = self.world.owner_rows()
        with self.assertRaisesRegex(LuaError, "native-owner target overlaps an existing MIR effect"):
            self.world.lua.globals().extend_overlap()
        self.assertEqual(before, self.world.owner_rows())
        self.assertEqual(.31, self.world.lua.globals().generated.effects[1].change)
        self.assertEqual(0, len(self.world.lua.globals().native_row.effects))
        self.assertEqual(0, self.world.lua.globals().data.writes)

    def test_default_adoption_inherits_the_uniform_upstream_effect(self):
        for family in OWNERS:
            for effect in self.world.owner(family).effects.values():
                effect.change = .23
        self.world.pipeline()
        for family in OWNERS:
            self.assertEqual([.23], self.world.changes(family))
            for recipe in OWNERS[family][1]:
                self.assertEqual([.23], self.world.changes(family, recipe))

    def test_inactive_space_age_does_not_import_native_target_bindings(self):
        self.world.lua.execute('''
          package.loaded["compatibility.product_bindings"]=nil
          package.preload["compatibility.product_bindings"]=function() error("inactive native bindings imported") end
          local poison=setmetatable({}, {__index=function() error("inactive native fields read") end})
          assert(#modern.native_owner_product_targets(poison,poison,poison,poison,{})==0)
        ''')

    def test_explicit_generated_family_keeps_its_authored_owner(self):
        self.world.lua.execute('''
          local selection=require("compatibility.modern_catalogue").select(mods,data.raw)
          selection.definitions[#selection.definitions+1]={family="research_steel"}
          local values=require("research.settings").resolve(settings.startup,helpers,log)
          local targets=modern.native_owner_product_targets(selection,data.raw,values,{},mods)
          assert(#targets==4)
          for _,row in ipairs(targets) do assert(row.family~="research_steel") end
        ''')


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lua-runtime-dir", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.lua_runtime_dir.resolve(strict=True)))
    from lupa.lua52 import LuaRuntime, LuaError
    result = unittest.TextTestRunner(verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(NativeFamilyProductTargetTests))
    sys.exit(0 if result.wasSuccessful() else 1)
