-- Both material stages award the same native change on each named recipe.
-- Use that change for rendering, admission and the last useful purchase.
local target = require("platform.target")
local effect_value = require("platform.effect_value")
local M = {}

function M.change(percent)
  if target.id == "f200" then
    -- Whole percentage points only. 327.67 becomes 327.670013 in the
    -- prototype reader and fails its range check on Factorio 2.0.77.
    -- The published reader can also round a fraction up to a whole point
    -- before truncation. Keep that earned point (e.g. 1.99999999% -> 2%).
    local previous = effect_value.f200_units(percent / 100)
    local points = math.max(1, math.floor(percent), previous)
    return math.min(32766, points) / 100
  end
  if target.id ~= "f210" then return percent / 100 end
  -- Factorio 2.1 EffectValue stores hundredths of one percent. The startup
  -- control predates this representation and permits larger values.
  -- Convert to a ratio in the published order. Multiplying the percent
  -- by 100 first would change both 1.265% and 0.495% on existing saves.
  return effect_value.f210_change(math.min(percent, 100000) / 100)
end

-- Factorio 2.0 converts to single precision before multiplying by 100
-- and truncating. For example, writing 0.53 yields 52 points. In those
-- cases alone, write the next binary32 value so the engine awards 53.
function M.for_prototype(change)
  if target.id == "f200" and effect_value.f200_units(change) < math.floor(change * 100 + 0.5) then
    local single = effect_value.binary32(change)
    local _, exponent = math.frexp(single)
    return single + math.ldexp(1, exponent - 24)
  end
  return change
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
  local expected = target.id == "f200" and effect_value.binary32(change) or change
  local wanted = {}
  for _, recipe in ipairs(recipes) do wanted[recipe] = true end
  for _, effect in ipairs(effects) do
    if type(effect) ~= "table" or effect.type ~= "change-recipe-productivity" or not wanted[effect.recipe]
        or effect.change ~= expected then return false end
    wanted[effect.recipe] = nil
  end
  return next(wanted) == nil
end

return M
