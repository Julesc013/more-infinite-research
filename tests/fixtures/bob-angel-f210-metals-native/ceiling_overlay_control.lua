local facts = require("facts")
local production = require("production")
local ACTOR, MIR = "mir-fixture-bob-angel-metals-native", "more-infinite-research"
local CASE = "bob-angel-f210-metals-ceiling"
local version = script.active_mods[ACTOR]
local hold = version == facts.actor.hold
local mode = hold and "hold" or "return"
local receipt_key = "casting_ceiling_probe"
local pending, cold = false, false

local function close(left, right)
  return type(left) == "number" and math.abs(left - right) < 0.0001
end

local function same(left, right)
  if type(left) ~= type(right) then return false end
  if type(left) == "number" then return close(left, right) end
  if type(left) ~= "table" then return left == right end
  for key, value in pairs(left) do if not same(value, right[key]) then return false end end
  for key in pairs(right) do if left[key] == nil then return false end end
  return true
end

local function queue(force, names, progress)
  local actual = {}
  for _, row in ipairs(force.research_queue) do actual[#actual + 1] = row.name end
  assert(same(actual, names) and force.current_research and force.current_research.name == names[1]
    and close(force.research_progress, progress), "casting overlay changed unrelated queue or payment: " .. force.name)
  return {names=actual, progress=force.research_progress}
end

local function frozen_lab(lab)
  assert(lab and lab.valid and lab.disabled_by_script and lab.energy == 0, "prior paid lab was not kept parked")
  for _, pack in ipairs(facts.packs) do
    assert(lab.get_inventory(defines.inventory.lab_input).get_item_count(pack) == 0
      and close(lab.get_stored_durability(pack).durability, 0), "prior lab acquired unobserved science")
  end
end

local function force_state(force, primary, profile)
  local rows, bonuses, ceiling = {}, {}, {}
  local level = primary and 2 or 1
  local expected_bonus = primary and facts.effect or 0
  for _, metal in ipairs(facts.metals) do
    local technology = assert(force.technologies[metal.id], "the exact prior paid technology disappeared: " .. metal.id)
    local prototype = technology.prototype
    local history = prototypes.get_history("technology", technology.name)
    local paused = primary and metal.name == "tin" and 1 / 32 or 0
    assert(history and history.created == MIR and prototype.enabled and not prototype.hidden and technology.enabled == not hold
      and technology.level == level and not technology.researched and prototype.max_level == 3
      and close(technology.saved_progress, paused)
      and technology.research_unit_count == facts.count * facts.growth ^ (level - 1)
      and technology.research_unit_energy == facts.time * 60, "exact casting owner or saved investment differs: " .. force.name .. "/" .. metal.name)
    local named = {}
    for _, effect in ipairs(prototype.effects) do
      assert(effect.type == "change-recipe-productivity" and not named[effect.recipe] and close(effect.change, facts.effect),
        "duplicate or changed native casting effect")
      named[effect.recipe] = true
    end
    assert(#prototype.effects == 2, "the exact casting reward vector changed")
    for index, route in ipairs(metal.routes) do
      local recipe = production.route(force, route, expected_bonus)
      local cap = index == 2 and hold and 5 or 3
      assert(named[route.recipe] and close(recipe.prototype.maximum_productivity, cap), "wrong final recipe ceiling or binding")
      ceiling[route.recipe], bonuses[route.recipe] = recipe.prototype.maximum_productivity, recipe.productivity_bonus
    end
    rows[metal.name] = {id=technology.name, level=technology.level, enabled=technology.enabled, hidden=prototype.hidden,
      saved=technology.saved_progress, price=technology.research_unit_count, max=prototype.max_level, creator=history.created}
  end
  return {rows=rows, bonuses=bonuses, ceilings=ceiling, historical_holders=facts.full_holders(force, profile)}
end

local function observation()
  local before = storage.observation
  local player, companion = game.forces.player, game.forces["mir-ba-metals-companion"]
  assert(before.mir == facts.successor and before.player_queue.names[1] == facts.metals[1].id
    and before.player_queue.names[2] == "landfill" and #before.player_queue.names == 2
    and close(before.player_queue.progress, 1 / 32), "overlay requires the prior true paid tin queue")
  frozen_lab(storage.lab)
  frozen_lab(storage.foreign_lab)
  local prior_products = production.observe(storage.source_casting)
  local paid_products = production.observe(storage.successor_casting)
  assert(same(prior_products, before.previous_outputs) and same(paid_products, before.successor_outputs),
    "casting output witness changed")
  local affected = force_state(player, true, before.profile)
  local unrelated = force_state(companion, false, before.profile)
  assert(same(affected.bonuses, before.native_bonuses) and same(unrelated.bonuses, before.unrelated.effects),
    "earned native recipe bonus changed while research was withheld")
  return {profile=before.profile, mode=mode, actor=version, mir=script.active_mods[MIR],
    affected=affected, unrelated=unrelated, previous_outputs=prior_products, successor_outputs=paid_products,
    player_queue=queue(player, {"landfill"}, 0),
    foreign_queue=queue(companion, {"automation", "landfill"}, .1)}
end

local function marker(stage, evidence)
  log("[MIR5_NATIVE_FIXTURE] RESULT " .. helpers.table_to_json{
    case=CASE, stage=stage, status="passed", on_load_read_only=stage == "reload", witnesses=evidence,
  })
end

script.on_init(function() error("casting overlay requires a protected paid predecessor") end)
script.on_load(function() cold = true end)
script.on_configuration_changed(function(event)
  assert((hold or version == facts.actor.restored) and script.active_mods[MIR] == facts.successor and script.active_mods.base == "2.1.23",
    "unexpected casting overlay engine or MIR")
  local change = event.mod_changes[ACTOR]
  assert(storage.phase == "successor-saved" and change and change.new_version == version
    and change.old_version == (hold and facts.actor.paid or facts.actor.hold) and not event.mod_startup_settings_changed,
    "casting overlay must be the only upgrade")
  for name in pairs(event.mod_changes) do assert(name == ACTOR, "unexpected changed mod: " .. name) end
  local prior = storage[receipt_key]
  assert(hold and prior == nil or not hold and prior and prior.mode == "hold",
    "casting overlay predecessor is not the required protected phase")
  pending, cold = true, false
end)

script.on_event(defines.events.on_tick, function()
  if pending then
    local evidence = observation()
    storage[receipt_key] = evidence
    pending = false
    marker("initial", evidence)
    game.server_save("mir5-native-complete")
  elseif cold then
    local evidence = observation()
    assert(same(evidence, storage[receipt_key]), "casting overlay cold observation differs")
    marker("reload", evidence)
    cold = false
  end
end)
