local public = assert(data.raw.technology["recipe-prod-research_electric_shooting_speed-1"])
local inputs = {}
for _, row in ipairs(public.unit.ingredients) do inputs[#inputs + 1] = assert(row[1] or row.name) end
assert(#inputs > 1 and #public.effects == 2, "the profile must have both gun effects and plural science")
local lab = table.deepcopy(assert(data.raw.lab.lab))
lab.name, lab.inputs = "mir-maintenance-science-lab", inputs
lab.researching_speed, lab.energy_source, lab.energy_usage = 120, {type="void"}, "1W"
data:extend({lab})
log("[MIR_MAINTENANCE_SCIENCE_DATA] authored=" .. serpent.line(public.unit.ingredients, {sortkeys=false}))
