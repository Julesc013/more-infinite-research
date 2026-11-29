-- Electronic_Locomotives authors the finite braking-force-8..11 route. Keep
-- those prototypes intact and continue at the twelfth-level identity.
local M = {}

local function positive(value)
  return type(value) == "number" and value == value and value > 0 and value < math.huge
end

local function integer(value)
  return positive(value) and value == math.floor(value)
end

function M.braking_continuation(row, raw, selected_ingredients)
  row.id, row.level, row.predecessor = "braking-force-12", 12, "braking-force-11"
  row.prerequisites = {"braking-force-10", "braking-force-11"}
  -- Runtime/setting declarations need only the fixed identity. Emission
  -- supplies data.raw and validates the four actual finite inputs.
  if raw == nil then return end
  local technologies = type(raw) == "table" and raw.technology
  if type(technologies) ~= "table" then
    error("MIR Electronic_Locomotives continuation requires native technologies", 2)
  end
  for level = 8, 11 do
    local name = "braking-force-" .. level
    local technology = technologies[name]
    if type(technology) ~= "table" or technology.type ~= "technology" or technology.name ~= name
        or (technology.max_level ~= nil and technology.max_level ~= level)
        or (technology.level ~= nil and technology.level ~= level) then
      error("MIR Electronic_Locomotives continuation requires the finite " .. name, 2)
    end
    local anchored = false
    for _, id in ipairs(technology.prerequisites or {}) do
      if id == "braking-force-" .. (level - 1) then anchored = true end
    end
    local unit = technology.unit
    if not anchored or type(unit) ~= "table" or not integer(unit.count)
        or unit.count_formula ~= nil or not positive(unit.time) then
      error("MIR Electronic_Locomotives continuation has unsupported progression at " .. name, 2)
    end
  end
  local previous, last = technologies["braking-force-10"], technologies["braking-force-11"]
  row.inheritance = {last_count=last.unit.count, previous_count=previous.unit.count, research_time=last.unit.time}
  local prerequisites, prereq_seen = {}, {}
  for _, name in ipairs(last.prerequisites or {}) do
    if type(name) == "string" and name ~= "" and name ~= "braking-force-11"
        and name ~= "braking-force-12" and not prereq_seen[name] then
      prerequisites[#prerequisites + 1], prereq_seen[name] = name, true
    end
  end
  prerequisites[#prerequisites + 1] = "braking-force-11"
  row.prerequisites = prerequisites

  if type(last.unit.ingredients) ~= "table" or #last.unit.ingredients == 0 or #last.unit.ingredients > 32 then
    error("MIR Electronic_Locomotives continuation requires a bounded native science vector", 2)
  end
  local ingredients, ingredient_seen = {}, {}
  for index, ingredient in ipairs(last.unit.ingredients) do
    if type(ingredient) ~= "table" or type(ingredient[1]) ~= "string" or ingredient[1] == ""
        or ingredient_seen[ingredient[1]] or not integer(ingredient[2]) or ingredient[2] > 65535 then
      error("MIR Electronic_Locomotives continuation has invalid science", 2)
    end
    ingredients[index] = {ingredient[1], ingredient[2]}
    ingredient_seen[ingredient[1]] = true
  end
  local official = {"automation-science-pack", "logistic-science-pack", "chemical-science-pack",
    "production-science-pack", "military-science-pack", "utility-science-pack", "space-science-pack"}
  local selected = {}
  for _, ingredient in ipairs(selected_ingredients or {}) do selected[ingredient[1]] = ingredient end
  local function append(ingredient)
    if not ingredient_seen[ingredient[1]] then
      ingredients[#ingredients + 1] = {ingredient[1], ingredient[2]}
      ingredient_seen[ingredient[1]] = true
    end
  end
  for _, name in ipairs(official) do if selected[name] then append(selected[name]) end end
  for _, ingredient in ipairs(selected_ingredients or {}) do append(ingredient) end
  row.ingredients = ingredients

  if type(last.effects) ~= "table" or #last.effects == 0 or #last.effects > 32 then
    error("MIR Electronic_Locomotives continuation requires bounded effects", 2)
  end
  local bonus
  for _, effect in ipairs(last.effects) do
    if type(effect) ~= "table" or type(effect.type) ~= "string" then
      error("MIR Electronic_Locomotives continuation has invalid effect", 2)
    end
    if effect.type == "train-braking-force-bonus" then
      if bonus ~= nil or not positive(effect.modifier) then
        error("MIR Electronic_Locomotives continuation has invalid braking-force effect", 2)
      end
      bonus = effect.modifier
    end
  end
  if bonus == nil then
    error("MIR Electronic_Locomotives continuation lacks train-braking-force-bonus effect", 2)
  end
  row.effects = {{type="train-braking-force-bonus", scale=bonus / 0.15}}
end

return M
