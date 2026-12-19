local CASE = "maintenance-inserter-native"
local MIR = "more-infinite-research"
local TECH = "inserter-capacity-bonus-8"
local FOLLOWER = "stone-wall"
local LAB = "mir-maintenance-inserter-lab"
local SEEDED_UNITS = 12
local cold = false

local function equal(left, right)
  if type(left) ~= type(right) then return false end
  if type(left) == "number" then return math.abs(left - right) < 0.00001 end
  if type(left) ~= "table" then return left == right end
  for key, value in pairs(left) do if not equal(value, right[key]) then return false end end
  for key in pairs(right) do if left[key] == nil then return false end end
  return true
end

local function observe()
  local force = game.forces.player
  local research = force.technologies[TECH]
  assert(research and research.level == 8 and not research.researched)
  local frame = {version=script.active_mods[MIR], count=research.research_unit_count,
    formula=research.prototype.research_unit_count_formula, level=research.level, enabled=research.enabled,
    base=settings.startup["mir-cost-base-inserter-capacity-bonus"].value,
    growth=settings.startup["mir-cost-growth-inserter-capacity-bonus"].value,
    move_bonus=force.inserter_stack_size_bonus, bulk_bonus=force.bulk_inserter_capacity_bonus,
    parked=research.saved_progress, progress=force.research_progress,
    current=force.current_research and force.current_research.name or false, queue={}, packs={}, effects={}}
  for _, item in ipairs(research.research_unit_ingredients) do frame.packs[item.name] = item.amount end
  for _, effect in ipairs(research.prototype.effects) do frame.effects[effect.type] = effect.modifier end
  for index, entry in ipairs(force.research_queue) do frame.queue[index] = entry.name end
  frame.paid = frame.progress * frame.count
  assert(frame.effects["inserter-stack-size-bonus"] == 2 and frame.effects["bulk-inserter-capacity-bonus"] == 4)
  return frame
end

local function lab_input()
  return assert(storage.lab.get_inventory(defines.inventory.lab_input))
end

local function write_result(stage)
  log("[MIR5_NATIVE_FIXTURE] RESULT " .. helpers.table_to_json{case=CASE, stage=stage, status="passed",
    initial_terms=storage.initial_terms, source_paid=storage.source_paid,
    observed=storage.observed, startup_change=storage.startup_change, on_load_read_only=stage == "reload"})
end

local function save_frame(frame)
  storage.observed, storage.phase = frame, "saved"
  write_result("initial")
  game.server_save("mir5-native-complete")
end

script.on_init(function()
  local force = game.forces.player
  for _, name in ipairs({TECH, FOLLOWER}) do
    for _, prerequisite in pairs(force.technologies[name].prerequisites) do
      prerequisite.enabled, prerequisite.researched = true, true
    end
  end
  storage.lab = assert(game.surfaces[1].create_entity{name=LAB,position={0,0},force=force})
  storage.initial_terms, storage.phase = observe(), "ready"
end)

script.on_configuration_changed(function(event)
  cold = false
  if not event.mod_changes[MIR] then return end
  assert(storage.phase == "saved" and storage.source_paid, "a protected paid source is required")
  local recorded, observed = storage.source_paid, observe()
  for _, field in ipairs({"level", "enabled", "move_bonus", "bulk_bonus", "parked", "current", "queue", "packs", "effects", "paid"}) do
    assert(equal(recorded[field], observed[field]), "inserter research differs after price update: " .. field
      .. " old=" .. serpent.line(recorded[field]) .. " new=" .. serpent.line(observed[field]))
  end
  storage.startup_change = event.mod_startup_settings_changed
  storage.phase = "successor"
end)

script.on_load(function() cold = storage.phase == "saved" end)

script.on_event(defines.events.on_tick, function()
  if cold then
    assert(storage.phase == "saved" and equal(observe(), storage.observed), "saved inserter research differs on cold load")
    write_result("reload")
    cold = false
    return
  end
  if storage.phase == "ready" then
    local force = game.forces.player
    for pack, amount in pairs(storage.initial_terms.packs) do
      assert(lab_input().insert{name=pack,count=SEEDED_UNITS * amount} == SEEDED_UNITS * amount)
    end
    assert(force.add_research(TECH) and force.add_research(FOLLOWER))
    storage.phase, storage.deadline = "paying", game.tick + 600
  elseif storage.phase == "paying" then
    assert(game.tick < storage.deadline, "ordinary inserter research did not consume the fixture bill")
    local frame = observe()
    if not equal(frame.paid, SEEDED_UNITS) then return end
    assert(frame.current == TECH and equal(frame.queue, {TECH,FOLLOWER}))
    for pack in pairs(frame.packs) do
      local stored = storage.lab.get_stored_durability(pack)
      local count = lab_input().get_item_count(pack)
      local durability = stored and stored.durability or 0
      assert(equal(count + durability, 0) or stored and count > 0 and equal(count - 1 + durability, 0),
        "remaining science " .. pack .. " count=" .. count .. " durability=" .. durability)
    end
    storage.lab.disabled_by_script = true
    storage.source_paid = frame
    save_frame(frame)
  elseif storage.phase == "successor" then
    save_frame(observe())
  end
end)
