"""Foreign worker-storage chains through the normal pipeline; host controls only."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

from generator_world import build_generator_world, lua_table, native_chain_rows, plain_lua, read_generator_fixture_inputs
from worker_storage_recovery_fixture import expected_private_worker_row

ROOT = Path(__file__).resolve().parents[1]
SCIENCE_SOURCE_ORACLE, K2SO_MATERIAL_NATIVE = read_generator_fixture_inputs()
EDITIONS = json.loads((ROOT / "targets/editions.json").read_text())["targets"]
TRANSPORT = "more-infinite-research-native-adoptions"
SCIENCE = [["automation-science-pack", 2], ["logistic-science-pack", 3], ["utility-science-pack", 4]]
SCIENCE_GATES = ["automation-science-pack", "logistic-science-pack", "utility-science-pack"]
PUBLISHED_WORKER = json.loads((ROOT / "tests/fixtures/worker-storage-published-473.json").read_text())
F200_SE_SOURCE_DATA_SHA256 = "151772B05E30D288EC3CD85E62A6B7E3313B6C5F9D89A66EAF0FD66D635A1104"
F200_SE_WORKER_SCIENCE = [
    ["automation-science-pack", 1],
    ["logistic-science-pack", 1],
    ["chemical-science-pack", 1],
    ["production-science-pack", 1],
    ["se-rocket-science-pack", 1],
    ["se-material-science-pack-1", 1],
    ["space-science-pack", 1],
]
F200_SE_WORKER_PREREQUISITES = ["worker-robots-storage-3"]


def finite_chain(last=4):
    """Independent synthetic provider, deliberately not named Secretas."""
    return {f"worker-robots-storage-{level}": {
        "type": "technology", "name": f"worker-robots-storage-{level}", "upgrade": True,
        "prerequisites": [f"worker-robots-storage-{level - 1}"],
        "effects": [{"type": "worker-robot-storage", "modifier": 2}],
        "unit": {"count": 1000 * 2 ** (level - 4), "time": 37, "ingredients": deepcopy(SCIENCE)},
        "foreign_field": {"keep": [level, "unnamed-planet-provider"]},
    } for level in range(4, last + 1)}


class WorkerStorageContinuationTests(unittest.TestCase):
    def stage(self, rows=None, target_id="f210", changes=None, extra_mods=None):
        lua = build_generator_world(
            LuaRuntime, source_root=ROOT / "source",
            science_sources=SCIENCE_SOURCE_ORACLE["profiles"],
            material_native=K2SO_MATERIAL_NATIVE,
        )
        lua.globals().selected_target = lua_table(lua, {**EDITIONS[target_id], "id": target_id})
        lua.globals().foreign_rows = lua_table(lua, rows or {})
        lua.globals().selected_changes = lua_table(lua, changes or {})
        lua.globals().extra_mods = lua_table(lua, extra_mods or {})
        lua.execute('''
          local target=require("platform.target")
          for key,value in pairs(selected_target)do target[key]=value end
          mods={base=target.minimum_base}
          if next(foreign_rows) then mods["unnamed-planet-provider"]="1.0.0" end
          for name,version in pairs(extra_mods)do mods[name]=version end
          package.loaded["research.settings"]=nil
          local config=require("research.settings");settings={startup={}}
          for _,spec in ipairs(config.prototypes())do settings.startup[spec.name]={value=spec.default_value}end
          for key,value in pairs(selected_changes)do settings.startup[key].value=value end
          data,helpers,log=full_world(mods,true),nil,function()end
          -- These are existing native predecessors, not emitted MIR rows.
          -- Level3 still names level2, while the historical holder preserves
          -- the observed direct prerequisite set of utility plus level3.
          data.raw.technology["worker-robots-storage-2"]={type="technology",name="worker-robots-storage-2"}
          data.raw.technology["worker-robots-storage-3"]={type="technology",name="worker-robots-storage-3",
            upgrade=true,prerequisites={"worker-robots-storage-2"},
            effects={{type="worker-robot-storage",modifier=1}},
            unit={count=450,time=60,ingredients={{"automation-science-pack",1},{"logistic-science-pack",1},
              {"chemical-science-pack",1},{"utility-science-pack",1}}}}
          for name,row in pairs(foreign_rows)do data.raw.technology[name]=row end
          function data:extend(rows)
            self.writes=self.writes+1;self.emitted=rows
            for _,row in ipairs(rows)do
              self.raw[row.type]=self.raw[row.type] or {}
              assert(self.raw[row.type][row.name]==nil,"duplicate publication")
              self.raw[row.type][row.name]=row
            end
          end
          dofile(player_root.."/data.lua")
          data.writes,data.emitted=0,nil
        ''')
        return lua

    def pipeline(self, lua, creators=None):
        lua.globals().fixture_creators = lua_table(lua, creators or {})
        lua.execute('''
          -- Capture the fixture's independent history before publication.
          input_creators={}
          for name in pairs(data.raw.technology) do
            input_creators[name]=fixture_creators[name]
                or (foreign_rows[name] and "unnamed-planet-provider" or "base")
          end
          dofile(data_final_path)
        ''')

    def f200_se_stage(self, rows=None, changes=None, extra_mods=None):
        mods = {"space-exploration": "0.7.57"}
        mods.update(extra_mods or {})
        return self.stage(rows, "f200", changes, mods)

    def assert_f200_se_worker_contract(self, row):
        self.assertEqual("technology", row["type"])
        self.assertEqual("infinite", row["max_level"])
        self.assertEqual(4, row["level"])
        self.assertEqual("675*1.5^(L-4)", row["unit"]["count_formula"])
        self.assertEqual(60, row["unit"]["time"])
        self.assertEqual(F200_SE_WORKER_SCIENCE, row["unit"]["ingredients"],
                         f"published source data {F200_SE_SOURCE_DATA_SHA256}")
        self.assertEqual(F200_SE_WORKER_PREREQUISITES, row["prerequisites"])
        self.assertEqual([{"type": "worker-robot-storage", "modifier": 1}], row["effects"])
        self.assertNotIn("utility-science-pack", row["prerequisites"])
        self.assertNotIn("utility-science-pack", [name for name, _ in row["unit"]["ingredients"]])

    def runtime(self, lua):
        lua.execute('''
          native_prototypes,native_creators={},{}
          local emitted={}
          for _,row in ipairs(data.emitted or {})do emitted[row.name]=true end
          for name,row in pairs(data.raw.technology)do
            local level=row.level or tonumber(name:match("(%d+)$")) or 1
            local prerequisites={}
            for _,prerequisite in ipairs(row.prerequisites or {})do prerequisites[prerequisite]=true end
            native_prototypes[name]={name=name,level=level,enabled=row.enabled~=false,
              max_level=row.max_level=="infinite" and 4294967295 or row.max_level or level,
              effects=row.effects,prerequisites=prerequisites}
            native_creators[name]=emitted[name] and "more-infinite-research" or assert(input_creators[name],name)
          end
          script={active_mods=mods}
          history_reads={}
          prototypes={recipe={},technology=setmetatable(native_prototypes,{__pairs=function()error("whole technology scan")end}),
            mod_data={["more-infinite-research-native-adoptions"]={
              data=data.raw["mod-data"]["more-infinite-research-native-adoptions"].data}},
            get_history=function(kind,name)
              assert(kind=="technology");history_reads[name]=(history_reads[name]or 0)+1
              return {created=native_creators[name],changed={"science-spread"}}
            end}
          function parse_worker_catalogue()
            for _,id in ipairs({"research.catalogue","runtime.catalogue","runtime.configuration","runtime.lifecycle"})do
              package.loaded[id]=nil
            end
            return require("runtime.catalogue")
          end
          game=setmetatable({}, {__index=function()error("control parse read game")end})
        ''')

    def test_finite_foreign_four_preserved_and_useful_five_emitted(self):
        for target in ("f200", "f210"):
            with self.subTest(target=target):
                inputs = finite_chain()
                lua = self.stage(inputs, target)
                self.pipeline(lua)
                self.assertEqual(1, lua.globals().data.writes)
                self.assertEqual(inputs["worker-robots-storage-4"], plain_lua(
                    lua.globals().data.raw.technology["worker-robots-storage-4"]))
                row = plain_lua(lua.globals().data.raw.technology["worker-robots-storage-5"])
                self.assertEqual("infinite", row["max_level"])
                self.assertEqual(5, row["level"])
                self.assertEqual(["worker-robots-storage-3", "worker-robots-storage-4"] + SCIENCE_GATES,
                    row["prerequisites"])
                self.assertEqual(SCIENCE, row["unit"]["ingredients"])
                self.assertEqual([{"type": "worker-robot-storage", "modifier": 2}], row["effects"])

    def test_configured_science_matches_genuine_473_native_capture(self):
        # This expectation was captured by the real2.1.24 engine loading the
        # unmodified published4.7.21003 ZIP with the checked-in provider.
        # It is independent of the candidate constructor and authored rows.
        lua = self.stage(finite_chain())
        self.pipeline(lua)
        observed = PUBLISHED_WORKER["observation"]["prototype"]
        row = plain_lua(lua.globals().data.raw.technology["worker-robots-storage-5"])
        self.assertEqual([[item["name"], item["amount"]] for item in observed["ingredients"]],
            row["unit"]["ingredients"])
        self.assertEqual(observed["count_formula"], row["unit"]["count_formula"])
        self.assertEqual(observed["research_time"] / 60, row["unit"]["time"])
        self.assertEqual([{"type": effect["type"], "modifier": effect["modifier"]}
            for effect in observed["effects"]], row["effects"])
        published = PUBLISHED_WORKER["published_technology"]
        self.assertEqual(published["prerequisites"], row["prerequisites"])
        self.assertEqual(published["unit"], row["unit"])

    def test_f200_non_k2_space_exploration_constructs_the_captured_worker_contract_for_all_owned_holders(self):
        # The native F394 data capture is independent evidence. Its 2.0.77
        # result had this exact source dump and seven-pack worker contract;
        # old construction instead emitted the Base five-pack vector.
        lua = self.f200_se_stage()
        self.pipeline(lua)
        technologies = lua.globals().data.raw.technology
        for name in (
            "worker-robots-storage-4",
            "mir-worker-storage-preservation-4",
            "mir-worker-storage-default-4",
        ):
            with self.subTest(holder=name):
                self.assert_f200_se_worker_contract(plain_lua(technologies[name]))

    def test_f200_se_historical_holder_preserves_native_direct_prerequisites_without_mutating_the_predecessor(self):
        lua = self.f200_se_stage()
        predecessor = plain_lua(lua.globals().data.raw.technology["worker-robots-storage-2"])
        self.assertEqual({"type": "technology", "name": "worker-robots-storage-2"}, predecessor)
        self.pipeline(lua)
        self.assertEqual(predecessor, plain_lua(lua.globals().data.raw.technology["worker-robots-storage-2"]))
        holder = plain_lua(lua.globals().data.raw.technology["mir-worker-storage-published517-4"])
        self.assertEqual(["utility-science-pack", "worker-robots-storage-3"], holder["prerequisites"])

    def test_f200_se_final_emission_resolves_worker_science_without_loading_the_f210_catalogue(self):
        lua = self.f200_se_stage()
        # The scaffold seeds foreign prototype rows before this boundary.
        # Poison the real MIR final-emission consumer, not that fixture setup.
        lua.execute(r'''
          local full="compatibility.modern_catalogue.space_exploration"
          package.loaded[full]=nil
          package.preload[full]=function()error("F200 worker science loaded the full F210 SE catalogue")end
        ''')
        self.pipeline(lua)
        for name in ("worker-robots-storage-4", "mir-worker-storage-default-4",
                     "mir-worker-storage-preservation-4"):
            self.assert_f200_se_worker_contract(
                plain_lua(lua.globals().data.raw.technology[name])
            )

    def test_f200_non_k2_space_exploration_old_base_selection_fails_the_captured_contract(self):
        # This is the exact pre-repair selector outcome: the shared SE worker
        # override is absent, so normal Base construction inserts utility and
        # omits the three captured SE packs. It must remain a failing mutant.
        lua = self.f200_se_stage()
        lua.execute(r'''
          require("compatibility.modern_catalogue").is_f200_non_k2_space_exploration=function()return false end
          data.raw.technology["worker-robots-storage-2"]={type="technology",name="worker-robots-storage-2"}
        ''')
        self.pipeline(lua)
        row = plain_lua(lua.globals().data.raw.technology["worker-robots-storage-4"])
        self.assertNotEqual(F200_SE_WORKER_SCIENCE, row["unit"]["ingredients"])
        self.assertEqual(
            [["automation-science-pack", 1], ["logistic-science-pack", 1],
             ["chemical-science-pack", 1], ["production-science-pack", 1],
             ["utility-science-pack", 1]],
            row["unit"]["ingredients"],
        )
        self.assertIn("utility-science-pack", row["prerequisites"])

    def test_f200_non_k2_space_exploration_keeps_base_k2_and_external_worker_contracts_distinct(self):
        base = self.stage(target_id="f200")
        self.pipeline(base)
        base_row = plain_lua(base.globals().data.raw.technology["worker-robots-storage-4"])
        self.assertEqual(
            [["automation-science-pack", 1], ["logistic-science-pack", 1],
             ["chemical-science-pack", 1], ["production-science-pack", 1],
             ["utility-science-pack", 1]],
            base_row["unit"]["ingredients"],
        )
        self.assertIn("utility-science-pack", base_row["prerequisites"])

        asset_only = self.f200_se_stage(extra_mods={"Krastorio2Assets": "1.0"})
        self.pipeline(asset_only)
        self.assert_f200_se_worker_contract(
            plain_lua(asset_only.globals().data.raw.technology["worker-robots-storage-4"])
        )

        lua = self.f200_se_stage(extra_mods={"Krastorio2": "1.0", "Krastorio2Assets": "1.0"})
        lua.execute(r'''
          local catalogue=require("compatibility.modern_catalogue")
          local selected
          for _,row in ipairs(catalogue.continuations(mods,nil))do
            if row.id=="worker-robots-storage-4"then selected=row;break end
          end
          assert(selected and selected.science=="science_automation_logistic_chemical_production_utility")
          assert(selected.prerequisites[2]=="utility-science-pack")
        ''')

        provider = finite_chain()
        provider["worker-robots-storage-4"]["max_level"] = "infinite"
        provider["worker-robots-storage-4"]["unit"]["ingredients"] = deepcopy(SCIENCE)
        foreign = self.f200_se_stage(provider)
        self.pipeline(foreign)
        self.assertEqual(
            provider["worker-robots-storage-4"],
            plain_lua(foreign.globals().data.raw.technology["worker-robots-storage-4"]),
        )
        self.assertIsNone(foreign.globals().data.raw.technology["worker-robots-storage-5"])

    def test_f200_non_k2_space_exploration_settings_change_only_the_existing_worker_controls(self):
        disabled = self.f200_se_stage(changes={"mir-enable-worker-robots-storage": False})
        self.pipeline(disabled)
        disabled_row = plain_lua(disabled.globals().data.raw.technology["worker-robots-storage-4"])
        self.assert_f200_se_worker_contract(disabled_row)
        self.assertFalse(disabled_row["enabled"])

        tuned = self.f200_se_stage(changes={
            "mir-cost-base-worker-robots-storage": 900,
            "mir-cost-linear-increment-worker-robots-storage": 0,
            "mir-cost-growth-worker-robots-storage": 2,
            "mir-effect-per-level-worker-robots-storage": 3,
        })
        self.pipeline(tuned)
        tuned_row = plain_lua(tuned.globals().data.raw.technology["worker-robots-storage-4"])
        self.assertEqual(F200_SE_WORKER_SCIENCE, tuned_row["unit"]["ingredients"])
        self.assertEqual(F200_SE_WORKER_PREREQUISITES, tuned_row["prerequisites"])
        self.assertEqual("7200*2^(L-4)", tuned_row["unit"]["count_formula"])
        self.assertEqual([{"type": "worker-robot-storage", "modifier": 3}], tuned_row["effects"])
        # Map-price behavior stays in the independent runtime owner contract;
        # construction must not mark the ordinary SE work as price-exempt.
        self.assertNotIn("ignore_tech_cost_multiplier", tuned_row)

    def test_finite_route_missing_default_input_keeps_only_an_uninvested_holder(self):
        inputs = finite_chain(5)
        lua = self.stage(inputs)
        lua.execute('''
          -- A provider may validly replace worker1..2 with one finite range.
          -- Keep level2 absent without creating a disconnected namespace.
          data.raw.technology["worker-robots-storage-2"]=nil
          data.raw.technology["worker-robots-storage-1"]={type="technology",name="worker-robots-storage-1",
            max_level=2,prerequisites={"automation-science-pack"},effects={{type="worker-robot-storage",modifier=1}},
            unit={count=150,time=60,ingredients={{"automation-science-pack",1}}}}
          data.raw.technology["worker-robots-storage-3"].prerequisites={"worker-robots-storage-1"}
        ''')
        self.pipeline(lua)
        holder = plain_lua(lua.globals().data.raw.technology["mir-worker-storage-preservation-4"])
        wanted = expected_private_worker_row("automation-science-pack")
        wanted["prerequisites"] = []  # This scaffold represents empty Lua arrays as lists.
        self.assertEqual(holder, wanted)
        self.assertEqual(1, lua.globals().data.writes)
        for name, row in inputs.items():
            self.assertEqual(row, plain_lua(lua.globals().data.raw.technology[name]))

    def test_disconnected_worker_namespace_refuses_before_any_mir_publication(self):
        lua = self.stage(finite_chain())
        lua.execute('data.raw.technology["worker-robots-storage-2"]=nil')
        with self.assertRaisesRegex(LuaError, "missing native chain|unconnected occupied identity"):
            self.pipeline(lua)
        self.assertEqual(0, lua.globals().data.writes)

    def test_finite_recovery_keeps_default_contract_with_each_engine_science_item_kind(self):
        # Installed Core2.0.77 item.lua declares these packs as tools;
        # Core2.1.23 declares them as items. The frozen published default,
        # rather than the finite provider's different science/effect, owns
        # the prepared private work contract in both engine families.
        for target in ("f200", "f210"):
            for space_age in (False, True):
                for enabled in (False, True):
                    with self.subTest(target=target, space_age=space_age, enabled=enabled):
                        inputs = finite_chain(7)
                        version = EDITIONS[target]["minimum_base"]
                        lua = self.stage(inputs, target,
                            changes={"mir-enable-worker-robots-storage": enabled},
                            extra_mods={"space-age": version} if space_age else {})
                        if target == "f210":
                            lua.execute('''
                              for name,row in pairs(data.raw.tool)do
                                row.type="item";data.raw.item[name]=row
                              end
                              data.raw.tool=nil
                            ''')
                        self.pipeline(lua)
                        holder = plain_lua(
                            lua.globals().data.raw.technology["mir-worker-storage-preservation-4"])
                        self.assertEqual(expected_private_worker_row(space_age=space_age), holder)
                        self.assertEqual(1, lua.globals().data.writes)
                        for name, original in inputs.items():
                            self.assertEqual(original, plain_lua(
                                lua.globals().data.raw.technology[name]))

    def test_item_science_missing_required_pack_refuses_before_publication(self):
        inputs = finite_chain(7)
        lua = self.stage(inputs)
        lua.execute('''
          for name,row in pairs(data.raw.tool)do
            row.type="item";data.raw.item[name]=row
          end
          data.raw.tool=nil
          data.raw.item["chemical-science-pack"]=nil
        ''')
        # This is a required Base science input for the whole catalogue,
        # so absence must still refuse instead of publishing partial research.
        with self.assertRaisesRegex(LuaError, "invalid or missing research ingredient"):
            self.pipeline(lua)
        self.assertEqual(0, lua.globals().data.writes)
        for name, original in inputs.items():
            self.assertEqual(original, plain_lua(lua.globals().data.raw.technology[name]))

    def test_only_explicit_electromagnetic_addition_and_requested_policy_expand_science(self):
        cases = [({}, {}, False, SCIENCE),
            ({"space-age": "2.1.24"}, {}, False, SCIENCE + [["electromagnetic-science-pack", 1]]),
            ({"space-age": "2.1.24"}, {}, True, SCIENCE + [["electromagnetic-science-pack", 7]]),
            ({}, {"mir-science-pack-ingredient-policy": "official-progression"}, False,
                SCIENCE + [["chemical-science-pack", 1], ["production-science-pack", 1]])]
        for mods, changes, inherited_em, expected in cases:
            with self.subTest(mods=mods, policy=changes, inherited_em=inherited_em):
                inputs = finite_chain()
                if inherited_em:
                    inputs["worker-robots-storage-4"]["unit"]["ingredients"].append(
                        ["electromagnetic-science-pack", 7])
                lua = self.stage(inputs, changes=changes, extra_mods=mods)
                self.pipeline(lua)
                row = lua.globals().data.raw.technology["worker-robots-storage-5"]
                self.assertEqual(expected, plain_lua(row.unit.ingredients))
                expected_gates = SCIENCE_GATES + (["electromagnetic-science-pack"] if mods else [])
                if changes:
                    expected_gates += ["chemical-science-pack", "production-science-pack"]
                self.assertEqual(set(["worker-robots-storage-3", "worker-robots-storage-4"] + expected_gates),
                    set(plain_lua(row.prerequisites)))
                self.assertEqual(inputs["worker-robots-storage-4"], plain_lua(
                    lua.globals().data.raw.technology["worker-robots-storage-4"]))

    def test_inherited_science_gates_follow_final_lab_selection_and_direct_replacement(self):
        lua = self.stage(finite_chain(), extra_mods={"space-age": "2.1.24"})
        lua.execute('''
          local inputs={}
          for _,name in ipairs(data.raw.lab.fixture.inputs)do
            if name~="electromagnetic-science-pack"then inputs[#inputs+1]=name end
          end
          data.raw.lab.fixture.inputs=inputs
        ''')
        self.pipeline(lua)
        row = lua.globals().data.raw.technology["worker-robots-storage-5"]
        self.assertEqual(SCIENCE, plain_lua(row.unit.ingredients))
        self.assertEqual(["worker-robots-storage-3", "worker-robots-storage-4"] + SCIENCE_GATES,
            plain_lua(row.prerequisites))

        lua = self.stage(finite_chain(), changes={"mir-debug-generation-report": True})
        lua.execute('''
          data.raw.recipe["utility-science-pack"]=nil
          data.raw.technology["utility-science-pack"].enabled=false
          data.raw.item["iron-plate"]={type="item",name="iron-plate"}
          data.raw.recipe["fixture-utility-recipe"]={type="recipe",name="fixture-utility-recipe",
            enabled=false,ingredients={{"iron-plate",1}},
            results={{type="item",name="utility-science-pack",amount=1}}}
          data.raw.technology["fixture-utility-owner"]={type="technology",name="fixture-utility-owner",
            research_trigger={type="craft-item",item="iron-plate",count=1},
            effects={{type="unlock-recipe",recipe="fixture-utility-recipe"}}}
          lines={};log=function(line)lines[#lines+1]=line end
        ''')
        self.pipeline(lua)
        row = lua.globals().data.raw.technology["worker-robots-storage-5"]
        self.assertEqual(SCIENCE, plain_lua(row.unit.ingredients))
        self.assertEqual(["worker-robots-storage-3", "worker-robots-storage-4",
            "automation-science-pack", "logistic-science-pack", "fixture-utility-owner"],
            plain_lua(row.prerequisites))
        diagnostic = next(line for line in plain_lua(lua.globals().lines)
            if "worker-robots-storage-5:" in line)
        self.assertIn("fixture-utility-owner", diagnostic)
        self.assertFalse(lua.globals().data.raw.technology["utility-science-pack"].enabled)

    def test_ferrum_final_lab_inputs_precede_default_worker_science_selection(self):
        # The full-Ferrum native counterexample ran MIR final-fixes first.
        # Ferrum's later lab patch could not restore science already reduced
        # out of MIR6. Only the explicit optional edge reverses those two
        # known finalizers; this is not a general mod loader simulation.
        native_science = [[name, 1] for name in (
            "automation-science-pack", "logistic-science-pack", "chemical-science-pack",
            "production-science-pack", "utility-science-pack", "ferrum-robotics-science-pack")]
        expected = native_science + [["electromagnetic-science-pack", 1]]
        for target, ferrum_version in (("f200", "0.0.5"), ("f210", "0.1.5")):
            with self.subTest(target=target):
                inputs = finite_chain(5)
                for level, count in ((4, 675), (5, 1012)):
                    row = inputs[f"worker-robots-storage-{level}"]
                    row["unit"] = {"count": count, "time": 60,
                                   "ingredients": deepcopy(native_science)}
                    row["effects"] = [{"type": "worker-robot-storage", "modifier": 1}]
                lua = self.stage(inputs, target, extra_mods={
                    "space-age": EDITIONS[target]["minimum_base"], "planet-ferrum": ferrum_version})
                lua.execute('''
                  data.raw.item["ferrum-robotics-science-pack"]={type="item",name="ferrum-robotics-science-pack"}
                  function ferrum_final_lab_patch()
                    for _,lab in pairs(data.raw.lab)do
                      for _,input in ipairs(lab.inputs)do
                        if input=="space-science-pack"then
                          lab.inputs[#lab.inputs+1]="ferrum-robotics-science-pack";break
                        end
                      end
                    end
                  end
                ''')
                dependencies = (EDITIONS[target]["optional_dependencies"] if target == "f200"
                    else json.loads((ROOT / "source/info.json").read_text())["dependencies"])
                after_ferrum = "(?) planet-ferrum" in dependencies
                if after_ferrum:
                    lua.execute("ferrum_final_lab_patch()")
                self.pipeline(lua)
                if not after_ferrum:
                    lua.execute("ferrum_final_lab_patch()")
                row = plain_lua(lua.globals().data.raw.technology["worker-robots-storage-6"])
                self.assertEqual(expected, row["unit"]["ingredients"])
                for name, original in inputs.items():
                    self.assertEqual(original, plain_lua(lua.globals().data.raw.technology[name]))

    def test_ranged_finite_tail_continues_after_its_real_last_level(self):
        inputs = finite_chain(5)
        inputs["worker-robots-storage-5"]["max_level"] = 9
        lua = self.stage(inputs, changes={"mir-cost-base-worker-robots-storage": 0,
            "mir-cost-growth-worker-robots-storage": 0, "mir-research-time-worker-robots-storage": 0})
        self.pipeline(lua)
        row = lua.globals().data.raw.technology["worker-robots-storage-10"]
        self.assertIsNone(lua.globals().data.raw.technology["worker-robots-storage-6"])
        self.assertEqual(10, row.level)
        self.assertEqual(["worker-robots-storage-4", "worker-robots-storage-5"] + SCIENCE_GATES,
            plain_lua(row.prerequisites))
        self.assertEqual("2000", row.unit.count_formula)
        self.assertEqual(37, row.unit.time)
        for name, expected in inputs.items():
            self.assertEqual(expected, plain_lua(lua.globals().data.raw.technology[name]))

    def test_large_finite_range_reads_only_connected_prototypes_and_boundary_costs(self):
        inputs = finite_chain()
        stage = inputs["worker-robots-storage-4"]
        stage["max_level"] = 1_000_003
        del stage["unit"]["count"]
        stage["unit"]["count_formula"] = "2*L"
        lua = self.stage(inputs)
        lua.execute('''
          local technologies = data.raw.technology
          local expected = {
            ["worker-robots-storage-3"]=true, ["worker-robots-storage-4"]=true,
            ["worker-robots-storage-1000004"]=true,
          }
          observed, evaluated = {}, {}
          local index = setmetatable({}, {
            __index = function(_, name)
              assert(expected[name], "unexpected technology lookup " .. name)
              observed[name] = true
              return technologies[name]
            end,
            __pairs = function() error("enumerated all technologies") end,
            __newindex = function() error("changed the provider index") end,
          })
          local function evaluate(formula, values)
            assert(formula == "2*L" and values.L == values.l)
            evaluated[#evaluated+1] = values.L
            return 2 * values.L
          end
          local row = {}
          route = require("compatibility.worker_robot_storage").adapt(row, {technology=index},
            function() error("unexpected infinite owner") end, evaluate)
          inheritance = row.inheritance
        ''')
        result = lua.globals()
        self.assertEqual("worker-robots-storage-1000004", result.route.technology)
        self.assertEqual(1, len(result.route.finite))
        self.assertEqual({3, 4, 1_000_004}, {int(name.rsplit("-", 1)[1]) for name in result.observed})
        self.assertCountEqual([1_000_003, 1_000_002], plain_lua(result.evaluated))
        self.assertEqual((2_000_006, 2_000_004), (result.inheritance.last_count, result.inheritance.previous_count))
        self.assertEqual(stage, plain_lua(result.data.raw.technology["worker-robots-storage-4"]))

    def test_foreign_infinite_after_finite_stages_is_retained_without_duplicate_bonus(self):
        inputs = finite_chain(6)
        inputs["worker-robots-storage-6"]["max_level"] = "infinite"
        lua = self.stage(inputs)
        self.pipeline(lua)
        for name, expected in inputs.items():
            self.assertEqual(expected, plain_lua(lua.globals().data.raw.technology[name]))
        self.assertIsNone(lua.globals().data.raw.technology["worker-robots-storage-7"])
        self.assertFalse(any(row["name"].startswith("worker-robots-storage-")
            for row in plain_lua(lua.globals().data.emitted)))

    def test_normal_default_four_and_direct_foreign_infinite_keep_existing_behavior(self):
        lua = self.stage()
        self.pipeline(lua)
        self.assertEqual("infinite", lua.globals().data.raw.technology["worker-robots-storage-4"].max_level)
        self.assertIsNone(lua.globals().data.raw.technology["worker-robots-storage-5"])
        original_owner = plain_lua(lua.globals().data.raw.technology["mir-worker-storage-default-4"])
        inputs = finite_chain()
        inputs["worker-robots-storage-4"]["max_level"] = "infinite"
        inputs["worker-robots-storage-4"]["effects"][0]["modifier"] = 2
        lua = self.stage(inputs)
        self.pipeline(lua)
        self.assertEqual(inputs["worker-robots-storage-4"], plain_lua(
            lua.globals().data.raw.technology["worker-robots-storage-4"]))
        technologies = lua.globals().data.raw.technology
        retained_owner = plain_lua(technologies["mir-worker-storage-default-4"])
        for field in ("level", "max_level", "prerequisites", "unit", "effects"):
            self.assertEqual(original_owner[field], retained_owner[field])
        self.assertTrue(retained_owner["hidden"])
        self.assertFalse(retained_owner["enabled"])
        self.assertFalse(retained_owner["visible_when_disabled"])
        retained_head = plain_lua(technologies["mir-worker-storage-head-4"])
        self.assertEqual([{"type": "worker-robot-storage", "modifier": -2}], retained_head["effects"])
        self.assertTrue(retained_head["hidden"])
        self.assertFalse(retained_head["enabled"])

    def control_world(self, target, start, ranged=False, enabled=True):
        family = "worker-robots-storage"
        changes = {"mir-enable-worker-robots-storage": enabled}
        creators = {}
        if start is None:
            lua = self.stage(target_id=target, changes=changes)
        else:
            _, _, stock = native_chain_rows(family, target)
            stock.update(finite_chain(start))
            if ranged:
                intervals = [(1, 2), (3, 4)] if start == 5 else [(1, start - 1)]
            else:
                intervals = [(level, level) for level in range(1, start)]
            rows, previous = {}, None
            for level, maximum in [*intervals, (start, "infinite")]:
                name = f"{family}-{level}"
                stock[name].update(max_level=maximum, prerequisites=[previous] if previous else [])
                rows[name], previous = stock[name], name
            lua = self.stage(rows, target, changes=changes)
            for name in stock.keys() - rows.keys():
                lua.globals().data.raw.technology[name] = None
            # Model mixed creation custody and a Base-created endpoint which
            # another mod edits to infinite without changing its creator.
            creators.update({f"{family}-{level}": "base" for level, _ in intervals if level < 3})
            if start == 2:
                creators[previous] = "base"
        self.pipeline(lua, creators)
        self.runtime(lua)
        lua.execute('''
          callbacks={}
          script.on_init=function(callback)callbacks.init=callback end
          script.on_load=function(callback)callbacks.load=callback end
          script.on_configuration_changed=function(callback)callbacks.configure=callback end
          script.on_event=function(id,callback)callbacks[id]=callback end
          script.on_nth_tick=function()end
          defines={events={on_tick=1,on_player_joined_game=2}}
          remote={interfaces={},add_interface=function(name,members)remote.interfaces[name]=members end}
          commands={add_command=function()end}
          storage=setmetatable({}, {__newindex=function()error("storage write during control import")end})
          transport=prototypes.mod_data["more-infinite-research-native-adoptions"].data
          route=transport.continuations["worker-robots-storage"]
        ''')
        return lua

    def test_supported_worker_intervals_import_real_control(self):
        spans = ((None, False), (1, False), (2, False), (3, False), (3, True),
                 (4, False), (4, True), (5, False), (5, True))
        for target in ("f200", "f210"):
            for enabled in (True, False):
                for start, ranged in spans:
                    with self.subTest(target=target, enabled=enabled, start=start, ranged=ranged):
                        lua = self.control_world(target, start, ranged, enabled)
                        lua.execute('dofile(player_root.."/control.lua")')
                        lua.execute('''
                          assert(type(callbacks.init)=="function" and type(callbacks.load)=="function"
                            and type(callbacks.configure)=="function" and type(callbacks[2])=="function")
                          assert(type(remote.interfaces["more-infinite-research.api.v1"].get_research)=="function")
                          assert(callbacks[1]==nil and next(storage)==nil)
                        ''')
                        endpoint = f"worker-robots-storage-{start if start is not None else 4}"
                        self.assertEqual(endpoint, lua.globals().route.technology)
                        self.assertEqual(start is None, lua.globals().route.owned)
                        if start is not None:
                            self.assertEqual(start == 5, lua.globals().transport.worker_storage is not None)
                            if start == 4:
                                self.assertIsNone(lua.globals().transport.worker_default_split)
                            catalogue = lua.eval('require("runtime.catalogue")')
                            routes, creators = catalogue.native_continuation_routes()
                            self.assertEqual(endpoint, routes["worker-robots-storage"].technology)
                            self.assertEqual("base" if start == 2 else "unnamed-planet-provider", creators[endpoint])
                            self.assertTrue(catalogue.externally_supplied_continuation(endpoint))
                            self.assertFalse(any(row["family"] == "worker-robots-storage"
                                for row in plain_lua(catalogue.declared())))

    def test_bad_worker_transport_or_live_custody_refuses_real_control(self):
        cases = [
            (4, "route.predecessor=nil", "disconnected continuation"),
            (4, "route.finite[1].max_level=2", "invalid finite interval"),
            (4, "table.remove(route.finite,2)", "invalid finite interval"),
            (4, "route.finite={}", "disconnected continuation"),
            (4, "route.finite[1].max_level=0", "invalid finite interval"),
            (4, "native_prototypes[route.technology].max_level=4", "ownership changed"),
            (4, "native_prototypes[route.technology].prerequisites={}", "predecessor changed"),
            (4, 'native_creators[route.technology]="more-infinite-research"', "ownership changed"),
            (5, "transport.worker_storage=nil; transport.worker_default_split=nil", "generic external"),
        ]
        for target in ("f200", "f210"):
            for start, corruption, reason in cases:
                with self.subTest(target=target, corruption=corruption):
                    lua = self.control_world(target, start)
                    lua.execute(corruption)
                    with self.assertRaisesRegex(LuaError, reason) as raised:
                        lua.execute('dofile(player_root.."/control.lua")')
                    self.assertTrue(lua.eval("next(storage)==nil and next(callbacks)==nil"))
                    if start == 5:
                        self.assertIn("the chain has a finite level 4 and requires its dedicated route",
                                      str(raised.exception))
                        self.assertIn("[MIR-WORKER-ADMISSION technology=worker-robots-storage-5 level=5"
                                      " creator=unnamed-planet-provider]", str(raised.exception))
                        self.assertNotIn("restore the previous mod selection", str(raised.exception))

    def test_malformed_finite_inputs_refuse_before_publication_or_foreign_mutation(self):
        cases = []
        for field, value in (("prerequisites", []), ("effects", []), ("max_level", 3), ("level", 8)):
            rows = finite_chain()
            rows["worker-robots-storage-4"][field] = value
            cases.append(rows)
        for field, value in (("count", 0), ("time", 0), ("ingredients", [["automation-science-pack", 0]])):
            rows = finite_chain()
            rows["worker-robots-storage-4"]["unit"][field] = value
            cases.append(rows)
        rows = finite_chain(5)
        rows["worker-robots-storage-5"]["prerequisites"] = ["worker-robots-storage-3"]
        cases.append(rows)
        rows = finite_chain(5)
        rows["worker-robots-storage-5"]["effects"] = [{"type": "laboratory-speed", "modifier": 2}]
        cases.append(rows)
        for inputs in cases:
            lua = self.stage(inputs)
            with self.assertRaises(LuaError):
                self.pipeline(lua)
            self.assertEqual(0, lua.globals().data.writes)
            for name, expected in inputs.items():
                self.assertEqual(expected, plain_lua(lua.globals().data.raw.technology[name]))

    def test_science_effect_and_cost_settings_inherit_without_aliasing(self):
        inputs = finite_chain(5)
        inputs["worker-robots-storage-5"]["effects"].append({"type": "laboratory-speed", "modifier": .2})
        for enabled in (False, True):
            lua = self.stage(inputs, changes={"mir-enable-worker-robots-storage": enabled,
                "mir-cost-base-worker-robots-storage": 0, "mir-cost-growth-worker-robots-storage": 0,
                "mir-research-time-worker-robots-storage": 0, "mir-effect-per-level-worker-robots-storage": 3})
            self.pipeline(lua)
            row = lua.globals().data.raw.technology["worker-robots-storage-6"]
            # Original4.7.3 descriptor_from_effects rejects mixed units, so
            # the full original vector is preserved even at nondefault3.
            self.assertEqual(2, row.effects[1].modifier)
            self.assertEqual(.2, row.effects[2].modifier)
            self.assertEqual(2, len(row.effects))
            self.assertEqual("4000*2^(L-6)", row.unit.count_formula)
            self.assertEqual(37, row.unit.time)
            self.assertEqual(enabled, row.enabled is not False)
            row.effects[1].modifier = 99
            row.unit.ingredients[1][2] = 99
            for name, expected in inputs.items():
                self.assertEqual(expected, plain_lua(lua.globals().data.raw.technology[name]))

    def test_native_unit_effect_vector_scales_like_published_worker_setting(self):
        inputs = finite_chain()
        inputs["worker-robots-storage-4"]["effects"].append({"type": "character-inventory-slots-bonus", "modifier": 3})
        for value in (1, 3):
            lua = self.stage(inputs, changes={"mir-effect-per-level-worker-robots-storage": value})
            self.pipeline(lua)
            row = lua.globals().data.raw.technology["worker-robots-storage-5"]
            self.assertEqual([{"type": "worker-robot-storage", "modifier": 2 * value},
                {"type": "character-inventory-slots-bonus", "modifier": 3 * value}], plain_lua(row.effects))
            self.assertFalse(lua.globals().data.raw["mod-data"][TRANSPORT].data.worker_storage.legacy_compatible)

    def test_finite_formula_range_uses_engine_evaluator_at_last_two_levels(self):
        inputs = finite_chain()
        row = inputs["worker-robots-storage-4"]
        row["max_level"] = 6
        del row["unit"]["count"]
        row["unit"]["count_formula"] = "1000*2^(L-4)"
        lua = self.stage(inputs, changes={"mir-cost-base-worker-robots-storage": 0,
            "mir-cost-growth-worker-robots-storage": 0})
        # A fixed host substitute for the official engine expression API;
        # this verifies call semantics, not native formula acceptance.
        lua.execute('''
          evaluator_levels={}
          helpers={evaluate_expression=function(expression,variables)
            assert(expression=="1000*2^(L-4)" and variables.l==variables.L)
            evaluator_levels[#evaluator_levels+1]=variables.L
            return 1000*2^(variables.L-4)
          end}
        ''')
        self.pipeline(lua)
        row = lua.globals().data.raw.technology["worker-robots-storage-7"]
        self.assertEqual("8000*2^(L-7)", row.unit.count_formula)
        self.assertEqual([6, 5], plain_lua(lua.globals().evaluator_levels))
        self.assertEqual(inputs["worker-robots-storage-4"], plain_lua(
            lua.globals().data.raw.technology["worker-robots-storage-4"]))

    def test_runtime_identity_caps_partial_work_queue_and_two_reparses_agree(self):
        for target in ("f200", "f210"):
            for foreign_owner in (False, True):
                with self.subTest(target=target, foreign_owner=foreign_owner):
                    inputs = finite_chain(5 if foreign_owner else 4)
                    if foreign_owner:
                        inputs["worker-robots-storage-5"]["max_level"] = "infinite"
                    lua = self.stage(inputs, target)
                    self.pipeline(lua)
                    self.runtime(lua)
                    lua.globals().foreign_owner = foreign_owner
                    lua.execute('''
                      local selected="worker-robots-storage-5"
                      local catalogue=parse_worker_catalogue()
                      local route=catalogue.worker_storage_route()
                      assert(route.technology==selected and route.level==5 and route.owned==not foreign_owner)
                      assert(route.legacy_compatible==not foreign_owner)
                      assert(#route.finite==1 and route.finite[1].name=="worker-robots-storage-4"
                        and route.finite[1].max_level==4 and route.finite[1].provider=="unnamed-planet-provider")
                      assert((route.provider~=nil)==foreign_owner)
                      route.technology="caller-change";route.finite[1].provider="caller-change"
                      assert(catalogue.worker_storage_route().technology==selected
                        and catalogue.worker_storage_route().finite[1].provider=="unnamed-planet-provider")
                      local row
                      for _,entry in ipairs(catalogue.declared())do
                        if entry.family=="worker-robots-storage"then assert(row==nil);row=entry end
                      end
                      assert((row~=nil)==not foreign_owner)
                      if row then assert(row.id==selected and row.progression==5
                        and row.cap_setting=="mir-max-level-worker-robots-storage")end
                      assert(catalogue.externally_supplied_continuation("worker-robots-storage-4")==foreign_owner)
                      assert(history_reads["worker-robots-storage-4"]==1 and history_reads[selected]==1)
                      local finite={name="worker-robots-storage-4",valid=true,level=4,researched=true,
                        enabled=false,visible_when_disabled=false,saved_progress=.11,
                        prototype=native_prototypes["worker-robots-storage-4"]}
                      local infinite={name=selected,valid=true,level=8,researched=false,
                        enabled=true,visible_when_disabled=false,saved_progress=.27,prototype=native_prototypes[selected]}
                      local current={name="foreign-current",valid=true,level=2,enabled=true,saved_progress=0}
                      local world={index=1,valid=true,technologies={[finite.name]=finite,[selected]=infinite,
                        [current.name]=current},research_queue={current,infinite},current_research=current,research_progress=.42}
                      finite.force,infinite.force,current.force=world,world,world
                      game,storage={forces={[1]=world}},{}
                      settings.startup["mir-max-level-worker-robots-storage"].value=6
                      local lifecycle=require("runtime.lifecycle")
                      local limits=lifecycle.cap_limits(world)
                      assert(limits[finite.name]==nil and (limits[selected]~=nil)==not foreign_owner)
                      lifecycle.on_init()
                      assert(infinite.enabled==foreign_owner and infinite.level==8 and infinite.saved_progress==.27)
                      assert(#world.research_queue==(foreign_owner and 2 or 1))
                      assert(world.current_research==current and world.research_progress==.42)
                      for reload=1,2 do
                        catalogue=parse_worker_catalogue()
                        require("runtime.lifecycle").on_load()
                        assert(catalogue.worker_storage_route().technology==selected)
                        assert(infinite.level==8 and infinite.saved_progress==.27)
                        assert(finite.level==4 and finite.researched and not finite.enabled and finite.saved_progress==.11)
                        assert(world.current_research==current and world.research_progress==.42)
                      end
                      settings.startup["mir-max-level-worker-robots-storage"].value=0
                      parse_worker_catalogue();require("runtime.lifecycle").on_configuration_changed({})
                      assert(infinite.enabled and infinite.level==8 and infinite.saved_progress==.27)
                      assert(finite.level==4 and finite.researched and not finite.enabled and finite.saved_progress==.11)
                    ''')

    def test_transport_and_final_creation_custody_reject_malformed_inputs(self):
        for mode in ("wrong-id", "wrong-endpoint", "extra-field", "foreign-created-tail", "mir-created-finite",
                     "missing-tail", "missing-finite", "finite-tail", "unknown-creator"):
            with self.subTest(mode=mode):
                lua = self.stage(finite_chain())
                self.pipeline(lua)
                self.runtime(lua)
                lua.globals().mode = mode
                lua.execute('''
                  local value=prototypes.mod_data["more-infinite-research-native-adoptions"].data.worker_storage
                  if mode=="wrong-id"then value.technology="worker-robots-storage-8"
                  elseif mode=="wrong-endpoint"then value.finite[1].max_level=7
                  elseif mode=="extra-field"then value.finite[1].provider="invented"
                  elseif mode=="foreign-created-tail"then native_creators["worker-robots-storage-5"]="unnamed-planet-provider"
                  elseif mode=="mir-created-finite"then native_creators["worker-robots-storage-4"]="more-infinite-research"
                  elseif mode=="missing-tail"then native_prototypes["worker-robots-storage-5"]=nil
                  elseif mode=="missing-finite"then native_prototypes["worker-robots-storage-4"]=nil
                  elseif mode=="finite-tail"then native_prototypes["worker-robots-storage-5"].max_level=5
                  else prototypes.get_history=function()return {changed={"foreign"}}end end
                  storage=setmetatable({}, {__newindex=function()error("state mutation before admission")end})
                ''')
                with self.assertRaises(LuaError):
                    lua.execute("parse_worker_catalogue()")
                self.assertIs(True, lua.eval("next(storage)==nil"))

    def test_duplicate_diagnostics_distinguish_mir_emission_from_existing_owner(self):
        lua = self.stage()
        lua.execute('''
          local generator=require("research.generator")
          local row={type="technology",name="worker-robots-storage-4"}
          local writes=0
          local stage={raw={technology={}},extend=function()writes=writes+1 end}
          local ok,message=pcall(generator.install,{row,row},stage)
          assert(not ok and message:find("within MIR emission",1,true) and writes==0)
          stage.raw.technology[row.name]={max_level=9}
          ok,message=pcall(generator.install,{row},stage)
          assert(not ok and message:find("already exists in data.raw.technology (max_level=9)",1,true) and writes==0)
        ''')

    def test_shared_reader_collects_once_and_resolves_a_real_range_tail(self):
        lua = LuaRuntime(unpack_returned_tuples=True)
        lua.globals().source_root = (ROOT / "source").as_posix()
        lua.execute('''
          package.path=source_root.."/?.lua;"..source_root.."/?/init.lua"
          local reader=require("compatibility.native_continuation_chain")
          local function tech(name,maximum)return {type="technology",name=name,max_level=maximum}end
          local raw={
            ["weapon-shooting-speed-6"]=tech("weapon-shooting-speed-6",6),
            ["weapon-shooting-speed-7"]=tech("weapon-shooting-speed-7",9), unrelated=tech("unrelated",1),
          }
          local pairs_calls=0
          local rows=setmetatable({}, {__pairs=function()pairs_calls=pairs_calls+1;return next,raw,nil end})
          local index=reader.collect(rows,{"weapon-shooting-speed-"})
          local observed=reader.resolve(index["weapon-shooting-speed-"],"weapon-shooting-speed-",6,7)
          assert(pairs_calls==1)
          assert(observed.root.name=="weapon-shooting-speed-6" and observed.root.max==6)
          assert(observed.terminal.name=="weapon-shooting-speed-7" and observed.terminal.max==9)
          assert(observed.penultimate.name=="weapon-shooting-speed-6")
          assert(observed.next.id=="weapon-shooting-speed-10" and observed.next.level==10)
        ''')

    def test_shared_reader_refuses_unsafe_occupancy_and_checks_root_economics(self):
        lua = LuaRuntime(unpack_returned_tuples=True)
        lua.globals().source_root = (ROOT / "source").as_posix()
        lua.execute('''
          package.path=source_root.."/?.lua;"..source_root.."/?/init.lua"
          local reader=require("compatibility.native_continuation_chain")
          local function tech(name,maximum)return {type="technology",name=name,max_level=maximum}end
          local function selected(rows)
            local index=reader.collect(rows,{["weapon-shooting-speed-"]=true})
            return reader.resolve(index["weapon-shooting-speed-"],"weapon-shooting-speed-",6,7)
          end
          local function refused(rows,fragment)
            local ok,message=pcall(selected,rows)
            assert(not ok and tostring(message):find(fragment,1,true),tostring(message))
          end
          refused({["weapon-shooting-speed-5"]=tech("weapon-shooting-speed-5",8)},"missing expected root")
          refused({["weapon-shooting-speed-6"]=tech("weapon-shooting-speed-6",9),
            ["weapon-shooting-speed-8"]=tech("weapon-shooting-speed-8",8)},"unconnected occupied identity")
          refused({["weapon-shooting-speed-6"]=tech("weapon-shooting-speed-6",6),
            ["weapon-shooting-speed-7"]=tech("weapon-shooting-speed-7","infinite"),
            ["weapon-shooting-speed-8"]=tech("weapon-shooting-speed-8",8)},"occupied identity after existing infinite stage")
          local root={type="technology",name="weapon-shooting-speed-6",max_level=8,
            prerequisites={"military-science-pack"},effects={},
            unit={count_formula="2*L",time=30,ingredients={{"automation-science-pack",1}}}}
          assert(reader.validate_finite_stage(root,root.name,6,nil,function(name,reason)error(name..":"..reason)end)==8)
          assert(reader.count_at(root,8,function(formula,values)
            assert(formula=="2*L" and values.L==values.l);return 2*values.L
          end,function(name,reason)error(name..":"..reason)end)==16)
        ''')

    def test_prior_boundary_route_is_explicit_nonlegacy_and_builds_from_observed_facts(self):
        lua = LuaRuntime(unpack_returned_tuples=True)
        lua.globals().source_root = (ROOT / "source").as_posix()
        lua.execute('''
          package.path=source_root.."/?.lua;"..source_root.."/?/init.lua"
          local worker=require("compatibility.worker_robot_storage")
          local function finite(name,maximum,prerequisites,count,effects)
            return {type="technology",name=name,max_level=maximum,prerequisites=prerequisites,
              effects=effects or {{type="worker-robot-storage",modifier=2}},
              unit={count=count,time=30,ingredients={{"automation-science-pack",1}}}}
          end
          local first=finite("worker-robots-storage-1",2,{"automation-science-pack"},100)
          local range=finite("worker-robots-storage-3",6,{"worker-robots-storage-1"},200)
          local first_stage={name=first.name,start=1,max=2,technology=first}
          local range_stage={name=range.name,start=3,max=6,technology=range}
          local observed={stages={first_stage,range_stage},terminal=range_stage,penultimate=first_stage,
            next={id="worker-robots-storage-7",level=7,predecessor=range.name}}
          local route,facts=worker.route_from_observation(observed,{technology={[first.name]=first,[range.name]=range}},function()error("unexpected formula")end)
          assert(route.prior_boundary==3 and route.owned and not route.legacy_compatible
            and #route.finite==1 and route.finite[1].name==range.name and route.finite[1].max_level==6)
          assert(facts.technology==route.technology and facts.predecessor==route.predecessor
            and facts.last_count==200 and facts.previous_count==200)
          local row={};worker.apply_facts(row,facts)
          assert(row.id=="worker-robots-storage-7" and row.level==7 and row.predecessor==range.name
            and row.effects[1].scale==2)
          assert(worker.copy_route(route).prior_boundary==3)
          route.legacy_compatible=true
          assert(not pcall(worker.copy_route,route))
          local ordinary=finite("worker-robots-storage-4",4,{"worker-robots-storage-3"},300)
          local three=finite("worker-robots-storage-3",3,{"automation-science-pack"},200)
          local three_stage={name=three.name,start=3,max=3,technology=three}
          local ordinary_stage={name=ordinary.name,start=4,max=4,technology=ordinary}
          local ordinary_route=worker.route_from_observation({stages={three_stage,ordinary_stage},terminal=ordinary_stage,
              penultimate=three_stage,
            next={id="worker-robots-storage-5",level=5,predecessor=ordinary.name}},{technology={[three.name]=three,[ordinary.name]=ordinary}},function()error("unexpected formula")end)
          assert(ordinary_route.prior_boundary==nil and ordinary_route.legacy_compatible)
        ''')


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lua-runtime-dir", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.lua_runtime_dir.resolve(strict=True)))
    from lupa.lua52 import LuaRuntime, LuaError
    result = unittest.TextTestRunner(verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(WorkerStorageContinuationTests))
    sys.exit(0 if result.wasSuccessful() else 1)
