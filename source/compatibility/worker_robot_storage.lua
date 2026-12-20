-- Continue the one authored worker-storage family after a foreign finite
-- chain. Read its connected levels only; never mutate the provider's rows.
local M = {}
local continuation_chain = require("compatibility.native_continuation_chain")
local array = continuation_chain.array
local PREFIX = "worker-robots-storage-"
local MAX_LEVEL = 4294967295

-- Published4.7.3 metadata.lua classified exactly these modifier types as
-- native units. Its worker setting scaled a vector only when every effect
-- shared this positive numeric unit; mixed vectors were preserved whole.
local NATIVE_MODIFIERS = {
  ["bulk-inserter-capacity-bonus"]=true, ["cargo-landing-pad-count"]=true,
  ["character-build-distance"]=true, ["character-inventory-slots-bonus"]=true,
  ["character-item-drop-distance"]=true, ["character-logistic-trash-slots"]=true,
  ["character-reach-distance"]=true, ["character-resource-reach-distance"]=true,
  ["inserter-stack-size-bonus"]=true, ["max-cargo-bay-unloading-distance"]=true,
  ["stack-inserter-capacity-bonus"]=true, ["worker-robot-storage"]=true,
}

local function fail(name, reason)
  error("MIR worker robot storage: " .. name .. ": " .. reason, 3)
end

local function positive(value)
  return type(value) == "number" and value == value and value > 0 and value < math.huge
end

local function integer(value)
  return positive(value) and value == math.floor(value)
end

local function copy(value, seen)
  if type(value) ~= "table" then return value end
  seen = seen or {}
  if seen[value] then fail("effects", "cyclic input") end
  seen[value] = true
  local out = {}
  for key, item in pairs(value) do out[key] = copy(item, seen) end
  seen[value] = nil
  return out
end

local function worker_storage_effect(technology, name, decline)
  local reject = decline or fail
  local storage
  for _, effect in ipairs(technology.effects) do
    if type(effect) ~= "table" or type(effect.type) ~= "string" then reject(name, "invalid research effect") end
    if effect.type == "worker-robot-storage" then
      if storage ~= nil or not positive(effect.modifier) then reject(name, "invalid worker storage effect") end
      storage = effect.modifier
    end
  end
  if storage == nil then reject(name, "missing worker storage effect") end
  return storage
end

function M.validate_effects(technology, name)
  return worker_storage_effect(technology, name)
end

function M.use_identity(row, route)
  row.id, row.level, row.predecessor = route.technology, route.level, route.predecessor
end

-- The first collision must follow native3. Then each finite maximum names
-- the next level; a ranged4..8 is followed by9, never the vacant name5.
-- A qualified infinite owner terminates the chain without a MIR duplicate.
-- Build a continuation from observed facts. This intentionally does not
-- serialize a route: callers with an earlier root/range need a separately
-- versioned admission contract before their state can cross data/control.
function M.apply_facts(row, facts, selected_ingredients, decline)
  if type(facts) ~= "table" or type(facts.technology) ~= "string" or not integer(facts.level)
      or type(facts.predecessor) ~= "string" or type(facts.terminal) ~= "table"
      or not positive(facts.last_count) or not positive(facts.previous_count)
      or not positive(facts.research_time) then
    fail("construction", "invalid observed continuation facts")
  end
  local modifier = worker_storage_effect(facts.terminal, facts.terminal.name, decline)
  if facts.modifier ~= nil and facts.modifier ~= modifier then fail("construction", "inconsistent worker storage effect") end
  M.use_identity(row, facts)
  row.prerequisites, row.exact_prerequisites = {}, true
  for index, name in ipairs(facts.terminal.prerequisites) do row.prerequisites[index] = name end
  row.prerequisites[#row.prerequisites + 1] = facts.predecessor
  row.inheritance = {last_count=facts.last_count, previous_count=facts.previous_count,
    research_time=facts.research_time}
  row.ingredients = {}
  local seen = {}
  for index, ingredient in ipairs(facts.terminal.unit.ingredients) do
    row.ingredients[index], seen[ingredient[1]] = {ingredient[1], ingredient[2]}, true
  end
  -- Published4.7.3 worker defaults inherit the terminal vector and add only
  -- electromagnetic science. The captured default row also contains its
  -- native predecessor's packs; those are not an additive requirement for
  -- another provider. Global ingredient policy runs after this construction.
  for _, ingredient in ipairs(selected_ingredients or {}) do
    if ingredient[1] == "electromagnetic-science-pack" and not seen[ingredient[1]] then
      row.ingredients[#row.ingredients + 1], seen[ingredient[1]] = {ingredient[1], ingredient[2]}, true
    end
  end
  row.effects = {{type="worker-robot-storage", scale=modifier}}
  row.inherited_worker_storage_effects = copy(facts.terminal.effects)
  row.scale_inherited_worker_storage_effects = true
  for _, effect in ipairs(facts.terminal.effects) do
    if not NATIVE_MODIFIERS[effect.type] or not positive(effect.modifier) then
      row.scale_inherited_worker_storage_effects = false
    end
  end
  return row
end

function M.adapt(row, raw, infinite_owner, evaluate, selected_ingredients)
  local technologies = type(raw) == "table" and raw.technology
  local first = technologies and technologies[PREFIX .. "4"]
  if type(first) ~= "table" or first.max_level == "infinite" or technologies[PREFIX .. "3"] == nil then return nil end
  local facts = continuation_chain.read_connected(technologies, {prefix=PREFIX, start_level=4,
    predecessor=PREFIX .. "3", reject=fail, validate_effects=M.validate_effects}, evaluate)
  if not facts.owned then
    local candidate = {id=facts.technology, level=facts.level, predecessor=facts.predecessor, effects=row.effects}
    if not infinite_owner(candidate, facts.infinite) then fail(facts.technology, "invalid existing infinite owner") end
    local route = {technology=facts.technology, level=facts.level, predecessor=facts.predecessor, owned=false,
      finite=facts.finite, legacy_compatible=false}
    M.use_identity(row, route)
    return route
  end
  local route = {technology=facts.technology, level=facts.level, predecessor=facts.predecessor, owned=true,
    finite=facts.finite, legacy_compatible=facts.legacy_compatible}
  M.apply_facts(row, facts, selected_ingredients)
  return route
end

local function observed_boundary(observed, raw, evaluate, decline)
  local observation_failure = decline or fail
  if type(observed) ~= "table" or type(observed.stages) ~= "table" then
    fail("observation", "missing observed native stages")
  end
  local selected, previous, terminal, penultimate = {}, nil, observed.terminal, observed.penultimate
  for _, stage in ipairs(observed.stages) do
    if type(stage) ~= "table" or type(stage.name) ~= "string" or not integer(stage.start)
        or stage.max == nil or type(stage.technology) ~= "table" then
      fail("observation", "invalid observed native stage")
    end
    if stage.max ~= "infinite" and stage.max >= 4 then
      -- A range beginning before level4 still follows its actual immediately
      -- preceding native stage, rather than an invented level3/4 suffix.
      local direct = previous and previous.name
      continuation_chain.validate_finite_stage(stage.technology, stage.name, stage.start, direct, observation_failure)
      continuation_chain.validate_direct_gates(stage.technology, stage.start, PREFIX, raw,
        observation_failure, observed.next ~= nil)
      if observed.next ~= nil and stage.technology.enabled == false then observation_failure(stage.name, "disabled finite stage") end
      worker_storage_effect(stage.technology, stage.name, observation_failure)
      selected[#selected + 1] = stage
    end
    previous = stage
  end
  if #selected == 0 then return nil end
  if type(terminal) ~= "table" or terminal.max == "infinite" or terminal.technology == nil then
    fail("observation", "missing finite terminal")
  end
  local terminal_selected = false
  for _, stage in ipairs(selected) do if stage == terminal then terminal_selected = true end end
  if not terminal_selected then fail(terminal.name, "finite terminal does not reach worker level4") end
  local last_count = continuation_chain.count_at(terminal.technology, terminal.max, evaluate, observation_failure,
    decline ~= nil)
  local previous_count
  if terminal.start < terminal.max then
    previous_count = continuation_chain.count_at(terminal.technology, terminal.max - 1, evaluate, observation_failure,
      decline ~= nil)
  else
    if type(penultimate) ~= "table" or type(penultimate.technology) ~= "table" then
      fail(terminal.name, "missing preceding research cost")
    end
    previous_count = continuation_chain.count_at(penultimate.technology, terminal.max - 1, evaluate, observation_failure,
      decline ~= nil)
  end
  return selected, {technology=terminal.name, level=terminal.start, predecessor=previous and previous.name,
    terminal=terminal.technology, last_count=last_count, previous_count=previous_count,
    research_time=terminal.technology.unit.time}
end

-- Convert one already-collected native interval into the worker-specific
-- transport. This does not scan `raw.technology`: every finite stage comes
-- from the shared observer. A range that begins before4 is explicit current
-- data, never proof of the old 4.7.3 one-level legacy route.
function M.route_from_observation(observed, raw, evaluate, decline)
  if type(observed) ~= "table" then fail("observation", "invalid native observation") end
  local finite, facts = observed_boundary(observed, raw, evaluate, decline)
  if finite == nil then
    -- An earlier infinite owner has no foreign finite level4 boundary for
    -- worker history. Generic external-continuation custody owns that case.
    return nil
  end
  local endpoint = observed.infinite and {id=observed.infinite.name, level=observed.infinite.start,
    predecessor=observed.predecessor, owned=false} or observed.next and {id=observed.next.id,
    level=observed.next.level, predecessor=observed.next.predecessor, owned=true}
  if endpoint == nil or not integer(endpoint.level) or type(endpoint.id) ~= "string"
      or type(endpoint.predecessor) ~= "string" then fail("observation", "invalid continuation endpoint") end
  local first = finite[1]
  local route = {technology=endpoint.id, level=endpoint.level, predecessor=endpoint.predecessor,
    owned=endpoint.owned, finite={}, legacy_compatible=false}
  if first.start < 4 then route.prior_boundary = first.start end
  local legacy = route.prior_boundary == nil and type(observed.penultimate) == "table"
    and type(observed.penultimate.technology) == "table" and type(observed.penultimate.technology.unit) == "table"
    and integer(observed.penultimate.technology.unit.count) and observed.penultimate.technology.unit.count_formula == nil
  for index, stage in ipairs(finite) do
    route.finite[index] = {name=stage.name, max_level=stage.max}
    legacy = legacy and stage.start == stage.max and integer(stage.technology.unit.count)
      and stage.technology.unit.count_formula == nil
  end
  route.legacy_compatible = route.owned and legacy and #facts.terminal.effects == 1
  if route.owned then
    facts.technology, facts.level, facts.predecessor = route.technology, route.level, route.predecessor
  end
  return route, facts
end

-- One explicit current identity crosses the existing data/control bridge.
-- This record is not saved history and grants no migration authority.
function M.copy_route(value)
  if value == nil then return nil end
  if type(value) ~= "table" or getmetatable(value) ~= nil or type(value.owned) ~= "boolean"
      or type(value.legacy_compatible) ~= "boolean"
      or not integer(value.level) or value.level < 5 or value.level >= MAX_LEVEL
      or value.technology ~= PREFIX .. value.level then fail("admission", "invalid continuation identity") end
  for key in pairs(value) do
    if key ~= "technology" and key ~= "level" and key ~= "predecessor" and key ~= "owned"
        and key ~= "finite" and key ~= "legacy_compatible" and key ~= "prior_boundary" then
      fail("admission", "unknown continuation field")
    end
  end
  if value.prior_boundary ~= nil and (not integer(value.prior_boundary) or value.prior_boundary >= 4) then
    fail("admission", "invalid prior finite boundary")
  end
  if array(value.finite, "admission finite stages") == 0 then fail("admission", "missing finite stages") end
  local finite, level, predecessor = {}, value.prior_boundary or 4, nil
  for index, stage in ipairs(value.finite) do
    if type(stage) ~= "table" or getmetatable(stage) ~= nil or stage.name ~= PREFIX .. level
        or not integer(stage.max_level) or stage.max_level < level or stage.max_level >= MAX_LEVEL then
      fail("admission", "invalid finite stage")
    end
    for key in pairs(stage) do
      if key ~= "name" and key ~= "max_level" then fail("admission", "unknown finite stage field") end
    end
    finite[index] = {name=stage.name, max_level=stage.max_level}
    predecessor, level = stage.name, stage.max_level + 1
  end
  if value.prior_boundary ~= nil and finite[1].max_level < 4 then
    fail("admission", "prior finite boundary does not cross worker level4")
  end
  if value.prior_boundary ~= nil and value.legacy_compatible then
    fail("admission", "prior finite boundary has no legacy compatibility proof")
  end
  if value.level ~= level or value.predecessor ~= predecessor then fail("admission", "disconnected continuation") end
  return {technology=value.technology, level=level, predecessor=predecessor, owned=value.owned,
    finite=finite, legacy_compatible=value.legacy_compatible, prior_boundary=value.prior_boundary}
end

return M
