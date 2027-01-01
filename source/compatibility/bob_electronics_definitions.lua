-- Four ordinary Bob Electronics processes share a single native research shape.
-- Their named recipients and unlocks are authored, never inferred from colours
-- or from the other circuit families.
local M = {}

local EARLY = {
  owner = "electronics", science = "science_automation_logistic",
  base_cost = 200, linear_increment = 200, research_time = 30, effect_percent = 2,
  trigger = {type = "craft-item", item = "copper-plate", count = 10},
}
local ADVANCED = {
  owner = "bob-advanced-processing-unit", science = "science_automation_logistic_chemical_production",
  base_cost = 1000, linear_increment = 500, research_time = 60, effect_percent = 5,
  unlock_science = {
    ["automation-science-pack"] = 1, ["logistic-science-pack"] = 1,
    ["chemical-science-pack"] = 1, ["production-science-pack"] = 1,
  },
}
local PRODUCTS = {
  {key = "wooden_board", recipe = "bob-wooden-board", icon = "wooden-board", progression = EARLY,
    ingredients = {wood = 1}},
  {key = "basic_circuit_board", recipe = "bob-basic-circuit-board", icon = "basic-circuit-board", progression = EARLY,
    ingredients = {["bob-wooden-board"] = 1, ["copper-cable"] = 3}},
  {key = "multi_layer_circuit_board", recipe = "bob-multi-layer-circuit-board", icon = "multi-layer-circuit-board",
    progression = ADVANCED, ingredients = {["bob-fibreglass-board"] = 1, ["copper-plate"] = 2, ["bob-gold-plate"] = 2},
    fluids = {["angels-liquid-ferric-chloride-solution"] = 10}},
  {key = "advanced_processing_unit", recipe = "bob-advanced-processing-unit", icon = "electronic-processing-board",
    progression = ADVANCED, ingredients = {["bob-multi-layer-circuit-board"] = 1,
      ["bob-basic-electronic-components"] = 6, ["bob-electronic-components"] = 6,
      ["bob-integrated-electronics"] = 8, ["bob-processing-electronics"] = 4, ["bob-solder"] = 6}},
}

local function product_label(recipe)
  return {"", {"description.productivity-bonus"}, ": ", {"item-name." .. recipe}}
end

function M.definitions(active, target)
  if (target.id ~= "f200" and target.id ~= "f210")
      or type(active) ~= "table" or active.bobelectronics == nil then return {} end
  local f200 = target.id == "f200" and require("compatibility.bob_angel_f200_combined_profile").applies(active)
  local f210 = target.id == "f210" and require("compatibility.bob_angel_f210_profile").applies(active)
  local offered = f200 or f210
  local definitions = {}
  for _, product in ipairs(PRODUCTS) do
    local family = "research_bob_" .. product.key
    local progression = product.progression
    definitions[#definitions + 1] = {
      id = "recipe-prod-" .. family .. "-1", key = family, family = family,
      recipe = product.recipe, owner = progression.owner, trigger = progression.trigger,
      unlock_science = progression.unlock_science,
      kind = "productivity", science = progression.science, prerequisites = {progression.owner}, available = offered,
      order = "p[" .. family .. "]", setting_order = "b-100-bob-electronics-productivity-" .. family .. "-",
      icon = offered and "__bobelectronics__/graphics/icons/" .. product.icon .. ".png"
        or "__base__/graphics/icons/advanced-circuit.png", icon_size = 64,
      overlay = "__core__/graphics/icons/technology/constants/constant-recipe-productivity.png",
      localised_name = product_label(product.recipe),
      localised_description = {"technology-description.more-infinite-research.recipe_productivity"},
      effects = {{recipe = product.recipe, scale = 1}},
      ingredients = product.ingredients, fluids = product.fluids,
      tuning = {
        enabled = true, max_level = 0, growth_factor = 1,
        base_cost = progression.base_cost, linear_increment = progression.linear_increment,
        research_time = progression.research_time, effect_percent = progression.effect_percent,
      },
    }
  end
  return definitions, offered
end

return M
