-- Expected uncertainty at a read-only admission boundary. Strict entrypoints
-- keep their ordinary diagnostic. Unexpected errors keep their original value.
local M = {}
local deferred = {}
local reading = 0

function M.defer(code, message, force_index, family)
  if reading == 0 then error(message, 3) end
  error(setmetatable({code=code, message=message, force_index=force_index, family=family}, deferred), 0)
end

function M.is_deferred(value)
  return type(value) == "table" and getmetatable(value) == deferred
end

function M.read(reader, ...)
  reading = reading + 1
  local ok, first, second, third = pcall(reader, ...)
  reading = reading - 1
  if ok then return first, second, third end
  if M.is_deferred(first) then return first end
  error(first, 0)
end

return M
