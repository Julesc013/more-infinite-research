-- Pay the default bills on one native lab. Only the fixture's lab speed is
-- increased. The prototype counts, time, science and effects remain intact.
local KEY = "mir5_bob_tech_gameplay"
local CASE, SAVE = "bob-tech-gameplay", "mir5-native-complete"
local AUTOMATION, LOGISTIC, SPACE = "automation-science-pack", "logistic-science-pack", "space-science-pack"
local SCIENCE = {AUTOMATION, LOGISTIC, SPACE}
local BILL = {[AUTOMATION]=14400, [LOGISTIC]=9600, [SPACE]=10200}
local SPEED, ENERGY, DEADLINE = 899, 100000000, 72000
local NATIVE_INFINITE = 4294967295
local DIRECT_TIN_TAIL = "recipe-prod-research_material_tin-4"
local API = "more-infinite-research.api.v1"
local loaded, reported = false, false

local REQUIRED = {
  base="2.1.28", ["elevated-rails"]="2.1.28", quality="2.1.28", recycler="2.1.28", ["space-age"]="2.1.28",
  boblibrary="3.0.1", bobores="3.0.0", bobplates="3.0.2", bobelectronics="3.0.1", bobtech="3.0.0",
  angelsrefining="2.1.3", angelsrefininggraphics="2.1.0", angelspetrochem="2.1.3",
  angelspetrochemgraphics="2.1.0", angelssmelting="2.1.1", angelssmeltinggraphics="2.1.1",
  ["mir-fixture-mir5-active-mods-observer"]="0.1.0", ["more-infinite-research"]="5.0.21067",
  ["mir-fixture-mir5-bob-tech-gameplay"]="0.2.0",
}
local FAMILIES = {
  {key="research_material_tin", early="recipe-prod-research_material_tin-1",
    tail="recipe-prod-research_material_tin-bobtech-4", early_packs={AUTOMATION},
    tail_packs={AUTOMATION, SPACE}, recipes={"angels-plate-tin", "angels-plate-tin-2"}},
  {key="research_material_gunmetal", early="recipe-prod-research_material_gunmetal-1",
    tail="recipe-prod-research_material_gunmetal-4", early_packs={AUTOMATION, LOGISTIC},
    tail_packs={AUTOMATION, LOGISTIC, SPACE}, recipes={"angels-plate-gunmetal"}},
  {key="research_material_invar", early="recipe-prod-research_material_invar-1",
    tail="recipe-prod-research_material_invar-4", early_packs={AUTOMATION, LOGISTIC},
    tail_packs={AUTOMATION, LOGISTIC, SPACE}, recipes={"angels-plate-invar"}},
}
local EXTERNAL_PREREQUISITES = {
  AUTOMATION, LOGISTIC, SPACE,
  "angels-tin-smelting-1", "angels-tin-casting-2", "angels-gunmetal-smelting-1", "angels-invar-smelting-1",
}
local PLAN = {}
for _, family in ipairs(FAMILIES) do
  for level, count in ipairs({200, 400, 800, 1600, 1800}) do
    PLAN[#PLAN + 1] = {family=family, id=level <= 3 and family.early or family.tail,
      level=level, count=count, packs=level <= 3 and family.early_packs or family.tail_packs}
  end
end

local function check(value, message)
  return assert(value, "[mir5-bob-tech-gameplay] " .. message)
end

local function near(actual, expected)
  return type(actual) == "number" and math.abs(actual - expected) <= .00001
end

local function check_closure()
  for name, version in pairs(REQUIRED) do
    check(script.active_mods[name] == version, "unexpected narrow BobTech closure member " .. name)
  end
  for name in pairs(script.active_mods) do
    check(REQUIRED[name] ~= nil, "unexpected active mod " .. name)
  end
end

local function technology(force, id)
  local value = force.technologies[id]
  check(value and value.valid and value.name == id and value.prototype, "missing native technology " .. id)
  return value
end

local function owned(id)
  local history = prototypes.get_history("technology", id)
  return history and history.created == "more-infinite-research"
end

local function check_stage(force, family, continuation)
  local id = continuation and family.tail or family.early
  local value = technology(force, id)
  local prototype = value.prototype
  local start = continuation and 4 or 1
  local maximum = continuation and NATIVE_INFINITE or 3
  local formula = continuation and "1600+200*(L-4)" or "200*2^(L-1)"
  check(owned(id) and not prototype.hidden and value.enabled and prototype.level == start
    and prototype.max_level == maximum and prototype.research_unit_count_formula == formula
    and value.research_unit_energy == 1800, id .. " owner, level boundary, price formula or time changed")
  local expected = continuation and family.tail_packs or family.early_packs
  local packs, listed = value.research_unit_ingredients, {}
  for _, name in ipairs(expected) do listed[name] = true end
  for _, pack in ipairs(packs) do
    check(listed[pack.name] and pack.amount == 1, id .. " unexpected science input " .. pack.name)
    listed[pack.name] = nil
  end
  check(next(listed) == nil, id .. " is missing an expected science pack")
  local effects = prototype.effects
  check(#effects == #family.recipes, id .. " native recipe effect count changed")
  for index, recipe in ipairs(family.recipes) do
    local effect = effects[index]
    check(effect.type == "change-recipe-productivity" and effect.recipe == recipe and near(effect.change, .02),
      id .. " native recipe effect changed for " .. recipe)
  end
  local status = remote.call(API, "get_research", force.index, id)
  check(status and status.name == id and status.level == value.level and status.max_level == maximum
    and status.enabled == value.enabled and status.researched == value.researched, id .. " API facts changed")
  return value
end

local function check_dormant(force)
  local direct = technology(force, DIRECT_TIN_TAIL)
  check(owned(DIRECT_TIN_TAIL) and direct.prototype.hidden and direct.enabled == false and
    #(direct.prototype.effects or {}) == 0, "direct Bob tail is not dormant")
end

local function check_bonus(force, family, expected)
  for _, name in ipairs(family.recipes) do
    local recipe = force.recipes[name]
    check(recipe and recipe.valid and recipe.enabled and near(recipe.productivity_bonus, expected),
      "native recipe productivity differs for " .. name)
  end
end

local function lab_input(state)
  check(state.lab and state.lab.valid and state.lab.prototype.name == "lab", "ordinary lab is absent")
  return check(state.lab.get_inventory(defines.inventory.lab_input), "ordinary lab inventory is absent")
end

local function check_payment(state)
  local input = lab_input(state)
  for _, name in ipairs(SCIENCE) do
    local capacity = prototypes.item[name].science_capacity
    local stored = state.lab.get_stored_durability(name).durability
    check(type(capacity) == "number" and capacity > 0 and type(stored) == "number" and stored >= 0,
      "science pack durability unavailable for " .. name)
    local remaining = state.unfed[name] + input.get_item_count(name) + stored / capacity
    check(near(BILL[name] + 2 - remaining, state.paid[name]), "native lab science payment differs for " .. name)
  end
end

local function check_complete(force, state)
  check(state.finished == #PLAN and #state.completed == #PLAN
    and force.current_research == nil and #force.research_queue == 0,
    "ordinary lab did not complete every selected level")
  for _, family in ipairs(FAMILIES) do
    local early, tail = check_stage(force, family, false), check_stage(force, family, true)
    check(early.level == 3 and early.researched and tail.level == 6 and not tail.researched
      and tail.research_unit_count == 2000, family.key .. " completed progression or next price differs")
    check_bonus(force, family, .1)
  end
  check_dormant(force)
  for _, name in ipairs(SCIENCE) do
    check(state.paid[name] == BILL[name], "total expected payment differs for " .. name)
  end
  check(force.laboratory_speed_modifier == state.lab_speed and force.laboratory_productivity_bonus == 0,
    "saved native lab modifier differs")
  check_payment(state)
end

local function marker(stage, state)
  log("[MIR5_NATIVE_FIXTURE] RESULT " .. helpers.table_to_json({
    case=CASE, stage=stage, status="passed",
    witnesses={
      profile="f210-bobtech-angel-smelting", selected_families=3, named_technologies=6,
      actual_lab_completions=state.finished, finite_levels_completed_by_lab=9,
      continuation_levels_completed_by_lab=6, science_consumed=state.paid,
      completed=state.completed, native_recipe_productivity={tin=.1, gunmetal=.1, invar=.1},
      native_next_level=6, native_next_level_cost=2000, native_infinite_maximum=NATIVE_INFINITE,
      ordinary_count_time_and_science_verified=true, fixture_accelerates_lab_speed=true,
      on_load_read_only=stage == "reload",
    },
  }))
end

script.on_init(function()
  check_closure()
  check(storage[KEY] == nil, "fresh fixture found existing saved state")
  local force = game.forces.player
  check(force.laboratory_productivity_bonus == 0, "fixture requires zero initial laboratory productivity")
  for _, name in ipairs(EXTERNAL_PREREQUISITES) do technology(force, name).researched = true end
  for _, family in ipairs(FAMILIES) do
    local early, tail = check_stage(force, family, false), check_stage(force, family, true)
    check(early.level == 1 and not early.researched and tail.level == 4 and not tail.researched,
      family.key .. " fixture requires uninvested stages")
    check(settings.startup["ips-max-level-" .. family.key].value == 0, family.key .. " default cap differs")
    check_bonus(force, family, 0)
  end
  check_dormant(force)
  local surface = game.surfaces[1]
  local position = check(surface.find_non_colliding_position("lab", force.get_spawn_position(surface), 32, 1),
    "no safe test position for the ordinary lab")
  local lab = check(surface.create_entity{name="lab", position=position, force=force}, "could not place ordinary lab")
  local state = {lab=lab, phase="researching", finished=0, completed={},
    unfed={}, paid={}, speed=game.speed, lab_speed=force.laboratory_speed_modifier, deadline=game.tick + DEADLINE}
  for _, name in ipairs(SCIENCE) do state.unfed[name], state.paid[name] = BILL[name] + 2, 0 end
  storage[KEY] = state
  force.laboratory_speed_modifier = state.lab_speed + SPEED
  game.speed = 16
end)

script.on_event(defines.events.on_research_finished, function(event)
  local state = storage[KEY]
  if not state or state.phase ~= "researching" or event.research.force ~= game.forces.player then return end
  local expected = PLAN[state.finished + 1]
  check(expected and event.by_script == false and state.started and event.research.name == expected.id,
    "unexpected or scripted material completion")
  state.finished = state.finished + 1
  state.started = false
end)

script.on_load(function()
  local state = storage[KEY]
  loaded = state and state.phase == "complete"
  reported = false
end)

script.on_event(defines.events.on_tick, function()
  local state, force = storage[KEY], game.forces.player
  if state.phase == "complete" then
    if loaded and not reported then
      check_closure()
      check_complete(force, state)
      marker("reload", state)
      reported = true
    end
    return
  end
  check(game.tick <= state.deadline, "ordinary labs exceeded the fixture tick bound")
  if #state.completed < state.finished then
    local step = PLAN[state.finished]
    local technology_after = technology(force, step.id)
    local following = step.level == 3 and 3 or step.level + 1
    check(technology_after.level == following and technology_after.researched == (step.level == 3),
      "native completion advanced the wrong level for " .. step.id)
    for _, name in ipairs(step.packs) do state.paid[name] = state.paid[name] + step.count end
    check_payment(state)
    check_bonus(force, step.family, step.level * .02)
    state.completed[state.finished] = {id=step.id, level=step.level, count=step.count}
  end
  if state.finished == #PLAN then
    force.laboratory_speed_modifier = state.lab_speed
    game.speed = state.speed
    check_complete(force, state)
    state.phase = "complete"
    marker("initial", state)
    game.server_save(SAVE)
    return
  end
  local input = lab_input(state)
  state.lab.energy = ENERGY
  for _, name in ipairs(SCIENCE) do
    local amount = state.unfed[name]
    if amount > 0 then state.unfed[name] = amount - input.insert{name=name, count=amount} end
  end
  if not state.started and force.current_research == nil then
    local step = PLAN[state.finished + 1]
    local value = technology(force, step.id)
    check(value.level == step.level and value.research_unit_count == step.count and value.enabled
      and force.add_research(value), "could not start the expected native price and level for " .. step.id)
    state.started = true
  end
end)
