-- Observe native input ahead of MIR's handler, using the public Browser
-- interface only. The test's queue edits are confined to this disposable map.
local MOD = "a-mir-fixture-library-row-selection"
local MIR = "more-infinite-research"
local BROWSER = "more-infinite-research-browser"
local ROOT, PREFIX = "mir_research_browser", "mir_library_"
local A, B, C = "mir-row-selection-a", "mir-row-selection-b", "mir-row-selection-c"
local reloaded = false

local function emit(stage, fields)
  fields.stage, fields.tick = stage, game.tick
  log("[MIR_LIBRARY_SELECTION] " .. helpers.table_to_json(fields))
end

local function check_selection()
  local mods = script.active_mods
  assert(mods.base == "2.0.77" and mods[MOD] == "0.1.0"
    and (mods[MIR] == "5.0.20066" or mods[MIR] == "5.0.20067"), "unexpected fixture version")
  for name in pairs(mods) do
    assert(name == "base" or name == MOD or name == MIR, "unexpected fixture mod: " .. name)
  end
end

local function client()
  local player = assert(game.players["MIR5English"], "missing fixture client")
  assert(player.connected and player.locale == "en" and player.force.name == "player"
    and #game.connected_players == 1, "wrong live client or force")
  return player
end

local function find(root, name, depth)
  if root.name == name then return root end
  if depth < 1 then return nil end
  for _, child in ipairs(root.children) do
    local result = find(child, name, depth - 1)
    if result then return result end
  end
end

local function element(player, name)
  local root = assert(player.gui.screen[ROOT], "Library is not open")
  return assert(find(root, PREFIX .. name, 8), "missing Library element: " .. name)
end

local function verify_queue(force, expected)
  local live = force.research_queue
  assert(#live == #expected and force.research_progress == 0, "unexpected queue length or paid work")
  for index, name in ipairs(expected) do
    local actual = live[index]
    if type(actual) ~= "string" then actual = actual.name end
    local technology = force.technologies[name]
    assert(actual == name and technology.level == 1 and (technology.saved_progress or 0) == 0
      and not technology.researched, "unexpected queued item or investment: " .. name)
  end
  return expected
end

local function replace_queue(force, expected)
  local entries = {}
  for index, name in ipairs(expected) do entries[index] = assert(force.technologies[name]) end
  force.research_queue = entries
  return verify_queue(force, expected)
end

local function selected(player)
  assert(element(player, "tabs").selected_tab_index == 1, "Library did not enter Research")
  local list = element(player, "results")
  local row = assert(list.items[list.selected_index], "selected Research item is absent")
  local id = assert(element(player, "detail_icon").sprite:match("^technology/(.+)$"), "detail has no native icon")
  assert(row[2] == "[img=technology/" .. id .. "] ", "native item and detail disagree")
  return id
end

local CASES = {
  queue = {
    expected_phase = "start", field = "queue_list", tab = 2,
    input = {A, B}, shifted = {B, A}, next_phase = "queue-observed",
    options = {tab = "queue", family = "external", search = "mir row selection", sort = "name-asc", status = 1},
    shown = function(row) return row[3][2] == "MIR row selection B" end,
  },
  research = {
    expected_phase = "queue-observed", field = "results", tab = 1,
    input = {A, B, C}, shifted = {B, C}, next_phase = "research-observed",
    options = {tab = "research", family = "external", search = "mir row selection",
      sort = "name-asc", status = 4, selected = A},
    shown = function(row) return row[2] == "[img=technology/" .. B .. "] " end,
  },
}

script.on_init(function()
  check_selection()
  verify_queue(game.forces.player, {})
  storage.phase = "start"
  log("[MIR5_LIBRARY_SELECTION_SEED] RESULT " .. helpers.table_to_json{
    stage = "init", engine = "2.0.77", mir = script.active_mods[MIR], ids = {A, B, C},
  })
end)

script.on_load(function() reloaded = true end)
script.on_configuration_changed(function() error("configuration changed inside the exact selection fixture") end)

commands.add_command("mir-library-selection-test", "Run a bounded native Library observation.", function(event)
  assert(not event.player_index and game.is_multiplayer() and not storage.pending, "use the fixture server console")
  check_selection()
  local player = client()
  local action, force = event.parameter, player.force
  local research_first = action == "research-first"
  if research_first then action = "research" end
  local case = CASES[action]
  if case then
    assert(storage.phase == (research_first and "start" or case.expected_phase), "wrong selection phase")
    replace_queue(force, case.input)
    assert(remote.call(BROWSER, "open", player.index, case.options), "could not open fixture view")
    local list = element(player, case.field)
    assert(#list.items == #case.input and list.selected_index ~= 2 and case.shown(list.items[2]),
      "displayed row two does not identify B")
    if action == "research" then assert(selected(player) == A, "wrong initial Research focus") end
    storage.phase = action
    emit("ready", {phase = action, displayed = B, index = 2, queue = case.input,
      player = player.index, resolution = player.display_resolution})
  elseif action == "save" then
    assert(storage.phase == "research-observed" and selected(player) == B, "missing observed B before save")
    storage.phase, storage.player = "saved", player.index
    reloaded = false
    emit("saved", {player = player.index, selected = B, queue = verify_queue(force, CASES.research.shifted)})
    game.server_save("mir-library-selection-cold")
  elseif action == "reload" then
    assert(reloaded and storage.phase == "saved" and storage.player == player.index,
      "rejoin must be the same saved client in a fresh process")
    assert(remote.call(BROWSER, "open", player.index, {}), "could not reopen retained view")
    assert(selected(player) == B, "cold selection differs from the saved technology")
    emit("reloaded", {player = player.index, selected = B, queue = verify_queue(force, CASES.research.shifted)})
    reloaded = false
  else
    error("unknown fixture action")
  end
end)

script.on_event(defines.events.on_gui_selection_state_changed, function(event)
  local list = event.element
  if not (list and list.valid and (list.name == PREFIX .. "queue_list" or list.name == PREFIX .. "results")) then
    return
  end
  local player, phase = client(), storage.phase
  local case = assert(CASES[phase], "unexpected or duplicate native selection")
  assert(not storage.pending and player.index == event.player_index and list == element(player, case.field)
    and element(player, "tabs").selected_tab_index == case.tab and list.selected_index == 2
    and case.shown(assert(list.items[2])), "native callback did not see the displayed B before MIR")
  local before = verify_queue(player.force, case.input)
  local after = replace_queue(player.force, case.shifted)
  assert(list.valid and element(player, "tabs").selected_tab_index == case.tab
    and case.shown(assert(list.items[2])), "display refreshed before the observed stale click")
  storage.pending = {phase = phase, input_tick = event.tick, player = player.index}
  emit("input-before-mir", {phase = phase, input_tick = event.tick, displayed = B, index = 2,
    player = player.index, queue_before = before, queue_after = after})
end)

script.on_event(defines.events.on_tick, function(event)
  local pending = storage.pending
  if not pending or event.tick <= pending.input_tick then return end
  local player = client()
  local case = assert(CASES[pending.phase], "unknown pending observation")
  assert(player.index == pending.player, "input client changed before observation")
  local id = selected(player)
  local final_queue = verify_queue(player.force, case.shifted)
  emit("selection", {phase = pending.phase, input_tick = pending.input_tick, selected = id,
    player = player.index, queue = final_queue})
  assert(id == B, "Library navigated away from displayed " .. B .. " to " .. id)
  storage.pending, storage.phase = nil, case.next_phase
end)
