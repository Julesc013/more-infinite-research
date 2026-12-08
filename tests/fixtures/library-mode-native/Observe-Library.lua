--[[Read-only loopback observer executed by the retained graphical owner.]]
local GEAR = "recipe-prod-research_gears-1"
local force = assert(game.forces.player)
local gear = assert(force.technologies[GEAR])
assert(script.active_mods.base == "2.1.24" and script.active_mods["more-infinite-research"] == "5.0.21058")
local out = {mods=script.active_mods, tick=game.tick, connected=#game.connected_players, clients={}}
local rows, queue = {}, {}
for id, t in pairs(force.technologies) do
  rows[#rows+1] = {id, t.level, t.researched, t.enabled, t.visible_when_disabled,
    t.prototype.hidden, t.prototype.max_level}
end
table.sort(rows, function(a,b) return a[1] < b[1] end)
for _, t in ipairs(force.research_queue) do
  queue[#queue+1] = {name=t.name, level=t.level, saved=t.saved_progress,
    count=t.research_unit_count, energy=t.research_unit_energy}
end
out.world = {force=force.name, current=force.current_research and force.current_research.name or false,
  progress=force.research_progress, queue=queue, availability=rows,
  gear_bonus=force.recipes["iron-gear-wheel"].productivity_bonus}
for role, name in pairs({en="MIR5English", de="MIR5Deutsch"}) do
  local p = game.get_player(name)
  if p and p.connected then
    local row = {player_index=p.index, locale=p.locale, force=p.force.name,
      cutscene=p.controller_type == defines.controllers.cutscene, opened_gui_type=p.opened_gui_type}
    local root = p.gui.screen.mir_research_browser
    if root and root.valid then
      local tabs = root.mir_library_tabs
      local research = tabs.mir_library_research_page
      local filters = research.mir_library_filters
      local grid = filters.mir_library_filter_grid
      local content = research.mir_library_research_content
      local list = content.mir_library_list_pane
      local results = list and list.mir_library_results
      row.view = {root=root.index, tab=tabs.selected_tab_index, query=filters.mir_library_query.text,
        mode=grid.mir_library_mode_field.mir_library_mode.selected_index,
        visibility=grid.mir_library_visibility_field.mir_library_visibility.selected_index,
        items=results and results.valid and results.items or {},
        selected=results and results.valid and results.selected_index or 0}
    end
    out.clients[role] = row
  end
end
helpers.write_file("mir-repaired-pair-world.json", helpers.table_to_json(out), false)
rcon.print('{"state_file":"mir-repaired-pair-world.json"}')
