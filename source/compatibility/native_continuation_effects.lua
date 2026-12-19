-- Interpret an admitted native finite terminal in the authored family's
-- existing setting units. This policy only changes detached MIR definitions.
local M = {}

local function positive(value)
  return type(value) == "number" and value == value and value > 0 and value < math.huge
end

local function reject(row, reason)
  error("MIR " .. row.family .. " continuation: " .. reason, 3)
end

-- A live binding can extend its declared effect even when the preceding
-- finite technology also owns unrelated rewards.
function M.declared_terminal(row, terminal, fail)
  local declared, retained = {}, {}
  for _, effect in ipairs(row.effects) do declared[effect.type] = true end
  for _, effect in ipairs(terminal.effects) do
    if type(effect) ~= "table" or type(effect.type) ~= "string" then fail("invalid native effect") end
    if declared[effect.type] then retained[#retained + 1] = effect end
  end
  local view = {}
  for key, value in pairs(terminal) do view[key] = value end
  view.effects = retained
  return view
end

function M.gun_speed(row, native, default_percent, fail)
  fail = fail or function(reason) reject(row, reason) end
  if type(native) ~= "table" or #native == 0 then fail("requires native gun-speed effects") end
  local effects, categories = {}, {}
  for _, effect in ipairs(native) do
    if type(effect) ~= "table" or effect.type ~= "gun-speed" or type(effect.ammo_category) ~= "string"
        or effect.ammo_category == "" or categories[effect.ammo_category] or not positive(effect.modifier) then
      fail("has unsupported gun-speed effects")
    end
    categories[effect.ammo_category] = true
    effects[#effects + 1] = {type="gun-speed", ammo_category=effect.ammo_category,
      scale=effect.modifier / (default_percent / 100)}
  end
  if row.family == "weapon-shooting-speed" then
    if not categories.bullet or not categories["shotgun-shell"] then fail("lacks native bullet/shotgun effects") end
  elseif not categories[row.effects[1].ammo_category] then
    fail("lacks its authored laser effect")
  end
  -- Keep already admitted profile-specific categories that the foreign tail
  -- does not include, just as the named weapon continuation does.
  for _, effect in ipairs(row.effects) do
    if effect.ammo_category and not categories[effect.ammo_category] then
      effects[#effects + 1], categories[effect.ammo_category] = effect, true
    end
  end
  row.effects = effects
end

function M.braking(row, native, default_percent, fail)
  fail = fail or function(reason) reject(row, reason) end
  local effect = #native == 1 and native[1]
  if type(effect) ~= "table" or effect.type ~= "train-braking-force-bonus" or not positive(effect.modifier) then
    fail("requires a single train-braking-force-bonus effect")
  end
  row.effects = {{type=effect.type, scale=effect.modifier / (default_percent / 100)}}
end

function M.inserter(row, native, fail)
  fail = fail or function(reason) reject(row, reason) end
  local declared, effects = {}, {}
  for _, effect in ipairs(row.effects) do declared[effect.type] = effect end
  for _, effect in ipairs(native) do
    local authored = type(effect) == "table" and declared[effect.type]
    if not authored or not positive(effect.modifier) then
      fail("has unsupported or duplicate native capacity effects")
    end
    -- Preserve the authored absolute increments for the actual effect types.
    effects[#effects + 1] = authored
    declared[effect.type] = nil
  end
  if #effects == 0 then fail("requires native capacity effects") end
  row.effects = effects
end

return M
