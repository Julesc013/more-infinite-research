-- Both material stages award the same native change on each named recipe.
-- Use that change for rendering, admission and the last useful purchase.
local target = require("platform.target")
local M = {}

function M.change(percent)
  if target.id ~= "f210" then return percent / 100 end
  -- Factorio 2.1 EffectValue stores hundredths of one percent. The startup
  -- control predates this representation and permits larger values.
  return math.floor(math.min(percent, 100000) * 100 + 0.5) / 10000
end

function M.useful_levels(maximum, change)
  local levels = maximum / change
  local whole = math.floor(levels)
  -- Division of separately represented decimals can land just above an
  -- exact boundary (e.g. 14% / 2%). Keep real partial rewards payable.
  if whole > 0 and levels - whole <= 4 * 2^-52 * levels then return whole end
  return math.ceil(levels)
end

-- Creation history alone cannot authenticate an edited recipe vector.
-- Consume every declared recipe exactly once, in any presentation order.
function M.matches(effects, recipes, change)
  if type(effects) ~= "table" or #effects ~= #recipes then return false end
  local wanted = {}
  for _, recipe in ipairs(recipes) do wanted[recipe] = true end
  for _, effect in ipairs(effects) do
    if type(effect) ~= "table" or effect.type ~= "change-recipe-productivity" or not wanted[effect.recipe]
        or type(effect.change) ~= "number"
        or not (math.abs(effect.change - change) <= math.min(1 + change, 10) * 0.000001) then return false end
    wanted[effect.recipe] = nil
  end
  return next(wanted) == nil
end

return M
