"""Independent host controls for the first native research slice (Lua 5.2)."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

from catalogue_presentation import expected_base_presentation_rows, expected_setting_presentation
from historical_sources import read_published_source
from generator_world import build_generator_world, lua_table, plain_lua, read_generator_fixture_inputs
from worker_storage_recovery_fixture import expected_private_worker_row, expected_worker_default_split_rows
from native_credit_oracle import (
    NATIVE_FAMILY_RECIPES,
    captured_public_productivity_recipes,
    current_native_credit_rows as native_credit_carrier_rows,
    native_family_preservation_rows,
    split_public_and_native_credit_rows,
)

ROOT = Path(__file__).resolve().parents[1]
SCIENCE_SOURCE_ORACLE, K2SO_MATERIAL_NATIVE = read_generator_fixture_inputs()

MODERN_ORACLE = json.loads(
    (ROOT / "spec/inventory/modern-f210-470.json").read_text(encoding="utf-8")
)
F200_MODERN_ORACLE = json.loads(
    (ROOT / "spec/inventory/modern-f200-470.json").read_text(encoding="utf-8")
)
# Exact data-raw rows retained from the accepted published 4.7 F210 captures:
# vanilla inventory, Space Age capture, and K2SO capture respectively. Keeping
# them here makes this host control portable; it does not read local build data.
FROZEN_GEAR_ROWS = json.loads(r'''{
  "vanilla": {"type":"technology","name":"recipe-prod-research_gears-1","icons":[{"icon":"__base__/graphics/icons/iron-gear-wheel.png","icon_size":64},{"icon":"__core__/graphics/icons/technology/constants/constant-recipe-productivity.png","icon_size":128,"scale":0.5,"shift":[50,50],"floating":true}],"level":1,"localised_name":["technology-name.more-infinite-research.research_gears",["item-name.iron-gear-wheel"]],"localised_description":["technology-description.more-infinite-research.recipe_productivity"],"upgrade":true,"max_level":"infinite","order":"p[research_gears]","prerequisites":["automation-science-pack","logistic-science-pack","chemical-science-pack","production-science-pack"],"effects":[{"type":"change-recipe-productivity","recipe":"iron-gear-wheel","change":0.1}],"unit":{"count_formula":"8000*2^(L-1)","time":60,"ingredients":[["automation-science-pack",1],["logistic-science-pack",1],["chemical-science-pack",1],["production-science-pack",1]]}},
  "space_age": {"type":"technology","name":"recipe-prod-research_gears-1","icons":[{"icon":"__base__/graphics/icons/iron-gear-wheel.png","icon_size":64},{"icon":"__core__/graphics/icons/technology/constants/constant-recipe-productivity.png","icon_size":128,"scale":0.5,"shift":[50,50],"floating":true}],"level":1,"localised_name":["technology-name.more-infinite-research.research_gears",["item-name.iron-gear-wheel"]],"localised_description":["technology-description.more-infinite-research.recipe_productivity"],"upgrade":true,"max_level":"infinite","order":"p[research_gears]","prerequisites":["automation-science-pack","logistic-science-pack","chemical-science-pack","production-science-pack"],"effects":[{"type":"change-recipe-productivity","recipe":"casting-iron-gear-wheel","change":0.1},{"type":"change-recipe-productivity","recipe":"iron-gear-wheel","change":0.1}],"unit":{"count_formula":"8000*2^(L-1)","time":60,"ingredients":[["automation-science-pack",1],["logistic-science-pack",1],["chemical-science-pack",1],["production-science-pack",1]]}},
  "k2so": {"type":"technology","name":"recipe-prod-research_gears-1","icons":[{"icon":"__Krastorio2Assets__/icons/items/iron-gear-wheel.png","icon_size":64},{"icon":"__core__/graphics/icons/technology/constants/constant-recipe-productivity.png","icon_size":128,"scale":0.5,"shift":[50,50],"floating":true}],"level":1,"localised_name":["technology-name.more-infinite-research.research_gears",["item-name.iron-gear-wheel"]],"localised_description":["technology-description.more-infinite-research.recipe_productivity"],"upgrade":true,"max_level":"infinite","order":"p[research_gears]","prerequisites":["automation-science-pack","logistic-science-pack","chemical-science-pack","production-science-pack"],"effects":[{"type":"change-recipe-productivity","recipe":"casting-iron-gear-wheel","change":0.1},{"type":"change-recipe-productivity","recipe":"iron-gear-wheel","change":0.1},{"type":"change-recipe-productivity","recipe":"kr-iron-gear-wheel-from-enriched-iron","change":0.1},{"type":"change-recipe-productivity","recipe":"kr-iron-gear-wheel-from-iron-ore","change":0.1}],"unit":{"count_formula":"8000*2^(L-1)","time":60,"ingredients":[["automation-science-pack",1],["logistic-science-pack",1],["chemical-science-pack",1],["production-science-pack",1]]}}
}''')


# These are the only permitted additions to the published 4.7.2 K2SO
# 75-technology capture. They restore the three finite A05 -1 identities
# whose exact reviewed-forward tuple was omitted by 4.7.2, while preserving
# every captured row as its own full expected value. Fields below come from
# the historical material declarations; routes, owner unlocks, and icons are
# independently bound to the hash-recorded current no-MIR raw facts.
K2SO_MATERIAL_ADDITION_PROVENANCE = {
    "reason": (
        "restore the three A05-delivered finite material -1 identities absent from "
        "the captured 4.7.2 K2SO output because its reviewed-forward tuple lock withheld them"
    ),
    "historical_declarations": "source/prototypes/streams/productivity.lua:753-783,1120-1135",
    "native_facts": "spec/inventory/k2so-material-facts.json",
    "a05_receipt": (
        "spec/programmes/evidence/synthesis-2026-09-10/a05-k2-materials/"
        "k2-materials/MIR4-A05-K2-Materials-ClosureV1.json"
    ),
}


def _intended_k2so_material_row(name, item, routes, science, owners):
    return {
        "type": "technology",
        "name": name,
        "icons": [
            {"icon": K2SO_MATERIAL_NATIVE["icons"][item], "icon_size": 64},
            {"icon": "__core__/graphics/icons/technology/constants/constant-recipe-productivity.png",
             "icon_size": 128, "scale": 0.5, "shift": [50, 50], "floating": True},
        ],
        "localised_name": ["", ["description.productivity-bonus"], ": ", [f"item-name.{item}"]],
        "localised_description": ["technology-description.more-infinite-research.recipe_productivity"],
        "level": 1,
        "upgrade": True,
        "max_level": 3,
        "order": f"p[research_material_{item.removeprefix('kr-').replace('-', '_')}]",
        "prerequisites": [*science, *owners],
        "effects": [
            {"type": "change-recipe-productivity", "recipe": route, "change": 0.02}
            for route in routes
        ],
        "unit": {
            "count_formula": "200*2^(L-1)",
            "time": 30,
            "ingredients": [[pack, 1] for pack in science],
        },
    }


K2SO_INTENDED_MATERIAL_ROWS = {
    "recipe-prod-research_material_rare_metals-1": _intended_k2so_material_row(
        "recipe-prod-research_material_rare_metals-1", "kr-rare-metals",
        ["kr-rare-metals", "kr-rare-metals-from-enriched-rare-metals"],
        ["automation-science-pack", "logistic-science-pack", "chemical-science-pack"],
        ["kr-rare-metal-processing", "kr-enriched-ores"],
    ),
    "recipe-prod-research_material_silicon-1": _intended_k2so_material_row(
        "recipe-prod-research_material_silicon-1", "kr-silicon", ["kr-silicon"],
        ["automation-science-pack", "logistic-science-pack"], ["kr-silicon-processing"],
    ),
    "recipe-prod-research_material_glass-1": _intended_k2so_material_row(
        "recipe-prod-research_material_glass-1", "kr-glass", ["kr-glass"],
        ["automation-science-pack", "logistic-science-pack", "chemical-science-pack"],
        ["kr-stone-processing"],
    ),
}


def _intended_k2so_material_continuation(name, item, routes, science):
    # New authored late-stage intent, separate from the retained finite capture.
    row = _intended_k2so_material_row(name, item, routes, science, [])
    row.update(level=4, max_level="infinite", show_levels_info=False, visible_when_disabled=True,
               prerequisites=[name.removesuffix("-4") + "-1", "space-science-pack"],
               order="p[research_material_" + item.removeprefix("kr-").replace("-", "_") + "__continuation]")
    row["unit"]["count_formula"] = "1600+200*(L-4)"
    return row


K2SO_INTENDED_MATERIAL_ROWS.update({
    "recipe-prod-research_material_rare_metals-4": _intended_k2so_material_continuation(
        "recipe-prod-research_material_rare_metals-4", "kr-rare-metals",
        ["kr-rare-metals", "kr-rare-metals-from-enriched-rare-metals"],
        ["automation-science-pack", "logistic-science-pack", "chemical-science-pack", "space-science-pack"],
    ),
    "recipe-prod-research_material_silicon-4": _intended_k2so_material_continuation(
        "recipe-prod-research_material_silicon-4", "kr-silicon", ["kr-silicon"],
        ["automation-science-pack", "logistic-science-pack", "space-science-pack"],
    ),
    "recipe-prod-research_material_glass-4": _intended_k2so_material_continuation(
        "recipe-prod-research_material_glass-4", "kr-glass", ["kr-glass"],
        ["automation-science-pack", "logistic-science-pack", "chemical-science-pack", "space-science-pack"],
    ),
})



# Official active DLC closure from the independent F210 capture receipts.
SPACE_AGE_F210_MODS = {name: "2.1.23" for name in ("space-age", "elevated-rails", "quality", "recycler")}
K2SO_MODS = {
    **SPACE_AGE_F210_MODS, "Krastorio2": "2.1.4", "Krastorio2-spaced-out": "2.0.19",
    "Krastorio2Assets": "2.1.0", "k2so-assets": "1.0.7",
}


def profile_mods(identifier):
    if identifier == "base-f210":
        return {}
    if identifier == "space-age-f210":
        return SPACE_AGE_F210_MODS
    if identifier == "k2so-f210":
        return K2SO_MODS
    raise AssertionError(f"unknown published profile: {identifier}")


def host_row(row):
    """Map the two empty Lua prerequisite tables to Lupa's list view only."""
    output = json.loads(json.dumps(row))
    if (output.get("name") in {"mir-k2-imersite-staged-state-1", "mir-k2-imersite-continuation-state-4"}
            and output.get("prerequisites") == {}):
        output["prerequisites"] = []
    return output


GROWTH_SETTING_MAXIMUM = 1000
GROWTH_SETTING_MINIMUMS = {
    "ips-cost-growth-": 1,
    "mir-cost-growth-": 0,
}
GROWTH_SETTING_COUNTS = {
    "base-f210": 123,
    "space-age-f210": 123,
    "k2so-f210": 123,
}


def intended_setting_rows(profile):
    """Apply named retirements and reviewed corrections to the published settings."""
    records = profile["published_output"]["settings"]["additions"]
    retirements = {
        (item["type"], item["name"], item["field"]): item
        for item in profile["intended_player_output"]["settings"]["remove_published_fields"]
    }
    expected, growth_corrections = {}, 0
    for item in records:
        row = json.loads(json.dumps(item["row"]))
        key = (item["type"], item["name"], "targets")
        retirement = retirements.pop(key, None)
        if "targets" in row:
            if retirement is None:
                raise AssertionError(f"oracle lacks targets retirement for {item['name']}")
            if (retirement["reason"] != "MIR4 planner-only target metadata has no Factorio setting or MIR5 runtime consumer"
                    or retirement["provenance"] != "published-4.7 setting descriptor targets field"):
                raise AssertionError(f"oracle has an invalid targets retirement for {item['name']}")
            row.pop("targets")
        elif retirement is not None:
            raise AssertionError(f"oracle retires absent targets for {item['name']}")
        for prefix, minimum in GROWTH_SETTING_MINIMUMS.items():
            if item["name"].startswith(prefix):
                if (item["type"] != "double-setting" or row.get("type") != "double-setting"
                        or row.get("setting_type") != "startup" or row.get("minimum_value") != minimum
                        or "maximum_value" in row):
                    raise AssertionError(f"published growth setting is not the reviewed safety-cap input: {item['name']}")
                row["maximum_value"] = GROWTH_SETTING_MAXIMUM
                growth_corrections += 1
                break
        expected[item["name"]] = expected_setting_presentation(row)
    if retirements:
        raise AssertionError(f"oracle retires fields outside published settings: {sorted(retirements)}")
    if growth_corrections != GROWTH_SETTING_COUNTS.get(profile["id"]):
        raise AssertionError(f"unexpected reviewed growth-cap count for {profile['id']}: {growth_corrections}")
    return expected


class GeneratorTests(unittest.TestCase):
    def setUp(self):
        self.lua = build_generator_world(
            LuaRuntime, source_root=ROOT / "source",
            science_sources=SCIENCE_SOURCE_ORACLE["profiles"],
            material_native=K2SO_MATERIAL_NATIVE,
        )

    def test_explicit_generator_world_uses_supplied_inputs_and_isolates_worlds(self):
        calls = []

        def supplied_runtime(**kwargs):
            calls.append(kwargs)
            return LuaRuntime(**kwargs)

        with tempfile.TemporaryDirectory(prefix="mir-generator-world-") as directory:
            root = Path(directory)
            modules = ("research.settings", "research.productivity", "research.cost",
                       "compatibility.gear_bindings", "research.generator",
                       "compatibility.modern_catalogue", "research.modern")
            for module in modules:
                path = root / (module.replace(".", "/") + ".lua")
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text('return {identity="builder-probe"}\n', encoding="utf-8")
            science = {"identity": "science-probe", "nested": {"value": "original"}}
            material = {"identity": "material-probe", "nested": {"value": "original"}}
            first = build_generator_world(supplied_runtime, source_root=root,
                                          science_sources=science, material_native=material)
            second = build_generator_world(supplied_runtime, source_root=root,
                                           science_sources=science, material_native=material)
            self.assertEqual([{"unpack_returned_tuples": True}] * 2, calls)
            self.assertIsNot(first, second)
            self.assertEqual(root.as_posix(), first.eval("player_root"))
            self.assertEqual((root / "data-final-fixes.lua").as_posix(), first.eval("data_final_path"))
            self.assertEqual("builder-probe", first.eval("generator.identity"))
            self.assertEqual("science-probe", first.eval("source_worlds.identity"))
            self.assertEqual("material-probe", first.eval("k2so_material_native.identity"))
            science["nested"]["value"] = material["nested"]["value"] = "caller"
            self.assertEqual("original", first.eval("source_worlds.nested.value"))
            self.assertEqual("original", first.eval("k2so_material_native.nested.value"))
            first.execute('source_worlds.nested.value="first";k2so_material_native.nested.value="first";'
                          'package.loaded["research.generator"].identity="first";world_marker=true')
            self.assertEqual("original", second.eval("source_worlds.nested.value"))
            self.assertEqual("original", second.eval("k2so_material_native.nested.value"))
            self.assertEqual("builder-probe", second.eval('package.loaded["research.generator"].identity'))
            self.assertIsNone(second.eval("world_marker"))

    def test_published_default_and_detachment(self):
        self.lua.execute('''
          local a, b = build(), build()
          assert(a.name == "recipe-prod-research_gears-1" and a.max_level == "infinite" and a.upgrade)
          assert(a.order == "p[research_gears]")
          assert(a.unit.count_formula == "8000*2^(L-1)" and a.unit.time == 60)
          assert(#a.unit.ingredients == 4 and #a.prerequisites == 4)
          local expected = {"automation", "logistic", "chemical", "production"}
          for index, name in ipairs(expected) do
            assert(a.unit.ingredients[index][1] == name .. "-science-pack")
            assert(a.unit.ingredients[index][2] == 1 and a.prerequisites[index] == name .. "-science-pack")
          end
          assert(#a.effects == 1 and a.effects[1].type == "change-recipe-productivity")
          assert(a.effects[1].recipe == "iron-gear-wheel" and a.effects[1].change == .10)
          a.effects[1].change = 99; a.unit.ingredients[1][2] = 99; a.prerequisites[1] = "changed"
          assert(b.effects[1].change == .10 and b.unit.ingredients[1][2] == 1)
          assert(b.prerequisites[1] == "automation-science-pack")
        ''')

    def test_inactive_provider_artwork_keeps_original_raw_and_imported_setting_cases(self):
        # Literal cases from v4.7.3 Get-MIRBrowserIconCase. The expectation is
        # the old final-artwork assertion, not a candidate-derived snapshot.
        cases = (("Defaults", False, None), ("RawOptIn", True, None),
                 ("ImportedOptIn", False, True), ("RawOptInImportedOff", True, False))
        source_version = json.loads((ROOT / "source/info.json").read_text(encoding="utf-8"))["version"]
        major, minor, encoded = source_version.split(".")
        self.artwork_observations = []
        cell = 0
        for target_id, engine in (("f210", "2.1.23"), ("f200", "2.0.77")):
            for case, raw, imported in cases:
                with self.subTest(target=target_id, case=case):
                    # Each complete stage has its own existing full_world
                    # fixture and Lua module lifetime, just like other tests.
                    if cell:
                        self.setUp()
                    cell += 1
                    self.lua.globals().art_target = target_id
                    self.lua.globals().art_engine = engine
                    self.lua.globals().art_distribution = f"{major}.{minor}.{int(target_id[1:]) * 100 + int(encoded) % 100:05d}"
                    self.lua.globals().art_raw = raw
                    self.lua.globals().art_imported = imported
                    result = self.lua.execute(r'''
                      local target=require("platform.target")
                      target.id,target.factorio_version,target.minimum_base=art_target,art_engine:match("^(%d+%.%d+)"),art_engine
                      target.distribution_version=art_distribution
                      target.cargo_research,target.receiver_limits=art_target=="f210",art_target=="f210"
                      target.recipe_probability=art_target=="f210" and "independent_probability" or "probability"
                      mods,script={base=art_engine},nil
                      package.loaded["research.settings"]=nil
                      config=require("research.settings")
                      data=full_world(mods,true)
                      data.raw.shortcut={}
                      data.raw.technology["foreign-art-sentinel"]={type="technology",name="foreign-art-sentinel",
                        icons={{icon="__base__/graphics/icons/stone.png",icon_size=64}}}
                      function data:extend(rows)
                        self.writes=self.writes+1
                        for _,row in ipairs(rows) do
                          self.raw[row.type]=self.raw[row.type] or {}
                          assert(self.raw[row.type][row.name]==nil,"duplicate fixture prototype: "..row.name)
                          self.raw[row.type][row.name]=row
                        end
                      end
                      dofile(player_root.."/settings.lua")
                      local startup=defaults()
                      local name="mir-use-installed-space-age-icons"
                      assert(data.raw["bool-setting"][name],"the saved icon setting identity disappeared")
                      startup[name].value=art_raw
                      local payload={schema=1,kind="mir-settings-profile",settings={[name]=art_imported}}
                      helpers={game_version=art_engine,
                        encode_string=function(value)return value end,
                        decode_string=function(value)assert(value=="icon-input");return value end,
                        json_to_table=function(value)assert(value=="icon-input");return payload end}
                      if art_imported~=nil then startup[config.import_setting_name].value="MIRSET1:icon-input" end
                      settings,log={startup=startup},function()end
                      local effective=config.effective_values(startup,helpers)
                      local expected=art_imported
                      if expected==nil then expected=art_raw end
                      assert(effective[name]==expected and startup[name].value==art_raw,
                        "raw/imported icon preferences did not retain their actual precedence")
                      dofile(player_root.."/data.lua")
                      dofile(data_final_path)
                      assert(data.raw.technology["recipe-prod-research_gears-1"],
                        "the complete final stage did not publish MIR research")
                      local shortcut=assert(data.raw.shortcut["mir-research-browser"])
                      assert(shortcut.icon=="__base__/graphics/icons/lab.png" and shortcut.small_icon==shortcut.icon
                        and shortcut.icon_size==64 and shortcut.small_icon_size==64,
                        "inactive-provider preferences changed the base shortcut fallback")
                      local strings,technologies,shortcuts=0,0,0
                      local function inspect(value)
                        if type(value)=="table" then for _,child in pairs(value) do inspect(child) end
                        elseif type(value)=="string" then
                          strings=strings+1
                          for _,provider in ipairs({"space-age","elevated-rails"}) do
                            assert(not value:find("__"..provider.."__/",1,true),
                              "inactive-provider resource survived in final technology/shortcut output")
                          end
                        end
                      end
                      for _,row in pairs(data.raw.technology) do technologies=technologies+1;inspect(row) end
                      for _,row in pairs(data.raw.shortcut) do shortcuts=shortcuts+1;inspect(row) end
                      assert(technologies>1 and shortcuts>0 and strings>0,"final artwork scan was empty")
                      -- Oppose a blanket DLC ban using the real data-stage
                      -- entrypoint. This is not an active-DLC final-stage run.
                      mods["space-age"]=art_engine
                      local stage_extend=data.extend
                      data=full_world(mods,true);data.extend=stage_extend
                      data.raw.shortcut={}
                      dofile(player_root.."/data.lua")
                      local active=data.raw.shortcut["mir-research-browser"]
                      assert(active.icon=="__space-age__/graphics/technology/research-productivity.png"
                        and active.small_icon==active.icon and active.icon_size==256 and active.small_icon_size==256,
                        "active-provider data stage lost its guaranteed artwork")
                      return {target=art_target,engine=art_engine,raw=art_raw,effective=effective[name],
                        technologies_scanned=technologies,shortcuts_scanned=shortcuts,strings_scanned=strings,
                        inactive_provider_references=0,active_shortcut_opponent_checked=true}
                    ''')
                    observation = plain_lua(result)
                    observation["case"] = case
                    observation["imported"] = imported
                    self.artwork_observations.append(observation)

    def test_optional_provider_artwork_is_independent_of_the_space_age_catalogue(self):
        # v4.7.3 tests/compiler/community_hotfix.lua treats Elevated Rails
        # independently of Space Age, including both shortcut sizes. These
        # are literal historical presentation expectations, not current data.
        for target_id, engine in (("f210", "2.1.23"), ("f200", "2.0.77")):
            with self.subTest(target=target_id):
                self.setUp()
                self.lua.globals().art_target = target_id
                self.lua.globals().art_engine = engine
                rows = plain_lua(self.lua.execute(r'''
                  local target=require("platform.target")
                  target.id,target.factorio_version,target.minimum_base=art_target,art_engine:match("^(%d+%.%d+)"),art_engine
                  local major,minor,encoded=target.distribution_version:match("^(%d+)%.(%d+)%.(%d+)$")
                  target.distribution_version=string.format("%s.%s.%05d",major,minor,tonumber(art_target:sub(2))*100+tonumber(encoded)%100)
                  target.cargo_research,target.receiver_limits=art_target=="f210",art_target=="f210"
                  target.recipe_probability=art_target=="f210" and "independent_probability" or "probability"
                  local function observe(rails,space)
                    mods={base=art_engine}
                    if rails then mods["elevated-rails"]=art_engine end
                    if space then mods["space-age"]=art_engine end
                    package.loaded["research.settings"]=nil
                    config=require("research.settings")
                    local selection=modern_catalogue.select(mods)
                    local generated=modern.technologies(selection,config.resolve(defaults()))
                    local selected
                    for _,row in ipairs(generated) do
                      if row.name=="recipe-prod-research_rails-1" then selected=row end
                    end
                    assert(selected,"rail research missing")
                    local shortcut=require("presentation.shortcut").research_library_shortcut(space)
                    return {rail=selected,shortcut=shortcut}
                  end
                  return {base=observe(false,false),rails=observe(true,false),
                    space_rails=observe(true,true),space_only=observe(false,true),
                    base_again=observe(false,false)}
                '''))
                base, rails = rows["base"], rows["rails"]
                rail_path = "__elevated-rails__/graphics/technology/elevated-rail.png"
                base_path = "__base__/graphics/icons/rail.png"
                self.assertEqual(base["rail"]["icons"][0], {"icon": base_path, "icon_size": 64})
                self.assertEqual(rails["rail"]["icons"][0], {"icon": rail_path, "icon_size": 256})
                self.assertEqual(rows["space_rails"]["rail"]["icons"][0], {"icon": rail_path, "icon_size": 256})
                self.assertEqual(rows["space_only"]["rail"]["icons"][0], {"icon": base_path, "icon_size": 64})
                self.assertEqual(base, rows["base_again"])
                self.assertEqual({k: v for k, v in base["rail"].items() if k != "icons"},
                                 {k: v for k, v in rails["rail"].items() if k != "icons"})
                self.assertEqual(base["rail"]["icons"][1:], rails["rail"]["icons"][1:])
                for case, expected in ((base, "__base__/graphics/icons/lab.png"),
                                       (rails, "__base__/graphics/icons/lab.png"),
                                       (rows["space_rails"], "__space-age__/graphics/technology/research-productivity.png")):
                    self.assertEqual(case["shortcut"]["icon"], expected)
                    self.assertEqual(case["shortcut"]["small_icon"], expected)

    def test_approved_profile_bindings_match_frozen_full_native_rows(self):
        profiles = {
            "vanilla": ({}, ["iron-gear-wheel"]),
            "space_age": ({"space-age": "2.1.23"}, ["casting-iron-gear-wheel", "iron-gear-wheel"]),
            "k2so": ({
                "space-age": "2.1.23", "Krastorio2": "2.1.4",
                "Krastorio2-spaced-out": "2.0.19", "Krastorio2Assets": "2.1.0",
                "k2so-assets": "1.0.7",
            }, [
                "casting-iron-gear-wheel", "iron-gear-wheel",
                "kr-iron-gear-wheel-from-enriched-iron", "kr-iron-gear-wheel-from-iron-ore",
            ]),
        }
        for profile, (mods, recipes) in profiles.items():
            recipe_rows = {name: {} for name in recipes}
            self.lua.globals().profile_mods = lua_table(self.lua, mods)
            self.lua.globals().profile_recipes = lua_table(self.lua, recipe_rows)
            actual = self.lua.eval("bound_output(profile_mods, profile_recipes)")
            self.assertEqual(plain_lua(actual), FROZEN_GEAR_ROWS[profile], profile)

    def test_profile_bindings_are_detached_direct_and_fail_closed(self):
        self.lua.execute('''
          local unrelated_reads = 0
          local recipes = setmetatable({
            ["casting-iron-gear-wheel"] = {}, ["iron-gear-wheel"] = {},
            ["kr-iron-gear-wheel-from-enriched-iron"] = {}, ["kr-iron-gear-wheel-from-iron-ore"] = {}
          }, {__pairs = function() error("whole recipe enumeration") end,
              __index = function() unrelated_reads = unrelated_reads + 1; error("unrelated recipe read") end})
          local mods = {['Krastorio2'] = '2.1.4', ['Krastorio2-spaced-out'] = '2.0.19',
            ['Krastorio2Assets'] = '2.1.0', ['k2so-assets'] = '1.0.7', ['space-age'] = '2.1.23'}
          local first = gear_bindings.select(mods, {recipe = recipes})
          assert(unrelated_reads == 0, "binding inspected an unrelated recipe")
          first.recipes[1] = "foreign"
          local second = gear_bindings.select(mods, {recipe = recipes})
          assert(second.recipes[1] == "casting-iron-gear-wheel")
          local a, b = productivity.gears(config.resolve(defaults()), second), productivity.gears(config.resolve(defaults()), second)
          a.effects[1].recipe = "foreign"; assert(b.effects[1].recipe == "casting-iron-gear-wheel")
          local partial = {['Krastorio2'] = '2.1.4'}
          assert(not pcall(gear_bindings.select, partial, {recipe = recipes}))
          local no_space_age = {['Krastorio2'] = '2.1.4', ['Krastorio2-spaced-out'] = '2.0.19',
            ['Krastorio2Assets'] = '2.1.0', ['k2so-assets'] = '1.0.7'}
          assert(not pcall(gear_bindings.select, no_space_age, {recipe = recipes}))
          local incomplete = {['space-age'] = '2.1.23'}
          assert(not pcall(gear_bindings.select, incomplete, {recipe = {['iron-gear-wheel'] = {}}}))
        ''')

    def test_vanilla_selection_does_not_load_inactive_profile_bodies(self):
        self.lua.execute('''
          local space_age = "compatibility.gear_bindings.space_age"
          local k2so = "compatibility.gear_bindings.k2so"
          package.loaded[space_age], package.loaded[k2so] = nil, nil
          package.preload[space_age] = function() error("inactive Space Age profile was loaded") end
          package.preload[k2so] = function() error("inactive K2SO profile was loaded") end
          local binding = gear_bindings.select({}, {recipe = {['iron-gear-wheel'] = {}}})
          assert(binding.profile == "vanilla-f210" and binding.recipes[1] == "iron-gear-wheel")
          assert(package.loaded[space_age] == nil and package.loaded[k2so] == nil,
            "vanilla selection loaded an inactive profile body")
          package.preload[space_age], package.preload[k2so] = nil, nil
        ''')

    def test_data_stage_defers_inactive_binding_and_preflights_active_profile(self):
        self.lua.execute('''
          local ok, message, environment = disabled_data_final()
          -- This selected-source scaffold has no native-owner recipes, so
          -- five empty private mains and four mixed gun holders are added. Full owner/recipe
          -- fixtures independently cover the eleven canonical signed pairs.
          assert(ok, message); assert(environment.writes == 1 and #environment.emitted == 99+5+4+1+2+1 and environment.emitted[1].enabled == false)
          ok, message, environment = missing_active_space_age_binding()
          assert(not ok and tostring(message):find("missing required recipe casting-iron-gear-wheel", 1, true), tostring(message))
          assert(environment.writes == 0, "active binding wrote before named preflight")
        ''')

    def test_aai_f210_presentations_match_both_published_native_captures(self):
        facts = json.loads((ROOT / "tests/fixtures/aai-presentation-f210-captured-facts.json").read_bytes())
        for active_mods in ({"aai-industry": "0.7.5"},
                            {"aai-industry": "0.7.5", "space-age": "2.1.23"}):
            self.lua.globals().aai_mods = lua_table(self.lua, active_mods)
            rows = self.lua.eval("function() return modern.technologies(modern_catalogue.select(aai_mods), config.resolve(defaults())) end")()
            actual = {row["name"]: plain_lua(row) for row in rows.values()}
            for name, expected in facts["icons"].items():
                self.assertEqual(actual[name]["icons"], expected)

    def test_full_modern_catalogue_is_lazy_bounded_and_declares_exact_owners(self):
        self.lua.execute('''
          -- Base construction must not require the inactive Space Age body.
          local space_body = "compatibility.modern_catalogue.space_age"
          package.loaded[space_body] = nil
          package.preload[space_body] = function() error("base selection loaded Space Age catalogue") end
          local base = modern_catalogue.select({})
          assert(base.profile == "base" and #base.definitions == 47
            and #base.continuations == 6 and #base.recipe_patches == 0)
          local base_rows = modern.technologies(base, config.resolve(defaults()))
          assert(#base_rows == 53 and package.loaded[space_body] == nil)
          local ids = {}; for _, row in ipairs(base_rows) do ids[row.name] = row end
          assert(ids["recipe-prod-research_advanced_circuit-1"].effects[1].recipe == "advanced-circuit")
          assert(ids["braking-force-8"].unit.count_formula == "861.51212960553*1.33333^(L-8)")
          assert(ids["inserter-capacity-bonus-8"].effects[1].modifier == 2
            and ids["worker-robots-storage-4"].effects[1].modifier == 1)
          package.preload[space_body] = nil

          local space_mods = {['space-age'] = '2.1.23'}
          local space = modern_catalogue.select(space_mods)
          assert(space.profile == "space-age" and #space.definitions == 62
            and #space.continuations == 6 and #space.recipe_patches == 3)
          local outputs = modern.technologies(space, config.resolve(defaults()))
          local present = {}; for _, row in ipairs(outputs) do present[row.name] = row end
          assert(#outputs == 68+5,"native private main cardinality")
          for _, family in ipairs({"research_low_density_structure","research_plastic","research_processing_unit",
              "research_rocket_fuel","research_steel"}) do
            local paid=present["recipe-prod-"..family.."-1"]
            assert(paid and paid.hidden==true and #paid.effects==0,"private identity became public earning")
          end
          assert(present["recipe-prod-research_artificial_soil-1"].effects[3].change == .05)
          assert(present["research-speed-7"].prerequisites[1] == "research-speed-5")
          local recipes = {['capture-robot-rocket'] = {}, ['ice-platform'] = {}, ['space-platform-foundation'] = {}}
          modern.preflight_recipe_patches(space, {recipe = recipes})
          modern.apply_recipe_patches(space, {recipe = recipes})
          assert(recipes['capture-robot-rocket'].allow_productivity and recipes['ice-platform'].allow_productivity
            and recipes['space-platform-foundation'].allow_productivity)
          space.definitions[1].effects[1].recipe = "foreign"
          assert(modern_catalogue.select(space_mods).definitions[1].effects[1].recipe ~= "foreign")

          -- The runtime admission list is a fresh, named declaration rather
          -- than a scan of output tables. Every declared family has a setting.
          mods = {}
          package.loaded["research.catalogue"] = nil
          local base_declared = require("research.catalogue").declared()
          assert(#base_declared == 54)
          for _, row in ipairs(base_declared) do
            assert(config.resolve(defaults()).streams[row.family] ~= nil)
            assert(row.legacy_binding and row.legacy_binding.source and row.legacy_binding.operation)
          end
          mods = space_mods
          package.loaded["research.catalogue"] = nil
          local space_declared = require("research.catalogue").declared()
          local owners = 0
          for _, row in ipairs(space_declared) do
            if row.ownership_kind == "nativeowner" then
              owners = owners + 1
              assert(row.native_owner_identity == row.id and row.native_admission)
              assert(row.legacy_binding.source == "native-owner"
                and row.legacy_binding.operation == "preserve_native_owner")
            end
          end
          assert(#space_declared == 76 and owners == 5)
        ''')

    def test_electric_energy_preserves_published_manufacturing_tiers_and_not_entity_output(self):
        # T16/T17 ask to extend the existing manufacturing research. The
        # supplied discussion audit's physical-power/storage proposals are
        # not its oracle. Published4.7.2/4.7.3 share this exact authored blob.
        original = read_published_source(ROOT,
            "source/prototypes/streams/productivity.lua",
            "EA66B64C03943A99B877847FD6E3903A099C83AB0333A441A29957C1C2142853").decode()
        literal = self.lua.eval("function(text) return text:match('research_electric_energy%s*=%s*(%b{})') end")(original)
        self.assertIsNotNone(literal)
        # Execute only the finite literal, never the historical stream loader.
        self.lua.execute("historical_energy = " + literal)
        self.lua.execute(r'''
          local extension = require("research.product_target_extension")
          for _, space_age in ipairs({false,true}) do
            for _, percent in ipairs({.10,.22}) do
              local active={base="2.1.23"}
              if space_age then active["space-age"]="2.1.23" end
              local selection=modern_catalogue.select(active)
              local supplied=defaults()
              supplied["ips-effect-per-level-research_electric_energy"]={value=percent*100}
              local values=config.resolve(supplied)
              assert(values.streams.research_electric_energy.effect_percent==percent*100,
                "the retained effect setting did not reach the family")
              local energy
              for _, row in ipairs(modern.technologies(selection,values)) do
                if row.name=="recipe-prod-research_electric_energy-1" then energy=row end
              end
              assert(energy,"authored manufacturing family disappeared")
              local expected,recipes,items={}, {}, {}
              local panels,accumulators={},{}
              for _,group in ipairs(historical_energy.groups) do
                for _,name in ipairs(group.items) do
                  expected[name]=group.change*(percent/.10)
                  recipes[name]={enabled=true,ingredients={{"iron-plate",1}},
                    results={{type="item",name=name,amount=1}}}
                  items[name]={}
                  if name:find("accumulator",1,true) then
                    accumulators[name]={energy_source={buffer_capacity="5MJ",input_flow_limit="300kW",output_flow_limit="300kW"}}
                  else panels[name]={production="60kW"} end
                end
              end
              -- A differently named manufacturing recipe is still covered;
              -- item/product identity, rather than recipe-name coincidence,
              -- is the original extension contract.
              recipes["alternate-matrix-crafting"]={enabled=true,ingredients={{"iron-plate",2}},
                results={{type="item",name="solar-matrix",amount=1}}}
              expected["alternate-matrix-crafting"]=.05*(percent/.10)
              local raw={recipe=recipes,item=items,["solar-panel"]=panels,accumulator=accumulators}
              extension.extend({energy},values,{raw=raw,mods=active})
              local function check(effects)
                local seen,count={},0
                for _,effect in ipairs(effects) do
                  assert(effect.type=="change-recipe-productivity","manufacturing research changed a different effect")
                  assert(expected[effect.recipe] and not seen[effect.recipe],"unexpected or duplicate recipe effect")
                  assert(math.abs(effect.change-expected[effect.recipe])<1e-12,
                    "published tier amount changed: "..effect.recipe.." actual="..tostring(effect.change)
                      .." expected="..tostring(expected[effect.recipe]))
                  seen[effect.recipe],count=true,count+1
                end
                assert(count==16,"an authored product tier was dropped")
                for name in pairs(expected) do assert(seen[name],"missing manufacturing recipe: "..name) end
              end
              check(energy.effects)
              for _,prototype in pairs(panels) do assert(prototype.production=="60kW") end
              for _,prototype in pairs(accumulators) do
                assert(prototype.energy_source.buffer_capacity=="5MJ"
                  and prototype.energy_source.input_flow_limit=="300kW"
                  and prototype.energy_source.output_flow_limit=="300kW")
              end
              -- Negative controls reject the proposed full-rate replacement,
              -- omission of the third SE tier and a duplicate Matrix effect.
              local first,last
              for i,e in ipairs(energy.effects) do
                if e.recipe=="solar-matrix" then first=i end
                if e.recipe=="se-space-solar-panel-3" then last=i end
              end
              assert(first and last)
              local saved=energy.effects[first].change
              energy.effects[first].change=percent
              assert(not pcall(check,energy.effects));energy.effects[first].change=saved
              local removed=table.remove(energy.effects,last)
              assert(not pcall(check,energy.effects));table.insert(energy.effects,last,removed)
              energy.effects[#energy.effects+1]=energy.effects[first]
              assert(not pcall(check,energy.effects));energy.effects[#energy.effects]=nil
              check(energy.effects)
            end
          end
        ''')

    def test_mining_effects_preserve_published_denial_policy_without_granting_recipe_permissions(self):
        # Original permission runner at v4.7.3 (a502c05016d2d56b9961c46b4441f1cf455aec78)
        # independently pins these weights to the v4.2.2/v4.3.0 declarations.
        self.lua.execute(r'''
          local extension = require("research.product_target_extension")
          for _, space_age in ipairs({false, true}) do
            local active = {base="2.1.23"}
            if space_age then active["space-age"] = "2.1.23" end
            local selection = modern_catalogue.select(active)
            local values = config.resolve(defaults())
            local mining
            for _, row in ipairs(modern.technologies(selection, values)) do
              if row.name == "recipe-prod-research_mining_drill-1" then mining = row end
            end
            assert(mining, "published mining family disappeared")
            local recipes, items = {}, {}
            local expected = {['burner-mining-drill']=.20, ['electric-mining-drill']=.10,
              ['big-mining-drill']=.05, ['se-core-miner-drill']=.05,
              ['omega-drill']=.05, ['omega-tau']=.05, ['foreign-mining-drill']=.05}
            for name in pairs(expected) do
              recipes[name] = {enabled=true, ingredients={{"ore",1}},
                results={{type="item", name=name, amount=1}},
                allow_productivity=false, maximum_productivity=0, foreign={owner=name}}
              items[name] = {}
            end
            recipes['ore-yield'] = {ingredients={}, results={{type="item",name="iron-ore",amount=1}}}
            for _, name in ipairs({'capture-robot-rocket','ice-platform','space-platform-foundation'}) do
              recipes[name] = {allow_productivity=false}
            end
            local raw = {recipe=recipes, item=items}
            modern.preflight_recipe_patches(selection, raw)
            modern.apply_recipe_patches(selection, raw)
            extension.extend({mining}, values, {raw=raw, mods=active})
            local emitted = {}
            for _, effect in ipairs(mining.effects) do
              assert(effect.type == "change-recipe-productivity")
              assert(expected[effect.recipe] and not emitted[effect.recipe], "unexpected/duplicate drill effect")
              emitted[effect.recipe] = effect.change
            end
            assert(#mining.effects == 7, "published denied drill recipe effect was lost")
            for name, change in pairs(expected) do
              assert(emitted[name] and math.abs(emitted[name]-change)<1e-12, name)
              assert(recipes[name].allow_productivity == false and recipes[name].maximum_productivity == 0,
                "mining research granted upstream recipe permission")
              assert(recipes[name].foreign.owner == name)
            end
            assert(recipes['ore-yield'].allow_productivity == nil)
          end
        ''')

    def test_space_age_recipe_permissions_have_exact_scope_and_preflight_before_writes(self):
        # Port the three positive permissions from the historical 3d65d3c3 fixture;
        # normal/expensive recipe variants belong to its retired harness, not 2.x.
        self.lua.execute(r'''
          local names = {'capture-robot-rocket','ice-platform','space-platform-foundation'}
          local function recipes()
            local out = {['electric-mining-drill']={allow_productivity=false},
              foreign={allow_productivity=false, maximum_productivity=0}}
            for _, name in ipairs(names) do
              out[name] = {allow_productivity=false, maximum_productivity=7, foreign={owner=name}}
            end
            return out
          end
          local base = modern_catalogue.select({base="2.1.23"})
          local base_raw = {recipe=recipes()}
          modern.preflight_recipe_patches(base, base_raw)
          modern.apply_recipe_patches(base, base_raw)
          for _, recipe in pairs(base_raw.recipe) do assert(recipe.allow_productivity == false) end
          local space = modern_catalogue.select({base="2.1.23", ['space-age']="2.1.23"})
          local raw = {recipe=recipes()}
          modern.preflight_recipe_patches(space, raw)
          modern.apply_recipe_patches(space, raw)
          for _, name in ipairs(names) do
            assert(raw.recipe[name].allow_productivity == true, name)
            assert(raw.recipe[name].maximum_productivity == 7 and raw.recipe[name].foreign.owner == name)
          end
          assert(raw.recipe.foreign.allow_productivity == false and raw.recipe.foreign.maximum_productivity == 0)
          assert(raw.recipe['electric-mining-drill'].allow_productivity == false)
          for _, missing in ipairs(names) do
            local incomplete = {recipe=recipes()}
            incomplete.recipe[missing] = nil
            local ok, message = pcall(modern.apply_recipe_patches, space, incomplete)
            assert(not ok and tostring(message):find("missing required recipe " .. missing,1,true))
            for _, recipe in pairs(incomplete.recipe) do
              assert(recipe.allow_productivity == false, "partial permission write before refusal")
            end
          end
        ''')

    def test_native_owner_settings_keep_zero_time_as_native_inherit_only_for_active_owners(self):
        self.lua.execute('''
          local function startup_for(configuration)
            local startup = {}
            for _, spec in ipairs(configuration.prototypes()) do startup[spec.name] = {value = spec.default_value} end
            return startup
          end

          mods = {['space-age'] = '2.1.23'}
          package.loaded["research.settings"] = nil
          local space_settings = require("research.settings")
          local startup = startup_for(space_settings)
          startup["ips-research-time-research_low_density_structure"].value = 0
          local space = space_settings.resolve(startup)
          local owner = space.streams.research_low_density_structure
          assert(owner.research_time == 0 and owner.configured.research_time,
            "Space Age native owner lost its documented inherit sentinel")

          mods = {}
          package.loaded["research.settings"] = nil
          local base_settings = require("research.settings")
          startup = startup_for(base_settings)
          startup["ips-research-time-research_low_density_structure"].value = 0
          local base = base_settings.resolve(startup)
          assert(base.streams.research_low_density_structure.research_time == 60
            and base.streams.research_low_density_structure.configured.research_time,
            "ordinary emitted research changed the zero-time meaning")
        ''')

    def test_native_owner_patches_are_atomic_profile_bound_and_preserve_unowned_fields(self):
        self.lua.execute('''
          local function owner_fixture(definitions)
            local owners = {}
            for _, definition in ipairs(definitions) do
              local effects = {{type = "foreign-effect", recipe = "foreign", change = 7}}
              for _, recipe in ipairs(definition.admission.recipes) do
                effects[#effects + 1] = {type = definition.admission.effect_type, recipe = recipe,
                  change = definition.expected.effect_change}
              end
              owners[definition.id] = {name = definition.id, max_level = definition.expected.max_level,
                unit = {count_formula = definition.expected.count_formula, time = definition.expected.research_time,
                  ingredients = {{"foreign-science", 1}}, foreign_unit_field = "preserve"},
                effects = effects, foreign_top_level_field = "preserve"}
            end
            return owners
          end
          local function owner_values(definitions)
            local values = {streams = {}}
            for _, definition in ipairs(definitions) do
              values.streams[definition.family] = {enabled = true, base_cost = definition.expected.base_cost,
                linear_increment = definition.expected.linear_increment, growth_factor = definition.expected.growth_factor,
                research_time = definition.expected.research_time, effect_percent = definition.expected.effect_change * 100,
                configured = {}}
            end
            return values
          end
          local function assert_named_changes(owner, definition, value)
            assert(owner.foreign_top_level_field == "preserve" and owner.unit.foreign_unit_field == "preserve")
            assert(owner.effects[1].type == "foreign-effect" and owner.effects[1].change == 7)
            local named = {}
            for _, effect in ipairs(owner.effects) do named[effect.recipe] = effect end
            for _, recipe in ipairs(definition.admission.recipes) do
              assert(named[recipe].change == value)
            end
          end

          local space = modern_catalogue.select({['space-age'] = '2.1.23'})
          local owners, values = owner_fixture(space.native_owners), owner_values(space.native_owners)
          for _, definition in ipairs(space.native_owners) do
            values.streams[definition.family].effect_percent = 20
            values.streams[definition.family].configured.effect_percent = true
          end
          local first = space.native_owners[1]
          values.streams[first.family].base_cost = 200
          values.streams[first.family].linear_increment = 3
          values.streams[first.family].growth_factor = 2
          values.streams[first.family].research_time = 0
          values.streams[first.family].configured.base_cost = true
          values.streams[first.family].configured.linear_increment = true
          values.streams[first.family].configured.research_time = true
          values.streams[first.family].max_level = 7
          values.streams[first.family].configured.max_level = true
          local second = space.native_owners[2]
          values.streams[second.family].research_time = 123
          values.streams[second.family].configured.research_time = true
          local original_unit, original_effects = owners[first.id].unit, owners[first.id].effects
          local patches = modern.preflight_native_owner_patches(space, {technology = owners}, values)
          assert(#patches == 5 and owners[first.id].unit == original_unit and owners[first.id].effects == original_effects)
          modern.apply_native_owner_patches(patches)
          assert(owners[first.id].unit.count_formula == "(200+3*(L-1))*2^(L-1)"
            and owners[first.id].unit.time == 60 and owners[first.id].unit ~= original_unit
            and owners[first.id].max_level == "infinite")
          assert(owners[second.id].unit.time == 123, "positive owner research time was not applied")
          for _, definition in ipairs(space.native_owners) do assert_named_changes(owners[definition.id], definition, .2) end

          -- Every selected patch is checked before any owner table is changed.
          owners, values = owner_fixture(space.native_owners), owner_values(space.native_owners)
          for _, definition in ipairs(space.native_owners) do
            values.streams[definition.family].configured.effect_percent = true
            values.streams[definition.family].effect_percent = 20
          end
          owners[space.native_owners[2].id].effects[2].change = .2
          local ok, message = pcall(modern.preflight_native_owner_patches, space, {technology = owners}, values)
          assert(not ok and tostring(message):find("unexpected effect change", 1, true), tostring(message))
          assert(owners[space.native_owners[1].id].effects[2].change == .1,
            "a later malformed owner allowed an earlier patch")

          -- Disabling an owner preserves the established owner even when a
          -- stale non-default setting value is also present.
          owners, values = owner_fixture(space.native_owners), owner_values(space.native_owners)
          values.streams[first.family].enabled = false
          values.streams[first.family].effect_percent = 20
          values.streams[first.family].configured.effect_percent = true
          owners[first.id].unit.count_formula = "foreign-owner-formula"
          patches = modern.preflight_native_owner_patches(space, {technology = owners}, values)
          assert(#patches == 0 and owners[first.id].unit.count_formula == "foreign-owner-formula")

          local k2mods = {['space-age'] = '2.1.23', Krastorio2 = '2.1.4',
            ['Krastorio2-spaced-out'] = '2.0.19', Krastorio2Assets = '2.1.0', ['k2so-assets'] = '1.0.7'}
          local k2 = modern_catalogue.select(k2mods)
          owners, values = owner_fixture(k2.native_owners), owner_values(k2.native_owners)
          for _, definition in ipairs(k2.native_owners) do
            values.streams[definition.family].effect_percent = 25
            values.streams[definition.family].configured.effect_percent = true
          end
          modern.apply_native_owner_patches(modern.preflight_native_owner_patches(k2, {technology = owners}, values))
          assert(#k2.native_owners == 4 and owners["steel-plate-productivity"] == nil)
          for _, definition in ipairs(k2.native_owners) do assert_named_changes(owners[definition.id], definition, .25) end
        ''')

    def test_data_final_preflights_nondefault_native_owners_before_emitting(self):
        self.lua.execute('''
          local function add_native_owners(environment, definitions)
            for _, definition in ipairs(definitions) do
              local effects = {}
              for _, recipe in ipairs(definition.admission.recipes) do
                effects[#effects + 1] = {type = definition.admission.effect_type, recipe = recipe,
                  change = definition.expected.effect_change}
              end
              environment.raw.technology[definition.id] = {max_level = definition.expected.max_level,
                unit = {count_formula = definition.expected.count_formula, time = definition.expected.research_time}, effects = effects}
            end
          end
          mods = {['space-age'] = '2.1.23'}
          package.loaded["research.settings"] = nil
          local space_settings = require("research.settings")
          local startup, selected = {}, modern_catalogue.select(mods)
          for _, spec in ipairs(space_settings.prototypes()) do startup[spec.name] = {value = spec.default_value} end
          startup["ips-effect-per-level-research_low_density_structure"].value = 20
          startup["ips-effect-per-level-research_plastic"].value = 20
          local environment = full_world(mods)
          add_native_owners(environment, selected.native_owners)
          environment.raw.technology["plastic-bar-productivity"].effects[1].change = .2
          settings, data, helpers, log = {startup = startup}, environment, nil, function() end
          local ok, message = pcall(dofile, data_final_path)
          assert(not ok and tostring(message):find("native-owner preflight", 1, true), tostring(message))
          assert(environment.writes == 0, "native-owner failure emitted technologies")
          assert(environment.raw.technology["low-density-structure-productivity"].effects[1].change == .1,
            "native-owner failure applied an earlier owner patch")
        ''')

    def test_complete_data_final_accepts_named_science_replacement_without_dangling_effects(self):
        self.lua.globals().named_replacement_fixture = (
            ROOT / "tests/fixtures/named-science-replacement").as_posix()
        self.lua.execute('''
          mods = {['space-age']='2.1.23'}
          package.loaded["research.settings"] = nil
          local startup = {}
          for _, spec in ipairs(require("research.settings").prototypes()) do
            startup[spec.name] = {value=spec.default_value}
          end
          startup["mir-science-pack-ingredient-policy"].value = "all"
          settings, data, helpers, log = {startup=startup}, full_world(mods), nil, function() end
          data.raw.item['iron-plate'] = {type='item', name='iron-plate'}
          table.deepcopy = function(value)
            if type(value) ~= "table" then return value end
            local out = {}; for key, child in pairs(value) do out[key] = table.deepcopy(child) end
            return out
          end
          function data:extend(rows)
            self.writes = self.writes + 1; self.emitted = rows
            for _, row in ipairs(rows) do
              self.raw[row.type] = self.raw[row.type] or {}
              assert(self.raw[row.type][row.name] == nil, "duplicate publication")
              self.raw[row.type][row.name] = row
            end
          end
          dofile(named_replacement_fixture .. "/data-updates.lua")
          data.writes, data.emitted = 0, nil
          local ok, message = pcall(dofile, data_final_path)
          assert(ok, tostring(message))
          assert(data.writes == 1, "catalogue was not published once")
          dofile(named_replacement_fixture .. "/data-final-fixes.lua")
          local science = data.raw.technology['recipe-prod-research_science_pack_productivity-1']
          assert(science and science.enabled ~= false and #science.effects == 13)
          local recipes = {}
          for _, row in ipairs(data.emitted) do
            for _, effect in ipairs(row.effects or {}) do
              if effect.type == 'change-recipe-productivity' then
                assert(data.raw.recipe[effect.recipe], 'dangling recipe effect ' .. effect.recipe)
              end
            end
          end
          for _, effect in ipairs(science.effects) do
            recipes[effect.recipe] = true
            assert(effect.change == .1, 'replacement changed authored productivity')
          end
          assert(not recipes['electromagnetic-science-pack'])
          assert(recipes['a-mir473-circular-electromagnetic-science']
            and recipes['z-mir473-seeded-electromagnetic-science'])
        ''')

    def test_missing_last_recipe_keeps_disabled_owned_identity(self):
        self.lua.execute('''
          settings, mods, helpers, log = {startup=defaults()}, {}, nil, function() end
          data = full_world(mods)
          data.raw.recipe['engine-unit'] = nil
          local foreign = {enabled=true, effects={{type='change-recipe-productivity',
            recipe='foreign-missing-recipe', change=.7}, {type='unlock-recipe',recipe='copper-cable'}}}
          data.raw.technology['unrelated-foreign-research'] = foreign
          local ok, message = pcall(dofile, data_final_path)
          assert(ok, tostring(message))
          assert(data.writes == 1)
          local found = false
          for _, row in ipairs(data.emitted) do
            if row.name == 'recipe-prod-research_engine-1' then
              found = true
              assert(row.enabled == false and #row.effects == 0,
                'missing target dropped its historical identity or left empty research enabled')
            end
          end
          assert(found and data.raw.technology['unrelated-foreign-research'] == foreign)
          assert(foreign.enabled and foreign.effects[1].recipe == 'foreign-missing-recipe'
            and foreign.effects[1].change == .7, 'foreign technology was changed')
          assert(#foreign.effects == 2 and foreign.effects[2].type == 'unlock-recipe'
            and foreign.effects[2].recipe == 'copper-cable', 'valid foreign unlock was lost')
        ''')

    def test_missing_module_recipe_omits_only_its_hidden_historical_holder(self):
        self.lua.execute('''
          settings, mods, helpers, log = {startup=defaults()}, {}, nil, function() end
          data = full_world(mods)
          data.raw.recipe['efficiency-module'] = nil
          local before = data.raw.recipe['speed-module']
          assert(dofile(data_final_path) == nil and data.writes == 1)
          local ids = {}
          for _, row in ipairs(data.emitted) do ids[row.name] = row end
          assert(ids['mir-legacy-module-credit-efficiency-module'] == nil)
          for _, recipe in ipairs({'speed-module', 'productivity-module'}) do
            local holder = ids['mir-legacy-module-credit-' .. recipe]
            assert(holder.hidden and holder.enabled == false and holder.effects[1].change == .01)
          end
          assert(data.raw.recipe['speed-module'] == before)
          for _, row in ipairs(data.emitted) do
            for _, effect in ipairs(row.effects or {}) do
              assert(effect.type ~= 'change-recipe-productivity'
                or effect.recipe ~= 'efficiency-module', row.name)
            end
          end
        ''')

    def test_missing_cannon_category_omits_only_the_optional_legacy_holder_without_mutating_the_public_rocket_row(self):
        self.lua.execute('''
          local function row_by_name(rows, name)
            for _, row in ipairs(rows) do if row.name == name then return row end end
            return nil
          end
          local function same(left, right)
            if type(left) ~= type(right) then return false end
            if type(left) ~= "table" then return left == right end
            for key, value in pairs(left) do if not same(value, right[key]) then return false end end
            for key, value in pairs(right) do if not same(value, left[key]) then return false end end
            return true
          end
          settings, mods, helpers, log = {startup=defaults()}, {}, nil, function() end
          data = full_world(mods)
          assert(dofile(data_final_path) == nil and data.writes == 1)
          local expected = row_by_name(data.emitted, 'recipe-prod-research_rocket_shooting_speed-1')
          assert(expected and expected.effects[1].ammo_category == 'rocket')

          data = full_world(mods)
          data.raw['ammo-category']['cannon-shell'] = nil
          assert(dofile(data_final_path) == nil and data.writes == 1)
          local rocket = row_by_name(data.emitted, 'recipe-prod-research_rocket_shooting_speed-1')
          assert(same(rocket, expected), 'missing cannon category changed public rocket output')
          assert(row_by_name(data.emitted, 'mir-legacy-cannon-credit-rocket-shooting-speed') == nil,
            'missing cannon category emitted an invalid detached holder')
        ''')

    def test_disabled_modern_module_main_emits_exact_holders_and_runtime_credit_preserves_public_state(self):
        self.lua.execute('''
          mods = {}
          local startup, environment = defaults(), full_world(mods)
          startup["ips-enable-research_modules"].value = false
          settings, data, helpers, log = {startup=startup}, environment, nil, function() end
          assert(dofile(data_final_path) == nil and environment.writes == 1)
          local rows = {}
          for _, row in ipairs(environment.emitted) do rows[row.name] = row end
          local main = rows["recipe-prod-research_modules-1"]
          assert(main and main.enabled == false and main.max_level == "infinite" and #main.effects == 9,
            "disabled module main differs")
          local holder_ids = {"mir-legacy-module-credit-speed-module", "mir-legacy-module-credit-productivity-module",
            "mir-legacy-module-credit-efficiency-module"}
          for _, id in ipairs(holder_ids) do
            local holder = rows[id]
            assert(holder and holder.hidden == true and holder.enabled == false and holder.visible_when_disabled == false
              and holder.max_level == "infinite" and #holder.effects == 1 and holder.effects[1].change == .01,
              "disabled module holder differs: " .. id)
          end

          local function runtime_technology(row, level, researched)
            local ingredients = {}
            for index, ingredient in ipairs(row.unit.ingredients) do
              ingredients[index] = {name=ingredient[1], amount=ingredient[2]}
            end
            return {valid=true, name=row.name, level=level, researched=researched, enabled=row.enabled ~= false,
              visible_when_disabled=row.visible_when_disabled == true, saved_progress=.27,
              research_unit_count=row.unit.count, research_unit_energy=row.unit.time * 60,
              research_unit_ingredients=ingredients, prototype={name=row.name, level=row.level,
                max_level=row.max_level == "infinite" and 4294967295 or row.max_level, hidden=row.hidden == true,
                enabled=row.enabled ~= false, visible_when_disabled=row.visible_when_disabled == true,
                upgrade=row.upgrade == true, effects=row.effects}}
          end
          local technologies = {[main.name]=runtime_technology(main, 3, false)}
          for _, id in ipairs(holder_ids) do technologies[id] = runtime_technology(rows[id], 1, false) end
          local force = {valid=true, index=1, technologies=technologies, research_queue={"preserved"}, research_progress=.42}
          game = {forces={player=force}}
          local candidate_version = require("platform.target").distribution_version
          script = {active_mods={base="2.1.23", ["more-infinite-research"]=candidate_version}}
          package.loaded["runtime.legacy_module_credits"] = nil
          local credits = require("runtime.legacy_module_credits")
          local event = {mod_changes={ ["more-infinite-research"]={old_version="1.1.0", new_version=candidate_version}}}
          local plan = credits.preflight(event)
          assert(plan and plan.target == "f210" and #plan.forces == 1)
          assert(credits.apply(plan) == true)
          local live_main = technologies[main.name]
          assert(live_main.level == 3 and live_main.researched == false and live_main.enabled == false
            and live_main.saved_progress == .27 and force.research_queue[1] == "preserved" and force.research_progress == .42,
            "legacy credit changed disabled public module state")
          for _, id in ipairs(holder_ids) do
            local holder = technologies[id]
            assert(holder.level == 3 and holder.enabled == false and holder.visible_when_disabled == false,
              "legacy holder was not credited without public enablement")
          end
        ''')

    def test_data_final_keeps_malformed_missing_effects_for_generator_preflight(self):
        self.lua.execute('''
          local function refuse(effect, expected)
            local original = modern.technologies
            modern.technologies = function(selection, values)
              local rows = original(selection, values)
              for _, row in ipairs(rows) do
                if row.name == 'recipe-prod-research_engine-1' then
                  row.effects[#row.effects + 1] = effect
                  return rows
                end
              end
              error('missing owned engine row')
            end
            settings, mods, data, helpers, log = {startup=defaults()}, {}, full_world({}), nil, function() end
            local ok, message = pcall(dofile, data_final_path)
            modern.technologies = original
            assert(not ok and tostring(message):find(expected, 1, true), tostring(message))
            assert(data.writes == 0, 'malformed owned effect reached publication')
          end

          refuse({}, 'has an invalid effect')
          refuse({type='change-recipe-productivity', recipe='', change=.1}, 'missing recipe effect target')
          refuse({type='change-recipe-productivity', recipe=7, change=.1}, 'missing recipe effect target')
          refuse({type='change-recipe-productivity', recipe='missing-valid-string-target', change=0/0},
            'missing recipe effect target')
          refuse({type='change-recipe-productivity', recipe='missing-valid-string-target', change='invalid'},
            'missing recipe effect target')
          refuse({type='change-recipe-productivity', recipe='missing-valid-string-target', change=.1, modifier=0/0},
            'has a nonfinite modifier')
        ''')

    def test_science_policy_is_applied_to_the_whole_owned_catalogue_before_publication(self):
        self.lua.execute('''
          settings, mods, helpers, log = {startup=defaults()}, {}, nil, function() end
          settings.startup["ips-require-space-gate"].value = true
          settings.startup["mir-science-pack-ingredient-policy"].value = "space"
          data = full_world(mods)
          local foreign = setmetatable({}, {__index=function() error("foreign research inspected") end})
          data.raw.technology["Space-Lab-Research-61"] = foreign
          local reads = 0
          local labs = data.raw.lab
          data.raw.lab = setmetatable({}, {__pairs=function()
            reads = reads + 1; return next,labs,nil
          end})
          assert(dofile(data_final_path) == nil and data.writes == 1 and #data.emitted == 78+10+1+2+1)
          -- The retained science-pack family uses its existing bounded
          -- lab-input product binding plus the policy pass: no foreign
          -- technology read is introduced.
          assert(reads == 2 and data.raw.technology["Space-Lab-Research-61"] == foreign)
          for _, row in ipairs(data.emitted) do
            if row.name:sub(1, 18) == "mir-native-credit-"
                or row.name:sub(1, 25) == "mir-legacy-module-credit-"
                or row.name == "mir-legacy-cannon-credit-rocket-shooting-speed" then
              -- Private native holders are not player research. They retain
              -- their isolated one-pack mechanism unit rather than inheriting
              -- the public science policy checked below.
              assert(row.hidden and row.enabled == false and row.visible_when_disabled == false
                and #row.unit.ingredients == 1 and row.unit.ingredients[1][1] == "automation-science-pack")
            elseif row.name == "mir-worker-storage-head-4" or row.name == "mir-worker-storage-provider-credit-4" then
              -- Both native bookkeeping technologies use the same one-pack
              -- unit, independently of ordinary player science selection.
              local modifier = row.name == "mir-worker-storage-head-4" and -1 or 1
              assert(row.hidden and row.enabled == false and row.visible_when_disabled == false
                and row.max_level == "infinite" and #row.effects == 1
                and row.effects[1].type == "worker-robot-storage" and row.effects[1].modifier == modifier
                and row.ignore_tech_cost_multiplier == true
                and row.unit.count == 1 and row.unit.time == 1 and #row.unit.ingredients == 1
                and row.unit.ingredients[1][1] == "automation-science-pack"
                and row.unit.ingredients[1][2] == 1 and #row.prerequisites == 0)
            else
              local pack, gate = false, false
              for _, ingredient in ipairs(row.unit.ingredients) do pack = pack or ingredient[1] == "space-science-pack" end
              for _, name in ipairs(row.prerequisites) do gate = gate or name == "space-science-pack" end
              assert(pack and gate and (row.enabled ~= false or row.name == "mir-worker-storage-preservation-4"), row.name)
            end
          end
        ''')

    def test_lab_skip_retains_disabled_owned_identities_and_foreign_research(self):
        self.lua.execute('''
          settings, mods, helpers, log = {startup=defaults()}, {}, nil, function() end
          settings.startup["mir-lab-incompatibility-policy"].value = "skip"
          data = full_world(mods)
          data.raw.lab = {restricted={inputs={"automation-science-pack"}}}
          local foreign = {enabled=true,foreign=77}
          data.raw.technology["foreign"] = foreign
          assert(dofile(data_final_path) == nil and data.writes == 1 and #data.emitted == 78+10+1+2+1)
          for _, row in ipairs(data.emitted) do assert(row.enabled == false and #row.unit.ingredients > 0) end
          assert(data.raw.technology.foreign == foreign and foreign.enabled and foreign.foreign == 77)
        ''')

    def test_k2so_material_rows_receive_common_all_official_science_and_lab_disablement(self):
        self.lua.execute('''
          mods = {['space-age'] = '2.1.23', Krastorio2 = '2.1.4',
            ['Krastorio2-spaced-out'] = '2.0.19', Krastorio2Assets = '2.1.0', ['k2so-assets'] = '1.0.7'}
          package.loaded["research.settings"] = nil
          local k2settings, startup = require("research.settings"), {}
          for _, spec in ipairs(k2settings.prototypes()) do startup[spec.name] = {value = spec.default_value} end
          startup["mir-science-pack-ingredient-policy"].value = "all-official"
          startup["mir-lab-incompatibility-policy"].value = "skip"
          local environment = full_world(mods)
          environment.raw.lab = {restricted = {inputs = {"automation-science-pack"}}}
          settings, data, helpers, log = {startup = startup}, environment, nil, function() end
          assert(dofile(data_final_path) == nil and environment.writes == 1)
          local wanted = {
            ["recipe-prod-research_material_rare_metals-1"] = true,
            ["recipe-prod-research_material_silicon-1"] = true,
            ["recipe-prod-research_material_glass-1"] = true,
            ["recipe-prod-research_material_rare_metals-4"] = true,
            ["recipe-prod-research_material_silicon-4"] = true,
            ["recipe-prod-research_material_glass-4"] = true,
          }
          local seen = 0
          for _, row in ipairs(environment.emitted) do
            if wanted[row.name] then
              -- The selected K2 phase retains its own exact early vector
              -- under all-official policy. The restricted lab must still
              -- pass through the common skip disposition rather than leave
              -- this appended row enabled.
              assert(row.enabled == false and #row.unit.ingredients > 0,
                row.name .. " bypassed common science/lab policy")
              seen = seen + 1
            end
          end
          assert(seen == 6)
          package.loaded["research.settings"] = nil
          mods = nil
        ''')

    def test_k2so_material_native_stage_keeps_three_levels_while_runtime_caps_remain_named(self):
        self.lua.execute('''
          mods = {['space-age'] = '2.1.23', Krastorio2 = '2.1.4',
            ['Krastorio2-spaced-out'] = '2.0.19', Krastorio2Assets = '2.1.0', ['k2so-assets'] = '1.0.7'}
          package.loaded["research.settings"] = nil
          local k2settings, startup = require("research.settings"), {}
          for _, spec in ipairs(k2settings.prototypes()) do startup[spec.name] = {value = spec.default_value} end
          startup["ips-max-level-research_material_rare_metals"].value = 1
          startup["ips-max-level-research_material_silicon"].value = 2
          startup["ips-max-level-research_material_glass"].value = 3
          local environment = full_world(mods)
          settings, data, helpers, log = {startup = startup}, environment, nil, function() end
          assert(dofile(data_final_path) == nil and environment.writes == 1)
          local generated = {}; for _, row in ipairs(environment.emitted) do generated[row.name] = row end
          for _, id in ipairs({"recipe-prod-research_material_rare_metals-1",
              "recipe-prod-research_material_silicon-1", "recipe-prod-research_material_glass-1"}) do
            assert(generated[id] and generated[id].max_level == 3, id .. " truncated native earned levels")
          end

          package.loaded["research.catalogue"] = nil
          local declared, count = require("research.catalogue").declared(), 0
          for _, row in ipairs(declared) do
            if row.id == "recipe-prod-research_material_rare_metals-1"
              or row.id == "recipe-prod-research_material_silicon-1"
              or row.id == "recipe-prod-research_material_glass-1" then
              assert(row.ownership_kind == "authored_generated" and row.cap_setting == "ips-max-level-" .. row.family)
              count = count + 1
            end
          end
          assert(count == 3, "runtime caps catalogue lost or duplicated a material identity")
          package.loaded["research.settings"] = nil
          mods = nil
        ''')

    def test_weapon_speed_overlap_requires_an_enabled_positive_direct_replacement(self):
        self.lua.execute('''
          local function outputs(value, enabled, selected_id)
            local direct = {name = "recipe-prod-direct-1",
              effects = {{type = "gun-speed", ammo_category = "bullet", modifier = value}}}
            if not enabled then direct.enabled = false end
            return {
              direct,
              {name = selected_id, effects = {
                {type = "gun-speed", ammo_category = "bullet", modifier = .4},
                {type = "gun-speed", ammo_category = "shotgun-shell", modifier = .4},
                {type = "laboratory-speed", modifier = .1},
              }},
              {name = selected_id == "weapon-shooting-speed-7" and "weapon-shooting-speed-9"
                or "weapon-shooting-speed-7", effects = {
                {type = "gun-speed", ammo_category = "bullet", modifier = .7},
              }},
            }
          end
          local selection = {definitions = {{key = "direct", family = "research_cannon_shooting_speed"}}}
          local function values(mode, enabled)
            return {options = {["mir-adjust-vanilla-weapon-speed-techs"] = mode},
              streams = {research_cannon_shooting_speed = {enabled = enabled}}}
          end
          for _, id in ipairs({"weapon-shooting-speed-7", "weapon-shooting-speed-8", "weapon-shooting-speed-9"}) do
            selection.continuations = {{id=id, family="weapon-shooting-speed"}}
            local rows = outputs(.1, true, id)
            modern.apply_weapon_speed_overlap(selection, rows, values("off", true))
            assert(#rows[2].effects == 3)
            for _, mode in ipairs({"only-when-dedicated-tech-enabled", "always"}) do
              rows = outputs(.1, true, id)
              modern.apply_weapon_speed_overlap(selection, rows, values(mode, true))
              assert(#rows[2].effects == 2 and rows[2].effects[1].ammo_category == "shotgun-shell"
                and rows[2].effects[2].type == "laboratory-speed")
              assert(#rows[3].effects == 1 and rows[3].effects[1].modifier == .7)
            end
            rows = outputs(.1, false, id)
            modern.apply_weapon_speed_overlap(selection, rows, values("always", false))
            assert(#rows[2].effects == 3, "always removed a paid effect without an enabled owner")
            rows = outputs(0, true, id)
            modern.apply_weapon_speed_overlap(selection, rows, values("only-when-dedicated-tech-enabled", true))
            assert(#rows[2].effects == 3, "zero direct effect removed a paid effect")
          end
          selection.continuations = {} -- An external continuation has no MIR-owned row.
          local rows = outputs(.1, true, "weapon-shooting-speed-7")
          modern.apply_weapon_speed_overlap(selection, rows, values("always", true))
          assert(#rows[2].effects == 3, "policy changed a row outside its declared continuation")

          -- The captured defaults have no overlapping direct category, so the
          -- policy is inert for the exact published Base output.
          local selected = modern_catalogue.select({})
          local generated = modern.technologies(selected, config.resolve(defaults()))
          modern.apply_weapon_speed_overlap(selected, generated, config.resolve(defaults()))
          for _, technology in ipairs(generated) do
            if technology.name == "weapon-shooting-speed-7" then
              assert(#technology.effects == 2 and technology.effects[1].ammo_category == "bullet"
                and technology.effects[2].ammo_category == "shotgun-shell")
            end
          end

          local k2mods = {['space-age'] = '2.1.23', Krastorio2 = '2.1.4',
            ['Krastorio2-spaced-out'] = '2.0.19', Krastorio2Assets = '2.1.0', ['k2so-assets'] = '1.0.7'}
          mods = k2mods
          package.loaded["research.settings"] = nil
          local k2settings, startup = require("research.settings"), {}
          for _, spec in ipairs(k2settings.prototypes()) do startup[spec.name] = {value = spec.default_value} end
          selected = modern_catalogue.select(k2mods)
          generated = modern.technologies(selected, k2settings.resolve(startup))
          modern.apply_weapon_speed_overlap(selected, generated, k2settings.resolve(startup))
          for _, technology in ipairs(generated) do
            if technology.name == "weapon-shooting-speed-7" then
              assert(#technology.effects == 7 and technology.effects[1].ammo_category == "bullet"
                and technology.effects[7].ammo_category == "kr-heavy-rocket",
                "unexpected K2 weapon continuation: " .. #technology.effects .. ":"
                  .. tostring(technology.effects[1].ammo_category) .. ":"
                  .. tostring(technology.effects[#technology.effects].ammo_category))
            end
          end
        ''')

    def test_weapon_overlap_preserves_finite_and_numbered_foreign_prototypes(self):
        # Original A20 protects finite5/6 and its transient numbered99 owner.
        # This is a host custody counterexample, not a valid native modpack.
        self.lua.execute('''
          local function clone(value)
            if type(value) ~= "table" then return value end
            local out = {}; for key, child in pairs(value) do out[key] = clone(child) end
            return out
          end
          local function same(expected, actual, path)
            assert(type(expected) == type(actual), path .. " changed type")
            if type(expected) == "table" then
              for key, value in pairs(expected) do same(value, actual[key], path .. "." .. tostring(key)) end
              for key in pairs(actual) do assert(expected[key] ~= nil, path .. " added " .. tostring(key)) end
            else assert(expected == actual, path .. " changed value") end
          end
          for _, mode in ipairs({"off", "only-when-dedicated-tech-enabled", "always"}) do
            for _, prefer in ipairs({false, true}) do
              mods = {base="2.1.23"}; settings = {startup=defaults()}
              settings.startup["mir-adjust-vanilla-weapon-speed-techs"].value = mode
              settings.startup["mir-prefer-this-mod-for-competing-techs"].value = prefer
              helpers, log = nil, function() end
              data = full_world(mods)
              local rows, originals, references = {}, {}, {}
              for _, level in ipairs({5, 6, 99}) do
                local name = "weapon-shooting-speed-" .. level
                local row = {type="technology", name=name, enabled=true,
                  max_level=level == 99 and "infinite" or level,
                  prerequisites={"weapon-shooting-speed-" .. (level-1)},
                  unit={count_formula="123*2^(L-1)", time=37,
                    ingredients={{"automation-science-pack", 2}}},
                  effects={{type="gun-speed", ammo_category="rocket", modifier=.21},
                    {type="gun-speed", ammo_category="cannon-shell", modifier=.37},
                    {type="gun-speed", ammo_category="bullet", modifier=.43}},
                  foreign_marker={level=level, values={false, 0, "untouched"}}}
                data.raw.technology[name], rows[name], originals[name] = row, row, clone(row)
                references[name] = {effects=row.effects, unit=row.unit, prerequisites=row.prerequisites}
              end
              data.writes = 0
              data.extend = function(self, output)
                self.writes = self.writes + 1; self.emitted = output
                for _, row in ipairs(output) do
                  self.raw[row.type] = self.raw[row.type] or {}; self.raw[row.type][row.name] = row
                end
              end
              local ok, message = pcall(dofile, data_final_path)
              assert(not ok and tostring(message):find("weapon-shooting-speed-99",1,true) and data.writes == 0)
              for name, row in pairs(rows) do
                assert(data.raw.technology[name] == row, "replaced foreign prototype " .. name)
                local original = references[name]
                assert(row.effects == original.effects and row.unit == original.unit
                  and row.prerequisites == original.prerequisites, "replaced foreign fields " .. name)
                same(originals[name], row, "foreign " .. name)
              end
              data.raw.technology["weapon-shooting-speed-99"] = nil
              dofile(data_final_path)
              assert(data.writes == 1, "changed publication count")
              for _, level in ipairs({5,6}) do
                local name = "weapon-shooting-speed-" .. level
                assert(data.raw.technology[name] == rows[name])
                same(originals[name], rows[name], "finite " .. name)
              end
            end
          end
          data, mods, settings, helpers, log = nil, nil, nil, nil, nil
        ''')

    def _weapon_coverage_world(self):
        self.lua.execute('''
          function weapon_coverage_case(rocket, cannon, enabled, ingredients, blocked, mode, debug, prefer, visibility)
            local messages={}
            local target=require("platform.target")
            mods={base=target.minimum_base}; settings={startup=defaults()}; helpers=nil
            log=function(message)messages[#messages+1]=message end
            settings.startup["mir-debug-generation-report"].value=debug==true
            settings.startup["mir-prefer-this-mod-for-competing-techs"].value=prefer==true
            settings.startup["mir-adjust-vanilla-weapon-speed-techs"].value=mode or "only-when-dedicated-tech-enabled"
            data=full_world(mods)
            local unit={count=100,time=30,ingredients={{"automation-science-pack",1}}}
            local prerequisite={type="technology",name="weapon-shooting-speed-6",enabled=not blocked,
              hidden=visibility=="gate",prerequisites={},effects={},unit=unit}
            data.raw.technology[prerequisite.name]=prerequisite
            data.raw.recipe["automation-science-pack"]={type="recipe",name="automation-science-pack",enabled=true,
              ingredients={},results={{type="item",name="automation-science-pack",amount=1}}}
            local foreign={type="technology",name="weapon-shooting-speed-7",level=7,max_level="infinite",enabled=enabled,
              icon="__base__/graphics/technology/weapon-shooting-speed-3.png",icon_size=256,
              prerequisites={prerequisite.name},unit={count=100,time=30,ingredients=ingredients or unit.ingredients},
              hidden=visibility=="owner",
              effects={{type="gun-speed",ammo_category="bullet",modifier=.4},
                {type="gun-speed",ammo_category="shotgun-shell",modifier=.4},
                {type="gun-speed",ammo_category="cannon-shell",modifier=cannon}}}
            for _, modifier in ipairs(type(rocket)=="table" and rocket or {rocket}) do
              foreign.effects[#foreign.effects+1]={type="gun-speed",ammo_category="rocket",modifier=modifier}
            end
            data.raw.technology[foreign.name]=foreign
            local function serialize(value)
              if type(value)~="table" then return tostring(value) end
              local keys={};for key in pairs(value)do keys[#keys+1]=key end
              table.sort(keys,function(a,b)return tostring(a)<tostring(b)end)
              local out={};for _,key in ipairs(keys)do out[#out+1]=tostring(key)..":"..serialize(value[key])end
              return "{"..table.concat(out,",").."}"
            end
            local before=serialize(foreign)
            data.writes=0
            data.extend=function(self,rows)
              self.writes=self.writes+1;self.emitted=rows
              for _,row in ipairs(rows)do self.raw[row.type]=self.raw[row.type] or {};self.raw[row.type][row.name]=row end
            end
            dofile(data_final_path)
            assert(data.writes==1 and serialize(foreign)==before,"changed foreign owner or publication count")
            local rows={};for _,row in ipairs(data.emitted)do rows[row.name]=row end
            assert(not rows[foreign.name],"emitted colliding shared tail")
            local rocket_row=assert(rows["recipe-prod-research_rocket_shooting_speed-1"])
            local cannon_row=assert(rows["recipe-prod-research_cannon_shooting_speed-1"])
            for category,row in pairs({rocket=rocket_row,["cannon-shell"]=cannon_row})do
              assert(row.level==1 and row.max_level=="infinite" and #row.effects==1,
                "removed or reshaped historical paid identity")
              assert(row.effects[1].type=="gun-speed" and row.effects[1].ammo_category==category
                and row.effects[1].modifier==.1,"changed earned native bonus")
            end
            return rocket_row,cannon_row,foreign,messages
          end
        ''')

    def test_foreign_weapon_coverage_preserves_paid_rows_and_withholds_only_covered_future_work(self):
        self._weapon_coverage_world()
        self.lua.execute('''
          local rocket,cannon=weapon_coverage_case(.1,.1,true)
          assert(rocket.enabled==false and cannon.enabled==false,"covered MIR future research remains enabled")
          rocket,cannon=weapon_coverage_case(.1,0,true)
          assert(rocket.enabled==false and cannon.enabled~=false,"per-category coverage suppressed useful research")
          rocket,cannon=weapon_coverage_case(.1,.1,true,nil,false,"off")
          assert(rocket.enabled==false and cannon.enabled==false,"off granted custody of a foreign owner")
          rocket,cannon=weapon_coverage_case(.1,.1,true,nil,false,nil,false,true)
          assert(rocket.enabled==false and cannon.enabled==false,"preference granted custody of a foreign owner")
        ''')

    def test_unusable_foreign_weapon_coverage_does_not_withhold_mir_research(self):
        # Install the shared literal input helper without relying on candidate
        # output as an oracle. Each case below opposes a reason to yield.
        self._weapon_coverage_world()
        self.lua.execute('''
          for _,case in ipairs({{0,0,true},{.1,.1,false},{-.1,-.1,true}})do
            local rocket,cannon=weapon_coverage_case(case[1],case[2],case[3])
            assert(rocket.enabled~=false and cannon.enabled~=false,"nonpositive/disabled owner suppressed MIR")
          end
          local rocket,cannon=weapon_coverage_case(.1,.1,true,{{"unknown-pack",1}})
          assert(rocket.enabled~=false and cannon.enabled~=false,"unproven science suppressed MIR")
          rocket,cannon=weapon_coverage_case(.1,.1,true,nil,true)
          assert(rocket.enabled~=false and cannon.enabled~=false,"disabled prerequisite suppressed MIR")
          data=nil
        ''')

    def _both_weapon_coverage_targets(self, checks):
        for target_id, engine in (("f200", "2.0.77"), ("f210", "2.1.23")):
            with self.subTest(target=target_id):
                self.setUp()
                self.lua.globals().coverage_target = target_id
                self.lua.globals().coverage_engine = engine
                self.lua.execute("""
                  local target=require("platform.target")
                  target.id,target.factorio_version,target.minimum_base=
                    coverage_target,coverage_engine:match("^(%d+%.%d+)"),coverage_engine
                  target.cargo_research,target.receiver_limits=coverage_target=="f210",coverage_target=="f210"
                  target.recipe_probability=coverage_target=="f210" and "independent_probability" or "probability"
                  target.distribution_version=target.distribution_version:gsub("210",coverage_target:sub(2),1)
                  package.loaded["research.settings"]=nil
                  config=require("research.settings")
                """)
                self._weapon_coverage_world()
                self.lua.execute(checks)

    def test_mixed_sign_weapon_effects_do_not_hide_dedicated_research_due_to_rounding(self):
        self._both_weapon_coverage_targets("""
          local cases={
            {.1,.4,-.5}, {.1,-.5,.4}, {.4,.1,-.5}, {.4,-.5,.1}, {-.5,.1,.4}, {-.5,.4,.1},
            {.1,.2,-.3}, {.25,-.25}, {-.5,.25},
          }
          for _, modifiers in ipairs(cases) do
            local rocket,cannon=weapon_coverage_case(modifiers,.1,true)
            assert(rocket.enabled~=false,"rounding or nonpositive category hid rocket research")
            assert(cannon.enabled==false,"rocket effects changed independent cannon coverage")
          end
          for _, modifiers in ipairs({{.00000001}, {.125,.125}, {.75,-.25}, {-.25,.75}}) do
            local rocket=weapon_coverage_case(modifiers,.1,true)
            assert(rocket.enabled==false,"unambiguously positive coverage was lost")
          end
        """)

    def test_hidden_foreign_weapon_or_gate_does_not_hide_dedicated_research(self):
        self._both_weapon_coverage_targets("""
          for _, visibility in ipairs({"owner","gate"}) do
            local rocket,cannon=weapon_coverage_case(.1,.1,true,nil,false,nil,false,false,visibility)
            assert(rocket.enabled~=false and cannon.enabled~=false,visibility.." hid dedicated research")
          end
          local rocket,cannon=weapon_coverage_case(.1,.1,true)
          assert(rocket.enabled==false and cannon.enabled==false,"visible positive owner lost coverage")
        """)

    def test_covered_weapon_generation_report_matches_final_disablement(self):
        self._weapon_coverage_world()
        self.lua.execute('''
          local _,_,_,messages=weapon_coverage_case(.1,.1,true,nil,false,nil,true)
          for _,family in ipairs({"rocket","cannon"})do
            local prefix="[more-infinite-research] recipe-prod-research_"..family.."_shooting_speed-1: "
            local found=0
            for _,message in ipairs(messages)do
              if message:sub(1,#prefix)==prefix then
                assert(message:sub(#prefix+1,#prefix+8)=="disabled","generation report describes stale availability")
                found=found+1
              end
            end
            assert(found==1,"missing or duplicate final generation report")
          end
        ''')

    def test_partial_mixed_weapon_coverage_keeps_paid_holders_and_uncovered_progression(self):
        self.lua.execute('''
          local raw=full_world({}).raw
          local owner={type="technology",name="laser-shooting-speed-8",enabled=true,
            prerequisites={},unit={count=100,time=30,ingredients={{"automation-science-pack",1}}},
            effects={{type="gun-speed",ammo_category="laser",modifier=.4},
              {type="gun-speed",ammo_category="tesla",modifier=.5}}}
          local row={type="technology",name="recipe-prod-research_electric_shooting_speed-1",level=1,max_level="infinite",
            unit={count=100,time=30,ingredients={{"automation-science-pack",1}}},
            effects={{type="gun-speed",ammo_category="tesla",modifier=.1},
              {type="gun-speed",ammo_category="electric",modifier=.1}}}
          local effects=row.effects
          local selection={definitions={{key="research_electric_shooting_speed",family="research_electric_shooting_speed"}},
            external_continuations={[owner.name]=owner}}
          local context=require("research.science").prepare{raw=raw,target=require("platform.target"),mods={["space-age"]="2.0.0"}}
          local full=modern.retain_external_weapon_coverage(selection,{row},context)
          assert(row.enabled~=false and #row.effects==1 and row.effects[1].ammo_category=="electric"
            and full.effects==effects and #effects==2
            and effects[1].modifier==.1 and effects[2].modifier==.1,
            "partial coverage lost its complete paid vector or uncovered progression")
          local holders=require("research.native_gun_credit_definitions").technologies(full,row)
          assert(#holders==4 and holders[3].effects[1].modifier==.1 and holders[4].effects[1].modifier==0)
          assert(holders[1].effects[1].modifier==.1 and holders[2].effects[1].modifier==-.1)
          -- A data phase always starts from the authored full vector.
          row.effects=effects
          owner.effects[#owner.effects+1]={type="gun-speed",ammo_category="electric",modifier=.2}
          full=modern.retain_external_weapon_coverage(selection,{row},context)
          assert(row.enabled==false and #row.effects==0 and full.effects==effects and #effects==2,
            "full coverage lost its retained paid vector")
          holders=require("research.native_gun_credit_definitions").technologies(full,row)
          assert(holders[2].effects[1].modifier==0 and holders[4].effects[1].modifier==0)
          row.effects=effects
          row.enabled=nil
          owner.hidden=true
          full=modern.retain_external_weapon_coverage(selection,{row},context)
          assert(row.enabled~=false and #row.effects==2 and full.effects==effects,
            "hidden owner withheld an ordinary electric or Tesla category")
          holders=require("research.native_gun_credit_definitions").technologies(full,row)
          assert(holders[1].effects[1].modifier==.1 and holders[2].effects[1].modifier==-.1
            and holders[3].effects[1].modifier==.1 and holders[4].effects[1].modifier==-.1,
            "restored ordinary categories lost the matched signed paid carriers")
        ''')

    def test_existing_native_continuation_identity_is_preserved_without_mir_collision(self):
        self.lua.execute('''
          local environment = full_world({})
          -- An admitted owner supplies an actual infinite native continuation;
          -- a same-name placeholder is no longer sufficient admission.
          local foreign = {type="technology", name="braking-force-8", marker="owned-by-another-mod",
            max_level="infinite", prerequisites={"braking-force-7"},
            effects={{type="train-braking-force-bonus", modifier=.15}},
            unit={count_formula="1000*2^(L-8)",time=60,ingredients={{"automation-science-pack",1}}}}
          environment.raw.technology[foreign.name] = foreign
          local selection = modern_catalogue.select({}, environment.raw)
          for _, row in ipairs(selection.continuations) do
            assert(row.id ~= foreign.name, "MIR selected a continuation with an existing foreign identity")
          end
          local generated = modern.technologies(selection, config.resolve(defaults()))
          for _, row in ipairs(generated) do
            assert(row.name ~= foreign.name, "MIR emitted the colliding native continuation")
          end
          generator.install(generated, environment)
          assert(environment.writes == 1, "the remaining authored family did not publish once")
          assert(environment.raw.technology[foreign.name] == foreign and foreign.marker == "owned-by-another-mod",
            "MIR changed the existing technology")
          local emitted = {}; for _, row in ipairs(environment.emitted) do emitted[row.name] = true end
          assert(not emitted[foreign.name] and emitted["inserter-capacity-bonus-8"]
            and emitted["research-speed-7"], "collision handling dropped unrelated continuations")

          local py_mods = {pycoalprocessing="3.0.44", pyalienlife="3.0.67", pyhightech="3.0.19"}
          local py_raw = {technology=native_technology_world({[foreign.name]=foreign}),
            item={["automation-science-pack"]={}, ["space-science-pack"]={}},
            lab={fixture={inputs={"automation-science-pack","space-science-pack"}}}}
          py_raw.technology["research-speed-6"].order = "fixture-research-speed"
          py_raw.technology["space-science-pack"] = {}
          local py_selection = modern_catalogue.select(py_mods, py_raw)
          local py_rows = {}; for _, row in ipairs(py_selection.continuations) do py_rows[row.id] = row end
          assert(py_rows[foreign.name] == nil and py_rows["research-speed-7"]
            and py_rows["research-speed-7"].order == "fixture-research-speed",
            "a colliding Py continuation refused or changed the other selected adapter rows")

          local warfare_foreign = {type="technology", name="braking-force-8", marker="foreign warfare owner",
            max_level="infinite", prerequisites={"braking-force-7"},
            effects={{type="train-braking-force-bonus", modifier=.15}},
            unit={count_formula="1000*2^(L-8)",time=60,ingredients={{"automation-science-pack",1}}}}
          local warfare_rows = modern_catalogue.continuations({bobwarfare="1.2.0"}, {
            technology=native_technology_world({[warfare_foreign.name]=warfare_foreign}),
            item={["automation-science-pack"]={}}, lab={fixture={inputs={"automation-science-pack"}}},
          })
          local warfare_by_id = {}; for _, row in ipairs(warfare_rows) do warfare_by_id[row.id] = row end
          assert(warfare_by_id[warfare_foreign.name] == nil and warfare_by_id["laser-shooting-speed-8"],
            "a colliding Bob Warfare override refused or dropped unrelated continuations")

          local other_foreign = {type="technology", name="research-speed-7", marker="unexpected collision"}
          local other_ok, other_error = pcall(modern_catalogue.select, {},
            {technology=native_technology_world({[other_foreign.name]=other_foreign})})
          assert(not other_ok and tostring(other_error):find("research%-speed%-7"),
            "an unapproved continuation collision no longer fails closed")

          script = {active_mods={base="2.1.23"}}
          prototypes = {technology={[foreign.name]=foreign}, get_history=function(kind, name)
            assert(kind == "technology" and name == foreign.name)
            return {created="another-mod", changed={"another-mod", "more-infinite-research"}}
          end}
          package.loaded["research.catalogue"] = nil
          package.loaded["runtime.catalogue"] = nil
          local runtime_rows = require("runtime.catalogue").declared()
          local runtime_ids = {}; for _, row in ipairs(runtime_rows) do runtime_ids[row.id] = true end
          assert(not runtime_ids[foreign.name] and runtime_ids["inserter-capacity-bonus-8"],
            "runtime catalogue still claimed the existing foreign continuation")
        ''')

    def test_runtime_catalogue_preserves_mir_created_continuation_and_excludes_foreign_creators(self):
        self.lua.execute('''
          local environment = full_world({})
          local selection = modern_catalogue.select({}, environment.raw)
          generator.install(modern.technologies(selection, config.resolve(defaults())), environment)
          local emitted
          for _, row in ipairs(environment.emitted) do
            if row.name == "braking-force-8" then emitted = row end
          end
          assert(emitted, "MIR must emit its owned braking continuation before runtime")
          game = setmetatable({}, {__index=function() error("control parsing read game") end})
          storage = setmetatable({}, {
            __index=function() error("catalogue read saved state") end,
            __newindex=function() error("catalogue wrote saved state") end
          })
          local target = require("platform.target")
          for _, id in ipairs({"f200", "f210"}) do
            target.id, target.factorio_version = id, id == "f200" and "2.0" or "2.1"
            target.minimum_base = id == "f200" and "2.0.77" or "2.1.23"
            target.cargo_research = id == "f210"
            target.distribution_version = id == "f200" and "5.0.20001" or "5.0.21001"
            target.recipe_probability = id == "f200" and "probability" or "independent_probability"
            target.receiver_limits = id == "f210"
            for _, space_age in ipairs({false, true}) do
              for _, creator in ipairs({"more-infinite-research", "another-mod", "base"}) do
                local calls = 0
                script = {active_mods={base=target.minimum_base,
                  ["more-infinite-research"]=target.distribution_version, ["another-mod"]="1.0.0"}}
                if space_age then script.active_mods["space-age"] = target.minimum_base end
                local technologies = setmetatable({[emitted.name]=emitted}, {
                  __pairs=function() error("catalogue scanned the prototype domain") end,
                  __newindex=function() error("catalogue wrote prototypes") end
                })
                prototypes = {technology=technologies, get_history=function(kind, name)
                  assert(kind == "technology" and name == emitted.name)
                  calls = calls + 1
                  return {created=creator, changed={creator == "more-infinite-research" and "another-mod"
                    or "more-infinite-research"}}
                end}
                package.loaded["research.catalogue"], package.loaded["runtime.catalogue"] = nil, nil
                local runtime = require("runtime.catalogue")
                for _ = 1, 2 do
                  local present = false
                  for _, row in ipairs(runtime.declared()) do
                    if row.id == emitted.name then present = true end
                  end
                  assert(present == (creator == "more-infinite-research"),
                    "runtime catalogue must distinguish MIR emission from a foreign continuation")
                end
                assert(calls == 1, "creator history must be read once at control parsing")
              end
            end
          end
        ''')

    def test_runtime_catalogue_refuses_unknown_creator_instead_of_guessing_ownership(self):
        self.lua.execute('''
          script = {active_mods={base="2.1.23"}}
          for _, mode in ipairs({"missing-lookup", "missing-history", "missing-creator", "empty-creator"}) do
            prototypes = {technology={["braking-force-8"]={name="braking-force-8"}}}
            if mode ~= "missing-lookup" then
              prototypes.get_history = function()
                if mode == "missing-history" then return nil end
                if mode == "empty-creator" then return {created=""} end
                return {changed={"another-mod"}}
              end
            end
            package.loaded["research.catalogue"], package.loaded["runtime.catalogue"] = nil, nil
            local ok, err = pcall(require, "runtime.catalogue")
            assert(not ok and tostring(err):find("MIR runtime catalogue requires prototype creation history", 1, true),
              "runtime must refuse an unknown creator rather than drop or claim the continuation")
          end
          local calls = 0
          prototypes = {technology={}, get_history=function() calls=calls+1; error("absent prototype queried") end}
          package.loaded["research.catalogue"], package.loaded["runtime.catalogue"] = nil, nil
          require("runtime.catalogue").declared()
          assert(calls == 0, "an absent continuation must not request prototype history")
        ''')

    def test_pipeline_extent_uses_effective_import_and_never_imports_for_defaults(self):
        self.lua.execute('''
          mods={base="2.1.23"}
          settings, data, helpers, log={startup=defaults()}, full_world(mods), nil, function() end
          package.loaded["overrides.pipeline_extent"]=nil
          package.preload["overrides.pipeline_extent"]=function() error("inactive pipeline import") end
          assert(loadfile(data_final_path))()
          assert(package.loaded["overrides.pipeline_extent"] == nil)
          package.preload["overrides.pipeline_extent"]=nil
          data=full_world(mods)
          local box={max_pipeline_extent=321,foreign="keep"}
          data.raw.fixture={a={fluid_box=box}}
          helpers={encode_string=function(value) return value end,
            decode_string=function() return "{}" end, json_to_table=function()
            return {schema=1, settings={["mir-pipeline-extent-multiplier"]="150"}}
          end}
          -- The direct setting remains default: only the effective imported
          -- value activates the independent override.
          settings.startup["mir-settings-profile-import"].value="MIRSET1:payload"
          assert(loadfile(data_final_path))()
          assert(box.max_pipeline_extent == 482 and box.foreign == "keep")
        ''')

    def test_k2so_catalogue_keeps_exact_imersite_stages_and_owners_lazy(self):
        self.lua.execute('''
          local k2_body = "compatibility.modern_catalogue.k2so"
          package.loaded[k2_body] = nil
          package.preload[k2_body] = function() error("inactive K2SO catalogue loaded") end
          assert(modern_catalogue.select({}).profile == "base")
          assert(package.loaded[k2_body] == nil, "base selection loaded K2SO catalogue")
          package.preload[k2_body] = nil

          local k2mods = {['space-age'] = '2.1.23', Krastorio2 = '2.1.4',
            ['Krastorio2-spaced-out'] = '2.0.19', Krastorio2Assets = '2.1.0', ['k2so-assets'] = '1.0.7'}
          assert(modern_catalogue.is_k2so(k2mods) and not modern_catalogue.is_k2so({Krastorio2 = '2.1.4'}))
          local selected = modern_catalogue.select(k2mods)
          assert(selected.profile == "k2so-f210" and selected.k2_imersite
            and #selected.definitions == 62 and #selected.continuations == 6 and #selected.recipe_patches == 3)
          assert(#modern_catalogue.native_owners(k2mods) == 4)
          local has_steel = false
          for _, owner in ipairs(modern_catalogue.native_owners(k2mods)) do
            if owner.id == "steel-plate-productivity" then has_steel = true end
          end
          assert(not has_steel, "K2SO retained the absent steel native-owner admission")
          local owners = {}
          for _, owner in ipairs(modern_catalogue.native_owners(k2mods)) do owners[owner.id] = owner end
          assert(owners["low-density-structure-productivity"].admission.recipes[2] == "casting-low-density-structure")
          assert(owners["plastic-bar-productivity"].admission.recipes[2] == "bioplastic")
          assert(owners["processing-unit-productivity"].admission.recipes[2] == "kr-bio-processing-circuit")
          assert(owners["rocket-fuel-productivity"].admission.recipes[4] == "kr-rocket-fuel-with-hydrogen-chloride")

          mods = k2mods
          package.loaded["research.settings"] = nil
          local k2config = require("research.settings")
          local startup = {}
          for _, spec in ipairs(k2config.prototypes()) do startup[spec.name] = {value = spec.default_value} end
          local visible = {research_material_black_paving=true, research_material_glass=true, research_material_imersite=true,
            research_material_rare_metals=true, research_material_silicon=true, research_material_white_paving=true}
          for _, spec in ipairs(k2config.prototypes()) do
            local family = spec.name:match("^ips%-%a+%-research_material_(.+)$")
            if family and visible["research_material_" .. family] then assert(spec.hidden == nil, spec.name .. " remains hidden") end
          end
          assert(startup["ips-max-level-research_material_imersite"].value == 0)
          local values = k2config.resolve(startup)
          assert(values.streams.research_material_imersite__continuation == values.streams.research_material_imersite)
          package.loaded["research.catalogue"] = nil
          local declared = require("research.catalogue").declared()
          assert(#declared == 83)
          local declared_ids, holder_ids = {}, { ["mir-k2-imersite-staged-state-1"] = true, ["mir-k2-imersite-continuation-state-4"] = true }
          for _, row in ipairs(declared) do
            assert(values.streams[row.family] ~= nil, "catalogue family has no resolved value: " .. row.family)
            assert(row.legacy_binding and row.legacy_binding.source and row.legacy_binding.operation)
            assert(not holder_ids[row.id], "migration holder entered caps catalogue")
            declared_ids[row.id] = row
          end
          assert(declared_ids["recipe-prod-research_material_imersite-1"].cap_setting == "ips-max-level-research_material_imersite")
          assert(declared_ids["recipe-prod-research_material_imersite-4"].family == "research_material_imersite__continuation")
          local expected_material_rows = {
            ["recipe-prod-research_material_rare_metals-1"] = {family="research_material_rare_metals", recipe="kr-rare-metals"},
            ["recipe-prod-research_material_silicon-1"] = {family="research_material_silicon", recipe="kr-silicon"},
            ["recipe-prod-research_material_glass-1"] = {family="research_material_glass", recipe="kr-glass"},
            ["recipe-prod-research_material_rare_metals-4"] = {family="research_material_rare_metals", recipe="kr-rare-metals"},
            ["recipe-prod-research_material_silicon-4"] = {family="research_material_silicon", recipe="kr-silicon"},
            ["recipe-prod-research_material_glass-4"] = {family="research_material_glass", recipe="kr-glass"},
          }
          local material_count = 0
          for id, expected in pairs(expected_material_rows) do
            local row = declared_ids[id]
            assert(row and row.family == expected.family and row.recipe == expected.recipe
              and row.ownership_kind == "authored_generated"
              and row.setting == "ips-enable-" .. expected.family
              and row.cap_setting == "ips-max-level-" .. expected.family
              and row.legacy_binding.source == "generated-stream" and row.legacy_binding.operation == "emit", id)
            material_count = material_count + 1
          end
          assert(material_count == 6, "K2SO runtime catalogue material identity/count")
          local rows = modern.technologies(selected, values)
          assert(#rows == 72+5,"K2SO native private main cardinality")
          local by_id = {}; for _, row in ipairs(rows) do by_id[row.name] = row end
          local early = by_id["recipe-prod-research_material_imersite-1"]
          local continuation = by_id["recipe-prod-research_material_imersite-4"]
          local early_holder = by_id["mir-k2-imersite-staged-state-1"]
          local continuation_holder = by_id["mir-k2-imersite-continuation-state-4"]
          assert(early.level == 1 and early.max_level == 3 and early.effects[1].recipe == "kr-imersite-powder" and early.effects[1].change == .02)
          assert(early.unit.count_formula == "200*2^(L-1)" and early.unit.time == 30)
          assert(continuation.level == 4 and continuation.max_level == "infinite" and continuation.show_levels_info == false
            and continuation.visible_when_disabled and continuation.unit.count_formula == "1600+200*(L-4)")
          assert(continuation.effects[1].recipe == "kr-imersite-powder" and continuation.effects[1].change == .02)
          assert(by_id["laser-shooting-speed-8"].effects[1].modifier == .1
            and by_id["laser-shooting-speed-8"].effects[2].ammo_category == "kr-impulse-rifle")
          assert(by_id["weapon-shooting-speed-7"].effects[1].modifier == .15
            and by_id["weapon-shooting-speed-7"].effects[5].modifier == .2)
          assert(by_id["inserter-capacity-bonus-8"].unit.ingredients[6][1] == "agricultural-science-pack"
            and by_id["worker-robots-storage-4"].unit.ingredients[6][1] == "electromagnetic-science-pack")
          assert(by_id["recipe-prod-research_mining_drill-1"].effects[1].change == .2
            and by_id["recipe-prod-research_mining_drill-1"].effects[4].change == .05)
          assert(early_holder.hidden and early_holder.enabled and not early_holder.upgrade and early_holder.level == 1
            and continuation_holder.hidden and continuation_holder.enabled and not continuation_holder.upgrade and continuation_holder.level == 4)
          assert(early_holder.icon == "__base__/graphics/technology/automation-1.png" and early_holder.icon_size == 256
            and continuation_holder.icon == "__base__/graphics/technology/automation-1.png" and continuation_holder.icon_size == 256)
          assert(early_holder.effects[1].recipe == "kr-imersite-powder" and early_holder.effects[1].change == .02
            and continuation_holder.effects[1].recipe == "kr-imersite-powder" and continuation_holder.effects[1].change == .02)
          local environment = full_world(k2mods)
          generator.install(rows, environment)
          assert(environment.writes == 1 and #environment.emitted == 72+5)
          environment = full_world(k2mods)
          settings, data, helpers, log = {startup = startup}, environment, nil, function() end
          assert(dofile(data_final_path) == nil)
          assert(environment.writes == 1 and #environment.emitted == 106+5+4+1+2+3+1)
          local final_ids, final_count = {}, 0
          for _, row in ipairs(environment.emitted) do
            assert(final_ids[row.name] == nil, "duplicate generated K2SO technology " .. row.name)
            final_ids[row.name], final_count = row, final_count + 1
          end
          assert(final_count == 106+5+4+1+2+3+1)
          assert(final_ids["recipe-prod-research_gears-1"] and final_ids["recipe-prod-research_agricultural_growth_speed-1"]
            and final_ids["recipe-prod-research_spoilage_preservation-1"] and final_ids["recipe-prod-research_material_imersite-4"])
          assert(final_ids["recipe-prod-research_material_rare_metals-1"]
            and final_ids["recipe-prod-research_material_silicon-1"]
            and final_ids["recipe-prod-research_material_glass-1"])

          startup["ips-cost-base-research_material_imersite"].value = 300
          startup["ips-cost-linear-increment-research_material_imersite"].value = 10
          startup["ips-cost-growth-research_material_imersite"].value = 1.5
          startup["ips-research-time-research_material_imersite"].value = 40
          startup["ips-effect-per-level-research_material_imersite"].value = 3.5
          rows = modern.technologies(selected, k2config.resolve(startup)); by_id = {}
          for _, row in ipairs(rows) do by_id[row.name] = row end
          assert(by_id[early.name].unit.count_formula == "(300+10*(L-1))*1.5^(L-1)" and by_id[early.name].effects[1].change == .035)
          assert(by_id[continuation.name].unit.count_formula == "1113.75+300*(L-4)" and by_id[continuation.name].unit.time == 40)
          local contract = require("research.k2_imersite")
          assert(contract.schema == 1 and contract.storage_key == "mir_k2_imersite_state" and contract.effect.change == .02
            and #contract.carriers == 2 and contract.carriers[2].source_id == continuation.name)
          package.loaded["research.settings"] = nil
          mods = nil
        ''')

    def test_k2_authored_structural_routes_obey_action_and_legacy_settings(self):
        self.lua.execute('''
          local selected=modern_catalogue.select({['space-age']='2.1.23',Krastorio2='2.1.4',
            ['Krastorio2-spaced-out']='2.0.19',Krastorio2Assets='2.1.0',['k2so-assets']='1.0.7'})
          local expected={research_belts={['kr-advanced-loader']=true,['kr-loader']=true,
            ['kr-superior-loader']=true,['kr-superior-splitter']=true,
            ['kr-superior-transport-belt']=true,['kr-superior-underground-belt']=true},
            research_inserters={['kr-superior-inserter']=true,['kr-superior-long-inserter']=true}}
          local options={
            {['mir-automatic-productivity-action']='disabled'},
            {['mir-automatic-productivity-action']='preview'},
            {['mir-automatic-compiler-mode']='off'},
            {['mir-automatic-compiler-mode']='report'},
          }
          for _,definition in ipairs(selected.definitions) do
            local removed=expected[definition.key]
            if removed then
              local values=config.resolve(defaults())
              local full=modern.technology(definition,values)
              for _,option in ipairs(options) do
                values.options=option
                local output=modern.technology(definition,values)
                local before,after={},{}
                for _,effect in ipairs(full.effects) do before[effect.recipe]=effect.change end
                for _,effect in ipairs(output.effects) do after[effect.recipe]=effect.change end
                for recipe,change in pairs(before) do
                  assert(after[recipe]==(not removed[recipe] and change or nil),recipe)
                end
                assert(output.name==full.name and output.enabled==full.enabled)
                assert(output.automatic_recipe_targets==nil)
              end
              values.options={['mir-automatic-compiler-mode']='off',['mir-automatic-create-research']=true}
              assert(#modern.technology(definition,values).effects==#full.effects)
            end
          end
        ''')

    def test_first_purchasable_price_and_later_growth_are_independent(self):
        self.lua.execute(r'''
          local costs = require("research.cost")
          local defaults = {entry="last-ratio", growth=1.5, increment=0, time=60, enabled=true, max_level=0}
          local prior = {previous=400, last=600}
          -- Independently calculated pack samples at levels 9, 13, 18 and
          -- total for 8..18. Round only the comparison, never the formula.
          local expected = {
            {{}, "900*1.5^(L-8)", 1350, 6834, 51899, 153896},
            {{growth=1.4}, "900*1.4^(L-8)", 1260, 4840, 26033, 88865},
            {{entry=1200}, "1200*1.5^(L-8)", 1800, 9113, 69198, 205194},
            {{entry=1200,growth=1.4}, "1200*1.4^(L-8)", 1680, 6454, 34711, 118487},
          }
          local function rounded(x) return math.floor(x+.5) end
          for _, trial in ipairs(expected) do
            local row = costs.resolve_curve(8, defaults, trial[1], prior)
            assert(row.formula == trial[2], row.formula)
            local total = 0
            for k=0,10 do
              local price = row.entry*row.growth^k
              total = total+price
              if k==1 then assert(rounded(price)==trial[3]) end
              if k==5 then assert(rounded(price)==trial[4]) end
              if k==10 then assert(rounded(price)==trial[5]) end
            end
            assert(rounded(total)==trial[6])
          end
          local chosen = costs.resolve_curve(8, defaults, {entry=1200,increment=100,max_level=10,time=60},
            prior, {entry="last-ratio",enabled=false,max_level=0})
          assert(chosen.formula=="(900+100*(L-8))*1.5^(L-8)" and chosen.enabled==false and chosen.max_level==0)
          assert(chosen.source.entry=="import" and chosen.source.time=="override" and chosen.source.growth=="default")
          assert(defaults.entry=="last-ratio" and defaults.enabled and prior.previous==400)
          assert(costs.resolve_curve(4, defaults, {entry="last", growth="last-ratio"},
            {previous=800, last=500}).formula=="500")
          assert(costs.resolve_curve(1, defaults, {entry=800, growth=1, increment=50}).formula=="800+50*(L-1)")
          for _, bad in ipairs({{entry=0},{entry=4294967296},{increment=-1},{growth=0},{growth=math.huge},
              {time=0},{max_level=7},{max_level=4294967295},{enabled=0},{unknown=true}}) do
            assert(not pcall(costs.resolve_curve,8,defaults,bad,prior))
          end
          assert(not pcall(costs.resolve_curve,8,defaults,{},nil))
          assert(not pcall(costs.resolve_curve,8,defaults,{}, {previous=0,last=600}))
          assert(not pcall(costs.resolve_curve,8,defaults,{}, {previous=1,last=1000000}))
        ''')

    def test_cost_variants_and_nonfinite(self):
        self.lua.execute('''
          local cost = require("research.cost")
          assert(cost.cost(100, 0, 1) == "100")
          assert(cost.cost(100, 25, 1) == "100+25*(L-1)")
          assert(cost.cost(100, 0, 1.5) == "100*1.5^(L-1)")
          assert(cost.cost(100, 25, 1.5) == "(100+25*(L-1))*1.5^(L-1)")
          assert(not pcall(cost.cost, 100, 0, math.huge))
          assert(not pcall(cost.cost, 0/0, 0, 2))
          assert(not pcall(cost.cost, 100, 0, 1001))
        ''')

    def test_new_shifted_first_price_must_fit_native_research_count(self):
        self.lua.execute(r'''
          local costs=require("research.cost")
          local stream={base_cost=60,linear_increment=0,growth_factor=1}
          assert(costs.continuation(stream,1000001,800,600,true)=="60")
          stream.growth_factor=1.5
          local ok,message=pcall(costs.continuation,stream,1000001,800,600,true)
          assert(not ok and tostring(message):find("first research price is not payable",1,true))
          stream.growth_factor=1
          stream.base_cost=4000000000
          assert(costs.continuation(stream,8,800,600,true)=="4000000000")
          stream.base_cost=5000000000
          ok,message=pcall(costs.continuation,stream,8,800,600,true)
          assert(not ok and tostring(message):find("first research price is not payable",1,true))
          -- An old authored formula retains the published representation.
          assert(costs.continuation(stream,8,800,600)=="5000000000")
        ''')

    def test_continuation_cost_inheritance_uses_the_historical_l1_boundary(self):
        self.lua.execute('''
          local inherited = {base_cost=0, linear_increment=0, growth_factor=3.333333333333}
          assert(cost.continuation(inherited, 8, 600, 400) == "1999.986000042*3.33333^(L-8)")
          local floor = {base_cost=0, linear_increment=0, growth_factor=.5}
          assert(cost.continuation(floor, 8, 600, 400) == "600")
          local named_growth = {base_cost=0, linear_increment=0, growth_factor=0}
          assert(cost.continuation(named_growth, 8, 600, 400) == "900.00004921875*1.5^(L-8)")
          assert(not pcall(cost.continuation, inherited, 8, math.huge, 400))

          local selected, definition = modern_catalogue.select({}), nil
          for _, candidate in ipairs(selected.continuations) do
            if candidate.id == "inserter-capacity-bonus-8" then definition = candidate end
          end
          assert(definition)
          local startup = defaults()
          local output = modern.continuation(definition, config.resolve(startup))
          assert(output.unit.count_formula == "914488.340211249*3.33333^(L-8)")
          assert(output.effects[1].modifier == 2 and output.effects[2].modifier == 4)

          startup["mir-cost-base-inserter-capacity-bonus"].value = 0
          startup["mir-cost-growth-inserter-capacity-bonus"].value = 0
          output = modern.continuation(definition, config.resolve(startup))
          assert(output.unit.count_formula == "900.00004921875*1.5^(L-8)")

          startup["mir-cost-growth-inserter-capacity-bonus"].value = 3.333333333333
          output = modern.continuation(definition, config.resolve(startup))
          assert(output.unit.count_formula == "1999.986000042*3.33333^(L-8)")
        ''')

    def test_import_precedence_false_zero_and_invalid_entries(self):
        self.lua.execute('''
          local startup = defaults()
          startup["ips-cost-base-research_gears"].value = 100
          startup["mir-settings-profile-import"].value = '{"schema":1}'
          local values = {schema=1, kind="mir-settings-profile", settings={
            ["ips-cost-base-research_gears"] = 8000, ["ips-enable-research_gears"] = false,
            ["ips-cost-linear-increment-research_gears"] = 0, ["ips-research-time-research_gears"] = 0,
            ["ips-cost-growth-research_gears"] = -1,
            ["mir-prototype-positive-power-floor"] = true}}
          local codec = {json_to_table=function() return values end, decode_string=function(s) return s end, encode_string=function(s) return s end}
          local result = config.resolve(startup, codec)
          assert(result.base_cost == 8000 and result.enabled == false and result.linear_increment == 0)
          assert(result.research_time == 60 and result.growth_factor == 2)
          assert(result.options["mir-prototype-positive-power-floor"] == true)
          startup["mir-settings-profile-import"].value = "MIRSET1:anything"
          assert(config.resolve(startup, codec).enabled == false)
          codec.json_to_table = function() error("malformed JSON") end
          assert(config.resolve(startup, codec).base_cost == 100)
        ''')

    def test_disabled_identity_and_finite_cap_preserve_native_tail(self):
        self.lua.execute('''
          local startup = defaults(); startup["ips-enable-research_gears"].value = false
          local a = productivity.gears(config.resolve(startup))
          assert(a.name == "recipe-prod-research_gears-1" and a.enabled == false and a.effects[1].change == .1)
          startup["ips-max-level-research_gears"].value = 10
          local capped = productivity.gears(config.resolve(startup))
          assert(capped.name == a.name and capped.max_level == "infinite" and capped.enabled == false)
          assert(capped.effects[1].change == .1 and capped.unit.count_formula == a.unit.count_formula)
        ''')

    def test_native_cap_description_follows_effective_limit_without_changing_research(self):
        # Original c86ec2cc/faec7a56 fixtures require an infinite underlying
        # prototype, explicit finite-cap presentation and its configured value.
        self.lua.globals().native_cap_fingerprint = lambda value: json.dumps(plain_lua(value), sort_keys=True)
        build_case = self.lua.eval('''function(family, direct, imported, disabled)
          local selection, definition = modern_catalogue.select({}), nil
          local native = family == "research-speed"
          for _, row in ipairs(native and selection.continuations or selection.definitions) do
            if row.family == family then definition = row; break end
          end
          local cap_key = native and "mir-max-level-research-speed" or "ips-max-level-" .. family
          local enable_key = native and "mir-enable-research-speed" or "ips-enable-" .. family
          local startup, baseline_startup = defaults(), defaults()
          startup[cap_key].value = direct
          startup[enable_key].value, baseline_startup[enable_key].value = not disabled, not disabled
          local codec
          if imported ~= nil then
            startup["mir-settings-profile-import"].value = "MIRSET1:cap-presentation"
            codec = {decode_string=function(value)return value end, encode_string=function(value)return value end,
              json_to_table=function(value)
                assert(value=="cap-presentation")
                return {schema=1,kind="mir-settings-profile",settings={[cap_key]=imported}}
              end}
          end
          local values, baseline_values = config.resolve(startup, codec), config.resolve(baseline_startup)
          local function build(resolved)
            if family=="research_gears" then return productivity.gears(resolved) end
            assert(definition,"missing named cap definition")
            return native and modern.continuation(definition,resolved) or modern.technology(definition,resolved)
          end
          local before = native_cap_fingerprint({definition=definition,values=values})
          local output, baseline = build(values), build(baseline_values)
          assert(before==native_cap_fingerprint({definition=definition,values=values}),"cap presentation mutated inputs")
          assert(startup[cap_key].value==direct,"cap presentation changed direct setting")
          return {output=output,baseline=baseline,effective=values.streams[family].max_level}
        end''')

        def leaves(value):
            if isinstance(value, list):
                return [leaf for child in value for leaf in leaves(child)]
            return [str(value)]

        def contains(value, expected):
            return value == expected or isinstance(value, list) and any(contains(child, expected) for child in value)

        families = ("research_gears", "research_copper", "research_processing_unit", "research_plastic",
                    "research_low_density_structure", "research_rocket_fuel", "research_steel", "research-speed")
        for family in families:
            for direct, imported in ((5, None), (7, None), (0, 10), (0, None)):
                for disabled in (False, True):
                    with self.subTest(family=family, direct=direct, imported=imported, disabled=disabled):
                        result = plain_lua(build_case(family, direct, imported, disabled))
                        output, baseline = result["output"], result["baseline"]
                        limit = imported if imported is not None else direct
                        self.assertEqual(result["effective"], limit)
                        self.assertEqual(output["max_level"], "infinite")
                        if limit == 0:
                            self.assertEqual(output, baseline)
                            continue
                        self.assertIs(output.get("show_levels_info"), False)
                        self.assertIn(str(limit), leaves(output["localised_description"]))
                        self.assertTrue(contains(output["localised_description"], baseline["localised_description"]))
                        for field in ("show_levels_info", "localised_description"):
                            output.pop(field, None)
                            baseline.pop(field, None)
                        self.assertEqual(output, baseline, "finite-cap disclosure changed native research")

    def test_scripted_effect_rows_match_the_captured_space_age_contract(self):
        self.lua.execute('''
          mods = {['space-age'] = '2.1.23'}
          package.loaded["research.settings"] = nil
          package.loaded["research.settings.space_age_scripted"] = nil
          local space_config = require("research.settings")
          local startup = {}
          for _, spec in ipairs(space_config.prototypes()) do startup[spec.name] = {value = spec.default_value} end
          startup["ips-research-time-research_agricultural_growth_speed"].value = 0
          startup["ips-enable-research_spoilage_preservation"].value = false
          local values = space_config.resolve(startup)
          assert(values.agricultural_growth_speed.base_cost == 40000
            and values.agricultural_growth_speed.growth_factor == 1.5
            and values.agricultural_growth_speed.research_time == 90
            and values.agricultural_growth_speed.effect_percent == 1)
          assert(values.spoilage_preservation.base_cost == 50000
            and values.spoilage_preservation.research_time == 120
            and values.spoilage_preservation.enabled == false)

          local names = {"automation-science-pack", "logistic-science-pack", "chemical-science-pack",
            "production-science-pack", "space-science-pack", "agricultural-science-pack",
            "electromagnetic-science-pack", "cryogenic-science-pack"}
          local science = {}
          for _, name in ipairs(names) do science[name] = {} end
          local raw = {technology = science, tool = science, item = {spoilage = {}}}
          local bindings = require("compatibility.space_age_scripted_effects").select(mods, raw)
          local direct = require("research.scripted_effects").technologies(values, bindings)
          local agriculture, spoilage = direct[1], direct[2]
          assert(agriculture.name == "recipe-prod-research_agricultural_growth_speed-1"
            and agriculture.level == 1 and agriculture.upgrade and agriculture.max_level == "infinite")
          assert(agriculture.enabled == nil and agriculture.order == "p[research_agricultural_growth_speed]")
          assert(agriculture.unit.count_formula == "40000*1.5^(L-1)" and agriculture.unit.time == 90)
          assert(agriculture.icons[1].icon == "__space-age__/graphics/technology/agriculture.png"
            and agriculture.icons[1].icon_size == 256)
          assert(#agriculture.prerequisites == 7 and #agriculture.unit.ingredients == 7)
          assert(agriculture.prerequisites[5] == "agricultural-science-pack"
            and agriculture.prerequisites[6] == "electromagnetic-science-pack")
          assert(agriculture.effects[1].type == "nothing"
            and agriculture.effects[1].effect_description[1]
              == "modifier-description.more-infinite-research.agricultural_growth_speed"
            and agriculture.effects[1].effect_description[2] == "1")
          assert(spoilage.name == "recipe-prod-research_spoilage_preservation-1"
            and spoilage.enabled == false and spoilage.level == 1)
          assert(spoilage.unit.count_formula == "50000*1.5^(L-1)" and spoilage.unit.time == 120)
          assert(spoilage.icons[1].icon == "__space-age__/graphics/icons/spoilage.png"
            and spoilage.prerequisites[5] == "space-science-pack"
            and spoilage.prerequisites[6] == "agricultural-science-pack")
          assert(spoilage.effects[1].type == "nothing"
            and spoilage.effects[1].effect_description[2] == "1")

          local expected = {"automation-science-pack", "logistic-science-pack", "chemical-science-pack",
            "production-science-pack", "agricultural-science-pack", "electromagnetic-science-pack",
            "cryogenic-science-pack"}
          for index, name in ipairs(expected) do
            assert(agriculture.prerequisites[index] == name
              and agriculture.unit.ingredients[index][1] == name
              and agriculture.unit.ingredients[index][2] == 1)
          end
        ''')

    def test_base_stage_leaves_scripted_effect_modules_and_settings_unloaded(self):
        self.lua.execute('''
          -- Historical startup IDs remain target-invariant, but their inactive
          -- Space Age effect/binding bodies still stay unloaded in Base.
          assert(config.spec("ips-enable-research_agricultural_growth_speed") ~= nil)
          assert(config.spec("ips-enable-research_spoilage_preservation") ~= nil)
          local counts = {}; for _, row in ipairs(config.prototypes()) do counts[row.type] = (counts[row.type] or 0) + 1 end
          assert(counts["string-setting"] == 15 and counts["bool-setting"] == 135
            and counts["int-setting"] == 499 and counts["double-setting"] == 240)
          assert(package.loaded["research.settings.space_age_scripted"] == nil)
          assert(package.loaded["compatibility.modern_catalogue.space_age"] == nil)
          assert(package.loaded["compatibility.space_age_scripted_effects"] == nil)
          assert(package.loaded["research.scripted_effects"] == nil)

          local startup, environment = defaults(), full_world({})
          settings, mods, data, helpers, log = {startup = startup}, {}, environment, nil, function() end
          package.preload["compatibility.space_age_scripted_effects"] = function()
            error("base data stage loaded a Space Age binding")
          end
          package.preload["research.scripted_effects"] = function()
            error("base data stage loaded a Space Age technology body")
          end
          package.loaded["compatibility.modern_catalogue.sif_retained"] = nil
          package.preload["compatibility.modern_catalogue.sif_retained"] = function()
            error("base data stage loaded the inactive SIF adapter")
          end
          package.loaded["overrides.prototype_limits"] = nil
          package.preload["overrides.prototype_limits"] = function()
            error("default data stage loaded prototype limits")
          end
          local ok, message = pcall(dofile, data_final_path)
          package.preload["compatibility.space_age_scripted_effects"] = nil
          package.preload["research.scripted_effects"] = nil
          package.preload["compatibility.modern_catalogue.sif_retained"] = nil
          package.preload["overrides.prototype_limits"] = nil
          assert(ok, message)
          assert(environment.writes == 1 and #environment.emitted == 78+10+1+2+1)
          assert(package.loaded["compatibility.space_age_scripted_effects"] == nil)
          assert(package.loaded["research.scripted_effects"] == nil)
          assert(package.loaded["compatibility.modern_catalogue.sif_retained"] == nil)
          assert(package.loaded["overrides.prototype_limits"] == nil)
        ''')

    def test_full_published_setting_output_matches_oracle_with_explicit_growth_safety_cap(self):
        for profile in MODERN_ORACLE["profiles"]:
            active_mods = profile_mods(profile["id"])
            self.lua.globals().profile_setting_mods = lua_table(self.lua, active_mods)
            self.lua.execute('''
              mods = profile_setting_mods
              package.loaded["research.settings"] = nil
              profile_settings = require("research.settings")
            ''')
            actual = {
                row["name"]: plain_lua(row)
                for row in self.lua.eval("profile_settings.prototypes()").values()
            }
            self.assertEqual(actual, intended_setting_rows(profile), profile["id"])

    def test_bob_native_infinite_owner_is_preserved_before_one_publication(self):
        facts = json.loads((ROOT / "tests/fixtures/bob-logistics-f210-native-continuation-facts.json").read_bytes())
        native = facts["native_technology"]
        worker_native = facts["worker_storage_native_technology"]
        self.lua.globals().bob_native_row = lua_table(self.lua, native)
        self.lua.globals().bob_worker_native_row = lua_table(self.lua, worker_native)
        self.lua.execute('''
          local body = "compatibility.bob_native_continuations"
          package.loaded[body] = nil
          package.preload[body] = function() error("inactive Bob owner preflight loaded") end
          mods = {base="2.1.23"}
          settings, data, helpers, log = {startup=defaults()}, full_world(mods), nil, function() end
          assert(loadfile(data_final_path))()
          assert(package.loaded[body] == nil)
          package.preload[body] = nil

          local adapter = require(body)
          local original_preflight, preflight_calls = adapter.preflight, 0
          adapter.preflight = function(raw)
            preflight_calls = preflight_calls + 1
            return original_preflight(raw)
          end

          mods = {base="2.1.23", boblogistics="3.0.2"}
          settings, data = {startup=defaults()}, full_world(mods)
          assert(settings.startup["mir-enable-inserter-capacity-bonus"] ~= nil
            and settings.startup["mir-enable-worker-robots-storage"] ~= nil,
            "retaining an upstream owner deleted its historical setting")
          data.raw.technology["inserter-capacity-bonus-8"] = bob_native_row
          data.raw.technology["bob-infinite-worker-robots-storage-4"] = bob_worker_native_row
          local guard, checks = require(body), 0
          local preflight = guard.preflight
          guard.preflight = function(raw) checks = checks + 1; return preflight(raw) end
          assert(loadfile(data_final_path))()
          assert(checks == 1 and data.writes == 1
            and data.raw.technology["inserter-capacity-bonus-8"] == bob_native_row)
          local emitted = {}
          for _, row in ipairs(data.emitted) do emitted[row.name] = true end
          assert(data.raw.technology["bob-infinite-worker-robots-storage-4"] == bob_worker_native_row)
          assert(not emitted["inserter-capacity-bonus-8"] and not emitted["worker-robots-storage-4"]
            and emitted["braking-force-8"] and emitted["research-speed-7"],
            "native retention changed unrelated continuations")
          assert(preflight_calls == 1, "valid Bob selection must preflight exactly once")
        ''')
        self.assertEqual(native, plain_lua(self.lua.globals().bob_native_row))
        self.assertEqual(worker_native, plain_lua(self.lua.globals().bob_worker_native_row))
        for victim in ("inserter-capacity-bonus-8", "bob-infinite-worker-robots-storage-4"):
            for finite in (False, True):
                self.lua.globals().finite_bob_owner = finite
                self.lua.globals().bob_owner_victim = victim
                self.lua.execute('''
                  data = full_world(mods)
                  data.raw.technology["inserter-capacity-bonus-8"] = bob_native_row
                  data.raw.technology["bob-infinite-worker-robots-storage-4"] = bob_worker_native_row
                  data.raw.technology[bob_owner_victim] = finite_bob_owner and {max_level=8} or nil
                  local ok = pcall(dofile, data_final_path)
                  assert(not ok and data.writes == 0, "invalid native owner reached publication")
                ''')

    def test_saved_classic_and_full_select_the_same_complete_native_output(self):
        # Published 4.7.3 SCP-01..08/10..11 supersede the earlier reduced
        # compiler branch. Retain its serialized alias and complete output;
        # no legacy planner, compiler or registry may enter either stage.
        captures = {}
        for edition in ("f200", "f210"):
            for selection in (None, "full", "classic"):
                with self.subTest(edition=edition, selection=selection):
                    self.setUp()
                    self.lua.globals().classic_bridge_edition = edition
                    self.lua.globals().classic_bridge_selection = selection
                    self.lua.globals().classic_bridge_data_path = (ROOT / "source/data.lua").as_posix()
                    self.lua.execute('''
                      local target = require("platform.target")
                      if classic_bridge_edition == "f200" then
                        target.id, target.factorio_version, target.minimum_base = "f200", "2.0", "2.0.77"
                        target.cargo_research, target.receiver_limits, target.recipe_probability = false, false, "probability"
                      end
                      package.loaded["research.settings"] = nil
                      config = require("research.settings")
                      local bridge
                      for _, spec in ipairs(config.prototypes()) do
                        if spec.name == "mir-compiler-profile" then bridge = spec end
                      end
                      assert(bridge and bridge.type == "string-setting" and bridge.setting_type == "startup"
                        and bridge.default_value == "full" and bridge.hidden == true
                        and #bridge.allowed_values == 2 and bridge.allowed_values[1] == "full"
                        and bridge.allowed_values[2] == "classic", "saved compiler-profile bridge changed")
                      local retired = {"prototypes.mir.pipeline.classic_compiler", "prototypes.mir.pipeline.commands",
                        "prototypes.mir.planner.classic.plan", "prototypes.mir.planner.compiler",
                        "prototypes.mir.streams.registry"}
                      for _, name in ipairs(retired) do
                        package.preload[name] = function() error("retired compiler/registry imported", 0) end
                      end
                      mods = {base = target.minimum_base}
                      settings, data, helpers, log = {startup = defaults()}, full_world(mods), nil, function() end
                      settings.startup["mir-compiler-profile"] = classic_bridge_selection
                        and {value=classic_bridge_selection} or nil
                      dofile(classic_bridge_data_path)
                      classic_bridge_data_rows = data.emitted
                      local shortcuts = 0
                      for _, row in ipairs(data.emitted) do
                        if row.type == "shortcut" then
                          shortcuts = shortcuts + 1
                          assert(row.name == "mir-research-browser" and row.icon == "__base__/graphics/icons/lab.png")
                        end
                      end
                      assert(shortcuts == 1, "published Library shortcut absent")
                      data.writes, data.emitted = 0, nil
                      dofile(data_final_path)
                      assert(data.writes == 1, "final native catalogue needs one publication")
                      for _, name in ipairs(retired) do assert(package.loaded[name] == nil) end
                    ''')
                    captures[(edition, selection)] = {
                        "data": plain_lua(self.lua.globals().classic_bridge_data_rows),
                        "final": plain_lua(self.lua.globals().data.emitted),
                    }
            self.assertEqual(captures[(edition, None)], captures[(edition, "full")])
            self.assertEqual(captures[(edition, "classic")], captures[(edition, "full")])

    def test_data_final_full_published_technology_output_matches_oracle(self):
        expected_profiles = {
            profile["id"]: {
                row["name"]: host_row(row["row"])
                for row in profile["published_output"]["data"]["additions"]
                if row["type"] == "technology"
            }
            for profile in MODERN_ORACLE["profiles"]
        }
        f200_base = next(profile for profile in F200_MODERN_ORACLE["profiles"] if profile["id"] == "base-f200")
        f200_science_pack_productivity = next(
            row for row in f200_base["published_output"]["data"]["additions"]
            if row["type"] == "technology" and row["name"] == "recipe-prod-research_science_pack_productivity-1"
        )
        patch_profiles = {
            profile["id"]: profile["published_output"]["data"]["patches"]
            for profile in MODERN_ORACLE["profiles"]
        }
        cases = (
            ("base-f210", {}),
            ("space-age-f210", SPACE_AGE_F210_MODS),
            ("k2so-f210", K2SO_MODS),
        )
        for profile, active_mods in cases:
            self.lua.globals().published_mods = lua_table(self.lua, active_mods)
            self.lua.execute('''
              mods = published_mods
              settings, data, helpers, log = {startup = defaults()}, full_world(mods), nil, function() end
              published_input_recipes={};for name in pairs(data.raw.recipe) do published_input_recipes[name]=true end
              assert(dofile(data_final_path) == nil)
              published_emitted, published_raw = data.emitted, data.raw
            ''')
            actual = {
                row["name"]: plain_lua(row)
                for row in self.lua.globals().published_emitted.values()
            }
            expected = expected_base_presentation_rows(dict(expected_profiles[profile]))
            if profile == "base-f210":
                # F210 Base deliberately carries the exact F200 Base public row
                # so engine loading retains an earned cross-target technology.
                expected[f200_science_pack_productivity["name"]] = host_row(f200_science_pack_productivity["row"])
            if profile == "k2so-f210":
                # The immutable 4.7 inventory records the historical missing
                # `automation.png` carrier icon. F210 AtlasBuilder rejects it;
                # current hidden Imersite carriers deliberately use Base's
                # verified `automation-1.png` asset instead.
                for carrier_id in ("mir-k2-imersite-staged-state-1", "mir-k2-imersite-continuation-state-4"):
                    historical = expected[carrier_id]
                    self.assertEqual("__base__/graphics/technology/automation.png", historical["icon"])
                    expected[carrier_id] = {**historical, "icon": "__base__/graphics/technology/automation-1.png"}
                self.assertEqual(
                    set(expected).intersection(K2SO_INTENDED_MATERIAL_ROWS), set(),
                    K2SO_MATERIAL_ADDITION_PROVENANCE["reason"],
                )
                expected.update(K2SO_INTENDED_MATERIAL_ROWS)
                emitted = list(self.lua.globals().published_emitted.values())
                self.assertEqual(
                    len(emitted), len(actual),
                    "K2SO output contains a duplicate technology ID; full expected rows must not hide it",
                )
            private = native_family_preservation_rows(expected_profiles["base-f210"]) if profile != "base-f210" else {}
            worker = {"mir-worker-storage-preservation-4": expected_private_worker_row(space_age=profile != "base-f210")}
            split = expected_worker_default_split_rows(expected["worker-robots-storage-4"])
            expected["mir-worker-storage-default-4"] = split["mir-worker-storage-default-4"]
            worker["mir-worker-storage-head-4"] = split["mir-worker-storage-head-4"]
            worker["mir-worker-storage-provider-credit-4"] = split["mir-worker-storage-provider-credit-4"]
            actual_public, actual_credit = split_public_and_native_credit_rows(actual, private | worker)
            self.assertEqual(actual_public, expected, profile)
            available = captured_public_productivity_recipes(expected)
            family_recipes = None
            if private:
                inputs = set(self.lua.globals().published_input_recipes.keys())
                family_recipes = {family: [recipe for recipe in recipes if recipe in inputs]
                                  for family, recipes in NATIVE_FAMILY_RECIPES.items()}
                available |= {recipe for recipes in family_recipes.values() for recipe in recipes}
            expected_credit = native_credit_carrier_rows(
                expected | private, available, family_recipes
            ) | private | worker
            self.assertEqual(actual_credit, expected_credit, profile)
            self.assertEqual(set(actual), set(expected) | set(expected_credit), profile)
            expected_patches = patch_profiles[profile]
            self.assertEqual(
                set(self.lua.globals().published_raw.recipe.keys())
                >= {patch["name"] for patch in expected_patches},
                True,
                profile,
            )
            for patch in expected_patches:
                self.assertEqual(patch["changed_paths"], ["allow_productivity"], profile)
                self.assertEqual(
                    plain_lua(self.lua.globals().published_raw.recipe[patch["name"]]),
                    {"type":"recipe", "name":patch["name"], "allow_productivity": True},
                    f"{profile}:{patch['name']}",
                )

    def test_f200_complete_technology_output_matches_its_own_published_oracle(self):
        self.lua.execute('''
          local target = require("platform.target")
          target.id, target.factorio_version, target.minimum_base = "f200", "2.0", "2.0.77"
          target.cargo_research, target.receiver_limits, target.recipe_probability = false, false, "probability"
        ''')
        base_reference = {
            row["name"]: host_row(row["row"])
            for row in next(p for p in F200_MODERN_ORACLE["profiles"] if p["id"] == "base-f200")["published_output"]["data"]["additions"]
            if row["type"] == "technology"
        }
        for profile in F200_MODERN_ORACLE["profiles"]:
            active_mods = {"base": "2.0.77"}
            if profile["id"] == "space-age-f200":
                active_mods.update({name: "2.0.77" for name in ("space-age", "elevated-rails", "quality")})
            self.lua.globals().published_mods = lua_table(self.lua, active_mods)
            self.lua.execute('''
              mods = published_mods
              package.loaded["research.settings"] = nil
              config = require("research.settings")
              settings, data, helpers, log = {startup = defaults()}, full_world(mods), nil, function() end
              published_input_recipes={};for name in pairs(data.raw.recipe) do published_input_recipes[name]=true end
              assert(dofile(data_final_path) == nil)
            ''')
            expected = expected_base_presentation_rows({
                row["name"]: host_row(row["row"])
                for row in profile["published_output"]["data"]["additions"] if row["type"] == "technology"
            })
            actual = {row["name"]: plain_lua(row) for row in self.lua.globals().data.emitted.values()}
            private = native_family_preservation_rows(base_reference) if profile["id"] != "base-f200" else {}
            worker = {"mir-worker-storage-preservation-4": expected_private_worker_row(space_age=profile["id"] != "base-f200")}
            split = expected_worker_default_split_rows(expected["worker-robots-storage-4"])
            expected["mir-worker-storage-default-4"] = split["mir-worker-storage-default-4"]
            worker["mir-worker-storage-head-4"] = split["mir-worker-storage-head-4"]
            worker["mir-worker-storage-provider-credit-4"] = split["mir-worker-storage-provider-credit-4"]
            actual_public, actual_credit = split_public_and_native_credit_rows(actual, private | worker)
            self.assertEqual(actual_public, expected, profile["id"])
            available = captured_public_productivity_recipes(expected)
            family_recipes = None
            if private:
                inputs = set(self.lua.globals().published_input_recipes.keys())
                family_recipes = {family: [recipe for recipe in recipes if recipe in inputs]
                                  for family, recipes in NATIVE_FAMILY_RECIPES.items()}
                available |= {recipe for recipes in family_recipes.values() for recipe in recipes}
            expected_credit = native_credit_carrier_rows(
                expected | private, available, family_recipes
            ) | private | worker
            self.assertEqual(actual_credit, expected_credit, profile["id"])
            self.assertEqual(set(actual), set(expected) | set(expected_credit), profile["id"])

    def test_f210_base_science_pack_continuity_row_preserves_scalar_cap_and_enablement(self):
        self.lua.execute('''
          local family = "research_science_pack_productivity"
          local id = "recipe-prod-" .. family .. "-1"
          local function published_row(rows)
            for _, row in ipairs(rows) do if row.name == id then return row end end
            error("missing F210 Base science-pack continuity row")
          end
          local function exact_six(row)
            local effects = {"automation-science-pack", "chemical-science-pack", "logistic-science-pack",
              "military-science-pack", "production-science-pack", "utility-science-pack"}
            local science = {"automation-science-pack", "logistic-science-pack", "chemical-science-pack",
              "production-science-pack", "military-science-pack", "utility-science-pack"}
            assert(#row.effects == #effects and #row.unit.ingredients == #science and #row.prerequisites == #science)
            for index, name in ipairs(effects) do
              assert(row.effects[index].type == "change-recipe-productivity" and row.effects[index].recipe == name)
            end
            for index, name in ipairs(science) do
              assert(row.unit.ingredients[index][1] == name and row.unit.ingredients[index][2] == 1)
              assert(row.prerequisites[index] == name)
            end
          end

          mods = {}
          local startup = defaults()
          startup["ips-effect-per-level-" .. family].value = 17
          startup["ips-max-level-" .. family].value = 7
          local values = config.resolve(startup)
          assert(values.streams[family].enabled == true and values.streams[family].effect_percent == 17
            and values.streams[family].max_level == 7)
          settings, data, helpers, log = {startup=startup}, full_world(mods), nil, function() end
          assert(dofile(data_final_path) == nil and data.writes == 1)
          local row = published_row(data.emitted)
          assert(row.enabled ~= false and row.max_level == "infinite", "enabled finite-cap row became unavailable")
          exact_six(row)
          for _, effect in ipairs(row.effects) do assert(effect.change == .17) end

          local declaration
          for _, candidate in ipairs(require("research.catalogue").declared()) do
            if candidate.id == id then declaration = candidate end
          end
          assert(declaration and declaration.family == family and declaration.setting == "ips-enable-" .. family
            and declaration.cap_setting == "ips-max-level-" .. family
            and #declaration.settings == 7, "runtime cap/enable declaration is absent")

          startup = defaults()
          startup["ips-enable-" .. family].value = false
          values = config.resolve(startup)
          assert(values.streams[family].enabled == false and values.streams[family].max_level == 0)
          settings, data, helpers, log = {startup=startup}, full_world(mods), nil, function() end
          assert(dofile(data_final_path) == nil and data.writes == 1)
          row = published_row(data.emitted)
          assert(row.enabled == false and row.max_level == "infinite")
          exact_six(row)
          for _, effect in ipairs(row.effects) do assert(effect.change == .1) end
        ''')

    def test_effective_global_option_lazily_activates_prototype_limits(self):
        self.lua.execute('''
          local startup, environment = defaults(), full_world({})
          startup["mir-prototype-positive-power-floor"].value = true
          environment.raw["fixture-receiver"] = {zero = {energy_usage = "0W"}}
          settings, mods, data, helpers, log = {startup = startup}, {}, environment, nil, function() end
          package.loaded["overrides.prototype_limits"] = nil
          assert(dofile(data_final_path) == nil)
          assert(environment.writes == 1 and #environment.emitted == 78+10+1+2+1)
          assert(package.loaded["overrides.prototype_limits"] ~= nil)
          assert(environment.raw["fixture-receiver"].zero.energy_usage == "1W")
        ''')

    def test_space_age_data_stage_installs_the_two_authored_effect_rows_once(self):
        self.lua.execute('''
          mods = {['space-age'] = '2.1.23'}
          package.loaded["research.settings"] = nil
          package.loaded["research.settings.space_age_scripted"] = nil
          local space_config = require("research.settings")
          local startup = {}
          for _, spec in ipairs(space_config.prototypes()) do startup[spec.name] = {value = spec.default_value} end
          local environment = full_world(mods)
          settings, data, helpers, log = {startup = startup}, environment, nil, function() end
          assert(dofile(data_final_path) == nil)
          assert(environment.writes == 1 and #environment.emitted == 99+5+4+1+2+1)
          local ids = {}
          for _, row in ipairs(environment.emitted) do ids[row.name] = row end
          assert(ids["recipe-prod-research_gears-1"] ~= nil)
          assert(ids["recipe-prod-research_agricultural_growth_speed-1"] ~= nil)
          assert(ids["recipe-prod-research_spoilage_preservation-1"] ~= nil)
          assert(ids["braking-force-8"] ~= nil and ids["worker-robots-storage-4"] ~= nil)
        ''')

    def test_k2so_scripted_binding_keeps_the_captured_spoilage_subset_and_lazy_profiles(self):
        self.lua.execute('''
          local selector = require("compatibility.space_age_scripted_effects")
          local space_age = "compatibility.space_age_scripted_effects.space_age"
          local k2so_body = "compatibility.space_age_scripted_effects.k2so"
          local names = {"automation-science-pack", "logistic-science-pack", "chemical-science-pack",
            "production-science-pack", "space-science-pack", "agricultural-science-pack",
            "electromagnetic-science-pack", "cryogenic-science-pack"}
          local science = {}
          for _, name in ipairs(names) do science[name] = {} end
          local raw = {technology = science, tool = science, item = {spoilage = {}}}
          local k2 = {['space-age'] = '2.1.23', Krastorio2 = '2.1.4',
            ['Krastorio2-spaced-out'] = '2.0.19', Krastorio2Assets = '2.1.0',
            ['k2so-assets'] = '1.0.7'}

          package.loaded[space_age], package.loaded[k2so_body] = nil, nil
          package.preload[space_age] = function() error("inactive Space Age profile was loaded") end
          local bindings = selector.select(k2, raw)
          assert(package.loaded[space_age] == nil, "K2SO selection loaded the inactive Space Age body")
          assert(#bindings.agriculture.prerequisites == 7 and #bindings.spoilage.prerequisites == 4)
          local expected = {"production-science-pack", "space-science-pack",
            "agricultural-science-pack", "cryogenic-science-pack"}
          for index, name in ipairs(expected) do
            assert(bindings.spoilage.prerequisites[index] == name
              and bindings.spoilage.ingredients[index][1] == name
              and bindings.spoilage.ingredients[index][2] == 1)
          end
          package.preload[space_age] = nil

          local partial = {['space-age'] = '2.1.23', Krastorio2 = '2.1.4'}
          assert(not pcall(selector.select, partial, raw), "partial K2SO selected a fallback profile")

          -- Incidental asset-only dependencies do not activate an overhaul
          -- or load its binding body in an otherwise ordinary Space Age game.
          package.loaded[k2so_body] = nil
          package.preload[k2so_body] = function() error("inactive K2SO profile was loaded") end
          local ordinary = selector.select({['space-age'] = '2.1.23',
            Krastorio2Assets = '2.1.0', ['k2so-assets'] = '1.0.7'}, raw)
          assert(#ordinary.spoilage.prerequisites == 7 and package.loaded[k2so_body] == nil)
          package.preload[k2so_body] = nil
        ''')

    def test_valid_family_forward_reference_and_one_write(self):
        first, repeated, permuted, reversed_order = self.lua.execute('''
          math.random = function() error("Generator consumed shared RNG") end
          math.randomseed = function() error("Generator changed shared RNG") end
          local function emit(reverse_unrelated, reverse_authored)
            local a, b = build(), build(); a.name = "alpha-1"; b.name = "beta-1"
            a.prerequisites = {"beta-1"}; b.prerequisites = {}
            local environment = world()
            local unrelated = reverse_unrelated and {"foreign-b", "foreign-a"} or {"foreign-a", "foreign-b"}
            for _, name in ipairs(unrelated) do
              environment.raw.technology[name] = {name = name, unrelated = true}
              environment.raw.recipe[name] = {name = name, unrelated = true}
            end
            generator.install(reverse_authored and {b, a} or {a, b}, environment)
            assert(environment.writes == 1)
            assert(environment.raw.technology["foreign-a"].unrelated and environment.raw.recipe["foreign-b"].unrelated)
            return environment.emitted
          end
          return emit(false, false), emit(false, false), emit(true, false), emit(false, true)
        ''')
        expected = plain_lua(first)
        self.assertEqual(["alpha-1", "beta-1"], [row["name"] for row in expected])
        self.assertEqual(["beta-1"], expected[0]["prerequisites"])
        self.assertEqual(expected, plain_lua(repeated))
        self.assertEqual(expected, plain_lua(permuted))
        self.assertEqual(list(reversed(expected)), plain_lua(reversed_order))

    def test_rejection_facts_distinguish_absent_references_from_malformed_definitions(self):
        self.lua.execute('''
          local function rejected(rows, environment, reason, message)
            local facts = {}
            local ok, actual = pcall(generator.install, rows, environment, facts)
            assert(not ok and facts.reason == reason,
              "wrong authored rejection category: " .. tostring(facts.reason))
            assert(tostring(actual):find(message, 1, true), "original human reason was lost")
            assert(environment.writes == 0, "preflight rejection published prototypes")
          end
          local a, b = build(), build()
          rejected({a, b}, world(), "duplicate_identity", "within MIR emission")
          local occupied = world(); occupied.raw.technology[a.name] = {}
          rejected({a}, occupied, "duplicate_identity", "already exists")
          a = build(); a.unit.ingredients[1][1] = "absent-science"
          rejected({a}, world(), "missing_target", "research ingredient")
          a = build(); a.unit.ingredients[1][2] = 0
          rejected({a}, world(), "invalid_definition", "research ingredient")
          a = build(); a.prerequisites = {"absent-prerequisite"}
          rejected({a}, world(), "missing_target", "missing prerequisite")
          a = build(); a.effects[1].recipe = "absent-recipe"
          rejected({a}, world(), "missing_target", "missing recipe effect target")
          a = build(); a.effects[1].recipe = false
          rejected({a}, world(), "invalid_definition", "missing recipe effect target")
          a = build(); a.name = "missing-word-in-a-valid-identity"; a.unit.count = 0
          a.unit.count_formula = nil
          rejected({a}, world(), "invalid_definition", "invalid research count")
          rejected({[1]=build(), [3]=build()}, world(), "invalid_definition", "missing entry")
          a, b = build(), build(); a.name = "cycle-a"; b.name = "cycle-b"
          a.prerequisites = {b.name}; b.prerequisites = {a.name}
          rejected({a, b}, world(), "invalid_definition", "cycle")

          local environment, facts = world(), {}
          environment.extend = function() error("unexpected native missing target", 0) end
          local ok, message = pcall(generator.install, {build()}, environment, facts)
          assert(not ok and message == "unexpected native missing target" and next(facts) == nil,
            "a native exception acquired an invented preflight category")
          environment, facts = world(), {}
          generator.install({build()}, environment, facts)
          assert(environment.writes == 1 and next(facts) == nil,
            "successful publication retained a rejection or changed write count")
        ''')

    def test_generator_preflight_is_reusable_and_install_remains_single_write(self):
        self.lua.execute('''
          local row, environment = build(), world()
          local original_effect = row.effects[1]
          local checked = generator.preflight({row}, environment)
          assert(checked[1] == row and row.effects[1] == original_effect,
            "preflight changed the authored construction row")
          assert(environment.writes == 0, "reusable preflight published a prototype")
          local published = generator.install(checked, environment)
          assert(published[1] == row and environment.writes == 1,
            "publication did not use the checked authored row exactly once")

          local duplicate, facts = world(), {}
          duplicate.raw.technology[row.name] = {name=row.name}
          local ok = pcall(generator.preflight, {build()}, duplicate, facts)
          assert(not ok and facts.reason == "duplicate_identity" and duplicate.writes == 0,
            "shared preflight lost duplicate identity protection")
        ''')

    def test_productivity_binding_creates_detached_effects_without_recipe_projection(self):
        self.lua.execute('''
          local values = {effect_percent=10, base_cost=8000, linear_increment=0,
            growth_factor=2, research_time=60, enabled=true}
          local binding = {icon="__provider__/gear.png", recipes={"first-gear", "second-gear"}}
          local row = productivity.gears(values, binding)
          assert(#row.effects == 2 and row.effects[1].recipe == "first-gear"
            and row.effects[2].recipe == "second-gear" and row.effects[1].change == .1)
          row.effects[1].recipe, row.effects[2].change = "mutated", 9
          assert(binding.recipes[1] == "first-gear" and binding.recipes[2] == "second-gear",
            "provider binding was retained by generated effects")
          assert(productivity.gears(values).effects[1].recipe == "iron-gear-wheel",
            "default gear declaration changed while constructing provider effects")
        ''')

    def test_ordinary_and_continuation_constructors_share_the_native_shape_builder(self):
        self.lua.execute('''
          local values, selection = config.resolve(defaults()), modern_catalogue.select({})
          local ordinary, continuation = selection.definitions[1], selection.continuations[1]
          local stages = require("research.material_stages")
          local native_stage = require("research.native_stage")
          local tin = require("research.bob_tech_materials")[1]
          local tuning = {base_cost=200, linear_increment=0, growth_factor=2, effect_percent=2, research_time=30}
          local original, calls = native_stage.construct, {}
          native_stage.construct = function(name, body)
            calls[#calls + 1] = {name=name, body=body}
            return original(name, body)
          end
          local gear = productivity.gears(values)
          local first = modern.technology(ordinary, values)
          local second = modern.continuation(continuation, values)
          local early = stages.technology(tin, tin.early, tuning, error)
          local late = stages.technology(tin, tin.continuation, tuning, error)
          native_stage.construct = original
          assert(#calls == 5, "built-in constructors bypassed the shared native technology builder")
          for index, expected in ipairs({gear, first, second, early, late}) do
            assert(calls[index].name == expected.name and calls[index].body == expected)
          end
          assert(early.name == "recipe-prod-research_material_tin-1" and early.level == 1
            and early.max_level == 3 and early.unit.count_formula == "200*2^(L-1)")
          assert(late.name == "recipe-prod-research_material_tin-bobtech-4" and late.level == 4
            and late.max_level == "infinite" and late.unit.count_formula == "1600+200*(L-4)")
          local finite = original("companion-level-2", {level=2, max_level=3, disabled=true})
          assert(finite.max_level == 3 and finite.enabled == false and finite.disabled == nil)
          for _, range in ipairs({{level=2}, {max_level="infinite"}, {level=4, max_level=3},
              {level=1.5, max_level=3}, {level=1, max_level=4294967295}}) do
            assert(not pcall(original, "invalid-stage", range) and range.type == nil)
          end
          assert(first.type == "technology" and first.max_level == "infinite" and first.upgrade
            and second.type == "technology" and second.max_level == "infinite" and second.upgrade
            and second.hidden == false, "shared builder changed the distinct built-in contracts")
        ''')

    def test_all_family_failures_precede_first_write(self):
        self.lua.execute('''
          local a, b = build(), build(); b.name = "second-1"; b.effects[1].recipe = "missing"
          refused({a,b}, world(), "missing recipe")
          b = build(); refused({a,b}, world(), "duplicate")
          local environment = world(); environment.raw.technology[a.name] = {}
          refused({a}, environment, "duplicate")
          b.name = "second-1"; a.prerequisites = {b.name}; b.prerequisites = {a.name}
          refused({a,b}, world(), "cycle")
          a, b = build(), build(); b.name = "second-1"; b.prerequisites = {"missing"}
          refused({a,b}, world(), "missing prerequisite")
          a = build(); a.unit.ingredients[1][1] = "missing"; refused({a}, world(), "ingredient")
          a = build(); a.effects[1].change = 0/0; refused({a}, world(), "productivity")
          refused({[1]=build(),[3]=build()}, world(), "missing entry")
        ''')

    def test_item_science_is_not_limited_to_tools(self):
        self.lua.execute('''
          local environment = world(); environment.raw.item = environment.raw.tool; environment.raw.tool = {}
          generator.install({build()}, environment); assert(environment.writes == 1)
        ''')

    def test_unrelated_world_growth_is_not_traversed(self):
        self.lua.execute('''
          local environment = world()
          environment.raw.fluid = setmetatable({}, {__pairs=function() error("unrelated world scan") end})
          environment.raw.recipe = setmetatable(environment.raw.recipe, {__pairs=function() error("whole recipe scan") end})
          generator.install({build()}, environment); assert(environment.writes == 1)
        ''')


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lua-runtime-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    sys.path.insert(0, str(args.lua_runtime_dir.resolve(strict=True)))
    from lupa.lua52 import LuaRuntime
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(GeneratorTests))
    if args.output:
        paths = sorted((ROOT / "source").rglob("*.lua")) + [Path(__file__).resolve()]
        record = {"kind": "mir5-gear-host-controls-not-native-evidence", "status": "passed" if result.wasSuccessful() else "failed",
                  "tests": result.testsRun, "failures": len(result.failures), "errors": len(result.errors), "lua": "5.2",
                  "inputs": [{"path": p.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(p.read_bytes()).hexdigest()} for p in paths]}
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    sys.exit(0 if result.wasSuccessful() else 1)
