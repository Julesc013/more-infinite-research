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
    local fluid = name == "angels-liquid-molten-" .. metal
    stock[name] = {family=key, weight=weight, kind=fluid and "fluid" or "item"}
  end
  ore["bob-" .. metal .. "-ore"] = key
end

-- Maximum sorted ore before productivity for each named charge. The two
-- mixtures need both inputs. No sorter may spend its feed and return it.
local tin, zinc = "research_material_tin", "research_material_zinc"
local function sorter(index, form, cost, tin_units, zinc_units)
  local name = "angels-ore" .. index .. "-" .. form
  feed[name .. "-processing"] = {inputs={[name]=cost}, [tin]=tin_units, [zinc]=zinc_units}
end
for form, count in pairs({chunk=6, crystal=8, pure=9}) do
  sorter(2, form, count, nil, 1)
  sorter(3, form, count, 1)
  sorter(6, form, count, form == "chunk" and 2 or 3, 1)
end
sorter(6, "crushed", 4, 2)
for form, count in pairs({crushed=4, powder=6, dust=8, crystal=9}) do sorter(9, form, count, 2) end
feed["angels-ore-chunk-mix4-processing"] = {inputs={["angels-ore2-chunk"]=2, ["angels-ore6-chunk"]=2}, [zinc]=4}
feed["angels-ore-crushed-mix4-processing"] = {inputs={["angels-ore6-crushed"]=2, ["angels-ore3-crushed"]=2}, [tin]=4}

-- Charge the inputs of the sorters as well. These are the named, direct
-- sources of prepared feed, including disassembly. The cut ends at native
-- ore, the two sludge inputs, copper plates and ore silos. No factory walk.
local suppliers = {}
for _, index in ipairs({2, 3, 6}) do
  local prefix = "angels-ore" .. index
  local prior = prefix
  for _, form in ipairs({"crushed", "chunk", "crystal", "pure"}) do
    local name = prefix .. "-" .. form
    local terms = {[prior]=1, [name]=1}
    if form == "crushed" then
      terms["angels-silo-ore" .. index] = 3
      if index == 3 then terms["copper-plate"] = 1 end
    end
    suppliers[name] = {tin=index ~= 2, zinc=index ~= 3, inputs=terms}
    prior = name
  end
end
for form, terms in pairs({
    crushed={["angels-ore3-crushed"]=1, ["angels-ore4-crushed"]=1, ["angels-ore6-crushed"]=1},
    powder={["angels-ore9-crushed"]=1},
    dust={["angels-ore9-sludge"]=1},
    crystal={["angels-ore9-anode-sludge"]=0.1}}) do
  local name = "angels-ore9-" .. form
  terms[name] = 1
  suppliers[name] = {tin=true, inputs=terms}
end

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
  local input, output = 0, 0
  local sorting = feed[name]
  if sorting then
    if not sorting[family] or (recipe.maximum_productivity or 3) > 3 then return false end
    for required, count in pairs(sorting.inputs) do
      local charged = 0
      for _, row in ipairs(recipe.ingredients or {}) do
        if (row.type or "item") == "item" and (row.name or row[1]) == required then
          charged = charged + (amount(row) or 0)
        end
      end
      if charged < count then return false end
    end
    input = sorting[family] * 20
  else
    for _, row in ipairs(recipe.ingredients or {}) do
      local _, spec = identity(row)
      if spec and spec.family == family then
        if not amount(row) then return false end
        input = input + spec.weight * amount(row)
      end
    end
  end
  local productive = recipe.allow_productivity or occupied[name]
  for _, row in ipairs(results) do
    if sorting and (row.type or "item") == "item" and suppliers[row.name or row[1]] then return false end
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
  return output <= input
end

-- Charge the maximum individual output, including the possible extra
-- unit from a fractional recycler. No credit for probability or byproducts.
local function supplied(recipe, row, supplier, productive)
  local n, extra = row.amount or row[2], row.extra_count_fraction or 0
  if productive or type(n) ~= "number" or n < 0 or n >= math.huge or row.amount_min or row.amount_max
      or type(extra) ~= "number" or not (extra >= 0 and extra <= 1) then return false end
  -- Returning the charged resource as a second result cannot supply
  -- the prepared ore as well. A single self-recycle is checked below.
  for _, other in ipairs(recipe.results or {}) do
    if other ~= row and supplier.inputs[other.name or other[1]] then return false end
  end
  local budget = 0
  for _, input in ipairs(recipe.ingredients or {}) do
    local name = input.name or input[1]
    local rate = supplier.inputs[name]
    if rate then
      local fluid = name == "angels-ore9-sludge" or name == "angels-ore9-anode-sludge"
      if (input.type or "item") ~= (fluid and "fluid" or "item") or not amount(input) then return false end
      budget = budget + rate * amount(input)
    end
  end
  return math.ceil(n) <= budget and math.floor(n) + (extra > 0 and 1 or 0) <= budget
end

local function record(problems, family, name)
  -- A stable first diagnostic independent of prototype iteration order.
  if not problems[family] or name < problems[family] then problems[family] = name end
end

local function disassembles(raw, product)
  local recycler = raw.recipe[product .. "-recycling"]
  if not recycler then return false end
  local outputs = recycler.results
  if not outputs or #outputs ~= 1 then return true end
  local row = outputs[1]
  return (row.type or "item") ~= "item" or (row.name or row[1]) ~= product
end

local function uncharged(problems, supplier, name)
  if supplier.tin then record(problems, tin, name) end
  if supplier.zinc then record(problems, zinc, name) end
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
    local check_tin, check_zinc, supplier
    for _, row in ipairs(results or {}) do
      local product = row.name or row[1]
      if family and (row.type or "item") == "item" and product and product ~= material
          and disassembles(raw, product) then record(problems, family, name) end
      local _, spec = identity(row)
      if spec then
        if spec.family == tin then check_tin = true else check_zinc = true end
      end
      local current = (row.type or "item") == "item" and suppliers[product]
      if current then
        -- No admitted supplier spends its charged input more than once.
        if supplier then
          uncharged(problems, supplier, name)
          uncharged(problems, current, name)
        elseif not supplied(recipe, row, current, recipe.allow_productivity or occupied[name]) then
          uncharged(problems, current, name)
        end
        supplier = current
      end
    end
    -- At most one balance per affected metal, even for repeated outputs.
    if check_tin and not balanced(name, recipe, tin, results, occupied) then record(problems, tin, name) end
    if check_zinc and not balanced(name, recipe, zinc, results, occupied) then record(problems, zinc, name) end
  end
  -- Native conversions have no recipe. A changed burnt or spoiled item
  -- must not be able to inject uncharged stock either.
  local conversions = {"burnt_result", "spoil_result"}
  for _, kind in require("compatibility.product_targets").item_kinds() do
    for name, item in pairs(raw[kind] or {}) do
      for _, field in ipairs(conversions) do
        local to = type(item) == "table" and item[field]
        if suppliers[to] then uncharged(problems, suppliers[to], name) end
        local spec = stock[to]
        if spec and spec.kind == "item" then record(problems, spec.family, name) end
      end
    end
  end
  return problems
end

return M
