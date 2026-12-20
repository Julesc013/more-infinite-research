-- Construction for the historical base-continuation subsets. The 1.0/1.1
-- selectors use the shared native interval reader; earlier targets retain
-- their compact exact contracts.
local contracts = require("compatibility.historical_continuations")
local cost = require("research.cost")
local continuation_effects = require("research.continuation_effects")

local M = {}

local function copy(value, seen)
  if type(value) ~= "table" then return value end
  seen = seen or {}
  if seen[value] then error("MIR historical continuation output contains a cycle", 3) end
  seen[value] = true
  local out = {}
  for key, item in pairs(value) do out[key] = copy(item, seen) end
  seen[value] = nil
  return out
end

local function finite(value)
  return type(value) == "number" and value == value and value > -math.huge and value < math.huge
end

local function integer(value)
  return finite(value) and value == math.floor(value)
end

local function raw_technology(raw, name)
  local technology = raw and raw.technology and raw.technology[name]
  if type(technology) ~= "table" then
    error("MIR historical continuation requires technology " .. name, 3)
  end
  return technology
end

local function raw_science(raw, name)
  local science = raw and raw.tool and raw.tool[name]
  if type(science) ~= "table" then
    error("MIR historical continuation requires science tool " .. name, 3)
  end
end

local function named_unit(technology, id)
  local unit = technology.unit
  if type(unit) ~= "table" or not integer(unit.count) or unit.count <= 0
      or unit.count > 4294967295 or unit.count_formula ~= nil then
    error("MIR historical continuation has no finite source count for " .. id, 3)
  end
  if not finite(unit.time) or unit.time <= 0 then
    error("MIR historical continuation has no source research time for " .. id, 3)
  end
  return unit
end

local function fixed_boundary(technology, expected, id)
  local maximum = technology.max_level
  -- Base's ordinary finite predecessors omit this field.  Factorio supplies
  -- their fixed native maximum from the technology identity, so an omitted
  -- raw field is an admitted finite boundary.  An explicit field belongs to
  -- a foreign override and must match the named historical boundary exactly.
  if maximum == nil then return end
  if maximum == "infinite" or type(maximum) ~= "number" or maximum ~= expected then
    error("MIR historical continuation has unexpected finite predecessor levels for " .. id, 3)
  end
end

-- Both finite rewards can differ from the continuation's authored reward.
-- In particular, weapon speed also grants cannon and rocket speed at level 6.
-- Consult these witnesses only when admitting a previously refused count pair.
local finite_rewards = {
  ["inserter-capacity-bonus-6"]={{"stack-inserter-capacity-bonus", 2}},
  ["inserter-capacity-bonus-7"]={{"inserter-stack-size-bonus", 1}, {"stack-inserter-capacity-bonus", 2}},
  ["worker-robots-storage-2"]={{"worker-robot-storage", 1}},
  ["worker-robots-storage-3"]={{"worker-robot-storage", 1}},
  ["braking-force-6"]={{"train-braking-force-bonus", .15}},
  ["braking-force-7"]={{"train-braking-force-bonus", .15}},
  ["research-speed-5"]={{"laboratory-speed", .5}},
  ["research-speed-6"]={{"laboratory-speed", .6}},
  ["laser-turret-speed-6"]={{"gun-speed", .4, "laser-turret"}},
  ["laser-turret-speed-7"]={{"gun-speed", .5, "laser-turret"}},
  ["laser-shooting-speed-6"]={{"gun-speed", .4, "laser"}},
  ["laser-shooting-speed-7"]={{"gun-speed", .5, "laser"}},
  ["weapon-shooting-speed-5"]={
    {"gun-speed", .3, "bullet"}, {"gun-speed", .4, "shotgun-shell"},
    {"gun-speed", .8, "cannon-shell"}, {"gun-speed", .9, "rocket"},
  },
  ["weapon-shooting-speed-6"]={
    {"gun-speed", .4, "bullet"}, {"gun-speed", .4, "shotgun-shell"},
    {"gun-speed", 1.5, "cannon-shell"}, {"gun-speed", 1.3, "rocket"},
  },
}

local function rewards_match(id, effects, numeric)
  local expected = finite_rewards[id]
  if not expected or type(effects) ~= "table" then return false end
  local seen, count = {}, 0
  for index, effect in pairs(effects) do
    if not integer(index) or index < 1 or index > #expected or type(effect) ~= "table" then return false end
    local modifier = effect.modifier
    -- 0.13 and 0.14 spell the storage modifier as a string.
    if numeric and effect.type == "worker-robot-storage" and modifier == "1" then modifier = 1 end
    for i, reward in ipairs(expected) do
      if not seen[i] and effect.type == reward[1] and modifier == reward[2] and effect.ammo_category == reward[3] then
        seen[i], count = true, count + 1
        break
      end
    end
  end
  return count == #expected
end

local function preflight_source(row, raw)
  if raw and raw.technology and raw.technology[row.id] ~= nil then
    error("MIR historical continuation identity is already owned: " .. row.id, 3)
  end
  local predecessor = raw_technology(raw, row.predecessor)
  local predecessor_unit, previous_unit, changed_counts
  if row.inheritance then
    -- Shared interval admission established the actual native boundary and
    -- its two costs, including a terminal range. Keep the legacy constructor's
    -- named presentation and publication checks for that detached row.
    predecessor_unit = {count=row.inheritance.last_count, time=row.inheritance.research_time}
    previous_unit = {count=row.inheritance.previous_count}
    row.order = predecessor.order or row.order
  else
    local previous = raw_technology(raw, row.previous)
    if predecessor.max_level == "infinite" then
      error("MIR historical continuation refuses infinite predecessor " .. row.predecessor, 3)
    end
    if previous.max_level == "infinite" then
      error("MIR historical continuation refuses infinite predecessor " .. row.previous, 3)
    end
    -- The full-state snapshots resolve finite levels, while the original
    -- Base data records omit max_level on ordinary single levels.
    if not row.numeric then
      fixed_boundary(predecessor, row.level - 1, row.id)
      fixed_boundary(previous, row.level - 2, row.id)
    end
    predecessor_unit, previous_unit = named_unit(predecessor, row.predecessor), named_unit(previous, row.previous)
    changed_counts = predecessor_unit.count ~= row.expected_predecessor_count or previous_unit.count ~= row.expected_previous_count
    if changed_counts and (not rewards_match(row.predecessor, predecessor.effects, row.numeric)
        or not rewards_match(row.previous, previous.effects, row.numeric)) then
      error("MIR historical continuation has incompatible source effects for " .. row.id, 3)
    end
  end
  local has_icon = type(predecessor.icon) == "string" and predecessor.icon ~= ""
    or type(predecessor.icons) == "table" and #predecessor.icons > 0
  if not has_icon then error("MIR historical continuation has no source icon for " .. row.id, 3) end
  for _, name in ipairs(row.prerequisites) do raw_technology(raw, name) end
  for _, ingredient in ipairs(row.ingredients or row.science) do raw_science(raw, ingredient[1]) end
  return predecessor, predecessor_unit, previous_unit, changed_counts
end

local function require_stream(values, row)
  local stream = values and values.base_extensions and values.base_extensions[row.family]
  if type(stream) ~= "table" then
    error("MIR historical continuation has no resolved base settings for " .. row.family, 3)
  end
  for _, field in ipairs({
    "enabled", "base_cost", "linear_increment", "growth_factor", "max_level", "research_time", "effect_percent",
  }) do
    if stream[field] == nil then
      error("MIR historical continuation base settings are missing " .. field .. " for " .. row.family, 3)
    end
  end
  if type(stream.enabled) ~= "boolean" or not integer(stream.base_cost) or stream.base_cost < 0
      or not integer(stream.linear_increment) or stream.linear_increment < 0
      or not finite(stream.growth_factor) or stream.growth_factor < 0
      or not integer(stream.max_level) or stream.max_level < 0
      or not integer(stream.research_time) or stream.research_time < 0
      or not finite(stream.effect_percent) or stream.effect_percent <= 0 then
    error("MIR invalid historical continuation base settings for " .. row.family, 3)
  end
  return stream
end

local function formula(row, stream, predecessor_unit, previous_unit, changed_counts)
  -- Historical target outputs retain the engine-visible unit formula form.
  local inherited_change = changed_counts and (stream.base_cost == 0 or stream.growth_factor == 0)
  return "1*(" .. cost.continuation(stream, row.level, predecessor_unit.count, previous_unit.count,
    row.adaptive_native or inherited_change) .. ")"
end


local function ingredients(science)
  local out = {}
  for index, ingredient in ipairs(science) do out[index] = {ingredient[1], ingredient[2]} end
  return out
end

local function presentation(output, predecessor)
  if type(predecessor.icons) == "table" and #predecessor.icons > 0 then
    output.icons = copy(predecessor.icons)
  else
    output.icon, output.icon_size = predecessor.icon, predecessor.icon_size
  end
  if predecessor.localised_name ~= nil then output.localised_name = copy(predecessor.localised_name) end
  if predecessor.localised_description ~= nil then output.localised_description = copy(predecessor.localised_description) end
end

local function numeric_technology(row, raw)
  local predecessor = preflight_source(row, raw)
  local output = {
    type="technology", name=row.id, order=row.order, prerequisites=copy(row.prerequisites),
    effects=continuation_effects.build(row, {effect_percent=4}),
    unit={count=row.unit_count, time=row.research_time, ingredients=ingredients(row.science)},
  }
  -- F013/F014 contain no base continuation controls. Keep their observed
  -- numeric finite rows without fabricating level, maximum, or formula fields.
  if row.family == "worker-robots-storage" then output.effects = {{type="worker-robot-storage", modifier=1}} end
  presentation(output, predecessor)
  return output
end

local function configured_maximum(row, stream)
  if stream.max_level == 0 then return "infinite", false end
  if stream.max_level < row.level then
    -- The historical planner omitted this identity. MIR5 retains it disabled
    -- so an upgrade cannot discard earned state; no invalid lower maximum is
    -- projected beneath a technology's fixed first level.
    return "infinite", true
  end
  return stream.max_level, stream.enabled == false
end

local function configured_technology(row, values, raw, contract)
  local predecessor, predecessor_unit, previous_unit, changed_counts = preflight_source(row, raw)
  local stream = require_stream(values, row)
  local maximum, retained_disabled = configured_maximum(row, stream)
  local research_time = stream.research_time == 0 and predecessor_unit.time or stream.research_time
  if not finite(research_time) or research_time <= 0 then
    error("MIR invalid historical continuation research time for " .. row.id, 3)
  end
  local output = {
    type="technology", name=row.id, order=row.order, prerequisites=copy(row.prerequisites),
    effects=continuation_effects.build(row, stream), level=row.level, upgrade=true, max_level=maximum,
    unit={count_formula=formula(row, stream, predecessor_unit, previous_unit, changed_counts),
      time=research_time, ingredients=ingredients(row.ingredients or row.science)},
  }
  if contract.hidden ~= nil then output.hidden = contract.hidden end
  if contract.visible_when_disabled ~= nil then output.visible_when_disabled = contract.visible_when_disabled end
  if stream.enabled == false or retained_disabled then output.enabled = false end
  presentation(output, predecessor)
  return output
end

function M.technologies(target, values, raw, native_routes)
  local contract = contracts.for_target(target)
  local out = {}
  if target == "f100" or target == "f110" then
    local policy = require("compatibility.native_continuations")
    local defaults = require("research.historical_direct_settings").resolve(target, {}).base_extensions
    local inventory = policy.collect(contract.rows, raw)
    for _, row in ipairs(contract.rows) do
      local observed = policy.observe(row, inventory)
      local route = policy.route(row, observed)
      if route.owned then
        if route.technology ~= row.id or route.predecessor ~= row.predecessor then
          policy.adapt(row, observed, raw, helpers and helpers.evaluate_expression,
            defaults[row.family].effect_percent, row.science)
        end
        out[#out + 1] = configured_technology(row, values, raw, contract)
      else
        policy.admit_infinite(row, route, observed.infinite.technology)
      end
      if native_routes ~= nil then native_routes[row.family] = route end
    end
    return out
  end
  for _, row in ipairs(contract.rows) do
    out[#out + 1] = contract.numeric
      and numeric_technology(row, raw)
      or configured_technology(row, values, raw, contract)
  end
  return out
end

function M.contract(target)
  return contracts.copy_target(target)
end

return M
