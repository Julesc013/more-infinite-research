-- Current data/control custody for the six authored numbered families.
-- This detached interval record establishes no historical saved authority.
local native_identity = require("research.native_continuation_identity")
local M = {}
local MAX_LEVEL = 4294967295

local function integer(value)
  return type(value) == "number" and value >= 1 and value < MAX_LEVEL and value == math.floor(value)
end

local function fail(family, reason)
  error("MIR native continuation data: " .. tostring(family) .. ": " .. reason, 3)
end

local function copy_route(family, route, nominal)
    if type(route) ~= "table" or getmetatable(route) ~= nil
        or type(route.owned) ~= "boolean" or not integer(route.level)
        or route.owned and route.level < nominal
        or route.technology ~= family .. "-" .. route.level
        or type(route.finite) ~= "table" or getmetatable(route.finite) ~= nil then
      fail(family, "invalid continuation identity")
    end
    for key in pairs(route) do
      if key ~= "technology" and key ~= "level" and key ~= "predecessor"
          and key ~= "owned" and key ~= "finite" then fail(family, "unknown route field") end
    end
    local finite, count, previous, next_level = {}, 0
    for index in pairs(route.finite) do
      if not integer(index) or index > #route.finite then fail(family, "invalid finite array") end
      count = count + 1
    end
    if count ~= #route.finite then fail(family, "sparse finite array") end
    local prefix = family .. "-"
    for index, stage in ipairs(route.finite) do
      local suffix = type(stage) == "table" and type(stage.name) == "string"
        and stage.name:sub(1, #prefix) == prefix and stage.name:sub(#prefix + 1)
      local start = suffix and tonumber(suffix)
      if not integer(start) or getmetatable(stage) ~= nil or not integer(stage.max_level)
          or suffix ~= tostring(start) and not native_identity.padded_finite_braking_eight(prefix, suffix, stage.max_level)
          or stage.max_level < start or index == 1 and start ~= 1
          or next_level ~= nil and start ~= next_level then
        fail(family, "invalid finite interval")
      end
      for key in pairs(stage) do
        if key ~= "name" and key ~= "max_level" then fail(family, "unknown finite field") end
      end
      finite[index] = {name=stage.name, max_level=stage.max_level}
      previous, next_level = stage.name, stage.max_level + 1
    end
    if route.predecessor ~= previous or next_level ~= nil and route.level ~= next_level
        or previous == nil and (route.owned or route.level ~= 1) then fail(family, "disconnected continuation") end
    return {technology=route.technology, level=route.level, predecessor=previous,
      owned=route.owned, finite=finite}
end

function M.copy(value, families)
  if value == nil then return nil end
  if type(value) ~= "table" or getmetatable(value) ~= nil then fail("routes", "invalid routes") end
  local out = {}
  for family, route in pairs(value) do
    local nominal = families[family]
    if nominal == nil then fail(family, "invalid continuation family") end
    if type(route) == "string" then
      -- Explicit data-stage omission names the affected family, without an
      -- endpoint, creation identity or entitlement for migration.
      if route == "" or #route > 512 or route:find("\0", 1, true) then fail(family, "invalid omission reason") end
      out[family] = route
    else
      out[family] = copy_route(family, route, nominal)
    end
  end
  if next(out) == nil then fail("routes", "empty routes") end
  return out
end

return M
