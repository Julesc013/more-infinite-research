-- Test-only observer of the protected, completed MIR1.1 successor copies.
-- Helper-free inputs carry the same immutable test catalogue locally; they do
-- not activate the obsolete migration controller. Older protocols keep theirs.
local INPUT_OBSERVER = script.active_mods["mir-fixture-mir5-library-native-input"]
local MIR_533_BY_OBSERVER = {
  ["0.3.15"] = { ["2.0.77"] = "5.0.20033", ["2.1.25"] = "5.0.21033" },
  ["0.3.16"] = { ["2.1.24"] = "5.0.21033" },
  ["0.3.18"] = { ["2.1.24"] = "5.0.21033" },
}
local candidate_dependencies = MIR_533_BY_OBSERVER[INPUT_OBSERVER]
local INPUT_533 = candidate_dependencies ~= nil
local MIR_533 = INPUT_533 and candidate_dependencies[script.active_mods.base]
local EXACT_533 = MIR_533 and script.active_mods["more-infinite-research"] == MIR_533
local SETTINGS_API = INPUT_OBSERVER=="0.3.10" or INPUT_OBSERVER=="0.3.11" or INPUT_OBSERVER=="0.3.12" or INPUT_OBSERVER=="0.3.13" or INPUT_OBSERVER=="0.3.14" or INPUT_OBSERVER=="0.3.18"
local settings_probe = SETTINGS_API and require("legacy-settings-search")
local SETTINGS_STAGES = {"research", "settings-options-baseline", "settings-options-repair",
  "settings-options-retained-default", "settings-options-no-match", "restore-settings-options-empty", "restore-research"}
local CURRENT_517 = INPUT_OBSERVER=="0.3.14" or INPUT_OBSERVER=="0.4.8"
local CURRENT_514 = INPUT_OBSERVER=="0.3.13" or INPUT_OBSERVER=="0.4.7"
local CURRENT_513 = INPUT_OBSERVER=="0.3.12" or INPUT_OBSERVER=="0.4.6"
local CURRENT_512 = INPUT_OBSERVER=="0.3.11" or INPUT_OBSERVER=="0.4.5"
local CURRENT_511 = INPUT_OBSERVER=="0.3.9" or INPUT_OBSERVER=="0.4.4" or INPUT_OBSERVER=="0.3.10"
local CURRENT_510 = INPUT_OBSERVER=="0.3.8" or INPUT_OBSERVER=="0.4.3"
local CURRENT_509 = INPUT_OBSERVER=="0.3.7"
local HELPER_FREE_INPUT = INPUT_533 or INPUT_OBSERVER=="0.3.5" or INPUT_OBSERVER=="0.4.1" or INPUT_OBSERVER=="0.3.6" or INPUT_OBSERVER=="0.4.2" or CURRENT_509 or CURRENT_510 or CURRENT_511 or CURRENT_512 or CURRENT_513 or CURRENT_514 or CURRENT_517
local historical = HELPER_FREE_INPUT and require("catalogue")
  or require("__mir-fixture-mir5-migration-origin-f200-110-source__/catalogue")
local KEY, INTERFACE = "mir5_library_native_input", "mir5-library-native-input"
local BROWSER = "more-infinite-research-browser"
local ROOT, FILTERS, QUERY = "mir_research_browser", "mir_library_filters", "mir_library_query"
local OTHER, OTHER_QUERY = "mir5_input_other", "mir5_input_other_query"
local CURRENT_508 = INPUT_OBSERVER=="0.3.6" or INPUT_OBSERVER=="0.4.2"
-- The authored Research page hierarchy introduced in8 is retained in9.
local CURRENT_LAYOUT = INPUT_533 or CURRENT_508 or CURRENT_509 or CURRENT_510 or CURRENT_511 or CURRENT_512 or CURRENT_513 or CURRENT_514 or CURRENT_517
local DEFER_IMPORTED_BASELINE = EXACT_533 or (INPUT_OBSERVER=="0.3.4" or HELPER_FREE_INPUT) and
  (script.active_mods["more-infinite-research"]=="5.0.20007" or script.active_mods["more-infinite-research"]=="5.0.21007" or (CURRENT_508 and (script.active_mods["more-infinite-research"]=="5.0.20008" or script.active_mods["more-infinite-research"]=="5.0.21008")) or (CURRENT_509 and (script.active_mods["more-infinite-research"]=="5.0.20009" or script.active_mods["more-infinite-research"]=="5.0.21009")) or (CURRENT_510 and (script.active_mods["more-infinite-research"]=="5.0.20010" or script.active_mods["more-infinite-research"]=="5.0.21010")) or (CURRENT_511 and (script.active_mods["more-infinite-research"]=="5.0.20011" or script.active_mods["more-infinite-research"]=="5.0.21011")) or (CURRENT_512 and (script.active_mods["more-infinite-research"]=="5.0.20012" or script.active_mods["more-infinite-research"]=="5.0.21012")) or (CURRENT_513 and (script.active_mods["more-infinite-research"]=="5.0.20013" or script.active_mods["more-infinite-research"]=="5.0.21013")) or (CURRENT_514 and (script.active_mods["more-infinite-research"]=="5.0.20014" or script.active_mods["more-infinite-research"]=="5.0.21014")) or (CURRENT_517 and script.active_mods.base=="2.1.24" and script.active_mods["more-infinite-research"]=="5.0.21017"))
local ALLOW_REMOVED_INDEX_REUSE = EXACT_533 or (INPUT_OBSERVER=="0.3.3" and (
  (script.active_mods.base=="2.0.77" and script.active_mods["more-infinite-research"]=="5.0.20001")
  or (script.active_mods.base=="2.1.23" and script.active_mods["more-infinite-research"]=="5.0.21001")))
  or ((INPUT_OBSERVER=="0.3.4" or HELPER_FREE_INPUT) and (
    (script.active_mods.base=="2.0.77" and (script.active_mods["more-infinite-research"]=="5.0.20001"
      or script.active_mods["more-infinite-research"]=="5.0.20007" or (CURRENT_508 and script.active_mods["more-infinite-research"]=="5.0.20008") or (CURRENT_509 and script.active_mods["more-infinite-research"]=="5.0.20009") or (CURRENT_510 and script.active_mods["more-infinite-research"]=="5.0.20010") or (CURRENT_511 and script.active_mods["more-infinite-research"]=="5.0.20011") or (CURRENT_512 and script.active_mods["more-infinite-research"]=="5.0.20012") or (CURRENT_513 and script.active_mods["more-infinite-research"]=="5.0.20013") or (CURRENT_514 and script.active_mods["more-infinite-research"]=="5.0.20014")))
    or (script.active_mods.base=="2.1.23" and (script.active_mods["more-infinite-research"]=="5.0.21001"
      or script.active_mods["more-infinite-research"]=="5.0.21007" or (CURRENT_508 and script.active_mods["more-infinite-research"]=="5.0.21008") or (CURRENT_509 and script.active_mods["more-infinite-research"]=="5.0.21009") or (CURRENT_510 and script.active_mods["more-infinite-research"]=="5.0.21010") or (CURRENT_511 and script.active_mods["more-infinite-research"]=="5.0.21011") or (CURRENT_512 and script.active_mods["more-infinite-research"]=="5.0.21012") or (CURRENT_513 and script.active_mods["more-infinite-research"]=="5.0.21013") or (CURRENT_514 and script.active_mods["more-infinite-research"]=="5.0.21014")))
    or (CURRENT_517 and script.active_mods.base=="2.1.24" and script.active_mods["more-infinite-research"]=="5.0.21017")))
local GEAR, MINING = "recipe-prod-research_gears-1", "recipe-prod-research_mining_drill-1"
local IDS = {"mir-legacy-module-credit-speed-module", "mir-legacy-module-credit-productivity-module",
  "mir-legacy-module-credit-efficiency-module", "mir-legacy-cannon-credit-rocket-shooting-speed"}
local FORCES = {"player", "mir5-migration-origin-f200-110-foreign", "mir5-migration-origin-f200-110-detached"}
local tech_names, recipe_names, recipe_set = {}, {}, {}
for id, effects in pairs(historical.rows) do
  tech_names[#tech_names+1] = id
  for _, effect in ipairs(effects) do
    if effect.type == "change-recipe-productivity" then recipe_set[effect.recipe] = true end
  end
end
table.sort(tech_names)
if #tech_names ~= 31 then error("native input fixture requires the exact31-row historical contract") end
for _, id in ipairs(IDS) do tech_names[#tech_names+1] = id end
for id in pairs(recipe_set) do recipe_names[#recipe_names+1] = id end
table.sort(recipe_names)
local refs, loaded_restart = {}, false
local function fail(message) error("[mir5-library-native-input] " .. message) end
local function valid(value) return value ~= nil and value.valid ~= false end
local function close(a, b) return type(a)=="number" and type(b)=="number" and math.abs(a-b)<.000001 end
local function state()
  local value = storage[KEY]
  if type(value)~="table" or value.schema~=1 then fail("observer state is absent") end
  return value
end
local function player(index)
  local value = index and game.get_player(index)
  if not valid(value) then fail("observed player is absent") end
  return value
end
local function client_role(p)
  if p.name=="MIR5English" then return "en" end
  if p.name=="MIR5Deutsch" then return "de" end
  fail("unexpected native client name")
end
local function pair()
  local s=state();local en,de=player(s.en_index),player(s.de_index)
  if client_role(en)~="en" or client_role(de)~="de" or not en.connected or not de.connected or en.locale~="en" or de.locale~="de" or en==de
      or en.force~=game.forces.player or de.force~=en.force then fail("actual EN/DE pair differs") end
  local count=0;for _ in pairs(game.connected_players) do count=count+1 end
  if count~=2 then fail("exactly two connected native clients are required") end
  return en,de
end
local function world()
  local result={}
  for _, name in ipairs(FORCES) do
    local force=game.forces[name]
    if not valid(force) then fail("protected source force is absent") end
    local rows,recipes,queue={},{},{}
    for _, id in ipairs(tech_names) do
      local value=force.technologies[id]
      if not valid(value) then fail("protected technology is absent: "..id) end
      rows[#rows+1]={id,value.level,value.researched,value.enabled,value.visible_when_disabled,value.saved_progress or 0}
    end
    for _, id in ipairs(recipe_names) do
      local value=force.recipes[id]
      if not valid(value) then fail("protected recipe is absent: "..id) end
      recipes[#recipes+1]={id,value.productivity_bonus}
    end
    for _, value in ipairs(force.research_queue or {}) do
      if #queue>=8 then fail("source queue exceeds its finite bound") end
      queue[#queue+1]=value.name
    end
    result[#result+1]={name=name,index=force.index,rows=rows,recipes=recipes,queue=queue,
      current=force.current_research and force.current_research.name or false,progress=force.research_progress,
      mining=force.manual_mining_speed_modifier,battery=force.worker_robots_battery_modifier,
      cannon=force.get_gun_speed_modifier("cannon-shell")}
  end
  return result
end
local function assert_world()
  local s=state();local actual=world()
  if s.native==nil then fail("imported baseline is not ready") end
  for index, expected in ipairs(s.native) do
    local value=actual[index]
    if value.name~=expected.name or value.index~=expected.index or value.current~=expected.current
        or not close(value.progress,expected.progress) or not close(value.mining,expected.mining)
        or not close(value.battery,expected.battery) or not close(value.cannon,expected.cannon)
        or #value.queue~=#expected.queue then fail("native force/queue/aggregate changed") end
    for j,id in ipairs(expected.queue) do if value.queue[j]~=id then fail("native queue identity changed") end end
    for j,row in ipairs(expected.rows) do
      local current=value.rows[j]
      for k=1,5 do if current[k]~=row[k] then fail("retained native technology changed: "..row[1]) end end
      if not close(current[6],row[6]) then fail("retained saved progress changed") end
    end
    for j,row in ipairs(expected.recipes) do
      if value.recipes[j][1]~=row[1] or not close(value.recipes[j][2],row[2]) then fail("retained recipe effect changed") end
    end
  end
end
local function location(root)
  local value=valid(root) and root.location
  if type(value)~="table" or type(value.x)~="number" or type(value.y)~="number" then fail("native root location is absent") end
  return {x=value.x,y=value.y}
end
-- The published MIR5 tree had root filters and a direct tab body.  A page,
-- when present, must be the expected owned page; never fall back through it.
local function filter_control(root, filters, name)
  local tabs = valid(root) and root.mir_library_tabs
  local page = valid(tabs) and tabs.mir_library_research_page or nil
  if page == nil then
    if CURRENT_LAYOUT and valid(root) then fail("authored research page is absent") end
    return valid(filters) and filters[name] or nil
  end
  if not valid(filters) then return nil end
  if CURRENT_LAYOUT and (filters.parent~=page or filters.get_mod()~="more-infinite-research") then fail("authored research filters are foreign") end
  local grid = valid(filters) and filters.mir_library_filter_grid
  local expected_columns=2
  if INPUT_533 or CURRENT_512 or CURRENT_513 or CURRENT_514 or CURRENT_517 then
    -- The fixed native style bounds expose the authored logical frame width;
    -- LuaStyle.width itself is write-only on both admitted engines.
    local width=root.style.maximal_width
    if type(width)~="number" or width~=math.floor(width) or width<1 or width==math.huge
        or root.style.minimal_width~=width then fail("authored research frame width is malformed") end
    expected_columns=width>=960 and 5 or (width>=620 and 3 or (width>=440 and 2 or 1))
  end
  if not valid(filters) or filters.type ~= "flow" or filters.direction ~= "vertical"
      or not valid(grid) or grid.type ~= "table" or grid.column_count ~= expected_columns then
    fail("authored research filter grid is malformed")
  end
  if CURRENT_LAYOUT and (grid.parent~=filters or grid.get_mod()~="more-infinite-research") then fail("authored research filter grid is foreign") end
  if name == "mir_library_query" then
    local query=filters[name]
    if CURRENT_LAYOUT and (not valid(query) or query.type~="textfield" or query.parent~=filters or query.get_mod()~="more-infinite-research") then fail("authored research query is malformed or foreign") end
    return query
  end
  local field = grid[name .. "_field"]
  local control = valid(field) and field[name]
  if not valid(field) or field.type ~= "flow" or field.direction ~= "vertical"
      or not valid(field[name .. "_label"]) or not valid(control) or control.type ~= "drop-down" then
    fail("authored research filter field is malformed")
  end
  if CURRENT_LAYOUT and (field.parent~=grid or control.parent~=field or field.get_mod()~="more-infinite-research" or control.get_mod()~="more-infinite-research") then fail("authored research filter field is foreign") end
  return control
end

local function research_parts(root)
  local tabs=valid(root) and root.mir_library_tabs or nil
  local page=valid(tabs) and tabs.mir_library_research_page or nil
  if page ~= nil then
    if not valid(tabs) or tabs.type~="tabbed-pane" or not valid(page) or page.type~="scroll-pane"
        or (page.get_mod and page.get_mod()~="more-infinite-research") then fail("native research page is malformed or foreign") end
    if CURRENT_LAYOUT and (tabs.parent~=root or page.parent~=tabs or tabs.get_mod()~="more-infinite-research") then fail("native research page is malformed or foreign") end
    filter_control(root, page[FILTERS], QUERY)
    return page[FILTERS],page.mir_library_research_content
  end
  if CURRENT_LAYOUT and valid(root) then fail("authored research page is absent") end
  return (valid(root) and root[FILTERS] or nil),(valid(tabs) and tabs.mir_library_research_content or nil)
end
local function parts(p)
  local root=p.gui.screen[ROOT];local filters=research_parts(root)
  local query=valid(filters) and filters[QUERY]
  if not valid(root) or root.type~="frame" or root.get_mod()~="more-infinite-research"
      or not valid(query) or query.type~="textfield" then fail("native Library root/query is absent or foreign") end
  return root,query
end
local function open(p,search,selected,sort)
  if remote.call(BROWSER,"open",p.index,{search=search,selected=selected,family="mir",sort=sort or "progression",visibility=1,tab="research"})~=true then fail("public Library open failed") end
end
local function personal(en,de,english_query)
  local er,eq=parts(en);local dr,dq=parts(de)
  if eq.text~=english_query or dq.text~=MINING or er==dr or eq==dq then fail("personal query/roots differ") end
  return er,eq,dr,dq
end
local function assert_retained(en,de,query)
  local er,eq,dr,dq=personal(en,de,query)
  if er~=refs.en_root or eq~=refs.en_query or dr~=refs.de_root or dq~=refs.de_query then fail("native refresh replaced a live root/query") end
  assert_world()
end
local function selected_title(root, detail)
  local tabs=valid(root) and root.mir_library_tabs
  if not (valid(tabs) and tabs.mir_library_research_page ~= nil) then return valid(detail) and detail.mir_library_detail_title end
  local facts=valid(detail) and detail.mir_library_research_facts
  local heading=valid(facts) and facts.mir_library_detail_heading or nil
  if not valid(facts) or facts.type~="scroll-pane" or not valid(heading) or heading.type~="flow" or heading.direction~="horizontal"
      or not valid(heading.mir_library_detail_icon) then return nil end
  return heading.mir_library_detail_title
end
local function browser_list_parts(content)
  local pane = valid(content) and content.mir_library_list_pane or nil
  if pane == nil then
    return valid(content) and content.mir_library_results or nil, valid(content) and content.mir_library_actions or nil
  end
  if not valid(pane) or pane.type ~= "flow" or pane.direction ~= "vertical"
      or (pane.get_mod and pane.get_mod() ~= "more-infinite-research") then
    fail("native research list pane is malformed or foreign")
  end
  return pane.mir_library_results, pane.mir_library_actions
end

local function exclusion_probe(en,de)
  for _, p in ipairs({en,de}) do
    for _, family in ipairs({"all","external"}) do
      local ordinary=family=="all" and GEAR or "automation"
      if remote.call(BROWSER,"open",p.index,{search=ordinary,selected=ordinary,family=family,visibility=1,tab="research"})~=true then fail("ordinary positive query failed") end
      local _,ordinary_content=research_parts(p.gui.screen[ROOT])
      local ordinary_results,ordinary_actions=browser_list_parts(ordinary_content)
      if not valid(ordinary_content) or not valid(ordinary_results) or #ordinary_results.items<1
          or ordinary_results.selected_index<1
          or (ordinary_content.type=="table" and ordinary_content.column_count~=2)
          or (ordinary_content.type=="scroll-pane" and ordinary_content.vertical_scroll_policy~="auto")
          or (ordinary_content.type~="table" and ordinary_content.type~="scroll-pane")
          or ordinary_content.mir_library_detail.type~="scroll-pane"
          or not valid(selected_title(p.gui.screen[ROOT], ordinary_content.mir_library_detail))
          or ordinary_actions.mir_library_open_native.enabled~=true then fail("ordinary inspection positive control failed") end
      for _, id in ipairs(IDS) do
        if remote.call(BROWSER,"open",p.index,{search=id,selected=id,family=family,visibility=1,tab="research"})~=true then fail("private query failed") end
        local root=p.gui.screen[ROOT];local filters=research_parts(root)
        local _,content=research_parts(root)
        local results,actions=browser_list_parts(content)
        local detail=valid(content) and content.mir_library_detail
        local button=valid(actions) and actions.mir_library_open_native
        if not valid(filters) or not valid(content) or filters[QUERY].text~=id or filter_control(root, filters, "mir_library_family").selected_index~=(family=="all" and 2 or 3)
            or (content.type=="table" and content.column_count~=2)
            or (content.type=="scroll-pane" and content.vertical_scroll_policy~="auto")
            or (content.type~="table" and content.type~="scroll-pane")
            or not valid(results) or #results.items~=0 or results.selected_index~=0
            or not valid(detail) or detail.type~="scroll-pane" or valid(detail.mir_library_detail_title) or valid(detail.mir_library_research_facts) or not valid(detail.mir_library_detail_empty)
            or not valid(button) or button.enabled~=false then fail("imported private research/action exposed") end
      end
    end
  end
  local s=state();s.private_queries=s.private_queries+16
  assert_world()
end
local function check_imported_literals()
  for _, name in ipairs(FORCES) do
    local force=game.forces[name]
    for index,id in ipairs(IDS) do
      local value=force.technologies[id]
      if not valid(value) or value.level~=(index<4 and 2 or 1) or value.researched~=false
          or value.enabled~=false or value.visible_when_disabled~=false or value.prototype.hidden~=true then
        local observed=valid(value) and ("level="..tostring(value.level)..",researched="..tostring(value.researched)
          ..",enabled="..tostring(value.enabled)..",visible_when_disabled="..tostring(value.visible_when_disabled)
          ..",hidden="..tostring(value.prototype.hidden)) or "absent"
        fail("imported credit baseline differs: "..name.."/"..id.." ["..observed.."]")
      end
    end
    for _, id in ipairs({"speed-module","productivity-module","efficiency-module"}) do
      if not close(force.recipes[id].productivity_bonus,.11) then fail("actual imported module effect differs") end
    end
  end
  local force=game.forces.player
  if force.technologies[GEAR].level~=3 or not close(force.recipes["iron-gear-wheel"].productivity_bonus,.2) then fail("completed imported gear baseline differs") end
  if HELPER_FREE_INPUT then
    -- Original1.1 catalogue and accepted direct-successor work/cold records:
    -- all non-gear rows have one paid level; only player gears have two.
    for index,name in ipairs(FORCES) do
      local current=game.forces[name];local expected_recipes={}
      for id,effects in pairs(historical.rows) do
        local value=current.technologies[id]
        local completed=id==GEAR and (index==1 and 2 or 0) or 1
        if not valid(value) or value.level~=completed+1 or value.researched~=false
            or value.enabled~=true or value.visible_when_disabled~=false then fail("helper-free historical row differs: "..name.."/"..id) end
        for _,effect in ipairs(effects) do
          if effect.type=="change-recipe-productivity" then
            expected_recipes[effect.recipe]=(expected_recipes[effect.recipe] or 0)+effect.change*completed
          end
        end
      end
      for recipe,expected in pairs(expected_recipes) do
        local value=current.recipes[recipe]
        if not valid(value) or not close(value.productivity_bonus,expected) then fail("helper-free historical recipe differs: "..name.."/"..recipe) end
      end
      if not close(current.manual_mining_speed_modifier,0) or not close(current.worker_robots_battery_modifier,.1) then fail("helper-free native aggregate differs") end
      local queue=current.research_queue or {}
      if index==2 then
        if not current.current_research or current.current_research.name~=GEAR or #queue~=2
            or queue[1].name~=GEAR or queue[2].name~="recipe-prod-research_plastic-1"
            or not close(current.research_progress,.42/8000) then fail("helper-free foreign work differs") end
      elseif current.current_research~=nil or #queue~=0 or not close(current.research_progress,0) then fail("helper-free idle work differs") end
      local saved=current.technologies[GEAR].saved_progress or 0
      if not close(saved,index==3 and .27/8000 or 0) then fail("helper-free detached work differs") end
    end
  end
end
local function geometry(p)
  if not valid(p) then return nil end
  local root=p.gui.screen[ROOT]
  if not valid(root) then root=p.gui.screen[OTHER] end
  if not valid(root) then return nil end
  return {location=location(root),style_maximal_width=root.style.maximal_width,display_scale=p.display_scale,display_resolution=p.display_resolution}
end
local function observed_opened(p, root)
  local ok, opened=pcall(function() return p.opened end)
  if not ok then return "getter-error",false,nil,false end
  return type(opened),valid(root) and opened~=nil and opened==root or false,opened,true
end
local function input_state(p)
  if not valid(p) then return false end
  local root=p.gui.screen[ROOT];local filters=research_parts(root) or nil
  local query=valid(filters) and filters[QUERY] or nil
  local other=p.gui.screen[OTHER];local other_query=valid(other) and other[OTHER_QUERY] or nil
  local opened_kind,opened_is_library_root,opened,opened_available=observed_opened(p,root)
  return {library_open=valid(root)==true,
    library_query=valid(query) and query.type=="textfield" and query.text or false,
    foreign_open=valid(other)==true and opened_available and opened==other,
    foreign_query=valid(other_query) and other_query.type=="textfield" and other_query.text or false,
    opened_kind=opened_kind,opened_is_library_root=opened_is_library_root}
end
-- Read-only identity witness: comparisons are against retained live objects, not names alone.
local function target_witness(p, root_ref, query_ref, root_name, query_name, filters_name)
  if not valid(p) then return false end
  local root=p.gui.screen[root_name]
  local parent=nil
  if valid(root) then if filters_name then parent=research_parts(root) else parent=root end end
  local query=valid(parent) and parent[query_name] or nil
  local _,_,opened,opened_available=observed_opened(p,root)
  local rv,pv,qv=valid(root)==true,valid(parent)==true,valid(query)==true
  return {root_same=rv and root==root_ref,query_same=qv and query==query_ref,
    root_valid=rv,parent_valid=pv,query_valid=qv,parent_visible=pv and parent.visible==true or false,
    parent_enabled=pv and parent.enabled==true or false,root_type=rv and root.type or false,
    query_type=qv and query.type or false,root_visible=rv and root.visible==true or false,
    query_visible=qv and query.visible==true or false,root_enabled=rv and root.enabled==true or false,
    query_enabled=qv and query.enabled==true or false,opened_is_root=rv and opened_available and opened==root or false,
    root_player_index=rv and root.player_index or false,query_player_index=qv and query.player_index or false}
end
local function controller_type(p)
  local ok,value=pcall(function()return p.controller_type end)
  return ok and type(value)=="number" and value or false
end
local function controller_constants()
  local ok,value=pcall(function()return defines.controllers end)
  if not ok or type(value)~="table" then return false end
  local character,cutscene=value.character,value.cutscene
  if type(character)~="number" or type(cutscene)~="number" or character==cutscene then return false end
  return {character=character,cutscene=cutscene}
end
local function inspect_opened_snapshot(en,de)
  return {tick=game.tick,en_input=input_state(en),de_input=input_state(de),
    en_controller_type=controller_type(en),de_controller_type=controller_type(de)}
end
local function observe_removal(s)
  local observed={removed_events=s.removed_events,
    remaining_player_valid=valid(game.get_player(s.removed_index))==true,
    retained_de_root_valid=valid(refs.de_root)==true,retained_de_query_valid=valid(refs.de_query)==true}
  s.removal_observation=observed
  log("[MIR5_LIBRARY_NATIVE_INPUT_REMOVE_DE] removed_events="..tostring(observed.removed_events)
    .." remaining_player_valid="..tostring(observed.remaining_player_valid)
    .." retained_de_root_valid="..tostring(observed.retained_de_root_valid)
    .." retained_de_query_valid="..tostring(observed.retained_de_query_valid))
  return observed
end
local function report()
  local s=storage[KEY];if type(s)~="table" then return nil end
  if s.native==nil then fail("imported baseline is not ready") end
  local en=s.en_index~=nil and game.get_player(s.en_index) or nil
  local de=s.de_index~=nil and game.get_player(s.de_index) or nil
  return {schema=1,case="library-native-input-imported110",phase=s.phase,tick=game.tick,
    actual_joins=s.joins,actual_text_events=s.text_events,actual_library_closed_events=s.closed_events,
    actual_query_clicks=s.query_clicks,actual_other_clicks=s.other_clicks,
    en_library_target=target_witness(en,refs.en_root,refs.en_query,ROOT,QUERY,FILTERS),
    en_foreign_target=target_witness(en,refs.other,refs.other_query,OTHER,OTHER_QUERY,nil),
    actual_library_close_observations=s.close_observations,
    close_expected=s.close_expected and {phase=s.close_expected.phase,player_index=s.close_expected.player_index,ordinal=s.close_expected.ordinal} or false,
    actual_drag_events=s.drag_events,actual_effect_reset_events=s.reset_events,requested_native_resets=s.requested_resets,actual_removed_events=s.removed_events,
    removal_observation=s.removal_observation or false,
    initial_location=s.initial_location,drag_baseline=s.drag_baseline,drag_events_before=s.drag_events_before,
    private_queries=s.private_queries,en_index=s.en_index or false,de_index=s.de_index or false,
    en_name=valid(en) and en.name or false,de_name=valid(de) and de.name or false,
    en_locale=valid(en) and en.locale or false,de_locale=valid(de) and de.locale or false,
    en_connected=valid(en) and en.connected or false,de_connected=valid(de) and de.connected or false,
    en_input=input_state(en),de_input=input_state(de),
    en_controller_type=controller_type(en),de_controller_type=controller_type(de),
    controller_constants=controller_constants(),
    inspect_opened_snapshots=refs.inspect_opened_snapshots or false,
    legacy_settings_search=s.legacy_settings_search or false,
    removed_index=s.removed_index or false,readonly_imported_probe=s.imported_probe_verified==true,
    imported_earnings=true,fixture_seeds_credit=false,load_observed=loaded_restart,
    en_geometry=s.en_index and geometry(game.get_player(s.en_index)) or nil,
    de_geometry=s.de_index and geometry(game.get_player(s.de_index)) or nil,
    original_preservation_fixture_required=not HELPER_FREE_INPUT,performance_acceptance=false,release_qualification=false}
end
local function phase(expected)
  local s=state();if s.phase~=expected then fail("step out of order: "..s.phase.." expected "..expected) end
  return s
end
local function closed(expected)
  local s=state();local en=player(s.en_index)
  if s.closed_events~=expected or s.close_expected~=nil or not s.last_close or s.last_close.ordinal~=expected
      or valid(refs.en_root) or valid(refs.en_query) or valid(en.gui.screen[ROOT]) then fail("actual key did not retire the Library root/query") end
  assert_world();return en
end
local function opened_scalar(value, getter)
  local ok, result=pcall(getter)
  if not ok then return "<getter-error>" end
  if result==nil then return "<absent>" end
  if type(result)=="string" then return result end
  return "<"..type(result)..">"
end
local function close_scalar(value)
  local kind=type(value)
  if value==nil then return false end
  if kind=="string" or kind=="number" or kind=="boolean" then return value end
  return "<"..kind..">"
end
local function opened_diagnostic(en, root)
  local opened_ok, opened=pcall(function()return en.opened end)
  if not opened_ok then return "opened_getter=<error>" end
  local equal_ok, equal=pcall(function()return opened==root end)
  local valid_ok, is_valid=pcall(function()return opened~=nil and opened.valid==true end)
  local opened_name=opened_scalar(opened,function()return opened and opened.name end)
  local opened_mod=opened_scalar(opened,function()
    local getter=opened and opened.get_mod
    return type(getter)=="function" and getter() or nil
  end)
  local root_name=opened_scalar(root,function()return root.name end)
  local root_mod=opened_scalar(root,function()
    local getter=root.get_mod
    return type(getter)=="function" and getter() or nil
  end)
  return "opened_type="..type(opened).." opened_is_root="..tostring(equal_ok and equal==true)
    .." opened_valid="..tostring(valid_ok and is_valid==true).." opened_name="..opened_name
    .." opened_mod="..opened_mod.." root_name="..root_name.." root_mod="..root_mod
end
local function arm_close(en, expected_phase)
  local s=state()
  if s.close_expected~=nil or not valid(refs.en_root) or not valid(refs.en_query) or en.opened~=refs.en_root then
    fail("declared key close has no owned opened Library: "..opened_diagnostic(en,refs.en_root))
  end
  s.close_expected={phase=expected_phase,player_index=en.index,ordinal=s.closed_events+1}
end
local function settings_peer(p)
  local root,query=parts(p);local tabs=root.mir_library_tabs
  local page=tabs.mir_library_settings_content
  local field=valid(page) and page.mir_library_settings_query or nil
  local dynamic=valid(page) and page.mir_library_settings_dynamic or nil
  local list=valid(dynamic) and dynamic.mir_library_settings_list or nil
  local count=valid(dynamic) and dynamic.mir_library_settings_count or nil
  local scope=valid(dynamic) and dynamic.mir_library_settings_scope_label or nil
  if valid(list) and (type(list.items)~="table" or #list.items>2048) then fail("peer Settings list bound differs") end
  return root,query,helpers.table_to_json({tabs.selected_tab_index,query.text,
    valid(field) and field.text or false,valid(list) and list.items or false,
    valid(count) and count.caption or false,valid(scope) and scope.caption or false})
end
local function assert_settings_peer(p)
  local root,query,value=settings_peer(p)
  if root~=refs.settings_peer_root or query~=refs.settings_peer_query or value~=refs.settings_peer_value then
    fail("Settings API changed the other client's view")
  end
end
local function start_settings_api()
  if not SETTINGS_API then fail("Settings API composition requires its exact observer") end
  phase("waiting-clients");local s=state();local en,de=pair();assert_world();check_imported_literals()
  if s.legacy_settings_search~=nil then fail("Settings API composition was already started") end
  open(en,GEAR,GEAR);open(de,MINING,MINING,"native");assert_world()
  refs.settings_probes={}
  for index,p in ipairs({en,de}) do
    refs.settings_probes[index]=settings_probe.new({player=p,assert_world=assert_world,
      tick=function()return game.tick end,research_query=index==1 and GEAR or MINING})
  end
  s.legacy_settings_search={actor=1,stage=1,completed=false,observations={}}
  s.phase="settings-api-prepare"
end
local function advance_settings_api(check)
  if not SETTINGS_API then fail("Settings API composition requires its exact observer") end
  phase(check and "settings-api-check" or "settings-api-prepare")
  local s=state();local route=s.legacy_settings_search;local en,de=pair();assert_world()
  if not route or not refs.settings_probes then fail("Settings API composition cannot resume a partial probe") end
  local probe=refs.settings_probes[route.actor];local stage=SETTINGS_STAGES[route.stage]
  local peer=route.actor==1 and de or en
  if not check then
    refs.settings_peer_root,refs.settings_peer_query,refs.settings_peer_value=settings_peer(peer)
    probe.prepare(stage);assert_world();assert_settings_peer(peer)
    route.ready_tick=game.tick+30;s.phase="settings-api-check"
    return
  end
  assert_settings_peer(peer)
  local observation=probe.check(stage);assert_world();assert_settings_peer(peer)
  route.observations[#route.observations+1]={role=route.actor==1 and "en" or "de",stage=stage,
    tick=game.tick,observation=observation}
  route.stage=route.stage+1;route.ready_tick=nil
  if route.stage>#SETTINGS_STAGES then route.stage=1;route.actor=route.actor+1 end
  if route.actor>2 then
    route.completed=true;s.phase="waiting-clients";refs.settings_probes=nil
  else s.phase="settings-api-prepare" end
end
local function advance(step)
  local s=state()
  if step=="settings-api-start" then start_settings_api()
  elseif step=="settings-api-prepare" then advance_settings_api(false)
  elseif step=="settings-api-check" then advance_settings_api(true)
  elseif step=="inspect" then
    phase("waiting-clients");local en,de=pair();assert_world();check_imported_literals()
    if SETTINGS_API and not (s.legacy_settings_search and s.legacy_settings_search.completed) then
      fail("Settings API composition must complete before native input")
    end
    exclusion_probe(en,de);refs.inspect_opened_snapshots={after_exclusion_probe=inspect_opened_snapshot(en,de)}
    open(en,"",GEAR);refs.inspect_opened_snapshots.after_final_open_en=inspect_opened_snapshot(en,de)
    open(de,MINING,MINING,"native");refs.inspect_opened_snapshots.after_final_open_de=inspect_opened_snapshot(en,de)
    refs.en_root,refs.en_query,refs.de_root,refs.de_query=personal(en,de,"")
    s.initial_location=location(refs.en_root);s.imported_probe_verified=true;s.phase="text-prefix"
  elseif step=="prefix" then
    phase("text-prefix");local en,de=pair();assert_retained(en,de,"ge")
    if s.query_clicks<1 or s.text_events<1 then fail("actual query click/text events are absent") end
    s.requested_resets=s.requested_resets+1;s.expected_reset_events=s.reset_events+1
    en.force.reset_technology_effects();s.wait_tick=game.tick+60;s.phase="prefix-refresh"
  elseif step=="refresh" then
    phase("prefix-refresh");local en,de=pair()
    if game.tick<s.wait_tick or s.reset_events~=s.expected_reset_events then fail("native refresh observation is not ready") end
    assert_retained(en,de,"ge");s.phase="text-suffix"
  elseif step=="suffix" then
    phase("text-suffix");local en,de=pair();assert_retained(en,de,"gears")
    s.drag_baseline=location(refs.en_root);s.drag_events_before=s.drag_events;s.phase="drag"
  elseif step=="drag" then
    phase("drag");local en,de=pair();assert_retained(en,de,"gears")
    local point=location(refs.en_root)
    if s.drag_events<=s.drag_events_before or point.x~=s.drag_baseline.x-30 or point.y~=s.drag_baseline.y then
      fail(string.format("actual native drag differs: baseline=(%s,%s) point=(%s,%s) events_before=%s events_now=%s",
        s.drag_baseline.x,s.drag_baseline.y,point.x,point.y,s.drag_events_before,s.drag_events))
    end
    s.drag_location=point;s.phase="escape";arm_close(en,"escape")
  elseif step=="escape" then
    phase("escape");local en=closed(1);local de=player(s.de_index);local old_root,old_query=refs.en_root,refs.en_query
    open(en,"gears",GEAR);refs.en_root,refs.en_query,refs.de_root,refs.de_query=personal(en,de,"gears")
    local point=location(refs.en_root)
    if refs.en_root==old_root or refs.en_query==old_query or point.x~=s.drag_location.x or point.y~=s.drag_location.y then fail("reopen lost location or reused retired root") end
    s.phase="inventory";arm_close(en,"inventory")
  elseif step=="inventory" then
    phase("inventory");local en=closed(2)
    local other=en.gui.screen.add{type="frame",name=OTHER,direction="vertical",caption="MIR fixture focus observation"}
    other.style.width=320;other.style.height=160;other.location={x=80,y=80}
    refs.other=other;refs.other_query=other.add{type="textfield",name=OTHER_QUERY,text=""}
    en.opened=other;s.phase="foreign-prefix"
  elseif step=="foreign-prefix" then
    phase("foreign-prefix");local en=player(s.en_index)
    if en.opened~=refs.other or refs.other_query.text~="focus" or s.other_clicks<1 then fail("actual foreign GUI input is absent") end
    s.requested_resets=s.requested_resets+1;s.expected_reset_events=s.reset_events+1
    en.force.reset_technology_effects();s.wait_tick=game.tick+60;s.phase="foreign-refresh"
  elseif step=="foreign-refresh" then
    phase("foreign-refresh");local en=player(s.en_index)
    if game.tick<s.wait_tick or s.reset_events~=s.expected_reset_events or en.opened~=refs.other or valid(en.gui.screen[ROOT])
        or refs.other_query.text~="focus" then fail("native refresh stole foreign GUI focus") end
    assert_world();s.phase="foreign-suffix"
  elseif step=="foreign-suffix" then
    phase("foreign-suffix");local en=player(s.en_index)
    if en.opened~=refs.other or refs.other_query.text~="focus kept" then fail("actual foreign typing lost focus") end
    refs.other.destroy();refs.other=nil;refs.other_query=nil
    open(en,"gears",GEAR);s.phase="disconnect-de";assert_world()
  elseif step=="remove-de" then
    phase("disconnect-de");local de=player(s.de_index)
    if de.connected then fail("test German client must disconnect before removal") end
    s.removed_index=de.index;s.phase="removing-de";game.remove_offline_players({de.index})
    local observed=observe_removal(s)
    if s.removed_events~=1 or valid(game.get_player(s.removed_index)) or valid(refs.de_root) or valid(refs.de_query) then
      fail("actual offline player/root removal differs: removed_events="..tostring(observed.removed_events)
        .." remaining_player_valid="..tostring(observed.remaining_player_valid)
        .." retained_de_root_valid="..tostring(observed.retained_de_root_valid)
        .." retained_de_query_valid="..tostring(observed.retained_de_query_valid))
    end
    s.de_index=nil;s.phase="replacement";assert_world()
  elseif step=="replacement" then
    phase("replacement");local en,de=pair()
    if (de.index==s.removed_index and not ALLOW_REMOVED_INDEX_REUSE) or s.joins~=3 then fail("actual replacement client join differs") end
    open(de,MINING,MINING,"native");personal(en,de,"gears");s.wait_tick=game.tick+60;s.phase="pre-save";assert_world()
  elseif step=="save" then
    phase("pre-save");local en,de=pair();if game.tick<s.wait_tick then fail("save render grace is incomplete") end
    personal(en,de,"gears");exclusion_probe(en,de);open(en,"gears",GEAR);open(de,MINING,MINING,"native")
    s.phase="awaiting-restart";game.server_save("mir5-library-native-input-restart")
  elseif step=="restart" then
    phase("awaiting-restart");local en,de=pair()
    if not loaded_restart or s.joins~=5 then fail("actual saved-host reconnect differs") end
    local er=personal(en,de,"gears");local point=location(er)
    if point.x~=s.drag_location.x or point.y~=s.drag_location.y then fail("saved native drag location was lost") end
    assert_world();check_imported_literals();exclusion_probe(en,de)
    open(en,"gears",GEAR);open(de,MINING,MINING,"native");s.wait_tick=game.tick+60;s.phase="completed"
  elseif step=="complete-save" then
    phase("completed");local en,de=pair();if game.tick<s.wait_tick then fail("final render grace is incomplete") end
    personal(en,de,"gears");assert_world();s.phase="delivered";game.server_save("mir5-library-native-input-complete")
  else fail("unknown fixed observation step") end
  log("[MIR5_LIBRARY_NATIVE_INPUT] "..helpers.table_to_json(report()))
  return report()
end
-- The separate0.4 observer reuses only these independent protected-save assertions.
-- Original0.1/0.2 sources and packets remain pinned by their historical records.
if INPUT_OBSERVER=="0.4.0" or INPUT_OBSERVER=="0.4.1" or INPUT_OBSERVER=="0.4.2" or INPUT_OBSERVER=="0.4.3" or INPUT_OBSERVER=="0.4.4" or INPUT_OBSERVER=="0.4.5" or INPUT_OBSERVER=="0.4.6" or INPUT_OBSERVER=="0.4.7" or INPUT_OBSERVER=="0.4.8" then
  require("support-exports").register({key=KEY,interface=INTERFACE,world=world,assert_world=assert_world,
    imported=check_imported_literals,historical_fixture=historical.fixture,qualified_input=HELPER_FREE_INPUT,current_508=CURRENT_LAYOUT,current_510=CURRENT_510,current_511=CURRENT_511,current_512=CURRENT_512,current_513=CURRENT_513,current_514=CURRENT_514,current_517=CURRENT_517})
  return
end
remote.add_interface(INTERFACE,{report=report,advance=advance})
script.on_init(function()
  local observer_version=script.active_mods["mir-fixture-mir5-library-native-input"]
  local expected=(script.active_mods.base=="2.0.77" and observer_version=="0.3.0")
      and {mir="5.0.20000",fixture="0.3.0",observer="0.3.0"}
    or (script.active_mods.base=="2.1.23" and observer_version=="0.3.0"
      and {mir="5.0.21000",fixture="0.4.0",observer="0.3.0"})
    or (script.active_mods.base=="2.1.23" and observer_version=="0.3.2"
      and {mir="5.0.21001",fixture="0.4.0",observer="0.3.2"})
    or (script.active_mods.base=="2.0.77" and observer_version=="0.3.3"
      and {mir="5.0.20001",fixture="0.3.0",observer="0.3.3"})
    or (script.active_mods.base=="2.1.23" and observer_version=="0.3.3"
      and {mir="5.0.21001",fixture="0.4.0",observer="0.3.3"})
    or (script.active_mods.base=="2.0.77" and observer_version=="0.3.4"
      and script.active_mods["more-infinite-research"]=="5.0.20007"
      and {mir="5.0.20007",fixture="0.3.0",observer="0.3.4"})
    or (script.active_mods.base=="2.1.23" and observer_version=="0.3.4"
      and script.active_mods["more-infinite-research"]=="5.0.21007"
      and {mir="5.0.21007",fixture="0.4.0",observer="0.3.4"})
    or (script.active_mods.base=="2.0.77" and observer_version=="0.3.4"
      and {mir="5.0.20001",fixture="0.3.0",observer="0.3.4"})
    or (script.active_mods.base=="2.1.23" and observer_version=="0.3.4"
      and {mir="5.0.21001",fixture="0.4.0",observer="0.3.4"})
    or (script.active_mods.base=="2.0.77" and observer_version=="0.3.5"
      and {mir="5.0.20007",observer="0.3.5"})
    or (script.active_mods.base=="2.1.23" and observer_version=="0.3.5"
      and {mir="5.0.21007",observer="0.3.5"})
    or (script.active_mods.base=="2.0.77" and observer_version=="0.3.6" and {mir="5.0.20008",observer="0.3.6"})
    or (script.active_mods.base=="2.1.23" and observer_version=="0.3.6" and {mir="5.0.21008",observer="0.3.6"})
    or (script.active_mods.base=="2.0.77" and observer_version=="0.3.7" and {mir="5.0.20009",observer="0.3.7"})
    or (script.active_mods.base=="2.1.23" and observer_version=="0.3.7" and {mir="5.0.21009",observer="0.3.7"})
    or (script.active_mods.base=="2.0.77" and observer_version=="0.3.8" and {mir="5.0.20010",observer="0.3.8"})
    or (script.active_mods.base=="2.1.23" and observer_version=="0.3.8" and {mir="5.0.21010",observer="0.3.8"})
    or (script.active_mods.base=="2.0.77" and observer_version=="0.3.9" and {mir="5.0.20011",observer="0.3.9"})
    or (script.active_mods.base=="2.1.23" and observer_version=="0.3.9" and {mir="5.0.21011",observer="0.3.9"})
    or (script.active_mods.base=="2.0.77" and observer_version=="0.3.10" and {mir="5.0.20011",observer="0.3.10"})
    or (script.active_mods.base=="2.1.23" and observer_version=="0.3.10" and {mir="5.0.21011",observer="0.3.10"})
    or (script.active_mods.base=="2.0.77" and observer_version=="0.3.11" and {mir="5.0.20012",observer="0.3.11"})
    or (script.active_mods.base=="2.1.23" and observer_version=="0.3.11" and {mir="5.0.21012",observer="0.3.11"})
    or (script.active_mods.base=="2.0.77" and observer_version=="0.3.12" and {mir="5.0.20013",observer="0.3.12"})
    or (script.active_mods.base=="2.1.23" and observer_version=="0.3.12" and {mir="5.0.21013",observer="0.3.12"})
    or (script.active_mods.base=="2.0.77" and observer_version=="0.3.13" and {mir="5.0.20014",observer="0.3.13"})
    or (script.active_mods.base=="2.1.23" and observer_version=="0.3.13" and {mir="5.0.21014",observer="0.3.13"})
    or (script.active_mods.base=="2.1.24" and observer_version=="0.3.14" and {mir="5.0.21017",observer="0.3.14"})
    or (EXACT_533 and {mir=MIR_533,observer=INPUT_OBSERVER})
  if not expected or script.active_mods["more-infinite-research"]~=expected.mir
      or (not HELPER_FREE_INPUT and script.active_mods[historical.fixture]~=expected.fixture) then fail("imported native target differs") end
  local allowed={base=script.active_mods.base,["more-infinite-research"]=expected.mir,
    ["mir-fixture-mir5-active-mods-observer"]="0.1.0",["mir-fixture-mir5-library-native-input"]=expected.observer}
  if not HELPER_FREE_INPUT then allowed[historical.fixture]=expected.fixture end
  for name,version in pairs(script.active_mods) do if allowed[name]~=version then fail("unexpected imported observer closure") end end
  for name,version in pairs(allowed) do if script.active_mods[name]~=version then fail("missing imported observer closure member") end end
  for _ in pairs(game.players) do fail("protected headless source must contain no pre-existing players") end
  if storage[KEY]~=nil then fail("observer state already exists") end
  storage[KEY]={schema=1,phase=DEFER_IMPORTED_BASELINE and "waiting-native-baseline" or "waiting-clients",
    native=not DEFER_IMPORTED_BASELINE and world() or nil,joins=0,restart_joins={},text_events=0,closed_events=0,
    drag_events=0,reset_events=0,requested_resets=0,removed_events=0,private_queries=0,query_clicks=0,other_clicks=0,imported_probe_verified=false,close_observations={}}
  if DEFER_IMPORTED_BASELINE then
    -- Every mod's on_init runs before configuration reconciliation. The first
    -- native tick is after that complete stage, regardless of mod event order.
    script.on_event(defines.events.on_tick,function()
      check_imported_literals()
      local s=state();s.native=world();s.phase="waiting-clients"
      script.on_event(defines.events.on_tick,nil)
    end)
  else
    check_imported_literals()
  end
end)
script.on_load(function()local s=storage[KEY];loaded_restart=type(s)=="table" and s.phase=="awaiting-restart";refs={} end)
script.on_event(defines.events.on_player_joined_game,function(event)
  local s=state();local p=player(event.player_index)
  if p.connected~=true then fail("actual joined client is disconnected") end
  local joined_role=client_role(p);local key=joined_role.."_index"
  if not loaded_restart and s.phase=="waiting-clients" then
    if s[key]~=nil then fail("duplicate initial client role") end
  elseif not loaded_restart and s.phase=="replacement" and joined_role=="de" then
    if s.de_index~=nil or s.removed_index==nil or (p.index==s.removed_index and not ALLOW_REMOVED_INDEX_REUSE)
        or p.index==s.en_index then fail("replacement identity differs") end
  elseif loaded_restart and s.phase=="awaiting-restart" then
    if s[key]~=p.index or s.restart_joins[joined_role] then fail("saved client identity or restart role differs") end
    s.restart_joins[joined_role]=true
  else fail("unexpected client join role or phase") end
  s[key]=p.index
  s.joins=s.joins+1
end)
script.on_event(defines.events.on_gui_text_changed,function(event)
  local s=state();if event.player_index==s.en_index and (event.element==refs.en_query or event.element==refs.other_query) then s.text_events=s.text_events+1 end
end)
script.on_event(defines.events.on_gui_click,function(event)
  local s=state();if event.player_index~=s.en_index then return end
  if event.element==refs.en_query then s.query_clicks=s.query_clicks+1 end
  if event.element==refs.other_query then s.other_clicks=s.other_clicks+1 end
end)
script.on_event(defines.events.on_gui_location_changed,function(event)
  local s=state();if event.player_index==s.en_index and event.element==refs.en_root then s.drag_events=s.drag_events+1 end
end)
script.on_event(defines.events.on_gui_closed,function(event)
  local s=state();local armed=s.close_expected
  if not armed then return end
  -- The owning mod may have destroyed its root before this observer runs.
  -- Retain every armed close event before the original player/phase/type
  -- admission predicate. Root disappearance alone or an unrelated close cannot
  -- pass; this row only makes an early rejection native-readable.
  local actual_player_ok,actual_player=pcall(function()return game.get_player(event.player_index)end)
  local player_name_ok,player_name=pcall(function()return actual_player and actual_player.name end)
  local name_ok,name=pcall(function()return event.element and event.element.name end)
  local row={phase=s.phase,armed_phase=armed.phase,player_index=close_scalar(event.player_index),
    player_lookup_ok=actual_player_ok,player_name=actual_player_ok and player_name_ok and close_scalar(player_name) or "<getter-error>",armed_player_index=close_scalar(armed.player_index),
    ordinal=armed.ordinal,tick=game.tick,gui_type=close_scalar(event.gui_type),expected_gui_type=close_scalar(defines.gui_type.custom),element_present=event.element~=nil,
    element_type=type(event.element),element_name=name_ok and close_scalar(name) or "<getter-error>",accepted=false}
  if #s.close_observations>=8 then fail("declared close observation bound exceeded") end
  s.close_observations[#s.close_observations+1]=row
  if event.player_index~=s.en_index or event.player_index~=armed.player_index
      or s.phase~=armed.phase then return end
  if event.gui_type~=defines.gui_type.custom then return end
  local ok,element_valid=pcall(function()return valid(event.element)end)
  row.element_valid=ok and element_valid==true
  local same_ok,same=pcall(function()return event.element==refs.en_root end)
  row.same_root=same_ok and same==true
  if row.element_valid and not row.same_root then return end
  local en=player(s.en_index)
  if not row.element_valid and (valid(refs.en_root) or valid(refs.en_query) or valid(en.gui.screen[ROOT])) then return end
  row.accepted=true;s.closed_events=s.closed_events+1;s.last_close=row;s.close_expected=nil
end)
script.on_event(defines.events.on_technology_effects_reset,function(event)
  local s=state();if event.force==game.forces.player then s.reset_events=s.reset_events+1 end
end)
script.on_event(defines.events.on_player_removed,function(event)
  local s=state();if s.phase~="removing-de" or event.player_index~=s.removed_index then fail("unexpected player removal") end
  s.removed_events=s.removed_events+1
end)
