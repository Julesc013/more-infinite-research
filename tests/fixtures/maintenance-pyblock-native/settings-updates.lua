local expected = require("expectations")
for _, family in ipairs(expected.families) do
  for _, setting in ipairs{
    {"int-setting", "cost-base", expected.price},
    {"double-setting", "cost-growth", 1},
    {"int-setting", "cost-linear-increment", 0},
    {"int-setting", "research-time", expected.time},
  } do
    local definition = assert(data.raw[setting[1]]["mir-" .. setting[2] .. "-" .. family.id])
    assert(setting[3] >= definition.minimum_value and setting[3] <= definition.maximum_value)
    definition.default_value = setting[3]
  end
end
