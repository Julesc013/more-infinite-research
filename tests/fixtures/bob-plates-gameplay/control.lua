-- q097 published 4.7.21003 Bronze rows and pinned Bob Plates upstream recipe.
local CASE, SAVE = "bob-plates-gameplay", "mir5-native-complete"
local EARLY = "recipe-prod-research_material_bronze-1"
local TAIL = "recipe-prod-research_material_bronze-4"
local RECIPE, OWNER = "bob-bronze-alloy", "bob-alloy-processing"
local MACHINE = "bob-electric-mixing-furnace"
local RED, UTILITY = "automation-science-pack", "utility-science-pack"
local INGREDIENTS = {["copper-plate"]=3, ["bob-tin-plate"]=2}
local LEVELS = {{EARLY, 1, 200}, {EARLY, 2, 400}, {EARLY, 3, 800}, {TAIL, 4, 1600}}
local SCIENCE = {[RED]=3000, [UTILITY]=1600}
local CRAFTS, DEADLINE, ENERGY, LAB_SPEED = 30, 72000, 100000000, 899
local REQUIRED = {
  base="2.1.23", boblibrary="3.0.1", bobores="3.0.0", bobplates="3.0.2",
  ["mir-fixture-mir5-active-mods-observer"]="0.1.0",
  ["mir-fixture-mir5-bob-plates-gameplay"]="0.1.0",
}
local loaded, reported = false, false

local function check(value, message)
  assert(value, "[mir5-bob-plates-gameplay] " .. message)
  return value
end

local function close(a, b)
  return type(a) == "number" and math.abs(a-b) < 0.00001
end

local function check_closure()
  local active = script.active_mods
  for name, version in pairs(REQUIRED) do
    check(active[name] == version, "unexpected Base Bob Plates closure member " .. name)
  end
  check(active["more-infinite-research"], "MIR is absent")
  for name in pairs(active) do
    check(REQUIRED[name] or name == "more-infinite-research", "unexpected active mod " .. name)
  end
end

local function technology(force, name)
  return check(force.technologies[name], "missing technology " .. name)
end

local function check_stage(force, name, continuation)
  local value = technology(force, name)
  local prototype = value.prototype
  local first, maximum = 1, 3
  local formula = "200*2^(L-1)"
  local prerequisites = {[RED]=true, [OWNER]=true}
  if continuation then
    first, maximum = 4, 4294967295
    formula = "1600+200*(L-4)"
    prerequisites[EARLY], prerequisites[UTILITY] = true, true
  end
  check(prototype.level == first and prototype.max_level == maximum
    and prototype.research_unit_count_formula == formula
    and value.research_unit_energy == 1800, name .. " published level, cost, or time differs")
  for _, prerequisite in pairs(value.prerequisites) do
    check(prerequisites[prerequisite.name], name .. " unexpected prerequisite " .. prerequisite.name)
    prerequisites[prerequisite.name] = nil
  end
  check(next(prerequisites) == nil, name .. " published prerequisites differ")
  local packs = value.research_unit_ingredients
  local expected = {[RED]=true, [UTILITY]=continuation or nil}
  for _, pack in ipairs(packs) do
    check(expected[pack.name] and pack.amount == 1, name .. " unexpected science input " .. pack.name)
    expected[pack.name] = nil
  end
  check(next(expected) == nil, name .. " published science inputs differ")
  local effects = prototype.effects
  check(#effects == 1 and effects[1].type == "change-recipe-productivity"
    and effects[1].recipe == RECIPE and close(effects[1].change, .02), name .. " published effect differs")
  return value
end

local function check_recipe(force, bonus)
  local recipe = check(force.recipes[RECIPE], "missing native Bronze recipe")
  local prototype = recipe.prototype
  check(prototype.energy == 16 and prototype.maximum_productivity == 3
    and prototype.categories[1] == "bob-mixing-furnace"
    and #prototype.categories == 1 and #prototype.ingredients == 2 and #prototype.products == 1,
    "Bronze recipe shape differs")
  local remaining = {}
  for name, amount in pairs(INGREDIENTS) do remaining[name] = amount end
  for _, ingredient in ipairs(prototype.ingredients) do
    check(ingredient.type == "item" and ingredient.amount == remaining[ingredient.name], "Bronze ingredient differs")
    remaining[ingredient.name] = nil
  end
  local output = prototype.products[1]
  check(output.type == "item" and output.name == RECIPE and output.amount == 5
    and (output.probability == nil or output.probability == 1)
    and (output.ignored_by_productivity == nil or output.ignored_by_productivity == 0)
    and recipe.enabled and close(recipe.productivity_bonus, bonus), "Bronze result, enablement, or bonus differs")
end

local function create_entity(force, name)
  local surface = game.surfaces[1]
  local position = check(surface.find_non_colliding_position(name, force.get_spawn_position(surface), 32, 1),
    "no test position for " .. name)
  return check(surface.create_entity{name=name, position=position, force=force}, "could not create " .. name)
end

local function machine_inventories(machine)
  check(machine.valid and machine.prototype.name == MACHINE and machine.crafting_speed == 2
    and machine.prototype.crafting_categories["bob-mixing-furnace"], "ordinary mixing furnace differs")
  local modules = machine.get_inventory(defines.inventory.crafter_modules)
  check(modules and modules.is_empty(), "mixing furnace gained modules")
  return machine.get_inventory(defines.inventory.crafter_input), machine.get_inventory(defines.inventory.crafter_output)
end

local function start_crafting(force, state, earned)
  check_recipe(force, earned and .08 or 0)
  local input, output = machine_inventories(state.machine)
  check(input.is_empty() and output.is_empty() and state.machine.crafting_progress == 0
    and close(state.machine.bonus_progress, 0), "mixing furnace did not start empty")
  state.machine.set_recipe(RECIPE)
  check(state.machine.get_recipe().name == RECIPE, "mixing furnace did not select Bronze")
  state.material = {}
  for name, amount in pairs(INGREDIENTS) do state.material[name] = CRAFTS * amount end
  state.output = 0
end

local function tick_crafting(state, expected, remainder)
  local machine = state.machine
  local input, output = machine_inventories(machine)
  machine.energy = ENERGY
  for name, amount in pairs(state.material) do
    if amount > 0 then state.material[name] = amount - input.insert{name=name, count=amount} end
  end
  local made = output.get_item_count(RECIPE)
  if made > 0 then
    check(output.remove{name=RECIPE, count=made} == made, "could not collect Bronze output")
    state.output = state.output + made
  end
  if state.material["copper-plate"] > 0 or state.material["bob-tin-plate"] > 0
      or not input.is_empty() or machine.crafting_progress ~= 0 then return false end
  check(state.output == expected and close(machine.bonus_progress, remainder), "native Bronze yield differs")
  return true
end

local function lab_input(state)
  check(state.lab.valid and state.lab.prototype.name == "lab", "ordinary lab is absent")
  return check(state.lab.get_inventory(defines.inventory.lab_input), "ordinary lab input is absent")
end

local function check_payment(state)
  local input = lab_input(state)
  for name, expected in pairs(SCIENCE) do
    local capacity = prototypes.item[name].science_capacity
    check(type(capacity) == "number" and capacity > 0, "science capacity differs for " .. name)
    local stored = state.lab.get_stored_durability(name).durability
    local remaining = state.science[name] + input.get_item_count(name) + stored/capacity
    check(close(expected + 2 - remaining, expected), "native lab payment differs for " .. name)
  end
end

local function check_complete(force, state)
  check(state.finished == #LEVELS and force.current_research == nil and #(force.research_queue or {}) == 0,
    "ordinary lab did not finish all four levels")
  local early, tail = check_stage(force, EARLY, false), check_stage(force, TAIL, true)
  check(early.researched and early.level == 3 and not tail.researched and tail.level == 5,
    "finite and continuation save levels differ")
  check(force.laboratory_speed_modifier == state.lab_speed and force.laboratory_productivity_bonus == 0,
    "saved laboratory modifiers differ")
  check_recipe(force, .08)
  check_payment(state)
  local input, output = machine_inventories(state.machine)
  check(state.before == 150 and state.output == 160 and input.is_empty() and output.is_empty()
    and state.machine.crafting_progress == 0 and close(state.machine.bonus_progress, .4),
    "saved native Bronze production differs")
end

local function report(stage, state)
  log("[MIR5_NATIVE_FIXTURE] RESULT " .. helpers.table_to_json({
    case=CASE, stage=stage, status="passed", witnesses={
      profile="f210-bob-plates-base-q097", recipe=RECIPE, levels=state.finished,
      science_consumed=SCIENCE, recipe_productivity=.08, ordinary_crafts_per_arm=CRAFTS,
      output_before=state.before, output_after=state.output,
      scenario_accelerates_lab_speed=true, ordinary_count_time_and_science_verified=true,
      on_load_read_only=stage == "reload",
    },
  }))
end

script.on_init(function()
  check_closure()
  local force = game.forces.player
  local early, tail = check_stage(force, EARLY, false), check_stage(force, TAIL, true)
  check(early.level == 1 and tail.level == 4 and not early.researched and not tail.researched
    and force.laboratory_productivity_bonus == 0, "fixture needs a fresh native research profile")
  local owner = technology(force, OWNER)
  local unlocks = 0
  for _, effect in ipairs(owner.prototype.effects) do
    if effect.type == "unlock-recipe" and effect.recipe == RECIPE then unlocks = unlocks + 1 end
  end
  check(unlocks == 1 and not owner.researched and not force.recipes[RECIPE].enabled,
    "upstream Bronze unlock owner or initial recipe state differs")
  for _, name in ipairs{RED, UTILITY, OWNER} do technology(force, name).researched = true end
  local state = {phase="before", finished=0, deadline=game.tick+DEADLINE, speed=game.speed,
    lab_speed=force.laboratory_speed_modifier, lab=create_entity(force, "lab"),
    machine=create_entity(force, MACHINE), science={[RED]=SCIENCE[RED]+2, [UTILITY]=SCIENCE[UTILITY]+2}}
  storage.witness = state
  game.speed = 16
  start_crafting(force, state, false)
end)

script.on_event(defines.events.on_research_finished, function(event)
  local state = storage.witness
  if not state or state.phase ~= "research" or event.research.force ~= game.forces.player then return end
  local expected = LEVELS[state.finished+1]
  check(expected and event.by_script == false and event.research.name == expected[1] and state.in_research,
    "unexpected or scripted Bronze research completion")
  state.finished = state.finished + 1
  state.in_research = false
end)

script.on_load(function()
  local state = storage.witness
  loaded = state and state.phase == "complete"
  reported = false
end)

script.on_event(defines.events.on_tick, function()
  local state, force = storage.witness, game.forces.player
  if state.phase == "complete" then
    if loaded and not reported then
      check_closure()
      check_complete(force, state)
      report("reload", state)
      reported = true
    end
    return
  end
  check(game.tick <= state.deadline, "native Bronze witness exceeded its tick bound")
  if state.phase == "before" then
    if tick_crafting(state, 150, 0) then
      state.phase, state.before = "research", state.output
      force.laboratory_speed_modifier = state.lab_speed + LAB_SPEED
    end
  elseif state.phase == "research" then
    if state.finished == #LEVELS and force.current_research == nil then
      check_payment(state)
      force.laboratory_speed_modifier = state.lab_speed
      state.phase = "after"
      start_crafting(force, state, true)
      return
    end
    local input = lab_input(state)
    state.lab.energy = ENERGY
    for name, amount in pairs(state.science) do
      if amount > 0 then state.science[name] = amount - input.insert{name=name, count=amount} end
    end
    local level = LEVELS[state.finished+1]
    if not state.in_research and force.current_research == nil and level then
      local value = technology(force, level[1])
      check(value.level == level[2] and value.research_unit_count == level[3] and value.enabled
        and force.add_research(value), "could not start the exact ordinary Bronze level")
      state.in_research = true
    end
  elseif state.phase == "after" and tick_crafting(state, 160, .4) then
    check_complete(force, state)
    state.phase = "complete"
    game.speed = state.speed
    report("initial", state)
    game.server_save(SAVE)
  end
end)
