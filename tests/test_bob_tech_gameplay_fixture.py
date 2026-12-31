"""Host controls for the bounded F210 BobTech plus Angel gameplay fixture.

These controls keep the independent historical route facts and specify the
new Tin continuation and its default prices separately. Native execution
supplies the actual lab, save and reload observations.
"""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests/fixtures/bob-tech-gameplay"
HISTORICAL_PROFILE = ROOT / "tests/profiles/bob-tech-f210-2123.json"
PROFILE = ROOT / "tests/profiles/bob-tech-f210-2128-5067.json"
FACTS = ROOT / "tests/fixtures/bob-tech-f210-captured-facts.json"
DIRECT_TIN = "recipe-prod-research_material_tin-4"
NARROW_TIN = "recipe-prod-research_material_tin-bobtech-4"
EARLY_TIN = "recipe-prod-research_material_tin-1"

OFFICIAL = ("base", "elevated-rails", "quality", "recycler", "space-age")
CONSUMPTION = {
    "automation-science-pack": 14400,
    "logistic-science-pack": 9600,
    "space-science-pack": 10200,
}


def lua_value(runtime, value):
    if isinstance(value, dict):
        return runtime.table_from({key: lua_value(runtime, item) for key, item in value.items()})
    if isinstance(value, list):
        return runtime.table_from([lua_value(runtime, item) for item in value])
    return value


def ordinary_rows(rows):
    return [{"type": row["type"], "name": row["name"], "amount": row["amount"]} for row in rows]


def stage_row(family, stage_name):
    stage = family[stage_name]
    finite = stage_name == "early"
    row = {
        "type": "technology", "name": stage["id"], "level": stage["level"],
        "upgrade": True, "max_level": stage["max_level"], "order": stage["order"],
        "enabled": True, "prerequisites": stage["prerequisites"],
        "unit": {
            "count_formula": stage["count_formula"], "time": stage["time"],
            "ingredients": [[name, 1] for name in stage["science"]],
        },
        "effects": [{
            "type": "change-recipe-productivity", "recipe": route["recipe"], "change": .02,
        } for route in family["routes"]],
    }
    if not finite:
        row.update(show_levels_info=False, visible_when_disabled=True)
    return row


def raw_fixture(facts):
    technology, item, recipe = {}, {}, {}
    for family in facts["families"]:
        item[family["item"]] = {"icon": family["icon"], "icon_size": family["icon_size"]}
        for route in family["routes"]:
            recipe[route["recipe"]] = {
                "enabled": False, "hidden": False, "allow_productivity": True,
                "maximum_productivity": route["maximum_productivity"],
                "ingredients": ordinary_rows(route["ingredients"]),
                "results": ordinary_rows(route["results"]),
            }
            technology[route["owner"]] = {
                "enabled": True, "prerequisites": route["owner_prerequisites"],
                "unit": {"ingredients": ordinary_rows(route["owner_science"])},
                "effects": [{"type": "unlock-recipe", "recipe": route["recipe"]}],
            }
        technology[family["early"]["id"]] = stage_row(family, "early")
        if "continuation" in family:
            technology[family["continuation"]["id"]] = stage_row(family, "continuation")
    for family in facts["families"]:
        for stage_name in ("early", "continuation"):
            for prerequisite in family.get(stage_name, {}).get("prerequisites", []):
                technology.setdefault(prerequisite, {"name": prerequisite})
    technology[DIRECT_TIN] = {"hidden": True, "effects": []}
    return {"item": item, "recipe": recipe, "technology": technology}


def runtime_spec(facts):
    return [{
        "key": family["key"],
        "early": family["early"]["id"],
        "tail": family["continuation"]["id"],
        "recipes": [route["recipe"] for route in family["routes"]],
        "early_packs": family["early"]["science"],
        "tail_packs": family["continuation"]["science"],
    } for family in facts["families"]]


class BobTechGameplayFixtureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.historical = json.loads(FACTS.read_text(encoding="utf-8"))
        cls.facts = deepcopy(cls.historical)
        tin = cls.facts["families"][0]
        assert tin["early"]["id"] == EARLY_TIN and "continuation" not in tin
        tin["continuation"] = {
            "id": NARROW_TIN, "level": 4, "max_level": "infinite",
            "order": "p[research_material_tin__continuation]",
            "count_formula": "1600+200*(L-4)", "time": 30,
            "science": ["automation-science-pack", "space-science-pack"],
            "prerequisites": ["automation-science-pack", "angels-tin-smelting-1", "angels-tin-casting-2",
                              "space-science-pack", EARLY_TIN],
        }
        cls.raw = raw_fixture(cls.facts)
        cls.active = dict(cls.historical["required_mods"])
        cls.active.update(dict.fromkeys(OFFICIAL, "2.1.28"))
        cls.active["angelsrefining"] = "2.1.3"
        cls.active["mir-fixture-mir5-active-mods-observer"] = "0.1.0"
        cls.active["more-infinite-research"] = "5.0.21067"
        cls.active["mir-fixture-mir5-bob-tech-gameplay"] = "0.2.0"

    def setUp(self):
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        self.lua.globals().data_fixture = (FIXTURE / "data-final-fixes.lua").as_posix()
        self.lua.globals().control_fixture = (FIXTURE / "control.lua").as_posix()
        runner = (ROOT / "tools/Invoke-NativeFixture.ps1").read_text(encoding="utf-8")
        saves = re.findall(r"\$complete=Join-Path \$writeData 'saves/([^'/]+)\.zip'", runner)
        self.assertEqual(["mir5-native-complete"], saves)

    def run_data_fixture(self, raw):
        self.lua.globals().raw_fixture = lua_value(self.lua, raw)
        return self.lua.execute(r'''
            data = {raw = raw_fixture}
            return pcall(assert(loadfile(data_fixture)))
        ''')

    def test_profile_and_info_pin_the_complete_independent_f210_closure(self):
        profile = json.loads(PROFILE.read_text(encoding="utf-8"))
        self.assertEqual(("mir5-bob-tech-gameplay-native-selection", "f210", "Defaults"),
                         (profile["kind"], profile["target"], profile["settings_mode"]))
        self.assertEqual("2.1.28", profile["engine"]["version"])
        self.assertEqual("2903BC4C02F4FE2E00098156B4C6BF63DEABD33B61768EB3ECA3239BED3ADA56",
                         profile["engine"]["sha256"])
        older = json.loads(HISTORICAL_PROFILE.read_text(encoding="utf-8"))
        self.assertEqual(self.historical["historical_input_source_commit"],
                         older["source_selection"]["historical_source_commit"])
        self.assertEqual(self.historical["profile_sha256"], older["source_selection"]["sha256"])
        self.assertEqual("E0FF04FE281B39BD54AF35B3769F3E320D696E5313E4810EE28F92F72FF443B9",
                         older["source_selection"]["settings_sha256"])
        self.assertEqual(self.active, {entry["name"]: entry["version"] for entry in profile["mods"]})
        expected_archives = {
            entry for entry in self.facts["required_mods"]
            if entry not in {"base", "space-age"}
        }
        expected_archives.add("mir-fixture-mir5-active-mods-observer")
        self.assertEqual(expected_archives, {
            name.rsplit("_", 1)[0] for name in profile["archive_sha256"]
        })
        self.assertEqual(11, len(self.facts["required_mods"]) - 2)
        self.assertEqual("1695975EB9BB9B08AC00E8C337BBBE7B043E74D6A48B99E9F3771EF8B1BA0EBF",
                         profile["archive_sha256"]["angelsrefining_2.1.3.zip"])
        for path, sha in older["archive_sha256"].items():
            if path == "mir-fixture-mir5-active-mods-observer_0.1.0.zip":
                # The 2.1.28 runner uses the current observer archive. Both
                # of its uncompressed members match the tracked observer.
                self.assertEqual("A15A7D628D66953D2E0C4D4FA288F47CBF9C5678327C7EB3D23ADB5DC78331C0",
                                 profile["archive_sha256"][path])
            elif path != "angelsrefining_2.1.2.zip":
                self.assertEqual(sha, profile["archive_sha256"][path], path)
        self.assertEqual("tests/fixtures/bob-tech-gameplay", profile["fixture"]["root"])
        self.assertEqual(["info.json", "data-final-fixes.lua", "control.lua"],
                         profile["fixture"]["included_members"])
        info = json.loads((FIXTURE / "info.json").read_text(encoding="utf-8"))
        self.assertEqual(("mir-fixture-mir5-bob-tech-gameplay", "0.2.0", "2.1"),
                         (info["name"], info["version"], info["factorio_version"]))
        self.assertIn("angelssmelting = 2.1.1", info["dependencies"])
        self.assertIn("more-infinite-research = 5.0.21067", info["dependencies"])

    def test_data_preflight_checks_six_stages_at_ordinary_terms_and_keeps_direct_tin_dormant(self):
        result = self.run_data_fixture(deepcopy(self.raw))
        self.assertTrue(result[0] if isinstance(result, tuple) else result,
                        result[1] if isinstance(result, tuple) else result)
        raw = self.lua.globals().data["raw"]
        observed = []
        for family in self.facts["families"]:
            for stage_name in ("early", "continuation"):
                if stage_name not in family:
                    continue
                stage = family[stage_name]
                row = raw["technology"][stage["id"]]
                observed.append(stage["id"])
                self.assertEqual((stage["count_formula"], None, 30),
                                 (row["unit"]["count_formula"], row["unit"]["count"], row["unit"]["time"]))
                self.assertEqual([route["recipe"] for route in family["routes"]],
                                 [row["effects"][index]["recipe"]
                                  for index in range(1, len(family["routes"]) + 1)])
        self.assertTrue(raw["technology"][DIRECT_TIN]["hidden"])
        self.assertEqual(0, len(raw["technology"][DIRECT_TIN]["effects"]))
        self.assertEqual([
            EARLY_TIN, NARROW_TIN,
            "recipe-prod-research_material_gunmetal-1",
            "recipe-prod-research_material_gunmetal-4",
            "recipe-prod-research_material_invar-1",
            "recipe-prod-research_material_invar-4",
        ], observed)

    def test_current_material_constructor_satisfies_the_fixture_observer(self):
        upstream = deepcopy(self.raw)
        streams = {}
        for family in self.facts["families"]:
            upstream["technology"].pop(family["early"]["id"])
            upstream["technology"].pop(family["continuation"]["id"])
            streams[family["key"]] = {"enabled": True, "base_cost": 200, "linear_increment": 0,
                                      "growth_factor": 2, "research_time": 30, "effect_percent": 2, "max_level": 0}
        self.lua.globals().source = (ROOT / "source").as_posix()
        self.lua.globals().raw_fixture = lua_value(self.lua, upstream)
        self.lua.globals().active = lua_value(self.lua, self.active)
        self.lua.globals().values = lua_value(self.lua, {"streams": streams})
        result = self.lua.execute(r'''
          package.path = source .. "/?.lua;" .. source .. "/?/init.lua"
          local target = require("platform.target")
          target.id, target.factorio_version, target.productivity_ignores_stats = "f210", "2.1", true
          local emitted = require("compatibility.bob_tech_materials").technologies(values, raw_fixture, active)
          assert(#emitted == 6)
          for _, row in ipairs(emitted) do raw_fixture.technology[row.name] = row end
          data = {raw = raw_fixture}
          return pcall(assert(loadfile(data_fixture)))
        ''')
        self.assertTrue(result[0] if isinstance(result, tuple) else result,
                        result[1] if isinstance(result, tuple) else result)

    def test_omitted_native_maximum_keeps_all_six_preflight_rows_and_explicit_drift_refuses(self):
        omitted = deepcopy(self.raw)
        for recipe in omitted["recipe"].values():
            del recipe["maximum_productivity"]
        result = self.run_data_fixture(omitted)
        self.assertTrue(result[0] if isinstance(result, tuple) else result)
        for family in self.facts["families"]:
            for stage_name in ("early", "continuation"):
                if stage_name in family:
                    row = self.lua.globals().data["raw"]["technology"][family[stage_name]["id"]]
                    self.assertEqual((family[stage_name]["count_formula"], None, 30),
                                     (row["unit"]["count_formula"], row["unit"]["count"], row["unit"]["time"]))
        for maximum in (0, 2, 4, False, "3"):
            with self.subTest(maximum=maximum):
                changed = deepcopy(omitted)
                changed["recipe"]["angels-plate-invar"]["maximum_productivity"] = maximum
                result = self.run_data_fixture(changed)
                self.assertFalse(result[0] if isinstance(result, tuple) else result)
                for family in self.facts["families"]:
                    for stage_name in ("early", "continuation"):
                        if stage_name in family:
                            row = self.lua.globals().data["raw"]["technology"][family[stage_name]["id"]]
                            self.assertIsNone(row["unit"]["count"])

    def test_data_preflight_refuses_drift_in_routes_owners_effects_and_identity(self):
        mutations = {
            "route": lambda raw: raw["recipe"]["angels-plate-tin"].__setitem__("maximum_productivity", 2),
            "owner": lambda raw: raw["technology"]["angels-invar-smelting-1"]["prerequisites"].__setitem__(0, "wrong"),
            "effect": lambda raw: raw["technology"]["recipe-prod-research_material_gunmetal-4"]
            ["effects"].__setitem__(0, {"type": "change-recipe-productivity", "recipe": "wrong", "change": .02}),
            "prerequisite": lambda raw: raw["technology"].pop("space-science-pack"),
            "alias": lambda raw: raw["technology"][DIRECT_TIN].__setitem__("hidden", False),
            "tin continuation absent": lambda raw: raw["technology"].pop(NARROW_TIN),
            "tin continuation payment": lambda raw: raw["technology"][NARROW_TIN]["unit"]
            .__setitem__("ingredients", [["automation-science-pack", 1], ["utility-science-pack", 1]]),
        }
        for name, mutate in mutations.items():
            with self.subTest(opponent=name):
                raw = deepcopy(self.raw)
                mutate(raw)
                result = self.run_data_fixture(raw)
                self.assertFalse(result[0] if isinstance(result, tuple) else result)
                actual = self.lua.globals().data["raw"]["technology"]
                for family in self.facts["families"]:
                    for stage_name in ("early", "continuation"):
                        if stage_name not in family:
                            continue
                        stage = family[stage_name]
                        row = actual[stage["id"]]
                        if row is None and name == "tin continuation absent" and stage["id"] == NARROW_TIN:
                            continue
                        self.assertIsNone(row["unit"]["count"])
                        self.assertEqual(stage["count_formula"], row["unit"]["count_formula"])
                        self.assertEqual(30, row["unit"]["time"])

    def run_runtime_protocol(self, opponent=""):
        self.lua.globals().spec = lua_value(self.lua, runtime_spec(self.facts))
        self.lua.globals().active = lua_value(self.lua, self.active)
        self.lua.globals().bill = lua_value(self.lua, CONSUMPTION)
        self.lua.globals().opponent = opponent
        return self.lua.execute(r'''
          local callbacks, markers, saves = {events={}}, {}, 0
          local player = {valid=true,index=1,technologies={},recipes={},research_queue={},
            laboratory_speed_modifier=0, laboratory_productivity_bonus=0}
          local external={"automation-science-pack","logistic-science-pack","space-science-pack",
            "angels-tin-smelting-1","angels-tin-casting-2","angels-gunmetal-smelting-1","angels-invar-smelting-1"}
          for _, name in ipairs(external) do player.technologies[name]={valid=true,name=name,prototype={}} end
          local selected, setting_caps = {}, {}
          for _, family in ipairs(spec) do
            local function technology(name, start, maximum, packs)
              local effects, ingredients = {}, {}
              for index,recipe in ipairs(family.recipes) do
                effects[index]={type="change-recipe-productivity",recipe=recipe,change=.02}
              end
              for index,pack in ipairs(packs) do ingredients[index]={name=pack,amount=1} end
              return {valid=true,name=name,force=player,level=start,researched=false,enabled=true,
                prototype={level=start,max_level=maximum,effects=effects,
                  research_unit_count_formula=start==1 and "200*2^(L-1)" or "1600+200*(L-4)"},
                research_unit_count=start==1 and 200 or 1600,
                research_unit_ingredients=ingredients,research_unit_energy=1800}
            end
            player.technologies[family.early]=technology(family.early,1,3,family.early_packs)
            player.technologies[family.tail]=technology(family.tail,4,4294967295,family.tail_packs)
            setting_caps["ips-max-level-"..family.key]={value=0}
            for _,recipe in ipairs(family.recipes) do player.recipes[recipe]={valid=true,enabled=true,productivity_bonus=0} end
            for level,count in ipairs({200,400,800,1600,1800}) do
              selected[#selected+1]={level=level,count=count,id=level<=3 and family.early or family.tail,family=family}
            end
          end
          local held_id = "recipe-prod-research_material_tin-4"
          player.technologies[held_id]={valid=true,name=held_id,enabled=false,prototype={hidden=true,effects={}}}
          local remaining, durability, items = {}, {}, {}
          for name in pairs(bill) do
            remaining[name], durability[name], items[name] = 0, 0, {science_capacity=100}
          end
          local inventory={
            get_item_count=function(name) return remaining[name] end,
            insert=function(stack)
              remaining[stack.name]=remaining[stack.name]+stack.count
              return stack.count
            end,
          }
          local lab={valid=true,energy=0,prototype={name="lab"},
            get_inventory=function(index) assert(index==1);return inventory end,
            get_stored_durability=function(name) return {durability=durability[name]} end}
          player.get_spawn_position=function() return {0,0} end
          player.add_research=function(value) player.current_research=value;return true end
          local surface={create_entity=function(row) assert(row.name=="lab" and row.force==player);return lab end,
            find_non_colliding_position=function() return {0,0} end}
          local environment={
            script={active_mods=active,on_init=function(callback)callbacks.init=callback end,
              on_load=function(callback)callbacks.load=callback end,on_event=function(event,callback)callbacks.events[event]=callback end},
            defines={events={on_tick=1,on_research_finished=2},inventory={lab_input=1}},
            game={tick=2,speed=1,forces={player=player},surfaces={[1]=surface},
              server_save=function(name) assert(name=="mir5-native-complete");saves=saves+1 end},
            storage={},settings={startup=setting_caps},prototypes={item=items,get_history=function(_,id)
              if opponent=="foreign" and id==spec[1].tail then return {created="other"} end
              return {created="more-infinite-research"}
            end},
            remote={call=function(interface,method,force,id)
              assert(interface=="more-infinite-research.api.v1" and method=="get_research" and force==1)
              local technology=assert(player.technologies[id])
              return {name=id,level=technology.level,max_level=technology.prototype.max_level,
                enabled=technology.enabled,researched=technology.researched}
            end},
            helpers={table_to_json=function(value)
              assert(value.case=="bob-tech-gameplay" and value.witnesses.actual_lab_completions==15)
              markers[#markers+1]=value
              return "{}"
            end},
            log=function(value) assert(value:match("^%[MIR5_NATIVE_FIXTURE%] RESULT ")) end,
          }
          environment._G=environment
          setmetatable(environment,{__index=function(_,key)return _G[key] end})
          local function read_control() assert(loadfile(control_fixture,"t",environment))() end
          read_control()
          local ready, reason = pcall(callbacks.init)
          if not ready then return {phase="init",reason=tostring(reason),saves=saves} end
          local state = environment.storage.mir5_bob_tech_gameplay
          for index,step in ipairs(selected) do
            if opponent=="count" and index==4 then player.technologies[step.id].research_unit_count=1800 end
            local start_ok,start_error=pcall(callbacks.events[1])
            if not start_ok then return {phase="start",reason=tostring(start_error),saves=saves} end
            local value=assert(player.current_research)
            assert(value.name==step.id and value.level==step.level and value.research_unit_count==step.count)
            local packs=step.level<=3 and step.family.early_packs or step.family.tail_packs
            for _,pack in ipairs(packs) do
              remaining[pack]=remaining[pack]-step.count
              assert(remaining[pack]>=0)
            end
            if opponent=="payment" and index==4 then remaining[packs[2]]=remaining[packs[2]]+1 end
            if opponent=="stored" and index==4 then
              remaining[packs[2]],durability[packs[2]]=remaining[packs[2]]-1,100
            end
            local next_quote={400,800,800,1800,2000}
            value.level, value.researched = step.level==3 and 3 or step.level+1, step.level==3
            value.research_unit_count = next_quote[step.level]
            for _,recipe in ipairs(step.family.recipes) do
              player.recipes[recipe].productivity_bonus=player.recipes[recipe].productivity_bonus+.02
            end
            if opponent=="bonus" and index==4 then player.recipes[step.family.recipes[1]].productivity_bonus=.06 end
            player.current_research=nil
            local earns, earn_error=pcall(callbacks.events[2], {research=value,by_script=opponent=="scripted"})
            if not earns then return {phase="finish",reason=tostring(earn_error),saves=saves} end
          end
          local finish_ok,finish_error=pcall(callbacks.events[1])
          if not finish_ok then return {phase="settle",reason=tostring(finish_error),saves=saves} end
          assert(player.laboratory_speed_modifier==0 and environment.game.speed==1)
          for _=1,2 do
            read_control()
            callbacks.load()
            assert(environment.storage.mir5_bob_tech_gameplay==state)
            callbacks.events[1]()
            callbacks.events[1]()
          end
          return {phase=state.phase,markers=markers,saves=saves}
        ''')

    def test_runtime_checks_fifteen_paid_levels_and_two_read_only_reload_observations(self):
        for opponent in ("", "stored"):
            with self.subTest(opponent=opponent):
                result = self.run_runtime_protocol(opponent)
                self.assertEqual("complete", result["phase"], result["reason"])
                self.assertEqual(1, result["saves"])
                self.assertEqual(3, len(result["markers"]))
                for index, stage in enumerate(("initial", "reload", "reload"), start=1):
                    row = result["markers"][index]
                    self.assertEqual(stage, row["stage"])
                    self.assertEqual(stage == "reload", row["witnesses"]["on_load_read_only"])
                    witness = row["witnesses"]
                    self.assertEqual(6, witness["named_technologies"])
                    self.assertEqual(4294967295, witness["native_infinite_maximum"])
                    self.assertEqual(2000, witness["native_next_level_cost"])
                    self.assertEqual(CONSUMPTION, dict(witness["science_consumed"]))
                    for step, count in enumerate((200, 400, 800, 1600, 1800), start=1):
                        paid = witness["completed"][step]
                        self.assertEqual((EARLY_TIN if step <= 3 else NARROW_TIN, step, count),
                                         (paid["id"], paid["level"], paid["count"]))

    def test_runtime_rejects_wrong_creation_payment_price_and_scripted_completion(self):
        for opponent, expected in (
            ("foreign", "owner"),
            ("scripted", "scripted material completion"),
            ("count", "expected native price and level"),
            ("payment", "native lab science payment differs"),
            ("bonus", "native recipe productivity differs"),
        ):
            with self.subTest(opponent=opponent):
                result = self.run_runtime_protocol(opponent)
                self.assertNotEqual("complete", result["phase"])
                self.assertIn(expected, result["reason"])
                self.assertEqual(0, result["saves"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lua-runtime-dir", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.lua_runtime_dir.resolve(strict=True)))
    from lupa.lua52 import LuaRuntime
    result = unittest.TextTestRunner(verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(BobTechGameplayFixtureTests))
    sys.exit(0 if result.wasSuccessful() else 1)
