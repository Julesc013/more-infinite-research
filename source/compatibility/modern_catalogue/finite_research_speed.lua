-- Laboratory terms and authored pack augmentation for admitted native research-speed routes.
local M = {}

local function copy(value, seen)
  if type(value) ~= "table" then return value end
  seen = seen or {}
  if seen[value] then error("MIR finite research-speed input contains a cycle", 3) end
  seen[value] = true
  local out = {}
  for key, item in pairs(value) do out[key] = copy(item, seen) end
  seen[value] = nil
  return out
end

local function positive(value)
  return type(value) == "number" and value == value and value > 0 and value < math.huge
end

function M.use_identity(row)
  row.id, row.level, row.predecessor = "research-speed-8", 8, "research-speed-7"
end

local function speed_effects(effects)
  if type(effects) ~= "table" or #effects == 0 or #effects > 32 then return false end
  local speed = false
  for _, effect in ipairs(effects) do
    if type(effect) ~= "table" or type(effect.type) ~= "string" then return false end
    if effect.type == "laboratory-speed" then
      if not positive(effect.modifier) then return false end
      speed = true
    end
  end
  return speed
end

function M.build(row, terminal, selected_ingredients, technologies, decline)
  if not speed_effects(terminal.effects) then
    if decline then decline(terminal.name, "unsupported laboratory-speed effects") end
    error("MIR research-speed continuation has unsupported native effects", 2)
  end
  -- Keep the foreign terminal vector, then append admitted authored packs
  -- in the established order. The science pass owns source and lab policy.
  local seen, ingredient_seen = {}, {}
  local prerequisites, ingredients = row.prerequisites, row.ingredients
  for _, name in ipairs(prerequisites) do seen[name] = true end
  for _, ingredient in ipairs(ingredients) do ingredient_seen[ingredient[1]] = true end
  local official = {"automation-science-pack", "logistic-science-pack", "chemical-science-pack",
    "production-science-pack", "military-science-pack", "utility-science-pack", "space-science-pack"}
  local selected = {}
  for _, ingredient in ipairs(selected_ingredients or {}) do selected[ingredient[1]] = ingredient end
  local function append(ingredient)
    if not ingredient_seen[ingredient[1]] then
      ingredients[#ingredients + 1] = {ingredient[1], ingredient[2]}
      ingredient_seen[ingredient[1]] = true
    end
  end
  for _, name in ipairs(official) do if selected[name] then append(selected[name]) end end
  for _, ingredient in ipairs(selected_ingredients or {}) do append(ingredient) end
  row.inherited_research_speed_effects = copy(terminal.effects)
  row.order = terminal.order
  if terminal.icons ~= nil then row.icons = copy(terminal.icons)
  elseif type(terminal.icon) == "string" and terminal.icon ~= "" then
    row.icons = {{icon=terminal.icon, icon_size=terminal.icon_size or 256}}
  end
  local base_packs = { ["automation-science-pack"]=true, ["logistic-science-pack"]=true,
    ["chemical-science-pack"]=true, ["production-science-pack"]=true,
    ["military-science-pack"]=true, ["utility-science-pack"]=true }
  if not row.live_native_terms then
    for _, ingredient in ipairs(ingredients) do
      local name = ingredient[1]
      if base_packs[name] and technologies[name] ~= nil and not seen[name] then
        prerequisites[#prerequisites + 1], seen[name] = name, true
      end
    end
  end
end

return M
