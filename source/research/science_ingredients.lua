-- Authored research uses tuples. Runtime exposes the same requirements as
-- named records. Neither list's presentation order confers ownership.
local M = {}

function M.observe(ingredients, named)
  if type(ingredients) ~= "table" or not named and getmetatable(ingredients) ~= nil then return nil end
  local size = #ingredients
  local amounts, selected, seen = {}, nil, 0
  for index, ingredient in pairs(ingredients) do
    if type(index) ~= "number" or index < 1 or index > size or index % 1 ~= 0
        or type(ingredient) ~= "table" or not named and getmetatable(ingredient) ~= nil then return nil end
    local name, amount
    if named then
      name, amount = ingredient.name, ingredient.amount
    else
      name, amount = ingredient[1], ingredient[2]
      for key in pairs(ingredient) do
        if key ~= 1 and key ~= 2 then return nil end
      end
    end
    if type(name) ~= "string" or name == "" or name:find("\0", 1, true) or amounts[name] ~= nil
        or type(amount) ~= "number" or amount ~= amount or amount <= 0 or amount >= math.huge then return nil end
    amounts[name], seen = amount, seen + 1
    if selected == nil or name < selected then selected = name end
  end
  if seen == size then return selected, amounts end
end

function M.private_pack(ingredients)
  if type(ingredients) ~= "table" then return nil end
  local index, item = next(ingredients)
  if index == 1 and next(ingredients, index) == nil and type(item) == "table"
      and type(item.name) == "string" and item.amount == 1 then return item.name end
end

return M
