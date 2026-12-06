-- Read-only native observation, after MIR's final data stage. The owner
-- compares old/current outputs to the independent DLC-01 expectations.
local preference = "mir-use-installed-space-age-icons"
local raw = settings.startup[preference].value
local wire = settings.startup["mir-settings-profile-import"].value
assert(type(raw) == "boolean" and type(wire) == "string", "DLC artwork startup input differs")
local imported, import_present = false, wire ~= ""
if import_present then
  assert(wire:sub(1, 8) == "MIRSET1:", "expected native-encoded profile")
  local decoded = assert(helpers.decode_string(wire:sub(9)), "native import decode failed")
  local profile = assert(helpers.json_to_table(decoded), "native profile JSON failed")
  assert(profile.schema == 1 and profile.kind == "mir-settings-profile"
    and type(profile.settings[preference]) == "boolean", "native import preference differs")
  imported = profile.settings[preference]
end

local shortcut = assert(data.raw.shortcut["mir-research-browser"])
local rail = assert(data.raw.technology["recipe-prod-research_rails-1"])
local providers = {"space-age", "elevated-rails"}
local references = {["space-age"]=0, ["elevated-rails"]=0}
local active = {}
for _, name in ipairs(providers) do active[name] = mods[name] or false end
local seen, stack, technologies, shortcuts, strings, tables = {}, {}, 0, 0, 0, 0
for _, row in pairs(data.raw.technology) do stack[#stack+1] = row; technologies = technologies + 1 end
for _, row in pairs(data.raw.shortcut) do stack[#stack+1] = row; shortcuts = shortcuts + 1 end
while #stack > 0 do
  local value = table.remove(stack)
  if type(value) == "table" and not seen[value] then
    seen[value] = true
    tables = tables + 1
    for _, child in pairs(value) do stack[#stack+1] = child end
  elseif type(value) == "string" then
    strings = strings + 1
    for _, name in ipairs(providers) do
      if value:find("__" .. name .. "__/", 1, true) then references[name] = references[name] + 1 end
    end
  end
  assert(tables <= 500000 and strings <= 1000000 and #stack <= 500000, "DLC artwork observation exceeds bound")
end
assert(technologies > 1 and shortcuts > 0 and strings > 0, "empty DLC artwork observation")
local opt_in = {schema=1,kind="mir-settings-profile",settings={[preference]=true}}
log("[MIR_DLC_ARTWORK] " .. helpers.table_to_json({
  raw=raw, import_present=import_present, imported=imported,
  opt_in_wire="MIRSET1:" .. assert(helpers.encode_string(helpers.table_to_json(opt_in))),
  active=active, references=references, technologies=technologies, shortcuts=shortcuts, strings=strings,
  shortcut={icon=shortcut.icon,icon_size=shortcut.icon_size,small_icon=shortcut.small_icon,small_icon_size=shortcut.small_icon_size},
  rail={name=rail.name,icons=rail.icons,unit=rail.unit,effects=rail.effects,prerequisites=rail.prerequisites,
    max_level=rail.max_level,upgrade=rail.upgrade,order=rail.order}
}))
