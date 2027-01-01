local ACTOR = "mir-fixture-bob-electronics-paid-roundtrip"
local MIR = "more-infinite-research"
local CASE = "bob-electronics-paid-roundtrip"
local BOARD = "recipe-prod-research_bob_wooden_board-1"
local RECIPE = "bob-wooden-board"
local PACKS = {"automation-science-pack", "logistic-science-pack"}
local FOLLOWERS = {"landfill", "military"}
local LABS = 20
local POWER = 1000000000
local version = script.active_mods[ACTOR]
local phase = assert(({
  ["0.1.0"] = "source", ["0.2.0"] = "hold", ["0.3.0"] = "return",
})[version], "unexpected roundtrip actor")
local pending, cold = false, false

local function close(actual, expected)
  return type(actual) == "number" and math.abs(actual - expected) < .0001
end

local function same(left, right)
  if type(left) ~= type(right) then return false end
  if type(left) == "number" then return close(left, right) end
  if type(left) ~= "table" then return left == right end
  for key, value in pairs(left) do if not same(value, right[key]) then return false end end
  for key in pairs(right) do if left[key] == nil then return false end end
  return true
end

local function verify_selection()
  assert(script.active_mods.base == "2.1.23" and script.active_mods[MIR] == "5.0.21067"
    and script.active_mods.bobelectronics == "3.0.1" and script.active_mods.bobtech == "3.0.0"
    and script.active_mods.angelssmelting == "2.1.1" and script.active_mods.angelsbioprocessing
    and script.active_mods.angelspetrochem and script.active_mods.angelsrefining,
    "requires the exact combined Bob and Angel board selection")
end

local function technology(force, level, enabled)
  local tech = assert(force.technologies[BOARD], "missing the previously paid Wooden board research")
  local prototype = tech.prototype
  local history = prototypes.get_history("technology", BOARD)
  assert(history and history.created == MIR and prototype.enabled and not prototype.hidden
    and prototype.level == 1 and prototype.max_level == 4294967295 and tech.level == level
    and not tech.researched and tech.enabled == enabled, "unexpected board ownership, interval or enabled state: " .. force.name)
  local effect = prototype.effects[1]
  assert(#prototype.effects == 1 and effect.type == "change-recipe-productivity"
    and effect.recipe == RECIPE and close(effect.change, .02), "changed Wooden board effect")
  assert(tech.research_unit_count == 200 * level and tech.research_unit_energy == 1800, "changed native bill")
  local ingredients = tech.research_unit_ingredients
  assert(#ingredients == 2)
  local names = {}
  for _, ingredient in ipairs(ingredients) do
    assert(ingredient.amount == 1 and not names[ingredient.name])
    names[ingredient.name] = true
  end
  for _, pack in ipairs(PACKS) do assert(names[pack], "wrong native research packs") end
  return tech
end

local function observe_queue(force, names, progress)
  local current = force.current_research
  local actual = {}
  for _, tech in ipairs(force.research_queue) do actual[#actual + 1] = tech.name end
  assert(same(names, actual) and (current and current.name or nil) == names[1]
    and close(force.research_progress, progress), "changed paid queue: " .. force.name)
  return {names = actual, progress = force.research_progress}
end

local function labs_empty(team)
  for _, lab in ipairs(team.labs) do
    for _, pack in ipairs(PACKS) do
      if lab.get_inventory(defines.inventory.lab_input).get_item_count(pack) ~= 0
          or not close(lab.get_stored_durability(pack).durability, 0) then return false end
    end
  end
  return true
end

local function stop_labs(team)
  for _, lab in ipairs(team.labs) do lab.disabled_by_script = true; lab.energy = 0 end
end

local function fund(team, units)
  assert(units % #team.labs == 0 and labs_empty(team), "invalid research lab funding")
  for _, lab in ipairs(team.labs) do
    local input = lab.get_inventory(defines.inventory.lab_input)
    for _, pack in ipairs(PACKS) do
      local amount = units / #team.labs
      assert(input.insert{name=pack, count=amount} == amount, "lab rejected science " .. pack)
    end
    lab.disabled_by_script = false
  end
end

local function power_labs(team)
  for _, lab in ipairs(team.labs) do if not lab.disabled_by_script then lab.energy = POWER end end
end

local function setup_team(surface, role, y, partial)
  local force = game.create_force("mir-board-" .. role)
  assert(not force.technologies.electronics.researched, "Electronics must be physically earned")
  local copper = assert(surface.create_entity{name="electric-furnace", position={0,y}, force=force})
  local recipe = force.recipes["copper-plate"]
  local ingredient, product = recipe.prototype.ingredients[1], recipe.prototype.products[1]
  assert(recipe.enabled and ingredient.name == "angels-ore3-crushed" and ingredient.amount == 3
    and product.name == "copper-plate" and product.amount == 2, "unexpected copper trigger producer")
  assert(copper.get_inventory(defines.inventory.crafter_input).insert{name=ingredient.name, count=15} == 15)
  local labs = {}
  for index = 1, LABS do
    local lab = assert(surface.create_entity{name="lab",
      position={x=7+4*((index-1)%10), y=y+4*math.floor((index-1)/10)}, force=force})
    local modules = lab.get_inventory(defines.inventory.lab_modules)
    assert(not modules or modules.is_empty())
    lab.disabled_by_script = true
    labs[index] = lab
  end
  return {role=role, force=force, copper=copper, labs=labs, partial=partial, completed=0}
end

local function source_offer(team)
  local tech = technology(team.force, 1, true)
  for _, prerequisite in pairs(tech.prerequisites) do
    if not prerequisite.researched then
      assert(prerequisite.name ~= "electronics", "electronics trigger was bypassed")
      prerequisite.research_recursive()
    end
  end
  assert(team.force.add_research(tech) and close(team.force.research_progress, 0))
  fund(team, 200)
end

local function follower_technologies(force)
  return {assert(force.technologies[FOLLOWERS[1]]), assert(force.technologies[FOLLOWERS[2]])}
end

local function observe_team(team, returned)
  local active = team.role == "active"
  local level = returned and active and 3 or 2
  assert(team.completed == level - 1 and labs_empty(team), "missing genuine lab debit/finish")
  for _, lab in ipairs(team.labs) do assert(lab.disabled_by_script and lab.energy == 0, "unparked lab") end
  local tech = technology(team.force, level, phase ~= "hold")
  local paying = phase == "source" and active
  local parked = not paying and not (returned and active) and team.partial / 400 or 0
  assert(close(tech.saved_progress, parked), "changed parked board investment: " .. team.role)
  local queue = paying and {BOARD, FOLLOWERS[1], FOLLOWERS[2]} or FOLLOWERS
  local active_progress = paying and team.partial / 400 or 0
  local recipe = team.force.recipes[RECIPE]
  local limit, bonus = recipe.prototype.maximum_productivity, recipe.productivity_bonus
  assert(recipe.enabled and close(limit, phase == "hold" and 0 or 3), "wrong final recipe limit or unlock")
  -- Capture the API value during a zero-ceiling hold. The exact earned level
  -- and authored effect are checked above; the returning bonus is mandatory.
  if phase == "hold" then assert(close(bonus, .02) or close(bonus, 0), "wrong held bonus")
  else assert(close(bonus, (level - 1) * .02), "lost or double-granted board bonus") end
  return {force=team.force.name, level=level, enabled=tech.enabled, paid_on_next=team.partial,
    saved=tech.saved_progress, count=tech.research_unit_count, reward=bonus, ceiling=limit,
    copper_units=team.copper_units, completed=team.completed, queue=observe_queue(team.force, queue, active_progress)}
end

local function observation()
  local state = storage.roundtrip
  local foreign = technology(state.foreign, 1, false)
  assert(close(foreign.saved_progress, 0) and close(state.foreign.recipes[RECIPE].productivity_bonus, 0),
    "reopened foreign-disabled board or awarded it work")
  return {role=phase, actor=version, mir=script.active_mods[MIR], engine=script.active_mods.base,
    profile=script.active_mods["space-age"] and "space-age" or "base",
    active=observe_team(state.active, phase == "return"), parked=observe_team(state.parked, phase == "return"),
    foreign={name=state.foreign.name, enabled=foreign.enabled, level=foreign.level,
      saved=foreign.saved_progress, queue=observe_queue(state.foreign, {}, 0)}, paid_remainder=state.paid_remainder}
end

local function marker(stage, witnesses)
  log("[MIR5_NATIVE_FIXTURE] RESULT " .. helpers.table_to_json{
    case=CASE, stage=stage, status="passed", on_load_read_only=stage == "reload", witnesses=witnesses,
  })
end

local function settle(state)
  state.phase = phase
  state.witnesses = observation()
  marker("initial", state.witnesses)
  game.server_save("mir5-native-complete")
end

script.on_init(function()
  verify_selection()
  assert(phase == "source", "this phase requires the protected predecessor save")
  game.speed = 64
  local surface = game.create_surface("mir-board-roundtrip", {width=128,height=128})
  surface.generate_with_lab_tiles = true
  surface.request_to_generate_chunks({16, 0}, 3)
  surface.force_generate_chunk_requests()
  local foreign = game.create_force("mir-board-foreign")
  technology(foreign, 1, true).enabled = false
  storage.roundtrip = {step="copper", active=setup_team(surface, "active", -16, 40),
    parked=setup_team(surface, "parked", 16, 20), foreign=foreign, started=game.tick}
end)

script.on_load(function() cold = true end)
script.on_configuration_changed(function(event)
  verify_selection()
  local change = event.mod_changes[ACTOR]
  local prior = phase == "hold" and "source" or "hold"
  local prior_version = phase == "hold" and "0.1.0" or "0.2.0"
  local state = assert(storage.roundtrip)
  assert(phase ~= "source" and state.phase == prior and state.witnesses and change
    and change.old_version == prior_version and change.new_version == version and not event.mod_startup_settings_changed,
    "the actor must be the only change from the protected preceding phase")
  for name in pairs(event.mod_changes) do assert(name == ACTOR, "unexpected changed mod " .. name) end
  pending, cold = true, false
end)

script.on_event(defines.events.on_research_finished, function(event)
  local state = storage.roundtrip
  if not state or event.research.name ~= BOARD then return end
  for _, team in ipairs({state.active, state.parked}) do
    if event.research.force == team.force then
      assert(event.by_script == false and (state.step == "earning" or state.step == "resume"), "unexpected board grant")
      team.completed = team.completed + 1
      stop_labs(team)
      return
    end
  end
end)

script.on_event(defines.events.on_tick, function()
  local state = assert(storage.roundtrip)
  if pending then
    pending = false
    if phase == "hold" then settle(state); return end
    -- Before normal queue reordering is allowed, prove that the parked
    -- source fractions and unrelated followers survived the load.
    for _, team in ipairs({state.active, state.parked}) do
      assert(close(technology(team.force, 2, true).saved_progress, team.partial / 400), "missing restored payment")
      observe_queue(team.force, FOLLOWERS, 0)
    end
    technology(state.foreign, 1, false)
    local team = state.active
    local queued = follower_technologies(team.force)
    table.insert(queued, 1, team.force.technologies[BOARD])
    team.force.research_queue = queued
    observe_queue(team.force, {BOARD, FOLLOWERS[1], FOLLOWERS[2]}, .1)
    state.paid_remainder = 360
    state.step, state.started = "resume", game.tick
    fund(team, state.paid_remainder)
    return
  end
  if state.phase == phase then
    if cold then
      cold = false
      local witnesses = observation()
      assert(same(state.witnesses, witnesses), "cold read changed charged science or queue/force state")
      marker("reload", witnesses)
    end
    return
  end
  assert(game.tick - state.started < 120000, "paid board transition timed out")
  local teams = {state.active, state.parked}
  if state.step == "copper" then
    local ready = true
    for _, team in ipairs(teams) do
      if not team.copper_units then
        team.copper.energy = POWER
        if team.force.technologies.electronics.researched then
          local units = team.copper.get_inventory(defines.inventory.crafter_output).get_item_count("copper-plate")
          assert(units == 10, "Electronics requires five real copper crafts")
          team.copper_units = units
          team.copper.disabled_by_script = true
        else
          ready = false
        end
      end
    end
    if ready then
      state.step = "earning"
      for _, team in ipairs(teams) do source_offer(team) end
    end
  elseif state.step == "earning" then
    for _, team in ipairs(teams) do power_labs(team) end
    if state.active.completed == 1 and state.parked.completed == 1 then
      state.step = "partial"
      for _, team in ipairs(teams) do
        local tech = technology(team.force, 2, true)
        assert(team.force.add_research(tech) and close(team.force.research_progress, 0))
        fund(team, team.partial)
      end
    end
  elseif state.step == "partial" then
    local ready = true
    for _, team in ipairs(teams) do
      if not team.funded then
        power_labs(team)
        if labs_empty(team) and close(team.force.research_progress, team.partial / 400) then
          stop_labs(team)
          team.funded = true
        else
          ready = false
        end
      end
    end
    if ready then
      for _, name in ipairs(FOLLOWERS) do assert(state.active.force.add_research(name), "cannot queue " .. name) end
      state.parked.force.research_queue = follower_technologies(state.parked.force)
      assert(close(state.parked.force.technologies[BOARD].saved_progress, .05), "native parking lost lab-paid science")
      settle(state)
    end
  elseif state.step == "resume" then
    power_labs(state.active)
    if state.active.completed == 2 then settle(state) end
  else
    error("unknown paid board phase " .. tostring(state.step))
  end
end)
