-- Named profile choices. The common interval reader supplies current costs,
-- effects, prerequisites and pack quantities from the selected native tail.
local M = {}

local SPACE_SCIENCE_TAILS = {
  ["braking-force-8"]=true, ["laser-shooting-speed-8"]=true,
  ["research-speed-7"]=true, ["weapon-shooting-speed-7"]=true,
}
local PY_TAILS = {
  "braking-force-8", "inserter-capacity-bonus-8", "laser-shooting-speed-8",
  "research-speed-7", "weapon-shooting-speed-7", "worker-robots-storage-4",
}

function M.continuation_overrides(active_mods, include_bob_warfare)
  local selected = require("compatibility.py_profile").select(active_mods)
  local out = {}
  if selected.coal or selected.hightech then
    for _, id in ipairs(PY_TAILS) do
      local space = selected.hightech and SPACE_SCIENCE_TAILS[id]
      out[id] = {
        live_native_terms=true,
        science=space and "science_py_hightech_space"
          or selected.hightech and "science_py_hightech" or "science_py_coal",
        additional_native_science=space and "space-science-pack" or nil,
      }
    end
  end
  if include_bob_warfare and require("compatibility.bob_warfare_profile").applies(active_mods) then
    local row = out["laser-shooting-speed-8"] or {live_native_terms = true}
    if active_mods["space-age"] then row.additional_native_science = "space-science-pack" end
    row.effects = {
      {type="gun-speed", ammo_category="laser", scale=1},
      {type="gun-speed", ammo_category="bob-laser-rifle", scale=1},
    }
    out["laser-shooting-speed-8"] = row
  end
  return out
end

return M
