-- One current report per save. Display and acknowledgement never grant
-- authority to change research or treat current observations as old evidence.
local M = {}
local KEY = "mir_migration_report"
local ROOT = "mir_migration_report_window"
local ACTIONS = "mir_migration_report_actions"
local DISMISS = "mir_migration_report_dismiss"
local CHANGES = "mir_migration_report_changes"
local RECOVERY = "mir_migration_report_recovery"
local TITLE = "MIR research upgrade"
local WARNING = "MIR loaded with a research warning"
local SUMMARY = "MIR recorded changes or uncertainty in this upgrade. You can keep playing."
local COPY = "Save under a new name to keep your original available. Factorio can autosave."
local SUPPORT = "https://github.com/Julesc013/more-infinite-research/blob/main/docs/support.md#first-upgrade"
local MARKER = "[MIR migration] incomplete historical research"
local LIMIT = 64

local sections = {
  {key="verified", label="Verified corrections"},
  {key="loss", label="Confirmed losses"},
  {key="observed", label="Current research retained. Previous terms are uncertain."},
  {key="held", label="MIR adjustments skipped"},
}

local function durable()
  return rawget(_G, "storage") or rawget(_G, "global")
end

local function current()
  local saved = durable()
  local report = saved and saved[KEY]
  if type(report) == "table" and report.schema == 1
      and type(report.entries) == "table" and type(report.holds) == "table"
      and type(report.notified) == "table" and type(report.omitted) == "number" then
    return report
  end
end

function M.available()
  local report = current()
  return report ~= nil and (#report.entries > 0 or next(report.holds) ~= nil)
end

function M.is_held(scope)
  local report = current()
  return report ~= nil and report.holds[scope] == true
end

local function unresolved(item)
  return item.disposition == "observed" or item.disposition == "held"
end

local function key(item)
  return item.code .. "\0" .. (item.family or "") .. "\0" .. tostring(item.force_index or "")
end

local function collect(item, entries, seen)
  if type(item) ~= "table" or type(item.code) ~= "string" or type(item.message) ~= "string" then return false end
  local identity = key(item)
  if seen[identity] then return false end
  seen[identity] = true
  if #entries == LIMIT then return true end
  entries[#entries + 1] = {
    code=item.code, message=item.message, detail=item.detail,
    family=item.family, force_index=item.force_index, scope=item.scope,
    disposition=item.disposition == "applied" and "verified" or item.disposition or "held",
  }
  return false
end

local function same_entries(previous, entries)
  if #previous ~= #entries then return false end
  for index, item in ipairs(entries) do
    local before = previous[index]
    if type(before) ~= "table" then return false end
    for name, value in pairs(item) do if before[name] ~= value then return false end end
    for name in pairs(before) do if item[name] == nil then return false end end
  end
  return true
end

local function same_holds(previous, active)
  for scope in pairs(previous) do if not active[scope] then return false end end
  for scope in pairs(active) do if not previous[scope] then return false end end
  return true
end

local function lines(report, diagnostics)
  local result = {}
  for _, section in ipairs(sections) do
    local heading = false
    for _, item in ipairs(report.entries) do
      if item.disposition == section.key then
        if not heading then
          result[#result + 1] = section.label
          heading = true
        end
        local scope = item.family or ""
        if item.force_index then scope = scope .. " (force " .. item.force_index .. ")" end
        result[#result + 1] = "• " .. (scope ~= "" and scope .. " — " or "") .. item.message
        if diagnostics then
          result[#result + 1] = "  [" .. item.code .. "]" .. (item.detail and " " .. item.detail or "")
        end
      end
    end
    if heading then result[#result + 1] = "" end
  end
  if report.omitted > 0 then
    result[#result + 1] = "Additional observations did not fit in this report."
  end
  if #report.entries == 0 and next(report.holds) ~= nil then
    result[#result + 1] = "MIR adjustments remain paused for some research."
  end
  result[#result + 1] = COPY
  return result
end

local function valid(element)
  return element ~= nil and element.valid ~= false
end

local function player_for(index)
  local world = rawget(_G, "game")
  if world == nil or index == nil then return nil end
  local player = world.get_player and world.get_player(index) or world.players and world.players[index]
  if valid(player) then return player end
end

local function owned_frame(screen)
  local frame = screen and screen[ROOT]
  if not valid(frame) or frame.type ~= "frame" then return end
  -- Factorio 1.0 has no LuaGuiElement tags. Check the same named controls
  -- that receive the report actions before replacing an existing window.
  local actions = frame[ACTIONS]
  if valid(actions) and actions.type == "flow"
      and valid(actions[DISMISS]) and valid(actions[CHANGES]) and valid(actions[RECOVERY]) then
    return frame
  end
end

local function show(player, page)
  local gui = player.gui
  local screen = gui and gui.screen
  local report = current()
  if not screen or not report then return false end
  local existing = screen[ROOT]
  if valid(existing) then
    if owned_frame(screen) ~= existing then return false end
    existing.destroy()
  end
  local frame = screen.add{type="frame", name=ROOT, direction="vertical", caption=page == "summary" and WARNING or TITLE}
  frame.auto_center = true
  local resolution, scale = player.display_resolution, player.display_scale or 1
  local width = resolution and math.min(480, math.max(200, math.floor(resolution.width / scale) - 32)) or 480
  if page == "summary" then
    local label = frame.add{type="label", caption=SUMMARY .. "\n" .. COPY}
    label.style.single_line = false
    label.style.maximal_width = width
  else
    local detail
    if page == "changes" then
      detail = table.concat(lines(report), "\n")
    else
      detail = "Exact recovery may be available from your preserved original save. "
        .. "Factory progress made after this upgrade stays in the upgraded copy.\n\n" .. SUPPORT
    end
    local body = frame.add{type="text-box", text=detail}
    body.read_only, body.word_wrap = true, true
    body.style.width, body.style.height = width, 164
  end
  local actions = frame.add{type="flow", name=ACTIONS, direction=width < 400 and "vertical" or "horizontal"}
  actions.add{type="button", name=DISMISS, caption="Continue playing"}
  actions.add{type="button", name=CHANGES, caption="View changes"}
  actions.add{type="button", name=RECOVERY, caption="Recovery options"}
  if type(frame.force_auto_center) == "function" then frame.force_auto_center() end
  return true
end

function M.show_details(player)
  return M.available() and show(player, "changes")
end

local function notify(player, report)
  if report.notified[player.index] then return end
  report.notified[player.index] = true
  if not show(player, "summary") and type(player.print) == "function" then
    player.print(WARNING .. ". " .. SUMMARY .. " Use /mir-migration-report to see the changes.")
  end
end

-- Only configuration and other writable events may replace the report. Omit
-- an unchanged scope. An explicit false clears a scope with verified evidence.
function M.record(incoming, holds)
  local saved = durable()
  if saved == nil then return end
  local previous = current()
  local entries, seen, active_holds, omitted = {}, {}, {}, 0
  for _, item in ipairs(incoming or {}) do
    if collect(item, entries, seen) then omitted = omitted + 1 end
  end
  if previous then
    local keep_all = #entries == 0
    for _, item in ipairs(previous.entries) do
      if (unresolved(item) or keep_all) and not (item.scope and holds and holds[item.scope] == false)
          and collect(item, entries, seen) then
        omitted = omitted + 1
      end
    end
    omitted = math.max(omitted, previous.omitted)
    for scope in pairs(previous.holds) do active_holds[scope] = true end
  end
  for scope, held in pairs(holds or {}) do active_holds[scope] = held == true or nil end
  if #entries == 0 and next(active_holds) == nil then
    if previous then saved[KEY] = nil end
    return
  end
  local changed = previous == nil or omitted ~= previous.omitted or not same_entries(previous.entries, entries)
    or not same_holds(previous.holds, active_holds)
  local uncertain, loss = omitted > 0 or next(active_holds) ~= nil, false
  for _, item in ipairs(entries) do
    uncertain = uncertain or unresolved(item)
    loss = loss or item.disposition == "loss"
  end
  local report = previous
  if changed then
    report = {schema=1, entries=entries, holds=active_holds, omitted=omitted, notified={}, warning=uncertain or loss}
    saved[KEY] = report
  end
  if uncertain and type(log) == "function" then
    log(MARKER .. " (" .. #entries .. " observations; /mir-migration-report)")
  end
  if changed and report.warning then
    local world = rawget(_G, "game")
    for _, player in pairs(world and world.connected_players or {}) do
      if valid(player) then notify(player, report) end
    end
  end
end

function M.on_player_joined(event)
  local report = current()
  local player = report and report.warning and player_for(event.player_index)
  if player then notify(player, report) end
end

function M.on_player_removed(event)
  local report = current()
  if report then report.notified[event.player_index] = nil end
end

function M.on_gui_click(event)
  local element = event and event.element
  if not valid(element) then return false end
  local name = element.name
  if name ~= DISMISS and name ~= CHANGES and name ~= RECOVERY then return false end
  local player = player_for(event.player_index)
  local frame = player and owned_frame(player.gui and player.gui.screen)
  local actions = frame and frame[ACTIONS]
  if not valid(actions) or element.parent ~= actions or actions[name] ~= element then return false end
  if name == DISMISS then frame.destroy()
  else show(player, name == CHANGES and "changes" or "recovery") end
  return true
end

function M.register_command()
  local registry = rawget(_G, "commands")
  if registry == nil or type(registry.add_command) ~= "function" then return end
  registry.add_command("mir-migration-report", "Show research changes and warnings from the latest MIR upgrade.", function(command)
    local report = current()
    local player = player_for(command.player_index)
    local write = player and player.print or rawget(_G, "log")
    if type(write) ~= "function" then return end
    if report then
      write(TITLE .. "\n" .. table.concat(lines(report, true), "\n") .. "\nRecovery options: " .. SUPPORT)
    else
      write("MIR has no recorded migration warnings for this save.")
    end
  end)
end

return M
