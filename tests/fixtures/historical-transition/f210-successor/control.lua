local target = require("target")
local KEY = "mir5_historical_transition"
local PACKS, DEADLINE = 32, 18000
local loaded, reported = false, false

local function fail(message) error("[mir5-landmark-f110-f210] " .. message) end
local function close(actual, expected) return type(actual) == "number" and math.abs(actual - expected) < 0.0000001 end
local function store()
  local current = rawget(_G, "storage") or rawget(_G, "global")
  if type(current) ~= "table" then fail("runtime state store is absent") end
  return current
end
local function technology(force, name)
  local value = force and force.technologies[name]
  if not value or value.valid == false then fail("missing technology " .. tostring(name)) end
  return value
end
local function current_name(force)
  local value = force.current_research
  return value and value.name or nil
end
local function queue_names(force)
  local out = {}
  for _, value in ipairs(force.research_queue or {}) do out[#out + 1] = value.name end
  return out
end
local function same_names(actual, expected)
  if #actual ~= #expected then return false end
  for index, value in ipairs(expected) do if actual[index] ~= value then return false end end
  return true
end
local function source_settings()
  for name, expected in pairs(target.source_settings) do
    local value = settings and settings.startup and settings.startup[name]
    if not value or value.value ~= expected then fail("stored source setting differs: " .. name) end
  end
end
local function foreign_progress()
  local force = game.forces[target.foreign_force_name]
  local direct = technology(force, target.direct)
  if direct.enabled ~= false or direct.researched or not close(direct.saved_progress, target.foreign_saved_progress) then
    fail("carried foreign saved progress differs")
  end
  return direct.saved_progress
end
local function capture_pre_write(state)
  -- No research, queue, lab or force state is assigned before this capture.
  source_settings()
  local force, direct = game.forces.player, technology(game.forces.player, target.direct)
  local queue = queue_names(force)
  if state.origin ~= "published" or state.phase ~= "published-ready" or state.source_direct_finished ~= 1
      or direct.level ~= target.source_level or direct.researched
      or direct.research_unit_count ~= target.source_next_price
      or not close(force.manual_mining_speed_modifier, state.before_mining + target.direct_effect)
      or current_name(force) ~= target.direct or not close(force.research_progress, target.source_progress)
      or not same_names(queue, {target.direct, target.queue_probe}) then
    fail("protected F110 source state differs before F210 writes")
  end
  local foreign = foreign_progress()
  state.pre_write = {
    source_level = direct.level, source_next_price = direct.research_unit_count,
    source_mining_bonus = force.manual_mining_speed_modifier, source_current = current_name(force),
    source_progress = force.research_progress, source_queue = queue, foreign_progress = foreign,
  }
end
local function create_successor_lab(state)
  local force, surface = game.forces.player, game.surfaces[1]
  local position = force.get_spawn_position(surface)
  local lab = surface.create_entity{name = "lab", position = {x = position.x + 4, y = position.y}, force = force}
  if not lab or lab.valid == false then fail("could not create F210 successor lab") end
  local inventory = lab.get_inventory(defines.inventory.lab_input)
  if not inventory then fail("F210 successor lab input is absent") end
  local initial = {}
  for _, name in ipairs(target.direct_science) do
    if inventory.insert{name = name, count = PACKS} ~= PACKS then fail("F210 successor lab rejected " .. name) end
    initial[name] = inventory.get_item_count(name)
  end
  lab.disabled_by_script, lab.energy = false, 100000000
  if lab.disabled_by_script ~= false then fail("F210 successor lab did not enable") end
  state.successor_lab, state.successor_lab_initial = lab, initial
  -- The protected 0.1.1 source already owns state.saved. Only after the
  -- complete pre-write readback may this successor initialize its own save
  -- latch, so it cannot skip its ordinary F210 completion save.
  state.successor_direct_finished, state.f210_successor_saved = 0, false
  state.phase, state.deadline = "f210-successor-lab", game.tick + DEADLINE
end
local function expected_successor_science()
  return PACKS - target.source_next_price * (1 - target.source_progress)
end
local function assert_complete(state)
  local force, direct = game.forces.player, technology(game.forces.player, target.direct)
  local queue = queue_names(force)
  if state.successor_direct_finished ~= 1 or direct.level ~= target.source_level + 1 or direct.researched
      or not close(force.manual_mining_speed_modifier, state.before_mining + 2 * target.direct_effect)
      or current_name(force) ~= target.queue_probe or not same_names(queue, {target.queue_probe}) then
    fail("F210 ordinary successor completion or carried queue differs")
  end
  if not state.successor_lab or state.successor_lab.valid == false
      or state.successor_lab.disabled_by_script ~= true or state.successor_lab.energy ~= 0 then
    fail("F210 successor lab did not freeze with modern API")
  end
  local expected_remaining = expected_successor_science()
  state.successor_science = {}
  for _, name in ipairs(target.direct_science) do
    local inventory = state.successor_lab.get_inventory(defines.inventory.lab_input)
    local stored, prototype = state.successor_lab.get_stored_durability(name), prototypes.item[name]
    local count = inventory.get_item_count(name)
    if not prototype or prototype.type ~= "item" or prototype.science_capacity ~= 1
        or type(stored) ~= "table" or type(stored.durability) ~= "number" then
      fail("F210 ordinary successor science durability differs: " .. name)
    end
    -- Factorio's physical input stack convention is observed, not guessed:
    -- some APIs count the partially durable item and some do not. Both exact
    -- forms must still retain the same 22.72 pack-equivalents after 9.28 of
    -- the sixteen carried units were paid by this ordinary lab.
    local exclusive, inclusive = count + stored.durability, count - 1 + stored.durability
    local representation = close(exclusive, expected_remaining) and "count-excludes-stored" or
      (close(inclusive, expected_remaining) and "count-includes-stored" or nil)
    if not representation then fail("F210 ordinary successor science payment differs: " .. name) end
    state.successor_science[name] = {count=count, durability=stored.durability,
      equivalents=expected_remaining, representation=representation}
  end
  foreign_progress()
end
local function marker(stage, state)
  local pre = state.pre_write
  log("[MIR5_NATIVE_FIXTURE] RESULT {"
    .. "\"case\":\"landmark-mir1-f110-f210-successor\","
    .. "\"stage\":\"" .. stage .. "\",\"status\":\"passed\","
    .. "\"source_readback_before_successor_lab\":true,"
    .. "\"source_settings_origin\":\"verified-f110-mod-settings\","
    .. "\"source_base_cost\":8,\"source_growth\":2,\"source_time\":1,"
    .. "\"source_level\":" .. tostring(pre.source_level) .. ",\"source_level_price\":" .. tostring(pre.source_next_price) .. ","
    .. "\"source_mining_bonus\":" .. tostring(pre.source_mining_bonus) .. ",\"source_current_research\":\"" .. pre.source_current .. "\","
    .. "\"source_research_progress\":" .. tostring(pre.source_progress) .. ","
    .. "\"source_research_queue\":[\"" .. table.concat(pre.source_queue, "\",\"") .. "\"],"
    .. "\"source_foreign_saved_progress\":" .. tostring(pre.foreign_progress) .. ","
    .. "\"successor_direct_lab_completions\":" .. tostring(state.successor_direct_finished) .. ","
    .. "\"successor_mining_bonus\":" .. tostring(game.forces.player.manual_mining_speed_modifier) .. ","
    .. "\"successor_current_research\":\"" .. tostring(current_name(game.forces.player)) .. "\","
    .. "\"successor_research_queue\":[\"" .. table.concat(queue_names(game.forces.player), "\",\"") .. "\"],"
    .. "\"successor_lab_disabled_by_script\":" .. tostring(state.successor_lab.disabled_by_script == true) .. ","
    .. "\"successor_science_remaining_count\":" .. tostring(state.successor_science[target.direct_science[1]].count) .. ","
    .. "\"successor_science_stored_durability\":" .. tostring(state.successor_science[target.direct_science[1]].durability) .. ","
    .. "\"successor_science_remaining_equivalents\":" .. tostring(state.successor_science[target.direct_science[1]].equivalents) .. ","
    .. "\"successor_science_representation\":\"" .. state.successor_science[target.direct_science[1]].representation .. "\","
    .. "\"foreign_saved_progress\":" .. tostring(foreign_progress()) .. ","
    .. "\"two_cold_reload_witness\":" .. tostring(stage == "reload") .. ","
    .. "\"on_load_read_only\":" .. tostring(stage == "reload") .. "}")
end

script.on_init(function() fail("F210 successor fixture requires the protected F110 input save") end)
script.on_configuration_changed(function()
  loaded, reported = false, false
  local state = store()[KEY]
  if state and state.phase == "f210-successor-complete" then
    assert_complete(state)
  else
    if type(state) ~= "table" then fail("protected F110 source state is absent") end
    capture_pre_write(state)
    create_successor_lab(state)
  end
end)
script.on_event(defines.events.on_research_finished, function(event)
  local state = store()[KEY]
  if not state or state.phase ~= "f210-successor-lab" or not event.research
      or event.research.force ~= game.forces.player or event.research.name ~= target.direct then return end
  state.successor_direct_finished = state.successor_direct_finished + 1
  if state.successor_direct_finished ~= 1 then fail("F210 successor direct completed more than once") end
  state.successor_lab.disabled_by_script, state.successor_lab.energy = true, 0
  -- The native research queue has not necessarily advanced at this event.
  -- Settle on the next tick before observing the carried braking entry.
  state.phase = "f210-successor-settling"
end)
script.on_load(function()
  local state = store()[KEY]
  loaded = state and state.phase == "f210-successor-complete" and true or false
  reported = false
end)
script.on_event(defines.events.on_tick, function()
  local state = store()[KEY]
  if not state then fail("F210 successor state is absent") end
  if state.phase == "f210-successor-lab" then
    if game.tick > state.deadline then fail("F210 ordinary successor lab missed its deadline") end
    if state.successor_lab and state.successor_lab.valid then state.successor_lab.energy = 100000000 end
    return
  end
  if state.phase == "f210-successor-settling" then
    assert_complete(state)
    state.phase = "f210-successor-complete"
  end
  if state.phase ~= "f210-successor-complete" then fail("F210 successor phase differs") end
  assert_complete(state)
  if not state.f210_successor_saved then
    state.f210_successor_saved = true
    marker("initial", state)
    game.server_save("mir5-native-complete")
  elseif loaded and not reported then
    marker("reload", state)
    reported = true
  end
end)
