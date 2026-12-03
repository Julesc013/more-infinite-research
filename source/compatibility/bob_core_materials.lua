-- Exact F210 no-Angel Bob Core material constructor.  It validates the seven
-- named routes and declared prerequisite references before returning fourteen
-- detached MIR technologies. The process-return check shares one ingredient
-- index; it does not discover owners or science progression.
local stages = require("research.material_stages")
local DEFINITIONS = require("research.bob_core_materials")
local routes = require("compatibility.material_routes")

local M = {}

local function fail(message)
  error("MIR5 F210 Bob Core material catalogue: " .. message, 3)
end

function M.applies(active_mods)
  return require("compatibility.bob_core_profile").applies(active_mods)
end

function M.technologies(values, raw, active_mods, return_context)
  if not M.applies(active_mods) then return {} end
  local streams = {}
  for index, definition in ipairs(DEFINITIONS) do
    routes.preflight(raw, definition, fail)
    streams[index] = stages.stream(values, definition.key, fail, true)
  end
  local returns = require("compatibility.material_returns")
  local context = return_context and return_context() or returns.prepare(raw)
  local unavailable = {}
  for _, definition in ipairs(DEFINITIONS) do
    unavailable[definition.key] = routes.return_reason(raw, definition, context, fail) ~= nil
  end
  local output = {}
  for index, definition in ipairs(DEFINITIONS) do
    local stream = streams[index]
    local early = stages.technology(definition, definition.early, stream, fail)
    local continuation = stages.technology(definition, definition.continuation, stream, fail)
    -- The shared caption reports the useful ceiling (150 at the captured
    -- default) when max_level is zero. Runtime still reads the effective
    -- named RecipePrototype cap after policy, so this is not a second cap
    -- policy.
    continuation.localised_description = stages.continuation_description(definition, stream)
    if unavailable[definition.key] then
      stages.retain_disabled(early)
      stages.retain_disabled(continuation)
    end
    output[#output + 1] = early
    output[#output + 1] = continuation
  end
  return output
end

return M
