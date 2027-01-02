-- Pure formatting for the published exponential research-cost model.
-- This module has no catalogue or prototype-world dependency so a reduced
-- target can share the exact formula without loading the modern catalogue.
local M = {}

local function finite(value)
  return type(value) == "number" and value == value and value > -math.huge and value < math.huge
end

local function number_text(value)
  assert(finite(value) and value >= 0,
    "MIR invalid research cost value")
  if value == math.floor(value) then return tostring(math.floor(value)) end
  return string.format("%.15g", value)
end

local function curve(first_level, base, increment, growth, growth_text)
  local entry = number_text(base)
  if increment == 0 and growth == 1 then return entry end
  local offset = "(L-" .. first_level .. ")"
  if increment ~= 0 then
    entry = entry .. "+" .. number_text(increment) .. "*" .. offset
    if growth == 1 then return entry end
    entry = "(" .. entry .. ")"
  end
  return entry .. "*" .. (growth_text or number_text(growth)) .. "^" .. offset
end

function M.cost(base, increment, growth)
  assert(base >= 1 and increment >= 0 and growth >= 1 and growth <= 1000, "MIR invalid research cost bounds")
  return curve(1, base, increment, growth)
end

-- Callers provide a resolved positive time and detached science ingredients.
function M.level_one_unit(stream, time, ingredients)
  return {
    count_formula = M.cost(stream.base_cost, stream.linear_increment, stream.growth_factor),
    time = time,
    ingredients = ingredients,
  }
end

-- A new curve is anchored at the first purchasable level. A caller with an
-- existing native owner must establish its authority separately. Never infer
-- an old payment or choose a baseline from the version of a save.
local fields = {entry=true, growth=true, increment=true, time=true, enabled=true, max_level=true}
local function apply(row, layer, source)
  assert(type(layer) == "table" and getmetatable(layer) == nil, "MIR invalid price " .. source)
  for field, value in pairs(layer) do
    assert(fields[field], "MIR unknown research price field")
    row[field], row.source[field] = value, source
  end
end

local function positive_count(value)
  return finite(value) and value >= 1 and value <= 4294967295
end

function M.resolve_curve(first_level, defaults, overrides, prior, imported)
  assert(positive_count(first_level) and first_level < 4294967295 and first_level % 1 == 0,
    "MIR invalid first_level")
  local row = {first_level=first_level, source={}}
  apply(row, defaults, "default")
  if overrides ~= nil then apply(row, overrides, "override") end
  if imported ~= nil then apply(row, imported, "import") end
  if row.entry == "last" or row.entry == "last-ratio" or row.growth == "last-ratio" then
    assert(first_level > 1 and type(prior) == "table" and positive_count(prior.last),
      "MIR missing or invalid predecessor last count")
    if row.entry == "last" then row.entry = prior.last end
    if row.entry == "last-ratio" or row.growth == "last-ratio" then
      assert(first_level > 2 and positive_count(prior.previous), "MIR missing or invalid predecessor previous count")
      local ratio = math.max(1, prior.last / prior.previous)
      if row.entry == "last-ratio" then row.entry = prior.last * ratio end
      if row.growth == "last-ratio" then row.growth = ratio end
    end
  end
  assert(positive_count(row.entry), "MIR invalid research entry")
  assert(finite(row.increment) and row.increment >= 0 and row.increment <= 4294967295, "MIR invalid research increment")
  assert(finite(row.growth) and row.growth >= 1 and row.growth <= 1000, "MIR invalid research growth")
  assert(finite(row.time) and row.time >= 1/60 and row.time <= 3600000, "MIR invalid research time")
  assert(type(row.enabled) == "boolean", "MIR invalid research enabled")
  local cap = row.max_level
  assert(cap == 0 or finite(cap) and cap >= first_level and cap < 4294967295 and cap % 1 == 0, "MIR invalid research max_level")
  row.formula = curve(first_level, row.entry, row.increment, row.growth)
  return row
end

local function legacy_six(value)
  assert(finite(value) and value >= 0,
    "MIR invalid continuation cost value")
  local text = string.format("%.6g", value)
  local number = tonumber(text)
  assert(number ~= nil, "MIR invalid continuation formula value")
  return number, text
end

-- Exact formatting for the named historical base-continuation shape.  Its
-- base coefficient belongs to L=1; a zero setting inherits that coefficient
-- from the finite predecessor.  This remains separate from `cost`, whose
-- native model starts at L=1 without a predecessor.
local function unpayable(decline)
  local reason = "first research price is not payable; reduce its base cost or growth setting"
  if decline then decline(reason) end
  error("MIR native continuation " .. reason, 3)
end

function M.continuation(stream, first_level, predecessor_count, previous_count, require_payable, decline)
  assert(type(stream) == "table", "MIR continuation stream is required")
  assert(finite(first_level) and first_level == math.floor(first_level) and first_level >= 2,
    "MIR invalid continuation first level")
  assert(finite(predecessor_count) and predecessor_count > 0
      and finite(previous_count) and previous_count > 0,
    "MIR invalid continuation predecessor costs")
  local base, increment, growth = stream.base_cost, stream.linear_increment, stream.growth_factor
  assert(finite(base) and base >= 0 and finite(increment) and increment >= 0 and finite(growth) and growth >= 0,
    "MIR invalid continuation settings")

  if growth == 0 then growth = predecessor_count / previous_count end
  if growth < 1 then growth = 1 end
  if base == 0 then
    base = predecessor_count / (growth ^ (first_level - 2))
    if require_payable and base == 0 then unpayable(decline) end
  end
  assert(base > 0 and base < math.huge, "MIR invalid inherited continuation base")

  local legacy_base = legacy_six(base)
  local legacy_growth, growth_text = legacy_six(growth)
  local first_count = legacy_base * (legacy_growth ^ (first_level - 1))
  -- A newly selected successor may begin far beyond the authored tier.
  -- Native research_unit_count is a uint32; do not silently publish a new
  -- first level whose requested price cannot be represented. Existing
  -- authored/named economics retain the historical formatting contract.
  if require_payable and (not finite(first_count) or first_count < 1 or first_count > 4294967295) then
    unpayable(decline)
  end
  return curve(first_level, first_count, increment, legacy_growth, growth_text)
end

return M
