local identities = {}
for name, version in pairs(mods) do identities[#identities+1] = name.."@"..version end
table.sort(identities)
log("[MIR_ACTIVE_MODS] "..table.concat(identities,"|"))
