-- Only the two combined F210 Space Age casting decisions use this view.
-- A recycler can recover other inputs to an assembly. A barrel carries a
-- fluid. Treating either as creating the other input from a plate alone
-- connects e.g. a battery to oxygen, zinc ore processing and molten zinc.
-- Leave any unrecognised conversion in the conservative return check.
local M = {}

local function fixed(row, kind, name, amount)
  return row and row.type == kind and row.name == name and row.amount == amount
    and row.amount_min == nil and row.amount_max == nil and row.extra_count_fraction == nil
    and row.independent_probability == nil and row.shared_probability == nil and row.probability == nil
end

-- In the normal fill/empty pair the same container comes back. Retain the
-- actual fluid edge and the full drain, including other ways to get a barrel.
local function fluid_input(raw, name, fill)
  local drain = raw.recipe["empty-" .. name]
  if not drain or not drain.ingredients or not drain.results or fill.allow_productivity or drain.allow_productivity
      or #fill.ingredients ~= 2 or #fill.results ~= 1 or #drain.ingredients ~= 1 or #drain.results ~= 2 then return end
  local fluid = fill.ingredients[1]
  if fluid.name and fixed(fluid, "fluid", fluid.name, 50)
      and fixed(fill.ingredients[2], "item", "barrel", 1) and fixed(fill.results[1], "item", name, 1)
      and fixed(drain.ingredients[1], "item", name, 1) and fixed(drain.results[1], "fluid", fluid.name, 50)
      and fixed(drain.results[2], "item", "barrel", 1) then
    return {ingredients={fluid}, results=fill.results}
  end
end

-- F210 Recycler returns one quarter of the forward items per unit. Verify
-- each quantity against its own forward recipe, including fractional items.
-- Even at the ordinary +300% ceiling this pair cannot increase an input.
-- Never exempt the selected plates themselves or a route to casting stock.
local stock = {}
for _, metal in ipairs({"tin", "zinc"}) do
  stock["bob-" .. metal .. "-plate"], stock["bob-" .. metal .. "-ore"] = true, true
  for _, prefix in ipairs({"angels-roll-", "angels-ingot-", "angels-pellet-", "angels-processed-", "angels-cathode-"}) do
    stock[prefix .. metal] = true
  end
end

local function reciprocal(raw, name, reverse)
  local forward = raw.recipe[name:sub(1, -11)]
  if not forward or reverse.hidden ~= true or reverse.enabled ~= false or reverse.allow_productivity
      or (forward.maximum_productivity or 3) > 3 or not forward.ingredients or not forward.results
      or #forward.results ~= 1 or #reverse.ingredients ~= 1 or #reverse.results == 0 then return false end
  local item = forward.results[1]
  if not item.amount or item.amount <= 0 or stock[item.name] or not fixed(item, "item", item.name, item.amount)
      or not fixed(reverse.ingredients[1], "item", item.name, 1) then return false end
  local inputs = {}
  for _, ingredient in ipairs(forward.ingredients) do
    if ingredient.type == "item" and ingredient.name and ingredient.amount then
      if inputs[ingredient.name] then return false end
      inputs[ingredient.name] = ingredient.amount
    end
  end
  for _, result in ipairs(reverse.results) do
    local amount = inputs[result.name]
    if not amount or stock[result.name] and not (result.name == "bob-tin-plate" or result.name == "bob-zinc-plate")
        or result.type ~= "item" or result.name == item.name or type(result.amount) ~= "number"
        or result.amount < 0 or result.amount_min or result.amount_max or result.independent_probability
        or result.shared_probability or result.probability then return false end
    local fraction = result.extra_count_fraction or 0
    -- The data stage can still expose a fractional amount. F210 loads
    -- the integer part and extra_count_fraction separately.
    if fraction < 0 or fraction >= 1 or math.floor(result.amount) + fraction > amount / (4 * item.amount) then
      return false
    end
    inputs[result.name] = nil
  end
  return true
end

function M.projection(raw, occupied, oven_unlock)
  return function(name, recipe)
    if recipe.ingredients and recipe.results and not occupied[name] then
      if name:sub(-10) == "-recycling" and reciprocal(raw, name, recipe) then return end
      if name:sub(-7) == "-barrel" then return fluid_input(raw, name, recipe) or recipe end
      -- In this closure the obsolete oven has no usable crafting source.
      -- Restoring an unlock or enabling its recipe restores the whole edge.
      if name == "angels-sintering-oven" and not oven_unlock and recipe.hidden and recipe.enabled == false
          and #recipe.results == 1 and fixed(recipe.results[1], "item", name, 1) then return end
    end
    return recipe
  end
end

return M
