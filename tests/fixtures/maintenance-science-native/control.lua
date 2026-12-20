local CASE = "maintenance-science-native"
local MIR = "more-infinite-research"
local PERMUTATION = "mir-fixture-maintenance-science-permutation"
local TECH = "recipe-prod-research_electric_shooting_speed-1"
local LAB = "mir-maintenance-science-lab"
local categories = {"electric", "tesla"}
local holders = {
  "mir-native-credit-research_electric_shooting_speed-electric-positive",
  "zz-mir-native-credit-research_electric_shooting_speed-electric-negative",
  "mir-native-credit-research_electric_shooting_speed-tesla-positive",
  "zz-mir-native-credit-research_electric_shooting_speed-tesla-negative",
}
local cold, reset_events = false, 0

local function close(a, b)
  return math.abs(a - b) < 0.00001
end

local function same(a, b)
  if type(a) ~= "table" or type(b) ~= "table" then return a == b end
  for k, v in pairs(a) do if not same(v, b[k]) then return false end end
  for k in pairs(b) do if a[k] == nil then return false end end
  return true
end

local function science(technology)
  local list, amounts = {}, {}
  for index, ingredient in ipairs(technology.research_unit_ingredients) do
    local name, amount = ingredient.name, ingredient.amount
    assert(type(name) == "string" and type(amount) == "number" and amount > 0 and not amounts[name])
    local item = assert(prototypes.item[name])
    list[index] = {name=name, amount=amount, order=item.order, subgroup=item.subgroup.name}
    amounts[name] = amount
  end
  return list, amounts
end

local function snapshot(force)
  local main = force.technologies[TECH]
  local list, amounts = science(main)
  local value = {level=main.level, researched=main.researched, enabled=main.enabled, price=main.research_unit_count,
    energy=main.research_unit_energy, ingredients=list, amounts=amounts, holders={}, effects={}, bonuses={},
    queue={}, current=force.current_research and force.current_research.name or false,
    progress=force.research_progress, saved_progress=main.saved_progress}
  for index, research in ipairs(force.research_queue) do value.queue[index] = research.name end
  assert(main.prototype.ignore_tech_cost_multiplier == false and #list > 1)
  for _, effect in ipairs(main.prototype.effects) do
    assert(effect.type == "gun-speed" and not value.effects[effect.ammo_category])
    value.effects[effect.ammo_category] = effect.modifier
  end
  for _, category in ipairs(categories) do
    assert(value.effects[category] and value.effects[category] > 0)
    value.bonuses[category] = force.get_gun_speed_modifier(category)
  end
  for index, name in ipairs(holders) do
    local holder = assert(force.technologies[name], "missing " .. name)
    local native = holder.prototype
    local ingredient_list = science(holder)
    local effect = assert(native.effects[1])
    local category = categories[math.floor((index + 1) / 2)]
    assert(prototypes.get_history("technology", name).created == MIR and native.hidden and not native.enabled
      and not native.visible_when_disabled and native.ignore_tech_cost_multiplier and native.level == 1
      and native.max_level == 4294967295 and not holder.enabled and not holder.visible_when_disabled
      and holder.research_unit_count == 1 and holder.research_unit_energy == 60
      and #ingredient_list == 1 and amounts[ingredient_list[1].name] and ingredient_list[1].amount == 1
      and #native.effects == 1 and effect.type == "gun-speed" and effect.ammo_category == category
      and close(effect.modifier, (index % 2 == 1 and 1 or -1) * value.effects[category]), name)
    value.holders[index] = {id=name, pack=ingredient_list[1].name, amount=1, count=holder.research_unit_count,
      level=holder.level, researched=holder.researched, enabled=holder.enabled, visible=holder.visible_when_disabled,
      hidden=native.hidden, exempt=native.ignore_tech_cost_multiplier, modifier=effect.modifier}
  end
  return value
end

local function audit()
  return {
    player=snapshot(game.forces.player),
    companion=snapshot(game.forces["mir-maintenance-science"]),
    multiplier=game.difficulty_settings.technology_price_multiplier,
  }
end

local function observe_inserter()
  local research = game.forces.player.technologies["inserter-capacity-bonus-8"]
  if not research then return {present=false} end
  local effects = {}
  for index, effect in ipairs(research.prototype.effects) do
    effects[index] = {type=effect.type, modifier=effect.modifier}
  end
  return {present=true, level=research.level, count=research.research_unit_count,
    enabled=research.enabled, formula=research.prototype.research_unit_count_formula, effects=effects,
    base=settings.startup["mir-cost-base-inserter-capacity-bonus"].value,
    growth=settings.startup["mir-cost-growth-inserter-capacity-bonus"].value}
end

local function result(stage)
  local evidence = {
    case=CASE, stage=stage, status="passed", mods=script.active_mods,
    snapshot=storage.observed, payments=storage.payments, configurations=storage.configurations,
    inserter=observe_inserter(),
    on_load_read_only=stage == "reload", latest_reset_events=storage.latest_reset_events,
  }
  log("[MIR5_NATIVE_FIXTURE] RESULT " .. helpers.table_to_json(evidence))
end

local function begin_payment()
  local row = game.forces.player.technologies[TECH]
  local before = audit()
  assert(before.multiplier == 1 and before.player.price == 8 and before.player.energy == 3600,
    "unexpected native unit terms: " .. helpers.table_to_json{price=before.player.price, ticks=before.player.energy})
  assert(before.player.level == #storage.payments + 1 and not before.player.researched and before.player.enabled)
  assert(#before.player.queue == 0 and not before.player.current and before.player.saved_progress == 0)
  local inventory = storage.lab.get_inventory(defines.inventory.lab_input)
  inventory.clear()
  storage.before = before
  for _, ingredient in ipairs(before.player.ingredients) do
    local count = before.player.price * ingredient.amount
    assert(inventory.insert{name=ingredient.name,count=count} == count, "lab could not receive " .. ingredient.name)
  end
  storage.phase, storage.deadline = "paying", game.tick + 3600
  assert(game.forces.player.add_research(row) and game.forces.player.current_research.name == TECH)
end

script.on_init(function()
  local force = game.forces.player
  game.create_force("mir-maintenance-science")
  for _, prerequisite in pairs(force.technologies[TECH].prerequisites) do
    prerequisite.enabled, prerequisite.researched = true, true
  end
  storage.lab = assert(game.surfaces[1].create_entity{name=LAB,position={0,0},force=force})
  storage.payments, storage.configurations, storage.phase = {}, {}, "ready"
end)

script.on_load(function() cold = storage.phase == "saved" end)

script.on_configuration_changed(function(event)
  cold = false
  assert(storage.phase == "saved", "use the completed save for profile changes")
  local change = event.mod_changes[MIR]
  local current, prior = audit(), storage.observed
  for _, force in ipairs{"player", "companion"} do
    local actual, expected = current[force], prior[force]
    for _, key in ipairs{"level","researched","price","energy","amounts","effects","bonuses","queue","saved_progress"} do
      assert(same(actual[key], expected[key]), "configuration changed native work or terms: " .. force .. "/" .. key)
    end
    for index, holder in ipairs(actual.holders) do
      assert(holder.level == expected.holders[index].level and holder.researched == expected.holders[index].researched)
    end
  end
  if event.mod_changes[PERMUTATION] and script.active_mods[PERMUTATION] then
    assert(current.player.ingredients[1].name ~= prior.player.ingredients[1].name,
      "the controlled permutation must change the first native science pack")
  end
  storage.configurations[#storage.configurations + 1] = {
    from=change and change.old_version or script.active_mods[MIR], to=script.active_mods[MIR],
    prior_order=prior.player.ingredients, after_order=current.player.ingredients,
    resets_before_actor=reset_events, startup_settings_changed=event.mod_startup_settings_changed,
  }
  storage.phase = "ready"
end)

script.on_event(defines.events.on_research_finished, function(event)
  if event.research.name ~= TECH or event.research.force ~= game.forces.player then return end
  assert(storage.phase == "paying" and not event.by_script, "required an ordinary lab completion")
  storage.phase = "settled"
end)

script.on_event(defines.events.on_technology_effects_reset, function() reset_events = reset_events + 1 end)

script.on_event(defines.events.on_tick, function()
  if cold then
    assert(storage.phase == "saved" and same(audit(), storage.observed), "completed native state differs on cold load")
    result("reload")
    cold = false
    return
  end
  if storage.phase == "ready" then
    begin_payment()
  elseif storage.phase == "paying" then
    assert(game.tick < storage.deadline, "native lab did not pay the selected research")
  elseif storage.phase == "settled" then
    local before, after = storage.before, audit()
    assert(after.player.level == before.player.level + 1 and not after.player.researched)
    assert(#after.player.queue == 0 and not after.player.current and same(after.companion, before.companion))
    local inventory = storage.lab.get_inventory(defines.inventory.lab_input)
    local paid = {}
    for _, input in ipairs(before.player.ingredients) do
      local stored = storage.lab.get_stored_durability(input.name)
      local left = inventory.get_item_count(input.name)
      local durability = stored and stored.durability or 0
      -- Depending on engine accounting the internal stored pack can still
      -- be represented in the item count. The exact bill must be exhausted.
      assert(close(left + durability, 0) or stored and left > 0 and close(left - 1 + durability, 0),
        "remaining science " .. input.name .. " count=" .. left .. " durability=" .. durability)
      paid[#paid + 1] = {name=input.name, amount=before.player.price * input.amount, remaining=0}
    end
    for _, category in ipairs(categories) do
      assert(close(after.player.bonuses[category], before.player.bonuses[category] + before.player.effects[category]))
    end
    local observed_resets = reset_events
    game.forces.player.reset_technology_effects()
    game.forces["mir-maintenance-science"].reset_technology_effects()
    assert(reset_events == observed_resets + 2, "expected both synchronous native reset events")
    assert(same(after, audit()), "native effects reset changed paid work or flags")
    storage.payments[#storage.payments + 1] = {price=before.player.price, paid=paid, by_script=false}
    storage.before, storage.observed, storage.latest_reset_events = nil, after, reset_events
    storage.phase = "saved"
    result("initial")
    game.server_save("mir5-native-complete")
  end
end)
