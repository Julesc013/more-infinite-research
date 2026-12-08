-- New current-MIR world, never a relabelled published-MIR4 checkpoint.
-- Real named laboratory completions establish MIR and provider contributions;
-- seeded unrelated native progress is observed separately from those awards.
local phase = require("phase")
local KEY, CASE, SAVE = "current_fixed_provider_roundtrip_v1", "f200-current-fixed-provider-roundtrip", "mir5-native-complete"
local BIOFLUX, BREEDING = "recipe-prod-research_bioflux-1", "recipe-prod-research_breeding-1"
local FOREIGN_BIOFLUX, FOREIGN_FISH = "bioflux-productivity", "fish-breeding-productivity"
local POSITIVE, NEGATIVE = "mir-native-credit-research_breeding-fish-breeding-positive", "mir-native-credit-research_breeding-fish-breeding-negative"
local HEAD, TAIL = "braking-force-1", "laser-shooting-speed-1"
local PROVIDER_HEAD, PROVIDER_TAIL, PROVIDER_DISABLED = "electric-circuit-productivity", "braking-force-1", "basic-plate-productivity"
local FOREIGN_FORCE, DETACHED_FORCE = "mir-roundtrip-foreign", "mir-roundtrip-detached"
local RECIPES = {"bioflux", "fish-breeding", "biter-egg", "pentapod-egg"}
local UINT32_MAX, DEADLINE = 4294967295, 60 * 60 * 10
local loaded, logged, pending_save = false, false, false

local function fail(message) error("[current-fixed-provider-roundtrip] " .. message) end
local function close(a, b) return type(a) == "number" and type(b) == "number" and math.abs(a-b) <= .000001 end
local function copy(value)
  if type(value) ~= "table" then return value end
  local out = {}; for k,v in pairs(value) do out[k] = copy(v) end; return out
end
local function same(a, b)
  if type(a) ~= type(b) then return false end
  if type(a) ~= "table" then return a == b end
  for k,v in pairs(a) do if not same(v,b[k]) then return false end end
  for k in pairs(b) do if a[k] == nil then return false end end
  return true
end
local function optional(force, name)
  local value = force and force.technologies[name]
  return value and value.valid ~= false and value or nil
end
local function tech(force, name)
  local value = optional(force,name)
  if not value or value.name ~= name then fail("technology missing: " .. name) end
  return value
end
local function prerequisites(value)
  for _, prerequisite in pairs(value.prerequisites) do prerequisite.research_recursive() end
end
local function status(force, name)
  local value = tech(force,name)
  return {level=value.level, researched=value.researched, enabled=value.enabled, visible=value.visible_when_disabled,
    maximum=value.prototype.max_level, saved=value.saved_progress, count=value.research_unit_count, energy=value.research_unit_energy}
end
local function check_row(force, name, level, enabled, visible, saved, count)
  local row = status(force,name)
  if row.level ~= level or row.researched ~= false or row.enabled ~= enabled or row.visible ~= visible
      or row.maximum ~= UINT32_MAX or not close(row.saved,saved) or row.count ~= count then
    fail(name .. " native row differs: " .. helpers.table_to_json(row))
  end
  return row
end
local function queue(force)
  local native = force.research_queue
  if type(native) ~= "table" then fail("native queue missing") end
  local n, out = 0, {}
  for i,t in pairs(native) do
    if type(i) ~= "number" or i < 1 or i%1 ~= 0 or not t or type(t.name) ~= "string" then fail("malformed native queue") end
    n = n+1
  end
  if n > 1000 then fail("queue observation exceeds fixture bound") end
  for i=1,n do
    local t = native[i]; if not t then fail("sparse native queue") end
    out[i] = {name=t.name, level=t.level, saved=t.saved_progress, count=t.research_unit_count, energy=t.research_unit_energy}
  end
  local head = force.current_research
  if (head and (not out[1] or out[1].name ~= head.name)) or (not head and n > 0) then fail("unsettled queue observation") end
  return {current=head and head.name or false, level=head and head.level or false, progress=force.research_progress, queue=out}
end
local function seed_queue(force, head, tail)
  local a,b = tech(force,head),tech(force,tail)
  if a.researched or b.researched or not a.enabled or not b.enabled or a.saved_progress ~= 0 or b.saved_progress ~= 0 then
    fail("unrelated queue targets are not initially open")
  end
  a.saved_progress=.27; b.saved_progress=.42
  force.research_queue={a,b}; force.research_progress=.27
  local frame=queue(force)
  if frame.current~=head or #frame.queue~=2 or frame.queue[2].name~=tail or not close(frame.progress,.27)
      or not close(a.saved_progress,0) or not close(b.saved_progress,.42) then fail("failed to seed independent queue") end
  return frame
end
local function assert_player_queue(state)
  local frame=queue(game.forces.player)
  if not same(frame,state.player_queue) then fail("surviving ordered native player work changed") end
  return frame
end
local function bonuses(force)
  local out={}
  for _,name in ipairs(RECIPES) do
    local recipe=force.recipes[name]; if not recipe then fail("recipe absent: "..name) end
    out[name]=recipe.productivity_bonus
  end
  return out
end
local function check_effects(state, bioflux, fish, egg)
  local actual=bonuses(game.forces.player)
  for name,amount in pairs({bioflux=bioflux,["fish-breeding"]=fish,["biter-egg"]=egg,["pentapod-egg"]=egg}) do
    if not close(actual[name],state.baseline[name]+amount) then fail("earned effect changed: "..name) end
  end
  return actual
end
local function inventory(state)
  local lab=state.lab
  if not lab or lab.valid==false then fail("native biolab absent") end
  return assert(lab.get_inventory(defines.inventory.lab_input),"lab input absent")
end
local function freeze(state)
  state.lab.active=false; state.lab.energy=0; inventory(state).clear()
end
local function assert_frozen(state)
  if state.lab.active~=false or state.lab.energy~=0 or not inventory(state).is_empty() then fail("native source lab not frozen") end
end
local function check_accelerated(value)
  if value.research_unit_count~=1 or value.research_unit_energy~=60 then fail("named lab acceleration differs: "..value.name) end
end

local function start_payment(state, name)
  local player=game.forces.player
  assert_player_queue(state)
  local value=tech(player,name)
  if value.researched or not value.enabled or value.saved_progress~=0 then fail("actual lab target unavailable: "..name) end
  check_accelerated(value)
  local head,tail=tech(player,HEAD),tech(player,TAIL)
  head.saved_progress=player.research_progress
  player.research_queue={value,head,tail}
  local frame=queue(player)
  if frame.current~=name or #frame.queue~=3 or frame.queue[2].name~=HEAD or frame.queue[3].name~=TAIL
      or not close(frame.progress,0) or not close(head.saved_progress,.27) or not close(tail.saved_progress,.42) then fail("could not prepend actual lab target") end
  local input=inventory(state); input.clear()
  local packs={}
  for _,ingredient in ipairs(value.research_unit_ingredients) do
    if ingredient.amount~=1 or input.insert{name=ingredient.name,count=100}~=100 then fail("named lab inputs differ") end
    packs[ingredient.name]=100
  end
  -- No scripted level/researched grant for any of the lab targets.
  state.pending={name=name, level=value.level, packs=packs, energy=value.research_unit_energy, count=value.research_unit_count}
  state.lab.active=true; state.lab.energy=1000000000
end

local function seed_foreign_observer(state)
  local foreign=game.forces[state.foreign_index]
  for _,name in ipairs({PROVIDER_HEAD,PROVIDER_TAIL,PROVIDER_DISABLED}) do prerequisites(tech(foreign,name)) end
  local disabled=tech(foreign,PROVIDER_DISABLED)
  if not disabled.enabled or disabled.researched or disabled.level~=1 or disabled.saved_progress~=0 then fail("foreign provider sentinel is not uninvested") end
  -- This independent force, not MIR, owns this explicitly seeded disablement.
  disabled.enabled=false; disabled.visible_when_disabled=true
  state.provider_queue=seed_queue(foreign,PROVIDER_HEAD,PROVIDER_TAIL)
end

local function provider_observation(state)
  local foreign,player=game.forces[state.foreign_index],game.forces.player
  local function present(force,name) return optional(force,name) and status(force,name) or false end
  return {queue=queue(foreign),current=present(foreign,PROVIDER_HEAD),tail=present(foreign,PROVIDER_TAIL),
    pre_disabled=present(foreign,PROVIDER_DISABLED),bioflux=present(player,FOREIGN_BIOFLUX),fish=present(player,FOREIGN_FISH)}
end

local function witness(state)
  local stage=phase.current(script.active_mods)
  if not state.completed or state.stage~=stage.name then fail("unexpected current fixture phase") end
  local player,foreign,detached=game.forces.player,game.forces[state.foreign_index],game.forces[state.detached_index]
  if not foreign or foreign.name~=FOREIGN_FORCE or not detached or detached.name~=DETACHED_FORCE then fail("opposing force missing") end
  local preferred=stage.name=="preferred"
  local retired=stage.providers and not stage.prefer
  local saved=state.payments
  local wanted=preferred and {BIOFLUX,BREEDING} or {BIOFLUX,BREEDING,BREEDING,FOREIGN_BIOFLUX,FOREIGN_FISH}
  if #saved~=#wanted then fail("actual ordinary lab count differs") end
  for i,name in ipairs(wanted) do
    local payment=saved[i]
    if payment.name~=name or payment.level~=(i==3 and 2 or 1) or payment.count~=1 or payment.energy~=60 then fail("ordinary lab witness differs at "..i) end
  end
  local player_frame=assert_player_queue(state)
  local d=queue(detached)
  if d.current~=false or #d.queue~=0 or not close(tech(detached,HEAD).saved_progress,.27) then fail("independent detached work changed") end
  local bioflux=check_row(player,BIOFLUX,2,not retired,false,0,1)
  local breeding=check_row(player,BREEDING,preferred and 2 or 3,true,false,0,1)
  local positive=check_row(player,POSITIVE,retired and 2 or 1,false,false,0,1)
  local negative=check_row(player,NEGATIVE,stage.name=="removed" and 2 or 1,false,false,0,1)
  local sentinel=check_row(foreign,BIOFLUX,1,false,false,0,1)
  local native=provider_observation(state)
  local owned_amount=preferred and .1 or .2
  local source_amount=stage.name=="foreign" and .2 or .1
  local effects=check_effects(state,source_amount,source_amount,owned_amount)
  if stage.name=="preferred" then
    check_row(player,FOREIGN_BIOFLUX,1,false,true,0,1); check_row(player,FOREIGN_FISH,1,false,true,0,1)
  elseif stage.name=="foreign" then
    check_row(player,FOREIGN_BIOFLUX,2,true,false,0,1); check_row(player,FOREIGN_FISH,2,true,false,0,1)
    check_row(foreign,PROVIDER_DISABLED,1,false,true,0,2500)
    if not same(native.queue,state.provider_queue) then fail("provider-specific native queue changed before removal") end
  elseif stage.name=="removed" then
    if native.bioflux~=false or native.fish~=false or native.current~=false or native.pre_disabled~=false then fail("removed foreign prototype remains") end
  else
    check_row(player,FOREIGN_BIOFLUX,1,true,false,0,1); check_row(player,FOREIGN_FISH,1,true,false,0,1)
    check_row(foreign,PROVIDER_HEAD,1,true,false,0,1000); check_row(foreign,PROVIDER_DISABLED,1,true,false,0,2500)
  end
  assert_frozen(state)
  return {phase=stage.name,mir_actual_labs=preferred and 2 or 3,provider_actual_labs=preferred and 0 or 2,
    payments=copy(saved),baseline=copy(state.baseline),effects=effects,mir_bioflux=bioflux,mir_breeding=breeding,
    positive=positive,negative=negative,retained_foreign_mir=sentinel,player_queue=player_frame,
    detached={row=status(detached,HEAD),queue=d},provider_native=native,lab_frozen=true,
    transition=copy(state.transition or false)}
end

local function marker(stage,frame)
  -- Removed provider work is an actual engine observation, not replay authority.
  log("[MIR5_NATIVE_FIXTURE] REMOVAL_OBSERVATION "..helpers.table_to_json(frame.provider_native))
  local out=copy(frame);out.on_load_read_only=stage=="reload"
  log("[MIR5_NATIVE_FIXTURE] RESULT "..helpers.table_to_json({case=CASE,stage=stage,status="passed",qualification="native-runner-readback-required",witnesses=out}))
end
local function complete(state)
  state.completed=true;state.frame=witness(state);pending_save=true
end

script.on_init(function()
  local _,version=phase.current(script.active_mods,"preferred")
  if storage[KEY]~=nil then fail("fresh source unexpectedly has fixture history") end
  local player=game.forces.player
  -- Establish all named laboratory prerequisites before recording the
  -- independent native bonus baseline, including the later provider labs.
  for _,name in ipairs({BIOFLUX,BREEDING,FOREIGN_BIOFLUX,FOREIGN_FISH,HEAD,TAIL}) do prerequisites(tech(player,name)) end
  for _,name in ipairs({BIOFLUX,BREEDING}) do
    local value=tech(player,name);if value.level~=1 or value.researched or value.saved_progress~=0 then fail("fresh lab target already invested") end
  end
  local foreign=game.create_force(FOREIGN_FORCE)
  local sentinel=tech(foreign,BIOFLUX)
  if not sentinel.enabled or sentinel.level~=1 or sentinel.saved_progress~=0 then fail("foreign MIR sentinel not initially open") end
  sentinel.enabled=false;sentinel.visible_when_disabled=false
  local detached=game.create_force(DETACHED_FORCE)
  local parked=tech(detached,HEAD);prerequisites(parked)
  if parked.researched or parked.saved_progress~=0 or not parked.enabled then fail("detached native target not initially open") end
  parked.saved_progress=.27
  local lab=game.surfaces[1].create_entity{name="biolab",position={0,0},force=player}
  if not lab or lab.valid==false then fail("could not create native biolab") end
  local state={stage="preferred",version=version,completed=false,baseline=bonuses(player),payments={},lab=lab,
    foreign_index=foreign.index,detached_index=detached.index,player_queue=seed_queue(player,HEAD,TAIL),deadline=game.tick+DEADLINE}
  storage[KEY]=state;start_payment(state,BIOFLUX)
end)

script.on_configuration_changed(function(event)
  loaded,logged,pending_save=false,false,false
  local stage,version=phase.current(script.active_mods)
  phase.check_transition(script.active_mods,stage,version,event)
  local state=storage[KEY]
  if type(state)~="table" or state.version~=stage.previous or not state.completed then fail("missing completed current predecessor") end
  state.stage,state.version,state.completed=stage.name,version,false
  state.transition={startup_changed=event.mod_startup_settings_changed,from=stage.previous,to=version,providers=stage.providers}
  assert_player_queue(state);assert_frozen(state)
  if stage.name=="foreign" then
    check_row(game.forces.player,BIOFLUX,2,false,false,0,1)
    check_row(game.forces[state.foreign_index],BIOFLUX,1,false,false,0,1)
    state.deadline=game.tick+DEADLINE;start_payment(state,BREEDING)
  else
    -- Capture the actual native removal/re-entry observation after the
    -- configuration callback has returned and the engine settles its queue.
    state.observe_only=true;state.deadline=game.tick+DEADLINE
  end
end)

script.on_event(defines.events.on_research_finished,function(event)
  local state=storage[KEY]
  if not state or not state.pending or not event.research or event.research.force~=game.forces.player then return end
  local p=state.pending
  if event.research.name~=p.name then fail("unexpected research completed while actual lab was paying") end
  if p.done then fail("unexpected duplicate completion") end
  -- The inventories may retain a partly drained science pack. Record their
  -- actual whole-item counts, never fabricate a whole-pack debit.
  p.remaining={};local input=inventory(state)
  for name in pairs(p.packs) do p.remaining[name]=input.get_item_count(name) end
  p.done=true;freeze(state)
end)

script.on_load(function()
  local state=storage[KEY]
  loaded=type(state)=="table" and state.completed==true
  logged,pending_save=false,false
end)

script.on_event(defines.events.on_tick,function()
  local state=storage[KEY]
  if type(state)~="table" then return end
  if pending_save then
    local frame=witness(state);if not same(frame,state.frame) then fail("state changed before save") end
    marker("initial",frame);game.server_save(SAVE);pending_save=false;return
  end
  if loaded and not logged then
    local frame=witness(state);if not same(frame,state.frame) then fail("cold load changed complete native frame") end
    marker("reload",frame);logged=true;return
  end
  if state.completed then return end
  if game.tick>state.deadline then fail("bounded actual laboratory deadline reached") end
  if state.observe_only then
    local foreign=game.forces[state.foreign_index]
    if not foreign.current_research and #foreign.research_queue>0 then return end
    state.observe_only=nil;complete(state);return
  end
  local p=state.pending
  if not p then fail("missing actual laboratory job") end
  if not p.done then state.lab.energy=1000000000;return end
  local player=game.forces.player
  if not player.current_research then return end -- native completion can expose a temporary gap
  assert_player_queue(state)
  local paid=tech(player,p.name)
  if paid.level~=p.level+1 or paid.researched or paid.saved_progress~=0 then fail("native ordinary lab did not advance exactly one level") end
  state.payments[#state.payments+1]=p;state.pending=nil
  if state.stage=="preferred" then
    if p.name==BIOFLUX then check_effects(state,.1,0,0);start_payment(state,BREEDING)
    else complete(state) end
  elseif p.name==BREEDING then check_effects(state,.1,.1,.2);start_payment(state,FOREIGN_BIOFLUX)
  elseif p.name==FOREIGN_BIOFLUX then check_effects(state,.2,.1,.2);start_payment(state,FOREIGN_FISH)
  elseif p.name==FOREIGN_FISH then seed_foreign_observer(state);complete(state)
  else fail("unexpected phase completion") end
end)
