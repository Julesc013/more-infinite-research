local expected = require("expectations")
-- Use the observed Py lab's own full input vector. Change only the fixture
-- copy's power and speed so the engine can consume real packs in test time.
local lab = table.deepcopy(assert(data.raw.lab.lab))
lab.name = expected.lab
lab.researching_speed, lab.energy_source, lab.energy_usage = 12, {type="void"}, "1W"
data:extend({lab})
