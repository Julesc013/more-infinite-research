-- Actual native research initiation and observation through the read-only URQ
-- public interface. No writes to upstream state, and no custom queue seeding.
local KEY, CASE, SAVE = "current_urq_coexistence_v1", "f210-current-urq-coexistence", "mir5-native-complete"
local GEAR, FOREIGN, SENTINEL = "recipe-prod-research_gears-1", "weapon-shooting-speed-1", "weapon-shooting-speed-2"
local SCIENCE = {"automation-science-pack", "logistic-science-pack", "chemical-science-pack", "production-science-pack"}
local loaded, logged = false, false
local function fail(message) error("[current-urq-coexistence] " .. message) end
local function check(condition, message) if not condition then fail(message) end end
local function close(a,b) return type(a)=="number" and math.abs(a-b)<.000001 end
local function same(a,b)
  if type(a)~=type(b) then return false end
  if type(a)~="table" then return a==b end
  for k,v in pairs(a) do if not same(v,b[k]) then return false end end
  for k in pairs(b) do if a[k]==nil then return false end end
  return true
end
local function closure()
  local expected={base="2.1.24", ["more-infinite-research"]="5.0.21058", UltimateResearchQueue2="2.1.3",
    flib="0.17.2", ["mir-fixture-current-urq-coexistence"]="0.2.0", ["mir-fixture-mir5-active-mods-observer"]="0.1.0"}
  for name,version in pairs(expected) do check(script.active_mods[name]==version,"wrong active package: "..name) end
  for name in pairs(script.active_mods) do check(name=="core" or expected[name]~=nil,"unexpected active package: "..name) end
  check(remote.interfaces.urq and remote.interfaces.urq.get_queue,"public URQ query absent")
end
local function gear(force)
  local t=force.technologies[GEAR]
  check(t and t.valid and t.enabled and not t.researched and t.prototype.max_level==4294967295
    and t.research_unit_count==1 and t.research_unit_energy==60,"native accelerated gear terms differ")
  return t
end
local function queues(force)
  local public=remote.call("urq","get_queue",force.index)
  local native=force.research_queue
  check(type(public)=="table" and type(native)=="table","queue read unavailable")
  local function frame(queue)
    local result={}
    for i,t in ipairs(queue) do
      check(t and t.valid and t.force==force,"queue must expose native technologies on this force")
      result[i]={name=t.name,level=t.level}
    end
    check(#result==#queue,"queue contains missing entries")
    return result
  end
  return frame(native),frame(public)
end
local function heads(force,level)
  local native,public=queues(force); local head=force.current_research
  check(head and head.name==GEAR and head.level==level and #native==1 and #public==1
    and native[1].name==GEAR and native[1].level==level and same(native,public),"URQ and native active heads differ")
  return native,public
end
local function foreign_frame(force)
  local foreign,sentinel=force.technologies[FOREIGN],force.technologies[SENTINEL]
  check(foreign and foreign.researched and foreign.level==1 and sentinel and sentinel.level==2
    and not sentinel.researched and not sentinel.enabled and sentinel.visible_when_disabled
    and close(sentinel.saved_progress,.37),"seeded unrelated Base sentinel changed")
  local bullet,shotgun=force.get_gun_speed_modifier("bullet"),force.get_gun_speed_modifier("shotgun-shell")
  check(close(bullet,.1) and close(shotgun,.1),"seeded Base gun-speed effect changed")
  return {name=FOREIGN,researched=true,bullet=bullet,shotgun=shotgun,sentinel=SENTINEL,
    sentinel_level=sentinel.level,sentinel_saved=sentinel.saved_progress,sentinel_enabled=false}
end
local function inventory(state)
  check(state.lab and state.lab.valid,"native lab missing")
  return assert(state.lab.get_inventory(defines.inventory.lab_input))
end
local function counts(state)
  local result={};local inv=inventory(state)
  for _,name in ipairs(SCIENCE) do result[name]=inv.get_item_count(name) end
  return result
end
local function freeze(state)
  state.lab.disabled_by_script=true;state.lab.energy=0
end
local function start(state,level)
  local force=game.forces.player;local t=gear(force)
  check(t.level==level and t.saved_progress==0 and not force.current_research,"new native gear target is not fresh")
  local native,public=queues(force)
  check(#native==0 and #public==0,"queue not empty before initiation")
  check(force.add_research(t),"native add_research rejected target")
  state.phase="head";state.level=level;state.started=game.tick
end
local function witness(state)
  closure()
  local force=game.forces.player;local t=gear(force)
  local native,public=heads(force,2);local progress=force.research_progress
  check(t.level==2 and t.saved_progress==0 and progress>0 and progress<1,"actual partial second level is absent")
  check(close(force.recipes["iron-gear-wheel"].productivity_bonus,.1),"paid native gear reward differs")
  check(state.lab.active==false and state.lab.energy==0,"lab not frozen")
  check(state.completions==1 and state.first_head and state.paid and state.first_inputs,
    "native first completion witness absent")
  return {gameplay="native-head-and-public-urq-query",first_head=state.first_head,completed_level=1,
    completions=state.completions,first_pack_inputs=state.first_inputs,first_pack_remaining=state.paid,
    current=GEAR,level=t.level,count=t.research_unit_count,time=t.research_unit_energy,progress=progress,
    native_queue=native,urq_queue=public,gear_productivity=force.recipes["iron-gear-wheel"].productivity_bonus,
    partial_pack_remaining=counts(state),foreign=foreign_frame(force)}
end
local function marker(stage,value)
  log("[MIR5_NATIVE_FIXTURE] RESULT "..helpers.table_to_json({case=CASE,stage=stage,status="passed",witnesses=value}))
end

script.on_init(function()
  closure()
  local force=game.forces.player
  for _,name in ipairs(SCIENCE) do force.technologies[name].research_recursive() end
  -- A named, separate Base reward is explicitly seeded, not called paid.
  force.technologies[FOREIGN].research_recursive()
  local foreign,sentinel=force.technologies[FOREIGN],force.technologies[SENTINEL]
  check(foreign.researched and sentinel.enabled and not sentinel.researched and sentinel.saved_progress==0,"Base setup differs")
  sentinel.saved_progress=.37;sentinel.enabled=false;sentinel.visible_when_disabled=true
  foreign_frame(force)
  check(gear(force).level==1 and close(force.recipes["iron-gear-wheel"].productivity_bonus,0),"gear already earned")
  local surface=game.surfaces[1]
  surface.request_to_generate_chunks({0,0},1);surface.force_generate_chunk_requests()
  local position=assert(surface.find_non_colliding_position("lab",{0,0},32,.5))
  local lab=assert(surface.create_entity{name="lab",position=position,force=force})
  local state={lab=lab,phase="start",level=1,completions=0,deadline=game.tick+18000}
  storage[KEY]=state;freeze(state)
end)

script.on_event(defines.events.on_research_finished,function(event)
  local state=storage[KEY]
  if not state or not event.research or event.research.force~=game.forces.player then return end
  check(state.phase=="pay" and state.level==1 and event.research.name==GEAR and state.completions==0,
    "unexpected research finished")
  state.completions=1;state.paid=counts(state);freeze(state);state.phase="settle"
end)

script.on_load(function()
  local state=storage[KEY];loaded=type(state)=="table" and state.phase=="complete";logged=false
end)

script.on_event(defines.events.on_tick,function()
  local state=storage[KEY];if not state then return end
  if state.phase=="complete" then
    if loaded and not logged then
      local actual=witness(state)
      check(same(actual,state.frame),"cold load changed native/URQ/paid/foreign witness")
      marker("reload",actual);logged=true
    end
    return
  end
  check(game.tick<=state.deadline,"bounded actual laboratory deadline reached")
  local force=game.forces.player
  if state.phase=="start" then start(state,1)
  elseif state.phase=="head" then
    -- URQ handles the native on_research_started and schedules its own update.
    if game.tick<=state.started+2 then return end
    local native,public=heads(force,state.level)
    local input=inventory(state);input.clear()
    for _,name in ipairs(SCIENCE) do check(input.insert{name=name,count=25}==25,"could not supply named lab science") end
    if state.level==1 then
      state.first_head={native=native,urq=public};state.first_inputs=counts(state)
    end
    state.phase="pay";state.lab.disabled_by_script=false;state.lab.energy=1000000000
  elseif state.phase=="settle" then
    -- Let both queues retire the genuinely completed first level.
    if force.current_research then return end
    local native,public=queues(force)
    if #native~=0 or #public~=0 then return end
    check(gear(force).level==2 and close(force.recipes["iron-gear-wheel"].productivity_bonus,.1),"first paid reward differs")
    start(state,2)
  elseif state.phase=="pay" then
    heads(force,state.level)
    if state.level==2 and force.research_progress>0 then
      check(force.research_progress<1,"second research completed instead of partial work")
      freeze(state);state.phase="freeze";return
    end
    state.lab.energy=1000000000
  elseif state.phase=="freeze" then
    state.phase="complete";state.frame=witness(state)
    marker("initial",state.frame);game.server_save(SAVE)
  else fail("unknown fixture phase") end
end)
