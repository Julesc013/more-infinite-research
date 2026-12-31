-- Resolved stream validation and stage rendering for explicit material
-- bindings. Adapters retain selection and raw-prototype preflight.
local cost = require("research.cost")

local M = {}
local OVERLAY = "__core__/graphics/icons/technology/constants/constant-recipe-productivity.png"

local function finite(value)
  return type(value) == "number" and value == value and value > -math.huge and value < math.huge
end

-- Bob Plates, BobTech and combined casting use the same native two-stage
-- progression. Separate IDs are required where the underlying processes
-- have distinct payment histories. Science and owners remain explicit.
function M.pair(key, early_science, early_prerequisites, late_science, late_prerequisites, early_id, late_id)
  return {
    early = {
      id = early_id or "recipe-prod-" .. key .. "-1", max_level = 3, order = "p[" .. key .. "]",
      science = early_science, prerequisites = early_prerequisites,
    },
    continuation = {
      id = late_id or "recipe-prod-" .. key .. "-4", first_level = 4,
      predecessor_count = 800, previous_count = 400, max_level = "infinite",
      order = "p[" .. key .. "__continuation]", science = late_science,
      prerequisites = late_prerequisites, show_levels_info = false, visible_when_disabled = true,
    },
  }
end

function M.stream(values, key, fail, require_max_level)
  local stream = type(values) == "table" and type(values.streams) == "table" and values.streams[key] or nil
  if type(stream) ~= "table" or type(stream.enabled) ~= "boolean"
      or not finite(stream.base_cost) or stream.base_cost < 1
      or not finite(stream.linear_increment) or stream.linear_increment < 0
      or not finite(stream.growth_factor) or stream.growth_factor < 1
      or require_max_level and (not finite(stream.max_level)
        or stream.max_level < 0 or stream.max_level ~= math.floor(stream.max_level))
      or not finite(stream.research_time) or stream.research_time <= 0
      or not finite(stream.effect_percent) or stream.effect_percent <= 0 then
    fail(key .. " resolved settings are invalid")
  end
  return stream
end

local function copy_names(names)
  local output = {}
  for index, name in ipairs(names) do output[index] = name end
  return output
end

local function ingredients(science)
  local output = {}
  for index, pack in ipairs(science) do output[index] = {pack, 1} end
  return output
end

local function effects(routes, effect_percent)
  local output = {}
  for index, route in ipairs(routes) do
    output[index] = {
      type = "change-recipe-productivity",
      recipe = route.recipe,
      change = effect_percent / 100,
    }
  end
  return output
end

local function continuation_cost(stream, stage, fail)
  local first = (stream.base_cost + 3 * stream.linear_increment) * (stream.growth_factor ^ 3)
  if not finite(first) then fail("material continuation cost is not finite") end
  return cost.continuation({
    base_cost = first,
    linear_increment = stream.base_cost,
    growth_factor = 1,
  }, stage.first_level, stage.predecessor_count, stage.previous_count)
end

function M.continuation_description(definition, stream)
  local useful = math.ceil(definition.productivity_ceiling * 100 / stream.effect_percent)
  local limit = stream.max_level > 0 and math.min(stream.max_level, useful) or useful
  return {"", {"technology-description.more-infinite-research.recipe_productivity"}, "\n",
    {"mod-setting-name.ips-max-level-stream", {"", {"description.productivity-bonus"}, ": ",
      {"item-name." .. definition.item}}}, ": ", tostring(limit)}
end

function M.technology(definition, stage, stream, fail)
  local output = {
    type = "technology",
    name = stage.id,
    icons = {
      {icon = definition.icon, icon_size = definition.icon_size},
      {icon = OVERLAY, icon_size = 128, scale = 0.5, shift = {50, 50}, floating = true},
    },
    localised_name = {"", {"description.productivity-bonus"}, ": ", {"item-name." .. definition.item}},
    localised_description = {"technology-description.more-infinite-research.recipe_productivity"},
    level = stage.first_level or 1,
    upgrade = true,
    max_level = stage.max_level,
    order = stage.order,
    prerequisites = copy_names(stage.prerequisites),
    effects = effects(definition.routes, stream.effect_percent),
    unit = {
      count_formula = stage.first_level and continuation_cost(stream, stage, fail)
        or cost.cost(stream.base_cost, stream.linear_increment, stream.growth_factor),
      time = stream.research_time,
      ingredients = ingredients(stage.science),
    },
  }
  if stage.show_levels_info ~= nil then output.show_levels_info = stage.show_levels_info end
  if stage.visible_when_disabled ~= nil then output.visible_when_disabled = stage.visible_when_disabled end
  if stream.enabled == false then output.enabled = false end
  return output
end

-- Keep the published payment vector intact when only its late science
-- unlock is unavailable. The earlier levels do not depend on this pack.
function M.withhold_science(technology, pack)
  technology.enabled = false
  technology.localised_description = {"", technology.localised_description, "\n",
    {"item-name." .. pack}, ": ", {"mir-browser.status-disabled"}}
end

-- Call only for an owned detached technology. Keep its earned native effect
-- vector and progression while withholding future research in this recipe set.
function M.retain_disabled(technology)
  technology.enabled = false
  technology.localised_description = {"", technology.localised_description, "\n",
    {"technology-description.more-infinite-research.material_process_unavailable"}}
end

return M
