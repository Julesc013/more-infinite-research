local selection = {}
for name, version in pairs(mods) do selection[#selection + 1] = name .. "@" .. version end
table.sort(selection)
log("[MIR_ACTIVE_MODS] " .. table.concat(selection, "|"))
