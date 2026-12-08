-- Private exact-version fixture selection, shared by settings/data/runtime.
local M = {
  fixture = "mir-fixture-f200-current-fixed-provider-roundtrip",
  mir = "5.0.20058",
  setting = "mir-prefer-this-mod-for-competing-techs",
  providers = {
    ["plates-n-circuit-productivity"] = "0.0.2",
    Science_packs_productivity = "0.0.1",
    ["bioflux-productivity"] = "0.1.0",
    ["fish-productivity"] = "1.0.0",
  },
}
local stages = {
  ["0.1.0"] = {name="preferred", prefer=true, providers=true},
  ["0.2.0"] = {name="foreign", prefer=false, providers=true, previous="0.1.0"},
  ["0.3.0"] = {name="removed", prefer=false, providers=false, previous="0.2.0"},
  ["0.4.0"] = {name="readded", prefer=false, providers=true, previous="0.3.0"},
}

function M.select(active, expected)
  local version = active[M.fixture]
  local stage = stages[version]
  assert(stage and (not expected or stage.name == expected), "fixture phase differs")
  local selected = {
    base="2.0.77", ["elevated-rails"]="2.0.77", quality="2.0.77", ["space-age"]="2.0.77",
    ["more-infinite-research"]=M.mir, [M.fixture]=version,
    ["mir-fixture-mir5-active-mods-observer"]="0.1.0",
  }
  if stage.providers then
    for name, provider_version in pairs(M.providers) do selected[name] = provider_version end
  end
  for name, wanted in pairs(selected) do assert(active[name] == wanted, "fixture closure differs: " .. name) end
  for name in pairs(active) do assert(selected[name] ~= nil, "unexpected fixture mod: " .. name) end
  return stage, version
end

function M.configure_settings(expected)
  local stage = M.select(mods, expected)
  local setting = assert(data.raw["bool-setting"][M.setting], "MIR preference setting missing")
  assert(type(setting.default_value) == "boolean", "MIR preference setting malformed")
  setting.default_value = stage.prefer
end

function M.current(active, expected)
  local stage, version = M.select(active, expected)
  local setting = assert(settings.startup[M.setting], "MIR preference missing")
  assert(setting.value == stage.prefer, "fixture preference differs")
  return stage, version
end

-- Accept only these explicit fixture/provider edges. The actual Factorio
-- startup-change flag can also reflect removed or restored mod settings.
function M.check_transition(active, stage, version, event)
  assert(stage.previous and type(event) == "table" and type(event.mod_changes) == "table"
    and type(event.mod_startup_settings_changed) == "boolean", "missing exact configuration event")
  local changes = event.mod_changes
  local fixture = changes[M.fixture]
  assert(type(fixture) == "table" and fixture.old_version == stage.previous and fixture.new_version == version,
    "fixture version transition differs")
  if stage.name == "foreign" then assert(event.mod_startup_settings_changed, "preference did not change") end
  for name, provider_version in pairs(M.providers) do
    local change = changes[name]
    if stage.name == "removed" then
      assert(change and change.old_version == provider_version and change.new_version == nil, "provider removal differs: " .. name)
    elseif stage.name == "readded" then
      assert(change and change.old_version == nil and change.new_version == provider_version, "provider return differs: " .. name)
    elseif change then
      assert(change.old_version == provider_version and change.new_version == provider_version, "provider version changed: " .. name)
    end
  end
  for name, change in pairs(changes) do
    if name ~= M.fixture and M.providers[name] == nil then
      assert(active[name] ~= nil and change.old_version == active[name] and change.new_version == active[name],
        "unrelated mod change: " .. name)
    end
  end
end

return M
