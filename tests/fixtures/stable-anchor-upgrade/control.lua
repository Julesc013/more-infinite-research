-- Same-engine stable-source successor. Reuse the established native mining
-- witness, ordinary lab queue, saved-progress and freeze API boundaries.
local plan=require("plan")
local KEY,CASE="mir5_stable_anchor_upgrade","stable-anchor-upgrade"
local MIR,DIRECT,PROBE="more-infinite-research","recipe-prod-research_character_mining_speed-1","braking-force-1"
local PACKS={"military-science-pack","utility-science-pack"}
local FOREIGN="mir5-stable-anchor-foreign"
local loaded,reported=false,false
local function check(ok,why) assert(ok,"["..CASE.."] "..why) end
local function active_identity()
  local mir=script.active_mods[MIR]
  if plan.same_actor then
    if mir==plan.source_mir then return "source",mir end
    if mir==plan.successor_mir then return "successor",mir end
    check(false,"same-actor plan has an unexpected MIR version")
  end
  return plan.role,plan.mir
end
local function predecessor_actor_version() return plan.same_actor and plan.version or plan.prior end
local function close(a,b) return type(a)=="number" and math.abs(a-b)<.000001 end
local function same(a,b)
  if type(a)~=type(b) then return false end
  if type(a)=="number" then return close(a,b) end
  if type(a)~="table" then return a==b end
  for k,v in pairs(a) do if not same(v,b[k]) then return false end end
  for k in pairs(b) do if a[k]==nil then return false end end
  return true
end
local function bucket() return rawget(_G,plan.legacy and "global" or "storage") end
local function tech(f,name) return assert(f.technologies[name]) end
local function queue(f)
  local names={};for i,v in ipairs(f.research_queue or {}) do names[i]=v.name end
  return {current=f.current_research and f.current_research.name or false,names=names,progress=f.research_progress}
end
local function saved(f,t)
  local value
  if plan.legacy then value=f.get_saved_technology_progress(t) else value=t.saved_progress end
  return value or 0
end
local function closure()
  local mods=script.active_mods
  local _,mir=active_identity()
  check(mods.base==plan.engine and mods[MIR]==mir and mods[plan.fixture]==plan.version,"exact active versions differ")
  for name in pairs(mods) do check(name=="base" or name==MIR or name==plan.fixture or name=="core","unexpected active mod") end
  local startup={}
  for name,entry in pairs(settings.startup) do startup[name]=entry.value end
  local suffix="-research_character_mining_speed"
  local values={["cost-base"]=8,["cost-growth"]=2,["cost-linear-increment"]=0,["research-time"]=1,
    ["effect-per-level"]=5,["enable"]=true,["max-level"]=0}
  for k,v in pairs(values) do check(startup["ips-"..k..suffix]==v,"configured paid term differs: "..k) end
  return startup
end
local function freeze(lab)
  if plan.legacy then lab.active=false else lab.disabled_by_script=true end
  lab.energy=0
end
local function power(lab)
  if plan.legacy then lab.active=true else lab.disabled_by_script=false end
  lab.energy=100000000
end
local function inventory(lab) return assert(lab.get_inventory(defines.inventory.lab_input)) end
local function observe_science(lab,expected)
  local input=inventory(lab);local observations={}
  for _,name in ipairs(PACKS) do
    local count=input.get_item_count(name)
    local units=0;local convention="tool-stack";local durability=false
    if plan.target=="f210" then
      local proto=assert(prototypes.item[name]);local stored=lab.get_stored_durability(name)
      check(proto.type=="item" and proto.science_capacity==1,"plain-item science capacity differs")
      durability=stored and stored.durability or 0
      check(type(durability)=="number" and durability>=0 and durability<=1,"stored science durability differs")
      if math.abs(count+durability-expected)<=.0001 then units=count+durability;convention="count-excludes-stored"
      elseif stored and math.abs(count-1+durability-expected)<=.0001 then units=count-1+durability;convention="count-includes-stored"
      else check(false,"plain-item science debit differs: "..name.." count="..count.." stored="..durability.." expected="..expected) end
    else
      for i=1,#input do
        local stack=input[i]
        if stack.valid_for_read and stack.name==name then
          local maximum=1
          if not plan.legacy then
            local proto=assert(prototypes.item[name]);check(proto.type=="tool" and stack.quality.name=="normal","F200 science tool differs")
            maximum=proto.get_durability(stack.quality)
          end
          check(type(stack.durability)=="number" and stack.durability>0 and stack.durability<=maximum,"tool durability differs")
          units=units+stack.count-1+stack.durability/maximum
        end
      end
      check(math.abs(units-expected)<=.0001,"tool science debit differs: "..name.." remaining="..units.." expected="..expected)
    end
    observations[name]={count=count,equivalents=units,convention=convention,durability=durability}
  end
  return observations
end
local function make_lab(f,offset)
  local surface=game.surfaces[1];local pos=f.get_spawn_position(surface)
  local lab=assert(surface.create_entity{name="lab",position={x=pos.x+offset,y=pos.y},force=f})
  for _,name in ipairs(PACKS) do check(inventory(lab).insert{name=name,count=32}==32,"science insertion differs") end
  freeze(lab);return lab
end
local function frozen(lab)
  check(lab and lab.valid and lab.energy==0 and (plan.legacy and lab.active==false or not plan.legacy and lab.disabled_by_script==true),"protected lab not frozen")
end
local function row(f,name)
  local t=tech(f,name)
  return {level=t.level,researched=t.researched,enabled=t.enabled,visible=t.visible_when_disabled,maximum=t.prototype.max_level,
    saved=saved(f,t),price=t.research_unit_count,energy=t.research_unit_energy}
end
local function observe(state,successor)
  local f,foreign=game.forces.player,assert(game.forces[FOREIGN]);local t=tech(f,DIRECT)
  local r=row(f,DIRECT);local q=queue(f)
  check(r.level==(successor and 3 or 2) and not r.researched and r.enabled and r.maximum==4294967295
    and r.price==(successor and 32 or 16) and r.energy==60,"earned next-level paid terms differ")
  check(close(f.manual_mining_speed_modifier,state.baseline+(successor and .1 or .05)),"earned mining effect differs")
  check(same(q,successor and {current=PROBE,names={PROBE},progress=0} or state.source_queue),"ordered queue or active progress differs")
  if plan.legacy then check(f.research_queue_enabled and foreign.research_queue_enabled,"legacy native queue disabled") end
  frozen(state.source_lab)
  local foreign_state={direct=row(foreign,DIRECT),probe=row(foreign,PROBE),queue=queue(foreign),bonus=foreign.manual_mining_speed_modifier}
  check(same(foreign_state,state.foreign),"foreign disabled/suspended/queue state differs")
  local result={direct=r,probe=row(f,PROBE),queue=q,mining=f.manual_mining_speed_modifier,
    foreign=foreign_state,source_science=observe_science(state.source_lab,32-8-state.paid_units),startup=closure()}
  if successor then
    frozen(state.successor_lab)
    result.successor_science=observe_science(state.successor_lab,32-(16-state.paid_units))
  end
  return result
end
local function mark(stage,state)
  -- Fixed portable JSON marker, as in the existing historical runner actor;
  -- no JSON API assumption on 1.0. The complete compared frames stay in save.
  local fields={};local function value(k,v)
    fields[#fields+1]='"'..k..'":'..(type(v)=="string" and '"'..v..'"' or tostring(v))
  end
  local frame=state.frame;local role,mir=active_identity();local successor=role=="successor"
  value("target",plan.target);value("role",role);value("mir",mir);value("fixture_version",plan.version)
  value("actual_source_completions",1);value("actual_successor_completions",successor and 1 or 0)
  value("source_readback_before_successor_lab",state.pre_write==true);value("source_paid_units",8)
  value("partial_paid_units",state.paid_units);value("successor_paid_units",successor and 16-state.paid_units or 0)
  value("level",frame.direct.level);value("next_price",frame.direct.price);value("mining_bonus",frame.mining);value("mining_baseline",state.baseline)
  value("queue",table.concat(frame.queue.names,","));value("current_progress",frame.queue.progress)
  value("foreign_saved_progress_origin","fixture-seeded");value("foreign_saved_progress",frame.foreign.direct.saved)
  value("foreign_enabled",frame.foreign.direct.enabled);value("foreign_visible",frame.foreign.direct.visible)
  value("foreign_queue",table.concat(frame.foreign.queue.names,","));value("foreign_queue_progress",frame.foreign.queue.progress)
  local n=0;for _ in pairs(frame.startup) do n=n+1 end;value("startup_settings_checked",n)
  for _,name in ipairs(PACKS) do
    value("first_"..name.."_remaining",state.first_payment[name].equivalents)
    value("source_"..name.."_remaining",frame.source_science[name].equivalents)
    value("source_"..name.."_representation",frame.source_science[name].convention)
    if successor then
      value("successor_"..name.."_remaining",frame.successor_science[name].equivalents)
      value("successor_"..name.."_representation",frame.successor_science[name].convention)
    end
  end
  value("on_load_read_only",stage=="reload")
  log('[MIR5_NATIVE_FIXTURE] RESULT {"case":"'..CASE..'","stage":"'..stage..'","status":"passed",'..table.concat(fields,",")..'}')
end
local function grant(f,names)
  for _,name in ipairs(names) do local t=tech(f,name);t.enabled=true;t.researched=true end
end
local function prepare_force(f)
  if plan.legacy then f.research_queue_enabled=true end
  grant(f,PACKS)
  if not plan.legacy then grant(f,{"steel-axe"}) end
  grant(f,{"railway","chemical-science-pack"})
  check(f.laboratory_productivity_bonus==0 and not tech(f,PROBE).researched,"fixture setup must not earn targeted research")
  local direct=tech(f,DIRECT)
  for _,prereq in pairs(direct.prerequisites) do check(prereq.researched,"unexpected direct prerequisite: "..prereq.name) end
  for _,prereq in pairs(tech(f,PROBE).prerequisites) do check(prereq.researched,"unexpected queue prerequisite: "..prereq.name) end
end
script.on_init(function()
  local role,mir=active_identity()
  check(role=="source" and not bucket()[KEY],"unexpected fresh fixture");closure()
  local f,foreign=game.forces.player,game.create_force(FOREIGN)
  prepare_force(f);prepare_force(foreign)
  local ft=tech(foreign,DIRECT);ft.enabled=false;ft.visible_when_disabled=false
  if plan.legacy then foreign.set_saved_technology_progress(ft,.27) else ft.saved_progress=.27 end
  check(foreign.add_research(tech(foreign,PROBE)),"foreign queue setup");foreign.research_progress=.42
  local state={target=plan.target,version=plan.version,mir=mir,phase="source-start",baseline=f.manual_mining_speed_modifier,
    source_lab=make_lab(f,0),foreign={direct=row(foreign,DIRECT),probe=row(foreign,PROBE),queue=queue(foreign),bonus=foreign.manual_mining_speed_modifier},
    deadline=game.tick+18000}
  check(close(state.foreign.direct.saved,.27) and state.foreign.direct.enabled==false and close(state.foreign.queue.progress,.42),"foreign seed differs")
  bucket()[KEY]=state
end)
script.on_configuration_changed(function(event)
  local state=bucket()[KEY]
  check(state and state.target==plan.target,"unexpected configuration transition")
  local role,active_mir=active_identity()
  if role=="source" then
    local changes=event.mod_changes or {}
    check(state.version==plan.version and state.mir==active_mir and not changes[MIR] and not changes[plan.fixture],"source changed identity")
    if state.phase=="source-complete" then check(same(observe(state,false),state.source),"completed source configuration changed state") end
    return
  end
  if state.version==plan.version and state.mir==active_mir and state.phase=="successor-complete" then
    -- Some old engines repeat configuration on cold load. No second import.
    check(same(observe(state,true),state.frame),"completed successor configuration changed state");return
  end
  check(state.version==predecessor_actor_version() and state.mir==plan.source_mir and state.phase=="source-complete","exact completed predecessor absent")
  local changes=event.mod_changes or {};local actor=changes[plan.fixture];local mir=changes[MIR]
  if plan.same_actor then
    check(actor==nil and state.version==plan.version,"same actor changed across the stable patch")
    if plan.mir_only then
      for name in pairs(changes) do check(name==MIR,"configuration changed a non-MIR mod") end
    end
  else
    check(actor and actor.old_version==plan.prior and actor.new_version==plan.version,"fixture actor transition differs")
  end
  check(mir and mir.old_version==plan.source_mir and mir.new_version==active_mir and active_mir==(plan.successor_mir or plan.mir),"exact MIR transition differs")
  check(same(observe(state,false),state.source),"predecessor changed before successor lab writes")
  loaded,reported=false,false;state.pre_write=true;state.version=plan.version;state.mir=active_mir;state.phase="successor-pay"
  state.successor_lab=make_lab(game.forces.player,4);state.deadline=game.tick+18000
end)
script.on_event(defines.events.on_research_finished,function(event)
  local state=bucket()[KEY];if not state or event.research.force~=game.forces.player then return end
  if event.research.name~=DIRECT then return end
  local t=event.research
  check((plan.legacy and event.by_script~=true) or (not plan.legacy and event.by_script==false),"scripted completion is not ordinary research")
  if state.phase=="source-pay" then
    check(t.level-1+(t.researched and 1 or 0)==1,"source completed a different level")
    freeze(state.source_lab);state.phase="source-settle"
  elseif state.phase=="successor-pay" then
    check(t.level-1+(t.researched and 1 or 0)==2,"successor completed a different level")
    freeze(state.successor_lab);state.phase="successor-settle"
  else check(false,"unexpected ordinary mining completion") end
end)
script.on_load(function()
  local state=bucket()[KEY]
  local role=active_identity()
  loaded=state and state.phase==role.."-complete";reported=false
end)
script.on_event(defines.events.on_tick,function()
  local role,mir=active_identity()
  local state=bucket()[KEY];check(state and state.version==plan.version and state.mir==mir,"fixture stage differs")
  local f=game.forces.player;local t=tech(f,DIRECT)
  if state.phase==role.."-complete" then
    if loaded and not reported then check(same(observe(state,role=="successor"),state.frame),"cold read changed witness");mark("reload",state);reported=true end
    return
  end
  check(game.tick<=state.deadline,"bounded ordinary lab deadline")
  if state.phase=="source-start" then
    check(t.level==1 and not t.researched and t.research_unit_count==8 and t.research_unit_energy==60,"source fresh paid terms differ")
    check(f.add_research(t),"source ordinary queue");state.phase="source-pay";power(state.source_lab)
  elseif state.phase=="source-pay" then power(state.source_lab)
  elseif state.phase=="source-settle" then
    if f.current_research then return end
    check(t.level==2 and not t.researched and t.research_unit_count==16 and close(f.manual_mining_speed_modifier,state.baseline+.05),"source actual level/reward differs")
    state.first_payment=observe_science(state.source_lab,24)
    check(f.add_research(t),"next paid source level queue");state.phase="source-partial";power(state.source_lab)
  elseif state.phase=="source-partial" then
    if f.research_progress<.25 then power(state.source_lab);return end
    check(f.current_research and f.current_research.name==DIRECT and t.level==2 and f.research_progress<1,"active paid source work differs")
    freeze(state.source_lab);state.paid_units=16*f.research_progress
    observe_science(state.source_lab,24-state.paid_units)
    local p=f.research_progress;check(f.add_research(tech(f,PROBE)),"source queue tail")
    state.source_queue={current=DIRECT,names={DIRECT,PROBE},progress=p}
    state.source=observe(state,false);state.frame=state.source;state.phase="source-complete"
    mark("initial",state);game.server_save("mir5-native-complete");loaded,reported=false,true
  elseif state.phase=="successor-pay" then
    check(f.current_research and f.current_research.name==DIRECT and t.level==2,"preserved current research changed")
    power(state.successor_lab)
  elseif state.phase=="successor-settle" then
    if f.current_research and f.current_research.name==DIRECT then return end
    state.frame=observe(state,true)
    check(same(state.frame.startup,state.source.startup) and same(state.frame.source_science,state.source.source_science)
      and same(state.frame.probe,state.source.probe),"successor changed startup, original lab or unrelated probe")
    state.phase="successor-complete";mark("initial",state);game.server_save("mir5-native-complete");loaded,reported=false,true
  else check(false,"unknown anchor phase") end
end)
