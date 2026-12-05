-- Pure authored selection facts shared by Bob Core, BobTech and the Library.
-- No prototype reads, construction, state mutation or target-package import.
local M = {}

local REQUIRED = {
  "base", "space-age", "boblibrary", "bobores", "bobplates", "bobelectronics", "bobtech",
}
local ANGEL = {
  "angelsbioprocessing", "angelsbioprocessinggraphics", "angelsrefining", "angelsrefininggraphics",
  "angelspetrochem", "angelspetrochemgraphics", "angelssmelting", "angelssmeltinggraphics",
}
local UNSUPPORTED = {
  "Krastorio2", "Krastorio2-spaced-out", "pycoalprocessing", "pyalienlife", "pyhightech",
}

local function any_active(active, names)
  for _, name in ipairs(names) do if active[name] ~= nil then return true end end
  return false
end

function M.status(active, target)
  if type(target) ~= "table" or target.id ~= "f210" or target.factorio_version ~= "2.1"
      or type(active) ~= "table" then return "unrelated" end
  for _, name in ipairs(REQUIRED) do if active[name] == nil then return "unrelated" end end
  if any_active(active, ANGEL) then return "unrelated" end
  if any_active(active, UNSUPPORTED) then return "unsupported-overhaul" end
  return "selected"
end

function M.tech_progression(active, edition)
  if edition ~= "f210" or type(active) ~= "table" or active.bobtech == nil
      or active.angelssmelting ~= nil or active.Krastorio2 ~= nil or active["space-exploration"] ~= nil
      or active["Krastorio2-spaced-out"] ~= nil or active.pycoalprocessing ~= nil then return nil end
  return active["space-age"] ~= nil and "space-age" or "base"
end

function M.q114_profile(active, edition)
  if M.tech_progression(active, edition) ~= "space-age"
      or type(active.base) ~= "string" or not active.base:match("^2%.1%.%d+$")
      or type(active.bobtech) ~= "string" or active.bobtech == ""
      or M.status(active, {id="f210", factorio_version="2.1"}) ~= "unrelated" then return false end
  for _, name in ipairs{"elevated-rails", "quality", "recycler", "space-age"} do
    if active[name] ~= active.base then return false end
  end
  return true
end

-- A source witness is still required: this only admits the exact supported
-- authored profile and predecessor release family for capturing its terms.
function M.q114_source(active, edition, order)
  return type(order) == "number" and order >= 0 and order <= 45 and order % 1 == 0
    and M.q114_profile(active, edition)
end

return M
