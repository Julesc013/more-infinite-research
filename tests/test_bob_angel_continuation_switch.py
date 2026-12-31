"""Host checks for the paid casting profile switch observer.

The native runner remains responsible for actual saves, lab work and reloads.
"""

import argparse
import json
from pathlib import Path
import sys
import unittest

from lua_table_values import to_lua


ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests/fixtures/bob-angel-f210-metals-native"
FULL = ROOT / "tests/profiles/bob-angel-full-space-age-f210-2123.json"
NARROW = ROOT / "tests/profiles/bob-tech-f210-2128-5067.json"
ACTOR = "mir-fixture-bob-angel-metals-native"
MIR = "more-infinite-research"


def selection(path):
    return {mod["name"]: mod["version"] for mod in json.loads(path.read_bytes())["mods"]}


class CastingSwitchTests(unittest.TestCase):
    def setup_case(self, version, predecessor, opponent):
        lua = LuaRuntime(unpack_returned_tuples=True)
        all_full = selection(FULL)
        all_narrow = selection(NARROW)
        del all_narrow["mir-fixture-mir5-bob-tech-gameplay"]
        all_narrow.pop(MIR)
        removed = {name: value for name, value in all_full.items() if name not in all_narrow}
        active = all_narrow.copy() if version == "0.3.1" else all_full.copy()
        for built_in in ("base", "space-age", "elevated-rails", "quality", "recycler"):
            active[built_in] = "2.1.28"
        active[MIR], active[ACTOR] = "5.0.21067", version
        changes = {ACTOR: {"old_version": predecessor, "new_version": version}}
        if version in {"0.3.1", "0.3.2", "0.3.3"}:
            key = "old_version" if version == "0.3.1" else "new_version"
            changes.update({name: {key: value} for name, value in removed.items()})
        lua.globals().active = to_lua(lua, active)
        lua.globals().changes = to_lua(lua, changes)
        lua.globals().observer = (FIXTURE / "continuation_switch.lua").as_posix()
        lua.globals().fixture = FIXTURE.as_posix()
        lua.globals().version, lua.globals().opponent = version, opponent
        return lua

    def run_case(self, version, predecessor, opponent=""):
        lua = self.setup_case(version, predecessor, opponent)
        return lua.execute(r'''
          local facts = assert(loadfile(fixture.."/facts.lua"))()
          local red,green,utility,space = "automation-science-pack","logistic-science-pack","utility-science-pack","space-science-pack"
          local actor,mir = "mir-fixture-bob-angel-metals-native","more-infinite-research"
          local tin,zinc = facts.metals[1],facts.metals[2]
          local narrow,capped = version=="0.3.1",version=="0.3.3"
          local force = {index=1,name="player",technologies={},recipes={}}
          local military = {name="military",force=force,saved_progress=0}
          force.technologies.military = military
          force.current_research, force.research_progress = military, 0
          local native_queue = {military}
          local queue_writes = 0
          setmetatable(force,{
            __index=function(_,key) if key=="research_queue" then return native_queue end end,
            __newindex=function(object,key,value)
              if key=="research_queue" then
                queue_writes=queue_writes+1
                native_queue=value
                object.current_research=value[1]
                object.research_progress=value[1] and value[1].saved_progress or 0
              else
                rawset(object,key,value)
              end
            end
          })
          local startup = {}
          for _,name in ipairs{"aluminium","brass","bronze","cobalt_steel","copper_tungsten","glycerol","gold",
              "gunmetal","hydrochloric_acid","hydrofluoric_acid","invar","lead","nickel","nitinol","nitric_acid",
              "platinum","silver","tin","titanium","zinc"} do
            startup["ips-enable-research_material_"..name]={value=true}
          end
          local function technology(metal,id,first,level,price,hidden,enabled,researched,progress,recipes,packs)
            local effects, ingredients = {}, {}
            for _,name in ipairs(packs) do ingredients[#ingredients+1]={name=name,amount=1} end
            if recipes then
              for _,route in ipairs(metal.routes) do
                effects[#effects+1]={type="change-recipe-productivity",recipe=route.recipe,change=.02}
              end
            end
            local value = {valid=true,name=id,force=force,level=level,researched=researched,enabled=enabled,
              saved_progress=progress,research_unit_count=price,research_unit_energy=1800,
              research_unit_ingredients=ingredients,prerequisites={[metal.id]={},[metal.smelting]={},
                  [metal.casting]={},[utility]={},[space]={},[tin.direct[1]]={}},
              prototype={level=first,max_level=first==1 and 3 or 4294967295,hidden=hidden,enabled=true,effects=effects}}
            force.technologies[id]=value
            return value
          end
          local state = {phase="done",labs={},bills={},new_casting={}}
          for _,metal in ipairs{tin,zinc} do
            local defaults = {["ips-cost-base-"]=200,["ips-cost-linear-increment-"]=0,["ips-cost-growth-"]=2,
              ["ips-research-time-"]=30,["ips-effect-per-level-"]=2,["ips-max-level-"]=capped and 5 or 0}
            for prefix,value in pairs(defaults) do startup[prefix..metal.family]={value=value} end
            local early, late = {red},{red}
            if metal==zinc then early[2],late[2]=green,green end
            late[#late+1]=utility
            local retain = not narrow or metal==zinc
            technology(metal,metal.id,1,3,800,narrow,not narrow,true,0,retain,early)
            technology(metal,metal.late,4,6,2000,narrow,not narrow and not capped,false,1/2000,retain,late)
            for _,route in ipairs(metal.routes) do
              force.recipes[route.recipe]={productivity_bonus=retain and .10 or 0,prototype={maximum_productivity=3}}
              local output={is_empty=function()return true end}
              local machine={valid=true,disabled_by_script=true,energy=0,is_crafting=function()return false end,
                get_inventory=function()return output end}
              state.new_casting[#state.new_casting+1]={finished=true,output=444,machine=machine,route=route}
            end
          end
          state.bills = {
            {name=tin.late,level=4,price=1600,science={red,utility}},
            {name=zinc.late,level=4,price=1600,science={red,green,utility}},
            {name=tin.late,level=5,price=1800,science={red,utility}},
            {name=zinc.late,level=5,price=1800,science={red,green,utility}},
          }
          technology(tin,tin.direct[1],1,1,200,not narrow,narrow,false,0,narrow,{red})
          technology(tin,tin.direct[2],4,4,1600,true,false,false,0,false,{red,space})
          technology(tin,"recipe-prod-research_material_tin-bobtech-4",4,4,1600,not narrow,narrow,false,0,narrow,{red,space})
          if not narrow then
            state.continuation_switch={actor=changes[actor].old_version,after={protected=true}}
          end
          for index=1,100 do
            local feed = {}
            local inventory = {is_empty=function()return not next(feed) end,
              insert=function(stack)
                feed[stack.name]=(feed[stack.name] or 0)+stack.count
                return stack.count
              end}
            state.labs[index]={valid=true,disabled_by_script=true,energy=0,feed=feed,
              get_inventory=function()return inventory end,get_stored_durability=function()return {durability=0} end}
          end
          if opponent=="payment" then force.technologies[zinc.late].saved_progress=0
          elseif opponent=="queue" then native_queue={}
          elseif opponent=="effect" then force.recipes[tin.routes[1].recipe].productivity_bonus=.2
          elseif opponent=="alternate" then force.technologies[tin.direct[1]].level=2
          elseif opponent=="cap" then force.technologies[tin.late].enabled=true
          elseif opponent=="missing-profile-change" then changes.angelsbioprocessing=nil
          elseif opponent=="wrong-default" then startup["ips-cost-base-"..tin.family].value=16
          end
          local callbacks, markers, saves = {}, {}, 0
          local environment = {storage=state,settings={startup=startup},
            script={active_mods=active,on_init=function()end,on_load=function(fn)callbacks.load=fn end,
              on_configuration_changed=function(fn)callbacks.configuration=fn end,
              on_event=function(event,fn)callbacks[event]=fn end},
            defines={events={on_tick=1,on_research_finished=2},inventory={lab_input=1,crafter_output=2}},
            game={forces={player=force},tick=12,server_save=function(name)
              assert(name=="mir5-native-complete")
              saves=saves+1
            end},
            prototypes={get_history=function(_,id)
              return {created=opponent=="owner" and id==tin.late and "foreign" or mir}
            end},
            remote={call=function(interface,method,index,id)
              assert(interface=="more-infinite-research.api.v1" and method=="get_research" and index==1)
              local value=assert(force.technologies[id])
              return {name=id,force_index=index,level=value.level,max_level=value.prototype.max_level,
                enabled=value.enabled,researched=value.researched,saved_progress=value.saved_progress}
            end},
            helpers={table_to_json=function(receipt) markers[#markers+1]=receipt;return "{}" end},
            log=function(value)assert(value:find("[MIR5_NATIVE_FIXTURE] RESULT ",1,true))end,
            require=function(name)
              if name=="facts" then return facts end
              assert(name=="production")
              return {route=function(force,route,bonus)
                local recipe=assert(force.recipes[route.recipe])
                assert(math.abs(recipe.productivity_bonus-bonus)<1e-8,"wrong actual productivity")
                return recipe
              end}
            end,
          }
          environment._G=environment
          setmetatable(environment,{__index=_G})
          local function read_control() assert(loadfile(observer,"t",environment))() end
          local ok, failure = pcall(function()
            read_control()
            callbacks.configuration({mod_changes=changes})
            callbacks[1]()
            if version=="0.3.5" then
              for _,metal in ipairs{tin,zinc} do
                local tail=assert(force.current_research)
                assert(tail.name==metal.late and force.research_progress==1/2000)
                local spent={}
                for _,lab in ipairs(state.labs) do
                  for pack,amount in pairs(lab.feed) do
                    spent[pack]=(spent[pack] or 0)+amount
                    if opponent~="unspent" then lab.feed[pack]=nil end
                  end
                end
                assert(spent[red]==1999 and spent[utility]==1999 and spent[green]==(metal==zinc and 1999 or nil))
                tail.level,tail.saved_progress,tail.research_unit_count=7,0,2200
                for _,route in ipairs(metal.routes) do force.recipes[route.recipe].productivity_bonus=.12 end
                native_queue={military}
                force.current_research,force.research_progress=military,0
                callbacks[2]({research=tail,by_script=opponent=="scripted"})
                callbacks[1]()
              end
            end
            for _=1,2 do
              read_control()
              callbacks.load()
              callbacks[1]()
              callbacks[1]()
            end
          end)
          return {ok=ok, failure=tostring(failure), markers=markers, saves=saves, queue_writes=queue_writes}
        ''')

    def test_held_returned_capped_and_relaxed_frames_observe_without_queue_writes(self):
        for version, predecessor, mode, enabled, tin_reward in (
            ("0.3.1", "0.3.0", "narrow", False, 0),
            ("0.3.2", "0.3.1", "return", True, .10),
            ("0.3.3", "0.3.1", "capped-return", False, .10),
            ("0.3.4", "0.3.3", "relax", True, .10),
        ):
            with self.subTest(mode=mode):
                result = self.run_case(version, predecessor)
                self.assertTrue(result["ok"], result["failure"])
                self.assertEqual((1, 0), (result["saves"], result["queue_writes"]))
                self.assertEqual(3, len(result["markers"]))
                self.assertEqual(["initial", "reload", "reload"],
                                 [result["markers"][index]["stage"] for index in (1, 2, 3)])
                row = result["markers"][3]["witnesses"]["after"]
                self.assertEqual(mode, row["phase"])
                self.assertIsNone(row["companion"])
                self.assertEqual("military", row["player_queue"]["names"][1])
                self.assertEqual(tin_reward, row["affected"]["tin"]["rewards"]["angels-plate-tin-2"])
                self.assertEqual(.10, row["affected"]["zinc"]["rewards"]["angels-plate-zinc"])
                for name in ("tin", "zinc"):
                    late = row["affected"][name]["late"]
                    self.assertEqual((6, 2000, 1 / 2000, enabled),
                                     (late["level"], late["price"], late["parked"], late["enabled"]))

    def test_settlement_requires_exact_remaining_bill_and_restores_unrelated_head(self):
        result = self.run_case("0.3.5", "0.3.2")
        self.assertTrue(result["ok"], result["failure"])
        self.assertEqual((1, 2), (result["saves"], result["queue_writes"]))
        receipt = result["markers"][3]["witnesses"]
        for index, name in enumerate(("tin", "zinc"), start=1):
            paid = receipt["payments"][index]
            self.assertEqual((1, 1999), (paid["initial_paid"], paid["additional"]))
            stage = receipt["after"]["affected"][name]["late"]
            self.assertEqual((7, 2200, 0), (stage["level"], stage["price"], stage["parked"]))
        self.assertEqual("military", receipt["after"]["player_queue"]["names"][1])

    def test_invalid_ownership_queue_settings_or_payment_fail_before_pass_marker(self):
        for version, predecessor, opponent, reason in (
            ("0.3.1", "0.3.0", "missing-profile-change", "missing expected profile change"),
            ("0.3.1", "0.3.0", "payment", "wrong parked research"),
            ("0.3.2", "0.3.1", "queue", "queue or current payment changed"),
            ("0.3.2", "0.3.1", "owner", "wrong identity or enablement"),
            ("0.3.2", "0.3.1", "alternate", "wrong progression or quote"),
            ("0.3.2", "0.3.1", "effect", "wrong actual productivity"),
            ("0.3.2", "0.3.1", "wrong-default", "incorrect startup setting"),
            ("0.3.3", "0.3.1", "cap", "wrong identity or enablement"),
            ("0.3.5", "0.3.4", "scripted", "unexpected or scripted continuation completion"),
            ("0.3.5", "0.3.4", "unspent", "an inherited lab still has science"),
        ):
            with self.subTest(opponent=opponent):
                result = self.run_case(version, predecessor, opponent)
                self.assertFalse(result["ok"])
                self.assertIn(reason, result["failure"])
                self.assertEqual((0, 0), (result["saves"], len(result["markers"])))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lua-runtime-dir", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.lua_runtime_dir.resolve(strict=True)))
    from lupa.lua52 import LuaRuntime
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(CastingSwitchTests))
    sys.exit(0 if result.wasSuccessful() else 1)
