local CASE = "maintenance-worker-external"
local FIXTURE = "mir-fixture-" .. CASE
local MIR = "more-infinite-research"
local TECH = "worker-robots-storage-4"
local PARKED = "mir-worker-parked"
local LAB = "mir-maintenance-external-worker-lab"
local PREFIX = "worker-robots-storage-"
local FOLLOWERS = {"stone-wall", "steel-processing"}
local OWNER = "mir-worker-storage-default-4"
local DEBIT = "mir-worker-storage-head-4"
local HOLDERS = {"mir-worker-storage-preservation-4", "mir-worker-storage-provider-credit-4",
  "mir-worker-storage-published517-4", "mir-worker-storage-prepared-paid-4"}
local PACKS = {["automation-science-pack"]=1, ["logistic-science-pack"]=2}
local BASE_LEVELS = 3
local INITIAL_PRICE, ACTIVE_UNITS, PARKED_UNITS = 12, 7, 5
local EFFECT = 2
local ROBOT, PLATE = "logistic-robot", "iron-plate"
local SOURCE_LOAD, SUCCESSOR_LOAD = 6, 8
local cold = false

local function close(left, right)
  return math.abs(left - right) < 0.00001
end

local function equal(left, right)
  if type(left) ~= type(right) then return false end
  if type(left) == "number" then return close(left, right) end
  if type(left) ~= "table" then return left == right end
  for key, value in pairs(left) do if not equal(value, right[key]) then return false end end
  for key in pairs(right) do if left[key] == nil then return false end end
  return true
end

local function trace(label, value)
  log("[MIR_EXTERNAL_WORKER] " .. label .. " " .. helpers.table_to_json(value))
end

local function compare(label, actual, expected)
  if equal(actual, expected) then return end
  trace(label, {actual=actual, expected=expected})
  error(label .. " differs")
end

local function creator(name)
  local history = assert(prototypes.get_history("technology", name), "missing history: " .. name)
  return assert(history.created, "missing creator: " .. name)
end

local function native_row(research)
  return {
    name=research.name, level=research.level, enabled=research.enabled, researched=research.researched,
    saved=research.saved_progress or 0, price=research.research_unit_count,
  }
end

local function snapshot_force(force)
  local research = assert(force.technologies[TECH], "external worker research is missing")
  local prototype, packs, effects, prerequisites = research.prototype, {}, {}, {}
  for _, input in ipairs(research.research_unit_ingredients) do packs[input.name] = input.amount end
  for _, effect in ipairs(prototype.effects) do
    effects[#effects + 1] = {type=effect.type, modifier=effect.modifier}
  end
  for name in pairs(prototype.prerequisites) do prerequisites[#prerequisites + 1] = name end
  table.sort(prerequisites)
  local levels, followers, queue = {}, {}, {}
  for level=1,BASE_LEVELS do
    local name = PREFIX .. level
    levels[level] = native_row(force.technologies[name])
    assert(creator(name) == "base" and levels[level].researched, "Base worker prefix changed: " .. name)
  end
  for index, name in ipairs(FOLLOWERS) do followers[index] = native_row(force.technologies[name]) end
  for index, entry in ipairs(force.research_queue) do queue[index] = entry.name end
  local current = force.current_research and force.current_research.name or false
  local active = force.research_progress or 0
  return {
    row=native_row(research), creator=creator(TECH), prototype_level=prototype.level, maximum=prototype.max_level,
    formula=prototype.research_unit_count_formula, unit_energy=prototype.research_unit_energy,
    packs=packs, effects=effects, prerequisites=prerequisites, prefix=levels, followers=followers,
    bonus=force.worker_robots_storage_bonus, current=current, queue=queue, progress=active,
    active_paid=current == TECH and active * research.research_unit_count or 0,
    parked_paid=(research.saved_progress or 0) * research.research_unit_count,
  }
end

local function inspect_holders(force)
  local dormant = {}
  for _, name in ipairs({OWNER, DEBIT}) do
    local research = force.technologies[name]
    if research then
      local occurrences = 0
      for _, entry in ipairs(force.research_queue) do
        if entry.name == name then occurrences = occurrences + 1 end
      end
      local active = force.current_research and force.current_research.name == name or false
      local observed = {present=true, creator=creator(name), prototype_level=research.prototype.level,
        hidden=research.prototype.hidden, enabled=research.enabled,
        visible_when_disabled=research.visible_when_disabled, level=research.level,
        researched=research.researched, saved=research.saved_progress or 0, occurrences=occurrences,
        active=active, active_progress=active and force.research_progress or 0}
      compare("dormant worker identity " .. force.name .. "/" .. name, observed,
        {present=true, creator=MIR, prototype_level=4, hidden=true, enabled=false, visible_when_disabled=false,
          level=4, researched=false, saved=0, occurrences=0, active=false, active_progress=0})
      dormant[name] = observed
    else
      dormant[name] = {present=false}
    end
  end
  for _, name in ipairs(HOLDERS) do
    local research = force.technologies[name]
    if research then
      assert(creator(name) == MIR and research.level == research.prototype.level and not research.researched
        and not research.enabled and (research.saved_progress or 0) == 0, "invested private worker holder: " .. name)
      for _, entry in ipairs(force.research_queue) do
        assert(entry.name ~= name, "private worker holder in native queue: " .. name)
      end
    end
  end
  return dormant
end

local function snapshot()
  local player, parked = game.forces.player, assert(game.forces[PARKED])
  local holders = {player=inspect_holders(player), parked=inspect_holders(parked)}
  return {player=snapshot_force(player), parked=snapshot_force(parked)}, holders
end

local function validate_terms(frame, level)
  assert(frame.creator == FIXTURE and frame.prototype_level == 4 and frame.maximum == 4294967295,
    "external worker prototype ownership or bounds changed")
  assert(frame.row.level == level and frame.row.enabled and not frame.row.researched,
    "external worker level or research flags changed")
  assert(frame.row.price == INITIAL_PRICE * (level - BASE_LEVELS)
    and frame.formula == "12*(L-3)" and frame.unit_energy == 60, "external worker price or time changed")
  compare("external worker science", frame.packs, PACKS)
  compare("external worker effects", frame.effects, {{type="worker-robot-storage", modifier=EFFECT}})
  compare("external worker prerequisite", frame.prerequisites, {PREFIX .. BASE_LEVELS})
end

local function validate_progress(frame, current, queue, active, parked)
  assert(frame.current == current, "current research changed")
  compare("queue", frame.queue, queue)
  compare("active paid units", frame.active_paid, active)
  compare("parked paid units", frame.parked_paid, parked)
  if current ~= TECH then compare("unrelated active progress", frame.progress, 0) end
end

local function feed(lab, units)
  local inventory = assert(lab.get_inventory(defines.inventory.lab_input))
  local supplied = {}
  for name, amount in pairs(PACKS) do
    local count = units * amount
    assert(inventory.insert{name=name, count=count} == count, "lab rejected exact " .. name .. " bill")
    supplied[name] = count
  end
  lab.disabled_by_script = false
  return supplied
end

local function exhausted(lab)
  local inventory = assert(lab.get_inventory(defines.inventory.lab_input))
  for name in pairs(PACKS) do
    if inventory.get_item_count(name) ~= 0 then return false end
    if storage.engine:match("^2%.1%.") then
      local stored = lab.get_stored_durability(name)
      if stored and not close(stored.durability, 0) then return false end
    end
  end
  return true
end

local function paid(role, lab, supplied)
  assert(exhausted(lab), "unconsumed science in " .. role .. " bill")
  lab.disabled_by_script = true
  local bill = {}
  for name, count in pairs(supplied) do bill[name] = {supplied=count, consumed=count, remaining=0} end
  storage.bills[role] = bill
  trace("lab-payment", {role=role, science=bill, tick=game.tick})
end

local function grant(force, name)
  local prerequisite = assert(force.technologies[name], "fixture gate is unavailable: " .. name)
  prerequisite.enabled = true
  if not prerequisite.researched then prerequisite.researched = true end
end

local function enable_gates(force)
  -- Grant only the three Base tiers and the direct gates of the two untouched
  -- follower technologies. The worker and the followers themselves stay payable.
  for level=1,BASE_LEVELS do grant(force, PREFIX .. level) end
  for _, name in ipairs(FOLLOWERS) do
    for _, prerequisite in pairs(force.technologies[name].prerequisites) do
      assert(prerequisite.name ~= TECH and prerequisite.name ~= FOLLOWERS[1] and prerequisite.name ~= FOLLOWERS[2],
        "fixture follower prerequisites changed")
      grant(force, prerequisite.name)
    end
  end
end

local function add_queue(force)
  assert(force.add_research(TECH), "external worker research could not be queued")
  for _, name in ipairs(FOLLOWERS) do
    assert(force.add_research(name), "independent follower could not be queued: " .. name)
  end
end

local function cargo_count(entity, index, name)
  local inventory = assert(entity.get_inventory(index), "missing cargo inventory")
  local count = inventory.get_item_count{name=name, quality="normal"}
  assert(inventory.get_item_count() == count, "unexpected cargo item or quality")
  return count
end

local function create_cargo_network(force)
  local surface = storage.player_lab.surface
  assert(#surface.find_entities_filtered{area={{-16,8}, {16,16}},
    type={"roboport","logistic-container","logistic-robot","construction-robot"}} == 0,
    "fixture logistics area is already occupied")
  local tiles = {}
  for x=-16,16 do
    for y=8,16 do tiles[#tiles + 1] = {name="grass-1", position={x,y}} end
  end
  surface.set_tiles(tiles)
  local function place(name, position)
    return assert(surface.create_entity{name=name, position=position, force=force, quality="normal"},
      "fixture could not place " .. name)
  end
  local port = place("roboport", {0,12})
  local provider = place("passive-provider-chest", {-12,12})
  local requester = place("requester-chest", {12,12})
  local point = assert(requester.get_logistic_point(defines.logistic_member_index.logistic_container))
  assert(point.sections_count <= 1, "fixture requester already has logistics sections")
  local section = point.sections_count == 0 and point.add_section() or point.get_section(1)
  assert(section and section.is_manual, "fixture requester needs a manual logistics section")
  assert(port.get_inventory(defines.inventory.roboport_robot).insert{name=ROBOT, count=1, quality="normal"} == 1,
    "fixture roboport did not accept its single robot")
  return {port=port, provider=provider, requester=requester, section=section}
end

local function cargo_frame()
  local cargo = storage.cargo
  local location = cargo.location
  local identities = {}
  for key, name in pairs{port="roboport", provider="passive-provider-chest", requester="requester-chest"} do
    local entity = location[key]
    assert(entity.valid and entity.name == name and entity.force.name == "player" and entity.quality.name == "normal",
      "fixture cargo entity identity changed: " .. key)
    identities[key] = {id=entity.unit_number, position=entity.position}
  end
  local request = assert(location.section.get_slot(1), "cargo request is missing")
  assert(location.section.active and request.min == cargo.target and request.max == cargo.target
    and request.value.name == PLATE and request.value.type == "item"
    and request.value.quality == "normal" and request.value.comparator == "=", "cargo request changed")
  local provider = cargo_count(location.provider, defines.inventory.chest, PLATE)
  local requester = cargo_count(location.requester, defines.inventory.chest, PLATE)
  local docked = cargo_count(location.port, defines.inventory.roboport_robot, ROBOT)
  local network = location.port.logistic_network
  if not network then return nil end
  assert(#network.cells == 1 and network.all_logistic_robots == 1 and network.all_construction_robots == 0,
    "fixture cargo needs a one-cell network with one robot")
  local active, carried = {}, 0
  for _, robot in pairs(network.logistic_robots) do
    assert(#active == 0 and robot.name == ROBOT and robot.type == "logistic-robot" and robot.force.name == "player"
      and robot.prototype.max_payload_size == 1 and robot.quality.name == "normal", "unexpected cargo robot")
    carried = cargo_count(robot, defines.inventory.robot_cargo, PLATE)
    assert(carried == 0 or carried == cargo.count, "robot carried less than the expected full load")
    active[1] = {id=assert(robot.unit_number), position=robot.position, count=carried}
  end
  assert(docked + #active == 1 and provider + requester + carried == cargo.target, "fixture cargo count changed")
  assert(requester == cargo.start or requester == cargo.target, "partial cargo delivery")
  return {provider=provider, requester=requester, docked=docked, active=active,
    available=network.available_logistic_robots, entities=identities, request=request.min}
end

local function begin_cargo(role, observed)
  assert(storage.player_lab.disabled_by_script and storage.parked_lab.disabled_by_script,
    "freeze both labs before the physical cargo check")
  local force = game.forces.player
  local start, count = 0, SOURCE_LOAD
  local location
  if role == "source" then
    location = create_cargo_network(force)
  else
    compare("physical source before second delivery", cargo_frame(), storage.cargo.closed)
    location, start, count = storage.cargo.location, SOURCE_LOAD, SUCCESSOR_LOAD
  end
  assert(prototypes.entity[ROBOT].max_payload_size == 1 and force.worker_robots_storage_bonus == count - 1,
    "unexpected normal robot base capacity or earned force cargo bonus")
  assert(cargo_count(location.provider, defines.inventory.chest, PLATE) == 0
    and cargo_count(location.requester, defines.inventory.chest, PLATE) == start
    and cargo_count(location.port, defines.inventory.roboport_robot, ROBOT) == 1, "unexpected cargo input state")
  local target = start + count
  location.port.energy = location.port.electric_buffer_size
  assert(location.port.energy > 0, "fixture roboport could not hold setup energy")
  assert(location.provider.get_inventory(defines.inventory.chest).insert{name=PLATE, count=count, quality="normal"} == count,
    "fixture provider did not accept cargo budget")
  location.section.active = true
  location.section.set_slot(1, {value={type="item", name=PLATE, quality="normal", comparator="="}, min=target, max=target})
  local report = {role=role, setup_tick=game.tick, request=target, provider_added=count, requester_before=start,
    base_robot_payload=1, force_bonus=force.worker_robots_storage_bonus, setup_port_energy=location.port.energy}
  storage.cargo = {location=location, role=role, start=start, count=count, target=target,
    report=report, research=observed, deadline=game.tick + 7200}
  storage.phase = "cargo"
  trace("cargo-setup", report)
end

local function result(stage)
  local holders = {player=inspect_holders(game.forces.player), parked=inspect_holders(game.forces[PARKED])}
  log("[MIR5_NATIVE_FIXTURE] RESULT " .. helpers.table_to_json{
    case=CASE, stage=stage, status="passed", base=storage.engine, mir=script.active_mods[MIR] or false,
    role=storage.role, bills=storage.bills, completion_events=storage.completions,
    source=storage.source, configuration=storage.configuration, observed=storage.saved, cargo=storage.cargo_reports,
    dormant_holders=holders,
    on_load_read_only=stage == "reload",
  })
end

local function save(role, observed)
  assert(storage.player_lab.disabled_by_script and storage.parked_lab.disabled_by_script,
    "freeze both labs before saving")
  storage.saved, storage.role, storage.phase = observed, role, "saved"
  result("initial")
  assert(game.is_multiplayer(), "fixture requires the ordinary fixture server")
  game.server_save("mir5-native-complete")
end

local function check_cargo_tick()
  local cargo = storage.cargo
  assert(game.tick <= cargo.deadline, "physical robot cargo did not settle before its deadline")
  assert(storage.player_lab.disabled_by_script and storage.parked_lab.disabled_by_script,
    "the labs must stay frozen through the physical cargo check")
  compare("research during native robot delivery", snapshot(), cargo.research)
  local frame = cargo_frame()
  if not frame then return end
  local report, robot = cargo.report, frame.active[1]
  if robot and robot.count == cargo.count then
    assert(frame.provider == 0 and frame.requester == cargo.start, "loaded-flight chest balances changed")
    if not report.loaded then
      report.loaded = {tick=game.tick, frame=frame}
      trace("cargo-loaded", report.loaded)
    else
      local first = report.loaded.frame.active[1]
      assert(robot.id == first.id, "native robot changed while loaded")
      if not report.moved and not equal(robot.position, first.position) then
        report.moved = {tick=game.tick, frame=frame}
        trace("cargo-moving", report.moved)
      end
    end
  elseif frame.requester == cargo.target and frame.docked == 1 and frame.available == 1 then
    assert(not robot and frame.provider == 0 and report.moved, "delivery lacks a verified full-payload flight")
    report.delivered, cargo.closed = {tick=game.tick, frame=frame}, frame
    storage.cargo_reports[cargo.role] = report
    trace("cargo-delivered", report.delivered)
    save(cargo.role, cargo.research)
  end
end

script.on_init(function()
  assert(not script.active_mods[MIR], "create the protected paid source before adding MIR")
  storage.engine = script.active_mods.base
  storage.bills, storage.completions, storage.cargo_reports = {}, {}, {}
  local player, parked = game.forces.player, game.create_force(PARKED)
  enable_gates(player)
  enable_gates(parked)
  storage.player_lab = assert(game.surfaces[1].create_entity{name=LAB, position={0,0}, force=player})
  storage.parked_lab = assert(game.surfaces[1].create_entity{name=LAB, position={5,0}, force=parked})
  storage.baseline = snapshot()
  validate_terms(storage.baseline.player, 4)
  validate_terms(storage.baseline.parked, 4)
  assert(storage.baseline.player.bonus == BASE_LEVELS and storage.baseline.parked.bonus == BASE_LEVELS,
    "Base worker baseline must supply exactly three cargo bonus")
  storage.phase, storage.deadline = "pay-first", game.tick + 3600
  assert(player.add_research(TECH), "first external worker research could not be queued")
  storage.first_bill = feed(storage.player_lab, INITIAL_PRICE)
  add_queue(parked)
  storage.parked_bill = feed(storage.parked_lab, PARKED_UNITS)
end)

script.on_configuration_changed(function(event)
  local changes = event.mod_changes
  local change = changes[MIR]
  if not change then return end
  assert(storage.phase == "saved" and storage.role == "source" and not change.old_version
    and change.new_version == script.active_mods[MIR] and storage.engine == script.active_mods.base,
    "use the protected fixture source on the same Factorio version")
  for name in pairs(changes) do assert(name == MIR, "unexpected selection change: " .. name) end
  cold = false
  local entry, holders = snapshot()
  trace("configuration-entry", {observed=entry, dormant_holders=holders,
    tick=game.tick, startup_change=event.mod_startup_settings_changed})
  compare("configuration-entry paid frame", entry, storage.source)
  compare("configuration-entry delivered cargo", cargo_frame(), storage.cargo.closed)
  storage.configuration = {entry=entry, tick=game.tick, startup_change=event.mod_startup_settings_changed}
  storage.phase, storage.deadline = "successor-read", game.tick + 3600
end)

script.on_event(defines.events.on_research_finished, function(event)
  local name = event.research.name
  assert(name ~= OWNER and name ~= DEBIT, "dormant MIR identity completed research: " .. name)
  if name ~= TECH then return end
  local expected = storage.phase == "pay-first" and 1 or storage.phase == "successor-pay" and 2
  assert(expected and #storage.completions == expected - 1 and event.research.force.name == "player"
    and event.by_script == false, "unexpected worker completion")
  storage.completions[expected] = {force=event.research.force.name, level=event.research.level,
    by_script=event.by_script, tick=game.tick}
  storage.phase = expected == 1 and "first-settled" or "successor-finished"
end)

script.on_load(function() cold = storage.phase == "saved" end)

local function park_when_paid()
  if storage.parked_tick or not exhausted(storage.parked_lab) then return end
  local force = game.forces[PARKED]
  local frame = snapshot_force(force)
  validate_terms(frame, 4)
  validate_progress(frame, TECH, {TECH, FOLLOWERS[1], FOLLOWERS[2]}, PARKED_UNITS, 0)
  paid("parked-level-four", storage.parked_lab, storage.parked_bill)
  force.research_queue = {force.technologies[FOLLOWERS[1]], force.technologies[FOLLOWERS[2]]}
  storage.parked_tick = game.tick
end

script.on_event(defines.events.on_tick, function()
  if cold then
    compare("cold paid frame", snapshot(), storage.saved)
    compare("cold delivered cargo", cargo_frame(), storage.cargo.closed)
    assert(storage.player_lab.disabled_by_script and storage.parked_lab.disabled_by_script,
      "cold load did not retain frozen labs")
    cold = false
    result("reload")
    return
  end
  if storage.phase == "saved" then return end
  if storage.phase == "cargo" then check_cargo_tick(); return end
  assert(game.tick <= storage.deadline, "ordinary lab witness did not settle before its deadline")
  local player = game.forces.player
  if storage.role == nil then park_when_paid() end
  if storage.phase == "first-settled" then
    local frame = snapshot_force(player)
    validate_terms(frame, 5)
    validate_progress(frame, false, {}, 0, 0)
    compare("first paid cargo delta", frame.bonus, storage.baseline.player.bonus + EFFECT)
    paid("earned-level-four", storage.player_lab, storage.first_bill)
    add_queue(player)
    storage.active_bill = feed(storage.player_lab, ACTIVE_UNITS)
    storage.phase = "source-partial"
  elseif storage.phase == "source-partial" and storage.parked_tick and game.tick > storage.parked_tick
      and exhausted(storage.player_lab) then
    local frame = snapshot()
    validate_terms(frame.player, 5)
    validate_terms(frame.parked, 4)
    validate_progress(frame.player, TECH, {TECH, FOLLOWERS[1], FOLLOWERS[2]}, ACTIVE_UNITS, 0)
    validate_progress(frame.parked, FOLLOWERS[1], FOLLOWERS, 0, PARKED_UNITS)
    compare("native source parked force cargo", frame.parked.bonus, storage.baseline.parked.bonus)
    paid("active-level-five", storage.player_lab, storage.active_bill)
    storage.source = frame
    begin_cargo("source", frame)
  elseif storage.phase == "successor-read" and game.tick >= storage.configuration.tick + 4 then
    local observed, holders = snapshot()
    trace("configuration-settled", {observed=observed, dormant_holders=holders, tick=game.tick})
    compare("configuration-settled paid frame", observed, storage.source)
    compare("configuration-settled delivered cargo", cargo_frame(), storage.cargo.closed)
    storage.configuration.settled = observed
    local remaining = observed.player.row.price - ACTIVE_UNITS
    storage.finish_bill = feed(storage.player_lab, remaining)
    storage.phase = "successor-pay"
  elseif storage.phase == "successor-finished" then
    local observed = snapshot()
    validate_terms(observed.player, 6)
    validate_progress(observed.player, FOLLOWERS[1], FOLLOWERS, 0, 0)
    compare("successor parked force", observed.parked, storage.source.parked)
    compare("successor followers", observed.player.followers, storage.source.player.followers)
    compare("second paid cargo delta", observed.player.bonus, storage.source.player.bonus + EFFECT)
    paid("finish-level-five", storage.player_lab, storage.finish_bill)
    begin_cargo("successor", observed)
  end
end)
