local rows = require("rows")
local A, B, N161, N200 = rows[1].id, rows[2].id, rows[3].id, rows[4].id
local MOD, MIR = "a-mir-fixture-library-row-identity", "more-infinite-research"
local ROOT, PREFIX = "mir_research_browser", "mir_library_"
local expected = {short=B, ["161"]=N161, ["200"]=N200, queue=B, persist=N200}
local following = {short="161", ["161"]="200", ["200"]="prepare-queue", queue="persist", persist="save"}
local reloaded = false

local function emit(stage, fields)
  fields.stage, fields.tick = stage, game.tick
  log("[MIR_LIBRARY_ROW_IDENTITY] "..helpers.table_to_json(fields))
end

local function check_closure()
  local mods = script.active_mods
  assert(mods.base == "2.0.77" and mods[MOD] == "0.1.2"
    and (mods[MIR] == "5.0.20066" or mods[MIR] == "5.0.20065"), "wrong fixture closure")
  for name in pairs(mods) do assert(name == "base" or name == MOD or name == MIR, "extra fixture mod") end
end

local function english()
  local player = assert(game.players["MIR5English"], "missing owned English fixture player")
  assert(player.connected and player.locale == "en" and player.force.name == "player"
    and #game.connected_players == 1, "unexpected live fixture client")
  return player
end

local function gui(root, name, remaining)
  if root.name == name then return root end
  if remaining > 0 then
    for _, child in ipairs(root.children) do
      local result = gui(child,name,remaining-1)
      if result then return result end
    end
  end
end

local function element(player, leaf)
  return assert(gui(assert(player.gui.screen[ROOT]),PREFIX..leaf,8),"missing Library "..leaf)
end

local function selected(player)
  assert(element(player,"tabs").selected_tab_index == 1, "Library did not enter Research")
  local sprite = element(player,"detail_icon").sprite
  local list = element(player,"results")
  local item = assert(list.items[list.selected_index], "selected Research item is absent")
  local id = assert(sprite:match("^technology/(.+)$"), "selected detail lacks a native technology sprite")
  assert(item[2] == "[img=technology/"..id.."] ", "selected item and detail identify different technology")
  return id
end

local function queue(force)
  local ids = {}
  for index, technology in ipairs(force.research_queue) do ids[index] = technology.name end
  return ids
end

local function exact_queue(force, first, second)
  local ids = queue(force)
  assert(#ids == 2 and ids[1] == first and ids[2] == second
    and force.research_progress == 0, "unexpected fixture queue or debt")
  return ids
end

local function prepare_research(player)
  assert(remote.call("more-infinite-research-browser","open",player.index,
    {tab="research",family="external",search="mirrowidentity",sort="native",selected=A}), "could not open fixture Research")
  assert(selected(player) == A, "ordinary Research positive control differs")
end

script.on_init(function()
  check_closure()
  local force = game.forces.player
  assert(#force.research_queue == 0, "unexpected queue in the fresh fixture")
  for _, row in ipairs(rows) do
    local technology = assert(force.technologies[row.id], "authored native technology is absent")
    assert(technology.name == row.id and technology.enabled and not technology.researched, "wrong native row")
  end
  storage.phase = "prepare"
  log("[MIR5_LIBRARY_IDENTITY_SEED] RESULT "..helpers.table_to_json{stage="init",engine="2.0.77",mir=script.active_mods[MIR],ids={A,B,N161,N200}})
end)
script.on_load(function() reloaded = true end)
script.on_configuration_changed(function() error("this fresh fixture disallows configuration changes") end)

commands.add_command("mir-library-identity-test","Finite owned Library row identity witness.",function(event)
  assert(not event.player_index and game.is_multiplayer(), "use only the governed fixture server console")
  check_closure()
  local player = english()
  if event.parameter == "research" then
    assert(storage.phase == "prepare", "wrong Research preparation phase")
    prepare_research(player)
    storage.phase = "short"
    emit("research-ready",{player=player.index,resolution=player.display_resolution,selected=A})
  elseif event.parameter == "queue" then
    assert(storage.phase == "prepare-queue" and selected(player) == N200, "wrong queue preparation phase")
    local force = player.force
    assert(#force.research_queue == 0, "fixture requires an empty initial queue")
    force.research_queue = {force.technologies[A],force.technologies[B]}
    exact_queue(force,A,B)
    assert(remote.call("more-infinite-research-browser","open",player.index,{tab="queue"}), "could not open fixture Queue")
    local list = element(player,"queue_list")
    assert(list.selected_index == 0 and #list.items == 2, "fixture queue is not displayed")
    storage.phase = "queue"
    emit("queue-ready",{player=player.index,displayed=list.items,queue=queue(force)})
  elseif event.parameter == "save" then
    assert(storage.phase == "save" and not storage.pending and selected(player) == N200, "wrong save phase")
    storage.player, storage.phase = player.index, "saved"
    reloaded = false
    emit("saved",{player=player.index,selected=N200,queue=exact_queue(player.force,B,A)})
    game.server_save("mir-library-identity-cold")
  elseif event.parameter == "reload" then
    assert(reloaded and storage.phase == "saved" and storage.player == player.index,
      "cold observation needs the same saved player in a fresh process")
    assert(remote.call("more-infinite-research-browser","open",player.index,{}), "could not reopen saved Library")
    assert(selected(player) == N200, "cold reload did not retain the 200-character focus")
    emit("reloaded",{player=player.index,selected=N200,queue=exact_queue(player.force,B,A)})
    reloaded = false
  else
    error("unknown bounded fixture command")
  end
end)

script.on_event(defines.events.on_gui_selection_state_changed,function(event)
  local phase = storage.phase
  local item = event.element
  if not item or not item.valid or
      (item.name ~= PREFIX.."results" and item.name ~= PREFIX.."queue_list") then return end
  assert(expected[phase] and not storage.pending, "unexpected or duplicate Library input")
  local player = english()
  assert(player.index == event.player_index, "unexpected GUI event player")
  local index = item.selected_index
  local row = assert(item.items[index], "clicked row is absent")
  local evidence = {phase=phase,index=index,event_tick=event.tick,player=player.index}
  if phase == "queue" then
    assert(item == element(player,"queue_list") and element(player,"tabs").selected_tab_index == 2
      and index == 2 and row[3][2] == rows[2].title, "pre-MIR callback did not see displayed B on Queue")
    evidence.queue_before = exact_queue(player.force,A,B)
    player.force.research_queue = {player.force.technologies[B],player.force.technologies[A]}
    evidence.queue_after = exact_queue(player.force,B,A)
    assert(item.items[index][3][2] == rows[2].title, "native reorder refreshed the GUI inside the pre-MIR callback")
    evidence.displayed = B
  else
    assert(item == element(player,"results") and row[2] == "[img=technology/"..expected[phase].."] ",
      "physical input did not select the intended displayed Research row")
    evidence.displayed = expected[phase]
  end
  storage.pending = evidence
  emit("input-before-mir",evidence)
end)

script.on_event(defines.events.on_tick,function(event)
  local pending = storage.pending
  if not pending or event.tick <= pending.event_tick then return end
  local player = english()
  local id = selected(player)
  assert(id == expected[pending.phase], "Library navigated away from the clicked technology: "..id)
  local ids = queue(player.force)
  if pending.phase == "queue" or pending.phase == "persist" then
    exact_queue(player.force,B,A)
  else
    assert(#ids == 0, "research click unexpectedly queued research")
  end
  emit("selection",{phase=pending.phase,player=player.index,selected=id,length=#id,queue=ids,input_tick=pending.event_tick})
  storage.phase, storage.pending = following[pending.phase], nil
end)
