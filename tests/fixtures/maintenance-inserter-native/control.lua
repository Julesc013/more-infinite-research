local CASE = "maintenance-inserter-native"
local MIR = "more-infinite-research"
local TECH = "inserter-capacity-bonus-8"
local FOLLOWER = "stone-wall"
local LAB = "mir-maintenance-inserter-lab"
local actor = script.active_mods["mir-fixture-maintenance-inserter-native"]
local route = assert(({
  ["0.4.0"]={"5.0.21062", "5.0.21063"},
  ["0.5.0"]={"5.0.21063", "5.0.21064"},
  ["0.6.0"]={"5.0.20063", "5.0.20064", tools=true},
})[actor], "unknown paid inserter witness")
local OLD_PRICE = 914488
local NEW_PRICE = 900
local ARMS = {
  {name="active-over-price", force="player", units=1008, park=false},
  {name="parked", force="mir-inserter-parked", units=12, park=true},
}
local cold = false

local function equal(left, right)
  if type(left) ~= type(right) then return false end
  if type(left) == "number" then return math.abs(left - right) < 0.00001 end
  if type(left) ~= "table" then return left == right end
  for key, value in pairs(left) do if not equal(value, right[key]) then return false end end
  for key in pairs(right) do if left[key] == nil then return false end end
  return true
end

local function observe(force)
  local research = force.technologies[TECH]
  local follower = force.technologies[FOLLOWER]
  local frame = {version=script.active_mods[MIR], present=research ~= nil,
    base=settings.startup["mir-cost-base-inserter-capacity-bonus"].value,
    growth=settings.startup["mir-cost-growth-inserter-capacity-bonus"].value,
    move_bonus=force.inserter_stack_size_bonus, bulk_bonus=force.bulk_inserter_capacity_bonus,
    progress=force.research_progress, current=force.current_research and force.current_research.name or false,
    queue={}, packs={}, effects={}, follower_level=follower.level,
    follower_researched=follower.researched, follower_parked=follower.saved_progress}
  for index, entry in ipairs(force.research_queue) do frame.queue[index] = entry.name end
  if not research then return frame end
  frame.count, frame.formula = research.research_unit_count, research.prototype.research_unit_count_formula
  frame.level, frame.enabled, frame.researched = research.level, research.enabled, research.researched
  frame.parked = research.saved_progress
  for _, item in ipairs(research.research_unit_ingredients) do frame.packs[item.name] = item.amount end
  for _, effect in ipairs(research.prototype.effects) do frame.effects[effect.type] = effect.modifier end
  frame.active_paid = frame.current == TECH and frame.progress * frame.count or 0
  frame.parked_paid = (frame.parked or 0) * frame.count
  frame.paid = frame.current == TECH and frame.active_paid or frame.parked_paid
  return frame
end

local function snapshot()
  local out = {}
  for _, arm in ipairs(ARMS) do out[arm.name] = observe(game.forces[arm.force]) end
  return out
end

local function trace(stage, evidence)
  log("[MIR_INSERTER_PAYMENT] " .. stage .. " " .. helpers.table_to_json(evidence))
end

local function write_result(stage)
  log("[MIR5_NATIVE_FIXTURE] RESULT " .. helpers.table_to_json{case=CASE, stage=stage, status="passed", actor=actor,
    initial_terms=storage.initial_terms, lab_payments=storage.lab_payments, source_paid=storage.source_paid,
    configuration=storage.configuration, completion_events=storage.completion_events,
    accounting=storage.accounting, observed=storage.observed, on_load_read_only=stage == "reload"})
end

local function save_frame(frame)
  storage.observed, storage.phase = frame, "saved"
  write_result("initial")
  game.server_save("mir5-native-complete")
end

local function inventory(lab)
  return assert(lab.get_inventory(defines.inventory.lab_input))
end

local function bill(arm, row)
  local input = inventory(row.lab)
  for pack, amount in pairs(row.packs) do
    local left = arm.units * amount - (row.supplied[pack] or 0)
    if left > 0 and input.get_item_count(pack) < 32 then
      local inserted = input.insert{name=pack,count=math.min(64, left)}
      assert(inserted > 0, "lab refused input " .. arm.name .. "/" .. pack)
      row.supplied[pack] = (row.supplied[pack] or 0) + inserted
    end
  end
end

local function payment(arm, row)
  local input = inventory(row.lab)
  local paid, failed = {}, false
  for pack, amount in pairs(row.packs) do
    local issued, expected = row.supplied[pack] or 0, arm.units * amount
    -- The entire bill was supplied. On 2.0 even a partly used tool would
    -- still occupy a stack, so the inventory must be empty for this pack.
    local count = input.get_item_count(pack)
    local stored, capacity
    if route.tools then
      assert(prototypes.item[pack].type == "tool" and count == 0, "unspent science tool: "..pack)
      capacity = 1
    else
      stored = row.lab.get_stored_durability(pack)
      capacity = assert(prototypes.item[pack].science_capacity)
    end
    local durability = stored and stored.durability or 0
    local remaining_without_internal = count + durability / capacity
    local remaining_with_internal = stored and count > 0 and remaining_without_internal - 1 or remaining_without_internal
    local left = equal(remaining_without_internal, 0) and remaining_without_internal or remaining_with_internal
    paid[pack] = {issued=issued, expected=expected, consumed=issued-left, remaining=left,
      inventory_count=count, stored_present=stored ~= nil, stored_durability=durability, capacity=capacity}
    if issued ~= expected or not equal(left, 0) then failed = true end
  end
  trace("lab-payment", {arm=arm.name, payments=paid})
  assert(not failed, "inserter lab did not use its exact native bill: " .. arm.name)
  return paid
end

local function check_source(arm, frame, parked)
  assert(frame.present and frame.level == 8 and frame.enabled and not frame.researched and frame.count == OLD_PRICE, arm.name)
  assert(frame.effects["inserter-stack-size-bonus"] == 2 and frame.effects["bulk-inserter-capacity-bonus"] == 4, arm.name)
  local current, queue = parked and FOLLOWER or TECH, parked and {FOLLOWER} or {TECH,FOLLOWER}
  assert(frame.current == current and equal(frame.queue, queue), "native source queue differs: " .. arm.name)
  assert(equal(frame.active_paid, parked and 0 or arm.units) and equal(frame.parked_paid, parked and arm.units or 0),
    "the native source did not retain the paid amount in its selected slot: " .. arm.name)
end

local function source_tick()
  local ready = true
  for _, arm in ipairs(ARMS) do
    local row, force = storage.arms[arm.name], game.forces[arm.force]
    if row.phase == "paying" then
      local research = force.technologies[TECH]
      local paid = force.research_progress * research.research_unit_count
      if not equal(paid, arm.units) and game.tick < storage.deadline then
        bill(arm, row)
      else
        local frame = observe(force)
        trace("source-active", {arm=arm.name, frame=frame, issued=row.supplied, tick=game.tick})
        check_source(arm, frame, false)
        storage.lab_payments[arm.name] = payment(arm, row)
        row.lab.disabled_by_script = true
        if arm.park then
          -- Let the engine park real work through its ordinary queue setter.
          force.research_queue = {force.technologies[FOLLOWER]}
          row.phase, row.park_tick = "parking", game.tick
        else row.phase = "ready" end
      end
    elseif row.phase == "parking" and game.tick > row.park_tick then
      local parked = observe(force)
      trace("source-parked", {arm=arm.name, frame=parked, tick=game.tick})
      check_source(arm, parked, true)
      row.phase = "ready"
    end
    ready = ready and row.phase == "ready"
  end
  if ready then
    local frame = snapshot()
    storage.source_paid = frame
    save_frame(frame)
  end
end

local function score(arm, source, after)
  local failures = {}
  local function require(condition, field)
    if not condition then failures[#failures + 1] = field end
  end
  if not after.present then return {passed=false, failures={"technology unavailable"}, paid_before=source.paid} end
  local retained_terms = after.base == source.base and equal(after.growth, source.growth)
  local changed_terms = after.base == 0 and after.growth == 0
  local price = retained_terms and OLD_PRICE or NEW_PRICE
  local completed = after.level - source.level
  local maximum = math.floor(source.paid / price)
  local accounted_cost = completed == 1 and price or 0
  local amount = after.paid + accounted_cost
  require(retained_terms or changed_terms, "settings pair")
  require(retained_terms == false or equal(after.formula, source.formula), "retained formula")
  if completed == 0 then require(after.count == price, "level-eight native price")
  elseif completed == 1 and changed_terms then require(after.count == 1350, "level-nine native price") end
  require(completed >= 0 and completed <= maximum and completed <= 1, "earned level count")
  require(equal(after.move_bonus, source.move_bonus + completed * 2), "inserter bonus")
  require(equal(after.bulk_bonus, source.bulk_bonus + completed * 4), "bulk bonus")
  require(after.enabled == source.enabled and not after.researched, "research flags")
  require(equal(after.packs, source.packs) and equal(after.effects, source.effects), "science and effect vectors")
  require(after.follower_level == source.follower_level and after.follower_researched == source.follower_researched
    and equal(after.follower_parked, source.follower_parked), "unrelated research")
  if completed == 0 then
    require(after.current == source.current and equal(after.queue, source.queue), "queue preservation")
    if arm.park then
      require(equal(after.parked_paid, source.parked_paid) and after.active_paid == 0, "parked paid work")
    else
      require(equal(after.active_paid, source.active_paid) and after.parked_paid == 0, "active paid work")
    end
  else
    require(after.current == FOLLOWER and equal(after.queue, {FOLLOWER}), "queue after justified completion")
  end
  if after.current == FOLLOWER then require(equal(after.progress, 0), "unrelated active progress") end
  require(equal(amount, source.paid), "total earned and unfinished payment")
  return {passed=#failures == 0, failures=failures, old_price=source.count, level_eight_price=price,
    retained_price_settings=retained_terms, native_completed=completed, paid_before=source.paid,
    paid_after=amount, active_after=after.active_paid, parked_after=after.parked_paid, difference=amount-source.paid}
end

script.on_init(function()
  assert(script.active_mods[MIR] == route[1], "seed the paid witness on " .. route[1])
  storage.arms, storage.lab_payments, storage.completion_events = {}, {}, {}
  for index, arm in ipairs(ARMS) do
    local force = game.forces[arm.force] or game.create_force(arm.force)
    for _, name in ipairs({TECH, FOLLOWER}) do
      for _, prerequisite in pairs(force.technologies[name].prerequisites) do
        prerequisite.enabled, prerequisite.researched = true, true
      end
    end
    local lab = assert(game.surfaces[1].create_entity{name=LAB,position={index*5,0},force=force})
    storage.arms[arm.name] = {lab=lab, packs=observe(force).packs, supplied={}, phase="paying"}
  end
  storage.initial_terms, storage.phase = snapshot(), "source-pay"
  for _, arm in ipairs(ARMS) do
    local force = game.forces[arm.force]
    bill(arm, storage.arms[arm.name])
    assert(force.add_research(TECH) and force.add_research(FOLLOWER))
  end
  storage.deadline = game.tick + 10800
end)

script.on_configuration_changed(function(event)
  local change = event.mod_changes[MIR]
  if not change then return end
  cold = false
  local prior, entry = storage.source_paid, snapshot()
  trace("configuration-entry", {source=prior, actual=entry, mods=event.mod_changes,
    startup_change=event.mod_startup_settings_changed, tick=game.tick})
  assert(storage.phase == "saved" and prior and change.old_version == route[1]
    and change.new_version == route[2], "the protected paid source is required")
  storage.configuration = {entry=entry, startup_change=event.mod_startup_settings_changed, tick=game.tick}
  storage.phase = "successor"
end)

script.on_event(defines.events.on_research_finished, function(event)
  if event.research.name == TECH and storage.completion_events then
    local observation = {force=event.research.force.name, level=event.research.level,
      by_script=event.by_script, tick=game.tick}
    trace("native-completion", observation)
    storage.completion_events[#storage.completion_events + 1] = observation
  end
end)

script.on_load(function() cold = storage.phase == "saved" end)

script.on_event(defines.events.on_tick, function()
  if cold then
    local actual = snapshot()
    if not equal(actual, storage.observed) then
      trace("cold-difference", {expected=storage.observed, actual=actual})
      error("saved inserter research changed on cold load")
    end
    write_result("reload")
    cold = false
  elseif storage.phase == "source-pay" then
    source_tick()
  elseif storage.phase == "successor" and game.tick >= storage.configuration.tick + 4 then
    local after, accounting, passed = snapshot(), {}, true
    for _, arm in ipairs(ARMS) do
      accounting[arm.name] = score(arm, storage.source_paid[arm.name], after[arm.name])
      passed = passed and accounting[arm.name].passed
      if actor ~= "0.4.0" then
        local entry = score(arm, storage.source_paid[arm.name], storage.configuration.entry[arm.name])
        assert(entry.passed and entry.retained_price_settings and accounting[arm.name].retained_price_settings,
          "payment or settings changed at configuration entry: " .. arm.name)
      end
    end
    trace("configuration-settled", {source=storage.source_paid, entry=storage.configuration.entry,
      actual=after, accounting=accounting, completion_events=storage.completion_events, tick=game.tick})
    assert(passed, "inserter migration changed a verified paid-work invariant; see configuration-settled observation")
    storage.accounting = accounting
    save_frame(after)
  end
end)
