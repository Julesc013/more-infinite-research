require("__base__/script/freeplay/control.lua")

-- Adopted from the retained mir534 parked-provider lifecycle scenario, actor
-- SHA256 3E20098B7A25A0D0761C35E27C61788496E9430CC74B34501392E22F99003371.
-- The departure payment is unchanged. The new test action is scoped to a
-- saved, provider-absent copy; no MIR records are read or written by this actor.
local CURRENT, PARKED = "mir-paid-current", "mir-paid-parked"
local OWNER, PRIVATE, CREDIT = "mir-worker-storage-default-4", "mir-worker-storage-preservation-4",
  "mir-worker-storage-provider-credit-4"
local HEAD, TIER5, TIER6 = "worker-robots-storage-4", "worker-robots-storage-5", "worker-robots-storage-6"
local PHYSICAL, GATE = "physical-projectile-damage-1", "mir-fixture-cargo-prerequisite"
local FERRUM, PLANETS = "planet-ferrum", "PlanetsLib"
local absent_packs = {
  "automation-science-pack", "logistic-science-pack", "chemical-science-pack",
  "production-science-pack", "utility-science-pack", "electromagnetic-science-pack",
}
local provider_packs = {
  "automation-science-pack", "logistic-science-pack", "chemical-science-pack",
  "production-science-pack", "utility-science-pack", "ferrum-robotics-science-pack",
}
local observed_packs = {}
for _, name in ipairs(script.active_mods[FERRUM] and provider_packs or absent_packs) do
  observed_packs[#observed_packs+1] = name
end
if script.active_mods[FERRUM] then observed_packs[#observed_packs+1] = "electromagnetic-science-pack" end
observed_packs[#observed_packs+1] = "military-science-pack"

local function lab_for_unit(name, unit)
  for _, surface in pairs(game.surfaces) do
    for _, lab in ipairs(surface.find_entities_filtered{type="lab", force=game.forces[name]}) do
      if lab.unit_number == unit then return lab end
    end
  end
  error("protected lab identity differs: " .. name .. "/" .. unit)
end

local function lab_for(name)
  return lab_for_unit(name, name == CURRENT and 6 or 7)
end

local function secondary_lab()
  return lab_for_unit(game.forces[PARKED] and PARKED or CURRENT, 7)
end

local function pack_counts(lab, names)
  local inventory = lab.get_inventory(defines.inventory.lab_input)
  local counts = {}
  for _, name in ipairs(names) do counts[name] = inventory.get_item_count(name) end
  return counts
end

local function tech(technology)
  if not technology then return false end
  return {level=technology.level, researched=technology.researched, enabled=technology.enabled,
    visible=technology.visible_when_disabled, saved=technology.saved_progress, price=technology.research_unit_count}
end

local function lab_frame(lab)
  return {lab_unit=lab.unit_number, lab_force_name=lab.force.name, lab_force_index=lab.force.index,
    lab_active=lab.active, lab_disabled_by_script=lab.disabled_by_script, packs=pack_counts(lab, observed_packs)}
end

local function lifecycle_frame(name)
  local force = game.forces[name]
  if not force then return false end
  local result = lab_frame(lab_for(name))
  local technologies = force.technologies
  result.name, result.index = force.name, force.index
  result.bonus = force.worker_robots_storage_bonus
  result.owner, result.private = tech(technologies[OWNER]), tech(technologies[PRIVATE])
  result.credit, result.head = tech(technologies[CREDIT]), tech(technologies[HEAD])
  result.tier5, result.tier6 = tech(technologies[TIER5]), tech(technologies[TIER6])
  result.physical, result.gate = tech(technologies[PHYSICAL]), technologies[GATE].researched
  result.queue, result.queue_levels = {}, {}
  for _, entry in ipairs(force.research_queue or {}) do
    result.queue[#result.queue+1], result.queue_levels[#result.queue_levels+1] = entry.name, entry.level
  end
  result.current = force.current_research and force.current_research.name or false
  result.progress, result.lab_speed = force.research_progress, force.laboratory_speed_modifier
  return result
end

local function observe_absence(phase, action)
  assert(not script.active_mods[FERRUM] and not script.active_mods[PLANETS], "provider must be absent")
  log("[mir-provider-absence-lifecycle] " .. helpers.table_to_json({
    phase=phase, action=action or false, tick=game.tick, mods=script.active_mods,
    current=lifecycle_frame(CURRENT), parked=lifecycle_frame(PARKED), secondary_lab=lab_frame(secondary_lab()),
  }))
end

if not script.active_mods["planet-ferrum"] then

assert(not script.active_mods[PLANETS], "provider departure must also omit PlanetsLib")
local PACKS = absent_packs
local emitted = false

local function frame(name, worker_id)
  local force = game.forces[name]
  local worker = force.technologies[worker_id]
  local lab = lab_for(name)
  local inventory = lab.get_inventory(defines.inventory.lab_input)
  local queue, packs = {}, {}
  for _, entry in ipairs(force.research_queue or {}) do queue[#queue+1] = entry.name end
  for _, pack in ipairs(PACKS) do packs[pack] = inventory.get_item_count(pack) end
  return {
    bonus=force.worker_robots_storage_bonus, level=worker.level, enabled=worker.enabled,
    saved=worker.saved_progress, price=worker.research_unit_count, queue=queue,
    current=force.current_research and force.current_research.name or false, progress=force.research_progress,
    lab_active=lab.active, lab_speed=force.laboratory_speed_modifier, packs=packs,
  }
end


local function emit(phase, test)
  local credits = {}
  for _, name in ipairs({CURRENT, PARKED}) do
    local force = game.forces[name]
    local credit = assert(force.technologies[CREDIT])
    local holder = assert(force.technologies[PRIVATE])
    assert(not credit.enabled and not credit.visible_when_disabled and not credit.researched)
    assert(holder.level == 4 and holder.saved_progress == 0 and not holder.enabled)
    credits[name] = credit.level
  end
  log("[mir-provider-removal-native] " .. helpers.table_to_json({
    phase=phase, mods=script.active_mods, current=frame(CURRENT, OWNER), parked=frame(PARKED, OWNER),
    credits=credits, supplied=test.supplied, paused=game.tick_paused,
  }))
end

commands.add_command("mir-test-provider-absence-lifecycle", "Observe or change the saved provider-absent test force.", function(command)
  assert(not command.player_index, "provider lifecycle fixture requires the server console")
  local removal = storage.provider_removal_gameplay
  assert(removal and removal.state == "saved", "the provider removal payment has not finished")
  local action = command.parameter
  assert(action == "untouched" or action == "reset" or action == "merge", "expected untouched, reset or merge")
  assert(not storage.provider_absence_lifecycle and game.forces[PARKED],
    "use an independent removal successor copy for each absence action")
  observe_absence("before", action)
  local test = {action=action}
  storage.provider_absence_lifecycle = test
  emitted = false
  -- The native API and its MIR lifecycle callbacks own the force mutation.
  -- Do not catch a refusal and pretend the requested operation succeeded.
  if action == "reset" then
    game.forces[PARKED].reset()
  elseif action == "merge" then
    game.merge_forces(PARKED, CURRENT)
  end
  test.invoked = true
end)

script.on_nth_tick(1, function()
  local test = storage.provider_removal_gameplay
  if not test then
    local current, parked = frame(CURRENT, OWNER), frame(PARKED, OWNER)
    assert(current.current == OWNER and current.level == 6 and current.price == 1518)
    assert(parked.level == 5 and parked.saved == 0.23000439174322565 and parked.price == 1012)
    assert(current.bonus == 5 and parked.bonus == 5 and not game.tick_paused)
    assert(current.queue[2] == "physical-projectile-damage-1" and #current.queue == 2)
    test = {state="working", supplied={}, lab_speed=current.lab_speed}
    storage.provider_removal_gameplay = test
    emit("restored", test)
    game.forces[CURRENT].laboratory_speed_modifier = 2000
    lab_for(CURRENT).disabled_by_script = false
  elseif test.state == "working" then
    local lab = lab_for(CURRENT)
    lab.energy = 100000000
    local inventory = lab.get_inventory(defines.inventory.lab_input)
    for _, pack in ipairs(PACKS) do
      if inventory.get_item_count(pack) > 90 then return end
    end
    for _, pack in ipairs(PACKS) do
      local inserted = inventory.insert{name=pack, count=100}
      assert(inserted == 100, "diagnostic lab refill did not fit")
      test.supplied[pack] = (test.supplied[pack] or 0) + inserted
    end
  elseif test.state == "finished" then
    -- This fixture owns the gate. Only the separate parked force loses it.
    game.forces[PARKED].technologies["mir-fixture-cargo-prerequisite"].researched = false
    test.state, emitted = "saved", true
    emit("closed", test)
    game.server_save("provider-removal-successor")
  elseif test.state == "saved" and not emitted then
    local lifecycle = storage.provider_absence_lifecycle
    if not lifecycle then
      emitted = true
      emit("cold", test)
      observe_absence("ready", false)
    elseif lifecycle.invoked then
      if lifecycle.action == "merge" and game.forces[PARKED] then return end
      emitted = true
      if lifecycle.settled then
        observe_absence("cold-absence", lifecycle.action)
      else
        -- Record the action only after its native completion and readback.
        -- A retained credit on reset is adverse, not a fixture entitlement.
        if lifecycle.action == "reset" and game.forces[PARKED].technologies[CREDIT].level ~= 4 then
          observe_absence("reset-refused", lifecycle.action)
          error("force reset retained native provider credit")
        end
        lifecycle.settled = true
        observe_absence("after", lifecycle.action)
      end
    end
  end
end)
script.on_event(defines.events.on_research_finished, function(event)
  local test = storage.provider_removal_gameplay
  if not test or test.state ~= "working" or event.research.force.name ~= CURRENT then return end
  assert(event.by_script == false and event.research.name == OWNER, "expected ordinary MIR cargo research")
  lab_for(CURRENT).disabled_by_script = true
  event.research.force.laboratory_speed_modifier = test.lab_speed
  test.state, test.lab_speed = "finished", nil
end)

  return
end

assert(script.active_mods[FERRUM] == "0.1.5" and script.active_mods[PLANETS] == "2.4.0",
  "provider restoration selection differs")
local emitted = false

local frame = lifecycle_frame

local function emit(phase, test)
  log("[mir-provider-return-native] " .. helpers.table_to_json({
    phase=phase, action=test.action or false, mods=script.active_mods,
    current=frame(CURRENT), parked=frame(PARKED), secondary_lab=lab_frame(secondary_lab()),
    supplied=test.supplied, spent=test.spent, paused=game.tick_paused,
  }))
end

local function work(force, test, count_supply)
  local lab = lab_for(CURRENT)
  lab.energy = 100000000
  local inventory = lab.get_inventory(defines.inventory.lab_input)
  for _, item in ipairs(force.current_research.research_unit_ingredients) do
    if inventory.get_item_count(item.name) <= 90 then
      local inserted = inventory.insert{name=item.name, count=100}
      assert(inserted == 100, "diagnostic lab rejected " .. item.name)
      if count_supply then test.supplied[item.name] = (test.supplied[item.name] or 0) + inserted end
    end
  end
end

commands.add_command("mir-test-provider-absence-lifecycle", "Resume the untouched force or pay returned native work.", function(command)
  assert(not command.player_index, "provider lifecycle fixture requires the server console")
  local test = storage.provider_return_gameplay
  assert(test and test.state == "lifecycle", "the returned provider fixture is not ready")
  local action = command.parameter
  if action == "resume-untouched" then
    assert(test.action == "untouched" and not test.resume_requested, "only the untouched force may resume archived work")
    local parked = frame(PARKED)
    assert(not parked.gate and not parked.tier6.enabled and parked.tier6.saved == 0.3125
      and parked.tier6.price == 1518 and #parked.queue == 1 and parked.queue[1] == PHYSICAL,
      "the preserved deferred provider work is not ready")
    -- Open only the fixture prerequisite. The separate MIR recovery command
    -- must admit and requeue the old paid work itself.
    test.resume_requested = true
    game.forces[PARKED].technologies[GATE].researched = true
    emit("resume-ready", test)
    return
  end
  assert(action == "pay", "expected resume-untouched or pay")
  assert(test.action ~= "untouched" or test.resume_observed, "observe the untouched native resume before payment")
  local force, lab = game.forces[CURRENT], lab_for(CURRENT)
  assert(force.current_research and force.current_research.name == PHYSICAL,
    "the independently retained ordinary research is not first")
  local other = secondary_lab()
  -- An explicitly reset force has no research to pay. Its entity activation
  -- flag is a native observation, not a reason to manufacture a matching flag.
  assert(not lab.active and (test.action == "reset" or not other.active), "unexpected additional native lab activity")
  -- Only the selected fixture lab may pay this research. Preserve the other
  -- lab's pre-payment isolation flag and inventory, including after a merge.
  test.secondary_disabled, test.secondary_packs = other.disabled_by_script, pack_counts(other, observed_packs)
  other.disabled_by_script = true
  test.lab_speed = force.laboratory_speed_modifier
  test.state = "physical"
  force.laboratory_speed_modifier = 2000
  lab.disabled_by_script = false
end)

local function observe_resume(test)
  if test.action ~= "untouched" or not test.resume_requested or test.resume_observed then return end
  local parked = frame(PARKED)
  if not parked.gate or #parked.queue < 2 then return end
  assert(#parked.queue == 2 and parked.queue[1] == PHYSICAL and parked.queue[2] == TIER6)
  assert(parked.tier6.enabled and parked.tier6.saved == 0.3125 and parked.tier6.price == 1518 and parked.bonus == 5)
  test.resume_observed = true
  emit("resumed", test)
end

script.on_nth_tick(1, function()
  local force, lab = game.forces[CURRENT], lab_for(CURRENT)
  local test = storage.provider_return_gameplay
  if not storage.prerequisite_test_seed then
    for _, name in ipairs({CURRENT, PARKED}) do
      local selected = game.forces[name]
      local continuation = selected.technologies[TIER6]
      selected.technologies[GATE].researched = true
      local queue = {}
      for _, technology in ipairs(selected.research_queue) do queue[#queue+1] = technology.name end
      queue[#queue+1] = TIER6
      selected.research_queue = queue
      assert(selected.research_queue[#queue] and selected.research_queue[#queue].name == TIER6,
        "native engine declined the seeded provider chain on " .. name)
    end
    storage.prerequisite_test_seed = true
    emit("prepare-ready", {supplied={}})
    return
  end
  if not storage.provider_removal_gameplay then return end
  if test and test.state == "lifecycle" then
    observe_resume(test)
    return
  end
  if not test then
    local absence = assert(storage.provider_absence_lifecycle, "return requires an explicit saved absence action")
    assert(absence.invoked and absence.settled, "return requires the settled absence observation")
    assert(absence.action == "untouched" or absence.action == "reset" or absence.action == "merge",
      "invalid saved absence action")
    local current, parked = frame(CURRENT), frame(PARKED)
    assert(current.bonus == 6 and not game.tick_paused)
    assert(current.head.researched)
    assert(current.private.level == 7 and current.private.saved == 0 and current.private.price == 2278)
    assert(current.tier5.level == 5 and not current.tier5.researched and current.tier5.saved == 0.1875
      and current.tier5.price == 1012)
    assert(current.credit.level == 4 and not current.credit.enabled)
    assert(#current.queue == 3 and current.queue[1] == PHYSICAL and current.queue[2] == TIER5
      and current.queue[3] == TIER6 and current.current == PHYSICAL and current.gate)
    if absence.action == "untouched" then
      assert(parked and parked.bonus == 5 and parked.head.researched)
      assert(parked.private.level == 5 and parked.private.saved == 0.23000439174322565 and parked.private.price == 1012)
      assert(parked.tier5.researched and parked.tier6.level == 6 and not parked.tier6.researched
        and parked.tier6.saved == 0.3125 and parked.tier6.price == 1518)
      assert(parked.credit.level == 4 and not parked.credit.enabled)
      assert(#parked.queue == 1 and parked.current == PHYSICAL and not parked.gate and not parked.tier6.enabled)
    elseif absence.action == "reset" then
      assert(parked and parked.credit.level == 4 and not parked.credit.enabled)
      assert(parked.private.saved == 0 and not parked.tier5.researched and parked.tier5.saved == 0
        and not parked.tier6.researched and parked.tier6.saved == 0 and #parked.queue == 0,
        "provider restoration revived explicitly reset research")
    else
      assert(not parked, "provider restoration recreated the merged source force")
    end
    assert(not lab.active and (absence.action == "reset" or not secondary_lab().active),
      "protected labs must still be isolated")
    test = {state="lifecycle", action=absence.action, supplied={}}
    storage.provider_return_gameplay = test
    emit("returned", test)
  elseif test.state == "physical" then
    assert(force.current_research.name == PHYSICAL)
    work(force, test, false)
  elseif test.state == "provider-started" then
    if not force.current_research or force.current_research.name ~= TIER5 then return end
    assert(force.research_progress == 0.1875 and force.worker_robots_storage_bonus == 6,
      "returned native stage did not start at the archived progress")
    test.state, test.before = "provider", pack_counts(lab, provider_packs)
    emit("started", test)
    lab.disabled_by_script = false
  elseif test.state == "provider" then
    assert(force.current_research.name == TIER5)
    work(force, test, true)
  elseif test.state == "finished" then
    -- The native finished event can precede activating the remaining queued
    -- occurrence. Observe the settled follower; never synthesize its level.
    local queue = force.research_queue
    assert(#queue == 1 and queue[1].name == TIER6, "destination provider follower was dropped or reordered")
    if not force.current_research and game.tick - test.finish_tick <= 2 then return end
    assert(force.current_research and force.current_research.name == TIER6 and force.research_progress == 0,
      "destination provider follower did not settle without further payment")
    local other = secondary_lab()
    assert(lab.disabled_by_script and other.disabled_by_script, "payment activated an unrelated lab")
    local untouched = pack_counts(other, observed_packs)
    for _, pack in ipairs(observed_packs) do
      assert(untouched[pack] == test.secondary_packs[pack], "unmetered secondary lab payment: " .. pack)
    end
    other.disabled_by_script = test.secondary_disabled
    test.secondary_disabled, test.secondary_packs = nil, nil
    if test.action == "untouched" then
      local parked = frame(PARKED)
      assert(test.resume_observed and #parked.queue == 2 and parked.queue[1] == PHYSICAL and parked.queue[2] == TIER6)
      assert(parked.tier6.enabled and parked.tier6.saved == 0.3125 and parked.tier6.price == 1518 and parked.bonus == 5)
    elseif test.action == "merge" then
      assert(not game.forces[PARKED], "merged source appeared during ordinary payment")
    end
    test.finish_tick = nil
    test.state, emitted = "saved", true
    emit("closed", test)
    game.server_save("provider-return-successor")
  elseif test.state == "saved" and not emitted then
    emitted = true
    emit("cold", test)
  end
end)
script.on_event(defines.events.on_research_finished, function(event)
  local test = storage.provider_return_gameplay
  local force = event.research.force
  if not test or force.name ~= CURRENT then return end
  local lab = lab_for(CURRENT)
  if test.state == "physical" then
    assert(event.by_script == false and event.research.name == PHYSICAL, "expected queued ordinary weapon research")
    lab.disabled_by_script = true
    test.state = "provider-started"
  elseif test.state == "provider" then
    assert(event.by_script == false and event.research.name == TIER5, "expected ordinary provider cargo research")
    lab.disabled_by_script = true
    force.laboratory_speed_modifier = test.lab_speed
    local after = pack_counts(lab, provider_packs)
    test.spent = {}
    for _, name in ipairs(provider_packs) do test.spent[name] = test.before[name] + (test.supplied[name] or 0) - after[name] end
    test.state, test.before, test.lab_speed, test.finish_tick = "finished", nil, nil, game.tick
  end
end)
