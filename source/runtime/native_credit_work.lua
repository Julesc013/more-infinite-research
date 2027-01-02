local M = {}
local native_queue = require("research.native_research_queue")

local function invested(progress)
  return type(progress) == "number" and progress > 0
end

-- Callers admit their own event frame and count any missing current entry.
-- Active and saved fractions can describe the same first obligation.
function M.invested_count(queued, saved, active)
  if queued > 0 then return queued end
  return (invested(saved) or invested(active)) and 1 or 0
end

function M.remaining_after_cancellation(pending, cancelled, progress)
  -- Cancelling queue entries can leave one invested level in native storage.
  -- Keep that existing obligation without granting a new one.
  return math.max(pending - cancelled, pending > 0 and invested(progress) and 1 or 0)
end

function M.prepare_move(force, transfers, fail)
  local queue, reason = native_queue.validate(force.research_queue, 1000)
  if not queue then fail(reason) end
  local current = force.current_research
  local head, progress = current and current.name, current and force.research_progress or 0
  local move = {queue={}, saved={}, names={}, head=head, progress=progress}
  local occurrences = {}
  for index, technology in ipairs(queue) do
    local name = technology.name
    local transfer = transfers[name]
    move.queue[index] = transfer and transfer.holder or name
    move.saved[name] = technology.saved_progress or 0
    occurrences[name] = (occurrences[name] or 0) + 1
  end
  if (head ~= nil and (not queue[1] or queue[1].name ~= head)) or not head and #queue > 0 then
    fail("prepared recipe work requires a settled native queue")
  end
  for name, transfer in pairs(transfers) do
    local source, holder = force.technologies[name], force.technologies[transfer.holder]
    if not source or not source.enabled or source.researched or source.level ~= transfer.level
        or source.research_unit_count ~= transfer.current_count or not holder or holder.enabled or holder.researched
        or holder.saved_progress ~= 0 or holder.research_unit_count ~= transfer.terms[1]
        or (occurrences[name] or 0) ~= transfer.queued
        or not native_queue.matches_paid_progress(transfer.active, head == name and progress or 0, transfer)
        or not native_queue.matches_paid_progress(transfer.parked, source.saved_progress or 0, transfer) then
      fail("prepared recipe work changed before transfer for " .. name)
    end
    if transfer.queued > 0 then move.replace_queue = true end
    move.saved[name], move.saved[transfer.holder] = nil, transfer.parked
    if head == name then
      move.head, move.progress = transfer.holder, transfer.active
    end
    move.names[#move.names + 1] = name
  end
  local levels, missing = native_queue.capture_levels(force.technologies, move.queue)
  if not levels then fail("cannot observe prepared recipe queue level: " .. missing) end
  move.levels = levels
  table.sort(move.names)
  return move
end

local function require_prepared_queue(force, move, fail)
  local queue = native_queue.validate(force.research_queue, 1000)
  local difference, name
  if queue then difference, name = native_queue.order_difference(queue, move.queue, move.levels) end
  if difference == "level" then
    fail(name == move.head and "native current research changed during prepared recipe transfer"
      or "native queued research level changed during prepared recipe transfer: " .. name)
  end
  if not queue or difference then
    fail(difference == "order" and "native queue reordered prepared recipe work"
      or "native queue dropped prepared recipe work")
  end
end

local function require_prepared_head(force, move, fail)
  local head = force.current_research
  if (head and head.name) ~= move.head or (head and head.level) ~= move.levels[move.head] then
    fail("native current research changed during prepared recipe transfer")
  end
end

-- Completion can legitimately expose no active research while the remaining
-- queue is already visible. Preserve that exact event frame, not a settled
-- queue assumption or a duplicate copy of unrelated technology state.
function M.observe_retained_frame(force, fail)
  local native, reason = native_queue.validate(force.research_queue, 1000)
  if not native then fail(reason) end
  local head, progress = force.current_research, force.research_progress
  local frame = {queue={}, saved={}, head=head and head.name, progress=progress}
  for index, technology in ipairs(native) do
    local name, parked = technology.name, technology.saved_progress
    if type(parked) ~= "number" or not (parked >= 0 and parked < 1) then
      fail("native parked progress is unavailable for " .. name)
    end
    frame.queue[index], frame.saved[name] = name, parked
  end
  local missing
  frame.levels, missing = native_queue.capture_levels(force.technologies, frame.queue)
  if not frame.levels then fail("cannot observe retained research level: " .. missing) end
  if native_queue.order_difference(native, frame.queue, frame.levels) then fail("native retained research levels disagree") end
  if type(progress) ~= "number" or not (progress >= 0 and progress < 1)
      or head and (frame.queue[1] ~= head.name or frame.levels[head.name] ~= head.level)
      or not head and progress ~= 0 then fail("native retained research head or progress is unavailable") end
  return frame
end

function M.require_retained_frame(force, frame, fail)
  require_prepared_queue(force, frame, fail)
  require_prepared_head(force, frame, fail)
  if force.research_progress ~= frame.progress then fail("native retained active research progress changed") end
  for name, progress in pairs(frame.saved) do
    if force.technologies[name].saved_progress ~= progress then fail("native retained parked research changed for " .. name) end
  end
end

function M.move_prepared(force, transfers, fail)
  local move = M.prepare_move(force, transfers, fail)
  for _, name in ipairs(move.names) do force.technologies[transfers[name].holder].enabled = true end
  if move.replace_queue then force.research_queue = move.queue end
  require_prepared_queue(force, move, fail)
  for _, name in ipairs(move.names) do
    local source = force.technologies[name]
    source.saved_progress, source.enabled = 0, false
  end
  for _, name in ipairs(move.queue) do
    local technology = force.technologies[name]
    local parked = move.saved[name]
    if technology.saved_progress ~= parked then technology.saved_progress = parked end
  end
  for _, name in ipairs(move.names) do
    local transfer = transfers[name]
    if transfer.queued == 0 then force.technologies[transfer.holder].saved_progress = transfer.parked end
  end
  require_prepared_head(force, move, fail)
  if move.head and force.research_progress ~= move.progress then force.research_progress = move.progress end
  for name, progress in pairs(move.saved) do
    if (force.technologies[name].saved_progress or 0) ~= progress then fail("native parked progress changed for " .. name) end
  end
  require_prepared_queue(force, move, fail)
  require_prepared_head(force, move, fail)
  if move.head and force.research_progress ~= move.progress then fail("native active progress changed during prepared recipe transfer") end
end

return M
