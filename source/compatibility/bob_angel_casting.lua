-- F210 combined selections override the individual Bob selectors. Only the
-- two finite plate stages below are candidates here. Shared renderers own
-- costs and caps. No inferred recipes or changes to a provider's prototypes.
local M = {}

local function published_tin()
  for _, definition in ipairs(require("research.bob_tech_materials")) do
    if definition.key == "research_material_tin" then return definition end
  end
  error("MIR F210 Bob+Angel missing published finite tin declaration", 2)
end

-- Keep the early Bob Plates zinc identity and science. Both actual Angel
-- unlocks gate the new stage, including the chemical science casting owner.
local zinc = {
  key="research_material_zinc", item="bob-zinc-plate", productivity_ceiling=3,
  icon="__angelssmeltinggraphics__/graphics/icons/plate-zinc.png", icon_size=32,
  routes={
    {recipe="angels-plate-zinc", owner="angels-zinc-smelting-1", maximum_productivity=3,
      ingredients={{type="fluid", name="angels-liquid-molten-zinc", amount=40}},
      results={{type="item", name="bob-zinc-plate", amount=4}},
      owner_prerequisites={"angels-ore-floatation", "angels-metallurgy-2", "angels-lead-smelting-1"},
      owner_science={{type="item", name="automation-science-pack", amount=1},
        {type="item", name="logistic-science-pack", amount=1}}},
    {recipe="angels-plate-zinc-2", owner="angels-zinc-casting-2", maximum_productivity=3,
      ingredients={{type="item", name="angels-roll-zinc", amount=1}},
      results={{type="item", name="bob-zinc-plate", amount=4}},
      owner_prerequisites={"angels-strand-casting-2", "angels-zinc-smelting-1"},
      owner_science={{type="item", name="automation-science-pack", amount=1},
        {type="item", name="logistic-science-pack", amount=1},
        {type="item", name="chemical-science-pack", amount=1}}},
  },
  early={id="recipe-prod-research_material_zinc-1", max_level=3, order="p[research_material_zinc]",
    science={"automation-science-pack", "logistic-science-pack"},
    prerequisites={"automation-science-pack", "logistic-science-pack",
      "angels-zinc-smelting-1", "angels-zinc-casting-2"}},
}

local candidates = {published_tin(), zinc}
local function route_problem(raw, definition, occupied, context)
  local problem = require("compatibility.bob_tech_materials").route_problem(raw, definition)
  if problem then return problem end
  if raw.technology[definition.early.id] or raw.technology["recipe-prod-" .. definition.key .. "-4"] then
    return "another technology occupies a named material stage"
  end
  local inputs = {}
  for index, route in ipairs(definition.routes) do
    if raw.technology[route.owner].hidden == true then return route.owner .. " is hidden" end
    if occupied[route.recipe] then return route.recipe .. " already has a productivity owner" end
    inputs[index] = route.ingredients[1]
  end
  -- Both casts produce the same plate. Look for both inputs in one walk.
  return require("compatibility.material_returns").find_return(raw, definition.routes[1].results,
    inputs, context, definition.item)
end

function M.append(definitions, raw, copy, profile)
  -- During control parsing only nominate identities. Runtime admission below
  -- checks the observed final creator and both rewards before cap ownership.
  local occupied, context = {}, nil
  if raw then
    local oven_unlock
    for _, technology in pairs(raw.technology) do
      for _, effect in ipairs(technology.effects or {}) do
        if effect.type == "change-recipe-productivity" and effect.recipe then
          occupied[effect.recipe] = true
        elseif effect.type == "unlock-recipe" and effect.recipe == "angels-sintering-oven" then
          oven_unlock = true
        end
      end
    end
    local project
    if profile == "space-age" then
      project = require("compatibility.bob_angel_recovery").projection(raw, occupied, oven_unlock)
    end
    context = require("compatibility.material_returns").prepare(raw, project)
  end
  local withheld = {}
  for _, definition in ipairs(candidates) do
    local reason = raw and route_problem(raw, definition, occupied, context)
    if reason then
      withheld[#withheld + 1] = {family=definition.key, reason=reason}
    else
      definitions[#definitions + 1] = copy(definition)
    end
  end
  return definitions, withheld
end

local function admits(definition, technology, get_history, stream)
  if technology == nil or type(get_history) ~= "function" then return false end
  if technology.valid ~= true or technology.hidden ~= false or type(technology.enabled) ~= "boolean"
      or technology.name ~= definition.early.id or technology.level ~= 1
      or technology.max_level ~= definition.early.max_level then return false end
  local history = get_history("technology", technology.name)
  if type(history) ~= "table" or history.created ~= "more-infinite-research" then return false end
  local effects, wanted = technology.effects, {}
  local expected = stream.effect_percent / 100
  if type(effects) ~= "table" or #effects ~= #definition.routes then return false end
  for _, route in ipairs(definition.routes) do wanted[route.recipe] = true end
  for _, effect in ipairs(effects) do
    if effect.type ~= "change-recipe-productivity" or not wanted[effect.recipe]
        or type(effect.change) ~= "number"
        or not (math.abs(effect.change - expected) <= (1 + expected) * 0.000001) then return false end
    wanted[effect.recipe] = nil
  end
  return next(wanted) == nil
end

function M.unowned(technologies, get_history, streams)
  local unowned = {}
  for _, definition in ipairs(candidates) do
    local id = definition.early.id
    local ok, owned = pcall(admits, definition, technologies and technologies[id], get_history, streams[definition.key])
    if not ok or not owned then unowned[id] = true end
  end
  return next(unowned) and unowned or nil
end

return M
