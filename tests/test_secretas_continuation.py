"""Recovered Secretas finite-tail expectations through current source; host only."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

from historical_sources import read_published_source
from mir_test_versions import current_alias
from generator_world import build_generator_world, lua_table, plain_lua, read_generator_fixture_inputs
from lifecycle_world import build_lifecycle_world
from worker_storage_recovery_fixture import MINIMAL_NATIVE_FACTS

ROOT = Path(__file__).resolve().parents[1]
SCIENCE_SOURCE_ORACLE, K2SO_MATERIAL_NATIVE = read_generator_fixture_inputs()
EDITIONS = json.loads((ROOT / "targets/editions.json").read_text())["targets"]
NINE = "worker-robots-storage-9"
PACKS = [name + "-science-pack" for name in (
    "automation", "logistic", "chemical", "production", "utility", "space",
    "metallurgic", "electromagnetic", "agricultural", "cryogenic", "golden", "promethium")]


def finite_inputs():
    # Independent literal facts shared by exact Secretas1.0.33 and1.0.37:
    # technology.lua BEF84B51... and0073FC1A..., retained under CONT07.
    # Do not obtain expectations from MIR's candidate selector.
    return {"worker-robots-storage-" + str(level): {
        "type": "technology", "name": "worker-robots-storage-" + str(level),
        "upgrade": True, "prerequisites": ["worker-robots-storage-" + str(level - 1)]
            + (["planet-discovery-secretas"] if level == 4 else []),
        "effects": [{"type": "worker-robot-storage", "modifier": 1}],
        "unit": {"count": 900 * 2 ** (level - 4), "time": 60,
                 "ingredients": [[name, 1] for name in (PACKS if level == 8 else PACKS[:-1])]},
        "foreign_field": {"preserve": [level, "Secretas"]},
    } for level in range(4, 9)}


class SecretasContinuationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        original = read_published_source(ROOT,
            "fixtures/assert-secretas-finite-continuation-hotfix/control.lua",
            "B1868A92B32D7F5BE4D2470AAD53139CEC65A182030F3A55D01E49456F238703").decode()
        assert original.count("local function queue(") == 1
        # Retain the original shape/effect/science assertions. Historical
        # engine/mod version guards and native save callbacks are not run here.
        cls.original_oracle = original.split("local function queue(", 1)[0] + "\nreturn technologies"

    def stage(self, target_id="f210", inputs=None, changes=None, provider=True):
        lua = build_generator_world(
            LuaRuntime, source_root=ROOT / "source",
            science_sources=SCIENCE_SOURCE_ORACLE["profiles"],
            material_native=K2SO_MATERIAL_NATIVE,
        )
        version = current_alias(target_id).distribution_version
        lua.globals().selected_target = lua_table(lua, {
            **EDITIONS[target_id], "id": target_id, "distribution_version": version})
        lua.globals().finite_rows = lua_table(lua, inputs if inputs is not None else finite_inputs())
        lua.globals().selected_changes = lua_table(lua, changes or {})
        lua.globals().selected_provider = provider
        lua.execute('''
          local target=require("platform.target")
          for key,value in pairs(selected_target) do target[key]=value end
          mods={base=target.minimum_base,["space-age"]=target.minimum_base}
          if selected_provider then mods.secretas=target.id=="f200" and "1.0.33" or "1.0.37" end
          package.loaded["research.settings"]=nil
          config=require("research.settings")
          local startup={}
          for _,spec in ipairs(config.prototypes()) do startup[spec.name]={value=spec.default_value} end
          for name,value in pairs(selected_changes) do startup[name].value=value end
          settings,data,helpers,log={startup=startup},full_world(mods,true),nil,function() end
          -- The always-present default preservation row retains native2 as
          -- an authored prerequisite even while public research starts at9.
          data.raw.technology["worker-robots-storage-2"]=data.raw.technology["worker-robots-storage-2"]
            or {type="technology",name="worker-robots-storage-2"}
          data.raw.technology["worker-robots-storage-3"]=data.raw.technology["worker-robots-storage-3"]
            or {type="technology",name="worker-robots-storage-3",prerequisites={"worker-robots-storage-2"},
              effects={{type="worker-robot-storage",modifier=1}},
              unit={count=450,time=60,ingredients={{"automation-science-pack",1}}}}
          for name,row in pairs(finite_rows) do data.raw.technology[name]=row end
          data.raw.technology["planet-discovery-secretas"] =
            {type="technology", name="planet-discovery-secretas", enabled=true}
          data.raw.tool["golden-science-pack"]={}
          data.raw.lab.fixture.inputs[#data.raw.lab.fixture.inputs+1]="golden-science-pack"
          function data:extend(rows)
            self.writes=self.writes+1;self.emitted=rows
            for _,row in ipairs(rows) do
              self.raw[row.type]=self.raw[row.type] or {}
              assert(self.raw[row.type][row.name]==nil,"duplicate publication")
              self.raw[row.type][row.name]=row
            end
          end
          dofile(player_root.."/data.lua")
          data.writes,data.emitted=0,nil
        ''')
        return lua

    def pipeline(self, lua):
        lua.execute("dofile(data_final_path)")

    def oracle(self, lua):
        lua.execute('''
          local technologies={}
          for level=4,9 do
            local name="worker-robots-storage-"..level
            local row=data.raw.technology[name]
            if row then
              local prerequisites,science={},{}
              for _,id in ipairs(row.prerequisites or {}) do prerequisites[#prerequisites+1]={name=id} end
              for _,item in ipairs(row.unit.ingredients) do science[#science+1]={name=item[1],amount=item[2]} end
              technologies[name]={name=name,prototype={effects=row.effects,
                max_level=row.max_level=="infinite" and 4294967295 or level},
                prerequisites=prerequisites,research_unit_ingredients=science}
            end
          end
          game={forces={player={technologies=technologies}}}
        ''')
        lua.execute(self.original_oracle)()

    def test_full_pipeline_preserves_five_finite_inputs_and_satisfies_published_oracle(self):
        for target_id in ("f200", "f210"):
            with self.subTest(target=target_id):
                lua = self.stage(target_id)
                self.pipeline(lua)
                self.assertEqual(1, lua.globals().data.writes)
                for name, expected in finite_inputs().items():
                    self.assertEqual(expected, plain_lua(lua.globals().data.raw.technology[name]))
                row = plain_lua(lua.globals().data.raw.technology[NINE])
                self.assertEqual(["worker-robots-storage-8"], row["prerequisites"])
                self.assertEqual([[name, 1] for name in PACKS], row["unit"]["ingredients"])
                self.assertEqual([{"type": "worker-robot-storage", "modifier": 1}], row["effects"])
                self.oracle(lua)
                lua.execute('''
                  data.raw.technology["worker-robots-storage-9"].unit.ingredients[11][1]="caller-mutated"
                  data.raw.technology["worker-robots-storage-9"].effects[1].modifier=31
                  assert(data.raw.technology["worker-robots-storage-8"].unit.ingredients[11][1]=="golden-science-pack")
                  assert(data.raw.technology["worker-robots-storage-8"].effects[1].modifier==1)
                ''')

    def test_inherited_and_explicit_settings_use_last_finite_stage_without_mutation(self):
        inputs = finite_inputs()
        inputs["worker-robots-storage-8"]["effects"][0]["modifier"] = 3
        inputs["worker-robots-storage-8"]["unit"]["time"] = 37
        for target_id in ("f200", "f210"):
            for effect, time in ((1, 0), (2, 19)):
                lua = self.stage(target_id, inputs, {
                    "mir-cost-base-worker-robots-storage": 0,
                    "mir-cost-growth-worker-robots-storage": 0,
                    "mir-effect-per-level-worker-robots-storage": effect,
                    "mir-research-time-worker-robots-storage": time})
                self.pipeline(lua)
                row = lua.globals().data.raw.technology[NINE]
                self.assertEqual(3 * effect, row.effects[1].modifier)
                self.assertEqual(time or 37, row.unit.time)
                evaluate = lua.eval("function(text,L) return load('return function(L) return '..text..' end')()(L) end")
                self.assertAlmostEqual(28800, evaluate(row.unit.count_formula, 9), delta=.1)
                self.assertAlmostEqual(57600, evaluate(row.unit.count_formula, 10), delta=.2)
                for name, expected in inputs.items():
                    self.assertEqual(expected, plain_lua(lua.globals().data.raw.technology[name]))

    def test_disabled_continuation_keeps_identity_and_finite_chain(self):
        lua = self.stage(changes={"mir-enable-worker-robots-storage": False})
        self.pipeline(lua)
        self.assertFalse(lua.globals().data.raw.technology[NINE].enabled)
        for name, expected in finite_inputs().items():
            self.assertEqual(expected, plain_lua(lua.globals().data.raw.technology[name]))

    def test_each_qualified_existing_infinite_stage_keeps_ownership_and_full_definition(self):
        for target_id in ("f200", "f210"):
            for level in range(4, 10):
                inputs = finite_inputs()
                name = "worker-robots-storage-" + str(level)
                inputs[name] = deepcopy(inputs.get(name, inputs["worker-robots-storage-8"]))
                inputs[name].update(name=name, max_level="infinite", level=level,
                                    prerequisites=["worker-robots-storage-" + str(level - 1)])
                if level < 8:
                    adverse = self.stage(target_id, inputs)
                    with self.assertRaises(LuaError):
                        self.pipeline(adverse)
                    self.assertEqual(0, adverse.globals().data.writes)
                for later in range(level + 1, 10):
                    inputs.pop("worker-robots-storage-" + str(later), None)
                lua = self.stage(target_id, inputs)
                for later in range(level + 1, 10):
                    lua.globals().data.raw.technology["worker-robots-storage-" + str(later)] = None
                self.pipeline(lua)
                self.assertEqual(inputs[name], plain_lua(lua.globals().data.raw.technology[name]))
                if level != 9:
                    self.assertIsNone(lua.globals().data.raw.technology[NINE])

    def test_missing_malformed_and_unrelated_inputs_refuse_without_publication(self):
        opponents = []
        for level in range(4, 9):
            inputs = finite_inputs()
            del inputs["worker-robots-storage-" + str(level)]
            opponents.append(inputs)
        for field, value in (("prerequisites", []), ("effects", [])):
            inputs = finite_inputs()
            inputs["worker-robots-storage-8"][field] = value
            opponents.append(inputs)
        for field, value in (("count", 0), ("time", 0), ("ingredients", [["golden-science-pack", 0]])):
            inputs = finite_inputs()
            inputs["worker-robots-storage-8"]["unit"][field] = value
            opponents.append(inputs)
        inputs = finite_inputs()
        inputs[NINE] = {"name": NINE, "type": "technology", "max_level": "infinite",
                        "effects": [{"type": "laboratory-speed", "modifier": .3}]}
        opponents.append(inputs)
        for inputs in opponents:
            lua = self.stage(inputs=inputs)
            with self.assertRaises(LuaError):
                self.pipeline(lua)
            self.assertEqual(0, lua.globals().data.writes)
            for name, expected in inputs.items():
                self.assertEqual(expected, plain_lua(lua.globals().data.raw.technology[name]))

    def test_valid_unnamed_provider_continues_and_internal_duplicates_still_refuse(self):
        lua = self.stage(provider=False)
        # The previous expectation required a crash for these same valid
        # finite inputs without the Secretas flag. Ownership follows the
        # actual connected chain, not the provider's display name.
        self.pipeline(lua)
        self.assertEqual(1, lua.globals().data.writes)
        for name, expected in finite_inputs().items():
            self.assertEqual(expected, plain_lua(lua.globals().data.raw.technology[name]))
        self.oracle(lua)
        lua = self.stage()
        lua.execute('''
          local selected=modern_catalogue.continuations(mods,data.raw)
          local row
          for _,definition in ipairs(selected) do
            if definition.id=="worker-robots-storage-9" then row=modern.continuation(definition,config.resolve(settings.startup)) end
          end
          refused({row,row},data,"duplicate technology worker-robots-storage-9")
        ''')

    def test_runtime_creator_controls_caps_and_earlier_foreign_tail_suppression(self):
        for target_id in ("f200", "f210"):
            for level in range(4, 10):
                for mir_created in (False, True):
                    lua = self.stage(target_id)
                    lua.globals().selected_level, lua.globals().mir_created = level, mir_created
                    lua.execute('''
                      local name="worker-robots-storage-"..selected_level
                      local technologies={}
                      for level=4,8 do technologies["worker-robots-storage-"..level]={max_level=level} end
                      technologies[name]={max_level=4294967295,enabled=true}
                      if mir_created then technologies["worker-robots-storage-9"]={max_level=4294967295,enabled=true} end
                      prototypes={recipe={},technology=technologies,get_history=function(kind,id)
                        assert(kind=="technology")
                        return {created=mir_created and id=="worker-robots-storage-9" and "more-infinite-research" or "secretas",
                          changed={"science-spread"}}
                      end}
                      script={active_mods=mods}
                      game=setmetatable({}, {__index=function() error("parse read game") end})
                      for _,id in ipairs({"research.catalogue","runtime.catalogue","runtime.lifecycle","runtime.configuration"}) do
                        package.loaded[id]=nil
                      end
                      local catalogue=require("runtime.catalogue")
                      local nine
                      for _,row in ipairs(catalogue.declared()) do if row.id=="worker-robots-storage-9" then nine=row end end
                      assert((nine~=nil)==mir_created,"wrong ownership for MIR9")
                      if nine then assert(nine.family=="worker-robots-storage" and nine.progression==9) end
                      settings.startup["mir-max-level-worker-robots-storage"].value=10
                      local native={name="worker-robots-storage-9",valid=true,level=11,enabled=true,
                        researched=false,saved_progress=.27,visible_when_disabled=false,
                        prototype=technologies["worker-robots-storage-9"] or {max_level=4294967295,enabled=true}}
                      local world={index=1,valid=true,technologies={[native.name]=native},research_queue={}}
                      game,storage={forces={[1]=world}},{}
                      local lifecycle=require("runtime.lifecycle")
                      assert((lifecycle.cap_limits(world)[native.name]~=nil)==mir_created)
                      lifecycle.on_init()
                      assert(native.enabled==not mir_created and native.level==11 and native.saved_progress==.27)
                      local records=storage.mir_caps and storage.mir_caps.owned_disabled[1]
                      assert((records and records[native.name]~=nil or false)==mir_created)
                    ''')

    def test_provider_changes_refuse_before_writes_but_existing_provider_upgrade_is_admitted(self):
        for target_id in ("f200", "f210"):
            lua = build_lifecycle_world(LuaRuntime, source_root=ROOT / "source")
            lua.globals().target_id = target_id
            lua.execute('''
              local target=require("platform.target");target.id=target_id
              local world=force(1,{}, {},nil,nil)
              for _,change in ipairs({{new_version="1.0.37"},{old_version="1.0.37"}}) do
                local saved=setmetatable({}, {__newindex=function() error("state write before Secretas guard") end})
                boot({[1]=world},0,"",saved,nil,0,{base=target.minimum_base})
                local ok,message=pcall(handlers.configuration,{mod_changes={secretas=change}})
                assert(not ok and tostring(message):find("cannot safely add or remove Secretas",1,true),tostring(message))
                assert(next(saved)==nil and #world.research_queue==0)
              end
              boot({[1]=world},0,"",nil,nil,0,{base=target.minimum_base})
              handlers.configuration({mod_changes={secretas={new_version="1.0.37"},
                ["more-infinite-research"]={new_version=target.distribution_version}}})
              handlers.configuration({mod_changes={secretas={old_version="1.0.33",new_version="1.0.37"}}})
            ''')

    def test_unchanged_unrecorded_nine_and_eleven_persist_history_before_next_configuration(self):
        for target_id in ("f200", "f210"):
            for old_patch in (9, 11):
                with self.subTest(target=target_id, predecessor=old_patch):
                    lua = LuaRuntime(unpack_returned_tuples=True)
                    lua.globals().player_root = (ROOT / "source").as_posix()
                    lua.globals().history_target = target_id
                    lua.globals().history_old_patch = old_patch
                    lua.globals().current_version = current_alias(target_id).distribution_version
                    lua.execute('''
                      package.path=player_root.."/?.lua;"..player_root.."/?/init.lua"; package.cpath=""
                      package.loaded["platform.target"]={id=history_target,
                        minimum_base=history_target=="f200"and"2.0.77"or"2.1.23",
                        distribution_version=current_version}
                      local codec=tonumber(history_target:sub(2))*100
                      local mir="more-infinite-research"
                      local old=string.format("5.0.%05d",codec+history_old_patch)
                      script={active_mods={base=history_target=="f200" and "2.0.77" or "2.1.24",
                        secretas="1.0.38",[mir]=current_version}}
                      storage={};game={forces={}}
                      function secretas_route()
                        local finite={}
                        for level=4,8 do finite[#finite+1]={name="worker-robots-storage-"..level,
                          max_level=level,provider="secretas"} end
                        return {technology="worker-robots-storage-9",level=9,
                          predecessor="worker-robots-storage-8",owned=true,finite=finite}
                      end
                      function mir_update()
                        return {mod_startup_settings_changed=false,
                          mod_changes={[mir]={old_version=old,new_version=current_version}}}
                      end
                    ''')
                    lua.execute(MINIMAL_NATIVE_FACTS)
                    lua.execute('''
                      install_worker_recovery_facts()
                      settings={startup={}} -- Native control always supplies this global.
                      local history=require("runtime.worker_robot_storage")
                      local selected=secretas_route()
                      local plan=history.preflight(mir_update(),selected)
                      assert(plan~=nil and storage.mir_worker_storage_route==nil)
                      history.apply(plan)
                      local saved=storage.mir_worker_storage_route
                      assert(saved and saved.route.technology=="worker-robots-storage-9")
                      assert(saved.route~=selected and saved.route.finite~=selected.finite)
                      selected.finite[1].provider="caller-mutated"
                      assert(saved.route.finite[1].provider=="secretas")
                      history.apply(history.preflight({mod_startup_settings_changed=false,
                        mod_changes={unrelated={new_version="1.0"}}},secretas_route()))
                      assert(storage.mir_worker_storage_route==saved)
                      for _=1,2 do
                        package.loaded["runtime.worker_robot_storage"]=nil
                        history=require("runtime.worker_robot_storage")
                        history.on_load(secretas_route())
                        assert(storage.mir_worker_storage_route==saved)
                      end

                      for _,opponent in ipairs({"unknown-version","settings","provider-added",
                          "provider-updated","foreign-owner"}) do
                        storage={}
                        local event=mir_update()
                        local route=secretas_route()
                        if opponent=="unknown-version" then
                          event.mod_changes["more-infinite-research"].old_version=
                            string.format("5.0.%05d",tonumber(history_target:sub(2))*100+8)
                        elseif opponent=="settings" then event.mod_startup_settings_changed=true
                        elseif opponent=="provider-added" then event.mod_changes.secretas={new_version="1.0.38"}
                        elseif opponent=="provider-updated" then
                          event.mod_changes.secretas={old_version="1.0.37",new_version="1.0.38"}
                        else route.owned=false;route.provider="foreign-infinite" end
                        local ok,message=pcall(history.preflight,event,route)
                        assert(not ok and tostring(message):find("MIR-WORKER-HISTORY",1,true),opponent)
                        assert(next(storage)==nil,opponent.." wrote history before refusal")
                      end
                    ''')

    def test_existing_paid_nine_and_foreign_current_work_keep_owned_cap_restoration(self):
        for target_id in ("f200", "f210"):
            lua = self.stage(target_id)
            self.pipeline(lua)
            lua.execute('''
              local target=require("platform.target")
              local prototype=data.raw.technology["worker-robots-storage-9"]
              prototype.max_level,prototype.enabled=4294967295,true
              local native={name=prototype.name,valid=true,level=12,researched=false,
                enabled=true,visible_when_disabled=false,saved_progress=.27,prototype=prototype}
              local current={name="foreign-current",valid=true,level=3,enabled=true,saved_progress=0}
              local world={index=1,valid=true,technologies={[native.name]=native,[current.name]=current},
                research_queue={current,native},current_research=current,research_progress=.42}
              current.force,native.force=world,world
              prototypes={recipe={},technology={[native.name]=prototype},get_history=function(kind,name)
                assert(kind=="technology" and name==native.name)
                return {created="more-infinite-research",changed={"science-spread"}}
              end}
              script,game,storage={active_mods=mods},{forces={[1]=world}},{}
              settings.startup["mir-max-level-worker-robots-storage"].value=10
              for _,id in ipairs({"research.catalogue","runtime.catalogue","runtime.lifecycle","runtime.configuration"}) do
                package.loaded[id]=nil
              end
              require("runtime.lifecycle").on_configuration_changed({mod_changes={
                ["more-infinite-research"]={old_version="4.7."..(tonumber(target.id:sub(2))*100+3),
                  new_version=target.distribution_version}}})
              assert(not native.enabled and native.level==12 and native.saved_progress==.27 and not native.researched)
              assert(storage.mir_caps.owned_disabled[1][native.name].disabled)
              assert(#world.research_queue==1 and world.research_queue[1]==current)
              assert(world.current_research==current and world.research_progress==.42)
              -- Simulate the next control parse under the uncapped startup
              -- selection; retained storage is preserved, not reconstructed.
              settings.startup["mir-max-level-worker-robots-storage"].value=0
              package.loaded["runtime.configuration"],package.loaded["runtime.lifecycle"]=nil,nil
              require("runtime.lifecycle").on_configuration_changed({})
              assert(native.enabled and native.level==12 and native.saved_progress==.27 and not native.researched)
              local rights=storage.mir_caps and storage.mir_caps.owned_disabled[1]
              assert(rights==nil or rights[native.name]==nil)
              assert(world.current_research==current and world.research_progress==.42)
            ''')


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lua-runtime-dir", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.lua_runtime_dir.resolve(strict=True)))
    from lupa.lua52 import LuaRuntime, LuaError
    result = unittest.TextTestRunner(verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(SecretasContinuationTests))
    sys.exit(0 if result.wasSuccessful() else 1)
