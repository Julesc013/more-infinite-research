"""Independent q009/q010 F210 Bob+Angel data-final pipeline control.

The compact context contains upstream prototypes only.  Its B6 rows are a
separate historical oracle: current candidate data is never an input to these
expectations or to source admission.
"""

import argparse
from copy import deepcopy
import gzip
import hashlib
import json
import math
from pathlib import Path
import sys
import unittest
from bob_electronics_oracle import OFFER_IDS, PRODUCTS, check_default_offers, check_default_settings

from lua_table_values import to_lua as _lua_value


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / "source"
CONTEXT = ROOT / "tests/fixtures/bob-angel-f210-upstream-context.json.gz"
MAX_CONTEXT_BYTES = 2 * 1024 * 1024
R04_PLAN_SHA256 = "524425A246135ECAA957A472D1E70B87D96F21CD2164887E78D8CC0ED9693E85"
F210_SHA256 = "FE4A1DA30F322A0D0B8AEB3DF7276332222BAAA143E2352569B723E84B2B9060"
PUBLISHED_B6_SHA256 = "B6EB9430056ABD384DB00F94929FE7DAC0A37441ACF4BC277946689682628852"
CAPTURE_HASHES = {
    "base": {
        "upstream_result": "C5D5F65FC0412D88A5A6CAFD1E439214D87CDE451D1BA1586A4CB0FB4CB22E1E",
        "upstream_raw": "77EAA31B5BA3BC58915E717FD2243BAF1FD6ACFFD9EA9328CC7CFAB8998E1BD3",
        "published_result": "C34FEA8FE3FD291167FC78622FF3B9892F6843C91F6AF59D055E3EDA9717898E",
        "published_raw": "742447E96872EE100F7ACF1131C16C89631057144E98AA1FBC5CC61C00FF4E55",
    },
    "space_age": {
        "upstream_result": "17DEC8EB28C63818458414D338116F5172608EF0CFA8ED90445EACD642CF547C",
        "upstream_raw": "3CEA9040B2ABCB5BD9E8615AC2866A798DACE7B6B31A999CB498B8CFCCA8AB92",
        "published_result": "688BF167F8CA500DB9FA65240B1A16EA2D735141BF5233F807BE77C3958C1C38",
        "published_raw": "A8935196FBF9A58DA01BB26EFD739CE74941DB2885C6A1514E9379F64A33C3C1",
    },
}

# Independent B6 settings receipts: q009 Base and q010 Space Age each expose
# all seven startup controls for these twenty material families.  The source
# catalogue is not an oracle for this finite visibility set.
PUBLISHED_SETTINGS_RECEIPTS = {
    "base": {
        "result_sha256": "C34FEA8FE3FD291167FC78622FF3B9892F6843C91F6AF59D055E3EDA9717898E",
        "settings_sha256": "E6B637555269C37B07108DE4F9342B6AEB9A55403F52DFCBE8403349647105B3",
    },
    "space_age": {
        "result_sha256": "E0B9A8A6473FFB1ED23365AA9F2C14F57A0DF411C6D10F46E112D9534DCC0CCA",
        "settings_sha256": "5385BE2E5B4ADD9EC17FAFEB7AB2A01FA60987AAEA849C77347618BD5E8CBBA4",
    },
}
BOB_ANGEL_MATERIAL_FAMILIES = (
    "aluminium", "brass", "bronze", "cobalt_steel", "copper_tungsten",
    "glycerol", "gold", "gunmetal", "hydrochloric_acid", "hydrofluoric_acid",
    "invar", "lead", "nickel", "nitinol", "nitric_acid", "platinum",
    "silver", "tin", "titanium", "zinc",
)
MATERIAL_SETTING_PREFIXES = (
    "ips-enable-", "ips-cost-base-", "ips-cost-linear-increment-",
    "ips-cost-growth-", "ips-max-level-", "ips-research-time-",
    "ips-effect-per-level-",
)

# The q009/q010 upstream prototype references and B6 output rows independently
# agree on this finite presentation correction.  The current player source is
# deliberately not an input to these values.  `source_icon_size=None` is the
# ordinary Factorio default-size case; the published technology records 64.
BOB_ANGEL_F210_NATIVE_ICON_BINDINGS = (
    {
        "key": "research_advanced_circuit", "source_type": "technology", "source_name": "advanced-circuit",
        "source_icon": "__bobelectronics__/graphics/icons/technology/advanced-electronics.png",
        "source_icon_size": 128,
        "published_icon": "__bobelectronics__/graphics/icons/technology/advanced-electronics.png",
        "published_icon_size": 128,
        "fallback_icon": "__base__/graphics/technology/advanced-circuit.png", "fallback_icon_size": 256,
    },
    {
        "key": "research_copper", "source_type": "item", "source_name": "copper-plate",
        "source_icon": "__angelssmeltinggraphics__/graphics/icons/plate-copper.png", "source_icon_size": 32,
        "published_icon": "__angelssmeltinggraphics__/graphics/icons/plate-copper.png", "published_icon_size": 32,
        "fallback_icon": "__base__/graphics/icons/copper-plate.png", "fallback_icon_size": 64,
    },
    {
        "key": "research_copper_cable", "source_type": "item", "source_name": "copper-cable",
        "source_icon": "__angelssmeltinggraphics__/graphics/icons/wire-copper.png", "source_icon_size": 32,
        "published_icon": "__angelssmeltinggraphics__/graphics/icons/wire-copper.png", "published_icon_size": 32,
        "fallback_icon": "__base__/graphics/icons/copper-cable.png", "fallback_icon_size": 64,
    },
    {
        "key": "research_inserters", "source_type": "technology", "source_name": "fast-inserter",
        "source_icon": "__boblogistics__/graphics/icons/technology/long-inserters.png", "source_icon_size": 128,
        "published_icon": "__boblogistics__/graphics/icons/technology/long-inserters.png", "published_icon_size": 128,
        "fallback_icon": "__base__/graphics/technology/fast-inserter.png", "fallback_icon_size": 256,
    },
    {
        "key": "research_iron", "source_type": "item", "source_name": "iron-plate",
        "source_icon": "__angelssmeltinggraphics__/graphics/icons/plate-iron.png", "source_icon_size": 32,
        "published_icon": "__angelssmeltinggraphics__/graphics/icons/plate-iron.png", "published_icon_size": 32,
        "fallback_icon": "__base__/graphics/icons/iron-plate.png", "fallback_icon_size": 64,
    },
    {
        "key": "research_iron_sticks", "source_type": "item", "source_name": "iron-stick",
        "source_icon": "__angelssmeltinggraphics__/graphics/icons/rod-iron.png", "source_icon_size": 32,
        "published_icon": "__angelssmeltinggraphics__/graphics/icons/rod-iron.png", "published_icon_size": 32,
        "fallback_icon": "__base__/graphics/icons/iron-stick.png", "fallback_icon_size": 64,
    },
    {
        "key": "research_mining_drill", "source_type": "item", "source_name": "electric-mining-drill",
        "source_icon": "__bobmining__/graphics/icons/electric-mining-drill-1.png", "source_icon_size": None,
        "published_icon": "__bobmining__/graphics/icons/electric-mining-drill-1.png", "published_icon_size": 64,
        "fallback_icon": "__base__/graphics/icons/electric-mining-drill.png", "fallback_icon_size": 64,
    },
)
PRODUCTIVITY_BADGE = {
    "icon": "__core__/graphics/icons/technology/constants/constant-recipe-productivity.png",
    "icon_size": 128,
    "scale": 0.5,
    "shift": [50, 50],
    "floating": True,
}

# These lists are independently derived from the q009/q010 upstream raw lab
# inputs and eligible recipe outputs below.  They deliberately do not come
# from a candidate output or the former B6 omission: COMP-01/COMP-02 retain
# every concrete accepted producer once this authored family is selected.
UPSTREAM_LAB_PRODUCTIVITY_RECIPES = {
    "base": [
        "angels-desert-garden-a", "angels-desert-garden-cultivating-a",
        "angels-swamp-garden-a", "angels-swamp-garden-cultivating-a",
        "angels-temperate-garden-a", "angels-temperate-garden-cultivating-a",
        "automation-science-pack", "bob-advanced-logistic-science-pack",
        "bob-alien-science-pack", "bob-alien-science-pack-blue", "bob-alien-science-pack-green",
        "bob-alien-science-pack-orange", "bob-alien-science-pack-purple", "bob-alien-science-pack-red",
        "bob-alien-science-pack-yellow", "bob-science-pack-gold", "chemical-science-pack",
        "logistic-science-pack", "military-science-pack", "production-science-pack", "utility-science-pack",
    ],
    "space_age": [
        "agricultural-science-pack", "angels-desert-garden-a", "angels-desert-garden-cultivating-a",
        "angels-swamp-garden-a", "angels-swamp-garden-cultivating-a",
        "angels-temperate-garden-a", "angels-temperate-garden-cultivating-a",
        "automation-science-pack", "bob-advanced-logistic-science-pack", "bob-alien-science-pack",
        "bob-alien-science-pack-blue", "bob-alien-science-pack-green", "bob-alien-science-pack-orange",
        "bob-alien-science-pack-purple", "bob-alien-science-pack-red", "bob-alien-science-pack-yellow",
        "bob-science-pack-gold", "chemical-science-pack", "cryogenic-science-pack",
        "electromagnetic-science-pack", "logistic-science-pack", "metallurgic-science-pack",
        "military-science-pack", "production-science-pack", "promethium-science-pack",
        "space-science-pack", "utility-science-pack",
    ],
}

# The authored ordinary F210 seed is kept in its own stable order. The
# remaining effects are the independently derived upstream lab producers
# above, appended in the existing single collector's recipe-name order.
AUTHORED_SCIENCE_EFFECT_SEEDS = {
    "base": [
        "automation-science-pack", "chemical-science-pack", "logistic-science-pack",
        "military-science-pack", "production-science-pack", "utility-science-pack",
    ],
    "space_age": [
        "agricultural-science-pack", "automation-science-pack", "chemical-science-pack",
        "cryogenic-science-pack", "electromagnetic-science-pack", "logistic-science-pack",
        "metallurgic-science-pack", "military-science-pack", "production-science-pack",
        "promethium-science-pack", "space-science-pack", "utility-science-pack",
    ],
}

COMBINED_SCIENCE_VECTORS = {
    "base": [
        "automation-science-pack", "logistic-science-pack", "chemical-science-pack",
        "production-science-pack", "utility-science-pack", "military-science-pack",
        "angels-token-bio", "bob-advanced-logistic-science-pack",
    ],
    "space_age": [
        "automation-science-pack", "logistic-science-pack", "chemical-science-pack",
        "production-science-pack", "utility-science-pack", "military-science-pack",
        "space-science-pack", "agricultural-science-pack", "metallurgic-science-pack",
        "electromagnetic-science-pack", "cryogenic-science-pack", "promethium-science-pack",
        "angels-token-bio", "bob-advanced-logistic-science-pack",
    ],
}

COMBINED_SCIENCE_PREREQUISITES = {
    "base": [
        "research-speed-5", "utility-science-pack", "research-speed-6", "automation-science-pack",
        "logistic-science-pack", "chemical-science-pack", "production-science-pack", "military-science-pack",
        "angels-gardens", "bob-advanced-logistic-science-pack",
    ],
    "space_age": [
        "research-speed-5", "utility-science-pack", "research-speed-6", "automation-science-pack",
        "logistic-science-pack", "chemical-science-pack", "production-science-pack", "military-science-pack",
        "space-science-pack", "agricultural-science-pack", "metallurgic-science-pack",
        "electromagnetic-science-pack", "cryogenic-science-pack", "promethium-science-pack",
        "angels-gardens", "bob-advanced-logistic-science-pack",
    ],
}

F200_DISABLED_OIL = {
    "effects": ["heavy-oil-cracking", "light-oil-cracking"],
    "science": ["automation-science-pack", "logistic-science-pack"],
    "count_formula": "8000*2^(L-1)",
    "time": 60,
}

ITEM_TYPES = {
    "item", "tool", "mining-tool", "module", "ammo", "capsule", "gun", "armor", "repair-tool",
    "item-with-entity-data", "item-with-inventory", "item-with-label", "item-with-tags",
    "selection-tool", "copy-paste-tool", "blueprint", "blueprint-book", "deconstruction-item",
    "upgrade-item", "spidertron-remote", "rail-planner", "space-platform-starter-pack",
}


def _plain(value):
    if not hasattr(value, "items"):
        return value
    items = dict(value.items())
    if items and set(items) == set(range(1, len(items) + 1)):
        return [_plain(items[index]) for index in range(1, len(items) + 1)]
    return {key: _plain(nested) for key, nested in items.items()}


def _contract(row):
    fields = (
        "type", "name", "icon", "icon_size", "icons", "localised_name", "localised_description",
        "level", "upgrade", "max_level", "order", "enabled", "hidden", "visible_when_disabled",
        "show_levels_info", "prerequisites", "effects", "unit",
    )
    return {key: row.get(key) for key in fields}


class BobAngelF210PipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if CONTEXT.stat().st_size > MAX_CONTEXT_BYTES:
            raise AssertionError("Bob+Angel F210 upstream context exceeds 2 MiB compressed")
        cls.context = json.loads(gzip.decompress(CONTEXT.read_bytes()))
        if cls.context.get("schema") != "MIR5BobAngelF210UpstreamPipelineContextV1":
            raise AssertionError("Bob+Angel F210 context schema changed")

    def stage(self, case, startup=None, raw=None, mods=None, expect_failure=False, refuse_pure_angel=False,
              *, minimum_base="2.1.23"):
        source = self.context["cases"][case]
        mods = deepcopy(source["selection"] if mods is None else mods)
        lua = LuaRuntime(unpack_returned_tuples=True)
        # The JSON loader gives us a tree of dicts, lists and scalars.
        # Hand-built test inputs keep the general Python-to-Lua conversion.
        if raw is None:
            captured_raw = lua.table_from(source["raw"], recursive=True)
        else:
            captured_raw = _lua_value(lua, deepcopy(raw))
        lua.globals().player_root = SOURCE_ROOT.as_posix()
        lua.globals().captured_raw = captured_raw
        lua.globals().active_mods = _lua_value(lua, mods)
        lua.globals().startup_values = _lua_value(lua, startup or {})
        lua.globals().decode_profile_json = lambda body: _lua_value(lua, json.loads(body))
        lua.globals().refuse_pure_angel = refuse_pure_angel
        lua.globals().minimum_base = minimum_base
        lua.execute(r'''
          package.path=player_root.."/?.lua;"..player_root.."/?/init.lua"; package.cpath=""
          mods,script,helpers,log=active_mods,nil,{},function() end
          if startup_values["mir-settings-profile-import"] and not helpers.json_to_table then
            -- The public codec also accepts JSON. No compressed input is needed here.
            local function unexpected() error("unexpected profile compression") end
            helpers={json_to_table=decode_profile_json, encode_string=unexpected, decode_string=unexpected}
          end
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
          target.id,target.factorio_version,target.minimum_base="f210","2.1",minimum_base
          target.distribution_version,target.cargo_research="5.0.21000",true
          target.recipe_probability,target.receiver_limits,target.productivity_ignores_stats="independent_probability",true,true
          assert(loadfile(player_root.."/settings.lua"))()
          local declared={}
          for name,row in pairs(settings_rows) do declared[name]={value=row.default_value} end
          for name,value in pairs(startup_values) do
            assert(declared[name]~=nil,"unknown startup override "..tostring(name))
            declared[name]={value=value}
          end
          settings={startup=declared}
          assert(loadfile(player_root.."/data.lua"))()
           if refuse_pure_angel then
             local original=require("compatibility.angel_f210_profile")
             local sentinel={select=function(active)
               if type(active)=="table" and active.bobplates~=nil and active.angelssmelting~=nil then
                 error("pure Angel selector must remain uncalled for a combined Bob+Angel profile")
               end
               return original.select(active)
             end}
             package.loaded["compatibility.angel_f210_profile"] = sentinel
             package.preload["compatibility.angel_f210_profile"] = function() return sentinel end
           end
          emitted,technology_publications={},0
          outcome,message=pcall(function() assert(loadfile(player_root.."/data-final-fixes.lua"))() end)
          if outcome then declared_runtime=require("research.catalogue").declared() end
        ''')
        if expect_failure:
            self.assertFalse(lua.globals().outcome)
        else:
            self.assertTrue(lua.globals().outcome, str(lua.globals().message))
        return lua

    def _rows(self, lua):
        # Published B6 rows include both authored technologies and named
        # upstream owners that the data-final patch preserves in place (for
        # example Space Age steel).  Compare the actual final prototype
        # surface, while retaining `emitted` separately for no-write guards.
        rows = _plain(lua.globals().data.raw.technology)
        rows.update(_plain(lua.globals().emitted))
        return rows

    def _expected(self, case):
        return self.context["cases"][case]["expected_published_technologies"]

    @staticmethod
    def _setting_rows(lua):
        return _plain(lua.globals().settings_rows)

    @staticmethod
    def _recipe_rows(recipe):
        if not isinstance(recipe, dict):
            return []
        normal, expensive = recipe.get("normal"), recipe.get("expensive")
        if normal is None and expensive is None:
            return [recipe]
        return [row for row in (normal, expensive) if isinstance(row, dict)]

    @staticmethod
    def _field(recipe, row, name):
        return row[name] if name in row else recipe.get(name)

    @staticmethod
    def _result_rows(row):
        results = row.get("results")
        if isinstance(results, list):
            return results
        result = row.get("result")
        if isinstance(result, str) and result:
            return [{"type": "item", "name": result, "amount": row.get("result_count", 1)}]
        return []

    @staticmethod
    def _ingredient_rows(row):
        ingredients = row.get("ingredients")
        if isinstance(ingredients, list):
            return ingredients
        ingredient = row.get("ingredient")
        if isinstance(ingredient, str) and ingredient:
            return [{"type": "item", "name": ingredient, "amount": row.get("ingredient_amount", 1)}]
        return []

    @staticmethod
    def _positive_item_result(result):
        if not isinstance(result, dict) or result.get("type", "item") != "item":
            return None
        name = result.get("name")
        if not isinstance(name, str) or not name:
            return None
        amount = result.get("amount", 1)
        if not isinstance(amount, (int, float)) or not math.isfinite(amount) or amount < 0:
            return None
        probability = result.get("independent_probability", 1)
        if "probability" in result or not isinstance(probability, (int, float)) or not math.isfinite(probability):
            return None
        if probability <= 0 or probability > 1:
            return None
        ignored = result.get("ignored_by_productivity", result.get("ignored_by_stats", 0))
        if not isinstance(ignored, (int, float)) or not math.isfinite(ignored) or ignored < 0:
            return None
        extra = result.get("extra_count_fraction", 0)
        if not isinstance(extra, (int, float)) or not math.isfinite(extra) or extra < 0 or extra > 1:
            return None
        if amount - ignored <= 0 and not (ignored == 0 and extra > 0):
            return None
        return name

    @classmethod
    def _upstream_lab_productivity_recipes(cls, raw):
        # This finite independent projection is deliberately restricted to the
        # captured upstream recipe/lab shapes. It applies COMP-02's concrete
        # item, local-yield, denial, hidden/recycling, and shared-input guards
        # before comparing the complete expected effect vector.
        item_names = set()
        for lab in raw["lab"].values():
            if not isinstance(lab, dict):
                continue
            for name in lab.get("inputs", []):
                if isinstance(name, str) and any(name in raw.get(kind, {}) for kind in ITEM_TYPES):
                    item_names.add(name)
        selected = []
        for name, recipe in raw["recipe"].items():
            if not isinstance(name, str) or not name or not isinstance(recipe, dict) or recipe.get("parameter") is True:
                continue
            rows = cls._recipe_rows(recipe)
            if not rows:
                continue
            matched, blocked = False, False
            for row in rows:
                categories = cls._field(recipe, row, "categories")
                category = cls._field(recipe, row, "category")
                if (cls._field(recipe, row, "hidden") is True
                        or cls._field(recipe, row, "allow_productivity") is False
                        or cls._field(recipe, row, "maximum_productivity") == 0
                        or category == "recycling"
                        or isinstance(categories, list) and "recycling" in categories):
                    blocked = True
                    break
                inputs = {
                    result["name"] for result in cls._ingredient_rows(row)
                    if isinstance(result, dict) and result.get("type", "item") == "item"
                    and isinstance(result.get("name"), str)
                }
                for result in cls._result_rows(row):
                    product = cls._positive_item_result(result)
                    if product in item_names:
                        if product in inputs:
                            blocked = True
                            break
                        matched = True
                if blocked:
                    break
            if matched and not blocked:
                selected.append(name)
        return sorted(selected)

    def test_context_is_bounded_upstream_only_and_binds_exact_r04_inputs(self):
        self.assertLessEqual(CONTEXT.stat().st_size, MAX_CONTEXT_BYTES)
        self.assertEqual(R04_PLAN_SHA256, self.context["r04"]["plan_sha256"])
        self.assertEqual(F210_SHA256, self.context["r04"]["engine_sha256"])
        self.assertEqual(PUBLISHED_B6_SHA256, self.context["r04"]["published_archive_sha256"])
        self.assertIn("candidate raw", self.context["projection_rules"]["excludes"])
        self.assertIn("candidate expectations", self.context["projection_rules"]["excludes"])
        for case, expected_id in (("base", "q009"), ("space_age", "q010")):
            with self.subTest(case=case):
                source = self.context["cases"][case]
                self.assertEqual(expected_id, source["case_id"])
                self.assertEqual("MIR5PrototypeCaptureV1", source["source_result"]["kind"])
                self.assertEqual("completed-data-stage-observation-only", source["source_result"]["status"])
                self.assertEqual(CAPTURE_HASHES[case]["upstream_result"], source["source_result"]["sha256"])
                self.assertEqual(CAPTURE_HASHES[case]["upstream_raw"], source["source_data_raw_dump"]["sha256"])
                self.assertEqual("MIR5PrototypeCaptureV1", source["published_result"]["kind"])
                self.assertEqual("completed-data-stage-observation-only", source["published_result"]["status"])
                self.assertEqual(CAPTURE_HASHES[case]["published_result"], source["published_result"]["sha256"])
                self.assertEqual(CAPTURE_HASHES[case]["published_raw"], source["published_data_raw_dump"]["sha256"])
                self.assertEqual(PUBLISHED_B6_SHA256, source["published_result"]["mir_archive"]["sha256"])
                self.assertEqual(source["projection_counts"], {
                    kind: len(rows) for kind, rows in source["raw"].items()
                })
                self.assertNotIn("more-infinite-research", source["selection"])
                self.assertIn("bobplates", source["selection"])
                self.assertIn("bobrevamp", source["selection"])
                self.assertIn("bobtech", source["selection"])
                self.assertIn("angelssmelting", source["selection"])
                # These are the actual MIR continuations, not the unchanged
                # finite upstream level-7 inputs that the first projection used.
                correction = self.context["projection_correction"]
                self.assertEqual("948706da28a350ad83cf5c1be016bced4ae4dbd1", correction["prior_context_commit"])
                self.assertEqual("F5A6130BAD696A130CDBD717918377CDCEF1A518D7E465FE9D0E33202F65E9F4",
                                 correction["prior_context_sha256"])
                for family in ("braking-force", "laser-shooting-speed"):
                    name = family + "-8"
                    row = self._expected(case)[name]
                    self.assertNotIn(family + "-7", self._expected(case))
                    self.assertNotIn(name, source["raw"]["technology"])
                    self.assertEqual("infinite", row["max_level"])
                    self.assertEqual(8, row["level"])
                    binding = correction["rows"][case][name]
                    self.assertEqual(family + "-7", binding["replaces_expected_id"])
                    self.assertEqual(CAPTURE_HASHES[case]["published_raw"], binding["published_raw_sha256"])
                    self.assertEqual(binding["row_sha256"], hashlib.sha256(
                        json.dumps(row, sort_keys=True, separators=(",", ":")).encode()).hexdigest().upper())
        self.assertNotIn("space-age", self.context["cases"]["base"]["selection"])
        self.assertIn("space-age", self.context["cases"]["space_age"]["selection"])

    def test_full_settings_data_and_final_pipeline_matches_independent_b6_rows_at_raised_minimum(self):
        for case, expected_count in (("base", 12), ("space_age", 11)):
            with self.subTest(case=case):
                rows = self._rows(self.stage(case, minimum_base="2.1.24"))
                expected = self._expected(case)
                self.assertEqual(expected_count, len(expected))
                for name, published in expected.items():
                    self.assertIn(name, rows, name)
                    self.assertEqual(_contract(published), _contract(rows[name]), name)
        base_rows = self._rows(self.stage("base"))
        space_rows = self._rows(self.stage("space_age"))
        self.assertIn("recipe-prod-research_material_copper_tungsten-1", base_rows)
        self.assertNotIn("recipe-prod-research_material_copper_tungsten-1", space_rows)
        for rows in (base_rows, space_rows):
            self.assertNotIn("recipe-prod-research_material_aluminium-1", rows)

    def test_four_new_bob_electronics_offers_and_settings_leave_other_rewards_untouched(self):
        for case in ("base", "space_age"):
            with self.subTest(case=case):
                lua = self.stage(case)
                technologies = _plain(lua.globals().emitted)
                check_default_offers(self, technologies)
                check_default_settings(self, _plain(lua.globals().settings_rows))
                upstream = self.context["cases"][case]["raw"]
                published = self._expected(case)
                for recipe, owner, *_ in PRODUCTS.values():
                    self.assertEqual(upstream["recipe"][recipe], _plain(lua.globals().data.raw.recipe[recipe]))
                    self.assertEqual(upstream["technology"][owner], _plain(lua.globals().data.raw.technology[owner]))
                for family in ("electronic_circuit", "advanced_circuit", "processing_unit"):
                    name = f"recipe-prod-research_{family}-1"
                    if name in published:
                        self.assertEqual(_contract(published[name]), _contract(technologies[name]))
                self.assertEqual(1, lua.globals().technology_publications)

    def test_each_board_setting_uses_the_ordinary_infinite_offer_path(self):
        untouched = _plain(self.stage("space_age").globals().emitted)
        for family, (recipe, _owner, *_) in PRODUCTS.items():
            with self.subTest(family=family):
                options = {
                    "ips-enable-": False, "ips-cost-base-": 253, "ips-cost-linear-increment-": 7,
                    "ips-cost-growth-": 1.25, "ips-max-level-": 8, "ips-research-time-": 19,
                    "ips-effect-per-level-": 2.345,
                }
                options = {prefix + family: value for prefix, value in options.items()}
                lua = self.stage("space_age", options)
                technologies = _plain(lua.globals().emitted)
                id = f"recipe-prod-{family}-1"
                row = technologies[id]
                self.assertFalse(row["enabled"])
                self.assertFalse(row.get("hidden", False))
                self.assertEqual("infinite", row["max_level"])
                self.assertEqual("(253+7*(L-1))*1.25^(L-1)", row["unit"]["count_formula"])
                self.assertEqual(19, row["unit"]["time"])
                self.assertEqual([{"type": "change-recipe-productivity", "recipe": recipe, "change": .0235}],
                                 row["effects"])
                self.assertEqual("8", row["localised_description"][-1])
                self.assertEqual({key: value for key, value in untouched.items() if key != id},
                                 {key: value for key, value in technologies.items() if key != id})

    def test_only_the_proved_board_route_receives_the_award(self):
        baseline = _plain(self.stage("space_age").globals().emitted)
        for family, (name, owner, *_) in PRODUCTS.items():
            id = f"recipe-prod-{family}-1"
            for change in ("output", "type", "amount", "chance", "hidden", "input", "missing-item",
                           "unlock", "owner", "cap", "competitor", "collision", "alternate", "recycler-only"):
                with self.subTest(product=name, change=change):
                    raw = deepcopy(self.context["cases"]["space_age"]["raw"])
                    recipe = raw["recipe"][name]
                    foreign = None
                    if change == "output":
                        recipe["results"][0]["name"] = "copper-plate"
                    elif change == "type":
                        recipe["results"][0]["type"] = "fluid"
                    elif change == "amount":
                        recipe["results"][0]["amount"] = 2
                    elif change == "chance":
                        recipe["results"][0]["independent_probability"] = 0
                    elif change == "hidden":
                        recipe["hidden"] = True
                    elif change == "input":
                        recipe["ingredients"][0]["amount"] *= 2
                    elif change == "missing-item":
                        del raw["item"][name]
                    elif change == "unlock":
                        tech = raw["technology"][owner]
                        tech["effects"] = [effect for effect in tech["effects"] if effect.get("recipe") != name]
                    elif change == "owner":
                        tech = raw["technology"][owner]
                        if owner == "electronics":
                            tech["research_trigger"]["count"] = 0
                        else:
                            tech["unit"]["time"] = 0
                    elif change == "cap":
                        recipe["maximum_productivity"] = 0
                    elif change in ("competitor", "collision"):
                        foreign = id if change == "collision" else "fixture-foreign-board-efficiency"
                        raw["technology"][foreign] = {
                            "type": "technology", "name": foreign, "hidden": True,
                            "max_level": "infinite", "effects": [
                                {"type": "change-recipe-productivity", "recipe": name, "change": .1},
                            ],
                        }
                    else:
                        replacement = deepcopy(recipe)
                        replacement["name"] = "fixture-alternate-" + name
                        raw["recipe"][replacement["name"]] = replacement
                        if change == "recycler-only":
                            recipe["category"] = "recycling"
                            recipe["categories"] = ["recycling"]
                            replacement["hidden"] = True
                    lua = self.stage("space_age", raw=raw)
                    self.assertEqual(1, lua.globals().technology_publications)
                    actual = _plain(lua.globals().emitted)
                    expected_changes = {id}
                    if change == "owner":
                        expected_changes = {f"recipe-prod-{other}-1" for other, terms in PRODUCTS.items()
                                            if terms[1] == owner}
                    elif change == "output" and name != "bob-multi-layer-circuit-board":
                        copper = "recipe-prod-research_copper-1"
                        expected_copper = deepcopy(baseline[copper])
                        expected_copper["effects"].append(
                            {"type": "change-recipe-productivity", "recipe": name, "change": .1})
                        self.assertEqual(expected_copper, actual[copper])
                        expected_changes.add(copper)
                    changed = {key for key in baseline.keys() | actual.keys()
                               if baseline.get(key) != actual.get(key)}
                    self.assertEqual(expected_changes if change != "alternate" else set(), changed)
                    if foreign:
                        self.assertEqual(raw["technology"][foreign], _plain(lua.globals().data.raw.technology[foreign]))
                    if change == "collision":
                        self.assertNotIn(id, actual)
                    elif change == "alternate":
                        self.assertEqual(baseline[id], actual[id])
                    else:
                        for affected in expected_changes & OFFER_IDS:
                            row = actual[affected]
                            self.assertFalse(row["enabled"])
                            self.assertTrue(row["hidden"])
                            self.assertFalse(row["effects"])
                            self.assertEqual(baseline[affected]["unit"], row["unit"])

    def test_partial_bobtech_retains_board_terms_and_hides_new_offers(self):
        previous = _plain(self.stage("space_age").globals().emitted)
        lua = self.stage("space_age", mods=self.narrow_bobtech_mods())
        technologies = _plain(lua.globals().emitted)
        settings = _plain(lua.globals().settings_rows)
        checklist = {f"ips-enable-{family}" for family in PRODUCTS}
        self.assertEqual({True}, {settings[name]["hidden"] for name in checklist})
        for id in OFFER_IDS:
            with self.subTest(id=id):
                self.assertFalse(technologies[id]["enabled"])
                self.assertTrue(technologies[id]["hidden"])
                self.assertFalse(technologies[id]["effects"])
                self.assertEqual("infinite", technologies[id]["max_level"])
                self.assertEqual(previous[id]["unit"], technologies[id]["unit"])

    def test_board_caps_require_the_final_creator_recipe_unlock_and_exact_effect(self):
        family = "research_bob_basic_circuit_board"
        self.stage("space_age", {
            f"ips-effect-per-level-{family}": 7,
            f"ips-max-level-{family}": 0,
            "mir-prototype-productivity-cap": "percent-50",
        }).execute(r"""
          local family, name = "research_bob_basic_circuit_board", "bob-basic-circuit-board"
          local id = "recipe-prod-" .. family .. "-1"
          local source, recipient = assert(emitted[id]), assert(data.raw.recipe[name])
          local owner = {name="electronics", valid=true, enabled=true, hidden=false,
            research_trigger={type="craft-item", item={name="copper-plate"}, count=10},
            effects={{type="unlock-recipe", recipe=name}}}
          local prototype = {valid=true, name=id, enabled=true, hidden=false, level=1,
            max_level=4294967295, effects=source.effects, prerequisites={electronics=owner}}
          local protection = {valid=true, hidden=false, maximum_productivity=recipient.maximum_productivity,
            ingredients=recipient.ingredients, products=recipient.results, categories={"crafting"}}
          local creator, editors, fault, broken_scan = "more-infinite-research", {}, false, false
          script = {active_mods=mods}
          local alias = setmetatable({}, {__index=prototype})
          assert(not rawequal(alias, prototype))
          -- Lookup and traversal produce separate handles for the same native
          -- ID. An authenticated own effect must never compete with itself.
          local technologies = setmetatable({[id]=prototype, electronics=owner}, {__pairs=function(rows)
            if broken_scan then error("failed final prototype enumeration") end
            local iterated = {}
            for key, row in next, rows do iterated[key] = key == id and alias or row end
            return next, iterated, nil
          end})
          prototypes = {technology=technologies, recipe={[name]=protection}, get_history=function()
            if fault then error("failed final technology observation") end
            return {created=creator, changed=editors}
          end}

          local function reload()
            package.loaded["runtime.catalogue"], package.loaded["runtime.lifecycle"] = nil, nil
            return require("runtime.lifecycle"), require("runtime.catalogue")
          end
          local function paid_force()
            local fields = {valid=true, name=id, prototype=prototype, level=3, enabled=true, saved_progress=0,
              visible_when_disabled=false}
            local writes = 0
            local board = setmetatable({}, {__index=fields, __newindex=function(_, key, value)
              writes = writes + 1
              fields[key] = value
            end})
            local follower = {valid=true, name="unrelated-follower", level=2, enabled=true, saved_progress=.19}
            local queue = {board, follower, board}
            local force = {index=1, valid=true, technologies={[id]=board, [follower.name]=follower},
              current_research=board, research_progress=.37}
            setmetatable(force, {
              __index=function(_, key) if key == "research_queue" then return queue end end,
              __newindex=function(object, key, value)
                assert(key == "research_queue")
                queue = value
                writes = writes + 1
                object.current_research = value[1]
                object.research_progress = value[1] and value[1].saved_progress or 0
                if value[1] then value[1].saved_progress = 0 end
              end,
            })
            local foreign = {valid=true, name=id, prototype=prototype, level=3, enabled=false,
              saved_progress=.28, visible_when_disabled=false}
            local second = {index=2, valid=true, technologies={[id]=foreign}, research_queue={}}
            game, storage = {forces={force, second}}, {}
            return force, board, follower, foreign, function() return writes end
          end

          local function check(case, expected, restore)
            local force, board, follower, foreign, writes = paid_force()
            local lifecycle, catalogue = reload()
            local may_pay = expected == "available"
            assert(lifecycle.cap_limits(force)[id] == (may_pay and 8 or nil), case .. " incorrect limit")
            local availability = require("presentation.availability")
            local omissions = catalogue.electronics_availability()
            local row = availability.rows(mods, require("platform.target"), force,
              "basic circuit board", {}, nil, omissions)[1]
            if not may_pay then
              assert(row and row.status == "withheld")
              local title = availability.localised_name(row.family, omissions)
              assert(title[2][1] == "description.productivity-bonus" and title[4][1] == "item-name." .. name)
              assert(title[4][1] == source.localised_name[4][1])
            else
              assert(row == nil)
            end

            lifecycle.on_init()
            local owned = storage.mir_caps and storage.mir_caps.owned_disabled[1]
            if expected == "parked" then
              assert(not board.enabled and board.level == 3 and board.saved_progress == .37, case .. " lost investment")
              assert(#force.research_queue == 1 and force.current_research == follower
                and force.research_progress == .19, case .. " disturbed queue follower")
              assert(owned and owned[id] and owned[id].disabled, case .. " missing restoration right")
              if case == "zero ceiling" then
                local count = writes()
                local observations = {
                  function(value) protection.categories = value and {"crafting"} or nil end,
                  function(value) owner.effects = value and {{type="unlock-recipe", recipe=name}} or nil end,
                  function(value) broken_scan = not value end,
                  function(value) fault = not value end,
                }
                for index, observation in ipairs(observations) do
                  observation(false)
                  lifecycle = reload()
                  lifecycle.on_configuration_changed({})
                  local held = storage.mir_caps and storage.mir_caps.owned_disabled[1]
                  assert(held and held[id] and held[id].disabled, "lost prior right for unknown observation " .. index)
                  assert(writes() == count and not board.enabled and board.saved_progress == .37
                    and #force.research_queue == 1 and force.current_research == follower
                    and force.research_progress == .19, "changed force during failed final observation")
                  assert(not foreign.enabled and foreign.saved_progress == .28, "changed foreign-disabled research")
                  observation(true)
                end
              end
              restore()
              lifecycle = reload()
              lifecycle.on_configuration_changed({})
              assert(board.enabled and board.level == 3 and board.saved_progress == .37, case .. " failed to reopen")
              assert(#force.research_queue == 1 and force.current_research == follower
                and force.research_progress == .19, case .. " changed follower after reopening")
              owned = storage.mir_caps and storage.mir_caps.owned_disabled[1]
              assert(not owned or not owned[id], case .. " retained a spent restoration right")
              assert(not foreign.enabled and foreign.saved_progress == .28, case .. " restored foreign enablement")
            else
              assert(board.enabled and board.level == 3 and board.saved_progress == 0
                and force.current_research == board and force.research_progress == .37
                and #force.research_queue == 3 and follower.saved_progress == .19, case .. " touched preserved work")
              assert(not owned or not owned[id], case .. " acquired an unauthorized restoration right")
            end
          end

          check("ordinary with distinct lookup and traversal wrappers", "available")
          protection.categories = {"recycling"}
          check("late recycler-only recipe", "parked", function() protection.categories = {"crafting"} end)
          protection.maximum_productivity = 0
          check("zero ceiling", "parked", function() protection.maximum_productivity = .5 end)
          protection.products = {{type="item", name="copper-plate", amount=1}}
          check("late product", "parked", function() protection.products = recipient.results end)
          owner.effects = {}
          check("late unlock", "parked", function() owner.effects = {{type="unlock-recipe", recipe=name}} end)
          local competitor = "late-other-board-research"
          technologies[competitor] = {name=competitor, effects={{type="change-recipe-productivity", recipe=name, change=.1}}}
          check("late competitor", "parked", function() technologies[competitor] = nil end)

          protection.maximum_productivity = 0
          creator = "preexisting-owner"; check("foreign creator", "unmanaged"); creator = "more-infinite-research"
          editors = {"late-other-mod"}; check("edited payment contract", "unmanaged"); editors = {}
          editors = nil; check("unknown editor history", "unmanaged"); editors = {}
          fault = true; check("failed history", "unmanaged"); fault = false
          prototype.max_level = 7; check("changed interval", "unmanaged"); prototype.max_level = 4294967295
          prototype.prerequisites = {}; check("changed prerequisite", "unmanaged"); prototype.prerequisites = {electronics=owner}
          prototype.effects = {{type="change-recipe-productivity", recipe=name, change=.08}}
          check("changed effect", "unmanaged")
        """)

    def test_combined_science_productivity_keeps_the_full_upstream_lab_family_and_native_progression(self):
        for case in ("base", "space_age"):
            with self.subTest(case=case):
                source = self.context["cases"][case]
                # Verify the finite names from upstream lab inputs and recipe
                # products before staging candidate source.
                self.assertEqual(
                    UPSTREAM_LAB_PRODUCTIVITY_RECIPES[case],
                    self._upstream_lab_productivity_recipes(source["raw"]),
                )
                row = self._rows(self.stage(case))["recipe-prod-research_science_pack_productivity-1"]
                vector = COMBINED_SCIENCE_VECTORS[case]
                self.assertEqual([[name, 1] for name in vector], row["unit"]["ingredients"])
                self.assertEqual(COMBINED_SCIENCE_PREREQUISITES[case], row["prerequisites"])
                expected_effects = AUTHORED_SCIENCE_EFFECT_SEEDS[case] + [
                    recipe for recipe in UPSTREAM_LAB_PRODUCTIVITY_RECIPES[case]
                    if recipe not in AUTHORED_SCIENCE_EFFECT_SEEDS[case]
                ]
                self.assertEqual(expected_effects,
                                 [effect["recipe"] for effect in row["effects"]])
                self.assertEqual(
                    [{"type": "change-recipe-productivity", "recipe": recipe, "change": 0.1}
                     for recipe in expected_effects],
                    row["effects"],
                )
        self.assertEqual(27, len(UPSTREAM_LAB_PRODUCTIVITY_RECIPES["space_age"]))

    def test_combined_oil_cracking_is_a_disabled_f200_saved_identity_on_both_f210_profiles(self):
        for case in ("base", "space_age"):
            with self.subTest(case=case):
                row = self._rows(self.stage(case))["recipe-prod-research_oil_cracking_productivity-1"]
                self.assertFalse(row["enabled"])
                self.assertEqual(F200_DISABLED_OIL["effects"], [effect["recipe"] for effect in row["effects"]])
                self.assertEqual([[name, 1] for name in F200_DISABLED_OIL["science"]], row["unit"]["ingredients"])
                self.assertEqual(F200_DISABLED_OIL["science"], row["prerequisites"])
                self.assertEqual(F200_DISABLED_OIL["count_formula"], row["unit"]["count_formula"])
                self.assertEqual(F200_DISABLED_OIL["time"], row["unit"]["time"])

    def test_combined_science_preflight_and_collector_keep_typed_denial_and_nonactivation_boundaries(self):
        source = self.context["cases"]["space_age"]

        missing = deepcopy(source["raw"])
        missing["item"].pop("bob-advanced-logistic-science-pack")
        failed = self.stage("space_age", raw=missing, expect_failure=True)
        self.assertIn("named science/input item changed", str(failed.globals().message))
        self.assertEqual(0, failed.globals().technology_publications)

        denied = deepcopy(source["raw"])
        denied["recipe"]["bob-advanced-logistic-science-pack"]["allow_productivity"] = False
        rows = self._rows(self.stage("space_age", raw=denied))
        effects = [effect["recipe"] for effect in rows["recipe-prod-research_science_pack_productivity-1"]["effects"]]
        self.assertNotIn("bob-advanced-logistic-science-pack", effects)
        self.assertEqual(26, len(effects))

        fluid = deepcopy(source["raw"])
        fluid["fluid"]["fixture-science-fluid"] = {"type": "fluid", "name": "fixture-science-fluid"}
        fluid["lab"]["lab"]["inputs"].append("fixture-science-fluid")
        fluid["recipe"]["fixture-science-fluid"] = {
            "type": "recipe", "name": "fixture-science-fluid", "results": [
                {"type": "fluid", "name": "fixture-science-fluid", "amount": 1},
            ],
        }
        rows = self._rows(self.stage("space_age", raw=fluid))
        self.assertNotIn("fixture-science-fluid", [effect["recipe"] for effect in
                         rows["recipe-prod-research_science_pack_productivity-1"]["effects"]])

        lua = LuaRuntime(unpack_returned_tuples=True)
        lua.globals().player_root = SOURCE_ROOT.as_posix()
        lua.globals().inactive_mods = _lua_value(lua, {
            key: value for key, value in source["selection"].items() if key != "bobtech"
        })
        selected = lua.execute(r'''
          package.path=player_root.."/?.lua;"..player_root.."/?/init.lua"; package.cpath=""
          local target=require("platform.target")
          target.id,target.factorio_version,target.minimum_base="f210","2.1","2.1.23"
          return require("compatibility.bob_angel_f210_profile").select(inactive_mods)
        ''')
        self.assertIsNone(selected)

    def test_f210_bob_angel_uses_the_seven_captured_native_presentation_refs(self):
        # Both exact q009/q010 upstream rows carry the same direct prototype
        # art, and their independently captured B6 rows carry the same output
        # icon plus the normal MIR productivity badge.  Do not derive either
        # side from the candidate under test.
        for case in ("base", "space_age"):
            with self.subTest(case=case):
                source = self.context["cases"][case]
                rows = self._rows(self.stage(case))
                for binding in BOB_ANGEL_F210_NATIVE_ICON_BINDINGS:
                    with self.subTest(case=case, key=binding["key"]):
                        native = source["raw"][binding["source_type"]][binding["source_name"]]
                        self.assertEqual(binding["source_icon"], native["icon"])
                        self.assertEqual(binding["source_icon_size"], native.get("icon_size"))
                        rendered = rows[f"recipe-prod-{binding['key']}-1"]["icons"]
                        self.assertEqual([
                            {"icon": binding["published_icon"], "icon_size": binding["published_icon_size"]},
                            PRODUCTIVITY_BADGE,
                        ], rendered)

    def test_f210_bob_angel_native_presentation_is_scoped_and_falls_back_without_mutation(self):
        source = self.context["cases"]["space_age"]

        inactive_mods = deepcopy(source["selection"])
        inactive_mods.pop("bobtech")
        inactive_rows = self._rows(self.stage("space_age", mods=inactive_mods))
        for binding in BOB_ANGEL_F210_NATIVE_ICON_BINDINGS:
            with self.subTest(profile="inactive", key=binding["key"]):
                self.assertEqual([
                    {"icon": binding["fallback_icon"], "icon_size": binding["fallback_icon_size"]},
                    PRODUCTIVITY_BADGE,
                ], inactive_rows[f"recipe-prod-{binding['key']}-1"]["icons"])

        for failure, mutate in (
            ("absent-icon", lambda prototype: prototype.pop("icon")),
            ("malformed-size", lambda prototype: prototype.__setitem__("icon_size", "not-a-positive-integer")),
        ):
            raw = deepcopy(source["raw"])
            for binding in BOB_ANGEL_F210_NATIVE_ICON_BINDINGS:
                mutate(raw[binding["source_type"]][binding["source_name"]])
            rows = self._rows(self.stage("space_age", raw=raw))
            for binding in BOB_ANGEL_F210_NATIVE_ICON_BINDINGS:
                with self.subTest(failure=failure, key=binding["key"]):
                    self.assertEqual([
                        {"icon": binding["fallback_icon"], "icon_size": binding["fallback_icon_size"]},
                        PRODUCTIVITY_BADGE,
                    ], rows[f"recipe-prod-{binding['key']}-1"]["icons"])

        # A malformed native entry is not a prototype.  The finite art binding
        # must leave it untouched and retain the independently captured Base
        # presentation instead of indexing a primitive as though it were a
        # Factorio prototype table.
        for primitive in (True, 7, "not-a-prototype"):
            raw = deepcopy(source["raw"])
            for binding in BOB_ANGEL_F210_NATIVE_ICON_BINDINGS:
                raw[binding["source_type"]][binding["source_name"]] = primitive
            lua = self.stage("space_age", raw=raw)
            rows = self._rows(lua)
            final_raw = _plain(lua.globals().data.raw)
            for binding in BOB_ANGEL_F210_NATIVE_ICON_BINDINGS:
                with self.subTest(failure=f"primitive-{type(primitive).__name__}", key=binding["key"]):
                    self.assertEqual([
                        {"icon": binding["fallback_icon"], "icon_size": binding["fallback_icon_size"]},
                        PRODUCTIVITY_BADGE,
                    ], rows[f"recipe-prod-{binding['key']}-1"]["icons"])
                    self.assertEqual(primitive, final_raw[binding["source_type"]][binding["source_name"]])

        raw = deepcopy(source["raw"])
        lua = self.stage("space_age", raw=raw)
        first = BOB_ANGEL_F210_NATIVE_ICON_BINDINGS[0]
        technology_name = f"recipe-prod-{first['key']}-1"
        lua.execute(f'data.raw.technology["{technology_name}"].icons[1].icon="__test__/mutated-output.png"')
        direct = _plain(lua.globals().data.raw[first["source_type"]][first["source_name"]])
        self.assertEqual(first["source_icon"], direct["icon"])
        self.assertEqual(first["source_icon_size"], direct.get("icon_size"))

    def test_narrow_bobtech_keeps_both_earned_zinc_stages_without_a_new_offer(self):
        mods = self.narrow_bobtech_mods()
        zinc = "recipe-prod-research_material_zinc-casting-1"
        expected_playable = {
            "recipe-prod-research_material_tin-1",
            "recipe-prod-research_material_tin-bobtech-4",
            "recipe-prod-research_material_gunmetal-1",
            "recipe-prod-research_material_gunmetal-4",
            "recipe-prod-research_material_invar-1",
            "recipe-prod-research_material_invar-4",
        }
        default_unit = {
            "ingredients": [["automation-science-pack", 1], ["logistic-science-pack", 1]],
            "count_formula": "200*2^(L-1)", "time": 30,
        }
        recipes = ("angels-plate-zinc", "angels-plate-zinc-2")
        custom = {f"ips-{key}-research_material_zinc": value for key, value in {
            "cost-base": 310, "cost-linear-increment": 5, "cost-growth": 3,
            "research-time": 27, "effect-per-level": 7, "max-level": 2,
        }.items()}

        for startup, unit, increment in (
                ({}, default_unit, 0.02),
                (custom, {**default_unit, "count_formula": "(310+5*(L-1))*3^(L-1)", "time": 27}, 0.07)):
            with self.subTest(startup=startup):
                combined = self.stage("space_age", startup)
                narrowed = self.stage("space_age", startup, mods=mods)
                combined_rows = _plain(combined.globals().emitted)
                narrowed_rows = _plain(narrowed.globals().emitted)
                effects = [{"type": "change-recipe-productivity", "recipe": recipe, "change": increment}
                           for recipe in recipes]
                self.assertTrue(combined_rows[zinc].get("enabled", True))
                for rows in (combined_rows, narrowed_rows):
                    row = rows.get(zinc)
                    self.assertIsNotNone(row, "the earned zinc identity is absent")
                    self.assertEqual((1, 3), (row["level"], row["max_level"]))
                    self.assertEqual(unit, row["unit"])
                    self.assertEqual(effects, row["effects"])
                    late = rows["recipe-prod-research_material_zinc-casting-4"]
                    self.assertEqual((4, "infinite"), (late["level"], late["max_level"]))
                    self.assertEqual(effects, late["effects"])
                    self.assertEqual("8775+310*(L-4)" if startup else "1600+200*(L-4)", late["unit"]["count_formula"])
                    self.assertIs(late.get("hidden", False), rows is narrowed_rows)
                holder = narrowed_rows[zinc]
                self.assertIs(holder["hidden"], True)
                self.assertIs(holder["enabled"], True)
                self.assertIsNot(holder.get("visible_when_disabled"), True)
                self.assertEqual(expected_playable, {
                    name for name, row in narrowed_rows.items()
                    if name.startswith("recipe-prod-research_material_")
                    and row.get("enabled", True) and not row.get("hidden", False)
                })
                settings_rows = _plain(narrowed.globals().settings_rows)
                for prefix in MATERIAL_SETTING_PREFIXES:
                    self.assertIs(settings_rows[prefix + "research_material_zinc"]["hidden"], True)
                direct_tin = narrowed_rows["recipe-prod-research_material_tin-1"]
                self.assertTrue(direct_tin.get("enabled", True))
                self.assertEqual((1, 3), (direct_tin["level"], direct_tin["max_level"]))
                self.assertEqual([{"type": "change-recipe-productivity", "recipe": name, "change": 0.02}
                                  for name in ("angels-plate-tin", "angels-plate-tin-2")], direct_tin["effects"])
                self.assert_inert_material_holder(narrowed_rows["recipe-prod-research_material_tin-casting-1"], 1, 3)
                self.assert_inert_material_holder(narrowed_rows["recipe-prod-research_material_tin-casting-4"], 4, "infinite")
                self.assert_inert_material_holder(narrowed_rows["recipe-prod-research_material_tin-4"], 4, "infinite")
                self.assertEqual(1, narrowed.globals().technology_publications)

    def test_narrow_zinc_holder_never_claims_a_different_route_or_occupied_stage(self):
        mods = self.narrow_bobtech_mods()
        zinc = "recipe-prod-research_material_zinc-casting"
        reference = self.context["cases"]["space_age"]["raw"]

        for opponent in ("other profile", "changed product", "occupied early", "occupied tail", "other owner"):
            with self.subTest(opponent=opponent):
                raw, active_mods = deepcopy(reference), dict(mods)
                occupied = None
                if opponent == "other profile":
                    del active_mods["bobtech"]
                elif opponent == "changed product":
                    raw["recipe"]["angels-plate-zinc-2"]["results"][0]["name"] = "bob-tin-plate"
                elif opponent in ("occupied early", "occupied tail"):
                    occupied = zinc + ("-1" if opponent == "occupied early" else "-4")
                    raw["technology"][occupied] = {"type": "technology", "name": occupied, "order": "foreign-zinc"}
                else:
                    raw["technology"]["foreign-zinc-productivity"] = {"effects": [
                        {"type": "change-recipe-productivity", "recipe": "angels-plate-zinc", "change": 0.02},
                    ]}
                narrowed = self.stage("space_age", raw=raw, mods=active_mods)
                emitted = _plain(narrowed.globals().emitted)
                for level, maximum in ((1, 3), (4, "infinite")):
                    name = f"{zinc}-{level}"
                    if opponent == "other profile" or name == occupied:
                        self.assertNotIn(name, emitted)
                    else:
                        self.assert_inert_material_holder(emitted[name], level, maximum)
                if occupied:
                    self.assertEqual("foreign-zinc", narrowed.globals().data.raw.technology[occupied]["order"])

    @staticmethod
    def narrow_bobtech_mods():
        # Replay the actual data-final entry point with the recorded upstream
        # casting and BobTech rows. The narrowed native run supplies the mod
        # set and refining version, not a separate upstream prototype dump.
        profile = json.loads((ROOT / "tests/profiles/bob-tech-f210-2123.json").read_bytes())
        mods = {row["name"]: row["version"] for row in profile["mods"] if row["enabled"]}
        mods["angelsrefining"] = "2.1.3"
        return mods

    def test_full_bob_angel_material_settings_have_research_or_an_explanation(self):
        for case in ("base", "space_age"):
            with self.subTest(case=case):
                source = self.context["cases"][case]
                receipt = PUBLISHED_SETTINGS_RECEIPTS[case]
                self.assertTrue(all(len(receipt[field]) == 64 for field in receipt))
                lua = self.stage(case)
                active = self._setting_rows(lua)
                partial_mods = deepcopy(source["selection"])
                partial_mods.pop("bobtech")
                partial_lua = self.stage(case, mods=partial_mods)
                partial = self._setting_rows(partial_lua)
                expected_names = {
                    f"{prefix}research_material_{family}"
                    for family in BOB_ANGEL_MATERIAL_FAMILIES
                    for prefix in MATERIAL_SETTING_PREFIXES
                }
                self.assertEqual(140, len(expected_names))
                rows = self._rows(lua)
                expected_available = ["copper_tungsten", "tin", "zinc"] if case == "base" else ["tin", "zinc"]
                expected_missing = [family for family in BOB_ANGEL_MATERIAL_FAMILIES
                                    if family not in expected_available]
                self.assertEqual(
                    expected_available,
                    [family for family in BOB_ANGEL_MATERIAL_FAMILIES
                     if (row := rows.get(f"recipe-prod-research_material_{family}"
                                         + ("-casting-1" if family in ("tin", "zinc") else "-1")))
                     and not row.get("hidden", False) and row.get("enabled", True)],
                )
                self.assertEqual(
                    [{"family": f"research_material_{family}", "status": "not-added",
                      "reason": "not-available-in-bob-angel-profile"} for family in expected_missing],
                    self._material_availability(lua),
                )
                self.assertEqual([], self._material_availability(partial_lua))
                for family in BOB_ANGEL_MATERIAL_FAMILIES:
                    for prefix in MATERIAL_SETTING_PREFIXES:
                        name = f"{prefix}research_material_{family}"
                        self.assertIn(name, active)
                        self.assertNotIn("hidden", active[name], name)
                        self.assertIn(name, partial)
                        self.assertIs(partial[name].get("hidden"), True, name)
                        self.assertEqual(
                            {key: value for key, value in active[name].items() if key != "hidden"},
                            {key: value for key, value in partial[name].items() if key != "hidden"},
                            name,
                        )

    def _material_availability(self, lua):
        return _plain(lua.execute(r'''
          local values = require("research.settings").resolve(settings.startup, helpers)
          -- Project settled force flags for the availability-only checks.
          -- The separate lifecycle tests drive the actual initial disablement.
          local held = {}
          local histories = prototypes
          prototypes = {get_history=function(kind, name)
            assert(kind == "technology")
            return emitted[name] and {created="more-infinite-research"} or nil
          end}
          local technologies = setmetatable({}, {
            __index = function(_, name)
              local prototype = data.raw.technology[name]
              if prototype then
                local native = setmetatable({valid=true, enabled=prototype.enabled ~= false}, {__index=prototype})
                held[name] = emitted[name] ~= nil and native.hidden == true
                return {valid=true, enabled=native.enabled and not held[name], prototype=native}
              end
            end,
            __pairs = function() error("availability iterated technology prototypes") end,
          })
          local rows = require("presentation.availability").rows(
            mods, require("platform.target"), {technologies=technologies}, "material", values.streams,
            function(name) return held[name] end)
          prototypes = histories
          return rows
        ''')) or []

    def test_combined_availability_uses_effective_disablement_and_observed_technology(self):
        lua = self.stage("space_age", {"ips-enable-research_material_glycerol": False})
        rows = self._material_availability(lua)
        self.assertNotIn("research_material_glycerol", [row["family"] for row in rows])
        self.assertIn("research_material_titanium", [row["family"] for row in rows])
        unknown = lua.execute(r'''
          local technologies = setmetatable({}, {__index=function() error("unreadable lookup") end})
          return #require("presentation.availability").rows(
            mods, require("platform.target"), {technologies=technologies}, "material")
        ''')
        self.assertEqual(0, unknown)

    def test_each_combined_material_switch_has_the_expected_independent_outcome(self):
        for case in ("base", "space_age"):
            baseline_lua = self.stage(case)
            baseline = self._rows(baseline_lua)
            omitted = self._material_availability(baseline_lua)
            for suffix in BOB_ANGEL_MATERIAL_FAMILIES:
                with self.subTest(profile=case, family=suffix):
                    family = f"research_material_{suffix}"
                    settings = {f"ips-enable-{family}": False}
                    disabled = self.stage(case, settings)
                    expected = baseline
                    if case == "base" and suffix == "copper_tungsten":
                        expected = deepcopy(baseline)
                        for level in (1, 4):
                            expected[f"recipe-prod-{family}-{level}"]["enabled"] = False
                    elif suffix in ("tin", "zinc"):
                        expected = deepcopy(baseline)
                        for level in (1, 4):
                            expected[f"recipe-prod-{family}-casting-{level}"]["enabled"] = False
                    self.assertEqual(expected, self._rows(disabled))
                    self.assertEqual(
                        [row for row in omitted if row["family"] != family],
                        self._material_availability(disabled),
                    )

    def test_combined_availability_requires_positive_evidence_before_classifying_existing_stages(self):
        lua = self.stage("space_age")
        lua.execute(r'''
          local availability = require("presentation.availability")
          local target = require("platform.target")
          local family = "research_material_tin"
          local early = "recipe-prod-research_material_tin-casting-1"
          local late = "recipe-prod-research_material_tin-casting-4"
          local enabled = {[family]={enabled=true}}
          local observed = {}
          local histories = {}
          local reads, history_reads = {}, {}
          prototypes = {get_history=function(kind, name)
            assert(kind == "technology")
            history_reads[#history_reads+1] = name
            if histories[name] == "unreadable" then error("fixture lacks creation history") end
            return histories[name]
          end}
          local force = {valid=true, technologies=setmetatable({}, {
            __index=function(_, id)
              reads[#reads+1] = id
              if observed[id] == "unreadable" then error("fixture cannot read the named technology") end
              return observed[id]
            end,
            __pairs=function() error("availability enumerated technologies") end,
            __newindex=function() error("availability wrote technologies") end,
          })}
          local function probe(withheld)
            local rows = availability.rows(mods, target, force, "research material tin", enabled, withheld)
            assert(#rows <= 1)
            if rows[1] then
              assert(rows[1].family == family and rows[1].reason == "not-available-in-bob-angel-profile"
                and rows[1].emitted_id == nil and rows[1].native_owner == nil)
              return rows[1].status
            end
          end

          assert(probe() == "not-added", "absent stages need the normal profile explanation")
          for _, id in ipairs({"recipe-prod-research_material_tin-1", "recipe-prod-research_material_tin-4"}) do
            observed[id] = {valid=true, enabled=true, prototype={valid=true, hidden=false, enabled=true}}
            histories[id] = {created="bobtech", changed={}}
            assert(probe() == nil, "active foreign direct stage defeats a family-wide omission")
            observed[id] = {valid=true, enabled=false, prototype={valid=true, hidden=true, enabled=false}}
            assert(probe() == nil, "unverified direct stage also defeats an omission")
            histories[id] = {created="more-infinite-research", changed={}}
            assert(probe() == "not-added", "verified inert direct stage is separate from casting")
            observed[id], histories[id] = nil, nil
          end
          local holder = {valid=true, enabled=false, researched=true,
            prototype={valid=true, hidden=true, enabled=false}}
          observed[early] = holder
          histories[early] = {created="more-infinite-research", changed={}}
          assert(probe() == "withheld", "an owned hidden disabled stage is not playable and was not absent")
          assert(history_reads[#history_reads] == early and holder.researched and holder.enabled == false)
          holder.prototype = {valid=true, enabled=true, hidden=false}
          assert(probe() == nil, "a force cap alone is not proof of withheld research")
          assert(probe(function(id) return id == early end) == "withheld", "missing late recipe refusal")
          holder.prototype = {valid=true, enabled=false, hidden=true}

          enabled[family].enabled = false
          reads,history_reads = {},{}
          assert(probe() == nil, "a disabled MIR switch must not receive an omission explanation")
          for _, id in ipairs(reads) do assert(id ~= early and id ~= late) end
          assert(#history_reads == 0)
          enabled[family].enabled = true

          observed[late] = {valid=true, enabled=true, prototype={valid=true, hidden=false, enabled=true}}
          assert(probe() == nil, "a playable continuation defeats a family-wide omission")
          observed[early], observed[late] = observed[late], nil
          assert(probe() == nil, "a playable finite stage defeats a family-wide omission")
          observed[early].enabled = false
          assert(probe() == nil, "a public stage disabled on one force could be capped or gated")
          observed[early] = holder

          histories[early] = {created="bobtech", changed={"more-infinite-research"}}
          assert(probe() == nil, "a foreign-created row is not an authenticated MIR holder")
          histories[early] = "unreadable"
          assert(probe() == nil, "unavailable creation history cannot establish a holding disposition")
          histories[early] = {created="more-infinite-research", changed={}}
          observed[late] = "unreadable"
          assert(probe() == nil, "an unobservable later stage could still be playable")
          observed[early] = "unreadable"
          observed[late] = nil
          assert(probe() == nil, "unavailable named technology cannot establish absence")
          assert(#availability.rows(mods, target, {valid=true}, "research material tin", enabled) == 0,
            "a missing technology collection cannot establish absence")
        ''')

    def test_fluid_availability_captions_match_the_startup_setting_titles(self):
        lua = self.stage("space_age")
        comparison = lua.execute(r'''
          local label = require("presentation.availability").localised_name
          local spec = require("research.settings").spec
          local pairs_by_family = {}
          for index, suffix in ipairs({"glycerol", "hydrochloric_acid", "hydrofluoric_acid", "nitric_acid"}) do
            local family = "research_material_" .. suffix
            pairs_by_family[index] = {label(family), spec("ips-enable-" .. family).stream.technology_locale}
          end
          return pairs_by_family
        ''')
        for actual, startup in _plain(comparison):
            self.assertEqual(startup, actual)

    def test_base_tin_reuses_the_published_finite_economy_and_both_angel_unlocks(self):
        family = "research_material_tin"
        early_id, late_id = (f"recipe-prod-{family}-casting-{level}" for level in (1, 4))
        recipe_ids = ("angels-plate-tin", "angels-plate-tin-2")
        source = self.context["cases"]["base"]["raw"]
        expected_routes = (
            ("angels-liquid-molten-tin", "fluid", 40, "angels-tin-smelting-1"),
            ("angels-roll-tin", "item", 1, "angels-tin-casting-2"),
        )
        for recipe, (ingredient, ingredient_type, amount, owner) in zip(recipe_ids, expected_routes, strict=True):
            observed = source["recipe"][recipe]
            self.assertEqual([{"type": ingredient_type, "name": ingredient, "amount": amount}],
                             observed["ingredients"])
            self.assertEqual([{"type": "item", "name": "bob-tin-plate", "amount": 4}], observed["results"])
            self.assertIs(observed["allow_productivity"], True)
            self.assertFalse(observed.get("hidden", False))
            self.assertEqual(1, source["technology"][owner]["effects"].count(
                {"type": "unlock-recipe", "recipe": recipe}))

        lua = self.stage("base")
        rows = self._rows(lua)
        row = rows[early_id]
        self.assertEqual("infinite", rows[late_id]["max_level"])
        self.assertEqual(1, row["level"])
        self.assertEqual(3, row["max_level"])
        self.assertEqual(["automation-science-pack", "angels-tin-smelting-1", "angels-tin-casting-2"],
                         row["prerequisites"])
        self.assertEqual({"ingredients": [["automation-science-pack", 1]],
                          "count_formula": "200*2^(L-1)", "time": 30}, row["unit"])
        self.assertEqual([{"type": "change-recipe-productivity", "recipe": name, "change": 0.02}
                          for name in recipe_ids], row["effects"])
        self.assertNotIn(family, [entry["family"] for entry in self._material_availability(lua)])
        declared = {entry["id"]: entry for entry in _plain(lua.globals().declared_runtime)}
        self.assertEqual(4, declared[late_id]["progression"])
        self.assertEqual(list(recipe_ids), declared[early_id]["productivity_recipes"])
        self.assertEqual(f"ips-max-level-{family}", declared[early_id]["cap_setting"])

        configured = {f"ips-cost-base-{family}": 250, f"ips-cost-linear-increment-{family}": 3,
                      f"ips-cost-growth-{family}": 3, f"ips-effect-per-level-{family}": 25,
                      f"ips-research-time-{family}": 45, f"ips-max-level-{family}": 2}
        active = self._rows(self.stage("base", configured))
        expected = deepcopy(rows)
        expected[early_id]["unit"].update(count_formula="(250+3*(L-1))*3^(L-1)", time=45)
        expected[f"recipe-prod-{family}-1"]["unit"].update(count_formula="(250+3*(L-1))*3^(L-1)", time=45)
        expected[f"recipe-prod-{family}-4"]["unit"].update(count_formula="6993+250*(L-4)", time=45)
        expected[late_id]["unit"].update(count_formula="6993+250*(L-4)", time=45)
        expected[late_id]["localised_description"][-1] = "2"
        expected["recipe-prod-research_material_tin-bobtech-4"]["unit"].update(count_formula="6993+250*(L-4)", time=45)
        for identity in (early_id, late_id):
            for effect in expected[identity]["effects"]:
                effect["change"] = 0.25
        self.assertEqual(expected, active)
        off = self._rows(self.stage("base", configured | {f"ips-enable-{family}": False}))
        expected[early_id]["enabled"] = expected[late_id]["enabled"] = False
        self.assertEqual(expected, off)

    def test_combined_casting_stages_follow_each_effective_setting_and_the_real_owners(self):
        for case in ("base", "space_age"):
            source = self.context["cases"][case]["raw"]
            lua = self.stage(case)
            baseline = self._rows(lua)
            declared = {entry["id"]: entry for entry in _plain(lua.globals().declared_runtime)}
            for metal, packs in (("tin", ["automation-science-pack"]),
                                 ("zinc", ["automation-science-pack", "logistic-science-pack"])):
                family = "research_material_" + metal
                early = f"recipe-prod-{family}-casting-1"
                recipes = [f"angels-plate-{metal}", f"angels-plate-{metal}-2"]
                owners = [f"angels-{metal}-smelting-1", f"angels-{metal}-casting-2"]
                with self.subTest(profile=case, metal=metal):
                    self.assertIn(early, sorted(k for k in baseline if "material" in k))
                    late = f"recipe-prod-{family}-casting-4"
                    self.assertIn(late, sorted(k for k in baseline if "material" in k))
                    tail = baseline[late]
                    self.assertEqual((4, "infinite"), (tail["level"], tail["max_level"]))
                    self.assertTrue(tail.get("enabled", True))
                    self.assertFalse(tail.get("hidden", False))
                    self.assertEqual(packs + owners + ["utility-science-pack", early], tail["prerequisites"])
                    self.assertEqual({"ingredients": [[name, 1] for name in packs + ["utility-science-pack"]],
                                      "count_formula": "1600+200*(L-4)", "time": 30}, tail["unit"])
                    self.assertEqual(baseline[early]["effects"], tail["effects"])
                    self.assertEqual(4, declared[late]["progression"])
                    self.assertEqual(recipes, declared[late]["productivity_recipes"])
                    self.assertEqual("ips-max-level-" + family, declared[late]["cap_setting"])
                    row = baseline[early]
                    self.assertEqual((1, 3), (row["level"], row["max_level"]))
                    self.assertTrue(row.get("enabled", True))
                    self.assertFalse(row.get("hidden", False))
                    self.assertEqual(packs + owners, row["prerequisites"])
                    self.assertEqual({"ingredients": [[name, 1] for name in packs],
                                      "count_formula": "200*2^(L-1)", "time": 30}, row["unit"])
                    self.assertEqual([{"type": "change-recipe-productivity", "recipe": name, "change": 0.02}
                                      for name in recipes], row["effects"])
                    self.assertEqual(recipes, declared[early]["productivity_recipes"])
                    self.assertEqual(3, declared[early]["productivity_ceiling"])
                    self.assertEqual("ips-max-level-" + family, declared[early]["cap_setting"])
                    self.assertTrue(source["recipe"][f"bob-{metal}-plate"]["hidden"])
                    for owner, recipe, ingredient in zip(owners, recipes, (
                            {"name": f"angels-liquid-molten-{metal}", "amount": 40, "type": "fluid"},
                            {"name": f"angels-roll-{metal}", "amount": 1, "type": "item"})):
                        self.assertIn({"type": "unlock-recipe", "recipe": recipe},
                                      source["technology"][owner]["effects"])
                        self.assertEqual([ingredient], source["recipe"][recipe]["ingredients"])
                        self.assertEqual([{"name": f"bob-{metal}-plate", "amount": 4, "type": "item"}],
                                         source["recipe"][recipe]["results"])
                for field, value, formula, direct_tail_formula in (
                        ("cost-base", 310, "310*2^(L-1)", "2480+310*(L-4)"),
                        ("cost-linear-increment", 5, "(200+5*(L-1))*2^(L-1)", "1720+200*(L-4)"),
                        ("cost-growth", 3, "200*3^(L-1)", "5400+200*(L-4)"),
                        ("research-time", 27, None, None), ("effect-per-level", 7, None, None),
                        ("max-level", 2, None, None), ("max-level", 0, None, None)):
                    with self.subTest(profile=case, metal=metal, field=field, value=value):
                        expected = deepcopy(baseline)
                        if formula:
                            expected[early]["unit"]["count_formula"] = formula
                        elif field == "research-time":
                            expected[early]["unit"]["time"] = value
                        elif field == "effect-per-level":
                            for effect in expected[early]["effects"]:
                                effect["change"] = 0.07
                        if formula:
                            expected[late]["unit"]["count_formula"] = direct_tail_formula
                        elif field == "research-time":
                            expected[late]["unit"]["time"] = value
                        elif field == "effect-per-level":
                            for effect in expected[late]["effects"]:
                                effect["change"] = 0.07
                            expected[late]["localised_description"][-1] = "43"
                        elif field == "max-level" and value:
                            expected[late]["localised_description"][-1] = "2"
                        if metal == "tin":
                            narrow = expected["recipe-prod-research_material_tin-bobtech-4"]["unit"]
                            if formula:
                                narrow["count_formula"] = direct_tail_formula
                            elif field == "research-time":
                                narrow["time"] = value
                        if metal == "tin" or case == "base":
                            direct_early = expected[f"recipe-prod-{family}-1"]["unit"]
                            direct_tail = expected[f"recipe-prod-{family}-4"]["unit"]
                            if formula:
                                direct_early["count_formula"], direct_tail["count_formula"] = formula, direct_tail_formula
                            elif field == "research-time":
                                direct_early["time"] = direct_tail["time"] = value
                        # A cap limits future spending at runtime. It cannot truncate a paid identity.
                        changed = self.stage(case, {f"ips-{field}-{family}": value})
                        self.assertEqual(expected, self._rows(changed))
                        self.assertNotIn(family, [entry["family"] for entry in self._material_availability(changed)])

    def assert_inert_material_holder(self, row, level, maximum):
        self.assertEqual((level, maximum), (row["level"], row["max_level"]))
        self.assertIs(row["hidden"], True)
        self.assertIs(row["enabled"], True)
        self.assertIsNot(row.get("visible_when_disabled"), True)
        self.assertFalse(row.get("effects"))
        self.assertFalse(row.get("prerequisites"))

    def test_full_profiles_keep_only_released_direct_ids_inert_and_respect_foreign_custody(self):
        for case, metals in (("base", ("tin", "zinc")), ("space_age", ("tin",))):
            with self.subTest(profile=case):
                baseline = _plain(self.stage(case).globals().emitted)
                identities = {}
                for metal in ("tin", "zinc"):
                    for level, maximum in ((1, 3), (4, "infinite")):
                        identity = f"recipe-prod-research_material_{metal}-{level}"
                        if metal in metals:
                            self.assert_inert_material_holder(baseline[identity], level, maximum)
                            identities[identity] = {
                                "type": "technology", "name": identity, "order": "fixture-foreign-direct",
                                "prerequisites": ["automation-science-pack"],
                                "effects": [{"type": "change-recipe-productivity", "recipe": f"bob-{metal}-plate", "change": 0.03}],
                            }
                        else:
                            self.assertNotIn(identity, baseline)

                raw = deepcopy(self.context["cases"][case]["raw"])
                raw["technology"].update(identities)
                occupied = self.stage(case, raw=raw)
                self.assertEqual({name: row for name, row in baseline.items() if name not in identities},
                                 _plain(occupied.globals().emitted))
                actual = self._rows(occupied)
                for identity, preserved in identities.items():
                    self.assertEqual(preserved, actual[identity])

    def test_inert_direct_plate_disablement_requires_mir_creator_hidden_and_no_effects(self):
        self.stage("base").execute(r'''
          local tin = "recipe-prod-research_material_tin-"
          local zinc = "recipe-prod-research_material_zinc-"
          local identities = {tin .. "1", tin .. "4", zinc .. "1", zinc .. "4"}
          local native, stages = {}, {}
          for index, id in ipairs(identities) do
            local row = assert(emitted[id])
            native[id] = {name=id, valid=true, hidden=row.hidden, enabled=row.enabled,
              level=row.level, max_level=row.max_level == "infinite" and 4294967295 or row.max_level,
              effects=row.effects}
            stages[id] = {name=id, valid=true, prototype=native[id], enabled=true,
              level=row.level, saved_progress=.25}
          end
          -- All three opponents have the correct historical ID. Each
          -- independently removes one fact required for the lifecycle write.
          native[zinc .. "1"].hidden = false
          native[zinc .. "4"].effects = {{type="change-recipe-productivity", recipe="bob-zinc-plate", change=.02}}
          prototypes = {technology=native, get_history=function(kind, name)
            assert(kind == "technology" and native[name])
            return {created=name == tin .. "4" and "fixture-foreign" or "more-infinite-research"}
          end}
          script, storage = {active_mods=mods}, {}
          local unaffected = {name="fixture-previously-disabled", enabled=false, level=1, saved_progress=.125}
          local predisabled = {name=tin .. "1", valid=true, prototype=native[tin .. "1"],
            enabled=false, level=2, saved_progress=.125}
          local player = {index=1, technologies=stages, research_queue={}}
          local parked = {index=2, technologies={[tin .. "1"]=predisabled}, research_queue={unaffected},
            current_research=unaffected, research_progress=.125}
          game = {forces={player, parked}}
          local catalogue = require("runtime.catalogue")
          local lifecycle = require("runtime.lifecycle")
          lifecycle.on_init()
          local rights = assert(storage.mir_caps).owned_disabled
          assert(rights[2] == nil and not predisabled.enabled and predisabled.saved_progress == .125)
          assert(parked.research_queue[1] == unaffected and parked.research_progress == .125)
          for index, id in ipairs(identities) do
            local admitted = index == 1
            assert(catalogue.casting_withheld(id) == admitted)
            assert(stages[id].enabled ~= admitted and stages[id].saved_progress == .25)
            assert(stages[id].level == native[id].level)
            assert(lifecycle.cap_limits(player)[id] == nil)
            local right = rights[1] and rights[1][id]
            assert((right and right.disabled == true or false) == admitted)
          end
        ''')

    def test_direct_plate_return_requires_current_mir_creator_before_restoring_a_positive_right(self):
        self.stage("base").execute(r'''
          local id = "recipe-prod-research_material_zinc-4"
          mods = {base="2.1.23", boblibrary="3.0.1", bobores="3.0.0", bobplates="3.0.2"}
          mods["more-infinite-research"] = require("platform.target").distribution_version
          script = {active_mods=mods}
          local function check(creator, cap, enabled, prior_right, want_enabled, want_limit, want_right)
            package.loaded["runtime.catalogue"] = nil
            package.loaded["runtime.lifecycle"] = nil
            package.loaded["research.catalogue"] = nil
            package.loaded["runtime.configuration"] = nil
            settings.startup["ips-enable-research_material_zinc"] = {value=enabled}
            settings.startup["ips-max-level-research_material_zinc"] = {value=cap}
            local prototype = {name=id, valid=true, hidden=false, enabled=enabled, level=4,
              max_level=4294967295, effects={{type="change-recipe-productivity", recipe="bob-zinc-plate", change=.02}}}
            prototypes = {technology={[id]=prototype}, recipe={["bob-zinc-plate"]={maximum_productivity=3}},
              get_history=function(kind, name)
                assert(kind == "technology" and name == id)
                if creator == "unreadable" then error("no creation history") end
                return creator and {created=creator} or nil
              end}
            local technology = {name=id, valid=true, enabled=false, prototype=prototype, level=5,
              saved_progress=.125, visible_when_disabled=false}
            local force = {index=1, technologies={[id]=technology}, research_queue={}}
            game = {forces={force}}
            storage = {mir_caps={schema=1, owned_disabled={[1]={[id]={disabled=prior_right}}}}}
            local lifecycle = require("runtime.lifecycle")
            local limit = lifecycle.cap_limits(force)[id]
            lifecycle.on_configuration_changed({mod_changes={}})
            local rights = storage.mir_caps and storage.mir_caps.owned_disabled[1]
            local record = rights and rights[id]
            assert(technology.enabled == want_enabled, "restoration changed the wrong force flag: " .. tostring(creator))
            assert(limit == want_limit, "wrong cap authority: " .. tostring(creator))
            assert((record == nil and "none" or record.disabled) == want_right,
              "wrong post-return restoration right: " .. tostring(creator))
            assert(technology.level == 5 and technology.saved_progress == .125 and #force.research_queue == 0)
          end
          check("more-infinite-research", 0, true, true, true, 150, "none")
          check("fixture-foreign", 0, true, true, false, nil, "none")
          check(nil, 0, true, true, false, nil, "none")
          check("unreadable", 0, true, true, false, nil, "none")
          check("more-infinite-research", 4, true, true, false, 4, true)
          check("more-infinite-research", 0, false, true, false, nil, true)
          check("more-infinite-research", 0, true, false, false, 150, "none")
        ''')

    def assert_inert_pair(self, lua, expected_others, metal):
        rows = _plain(lua.globals().emitted)
        for level, maximum in ((1, 3), (4, "infinite")):
            name = f"recipe-prod-research_material_{metal}-casting-{level}"
            if name in rows:
                self.assert_inert_material_holder(rows.pop(name), level, maximum)
            else:
                self.assertIsNotNone(lua.globals().data.raw.technology[name], "lost paid identity")
        self.assertEqual(expected_others, rows)

    def test_zinc_opponents_leave_admitted_tin_and_all_unrelated_research_unchanged(self):
        for case in ("base", "space_age"):
            source = self.context["cases"][case]["raw"]
            expected = _plain(self.stage(case).globals().emitted)
            expected.pop("recipe-prod-research_material_zinc-casting-1")
            expected.pop("recipe-prod-research_material_zinc-casting-4")
            for label, edit in (
                    ("missing roll", lambda r: r["recipe"].pop("angels-plate-zinc-2")),
                    ("changed yield", lambda r: r["recipe"]["angels-plate-zinc"]["results"][0].update(amount=5)),
                    ("same name wrong kind", lambda r: r["recipe"]["angels-plate-zinc"]["ingredients"][0].update(type="item")),
                    ("closed interval", lambda r: r["recipe"]["angels-plate-zinc"]["results"][0].update(
                        shared_probability={"min": 0.25, "max": 0.25})),
                    ("denied module", lambda r: r["recipe"]["angels-plate-zinc"].update(allow_productivity=False)),
                    ("lost headroom", lambda r: r["recipe"]["angels-plate-zinc"].update(maximum_productivity=0)),
                    ("hidden owner", lambda r: r["technology"]["angels-zinc-casting-2"].update(hidden=True)),
                    ("lost unlock", lambda r: r["technology"]["angels-zinc-smelting-1"].update(effects=[])),
                    ("competing grant", lambda r: r["technology"].update(foreign={"effects": [{
                        "type": "change-recipe-productivity", "recipe": "angels-plate-zinc", "change": 0.02}]})),
                    ("other late owner", lambda r: r["technology"].update({"recipe-prod-research_material_zinc-casting-4": {}})),
                    ("return from plate through another item", lambda r: r["recipe"].update({
                        "plate-scrap": {"ingredients": [["bob-zinc-plate", 1]], "results": [["fixture-scrap", 1]]},
                        "scrap-roll": {"ingredients": [["fixture-scrap", 1]], "results": [["angels-roll-zinc", 1]]}}))):
                with self.subTest(profile=case, opponent=label):
                    raw = deepcopy(source)
                    edit(raw)
                    observed = self.stage(case, raw=raw)
                    if label in ("return from plate through another item", "denied module", "lost headroom",
                                 "hidden owner", "lost unlock"):
                        unchanged = _plain(self.stage(case).globals().emitted)
                        self.assert_only_retained(observed, unchanged, "zinc")
                        continue
                    self.assert_inert_pair(observed, expected, "zinc")
                    # An occupied late identity rules out a family-wide omission.
                    missing = {entry["family"] for entry in self._material_availability(observed)}
                    self.assertEqual(label != "other late owner", "research_material_zinc" in missing)

    def test_narrow_runtime_authenticates_zinc_without_admitting_new_spending(self):
        lua = self.stage("space_age", mods=self.narrow_bobtech_mods())
        lua.execute(r'''
          local id = "recipe-prod-research_material_zinc-casting-1"
          local target = require("platform.target")
          local availability = require("presentation.availability")
          local holder = assert(emitted[id])
          local tin_id = "recipe-prod-research_material_tin-1"
          local tin_source = assert(emitted[tin_id])
          script = {active_mods=mods}
          local native = {name=id, valid=true, hidden=holder.hidden, enabled=holder.enabled, level=1,
            max_level=3, effects=holder.effects}
          local native_tin = {name=tin_id, valid=true, hidden=false, enabled=true,
            level=tin_source.level, max_level=tin_source.max_level, effects=tin_source.effects}
          local function check(creator, expected)
            package.loaded["runtime.catalogue"] = nil
            package.loaded["runtime.lifecycle"] = nil
            prototypes = {
              technology={[id]=native, [tin_id]=native_tin},
              recipe={["angels-plate-tin"]={maximum_productivity=3}, ["angels-plate-tin-2"]={maximum_productivity=3}},
              get_history=function(kind, name)
                assert(kind == "technology")
                if name == tin_id then return {created="more-infinite-research"} end
                if name ~= id then return nil end
                if not creator then error("no readable creator") end
                return {created=creator}
              end,
            }
            local catalogue = require("runtime.catalogue")
            local zinc, tin
            for _, row in ipairs(catalogue.declared()) do
              if row.id == id then assert(not zinc); zinc = row end
              if row.id == "recipe-prod-research_material_tin-1" then tin = row end
            end
            assert(tin and not tin.casting_unavailable, "narrow tin acquired a new filter")
            assert((zinc ~= nil) == expected and catalogue.casting_withheld(id) == expected)
            if zinc then
              assert(zinc.casting_unavailable and zinc.progression == 1)
              assert(zinc.retain_unavailable_cap_right and zinc.cancel_queued_when_unavailable)
            end
            local stage = {valid=true, name=id, enabled=true, prototype=native, level=2, saved_progress=.25}
            local force = {index=1, technologies={[id]=stage}, research_queue={}}
            game, storage = {forces={force}}, {}
            local lifecycle = require("runtime.lifecycle")
            assert(lifecycle.cap_limits(force)[id] == nil)
            lifecycle.on_init()
            local rights = storage.mir_caps and storage.mir_caps.owned_disabled[1]
            assert(stage.enabled ~= expected and stage.level == 2 and stage.saved_progress == .25)
            assert((rights and rights[id] and rights[id].disabled == true or false) == expected)
            local function missing()
              return availability.rows(mods, target, force, "zinc", {}, catalogue.casting_withheld)
            end
            local rows = missing()
            assert(#rows == (expected and 1 or 0))
            if expected then
              assert(rows[1].status == "withheld" and rows[1].reason == "not-available-in-bobtech-angel-profile")
              force.technologies["recipe-prod-research_material_zinc-casting-4"] = {valid=true, enabled=true}
              assert(#missing() == 0, "existing later stage must not be described as absent")
              force.technologies["recipe-prod-research_material_zinc-casting-4"] = {valid=false}
              assert(#missing() == 0, "invalid continuation cannot establish absence")
            end
          end
          check("more-infinite-research", true)
          check("bobtech", false)
          check(nil, false)
          -- A late modifier cannot convert a retained identity into a
          -- playable offer, even when it flips the prototype flag.
          assert(native.enabled)
          check("other", false)
          native.hidden = false
          check("more-infinite-research", true)
          native.hidden = true
          native.effects[2].change = .03
          check("more-infinite-research", false)
        ''')

    def test_new_science_gate_only_withholds_the_affected_tail(self):
        pack = "utility-science-pack"
        for case in ("base", "space_age"):
            source = self.context["cases"][case]["raw"]
            normal = _plain(self.stage(case).globals().emitted)
            for kind, change in (("technology", {"enabled": False}), ("technology", {"hidden": True}),
                                 ("recipe", {"hidden": True})):
                with self.subTest(case=case, kind=kind, change=change):
                    raw = deepcopy(source)
                    raw[kind][pack].update(change)
                    after = _plain(self.stage(case, raw=raw).globals().emitted)
                    for metal in ("tin", "zinc"):
                        early, late = (f"recipe-prod-research_material_{metal}-casting-{n}" for n in (1, 4))
                        self.assertEqual(normal[early], after[early])
                        self.assertFalse(after[late]["enabled"])
                        for field in ("effects", "unit", "level", "max_level"):
                            self.assertEqual(normal[late][field], after[late][field])
            # Removing the base technology altogether affects other families
            # too. Check the casting selector in isolation for that case.
            lua = self.stage(case)
            raw = deepcopy(source)
            raw["technology"].pop(pack)
            lua.globals().without_utility = _lua_value(lua, raw)
            lua.execute(r"""
              local function clone(value)
                if type(value) ~= "table" then return value end
                local copy = {}
                for key, item in pairs(value) do copy[key] = clone(item) end
                return copy
              end
              local rows, withheld = require("compatibility.bob_angel_casting").append(
                {}, without_utility, clone, nil, false, mods)
              assert(#rows == 2 and #withheld == 2)
              for _, row in ipairs(rows) do
                assert(not row.unavailable and row.continuation.unavailable_science == "utility-science-pack")
                for _, name in ipairs(row.continuation.prerequisites) do
                  assert(name ~= "utility-science-pack")
                end
              end
            """)

    def test_material_caps_follow_native_effect_precision_and_exact_ceilings(self):
        # Real 2.1 lab runs include exact saturation and either side of
        # the 6.245% boundary. Authored percentages and recipe ceilings
        # are independent settings with different native representations.
        for ceiling, percent, change, useful in (
            (28, 7, .07, 4), (28.01, 7, .07, 5), (14, 2, .02, 7), (25, 6.25, .0625, 4),
            (25, 6.2449, .0624, 5), (25, 6.245, .0625, 4), (25, 6.2451, .0625, 4),
            # These two settings fall on opposite sides of a half step
            # after the published percent-to-ratio conversion. Scaling the
            # original percentage by 100 changes both earned awards.
            (2.54, 1.265, .0127, 2), (2.54, .495, .0049, 6),
            (300, 100001, 1000, 1), (300, 1000000, 1000, 1),
        ):
            with self.subTest(ceiling=ceiling, percent=percent):
                profile = {"schema": 1, "settings": {"mir-prototype-productivity-cap": ceiling}}
                lua = self.stage("base", {
                    "mir-settings-profile-import": json.dumps(profile),
                    "ips-effect-per-level-research_material_tin": percent,
                    "ips-effect-per-level-research_material_zinc": percent,
                    "ips-max-level-research_material_zinc": 2,
                })
                for metal, limit in (("tin", useful), ("zinc", min(2, useful))):
                    name = f"recipe-prod-research_material_{metal}-casting"
                    tail = lua.globals().emitted[name + "-4"]
                    self.assertEqual(str(limit), _plain(tail.localised_description)[-1])
                    self.assertEqual(ceiling / 100, lua.globals().data.raw.recipe[f"angels-plate-{metal}"].maximum_productivity)
                    lua.globals().name, lua.globals().limit, lua.globals().native_change = name, limit, change
                    lua.execute(r'''
                      local early, late = name .. "-1", name .. "-4"
                      local native, stages, recipes = {}, {}, {}
                      for _, id in ipairs({early, late}) do
                        local row = assert(emitted[id])
                        local effects = {}
                        for index, effect in ipairs(row.effects) do
                          assert(math.abs(effect.change - native_change) < 1e-12)
                          effects[index] = {type=effect.type, recipe=effect.recipe, change=native_change}
                          recipes[effect.recipe] = {maximum_productivity=data.raw.recipe[effect.recipe].maximum_productivity}
                        end
                        native[id] = {name=id, valid=true, enabled=true, hidden=false, level=row.level, effects=effects,
                          max_level=id == early and 3 or 4294967295, prerequisites={[early]={}}}
                        stages[id] = {name=id, prototype=native[id], enabled=true, level=id == early and 3 or 5,
                          researched=id == early, valid=true, saved_progress=.125}
                      end
                      script, storage = {active_mods=mods}, {}
                      local force = {index=1, technologies=stages, research_queue={}}
                      game = {forces={force}}
                      prototypes = {technology=native, recipe=recipes, get_history=function()
                        return {created="more-infinite-research"}
                      end}
                      local function control()
                        package.loaded["runtime.catalogue"], package.loaded["runtime.lifecycle"] = nil, nil
                        return require("runtime.lifecycle")
                      end
                      local lifecycle = control()
                      local limits = lifecycle.cap_limits(force)
                      assert(limits[early] == limit and limits[late] == limit)
                      lifecycle.on_init()
                      assert(stages[late].enabled == (limit >= 5) and stages[late].saved_progress == .125)
                      -- An adjacent, genuinely different native effect must not inherit the cap right.
                      native[late].effects[1].change = native_change + .0001
                      assert(control().cap_limits(force)[late] == nil)
                    ''')

    def test_zero_recipe_ceiling_holds_only_current_mir_work(self):
        profile = {"schema": 1, "settings": {"mir-prototype-productivity-cap": 0}}
        lua = self.stage("base", {"mir-settings-profile-import": json.dumps(profile)})
        lua.execute(r'''
          local id = "recipe-prod-research_material_copper_tungsten-4"
          local recipe = "bob-copper-tungsten-alloy"
          assert(data.raw.recipe[recipe].maximum_productivity == 0)
          local row = assert(emitted[id])
          local prototype = {name=id, valid=true, hidden=false, enabled=true, level=4, max_level=4294967295,
            effects=row.effects}
          local creator = "more-infinite-research"
          script = {active_mods=mods}
          local function control(cap)
            prototypes = {technology={[id]=prototype}, recipe={[recipe]={maximum_productivity=cap}},
              get_history=function(kind, name)
                if name == id and creator == "unreadable" then error("creation history unavailable") end
                if name == id then return {created=creator} end
              end}
            package.loaded["runtime.catalogue"], package.loaded["runtime.lifecycle"] = nil, nil
            return require("runtime.lifecycle")
          end
          local function force(index, enabled)
            local tech = {name=id, valid=true, enabled=enabled, prototype=prototype, level=6,
              saved_progress=.125, visible_when_disabled=false}
            return {index=index, technologies={[id]=tech}, research_queue={}}, tech
          end
          local player, paid = force(1, true)
          local other, locked = force(2, false)
          game, storage = {forces={player, other}}, {}
          local original = prototype.effects[1].change
          for _, opponent in ipairs({"foreign", "edited"}) do
            creator = opponent == "foreign" and "other-mod" or "more-infinite-research"
            prototype.effects[1].change = opponent == "edited" and original + .01 or original
            control(0).on_init()
            assert(paid.enabled and not locked.enabled and paid.saved_progress == .125)
            assert(not storage.mir_caps or not storage.mir_caps.owned_disabled[1])
          end
          prototype.effects[1].change = original
          local hold = control(0)
          assert(hold.cap_limits(player)[id] == nil, "zero headroom cannot mean unlimited research")
          hold.on_init()
          local rights = storage.mir_caps.owned_disabled
          assert(not paid.enabled and rights[1][id].disabled and not locked.enabled and not rights[2])
          assert(paid.level == 6 and paid.saved_progress == .125)
          for _, unavailable in ipairs({false, "unreadable"}) do
            creator = unavailable or nil
            control(3).on_configuration_changed({mod_changes={}})
            assert(not paid.enabled and storage.mir_caps.owned_disabled[1][id].disabled)
          end
          creator = "more-infinite-research"
          control(3).on_configuration_changed({mod_changes={}})
          assert(paid.enabled and paid.level == 6 and paid.saved_progress == .125)
          assert(not locked.enabled and locked.level == 6 and locked.saved_progress == .125)
          for _, invalid in ipairs({false, "0", -1, 0/0, math.huge}) do
            local lifecycle = control(invalid)
            assert(not pcall(lifecycle.cap_limits, player), "invalid recipe cap gained spending authority")
            assert(paid.enabled and paid.saved_progress == .125)
          end
          control(0).on_configuration_changed({mod_changes={}})
          assert(not paid.enabled and storage.mir_caps.owned_disabled[1][id].disabled)
          creator = "other-mod"
          control(3).on_configuration_changed({mod_changes={}})
          assert(not paid.enabled and paid.saved_progress == .125, "a foreign return inherited a cap right")

          -- A force setter can immediately clear an active row. MIR must
          -- park the investment before changing that flag, even if the
          -- native queue setter does not move the progress automatically.
          creator, storage = "more-infinite-research", {}
          local active = {name=id, valid=true, prototype=prototype, level=6, saved_progress=0}
          local next_up = {name="other", level=1, saved_progress=.21}
          local later = {name="later", level=7, saved_progress=.31}
          local queued, progress = {active, next_up, active, later, later}, .42
          local enabled = true
          setmetatable(active, {
            __index=function(_, key) if key == "enabled" then return enabled end end,
            __newindex=function(_, key, value)
              assert(key == "enabled" and value == false)
              if queued[1] == active then queued, progress = {}, 0 end
              enabled = value
            end,
          })
          local active_force = setmetatable({index=3, technologies={[id]=active, other=next_up, later=later}}, {
            __index=function(_, key)
              if key == "research_queue" then return queued end
              if key == "current_research" then return queued[1] end
              if key == "research_progress" then return progress end
            end,
            __newindex=function(_, key, value)
              assert(key == "research_queue")
              queued, progress = value, value[1] and value[1].saved_progress or 0
            end,
          })
          game.forces = {active_force}
          control(0).on_init()
          assert(not enabled and active.saved_progress == .42 and active.level == 6)
          assert(queued[1] == next_up and progress == .21 and queued[2] == later and queued[3] == later)
          assert(#queued == 3 and later.saved_progress == .31)
        ''')

    def test_casting_description_uses_the_actual_recipe_limit_and_explicit_cap(self):
        for case in ("base", "space_age"):
            for cap, expected in ((0, 25), (7, 7), (40, 25)):
                with self.subTest(case=case, cap=cap):
                    options = {"mir-prototype-productivity-cap": "percent-50"}
                    options.update({f"ips-max-level-research_material_{metal}": cap for metal in ("tin", "zinc")})
                    lua = self.stage(case, options)
                    for metal in ("tin", "zinc"):
                        row = lua.globals().emitted[f"recipe-prod-research_material_{metal}-casting-4"]
                        self.assertEqual(.5, lua.globals().data.raw.recipe[f"angels-plate-{metal}"].maximum_productivity)
                        self.assertEqual("infinite", row.max_level)
                        self.assertEqual(str(expected), _plain(row.localised_description)[-1])

    def test_casting_description_omits_precision_dependent_limit(self):
        for ceiling, maximum, expected in (
            (8.001, 0, None), (8.006, 0, "5"), (8.001, 4, "4"),
        ):
            with self.subTest(ceiling=ceiling, maximum=maximum):
                profile = {"schema": 1, "settings": {"mir-prototype-productivity-cap": ceiling}}
                options = {"mir-settings-profile-import": json.dumps(profile)}
                options.update({f"ips-max-level-research_material_{metal}": maximum for metal in ("tin", "zinc")})
                lua = self.stage("base", options)
                for metal in ("tin", "zinc"):
                    tail = lua.globals().emitted[f"recipe-prod-research_material_{metal}-casting-4"]
                    description = _plain(tail.localised_description)
                    if expected is None:
                        self.assertEqual(["technology-description.more-infinite-research.recipe_productivity"], description)
                    else:
                        self.assertEqual(expected, description[-1])

    def test_infinite_casting_requires_exact_tail_custody_and_consumes_settings(self):
        for case, narrow in (("base", False), ("space_age", False), ("space_age", True)):
            cases = [(0, 43, 3), (2, 2, 3), (10, 10, 3), (44, 43, 3), (0, 8, .5)]
            if narrow:
                # Narrow BobTech has always used the final named recipe
                # limits, including the player's larger prototype override.
                cases.append((0, 72, 5))
            for cap, limit, ceiling in cases:
                with self.subTest(profile=case, limit=cap, narrow=narrow, ceiling=ceiling):
                    options = {"ips-effect-per-level-research_material_tin": 7,
                               "ips-max-level-research_material_tin": cap}
                    if ceiling != 3:
                        options["mir-prototype-productivity-cap"] = f"percent-{int(ceiling * 100)}"
                    lua = self.stage(case, options, mods=self.narrow_bobtech_mods() if narrow else None)
                    lua.globals().narrow = narrow
                    for name in ("angels-plate-tin", "angels-plate-tin-2"):
                        self.assertEqual(ceiling, lua.globals().data.raw.recipe[name].maximum_productivity or 3)
                    lua.globals().expected_limit = limit
                    lua.execute(r'''
                      local early = narrow and "recipe-prod-research_material_tin-1"
                        or "recipe-prod-research_material_tin-casting-1"
                      local late = narrow and "recipe-prod-research_material_tin-bobtech-4"
                        or "recipe-prod-research_material_tin-casting-4"
                      local native, stages = {}, {}
                      for _, id in ipairs({early, late}) do
                        local row = assert(emitted[id])
                        native[id] = {valid=true, name=id, enabled=true, hidden=false, level=row.level,
                          max_level=id == late and 4294967295 or 3, effects=row.effects, prerequisites={[early]={}}}
                        stages[id] = {valid=true, name=id, enabled=true, prototype=native[id],
                          level=id == late and 4 or 3, researched=id == early}
                      end
                      script = {active_mods=mods}
                      local force = {index=1, technologies=stages}
                      local creator = "more-infinite-research"
                      local recipes = {}
                      for _, name in ipairs({"angels-plate-tin", "angels-plate-tin-2"}) do
                        recipes[name] = {maximum_productivity=data.raw.recipe[name].maximum_productivity or 3}
                      end
                      prototypes = {technology=native, recipe=recipes, get_history=function(kind, name)
                        return {created=name == late and creator or "more-infinite-research"}
                      end}
                      local function check(available)
                        package.loaded["runtime.catalogue"], package.loaded["runtime.lifecycle"] = nil, nil
                        local limits = require("runtime.lifecycle").cap_limits(force)
                        assert(limits[early] == expected_limit)
                        assert(limits[late] == (available and expected_limit or nil), "incorrect tail cap authority")
                      end
                      check(true)
                      creator = "foreign"
                      check(false)
                      creator, native[late].max_level = "more-infinite-research", 5
                      check(false)
                      native[late].max_level, native[late].prerequisites = 4294967295, {}
                      check(false)
                      native[late].prerequisites, native[late].effects[1].change = {[early]={}}, .02
                      check(false)
                    ''')

    def test_runtime_catalogue_checks_final_tin_custody_before_admitting_cap_authority(self):
        lua = self.stage("base", {"ips-max-level-research_material_tin": 2})
        lua.execute(r'''
          local id = "recipe-prod-research_material_tin-casting-1"
          local emitted_tin = assert(emitted[id])
          script = {active_mods=mods}
          local function read(technology, creator, cap)
            package.loaded["runtime.catalogue"] = nil
            package.loaded["runtime.lifecycle"] = nil
            local reads = 0
            prototypes = {
              technology={[id]=technology},
              recipe={["angels-plate-tin"]={maximum_productivity=3},
                ["angels-plate-tin-2"]={maximum_productivity=cap or 3}},
              get_history=function(kind, name)
                assert(kind == "technology" and name == id)
                reads = reads + 1
                if creator == "unreadable" then error("missing creation history") end
                return {created=creator, changed={"more-infinite-research"}}
              end
            }
            local rows = require("runtime.catalogue").declared()
            local tin, copper
            for _, row in ipairs(rows) do
              if row.id == id then tin = row end
              if row.id == "recipe-prod-research_material_copper_tungsten-1" then copper = row end
            end
            assert(copper ~= nil, "optional tin admission changed copper-tungsten")
            local force = {index=1, technologies={[id]={name=id, prototype=technology}}}
            local limits = require("runtime.lifecycle").cap_limits(force)
            local expected = tin and technology.enabled and not tin.casting_unavailable and 2 or nil
            assert(limits[id] == expected, "incorrect cap authority for final native tin")
            return tin, reads
          end
          assert(read(nil, "more-infinite-research") == nil)
          local native = {
            name=id, valid=true, hidden=false, enabled=true, level=emitted_tin.level,
            max_level=emitted_tin.max_level, effects=emitted_tin.effects,
          }
          assert(read(native, "bobtech") == nil, "an exact foreign collision acquired MIR authority")
          assert(read(native, "unreadable") == nil)
          for _, cap in ipairs({0, 5, math.huge}) do
            local retained = read(native, "more-infinite-research", cap)
            assert(retained and retained.casting_unavailable, "unsafe recipe lost custody or retained spending authority")
          end
          local tin, reads = read(native, "more-infinite-research")
          assert(reads == 1 and tin and tin.ownership_kind == "authored_generated"
            and tin.cap_setting == "ips-max-level-research_material_tin"
            and tin.productivity_recipes[1] == "angels-plate-tin"
            and tin.productivity_recipes[2] == "angels-plate-tin-2")
          native.enabled = false
          assert(read(native, "more-infinite-research") ~= nil, "disabled MIR stage lost its catalogue identity")
          native.max_level = 4
          assert(read(native, "more-infinite-research") == nil, "changed finite frontier acquired cap authority")
          native.max_level, native.hidden, native.enabled = 3, true, true
          assert(read(native, "more-infinite-research") == nil, "hidden final stage acquired cap authority")
          native.hidden = false
          native.effects = {{type="change-recipe-productivity",recipe="angels-plate-tin",change=0.02}}
          assert(read(native, "more-infinite-research") == nil, "partial final vector acquired cap authority")
          native.effects[2] = {type="change-recipe-productivity",recipe="angels-plate-tin-2",change=0.03}
          assert(read(native, "more-infinite-research") == nil, "rebalanced final effect acquired cap authority")
        ''')

    def test_casting_observation_failure_preserves_paid_work_and_existing_rights(self):
        cases = (
            ("tin", "early-history"), ("zinc", "early-prototype"),
            ("tin", "late-history"), ("zinc", "late-prototype"),
            ("tin", "missing-history"), ("zinc", "missing-prototypes"),
            ("tin", "missing-recipes"), ("zinc", "recipe-lookup"),
        )
        for metal, fault in cases:
            with self.subTest(metal=metal, fault=fault):
                lua = self.stage("base")
                lua.globals().metal, lua.globals().observation_fault = metal, fault
                lua.execute(r'''
                  local family = "research_material_" .. metal
                  local early, late = "recipe-prod-" .. family .. "-casting-1", "recipe-prod-" .. family .. "-casting-4"
                  local native = {}
                  for _, id in ipairs({early, late}) do
                    local row = assert(emitted[id])
                    native[id] = {valid=true, name=id, hidden=false, enabled=true, level=row.level,
                      max_level=id == late and 4294967295 or 3, effects=row.effects}
                  end
                  native[late].prerequisites = {[early]=native[early]}
                  script = {active_mods=mods}
                  local function control(ceiling, fault)
                    local failed = fault and (fault:find("^early") and early or late)
                    local technologies = setmetatable({}, {__index=function(_, name)
                      if name == failed and fault:find("prototype$") then error("prototype read unavailable") end
                      return native[name]
                    end})
                    local function history(kind, id)
                      assert(kind == "technology" and native[id])
                      if id == failed and fault:find("history$") then error("history read unavailable") end
                      return {created="more-infinite-research"}
                    end
                    local recipes = {["angels-plate-" .. metal]={maximum_productivity=ceiling},
                      ["angels-plate-" .. metal .. "-2"]={maximum_productivity=ceiling}}
                    if fault == "recipe-lookup" then
                      recipes = setmetatable({}, {__index=function() error("recipe read unavailable") end})
                    end
                    prototypes = {}
                    if fault ~= "missing-recipes" then prototypes.recipe = recipes end
                    if fault ~= "missing-prototypes" then prototypes.technology = technologies end
                    if fault ~= "missing-history" then prototypes.get_history = history end
                    package.loaded["runtime.catalogue"], package.loaded["runtime.lifecycle"] = nil, nil
                    return require("runtime.lifecycle"), require("runtime.catalogue")
                  end

                  local parked = {name=late, level=5, enabled=true, prototype=native[late], saved_progress=.17}
                  local parked_force = {index=1, technologies={[late]=parked}, research_queue={}}
                  game, storage = {forces={parked_force}}, {}
                  control(.08).on_init()
                  local right = assert(storage.mir_caps.owned_disabled[1][late])
                  assert(right.disabled and not parked.enabled and parked.saved_progress == .17)

                  local paid = {name=late, level=5, enabled=true, prototype=native[late], saved_progress=0}
                  local next_up = {name="unrelated", level=2, enabled=true, saved_progress=.21}
                  local queue = {paid,next_up,paid}
                  local player = setmetatable({index=2, technologies={[late]=paid, unrelated=next_up},
                    current_research=paid, research_progress=.42}, {
                    __index=function(_, key) if key == "research_queue" then return queue end end,
                    __newindex=function(_, key) error("unobserved casting changed " .. key) end,
                  })
                  paid.force, parked.force = player, parked_force
                  game.forces[2] = player
                  local lifecycle, catalogue = control(3, observation_fault)
                  lifecycle.on_configuration_changed({})
                  lifecycle.on_research_started({research=parked})
                  lifecycle.on_research_started({research=paid})
                  local ledger = assert(storage.mir_caps, "unreadable casting erased the current cap ledger").owned_disabled
                  assert(ledger[1][late] == right and not ledger[2])
                  assert(not parked.enabled and parked.saved_progress == .17 and parked.level == 5)
                  assert(paid.enabled and paid.saved_progress == 0 and paid.level == 5)
                  assert(player.current_research == paid and player.research_progress == .42)
                  assert(player.research_queue == queue and queue[2] == next_up and next_up.saved_progress == .21)
                  assert(lifecycle.cap_limits(player)[late] == nil and not catalogue.casting_withheld(late))
                  for _, row in ipairs(catalogue.declared()) do assert(row.id ~= late) end
                  local retained
                  for _, row in ipairs(catalogue.declared(true)) do
                    if row.id == late then
                      assert(not retained and row.authored_prototype_unobserved and row.legacy_history_excluded)
                      retained = row
                    end
                  end
                  assert(retained)

                  lifecycle = control(3)
                  assert(lifecycle.cap_limits(player)[late] == 150)
                  lifecycle.on_configuration_changed({})
                  assert(parked.enabled and parked.saved_progress == .17 and not storage.mir_caps)
                  assert(paid.enabled and player.research_queue == queue and player.research_progress == .42)
                ''')

    def test_captured_material_return_adverse_is_distinct_from_a_productive_route(self):
        # This contract asks only if an input can be reached in the existing
        # conservative return check. It does not establish quantitative gain.
        for profile in ("base", "space_age"):
            with self.subTest(profile=profile):
                lua = self.stage(profile)
                result = _plain(lua.execute(r'''
                  local returns = require("compatibility.material_returns")
                  local index = returns.prepare(data.raw)
                  local result = {}
                  for _, id in ipairs({"angels-plate-tin", "angels-plate-tin-2",
                                      "angels-plate-zinc", "angels-plate-zinc-2"}) do
                    local row = data.raw.recipe[id]
                    result[#result+1] = returns.find_return(data.raw, row.results, row.ingredients, index, id) or false
                  end
                  return result
                '''))
                if profile == "base":
                    self.assertEqual([False, False, False, False], result)
                else:
                    self.assertEqual([
                        "angels-plate-tin returns to fluid:angels-liquid-molten-tin",
                        "angels-plate-tin-2 returns to item:angels-roll-tin",
                        "angels-plate-zinc returns to fluid:angels-liquid-molten-zinc",
                        "angels-plate-zinc-2 returns to item:angels-roll-zinc",
                    ], result)
                    # The ordinary graph is conservative. The selected adapter
                    # independently distinguishes bounded material recovery.
                    self.assertIn("recipe-prod-research_material_tin-casting-1", sorted(lua.globals().emitted.keys()))
                    self.assertNotIn("research_material_tin",
                                     [row["family"] for row in self._material_availability(lua)])

    def test_casting_stock_requires_metal_even_with_co_products_and_fuel_recovery(self):
        for case in ("base", "space_age"):
            reference = deepcopy(self.context["cases"][case]["raw"])
            # The compact capture omitted native burnt results. These actual
            # 2.1.23 links connect spent cells to water, slag and ore refining.
            for fuel, energy in (("thorium", "15GJ"), ("deuterium", "80GJ")):
                reference["item"][f"angels-{fuel}-fuel-cell"].update(
                    fuel_value=energy, burnt_result=f"angels-depleted-{fuel}-fuel-cell")
            lua = self.stage(case, raw=reference)
            ordinary = _plain(lua.globals().emitted)
            self.assertTrue(lua.execute("""
              local recipe=data.raw.recipe["angels-plate-zinc-2"]
              return require("compatibility.material_returns").find_return(
                data.raw,recipe.results,recipe.ingredients) ~= nil
            """))
            for metal in ("tin", "zinc"):
                row = ordinary[f"recipe-prod-research_material_{metal}-casting-1"]
                self.assertTrue(row.get("enabled", True))
                self.assertFalse(row.get("hidden", False))
            for label, metal, edit in (
                    ("mixed return to sorting", "tin", lambda r: r["recipe"].update({"melt": {
                        "ingredients": [["bob-tin-plate", 1], {"type": "fluid", "name": "water", "amount": 10}],
                        "results": [["angels-ore3-crushed", 2], ["angels-ore6-crushed", 2]]}})),
                    ("mixed return to sorting", "zinc", lambda r: r["recipe"].update({"refine": {
                        "ingredients": [["bob-zinc-plate", 1], {"type": "fluid", "name": "water", "amount": 10}],
                        "results": [["angels-ore2-chunk", 2], ["angels-ore6-chunk", 2]]}})),
                    ("renamed input", "tin", lambda r: r["recipe"]["angels-ore3-chunk"].update(
                        ingredients=[["bob-tin-plate", 1], ["iron-plate", 1]])),
                    ("upstream shortcut", "zinc", lambda r: r["recipe"].update({
                        "leach": {"ingredients": [["bob-zinc-plate", 1]], "results": [["leachate", 2]]},
                        "refine": {"ingredients": [["leachate", 2]], "results": [["angels-ore2-pure", 8]]}})),
                    ("new source of ore", "tin", lambda r: r["recipe"].update({"new": {
                        "ingredients": [["bob-tin-plate", 2]], "results": [["bob-tin-ore", 4]]}})),
                    ("sorting returned its input", "tin", lambda r: r["recipe"]["angels-ore6-crushed-processing"].update(
                        allow_productivity=False, results=[["bob-tin-ore", 2], ["angels-ore6-crushed", 4]])),
                    ("supplier returned raw ore", "tin", lambda r: r["recipe"]["angels-ore3-crushed"][
                        "results"].append(["angels-ore3", 2])),
                    ("new metal at another sorter", "zinc", lambda r: r["recipe"]["angels-ore3-chunk-processing"][
                        "results"].append(["bob-zinc-ore", 1])),
                    ("mixed sorter lost a feed", "tin", lambda r: r["recipe"]["angels-ore-crushed-mix4-processing"].update(
                        ingredients=[["angels-ore6-crushed", 4]])),
                    ("wrong feed", "tin", lambda r: r["recipe"]["angels-ore6-crushed-processing"].update(
                        ingredients=[["bob-tin-plate", 4]])),
                    ("duplicate product", "zinc", lambda r: r["recipe"]["angels-roll-zinc-2"]["results"].append(
                        {"type": "item", "name": "angels-roll-zinc", "amount": 1})),
                    ("unexcluded glass catalyst", "tin", lambda r: r["recipe"]["angels-plate-glass-3"]["results"][1].update(
                        ignored_by_productivity=0)),
                    ("barrel shortcut", "zinc", lambda r: r["recipe"].update({"drain": {
                        "ingredients": [["angels-liquid-coolant-barrel", 1]], "results": [["angels-ingot-zinc", 1]]}})),
                    ("fractional excess", "tin", lambda r: r["recipe"]["angels-ingot-tin-3"]["results"][0].update(
                        extra_count_fraction=0.1)),
                    ("native spent item", "zinc", lambda r: r["item"]["angels-thorium-fuel-cell"].update(
                        burnt_result="angels-roll-zinc")),
                    ("direct fluid return", "tin", lambda r: r["recipe"].update({"unlisted": {
                        "ingredients": [{"type": "item", "name": "bob-tin-plate", "amount": 4}],
                        "results": [{"type": "fluid", "name": "angels-liquid-molten-tin", "amount": 40}]}}))):
                with self.subTest(case=case, opponent=label):
                    raw = deepcopy(reference)
                    edit(raw)
                    changed = self.stage(case, raw=raw)
                    # Both metals use ore 6. A new uncharged source there
                    # affects both. A change confined to ore 2 or 3 does not.
                    affected = ("tin", "zinc") if label == "mixed return to sorting" else (metal,)
                    self.assert_only_retained(changed, ordinary, *affected)

    def assert_only_retained(self, changed, ordinary, *metals):
        observed = _plain(changed.globals().emitted)
        expected = deepcopy(ordinary)
        for metal in metals:
            for level in (1, 4):
                name = f"recipe-prod-research_material_{metal}-casting-{level}"
                retained = observed[name]
                self.assertTrue(retained["hidden"])
                self.assertFalse(retained["enabled"])
                self.assertIn("material_process_unavailable", str(retained["localised_description"]))
                expected[name].update(hidden=True, enabled=False, localised_description=retained["localised_description"])
        self.assertEqual(expected, observed)

    def test_space_age_alt_origin_and_late_overrides_do_not_invalidate_the_casting_bound(self):
        reference = deepcopy(self.context["cases"]["space_age"]["raw"])
        ordinary = _plain(self.stage("space_age").globals().emitted)
        reference["recipe"]["new-tin-widget"] = {
            "ingredients": [["bob-tin-plate", 1]], "results": [["widget", 1]]}
        reference["recipe"]["widget-recycling"] = {
            "ingredients": [["widget", 1]], "results": [{"type": "item", "name": "widget",
                                                        "amount": 1, "independent_probability": 0.25}]}
        self.assertEqual(ordinary, _plain(self.stage("space_age", raw=reference).globals().emitted))
        reference["recipe"]["additional-battery"] = {
            "ingredients": [["bob-zinc-plate", 1]], "results": [["bob-battery-2", 5]]}
        self.assert_only_retained(self.stage("space_age", raw=reference), ordinary, "zinc")
        for override in ({"mir-prototype-productivity-cap": "percent-500"}, {"mir-unrestricted-modules": True}):
            with self.subTest(override=override):
                lua = self.stage("space_age", override)
                if "mir-prototype-productivity-cap" in override:
                    self.assertEqual(5, lua.globals().data.raw.recipe["angels-plate-zinc"].maximum_productivity)
                for metal in ("tin", "zinc"):
                    row = lua.globals().emitted[f"recipe-prod-research_material_{metal}-casting-1"]
                    self.assertTrue(row.hidden)
                    self.assertFalse(row.enabled)
                    self.assertEqual(ordinary[row.name]["effects"], _plain(row.effects))

    def test_tin_withholds_failed_recipe_admission_and_foreign_owner_before_publication(self):
        family = "research_material_tin"
        early_id, late_id = (f"recipe-prod-{family}-casting-{level}" for level in (1, 4))
        source = self.context["cases"]["base"]["raw"]
        baseline = _plain(self.stage("base").globals().emitted)
        self.assertTrue(early_id in baseline, "the adverse cases must exercise an otherwise admitted stage")
        unchanged = {name: row for name, row in baseline.items() if name not in (early_id, late_id)}

        def effect_owner(raw, identity):
            raw["technology"][identity] = {
                "type": "technology", "name": identity, "prerequisites": ["automation-science-pack"],
                "effects": [{"type": "change-recipe-productivity", "recipe": "angels-plate-tin-2", "change": 0.02}],
            }

        def return_route(raw):
            raw["recipe"]["fixture-tin-rolling-return"] = {
                "ingredients": [{"type": "item", "name": "bob-tin-plate", "amount": 4}],
                "results": [{"type": "item", "name": "angels-roll-tin", "amount": 1}],
            }

        cases = {
            "hidden second source": lambda raw: raw["recipe"]["angels-plate-tin-2"].update(hidden=True),
            "missing first source": lambda raw: raw["recipe"].pop("angels-plate-tin"),
            "permission denied": lambda raw: raw["recipe"]["angels-plate-tin"].update(allow_productivity=False),
            "excluded output": lambda raw: raw["recipe"]["angels-plate-tin"]["results"][0].update(ignored_by_stats=4),
            "wrong product": lambda raw: raw["recipe"]["angels-plate-tin"]["results"][0].update(name="bob-zinc-plate"),
            "hidden named owner": lambda raw: raw["technology"]["angels-tin-casting-2"].update(hidden=True),
            "missing named unlock": lambda raw: raw["technology"]["angels-tin-casting-2"]["effects"].pop(),
            "foreign productivity technology": lambda raw: effect_owner(raw, "fixture-tin-productivity"),
            "foreigner at exact early identity": lambda raw: effect_owner(raw, early_id),
            "foreigner at exact late identity": lambda raw: effect_owner(raw, late_id),
            "reachable recipe return": return_route,
        }
        for name, mutate in cases.items():
            with self.subTest(opponent=name):
                raw = deepcopy(source)
                mutate(raw)
                lua = self.stage("base", raw=raw)
                if name in ("reachable recipe return", "hidden second source", "permission denied",
                            "hidden named owner", "missing named unlock"):
                    self.assert_only_retained(lua, baseline, "tin")
                    continue
                self.assert_inert_pair(lua, unchanged, "tin")
                if early_id in raw["technology"]:
                    self.assertEqual(raw["technology"][early_id], self._rows(lua)[early_id])
        raw = deepcopy(source)
        cases["missing first source"](raw)
        off = self.stage("base", {f"ips-enable-{family}": False}, raw=raw)
        self.assert_inert_pair(off, unchanged, "tin")
        self.assertNotIn(family, [entry["family"] for entry in self._material_availability(off)])

    def test_base_copper_tungsten_projects_each_setting_without_changing_unrelated_research(self):
        family = "research_material_copper_tungsten"
        early_id, late_id = (f"recipe-prod-{family}-{level}" for level in (1, 4))
        baseline = _plain(self.stage("base").globals().emitted)
        for prefix, value in zip(MATERIAL_SETTING_PREFIXES, (False, 250, 3, 3, 2, 45, 25), strict=True):
            with self.subTest(setting=prefix):
                lua = self.stage("base", {prefix + family: value})
                actual = _plain(lua.globals().emitted)
                expected = deepcopy(baseline)
                early, late = expected[early_id], expected[late_id]
                if prefix == "ips-enable-":
                    early["enabled"] = late["enabled"] = False
                elif prefix == "ips-cost-base-":
                    early["unit"]["count_formula"] = "250*2^(L-1)"
                    late["unit"]["count_formula"] = "2000+250*(L-4)"
                elif prefix == "ips-cost-linear-increment-":
                    early["unit"]["count_formula"] = "(200+3*(L-1))*2^(L-1)"
                    late["unit"]["count_formula"] = "1672+200*(L-4)"
                elif prefix == "ips-cost-growth-":
                    early["unit"]["count_formula"] = "200*3^(L-1)"
                    late["unit"]["count_formula"] = "5400+200*(L-4)"
                elif prefix == "ips-max-level-":
                    late["localised_description"][-1] = "2"
                elif prefix == "ips-research-time-":
                    early["unit"]["time"] = late["unit"]["time"] = 45
                elif prefix == "ips-effect-per-level-":
                    early["effects"][0]["change"] = late["effects"][0]["change"] = 0.25
                    late["localised_description"][-1] = "12"
                self.assertEqual(expected, actual)
                self.assertNotIn(family, [row["family"] for row in self._material_availability(lua)])

    def test_carbon_keeps_published_products_when_angel_repurposes_the_recipe(self):
        raw = self.context["cases"]["space_age"]["raw"]
        self.assertEqual([{"type": "item", "name": "angels-solid-carbon", "amount": 2}],
                         raw["recipe"]["carbon"]["results"])
        self.assertFalse(raw["recipe"]["carbon"]["allow_productivity"])
        row = self._rows(self.stage("space_age"))["recipe-prod-research_carbon-1"]
        # Exact B6 q010 effect vector, independently retained in A8935196ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€šÃ‚Â¦C3C1.
        self.assertEqual([
            {"type": "change-recipe-productivity", "recipe": "burnt-spoilage", "change": 0.05},
            {"type": "change-recipe-productivity", "recipe": "coal-synthesis", "change": 0.02},
        ], row["effects"])

    def test_configured_and_disabled_streams_preserve_named_boundaries(self):
        base_default = self._rows(self.stage("base"))
        base_configured = self._rows(self.stage("base", {
            "ips-cost-base-research_breeding": 250,
            "ips-cost-growth-research_breeding": 3,
            "ips-research-time-research_breeding": 45,
            "ips-effect-per-level-research_breeding": 25,
        }))
        breeding = base_configured["recipe-prod-research_breeding-1"]
        self.assertEqual("250*3^(L-1)", breeding["unit"]["count_formula"])
        self.assertEqual(45, breeding["unit"]["time"])
        self.assertEqual(
            [row["recipe"] for row in base_default["recipe-prod-research_breeding-1"]["effects"]],
            [row["recipe"] for row in breeding["effects"]],
        )
        self.assertEqual([0.25] * 9, [row["change"] for row in breeding["effects"]])
        base_disabled = self._rows(self.stage("base", {"ips-enable-research_breeding": False}))
        self.assertFalse(base_disabled["recipe-prod-research_breeding-1"]["enabled"])
        self.assertEqual(base_default["recipe-prod-research_breeding-1"]["effects"],
                         base_disabled["recipe-prod-research_breeding-1"]["effects"])

        space_default = self._rows(self.stage("space_age"))
        space_configured = self._rows(self.stage("space_age", {
            "ips-cost-base-research_steel": 250,
            "ips-cost-linear-increment-research_steel": 3,
            "ips-cost-growth-research_steel": 1.5,
            "ips-research-time-research_steel": 45,
            "ips-effect-per-level-research_steel": 25,
        }))
        steel = space_configured["steel-plate-productivity"]
        self.assertEqual("(250+3*(L-1))*1.5^(L-1)", steel["unit"]["count_formula"])
        self.assertEqual(45, steel["unit"]["time"])
        self.assertEqual(
            ["steel-plate", "casting-steel", "angels-plate-steel", "angels-plate-steel-2"],
            [effect["recipe"] for effect in steel["effects"]],
        )
        self.assertEqual([0.25] * 4, [effect["change"] for effect in steel["effects"]])
        space_disabled = self._rows(self.stage("space_age", {"ips-enable-research_steel": False}))
        disabled_effects = space_disabled["steel-plate-productivity"]["effects"]
        self.assertEqual(space_default["steel-plate-productivity"]["effects"][:2], disabled_effects)
        self.assertEqual(["steel-plate", "casting-steel"], [effect["recipe"] for effect in disabled_effects])

    def test_named_route_owner_and_science_drift_refuse_before_technology_publication(self):
        scenarios = (
            ("base", lambda raw: raw["recipe"].pop("bob-copper-tungsten-alloy"), "bob-copper-tungsten-alloy"),
            ("base", lambda raw: raw["technology"]["bob-advanced-logistic-science-pack"]["effects"].clear(),
             "Bob advanced science route"),
            ("space_age", lambda raw: raw["technology"]["steel-plate-productivity"]["effects"].pop(0),
             "steel-plate-productivity existing effect"),
            ("space_age", lambda raw: raw["technology"]["steel-plate-productivity"]["effects"].append(
                deepcopy(raw["technology"]["steel-plate-productivity"]["effects"][0])),
             "steel-plate-productivity existing effect"),
            ("space_age", lambda raw: raw["technology"]["steel-plate-productivity"]["effects"].append(
                {"type": "change-recipe-productivity", "recipe": "angels-plate-steel", "change": 0.2}),
             "steel-plate-productivity existing effect"),
        )
        for case, mutate, expected in scenarios:
            with self.subTest(case=case, expected=expected):
                raw = deepcopy(self.context["cases"][case]["raw"])
                mutate(raw)
                lua = self.stage(case, raw=raw, expect_failure=True)
                self.assertIn(expected, str(lua.globals().message))
                self.assertEqual(0, lua.globals().technology_publications)

    def extended_angels_inputs(self, case):
        # Independent Extended Angels 0.7.0 source, e532acf7d3460410b4e90b150e27e42bbf2df5b8:
        # prototypes/recipes/smelting.lua:207-289 and technology/smelting.lua:34-129.
        # OV.disable_recipe retains the old prototypes, hides/disables them, and
        # removes their unlocks when Angel's executes its deferred overrides.
        raw = deepcopy(self.context["cases"][case]["raw"])
        mods = deepcopy(self.context["cases"][case]["selection"])
        mods["extendedangels"] = "0.7.0"
        for old, recipe, owner, powder, amount, seconds in (
            ("tungsten-carbide", "angels-plate-tungsten-carbide", "angels-tungsten-carbide-smelting-1",
             "angels-powder-tungsten-carbide", 12, 4),
            ("bob-copper-tungsten-alloy", "angels-molten-copper-tungsten-smelting-1",
             "angels-copper-tungsten-smelting-1", "angels-powder-copper-tungsten", 4, 8),
        ):
            raw["recipe"][old].update(enabled=False, hidden=True, localised_name=["item-name.angels-void"])
            for technology in raw["technology"].values():
                if "effects" in technology:
                    technology["effects"] = [effect for effect in technology["effects"]
                                             if effect.get("type") != "unlock-recipe" or effect.get("recipe") != old]
            raw["item"][powder] = {"type": "item", "name": powder, "stack_size": 200}
            raw["recipe"][recipe] = {
                "type": "recipe", "name": recipe, "categories": ["angels-sintering"],
                "enabled": False, "allow_productivity": True, "auto_recycle": False, "energy_required": seconds,
                "ingredients": [{"type": "item", "name": powder, "amount": amount}],
                "results": [{"type": "item", "name": old, "amount": amount}],
            }
            raw["technology"][owner] = {
                "type": "technology", "name": owner, "prerequisites": ["angels-tungsten-smelting-1"],
                "effects": [{"type": "unlock-recipe", "recipe": owner}, {"type": "unlock-recipe", "recipe": recipe}],
                "unit": {"count": 75, "time": 30, "ingredients": [
                    ["automation-science-pack", 1], ["logistic-science-pack", 1],
                    ["chemical-science-pack", 1], ["production-science-pack", 1]]},
            }
        raw["technology"]["angels-copper-tungsten-smelting-1"]["prerequisites"].extend(
            ["angels-copper-casting-2", "angels-copper-smelting-2"])
        return raw, mods

    def test_extended_angels_replacement_routes_reach_research_and_runtime_material_rows(self):
        for case in ("base", "space_age"):
            with self.subTest(case=case):
                raw, mods = self.extended_angels_inputs(case)
                lua = self.stage(case, raw=raw, mods=mods)
                rows, final = self._rows(lua), _plain(lua.globals().data.raw)
                tungsten = deepcopy(self._expected(case)["recipe-prod-research_tungsten-1"])
                tungsten["effects"][1]["recipe"] = "angels-plate-tungsten-carbide"
                self.assertEqual(_contract(tungsten), _contract(rows[tungsten["name"]]))
                for old in ("tungsten-carbide", "bob-copper-tungsten-alloy"):
                    self.assertEqual(raw["recipe"][old], final["recipe"][old])
                for owner in ("angels-tungsten-carbide-smelting-1", "angels-copper-tungsten-smelting-1"):
                    self.assertEqual(raw["technology"][owner], final["technology"][owner])
                if case == "base":
                    declarations = {row["id"]: row for row in _plain(lua.globals().declared_runtime)}
                    for level in (1, 4):
                        name = f"recipe-prod-research_material_copper_tungsten-{level}"
                        expected = deepcopy(self._expected(case)[name])
                        expected["effects"][0]["recipe"] = "angels-molten-copper-tungsten-smelting-1"
                        # The provider's new unlock owner can be unresearched
                        # when an invested ordinary Bob/Angel save is upgraded.
                        # Both research stages retain their authored access.
                        self.assertEqual(_contract(expected), _contract(rows[name]))
                        self.assertEqual(["angels-molten-copper-tungsten-smelting-1"],
                                         declarations[name]["productivity_recipes"])
                else:
                    self.assertNotIn("recipe-prod-research_material_copper_tungsten-1", rows)

    def test_extended_angels_requires_its_named_replacements_before_publication(self):
        for name, owner in (("angels-plate-tungsten-carbide", "angels-tungsten-carbide-smelting-1"),
                            ("angels-molten-copper-tungsten-smelting-1", "angels-copper-tungsten-smelting-1")):
            for defect in ("missing_recipe", "missing_owner", "missing_unlock", "wrong_product", "wrong_input"):
                with self.subTest(recipe=name, defect=defect):
                    raw, mods = self.extended_angels_inputs("base")
                    if defect == "missing_recipe":
                        del raw["recipe"][name]
                    elif defect == "missing_owner":
                        del raw["technology"][owner]
                    elif defect == "missing_unlock":
                        raw["technology"][owner]["effects"].pop()
                    elif defect == "wrong_product":
                        raw["recipe"][name]["results"][0]["type"] = "fluid"
                    else:
                        raw["recipe"][name]["ingredients"][0]["name"] = "iron-ore"
                    lua = self.stage("base", raw=raw, mods=mods, expect_failure=True)
                    self.assertIn(owner if defect in ("missing_owner", "missing_unlock") else name,
                                  str(lua.globals().message))
                    self.assertEqual(0, lua.globals().technology_publications)

    def test_extended_angels_binding_is_lazy_and_does_not_change_ordinary_profiles(self):
        for case in ("base", "space_age"):
            lua = self.stage(case)
            self.assertIsNone(lua.eval('package.loaded["compatibility.modern_catalogue.extended_angels"]'))
            self.assertEqual("tungsten-carbide",
                             self._rows(lua)["recipe-prod-research_tungsten-1"]["effects"][1]["recipe"])
            lua.execute('''
              local adapter=require("compatibility.modern_catalogue.bob_angel_f210")
              local active={extendedangels="0.7.0"}
              local first=adapter.delta("base",active)
              first.additions[3].effects[2].recipe="mutated-only-here"
              first.tungsten_bindings["tungsten-carbide"].results[1].amount=999
              local second=adapter.delta("base",active)
              assert(second.additions[3].effects[2].recipe=="angels-plate-tungsten-carbide")
              assert(second.tungsten_bindings["tungsten-carbide"].results[1].amount==12)
              assert(adapter.delta("base").additions[3].effects[2].recipe=="tungsten-carbide")
            ''')
        raw, mods = self.extended_angels_inputs("base")
        del mods["extendedangels"]
        lua = self.stage("base", raw=raw, mods=mods, expect_failure=True)
        self.assertIn("angels-tungsten-smelting-1 no longer owns tungsten-carbide", str(lua.globals().message))
        self.assertEqual(0, lua.globals().technology_publications)

    def test_consumed_recipe_fields_accept_unconsumed_flags_and_reject_invalid_science_output(self):
        enabled = deepcopy(self.context["cases"]["base"]["raw"])
        enabled["recipe"]["angels-solid-sulfur"]["enabled"] = True
        lua = self.stage("base", raw=enabled)
        self.assertIn("recipe-prod-research_sulfur-1", self._rows(lua))

        default_output = deepcopy(self.context["cases"]["base"]["raw"])
        science = default_output["recipe"]["bob-advanced-logistic-science-pack"]
        science["allow_productivity"] = False
        science["results"][0].pop("amount")
        lua = self.stage("base", raw=default_output)
        self.assertIn("research-speed-7", self._rows(lua))

        for bad in (0, float("nan"), float("inf")):
            with self.subTest(probability=repr(bad)):
                raw = deepcopy(self.context["cases"]["base"]["raw"])
                raw["recipe"]["bob-advanced-logistic-science-pack"]["results"][0]["probability"] = bad
                lua = self.stage("base", raw=raw, expect_failure=True)
                self.assertIn("bob-advanced-logistic-science-pack", str(lua.globals().message))
                self.assertEqual(0, lua.globals().technology_publications)

    def test_space_age_steel_accepts_foreign_effect_order_but_preserves_named_owner_boundary(self):
        raw = deepcopy(self.context["cases"]["space_age"]["raw"])
        effects = raw["technology"]["steel-plate-productivity"]["effects"]
        raw["technology"]["steel-plate-productivity"]["effects"] = [
            {"type": "nothing", "effect_description": "foreign-but-retained"}, effects[1], effects[0]
        ]
        rows = self._rows(self.stage("space_age", raw=raw))
        steel = rows["steel-plate-productivity"]
        self.assertEqual("foreign-but-retained", steel["effects"][0]["effect_description"])
        self.assertEqual(
            {"steel-plate", "casting-steel", "angels-plate-steel", "angels-plate-steel-2"},
            {effect.get("recipe") for effect in steel["effects"] if effect.get("recipe") is not None},
        )

    def test_space_age_productivity_denied_breeding_and_acid_routes_are_admitted_as_captured(self):
        raw = self.context["cases"]["space_age"]["raw"]
        self.assertFalse(raw["recipe"]["fish-breeding"]["allow_productivity"])
        self.assertFalse(raw["recipe"]["acid-neutralisation"]["allow_productivity"])
        rows = self._rows(self.stage("space_age"))
        breeding = rows["recipe-prod-research_breeding-1"]
        acid = rows["recipe-prod-research_sulfuric_acid_productivity-1"]
        self.assertIn("fish-breeding", [effect["recipe"] for effect in breeding["effects"]])
        self.assertIn("acid-neutralisation", [effect["recipe"] for effect in acid["effects"]])

    def test_runtime_cap_declarations_keep_base_copper_tungsten_and_space_age_steel_boundaries(self):
        base = {row["id"]: row for row in _plain(self.stage("base").globals().declared_runtime)}
        self.assertEqual(
            {"recipe-prod-research_material_copper_tungsten-1", "recipe-prod-research_material_copper_tungsten-4"},
            {name for name in base if name.startswith("recipe-prod-research_material_copper_tungsten-")},
        )
        for name in ("recipe-prod-research_material_copper_tungsten-1", "recipe-prod-research_material_copper_tungsten-4"):
            row = base[name]
            self.assertEqual("research_material_copper_tungsten", row["family"])
            self.assertEqual("ips-max-level-research_material_copper_tungsten", row["cap_setting"])
            self.assertEqual(["bob-copper-tungsten-alloy"], row["productivity_recipes"])
        self.assertFalse(_plain(self.stage("base").globals().settings_rows)[
            "ips-enable-research_material_copper_tungsten"].get("hidden", False))

        space = {row["id"]: row for row in _plain(self.stage("space_age").globals().declared_runtime)}
        self.assertNotIn("recipe-prod-research_material_copper_tungsten-1", space)
        steel = space["steel-plate-productivity"]
        self.assertEqual("nativeowner", steel["ownership_kind"])
        self.assertEqual(
            ["steel-plate", "casting-steel", "angels-plate-steel", "angels-plate-steel-2"],
            steel["native_admission"]["recipes"],
        )

    def test_profile_is_f210_local_nonoverlapping_and_returns_fresh_data(self):
        context = self.context["cases"]["base"]
        lua = LuaRuntime(unpack_returned_tuples=True)
        lua.globals().player_root = SOURCE_ROOT.as_posix()
        lua.globals().mods_for_test = _lua_value(lua, deepcopy(context["selection"]))
        profile, first, second, pure_angel, full_bob, core, f200 = lua.execute(r'''
          package.path=player_root.."/?.lua;"..player_root.."/?/init.lua"; package.cpath=""
          local target=require("platform.target")
          target.id,target.factorio_version,target.minimum_base="f210","2.1","2.1.23"
          local profile=require("compatibility.bob_angel_f210_profile")
          local data=require("compatibility.modern_catalogue.bob_angel_f210")
          local selected=profile.select(mods_for_test)
          local first,second=data.delta(selected),data.delta(selected)
          first.additions[1].effects[1].recipe="mutated-only-here"
          local pure={}; for k,v in pairs(mods_for_test) do pure[k]=v end; pure.bobplates=nil
          local bob={}; for k,v in pairs(mods_for_test) do bob[k]=v end; bob.angelssmelting=nil
          local core={}; for k,v in pairs(mods_for_test) do core[k]=v end; core.angelssmelting=nil
          local pure_selected,bob_selected,core_selected=profile.select(pure),profile.select(bob),profile.select(core)
          target.id="f200"; local legacy=profile.select(mods_for_test)
          return selected,first,second,pure_selected,bob_selected,core_selected,legacy
        ''')
        self.assertEqual("base", profile)
        self.assertNotEqual(first["additions"][1]["effects"][1]["recipe"],
                            second["additions"][1]["effects"][1]["recipe"])
        self.assertIsNone(pure_angel)
        self.assertIsNone(full_bob)
        self.assertIsNone(core)
        self.assertIsNone(f200)

    def test_combined_profile_never_calls_the_pure_angel_selector(self):
        for case in ("base", "space_age"):
            with self.subTest(case=case):
                combined = deepcopy(self.context["cases"][case]["selection"])
                pure = deepcopy(combined)
                pure.pop("bobplates")

                lua = LuaRuntime(unpack_returned_tuples=True)
                lua.globals().player_root = SOURCE_ROOT.as_posix()
                lua.globals().pure_mods = _lua_value(lua, pure)
                lua.globals().combined_mods = _lua_value(lua, combined)
                pure_profile, invalid_bobplates = lua.execute(r'''
                  package.path=player_root.."/?.lua;"..player_root.."/?/init.lua"; package.cpath=""
                  local target=require("platform.target")
                  target.id,target.factorio_version,target.minimum_base="f210","2.1","2.1.23"
                  local profile=require("compatibility.angel_f210_profile")
                  return profile.select(pure_mods),profile.select(combined_mods)
                ''')
                self.assertIn(pure_profile, ("base", "space-age"))
                self.assertIsNone(invalid_bobplates)

                # This invokes the actual data-final pipeline. The controlled
                # The loaded pure selector throws only for the valid combined
                # input. Unrelated later baseline declarations still delegate
                # to its actual source implementation.
                self.stage(case, refuse_pure_angel=True)

    def test_asset_only_mods_and_equivalent_unlocks_do_not_disable_the_combined_profile(self):
        for case in ("base", "space_age"):
            source = self.context["cases"][case]
            baseline = self.stage(case)
            active = deepcopy(source["selection"])
            active["Krastorio2Assets"] = "2.0.0"
            active["k2so-assets"] = "2.0.0"
            raw = deepcopy(source["raw"])
            owner_name = "lithium-processing" if case == "space_age" else "bob-lithium-processing"
            owner = raw["technology"][owner_name]
            owner["effects"].append(next(deepcopy(effect) for effect in owner["effects"]
                                         if effect.get("type") == "unlock-recipe" and effect.get("recipe") == "lithium-plate"))
            lua = self.stage(case, raw=raw, mods=active)
            rows = self._rows(lua)
            for name, expected in self._expected(case).items():
                self.assertEqual(_contract(expected), _contract(rows[name]))
            self.assertEqual(_plain(baseline.globals().settings_rows), _plain(lua.globals().settings_rows))
            self.assertEqual(_plain(baseline.globals().declared_runtime), _plain(lua.globals().declared_runtime))

    def test_asset_only_mods_do_not_deactivate_other_provider_profiles(self):
        lua = LuaRuntime(unpack_returned_tuples=True)
        lua.globals().player_root = SOURCE_ROOT.as_posix()
        core, tech, warfare, py = lua.execute(r'''
          package.path=player_root.."/?.lua;"..player_root.."/?/init.lua"; package.cpath=""
          local target=require("platform.target")
          target.id,target.factorio_version,target.minimum_base="f210","2.1","2.1.23"
          local assets={Krastorio2Assets="2.1.0",["k2so-assets"]="1.0.7"}
          local function copy(source)
            local out={}; for key,value in pairs(source) do out[key]=value end
            for key,value in pairs(assets) do out[key]=value end
            return out
          end
          local core=copy({base="2.1.23",["space-age"]="2.1.23",boblibrary="3",bobores="1",bobplates="1",bobelectronics="1",bobtech="1"})
          local tech=copy({base="2.1.23",["space-age"]="2.1.23",boblibrary="3",bobores="1",bobplates="1",bobelectronics="1",bobtech="1",
            angelsrefining="1",angelsrefininggraphics="1",angelspetrochem="1",angelspetrochemgraphics="1",angelssmelting="1",angelssmeltinggraphics="1"})
          local warfare=copy({bobwarfare="1"})
          local py=copy({pycoalprocessing="1",pyalienlife="1",pyhightech="1"})
          return require("compatibility.bob_core_profile").applies(core),
            require("compatibility.bob_tech_profile").applies(tech),
            require("compatibility.bob_warfare_profile").applies(warfare),
            require("compatibility.py_profile").select(py)
        ''')
        self.assertTrue(core)
        self.assertTrue(tech)
        self.assertTrue(warfare)
        self.assertEqual({"coal": False, "hightech": True}, _plain(py))

    def test_native_steel_preserves_foreign_unlocks_that_share_recipe_names(self):
        raw = deepcopy(self.context["cases"]["space_age"]["raw"])
        foreign = [
            {"type": "unlock-recipe", "recipe": "casting-steel"},
            {"type": "unlock-recipe", "recipe": "angels-plate-steel-2"},
        ]
        raw["technology"]["steel-plate-productivity"]["effects"] = foreign + raw["technology"]["steel-plate-productivity"]["effects"]
        lua = self.stage("space_age", raw=raw)
        row = _plain(lua.globals().data.raw.technology["steel-plate-productivity"])
        self.assertEqual(foreign, row["effects"][:2])

    def _native_steel_with_angel_effects(self, recipes, reverse=False):
        raw = deepcopy(self.context["cases"]["space_age"]["raw"])
        owner = raw["technology"]["steel-plate-productivity"]
        owner["order"] = "foreign-steel-order"
        owner["visible_when_disabled"] = True
        owner["show_levels_info"] = False
        # These effects are unrelated to the named productivity vector, even
        # when an unlock shares one of the extension's recipe names.
        owner["effects"].extend([
            {"type": "laboratory-speed", "modifier": 0.12},
            {"type": "unlock-recipe", "recipe": "angels-plate-steel"},
        ])
        owner["effects"].extend(
            {"type": "change-recipe-productivity", "recipe": recipe, "change": 0.1, "hidden": True}
            for recipe in recipes
        )
        if reverse:
            owner["effects"].reverse()
        return raw

    def test_native_steel_reuses_preexisting_angel_effects_once(self):
        angel_recipes = ("angels-plate-steel", "angels-plate-steel-2")
        for present in ((), angel_recipes[:1], angel_recipes[1:], angel_recipes):
            for reverse in (False, True):
                with self.subTest(present=present, reverse=reverse):
                    raw = self._native_steel_with_angel_effects(present, reverse)
                    expected = deepcopy(raw["technology"]["steel-plate-productivity"])
                    expected["effects"].extend(
                        {"type": "change-recipe-productivity", "recipe": recipe, "change": 0.1}
                        for recipe in angel_recipes if recipe not in present
                    )
                    lua = self.stage("space_age", raw=raw)
                    actual = _plain(lua.globals().data.raw.technology["steel-plate-productivity"])
                    self.assertEqual(expected, actual)
                    self.assertEqual(1, lua.globals().technology_publications)
                    self.assertNotIn("steel-plate-productivity", _plain(lua.globals().emitted))

    def test_native_steel_configured_effect_updates_each_owned_recipe_once(self):
        angel_recipes = ("angels-plate-steel", "angels-plate-steel-2")
        owned = {"steel-plate", "casting-steel", *angel_recipes}
        for present in ((), angel_recipes[:1], angel_recipes[1:], angel_recipes):
            with self.subTest(present=present):
                raw = self._native_steel_with_angel_effects(present, reverse=True)
                expected = deepcopy(raw["technology"]["steel-plate-productivity"])
                for effect in expected["effects"]:
                    if effect["type"] == "change-recipe-productivity" and effect["recipe"] in owned:
                        effect["change"] = 0.25
                expected["effects"].extend(
                    {"type": "change-recipe-productivity", "recipe": recipe, "change": 0.25}
                    for recipe in angel_recipes if recipe not in present
                )
                lua = self.stage("space_age", {"ips-effect-per-level-research_steel": 25}, raw=raw)
                actual = _plain(lua.globals().data.raw.technology["steel-plate-productivity"])
                self.assertEqual(expected, actual)
                self.assertEqual(1, lua.globals().technology_publications)

    def test_disabled_native_steel_retains_every_upstream_angel_effect(self):
        angel_recipes = ("angels-plate-steel", "angels-plate-steel-2")
        for present in ((), angel_recipes[:1], angel_recipes[1:], angel_recipes):
            with self.subTest(present=present):
                raw = self._native_steel_with_angel_effects(present, reverse=True)
                expected = deepcopy(raw["technology"]["steel-plate-productivity"])
                lua = self.stage("space_age", {"ips-enable-research_steel": False}, raw=raw)
                self.assertEqual(expected, _plain(lua.globals().data.raw.technology["steel-plate-productivity"]))
                self.assertEqual(1, lua.globals().technology_publications)

    def test_preexisting_angel_steel_duplicates_and_malformed_scalars_fail_before_writes(self):
        for recipe in ("angels-plate-steel", "angels-plate-steel-2"):
            for bad in (None, True, "0.1", 0, -0.1, 0.2, float("nan"), float("inf"), "duplicate"):
                with self.subTest(recipe=recipe, bad=repr(bad)):
                    raw = self._native_steel_with_angel_effects((recipe,))
                    effect = raw["technology"]["steel-plate-productivity"]["effects"][-1]
                    if bad == "duplicate":
                        raw["technology"]["steel-plate-productivity"]["effects"].append(deepcopy(effect))
                    elif bad is None:
                        effect.pop("change")
                    else:
                        effect["change"] = bad
                    expected = deepcopy(raw["technology"]["steel-plate-productivity"])
                    lua = self.stage("space_age", raw=raw, expect_failure=True)
                    self.assertIn("steel-plate-productivity existing effect", str(lua.globals().message))
                    self.assertEqual(0, lua.globals().technology_publications)
                    self.assertEqual({}, _plain(lua.globals().emitted))
                    self.assertEqual(
                        json.dumps(expected, sort_keys=True),
                        json.dumps(_plain(lua.globals().data.raw.technology["steel-plate-productivity"]), sort_keys=True),
                    )

    def test_native_owner_extension_preflight_is_detached_and_idempotent(self):
        lua = LuaRuntime(unpack_returned_tuples=True)
        lua.globals().player_root = SOURCE_ROOT.as_posix()
        lua.execute(r'''
          package.path=player_root.."/?.lua;"..player_root.."/?/init.lua"; package.cpath=""
          local modern=require("research.modern")
          local recipes={"steel-plate","casting-steel","angels-plate-steel","angels-plate-steel-2"}
          local effects={{type="unlock-recipe",recipe="angels-plate-steel"}}
          for _,recipe in ipairs(recipes) do
            effects[#effects+1]={type="change-recipe-productivity",recipe=recipe,change=.1}
          end
          local unit={count_formula="1.5^L*1000",time=60,ingredients={{"automation-science-pack",1}}}
          local owner={name="steel-plate-productivity",enabled=true,max_level="infinite",effects=effects,unit=unit}
          local definition={id=owner.name,family="research_steel",
            expected={enabled=true,max_level="infinite",effect_change=.1},
            admission={effect_type="change-recipe-productivity",recipes=recipes},
            append_recipes={"angels-plate-steel","angels-plate-steel-2"}}
          local selection={native_owners={definition}}
          local raw={technology={[owner.name]=owner}}
          local stream={enabled=true,effect_percent=10,configured={}}
          local values={streams={research_steel=stream}}
          local patches=modern.preflight_native_owner_patches(selection,raw,values)
          assert(#patches==1 and patches[1].owner==owner and patches[1].effects==nil)
          modern.apply_native_owner_patches(patches)
          assert(owner.effects==effects and owner.unit==unit,"default re-application changed upstream tables")
          definition.append_recipes[3]="angels-plate-steel"
          local ok,message=pcall(modern.preflight_native_owner_patches,selection,raw,values)
          assert(not ok and tostring(message):find("duplicate append recipe",1,true))
          definition.append_recipes[3]=nil
          effects[2].change=.2
          ok,message=pcall(modern.preflight_native_owner_patches,selection,raw,values)
          assert(not ok and tostring(message):find("unexpected effect change",1,true))
          assert(owner.effects==effects and owner.unit==unit)
          effects[2].change=.1
          stream.effect_percent,stream.configured.effect_percent=25,true
          patches=modern.preflight_native_owner_patches(selection,raw,values)
          assert(owner.effects==effects and effects[2].change==.1 and owner.unit==unit,"preflight wrote raw")
          assert(#patches[1].effects==5 and patches[1].effects[1].type=="unlock-recipe")
          modern.apply_native_owner_patches(patches)
          assert(owner.unit==unit and owner.effects[1].recipe=="angels-plate-steel")
          for index=2,5 do assert(owner.effects[index].change==.25) end
        ''')


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lua-runtime-dir", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.lua_runtime_dir.resolve(strict=True)))
    from lupa.lua52 import LuaRuntime
    result = unittest.TextTestRunner(verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(BobAngelF210PipelineTests)
    )
    raise SystemExit(0 if result.wasSuccessful() else 1)
