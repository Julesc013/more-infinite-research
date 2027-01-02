local M = {}
local catalogue = require("research.catalogue")
local cost = require("research.cost")
local generator = require("research.generator")
local BASE_ICON = "__base__/graphics/icons/iron-gear-wheel.png"
local DEFAULT_RECIPE = "iron-gear-wheel"

-- The caller supplies an exclusively owned prototype and resolved positive cap.
-- Runtime still owns the limit; retaining infinity preserves earned research.
function M.apply_cap_presentation(output, maximum, setting_caption)
  output.show_levels_info = false
  output.localised_description = {"", output.localised_description or "", "\n",
    {setting_caption, output.localised_name}, ": ", tostring(maximum)}
end

local function gear_effects(binding, change)
  if binding == nil then
    return BASE_ICON, {{type = "change-recipe-productivity", recipe = DEFAULT_RECIPE, change = change}}
  end
  assert(type(binding) == "table" and getmetatable(binding) == nil,
    "MIR invalid gear binding")
  assert(type(binding.icon) == "string" and binding.icon ~= "",
    "MIR invalid gear binding icon")
  assert(type(binding.recipes) == "table" and getmetatable(binding.recipes) == nil,
    "MIR invalid gear binding recipes")
  local count = #binding.recipes
  assert(count > 0, "MIR gear binding has no recipes")
  for key in pairs(binding.recipes) do
    assert(type(key) == "number" and key >= 1 and key <= count and key == math.floor(key),
      "MIR gear binding recipes must be dense")
  end
  local effects = {}
  for index = 1, count do
    assert(type(binding.recipes[index]) == "string" and binding.recipes[index] ~= "",
      "MIR gear binding has an invalid recipe")
    -- Effects are new owned tables.  A provider's declaration must remain
    -- detached even when it supplies multiple recipe bindings.
    effects[index] = {type = "change-recipe-productivity", recipe = binding.recipes[index], change = change}
  end
  return binding.icon, effects
end

function M.gears(values, binding)
  local icon, effects = gear_effects(binding, values.effect_percent / 100)
  local output = generator.construct_native_technology(catalogue.gear_id(), {
    icons = {
      {icon = icon, icon_size = 64},
      {icon = "__core__/graphics/icons/technology/constants/constant-recipe-productivity.png",
        icon_size = 128, scale = 0.5, shift = {50, 50}, floating = true}
    },
    localised_name = {"technology-name.more-infinite-research.research_gears", {"item-name.iron-gear-wheel"}},
    localised_description = {"technology-description.more-infinite-research.recipe_productivity"},
    level = 1, max_level = "infinite",
    order = "p[research_gears]",
    prerequisites = {"automation-science-pack", "logistic-science-pack", "chemical-science-pack", "production-science-pack"},
    effects = effects,
    unit = cost.level_one_unit(values, values.research_time,
      {{"automation-science-pack", 1}, {"logistic-science-pack", 1}, {"chemical-science-pack", 1}, {"production-science-pack", 1}}),
    disabled = values.enabled == false,
  })
  if (values.max_level or 0) > 0 then
    M.apply_cap_presentation(output, values.max_level, "mod-setting-name.ips-max-level-stream")
  end
  return output
end

return M
