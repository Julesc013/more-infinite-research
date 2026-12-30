local facts = require("facts")
local production = require("production")
local MIR = "more-infinite-research"
local SAVE = "mir5-native-complete"
local FOREIGN = "mir-ba-metals-companion"
local POWER, EPS = 1000000000, 0.0001
local loaded = false

local function close(left, right)
  return type(left) == "number" and math.abs(left - right) <= EPS
end

local function same(left, right)
  if type(left) ~= type(right) then return false end
  if type(left) == "number" then return close(left, right) end
  if type(left) ~= "table" then return left == right end
  for key, value in pairs(left) do if not same(value, right[key]) then return false end end
  for key in pairs(right) do if left[key] == nil then return false end end
  return true
end

local function identity()
  local mods = script.active_mods
  local version = mods[MIR]
  assert(mods.base == "2.1.23" and (version == facts.source or version == facts.successor),
    "unexpected engine or MIR version")
  for _, metal in ipairs(facts.metals) do
    local terms = {
      ["ips-enable-"]=true, ["ips-cost-base-"]=facts.count, ["ips-cost-linear-increment-"]=0,
      ["ips-cost-growth-"]=facts.growth, ["ips-research-time-"]=facts.time,
      ["ips-effect-per-level-"]=facts.effect * 100,
    }
    for key, expected in pairs(terms) do
      local name = key .. metal.family
      local setting, prototype = settings.startup[name], prototypes.mod_setting[name]
      assert(setting and prototype and not prototype.hidden and setting.value == expected, "startup terms differ: " .. name)
    end
  end
  return version, mods["space-age"] and "space_age" or "base"
end

local function tech(force, name)
  local value = force.technologies[name]
  assert(value, "missing named technology: " .. name)
  return value
end

local function prerequisites(metal)
  local names = {metal.smelting, metal.casting}
  for index=1,metal.science_count do names[#names + 1] = facts.packs[index] end
  return names
end

local function assert_missing(force)
  for _, metal in ipairs(facts.metals) do
    assert(not force.technologies[metal.id] and not force.technologies[metal.late]
      and not force.technologies[metal.direct[1]] and not force.technologies[metal.direct[2]],
      "published metal row is unexpectedly present")
  end
end

local function native_row(force, metal, level)
  local value = tech(force, metal.id)
  local prototype = value.prototype
  local history = assert(prototypes.get_history("technology", metal.id))
  assert(history.created == MIR and prototype.level == 1 and prototype.max_level == 3 and prototype.enabled
    and not prototype.hidden and value.enabled and value.level == level and not value.researched
    and value.research_unit_count == facts.count * facts.growth ^ (level - 1)
    and value.research_unit_energy == facts.time * 60 and not force.technologies[metal.late],
    "finite material row state or unit terms differ: " .. metal.id)
  local expected_names = prerequisites(metal)
  table.sort(expected_names)
  local observed_names = {}
  for _, item in pairs(prototype.prerequisites) do observed_names[#observed_names + 1] = item.name end
  table.sort(observed_names)
  assert(same(observed_names, expected_names), "native material prerequisite set differs: " .. metal.id)
  local science = {}
  for _, item in ipairs(value.research_unit_ingredients) do
    assert(not science[item.name] and item.amount == 1, "unexpected science quantity or duplicate pack")
    science[item.name] = item.amount
  end
  local expected_science = {}
  for index=1,metal.science_count do expected_science[facts.packs[index]] = 1 end
  assert(same(science, expected_science), "native material science vector differs: " .. metal.id)
  local effects = {}
  for _, effect in ipairs(prototype.effects) do
    assert(effect.type == "change-recipe-productivity" and close(effect.change, facts.effect)
      and not effects[effect.recipe], "unexpected or repeated metal recipe effect: " .. metal.id)
    effects[effect.recipe] = effect.change
  end
  assert(#prototype.effects == 2 and effects[metal.routes[1].recipe] and effects[metal.routes[2].recipe],
    "native material effects must name both casting routes")
  return {id=value.name, creator=history.created, level=value.level, max_level=prototype.max_level,
    enabled=value.enabled, hidden=prototype.hidden, price=value.research_unit_count, energy=value.research_unit_energy,
    science=science, prerequisites=observed_names, effects=effects}
end

local function assert_routes(force, bonus)
  local effects = {}
  for _, metal in ipairs(facts.metals) do
    for _, route in ipairs(metal.routes) do
      local recipe = production.route(force, route, bonus)
      local unlock = tech(force, route.unlock)
      assert(unlock.researched, "named upstream casting prerequisite is not researched")
      local count = 0
      for _, effect in ipairs(unlock.prototype.effects) do
        if effect.type == "unlock-recipe" and effect.recipe == route.recipe then count = count + 1 end
      end
      assert(count == 1, "native casting route lost its named upstream unlock")
      effects[route.recipe] = recipe.productivity_bonus
    end
  end
  return effects
end

local function queue(force, names, progress)
  local actual = {}
  for _, value in ipairs(force.research_queue) do actual[#actual + 1] = value.name end
  assert(same(actual, names) and (force.current_research and force.current_research.name or false) == (names[1] or false)
    and close(force.research_progress, progress), "native queue order or active payment differs: "
      .. force.name .. " " .. table.concat(actual, "|") .. " " .. force.research_progress)
  return {names=actual, progress=force.research_progress}
end

local function lab_inventory(lab)
  local inventory = lab.get_inventory(defines.inventory.lab_input)
  assert(inventory, "missing ordinary lab input inventory")
  return inventory
end

local function science_left(lab, pack)
  local capacity = assert(prototypes.item[pack].science_capacity)
  local stored = lab.get_stored_durability(pack)
  local inventory = lab_inventory(lab).get_item_count(pack)
  local durability = stored and stored.durability or 0
  return {items=inventory, durability=durability, normalized=inventory + durability / capacity}
end

local function set_lab_running(lab, running)
  lab.disabled_by_script = not running
  lab.energy = running and POWER or 0
end

local function create_lab(surface, force, position)
  local lab = assert(surface.create_entity{name="lab", position=position, force=force}, "could not place real lab")
  assert(lab.quality.name == "normal" and lab.prototype.science_pack_drain_rate_percent == 100
    and close(lab.prototype.get_researching_speed("normal"), 1), "ordinary vanilla lab terms differ")
  local modules = lab.get_inventory(defines.inventory.lab_modules)
  assert((not modules or modules.is_empty()) and lab_inventory(lab).is_empty(), "lab does not begin empty")
  set_lab_running(lab, false)
  return lab
end

local function insert(lab, pack, count)
  assert(close(science_left(lab, pack).normalized, 0) and
    lab_inventory(lab).insert{name=pack, count=count} == count, "lab did not accept its exact ordinary science bill")
end

local function exhausted(lab, pack)
  local observed = science_left(lab, pack)
  assert(close(observed.normalized, 0), "lab bill was not exhausted: " .. pack .. " " .. observed.normalized)
  return observed
end

local function setup_source(state)
  local player = game.forces.player
  local foreign = game.create_force(FOREIGN)
  local surface = game.surfaces[1]
  surface.request_to_generate_chunks({24, 80}, 1)
  surface.force_generate_chunk_requests()
  local tiles = {}
  for x=4,37 do
    for y=65,93 do tiles[#tiles + 1] = {name="landfill", position={x,y}} end
  end
  surface.set_tiles(tiles, true)
  for _, force in ipairs({player, foreign}) do
    assert_missing(force)
    for _, metal in ipairs(facts.metals) do
      for _, name in ipairs(prerequisites(metal)) do tech(force, name).researched = true end
    end
    assert_routes(force, 0)
  end
  local automation, landfill = tech(foreign, "automation"), tech(foreign, "landfill")
  assert(automation.research_unit_count == 10 and not automation.researched and not landfill.researched,
    "foreign native queue probe differs")
  assert(foreign.add_research(automation) and foreign.add_research(landfill), "could not queue unrelated native research")
  queue(foreign, {"automation", "landfill"}, 0)
  state.foreign_lab = create_lab(surface, foreign, {8,88})
  insert(state.foreign_lab, facts.packs[1], 1)
  set_lab_running(state.foreign_lab, true)
  state.source_casting = production.begin(player, surface, 72, 0)
  state.deadline, state.phase = game.tick + 12000, "source-casting"
end

local function foreign_observation(state)
  local force = assert(game.forces[FOREIGN])
  assert(state.foreign_lab.disabled_by_script and state.foreign_lab.energy == 0 and not tech(force, "automation").researched
    and not tech(force, "landfill").researched, "unrelated force was modified")
  return {queue=queue(force, {"automation", "landfill"}, 0.1),
    payment=exhausted(state.foreign_lab, facts.packs[1]), effects=assert_routes(force, 0)}
end

local function begin_payment(state, index)
  local metal = facts.metals[index]
  local player = game.forces.player
  assert(player.current_research == tech(player, metal.id) and close(player.research_progress, 0), "native payment route differs")
  state.active_price = native_row(player, metal, 1).price
  for pack=1,metal.science_count do insert(state.lab, facts.packs[pack], state.active_price) end
  state.phase = index == 1 and "pay-tin" or "pay-zinc"
  set_lab_running(state.lab, true)
end

local function observe(state, version, profile)
  local player = game.forces.player
  local current = {profile=profile, mir=version, previous_outputs=production.observe(state.source_casting),
    unrelated=foreign_observation(state)}
  assert(same(current.unrelated, state.unrelated_source), "base force's paid queue changed")
  if version == facts.source then
    assert_missing(player)
    current.native_rows = false
    current.player_queue = queue(player, {}, 0)
    current.native_bonuses = assert_routes(player, 0)
  else
    current.native_rows = {}
    current.historical_holders = {
      player = facts.full_holders(player, profile),
      unrelated = facts.full_holders(game.forces[FOREIGN], profile),
    }
    for index, metal in ipairs(facts.metals) do
      current.native_rows[metal.name] = native_row(player, metal, 2)
      native_row(game.forces[FOREIGN], metal, 1)
      assert(state.payments[index].tech == metal.id, "saved lab completion record differs")
    end
    current.transition = state.transition
    current.payments = state.payments
    current.successor_outputs = production.observe(state.successor_casting)
    current.player_queue = queue(player, {facts.metals[1].id, "landfill"}, 1 / (facts.count * facts.growth))
    current.native_bonuses = assert_routes(player, facts.effect)
    assert(state.lab.disabled_by_script and state.lab.energy == 0, "follow-up lab should be parked before saving")
    current.followup_remaining = exhausted(state.lab, facts.packs[1])
  end
  return current
end

local function marker(stage, observation)
  log("[MIR5_NATIVE_FIXTURE] RESULT " .. helpers.table_to_json{
    case=facts.case, stage=stage, status="passed", on_load_read_only=stage == "reload", witnesses=observation,
  })
end

local function save(state, version, profile)
  state.observation = observe(state, version, profile)
  state.phase = version == facts.source and "source-saved" or "successor-saved"
  loaded = false
  marker("initial", state.observation)
  game.server_save(SAVE)
end

script.on_init(function()
  local version, profile = identity()
  local player = game.forces.player
  local rows, holders = false, false
  if version == facts.source then
    assert_missing(player)
    storage.phase = "source-start"
  else
    rows = {}
    for _, metal in ipairs(facts.metals) do rows[metal.name] = native_row(player, metal, 1) end
    holders = facts.full_holders(player, profile)
    storage.phase = "fresh-successor-admission"
  end
  log("[MIR5_BOB_ANGEL_METALS] RESULT " .. helpers.table_to_json{
    stage="init", mir=version, profile=profile, native_rows=rows, historical_holders=holders,
  })
end)

script.on_configuration_changed(function(event)
  local version = identity()
  local change = event.mod_changes[MIR]
  assert(storage.phase == "source-saved" and version == facts.successor and change and
    change.old_version == facts.source and change.new_version == facts.successor and not event.mod_startup_settings_changed,
    "expected only the pinned MIR package change on the completed predecessor")
  for mod in pairs(event.mod_changes) do assert(mod == MIR, "unexpected changed mod: " .. mod) end
  storage.transition = {old=change.old_version, new=change.new_version, startup_changed=false}
  storage.phase = "successor-start"
  loaded = false
end)

script.on_load(function() loaded = true end)

script.on_event(defines.events.on_research_finished, function(event)
  local name, force = event.research.name, event.research.force
  if force.name == FOREIGN then
    assert(name ~= "automation" and name ~= "landfill", "unrelated force must stay partially paid")
    return
  end
  local tin, zinc = facts.metals[1], facts.metals[2]
  if force ~= game.forces.player or (name ~= tin.id and name ~= zinc.id) then return end
  local valid = storage.phase == "pay-tin" and event.research.name == tin.id
    or storage.phase == "pay-zinc" and event.research.name == zinc.id
  assert(valid and not event.by_script, "expected exactly two ordinary lab material completions")
  set_lab_running(storage.lab, false)
  storage.phase = storage.phase == "pay-tin" and "tin-finished" or "zinc-finished"
end)

local function on_tick()
  local state = storage
  local phase = state.phase
  if phase == "source-saved" or phase == "successor-saved" then
    if loaded then
      local version, profile = identity()
      local actual = observe(state, version, profile)
      assert(same(actual, state.observation), "completed native state differs on cold load")
      marker("reload", actual)
      loaded = false
    end
    return
  end
  if phase == "source-start" then
    local version = identity()
    assert(version == facts.source)
    game.speed = 16
    setup_source(state)
    return
  end
  if phase == "fresh-successor-admission" then return end
  if phase == "successor-start" then
    local player = game.forces.player
    local _, profile = identity()
    facts.full_holders(player, profile)
    facts.full_holders(game.forces[FOREIGN], profile)
    assert(same(foreign_observation(state), state.unrelated_source), "MIR upgrade changed unrelated paid research")
    assert_routes(player, 0)
    queue(player, {}, 0)
    for _, metal in ipairs(facts.metals) do
      native_row(player, metal, 1)
      for _, name in ipairs(prerequisites(metal)) do
        assert(tech(player, name).researched, "lost required upstream research: " .. name)
      end
    end
    for _, metal in ipairs(facts.metals) do
      local technology = tech(player, metal.id)
      assert(player.add_research(technology), "could not queue enabled native metal research: " .. metal.id)
    end
    queue(player, {facts.metals[1].id, facts.metals[2].id}, 0)
    state.lab = create_lab(game.surfaces[1], player, {24,88})
    state.payments, state.deadline = {}, game.tick + 12000
    game.speed = 16
    begin_payment(state, 1)
    return
  end
  if game.tick >= state.deadline then
    local batches = phase == "source-casting" and state.source_casting or state.successor_casting
    error("native gameplay did not settle before deadline: " .. helpers.table_to_json{
      phase=phase, tick=game.tick, deadline=state.deadline, casting=production.describe(batches),
      player_progress=game.forces.player.research_progress, foreign_progress=game.forces[FOREIGN].research_progress,
    })
  end
  if phase == "source-casting" then
    local value = game.forces[FOREIGN].research_progress
    if value < 0.1 - EPS then state.foreign_lab.energy = POWER
    elseif not state.foreign_lab.disabled_by_script then
      set_lab_running(state.foreign_lab, false)
      state.unrelated_source = foreign_observation(state)
    end
    if production.tick(state.source_casting) and state.unrelated_source then
      local version, profile = identity()
      save(state, version, profile)
    end
  elseif phase == "pay-tin" or phase == "pay-zinc" then
    state.lab.energy = POWER
  elseif phase == "tin-finished" or phase == "zinc-finished" then
    local player = game.forces.player
    local index = phase == "tin-finished" and 1 or 2
    local metal = facts.metals[index]
    local result = native_row(player, metal, 2)
    local paid = {}
    for pack=1,metal.science_count do
      local name = facts.packs[pack]
      paid[name] = {inserted=state.active_price, after=exhausted(state.lab, name)}
    end
    state.payments[index] = {tech=metal.id, first_price=state.active_price, next_price=result.price, by_script=false, science=paid}
    if index == 1 then
      queue(player, {facts.metals[2].id}, 0)
      begin_payment(state, 2)
    else
      queue(player, {}, 0)
      assert_routes(player, facts.effect)
      local followup, unrelated = tech(player, facts.metals[1].id), tech(player, "landfill")
      assert(player.add_research(followup) and player.add_research(unrelated),
        "could not queue genuine follow-up and unrelated technology")
      queue(player, {facts.metals[1].id, "landfill"}, 0)
      insert(state.lab, facts.packs[1], 1)
      set_lab_running(state.lab, true)
      state.successor_casting = production.begin(player, game.surfaces[1], 80, facts.effect)
      -- The unchanged speed-3 caster needs about 8,080 ticks for this
      -- batch. Give casting its own budget after both paid researches.
      state.deadline, state.phase = game.tick + 12000, "successor-casting"
    end
  elseif phase == "successor-casting" then
    local progress = game.forces.player.research_progress
    if progress < 1 / (facts.count * facts.growth) - EPS then state.lab.energy = POWER
    elseif not state.lab.disabled_by_script then
      set_lab_running(state.lab, false)
      exhausted(state.lab, facts.packs[1])
    end
    if production.tick(state.successor_casting) and state.lab.disabled_by_script then
      local version, profile = identity()
      save(state, version, profile)
    end
  else
    error("unexpected native metal fixture phase: " .. tostring(phase))
  end
end

script.on_event(defines.events.on_tick, on_tick)
