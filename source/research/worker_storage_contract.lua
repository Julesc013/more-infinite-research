-- Canonical fingerprint for an infinite worker-storage research prototype.
-- Both the paused predecessor and the destination use this to attest its terms.
local M = {}
local MAX = 4294967295
local VERSION = "worker-storage-1"

function M.finite(value)
  return type(value) == "number" and value == value and value > -math.huge and value < math.huge
end
local function atom(value)
  local text = type(value) == "number" and string.format("%.17g", value) or value
  assert(type(text) == "string", "MIR worker recovery contract scalar is invalid")
  return #text .. ":" .. text
end

-- A bounded exact native contract, not a reconstruction of previous settings.
-- Names/presentation/force flags differ deliberately; all gameplay fields below
-- must match before transfer and remain identical on the protected holder.
function M.fingerprint(prototype, omitted_hidden_is_false)
  assert(prototype and prototype.level == 4 and prototype.max_level == MAX,
    "MIR worker recovery requires an infinite native level4 contract")
  local effects = prototype.effects
  assert(type(effects) == "table" and #effects == 1, "MIR worker recovery requires the authored worker effect")
  local effect = effects[1]
  assert(type(effect) == "table", "MIR worker recovery effect contract is invalid")
  local hidden = effect.hidden
  -- F200's runtime TechnologyModifier omits hidden. Its absence represents
  -- false; F210 requires the boolean. Never change the native effect table.
  if hidden == nil and omitted_hidden_is_false then hidden = false end
  assert(effect.type == "worker-robot-storage"
    and M.finite(effect.modifier) and effect.modifier >= 0 and type(hidden) == "boolean",
    "MIR worker recovery effect contract is invalid")
  for key in pairs(effect) do
    assert(key == "type" or key == "modifier" or key == "hidden", "MIR worker recovery effect has an unsupported field")
  end
  local ingredients = prototype.research_unit_ingredients
  assert(type(ingredients) == "table" and #ingredients > 0 and #ingredients <= 32,
    "MIR worker recovery science contract is invalid")
  assert(type(prototype.ignore_tech_cost_multiplier) == "boolean", "MIR worker recovery map-price contract is unavailable")
  local out = {VERSION, atom(effect.type), atom(effect.modifier), tostring(hidden),
    tostring(prototype.ignore_tech_cost_multiplier)}
  local formula = prototype.research_unit_count_formula
  if formula ~= nil then
    assert(type(formula) == "string" and #formula > 0 and #formula <= 1024,
      "MIR worker recovery formula contract is invalid")
    out[#out + 1], out[#out + 2] = "formula", atom(formula)
  else
    local count = prototype.research_unit_count
    assert(M.finite(count) and count > 0 and count % 1 == 0, "MIR worker recovery count contract is invalid")
    out[#out + 1], out[#out + 2] = "count", atom(count)
  end
  local energy = prototype.research_unit_energy
  assert(M.finite(energy) and energy > 0, "MIR worker recovery time contract is invalid")
  out[#out + 1], out[#out + 2] = atom(energy), atom(#ingredients)
  local seen = {}
  for _, ingredient in ipairs(ingredients) do
    assert(type(ingredient) == "table" and type(ingredient.name) == "string"
      and ingredient.name ~= "" and not seen[ingredient.name]
      and M.finite(ingredient.amount) and ingredient.amount > 0 and ingredient.amount % 1 == 0,
      "MIR worker recovery science entry is invalid")
    for key in pairs(ingredient) do
      assert(key == "name" or key == "amount", "MIR worker recovery science has an unsupported field")
    end
    seen[ingredient.name] = true
    out[#out + 1], out[#out + 2] = atom(ingredient.name), atom(ingredient.amount)
  end
  local names = {}
  for key, prerequisite in pairs(prototype.prerequisites or {}) do
    local name = type(key) == "string" and key or prerequisite and prerequisite.name
    assert(type(name) == "string" and name ~= "" and #names < 32,
      "MIR worker recovery prerequisite contract is invalid")
    names[#names + 1] = name
  end
  table.sort(names)
  out[#out + 1] = atom(#names)
  for _, name in ipairs(names) do out[#out + 1] = atom(name) end
  return table.concat(out, "|")
end

local prefix = VERSION .. "|" .. atom("worker-robot-storage") .. "|"

local function read_atom(value, start)
  if not start then return nil end
  local colon = value:find(":", start, true)
  if not colon or colon - start > 4 then return nil end
  local length = value:sub(start, colon - 1)
  if not length:match("^%d+$") then return nil end
  local finish = colon + tonumber(length)
  if finish == colon or value:sub(finish + 1, finish + 1) ~= "|" then return nil end
  return value:sub(colon + 1, finish), finish + 2
end

local function science_frame(value)
  if type(value) ~= "string" or #value > 8192 or value:sub(1, #prefix) ~= prefix then return nil end
  local _, start = read_atom(value, #prefix + 1) -- Modifier.
  for _ = 1, 3 do -- Hidden, map-price flag and price kind.
    local separator = start and value:find("|", start, true)
    if not separator then return nil end
    start = separator + 1
  end
  _, start = read_atom(value, start) -- Price.
  _, start = read_atom(value, start) -- Energy.
  local size, cursor = read_atom(value, start)
  if not size or not size:match("^%d+$") then return nil end
  local count = tonumber(size)
  if count < 1 or count > 32 then return nil end
  local header, packs = value:sub(1, cursor - 1), {}
  for _ = 1, count do
    local name, amount
    name, cursor = read_atom(value, cursor)
    amount, cursor = read_atom(value, cursor)
    if not amount or packs[name] ~= nil then return nil end
    packs[name] = amount
  end
  return header, packs, value:sub(cursor)
end

-- Preserve every published fingerprint byte. Across native observations only
-- the positions of complete science terms may differ. Other terms, including
-- price, energy, effect and prerequisites, still compare as before.
function M.same_terms(left, right)
  if left == right then return true end
  local left_header, left_packs, left_suffix = science_frame(left)
  local right_header, right_packs, right_suffix = science_frame(right)
  if not left_header or left_header ~= right_header or left_suffix ~= right_suffix then return false end
  for name, amount in pairs(left_packs) do
    if right_packs[name] ~= amount then return false end
  end
  return true
end

return M
