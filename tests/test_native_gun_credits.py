"""Independent two-category paid-count/lifecycle controls, not native acceptance."""
import argparse
import json
from pathlib import Path
import sys
import unittest

from mir_test_versions import alias_for, current_alias

ROOT = Path(__file__).resolve().parents[1]


class NativeGunCreditTests(unittest.TestCase):
    def setUp(self):
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        self.lua.globals().player_root = (ROOT / "source").as_posix()
        self.lua.globals().current_distribution_version = json.loads(
            (ROOT / "source/info.json").read_text(encoding="utf-8")
        )["version"]
        self.lua.execute(r'''
          package.path=player_root.."/?.lua;"..player_root.."/?/init.lua"
          package.cpath=""
          main_id="recipe-prod-research_electric_shooting_speed-1"
          names={electric={
            positive="mir-native-credit-research_electric_shooting_speed-electric-positive",
            negative="zz-mir-native-credit-research_electric_shooting_speed-electric-negative"},
            tesla={positive="mir-native-credit-research_electric_shooting_speed-tesla-positive",
            negative="zz-mir-native-credit-research_electric_shooting_speed-tesla-negative"}}
          storage={}; game={forces={}}
          script={active_mods={base="2.1.23",["space-age"]="2.0.0",["more-infinite-research"]=current_distribution_version}}
          prototypes={get_history=function(kind,name) assert(kind=="technology");return {created="more-infinite-research"} end}
          function copy(value)
            if type(value)~="table" then return value end
            local out={};for k,v in pairs(value) do out[k]=copy(v) end;return out
          end
          function same(a,b)
            if type(a)~=type(b) then return false end
            if type(a)~="table" then return a==b end
            for k,v in pairs(a) do if not same(v,b[k]) then return false end end
            for k in pairs(b) do if a[k]==nil then return false end end
            return true
          end
          function rejected(body)
            local ok,message=pcall(body);assert(not ok,"missing refusal")
            assert(tostring(message):find("MIR native gun credit",1,true),message)
          end
          function technology(name,n,effects,hidden)
            return {name=name,valid=true,level=n+1,researched=false,enabled=not hidden,
              visible_when_disabled=not hidden,saved_progress=.27,
              research_unit_count=hidden and 1 or 135,research_unit_energy=hidden and 60 or 3600,
              research_unit_ingredients={{name="automation-science-pack",amount=hidden and 1 or 2}},
              prototype={name=name,level=1,max_level=4294967295,hidden=hidden,upgrade=true,
                enabled=not hidden,visible_when_disabled=not hidden,effects=effects,
                ignore_tech_cost_multiplier=hidden}}
          end
          function set_mask(force,electric,tesla,scalar)
            scalar=scalar or force.scalar
            force.scalar=scalar
            local main=force.technologies[main_id];local effects={}
            for _,category in ipairs({"electric","tesla"}) do
              local included=category=="electric" and electric or category=="tesla" and tesla
              if included then effects[#effects+1]={type="gun-speed",ammo_category=category,modifier=scalar} end
              if force.technologies[names[category].positive] then
                force.technologies[names[category].positive].prototype.effects[1].modifier=scalar
                force.technologies[names[category].negative].prototype.effects[1].modifier=included and -scalar or 0
              end
            end
            main.prototype.effects=effects
            main.prototype.enabled=electric or tesla
          end
          function make_force(index,n,electric,tesla,scalar)
            scalar=scalar or .17
            local technologies={}
            local force={valid=true,index=index,technologies=technologies,scalar=scalar,
              research_queue={},research_progress=.42,foreign={electric=.63,tesla=.91}}
            technologies[main_id]=technology(main_id,n,{},false)
            technologies[main_id].force=force
            for _,category in ipairs({"electric","tesla"}) do
              for _,direction in ipairs({"positive","negative"}) do
                local id=names[category][direction]
                technologies[id]=technology(id,0,{{type="gun-speed",ammo_category=category,modifier=0}},true)
                technologies[id].force=force
              end
            end
            set_mask(force,electric,tesla,scalar)
            technologies.foreign=technology("foreign",8,{{type="gun-speed",ammo_category="electric",modifier=.23}},false)
            technologies.foreign.saved_progress=.19
            setmetatable(technologies,{__pairs=function() error("world technology scan") end})
            game.forces[index]=force;return force
          end
          function paid(force,category)
            local result=0
            for _,effect in ipairs(force.technologies[main_id].prototype.effects) do
              if effect.ammo_category==category then result=result+(force.technologies[main_id].level-1)*effect.modifier end
            end
            for _,direction in ipairs({"positive","negative"}) do
              local holder=force.technologies[names[category][direction]]
              result=result+(holder.level-1)*holder.prototype.effects[1].modifier
            end
            return result
          end
          function expect(force,electric,tesla)
            assert(math.abs(paid(force,"electric")-electric)<1e-12,"electric paid amount")
            assert(math.abs(paid(force,"tesla")-tesla)<1e-12,"tesla paid amount")
          end
          function public_snapshot(force)
            local main=force.technologies[main_id]
            return {level=main.level,researched=main.researched,enabled=main.enabled,saved_progress=main.saved_progress,
              progress=force.research_progress,queue=force.research_queue,current=force.current_research,
              foreign=copy(force.technologies.foreign),offsets=copy(force.foreign)}
          end
          function assert_public(force,before)
            local after=public_snapshot(force)
            assert(before.level==after.level and before.researched==after.researched and before.enabled==after.enabled
              and before.saved_progress==after.saved_progress and before.progress==after.progress)
            assert(before.queue==after.queue and before.current==after.current)
            assert(same(before.foreign,after.foreign) and same(before.offsets,after.offsets))
          end
          function known_event(old)
            return {mod_startup_settings_changed=false,mod_changes={
              ["more-infinite-research"]={old_version=old or "5.0.21003",new_version=current_distribution_version}}}
          end
          function configure(event)
            local plans=credit.preflight(event);credit.on_configuration_changed(event,plans)
          end
          function reload()
            package.loaded["runtime.native_gun_credits"]=nil
            credit=require("runtime.native_gun_credits")
          end
          reload()
        ''')

    def test_private_bookkeeping_ignores_map_cost_without_changing_public_work(self):
        # Exact2.0.77/2.1.23 LuaTechnology API: research_unit_count includes
        # difficulty unless the private prototype explicitly opts out. Use
        # integer2 for the old failure; no engine rounding is guessed.
        self.lua.execute('''
          local definitions=require("research.native_gun_credit_definitions")
          local public={type="technology",name=main_id,effects={
            {type="gun-speed",ammo_category="electric",modifier=.17},
            {type="gun-speed",ammo_category="tesla",modifier=.17}},
            unit={count_formula="100*2^L",time=60,ingredients={{"automation-science-pack",2}}}}
          local original=copy(public)
          local holders=definitions.technologies(public,public)
          for _,multiplier in ipairs{2,1,4,.5} do
            storage={};game.forces={};game.difficulty_settings={technology_price_multiplier=multiplier}
            local f=make_force(1,0,true,true)
            local before=public_snapshot(f)
            for _,definition in ipairs(holders) do
              local holder=f.technologies[definition.name]
              holder.prototype.ignore_tech_cost_multiplier=definition.ignore_tech_cost_multiplier==true
              holder.research_unit_count=definition.ignore_tech_cost_multiplier and 1 or multiplier
            end
            credit.on_init()
            for _,definition in ipairs(holders) do
              assert(definition.ignore_tech_cost_multiplier==true,
                "private bookkeeping inherited map difficulty")
              assert(f.technologies[definition.name].research_unit_count==1)
            end
            assert(same(public,original) and public.ignore_tech_cost_multiplier==nil)
            assert_public(f,before);expect(f,0,0)
          end
        ''')

    def test_wrong_holder_count_reports_its_force_and_cost_invariant_before_writes(self):
        self.lua.execute('''
          local f=make_force(7,0,true,true)
          game.difficulty_settings={technology_price_multiplier=2}
          local holder=f.technologies[names.electric.positive]
          holder.research_unit_count=2
          holder.prototype.ignore_tech_cost_multiplier=false
          local before=public_snapshot(f)
          local ok,message=pcall(credit.on_init)
          assert(not ok and tostring(message):find("force=7",1,true)
            and tostring(message):find("research_unit_count=2, expected=1",1,true)
            and tostring(message):find("cost_multiplier=2",1,true)
            and tostring(message):find("ignore_cost_multiplier=false",1,true),tostring(message))
          assert_public(f,before)
          assert(storage.mir_native_gun_credits==nil and holder.level==1)
        ''')

    def test_published_partial_paid_mask_and_all_public_work_are_preserved(self):
        self.lua.execute('''
          local f=make_force(1,4,false,true);local main=f.technologies[main_id]
          f.current_research=main;f.research_queue={main,f.technologies.foreign}
          local before=public_snapshot(f)
          configure(known_event())
          expect(f,.68,.68);assert_public(f,before)
          assert(main.enabled and #main.prototype.effects==1)
          assert(not credit.needs_research_events())
          main.level=6 -- one normal uncovered Tesla completion; no MIR callback
          expect(f,.68,.85)
          for _,category in ipairs({"electric","tesla"}) do
            for _,id in pairs(names[category]) do assert(not f.technologies[id].enabled) end
          end
        ''')

    def test_published_beta_masks_are_bounded_on_both_modern_engine_families(self):
        for target_id, engine, historical_prefix in (("f200", "2.0.77", "5.0.200"),
                                                      ("f210", "2.1.23", "5.0.210")):
            # Destination aliases describe the selected current product and a
            # simulated compatible minor. The four archived producers are exact,
            # not relative to whichever destination is under development.
            for destination in dict.fromkeys((current_alias(target_id).distribution_version,
                                              alias_for("5.1.0", target_id).distribution_version)):
                with self.subTest(target=target_id, destination=destination):
                    g = self.lua.globals()
                    g.test_target_id, g.test_engine = target_id, engine
                    g.test_destination, g.test_historical_prefix = destination, historical_prefix
                    g.test_nonhistorical_future = alias_for("5.1.1", target_id).distribution_version
                    self.lua.execute('''
                      local target=require("platform.target")
                      target.id=test_target_id;target.distribution_version=test_destination
                      script.active_mods.base=test_engine
                      script.active_mods["more-infinite-research"]=test_destination
                      local function event(old)
                        return {mod_startup_settings_changed=false,mod_changes={
                          ["more-infinite-research"]={old_version=old,new_version=test_destination}}}
                      end
                      for patch=0,3 do
                        storage={};game.forces={}
                        local f=make_force(1,4,false,true)
                        configure(event(test_historical_prefix.."0"..patch))
                        expect(f,.68,.68)
                        assert(not credit.needs_research_events())
                      end
                      for _,old in ipairs({test_historical_prefix.."04",test_nonhistorical_future,
                          test_historical_prefix.."000", "5.01."..test_historical_prefix:sub(5).."00"}) do
                        storage={};game.forces={}
                        local f=make_force(1,4,false,true)
                        local before=public_snapshot(f)
                        rejected(function() configure(event(old)) end)
                        assert(storage.mir_native_gun_credits==nil)
                        assert_public(f,before)
                        for _,category in ipairs({"electric","tesla"}) do
                          for _,id in pairs(names[category]) do assert(f.technologies[id].level==1) end
                        end
                      end
                    ''')

    def test_repeated_provider_removal_readmission_retuning_and_zero_scalar(self):
        self.lua.execute('''
          local f=make_force(1,4,false,true)
          configure(known_event());f.technologies[main_id].level=7
          expect(f,.68,1.02)
          set_mask(f,true,true);configure({});expect(f,.68,1.02)
          assert(f.technologies[names.electric.negative].level==3)
          f.technologies[main_id].level=8;expect(f,.85,1.19)
          set_mask(f,false,true);configure({});expect(f,.85,1.19)
          assert(f.technologies[names.electric.negative].level==1)
          set_mask(f,true,true);configure({});expect(f,.85,1.19)
          set_mask(f,true,true,.31);configure({});expect(f,1.55,2.17)
          set_mask(f,false,true,0);configure({});expect(f,0,0)
          assert(f.technologies[names.electric.positive].level==6)
        ''')

    def test_fully_retired_pending_work_keeps_the_prior_mask_then_unsubscribes(self):
        self.lua.execute('''
          local f=make_force(1,3,false,true);configure(known_event())
          local main=f.technologies[main_id];main.level=6
          f.current_research=main;f.research_queue={main,main,f.technologies.foreign}
          set_mask(f,false,false)
          main.enabled=false -- the existing lifecycle owns public disablement
          local before=public_snapshot(f);configure({});assert_public(f,before)
          expect(f,.51,.85);assert(not main.enabled and credit.needs_research_events())
          main.level=7
          assert(not credit.on_research_finished({research=main}));expect(f,.51,1.02)
          main.level=8
          assert(credit.on_research_finished({research=main}));expect(f,.51,1.19)
          assert(not credit.needs_research_events())
          assert(not credit.on_research_finished({research=f.technologies[names.tesla.positive]}))
        ''')

    def test_cancelled_private_work_does_not_receive_new_payable_rights(self):
        self.lua.execute('''
          local f=make_force(1,2,true,true);credit.on_init()
          local main=f.technologies[main_id];f.current_research=main;f.research_queue={main,main}
          main.saved_progress=0
          set_mask(f,false,false);configure({});expect(f,.34,.34)
          f.research_queue={main}
          assert(not credit.on_research_cancelled({force=f,research={[main_id]=1}}))
          f.research_queue={};f.current_research=nil
          assert(credit.on_research_cancelled({force=f,research={[main_id]=1}}))
          assert(not credit.needs_research_events())
          configure({});assert(not credit.needs_research_events())
          expect(f,.34,.34)
        ''')

    def test_retired_paid_level_survives_own_excess_queue_removal(self):
        self.lua.execute('''
          local f=make_force(1,1,true,false);credit.on_init()
          local main, foreign=f.technologies[main_id], f.technologies.foreign
          f.research_queue={foreign};f.current_research=foreign;main.saved_progress=.24
          set_mask(f,false,false)
          local observed={}
          credit.set_retirement_policy(function(force,name,limit)
            assert(force==f and name==main_id)
            observed[#observed+1]=limit or "closed"
            if #observed==2 then
              credit.on_research_cancelled({force=f,research={[main_id]=1}})
            end
          end)
          configure({})
          assert(observed[1]==2 and credit.has_retired_work(f,main_id))
          assert(not credit.has_retired_work(f,"foreign"))
          f.research_queue={main,main,foreign};f.current_research=main;main.saved_progress=0
          credit.on_research_queue_event({research=main})
          assert(observed[2]==2 and credit.has_retired_work(f,main_id))
          main.level=3;f.research_queue={foreign};f.current_research=foreign
          assert(credit.on_research_finished({research=main}))
          expect(f,.34,0)
          assert(observed[3]=="closed" and not credit.has_retired_work(f,main_id))
        ''')

    def test_detached_private_work_keeps_only_its_prior_payable_category(self):
        for mode in ("already_detached", "cancelled_after_retirement"):
            with self.subTest(mode=mode):
                self.setUp()
                self.lua.execute('''
                  local mode=...
                  local f=make_force(1,3,false,true);configure(known_event())
                  local main,foreign=f.technologies[main_id],f.technologies.foreign
                  f.current_research=foreign;f.research_queue={foreign}
                  if mode=="cancelled_after_retirement" then f.research_queue={foreign,main} end
                  main.saved_progress=.27
                  set_mask(f,false,false);configure({});expect(f,.51,.51)
                  if mode=="cancelled_after_retirement" then
                    f.research_queue={foreign}
                    credit.on_research_cancelled({force=f,research={[main_id]=1}})
                  end
                  local before=public_snapshot(f);configure({});assert_public(f,before)
                  reload();credit.on_load()
                  assert(credit.needs_research_events(), "detached gun research lost its prior payable category")
                  assert_public(f,before)
                  main.saved_progress=0;main.level=5
                  assert(credit.on_research_finished({research=main}));expect(f,.51,.68)
                  main.level=6
                  assert(not credit.on_research_finished({research=main}));expect(f,.51,.68)
                ''', mode)

    def test_first_unknown_paid_or_detached_mask_refuses_before_any_force_write(self):
        self.lua.execute('''
          for _,kind in ipairs({"paid","detached","queued"}) do
            storage={};game.forces={}
            local a=make_force(1,3,false,true)
            local b=make_force(2,kind=="paid" and 2 or 0,false,true)
            b.technologies[main_id].saved_progress=kind=="detached" and .27 or 0
            if kind=="queued" then b.research_queue={b.technologies[main_id]} end
            local before_a=public_snapshot(a)
            rejected(function() configure({}) end)
            assert(storage.mir_native_gun_credits==nil)
            assert(a.technologies[names.electric.positive].level==1)
            assert_public(a,before_a)
          end
        ''')

    def test_incomplete_queue_refuses_before_gun_credit_writes(self):
        self.lua.execute(r'''
          for _,mode in ipairs({"incomplete", "unavailable"}) do
            storage={};game.forces={}
            local first=make_force(1,0,false,true)
            local later=make_force(2,0,false,true)
            first.technologies[main_id].saved_progress=0
            later.technologies[main_id].saved_progress=0
            local foreign=later.technologies.foreign
            later.current_research=foreign
            later.research_queue=mode=="incomplete" and {foreign,[3]=later.technologies[main_id]} or nil
            local before_first,before_later=public_snapshot(first),public_snapshot(later)
            local ok,message=pcall(configure,{})
            assert(not ok and tostring(message):find("native queue",1,true)
              and tostring(message):find(mode,1,true),tostring(message))
            assert(storage.mir_native_gun_credits==nil)
            for _,force in ipairs({first,later}) do
              for _,row in pairs(names) do
                assert(force.technologies[row.positive].level==1 and force.technologies[row.negative].level==1)
              end
            end
            assert_public(first,before_first);assert_public(later,before_later)
          end
        ''')

    def test_known_beta_input_opponents_and_native_shape_drift_refuse(self):
        self.lua.execute('''
          for _,kind in ipairs({"setting","provider","version","destination","foreign","scalar","missing"}) do
            storage={};game.forces={};local f=make_force(1,2,false,true)
            local event=known_event()
            if kind=="setting" then event.mod_startup_settings_changed=true end
            if kind=="provider" then event.mod_changes.provider={old_version="1",new_version="2"} end
            if kind=="version" then event.mod_changes["more-infinite-research"].old_version="5.0.21005" end
            if kind=="destination" then event.mod_changes["more-infinite-research"].new_version="5.0.21099" end
            if kind=="foreign" then prototypes.get_history=function() return {created="foreign"} end end
            if kind=="scalar" then f.technologies[names.tesla.negative].prototype.effects[1].modifier=-.2 end
            if kind=="missing" then f.technologies[names.electric.positive]=nil end
            rejected(function() configure(event) end);assert(storage.mir_native_gun_credits==nil)
            prototypes.get_history=function() return {created="more-infinite-research"} end
          end
        ''')

    def test_matching_active_and_event_versions_still_require_selected_target(self):
        self.lua.execute('''
          local f=make_force(1,2,false,true)
          local before=public_snapshot(f)
          local event=known_event()
          local other=current_distribution_version=="5.0.21004" and "5.0.21005" or "5.0.21004"
          script.active_mods["more-infinite-research"]=other
          event.mod_changes["more-infinite-research"].new_version=other
          rejected(function() configure(event) end)
          assert(storage.mir_native_gun_credits==nil)
          assert(f.technologies[names.electric.positive].level==1)
          assert_public(f,before)
        ''')

    def test_all_force_preflight_and_stale_plan_do_not_partially_apply(self):
        self.lua.execute('''
          local a=make_force(1,3,false,true);local b=make_force(2,4,false,true)
          b.technologies[names.tesla.positive].level=2
          rejected(function() configure(known_event()) end)
          assert(storage.mir_native_gun_credits==nil and a.technologies[names.electric.positive].level==1)
          b.technologies[names.tesla.positive].level=1
          local plans=credit.preflight(known_event())
          b.technologies[main_id].level=6
          rejected(function() credit.apply(plans) end)
          assert(storage.mir_native_gun_credits==nil and a.technologies[names.electric.positive].level==1)
        ''')

    def test_paid_allowance_is_revalidated_before_holders_and_queue_reconciliation(self):
        for phase in ("before-apply", "earlier-holder-write", "earlier-queue-write"):
            with self.subTest(phase=phase):
                self.lua.globals().phase = phase
                self.lua.execute('''
                  storage, game.forces = {}, {}
                  reload()
                  local a = make_force(1, 3, false, false)
                  local b = make_force(2, 4, false, false)
                  local main = b.technologies[main_id]
                  if phase ~= "before-apply" then
                    b.research_queue, b.current_research = {main, main}, main
                  end
                  local plans = credit.preflight(known_event())
                  local after_cancel
                  local function cancel_later_work()
                    b.research_queue, b.current_research, main.saved_progress = {}, nil, 0
                    after_cancel = public_snapshot(b)
                  end
                  local old_holder = a.technologies[names.electric.positive]
                  local later_holder = b.technologies[names.electric.positive]
                  local retired = 0
                  credit.set_retirement_policy(function(force)
                    assert(force == a, "cancelled work reached the later retirement policy")
                    retired = retired + 1
                    if phase == "earlier-queue-write" then cancel_later_work() end
                  end)
                  if phase == "before-apply" then
                    cancel_later_work()
                  elseif phase == "earlier-holder-write" then
                    local level = old_holder.level
                    old_holder.level = nil
                    setmetatable(old_holder, {
                      __index = function(_, key) if key == "level" then return level end end,
                      __newindex = function(holder, key, value)
                        if key == "level" then level = value; cancel_later_work()
                        else rawset(holder, key, value) end
                      end,
                    })
                  end
                  local ok, message = pcall(credit.apply, plans)
                  assert(not ok and tostring(message):find("stale unfinished work", 1, true), tostring(message))
                  assert(after_cancel and main.saved_progress == 0)
                  assert_public(b, after_cancel)
                  if phase == "before-apply" then
                    assert(storage.mir_native_gun_credits == nil and old_holder.level == 1 and later_holder.level == 1)
                    assert(retired == 0)
                  elseif phase == "earlier-holder-write" then
                    assert(old_holder.level == 4 and later_holder.level == 1 and retired == 0)
                    assert(storage.mir_native_gun_credits.forces[b.index] == nil)
                  else
                    assert(old_holder.level == 4 and later_holder.level == 5 and retired == 1)
                  end
                ''')

    def test_unverified_gun_writes_do_not_replace_saved_credit(self):
        for phase in ("configuration", "retired-completion", "own-work"):
            with self.subTest(phase=phase):
                self.setUp()
                self.lua.execute('''
                  local phase=...
                  local f=make_force(1,2,true,true)
                  credit.on_init()
                  local main=f.technologies[main_id]
                  f.research_queue={main};f.current_research=main
                  local complete=phase=="retired-completion"
                  set_mask(f,not complete,false)
                  if complete then
                    configure({})
                    main.level=4;main.saved_progress=0
                    f.research_queue={};f.current_research=nil
                  end
                  local ledger=storage.mir_native_gun_credits.forces
                  local record=ledger[f.index]
                  local before=copy(record)
                  local holder=f.technologies[names.tesla.positive]
                  local level=holder.level;holder.level=nil
                  local attempted=false
                  setmetatable(holder,{
                    __index=function(_,key) if key=="level" then return level end end,
                    __newindex=function(row,key,value)
                      if key~="level" then rawset(row,key,value);return end
                      attempted=true
                      if phase=="own-work" then
                        level=value;main.saved_progress=0
                        f.research_queue={};f.current_research=nil
                      end
                    end,
                  })
                  local ok,message=pcall(function()
                    if complete then credit.on_research_finished({research=main}) else configure({}) end
                  end)
                  local reason=phase=="own-work" and "stale unfinished work" or "native credit write verification failed"
                  assert(attempted and not ok and tostring(message):find(reason,1,true),tostring(message))
                  assert(ledger[f.index]==record and same(record,before),"unverified write changed the saved record")
                ''', phase)

    def test_reset_only_restores_private_flags_and_does_not_repair_levels(self):
        self.lua.execute('''
          local f=make_force(1,4,false,true);configure(known_event())
          local ledger=copy(storage);local before=public_snapshot(f)
          for _,category in ipairs({"electric","tesla"}) do
            for _,id in pairs(names[category]) do f.technologies[id].enabled=true;f.technologies[id].visible_when_disabled=true end
          end
          credit.on_technology_effects_reset({force=f});assert_public(f,before)
          assert(same(storage,ledger));expect(f,.68,.68)
          assert(f.technologies[names.electric.positive].level==5)
        ''')

    def test_paid_holder_survives_public_permutations_and_old_valid_singleton(self):
        self.lua.execute('''
          local f=make_force(1,4,false,true)
          local main=f.technologies[main_id]
          local a={name="automation-science-pack",amount=2}
          local b={name="electromagnetic-science-pack",amount=7}
          main.research_unit_ingredients={b,a}
          local before=public_snapshot(f)
          configure(known_event());expect(f,.68,.68)
          local ledger=copy(storage)
          for _,category in ipairs({"electric","tesla"}) do
            for _,id in pairs(names[category]) do
              local holder=f.technologies[id]
              holder.research_unit_ingredients={{name=b.name,amount=1}}
              holder.enabled,holder.visible_when_disabled=true,true
            end
          end
          main.research_unit_ingredients={a,b}
          credit.on_technology_effects_reset({force=f})
          configure({});expect(f,.68,.68);assert_public(f,before)
          assert(main.research_unit_ingredients[1]==a and main.research_unit_ingredients[2]==b)
          assert(same(storage,ledger))
          local holder=f.technologies[names.electric.positive]
          local outcome=require("runtime.migration_outcome")
          local function rejected_reset()
            local _,issue=credit.on_technology_effects_reset({force=f})
            assert(outcome.is_deferred(issue) and issue.force_index==1)
          end
          holder.research_unit_ingredients={{name="foreign-science",amount=1}}
          rejected_reset()
          holder.research_unit_ingredients={{name=b.name,amount=2}}
          rejected_reset()
          holder.research_unit_ingredients={{name=a.name,amount=1}}
          rejected_reset()
          holder.research_unit_ingredients={{name=b.name,amount=1}}
          holder.prototype.ignore_tech_cost_multiplier=false
          rejected_reset()
          assert_public(f,before);assert(same(storage,ledger))
        ''')

    def test_expected_event_uncertainty_precedes_all_gun_writes(self):
        self.lua.execute('''
          local f=make_force(1,2,true,true);credit.on_init()
          local main=f.technologies[main_id]
          f.research_queue={main};f.current_research=main
          set_mask(f,false,false);configure({})
          local holder=f.technologies[names.electric.positive]
          holder.research_unit_count=2
          local state=copy(storage);local before=public_snapshot(f);local completed=holder.level
          local outcome=require("runtime.migration_outcome")
          local opponent={
            function() return credit.on_force_created({force=f}) end,
            function() return credit.on_force_reset({force=f}) end,
            function() return credit.on_forces_merged({destination=f,source_index=2}) end,
            function() return credit.on_research_finished({research=main}) end,
            function() return credit.on_research_cancelled({force=f,research={[main_id]=.5}}) end,
            function() return credit.on_technology_effects_reset({force=f}) end,
          }
          for _,callback in ipairs(opponent) do
            local changed,issue=callback()
            assert(not changed and outcome.is_deferred(issue))
            assert(same(storage,state) and holder.level==completed)
            assert_public(f,before)
          end
        ''')

    def test_held_work_can_resume_without_replaying_missed_native_research(self):
        self.lua.execute('''
          local f=make_force(1,2,true,true);credit.on_init()
          local main=f.technologies[main_id]
          f.research_queue={main};f.current_research=main
          set_mask(f,false,false);configure({})
          local state=copy(storage)
          credit.on_configuration_changed({},credit.preflight({},false,nil,true))
          assert(same(storage,state) and credit.needs_research_events())
          local function missed_event()
            return credit.preflight({},false,nil,true)
          end
          main.level=main.level+1
          rejected(missed_event)
          set_mask(f,true,true)
          rejected(missed_event)
          assert(same(storage,state))
        ''')

    def test_native_setter_reset_is_scoped_and_unwinds_on_write_failure(self):
        self.lua.execute('''
          local f=make_force(1,2,true,true);credit.on_init()
          set_mask(f,false,true)
          local holder=f.technologies[names.electric.positive]
          local level=holder.level;holder.level=nil
          local reset={force=f}
          local failed=true
          setmetatable(holder,{
            __index=function(_,key) if key=="level" then return level end end,
            __newindex=function(row,key,value)
              if key~="level" then rawset(row,key,value);return end
              local changed,issue=credit.on_technology_effects_reset(reset)
              assert(not changed and not issue)
              assert(holder.enabled,"nested reset wrote the holder")
              if failed then error("injected native write error") end
              level=value
            end
          })
          holder.enabled=true
          local ok,error_value=pcall(configure,{})
          assert(not ok and tostring(error_value):find("injected native write error",1,true))
          assert(holder.enabled and holder.level==1)
          credit.on_technology_effects_reset(reset)
          assert(not holder.enabled,"failed write left the force permanently guarded")
          holder.enabled=true;failed=false;configure({})
          assert(not holder.enabled and holder.level==3)
          expect(f,.34,.34)
        ''')

    def test_on_load_is_read_only_and_reconstructs_only_pending_subscription(self):
        self.lua.execute('''
          local f=make_force(1,2,true,true);credit.on_init()
          f.research_queue={f.technologies[main_id]};set_mask(f,false,false);configure({})
          local saved=copy(storage);reload()
          game=setmetatable({},{__index=function() error("game access on load") end})
          prototypes=setmetatable({},{__index=function() error("prototype access on load") end})
          credit.on_load();assert(credit.needs_research_events() and same(saved,storage))
        ''')

    def test_force_merge_retains_destination_history_and_clears_source_index(self):
        self.lua.execute('''
          local source=make_force(1,4,false,true);configure(known_event())
          local dest=make_force(2,2,true,true);configure({})
          set_mask(dest,false,true);configure({});expect(dest,.34,.34)
          local before=public_snapshot(dest)
          credit.on_forces_merged({source_index=1,destination=dest})
          expect(dest,.34,.34);assert_public(dest,before)
          assert(storage.mir_native_gun_credits.forces[1]==nil)
          local reused=make_force(1,0,false,true);reused.technologies[main_id].saved_progress=0
          credit.on_force_created({force=reused});expect(reused,0,0)
          assert(storage.mir_native_gun_credits.forces[1].positive.electric==0)
        ''')

    def test_unearned_and_unchanged_full_public_baselines_need_no_guessed_old_mask(self):
        self.lua.execute('''
          local f=make_force(1,0,false,true);f.technologies[main_id].saved_progress=0
          configure({});expect(f,0,0)
          local old=make_force(2,7,true,true);local before=public_snapshot(old)
          configure({});expect(old,1.19,1.19);assert_public(old,before)
          assert(not credit.needs_research_events())
          credit.on_force_reset({force=f});expect(f,0,0)
        ''')

    def test_inactive_corrupt_force_record_refuses_before_any_holder_write(self):
        self.lua.execute('''
          local f=make_force(1,3,false,true)
          storage.mir_native_gun_credits={schema=1,forces={[99]={}}}
          local saved=copy(storage)
          rejected(function() configure(known_event()) end)
          assert(f.technologies[names.electric.positive].level==1,
            "corrupt inactive force was discovered after native holder write")
          assert(same(saved,storage),"corrupt saved state was partially changed")
        ''')

    def test_corrupt_ledger_and_holder_ranges_refuse_without_state_repair(self):
        self.lua.execute('''
          local f=make_force(1,3,false,true);configure(known_event())
          f.technologies[names.electric.positive].level=6
          local saved=copy(storage)
          rejected(function() configure({}) end);assert(same(saved,storage))
          storage.mir_native_gun_credits.schema=2;saved=copy(storage)
          rejected(function() configure({}) end);assert(same(saved,storage))
        ''')


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--lua-runtime-dir", required=True)
    args, remaining = parser.parse_known_args()
    sys.path.insert(0, args.lua_runtime_dir)
    from lupa.lua52 import LuaRuntime
    unittest.main(argv=[sys.argv[0], *remaining])
