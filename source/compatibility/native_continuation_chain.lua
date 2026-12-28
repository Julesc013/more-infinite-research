-- Observe only explicitly selected native numbered-technology namespaces.
-- This is a data-stage reader: it never mutates a provider or publishes rows.
local native_identity = require("research.native_continuation_identity")
local M = {}
local MAX_LEVEL = 4294967295

local function positive(value)
  return type(value) == "number" and value == value and value > 0 and value < math.huge
end

local function integer(value)
  return positive(value) and value == math.floor(value)
end

local function reject(prefix, message)
  error("MIR native continuation " .. prefix .. ": " .. message, 3)
end

local function prefixes(prefix_set)
  if type(prefix_set) ~= "table" or getmetatable(prefix_set) ~= nil then
    error("MIR native continuation prefixes must be a plain table", 3)
  end
  local result, seen = {}, {}
  for key, value in pairs(prefix_set) do
    local prefix = type(key) == "number" and value or key
    if type(prefix) ~= "string" or prefix == "" or (type(key) ~= "number" and value ~= true) then
      error("MIR native continuation has an invalid selected prefix", 3)
    end
    if seen[prefix] then error("MIR native continuation repeats selected prefix " .. prefix, 3) end
    seen[prefix], result[#result + 1] = true, prefix
  end
  for index, prefix in ipairs(result) do
    for other_index, other in ipairs(result) do
      if index ~= other_index and other:sub(1, #prefix) == prefix then
        error("MIR native continuation selected prefixes overlap", 3)
      end
    end
  end
  return result
end

-- Read every actual matching prototype exactly once. `prefix_set` is either
-- an array of prefixes or a `{[prefix]=true}` set. This deliberately does not
-- inspect an unselected technology name or synthesize absent numeric levels.
function M.collect(technologies, prefix_set, allow_padded_braking)
  if type(technologies) ~= "table" then
    error("MIR native continuation requires data.raw.technology", 2)
  end
  local selected = prefixes(prefix_set)
  local index = {}
  for _, prefix in ipairs(selected) do index[prefix] = {prefix=prefix, rows={}, count=0} end
  for name, technology in pairs(technologies) do
    if type(name) == "string" then
      for _, prefix in ipairs(selected) do
        if name:sub(1, #prefix) == prefix then
          local suffix = name:sub(#prefix + 1)
          if suffix:match("^%d+$") then
            local level = tonumber(suffix)
            if not integer(level) or level >= MAX_LEVEL
                or tostring(level) ~= suffix and not (allow_padded_braking and type(technology) == "table"
                  and native_identity.padded_finite_braking_eight(prefix, suffix, technology.max_level)) then
              reject(prefix, "invalid numbered identity " .. name)
            end
            local family = index[prefix]
            if family.rows[level] ~= nil then reject(prefix, "duplicate numbered identity " .. name) end
            family.rows[level], family.count = {name=name, start=level, technology=technology}, family.count + 1
          end
        end
      end
    end
  end
  return index
end

local function identity(stage, fail)
  local technology = stage.technology
  if type(technology) ~= "table" or technology.type ~= "technology" or technology.name ~= stage.name
      or technology.level ~= nil and technology.level ~= stage.start then
    fail(stage.name, "invalid native identity")
  end
end

local function maximum(stage, fail)
  local last = stage.technology.max_level
  if last == "infinite" then return nil end
  last = last or stage.start
  if not integer(last) or last < stage.start or last >= MAX_LEVEL then
    fail(stage.name, "invalid finite maximum level")
  end
  return last
end

local function overlaps_root(stage, root)
  if stage.start >= root or type(stage.technology) ~= "table" then return false end
  local last = stage.technology.max_level
  return last == "infinite" or integer(last) and last >= root
end

local function first_unconsumed(index, consumed, root)
  local first
  for level, stage in pairs(index.rows) do
    if not consumed[level] and (level >= root or overlaps_root(stage, root))
        and (first == nil or level < first) then first = level end
  end
  return first
end

-- Resolve the actual connected interval beginning at a declared existing
-- root. The caller supplies both facts; this does not infer a root from a
-- provider or validate the provider's effects, prerequisites or science.
-- `next` describes MIR's vacant successor; `infinite` names an admitted
-- existing infinite stage. Any selected identity not consumed by this one
-- interval is unsafe namespace occupancy and is rejected.
function M.resolve(index, prefix, expected_root, nominal_level, options)
  if type(index) ~= "table" or index.prefix ~= prefix or type(index.rows) ~= "table" then
    error("MIR native continuation has an invalid collected namespace", 2)
  end
  if not integer(expected_root) or not integer(nominal_level) or nominal_level <= expected_root
      or nominal_level >= MAX_LEVEL then
    reject(prefix, "invalid declared continuation anchor")
  end
  local fail = options and options.fail or function(name, reason) reject(prefix, reason .. " " .. name) end
  local root = index.rows[expected_root]
  if root == nil then
    for _, stage in pairs(index.rows) do
      if overlaps_root(stage, expected_root) then
        fail(prefix .. expected_root, "missing expected root")
      end
    end
    return nil
  end
  local stages, consumed = {}, {}
  local current = root
  while current ~= nil do
    identity(current, fail)
    if consumed[current.start] then fail(current.name, "repeated connected stage") end
    consumed[current.start], stages[#stages + 1] = true, current
    local last = maximum(current, fail)
    current.max = last or "infinite"
    if last == nil then
      local extra = first_unconsumed(index, consumed, expected_root)
      if extra then fail(prefix .. extra, "occupied identity after existing infinite stage:") end
      return {root=root, stages=stages, infinite=current, terminal=stages[#stages - 1],
        penultimate=stages[#stages - 2], predecessor=stages[#stages - 1] and stages[#stages - 1].name}
    end
    local following = index.rows[last + 1]
    if following == nil then
      local extra = first_unconsumed(index, consumed, expected_root)
      if extra then fail(prefix .. extra, "unconnected occupied identity") end
      -- Reduced control observes an already-published finite capped
      -- endpoint; it does not reserve or invent a new vacant successor.
      if options and options.finite_terminal == true then
        local terminal, penultimate = stages[#stages], stages[#stages - 1]
        if terminal.start < nominal_level then reject(prefix, "missing published continuation endpoint") end
        return {root=root, stages=stages, terminal=terminal, penultimate=penultimate,
          finite_terminal=terminal, predecessor=penultimate and penultimate.name}
      end
      if last + 1 >= MAX_LEVEL then fail(current.name, "no representable continuation level") end
      if last + 1 < nominal_level then
        fail(prefix .. nominal_level, "finite root ends before declared continuation floor")
      end
      local terminal, penultimate = stages[#stages], stages[#stages - 1]
      return {root=root, stages=stages, terminal=terminal, penultimate=penultimate,
        predecessor=terminal.name, next={id=prefix .. (last + 1), level=last + 1, predecessor=terminal.name}}
    end
    current = following
  end
end

local function array(value, label, fail)
  if type(value) ~= "table" or getmetatable(value) ~= nil then fail(label, "expected a plain array") end
  local count = 0
  for key in pairs(value) do
    if not integer(key) or key > #value then fail(label, "invalid array index") end
    count = count + 1
  end
  if count ~= #value then fail(label, "sparse array") end
  return count
end

local function count_at(technology, level, evaluate, fail, optional)
  local name = type(technology) == "table" and technology.name or "research"
  local unit = type(technology) == "table" and technology.unit
  if type(unit) ~= "table" then fail(name, "invalid research unit") end
  local count = unit.count
  if count ~= nil then
    if not integer(count) or unit.count_formula ~= nil then fail(name, "invalid research count") end
  else
    if type(unit.count_formula) ~= "string" or unit.count_formula == "" or type(evaluate) ~= "function" then
      fail(name, "research formula requires the engine expression evaluator")
    end
    local variables = {L=level, l=level}
    if optional then
      local ok, value = pcall(evaluate, unit.count_formula, variables)
      if not ok then fail(name, "engine rejected the research formula") end
      count = value
    else
      count = evaluate(unit.count_formula, variables)
    end
    if not positive(count) then fail(name, "research formula gives a nonpositive or nonfinite cost") end
  end
  if optional and (count < 1 or count > MAX_LEVEL) then fail(name, "research count is outside the payable range") end
  return count
end

local function finite_stage(technology, name, level, predecessor, fail, validate_effects)
  if type(technology) ~= "table" or technology.type ~= "technology" or technology.name ~= name
      or technology.level ~= nil and technology.level ~= level then fail(name, "invalid finite identity") end
  local last = technology.max_level or level
  if not integer(last) or last < level or last >= MAX_LEVEL then fail(name, "invalid finite maximum level") end
  local anchored, seen = predecessor == nil, {}
  array(technology.prerequisites or {}, name .. " prerequisites", fail)
  for _, id in ipairs(technology.prerequisites or {}) do
    if type(id) ~= "string" or id == "" or id == name or seen[id] then fail(name, "invalid prerequisite") end
    seen[id] = true
    if predecessor ~= nil and id == predecessor then anchored = true end
  end
  if not anchored then fail(name, "missing predecessor " .. predecessor) end
  local unit = technology.unit
  if type(unit) ~= "table" or not positive(unit.time) then fail(name, "invalid research time") end
  if array(unit.ingredients, name .. " science", fail) == 0 then fail(name, "missing research science") end
  seen = {}
  for _, ingredient in ipairs(unit.ingredients) do
    if type(ingredient) ~= "table" or type(ingredient[1]) ~= "string" or ingredient[1] == ""
        or seen[ingredient[1]] or not integer(ingredient[2]) or ingredient[2] > 65535 then
      fail(name, "invalid research science")
    end
    seen[ingredient[1]] = true
  end
  array(technology.effects, name .. " effects", fail)
  return last, validate_effects and validate_effects(technology, name, level) or nil
end

-- Shared direct-gate admission for a newly emitted successor. Do not
-- recursively traverse foreign prerequisites or manufacture missing rows.
function M.validate_direct_gates(technology, start, prefix, raw, fail, available)
  for _, name in ipairs(technology.prerequisites or {}) do
    local level = name:sub(1, #prefix) == prefix and tonumber(name:sub(#prefix + 1))
    if level and level >= start then fail(technology.name, "forward prerequisite " .. name) end
    if available then
      local gate = raw and raw.technology and raw.technology[name]
      if gate == nil or gate.enabled == false then fail(technology.name, "unavailable prerequisite " .. name) end
    end
  end
end

M.array = array
M.count_at = count_at

-- Validate only the portable structural/economic contract at a consumed
-- finite boundary. Family effect policy is intentionally a caller concern.
function M.validate_finite_stage(technology, name, start, predecessor, fail)
  return finite_stage(technology, name, start, predecessor, fail)
end

-- Direct-only reader retained for existing worker routing. It deliberately
-- does not enumerate `technologies`, so a bounded proxy can enforce every
-- lookup. The family callback supplies only family-specific effect semantics.
function M.read_connected(technologies, spec, evaluate)
  if type(technologies) ~= "table" or type(spec) ~= "table" or type(spec.prefix) ~= "string"
      or not integer(spec.start_level) or type(spec.predecessor) ~= "string" or type(spec.reject) ~= "function" then
    error("MIR native continuation has an invalid direct reader contract", 2)
  end
  local prefix, fail = spec.prefix, spec.reject
  local level, predecessor = spec.start_level, spec.predecessor
  local finite, previous, last, last_level, value, last_count = {}, technologies[predecessor]
  local legacy_compatible = type(previous) == "table" and type(previous.unit) == "table"
    and integer(previous.unit.count) and previous.unit.count_formula == nil
  while technologies[prefix .. level] ~= nil do
    local name, technology = prefix .. level, technologies[prefix .. level]
    if type(technology) == "table" and technology.max_level == "infinite" then
      return {technology=name, level=level, predecessor=predecessor, owned=false, finite=finite,
        legacy_compatible=false, infinite=technology}
    end
    local ending, effect = finite_stage(technology, name, level, predecessor, fail, spec.validate_effects)
    legacy_compatible = legacy_compatible and ending == level
      and integer(technology.unit.count) and technology.unit.count_formula == nil
    last_count = count_at(technology, ending, evaluate, fail)
    finite[#finite + 1] = {name=name, max_level=ending}
    previous, last, last_level, value = last or previous, technology, level, effect
    if ending + 1 >= MAX_LEVEL then fail(name, "no representable continuation level") end
    predecessor, level = name, ending + 1
  end
  local previous_count
  if level - 1 > last_level then previous_count = count_at(last, level - 2, evaluate, fail)
  elseif type(previous) == "table" and type(previous.unit) == "table" then
    previous_count = count_at(previous, last_level - 1, evaluate, fail)
  else fail(predecessor, "missing preceding research cost") end
  return {technology=prefix .. level, level=level, predecessor=predecessor, owned=true, finite=finite,
    legacy_compatible=legacy_compatible and #last.effects == 1, terminal=last, penultimate=previous,
    value=value, last_count=last_count, previous_count=previous_count, research_time=last.unit.time}
end

return M
