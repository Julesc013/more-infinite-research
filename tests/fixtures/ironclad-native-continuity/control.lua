-- Independent published q117/q118 contract; no data-stage changes.
local CASE, SAVE = "ironclad-native-continuity", "mir5-native-complete"
local OLD, NEW = "4.7.21003", "5.0.21047"
local MIR, PREPARATION, TARGET, TAIL = "more-infinite-research", "mir-worker-storage-preparation", "weapon-shooting-speed-7", "stone-wall"
local CANONICAL_WORKER, ORDINARY_WORKER = "worker-robots-storage-4", "mir-worker-storage-default-4"
local WORKER_ROWS = {[CANONICAL_WORKER]=true, [ORDINARY_WORKER]=true}
local FOREIGN = "ironclad-foreign"
local BASELINE = {bullet=1.5, ["shotgun-shell"]=1.6, ["mortar-bomb"]=3.4, ["cannon-shell"]=2.3, rocket=3.4}
local CHANGE = {bullet=.4, ["shotgun-shell"]=.4, ["mortar-bomb"]=1.3}
local NORMAL_PACKS = {"automation-science-pack", "logistic-science-pack", "chemical-science-pack", "military-science-pack", "utility-science-pack"}
local OFFICIAL = {"elevated-rails", "quality", "recycler", "space-age"}
local loaded, reported = false, false

local function check(value, message)
  assert(value, "[mir5-ironclad-native-continuity] " .. message)
  return value
end

local function close(a, b)
  return type(a) == "number" and math.abs(a-b) < .00002
end

local function closure(version, preparation)
  local active = script.active_mods
  local expected = {base="2.1.23", ["aai-vehicles-ironclad"]="0.8.0",
    [MIR]=version, ["mir-fixture-mir5-active-mods-observer"]="0.1.0",
    ["mir-fixture-mir5-ironclad-native-continuity"]="0.1.0"}
  if preparation then expected[PREPARATION] = "0.1.0" end
  if active["space-age"] then
    for _, name in ipairs(OFFICIAL) do expected[name] = "2.1.23" end
  end
  for name, value in pairs(expected) do check(active[name] == value, "unexpected closure member " .. name) end
  for name in pairs(active) do check(expected[name], "extra active mod " .. name) end
  local ammo, gun = prototypes.item["mortar-bomb"], prototypes.item["ironclad-mortar"]
  check(ammo and ammo.ammo_category and ammo.ammo_category.name == "mortar-bomb"
    and gun and gun.attack_parameters, "native Ironclad mortar binding absent")
  local admitted = false
  for _, category in ipairs(gun.attack_parameters.ammo_categories or {}) do
    if category == "mortar-bomb" then admitted = true end
  end
  check(admitted, "native Ironclad gun no longer uses the mortar category")
  return active["space-age"] and "q118-space-age" or "q117-base"
end

local function tech(force, name)
  return check(force.technologies[name], "missing technology " .. name)
end

local function no_worker_queue(force, where)
  local current = force.current_research
  check(not current or not WORKER_ROWS[current.name], where .. " has active worker research")
  for _, queued in ipairs(force.research_queue) do
    check(not WORKER_ROWS[queued.name], where .. " has queued worker research")
  end
end

local function source_worker_witness()
  local out = {}
  for _, force in pairs(game.forces) do
    local worker = tech(force, CANONICAL_WORKER)
    local saved = worker.saved_progress
    check(worker.level == 4 and worker.researched == false, "source worker level or completion differs on " .. force.name)
    check(saved == nil or close(saved, 0), "source worker has parked work on " .. force.name)
    no_worker_queue(force, "source " .. force.name)
    out[#out + 1] = {name=force.name, index=force.index, level=worker.level,
      saved_progress=saved or 0, bonus=force.worker_robots_storage_bonus}
  end
  table.sort(out, function(a, b) return a.index < b.index end)
  return out
end

local function same_source_workers(actual, expected, where)
  check(#actual == #expected, where .. " changed worker force count")
  for index, row in ipairs(actual) do
    local prior = expected[index]
    check(prior and row.name == prior.name and row.index == prior.index and row.level == prior.level,
      where .. " changed worker identity")
    check(close(row.saved_progress, prior.saved_progress) and close(row.bonus, prior.bonus),
      where .. " changed source worker entitlement")
  end
end

local function successor_worker_witness(expected, where)
  local source = source_worker_witness()
  same_source_workers(source, expected, where)
  local out = {}
  for _, row in ipairs(source) do
    local force = game.forces[row.name]
    local ordinary = tech(force, ORDINARY_WORKER)
    local saved = ordinary.saved_progress
    check(ordinary.level == 4 and ordinary.researched == false,
      where .. " ordinary worker level or completion differs on " .. force.name)
    check(saved == nil or close(saved, 0), where .. " ordinary worker has parked work on " .. force.name)
    no_worker_queue(force, where .. " " .. force.name)
    out[#out + 1] = {name=row.name, index=row.index, canonical_level=row.level,
      canonical_saved_progress=row.saved_progress, ordinary_level=ordinary.level,
      ordinary_saved_progress=saved or 0, bonus=row.bonus}
  end
  return out
end

local function packs()
  local result = {}
  for _, name in ipairs(NORMAL_PACKS) do result[name] = true end
  if script.active_mods["space-age"] then result["space-science-pack"] = true end
  return result
end

local function contract(force, level)
  local value = tech(force, TARGET)
  local prototype = value.prototype
  check(value.level == level and not value.researched and value.enabled and prototype.level == 7
    and prototype.max_level == 4294967295 and prototype.research_unit_count_formula == "683.4375*1.5^(L-7)"
    and value.research_unit_energy == 7200, "continuation level, formula or time differs")
  local expected = packs()
  for _, pack in ipairs(value.research_unit_ingredients) do
    check(expected[pack.name] and pack.amount == 1, "unexpected science input " .. pack.name)
    expected[pack.name] = nil
  end
  check(next(expected) == nil, "missing science input")
  expected = packs()
  expected["weapon-shooting-speed-5"], expected["weapon-shooting-speed-6"] = true, true
  for _, prerequisite in pairs(value.prerequisites) do
    check(expected[prerequisite.name], "unexpected prerequisite " .. prerequisite.name)
    expected[prerequisite.name] = nil
  end
  check(next(expected) == nil, "missing prerequisite")
  expected = {bullet=.4, ["shotgun-shell"]=.4, ["mortar-bomb"]=1.3}
  for _, effect in ipairs(prototype.effects) do
    check(effect.type == "gun-speed" and expected[effect.ammo_category] and close(effect.modifier, expected[effect.ammo_category]), "unexpected continuation effect")
    expected[effect.ammo_category] = nil
  end
  check(next(expected) == nil, "missing continuation effect")
  local count = value.research_unit_count
  local raw = 683.4375*1.5^(level-7)
  check(count == math.floor(raw) or count == math.ceil(raw), "native integer count differs from authored formula")
  return count
end

local function bonuses(force, completed)
  local observed = {}
  for name, base in pairs(BASELINE) do
    local amount = force.get_gun_speed_modifier(name)
    check(close(amount, base + completed*(CHANGE[name] or 0)), "native gun speed differs: " .. name .. " = " .. tostring(amount))
    observed[name] = amount
  end
  return observed
end

local function seed(force)
  -- Scenario setup only: finite researched flags, not continuation awards.
  tech(force, "military").researched = true
  for name in pairs(packs()) do tech(force, name).researched = true end
  for level=1,6 do tech(force, "weapon-shooting-speed-" .. level).researched = true end
  bonuses(force, 0)
end

local function frame(force, completed)
  local q = {}
  for _, value in ipairs(force.research_queue) do q[#q+1] = {name=value.name, level=value.level} end
  return {queue=q, current=force.current_research and force.current_research.name or "", progress=force.research_progress,
    tail_saved=tech(force, TAIL).saved_progress or 0, target_saved=tech(force, TARGET).saved_progress or 0,
    level=tech(force, TARGET).level, count=contract(force, 7+completed), bonus=bonuses(force, completed),
    speed=force.laboratory_speed_modifier, productivity=force.laboratory_productivity_bonus}
end

local function same(actual, expected, where)
  for _, key in ipairs{"current", "level", "count", "speed", "productivity"} do
    check(actual[key] == expected[key], where .. " changed " .. key)
  end
  for _, key in ipairs{"progress", "tail_saved", "target_saved"} do check(close(actual[key], expected[key]), where .. " changed " .. key) end
  check(#actual.queue == #expected.queue, where .. " changed queue length")
  for i, value in ipairs(actual.queue) do
    check(value.name == expected.queue[i].name and value.level == expected.queue[i].level, where .. " changed queue entry " .. i)
  end
  for name, amount in pairs(expected.bonus) do check(close(actual.bonus[name], amount), where .. " changed bonus " .. name) end
end

local function prepare_lab(state, force, amount)
  local surface = game.surfaces[1]
  local position = check(surface.find_non_colliding_position("lab", force.get_spawn_position(surface), 32, 1), "no ordinary lab position")
  state.lab = check(surface.create_entity{name="lab", position=position, force=force}, "could not create ordinary lab")
  state.offered, state.remaining, state.finished = amount+2, {}, false
  for name in pairs(packs()) do state.remaining[name] = state.offered end
  force.laboratory_speed_modifier = state.speed + 899
  game.speed = 16
  state.deadline = game.tick+72000
end

local function feed(state)
  state.lab.energy = 100000000
  local input = check(state.lab.get_inventory(defines.inventory.lab_input), "ordinary lab inventory missing")
  for name, amount in pairs(state.remaining) do
    if amount > 0 then state.remaining[name] = amount-input.insert{name=name, count=amount} end
  end
end

local function payment(state, expected)
  check(state.lab.disabled_by_script and not state.lab.active and state.lab.energy == 0, "ordinary lab did not freeze at settlement")
  local input = state.lab.get_inventory(defines.inventory.lab_input)
  local result = {}
  for name, unoffered in pairs(state.remaining) do
    local capacity = prototypes.item[name].science_capacity
    local durability = state.lab.get_stored_durability(name).durability
    local spent = state.offered-unoffered-input.get_item_count(name)-durability/capacity
    check(close(spent, expected), "ordinary lab payment differs for " .. name .. " = " .. tostring(spent))
    result[name] = spent
  end
  return result
end

local function restore(state, force)
  force.laboratory_speed_modifier = state.speed
  game.speed = state.game_speed
end

local function report(stage, state)
  local role = state.phase == "source-ready" and "source" or "successor"
  log("[MIR5_NATIVE_FIXTURE] RESULT " .. helpers.table_to_json({case=CASE, stage=stage, status="passed", role=role,
    witnesses={profile=state.profile, source_version=OLD, current_version=role == "source" and OLD or NEW,
      finite_baseline_fixture_seeded=true, partial_progress_fixture_seeded=true, partial_units=state.partial_units,
      prior_stock_lab_payment=state.prior_payment, successor_stock_lab_payment=state.next_payment,
      source_frame=state.source, entry_frame=state.entry, final_frame=state.final, foreign_frame=state.foreign,
      worker_source=state.worker_source, worker_entry=state.worker_entry, worker_final=state.worker_final,
      prepared_witness=state.prepared == true,
      startup_settings_changed=state.startup_settings_changed,
      native_mortar_binding=true,
      native_by_script_false_completions=role == "source" and 1 or 2, on_load_read_only=stage == "reload"}}))
end

script.on_init(function()
  local profile = closure(OLD)
  local force, foreign = game.forces.player, game.create_force(FOREIGN)
  seed(force)
  seed(foreign)
  check(foreign.add_research(TAIL), "could not seed foreign queue")
  foreign.research_progress = .23
  local state = {profile=profile, phase="prior", speed=force.laboratory_speed_modifier, game_speed=game.speed,
    foreign=frame(foreign, 0), partial_units=100}
  storage.witness = state
  check(force.laboratory_productivity_bonus == 0, "unexpected laboratory productivity")
  state.prior_count = contract(force, 7)
  check(force.add_research(TARGET), "could not start old continuation")
  prepare_lab(state, force, state.prior_count)
end)

script.on_configuration_changed(function(event)
  local state, force = storage.witness, game.forces.player
  check(state and state.phase == "source-ready", "unexpected configuration phase")
  if script.active_mods[MIR] == OLD then
    check(not state.prepared and closure(OLD, true) == state.profile, "unexpected preparation profile")
    local change = event.mod_changes[PREPARATION]
    check(change and change.old_version == nil and change.new_version == "0.1.0", "unexpected preparation transition")
    for name, value in pairs(event.mod_changes) do check(name == PREPARATION or value.old_version == value.new_version, "unexpected changed mod " .. name) end
    same(frame(force, 1), state.source, "preparation entry")
    same(frame(game.forces[FOREIGN], 0), state.foreign, "preparation foreign")
    local worker_source = source_worker_witness()
    if state.worker_source then
      same_source_workers(worker_source, state.worker_source, "preparation entry")
    else
      state.worker_source = worker_source
    end
    state.prepared = true
    return
  end
  check(state.prepared and closure(NEW, true) == state.profile, "prepared successor profile changed")
  local change = event.mod_changes[MIR]
  check(change and change.old_version == OLD and change.new_version == NEW, "unexpected MIR transition")
  for name, value in pairs(event.mod_changes) do check(name == MIR or value.old_version == value.new_version, "unexpected changed mod " .. name) end
  state.entry = frame(force, 1)
  same(state.entry, state.source, "successor entry")
  same(frame(game.forces[FOREIGN], 0), state.foreign, "foreign entry")
  state.worker_entry = successor_worker_witness(state.worker_source, "successor entry")
  -- MIR4 and MIR5 have different startup-setting schemas. The engine flag
  -- is a reported fact; the independently checked actual terms decide parity.
  state.startup_settings_changed = event.mod_startup_settings_changed
  state.phase = "entry"
end)

script.on_event(defines.events.on_research_finished, function(event)
  local state = storage.witness
  if not state or (state.phase ~= "prior" and state.phase ~= "payment") or event.research.force ~= game.forces.player then return end
  check(not state.finished and event.by_script == false and event.research.name == TARGET, "unexpected or scripted continuation completion")
  state.finished = true
  state.lab.disabled_by_script = true
  state.lab.energy = 0
end)

script.on_load(function()
  loaded, reported = true, false
end)

script.on_event(defines.events.on_tick, function()
  local state, force = storage.witness, game.forces.player
  if state.phase == "source-ready" then
    if loaded and not reported then
      check(closure(OLD, state.prepared) == state.profile, "cold source profile differs")
      same(frame(force, 1), state.source, "cold source player")
      same(frame(game.forces[FOREIGN], 0), state.foreign, "cold foreign")
      if state.worker_source then same_source_workers(source_worker_witness(), state.worker_source, "cold source") end
      report("reload", state)
      reported = true
    end
    return
  end
  if state.phase == "complete" then
    if loaded and not reported then
      check(closure(NEW, true) == state.profile, "cold successor profile differs")
      same(frame(force, 2), state.final, "cold successor player")
      same(frame(game.forces[FOREIGN], 0), state.foreign, "cold foreign")
      successor_worker_witness(state.worker_source, "cold successor")
      report("reload", state)
      reported = true
    end
    return
  end
  if state.phase == "entry" then
    -- The preparation tool deliberately performs auto-paused successor cold
    -- loads in this prepayment state.  They call on_load but cannot yield a
    -- completed-fixture result; the ordinary runner alone starts payment.
    same(frame(force, 1), state.source, "successor first tick")
    successor_worker_witness(state.worker_source, "successor first tick")
    prepare_lab(state, force, state.source.count-state.partial_units)
    state.phase = "payment"
    return
  end
  check(game.tick <= state.deadline, "native stock-lab payment exceeded tick bound")
  if not state.finished then feed(state); return end
  if state.phase == "prior" then
    state.prior_payment = payment(state, state.prior_count)
    state.lab.destroy()
    restore(state, force)
    local count = contract(force, 8)
    check(force.current_research == nil and #force.research_queue == 0, "old level did not settle")
    check(force.add_research(TARGET), "could not queue old level eight")
    -- Explicit test setup, not a claim of real partial science consumption.
    force.research_progress = state.partial_units/count
    check(force.add_research(TAIL), "could not queue unrelated follower")
    state.source = frame(force, 1)
    check(state.source.current == TARGET and #state.source.queue == 2 and state.source.queue[2].name == TAIL
      and close(state.source.progress, state.partial_units/count), "protected source queue or partial work differs")
    same(frame(game.forces[FOREIGN], 0), state.foreign, "source foreign")
    state.worker_source = source_worker_witness()
    state.phase = "source-ready"
  else
    state.next_payment = payment(state, state.source.count-state.partial_units)
    restore(state, force)
    state.final = frame(force, 2)
    check(state.final.current == TAIL and #state.final.queue == 1 and state.final.queue[1].name == TAIL
      and state.final.queue[1].level == state.source.queue[2].level and close(state.final.progress, 0)
      and close(state.final.target_saved, 0), "completed level did not preserve unrelated follower")
    same(frame(game.forces[FOREIGN], 0), state.foreign, "successor foreign")
    state.worker_final = successor_worker_witness(state.worker_source, "successor final")
    state.phase = "complete"
  end
  report("initial", state)
  game.server_save(SAVE)
end)
