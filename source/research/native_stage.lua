-- Finish a detached upgrade stage before data-stage publication. Sharing
-- the stage shape does not make Generator preflight a runtime dependency.
local M = {}

local function valid_level(value)
  return type(value) == "number" and value >= 1 and value < 4294967295 and value % 1 == 0
end

function M.construct(name, body)
  local first, last = body.level, body.max_level
  assert(valid_level(first) and (last == "infinite" or valid_level(last) and last >= first),
    "MIR invalid native research level range for " .. name)
  body.type, body.name, body.upgrade = "technology", name, true
  if body.disabled == true then body.enabled = false end
  body.disabled = nil
  return body
end

return M
