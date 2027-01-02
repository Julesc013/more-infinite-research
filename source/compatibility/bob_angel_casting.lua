-- Combined casting and dormant identities for changes of process.
-- The ordinary material renderer owns price, bonuses and stages.
local M = {}
local casting_ids = require("compatibility.bob_angel_f210_profile").casting_ids
local pair = require("research.material_progression")
local limits = require("research.material_limits")

local function bobtech_tin()
  for _, definition in ipairs(require("research.bob_tech_materials")) do
    if definition.key == "research_material_tin" then return definition end
  end
  error("MIR F210 missing BobTech tin declaration", 2)
end

-- Both full profiles have utility science. Keep the same late payment
-- across those switches. Narrow BobTech uses its own space science stage.
local function casting(definition)
  local key, early = definition.key, definition.early
  local science, prerequisites = {}, {}
  for i, pack in ipairs(early.science) do science[i] = pack end
  for i, name in ipairs(early.prerequisites) do prerequisites[i] = name end
  science[#science + 1] = "utility-science-pack"
  prerequisites[#prerequisites + 1] = "utility-science-pack"
  prerequisites[#prerequisites + 1] = casting_ids[key]
  local stages = pair(key, early.science, early.prerequisites, science, prerequisites,
    casting_ids[key], (casting_ids[key]:gsub("%-1$", "-4")))
  return {key=key, item=definition.item, icon=definition.icon, icon_size=definition.icon_size,
    routes=definition.routes, productivity_ceiling=definition.productivity_ceiling,
    early=stages.early, continuation=stages.continuation}
end

-- Keep the early Bob Plates zinc science. Both actual Angel
-- unlocks gate the new stage, including the chemical science casting owner.
local zinc = casting({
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
  early={
    science={"automation-science-pack", "logistic-science-pack"},
    prerequisites={"automation-science-pack", "logistic-science-pack",
      "angels-zinc-smelting-1", "angels-zinc-casting-2"}},
})

local narrow_tin = bobtech_tin()
local candidates = {casting(narrow_tin), zinc}
-- BobTech already provides its own tin pair. Preserve only the missing zinc
-- identity when the same two Angel processes survive a narrower selection.
local zinc_holder = {zinc}
-- Keep the engine's native level and paid science on their original ID
-- while the other process is selected. Never apply an effect to a substitute
-- recipe or import a missing provider's icon, unlock or technology.
function M.inactive(selected, raw)
  local rows = {}
  local function retain(definition, stage)
    if raw and raw.technology[stage.id] then return end
    rows[#rows + 1] = {key=definition.key, item=definition.item, stage=stage}
  end
  if not selected.bob_tech_materials then
    retain(narrow_tin, narrow_tin.continuation)
  else
    -- A switch from direct Space Age smelting must not erase its paid tail.
    for _, definition in ipairs(require("research.bob_core_materials")) do
      if definition.key == narrow_tin.key then retain(definition, definition.continuation) end
    end
  end
  if selected.bob_angel_f210_profile then
    local plates = require("research.bob_plates_materials")
    for _, definition in ipairs(plates.material_definitions(selected.bob_angel_f210_profile)) do
      if casting_ids[definition.key] then
        retain(definition, definition.early)
        retain(definition, definition.continuation)
      end
    end
  end
  -- Data-final retains inert stages if a provider removed or repurposed a
  -- route. At control import nominate every possible holder. Only an exact
  -- hidden, effect-free MIR prototype can be admitted by runtime.catalogue.
  local active = {}
  if raw then
    for _, definition in ipairs(selected.bob_angel_f210_materials or {}) do
      active[definition.key] = true
    end
  end
  for _, definition in ipairs(candidates) do
    if not active[definition.key] then
      retain(definition, definition.early)
      retain(definition, definition.continuation)
    end
  end
  return rows
end

local function route_problem(raw, definition, occupied)
  if raw.technology[definition.early.id] or raw.technology[definition.continuation.id] then
    return "another technology occupies a named material stage"
  end
  for _, route in ipairs(definition.routes) do
    if occupied[route.recipe] then return route.recipe .. " already has a productivity owner" end
  end
  local problem, retain = require("compatibility.bob_tech_materials").route_problem(raw, definition, true)
  if problem then return problem, retain end
  for _, route in ipairs(definition.routes) do
    if raw.technology[route.owner].hidden == true then return route.owner .. " is hidden", true end
  end
end

-- The new science gate is independent of the published early levels.
-- Check the same authored source as ordinary science selection. The shared
-- science pass still owns the final lab and player pack policy.
local function utility_problem(raw, active)
  local pack = "utility-science-pack"
  local selected = require("compatibility.science_bindings").select(require("platform.target"), active)
  local ok, reason = require("research.science").validate_source_contract(raw, selected.source_contracts[pack], pack)
  if not ok then return reason end
  if raw.technology[pack].hidden or raw.recipe[pack].hidden then return "hidden " .. pack end
end

function M.append(definitions, raw, copy, values, holder_only, active)
  -- During control parsing only nominate identities. Runtime admission below
  -- checks the observed final creator and both rewards before cap ownership.
  local occupied, problems, withheld = {}, {}, {}
  local ceiling, late_problem
  if not holder_only and values and values.options["mir-prototype-productivity-cap"] ~= "engine-default" then
    ceiling = require("overrides.prototype_limits").productivity_cap(values.options)
  end
  if raw then
    if not holder_only then late_problem = utility_problem(raw, active) end
    for _, technology in pairs(raw.technology) do
      local effects = type(technology) == "table" and technology.effects
      for _, effect in ipairs(type(effects) == "table" and effects or {}) do
        if type(effect) == "table" and effect.type == "change-recipe-productivity" and effect.recipe then
          occupied[effect.recipe] = true
        end
      end
    end
    if not holder_only then problems = require("compatibility.bob_angel_recovery").problems(raw, occupied) end
  end
  for _, definition in ipairs(holder_only and zinc_holder or candidates) do
    local reason, retain
    if raw then reason, retain = route_problem(raw, definition, occupied) end
    if not reason or retain then
      local selected = copy(definition)
      selected.guarded_unavailability = true
      if problems[definition.key] then
        reason = "unverified casting input from " .. problems[definition.key]
      elseif ceiling and (ceiling > 3 or ceiling <= 0) then
        reason = "casting productivity ceiling outside the qualified range"
      elseif values and values.unrestricted_modules then
        reason = "unrestricted module effects on casting inputs"
      end
      if raw and (late_problem or not raw.technology["utility-science-pack"]) then
        local late = selected.continuation
        late.unavailable_science = "utility-science-pack"
        if not raw.technology["utility-science-pack"] then
          for i, name in ipairs(late.prerequisites) do
            if name == "utility-science-pack" then table.remove(late.prerequisites, i); break end
          end
        end
        if late_problem and not reason then
          withheld[#withheld + 1] = {family=definition.key, reason=late.id .. " " .. late_problem}
        end
      end
      if ceiling and ceiling > 0 and ceiling <= 3 then selected.productivity_ceiling = ceiling end
      selected.unavailable = holder_only or reason ~= nil
      selected.record_force_disablement = holder_only
      definitions[#definitions + 1] = selected
    end
    if reason and not holder_only then withheld[#withheld + 1] = {family=definition.key, reason=reason} end
  end
  return definitions, withheld
end

local function observe_stage(definition, stage, technologies, get_history, stream, holder_only)
  if technologies == nil then return nil end
  local technology = technologies[stage.id]
  if technology == nil then return false end
  -- A hidden but enabled public stage has ambiguous spending authority.
  -- A narrow holder never permits spending, even after a later flag edit.
  if technology.valid ~= true or type(technology.hidden) ~= "boolean" or type(technology.enabled) ~= "boolean"
      or (not holder_only and technology.hidden and technology.enabled)
      or technology.name ~= stage.id or technology.level ~= (stage.first_level or 1)
      or technology.max_level ~= (stage.max_level == "infinite" and 4294967295 or stage.max_level) then
    return false
  end
  if stage.first_level and not (technology.prerequisites and technology.prerequisites[definition.early.id]) then
    return false
  end
  local percent = stream and stream.effect_percent
  if type(percent) ~= "number" or not (percent > 0 and percent < math.huge) then return false end
  local recipes = {}
  for i, route in ipairs(definition.routes) do recipes[i] = route.recipe end
  if not limits.matches(technology.effects, recipes, limits.change(percent)) then return false end
  if type(get_history) ~= "function" then return nil end
  local history = get_history("technology", stage.id)
  if type(history) ~= "table" or type(history.created) ~= "string" or history.created == "" then return nil end
  return history.created == "more-infinite-research", technology.enabled
end

-- Only the combined profiles rely on the bounded casting feed proof.
-- Narrow BobTech has always used the final named recipe limits, including
-- explicit increases applied by the player's prototype setting.
local function useful_headroom(definition, recipes, combined)
  if recipes == nil then return nil end
  for _, route in ipairs(definition.routes) do
    local recipe = recipes[route.recipe]
    local cap = recipe and recipe.maximum_productivity
    if not recipe or recipe.valid == false or type(cap) ~= "number"
        or not (cap > 0 and cap < math.huge)
        or combined and cap > definition.productivity_ceiling then return false end
  end
  return true
end

-- A final recipe limit can withhold spending on a verified stage. Failed
-- reads grant neither spending nor cancellation authority.
function M.runtime_admission(technologies, get_history, streams, recipes, holder_only)
  local function stage_status(definition, stage, dormant, early)
    local owned, enabled = observe_stage(definition, stage, technologies, get_history, streams[definition.key], dormant)
    if owned == nil then return "unobserved" end
    if not owned then return "unowned" end
    if dormant or not enabled or early == "unavailable" or early == "unowned" then return "unavailable" end
    local headroom = useful_headroom(definition, recipes, not holder_only)
    if headroom == false then return "unavailable" end
    if headroom == nil or early == "unobserved" then return "unobserved" end
    return "available"
  end
  local admission = {}
  local function check(definition, dormant)
    local early = definition.early
    for _, stage in ipairs({early, definition.continuation}) do
      local ok, status = pcall(stage_status, definition, stage, dormant, admission[early.id])
      admission[stage.id] = ok and status or "unobserved"
    end
  end
  if holder_only then
    check(zinc, true)
    check(narrow_tin, false)
  else
    for _, definition in ipairs(candidates) do check(definition, false) end
  end
  return admission
end

return M
