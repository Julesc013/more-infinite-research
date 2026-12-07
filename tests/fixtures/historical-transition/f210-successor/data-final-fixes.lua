local target = require("target")

if mods.base ~= "2.1.26" or mods["more-infinite-research"] ~= "5.0.21053"
    or mods["mir-fixture-mir5-historical-transition"] ~= "0.1.2" then
  error("[mir5-landmark-f110-f210] F210 successor closure differs")
end
assert(target.stage == "f210-successor", "F210 successor target stage differs")

for name, expected in pairs(target.source_settings) do
  local setting = settings and settings.startup and settings.startup[name]
  assert(setting and setting.value == expected, "F210 successor stored source setting differs: " .. name)
end

local technology = assert(data.raw.technology[target.direct], "F210 successor mining technology is absent")
local unit = assert(technology.unit, "F210 successor mining unit is absent")
assert(technology.type == "technology" and technology.name == target.direct and technology.level == 1
  and technology.upgrade == true and technology.max_level == "infinite" and technology.enabled ~= false,
  "F210 successor mining identity differs")
assert(unit.count == nil and unit.count_formula == "8*2^(L-1)" and unit.time == 1,
  "F210 successor configured source terms differ")
assert(type(unit.ingredients) == "table" and #unit.ingredients == #target.direct_science,
  "F210 successor mining science count differs")
local science = {}
for _, ingredient in ipairs(unit.ingredients) do
  assert(type(ingredient) == "table" and ingredient[2] == 1 and type(ingredient[1]) == "string",
    "F210 successor mining science differs")
  science[ingredient[1]] = (science[ingredient[1]] or 0) + 1
end
for _, name in ipairs(target.direct_science) do
  assert(science[name] == 1, "F210 successor mining science differs")
end
assert(type(technology.effects) == "table" and #technology.effects == 1
  and technology.effects[1].type == "character-mining-speed"
  and technology.effects[1].modifier == target.direct_effect,
  "F210 successor mining effect differs")

-- This F210 successor deliberately leaves the configured row untouched. The
-- ordinary lab continues the carried 42% work at its stored level-two price.
log("[MIR5_LANDMARK_F110_F210_PREFLIGHT] formula=" .. unit.count_formula
  .. " time=" .. tostring(unit.time) .. " stage=" .. target.stage)
