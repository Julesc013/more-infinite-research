-- Select a small real science bill. MIR still owns the generated prototype.
local family = "research_electric_shooting_speed"
for _, setting in ipairs{
  {"int-setting", "cost-base", 8}, {"int-setting", "cost-linear-increment", 0},
  {"double-setting", "cost-growth", 1}, {"int-setting", "research-time", 1},
} do
  local row = assert(data.raw[setting[1]]["mir-" .. setting[2] .. "-" .. family])
  assert(setting[3] >= row.minimum_value and setting[3] <= row.maximum_value)
  row.default_value = setting[3]
end
