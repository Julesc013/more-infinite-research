-- The published Lab manufacturing route has one named native recipe.
local automatic = require("compatibility.automatic_productivity")
local target = require("platform.target")

local M = {}
local FAMILY = "research_auto_lab"
M.definition = {
  id = automatic.lab_technology_id, key = FAMILY, family = FAMILY, kind = "productivity",
  science = "science_automation_logistic_chemical_production", prerequisites = {},
  effects = {{recipe="lab", scale=1}},
  icon = "__base__/graphics/icons/lab.png", icon_size = 64,
  overlay = "__core__/graphics/icons/technology/constants/constant-recipe-productivity.png",
  localised_name = {"", "Lab manufacturing productivity"},
  localised_description = {"technology-description.more-infinite-research.recipe_productivity"},
  order = "p[research_auto_lab]",
}

function M.admits(raw)
  local recipe = raw.recipe and raw.recipe.lab
  local item = raw.item and raw.item.lab
  local lab = raw.lab and raw.lab.lab
  if not (recipe and recipe.allow_productivity == true and item and item.place_result == "lab"
      and lab and type(lab.inputs) == "table") then return false end
  local product = type(recipe.results) == "table" and #recipe.results == 1 and recipe.results[1]
  if type(product) ~= "table" or product.type ~= "item" or product.name ~= "lab"
      or (product[target.recipe_probability] or 1) ~= 1 or product.shared_probability ~= nil then return false end

  local inputs = {}
  for _, name in ipairs(lab.inputs) do inputs[name] = true end
  for _, name in ipairs(require("compatibility.modern_catalogue").science_names(M.definition.science)) do
    local pack = (raw.tool and raw.tool[name]) or raw.item[name]
    if not (inputs[name] and pack and raw.technology and raw.technology[name]) then
      return false
    end
  end
  local targets = require("compatibility.product_targets")
  local binding = {family=M.definition.family, weight=1, products={{type="item", name="lab"}},
    require_productivity_permission=true}
  return #targets.collect({lab=recipe}, targets.prepare({binding})).targets == 1
end

return M
