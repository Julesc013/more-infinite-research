-- One actor follows the exact Base/MIR source save through Factorio+ add,
-- removal and return. It pays only unrelated MIR mining research; the two
-- competing weapon identities remain unresearched throughout.
local plan=require("plan")
local KEY="mir_native_continuation_provider_roundtrip"
local CASE="native-continuation-provider-roundtrip"
local MIR="more-infinite-research"
local FIXTURE=plan.fixture
local DIRECT="recipe-prod-research_character_mining_speed-1"
local PROBE="recipe-prod-research_character_crafting_speed-1"
local FOREIGN="mir-native-continuation-provider-roundtrip-foreign"
local MAX_LEVEL=4294967295
local loaded,reported=false,false

local function check(value,why) assert(value,"["..CASE.."] "..why) return value end
local function close(a,b) return type(a)=="number" and type(b)=="number" and math.abs(a-b)<.000001 end
local function state_table() return storage end
local function get_state() return state_table()[KEY] end
local function tech(force,name) return check(force.technologies[name],"missing technology "..name) end
local function queue(force)
  local names={};for index,row in ipairs(force.research_queue or {}) do names[index]=row.name end
  return {current=force.current_research and force.current_research.name or "",names=names,progress=force.research_progress}
end
local function same(left,right)
  if type(left)~=type(right) then return false end
  if type(left)=="number" then return close(left,right) end
  if type(left)~="table" then return left==right end
  for key,value in pairs(left) do if not same(value,right[key]) then return false end end
  for key in pairs(right) do if left[key]==nil then return false end end
  return true
end
local function provider_present() return script.active_mods.factorioplus~=nil end
local function route_for(previous)
  if previous==nil then return "source" end
  if previous=="source" then check(provider_present(),"Factorio+ was not added");return "added" end
  if previous=="added" then check(not provider_present(),"Factorio+ was not removed");return "removed" end
  if previous=="removed" then check(provider_present(),"Factorio+ was not restored");return "return" end
  check(false,"unexpected completed route "..tostring(previous))
end
local function assert_active(route)
  local expected={base=plan.engine,[MIR]=plan.mir,[FIXTURE]=plan.version,["mir-fixture-mir5-active-mods-observer"]="0.1.0"}
  if route=="added" or route=="return" then
    expected.factorioplus="2.12.6";expected["factorioplus-assets-turrets"]="1.0.0";expected["factorioplus-assets-vehicles"]="1.0.1"
    expected.birdengineer="1.0.2";expected.koboldengineer="1.0.2"
  end
  for name,version in pairs(expected) do check(script.active_mods[name]==version,"active mod identity differs: "..name) end
  for name in pairs(script.active_mods) do check(name=="core" or expected[name]~=nil,"unexpected active mod "..name) end
end
local function unlock(force,value)
  for _,prerequisite in pairs(value.prerequisites or {}) do prerequisite.enabled=true;prerequisite.researched=true end
end
local function freeze(lab) lab.disabled_by_script=true;lab.energy=0 end
local function power(lab) lab.disabled_by_script=false;lab.energy=100000000 end
local function inventory(lab) return check(lab.get_inventory(defines.inventory.lab_input),"lab input inventory is absent") end
local function make_lab(force)
  local surface=game.surfaces[1];local position=force.get_spawn_position(surface)
  local lab=check(surface.create_entity{name="mir-native-continuation-provider-roundtrip-lab",position=position,force=force},"could not create ordinary lab")
  local input=inventory(lab)
  check(input.insert{name="military-science-pack",count=32}==32,"military science insertion differs")
  check(input.insert{name="utility-science-pack",count=32}==32,"utility science insertion differs")
  freeze(lab);return lab
end
local function saved(technology) return technology.saved_progress or 0 end
local function weapon_route(force)
  local seven=tech(force,"weapon-shooting-speed-7")
  local eight=force.technologies["weapon-shooting-speed-8"]
  if provider_present() then
    check(seven.prototype.max_level==7 and seven.level==7 and eight and eight.prototype.max_level==MAX_LEVEL and eight.level==8,
      "provider continuation route differs")
    check(not seven.researched and not eight.researched,"provider route granted weapon research")
    return {canonical="weapon-shooting-speed-7",mir="weapon-shooting-speed-8",maximum=7,owner="factorioplus"}
  end
  check(seven.prototype.max_level==MAX_LEVEL and seven.level==7 and eight==nil and not seven.researched,"canonical route differs or granted weapon research")
  return {canonical="weapon-shooting-speed-7",mir="",maximum=MAX_LEVEL,owner=MIR}
end
local function abandonment_frame()
  local f=game.forces["abandonments"]
  if not f then
    check(not provider_present(),"Factorio+ did not create its abandonment force")
    return {index=0,seven_enabled=false,seven_visible=false,eight_enabled=false,eight_visible=false}
  end
  weapon_route(f)
  local seven=tech(f,"weapon-shooting-speed-7")
  local eight=f.technologies["weapon-shooting-speed-8"]
  local q=queue(f)
  check(q.current=="" and #q.names==0 and q.progress==0 and saved(seven)==0 and (not eight or saved(eight)==0),"abandonment force has continuation work")
  return {index=f.index,seven_enabled=seven.enabled,seven_visible=seven.visible_when_disabled,
    eight_enabled=eight~=nil and eight.enabled or false,eight_visible=eight~=nil and eight.visible_when_disabled or false}
end
local function mining_science(state,paid)
  local input=inventory(state.lab);local expected=8+paid;local rows={}
  for _,name in ipairs{"military-science-pack","utility-science-pack"} do
    local prototype=check(prototypes.item[name],"missing current science prototype "..name)
    check(prototype.science_capacity==1,"unexpected current science capacity "..name)
    local stored=state.lab.get_stored_durability(name);local durability=stored and stored.durability or 0
    local count=input.get_item_count(name);local remaining,representation
    if close(32-(count+durability),expected) then remaining=count+durability;representation="count-excludes-stored"
    elseif stored and close(32-(count-1+durability),expected) then remaining=count-1+durability;representation="count-includes-stored"
    else check(false,"ordinary mining science debit differs "..name) end
    rows[#rows+1]={name=name,supplied=32,consumed=32-remaining,remaining=remaining,representation=representation}
  end
  return rows
end
local function frame(state)
  local force,foreign=game.forces.player,assert(game.forces[FOREIGN])
  local direct=tech(force,DIRECT);local foreign_direct=tech(foreign,DIRECT);local foreign_queue=queue(foreign)
  local route=weapon_route(force);local current=queue(force)
  check(direct.level==2 and not direct.researched and direct.research_unit_count==16,"unrelated paid research terms differ")
  check(current.current==DIRECT and #current.names==2 and current.names[1]==DIRECT and current.names[2]==PROBE and current.progress>0 and current.progress<1,
    "unrelated current research or queue differs")
  check(close(force.manual_mining_speed_modifier,state.baseline+.05),"unrelated paid mining effect differs")
  check(foreign_direct.enabled==false and foreign_direct.visible_when_disabled==false and close(saved(foreign_direct),.27),"foreign disabled research differs")
  check(foreign_queue.current==PROBE and #foreign_queue.names==1 and foreign_queue.names[1]==PROBE and close(foreign_queue.progress,.42),"foreign queued research differs")
  -- This actor's lab has a void energy source, not an electric buffer. Its
  -- disabled flag plus the exact paid progress and science debit at every
  -- subsequent observation establish that the real lab has stopped.
  check(state.lab and state.lab.valid and state.lab.disabled_by_script==true,"unrelated paid lab is not disabled")
  local paid=16*current.progress
  return {route=route,level=direct.level,price=direct.research_unit_count,paid=paid,current=current,bonus=force.manual_mining_speed_modifier,science=mining_science(state,paid),abandonment=abandonment_frame(),
    foreign={disabled=foreign_direct.enabled==false,hidden=foreign_direct.visible_when_disabled==false,saved=saved(foreign_direct),queue=foreign_queue}}
end
local function same_retained(before,after)
  return before.level==after.level and before.price==after.price and close(before.paid,after.paid) and close(before.bonus,after.bonus)
    and same(before.current,after.current) and same(before.science,after.science) and same(before.foreign,after.foreign)
    and (before.abandonment.index==0 or before.abandonment.index==after.abandonment.index)
end
local function mark(stage,state)
  local value=frame(state)
  log('[MIR5_NATIVE_FIXTURE] RESULT {"case":"'..CASE..'","stage":"'..stage..'","status":"passed","target":"'..plan.target..'","route":"'..state.route..'",'
    ..'"provider_present":'..tostring(provider_present())..',"canonical_weapon":"'..value.route.canonical..'","mir_weapon":"'..value.route.mir..'","weapon_7_owner":"'..value.route.owner..'",'
    ..'"weapon_7_max_level":'..value.route.maximum..',"weapon_rows_unresearched":true,'
    ..'"abandonment_force_index":'..value.abandonment.index..',"abandonment_weapon_rows_uninvested":true,'
    ..'"abandonment_weapon7_enabled":'..tostring(value.abandonment.seven_enabled)..',"abandonment_weapon7_visible":'..tostring(value.abandonment.seven_visible)..','
    ..'"abandonment_weapon8_enabled":'..tostring(value.abandonment.eight_enabled)..',"abandonment_weapon8_visible":'..tostring(value.abandonment.eight_visible)..','
    ..'"unrelated_research":"'..DIRECT..'","unrelated_level":'..value.level..',"unrelated_next_price":'..value.price..',"unrelated_paid_units":'..value.paid..','
    ..'"current_research":"'..value.current.current..'","research_queue":["'..value.current.names[1]..'","'..value.current.names[2]..'"],'
    ..'"foreign_disabled":'..tostring(value.foreign.disabled)..',"foreign_hidden":'..tostring(value.foreign.hidden)..',"foreign_saved_progress":'..value.foreign.saved..','
    ..'"foreign_current_research":"'..value.foreign.queue.current..'","foreign_queue_progress":'..value.foreign.queue.progress..',"mining_science":['
    ..'{"name":"'..value.science[1].name..'","supplied":'..value.science[1].supplied..',"consumed":'..value.science[1].consumed..',"remaining":'..value.science[1].remaining..',"representation":"'..value.science[1].representation..'"},'
    ..'{"name":"'..value.science[2].name..'","supplied":'..value.science[2].supplied..',"consumed":'..value.science[2].consumed..',"remaining":'..value.science[2].remaining..',"representation":"'..value.science[2].representation..'"}],'
    ..'"two_cold_reload_witness":'..tostring(stage=="reload")..',"on_load_read_only":'..tostring(stage=="reload")..'}')
  return value
end
local function save(state,stage)
  state.frame=frame(state);state.complete=true;mark(stage,state);game.server_save("mir5-native-complete");loaded,reported=false,true
end
local function prepare_source()
  local force,foreign=game.forces.player,game.create_force(FOREIGN)
  local direct,probe=tech(force,DIRECT),tech(force,PROBE)
  unlock(force,direct);unlock(force,probe);unlock(foreign,tech(foreign,DIRECT));unlock(foreign,tech(foreign,PROBE))
  local foreign_direct=tech(foreign,DIRECT);foreign_direct.enabled=false;foreign_direct.visible_when_disabled=false;foreign_direct.saved_progress=.27
  check(foreign.add_research(tech(foreign,PROBE)),"could not queue foreign research");foreign.research_progress=.42
  local state={route="source",phase="first",baseline=force.manual_mining_speed_modifier,lab=make_lab(force),deadline=game.tick+18000}
  state_table()[KEY]=state
  check(direct.level==1 and direct.research_unit_count==8 and force.add_research(direct),"could not begin unrelated ordinary research")
  power(state.lab)
end
script.on_init(function()
  check(script.active_mods.base==plan.engine and script.active_mods[MIR]==plan.mir and script.active_mods[FIXTURE]==plan.version,"source identities differ")
  assert_active("source");prepare_source()
end)
script.on_configuration_changed(function(event)
  local state=check(get_state(),"configuration change lacks source state")
  local next_route=route_for(state.route);assert_active(next_route)
  local changes=event.mod_changes or {};local changed=changes.factorioplus
  if next_route=="added" or next_route=="return" then check(changed and changed.old_version==nil and changed.new_version=="2.12.6","Factorio+ add event differs")
  else check(changed and changed.old_version=="2.12.6" and changed.new_version==nil,"Factorio+ removal event differs") end
  check(changes[MIR]==nil and changes[FIXTURE]==nil,"MIR or fixture identity changed during provider transition")
  check(state.complete and same_retained(state.frame,frame(state)),"provider transition changed retained state before observation")
  state.route=next_route;state.transition_pending=true;loaded,reported=false
end)
script.on_load(function() local state=get_state();loaded=state and state.complete or false;reported=false end)
script.on_event(defines.events.on_research_finished,function(event)
  local state=get_state();if not state or event.research.force~=game.forces.player or event.research.name~=DIRECT then return end
  check(event.by_script==false and state.phase=="first","unrelated research was not an ordinary first completion")
  freeze(state.lab);state.phase="second"
end)
script.on_event(defines.events.on_tick,function()
  local state=check(get_state(),"missing fixture state")
  if state.complete then
    if state.transition_pending then
      check(same_retained(state.frame,frame(state)),"provider transition changed retained state");state.frame=frame(state);state.transition_pending=false;save(state,"initial")
    elseif loaded and not reported then check(same(frame(state),state.frame),"cold read changed retained state");mark("reload",state);reported=true end
    return
  end
  check(game.tick<=state.deadline,"unrelated ordinary research deadline")
  local force,direct=game.forces.player,tech(game.forces.player,DIRECT)
  if state.phase=="first" then power(state.lab)
  elseif state.phase=="second" then
    check(force.current_research==nil and direct.level==2 and not direct.researched and direct.research_unit_count==16,"first unrelated completion terms differ")
    check(force.add_research(direct),"could not begin unrelated partial research");state.phase="partial";power(state.lab)
  elseif state.phase=="partial" then
    if force.research_progress<.25 then power(state.lab);return end
    freeze(state.lab);check(force.add_research(tech(force,PROBE)),"could not queue unrelated tail research")
    state.phase="settle"
  elseif state.phase=="settle" then
    state.frame=frame(state);save(state,"initial")
  else check(false,"unknown fixture phase") end
end)
