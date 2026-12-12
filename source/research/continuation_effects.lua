-- Apply the selected native continuation's existing setting contract.
-- The compatibility reader admits the effect vector; this module owns the
-- detached generated modifiers for both native constructors.
local M = {}

local function copy(value, seen)
  if type(value) ~= "table" then return value end
  seen = seen or {}
  if seen[value] then error("MIR continuation effect contains a cycle", 3) end
  seen[value] = true
  local out = {}
  for key, child in pairs(value) do out[key] = copy(child, seen) end
  seen[value] = nil
  return out
end

function M.build(definition, stream)
  if definition.inherited_worker_storage_effects then
    local effects = copy(definition.inherited_worker_storage_effects)
    if definition.scale_inherited_worker_storage_effects then
      for _, effect in ipairs(effects) do effect.modifier = effect.modifier * stream.effect_percent end
    end
    return effects
  end
  if definition.inherited_research_speed_effects then
    local effects = copy(definition.inherited_research_speed_effects)
    for _, effect in ipairs(effects) do
      if effect.type == "laboratory-speed" then
        effect.modifier = effect.modifier * (stream.effect_percent / 60)
      end
    end
    return effects
  end
  local out = {}
  for index, authored in ipairs(definition.effects) do
    local modifier = stream.effect_percent * authored.scale
    -- The capacity settings measure native units on both engine vocabularies.
    local absolute = authored.absolute or authored.type == "worker-robot-storage"
      or authored.type == "inserter-stack-size-bonus"
      or authored.type == "bulk-inserter-capacity-bonus"
      or authored.type == "stack-inserter-capacity-bonus"
    if not absolute then modifier = modifier / 100 end
    local effect = {type=authored.type, modifier=modifier}
    if authored.ammo_category then effect.ammo_category = authored.ammo_category end
    out[index] = effect
  end
  return out
end


local weapon_overlap_families = {
  research_cannon_shooting_speed=true, research_electric_shooting_speed=true,
  research_flamethrower_shooting_speed=true, research_rocket_shooting_speed=true,
}

function M.dedicated_weapon_family(family)
  return weapon_overlap_families[family] == true
end

-- Operate only on generated output and actual selected dedicated streams.
-- Foreign finite and infinite research never enter this mutation boundary.
function M.apply_weapon_overlap(continuation_id, outputs, definitions, values)
  if continuation_id == nil then return end
  local options = values and values.options or {}
  local mode = options["mir-adjust-vanilla-weapon-speed-techs"] or "only-when-dedicated-tech-enabled"
  if mode == "off" then return end
  if mode ~= "only-when-dedicated-tech-enabled" and mode ~= "always" then
    error("MIR invalid weapon-speed overlap mode", 2)
  end
  local generated, categories = {}, {}
  for _, technology in ipairs(outputs) do generated[technology.name] = technology end
  local technology = generated[continuation_id]
  if technology == nil then return end
  for _, definition in ipairs(definitions) do
    local family = definition.family or definition.key
    if M.dedicated_weapon_family(family) then
      local stream = values.streams[family]
      if type(stream) ~= "table" then error("MIR weapon-speed overlap requires stream " .. family, 2) end
      local dedicated = generated["recipe-prod-" .. definition.key .. "-1"]
      if stream.enabled == true and dedicated and dedicated.enabled ~= false then
        for _, effect in ipairs(dedicated.effects) do
          local modifier = effect.modifier
          if effect.type == "gun-speed" and type(effect.ammo_category) == "string"
              and type(modifier) == "number" and modifier > 0 and modifier < math.huge then
            categories[effect.ammo_category] = true
          end
        end
      end
    end
  end
  if next(categories) == nil then return end
  local retained = {}
  for _, effect in ipairs(technology.effects) do
    if not (effect.type == "gun-speed" and categories[effect.ammo_category]) then
      retained[#retained + 1] = effect
    end
  end
  technology.effects = retained
end

return M
