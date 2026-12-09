-- Disposable physical witness. Only the supply tank is initially filled;
-- water must cross a native pump and connected pipeline to reach the recipe.
local KEY = "mir5_pipeline_extent_native"
local PREFIX = "mir5-pipeline-"
local CASE = "pipeline-extent-native"
local MODE = settings.startup["mir-fixture-pipeline-extent-case"].value
local F200 = string.sub(script.active_mods.base, 1, 4) == "2.0."
local LIMIT = MODE == "experimental" and 18 or 12
local CONSUMER_LIMIT = MODE == "experimental" and 36 or 24
local OVEREXTENDED = defines.entity_status.pipeline_overextended
local loaded, reported = false, false

local function check(value, label)
  assert(value, "[MIR5 pipeline native] " .. label)
  return value
end

-- The native 2.0 LuaFluidBox API became entity fluid-storage methods in 2.1.
local function segment(entity)
  if F200 then
    return entity.fluidbox.get_fluid_segment_id(1), entity.fluidbox.get_fluid_segment_extent_bounding_box(1)
  end
  if entity.has_fluid_segment(1) then
    return entity.get_fluid_segment_id(1), entity.get_fluid_segment_extent_bounding_box(1)
  end
end
local function connected(entity, peer)
  local connections
  if F200 then connections = entity.fluidbox.get_pipe_connections(1)
  else connections = entity.get_fluid_box_pipe_connections(1) end
  for _, connection in pairs(connections or {}) do
    local target = connection.target
    if F200 and target then target = target.owner end
    if target == peer then return true end
  end
  return false
end
local function span(box)
  check(box, "native pipeline extent bounding box absent")
  local first, last = box.left_top, box.right_bottom
  return math.max(last.x - first.x, last.y - first.y)
end
local function output(machine)
  return check(machine.get_inventory(defines.inventory.crafter_output), "consumer output inventory absent")
    .get_item_count("iron-gear-wheel")
end
local function place(surface, suffix, x, y, force)
  local entity = surface.create_entity{name=PREFIX .. suffix, position={x, y},
    direction=suffix == "pump" and defines.direction.south or defines.direction.north,
    force=force, snap_to_grid=true}
  return check(entity and entity.valid and entity, "could not place " .. suffix)
end
local function clear(surface, x)
  -- Small generated rectangles of a new fixture world, not a protected save.
  local tiles = {}
  for tx = x-4, x+7 do
    for ty = -6, 29 do tiles[#tiles+1] = {name="grass-1", position={tx, ty}} end
  end
  surface.set_tiles(tiles, true)
  for _, entity in pairs(surface.find_entities_filtered{area={{x-4,-6},{x+8,30}},
      type={"tree", "simple-entity", "cliff", "resource"}}) do entity.destroy() end
end
local function make_network(surface, force, label, x, length)
  clear(surface, x)
  local supply = place(surface, "supply", x-0.5, -3.5, force)
  local pump = place(surface, "pump", x+0.5, -1, force)
  local pipes = {}
  for i=1,length do pipes[i] = place(surface, "pipe", x+0.5, i-0.5, force) end
  local middle = math.floor(length / 2)
  local limiter = place(surface, "limiter", x+2.5, middle+0.5, force)
  local machine = place(surface, "consumer", x+1.5, length+1.5, force)
  machine.set_recipe(PREFIX .. "water-craft")
  local recipe = machine.get_recipe()
  check(recipe and recipe.name == PREFIX .. "water-craft", "could not select native fluid recipe")
  check(output(machine) == 0 and machine.get_fluid_count("water") == 0, "consumer is not empty")
  local inserted = supply.insert_fluid{name="water", amount=5000}
  check(inserted == 5000, label .. " initial native water fill differed")
  return {label=label, pipes=pipes, supply=supply, pump=pump, limiter=limiter,
    machine=machine, length=length, middle=middle, inserted=inserted}
end

local function observe(network, with_limiter)
  local first, last = network.pipes[1], network.pipes[network.length]
  local first_id, bounds = segment(first)
  local last_id = segment(last)
  local source_id = segment(network.supply)
  check(first_id and last_id and source_id and first_id == last_id and source_id ~= first_id,
    network.label .. " native segment identities differ")
  -- Check actual settled native connections, not inferred placement geometry.
  check(connected(network.supply, network.pump) and connected(first, network.pump)
    and connected(last, network.machine), network.label .. " endpoints disconnected")
  for i=2,network.length do
    local id = segment(network.pipes[i])
    check(id == first_id and connected(network.pipes[i-1], network.pipes[i]), network.label .. " pipe chain changed")
  end
  local limiter_status, limiter_id
  if with_limiter then
    check(network.limiter and network.limiter.valid and connected(network.pipes[network.middle], network.limiter),
      network.label .. " limiting tank disconnected")
    limiter_id = segment(network.limiter)
    check(limiter_id == first_id, network.label .. " limiting tank is not in measured segment")
    limiter_status = network.limiter.status
  else
    check(not network.limiter or not network.limiter.valid, network.label .. " limiting tank still present")
  end
  return {length=network.length, extent=span(bounds), bounds=bounds, segment=first_id,
    source_segment=source_id, limiter_segment=limiter_id, consumer_segment=segment(network.machine),
    status=first.status, endpoint_status=last.status, limiter_status=limiter_status,
    overextended=first.status == OVEREXTENDED and last.status == OVEREXTENDED,
    water_at_supply=network.supply.get_fluid_count("water"),
    water_at_consumer=network.machine.get_fluid_count("water"), gears=output(network.machine)}
end
local function require_activity(row, blocked, label, with_limiter)
  if blocked then
    check(row.overextended and (not with_limiter or row.limiter_status == OVEREXTENDED), label .. " not natively overextended")
    check(row.gears == 0 and row.water_at_consumer == 0 and row.water_at_supply > 0,
      label .. " blocked network leaked or lacked water")
  else
    check(row.status ~= OVEREXTENDED and row.endpoint_status ~= OVEREXTENDED
      and (not with_limiter or row.limiter_status ~= OVEREXTENDED), label .. " unexpectedly overextended")
    check(row.gears > 0, label .. " no actual water-consuming product")
  end
end

local function marker(stage, state)
  log("[MIR5_NATIVE_FIXTURE] RESULT " .. helpers.table_to_json({case=CASE, stage=stage,
    status="passed", mode=MODE, engine=script.active_mods.base, mir=script.active_mods["more-infinite-research"],
    multiplier=settings.startup["mir-pipeline-extent-multiplier"].value,
    limiter_extent=LIMIT, consumer_extent=CONSUMER_LIMIT,
    overextended_status=OVEREXTENDED, observations=state.observations,
    completed_tick=state.completed_tick, on_load_read_only=stage=="reload"}))
end

script.on_init(function()
  local surface, force = game.surfaces[1], game.forces.player
  surface.request_to_generate_chunks({0,0}, 3)
  surface.force_generate_chunk_requests()
  if MODE == "zero" then
    -- Successful init validates the native prototypes; isolated placement only,
    -- without water, a connected network, or a physical assertion about zero.
    clear(surface, 0)
    local inherited = place(surface, "pipe", 0.5, 0.5, force)
    local explicit = place(surface, "zero", 4.5, 0.5, force)
    check(inherited.valid and explicit.valid, "zero prototypes not natively valid")
    log("[MIR5_PIPELINE_EXTENT_VALIDITY] RESULT " .. helpers.table_to_json({stage="init", status="passed",
      mode=MODE, engine=script.active_mods.base, mir=script.active_mods["more-infinite-research"],
      multiplier=settings.startup["mir-pipeline-extent-multiplier"].value,
      explicit_zero=true, inherited_zero=true, physical_semantics=false}))
    return
  end
  check(MODE == "default" or MODE == "experimental", "unknown fixture arm")
  storage[KEY] = {phase="initial", deadline=game.tick+600, networks={
    make_network(surface, force, "short", -32, 5),
    make_network(surface, force, "medium", 0, 14),
    make_network(surface, force, "long", 32, 20)
  }, observations={}}
  game.speed = 16
end)

script.on_load(function()
  loaded = storage[KEY] and storage[KEY].phase == "complete" or false
  reported = false
end)

script.on_event(defines.events.on_tick, function()
  if MODE == "zero" then return end
  local state = check(storage[KEY], "missing fixture state")
  if state.phase == "complete" then
    if loaded and not reported then
      for _, network in ipairs(state.networks) do
        local row = observe(network, network.label == "short")
        local saved = state.observations[network.label].final
        check(row.extent == saved.extent and row.gears == saved.gears and not row.overextended,
          network.label .. " cold pipeline or physical output changed")
        check(not network.machine.active and not network.pump.active, "cold witness was not frozen")
      end
      marker("reload", state)
      reported = true
    end
    return
  end
  if game.tick < state.deadline then return end
  if state.phase == "initial" then
    for _, network in ipairs(state.networks) do
      local row = observe(network, true)
      local label = network.label
      if label == "short" then check(row.extent < 12, "short geometry not below both limits")
      elseif label == "medium" then check(row.extent > 12 and row.extent < 18, "medium geometry not between limits")
      else check(row.extent > 18 and row.extent < 24, "long geometry not above both tank limits and below consumer limits") end
      local blocked = label == "long" or label == "medium" and MODE == "default"
      require_activity(row, blocked, label, true)
      state.observations[label] = {initial=row, blocked=blocked}
      if label ~= "short" then
        -- No pipe or machine is replaced. Removing just the lower-limit side
        -- tank tests recovery of that same connected water-production chain.
        check(network.limiter.destroy(), label .. " could not remove limiting tank")
        network.limiter = nil
      end
    end
    state.phase, state.deadline = "recover", game.tick+600
    return
  end
  check(state.phase == "recover", "unknown fixture phase")
  for _, network in ipairs(state.networks) do
    local row = observe(network, network.label == "short")
    local record = state.observations[network.label]
    check(row.extent < CONSUMER_LIMIT, network.label .. " recovered extent exceeds remaining consumer limit")
    require_activity(row, false, network.label, network.label == "short")
    if record.blocked then check(row.gears > record.initial.gears, network.label .. " blocked consumer did not recover") end
    record.final = row
    -- Stop the already observed actor so the one-tick cold checks cannot
    -- accidentally credit additional products as part of the saved result.
    if F200 then
      network.machine.active, network.pump.active = false, false
    else
      -- Factorio 2.1 exposes active as read-only. Only the disposable
      -- fixture actor is disabled; retain the observed segment and output.
      network.machine.disabled_by_script, network.pump.disabled_by_script = true, true
    end
    check(not network.machine.active and not network.pump.active, network.label .. " fixture actors not frozen")
  end
  state.phase, state.completed_tick = "complete", game.tick
  marker("initial", state)
  game.server_save("mir5-native-complete")
end)
