"""Host controls for the private legacy-F200/current-F200/F210 two-client Library fixture, not native evidence."""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import mir_test_versions as SHARED

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests/fixtures/library-multiplayer"
CONTROL = FIXTURE / "control.lua"
F200_PROFILE = ROOT / "tests/profiles/library-multiplayer-f200-2077.json"
CURRENT_F200_PROFILE = ROOT / "tests/profiles/library-multiplayer-current-f200-2077.json"
F210_PROFILE = ROOT / "tests/profiles/library-multiplayer-f210-2123.json"
CURRENT_LINUX_F210_API_CONSUMERS_PROFILE = ROOT / "tests/profiles/library-api-consumers-current-linux-f210-2124.json"
CURRENT_LINUX_RESPONSIVE_F210_API_CONSUMERS_PROFILE = ROOT / "tests/profiles/library-api-consumers-current-linux-responsive-f210-2124.json"
CURRENT_LINUX_RESPONSIVE_V014_F210_API_CONSUMERS_PROFILE = ROOT / "tests/profiles/library-api-consumers-current-linux-responsive-f210-2124-v014.json"
CURRENT_LINUX_RESPONSIVE_V015_F210_API_CONSUMERS_PROFILE = ROOT / "tests/profiles/library-api-consumers-current-linux-responsive-f210-2124-v015.json"
STANDALONE_F210_PROFILE = ROOT / "tests/profiles/library-multiplayer-standalone-f210-2123.json"
F210_API_CONSUMERS_PROFILE = ROOT / "tests/profiles/library-api-consumers-f210-2123.json"
STANDALONE_F210_API_CONSUMERS_PROFILE = ROOT / "tests/profiles/library-api-consumers-standalone-f210-2123.json"
CURRENT_STANDALONE_F210_API_CONSUMERS_PROFILE = ROOT / "tests/profiles/library-api-consumers-current-standalone-f210-2123.json"
CURRENT_STANDALONE_F210_SPACE_AGE_API_CONSUMERS_PROFILE = ROOT / "tests/profiles/library-api-consumers-current-space-age-standalone-f210-2123.json"
PRIVATE_CREDITS_BASE_PROFILE = ROOT / "tests/profiles/library-api-consumers-private-credits-standalone-f210-2123.json"
PRIVATE_CREDITS_SPACE_AGE_PROFILE = ROOT / "tests/profiles/library-api-consumers-private-credits-space-age-standalone-f210-2123.json"
RESTORATION_PREVIEW_PROFILE = ROOT / "tests/profiles/library-restoration-cfeac3-space-age-standalone-f210-2123.json"
RESTORATION_PREVIEW_CALLER = ROOT / "tools/Invoke-LibraryRestorationPreview.ps1"
MIR_517_F210 = SHARED.alias_for("5.0.17", "f210").distribution_version
PRIVATE_CREDITS_INFO = ROOT / "tests/fixtures/library-multiplayer/info-f210-private-credits.json"
F200_PRIVATE_CREDITS_PROFILE = ROOT / "tests/profiles/library-private-credits-current-f200-2077.json"
F200_PRIVATE_CREDITS_INFO = ROOT / "tests/fixtures/library-private-credits-f200/info.json"
PAIRED_PUBLISHED_PROFILE = ROOT / "tests/profiles/library-paired-browser-published-f200-2077.json"
PAIRED_MIR5_PROFILE = ROOT / "tests/profiles/library-paired-browser-mir5-f200-2077.json"
SCRIPTED_EFFECTS_PROFILE = ROOT / "tests/profiles/scripted-effects-multiplayer-f200-sa-2077.json"
WRAPPER = ROOT / "tools/Invoke-MultiplayerFixture.ps1"
SESSION = ROOT / "tools/Invoke-MultiplayerSession.ps1"
SAMPLER = ROOT / "tools/lib/validation/OwnedProcessMemorySampler.ps1"
MEMORY_CALIBRATION = ROOT / "spec/evidence/library-multiplayer-session-memory-calibration-r01.json"


def plain(value, seen=None):
    if not hasattr(value, "items"):
        return value
    seen = set() if seen is None else seen
    if id(value) in seen:
        raise AssertionError("fixture result is cyclic")
    seen.add(id(value))
    entries = list(value.items())
    keys = [key for key, _ in entries]
    if keys and all(isinstance(key, int) and key >= 1 for key in keys) and sorted(keys) == list(range(1, len(keys) + 1)):
        result = [plain(value[index], seen) for index in range(1, len(keys) + 1)]
    else:
        result = {key: plain(item, seen) for key, item in entries}
    seen.remove(id(value))
    return result


class LibraryMultiplayerFixtureTests(unittest.TestCase):
    def setUp(self):
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        self.lua.globals().control_path = CONTROL.as_posix()
        self.lua.globals().positive_state_path = (ROOT / "tests/fixtures/library-positive-state/positive-state.lua").as_posix()
        self.lua.execute(r'''
          function run_library_multiplayer_fixture(path, opponent, target)
            local ROOT_NAME="mir_research_browser"
            local FILTERS="mir_library_filters"
            local QUERY="mir_library_query"
            local FAMILY="mir_library_family"
            local SORT="mir_library_sort"
            local TABS="mir_library_tabs"
            local CONTENT="mir_library_research_content"
            local RESULTS="mir_library_results"
            local DETAIL="mir_library_detail"
            local DETAIL_TITLE="mir_library_detail_title"
            local DETAIL_EMPTY="mir_library_detail_empty"
            local ACTIONS="mir_library_actions"
            local OPEN_NATIVE="mir_library_open_native"
            local AVAILABILITY_VIEWPORT="mir_library_availability_viewport"
            local AVAILABILITY_ENTRIES="mir_library_availability_entries"
            local AVAILABILITY={"mir_library_availability_1","mir_library_availability_2"}
            local AVAILABILITY_FAMILIES={"research_agricultural_growth_speed","research_spoilage_preservation"}
            local key="mir5_library_multiplayer"
            local gear="recipe-prod-research_gears-1"
            local mining="recipe-prod-research_mining_drill-1"
            local private_credit_ids={
              "mir-legacy-module-credit-speed-module",
              "mir-legacy-module-credit-productivity-module",
              "mir-legacy-module-credit-efficiency-module",
              "mir-legacy-cannon-credit-rocket-shooting-speed",
            }
            local private_credit_id_set={}
            for _,id in ipairs(private_credit_ids) do private_credit_id_set[id]=true end
            local gear_packs={"automation-science-pack","logistic-science-pack","chemical-science-pack","production-science-pack"}
            local gear_ingredients={
              {name=gear_packs[1],amount=1},{name=gear_packs[2],amount=1},
              {name=gear_packs[3],amount=1},{name=gear_packs[4],amount=1},
            }
            local targets={
              f200={base="2.0.77",mir="5.0.20000"},
              f210={base="2.1.23",mir="5.0.21000"},
              ["f210-current-linux"]={base="2.1.24",mir="5.0.21017",current_linux=true},
              ["f210-current-linux-responsive"]={base="2.1.24",mir="5.0.21017",current_linux_responsive=true},
              ["f210-current-linux-responsive-v014"]={base="2.1.24",mir="5.0.21017",current_linux_responsive=true,current_linux_responsive_v014=true},
              ["f210-current-linux-responsive-v015"]={base="2.1.24",mir="5.0.21017",current_linux_responsive=true,current_linux_responsive_v015=true},
              ["f210-current504"]={base="2.1.23",mir="5.0.21004"},
              ["f210-space-age"]={base="2.1.23",mir="5.0.21000",space_age=true},
              ["f210-private-credits"]={base="2.1.23",mir="5.0.21000",private_credits=true},
              ["f210-space-age-private-credits"]={base="2.1.23",mir="5.0.21000",space_age=true,private_credits=true},
              ["f200-private-credits"]={base="2.0.77",mir="5.0.20000",private_credits=true},
              ["f200-positive-state"]={base="2.0.77",mir="5.0.20000",private_credits=true,positive_state=true},
              ["f210-positive-state"]={base="2.1.23",mir="5.0.21000",private_credits=true,positive_state=true},
            }
            local selected=targets[target or "f200"]
            assert(selected,"unknown fixture target")
            local base_version,mir_version=selected.base,selected.mir
            local gear_recipes=selected.space_age and {"casting-iron-gear-wheel","iron-gear-wheel"} or {"iron-gear-wheel"}
            local gear_effects={}
            for _,name in ipairs(gear_recipes) do
              gear_effects[#gear_effects+1]={type="change-recipe-productivity",recipe=name,change=.1}
            end
            if opponent=="f210-wrong-mir-version" then mir_version="5.0.21001"
            elseif opponent=="unsupported-target-base" then base_version="2.1.24" end
            local players, markers, screenshots, saves, lab_diagnostics, availability_diagnostics = {}, {}, {}, {}, {}, {}
            local seed_diagnostics={}
            local force={valid=true,index=1,name="player",technologies={},recipes={},research_queue={},research_progress=0,research_enabled=true}
            for _,name in ipairs({gear,mining}) do
              force.technologies[name]={valid=true,name=name,force=force,level=1,researched=false,enabled=true,visible_when_disabled=false,
                research_unit_count=1,research_unit_energy=60,
                research_unit_ingredients=name==gear and gear_ingredients or nil,
                prototype={effects=name==gear and gear_effects or {{type="change-recipe-productivity",recipe="iron-gear-wheel",change=.1}}}}
            end
            if selected.space_age and opponent~="sa-native-owner-missing" then
              force.technologies["research-productivity"]={valid=true,name="research-productivity",force=force,level=1,researched=false,
                enabled=true,visible_when_disabled=false,prototype={valid=true,name="research-productivity",
                  effects={{type="laboratory-productivity",modifier=.1}}}}
            end
            if opponent=="sa-casting-effect-missing" then
              force.technologies[gear].prototype.effects={{type="change-recipe-productivity",recipe="iron-gear-wheel",change=.1}}
            elseif opponent=="sa-casting-effect-duplicate" then
              force.technologies[gear].prototype.effects={{type="change-recipe-productivity",recipe="casting-iron-gear-wheel",change=.1},
                {type="change-recipe-productivity",recipe="casting-iron-gear-wheel",change=.1},
                {type="change-recipe-productivity",recipe="iron-gear-wheel",change=.1}}
            elseif opponent=="sa-casting-effect-wrong" then
              force.technologies[gear].prototype.effects={{type="change-recipe-productivity",recipe="casting-iron-gear-wheel",change=.2},
                {type="change-recipe-productivity",recipe="iron-gear-wheel",change=.1}}
            end
            local ingredients=force.technologies[gear].research_unit_ingredients
            if opponent=="science-missing" then table.remove(ingredients,4)
            elseif opponent=="science-duplicate" then ingredients[5]={name=gear_packs[1],amount=1}
            elseif opponent=="science-extra" then ingredients[5]={name="military-science-pack",amount=1}
            elseif opponent=="science-wrong-amount" then ingredients[3].amount=2
            elseif opponent=="science-reordered" then
              force.technologies[gear].research_unit_ingredients={ingredients[4],ingredients[2],ingredients[1],ingredients[3]}
            end
            for _,name in ipairs(selected.space_age and {"iron-gear-wheel","casting-iron-gear-wheel","burner-mining-drill","electric-mining-drill"} or {"iron-gear-wheel","burner-mining-drill","electric-mining-drill"}) do
              force.recipes[name]={valid=true,name=name,productivity_bonus=0}
            end
            for _,name in ipairs({"automation-science-pack","logistic-science-pack","chemical-science-pack","production-science-pack"}) do
              force.technologies[name]={valid=true,name=name,force=force,level=1,researched=false,enabled=true,visible_when_disabled=false}
            end
            if selected.private_credits and opponent~="private-credit-missing" then
              for index,id in ipairs(private_credit_ids) do
                force.technologies[id]={valid=true,name=id,force=force,level=index,researchable=false,
                  researched=true,enabled=false,visible_when_disabled=false}
              end
            end
            if selected.private_credits then
              force.technologies["automation"]={valid=true,name="automation",force=force,level=1,
                researched=true,enabled=true,visible_when_disabled=false}
            end
            local reset_count, researched_set_calls=0, 0
            if selected.positive_state then
              for _,id in ipairs(private_credit_ids) do
                local tech=force.technologies[id]
                tech.level,tech.researched,tech.prototype=1,false,{valid=true,hidden=true}
              end
              for _,id in ipairs({"speed-module","productivity-module","efficiency-module"}) do
                force.recipes[id]={valid=true,productivity_bonus=0}
              end
              force.technologies["mir5-fixture-foreign-hidden-research"]={valid=true,level=1,researched=false,
                enabled=true,visible_when_disabled=false,prototype={valid=true,hidden=true}}
              force.cannon_speed=0
              force.get_gun_speed_modifier=function(category) assert(category=="cannon-shell");return force.cannon_speed end
              force.reset_technology_effects=function()
                reset_count=reset_count+1
                for index,id in ipairs({"speed-module","productivity-module","efficiency-module"}) do
                  force.recipes[id].productivity_bonus=(force.technologies[private_credit_ids[index]].level-1)*.01
                end
                force.cannon_speed=(force.technologies[private_credit_ids[4]].level-1)*.1
              end
              do
                for holder_index,id in ipairs(private_credit_ids) do
                  local values=force.technologies[id]
                  local function update_effect()
                    if holder_index<=3 then
                      local recipe=({"speed-module","productivity-module","efficiency-module"})[holder_index]
                      force.recipes[recipe].productivity_bonus=(values.level-1)*.01
                    else force.cannon_speed=(values.level-1)*.1 end
                  end
                  force.technologies[id]=setmetatable({}, {
                    __index=function(_,key)return values[key]end,
                    __newindex=function(_,key,value)
                      values[key]=value
                      if key=="researched" then
                        researched_set_calls=researched_set_calls+1
                        if value==false then values.level=1;update_effect() end
                      elseif key=="level" then values.researched=false;update_effect() end
                    end,
                  })
                end
              end
              if opponent=="positive-not-fresh" then force.technologies[private_credit_ids[1]].level=2 end
            end
            local function player(index, locale)
              local value={valid=true,index=index,name=index==1 and "MIR5English" or "MIR5Deutsch",locale=locale,connected=false,force=force,gui={screen={valid=true,type="screen"}}}
              players[index]=value
              return value
            end
            local en,de=player(1,"en"),player(2,opponent=="locale" and "fr" or "de")
            local storage={}
            local callbacks={events={}}
            local next_profiler=0
            local open_calls=0
            local private_query_calls, private_query_order = 0, {}
            local profiler_logs={}
            local game={forces={player=force},surfaces={[1]={valid=true,index=1}},tick=0}
            local function fire(name,event)
              local callback=callbacks.events[name]
              if callback then
                local ok,message=pcall(callback,event)
                if not ok then error(message,0) end
              end
            end
            force.add_research=function(technology)
              if opponent=="missing-queue" and #force.research_queue>=1 then return true end
              force.research_queue[#force.research_queue+1]=technology
              if force.current_research==nil then
                force.current_research=technology
                fire(4,{research=technology})
              end
              return true
            end
            force.cancel_current_research=function()
              local cancelled=force.current_research
              force.current_research=nil;force.research_queue={};force.research_progress=0
              fire(7,{force=force,research={[gear]=cancelled and 1 or 0}})
            end
            game.get_player=function(index) return players[index] end
            force.get_spawn_position=function(surface) return {0,0} end
            local insert_counts, rejected_bulk_inserts = {}, 0
            local inventory={counts={}}
            inventory.insert=function(spec)
              insert_counts[#insert_counts+1]=spec.count
              if opponent=="all-at-once-feeding" and spec.count~=1 then
                rejected_bulk_inserts=rejected_bulk_inserts+1
                return 0
              end
              if opponent=="second-feed-rejected" and #insert_counts>#gear_packs then return 0 end
              inventory.counts[spec.name]=(inventory.counts[spec.name] or 0)+spec.count
              return spec.count
            end
            inventory.get_item_count=function(name) return inventory.counts[name] or 0 end
            inventory.is_empty=function()
              for _,count in pairs(inventory.counts) do
                if count~=0 then return false end
              end
              return true
            end
            local lab={valid=true,energy=0,active=true,status=19,electric_network_id=7}
            lab.get_inventory=function(index) assert(index==1);return inventory end
            game.surfaces[1].create_entity=function(spec)
              assert(spec.name=="lab" and spec.force==force)
              return lab
            end
            game.create_force=function(name)
              local foreign={valid=true,index=2,name=name,technologies={},recipes={},research_queue={},research_progress=0}
              for _,tech_name in ipairs({gear,mining}) do
                foreign.technologies[tech_name]={valid=true,name=tech_name,force=foreign,level=1,researched=false,enabled=true,
                  visible_when_disabled=false}
              end
              for _,recipe_name in ipairs(gear_recipes) do
                foreign.recipes[recipe_name]={valid=true,name=recipe_name,productivity_bonus=0}
              end
              fire(8,{force=opponent=="wrong-force-event" and force or foreign})
              if opponent=="foreign-force-gui" then en.gui.screen[ROOT_NAME]={valid=true,type="frame",visible=true} end
              return foreign
            end
            local function create_profiler(stopped)
              next_profiler=next_profiler+1
              local result={valid=true,stopped=stopped,ordinal=next_profiler}
              result.restart=function() result.running=true end
              result.stop=function() result.running=false end
              return setmetatable(result,{__tostring=function()error('profiler is not a Lua timing string')end})
            end
            game.take_screenshot=function(spec)
              screenshots[#screenshots+1]={by_player=spec.by_player,player_matches=spec.player==players[spec.by_player],show_gui=spec.show_gui,
                force_render=spec.force_render,path=spec.path,resolution={spec.resolution[1],spec.resolution[2]},
                tick=game.tick,open_calls=open_calls}
            end
            local last_screenshot_tick=nil
            local take_screenshot=game.take_screenshot
            game.take_screenshot=function(spec) last_screenshot_tick=game.tick;take_screenshot(spec) end
            game.server_save=function(name)
              assert(last_screenshot_tick~=nil and game.tick-last_screenshot_tick>=60,"save overlapped pending GUI captures")
              saves[#saves+1]=name
            end
            setmetatable(game,{__index=function(_,name)
              if name=="create_profiler" then error("removed game.create_profiler API was accessed") end
            end})
            local function native_style()
              local values={}
              return setmetatable({}, {
                __index=function(_,name) return values[name] end,
                __newindex=function(_,name,value)
                  if name=="width" then
                    values.minimal_width = value
                    values.maximal_width = value
                  else
                    values[name]=value
                  end
                end
              })
            end
            local function element(kind,name)
              return {valid=true,type=kind,name=name,style=native_style()}
            end
            local function wrap_browser_list(content)
              if (opponent=="list-pane" or opponent=="bad-list-pane" or opponent=="foreign-list-pane") and content[RESULTS] then
                local pane=element(opponent=="bad-list-pane" and "frame" or "flow","mir_library_list_pane")
                pane.direction="vertical"
                pane.get_mod=function() return opponent=="foreign-list-pane" and "other" or "more-infinite-research" end
                pane[RESULTS],pane[ACTIONS]=content[RESULTS],content[ACTIONS]
                content.mir_library_list_pane=pane;content[RESULTS],content[ACTIONS]=nil,nil
              end
            end
            local function build_gui(client, options)
              local target=client
              if opponent=="view-crosspollution" and client.index==2 then target=en end
              local root=element("frame",ROOT_NAME);root.visible=true
              if selected.current_linux_responsive then
                root.style.width=1024
                if opponent=="responsive-filter-width-zero" then root.style.maximal_width=0 end
              end
              local filters=element("flow",FILTERS)
              root[FILTERS]=filters
              filters[QUERY]=element("textfield",QUERY)
              filters[QUERY].text=options.search
              filters[FAMILY]=element("drop-down",FAMILY)
              filters[FAMILY].selected_index=options.family=="all" and 2 or (options.family=="external" and 3 or 1)
              filters.mir_library_visibility=element("drop-down","mir_library_visibility")
              filters.mir_library_visibility.selected_index=options.tab=="availability" and (opponent=="availability-wrong-status" and 2 or 3) or options.visibility
              filters[SORT]=element("drop-down",SORT)
              filters[SORT].selected_index=options.sort=="native" and 2 or 1
              local tabs=element("tabbed-pane",TABS)
              root[TABS]=tabs
              local content=element("table",CONTENT)
              content.column_count=2
              content.children={}
              content.style.width=760
              tabs[CONTENT]=content
              if selected.current_linux_responsive or opponent=="list-pane" or opponent=="bad-list-pane" or opponent=="foreign-list-pane" or opponent=="new-page" or opponent=="bad-page" or opponent=="foreign-page" or opponent=="bad-filter-grid" or opponent=="bad-filter-field" then
                local page=element(opponent=="bad-page" and "flow" or "scroll-pane","mir_library_research_page")
                page.get_mod=function() return opponent=="foreign-page" and "other" or "more-infinite-research" end
                filters.type,filters.direction="flow","vertical"
                local grid=element(opponent=="bad-filter-grid" and "flow" or "table","mir_library_filter_grid")
                local responsive_columns={
                  ["responsive-filter-columns-1"]=1,["responsive-filter-columns-2"]=2,
                  ["responsive-filter-columns-3"]=3,["responsive-filter-columns-5"]=5,
                  ["responsive-filter-columns-0"]=0,["responsive-filter-columns-4"]=4,
                }
                grid.column_count=selected.current_linux_responsive and (responsive_columns[opponent] or 5) or 2
                filters.mir_library_filter_grid=grid
                for _,name in ipairs({"family","status","mode","sort","visibility"}) do
                  local id="mir_library_"..name
                  local field=element(opponent=="bad-filter-field" and "table" or "flow",id.."_field")
                  field.direction="vertical";grid[id.."_field"]=field
                  field[id.."_label"]=element("label",id.."_label")
                  field[id]=filters[id] or element("drop-down",id)
                  filters[id]=nil
                end
                page[FILTERS]=filters;page[CONTENT]=content;tabs.mir_library_research_page=page
              end
              local list_width=math.floor((content.style.maximal_width-36)*.4)
              local detail_width=content.style.maximal_width-36-list_width
              local function browser_results()
                local results=element("list-box",RESULTS)
                results.style.width=list_width
                return results
              end
              local function browser_detail()
                local detail=element("scroll-pane",DETAIL)
                detail.horizontal_scroll_policy="never"
                detail.style.width=detail_width
                return detail
              end
              if options.tab=="availability" then
                local viewport=element(opponent=="availability-viewport-wrong" and "flow" or "scroll-pane",AVAILABILITY_VIEWPORT)
                viewport.horizontal_scroll_policy=opponent=="availability-viewport-policy" and "auto" or "never"
                viewport.vertical_scroll_policy="auto";viewport.children={}
                local entries=element("flow",AVAILABILITY_ENTRIES)
                entries.direction=opponent=="availability-entries-wrong" and "horizontal" or "vertical";entries.children={}
                content[AVAILABILITY_VIEWPORT]=viewport;content.children[#content.children+1]=viewport
                viewport[AVAILABILITY_ENTRIES]=entries;viewport.children[#viewport.children+1]=entries
                local function add_label(index,name,subject,reason)
                  local label=element("label",name)
                  label.caption={"mir-browser.availability-entry",{subject},{reason}}
                  if opponent=="availability-wrong-subject" and index==1 then label.caption[2]={"technology-name.more-infinite-research.research_spoilage_preservation"} end
                  if opponent=="availability-wrong-reason" and index==1 then label.caption[3]={"mir-browser.availability-native-research-productivity"} end
                  entries[name]=label;entries.children[#entries.children+1]=label
                  return label
                end
                if selected.space_age then
                  add_label(1,AVAILABILITY[1],"technology-name.more-infinite-research.research_lab_productivity",
                    opponent=="sa-availability-wrong" and "mir-browser.availability-requires-space-age" or "mir-browser.availability-native-research-productivity")
                elseif opponent~="missing-availability-label" then
                  for index,name in ipairs(AVAILABILITY) do
                    add_label(index,name,"technology-name.more-infinite-research."..AVAILABILITY_FAMILIES[index],"mir-browser.availability-requires-space-age")
                  end
                end
                if opponent=="availability-order" and #entries.children==2 then entries.children[1],entries.children[2]=entries.children[2],entries.children[1] end
                if opponent=="extra-availability-label" then
                  local extra=element("label","mir_library_availability_unexpected");entries.mir_library_availability_unexpected=extra;entries.children[#entries.children+1]=extra
                elseif opponent=="availability-direct-label" then
                  content[AVAILABILITY[1]]=element("label",AVAILABILITY[1])
                end
                wrap_browser_list(content);target.gui.screen[ROOT_NAME]=root
                return
              end
              assert(options.visibility==1 or selected.positive_state,"ordinary Library opens must reset Availability visibility")
              if selected.positive_state then
                if options.hidden~=nil then
                  client.personal_hidden={}
                  for _,id in ipairs(options.hidden) do client.personal_hidden[id]=true end
                end
                if options.search=="mir5-fixture-foreign-hidden-research" then
                  local hidden=client.personal_hidden and client.personal_hidden[options.search]==true
                  local present=(options.visibility==1 and not hidden) or (options.visibility==2 and hidden)
                  if opponent=="positive-foreign-suppressed" then present=false end
                  local results=browser_results()
                  results.items=present and {options.search} or {};results.selected_index=present and 1 or 0
                  content[RESULTS]=results
                  local detail=browser_detail()
                  detail[present and DETAIL_TITLE or DETAIL_EMPTY]=element("label",present and DETAIL_TITLE or DETAIL_EMPTY)
                  content[DETAIL]=detail
                  local actions=element("flow",ACTIONS)
                  actions[OPEN_NATIVE]=element("sprite-button",OPEN_NATIVE);actions[OPEN_NATIVE].enabled=present
                  content[ACTIONS]=actions
                  wrap_browser_list(content);target.gui.screen[ROOT_NAME]=root
                  return
                end
              end
              local private_query=selected.private_credits and private_credit_id_set[options.selected]==true
                and (options.family=="all" or options.family=="external") and options.search==options.selected
              if private_query then
                private_query_calls=private_query_calls+1
                private_query_order[#private_query_order+1]={player=client.index,family=options.family,id=options.selected}
                local results=browser_results()
                results.items={};results.selected_index=0
                if opponent=="private-credit-listed" then
                  results.items={options.selected};results.selected_index=1
                end
                content[RESULTS]=results
                local detail=browser_detail()
                detail[DETAIL_EMPTY]=element("label",DETAIL_EMPTY)
                content[DETAIL]=detail
                local actions=element("flow",ACTIONS)
                actions[OPEN_NATIVE]=element("sprite-button",OPEN_NATIVE)
                actions[OPEN_NATIVE].enabled=opponent=="private-credit-action-enabled"
                content[ACTIONS]=actions
                wrap_browser_list(content);target.gui.screen[ROOT_NAME]=root
                if opponent=="private-credit-mutate" and private_query_calls==1 then
                  force.technologies[private_credit_ids[1]].level=force.technologies[private_credit_ids[1]].level+1
                end
                return
              end
              local ordinary_private_query=selected.private_credits and (
                (options.family=="all" and options.search==gear and options.selected==gear) or
                (options.family=="external" and options.search=="automation" and options.selected=="automation")
              )
              if ordinary_private_query and (
                (opponent=="private-credit-empty-all" and options.family=="all") or
                (opponent=="private-credit-empty-external" and options.family=="external")
              ) then
                local results=browser_results()
                results.items={};results.selected_index=0
                content[RESULTS]=results
                local detail=browser_detail()
                detail[DETAIL_EMPTY]=element("label",DETAIL_EMPTY)
                content[DETAIL]=detail
                local actions=element("flow",ACTIONS)
                actions[OPEN_NATIVE]=element("sprite-button",OPEN_NATIVE)
                actions[OPEN_NATIVE].enabled=false
                content[ACTIONS]=actions
                wrap_browser_list(content);target.gui.screen[ROOT_NAME]=root
                return
              end
              if opponent=="private-credit-restore" and private_query_calls>0 and options.family=="mir" then filters[QUERY].text="restoration-failed" end
              if opponent=="private-credit-stale-external-family" and private_query_calls>0 and options.family=="mir" then filters[FAMILY].selected_index=3 end
              local results=browser_results()
              results.items={options.selected};results.selected_index=1
              content[RESULTS]=results
              local detail=browser_detail()
              if opponent=="detail-width-narrow" then detail.style.width=180 end
              local facts=detail
              if selected.current_linux_responsive or opponent=="list-pane" or opponent=="bad-list-pane" or opponent=="foreign-list-pane" or opponent=="new-page" then
                facts=element("scroll-pane","mir_library_research_facts")
                detail.mir_library_research_facts=facts
                local heading=element("flow","mir_library_detail_heading");heading.direction="horizontal"
                facts.mir_library_detail_heading=heading
                heading.mir_library_detail_icon=element("sprite","mir_library_detail_icon")
                heading[DETAIL_TITLE]=element("label",DETAIL_TITLE)
                heading[DETAIL_TITLE].caption=options.selected
              else
                detail[DETAIL_TITLE]=element("label",DETAIL_TITLE)
                detail[DETAIL_TITLE].caption=options.selected
              end
              local context=element("flow","mir_library_detail_context")
              facts["mir_library_detail_context"]=context
              context["mir_library_context_status"]=element("label","mir_library_context_status")
              facts["mir_library_detail_level"]=element("label","mir_library_detail_level")
              content[DETAIL]=detail
              if ordinary_private_query then
                local actions=element("flow",ACTIONS)
                actions[OPEN_NATIVE]=element("sprite-button",OPEN_NATIVE)
                actions[OPEN_NATIVE].enabled=true
                content[ACTIONS]=actions
              end
              wrap_browser_list(content);target.gui.screen[ROOT_NAME]=root
              if ordinary_private_query and opponent=="private-credit-automation-mutate" and options.family=="external" then
                force.technologies["automation"].level=force.technologies["automation"].level+1
              end
            end
            local function refresh_mock_gui(client)
              local root=client.gui.screen[ROOT_NAME]
              local filters=root and root[FILTERS]
              local query=filters and filters[QUERY]
              local tabs=root and root[TABS]
              local content=tabs and tabs[CONTENT]
              local detail=content and content[DETAIL]
              if not (root and query and detail) or query.text~=gear then return end
              local facts=detail.mir_library_research_facts or detail
              local context=facts["mir_library_detail_context"]
              if not context then return end
              local queued=#force.research_queue
              local current=force.current_research~=nil
              context["mir_library_context_status"].caption={"mir-browser.context-status",{current or queued>0 and "mir-browser.status-queued" or "mir-browser.status-ready"}}
              context["mir_library_context_current"]=current and element("label","mir_library_context_current") or nil
              context["mir_library_context_queued"]=(not current and queued>0) and element("label","mir_library_context_queued") or nil
              context["mir_library_context_queue_count"]=queued>0 and element("label","mir_library_context_queue_count") or nil
              context["mir_library_context_queue_position"]=queued>0 and element("label","mir_library_context_queue_position") or nil
              if queued==0 then
                if opponent=="stale-current-context" then context["mir_library_context_current"]=element("label","mir_library_context_current")
                elseif opponent=="stale-queued-context" then context["mir_library_context_queued"]=element("label","mir_library_context_queued")
                elseif opponent=="stale-queue-count-context" then context["mir_library_context_queue_count"]=element("label","mir_library_context_queue_count")
                elseif opponent=="stale-queue-position-context" then context["mir_library_context_queue_position"]=element("label","mir_library_context_queue_position")
                elseif opponent=="invented-not-queued-context" then context["mir_library_context_not_queued"]=element("label","mir_library_context_not_queued") end
              end
              local level_key="mir-browser.level"
              local level=tostring(force.technologies[gear].level)
              local count,position=tostring(queued),tostring(1)
              if opponent=="caption-wrong-level-key" then level_key="mir-browser.other-level"
              elseif opponent=="caption-numeric-level" then level=force.technologies[gear].level
              elseif opponent=="caption-wrong-level" then level="99"
              elseif opponent=="caption-noncanonical-level" then level="0"..level
              elseif opponent=="caption-wrong-queue-count" then count="99"
              elseif opponent=="caption-noncanonical-queue-count" then count="0"..count
              elseif opponent=="caption-wrong-queue-position" then position="99"
              elseif opponent=="caption-noncanonical-queue-position" then position="0"..position end
              if queued>0 then
                context["mir_library_context_queue_count"].caption={"mir-browser.context-queue-count",count}
                context["mir_library_context_queue_position"].caption={"mir-browser.context-queue-position",position}
              end
              facts["mir_library_detail_level"].caption={level_key,level}
            end
            local remote={interfaces={["more-infinite-research-browser"]={open=true}}}
            remote.call=function(interface, method, index, options)
              assert(interface=="more-infinite-research-browser" and method=="open")
              open_calls=open_calls+1
              local client=players[index]
              assert(client and client.connected==true)
              build_gui(client,options)
              refresh_mock_gui(client)
              if opponent=="gameplay-mutation" then force.recipes["iron-gear-wheel"].productivity_bonus=.1 end
              if opponent=="native-witness-overwritten" then
                local witness=storage[key] and storage[key].native_initial
                if witness then witness.recipes["iron-gear-wheel"]=.1 end
              end
              return true
            end
            local function complete_mock_lab()
              local current=force.current_research
              if not current then return end
              for _,name in ipairs(gear_packs) do
                if inventory.get_item_count(name)<1 then return false end
              end
              if opponent~="no-lab-consumption" then
                for _,name in ipairs(gear_packs) do
                  inventory.counts[name]=inventory.counts[name]-1
                end
              end
              table.remove(force.research_queue,1)
              current.level=current.level+1
              for _,recipe_name in ipairs(gear_recipes) do
                force.recipes[recipe_name].productivity_bonus=force.recipes[recipe_name].productivity_bonus+.1
              end
              force.current_research=force.research_queue[1]
              fire(6,{research=current,by_script=opponent=="script-completion"})
              if force.current_research then fire(4,{research=force.current_research,last_research=current}) end
              return true
            end
            local discovery=opponent=="standalone-identity-discovery"
            local fixture_version=selected.current_linux_responsive_v015 and "0.1.5" or (selected.current_linux_responsive_v014 and "0.1.4" or (selected.current_linux_responsive and "0.1.3" or (selected.current_linux and "0.1.2" or (selected.positive_state and "0.4.0" or (selected.private_credits and "0.3.0" or (selected.space_age and "0.2.0" or (discovery and "0.1.1" or "0.1.0")))))))
            local active_mods={base=base_version,["more-infinite-research"]=mir_version,["mir-fixture-mir5-library-multiplayer"]=fixture_version,["mir-fixture-mir5-active-mods-observer"]="0.1.0"}
            if selected.space_age then
              active_mods["elevated-rails"]="2.1.23"
              active_mods.quality="2.1.23"
              active_mods.recycler="2.1.23"
              active_mods["space-age"]="2.1.23"
            end
            local private_without_api=(selected.private_credits or selected.current_linux or selected.current_linux_responsive) and opponent=="private-credit-missing-api"
            if (opponent=="f210-api-consumers" or (selected.current_linux and opponent==nil) or selected.current_linux_responsive or selected.space_age or selected.private_credits) and not private_without_api then
              active_mods["mir-fixture-mir5-api-alpha"]="0.1.0"
              active_mods["mir-fixture-mir5-api-beta"]="0.1.0"
            elseif opponent=="f210-api-alpha-only" then
              active_mods["mir-fixture-mir5-api-alpha"]="0.1.0"
            elseif opponent=="f210-api-beta-only" then
              active_mods["mir-fixture-mir5-api-beta"]="0.1.0"
            elseif opponent=="f210-api-alpha-wrong-version" then
              active_mods["mir-fixture-mir5-api-alpha"]="0.1.1"
              active_mods["mir-fixture-mir5-api-beta"]="0.1.0"
            elseif opponent=="f210-api-beta-production" then
              active_mods["mir-fixture-mir5-api-alpha"]="0.1.0"
              active_mods["mir-fixture-mir5-api-beta"]="0.1.0"
              active_mods["mir-fixture-mir5-api-beta-production"]="0.1.0"
            end
            if selected.space_age then
              if opponent=="sa-dlc-partial" then active_mods.recycler=nil
              elseif opponent=="sa-api-alpha-only" then active_mods["mir-fixture-mir5-api-beta"]=nil
              elseif opponent=="sa-api-beta-only" then active_mods["mir-fixture-mir5-api-alpha"]=nil end
            end
            local environment={
              script={active_mods=active_mods,
                on_init=function(callback)callbacks.init=callback end,on_load=function(callback)callbacks.load=callback end,
                on_event=function(event,callback)callbacks.events[event]=callback end},
              defines={events={on_tick=1,on_player_joined_game=2,on_player_locale_changed=3,on_research_started=4,
                on_research_finished=6,on_research_cancelled=7,on_force_created=8},inventory={lab_input=1}},
              game=game,storage=storage,remote=remote,
              settings={startup={ ["mir5-library-standalone-identity-discovery"]={value=discovery} }},
              helpers={table_to_json=function(value)
                if value.seed_stage then seed_diagnostics[#seed_diagnostics+1]=value
                elseif value.science_counts then lab_diagnostics[#lab_diagnostics+1]=value
                elseif value.kind=="MIRLibraryAvailabilityFactsV1" then availability_diagnostics[#availability_diagnostics+1]=value
                else markers[#markers+1]=value end
                return "{}"
              end,create_profiler=create_profiler},
              log=function(value)
                if type(value)=="table" then
                  assert(value[1]=="" and value[2]=="[MIR5_LIBRARY_PROFILE] " and value[4]==" ")
                  local profiler=value[5]
                  assert(profiler.valid and profiler.running==false, 'native profiler was not stopped')
                  profiler_logs[#profiler_logs+1]={label=value[3],
                    native_output=(opponent=="profiler-variant" and "different-host-" or "host-")..profiler.ordinal}
                else
                  assert(value:match("^%[MIR5_LIBRARY_MULTIPLAYER%] RESULT ")
                    or value:match("^%[MIR5_LIBRARY_MULTIPLAYER_JOIN%] ")
                    or value:match("^%[MIR5_LIBRARY_MULTIPLAYER_LOCALE%] ")
                    or value:match("^%[MIR5_LIBRARY_STANDALONE_IDENTITY%] ")
                    or value:match("^%[MIR5_LIBRARY_POSITIVE_SEED%] ")
                    or value:match("^%[MIR5_LIBRARY_LAB_DIAGNOSTIC%] ")
                    or value:match("^%[MIR5_LIBRARY_AVAILABILITY%] "))
                end
              end,
            }
            environment._G=environment;setmetatable(environment,{__index=function(_,name)return _G[name]end})
            environment.require=function(name)
              assert(name=="positive-state" and selected.positive_state,"unexpected fixture import")
              if opponent=="positive-researched-setter-resets-level" then
                local stream=assert(io.open(positive_state_path,"r"));local body=stream:read("*a");stream:close()
                local changed,count=body:gsub("technology.level = index %+ 1","technology.level = index + 1\n    technology.researched = false")
                assert(count==1,"seed mutation did not target the single level assignment")
                return assert(load(changed,"fixture-seed-opponent","t",environment))()
              end
              local module,message=loadfile(positive_state_path,"t",environment);assert(module,message)
              return module()
            end
            local chunk,message=loadfile(path,"t",environment);assert(chunk,message)
            local ok,result=pcall(chunk);if not ok then return {ok=false,message=tostring(result)} end
            local function call(callback,event)
              local success,value=pcall(callback,event)
              return success,tostring(value)
            end
            ok,result=call(callbacks.init);if not ok then return {ok=false,message=result,seed_diagnostics=seed_diagnostics,researched_set_calls=researched_set_calls,storage_entries=storage[key] and 1 or 0} end
            if opponent=="fake-connected" then
              ok,result=call(callbacks.events[2],{player_index=1})
              return {ok=ok,message=result,phase=storage[key].phase,markers=markers}
            end
            en.connected=true
            ok,result=call(callbacks.events[2],{player_index=1});if not ok then return {ok=false,message=result} end
            if opponent~="unchanged-locales" then
              ok,result=call(callbacks.events[3],{player_index=1});if not ok then return {ok=false,message=result} end
            end
            if opponent=="absent-second-client" then
              ok,result=call(callbacks.events[1]);return {ok=ok,message=result,phase=storage[key].phase,markers=markers,saves=saves}
            end
            de.connected=true
            ok,result=call(callbacks.events[2],{player_index=2});if not ok then return {ok=false,message=result} end
            if opponent~="unchanged-locales" then
              ok,result=call(callbacks.events[3],{player_index=2});if not ok then return {ok=false,message=result} end
            end
            game.tick=game.tick+120
            ok,result=call(callbacks.events[1]);if not ok then return {ok=false,message=result} end
            if discovery then
              if storage[key].phase~="standalone-identity-discovery-complete" then
                return {ok=false,message="identity discovery did not stop after the pair predicate"}
              end
              return {ok=true,phase=storage[key].phase,markers=markers,screenshots=screenshots,open_calls=open_calls}
            end
            if storage[key].phase~="capturing-availability" then return {ok=false,message="Availability capture did not retain the terminal view"} end
            game.tick=game.tick+59
            ok,result=call(callbacks.events[1]);if not ok then return {ok=false,message=result} end
            if storage[key].phase~="capturing-availability" then return {ok=false,message="Availability view restored before render grace"} end
            game.tick=game.tick+1
            ok,result=call(callbacks.events[1]);if not ok then return {ok=false,message=result} end
            local live_ready=false
            for step=1,256 do
              game.tick=game.tick+1
              if opponent~="lab-deadline" and storage[key].phase=="researching-live-research" and force.current_research
                  and (storage[key].finished==0 or (storage[key].finished==1 and storage[key].first_completion_seen)) then
                ok,result=pcall(complete_mock_lab);if not ok then return {ok=false,message=tostring(result)} end
              end
              refresh_mock_gui(en);refresh_mock_gui(de)
              if storage[key].phase=="settling-initial-view" and game.tick>=storage[key].capture_after_tick then
                if opponent=="settled-root-rebuilt" then
                  local replacement={}
                  for name,value in pairs(en.gui.screen[ROOT_NAME]) do replacement[name]=value end
                  en.gui.screen[ROOT_NAME]=replacement
                elseif opponent=="settled-native-mutation" then
                  force.recipes["burner-mining-drill"].productivity_bonus=.5
                end
              end
              ok,result=call(callbacks.events[1]);if not ok then return {ok=false,message=result} end
              if storage[key].phase=="awaiting-rejoin" then live_ready=true;break end
            end
            if opponent=="lab-deadline" then
              game.tick=storage[key].live_deadline
              force.research_progress,force.research_enabled=.25,false
              lab.energy,lab.active,lab.status=0,false,23
              lab.electric_network_id=nil
              ok,result=call(callbacks.events[1])
              return {ok=ok,message=result,lab_diagnostics=lab_diagnostics,
                energy=lab.energy,active=lab.active,progress=force.research_progress,
                research_enabled=force.research_enabled,queue_count=#force.research_queue,
                level=force.technologies[gear].level,inventory_counts=inventory.counts,
                finished=storage[key].finished}
            end
            if not live_ready then return {ok=false,message="actual Library refresh did not reach rejoin state"} end
            en.connected,de.connected=false,false
            ok,result=call(callbacks.events[1]);if not ok then return {ok=false,message=result} end
            en.connected,de.connected=true,true
            ok,result=call(callbacks.events[2],{player_index=1});if not ok then return {ok=false,message=result} end
            ok,result=call(callbacks.events[2],{player_index=2});if not ok then return {ok=false,message=result} end
            game.tick=game.tick+120
            ok,result=call(callbacks.events[1]);if not ok then return {ok=false,message=result} end
            if storage[key].phase~="capturing-rejoin" or #saves~=0 then return {ok=false,message="rejoin capture did not defer the save"} end
            game.tick=game.tick+59
            ok,result=call(callbacks.events[1]);if not ok then return {ok=false,message=result} end
            if #saves~=0 then return {ok=false,message="rejoin saved before render grace"} end
            game.tick=game.tick+1
            ok,result=call(callbacks.events[1]);if not ok then return {ok=false,message=result} end
            if storage[key].phase~="awaiting-host-restart" then return {ok=false,message="rejoin phase did not request host restart"} end
            local before_load={phase=storage[key].phase,joins=storage[key].join_events,screenshots=storage[key].screenshot_calls,
              availability=storage[key].availability_checked,first=storage[key].measurements.first_open,native=storage[key].native.recipes["iron-gear-wheel"]}
            ok,result=call(callbacks.load);if not ok then return {ok=false,message=result} end
            if selected.positive_state then
              if opponent=="positive-holder-lost" then force.technologies[private_credit_ids[1]].level=1
              elseif opponent=="positive-holder-enabled" then force.technologies[private_credit_ids[4]].enabled=true
              elseif opponent=="positive-module-lost" then force.recipes["productivity-module"].productivity_bonus=0
              elseif opponent=="positive-cannon-lost" then force.cannon_speed=0
              elseif opponent=="positive-foreign-flags" then force.technologies["mir5-fixture-foreign-hidden-research"].prototype.hidden=false
              elseif opponent=="positive-personal-hidden-lost" then en.personal_hidden={} end
            end
            local after_load={phase=storage[key].phase,joins=storage[key].join_events,screenshots=storage[key].screenshot_calls,
              availability=storage[key].availability_checked,first=storage[key].measurements.first_open,native=storage[key].native.recipes["iron-gear-wheel"]}
            local load_unchanged=before_load.phase==after_load.phase and before_load.joins==after_load.joins
              and before_load.screenshots==after_load.screenshots and before_load.availability==after_load.availability
              and before_load.first==after_load.first and before_load.native==after_load.native
            en.connected,de.connected=false,false
            ok,result=call(callbacks.events[1]);if not ok then return {ok=false,message=result} end
            en.connected,de.connected=true,true
            ok,result=call(callbacks.events[2],{player_index=1});if not ok then return {ok=false,message=result} end
            ok,result=call(callbacks.events[2],{player_index=2});if not ok then return {ok=false,message=result} end
            game.tick=game.tick+120
            ok,result=call(callbacks.events[1]);if not ok then return {ok=false,message=result} end
            if storage[key].phase~="capturing-restart" or #saves~=1 then return {ok=false,message="restart capture did not defer the save"} end
            game.tick=game.tick+60
            ok,result=call(callbacks.events[1]);if not ok then return {ok=false,message=result} end
            return {ok=true,message="",phase=storage[key].phase,markers=markers,screenshots=screenshots,saves=saves,
              load_unchanged=load_unchanged,join_events=storage[key].join_events,measurements=storage[key].measurements,
              profiler_logs=profiler_logs,lab_diagnostics=lab_diagnostics,availability_diagnostics=availability_diagnostics,lab_insert_counts=insert_counts,
              rejected_bulk_inserts=rejected_bulk_inserts,private_query_calls=private_query_calls,
              private_query_order=private_query_order,positive_seed_resets=reset_count,seed_diagnostics=seed_diagnostics,researched_set_calls=researched_set_calls}
          end
        ''')

    def run_case(self, opponent=None, target="f200", control=CONTROL):
        previous = self.lua.globals().control_path
        self.lua.globals().control_path = Path(control).as_posix()
        self.lua.globals().opponent = opponent
        self.lua.globals().target = target
        try:
            return plain(self.lua.eval("run_library_multiplayer_fixture(control_path,opponent,target)"))
        finally:
            self.lua.globals().control_path = previous

    def test_profiles_and_fixture_metadata_pin_the_four_finite_base_closures(self):
        cases = (
            (F200_PROFILE, FIXTURE / "info.json", "f200", "2.0", "2.0.77",
             "D3BCFCA4DBEE407D472013B745CE2445D34AF6F021AACC5753EE0DAC54B56B0B",
             "5.0.20000", "mir5-library-multiplayer-f200-native-selection", "2.0", "base >= 2.0.77", "723D1E7721449FC26040E5E6629416767BDC20AD79CF8723115846DB662A1F87"),
            (CURRENT_F200_PROFILE, FIXTURE / "info.json", "f200", "2.0", "2.0.77",
             "D3BCFCA4DBEE407D472013B745CE2445D34AF6F021AACC5753EE0DAC54B56B0B",
             "5.0.20000", "mir5-library-multiplayer-current-f200-native-selection", "2.0", "base >= 2.0.77", "723D1E7721449FC26040E5E6629416767BDC20AD79CF8723115846DB662A1F87"),
            (F210_PROFILE, FIXTURE / "info-f210.json", "f210", "2.1", "2.1.23",
             "FE4A1DA30F322A0D0B8AEB3DF7276332222BAAA143E2352569B723E84B2B9060",
             "5.0.21000", "mir5-library-multiplayer-f210-native-selection", "2.1", "base >= 2.1.23", "2E1BE5952D2A4CC5C74A0D149E075D247BA110A3FAE5B6768D3EAEBABCEF989C"),
            (STANDALONE_F210_PROFILE, FIXTURE / "info-f210.json", "f210-standalone", "2.1", "2.1.23",
             "8DC3979B88784C111D51EC942F04345554635A1B93B7BD7CF536A1E7E903DB38",
             "5.0.21000", "mir5-library-multiplayer-standalone-f210-native-selection", "2.1", "base >= 2.1.23", "A15A7D628D66953D2E0C4D4FA288F47CBF9C5678327C7EB3D23ADB5DC78331C0"),
        )
        for profile_path, info_path, target, line, base, engine_sha, mir, kind, fixture_line, base_dependency, observer_sha in cases:
            with self.subTest(target=target):
                profile = json.loads(profile_path.read_text(encoding="utf-8"))
                info = json.loads(info_path.read_text(encoding="utf-8"))
                self.assertEqual((profile["target"], profile["factorio_line"], profile["engine"]["version"]),
                                 (target, line, base))
                self.assertEqual(profile["kind"], kind)
                self.assertEqual(profile["engine"]["sha256"], engine_sha)
                self.assertEqual(profile["mods"], [
                    {"name": "base", "version": base, "enabled": True},
                    {"name": "mir-fixture-mir5-active-mods-observer", "version": "0.1.0", "enabled": True},
                    {"name": "more-infinite-research", "version": mir, "enabled": True},
                    {"name": "mir-fixture-mir5-library-multiplayer", "version": "0.1.0", "enabled": True},
                ])
                self.assertEqual(profile["archive_sha256"], {
                    "mir-fixture-mir5-active-mods-observer_0.1.0.zip": observer_sha
                })
                self.assertEqual((info["name"], info["version"], info["factorio_version"]),
                                 ("mir-fixture-mir5-library-multiplayer", "0.1.0", fixture_line))
                self.assertEqual(info["dependencies"], [base_dependency, f"more-infinite-research = {mir}"])
                self.assertNotIn("space-age", {entry["name"] for entry in profile["mods"]})

    def test_f210_api_client_profile_binds_the_freeze_and_exact_six_mod_closure(self):
        profile = json.loads(F210_API_CONSUMERS_PROFILE.read_text(encoding="utf-8"))
        self.assertEqual(profile["kind"], "mir5-library-api-consumers-f210-native-selection")
        self.assertEqual((profile["target"], profile["factorio_line"], profile["settings_mode"]),
                         ("f210", "2.1", "Defaults"))
        self.assertEqual(profile["engine"], {
            "version": "2.1.23",
            "sha256": "FE4A1DA30F322A0D0B8AEB3DF7276332222BAAA143E2352569B723E84B2B9060",
        })
        self.assertEqual([(row["name"], row["version"], row["enabled"]) for row in profile["mods"]], [
            ("base", "2.1.23", True),
            ("mir-fixture-mir5-active-mods-observer", "0.1.0", True),
            ("more-infinite-research", "5.0.21000", True),
            ("mir-fixture-mir5-library-multiplayer", "0.1.0", True),
            ("mir-fixture-mir5-api-alpha", "0.1.0", True),
            ("mir-fixture-mir5-api-beta", "0.1.0", True),
        ])
        self.assertEqual(profile["archive_sha256"], {
            "mir-fixture-mir5-active-mods-observer_0.1.0.zip":
                "2E1BE5952D2A4CC5C74A0D149E075D247BA110A3FAE5B6768D3EAEBABCEF989C",
            "more-infinite-research_5.0.21000.zip":
                "428A789CA03828D2F7F93EC65C49FD3157FD6D547CC569DDA2C0129D6504647A",
        })
        self.assertNotIn("mir-fixture-mir5-api-beta-production", {row["name"] for row in profile["mods"]})

    def test_current_linux_f210_api_client_profile_binds_the_exact_current_six_mod_closure(self):
        profile = json.loads(CURRENT_LINUX_F210_API_CONSUMERS_PROFILE.read_text(encoding="utf-8"))
        self.assertEqual(profile["kind"], "mir5-library-api-consumers-current-linux-f210-native-selection")
        self.assertEqual((profile["target"], profile["factorio_line"], profile["settings_mode"],
                          profile["session_expected_peak_memory_mib"]),
                         ("f210-current-linux", "2.1", "Defaults", 7168))
        self.assertEqual(profile["engine"], {
            "version": "2.1.24",
            "sha256": "1CD21159CB48B92C7258407ECD9D52CFE900F276A52D4DDA9577DCDB27AFC0CF",
        })
        self.assertEqual([(row["name"], row["version"], row["enabled"]) for row in profile["mods"]], [
            ("base", "2.1.24", True),
            ("mir-fixture-mir5-active-mods-observer", "0.1.0", True),
            ("more-infinite-research", MIR_517_F210, True),
            ("mir-fixture-mir5-library-multiplayer", "0.1.2", True),
            ("mir-fixture-mir5-api-alpha", "0.1.0", True),
            ("mir-fixture-mir5-api-beta", "0.1.0", True),
        ])
        self.assertEqual(profile["archive_sha256"], {
            "mir-fixture-mir5-api-alpha_0.1.0.zip":
                "DB5ED843FA9D85A1ABDC22595E62D315CA1A2191C846208079F85D4D016CE904",
            "mir-fixture-mir5-api-beta_0.1.0.zip":
                "943AF6BF26C0B4C0CE4861C1E25CAC0CB90DACF08A7A8229669A1DA481F01894",
            "mir-fixture-mir5-active-mods-observer_0.1.0.zip":
                "A15A7D628D66953D2E0C4D4FA288F47CBF9C5678327C7EB3D23ADB5DC78331C0",
            "more-infinite-research_" + MIR_517_F210 + ".zip":
                "5B22C97C4E63456AC4F6F4C28784B039A1AE9A6B09886D15FF068B740421CB50",
        })

    def test_current_linux_responsive_f210_api_client_profile_binds_a_separate_six_mod_closure(self):
        profile = json.loads(CURRENT_LINUX_RESPONSIVE_F210_API_CONSUMERS_PROFILE.read_text(encoding="utf-8"))
        self.assertEqual(profile["kind"], "mir5-library-api-consumers-current-linux-responsive-f210-native-selection")
        self.assertEqual((profile["target"], profile["factorio_line"], profile["settings_mode"],
                          profile["session_expected_peak_memory_mib"]),
                         ("f210-current-linux-responsive", "2.1", "Defaults", 7168))
        self.assertEqual(profile["engine"], {
            "version": "2.1.24",
            "sha256": "1CD21159CB48B92C7258407ECD9D52CFE900F276A52D4DDA9577DCDB27AFC0CF",
        })
        self.assertEqual([(row["name"], row["version"], row["enabled"]) for row in profile["mods"]], [
            ("base", "2.1.24", True),
            ("mir-fixture-mir5-active-mods-observer", "0.1.0", True),
            ("more-infinite-research", MIR_517_F210, True),
            ("mir-fixture-mir5-library-multiplayer", "0.1.3", True),
            ("mir-fixture-mir5-api-alpha", "0.1.0", True),
            ("mir-fixture-mir5-api-beta", "0.1.0", True),
        ])
        self.assertEqual(profile["archive_sha256"], json.loads(CURRENT_LINUX_F210_API_CONSUMERS_PROFILE.read_text(encoding="utf-8"))["archive_sha256"])

    def test_current_linux_responsive_v014_f210_api_client_profile_keeps_controls_separate_from_the_fixture_archive(self):
        profile = json.loads(CURRENT_LINUX_RESPONSIVE_V014_F210_API_CONSUMERS_PROFILE.read_text(encoding="utf-8"))
        self.assertEqual(profile["kind"], "mir5-library-api-consumers-current-linux-responsive-v014-f210-native-selection")
        self.assertEqual((profile["target"], profile["factorio_line"], profile["settings_mode"],
                          profile["session_expected_peak_memory_mib"]),
                         ("f210-current-linux-responsive-v014", "2.1", "Defaults", 7168))
        self.assertEqual(profile["engine"], {
            "version": "2.1.24",
            "sha256": "1CD21159CB48B92C7258407ECD9D52CFE900F276A52D4DDA9577DCDB27AFC0CF",
        })
        self.assertEqual([(row["name"], row["version"], row["enabled"]) for row in profile["mods"]], [
            ("base", "2.1.24", True),
            ("mir-fixture-mir5-active-mods-observer", "0.1.0", True),
            ("more-infinite-research", MIR_517_F210, True),
            ("mir-fixture-mir5-library-multiplayer", "0.1.4", True),
            ("mir-fixture-mir5-api-alpha", "0.1.0", True),
            ("mir-fixture-mir5-api-beta", "0.1.0", True),
        ])
        self.assertEqual(profile["archive_sha256"],
                         json.loads(CURRENT_LINUX_RESPONSIVE_F210_API_CONSUMERS_PROFILE.read_text(encoding="utf-8"))["archive_sha256"])
        self.assertNotIn("mir-fixture-mir5-library-multiplayer_0.1.4.zip", profile["archive_sha256"])

    def test_current_linux_responsive_v015_f210_api_client_profile_keeps_controls_separate_from_the_fixture_archive(self):
        profile = json.loads(CURRENT_LINUX_RESPONSIVE_V015_F210_API_CONSUMERS_PROFILE.read_text(encoding="utf-8"))
        self.assertEqual(profile["kind"], "mir5-library-api-consumers-current-linux-responsive-v015-f210-native-selection")
        self.assertEqual((profile["target"], profile["factorio_line"], profile["settings_mode"],
                          profile["session_expected_peak_memory_mib"]),
                         ("f210-current-linux-responsive-v015", "2.1", "Defaults", 7168))
        self.assertEqual(profile["engine"], {
            "version": "2.1.24",
            "sha256": "1CD21159CB48B92C7258407ECD9D52CFE900F276A52D4DDA9577DCDB27AFC0CF",
        })
        self.assertEqual([(row["name"], row["version"], row["enabled"]) for row in profile["mods"]], [
            ("base", "2.1.24", True),
            ("mir-fixture-mir5-active-mods-observer", "0.1.0", True),
            ("more-infinite-research", MIR_517_F210, True),
            ("mir-fixture-mir5-library-multiplayer", "0.1.5", True),
            ("mir-fixture-mir5-api-alpha", "0.1.0", True),
            ("mir-fixture-mir5-api-beta", "0.1.0", True),
        ])
        self.assertEqual(profile["archive_sha256"],
                         json.loads(CURRENT_LINUX_RESPONSIVE_F210_API_CONSUMERS_PROFILE.read_text(encoding="utf-8"))["archive_sha256"])
        self.assertNotIn("mir-fixture-mir5-library-multiplayer_0.1.5.zip", profile["archive_sha256"])

    def test_multiplayer_wrapper_admits_only_the_current_linux_f210_api_profile_before_composition(self):
        script = r'''
          $ErrorActionPreference='Stop'; Set-StrictMode -Version Latest
          $tokens=$null;$errors=$null
          $ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_WRAPPER,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw $errors[0].Message}
          function Assert-Session([bool]$Condition,[string]$Message){if(-not$Condition){throw $Message}}
          $node=@($ast.FindAll({param($candidate)
            $candidate -is [Management.Automation.Language.FunctionDefinitionAst] -and $candidate.Name -ceq 'Assert-MultiplayerFixtureSelection'
          },$true))
          if($node.Count-ne1){throw 'selection function is absent or ambiguous'}
          function Assert-Session([bool]$Condition,[string]$Message){if(-not$Condition){throw $Message}}
          Invoke-Expression $node[0].Extent.Text
          function Read-Profile {Get-Content -LiteralPath $env:MIR_TEST_CURRENT_LINUX_PROFILE -Raw|ConvertFrom-Json -AsHashtable}
          $engine='1CD21159CB48B92C7258407ECD9D52CFE900F276A52D4DDA9577DCDB27AFC0CF'
          $mir='5B22C97C4E63456AC4F6F4C28784B039A1AE9A6B09886D15FF068B740421CB50'
          $selected=Assert-MultiplayerFixtureSelection -Selection (Read-Profile) -EngineSha256 $engine -FixtureCase 'library-multiplayer' -ExpectedMIRArchiveSha256 $mir -SessionExpectedPeakMemoryMiB 7168
          if($selected.kind-cne'mir5-library-api-consumers-current-linux-f210-native-selection'-or$selected.base-cne'2.1.24'-or$selected.mir-cne'5.0.21017'-or$selected.build_version-ne87808-or$selected.linux_private_displays-ne$true-or$selected.fixture_archive_sha256-cne'CED93A4FDBB955E3C8FC82487CB27F1236AD7B4E4FFC95156737B2890BDBA862'-or$selected.fixture_source_revision-cne'3c6cf808745fe88741ceea0a33bf950cec8f8176'){throw 'current Linux API target differs'}
          function Assert-Rejected([string]$Name,[scriptblock]$Mutate,[string]$Engine=$engine){
            $selection=Read-Profile;&$Mutate $selection
            try{$null=Assert-MultiplayerFixtureSelection -Selection $selection -EngineSha256 $Engine -FixtureCase 'library-multiplayer' -ExpectedMIRArchiveSha256 $mir -SessionExpectedPeakMemoryMiB 7168}catch{return}
            throw "current Linux API profile accepted opponent: $Name"
          }
          Assert-Rejected 'wrong engine argument' {} ('A'*64)
          Assert-Rejected 'wrong Base tuple' {param($s)($s.mods|Where-Object name -CEQ 'base').version='2.1.23'}
          Assert-Rejected 'wrong MIR tuple' {param($s)($s.mods|Where-Object name -CEQ 'more-infinite-research').version='5.0.21016'}
          Assert-Rejected 'missing alpha' {param($s)$s.mods=@($s.mods|Where-Object name -CNE 'mir-fixture-mir5-api-alpha')}
          Assert-Rejected 'missing beta' {param($s)$s.mods=@($s.mods|Where-Object name -CNE 'mir-fixture-mir5-api-beta')}
          Assert-Rejected 'wrong current MIR archive' {param($s)$s.archive_sha256['more-infinite-research_5.0.21017.zip']='A'*64}
          Assert-Rejected 'wrong alpha archive' {param($s)$s.archive_sha256['mir-fixture-mir5-api-alpha_0.1.0.zip']='A'*64}
          Assert-Rejected 'wrong beta archive' {param($s)$s.archive_sha256['mir-fixture-mir5-api-beta_0.1.0.zip']='A'*64}
        '''
        result = subprocess.run(
            ["pwsh", "-NoLogo", "-NoProfile", "-Command", script], capture_output=True, text=True,
            env=dict(os.environ, MIR_TEST_WRAPPER=str(WRAPPER),
                     MIR_TEST_CURRENT_LINUX_PROFILE=str(CURRENT_LINUX_F210_API_CONSUMERS_PROFILE)),
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_multiplayer_wrapper_binds_the_responsive_current_linux_fixture_before_composition(self):
        script = r'''
          $ErrorActionPreference='Stop'; Set-StrictMode -Version Latest
          $tokens=$null;$errors=$null
          $ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_WRAPPER,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw $errors[0].Message}
          function Assert-Session([bool]$Condition,[string]$Message){if(-not$Condition){throw $Message}}
          $node=@($ast.FindAll({param($candidate)
            $candidate -is [Management.Automation.Language.FunctionDefinitionAst] -and $candidate.Name -ceq 'Assert-MultiplayerFixtureSelection'
          },$true))
          if($node.Count-ne1){throw 'selection function is absent or ambiguous'}
          Invoke-Expression $node[0].Extent.Text
          function Read-Profile {Get-Content -LiteralPath $env:MIR_TEST_RESPONSIVE_PROFILE -Raw|ConvertFrom-Json -AsHashtable}
          $engine='1CD21159CB48B92C7258407ECD9D52CFE900F276A52D4DDA9577DCDB27AFC0CF'
          $mir='5B22C97C4E63456AC4F6F4C28784B039A1AE9A6B09886D15FF068B740421CB50'
          $selected=Assert-MultiplayerFixtureSelection -Selection (Read-Profile) -EngineSha256 $engine -FixtureCase 'library-multiplayer' -ExpectedMIRArchiveSha256 $mir -SessionExpectedPeakMemoryMiB 7168
          if($selected.kind-cne'mir5-library-api-consumers-current-linux-responsive-f210-native-selection'-or$selected.fixture_archive_name-cne'mir-fixture-mir5-library-multiplayer_0.1.3.zip'-or$selected.fixture_archive_sha256-cne'E7340D20575B726BF25BBBAC85257E82A6BF2B657A97C4C9A687A0500752CEFD'-or$selected.fixture_source_revision-cne'ef6e173a628fd8acd5e95975c40c515c2cc2ba23'-or$selected.fixture_source_metadata-cne'info-f210-current-517-responsive.json'-or$selected.fixture_version-cne'0.1.3'){throw 'responsive current Linux fixture target differs'}
          function Assert-Rejected([string]$Name,[scriptblock]$Mutate){
            $selection=Read-Profile;&$Mutate $selection
            try{$null=Assert-MultiplayerFixtureSelection -Selection $selection -EngineSha256 $engine -FixtureCase 'library-multiplayer' -ExpectedMIRArchiveSha256 $mir -SessionExpectedPeakMemoryMiB 7168}catch{return}
            throw "responsive current Linux profile accepted opponent: $Name"
          }
          Assert-Rejected 'retained fixture version' {param($s)($s.mods|Where-Object name -CEQ 'mir-fixture-mir5-library-multiplayer').version='0.1.2'}
          Assert-Rejected 'wrong Base tuple' {param($s)($s.mods|Where-Object name -CEQ 'base').version='2.1.23'}
          Assert-Rejected 'wrong current MIR archive' {param($s)$s.archive_sha256['more-infinite-research_5.0.21017.zip']='A'*64}
          Assert-Rejected 'missing beta' {param($s)$s.mods=@($s.mods|Where-Object name -CNE 'mir-fixture-mir5-api-beta')}
        '''
        result = subprocess.run(
            ["pwsh", "-NoLogo", "-NoProfile", "-Command", script], capture_output=True, text=True,
            env=dict(os.environ, MIR_TEST_WRAPPER=str(WRAPPER),
                     MIR_TEST_RESPONSIVE_PROFILE=str(CURRENT_LINUX_RESPONSIVE_F210_API_CONSUMERS_PROFILE)),
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_multiplayer_wrapper_binds_the_v014_availability_fixture_through_a_separate_source_projection(self):
        script = r'''
          $ErrorActionPreference='Stop';Set-StrictMode -Version Latest
          $tokens=$null;$errors=$null
          $ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_WRAPPER,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw $errors[0].Message}
          $node=@($ast.FindAll({param($candidate)
            $candidate -is [Management.Automation.Language.FunctionDefinitionAst] -and $candidate.Name -ceq 'Assert-MultiplayerFixtureSelection'
          },$true))
          if($node.Count-ne1){throw 'selection function is absent or ambiguous'}
          function Assert-Session([bool]$Condition,[string]$Message){if(-not$Condition){throw $Message}}
          Invoke-Expression $node[0].Extent.Text
          function Read-Profile {Get-Content -LiteralPath $env:MIR_TEST_RESPONSIVE_V014_PROFILE -Raw|ConvertFrom-Json -AsHashtable}
          $engine='1CD21159CB48B92C7258407ECD9D52CFE900F276A52D4DDA9577DCDB27AFC0CF'
          $mir='5B22C97C4E63456AC4F6F4C28784B039A1AE9A6B09886D15FF068B740421CB50'
          $selected=Assert-MultiplayerFixtureSelection -Selection (Read-Profile) -EngineSha256 $engine -FixtureCase 'library-multiplayer' -ExpectedMIRArchiveSha256 $mir -SessionExpectedPeakMemoryMiB 7168
          if($selected.kind-cne'mir5-library-api-consumers-current-linux-responsive-v014-f210-native-selection'-or$selected.fixture_archive_name-cne'mir-fixture-mir5-library-multiplayer_0.1.4.zip'-or$selected.fixture_archive_sha256-cne'B3714EE98C860BCD873B9AA00678C93F1D74D55D22AE54E49C3B70811548C706'-or$selected.fixture_source_revision-cne'b96435710ab415dcff9aa5614fc9868956f6d5af'-or$selected.fixture_source_metadata-cne'info-f210-current-517-responsive-v014.json'-or$selected.fixture_version-cne'0.1.4'){throw 'v014 Availability fixture target differs'}
          function Assert-Rejected([string]$Name,[scriptblock]$Mutate){
            $selection=Read-Profile;&$Mutate $selection
            try{$null=Assert-MultiplayerFixtureSelection -Selection $selection -EngineSha256 $engine -FixtureCase 'library-multiplayer' -ExpectedMIRArchiveSha256 $mir -SessionExpectedPeakMemoryMiB 7168}catch{return}
            throw "v014 Availability profile accepted opponent: $Name"
          }
          Assert-Rejected 'retained responsive fixture version' {param($s)($s.mods|Where-Object name -CEQ 'mir-fixture-mir5-library-multiplayer').version='0.1.3'}
          Assert-Rejected 'wrong target' {param($s)$s.target='f210-current-linux-responsive'}
          Assert-Rejected 'wrong Base tuple' {param($s)($s.mods|Where-Object name -CEQ 'base').version='2.1.23'}
          Assert-Rejected 'wrong current MIR archive' {param($s)$s.archive_sha256['more-infinite-research_5.0.21017.zip']='A'*64}
          Assert-Rejected 'missing beta' {param($s)$s.mods=@($s.mods|Where-Object name -CNE 'mir-fixture-mir5-api-beta')}
        '''
        result = subprocess.run(
            ["pwsh", "-NoLogo", "-NoProfile", "-Command", script], capture_output=True, text=True,
            env=dict(os.environ, MIR_TEST_WRAPPER=str(WRAPPER),
                     MIR_TEST_RESPONSIVE_V014_PROFILE=str(CURRENT_LINUX_RESPONSIVE_V014_F210_API_CONSUMERS_PROFILE)),
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_multiplayer_wrapper_binds_the_v015_queue_context_fixture_through_a_separate_source_projection(self):
        script = r'''
          $ErrorActionPreference='Stop';Set-StrictMode -Version Latest
          $tokens=$null;$errors=$null
          $ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_WRAPPER,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw $errors[0].Message}
          $node=@($ast.FindAll({param($candidate)
            $candidate -is [Management.Automation.Language.FunctionDefinitionAst] -and $candidate.Name -ceq 'Assert-MultiplayerFixtureSelection'
          },$true))
          if($node.Count-ne1){throw 'selection function is absent or ambiguous'}
          function Assert-Session([bool]$Condition,[string]$Message){if(-not$Condition){throw $Message}}
          Invoke-Expression $node[0].Extent.Text
          function Read-Profile {Get-Content -LiteralPath $env:MIR_TEST_RESPONSIVE_V015_PROFILE -Raw|ConvertFrom-Json -AsHashtable}
          $engine='1CD21159CB48B92C7258407ECD9D52CFE900F276A52D4DDA9577DCDB27AFC0CF'
          $mir='5B22C97C4E63456AC4F6F4C28784B039A1AE9A6B09886D15FF068B740421CB50'
          $selected=Assert-MultiplayerFixtureSelection -Selection (Read-Profile) -EngineSha256 $engine -FixtureCase 'library-multiplayer' -ExpectedMIRArchiveSha256 $mir -SessionExpectedPeakMemoryMiB 7168
          if($selected.kind-cne'mir5-library-api-consumers-current-linux-responsive-v015-f210-native-selection'-or$selected.fixture_archive_name-cne'mir-fixture-mir5-library-multiplayer_0.1.5.zip'-or$selected.fixture_archive_sha256-cne'CAC05BAE5E3D67D85681B9C0FEC376D71809A7A4E6811A274C6468ADD8ED36FC'-or$selected.fixture_source_revision-cne'0dac003903a317137cf993b5bd22074a3e5013a8'-or$selected.fixture_source_metadata-cne'info-f210-current-517-responsive-v015.json'-or$selected.fixture_version-cne'0.1.5'){throw 'v015 queue-context fixture target differs'}
          function Assert-Rejected([string]$Name,[scriptblock]$Mutate){
            $selection=Read-Profile;&$Mutate $selection
            try{$null=Assert-MultiplayerFixtureSelection -Selection $selection -EngineSha256 $engine -FixtureCase 'library-multiplayer' -ExpectedMIRArchiveSha256 $mir -SessionExpectedPeakMemoryMiB 7168}catch{return}
            throw "v015 queue-context profile accepted opponent: $Name"
          }
          Assert-Rejected 'retained v014 fixture version' {param($s)($s.mods|Where-Object name -CEQ 'mir-fixture-mir5-library-multiplayer').version='0.1.4'}
          Assert-Rejected 'wrong target' {param($s)$s.target='f210-current-linux-responsive-v014'}
          Assert-Rejected 'wrong Base tuple' {param($s)($s.mods|Where-Object name -CEQ 'base').version='2.1.23'}
          Assert-Rejected 'wrong current MIR archive' {param($s)$s.archive_sha256['more-infinite-research_5.0.21017.zip']='A'*64}
          Assert-Rejected 'missing beta' {param($s)$s.mods=@($s.mods|Where-Object name -CNE 'mir-fixture-mir5-api-beta')}
        '''
        result = subprocess.run(
            ["pwsh", "-NoLogo", "-NoProfile", "-Command", script], capture_output=True, text=True,
            env=dict(os.environ, MIR_TEST_WRAPPER=str(WRAPPER),
                     MIR_TEST_RESPONSIVE_V015_PROFILE=str(CURRENT_LINUX_RESPONSIVE_V015_F210_API_CONSUMERS_PROFILE)),
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_linux_display_typed_envelope_survives_the_current_target_branch(self):
        old_source = subprocess.run(
            ["git", "show", "d5b1870841722afdad80e115a0eb38b24dc035c4:tools/Invoke-MultiplayerFixture.ps1"],
            cwd=ROOT, capture_output=True, check=False,
        )
        self.assertEqual(old_source.returncode, 0, old_source.stderr.decode("utf-8", "replace"))
        script = r'''
          $ErrorActionPreference='Stop'; Set-StrictMode -Version Latest
          function Invoke-EntryBinding([string]$Path,[bool]$RouteFlag,$Envelope){
            $tokens=$null;$errors=$null;$ast=[Management.Automation.Language.Parser]::ParseFile($Path,[ref]$tokens,[ref]$errors)
            if($errors.Count){throw $errors[0].Message}
            $paramText=$ast.ParamBlock.Extent.Text
            $assignments=@($ast.FindAll({param($candidate)$candidate-is[Management.Automation.Language.AssignmentStatementAst]-and($candidate.Left.Extent.Text-ceq'$usesLinuxPrivateDisplays'-or$candidate.Left.Extent.Text-ceq'$linuxPrivateDisplays')},$true))
            if($assignments.Count-ne1){throw 'current Linux display target assignment is absent or ambiguous'}
            $assignment=$assignments[0].Extent.Text;$routeLiteral=if($RouteFlag){'$true'}else{'$false'}
            $probe=[scriptblock]::Create($paramText+"`nSet-StrictMode -Version Latest`n`$target=[pscustomobject]@{linux_private_displays="+$routeLiteral+"}`n"+$assignment+"`nif("+$routeLiteral+"){if(-not(`$LinuxPrivateDisplays-is[Collections.IDictionary])-or-not`$usesLinuxPrivateDisplays){throw 'typed current envelope branch differs'}}else{if(`$null-ne`$LinuxPrivateDisplays-or`$usesLinuxPrivateDisplays){throw 'typed legacy envelope branch differs'}}`n[ordered]@{selected=`$usesLinuxPrivateDisplays}")
            return & $probe -ArchiveLibrary 'library' -FactorioBin 'factorio' -ProfilePath 'profile' -FixtureSources @('fixture') -ExpectedMIRArchiveSha256 ('C'*64) -OutputRoot 'output' -LinuxPrivateDisplays $Envelope -RepoRoot $env:MIR_TEST_ROOT
          }
          $envelope=[ordered]@{python='python';display_cli='display';display_cli_sha256=('A'*64);display_module_sha256=('B'*64);checkout='checkout';roles=@()}
          $current=Invoke-EntryBinding $env:MIR_TEST_WRAPPER $true $envelope;if($current.selected-ne$true){throw 'current typed current-route branch differs'}
          $legacy=Invoke-EntryBinding $env:MIR_TEST_WRAPPER $false $null;if($legacy.selected-ne$false){throw 'current typed legacy-route branch differs'}
          foreach($case in @([pscustomobject]@{flag=$true;envelope=$envelope;name='current'},[pscustomobject]@{flag=$false;envelope=$null;name='legacy'})){$oldFailure=$null;try{Invoke-EntryBinding $env:MIR_TEST_OLD_WRAPPER $case.flag $case.envelope|Out-Null}catch{$oldFailure=$_.Exception.Message};if($oldFailure-notmatch'Cannot convert value'){throw "d5 typed-envelope counterfactual differs:$($case.name)/$oldFailure"}}
        '''
        with tempfile.TemporaryDirectory(prefix="mir5-linux-display-param-", dir=ROOT / "build/tmp") as work:
            old_wrapper = Path(work) / "Invoke-MultiplayerFixture-d5.ps1"
            old_wrapper.write_bytes(old_source.stdout)
            result = subprocess.run(
                ["pwsh", "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", script],
                capture_output=True, text=True,
                env={**os.environ, "MIR_TEST_ROOT": str(ROOT), "MIR_TEST_WRAPPER": str(WRAPPER), "MIR_TEST_OLD_WRAPPER": str(old_wrapper)},
                check=False,
            )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_standalone_f210_api_client_profile_binds_the_exact_current_six_mod_closure(self):
        profile = json.loads(STANDALONE_F210_API_CONSUMERS_PROFILE.read_text(encoding="utf-8"))
        self.assertEqual(profile["kind"], "mir5-library-api-consumers-standalone-f210-native-selection")
        self.assertEqual((profile["target"], profile["factorio_line"], profile["settings_mode"]),
                         ("f210-standalone", "2.1", "Defaults"))
        self.assertEqual(profile["engine"], {
            "version": "2.1.23",
            "sha256": "8DC3979B88784C111D51EC942F04345554635A1B93B7BD7CF536A1E7E903DB38",
        })
        self.assertEqual([(row["name"], row["version"], row["enabled"]) for row in profile["mods"]], [
            ("base", "2.1.23", True),
            ("mir-fixture-mir5-active-mods-observer", "0.1.0", True),
            ("more-infinite-research", "5.0.21000", True),
            ("mir-fixture-mir5-library-multiplayer", "0.1.0", True),
            ("mir-fixture-mir5-api-alpha", "0.1.0", True),
            ("mir-fixture-mir5-api-beta", "0.1.0", True),
        ])
        self.assertEqual(profile["archive_sha256"], {
            "mir-fixture-mir5-active-mods-observer_0.1.0.zip":
                "A15A7D628D66953D2E0C4D4FA288F47CBF9C5678327C7EB3D23ADB5DC78331C0",
            "more-infinite-research_5.0.21000.zip":
                "2ABAF369E020D8AD18A0C04940A8811BECFA5E63E5B479C668E2D3A3123D032B",
            "mir-fixture-mir5-api-alpha_0.1.0.zip":
                "DB5ED843FA9D85A1ABDC22595E62D315CA1A2191C846208079F85D4D016CE904",
            "mir-fixture-mir5-api-beta_0.1.0.zip":
                "690004F145E8B0DD52B4030BD8B27F7B581495EEFAAC5CB3A2F30A23FCA08951",
        })
        self.assertNotIn("mir-fixture-mir5-api-beta-production", {row["name"] for row in profile["mods"]})

    def test_current_standalone_f210_api_client_profile_binds_the_new_current_archive_and_six_mod_closure(self):
        profile = json.loads(CURRENT_STANDALONE_F210_API_CONSUMERS_PROFILE.read_text(encoding="utf-8"))
        self.assertEqual(profile["kind"], "mir5-library-api-consumers-current-standalone-f210-native-selection")
        self.assertEqual((profile["target"], profile["factorio_line"], profile["settings_mode"],
                          profile["session_expected_peak_memory_mib"]),
                         ("f210-standalone", "2.1", "Defaults", 7168))
        self.assertEqual(profile["engine"], {
            "version": "2.1.23",
            "sha256": "8DC3979B88784C111D51EC942F04345554635A1B93B7BD7CF536A1E7E903DB38",
        })
        self.assertEqual([(row["name"], row["version"], row["enabled"]) for row in profile["mods"]], [
            ("base", "2.1.23", True),
            ("mir-fixture-mir5-active-mods-observer", "0.1.0", True),
            ("more-infinite-research", "5.0.21000", True),
            ("mir-fixture-mir5-library-multiplayer", "0.1.0", True),
            ("mir-fixture-mir5-api-alpha", "0.1.0", True),
            ("mir-fixture-mir5-api-beta", "0.1.0", True),
        ])
        self.assertEqual(profile["archive_sha256"], {
            "mir-fixture-mir5-active-mods-observer_0.1.0.zip":
                "A15A7D628D66953D2E0C4D4FA288F47CBF9C5678327C7EB3D23ADB5DC78331C0",
            "more-infinite-research_5.0.21000.zip":
                "A8D0A4590154F3106E59BDB269F1AEB3ED8CC523F18F00ED7D76DC89059F5B8D",
            "mir-fixture-mir5-api-alpha_0.1.0.zip":
                "DB5ED843FA9D85A1ABDC22595E62D315CA1A2191C846208079F85D4D016CE904",
            "mir-fixture-mir5-api-beta_0.1.0.zip":
                "690004F145E8B0DD52B4030BD8B27F7B581495EEFAAC5CB3A2F30A23FCA08951",
        })
        self.assertNotIn("mir-fixture-mir5-api-beta-production", {row["name"] for row in profile["mods"]})

    def test_current_standalone_f210_space_age_api_client_profile_binds_the_exact_ten_mod_closure(self):
        profile = json.loads(CURRENT_STANDALONE_F210_SPACE_AGE_API_CONSUMERS_PROFILE.read_text(encoding="utf-8"))
        self.assertEqual(profile["kind"], "mir5-library-api-consumers-current-space-age-standalone-f210-native-selection")
        self.assertEqual((profile["target"], profile["factorio_line"], profile["settings_mode"],
                          profile["session_expected_peak_memory_mib"], profile["space_age_library"]),
                         ("f210-standalone", "2.1", "Defaults", 8192, True))
        self.assertEqual(profile["engine"], {
            "version": "2.1.23",
            "sha256": "8DC3979B88784C111D51EC942F04345554635A1B93B7BD7CF536A1E7E903DB38",
        })
        self.assertEqual([(row["name"], row["version"], row["enabled"]) for row in profile["mods"]], [
            ("base", "2.1.23", True),
            ("elevated-rails", "2.1.23", True),
            ("quality", "2.1.23", True),
            ("recycler", "2.1.23", True),
            ("space-age", "2.1.23", True),
            ("mir-fixture-mir5-active-mods-observer", "0.1.0", True),
            ("more-infinite-research", "5.0.21000", True),
            ("mir-fixture-mir5-library-multiplayer", "0.2.0", True),
            ("mir-fixture-mir5-api-alpha", "0.1.0", True),
            ("mir-fixture-mir5-api-beta", "0.1.0", True),
        ])
        self.assertEqual(profile["archive_sha256"], {
            "mir-fixture-mir5-active-mods-observer_0.1.0.zip":
                "A15A7D628D66953D2E0C4D4FA288F47CBF9C5678327C7EB3D23ADB5DC78331C0",
            "more-infinite-research_5.0.21000.zip":
                "A8D0A4590154F3106E59BDB269F1AEB3ED8CC523F18F00ED7D76DC89059F5B8D",
            "mir-fixture-mir5-api-alpha_0.1.0.zip":
                "DB5ED843FA9D85A1ABDC22595E62D315CA1A2191C846208079F85D4D016CE904",
            "mir-fixture-mir5-api-beta_0.1.0.zip":
                "690004F145E8B0DD52B4030BD8B27F7B581495EEFAAC5CB3A2F30A23FCA08951",
        })
        self.assertNotIn("mir-fixture-mir5-api-beta-production", {row["name"] for row in profile["mods"]})

    def test_private_credit_profiles_bind_the_current_archive_and_distinct_base_and_space_age_closures(self):
        cases = (
            (PRIVATE_CREDITS_BASE_PROFILE,
             "mir5-library-api-consumers-private-credits-standalone-f210-native-selection", 7168, False,
             [
                 ("base", "2.1.23"),
                 ("mir-fixture-mir5-active-mods-observer", "0.1.0"),
                 ("more-infinite-research", "5.0.21000"),
                 ("mir-fixture-mir5-library-multiplayer", "0.3.0"),
                 ("mir-fixture-mir5-api-alpha", "0.1.0"),
                 ("mir-fixture-mir5-api-beta", "0.1.0"),
             ]),
            (PRIVATE_CREDITS_SPACE_AGE_PROFILE,
             "mir5-library-api-consumers-private-credits-space-age-standalone-f210-native-selection", 8192, True,
             [
                 ("base", "2.1.23"),
                 ("elevated-rails", "2.1.23"),
                 ("quality", "2.1.23"),
                 ("recycler", "2.1.23"),
                 ("space-age", "2.1.23"),
                 ("mir-fixture-mir5-active-mods-observer", "0.1.0"),
                 ("more-infinite-research", "5.0.21000"),
                 ("mir-fixture-mir5-library-multiplayer", "0.3.0"),
                 ("mir-fixture-mir5-api-alpha", "0.1.0"),
                 ("mir-fixture-mir5-api-beta", "0.1.0"),
             ]),
        )
        for path, kind, memory_mib, space_age, expected_mods in cases:
            with self.subTest(profile=path.name):
                profile = json.loads(path.read_text(encoding="utf-8"))
                self.assertEqual((profile["kind"], profile["target"], profile["factorio_line"],
                                  profile["settings_mode"], profile["session_expected_peak_memory_mib"]),
                                 (kind, "f210-standalone", "2.1", "Defaults", memory_mib))
                self.assertEqual(profile["engine"], {
                    "version": "2.1.23",
                    "sha256": "8DC3979B88784C111D51EC942F04345554635A1B93B7BD7CF536A1E7E903DB38",
                })
                self.assertTrue(profile["private_credit_checks"])
                self.assertEqual(profile.get("space_age_library", False), space_age)
                self.assertEqual([(row["name"], row["version"]) for row in profile["mods"]], expected_mods)
                self.assertTrue(all(row["enabled"] is True for row in profile["mods"]))
                self.assertEqual(profile["archive_sha256"], {
                    "mir-fixture-mir5-active-mods-observer_0.1.0.zip":
                        "A15A7D628D66953D2E0C4D4FA288F47CBF9C5678327C7EB3D23ADB5DC78331C0",
                    "more-infinite-research_5.0.21000.zip":
                        "2DDD2A4C967BEF07830218442AE4441BEECD5B9ECE0AC86B09A5F6586BBA80E5",
                    "mir-fixture-mir5-api-alpha_0.1.0.zip":
                        "DB5ED843FA9D85A1ABDC22595E62D315CA1A2191C846208079F85D4D016CE904",
                    "mir-fixture-mir5-api-beta_0.1.0.zip":
                        "690004F145E8B0DD52B4030BD8B27F7B581495EEFAAC5CB3A2F30A23FCA08951",
                })
                self.assertNotIn("mir-fixture-mir5-api-beta-production", {row["name"] for row in profile["mods"]})

    def test_restored_library_preview_pins_its_exact_space_age_package_and_rejects_drift(self):
        profile = json.loads(RESTORATION_PREVIEW_PROFILE.read_text(encoding="utf-8"))
        self.assertEqual((profile["kind"], profile["target"], profile["factorio_line"],
                          profile["settings_mode"], profile["session_expected_peak_memory_mib"]),
                         ("mir5-library-restoration-cfeac3-space-age-standalone-f210-native-selection",
                          "f210-standalone", "2.1", "Defaults", 8192))
        self.assertEqual(profile["engine"], {
            "version": "2.1.23",
            "sha256": "8DC3979B88784C111D51EC942F04345554635A1B93B7BD7CF536A1E7E903DB38",
        })
        self.assertTrue(profile["space_age_library"])
        self.assertTrue(profile["api_client_consumers"])
        self.assertTrue(profile["private_credit_checks"])
        self.assertEqual([(row["name"], row["version"], row["enabled"]) for row in profile["mods"]], [
            ("base", "2.1.23", True),
            ("elevated-rails", "2.1.23", True),
            ("quality", "2.1.23", True),
            ("recycler", "2.1.23", True),
            ("space-age", "2.1.23", True),
            ("mir-fixture-mir5-active-mods-observer", "0.1.0", True),
            ("more-infinite-research", "5.0.21000", True),
            ("mir-fixture-mir5-library-multiplayer", "0.3.0", True),
            ("mir-fixture-mir5-api-alpha", "0.1.0", True),
            ("mir-fixture-mir5-api-beta", "0.1.0", True),
        ])
        self.assertEqual(profile["archive_sha256"], {
            "mir-fixture-mir5-active-mods-observer_0.1.0.zip":
                "A15A7D628D66953D2E0C4D4FA288F47CBF9C5678327C7EB3D23ADB5DC78331C0",
            "more-infinite-research_5.0.21000.zip":
                "1EF57E3ACD05BE9B1097AC3744C913933A7784FE6513F12C2771B0096CDB2029",
            "mir-fixture-mir5-api-alpha_0.1.0.zip":
                "DB5ED843FA9D85A1ABDC22595E62D315CA1A2191C846208079F85D4D016CE904",
            "mir-fixture-mir5-api-beta_0.1.0.zip":
                "0E48351A5D515506B133ED16FE265119D72EB781FA2A4473D1771C451C3EB633",
        })
        self.assertIn("restored Library and read-only responsive table layout", profile["scope"])
        self.assertIn("cfeac3e8a6583576f6d0165a9f5cf6a9087b441e", profile["scope"])
        self.assertIn("does not replace or qualify the published beta", profile["scope"])

        script = r'''
          $ErrorActionPreference='Stop';Set-StrictMode -Version Latest
          function Assert-Session([bool]$Condition,[string]$Message){if(-not $Condition){throw $Message}}
          $tokens=$null;$errors=$null
          $ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_WRAPPER,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw $errors[0].Message}
          $node=@($ast.FindAll({param($candidate)
            $candidate -is [Management.Automation.Language.FunctionDefinitionAst] -and $candidate.Name -ceq 'Assert-MultiplayerFixtureSelection'
          },$true))
          if($node.Count-ne1){throw 'selection function is absent or ambiguous'}
          Invoke-Expression $node[0].Extent.Text
          $profile=Get-Content -LiteralPath $env:MIR_TEST_RESTORATION_PROFILE -Raw|ConvertFrom-Json -AsHashtable
          $mir='1EF57E3ACD05BE9B1097AC3744C913933A7784FE6513F12C2771B0096CDB2029'
          $engine='8DC3979B88784C111D51EC942F04345554635A1B93B7BD7CF536A1E7E903DB38'
          $target=Assert-MultiplayerFixtureSelection -Selection $profile -EngineSha256 $engine -FixtureCase 'library-multiplayer' -ExpectedMIRArchiveSha256 $mir -SessionExpectedPeakMemoryMiB 8192
          if($target.kind-cne'mir5-library-restoration-cfeac3-space-age-standalone-f210-native-selection' -or
             $target.mir_archive_sha256-cne$mir -or -not$target.space_age_library -or -not$target.private_credit_checks -or -not$target.api_client_consumers){
            throw 'restored Library preview target differs'
          }
          function Assert-Rejected([string]$Name,[scriptblock]$Mutate,[string]$Expected=$mir,[int]$Budget=8192){
            $bad=$profile|ConvertTo-Json -Depth 16|ConvertFrom-Json -AsHashtable
            &$Mutate $bad
            try{$null=Assert-MultiplayerFixtureSelection -Selection $bad -EngineSha256 $engine -FixtureCase 'library-multiplayer' -ExpectedMIRArchiveSha256 $Expected -SessionExpectedPeakMemoryMiB $Budget}catch{return}
            throw "restored Library preview admitted drift: $Name"
          }
          Assert-Rejected 'wrong candidate package' {param($s)$s.archive_sha256['more-infinite-research_5.0.21000.zip']='A'*64}
          Assert-Rejected 'wrong beta consumer archive' {param($s)$s.archive_sha256['mir-fixture-mir5-api-beta_0.1.0.zip']='C'*64}
          Assert-Rejected 'wrong expected package' {} ('B'*64)
          Assert-Rejected 'wrong Space Age closure' {param($s)$s.mods=@($s.mods|Where-Object {$_.name-cne'space-age'})}
          Assert-Rejected 'missing private credit mode' {param($s)$s.Remove('private_credit_checks')|Out-Null}
          Assert-Rejected 'wrong session admission' {} $mir 7168
        '''
        result = subprocess.run(
            ["pwsh", "-NoLogo", "-NoProfile", "-Command", script],
            capture_output=True, text=True,
            env=dict(os.environ, MIR_TEST_WRAPPER=str(WRAPPER),
                     MIR_TEST_RESTORATION_PROFILE=str(RESTORATION_PREVIEW_PROFILE)),
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_restored_library_preview_rejects_nested_input_and_output_roots_before_mode_work(self):
        caller = RESTORATION_PREVIEW_CALLER.read_text(encoding="utf-8")
        guard_position = caller.index("Assert-PreviewRootsDisjoint -InputRoot")
        prepare_position = caller.index("if($Mode-ceq'Prepare')")
        self.assertLess(guard_position, prepare_position)
        self.assertLess(guard_position, caller.index("Start-MIRNativeArchiveLease -LibraryDirectory"))
        self.assertIn("runner_invoked=$false;native_execution_succeeded=$false", caller)
        self.assertLess(caller.index("$result.runner_invoked=$true"), caller.index("$runnerResult=& $runner"))
        self.assertLess(caller.index("$runnerResult=& $runner"), caller.index("$result.native_execution_succeeded=$true"))
        script = r'''
          $ErrorActionPreference='Stop';Set-StrictMode -Version Latest
          $tokens=$null;$errors=$null
          $ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_PREVIEW_CALLER,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw $errors[0].Message}
          $node=@($ast.FindAll({param($candidate)
            $candidate -is [Management.Automation.Language.FunctionDefinitionAst] -and $candidate.Name -ceq 'Assert-PreviewRootsDisjoint'
          },$true))
          $pathNode=@($ast.FindAll({param($candidate)
            $candidate -is [Management.Automation.Language.FunctionDefinitionAst] -and $candidate.Name -ceq 'Assert-PreviewBuildPath'
          },$true))
          if($node.Count-ne1-or$pathNode.Count-ne1){throw 'preview path guards are absent or ambiguous'}
          Invoke-Expression $node[0].Extent.Text
          $root=$env:MIR_TEST_WORK;$repo=$root
          foreach($path in @((Join-Path $repo 'build/qualification'),(Join-Path $repo 'build/tmp'),(Join-Path $repo 'build/p'))){[IO.Directory]::CreateDirectory($path)|Out-Null}
          $script:libraryChecks=[Collections.Generic.List[string]]::new();$script:reparseTarget=''
          function Assert-MIRLibraryPath([string]$Path){$full=[IO.Path]::GetFullPath($Path);$script:libraryChecks.Add($full);if($full-ceq$script:reparseTarget){throw '[test-reparse-target]'};$item=Get-Item -LiteralPath $full -Force;while($null-ne$item){if($item.Attributes-band[IO.FileAttributes]::ReparsePoint){throw 'unexpected reparse path'};$item=if($item -is [IO.DirectoryInfo]){$item.Parent}else{$item.Directory}}}
          Invoke-Expression $pathNode[0].Extent.Text
          $packet=Join-Path $root 'packet';$native=Join-Path $packet 'native';$parent=Join-Path $root 'parent';$child=Join-Path $parent 'child'
          function Assert-OverlapRejected([string]$InputRoot,[string]$OutputRoot){
            $rejected=$false;try{Assert-PreviewRootsDisjoint -InputRoot $InputRoot -OutputRoot $OutputRoot}catch{$rejected=$_.Exception.Message -like '*must be separate, non-nested directories*'}
            if(-not$rejected){throw "overlapping roots were admitted: $InputRoot | $OutputRoot"}
            if((Test-Path -LiteralPath $InputRoot)-or(Test-Path -LiteralPath $OutputRoot)){throw 'path guard created an input or output root'}
          }
          Assert-OverlapRejected $packet $native
          Assert-OverlapRejected $child $parent
          Assert-PreviewRootsDisjoint -InputRoot (Join-Path $root 'input') -OutputRoot (Join-Path $root 'output')
          $nonce=[guid]::NewGuid().ToString('N')
          $input=Assert-PreviewBuildPath -Path (Join-Path $repo ('build/qualification/'+$nonce+'-input')) -Context 'InputRoot'
          $tmpOutput=Assert-PreviewBuildPath -Path (Join-Path $repo ('build/tmp/'+$nonce+'-output')) -Context 'OutputRoot'
          $pOutput=Assert-PreviewBuildPath -Path (Join-Path $repo ('build/p/'+$nonce+'-output')) -Context 'OutputRoot'
          foreach($bad in @(
            [pscustomobject]@{path=(Join-Path $repo ('build/tmp/'+$nonce+'-input'));context='InputRoot'},
            [pscustomobject]@{path=(Join-Path $repo ('build/qualification/'+$nonce+'-output'));context='OutputRoot'}
          )){$rejected=$false;try{Assert-PreviewBuildPath -Path $bad.path -Context $bad.context|Out-Null}catch{$rejected=$true};if(-not$rejected){throw "preview path policy admitted $($bad.context): $($bad.path)"}}
          $reparseTarget=Join-Path $repo ('build/qualification/'+$nonce+'-existing-input');[IO.Directory]::CreateDirectory($reparseTarget)|Out-Null;$script:reparseTarget=[IO.Path]::GetFullPath($reparseTarget);$script:libraryChecks.Clear()
          $reparseRejected=$false;try{Assert-PreviewBuildPath -Path $reparseTarget -Context 'InputRoot'|Out-Null}catch{$reparseRejected=$_.Exception.Message -ceq'[test-reparse-target]'}
          if(-not$reparseRejected-or-not($script:libraryChecks-contains$script:reparseTarget)){throw 'existing input-root target was not inspected for reparse state'}
          if((Test-Path -LiteralPath $input)-or(Test-Path -LiteralPath $tmpOutput)-or(Test-Path -LiteralPath $pOutput)){throw 'preview path policy created a directory'}
        '''
        with tempfile.TemporaryDirectory(prefix="mir5-preview-roots-") as work:
            result = subprocess.run(
                ["pwsh", "-NoLogo", "-NoProfile", "-Command", script],
                capture_output=True, text=True,
                env=dict(os.environ, MIR_TEST_PREVIEW_CALLER=str(RESTORATION_PREVIEW_CALLER), MIR_TEST_WORK=work),
                check=False,
            )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_f200_private_profile_and_prelaunch_guards_require_exact_six_mod_inputs(self):
        selection = json.loads(F200_PRIVATE_CREDITS_PROFILE.read_text(encoding='utf-8'))
        info = json.loads(F200_PRIVATE_CREDITS_INFO.read_text(encoding='utf-8'))
        self.assertEqual((info['name'], info['version'], info['factorio_version']),
                         ('mir-fixture-mir5-library-multiplayer', '0.3.0', '2.0'))
        self.assertEqual(info['dependencies'], ['base >= 2.0.77', 'more-infinite-research = 5.0.20000'])
        self.assertEqual({r['name'] for r in selection['mods']}, {
            'base', 'more-infinite-research', 'mir-fixture-mir5-active-mods-observer',
            'mir-fixture-mir5-library-multiplayer', 'mir-fixture-mir5-api-alpha', 'mir-fixture-mir5-api-beta',
        })
        self.assertEqual(selection['archive_sha256']['more-infinite-research_5.0.20000.zip'],
                         '1D45A54DB6F911F665A019897518E46D6614AE7E56903B067F93E116DFC2554F')
        script = r'''
          $ErrorActionPreference='Stop';Set-StrictMode -Version Latest
          $tokens=$null;$errors=$null
          $ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_WRAPPER,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw 'wrapper parse failed'}
          $found=@($ast.FindAll({param($n)$n-is[Management.Automation.Language.FunctionDefinitionAst]-and$n.Name-ceq'Assert-MultiplayerFixtureSelection'},$true))
          if($found.Count-ne1){throw 'selection guard missing'}
          function Assert-Session([bool]$Condition,[string]$Message){if(-not$Condition){throw $Message}}
          Invoke-Expression $found[0].Extent.Text
          $original=Get-Content -LiteralPath $env:MIR_TEST_PROFILE -Raw|ConvertFrom-Json -AsHashtable
          $engine='D3BCFCA4DBEE407D472013B745CE2445D34AF6F021AACC5753EE0DAC54B56B0B'
          $mir='1D45A54DB6F911F665A019897518E46D6614AE7E56903B067F93E116DFC2554F'
          $accepted=Assert-MultiplayerFixtureSelection $original $engine 'library-multiplayer' $mir 7168
          if($accepted.base-cne'2.0.77'-or-not$accepted.private_credit_checks-or-not$accepted.api_client_consumers){throw 'valid fixed F200 private selection rejected'}
          foreach($opponent in @('wrong-engine','wrong-player','wrong-case','wrong-budget','no-private','missing-beta','extra-mod','wrong-api-archive','wrong-mir-version')){
            $selection=$original|ConvertTo-Json -Depth 20|ConvertFrom-Json -AsHashtable
            $actualEngine=$engine;$actualMir=$mir;$case='library-multiplayer';$budget=7168
            switch($opponent){
              'wrong-engine'{$actualEngine='A'*64}
              'wrong-player'{$actualMir='B'*64}
              'wrong-case'{$case='library-paired-browser'}
              'wrong-budget'{$budget=8192}
              'no-private'{$selection.private_credit_checks=$false}
              'missing-beta'{$selection.mods=@($selection.mods|Where-Object name -CNE 'mir-fixture-mir5-api-beta')}
              'extra-mod'{$selection.mods+=@{name='foreign-extra';version='1.0.0';enabled=$true}}
              'wrong-api-archive'{$selection.archive_sha256['mir-fixture-mir5-api-alpha_0.1.0.zip']='C'*64}
              'wrong-mir-version'{($selection.mods|Where-Object name -CEQ 'more-infinite-research').version='5.0.21000'}
            }
            $caught=$false
            try{Assert-MultiplayerFixtureSelection $selection $actualEngine $case $actualMir $budget|Out-Null}catch{$caught=$true}
            if(-not$caught){throw "invalid F200 private input admitted:$opponent"}
          }
          $session=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_SESSION,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw 'session parse failed'}
          $guard=@($session.EndBlock.Statements|Where-Object {$_.Extent.Text.EndsWith("'API client consumer target differs'",[StringComparison]::Ordinal)})
          if($guard.Count-ne1){throw 'API target guard missing'}
          $check=[scriptblock]::Create($guard[0].Extent.Text)
          $apiClientConsumers=$true;$libraryWitnessTarget=[pscustomobject]@{base='2.0.77';mir='5.0.20000'}
          $spec=@{private_credit_checks=$true};&$check
          foreach($spec in @(@{},@{private_credit_checks=$false})){
            $caught=$false;try{&$check}catch{$caught=$true};if(-not$caught){throw 'ordinary F200 API-only mode admitted'}
          }
        '''
        completed = subprocess.run(['pwsh', '-NoProfile', '-NonInteractive', '-Command', script],
                                   capture_output=True, text=True, check=False,
                                   env=dict(os.environ, MIR_TEST_WRAPPER=str(WRAPPER), MIR_TEST_SESSION=str(SESSION),
                                            MIR_TEST_PROFILE=str(F200_PRIVATE_CREDITS_PROFILE)))
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)

    def test_multiplayer_wrapper_admits_only_the_exact_standalone_api_client_profile(self):
        script = r'''
          $ErrorActionPreference='Stop'; Set-StrictMode -Version Latest
          $tokens=$null;$errors=$null
          $ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_WRAPPER,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw $errors[0].Message}
          function Assert-Session([bool]$Condition,[string]$Message){if(-not $Condition){throw $Message}}
          $node=@($ast.FindAll({param($candidate)
            $candidate -is [Management.Automation.Language.FunctionDefinitionAst] -and $candidate.Name -ceq 'Assert-MultiplayerFixtureSelection'
          },$true))
          if($node.Count-ne1){throw 'selection function is absent or ambiguous'}
          Invoke-Expression $node[0].Extent.Text
          function Read-Profile {Get-Content -LiteralPath $env:MIR_TEST_STANDALONE_API_CLIENT_PROFILE -Raw|ConvertFrom-Json -AsHashtable}
          $engine='8DC3979B88784C111D51EC942F04345554635A1B93B7BD7CF536A1E7E903DB38'
          $selected=Assert-MultiplayerFixtureSelection -Selection (Read-Profile) -EngineSha256 $engine -FixtureCase 'library-multiplayer'
          if($selected.kind-cne'mir5-library-api-consumers-standalone-f210-native-selection'-or$selected.standalone_f210-ne$true-or$selected.api_client_consumers-ne$true){throw 'standalone API client target differs'}
          function Assert-Rejected([string]$Name,[scriptblock]$Mutate,[string]$Engine=$engine){
            $selection=Read-Profile;&$Mutate $selection
            try{$null=Assert-MultiplayerFixtureSelection -Selection $selection -EngineSha256 $Engine -FixtureCase 'library-multiplayer'}catch{return}
            throw "standalone API client profile accepted opponent: $Name"
          }
          Assert-Rejected 'wrong engine' {param($s)$s['engine']['sha256']='A'*64}
          Assert-Rejected 'engine argument differs' {} ('A'*64)
          Assert-Rejected 'alpha missing' {param($s)$s['mods']=@($s['mods']|Where-Object {$_.name-cne'mir-fixture-mir5-api-alpha'})}
          Assert-Rejected 'beta missing' {param($s)$s['mods']=@($s['mods']|Where-Object {$_.name-cne'mir-fixture-mir5-api-beta'})}
          Assert-Rejected 'unexpected beta production' {param($s)$s['mods']=@($s['mods'])+@([ordered]@{name='mir-fixture-mir5-api-beta-production';version='0.1.0';enabled=$true})}
          Assert-Rejected 'wrong current MIR archive' {param($s)$s['archive_sha256']['more-infinite-research_5.0.21000.zip']='A'*64}
          Assert-Rejected 'wrong standalone observer projection' {param($s)$s['archive_sha256']['mir-fixture-mir5-active-mods-observer_0.1.0.zip']='A'*64}
          Assert-Rejected 'wrong alpha consumer archive' {param($s)$s['archive_sha256']['mir-fixture-mir5-api-alpha_0.1.0.zip']='A'*64}
          Assert-Rejected 'wrong beta consumer archive' {param($s)$s['archive_sha256']['mir-fixture-mir5-api-beta_0.1.0.zip']='A'*64}
        '''
        result = subprocess.run(
            ["pwsh", "-NoLogo", "-NoProfile", "-Command", script],
            capture_output=True, text=True,
            env=dict(os.environ, MIR_TEST_WRAPPER=str(WRAPPER),
                     MIR_TEST_STANDALONE_API_CLIENT_PROFILE=str(STANDALONE_F210_API_CONSUMERS_PROFILE)),
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_multiplayer_wrapper_admits_only_the_exact_current_standalone_api_client_profile_before_admission(self):
        script = r'''
          $ErrorActionPreference='Stop'; Set-StrictMode -Version Latest
          $tokens=$null;$errors=$null
          $ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_WRAPPER,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw $errors[0].Message}
          function Assert-Session([bool]$Condition,[string]$Message){if(-not$Condition){throw $Message}}
          $node=@($ast.FindAll({param($candidate)
            $candidate -is [Management.Automation.Language.FunctionDefinitionAst] -and $candidate.Name -ceq 'Assert-MultiplayerFixtureSelection'
          },$true))
          if($node.Count-ne1){throw 'selection function is absent or ambiguous'}
          Invoke-Expression $node[0].Extent.Text
          function Read-Profile {Get-Content -LiteralPath $env:MIR_TEST_CURRENT_STANDALONE_API_CLIENT_PROFILE -Raw|ConvertFrom-Json -AsHashtable}
          $engine='8DC3979B88784C111D51EC942F04345554635A1B93B7BD7CF536A1E7E903DB38'
          $current='A8D0A4590154F3106E59BDB269F1AEB3ED8CC523F18F00ED7D76DC89059F5B8D'
          $old='2ABAF369E020D8AD18A0C04940A8811BECFA5E63E5B479C668E2D3A3123D032B'
          $selected=Assert-MultiplayerFixtureSelection -Selection (Read-Profile) -EngineSha256 $engine -FixtureCase 'library-multiplayer' -ExpectedMIRArchiveSha256 $current -SessionExpectedPeakMemoryMiB 7168
          if($selected.kind-cne'mir5-library-api-consumers-current-standalone-f210-native-selection'-or$selected.standalone_f210-ne$true-or$selected.api_client_consumers-ne$true){throw 'current standalone API client target differs'}
          function Assert-Rejected([string]$Name,[scriptblock]$Mutate,[string]$Expected=$current,[int]$Peak=7168){
            $selection=Read-Profile;&$Mutate $selection
            try{$null=Assert-MultiplayerFixtureSelection -Selection $selection -EngineSha256 $engine -FixtureCase 'library-multiplayer' -ExpectedMIRArchiveSha256 $Expected -SessionExpectedPeakMemoryMiB $Peak}catch{return}
            throw "current standalone API client profile accepted opponent: $Name"
          }
          Assert-Rejected 'old MIR archive argument' {} $old
          Assert-Rejected 'old MIR archive profile binding' {param($s)$s['archive_sha256']['more-infinite-research_5.0.21000.zip']=$old}
          Assert-Rejected 'wrong session admission' {} $current 8192
          Assert-Rejected 'alpha missing' {param($s)$s['mods']=@($s['mods']|Where-Object {$_.name-cne'mir-fixture-mir5-api-alpha'})}
          Assert-Rejected 'unexpected Space Age closure' {param($s)$s['mods']=@($s['mods'])+@([ordered]@{name='space-age';version='2.1.23';enabled=$true})}
          Assert-Rejected 'wrong beta consumer archive' {param($s)$s['archive_sha256']['mir-fixture-mir5-api-beta_0.1.0.zip']='A'*64}
        '''
        result = subprocess.run(
            ["pwsh", "-NoLogo", "-NoProfile", "-Command", script],
            capture_output=True, text=True,
            env=dict(os.environ, MIR_TEST_WRAPPER=str(WRAPPER),
                     MIR_TEST_CURRENT_STANDALONE_API_CLIENT_PROFILE=str(CURRENT_STANDALONE_F210_API_CONSUMERS_PROFILE)),
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_paired_shutdown_waits_for_both_client_completions_after_the_host(self):
        source = SESSION.read_text(encoding='utf-8')
        host_done = source.index("$completed = Wait-For 'paired Browser completed marker'")
        wait = source.index('Wait-PairedBrowserClientCompletion $activeClients $pairedArm', host_done)
        stop = source.index('Stop-Record $client', wait)
        self.assertLess(host_done, wait)
        self.assertLess(wait, stop)
        self.assertIn('closed paired Browser client transcript lacks completion', source[stop:])
        script = r'''
          $ErrorActionPreference='Stop';Set-StrictMode -Version Latest
          function Assert-Session([bool]$Condition,[string]$Message){if(-not$Condition){throw $Message}}
          $tokens=$null;$errors=$null
          $ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_SESSION,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw $errors[0].Message}
          foreach($name in @('Test-LibraryInteger','Assert-PairedBrowserInteger','Assert-PairedBrowserBoolean','Get-PairedBrowserStageMarker','Wait-PairedBrowserClientCompletion','Start-Clients')) {
            $nodes=@($ast.FindAll({param($n)$n-is[Management.Automation.Language.FunctionDefinitionAst]-and$n.Name-ceq$name},$true))
            if($nodes.Count-ne1){throw "missing or ambiguous function:$name"}
            Invoke-Expression $nodes[0].Extent.Text
          }
          function Read-LogText([string]$Path){[IO.File]::ReadAllText($Path)}
          $complete=[ordered]@{schema=1;case='library-paired-browser';stage='completed';status='passed';arm='published';requested_family='all';native_family_verified=$false;join_events=4;action_call_count=2;screenshot_calls=12;native_snapshot_unchanged=$true;profiler_observation_only=$true;performance_acceptance=$false}
          $line=' 62.000 Script @fixture.lua: [MIR5_LIBRARY_PAIRED_BROWSER] '+($complete|ConvertTo-Json -Compress)+"`n"
          # A completed host with two peers still at post-refresh-start must
          # not suffice. Each peer supplies its own completion on poll three.
          $hostCompleted=$line
          $clients=@(foreach($name in @('en','de')){
            $folder=Join-Path $env:MIR_TEST_CLIENT_ROOT $name
            [IO.Directory]::CreateDirectory($folder)|Out-Null
            [IO.File]::WriteAllText((Join-Path $folder 'factorio-current.log'),'post-refresh-start')
            [pscustomobject]@{name=('MIR5'+$name);locale=$name;write_data=$folder;config='unused.ini';port=1}
          })
          $serverWriteData=$env:MIR_TEST_CLIENT_ROOT
          [IO.File]::WriteAllText((Join-Path $serverWriteData 'factorio-current.log'),'host-completed')
          $library='unused';$serverPort=1;$clientGraphics=@();$apiClientConsumers=$false
          $fixtureCase='library-paired-browser';$markerPrefix='MIR5_LIBRARY_PAIRED_BROWSER'
          function Start-Native([string]$Name,[string[]]$Arguments){[pscustomobject]@{name=$Name}}
          $polls=@{}
          function Wait-For([string]$Description,[scriptblock]$Predicate) {
            if($Description.StartsWith('native join of ')){return $true}
            $peer=@($actors|Where-Object {$Description-ceq("paired Browser "+$_.name+" completed marker")})
            if($peer.Count-ne1){throw 'completion target differs'}
            for($i=1;$i-le3;$i++) {
              $polls[$peer[0].name]=$i
              $value=&$Predicate $null
              if($null-ne$value){return $value}
              if($i-eq2){[IO.File]::WriteAllText($peer[0].native_log_path,$line)}
            }
            throw 'peer completion was not observed'
          }
          $actors=@(Start-Clients 'restart')
          if($actors.Count-ne2-or$actors[0].native_log_path-cne(Join-Path $clients[0].write_data 'factorio-current.log')){throw 'launched record lost its own native-log binding'}
          Wait-PairedBrowserClientCompletion $actors 'published'
          if($polls.Count-ne2-or$polls['client-restart-en']-ne3-or$polls['client-restart-de']-ne3){throw 'a peer was completed from host or another peer state'}
          # The new wait retains the existing marker's strict ownership oracle.
          foreach($mode in @('wrong-joins','wrong-arm','duplicate')) {
            $bad=$complete|ConvertTo-Json|ConvertFrom-Json -AsHashtable
            if($mode-ceq'wrong-joins'){$bad.join_events=3}
            if($mode-ceq'wrong-arm'){$bad.arm='mir5'}
            $badLine='[MIR5_LIBRARY_PAIRED_BROWSER] '+($bad|ConvertTo-Json -Compress)+"`n"
            if($mode-ceq'duplicate'){$badLine+=$badLine}
            [IO.File]::WriteAllText($actors[0].native_log_path,$badLine)
            $caught=$false
            try{Wait-PairedBrowserClientCompletion $actors 'published'}catch{
              $caught=$_.Exception.Message-cmatch 'join_events differs|arm differs|marker is duplicated'
            }
            if(-not$caught){throw "invalid peer completion was admitted:$mode"}
          }
        '''
        with tempfile.TemporaryDirectory(prefix='mir-peer-completion-', dir=ROOT/'build/tmp') as work:
            self.assertTrue(Path(work).resolve().is_relative_to((ROOT/'build/tmp').resolve()))
            result = subprocess.run(
                ['pwsh','-NoLogo','-NoProfile','-NonInteractive','-Command',script], cwd=ROOT,
                env={**os.environ,'MIR_TEST_SESSION':str(SESSION),'MIR_TEST_CLIENT_ROOT':work},
                capture_output=True,text=True,check=False,
            )
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)

    def test_paired_wrapper_admits_exact_retained_comparison_players_and_refuses_changed_inputs(self):
        script = r'''
          $ErrorActionPreference='Stop'; Set-StrictMode -Version Latest
          $tokens=$null;$errors=$null
          $ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_WRAPPER,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw $errors[0].Message}
          function Assert-Session([bool]$Condition,[string]$Message){if(-not$Condition){throw $Message}}
          $node=@($ast.FindAll({param($n)$n-is[Management.Automation.Language.FunctionDefinitionAst]-and$n.Name-ceq'Assert-MultiplayerFixtureSelection'},$true))
          if($node.Count-ne1){throw 'selection function differs'}
          Invoke-Expression $node[0].Extent.Text
          function Profile($version,$hash) {
            $profile=Get-Content -LiteralPath $env:MIR_TEST_PAIRED_PROFILE -Raw|ConvertFrom-Json -AsHashtable
            $profile.mods[2].version=$version
            $profile.archive_sha256.Remove('more-infinite-research_5.0.20005.zip')
            $profile.archive_sha256["more-infinite-research_$version.zip"]=$hash
            return $profile
          }
          $engine='D3BCFCA4DBEE407D472013B745CE2445D34AF6F021AACC5753EE0DAC54B56B0B'
          $earlier523='C5B3F559241E32F829D0BF71E104FB210E76984132EA9BB3D53F9A3E31C08AFE'
          $frozen523='2B665729B43EB64C43357BFE6A462B83A41584F00EBE147ED030BEF0890FAD5F'
          $promotion523='72F07C0C6B6BFF2D009ECABE3A25FAB0C61BF559D31D308B98C75D37BED7BEB2'
          $prerequisite523='43A3A6B12E267DBCEA76228376DC45A3CEE14F818840629BE88D7A9C6692BBC0'
          $published524='F482F073D3A5CFAFE715353291B1CD909DC64FA24300F6D63641A42F755CF535'
          $frozen533='748D161A56629AD179FDF02E4F8EDAD9A6EEBB947E6A077D594706A31433CE30'
          $players=@(
            @{version='5.0.20033';sha256=$frozen533}
            @{version='5.0.20025';sha256='B941F2E9C084DE3A3C61BE9AC89DDBE25C210E0FBCAE2A9662392D9B6115ECC1'}
            @{version='5.0.20024';sha256=$published524}
            @{version='5.0.20023';sha256=$prerequisite523}
            @{version='5.0.20023';sha256=$earlier523}
            @{version='5.0.20023';sha256=$frozen523}
            @{version='5.0.20023';sha256=$promotion523}
            @{version='5.0.20005';sha256='764CE505DF162C2D95E9218C0B7684AB4811940F8B43698FCE681DEA71AB284D'}
          )
          function Refuse($profile,$actualEngine,$expected) {
            try{Assert-MultiplayerFixtureSelection $profile $actualEngine 'library-paired-browser' $expected 8192 -RepoRoot (Get-Location).Path|Out-Null}catch{return}
            throw 'changed retained comparison input was admitted'
          }
          foreach($entry in $players) {
            $version=$entry.version;$mir=$entry.sha256
            $target=Assert-MultiplayerFixtureSelection (Profile $version $mir) $engine 'library-paired-browser' $mir 8192 -RepoRoot (Get-Location).Path
            if($target.mir-cne$version-or$target.paired_arm-cne'mir5'-or$target.mir_archive_sha256-cne$mir){throw 'exact MIR 5 comparison arm was not selected'}
            $bad=Profile $version $mir;$bad.mods[2].version='5.0.20099';Refuse $bad $engine $mir
            Refuse (Profile $version ('0'*64)) $engine $mir
            Refuse (Profile $version $mir) ('0'*64) $mir
            Refuse (Profile $version $mir) $engine ('0'*64)
            $bad=Profile $version $mir;$bad.mods[4].name='mir-fixture-mir5-library-paired-browser-arm-published';Refuse $bad $engine $mir
            $bad=Profile $version $mir;$bad.mods[0].version='2.1.23';Refuse $bad $engine $mir
          }
          Refuse (Profile '5.0.20023' $earlier523) $engine $frozen523
          Refuse (Profile '5.0.20023' $frozen523) $engine $earlier523
          Refuse (Profile '5.0.20023' $promotion523) $engine $frozen523
          Refuse (Profile '5.0.20023' $prerequisite523) $engine $promotion523
          Refuse (Profile '5.0.20024' $frozen523) $engine $frozen523
          $held525='3F0285DBA21D5DD9BC2241270F2ECC1DA39E5D2A975C723E60E258B3E10A7F1E'
          Refuse (Profile '5.0.20025' $held525) $engine $held525

          $linuxEngine='09D06EE8543BE7363DD7B061A943D377121D7941E6D3552F32E341D13AFD80A3'
          $published=Get-Content -LiteralPath 'tests/profiles/library-paired-browser-published-f200-2077.json' -Raw|ConvertFrom-Json -AsHashtable
          $current=Profile '5.0.20025' '3383B2D7D51A5DDF53022341CC6EDFA702716B3CC08A805027861E47039A64E7'
          $development=Profile '5.0.20025' '90AF4803D4D7A693CFE92840C282C0815D104DA6ADB30548AA0B6FBDEE07101D'
          $frozen=Profile '5.0.20033' $frozen533
          foreach($row in @(@{profile=$published;arm='published'},@{profile=$current;arm='mir5'},@{profile=$development;arm='mir5'},@{profile=$frozen;arm='mir5'})){
            $profile=$row.profile
            $version=$profile.mods[2].version
            $hash=$profile.archive_sha256["more-infinite-research_$version.zip"]
            $profile.engine.sha256=$linuxEngine
            Refuse $profile $linuxEngine $hash
            $profile.kind='mir5-library-paired-browser-linux-f200-native-selection'
            $bound=Assert-MultiplayerFixtureSelection $profile $linuxEngine 'library-paired-browser' $hash 8192 -RepoRoot (Get-Location).Path
            if(-not$bound.linux_private_displays-or$bound.paired_arm-cne$row.arm-or$bound.mir_archive_sha256-cne$hash){throw 'exact Linux paired arm differs'}
            Refuse $profile $engine $hash
            Refuse $profile $linuxEngine ('0'*64)
          }
        '''
        result = subprocess.run(
            ['pwsh', '-NoLogo', '-NoProfile', '-NonInteractive', '-Command', script],
            cwd=ROOT, env={**os.environ, 'MIR_TEST_WRAPPER':str(WRAPPER),
                           'MIR_TEST_PAIRED_PROFILE':str(ROOT/'tests/profiles/library-retained-current505-f200-2077.json')},
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_paired_browser_boots_the_bound_arms_and_refuses_another_version(self):
        paired = ROOT / "tests/fixtures/library-paired-browser"
        selector = "mir-fixture-mir5-library-paired-browser-arm-mir5"
        for patch in (23, 24, 25):
            info = json.loads((paired / f"arm-mir5/info-5{patch}.json").read_text(encoding="utf-8"))
            self.assertEqual(info["name"], selector)
            self.assertIn(f"more-infinite-research = 5.0.200{patch}", info["dependencies"])
        boot = self.lua.eval(r'''
          function(path, pins_path, mir_version, selector)
            local initialize, ready
            defines = {events = {on_player_joined_game = 1, on_tick = 2}}
            settings = {startup = { ["mir5-library-paired-browser-arm"] = {value = "mir5"} }}
            storage = {}
            game = {surfaces = {{map_gen_settings = {seed = 424242}}}}
            helpers = {table_to_json = function(marker) ready = marker return "{}" end}
            log = function() end
            script = {
              active_mods = {
                base = "2.0.77", ["more-infinite-research"] = mir_version,
                ["mir-fixture-mir5-library-paired-browser"] = "0.1.0",
                ["mir-fixture-mir5-active-mods-observer"] = "0.1.0", [selector] = "0.1.0"
              },
              on_init = function(handler) initialize = handler end,
              on_load = function() end, on_event = function() end
            }
            local imports = setmetatable({require = function(name)
              assert(name == "candidate-archives")
              return assert(loadfile(pins_path, "t", {}))()
            end}, {__index = _G})
            assert(loadfile(path, "t", imports))()
            local ok, err = pcall(initialize)
            return ok, err, ready and ready.arm
          end
        ''')
        path = (paired / "control.lua").as_posix()
        pins = (paired / "candidate-archives.lua").as_posix()
        for version in ("5.0.20033", "5.0.20026", "5.0.20025", "5.0.20024", "5.0.20023", "5.0.20005", "5.0.20000"):
            with self.subTest(version=version):
                self.assertEqual(boot(path, pins, version, selector), (True, None, "mir5"))
        ok, diagnostic, arm = boot(path, pins, "5.0.21026", selector)
        self.assertFalse(ok)
        self.assertIn("active-mod closure differs at more-infinite-research", diagnostic)
        self.assertIsNone(arm)
        ok, diagnostic, arm = boot(path, pins, "5.0.20023", "mir-fixture-mir5-library-paired-browser-arm-published")
        self.assertFalse(ok)
        self.assertIn("fixture active-mod closure differs", diagnostic)
        self.assertIsNone(arm)

    def test_paired_browser_reads_the_authored_filter_grid_and_results_pane(self):
        observe = self.lua.eval(r'''
          function(path)
            local file = assert(io.open(path, "r"))
            local text = file:read("*a")
            file:close()
            local boundary = assert(text:find("\nlocal function open(", 1, true))
            local chunk = assert(load(text:sub(1, boundary - 1)
              .. "\nreturn function(player, view) assert_shape(player, ARMS.mir5, view) end",
              "@paired-shape", "t", setmetatable({require=function() return {} end}, {__index=_G})))
            return chunk()
          end
        ''')((ROOT / "tests/fixtures/library-paired-browser/control.lua").as_posix())
        run = self.lua.eval(r'''
          function(observe, scope, owner)
            local query = {valid=true,type="textfield",text="gears"}
            local family = {valid=true,type="drop-down",items={{scope}},selected_index=1}
            local results = {valid=true,type="list-box",items={"gears"},selected_index=1,style={minimal_width=280}}
            local detail = {valid=true,type="scroll-pane",style={minimal_width=340}}
            local content = {valid=true,type="table",column_count=2,style={maximal_width=660},
              mir_library_list_pane={valid=true,type="flow",get_mod=function() return owner end,mir_library_results=results},
              mir_library_detail=detail}
            local filters = {valid=true,mir_library_query=query,
              mir_library_filter_grid={valid=true,mir_library_family_field={valid=true,mir_library_family=family}}}
            local page = {valid=true,type="scroll-pane",mir_library_filters=filters,mir_library_research_content=content}
            local root = {valid=true,type="frame",visible=true,
              mir_library_tabs={valid=true,type="tabbed-pane",mir_library_research_page=page}}
            return pcall(observe, {gui={screen={mir_research_browser=root}}}, {query="gears"})
          end
        ''')
        self.assertTrue(run(observe, "mir-browser.scope-all", "more-infinite-research"))
        ok, detail = run(observe, "mir-browser.scope-mir", "more-infinite-research")
        self.assertFalse(ok)
        self.assertIn("scope differs", detail)
        ok, detail = run(observe, "mir-browser.scope-all", "other")
        self.assertFalse(ok)
        self.assertIn("pane is malformed or foreign", detail)

    def test_multiplayer_wrapper_admits_only_the_exact_current_standalone_space_age_api_client_profile_before_admission(self):
        script = r'''
          $ErrorActionPreference='Stop'; Set-StrictMode -Version Latest
          $tokens=$null;$errors=$null
          $ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_WRAPPER,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw $errors[0].Message}
          function Assert-Session([bool]$Condition,[string]$Message){if(-not$Condition){throw $Message}}
          $node=@($ast.FindAll({param($candidate)
            $candidate -is [Management.Automation.Language.FunctionDefinitionAst] -and $candidate.Name -ceq 'Assert-MultiplayerFixtureSelection'
          },$true))
          if($node.Count-ne1){throw 'selection function is absent or ambiguous'}
          Invoke-Expression $node[0].Extent.Text
          function Read-Profile {Get-Content -LiteralPath $env:MIR_TEST_CURRENT_STANDALONE_SPACE_AGE_API_CLIENT_PROFILE -Raw|ConvertFrom-Json -AsHashtable}
          $engine='8DC3979B88784C111D51EC942F04345554635A1B93B7BD7CF536A1E7E903DB38'
          $current='A8D0A4590154F3106E59BDB269F1AEB3ED8CC523F18F00ED7D76DC89059F5B8D'
          $selected=Assert-MultiplayerFixtureSelection -Selection (Read-Profile) -EngineSha256 $engine -FixtureCase 'library-multiplayer' -ExpectedMIRArchiveSha256 $current -SessionExpectedPeakMemoryMiB 8192
          if($selected.kind-cne'mir5-library-api-consumers-current-space-age-standalone-f210-native-selection'-or$selected.standalone_f210-ne$true-or$selected.api_client_consumers-ne$true-or$selected.space_age_library-ne$true){throw 'current standalone Space Age API client target differs'}
          $graphics=@($ast.FindAll({param($node)
            $node -is [Management.Automation.Language.AssignmentStatementAst] -and $node.Left.Extent.Text-ceq'$clientGraphics'
          },$true))
          if($graphics.Count-ne1){throw 'multiplayer client graphics selection is missing or ambiguous'}
          function Assert-Graphics([string]$Case,[bool]$SpaceAge,[string]$Expected,[string]$Name){
            $FixtureCase=$Case;$spaceAgeLibrary=$SpaceAge;$clientGraphics=$null
            Invoke-Expression $graphics[0].Extent.Text
            if((@($clientGraphics)-join'|')-cne$Expected){throw "client graphics selection differs: $Name"}
          }
          Assert-Graphics 'library-multiplayer' $true '--force-graphics-preset|low|--video-memory-usage|low' 'Space Age Library'
          Assert-Graphics 'library-multiplayer' $false '' 'Base Library'
          Assert-Graphics 'scripted-effects-multiplayer' $false '--force-graphics-preset|low|--video-memory-usage|low' 'existing scripted-effects'
          function Assert-Rejected([string]$Name,[scriptblock]$Mutate,[string]$Expected=$current,[int]$Peak=8192){
            $selection=Read-Profile;&$Mutate $selection
            try{$null=Assert-MultiplayerFixtureSelection -Selection $selection -EngineSha256 $engine -FixtureCase 'library-multiplayer' -ExpectedMIRArchiveSha256 $Expected -SessionExpectedPeakMemoryMiB $Peak}catch{return}
            throw "current standalone Space Age API client profile accepted opponent: $Name"
          }
          Assert-Rejected 'wrong session admission' {} $current 7168
          Assert-Rejected 'space age flag false' {param($s)$s['space_age_library']=$false}
          Assert-Rejected 'Space Age companion missing' {param($s)$s['mods']=@($s['mods']|Where-Object {$_.name-cne'recycler'})}
          Assert-Rejected 'unexpected extra mod' {param($s)$s['mods']=@($s['mods'])+@([ordered]@{name='mir-fixture-mir5-api-beta-production';version='0.1.0';enabled=$true})}
          Assert-Rejected 'alpha missing' {param($s)$s['mods']=@($s['mods']|Where-Object {$_.name-cne'mir-fixture-mir5-api-alpha'})}
          Assert-Rejected 'wrong beta consumer archive' {param($s)$s['archive_sha256']['mir-fixture-mir5-api-beta_0.1.0.zip']='A'*64}
        '''
        result = subprocess.run(
            ["pwsh", "-NoLogo", "-NoProfile", "-Command", script],
            capture_output=True, text=True,
            env=dict(os.environ, MIR_TEST_WRAPPER=str(WRAPPER),
                     MIR_TEST_CURRENT_STANDALONE_SPACE_AGE_API_CLIENT_PROFILE=str(CURRENT_STANDALONE_F210_SPACE_AGE_API_CONSUMERS_PROFILE)),
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_multiplayer_wrapper_admits_only_the_exact_current_private_credit_base_and_space_age_profiles_before_admission(self):
        script = r'''
          $ErrorActionPreference='Stop'; Set-StrictMode -Version Latest
          $tokens=$null;$errors=$null
          $ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_WRAPPER,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw $errors[0].Message}
          function Assert-Session([bool]$Condition,[string]$Message){if(-not$Condition){throw $Message}}
          $node=@($ast.FindAll({param($candidate)
            $candidate -is [Management.Automation.Language.FunctionDefinitionAst] -and $candidate.Name -ceq 'Assert-MultiplayerFixtureSelection'
          },$true))
          if($node.Count-ne1){throw 'selection function is absent or ambiguous'}
          Invoke-Expression $node[0].Extent.Text
          $engine='8DC3979B88784C111D51EC942F04345554635A1B93B7BD7CF536A1E7E903DB38'
          $mir='2DDD2A4C967BEF07830218442AE4441BEECD5B9ECE0AC86B09A5F6586BBA80E5'
          function Read-Profile([string]$Path){Get-Content -LiteralPath $Path -Raw|ConvertFrom-Json -AsHashtable}
          function Assert-Selected([string]$Path,[int]$Peak,[bool]$SpaceAge,[string]$Kind){
            $selected=Assert-MultiplayerFixtureSelection -Selection (Read-Profile $Path) -EngineSha256 $engine -FixtureCase 'library-multiplayer' -ExpectedMIRArchiveSha256 $mir -SessionExpectedPeakMemoryMiB $Peak
            $spaceAgeProperty=$selected.PSObject.Properties['space_age_library']
            $actualSpaceAge=[bool]($null-ne$spaceAgeProperty -and $spaceAgeProperty.Value -eq $true)
            if($selected.kind-cne$Kind-or$selected.private_credit_checks-ne$true-or$selected.api_client_consumers-ne$true-or$actualSpaceAge-ne$SpaceAge){throw "private-credit target differs: $Kind"}
          }
          function Assert-Rejected([string]$Name,[string]$Path,[int]$Peak,[scriptblock]$Mutate,[switch]$Discovery){
            $selection=Read-Profile $Path;&$Mutate $selection
            try{
              if($Discovery){$null=Assert-MultiplayerFixtureSelection -Selection $selection -EngineSha256 $engine -FixtureCase 'library-multiplayer' -ExpectedMIRArchiveSha256 $mir -SessionExpectedPeakMemoryMiB $Peak -StandaloneIdentityDiscovery}
              else{$null=Assert-MultiplayerFixtureSelection -Selection $selection -EngineSha256 $engine -FixtureCase 'library-multiplayer' -ExpectedMIRArchiveSha256 $mir -SessionExpectedPeakMemoryMiB $Peak}
            }catch{return}
            throw "private-credit profile accepted opponent: $Name"
          }
          Assert-Selected $env:MIR_TEST_PRIVATE_CREDIT_BASE_PROFILE 7168 $false 'mir5-library-api-consumers-private-credits-standalone-f210-native-selection'
          Assert-Selected $env:MIR_TEST_PRIVATE_CREDIT_SPACE_AGE_PROFILE 8192 $true 'mir5-library-api-consumers-private-credits-space-age-standalone-f210-native-selection'
          foreach($case in @(
            @{path=$env:MIR_TEST_PRIVATE_CREDIT_BASE_PROFILE;peak=7168;name='base false mode';mutate={param($s)$s['private_credit_checks']=$false}},
            @{path=$env:MIR_TEST_PRIVATE_CREDIT_BASE_PROFILE;peak=7168;name='base missing API';mutate={param($s)$s['mods']=@($s['mods']|Where-Object {$_.name-cne'mir-fixture-mir5-api-alpha'})}},
            @{path=$env:MIR_TEST_PRIVATE_CREDIT_BASE_PROFILE;peak=7168;name='base wrong fixture version';mutate={param($s)foreach($row in $s['mods']){if($row.name-ceq'mir-fixture-mir5-library-multiplayer'){$row.version='0.2.0'}}}},
            @{path=$env:MIR_TEST_PRIVATE_CREDIT_SPACE_AGE_PROFILE;peak=8192;name='SA false mode';mutate={param($s)$s['private_credit_checks']=$false}},
            @{path=$env:MIR_TEST_PRIVATE_CREDIT_SPACE_AGE_PROFILE;peak=8192;name='SA missing API';mutate={param($s)$s['mods']=@($s['mods']|Where-Object {$_.name-cne'mir-fixture-mir5-api-beta'})}},
            @{path=$env:MIR_TEST_PRIVATE_CREDIT_SPACE_AGE_PROFILE;peak=8192;name='SA companion missing';mutate={param($s)$s['mods']=@($s['mods']|Where-Object {$_.name-cne'recycler'})}}
          )){Assert-Rejected $case.name $case.path $case.peak $case.mutate}
          Assert-Rejected 'private-credit discovery mode' $env:MIR_TEST_PRIVATE_CREDIT_BASE_PROFILE 7168 {} -Discovery
        '''
        result = subprocess.run(
            ["pwsh", "-NoLogo", "-NoProfile", "-Command", script],
            capture_output=True, text=True,
            env=dict(os.environ, MIR_TEST_WRAPPER=str(WRAPPER),
                     MIR_TEST_PRIVATE_CREDIT_BASE_PROFILE=str(PRIVATE_CREDITS_BASE_PROFILE),
                     MIR_TEST_PRIVATE_CREDIT_SPACE_AGE_PROFILE=str(PRIVATE_CREDITS_SPACE_AGE_PROFILE)),
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_multiplayer_wrapper_admits_only_the_frozen_complete_api_client_profile(self):
        script = r'''
          $ErrorActionPreference='Stop'; Set-StrictMode -Version Latest
          $tokens=$null;$errors=$null
          $ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_WRAPPER,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw $errors[0].Message}
          function Assert-Session([bool]$Condition,[string]$Message){if(-not $Condition){throw $Message}}
          $node=@($ast.FindAll({param($candidate)
            $candidate -is [Management.Automation.Language.FunctionDefinitionAst] -and $candidate.Name -ceq 'Assert-MultiplayerFixtureSelection'
          },$true))
          if($node.Count-ne1){throw 'selection function is absent or ambiguous'}
          Invoke-Expression $node[0].Extent.Text
          function Read-Profile {Get-Content -LiteralPath $env:MIR_TEST_API_CLIENT_PROFILE -Raw|ConvertFrom-Json -AsHashtable}
          $engine='FE4A1DA30F322A0D0B8AEB3DF7276332222BAAA143E2352569B723E84B2B9060'
          $selected=Assert-MultiplayerFixtureSelection -Selection (Read-Profile) -EngineSha256 $engine -FixtureCase 'library-multiplayer'
          if($selected.kind-cne'mir5-library-api-consumers-f210-native-selection'-or$selected.api_client_consumers-ne$true){throw 'combined API client target differs'}
          function Assert-Rejected([string]$Name,[scriptblock]$Mutate){
            $selection=Read-Profile;&$Mutate $selection
            try{$null=Assert-MultiplayerFixtureSelection -Selection $selection -EngineSha256 $engine -FixtureCase 'library-multiplayer'}catch{return}
            throw "combined API client profile accepted opponent: $Name"
          }
          Assert-Rejected 'alpha missing' {param($s)$s['mods']=@($s['mods']|Where-Object {$_.name-cne'mir-fixture-mir5-api-alpha'})}
          Assert-Rejected 'beta missing' {param($s)$s['mods']=@($s['mods']|Where-Object {$_.name-cne'mir-fixture-mir5-api-beta'})}
          Assert-Rejected 'alpha wrong version' {param($s)@($s['mods']|Where-Object {$_.name-ceq'mir-fixture-mir5-api-alpha'})[0]['version']='0.1.1'}
          Assert-Rejected 'beta production extra' {param($s)$s['mods']=@($s['mods'])+@([ordered]@{name='mir-fixture-mir5-api-beta-production';version='0.1.0';enabled=$true})}
          Assert-Rejected 'wrong frozen MIR archive' {param($s)$s['archive_sha256']['more-infinite-research_5.0.21000.zip']='A'*64}
        '''
        result = subprocess.run(
            ["pwsh", "-NoLogo", "-NoProfile", "-Command", script],
            capture_output=True, text=True,
            env=dict(os.environ, MIR_TEST_WRAPPER=str(WRAPPER),
                     MIR_TEST_API_CLIENT_PROFILE=str(F210_API_CONSUMERS_PROFILE)),
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_multiplayer_wrapper_admits_only_the_exact_case_bound_profiles(self):
        script = r'''
          $tokens=$null;$errors=$null
          $ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_WRAPPER,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw $errors[0].Message}
          function Assert-Session([bool]$Condition,[string]$Message){if(-not $Condition){throw $Message}}
          $node=@($ast.FindAll({param($candidate) $candidate -is [Management.Automation.Language.FunctionDefinitionAst] -and $candidate.Name -ceq 'Assert-MultiplayerFixtureSelection'},$true))
          if($node.Count -ne 1){throw 'selection function is absent or ambiguous'}
          Invoke-Expression $node[0].Extent.Text
          $f200=Get-Content -LiteralPath $env:MIR_TEST_F200_PROFILE -Raw|ConvertFrom-Json -AsHashtable
           $f200Current=Get-Content -LiteralPath $env:MIR_TEST_CURRENT_F200_PROFILE -Raw|ConvertFrom-Json -AsHashtable
          $f210=Get-Content -LiteralPath $env:MIR_TEST_F210_PROFILE -Raw|ConvertFrom-Json -AsHashtable
          $standaloneF210=Get-Content -LiteralPath $env:MIR_TEST_STANDALONE_F210_PROFILE -Raw|ConvertFrom-Json -AsHashtable
          $pairedPublished=Get-Content -LiteralPath $env:MIR_TEST_PAIRED_PUBLISHED_PROFILE -Raw|ConvertFrom-Json -AsHashtable
          $pairedMir5=Get-Content -LiteralPath $env:MIR_TEST_PAIRED_MIR5_PROFILE -Raw|ConvertFrom-Json -AsHashtable
          $scriptedEffects=Get-Content -LiteralPath $env:MIR_TEST_SCRIPTED_EFFECTS_PROFILE -Raw|ConvertFrom-Json -AsHashtable
          $selected=Assert-MultiplayerFixtureSelection -Selection $f200 -EngineSha256 'D3BCFCA4DBEE407D472013B745CE2445D34AF6F021AACC5753EE0DAC54B56B0B' -FixtureCase 'library-multiplayer'
          if($selected.base -cne '2.0.77' -or $selected.mir -cne '5.0.20000' -or $selected.build_version -ne 84539){throw 'F200 selection changed'}
           $selected=Assert-MultiplayerFixtureSelection -Selection $f200Current -EngineSha256 'D3BCFCA4DBEE407D472013B745CE2445D34AF6F021AACC5753EE0DAC54B56B0B' -FixtureCase 'library-multiplayer'
           if($selected.kind -cne 'mir5-library-multiplayer-current-f200-native-selection' -or $selected.build_version -ne 84539){throw 'current F200 selection changed'}
          $selected=Assert-MultiplayerFixtureSelection -Selection $f210 -EngineSha256 'FE4A1DA30F322A0D0B8AEB3DF7276332222BAAA143E2352569B723E84B2B9060' -FixtureCase 'library-multiplayer'
          if($selected.base -cne '2.1.23' -or $selected.mir -cne '5.0.21000' -or $selected.build_version -ne 87750){throw 'F210 selection changed'}
          $selected=Assert-MultiplayerFixtureSelection -Selection $standaloneF210 -EngineSha256 '8DC3979B88784C111D51EC942F04345554635A1B93B7BD7CF536A1E7E903DB38' -FixtureCase 'library-multiplayer'
          if($selected.kind -cne 'mir5-library-multiplayer-standalone-f210-native-selection' -or $selected.standalone_f210-ne$true -or $selected.observer_sha256-cne'A15A7D628D66953D2E0C4D4FA288F47CBF9C5678327C7EB3D23ADB5DC78331C0'){throw 'standalone F210 selection changed'}
          $selected=Assert-MultiplayerFixtureSelection -Selection $pairedPublished -EngineSha256 'D3BCFCA4DBEE407D472013B745CE2445D34AF6F021AACC5753EE0DAC54B56B0B' -FixtureCase 'library-paired-browser' -RepoRoot (Get-Location).Path
          if($selected.mir -cne '4.7.20002'){throw 'published paired selection changed'}
          $selected=Assert-MultiplayerFixtureSelection -Selection $pairedMir5 -EngineSha256 'D3BCFCA4DBEE407D472013B745CE2445D34AF6F021AACC5753EE0DAC54B56B0B' -FixtureCase 'library-paired-browser' -RepoRoot (Get-Location).Path
          if($selected.mir -cne '5.0.20000'){throw 'MIR5 paired selection changed'}
          $selected=Assert-MultiplayerFixtureSelection -Selection $scriptedEffects -EngineSha256 'D3BCFCA4DBEE407D472013B745CE2445D34AF6F021AACC5753EE0DAC54B56B0B' -FixtureCase 'scripted-effects-multiplayer'
          if($selected.kind -cne 'mir5-scripted-effects-multiplayer-f200-space-age-native-selection'){throw 'scripted effects selection changed'}
          $preparedPaired=Get-Content -LiteralPath $env:MIR_TEST_PAIRED_PUBLISHED_PROFILE -Raw|ConvertFrom-Json -AsHashtable
          $preparedPaired['archive_sha256']['more-infinite-research_4.7.20002.zip']=('A'*64)
          $preparedPaired['archive_sha256']['mir-fixture-mir5-library-paired-browser_0.1.0.zip']=('B'*64)
          $preparedPaired['archive_sha256']['mir-fixture-mir5-library-paired-browser-arm-published_0.1.0.zip']=('C'*64)
          $selected=Assert-MultiplayerFixtureSelection -Selection $preparedPaired -EngineSha256 'D3BCFCA4DBEE407D472013B745CE2445D34AF6F021AACC5753EE0DAC54B56B0B' -FixtureCase 'library-paired-browser' -RepoRoot (Get-Location).Path
          if($selected.kind -cne 'mir5-library-paired-browser-f200-native-selection'){throw 'prepared paired archive shape changed'}
          $preparedPairedMir5=Get-Content -LiteralPath $env:MIR_TEST_PAIRED_MIR5_PROFILE -Raw|ConvertFrom-Json -AsHashtable
          $preparedPairedMir5['archive_sha256']['more-infinite-research_5.0.20000.zip']=('D'*64)
          $preparedPairedMir5['archive_sha256']['mir-fixture-mir5-library-paired-browser_0.1.0.zip']=('E'*64)
          $preparedPairedMir5['archive_sha256']['mir-fixture-mir5-library-paired-browser-arm-mir5_0.1.0.zip']=('F'*64)
          $selected=Assert-MultiplayerFixtureSelection -Selection $preparedPairedMir5 -EngineSha256 'D3BCFCA4DBEE407D472013B745CE2445D34AF6F021AACC5753EE0DAC54B56B0B' -FixtureCase 'library-paired-browser' -RepoRoot (Get-Location).Path
          if($selected.mir -cne '5.0.20000'){throw 'prepared MIR5 paired archive shape changed'}
          function Assert-Rejected([string]$Name,[string]$ProfilePath,[string]$Engine,[string]$Case,[scriptblock]$Mutate){
            $selection=Get-Content -LiteralPath $ProfilePath -Raw|ConvertFrom-Json -AsHashtable
            & $Mutate $selection
            $accepted=$false
            try{$null=Assert-MultiplayerFixtureSelection -Selection $selection -EngineSha256 $Engine -FixtureCase $Case;$accepted=$true}catch{}
            if($accepted){throw ('selection accepted opponent: '+$Name)}
          }
          Assert-Rejected 'wrong-engine' $env:MIR_TEST_F200_PROFILE ('A'*64) 'library-multiplayer' {param($s)}
          Assert-Rejected 'wrong-mir' $env:MIR_TEST_F210_PROFILE 'FE4A1DA30F322A0D0B8AEB3DF7276332222BAAA143E2352569B723E84B2B9060' 'library-multiplayer' {param($s)$s['mods'][2]['version']='5.0.21001'}
          Assert-Rejected 'standalone-wrong-engine' $env:MIR_TEST_STANDALONE_F210_PROFILE '8DC3979B88784C111D51EC942F04345554635A1B93B7BD7CF536A1E7E903DB38' 'library-multiplayer' {param($s)$s['engine']['sha256']='A'*64}
          Assert-Rejected 'standalone-wrong-observer' $env:MIR_TEST_STANDALONE_F210_PROFILE '8DC3979B88784C111D51EC942F04345554635A1B93B7BD7CF536A1E7E903DB38' 'library-multiplayer' {param($s)$s['archive_sha256']['mir-fixture-mir5-active-mods-observer_0.1.0.zip']='A'*64}
          Assert-Rejected 'extra-space-age' $env:MIR_TEST_F210_PROFILE 'FE4A1DA30F322A0D0B8AEB3DF7276332222BAAA143E2352569B723E84B2B9060' 'library-multiplayer' {param($s)$s['mods']=@($s['mods'])+@([ordered]@{name='space-age';version='2.1.23';enabled=$true})}
          Assert-Rejected 'untyped-enabled' $env:MIR_TEST_F210_PROFILE 'FE4A1DA30F322A0D0B8AEB3DF7276332222BAAA143E2352569B723E84B2B9060' 'library-multiplayer' {param($s)$s['mods'][0]['enabled']='true'}
          Assert-Rejected 'wrong-observer' $env:MIR_TEST_F210_PROFILE 'FE4A1DA30F322A0D0B8AEB3DF7276332222BAAA143E2352569B723E84B2B9060' 'library-multiplayer' {param($s)$s['archive_sha256']['mir-fixture-mir5-active-mods-observer_0.1.0.zip']='A'*64}
          Assert-Rejected 'f210-paired' $env:MIR_TEST_F210_PROFILE 'FE4A1DA30F322A0D0B8AEB3DF7276332222BAAA143E2352569B723E84B2B9060' 'library-paired-browser' {param($s)}
          Assert-Rejected 'paired-as-functional' $env:MIR_TEST_PAIRED_PUBLISHED_PROFILE 'D3BCFCA4DBEE407D472013B745CE2445D34AF6F021AACC5753EE0DAC54B56B0B' 'library-multiplayer' {param($s)}
          Assert-Rejected 'scripted-as-functional' $env:MIR_TEST_SCRIPTED_EFFECTS_PROFILE 'D3BCFCA4DBEE407D472013B745CE2445D34AF6F021AACC5753EE0DAC54B56B0B' 'library-multiplayer' {param($s)}
          Assert-Rejected 'paired-unlisted-archive' $env:MIR_TEST_PAIRED_PUBLISHED_PROFILE 'D3BCFCA4DBEE407D472013B745CE2445D34AF6F021AACC5753EE0DAC54B56B0B' 'library-paired-browser' {param($s)$s['archive_sha256']['foreign_1.0.0.zip']=('A'*64)}
          Assert-Rejected 'paired-untyped-archive' $env:MIR_TEST_PAIRED_PUBLISHED_PROFILE 'D3BCFCA4DBEE407D472013B745CE2445D34AF6F021AACC5753EE0DAC54B56B0B' 'library-paired-browser' {param($s)$s['archive_sha256']['more-infinite-research_4.7.20002.zip']=$true}
          Assert-Rejected 'paired-arm-version' $env:MIR_TEST_PAIRED_PUBLISHED_PROFILE 'D3BCFCA4DBEE407D472013B745CE2445D34AF6F021AACC5753EE0DAC54B56B0B' 'library-paired-browser' {param($s)$s['mods'][2]['version']='5.0.20000'}
        '''
        result = subprocess.run(
            ["pwsh", "-NoLogo", "-NoProfile", "-Command", script],
            capture_output=True,
            text=True,
            env=dict(os.environ, MIR_TEST_WRAPPER=str(WRAPPER),
                     MIR_TEST_F200_PROFILE=str(F200_PROFILE),
                     MIR_TEST_CURRENT_F200_PROFILE=str(CURRENT_F200_PROFILE),
                     MIR_TEST_F210_PROFILE=str(F210_PROFILE),
                     MIR_TEST_STANDALONE_F210_PROFILE=str(STANDALONE_F210_PROFILE),
                     MIR_TEST_PAIRED_PUBLISHED_PROFILE=str(PAIRED_PUBLISHED_PROFILE),
                     MIR_TEST_PAIRED_MIR5_PROFILE=str(PAIRED_MIR5_PROFILE),
                     MIR_TEST_SCRIPTED_EFFECTS_PROFILE=str(SCRIPTED_EFFECTS_PROFILE)),
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        wrapper = WRAPPER.read_text(encoding="utf-8")
        self.assertIn("build_version=$Target.build_version", wrapper)
        self.assertNotIn("'last-played-version'=@{game_version=$target.base;build_version=84539", wrapper)

    def test_f210_closure_uses_the_existing_two_client_lifecycle_and_refuses_drift(self):
        accepted = self.run_case(target="f210")
        self.assertTrue(accepted["ok"], accepted["message"])
        self.assertEqual((accepted["phase"], accepted["join_events"]), ("completed", 6))
        wrong_mir = self.run_case("f210-wrong-mir-version", target="f210")
        self.assertFalse(wrong_mir["ok"])
        self.assertIn("unexpected non-base F210 multiplayer closure", wrong_mir["message"])
        wrong_base = self.run_case("unsupported-target-base", target="f210")
        self.assertFalse(wrong_base["ok"])
        self.assertIn("unsupported native Library target base", wrong_base["message"])

    def test_standalone_identity_discovery_selection_is_opt_in_and_exactly_bound(self):
        selection = {
            "schema": 1,
            "kind": "mir5-library-standalone-identity-discovery-f210-selection",
            "target": "standalone-identity-discovery",
            "factorio_line": "2.1",
            "settings_mode": "Defaults",
            "engine": {
                "version": "2.1.23",
                "sha256": "8DC3979B88784C111D51EC942F04345554635A1B93B7BD7CF536A1E7E903DB38",
            },
            "mods": [
                {"name": "base", "version": "2.1.23", "enabled": True},
                {"name": "mir-fixture-mir5-active-mods-observer", "version": "0.1.0", "enabled": True},
                {"name": "more-infinite-research", "version": "5.0.21000", "enabled": True},
                {"name": "mir-fixture-mir5-library-multiplayer", "version": "0.1.1", "enabled": True},
            ],
            "archive_sha256": {
                "mir-fixture-mir5-active-mods-observer_0.1.0.zip": "A15A7D628D66953D2E0C4D4FA288F47CBF9C5678327C7EB3D23ADB5DC78331C0",
                "more-infinite-research_5.0.21000.zip": "C563CB5B96C9E64CB3373BDB60CF5C8B7D3C97E93EADB8F924443C703CDC024D",
                "mir-fixture-mir5-library-multiplayer_0.1.1.zip": "F" * 64,
            },
        }
        script = r'''
          $ErrorActionPreference='Stop'; Set-StrictMode -Version Latest
          $tokens=$null;$errors=$null
          $ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_WRAPPER,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw $errors[0].Message}
          function Assert-Session([bool]$Condition,[string]$Message){if(-not $Condition){throw $Message}}
          $node=@($ast.FindAll({param($candidate) $candidate -is [Management.Automation.Language.FunctionDefinitionAst] -and $candidate.Name -ceq 'Assert-MultiplayerFixtureSelection'},$true))
          if($node.Count-ne1){throw 'discovery selection function is absent or ambiguous'}
          Invoke-Expression $node[0].Extent.Text
          function Read-Discovery {Get-Content -LiteralPath $env:MIR_TEST_DISCOVERY_PROFILE -Raw|ConvertFrom-Json -AsHashtable}
          $engine='8DC3979B88784C111D51EC942F04345554635A1B93B7BD7CF536A1E7E903DB38'
          $selected=Assert-MultiplayerFixtureSelection -Selection (Read-Discovery) -EngineSha256 $engine -FixtureCase 'library-multiplayer' -StandaloneIdentityDiscovery
          if($selected.target-cne'standalone-identity-discovery' -or $selected.observer_sha256-cne'A15A7D628D66953D2E0C4D4FA288F47CBF9C5678327C7EB3D23ADB5DC78331C0'){throw 'discovery target differs'}
          function Assert-Rejected([string]$Name,[switch]$WithoutFlag,[scriptblock]$Mutate){
            $candidate=Read-Discovery;&$Mutate $candidate
            try{
              if($WithoutFlag){$null=Assert-MultiplayerFixtureSelection -Selection $candidate -EngineSha256 $engine -FixtureCase 'library-multiplayer'}
              else{$null=Assert-MultiplayerFixtureSelection -Selection $candidate -EngineSha256 $engine -FixtureCase 'library-multiplayer' -StandaloneIdentityDiscovery}
            }catch{return}
            throw "discovery selection accepted opponent: $Name"
          }
          Assert-Rejected 'default-route-isolation' -WithoutFlag {}
          Assert-Rejected 'wrong-engine' {$args[0]['engine']['sha256']='A'*64}
          Assert-Rejected 'wrong-mir-archive' {$args[0]['archive_sha256']['more-infinite-research_5.0.21000.zip']='A'*64}
          Assert-Rejected 'wrong-observer' {$args[0]['archive_sha256']['mir-fixture-mir5-active-mods-observer_0.1.0.zip']='A'*64}
          Assert-Rejected 'missing-fixture-archive' {$args[0]['archive_sha256'].Remove('mir-fixture-mir5-library-multiplayer_0.1.1.zip')}
          Assert-Rejected 'wrong-fixture-version' {$args[0]['mods'][3]['version']='0.1.0'}
        '''
        with tempfile.TemporaryDirectory(prefix="mir5-standalone-identity-") as work:
            profile = Path(work) / "selection.json"
            profile.write_text(json.dumps(selection), encoding="utf-8")
            result = subprocess.run(
                ["pwsh", "-NoLogo", "-NoProfile", "-Command", script],
                capture_output=True, text=True,
                env=dict(os.environ, MIR_TEST_WRAPPER=str(WRAPPER), MIR_TEST_DISCOVERY_PROFILE=str(profile)),
                check=False,
            )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_client_player_data_serializes_isolated_synthetic_names_for_both_routes(self):
        script = r'''
          $ErrorActionPreference='Stop'; Set-StrictMode -Version Latest
          $tokens=$null;$errors=$null
          $ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_WRAPPER,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw $errors[0].Message}
          $layouts=@($ast.FindAll({param($candidate)
            $candidate -is [Management.Automation.Language.FunctionDefinitionAst] -and
            $candidate.Name -ceq 'New-MultiplayerSessionLayout'
          },$true))
          if($layouts.Count-ne1){throw 'client player-data layout writer is absent or ambiguous'}
          $layoutText=$layouts[0].Extent.Text
          $sessionTokens=$null;$sessionErrors=$null
          $sessionAst=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_SESSION,[ref]$sessionTokens,[ref]$sessionErrors)
          if($sessionErrors.Count){throw $sessionErrors[0].Message}
          $sessionNameChecks=@($sessionAst.FindAll({param($candidate)
            $candidate -is [Management.Automation.Language.IfStatementAst] -and
            $candidate.Clauses[0].Item1.Extent.Text -ceq '$standaloneIdentityDiscovery' -and
            $candidate.Extent.Text.Contains('standalone identity discovery client labels differ') -and
            $candidate.Extent.Text.Contains('two client identities must be MIR5English and MIR5Deutsch')
          },$true))
          if($sessionNameChecks.Count-ne1){throw 'session client identity assertion is absent or ambiguous'}
          $sessionNameCheck=$sessionNameChecks[0].Extent.Text
          function Invoke-ClientPlayerDataWriter([bool]$Discovery,[bool]$StandaloneF210,[string]$Label){
            $root=Join-Path $env:MIR_TEST_WORK $Label;$null=New-Item -ItemType Directory -Path $root
            $resources=[pscustomobject]@{root=$root};$engineData=(Join-Path $root 'engine-data');$null=New-Item -ItemType Directory -Path $engineData
            [IO.File]::WriteAllText((Join-Path $engineData 'server-settings.example.json'),'{}',[Text.UTF8Encoding]::new($false))
            $target=[pscustomobject]@{base='2.1.23';build_version=87750;standalone_f210=$StandaloneF210}
            function New-MIRDirectLibraryStartupConfig {
              param([string]$Path,[string]$EngineDataDirectory,[string]$WriteDataDirectory,[switch]$Graphics)
              [IO.File]::WriteAllText($Path,"[path]`nread-data=$EngineDataDirectory`nwrite-data=$WriteDataDirectory`n[general]`nlocale=en`n",[Text.UTF8Encoding]::new($false))
            }
            Invoke-Expression $layoutText
            $layout=New-MultiplayerSessionLayout -Context $resources -EngineData $engineData -Target $target -StandaloneClientNames:$Discovery
            if(@($layout.clients).Count-ne2){throw 'actual client player-data layout did not emit both clients'}
            return [pscustomobject]@{root=$root;clients=@($layout.clients)}
          }
          function Assert-Route([object]$Route,[string[]]$ExpectedNames){
            $clients=@($Route.clients)
            if($clients.Count -ne 2){throw 'route client count differs'}
            $roots=@($clients|ForEach-Object {[string]$_.write_data})
            if(@($roots|Select-Object -Unique).Count -ne 2){throw 'client write-data roots are not distinct'}
            for($index=0;$index-lt2;$index++){
              $client=$clients[$index];$expected=$ExpectedNames[$index]
              if([string]$client.name -cne $expected){throw "client synthetic name differs: $index"}
              $player=Get-Content -LiteralPath (Join-Path $client.write_data 'player-data.json') -Raw|ConvertFrom-Json -AsHashtable
              if($player.Count -ne 3 -or -not $player.Contains('service-username') -or -not $player.Contains('service-token') -or -not $player.Contains('last-played-version')){throw 'player-data keys differ'}
              if([string]$player['service-username'] -cne $expected){throw "player-data username differs: $index"}
              if([string]$player['service-token'] -cne ''){throw "player-data token is not blank: $index"}
              $version=$player['last-played-version']
              if($version['game_version'] -cne '2.1.23' -or $version['build_version'] -ne 87750 -or $version['build_mode'] -cne 'full' -or $version['platform'] -cne 'win64'){throw "player-data version differs: $index"}
              $config=Get-Content -LiteralPath $client.config -Raw
              if($config -notmatch ('(?m)^write-data='+[regex]::Escape([string]$client.write_data)+'$')){throw "config write-data differs: $index"}
            }
          }
          function Assert-GeneratedSessionIdentity([object]$Route,[bool]$Discovery,[bool]$Expected){
            function Assert-Session([bool]$Condition,[string]$Message){if(-not $Condition){throw $Message}}
            $names=[Collections.Generic.List[string]]::new()
            foreach($client in @($Route.clients)){$null=$names.Add([string]$client.name)}
            $standaloneIdentityDiscovery=$Discovery
            $accepted=$true
            try{Invoke-Expression $sessionNameCheck}catch{$accepted=$false}
            if($accepted-ne$Expected){throw "actual session identity assertion differs: discovery=$Discovery expected=$Expected"}
          }
          Assert-Route (Invoke-ClientPlayerDataWriter $true $false 'discovery') @('standalone-en','standalone-de')
          $normalStandalone=Invoke-ClientPlayerDataWriter $false $true 'standalone-normal'
          Assert-Route $normalStandalone @('MIR5English','MIR5Deutsch')
          Assert-Route (Invoke-ClientPlayerDataWriter $false $false 'functional') @('MIR5English','MIR5Deutsch')
          Assert-GeneratedSessionIdentity $normalStandalone $false $true
          Assert-GeneratedSessionIdentity (Invoke-ClientPlayerDataWriter $true $false 'discovery-session') $true $true
          Assert-GeneratedSessionIdentity (Invoke-ClientPlayerDataWriter $true $false 'wrong-normal-session') $false $false
        '''
        with tempfile.TemporaryDirectory(prefix="mir5-identity-player-data-") as work:
            result = subprocess.run(
                ["pwsh", "-NoLogo", "-NoProfile", "-Command", script],
                capture_output=True, text=True,
                env=dict(os.environ, MIR_TEST_WRAPPER=str(WRAPPER), MIR_TEST_SESSION=str(SESSION), MIR_TEST_WORK=work), check=False,
            )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_standalone_normal_route_projects_a15_and_never_requests_steam_identity(self):
        script = r'''
          $ErrorActionPreference='Stop'; Set-StrictMode -Version Latest
          $tokens=$null;$errors=$null
          $ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_WRAPPER,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw $errors[0].Message}
          $projection=@($ast.FindAll({param($candidate) $candidate -is [Management.Automation.Language.IfStatementAst] -and $candidate.Extent.Text.Contains('New-StandaloneIdentityObserverSourceProjection') -and $candidate.Extent.Text.Contains('$standaloneF210')},$true))
          if($projection.Count-ne1){throw 'standalone normal observer projection route is absent or ambiguous'}
          $fixtureProjection=@($ast.FindAll({param($candidate) $candidate -is [Management.Automation.Language.IfStatementAst] -and $candidate.Extent.Text.Contains('New-StandaloneF210LibraryFixtureSourceProjection') -and $candidate.Extent.Text.Contains('StagedLibraryFixtureSource $standaloneLibraryFixture.source')},$true))
          if($fixtureProjection.Count-ne1){throw 'standalone normal F210 fixture projection route is absent or ambiguous'}
          $steam=@($ast.FindAll({param($candidate) $candidate -is [Management.Automation.Language.IfStatementAst] -and $candidate.Extent.Text.Contains('FactorioSteamIdentity')},$true))
          if($steam.Count-ne1){throw 'Steam identity launch gate is absent or ambiguous'}
          function Assert-SteamGate([bool]$Discovery,[bool]$Standalone,[bool]$Expected){
            $StandaloneIdentityDiscovery=$Discovery;$standaloneF210=$Standalone;$processArguments=@{}
            Invoke-Expression $steam[0].Extent.Text
            if($processArguments.ContainsKey('FactorioSteamIdentity')-ne$Expected){throw "Steam identity gate differs: discovery=$Discovery standalone=$Standalone"}
          }
          Assert-SteamGate $false $false $true
          Assert-SteamGate $true $false $false
          Assert-SteamGate $false $true $false
          'PASS standalone normal route and Steam identity gate'
        '''
        result = subprocess.run(
            ["pwsh", "-NoLogo", "-NoProfile", "-Command", script], capture_output=True, text=True,
            env=dict(os.environ, MIR_TEST_WRAPPER=str(WRAPPER)), check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_standalone_f210_normal_preparation_projects_the_runtime_fixture_through_the_real_archive_guard(self):
        script = r'''
          $ErrorActionPreference='Stop'; Set-StrictMode -Version Latest
          function Get-MIRImmutableInputSha256([string]$Path){(Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToUpperInvariant()}
          . $env:MIR_TEST_LIBRARY_ACTIVATION
          $tokens=$null;$errors=$null
          $ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_WRAPPER,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw $errors[0].Message}
          function Assert-Session([bool]$Condition,[string]$Message){if(-not$Condition){throw $Message}}
          foreach($name in @('Resolve-StandaloneF210ApiConsumerSourceRevision','Get-StandaloneF210NativeFixtureGitMembers','Get-StandaloneF210NativeFixtureRawGitMemberBytes','New-StandaloneF210LibraryFixtureSourceProjection','New-StandaloneIdentityObserverSourceProjection','Get-StandaloneIdentityFixtureSources','Invoke-MultiplayerFixturePreparation')){
            $node=@($ast.FindAll({param($candidate) $candidate -is [Management.Automation.Language.FunctionDefinitionAst] -and $candidate.Name -ceq $name},$true))
            if($node.Count-ne1){throw "standalone normal function is absent or ambiguous: $name"}
            Invoke-Expression $node[0].Extent.Text
          }
          function New-SourceArchive([string]$Library,[string]$Source,[string[]]$Members){
            $info=Get-Content -LiteralPath (Join-Path $Source 'info.json') -Raw|ConvertFrom-Json -AsHashtable
            $archive=Join-Path $Library ($info.name+'_'+$info.version+'.zip')
            $stream=[IO.File]::Open($archive,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
            try{
              $zip=[IO.Compression.ZipArchive]::new($stream,[IO.Compression.ZipArchiveMode]::Create,$false)
              try{foreach($name in $Members){$entry=$zip.CreateEntry($info.name+'_'+$info.version+'/'+$name,[IO.Compression.CompressionLevel]::Optimal);$entryStream=$entry.Open();$input=[IO.File]::OpenRead((Join-Path $Source $name));try{$input.CopyTo($entryStream)}finally{$input.Dispose();$entryStream.Dispose()}}}finally{$zip.Dispose()}
            }finally{$stream.Dispose()}
            return $archive
          }
          function Invoke-ActualNormalPreparation([string]$Library,[string[]]$Sources,[string]$Root){
            Invoke-MultiplayerFixturePreparation -ArchiveLibrary $Library -FactorioBin 'engine' -ProfilePath 'profile' -FixtureSources $Sources -ExpectedMIRArchiveSha256 ('A'*64) -FixtureCase 'library-multiplayer' -PreparationRoot (Join-Path $Root 'preparation') -RepoRoot $env:MIR_TEST_REPO -CreateOnlyInvoker {
              param($NativeArguments)
              foreach($source in @($NativeArguments.FixtureSources)){
                $info=Get-Content -LiteralPath (Join-Path $source 'info.json') -Raw|ConvertFrom-Json -AsHashtable
                Assert-MIRLibraryFixtureArchive -Archive (Join-Path $NativeArguments.ArchiveLibrary ($info.name+'_'+$info.version+'.zip')) -SourceDirectory $source
              }
              $null=New-Item -ItemType Directory -Path (Join-Path $NativeArguments.OutputRoot 'write-data/saves') -Force
              $seed=Join-Path $NativeArguments.OutputRoot 'write-data/saves/seed.zip';[IO.File]::WriteAllBytes($seed,[byte[]]@(1,2,3))
              [IO.File]::WriteAllText((Join-Path $NativeArguments.OutputRoot 'result.json'),([ordered]@{status='passed-private-native-runtime-load-only';seed_sha256=(Get-FileHash -LiteralPath $seed -Algorithm SHA256).Hash}|ConvertTo-Json),[Text.UTF8Encoding]::new($false))
            }
          }
          function Assert-PreparationRejects([string]$Name,[string]$Library,[string]$Source,[string]$Root){
            $rejected=$false;try{Invoke-ActualNormalPreparation -Library $Library -Sources @($Source) -Root $Root|Out-Null}catch{$rejected=$true};if(-not$rejected){throw "actual normal preparation accepted opponent: $Name"}
          }
          $root=$env:MIR_TEST_WORK;$repo=$env:MIR_TEST_REPO;$library=Join-Path $root 'library';$null=New-Item -ItemType Directory -Path $library
          $sourceRevision=Resolve-StandaloneF210ApiConsumerSourceRevision -RepoRoot $repo
          $normal=New-StandaloneF210LibraryFixtureSourceProjection -RepoRoot $repo -OutputRoot (Join-Path $root 'normal-output') -SourceRevision $sourceRevision
          $normalInfo=Get-Content -LiteralPath (Join-Path $normal.source 'info.json') -Raw|ConvertFrom-Json -AsHashtable
          if($normal.members.Count-ne3 -or $normal.source_metadata-cne'info-f210.json' -or ((@($normal.excluded_canonical_members)-join'|')-cne'info-f210-current-517-responsive-v014.json|info-f210-current-517-responsive-v015.json|info-f210-current-517-responsive.json|info-f210-current-517.json|info-f210-private-credits.json|info-f210-space-age.json|info.json|README.md') -or [string]$normalInfo.factorio_version-cne'2.1' -or [string]$normalInfo.version-cne'0.1.0' -or ((@($normalInfo.dependencies)-join'|')-cne'base >= 2.1.23|more-infinite-research = 5.0.21000')){throw 'normal F210 projection metadata differs'}
          $fixtureArchive=New-SourceArchive -Library $library -Source $normal.source -Members @('control.lua','info.json','settings-updates.lua')
          $spaceAge=New-StandaloneF210LibraryFixtureSourceProjection -RepoRoot $repo -OutputRoot (Join-Path $root 'space-age-output') -SourceRevision $sourceRevision -SpaceAgeLibrary
          $spaceAgeInfo=Get-Content -LiteralPath (Join-Path $spaceAge.source 'info.json') -Raw|ConvertFrom-Json -AsHashtable
          if($spaceAge.members.Count-ne3 -or $spaceAge.source_metadata-cne'info-f210-space-age.json' -or ((@($spaceAge.excluded_canonical_members)-join'|')-cne'info-f210-current-517-responsive-v014.json|info-f210-current-517-responsive-v015.json|info-f210-current-517-responsive.json|info-f210-current-517.json|info-f210-private-credits.json|info-f210.json|info.json|README.md') -or [string]$spaceAgeInfo.factorio_version-cne'2.1' -or [string]$spaceAgeInfo.version-cne'0.2.0' -or ((@($spaceAgeInfo.dependencies)-join'|')-cne'base >= 2.1.23|space-age >= 2.1.23|more-infinite-research = 5.0.21000')){throw 'Space Age F210 projection metadata differs'}
          $spaceAgeArchive=New-SourceArchive -Library $library -Source $spaceAge.source -Members @('control.lua','info.json','settings-updates.lua')
          $private=New-StandaloneF210LibraryFixtureSourceProjection -RepoRoot $repo -OutputRoot (Join-Path $root 'private-credit-output') -SourceRevision $sourceRevision -PrivateCreditChecks
          $privateInfo=Get-Content -LiteralPath (Join-Path $private.source 'info.json') -Raw|ConvertFrom-Json -AsHashtable
          if($private.members.Count-ne3 -or $private.source_metadata-cne'info-f210-private-credits.json' -or ((@($private.excluded_canonical_members)-join'|')-cne'info-f210-current-517-responsive-v014.json|info-f210-current-517-responsive-v015.json|info-f210-current-517-responsive.json|info-f210-current-517.json|info-f210-space-age.json|info-f210.json|info.json|README.md') -or [string]$privateInfo.factorio_version-cne'2.1' -or [string]$privateInfo.version-cne'0.3.0' -or ((@($privateInfo.dependencies)-join'|')-cne'base >= 2.1.23|? space-age >= 2.1.23|more-infinite-research = 5.0.21000')){throw 'private-credit F210 projection metadata differs'}
          $privateArchive=New-SourceArchive -Library $library -Source $private.source -Members @('control.lua','info.json','settings-updates.lua')
          $canonicalObserver=Join-Path $repo 'tests/fixtures/active-mods-observer';$observerRaw=Join-Path $root 'observer-raw';$null=New-Item -ItemType Directory -Path $observerRaw
          foreach($member in @('data-final-fixes.lua','info.json')){[IO.File]::WriteAllBytes((Join-Path $observerRaw $member),(Get-StandaloneF210NativeFixtureRawGitMemberBytes -RepoRoot $repo -SourceRevision $sourceRevision -FixtureDirectory 'active-mods-observer' -Member $member))}
          $observerArchive=New-SourceArchive -Library $library -Source $observerRaw -Members @('data-final-fixes.lua','info.json')
          $observerHash=(Get-FileHash -LiteralPath $observerArchive -Algorithm SHA256).Hash
          $observer=New-StandaloneIdentityObserverSourceProjection -RepoRoot $repo -ArchiveLibrary $library -OutputRoot (Join-Path $root 'observer-output') -SourceRevision $sourceRevision -ExpectedArchiveSha256 $observerHash
          $canonicalLibrary=Join-Path $repo 'tests/fixtures/library-multiplayer'
          $sources=@(Get-StandaloneIdentityFixtureSources -Sources @($canonicalLibrary,$canonicalObserver) -LibraryFixtureSource $canonicalLibrary -StagedLibraryFixtureSource $normal.source -StagedObserverSource $observer.source -RepoRoot $repo)
          $prepared=Invoke-ActualNormalPreparation -Library $library -Sources $sources -Root (Join-Path $root 'positive')
          if($prepared.prepared.status-cne'passed-private-native-runtime-load-only' -or $sources.Count-ne2 -or $sources[0]-ine$normal.source -or $sources[1]-ine$observer.source){throw 'actual normal preparation did not retain the two exact projections'}
          $spaceAgeSources=@(Get-StandaloneIdentityFixtureSources -Sources @($canonicalLibrary,$canonicalObserver) -LibraryFixtureSource $canonicalLibrary -StagedLibraryFixtureSource $spaceAge.source -StagedObserverSource $observer.source -RepoRoot $repo)
          $spaceAgePrepared=Invoke-ActualNormalPreparation -Library $library -Sources $spaceAgeSources -Root (Join-Path $root 'space-age-positive')
          if($spaceAgePrepared.prepared.status-cne'passed-private-native-runtime-load-only' -or $spaceAgeSources.Count-ne2 -or $spaceAgeSources[0]-ine$spaceAge.source -or $spaceAgeSources[1]-ine$observer.source){throw 'actual Space Age standalone preparation did not retain the two exact projections'}
          $privateSources=@(Get-StandaloneIdentityFixtureSources -Sources @($canonicalLibrary,$canonicalObserver) -LibraryFixtureSource $canonicalLibrary -StagedLibraryFixtureSource $private.source -StagedObserverSource $observer.source -RepoRoot $repo)
          $privatePrepared=Invoke-ActualNormalPreparation -Library $library -Sources $privateSources -Root (Join-Path $root 'private-credit-positive')
          if($privatePrepared.prepared.status-cne'passed-private-native-runtime-load-only' -or $privateSources.Count-ne2 -or $privateSources[0]-ine$private.source -or $privateSources[1]-ine$observer.source){throw 'actual private-credit standalone preparation did not retain the two exact projections'}
          $missingLibrary=Join-Path $root 'missing-library';$null=New-Item -ItemType Directory -Path $missingLibrary;New-SourceArchive -Library $missingLibrary -Source $normal.source -Members @('control.lua','info.json')|Out-Null
          Assert-PreparationRejects 'missing runtime member' $missingLibrary $normal.source (Join-Path $root 'missing')
          $changedSource=Join-Path $root 'changed-source';Copy-Item -LiteralPath $normal.source -Destination $changedSource -Recurse;[IO.File]::AppendAllText((Join-Path $changedSource 'control.lua'),'-- changed',[Text.UTF8Encoding]::new($false))
          $changedLibrary=Join-Path $root 'changed-library';$null=New-Item -ItemType Directory -Path $changedLibrary;New-SourceArchive -Library $changedLibrary -Source $normal.source -Members @('control.lua','info.json','settings-updates.lua')|Out-Null
          Assert-PreparationRejects 'changed runtime Lua' $changedLibrary $changedSource (Join-Path $root 'changed')
          $wrongRepo=Join-Path $root 'wrong-target-repo';$wrongFixture=Join-Path $wrongRepo 'tests/fixtures/library-multiplayer';$null=New-Item -ItemType Directory -Path (Split-Path -Parent $wrongFixture) -Force;Copy-Item -LiteralPath $canonicalLibrary -Destination $wrongFixture -Recurse
          $wrongInfo=Get-Content -LiteralPath (Join-Path $wrongFixture 'info-f210.json') -Raw|ConvertFrom-Json -AsHashtable;$wrongInfo.factorio_version='2.0';[IO.File]::WriteAllText((Join-Path $wrongFixture 'info-f210.json'),($wrongInfo|ConvertTo-Json -Depth 8)+[Environment]::NewLine,[Text.UTF8Encoding]::new($false))
          $wrongRejected=$false;try{New-StandaloneF210LibraryFixtureSourceProjection -RepoRoot $wrongRepo -OutputRoot (Join-Path $root 'wrong-output') -SourceRevision $sourceRevision|Out-Null}catch{$wrongRejected=$true};if(-not$wrongRejected){throw 'F200 fixture metadata was accepted for standalone F210 projection'}
          $wrongSpaceAgeRepo=Join-Path $root 'wrong-space-age-repository';$wrongSpaceAgeFixture=Join-Path $wrongSpaceAgeRepo 'tests/fixtures/library-multiplayer';$null=New-Item -ItemType Directory -Path (Split-Path -Parent $wrongSpaceAgeFixture) -Force;Copy-Item -LiteralPath $canonicalLibrary -Destination $wrongSpaceAgeFixture -Recurse
          $wrongSpaceAgeInfo=Get-Content -LiteralPath (Join-Path $wrongSpaceAgeFixture 'info-f210-space-age.json') -Raw|ConvertFrom-Json -AsHashtable;$wrongSpaceAgeInfo.version='0.1.0';[IO.File]::WriteAllText((Join-Path $wrongSpaceAgeFixture 'info-f210-space-age.json'),($wrongSpaceAgeInfo|ConvertTo-Json -Depth 8)+[Environment]::NewLine,[Text.UTF8Encoding]::new($false))
          $wrongSpaceAgeRejected=$false;try{New-StandaloneF210LibraryFixtureSourceProjection -RepoRoot $wrongSpaceAgeRepo -OutputRoot (Join-Path $root 'wrong-space-age-output') -SourceRevision $sourceRevision -SpaceAgeLibrary|Out-Null}catch{$wrongSpaceAgeRejected=$true};if(-not$wrongSpaceAgeRejected){throw 'Base metadata was accepted for standalone F210 Space Age projection'}
          $wrongPrivateRepo=Join-Path $root 'wrong-private-credit-repository';$wrongPrivateFixture=Join-Path $wrongPrivateRepo 'tests/fixtures/library-multiplayer';$null=New-Item -ItemType Directory -Path (Split-Path -Parent $wrongPrivateFixture) -Force;Copy-Item -LiteralPath $canonicalLibrary -Destination $wrongPrivateFixture -Recurse
          $wrongPrivateInfo=Get-Content -LiteralPath (Join-Path $wrongPrivateFixture 'info-f210-private-credits.json') -Raw|ConvertFrom-Json -AsHashtable;$wrongPrivateInfo.dependencies=@('base >= 2.1.23','more-infinite-research = 5.0.21000');[IO.File]::WriteAllText((Join-Path $wrongPrivateFixture 'info-f210-private-credits.json'),($wrongPrivateInfo|ConvertTo-Json -Depth 8)+[Environment]::NewLine,[Text.UTF8Encoding]::new($false))
          $wrongPrivateRejected=$false;try{New-StandaloneF210LibraryFixtureSourceProjection -RepoRoot $wrongPrivateRepo -OutputRoot (Join-Path $root 'wrong-private-credit-output') -SourceRevision $sourceRevision -PrivateCreditChecks|Out-Null}catch{$wrongPrivateRejected=$true};if(-not$wrongPrivateRejected){throw 'private-credit fixture metadata accepted missing optional Space Age dependency'}
          'PASS actual normal standalone F210 preparation and projection opponents'
        '''
        with tempfile.TemporaryDirectory(prefix="mir5-standalone-normal-preparation-") as work:
            result = subprocess.run(
                ["pwsh", "-NoLogo", "-NoProfile", "-Command", script], capture_output=True, text=True,
                env=dict(os.environ, MIR_TEST_WRAPPER=str(WRAPPER), MIR_TEST_REPO=str(ROOT), MIR_TEST_WORK=work,
                         MIR_TEST_LIBRARY_ACTIVATION=str(ROOT / "tools/lib/compatibility/LibraryActivation.ps1")), check=False,
            )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_native_archive_lease_restores_only_owned_bytes_and_preserves_changed_targets(self):
        script = r'''
          $ErrorActionPreference='Stop';Set-StrictMode -Version Latest
          . $env:MIR_TEST_ARCHIVE_LEASE
          $root=$env:MIR_TEST_WORK
          $library=Join-Path $root 'library';$sourcesRoot=Join-Path $root 'sources';$output=Join-Path $root 'output'
          foreach($path in @($library,$sourcesRoot,$output)){[IO.Directory]::CreateDirectory($path)|Out-Null}
          $names=@('more-infinite-research_5.0.21000.zip','mir-fixture-mir5-api-beta_0.1.0.zip','mir-fixture-mir5-library-multiplayer_0.3.0.zip')
          $sources=@();$originals=@{}
          foreach($index in 0..2){
            $name=$names[$index];$source=Join-Path $sourcesRoot $name
            $candidate=[Text.UTF8Encoding]::new($false).GetBytes("candidate-$index")
            [IO.File]::WriteAllBytes($source,$candidate)
            $sources+=,[ordered]@{file_name=$name;source_path=$source;sha256=(Get-MIRImmutableInputSha256 -Path $source)}
            if($index-ne2){
              $target=Join-Path $library $name;$old=[Text.UTF8Encoding]::new($false).GetBytes("original-$index")
              [IO.File]::WriteAllBytes($target,$old)
              $originals[$name]=[ordered]@{sha256=(Get-MIRImmutableInputSha256 -Path $target);identity=(Get-MIRImmutableInputFileIdentity -Path $target)}
            }
          }
          [IO.File]::WriteAllBytes((Join-Path $library 'mod-list.json'),[byte[]](1,2,3,4))
          [IO.File]::WriteAllBytes((Join-Path $library 'mod-settings.dat'),[byte[]](5,6,7,8))
          $controls=@{};foreach($name in @('mod-list.json','mod-settings.dat')){$controls[$name]=(Get-MIRImmutableInputSha256 -Path (Join-Path $library $name))}
          $lease=Start-MIRNativeArchiveLease -LibraryDirectory $library -OutputRoot $output -ArchiveSources $sources
          foreach($row in $lease.record.entries){
            $target=Join-Path $library $row.file_name
            if((Get-MIRImmutableInputSha256 -Path $target)-cne$row.candidate_sha256 -or
               (Get-MIRImmutableInputFileIdentity -Path $target)-cne$row.candidate_identity){throw "candidate archive not installed exactly: $($row.file_name)"}
            if($row.original_exists){
              if(-not(Test-Path -LiteralPath $row.backup_path -PathType Leaf) -or
                 (Get-MIRImmutableInputSha256 -Path $row.backup_path)-cne$row.original_sha256 -or
                 (Get-MIRImmutableInputFileIdentity -Path $row.backup_path)-cne$row.original_identity){throw "original archive backup differs: $($row.file_name)"}
            }
          }
          $null=Complete-MIRNativeArchiveLease -Lease $lease
          foreach($name in $names){
            $target=Join-Path $library $name
            if($originals.ContainsKey($name)){
              if((Get-MIRImmutableInputSha256 -Path $target)-cne$originals[$name].sha256 -or
                 (Get-MIRImmutableInputFileIdentity -Path $target)-cne$originals[$name].identity){throw "original bytes/identity not restored: $name"}
            }elseif(Test-Path -LiteralPath $target){throw "new archive was not removed: $name"}
          }
          foreach($name in $controls.Keys){if((Get-MIRImmutableInputSha256 -Path (Join-Path $library $name))-cne$controls[$name]){throw "control changed: $name"}}
          $receipt=Get-Content -LiteralPath (Join-Path $output 'direct-library-archive-lease-receipt.json') -Raw -Encoding UTF8|ConvertFrom-Json -AsHashtable
          $journalExists=Test-Path -LiteralPath (Join-Path $library '.mir-library-preview-archive.json')
          if($receipt.state-cne'completed' -or $receipt.terminal_record_sha256-cnotmatch'^[A-F0-9]{64}$' -or $journalExists){throw 'terminal archive lease receipt differs'}

          $sameLibrary=Join-Path $root 'same-library';$sameOutput=Join-Path $root 'same-output'
          [IO.Directory]::CreateDirectory($sameLibrary)|Out-Null;[IO.Directory]::CreateDirectory($sameOutput)|Out-Null
          foreach($index in 0..2){[IO.File]::Copy((Join-Path $sourcesRoot $names[$index]),(Join-Path $sameLibrary $names[$index]),$false)}
          $sameIdentity=@{};foreach($name in $names){$sameIdentity[$name]=Get-MIRImmutableInputFileIdentity -Path (Join-Path $sameLibrary $name)}
          $sameLease=Start-MIRNativeArchiveLease -LibraryDirectory $sameLibrary -OutputRoot $sameOutput -ArchiveSources $sources
          if(@($sameLease.record.entries|Where-Object {-not $_.unchanged -or $_.candidate_temp -cne '' -or $_.backup_path -cne ''}).Count){throw 'identical archive lease staged unnecessary bytes'}
          $null=Complete-MIRNativeArchiveLease -Lease $sameLease
          foreach($name in $names){if((Get-MIRImmutableInputFileIdentity -Path (Join-Path $sameLibrary $name))-cne$sameIdentity[$name]){throw "unchanged archive identity changed: $name"}}

          $recoveryLibrary=Join-Path $root 'recovery-library';$recoveryOutput=Join-Path $root 'recovery-output';$recoveryOutput2=Join-Path $root 'recovery-output-next'
          [IO.Directory]::CreateDirectory($recoveryLibrary)|Out-Null;[IO.Directory]::CreateDirectory($recoveryOutput)|Out-Null;[IO.Directory]::CreateDirectory($recoveryOutput2)|Out-Null
          foreach($index in 0..1){[IO.File]::WriteAllBytes((Join-Path $recoveryLibrary $names[$index]),[Text.UTF8Encoding]::new($false).GetBytes("original-$index"))}
          $recoveryExpected=@{}
          foreach($index in 0..1){$path=Join-Path $recoveryLibrary $names[$index];$recoveryExpected[$names[$index]]=[ordered]@{sha256=(Get-MIRImmutableInputSha256 -Path $path);identity=(Get-MIRImmutableInputFileIdentity -Path $path)}}
          $abandoned=Start-MIRNativeArchiveLease -LibraryDirectory $recoveryLibrary -OutputRoot $recoveryOutput -ArchiveSources $sources
          foreach($handle in $abandoned.source_handles){$handle.Dispose()};$abandoned.lock.Dispose()
          $abandoned.record.owner_pid=2147483647
          $abandoned.record.owner_started_utc='2000-01-01T00:00:00.0000000Z'
          Write-MIRNativeArchiveLeaseRecord -Record $abandoned.record -Path $abandoned.journal_path
          $recovered=Start-MIRNativeArchiveLease -LibraryDirectory $recoveryLibrary -OutputRoot $recoveryOutput2 -ArchiveSources $sources
          foreach($name in $names){
            $row=@($recovered.record.entries|Where-Object file_name -CEQ $name)[0]
            if($recoveryExpected.ContainsKey($name)){
              if(-not$row.original_exists-or$row.original_sha256-cne$recoveryExpected[$name].sha256-or$row.original_identity-cne$recoveryExpected[$name].identity){throw "stale lease did not restore original before retry: $name"}
            }elseif($row.original_exists){throw "stale lease left its added archive behind: $name"}
          }
          $null=Complete-MIRNativeArchiveLease -Lease $recovered

          $badLibrary=Join-Path $root 'bad-library';$badOutput=Join-Path $root 'bad-output'
          [IO.Directory]::CreateDirectory($badLibrary)|Out-Null;[IO.Directory]::CreateDirectory($badOutput)|Out-Null
          foreach($index in 0..1){[IO.File]::WriteAllBytes((Join-Path $badLibrary $names[$index]),[Text.UTF8Encoding]::new($false).GetBytes("original-$index"))}
          $badOriginal=Join-Path $badLibrary $names[0];$badOriginalIdentity=Get-MIRImmutableInputFileIdentity -Path $badOriginal;$badOriginalHash=Get-MIRImmutableInputSha256 -Path $badOriginal
          $badLease=Start-MIRNativeArchiveLease -LibraryDirectory $badLibrary -OutputRoot $badOutput -ArchiveSources $sources
          [IO.File]::WriteAllBytes((Join-Path $badLibrary $names[1]),[Text.UTF8Encoding]::new($false).GetBytes('outside-change'))
          $rejected=$false;try{Complete-MIRNativeArchiveLease -Lease $badLease|Out-Null}catch{$rejected=$true}
          if(-not$rejected){throw 'lease overwrote a changed archive'}
          $badBackup=[string](@($badLease.record.entries|Where-Object file_name -CEQ $names[0])[0].backup_path)
          if(-not(Test-Path -LiteralPath $badBackup -PathType Leaf) -or
             (Get-MIRImmutableInputSha256 -Path $badBackup)-cne$badOriginalHash -or
             (Get-MIRImmutableInputFileIdentity -Path $badBackup)-cne$badOriginalIdentity -or
             (Get-MIRImmutableInputSha256 -Path (Join-Path $badLibrary $names[1]))-ceq$badLease.record.entries[1].candidate_sha256){throw 'changed target or recovery copy was overwritten'}

          $faultLibrary=Join-Path $root 'fault-library';$faultOutput=Join-Path $root 'fault-output'
          [IO.Directory]::CreateDirectory($faultLibrary)|Out-Null;[IO.Directory]::CreateDirectory($faultOutput)|Out-Null
          [IO.File]::WriteAllBytes((Join-Path $faultLibrary $names[0]),[Text.UTF8Encoding]::new($false).GetBytes('fault-original'))
          $faultOriginal=Join-Path $faultLibrary $names[0]
          $faultOriginalHash=Get-MIRImmutableInputSha256 -Path $faultOriginal
          $faultOriginalIdentity=Get-MIRImmutableInputFileIdentity -Path $faultOriginal
          $script:originalLeaseWriter=(Get-Command Write-MIRNativeArchiveLeaseRecord -CommandType Function).ScriptBlock
          function Write-MIRNativeArchiveLeaseRecord {
            param([Collections.IDictionary]$Record,[string]$Path)
            if(@($Record.entries|Where-Object state -CEQ 'installed').Count){throw 'injected setup failure after candidate install'}
            & $script:originalLeaseWriter -Record $Record -Path $Path
          }
          function Restore-MIRNativeArchiveLeaseRecord {
            param([Collections.IDictionary]$Record,[string]$JournalPath,[string]$LibraryDirectory,[switch]$KeepLock)
            throw 'injected restoration failure'
          }
          $failureMessage='';try{Start-MIRNativeArchiveLease -LibraryDirectory $faultLibrary -OutputRoot $faultOutput -ArchiveSources $sources|Out-Null}catch{$failureMessage=$_.Exception.Message}
          if(-not$failureMessage.Contains('[mir-native-archive-lease-restoration-failed]') -or
             -not$failureMessage.Contains('injected setup failure after candidate install') -or
             -not$failureMessage.Contains('injected restoration failure')) {throw "combined setup/restoration failure was not reported: $failureMessage"}
          $faultJournal=Join-Path $faultLibrary '.mir-library-preview-archive.json'
          if(-not(Test-Path -LiteralPath $faultJournal -PathType Leaf)){throw 'recovery journal was discarded after failed restoration'}
          $faultRecord=Get-MIRNativeArchiveLeaseRecord -Path $faultJournal
          $faultBackup=[string](@($faultRecord.entries|Where-Object file_name -CEQ $names[0])[0].backup_path)
          if(-not(Test-Path -LiteralPath $faultBackup -PathType Leaf) -or
             (Get-MIRImmutableInputSha256 -Path $faultBackup)-cne$faultOriginalHash -or
             (Get-MIRImmutableInputFileIdentity -Path $faultBackup)-cne$faultOriginalIdentity -or
             (Get-MIRImmutableInputSha256 -Path $faultOriginal)-cne[string](@($faultRecord.entries|Where-Object file_name -CEQ $names[0])[0].candidate_sha256)) {throw 'original backup or installed candidate was not preserved after failed restoration'}
          'PASS direct-library archive lease restoration and changed-target refusal'
        '''
        temporary_parent = ROOT / "build" / "tmp"
        temporary_parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="mir5-native-archive-lease-", dir=temporary_parent) as work:
            result = subprocess.run(
                ["pwsh", "-NoLogo", "-NoProfile", "-Command", script],
                capture_output=True, text=True,
                env=dict(os.environ, MIR_TEST_ARCHIVE_LEASE=str(ROOT / "tools/lib/compatibility/NativeArchiveLease.ps1"),
                         MIR_TEST_WORK=work), check=False,
            )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    @unittest.skipUnless(sys.platform.startswith("linux"), "Linux staged archive lease")
    def test_staged_archive_lease_recovers_after_its_owner_is_killed(self):
        script = r'''
          $ErrorActionPreference='Stop';Set-StrictMode -Version Latest
          . $env:MIR_TEST_ARCHIVE_LEASE
          $root=$env:MIR_TEST_WORK
          $name='more-infinite-research_5.0.21033.zip'
          $fixture='mir-worker-storage-default-native_0.1.0.zip'
          $preparation='mir-worker-storage-preparation_0.1.2.zip'
          $library=Join-Path $root 'library'
          $staged=Join-Path $root 'staged'
          $next=Join-Path $root 'next'
          $target=Join-Path $library $name
          $borrowed=Join-Path $library $fixture
          $source=Join-Path $staged $name
          $journal=Join-Path $library '.mir-library-preview-archive.json'
          $control=Join-Path $library 'mod-list.json'
          $publishedName='more-infinite-research_4.7.20003.zip'
          $published=Join-Path $library $publishedName
          $replay=Join-Path $staged ('replay/'+$publishedName)
          $metadata=@{name='more-infinite-research';version='4.7.20003';root='more-infinite-research_4.7.20003'}
          $tokens=$null;$errors=$null
          $menu=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_MENU_COMMAND,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw 'menu runner syntax differs'}
          foreach($functionName in @('Assert-MIR5MenuComparison','Assert-MIR5MenuSha256','Enter-MIR5MenuLibrarySwapLock','Test-MIR5MenuStagedReplay','Invoke-MIR5MenuReplaySwap')) {
            $node=@($menu.FindAll({param($candidate) $candidate -is [Management.Automation.Language.FunctionDefinitionAst] -and $candidate.Name -ceq $functionName},$true))
            if($node.Count -ne 1){throw "menu function differs: $functionName"}
            Invoke-Expression $node[0].Extent.Text
          }
          if ($env:MIR_ARCHIVE_LEASE_TEST_CHILD) {
            $sources=@(foreach($row in @($name,$fixture,$preparation)) {
              $path=Join-Path $staged $row
              @{file_name=$row;source_path=$path;sha256=(Get-MIRImmutableInputSha256 $path)}
            })
            $lease=Start-MIRNativeArchiveLease -LibraryDirectory $library -OutputRoot $staged -ArchiveSources $sources -MoveStagedArchives
            $live=$metadata+@{path=$published;sha256=(Get-MIRImmutableInputSha256 $published)}
            $inputReplay=$metadata+@{path=$replay;sha256=(Get-MIRImmutableInputSha256 $replay)}
            $null=Invoke-MIR5MenuReplaySwap -LibraryDirectory $library -LibraryLock $lease.library_lock -Published $live -Replay $inputReplay -RecordRoot $root -Action {
              $controls=[ordered]@{'mod-list.json'=(Read-MIRLibraryControl $control);'mod-settings.dat'=(Read-MIRLibraryControl (Join-Path $library 'mod-settings.dat'))}
              $profile=[ordered]@{kind='MIRDirectLibraryActivationV1';library=$library;owner_pid=$PID;owner_started_utc=(Get-Process -Id $PID).StartTime.ToUniversalTime().ToString('o');controls=$controls}
              Write-MIRLibraryControl -Path (Join-Path $library '.mir-active-profile.json') -Bytes ([Text.Encoding]::UTF8.GetBytes(($profile|ConvertTo-Json -Depth 8)))
              [IO.File]::WriteAllText($control,'live-controls')
              Stop-Process -Id $PID -Force
            }
            return
          }
          foreach($path in @($library,$staged,$next,[IO.Path]::GetDirectoryName($replay))){$null=[IO.Directory]::CreateDirectory($path)}
          [IO.File]::WriteAllText($source,'candidate')
          [IO.File]::WriteAllText($borrowed,'borrowed')
          [IO.File]::WriteAllText((Join-Path $staged $fixture),'borrowed')
          $preparationSource=Join-Path $staged $preparation
          $preparationTarget=Join-Path $library $preparation
          [IO.File]::WriteAllText($preparationSource,'prepared empty history')
          $preparationIdentity=Get-MIRImmutableInputFileIdentity $preparationSource
          [IO.File]::WriteAllText($control,'original-controls')
          [IO.File]::WriteAllText($published,'published')
          [IO.File]::WriteAllText($replay,'replay')
          $publishedIdentity=Get-MIRImmutableInputFileIdentity $published
          $replayIdentity=Get-MIRImmutableInputFileIdentity $replay
          $identity=Get-MIRImmutableInputFileIdentity $source
          $borrowedIdentity=Get-MIRImmutableInputFileIdentity $borrowed
          $env:MIR_ARCHIVE_LEASE_TEST_CHILD='1'
          try { & pwsh -NoProfile -NonInteractive -File $PSCommandPath }
          finally { Remove-Item Env:MIR_ARCHIVE_LEASE_TEST_CHILD }
          if (!(Test-Path -LiteralPath $journal) -or (Test-Path -LiteralPath $source) -or
              (Get-MIRImmutableInputFileIdentity $target) -cne $identity -or [IO.File]::ReadAllText($control) -cne 'live-controls') {
            throw 'child did not leave installed archives and controls'
          }
          if ((Test-Path -LiteralPath $preparationSource) -or
              (Get-MIRImmutableInputFileIdentity $preparationTarget) -cne $preparationIdentity) {
            throw 'preparation helper was not staged under the durable lease'
          }
          if ((Get-MIRImmutableInputFileIdentity $published) -cne $replayIdentity -or
              (Get-MIRImmutableInputFileIdentity $replay) -cne $publishedIdentity -or
              !(Get-MIRNativeArchiveLeaseRecord -Path $journal).Contains('menu_replay')) {throw 'child did not journal the live replay swap'}
          $nextSource=Join-Path $next $fixture
          [IO.File]::WriteAllText($nextSource,'borrowed')
          $sources=@(@{file_name=$fixture;source_path=$nextSource;sha256=(Get-MIRImmutableInputSha256 $nextSource);original_sha256=(Get-MIRImmutableInputSha256 $borrowed)})
          $displaced=Join-Path $root 'displaced.zip'
          [IO.File]::Move($target,$displaced)
          [IO.File]::WriteAllText($target,'candidate')
          $refused=$false
          try { $null=Start-MIRNativeArchiveLease -LibraryDirectory $library -OutputRoot $next -ArchiveSources $sources -MoveStagedArchives }
          catch { $refused=$_.Exception.Message -match '\[mir-native-archive-lease-target-changed\]' }
          if(!$refused -or !(Test-Path -LiteralPath $journal) -or [IO.File]::ReadAllText($target) -cne 'candidate') {throw 'changed inode was not preserved'}
          [IO.File]::Delete($target)
          [IO.File]::Move($displaced,$target)
          [IO.File]::Move($published,$displaced)
          [IO.File]::WriteAllText($published,'replay')
          $refused=$false
          try { $null=Start-MIRNativeArchiveLease -LibraryDirectory $library -OutputRoot $next -ArchiveSources $sources -MoveStagedArchives }
          catch { $refused=$_.Exception.Message -match '\[mir-native-archive-replay-changed\]' }
          if(!$refused -or !(Test-Path -LiteralPath $journal) -or [IO.File]::ReadAllText($published) -cne 'replay' -or
             (Get-MIRImmutableInputFileIdentity $replay) -cne $publishedIdentity) {throw 'changed replay inode was not preserved'}
          [IO.File]::Delete($published)
          [IO.File]::Move($displaced,$published)
          $lease=Start-MIRNativeArchiveLease -LibraryDirectory $library -OutputRoot $next -ArchiveSources $sources -MoveStagedArchives
          if ($lease.library_lock.SafeFileHandle.IsClosed -or (Test-Path -LiteralPath $target) -or
              (Get-MIRImmutableInputFileIdentity $source) -cne $identity -or
              (Get-MIRImmutableInputFileIdentity $published) -cne $publishedIdentity -or
              (Get-MIRImmutableInputFileIdentity $replay) -cne $replayIdentity -or
              [IO.File]::ReadAllText($control) -cne 'original-controls' -or
              !(Test-Path -LiteralPath (Join-Path $staged 'direct-library-archive-lease-receipt.json'))) {
            throw 'next lease did not restore stale archives and controls'
          }
          if ((Test-Path -LiteralPath $preparationTarget) -or
              (Get-MIRImmutableInputFileIdentity $preparationSource) -cne $preparationIdentity) {
            throw 'stale lease did not return the preparation helper inode'
          }
          $nextReplay=Join-Path $next $publishedName
          [IO.File]::WriteAllText($nextReplay,'replay')
          $nextReplayIdentity=Get-MIRImmutableInputFileIdentity $nextReplay
          $live=$metadata+@{path=$published;sha256=(Get-MIRImmutableInputSha256 $published)}
          $inputReplay=$metadata+@{path=$nextReplay;sha256=(Get-MIRImmutableInputSha256 $nextReplay)}
          $outside=Join-Path $root $publishedName
          [IO.File]::WriteAllText($outside,'replay')
          $outsideIdentity=Get-MIRImmutableInputFileIdentity $outside
          $unownedReplay=$metadata+@{path=$outside;sha256=(Get-MIRImmutableInputSha256 $outside)}
          $outsideRejected=$false
          try {
            $null=Invoke-MIR5MenuReplaySwap -LibraryDirectory $library -LibraryLock $lease.library_lock -Published $live -Replay $unownedReplay -RecordRoot $root -Action {throw 'replay outside the staged lease ran'}
          } catch {
            if ($_.Exception.Message -notmatch '\[mir5-menu-lease-replay-source\]') {throw}
            $outsideRejected=$true
          }
          if (!$outsideRejected -or (Get-MIRImmutableInputFileIdentity $outside) -cne $outsideIdentity -or
              (Get-MIRImmutableInputFileIdentity $published) -cne $publishedIdentity -or (Get-MIRNativeArchiveLeaseRecord -Path $journal).Contains('menu_replay')) {
            throw 'outside replay refusal changed archive custody'
          }
          $observe={ [IO.File]::ReadAllText($published) }.GetNewClosure()
          $swap=Invoke-MIR5MenuReplaySwap -LibraryDirectory $library -LibraryLock $lease.library_lock -Published $live -Replay $inputReplay -RecordRoot $root -Action $observe
          if ($swap.sample -cne 'replay' -or !$swap.swap.restored -or (Get-MIRNativeArchiveLeaseRecord -Path $journal).Contains('menu_replay') -or
              (Get-MIRImmutableInputFileIdentity $published) -cne $publishedIdentity -or
              (Get-MIRImmutableInputFileIdentity $nextReplay) -cne $nextReplayIdentity) {throw 'normal swap did not clear its lease record and restore both archives'}
          $null=Complete-MIRNativeArchiveLease $lease
          if ((Test-Path -LiteralPath $journal) -or !$lease.library_lock.SafeFileHandle.IsClosed -or
              (Get-MIRImmutableInputFileIdentity $borrowed) -cne $borrowedIdentity) {throw 'normal closeout changed a borrowed archive'}
          # A capture borrows the staged lease lock for its activation. Do not
          # remove its selected archive when activation restoration refuses.
          $guardStage=Join-Path $root 'guard-stage'
          $null=[IO.Directory]::CreateDirectory($guardStage)
          $foreignName='third-party-preparation_0.1.2.zip'
          $foreign=Join-Path $guardStage $foreignName
          [IO.File]::WriteAllText($foreign,'foreign archive')
          $foreignIdentity=Get-MIRImmutableInputFileIdentity $foreign
          $foreignRefused=$false
          try { $null=Start-MIRNativeArchiveLease -LibraryDirectory $library -OutputRoot $guardStage -ArchiveSources @(@{file_name=$foreignName;source_path=$foreign;sha256=(Get-MIRImmutableInputSha256 $foreign)}) -MoveStagedArchives }
          catch { $foreignRefused=$_.Exception.Message -match '\[mir-native-archive-lease-staged-members\]' }
          if (!$foreignRefused -or (Test-Path -LiteralPath (Join-Path $library $foreignName)) -or
              (Get-MIRImmutableInputFileIdentity $foreign) -cne $foreignIdentity -or (Test-Path -LiteralPath $journal)) {
            throw 'foreign staged archive was not refused without changes'
          }
          $guardSource=Join-Path $guardStage $name
          [IO.File]::WriteAllText($guardSource,'guard-candidate')
          $guardLease=Start-MIRNativeArchiveLease -LibraryDirectory $library -OutputRoot $guardStage -ArchiveSources @(@{file_name=$name;source_path=$guardSource;sha256=(Get-MIRImmutableInputSha256 $guardSource)}) -MoveStagedArchives
          $activationJournal=Join-Path $library '.mir-active-profile.json'
          [IO.File]::WriteAllText($activationJournal,'unrestored controls sentinel')
          $activationRefused=$false
          try { $null=Complete-MIRNativeArchiveLease $guardLease }
          catch { $activationRefused=$_.Exception.Message -match '\[mir-native-archive-lease-activation-unrestored\]' }
          if (!$activationRefused -or !(Test-Path -LiteralPath $journal) -or !(Test-Path -LiteralPath $activationJournal) -or
              [IO.File]::ReadAllText($target) -cne 'guard-candidate' -or (Test-Path -LiteralPath $guardSource) -or
              !$guardLease.library_lock.SafeFileHandle.IsClosed) {throw 'unrestored capture activation lost its archive or durable recovery'}
        '''
        temporary_parent = ROOT / "build" / "tmp"
        temporary_parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="mir5-staged-archive-lease-", dir=temporary_parent) as work:
            control = Path(work) / "lease-recovery.ps1"
            control.write_text(script, encoding="utf-8")
            result = subprocess.run(
                ["pwsh", "-NoLogo", "-NoProfile", "-NonInteractive", "-File", str(control)],
                capture_output=True, text=True, timeout=30,
                env=dict(os.environ, MIR_TEST_ARCHIVE_LEASE=str(ROOT / "tools/lib/compatibility/NativeArchiveLease.ps1"),
                         MIR_TEST_MENU_COMMAND=str(ROOT / "tools/Invoke-MenuComparison.ps1"),
                         MIR_TEST_WORK=work), check=False,
            )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_standalone_f210_api_consumers_project_exact_runtime_members_through_the_real_archive_guard(self):
        script = r'''
          $ErrorActionPreference='Stop'; Set-StrictMode -Version Latest
          function Get-MIRImmutableInputSha256([string]$Path){(Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToUpperInvariant()}
          . $env:MIR_TEST_LIBRARY_ACTIVATION
          $tokens=$null;$errors=$null
          $ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_WRAPPER,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw $errors[0].Message}
          function Assert-Session([bool]$Condition,[string]$Message){if(-not$Condition){throw $Message}}
          foreach($name in @('Get-StandaloneF210ApiConsumerRawGitMemberBytes','New-StandaloneF210ApiConsumerSourceProjection','Get-StandaloneIdentityFixtureSources')){
            $node=@($ast.FindAll({param($candidate) $candidate -is [Management.Automation.Language.FunctionDefinitionAst] -and $candidate.Name -ceq $name},$true))
            if($node.Count-ne1){throw "standalone API projection function is absent or ambiguous: $name"}
            Invoke-Expression $node[0].Extent.Text
          }
          function New-SourceArchive([string]$Library,[string]$RepoRoot,[string]$Revision,[string]$FixtureName,[string[]]$Members,[switch]$ReformattedInfo,[switch]$MutatedInfo,[switch]$DuplicatedInfo){
            $info=[Text.Encoding]::UTF8.GetString((Get-StandaloneF210ApiConsumerRawGitMemberBytes -RepoRoot $RepoRoot -SourceRevision $Revision -FixtureName $FixtureName -Member 'info.json'))|ConvertFrom-Json -AsHashtable
            $archive=Join-Path $Library ($info.name+'_'+$info.version+'.zip')
            $stream=[IO.File]::Open($archive,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
            try{
              $zip=[IO.Compression.ZipArchive]::new($stream,[IO.Compression.ZipArchiveMode]::Create,$false)
              try{foreach($name in $Members){$entry=$zip.CreateEntry($info.name+'_'+$info.version+'/'+$name,[IO.Compression.CompressionLevel]::Optimal);$entryStream=$entry.Open();try{$raw=Get-StandaloneF210ApiConsumerRawGitMemberBytes -RepoRoot $RepoRoot -SourceRevision $Revision -FixtureName $FixtureName -Member $name;if($name-ceq'info.json'-and($ReformattedInfo-or$MutatedInfo)){$memberInfo=[Text.Encoding]::UTF8.GetString($raw)|ConvertFrom-Json -AsHashtable;if($MutatedInfo){$memberInfo.factorio_version='2.0'};$raw=[Text.Encoding]::UTF8.GetBytes(($memberInfo|ConvertTo-Json -Depth 16)+[Environment]::NewLine)};if($name-ceq'info.json'-and$DuplicatedInfo){$text=[Text.Encoding]::UTF8.GetString($raw);$text=$text.Replace('"factorio_version": "2.1",','"factorio_version": "2.1",'+[Environment]::NewLine+'  "factorio_version": "2.1",');$raw=[Text.Encoding]::UTF8.GetBytes($text)};$entryStream.Write($raw,0,$raw.Length)}finally{$entryStream.Dispose()}}}finally{$zip.Dispose()}
            }finally{$stream.Dispose()}
            return $archive
          }
          $root=$env:MIR_TEST_WORK;$repo=$env:MIR_TEST_REPO;$revision=@(& git -C $repo rev-parse --verify 'HEAD^{commit}');if($LASTEXITCODE-ne0-or$revision.Count-ne1){throw 'test source revision is unavailable'};$library=Join-Path $root 'library';$null=New-Item -ItemType Directory -Path $library
          $alphaSource=Join-Path $repo 'tests/fixtures/api-alpha';$betaSource=Join-Path $repo 'tests/fixtures/api-beta'
          $alphaArchive=New-SourceArchive -Library $library -RepoRoot $repo -Revision $revision[0] -FixtureName 'mir-fixture-mir5-api-alpha' -Members @('control.lua','data.lua','graphics/icon.png','info.json')
          $betaArchive=New-SourceArchive -Library $library -RepoRoot $repo -Revision $revision[0] -FixtureName 'mir-fixture-mir5-api-beta' -Members @('control.lua','data-final-fixes.lua','graphics/icon.png','info.json') -ReformattedInfo
          $alpha=New-StandaloneF210ApiConsumerSourceProjection -RepoRoot $repo -ArchiveLibrary $library -OutputRoot (Join-Path $root 'alpha') -FixtureName 'mir-fixture-mir5-api-alpha' -ExpectedArchiveSha256 (Get-MIRImmutableInputSha256 $alphaArchive) -SourceRevision $revision[0]
          $beta=New-StandaloneF210ApiConsumerSourceProjection -RepoRoot $repo -ArchiveLibrary $library -OutputRoot (Join-Path $root 'beta') -FixtureName 'mir-fixture-mir5-api-beta' -ExpectedArchiveSha256 (Get-MIRImmutableInputSha256 $betaArchive) -SourceRevision $revision[0]
          if(
            $alpha.members.Count -ne 4 -or
            $beta.members.Count -ne 4 -or
            (@($alpha.members.path) -contains 'info-f200.json') -or
            (@($beta.members.path) -contains 'info-f200.json')
          ){throw 'standalone API runtime projection member set differs'}
          Assert-MIRLibraryFixtureArchive -Archive $alpha.archive -SourceDirectory $alpha.source
          Assert-MIRLibraryFixtureArchive -Archive $beta.archive -SourceDirectory $beta.source
          $sourceInfoBytes=(Get-Item -LiteralPath (Join-Path $beta.source 'info.json')).Length;$archiveInfo=[IO.Compression.ZipFile]::OpenRead($beta.archive);try{$entry=$archiveInfo.GetEntry('mir-fixture-mir5-api-beta_0.1.0/info.json');if($null-eq$entry-or$entry.Length-eq$sourceInfoBytes){throw 'test archive did not reformat fixture metadata'}}finally{$archiveInfo.Dispose()}
          $mutatedLibrary=Join-Path $root 'mutated-metadata-library';$null=New-Item -ItemType Directory -Path $mutatedLibrary;$mutatedArchive=New-SourceArchive -Library $mutatedLibrary -RepoRoot $repo -Revision $revision[0] -FixtureName 'mir-fixture-mir5-api-beta' -Members @('control.lua','data-final-fixes.lua','graphics/icon.png','info.json') -MutatedInfo
          $metadataRejected=$false;try{Assert-MIRLibraryFixtureArchive -Archive $mutatedArchive -SourceDirectory $beta.source}catch{$metadataRejected=$_.Exception.Message.Contains('[mir-library-fixture-metadata] info.json');if(-not$metadataRejected){throw}}
          if(-not$metadataRejected){throw 'archive metadata drift was accepted'}
          $duplicateLibrary=Join-Path $root 'duplicate-metadata-library';$null=New-Item -ItemType Directory -Path $duplicateLibrary;$duplicateArchive=New-SourceArchive -Library $duplicateLibrary -RepoRoot $repo -Revision $revision[0] -FixtureName 'mir-fixture-mir5-api-beta' -Members @('control.lua','data-final-fixes.lua','graphics/icon.png','info.json') -DuplicatedInfo
          $duplicateRejected=$false;try{Assert-MIRLibraryFixtureArchive -Archive $duplicateArchive -SourceDirectory $beta.source}catch{$duplicateRejected=$_.Exception.Message.Contains('[mir-library-fixture-metadata] info.json');if(-not$duplicateRejected){throw}}
          if(-not$duplicateRejected){throw 'duplicate archive metadata keys were accepted'}
          $canonicalLibrary=Join-Path $repo 'tests/fixtures/library-multiplayer';$canonicalObserver=Join-Path $repo 'tests/fixtures/active-mods-observer'
          $sources=@(Get-StandaloneIdentityFixtureSources -Sources @($canonicalLibrary,$canonicalObserver,$alphaSource,$betaSource) -LibraryFixtureSource $canonicalLibrary -StagedLibraryFixtureSource $canonicalLibrary -StagedObserverSource $canonicalObserver -RepoRoot $repo -StagedApiConsumerSources @{'mir-fixture-mir5-api-alpha'=$alpha.source;'mir-fixture-mir5-api-beta'=$beta.source})
          if($sources.Count-ne4-or$sources[2]-ine$alpha.source-or$sources[3]-ine$beta.source){throw 'standalone API consumer sources were not projected through the actual source binder'}
          function Assert-Rejects([string]$Name,[scriptblock]$Block){$rejected=$false;try{&$Block}catch{$rejected=$true};if(-not$rejected){throw "standalone API projection accepted opponent: $Name"}}
          Assert-Rejects 'unprojected API object' {Get-StandaloneIdentityFixtureSources -Sources @($canonicalLibrary,$canonicalObserver,$alphaSource,$betaSource) -LibraryFixtureSource $canonicalLibrary -StagedLibraryFixtureSource $canonicalLibrary -StagedObserverSource $canonicalObserver -RepoRoot $repo -StagedApiConsumerSources @{'mir-fixture-mir5-api-alpha'=$alpha;'mir-fixture-mir5-api-beta'=$beta}|Out-Null}
          $extraRepo=Join-Path $root 'extra-repository';$extraSource=Join-Path $extraRepo 'tests/fixtures/api-alpha';$null=New-Item -ItemType Directory -Path (Split-Path -Parent $extraSource) -Force;Copy-Item -LiteralPath $alphaSource -Destination $extraSource -Recurse;[IO.File]::WriteAllText((Join-Path $extraSource 'extra.lua'),'return {}',[Text.UTF8Encoding]::new($false))
          Assert-Rejects 'extra runtime member' {New-StandaloneF210ApiConsumerSourceProjection -RepoRoot $extraRepo -ArchiveLibrary $library -OutputRoot (Join-Path $root 'extra-output') -FixtureName 'mir-fixture-mir5-api-alpha' -ExpectedArchiveSha256 (Get-MIRImmutableInputSha256 $alphaArchive) -SourceRevision $revision[0]|Out-Null}
          $driftRepo=Join-Path $root 'drift-repository';$driftSource=Join-Path $driftRepo 'tests/fixtures/api-beta';$null=New-Item -ItemType Directory -Path (Split-Path -Parent $driftSource) -Force;Copy-Item -LiteralPath $betaSource -Destination $driftSource -Recurse;$driftInfo=Get-Content -LiteralPath (Join-Path $driftSource 'info.json') -Raw|ConvertFrom-Json -AsHashtable;$driftInfo.factorio_version='2.0';[IO.File]::WriteAllText((Join-Path $driftSource 'info.json'),($driftInfo|ConvertTo-Json -Depth 8)+[Environment]::NewLine,[Text.UTF8Encoding]::new($false))
          Assert-Rejects 'F210 metadata drift' {New-StandaloneF210ApiConsumerSourceProjection -RepoRoot $driftRepo -ArchiveLibrary $library -OutputRoot (Join-Path $root 'drift-output') -FixtureName 'mir-fixture-mir5-api-beta' -ExpectedArchiveSha256 (Get-MIRImmutableInputSha256 $betaArchive) -SourceRevision $revision[0]|Out-Null}
          Assert-Rejects 'stale beta archive' {New-StandaloneF210ApiConsumerSourceProjection -RepoRoot $repo -ArchiveLibrary $library -OutputRoot (Join-Path $root 'stale-output') -FixtureName 'mir-fixture-mir5-api-beta' -ExpectedArchiveSha256 ('A'*64) -SourceRevision $revision[0]|Out-Null}
          'PASS standalone API runtime projections and archive guards'
        '''
        with tempfile.TemporaryDirectory(prefix="mir5-standalone-api-projection-") as work:
            result = subprocess.run(
                ["pwsh", "-NoLogo", "-NoProfile", "-Command", script], capture_output=True, text=True,
                env=dict(os.environ, MIR_TEST_WRAPPER=str(WRAPPER), MIR_TEST_REPO=str(ROOT), MIR_TEST_WORK=work,
                         MIR_TEST_LIBRARY_ACTIVATION=str(ROOT / "tools/lib/compatibility/LibraryActivation.ps1")), check=False,
            )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_standalone_f210_api_consumers_project_selected_raw_git_bytes_despite_crlf_worktree(self):
        script = r'''
          $ErrorActionPreference='Stop'; Set-StrictMode -Version Latest
          function Get-MIRImmutableInputSha256([string]$Path){(Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToUpperInvariant()}
          function Assert-Session([bool]$Condition,[string]$Message){if(-not$Condition){throw $Message}}
          function Assert-Rejects([string]$Name,[scriptblock]$Block){$rejected=$false;try{&$Block}catch{$rejected=$true};if(-not$rejected){throw "raw Git projection accepted opponent: $Name"}}
          function Get-GitBytes([string]$Repo,[string]$Revision,[string]$Path){
            $start=[Diagnostics.ProcessStartInfo]::new();$start.FileName='git';$start.UseShellExecute=$false;$start.RedirectStandardOutput=$true;$start.RedirectStandardError=$true
            foreach($argument in @('-C',$Repo,'show',($Revision+':'+$Path))){$null=$start.ArgumentList.Add($argument)}
            $process=[Diagnostics.Process]::new();$process.StartInfo=$start;if(-not$process.Start()){throw "raw Git test read did not start: $Path"}
            $output=[IO.MemoryStream]::new();try{$process.StandardOutput.BaseStream.CopyTo($output);$null=$process.StandardError.ReadToEnd();$process.WaitForExit();if($process.ExitCode-ne0){throw "raw Git test member is absent: $Path"}}finally{$process.Dispose()}
            return ,$output.ToArray()
          }
          $tokens=$null;$errors=$null;$ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_WRAPPER,[ref]$tokens,[ref]$errors);if($errors.Count){throw $errors[0].Message}
          . $env:MIR_TEST_LIBRARY_ACTIVATION
          foreach($name in @('Resolve-StandaloneF210ApiConsumerSourceRevision','Get-StandaloneF210NativeFixtureGitMembers','Get-StandaloneF210NativeFixtureRawGitMemberBytes','Get-StandaloneF210ApiConsumerRawGitMemberBytes','New-StandaloneF210LibraryFixtureSourceProjection','New-StandaloneIdentityObserverSourceProjection','New-StandaloneF210ApiConsumerSourceProjection')){
            $node=@($ast.FindAll({param($candidate) $candidate -is [Management.Automation.Language.FunctionDefinitionAst] -and $candidate.Name -ceq $name},$true));if($node.Count-ne1){throw "raw Git projection function is absent or ambiguous: $name"};Invoke-Expression $node[0].Extent.Text
          }
          $root=$env:MIR_TEST_WORK;$repo=$env:MIR_TEST_REPO;$sourceRevision=@(& git -C $repo rev-parse --verify 'HEAD^{commit}');if($LASTEXITCODE-ne0-or$sourceRevision.Count-ne1){throw 'source test revision is unavailable'}
          $fixtures=@{
            'api-alpha'=@('control.lua','data.lua','graphics/icon.png','info.json','info-f200.json')
            'api-beta'=@('control.lua','data-final-fixes.lua','graphics/icon.png','info.json','info-f200.json')
            'library-multiplayer'=@('README.md','control.lua','info-f210-current-517-responsive.json','info-f210-current-517.json','info-f210-private-credits.json','info-f210-space-age.json','info-f210.json','info.json','settings-updates.lua')
            'active-mods-observer'=@('data-final-fixes.lua','info-f200.json','info.json')
          }
          function New-FixtureGitRepository([string]$Destination,[scriptblock]$Mutation){
            foreach($fixture in $fixtures.Keys){foreach($member in $fixtures[$fixture]){$destinationPath=Join-Path $Destination ('tests/fixtures/'+$fixture+'/'+$member);$null=New-Item -ItemType Directory -Path (Split-Path -Parent $destinationPath) -Force;[IO.File]::WriteAllBytes($destinationPath,(Get-GitBytes $repo $sourceRevision[0] ('tests/fixtures/'+$fixture+'/'+$member)))}}
            if($null-ne$Mutation){&$Mutation $Destination}
            & git -C $Destination init --quiet;if($LASTEXITCODE-ne0){throw 'temporary fixture repository initialization failed'}
            & git -C $Destination add tests;if($LASTEXITCODE-ne0){throw 'temporary fixture repository add failed'}
            & git -C $Destination -c user.name=MIRFixtureTest -c user.email=mir-fixture-test@example.invalid commit --quiet -m fixture;if($LASTEXITCODE-ne0){throw 'temporary fixture repository commit failed'}
            $revision=@(& git -C $Destination rev-parse --verify 'HEAD^{commit}');if($LASTEXITCODE-ne0-or$revision.Count-ne1){throw 'temporary fixture revision is unavailable'}
            return [string]$revision[0]
          }
          function New-GitSourceArchive([string]$RepoRoot,[string]$Revision,[string]$Library,[string]$FixtureName){
            $shortName=if($FixtureName-ceq'mir-fixture-mir5-api-alpha'){'api-alpha'}else{'api-beta'}
            $members=if($shortName-ceq'api-alpha'){@('control.lua','data.lua','graphics/icon.png','info.json')}else{@('control.lua','data-final-fixes.lua','graphics/icon.png','info.json')}
            $info=[Text.Encoding]::UTF8.GetString((Get-GitBytes $RepoRoot $Revision ('tests/fixtures/'+$shortName+'/info.json')))|ConvertFrom-Json -AsHashtable
            $archive=Join-Path $Library ($info.name+'_'+$info.version+'.zip');$stream=[IO.File]::Open($archive,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
            try{$zip=[IO.Compression.ZipArchive]::new($stream,[IO.Compression.ZipArchiveMode]::Create,$false);try{foreach($member in $members){$entry=$zip.CreateEntry($info.name+'_'+$info.version+'/'+$member,[IO.Compression.CompressionLevel]::Optimal);$entryStream=$entry.Open();try{$raw=Get-GitBytes $RepoRoot $Revision ('tests/fixtures/'+$shortName+'/'+$member);$entryStream.Write($raw,0,$raw.Length)}finally{$entryStream.Dispose()}}}finally{$zip.Dispose()}}finally{$stream.Dispose()}
            return $archive
          }
          function Convert-TextMembersToCrlf([string]$RepoRoot){
            foreach($fixture in $fixtures.Keys){foreach($member in $fixtures[$fixture]){if($member-notmatch'\.(lua|json)$'){continue};$path=Join-Path $RepoRoot ('tests/fixtures/'+$fixture+'/'+$member);$text=[Text.Encoding]::UTF8.GetString([IO.File]::ReadAllBytes($path));if($text.Contains("`r")){throw "fixture source was not raw LF: $fixture/$member"};[IO.File]::WriteAllText($path,$text.Replace("`n","`r`n"),[Text.UTF8Encoding]::new($false))}}
          }
          function New-SourceArchive([string]$Library,[string]$Source,[string[]]$Members){
            $info=Get-Content -LiteralPath (Join-Path $Source 'info.json') -Raw|ConvertFrom-Json -AsHashtable
            $archive=Join-Path $Library ($info.name+'_'+$info.version+'.zip');$stream=[IO.File]::Open($archive,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
            try{$zip=[IO.Compression.ZipArchive]::new($stream,[IO.Compression.ZipArchiveMode]::Create,$false);try{foreach($member in $Members){$entry=$zip.CreateEntry($info.name+'_'+$info.version+'/'+$member,[IO.Compression.CompressionLevel]::Optimal);$entryStream=$entry.Open();$input=[IO.File]::OpenRead((Join-Path $Source $member));try{$input.CopyTo($entryStream)}finally{$input.Dispose();$entryStream.Dispose()}}}finally{$zip.Dispose()}}finally{$stream.Dispose()}
            return $archive
          }
          $baselineRepo=Join-Path $root 'baseline-repository';$baselineRevision=New-FixtureGitRepository $baselineRepo $null
          $resolvedRevision=Resolve-StandaloneF210ApiConsumerSourceRevision -RepoRoot $baselineRepo;if($resolvedRevision-cne$baselineRevision){throw 'API consumers did not resolve one committed source revision'}
          $library=Join-Path $root 'library';$null=New-Item -ItemType Directory -Path $library
          $alphaArchive=New-GitSourceArchive $baselineRepo $baselineRevision $library 'mir-fixture-mir5-api-alpha';$betaArchive=New-GitSourceArchive $baselineRepo $baselineRevision $library 'mir-fixture-mir5-api-beta'
          Convert-TextMembersToCrlf $baselineRepo
          $legacy=Join-Path $root 'legacy-working-tree-alpha';$null=New-Item -ItemType Directory -Path $legacy
          foreach($member in @('control.lua','data.lua','graphics/icon.png','info.json')){$destination=Join-Path $legacy $member;$null=New-Item -ItemType Directory -Path (Split-Path -Parent $destination) -Force;[IO.File]::Copy((Join-Path $baselineRepo ('tests/fixtures/api-alpha/'+$member)),$destination,$false)}
          Assert-Rejects 'legacy CRLF working-tree projection' {Assert-MIRLibraryFixtureArchive -Archive $alphaArchive -SourceDirectory $legacy}
          $alpha=New-StandaloneF210ApiConsumerSourceProjection -RepoRoot $baselineRepo -ArchiveLibrary $library -OutputRoot (Join-Path $root 'alpha') -FixtureName 'mir-fixture-mir5-api-alpha' -ExpectedArchiveSha256 (Get-FileHash -LiteralPath $alphaArchive -Algorithm SHA256).Hash -SourceRevision $resolvedRevision
          $beta=New-StandaloneF210ApiConsumerSourceProjection -RepoRoot $baselineRepo -ArchiveLibrary $library -OutputRoot (Join-Path $root 'beta') -FixtureName 'mir-fixture-mir5-api-beta' -ExpectedArchiveSha256 (Get-FileHash -LiteralPath $betaArchive -Algorithm SHA256).Hash -SourceRevision $resolvedRevision
          foreach($fixture in @($alpha,$beta)){if($fixture.source_revision-cne$resolvedRevision-or$fixture.members.Count-ne4){throw 'raw Git projection did not retain its selected source revision and four runtime members'};Assert-MIRLibraryFixtureArchive -Archive $fixture.archive -SourceDirectory $fixture.source}
          foreach($fixtureSpec in @(@{name='mir-fixture-mir5-api-alpha';short='api-alpha';projection=$alpha},@{name='mir-fixture-mir5-api-beta';short='api-beta';projection=$beta})){foreach($member in $fixtureSpec.projection.members){$expected=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData((Get-GitBytes $baselineRepo $resolvedRevision ('tests/fixtures/'+$fixtureSpec.short+'/'+$member.path))));$actual=(Get-FileHash -LiteralPath (Join-Path $fixtureSpec.projection.source $member.path) -Algorithm SHA256).Hash.ToUpperInvariant();if($actual-cne$expected){throw "raw Git member bytes differ: $($fixtureSpec.short)/$($member.path)"}}}
          $libraryProjection=New-StandaloneF210LibraryFixtureSourceProjection -RepoRoot $baselineRepo -OutputRoot (Join-Path $root 'library-fixture') -SourceRevision $resolvedRevision
          $libraryArchive=New-SourceArchive -Library $library -Source $libraryProjection.source -Members @('control.lua','info.json','settings-updates.lua')
          Assert-MIRLibraryFixtureArchive -Archive $libraryArchive -SourceDirectory $libraryProjection.source
          if($libraryProjection.source_revision-cne$resolvedRevision-or$libraryProjection.members.Count-ne3){throw 'Library projection did not retain the selected raw Git revision and exact runtime members'}
          $legacyLibrary=Join-Path $root 'legacy-library-crlf';$null=New-Item -ItemType Directory -Path $legacyLibrary
          foreach($member in @(@{source='control.lua';destination='control.lua'},@{source='settings-updates.lua';destination='settings-updates.lua'},@{source='info-f210.json';destination='info.json'})){[IO.File]::Copy((Join-Path $baselineRepo ('tests/fixtures/library-multiplayer/'+$member.source)),(Join-Path $legacyLibrary $member.destination),$false)}
          Assert-Rejects 'legacy CRLF Library worktree projection' {Assert-MIRLibraryFixtureArchive -Archive $libraryArchive -SourceDirectory $legacyLibrary}
          foreach($member in $libraryProjection.members){$sourceName=[string]$member.source;$expected=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData((Get-GitBytes $baselineRepo $resolvedRevision ('tests/fixtures/library-multiplayer/'+$sourceName))));$actual=(Get-FileHash -LiteralPath (Join-Path $libraryProjection.source $member.path) -Algorithm SHA256).Hash.ToUpperInvariant();if($actual-cne$expected){throw "raw Git member bytes differ: library-multiplayer/$($member.path)"}}
          $observerSource=Join-Path $root 'observer-raw';$null=New-Item -ItemType Directory -Path $observerSource
          foreach($member in @('data-final-fixes.lua','info.json')){[IO.File]::WriteAllBytes((Join-Path $observerSource $member),(Get-StandaloneF210NativeFixtureRawGitMemberBytes -RepoRoot $baselineRepo -SourceRevision $resolvedRevision -FixtureDirectory 'active-mods-observer' -Member $member))}
          $observerArchive=New-SourceArchive -Library $library -Source $observerSource -Members @('data-final-fixes.lua','info.json')
          $observer=New-StandaloneIdentityObserverSourceProjection -RepoRoot $baselineRepo -ArchiveLibrary $library -OutputRoot (Join-Path $root 'observer-fixture') -SourceRevision $resolvedRevision -ExpectedArchiveSha256 (Get-FileHash -LiteralPath $observerArchive -Algorithm SHA256).Hash
          Assert-MIRLibraryFixtureArchive -Archive $observer.archive -SourceDirectory $observer.source
          if($observer.source_revision-cne$resolvedRevision-or$observer.members.Count-ne2){throw 'observer projection did not retain the selected raw Git revision and exact runtime members'}
          $legacyObserver=Join-Path $root 'legacy-observer-crlf';$null=New-Item -ItemType Directory -Path $legacyObserver
          foreach($member in @('data-final-fixes.lua','info.json')){[IO.File]::Copy((Join-Path $baselineRepo ('tests/fixtures/active-mods-observer/'+$member)),(Join-Path $legacyObserver $member),$false)}
          Assert-Rejects 'legacy CRLF observer worktree projection' {Assert-MIRLibraryFixtureArchive -Archive $observerArchive -SourceDirectory $legacyObserver}
          foreach($member in $observer.members){$expected=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData((Get-GitBytes $baselineRepo $resolvedRevision ('tests/fixtures/active-mods-observer/'+$member.path))));$actual=(Get-FileHash -LiteralPath (Join-Path $observer.source $member.path) -Algorithm SHA256).Hash.ToUpperInvariant();if($actual-cne$expected){throw "raw Git member bytes differ: active-mods-observer/$($member.path)"}}
          $validAlphaHash=(Get-FileHash -LiteralPath $alphaArchive -Algorithm SHA256).Hash;$validBetaHash=(Get-FileHash -LiteralPath $betaArchive -Algorithm SHA256).Hash
          $tamperedRepo=Join-Path $root 'tampered-repository';$tamperedRevision=New-FixtureGitRepository $tamperedRepo {param($path)[IO.File]::AppendAllText((Join-Path $path 'tests/fixtures/api-alpha/control.lua'),'-- changed',[Text.UTF8Encoding]::new($false))}
          Assert-Rejects 'tampered committed selected member' {New-StandaloneF210ApiConsumerSourceProjection -RepoRoot $tamperedRepo -ArchiveLibrary $library -OutputRoot (Join-Path $root 'tampered-output') -FixtureName 'mir-fixture-mir5-api-alpha' -ExpectedArchiveSha256 $validAlphaHash -SourceRevision $tamperedRevision|Out-Null}
          $missingRepo=Join-Path $root 'missing-repository';$missingRevision=New-FixtureGitRepository $missingRepo {param($path)Remove-Item -LiteralPath (Join-Path $path 'tests/fixtures/api-alpha/data.lua')}
          Assert-Rejects 'missing committed runtime member' {New-StandaloneF210ApiConsumerSourceProjection -RepoRoot $missingRepo -ArchiveLibrary $library -OutputRoot (Join-Path $root 'missing-output') -FixtureName 'mir-fixture-mir5-api-alpha' -ExpectedArchiveSha256 $validAlphaHash -SourceRevision $missingRevision|Out-Null}
          $extraRepo=Join-Path $root 'extra-repository';$extraRevision=New-FixtureGitRepository $extraRepo {param($path)[IO.File]::WriteAllText((Join-Path $path 'tests/fixtures/api-beta/extra.lua'),'return {}',[Text.UTF8Encoding]::new($false))}
          Assert-Rejects 'extra committed runtime member' {New-StandaloneF210ApiConsumerSourceProjection -RepoRoot $extraRepo -ArchiveLibrary $library -OutputRoot (Join-Path $root 'extra-output') -FixtureName 'mir-fixture-mir5-api-beta' -ExpectedArchiveSha256 $validBetaHash -SourceRevision $extraRevision|Out-Null}
          $metadataRepo=Join-Path $root 'metadata-repository';$metadataRevision=New-FixtureGitRepository $metadataRepo {param($path)$metadata=Join-Path $path 'tests/fixtures/api-beta/info.json';$text=[Text.Encoding]::UTF8.GetString([IO.File]::ReadAllBytes($metadata));[IO.File]::WriteAllText($metadata,$text.Replace('"factorio_version": "2.1"','"factorio_version": "2.0"'),[Text.UTF8Encoding]::new($false))}
          Assert-Rejects 'committed F210 metadata drift' {New-StandaloneF210ApiConsumerSourceProjection -RepoRoot $metadataRepo -ArchiveLibrary $library -OutputRoot (Join-Path $root 'metadata-output') -FixtureName 'mir-fixture-mir5-api-beta' -ExpectedArchiveSha256 $validBetaHash -SourceRevision $metadataRevision|Out-Null}
          'PASS raw Git API, Library and observer projections with CRLF/tamper/membership/metadata controls'
        '''
        with tempfile.TemporaryDirectory(prefix="mir5-standalone-api-raw-git-") as work:
            result = subprocess.run(
                ["pwsh", "-NoLogo", "-NoProfile", "-Command", script], capture_output=True, text=True,
                env=dict(os.environ, MIR_TEST_WRAPPER=str(WRAPPER), MIR_TEST_REPO=str(ROOT), MIR_TEST_WORK=work,
                         MIR_TEST_LIBRARY_ACTIVATION=str(ROOT / "tools/lib/compatibility/LibraryActivation.ps1")), check=False,
            )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_standalone_identity_fixture_stage_enables_only_its_hash_bound_hidden_setting(self):
        script = r'''
          $ErrorActionPreference='Stop'; Set-StrictMode -Version Latest
          $tokens=$null;$errors=$null
          $ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_WRAPPER,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw $errors[0].Message}
          function Assert-Session([bool]$Condition,[string]$Message){if(-not $Condition){throw $Message}}
          function Assert-MIRLibraryFixtureArchive([string]$Archive,[string]$SourceDirectory){
            if(-not(Test-Path -LiteralPath $Archive -PathType Leaf)){throw 'fixture archive is absent'}
            $zip=[IO.Compression.ZipFile]::OpenRead($Archive)
            try{
              $prefix='mir-fixture-mir5-library-multiplayer_0.1.1/'
              $required=@('info.json','control.lua','settings-updates.lua','README.md')
              foreach($name in $required){if($null-eq$zip.GetEntry($prefix+$name)){throw "fixture archive member absent: $name"}}
            }finally{$zip.Dispose()}
          }
          foreach($name in @('Assert-StandaloneIdentityFixtureSource','New-StandaloneIdentityFixtureStage')){
            $node=@($ast.FindAll({param($candidate) $candidate -is [Management.Automation.Language.FunctionDefinitionAst] -and $candidate.Name -ceq $name},$true))
            if($node.Count-ne1){throw "staging function is absent or ambiguous: $name"}
            Invoke-Expression $node[0].Extent.Text
          }
          $stage=New-StandaloneIdentityFixtureStage -Sources @($env:MIR_TEST_LIBRARY_FIXTURE) -OutputRoot $env:MIR_TEST_STAGE_ROOT
          $info=Get-Content -LiteralPath (Join-Path $stage.source 'info.json') -Raw|ConvertFrom-Json -AsHashtable
          $settings=Get-Content -LiteralPath (Join-Path $stage.source 'settings-updates.lua') -Raw
          if($info.version-cne'0.1.1' -or $info.factorio_version-cne'2.1' -or $settings-notmatch'(?s)mir5-library-standalone-identity-discovery.*?default_value\s*=\s*true'){throw 'staged fixture does not bind the discovery-only setting'}
          if((Get-FileHash -LiteralPath $stage.archive -Algorithm SHA256).Hash.ToUpperInvariant()-cne$stage.sha256){throw 'staged fixture archive hash differs'}
        '''
        with tempfile.TemporaryDirectory(prefix="mir5-identity-stage-") as work:
            result = subprocess.run(
                ["pwsh", "-NoLogo", "-NoProfile", "-Command", script],
                capture_output=True, text=True,
                env=dict(os.environ, MIR_TEST_WRAPPER=str(WRAPPER), MIR_TEST_LIBRARY_FIXTURE=str(FIXTURE),
                         MIR_TEST_STAGE_ROOT=str(Path(work) / "output")),
                check=False,
            )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_standalone_identity_fixture_sources_require_the_canonical_observer_once(self):
        script = r'''
          $ErrorActionPreference='Stop'; Set-StrictMode -Version Latest
          $tokens=$null;$errors=$null
          $ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_WRAPPER,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw $errors[0].Message}
          function Assert-Session([bool]$Condition,[string]$Message){if(-not$Condition){throw $Message}}
          $node=@($ast.FindAll({param($candidate) $candidate -is [Management.Automation.Language.FunctionDefinitionAst] -and $candidate.Name -ceq 'Get-StandaloneIdentityFixtureSources'},$true))
          if($node.Count-ne1){throw 'discovery fixture-source binder is absent or ambiguous'}
          Invoke-Expression $node[0].Extent.Text
          $repo=$env:MIR_TEST_REPO
          $library=Join-Path $repo 'tests/fixtures/library-multiplayer'
          $observer=Join-Path $repo 'tests/fixtures/active-mods-observer'
          $alpha=Join-Path $repo 'tests/fixtures/api-alpha'
          $beta=Join-Path $repo 'tests/fixtures/api-beta'
          $accepted=@(Get-StandaloneIdentityFixtureSources -Sources @($library) -LibraryFixtureSource $library -StagedLibraryFixtureSource $library -StagedObserverSource $observer -RepoRoot $repo -StagedApiConsumerSources @{})
          if($accepted.Count-ne2 -or $accepted[0]-ine$library -or $accepted[1]-ine$observer){throw 'canonical observer was not appended exactly once'}
          $apiAccepted=@(Get-StandaloneIdentityFixtureSources -Sources @($library,$observer,$alpha,$beta) -LibraryFixtureSource $library -StagedLibraryFixtureSource $library -StagedObserverSource $observer -RepoRoot $repo -StagedApiConsumerSources @{'mir-fixture-mir5-api-alpha'=$alpha;'mir-fixture-mir5-api-beta'=$beta})
          if($apiAccepted.Count-ne4-or$apiAccepted[0]-ine$library-or$apiAccepted[1]-ine$observer-or$apiAccepted[2]-ine$alpha-or$apiAccepted[3]-ine$beta){throw 'standalone API consumer sources were not retained through the normal projection'}
          function Assert-Rejects([string]$Name,[scriptblock]$Block){$rejected=$false;try{&$Block}catch{$rejected=$true};if(-not$rejected){throw "discovery observer source accepted opponent: $Name"}}
          $missingRepo=Join-Path $env:MIR_TEST_WORK 'missing-repository';$null=New-Item -ItemType Directory -Path (Join-Path $missingRepo 'tests/fixtures') -Force
          Assert-Rejects 'missing canonical observer' {Get-StandaloneIdentityFixtureSources -Sources @($library) -LibraryFixtureSource $library -StagedLibraryFixtureSource $library -StagedObserverSource $observer -RepoRoot $missingRepo|Out-Null}
          $wrong=Join-Path $env:MIR_TEST_WORK 'wrong-observer';Copy-Item -LiteralPath $observer -Destination $wrong -Recurse
          Assert-Rejects 'wrong observer source' {Get-StandaloneIdentityFixtureSources -Sources @($library,$wrong) -LibraryFixtureSource $library -StagedLibraryFixtureSource $library -StagedObserverSource $observer -RepoRoot $repo|Out-Null}
          Assert-Rejects 'duplicate observer source' {Get-StandaloneIdentityFixtureSources -Sources @($library,$observer,$observer) -LibraryFixtureSource $library -StagedLibraryFixtureSource $library -StagedObserverSource $observer -RepoRoot $repo|Out-Null}
          'PASS standalone identity canonical observer source binding'
        '''
        with tempfile.TemporaryDirectory(prefix="mir5-identity-observer-") as work:
            result = subprocess.run(
                ["pwsh", "-NoLogo", "-NoProfile", "-Command", script], capture_output=True, text=True,
                env=dict(os.environ, MIR_TEST_WRAPPER=str(WRAPPER), MIR_TEST_REPO=str(ROOT), MIR_TEST_WORK=work), check=False,
            )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_standalone_identity_observer_projection_requires_hash_bound_canonical_members(self):
        script = r'''
          $ErrorActionPreference='Stop'; Set-StrictMode -Version Latest
          $tokens=$null;$errors=$null
          $ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_WRAPPER,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw $errors[0].Message}
          function Assert-Session([bool]$Condition,[string]$Message){if(-not$Condition){throw $Message}}
          function Assert-MIRLibraryFixtureArchive([string]$Archive,[string]$SourceDirectory){
            $names=@(Get-ChildItem -LiteralPath $SourceDirectory -Recurse -File|ForEach-Object {[IO.Path]::GetRelativePath($SourceDirectory,$_.FullName).Replace('\','/')}|Sort-Object)
            if(($names-join'|')-cne'data-final-fixes.lua|info.json'){throw 'projection is not the exact two-member source'}
          }
          foreach($name in @('Resolve-StandaloneF210ApiConsumerSourceRevision','Get-StandaloneF210NativeFixtureGitMembers','Get-StandaloneF210NativeFixtureRawGitMemberBytes','New-StandaloneIdentityObserverSourceProjection')){
            $node=@($ast.FindAll({param($candidate) $candidate -is [Management.Automation.Language.FunctionDefinitionAst] -and $candidate.Name -ceq $name},$true))
            if($node.Count-ne1){throw "observer projection function is absent or ambiguous: $name"}
            Invoke-Expression $node[0].Extent.Text
          }
          $repo=$env:MIR_TEST_REPO;$sourceRevision=Resolve-StandaloneF210ApiConsumerSourceRevision -RepoRoot $repo
          $library=Join-Path $env:MIR_TEST_WORK 'library';$null=New-Item -ItemType Directory -Path $library
          $canonical=Join-Path $repo 'tests/fixtures/active-mods-observer'
          $archive=Join-Path $library 'mir-fixture-mir5-active-mods-observer_0.1.0.zip'
          $stream=[IO.File]::Open($archive,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
          try {
            $zip=[IO.Compression.ZipArchive]::new($stream,[IO.Compression.ZipArchiveMode]::Create,$false)
            try {
              foreach($name in @('data-final-fixes.lua','info.json')){
                $entry=$zip.CreateEntry('mir-fixture-mir5-active-mods-observer_0.1.0/'+$name,[IO.Compression.CompressionLevel]::Optimal)
                $entryStream=$entry.Open();$bytes=Get-StandaloneF210NativeFixtureRawGitMemberBytes -RepoRoot $repo -SourceRevision $sourceRevision -FixtureDirectory 'active-mods-observer' -Member $name
                try{$entryStream.Write($bytes,0,$bytes.Length)}finally{$entryStream.Dispose()}
              }
            } finally {$zip.Dispose()}
          } finally {$stream.Dispose()}
          $hash=(Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash.ToUpperInvariant()
          $positiveRoot=Join-Path $env:MIR_TEST_WORK 'positive';$null=New-Item -ItemType Directory -Path $positiveRoot
          $projection=New-StandaloneIdentityObserverSourceProjection -RepoRoot $repo -ArchiveLibrary $library -OutputRoot $positiveRoot -SourceRevision $sourceRevision -ExpectedArchiveSha256 $hash
          if($projection.sha256-cne$hash -or $projection.alternate_metadata-cne'info-f200.json' -or $projection.members.Count-ne2){throw 'projection lost hash-bound canonical observer facts'}
          function Assert-Rejects([string]$Name,[scriptblock]$Block){$rejected=$false;try{&$Block}catch{$rejected=$true};if(-not$rejected){throw "observer projection accepted opponent: $Name"}}
          $changedRepo=Join-Path $env:MIR_TEST_WORK 'changed-repo';$changedSource=Join-Path $changedRepo 'tests/fixtures/active-mods-observer';$null=New-Item -ItemType Directory -Path (Split-Path -Parent $changedSource) -Force;Copy-Item -LiteralPath (Join-Path $repo 'tests/fixtures/active-mods-observer') -Destination $changedSource -Recurse
          [IO.File]::AppendAllText((Join-Path $changedSource 'data-final-fixes.lua'),'-- altered',[Text.UTF8Encoding]::new($false))
          Assert-Rejects 'source repository without committed members' {New-StandaloneIdentityObserverSourceProjection -RepoRoot $changedRepo -ArchiveLibrary $library -OutputRoot (Join-Path $env:MIR_TEST_WORK 'changed-output') -SourceRevision $sourceRevision -ExpectedArchiveSha256 $hash|Out-Null}
          $missingRepo=Join-Path $env:MIR_TEST_WORK 'missing-repo';$missingSource=Join-Path $missingRepo 'tests/fixtures/active-mods-observer';$null=New-Item -ItemType Directory -Path (Split-Path -Parent $missingSource) -Force;Copy-Item -LiteralPath (Join-Path $repo 'tests/fixtures/active-mods-observer') -Destination $missingSource -Recurse;Remove-Item -LiteralPath (Join-Path $missingSource 'data-final-fixes.lua') -Force
          Assert-Rejects 'source repository without committed members' {New-StandaloneIdentityObserverSourceProjection -RepoRoot $missingRepo -ArchiveLibrary $library -OutputRoot (Join-Path $env:MIR_TEST_WORK 'missing-output') -SourceRevision $sourceRevision -ExpectedArchiveSha256 $hash|Out-Null}
          $extraLibrary=Join-Path $env:MIR_TEST_WORK 'extra-library';$null=New-Item -ItemType Directory -Path $extraLibrary;$extraArchive=Join-Path $extraLibrary 'mir-fixture-mir5-active-mods-observer_0.1.0.zip';Copy-Item -LiteralPath $archive -Destination $extraArchive
          $zip=[IO.Compression.ZipFile]::Open($extraArchive,[IO.Compression.ZipArchiveMode]::Update);try{$writer=[IO.StreamWriter]::new($zip.CreateEntry('mir-fixture-mir5-active-mods-observer_0.1.0/unexpected.lua').Open());try{$writer.Write('-- unexpected')}finally{$writer.Dispose()}}finally{$zip.Dispose()}
          $extraHash=(Get-FileHash -LiteralPath $extraArchive -Algorithm SHA256).Hash
          Assert-Rejects 'extra archive member' {New-StandaloneIdentityObserverSourceProjection -RepoRoot $repo -ArchiveLibrary $extraLibrary -OutputRoot (Join-Path $env:MIR_TEST_WORK 'extra-output') -SourceRevision $sourceRevision -ExpectedArchiveSha256 $extraHash|Out-Null}
          'PASS standalone identity observer projection members'
        '''
        with tempfile.TemporaryDirectory(prefix="mir5-identity-observer-projection-") as work:
            result = subprocess.run(
                ["pwsh", "-NoLogo", "-NoProfile", "-Command", script], capture_output=True, text=True,
                env=dict(os.environ, MIR_TEST_WRAPPER=str(WRAPPER), MIR_TEST_REPO=str(ROOT), MIR_TEST_WORK=work), check=False,
            )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("A15A7D628D66953D2E0C4D4FA288F47CBF9C5678327C7EB3D23ADB5DC78331C0", WRAPPER.read_text(encoding="utf-8"))

    def test_standalone_identity_bad_preparation_result_removes_only_the_owned_archive(self):
        script = r'''
          $ErrorActionPreference='Stop'; Set-StrictMode -Version Latest
          $tokens=$null;$errors=$null
          $ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_WRAPPER,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw $errors[0].Message}
          function Assert-Session([bool]$Condition,[string]$Message){if(-not$Condition){throw $Message}}
          $node=@($ast.FindAll({param($candidate) $candidate -is [Management.Automation.Language.FunctionDefinitionAst] -and $candidate.Name -ceq 'Invoke-MultiplayerFixturePreparation'},$true))
          if($node.Count-ne1){throw 'preparation cleanup function is absent or ambiguous'}
          Invoke-Expression $node[0].Extent.Text
          $script:installed=0;$script:removed=0
          function Install-StandaloneIdentityFixtureArchive {param($Library,$Fixture)$script:installed++;[pscustomobject]@{path='owned-0.1.1.zip';sha256=$Fixture.sha256;removed=$false}}
          function Remove-StandaloneIdentityFixtureArchive {param($Install)$script:removed++;if($Install.path-ne'owned-0.1.1.zip' -or $Install.removed){throw 'cleanup targeted an unexpected archive'};$Install.removed=$true}
          $root=Join-Path $env:MIR_TEST_WORK 'bad-preparation';$null=New-Item -ItemType Directory -Path $root
          $rejected=$false
          try {
            Invoke-MultiplayerFixturePreparation -ArchiveLibrary 'library' -FactorioBin 'engine' -ProfilePath 'profile' -FixtureSources @('fixture') -ExpectedMIRArchiveSha256 ('A'*64) -FixtureCase 'library-multiplayer' -PreparationRoot (Join-Path $root 'preparation') -RepoRoot 'repo' -StandaloneIdentityDiscovery -DiscoveryFixture ([pscustomobject]@{source='staged';archive='owned';sha256=('B'*64)}) -CreateOnlyInvoker {
              param($NativeArguments)
              if(-not$NativeArguments.CreateOnly -or $NativeArguments.ActiveModsObserver-cne'mir-fixture-mir5-active-mods-observer'){throw 'mock did not receive the actual CreateOnly contract'}
              $null=New-Item -ItemType Directory -Path $NativeArguments.OutputRoot
              [IO.File]::WriteAllText((Join-Path $NativeArguments.OutputRoot 'result.json'),'{"status":"bad-preparation-result"}',[Text.UTF8Encoding]::new($false))
            }|Out-Null
          } catch {$rejected=$true}
          if(-not$rejected -or $script:installed-ne1 -or $script:removed-ne1){throw 'bad preparation result did not clean up its single owned discovery archive'}
          'PASS standalone identity bad preparation cleanup'
        '''
        with tempfile.TemporaryDirectory(prefix="mir5-identity-cleanup-") as work:
            result = subprocess.run(
                ["pwsh", "-NoLogo", "-NoProfile", "-Command", script], capture_output=True, text=True,
                env=dict(os.environ, MIR_TEST_WRAPPER=str(WRAPPER), MIR_TEST_WORK=work), check=False,
            )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_linux_preparation_uses_its_pinned_data_root_and_rejects_session_overlap(self):
        script = r'''
          $ErrorActionPreference='Stop'; Set-StrictMode -Version Latest
          $tokens=$null;$errors=$null
          $ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_WRAPPER,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw $errors[0].Message}
          $function=$ast.Find({param($node)$node-is[Management.Automation.Language.FunctionDefinitionAst]-and$node.Name-ceq'Invoke-MultiplayerFixturePreparation'},$true)
          Invoke-Expression $function.Extent.Text
          . (Join-Path $env:MIR_TEST_REPO 'tools/lib/validation/NativeProbeCommon.ps1')
          function Assert-Session([bool]$Condition,[string]$Message){if(-not$Condition){throw $Message}}
          $control=Join-Path $env:MIR_TEST_WORK 'control/preparation'
          $session=Join-Path $env:MIR_TEST_WORK 'data/session'
          $data=Join-Path $env:MIR_TEST_WORK 'data/preparation'
          $script:planData=$data;$script:createCount=0
          $borrowed=[IO.File]::Open((Join-Path $env:MIR_TEST_WORK 'borrowed.lock'),[IO.FileMode]::CreateNew,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)
          function Read-MIRLinuxWriteStorage {
            param($Path,$Sha256,$ControlRoot,$LibraryRoot,$MaxNewOutputBytes)
            if($Path-cne'preparation.json'-or$Sha256-cne('9'*64)-or$ControlRoot-cne$control-or$LibraryRoot-cne'library'-or$MaxNewOutputBytes-ne128MB){
              throw 'preparation storage binding differs'
            }
            [pscustomobject]@{roots=@([pscustomobject]@{role='data';path=$script:planData})}
          }
          $argsForPreparation=@{
            ArchiveLibrary='library';FactorioBin='engine';ProfilePath='profile';FixtureSources=@('fixture')
            ExpectedMIRArchiveSha256=('A'*64);FixtureCase='library-multiplayer';PreparationRoot=$control;RepoRoot=$env:MIR_TEST_REPO
            LinuxStoragePlanPath='preparation.json';LinuxStoragePlanSha256=('9'*64);LinuxSessionDataRoot=$session
            LibraryLock=$borrowed
            CreateOnlyInvoker={
              param($arguments)
              $script:createCount++
              if($arguments.OutputRoot-cne$control-or-not$arguments.CreateOnly-or$arguments.LinuxStoragePlanPath-cne'preparation.json'-or
                 $arguments.LinuxStoragePlanSha256-cne('9'*64)-or$arguments.MaxNewOutputMiB-ne128-or
                 -not[object]::ReferenceEquals($arguments.LibraryLock,$borrowed)){throw 'CreateOnly plan or caller-owned lock was not forwarded'}
              $seed=Join-Path $data 'write-data/saves/seed.zip'
              $null=[IO.Directory]::CreateDirectory((Split-Path -Parent $seed))
              [IO.File]::WriteAllText($seed,'seed bytes')
              $receipt=@{status='passed-private-native-runtime-load-only';seed_sha256=(Get-FileHash -LiteralPath $seed).Hash}
              $receipt | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $data 'result.json')
            }
          }
          $result=Invoke-MultiplayerFixturePreparation @argsForPreparation
          if($result.seed-cne(Join-Path $data 'write-data/saves/seed.zip')-or(Test-Path -LiteralPath $control)){
            throw 'preparation read from the wrong root'
          }
          $script:planData=Join-Path $session 'nested'
          $rejected=$false
          try {Invoke-MultiplayerFixturePreparation @argsForPreparation|Out-Null}
          catch {$rejected=$_.Exception.Message-eq'preparation and session data roots must be disjoint'}
          if(-not$rejected-or$script:createCount-ne1){throw 'overlapping roots reached CreateOnly'}
          if($borrowed.SafeFileHandle.IsClosed){throw 'preparation disposed its caller-owned lock'}
          $borrowed.Dispose()
        '''
        with tempfile.TemporaryDirectory() as work:
            result = subprocess.run(
                ["pwsh", "-NoProfile", "-Command", script], capture_output=True, text=True,
                env=dict(os.environ, MIR_TEST_WRAPPER=str(WRAPPER), MIR_TEST_REPO=str(ROOT), MIR_TEST_WORK=work),
                check=False,
            )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_standalone_identity_discovery_stops_after_the_real_pair_before_gui_work(self):
        result = self.run_case("standalone-identity-discovery", target="f210")
        self.assertTrue(result["ok"], result.get("message"))
        self.assertEqual(result["phase"], "standalone-identity-discovery-complete")
        self.assertFalse(result["screenshots"])
        self.assertEqual(result["open_calls"], 0)
        self.assertEqual(len(result["markers"]), 2)
        marker = next(item for item in result["markers"] if item["stage"] == "identity-discovery")
        self.assertEqual(marker["stage"], "identity-discovery")
        self.assertEqual(marker["status"], "passed")
        self.assertEqual(marker["ticks_after_last_join"], 120)
        self.assertFalse(marker["personal_state_checked"])
        self.assertTrue(marker["stop_before_initial_gui"])
        self.assertEqual(marker["screenshot_calls"], 0)
        self.assertEqual(
            [(item["index"], item["locale"], item["force_index"]) for item in marker["players"]],
            [(1, "en", 1), (2, "de", 1)],
        )
        self.assertEqual(len({item["name"] for item in marker["players"]}), 2)

    def test_standalone_identity_discovery_reader_requires_the_real_pair_and_zero_gui_work(self):
        script = r'''
          $ErrorActionPreference='Stop'; Set-StrictMode -Version Latest
          $tokens=$null;$errors=$null
          $ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_SESSION,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw $errors[0].Message}
          function Assert-Session([bool]$Condition,[string]$Message){if(-not $Condition){throw $Message}}
          foreach($name in @('Test-LibraryInteger','Get-StandaloneIdentityDiscoveryMarker')){
            $node=@($ast.FindAll({param($candidate) $candidate -is [Management.Automation.Language.FunctionDefinitionAst] -and $candidate.Name -ceq $name},$true))
            if($node.Count-ne1){throw "identity discovery reader is absent or ambiguous: $name"}
            Invoke-Expression $node[0].Extent.Text
          }
          function New-Marker {
            [ordered]@{case='library-multiplayer';stage='identity-discovery';status='passed';ticks_after_last_join=120
              two_connected_clients_required=$true;personal_state_checked=$false;stop_before_initial_gui=$true
              shared_force_index=1;screenshot_calls=0;players=@(
                [ordered]@{index=1;name='Actual English!?';locale='en';force_index=1},
                [ordered]@{index=2;name='Deutsch 名';locale='de';force_index=1}
              )}
          }
          $line='[MIR5_LIBRARY_STANDALONE_IDENTITY] '+((New-Marker)|ConvertTo-Json -Depth 8 -Compress)
          $accepted=Get-StandaloneIdentityDiscoveryMarker $line
          if($accepted.players.Count-ne2 -or $accepted.screenshot_calls-ne0){throw 'identity marker lost accepted bounded facts'}
          foreach($mutate in @(
            {param($row)$row.screenshot_calls=1},
            {param($row)$row.players[1].force_index=2},
            {param($row)$row.players[1].name=$row.players[0].name},
            {param($row)$row.players[0].name=''},
            {param($row)$row.personal_state_checked=$true},
            {param($row)$row.stop_before_initial_gui=$false}
          )){
            $row=New-Marker;&$mutate $row
            $candidate='[MIR5_LIBRARY_STANDALONE_IDENTITY] '+($row|ConvertTo-Json -Depth 8 -Compress)
            $rejected=$false;try{$null=Get-StandaloneIdentityDiscoveryMarker $candidate}catch{$rejected=$true}
            if(-not$rejected){throw 'identity marker accepted a discovery opponent'}
          }
        '''
        result = subprocess.run(
            ["pwsh", "-NoLogo", "-NoProfile", "-Command", script],
            capture_output=True, text=True,
            env=dict(os.environ, MIR_TEST_SESSION=str(SESSION)), check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_standalone_identity_discovery_binding_accepts_json_integer_roundtrip_only(self):
        script = r'''
          $ErrorActionPreference='Stop'; Set-StrictMode -Version Latest
          $tokens=$null;$errors=$null
          $ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_SESSION,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw $errors[0].Message}
          function Assert-Session([bool]$Condition,[string]$Message){if(-not $Condition){throw $Message}}
          foreach($name in @('Test-LibraryInteger')){
            $node=@($ast.FindAll({param($candidate) $candidate -is [Management.Automation.Language.FunctionDefinitionAst] -and $candidate.Name -ceq $name},$true))
            if($node.Count-ne1){throw "identity discovery reader is absent or ambiguous: $name"}
            Invoke-Expression $node[0].Extent.Text
          }
          $binding=@($ast.FindAll({param($candidate)
            $candidate -is [Management.Automation.Language.IfStatementAst] -and
            $candidate.Extent.Text.Contains('standalone identity discovery binding is absent')
          },$true))
          if($binding.Count-ne1){throw 'identity discovery binding reader is absent or ambiguous'}
          $bindingText=$binding[0].Extent.Text
          $wrapperSpec=[ordered]@{
            standalone_identity_discovery=$true
            identity_discovery=[ordered]@{
              engine_sha256='8DC3979B88784C111D51EC942F04345554635A1B93B7BD7CF536A1E7E903DB38'
              mir_archive_sha256='C563CB5B96C9E64CB3373BDB60CF5C8B7D3C97E93EADB8F924443C703CDC024D'
              observer_archive_sha256='A15A7D628D66953D2E0C4D4FA288F47CBF9C5678327C7EB3D23ADB5DC78331C0'
              fixture_version='0.1.1';join_budget_seconds=180;environmental_only=$true
            }
          }
          function New-BindingSpec {
            (($wrapperSpec|ConvertTo-Json -Depth 8 -Compress)|ConvertFrom-Json -AsHashtable)
          }
          function Invoke-BindingReader([hashtable]$Candidate){
            $fixtureCase='library-multiplayer'
            $spec=$Candidate
            $standaloneIdentityDiscovery=$false
            $identityBinding=$null
            Invoke-Expression $bindingText
            return [pscustomobject]@{standalone=$standaloneIdentityDiscovery;binding=$identityBinding}
          }
          $acceptedSpec=New-BindingSpec
          if($acceptedSpec.identity_discovery.join_budget_seconds -isnot [long]){throw 'actual JSON roundtrip did not use Int64 budget'}
          $accepted=Invoke-BindingReader $acceptedSpec
          if(-not $accepted.standalone -or $accepted.binding.join_budget_seconds -ne 180){throw 'actual JSON identity binding was not admitted'}
          foreach($field in @('engine_sha256','mir_archive_sha256','observer_archive_sha256','fixture_version','environmental_only')){
            if($accepted.binding[$field].GetType()-ne$acceptedSpec.identity_discovery[$field].GetType()){throw "identity field type changed: $field"}
          }
          $mutations=@(
            @{field='engine_sha256';value='0'*64},
            @{field='fixture_version';value='0.1.2'},
            @{field='environmental_only';value=$false},
            @{field='join_budget_seconds';value=$true},
            @{field='join_budget_seconds';value='180'},
            @{field='join_budget_seconds';value=180.5},
            @{field='join_budget_seconds';value=[double]::NaN},
            @{field='join_budget_seconds';value=[double]::PositiveInfinity},
            @{field='join_budget_seconds';value=181}
          )
          foreach($mutation in $mutations){
            $candidate=New-BindingSpec
            $candidate.identity_discovery[$mutation.field]=$mutation.value
            $rejected=$false;try{$null=Invoke-BindingReader $candidate}catch{$rejected=$true}
            if(-not$rejected){throw "identity binding accepted invalid $($mutation.field)"}
          }
        '''
        result = subprocess.run(
            ["pwsh", "-NoLogo", "-NoProfile", "-Command", script],
            capture_output=True, text=True,
            env=dict(os.environ, MIR_TEST_SESSION=str(SESSION)), check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_f210_api_consumer_closure_requires_both_exact_independent_consumers(self):
        accepted = self.run_case("f210-api-consumers", target="f210")
        self.assertTrue(accepted["ok"], accepted["message"])
        self.assertEqual((accepted["phase"], accepted["join_events"]), ("completed", 6))
        for opponent in ("f210-api-alpha-only", "f210-api-beta-only", "f210-api-alpha-wrong-version",
                         "f210-api-beta-production"):
            with self.subTest(opponent=opponent):
                rejected = self.run_case(opponent, target="f210")
                self.assertFalse(rejected["ok"])
                self.assertIn("unexpected non-base F210 multiplayer closure", rejected["message"])

    def test_current_linux_f210_closure_requires_the_current_fixture_and_both_api_consumers(self):
        accepted = self.run_case(target="f210-current-linux")
        self.assertTrue(accepted["ok"], accepted["message"])
        self.assertEqual((accepted["phase"], accepted["join_events"]), ("completed", 6))
        for opponent in ("f210-api-alpha-only", "f210-api-beta-only", "f210-api-alpha-wrong-version",
                         "f210-api-beta-production"):
            with self.subTest(opponent=opponent):
                rejected = self.run_case(opponent, target="f210-current-linux")
                self.assertFalse(rejected["ok"])
                self.assertIn("unexpected non-base F210-current multiplayer closure", rejected["message"])

    def test_current_linux_responsive_filter_grid_records_only_authored_columns(self):
        for columns in (1, 2, 3, 5):
            with self.subTest(columns=columns):
                accepted = self.run_case(f"responsive-filter-columns-{columns}", target="f210-current-linux-responsive")
                self.assertTrue(accepted["ok"], accepted["message"])
                self.assertEqual((accepted["phase"], accepted["join_events"]), ("completed", 6))
                self.assertNotIn("responsive_filter_layout", accepted["markers"][0]["witnesses"])
                for marker in accepted["markers"][1:]:
                    observed = marker["witnesses"]["responsive_filter_layout"]
                    self.assertEqual(observed["en"], {"columns": columns, "frame_maximal_width": 1024})
                    self.assertEqual(observed["de"], {"columns": columns, "frame_maximal_width": 1024})

        for opponent in ("responsive-filter-columns-0", "responsive-filter-columns-4", "responsive-filter-width-zero"):
            with self.subTest(opponent=opponent):
                rejected = self.run_case(opponent, target="f210-current-linux-responsive")
                self.assertFalse(rejected["ok"])
                self.assertIn("authored responsive research filter grid is malformed", rejected["message"])

        wrong_tuple = self.run_case("f210-wrong-mir-version", target="f210-current-linux-responsive")
        self.assertFalse(wrong_tuple["ok"])
        self.assertEqual(wrong_tuple["storage_entries"], 0)
        self.assertIn("unsupported native Library target base", wrong_tuple["message"])

    def test_availability_terminal_uses_the_authored_viewport_entries_and_records_all_rows(self):
        accepted = self.run_case(target="f210-current-linux-responsive")
        self.assertTrue(accepted["ok"], accepted["message"])
        self.assertEqual(len(accepted["availability_diagnostics"]), 2)
        for facts, locale in zip(accepted["availability_diagnostics"], ("en", "de")):
            self.assertEqual(facts["kind"], "MIRLibraryAvailabilityFactsV1")
            self.assertEqual(facts["player"]["locale"], locale)
            self.assertEqual(facts["target"], {
                "base": "2.1.24", "mir": MIR_517_F210, "fixture": "0.1.3",
            })
            self.assertEqual(facts["actual_status"], 3)
            self.assertEqual(facts["viewport"], {
                "valid": True, "name": "mir_library_availability_viewport", "type": "scroll-pane", "child_count": 1,
            })
            self.assertEqual(facts["entries"], {
                "valid": True, "name": "mir_library_availability_entries", "type": "flow", "child_count": 2,
            })
            self.assertEqual([(row["expected"]["subject"], row["expected"]["reason"], row["actual"]["subject"], row["actual"]["reason"])
                              for row in facts["rows"]], [
                ("technology-name.more-infinite-research.research_agricultural_growth_speed", "mir-browser.availability-requires-space-age",
                 "technology-name.more-infinite-research.research_agricultural_growth_speed", "mir-browser.availability-requires-space-age"),
                ("technology-name.more-infinite-research.research_spoilage_preservation", "mir-browser.availability-requires-space-age",
                 "technology-name.more-infinite-research.research_spoilage_preservation", "mir-browser.availability-requires-space-age"),
            ])

        v014 = self.run_case(target="f210-current-linux-responsive-v014")
        self.assertTrue(v014["ok"], v014["message"])
        self.assertEqual({facts["target"]["fixture"] for facts in v014["availability_diagnostics"]}, {"0.1.4"})

        for opponent, message in {
            "availability-wrong-status": "Availability terminal status differs",
            "availability-viewport-wrong": "Availability terminal viewport structure differs",
            "availability-viewport-policy": "Availability terminal viewport structure differs",
            "availability-entries-wrong": "Availability terminal viewport structure differs",
            "missing-availability-label": "Availability terminal viewport structure differs",
            "extra-availability-label": "Availability terminal viewport structure differs",
            "availability-order": "native Availability terminal label differs",
            "availability-direct-label": "native Availability terminal label differs",
            "availability-wrong-subject": "native Availability terminal label differs",
            "availability-wrong-reason": "native Availability terminal label differs",
        }.items():
            with self.subTest(opponent=opponent):
                rejected = self.run_case(opponent, target="f210-current-linux-responsive")
                self.assertFalse(rejected["ok"])
                self.assertIn(message, rejected["message"])
                self.assertIn("availability target=2.1.24/5.0.21017/0.1.3", rejected["message"])

    def test_old_direct_availability_assumption_fails_the_current_viewport_shape(self):
        historic = subprocess.run(
            ["git", "show", "b8be5c1cdffcde416fe1afe03c294a7924a5e52c:tests/fixtures/library-multiplayer/control.lua"],
            cwd=ROOT, capture_output=True, check=False,
        )
        self.assertEqual(historic.returncode, 0, historic.stderr.decode("utf-8", "replace"))
        with tempfile.TemporaryDirectory(prefix="mir5-availability-direct-") as directory:
            old_control = Path(directory) / "control.lua"
            old_control.write_bytes(historic.stdout)
            old = self.run_case(target="f210-current-linux-responsive", control=old_control)
        self.assertFalse(old["ok"])
        self.assertIn("native Availability terminal label differs", old["message"])
        current = self.run_case(target="f210-current-linux-responsive")
        self.assertTrue(current["ok"], current["message"])

    def test_current_linux_responsive_fixture_projection_is_exact_and_current_only(self):
        script = r'''
          $ErrorActionPreference='Stop';Set-StrictMode -Version Latest
          $tokens=$null;$errors=$null
          $ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_WRAPPER,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw $errors[0].Message}
          function Assert-Session([bool]$Condition,[string]$Message){if(-not$Condition){throw $Message}}
          foreach($name in @('Get-StandaloneF210NativeFixtureGitMembers','Get-StandaloneF210NativeFixtureRawGitMemberBytes','New-StandaloneF210LibraryFixtureSourceProjection')){
            $node=@($ast.FindAll({param($candidate) $candidate -is [Management.Automation.Language.FunctionDefinitionAst] -and $candidate.Name -ceq $name},$true))
            if($node.Count-ne1){throw "responsive projection function is absent or ambiguous: $name"}
            Invoke-Expression $node[0].Extent.Text
          }
          $head=(& git -C $env:MIR_TEST_REPO rev-parse HEAD).Trim()
          if($head-notmatch'^[0-9a-f]{40}$'){throw 'responsive fixture source revision is unavailable'}
          $projection=New-StandaloneF210LibraryFixtureSourceProjection -RepoRoot $env:MIR_TEST_REPO -OutputRoot $env:MIR_TEST_STAGE -SourceRevision $head -MIRVersion '5.0.21017' -CurrentLinuxMetadata 'info-f210-current-517-responsive.json'
          $info=Get-Content -LiteralPath (Join-Path $projection.source 'info.json') -Raw|ConvertFrom-Json -AsHashtable
          if($projection.members.Count-ne3-or$projection.source_metadata-cne'info-f210-current-517-responsive.json' -or [string]$info.name-cne'mir-fixture-mir5-library-multiplayer' -or [string]$info.version-cne'0.1.3' -or [string]$info.factorio_version-cne'2.1' -or ((@($info.dependencies)-join'|')-cne'base >= 2.1.24|more-infinite-research = 5.0.21017')){throw 'responsive projection metadata or member selection differs'}
          $names=@(Get-ChildItem -LiteralPath $projection.source -File|ForEach-Object {$_.Name}|Sort-Object)
          if(($names-join'|')-cne'control.lua|info.json|settings-updates.lua'){throw 'responsive projection runtime member set differs'}
          $rejected=$false;try{New-StandaloneF210LibraryFixtureSourceProjection -RepoRoot $env:MIR_TEST_REPO -OutputRoot (Join-Path $env:MIR_TEST_STAGE 'wrong-version') -SourceRevision $head -MIRVersion '5.0.21000' -CurrentLinuxMetadata 'info-f210-current-517-responsive.json'|Out-Null}catch{$rejected=$true}
          if(-not$rejected){throw 'responsive metadata was admitted for a non-current MIR version'}
        '''
        with tempfile.TemporaryDirectory(prefix="mir5-responsive-linux-fixture-") as work:
            result = subprocess.run(
                ["pwsh", "-NoLogo", "-NoProfile", "-Command", script],
                capture_output=True,
                text=True,
                env=dict(os.environ, MIR_TEST_WRAPPER=str(WRAPPER), MIR_TEST_REPO=str(ROOT), MIR_TEST_STAGE=work),
                check=False,
            )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_current_linux_responsive_v014_fixture_projection_is_exact_raw_git_input(self):
        script = r'''
          $ErrorActionPreference='Stop';Set-StrictMode -Version Latest
          $tokens=$null;$errors=$null
          $ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_WRAPPER,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw $errors[0].Message}
          function Assert-Session([bool]$Condition,[string]$Message){if(-not$Condition){throw $Message}}
          foreach($name in @('Get-StandaloneF210NativeFixtureGitMembers','Get-StandaloneF210NativeFixtureRawGitMemberBytes','New-StandaloneF210LibraryFixtureSourceProjection')){
            $node=@($ast.FindAll({param($candidate) $candidate -is [Management.Automation.Language.FunctionDefinitionAst] -and $candidate.Name -ceq $name},$true))
            if($node.Count-ne1){throw "v014 projection function is absent or ambiguous: $name"}
            Invoke-Expression $node[0].Extent.Text
          }
          $source='b96435710ab415dcff9aa5614fc9868956f6d5af'
          $projection=New-StandaloneF210LibraryFixtureSourceProjection -RepoRoot $env:MIR_TEST_REPO -OutputRoot $env:MIR_TEST_STAGE -SourceRevision $source -MIRVersion '5.0.21017' -CurrentLinuxMetadata 'info-f210-current-517-responsive-v014.json'
          $info=Get-Content -LiteralPath (Join-Path $projection.source 'info.json') -Raw|ConvertFrom-Json -AsHashtable
          if($projection.source_revision-cne$source-or$projection.members.Count-ne3-or$projection.source_metadata-cne'info-f210-current-517-responsive-v014.json'-or [string]$info.name-cne'mir-fixture-mir5-library-multiplayer'-or [string]$info.version-cne'0.1.4'-or [string]$info.factorio_version-cne'2.1'-or ((@($info.dependencies)-join'|')-cne'base >= 2.1.24|more-infinite-research = 5.0.21017')){throw 'v014 projection metadata differs'}
          $names=@(Get-ChildItem -LiteralPath $projection.source -File|ForEach-Object {$_.Name}|Sort-Object)
          if(($names-join'|')-cne'control.lua|info.json|settings-updates.lua'){throw 'v014 projection runtime member set differs'}
          $rejected=$false;try{New-StandaloneF210LibraryFixtureSourceProjection -RepoRoot $env:MIR_TEST_REPO -OutputRoot (Join-Path $env:MIR_TEST_STAGE 'wrong-version') -SourceRevision $source -MIRVersion '5.0.21000' -CurrentLinuxMetadata 'info-f210-current-517-responsive-v014.json'|Out-Null}catch{$rejected=$true}
          if(-not$rejected){throw 'v014 raw Git projection admitted a non-current MIR version'}
        '''
        with tempfile.TemporaryDirectory(prefix="mir5-responsive-v014-fixture-") as work:
            result = subprocess.run(
                ["pwsh", "-NoLogo", "-NoProfile", "-Command", script], capture_output=True, text=True,
                env=dict(os.environ, MIR_TEST_WRAPPER=str(WRAPPER), MIR_TEST_REPO=str(ROOT), MIR_TEST_STAGE=work),
                check=False,
            )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_current_linux_responsive_v015_fixture_projection_is_exact_raw_git_input(self):
        script = r'''
          $ErrorActionPreference='Stop';Set-StrictMode -Version Latest
          $tokens=$null;$errors=$null
          $ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_WRAPPER,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw $errors[0].Message}
          function Assert-Session([bool]$Condition,[string]$Message){if(-not$Condition){throw $Message}}
          foreach($name in @('Get-StandaloneF210NativeFixtureGitMembers','Get-StandaloneF210NativeFixtureRawGitMemberBytes','New-StandaloneF210LibraryFixtureSourceProjection')){
            $node=@($ast.FindAll({param($candidate) $candidate -is [Management.Automation.Language.FunctionDefinitionAst] -and $candidate.Name -ceq $name},$true))
            if($node.Count-ne1){throw "v015 projection function is absent or ambiguous: $name"}
            Invoke-Expression $node[0].Extent.Text
          }
          $source='0dac003903a317137cf993b5bd22074a3e5013a8'
          $projection=New-StandaloneF210LibraryFixtureSourceProjection -RepoRoot $env:MIR_TEST_REPO -OutputRoot $env:MIR_TEST_STAGE -SourceRevision $source -MIRVersion '5.0.21017' -CurrentLinuxMetadata 'info-f210-current-517-responsive-v015.json'
          $info=Get-Content -LiteralPath (Join-Path $projection.source 'info.json') -Raw|ConvertFrom-Json -AsHashtable
          if($projection.source_revision-cne$source-or$projection.members.Count-ne3-or$projection.source_metadata-cne'info-f210-current-517-responsive-v015.json'-or [string]$info.name-cne'mir-fixture-mir5-library-multiplayer'-or [string]$info.version-cne'0.1.5'-or [string]$info.factorio_version-cne'2.1'-or ((@($info.dependencies)-join'|')-cne'base >= 2.1.24|more-infinite-research = 5.0.21017')){throw 'v015 projection metadata differs'}
          $names=@(Get-ChildItem -LiteralPath $projection.source -File|ForEach-Object {$_.Name}|Sort-Object)
          if(($names-join'|')-cne'control.lua|info.json|settings-updates.lua'){throw 'v015 projection runtime member set differs'}
          $rejected=$false;try{New-StandaloneF210LibraryFixtureSourceProjection -RepoRoot $env:MIR_TEST_REPO -OutputRoot (Join-Path $env:MIR_TEST_STAGE 'wrong-version') -SourceRevision $source -MIRVersion '5.0.21000' -CurrentLinuxMetadata 'info-f210-current-517-responsive-v015.json'|Out-Null}catch{$rejected=$true}
          if(-not$rejected){throw 'v015 raw Git projection admitted a non-current MIR version'}
        '''
        with tempfile.TemporaryDirectory(prefix="mir5-responsive-v015-fixture-") as work:
            result = subprocess.run(
                ["pwsh", "-NoLogo", "-NoProfile", "-Command", script], capture_output=True, text=True,
                env=dict(os.environ, MIR_TEST_WRAPPER=str(WRAPPER), MIR_TEST_REPO=str(ROOT), MIR_TEST_STAGE=work),
                check=False,
            )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_f210_space_age_api_client_fixture_requires_the_exact_native_and_library_vectors(self):
        accepted = self.run_case(target="f210-space-age")
        self.assertTrue(accepted["ok"], accepted["message"])
        self.assertEqual((accepted["phase"], accepted["join_events"]), ("completed", 6))
        self.assertTrue(accepted["load_unchanged"])
        for marker in accepted["markers"]:
            witnesses = marker["witnesses"]
            self.assertTrue(witnesses["space_age_library"])
            live = witnesses["live_refresh"]
            self.assertIn("casting_gear_productivity", live)
            self.assertAlmostEqual(live["gear_productivity"], 0 if marker["stage"] == "ready" else .2)
            self.assertAlmostEqual(live["casting_gear_productivity"], 0 if marker["stage"] == "ready" else .2)

        expected = {
            "sa-casting-effect-missing": "Space Age native gear effect cardinality differs",
            "sa-casting-effect-duplicate": "Space Age native gear effect cardinality differs",
            "sa-casting-effect-wrong": "Space Age native gear effect differs",
            "sa-native-owner-missing": "Space Age native research-productivity owner differs",
            "sa-availability-wrong": "Space Age native research-productivity Availability differs",
            "sa-dlc-partial": "unexpected non-base F210 multiplayer closure",
            "sa-api-alpha-only": "unexpected non-base F210 multiplayer closure",
            "sa-api-beta-only": "unexpected non-base F210 multiplayer closure",
        }
        for opponent, message in expected.items():
            with self.subTest(opponent=opponent):
                rejected = self.run_case(opponent, target="f210-space-age")
                self.assertFalse(rejected["ok"])
                self.assertIn(message, rejected["message"])

    def test_private_credit_browser_probe_is_opt_in_and_preserves_native_state_and_personal_views(self):
        info = json.loads(PRIVATE_CREDITS_INFO.read_text(encoding="utf-8"))
        self.assertEqual(info, {
            "name": "mir-fixture-mir5-library-multiplayer",
            "version": "0.3.0",
            "title": "MIR 5 private-credit Library browser fixture",
            "author": "MIR maintainers",
            "description": "Disposable two-client F210 public Library private-credit browser observation fixture.",
            "factorio_version": "2.1",
            "dependencies": [
                "base >= 2.1.23",
                "? space-age >= 2.1.23",
                "more-infinite-research = 5.0.21000",
            ],
        })
        ids = (
            "mir-legacy-module-credit-speed-module",
            "mir-legacy-module-credit-productivity-module",
            "mir-legacy-module-credit-efficiency-module",
            "mir-legacy-cannon-credit-rocket-shooting-speed",
        )
        expected_state = {
            name: {
                "level": index,
                "researched": True,
                "enabled": False,
                "visible_when_disabled": False,
            }
            for index, name in enumerate(ids, start=1)
        }
        expected_order = [
            {"player": player, "family": family, "id": name}
            for player in (1, 2)
            for family in ("all", "external")
            for name in ids
        ]
        for target in ("f200-private-credits", "f210-private-credits", "f210-space-age-private-credits"):
            with self.subTest(target=target):
                accepted = self.run_case(target=target)
                self.assertTrue(accepted["ok"], accepted["message"])
                self.assertEqual((accepted["phase"], accepted["join_events"]), ("completed", 6))
                self.assertEqual([marker["stage"] for marker in accepted["markers"]],
                                 ["ready", "rejoin-ready", "restart-ready", "completed"])
                self.assertEqual(accepted["private_query_calls"], 16)
                self.assertEqual(accepted["private_query_order"], expected_order)
                for marker in accepted["markers"][:-1]:
                    self.assertNotIn("private_credit_visibility", marker["witnesses"])
                witness = accepted["markers"][-1]["witnesses"]["private_credit_visibility"]
                self.assertEqual(witness, {
                    "ids_checked": 4,
                    "clients_checked": 2,
                    "families_checked": ["all", "external"],
                    "private_selection_not_exposed": True,
                    "native_state_unchanged": True,
                    "personal_views_restored": True,
                    "before": expected_state,
                    "after": expected_state,
                })

        for target in ("f210", "f210-space-age"):
            with self.subTest(old_target=target):
                ordinary = self.run_case(target=target)
                self.assertTrue(ordinary["ok"], ordinary["message"])
                self.assertNotIn("private_credit_visibility", ordinary["markers"][-1]["witnesses"])

        opponents = {
            "private-credit-missing": "private credit holder is absent",
            "private-credit-listed": "private credit query exposed a public result or native action",
            "private-credit-action-enabled": "private credit query exposed a public result or native action",
            "private-credit-mutate": "private credit browse mutated native research state",
            "private-credit-empty-all": "public Library all query did not expose a selected ordinary result",
            "private-credit-empty-external": "public Library external query did not expose a selected ordinary result",
            "private-credit-automation-mutate": "public Library browse mutated the automation native state",
            "private-credit-restore": "personal browser query or selected view differs",
            "private-credit-stale-external-family": "private credit browse did not restore the personal mir family filter",
            "private-credit-missing-api": "unexpected non-base F210 multiplayer closure",
            "standalone-identity-discovery": "private-credit Library fixture cannot use standalone identity discovery",
        }
        for target in ("f200-private-credits", "f210-private-credits"):
            for opponent, message in opponents.items():
                with self.subTest(target=target, opponent=opponent):
                    rejected = self.run_case(opponent, target=target)
                    self.assertFalse(rejected["ok"])
                    expected = message.replace("F210", "F200") if target == "f200-private-credits" and opponent == "private-credit-missing-api" else message
                    self.assertIn(expected, rejected["message"])
        rejected = self.run_case("f210-api-consumers", target="f200")
        self.assertFalse(rejected["ok"])
        self.assertIn("unexpected non-base F200 multiplayer closure", rejected["message"])

    def test_positive_state_mode_preserves_seeded_effects_and_observes_saved_personal_filters(self):
        for target in ("f200-positive-state", "f210-positive-state"):
            with self.subTest(target=target):
                result = self.run_case(target=target)
                self.assertTrue(result["ok"], result["message"])
                self.assertEqual(result["positive_seed_resets"], 1)
                self.assertTrue(result["load_unchanged"])
                self.assertEqual((result["join_events"], len(result["screenshots"]), len(result["saves"])), (6, 10, 2))
                for marker in result["markers"]:
                    witness = marker["witnesses"]["positive_private_state"]
                    self.assertEqual(witness["ownership"], "fixture-seeded-disposable-world")
                    self.assertFalse(witness["imported_earnings"])
                    self.assertTrue(witness["seeded_once"])
                    self.assertEqual(sorted(holder["level"] for holder in witness["native"]["holders"].values()), [2, 3, 4, 5])
                    self.assertEqual(witness["native"]["module_productivity"], {
                        "speed-module": .01, "productivity-module": .02, "efficiency-module": .03,
                    })
                    self.assertAlmostEqual(witness["native"]["cannon_speed"], .4)
                    completed = marker["stage"] == "completed"
                    self.assertEqual(witness["persisted_personal_hidden_checked"], completed)
                    self.assertEqual(witness["foreign_inspection_queries"], 44 if completed else 0)
        opponents = {
            "positive-not-fresh": "seed requires fresh zero-credit holder",
            "positive-holder-lost": "positive native holder changed",
            "positive-holder-enabled": "positive native holder changed",
            "positive-module-lost": "positive module contribution changed",
            "positive-cannon-lost": "positive cannon contribution changed",
            "positive-foreign-flags": "foreign hidden technology changed",
            "positive-foreign-suppressed": "foreign hidden research was suppressed",
            "positive-personal-hidden-lost": "excluded research or native action exposed",
        }
        for target in ("f200-positive-state", "f210-positive-state"):
            for opponent, message in opponents.items():
                with self.subTest(target=target, opponent=opponent):
                    result = self.run_case(opponent, target=target)
                    self.assertFalse(result["ok"])
                    self.assertIn(message, result["message"])

    def test_positive_state_admission_projection_and_typed_readback_refuse_drift(self):
        markers = {target: self.run_case(target=target)["markers"] for target in ("f200-positive-state", "f210-positive-state")}
        script = r'''
          $ErrorActionPreference='Stop';Set-StrictMode -Version Latest
          function Assert-Session([bool]$Condition,[string]$Message){if(-not$Condition){throw $Message}}
          function Get-MIRImmutableInputSha256([string]$Path){(Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToUpperInvariant()}
          . (Join-Path $env:MIR_TEST_REPO 'tools/lib/compatibility/LibraryActivation.ps1')
          foreach($file in @($env:MIR_TEST_WRAPPER,$env:MIR_TEST_SESSION)){
            $tokens=$null;$errors=$null
            $ast=[Management.Automation.Language.Parser]::ParseFile($file,[ref]$tokens,[ref]$errors)
            if($errors.Count){throw 'native runner parse failed'}
            foreach($name in @('Assert-MultiplayerFixtureSelection','New-LibraryPositiveFixtureSourceProjection','Get-LibraryWitnessTarget','Test-LibraryInteger','Assert-LibraryWitnessBoolean','Assert-LibraryWitnessInteger','Assert-LibraryPositiveWitness')){
              $found=@($ast.FindAll({param($n)$n-is[Management.Automation.Language.FunctionDefinitionAst]-and$n.Name-ceq$name},$true))
              if($found.Count-gt1){throw 'ambiguous definition'}
              if($found.Count-eq1){Invoke-Expression $found[0].Extent.Text}
            }
          }
          $sets=Get-Content -LiteralPath $env:MIR_TEST_POSITIVE_MARKERS -Raw|ConvertFrom-Json
          foreach($edition in @('f200','f210')){
            $profileName=if($edition-ceq'f200'){'library-positive-state-current-f200-2077.json'}else{'library-positive-state-standalone-f210-2123.json'}
            $profile=Get-Content -LiteralPath (Join-Path $env:MIR_TEST_REPO ('tests/profiles/'+$profileName)) -Raw|ConvertFrom-Json -AsHashtable
            $mirName=if($edition-ceq'f200'){'more-infinite-research_5.0.20000.zip'}else{'more-infinite-research_5.0.21000.zip'}
            $target=Assert-MultiplayerFixtureSelection $profile $profile.engine.sha256 'library-multiplayer' $profile.archive_sha256[$mirName] 7168
            if(-not$target.positive_private_state_checks){throw 'positive admission flag absent'}
            $spec=@{library_witness_target=@{engine_sha256=$target.engine_sha256;base=$target.base;mir=$target.mir};api_client_consumers=$true;private_credit_checks=$true;positive_private_state_checks=$true}
            $validated=Get-LibraryWitnessTarget $spec $target.engine_sha256
            if(-not$validated.positive_private_state_checks){throw 'positive session flag absent'}
            foreach($mutation in @('false','string','no-private','space-age')){
              $bad=$spec|ConvertTo-Json -Depth 12|ConvertFrom-Json -AsHashtable
              switch($mutation){
                'false'{$bad.positive_private_state_checks=$false}
                'string'{$bad.positive_private_state_checks='true'}
                'no-private'{$bad.Remove('private_credit_checks')|Out-Null}
                'space-age'{$bad.space_age_library=$true}
              }
              $rejected=$false
              try{$null=Get-LibraryWitnessTarget $bad $target.engine_sha256}catch{$rejected=$true}
              if(-not$rejected){throw "positive session accepted $mutation"}
            }
            foreach($mutation in @('no-positive','false-positive','string-positive','wrong-version','wrong-package','missing-beta','wrong-budget','wrong-case')){
              $bad=$profile|ConvertTo-Json -Depth 20|ConvertFrom-Json -AsHashtable
              $budget=7168;$case='library-multiplayer'
              switch($mutation){
                'no-positive'{$bad.Remove('positive_private_state_checks')|Out-Null}
                'false-positive'{$bad.positive_private_state_checks=$false}
                'string-positive'{$bad.positive_private_state_checks='true'}
                'wrong-version'{@($bad.mods|Where-Object {$_.name-ceq'mir-fixture-mir5-library-multiplayer'})[0].version='0.3.0'}
                'wrong-package'{$bad.archive_sha256[$mirName]='A'*64}
                'missing-beta'{$bad.mods=@($bad.mods|Where-Object {$_.name-cne'mir-fixture-mir5-api-beta'})}
                'wrong-budget'{$budget=8192}
                'wrong-case'{$case='library-paired-browser'}
              }
              $rejected=$false
              try{$null=Assert-MultiplayerFixtureSelection $bad $profile.engine.sha256 $case $profile.archive_sha256[$mirName] $budget}catch{$rejected=$true}
              if(-not$rejected){throw "positive profile accepted $mutation"}
            }
            $projection=New-LibraryPositiveFixtureSourceProjection -RepoRoot $env:MIR_TEST_REPO -OutputRoot (Join-Path $env:MIR_TEST_TEMP $edition) -Target $edition
            $files=@(Get-ChildItem -LiteralPath $projection.source -File|Sort-Object Name)
            if(($files.Name-join'|')-cne'control.lua|data.lua|info.json|positive-state.lua|settings-updates.lua'){throw 'positive projection membership differs'}
            foreach($member in $projection.members){
              if((Get-FileHash -LiteralPath (Join-Path $projection.source $member.path)).Hash-cne(Get-FileHash -LiteralPath (Join-Path $env:MIR_TEST_REPO $member.source)).Hash){throw 'projected source bytes differ'}
            }
            $archive=Join-Path $env:MIR_TEST_TEMP ($edition+'-positive.zip')
            $zip=[IO.Compression.ZipFile]::Open($archive,[IO.Compression.ZipArchiveMode]::Create)
            try{foreach($file in $files){
              $entry=$zip.CreateEntry('mir-fixture-mir5-library-multiplayer_0.4.0/'+$file.Name)
              $stream=$entry.Open();try{$bytes=[IO.File]::ReadAllBytes($file.FullName);$stream.Write($bytes,0,$bytes.Length)}finally{$stream.Dispose()}
            }}finally{$zip.Dispose()}
            Assert-MIRLibraryFixtureArchive -Archive $archive -SourceDirectory $projection.source
            $zip=[IO.Compression.ZipFile]::Open($archive,[IO.Compression.ZipArchiveMode]::Update)
            try{$null=$zip.CreateEntry('mir-fixture-mir5-library-multiplayer_0.4.0/developer.txt')}finally{$zip.Dispose()}
            $rejected=$false
            try{Assert-MIRLibraryFixtureArchive -Archive $archive -SourceDirectory $projection.source}catch{$rejected=$true}
            if(-not$rejected){throw 'positive archive accepted an extra developer member'}
            $targetWitness=[pscustomobject]@{positive_private_state_checks=$true}
            foreach($marker in $sets.PSObject.Properties[($edition+'-positive-state')].Value){
              Assert-LibraryPositiveWitness $marker.witnesses $targetWitness $marker.stage
            }
            $complete=@($sets.PSObject.Properties[($edition+'-positive-state')].Value|Where-Object {$_.stage-ceq'completed'})[0].witnesses
            foreach($mutation in @('missing','extra-field','import-claim','false-seeded','lost-holder','enabled-holder','lost-module','lost-cannon','lost-persistence','missing-query','unexpected-mode')){
              $bad=$complete|ConvertTo-Json -Depth 30|ConvertFrom-Json
              $actualTarget=$targetWitness
              switch($mutation){
                'missing'{$bad.PSObject.Properties.Remove('positive_private_state')}
                'extra-field'{$bad.positive_private_state|Add-Member extra $true}
                'import-claim'{$bad.positive_private_state.imported_earnings=$true}
                'false-seeded'{$bad.positive_private_state.seeded_once=$false}
                'lost-holder'{$bad.positive_private_state.native.holders.'mir-legacy-module-credit-speed-module'.level=1}
                'enabled-holder'{$bad.positive_private_state.native.holders.'mir-legacy-cannon-credit-rocket-shooting-speed'.enabled=$true}
                'lost-module'{$bad.positive_private_state.native.module_productivity.'productivity-module'=0.0}
                'lost-cannon'{$bad.positive_private_state.native.cannon_speed=0.0}
                'lost-persistence'{$bad.positive_private_state.persisted_personal_hidden_checked=$false}
                'missing-query'{$bad.positive_private_state.foreign_inspection_queries=43}
                'unexpected-mode'{$actualTarget=[pscustomobject]@{}}
              }
              $rejected=$false
              try{Assert-LibraryPositiveWitness $bad $actualTarget 'completed'}catch{$rejected=$true}
              if(-not$rejected){throw "positive witness accepted $mutation"}
            }
          }
        '''
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "markers.json"
            path.write_text(json.dumps(markers), encoding="utf-8")
            process = subprocess.run(["pwsh", "-NoProfile", "-Command", script], cwd=ROOT, env={
                **os.environ, "MIR_TEST_REPO": str(ROOT), "MIR_TEST_WRAPPER": str(WRAPPER),
                "MIR_TEST_SESSION": str(SESSION), "MIR_TEST_POSITIVE_MARKERS": str(path), "MIR_TEST_TEMP": temporary,
            }, capture_output=True, text=True)
        self.assertEqual(process.returncode, 0, process.stdout + process.stderr)

    def test_positive_seed_avoids_the_native_level_resetting_researched_setter(self):
        ids = ["mir-legacy-module-credit-speed-module", "mir-legacy-module-credit-productivity-module",
               "mir-legacy-module-credit-efficiency-module", "mir-legacy-cannon-credit-rocket-shooting-speed"]
        for target in ("f200-positive-state", "f210-positive-state"):
            for opponent in (None, "positive-researched-setter-resets-level"):
                with self.subTest(target=target, opponent=opponent):
                    result = self.run_case(opponent, target=target)
                    self.assertEqual(result["ok"], opponent is None)
                    rows = result["seed_diagnostics"]
                    self.assertEqual(len(rows), 7)
                    self.assertEqual([r["seed_stage"] for r in rows], ["before-assignments"] +
                                     ["after-level-assignment"] * 4 +
                                     ["before-effect-reset", "after-effect-reset"])
                    for index, name in enumerate(ids):
                        after_level = rows[1+index]
                        self.assertEqual(after_level["assigned_id"], name)
                        self.assertEqual(after_level["holders"][index]["level"], 1 if opponent else index+2)
                    self.assertEqual(result["researched_set_calls"], 4 if opponent else 0)
                    if opponent:
                        self.assertIn("positive native holder changed", result["message"])
                        self.assertEqual([holder["level"] for holder in rows[-1]["holders"]], [1, 1, 1, 1])
                        self.assertEqual(rows[-1]["cannon_speed"], 0)

    def test_current504_fixed_selection_rejects_wrong_inputs(self):
        script = r'''
          $ErrorActionPreference='Stop';Set-StrictMode -Version Latest
          $tokens=$null;$errors=$null
          $ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_WRAPPER,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw 'wrapper parse failed'}
          foreach($name in @('Assert-Session','Assert-MultiplayerFixtureSelection')){
            $node=@($ast.EndBlock.Statements|Where-Object {$_ -is [Management.Automation.Language.FunctionDefinitionAst] -and $_.Name -ceq $name})
            if($node.Count-ne1){throw 'missing selection helper'};Invoke-Expression $node[0].Extent.Text
          }
          $profile=Get-Content -LiteralPath $env:MIR_TEST_PROFILE -Raw|ConvertFrom-Json -AsHashtable
          $engine=$profile.engine.sha256;$mir=$profile.archive_sha256['more-infinite-research_5.0.21004.zip']
          $target=Assert-MultiplayerFixtureSelection $profile $engine 'library-multiplayer' $mir 7168
          if($target.mir-cne'5.0.21004' -or -not$target.standalone_f210){throw 'current504 target differs'}
          foreach($opponent in @('engine','version','player','observer','extra-mod','disabled','budget','case','discovery')){
            $bad=$profile|ConvertTo-Json -Depth 16|ConvertFrom-Json -AsHashtable
            $case='library-multiplayer';$budget=7168;$discovery=$false
            switch($opponent){
              'engine'{$bad.engine.sha256='F'*64}
              'version'{$bad.mods[2].version='5.0.21005'}
              'player'{$bad.archive_sha256['more-infinite-research_5.0.21004.zip']='A'*64}
              'observer'{$bad.archive_sha256['mir-fixture-mir5-active-mods-observer_0.1.0.zip']='B'*64}
              'extra-mod'{$bad.mods+=@{name='unreviewed';version='1.0.0';enabled=$true}}
              'disabled'{$bad.mods[3].enabled=$false}
              'budget'{$budget=8192}
              'case'{$case='library-paired-browser'}
              'discovery'{$discovery=$true}
            }
            $rejected=$false
            try{$null=Assert-MultiplayerFixtureSelection $bad $engine $case $mir $budget -StandaloneIdentityDiscovery:$discovery}catch{$rejected=$true}
            if(-not$rejected){throw ('current504 accepted wrong '+$opponent)}
          }
        '''
        profile = ROOT / "tests/profiles/library-current504-standalone-f210-2123.json"
        result = subprocess.run(["pwsh", "-NoLogo", "-NoProfile", "-Command", script],
                                capture_output=True, text=True,
                                env=dict(os.environ, MIR_TEST_WRAPPER=str(WRAPPER), MIR_TEST_PROFILE=str(profile)))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_current504_version_projection_changes_only_the_dependency(self):
        script = r'''
          $ErrorActionPreference='Stop';Set-StrictMode -Version Latest
          $tokens=$null;$errors=$null
          $ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_WRAPPER,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw 'wrapper parse failed'}
          foreach($node in $ast.EndBlock.Statements|Where-Object {$_ -is [Management.Automation.Language.FunctionDefinitionAst]}){Invoke-Expression $node.Extent.Text}
          $repo=$env:MIR_TEST_REPO;$head=(& git -C $repo rev-parse HEAD).Trim()
          $stage=New-StandaloneF210LibraryFixtureSourceProjection -RepoRoot $repo -OutputRoot $env:MIR_TEST_STAGE -SourceRevision $head -MIRVersion '5.0.21004'
          $info=Get-Content -LiteralPath (Join-Path $stage.source 'info.json') -Raw|ConvertFrom-Json -AsHashtable
          $original=(& git -C $repo show ($head+':tests/fixtures/library-multiplayer/info-f210.json')) -join "`n"|ConvertFrom-Json -AsHashtable
          $original.dependencies[1]='more-infinite-research = 5.0.21004'
          if(($info|ConvertTo-Json -Depth 8 -Compress)-cne($original|ConvertTo-Json -Depth 8 -Compress)){throw 'metadata delta exceeds selected MIR dependency'}
          foreach($name in @('control.lua','settings-updates.lua')){
            $bytes=Get-StandaloneF210NativeFixtureRawGitMemberBytes $repo $head 'library-multiplayer' $name
            $expected=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($bytes))
            if((Get-FileHash -LiteralPath (Join-Path $stage.source $name)).Hash-cne$expected){throw 'fixture oracle changed during projection'}
          }
          foreach($opponent in @('version','space-age','private-credit')){
            $arguments=@{RepoRoot=$repo;OutputRoot=(Join-Path $env:MIR_TEST_STAGE $opponent);SourceRevision=$head;MIRVersion='5.0.21004'}
            switch($opponent){'version'{$arguments.MIRVersion='5.0.21005'}'space-age'{$arguments.SpaceAgeLibrary=$true}'private-credit'{$arguments.PrivateCreditChecks=$true}}
            $rejected=$false;try{$null=New-StandaloneF210LibraryFixtureSourceProjection @arguments}catch{$rejected=$true}
            if(-not$rejected){throw ('current504 projection accepted '+$opponent)}
          }
        '''
        with tempfile.TemporaryDirectory(prefix="mir5-current504-projection-") as work:
            result = subprocess.run(["pwsh", "-NoLogo", "-NoProfile", "-Command", script],
                                    capture_output=True, text=True,
                                    env=dict(os.environ, MIR_TEST_WRAPPER=str(WRAPPER), MIR_TEST_REPO=str(ROOT), MIR_TEST_STAGE=work))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_current504_fixture_and_session_keep_the_lifecycle_oracle(self):
        for opponent in ("f210-wrong-mir-version", "f210-api-consumers", "standalone-identity-discovery"):
            with self.subTest(opponent=opponent):
                self.assertFalse(self.run_case(opponent, target="f210-current504")["ok"])
        result = self.run_case(target="f210-current504")
        self.assertTrue(result["ok"], result["message"])
        self.assertEqual((result["phase"], result["join_events"]), ("completed", 6))
        self.assertTrue(result["load_unchanged"])
        completed = result["markers"][-1]["witnesses"]
        self.assertEqual(completed["mir_version"], "5.0.21004")
        self.assertEqual(completed["screenshot_calls"], 10)
        self.assertEqual(completed["initial_settle_ticks"], 60)
        self.assertEqual(completed["live_refresh"]["real_lab_completions"], 2)
        self.assertFalse(completed["live_refresh"]["native_laboratory_completion_by_script"])
        self.assertEqual(result["saves"], ["mir5-library-multiplayer-restart", "mir5-native-complete"])
        script = r'''
          $ErrorActionPreference='Stop';Set-StrictMode -Version Latest
          $tokens=$null;$errors=$null;$ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_SESSION,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw 'session parse failed'}
          foreach($name in @('Assert-Session','Get-LibraryWitnessTarget')){
            $node=@($ast.EndBlock.Statements|Where-Object {$_ -is [Management.Automation.Language.FunctionDefinitionAst] -and $_.Name-ceq$name})
            if($node.Count-ne1){throw 'missing session helper'};Invoke-Expression $node[0].Extent.Text
          }
          $engine='8DC3979B88784C111D51EC942F04345554635A1B93B7BD7CF536A1E7E903DB38'
          $spec=@{library_witness_target=@{engine_sha256=$engine;base='2.1.23';mir='5.0.21004'}}
          $target=Get-LibraryWitnessTarget $spec $engine
          if($target.mir-cne'5.0.21004'){throw 'current504 witness differs'}
          foreach($opponent in @('version','engine','discovery','api_client_consumers','space_age_library','private_credit_checks','positive_private_state_checks')){
            $bad=$spec|ConvertTo-Json -Depth 8|ConvertFrom-Json -AsHashtable;$requestedEngine=$engine
            switch($opponent){
              'version'{$bad.library_witness_target.mir='5.0.21005'}
              'engine'{$requestedEngine='FE4A1DA30F322A0D0B8AEB3DF7276332222BAAA143E2352569B723E84B2B9060';$bad.library_witness_target.engine_sha256=$requestedEngine}
              'discovery'{$bad.standalone_identity_discovery=$true}
              default{$bad[$opponent]=$true}
            }
            $rejected=$false;try{$null=Get-LibraryWitnessTarget $bad $requestedEngine}catch{$rejected=$true}
            if(-not$rejected){throw ('current504 witness accepted '+$opponent)}
          }
        '''
        observed = subprocess.run(["pwsh", "-NoLogo", "-NoProfile", "-Command", script], capture_output=True, text=True,
                                  env=dict(os.environ, MIR_TEST_SESSION=str(SESSION)))
        self.assertEqual(observed.returncode, 0, observed.stdout + observed.stderr)

    def test_list_pane_path_rejects_malformed_or_foreign_container(self):
        result = self.run_case("list-pane")
        self.assertTrue(result["ok"], result["message"])
        for opponent in ("bad-list-pane", "foreign-list-pane"):
            result = self.run_case(opponent)
            self.assertFalse(result["ok"])
            self.assertIn("native research list pane is malformed or foreign", result["message"])

    def test_research_page_path_and_malformed_page_refusal(self):
        result = self.run_case("new-page")
        self.assertTrue(result["ok"], result["message"])
        for opponent in ("bad-page", "foreign-page", "bad-filter-grid", "bad-filter-field"):
            result = self.run_case(opponent)
            self.assertFalse(result["ok"])
            self.assertRegex(result["message"], "research page is malformed or foreign" if opponent in ("bad-page", "foreign-page") else "authored research filter .* is malformed")

    def test_two_real_client_join_rejoin_and_restart_state_machine(self):
        result = self.run_case()
        self.assertTrue(result["ok"], result["message"])
        self.assertEqual((result["phase"], result["join_events"]), ("completed", 6))
        self.assertTrue(result["load_unchanged"])
        self.assertEqual([item["stage"] for item in result["markers"]], ["ready", "rejoin-ready", "restart-ready", "completed"])
        completed = result["markers"][-1]["witnesses"]
        self.assertNotIn("space_age_library", completed)
        self.assertTrue(completed["on_load_read_only"])
        self.assertTrue(completed["availability_terminal_labels_checked"])
        self.assertEqual(completed["screenshot_calls"], 10)
        self.assertTrue(completed["initial_settled_without_reopen"])
        self.assertEqual(completed["initial_settle_ticks"], 60)
        self.assertEqual(result["saves"], ["mir5-library-multiplayer-restart", "mir5-native-complete"])
        live_refresh = completed["live_refresh"]
        self.assertNotIn("casting_gear_productivity", live_refresh)
        self.assertEqual(live_refresh["real_lab_completions"], 2)
        self.assertFalse(live_refresh["native_laboratory_completion_by_script"])
        self.assertGreaterEqual(live_refresh["native_research_started_events"], 2)
        self.assertEqual(live_refresh["queue_lengths_observed"], [2, 1, 0])
        self.assertEqual(live_refresh["native_research_cancelled_events"], 1)
        self.assertEqual(live_refresh["native_foreign_force_created_events"], 1)
        self.assertEqual(live_refresh["gear_level"], 3)
        self.assertAlmostEqual(live_refresh["gear_productivity"], .2)
        self.assertEqual(live_refresh["science_consumed_per_named_pack"], 2)
        self.assertTrue(live_refresh["fixture_accelerates_gear_count_and_time_only"])
        self.assertFalse(live_refresh["ordinary_tuning_qualified"])
        self.assertTrue(live_refresh["root_and_query_identity_preserved"])
        self.assertTrue(live_refresh["cross_force_view_state_preserved"])
        self.assertEqual(set(result["measurements"]), {"first_open", "search", "refresh", "reopen"})
        self.assertTrue(all(value is True for value in result["measurements"].values()))
        self.assertEqual([row["label"] for row in result["profiler_logs"]],
                         ["first_open", "search", "refresh", "reopen"])
        self.assertEqual(len(result["screenshots"]), 10)
        self.assertEqual([row["stage"] for row in result["lab_diagnostics"]], ["queued"])
        self.assertEqual(
            {stage: sum(f"/{stage}-" in item["path"] for item in result["screenshots"])
             for stage in ("availability", "initial", "settled", "rejoin", "restart")},
            {"availability": 2, "initial": 2, "settled": 2, "rejoin": 2, "restart": 2},
        )
        for screenshot in result["screenshots"]:
            self.assertTrue(screenshot["player_matches"])
            self.assertTrue(screenshot["show_gui"])
            self.assertTrue(screenshot["force_render"])
            self.assertEqual(screenshot["resolution"], [1280, 720])
            self.assertRegex(screenshot["path"], r"^mir5-library-multiplayer/(availability|initial|settled|rejoin|restart)-[12]\.png$")

    def test_settled_capture_keeps_original_views_and_checks_native_state_before_rejoin(self):
        result = self.run_case()
        self.assertTrue(result["ok"], result["message"])
        captures = {item["path"]: item for item in result["screenshots"]}
        for player in (1, 2):
            initial = captures[f"mir5-library-multiplayer/initial-{player}.png"]
            settled = captures[f"mir5-library-multiplayer/settled-{player}.png"]
            self.assertEqual(settled["tick"] - initial["tick"], 60)
            self.assertEqual(settled["open_calls"], initial["open_calls"])
        self.assertFalse(result["markers"][0]["witnesses"]["initial_settled_without_reopen"])
        self.assertNotIn("initial_settle_ticks", result["markers"][0]["witnesses"])
        for marker in result["markers"][1:]:
            self.assertTrue(marker["witnesses"]["initial_settled_without_reopen"])
            self.assertEqual(marker["witnesses"]["initial_settle_ticks"], 60)
        for opponent, error in (
            ("settled-root-rebuilt", "native Library refresh replaced the owned root or query"),
            ("settled-native-mutation", "public Library browsing mutated native research, queue, or recipe effects"),
        ):
            with self.subTest(opponent=opponent):
                failed = self.run_case(opponent)
                self.assertFalse(failed["ok"])
                self.assertIn(error, failed["message"])

    def test_native_detail_width_must_match_the_research_content_before_captures(self):
        result = self.run_case()
        self.assertTrue(result["ok"], result["message"])
        failed = self.run_case("detail-width-narrow")
        self.assertFalse(failed["ok"])
        self.assertIn("native public browser list/detail pane geometry differs", failed["message"])

    def test_lab_deadline_logs_native_state_without_repair_or_success(self):
        result = self.run_case("lab-deadline")
        self.assertFalse(result["ok"])
        self.assertIn("actual Library refresh laboratory exceeded deadline", result["message"])
        self.assertEqual([row["stage"] for row in result["lab_diagnostics"]], ["queued", "deadline"])
        snapshot = result["lab_diagnostics"][-1]
        self.assertEqual(snapshot["phase"], "researching-live-research")
        self.assertEqual((snapshot["started"], snapshot["finished"]), (1, 0))
        self.assertEqual(snapshot["lab"], {"valid": True, "active": False, "energy": 0,
                                         "status": 23, "electric_network_id": False})
        self.assertEqual(snapshot["research"], {"enabled": False, "current": "recipe-prod-research_gears-1",
            "progress": .25, "queue_count": 2, "queue": ["recipe-prod-research_gears-1"] * 2})
        self.assertEqual(snapshot["gear"], {"level": 1, "enabled": True, "count": 1, "energy": 60})
        self.assertEqual(snapshot["science_counts"], result["inventory_counts"])
        self.assertEqual(set(snapshot["science_counts"].values()), {1})
        self.assertEqual((result["energy"], result["active"], result["progress"], result["research_enabled"],
                          result["queue_count"], result["level"], result["finished"]),
                         (0, False, .25, False, 2, 1, 0))

    def test_native_session_reader_accepts_actual_library_markers_and_rejects_mutations(self):
        results = {target: self.run_case(target=target) for target in (
            "f200", "f210", "f210-space-age", "f200-private-credits", "f210-private-credits", "f210-space-age-private-credits",
        )}
        for target, result in results.items():
            with self.subTest(target=target):
                self.assertTrue(result["ok"], result["message"])
                self.assertEqual([marker["stage"] for marker in result["markers"]],
                                 ["ready", "rejoin-ready", "restart-ready", "completed"])

        script = r'''
          $ErrorActionPreference='Stop'; Set-StrictMode -Version Latest
          $tokens=$null; $errors=$null
          $text=[IO.File]::ReadAllText($env:MIR_TEST_SESSION)
          $ast=[Management.Automation.Language.Parser]::ParseInput($text,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw 'session parse failed'}
          $allDefinitions=@($ast.FindAll({param($node)
            $node -is [Management.Automation.Language.FunctionDefinitionAst]
          },$true))
          $names=@('Test-LibraryInteger','Get-LibraryWitnessTarget','Assert-LibraryWitnessIdentityMode','Assert-LibraryWitnessBoolean','Assert-LibraryWitnessInteger',
            'Assert-LibraryLiveRefresh','Assert-LibraryPositiveWitness','Get-StageMarker')
          $definitions=@{}
          foreach($name in $names){
            $matches=@($allDefinitions|Where-Object {$_.Name -ceq $name})
            if($matches.Count -ne 1){throw "reader definition missing or ambiguous: $name"}
            $definitions[$name]=$matches[0].Extent.Text
          }
          function Assert-Session([bool]$Condition,[string]$Message){
            if(-not $Condition){throw $Message}
          }
          foreach($name in $names){Invoke-Expression $definitions[$name]}
          $fixtureCase='library-multiplayer'
          $markerPrefix='MIR5_LIBRARY_MULTIPLAYER'
          $markerSets=Get-Content -LiteralPath $env:MIR_TEST_LIBRARY_MARKERS -Raw|ConvertFrom-Json -AsHashtable
          $expectedJoins=@{ready=0;'rejoin-ready'=2;'restart-ready'=4;completed=6}
          $targets=[ordered]@{
            f200=[ordered]@{engine_sha256='D3BCFCA4DBEE407D472013B745CE2445D34AF6F021AACC5753EE0DAC54B56B0B';base='2.0.77';mir='5.0.20000'}
            f200_private=[ordered]@{engine_sha256='D3BCFCA4DBEE407D472013B745CE2445D34AF6F021AACC5753EE0DAC54B56B0B';base='2.0.77';mir='5.0.20000';private_credit_checks=$true}
            f210=[ordered]@{engine_sha256='FE4A1DA30F322A0D0B8AEB3DF7276332222BAAA143E2352569B723E84B2B9060';base='2.1.23';mir='5.0.21000'}
            standalone_normal=[ordered]@{engine_sha256='8DC3979B88784C111D51EC942F04345554635A1B93B7BD7CF536A1E7E903DB38';base='2.1.23';mir='5.0.21000';standalone_identity_discovery=$false}
            standalone_discovery=[ordered]@{engine_sha256='8DC3979B88784C111D51EC942F04345554635A1B93B7BD7CF536A1E7E903DB38';base='2.1.23';mir='5.0.21000';standalone_identity_discovery=$true}
            standalone_space_age=[ordered]@{engine_sha256='8DC3979B88784C111D51EC942F04345554635A1B93B7BD7CF536A1E7E903DB38';base='2.1.23';mir='5.0.21000';standalone_identity_discovery=$false;space_age_library=$true}
            standalone_private_base=[ordered]@{engine_sha256='8DC3979B88784C111D51EC942F04345554635A1B93B7BD7CF536A1E7E903DB38';base='2.1.23';mir='5.0.21000';standalone_identity_discovery=$false;private_credit_checks=$true}
            standalone_private_space_age=[ordered]@{engine_sha256='8DC3979B88784C111D51EC942F04345554635A1B93B7BD7CF536A1E7E903DB38';base='2.1.23';mir='5.0.21000';standalone_identity_discovery=$false;space_age_library=$true;private_credit_checks=$true}
          }
          function New-LibraryWitnessSpec([hashtable]$Target){
            $spec=@{library_witness_target=([ordered]@{engine_sha256=$Target.engine_sha256;base=$Target.base;mir=$Target.mir})}
            if($Target.Contains('standalone_identity_discovery') -and $Target.standalone_identity_discovery){$spec.standalone_identity_discovery=$true}
            if($Target.Contains('space_age_library') -and $Target.space_age_library){$spec.space_age_library=$true;$spec.api_client_consumers=$true}
            if($Target.Contains('private_credit_checks') -and $Target.private_credit_checks){$spec.private_credit_checks=$true;$spec.api_client_consumers=$true}
            return $spec
          }
          function Assert-LibraryWitnessTargetRejects([hashtable]$Spec,[string]$Engine,[string]$Name){
            try{$null=Get-LibraryWitnessTarget $Spec $Engine}catch{return}
            throw "reader accepted invalid witness target: $Name"
          }
          function Assert-LibraryWitnessModeRejects([bool]$ActualMode,[object]$Target,[string]$Name){
            try{Assert-LibraryWitnessIdentityMode $ActualMode $Target}catch{return}
            throw "reader accepted wrong standalone identity mode: $Name"
          }
          $normalStandalone=Get-LibraryWitnessTarget (New-LibraryWitnessSpec $targets.standalone_normal) $targets.standalone_normal.engine_sha256
          Assert-LibraryWitnessBoolean $normalStandalone 'standalone_identity_discovery' $false 'normal standalone target'
          Assert-LibraryWitnessIdentityMode $false $normalStandalone
          $discoveryStandalone=Get-LibraryWitnessTarget (New-LibraryWitnessSpec $targets.standalone_discovery) $targets.standalone_discovery.engine_sha256
          Assert-LibraryWitnessBoolean $discoveryStandalone 'standalone_identity_discovery' $true 'discovery standalone target'
          Assert-LibraryWitnessIdentityMode $true $discoveryStandalone
          Assert-LibraryWitnessModeRejects $true $normalStandalone 'normal target with discovery mode'
          Assert-LibraryWitnessModeRejects $false $discoveryStandalone 'discovery target with normal mode'
          $spaceAgeStandalone=Get-LibraryWitnessTarget (New-LibraryWitnessSpec $targets.standalone_space_age) $targets.standalone_space_age.engine_sha256
          Assert-LibraryWitnessBoolean $spaceAgeStandalone 'space_age_library' $true 'Space Age standalone target'
          Assert-LibraryWitnessIdentityMode $false $spaceAgeStandalone
          $malformedStandalone=New-LibraryWitnessSpec $targets.standalone_normal;$malformedStandalone.standalone_identity_discovery='true'
          Assert-LibraryWitnessTargetRejects $malformedStandalone $targets.standalone_normal.engine_sha256 'malformed standalone mode'
          $explicitFalseStandalone=New-LibraryWitnessSpec $targets.standalone_normal;$explicitFalseStandalone.standalone_identity_discovery=$false
          Assert-LibraryWitnessTargetRejects $explicitFalseStandalone $targets.standalone_normal.engine_sha256 'explicit false standalone mode'
          $missingSpaceAgeConsumer=New-LibraryWitnessSpec $targets.standalone_space_age;$missingSpaceAgeConsumer.Remove('api_client_consumers')
          Assert-LibraryWitnessTargetRejects $missingSpaceAgeConsumer $targets.standalone_space_age.engine_sha256 'Space Age target without API consumer mode'
          $falseSpaceAge=New-LibraryWitnessSpec $targets.standalone_space_age;$falseSpaceAge.space_age_library=$false
          Assert-LibraryWitnessTargetRejects $falseSpaceAge $targets.standalone_space_age.engine_sha256 'false Space Age target'
          foreach($targetName in @('f200','f210')){
            $target=$targets[$targetName]
            $expectedLibraryWitness=Get-LibraryWitnessTarget (New-LibraryWitnessSpec $target) $target.engine_sha256
            if($expectedLibraryWitness.base -cne $target.base -or $expectedLibraryWitness.mir -cne $target.mir){throw "selected witness target differs: $targetName"}
            Assert-LibraryWitnessIdentityMode $false $expectedLibraryWitness
            $targetMarkers=@($markerSets[$targetName])
            if($targetMarkers.Count -ne 4){throw "actual fixture markers are incomplete: $targetName"}
            foreach($marker in $targetMarkers){
              $stage=[string]$marker['stage']
              $line='[MIR5_LIBRARY_MULTIPLAYER] RESULT '+($marker|ConvertTo-Json -Depth 20 -Compress)
              $accepted=Get-StageMarker $line $stage ([int]$expectedJoins[$stage]) $expectedLibraryWitness
              if($null -eq $accepted -or $accepted.stage -cne $stage){throw "actual fixture marker rejected: $targetName/$stage"}
            }
          }
          Assert-LibraryWitnessTargetRejects (New-LibraryWitnessSpec $targets.f210) $targets.f200.engine_sha256 'cross-base'
          $crossMir=New-LibraryWitnessSpec $targets.f210;$crossMir.library_witness_target.mir=$targets.f200.mir
          Assert-LibraryWitnessTargetRejects $crossMir $targets.f210.engine_sha256 'cross-MIR'
          Assert-LibraryWitnessTargetRejects (New-LibraryWitnessSpec $targets.f200) ('A'*64) 'unknown-engine'
          Assert-LibraryWitnessTargetRejects @{} $targets.f200.engine_sha256 'missing-target'
          $expectedSpaceAgeWitness=Get-LibraryWitnessTarget (New-LibraryWitnessSpec $targets.standalone_space_age) $targets.standalone_space_age.engine_sha256
          $spaceAgeMarkers=@($markerSets['f210-space-age'])
          if($spaceAgeMarkers.Count-ne4){throw 'actual fixture markers are incomplete: f210-space-age'}
          foreach($marker in $spaceAgeMarkers){
            $stage=[string]$marker['stage']
            $line='[MIR5_LIBRARY_MULTIPLAYER] RESULT '+($marker|ConvertTo-Json -Depth 20 -Compress)
            $accepted=Get-StageMarker $line $stage ([int]$expectedJoins[$stage]) $expectedSpaceAgeWitness
            if($null-eq$accepted-or$accepted.stage-cne$stage){throw "actual Space Age fixture marker rejected: $stage"}
          }
          $expectedLibraryWitness=Get-LibraryWitnessTarget (New-LibraryWitnessSpec $targets.f200) $targets.f200.engine_sha256
          $markers=@($markerSets['f200'])
          function ConvertTo-LibraryMarkerLine([hashtable]$Marker){
            return '[MIR5_LIBRARY_MULTIPLAYER] RESULT '+($Marker|ConvertTo-Json -Depth 20 -Compress)
          }
          function Copy-LibraryMarker([hashtable]$Marker){
            return ($Marker|ConvertTo-Json -Depth 20|ConvertFrom-Json -AsHashtable)
          }
          function Assert-LibraryReaderAccepts([hashtable]$Marker){
            $stage=[string]$Marker['stage']
            if(-not $expectedJoins.ContainsKey($stage)){throw "unexpected actual fixture stage: $stage"}
            $line=ConvertTo-LibraryMarkerLine $Marker
            $accepted=Get-StageMarker $line $stage ([int]$expectedJoins[$stage]) $expectedLibraryWitness
            if($null -eq $accepted -or $accepted.stage -cne $stage){throw "actual fixture marker rejected: $stage"}
          }
          function Assert-LibraryReaderRejects([hashtable]$Marker,[string]$ExpectedStage,[int]$ExpectedJoins,[string]$Name){
            # Construct the candidate marker before validation so construction errors cannot count as rejection.
            $line=ConvertTo-LibraryMarkerLine $Marker
            try{
              $accepted=Get-StageMarker $line $ExpectedStage $ExpectedJoins $expectedLibraryWitness
            }catch{return}
            if($null -ne $accepted){throw "reader accepted invalid marker: $Name"}
          }
          $byStage=@{}
          foreach($marker in $markers){
            Assert-LibraryReaderAccepts $marker
            $byStage[[string]$marker['stage']]=$marker
          }

          $spaceAgeByStage=@{}
          foreach($marker in $spaceAgeMarkers){$spaceAgeByStage[[string]$marker['stage']]=$marker}
          function Assert-SpaceAgeReaderRejects([hashtable]$Marker,[string]$ExpectedStage,[int]$ExpectedJoins,[string]$Name){
            $line=ConvertTo-LibraryMarkerLine $Marker
            try{$accepted=Get-StageMarker $line $ExpectedStage $ExpectedJoins $expectedSpaceAgeWitness}catch{return}
            if($null-ne$accepted){throw "reader accepted invalid Space Age marker: $Name"}
          }
          $missingSpaceAgeWitness=Copy-LibraryMarker $spaceAgeByStage['ready']
          $missingSpaceAgeWitness['witnesses'].Remove('space_age_library')
          Assert-SpaceAgeReaderRejects $missingSpaceAgeWitness 'ready' 0 'missing Space Age witness'
          $falseSpaceAgeWitness=Copy-LibraryMarker $spaceAgeByStage['ready']
          $falseSpaceAgeWitness['witnesses']['space_age_library']=$false
          Assert-SpaceAgeReaderRejects $falseSpaceAgeWitness 'ready' 0 'false Space Age witness'
          $missingCastingReady=Copy-LibraryMarker $spaceAgeByStage['ready']
          $missingCastingReady['witnesses']['live_refresh'].Remove('casting_gear_productivity')
          Assert-SpaceAgeReaderRejects $missingCastingReady 'ready' 0 'missing ready casting productivity'
          $wrongCastingReady=Copy-LibraryMarker $spaceAgeByStage['ready']
          $wrongCastingReady['witnesses']['live_refresh']['casting_gear_productivity']=1
          Assert-SpaceAgeReaderRejects $wrongCastingReady 'ready' 0 'wrong ready casting productivity'
          $wrongCastingCompleted=Copy-LibraryMarker $spaceAgeByStage['completed']
          $wrongCastingCompleted['witnesses']['live_refresh']['casting_gear_productivity']=.1
          Assert-SpaceAgeReaderRejects $wrongCastingCompleted 'completed' 6 'wrong completed casting productivity'
          $crossedBase=Copy-LibraryMarker $byStage['completed']
          $crossedBase['witnesses']['space_age_library']=$true
          $crossedBase['witnesses']['live_refresh']['casting_gear_productivity']=.2
          Assert-LibraryReaderRejects $crossedBase 'completed' 6 'Base marker with Space Age fields'
          $crossedSpaceAge=Copy-LibraryMarker $spaceAgeByStage['completed']
          $line=ConvertTo-LibraryMarkerLine $crossedSpaceAge
          try{$accepted=Get-StageMarker $line 'completed' 6 $expectedLibraryWitness}catch{$accepted=$null}
          if($null-ne$accepted){throw 'Base reader accepted a Space Age marker'}

          $privateTargets=[ordered]@{
            'f200-private-credits'=$targets.f200_private
            'f210-private-credits'=$targets.standalone_private_base
            'f210-space-age-private-credits'=$targets.standalone_private_space_age
          }
          $privateByTarget=@{}
          foreach($targetName in $privateTargets.Keys){
            $target=$privateTargets[$targetName]
            $expectedPrivateWitness=Get-LibraryWitnessTarget (New-LibraryWitnessSpec $target) $target.engine_sha256
            Assert-LibraryWitnessBoolean $expectedPrivateWitness 'private_credit_checks' $true "private target $targetName"
            $targetMarkers=@($markerSets[$targetName])
            if($targetMarkers.Count-ne4){throw "actual private-credit fixture markers are incomplete: $targetName"}
            $byPrivateStage=@{}
            foreach($marker in $targetMarkers){
              $stage=[string]$marker['stage']
              $line=ConvertTo-LibraryMarkerLine $marker
              $accepted=Get-StageMarker $line $stage ([int]$expectedJoins[$stage]) $expectedPrivateWitness
              if($null-eq$accepted-or$accepted.stage-cne$stage){throw "actual private-credit fixture marker rejected: $targetName/$stage"}
              $byPrivateStage[$stage]=$marker
            }
            $privateByTarget[$targetName]=[ordered]@{target=$target;expected=$expectedPrivateWitness;stages=$byPrivateStage}
          }
          function Assert-PrivateReaderRejects([hashtable]$Marker,[object]$Expected,[string]$ExpectedStage,[int]$ExpectedJoins,[string]$Name){
            $line=ConvertTo-LibraryMarkerLine $Marker
            try{$accepted=Get-StageMarker $line $ExpectedStage $ExpectedJoins $Expected}catch{return}
            if($null-ne$accepted){throw "reader accepted invalid private-credit marker: $Name"}
          }
          $privateBase=$privateByTarget['f210-private-credits']
          $privateCompleted=$privateBase.stages['completed']
          $missingPrivate=Copy-LibraryMarker $privateCompleted
          $missingPrivate['witnesses'].Remove('private_credit_visibility')
          Assert-PrivateReaderRejects $missingPrivate $privateBase.expected 'completed' 6 'missing private witness'
          $falsePrivate=Copy-LibraryMarker $privateCompleted
          $falsePrivate['witnesses']['private_credit_visibility']['private_selection_not_exposed']=$false
          Assert-PrivateReaderRejects $falsePrivate $privateBase.expected 'completed' 6 'false private selection witness'
          $malformedPrivate=Copy-LibraryMarker $privateCompleted
          $malformedPrivate['witnesses']['private_credit_visibility']['ids_checked']='4'
          Assert-PrivateReaderRejects $malformedPrivate $privateBase.expected 'completed' 6 'malformed private count'
          $wrongPrivateCount=Copy-LibraryMarker $privateCompleted
          $wrongPrivateCount['witnesses']['private_credit_visibility']['families_checked']=@('all')
          Assert-PrivateReaderRejects $wrongPrivateCount $privateBase.expected 'completed' 6 'private family count'
          $foreignPrivateId=Copy-LibraryMarker $privateCompleted
          $before=$foreignPrivateId['witnesses']['private_credit_visibility']['before']
          $before.Remove('mir-legacy-module-credit-speed-module')
          $before['foreign-credit']=[ordered]@{level=1;researched=$true;enabled=$false;visible_when_disabled=$false}
          Assert-PrivateReaderRejects $foreignPrivateId $privateBase.expected 'completed' 6 'foreign private holder identity'
          $changedPrivateLevel=Copy-LibraryMarker $privateCompleted
          $changedPrivateLevel['witnesses']['private_credit_visibility']['after']['mir-legacy-module-credit-speed-module']['level']=2
          Assert-PrivateReaderRejects $changedPrivateLevel $privateBase.expected 'completed' 6 'changed private holder level'
          $wrongSnapshotKey=Copy-LibraryMarker $privateCompleted
          $holder=$wrongSnapshotKey['witnesses']['private_credit_visibility']['before']['mir-legacy-module-credit-speed-module']
          $holder.Remove('visible_when_disabled');$holder['unexpected']=$false
          Assert-PrivateReaderRejects $wrongSnapshotKey $privateBase.expected 'completed' 6 'private snapshot key'
          $prematurePrivate=Copy-LibraryMarker $privateBase.stages['ready']
          $prematurePrivate['witnesses']['private_credit_visibility']=$privateCompleted['witnesses']['private_credit_visibility']
          Assert-PrivateReaderRejects $prematurePrivate $privateBase.expected 'ready' 0 'premature private witness'
          $expectedNormalStandalone=Get-LibraryWitnessTarget (New-LibraryWitnessSpec $targets.standalone_normal) $targets.standalone_normal.engine_sha256
          Assert-PrivateReaderRejects (Copy-LibraryMarker $privateCompleted) $expectedNormalStandalone 'completed' 6 'private witness crossed into ordinary mode'
          $falsePrivateTarget=New-LibraryWitnessSpec $targets.standalone_private_base;$falsePrivateTarget.private_credit_checks=$false
          Assert-LibraryWitnessTargetRejects $falsePrivateTarget $targets.standalone_private_base.engine_sha256 'false private target mode'
          $missingPrivateConsumer=New-LibraryWitnessSpec $targets.standalone_private_base;$missingPrivateConsumer.Remove('api_client_consumers')
          Assert-LibraryWitnessTargetRejects $missingPrivateConsumer $targets.standalone_private_base.engine_sha256 'private target without API consumer mode'
          $privateDiscovery=New-LibraryWitnessSpec $targets.standalone_private_base;$privateDiscovery.standalone_identity_discovery=$true
          Assert-LibraryWitnessTargetRejects $privateDiscovery $targets.standalone_private_base.engine_sha256 'private target with discovery mode'

          $minimumStarted=Copy-LibraryMarker $byStage['completed']
          $minimumStarted['witnesses']['live_refresh']['native_research_started_events']=2
          Assert-LibraryReaderAccepts $minimumStarted

          $tooFewStarted=Copy-LibraryMarker $byStage['completed']
          $tooFewStarted['witnesses']['live_refresh']['native_research_started_events']=1
          Assert-LibraryReaderRejects $tooFewStarted 'completed' 6 'too few native research starts'

          $missingImmutable=Copy-LibraryMarker $byStage['ready']
          $missingImmutable['witnesses'].Remove('initial_native_snapshot_immutable')
          Assert-LibraryReaderRejects $missingImmutable 'ready' 0 'missing immutable snapshot'

          $falseImmutable=Copy-LibraryMarker $byStage['ready']
          $falseImmutable['witnesses']['initial_native_snapshot_immutable']=$false
          Assert-LibraryReaderRejects $falseImmutable 'ready' 0 'false immutable snapshot'

          $stringJoinCount=Copy-LibraryMarker $byStage['ready']
          $stringJoinCount['witnesses']['actual_join_events']='0'
          Assert-LibraryReaderRejects $stringJoinCount 'ready' 0 'string join count'

          $wrongViews=Copy-LibraryMarker $byStage['ready']
          $wrongViews['witnesses']['distinct_personal_query_and_selection']=$false
          Assert-LibraryReaderRejects $wrongViews 'ready' 0 'cross-client view state'

          $stringTwoClients=Copy-LibraryMarker $byStage['ready']
          $stringTwoClients['witnesses']['two_connected_clients_required']='true'
          Assert-LibraryReaderRejects $stringTwoClients 'ready' 0 'string two-client witness'

          foreach($stage in @('ready','rejoin-ready','restart-ready','completed')){
            $wrongBase=Copy-LibraryMarker $byStage[$stage]
            $wrongBase['witnesses']['base_version']='2.0.76'
            Assert-LibraryReaderRejects $wrongBase $stage ([int]$expectedJoins[$stage]) "$stage base version"
            $wrongMir=Copy-LibraryMarker $byStage[$stage]
            $wrongMir['witnesses']['mir_version']='5.0.19999'
            Assert-LibraryReaderRejects $wrongMir $stage ([int]$expectedJoins[$stage]) "$stage MIR version"
            $wrongCaptures=Copy-LibraryMarker $byStage[$stage]
            $wrongCaptures['witnesses']['screenshot_calls']=99
            Assert-LibraryReaderRejects $wrongCaptures $stage ([int]$expectedJoins[$stage]) "$stage capture count"
          }

          $wrongReadyGear=Copy-LibraryMarker $byStage['ready']
          $wrongReadyGear['witnesses']['live_refresh']['gear_level']=2
          Assert-LibraryReaderRejects $wrongReadyGear 'ready' 0 'ready gear level'
          $wrongReadyProductivity=Copy-LibraryMarker $byStage['ready']
          $wrongReadyProductivity['witnesses']['live_refresh']['gear_productivity']=1
          Assert-LibraryReaderRejects $wrongReadyProductivity 'ready' 0 'ready gear productivity'
          $wrongReadyAvailability=Copy-LibraryMarker $byStage['ready']
          $wrongReadyAvailability['witnesses']['availability_terminal_labels_checked']=$true
          Assert-LibraryReaderRejects $wrongReadyAvailability 'ready' 0 'ready Availability witness'
          $prematureSettled=Copy-LibraryMarker $byStage['ready']
          $prematureSettled['witnesses']['initial_settled_without_reopen']=$true
          Assert-LibraryReaderRejects $prematureSettled 'ready' 0 'premature settled capture'
          $prematureDelay=Copy-LibraryMarker $byStage['ready']
          $prematureDelay['witnesses']['initial_settle_ticks']=60
          Assert-LibraryReaderRejects $prematureDelay 'ready' 0 'premature settled delay'
          foreach($stage in @('rejoin-ready','restart-ready','completed')){
            $unsettled=Copy-LibraryMarker $byStage[$stage]
            $unsettled['witnesses']['initial_settled_without_reopen']=$false
            Assert-LibraryReaderRejects $unsettled $stage ([int]$expectedJoins[$stage]) "$stage unsettled capture"
            foreach($delay in @(0,59,61,'60')){
              $wrongDelay=Copy-LibraryMarker $byStage[$stage]
              $wrongDelay['witnesses']['initial_settle_ticks']=$delay
              Assert-LibraryReaderRejects $wrongDelay $stage ([int]$expectedJoins[$stage]) "$stage wrong settled delay"
            }
          }
          foreach($field in @('native_laboratory_completion_by_script','science_consumed_per_named_pack',
              'fixture_accelerates_gear_count_and_time_only','ordinary_tuning_qualified',
              'root_and_query_identity_preserved','cross_force_view_state_preserved')){
            $wrong=Copy-LibraryMarker $byStage['ready']
            switch($field){
              'native_laboratory_completion_by_script' {$wrong['witnesses']['live_refresh'][$field]=$true}
              'science_consumed_per_named_pack' {$wrong['witnesses']['live_refresh'][$field]=0}
              'fixture_accelerates_gear_count_and_time_only' {$wrong['witnesses']['live_refresh'][$field]=$false}
              'ordinary_tuning_qualified' {$wrong['witnesses']['live_refresh'][$field]=$true}
              'root_and_query_identity_preserved' {$wrong['witnesses']['live_refresh'][$field]=$false}
              'cross_force_view_state_preserved' {$wrong['witnesses']['live_refresh'][$field]=$false}
            }
            Assert-LibraryReaderRejects $wrong 'ready' 0 "ready $field"
          }

          $missingLiveRefresh=Copy-LibraryMarker $byStage['rejoin-ready']
          $missingLiveRefresh['witnesses'].Remove('live_refresh')
          Assert-LibraryReaderRejects $missingLiveRefresh 'rejoin-ready' 2 'missing live refresh'

          $wrongLiveRefreshType=Copy-LibraryMarker $byStage['rejoin-ready']
          $wrongLiveRefreshType['witnesses']['live_refresh']='not-a-table'
          Assert-LibraryReaderRejects $wrongLiveRefreshType 'rejoin-ready' 2 'string live refresh'

          $stringQueue=Copy-LibraryMarker $byStage['completed']
          $stringQueue['witnesses']['live_refresh']['queue_lengths_observed']=@('2','1','0')
          Assert-LibraryReaderRejects $stringQueue 'completed' 6 'string queue lengths'

          $wrongCompletionCount=Copy-LibraryMarker $byStage['completed']
          $wrongCompletionCount['witnesses']['live_refresh']['real_lab_completions']=1
          Assert-LibraryReaderRejects $wrongCompletionCount 'completed' 6 'incomplete real labs'

          foreach($field in @('native_laboratory_completion_by_script','native_research_cancelled_events',
              'native_foreign_force_created_events','gear_level','science_consumed_per_named_pack',
              'fixture_accelerates_gear_count_and_time_only','ordinary_tuning_qualified',
              'root_and_query_identity_preserved','cross_force_view_state_preserved')){
            $wrong=Copy-LibraryMarker $byStage['completed']
            switch($field){
              'native_laboratory_completion_by_script' {$wrong['witnesses']['live_refresh'][$field]=$true}
              'native_research_cancelled_events' {$wrong['witnesses']['live_refresh'][$field]=0}
              'native_foreign_force_created_events' {$wrong['witnesses']['live_refresh'][$field]=0}
              'gear_level' {$wrong['witnesses']['live_refresh'][$field]=1}
              'science_consumed_per_named_pack' {$wrong['witnesses']['live_refresh'][$field]=0}
              'fixture_accelerates_gear_count_and_time_only' {$wrong['witnesses']['live_refresh'][$field]=$false}
              'ordinary_tuning_qualified' {$wrong['witnesses']['live_refresh'][$field]=$true}
              'root_and_query_identity_preserved' {$wrong['witnesses']['live_refresh'][$field]=$false}
              'cross_force_view_state_preserved' {$wrong['witnesses']['live_refresh'][$field]=$false}
            }
            Assert-LibraryReaderRejects $wrong 'completed' 6 "completed $field"
          }

          $stringStarted=Copy-LibraryMarker $byStage['completed']
          $stringStarted['witnesses']['live_refresh']['native_research_started_events']='2'
          Assert-LibraryReaderRejects $stringStarted 'completed' 6 'string native research starts'
          $shortQueue=Copy-LibraryMarker $byStage['completed']
          $shortQueue['witnesses']['live_refresh']['queue_lengths_observed']=@(2,0)
          Assert-LibraryReaderRejects $shortQueue 'completed' 6 'short queue lengths'
          $wrongProductivity=Copy-LibraryMarker $byStage['completed']
          $wrongProductivity['witnesses']['live_refresh']['gear_productivity']=.2000005
          Assert-LibraryReaderRejects $wrongProductivity 'completed' 6 'gear productivity tolerance'
          $stringProductivity=Copy-LibraryMarker $byStage['completed']
          $stringProductivity['witnesses']['live_refresh']['gear_productivity']='0.2'
          Assert-LibraryReaderRejects $stringProductivity 'completed' 6 'string gear productivity'
          foreach($field in @('first_open','search','refresh','availability_terminal_labels_checked','reopen')){
            $wrong=Copy-LibraryMarker $byStage['completed']
            $wrong['witnesses'][$field]=$false
            Assert-LibraryReaderRejects $wrong 'completed' 6 "completed $field"
          }

          $wrongStage=Copy-LibraryMarker $byStage['ready']
          $wrongStage['stage']='unknown'
          Assert-LibraryReaderRejects $wrongStage 'ready' 0 'wrong stage'
          'PASS actual marker reader contract'
        '''
        with tempfile.TemporaryDirectory(prefix="mir5-library-marker-reader-") as work:
            marker_path = Path(work) / "actual-fixture-markers.json"
            marker_path.write_text(json.dumps({target: result["markers"] for target, result in results.items()}), encoding="utf-8")
            reader = subprocess.run(
                ["pwsh", "-NoLogo", "-NoProfile", "-Command", script],
                capture_output=True, text=True,
                env=dict(os.environ, MIR_TEST_SESSION=str(SESSION),
                         MIR_TEST_LIBRARY_MARKERS=str(marker_path)), check=False)
        self.assertEqual(reader.returncode, 0, reader.stdout + reader.stderr)

    def test_profiler_output_does_not_change_saved_witnesses(self):
        first, other = self.run_case(), self.run_case("profiler-variant")
        self.assertTrue(first["ok"], first["message"])
        self.assertTrue(other["ok"], other["message"])
        self.assertNotEqual(first["profiler_logs"], other["profiler_logs"])
        self.assertEqual(first["measurements"], other["measurements"])
        self.assertEqual(first["markers"], other["markers"])
        self.assertEqual(first["saves"], other["saves"])

    def test_fixture_rejects_missing_clients_wrong_locale_cross_player_view_and_native_mutation(self):
        absent = self.run_case("absent-second-client")
        self.assertTrue(absent["ok"], absent["message"])
        self.assertEqual(absent["phase"], "waiting-initial-clients")
        self.assertEqual([item["stage"] for item in absent["markers"]], ["ready"])
        self.assertFalse(absent["saves"])

        expected = {
            "fake-connected": "actually connected client",
            "locale": "actual en/de locales",
            "view-crosspollution": "Availability browser GUI tree is incomplete",
            "gameplay-mutation": "mutated native research, queue, or recipe effects",
            "native-witness-overwritten": "stored initial native witness was overwritten",
            "missing-queue": "native Library refresh queue differs before laboratory progress",
            "script-completion": "actual Library laboratory completion callback differs",
            "no-lab-consumption": "actual Library refresh lab science consumption differs",
            "second-feed-rejected": "actual Library refresh laboratory rejected automation-science-pack during second science feed",
            "wrong-force-event": "native foreign-force callback differs",
            "foreign-force-gui": "native public browser GUI tree is incomplete",
            "missing-availability-label": "Availability terminal viewport structure differs",
            "extra-availability-label": "Availability terminal viewport structure differs",
            "caption-wrong-level-key": "native Library refresh level differs",
            "caption-numeric-level": "native Library refresh level differs",
            "caption-wrong-level": "native Library refresh level differs",
            "caption-noncanonical-level": "native Library refresh level differs",
            "caption-wrong-queue-count": "native Library refresh queue facts differ",
            "caption-noncanonical-queue-count": "native Library refresh queue facts differ",
            "caption-wrong-queue-position": "native Library refresh queue facts differ",
            "caption-noncanonical-queue-position": "native Library refresh queue facts differ",
            "stale-current-context": "native Library refresh retained stale current research context",
            "stale-queued-context": "native Library refresh retained stale queued research context",
            "stale-queue-count-context": "native Library refresh retained stale queue labels",
            "stale-queue-position-context": "native Library refresh retained stale queue labels",
            "invented-not-queued-context": "native Library refresh emitted unsupported not-queued context label",
        }
        for opponent, message in expected.items():
            with self.subTest(opponent=opponent):
                result = self.run_case(opponent)
                self.assertFalse(result["ok"])
                self.assertIn("[mir5-library-multiplayer]", result["message"])
                self.assertIn(message, result["message"])
                if opponent.endswith("-context"):
                    self.assertIn("mir_library_context_", result["message"])

    def test_v015_requires_actual_absent_settled_queue_contexts(self):
        historic = subprocess.run(
            ["git", "show", "b96435710ab415dcff9aa5614fc9868956f6d5af:tests/fixtures/library-multiplayer/control.lua"],
            cwd=ROOT, capture_output=True, check=False,
        )
        self.assertEqual(historic.returncode, 0, historic.stderr.decode("utf-8", "replace"))
        with tempfile.TemporaryDirectory(prefix="mir5-v015-queue-context-") as directory:
            old_control = Path(directory) / "control.lua"
            old_control.write_bytes(historic.stdout)
            old = self.run_case(target="f210-current-linux-responsive-v014", control=old_control)
        self.assertFalse(old["ok"])
        self.assertIn("native Library refresh retained stale queue labels", old["message"])

        current = self.run_case(target="f210-current-linux-responsive-v015")
        self.assertTrue(current["ok"], current["message"])
        self.assertEqual((current["phase"], current["join_events"]), ("completed", 6))
        for opponent, message in {
            "stale-current-context": "retained stale current research context",
            "stale-queued-context": "retained stale queued research context",
            "stale-queue-count-context": "retained stale queue labels",
            "stale-queue-position-context": "retained stale queue labels",
            "invented-not-queued-context": "emitted unsupported not-queued context label",
        }.items():
            with self.subTest(opponent=opponent):
                rejected = self.run_case(opponent, target="f210-current-linux-responsive-v015")
                self.assertFalse(rejected["ok"])
                self.assertIn(message, rejected["message"])
                self.assertIn("mir_library_context_", rejected["message"])

    def test_fixture_preflights_the_exact_unordered_gear_science_vector(self):
        source = CONTROL.read_text(encoding="utf-8")
        self.assertIn("local gear = gear_definition(force)\n  seed_gear_prerequisites(force)", source)

        reordered = self.run_case("science-reordered")
        self.assertTrue(reordered["ok"], reordered["message"])

        expected = {
            "science-missing": "required ingredient is missing",
            "science-duplicate": "duplicate ingredient",
            "science-extra": "unexpected ingredient",
            "science-wrong-amount": "ingredient amount",
        }
        for opponent, reason in expected.items():
            with self.subTest(opponent=opponent):
                result = self.run_case(opponent)
                self.assertFalse(result["ok"])
                self.assertIn("[mir5-library-multiplayer]", result["message"])
                self.assertIn("fixture gear science vector differs", result["message"])
                self.assertIn(reason, result["message"])

    def test_live_lab_stages_each_science_pack_until_the_first_native_completion(self):
        source = CONTROL.read_text(encoding="utf-8")
        initial = 'insert_gear_science(inventory, LAB_PACKS_PER_RESEARCH, "initial science feed")'
        refill = 'insert_gear_science(research_inventory(state), LAB_PACKS_PER_RESEARCH, "second science feed")'
        self.assertIn("inventory.is_empty() ~= true", source)
        self.assertIn(initial, source)
        self.assertIn(refill, source)
        self.assertLess(source.index("assert_live_queue_view(state, 2, 1, true)"), source.index(refill))

        staged = self.run_case("all-at-once-feeding")
        self.assertTrue(staged["ok"], staged["message"])
        self.assertEqual(staged["lab_insert_counts"], [1] * 8)
        self.assertEqual(staged["rejected_bulk_inserts"], 0)

        refill_rejected = self.run_case("second-feed-rejected")
        self.assertFalse(refill_rejected["ok"])
        self.assertIn("actual Library refresh laboratory rejected automation-science-pack during second science feed",
                      refill_rejected["message"])

    def test_initial_native_locales_need_no_synthetic_locale_change_event(self):
        result = self.run_case("unchanged-locales")
        self.assertTrue(result["ok"], result["message"])
        self.assertEqual((result["phase"], result["join_events"]), ("completed", 6))

    def test_fixture_uses_only_public_browser_and_native_gui_witnesses(self):
        source = CONTROL.read_text(encoding="utf-8")
        library = (ROOT / "source/runtime/library.lua").read_text(encoding="utf-8")
        harness = Path(__file__).read_text(encoding="utf-8")
        self.assertIn('type = "sprite-button", name = PREFIX .. "open_native"', library)
        self.assertIn('native_open.type ~= "sprite-button"', source)
        self.assertIn('actions[OPEN_NATIVE]=element("sprite-button",OPEN_NATIVE)', harness)
        self.assertIn('remote.call(BROWSER, "open", player.index', source)
        self.assertIn('{tab="availability", search=""}', source)
        self.assertIn('tab="research", visibility=1', source)
        self.assertIn('state.capture_after_tick = game.tick + 60', source)
        self.assertIn('"research_agricultural_growth_speed"', source)
        self.assertIn('"research_spoilage_preservation"', source)
        self.assertIn("on_player_locale_changed", source)
        self.assertIn("on_player_joined_game", source)
        self.assertIn("force.add_research(gear)", source)
        self.assertIn("force.cancel_current_research()", source)
        self.assertIn("on_research_started", source)
        self.assertIn("queue_lengths_observed", source)
        self.assertIn("on_research_finished", source)
        self.assertIn("on_research_cancelled", source)
        self.assertIn("on_force_created", source)
        self.assertIn("event.by_script ~= false", source)
        self.assertIn("state.native_initial_guard", source)
        self.assertIn("state.native_after_lab", source)
        self.assertIn("helpers.create_profiler(true)", source)
        self.assertNotIn("game.create_profiler", source)
        self.assertIn("rendering_pending_external_png_readback=true", source)
        self.assertNotIn("game.create_player", source)
        self.assertEqual(source.count('require("positive-state")'), 1)
        self.assertNotIn("require(", source.replace('require("positive-state")', ""))
        self.assertLess(source.index('require("positive-state")'), source.index('local GEAR_RECIPES'))
        positive = (ROOT / "tests/fixtures/library-positive-state/positive-state.lua").read_text(encoding="utf-8")
        for forbidden in ("require(", "storage.", "storage[", "script.raise_event", "script.on_event"):
            self.assertNotIn(forbidden, positive)
        self.assertNotIn("storage.mir_library", source)
        self.assertNotIn("script.raise_event", source)
        self.assertNotIn("research_queue_enabled", source)

    def test_live_refresh_acceleration_is_fixture_owned_and_limited(self):
        updates_path = (FIXTURE / "settings-updates.lua").as_posix()
        updates = Path(updates_path).read_text(encoding="utf-8")
        self.assertIn('"ips-cost-base-research_gears"', updates)
        self.assertIn('"ips-cost-linear-increment-research_gears"', updates)
        self.assertIn('"ips-cost-growth-research_gears"', updates)
        self.assertIn('"ips-research-time-research_gears"', updates)
        self.assertNotIn("require(", updates)
        self.lua.globals().updates_path = updates_path
        values = plain(self.lua.execute(r"""
          data = {raw={
            ["int-setting"]={
              ["ips-cost-base-research_gears"]={setting_type="startup",default_value=8000},
              ["ips-cost-linear-increment-research_gears"]={setting_type="startup",default_value=0},
              ["ips-research-time-research_gears"]={setting_type="startup",default_value=60},
            },
            ["double-setting"]={
              ["ips-cost-growth-research_gears"]={setting_type="startup",default_value=2},
            },
            ["bool-setting"]={}
          }}
          function data:extend(rows)
            assert(type(rows)=="table" and #rows==1, "fixture must use one native prototype row")
            local prototype=rows[1]
            assert(type(prototype)=="table" and prototype.type=="bool-setting" and prototype.name=="mir5-library-standalone-identity-discovery", "unexpected discovery prototype")
            assert(self.raw[prototype.type] and self.raw[prototype.type][prototype.name]==nil, "duplicate discovery prototype")
            self.raw[prototype.type][prototype.name]=prototype
          end
          assert(loadfile(updates_path))()
          return {
            base=data.raw["int-setting"]["ips-cost-base-research_gears"].default_value,
            increment=data.raw["int-setting"]["ips-cost-linear-increment-research_gears"].default_value,
            growth=data.raw["double-setting"]["ips-cost-growth-research_gears"].default_value,
            time=data.raw["int-setting"]["ips-research-time-research_gears"].default_value,
            discovery=data.raw["bool-setting"]["mir5-library-standalone-identity-discovery"].default_value,
          }
        """))
        self.assertEqual(values, {"base": 1, "increment": 0, "growth": 1, "time": 1, "discovery": False})
        wrong_default = plain(self.lua.execute(r"""
          data = {raw={
            ["int-setting"]={
              ["ips-cost-base-research_gears"]={setting_type="startup",default_value=7999},
              ["ips-cost-linear-increment-research_gears"]={setting_type="startup",default_value=0},
              ["ips-research-time-research_gears"]={setting_type="startup",default_value=60},
            },
            ["double-setting"]={
              ["ips-cost-growth-research_gears"]={setting_type="startup",default_value=2},
            },
            ["bool-setting"]={}
          }}
          function data:extend(rows)
            assert(type(rows)=="table" and #rows==1, "fixture must use one native prototype row")
            local prototype=rows[1]
            assert(type(prototype)=="table" and prototype.type=="bool-setting" and prototype.name=="mir5-library-standalone-identity-discovery", "unexpected discovery prototype")
            assert(self.raw[prototype.type] and self.raw[prototype.type][prototype.name]==nil, "duplicate discovery prototype")
            self.raw[prototype.type][prototype.name]=prototype
          end
          local ok, message = pcall(function() assert(loadfile(updates_path))() end)
          return {ok=ok, message=tostring(message), defaults={
            base=data.raw["int-setting"]["ips-cost-base-research_gears"].default_value,
            increment=data.raw["int-setting"]["ips-cost-linear-increment-research_gears"].default_value,
            growth=data.raw["double-setting"]["ips-cost-growth-research_gears"].default_value,
            time=data.raw["int-setting"]["ips-research-time-research_gears"].default_value,
          }}
        """))
        self.assertFalse(wrong_default["ok"])
        self.assertIn("unexpected Library refresh fixture setting ips-cost-base-research_gears", wrong_default["message"])
        self.assertEqual(wrong_default["defaults"], {"base": 7999, "increment": 0, "growth": 2, "time": 60})
        missing = self.lua.execute(r"""
          data = {raw={ ["int-setting"]={}, ["double-setting"]={}, ["bool-setting"]={} }}
          function data:extend(rows)
            assert(type(rows)=="table" and #rows==1, "fixture must use one native prototype row")
            local prototype=rows[1]
            assert(self.raw[prototype.type] and self.raw[prototype.type][prototype.name]==nil, "duplicate discovery prototype")
            self.raw[prototype.type][prototype.name]=prototype
          end
          return pcall(function() assert(loadfile(updates_path))() end)
        """)
        self.assertFalse(missing[0])
        self.assertIn("unexpected Library refresh fixture setting", missing[1])
        duplicate = self.lua.execute(r"""
          data = {raw={
            ["int-setting"]={
              ["ips-cost-base-research_gears"]={setting_type="startup",default_value=8000},
              ["ips-cost-linear-increment-research_gears"]={setting_type="startup",default_value=0},
              ["ips-research-time-research_gears"]={setting_type="startup",default_value=60},
            },
            ["double-setting"]={ ["ips-cost-growth-research_gears"]={setting_type="startup",default_value=2} },
            ["bool-setting"]={ ["mir5-library-standalone-identity-discovery"]={type="bool-setting"} }
          }}
          function data:extend(rows)
            assert(type(rows)=="table" and #rows==1, "fixture must use one native prototype row")
            local prototype=rows[1]
            assert(self.raw[prototype.type] and self.raw[prototype.type][prototype.name]==nil, "duplicate discovery prototype")
            self.raw[prototype.type][prototype.name]=prototype
          end
          return pcall(function() assert(loadfile(updates_path))() end)
        """)
        self.assertFalse(duplicate[0])
        self.assertIn("duplicate discovery prototype", duplicate[1])

    def test_opt_in_owned_process_memory_sampler_is_bounded_identity_checked_and_read_only(self):
        script = r'''
          $ErrorActionPreference='Stop';Set-StrictMode -Version Latest
          function Get-Process { throw 'sampler must not rediscover a process' }
          function Get-CimInstance { throw 'sampler must not traverse process trees' }
          . $env:MIR_TEST_SAMPLER
          $start=[Diagnostics.ProcessStartInfo]::new()
          $start.FileName=(Get-Command pwsh -ErrorAction Stop).Source
          $start.UseShellExecute=$false
          [void]$start.ArgumentList.Add('-NoLogo')
          [void]$start.ArgumentList.Add('-NoProfile')
          [void]$start.ArgumentList.Add('-Command')
          [void]$start.ArgumentList.Add('Start-Sleep -Seconds 20')
          $child=[Diagnostics.Process]::new();$child.StartInfo=$start
          if(-not$child.Start()){throw 'could not start bounded sampler child'}
          try {
            $slot=@([pscustomobject]@{phase='initial';role='server'})
            $allSlots=@(foreach($phase in @('initial','rejoin','restart')){foreach($role in @('server','client-en','client-de')){[pscustomobject]@{phase=$phase;role=$role}}})
            $bounded=New-MIROwnedProcessMemorySampler -ExpectedSlots $allSlots
            if($bounded.expected_slots.Count -ne 9 -or $bounded.target_interval_milliseconds -ne 250 -or $bounded.maximum_duration_seconds -ne 900 -or $bounded.maximum_observations -ne 12000 -or $bounded.maximum_serialized_bytes -ne 8MB){throw 'sampler bounds differ'}
            if($null -ne $bounded.PSObject.Properties['context']){throw 'default sampler shape changed'}
            $rejected=$false;try{New-MIROwnedProcessMemorySampler -ExpectedSlots @($allSlots + $slot)|Out-Null}catch{$rejected=$true}
            if(-not$rejected){throw 'sampler accepted more than the nine owned slots'}
            $sampler=New-MIROwnedProcessMemorySampler -ExpectedSlots $slot
            $registration=Register-MIROwnedProcessMemoryProcess -Sampler $sampler -Phase initial -Role server -Process $child
            Add-MIROwnedProcessMemorySample -Sampler $sampler
            Start-Sleep -Milliseconds 260
            Add-MIROwnedProcessMemorySample -Sampler $sampler
            if($sampler.observations.Count -lt 2 -or $sampler.observations[1].elapsed_monotonic_milliseconds -lt 250){throw 'fixed nominal sampler cadence was not observed'}
            if((Get-MIROwnedProcessMemorySleepMilliseconds -Sampler $sampler -MaximumDelayMilliseconds 200) -gt 200){throw 'sampler delay exceeded session wait bound'}
            Complete-MIROwnedProcessMemoryProcess -Sampler $sampler -Registration $registration
            if($child.HasExited){throw 'sampler changed owned child lifetime'}
            $receiptPath=[IO.Path]::GetTempFileName();Remove-Item -LiteralPath $receiptPath -Force
            $receipt=Write-MIROwnedProcessMemoryObservationReceipt -Sampler $sampler -Path $receiptPath
            $receiptBytes=[IO.File]::ReadAllBytes($receiptPath)
            if($receipt.status -cne 'complete-observation' -or $receipt.performance_acceptance -ne $false -or $receipt.observations.Count -lt 2 -or $receipt.PSObject.Properties['context'] -ne $null -or $receiptBytes.Length -gt 8MB -or $receiptBytes.Length -ne (ConvertTo-MIROwnedProcessMemoryObservationBytes -Receipt $receipt).Length){throw 'sampler did not write its exact bounded non-acceptance observation'}
            Remove-Item -LiteralPath $receiptPath -Force

            $benchmarkSlot=@([pscustomobject]@{phase='benchmark';role='factorio'})
            $benchmark=New-MIROwnedProcessMemorySampler -Context benchmark -ExpectedSlots $benchmarkSlot
            if($benchmark.context -cne 'benchmark' -or $benchmark.expected_slots.Count -ne 1){throw 'benchmark sampler did not use its sole declared slot'}
            foreach($invalid in @(
              @([pscustomobject]@{phase='initial';role='server'}),
              @($benchmarkSlot + [pscustomobject]@{phase='benchmark';role='factorio'}),
              @([pscustomobject]@{phase='benchmark';role='server'})
            )){
              $invalidRejected=$false;try{New-MIROwnedProcessMemorySampler -Context benchmark -ExpectedSlots $invalid|Out-Null}catch{$invalidRejected=$true}
              if(-not$invalidRejected){throw 'benchmark sampler accepted an unbounded slot shape'}
            }
            $benchmarkRegistration=Register-MIROwnedProcessMemoryProcess -Sampler $benchmark -Phase benchmark -Role factorio -Process $child
            Add-MIROwnedProcessMemorySample -Sampler $benchmark
            Complete-MIROwnedProcessMemoryProcess -Sampler $benchmark -Registration $benchmarkRegistration
            $benchmarkReceipt=Get-MIROwnedProcessMemoryObservationReceipt -Sampler $benchmark
            if($benchmarkReceipt.status -cne 'complete-observation' -or $benchmarkReceipt.context -cne 'benchmark' -or $benchmarkReceipt.observations.Count -ne 1 -or $benchmarkReceipt.observations[0].phase -cne 'benchmark' -or $benchmarkReceipt.observations[0].role -cne 'factorio'){throw 'benchmark sampler receipt was not narrowly identified'}

            $naturalZero=New-MIROwnedProcessMemorySampler -Context benchmark -ExpectedSlots $benchmarkSlot
            $naturalZeroRegistration=Register-MIROwnedProcessMemoryProcess -Sampler $naturalZero -Phase benchmark -Role factorio -Process $child
            Complete-MIROwnedProcessMemoryProcess -Sampler $naturalZero -Registration $naturalZeroRegistration -NaturalExit
            $naturalZeroReceipt=Get-MIROwnedProcessMemoryObservationReceipt -Sampler $naturalZero
            if($naturalZeroReceipt.status -cne 'incomplete-observation' -or $naturalZeroReceipt.incomplete_reasons -notcontains 'missing-process-observation'){throw 'natural exit accepted a process without a prior observation'}

            $identity=New-MIROwnedProcessMemorySampler -ExpectedSlots $slot
            $identityRegistration=Register-MIROwnedProcessMemoryProcess -Sampler $identity -Phase initial -Role server -Process $child
            $identityRegistration.start_utc='1970-01-01T00:00:00.0000000Z'
            Add-MIROwnedProcessMemorySample -Sampler $identity
            Complete-MIROwnedProcessMemoryProcess -Sampler $identity -Registration $identityRegistration
            if((Get-MIROwnedProcessMemoryObservationReceipt -Sampler $identity).status -cne 'incomplete-observation'){throw 'identity drift did not make evidence incomplete'}

            $overflow=New-MIROwnedProcessMemorySampler -ExpectedSlots $slot
            $overflow.maximum_observations=1
            $overflowRegistration=Register-MIROwnedProcessMemoryProcess -Sampler $overflow -Phase initial -Role server -Process $child
            Add-MIROwnedProcessMemorySample -Sampler $overflow
            $overflow.next_due_monotonic_milliseconds=0
            Add-MIROwnedProcessMemorySample -Sampler $overflow
            Complete-MIROwnedProcessMemoryProcess -Sampler $overflow -Registration $overflowRegistration
            if((Get-MIROwnedProcessMemoryObservationReceipt -Sampler $overflow).status -cne 'incomplete-observation'){throw 'observation limit did not make evidence incomplete'}

            $serialized=New-MIROwnedProcessMemorySampler -ExpectedSlots $slot
            $serializedRegistration=Register-MIROwnedProcessMemoryProcess -Sampler $serialized -Phase initial -Role server -Process $child
            Add-MIROwnedProcessMemorySample -Sampler $serialized
            $serialized.observations.Add([pscustomobject]@{padding=('x'*(9MB))})
            Complete-MIROwnedProcessMemoryProcess -Sampler $serialized -Registration $serializedRegistration
            $serializedPath=[IO.Path]::GetTempFileName();Remove-Item -LiteralPath $serializedPath -Force
            $serializedReceipt=Write-MIROwnedProcessMemoryObservationReceipt -Sampler $serialized -Path $serializedPath
            if($serializedReceipt.status -cne 'incomplete-observation' -or $serializedReceipt.observations.Count -ne 0 -or $serializedReceipt.incomplete_reasons -notcontains 'serialized-output-limit' -or (Get-Item -LiteralPath $serializedPath).Length -gt 8MB){throw 'serialized byte cap was not enforced against the emitted artifact'}
            Remove-Item -LiteralPath $serializedPath -Force
          } finally {
            if(-not$child.HasExited){$child.Kill($true);[void]$child.WaitForExit(5000)}
            $child.Dispose()
          }
          'PASS owned process memory sampler'
        '''
        result = subprocess.run(
            ["pwsh", "-NoLogo", "-NoProfile", "-Command", script],
            capture_output=True, text=True,
            env=dict(os.environ, MIR_TEST_SAMPLER=str(SAMPLER)), check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_lifetime_peaks_read_owned_os_counters_at_close_without_extra_periodic_samples(self):
        script = r'''
          $ErrorActionPreference='Stop';Set-StrictMode -Version Latest
          function Get-Process {throw 'no process rediscovery'}
          function Get-CimInstance {throw 'no process tree discovery'}
          . $env:MIR_TEST_SAMPLER
          $required=@('Private_Clean: 1 kB','Private_Dirty: 7 kB','Swap: 2 kB')
          $values=ConvertFrom-MIRLinuxOwnedPrivateMemory ($required+'Shared_Clean: 80 kB')
          $huge=ConvertFrom-MIRLinuxOwnedPrivateMemory ($required+'Private_Hugetlb: 4 kB')
          if($values.resident-ne8KB-or$values.swap-ne2KB-or$huge.resident-ne12KB){throw 'Linux private counter units or scope differ'}
          $invalid=@{
            duplicate=$required+'Private_Dirty: 7 kB'
            malformed=$required+'Private_Hugetlb: unsupported'
            missing=$required[0..1]
          }
          foreach($case in $invalid.GetEnumerator()){
            $caught=$false
            try{ConvertFrom-MIRLinuxOwnedPrivateMemory $case.Value|Out-Null}catch{$caught=$true}
            if(-not$caught){throw "invalid Linux private counters were accepted: $($case.Key)"}
          }
          $process=[Diagnostics.Process]::GetCurrentProcess()
          try {
            $slot=@([pscustomobject]@{phase='initial';role='server'})
            $ordinary=New-MIROwnedProcessMemorySampler -ExpectedSlots $slot
            $ordinaryRegistration=Register-MIROwnedProcessMemoryProcess $ordinary initial server $process
            Add-MIROwnedProcessMemorySample $ordinary
            Complete-MIROwnedProcessMemoryProcess $ordinary $ordinaryRegistration
            $ordinaryReceipt=Get-MIROwnedProcessMemoryObservationReceipt $ordinary
            if($ordinaryReceipt.PSObject.Properties['lifetime_peak_counters']-or$ordinaryReceipt.PSObject.Properties['lifetime_peak_observer']){throw 'default receipt gained peak fields'}

            $sampler=New-MIROwnedProcessMemorySampler -ExpectedSlots $slot -IncludeLifetimePeaks
            $registration=Register-MIROwnedProcessMemoryProcess $sampler initial server $process
            Add-MIROwnedProcessMemorySample $sampler
            $firstWorkingSet=$sampler.observations[0].working_set_bytes
            # No periodic sample is due. A final OS high-water read must still
            # occur, without making an off-cadence periodic observation.
            $sampler.next_due_monotonic_milliseconds=[double]::MaxValue
            Complete-MIROwnedProcessMemoryProcess $sampler $registration
            Complete-MIROwnedProcessMemoryProcess $sampler $registration
            $receipt=Get-MIROwnedProcessMemoryObservationReceipt $sampler
            if($receipt.status-cne'complete-observation'-or$receipt.performance_acceptance-or$receipt.observations.Count-ne1-or$receipt.lifetime_peak_counters.Count-ne1){throw 'opted-in close changed sampling or duplicated counters'}
            $peak=$receipt.lifetime_peak_counters[0]
            if($peak.phase-cne'initial'-or$peak.role-cne'server'-or$peak.pid-ne$process.Id-or$peak.start_utc-cne$registration.start_utc){throw 'peak identity differs'}
            if($peak.working_set_peak_bytes-lt$firstWorkingSet-or$peak.elapsed_monotonic_milliseconds-lt$receipt.observations[0].elapsed_monotonic_milliseconds){throw 'invalid native high-water values'}
            $observer=$receipt.lifetime_peak_observer
            $sample=$receipt.observations[0]
            if($IsLinux){
              if($null-ne$peak.paged_memory_peak_bytes-or$null-ne$observer.paged_memory_peak_bytes-or
                  $observer.platform-cne'linux'-or$observer.sampled_private_bytes-cne'smaps_rollup_private_resident_plus_swap'-or
                  $sample.private_bytes-ne($sample.private_resident_bytes+$sample.private_swap_bytes)-or
                  $sample.vm_data_bytes-lt0-or$sample.private_read_milliseconds-lt0){
                throw 'Linux paged peak or private-byte provenance differs'
              }
            }elseif($peak.paged_memory_peak_bytes-isnot[long]-or$peak.paged_memory_peak_bytes-lt0-or$observer.Contains('platform')-or
                $sample.PSObject.Properties['vm_data_bytes']){
              throw 'Windows paged peak or receipt shape differs'
            }
            if([datetime]::Parse($peak.observed_utc).ToUniversalTime()-lt$process.StartTime.ToUniversalTime()){throw 'peak UTC precedes process creation'}
            if($receipt.lifetime_peak_observer.changes_periodic_observations-ne$false-or$process.HasExited){throw 'observer changed process lifetime or periodic semantics'}

            $unreadable=New-MIROwnedProcessMemorySampler -ExpectedSlots $slot -IncludeLifetimePeaks
            $unreadable.linux_private_memory=$true
            $null=Register-MIROwnedProcessMemoryProcess $unreadable initial server $process
            $readPrivate=${function:Read-MIRLinuxOwnedPrivateMemory}
            try {
              function Read-MIRLinuxOwnedPrivateMemory { throw 'simulated unavailable smaps_rollup' }
              Add-MIROwnedProcessMemorySample $unreadable
            } finally { ${function:Read-MIRLinuxOwnedPrivateMemory}=$readPrivate }
            if(-not$unreadable.incomplete-or$unreadable.observations.Count-ne0-or
                $unreadable.incomplete_reasons-notcontains'linux-private-memory-unreadable'){throw 'Linux sample fell back to an unrelated counter'}

            $drift=New-MIROwnedProcessMemorySampler -ExpectedSlots $slot -IncludeLifetimePeaks
            $driftRegistration=Register-MIROwnedProcessMemoryProcess $drift initial server $process
            Add-MIROwnedProcessMemorySample $drift
            $drift.next_due_monotonic_milliseconds=[double]::MaxValue
            $driftRegistration.start_utc='1970-01-01T00:00:00.0000000Z'
            Complete-MIROwnedProcessMemoryProcess $drift $driftRegistration
            $refused=Get-MIROwnedProcessMemoryObservationReceipt $drift
            if($refused.status-cne'incomplete-observation'-or$refused.lifetime_peak_counters.Count-ne0-or$refused.incomplete_reasons-notcontains'lifetime-peak-unavailable-or-identity-drift'){throw 'final counter accepted changed process identity'}

            $exited=New-MIROwnedProcessMemorySampler -ExpectedSlots $slot -IncludeLifetimePeaks
            $exitedRegistration=Register-MIROwnedProcessMemoryProcess $exited initial server $process
            Add-MIROwnedProcessMemorySample $exited
            Complete-MIROwnedProcessMemoryProcess $exited $exitedRegistration -NaturalExit
            if((Get-MIROwnedProcessMemoryObservationReceipt $exited).status-cne'incomplete-observation'){throw 'natural exit invented unavailable peaks'}
            $caught=$false
            try{New-MIROwnedProcessMemorySampler -Context benchmark -ExpectedSlots @([pscustomobject]@{phase='benchmark';role='factorio'}) -IncludeLifetimePeaks|Out-Null}catch{$caught=$true}
            if(-not$caught){throw 'benchmark contract silently acquired lifetime peaks'}
          } finally {$process.Dispose()}
        '''
        result = subprocess.run(['pwsh', '-NoProfile', '-NonInteractive', '-Command', script],
                                capture_output=True, text=True, check=False,
                                env=dict(os.environ, MIR_TEST_SAMPLER=str(SAMPLER)))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_lifetime_peak_opt_in_requires_typed_library_memory_and_stays_absent_by_default(self):
        script = r'''
          $ErrorActionPreference='Stop';Set-StrictMode -Version Latest
          $tokens=$null;$errors=$null
          $ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_SESSION,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw 'session syntax differs'}
          function Assert-Session([bool]$Condition,[string]$Message){if(-not$Condition){throw $Message}}
          $function=@($ast.FindAll({param($n)$n-is[Management.Automation.Language.FunctionDefinitionAst]-and$n.Name-ceq'Get-ProcessLifetimePeakOptIn'},$true))
          if($function.Count-ne1){throw 'typed lifetime opt-in missing'}
          Invoke-Expression $function[0].Extent.Text
          if(Get-ProcessLifetimePeakOptIn @{} 'library-multiplayer' $true){throw 'default activated lifetime counters'}
          foreach($case in @('library-multiplayer','library-paired-browser')){
            if(-not(Get-ProcessLifetimePeakOptIn @{process_memory_lifetime_peaks=$true} $case $true)){throw 'typed opt-in refused'}
          }
          foreach($bad in @('true',1,@{})){
            $caught=$false;try{Get-ProcessLifetimePeakOptIn @{process_memory_lifetime_peaks=$bad} 'library-multiplayer' $true|Out-Null}catch{$caught=$true}
            if(-not$caught){throw 'untyped peak flag accepted'}
          }
          foreach($row in @(@{case='library-multiplayer';memory=$false},@{case='scripted-effects-multiplayer';memory=$true})){
            $caught=$false;try{Get-ProcessLifetimePeakOptIn @{process_memory_lifetime_peaks=$true} $row.case $row.memory|Out-Null}catch{$caught=$true}
            if(-not$caught){throw 'unadmitted peak context accepted'}
          }
          $wrapper=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_WRAPPER,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw 'wrapper syntax differs'}
          $forward=@($wrapper.FindAll({param($n)$n-is[Management.Automation.Language.IfStatementAst]-and$n.Extent.Text-ceq'if($CollectProcessLifetimePeaks){$spec.process_memory_lifetime_peaks=$true}'},$true))
          if($forward.Count-ne1){throw 'explicit forwarding boundary missing'}
          $CollectProcessLifetimePeaks=$false;$spec=@{};Invoke-Expression $forward[0].Extent.Text
          if($spec.ContainsKey('process_memory_lifetime_peaks')){throw 'legacy spec gained a field'}
          $CollectProcessLifetimePeaks=$true;Invoke-Expression $forward[0].Extent.Text
          if($spec.process_memory_lifetime_peaks-isnot[bool]-or-not$spec.process_memory_lifetime_peaks){throw 'typed forwarding lost'}
          $guard=@($wrapper.EndBlock.Statements|Where-Object {$_.Extent.Text.EndsWith("'lifetime peak counters require opted-in Library memory observations'",[StringComparison]::Ordinal)})
          if($guard.Count-ne1){throw 'prelaunch lifetime peak guard missing'}
          $check=[scriptblock]::Create($guard[0].Extent.Text)
          $CollectProcessMemoryObservations=$true;$StandaloneIdentityDiscovery=$false;$FixtureCase='library-paired-browser';&$check
          foreach($opponent in @('without-memory','discovery','different-case')){
            $CollectProcessMemoryObservations=$true;$StandaloneIdentityDiscovery=$false;$FixtureCase='library-paired-browser'
            switch($opponent){
              'without-memory'{$CollectProcessMemoryObservations=$false}
              'discovery'{$StandaloneIdentityDiscovery=$true}
              'different-case'{$FixtureCase='scripted-effects-multiplayer'}
            }
            $caught=$false;try{&$check}catch{$caught=$true};if(-not$caught){throw "unadmitted wrapper context accepted:$opponent"}
          }
        '''
        result = subprocess.run(['pwsh', '-NoProfile', '-NonInteractive', '-Command', script],
                                capture_output=True, text=True, check=False,
                                env=dict(os.environ, MIR_TEST_SESSION=str(SESSION), MIR_TEST_WRAPPER=str(WRAPPER)))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_memory_observation_opt_in_is_strict_and_default_session_specs_remain_unchanged(self):
        script = r'''
          $ErrorActionPreference='Stop';Set-StrictMode -Version Latest
          $tokens=$null;$errors=$null
          $ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_SESSION,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw 'session parse failed'}
          $definition=@($ast.FindAll({param($node)$node -is [Management.Automation.Language.FunctionDefinitionAst] -and $node.Name -ceq 'Get-ProcessMemoryObservationOptIn'},$true))
          if($definition.Count -ne 1){throw 'strict opt-in reader missing or ambiguous'}
          function Assert-Session([bool]$Condition,[string]$Message){if(-not$Condition){throw $Message}}
          Invoke-Expression $definition[0].Extent.Text
          if(Get-ProcessMemoryObservationOptIn -Spec @{} -FixtureCase 'library-multiplayer'){throw 'absent opt-in created observations'}
          if(Get-ProcessMemoryObservationOptIn -Spec @{process_memory_observations=$false} -FixtureCase 'library-multiplayer'){throw 'false opt-in created observations'}
          if(-not(Get-ProcessMemoryObservationOptIn -Spec @{process_memory_observations=$true} -FixtureCase 'library-multiplayer')){throw 'true functional Library opt-in was ignored'}
          if(-not(Get-ProcessMemoryObservationOptIn -Spec @{process_memory_observations=$true} -FixtureCase 'library-paired-browser')){throw 'true paired Browser opt-in was ignored'}
          if(Get-ProcessMemoryObservationOptIn -Spec @{} -FixtureCase 'library-paired-browser'){throw 'absent paired Browser opt-in created observations'}
          foreach($wrong in @('true',1,1.0,$null)){
            $rejected=$false;try{Get-ProcessMemoryObservationOptIn -Spec @{process_memory_observations=$wrong} -FixtureCase 'library-multiplayer'|Out-Null}catch{$rejected=$true}
            if(-not$rejected){throw 'non-Boolean opt-in was accepted'}
          }
          $rejected=$false;try{Get-ProcessMemoryObservationOptIn -Spec @{process_memory_observations=$true} -FixtureCase 'scripted-effects-multiplayer'|Out-Null}catch{$rejected=$true}
          if(-not$rejected){throw 'non-Library opt-in was accepted'}
          $wrapper=[IO.File]::ReadAllText($env:MIR_TEST_WRAPPER)
          if(-not$wrapper.Contains('if($CollectProcessMemoryObservations){') -or $wrapper.Contains('$spec.process_memory_observations=$false')){throw 'wrapper changed the default session spec'}
          'PASS strict observation opt-in'
        '''
        result = subprocess.run(
            ["pwsh", "-NoLogo", "-NoProfile", "-Command", script],
            capture_output=True, text=True,
            env=dict(os.environ, MIR_TEST_SESSION=str(SESSION), MIR_TEST_WRAPPER=str(WRAPPER)), check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_fixed_restart_calibration_preserves_the_generated_restart(self):
        from zipfile import ZipFile

        script = r'''
          $ErrorActionPreference='Stop'
          Set-StrictMode -Version Latest
          $buildRoot=$env:MIR_TEST_ROOT
          $tokens=$null;$errors=$null
          $ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_SESSION,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw 'session parse failed'}
          foreach($name in @('Assert-Session','Get-SessionHash','Test-Within','Assert-NoReparse',
            'Resolve-Existing','Resolve-BuildInput','Test-SaveReady','Set-PairedBrowserCalibrationRestart')){
            $match=@($ast.FindAll({param($node)
              $node -is [Management.Automation.Language.FunctionDefinitionAst] -and $node.Name -ceq $name
            },$false))
            if($match.Count -ne 1){throw "missing definition: $name"}
            . ([scriptblock]::Create($match[0].Extent.Text))
          }
          $restart=Join-Path $buildRoot 'restart.zip'
          $anchor=Join-Path $buildRoot 'anchor.zip'
          $backup=Join-Path $buildRoot 'calibration-generated-restart.zip'
          $generated=Get-SessionHash $restart
          $pinned=Get-SessionHash $anchor
          $invalid=$false
          try {
            Set-PairedBrowserCalibrationRestart $restart $generated @{path=$anchor;sha256=('0'*64)} | Out-Null
          } catch {
            if($_.Exception.Message -notmatch 'calibration restart input hash differs'){throw}
            $invalid=$true
          }
          if(-not $invalid -or (Test-Path -LiteralPath $backup) -or (Get-SessionHash $restart) -cne $generated){
            throw 'a mismatched calibration input changed the generated restart'
          }
          $applied=Set-PairedBrowserCalibrationRestart $restart $generated @{path=$anchor;sha256=$pinned}
          if((Get-SessionHash $backup) -cne $generated -or (Get-SessionHash $restart) -cne $pinned -or
            (Get-SessionHash $anchor) -cne $pinned -or $applied.input_sha256 -cne $pinned){
            throw 'calibration failed to retain both exact restart archives'
          }
          'PASS pinned restart calibration'
        '''
        with tempfile.TemporaryDirectory() as working:
            root = Path(working)
            for filename, content in (("restart.zip", "generated"), ("anchor.zip", "fixed input")):
                with ZipFile(root / filename, "w") as archive:
                    archive.writestr("save/level.dat", content)
            result = subprocess.run(
                ["pwsh", "-NoLogo", "-NoProfile", "-Command", script],
                capture_output=True, text=True,
                env=dict(os.environ, MIR_TEST_SESSION=str(SESSION), MIR_TEST_ROOT=str(root)), check=False,
            )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("PASS pinned restart calibration", result.stdout)

    def test_paired_browser_session_reader_requires_exact_server_protocol(self):
        script = r'''
          $ErrorActionPreference='Stop'; Set-StrictMode -Version Latest
          $tokens=$null; $errors=$null
          $text=[IO.File]::ReadAllText($env:MIR_TEST_SESSION)
          $ast=[Management.Automation.Language.Parser]::ParseInput($text,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw 'session parse failed'}
          $names=@('Test-LibraryInteger','Assert-PairedBrowserInteger','Assert-PairedBrowserBoolean','Get-PairedBrowserStageMarker','Get-PairedBrowserProfilerMarkers')
          $definitions=@{}
          foreach($name in $names){
            $found=@($ast.FindAll({param($node)$node -is [Management.Automation.Language.FunctionDefinitionAst] -and $node.Name -ceq $name},$true))
            if($found.Count-ne1){throw "missing paired reader definition: $name"}
            $definitions[$name]=$found[0].Extent.Text
          }
          function Assert-Session([bool]$Condition,[string]$Message){if(-not$Condition){throw $Message}}
          foreach($name in $names){Invoke-Expression $definitions[$name]}
          $rows=@(
            @{schema=1;case='library-paired-browser';stage='ready';status='ready';arm='published';join_events=0;action_call_count=0;screenshot_calls=0;native_snapshot_unchanged=$true;profiler_observation_only=$true;performance_acceptance=$false},
            @{schema=1;case='library-paired-browser';stage='first-open';status='observed';arm='published';join_events=2;action_call_count=2;screenshot_calls=2;native_snapshot_unchanged=$true;profiler_observation_only=$true;performance_acceptance=$false},
            @{schema=1;case='library-paired-browser';stage='search';status='observed';arm='published';join_events=2;action_call_count=2;screenshot_calls=6;native_snapshot_unchanged=$true;profiler_observation_only=$true;performance_acceptance=$false},
            @{schema=1;case='library-paired-browser';stage='refresh';status='observed';arm='published';join_events=2;action_call_count=2;screenshot_calls=8;native_snapshot_unchanged=$true;profiler_observation_only=$true;performance_acceptance=$false},
            @{schema=1;case='library-paired-browser';stage='restart-ready';status='ready';arm='published';join_events=2;action_call_count=2;screenshot_calls=8;native_snapshot_unchanged=$true;profiler_observation_only=$true;performance_acceptance=$false},
            @{schema=1;case='library-paired-browser';stage='reopen';status='observed';arm='published';join_events=4;action_call_count=2;screenshot_calls=10;native_snapshot_unchanged=$true;profiler_observation_only=$true;performance_acceptance=$false},
            @{schema=1;case='library-paired-browser';stage='completed';status='passed';arm='published';join_events=4;action_call_count=2;screenshot_calls=12;native_snapshot_unchanged=$true;profiler_observation_only=$true;performance_acceptance=$false}
          )
          foreach($row in $rows){
            $row.requested_family='all'
            $row.native_family_verified=$row.stage -cin @('first-open','search','refresh','reopen')
          }
          function MarkerText($InputRows){return (($InputRows|ForEach-Object {'[MIR5_LIBRARY_PAIRED_BROWSER] '+($_|ConvertTo-Json -Compress)})-join "`n")+"`n"}
          $text=MarkerText $rows
          foreach($row in $rows){$accepted=Get-PairedBrowserStageMarker $text $row.stage 'published';if($accepted.stage-cne$row.stage){throw 'valid paired stage rejected'}}
          $profiles="[MIR5_LIBRARY_PROFILE] first_open Duration: 1.000000ms`n[MIR5_LIBRARY_PROFILE] search Duration: 1.000000ms`n[MIR5_LIBRARY_PROFILE] refresh Duration: 1.000000ms`n[MIR5_LIBRARY_PROFILE] reopen Duration: 1.000000ms`n"
          $observations=@(Get-PairedBrowserProfilerMarkers $profiles @('first_open','search','refresh','reopen'))
          if($observations.Count-ne4 -or $observations[0].raw_line -cne '[MIR5_LIBRARY_PROFILE] first_open Duration: 1.000000ms'){throw 'paired profiler provenance differs'}
          function Assert-Rejects([scriptblock]$Block,[string]$Name){$rejected=$false;try{&$Block}catch{$rejected=$true};if(-not$rejected){throw "paired reader accepted invalid $Name"}}
          $duplicate=@($rows)+@($rows[-1]);Assert-Rejects {Get-PairedBrowserStageMarker (MarkerText $duplicate) 'completed' 'published'|Out-Null} 'duplicate stage'
          $wrongArm=$rows|ForEach-Object {$_|ConvertTo-Json -Compress|ConvertFrom-Json -AsHashtable};$wrongArm[1].arm='mir5';Assert-Rejects {Get-PairedBrowserStageMarker (MarkerText $wrongArm) 'first-open' 'published'|Out-Null} 'wrong arm'
          $wrongFamily=$rows|ForEach-Object {$_|ConvertTo-Json -Compress|ConvertFrom-Json -AsHashtable};$wrongFamily[1].requested_family='mir';Assert-Rejects {Get-PairedBrowserStageMarker (MarkerText $wrongFamily) 'first-open' 'published'|Out-Null} 'wrong family'
          $unverifiedFamily=$rows|ForEach-Object {$_|ConvertTo-Json -Compress|ConvertFrom-Json -AsHashtable};$unverifiedFamily[1].native_family_verified=$false;Assert-Rejects {Get-PairedBrowserStageMarker (MarkerText $unverifiedFamily) 'first-open' 'published'|Out-Null} 'unverified actual family'
          $stringFamily=$rows|ForEach-Object {$_|ConvertTo-Json -Compress|ConvertFrom-Json -AsHashtable};$stringFamily[1].native_family_verified='true';Assert-Rejects {Get-PairedBrowserStageMarker (MarkerText $stringFamily) 'first-open' 'published'|Out-Null} 'nonboolean family proof'
          $stringJoin=$rows|ForEach-Object {$_|ConvertTo-Json -Compress|ConvertFrom-Json -AsHashtable};$stringJoin[2].join_events='2';Assert-Rejects {Get-PairedBrowserStageMarker (MarkerText $stringJoin) 'search' 'published'|Out-Null} 'string join count'
          $unknownStage=$rows|ForEach-Object {$_|ConvertTo-Json -Compress|ConvertFrom-Json -AsHashtable};$unknownStage[3].stage='unexpected';Assert-Rejects {Get-PairedBrowserStageMarker (MarkerText $unknownStage) 'ready' 'published'|Out-Null} 'unknown stage'
          Assert-Rejects {Get-PairedBrowserProfilerMarkers ($profiles+'[MIR5_LIBRARY_PROFILE] search Duration: 1.000000ms'+"`n") @('first_open','search','refresh','reopen')|Out-Null} 'duplicate profiler action'
           Assert-Rejects {Get-PairedBrowserProfilerMarkers ($profiles -replace '\[MIR5_LIBRARY_PROFILE\] reopen[^\r\n]*\r?\n?', '') @('first_open','search','refresh','reopen')|Out-Null} 'missing profiler action'
          Assert-Rejects {Get-PairedBrowserProfilerMarkers '[MIR5_LIBRARY_PROFILE] first-open Duration: 1.000000ms' @('first_open')|Out-Null} 'hyphen profiler token'
          'PASS paired Browser reader'
        '''
        result = subprocess.run(
            ["pwsh", "-NoLogo", "-NoProfile", "-Command", script],
            capture_output=True, text=True,
            env=dict(os.environ, MIR_TEST_SESSION=str(SESSION)), check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_paired_browser_restart_phase_snapshot_preserves_exact_scope(self):
        script = r'''
          $ErrorActionPreference='Stop'; Set-StrictMode -Version Latest
          $tokens=$null; $errors=$null
          $text=[IO.File]::ReadAllText($env:MIR_TEST_SESSION)
          $ast=[Management.Automation.Language.Parser]::ParseInput($text,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw 'session parse failed'}
          $names=@('Test-PairedBrowserBytePrefix','Save-PairedBrowserServerPhaseLog')
          $definitions=@{}
          foreach($name in $names){
            $found=@($ast.FindAll({param($node)$node -is [Management.Automation.Language.FunctionDefinitionAst] -and $node.Name -ceq $name},$true))
            if($found.Count-ne1){throw "missing paired phase snapshot definition: $name"}
            $definitions[$name]=$found[0].Extent.Text
          }
          function Assert-Session([bool]$Condition,[string]$Message){if(-not$Condition){throw $Message}}
          function Get-SessionHash([string]$Path){return (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToUpperInvariant()}
          function Test-Within([string]$Root,[string]$Path){
            $relative=[IO.Path]::GetRelativePath($Root,$Path)
            return $relative-ne'..' -and -not$relative.StartsWith('..'+[IO.Path]::DirectorySeparatorChar) -and -not[IO.Path]::IsPathRooted($relative)
          }
          function Resolve-BuildInput([string]$Path,[string]$Type,[string]$Label){
            if(-not(Test-Path -LiteralPath $Path -PathType $Type)){throw "$Label is absent"}
            $resolved=(Resolve-Path -LiteralPath $Path).Path
            if(-not(Test-Within $buildRoot $resolved)){throw "$Label is outside checkout build"}
            return $resolved
          }
          function Resolve-BuildOutput([string]$Path,[string]$Label){
            $full=[IO.Path]::GetFullPath($Path)
            if(-not(Test-Within $buildRoot $full)){throw "$Label is outside checkout build"}
            return $full
          }
          foreach($name in $names){Invoke-Expression $definitions[$name]}
          function Assert-Rejects([scriptblock]$Block,[string]$Name){$rejected=$false;try{&$Block}catch{$rejected=$true};if(-not$rejected){throw "paired phase snapshot accepted invalid $Name"}}
          $encoding=[Text.UTF8Encoding]::new($false)
          $buildRoot=Join-Path $env:MIR_TEST_WORK 'build';$null=New-Item -ItemType Directory -Path $buildRoot
          function New-Phase([string]$Name,[bool]$Append){
            $workroot=Join-Path $buildRoot $Name;$null=New-Item -ItemType Directory -Path $workroot
            $live=Join-Path $workroot 'factorio-current.log'
            $initial='[MIR5_LIBRARY_PROFILE] first_open Duration: 1.000000ms' + "`n" +
              '[MIR5_LIBRARY_PROFILE] search Duration: 1.000000ms' + "`n" +
              '[MIR5_LIBRARY_PROFILE] refresh Duration: 1.000000ms' + "`n" + 'shutdown server-initial' + "`n"
            $restart='Hosting game at 127.0.0.1' + "`n" +
              '[MIR5_LIBRARY_PROFILE] reopen Duration: 1.000000ms' + "`n" + 'shutdown server-restart' + "`n"
            [IO.File]::WriteAllText($live,$initial,$encoding)
            $initialSnapshot=Save-PairedBrowserServerPhaseLog $live 'initial'
            if($Append){[IO.File]::AppendAllText($live,$restart,$encoding)}else{[IO.File]::WriteAllText($live,$restart,$encoding)}
            $restartSnapshot=Save-PairedBrowserServerPhaseLog $live 'restart' $initialSnapshot
            $expected=if($Append){$restart}else{$restart}
            $actual=[IO.File]::ReadAllText($restartSnapshot,$encoding)
            if($actual-cne$expected -or $actual-match'first_open' -or $actual-notmatch'reopen'){throw 'restart phase snapshot is not exact'}
            if((Get-SessionHash $restartSnapshot).Length-ne64){throw 'restart phase hash is unreadable'}
            return [pscustomobject]@{workroot=$workroot;live=$live;initial=$initialSnapshot;restart=$restartSnapshot}
          }
          $appended=New-Phase 'appended' $true
          $replacement=New-Phase 'replacement' $false
          if(([IO.File]::ReadAllText($appended.live,$encoding)-notmatch'first_open') -or ([IO.File]::ReadAllText($appended.live,$encoding)-notmatch'reopen')){throw 'appended full log was not preserved'}
          $workroot=Join-Path $buildRoot 'invalid';$null=New-Item -ItemType Directory -Path $workroot
          $live=Join-Path $workroot 'factorio-current.log';[IO.File]::WriteAllText($live,'inside',$encoding)
          $outside=Join-Path $env:MIR_TEST_WORK 'outside.log';[IO.File]::WriteAllText($outside,'outside',$encoding)
          Assert-Rejects {Save-PairedBrowserServerPhaseLog $live 'restart' $outside|Out-Null} 'outside initial snapshot'
          $workroot=Join-Path $buildRoot 'no-post-initial';$null=New-Item -ItemType Directory -Path $workroot
          $live=Join-Path $workroot 'factorio-current.log';[IO.File]::WriteAllText($live,'initial',$encoding)
          $initialSnapshot=Save-PairedBrowserServerPhaseLog $live 'initial'
          Assert-Rejects {Save-PairedBrowserServerPhaseLog $live 'restart' $initialSnapshot|Out-Null} 'restart without post-initial bytes'
          'PASS paired Browser restart phase snapshots'
        '''
        with tempfile.TemporaryDirectory(prefix="mir5-paired-phase-") as work:
            result = subprocess.run(
                ["pwsh", "-NoLogo", "-NoProfile", "-Command", script],
                capture_output=True,
                text=True,
                env=dict(os.environ, MIR_TEST_SESSION=str(SESSION), MIR_TEST_WORK=work),
                check=False,
            )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_actual_client_starter_matches_each_fixture_join_protocol(self):
        script = r'''
          $ErrorActionPreference='Stop'; Set-StrictMode -Version Latest
          $tokens=$null; $errors=$null
          $ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_SESSION,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw 'session parse failed'}
          $nodes=@($ast.FindAll({param($node)
            $node -is [Management.Automation.Language.FunctionDefinitionAst] -and $node.Name -ceq 'Start-Clients'
          },$true))
          if($nodes.Count-ne1){throw 'actual client starter missing or ambiguous'}
          Invoke-Expression $nodes[0].Extent.Text
          $clients=@(
            @{name='MIR5English';locale='en';config='en.ini';port=1001;ordinal=1;write_data='client-en'},
            @{name='MIR5Deutsch';locale='de';config='de.ini';port=1002;ordinal=2;write_data='client-de'}
          )
          $library='unused';$serverPort=1000;$clientGraphics=@();$serverWriteData='unused'
          $apiClientConsumers=$false;$apiClientLoadMarkers=[Collections.Generic.List[object]]::new()
          function Start-Native([string]$Name,$NativeArguments){
            $index=$script:launches.Count
            $script:launches.Add($Name);$script:order.Add('start')
            $playerName=$clients[$index].name
            $ordinal=$script:ordinals[$index]
            $script:logText+="[$markerPrefix`_JOIN] $playerName $ordinal`n"
            return [pscustomobject]@{name=$Name}
          }
          function Read-LogText([string]$Path){return $script:logText}
          function Wait-For([string]$Description,[scriptblock]$Predicate){
            $script:order.Add('wait')
            if(-not(&$Predicate)){throw 'expected client join absent'}
            return $true
          }
          $cases=@(
            @{fixture='library-paired-browser';phase='initial';ordinals=@(1,2);prefix='MIR5_LIBRARY_PAIRED_BROWSER'},
            @{fixture='library-paired-browser';phase='restart';ordinals=@(3,4);prefix='MIR5_LIBRARY_PAIRED_BROWSER'},
            @{fixture='library-multiplayer';phase='initial';ordinals=@(1,1);prefix='MIR5_LIBRARY_MP'},
            @{fixture='library-multiplayer';phase='rejoin';ordinals=@(2,2);prefix='MIR5_LIBRARY_MP'},
            @{fixture='library-multiplayer';phase='restart';ordinals=@(3,3);prefix='MIR5_LIBRARY_MP'},
            @{fixture='scripted-effects-multiplayer';phase='initial';ordinals=@(1,1);prefix='MIR5_SCRIPTED_MP'},
            @{fixture='scripted-effects-multiplayer';phase='rejoin';ordinals=@(2,2);prefix='MIR5_SCRIPTED_MP'},
            @{fixture='scripted-effects-multiplayer';phase='restart';ordinals=@(3,3);prefix='MIR5_SCRIPTED_MP'}
          )
          foreach($case in $cases){
            foreach($opponent in @('valid','wrong-second-ordinal')){
              $fixtureCase=$case.fixture;$markerPrefix=$case.prefix
              $script:ordinals=@($case.ordinals)
              if($opponent-ceq'wrong-second-ordinal'){$script:ordinals[1]=9}
              $script:logText=''
              $script:launches=[Collections.Generic.List[string]]::new()
              $script:order=[Collections.Generic.List[string]]::new()
              $failure=$null;$actors=@()
              try{$actors=@(Start-Clients $case.phase)}catch{$failure=$_.Exception.Message}
              if($opponent-ceq'valid'){
                if($null-ne$failure){throw "valid $($case.fixture)/$($case.phase) joins rejected: $failure"}
                if($actors.Count-ne2 -or $actors[0].name-cne"client-$($case.phase)-en" -or $actors[1].name-cne"client-$($case.phase)-de"){
                  throw 'client starter lost ordered actor records'
                }
              }elseif($failure-cne'expected client join absent'){throw 'incorrect second join ordinal accepted'}
              if(($script:order-join',')-cne'start,wait,start,wait'){throw 'client startups lost serialized join waits'}
            }
          }
        '''
        result = subprocess.run(
            ["pwsh", "-NoLogo", "-NoProfile", "-Command", script],
            capture_output=True, text=True,
            env=dict(os.environ, MIR_TEST_SESSION=str(SESSION)), check=False)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_private_display_ready_receipts_are_typed_and_failed_starts_clean_their_live_child(self):
        script = r'''
          $ErrorActionPreference='Stop'; Set-StrictMode -Version Latest
          $tokens=$null;$errors=$null
          $ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_SESSION,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw $errors[0].Message}
          $names=@('Get-SessionHash','Test-Within','Assert-NoReparse','Resolve-Existing','Read-DisplayReady','Assert-PrivateDisplayChildIdentity','Get-PrivateDisplayProbePythonPin','Assert-PrivateDisplayInterpreterPin','Complete-PrivateDisplayOutput','Stop-PrivateDisplayChild','Start-PrivateDisplay','Stop-PrivateDisplay')
          foreach($name in $names){
            $node=@($ast.FindAll({param($candidate)$candidate-is[Management.Automation.Language.FunctionDefinitionAst]-and$candidate.Name-ceq$name},$true))
            if($node.Count-ne1){throw "private display definition is absent or ambiguous:$name"}
            Invoke-Expression $node[0].Extent.Text
          }
          function Assert-Session([bool]$Condition,[string]$Message){if(-not$Condition){throw $Message}}
          $workroot=[IO.Path]::GetFullPath($env:MIR_TEST_WORK);$null=New-Item -ItemType Directory -Path $workroot -Force
          function Resolve-BuildOutput([string]$Path,[string]$Label){
            $full=[IO.Path]::GetFullPath($Path)
            if(-not$full.StartsWith($workroot,[StringComparison]::OrdinalIgnoreCase)){throw "$Label escapes workroot"}
            return $full
          }
          function Resolve-BuildInput([string]$Path,[string]$Type,[string]$Label){
            if(-not(Test-Path -LiteralPath $Path -PathType $Type)){throw "$Label is absent"}
            return Resolve-BuildOutput $Path $Label
          }
          $encoding=[Text.UTF8Encoding]::new($false)
          $fake=Join-Path $workroot 'fake-display.ps1'
          $fakeBody=@'
param([Parameter(ValueFromRemainingArguments=$true)]$rest)
$encoding=[Text.UTF8Encoding]::new($false)
[IO.File]::WriteAllText($env:MIR_TEST_PID,$PID,$encoding)
if($env:MIR_TEST_DISPLAY_MODE -ceq 'bad-ready'){
  [IO.File]::WriteAllText($env:MIR_TEST_READY,'{"kind":"bad"}',$encoding)
  while($true){$line=[Console]::In.ReadLine();if($null-eq$line){exit 0};if($line-ceq'stop'){[IO.File]::WriteAllText($env:MIR_TEST_STOPPED,'stopped',$encoding);exit 0}}
}
if($env:MIR_TEST_DISPLAY_MODE -ceq 'linger'){
  [IO.File]::WriteAllText($env:MIR_TEST_READY,$env:MIR_TEST_VALID_READY,$encoding)
  Start-Sleep -Milliseconds 400
  exit 0
}
if($env:MIR_TEST_DISPLAY_MODE -ceq 'success'){
  [IO.File]::WriteAllText($env:MIR_TEST_READY,$env:MIR_TEST_VALID_READY,$encoding)
  while($true){$line=[Console]::In.ReadLine();if($null-eq$line){exit 0};if($line-ceq'stop'){[IO.File]::WriteAllText($env:MIR_TEST_RESULT,$env:MIR_TEST_VALID_RESULT,$encoding);exit 0}}
}
throw 'unexpected fake display mode'
'@
          [IO.File]::WriteAllText($fake,$fakeBody,$encoding)
          $pwsh=(Get-Command pwsh -ErrorAction Stop).Source
          $pythonHash=(Get-FileHash -LiteralPath $pwsh -Algorithm SHA256).Hash.ToUpperInvariant()
          $probe=Join-Path $workroot 'probe.py';[IO.File]::WriteAllText($probe,("PINS = {`n  '"+$pwsh+"': '"+$pythonHash+"',`n}`n"),$encoding)
          $script:linuxPrivateDisplays=[ordered]@{python=$pwsh;display_cli=$fake;display_module_sha256=('A'*64);checkout=$workroot;probe_display=$probe;probe_display_sha256=(Get-FileHash -LiteralPath $probe -Algorithm SHA256).Hash.ToUpperInvariant()}
          function New-Role([string]$Name){
            $root=Join-Path $workroot $Name;$null=New-Item -ItemType Directory -Path $root
            return [ordered]@{locale='en';role='client-en';display=':193';geometry='1280x720';plan=(Join-Path $root 'plan.json');plan_sha256=('A'*64);ready=(Join-Path $root 'display-ready.json');result=(Join-Path $root 'display-result.json');role_root=$root;authority=(Join-Path $root 'authority')}
          }
          function New-Ready($Role){
            [ordered]@{kind='MIRLinuxLibraryDisplayReadyV1';role='client-en';display=':193';geometry=@(1280,720);display_identity=[ordered]@{pid=[Int64]101;start_ticks=[Int64]102;session_id=[Int64]103};display_binding=[ordered]@{};viewer_binding=[ordered]@{};authority_device_inode=@(1,2);factorio_processes=0}
          }
          function Refuses([scriptblock]$Block,[string]$Name){$failed=$false;try{&$Block}catch{$failed=$true};if(-not$failed){throw "private display receipt admitted:$Name"}}
          $typed=New-Role 'typed'
          $typedReady=New-Ready $typed
          [IO.File]::WriteAllText($typed.ready,($typedReady|ConvertTo-Json -Compress),$encoding)
          $actual=Read-DisplayReady $typed
          if($actual.geometry[0]-ne1280-or$actual.geometry[1]-ne720){throw 'typed geometry was not retained'}
          $typedReady.geometry='1280x720'
          [IO.File]::WriteAllText($typed.ready,($typedReady|ConvertTo-Json -Compress),$encoding)
          Refuses {Read-DisplayReady $typed|Out-Null} 'legacy geometry string'
          $bad=New-Role 'bad'
          $workroot=$bad.role_root
          $env:MIR_TEST_DISPLAY_MODE='bad-ready';$env:MIR_TEST_READY=$bad.ready;$env:MIR_TEST_PID=Join-Path $bad.role_root 'child.pid';$env:MIR_TEST_STOPPED=Join-Path $bad.role_root 'stopped'
          $failure=$null
          try{Start-PrivateDisplay $bad|Out-Null}catch{$failure=$_.Exception.Message}
          if($failure-notmatch'private display ready receipt differs'){throw "malformed ready failure differs:$failure"}
          if(-not(Test-Path -LiteralPath $env:MIR_TEST_STOPPED)){throw 'failed start did not stop its live child'}
          $badPid=[int](Get-Content -LiteralPath $env:MIR_TEST_PID -Raw)
          if($null-ne(Get-Process -Id $badPid -ErrorAction SilentlyContinue)){throw 'failed start left its display child live'}
          $linger=New-Role 'linger';$lingerReady=New-Ready $linger
          $workroot=$linger.role_root
          $env:MIR_TEST_DISPLAY_MODE='linger';$env:MIR_TEST_READY=$linger.ready;$env:MIR_TEST_PID=Join-Path $linger.role_root 'child.pid';$env:MIR_TEST_VALID_READY=($lingerReady|ConvertTo-Json -Compress)
          $display=Start-PrivateDisplay $linger
          $lingerPid=[int](Get-Content -LiteralPath $env:MIR_TEST_PID -Raw)
          $closedInput=[pscustomobject]@{}
          $closedInput|Add-Member -MemberType ScriptMethod -Name WriteLine -Value {param([string]$Value)throw 'early stdin closed'}
          $closedInput|Add-Member -MemberType ScriptMethod -Name Close -Value {}
          $display.stdin=$closedInput
          $failure=$null
          try{Stop-PrivateDisplay $display}catch{$failure=$_.Exception.Message}
          if($failure-notmatch'private display stdin stop failed'){throw "early stdin failure differs:$failure"}
          if($null-ne(Get-Process -Id $lingerPid -ErrorAction SilentlyContinue)){throw 'early stdin cleanup left its display child live'}
          function New-StopResult($Ready){
            [ordered]@{kind='MIRLinuxLibraryDisplayResultV1';status='stop';role='client-en';display=':193';geometry=@(1280,720);display_identity=[ordered]@{pid=[Int64]$Ready.display_identity.pid;start_ticks=[Int64]$Ready.display_identity.start_ticks;session_id=[Int64]$Ready.display_identity.session_id};factorio_processes=0;cleanup_errors=@();pins_rechecked=$true;display_exit=0;global_display_restored=$true;private_viewer_restored=$true;authority_removed=$true}
          }
          function Assert-ResultContinuityRefusal([string]$Name,[scriptblock]$Mutate){
            $role=New-Role ('result-'+$Name);$ready=New-Ready $role;$result=New-StopResult $ready;& $Mutate $result
            $workroot=$role.role_root;$env:MIR_TEST_DISPLAY_MODE='success';$env:MIR_TEST_READY=$role.ready;$env:MIR_TEST_PID=Join-Path $role.role_root 'child.pid';$env:MIR_TEST_VALID_READY=($ready|ConvertTo-Json -Compress);$env:MIR_TEST_RESULT=$role.result;$env:MIR_TEST_VALID_RESULT=($result|ConvertTo-Json -Compress)
            $display=Start-PrivateDisplay $role;$childPid=[int](Get-Content -LiteralPath $env:MIR_TEST_PID -Raw);$failure=$null
            try{Stop-PrivateDisplay $display}catch{$failure=$_.Exception.Message}
            if($failure-notmatch'private display restoration receipt differs'){throw "result continuity failure differs:$Name/$failure"}
            if($null-ne(Get-Process -Id $childPid -ErrorAction SilentlyContinue)){throw "result continuity cleanup left its child live:$Name"}
          }
          $success=New-Role 'result-success';$successReady=New-Ready $success;$successResult=New-StopResult $successReady
          $workroot=$success.role_root;$env:MIR_TEST_DISPLAY_MODE='success';$env:MIR_TEST_READY=$success.ready;$env:MIR_TEST_PID=Join-Path $success.role_root 'child.pid';$env:MIR_TEST_VALID_READY=($successReady|ConvertTo-Json -Compress);$env:MIR_TEST_RESULT=$success.result;$env:MIR_TEST_VALID_RESULT=($successResult|ConvertTo-Json -Compress)
          $display=Start-PrivateDisplay $success;Stop-PrivateDisplay $display
          if(-not$display.closed){throw 'matching display result was not accepted'}
          Assert-ResultContinuityRefusal 'display' {param($result)$result.display=':194'}
          Assert-ResultContinuityRefusal 'geometry' {param($result)$result.geometry=@([Int64]1281,[Int64]720)}
          Assert-ResultContinuityRefusal 'identity' {param($result)$result.display_identity.pid=[Int64]104}
        '''
        with tempfile.TemporaryDirectory(prefix="mir5-private-display-", dir=ROOT / "build/tmp") as work:
            result = subprocess.run(
                ["pwsh", "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", script],
                capture_output=True, text=True,
                env={**os.environ, "MIR_TEST_SESSION": str(SESSION), "MIR_TEST_WORK": work},
                check=False,
            )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_private_display_continuity_normalizes_verified_tuple_bindings_and_retains_probe_failure(self):
        """Run the Session's actual no-X continuity child against JSON receipt shapes."""
        old_source = subprocess.run(
            ["git", "show", "c528c3990ab3479760537cc7208bd69423f7d4fd:tools/Invoke-MultiplayerSession.ps1"],
            cwd=ROOT, capture_output=True, check=False,
        )
        self.assertEqual(old_source.returncode, 0, old_source.stderr.decode("utf-8", "replace"))
        script = r'''
          $ErrorActionPreference='Stop';Set-StrictMode -Version Latest
          $tokens=$null;$errors=$null;$ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_SESSION_UNDER_TEST,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw $errors[0].Message}
          foreach($name in @('Assert-Session','Get-SessionHash','Assert-PrivateDisplayContinuity')){
            $node=@($ast.FindAll({param($candidate)$candidate-is[Management.Automation.Language.FunctionDefinitionAst]-and$candidate.Name-ceq$name},$true))
            if($node.Count-ne1){throw "continuity definition is absent or ambiguous:$name"}
            Invoke-Expression $node[0].Extent.Text
          }
          $encoding=[Text.UTF8Encoding]::new($false)
          $root=[IO.Path]::GetFullPath($env:MIR_TEST_WORK);$null=New-Item -ItemType Directory -Path $root -Force
          $python=$env:MIR_TEST_PYTHON;$pythonHash=(Get-FileHash -LiteralPath $python -Algorithm SHA256).Hash.ToUpperInvariant()
          $realPython=(& $python -c 'import os,sys;print(os.path.realpath(sys.executable))').Trim()
          if([string]::IsNullOrWhiteSpace($realPython)){throw 'actual Python path is absent'}
          $pythonJson=$realPython|ConvertTo-Json -Compress;$pythonHashJson=$pythonHash|ConvertTo-Json -Compress
          $authority=Join-Path $root 'authority';[IO.File]::WriteAllText($authority,'test authority',$encoding)
          $env:MIR_TEST_AUTHORITY=$authority
          $probe=Join-Path $root 'probe.py'
          $probeTemplate=@'
import builtins
import io
import os
import stat
import sys
from pathlib import Path

PINS = {__PYTHON__: __PYTHON_HASH__}
_open = builtins.open
_readlink = os.readlink
_lstat = os.lstat

class ReceiptStat:
    st_mode = stat.S_IFREG | 0o600
    st_dev = 501
    st_ino = 502

def fake_open(path, *args, **kwargs):
    if str(path) == '/proc/31337/stat':
        tail = ['S', '0', '0', '4242'] + ['0'] * 15 + ['999']
        return io.StringIO('31337 (mir display) ' + ' '.join(tail))
    return _open(path, *args, **kwargs)

def fake_readlink(path):
    if str(path) == '/proc/31337/exe':
        return sys.executable
    return _readlink(path)

def fake_lstat(path):
    if os.path.abspath(str(path)) == os.path.abspath(os.environ['MIR_TEST_AUTHORITY']):
        return ReceiptStat()
    return _lstat(path)

builtins.open = fake_open
os.readlink = fake_readlink
os.lstat = fake_lstat

def display_binding(server, socket, lock):
    value = {
        'socket_device_inode': [40, 10],
        'lock_device_inode': [40, 11],
        'uid': 1000,
        'pid': server.pid,
        'listeners': [('/tmp/.X11-unix/X193', '601'), ('@/tmp/.X11-unix/X193', '602')],
    }
    if os.environ.get('MIR_TEST_CONTINUITY_MODE') == 'mismatch':
        value['uid'] = 1001
    if os.environ.get('MIR_TEST_CONTINUITY_MODE') == 'unsupported':
        value['listeners'] = {'not-a-json-binding'}
    return value

def viewer_binding(server, path):
    return {
        'device_inode': [40, 12],
        'uid': 1000,
        'mode': '0600',
        'listener': ('runtime/viewer.sock', '603'),
        'pid': server.pid,
        'working_directory': '/owned/role-root',
    }

def no_network_sockets(pid):
    if pid != 31337:
        raise RuntimeError('unexpected display PID')
'@
          [IO.File]::WriteAllText($probe,$probeTemplate.Replace('__PYTHON__',$pythonJson).Replace('__PYTHON_HASH__',$pythonHashJson),$encoding)
          $ready=Join-Path $root 'display-ready.json'
          $receipt=[ordered]@{
            display=':193'
            display_identity=[ordered]@{pid=[Int64]31337;session_id=[Int64]4242;start_ticks=[Int64]999}
            display_binding=[ordered]@{socket_device_inode=@(40,10);lock_device_inode=@(40,11);uid=[Int64]1000;pid=[Int64]31337;listeners=@(@('/tmp/.X11-unix/X193','601'),@('@/tmp/.X11-unix/X193','602'))}
            viewer_binding=[ordered]@{device_inode=@(40,12);uid=[Int64]1000;mode='0600';listener=@('runtime/viewer.sock','603');pid=[Int64]31337;working_directory='/owned/role-root'}
            authority_device_inode=@(501,502)
          }
          if($env:MIR_TEST_MODE-ceq'wrong-type'){$receipt.display_binding.uid=$true}
          [IO.File]::WriteAllText($ready,($receipt|ConvertTo-Json -Depth 10 -Compress),$encoding)
          $script:linuxPrivateDisplays=[ordered]@{python=$python;probe_display=$probe;probe_display_sha256=(Get-SessionHash $probe)}
          $display=[pscustomobject]@{ready=$receipt;role=[pscustomobject]@{ready=$ready;authority=$authority}}
          $env:MIR_TEST_CONTINUITY_MODE=$env:MIR_TEST_MODE
          $failure=$null;try{Assert-PrivateDisplayContinuity $display}catch{$failure=$_.Exception.Message}
          switch($env:MIR_TEST_EXPECT){
            'old-refusal' {
              if($failure-notmatch'private display continuity probe refused$'){throw "old tuple/list mismatch was not reproduced:$failure"}
            }
            'pass' {
              if($null-ne$failure){throw "normalized tuple/list binding was refused:$failure"}
            }
            'mismatch' {
              if($failure-notmatch'private display continuity probe refused: exit=1;' -or $failure-notmatch'RuntimeError: display binding differs'){throw "binding mismatch lost its bounded Python failure:$failure"}
            }
            'unsupported' {
              if($failure-notmatch'private display continuity probe refused: exit=1;' -or $failure-notmatch'RuntimeError: binding JSON value differs'){throw "unsupported binding shape was admitted or obscured:$failure"}
            }
            'wrong-type' {
              if($failure-notmatch'private display continuity probe refused: exit=1;' -or $failure-notmatch'RuntimeError: display binding differs'){throw "numeric binding type substitution was admitted:$failure"}
            }
            default {throw 'unknown continuity expectation'}
          }
          'PASS actual continuity Python tuple/list normalization and refusal evidence'
        '''
        with tempfile.TemporaryDirectory(prefix="mir5-display-continuity-", dir=ROOT / "build/tmp") as work:
            old_session = Path(work) / "Invoke-MultiplayerSession-c528.ps1"
            old_session.write_bytes(old_source.stdout)
            cases = (
                ("old", old_session, "valid", "old-refusal"),
                ("current", SESSION, "valid", "pass"),
                ("mismatch", SESSION, "mismatch", "mismatch"),
                ("unsupported", SESSION, "unsupported", "unsupported"),
                ("wrong-type", SESSION, "wrong-type", "wrong-type"),
            )
            for name, source, mode, expected in cases:
                result = subprocess.run(
                    ["pwsh", "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", script],
                    capture_output=True, text=True,
                    env={**os.environ, "MIR_TEST_SESSION_UNDER_TEST": str(source), "MIR_TEST_WORK": str(Path(work) / name), "MIR_TEST_PYTHON": sys.executable, "MIR_TEST_MODE": mode, "MIR_TEST_EXPECT": expected},
                    check=False,
                )
                self.assertEqual(result.returncode, 0, name + ": " + result.stdout + result.stderr)

    def test_composed_session_entry_accepts_only_the_pinned_canonical_display_cli_outside_its_runtime_checkout(self):
        """Exercise the exact session assignment before any display or game start."""
        old_source = subprocess.run(
            ["git", "show", "e794de8b198e1b53affcb9bbd7291a5b7c8cf1cb:tools/Invoke-MultiplayerSession.ps1"],
            cwd=ROOT, capture_output=True, check=False,
        )
        self.assertEqual(old_source.returncode, 0, old_source.stderr.decode("utf-8", "replace"))
        script = r'''
          $ErrorActionPreference='Stop';Set-StrictMode -Version Latest
          $tokens=$null;$errors=$null
          $ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_SESSION_UNDER_TEST,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw $errors[0].Message}
          $names=@('Assert-Session','Get-SessionHash','Test-Within','Assert-NoReparse','Resolve-Existing','Resolve-BuildInput')
          if($env:MIR_TEST_EXPECT-ceq'new'){$names+=@('Resolve-PrivateDisplayCli','Assert-PrivateDisplayProgramPins')}
          foreach($name in $names){
            $node=@($ast.FindAll({param($candidate)$candidate-is[Management.Automation.Language.FunctionDefinitionAst]-and$candidate.Name-ceq$name},$true))
            if($node.Count-ne1){throw "session definition is absent or ambiguous:$name"}
            Invoke-Expression $node[0].Extent.Text
          }
          $entry=@($ast.FindAll({param($candidate)
            $candidate -is [Management.Automation.Language.AssignmentStatementAst] -and
            $candidate.Left.Extent.Text -ceq '$linuxPrivateDisplays.display_cli'
          },$true))
          if($entry.Count-ne1){throw 'session display CLI entry is absent or ambiguous'}
          $encoding=[Text.UTF8Encoding]::new($false)
          $repoRoot=Join-Path $env:MIR_TEST_WORK 'repo';$buildRoot=Join-Path $repoRoot 'build'
          $null=New-Item -ItemType Directory -Path (Join-Path $repoRoot 'tools/lib/validation') -Force
          $null=New-Item -ItemType Directory -Path $buildRoot -Force
          function Write-Program([string]$Path,[string]$Body,[string]$ModuleBody){
            $null=New-Item -ItemType Directory -Path (Split-Path -Parent $Path) -Force
            [IO.File]::WriteAllText($Path,$Body,$encoding)
            $module=Join-Path (Split-Path -Parent $Path) 'lib/validation/LinuxLibraryDisplay.py'
            $null=New-Item -ItemType Directory -Path (Split-Path -Parent $module) -Force
            [IO.File]::WriteAllText($module,$ModuleBody,$encoding)
            return $module
          }
          function Set-ProgramPins([string]$Path,[string]$Module){
            $script:linuxPrivateDisplays=[ordered]@{
              display_cli=$Path
              display_cli_sha256=(Get-SessionHash $Path)
              display_module_sha256=(Get-SessionHash $Module)
            }
          }
          function Invoke-SessionDisplayEntry{
            Invoke-Expression $entry[0].Extent.Text
          }
          $canonical=Join-Path $repoRoot 'tools/Invoke-LibraryLinuxDisplay.py'
          $canonicalModule=Write-Program $canonical 'canonical-cli' 'canonical-module'
          Set-ProgramPins $canonical $canonicalModule
          $failure=$null;try{Invoke-SessionDisplayEntry}catch{$failure=$_.Exception.Message}
          if($env:MIR_TEST_EXPECT-ceq'old'){
            if($failure-notmatch'private display CLI is outside checkout build'){throw "old session entry did not reproduce the composed failure:$failure"}
            'PASS old composed session entry refused canonical CLI'
            return
          }
          if($null-ne$failure-or$linuxPrivateDisplays.display_cli-cne(Resolve-Path -LiteralPath $canonical).Path){throw "new session entry did not admit canonical CLI:$failure"}
          $external=Join-Path $env:MIR_TEST_WORK 'outside/Invoke-LibraryLinuxDisplay.py'
          $externalModule=Write-Program $external 'canonical-cli' 'canonical-module';Set-ProgramPins $external $externalModule
          $failure=$null;try{Invoke-SessionDisplayEntry}catch{$failure=$_.Exception.Message}
          if($failure-notmatch'neither checkout build input nor canonical CLI'){throw "external same-hash CLI was admitted:$failure"}
          $legacy=Join-Path $buildRoot 'legacy/Invoke-LibraryLinuxDisplay.py'
          $legacyModule=Write-Program $legacy 'legacy-cli' 'legacy-module';Set-ProgramPins $legacy $legacyModule
          $failure=$null;try{Invoke-SessionDisplayEntry}catch{$failure=$_.Exception.Message}
          if($null-ne$failure-or$linuxPrivateDisplays.display_cli-cne(Resolve-Path -LiteralPath $legacy).Path){throw "legacy build CLI changed:$failure"}
          Set-ProgramPins $canonical $canonicalModule;$linuxPrivateDisplays.display_module_sha256=('0'*64)
          $failure=$null;try{Invoke-SessionDisplayEntry}catch{$failure=$_.Exception.Message}
          if($failure-notmatch'private display module hash differs'){throw "wrong sibling module hash was admitted:$failure"}
          'PASS composed session display CLI admission'
        '''
        with tempfile.TemporaryDirectory(prefix="mir5-composed-display-entry-", dir=ROOT / "build/tmp") as work:
            old_session = Path(work) / "Invoke-MultiplayerSession-e794.ps1"
            old_session.write_bytes(old_source.stdout)
            for name, source, expected in (("old", old_session, "old"), ("new", SESSION, "new")):
                result = subprocess.run(
                    ["pwsh", "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", script],
                    capture_output=True, text=True,
                    env={**os.environ, "MIR_TEST_SESSION_UNDER_TEST": str(source), "MIR_TEST_WORK": str(Path(work) / name), "MIR_TEST_EXPECT": expected},
                    check=False,
                )
                self.assertEqual(result.returncode, 0, name + ": " + result.stdout + result.stderr)

    def test_private_display_result_continuity_rejects_57b8_substitutions(self):
        old_source = subprocess.run(
            ["git", "show", "57b8cd6da9b07a76f6b328dc7442d0c223c1c619:tools/Invoke-MultiplayerSession.ps1"],
            cwd=ROOT, capture_output=True, check=False,
        )
        self.assertEqual(old_source.returncode, 0, old_source.stderr.decode("utf-8", "replace"))
        script = r'''
          $ErrorActionPreference='Stop'; Set-StrictMode -Version Latest
          $tokens=$null;$errors=$null;$ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_SESSION_UNDER_TEST,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw $errors[0].Message}
          $names=@('Get-SessionHash','Test-Within','Assert-NoReparse','Resolve-Existing','Read-DisplayReady','Assert-PrivateDisplayChildIdentity','Get-PrivateDisplayProbePythonPin','Assert-PrivateDisplayInterpreterPin','Complete-PrivateDisplayOutput','Stop-PrivateDisplayChild','Start-PrivateDisplay','Stop-PrivateDisplay')
          # The 57b8 counterfactual first neutralizes its unrelated StrictMode
          # stdin-message evaluation defect, then isolates its result-policy fields.
          foreach($name in $names){$node=@($ast.FindAll({param($candidate)$candidate-is[Management.Automation.Language.FunctionDefinitionAst]-and$candidate.Name-ceq$name},$true));if($node.Count-ne1){throw "private display definition is absent or ambiguous:$name"};$text=$node[0].Extent.Text;if($name-ceq'Stop-PrivateDisplay'-and$env:MIR_TEST_EXPECT_REJECT-cne'true'){$text=$text.Replace('$stdinFailure=Stop-PrivateDisplayChild $Display.process $Display.stdin $Display.identity','$null=$Display.stdin.WriteLine(''stop'');$Display.stdin.Close();Assert-Session ($Display.process.WaitForExit(15000)) ''counterfactual display did not stop'';$stdinFailure=$null').Replace('Assert-Session ($null-eq$stdinFailure) (''private display stdin stop failed: ''+$stdinFailure.Exception.Message)','$null=$null');if($text-notmatch'counterfactual display did not stop'){throw '57b8 counterfactual teardown replacement did not apply'}};Invoke-Expression $text}
          function Assert-Session([bool]$Condition,[string]$Message){if(-not$Condition-and$env:MIR_TEST_EXPECT_REJECT-cne'true'-and$Message-like'private display stdin stop failed:*'){return};if(-not$Condition){throw $Message}}
          $workroot=[IO.Path]::GetFullPath($env:MIR_TEST_WORK);$null=New-Item -ItemType Directory -Path $workroot -Force
          function Resolve-BuildOutput([string]$Path,[string]$Label){$full=[IO.Path]::GetFullPath($Path);if(-not$full.StartsWith($workroot,[StringComparison]::OrdinalIgnoreCase)){throw "$Label escapes workroot"};return $full}
          function Resolve-BuildInput([string]$Path,[string]$Type,[string]$Label){if(-not(Test-Path -LiteralPath $Path -PathType $Type)){throw "$Label is absent"};return Resolve-BuildOutput $Path $Label}
          $encoding=[Text.UTF8Encoding]::new($false);$fake=Join-Path $workroot 'fake-display.ps1'
          [IO.File]::WriteAllText($fake,@'
param([Parameter(ValueFromRemainingArguments=$true)]$rest)
$encoding=[Text.UTF8Encoding]::new($false)
[IO.File]::WriteAllText($env:MIR_TEST_PID,$PID,$encoding)
[IO.File]::WriteAllText($env:MIR_TEST_READY,$env:MIR_TEST_VALID_READY,$encoding)
# Publishing readiness promises that the PID handoff is already complete.
# Keep later startup work pending so the parent must rely on that ordering.
Start-Sleep -Milliseconds 250
while($true){$line=[Console]::In.ReadLine();if($null-eq$line){exit 0};if($line-ceq'stop'){[IO.File]::WriteAllText($env:MIR_TEST_RESULT,$env:MIR_TEST_VALID_RESULT,$encoding);exit 0}}
'@,$encoding)
          $pwsh=(Get-Command pwsh -ErrorAction Stop).Source;$pythonHash=(Get-FileHash -LiteralPath $pwsh -Algorithm SHA256).Hash.ToUpperInvariant();$probe=Join-Path $workroot 'probe.py';[IO.File]::WriteAllText($probe,("PINS = {`n  '"+$pwsh+"': '"+$pythonHash+"',`n}`n"),$encoding)
          $script:linuxPrivateDisplays=[ordered]@{python=$pwsh;display_cli=$fake;display_module_sha256=('A'*64);checkout=$workroot;probe_display=$probe;probe_display_sha256=(Get-FileHash -LiteralPath $probe -Algorithm SHA256).Hash.ToUpperInvariant()}
          function New-Role([string]$Name){$root=Join-Path $workroot $Name;$null=New-Item -ItemType Directory -Path $root;[ordered]@{locale='en';role='client-en';display=':193';geometry='1280x720';plan=(Join-Path $root 'plan.json');plan_sha256=('A'*64);ready=(Join-Path $root 'display-ready.json');result=(Join-Path $root 'display-result.json');role_root=$root;authority=(Join-Path $root 'authority')}}
          function New-Ready(){[ordered]@{kind='MIRLinuxLibraryDisplayReadyV1';role='client-en';display=':193';geometry=@(1280,720);display_identity=[ordered]@{pid=[Int64]101;start_ticks=[Int64]102;session_id=[Int64]103};display_binding=[ordered]@{};viewer_binding=[ordered]@{};authority_device_inode=@(1,2);factorio_processes=0}}
          function New-Result($Ready){[ordered]@{kind='MIRLinuxLibraryDisplayResultV1';status='stop';role='client-en';display=':193';geometry=@(1280,720);display_identity=[ordered]@{pid=[Int64]$Ready.display_identity.pid;start_ticks=[Int64]$Ready.display_identity.start_ticks;session_id=[Int64]$Ready.display_identity.session_id};factorio_processes=0;global_display_restored=$true;private_viewer_restored=$true;authority_removed=$true}}
          function Exercise([string]$Name,[scriptblock]$Mutate){$role=New-Role $Name;$ready=New-Ready;$result=New-Result $ready;& $Mutate $result;$workroot=$role.role_root;$env:MIR_TEST_READY=$role.ready;$env:MIR_TEST_PID=Join-Path $role.role_root 'child.pid';$env:MIR_TEST_VALID_READY=($ready|ConvertTo-Json -Compress);$env:MIR_TEST_RESULT=$role.result;$env:MIR_TEST_VALID_RESULT=($result|ConvertTo-Json -Compress);$display=Start-PrivateDisplay $role;$childPid=[int](Get-Content -LiteralPath $env:MIR_TEST_PID -Raw);$failure=$null;try{Stop-PrivateDisplay $display}catch{$failure=$_.Exception.Message};if($env:MIR_TEST_EXPECT_REJECT-ceq'true'){if($failure-notmatch'private display restoration receipt differs'){throw "continuity refusal differs:$Name/$failure"}}elseif($null-ne$failure-or-not$display.closed){throw "57b8 admitted-state counterfactual differs:$Name/$failure"};if($null-ne(Get-Process -Id $childPid -ErrorAction SilentlyContinue)){throw "continuity cleanup left child live:$Name"}}
          Exercise 'display' {param($value)$value.display=':194'}
          Exercise 'geometry' {param($value)$value.geometry=@([Int64]1281,[Int64]720)}
          Exercise 'identity' {param($value)$value.display_identity.session_id=[Int64]104}
        '''
        with tempfile.TemporaryDirectory(prefix="mir5-display-result-", dir=ROOT / "build/tmp") as work:
            old_session = Path(work) / "Invoke-MultiplayerSession-57b8.ps1"
            old_session.write_bytes(old_source.stdout)
            for name, source, expect_reject in (("current", SESSION, "true"), ("old", old_session, "false")):
                result = subprocess.run(
                    ["pwsh", "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", script],
                    capture_output=True, text=True,
                    env={**os.environ, "MIR_TEST_SESSION_UNDER_TEST": str(source), "MIR_TEST_WORK": str(Path(work) / name), "MIR_TEST_EXPECT_REJECT": expect_reject},
                    check=False,
                )
                self.assertEqual(result.returncode, 0, name + ": " + result.stdout + result.stderr)

    def test_private_display_client_graphics_roots_are_phase_local(self):
        script = r'''
          $ErrorActionPreference='Stop'; Set-StrictMode -Version Latest
          $tokens=$null;$errors=$null
          $ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_SESSION,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw $errors[0].Message}
          $node=@($ast.FindAll({param($candidate)$candidate-is[Management.Automation.Language.FunctionDefinitionAst]-and$candidate.Name-ceq'Start-Clients'},$true))
          if($node.Count-ne1){throw 'actual client starter missing or ambiguous'}
          Invoke-Expression $node[0].Extent.Text
          function Assert-Session([bool]$Condition,[string]$Message){if(-not$Condition){throw $Message}}
          $root=[IO.Path]::GetFullPath($env:MIR_TEST_WORK)
          $serverWriteData=Join-Path $root 'server';$null=New-Item -ItemType Directory -Path $serverWriteData
          $clients=@()
          foreach($locale in @('en','de')){
            $write=Join-Path $root ('client-'+$locale);$null=New-Item -ItemType Directory -Path $write
            $clients+=[pscustomobject]@{name=$(if($locale-ceq'en'){'MIR5English'}else{'MIR5Deutsch'});locale=$locale;config=(Join-Path $write 'client.ini');port=$(if($locale-ceq'en'){1001}else{1002});write_data=$write}
          }
          $authorities=@{}
          $displayByLocale=@{}
          foreach($client in $clients){
            $authority=Join-Path $client.write_data 'authority';[IO.File]::WriteAllText($authority,'authority',[Text.UTF8Encoding]::new($false))
            $authorities[$client.locale]=$authority;$displayByLocale[$client.locale]=[pscustomobject]@{role=[pscustomobject]@{authority=$authority;display=(':' + $(if($client.locale-ceq'en'){193}else{194}))}}
          }
          $linuxPrivateDisplays=[ordered]@{roles=@()};$library='unused';$serverPort=1000;$clientGraphics=@();$fixtureCase='library-multiplayer';$markerPrefix='MIR5_LIBRARY_MP';$apiClientConsumers=$false
           $script:serverLog='';$script:environments=[Collections.Generic.List[object]]::new();$script:continuity=@()
           function Assert-PrivateDisplayContinuity($Display){$script:continuity+=,[string]$Display.role.display}
          function Read-LogText([string]$Path){return $script:serverLog}
          function Start-Native([string]$Name,$NativeArguments,$Environment){
            if($null-eq$Environment){throw 'private display client lost its graphics environment'}
            $script:environments.Add([pscustomobject]@{name=$Name;environment=$Environment})
            $parts=$Name.Split('-');$phase=$parts[1];$locale=$parts[2]
            $join=@{initial=1;rejoin=2;restart=3}[$phase]
            $player=if($locale-ceq'en'){'MIR5English'}else{'MIR5Deutsch'}
            $script:serverLog+="[$markerPrefix`_JOIN] $player $join`n"
            return [pscustomobject]@{name=$Name}
          }
          function Wait-For([string]$Description,[scriptblock]$Predicate){if(-not(&$Predicate)){throw "missing expected $Description"};return $true}
          foreach($phase in @('initial','rejoin','restart')){
            $actors=@(Start-Clients $phase)
            if($actors.Count-ne2){throw "phase lost client actors:$phase"}
          }
          if($script:environments.Count-ne6){throw 'client graphics environments differ'}
           if((@($script:continuity|Sort-Object)-join',')-cne':193,:193,:193,:194,:194,:194'){throw 'client starts skipped their display continuity check'}
          $actual=[Collections.Generic.List[string]]::new()
          foreach($entry in $script:environments){
            $cache=[string]$entry.environment['XDG_CACHE_HOME'];$config=[string]$entry.environment['XDG_CONFIG_HOME']
            if(-not(Test-Path -LiteralPath $cache -PathType Container)-or-not(Test-Path -LiteralPath $config -PathType Container)){throw 'phase-local graphics directories are absent'}
            $cacheRelative=[IO.Path]::GetRelativePath($root,$cache).Replace('\','/')
            $configRelative=[IO.Path]::GetRelativePath($root,$config).Replace('\','/')
            $actual.Add($cacheRelative);$actual.Add($configRelative)
            if($cacheRelative-notmatch'^client-(en|de)/linux-graphics-(initial|rejoin|restart)/cache$'-or$configRelative-notmatch'^client-(en|de)/linux-graphics-(initial|rejoin|restart)/config$'){throw 'phase-local graphics root differs'}
          }
          if((@($actual|Sort-Object -Unique)).Count-ne12){throw 'client phases reused graphics paths'}
          foreach($client in $clients){
            if(Test-Path -LiteralPath (Join-Path $client.write_data 'linux-cache')){throw 'legacy shared cache root was recreated'}
            if(Test-Path -LiteralPath (Join-Path $client.write_data 'linux-config')){throw 'legacy shared config root was recreated'}
          }
          $before=@(Get-ChildItem -LiteralPath $root -Recurse -Force).Count
          $failure=$null;try{Start-Clients 'unknown'|Out-Null}catch{$failure=$_.Exception.Message}
          if($failure-cne'unknown client phase'){throw "unknown phase refusal differs:$failure"}
          if(@(Get-ChildItem -LiteralPath $root -Recurse -Force).Count-ne$before){throw 'unknown phase created graphics output'}
        '''
        with tempfile.TemporaryDirectory(prefix="mir5-phase-graphics-", dir=ROOT / "build/tmp") as work:
            result = subprocess.run(
                ["pwsh", "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", script],
                capture_output=True, text=True,
                env={**os.environ, "MIR_TEST_SESSION": str(SESSION), "MIR_TEST_WORK": work},
                check=False,
            )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_current_linux_private_display_session_reserves_cleanup_inside_leaf_deadline(self):
        script = r'''
          $ErrorActionPreference='Stop';Set-StrictMode -Version Latest
          $tokens=$null;$errors=$null
          $ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_SESSION,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw $errors[0].Message}
          $node=@($ast.FindAll({param($candidate)
            $candidate -is [Management.Automation.Language.AssignmentStatementAst] -and
            $candidate.Extent.Text.Contains('$deadline = [DateTime]::UtcNow.AddSeconds')
          },$true))
          if($node.Count-ne1){throw 'session deadline assignment is absent or ambiguous'}
          function Assert-Deadline([bool]$Discovery,$Displays,[int]$Expected){
            $standaloneIdentityDiscovery=$Discovery;$linuxPrivateDisplays=$Displays;$deadline=$null
            $before=[DateTime]::UtcNow;Invoke-Expression $node[0].Extent.Text
            $seconds=($deadline-$before).TotalSeconds
            if($seconds-lt($Expected-1)-or$seconds-gt($Expected+1)){throw "deadline differs:$Expected/$seconds"}
          }
          Assert-Deadline $false ([ordered]@{roles=@()}) 840
          Assert-Deadline $false $null 900
          Assert-Deadline $true ([ordered]@{roles=@()}) 180
        '''
        result = subprocess.run(
            ["pwsh", "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", script],
            capture_output=True, text=True,
            env={**os.environ, "MIR_TEST_SESSION": str(SESSION)}, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_linux_display_runtime_composition_derives_role_display_from_exact_nine_field_leaf_plans_before_native_preparation(self):
        script = r'''
          $ErrorActionPreference='Stop';Set-StrictMode -Version Latest
          $tokens=$null;$errors=$null
          $ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_WRAPPER,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw $errors[0].Message}
          function Assert-Session([bool]$Condition,[string]$Message){if(-not$Condition){throw $Message}}
          $script:leafFields=@('schema','kind','role','geometry','role_root','deadline_seconds','xtigervnc','xauth','probe_display')
          function Assert-CanonicalLeafPlan([Collections.IDictionary]$Plan,$Role,[string]$Label){
            Assert-Session ($Plan.Keys.Count-eq$script:leafFields.Count) ($Label+' plan field count differs')
            foreach($field in $script:leafFields){Assert-Session ($Plan.Contains($field)) ($Label+' plan field differs: '+$field)}
            Assert-Session (-not$Plan.Contains('display')) ($Label+' plan accepts a raw display field')
            Assert-Session ([string]$Plan.schema-ceq'MIRLinuxLibraryDisplayPlanV1'-and[string]$Plan.kind-ceq'MIRLinuxLibraryDisplayPlanV1'-and[string]$Plan.role-ceq[string]$Role.role) ($Label+' plan identity differs')
            Assert-Session ((@($Plan.geometry)-join',')-ceq'1280,720'-and[string]$Plan.role_root-ceq[string]$Role.role_root-and[int]$Plan.deadline_seconds-eq900) ($Label+' plan geometry or root differs')
            foreach($pinName in @('xtigervnc','xauth','probe_display')){
              $pin=$Plan[$pinName]
              Assert-Session ($pin-is[Collections.IDictionary]-and$pin.Keys.Count-eq3-and$pin.Contains('path')-and$pin.Contains('bytes')-and$pin.Contains('sha256')-and$pin.path-is[string]-and$pin.bytes-is[Int64]-and$pin.sha256-cmatch'^[A-Fa-f0-9]{64}$') ($Label+' '+$pinName+' pin differs')
            }
          }
          function New-Pin([string]$Path){$item=Get-Item -LiteralPath $Path -Force;[ordered]@{path=$item.FullName;bytes=[Int64]$item.Length;sha256=(Get-FileHash -LiteralPath $item.FullName -Algorithm SHA256).Hash.ToUpperInvariant()}}
          foreach($name in @('Assert-LinuxDisplayPinnedFile','Get-LinuxDisplayProbePythonPin','Invoke-LinuxDisplaySchema','New-LinuxPrivateDisplayRuntime')){
            $node=@($ast.FindAll({param($candidate)$candidate-is[Management.Automation.Language.FunctionDefinitionAst]-and$candidate.Name-ceq$name},$true))
            if($node.Count-ne1){throw "missing runtime composition definition:$name"};Invoke-Expression $node[0].Extent.Text
          }
          $root=[IO.Path]::GetFullPath($env:MIR_TEST_WORK);$input=Join-Path $root 'input-checkout';$null=New-Item -ItemType Directory -Path (Join-Path $input 'build/p') -Force
          $python=Join-Path $root 'python';[IO.File]::WriteAllText($python,'# fake Python',[Text.UTF8Encoding]::new($false))
          $cli=Join-Path $input 'tools/Invoke-LibraryLinuxDisplay.py';$null=New-Item -ItemType Directory -Path (Split-Path -Parent $cli) -Force;[IO.File]::WriteAllText($cli,'# fake CLI',[Text.UTF8Encoding]::new($false))
          $module=Join-Path $input 'tools/lib/validation/LinuxLibraryDisplay.py';$null=New-Item -ItemType Directory -Path (Split-Path -Parent $module) -Force;[IO.File]::WriteAllText($module,'# fake module',[Text.UTF8Encoding]::new($false))
          $xtigervnc=Join-Path $root 'Xtigervnc';[IO.File]::WriteAllText($xtigervnc,'# fake Xtigervnc',[Text.UTF8Encoding]::new($false))
          $xauth=Join-Path $root 'xauth';[IO.File]::WriteAllText($xauth,'# fake xauth',[Text.UTF8Encoding]::new($false))
          $pythonHash=(Get-FileHash -LiteralPath $python -Algorithm SHA256).Hash.ToUpperInvariant()
          $probe=Join-Path $root 'qualified-probe.py';[IO.File]::WriteAllText($probe,("PINS = {`n  '"+$python+"': '"+$pythonHash+"',`n}`n"),[Text.UTF8Encoding]::new($false))
          $probeHash=(Get-FileHash -LiteralPath $probe -Algorithm SHA256).Hash.ToUpperInvariant()
          $roles=@()
          foreach($locale in @('en','de')){
            $roleRoot=Join-Path $input ('build/p/input-'+$locale);$null=New-Item -ItemType Directory -Path $roleRoot
            $plan=[ordered]@{schema='MIRLinuxLibraryDisplayPlanV1';kind='MIRLinuxLibraryDisplayPlanV1';role=('client-'+$locale);geometry=@(1280,720);role_root=$roleRoot;deadline_seconds=900;xtigervnc=(New-Pin $xtigervnc);xauth=(New-Pin $xauth);probe_display=(New-Pin $probe)}
            $path=Join-Path $input ('plan-'+$locale+'.json');[IO.File]::WriteAllText($path,(ConvertTo-Json -InputObject $plan -Depth 10),[Text.UTF8Encoding]::new($false))
            $roles += [ordered]@{locale=$locale;role=('client-'+$locale);display=$(if($locale-ceq'en'){':193'}else{':194'});geometry='1280x720';plan=$path;plan_sha256=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash;ready=(Join-Path $roleRoot 'display-ready.json');result=(Join-Path $roleRoot 'display-result.json');role_root=$roleRoot;authority=(Join-Path $roleRoot 'authority')}
          }
          foreach($role in $roles){
            Assert-Session ($role.Keys.Count-eq10-and$role.Contains('display')-and$role.Contains('role')-and$role.Contains('plan')) 'caller role envelope is not the distinct ten-field display binding'
          }
          $binding=[ordered]@{python=$python;display_cli=$cli;display_cli_sha256=(Get-FileHash -LiteralPath $cli -Algorithm SHA256).Hash;display_module_sha256=(Get-FileHash -LiteralPath $module -Algorithm SHA256).Hash;checkout=$input;roles=$roles}
          $runtime=Join-Path $root 'runtime';$null=New-Item -ItemType Directory -Path $runtime
          $context=[pscustomobject]@{root=$runtime};$script:schemas=[Collections.Generic.List[object]]::new();$script:planSwapped=$false
          $schema={param($actualBinding,$actualRole,$label)
            $script:schemas.Add([pscustomobject]@{checkout=[string]$actualBinding.checkout;role=$actualRole;label=$label})
            $candidate=Get-Content -LiteralPath ([string]$actualRole.plan) -Raw|ConvertFrom-Json -AsHashtable
            Assert-CanonicalLeafPlan -Plan $candidate -Role $actualRole -Label $label
            if($label-ceq'private display en original'){
              $before=[IO.File]::ReadAllBytes([string]$actualRole.plan);$replacement=[regex]::Replace([Text.UTF8Encoding]::new($false).GetString($before),'"deadline_seconds"\s*:\s*900','"deadline_seconds": 800',1)
              $after=[Text.UTF8Encoding]::new($false).GetBytes($replacement)
              if($before.Length-ne$after.Length-or$replacement-ceq[Text.UTF8Encoding]::new($false).GetString($before)){throw 'same-size plan replacement model differs'}
              [IO.File]::WriteAllBytes([string]$actualRole.plan,$after);$script:planSwapped=$true
            }
            if($label-match'runtime'){
              if([string]$actualBinding.checkout-cne$context.root){throw 'runtime checkout was not the one governed context'}
            }
          }
          $derived=New-LinuxPrivateDisplayRuntime -Binding $binding -Context $context -SchemaInvoker $schema -ExpectedProbeSha256 $probeHash
          if(-not$script:planSwapped-or$script:schemas.Count-ne4 -or (@($script:schemas|Where-Object {$_.label-match'original'}).Count-ne2) -or (@($script:schemas|Where-Object {$_.label-match'runtime'}).Count-ne2)){throw 'original/runtime schema preflight count differs'}
          if($derived.Keys.Count-ne8-or$derived.probe_display-cne$probe-or$derived.probe_display_sha256-cne$probeHash){throw 'derived probe binding differs'}
          foreach($role in @($derived.roles)){
            if(-not $role.plan.StartsWith((Join-Path $runtime 'display-plans')) -or -not $role.authority.StartsWith($role.role_root)){throw 'derived role paths differ'}
            $plan=Get-Content -LiteralPath $role.plan -Raw|ConvertFrom-Json -AsHashtable
            Assert-CanonicalLeafPlan -Plan $plan -Role $role -Label ('derived '+[string]$role.locale)
            if($plan.role_root-cne$role.role_root-or$plan.probe_display.sha256-cne$derived.probe_display_sha256-or$plan.deadline_seconds-ne900){throw ('derived role plan changed non-role input: '+[string]$role.locale+'/'+[string]$plan.role_root+'/'+[string]$role.role_root+'/'+[string]$plan.probe_display.sha256+'/'+[string]$derived.probe_display_sha256+'/'+[string]$plan.deadline_seconds)}
          }
          $extraRoot=Join-Path $root 'extra-display';$null=New-Item -ItemType Directory -Path $extraRoot
          $extraRoles=@()
          foreach($role in $roles){
            $copy=[ordered]@{};foreach($entry in $role.GetEnumerator()){$copy[$entry.Key]=$entry.Value}
            $extraPlan=Get-Content -LiteralPath ([string]$role.plan) -Raw|ConvertFrom-Json -AsHashtable;$extraPlan.display=[string]$role.display
            $extraPath=Join-Path $input ('extra-plan-'+[string]$role.locale+'.json');[IO.File]::WriteAllText($extraPath,(ConvertTo-Json -InputObject $extraPlan -Depth 10),[Text.UTF8Encoding]::new($false))
            $copy.plan=$extraPath;$copy.plan_sha256=(Get-FileHash -LiteralPath $extraPath -Algorithm SHA256).Hash;$extraRoles += $copy
          }
          $extra=[ordered]@{};foreach($entry in $binding.GetEnumerator()){$extra[$entry.Key]=$entry.Value};$extra.roles=@($extraRoles)
          $extraCaught=$false;try{New-LinuxPrivateDisplayRuntime -Binding $extra -Context ([pscustomobject]@{root=$extraRoot}) -SchemaInvoker $schema -ExpectedProbeSha256 $probeHash|Out-Null}catch{$extraCaught=$true}
          if(-not$extraCaught-or(Test-Path -LiteralPath (Join-Path $extraRoot 'build'))){throw 'raw display leaf plan did not refuse before a runtime root'}
          $bad=[ordered]@{};foreach($entry in $binding.GetEnumerator()){$bad[$entry.Key]=$entry.Value};$bad.roles=@($roles|ForEach-Object {$copy=[ordered]@{};foreach($entry in $_.GetEnumerator()){$copy[$entry.Key]=$entry.Value};$copy.plan_sha256=('0'*64);$copy})
          $blocked=Join-Path $root 'blocked';$null=New-Item -ItemType Directory -Path $blocked
          $caught=$false;try{New-LinuxPrivateDisplayRuntime -Binding $bad -Context ([pscustomobject]@{root=$blocked}) -SchemaInvoker $schema|Out-Null}catch{$caught=$true}
          if(-not$caught-or(Test-Path -LiteralPath (Join-Path $blocked 'build'))){throw 'wrong original plan hash mutated a runtime root'}
        '''
        old_source = subprocess.run(
            ["git", "show", "d88e1b13c334235dc1a7457af733ce812cd2d99c:tools/Invoke-MultiplayerFixture.ps1"],
            cwd=ROOT, capture_output=True, check=False,
        )
        self.assertEqual(old_source.returncode, 0, old_source.stderr.decode("utf-8", "replace"))
        with tempfile.TemporaryDirectory(prefix="mir5-linux-display-runtime-", dir=ROOT / "build/tmp") as work:
            old_wrapper = Path(work) / "Invoke-MultiplayerFixture-d88.ps1"
            old_wrapper.write_bytes(old_source.stdout)
            current = subprocess.run(
                ["pwsh", "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", script],
                capture_output=True, text=True,
                env={**os.environ, "MIR_TEST_WRAPPER": str(WRAPPER), "MIR_TEST_WORK": str(Path(work) / "current")},
                check=False,
            )
            self.assertEqual(current.returncode, 0, current.stdout + current.stderr)
            old = subprocess.run(
                ["pwsh", "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", script],
                capture_output=True, text=True,
                env={**os.environ, "MIR_TEST_WRAPPER": str(old_wrapper), "MIR_TEST_WORK": str(Path(work) / "old")},
                check=False,
            )
            self.assertNotEqual(old.returncode, 0, old.stdout + old.stderr)
            self.assertIn("private display admitted plan field differs: display", old.stdout + old.stderr)

    def test_compose_only_disposes_the_borrowed_library_lease_when_restoration_throws(self):
        old_source = subprocess.run(
            ["git", "show", "57b8cd6da9b07a76f6b328dc7442d0c223c1c619:tools/Invoke-MultiplayerFixture.ps1"],
            cwd=ROOT, capture_output=True, check=False,
        )
        self.assertEqual(old_source.returncode, 0, old_source.stderr.decode("utf-8", "replace"))
        script = r'''
          $ErrorActionPreference='Stop';Set-StrictMode -Version Latest
          function Invoke-RestorationFailure([string]$Path,[string]$Name,[switch]$Borrow){
            $tokens=$null;$errors=$null;$ast=[Management.Automation.Language.Parser]::ParseFile($Path,[ref]$tokens,[ref]$errors)
            if($errors.Count){throw $errors[0].Message}
            $node=@($ast.FindAll({param($candidate)$candidate-is[Management.Automation.Language.IfStatementAst]-and$candidate.Extent.Text.Contains('if($ComposeOnly)')},$true))
            if($node.Count-ne1){throw 'ComposeOnly branch is absent or ambiguous'}
            $body=$node[0].Extent.Text.Replace('exit 0','$script:composeExited=$true')
            $root=Join-Path ([IO.Path]::GetFullPath($env:MIR_TEST_WORK)) $Name;$null=New-Item -ItemType Directory -Path $root
            $library=Join-Path $root 'library';$null=New-Item -ItemType Directory -Path $library
            $LibraryLock=$null
            if($Borrow){$LibraryLock=[IO.File]::Open((Join-Path $library '.mir-library.lock'),[IO.FileMode]::OpenOrCreate,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)}
            $profile=Join-Path $root 'profile.json';[IO.File]::WriteAllText($profile,'{}',[Text.UTF8Encoding]::new($false))
            $engine=Join-Path $root 'factorio';[IO.File]::WriteAllText($engine,'engine',[Text.UTF8Encoding]::new($false));$engineData=Join-Path $root 'data';$null=New-Item -ItemType Directory -Path $engineData
            $resources=[pscustomobject]@{root=(Join-Path $root 'session');runs=[Collections.Generic.List[object]]::new()};$null=New-Item -ItemType Directory -Path $resources.root
            $ComposeOnly=$true;$usesLinuxPrivateDisplays=$true;$StandaloneIdentityDiscovery=$false;$FixtureCase='library-multiplayer'
            $selection=[ordered]@{archive_sha256=[ordered]@{'more-infinite-research_5.0.21017.zip'=('A'*64)};mods=@([ordered]@{name='more-infinite-research';version='5.0.21017';enabled=$true})}
            $target=[pscustomobject]@{fixture_archive_sha256=('B'*64);fixture_archive_name='mir-fixture-mir5-library-multiplayer_0.1.2.zip'};$standaloneLibraryFixture=[pscustomobject]@{source=(Join-Path $root 'fixture-source')};$null=New-Item -ItemType Directory -Path $standaloneLibraryFixture.source
            $LinuxPrivateDisplays=[ordered]@{};$linuxDisplayRuntime=[ordered]@{roles=@()};$script:composeExited=$false
            function Assert-Session([bool]$Condition,[string]$Message){if(-not$Condition){throw $Message}}
            function Invoke-MultiplayerFixturePreparation {throw 'CreateOnly must not run'}
            function Invoke-MIRNativeProbeProcess {throw 'native process must not run'}
            function Read-MIRDirectLibraryStartupProfile {param($Path) @()}
            function Get-MIRDirectLibraryStartupEngineIdentity {param($FactorioBin,$EngineDataDirectory) [ordered]@{sha256='E'*64;base_version='2.1.24'}}
            function Assert-LinuxDisplayPinnedFile {param($Path,$Expected,$Label,$MaximumBytes) $Path}
            function Assert-MIRLibraryFixtureArchive {param($Archive,$SourceDirectory)}
            function Get-MIRDirectLibraryStartupArchiveHashes {param($LibraryDirectory,$EngineDataDirectory,$BaseRows,$MirArchive) @{'more-infinite-research_5.0.21017.zip'=('A'*64);'mir-fixture-mir5-library-multiplayer_0.1.2.zip'=('B'*64)}}
            function Assert-MIRDirectLibraryStartupDeclaredInputs {param($ProfileDefinition,$EngineIdentity,$ArchiveHashes,$ErrorPrefix)}
            function New-MultiplayerSessionLayout {param($Context,$EngineData,$Target,$StandaloneClientNames)
              $server=Join-Path $Context.root 'server';$null=New-Item -ItemType Directory -Path (Join-Path $server 'saves') -Force
              $serverConfig=Join-Path $Context.root 'server.ini';$serverSettings=Join-Path $Context.root 'server-settings.json';$clientConfig=Join-Path $Context.root 'client.ini'
              foreach($path in @($serverConfig,$serverSettings,$clientConfig)){[IO.File]::WriteAllText($path,'x',[Text.UTF8Encoding]::new($false))}
              [pscustomobject]@{server_write=$server;server_config=$serverConfig;server_settings=$serverSettings;server_port=3001;rcon_port=3002;rcon_password='secret';clients=@([pscustomobject]@{config=$clientConfig;port=3003})}
            }
            function Start-MIRLibraryActivation {param($LibraryDirectory,$EngineDataDirectory,$ProfilePath,$ArchiveHashes,$SettingsMode,$LibraryLock)[pscustomobject]@{closed=$false}}
            function Add-MIRNativeProbeLibraryActivation {param($Context,$Activation)}
            function Assert-MIRLibraryLaunch {param($Activation,$FactorioBin,$Arguments)}
            function Complete-MIRLibraryActivation {param($Activation)$Activation.closed=$true;throw 'expected restoration failure'}
            function Write-MIRNativeProbeResult {param($Context,$Record)throw 'result write must not run'}
            $failure=$null;try{Invoke-Expression $body}catch{$failure=$_.Exception.Message}
            $leaseVariable=Get-Variable -Name lease -ErrorAction SilentlyContinue
            if($Borrow){$stream=$LibraryLock}else{
              if($null-eq$leaseVariable){throw ('ComposeOnly did not create a borrowed lease: '+[string]$failure)}
              $stream=$leaseVariable.Value
            }
            $disposed=$stream.SafeFileHandle.IsClosed;$reopened=$false;$probe=$null
            try{$probe=[IO.File]::Open((Join-Path $library '.mir-library.lock'),[IO.FileMode]::OpenOrCreate,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None);$reopened=$true}catch{}
            if($null-ne$probe){$probe.Dispose()}
            if(-not$disposed){$stream.Dispose()}
            return [pscustomobject]@{failure=$failure;disposed=$disposed;reopened=$reopened}
          }
          $current=Invoke-RestorationFailure $env:MIR_TEST_WRAPPER 'current'
          $old=Invoke-RestorationFailure $env:MIR_TEST_OLD_WRAPPER 'old'
          if($current.failure-notmatch'expected restoration failure'-or-not$current.disposed-or-not$current.reopened){throw 'current ComposeOnly did not release the borrowed lease after restoration failure'}
          if($old.failure-notmatch'expected restoration failure'-or$old.disposed-or$old.reopened){throw '57b8 counterfactual no longer exposes the borrowed-lease leak'}
          $borrowed=Invoke-RestorationFailure $env:MIR_TEST_WRAPPER 'borrowed' -Borrow
          $oldBorrowed=Invoke-RestorationFailure $env:MIR_TEST_OLD_WRAPPER 'old-borrowed' -Borrow
          if($borrowed.failure-notmatch'expected restoration failure'-or$borrowed.disposed-or$borrowed.reopened){throw 'ComposeOnly did not retain the external lease after restoration failure'}
          if($oldBorrowed.failure-match'expected restoration failure'-or$oldBorrowed.disposed-or$oldBorrowed.reopened){throw 'historical ComposeOnly no longer conflicts with the external lease'}
        '''
        with tempfile.TemporaryDirectory(prefix="mir5-compose-lease-", dir=ROOT / "build/tmp") as work:
            old_wrapper = Path(work) / "Invoke-MultiplayerFixture-57b8.ps1"
            old_wrapper.write_bytes(old_source.stdout)
            result = subprocess.run(
                ["pwsh", "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", script],
                capture_output=True, text=True,
                env={**os.environ, "MIR_TEST_WRAPPER": str(WRAPPER), "MIR_TEST_OLD_WRAPPER": str(old_wrapper), "MIR_TEST_WORK": work},
                check=False,
            )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_compose_only_uses_activation_and_launch_validation_without_preparation_or_native_processes(self):
        script = r'''
          $ErrorActionPreference='Stop';Set-StrictMode -Version Latest
          $tokens=$null;$errors=$null;$ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_WRAPPER,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw $errors[0].Message}
          $node=@($ast.FindAll({param($candidate)$candidate-is[Management.Automation.Language.IfStatementAst]-and$candidate.Extent.Text.Contains('if($ComposeOnly)')},$true))
          if($node.Count-ne1){throw 'ComposeOnly branch is absent or ambiguous'}
          $body=$node[0].Extent.Text.Replace('exit 0','$script:composeExited=$true')
          function Assert-Session([bool]$Condition,[string]$Message){if(-not$Condition){throw $Message}}
          $root=[IO.Path]::GetFullPath($env:MIR_TEST_WORK);$library=Join-Path $root 'library';$null=New-Item -ItemType Directory -Path $library
          $profile=Join-Path $root 'profile.json';[IO.File]::WriteAllText($profile,'{}',[Text.UTF8Encoding]::new($false))
          $engine=Join-Path $root 'factorio';[IO.File]::WriteAllText($engine,'engine',[Text.UTF8Encoding]::new($false));$engineData=Join-Path $root 'data';$null=New-Item -ItemType Directory -Path $engineData
          $resources=[pscustomobject]@{root=(Join-Path $root 'session');runs=[Collections.Generic.List[object]]::new()};$null=New-Item -ItemType Directory -Path $resources.root
          $ComposeOnly=$true;$LibraryLock=$null;$usesLinuxPrivateDisplays=$true;$StandaloneIdentityDiscovery=$false;$FixtureCase='library-multiplayer';$selection=[ordered]@{archive_sha256=[ordered]@{'more-infinite-research_5.0.21017.zip'=('A'*64)};mods=@([ordered]@{name='more-infinite-research';version='5.0.21017';enabled=$true})};$target=[pscustomobject]@{fixture_archive_sha256=('B'*64);fixture_archive_name='mir-fixture-mir5-library-multiplayer_0.1.2.zip'};$standaloneLibraryFixture=[pscustomobject]@{source=(Join-Path $root 'fixture-source')};$null=New-Item -ItemType Directory -Path $standaloneLibraryFixture.source
          $linuxDisplayRuntime=[ordered]@{roles=@()};$script:preparationCalls=0;$script:nativeCalls=0;$script:activationCalls=0;$script:launchCalls=0;$script:writeCalls=0;$script:composeExited=$false
          function Invoke-MultiplayerFixturePreparation {$script:preparationCalls++;throw 'CreateOnly must not run'}
          function Invoke-MIRNativeProbeProcess {$script:nativeCalls++;throw 'native process must not run'}
          function Read-MIRDirectLibraryStartupProfile {param($Path) @()}
          function Get-MIRDirectLibraryStartupEngineIdentity {param($FactorioBin,$EngineDataDirectory) [ordered]@{sha256='E'*64;base_version='2.1.24'}}
          function Assert-LinuxDisplayPinnedFile {param($Path,$Expected,$Label,$MaximumBytes) $Path}
          function Assert-MIRLibraryFixtureArchive {param($Archive,$SourceDirectory)}
          function Get-MIRDirectLibraryStartupArchiveHashes {param($LibraryDirectory,$EngineDataDirectory,$BaseRows,$MirArchive) @{'more-infinite-research_5.0.21017.zip'=('A'*64);'mir-fixture-mir5-library-multiplayer_0.1.2.zip'=('B'*64)}}
          function Assert-MIRDirectLibraryStartupDeclaredInputs {param($ProfileDefinition,$EngineIdentity,$ArchiveHashes,$ErrorPrefix)}
          function New-MultiplayerSessionLayout {param($Context,$EngineData,$Target,$StandaloneClientNames)
            $server=Join-Path $Context.root 'server';$null=New-Item -ItemType Directory -Path (Join-Path $server 'saves') -Force
            $serverConfig=Join-Path $Context.root 'server.ini';$serverSettings=Join-Path $Context.root 'server-settings.json';$clientConfig=Join-Path $Context.root 'client.ini'
            foreach($path in @($serverConfig,$serverSettings,$clientConfig)){[IO.File]::WriteAllText($path,'x',[Text.UTF8Encoding]::new($false))}
            [pscustomobject]@{server_write=$server;server_config=$serverConfig;server_settings=$serverSettings;server_port=3001;rcon_port=3002;rcon_password='secret';clients=@([pscustomobject]@{config=$clientConfig;port=3003})}
          }
          function Start-MIRLibraryActivation {param($LibraryDirectory,$EngineDataDirectory,$ProfilePath,$ArchiveHashes,$SettingsMode,$LibraryLock)$script:activationCalls++;[pscustomobject]@{closed=$false}}
          function Add-MIRNativeProbeLibraryActivation {param($Context,$Activation)}
          function Assert-MIRLibraryLaunch {param($Activation,$FactorioBin,$Arguments)$script:launchCalls++;if($Arguments-ccontains'factorio'){throw 'unexpected executable argument'}}
          function Complete-MIRLibraryActivation {param($Activation)$Activation.closed=$true;[ordered]@{status='restored-direct-library-controls'}}
          function Write-MIRNativeProbeResult {param($Context,$Record)$script:writeCalls++;$script:record=$Record}
          Invoke-Expression $body
          if(-not$script:composeExited-or$script:preparationCalls-ne0-or$script:nativeCalls-ne0-or$script:activationCalls-ne1-or$script:launchCalls-ne2-or$script:writeCalls-ne1){throw 'ComposeOnly did not retain its zero-native activation/launch boundaries'}
          if($script:record.status-cne'composed-zero-native'-or$script:record.factorio_processes-ne0-or$script:record.display_processes-ne0-or$script:record.seed_status-cne'not-created'-or$script:record.library_control_restoration.status-cne'restored-direct-library-controls'-or$script:record.archive_sha256['mir-fixture-mir5-library-multiplayer_0.1.2.zip']-cne('B'*64)){throw 'ComposeOnly receipt differs'}
        '''
        with tempfile.TemporaryDirectory(prefix="mir5-compose-only-", dir=ROOT / "build/tmp") as work:
            result = subprocess.run(
                ["pwsh", "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", script],
                capture_output=True, text=True,
                env={**os.environ, "MIR_TEST_WRAPPER": str(WRAPPER), "MIR_TEST_WORK": work},
                check=False,
            )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_compose_only_binds_the_responsive_fixture_archive_instead_of_the_retained_archive(self):
        old_source = subprocess.run(
            ["git", "show", "d5b1870841722afdad80e115a0eb38b24dc035c4:tools/Invoke-MultiplayerFixture.ps1"],
            cwd=ROOT, capture_output=True, check=False,
        )
        self.assertEqual(old_source.returncode, 0, old_source.stderr.decode("utf-8", "replace"))
        script = r'''
          $ErrorActionPreference='Stop';Set-StrictMode -Version Latest
          function Invoke-ResponsiveCompose([string]$Path,[string]$Name){
            $tokens=$null;$errors=$null;$ast=[Management.Automation.Language.Parser]::ParseFile($Path,[ref]$tokens,[ref]$errors)
            if($errors.Count){throw $errors[0].Message}
            $node=@($ast.FindAll({param($candidate)$candidate-is[Management.Automation.Language.IfStatementAst]-and$candidate.Extent.Text.Contains('if($ComposeOnly)')},$true))
            if($node.Count-ne1){throw 'ComposeOnly branch is absent or ambiguous'}
            $body=$node[0].Extent.Text.Replace('exit 0','$script:composeExited=$true')
            $root=Join-Path ([IO.Path]::GetFullPath($env:MIR_TEST_WORK)) $Name;$null=New-Item -ItemType Directory -Path $root
            $library=Join-Path $root 'library';$null=New-Item -ItemType Directory -Path $library
            $profile=Join-Path $root 'profile.json';[IO.File]::WriteAllText($profile,'{}',[Text.UTF8Encoding]::new($false))
            $engine=Join-Path $root 'factorio';[IO.File]::WriteAllText($engine,'engine',[Text.UTF8Encoding]::new($false));$engineData=Join-Path $root 'data';$null=New-Item -ItemType Directory -Path $engineData
            $resources=[pscustomobject]@{root=(Join-Path $root 'session');runs=[Collections.Generic.List[object]]::new()};$null=New-Item -ItemType Directory -Path $resources.root
            $ComposeOnly=$true;$LibraryLock=$null;$usesLinuxPrivateDisplays=$true;$StandaloneIdentityDiscovery=$false;$FixtureCase='library-multiplayer'
            $selection=[ordered]@{archive_sha256=[ordered]@{'more-infinite-research_5.0.21017.zip'=('A'*64)};mods=@([ordered]@{name='more-infinite-research';version='5.0.21017';enabled=$true})}
            $target=[pscustomobject]@{fixture_archive_sha256=('B'*64);fixture_archive_name='mir-fixture-mir5-library-multiplayer_0.1.3.zip'};$standaloneLibraryFixture=[pscustomobject]@{source=(Join-Path $root 'fixture-source')};$null=New-Item -ItemType Directory -Path $standaloneLibraryFixture.source
            $linuxDisplayRuntime=[ordered]@{roles=@()};$script:composeExited=$false;$script:archiveName=$null
            function Assert-Session([bool]$Condition,[string]$Message){if(-not$Condition){throw $Message}}
            function Read-MIRDirectLibraryStartupProfile {param($Path) @()}
            function Get-MIRDirectLibraryStartupEngineIdentity {param($FactorioBin,$EngineDataDirectory) [ordered]@{sha256='E'*64;base_version='2.1.24'}}
            function Assert-LinuxDisplayPinnedFile {param($Path,$Expected,$Label,$MaximumBytes)
              $script:archiveName=[IO.Path]::GetFileName($Path)
              if($script:archiveName-cne'mir-fixture-mir5-library-multiplayer_0.1.3.zip'-or$Expected-cne('B'*64)){throw 'responsive fixture archive selection differs'}
            }
            function Assert-MIRLibraryFixtureArchive {param($Archive,$SourceDirectory) if([IO.Path]::GetFileName($Archive)-cne'mir-fixture-mir5-library-multiplayer_0.1.3.zip'){throw 'responsive archive validation differs'}}
            function Get-MIRDirectLibraryStartupArchiveHashes {param($LibraryDirectory,$EngineDataDirectory,$BaseRows,$MirArchive) @{'more-infinite-research_5.0.21017.zip'=('A'*64);'mir-fixture-mir5-library-multiplayer_0.1.3.zip'=('B'*64)}}
            function Assert-MIRDirectLibraryStartupDeclaredInputs {param($ProfileDefinition,$EngineIdentity,$ArchiveHashes,$ErrorPrefix)}
            function New-MultiplayerSessionLayout {param($Context,$EngineData,$Target,$StandaloneClientNames)
              $server=Join-Path $Context.root 'server';$null=New-Item -ItemType Directory -Path (Join-Path $server 'saves') -Force
              $serverConfig=Join-Path $Context.root 'server.ini';$serverSettings=Join-Path $Context.root 'server-settings.json';$clientConfig=Join-Path $Context.root 'client.ini'
              foreach($path in @($serverConfig,$serverSettings,$clientConfig)){[IO.File]::WriteAllText($path,'x',[Text.UTF8Encoding]::new($false))}
              [pscustomobject]@{server_write=$server;server_config=$serverConfig;server_settings=$serverSettings;server_port=3001;rcon_port=3002;rcon_password='secret';clients=@([pscustomobject]@{config=$clientConfig;port=3003})}
            }
            function Start-MIRLibraryActivation {param($LibraryDirectory,$EngineDataDirectory,$ProfilePath,$ArchiveHashes,$SettingsMode,$LibraryLock)[pscustomobject]@{closed=$false}}
            function Add-MIRNativeProbeLibraryActivation {param($Context,$Activation)}
            function Assert-MIRLibraryLaunch {param($Activation,$FactorioBin,$Arguments)}
            function Complete-MIRLibraryActivation {param($Activation)$Activation.closed=$true;[ordered]@{status='restored-direct-library-controls'}}
            function Write-MIRNativeProbeResult {param($Context,$Record)$script:record=$Record}
            Invoke-Expression $body
            if(-not$script:composeExited-or$script:archiveName-cne'mir-fixture-mir5-library-multiplayer_0.1.3.zip'-or$script:record.archive_sha256['mir-fixture-mir5-library-multiplayer_0.1.3.zip']-cne('B'*64)){throw 'responsive ComposeOnly binding differs'}
          }
          Invoke-ResponsiveCompose $env:MIR_TEST_WRAPPER 'current'
          $oldFailed=$false;try{Invoke-ResponsiveCompose $env:MIR_TEST_OLD_WRAPPER 'old'}catch{$oldFailed=$true}
          if(-not$oldFailed){throw 'retained fixed-fixture ComposeOnly path accepted responsive fixture input'}
        '''
        with tempfile.TemporaryDirectory(prefix="mir5-responsive-compose-", dir=ROOT / "build/tmp") as work:
            old_wrapper = Path(work) / "Invoke-MultiplayerFixture-fixed-012.ps1"
            old_wrapper.write_bytes(old_source.stdout)
            result = subprocess.run(
                ["pwsh", "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", script],
                capture_output=True, text=True,
                env={**os.environ, "MIR_TEST_WRAPPER": str(WRAPPER), "MIR_TEST_OLD_WRAPPER": str(old_wrapper), "MIR_TEST_WORK": work},
                check=False,
            )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_api_client_mode_requires_exact_new_load_markers_for_each_join_phase(self):
        script = r'''
          $ErrorActionPreference='Stop'; Set-StrictMode -Version Latest
          $tokens=$null; $errors=$null
          $ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_SESSION,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw 'session parse failed'}
          $allDefinitions=@($ast.FindAll({param($node)
            $node -is [Management.Automation.Language.FunctionDefinitionAst]
          },$true))
          $names=@('Test-LibraryInteger','Test-ApiClientNumber','Assert-ApiClientLoadMarker',
            'Get-ApiClientLoadMarkers','Get-ClientLogDelta','Start-Clients')
          function Assert-Session([bool]$Condition,[string]$Message){if(-not $Condition){throw $Message}}
          foreach($name in $names){
            $node=@($allDefinitions|Where-Object {$_.Name-ceq$name})
            if($node.Count-ne1){throw "missing or ambiguous API client definition: $name"}
            Invoke-Expression $node[0].Extent.Text
          }
          $clients=@(
            [pscustomobject]@{name='MIR5English';locale='en';config='en.ini';port=1001;write_data='client-en'},
            [pscustomobject]@{name='MIR5Deutsch';locale='de';config='de.ini';port=1002;write_data='client-de'}
          )
          $library='unused';$serverPort=1000;$clientGraphics=@();$serverWriteData='server'
          $fixtureCase='library-multiplayer';$markerPrefix='MIR5_LIBRARY_MULTIPLAYER';$apiClientConsumers=$true
          function New-ApiLine([string]$Name,[bool]$Researched,[string]$Stage='load'){
            $row=[ordered]@{stage=$Stage;tick=100;reload_researched=$Researched;reload_level=1;reload_manual_crafting_speed_modifier=.05}
            '['+$Name+'] RESULT '+($row|ConvertTo-Json -Compress)+"`n"
          }
          function Read-LogText([string]$Path){
            if($Path -like '*server*'){return $script:serverLog}
            if($Path -like '*client-en*'){return $script:clientLogs['en']}
            if($Path -like '*client-de*'){return $script:clientLogs['de']}
            throw 'unexpected client log path'
          }
          function Start-Native([string]$Name,$NativeArguments){
            $parts=$Name.Split('-');$phase=$parts[1];$locale=$parts[2]
            $join=@{initial=1;rejoin=2;restart=3}[$phase]
            $player=if($locale-ceq'en'){'MIR5English'}else{'MIR5Deutsch'}
            $script:serverLog+="[$markerPrefix`_JOIN] $player $join`n"
            $alpha=New-ApiLine 'MIR5_API_ALPHA' $true
            $beta=New-ApiLine 'MIR5_API_BETA' $false
            switch($script:opponent){
              'absent-beta' {$beta=''}
              'duplicate-alpha' {$alpha+=$alpha}
              'wrong-stage' {$alpha=New-ApiLine 'MIR5_API_ALPHA' $true 'configuration'}
              'wrong-researched' {$beta=New-ApiLine 'MIR5_API_BETA' $true}
              'wrong-shape' {$beta='[MIR5_API_BETA] RESULT {"stage":"load","tick":100,"reload_level":1,"reload_manual_crafting_speed_modifier":0.05}' + "`n"}
            }
            $next=$alpha+$beta
            if($phase-ceq'rejoin'){$script:clientLogs[$locale]+=$next}else{$script:clientLogs[$locale]=$next}
            [pscustomobject]@{name=$Name}
          }
          function Wait-For([string]$Description,[scriptblock]$Predicate){
            $value=&$Predicate
            if($null-eq$value-or$value-eq$false){throw "predicate did not produce $Description"}
            return $value
          }
          function Invoke-ApiClientCase([string]$Opponent,[bool]$ExpectPass){
            $script:opponent=$Opponent;$script:serverLog='';$script:clientLogs=@{en='';de=''}
            $script:apiClientLoadMarkers=[Collections.Generic.List[object]]::new()
            $failure=$null
            try{
              foreach($phase in @('initial','rejoin','restart')){
                $actors=@(Start-Clients $phase)
                if($actors.Count-ne2){throw "lost client actors for $phase"}
              }
            }catch{$failure=$_.Exception.Message}
            if($ExpectPass){
              if($null-ne$failure){throw $failure}
              $rows=@($script:apiClientLoadMarkers)
              if($rows.Count-ne6){throw 'API client reader did not retain six per-client phase records'}
              $actual=@($rows|ForEach-Object { $_.phase+'/'+$_.client }|Sort-Object)-join ','
              $expected=@('initial/MIR5Deutsch','initial/MIR5English','rejoin/MIR5Deutsch','rejoin/MIR5English','restart/MIR5Deutsch','restart/MIR5English')-join ','
              if($actual-cne$expected){throw 'API client phase/client records differ'}
              foreach($row in $rows){
                if($row.MIR5_API_ALPHA.reload_researched-ne$true-or$row.MIR5_API_BETA.reload_researched-ne$false){throw 'API client researched state differs'}
              }
            }elseif($null-eq$failure){throw "API client reader accepted opponent: $Opponent"}
          }
          Invoke-ApiClientCase 'valid' $true
          foreach($opponent in @('absent-beta','duplicate-alpha','wrong-stage','wrong-researched','wrong-shape')){
            Invoke-ApiClientCase $opponent $false
          }
        '''
        result = subprocess.run(
            ["pwsh", "-NoLogo", "-NoProfile", "-Command", script],
            capture_output=True, text=True,
            env=dict(os.environ, MIR_TEST_SESSION=str(SESSION)), check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_paired_browser_session_is_explicit_and_keeps_existing_ten_capture_path(self):
        wrapper = WRAPPER.read_text(encoding="utf-8")
        session = SESSION.read_text(encoding="utf-8")
        self.assertIn("'library-paired-browser'", wrapper)
        self.assertIn("'MIR5LibraryPairedBrowserNativeResultV1'", wrapper)
        self.assertIn("@('first-open','first-open-settled','search','refresh','reopen','reopen-settled')", wrapper)
        self.assertIn("MIR5LibraryPairedBrowserSessionV1", session)
        self.assertIn("Get-PairedBrowserStageMarker", session)
        self.assertIn("Get-PairedBrowserProfilerMarkers", session)
        self.assertIn("@('initial','restart')", session)
        self.assertIn("$screenshots.Count -eq 12", session)
        self.assertIn("Start-Clients 'initial'", session)
        self.assertIn("Start-Clients 'restart'", session)
        self.assertIn("Invoke-LoopbackRconKicks", session)
        self.assertIn("Invoke-MIRLoopbackRconCommands", session)
        self.assertIn("LoopbackRcon.ps1", session)
        self.assertIn("loopback_rcon=$loopbackRconHelperIdentity", wrapper)
        self.assertIn("$patterns.Count -eq 10", session)
        self.assertIn("$clientPatterns.Count -eq 5", session)

    def test_native_session_requires_ten_client_local_captures(self):
        wrapper = WRAPPER.read_text(encoding="utf-8")
        session = SESSION.read_text(encoding="utf-8")
        self.assertIn("@('availability','initial','settled','rejoin','restart')", wrapper)
        self.assertIn("$patterns.Count -eq 10", session)
        self.assertIn("$clientPatterns.Count -eq 5", session)
        self.assertIn("@('availability','initial','settled','rejoin','restart')", session)
        self.assertIn("$completed.witnesses.availability_terminal_labels_checked -eq $true", session)
        self.assertIn("$completed.witnesses.screenshot_calls -eq 10", session)

    def test_pre_session_admission_refusal_is_preserved_without_launch_or_secrets(self):
        script = r'''
          $ErrorActionPreference='Stop'; Set-StrictMode -Version Latest
          $tokens=$null; $errors=$null
          $ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_WRAPPER,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw 'wrapper parse failed'}
          $nodes=@($ast.FindAll({param($node)
            $node -is [Management.Automation.Language.IfStatementAst] -and
            $node.Extent.Text.Contains("'session-admission-refusal.json'")
          },$true))
          if($nodes.Count -ne 1){throw 'admission receipt writer missing or ambiguous'}
          $write=[scriptblock]::Create($nodes[0].Extent.Text)
          function Assert-Session([bool]$Condition,[string]$Message){if(-not$Condition){throw $Message}}
          function Invoke-MIRNativeProbeProcess {throw 'native process must not start'}
          function New-MIRNativeProbeResourceContext {throw 'admission must not be retried'}
          $script:fullWrites=0
          function Write-MIRNativeProbeResult {param($Context,$Record) $script:fullWrites++}
          foreach($case in @('library-multiplayer','scripted-effects-multiplayer')){
            $output=Join-Path $env:MIR_TEST_WORK $case
            $null=New-Item -ItemType Directory -Path $output
            $resources=$null
            $failure=[Management.Automation.ErrorRecord]::new([InvalidOperationException]::new('[mir441-resource-admission-memory]'),'controlled',[Management.Automation.ErrorCategory]::ResourceUnavailable,$null)
            $admission=@{snapshot=@{memory=@{total_bytes=32GB;free_bytes=13GB;committed_bytes=24GB;commit_limit_bytes=40GB}};limits=@{physical_bytes=6GB;commit_bytes=6GB};expected_peak_memory_bytes=8GB;estimated_peak_bytes=512MB}
            $failure.Exception.Data['mir441_resource_admission']=$admission
            $record=[ordered]@{case=$case;source_head=('a'*40);harness_sha256=('e'*64);engine=@{sha256=('b'*64);base_version='2.0.77'};profile=@{sha256=('c'*64)};mir_archive=@{sha256=('d'*64)};failure='[mir441-resource-admission-memory]';resource_admission=$admission;preparation=@{private_value='do-not-serialize'};rcon_password='do-not-serialize'}
            & $write
            $path=Join-Path $output 'session-admission-refusal.json'
            $bytes=[IO.File]::ReadAllBytes($path);$text=[Text.Encoding]::UTF8.GetString($bytes);$receipt=$text|ConvertFrom-Json -AsHashtable
            if($bytes.Length -gt 64KB -or $text.Contains('do-not-serialize')){throw 'unbounded/private receipt'}
            if($receipt.status -cne 'refused-before-session' -or $receipt.case -cne $case -or $receipt.native_session_started -ne $false -or $receipt.release_qualification -ne $false){throw 'refusal claimed native acceptance'}
            if($receipt.resource_admission.snapshot.memory.free_bytes -ne 13GB -or $receipt.resource_admission.expected_peak_memory_bytes -ne 8GB -or $receipt.source_head -cne ('a'*40) -or $receipt.profile_sha256 -cne ('c'*64) -or $receipt.mir_archive_sha256 -cne ('d'*64)){throw 'lost exact refusal facts'}
            & $write
            if([Convert]::ToBase64String([IO.File]::ReadAllBytes($path)) -cne [Convert]::ToBase64String($bytes) -or -not$failure.Exception.Data.Contains('admission_receipt_failure')){throw 'existing receipt was overwritten'}
            if($failure.Exception.Message -cne '[mir441-resource-admission-memory]' -or $failure.Exception.Data['mir441_resource_admission'].snapshot.memory.free_bytes -ne 13GB){throw 'original admission exception changed'}
          }
          $output=Join-Path $env:MIR_TEST_WORK 'oversize';$null=New-Item -ItemType Directory -Path $output
          $record.resource_admission=@{unexpected=('x'*64KB)}
          & $write
          if(Test-Path -LiteralPath (Join-Path $output 'session-admission-refusal.json')){throw 'oversize receipt written'}
          $record.resource_admission=$null
          & $write
          if(Test-Path -LiteralPath (Join-Path $output 'session-admission-refusal.json')){throw 'non-admission error gained receipt'}
          $resources=@{runs=[Collections.Generic.List[object]]::new()}
          & $write
          if($script:fullWrites -ne 1){throw 'admitted context lost its original result writer'}
        '''
        with tempfile.TemporaryDirectory(prefix="mir5-mp-refusal-") as work:
            result = subprocess.run(
                ["pwsh", "-NoLogo", "-NoProfile", "-Command", script],
                capture_output=True, text=True,
                env=dict(os.environ, MIR_TEST_WRAPPER=str(WRAPPER), MIR_TEST_WORK=work), check=False)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_real_capture_files_keep_immediate_and_settled_stages_distinct(self):
        # Exercise the actual filename matcher and PNG reader, rather than a
        # count-only teardown double that cannot expose wildcard collisions.
        import struct
        import zlib
        def chunk(kind, body):
            return struct.pack('>I', len(body)) + kind + body + struct.pack('>I', zlib.crc32(kind + body) & 0xffffffff)
        png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', 1280, 720, 8, 2, 0, 0, 0))
        png += chunk(b'IDAT', zlib.compress(b'\0' * (720 * (1280 * 3 + 1)))) + chunk(b'IEND', b'')
        script = r'''
          $ErrorActionPreference='Stop';Set-StrictMode -Version Latest
          $tokens=$null;$errors=$null
          $ast=[Management.Automation.Language.Parser]::ParseInput([IO.File]::ReadAllText($env:MIR_TEST_SESSION),[ref]$tokens,[ref]$errors)
          if($errors.Count){throw 'session parse failed'}
          function Assert-Session([bool]$Condition,[string]$Message){if(-not$Condition){throw $Message}}
          function Resolve-BuildInput([string]$Path,[string]$Kind,[string]$Label){
            if(-not(Test-Path -LiteralPath $Path -PathType Leaf)){throw 'missing capture input'}
            return [IO.Path]::GetFullPath($Path)
          }
          foreach($name in @('Test-Png1280x720','Find-Screenshots')){
            $nodes=@($ast.FindAll({param($n)$n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -ceq $name},$true))
            if($nodes.Count-ne1){throw "missing real screenshot definition: $name"}
            Invoke-Expression $nodes[0].Extent.Text
          }
          $fixtureCase='library-paired-browser'
          $stages=@('first-open','first-open-settled','search','refresh','reopen','reopen-settled')
          $screenshotPatterns=@(foreach($client in @('en','de')){foreach($stage in $stages){
            $folder=Join-Path $env:MIR_TEST_WORK $client
            @{client=$client;stage=$stage;path=(Join-Path $folder ($stage+'-*.png'));leaf=($stage+'-*.png')}
          }})
          $initial=Find-Screenshots @('first-open','first-open-settled','search','refresh')
          $complete=Find-Screenshots $stages
          if($initial.files.Count-ne8-or$complete.files.Count-ne12){throw 'real settled capture inventory lost or collided'}
          $extra=Join-Path $env:MIR_TEST_WORK 'en/first-open-2.png'
          [IO.File]::Copy((Join-Path $env:MIR_TEST_WORK 'en/first-open-1.png'),$extra)
          if($null-ne(Find-Screenshots $stages)){throw 'duplicate player-index capture was accepted'}
          [IO.File]::Delete($extra)
          $missing=Join-Path $env:MIR_TEST_WORK 'de/reopen-settled-2.png'
          $saved=[IO.File]::ReadAllBytes($missing);[IO.File]::Delete($missing)
          if($null-ne(Find-Screenshots $stages)){throw 'missing settled capture was accepted'}
          [IO.File]::WriteAllBytes($missing,$saved)
          [IO.File]::WriteAllBytes($missing,[byte[]]@(1,2,3))
          if($null-ne(Find-Screenshots $stages)){throw 'malformed settled PNG was accepted'}
          [IO.File]::WriteAllBytes($missing,$saved)
          foreach($stage in $stages){Move-Item -LiteralPath (Join-Path $env:MIR_TEST_WORK ('de/'+$stage+'-2.png')) -Destination (Join-Path $env:MIR_TEST_WORK ('de/'+$stage+'-1.png'))}
          $caught=$false
          try{Find-Screenshots $stages|Out-Null}catch{if($_.Exception.Message-cne'client screenshot player indexes are not distinct and stable'){throw};$caught=$true}
          if(-not$caught){throw 'same native player index across clients was accepted'}
          $fixtureCase='library-multiplayer';$stages=@('availability','initial','settled','rejoin','restart')
          $screenshotPatterns=@(foreach($client in @('en','de')){foreach($stage in $stages){
            $index=if($client-ceq'en'){1}else{2};$folder=Join-Path $env:MIR_TEST_WORK $client
            [IO.File]::WriteAllBytes((Join-Path $folder ($stage+'-'+$index+'.png')),$saved)
            @{client=$client;stage=$stage;path=(Join-Path $folder ($stage+'-*.png'));leaf=($stage+'-*.png')}
          }})
          if((Find-Screenshots $stages).files.Count-ne10){throw 'unrelated ten-capture functional path changed'}
        '''
        with tempfile.TemporaryDirectory() as work:
            for locale, index in [('en', 1), ('de', 2)]:
                folder = Path(work) / locale
                folder.mkdir()
                for stage in ['first-open', 'first-open-settled', 'search', 'refresh', 'reopen', 'reopen-settled']:
                    (folder / f'{stage}-{index}.png').write_bytes(png)
            result = subprocess.run(['pwsh', '-NoProfile', '-NonInteractive', '-Command', script], capture_output=True, text=True,
                                    env=dict(os.environ, MIR_TEST_SESSION=str(SESSION), MIR_TEST_WORK=work), check=False)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_session_success_waits_for_clients_first_teardown_and_preserves_failures(self):
        script = r'''
          $ErrorActionPreference='Stop';Set-StrictMode -Version Latest
          $tokens=$null;$errors=$null
          $text=[IO.File]::ReadAllText($env:MIR_TEST_SESSION)
          $ast=[Management.Automation.Language.Parser]::ParseInput($text,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw 'session parse failed'}
          $nodes=@($ast.EndBlock.Statements|Where-Object {
            $_ -is [Management.Automation.Language.TryStatementAst] -and
              $_.Body.Extent.Text.Contains("Start-Server 'server-initial'")
          })
          if($nodes.Count -ne 1){throw 'session execution tail missing or ambiguous'}
          $execute=[scriptblock]::Create($text.Substring($nodes[0].Extent.StartOffset))
          function Assert-Session([bool]$Condition,[string]$Message){if(-not$Condition){throw $Message}}
          function Get-SessionHash([string]$Path){
            if(Test-Path -LiteralPath $Path){return (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToUpperInvariant()}
            return ('a'*64)
          }
          function Read-LogText([string]$Path){if(Test-Path -LiteralPath $Path){return [IO.File]::ReadAllText($Path,[Text.UTF8Encoding]::new($false))};return ''}
          function Save-PairedBrowserServerPhaseLog([string]$Source,[string]$Phase,[string]$InitialLog=''){
            if(-not(Test-Path -LiteralPath $Source -PathType Leaf)){throw 'paired Browser phase log source is absent'}
            $destination=Join-Path $workroot ("paired-browser-server-$Phase.factorio-current.log")
            if(Test-Path -LiteralPath $destination){throw 'paired Browser phase log snapshot already exists'}
            [byte[]]$sourceBytes=[IO.File]::ReadAllBytes($Source);[byte[]]$phaseBytes=$sourceBytes
            if($Phase-ceq'restart' -and $InitialLog){
              [byte[]]$initialBytes=[IO.File]::ReadAllBytes($InitialLog)
              $isPrefix=$sourceBytes.Length-ge$initialBytes.Length
              for($index=0;$isPrefix -and $index-lt$initialBytes.Length;$index++){if($sourceBytes[$index]-ne$initialBytes[$index]){$isPrefix=$false}}
              if($isPrefix){
                if($sourceBytes.Length-le$initialBytes.Length){throw 'paired Browser restart server log has no post-initial bytes'}
                $phaseBytes=[byte[]]::new($sourceBytes.Length-$initialBytes.Length)
                [Array]::Copy($sourceBytes,$initialBytes.Length,$phaseBytes,0,$phaseBytes.Length)
              }
            }
            [IO.File]::WriteAllBytes($destination,$phaseBytes)
            return $destination
          }
          function Get-PairedBrowserStageMarker {
            param([string]$Text,[string]$Stage,[string]$ExpectedArm)
            if($Text -notmatch [regex]::Escape("stage=$Stage arm=$ExpectedArm")){return $null}
            return [pscustomobject]@{stage=$Stage}
          }
          function Get-PairedBrowserProfilerMarkers {
            param([string]$Text,[string[]]$ExpectedActions)
            $rows=@()
            foreach($action in $ExpectedActions){
              $matches=@([regex]::Matches($Text,[regex]::Escape("[MIR5_LIBRARY_PROFILE] $action ")))
              if($matches.Count-ne1){throw "profiler action $action differs in phase log"}
              $rows += [pscustomobject]@{action=$action;raw_line=$matches[0].Value.TrimEnd()}
            }
            return @($rows)
          }
          function Find-Screenshots([string[]]$Stages){
            $count=2*$Stages.Count
            if($Stages.Count-eq6 -and $script:mode-ceq'missing-settled-capture'){$count--}
            return [pscustomobject]@{files=@(1..$count|ForEach-Object {Join-Path $output ("paired-capture-"+$_.ToString()+'.png')})}
          }
          function Invoke-LoopbackRconKicks {param($Port,$Password)}
          function Wait-PairedBrowserClientCompletion($Clients,[string]$ExpectedArm){
            if($Clients.Count-ne2-or$ExpectedArm-cne'published'){throw 'paired peer wait target differs'}
            $script:peerCompletionObserved=$true
          }
          $script:memoryWrites=0;$script:memoryReasons=[Collections.Generic.List[string]]::new()
          function Set-MIROwnedProcessMemoryIncomplete {param($Sampler,[string]$Reason)$script:memoryReasons.Add($Reason)}
          function Write-MIROwnedProcessMemoryObservationReceipt {
            param($Sampler,[string]$Path)
            $script:memoryWrites++
            [IO.File]::WriteAllText($Path,'{}',[Text.UTF8Encoding]::new($false))
            return [pscustomobject]@{status='complete-observation'}
          }
          function Close-ProcessMemoryObservation {param($Record)}
          function Register-MIROwnedProcessMemoryProcess {param($Sampler,$Phase,$Role,$Process) return $null}
          function Start-Server([string]$Name,[string]$Save){
            $live=Join-Path $serverWriteData 'factorio-current.log'
            $text=if($Name-ceq'server-initial'){
              @(
                '[MIR5_LIBRARY_PAIRED_BROWSER] stage=ready arm=published',
                '[MIR5_LIBRARY_PAIRED_BROWSER] stage=first-open arm=published',
                '[MIR5_LIBRARY_PAIRED_BROWSER] stage=search arm=published',
                $(if($script:mode -ceq 'missing-phase') { } else { '[MIR5_LIBRARY_PAIRED_BROWSER] stage=refresh arm=published' }),
                '[MIR5_LIBRARY_PAIRED_BROWSER] stage=restart-ready arm=published',
                '[MIR5_LIBRARY_PROFILE] first_open Duration: 1.000000ms',
                '[MIR5_LIBRARY_PROFILE] search Duration: 1.000000ms',
                '[MIR5_LIBRARY_PROFILE] refresh Duration: 1.000000ms'
              ) -join "`n"
            }else{
              @(
                'Hosting game at 127.0.0.1',
                '[MIR5_LIBRARY_PAIRED_BROWSER] stage=reopen arm=published',
                '[MIR5_LIBRARY_PAIRED_BROWSER] stage=completed arm=published',
                '[MIR5_LIBRARY_PROFILE] reopen Duration: 1.000000ms'
              ) -join "`n"
            }
            if($Name-ceq'server-restart' -and $script:mode-ceq'appended-phase'){
              [IO.File]::AppendAllText($live,$text+"`n",[Text.UTF8Encoding]::new($false))
            }else{
              [IO.File]::WriteAllText($live,$text+"`n",[Text.UTF8Encoding]::new($false))
            }
            $record=[pscustomobject]@{name=$Name;closed=$false;process=$null}
            $script:records.Add($record);return $record
          }
          function Start-Clients([string]$Phase){
            if($script:mode -eq 'primary-and-cleanup' -and $Phase -eq 'initial'){
              throw 'original session failure'
            }
            $ordinal=if($Phase-ceq'initial'){0}else{2}
            foreach($locale in @('en','de')){
              $ordinal++
              $name=if($locale-ceq'en'){'MIR5English'}else{'MIR5Deutsch'}
              [IO.File]::AppendAllText((Join-Path $serverWriteData 'factorio-current.log'),"[MIR5_LIBRARY_PAIRED_BROWSER_JOIN] $name $ordinal`n",[Text.UTF8Encoding]::new($false))
              $stdout=Join-Path $output ("client-$Phase-$locale.stdout.log")
              [IO.File]::WriteAllText($stdout,'[MIR5_LIBRARY_PAIRED_BROWSER] stage=completed arm=published')
              $record=[pscustomobject]@{name="client-$Phase-$locale";closed=$false;stdout=$stdout}
              $script:records.Add($record);$record
            }
          }
          function Stop-Record($Record){
            $script:stops.Add($Record.name)
            if($fixtureCase-ceq'library-paired-browser'-and$script:mode-in@('success','appended-phase','cleanup')-and$Record.name-like'client-restart-*'-and-not$script:peerCompletionObserved){throw 'paired client stopped before peer wait'}
            if(Test-Path -LiteralPath $script:sessionPath){throw 'success receipt preceded teardown'}
            if($Record.name -like 'server-*' -and @($script:records|Where-Object {
                $_.name -like 'client-*' -and -not $_.closed}).Count){
              throw 'server stopped before its live clients'
            }
            $Record.closed=$true
            if($Record.name -like 'server-*'){
              [IO.File]::AppendAllText((Join-Path $serverWriteData 'factorio-current.log'),("shutdown $($Record.name)`n"),[Text.UTF8Encoding]::new($false))
            }
            if(($script:mode -eq 'cleanup' -and $Record.name -eq 'client-restart-de') -or
                ($script:mode -eq 'primary-and-cleanup' -and $Record.name -eq 'server-initial')){
              throw 'late native cleanup failure'
            }
          }
          function Wait-For([string]$Description,[scriptblock]$Predicate){
            if($Description -eq 'completed marker'){
              return [pscustomobject]@{witnesses=@{host_restart_observed=$true;on_load_read_only=$true;
                availability_terminal_labels_checked=$true;screenshot_calls=10}}
            }
            if($Description -eq 'complete final save and client screenshots'){
              return [pscustomobject]@{files=@(if($fixtureCase -ceq 'library-multiplayer'){
                1..10 | ForEach-Object {Join-Path $output ("capture-"+$_+".png")}
              })}
            }
            if($Description -eq 'paired Browser final save and client screenshots'){
              return Find-Screenshots @('first-open','first-open-settled','search','refresh','reopen','reopen-settled')
            }
            return $true
          }
          foreach($fixtureCase in @('library-multiplayer','library-paired-browser','scripted-effects-multiplayer')){
            $modes=if($fixtureCase-ceq'library-paired-browser'){@('success','appended-phase','cleanup','primary-and-cleanup','missing-phase','missing-settled-capture')}else{@('success','cleanup','primary-and-cleanup')}
            foreach($script:mode in $modes){
              $output=Join-Path $env:MIR_TEST_WORK ($fixtureCase+'-'+$script:mode)
              $null=New-Item -ItemType Directory -Path $output
              $script:sessionPath=Join-Path $output 'session.json'
              $script:records=[Collections.Generic.List[object]]::new()
              $script:stops=[Collections.Generic.List[string]]::new()
              $spec=@{};$sessionFailure=$null;$result=$null;$server=$null;$activeClients=@()
              # The extracted tail starts after the real opt-in binding is
              # initialized; these stock teardown cases must not report it.
              $linuxServerAllocatorBinding=$null
              $script:memoryWrites=0;$script:memoryReasons.Clear();$script:peerCompletionObserved=$false
              $processMemorySampler=if($fixtureCase -cin @('library-multiplayer','library-paired-browser')){[pscustomobject]@{}}else{$null}
              $processMemoryObservationPath=if($fixtureCase -cin @('library-multiplayer','library-paired-browser')){Join-Path $output 'process-memory-observations.json'}else{$null}
              $serverWriteData=$output;$workroot=$output;$engine='unused';$seed='seed';$restartSave='restart';$finalSave='final'
              $seedHash=('a'*64);$clientGraphics=@();$rconPort=1;$rconPassword='not-a-real-password';$pairedArm='published'
              $apiClientConsumers=$false;$apiClientLoadMarkers=[Collections.Generic.List[object]]::new()
              $clients=@([pscustomobject]@{name='MIR5English';locale='en';port=2;config='en.ini';write_data='en'},
                [pscustomobject]@{name='MIR5Deutsch';locale='de';port=3;config='de.ini';write_data='de'})
              $caught=$null
              try{& $execute|Out-Null}catch{$caught=$_}
              if(@($script:records|Where-Object {-not $_.closed}).Count){throw 'cleanup abandoned owned records'}
              if($script:mode -in @('success','appended-phase')){
                if($null -ne $caught){throw $caught}
                $receipt=Get-Content -LiteralPath $sessionPath -Raw|ConvertFrom-Json
                if($null-ne$receipt.PSObject.Properties['linux_server_allocator']){throw 'stock session gained allocator provenance'}
                $expectedStops=if($fixtureCase -ceq 'library-paired-browser'){6}else{8}
                if($receipt.status -cne 'passed-private-two-client-session' -or $script:stops.Count -ne $expectedStops){
                  throw 'successful session lost completed teardown'
                }
                if($fixtureCase -cin @('library-multiplayer','library-paired-browser') -and ($script:memoryWrites -ne 1 -or -not(Test-Path -LiteralPath $processMemoryObservationPath) -or $receipt.process_memory_observations.status -cne 'complete-observation' -or $receipt.process_memory_observations.performance_acceptance -ne $false)){
                  throw 'successful opt-in session lost its bounded memory receipt'
                }
                $expectedCaptures=switch($fixtureCase){'library-multiplayer'{10};'library-paired-browser'{12};default{0}}
                if($receipt.screenshots.Count -ne $expectedCaptures){
                  throw 'successful teardown lost a required capture'
                }
                if($fixtureCase -ceq 'library-paired-browser'){
                  $phaseObservations=@($receipt.profiler_observations)
                  if($receipt.kind -cne 'MIR5LibraryPairedBrowserSessionV1' -or $receipt.paired_arm -cne 'published' -or $phaseObservations.Count-ne2){
                    throw 'successful paired Browser session lost its phase protocol evidence'
                  }
                  $initial=$phaseObservations|Where-Object {$_.phase-ceq'initial'}
                  $restart=$phaseObservations|Where-Object {$_.phase-ceq'restart'}
                  if(@($initial).Count-ne1 -or @($restart).Count-ne1 -or @($initial.markers).Count-ne3 -or @($restart.markers).Count-ne1){
                    throw 'paired Browser profiler phase/action counts differ'
                  }
                  foreach($phase in @($initial,$restart)){
                    if($phase.role-cne'server' -or -not(Test-Path -LiteralPath $phase.log_path) -or $phase.log_sha256-cne(Get-SessionHash $phase.log_path)){
                      throw 'paired Browser retained phase log provenance differs'
                    }
                  }
                  $initialText=Get-Content -LiteralPath $initial.log_path -Raw
                  $restartText=Get-Content -LiteralPath $restart.log_path -Raw
                  if($initialText-notmatch'first_open' -or $initialText-notmatch'shutdown server-initial' -or $initialText-match'reopen' -or $restartText-notmatch'reopen' -or $restartText-notmatch'shutdown server-restart' -or $restartText-match'first_open'){
                    throw 'paired Browser phase snapshots did not survive a replaced server log'
                  }
                }
                $expectedTail=if($fixtureCase-ceq'library-paired-browser'){
                  'client-restart-en,client-restart-de,server-restart'
                }else{
                  'client-restart-de,client-restart-en,server-restart'
                }
                if(($script:stops.ToArray()|Select-Object -Last 3) -join ',' -cne $expectedTail){throw 'final teardown is not reversed'}
              }else{
                if($null -eq $caught -or (Test-Path -LiteralPath $sessionPath)){throw 'failed session claimed success'}
                $expected=switch($script:mode){
                  'cleanup'{'late native cleanup failure'}
                  'missing-phase'{'paired Browser initial phase log lacks refresh stage'}
                  'missing-settled-capture'{'paired Browser final screenshot inventory differs'}
                  default{'original session failure'}
                }
                if($caught.Exception.Message -cne $expected){throw 'original session/cleanup failure was replaced'}
                if($fixtureCase -cin @('library-multiplayer','library-paired-browser') -and ($script:memoryWrites -ne 1 -or -not(Test-Path -LiteralPath $processMemoryObservationPath) -or $script:memoryReasons -notcontains 'native-session-failure')){
                  throw 'failed opt-in session lost its incomplete memory receipt'
                }
              }
            }
          }
        '''
        with tempfile.TemporaryDirectory(prefix="mir5-mp-teardown-") as work:
            result = subprocess.run(
                ["pwsh", "-NoLogo", "-NoProfile", "-Command", script],
                capture_output=True, text=True,
                env=dict(os.environ, MIR_TEST_SESSION=str(SESSION), MIR_TEST_WORK=work), check=False)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_library_session_memory_calibration_keeps_the_generic_ceiling(self):
        wrapper = WRAPPER.read_text(encoding="utf-8")
        calibration = json.loads(MEMORY_CALIBRATION.read_text(encoding="utf-8"))

        self.assertIn("[ValidateSet(7168,8192)][int]$SessionExpectedPeakMemoryMiB=8192", wrapper)
        self.assertIn(
            "$FixtureCase -ceq 'library-multiplayer' -or $SessionExpectedPeakMemoryMiB -eq 8192",
            wrapper,
        )
        self.assertIn(
            "-ExpectedPeakMemoryMiB $SessionExpectedPeakMemoryMiB -MaxNewOutputMiB 512",
            wrapper,
        )
        self.assertNotIn("-ExpectedPeakMemoryMiB 8192 -MaxNewOutputMiB 512", wrapper)
        self.assertIn("session_expected_peak_memory_mib=$SessionExpectedPeakMemoryMiB", wrapper)

        self.assertEqual(calibration["profile"]["path"], "tests/profiles/library-multiplayer-f200-2077.json")
        self.assertEqual(
            hashlib.sha256(F200_PROFILE.read_bytes()).hexdigest().upper(),
            calibration["profile"]["sha256"],
        )
        self.assertEqual(calibration["engine"]["sha256"], "D3BCFCA4DBEE407D472013B745CE2445D34AF6F021AACC5753EE0DAC54B56B0B")
        self.assertEqual(calibration["override"]["parameter"], "SessionExpectedPeakMemoryMiB")
        self.assertEqual(calibration["override"]["default_mib"], 8192)
        self.assertEqual(calibration["override"]["library_mib"], 7168)
        self.assertEqual(calibration["override"]["allowed_mib"], [7168, 8192])
        self.assertEqual(calibration["field_path"], "process.result.peak_sampled_private_bytes")

        peaks = []
        for receipt in calibration["receipts"]:
            with self.subTest(receipt=receipt["run"]):
                path = ROOT / receipt["gzip_path"]
                compressed = path.read_bytes()
                self.assertEqual(hashlib.sha256(compressed).hexdigest().upper(), receipt["gzip_sha256"])
                raw = gzip.decompress(compressed)
                self.assertEqual(hashlib.sha256(raw).hexdigest().upper(), receipt["raw_sha256"])
                captured = json.loads(raw)
                self.assertEqual(captured["status"], "passed-private-two-client-fixture")
                self.assertEqual(captured["source_head"], receipt["source_commit"])
                self.assertEqual(captured["engine"]["sha256"], calibration["engine"]["sha256"])
                self.assertEqual(captured["profile"]["sha256"], calibration["profile"]["sha256"])
                peak = captured["process"]["result"]["peak_sampled_private_bytes"]
                self.assertEqual(peak, receipt["peak_sampled_private_bytes"])
                peaks.append(peak)

        self.assertEqual(max(peaks), calibration["observed_max_private_bytes"])
        self.assertEqual(
            calibration["override"]["library_bytes"] - max(peaks),
            calibration["observed_headroom_bytes"],
        )
        self.assertGreater(calibration["observed_headroom_bytes"], 0)
        self.assertEqual(
            calibration["observed_headroom_percent"],
            round(calibration["observed_headroom_bytes"] * 100 / max(peaks), 1),
        )

        refusal = calibration["refused_current_library_attempt"]
        default_bytes = calibration["override"]["default_mib"] * 1024 * 1024
        self.assertEqual(
            refusal["physical_reserve_bytes"] + default_bytes,
            refusal["default_required_bytes"],
        )
        self.assertEqual(
            refusal["default_required_bytes"] - refusal["free_bytes"],
            refusal["default_deficit_bytes"],
        )
        self.assertEqual(
            refusal["physical_reserve_bytes"] + calibration["override"]["library_bytes"],
            refusal["calibrated_required_bytes"],
        )
        self.assertEqual(
            refusal["free_bytes"] - refusal["calibrated_required_bytes"],
            refusal["calibrated_snapshot_headroom_bytes"],
        )


    def test_row_identity_exact_registration_input_and_queue_oracle(self):
        profile_path = ROOT / "tests/profiles/library-row-identity-native-f200-2077.json"
        profile = json.loads(profile_path.read_bytes())
        self.assertEqual(hashlib.sha256(profile_path.read_bytes()).hexdigest().upper(),
                         "8C17F1391E1D149BF78F68AF3ED9EF1D7B43E9B354E8AFCB3750F37E6C12F056")
        self.assertEqual([row["name"] for row in profile["mods"]],
                         ["base", "a-mir-fixture-library-row-identity", "more-infinite-research"])
        script = r'''
          $ErrorActionPreference='Stop'
          Set-StrictMode -Version Latest
          function Assert-Session([bool]$OK,[string]$Message){if(-not $OK){throw $Message}}
          function Test-LibraryInteger($Value){$Value -is [int] -or $Value -is [long]}
          function Refuse([scriptblock]$Action,[string]$Reason){
            $message=$null
            try{& $Action | Out-Null}catch{$message=$_.Exception.Message}
            if(-not $message -or -not $message.Contains($Reason)){throw "Opposing observation did not refuse: $Reason / $message"}
          }
          . ./tools/lib/validation/LibraryRowIdentityScenario.ps1
          Assert-MIRLibraryRowIdentitySessionId 3 3 1
          Refuse {Assert-MIRLibraryRowIdentitySessionId 1 1 1} 'distinct isolated'
          Refuse {Assert-MIRLibraryRowIdentitySessionId 3 4 1} 'distinct isolated'
          Refuse {Assert-MIRLibraryRowIdentitySessionId 3 3 4294967295} 'distinct isolated'
          $before=@{phase='queue';stage='input-before-mir';player=1;index=2;event_tick=52;tick=52;displayed='mirrowidentity-b';
                    queue_before=@('mirrowidentity-a','mirrowidentity-b');queue_after=@('mirrowidentity-b','mirrowidentity-a')}
          $after=@{phase='queue';stage='selection';player=1;input_tick=52;tick=53;selected='mirrowidentity-b';length=16;
                   queue=@('mirrowidentity-b','mirrowidentity-a')}
          $leg=Assert-MIRLibraryRowIdentityClick @($before,$after) queue 1 51
          if($leg.selection.selected -cne 'mirrowidentity-b'){throw 'wrong displayed technology witnessed'}
          Refuse {Assert-MIRLibraryRowIdentityClick @($before,$after) queue 1 52} 'identity or timing'
          Refuse {Assert-MIRLibraryRowIdentityClick @($before,$before,$after) queue 1 51} 'exactly one'
          $after.selected='mirrowidentity-a'
          Refuse {Assert-MIRLibraryRowIdentityClick @($before,$after) queue 1 51} 'identity or timing'
          $after.selected='mirrowidentity-b'
          $before.queue_after=$before.queue_before
          Refuse {Assert-MIRLibraryRowIdentityClick @($before,$after) queue 1 51} 'across the native reorder'
          $review=Join-Path $env:MIR_ROW_TEST_ROOT 'review.json'
          $hash='A'*64
          Write-MIRLibraryRowIdentityJson $review @{schema=1;phase='queue';capture_sha256=$hash;x=77;y=83}
          $point=Read-MIRLibraryRowIdentityReview $review queue $hash 1280 720
          if($point.x -ne 77 -or $point.y -ne 83){throw 'the bound input point differs'}
          Refuse {Read-MIRLibraryRowIdentityReview $review persist $hash 1280 720} 'stale, misbound'
          Refuse {Read-MIRLibraryRowIdentityReview $review queue ('B'*64) 1280 720} 'stale, misbound'
          Refuse {Read-MIRLibraryRowIdentityReview $review queue $hash 75 720} 'stale, misbound'
          Refuse {Write-MIRLibraryRowIdentityJson $review @{}} 'exists'
        '''
        with tempfile.TemporaryDirectory(prefix="mir-library-row") as scratch:
            env = {**os.environ, "MIR_ROW_TEST_ROOT": scratch}
            completed = subprocess.run(["pwsh", "-NoProfile", "-Command", script], cwd=ROOT, env=env,
                                       text=True, capture_output=True, check=False)
            self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lua-runtime-dir", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.lua_runtime_dir.resolve(strict=True)))
    from lupa.lua52 import LuaRuntime
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(LibraryMultiplayerFixtureTests))
    sys.exit(0 if result.wasSuccessful() else 1)
