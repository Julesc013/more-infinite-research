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

return M
