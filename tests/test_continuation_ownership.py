"""Finite native-continuation ownership controls; not native qualification."""
import argparse
import json
from pathlib import Path
import sys
import unittest

from lifecycle_world import build_lifecycle_world
from generator_world import install_native_chain_world

ROOT = Path(__file__).resolve().parents[1]

# Independent names of the six optional extensions of shared Base research.
# Productivity research and private paid-state holders are outside this policy.
NATIVE_TAILS = (
    "braking-force-8", "inserter-capacity-bonus-8", "laser-shooting-speed-8",
    "research-speed-7", "weapon-shooting-speed-7", "worker-robots-storage-4",
)

# Native Base2.1.23 technology.lua3694-3720 (file0FE834C5) and the exact
# old8643 finite-base-extension-level producer9888359a, independently reviewed
# in historical intent. Icons are a host presentation stand-in. No candidate
# constructor or catalogue supplies these input costs/effects or the8 oracle.
FINITE_SPEED_INPUT = r'''
  function clone_speed(value)
    if type(value)~="table" then return value end
    local out={};for key,item in pairs(value)do out[key]=clone_speed(item)end;return out
  end
  function finite_speed_raw()
    local six={type="technology",name="research-speed-6",upgrade=true,
      icons={{icon="__base__/graphics/technology/research-speed.png",icon_size=256}},
      effects={{type="laboratory-speed",modifier=.6}},
      prerequisites={"research-speed-5","utility-science-pack"},
      unit={count=500,time=30,ingredients={{"automation-science-pack",1},{"logistic-science-pack",1},
        {"chemical-science-pack",1},{"production-science-pack",1},{"utility-science-pack",1}}}}
    local raw={technology=native_technology_world({[six.name]=six}),tool={},item={},recipe={},lab={}}
    local seven=clone_speed(six)
    seven.name="research-speed-7";seven.level=7;seven.max_level=nil
    seven.prerequisites={"research-speed-6"}
    seven.unit={count=777,ingredients={{"automation-science-pack",1}},time=77}
    raw.technology[seven.name]=seven
    for _,id in ipairs({"research-speed-5","automation-science-pack","logistic-science-pack",
        "chemical-science-pack","production-science-pack","military-science-pack","utility-science-pack"})do
      raw.technology[id]=raw.technology[id] or {type="technology",name=id}
      if id~="research-speed-5" then raw.tool[id]={type="tool",name=id} end
    end
    return raw
  end
  function speed_definition(raw)
    for _,row in ipairs(require("compatibility.modern_catalogue").continuations({},raw)) do
      if row.family=="research-speed" then return row end
    end
  end
  function speed_settings(overrides)
    local config=require("research.settings");local startup={}
    for _,spec in ipairs(config.prototypes())do startup[spec.name]={value=spec.default_value}end
    for key,value in pairs(overrides or {})do startup[key]={value=value}end
    return config.resolve(startup)
  end
'''


class ContinuationOwnershipTests(unittest.TestCase):
    def test_settings_enumeration_does_not_load_the_native_chain_resolution_policy(self):
        for provider in (False, True):
            with self.subTest(factorio_plus=provider):
                lua = LuaRuntime(unpack_returned_tuples=True)
                lua.globals().player_root = (ROOT / "source").as_posix()
                lua.globals().provider = provider
                lua.execute(r'''
                  package.path=player_root.."/?.lua;"..player_root.."/?/init.lua";package.cpath=""
                  mods=provider and {factorioplus="2.12.6"} or {}
                  for _,name in ipairs{"compatibility.native_continuations", "compatibility.native_continuation_chain",
                      "compatibility.native_continuation_effects"} do
                    package.preload[name]=function() error("settings imported native data-stage policy: "..name) end
                  end
                  local seen={}
                  for _,row in ipairs(require("research.settings").prototypes()) do seen[row.name]=true end
                  assert(seen["mir-cost-base-weapon-shooting-speed"] and seen["ips-cost-base-research_character_mining_speed"])
                ''')

    def test_complete_native_interval_admission_on_four_engine_targets(self):
        from generator_world import FAMILIES, read_generator_fixture_inputs
        from probe_native_continuation_boundaries import SCENARIOS, probe

        science, material = read_generator_fixture_inputs()
        targets = json.loads((ROOT / "targets/editions.json").read_text())["targets"]
        for target in ("f100", "f110", "f200", "f210"):
            for family, facts in FAMILIES.items():
                start = facts[0]
                expected = (str(start), str(start + 1), str(start + 3), "omit",
                            "omit", str(start + 3), "refuse", "refuse", str(start + 2),
                            "refuse", "refuse", "refuse", "refuse", "refuse", "refuse", "refuse")
                self.assertEqual(len(SCENARIOS), len(expected))
                for scenario, wanted in zip(SCENARIOS, expected):
                    with self.subTest(target=target, family=family, scenario=scenario):
                        if scenario == "numeric-alias" and family == "braking-force" and target in ("f200", "f210"):
                            wanted = "9"
                        actual, diagnostic = probe(LuaRuntime, target, targets[target], family,
                                                   scenario, science, material)
                        self.assertEqual(wanted, actual, diagnostic)

    def test_factorio_plus_source_terms_continue_across_three_settings_arms(self):
        from probe_factorioplus_continuation import probe
        probe(LuaRuntime, ROOT / "source", "continued")

    def test_ordinary_finite_braking_alias_preserves_source_through_real_control(self):
        from generator_world import build_generator_world, read_generator_fixture_inputs

        science, material = read_generator_fixture_inputs()
        targets = json.loads((ROOT / "targets/editions.json").read_text())["targets"]
        for target_id in ("f200", "f210"):
            with self.subTest(target=target_id):
                target = dict(targets[target_id], id=target_id)
                lua = build_generator_world(LuaRuntime, source_root=ROOT / "source", target=target,
                                            science_sources=science["profiles"], material_native=material)
                lua.execute(r'''
                  local alias, canonical, endpoint = "braking-force-08", "braking-force-8", "braking-force-9"
                  local target=require("platform.target")
                  mods={base=target.minimum_base,["braking-alias-fixture"]="0.1.0"}
                  data=full_world(mods)
                  settings,log={startup=defaults()},function()end
                  local raw=data.raw.technology
                  -- Terms from the native 2.1.23 provider-only observation.
                  local source={type="technology",name=alias,upgrade=true,prerequisites={"braking-force-7"},
                    icons={{icon="__base__/graphics/technology/braking-force.png",icon_size=256}},
                    effects={{type="train-braking-force-bonus",modifier=.15}},
                    unit={count=650,time=60,ingredients={{"automation-science-pack",1},{"logistic-science-pack",1},
                      {"chemical-science-pack",1},{"production-science-pack",1},{"utility-science-pack",1}}}}
                  raw[alias]=source
                  dofile(data_final_path)
                  assert(data.writes==1 and raw[alias]==source and raw[canonical]==nil)
                  assert(source.name==alias and source.max_level==nil and source.prerequisites[1]=="braking-force-7")
                  assert(source.unit.count==650 and source.effects[1].modifier==.15)
                  local adopted=data.raw["mod-data"]["more-infinite-research-native-adoptions"].data
                  local route=assert(adopted.continuations["braking-force"])
                  assert(route.owned and route.technology==endpoint and route.level==9 and route.predecessor==alias)
                  assert(#route.finite==8 and route.finite[8].name==alias and route.finite[8].max_level==8)
                  local live, creators = {}, {}
                  local function project(row, creator)
                    local level=row.level or tonumber(row.name:match("%-(%d+)$")) or 1
                    local gates, science={},{}
                    for _,name in ipairs(row.prerequisites or {})do gates[name]={name=name} end
                    for index,input in ipairs(row.unit and row.unit.ingredients or {})do
                      science[index]={name=input[1],amount=input[2]}
                    end
                    live[row.name]={name=row.name,level=level,enabled=row.enabled~=false,
                      max_level=row.max_level=="infinite" and 4294967295 or row.max_level or level,
                      prerequisites=gates,effects=row.effects,
                      research_unit_count=row.unit and row.unit.count,
                      research_unit_count_formula=row.unit and row.unit.count_formula,
                      research_unit_energy=row.unit and row.unit.time*60,research_unit_ingredients=science}
                    creators[row.name]=creator
                  end
                  for _,row in pairs(raw)do
                    if row.name then project(row,row==source and "braking-alias-fixture" or "base") end
                  end
                  for _,row in ipairs(data.emitted)do
                    if row.type=="technology" then project(row,"more-infinite-research") end
                  end
                  assert(live[canonical]==nil and live[endpoint].prerequisites[alias])
                  assert(live[endpoint].effects[1].type=="train-braking-force-bonus")
                  assert(live[endpoint].effects[1].modifier==.15)
                  local callbacks={}
                  script={active_mods=mods,on_init=function(fn)callbacks.init=fn end,
                    on_load=function(fn)callbacks.load=fn end,
                    on_configuration_changed=function(fn)callbacks.configure=fn end,
                    on_event=function()end,on_nth_tick=function()end}
                  defines={events={on_tick=1,on_player_joined_game=2}}
                  remote={interfaces={},add_interface=function(name,members)remote.interfaces[name]=members end}
                  commands={add_command=function()end}
                  prototypes={technology=live,recipe={},mod_data={["more-infinite-research-native-adoptions"]={data=adopted}},
                    get_history=function(_,name)return {created=creators[name]} end}
                  storage=setmetatable({}, {__newindex=function()error("control import is read-only")end})
                  game=nil
                  dofile(player_root.."/control.lua")
                  assert(callbacks.init and callbacks.load and callbacks.configure and next(storage)==nil)
                  local catalogue=require("runtime.catalogue")
                  local current,custody=catalogue.native_continuation_routes()
                  assert(custody[alias]=="braking-alias-fixture" and custody[endpoint]=="more-infinite-research")
                  assert(custody[canonical]==nil)
                  local declared={}
                  for _,row in ipairs(catalogue.declared())do declared[row.id]=row end
                  assert(declared[endpoint] and declared[alias]==nil and declared[canonical]==nil)
                  storage={}
                  local history=require("runtime.native_continuation_history")
                  history.on_init(current,custody)
                  local saved=storage[history.key].snapshot
                  assert(saved.routes["braking-force"].predecessor==alias)
                  assert(saved.terms[alias].creator=="braking-alias-fixture" and saved.terms[alias].count==650)
                  assert(saved.terms[canonical]==nil and saved.terms[endpoint].prerequisites[alias])

                  -- Transport must preserve the exact paid identity and require live custody.
                  local function parse()
                    package.loaded["runtime.catalogue"]=nil
                    return require("runtime.catalogue")
                  end
                  live[endpoint].prerequisites[alias]=nil
                  live[endpoint].prerequisites[canonical]={name=canonical}
                  local ok,reason=pcall(parse)
                  assert(not ok and tostring(reason):find("predecessor changed",1,true),tostring(reason))
                  live[endpoint].prerequisites[alias]={name=alias}
                  creators[alias]="more-infinite-research"
                  ok,reason=pcall(parse)
                  assert(not ok and tostring(reason):find("finite custody changed",1,true),tostring(reason))
                  creators[alias]="braking-alias-fixture"
                  route.predecessor="braking-force-0x8"
                  route.finite[8].name=route.predecessor
                  ok,reason=pcall(parse)
                  assert(not ok and tostring(reason):find("invalid finite interval",1,true),tostring(reason))
                  route.predecessor=alias
                  route.finite[8].name=alias
                  route.finite[8].max_level=9
                  ok,reason=pcall(parse)
                  assert(not ok and tostring(reason):find("invalid finite interval",1,true),tostring(reason))
                  route.finite[8].max_level=8
                  route.technology="braking-force-09"
                  ok,reason=pcall(parse)
                  assert(not ok and tostring(reason):find("invalid continuation identity",1,true),tostring(reason))
                ''')

    def test_braking_alias_does_not_relax_bounds_named_routes_or_overlap(self):
        self.lua.execute(r'''
          local function rows(maximum, alias)
            alias=alias or "braking-force-08"
            return native_technology_world({[alias]={type="technology",name=alias,max_level=maximum,
              effects={{type="train-braking-force-bonus",modifier=.15}},prerequisites={"braking-force-7"},
              unit={count=650,time=60,ingredients={{"automation-science-pack",1}}}}})
          end
          local function refuses(raw, diagnostic, mods)
            local ok,reason=pcall(modern.continuations,mods or {},{technology=raw})
            assert(not ok and tostring(reason):find(diagnostic,1,true),tostring(reason))
          end
          local overlap=rows()
          overlap["braking-force-8"]={type="technology",name="braking-force-8"}
          refuses(overlap,"duplicate numbered identity")
          local covered=rows()
          covered["braking-force-7"].max_level=8
          refuses(covered,"unconnected occupied identity")
          local disconnected=rows()
          disconnected["braking-force-7"]=nil
          refuses(disconnected,"unconnected occupied identity")
          refuses(rows("infinite"),"invalid numbered identity")
          refuses(rows(9),"invalid numbered identity")
          refuses(rows(9,"braking-force-09"),"invalid numbered identity")
          local wrong_predecessor=rows()
          wrong_predecessor["braking-force-08"].prerequisites={"braking-force-6"}
          refuses(wrong_predecessor,"missing predecessor braking-force-7")
          refuses(rows(8,"braking-force-00"),"invalid numbered identity")
          refuses(rows(8,"braking-force-4294967295"),"invalid numbered identity")
          refuses(rows(),"invalid numbered identity",{Electronic_Locomotives="1.0.0"})
        ''')

    def test_current_route_transport_selects_shifted_owned_and_earlier_external_identity(self):
        self.lua.execute(FINITE_SPEED_INPUT)
        self.lua.execute('''
          local raw={technology=native_technology_world()}
          local seven=clone_speed(raw.technology["weapon-shooting-speed-6"])
          seven.name="weapon-shooting-speed-7"
          seven.prerequisites={"weapon-shooting-speed-6"}
          seven.unit.count=800
          raw.technology[seven.name]=seven
          raw.technology["laser-shooting-speed-7"].max_level="infinite"
          local external,routes,worker={},{},{}
          local rows=modern.continuations({},raw,external,worker,routes)
          assert(routes["weapon-shooting-speed"].owned and routes["weapon-shooting-speed"].technology=="weapon-shooting-speed-8")
          assert(not routes["laser-shooting-speed"].owned and external["laser-shooting-speed-7"]~=nil)
          local adoption=require("research.native_adoption")
          local marker=adoption.prototype()
          raw["mod-data"]={[marker.name]=marker}
          adoption.apply(adoption.plan(raw,{},{},{},{},nil,nil,nil,routes))
          assert(marker.data.schema==2)
          local values=speed_settings()
          local generated={}
          for _,row in ipairs(rows)do
            local output=require("research.modern").continuation(row,values)
            generated[output.name]=output
          end
          local live,creator={},{}
          local function project(name,owned)
            local native=clone_speed(generated[name] or raw.technology[name])
            native.level=tonumber(name:match("%-(%d+)$"))
            native.max_level=native.max_level=="infinite" and 4294967295 or native.max_level or native.level
            local prerequisites={}
            for _,prerequisite in ipairs(native.prerequisites or {})do prerequisites[prerequisite]={name=prerequisite} end
            native.prerequisites=prerequisites
            live[name],creator[name]=native,owned and "more-infinite-research" or "independent-provider"
          end
          for _,route in pairs(routes)do
            for _,stage in ipairs(route.finite)do project(stage.name,false) end
            project(route.technology,route.owned)
          end
          script={active_mods={base="2.1.23",["independent-provider"]="1.0.0"}}
          prototypes={technology=live,mod_data={[marker.name]=marker},get_history=function(_,name)
            return {created=creator[name]}
          end}
          local function parse()
            package.loaded["research.catalogue"],package.loaded["runtime.catalogue"]=nil,nil
            return require("runtime.catalogue")
          end
          local catalogue=parse()
          local declared=ids(catalogue.declared())
          assert(declared["weapon-shooting-speed-8"] and not declared["weapon-shooting-speed-7"])
          assert(not declared["laser-shooting-speed-8"] and catalogue.externally_supplied_continuation("laser-shooting-speed-8"))
          assert(not catalogue.externally_supplied_continuation("weapon-shooting-speed-7"))
          for _,row in ipairs(catalogue.declared())do
            if row.id=="weapon-shooting-speed-8" then assert(row.legacy_history_excluded==true) end
          end
          creator["weapon-shooting-speed-8"]="independent-provider"
          local ok,message=pcall(parse)
          assert(not ok and tostring(message):find("ownership changed",1,true))
          creator["weapon-shooting-speed-8"]="more-infinite-research"
          live["weapon-shooting-speed-8"].prerequisites={}
          ok,message=pcall(parse)
          assert(not ok and tostring(message):find("predecessor changed",1,true))
          live["weapon-shooting-speed-8"].prerequisites[seven.name] = {name=seven.name}

          -- An explicitly omitted family has neither runtime ownership nor
          -- migration authority. Its explanation crosses the same transport.
          local reason = "research-speed-6: no lab accepts this science vector"
          marker.data.continuations["research-speed"] = reason
          live["research-speed-7"],creator["research-speed-7"]=nil,nil
          local with_omission = parse()
          local after = ids(with_omission.declared())
          assert(after["weapon-shooting-speed-8"] and not after["research-speed-7"])
          assert(with_omission.native_continuation_routes()["research-speed"] == nil)
          assert(with_omission.native_continuation_withheld()["research-speed"] == reason)
          marker.data.continuations["research-speed"] = ""
          ok,message=pcall(parse)
          assert(not ok and tostring(message):find("invalid omission reason",1,true))
        ''')

    def callback_world(self, target_id="f210"):
        """Parse real modules first; callers explicitly close the import window."""
        lua = LuaRuntime(unpack_returned_tuples=True)
        lua.globals().player_root = (ROOT / "source").as_posix()
        target = json.loads((ROOT / "targets/editions.json").read_text(encoding="utf-8"))["targets"][target_id]
        lua.globals().selected_target = lua.table_from(dict(target, id=target_id))
        lua.execute('''
          package.path = player_root .. "/?.lua;" .. player_root .. "/?/init.lua"
          package.cpath = ""
          package.loaded["platform.target"] = selected_target
          script = {active_mods={base=selected_target.minimum_base}}
          game = nil -- Factorio has no live game while control is parsed.
          storage = setmetatable({}, {__newindex=function() error("unexpected storage write") end})
          function close_imports()
            require = function(name) error("callback attempted require: " .. name, 2) end
            game = setmetatable({}, {__index=function() error("unexpected live game read") end})
          end
        ''')
        return lua

    def test_catalogue_exports_after_parsing_without_native_transport(self):
        # Includes the native failure's no-mod-data path and reduced editions.
        # Even a cached require is forbidden by the runtime contract here.
        targets = json.loads((ROOT / "targets/editions.json").read_text(encoding="utf-8"))["targets"]
        for target_id in targets:
            for shape in ("absent", "empty"):
                with self.subTest(target=target_id, transport=shape):
                    lua = self.callback_world(target_id)
                    lua.globals().transport_shape = shape
                    lua.execute('''
                      prototypes = transport_shape == "empty" and {mod_data={}} or nil
                      local catalogue = require("runtime.catalogue")
                      close_imports()
                      assert(next(catalogue.native_credit_scalars()) == nil)
                      assert(next(catalogue.native_credit_groups()) == nil)
                      local ids = catalogue.internal_credit_ids()
                      assert(ids["mir-worker-storage-preservation-4"] == true)
                      ids["mir-worker-storage-preservation-4"] = nil
                      assert(catalogue.internal_credit_ids()["mir-worker-storage-preservation-4"])
                      local rows = catalogue.declared()
                      assert(#rows > 0)
                      rows[1].id = "caller mutation"
                      assert(catalogue.declared()[1].id ~= "caller mutation")
                      assert(#catalogue.restoration_only() == 0)
                      assert(catalogue.worker_storage_route() == nil)
                      assert(catalogue.finite_research_speed_provider() == nil)
                      assert(not catalogue.worker_default_split() and not catalogue.galore_sulfur_retired())
                      assert(not catalogue.externally_supplied_continuation("worker-robots-storage-4"))
                    ''')

    def test_catalogue_credit_exports_after_parsing_with_native_transport(self):
        for target_id in ("f200", "f210"):
            for populated in (False, True):
                with self.subTest(target=target_id, populated=populated):
                    lua = self.callback_world(target_id)
                    lua.globals().populated = populated
                    lua.execute('''
                      local data = {schema=1, owners={}, credits={}, fixed_credits={}}
                      script.active_mods["space-age"] = selected_target.minimum_base
                      if populated then
                        data.credits.research_processing_unit = {{recipe="processing-unit", change=.1}}
                        data.fixed_credits["copper-plate"] = .1
                        data.withheld = {["steel-plate-productivity"]={family="research_steel", generated=false}}
                      end
                      prototypes = {mod_data={["more-infinite-research-native-adoptions"]={data=data}}}
                      local catalogue = require("runtime.catalogue")
                      close_imports()
                      local scalars, groups = catalogue.native_credit_scalars(), catalogue.native_credit_groups()
                      if populated then
                        assert(scalars["copper-plate"] == .1)
                        assert(groups.research_processing_unit[1].recipe == "processing-unit")
                        assert(groups.research_processing_unit[1].change == .1)
                        local ids = catalogue.internal_credit_ids()
                        assert(ids["mir-native-credit-research_processing_unit-processing-unit-positive"])
                        assert(ids["mir-native-credit-research_processing_unit-processing-unit-negative"])
                        scalars["copper-plate"], groups.research_processing_unit[1].change = 99, 99
                        assert(catalogue.native_credit_scalars()["copper-plate"] == .1)
                        assert(catalogue.native_credit_groups().research_processing_unit[1].change == .1)
                        local withheld = catalogue.restoration_only()
                        assert(#withheld == 1 and withheld[1].id == "steel-plate-productivity")
                        assert(withheld[1].native_admission.effect_type == "change-recipe-productivity")
                        assert(withheld[1].native_admission.recipes[1] == "steel-plate")
                        withheld[1].id = "caller mutation"
                        withheld[1].native_admission.effect_type = "caller mutation"
                        withheld[1].native_admission.recipes[1] = "caller mutation"
                        assert(catalogue.restoration_only()[1].id == "steel-plate-productivity")
                        assert(catalogue.restoration_only()[1].native_admission.effect_type == "change-recipe-productivity")
                        assert(catalogue.restoration_only()[1].native_admission.recipes[1] == "steel-plate")
                      else
                        assert(next(scalars) == nil and next(groups) == nil)
                        assert(#catalogue.restoration_only() == 0)
                      end
                      assert(#catalogue.declared() > 0)
                      catalogue.internal_credit_ids()
                    ''')

    def test_native_transport_helpers_keep_imports_out_of_callable_operations(self):
        lua = self.callback_world()
        lua.execute('''
          local adoption = require("research.native_adoption")
          close_imports()
          local prototype = adoption.prototype()
          local groups = {research_processing_unit={{recipe="processing-unit", change=.1}}}
          local scalars = {["copper-plate"]=.1}
          local route = {technology="worker-robots-storage-5", level=5, predecessor="worker-robots-storage-4",
            owned=true, legacy_compatible=true, finite={{name="worker-robots-storage-4", max_level=4}}}
          local plan = adoption.plan({["mod-data"]={[prototype.name]=prototype}}, {}, {}, groups, scalars, route, false)
          adoption.apply(plan)
          local facts = {}
          local owners, withheld, decoded_groups, decoded_scalars = adoption.read(prototype.data, {}, facts)
          assert(next(owners) == nil and next(withheld) == nil)
          assert(decoded_groups.research_processing_unit[1].change == .1)
          assert(decoded_scalars["copper-plate"] == .1)
          assert(facts.worker_storage.technology == "worker-robots-storage-5")
          assert(facts.worker_storage.finite[1].max_level == 4 and not facts.worker_default_split)
          groups.research_processing_unit[1].change, scalars["copper-plate"], route.finite[1].max_level = 99, 99, 99
          assert(decoded_groups.research_processing_unit[1].change == .1 and decoded_scalars["copper-plate"] == .1)
          assert(facts.worker_storage.finite[1].max_level == 4)
          decoded_groups.research_processing_unit[1].change, decoded_scalars["copper-plate"] = 88, 88
          facts.worker_storage.finite[1].max_level = 88
          assert(prototype.data.credits.research_processing_unit[1].change == .1)
          assert(prototype.data.fixed_credits["copper-plate"] == .1)
          assert(prototype.data.worker_storage.finite[1].max_level == 4)
          for _, invalid in ipairs({{["copper-plate"]=0}, {["copper-plate"]=math.huge}, {["unknown-recipe"]=.1}}) do
            local ok, message = pcall(adoption.fixed_credit_scalars, invalid)
            assert(not ok and tostring(message):find("invalid fixed native credit", 1, true), tostring(message))
          end
          local ok, message = pcall(adoption.credit_groups, {unknown_family={{recipe="processing-unit", change=.1}}})
          assert(not ok and tostring(message):find("family is not authored", 1, true), tostring(message))
          prototype.data.worker_storage.level = 6
          ok, message = pcall(adoption.read, prototype.data, {}, {})
          assert(not ok and tostring(message):find("invalid continuation identity", 1, true), tostring(message))
        ''')

    def setUp(self):
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        install_native_chain_world(self.lua)
        self.lua.globals().player_root = (ROOT / "source").as_posix()
        self.lua.globals().tail_names = self.lua.table_from(NATIVE_TAILS)
        self.lua.execute('''
          package.path = player_root .. "/?.lua;" .. player_root .. "/?/init.lua"
          modern = require("compatibility.modern_catalogue")
          function ids(rows)
            local result = {}
            for _, row in ipairs(rows) do
              assert(not result[row.id], "duplicate authored continuation")
              result[row.id] = true
            end
            return result
          end
          function foreign_tail(name)
            local facts = {
              ["braking-force-8"]={"braking-force-7", {{type="train-braking-force-bonus", modifier=.27}}},
              ["inserter-capacity-bonus-8"]={"inserter-capacity-bonus-7", {
                {type="inserter-stack-size-bonus", modifier=1}, {type="bulk-inserter-capacity-bonus", modifier=2}}},
              ["laser-shooting-speed-8"]={"laser-shooting-speed-7", {{type="gun-speed", ammo_category="laser", modifier=.27}}},
              ["research-speed-7"]={"research-speed-6", {{type="laboratory-speed", modifier=.27}}},
              ["weapon-shooting-speed-7"]={"weapon-shooting-speed-6", {
                {type="gun-speed", ammo_category="bullet", modifier=.27}, {type="gun-speed", ammo_category="shotgun-shell", modifier=.27}}},
              ["worker-robots-storage-4"]={"worker-robots-storage-3", {{type="worker-robot-storage", modifier=1}}},
            }
            local fact = assert(facts[name])
            return {type="technology", name=name, max_level="infinite",
              prerequisites={fact[1], "foreign-prerequisite"}, effects=fact[2],
              unit={count_formula="123*2^(L-1)", time=37,
                ingredients={{"foreign-science-pack", 2}}}, marker="foreign"}
          end
          function runtime(technologies, creator)
            script = {active_mods={base="2.1.23", ["more-infinite-research"]="5.0.21002"}}
            local calls = {}
            prototypes = {technology=technologies, get_history=function(kind, name)
              assert(kind == "technology" and technologies[name] ~= nil)
              calls[name] = (calls[name] or 0) + 1
              return {created=creator, changed={"science-spread", "another-mod"}}
            end}
            game = setmetatable({}, {__index=function() error("read game during control parsing") end})
            package.loaded["research.catalogue"], package.loaded["runtime.catalogue"] = nil, nil
            return require("runtime.catalogue"), calls
          end
        ''')

    def test_uncolliding_six_native_extensions_remain_declared(self):
        self.lua.execute('''
          local selected, count = ids(modern.continuations({})), 0
          for _ in pairs(selected) do count = count + 1 end
          assert(count == 6)
          for _, name in ipairs(tail_names) do assert(selected[name], name) end
        ''')

    def test_finite_research_speed_uses_historical_eight_without_mutating_seven(self):
        self.lua.execute(FINITE_SPEED_INPUT)
        self.lua.execute('''
          local raw=finite_speed_raw();local six=raw.technology["research-speed-6"]
          local seven=raw.technology["research-speed-7"]
          local unit,effects,prerequisites=seven.unit,seven.effects,seven.prerequisites
          local row=speed_definition(raw)
          assert(row.id=="research-speed-8" and row.level==8 and row.predecessor==seven.name)
          local output=require("research.modern").continuation(row,speed_settings())
          assert(output.name=="research-speed-8" and output.level==8 and output.max_level=="infinite")
          assert(output.unit.count_formula=="1025.15625*1.5^(L-8)" and output.unit.time==120)
          assert(output.effects[1].type=="laboratory-speed" and output.effects[1].modifier==.6)
          assert(output.prerequisites[1]==six.name and output.prerequisites[2]==seven.name)
          assert(output.unit.ingredients[1][1]=="automation-science-pack")
          local writes=0
          require("research.generator").install({output},{raw=raw,extend=function()writes=writes+1 end})
          assert(writes==1 and raw.technology[seven.name]==seven)
          output.effects[1].modifier=9;output.unit.ingredients[1][1]="caller-change"
          assert(seven.unit==unit and seven.effects==effects and seven.prerequisites==prerequisites)
          assert(unit.count==777 and unit.time==77 and unit.ingredients[1][1]=="automation-science-pack")
          assert(effects[1].modifier==.6 and six.unit.count==500 and six.unit.time==30)
          raw.technology[seven.name]=nil
          assert(speed_definition(raw).id=="research-speed-7")
        ''')

    def test_finite_research_speed_tuning_inherits_actual_predecessors(self):
        self.lua.execute(FINITE_SPEED_INPUT)
        self.lua.execute('''
          local row=speed_definition(finite_speed_raw());local build=require("research.modern").continuation
          for _,case in ipairs({
            {{["mir-cost-base-research-speed"]=0},"1165.500140625*1.5^(L-8)",120},
            {{["mir-cost-growth-research-speed"]=0},"1313.13189949337*1.554^(L-8)",120},
            {{["mir-research-time-research-speed"]=0},"1025.15625*1.5^(L-8)",77},
            {{["mir-cost-base-research-speed"]=0,["mir-cost-growth-research-speed"]=0,
              ["mir-research-time-research-speed"]=0},"1207.45760988164*1.554^(L-8)",77}})do
            local out=build(row,speed_settings(case[1]))
            assert(out.unit.count_formula==case[2],out.unit.count_formula)
            assert(out.unit.time==case[3] and out.effects[1].modifier==.6)
          end
          local raw=finite_speed_raw()
          raw.technology["research-speed-7"].effects={{type="laboratory-speed",modifier=.75},
            {type="laboratory-productivity",modifier=.02}}
          row=speed_definition(raw)
          local normal=build(row,speed_settings())
          local changed=build(row,speed_settings({["mir-effect-per-level-research-speed"]=30}))
          assert(normal.effects[1].modifier==.75 and normal.effects[2].modifier==.02)
          assert(changed.effects[1].modifier==.375 and changed.effects[2].modifier==.02)
          raw.technology["research-speed-6"].unit.count=nil
          raw.technology["research-speed-6"].unit.count_formula="500*L"
          local inherited=build(speed_definition(raw),speed_settings({["mir-cost-base-research-speed"]=0,
            ["mir-cost-growth-research-speed"]=0,["mir-research-time-research-speed"]=0}))
          assert(inherited.unit.count_formula=="777" and inherited.unit.time==77)
        ''')

    def test_finite_research_speed_keeps_strict_collision_and_owner_controls(self):
        self.lua.execute(FINITE_SPEED_INPUT)
        self.lua.execute('''
          for _,mode in ipairs({"missing-six","wrong-anchor","malformed-unit","unrelated-effects"})do
            local raw=finite_speed_raw();local seven=raw.technology["research-speed-7"]
            if mode=="missing-six"then raw.technology["research-speed-6"]=nil
            elseif mode=="wrong-anchor"then seven.prerequisites={"research-speed-5"}
            elseif mode=="malformed-unit"then seven.unit.count=-1
            else seven.effects={{type="laboratory-productivity",modifier=.1}} end
            local ok=pcall(speed_definition,raw)
            assert(not ok,mode)
          end
          local raw=finite_speed_raw();raw.technology["research-speed-7"].max_level="infinite"
          assert(speed_definition(raw)==nil)
          raw=finite_speed_raw()
          local out=require("research.modern").continuation(speed_definition(raw),speed_settings())
          raw.technology["research-speed-8"]={type="technology",name="research-speed-8"}
          assert(not pcall(speed_definition,raw))
          local writes=0;local generator=require("research.generator")
          local ok,message=pcall(generator.install,{out},{raw=raw,extend=function()writes=writes+1 end})
          assert(not ok and tostring(message):find("duplicate technology research-speed-8",1,true) and writes==0)
          raw.technology["research-speed-8"]=nil
          ok,message=pcall(generator.install,{out,out},{raw=raw,extend=function()writes=writes+1 end})
          assert(not ok and tostring(message):find("duplicate technology research-speed-8",1,true) and writes==0)
          raw.technology["research-speed-8"]={type="technology",name="research-speed-8",level=8,max_level="infinite",
            prerequisites={"research-speed-7"},effects={{type="laboratory-speed",modifier=.5}},
            unit={count_formula="900*L",time=30,ingredients={{"automation-science-pack",1}}}}
          assert(speed_definition(raw)==nil)
        ''')

    def test_finite_research_speed_science_matches_recovered_base_expectation(self):
        import test_science as fixture
        fixture.LuaRuntime = LuaRuntime
        harness = fixture.ScienceTests()
        harness.setUp()
        install_native_chain_world(harness.lua)
        harness.lua.execute(FINITE_SPEED_INPUT)
        harness.lua.execute('''
          local raw=finite_speed_raw()
          local packs={"automation-science-pack","logistic-science-pack","chemical-science-pack",
            "production-science-pack","military-science-pack","utility-science-pack","space-science-pack"}
          raw.lab.lab={name="lab",inputs=packs};raw.tool["space-science-pack"]={name="space-science-pack"}
          install_sources(raw,false)
          raw["rocket-silo-rocket"]={["rocket-silo-rocket"]={name="rocket-silo-rocket",inventory_size=0}}
          local values=speed_settings();local out=require("research.modern").continuation(speed_definition(raw),values)
          local reports=science.apply_family({out},nil,{raw=raw,options=values.options,target={id="f210"},mods={base="2.1.23"}})
          assert(reports[1].enabled~=false,reports[1].reason)
          assert(names(out.unit.ingredients)=="automation-science-pack:1,logistic-science-pack:1,chemical-science-pack:1,production-science-pack:1,military-science-pack:1,utility-science-pack:1",names(out.unit.ingredients))
          assert(table.concat(out.prerequisites,",")=="research-speed-6,research-speed-7,automation-science-pack,logistic-science-pack,chemical-science-pack,production-science-pack,military-science-pack,utility-science-pack",table.concat(out.prerequisites,","))
          -- The shifted identity is covered by the actual science pass,
          -- including an inherited retired ingredient/gate, not a name table.
          out.unit.ingredients[#out.unit.ingredients+1]={"space-science-pack",7}
          out.prerequisites[#out.prerequisites+1]="space-science-pack"
          raw.technology["space-science-pack"].enabled=false
          reports=science.apply_family({out},nil,{raw=raw,options=values.options,target={id="f210"},
            mods={base="2.1.23",["space-age"]="2.1.23",["space-is-fake"]="1.0.78"}})
          assert(reports[1].enabled~=false,reports[1].reason)
          assert(not names(out.unit.ingredients):find("space-science-pack",1,true))
          assert(not table.concat(out.prerequisites,","):find("space-science-pack",1,true))
        ''')

    def test_finite_research_speed_runtime_caps_target_only_mir_eight(self):
        self.lua.execute('''
          local seven={name="research-speed-7",valid=true,level=7,enabled=false,researched=true,
            visible_when_disabled=false,saved_progress=0,prototype={name="research-speed-7",max_level=7,enabled=true}}
          local eight={name="research-speed-8",valid=true,level=10,enabled=true,researched=false,
            visible_when_disabled=false,saved_progress=.27,
            prototype={name="research-speed-8",max_level=4294967295,enabled=true}}
          local other={name="foreign-current",valid=true,level=1,saved_progress=0}
          local world={index=1,valid=true,technologies={[seven.name]=seven,[eight.name]=eight,[other.name]=other},
            research_queue={other,eight},current_research=other,research_progress=.42}
          seven.force,eight.force,other.force=world,world,world
          script={active_mods={base="2.1.23",["more-infinite-research"]="5.0.21007",provider="1.0"}}
          prototypes={recipe={},technology=setmetatable({[seven.name]=seven.prototype,[eight.name]=eight.prototype},
            {__pairs=function()error("whole-prototype scan")end}),get_history=function(kind,name)
              assert(kind=="technology" and (name==seven.name or name==eight.name))
              return {created=name==seven.name and "provider" or "more-infinite-research",changed={"science-spread"}}
            end}
          local config=require("research.settings");settings={startup={}}
          for _,spec in ipairs(config.prototypes())do settings.startup[spec.name]={value=spec.default_value}end
          settings.startup["mir-max-level-research-speed"].value=5
          game,storage={forces={[1]=world}},{}
          package.loaded["research.catalogue"],package.loaded["runtime.catalogue"],package.loaded["runtime.configuration"]=nil,nil,nil
          local catalogue=require("runtime.catalogue");local declared=ids(catalogue.declared())
          assert(declared[eight.name] and not declared[seven.name])
          assert(catalogue.finite_research_speed_provider()=="provider")
          assert(not catalogue.externally_supplied_continuation(seven.name))
          local row
          for _,value in ipairs(catalogue.declared())do if value.id==eight.name then row=value end end
          assert(row.progression==8 and row.cap_setting=="mir-max-level-research-speed" and row.family=="research-speed")
          local lifecycle=require("runtime.lifecycle");local limits=lifecycle.cap_limits(world)
          assert(limits[eight.name]==5 and limits[seven.name]==nil)
          lifecycle.on_init()
          assert(not eight.enabled and eight.level==10 and eight.saved_progress==.27 and not eight.researched)
          assert(not seven.enabled and seven.researched and seven.level==7 and not seven.visible_when_disabled)
          assert(#world.research_queue==1 and world.research_queue[1]==other)
          assert(world.current_research==other and world.research_progress==.42)
          assert(storage.mir_caps.owned_disabled[1][eight.name] and not storage.mir_caps.owned_disabled[1][seven.name])
        ''')

    def test_finite_research_speed_runtime_variant_follows_final_creation_custody(self):
        self.lua.execute('''
          for _,mode in ipairs({"own8","foreign8","missing8","wrong8","unknown8","default7"})do
            script={active_mods={base="2.1.23",["more-infinite-research"]="5.0.21007"}}
            local seven={name="research-speed-7",max_level=mode=="default7" and 4294967295 or 7}
            local eight={name="research-speed-8",max_level=mode=="wrong8" and 8 or 4294967295}
            local technologies={[seven.name]=seven,[eight.name]=mode~="missing8" and eight or nil}
            prototypes={technology=technologies,get_history=function(kind,name)
              if name==seven.name then return {created=mode=="default7" and "more-infinite-research" or "provider"}end
              if mode=="unknown8"then return {}end
              return {created=(mode=="own8" or mode=="wrong8") and "more-infinite-research" or "other-provider"}
            end}
            package.loaded["research.catalogue"],package.loaded["runtime.catalogue"]=nil,nil
            local ok,catalogue=pcall(require,"runtime.catalogue")
            if mode=="missing8" or mode=="wrong8" or mode=="unknown8"then assert(not ok,mode)
            else
              assert(ok,tostring(catalogue));local declared=ids(catalogue.declared())
              assert((declared["research-speed-8"]==true)==(mode=="own8"))
              assert((declared["research-speed-7"]==true)==(mode=="default7"))
              assert((catalogue.externally_supplied_continuation("research-speed-7")==true)==(mode=="foreign8"))
            end
          end
        ''')

    def test_finite_research_speed_guard_requires_actual_prior_variant_proof(self):
        self.lua.execute('''
          local guard=require("runtime.finite_research_speed")
          local function marker(provider)
            return {schema=1,technology="research-speed-8",predecessor="research-speed-7",provider=provider}
          end
          local function emitted(cap)
            return {mir={maximum_level_control={policy_version=3,managed_technologies={
              ["research-speed-8"]={technology="research-speed-8",setting="mir-max-level-research-speed",
                source="base-continuation",operation="emit_base_extension",policy_transport="transported-v3",
                ownership_kind="transported-v3",legacy=false,native_finite_stage=false,
                binding_fingerprint="mir32-1234abcd",selected=cap}}}}}
          end
          storage={};guard.on_init(nil);assert(next(storage)==nil);guard.on_load(nil)
          storage={};guard.on_init("provider");local old=storage.mir_finite_research_speed
          assert(old.provider=="provider");guard.on_load("provider");assert(storage.mir_finite_research_speed==old)
          local unrelated={mod_changes={unrelated={old_version="1",new_version="2"}},mod_startup_settings_changed=true}
          assert(guard.preflight(unrelated,"provider")==nil)
          for _,provider in ipairs({false,"other-provider"})do
            local ok,message=pcall(guard.preflight,{},provider or nil)
            assert(not ok and tostring(message):find("finite research-speed ownership",1,true))
            assert(storage.mir_finite_research_speed==old)
          end
          local ok=pcall(guard.preflight,{mod_changes={provider={new_version="2"}}},"provider")
          assert(not ok and storage.mir_finite_research_speed==old)
          for _,old_version in ipairs({"5.0.21007","4.7.21003","4.9.21000"})do
            storage={};local event={mod_changes={["more-infinite-research"]={old_version=old_version,new_version="5.0.21008"}},mod_startup_settings_changed=false}
            assert(not pcall(guard.preflight,event,"provider"));assert(next(storage)==nil)
          end
          for _,cap in ipairs({"infinite",8})do
            storage=emitted(cap);local legacy=storage.mir
            local event={mod_changes={["more-infinite-research"]={old_version="4.7.21003",new_version="5.0.21008"}},mod_startup_settings_changed=false}
            guard.on_load("provider");assert(storage.mir==legacy and storage.mir_finite_research_speed==nil)
            local plan=guard.preflight(event,"provider");assert(plan.provider=="provider" and storage.mir==legacy)
            assert(storage.mir_finite_research_speed==nil);guard.apply(plan)
            assert(storage.mir_finite_research_speed==plan and storage.mir==legacy)
          end
          for _,mode in ipairs({"settings-derived","settings-derived-removal","wrong-id","fingerprint","blocked","finite-holder","startup-change","wrong-event-field","text-event-field","provider-add","provider-update","former-provider-removed","former-provider-updated","unknown-version","wrong-source-edition","noncanonical-version","absent-variant"})do
            storage=emitted("infinite");local bucket=storage.mir.maximum_level_control;local row=bucket.managed_technologies["research-speed-8"]
            local event={mod_changes={["more-infinite-research"]={old_version="4.7.21003",new_version="5.0.21008"}},mod_startup_settings_changed=false}
            if mode=="settings-derived" or mode=="settings-derived-removal"then row.operation="runtime-settings-transport";row.policy_transport="settings-derived-v3";row.ownership_kind="settings-derived-v3";row.technology=nil;row.binding_fingerprint=nil
            elseif mode=="wrong-id"then row.technology="research-speed-7"
            elseif mode=="fingerprint"then row.binding_fingerprint="unknown"
            elseif mode=="blocked"then row.blocked_reason="conflict"
            elseif mode=="finite-holder"then row.native_finite_stage=true
            elseif mode=="startup-change"then event.mod_startup_settings_changed=true;event.startup_settings_changed=false
            elseif mode=="wrong-event-field"then event.mod_startup_settings_changed=nil;event.startup_settings_changed=false
            elseif mode=="text-event-field"then event.mod_startup_settings_changed="false"
            elseif mode=="provider-add"then event.mod_changes.provider={new_version="1"}
            elseif mode=="provider-update"then event.mod_changes.provider={old_version="1",new_version="2"}
            elseif mode=="former-provider-removed"then event.mod_changes.former_provider={old_version="1"}
            elseif mode=="former-provider-updated"then event.mod_changes.former_provider={old_version="1",new_version="2"}
            elseif mode=="unknown-version"then event.mod_changes["more-infinite-research"].old_version="4.9.21000"
            elseif mode=="wrong-source-edition"then event.mod_changes["more-infinite-research"].old_version="4.7.20003"
            elseif mode=="noncanonical-version"then event.mod_changes["more-infinite-research"].old_version="4.07.21003" end
            local ok,message=pcall(guard.preflight,event,(mode~="absent-variant" and mode~="settings-derived-removal") and "provider" or nil)
            assert(not ok,mode);assert(storage.mir_finite_research_speed==nil and storage.mir.maximum_level_control==bucket)
          end
          storage={};local plan=guard.preflight({mod_changes={["more-infinite-research"]={new_version="5.0.21008"}}},"provider")
          assert(plan.provider=="provider" and next(storage)==nil)
          storage={mir_finite_research_speed=marker("provider")};storage.mir_finite_research_speed.schema=9
          assert(not pcall(guard.preflight,{},"provider"));assert(storage.mir_finite_research_speed.schema==9)
          storage={};guard.on_load("provider");assert(next(storage)==nil)
          assert(not pcall(guard.preflight,{mod_changes={["more-infinite-research"]={old_version="5.0.21007",new_version="5.0.21008"}},mod_startup_settings_changed=false},"provider"))
          assert(next(storage)==nil)
        ''')

    def test_finite_research_speed_keeps_unproven_work_on_native_configuration(self):
        lua = build_lifecycle_world(LuaRuntime, source_root=ROOT / "source")
        lua.execute('''
          for _,legacy in ipairs({true,false})do
            local seven=technology("research-speed-7",7,false);seven.researched=true
            local eight=technology("research-speed-8",10,true);eight.saved_progress=.27
            seven.prototype.max_level=7;eight.prototype.max_level=4294967295
            local current=technology("foreign-current",1,true)
            local world=force(1,{[seven.name]=seven,[eight.name]=eight,[current.name]=current},{current,eight},current,.42)
            seven.force,eight.force,current.force=world,world,world
            local saved={}
            if legacy then saved.mir={maximum_level_control={policy_version=3,managed_technologies={
              [eight.name]={technology=eight.name,setting="mir-max-level-research-speed",source="base-continuation",
                operation="emit_base_extension",policy_transport="transported-v3",ownership_kind="transported-v3",
                legacy=false,native_finite_stage=false,binding_fingerprint="mir32-1234abcd",selected="infinite"}}}}
            end
            boot({[1]=world},0,"",saved,nil,0,{base="2.1.23",["more-infinite-research"]="5.0.21007",provider="1"},
              nil,nil,nil,nil,function(kind,name)
                assert(kind=="technology" and (name==seven.name or name==eight.name))
                return {created=name==seven.name and "provider" or "more-infinite-research"}
              end,{[seven.name]=seven.prototype,[eight.name]=eight.prototype})
            -- Existing native mods load before their configuration event. No
            -- marker is available yet on the first admitted legacy entry.
            handlers.load();assert(saved.mir_finite_research_speed==nil and saved.mir_caps==nil)
            local old=legacy and "4.7.21003" or "5.0.21006"
            local ok,message=pcall(handlers.configuration,{mod_changes={["more-infinite-research"]={
              old_version=old,new_version="5.0.21007"}},mod_startup_settings_changed=false})
            if legacy then
              assert(ok,tostring(message));assert(saved.mir_finite_research_speed.provider=="provider")
            else
              assert(ok,tostring(message))
              assert(saved.mir_migration_report.holds["finite-speed"] and saved.mir_finite_research_speed==nil)
              assert(saved.mir_caps==nil)
              handlers.load()
              assert(require("runtime.finite_research_speed").is_deferred())
            end
            assert(seven.level==7 and seven.researched and not seven.enabled)
            assert(eight.level==10 and eight.saved_progress==.27 and eight.enabled)
            assert(world.current_research==current and world.research_progress==.42 and #world.research_queue==2)
          end
        ''')

    def test_each_existing_foreign_infinite_owner_is_preserved(self):
        self.lua.execute('''
          for _, name in ipairs(tail_names) do
            local foreign = foreign_tail(name)
            local effects, unit, prerequisites = foreign.effects, foreign.unit, foreign.prerequisites
            local modifier = effects[1].modifier
            local owners = {}
            local rows = modern.continuations({}, {technology=native_technology_world({[name]=foreign})}, owners)
            local selected = ids(rows)
            assert(not selected[name], "MIR retained foreign infinite tail " .. name)
            assert(owners[name] == foreign, "lost the admitted external owner for bounded coverage")
            for _, other in ipairs(tail_names) do
              if other ~= name then assert(selected[other], "lost unrelated tail " .. other) end
            end
            assert(foreign.effects == effects and foreign.effects[1].modifier == modifier)
            assert(foreign.unit == unit and unit.time == 37 and unit.count_formula == "123*2^(L-1)")
            assert(unit.ingredients[1][1] == "foreign-science-pack" and unit.ingredients[1][2] == 2)
            assert(foreign.prerequisites == prerequisites and prerequisites[2] == "foreign-prerequisite")
            assert(foreign.marker == "foreign" and foreign.max_level == "infinite")
          end
        ''')

    def test_multiple_external_native_tails_do_not_hide_unrelated_conflicts(self):
        self.lua.execute('''
          local technologies = native_technology_world()
          for _, name in ipairs(tail_names) do technologies[name] = foreign_tail(name) end
          assert(next(ids(modern.continuations({}, {technology=technologies}))) == nil)
          local generator = require("research.generator")
          for _, name in ipairs({"recipe-prod-research_gears-1", "mir-legacy-module-credit-speed-module"}) do
            local writes = 0
            local ok, message = pcall(generator.install, {{type="technology", name=name}}, {
              raw={technology={[name]={marker="foreign"}}},
              extend=function() writes = writes + 1 end})
            assert(not ok and tostring(message):find("duplicate technology " .. name, 1, true))
            assert(writes == 0, "foreign conflict wrote prototypes")
          end
        ''')

    def test_internal_native_tail_duplicate_still_fails_before_any_write(self):
        self.lua.execute('''
          local generator, writes = require("research.generator"), 0
          local name = "weapon-shooting-speed-7"
          local ok, message = pcall(generator.install,
            {{type="technology", name=name}, {type="technology", name=name}}, {
              raw={technology={}}, extend=function() writes = writes + 1 end})
          assert(not ok and tostring(message):find("duplicate technology " .. name, 1, true))
          assert(writes == 0, "internal duplicate wrote prototypes")
        ''')

    def test_finite_or_unrelated_colliders_are_not_accepted_as_infinite_owners(self):
        self.lua.execute('''
          for _, name in ipairs(tail_names) do
            for _, mode in ipairs({"finite", "unrelated-effect", "wrong-anchor", "missing-unit"}) do
              local foreign = foreign_tail(name)
              if mode == "finite" then foreign.max_level = nil
              elseif mode == "unrelated-effect" then foreign.effects = {{type="laboratory-productivity", modifier=.1}}
              elseif mode == "wrong-anchor" then foreign.prerequisites = {"foreign-prerequisite"}
              else foreign.unit = nil end
              assert(not pcall(modern.continuations, {}, {technology=native_technology_world({[name]=foreign})}),
                "invalid owner silently removed MIR's infinite family: " .. name .. ":" .. mode)
            end
          end
        ''')

    def test_muria_exact_finite_chain_selects_nine_and_preserves_default_effects(self):
        self.lua.execute('''
          local categories = {"bullet", "shotgun-shell", "cannon-shell", "rocket", "explosive-shotgun-shell"}
          local modifiers = {.25, .20, 1.35, .65, .20}
          local function stage(name, predecessor, count)
            local effects = {}
            for i, category in ipairs(categories) do effects[i] = {type="gun-speed", ammo_category=category, modifier=modifiers[i]} end
            return {type="technology", name=name, effects=effects, prerequisites={predecessor, "acidworking-science-pack"},
              unit={count=count, time=60, ingredients={{"automation-science-pack",1},{"logistic-science-pack",1},
                {"chemical-science-pack",1},{"military-science-pack",1},{"utility-science-pack",1},
                {"space-science-pack",1},{"acidworking-science-pack",1}}}}
          end
          local seven = stage("weapon-shooting-speed-7", "weapon-shooting-speed-6", 2500)
          local eight = stage("weapon-shooting-speed-8", "weapon-shooting-speed-7", 5000)
          local raw = {technology=native_technology_world({[seven.name]=seven, [eight.name]=eight})}
          local rows = modern.continuations({Muria="1.8.5"}, raw)
          local definition
          for _, row in ipairs(rows) do
            assert(row.id ~= seven.name and row.id ~= eight.name)
            if row.id == "weapon-shooting-speed-9" then assert(not definition); definition = row end
          end
          assert(definition and definition.family == "weapon-shooting-speed" and definition.level == 9)
          assert(definition.predecessor == eight.name and #definition.prerequisites == 1)
          local config, startup = require("research.settings"), {}
          for _, spec in ipairs(config.prototypes()) do startup[spec.name] = {value=spec.default_value} end
          startup["mir-cost-base-weapon-shooting-speed"].value = 0
          startup["mir-cost-growth-weapon-shooting-speed"].value = 0
          startup["mir-research-time-weapon-shooting-speed"].value = 0
          local build = require("research.modern").continuation
          local output = build(definition, config.resolve(startup))
          assert(output.name == "weapon-shooting-speed-9" and output.max_level == "infinite")
          assert(output.prerequisites[1] == eight.name and #output.unit.ingredients == 7)
          assert(output.unit.ingredients[7][1] == "acidworking-science-pack" and output.unit.time == 60)
          assert(load("return function(L) return " .. output.unit.count_formula .. " end")()(9) == 10000)
          for index, effect in ipairs(output.effects) do
            assert(effect.type == "gun-speed" and effect.ammo_category == categories[index])
            assert(math.abs(effect.modifier - modifiers[index]) < 1e-12)
          end
          startup["mir-effect-per-level-weapon-shooting-speed"].value = 20
          local adjusted = build(definition, config.resolve(startup))
          for index, effect in ipairs(adjusted.effects) do assert(math.abs(effect.modifier - modifiers[index]/2) < 1e-12) end
          assert(seven.unit.count == 2500 and eight.unit.count == 5000 and eight.effects[3].modifier == 1.35)
          output.unit.ingredients[7][1] = "caller-mutated"
          assert(eight.unit.ingredients[7][1] == "acidworking-science-pack" and definition.ingredients[7][1] == "acidworking-science-pack")
          local generator, writes = require("research.generator"), 0
          local ok, message = pcall(generator.install, {adjusted}, {
            raw={technology={[adjusted.name]={}}}, extend=function() writes = writes + 1 end})
          assert(not ok and tostring(message):find("duplicate technology weapon-shooting-speed-9", 1, true) and writes == 0)
        ''')

    def test_foreign_creator_remains_external_after_later_modifications(self):
        self.lua.execute('''
          local technologies = setmetatable({}, {__pairs=function() error("world scan") end})
          for _, name in ipairs(tail_names) do technologies[name] = foreign_tail(name) end
          local catalogue, calls = runtime(technologies, "foreign-provider")
          for _ = 1, 2 do
            local declared = ids(catalogue.declared())
            for _, name in ipairs(tail_names) do assert(not declared[name], "claimed foreign tail " .. name) end
          end
          for _, name in ipairs(tail_names) do assert(calls[name] == 1, "creator lookup work " .. name) end
        ''')

    def test_electronic_locomotives_inherits_the_published_braking_chain(self):
        self.lua.execute('''
          local active = {Electronic_Locomotives="4.0.2", ["space-age"]="2.1.25"}
          local raw = {technology=native_technology_world()}
          local native = raw.technology
          for level = 8, 11 do
            local name = "braking-force-" .. level
            native[name] = {type="technology", name=name, prerequisites={"braking-force-" .. (level - 1)},
              effects={{type="train-braking-force-bonus", modifier=.15}},
              unit={count=level * 100 - 50, time=60, ingredients={{"production-science-pack",1},
                {"utility-science-pack",1}}}}
          end
          local definition
          for _, row in ipairs(modern.continuations(active, raw)) do
            assert(row.id ~= "braking-force-8")
            if row.id == "braking-force-12" then assert(not definition); definition = row end
          end
          assert(definition.level==12 and definition.predecessor=="braking-force-11")
          assert(definition.inheritance.last_count==1050 and definition.inheritance.previous_count==950)
          local config, startup = require("research.settings"), {}
          for _, row in ipairs(config.prototypes()) do startup[row.name]={value=row.default_value} end
          local emitted = require("research.modern").continuation(definition, config.resolve(startup))
          assert(emitted.name=="braking-force-12" and emitted.max_level=="infinite")
          assert(emitted.effects[1].modifier==.15 and emitted.unit.time==60)
          assert(native["braking-force-11"].unit.count==1050 and native["braking-force-11"].max_level==nil)
          assert(ids(modern.continuations({}, nil))["braking-force-8"])

          local eight, eleven = native["braking-force-8"], native["braking-force-11"]
          eight.max_level = "infinite"
          assert(not pcall(modern.continuations,active,raw))
          local later = {}
          for level=9,11 do
            local name="braking-force-"..level
            later[name],native[name]=native[name],nil
          end
          assert(not ids(modern.continuations(active, raw))["braking-force-12"])
          eight.max_level = nil
          for name,row in pairs(later) do native[name]=row end
          eleven.prerequisites = {"braking-force-9"}
          local ok, message = pcall(modern.continuations, active, raw)
          assert(not ok and tostring(message):find("unsupported progression at braking-force-11",1,true))
          eleven.prerequisites = {"braking-force-10"}
          eleven.effects[2] = {type="laboratory-speed", modifier=.1}
          ok, message = pcall(modern.continuations, active, raw)
          assert(not ok and tostring(message):find("single train-braking-force-bonus",1,true))
        ''')

    def test_electronic_locomotives_runtime_checks_final_braking_owner(self):
        self.lua.execute('''
          local eight, twelve = "braking-force-8", "braking-force-12"
          local creator = "more-infinite-research"
          for _, mode in ipairs({"mir", "foreign", "earlier", "finite", "missing"}) do
            script = {active_mods={base="2.1.25", Electronic_Locomotives="4.0.2"}}
            prototypes = {technology={}, get_history=function(_, name)
              return {created=name==twelve and mode~="foreign" and creator or "Electronic_Locomotives"}
            end}
            if mode=="earlier" then
              prototypes.technology[eight] = {max_level=4294967295}
            elseif mode~="missing" then
              prototypes.technology[twelve] = {level=12,max_level=mode=="finite" and 12 or 4294967295}
            end
            package.loaded["runtime.catalogue"],package.loaded["research.catalogue"] = nil,nil
            local ok, catalogue = pcall(require,"runtime.catalogue")
            if mode=="finite" or mode=="missing" then
              assert(not ok and tostring(catalogue):find("requires",1,true), tostring(catalogue))
            else
              assert(ok, tostring(catalogue))
              local rows=ids(catalogue.declared())
              assert(not rows[eight] and (rows[twelve]~=nil)==(mode=="mir"))
            end
          end
        ''')

    def test_mir_creator_retains_ownership_after_science_spread_modifications(self):
        self.lua.execute('''
          local technologies = {}
          for _, name in ipairs(tail_names) do technologies[name] = foreign_tail(name) end
          local catalogue, calls = runtime(technologies, "more-infinite-research")
          for _ = 1, 2 do
            local declared = ids(catalogue.declared())
            for _, name in ipairs(tail_names) do assert(declared[name], "lost MIR-created tail " .. name) end
          end
          for _, name in ipairs(tail_names) do assert(calls[name] == 1, "creator lookup work " .. name) end
        ''')

    def test_unqualified_finite_provider_changes_keep_the_loaded_world_playable(self):
        lua = build_lifecycle_world(LuaRuntime, source_root=ROOT / "source")
        lua.execute('''
          local world=force(1,{}, {},nil,nil)
          for _, provider in ipairs({{"Muria","1.8.5","caps-weapons"},{"Electronic_Locomotives","4.0.2","caps-braking"}}) do
            local name, version, scope = provider[1], provider[2], provider[3]
            for _, change in ipairs({{new_version=version},{old_version=version}}) do
              local saved={}
              boot({[1]=world},0,"",saved,nil,0,{base="2.1.23"})
              handlers.configuration({mod_changes={[name]=change}})
              assert(saved.mir_migration_report.holds[scope])
              assert(saved.mir_caps==nil and #world.research_queue==0)
            end
            -- First installation has no prior MIR continuation identity.
            boot({[1]=world},0,"",nil,nil,0,{base="2.1.23"})
            handlers.configuration({mod_changes={[name]={new_version=version},
              ["more-infinite-research"]={new_version="5.0.21002"}}})
            assert(storage.mir_migration_report==nil)
          end
        ''')

    def test_all_six_foreign_creators_stay_out_of_real_cap_admission(self):
        self.lua.execute('''
          local settings_names={
            ["braking-force-8"]="mir-max-level-braking-force",
            ["inserter-capacity-bonus-8"]="mir-max-level-inserter-capacity-bonus",
            ["laser-shooting-speed-8"]="mir-max-level-laser-shooting-speed",
            ["research-speed-7"]="mir-max-level-research-speed",
            ["weapon-shooting-speed-7"]="mir-max-level-weapon-shooting-speed",
            ["worker-robots-storage-4"]="mir-max-level-worker-robots-storage",
          }
          local config=require("research.settings")
          for _,name in ipairs(tail_names) do
            for _,creator in ipairs({"more-infinite-research","foreign-provider"}) do
              for _,enabled in ipairs({false,true}) do
                script={active_mods={base="2.1.23"}}
                settings={startup={}}
                for _,spec in ipairs(config.prototypes()) do settings.startup[spec.name]={value=spec.default_value} end
                settings.startup[settings_names[name]].value=10
                local native={name=name,valid=true,level=11,enabled=enabled,researched=false,
                  visible_when_disabled=false,saved_progress=.27,prototype={enabled=true}}
                local current={name="foreign-current",valid=true,level=1,saved_progress=0}
                local world={index=1,valid=true,technologies={[name]=native,[current.name]=current},
                  research_queue={current,native},current_research=current,research_progress=.42}
                current.force,native.force=world,world
                local reads=0
                prototypes={recipe={},technology=setmetatable({[name]=native.prototype},
                  {__pairs=function() error("cap admission enumerated all prototypes") end}),
                  get_history=function(kind,id)
                    assert(kind=="technology" and id==name);reads=reads+1
                    return {created=creator,changed={"science-spread","more-infinite-research"}}
                  end}
                game={forces={[1]=world}}
                storage={mir_caps={schema=1,owned_disabled={[1]={[name]={disabled=true,visible_when_disabled=false}}}}}
                for _,module in ipairs({"research.catalogue","runtime.catalogue","runtime.lifecycle","runtime.configuration"}) do
                  package.loaded[module]=nil
                end
                local lifecycle=require("runtime.lifecycle")
                local owned=creator=="more-infinite-research"
                local limits=lifecycle.cap_limits(world)
                assert((limits[name]~=nil)==owned,"incorrect cap ownership for "..name)
                lifecycle.on_init()
                assert(native.enabled==(not owned and enabled) and native.visible_when_disabled==owned)
                assert(native.level==11 and native.saved_progress==.27 and not native.researched)
                assert(#world.research_queue==(owned and 1 or 2) and world.research_queue[1]==current)
                assert(world.current_research==current and world.research_progress==.42 and reads==1)
                local records=storage.mir_caps and storage.mir_caps.owned_disabled[1]
                if not owned then assert(records==nil or records[name]==nil,"stale restoration right survived") end
              end
            end
          end
        ''')

    def test_unknown_creation_history_refuses_each_shared_identity(self):
        self.lua.execute('''
          for _,name in ipairs(tail_names) do
            script={active_mods={base="2.1.23"}}
            prototypes={technology={[name]={}},get_history=function() return {changed={"science-spread"}} end}
            package.loaded["research.catalogue"],package.loaded["runtime.catalogue"]=nil,nil
            local ok,message=pcall(require,"runtime.catalogue")
            assert(not ok and tostring(message):find("creation history for "..name,1,true))
          end
        ''')

    def test_exclusive_muria_tail_custody_is_checked_before_cap_admission(self):
        self.lua.execute('''
          for _,creator in ipairs({"more-infinite-research","foreign-provider"}) do
            local name="weapon-shooting-speed-9"
            local prototype={name=name,enabled=true}
            local native={name=name,valid=true,level=11,enabled=true,researched=false,
              visible_when_disabled=false,saved_progress=.27,prototype=prototype}
            local world={index=1,valid=true,technologies={[name]=native},research_queue={}}
            local reads=0
            script={active_mods={base="2.1.23",Muria="1.8.5"}}
            prototypes={recipe={},technology={[name]=prototype},get_history=function(kind,id)
              assert(kind=="technology" and id==name);reads=reads+1
              return {created=creator,changed={"science-spread"}}
            end}
            game=setmetatable({}, {__index=function() error("custody check read game") end})
            storage=setmetatable({}, {__newindex=function() error("custody check wrote state") end})
            for _,module in ipairs({"research.catalogue","runtime.catalogue","runtime.lifecycle","runtime.configuration"}) do
              package.loaded[module]=nil
            end
            local ok,catalogue=pcall(require,"runtime.catalogue")
            assert(reads==1 and native.enabled and native.saved_progress==.27 and next(storage)==nil)
            if creator=="foreign-provider" then
              assert(not ok and tostring(catalogue):find("MIR creation custody for "..name,1,true),tostring(catalogue))
            else
              assert(ok and ids(catalogue.declared())[name] and not catalogue.externally_supplied_continuation(name))
              local config=require("research.settings")
              settings={startup={}}
              for _,spec in ipairs(config.prototypes()) do settings.startup[spec.name]={value=spec.default_value} end
              settings.startup["mir-max-level-weapon-shooting-speed"].value=10
              local lifecycle=require("runtime.lifecycle")
              game,storage={forces={[1]=world}},{}
              assert(lifecycle.cap_limits(world)[name]==10)
              lifecycle.on_init()
              assert(not native.enabled and native.level==11 and native.saved_progress==.27)
              assert(storage.mir_caps.owned_disabled[1][name])
            end
          end
        ''')


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lua-runtime-dir", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.lua_runtime_dir.resolve(strict=True)))
    from lupa.lua52 import LuaRuntime
    result = unittest.TextTestRunner(verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(ContinuationOwnershipTests))
    sys.exit(0 if result.wasSuccessful() else 1)
