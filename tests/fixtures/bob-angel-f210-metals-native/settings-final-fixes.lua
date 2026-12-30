local facts = require("facts")
local values = {
  ["ips-enable-"] = {kind = "bool-setting", value = true},
  ["ips-cost-base-"] = {kind = "int-setting", value = facts.count},
  ["ips-cost-linear-increment-"] = {kind = "int-setting", value = 0},
  ["ips-cost-growth-"] = {kind = "double-setting", value = facts.growth},
  ["ips-research-time-"] = {kind = "int-setting", value = facts.time},
}
for _, metal in ipairs(facts.metals) do
  for prefix, field in pairs(values) do
    local setting = assert(data.raw[field.kind][prefix .. metal.family], "missing material setting")
    assert(setting.setting_type == "startup" and not setting.hidden, "unexpected material setting visibility")
    -- Identical disposable source and successor calibration. Retain the native
    -- effect, useful cap, science, material prerequisites and recipes.
    setting.default_value = field.value
  end
end
