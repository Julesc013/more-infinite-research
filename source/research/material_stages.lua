-- Resolved stream validation and stage rendering for explicit material
-- bindings. Adapters retain selection and raw-prototype preflight.
local cost = require("research.cost")
local generator = require("research.generator")
local limits = require("research.material_limits")
local target = require("platform.target")
local effect_value = require("platform.effect_value")

local M = {}
local OVERLAY = "__core__/graphics/icons/technology/constants/constant-recipe-productivity.png"

local function finite(value)
  return type(value) == "number" and value == value and value > -math.huge and value < math.huge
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

local function effects(routes, change)
  local output = {}
  for index, route in ipairs(routes) do
    output[index] = {
      type = "change-recipe-productivity",
      recipe = route.recipe,
      change = change,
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

local function description_limit(ceiling, change, configured_maximum)
  local useful = limits.useful_levels(ceiling, change)
  return configured_maximum > 0 and math.min(configured_maximum, useful) or useful
end

function M.continuation_description(definition, stream)
  local ceiling, change = definition.productivity_ceiling, limits.change(stream.effect_percent)
  local limit = description_limit(ceiling, change, stream.max_level)
  local description = {"technology-description.more-infinite-research.recipe_productivity"}
  -- Supported 2.1 patches can keep or quantize the authored recipe ceiling.
  -- Leave a precision-dependent limit to the Library's native observation.
  if target.id == "f210" and limit ~= description_limit(effect_value.f210_change(ceiling), change, stream.max_level) then
    return description
  end
  return {"", description, "\n",
    {"mod-setting-name.ips-max-level-stream", {"", {"description.productivity-bonus"}, ": ",
      {"item-name." .. definition.item}}}, ": ", tostring(limit)}
end

function M.technology(definition, stage, stream, fail)
  local percent = stream.effect_percent
  local applied = limits.change(percent)
  if not stage.first_level and applied ~= percent / 100 and type(log) == "function" then
    log("[more-infinite-research] " .. stage.id .. " requested +" .. percent
      .. "% per level. This Factorio edition applies +" .. applied * 100 .. "%.")
  end
  local output = generator.construct_native_technology(stage.id, {
    icons = {
      {icon = definition.icon, icon_size = definition.icon_size},
      {icon = OVERLAY, icon_size = 128, scale = 0.5, shift = {50, 50}, floating = true},
    },
    localised_name = {"", {"description.productivity-bonus"}, ": ", {"item-name." .. definition.item}},
    localised_description = {"technology-description.more-infinite-research.recipe_productivity"},
    level = stage.first_level or 1,
    max_level = stage.max_level,
    order = stage.order,
    prerequisites = copy_names(stage.prerequisites),
    effects = effects(definition.routes, limits.for_prototype(applied)),
    unit = {
      count_formula = stage.first_level and continuation_cost(stream, stage, fail)
        or cost.cost(stream.base_cost, stream.linear_increment, stream.growth_factor),
      time = stream.research_time,
      ingredients = ingredients(stage.science),
    },
    disabled = stream.enabled == false,
  })
  if stage.show_levels_info ~= nil then output.show_levels_info = stage.show_levels_info end
  if stage.visible_when_disabled ~= nil then output.visible_when_disabled = stage.visible_when_disabled end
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
