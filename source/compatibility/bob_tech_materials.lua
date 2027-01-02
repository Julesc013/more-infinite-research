-- Exact F210 BobTech material constructor.  It validates three named
-- stage pairs and their direct owner bindings before returning fresh MIR
-- technologies.  It neither discovers alternative routes nor inspects a
-- foreign technology graph.
local stages = require("research.material_stages")
local DEFINITIONS = require("research.bob_tech_materials")
local target = require("platform.target")
local ordinary_rows = require("compatibility.ordinary_rows")

local M = {}

local function fail(message)
  error("MIR5 F210 BobTech material catalogue: " .. message, 3)
end

function M.applies(active_mods)
  return require("compatibility.bob_tech_profile").applies(active_mods)
end

local function exact_names(actual, expected)
  if type(actual) ~= "table" or #actual ~= #expected then return false end
  for index, name in ipairs(expected) do if actual[index] ~= name then return false end end
  return true
end

local function maximum_productivity_matches(actual, expected)
  -- F210's omitted RecipePrototype ceiling is 3; native dumps materialize it.
  -- Compare that effective value without mutating the upstream recipe.
  if actual == nil then actual = 3 end
  return actual == expected
end

local function owner_matches(owner, route)
  if type(owner) ~= "table" or owner.enabled == false
      or not exact_names(owner.prerequisites or {}, route.owner_prerequisites)
      or not ordinary_rows.matches(type(owner.unit) == "table" and owner.unit.ingredients or nil, route.owner_science) then
    return false
  end
  local matches = 0
  for _, effect in ipairs(owner.effects or {}) do
    if effect.recipe == route.recipe then
      if effect.type ~= "unlock-recipe" then return false end
      matches = matches + 1
    end
  end
  return matches == 1
end

-- One exact route check serves both selectors. The published BobTech
-- caller keeps its strict failure policy and the combined caller may decline.
function M.route_problem(raw, definition, early_only)
  if type(raw) ~= "table" or type(raw.item) ~= "table" or type(raw.recipe) ~= "table"
      or type(raw.technology) ~= "table" then
    return "named F210 BobTech raw prototypes are unavailable"
  end
  local item = raw.item[definition.item]
  -- The emitted technology retains the authored definition icon. Native item
  -- presentation is not consumed by this named recipe/owner contract.
  if type(item) ~= "table" then
    return definition.item .. " is unavailable"
  end
  for _, route in ipairs(definition.routes) do
    local recipe = raw.recipe[route.recipe]
    if type(recipe) ~= "table" then return route.recipe .. " changed: recipe is absent" end
    if not ordinary_rows.matches(recipe.ingredients, route.ingredients) then
      return route.recipe .. " changed: ingredients"
    end
    if not ordinary_rows.matches(recipe.results, route.results, target.productivity_ignores_stats == true) then
      return route.recipe .. " changed: results"
    end
  end
  for _, stage in ipairs({definition.early, definition.continuation}) do
    if stage and (not early_only or stage == definition.early) then
      for _, prerequisite in ipairs(stage.prerequisites) do
        if prerequisite ~= definition.early.id and raw.technology[prerequisite] == nil then
          return stage.id .. " has missing prerequisite " .. prerequisite
        end
      end
    end
  end
  -- All native references and both yield vectors survive. A disabled
  -- holder can keep paid effects if only the unlock or permission changed.
  for _, route in ipairs(definition.routes) do
    local recipe = raw.recipe[route.recipe]
    if not maximum_productivity_matches(recipe.maximum_productivity, route.maximum_productivity) then
      return route.recipe .. " changed: maximum_productivity is " .. tostring(recipe.maximum_productivity)
        .. ", expected effective " .. tostring(route.maximum_productivity), true
    end
    if recipe.enabled ~= false or recipe.hidden == true or recipe.allow_productivity ~= true then
      return route.recipe .. " changed: availability or productivity flags", true
    end
    if not owner_matches(raw.technology[route.owner], route) then
      return route.owner .. " no longer owns " .. route.recipe, true
    end
  end
end

function M.technologies(values, raw, active_mods)
  if not M.applies(active_mods) then return {} end
  local streams = {}
  for index, definition in ipairs(DEFINITIONS) do
    local problem = M.route_problem(raw, definition)
    if problem then fail(problem) end
    streams[index] = stages.stream(values, definition.key, fail)
  end
  local output = {}
  for index, definition in ipairs(DEFINITIONS) do
    local stream = streams[index]
    output[#output + 1] = stages.technology(definition, definition.early, stream, fail)
    output[#output + 1] = stages.technology(definition, definition.continuation, stream, fail)
  end
  return output
end

-- SIF can retire the white pack entirely. Enforce this unlock only when
-- the shared science policy kept the gate in the final research contract.
function M.check_science(materials, raw)
  local name = "space-science-pack"
  local unlock, recipe = raw.technology[name], raw.recipe[name]
  if unlock.enabled ~= false and not unlock.hidden and not (recipe and recipe.hidden) then return end
  for _, row in ipairs(materials) do
    for _, prerequisite in ipairs(row.prerequisites) do
      if prerequisite == name then
        stages.withhold_science(row, name)
        break
      end
    end
  end
end

return M
