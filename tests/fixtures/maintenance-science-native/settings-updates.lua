-- Select a small real science bill. MIR still owns the generated prototype.
local family = "research_electric_shooting_speed"
for _, setting in ipairs{
  {"int-setting", "cost-base", 8}, {"int-setting", "cost-linear-increment", 0},
  {"double-setting", "cost-growth", 1},
} do
  local name = "ips-" .. setting[2] .. "-" .. family
  local row = assert(data.raw[setting[1]][name], name)
  assert(setting[3] >= row.minimum_value and setting[3] <= row.maximum_value)
  row.default_value = setting[3]
end
