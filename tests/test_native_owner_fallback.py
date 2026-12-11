"""Published native-cost nonbinding and ordinary Space Age fallback expectations; host only."""
import argparse
import json
from pathlib import Path
import sys
import unittest

from historical_sources import read_published_source
import native_family_product_world as fixture

ROOT = Path(__file__).resolve().parents[1]

BASE_SCIENCE = {"automation-science-pack", "logistic-science-pack", "chemical-science-pack", "production-science-pack"}
# Published4.7.3 science_selector's default branch and STREAM_EXTRA_PACKS,
# independent of the candidate catalogue. Its science/progression policies
# still need their affected native observations.
EXTRA_SCIENCE = {
    "research_low_density_structure": {"metallurgic-science-pack"},
    "research_plastic": {"agricultural-science-pack"},
    "research_processing_unit": {"electromagnetic-science-pack"},
    "research_rocket_fuel": {"agricultural-science-pack"},
    "research_steel": set(),
}


class NativeOwnerFallbackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.product_producer = fixture.read_product_producer(ROOT)
        cls.science_original = read_published_source(Path(__file__).resolve().parents[1],
            "source/prototypes/mir/capabilities/science_integration/science_selector.lua",
            "8425E1E6FA44EFB99084BFB951558647F6D4736FFB44E877C5A6C58ED6B264E4")

    def test_covered_only_preserves_native_and_a_private_empty_paid_identity(self):
        # Original raw-absence assertion remains preserved in historical
        # source. MIG-01 also requires the prior paid identity to survive.
        for family in fixture.OWNERS:
            with self.subTest(family=family):
                case = fixture.boot_native_owner_fallback(
                    LuaRuntime, source_root=ROOT / "source", producer=self.product_producer,
                    family=family, combined=True)
                before = case.owner_rows()
                case.pipeline()
                self.assertEqual(before, case.owner_rows())
                retained = case.lua.globals().data.raw.technology["recipe-prod-" + family + "-1"]
                self.assertIs(True, retained.hidden)
                self.assertEqual({}, fixture.plain(retained.effects))

    def test_uncovered_producer_uses_existing_mir_identity_and_original_science(self):
        for family in fixture.OWNERS:
            with self.subTest(family=family):
                case = fixture.boot_native_owner_fallback(
                    LuaRuntime, source_root=ROOT / "source", producer=self.product_producer,
                    family=family, uncovered=True, combined=True)
                before = case.owner_rows()
                case.pipeline()
                self.assertEqual(before, case.owner_rows())
                row = fixture.plain(case.lua.globals().data.raw.technology["recipe-prod-" + family + "-1"])
                self.assertEqual([{"type": "change-recipe-productivity", "recipe": fixture.RECIPES[family], "change": .17}], row["effects"])
                self.assertEqual("(200+3*(L-1))*1.25^(L-1)", row["unit"]["count_formula"])
                self.assertNotIn("count", row["unit"])
                self.assertEqual(31, row["unit"]["time"])
                packs = {ingredient[0] if isinstance(ingredient, list) else ingredient["name"] for ingredient in row["unit"]["ingredients"]}
                self.assertEqual(BASE_SCIENCE | EXTRA_SCIENCE[family], packs)

    def test_named_steel_paid_transition_endpoint_terms(self):
        # Independent literal terms for the same-archive native transition.
        # This tests construction only, not Factorio's paid-unit conversion.
        family = "research_steel"
        for base, formula in ((4, "(4+4*(L-1))*1.25^(L-1)"), (8, "(8+4*(L-1))*1.25^(L-1)")):
            with self.subTest(base=base):
                case = fixture.boot_native_owner_fallback(
                    LuaRuntime, source_root=ROOT / "source", producer=self.product_producer,
                    family=family, uncovered=True)
                for prefix, value in (("ips-cost-base-", base), ("ips-cost-linear-increment-", 4),
                                      ("ips-research-time-", 1), ("ips-effect-per-level-", 17)):
                    case.lua.globals().settings.startup[prefix + family].value = value
                before = case.owner_rows()
                case.pipeline()
                self.assertEqual(before, case.owner_rows())
                row = fixture.plain(case.lua.globals().data.raw.technology["recipe-prod-research_steel-1"])
                self.assertEqual(formula, row["unit"]["count_formula"])
                self.assertNotIn("count", row["unit"])
                self.assertEqual(1, row["unit"]["time"])
                self.assertEqual("infinite", row["max_level"])
                self.assertEqual([{"type": "change-recipe-productivity", "recipe": "mir-fixture-adopt-steel-plate",
                                   "change": .17}], row["effects"])
        actor = Path(__file__).resolve().parent / "fixtures/native-owner-fallback/transition-control.lua"
        case.lua.execute("assert(load(...))", actor.read_text(encoding="utf-8"))

    def test_recovered_eligible_steel_fixture_asserts_current_pipeline_and_rejects_ineligible_recipe(self):
        helper = Path(__file__).resolve().parent / "fixtures/native-owner-fallback/helper"
        for eligible in (True, False):
            with self.subTest(eligible=eligible):
                case = fixture.NativeFamilyProductWorld(
                    LuaRuntime, source_root=ROOT / "source", producer=self.product_producer)
                # Deterministic host serialization checks the complete foreign
                # prototype; the native fixture uses the engine's serpent.
                case.lua.globals().fixture_serialize = lambda row: json.dumps(fixture.plain(row), sort_keys=True)
                case.lua.globals().fixture_helper = helper.as_posix()
                case.lua.execute('''
                  serpent={block=function(row) return fixture_serialize(row) end}
                  -- Settings prototypes/defaults stay in their own stage;
                  -- game data receives only their effective startup values.
                  local game_data=data
                  data={raw={}}
                  local declarations=require("research.settings").prototypes()
                  for _,row in ipairs(declarations) do
                    data.raw[row.type]=data.raw[row.type] or {}
                    data.raw[row.type][row.name]=row
                  end
                  dofile(fixture_helper.."/settings-updates.lua")
                  for _,row in ipairs(declarations) do settings.startup[row.name].value=row.default_value end
                  data=game_data
                  for _,name in ipairs({"mir-fixture-adopt-low-density-structure","mir-fixture-adopt-plastic-bar",
                      "mir-fixture-adopt-processing-unit","mir-fixture-adopt-rocket-fuel","mir-fixture-adopt-steel-plate"}) do
                    data.raw.recipe[name]=nil
                  end
                  mods={base="2.1.23",quality="2.1.23",recycler="2.1.23",["elevated-rails"]="2.1.23",
                    ["space-age"]="2.1.23",["more-infinite-research"]="5.0.21011",
                    ["mir-fixture-native-owner-fallback"]="0.2.0"}
                  dofile(fixture_helper.."/data-updates.lua")
                ''')
                if not eligible:
                    # Preserve the original producer refusal as an opponent;
                    # do not weaken its independently required permission.
                    case.lua.execute('data.raw.recipe["mir-fixture-adopt-steel-plate"].allow_productivity=false')
                before = case.owner_rows()
                case.pipeline()
                self.assertEqual(before, case.owner_rows())
                if eligible:
                    case.lua.execute('dofile(fixture_helper.."/data-final-fixes.lua")')
                else:
                    with self.assertRaisesRegex(Exception, "public residual progression"):
                        case.lua.execute('dofile(fixture_helper.."/data-final-fixes.lua")')

    def test_zero_native_time_uses_the_published_mir_default_for_its_own_paid_or_public_row(self):
        # Published MIR stream time is 60. A zero native-owner inherit sentinel
        # cannot be published as a literal zero on MIR's separate identity.
        for family in fixture.OWNERS:
            for uncovered in (False, True):
                with self.subTest(family=family, uncovered=uncovered):
                    case = fixture.boot_native_owner_fallback(
                        LuaRuntime, source_root=ROOT / "source", producer=self.product_producer,
                        family=family, uncovered=uncovered, combined=True)
                    case.owner(family).unit.time = 45.5
                    case.lua.globals().settings.startup["ips-research-time-" + family].value = 0
                    before = case.owner_rows()
                    case.pipeline()
                    own = case.lua.globals().data.raw.technology["recipe-prod-" + family + "-1"]
                    self.assertEqual(60, own.unit.time)
                    self.assertEqual(not uncovered, own.hidden is True)
                    self.assertEqual(before, case.owner_rows(), "inheritance changed the foreign owner's unit")
                    self.assertEqual(0, case.lua.globals().settings.startup["ips-research-time-" + family].value)

    def test_control_catalogue_distinguishes_withheld_native_and_actual_mir_route(self):
        family = "research_processing_unit"
        for uncovered in (False, True):
            with self.subTest(uncovered=uncovered):
                case = fixture.boot_native_owner_fallback(
                    LuaRuntime, source_root=ROOT / "source", producer=self.product_producer,
                    family=family, uncovered=uncovered, combined=True)
                case.pipeline()
                case.lua.execute('''
                  script={active_mods=mods}
                  prototypes={technology={},mod_data={}}
                  local private=data.raw["mod-data"]["more-infinite-research-native-adoptions"]
                  prototypes.mod_data[private.name]={data=private.data}
                  -- Project the complete selected route from the same data
                  -- stage: finite providers remain foreign, while the
                  -- emitted successor carries MIR creation custody.
                  local creators={}
                  local function project(name,creator)
                    local row=assert(data.raw.technology[name],"missing selected native prototype "..name)
                    local prerequisites={}
                    for _,prerequisite in ipairs(row.prerequisites or {}) do
                      prerequisites[prerequisite]={name=prerequisite}
                    end
                    local level=row.level or tonumber(name:match("%-(%d+)$"))
                    prototypes.technology[name]={level=level,
                      max_level=row.max_level=="infinite"and 4294967295 or row.max_level or level,
                      prerequisites=prerequisites}
                    creators[name]=creator
                  end
                  local continuations=assert(private.data.continuations,"missing selected native continuation facts")
                  for _,route in pairs(continuations) do
                    for _,stage in ipairs(route.finite) do project(stage.name,"base") end
                    project(route.technology,route.owned and "more-infinite-research" or "base")
                  end
                  -- The real data stage also emitted these MIR-owned worker
                  -- split rows, which are outside a single continuation route.
                  for _,name in ipairs({"worker-robots-storage-4","mir-worker-storage-default-4","mir-worker-storage-head-4"}) do
                    project(name,"more-infinite-research")
                  end
                  prototypes.get_history=function(kind,name)
                    assert(kind=="technology"and creators[name],"unproved creation history")
                    return{created=creators[name]}
                  end
                  -- Factorio parses control in a fresh Lua state. The host
                  -- harness has already imported this module in settings.
                  package.loaded["research.catalogue"]=nil
                  package.loaded["runtime.catalogue"]=nil
                  control_rows=require("runtime.catalogue").declared()
                ''')
                ids = {row["id"] for row in fixture.plain(case.lua.globals().control_rows)}
                self.assertNotIn("processing-unit-productivity", ids)
                self.assertEqual(uncovered, "recipe-prod-research_processing_unit-1" in ids)

    def test_internal_duplicate_still_rejects_before_all_native_writes(self):
        family = "research_processing_unit"
        case = fixture.boot_native_owner_fallback(
            LuaRuntime, source_root=ROOT / "source", producer=self.product_producer,
            family=family, uncovered=True, combined=True)
        case.lua.execute('''
          data.raw.technology["recipe-prod-research_processing_unit-1"]={
            type="technology",name="recipe-prod-research_processing_unit-1",foreign_sentinel=42}
        ''')
        before = case.owner_rows()
        with self.assertRaisesRegex(LuaError, "duplicate technology recipe-prod-research_processing_unit-1"):
            case.pipeline()
        self.assertEqual(before, case.owner_rows())
        self.assertEqual(0, case.lua.globals().data.writes)
        self.assertEqual(42, case.lua.globals().data.raw.technology["recipe-prod-research_processing_unit-1"].foreign_sentinel)

    def test_mixed_count_and_formula_remains_a_real_refusal(self):
        family = "research_processing_unit"
        case = fixture.boot_native_owner_fallback(
            LuaRuntime, source_root=ROOT / "source", producer=self.product_producer,
            family=family)
        case.owner(family).unit.count = 1000
        before = case.owner_rows()
        with self.assertRaisesRegex(LuaError, "native-owner preflight"):
            case.pipeline()
        self.assertEqual(before, case.owner_rows())
        self.assertEqual(0, case.lua.globals().data.writes)

    def test_withheld_transport_is_detached_and_old_empty_data_remains_readable(self):
        case = fixture.boot_native_owner_fallback(
            LuaRuntime, source_root=ROOT / "source", producer=self.product_producer,
            family="research_processing_unit")
        case.lua.execute('''
          local transport=require("research.native_adoption")
          local definitions=require("compatibility.modern_catalogue").native_owners(mods)
          local private=data.raw["mod-data"][transport.prototype_name]
          local decisions={["processing-unit-productivity"]={family="research_processing_unit",generated=false}}
          local patch=transport.plan(data.raw,{},decisions)
          assert(next(private.data.withheld)==nil)
          transport.apply(patch)
          local adopted,withheld=transport.read(private.data,definitions)
          assert(next(adopted)==nil and withheld["processing-unit-productivity"].generated==false)
          withheld["processing-unit-productivity"].generated=true
          assert(private.data.withheld["processing-unit-productivity"].generated==false)
          local old,empty=transport.read({schema=1,owners={}},definitions)
          assert(next(old)==nil and next(empty)==nil)
        ''')

    def test_withheld_transport_refuses_unknown_mismatched_and_untyped_owners(self):
        case = fixture.boot_native_owner_fallback(
            LuaRuntime, source_root=ROOT / "source", producer=self.product_producer,
            family="research_processing_unit")
        case.lua.execute('''
          local transport=require("research.native_adoption")
          local definitions=require("compatibility.modern_catalogue").native_owners(mods)
          for _,bad in ipairs({
            {["foreign-productivity"]={family="research_processing_unit",generated=false}},
            {["processing-unit-productivity"]={family="research_steel",generated=false}},
            {["processing-unit-productivity"]={family="research_processing_unit",generated=1}},
            {["processing-unit-productivity"]={family="research_processing_unit",generated=false,owner_override=true}}
          }) do
            assert(not pcall(transport.plan,data.raw,{},bad))
            assert(not pcall(transport.read,{schema=1,owners={},withheld=bad},definitions))
          end
          assert(next(data.raw["mod-data"][transport.prototype_name].data.withheld)==nil)
        ''')

    def test_one_native_owner_cannot_be_both_adopted_and_withheld(self):
        case = fixture.boot_native_owner_fallback(
            LuaRuntime, source_root=ROOT / "source", producer=self.product_producer,
            family="research_processing_unit")
        case.lua.execute('''
          local transport=require("research.native_adoption")
          local definitions=require("compatibility.modern_catalogue").native_owners(mods)
          local withheld={["processing-unit-productivity"]={family="research_processing_unit",generated=false}}
          local row={extended=true,definition={id="processing-unit-productivity"},
            admitted_recipes={"new-processing"},effect_change=.1,configured_effect=false}
          assert(not pcall(transport.plan,data.raw,{row},withheld))
          local owners={["processing-unit-productivity"]={recipes={"new-processing"},
            effect_change=.1,configured_change=false}}
          assert(not pcall(transport.read,{schema=1,owners=owners,withheld=withheld},definitions))
          assert(next(data.raw["mod-data"][transport.prototype_name].data.owners)==nil)
        ''')


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--lua-runtime-dir", type=Path, required=True)
    args, remaining = parser.parse_known_args()
    sys.path.insert(0, str(args.lua_runtime_dir.resolve(strict=True)))
    from lupa.lua52 import LuaRuntime, LuaError
    unittest.main(argv=[sys.argv[0], *remaining])
