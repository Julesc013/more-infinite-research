-- MIR stays installed. Test only its guarded global spoilage contribution,
-- not reconstruction of technology history that disappears with Space Age.
local KEY, CASE = "mir5_space_age_spoilage_removal", "scripted-effects-space-age-removal"
local SPOIL = "recipe-prod-research_spoilage_preservation-1"
local PREPARATION = "mir-worker-storage-preparation"
local FIXTURE = "mir-fixture-mir5-scripted-effects-space-age-removal"
local MIR, SOURCE_MIR, TARGET_MIR = "more-infinite-research", "5.0.20047", "5.0.20048"
local SOURCE_FIXTURE, CONTINUATION_FIXTURE = "0.1.4", "0.1.5"
local BREEDING = "recipe-prod-research_breeding-1"
local CREDIT_RECIPES = {"fish-breeding", "pentapod-egg"}
local FOREIGN, PROBE = "spoilage-removal-foreign", "automation"
local SCIENCE = {"automation-science-pack", "logistic-science-pack", "chemical-science-pack", "production-science-pack",
  "space-science-pack", "agricultural-science-pack", "cryogenic-science-pack"}
local BREEDING_SCIENCE = {"automation-science-pack", "logistic-science-pack", "chemical-science-pack", "production-science-pack",
  "agricultural-science-pack", "cryogenic-science-pack"}
local cold = false
local function require_fact(ok, message)
  if not ok then error("[" .. CASE .. "] " .. message) end
end
local function close(a,b) return type(a)=="number" and math.abs(a-b)<1e-6 end
local function same(a,b,label)
  require_fact(type(a)==type(b),label.." type")
  if type(a)=="table" then
    for k,v in pairs(a) do same(v,b[k],label.."."..tostring(k)) end
    for k in pairs(b) do require_fact(a[k]~=nil,label.." extra field") end
  elseif type(a)=="number" then require_fact(close(a,b),label.." value")
  else require_fact(a==b,label.." value") end
end
local function has_space_age()
  local s=storage[KEY]
  require_fact(not s or ((s.mir_version==SOURCE_MIR or s.mir_version==TARGET_MIR)
    and (s.fixture_version==SOURCE_FIXTURE or s.fixture_version==CONTINUATION_FIXTURE)),"missing versioned fixture history")
  local expected={base="2.0.77",["elevated-rails"]="2.0.77",quality="2.0.77",
    [MIR]=s and s.mir_version or SOURCE_MIR,[FIXTURE]=s and s.fixture_version or SOURCE_FIXTURE}
  local active=script.active_mods
  if active["space-age"] then expected["space-age"]="2.0.77" end
  if active[PREPARATION] then expected[PREPARATION]="0.1.2" end
  same(active,expected,"selected mod closure")
  if active["space-age"] then
    require_fact(settings.startup["ips-enable-research_spoilage_preservation"].value==true
      and settings.startup["ips-effect-per-level-research_spoilage_preservation"].value==1,"spoilage settings differ")
  end
  return active["space-age"]~=nil
end
-- Reuse the same independent native expectations across exactly one named
-- public source/candidate version transition. Only the disposable actor's own
-- version observations change; no product or paid-state authority is supplied.
local function advance_versions(s, changes)
  local mir, fixture, space=changes[MIR],changes[FIXTURE],changes["space-age"]
  local next_mir,next_fixture=s.mir_version,s.fixture_version
  require_fact((next_mir==SOURCE_MIR or next_mir==TARGET_MIR)
    and (next_fixture==SOURCE_FIXTURE or next_fixture==CONTINUATION_FIXTURE),"missing versioned fixture history")
  if mir then
    require_fact(not fixture and space and space.old_version=="2.0.77" and space.new_version==nil
      and (s.phase=="source-complete" or s.phase=="paid-opponent-complete") and next_mir==SOURCE_MIR
      and mir.old_version==SOURCE_MIR and mir.new_version==TARGET_MIR,"unexpected versioned MIR transition")
    for name in pairs(changes) do require_fact(name==MIR or name=="space-age","unrelated versioned removal change") end
    next_mir=TARGET_MIR
  elseif space and space.old_version=="2.0.77" and space.new_version==nil then
    require_fact(false,"versioned removal requires the exact MIR change")
  end
  if fixture then
    require_fact(not mir and not space and next_fixture==SOURCE_FIXTURE
      and fixture.old_version==SOURCE_FIXTURE and fixture.new_version==CONTINUATION_FIXTURE
      and ((s.phase=="source-complete" and next_mir==SOURCE_MIR)
        or (s.phase=="return-complete" and next_mir==TARGET_MIR)),
      "unexpected versioned continuation fixture transition")
    next_fixture=CONTINUATION_FIXTURE
  end
  require_fact(script.active_mods[MIR]==next_mir and script.active_mods[FIXTURE]==next_fixture,
    "active versioned fixture selection differs")
  s.mir_version,s.fixture_version=next_mir,next_fixture
end

local function modifier()
  local ok,value=pcall(function()return game.difficulty_settings.spoil_time_modifier end)
  if not ok or type(value)~="number" then return {available=false} end
  require_fact(value>0 and value<math.huge,"invalid native modifier")
  return {available=true,value=value}
end
local function foreign_frame()
  local f=game.forces[FOREIGN];local q={}
  for i,t in ipairs(f.research_queue or {}) do q[i]=t.name end
  return {name=f.name,index=f.index,current=f.current_research and f.current_research.name or false,queue=q,
    progress=f.research_progress,level=f.technologies[PROBE].level,researched=f.technologies[PROBE].researched,
    mining=f.mining_drill_productivity_bonus}
end
local function fixed_frame(active, paid)
  local names={BREEDING}
  for _,recipe in ipairs(CREDIT_RECIPES) do
    require_fact((prototypes.recipe[recipe]~=nil)==active,"named recipe availability")
    for _,direction in ipairs({"positive","negative"}) do
      names[#names+1]="mir-native-credit-research_breeding-"..recipe.."-"..direction
    end
  end
  local result={}
  for _,f in pairs(game.forces) do
    local rows,queued={},{ }
    for _,t in ipairs(f.research_queue) do queued[t.name]=true end
    for _,name in ipairs(names) do
      local t=f.technologies[name]
      require_fact((t~=nil)==active,"named fixed identity availability: "..name)
      if t then
        require_fact(t.level==1 and not t.researched and (t.saved_progress or 0)==0,"fixed level or parked work differs: "..name)
        local is_paid=paid and f.name=="player" and name==BREEDING
        if is_paid then
          require_fact(f.current_research==t and #f.research_queue==1 and queued[name]
            and t.research_unit_count==8000 and f.research_progress*8000>=.25
            and f.research_progress*8000<=2,"ordinary paid breeding fraction differs")
        else
          require_fact(not queued[name] and (not f.current_research or f.current_research.name~=name),"fixed identity unexpectedly invested: "..name)
        end
        rows[name]={level=t.level,researched=t.researched,saved=t.saved_progress or 0}
        if is_paid then rows[name].active=f.research_progress;rows[name].count=t.research_unit_count end
      else rows[name]=false end
    end
    result[f.name]=rows
  end
  return result
end
local function frame(paid)
  local f=game.forces.player;local t=f.technologies[SPOIL]
  local active=has_space_age()
  return {space_age=active,modifier=modifier(),foreign=foreign_frame(),fixed=fixed_frame(active,paid),technology=t and {
    level=t.level,researched=t.researched,enabled=t.enabled,count=t.research_unit_count,energy=t.research_unit_energy} or false}
end
local function assert_modifier(actual,expected,label)
  require_fact(actual.available and close(actual.value,expected),label..": expected "..expected..", observed "..tostring(actual.value))
end
local function emit(stage,s,actual)
  log("[MIR5_NATIVE_FIXTURE] RESULT "..helpers.table_to_json({case=CASE,stage=stage,status="passed",role=s.phase,
    source=s.source,absence=s.absence,return_before=s.return_before,actual=actual,actual_lab_completions=s.completions,
    absence_writable=s.absence_writable,external_absence_write=s.external_absence_write,expected_baseline=s.baseline,
    paid_payment=s.paid_payment}))
end
local function completed(s,phase,actual)
  same(actual.foreign,s.foreign,"unrelated force")
  s.phase,s.expected=phase,actual;emit("initial",s,actual);game.server_save("mir5-native-complete")
end
local function start_lab(s,phase)
  local f=game.forces.player;local t=f.technologies[SPOIL]
  local expected=phase=="source-lab" and 1 or s.return_level
  require_fact(t and t.enabled and t.level==expected and not t.researched and t.research_unit_count==1,"named lab level")
  for _,prerequisite in pairs(t.prerequisites) do prerequisite.research_recursive() end
  local inv=s.lab.get_inventory(defines.inventory.lab_input);inv.clear()
  for _,name in ipairs(SCIENCE) do require_fact(inv.insert{name=name,count=2}==2,"lab supply") end
  require_fact(f.current_research==nil and f.add_research(t),"native lab queue")
  s.phase=phase;s.deadline=game.tick+3000;s.lab.energy=100000000;s.lab.disabled_by_script=false
end

-- F200 science packs are native tools. A pack can still occupy an inventory
-- slot after genuine payment; count alone cannot establish the paid fraction.
local function breeding_science(lab)
  local input=lab.get_inventory(defines.inventory.lab_input)
  local values={}
  for _,name in ipairs(BREEDING_SCIENCE) do
    local prototype=prototypes.item[name]
    require_fact(prototype and prototype.type=="tool" and type(prototype.get_durability)=="function","native science prototype: "..name)
    local units=0
    for i=1,#input do
      local stack=input[i]
      if stack.valid_for_read and stack.name==name then
        require_fact(stack.is_tool and stack.quality and stack.quality.name=="normal","native science stack: "..name)
        local maximum=prototype.get_durability(stack.quality)
        require_fact(type(maximum)=="number" and maximum>0 and type(stack.durability)=="number"
          and stack.durability>0 and stack.durability<=maximum,"native science durability: "..name)
        units=units+stack.count-1+stack.durability/maximum
      end
    end
    values[name]=units
  end
  return values
end

local function observe_breeding(s,f)
  return {tick=game.tick,current=f.current_research and f.current_research.name or false,
    progress=f.research_progress,science=breeding_science(s.lab),lab_status=s.lab.status,
    energy=s.lab.energy,disabled=s.lab.disabled_by_script,speed=f.laboratory_speed_modifier,
    productivity=f.laboratory_productivity_bonus}
end

local function require_paid_fraction(s,f)
  require_fact(s.paid_payment and close(f.research_progress*8000,s.paid_payment.units),"saved ordinary paid fraction changed")
end
script.on_init(function()
  require_fact(has_space_age(),"source must include Space Age")
  storage[KEY]={phase="pending",completions=0,baseline=2,external_absence_write=false,
    mir_version=SOURCE_MIR,fixture_version=SOURCE_FIXTURE}
end)
script.on_load(function()cold=true end)
script.on_configuration_changed(function(event)
  cold=false;local s=storage[KEY]
  require_fact(s and type(event.mod_changes)=="table","missing transition event")
  advance_versions(s,event.mod_changes)
  local active=has_space_age()
  local change=event.mod_changes["space-age"]
  local fixture_change=event.mod_changes[FIXTURE]
  if fixture_change then
    require_fact(active and not change,"unexpected continuation fixture transition")
    local helper_change=event.mod_changes[PREPARATION]
    if s.phase=="return-complete" then
      require_fact(s.mir_version==TARGET_MIR and helper_change and helper_change.old_version=="0.1.2" and helper_change.new_version==nil
        and not script.active_mods[PREPARATION],"expected helper removal")
      for name in pairs(event.mod_changes) do require_fact(name==FIXTURE or name==PREPARATION,"unrelated helper removal change") end
      same(frame(),s.expected,"returned save after helper removal")
      s.phase="helper-removal-pending"
    else
      require_fact(s.phase=="source-complete" and s.mir_version==SOURCE_MIR and not helper_change and not script.active_mods[PREPARATION],"expected original paid opponent source")
      for name in pairs(event.mod_changes) do require_fact(name==FIXTURE,"unrelated paid-opponent change") end
      same(frame(),s.expected,"protected source before paid opponent")
      s.phase="paid-opponent-pending"
    end
    return
  end
  if (s.phase=="source-complete" or s.phase=="paid-opponent-complete") and active and script.active_mods[PREPARATION]=="0.1.2"
      and event.mod_changes[PREPARATION] and not change and s.mir_version==SOURCE_MIR then
    for name in pairs(event.mod_changes) do require_fact(name==PREPARATION,"unrelated preparation change") end
    same(frame(s.phase=="paid-opponent-complete"),s.expected,"source before fixed-credit preparation")
    if s.phase=="paid-opponent-complete" then require_paid_fraction(s,game.forces.player) end
    return
  end
  require_fact(s.phase~="paid-opponent-complete" or active,"MIR unexpectedly admitted removal of paid fixed research")
  for name in pairs(event.mod_changes) do require_fact(name=="space-age" or (name==MIR and event.mod_changes[MIR]),"unrelated mod changed: "..name) end
  local actual=frame();same(actual.foreign,s.foreign,"unrelated force after change")
  if s.phase=="source-complete" and not active then
    require_fact(change and change.old_version=="2.0.77" and change.new_version==nil,"expected Space Age removal")
    require_fact(actual.technology==false,"removed technology remains")
    s.absence=actual
    if actual.modifier.available then
      -- A readable but unwritable property is also an unavailable retirement
      -- boundary. Probe the same value before any independent external write.
      local writable=pcall(function()game.difficulty_settings.spoil_time_modifier=actual.modifier.value end)
      s.absence_writable=writable
      if writable then
        assert_modifier(actual.modifier,2,"MIR did not retire its contribution")
        game.difficulty_settings.spoil_time_modifier=3
        assert_modifier(modifier(),3,"external absence write")
        s.baseline=3;s.external_absence_write=true
      else
        require_fact(close(actual.modifier.value,2.02) or close(actual.modifier.value,2),"unwritable modifier differs from original aggregate/baseline")
      end
    end
    s.phase="absence-pending"
  elseif s.phase=="absent-complete" and active then
    require_fact(change and change.old_version==nil and change.new_version=="2.0.77","expected Space Age re-addition")
    require_fact(actual.technology and not actual.technology.researched
      and (actual.technology.level==1 or actual.technology.level==s.source.technology.level),"unexpected returned research history")
    s.return_level=actual.technology.level
    -- The engine may retain the old native level or start the restored
    -- prototype at level one. Neither permits compounding the old aggregate.
    assert_modifier(actual.modifier,s.baseline*(1.01^(s.return_level-1)),"external baseline after re-addition")
    s.return_before=actual;s.phase="return-pending"
  else error("["..CASE.."] unexpected configuration stage") end
end)
script.on_event(defines.events.on_research_finished,function(event)
  local s=storage[KEY]
  if not s or (s.phase~="source-lab" and s.phase~="return-lab") then return end
  require_fact(event.research.name==SPOIL and event.research.force==game.forces.player and event.by_script==false,"unexpected lab completion")
  s.lab.disabled_by_script=true;s.completions=s.completions+1
end)
script.on_event(defines.events.on_tick,function()
  local s=storage[KEY];local f=game.forces.player
  if s.phase=="pending" then
    cold=false
    game.difficulty_settings.spoil_time_modifier=2
    local foreign=game.create_force(FOREIGN);local probe=foreign.technologies[PROBE]
    for _,prerequisite in pairs(probe.prerequisites) do prerequisite.research_recursive() end
    require_fact(foreign.add_research(probe),"foreign queue");foreign.research_progress=.42;s.foreign=foreign_frame()
    local surface=game.surfaces.nauvis
    local position=surface.find_non_colliding_position("lab",f.get_spawn_position(surface),32,1)
    require_fact(position,"Nauvis lab position")
    s.lab=surface.create_entity{name="lab",position=position,force=f};require_fact(s.lab and s.lab.valid,"real lab")
    start_lab(s,"source-lab")
  elseif s.phase=="absence-pending" then
    local actual=frame();require_fact(actual.technology==false,"absent frame")
    if s.external_absence_write then assert_modifier(actual.modifier,3,"external baseline retained") end
    completed(s,"absent-complete",actual)
  elseif s.phase=="return-pending" then start_lab(s,"return-lab")
  elseif s.phase=="helper-removal-pending" then
    local actual=frame();same(actual,s.expected,"helper removal retained state")
    completed(s,"helper-removed-complete",actual)
  elseif s.phase=="paid-opponent-pending" then
    local t=f.technologies[BREEDING]
    require_fact(t and t.enabled and t.level==1 and not t.researched and t.research_unit_count==8000
      and t.research_unit_energy==3600 and #t.research_unit_ingredients==#BREEDING_SCIENCE,"authored breeding terms")
    local expected={};for _,name in ipairs(BREEDING_SCIENCE) do expected[name]=true end
    for _,ingredient in ipairs(t.research_unit_ingredients) do
      require_fact(expected[ingredient.name] and ingredient.amount==1,"authored breeding science")
      expected[ingredient.name]=nil
    end
    require_fact(next(expected)==nil,"authored breeding science missing")
    for _,prerequisite in pairs(t.prerequisites) do prerequisite.research_recursive() end
    local inv=s.lab.get_inventory(defines.inventory.lab_input);inv.clear()
    for _,name in ipairs(BREEDING_SCIENCE) do require_fact(inv.insert{name=name,count=2}==2,"ordinary breeding supply") end
    s.paid_before=breeding_science(s.lab)
    for _,name in ipairs(BREEDING_SCIENCE) do require_fact(close(s.paid_before[name],2),"initial science durability: "..name) end
    require_fact(f.laboratory_productivity_bonus==0,"ordinary payment requires no laboratory productivity")
    require_fact(f.current_research==nil and f.add_research(t),"native breeding queue")
    s.speed_before,f.laboratory_speed_modifier=f.laboratory_speed_modifier,f.laboratory_speed_modifier+64
    s.phase="paid-opponent-lab";s.started=game.tick;s.deadline=game.tick+600;s.lab.energy=100000000;s.lab.disabled_by_script=false
  elseif s.phase=="paid-opponent-lab" then
    local units=f.research_progress*8000
    local elapsed=game.tick-s.started
    if elapsed==60 or elapsed==300 or game.tick>s.deadline or not f.current_research or f.current_research.name~=BREEDING then
      log("[MIR5_PAID_BREEDING_OBSERVATION] "..helpers.table_to_json(observe_breeding(s,f)))
    end
    require_fact(game.tick<=s.deadline and f.current_research and f.current_research.name==BREEDING,"ordinary breeding payment timeout or queue changed")
    if units<.25 then s.lab.energy=100000000;return end
    local observed=observe_breeding(s,f);local debit={}
    require_fact(units<=2 and observed.productivity==0,"ordinary breeding amount or productivity differs")
    for _,name in ipairs(BREEDING_SCIENCE) do
      debit[name]=s.paid_before[name]-observed.science[name]
      require_fact(debit[name]>0 and math.abs(debit[name]-units)<=.0001,"native science payment differs: "..name)
    end
    s.paid_payment={units=units,before=s.paid_before,observation=observed,debit=debit}
    log("[MIR5_PAID_BREEDING_OBSERVATION] "..helpers.table_to_json(observed))
    s.lab.disabled_by_script=true;f.laboratory_speed_modifier=s.speed_before
    require_fact(f.laboratory_speed_modifier==s.speed_before,"fixture laboratory speed restoration")
    s.speed_before,s.paid_before=nil,nil
    local actual=frame(true)
    assert_modifier(actual.modifier,2.02,"unrelated original spoilage contribution")
    same(actual.technology,s.source.technology,"unrelated original spoilage research")
    completed(s,"paid-opponent-complete",actual)
  elseif s.phase=="source-lab" or s.phase=="return-lab" then
    local source=s.phase=="source-lab";local expected=source and 1 or 2
    require_fact(game.tick<=s.deadline,"ordinary lab timeout")
    if s.completions<expected then s.lab.energy=100000000;return end
    require_fact(s.completions==expected,"extra lab completion")
    local inv=s.lab.get_inventory(defines.inventory.lab_input)
    for _,name in ipairs(SCIENCE) do require_fact(inv.get_item_count(name)==1,"ordinary one-unit payment") end
    inv.clear() -- no DLC science remains in the removal save
    local actual=frame();local expected_level=source and 2 or s.return_level+1
    require_fact(actual.technology.level==expected_level and not actual.technology.researched,"earned level")
    assert_modifier(actual.modifier,s.baseline*(1.01^(expected_level-1)),"one contribution per native completed level")
    if source then s.source=actual end
    completed(s,source and "source-complete" or "return-complete",actual)
  elseif cold then
    if s.phase=="paid-opponent-complete" then require_paid_fraction(s,f) end
    local actual=frame(s.phase=="paid-opponent-complete");same(actual,s.expected,"actual cold readback");emit("reload",s,actual);cold=false
  end
end)
