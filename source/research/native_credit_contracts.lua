-- Pure published paid-state declarations shared by settings selection,
-- data construction and runtime readers. Every returned table is detached.
local M = {}

-- The published five-family/eleven-recipe paid vector is shared with the
-- exact SIF adapter. Common credit readers need these historical constants,
-- not that adapter's selection and preflight body.
local PUBLISHED_SIF_CONTRACTS = {
  {key="research_low_density_structure", product="low-density-structure", recipes={
    {"casting-low-density-structure", "low-density-structure-productivity"},
    {"low-density-structure", "low-density-structure-productivity"},
    {"scrap-recycling", "scrap-recycling-productivity"},
  }},
  {key="research_plastic", product="plastic-bar", recipes={
    {"bioplastic", "plastic-bar-productivity"}, {"plastic-bar", "plastic-bar-productivity"},
  }},
  {key="research_processing_unit", product="processing-unit", recipes={
    {"processing-unit", "processing-unit-productivity"},
  }},
  {key="research_rocket_fuel", product="rocket-fuel", recipes={
    {"ammonia-rocket-fuel", "rocket-fuel-productivity"},
    {"rocket-fuel", "rocket-fuel-productivity"}, {"rocket-fuel-from-jelly", "rocket-fuel-productivity"},
  }},
  {key="research_steel", product="steel-plate", recipes={
    {"casting-steel", "steel-plate-productivity"}, {"steel-plate", "steel-plate-productivity"},
  }},
}

function M.published_sif_contracts()
  local out = {}
  for _, contract in ipairs(PUBLISHED_SIF_CONTRACTS) do
    local row = {key=contract.key, product=contract.product, recipes={}}
    for _, route in ipairs(contract.recipes) do row.recipes[#row.recipes + 1] = {route[1],route[2]} end
    out[#out + 1] = row
  end
  return out
end

function M.published_sif_paid_recipe_sets()
  local out = {}
  for _, contract in ipairs(PUBLISHED_SIF_CONTRACTS) do
    local recipes = {}
    for _, route in ipairs(contract.recipes) do recipes[route[1]] = true end
    out[contract.key] = recipes
  end
  return out
end

-- Published 5.0.0-5.0.2 F200/F210 plain Base public families. These are old
-- earning rights, independent of today's selected effects or extra recipes.
local PUBLISHED_BETA_BASE_RECIPES = {
  research_low_density_structure="low-density-structure",
  research_plastic="plastic-bar", research_processing_unit="processing-unit",
  research_rocket_fuel="rocket-fuel", research_steel="steel-plate",
}

function M.paid_family_ids()
  local out = {}
  for family in pairs(PUBLISHED_BETA_BASE_RECIPES) do out[family] = "recipe-prod-" .. family .. "-1" end
  return out
end

function M.paid_family_terms(prototype)
  local formula, energy = prototype.research_unit_count_formula, prototype.research_unit_energy
  local ingredients, ignore_price = prototype.research_unit_ingredients, prototype.ignore_tech_cost_multiplier
  assert(type(formula) == "string" and formula ~= "" and type(energy) == "number" and energy > 0
    and energy < math.huge and type(ignore_price) == "boolean" and type(ingredients) == "table"
    and #ingredients > 0 and #ingredients <= 32, "MIR cannot read the original native recipe research terms")
  local science = {}
  for _, ingredient in ipairs(ingredients) do
    local name, amount = ingredient.name, ingredient.amount
    assert(type(name) == "string" and name ~= "" and science[name] == nil
      and type(amount) == "number" and amount > 0 and amount < math.huge, "MIR found invalid native research science")
    science[name] = amount
  end
  return {formula=formula, energy=energy, ignore_price=ignore_price, science=science}
end

function M.prepared_work_id(id, force, first_level)
  return "mir-prepared-" .. id .. "-force-" .. force .. "-paid" .. (first_level and "-" .. first_level or "")
end

function M.matches_prepared_series(holder, series, multiplier)
  local prototype = holder.prototype
  return prototype.level == series.first and prototype.max_level == series.last
    and holder.research_unit_count_formula == series.formula
    and prototype.ignore_tech_cost_multiplier == series.ignore_price
    and (series.ignore_price or series.multiplier == multiplier)
end

function M.close_effect(left, right)
  return type(left) == "number" and type(right) == "number" and math.abs(left - right) <= .00000001
end

function M.covers_prepared_recipe_effects(old, effects)
  local retained = {}
  for _, effect in ipairs(effects or {}) do
    if effect.type == "change-recipe-productivity" and M.close_effect(old[effect.recipe], effect.change) then
      retained[effect.recipe] = true
    end
  end
  for recipe in pairs(old) do
    if not retained[recipe] then return false end
  end
  return true
end

function M.matches_prepared_progress(original, observed, transfer)
  if original == observed then return true end
  return transfer ~= nil and type(original) == "number" and original >= 0 and original < 1
    and type(observed) == "number" and observed >= 0 and observed < 1
    and math.abs(original * transfer.terms[1] - observed * transfer.current_count) < .00001
end

-- The preparation helper supplies the per-force scalar from the verified
-- original runtime. Single-level holders use that scalar directly. Repeated
-- work uses the old formula over exactly the witnessed levels so Factorio
-- keeps its original price progression and queue semantics.
function M.append_prepared_work(technologies, quotes)
  assert(type(quotes) == "table", "MIR prepared recipe quotes are unavailable")
  local supported, ordinary = {}, {}
  for _, id in pairs(M.paid_family_ids()) do supported[id] = true end
  for _, technology in ipairs(technologies) do
    if supported[technology.name] and not technology.hidden then ordinary[technology.name] = technology end
  end
  for _, quote in ipairs(quotes) do
    local source = ordinary[quote.id]
    assert(source, "MIR prepared recipe research has no current public owner")
    local terms, ingredients = quote.terms, {}
    for index = 3, #terms, 2 do ingredients[#ingredients + 1] = {terms[index], terms[index + 1]} end
    local first_level = quote.count and quote.level
    local holder = {type="technology", name=M.prepared_work_id(source.name, quote.force, first_level),
      enabled=false, visible_when_disabled=false, ignore_tech_cost_multiplier=true,
      icon=source.icon, icons=source.icons, icon_size=source.icon_size,
      localised_name=source.localised_name or {"technology-name." .. source.name},
      localised_description=source.localised_description,
      unit={count=terms[1], time=terms[2] / 60, ingredients=ingredients}}
    if first_level then
      holder.max_level, holder.upgrade = first_level + quote.count - 1, true
      holder.ignore_tech_cost_multiplier = quote.ignore_price
      holder.unit.count, holder.unit.count_formula = nil, quote.formula
    end
    technologies[#technologies + 1] = holder
  end
end

function M.published_beta_base_paid_recipe_sets()
  local out = {}
  for family, recipe in pairs(PUBLISHED_BETA_BASE_RECIPES) do out[family] = {[recipe]=true} end
  return out
end

-- These exact MIR4 Base producers have the same five one-product families.
-- With Base alone each retained public identity can only have paid its named
-- recipe. Startup tuning may suppress a family, but cannot select another
-- recipe mask for its retained investment. This grants no provider rights.
function M.published_m4_base_paid_recipe_sets(version)
  if version ~= "4.7.20003" and version ~= "4.7.21003" then return nil end
  return M.published_beta_base_paid_recipe_sets()
end

-- Published data-only 1.0.0/1.1.0/1.2.0 Base research. In 1.0 conflict
-- trimming can suppress a whole one-recipe family; these are conditional
-- earning masks, not a claim that every family existed in an old save.
-- Steel was not authored and cannot carry investment from these sources.
local PUBLISHED_DATA_ONLY_BASE_RECIPES = {
  research_low_density_structure="low-density-structure",
  research_plastic="plastic-bar", research_processing_unit="processing-unit",
  research_rocket_fuel="rocket-fuel",
}

function M.published_data_only_base_paid_recipe_sets(version)
  if version ~= "1.0.0" and version ~= "1.1.0" and version ~= "1.2.0" then return nil end
  local out = {}
  for family, recipe in pairs(PUBLISHED_DATA_ONLY_BASE_RECIPES) do out[family] = {[recipe]=true} end
  return out
end

return M
