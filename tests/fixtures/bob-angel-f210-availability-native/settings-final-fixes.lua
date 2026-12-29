for _, material in ipairs(require("materials").materials) do
  local name = "ips-enable-research_material_"..material
  local setting = assert(data.raw["bool-setting"][name],"missing material switch: "..name)
  assert(setting.setting_type == "startup" and not setting.hidden,"unexpected material switch: "..name)
  -- These disposable profiles use Defaults. Only the twenty authored toggle
  -- defaults are selected here; no library settings body is edited.
  setting.default_value = true
end
