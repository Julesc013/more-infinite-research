-- One authored native holder for explicitly prepared default worker-storage4.
-- Data callers supply the ordinary MIR default, never a foreign prototype.
local M = {id="mir-worker-storage-preservation-4", canonical="worker-robots-storage-4"}
M.ordinary_default_id = "mir-worker-storage-default-4"
M.head_id = "mir-worker-storage-head-4"
M.provider_credit_id = "mir-worker-storage-provider-credit-4"
M.published517_se_id = "mir-worker-storage-published517-4"
M.prepared_paid_id = "mir-worker-storage-prepared-paid-4"
local target = require("platform.target")
local MAX = 4294967295

-- Old saves can come from a qualified patch below the current package minimum.
M.minimum_source_base = {f200="2.0.77", f210="2.1.23"}

-- Exact historical vectors. These also constrain the successor prototypes
-- admitted by the corresponding save transitions.
local ARCHIVED_WORKER_SCIENCE = {
  base = {"automation-science-pack", "logistic-science-pack", "chemical-science-pack",
    "production-science-pack", "utility-science-pack"},
  space_age = {"automation-science-pack", "logistic-science-pack", "chemical-science-pack",
    "production-science-pack", "utility-science-pack", "electromagnetic-science-pack"},
  f200_se = {"automation-science-pack", "logistic-science-pack", "chemical-science-pack",
    "production-science-pack", "se-rocket-science-pack", "se-material-science-pack-1", "space-science-pack"},
}
-- These observed startup values recur in the historical default contracts.
-- Keep them independent of the current settings defaults.
M.archived_default_work = {
  settings={enabled=true, base_cost=200, linear_increment=0, growth_factor=1.5, research_time=60, effect_percent=1},
  formula="675*1.5^(L-4)", energy=3600, modifier=1, ignore_map_price=false,
  profiles={
    base={cap=0},
    space_age={cap=0},
    f200_se={cap=10, visible_effect=true, prerequisites={"worker-robots-storage-3"}},
  },
}
-- Historical native worker contracts. Paid admission needs the complete
-- archived mod selection, because an extra mod could have changed the old price.
M.archived_default_profiles = {
  ["3.1.9"] = {
    edition="f210", base="2.1.24", paid=false,
    mods={["recipe-tweaker"]="0.2.2", glib="0.2.3"},
    preserved_technology="mir-auto-prod-manufacturing-assembling-machine-1",
  },
  ["4.7.20002"] = {edition="f200", base="2.0.77", paid=true, mods={}},
  ["4.6.21000"] = {
    edition="f210", base="2.1.23", paid=true,
    mods={
      Krastorio2="2.1.4", ["Krastorio2-spaced-out"]="2.0.19",
      Krastorio2Assets="2.1.0", Krastorio2MenuSimulations="2.1.0",
      ["k2so-assets"]="1.0.7", flib="0.17.2",
      ["xy-k2so-enhancements-nulls-fork"]="0.8.3",
    },
  },
}
local PUBLISHED517_SE_PREREQUISITES = {
  -- Preserve the native direct prerequisite set, not the authored row's
  -- redundant earlier level. The retained native saved contract names two.
  "utility-science-pack", "worker-robots-storage-3",
}
local PUBLISHED517_SE_TERMS = {
  formula="675*1.5^(L-4)", seconds=60, modifier=1, ignore_map_price=false,
}
local function copy(value)
  if type(value) ~= "table" then return value end
  local out = {}
  for key, item in pairs(value) do out[key] = copy(item) end
  return out
end

function M.prototype(authored)
  assert(type(authored) == "table" and authored.name == M.canonical
    and authored.level == 4 and authored.max_level == "infinite", "MIR worker recovery requires its authored default4")
  local out = copy(authored)
  -- Empty/new/reset forces must not acquire another research option. The
  -- preparation command alone restores an unfinished source's native flags.
  out.name, out.hidden, out.enabled, out.visible_when_disabled = M.id, true, false, false
  out.order = "zz[mir-worker-storage-preservation]"
  return out
end

-- Profiles which do not expose the MIR default worker stream have no recovery
-- contract to continue. Keep the stable native identity empty without adding
-- removed Base prerequisites/sciences to that profile. Its deliberately
-- different work contract cannot admit an invested prepared default save.
function M.uninvested(authored, science)
  assert(type(science) == "string" and science ~= "", "MIR worker recovery needs an admitted science input")
  local out = M.prototype(authored)
  out.enabled, out.prerequisites = false, {}
  out.unit = {count=1, time=1, ingredients={{science, 1}}}
  return out
end

-- This native level owner stays available independently of the provider's
-- science. Only an authenticated removal may grant a level.
function M.provider_credit(authored, science)
  local out = M.uninvested(authored, science)
  out.name = M.provider_credit_id
  out.effects = {{type="worker-robot-storage", modifier=1}}
  out.ignore_tech_cost_multiplier = true
  return out
end

local function finite(value)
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
function M.fingerprint(prototype)
  assert(prototype and prototype.level == 4 and prototype.max_level == MAX,
    "MIR worker recovery requires an infinite native level4 contract")
  local effects = prototype.effects
  assert(type(effects) == "table" and #effects == 1, "MIR worker recovery requires the authored worker effect")
  local effect = effects[1]
  assert(type(effect) == "table", "MIR worker recovery effect contract is invalid")
  local hidden = effect.hidden
  -- F200's runtime TechnologyModifier omits hidden. Its absence represents
  -- false; F210 requires the boolean. Never change the native effect table.
  if hidden == nil and target.id == "f200" then hidden = false end
  assert(effect.type == "worker-robot-storage"
    and finite(effect.modifier) and effect.modifier >= 0 and type(hidden) == "boolean",
    "MIR worker recovery effect contract is invalid")
  for key in pairs(effect) do
    assert(key == "type" or key == "modifier" or key == "hidden", "MIR worker recovery effect has an unsupported field")
  end
  local ingredients = prototype.research_unit_ingredients
  assert(type(ingredients) == "table" and #ingredients > 0 and #ingredients <= 32,
    "MIR worker recovery science contract is invalid")
  assert(type(prototype.ignore_tech_cost_multiplier) == "boolean", "MIR worker recovery map-price contract is unavailable")
  local out = {"worker-storage-1", atom(effect.type), atom(effect.modifier), tostring(hidden),
    tostring(prototype.ignore_tech_cost_multiplier)}
  local formula = prototype.research_unit_count_formula
  if formula ~= nil then
    assert(type(formula) == "string" and #formula > 0 and #formula <= 1024,
      "MIR worker recovery formula contract is invalid")
    out[#out + 1], out[#out + 2] = "formula", atom(formula)
  else
    local count = prototype.research_unit_count
    assert(finite(count) and count > 0 and count % 1 == 0, "MIR worker recovery count contract is invalid")
    out[#out + 1], out[#out + 2] = "count", atom(count)
  end
  local energy = prototype.research_unit_energy
  assert(finite(energy) and energy > 0, "MIR worker recovery time contract is invalid")
  out[#out + 1], out[#out + 2] = atom(energy), atom(#ingredients)
  for _, ingredient in ipairs(ingredients) do
    assert(type(ingredient) == "table" and type(ingredient.name) == "string"
      and finite(ingredient.amount) and ingredient.amount > 0 and ingredient.amount % 1 == 0,
      "MIR worker recovery science entry is invalid")
    for key in pairs(ingredient) do
      assert(key == "name" or key == "amount", "MIR worker recovery science has an unsupported field")
    end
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

function M.matches_archived_science(value, profile)
  local names = ARCHIVED_WORKER_SCIENCE[profile]
  if not names or type(value) ~= "table" or #value ~= #names then return false end
  local seen = {}
  for _, ingredient in ipairs(value) do
    if type(ingredient) ~= "table" or type(ingredient.name) ~= "string" or ingredient.amount ~= 1
        or seen[ingredient.name] then return false end
    seen[ingredient.name] = true
  end
  for _, name in ipairs(names) do if not seen[name] then return false end end
  return true
end

function M.matches_native_prerequisites(value, names)
  local seen, count = {}, 0
  for key, prerequisite in pairs(value or {}) do
    local name = type(key) == "string" and key or type(prerequisite) == "table" and prerequisite.name
    if type(name) ~= "string" or seen[name] then return false end
    seen[name], count = true, count + 1
  end
  if count ~= #names then return false end
  for _, name in ipairs(names) do if not seen[name] then return false end end
  return true
end

-- This is an explicit, narrow historical work contract. It never derives an
-- old selection from arbitrary installed science: the caller first proves the
-- current F200 non-K2 SE row, then this projection names the one published
-- 5.0.20017 Base-five holder that may finish already-paid work.
function M.published517_se_contract(source)
  assert(source and source.name == M.canonical and source.level == 4 and source.max_level == MAX,
    "MIR published517 SE source contract is unavailable")
  assert(M.matches_archived_science(source.research_unit_ingredients, "f200_se")
      and M.matches_native_prerequisites(source.prerequisites, M.archived_default_work.profiles.f200_se.prerequisites),
    "MIR published517 SE current contract differs")
  M.fingerprint(source) -- Retain validation of the caller's complete current row.
  local ingredients, prerequisites = {}, {}
  for index, name in ipairs(ARCHIVED_WORKER_SCIENCE.base) do ingredients[index] = {name=name, amount=1} end
  for _, name in ipairs(PUBLISHED517_SE_PREREQUISITES) do prerequisites[name] = {name=name} end
  return M.fingerprint({level=4, max_level=MAX,
    effects={{type="worker-robot-storage", modifier=PUBLISHED517_SE_TERMS.modifier}},
    research_unit_count_formula=PUBLISHED517_SE_TERMS.formula,
    research_unit_energy=PUBLISHED517_SE_TERMS.seconds * 60, research_unit_ingredients=ingredients,
    prerequisites=prerequisites, ignore_tech_cost_multiplier=PUBLISHED517_SE_TERMS.ignore_map_price})
end

-- Compare only the caller's detached owned emissions. The projection uses
-- authored unit fields; it is not an observation of native saved research.
local function emitted_contract(row)
  assert(type(row) == "table" and row.name == M.canonical and type(row.unit) == "table")
  local effects, ingredients, prerequisites = copy(row.effects), {}, {}
  for _, effect in ipairs(effects) do
    if effect.hidden == nil and target.id == "f210" then effect.hidden = false end
  end
  for index, ingredient in ipairs(row.unit.ingredients) do
    ingredients[index] = {name=ingredient[1], amount=ingredient[2]}
  end
  for _, name in ipairs(row.prerequisites or {}) do
    assert(type(name) == "string" and prerequisites[name] == nil)
    prerequisites[name] = {name=name}
  end
  return M.fingerprint({level=row.level, max_level=row.max_level == "infinite" and MAX or row.max_level,
    effects=effects, research_unit_count_formula=row.unit.count_formula, research_unit_count=row.unit.count,
    research_unit_energy=row.unit.time * 60, research_unit_ingredients=ingredients, prerequisites=prerequisites,
    ignore_tech_cost_multiplier=row.ignore_tech_cost_multiplier == true})
end

function M.matches_default(emitted, authored)
  local expected = emitted_contract(authored)
  local ok, actual = pcall(emitted_contract, emitted)
  return ok and actual == expected
end

local function owner_copy(value, stack)
  local kind = type(value)
  assert(kind == "table" or kind == "string" or kind == "boolean" or kind == "number",
    "MIR worker owner requires plain authored data")
  if kind == "number" then assert(finite(value), "MIR worker owner has a nonfinite value") end
  if kind ~= "table" then return value end
  stack = stack or {}
  assert(getmetatable(value) == nil and not stack[value], "MIR worker owner has a metatable or cycle")
  stack[value] = true
  local out = {}
  for key, item in pairs(value) do
    assert(type(key) == "string" or type(key) == "number" and finite(key), "MIR worker owner has an invalid key")
    out[key] = owner_copy(item, stack)
  end
  stack[value] = nil
  return out
end

local function owner_array(value, limit)
  assert(type(value) == "table" and #value <= limit, "MIR worker owner array is invalid")
  local count = 0
  for key in pairs(value) do
    assert(type(key) == "number" and key % 1 == 0 and key >= 1 and key <= #value,
      "MIR worker owner array is not dense")
    count = count + 1
  end
  assert(count == #value, "MIR worker owner array is not dense")
end

local function owner_source(authored, id)
  assert(type(authored) == "table" and authored.type == "technology"
    and authored.name == M.canonical
    and authored.level == 4 and authored.max_level == "infinite",
    "MIR worker owner requires authored infinite canonical4")
  for _, field in ipairs({"hidden", "enabled", "visible_when_disabled", "ignore_tech_cost_multiplier"}) do
    assert(authored[field] == nil or type(authored[field]) == "boolean", "MIR worker owner boolean is invalid")
  end
  owner_array(authored.effects, 1)
  assert(#authored.effects == 1 and type(authored.effects[1]) == "table"
    and authored.effects[1].type == "worker-robot-storage"
    and finite(authored.effects[1].modifier) and authored.effects[1].modifier >= 0,
    "MIR worker owner requires one authored nonnegative worker effect")
  local unit = authored.unit
  assert(type(unit) == "table" and finite(unit.time) and unit.time > 0
    and ((unit.count == nil and type(unit.count_formula) == "string" and unit.count_formula ~= "")
      or (unit.count_formula == nil and finite(unit.count) and unit.count > 0
        and unit.count < 18446744073709551616 and unit.count % 1 == 0)),
    "MIR worker owner unit contract is invalid")
  owner_array(unit.ingredients, 32)
  assert(#unit.ingredients > 0, "MIR worker owner requires science")
  for _, ingredient in ipairs(unit.ingredients) do
    owner_array(ingredient, 2)
    assert(#ingredient == 2 and type(ingredient[1]) == "string" and ingredient[1] ~= ""
      and finite(ingredient[2]) and ingredient[2] > 0 and ingredient[2] <= 65535 and ingredient[2] % 1 == 0,
      "MIR worker owner science entry is invalid")
  end
  owner_array(authored.prerequisites or {}, 32)
  local seen = {}
  for _, name in ipairs(authored.prerequisites or {}) do
    assert(type(name) == "string" and name ~= "" and name ~= authored.name and name ~= id and not seen[name],
      "MIR worker owner prerequisite is invalid")
    seen[name] = true
  end
  return owner_copy(authored)
end

function M.default_owner(authored)
  local out = owner_source(authored, M.ordinary_default_id)
  out.name, out.hidden = M.ordinary_default_id, false
  return out
end

local function historical_se_owner(authored, id, formula, science, prerequisites)
  local out = owner_source(authored, id)
  out.name, out.hidden, out.enabled, out.visible_when_disabled = id, true, false, false
  out.unit.count, out.unit.count_formula, out.unit.time = nil, formula, PUBLISHED517_SE_TERMS.seconds
  out.effects[1].modifier = PUBLISHED517_SE_TERMS.modifier
  out.ignore_tech_cost_multiplier = PUBLISHED517_SE_TERMS.ignore_map_price
  out.unit.ingredients, out.prerequisites = {}, copy(prerequisites)
  for index, name in ipairs(science) do out.unit.ingredients[index] = {name, 1} end
  return out
end

function M.published517_se_owner(authored)
  local out = historical_se_owner(authored, M.published517_se_id, PUBLISHED517_SE_TERMS.formula,
    ARCHIVED_WORKER_SCIENCE.base, PUBLISHED517_SE_PREREQUISITES)
  out.order = "zz[mir-worker-storage-published517]"
  return out
end

function M.prepared_paid_owner(authored, formula)
  assert(type(formula) == "string" and #formula > 0 and #formula <= 1024, "MIR prepared worker price is unavailable")
  local out = historical_se_owner(authored, M.prepared_paid_id, formula,
    ARCHIVED_WORKER_SCIENCE.f200_se, M.archived_default_work.profiles.f200_se.prerequisites)
  out.order = "zz[mir-worker-storage-prepared-paid]"
  return out
end

function M.matches_published517_se_owner(source, owner)
  local ok, matches = pcall(function()
    assert(owner and owner.name == M.published517_se_id and owner.level == 4 and owner.max_level == MAX)
    return M.fingerprint(owner) == M.published517_se_contract(source)
  end)
  return ok and matches
end

function M.head_debit(authored, modifier)
  local out = owner_source(authored, M.head_id)
  if modifier == nil then modifier = out.effects[1].modifier end
  assert(finite(modifier) and modifier >= 0, "MIR worker head debit requires a nonnegative scalar")
  -- Keep the earned debit in a native level. A finite researched flag does
  -- not preserve this negative worker effect through configuration loading.
  out.name, out.max_level = M.head_id, "infinite"
  out.hidden, out.enabled, out.visible_when_disabled = true, false, false
  out.effects[1].modifier = modifier == 0 and 0 or -modifier
  out.prerequisites = {}
  out.unit = {count=1, time=1, ingredients={{authored.unit.ingredients[1][1], 1}}}
  out.ignore_tech_cost_multiplier = true
  return out
end

-- The detached owner starts at the same native level and retains the entire
-- work contract. Public names and force flags confer no historical authority.
function M.matches_default_owner(source, owner)
  local source_ok, expected = pcall(function()
    assert(source and source.name == M.canonical and source.level == 4,
      "MIR worker canonical identity is invalid")
    return M.fingerprint(source)
  end)
  if not source_ok then return false, "canonical-fingerprint", expected end
  local owner_ok, actual = pcall(function()
    assert(owner and owner.name == M.ordinary_default_id and owner.level == 4 and owner.max_level == MAX,
      "MIR worker ordinary owner identity is invalid")
    return M.fingerprint(owner)
  end)
  if not owner_ok then return false, "owner-fingerprint", actual end
  if actual ~= expected then return false, "unequal-fingerprint" end
  return true
end

return M
