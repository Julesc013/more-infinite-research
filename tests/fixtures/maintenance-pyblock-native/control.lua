local expected = require("expectations")
local CASE, MIR = "maintenance-pyblock-native", "more-infinite-research"
local cold = false

local function same(left, right)
  if type(left) ~= type(right) then return false end
  if type(left) == "number" then return math.abs(left - right) < 0.00001 end
  if type(left) ~= "table" then return left == right end
  for key, value in pairs(left) do if not same(value, right[key]) then return false end end
  for key in pairs(right) do if left[key] == nil then return false end end
  return true
end

local function native_modifiers(force)
  return {
    braking=force.train_braking_force_bonus, inserter=force.inserter_stack_size_bonus,
    bulk=force.bulk_inserter_capacity_bonus, laboratory=force.laboratory_speed_modifier,
    storage=force.worker_robots_storage_bonus,
    laser=force.get_gun_speed_modifier("laser"), bullet=force.get_gun_speed_modifier("bullet"),
    shotgun=force.get_gun_speed_modifier("shotgun-shell"),
    cannon=force.get_gun_speed_modifier("cannon-shell"), rocket=force.get_gun_speed_modifier("rocket"),
  }
end

local function verify_effects(technology, declared)
  local property = {
    ["train-braking-force-bonus"]="braking", ["inserter-stack-size-bonus"]="inserter",
    ["bulk-inserter-capacity-bonus"]="bulk", ["laboratory-speed"]="laboratory",
    ["worker-robot-storage"]="storage",
  }
  local gun_names = {laser="laser", bullet="bullet", ["shotgun-shell"]="shotgun"}
  local observed = {}
  for _, effect in ipairs(technology.prototype.effects) do
    local key = assert(property[effect.type] or effect.type == "gun-speed" and gun_names[effect.ammo_category],
      "unexpected effect on " .. technology.name)
    assert(observed[key] == nil)
    observed[key] = effect.modifier
  end
  assert(same(observed, declared), "effect contract differs: " .. technology.name)
end

local function read_packs(technology, extra_space)
  local result = {}
  for _, ingredient in ipairs(technology.research_unit_ingredients) do
    assert(result[ingredient.name] == nil)
    result[ingredient.name] = ingredient.amount
  end
  assert(result["space-science-pack"] == (extra_space and 1 or nil), "space science differs: " .. technology.name)
  result["space-science-pack"] = nil
  assert(same(result, expected.science), "native pack quantities differ: " .. technology.name)
  if extra_space then result["space-science-pack"] = 1 end
  return result
end

local function empty_queue(force)
  assert(force.current_research == nil and #force.research_queue == 0 and force.research_progress == 0,
    "expected an empty native queue")
end

local function frame()
  local force = game.forces.player
  local value = {bonuses=native_modifiers(force), terms={}, breeding={}}
  local paid_level = #storage.payments == #expected.families and 1 or 0
  empty_queue(force)
  for _, family in ipairs(expected.families) do
    local name = family.id .. "-" .. family.first
    local previous = assert(force.technologies[family.id .. "-" .. (family.first - 2)])
    local terminal = assert(force.technologies[family.id .. "-" .. (family.first - 1)])
    local row = assert(force.technologies[name], "missing admitted continuation " .. name)
    local prototype = row.prototype
    assert(previous.research_unit_count == family.prior_cost and terminal.research_unit_count == 3600
      and terminal.research_unit_energy == 36000, "foreign cost history differs: " .. family.id)
    read_packs(terminal, false)
    assert(prototypes.get_history("technology", terminal.name).created ~= MIR)
    assert(prototypes.get_history("technology", name).created == MIR and prototype.level == family.first
      and prototype.max_level == 4294967295 and not prototype.hidden and row.enabled,
      "MIR continuation identity differs: " .. name)
    assert(row.research_unit_count == expected.price and row.research_unit_energy == expected.time * 60
      and row.level == family.first + paid_level and not row.researched and row.saved_progress == 0,
      "fixture price, duration, level or progress differs: " .. name)
    verify_effects(row, family.effects)
    local gates = {}
    for _, prerequisite in pairs(row.prerequisites) do
      assert(prerequisite.researched, "missing researched direct gate " .. prerequisite.name)
      gates[#gates + 1] = prerequisite.name
    end
    table.sort(gates)
    assert(row.prerequisites[terminal.name], "MIR continuation misses the native terminal " .. terminal.name)
    value.terms[name] = {
      level=row.level, enabled=row.enabled, price=row.research_unit_count, energy=row.research_unit_energy,
      packs=read_packs(row, family.extra_space), prerequisites=gates, foreign_terminal=terminal.name,
      prior_cost=previous.research_unit_count, terminal_cost=terminal.research_unit_count,
    }
  end
  local target = assert(prototypes.technology["recipe-prod-research_breeding-1"])
  local seen = {}
  local rejected = {
    ["flora-cultivation"]=true, ["flora-cultivation-2"]=true, ["flora-cultivation-3"]=true,
    ["moss-cultivation"]=true, ["sap-cultivation"]=true,
  }
  for _, effect in ipairs(target.effects) do
    assert(effect.type == "change-recipe-productivity" and not seen[effect.recipe] and not rejected[effect.recipe])
    assert(prototypes.recipe[effect.recipe] and same(effect.change, 0.1))
    value.breeding[#value.breeding + 1], seen[effect.recipe] = effect.recipe, true
  end
  assert(#value.breeding == 34 and seen["arqad-mk02-breeding"] and seen["xeno-rc-breeding"])
  table.sort(value.breeding)
  return value
end

local function report(stage)
  local payload = helpers.table_to_json({
    mods=script.active_mods, observation=storage.observation, payments=storage.payments,
    administrative_gates=storage.administrative_gates, configured_fixture_price=expected.price,
    configured_fixture_time_seconds=expected.time, on_load_read_only=stage == "reload",
  })
  log('[MIR5_NATIVE_FIXTURE] RESULT {"case":"' .. CASE .. '","stage":"' .. stage
    .. '","status":"passed",' .. payload:sub(2))
end

local function prepare_payment()
  local force, lab = game.forces.player, storage.lab
  local family = expected.families[#storage.payments + 1]
  local name = family.id .. "-" .. family.first
  local row = assert(force.technologies[name])
  empty_queue(force)
  assert(row.level == family.first and row.enabled and not row.researched)
  local packs = read_packs(row, family.extra_space)
  local inventory = lab.get_inventory(defines.inventory.lab_input)
  assert(inventory.is_empty(), "science from the previous payment remains")
  storage.payment = {name=name, packs=packs, bonuses=native_modifiers(force)}
  storage.phase, storage.deadline = "paying", game.tick + 3600
  for pack, amount in pairs(packs) do
    local bill = expected.price * amount
    assert(inventory.insert{name=pack, count=bill} == bill, "lab cannot fit the complete bill: " .. pack)
  end
  assert(force.add_research(row) and force.current_research.name == name, "native queue refused " .. name)
end

local function settle_payment()
  local force, lab = game.forces.player, storage.lab
  local family = expected.families[#storage.payments + 1]
  local payment = storage.payment
  local row = assert(force.technologies[payment.name])
  assert(row.level == family.first + 1 and not row.researched, "native level did not advance: " .. row.name)
  empty_queue(force)
  local inventory, spent = lab.get_inventory(defines.inventory.lab_input), {}
  for name, amount in pairs(payment.packs) do
    local stored = lab.get_stored_durability(name)
    local count, durability = inventory.get_item_count(name), stored and stored.durability or 0
    assert(math.abs(count + durability) < .00001 or stored and count > 0 and math.abs(count - 1 + durability) < .00001,
      "remaining science " .. name .. " count=" .. count .. " durability=" .. durability)
    spent[name] = expected.price * amount
  end
  inventory.clear()
  local after, delta = native_modifiers(force), {}
  for key, before in pairs(payment.bonuses) do
    delta[key] = after[key] - before
    assert(same(delta[key], family.effects[key] or 0), "earned native modifier differs: " .. row.name .. "/" .. key)
  end
  storage.payments[#storage.payments + 1] = {
    name=row.name, tested_level=family.first, next_level=row.level, price=expected.price,
    paid=spent, modifier_delta=delta, by_script=false,
  }
  storage.payment = nil
  if #storage.payments == #expected.families then
    storage.phase, storage.observation = "saved", frame()
    report("initial")
    game.server_save("mir5-native-complete")
  else
    storage.phase = "ready"
  end
end

script.on_init(function()
  local mods, force = script.active_mods, game.forces.player
  assert(mods.base == "2.1.23" and mods.PyBlock == "3.3.1" and mods[MIR] == "5.0.21063")
  assert(mods.pyhightech == "3.1.5" and mods.pypostprocessing == "3.1.7" and not mods["space-age"])
  assert(game.difficulty_settings.technology_price_multiplier == 1 and force.laboratory_productivity_bonus == 0)
  storage.payments, storage.administrative_gates = {}, {}
  for _, family in ipairs(expected.families) do
    local row = assert(force.technologies[family.id .. "-" .. family.first], "missing " .. family.id)
    for _, prerequisite in pairs(row.prerequisites) do
      if not prerequisite.researched then
        assert(prototypes.get_history("technology", prerequisite.name).created ~= MIR)
        prerequisite.enabled, prerequisite.researched = true, true
        storage.administrative_gates[#storage.administrative_gates + 1] = prerequisite.name
      end
    end
  end
  table.sort(storage.administrative_gates)
  frame()
  assert(force.laboratory_productivity_bonus == 0, "administrative gates changed native science costs")
  storage.lab = assert(game.surfaces[1].create_entity{name=expected.lab, position={0,0}, force=force})
  storage.phase = "ready"
end)

script.on_load(function() cold = storage.phase == "saved" end)

script.on_event(defines.events.on_research_finished, function(event)
  if storage.phase ~= "paying" or event.research.force ~= game.forces.player then return end
  assert(event.research.name == storage.payment.name and event.by_script == false,
    "expected an ordinary native laboratory completion")
  storage.phase = "settling"
end)

script.on_event(defines.events.on_tick, function()
  if cold then
    assert(storage.phase == "saved" and #storage.payments == 6 and same(frame(), storage.observation),
      "native research differs on cold read")
    report("reload")
    cold = false
  elseif storage.phase == "ready" then
    prepare_payment()
  elseif storage.phase == "paying" then
    assert(game.tick < storage.deadline, "lab did not finish " .. storage.payment.name)
  elseif storage.phase == "settling" then
    settle_payment()
  end
end)
