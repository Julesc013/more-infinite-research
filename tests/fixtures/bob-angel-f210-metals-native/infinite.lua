-- Upgrade the authenticated full-profile 5.0.66 save at Tin and Zinc 3.
-- Unmodified labs and production machines pay the published default prices.
local facts = require("facts")
local production = require("production")
local loaded = false
local utility = "utility-science-pack"
local price = {[4]=1600, [5]=1800, [6]=2000}
local tin, zinc = facts.metals[1], facts.metals[2]
local function near(a, b)
  return type(a) == "number" and math.abs(a - b) < 0.000001
end

local function packs(metal)
  local names = {"automation-science-pack"}
  if metal == zinc then names[2] = "logistic-science-pack" end
  names[#names + 1] = utility
  return names
end

local function stage(force, metal, level)
  local early = assert(force.technologies[metal.id])
  assert(early.researched and early.level == 3 and early.prototype.max_level == 3, metal.id)
  local value = assert(force.technologies[metal.late], metal.late)
  local prototype = value.prototype
  local owner = prototypes.get_history("technology", value.name)
  assert(owner.created == "more-infinite-research" and prototype.level == 4
    and prototype.max_level == 4294967295 and value.enabled and not prototype.hidden
    and not value.researched and value.level == level, "unexpected infinite stage " .. value.name)
  local api = assert(remote.call("more-infinite-research.api.v1", "get_research", force.index, value.name))
  assert(api.name == value.name and api.level == level and api.enabled and not api.researched
    and api.max_level == 4294967295, "wrong API stage")
  assert(value.research_unit_count == price[level] and value.research_unit_energy == 1800, "price or time")
  local expected = {}
  for _, name in ipairs(packs(metal)) do expected[name] = true end
  for _, entry in ipairs(value.research_unit_ingredients) do
    assert(entry.amount == 1 and expected[entry.name], "wrong pack " .. entry.name)
    expected[entry.name] = nil
  end
  assert(not next(expected), "incomplete pack vector")
  for _, name in ipairs({metal.id, metal.smelting, metal.casting, utility}) do
    assert(value.prerequisites[name], "missing prerequisite " .. name)
  end
  assert(#prototype.effects == 2)
  for _, route in ipairs(metal.routes) do
    local found = 0
    for _, effect in ipairs(prototype.effects) do
      if effect.type == "change-recipe-productivity" and effect.recipe == route.recipe
          and near(effect.change, .02) then found = found + 1 end
    end
    assert(found == 1)
    production.route(force, route, (level - 1) * .02)
  end
  return value
end

local function empty(lab, name)
  local residual = lab.get_stored_durability(name)
  return lab.get_inventory(defines.inventory.lab_input).get_item_count(name) == 0
    and (not residual or near(residual.durability, 0))
end

local function stop(labs)
  for _, lab in ipairs(labs) do lab.disabled_by_script, lab.energy = true, 0 end
end

local function check_bill(s)
  for _, lab in ipairs(s.labs) do
    for _, name in ipairs(packs(zinc)) do assert(empty(lab, name), "lab residue " .. name) end
  end
end

local function pay(s)
  local force = game.forces.player
  local metal = facts.metals[s.index]
  local value = stage(force, metal, s.level)
  assert(not force.current_research and force.add_research(value), "could not queue " .. metal.late)
  assert(force.current_research == value and force.research_progress == 0)
  local partial = s.level == 6
  local active = partial and 1 or #s.labs
  local units = partial and 1 or price[s.level] / active
  for index=1,active do
    local lab = s.labs[index]
    for _, name in ipairs(packs(metal)) do
      assert(lab.get_inventory(defines.inventory.lab_input).insert{name=name, count=units} == units)
    end
    lab.disabled_by_script = false
  end
  s.phase, s.active = partial and "partial" or "pay", active
end

local function begin(s)
  assert(script.active_mods["more-infinite-research"] == "5.0.21067")
  local force = game.forces.player
  assert(#s.upstream == 73 and s.trigger_count == 8 and #s.payments == 6 and #s.labs == 100)
  assert(#force.research_queue == 0)
  for _, metal in ipairs(facts.metals) do
    assert(settings.startup["ips-max-level-" .. metal.family].value == 0)
    stage(force, metal, 4)
  end
  -- The protected predecessor earned the casting prerequisites. Only this
  -- additional science unlock is furnished for the continuation comparison.
  local unlock = force.technologies[utility]
  assert(not unlock.researched and unlock.enabled and not unlock.prototype.hidden)
  unlock.researched = true
  check_bill(s)
  s.index, s.level, s.bills, s.deadline = 1, 4, {}, game.tick + 190000
  game.speed = 64
  pay(s)
end

local function observe(s)
  local force = game.forces.player
  local parked, current = stage(force, tin, 6), stage(force, zinc, 6)
  assert(#s.bills == 4 and #force.research_queue == 2 and force.current_research == current)
  assert(force.research_queue[2].name == "military" and near(parked.saved_progress, 1/2000)
    and near(force.research_progress, 1/2000), "paid progress or queue changed")
  check_bill(s)
  local outputs = production.observe(s.new_casting)
  for _, row in ipairs(outputs) do assert(row.output == 444) end
  return {bills=s.bills, outputs=outputs, tin_parked=parked.saved_progress, zinc_active=force.research_progress,
    queued=force.research_queue[2].name, level=6, price=2000, prerequisite_granted=utility,
    profile=script.active_mods["space-age"] and "space_age" or "base"}
end

local function report(stage_name, s)
  log("[MIR5_NATIVE_FIXTURE] RESULT " .. helpers.table_to_json{
    case=facts.case, stage=stage_name, status="passed", on_load_read_only=stage_name == "reload", witnesses=observe(s)})
end

script.on_init(function() error("load the protected level-three predecessor") end)
script.on_load(function() loaded = true end)
script.on_configuration_changed(function(event)
  local change = assert(event.mod_changes["more-infinite-research"])
  assert(change.old_version == "5.0.21066" and storage.phase == "saved")
  storage.phase = "begin"
end)

script.on_event(defines.events.on_research_finished, function(event)
  if event.research.name == utility then return end
  local s = storage
  assert(not event.by_script and s.phase == "pay" and event.research.force == game.forces.player
    and event.research.name == facts.metals[s.index].late, "unexpected research event")
  stop(s.labs)
  s.phase = "paid"
end)

script.on_event(defines.events.on_tick, function()
  local s, force = storage, game.forces.player
  if s.phase == "done" then
    if loaded then report("reload", s); loaded = false end
    return
  end
  if s.phase == "begin" then begin(s); return end
  assert(game.tick < s.deadline, "timed out " .. s.phase .. " " .. s.level .. " " .. force.research_progress)
  if s.phase == "paid" then
    local metal = facts.metals[s.index]
    check_bill(s)
    stage(force, metal, s.level + 1)
    s.bills[#s.bills + 1] = {name=metal.late, level=s.level, price=price[s.level], science=packs(metal)}
    if s.index == 1 then s.index = 2 else s.index, s.level = 1, s.level + 1 end
    pay(s)
  elseif s.phase == "partial" and near(force.research_progress, 1/2000)
      and empty(s.labs[1], utility) then
    stop(s.labs)
    check_bill(s)
    if s.index == 1 then
      force.cancel_current_research()
      s.index = 2
      pay(s)
    else
      assert(force.add_research("military"), "unrelated queue entry")
      s.new_casting = production.begin(force, game.surfaces[1], 80, .10)
      s.phase = "craft"
    end
  elseif s.phase == "pay" or s.phase == "partial" then
    for i=1,s.active do s.labs[i].energy = 1000000000 end
  elseif s.phase == "craft" and production.tick(s.new_casting) then
    s.phase, loaded = "done", false
    report("initial", s)
    game.server_save("mir5-native-complete")
  end
end)
