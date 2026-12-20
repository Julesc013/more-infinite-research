local technology = assert(data.raw.technology["recipe-prod-research_electric_shooting_speed-1"])
local packs = technology.unit.ingredients
local pack_group = "mir-fixture-maintenance-science-permutation"
assert(#packs > 1 and packs[1][1] == "automation-science-pack")
data:extend{{type="item-subgroup", name=pack_group, group="intermediate-products", order="a"}}

local reversed = {}
for index = #packs, 1, -1 do
  local name, amount = packs[index][1], packs[index][2]
  local item = assert(data.raw.item[name] or data.raw.tool and data.raw.tool[name], name)
  reversed[#reversed + 1] = {name, amount}
  item.subgroup, item.order = pack_group, string.format("%03d", #reversed)
end
technology.unit.ingredients = reversed
log("[MIR_MAINTENANCE_SCIENCE_PERMUTATION] " .. serpent.line(reversed, {sortkeys=false}))
