local M = {}

-- A short read must never be applied or recorded as a complete queue.
function M.validate(queue, limit)
  if type(queue) ~= "table" then return nil, "native queue is unavailable" end
  local length, count = #queue, 0
  if limit and length > limit then return nil, "unsupported native queue" end
  for index in pairs(queue) do
    if type(index) ~= "number" or index < 1 or index > length or index % 1 ~= 0 then
      return nil, "incomplete native queue"
    end
    count = count + 1
  end
  if count ~= length then return nil, "incomplete native queue" end
  return queue
end

-- A queue occurrence identifies a native technology, not a frozen level.
-- Capture the planned identities' live levels before a queue mutation
-- (after any explicitly authorized level transfer). Repetitions share one
-- native level, but must still occupy their own ordered places.
function M.capture_levels(technologies, names)
  local levels = {}
  for _, name in ipairs(names) do
    if levels[name] == nil then
      local technology = technologies[name]
      local level = technology and technology.level
      if type(level) ~= "number" or level < 1 or level > 4294967295 or level % 1 ~= 0 then
        return nil, name
      end
      levels[name] = level
    end
  end
  return levels
end

-- Compare a validated native readback with the queue supplied to the setter.
-- Setters can use names or native technology objects. Match their names at
-- every position and, when supplied, the independently captured levels.
function M.order_difference(actual, expected, levels)
  if #actual ~= #expected then return "length" end
  for index, entry in ipairs(expected) do
    local technology = actual[index]
    local name = type(entry) == "string" and entry or entry.name
    if not technology or technology.name ~= name then return "order" end
    if levels and technology.level ~= levels[name] then return "level", name end
  end
end

-- A native load can scale progress when the unit count changes. The paused
-- predecessor still supplies the authority for the transferred fraction.
function M.matches_paid_progress(original, observed, transfer)
  if original == observed then return true end
  return transfer ~= nil and type(original) == "number" and original >= 0 and original < 1
    and type(observed) == "number" and observed >= 0 and observed < 1
    and math.abs(original * transfer.terms[1] - observed * transfer.current_count) < .00001
end

return M
