-- The casting boundary starts with Angel's sorted ores. Bound the output
-- of every producer of either metal's stock, including alternative recipes.
-- No attribution of ore to a particular recycler, fuel cell or fluid barrel.
-- This proves a gross feed requirement, not the cost of an entire factory.
local M = {}
local stock, ore, feed, plates = {}, {}, {}, {}

-- In units of molten metal, the most efficient observed routes are
-- 4 ore -> 2 processed -> 8/3 pellets -> 8 ingots -> 80 molten.
-- 140 molten makes four rolls. One cast consumes 35 (roll) or 40 (liquid).
for _, metal in ipairs({"tin", "zinc"}) do
  local key = "research_material_" .. metal
  plates["bob-" .. metal .. "-plate"] = key
  local weights = {
    ["bob-" .. metal .. "-ore"]=20, ["angels-processed-" .. metal]=40,
    ["angels-pellet-" .. metal]=30, ["angels-ingot-" .. metal]=10,
    ["angels-liquid-molten-" .. metal]=1, ["angels-roll-" .. metal]=35,
  }
  if metal == "zinc" then
    weights["angels-solid-zinc-oxide"], weights["angels-cathode-zinc"] = 10, 10
  end
  for name, weight in pairs(weights) do
    stock[name] = {family=key, weight=weight, kind=weight == 1 and "fluid" or "item"}
  end
  ore["bob-" .. metal .. "-ore"] = key
end

-- The ore sorting inputs are a separate resource. At most one unit of
-- sorted target ore per feed before productivity in either observed profile.
for index, forms in pairs({[2]={"chunk","crystal","pure"}, [3]={"chunk","crystal","pure"},
    [6]={"crushed","chunk","crystal","pure"}, [9]={"crushed","crystal","dust","powder"}}) do
  for _, form in ipairs(forms) do
    local name = "angels-ore" .. index .. "-" .. form
    feed[name .. "-processing"] = {[name]=true}
  end
end
feed["angels-ore-chunk-mix4-processing"] = {["angels-ore2-chunk"]=true, ["angels-ore6-chunk"]=true}
feed["angels-ore-crushed-mix4-processing"] = {["angels-ore6-crushed"]=true, ["angels-ore3-crushed"]=true}

local function identity(row)
  local name = row.name or row[1]
  local spec = stock[name]
  if spec and (row.type or "item") == spec.kind then return name, spec end
end

local function amount(row)
  local n = row.amount or row[2]
  if type(n) == "number" and n > 0 and n < math.huge and not row.amount_min and not row.amount_max
      and (row.extra_count_fraction or 0) == 0 then return n end
end

local function balanced(name, recipe, family, results, occupied)
  local input, sorted, output = 0, 0, 0
  local sorting = feed[name]
  for _, row in ipairs(recipe.ingredients or {}) do
    local _, spec = identity(row)
    if spec and spec.family == family then
      if not amount(row) then return false end
      input = input + spec.weight * amount(row)
    elseif sorting and (row.type or "item") == "item" and sorting[row.name or row[1]] then
      if not amount(row) then return false end
      sorted = sorted + amount(row)
    end
  end
  local productive = recipe.allow_productivity or occupied[name]
  for _, row in ipairs(results) do
    local product, spec = identity(row)
    if spec and spec.family == family then
      local n = amount(row)
      if not n or (sorting and ore[product] ~= family) then return false end
      -- Do not discount probabilistic output. The only catalytic return
      -- in the named stock is glass casting's two excluded tin ingots.
      if productive and not sorting then
        local excluded = row.ignored_by_productivity
        if excluded == nil then excluded = row.ignored_by_stats end
        if excluded ~= n then return false end
      end
      output = output + n * spec.weight
    end
  end
  if sorting then return (recipe.maximum_productivity or 3) <= 3 and output <= sorted * 20 end
  return output <= input
end

local function record(problems, family, name)
  -- A stable first diagnostic independent of prototype iteration order.
  if not problems[family] or name < problems[family] then problems[family] = name end
end

function M.problems(raw, occupied)
  local problems = {}
  for name, recipe in pairs(raw.recipe) do
    local results = recipe.results
    if not results and recipe.result then results = {{recipe.result, recipe.result_count or 1}} end
    -- A plate-only conversion to a product with a disassembly recipe may
    -- feed a different recipe's recycler. It needs separate qualification.
    local single = recipe.ingredients and #recipe.ingredients == 1 and recipe.ingredients[1]
    local material = single and (single.type or "item") == "item" and (single.name or single[1])
    local family = plates[material]
    for _, row in ipairs(results or {}) do
      local product = row.name or row[1]
      if family and (row.type or "item") == "item" and product and product ~= material
          and raw.recipe[product .. "-recycling"] then record(problems, family, name) end
      local _, spec = identity(row)
      if spec and not balanced(name, recipe, spec.family, results, occupied) then
        record(problems, spec.family, name)
      end
    end
  end
  -- Native conversions have no recipe. A changed burnt or spoiled item
  -- must not be able to inject uncharged stock either.
  local conversions = {"burnt_result", "spoil_result"}
  for _, kind in require("compatibility.product_targets").item_kinds() do
    for name, item in pairs(raw[kind] or {}) do
      for _, field in ipairs(conversions) do
        local spec = stock[item[field]]
        if spec and spec.kind == "item" then record(problems, spec.family, name) end
      end
    end
  end
  return problems
end

return M
