"""Independent F200 Space Age plus BobTech combined-profile admission control.

The historical 4.7.20003 capture is kept as a complete oracle in a compact
fixture.  The finite F200 selector adopts established current Base/Space Age
semantics only where this test lists the intentional differences; it does not
reconstruct a profile by scanning installed mods or reuse candidate output as
an expectation.
"""

import argparse
from copy import deepcopy
import gzip
import hashlib
import json
from pathlib import Path, PureWindowsPath
import sys
import unittest
from bob_electronics_oracle import OFFER_IDS, check_default_offers, check_default_settings
from catalogue_presentation import expected_drill_extraction_row, expected_setting_presentation
from worker_storage_recovery_fixture import expected_private_worker_row, expected_provider_credit_row

from native_credit_oracle import (
    NATIVE_FAMILY_RECIPES, current_native_credit_rows,
    native_family_preservation_rows,
)


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "source"
ORACLE = ROOT / "tests/fixtures/bob-angel-f200-combined-published-473-expectations.json.gz"
ORACLE_SHA256 = "B80EDB79ABE75F3A19A3D7BD2B9CAB43343807D405C9E474E93219D542EDE633"
ANALYSIS_SHA256 = "38581F4D614DAA251F9208205B49D5F7F8FD697084A40AD266A0EC7117EB44CA"
PROFILE = ROOT / "tests/profiles/bob-angel-full-space-age-f200-2077.json"
PROFILE_SHA256 = "61CBE6299DD2708079EA80FB3871AC980C6FF7281DD126C61B3126A7FF294857"
CONTEXT = ROOT / "tests/fixtures/bob-angel-f200-combined-upstream-context.json.gz"
CONTEXT_SHA256 = "C5B76C07B66A305099412E2BDBD63855234692C9D5DFF32B3351D0A100A75C7D"

COMBINED_DELTA = {
    "research_armor_components": {
        "science": "science_automation_logistic_chemical_production_military_metallurgic_space",
        "effects": [{"recipe": "bob-mech-armor-plate", "scale": 0.4}],
    },
    "research_plastic": {
        "science": "science_automation_logistic_chemical_production_agricultural",
        "effects": [{"recipe": "angels-solid-plastic", "scale": 1}],
    },
    "research_steel": {
        "science": "science_automation_logistic_chemical_production",
        "effects": [
            {"recipe": "angels-plate-steel", "scale": 1},
            {"recipe": "angels-plate-steel-2", "scale": 1},
        ],
    },
}

# These detached hidden rows are independently owned by the existing native
# credit and legacy-module-credit contracts.  They are not part of the public
# F200 combined-profile comparison below: keeping the exact fixed identities
# here makes a leaked public row or a newly discovered carrier fail closed.
NATIVE_CREDIT_DESCRIPTORS = (
    ("research_copper", "copper-plate"),
    ("research_iron", "iron-plate"),
    ("research_breeding", "fish-breeding"),
    ("research_oil_processing_productivity", "advanced-oil-processing"),
    ("research_oil_processing_productivity", "basic-oil-processing"),
    ("research_oil_processing_productivity", "coal-liquefaction"),
    ("research_bullets", "firearm-magazine"),
    ("research_grenades", "grenade"),
    ("research_lubricant_productivity", "lubricant"),
    ("research_breeding", "pentapod-egg"),
    ("research_concrete", "stone-brick"),
    ("research_sulfuric_acid_productivity", "sulfuric-acid"),
)
SEPARATE_CARRIER_IDS = {
    f"mir-native-credit-{family}-{recipe}-{direction}"
    for family, recipe in NATIVE_CREDIT_DESCRIPTORS
    for direction in ("positive", "negative")
} | {
    "mir-legacy-module-credit-speed-module",
    "mir-legacy-module-credit-productivity-module",
    "mir-legacy-module-credit-efficiency-module",
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def canonical_sha256(row: object) -> str:
    text = json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest().upper()


def plain(value):
    if hasattr(value, "keys"):
        keys = list(value.keys())
        if keys and all(isinstance(key, int) and key >= 1 for key in keys) and set(keys) == set(range(1, len(keys) + 1)):
            return [plain(value[index]) for index in range(1, len(keys) + 1)]
        return {key: plain(value[key]) for key in keys}
    if isinstance(value, (list, tuple)):
        return [plain(row) for row in value]
    return value


def lua_value(lua, value):
    if isinstance(value, dict):
        return lua.table_from({key: lua_value(lua, item) for key, item in value.items()})
    if isinstance(value, list):
        return lua.table_from([lua_value(lua, item) for item in value])
    return value


def pcall_pair(value):
    return value if isinstance(value, tuple) else (value, None)


class BobAngelF200CombinedProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if sha256(ORACLE) != ORACLE_SHA256:
            raise AssertionError("combined F200 published oracle changed")
        cls.oracle = json.loads(gzip.decompress(ORACLE.read_bytes()).decode("utf-8"))
        source = cls.oracle["source_analysis"]
        if source["sha256"] != ANALYSIS_SHA256 or source["status"] != "offline-proposal-only":
            raise AssertionError("combined F200 oracle lost its frozen analysis provenance")
        if sha256(PROFILE) != PROFILE_SHA256:
            raise AssertionError("combined F200 source profile changed")
        if sha256(CONTEXT) != CONTEXT_SHA256:
            raise AssertionError("combined F200 NoMIR upstream context changed")
        cls.context = json.loads(gzip.decompress(CONTEXT.read_bytes()).decode("utf-8"))
        if (cls.context.get("schema"), cls.context.get("kind")) != (
            1, "MIR5BobAngelF200CombinedUpstreamDataFinalContextV1"
        ):
            raise AssertionError("combined F200 upstream context schema changed")
        if cls.context["source"] != {
            "capture": "EAD7 control-without-mir",
            "path": str(PureWindowsPath("D:/Projects/Factorio/more-infinite-research/build/qualification/whole-product-heavy-space-age-f200-admission-r01-controller/native-captures/control-without-mir/write-data/script-output/data-raw-dump.json")),
            "bytes": 64158857,
            "sha256": "AD702CC98FA30A672C8A358305D0F562A5965E51F28CED8D0EFC8ABD26F5F487",
            "engine_sha256": "D3BCFCA4DBEE407D472013B745CE2445D34AF6F021AACC5753EE0DAC54B56B0B",
        }:
            raise AssertionError("combined F200 context lost its exact NoMIR source binding")
        if "more-infinite-research" in cls.context["profile"]["selection"]:
            raise AssertionError("combined F200 context must not consume candidate selection")
        cls.mods = {
            row["name"]: row["version"]
            for row in json.loads(PROFILE.read_text(encoding="utf-8"))["mods"]
            if row["enabled"]
        }
        cls.old_mods = {
            row["name"]: row["version"]
            for row in json.loads((ROOT / "tests/profiles/bob-angel-f200-2077.json").read_text(encoding="utf-8"))["mods"]
            if row["enabled"]
        }
        # Preserve the immutable combined public contract. Missing native
        # family IDs use the separately published Base rows and the retained
        # Space Age science additions, never the candidate's emitted rows.
        inventory = json.loads((ROOT / "spec/inventory/modern-f200-470.json").read_text(encoding="utf-8"))
        base = next(profile for profile in inventory["profiles"] if profile["id"] == "base-f200")
        base_rows = {row["name"]: row["row"] for row in base["published_output"]["data"]["additions"]
                     if row["type"] == "technology"}
        cls.expected_public = {name: captured["row"] for name, captured in cls.oracle["technology"]["added"].items()}
        drill_id = "recipe-prod-research_mining_drill-1"
        cls.expected_public[drill_id] = expected_drill_extraction_row(cls.expected_public[drill_id])
        public_names = set(cls.expected_public)
        cls.private_mains = {name: row for name, row in native_family_preservation_rows(base_rows).items()
                             if name not in public_names}
        if set(cls.private_mains) != {
            "recipe-prod-research_low_density_structure-1", "recipe-prod-research_processing_unit-1",
            "recipe-prod-research_rocket_fuel-1",
        }:
            raise AssertionError("combined public/native identity disposition changed")
        # This file's Lua transport represents an empty table as a mapping.
        for row in cls.private_mains.values():
            row["effects"] = {}

    def expected_private_rows(self, public, raw):
        families = {}
        for family, canonical in NATIVE_FAMILY_RECIPES.items():
            recipes = set(canonical)
            main = public.get("recipe-prod-" + family + "-1", {})
            recipes.update(effect["recipe"] for effect in main.get("effects", [])
                           if effect["type"] == "change-recipe-productivity")
            families[family] = sorted(recipes & set(raw["recipe"]))
        rows = {**public, **self.private_mains}
        credits = current_native_credit_rows(rows, raw["recipe"], family_recipes=families)
        if "cannon-shell" not in raw.get("ammo-category", {}):
            credits.pop("mir-legacy-cannon-credit-rocket-shooting-speed", None)
        return {**self.private_mains, **credits,
                "mir-worker-storage-preservation-4": expected_private_worker_row("automation-science-pack"),
                "mir-worker-storage-provider-credit-4": expected_provider_credit_row()}

    def assert_private_rows(self, emitted, public, raw):
        expected = self.expected_private_rows(public, raw)
        # Keep the former descriptor boundary as an explicit subset. New
        # identities must additionally match complete independent definitions.
        self.assertTrue(SEPARATE_CARRIER_IDS <= set(expected))
        self.assertEqual(set(emitted), set(public) | set(expected) | OFFER_IDS)
        self.assertEqual({name: emitted[name] for name in expected}, expected)
        check_default_offers(self, emitted)

    def data_final_stage(self, raw=None, mods=None, expect_failure=False, *, minimum_base="2.0.77", startup=None):
        raw = deepcopy(self.context["raw"] if raw is None else raw)
        mods = deepcopy(self.context["profile"]["selection"] if mods is None else mods)
        lua = LuaRuntime(unpack_returned_tuples=True)
        lua.globals().source_root = SOURCE.as_posix()
        lua.globals().captured_raw = lua_value(lua, raw)
        lua.globals().active_mods = lua_value(lua, mods)
        lua.globals().minimum_base = minimum_base
        lua.globals().startup_overrides = lua_value(lua, startup or {})
        lua.execute(r'''
          package.path=source_root.."/?.lua;"..source_root.."/?/init.lua"; package.cpath=""
          mods,script,helpers,log=active_mods,nil,{},function() end
          data={raw=captured_raw}; settings_rows,emitted,technology_publications={},{},0
          function data:extend(rows)
            local published=false
            for _,row in ipairs(rows) do
              self.raw[row.type]=self.raw[row.type] or {}
              assert(self.raw[row.type][row.name]==nil,"duplicate "..row.type..":"..row.name)
              self.raw[row.type][row.name]=row
              if row.setting_type=="startup" then settings_rows[row.name]=row end
              if row.type=="technology" then emitted[row.name]=row; published=true end
            end
            if published then technology_publications=technology_publications+1 end
          end
          local target=require("platform.target")
          target.id,target.factorio_version,target.minimum_base="f200","2.0",minimum_base
          target.distribution_version,target.cargo_research="5.0.20000",false
          target.recipe_probability,target.receiver_limits,target.productivity_ignores_stats="probability",false,true
          assert(loadfile(source_root.."/settings.lua"))()
          local declared={}
          for name,row in pairs(settings_rows) do declared[name]={value=row.default_value} end
          for name,value in pairs(startup_overrides) do
            assert(declared[name] ~= nil, "unknown setting " .. name)
            declared[name].value = value
          end
          settings={startup=declared}
          assert(loadfile(source_root.."/data.lua"))()
          emitted,technology_publications={},0
          outcome,message=pcall(function() assert(loadfile(source_root.."/data-final-fixes.lua"))() end)
          if outcome then declared_runtime=require("research.catalogue").declared() end
        ''')
        if expect_failure:
            self.assertFalse(lua.globals().outcome)
        else:
            self.assertTrue(lua.globals().outcome, str(lua.globals().message))
        return lua

    def lua(self):
        lua = LuaRuntime(unpack_returned_tuples=True)
        lua.globals().source_root = SOURCE.as_posix()
        lua.execute(r'''
          package.path = source_root .. "/?.lua;" .. source_root .. "/?/init.lua"
          package.cpath = ""
          local target = require("platform.target")
          target.id, target.factorio_version, target.minimum_base = "f200", "2.0", "2.0.77"
          target.distribution_version, target.cargo_research = "5.0.20000", false
          target.recipe_probability, target.receiver_limits, target.productivity_ignores_stats = "probability", false, true
        ''')
        return lua

    def settings_stage(self):
        lua = self.lua()
        lua.globals().mods = lua.table_from(self.mods)
        lua.execute(r'''
          settings = {startup = {}}; helpers = {}; data = {raw = {}}; emitted = {}
          function data:extend(rows)
            for _, row in ipairs(rows) do
              emitted[row.type] = emitted[row.type] or {}
              assert(emitted[row.type][row.name] == nil, "duplicate setting " .. row.name)
              emitted[row.type][row.name] = row
            end
          end
          assert(loadfile(source_root .. "/settings.lua"))()
        ''')
        return plain(lua.globals().emitted)

    def test_frozen_published_oracle_keeps_complete_rows_effects_labs_and_settings(self):
        technology = self.oracle["technology"]
        rows = technology["added"]
        effects = technology["effect_multiplicity_in_published_order"]
        self.assertEqual(technology["added_count"], 69)
        self.assertEqual(len(rows), 69)
        self.assertEqual(set(rows), set(effects))
        self.assertEqual(len(technology["published_effect_recipe_witnesses"]), 247)
        self.assertEqual(len(technology["published_lab_witnesses"]), 4)
        self.assertEqual(len(technology["published_science_item_witnesses"]), 10)
        self.assertEqual(len(technology["science_vectors_in_published_order"]), 23)
        self.assertEqual(technology["changed"], {})
        self.assertEqual(technology["removed_names"], [])
        self.assertFalse(any("material_" in name for name in rows))
        for name, expected in rows.items():
            self.assertEqual(canonical_sha256(expected["row"]), expected["canonical_sha256"], name)
            self.assertEqual(len(expected["row"]["effects"]), len(effects[name]), name)
        sections = self.oracle["settings"]["sections"]
        self.assertEqual(sum(len(section["added"]) for section in sections.values()), 875)
        self.assertTrue(all(section["changed"] == {} and section["removed_names"] == []
                            for section in sections.values()))

    def test_named_provider_selector_bypasses_only_the_recognized_legacy_constructors(self):
        lua = self.lua()
        active = lua.table_from(self.mods)
        raw = lua_value(lua, deepcopy(self.context["raw"]))
        combined = lua.eval("function(mods) return require('compatibility.bob_angel_f200_combined_profile').select(mods) end")
        self.assertEqual(combined(active), "space-age-bobtech")
        selection = plain(lua.eval("function(mods, raw) return require('compatibility.modern_catalogue').select(mods, raw) end")(active, raw))
        self.assertEqual(selection["profile"], "bob-angel-space-age-bobtech-f200")
        self.assertFalse(selection["bob_angel"])
        self.assertFalse(selection["bob_warfare"])
        self.assertEqual(selection["bob_angel_f200_combined"], "space-age-bobtech")
        self.assertEqual(len(selection["definitions"]), 62)
        self.assertEqual(len(selection["continuations"]), 4)
        self.assertFalse(any(row["key"] == "research_oil_cracking_productivity"
                             for row in selection["definitions"]))
        self.assertFalse(lua.eval("function(mods) return require('compatibility.bob_angel_materials').is_f200_bob_angel(mods) end")(active))

        missing = deepcopy(self.mods)
        del missing["bobtech"]
        self.assertIsNone(combined(lua.table_from(missing)))
        missing_logistics = deepcopy(self.mods)
        del missing_logistics["boblogistics"]
        self.assertIsNone(combined(lua.table_from(missing_logistics)))
        incompatible = deepcopy(self.mods)
        incompatible["Krastorio2"] = "2.1.4"
        self.assertIsNone(combined(lua.table_from(incompatible)))

        old = lua.table_from(self.old_mods)
        self.assertIsNone(combined(old))
        self.assertTrue(lua.eval("function(mods) return require('compatibility.bob_angel_profile').applies(mods) end")(old))
        self.assertTrue(lua.eval("function(mods) return require('compatibility.bob_angel_materials').is_f200_bob_angel(mods) end")(old))
        forbidden = deepcopy(self.old_mods)
        forbidden["space-age"] = "2.0.77"
        ok, message = lua.eval("function(mods) return pcall(function() return require('compatibility.bob_angel_profile').applies(mods) end) end")(lua.table_from(forbidden))
        self.assertFalse(ok)
        self.assertIn("unsupported F200 Bob/Angel saved-profile transition", message)

        # The normal catalogue refuses the incomplete Space Age Bob Warfare
        # profile above. Stub only those independent legacy refusals long
        # enough to observe the continuation filter. Model Bob Logistics'
        # data-stage absence as well as its missing active-mod entry: retaining
        # its infinite inserter prototype here would correctly make the shared
        # reader preserve that foreign owner rather than emit a duplicate.
        missing_logistics_raw = deepcopy(self.context["raw"])
        del missing_logistics_raw["technology"]["inserter-capacity-bonus-8"]
        del missing_logistics_raw["technology"]["bob-infinite-worker-robots-storage-4"]
        lua.execute("package.loaded['compatibility.bob_angel_profile']={applies=function() return false end};"
                    "package.loaded['compatibility.bob_warfare_profile']={applies=function() return false end}")
        incomplete_continuations = {row["id"] for row in plain(lua.eval(
            "function(mods, raw) return require('compatibility.modern_catalogue').continuations(mods, raw) end"
        )(lua.table_from(missing_logistics), lua_value(lua, missing_logistics_raw)))}
        self.assertIn("inserter-capacity-bonus-8", incomplete_continuations)
        self.assertIn("worker-robots-storage-4", incomplete_continuations)

    def test_settings_keep_all_875_published_rows_and_add_only_the_board_settings(self):
        actual = self.settings_stage()
        added = check_default_settings(self, {name: row for group in actual.values() for name, row in group.items()})
        self.assertEqual(28, len(added))
        actual = {kind: {name: row for name, row in group.items() if name not in added}
                  for kind, group in actual.items()}
        sections = self.oracle["settings"]["sections"]
        expected = {}
        for setting_type, section in sections.items():
            expected[setting_type] = {}
            for name, captured in section["added"].items():
                # `targets` is the capture observer's derived diagnostic,
                # absent from Factorio setting prototypes. It is deliberately
                # not smuggled into the player source as a settings snapshot.
                row = deepcopy(captured["row"])
                row.pop("targets", None)
                # The existing MIR5 setting policy keeps unavailable material
                # controls dormant and applies the reviewed growth safety cap.
                # Both are explicit current semantics, not a new F200 profile
                # setting family or a historical-output rewrite.
                if "research_material_" in name:
                    row["hidden"] = True
                if name.startswith(("ips-cost-growth-", "mir-cost-growth-")):
                    row["maximum_value"] = 1000
                expected[setting_type][name] = expected_setting_presentation(row)
        self.assertEqual(set(actual), set(expected))
        self.assertEqual(sum(len(rows) for rows in actual.values()), 875)
        for setting_type, rows in expected.items():
            self.assertEqual(actual[setting_type], rows, setting_type)

    def test_board_effect_setting_respects_f200_native_precision(self):
        family = "research_bob_wooden_board"
        for requested, authored in ((0.01, .01), (53.75, .5300000309944153), (1_000_000, 327.66)):
            with self.subTest(requested=requested):
                lua = self.data_final_stage(startup={f"ips-effect-per-level-{family}": requested})
                row = plain(lua.globals().emitted[f"recipe-prod-{family}-1"])
                self.assertEqual("infinite", row["max_level"])
                self.assertEqual([{
                    "type": "change-recipe-productivity", "recipe": "bob-wooden-board", "change": authored,
                }], row["effects"])

    def test_final_board_category_uses_the_f200_primary_and_additional_categories(self):
        self.data_final_stage().execute(r"""
          local electronics = require("compatibility.bob_electronics_productivity")
          local target = require("platform.target")
          local definitions = electronics.definitions(mods, target)
          local family, name = "research_bob_wooden_board", "bob-wooden-board"
          local id = "recipe-prod-" .. family .. "-1"
          local owner = {name="electronics", valid=true, enabled=true, hidden=false,
            research_trigger={type="craft-item", item={name="copper-plate"}, count=10},
            effects={{type="unlock-recipe", recipe=name}}}
          local published = {name=id, valid=true, enabled=true, hidden=false, level=1, max_level=4294967295,
            prerequisites={electronics=owner},
            effects={{type="change-recipe-productivity", recipe=name, change=.019999999552965164}}}
          local recipe = {valid=true, hidden=false, maximum_productivity=3,
            category="crafting", additional_categories={},
            ingredients={{type="item", name="wood", amount=1}},
            products={{type="item", name=name, amount=1, probability=1}}}
          local function state()
            return electronics.runtime_admission(definitions, {[id]=published, electronics=owner},
              {[name]=recipe}, function() return {created="more-infinite-research", changed={}} end,
              {[family]={enabled=true, effect_percent=2}})[id]
          end
          assert(state() == "available")
          recipe.category = "recycling"; assert(state() == "unavailable"); recipe.category = "crafting"
          recipe.additional_categories = {"recycling"}; assert(state() == "unavailable")
          recipe.additional_categories = {[2]="recycling"}; assert(state() == "unobserved")
        """)

    def test_delta_is_finite_and_preflight_refuses_changed_named_inputs(self):
        lua = self.lua()
        delta = plain(lua.execute("return require('compatibility.modern_catalogue.bob_angel_f200_combined')"))
        additions = {row["key"]: row for row in delta["additions"]}
        self.assertEqual(set(additions), set(COMBINED_DELTA))
        self.assertEqual(delta["omit"], {"research_oil_cracking_productivity": True})
        for key, expected in COMBINED_DELTA.items():
            self.assertEqual(additions[key]["science"], expected["science"], key)
            self.assertEqual(additions[key]["effects"], expected["effects"], key)
            self.assertEqual(additions[key]["tuning"], {
                "base_cost": 8000, "effect_percent": 10, "enabled": True,
                "growth_factor": 2, "linear_increment": 0, "max_level": 0,
                "research_time": 60,
            }, key)
        self.assertFalse(any("material_" in key for key in additions))

        preflight = lua.eval("function(raw) return pcall(function() require('compatibility.modern_catalogue.bob_angel_f200_combined').preflight(raw) end) end")
        raw = deepcopy(self.context["raw"])
        ok, message = pcall_pair(preflight(lua_value(lua, raw)))
        self.assertTrue(ok, message)
        missing = deepcopy(raw)
        del missing["recipe"]["bob-mech-armor-plate"]
        ok, message = pcall_pair(preflight(lua_value(lua, missing)))
        self.assertFalse(ok)
        self.assertIn("missing recipe bob-mech-armor-plate", message)
        changed_owner = deepcopy(raw)
        changed_owner["technology"]["bob-tankotron"]["prerequisites"] = []
        ok, message = pcall_pair(preflight(lua_value(lua, changed_owner)))
        self.assertFalse(ok)
        self.assertIn("armor owner changed", message)
        changed_lab = deepcopy(raw)
        changed_lab["lab"]["bob-lab-alien"]["inputs"] = "not-an-array"
        ok, message = pcall_pair(preflight(lua_value(lua, changed_lab)))
        self.assertFalse(ok)
        self.assertIn("lab inputs changed", message)

    def test_actual_data_final_matches_the_independent_complete_public_contract_at_raised_minimum(self):
        lua = self.data_final_stage(minimum_base="2.0.78")
        emitted = plain(lua.globals().emitted)
        expected = self.expected_public
        public = {name: emitted[name] for name in expected}
        self.assertEqual(set(public), set(expected))
        self.assertEqual(public, expected)
        self.assert_private_rows(emitted, expected, self.context["raw"])
        self.assertEqual(lua.globals().technology_publications, 1)
        self.assertNotIn("recipe-prod-research_oil_cracking_productivity-1", public)
        self.assertFalse(any("material_" in name for name in public))

    def test_actual_data_final_refuses_missing_named_recipe_before_publication(self):
        raw = deepcopy(self.context["raw"])
        del raw["recipe"]["bob-mech-armor-plate"]
        lua = self.data_final_stage(raw=raw, expect_failure=True)
        self.assertIn("missing recipe bob-mech-armor-plate", str(lua.globals().message))
        self.assertEqual(plain(lua.globals().emitted), {})
        self.assertEqual(lua.globals().technology_publications, 0)

    def test_unused_worker_holder_does_not_require_removed_default_inputs(self):
        raw = deepcopy(self.context["raw"])
        raw["technology"].pop("worker-robots-storage-2", None)
        raw["technology"].pop("worker-robots-storage-3", None)
        raw.get("tool", {}).pop("utility-science-pack", None)
        lua = self.data_final_stage(raw=raw)
        holder = plain(lua.globals().emitted)["mir-worker-storage-preservation-4"]
        self.assertEqual(holder, expected_private_worker_row("automation-science-pack"))
        self.assertEqual(lua.globals().technology_publications, 1)

    def test_recipe_activation_keeps_complete_authored_output_and_foreign_state(self):
        expected = self.expected_public
        for enabled in (False, True, None):
            with self.subTest(enabled=enabled):
                raw = deepcopy(self.context["raw"])
                recipe = raw["recipe"]["bob-mech-armor-plate"]
                if enabled is None:
                    recipe.pop("enabled", None)
                else:
                    recipe["enabled"] = enabled
                before_recipe = deepcopy(recipe)
                before_owner = deepcopy(raw["technology"]["bob-tankotron"])
                lua = self.data_final_stage(raw=raw)
                emitted = plain(lua.globals().emitted)
                self.assertEqual({name: emitted[name] for name in expected}, expected)
                self.assert_private_rows(emitted, expected, raw)
                self.assertEqual(lua.globals().technology_publications, 1)
                self.assertEqual(plain(lua.globals().data.raw.recipe["bob-mech-armor-plate"]),
                                 plain(lua_value(lua, before_recipe)))
                self.assertEqual(plain(lua.globals().data.raw.technology["bob-tankotron"]),
                                 plain(lua_value(lua, before_owner)))

    def test_armor_product_and_productivity_contracts_still_refuse_before_publication(self):
        for changed in ("productivity-denied", "different-product"):
            with self.subTest(changed=changed):
                raw = deepcopy(self.context["raw"])
                recipe = raw["recipe"]["bob-mech-armor-plate"]
                recipe["enabled"] = True
                if changed == "productivity-denied":
                    recipe["allow_productivity"] = False
                else:
                    recipe["results"][0]["name"] = "iron-plate"
                lua = self.data_final_stage(raw=raw, expect_failure=True)
                self.assertIn("armor route changed", str(lua.globals().message))
                self.assertEqual(plain(lua.globals().emitted), {})
                self.assertEqual(lua.globals().technology_publications, 0)

    def test_native_activation_witness_changes_only_the_named_foreign_flag(self):
        raw = deepcopy(self.context["raw"])
        lua = self.lua()
        lua.globals().captured_raw = lua_value(lua, raw)
        before = plain(lua_value(lua, raw))
        lua.globals().fixture_path = (ROOT / "tests/fixtures/enabled-armor-f200/data-updates.lua").as_posix()
        lua.execute("data={raw=captured_raw}; fixture_logs={}; log=function(line) fixture_logs[#fixture_logs+1]=line end; dofile(fixture_path)")
        before["recipe"]["bob-mech-armor-plate"]["enabled"] = True
        self.assertEqual(plain(lua.globals().data.raw), before)
        self.assertEqual(plain(lua.globals().fixture_logs),
                         ["[MIR_ARMOR_ACTIVATION] bob-mech-armor-plate enabled=true"])

    def test_actual_shape_adds_conditional_cannon_beside_four_mixed_gun_holders(self):
        reference = json.loads((ROOT / "tests/fixtures/bob-angel-f200-conditional-cannon-native-reference-r01.json").read_text(encoding="utf-8"))
        self.assertEqual(canonical_sha256(reference["old_Base_B_cannon_row"]), reference["old_Base_B_cannon_canonical_sha256"])
        raw = deepcopy(self.context["raw"])
        raw.setdefault("ammo-category", {})["cannon-shell"] = reference["ammo_category"]
        lua = self.data_final_stage(raw=raw)
        emitted = plain(lua.globals().emitted)
        public = {name: row["row"] for name, row in self.oracle["technology"]["added"].items()}
        self.assertIn("recipe-prod-research_rocket_shooting_speed-1", public)
        original_private = current_native_credit_rows(public, set(raw["recipe"]), family_recipes={})
        gun_holders = {
            "mir-native-credit-research_electric_shooting_speed-electric-positive",
            "zz-mir-native-credit-research_electric_shooting_speed-electric-negative",
            "mir-native-credit-research_electric_shooting_speed-tesla-positive",
            "zz-mir-native-credit-research_electric_shooting_speed-tesla-negative",
        }
        self.assertEqual(len(original_private), 32)
        self.assertEqual(set(original_private), SEPARATE_CARRIER_IDS | gun_holders
                         | {"mir-legacy-cannon-credit-rocket-shooting-speed"})
        self.assert_private_rows(emitted, public, raw)
        cannon = "mir-legacy-cannon-credit-rocket-shooting-speed"
        # Keep the original captured row/hash intact. Private bookkeeping now
        # opts out of map difficulty; every other captured field still agrees.
        self.assertNotIn("ignore_tech_cost_multiplier", reference["old_Base_B_cannon_row"])
        self.assertEqual(emitted[cannon], {**reference["old_Base_B_cannon_row"],
                                          "ignore_tech_cost_multiplier": True})

        # The conditional cannon holder still needs its selected public
        # rocket stream; the other recipe/gun holders do not authorize it.
        without_rocket = [deepcopy(row) for name, row in public.items()
                          if name != "recipe-prod-research_rocket_shooting_speed-1"]
        append_without_rocket = lua.eval("function(rows, raw) require('research.legacy_cannon_credit_definitions').append(rows, require('platform.target'), raw); return rows end")
        result = plain(append_without_rocket(lua_value(lua, without_rocket), lua_value(lua, raw)))
        self.assertEqual(result, without_rocket)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lua-runtime-dir", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.lua_runtime_dir.resolve(strict=True)))
    from lupa.lua52 import LuaRuntime
    result = unittest.TextTestRunner(verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(BobAngelF200CombinedProfileTests)
    )
    sys.exit(0 if result.wasSuccessful() else 1)
