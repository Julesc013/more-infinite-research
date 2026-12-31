"""Host controls for compact native-continuation history; not native save evidence."""
import argparse
from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]


WORLD = r'''
  package.path=player_root.."/?.lua;"..player_root.."/?/init.lua";package.cpath=""
  storage={}
  script={active_mods={base="2.1.24",["more-infinite-research"]="5.0.21059"}}
  local function effects(kind, modifier, category)
    local row={type=kind,modifier=modifier};if category then row.ammo_category=category end;return {row}
  end
  local function prototype(name,level,maximum,kind,modifier,category,count)
    return {name=name,level=level,max_level=maximum,research_unit_count=count or 100,
      enabled=true,visible_when_disabled=true,hidden=false,ignore_tech_cost_multiplier=false,
      research_unit_energy=60,research_unit_ingredients={{name="automation-science-pack",amount=1}},
      effects=effects(kind,modifier,category),prerequisites={}}
  end
  local function technology(name,level)
    return {name=name,level=level,researched=false,saved_progress=0,enabled=true,visible_when_disabled=true}
  end
  creators={
    ["weapon-shooting-speed-6"]="base", ["weapon-shooting-speed-7"]="more-infinite-research",
    ["research-speed-6"]="base", ["research-speed-7"]="more-infinite-research"}
  prototypes={technology={
    ["weapon-shooting-speed-6"]=prototype("weapon-shooting-speed-6",6,6,"gun-speed",.1,"bullet",600),
    ["weapon-shooting-speed-7"]=prototype("weapon-shooting-speed-7",7,4294967295,"gun-speed",.1,"bullet",700),
    ["research-speed-6"]=prototype("research-speed-6",6,6,"laboratory-speed",.1,nil,500),
    ["research-speed-7"]=prototype("research-speed-7",7,4294967295,"laboratory-speed",.1,nil,600)}}
  prototypes.technology["weapon-shooting-speed-7"].prerequisites["weapon-shooting-speed-6"]={name="weapon-shooting-speed-6"}
  prototypes.technology["research-speed-7"].prerequisites["research-speed-6"]={name="research-speed-6"}
  force={valid=true,index=1,name="player",research_queue={},current_research=nil,research_progress=0,
    technologies={
      ["weapon-shooting-speed-6"]=technology("weapon-shooting-speed-6",6),
      ["weapon-shooting-speed-7"]=technology("weapon-shooting-speed-7",7),
      ["research-speed-6"]=technology("research-speed-6",6),
      ["research-speed-7"]=technology("research-speed-7",7)}}
  game={tick=700,tick_paused=false,ticks_to_run=0,forces={[1]=force},technology_prototypes=prototypes.technology}
  routes={
    ["weapon-shooting-speed"]={technology="weapon-shooting-speed-7",level=7,predecessor="weapon-shooting-speed-6",owned=true,
      finite={{name="weapon-shooting-speed-6",max_level=6}}},
    ["research-speed"]={technology="research-speed-7",level=7,predecessor="research-speed-6",owned=true,
      finite={{name="research-speed-6",max_level=6}}}}
  require("platform.target").distribution_version="5.0.21062"
  history=require("runtime.native_continuation_history")

  function configured(old, changed)
    return {mod_startup_settings_changed=changed==true,mod_changes={
      ["more-infinite-research"]={old_version=old,new_version=script.active_mods["more-infinite-research"]}}}
  end

  function shifted_weapon()
    creators["weapon-shooting-speed-7"]="factorio-plus";creators["weapon-shooting-speed-8"]="more-infinite-research"
    prototypes.technology["weapon-shooting-speed-7"]=prototype("weapon-shooting-speed-7",7,7,"gun-speed",.25,"bullet",710)
    prototypes.technology["weapon-shooting-speed-8"]=prototype("weapon-shooting-speed-8",8,4294967295,"gun-speed",.25,"bullet",800)
    prototypes.technology["weapon-shooting-speed-8"].prerequisites["weapon-shooting-speed-7"]={name="weapon-shooting-speed-7"}
    force.technologies["weapon-shooting-speed-8"]=technology("weapon-shooting-speed-8",8)
    return { ["weapon-shooting-speed"]={technology="weapon-shooting-speed-8",level=8,
      predecessor="weapon-shooting-speed-7",owned=true,finite={{name="weapon-shooting-speed-7",max_level=7}}},
      ["research-speed"]=routes["research-speed"]}
  end

  function stock_base_patch_event(destination)
    local mir="more-infinite-research"
    local function detached(value)
      if type(value)~="table" then return value end
      local out={}
      for key,item in pairs(value) do out[key]=detached(item) end
      return out
    end
    script.active_mods={base="2.1.25",[mir]=destination or "5.0.21062"}
    local event=configured("5.0.21059")
    event.mod_changes.base={old_version="2.1.23",new_version="2.1.25"}
    local captured=require("compatibility.stock_base_21059_contract").snapshot()
    local terms=0
    for name,observed in pairs(captured.terms) do
      terms=terms+1
      local values=observed.flags
      local row={name=name,level=observed.level,max_level=observed.max_level,
        research_unit_count=observed.count,research_unit_count_formula=observed.formula,
        research_unit_energy=observed.energy,effects=detached(observed.effects),
        research_unit_ingredients=detached(observed.ingredients),prerequisites={},
        enabled=values.enabled.value,visible_when_disabled=values.visible_when_disabled.value,
        hidden=values.hidden.value,ignore_tech_cost_multiplier=values.ignore_tech_cost_multiplier.value}
      for prerequisite in pairs(observed.prerequisites) do row.prerequisites[prerequisite]={name=prerequisite} end
      prototypes.technology[name],creators[name]=row,observed.creator
      force.technologies[name]=technology(name,observed.level)
    end
    assert(terms==38)
    assert(captured.terms["braking-force-5"].energy==2100)
    assert(captured.terms["laser-shooting-speed-8"].formula=="1025.15625*1.5^(L-8)")
    assert(captured.terms["weapon-shooting-speed-6"].effects[3].ammo_category=="cannon-shell")
    routes={}
    for family,route in pairs(captured.routes) do
      local finite={}
      for index,stage in ipairs(route.finite) do finite[index]={name=stage.name,max_level=stage.max_level} end
      routes[family]={technology=route.technology,level=route.level,predecessor=route.predecessor,
        owned=route.owned,finite=finite}
    end
    return event
  end
'''


class NativeContinuationHistoryTests(unittest.TestCase):
    def setUp(self):
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        self.lua.globals().player_root = (ROOT / "source").as_posix()
        self.lua.execute(WORLD)

    def test_initial_snapshot_accepts_exact_terms_and_cold_load_is_read_only(self):
        self.lua.execute(r'''
          history.on_init(routes,creators)
          local saved=storage[history.key]
          assert(saved.kind=="current" and saved.snapshot.terms["weapon-shooting-speed-7"].count==700)
          assert(saved.snapshot.terms["weapon-shooting-speed-7"].effects[1].ammo_category=="bullet")
          for _=1,2 do history.on_load();assert(storage[history.key]==saved) end
          assert(history.preflight(configured("5.0.21059"),routes,creators)==nil)
        ''')

    def test_dynamic_formula_is_the_durable_term_even_when_runtime_exposes_a_count(self):
        self.lua.execute(r'''
          local source=prototypes.technology["weapon-shooting-speed-7"]
          source.research_unit_count=700
          source.research_unit_count_formula="700*2^(L-7)"
          history.on_init(routes,creators)
          local observed=storage[history.key].snapshot.terms["weapon-shooting-speed-7"]
          assert(observed.count==nil and observed.formula=="700*2^(L-7)")
          -- Factorio may expose an evaluated count for the active level next
          -- to the authored formula. That evaluation is not a fixed term.
          source.research_unit_count=11200
          assert(history.preflight(configured("5.0.21059"),routes,creators)==nil)
        ''')

    def test_legacy_saved_progress_reader_is_required_and_can_report_no_work(self):
        self.lua.execute(r'''
          script.active_mods.base="1.1.110"
          for _,technology in pairs(force.technologies) do technology.saved_progress=nil end
          force.get_saved_technology_progress=function(technology)
            assert(technology and technology.name)
            return technology.name=="weapon-shooting-speed-7" and .25 or nil
          end
          history.on_init(routes,creators)
          local plan=history.prepare(routes,creators,{"weapon-shooting-speed"})
          local row=plan.state.forces[1].rows["weapon-shooting-speed-7"]
          assert(row.saved==.25 and plan.state.forces[1].rows["weapon-shooting-speed-6"].saved==0)
        ''')
        self.setUp()
        self.lua.execute(r'''
          local technology=force.technologies["weapon-shooting-speed-7"]
          technology.saved_progress=nil
          setmetatable(technology,{__index=function(_,key)
            if key=="saved_progress" then error("unavailable") end
          end})
          local ok,message=pcall(history.on_init,routes,creators)
          -- Initialization does not inspect a force row; force-frame capture
          -- must refuse an unavailable historical saved-progress reader.
          assert(ok,message)
          ok,message=pcall(history.prepare,routes,creators,{"weapon-shooting-speed"})
          assert(not ok and tostring(message):find("saved native progress is unavailable",1,true))
        ''')

    def test_legacy_global_binding_is_durable_when_storage_is_absent(self):
        self.lua.execute(r'''
          global=storage;storage=nil
          history.on_init(routes,creators)
          local saved=global[history.key]
          assert(saved.kind=="current")
          history.on_load();assert(global[history.key]==saved)
        ''')

    def test_changed_provider_terms_refuse_before_any_history_write(self):
        self.lua.execute(r'''
          history.on_init(routes,creators)
          local saved,writes=storage[history.key],0
          setmetatable(storage,{__newindex=function(table,key,value)writes=writes+1;rawset(table,key,value)end})
          prototypes.technology["weapon-shooting-speed-6"].effects[1].modifier=.2
          local ok,message=pcall(history.preflight,configured("5.0.21059"),routes,creators)
          assert(not ok and tostring(message):find("effect, science, or research cost changed",1,true))
          assert(storage[history.key]==saved and writes==0)
        ''')

    def test_modern_optional_technology_flags_are_terms_when_the_engine_exposes_them(self):
        self.lua.execute(r'''
          local source=prototypes.technology["weapon-shooting-speed-7"]
          source.enabled=true;source.visible_when_disabled=true;source.hidden=false;source.ignore_tech_cost_multiplier=false
          history.on_init(routes,creators)
          source.hidden=true
          local ok,message=pcall(history.preflight,configured("5.0.21059"),routes,creators)
          assert(not ok and tostring(message):find("effect, science, or research cost changed",1,true))
        ''')

    def test_earlier_paid_stage_terms_cannot_change_behind_the_same_terminal(self):
        self.lua.execute(r'''
          local shifted=shifted_weapon()
          script.active_mods["factorio-plus"]="1.0.0"
          local route=shifted["weapon-shooting-speed"]
          local finite={}
          for level=1,7 do
            local name="weapon-shooting-speed-"..level
            if not prototypes.technology[name] then
              prototypes.technology[name]={name=name,level=level,max_level=level,
                enabled=true,visible_when_disabled=true,hidden=false,
                research_unit_count=100,research_unit_energy=60,
                research_unit_ingredients={{name="automation-science-pack",amount=1}},
                effects={{type="gun-speed",ammo_category="bullet",modifier=.1}},prerequisites={}}
              force.technologies[name]={name=name,level=level,researched=false,saved_progress=0,
                enabled=true,visible_when_disabled=true}
              creators[name]=level==4 and "factorio-plus" or "base"
            end
            finite[level]={name=name,max_level=level}
          end
          route.finite=finite
          history.on_init(shifted,creators)
          local earlier=force.technologies["weapon-shooting-speed-4"]
          earlier.researched=true;earlier.enabled=false
          assert(history.preflight(configured("5.0.21059"),shifted,creators)==nil)
          local prior=storage[history.key]
          prototypes.technology["weapon-shooting-speed-4"].effects[1].modifier=.2
          local ok,message=pcall(history.preflight,configured("5.0.21059"),shifted,creators)
          assert(not ok and tostring(message):find("changed without an authenticated empty preparation",1,true))
          assert(storage[history.key]==prior and earlier.researched and not earlier.enabled)
        ''')

    def test_preparation_uses_native_indexable_collections_not_plain_table_identity(self):
        self.lua.execute(r'''
          history.on_init(routes,creators)
          local actual_type=type
          type=function(value)
            if value==game.forces or value==force.technologies then return "userdata" end
            return actual_type(value)
          end
          local plan=history.prepare(routes,creators,{"weapon-shooting-speed"})
          assert(plan.kind=="prepared" and game.tick_paused)
          history.cancel();assert(not game.tick_paused)
          type=actual_type
        ''')

    def test_empty_foreign_provider_with_nondefault_flags_cannot_be_retired(self):
        self.lua.execute(r'''
          local old_prototype=prototypes.technology["weapon-shooting-speed-7"]
          local shifted=shifted_weapon()
          script.active_mods["factorio-plus"]="1.0.0"
          history.on_init(shifted,creators)
          local foreign=force.technologies["weapon-shooting-speed-7"]
          foreign.enabled=false;foreign.visible_when_disabled=false
          history.prepare(shifted,creators,{"weapon-shooting-speed"})
          local original=storage[history.key]
          -- Engine selection removes the foreign finite7 and public MIR8;
          -- its nominal7 is again created by MIR. The old flags are rights,
          -- even though the old technology never received a science unit.
          prototypes.technology["weapon-shooting-speed-7"]=old_prototype
          prototypes.technology["weapon-shooting-speed-8"]=nil
          creators["weapon-shooting-speed-7"]="more-infinite-research"
          creators["weapon-shooting-speed-8"]=nil
          force.technologies["weapon-shooting-speed-8"]=nil
          foreign.enabled=true;foreign.visible_when_disabled=true
          script.active_mods["factorio-plus"]=nil
          local event=configured("5.0.21059")
          event.mod_changes["factorio-plus"]={old_version="1.0.0",new_version=nil}
          local ok,message=pcall(history.preflight,event,routes,creators)
          assert(not ok and tostring(message):find("non-default or unknown force flags",1,true),tostring(message))
          assert(storage[history.key]==original and game.tick_paused)
        ''')

    def test_preparation_authenticates_empty_original_and_returns_only_prepared_family(self):
        self.lua.execute(r'''
          history.on_init(routes,creators)
          local prepared=history.prepare(routes,creators,{"weapon-shooting-speed"})
          assert(game.tick_paused and prepared.prepared_families["weapon-shooting-speed"]
            and not prepared.prepared_families["research-speed"])
          local source=storage[history.key]
          script.active_mods["more-infinite-research"]="5.0.21060"
          local current=shifted_weapon()
          local plan=history.preflight(configured("5.0.21059"),current,creators)
          assert(plan.kind=="prepared" and plan.prepared_families["weapon-shooting-speed"])
          assert(storage[history.key]==source)
          history.apply(plan)
          assert(storage[history.key].kind=="current" and storage[history.key].snapshot.routes["weapon-shooting-speed"].level==8
            and game.tick_paused==false)
        ''')

    def test_prepared_provider_addition_admits_only_uninvested_new_forces(self):
        self.lua.execute(r'''
          local unrelated=force.technologies["research-speed-6"]
          force.research_queue={unrelated};force.current_research=unrelated;force.research_progress=.42
          history.on_init(routes,creators)
          history.prepare(routes,creators,{"weapon-shooting-speed"})
          local source=storage[history.key]
          script.active_mods["more-infinite-research"]="5.0.21060"
          script.active_mods["factorio-plus"]="2.12.6"
          local current=shifted_weapon()
          local event=configured("5.0.21059")
          event.mod_changes["factorio-plus"]={new_version="2.12.6"}
          local function row(name,level)
            return {name=name,level=level,researched=false,saved_progress=0,enabled=false,visible_when_disabled=false}
          end
          local seven=row("weapon-shooting-speed-7",7);local eight=row("weapon-shooting-speed-8",8)
          local new={valid=true,index=2,name="new-provider-force",research_queue={},research_progress=0,
            technologies={[seven.name]=seven,[eight.name]=eight}}
          game.forces[2]=new
          local function refused(message)
            local ok,error=pcall(history.preflight,event,current,creators)
            assert(not ok and tostring(error):find(message,1,true),tostring(error))
            assert(storage[history.key]==source and game.tick_paused)
          end
          eight.level=9;refused("has research or queued work: new-provider-force/weapon-shooting-speed-8");eight.level=8
          seven.researched=true;refused("has research or queued work: new-provider-force/weapon-shooting-speed-7");seven.researched=false
          eight.saved_progress=.25;refused("has research or queued work: new-provider-force/weapon-shooting-speed-8");eight.saved_progress=0
          new.research_queue={eight};new.current_research=eight
          refused("has research or queued work: new-provider-force/weapon-shooting-speed-8")
          new.research_queue={};new.current_research=nil
          force.name="changed-prior-force";refused("prepared native queue or progress changed");force.name="player"
          game.forces[1]=nil;refused("prepared native queue or progress changed");game.forces[1]=force
          local plan=history.preflight(event,current,creators)
          assert(plan.kind=="prepared" and storage[history.key]==source)
          local roster=history.prepared_new_forces(plan)
          assert(roster[2]=="new-provider-force" and roster[1]==nil)
          roster[2]="other";assert(history.prepared_new_forces(plan)[2]=="new-provider-force")
          history.apply(plan)
          assert(game.forces[1]==force and force.research_queue[1]==unrelated and force.research_progress==.42)
          assert(game.forces[2]==new and not seven.enabled and not seven.visible_when_disabled and not eight.enabled)
          assert(storage[history.key].kind=="current" and not game.tick_paused)
        ''')

    def test_unchanged_prepared_route_can_authenticate_an_uninvested_new_force(self):
        self.lua.execute(r'''
          history.on_init(routes,creators)
          local event=configured("5.0.21059")
          assert(next(history.prepared_new_forces(history.preflight(event,routes,creators)))==nil)
          history.prepare(routes,creators,{"weapon-shooting-speed"})
          local function row(name,level)
            return {name=name,level=level,researched=false,saved_progress=0,enabled=true,visible_when_disabled=true}
          end
          local six=row("weapon-shooting-speed-6",6);local seven=row("weapon-shooting-speed-7",7)
          game.forces[2]={valid=true,index=2,name="new-unrelated-provider-force",research_queue={},research_progress=0,
            technologies={[six.name]=six,[seven.name]=seven}}
          local plan=history.preflight(event,routes,creators)
          assert(plan.kind=="held" and next(history.prepared_families(plan))==nil)
          assert(history.prepared_new_forces(plan)[2]=="new-unrelated-provider-force")
          history.apply(plan);assert(not game.tick_paused)
        ''')

    def test_cancel_restores_the_original_pause_and_does_not_claim_a_changed_family(self):
        self.lua.execute(r'''
          history.on_init(routes,creators)
          history.prepare(routes,creators,{"weapon-shooting-speed"})
          assert(history.is_prepared_family("weapon-shooting-speed") and not history.is_prepared_family("research-speed"))
          history.cancel()
          assert(storage[history.key].kind=="current" and game.tick_paused==false
            and not history.is_prepared_family("weapon-shooting-speed"))
          assert(next(history.prepared_families({kind="held",prepared_families={"weapon-shooting-speed"}}))==nil)
        ''')

    def test_shared_recovery_command_authenticates_parses_and_catches_before_writing(self):
        self.lua.execute(r'''
          local messages={};local player={valid=true,admin=true,print=function(message)messages[#messages+1]=message end}
          game.get_player=function(index)return index==1 and player or nil end
          history.on_init(routes,creators)
          assert(history.command({player_index=1,parameter="prepare weapon-shooting-speed, research-speed"},function(selected)
            assert(#selected==2 and selected[1]=="weapon-shooting-speed" and selected[2]=="research-speed")
            return history.prepare(routes,creators,selected)
          end))
          assert(game.tick_paused and history.is_prepared_family("weapon-shooting-speed"))
          assert(history.command({player_index=1,parameter="cancel"},function()error("cancel must not prepare")end))
          assert(not game.tick_paused and storage[history.key].kind=="current")
          local saved=storage[history.key]
          assert(not history.command({player_index=1,parameter="prepare weapon-shooting-speed"},function()error("adverse source")end))
          assert(storage[history.key]==saved and messages[#messages]:find("refused",1,true))
          player.admin=false
          assert(not history.command({player_index=1,parameter="prepare"},function()error("untrusted caller")end))
          assert(storage[history.key]==saved and messages[#messages]:find("administrator",1,true))
          local server_log={};log=function(message)server_log[#server_log+1]=message end
          assert(history.command({parameter="prepare weapon-shooting-speed"},function(selected)
            return history.prepare(routes,creators,selected)
          end))
          assert(game.tick_paused and server_log[#server_log]:find("preparation recorded; the game is paused",1,true))
          assert(history.command({parameter="cancel"},function()error("cancel must not prepare")end))
          assert(not game.tick_paused and server_log[#server_log]:find("cancelled",1,true))
        ''')

    def test_restore_dedicated_command_requires_admin_force_and_no_active_preparation(self):
        self.lua.execute(r"""
          local logged,calls={},0
          local player={valid=true,admin=false,print=function(msg)logged[#logged+1]=msg end}
          game.get_player=function(index)return index==1 and player or nil end
          log=function(msg)logged[#logged+1]=msg end
          local function unexpected()error("prepare called")end
          local function restore(id,force_name)
            assert(id=="recipe-prod-research_rocket_shooting_speed-1" and force_name=="test force")
            calls=calls+1
            return true
          end
          history.on_init(routes,creators)
          local parameters="restore-dedicated recipe-prod-research_rocket_shooting_speed-1 test force"
          local event={player_index=1,parameter=parameters}
          assert(not history.command(event,unexpected,restore) and calls==0)
          player.admin=true
          assert(not history.command({parameter="restore-dedicated tech"},unexpected,restore) and calls==0)
          assert(not history.command(event,unexpected) and calls==0,"reduced edition accepted restore")
          history.prepare(routes,creators,{"weapon-shooting-speed"})
          assert(not history.command(event,unexpected,restore) and calls==0)
          assert(game.tick_paused and history.is_prepared_family("weapon-shooting-speed"))
          history.cancel()
          local unchanged=storage[history.key]
          assert(history.command(event,unexpected,restore) and calls==1)
          assert(history.command({parameter=parameters},unexpected,restore) and calls==2)
          assert(storage[history.key]==unchanged and logged[#logged]:find("MIR restored",1,true))
        """)

    def test_preparation_preserves_completed_retained_finite_rows_and_rejects_drift_or_new_work(self):
        self.lua.execute(r'''
          history.on_init(routes,creators)
          local finite=force.technologies["weapon-shooting-speed-6"]
          finite.researched=true;finite.level=6;finite.enabled=false;finite.visible_when_disabled=false
          history.prepare(routes,creators,{"weapon-shooting-speed"})
          script.active_mods["more-infinite-research"]="5.0.21060"
          local current=shifted_weapon()
          local plan=history.preflight(configured("5.0.21059"),current,creators)
          assert(plan.kind=="prepared")
        ''')
        self.setUp()
        self.lua.execute(r'''
          history.on_init(routes,creators)
          local finite=force.technologies["weapon-shooting-speed-6"]
          finite.researched=true;finite.level=6;finite.enabled=false;finite.visible_when_disabled=false
          history.prepare(routes,creators,{"weapon-shooting-speed"})
          script.active_mods["more-infinite-research"]="5.0.21060"
          local current=shifted_weapon();finite.enabled=true
          local ok,message=pcall(history.preflight,configured("5.0.21059"),current,creators)
          assert(not ok and tostring(message):find("retained native continuation state changed",1,true))
        ''')
        self.setUp()
        self.lua.execute(r'''
          history.on_init(routes,creators)
          history.prepare(routes,creators,{"weapon-shooting-speed"})
          script.active_mods["more-infinite-research"]="5.0.21060"
          local current=shifted_weapon();force.technologies["weapon-shooting-speed-8"].level=9
          local ok,message=pcall(history.preflight,configured("5.0.21059"),current,creators)
          assert(not ok and tostring(message):find("has research or queued work",1,true))
        ''')

    def test_preparation_records_paid_old_rows_but_refuses_to_replace_them(self):
        for case in ("level", "queued"):
            with self.subTest(case=case):
                self.lua = LuaRuntime(unpack_returned_tuples=True)
                self.lua.globals().player_root = (ROOT / "source").as_posix()
                self.lua.execute(WORLD)
                if case == "level":
                    self.lua.execute('force.technologies["weapon-shooting-speed-7"].level=8')
                else:
                    self.lua.execute(r'''
                      force.research_queue={force.technologies["weapon-shooting-speed-7"]}
                      force.current_research=force.technologies["weapon-shooting-speed-7"]
                    ''')
                self.lua.execute(r'''
                  history.on_init(routes,creators)
                  local prepared=history.prepare(routes,creators,{"weapon-shooting-speed"})
                  assert(storage[history.key]==prepared.state and game.tick_paused)
                  script.active_mods["more-infinite-research"]="5.0.21060"
                  local current=shifted_weapon()
                  local ok,message=pcall(history.preflight,configured("5.0.21059"),current,creators)
                  assert(not ok and tostring(message):find("has research or queued work",1,true))
                  assert(storage[history.key]==prepared.state)
                ''')

    def test_preparation_rejects_a_queue_or_clock_change_after_pause(self):
        self.lua.execute(r'''
          history.on_init(routes,creators)
          history.prepare(routes,creators,{"weapon-shooting-speed"})
          script.active_mods["more-infinite-research"]="5.0.21060"
          local current=shifted_weapon()
          game.tick=701
          local ok,message=pcall(history.preflight,configured("5.0.21059"),current,creators)
          assert(not ok and tostring(message):find("was stepped",1,true))
        ''')
        self.setUp()
        self.lua.execute(r'''
          history.on_init(routes,creators)
          history.prepare(routes,creators,{"weapon-shooting-speed"})
          script.active_mods["more-infinite-research"]="5.0.21060"
          local current=shifted_weapon()
          local other={name="unrelated",level=1,saved_progress=0}
          force.research_queue={other};force.current_research=other
          local ok,message=pcall(history.preflight,configured("5.0.21059"),current,creators)
          assert(not ok and tostring(message):find("queue or progress changed",1,true))
        ''')

    def test_exact_5059_scope_is_adopted_once_but_shifted_scope_is_not(self):
        self.lua.execute(r'''
          script.active_mods["more-infinite-research"]="5.0.21060"
          local ok,message=pcall(history.preflight,configured("5.0.21060"),routes,creators)
          assert(not ok and tostring(message):find("previous native continuation route is unknown",1,true))
          local plan=history.preflight(configured("5.0.21059"),routes,creators)
          assert(plan.kind=="adopt" and storage[history.key]==nil)
          history.apply(plan)
          assert(storage[history.key].kind=="current")
        ''')
        self.setUp()
        self.lua.execute(r'''
          script.active_mods["more-infinite-research"]="5.0.21060"
          script.active_mods["factorio-plus"]="2.12.6"
          local current=shifted_weapon()
          local ok,message=pcall(history.preflight,configured("5.0.21059"),current,creators)
          assert(not ok and tostring(message):find("previous native continuation route is unknown",1,true))
        ''')

    def test_first_marker_adoption_refuses_a_removed_unknown_provider(self):
        self.lua.execute(r'''
          script.active_mods["more-infinite-research"]="5.0.21060"
          local event={mod_startup_settings_changed=false,mod_changes={
            ["more-infinite-research"]={old_version="5.0.21059",new_version="5.0.21060"},
            ["factorio-plus"]={old_version="2.12.6",new_version=nil}}}
          require=function() error("Factorio forbids require during a configuration callback") end
          local ok,message=pcall(history.preflight,event,routes,creators)
          assert(not ok and tostring(message):find("mod selection changed before MIR recorded native research history",1,true))
          assert(tostring(message):find("factorio-plus 2.12.6 -> absent",1,true),tostring(message))
          assert(tostring(message):find("Upgrade only MIR first",1,true),tostring(message))
          assert(storage[history.key]==nil)
        ''')

    def test_exact_5059_stock_base_patch_adopts_5062_history_without_touching_paid_work(self):
        self.lua.execute(r'''
          local event=stock_base_patch_event()
          assert(script.active_mods["more-infinite-research"]=="5.0.21062")
          local weapon=force.technologies["weapon-shooting-speed-7"]
          local laboratory=force.technologies["research-speed-7"]
          laboratory.saved_progress=0.25
          laboratory.enabled=false
          weapon.level=8
          force.current_research=weapon
          force.research_queue={weapon,weapon}
          force.research_progress=0.4
          local original_queue=force.research_queue
          local plan=history.preflight(event,routes,creators)
          assert(plan.kind=="adopt" and storage[history.key]==nil)
          history.apply(plan)
          assert(storage[history.key].snapshot.routes["weapon-shooting-speed"].technology==weapon.name)
          assert(force.current_research==weapon and weapon.level==8 and force.research_progress==0.4)
          assert(force.research_queue==original_queue and #original_queue==2)
          assert(laboratory.saved_progress==0.25 and laboratory.enabled==false)
        ''')

    def test_stock_base_patch_adopts_a_later_unchanged_f210_patch(self):
        self.lua.execute(r'''
          require("platform.target").distribution_version="5.0.21099"
          local plan=history.preflight(stock_base_patch_event("5.0.21099"),routes,creators)
          assert(plan.kind=="adopt" and storage[history.key]==nil)
        ''')

    def test_stock_base_patch_matches_science_by_identity_and_keeps_live_order(self):
        self.lua.execute(r'''
          local event=stock_base_patch_event()
          local science=prototypes.technology["braking-force-1"].research_unit_ingredients
          assert(science[2].name=="chemical-science-pack" and science[3].name=="logistic-science-pack")
          science[2],science[3]=science[3],science[2]
          local plan=history.preflight(event,routes,creators)
          assert(plan.kind=="adopt" and storage[history.key]==nil)
          assert(plan.snapshot.terms["braking-force-1"].ingredients[2].name=="logistic-science-pack")
          local witness=require("compatibility.stock_base_21059_contract").snapshot()
          assert(witness.terms["braking-force-1"].ingredients[2].name=="chemical-science-pack")
          history.apply(plan)
          assert(history.preflight({mod_startup_settings_changed=false,mod_changes={}},routes,creators)==nil)
        ''')

    def test_stock_base_patch_refuses_other_history_and_prototype_migrations(self):
        for opposing_case in (
            'script.active_mods["external-mod"]="1.0.0"',
            'event.mod_changes["removed-provider"]={old_version="1.0.0"}',
            'event.mod_changes.base.old_version="2.1.24"',
            'event.mod_changes["more-infinite-research"].old_version="5.0.21058"',
            'script.active_mods["more-infinite-research"]="5.0.21061";event.mod_changes["more-infinite-research"].new_version="5.0.21061"',
            'script.active_mods["more-infinite-research"]="5.1.21000";event.mod_changes["more-infinite-research"].new_version="5.1.21000"',
            'script.active_mods["more-infinite-research"]="5.0.20062";event.mod_changes["more-infinite-research"].new_version="5.0.20062"',
            'event.mod_startup_settings_changed=true',
            'require("platform.target").id="f200"',
            'require("platform.target").distribution_version="5.0.21063"',
            'event.migrations={technology={["weapon-shooting-speed-6"]=""}}',
            'routes["laser-shooting-speed"]=nil',
            'creators["weapon-shooting-speed-6"]="other-mod"',
            'prototypes.technology["braking-force-5"].research_unit_count=451',
            'prototypes.technology["laser-shooting-speed-8"].research_unit_count_formula="1025.15625*1.5^(L-7)"',
            'prototypes.technology["research-speed-6"].research_unit_ingredients[1].amount=2',
            'prototypes.technology["braking-force-1"].research_unit_ingredients[2].name="military-science-pack"',
            'prototypes.technology["weapon-shooting-speed-6"].effects[3].modifier=1.6',
            'prototypes.technology["weapon-shooting-speed-7"].prerequisites.unexpected={name="unexpected"}',
            'prototypes.technology["inserter-capacity-bonus-8"].hidden=true',
        ):
            with self.subTest(opposing_case=opposing_case):
                self.setUp()
                self.lua.execute(r'''
                  local event=stock_base_patch_event()
                ''' + opposing_case + r'''
                  local ok,message=pcall(history.preflight,event,routes,creators)
                  assert(not ok and tostring(message):find("mod selection changed before MIR recorded",1,true),
                    tostring(message))
                  assert(storage[history.key]==nil)
                ''')

    def test_legacy_se_missing_history_names_observed_predicate_and_recovery(self):
        self.lua.execute(r'''
          require("platform.target").id="f200"
          script.active_mods={base="2.0.77",["space-exploration"]="0.7.57",["more-infinite-research"]="5.0.20062"}
          local old="4.7.20002"
          local function refuses(event, selected, reason)
            local ok,message=pcall(history.preflight,event,selected,creators)
            assert(not ok and storage[history.key]==nil, tostring(message))
            assert(message:find(reason,1,true),message)
            assert(message:find(old.."->5.0.20062",1,true),message)
            assert(message:find("#updating-a-space-exploration-save-using-local-preparation",1,true),message)
            assert(message:find("marker=absent",1,true),message)
          end
          refuses(configured(old,true),routes,"startup_changed=true, marker=absent, predicate=startup-terms-unverified")
          refuses(configured(old,false),shifted_weapon(),"startup_changed=false, marker=absent, predicate=unrecognized-route/weapon-shooting-speed")
        ''')

    def test_space_exploration_recovery_retains_the_bridge_setting_declaration(self):
        self.lua.execute(r'''
          require("platform.target").id="f200"
          mods={base="2.0.77",["space-exploration"]="0.7.57",["more-infinite-research"]="5.0.20062"}
          local observed
          data={extend=function(_,rows)
            for _,entry in ipairs(rows) do
              if entry.name=="mir-max-level-worker-robots-speed" then
                assert(observed==nil,"worker speed cap declared twice")
                observed=entry
              end
            end
          end}
          dofile(player_root.."/settings.lua")
          -- The published 5.0.20059 handoff already has this declaration.
          -- An order-only change is sufficient to spoil first adoption.
          assert(observed and observed.setting_type=="startup" and observed.type=="int-setting")
          assert(observed.minimum_value==0 and observed.maximum_value==2147483647 and observed.default_value==0)
          assert(observed.order=="b-050-worker-robot-speed-base-worker-robots-speed-4",
            "requalify the legacy Space Exploration handoff after changing this startup order")
        ''')

    def test_first_install_is_not_authority_for_simultaneous_provider_change(self):
        self.lua.execute(r'''
          script.active_mods["more-infinite-research"]="5.0.21060"
          local event={mod_startup_settings_changed=false,mod_changes={
            ["more-infinite-research"]={new_version="5.0.21060"},
            ["foreign-research"]={old_version="1.2.3"}}}
          local ok,message=pcall(history.preflight,event,routes,creators)
          assert(not ok and tostring(message):find("mod selection changed before MIR recorded native research history",1,true),tostring(message))
          assert(storage[history.key]==nil)
          event.mod_changes["foreign-research"]={new_version="1.2.3"}
          script.active_mods["foreign-research"]="1.2.3"
          ok,message=pcall(history.preflight,event,routes,creators)
          assert(not ok and tostring(message):find("mod selection changed before MIR recorded native research history",1,true),tostring(message))
          assert(storage[history.key]==nil)
          event.mod_changes["foreign-research"]=nil
          assert(history.preflight(event,routes,creators).kind=="fresh")
        ''')

    def test_intentional_mir_tuning_cannot_hide_a_changed_external_mod_version(self):
        self.lua.execute(r'''
          history.on_init(routes,creators)
          prototypes.technology["weapon-shooting-speed-7"].research_unit_count=710
          local event={mod_startup_settings_changed=true,mod_changes={}}
          assert(history.preflight(event,routes,creators).kind=="refresh")
          event.mod_changes["foreign-editor"]={old_version="1.0.0",new_version="1.0.1"}
          script.active_mods["foreign-editor"]="1.0.1"
          local ok,message=pcall(history.preflight,event,routes,creators)
          assert(not ok and tostring(message):find("without an authenticated",1,true))
        ''')

    def test_existing_marker_refuses_when_a_destination_removes_every_route(self):
        self.lua.execute(r'''
          history.on_init(routes,creators)
          local saved=storage[history.key]
          script.active_mods["more-infinite-research"]="5.0.21060"
          local event={mod_startup_settings_changed=false,mod_changes={
            ["more-infinite-research"]={old_version="5.0.21059",new_version="5.0.21060"},
            ["factorio-plus"]={old_version="2.12.6",new_version=nil}}}
          local ok,message=pcall(history.preflight,event,nil,creators)
          assert(not ok and tostring(message):find("native route",1,true))
          assert(storage[history.key]==saved)
        ''')

    def test_playable_omission_and_return_do_not_infer_old_progress_or_touch_the_other_queue(self):
        self.lua.execute(r'''
          local family, name = "weapon-shooting-speed", "weapon-shooting-speed-7"
          local other = force.technologies["research-speed-7"]
          local old = force.technologies[name]
          old.level, old.saved_progress = 8, .35
          force.current_research, force.research_progress = other, .42
          force.research_queue = {other, old}
          history.on_init(routes, creators)
          local original = storage[history.key]
          local endpoint, prototype, creator = routes[family], prototypes.technology[name], creators[name]
          -- Model what is still visible when a provider change removes a prototype before the callback.
          routes[family], prototypes.technology[name], creators[name] = nil, nil, nil
          force.technologies[name], force.research_queue[2] = nil, nil
          local function changed(before, after)
            local event = {mod_changes={provider={old_version=before, new_version=after}}}
            local previous = storage[history.key]
            local plan = history.preflight(event, routes, creators, true)
            assert(storage[history.key] == previous)
            assert(plan.kind == "current-only" and plan.notice.code == "continuation-terms-changed")
            local unknown = history.unknown_families(plan)
            assert(unknown[family] and not unknown["research-speed"])
            history.apply(plan)
            for _ = 1, 2 do
              history.on_load()
              assert(history.historical_unknown_families()[family])
              assert(not history.historical_unknown_families()["research-speed"])
              assert(force.current_research == other and force.research_progress == .42)
              assert(#force.research_queue == 1 and force.research_queue[1] == other)
            end
          end
          changed("1.0.0", "1.1.0")
          assert(original.snapshot.routes[family] and not storage[history.key].snapshot.routes[family])
          assert(not force.technologies[name])
          routes[family], prototypes.technology[name], creators[name] = endpoint, prototype, creator
          local returned = {name=name, level=7, researched=false, saved_progress=0, enabled=true}
          force.technologies[name] = returned
          changed("1.1.0", "1.2.0")
          assert(force.technologies[name] == returned and returned.level == 7 and returned.saved_progress == 0)
          assert(history.preflight({mod_changes={}}, routes, creators, true) == nil)
          assert(history.historical_unknown_families()[family])
        ''')

    def test_exact_worker_bridges_defer_until_the_existing_reader_authenticates_them(self):
        self.lua.execute(r'''
          history.set_established_worker_bridge(function(event) return event.bridge end)
          script.active_mods["more-infinite-research"]="5.0.21060"
          local event={mod_startup_settings_changed=false,bridge="f110-prepared",mod_changes={
            ["more-infinite-research"]={old_version="5.0.11059",new_version="5.0.21060"},
            base={old_version="1.1.110",new_version="2.1.24"}}}
          local deferred=history.preflight(event,routes,creators)
          assert(deferred.kind=="deferred-worker-bridge" and storage[history.key]==nil)
          local ok=pcall(history.authorize_deferred,deferred,{record={producer={kind="f110-prepared-default"}}})
          assert(not ok,"a checkpoint-free F110 bridge cannot claim present terms")
          local plan=history.authorize_deferred(deferred,{checkpoint={},record={producer={kind="f110-prepared-default"}}})
          assert(plan.kind=="adopt" and storage[history.key]==nil)
          history.apply(plan);assert(storage[history.key].kind=="current")
        ''')
        for bridge, producer in (("published473-f200", "published473-default"),
                                 ("published473-f210", "published473-idle-default")):
            with self.subTest(bridge=bridge):
                self.setUp()
                old_version = "4.7.20003" if bridge.endswith("f200") else "4.7.21003"
                self.lua.execute(r'''
                  local bridge_kind="__BRIDGE__";local producer_kind="__PRODUCER__";local old_version="__OLD__"
                  history.set_established_worker_bridge(function() return bridge_kind end)
                  script.active_mods["more-infinite-research"]="5.0.21060"
                  local deferred=history.preflight({mod_startup_settings_changed=false,bridge=bridge_kind,mod_changes={
                    ["more-infinite-research"]={old_version=old_version,new_version="5.0.21060"}}},routes,creators)
                  assert(deferred.kind=="deferred-worker-bridge")
                  local plan=history.authorize_deferred(deferred,{record={producer={kind=producer_kind}}})
                  assert(plan.kind=="adopt")
                '''.replace("__BRIDGE__", bridge).replace("__PRODUCER__", producer).replace("__OLD__", old_version))

    def test_deferred_worker_bridge_does_not_bypass_a_provider_selection_change(self):
        self.lua.execute(r'''
          history.set_established_worker_bridge(function(event)
            return event.mod_changes["factorio-plus"]==nil and "f110-prepared" or nil
          end)
          script.active_mods["more-infinite-research"]="5.0.21060"
          local event={mod_startup_settings_changed=false,mod_changes={
            ["more-infinite-research"]={old_version="5.0.11059",new_version="5.0.21060"},
            base={old_version="1.1.110",new_version="2.1.24"},
            ["factorio-plus"]={old_version="2.12.6",new_version=nil}}}
          local ok,message=pcall(history.preflight,event,routes,creators)
          assert(not ok and tostring(message):find("mod selection changed before MIR recorded native research history",1,true))
          assert(storage[history.key]==nil)
        ''')

    def test_deferred_worker_bridge_refuses_a_new_shifted_native_route(self):
        self.lua.execute(r'''
          history.set_established_worker_bridge(function() return "f110-prepared" end)
          script.active_mods["more-infinite-research"]="5.0.21060"
          local shifted=shifted_weapon()
          local event={mod_startup_settings_changed=false,mod_changes={
            ["more-infinite-research"]={old_version="5.0.11059",new_version="5.0.21060"},
            base={old_version="1.1.110",new_version="2.1.24"}}}
          local ok,message=pcall(history.preflight,event,shifted,creators)
          assert(not ok and tostring(message):find("mod selection changed before MIR recorded native research history",1,true))
          assert(storage[history.key]==nil)
        ''')

    def test_reduced_routes_observe_actual_shifted_endpoint_and_finite_cap(self):
        self.lua.execute(r'''
          function install_reduced(id, shifted)
            local rows=require("compatibility.historical_continuations").for_target(id).rows
            prototypes.technology={};force.technologies={};force.research_queue={};force.current_research=nil;force.research_progress=0
            local function technology_row(name,level)
              return {name=name,level=level,researched=false,saved_progress=0,enabled=true,visible_when_disabled=true}
            end
            for _,row in ipairs(rows) do
              local laser=row.id:match("^laser")
              local category=laser and (id=="f100" and "laser-turret" or "laser") or row.family=="weapon-shooting-speed" and "bullet" or nil
              local effect={type=laser and "gun-speed" or row.family=="research-speed" and "laboratory-speed" or "train-braking-force-bonus",modifier=.1}
              if category then effect.ammo_category=category end
              local prefix=assert(row.id:match("^(.*%-)%d+$"))
              local endpoint=shifted and row.family=="weapon-shooting-speed" and row.level+1 or row.level
              for level=1,endpoint do
                local name=level==row.level and row.id or prefix..level
                local maximum=level
                if level==endpoint then maximum=12 end
                local prerequisites={}
                if level>1 then prerequisites[prefix..(level-1)]={name=prefix..(level-1)} end
                local stage_effect=effect
                if shifted and row.family=="weapon-shooting-speed" and level>=row.level then
                  stage_effect={type="gun-speed",ammo_category="bullet",modifier=.25}
                end
                prototypes.technology[name]={name=name,level=level,max_level=maximum,research_unit_count=100,
                  research_unit_energy=60,research_unit_ingredients={{name="automation-science-pack",amount=1}},
                  effects={stage_effect},prerequisites=prerequisites}
                force.technologies[name]=technology_row(name,level)
              end
            end
          end
          install_reduced("f110",true);script.active_mods["more-infinite-research"]="5.0.11060"
          history.reduced_on_init("f110")
          local route=storage[history.key].snapshot.routes["weapon-shooting-speed"]
          assert(route.technology=="weapon-shooting-speed-8" and route.level==8 and route.owned==false
            and route.predecessor=="weapon-shooting-speed-7")
          assert(route.finite[#route.finite].name=="weapon-shooting-speed-7"
            and route.finite[#route.finite].max_level==7)
          assert(storage[history.key].snapshot.terms["weapon-shooting-speed-8"].max_level==12)
          assert(history.reduced_preflight(configured("5.0.11060"),"f110")==nil)

          -- A same-name extension cannot retire a paid level. A reduction
          -- needs the paused source frame and the actual retained row.
          script.active_mods.base="1.1.110"
          force.get_saved_technology_progress=function(technology)return technology.saved_progress end
          local native=prototypes.technology["weapon-shooting-speed-8"]
          local actual=force.technologies["weapon-shooting-speed-8"]
          actual.level=10;actual.saved_progress=.25
          local event={mod_startup_settings_changed=true,mod_changes={}}
          native.max_level=14
          local extension=history.reduced_preflight(event,"f110")
          assert(extension.kind=="refresh");history.apply(extension)
          native.max_level=12
          local ok,message=pcall(history.reduced_preflight,event,"f110")
          assert(not ok and tostring(message):find("without an authenticated",1,true))
          native.max_level=14;history.reduced_prepare("f110",{"weapon-shooting-speed"})
          native.max_level=12
          local preserved=history.reduced_preflight(event,"f110")
          assert(preserved.kind=="prepared");history.apply(preserved)
          assert(not game.tick_paused and actual.level==10 and actual.saved_progress==.25)
          history.reduced_prepare("f110",{"weapon-shooting-speed"})
          native.max_level=9;actual.level=9 -- native clamping is not preserved work
          ok,message=pcall(history.reduced_preflight,event,"f110")
          assert(not ok and tostring(message):find("has research or queued work",1,true),tostring(message))
        ''')

    def test_reduced_f100_marker_allows_only_the_canonical_f110_laser_rename(self):
        self.lua.execute(r'''
          -- `install_reduced` is intentionally a complete direct-prefix
          -- model: the runtime reader must see every actual finite stage.
          function install_reduced(id)
            local rows=require("compatibility.historical_continuations").for_target(id).rows
            prototypes.technology={};force.technologies={};force.research_queue={};force.current_research=nil;force.research_progress=0
            local function technology_row(name,level)
              return {name=name,level=level,researched=false,saved_progress=0,enabled=true,visible_when_disabled=true}
            end
            for _,row in ipairs(rows) do
              local prefix=assert(row.id:match("^(.*%-)%d+$"))
              local laser=row.id:match("^laser")
              local category=laser and (id=="f100" and "laser-turret" or "laser") or row.family=="weapon-shooting-speed" and "bullet" or nil
              local effect={type=laser and "gun-speed" or row.family=="research-speed" and "laboratory-speed" or "train-braking-force-bonus",modifier=.1}
              if category then effect.ammo_category=category end
              for level=1,row.level do
                local name=level==row.level and row.id or prefix..level
                local prerequisites={}
                if level>1 then prerequisites[prefix..(level-1)]={name=prefix..(level-1)} end
                prototypes.technology[name]={name=name,level=level,max_level=level==row.level and 12 or level,
                  research_unit_count=100,research_unit_energy=60,
                  research_unit_ingredients={{name="automation-science-pack",amount=1}},effects={effect},prerequisites=prerequisites}
                force.technologies[name]=technology_row(name,level)
              end
            end
          end
          local mir="more-infinite-research"
          local target=require("platform.target")
          local function transition(source,destination,recorded,base_prerequisites)
            storage[history.key]=nil
            if recorded then
              install_reduced("f100")
              if base_prerequisites then
                prototypes.technology["laser-turret-speed-1"].prerequisites={
                  ["laser-turrets"]={name="laser-turrets"}}
              end
              target.id,target.distribution_version="f100",source
              script.active_mods={base="1.0.0",[mir]=source}
              history.reduced_on_init("f100")
            end
            install_reduced("f110")
            if base_prerequisites then
              prototypes.technology["laser-shooting-speed-1"].prerequisites={
                laser={name="laser"}, ["military-science-pack"]={name="military-science-pack"}}
            end
            target.id,target.distribution_version="f110",destination
            script.active_mods={base="1.1.110",[mir]=destination}
            local row=force.technologies["laser-shooting-speed-8"]
            row.level,row.researched,row.saved_progress=9,true,.25
            force.research_queue={row}
            return {mod_startup_settings_changed=false,mod_changes={
              [mir]={old_version=source,new_version=destination},
              base={old_version="1.0.0",new_version="1.1.110"}}},row
          end
          for _,versions in ipairs({
            {"5.0.10065","5.0.11065"},
            {"5.0.10065","5.1.11000"},
            {"5.1.10000","5.1.11000"},
            {"5.0.10065","5.0.11066",true},
            {"5.0.10065","5.1.11000",true},
          }) do
            local event,row=transition(versions[1],versions[2],true,versions[3])
            local plan=history.reduced_preflight(event,"f110")
            assert(plan.kind=="reduced-canonical-laser")
            history.apply(plan)
            assert(storage[history.key].snapshot.target=="f110")
            assert(force.research_queue[1]==row and row.level==9 and row.researched and row.saved_progress==.25)
          end

          -- Published F100 saves have no .60 marker. The existing F100->F110
          -- migration remains authoritative; history records only the
          -- destination surface after it, never an invented F100 term.
          for _,destination in ipairs({"5.0.11060","5.1.11000"}) do
            local event,row=transition("5.0.10059",destination,false)
            local adopted=history.reduced_preflight(event,"f110")
            assert(adopted.kind=="reduced-historical-adopt")
            history.apply(adopted)
            assert(storage[history.key].snapshot.target=="f110")
            assert(force.research_queue[1]==row and row.level==9 and row.saved_progress==.25)
          end

          local function held(source,destination,recorded,alter,code,base_prerequisites)
            local event,row=transition(source,destination,recorded,base_prerequisites)
            alter(event)
            local prior=storage[history.key]
            local plan=history.reduced_preflight(event,"f110",true)
            assert(plan.kind=="current-only" and plan.notice.code==code)
            assert(storage[history.key]==prior and force.research_queue[1]==row and row.saved_progress==.25)
          end
          local changed_terms="continuation-terms-changed"
          local missing_history="continuation-provider-history-missing"
          local function no_change() end
          held("5.0.10065","5.2.11000",true,no_change,changed_terms)
          held("5.1.10000","5.0.11065",true,no_change,changed_terms)
          held("5.1.10002","5.1.11001",true,no_change,changed_terms)
          held("5.0.10065","5.1.11000",true,function() target.distribution_version="5.1.11001" end,changed_terms)
          held("5.0.10065","5.1.11000",true,function() target.id="f100" end,changed_terms)
          held("5.0.10065","5.1.11000",true,function()
            prototypes.technology["laser-shooting-speed-8"].research_unit_energy=61
          end,changed_terms)
          local function base_opponent(alter)
            held("5.0.10065","5.1.11000",true,alter,changed_terms,true)
          end
          base_opponent(function(event) event.mod_changes.base=nil end)
          base_opponent(function(event) event.mod_changes.base.old_version="1.0.1" end)
          base_opponent(function()
            prototypes.technology["laser-shooting-speed-1"].prerequisites["military-science-pack"]=nil
          end)
          base_opponent(function()
            prototypes.technology["laser-shooting-speed-1"].prerequisites.foreign={name="foreign"}
          end)
          base_opponent(function()
            prototypes.technology["laser-shooting-speed-1"].research_unit_count=101
          end)
          held("5.0.10059","5.1.11000",false,function(event)
            event.mod_changes["removed-provider"]={old_version="1.0.0"}
          end,missing_history)
          held("5.0.10065","5.1.11000",false,no_change,missing_history)
        ''')

    def test_reduced_no_marker_refuses_provider_removal_from_a_5059_origin(self):
        self.lua.execute(r'''
          -- A small nominal surface is enough here: the point is that a
          -- removed provider is never converted into a no-marker admission.
          local rows=require("compatibility.historical_continuations").for_target("f110").rows
          prototypes.technology={}
          for _,row in ipairs(rows) do
            local prefix=assert(row.id:match("^(.*%-)%d+$"))
            for level=1,row.level do
              local name=level==row.level and row.id or prefix..level
              local prerequisites={}
              if level>1 then prerequisites[prefix..(level-1)]={name=prefix..(level-1)} end
              prototypes.technology[name]={name=name,level=level,max_level=level==row.level and 12 or level,
                research_unit_count=100,research_unit_energy=60,research_unit_ingredients={{name="automation-science-pack",amount=1}},
                effects={{type="train-braking-force-bonus",modifier=.1}},prerequisites=prerequisites}
            end
          end
          script.active_mods["more-infinite-research"]="5.0.11060"
          local event={mod_startup_settings_changed=false,mod_changes={
            ["more-infinite-research"]={old_version="5.0.11059",new_version="5.0.11060"},
            ["factorio-plus"]={old_version="2.12.6",new_version=nil}}}
          local ok,message=pcall(history.reduced_preflight,event,"f110")
          assert(not ok and tostring(message):find("mod selection changed before MIR recorded native research history",1,true))
          assert(storage[history.key]==nil)
          local startup_only={mod_startup_settings_changed=true,mod_changes={
            ["more-infinite-research"]={old_version="5.0.11059",new_version="5.0.11060"}}}
          ok,message=pcall(history.reduced_preflight,startup_only,"f110")
          assert(not ok and tostring(message):find("previous reduced native route is unknown",1,true))
          assert(storage[history.key]==nil)
          event.mod_changes["more-infinite-research"].old_version=nil
          ok,message=pcall(history.reduced_preflight,event,"f110")
          assert(not ok and tostring(message):find("mod selection changed before MIR recorded native research history",1,true))
          event.mod_changes["factorio-plus"]={new_version="2.12.6"}
          script.active_mods["factorio-plus"]="2.12.6"
          ok,message=pcall(history.reduced_preflight,event,"f110")
          assert(not ok and tostring(message):find("mod selection changed before MIR recorded native research history",1,true))
          assert(storage[history.key]==nil)
          event.mod_changes["factorio-plus"]=nil
          assert(history.reduced_preflight(event,"f110").kind=="fresh")
        ''')


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lua-runtime-dir", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.lua_runtime_dir.resolve(strict=True)))
    from lupa.lua52 import LuaRuntime
    raise SystemExit(not unittest.TextTestRunner(verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(NativeContinuationHistoryTests)).wasSuccessful())
