-- Preserve the independently recorded authored research contract before
-- shortening the disposable lab run. No Space Age prototype is synthesized.
local name = "recipe-prod-research_spoilage_preservation-1"
local row = data.raw.technology[name]
if not mods["space-age"] then
  assert(row == nil, "spoilage technology retained without Space Age")
  return
end
assert(row and row.name == name and row.level == 1 and row.max_level == "infinite" and row.upgrade == true,
  "scripted spoilage identity differs")
assert(row.unit.count == nil and row.unit.count_formula == "50000*1.5^(L-1)" and row.unit.time == 120,
  "authored spoilage price differs")
local science = {"automation-science-pack", "logistic-science-pack", "chemical-science-pack", "production-science-pack",
  "space-science-pack", "agricultural-science-pack", "cryogenic-science-pack"}
assert(#row.unit.ingredients == #science, "spoilage science count differs")
for i,pack in ipairs(science) do
  local ingredient = row.unit.ingredients[i]
  assert((ingredient.name or ingredient[1]) == pack and (ingredient.amount or ingredient[2]) == 1, "spoilage science differs")
end
row.unit.count_formula, row.unit.count, row.unit.time = nil, 1, 1
