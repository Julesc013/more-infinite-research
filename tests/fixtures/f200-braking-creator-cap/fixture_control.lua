-- Disposable ordinary-lab witness for the actual F200 native creator split.
local M = {}
local KEY, NAME = "mir5_braking_creator_cap", "braking-force-8"
local FIXTURE = "mir-fixture-mir5-f200-braking-creator-cap"
local MIR, OBSERVER = "more-infinite-research", "mir-fixture-mir5-active-mods-observer"
local SCIENCE = {"automation-science-pack", "logistic-science-pack", "chemical-science-pack",
  "production-science-pack", "utility-science-pack"}
local PREREQUISITES = {"braking-force-6", "braking-force-7"}
for _, name in ipairs(SCIENCE) do PREREQUISITES[#PREREQUISITES+1] = name end
local ROLES = {"active", "parked", "disabled"}
local PROBES = {"automation", "logistics"}

local function check(ok, message) assert(ok, "["..FIXTURE.."] "..message) end
local function close(a,b) return type(a)=="number" and math.abs(a-b)<=.000001 end
local function same(a,b)
  if type(a)~=type(b) then return false end
  if type(a)=="number" then return close(a,b) end
  if type(a)~="table" then return a==b end
  for k,v in pairs(a) do if not same(v,b[k]) then return false end end
  for k in pairs(b) do if a[k]==nil then return false end end
  return true
end

local function science(lab)
  local input=lab.get_inventory(defines.inventory.lab_input)
  local amounts={}
  for _,name in ipairs(SCIENCE) do
    local proto=assert(prototypes.item[name]);local units=0
    check(proto.type=="tool" and type(proto.get_durability)=="function","expected tool: "..name)
    for i=1,#input do
      local stack=input[i]
      if stack.valid_for_read and stack.name==name then
        check(stack.is_tool and stack.quality and stack.quality.name=="normal","science quality differs")
        local maximum=proto.get_durability(stack.quality)
        check(type(maximum)=="number" and maximum>0 and type(stack.durability)=="number"
          and stack.durability>0 and stack.durability<=maximum,"science durability differs")
        units=units+stack.count-1+stack.durability/maximum
      end
    end
    amounts[name]=units
  end
  return amounts
end

local function freeze(s) s.lab.disabled_by_script=true;s.lab.energy=0 end
local function force(s) return assert(game.forces[s.index]) end
local function tech(f) return assert(f.technologies[NAME]) end
local function queue(f)
  local names={};for i,t in ipairs(f.research_queue or {}) do names[i]=t.name end
  return names
end
local function check_prototype(t)
  local p=t.prototype
  check(p.level==8 and p.max_level==4294967295 and p.upgrade and t.research_unit_count==1
    and t.research_unit_energy==60,"native continuation/fixture unit differs")
  local found={};for name,v in pairs(p.prerequisites) do check(v.name==name,"prerequisite object differs");found[name]=true end
  local expected={};for _,name in ipairs(PREREQUISITES) do expected[name]=true end
  check(same(found,expected),"native prerequisites differ")
  check(#p.effects==1 and p.effects[1].type=="train-braking-force-bonus"
    and close(p.effects[1].modifier,.15),"native train-braking effect differs")
end

local function snapshot(s)
  local f=force(s);local t=tech(f);check_prototype(t)
  check(s.lab.valid and s.lab.disabled_by_script and f.laboratory_productivity_bonus==0,"source lab is not frozen")
  return {level=t.level,researched=t.researched,enabled=t.enabled,visible=t.visible_when_disabled,
    saved=t.saved_progress,bonus=f.train_braking_force_bonus,queue=queue(f),
    current=f.current_research and f.current_research.name or false,progress=f.research_progress,
    science=science(s.lab)}
end

local function check_queue(f,names,progress)
  check(same(queue(f),names) and f.current_research and f.current_research.name==names[1]
    and close(f.research_progress,progress),"queue/current paid progress differs")
end

local function park(s,f)
  local t=tech(f)
  if s.role=="active" then
    for _,name in ipairs(PROBES) do check(f.add_research(f.technologies[name]),"append unrelated queue") end
    check_queue(f,{NAME,PROBES[1],PROBES[2]},s.partial.progress)
  elseif s.role=="parked" then
    f.research_queue={f.technologies[PROBES[1]],t,f.technologies[PROBES[2]]}
    -- Only the source fixture may park its own independently paid amount if
    -- native queue assignment clears it; successors never write research.
    s.partial.park_method="native-queue"
    if close(t.saved_progress,0) then
      t.saved_progress=s.partial.progress;s.partial.park_method="actual-paid-amount-restore"
    end
    check(close(t.saved_progress,s.partial.progress),"native queue did not park actual paid braking work")
    check_queue(f,{PROBES[1],NAME,PROBES[2]},0)
    -- A distinct Base-owned current head now earns real payment while the
    -- braking fraction is detached. Do not seed the opposing head's progress.
    local foreign=f.technologies[PROBES[1]]
    check(prototypes.get_history("technology",foreign.name).created=="base","foreign head creator differs")
    s.foreign_before=science(s.lab);s.foreign_price=foreign.research_unit_count
    check(s.foreign_price>0 and s.foreign_before[SCIENCE[1]]>=1,"foreign lab terms differ")
    s.lab.disabled_by_script=false;s.lab.energy=1000000000;s.phase="foreign-pay";return
  else
    for _,name in ipairs(PROBES) do check(f.add_research(f.technologies[name]),"seed unrelated queue") end
    f.research_progress=.42;t.enabled=false;t.visible_when_disabled=false
    check_queue(f,PROBES,.42)
  end
  s.phase="ready"
end

local function tick_lab(s)
  local f=force(s);local t=tech(f)
  if s.phase=="start" then
    check(not f.current_research and #queue(f)==0 and t.enabled and not t.researched
      and t.level==s.next_level,"unexpected native level before ordinary research")
    local input=s.lab.get_inventory(defines.inventory.lab_input);input.clear()
    for _,name in ipairs(SCIENCE) do check(input.insert{name=name,count=2}==2,"supply science: "..name) end
    s.before=science(s.lab)
    check(f.add_research(t),"could not queue ordinary braking")
    s.phase=s.next_level==11 and "partial" or "pay"
    s.lab.disabled_by_script=false;s.lab.energy=1000000000
  elseif s.phase=="pay" or s.phase=="partial" then
    check(f.current_research and f.current_research.name==NAME and t.level==s.next_level,"native research changed")
    if s.phase=="partial" and f.research_progress>=.25 then
      local progress=f.research_progress;check(progress<1,"next level was completed")
      freeze(s);local after=science(s.lab);local debit={}
      for _,name in ipairs(SCIENCE) do
        debit[name]=s.before[name]-after[name]
        check(math.abs(debit[name]-progress)<=.0001,"partial science debit differs: "..name)
      end
      s.partial={progress=progress,before=s.before,after=after,debit=debit};park(s,f)
    else s.lab.energy=1000000000 end
  elseif s.phase=="foreign-pay" then
    local progress=f.research_progress
    check_queue(f,{PROBES[1],NAME,PROBES[2]},progress)
    check(close(t.saved_progress,s.partial.progress) and progress<1,"foreign payment replaced parked braking work")
    if progress*s.foreign_price>=.25 then
      freeze(s);local after=science(s.lab);local units=progress*s.foreign_price
      check(math.abs(s.foreign_before[SCIENCE[1]]-after[SCIENCE[1]]-units)<=.0001,"actual foreign science debit differs")
      for i=2,#SCIENCE do check(close(after[SCIENCE[i]],s.foreign_before[SCIENCE[i]]),"foreign payment used another pack") end
      s.foreign_paid={technology=PROBES[1],progress=progress,price=s.foreign_price,units=units,before=s.foreign_before,after=after}
      s.phase="ready"
    else s.lab.energy=1000000000 end
  elseif s.phase=="settle" then
    if f.current_research or #queue(f)~=0 then return end
    check(t.level==s.next_level+1 and not t.researched and close(f.train_braking_force_bonus,s.baseline+.15*(s.next_level-7)),
      "completed native level/reward differs")
    s.next_level=s.next_level+1
    if s.next_level==11 and s.role=="disabled" then park(s,f) else s.phase="start" end
  end
end

local function seed(role,index,surface)
  local f=role=="active" and game.forces.player or game.create_force("mir5-braking-"..role)
  for _,name in ipairs(PREREQUISITES) do f.technologies[name].researched=true end
  for _,name in ipairs(PROBES) do check(not f.technologies[name].researched,"unrelated queue probe already researched") end
  check(f.laboratory_productivity_bonus==0 and tech(f).level==8 and not tech(f).researched,"fresh force differs")
  local position=assert(surface.find_non_colliding_position("lab",{index*8,0},32,.5))
  local s={role=role,index=f.index,lab=assert(surface.create_entity{name="lab",position=position,force=f}),
    baseline=f.train_braking_force_bonus,next_level=8,phase="start",payments={}}
  freeze(s);return s
end

function M.apply(topology,stage,version,cap,prior_version,mir_version)
  -- Retained .59 actors omit this sixth argument.  Replay actors must opt in
  -- to the narrow .60 alias rather than silently accepting another build.
  mir_version=mir_version or "5.0.20059"
  check(mir_version=="5.0.20059" or mir_version=="5.0.20060","unknown braking fixture MIR version")
  local loaded,logged=false,false
  local function closure()
    check(same(script.active_mods,{base="2.0.77",[MIR]=mir_version,[FIXTURE]=version,[OBSERVER]="0.1.0"}),"active closure differs")
    check(settings.startup["mir-max-level-braking-force"].value==cap and settings.startup["mir-effect-per-level-braking-force"].value==15
      and settings.startup["mir-settings-profile-import"].value=="","startup settings differ")
    check(game.difficulty_settings.technology_price_multiplier==1,"map research price differs")
    local history=assert(prototypes.get_history("technology",NAME))
    local expected=topology=="mir" and MIR or FIXTURE
    check(history.created==expected,"actual native prototype creator differs")
    return history.created
  end
  local function observe(state)
    closure();local result={}
    for _,role in ipairs(ROLES) do
      local s=state.roles[role];local actual=snapshot(s)
      check(actual.level==11 and not actual.researched and #s.payments==3 and close(actual.bonus,s.baseline+.45),"earned state differs: "..role)
      if stage=="source" then
        check(actual.enabled==(role~="disabled") and not actual.visible,"source ownership baseline differs: "..role)
        if role=="parked" then
          check(close(actual.saved,s.partial.progress) and s.foreign_paid and s.foreign_paid.units>0
            and close(actual.progress,s.foreign_paid.progress),"source parked/foreign paid amount differs")
        end
        if role=="active" then check(close(actual.saved,0) or close(actual.saved,s.partial.progress),"source active saved amount differs") end
        if role=="disabled" then check(close(actual.saved,0),"source disabled saved amount differs") end
      else
        local expected={};for k,v in pairs(state.source[role]) do expected[k]=v end
        if topology=="mir" then
          expected.enabled=stage=="relaxed" and role~="disabled";expected.visible=stage=="finite"
          if role~="disabled" then expected.queue=PROBES;expected.current=PROBES[1];expected.saved=s.partial.progress end
          if role=="active" then expected.progress=0 end
        end
        check(same(actual,expected),"post-configuration native/paid/queue state differs: "..role.." "..helpers.table_to_json(actual))
      end
      result[role]=actual
    end
    return result
  end
  local function report(state,kind)
    local paid={};for _,role in ipairs(ROLES) do local s=state.roles[role];paid[role]={baseline=s.baseline,payments=s.payments,partial=s.partial,foreign_paid=s.foreign_paid} end
    log("[MIR5_NATIVE_FIXTURE] RESULT "..helpers.table_to_json({case="f200-braking-creator-cap",stage=kind,status="passed",
      qualification="native-runner-readback-required",witnesses={topology=topology,fixture_stage=stage,version=version,cap=cap,
        creator=closure(),actual_lab_completions=9,paid=paid,source=state.source,current=state.frame,on_load_read_only=kind=="reload"}}))
  end
  script.on_init(function()
    check(stage=="source" and not storage[KEY],"not a fresh source")
    closure();local surface=game.surfaces.nauvis
    surface.request_to_generate_chunks({0,0},2);surface.force_generate_chunk_requests()
    local state={stage=stage,version=version,topology=topology,roles={},phase="pay",deadline=game.tick+3600}
    for i,role in ipairs(ROLES) do state.roles[role]=seed(role,i,surface) end
    storage[KEY]=state
  end)
  script.on_configuration_changed(function(event)
    local state=storage[KEY]
    check(stage~="source" and state and state.phase=="complete" and state.version==prior_version and state.topology==topology,
      "required immediate native predecessor absent")
    local change=event.mod_changes[FIXTURE]
    check(change and change.old_version==prior_version and change.new_version==version,"fixture transition differs")
    state.stage,state.version,state.phase=stage,version,"prepared"
    state.frame=observe(state)
  end)
  script.on_event(defines.events.on_research_finished,function(event)
    local state=storage[KEY];if not state or state.phase~="pay" then return end
    for _,role in ipairs(ROLES) do
      local s=state.roles[role]
      if event.research.force.index==s.index then
        local t=event.research
        check(s.phase=="pay" and t.name==NAME and event.by_script==false
          and t.level-1+(t.researched and 1 or 0)==s.next_level,"ordinary finished level differs")
        freeze(s);local after=science(s.lab);local debit={}
        for _,name in ipairs(SCIENCE) do
          debit[name]=s.before[name]-after[name];check(math.abs(debit[name]-1)<=.0001,"completed science debit differs: "..name)
        end
        s.payments[#s.payments+1]={level=s.next_level,before=s.before,after=after,debit=debit};s.phase="settle"
      end
    end
  end)
  script.on_load(function() loaded,logged=true,false end)
  script.on_event(defines.events.on_tick,function()
    local state=storage[KEY];check(state and state.version==version and state.stage==stage,"fixture state differs")
    if state.phase=="pay" then
      check(game.tick<=state.deadline,"ordinary labs reached bounded deadline")
      local ready=true
      for _,role in ipairs(ROLES) do local s=state.roles[role];tick_lab(s);ready=ready and s.phase=="ready" end
      if not ready then return end
      state.source=observe(state);state.frame=state.source;state.phase="prepared"
    end
    if state.phase=="prepared" then
      check(same(observe(state),state.frame),"initial server tick changed evidence")
      state.phase="complete";report(state,"initial");game.server_save("mir5-native-complete");loaded,logged=false,true
    elseif state.phase=="complete" and loaded and not logged then
      check(same(observe(state),state.frame),"cold reload changed evidence");report(state,"reload");logged=true
    end
  end)
end

return M
