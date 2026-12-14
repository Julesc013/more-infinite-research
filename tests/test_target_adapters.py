"""Pure controls for selected-target API capabilities and reduced stage adapters."""
import argparse
import importlib.util
from pathlib import Path
import re
import sys
import tempfile
import unittest
import zipfile

from mir_test_versions import current_alias
from generator_world import lua_table, native_chain_world

ROOT = Path(__file__).resolve().parents[1]
DATA_API = "__more-infinite-research__.api.v1.data"
PACKAGE_SPEC = importlib.util.spec_from_file_location("mir_f018_package", ROOT / "tools/package.py")
pack = importlib.util.module_from_spec(PACKAGE_SPEC)
PACKAGE_SPEC.loader.exec_module(pack)


class TargetAdapterTests(unittest.TestCase):
    def setUp(self):
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        self.lua.globals().player_root = (ROOT / "source").as_posix()
        self.lua.globals().native_chains = lua_table(self.lua, {
            target: native_chain_world(target) for target in ("f100", "f110")
        })
        self.lua.execute(r'''
          package.path = player_root .. "/?.lua;" .. player_root .. "/?/init.lua"
          package.cpath = ""
          package.preload["__more-infinite-research__/research/generator"] = function()
            return require("research.generator")
          end
          package.preload["__more-infinite-research__/platform/target"] = function()
            return assert(loadfile(player_root .. "/platform/target.lua"))()
          end
          package.preload["__more-infinite-research__.api.v1.data"] = function()
            return assert(loadfile(player_root .. "/api/v1/data.lua"))()
          end

          function target(id, research_levels, recipe_productivity)
            -- Synthetic adapter metadata only: this deliberately is not a
            -- declared target distribution alias or a package identity.
            return {
              id=id, factorio_version="legacy", minimum_base="0.13.0",
              distribution_version="5.0." .. id, reduced=true,
              research_levels=research_levels, recipe_productivity=recipe_productivity,
            }
          end

          function load_data_api(metadata)
            package.loaded["platform.target"] = nil
            package.loaded["__more-infinite-research__/platform/target"] = nil
            package.loaded["__more-infinite-research__.api.v1.data"] = nil
            package.preload["platform.target"] = function() return metadata end
            package.preload["__more-infinite-research__/platform/target"] = function() return metadata end
            return require("__more-infinite-research__.api.v1.data")
          end

          function load_runtime_api(metadata)
            package.loaded["platform.target"] = nil
            package.loaded["api.v1.runtime"] = nil
            package.preload["platform.target"] = function() return metadata end
            return require("api.v1.runtime")
          end

          function load_adapter(stage, metadata)
            package.loaded["platform.target"] = nil
            package.loaded["adapters.reduced." .. stage] = nil
            package.preload["platform.target"] = function() return metadata end
            if stage == "control" then package.loaded["api.v1.runtime"] = nil end
            return assert(loadfile(player_root .. "/adapters/reduced/" .. stage .. ".lua"))()
          end

          function api_stage()
            local stage = {
              raw = {
                technology={automation={}}, tool={["automation-science-pack"]={}},
                recipe={["iron-gear-wheel"]={}}
              },
              writes=0,
            }
            function stage:extend(rows)
              self.writes = self.writes + 1
              for _, row in ipairs(rows) do
                self.raw[row.type] = self.raw[row.type] or {}
                self.raw[row.type][row.name] = row
              end
            end
            return stage
          end

          function api_definition(name)
            return {
              type="technology", name=name, prerequisites={"automation"}, effects={},
              unit={count=10, ingredients={{"automation-science-pack", 1}}, time=15},
            }
          end

          function historical_stage(id)
            local contracts, definitions = require("compatibility.historical_direct"), require("research.native_direct_definitions")
            local continuation_contracts = require("compatibility.historical_continuations")
            local raw = {technology={}, tool={}, item={}}
            for _, row in ipairs(contracts.for_target(id).emitted) do
              for _, prerequisite in ipairs(row.prerequisites) do raw.technology[prerequisite] = {icon="test/technology.png", icon_size=64} end
              for _, science in ipairs(row.science) do raw.tool[science] = {} end
              for _, candidate in ipairs(definitions.definition(row.key).icon_candidates) do
                if candidate.technology then raw.technology[candidate.technology] = {icon="test/icon.png", icon_size=64} end
                if candidate.item then raw.item[candidate.item] = {icon="test/icon.png", icon_size=64} end
              end
            end
            local continuation = continuation_contracts.for_target(id)
            local source_time = {
              ["braking-force"]=60, ["inserter-capacity-bonus"]=30, ["research-speed"]=30,
              ["weapon-shooting-speed"]=60, ["worker-robots-storage"]=60, ["laser-shooting-speed"]=60,
            }
            for _, row in ipairs(continuation.rows) do
              for _, prerequisite in ipairs(row.prerequisites) do
                raw.technology[prerequisite] = {icon="test/technology.png", icon_size=64,
                  order="other-" .. prerequisite, unit={count=1, time=30}}
              end
              for _, ingredient in ipairs(row.science) do raw.tool[ingredient[1]] = {} end
              local time = source_time[row.family]
              raw.technology[row.predecessor] = {icon="test/icon.png", icon_size=64, order=row.order,
                unit={count=row.expected_predecessor_count, time=time},
                max_level=continuation.numeric and nil or row.level - 1}
              raw.technology[row.previous] = {icon="test/icon.png", icon_size=64,
                unit={count=row.expected_previous_count, time=time},
                max_level=continuation.numeric and nil or row.level - 2}
            end
            -- Complete only the ordinary native intervals omitted by this
            -- focused historical adapter fixture; retain its explicit terms.
            local function clone(value)
              if type(value) ~= "table" then return value end
              local out = {}; for key, child in pairs(value) do out[key] = clone(child) end
              return out
            end
            for name, model in pairs(native_chains[id] or {}) do
              local row = raw.technology[name] or {}
              for key, value in pairs(model) do
                if row[key] == nil then row[key] = clone(value) end
              end
              if row.unit.ingredients == nil then row.unit.ingredients = clone(model.unit.ingredients) end
              raw.technology[name] = row
            end
            local lab_inputs = {}
            for name in pairs(raw.tool) do lab_inputs[#lab_inputs + 1] = name end
            table.sort(lab_inputs)
            raw.lab = {fixture={inputs=lab_inputs}}
            local stage = {raw=raw, writes=0}
            function stage:extend(rows)
              self.writes = self.writes + 1
              for _, row in ipairs(rows) do self.raw.technology[row.name] = row end
            end
            return stage
          end
        ''')

    def test_default_target_preserves_f210_api_metadata_and_capabilities(self):
        self.lua.globals().declared_product_version = current_alias("f210").distribution_version
        self.lua.execute(r'''
          package.preload["platform.target"] = nil
          package.loaded["platform.target"] = nil
          package.loaded["__more-infinite-research__.api.v1.data"] = nil
          local selected = require("platform.target")
          assert(selected.id == "f210" and selected.factorio_version == "2.1")
          assert(selected.minimum_base == "2.1.23" and selected.distribution_version == declared_product_version)
          assert(not selected.reduced and selected.research_levels and selected.recipe_productivity)
          local api = require("__more-infinite-research__.api.v1.data")
          assert(api.get_version().product == declared_product_version)
          assert(api.get_capabilities().technology_creation and api.get_capabilities().recipe_productivity)
        ''')

    def test_reduced_data_and_settings_adapters_are_target_bound_and_skip_library(self):
        self.lua.execute(r'''
          package.loaded["presentation.shortcut"] = nil
          local data_adapter = load_adapter("data", target("f013", false, false))
          data_adapter.apply()
          assert(package.loaded["presentation.shortcut"] == nil)

          data = {rows={}}
          function data:extend(rows) self.rows = rows end
          local settings_adapter = load_adapter("settings", target("f013", false, false))
          settings_adapter.apply()
          assert(#data.rows == 63, "F013 has nine direct setting groups")
          assert(package.loaded["research.settings"] == nil)
        ''')

    def test_inserter_startup_default_matches_the_published_guide(self):
        # The ordinary continuation is on wherever this setting is exposed.
        # The earliest stable editions deliver a fixed continuation.
        setting = "mir-enable-inserter-capacity-bonus"
        guide = (ROOT / "README.md").read_text(encoding="utf-8")
        advertised, = [line for line in guide.splitlines()
                       if line.startswith("| " + chr(96) + "inserter-capacity-bonus" + chr(96) + " |")]
        self.assertEqual(advertised.split("|")[2].strip(), "Yes")
        self.assertIn(setting, guide)
        self.lua.globals().inserter_setting = setting
        self.lua.execute(r"""
          local function check(rows, edition, exposed)
            local count=0
            for _, row in ipairs(rows) do
              if row.name == inserter_setting then
                count=count+1
                assert(row.type=="bool-setting" and row.setting_type=="startup" and row.default_value==true,edition)
              end
            end
            assert(count==(exposed and 1 or 0),edition.." setting availability")
          end
          for _, id in ipairs({"f013","f014","f015","f016","f017","f018","f100","f110"}) do
            data={extend=function(_, rows) check(rows,id,id~="f013" and id~="f014") end}
            load_adapter("settings",target(id,true,false)).apply()
          end
          for _, id in ipairs({"f200","f210"}) do
            local modern=target(id,true,true)
            modern.reduced=false
            modern.factorio_version=id=="f200" and "2.0" or "2.1"
            package.loaded["platform.target"]=nil
            package.preload["platform.target"]=function() return modern end
            package.loaded["research.settings"]=nil
            data={extend=function(_, rows) check(rows,id,true) end}
            dofile(player_root.."/settings.lua")
          end
        """)

    def test_reduced_final_fixes_selects_only_the_historical_contract(self):
        self.lua.execute(r'''
          data, settings = historical_stage("f013"), {startup={}}
          local adapter = load_adapter("data-final-fixes", target("f013", false, false))
          adapter.apply()
          assert(data.writes == 1 and data.raw.technology["recipe-prod-research_cannon_shooting_speed-1"] == nil)
          assert(data.raw.technology["recipe-prod-research_rocket_shooting_speed-1"].enabled ~= false)
          assert(data.raw.technology["recipe-prod-research_rocket_shooting_speed-1"].unit.count == 60)
          assert(data.raw.technology["inserter-capacity-bonus-8"].unit.count == 914489)
          assert(data.raw.technology["worker-robots-storage-4"].unit.count_formula == nil)
          local direct, continuations = 0, 0
          for name in pairs(data.raw.technology) do
            if name:find("recipe-prod-", 1, true) == 1 then direct = direct + 1 end
            if name == "inserter-capacity-bonus-8" or name == "worker-robots-storage-4" then
              continuations = continuations + 1
            end
          end
          assert(direct == 7 and continuations == 2)
          assert(package.loaded["presentation.library"] == nil and package.loaded["runtime.bootstrap"] == nil)
        ''')

    def test_reduced_final_fixes_selects_the_late_six_continuation_contract(self):
        self.lua.execute(r'''
          data, settings = historical_stage("f110"), {startup={}}
          local adapter = load_adapter("data-final-fixes", target("f110", true, false))
          adapter.apply()
          local laser = data.raw.technology["laser-shooting-speed-8"]
          assert(data.writes == 1 and laser and laser.level == 8 and laser.max_level == "infinite")
          assert(laser.enabled ~= false)
          assert(laser.unit.count_formula == "1*(1025.15625*1.5^(L-8))")
          assert(data.raw.technology["worker-robots-speed-6"] == nil)
          local continuations = 0
          for _, name in ipairs({"braking-force-8", "inserter-capacity-bonus-8", "research-speed-7",
              "weapon-shooting-speed-7", "worker-robots-storage-4", "laser-shooting-speed-8"}) do
            if data.raw.technology[name] then continuations = continuations + 1 end
          end
          assert(continuations == 6)
        ''')

    def test_reduced_provider_weapon_successor_uses_actual_positive_dedicated_overlap(self):
        self.lua.execute(r'''
          for _, id in ipairs({"f100", "f110"}) do
            for _, mode in ipairs({"only-when-dedicated-tech-enabled", "off"}) do
              data = historical_stage(id)
              local seven = {
                type="technology", name="weapon-shooting-speed-7",
                icon="test/icon.png", icon_size=64, order="foreign-weapon-7",
                prerequisites={"weapon-shooting-speed-6"},
                unit={count=800, time=60, ingredients={{"automation-science-pack",1}}},
                effects={
                  {type="gun-speed",ammo_category="bullet",modifier=.1},
                  {type="gun-speed",ammo_category="shotgun-shell",modifier=.1},
                  {type="gun-speed",ammo_category="cannon-shell",modifier=.1},
                  {type="gun-speed",ammo_category="rocket",modifier=.1}
                }
              }
              data.raw.technology[seven.name]=seven
              settings={startup={["mir-adjust-vanilla-weapon-speed-techs"]={value=mode}}}
              load_adapter("data-final-fixes",target(id,true,false)).apply()
              assert(data.writes==1 and data.raw.technology[seven.name]==seven and #seven.effects==4)
              local eight=data.raw.technology["weapon-shooting-speed-8"]
              assert(eight and eight.level==8 and eight.max_level=="infinite")
              local categories={}
              for _, effect in ipairs(eight.effects) do
                assert(math.abs(effect.modifier-.1)<1e-9)
                categories[effect.ammo_category]=true
              end
              assert(categories.bullet and categories["shotgun-shell"])
              assert((categories["cannon-shell"]==true)==(mode=="off"))
              assert((categories.rocket==true)==(mode=="off"))
            end
          end
        ''')

    def test_reduced_final_fixes_retains_f018_laser_identity_through_f100(self):
        self.lua.execute(r'''
          data, settings = historical_stage("f100"), {startup={}}
          local adapter = load_adapter("data-final-fixes", target("f100", true, false))
          adapter.apply()
          local laser = data.raw.technology["laser-turret-speed-8"]
          assert(data.writes == 1 and laser and laser.level == 8 and laser.max_level == "infinite")
          assert(laser.effects[1].ammo_category == "laser-turret")
          assert(laser.unit.count_formula == "1*(1025.15625*1.5^(L-8))")
          assert(data.raw.technology["laser-shooting-speed-8"] == nil)
          local continuations = 0
          for _, name in ipairs({"braking-force-8", "inserter-capacity-bonus-8", "research-speed-7",
              "weapon-shooting-speed-7", "worker-robots-storage-4", "laser-turret-speed-8"}) do
            if data.raw.technology[name] then continuations = continuations + 1 end
          end
          assert(continuations == 6)
        ''')

    def test_selected_f018_package_runs_the_actual_reduced_stages(self):
        alias = current_alias("f018")
        package_root = alias.archive_root
        with tempfile.TemporaryDirectory() as temporary:
            temporary = Path(temporary)
            archive = alias.archive_path(temporary)
            pack.build(ROOT / "source", archive, target="f018")
            with zipfile.ZipFile(archive) as package:
                package.extractall(temporary)
            self.lua.globals().player_root = (temporary / package_root).as_posix()
            self.lua.execute(r'''
              package.path = player_root .. "/?.lua;" .. player_root .. "/?/init.lua"
              package.loaded["platform.target"] = nil
              package.preload["platform.target"] = nil
              local target = require("platform.target")
              assert(target.id == "f018" and target.factorio_version == "0.18"
                and target.minimum_base == "0.18.47" and target.reduced
                and target.research_levels and not target.recipe_productivity)

              data = {rows={}}
              function data:extend(rows) self.rows = rows end
              assert(loadfile(player_root .. "/data.lua"))()
              assert(package.loaded["presentation.library"] == nil and package.loaded["runtime.bootstrap"] == nil)

              data = {rows={}}
              function data:extend(rows) self.rows = rows end
              assert(loadfile(player_root .. "/settings.lua"))()
              assert(#data.rows == 127)

              data, settings = historical_stage("f018"), {startup={}}
              data.raw.technology["tank"] = nil
              assert(data.raw.technology.tanks ~= nil)
              assert(loadfile(player_root .. "/data-final-fixes.lua"))()
              assert(data.writes == 1)

              local direct = {
                "recipe-prod-research_character_crafting_speed-1",
                "recipe-prod-research_character_mining_speed-1",
                "recipe-prod-research_character_reach-1",
                "recipe-prod-research_character_walking_speed-1",
                "recipe-prod-research_inventory_capacity-1",
                "recipe-prod-research_cannon_shooting_speed-1",
                "recipe-prod-research_rocket_shooting_speed-1",
                "recipe-prod-research_electric_shooting_speed-1",
                "recipe-prod-research_flamethrower_shooting_speed-1",
                "recipe-prod-research_lab_productivity-1",
                "recipe-prod-research_robot_battery-1",
              }
              for _, name in ipairs(direct) do assert(data.raw.technology[name], name) end
              local continuations = {
                "braking-force-8", "inserter-capacity-bonus-8", "research-speed-7",
                "weapon-shooting-speed-7", "worker-robots-storage-4", "laser-turret-speed-8",
              }
              for _, name in ipairs(continuations) do assert(data.raw.technology[name], name) end
              local laser = data.raw.technology["laser-turret-speed-8"]
              assert(laser.effects[1].type == "gun-speed" and laser.effects[1].ammo_category == "laser-turret")
              assert(data.raw.technology["laser-shooting-speed-8"] == nil)
            ''')

    def test_reduced_control_registers_only_the_unified_api(self):
        self.lua.execute(r'''
          local calls = 0
          remote = {interfaces={}}
          function remote.add_interface(name, members)
            calls = calls + 1
            remote.interfaces[name] = members
          end
          local adapter = load_adapter("control", target("f013", false, false))
          adapter.apply()
          assert(calls == 1 and remote.interfaces["more-infinite-research.api.v1"])
          assert(package.loaded["runtime.bootstrap"] == nil and package.loaded["presentation.library"] == nil)
          game = setmetatable({}, {__index=function() error("old target query must not inspect game") end})
          local status, code = remote.interfaces["more-infinite-research.api.v1"].get_research(1, "finite")
          assert(status == nil and code == "unsupported_capability")
        ''')

    def test_reduced_control_accepts_an_indexable_non_table_remote_proxy(self):
        class RemoteProxy:
            def __init__(self, lua):
                self.interfaces = lua.table()
                self.calls = 0

            def add_interface(self, name, members):
                self.calls += 1
                self.interfaces[name] = members

        proxy = RemoteProxy(self.lua)
        self.lua.globals().remote = proxy
        self.assertNotEqual(self.lua.eval("type(remote)"), "table")
        self.lua.execute(r'''
          local adapter = load_adapter("control", target("f013", false, false))
          adapter.apply()
          assert(remote.interfaces["more-infinite-research.api.v1"] ~= nil)
        ''')
        self.assertEqual(proxy.calls, 1)

    def test_reduced_control_rejects_missing_or_colliding_interface_before_registration(self):
        self.lua.execute(r'''
          local calls = 0
          remote = {}
          function remote.add_interface() calls = calls + 1 end
          local adapter = load_adapter("control", target("f013", false, false))
          local ok, message = pcall(adapter.apply)
          assert(not ok and tostring(message):find("readable remote.interfaces", 1, true))
          assert(calls == 0)

          remote = {interfaces={["more-infinite-research.api.v1"]={}}}
          function remote.add_interface() calls = calls + 1 end
          adapter = load_adapter("control", target("f013", false, false))
          ok, message = pcall(adapter.apply)
          assert(not ok and tostring(message):find("already exists", 1, true))
          assert(calls == 0)
        ''')

    def test_reduced_api_creation_and_productivity_reject_before_native_access(self):
        self.lua.execute(r'''
          local api = load_data_api(target("f013", false, false))
          data = setmetatable({}, {__index=function() error("reduced API must not inspect data") end})
          assert(not api.get_capabilities().technology_creation)
          assert(not api.get_capabilities().technology_family)
          assert(not api.get_capabilities().recipe_productivity)
          local product = api_definition("reduced-productivity-effect")
          product.effects = {{type="change-recipe-productivity", recipe="iron-gear-wheel", change=.02}}
          local ok, message = pcall(api.add_technology, product)
          assert(not ok and tostring(message):find("MIR_API:unsupported_capability", 1, true))
          ok, message = pcall(api.add_productivity, api_definition("reduced-productivity-helper"), {"iron-gear-wheel"}, .02)
          assert(not ok and tostring(message):find("MIR_API:unsupported_capability", 1, true))
          ok, message = pcall(api.add_technologies, {api_definition("reduced-family")})
          assert(not ok and tostring(message):find("MIR_API:unsupported_capability", 1, true))
        ''')

    def test_all_reduced_targets_report_no_recipe_productivity_and_013_014_have_no_level_query(self):
        self.lua.execute(r'''
          local ids = {"f013", "f014", "f015", "f016", "f017", "f100", "f110"}
          for _, id in ipairs(ids) do
            local api = load_data_api(target(id, id ~= "f013" and id ~= "f014", false))
            assert(not api.get_capabilities().technology_creation, id)
            assert(not api.get_capabilities().technology_family, id)
            assert(not api.get_capabilities().recipe_productivity, id)
          end
          for _, id in ipairs({"f013", "f014"}) do
            local api = load_runtime_api(target(id, false, false))
            game = setmetatable({}, {__index=function() error("unsupported query inspected game") end})
            local status, code = api.get_research(1, "finite")
            assert(status == nil and code == "unsupported_capability", id)
          end
        ''')

    def test_level_query_omits_an_unavailable_optional_saved_progress(self):
        self.lua.execute(r'''
          local api = load_runtime_api(target("f110", true, false))
          local technology = setmetatable({
            researched=true, level=4, enabled=true, prototype={max_level="infinite"},
          }, {__index=function(_, key)
            if key == "saved_progress" then error("not provided on this target") end
          end})
          game = {forces={[7]={valid=true, technologies={finite=technology}}}}
          local status, code = api.get_research(7, "finite")
          assert(code == nil and status.level == 4 and status.max_level == "infinite")
          assert(status.saved_progress == nil and api.get_capabilities().research_query)
        ''')

    def test_level_query_returns_unsupported_for_unavailable_required_members(self):
        self.lua.execute(r'''
          local api = load_runtime_api(target("f110", true, false))
          local function query(technology)
            game = {forces={[7]={valid=true, technologies={finite=technology}}}}
            return api.get_research(7, "finite")
          end
          local missing_level = setmetatable({researched=true, enabled=true, prototype={max_level="infinite"}}, {
            __index=function(_, key) if key == "level" then error("unsupported level") end end,
          })
          local status, code = query(missing_level)
          assert(status == nil and code == "unsupported_capability")
          local missing_prototype = setmetatable({researched=true, enabled=true, level=1}, {
            __index=function(_, key) if key == "prototype" then error("unsupported prototype") end end,
          })
          status, code = query(missing_prototype)
          assert(status == nil and code == "unsupported_capability")
          local missing_maximum = setmetatable({}, {
            __index=function(_, key) if key == "max_level" then error("unsupported maximum") end end,
          })
          status, code = query({researched=true, enabled=true, level=1, prototype=missing_maximum})
          assert(status == nil and code == "unsupported_capability")
        ''')

    def test_reduced_adapters_subscribe_only_to_migration_report_events(self):
        root = ROOT / "source/adapters/reduced"
        text = "\n".join(path.read_text() for path in root.glob("*.lua"))
        self.assertNotIn("presentation.library", text)
        self.assertNotIn("runtime.bootstrap", text)
        events = re.findall(r"script\.on_event\(events\.([a-z_]+)", text)
        self.assertCountEqual(events, ["on_gui_click", "on_player_joined_game", "on_player_removed"])
        self.assertNotIn("events.on_tick", text)
        self.assertNotIn("on_nth_tick", text)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lua-runtime-dir", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.lua_runtime_dir.resolve(strict=True)))
    from lupa.lua52 import LuaRuntime
    result = unittest.TextTestRunner(verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(TargetAdapterTests))
    sys.exit(0 if result.wasSuccessful() else 1)
