-- Retained action and legacy-setting bridge for authored productivity.
local M = {}

local lab = {
  id = "mir-auto-prod-manufacturing-lab-1", family = "research_auto_lab",
  recipe = "lab", entity_type = "lab", icon_item = "lab", title = "Lab manufacturing productivity",
}
local assembler = {
  id = "mir-auto-prod-manufacturing-assembling-machine-1", family = "research_auto_assembling_machine",
  recipe = "assembling-machine-1", entity_type = "assembling-machine", icon_item = "assembling-machine-3",
  title = "Assembling machine manufacturing productivity",
}
-- The archived Factorio 2.0 route emitted Lab research and withheld the assembler family.
local manufacturing = {f200 = {lab}, f210 = {lab, assembler}}

function M.manufacturing_routes(edition)
  return manufacturing[edition] or {}
end

function M.applies(options)
  options = options or {}
  if (options["mir-automatic-productivity-action"] or "apply") ~= "apply" then return false end
  local modern_defaults = options["mir-automatic-create-research"] ~= true
    and options["mir-automatic-require-reviewed-data"] ~= false
  if modern_defaults then
    local legacy = options["mir-automatic-compiler-mode"]
    if legacy == "off" or legacy == "report" then return false end
  end
  return true
end

function M.creates_experimental_research(options)
  options = options or {}
  if not M.applies(options) then return false end
  if options["mir-automatic-create-research"] == true then
    return options["mir-automatic-require-reviewed-data"] == false
  end
  -- The old mode supplies generation policy only while the newer controls
  -- are still at their defaults.
  return options["mir-automatic-require-reviewed-data"] ~= false
    and options["mir-automatic-compiler-mode"] == "safe-generate"
end

return M
