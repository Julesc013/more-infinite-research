-- Published conditional manufacturing routes each select one named native recipe.
local automatic = require("compatibility.automatic_productivity")
local target = require("platform.target")

local M = {}
local SCIENCE = "science_automation_logistic_chemical_production"

function M.definition(route)
  return {
    id = route.id, key = route.family, family = route.family, kind = "productivity",
    science = SCIENCE, prerequisites = {}, effects = {{recipe=route.recipe, scale=1}},
    icon = "__base__/graphics/icons/" .. route.icon_item .. ".png", icon_size = 64,
    overlay = "__core__/graphics/icons/technology/constants/constant-recipe-productivity.png",
    localised_name = {"", route.title},
    localised_description = {"technology-description.more-infinite-research.recipe_productivity"},
    order = "p[" .. route.family .. "]",
  }
end

local function admits_science(raw)
  local lab = raw.lab and raw.lab.lab
  if not (lab and type(lab.inputs) == "table" and raw.technology) then return false end
  local inputs = {}
  for _, name in ipairs(lab.inputs) do inputs[name] = true end
  for _, name in ipairs(require("compatibility.modern_catalogue").science_names(SCIENCE)) do
    local pack = (raw.tool and raw.tool[name]) or (raw.item and raw.item[name])
    if not (inputs[name] and pack and raw.technology[name]) then return false end
  end
  return true
end

local function admits_recipe(raw, route)
  local name = route.recipe
  local recipe = raw.recipe and raw.recipe[name]
  local item = raw.item and raw.item[name]
  local entities = raw[route.entity_type]
  if not (recipe and recipe.allow_productivity == true and item and item.place_result == name
      and entities and entities[name]) then return false end
  local product = type(recipe.results) == "table" and #recipe.results == 1 and recipe.results[1]
  if type(product) ~= "table" or product.type ~= "item" or product.name ~= name
      or (product[target.recipe_probability] or 1) ~= 1 or product.shared_probability ~= nil then return false end
  local targets = require("compatibility.product_targets")
  local binding = {family=route.family, weight=1, products={{type="item", name=name}},
    require_productivity_permission=true}
  return #targets.collect({[name]=recipe}, targets.prepare({binding})).targets == 1
end

function M.select(raw)
  local definitions = {}
  if not admits_science(raw) then return definitions end
  for _, route in ipairs(automatic.manufacturing_routes(target.id)) do
    if admits_recipe(raw, route) then definitions[#definitions + 1] = M.definition(route) end
  end
  return definitions
end

return M
