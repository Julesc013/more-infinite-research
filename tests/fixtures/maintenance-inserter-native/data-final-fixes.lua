local research = assert(data.raw.technology["inserter-capacity-bonus-8"])
local lab = table.deepcopy(assert(data.raw.lab.lab))
lab.name, lab.inputs = "mir-maintenance-inserter-lab", {}
for _, ingredient in ipairs(research.unit.ingredients) do
  lab.inputs[#lab.inputs + 1] = ingredient[1]
end
lab.researching_speed, lab.energy_source, lab.energy_usage = 3600, {type="void"}, "1W"
data:extend{lab}
