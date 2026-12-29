local technology = data.raw.technology
assert(technology["worker-robots-storage-4"] == nil, "fixture needs vacant worker storage level four")
local worker = table.deepcopy(assert(technology["worker-robots-storage-3"]))
worker.name = "worker-robots-storage-4"
worker.level, worker.max_level = 4, "infinite"
worker.prerequisites = {"worker-robots-storage-3"}
worker.effects = {{type="worker-robot-storage", modifier=2}}
worker.unit = {count_formula="12*(L-3)", time=1,
  ingredients={{"automation-science-pack", 1}, {"logistic-science-pack", 2}}}

local lab = table.deepcopy(assert(data.raw.lab.lab))
lab.name = "mir-maintenance-external-worker-lab"
lab.inputs = {"automation-science-pack", "logistic-science-pack"}
lab.researching_speed, lab.energy_source, lab.energy_usage = 10, {type="void"}, "1W"
data:extend{worker, lab}
