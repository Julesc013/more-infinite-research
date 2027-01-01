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

function M.definitions(active, target)
  if type(active) ~= "table" or active.bobelectronics == nil then return {} end
  local f200 = target.id == "f200" and require("compatibility.bob_angel_f200_combined_profile").applies(active)
  local f210 = target.id == "f210" and require("compatibility.bob_angel_f210_profile").applies(active)
  if not f200 and not f210 then return {} end
  local definitions = {}
  for _, product in ipairs(PRODUCTS) do
    local family = "research_bob_" .. product.key
    local progression = product.progression
    definitions[#definitions + 1] = {
      id = "recipe-prod-" .. family .. "-1", key = family, family = family,
      recipe = product.recipe, owner = progression.owner, trigger = progression.trigger,
      kind = "productivity", science = progression.science, prerequisites = {progression.owner},
      order = "p[" .. family .. "]", setting_order = "b-100-bob-electronics-productivity-" .. family .. "-",
      icon = "__bobelectronics__/graphics/icons/" .. product.icon .. ".png", icon_size = 64,
      overlay = "__core__/graphics/icons/technology/constants/constant-recipe-productivity.png",
      localised_name = {"", {"description.productivity-bonus"}, ": ", {"item-name." .. product.recipe}},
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
  return definitions
end

local function enabled(value)
  return value == nil or value == true
end

local function positive(value)
  return type(value) == "number" and value > 0 and value < math.huge
end

local function owns_unlock(owner, recipe)
  if type(owner) ~= "table" or not enabled(owner.enabled) or not (owner.hidden == nil or owner.hidden == false) then
    return false
  end
  local unlocks = 0
  for _, effect in ipairs(type(owner.effects) == "table" and owner.effects or {}) do
    if type(effect) == "table" and effect.type == "unlock-recipe" and effect.recipe == recipe then
      unlocks = unlocks + 1
    end
  end
  return unlocks == 1
end

local function has_research_cost(technology)
  local unit = technology.unit
  return type(unit) == "table" and positive(unit.time)
    and ((positive(unit.count) and unit.count % 1 == 0 and unit.count_formula == nil)
      or (unit.count == nil and type(unit.count_formula) == "string" and unit.count_formula:find("%S") ~= nil))
end

local function researchable(technology, trigger, science, context)
  if trigger == nil then
    return technology.research_trigger == nil and has_research_cost(technology)
      and science.existing_research_inputs_supported(technology, context)
  end
  local actual = technology.research_trigger
  if technology.unit ~= nil or type(actual) ~= "table" or actual.type ~= trigger.type
      or actual.item ~= trigger.item or actual.count ~= trigger.count
      or type(context.raw.item[trigger.item]) ~= "table" then return false end
  for _, name in ipairs(technology.prerequisites or {}) do
    local prerequisite = context.raw.technology[name]
    if type(prerequisite) ~= "table" or not enabled(prerequisite.enabled)
        or prerequisite.hidden == true then return false end
  end
  return true
end

local function same_inputs(ingredients, definition)
  local seen, count, expected = {}, 0, 0
  for _ in pairs(definition.ingredients) do expected = expected + 1 end
  for _ in pairs(definition.fluids or {}) do expected = expected + 1 end
  for _, ingredient in ipairs(type(ingredients) == "table" and ingredients or {}) do
    if type(ingredient) ~= "table" or type(ingredient.name) ~= "string" then return false end
    local names = ingredient.type == "item" and definition.ingredients
      or ingredient.type == "fluid" and definition.fluids
    if not names or names[ingredient.name] == nil or names[ingredient.name] ~= ingredient.amount
        or seen[ingredient.name] then return false end
    seen[ingredient.name], count = true, count + 1
  end
  return count == expected
end

local function one_product(products, name)
  local first = type(products) == "table" and products[1]
  if type(first) ~= "table" or #products ~= 1 or first.type ~= "item" or first.name ~= name
      or first.amount ~= 1 or first.amount_min ~= nil or first.amount_max ~= nil then return false end
  local shared = first.shared_probability
  return (first.probability == nil or first.probability == 1)
    and (first.independent_probability == nil or first.independent_probability == 1)
    and (shared == nil or type(shared) == "table" and shared.min == 0 and shared.max == 1)
    and (first.extra_count_fraction == nil or first.extra_count_fraction == 0)
    and (first.ignored_by_productivity == nil or first.ignored_by_productivity == 0)
    and (first.ignored_by_stats == nil or first.ignored_by_stats == 0)
end

-- Scan only the four named ordinary recipes. The shared selector checks
-- typed productive output, ignored quantities, probability and recycling.
function M.preflight(definitions, raw, science, context, catalogue)
  local collector = require("compatibility.product_targets")
  local candidates, bindings = {}, {}
  for _, definition in ipairs(definitions) do
    local recipe = definition.recipe
    candidates[recipe] = raw.recipe[recipe]
    bindings[#bindings + 1] = {
      family = definition.family, weight = 1, products = {{type = "item", name = recipe}},
      reject_explicit_productivity_denial = true,
    }
  end
  local matches = collector.collect(candidates, collector.prepare(bindings)).by_family
  local configured_cap
  if context.options["mir-prototype-productivity-cap"] ~= "engine-default" then
    configured_cap = require("overrides.prototype_limits").productivity_cap(context.options)
  end
  local refusals = {}
  for _, definition in ipairs(definitions) do
    local name = definition.recipe
    local recipe, item, owner = candidates[name], raw.item[name], raw.technology[definition.owner]
    local cap = configured_cap or recipe and recipe.maximum_productivity or 3
    local match = matches[definition.family]
    if type(item) ~= "table" then
      refusals[definition.id] = "missing ordinary item " .. name
    elseif not match or #match ~= 1 or match[1].recipe ~= name or recipe.name ~= name
        or not one_product(recipe.results, name) then
      refusals[definition.id] = "ordinary recipe no longer yields one productive item " .. name
    elseif not same_inputs(recipe.ingredients, definition) then
      refusals[definition.id] = "unsupported ordinary recipe inputs for " .. name
    elseif not positive(cap) or cap > 3 then
      refusals[definition.id] = "unsupported productivity limit on " .. name
    elseif not owns_unlock(owner, name) or not researchable(owner, definition.trigger, science, context) then
      refusals[definition.id] = "unavailable unlock " .. definition.owner .. " for " .. name
    elseif not science.has_accepting_lab(catalogue.science_ingredients(definition.science), context) then
      refusals[definition.id] = "no lab accepts the authored science for " .. name
    end
  end
  return refusals
end

local function index_benefits(technologies, watched, output, own)
  for key, technology in pairs(technologies) do
    local name = type(technology) == "table" and (technology.name or key)
    if type(name) == "string" then
      for _, effect in ipairs(type(technology.effects) == "table" and technology.effects or {}) do
        if type(effect) == "table" and effect.type == "change-recipe-productivity" and watched[effect.recipe]
            and own[technology] ~= effect.recipe and positive(effect.change) then
          local previous = output[effect.recipe]
          if previous == nil or name < previous then output[effect.recipe] = name end
        end
      end
    end
  end
end

-- Only detach offers this module owns. A competing recipe reward reserves
-- the recipient even when its present owner cannot prove usable new research.
-- The normal Generator remains the sole publication boundary.
function M.finalize(definitions, refusals, technologies, raw, streams, log)
  local material_limits = require("research.material_limits")
  local watched, by_id, own, competitors = {}, {}, {}, {}
  for _, definition in ipairs(definitions) do
    watched[definition.recipe], by_id[definition.id] = true, definition
  end
  for _, technology in ipairs(technologies) do
    local definition = by_id[technology.name]
    if definition then own[technology] = definition.recipe end
  end
  index_benefits(raw.technology, watched, competitors, {})
  index_benefits(technologies, watched, competitors, own)
  for index = #technologies, 1, -1 do
    local technology = technologies[index]
    local definition = by_id[technology.name]
    if definition then
      local competitor = competitors[definition.recipe]
      local reason = refusals[technology.name] or (competitor and "protected recipient owner " .. competitor)
      if raw.technology[technology.name] ~= nil then
        reason = "technology identity already occupied"
        table.remove(technologies, index)
      elseif reason then
        technology.enabled, technology.hidden, technology.visible_when_disabled, technology.effects = false, true, false, {}
        -- Preserve the stage and remaining terms without publishing a
        -- nonexistent prerequisite when a provider removes its unlock.
        for prerequisite = #technology.prerequisites, 1, -1 do
          local name = technology.prerequisites[prerequisite]
          if raw.technology[name] == nil then table.remove(technology.prerequisites, prerequisite) end
        end
      else
        local effect = technology.effects[1]
        if #technology.effects ~= 1 or effect.recipe ~= definition.recipe then
          error("MIR Bob Electronics emitted an unexpected effect vector for " .. technology.name, 2)
        end
        local change = material_limits.change(streams[definition.family].effect_percent)
        effect.change = material_limits.for_prototype(change)
      end
      if reason and type(log) == "function" then
        log("[more-infinite-research] " .. technology.name .. " withheld: " .. reason)
      end
    end
  end
end

-- Runtime ownership must come from the final prototype. An ID alone does
-- not authorize caps when another provider created or changed that row.
function M.admitted(definition, technology, recipe, history, stream)
  if not technology or technology.valid ~= true or technology.name ~= definition.id
      or technology.hidden ~= false or technology.level ~= 1 or technology.max_level ~= 4294967295
      or not recipe or recipe.valid == false or recipe.hidden == true or not positive(recipe.maximum_productivity)
      or recipe.maximum_productivity > 3 or type(history) ~= "function"
      or not same_inputs(recipe.ingredients, definition) or not one_product(recipe.products, definition.recipe)
      or not technology.prerequisites or technology.prerequisites[definition.owner] == nil
      or not stream then return false end
  local creator = history("technology", definition.id)
  if type(creator) ~= "table" or creator.created ~= "more-infinite-research" then return false end
  local material_limits = require("research.material_limits")
  local change = material_limits.change(stream.effect_percent)
  return material_limits.matches(technology.effects, {definition.recipe}, change)
end

return M
