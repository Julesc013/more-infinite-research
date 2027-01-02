"""Pure Lua 5.2 controls for the private MIR5 Library slice, not native evidence."""
import argparse
import json
from pathlib import Path
import sys
import unittest
from worker_storage_recovery_fixture import MINIMAL_NATIVE_FACTS

ROOT = Path(__file__).resolve().parents[1]


class LibraryTests(unittest.TestCase):
    def test_research_refresh_normalizes_the_query_once(self):
        self.lua.execute(r'''
          package.preload["presentation.library_model"]=nil
          package.loaded["presentation.library_model"]=nil
          boot()
          library_declarations={{id=gear.name,family="research_gears"}}
          local root=library.open(player,{query="GEAR",selected=gear.name})
          local field=research_filters(root).mir_library_query
          local model=require("presentation.library_model")
          local normalize=model.normalize
          local query_reads=0
          model.normalize=function(view, context)
            if context and (view.search=="GEAR" or view.search=="gear") then
              query_reads=query_reads+1
            end
            return normalize(view, context)
          end
          assert(library.open(player,{search="GEAR",selected=gear.name})==root)
          assert(query_reads==1,"one refresh normalized the same search "..query_reads.." times")
          assert(research_filters(root).mir_library_query==field and field.text=="GEAR")
          local list=research_content(root).mir_library_list_pane.mir_library_results
          assert(#list.items==1 and list.selected_index==1)
          assert(storage.mir_library.players[1].selected==gear.name)
        ''')

    def test_research_render_shares_one_queue_observation_between_list_and_detail(self):
        self.lua.execute(r'''
          -- This control exercises the production model rather than the
          -- lightweight GUI-double model used by most layout-only tests.
          package.preload["presentation.library_model"] = nil
          package.loaded["presentation.library_model"] = nil
          boot()
          library_declarations={{id=gear.name,family="research_gears",progression=1}}
          local force, queue_reads = player.force, 0
          local queue={gear}
          force.research_queue=nil
          setmetatable(force,{__index=function(_,key)
            if key=="research_queue" then queue_reads=queue_reads+1;return queue end
          end})
          local root=library.open(player,{family="mir",selected=gear.name})
          assert(root and queue_reads==1,
            "one Research render must share the queue fact, reads="..queue_reads)
          -- A distinct next render observes the changed native queue once.
          queue={foreign}
          assert(library.open(player,{family="mir",selected=gear.name})==root)
          assert(queue_reads==2,"the next render must refresh its live queue fact")
          assert(gear.level==3 and foreign.level==1)

          -- A configuration index is static while it is loaded.  The source
          -- declaration is observed again only after configuration invalidates
          -- that index, never once per open view.
          boot()
          local family_reads=0
          local authored=setmetatable({id=gear.name,progression=1},{__index=function(_,key)
            if key=="family" then family_reads=family_reads+1;return "research_gears" end
          end})
          library_declarations={authored}
          library.open(player,{tab="queue"})
          local prepared_reads=family_reads
          library.open(player,{tab="queue"})
          assert(family_reads==prepared_reads,"reopen reread immutable family declarations")
          library.on_configuration_changed()
          library.open(player,{tab="queue"})
          assert(family_reads>prepared_reads,"configuration retained the prior family declaration index")
        ''')

    def test_research_refresh_reuses_the_technology_for_an_untranslated_row(self):
        self.lua.execute(r'''
          package.preload["presentation.library_model"]=nil
          package.loaded["presentation.library_model"]=nil
          boot()
          player.request_translation=nil
          player.request_translations=nil
          library_declarations={
            {id=gear.name,family="research_gears"},
            {id=foreign.name,family="research_gears"}
          }
          local options={family="mir",selected=gear.name}
          local root=library.open(player,options)
          local technology_reads=0
          local technologies=player.force.technologies
          player.force.technologies=setmetatable({}, {
            __index=function(_,id)
              if id==foreign.name then technology_reads=technology_reads+1 end
              return technologies[id]
            end,
            __pairs=function() return pairs(technologies) end
          })
          local function refresh_with_caption(expected)
            technology_reads=0
            assert(library.open(player,options)==root)
            assert(technology_reads==2,
              "expected the model and renderer to read the non-selected technology once each, got "..technology_reads)
            local items=research_content(root).mir_library_list_pane.mir_library_results.items
            for _,item in ipairs(items) do
              if item[2]=="[img=technology/"..foreign.name.."] " then
                assert(item[3]==expected)
                return
              end
            end
            error("non-selected technology icon is missing")
          end
          refresh_with_caption(foreign.localised_name)
          foreign.localised_name=nil
          refresh_with_caption(foreign.name)
          assert(storage.mir_library.players[1].selected==gear.name)
        ''')

    def test_research_search_skips_refolding_plain_lowercase_recipe_ids(self):
        self.lua.execute(r'''
          package.preload["presentation.library_model"]=nil
          package.loaded["presentation.library_model"]=nil
          local lower_id="copper-widget_72"
          local upper_a, lower_a=string.char(195,132), string.char(195,164)
          local bilingual_id="F"..upper_a.."HR-SPULE"
          local calls={}
          helpers={multilingual_to_lower=function(value)
            calls[value]=(calls[value] or 0)+1
            return (value:gsub(upper_a,lower_a)):lower()
          end}
          boot()
          player.request_translation=nil
          player.request_translations=nil
          gear.prototype.effects={{type="unlock-recipe",recipe=lower_id}}
          foreign.prototype.effects={{type="unlock-recipe",recipe=bilingual_id}}
          library_declarations={
            {id=gear.name,family="research_gears"},
            {id=foreign.name,family="research_gears"}
          }
          local root=library.open(player,{family="mir",query="no matching research"})
          local function search(query,id)
            assert(library.open(player,{family="mir",query=query,selected=id})==root)
            local list=research_content(root).mir_library_list_pane.mir_library_results
            assert(#list.items==1 and list.selected_index==1)
            assert(list.items[1][2]=="[img=technology/"..id.."] ")
          end

          calls={}
          search("COPPER WIDGET 72",gear.name)
          search("COPPER WIDGET 72",gear.name)
          assert(calls[lower_id]==nil,
            "already-lowercase recipe ID reached the engine lowercasing helper "..tostring(calls[lower_id]).." times")
          assert((calls["COPPER WIDGET 72"] or 0)>0,"uppercase query must use native lowercasing")
          calls={}
          search("f"..lower_a.."hr spule",foreign.name)
          assert((calls[bilingual_id] or 0)>0,"non-ASCII recipe ID must use native lowercasing")
        ''')

    def test_settings_refresh_handles_unavailable_readable_style_bounds(self):
        self.lua.execute('''
          for _, missing in ipairs{{maximal_width=true}, {maximal_height=true},
              {maximal_width=true, maximal_height=true}} do
            boot()
            local root = library.open(player, {tab="settings", settings_scope="research"})
            local page = root.mir_library_tabs.mir_library_settings_content
            local query = page.mir_library_settings_query
            local style = page.style
            local native_read = getmetatable(style).__index
            getmetatable(style).__index = function(target, key)
              if missing[key] then return nil end
              return native_read(target, key)
            end
            local before_level, before_enabled = gear.level, gear.enabled
            local before_progress = player.force.research_progress
            query.text = "gear"
            library.on_gui_text_changed({player_index=player.index, element=query})
            assert(storage.mir_library.players[player.index].settings_query == "gear")
            assert(page.mir_library_settings_query.text == "gear")
            assert(page.mir_library_settings_toolbar.valid
              and page.mir_library_settings_dynamic.valid)
            assert(gear.level == before_level and gear.enabled == before_enabled
              and player.force.research_progress == before_progress,
              "Settings presentation changed native research")
          end
        ''')

    def test_retained_title_restyles_through_the_shared_native_element_setter(self):
        self.lua.execute(r'''
          boot()
          local root=library.open(player,{query="gear",selected=gear.name})
          local query=research_filters(root).mir_library_query
          local close=root.mir_library_title.mir_library_close
          -- The exact 2.0.77 API permits a string write to GuiElement.style,
          -- while LuaStyle.name is read-only. Reproduce the old live toolbar
          -- style without replacing the root/button or losing personal input.
          assert(not pcall(function()close.style.name="tool_button"end),
            "the shared GUI double must reject the unsupported2.0name write")
          close.style="tool_button";close.style.width=30;close.style.height=30
          assert(close.style.name=="tool_button")
          assert(library.open(player)==root and root.mir_library_title.mir_library_close==close
            and research_filters(root).mir_library_query==query)
          assert(close.style.name=="frame_action_button" and close.style.maximal_width==24
            and close.style.maximal_height==24 and query.text=="gear",
            "refresh must portably restyle old live chrome and retain the query/caret")
        ''')

    def test_new_window_applies_frame_layout_once(self):
        self.lua.execute(r'''
          boot()
          local width_writes=0
          local native_add=screen.add
          screen.add=function(spec)
            local element=native_add(spec)
            if spec.name=="mir_research_browser" then
              local meta=getmetatable(element.style)
              local native_write=meta.__newindex
              meta.__newindex=function(style,key,value)
                if key=="width" then width_writes=width_writes+1 end
                native_write(style,key,value)
              end
            end
            return element
          end
          local root=library.open(player,{query="gear",selected=gear.name})
          assert(root.valid and research_filters(root).mir_library_query.text=="gear")
          assert(width_writes==1,"new Library window applied frame width "..width_writes.." times")
        ''')

    def test_render_populates_family_choices_on_new_and_retained_controls(self):
        self.lua.execute(r'''
          boot()
          local descriptor_reads=0
          library_declarations={setmetatable({id=gear.name, name=gear.name}, {
            __index=function(_, key)
              if key=="family" then descriptor_reads=descriptor_reads+1;return "research_example" end
            end
          })}
          local initial_count
          local function observe_children(parent)
            local native_add=parent.add
            parent.add=function(spec)
              local child=native_add(spec)
              if spec.name=="mir_library_family" then
                initial_count=#spec.items
              else
                observe_children(child)
              end
              return child
            end
          end
          observe_children(screen)
          local root=library.open(player,{tab="queue",family="all"})
          local grid=research_filters(root).mir_library_filter_grid
          local family=grid.mir_library_family_field.mir_library_family
          assert(initial_count==0,"Family choices must be applied by render")
          assert(family.items[4]==gear.localised_name)
          assert(descriptor_reads<=2,"aggregate selection scanned family descriptors before rendering")
          local items,writes=family.items,0
          rawset(family,"items",nil)
          local meta=getmetatable(family)
          local read,write=meta.__index,meta.__newindex
          meta.__index=function(target,key)
            if key=="items" then return items end
            return read(target,key)
          end
          meta.__newindex=function(target,key,value)
            if key=="items" then items=value;writes=writes+1;return end
            write(target,key,value)
          end
          assert(library.open(player)==root and writes==0,"unchanged family choices were rewritten")
          gear.localised_name="Updated family"
          assert(library.open(player)==root and family.items[4]==gear.localised_name and writes==1)
        ''')

    def test_family_descriptor_limit_skips_native_caption_scan(self):
        self.lua.execute(r'''
          package.preload["presentation.library_model"] = nil
          package.loaded["presentation.library_model"] = nil
          boot()
          local descriptor_reads=0
          library_declarations={}
          for index=1,129 do
            local name="research_fixture_"..index
            library_declarations[index]=setmetatable({id=name}, {
              __index=function(_, key)
                if key=="family" then descriptor_reads=descriptor_reads+1;return name end
              end
            })
          end
          local root=library.open(player,{tab="queue",family="all"})
          local family=research_filters(root).mir_library_filter_grid.mir_library_family_field.mir_library_family
          assert(#family.items==3 and family.selected_index==2,"aggregate choices changed beyond the descriptor limit")
          assert(descriptor_reads==0,"read descriptors for family choices the Library omitted")
        ''')

    def test_title_caption_and_handle_share_the_owned_header_drag_target(self):
        self.lua.execute(r'''
          boot()
          local root=library.open(player,{query="gear",selected=gear.name})
          local title=root.mir_library_title
          local caption,handle=title.mir_library_title_label,title.mir_library_drag
          -- Native draggable windows attach their target to the title flow;
          -- the caption/handle pass interaction through it. Action buttons
          -- keep their own input so this cannot disable close or resize.
          assert(title.drag_target==root,"the owned title flow must provide the native drag target")
          assert(caption.ignored_by_interaction==true and handle.ignored_by_interaction==true,
            "the title caption and handle must pass native dragging to their title flow")
          for _,name in ipairs({"layout_smaller","layout_larger","layout_reset","close"}) do
            assert(title["mir_library_"..name].ignored_by_interaction~=true,
              "header actions must keep their own native interaction")
          end
          assert(player.opened==root,"native keyboard close must still target the owned Library")
          root.location={x=91,y=44}
          library.on_gui_location_changed({player_index=1,element=root})
          library.on_gui_closed({player_index=1,element=player.opened})
          assert(not root.valid and storage.mir_library.players[1].query=="gear"
            and storage.mir_library.players[1].location.x==91,
            "native close must preserve the user's research query and dragged position")
        ''')

    def test_outer_pages_reserve_the_authored_title_and_tab_height_budget(self):
        self.lua.execute(r'''
          boot()
          player.display_resolution,player.display_scale={width=2560,height=1440},1.25
          local root=library.open(player,{selected=gear.name,query="gear"})
          local tabs=root.mir_library_tabs
          local function check_pages()
            -- Published 4.7.3's renderer reserves 112 logical pixels for the
            -- title, tabs and frame. Its accepted page budget is independent
            -- of the candidate and of the observed six-pixel overrun.
            local maximum=math.max(120,root.style.maximal_height-112)
            for _,name in ipairs({"research_page","queue_content","settings_content","help_content"}) do
              local page=tabs["mir_library_"..name]
              assert(page.style.maximal_height<=maximum,
                "outer page must reserve the authored title, tabs and frame height")
              assert(page.vertical_scroll_policy=="auto" and page.horizontal_scroll_policy=="never")
            end
          end
          check_pages()
          for _=1,6 do
            library.on_gui_click({player_index=1,element=root.mir_library_title.mir_library_layout_smaller})
            assert(player.gui.screen.mir_research_browser==root and root.mir_library_tabs==tabs)
            check_pages()
          end
          assert(root.style.maximal_width==640 and root.style.maximal_height==480)
          for _,tab in ipairs({"settings","queue","help","research"}) do
            assert(library.open(player,{tab=tab})==root)
            check_pages()
          end
          assert(storage.mir_library.players[1].query=="gear"
            and storage.mir_library.players[1].selected==gear.name)
        ''')

    def test_normal_research_details_use_full_height_without_a_toolbar_or_unlimited_cap_paragraph(self):
        self.lua.execute('''
          boot()
          player.display_resolution,player.display_scale={width=2560,height=1440},1.25
          local model=require("presentation.library_model")
          local original=model.rows
          model.rows=function(...)
            local rows=original(...);rows[1].cap=nil;rows[1].cap_state="unlimited";return rows
          end
          prototypes={item={["automation-science-pack"]={valid=true,name="automation-science-pack",localised_name="Automation science pack"}}}
          model.detail=function()return {cost={count=16000,energy=3600,
            ingredients={{name="automation-science-pack",amount=1}}},effects={},prerequisites={}} end
          local queue,current,progress=player.force.research_queue,player.force.current_research,player.force.research_progress
          local root=library.open(player,{selected=gear.name})
          local body=research_content(root)
          local left=body.mir_library_list_pane
          assert(left.type=="flow" and left.direction=="vertical")
          assert(body._children[1]==left and body._children[2]==body.mir_library_detail,
            "no toolbar row may displace the selected detail below the list header")
          local actions=left.mir_library_actions
          assert(actions.type=="table" and actions.column_count==5)
          assert(actions.mir_library_hide and actions.mir_library_inspect_settings
            and actions.mir_library_open_native and actions.mir_library_close)
          assert(actions.mir_library_close.type=="sprite-button" and actions.mir_library_close.tooltip[1]=="mir-browser.close")
          assert(body.mir_library_detail.style.maximal_height==body.style.maximal_height)
          local facts=body.mir_library_detail.mir_library_research_facts
          assert(facts.mir_library_detail_cap==nil and facts.mir_library_detail_level.tooltip[1]=="mir-browser.cap-unlimited")
          assert(facts.mir_library_science_icons and facts.mir_library_production_check)
          assert(player.force.research_queue==queue and player.force.current_research==current
            and player.force.research_progress==progress)

          player.display_resolution={width=1280,height=720}
          library.close(player)
          root=library.open(player,{selected=gear.name})
          left=research_content(root).mir_library_list_pane
          actions=left.mir_library_actions
          assert(actions.column_count==2 and actions.mir_library_inspect_settings.style.maximal_width>100,
            "narrow list headers wrap actions rather than clipping the Settings label")
          assert(left.mir_library_results.style.maximal_height+92<=left.style.maximal_height)
        ''')

    def test_debug_sharing_guidance_stays_on_the_export_without_a_clipped_duplicate_footer(self):
        self.lua.execute('''
          helpers={write_file=function() error("opening Debug exported a file") end}
          boot()
          local page=library.open(player,{tab="help"}).mir_library_tabs.mir_library_help_content
          local panel=debug_report(page)
          assert(panel.mir_library_export_privacy==nil)
          assert(panel.mir_library_report_local.caption[1]=="mir-browser.report-local")
          assert(panel.mir_library_report_local.tooltip[1]=="mir-browser.export-sharing-guidance")
          assert(panel.mir_library_export_diagnostics.tooltip[4][1]=="mir-browser.export-sharing-guidance")
          local preview=panel.mir_library_report_preview
          panel.add{type="label",name="mir_library_export_privacy",caption={"mir-browser.export-sharing-guidance"}}
          panel.mir_library_report_local.tooltip=nil
          panel.mir_library_export_diagnostics.tooltip={"mir-browser.export-diagnostics-tooltip"}
          library.open(player,{tab="help"})
          assert(panel.mir_library_export_privacy==nil and panel.mir_library_report_preview==preview)
          assert(panel.mir_library_report_local.tooltip[1]=="mir-browser.export-sharing-guidance")
          assert(panel.mir_library_export_diagnostics.tooltip[4][1]=="mir-browser.export-sharing-guidance")
        ''')

    def test_migration_report_is_dismissible_persistent_and_available_to_joining_players(self):
        self.lua.execute(r'''
          boot()
          local report=require("runtime.migration_report")
          local key="mir_migration_report_window"
          local screen=player.gui.screen
          local screen_add=screen.add
          screen.add=function(spec)
            if spec.name~=key then return screen_add(spec) end
            assert(spec.tags==nil,"Factorio 1.0 cannot create a tagged GUI element")
            local frame=screen_add(spec)
            local meta=getmetatable(frame)
            local read=meta.__index
            meta.__index=function(element,field)
              assert(field~="tags","Factorio 1.0 has no LuaGuiElement.tags")
              return read(element,field)
            end
            return frame
          end
          local function action(frame,name)
            return frame.mir_migration_report_actions["mir_migration_report_"..name]
          end
          local opened={valid=true}
          player.opened=opened
          game.connected_players={player}
          local messages={}
          log=function(message) messages[#messages+1]=message end
          local entries={
            {code="cap-restored",message="Restored a verified cap.",disposition="verified"},
            {code="recipe-missing",message="Current casting bonus retained.",family="lds",force_index=1,disposition="observed"},
            {code="cargo-parked",message="MIR cargo caps are paused.",scope="cargo",disposition="held"},
          }
          report.record(entries,{cargo=true})
          assert(report.is_held("cargo") and not report.is_held("recipe"))
          assert(messages[1]:find("[MIR migration] incomplete historical research",1,true))
          local frame=player.gui.screen[key]
          assert(frame.valid and player.opened==opened and game.tick_paused~=true)
          assert(action(frame,"dismiss").caption=="Continue playing")
          assert(report.on_gui_click{player_index=1,element=action(frame,"dismiss")})
          assert(player.gui.screen[key]==nil and player.opened==opened and report.is_held("cargo"))
          local foreign=screen_add{type="frame",name=key}
          foreign.add{type="flow",name="mir_migration_report_actions"}
          assert(not report.show_details(player) and foreign.valid,"a foreign frame must survive a name collision")
          foreign.destroy()

          package.loaded["runtime.migration_report"]=nil
          report=require("runtime.migration_report")
          report.on_player_joined{player_index=1}
          report.record({}, {})
          assert(player.gui.screen[key]==nil and report.is_held("cargo"),"unchanged warnings reopened after load")
          local other={index=2,valid=true,gui={screen=gui_container(nil)},
            display_resolution={width=1920,height=1080},display_scale=1}
          local get_player=game.get_player
          game.get_player=function(index) if index==2 then return other end return get_player(index) end
          report.on_player_joined{player_index=2}
          assert(other.gui.screen[key].valid)
          assert(not report.on_gui_click{player_index=1,element=action(other.gui.screen[key],"dismiss")})

          local root=library.open(player,{tab="help"})
          local tools=root.mir_library_tabs.mir_library_help_content.mir_library_help_panes.mir_library_help_tools
          library.on_gui_click{player_index=1,element=tools.mir_library_migration_report}
          local detail=player.gui.screen[key]
          local preview=detail.children[1]
          assert(preview.read_only and preview.text:find("Verified corrections",1,true))
          assert(preview.text:find("Current casting bonus retained.",1,true))
          assert(preview.text:find("MIR adjustments skipped",1,true))
          assert(player.opened==root)
          report.on_gui_click{player_index=1,element=action(detail,"recovery")}
          assert(player.gui.screen[key].children[1].text:find("preserved original save",1,true))

          local command
          commands={add_command=function(name,help,callback)
            assert(name=="mir-migration-report")
            command=callback
          end}
          player.print=function(text) messages[#messages+1]=text end
          report.register_command()
          local previous=storage.mir_migration_report
          command{player_index=1}
          assert(storage.mir_migration_report==previous and messages[#messages]:find("Current casting bonus retained.",1,true))
          report.record({}, {cargo=false})
          assert(not report.is_held("cargo") and report.available())
        ''')

    def test_queue_restores_the_original_numbered_full_height_native_projection(self):
        self.lua.execute('''
          boot()
          player.display_resolution,player.display_scale={width=2560,height=1440},1.25
          local queue,current,progress=player.force.research_queue,player.force.current_research,player.force.research_progress
          local root=library.open(player,{tab="queue"})
          local page=root.mir_library_tabs.mir_library_queue_content
          local list=page.mir_library_queue_list
          assert(page.mir_library_queue_heading.caption[1]=="mir-browser.queue")
          assert(list.items[1][2]=="1. " and list.items[1][3]==gear.localised_name)
          assert(list.style.minimal_height==page.style.maximal_height-130 and list.style.minimal_width==root.style.maximal_width-64)
          assert(player.force.research_queue==queue and player.force.current_research==current
            and player.force.research_progress==progress)
          assert(list.visible==true and page.mir_library_queue_empty.visible==false)
          -- Model an engine queue transition; rendering must only project it.
          local empty={};player.force.research_queue=empty
          assert(library.open(player,{tab="queue"})==root)
          assert(page.mir_library_queue_list==list and list.visible==false
            and page.mir_library_queue_empty.visible==true and #list.items==0,
            "an empty queue must show its message without an empty full-height grid")
          assert(player.force.research_queue==empty and player.force.current_research==current
            and player.force.research_progress==progress)
        ''')

    def test_queue_observation_failures_are_unavailable_and_recover_without_native_writes(self):
        for failure in ("read", "iteration", "entry", "invalid-name", "missing", "invalid-force"):
            with self.subTest(failure=failure):
                self.lua.globals().queue_failure = failure
                self.lua.execute(r'''
                  boot()
                  local force = player.force
                  local native_queue, current, progress = force.research_queue, force.current_research, force.research_progress
                  local level, enabled = gear.level, gear.enabled
                  if queue_failure == "read" then
                    force.research_queue = nil
                    setmetatable(force, {__index=function(_, key)
                      if key == "research_queue" then error("queue observation unavailable") end
                    end})
                  elseif queue_failure == "iteration" then
                    force.research_queue = setmetatable({}, {__ipairs=function()
                      local index = 0
                      return function()
                        index = index + 1
                        if index == 1 then return index, gear end
                        error("queue iteration interrupted")
                      end
                    end})
                  elseif queue_failure == "entry" then
                    force.research_queue = {gear, setmetatable({}, {__index=function()
                      error("queued technology observation unavailable")
                    end})}
                  elseif queue_failure == "invalid-name" then
                    force.research_queue = {gear, {name=""}}
                  elseif queue_failure == "missing" then
                    force.research_queue = nil
                  else
                    force.valid = false
                  end
                  local observed_queue = rawget(force, "research_queue")
                  local root = library.open(player, {tab="queue"})
                  local page = root.mir_library_tabs.mir_library_queue_content
                  local list = page.mir_library_queue_list
                  assert(page.mir_library_queue_empty.visible == false,
                    "a failed queue observation claimed the queue was empty")
                  local unavailable = assert(page.mir_library_queue_unavailable,
                    "a failed queue observation needs an unavailable message")
                  assert(unavailable.visible and unavailable.caption[1] == "mir-browser.detail-unavailable"
                    and unavailable.caption[2][1] == "mir-browser.queue")
                  assert(list.visible == false and #list.items == 0,
                    "an incomplete queue must not expose a partial projection")
                  assert(rawget(force, "research_queue") == observed_queue
                    and force.current_research == current and force.research_progress == progress
                    and gear.level == level and gear.enabled == enabled,
                    "an unavailable queue view changed native research")
                  -- A later successful observation must restore the same retained controls.
                  setmetatable(force, nil)
                  force.valid, force.research_queue = true, native_queue
                  assert(library.open(player, {tab="queue"}) == root)
                  assert(page.mir_library_queue_list == list and list.visible and #list.items == 1
                    and not unavailable.visible and not page.mir_library_queue_empty.visible)
                  local empty = {}
                  force.research_queue = empty
                  library.open(player, {tab="queue"})
                  assert(not unavailable.visible and page.mir_library_queue_empty.visible
                    and not list.visible and #list.items == 0)
                  assert(force.research_queue == empty and force.current_research == current
                    and force.research_progress == progress and gear.level == level and gear.enabled == enabled)
                ''')

    def test_queue_selection_refuses_an_unavailable_entry_without_changing_personal_view(self):
        self.lua.execute(r'''
          boot()
          local root = library.open(player, {tab="queue"})
          local list = root.mir_library_tabs.mir_library_queue_content.mir_library_queue_list
          local view = storage.mir_library.players[player.index]
          local selected, current, progress = view.selected, player.force.current_research, player.force.research_progress
          local queue = {gear, setmetatable({}, {__index=function()
            error("queued technology no longer readable")
          end})}
          player.force.research_queue = queue
          list.selected_index = 1
          local ok, reason = pcall(library.on_gui_selection_state_changed,
            {player_index=player.index, element=list})
          assert(ok, "unavailable queue selection escaped its UI boundary: " .. tostring(reason))
          assert(view.tab == "queue" and view.selected == selected,
            "a partial queue observation navigated to a different research view")
          assert(player.force.research_queue == queue and player.force.current_research == current
            and player.force.research_progress == progress and gear.level == 3 and gear.enabled == false)
        ''')

    def test_selection_uses_the_displayed_research_identity_before_native_refresh(self):
        self.lua.execute(r'''
          package.preload["presentation.library_model"] = nil
          package.loaded["presentation.library_model"] = nil
          boot_native_events()
          local force = player.force
          local rows = {}
          for index, letter in ipairs({"a","b","c"}) do
            local name = "rendered-research-" .. letter
            local tech = {name=name, valid=true, level=1, enabled=true,
              prototype={max_level=3}, prerequisites={}, force=force}
            force.technologies[name], rows[index] = tech, tech
          end
          force.research_queue, force.current_research = {rows[1], rows[2], rows[3]}, rows[1]
          local root = open_routed({family="external", status=4, sort="name-asc"})
          local list = research_content(root).mir_library_list_pane.mir_library_results
          assert(#list.items == 3 and list.items[2][2] == "[img=technology/" .. rows[2].name .. "] ",
            "expected displayed row 2 to be B, got " .. #list.items .. " items and " .. tostring(list.items[2] and list.items[2][2]))
          native_handlers.events[7]({force=force})
          local native_queue = {rows[2], rows[3]}
          force.research_queue, force.current_research = nil, rows[2]
          local queue_reads = 0
          setmetatable(force, {__index = function(_, key)
            if key == "research_queue" then
              queue_reads = queue_reads + 1
              return native_queue
            end
          end})
          list.selected_index = 2
          library.on_gui_selection_state_changed({player_index=1, element=list})
          assert(storage.mir_library.players[1].selected == rows[2].name,
            "selection moved to a different row when the queued filter shifted")
          assert(list.selected_index == 1, "clicked row did not move to its live position")
          assert(queue_reads == 1, "selection and detail must share one queue observation")
          local open = research_content(root).mir_library_list_pane.mir_library_actions.mir_library_open_native
          library.on_gui_click({player_index=1, element=open})
          assert(player.opened_technology == rows[2] and force.research_queue == native_queue
            and force.current_research == rows[2] and force.research_progress == .5)
        ''')

    def test_queue_selection_uses_the_displayed_identity_and_rejects_stale_rows(self):
        self.lua.execute(r'''
          package.preload["presentation.library_model"] = nil
          package.loaded["presentation.library_model"] = nil
          boot()
          local force = player.force
          local root = library.open(player, {tab="queue",family="all"})
          local function reopen(queue)
            force.research_queue = queue
            library.open(player, {tab="queue"})
            return root.mir_library_tabs.mir_library_queue_content.mir_library_queue_list
          end
          local function click(list, index)
            list.selected_index = index
            library.on_gui_selection_state_changed({player_index=1,element=list})
            return storage.mir_library.players[1]
          end
          local list = reopen({gear, foreign})
          assert(list.items[2][3] == foreign.localised_name)
          local reordered = {foreign, gear}
          force.research_queue = reordered
          package.loaded["runtime.library"] = nil
          library = require("runtime.library")
          library.on_load()
          local view = click(list, 2)
          assert(view.tab == "research" and view.selected == foreign.name,
            "queued selection used a newer order than the displayed order after load")
          assert(force.research_queue == reordered and force.current_research == gear
            and force.research_progress == .5)

          list = reopen({gear, foreign})
          force.research_queue = {gear}
          view = click(list, 2)
          assert(view.tab == "queue" and view.selected == foreign.name, "removed row navigated elsewhere")

          list = reopen({gear, foreign})
          local other_force = {index=2, research_queue={gear, foreign}, current_research=gear,
            technologies=force.technologies}
          player.force = other_force
          view = click(list, 1)
          assert(view.tab == "queue" and view.selected == foreign.name, "stale force's list accepted a selection")

          player.force = force
          list = reopen({gear, foreign})
          gear.valid = false
          view = click(list, 1)
          assert(view.tab == "queue" and view.selected == foreign.name, "invalid row accepted a selection")
        ''')

    def test_queue_unavailable_message_is_added_to_a_retained_older_view(self):
        self.lua.execute(r'''
          boot()
          local root = library.open(player, {tab="queue"})
          local page = root.mir_library_tabs.mir_library_queue_content
          local list = page.mir_library_queue_list
          if page.mir_library_queue_unavailable then page.mir_library_queue_unavailable.destroy() end
          library.open(player, {tab="queue"})
          assert(player.gui.screen.mir_research_browser == root and page.mir_library_queue_list == list,
            "adding queue observation status rebuilt the retained view")
          assert(page.mir_library_queue_unavailable and not page.mir_library_queue_unavailable.visible)
        ''')

    def test_debug_restores_original_sections_and_two_panes_without_an_export_on_open(self):
        self.lua.execute('''
          helpers={write_file=function() error("opening Debug exported a file") end}
          boot()
          player.display_resolution,player.display_scale={width=2560,height=1440},1.25
          local root=library.open(player,{tab="help"})
          local page=root.mir_library_tabs.mir_library_help_content
          local panes=page.mir_library_help_panes
          assert(panes.type=="flow" and panes.direction=="horizontal")
          local tools,report=panes.mir_library_help_tools,panes.mir_library_report_panel
          assert(tools.type=="scroll-pane" and tools.horizontal_scroll_policy=="never")
          for _,name in ipairs({"installation","report_options","configuration","layout","startup_crash"}) do
            assert(tools["mir_library_help_"..name.."_divider"].type=="line")
            assert(tools["mir_library_help_"..name].style.font=="default-bold")
          end
          assert(report.mir_library_report_preview.read_only and report.mir_library_report_preview.word_wrap)
          assert(report.mir_library_report_preview.style.minimal_height>400 and page.mir_library_help_summary==nil)
          local preview=report.mir_library_report_preview
          library.open(player,{tab="research"});library.open(player,{tab="help"})
          assert(page.mir_library_help_panes==panes and report.mir_library_report_preview==preview)
          local foreign=page.add{type="button",name="mir_library_report_select"}
          library.on_gui_click{player_index=1,element=foreign}
          assert(preview.focused~=true,"same-named button outside the report panel gained authority")
        ''')

    def test_research_controls_match_the_original_full_width_search_and_upper_labels(self):
        self.lua.execute('''
          boot()
          player.display_resolution={width=2560,height=1440};player.display_scale=1.25
          local root=library.open(player,{search="gear",selected=gear.name})
          local filters=research_filters(root)
          assert(filters.type=="flow" and filters.direction=="vertical")
          local query=filters.mir_library_query
          assert(query.style.maximal_width==root.style.maximal_width-64,
            "the original search uses the available window width")
          local grid=filters.mir_library_filter_grid
          assert(grid.type=="table" and grid.column_count==5)
          local order={"family","status","mode","sort","visibility"}
          for i,name in ipairs(order) do
            local box=grid["mir_library_"..name.."_field"]
            assert(grid._children[i]==box and box.direction=="vertical")
            assert(box._children[1]==box["mir_library_"..name.."_label"]
              and box._children[2]==box["mir_library_"..name])
            assert(box["mir_library_"..name.."_label"].visible==true)
          end
          assert(research_content(root).mir_library_list_pane.mir_library_results.items[1][2]=="[img=technology/"..gear.name.."] ")
          assert(research_content(root).mir_library_list_pane.mir_library_results.items[1][3]==gear.localised_name)
          query.text="gears"
          library.on_gui_text_changed({player_index=1,element=query})
          assert(research_filters(root)==filters and filters.mir_library_query==query and query.text=="gears")
          local family=storage.mir_library.players[1].family
          local flat=filters.add{type="drop-down",name="mir_library_family",selected_index=3}
          library.on_gui_selection_state_changed{player_index=1,element=flat}
          assert(storage.mir_library.players[1].family==family,
            "a same-named flat field must not bypass the owned grid/field ancestry")
          assert(gear.level==3 and gear.enabled==false and player.force.research_progress==.5)
        ''')

    def test_settings_use_one_profile_decode_for_values_and_sources(self):
        self.lua.execute(r'''
          boot()
          local calls = 0
          local names = {
            "ips-enable-research_gears", "ips-cost-base-research_gears",
            "ips-cost-linear-increment-research_gears", "ips-cost-growth-research_gears",
            "ips-max-level-research_gears"
          }
          local startup = {
            [names[1]]={value=true}, [names[2]]={value=4000},
            [names[3]]={value=7}, [names[4]]={value=2},
            ["mir-settings-profile-import"]={value="MIRSET1:once"}
          }
          settings = {startup=startup}
          helpers = {
            encode_string=function(v) return v end, decode_string=function(v) return v end,
            json_to_table=function(text)
              assert(text=="once")
              calls=calls+1
              return {schema=1, settings={
                [names[1]]=false, [names[2]]=8000, [names[3]]=0,
                [names[4]]=-1, [names[5]]=10
              }}
            end
          }
          for i=1,2 do
            local root=library.open(player,{tab="settings",settings_scope="research",settings_search="research_gears"})
            local detail=root.mir_library_tabs.mir_library_settings_content.mir_library_settings_dynamic.mir_library_settings_detail
            assert(calls==1, "profile decoded "..calls.." times")
            for index, origin in ipairs({"mirset1","mirset1","mirset1","direct","default"}) do
              local field=detail.mir_library_settings_fields["mir_library_setting_"..index.."_value"]
              assert(field.tooltip[4][1]=="mir-browser.source-"..origin, names[index])
            end
          end
          assert(startup[names[1]].value and startup[names[3]].value==7 and not startup[names[5]])
        ''')

    def test_settings_follow_the_authored_compact_field_value_grid(self):
        # Original8a settings_rows521-569 keeps provenance in the tooltip,
        # adds defaults only for changed values and marks imported overrides.
        self.lua.execute('''
          boot()
          settings.startup["ips-cost-growth-research_gears"]={value=1.25}
          local root=library.open(player,{tab="settings",settings_scope="research",settings_search="research_gears"})
          local detail=root.mir_library_tabs.mir_library_settings_content.mir_library_settings_dynamic.mir_library_settings_detail
          local page=root.mir_library_tabs.mir_library_settings_content
          local live={}
          for _,child in ipairs(page._children) do if child.valid then live[#live+1]=child end end
          assert(live[1]==page.mir_library_settings_search_label and live[2]==page.mir_library_settings_query
            and live[3]==page.mir_library_settings_toolbar,
            "the original labelled full-width search belongs above the scope buttons")
          assert(page.mir_library_settings_query.style.maximal_width==page.style.maximal_width-24)
          local fields=detail.mir_library_settings_fields
          assert(fields and fields.type=="table" and fields.column_count==2,
            "Settings must use the original compact field/value grid")
          assert(fields.style.horizontal_spacing==12 and fields.style.vertical_spacing==10)
          local growth=fields.mir_library_setting_4_value
          assert(growth.caption[1]=="mir-browser.setting-with-default" and growth.caption[2]=="1.25")
          assert(growth.tooltip[1]=="mir-browser.setting-provenance" and growth.tooltip[2]=="1.25")
          assert(fields.mir_library_setting_4_source==nil,
            "ordinary fields must not repeat the full provenance as another paragraph")
          assert(detail.mir_library_settings_title.style.font=="default-large-bold")
          assert(detail.mir_library_settings_source_summary.caption[1]=="mir-browser.source-direct")
          assert(settings.startup["ips-cost-growth-research_gears"].value==1.25)
          assert(gear.level==3 and gear.enabled==false and player.force.research_progress==.5)
        ''')

    def test_settings_read_only_price_uses_the_selected_force_and_shifted_route(self):
        self.lua.execute('''
          boot()
          local id = "inserter-capacity-bonus-12"
          local cap = "mir-max-level-inserter-capacity-bonus"
          library_declarations = {{id=id, family="inserter-capacity-bonus", cap_setting=cap}}
          settings.startup["mir-cost-base-inserter-capacity-bonus"]={value=0}
          local force = player.force
          force.name = "North"
          local tech = {valid=true, name=id, level=13, research_unit_count=1800, research_unit_energy=2700,
            research_unit_ingredients={{name="logistic-science-pack",amount=2}}, saved_progress=12/1800}
          local queue = {tech, tech}
          force.technologies[id], force.current_research, force.research_queue = tech, tech, queue
          force.research_progress = 12/1800
          local root=library.open(player,{tab="settings", settings_scope="research", settings_search="inserter-capacity-bonus"})
          local pane=root.mir_library_tabs.mir_library_settings_content.mir_library_settings_dynamic.mir_library_settings_detail
          local state=storage.mir_library.players[1]
          local function refresh()
            library.on_gui_click{player_index=1,element=pane.mir_library_settings_refresh}
            assert(storage.mir_library.players[1]==state)
          end
          assert(pane.mir_library_settings_force.caption[2]=="North")
          assert(pane.mir_library_settings_level.caption[2]==id)
          assert(pane.mir_library_settings_price.caption[2]=="1800" and pane.mir_library_settings_price.caption[3]+0==45)
          assert(pane.mir_library_settings_queued.caption[2]==2 and pane.mir_library_settings_packs.caption[3]:find("logistic",1,true))
          assert(pane.mir_library_settings_work.caption[1]=="mir-browser.price-active" and pane.mir_library_settings_work.caption[2]=="12")
          assert(pane.mir_library_settings_warning and not pane.mir_library_settings_native)
          assert(pane.mir_library_settings_fields.mir_library_setting_2_value.caption[2][4][1]=="mir-browser.price-inherited")
          assert(force.research_queue==queue and force.current_research==tech and tech.level==13 and force.research_progress==tech.saved_progress)
          -- Stale saved work must never replace or augment the live fraction.
          -- Exceeding the queue observation limit hides only the count.
          force.research_progress=1/4
          for i=3,1000 do queue[i]=tech end
          refresh()
          assert(pane.mir_library_settings_queued.caption[2]==1000)
          assert(pane.mir_library_settings_work.caption[2]=="450")
          queue[1001]=tech
          refresh()
          assert(pane.mir_library_settings_queued.caption[2]=="?")
          assert(pane.mir_library_settings_work.caption[2]=="450" and pane.mir_library_settings_warning)
          assert(force.research_queue==queue and #queue==1001 and queue[1001]==tech and tech.saved_progress==12/1800)
          for i=1001,3,-1 do queue[i]=nil end
          force.research_progress=0/0
          refresh()
          assert(pane.mir_library_settings_work.caption[1]=="mir-browser.detail-unavailable")
          assert(pane.mir_library_settings_queued.caption[2]==2 and pane.mir_library_settings_price.caption[2]=="1800")
          force.research_progress=1e-15
          refresh()
          assert(pane.mir_library_settings_warning and tonumber(pane.mir_library_settings_work.caption[2])>0)
          local second={name="South",index=2,current_research=gear,technologies={[id]=tech},research_queue={gear},research_progress=.75}
          player.force=second
          refresh()
          assert(pane.mir_library_settings_force.caption[2]=="South" and pane.mir_library_settings_queued.caption[2]==0)
          assert(pane.mir_library_settings_work.caption[1]=="mir-browser.price-parked" and pane.mir_library_settings_work.caption[2]=="12")
          assert(second.research_queue[1]==gear and second.research_progress==.75 and tech.saved_progress==12/1800)
          tech.saved_progress=nil
          refresh()
          assert(pane.mir_library_settings_work.caption[2]=="0" and not pane.mir_library_settings_warning)
          setmetatable(tech,{__index=function(_,key) if key=="saved_progress" then error("unreadable") end end})
          second.research_queue=nil
          refresh()
          assert(pane.mir_library_settings_work.caption[1]=="mir-browser.detail-unavailable" and pane.mir_library_settings_queued.caption[2]=="?")
          second.current_research={name=id,level=12}
          refresh()
          assert(pane.mir_library_settings_work.caption[1]=="mir-browser.detail-unavailable")
          second.technologies[id]=nil
          refresh()
          assert(pane.mir_library_settings_unavailable and not pane.mir_library_settings_open_native)
          second.technologies[id]=tech
          refresh()
          library.on_gui_click{player_index=1,element=pane.mir_library_settings_open_native}
          assert(player.opened_technology==tech and tech.level==13 and force.research_queue==queue)
        ''')

    def test_settings_only_explain_the_cost_tuple_for_an_available_native_owner(self):
        self.lua.execute('''
          script = {active_mods={base="2.1.23", ["space-age"]="2.1.23"}}
          package.loaded["research.settings"] = nil
          boot()
          local id="steel-plate-productivity"
          local steel={name=id,level=1,valid=true,research_unit_count=1500,research_unit_energy=3600}
          player.force.technologies[id]=steel
          library_declarations={{id=id,family="research_steel",cap_setting="ips-max-level-research_steel",
            ownership_kind="nativeowner",native_owner_identity=id}}
          local function inspect()
            local root=library.open(player,{tab="settings",settings_scope="research",settings_search="research_steel"})
            return root.mir_library_tabs.mir_library_settings_content.mir_library_settings_dynamic.mir_library_settings_detail
          end
          local pane=inspect()
          assert(pane.mir_library_settings_price.caption[2]=="1500" and pane.mir_library_settings_native)
          assert(pane.mir_library_settings_fields.mir_library_setting_2_value.caption=="8000")
          steel.research_unit_count=8000
          library.on_gui_click{player_index=1,element=pane.mir_library_settings_refresh}
          assert(pane.mir_library_settings_price.caption[2]=="8000")
          package.loaded["runtime.library"]=nil
          library_declarations={}
          library=require("runtime.library")
          pane=inspect()
          assert(pane.mir_library_settings_unavailable and not pane.mir_library_settings_native)
        ''')

    def test_settings_resolve_a_split_stream_from_live_work_without_changing_native_selection(self):
        self.lua.execute('''
          boot()
          local family = "research_material_tin"
          local cap = "ips-max-level-" .. family
          local head, tail = "recipe-prod-" .. family .. "-casting-1", "recipe-prod-" .. family .. "-casting-4"
          -- Deliberately put the continuation first in the authored list.
          library_declarations = {
            {id=tail, family=family, cap_setting=cap, progression=4},
            {id=head, family=family, cap_setting=cap, progression=1}
          }
          local early = {name=head, level=2, enabled=true, researched=false, research_unit_count=400,
            research_unit_energy=1800, prototype={max_level=3},
            research_unit_ingredients={{name="automation-science-pack",amount=1}}}
          local repeatable = {name=tail, level=4, enabled=true, researched=false, research_unit_count=1600,
            research_unit_energy=1800, prototype={max_level=4294967295},
            research_unit_ingredients={{name="utility-science-pack",amount=1}}}
          local force = player.force
          force.technologies[head], force.technologies[tail] = early, repeatable
          force.research_queue, force.current_research = {}, nil
          local root=library.open(player,{tab="settings",settings_scope="research",settings_search=family})
          local pane=root.mir_library_tabs.mir_library_settings_content.mir_library_settings_dynamic.mir_library_settings_detail
          local function refresh()
            library.on_gui_click{player_index=1,element=pane.mir_library_settings_refresh}
          end
          local function check(id, count)
            assert(pane.mir_library_settings_level.caption[2]==id)
            assert(pane.mir_library_settings_price.caption[2]==tostring(count))
          end
          check(head, 400)
          force.current_research, force.research_progress, force.research_queue = early, .25, {early}
          refresh()
          check(head, 400)
          assert(pane.mir_library_settings_work.caption[2]=="100")
          early.researched = true
          repeatable.saved_progress = 1/8
          force.current_research, force.research_queue = nil, {}
          refresh()
          check(tail, 1600)
          assert(pane.mir_library_settings_work.caption[1]=="mir-browser.price-parked"
            and pane.mir_library_settings_work.caption[2]=="200")
          assert(pane.mir_library_settings_packs.caption[3]:find("utility",1,true))
          local queue = {repeatable, repeatable, gear}
          force.current_research, force.research_progress, force.research_queue = repeatable, .5, queue
          refresh()
          check(tail, 1600)
          assert(pane.mir_library_settings_queued.caption[2]==2
            and pane.mir_library_settings_work.caption[2]=="800")
          -- A different stage taking priority does not retarget the rendered button.
          repeatable.saved_progress, early.researched = 0, false
          force.current_research, force.research_progress, force.research_queue = early, .25, {early}
          library.on_gui_click{player_index=1,element=pane.mir_library_settings_open_native}
          assert(player.opened_technology==repeatable)
          assert(force.current_research==early and force.research_progress==.25 and force.research_queue[1]==early)
          assert(early.level==2 and repeatable.level==4 and queue[3]==gear)
        ''')

    def test_settings_do_not_guess_an_ambiguous_price(self):
        self.lua.execute('''
          boot()
          local cap="ips-max-level-research_gears"
          library_declarations={{id=gear.name,family="research_gears",cap_setting=cap},
            {id=foreign.name,family="research_gears",cap_setting=cap}}
          gear.researched, gear.enabled = false, true
          player.force.current_research, player.force.research_queue = nil, {}
          gear.research_unit_count=100
          local root=library.open(player,{tab="settings",settings_scope="research",settings_search="research_gears"})
          local pane=root.mir_library_tabs.mir_library_settings_content.mir_library_settings_dynamic.mir_library_settings_detail
          assert(pane.mir_library_settings_unavailable and not pane.mir_library_settings_price)
        ''')

    def test_settings_share_the_availability_reason_for_only_the_selected_family(self):
        self.lua.execute(r'''
          boot()
          script = {active_mods={base="2.1.23", angelsbioprocessing="2.1.2", angelspetrochem="2.1.3",
            angelsrefining="2.1.3", angelssmelting="2.1.1", bobelectronics="3.0.1",
            bobplates="3.0.2", bobrevamp="3.0.1", bobtech="3.0.0"}}
          package.loaded["research.settings"] = nil
          local family = "research_material_platinum"
          local setting = "ips-enable-" .. family
          local function reload(enabled)
            settings.startup[setting] = {value=enabled}
            package.loaded["runtime.configuration"], package.loaded["runtime.library"] = nil, nil
            library = require("runtime.library")
          end
          reload(true)
          local reads, unavailable = {}, false
          local early, late = "recipe-prod-research_material_platinum-1", "recipe-prod-research_material_platinum-4"
          local force = player.force
          setmetatable(force.technologies, {
            __index=function(_, id)
              reads[#reads + 1] = id
              if unavailable then error("test could not observe " .. id) end
            end,
            __pairs=function() error("the Settings detail must not enumerate force technologies") end,
          })
          local function inspect(selected_family)
            reads = {}
            local root = library.open(player, {tab="settings", settings_scope="research",
              settings_search=selected_family or family})
            local detail = root.mir_library_tabs.mir_library_settings_content.mir_library_settings_dynamic
              .mir_library_settings_detail
            assert(not detail.mir_library_settings_price and not detail.mir_library_settings_open_native)
            return detail
          end
          local reason = "mir-browser.availability-not-available-in-bob-angel-profile"
          local detail = inspect()
          assert(detail.mir_library_settings_unavailable.caption[1] == reason,
            "Settings must show the Bob and Angel reason for missing Platinum")
          assert(#reads == 2 and reads[1] == early and reads[2] == late,
            "Settings observed technologies outside the Platinum family")
          local configured = detail.mir_library_settings_fields.mir_library_setting_1_value.caption
          if configured[1] == "mir-browser.setting-with-default" then configured = configured[2] end
          assert(configured[1] == "mir-browser.setting-on")

          local root = library.open(player, {tab="availability"})
          local found
          for _, label in ipairs(availability_entries(root).children) do
            local caption = label.caption
            if caption[2][1] == "technology-name.more-infinite-research.research_material_platinum" then
              assert(caption[3][1] == reason)
              found = true
            end
          end
          assert(found, "Availability omitted the explanation shown in Settings")

          unavailable = true
          assert(inspect().mir_library_settings_unavailable.caption[1] == "mir-browser.detail-unavailable",
            "An unreadable native observation must not claim a definite omission")
          unavailable = false
          force.technologies[early] = {valid=true, enabled=true}
          assert(inspect().mir_library_settings_unavailable.caption[1] == "mir-browser.detail-unavailable",
            "An existing unowned stage must not be described as omitted")
          force.technologies[early] = nil

          reload(false)
          detail = inspect()
          configured = detail.mir_library_settings_fields.mir_library_setting_1_value.caption
          if configured[1] == "mir-browser.setting-with-default" then configured = configured[2] end
          assert(configured[1] == "mir-browser.setting-off"
            and detail.mir_library_settings_unavailable.caption[1] == "mir-browser.detail-unavailable"
            and #reads == 0, "Explicit disablement must remain distinct from an unavailable profile")

          local board = "research_bob_wooden_board"
          require("runtime.catalogue").electronics_availability = function()
            return {{family=board, status="withheld", reason="not-available-in-bob-angel-profile"}}
          end
          settings.startup["ips-enable-" .. board] = {value=true}
          reload(true)
          detail = inspect(board)
          assert(detail.mir_library_settings_title.caption[4][1] == "item-name.bob-wooden-board"
            and detail.mir_library_settings_unavailable.caption[1] == "mir-browser.detail-unavailable",
            "A coarse electronics omission cannot establish a Settings reason")
          assert(force.current_research == gear and force.research_queue[1] == gear and force.research_progress == .5)
        ''')

    def test_stateless_settings_detail_renderer_keeps_field_order_and_unavailable_path(self):
        self.lua.execute(r'''
          local renderer = require("runtime.library_settings_detail")
          local original, calls, supplied = renderer.render, 0, nil
          renderer.render = function(options)
            calls, supplied = calls + 1, options
            assert(options.parent and options.detail_width > 0)
            assert(type(options.prefix) == "string" and type(options.add) == "function"
              and type(options.valid) == "function" and type(options.display) == "function"
              and type(options.section) == "function" and type(options.pixels) == "function")
            assert(options.state == nil and options.cache == nil and options.player == nil,
              "the stateless detail renderer received Library lifecycle state")
            return original(options)
          end
          boot()
          helpers = {encode_string=function(value) return value end,
            decode_string=function(value) return value end,
            json_to_table=function(value)
              if value == "settings-detail-profile" then return {
                schema=1, kind="mir-settings-profile", settings={
                  ["ips-cost-base-research_gears"]=777
                }}
              end
            end}
          settings.startup = {
            ["ips-enable-research_gears"]={value=false},
            ["ips-cost-base-research_gears"]={value=4242},
            ["ips-max-level-research_gears"]={value=0},
            ["mir-settings-profile-import"]={value="MIRSET1:settings-detail-profile"}
          }
          local root = library.open(player, {tab="settings", settings_scope="research", settings_search="research_gears"})
          local detail = root.mir_library_tabs.mir_library_settings_content.mir_library_settings_dynamic
            .mir_library_settings_detail
          assert(calls == 1 and supplied.parent == detail and supplied.selected.fields[1]
            and supplied.detail_width == detail.style.maximal_width)
          local expected = {"mir_library_settings_title", "mir_library_settings_scope",
            "mir_library_settings_force", "mir_library_settings_unavailable", "mir_library_settings_refresh",
            "mir_library_settings_effective_divider", "mir_library_settings_effective",
            "mir_library_settings_fields", "mir_library_settings_source_divider",
            "mir_library_settings_source", "mir_library_settings_source_summary"}
          for index, name in ipairs(expected) do
            assert(detail._children[index] == detail[name], "Settings detail tree changed at " .. name)
          end
          assert(#detail._children == #expected, "Settings detail gained an unexpected child")
          local fields = detail.mir_library_settings_fields
          assert(fields.mir_library_setting_1_value.caption[2][1] == "mir-browser.setting-off"
            and fields.mir_library_setting_1_value.tooltip[3][1] == "mir-browser.setting-on",
            "false/default display changed during extraction")
          assert(fields.mir_library_setting_2_value.caption[2] == "777"
            and fields.mir_library_setting_2_value.tooltip[2] == "4242"
            and fields.mir_library_setting_2_profile_marker
            and fields.mir_library_setting_2_source,
            "profile override/default provenance tree changed during extraction")
          assert(fields.mir_library_setting_5_value.caption[1] == "mir-browser.setting-unlimited",
            "zero unlimited-cap display changed during extraction")
          assert(detail.mir_library_settings_source_summary.caption[1] == "mir-browser.source-mirset1")
          assert(gear.level == 3 and gear.enabled == false and player.force.research_progress == .5)

          -- This is the exact pre-extraction tree contract for values whose
          -- display rules differ. It uses the same Library-provided format,
          -- section and pixel policies rather than duplicating either here.
          local long = string.rep("ä", 80)
          local parent = gui_container(nil)
          renderer.render({parent=parent, detail_width=256, prefix="mir_library_",
            add=supplied.add, valid=supplied.valid, display=supplied.display,
            section=supplied.section, pixels=supplied.pixels, selected={
              title="Synthetic settings", externally_supplied=true, fields={
                {name="fixture-enabled",caption="Enabled",effective=false,direct=false,default=true,source="direct"},
                {name="fixture-max-level-stream",caption="Cap",effective=0,direct=0,default=0,source="default"},
                {name="fixture-number",caption="Number",effective=1.23456789,direct=1.23456789,default=1,source="mirset1"},
                {name="fixture-text",caption="Text",effective=long,direct=long,default=long,source="direct"},
              }}})
          local expected_tree = {"mir_library_settings_title", "mir_library_settings_scope", "mir_library_settings_external",
            "mir_library_settings_effective_divider", "mir_library_settings_effective", "mir_library_settings_fields",
            "mir_library_settings_source_divider", "mir_library_settings_source", "mir_library_settings_source_summary"}
          for index, name in ipairs(expected_tree) do
            assert(parent._children[index] == parent[name], "pre-extraction synthetic tree changed at " .. name)
          end
          assert(#parent._children == #expected_tree)
          local synthetic = parent.mir_library_settings_fields
          local expected_fields = {"mir_library_setting_1_name", "mir_library_setting_1_value",
            "mir_library_setting_2_name", "mir_library_setting_2_value", "mir_library_setting_3_name",
            "mir_library_setting_3_value", "mir_library_setting_3_profile_marker", "mir_library_setting_3_source",
            "mir_library_setting_4_name", "mir_library_setting_4_value"}
          for index, name in ipairs(expected_fields) do
            assert(synthetic._children[index] == synthetic[name], "pre-extraction field tree changed at " .. name)
          end
          assert(synthetic.mir_library_setting_1_value.caption[2][1] == "mir-browser.setting-off"
            and synthetic.mir_library_setting_1_value.caption[3][1] == "mir-browser.setting-on")
          assert(synthetic.mir_library_setting_2_value.caption[1] == "mir-browser.setting-unlimited")
          assert(synthetic.mir_library_setting_3_value.caption[2] == "≈ 1.23457"
            and synthetic.mir_library_setting_3_value.caption[3] == "1"
            and synthetic.mir_library_setting_3_profile_marker and synthetic.mir_library_setting_3_source)
          assert(synthetic.mir_library_setting_4_value.caption == string.rep("ä", 58) .. "...",
            "the extracted renderer split or expanded the bounded UTF-8 preview")
          assert(parent.mir_library_settings_external and parent.mir_library_settings_source_summary.caption[1]
            == "mir-browser.source-mirset1")
          local empty = gui_container(nil)
          renderer.render({parent=empty, selected=nil, detail_width=256, prefix="mir_library_",
            add=supplied.add, valid=supplied.valid, display=supplied.display,
            section=supplied.section, pixels=supplied.pixels})
          assert(#empty._children == 1 and empty.mir_library_settings_empty
            and empty.mir_library_settings_empty.style.single_line == false
            and empty.mir_library_settings_empty.style.maximal_width == 240,
            "nil selection changed the retained empty-detail shape")

          library.close(player)
          local catalogue = require("research.settings")
          catalogue.registered_names = function() error("deliberate settings catalogue refusal") end
          package.loaded["runtime.library"] = nil
          library = require("runtime.library")
          root = library.open(player, {tab="settings"})
          local dynamic = root.mir_library_tabs.mir_library_settings_content.mir_library_settings_dynamic
          assert(dynamic.mir_library_settings_unavailable
            and dynamic.mir_library_settings_unavailable.caption[1] == "mir-browser.detail-unavailable"
            and calls == 3,
            "catalogue refusal bypassed the existing unavailable path or invoked the detail renderer")
          assert(gear.level == 3 and gear.enabled == false and player.force.research_progress == .5)
        ''')

    def test_unchanged_details_retain_widgets_snapshot_translation_tab_and_cold_load(self):
        self.lua.execute('''
          boot()
          gear.prototype.effects={{type="change-recipe-productivity",recipe="gears",change=.1}}
          gear.research_unit_ingredients={{name="red",amount=1}}
          player.force.recipes={gears={valid=true,localised_name="Gears"}}
          player.force.valid,gear.force=true,player.force
          player.surface={valid=true,index=1,name="nauvis"}
          defines={flow_precision_index={one_minute=1}}
          local reads=0
          player.force.get_item_production_statistics=function()
            reads=reads+1
            return {valid=true,get_flow_count=function() return 8 end}
          end
          local root=library.open(player,{selected=gear.name})
          local outer=research_content(root).mir_library_detail
          local facts,recipes=outer.mir_library_research_facts,outer.mir_library_recipe_list
          recipes.selected_index=1
          library.on_gui_click({player_index=1,element=facts.mir_library_production_check})
          local snapshot=facts.mir_library_production_results.mir_library_production_snapshot
          assert(snapshot and reads==1)
          local function retained()
            assert(research_content(root).mir_library_detail==outer)
            assert(outer.mir_library_research_facts==facts and facts.valid,
              "an unchanged refresh destroyed the facts scroll widget")
            assert(outer.mir_library_recipe_list==recipes and recipes.valid and recipes.selected_index==1,
              "an unchanged refresh destroyed recipe interaction state")
            assert(facts.mir_library_production_results.mir_library_production_snapshot==snapshot and reads==1,
              "an unchanged refresh discarded or resampled the explicit production snapshot")
          end
          library.open(player);retained()
          library.on_native_state_changed({force=player.force});library.on_native_refresh_tick();retained()
          local request=player.translation_requests[1]
          library.on_string_translated({player_index=1,id=request.id,translated=true,result=gear.localised_name})
          retained()
          local tabs=root.mir_library_tabs
          tabs.selected_tab_index=2;library.on_gui_selected_tab_changed({player_index=1,element=tabs})
          tabs.selected_tab_index=1;library.on_gui_selected_tab_changed({player_index=1,element=tabs});retained()
          -- A fresh module sees the same saved GUI and plain persisted inputs,
          -- without retaining any module-local presentation cache.
          storage=copy_gui_tags(storage)
          package.loaded["runtime.library"]=nil
          library=require("runtime.library")
          local live_game=game;game=nil;library.on_load();game=live_game
          library.open(player);retained()
          assert(gear.level==3 and not gear.enabled and player.force.research_progress==.5)
        ''')

    def test_retained_details_refresh_changed_native_facts_names_scope_and_geometry(self):
        self.lua.execute('''
          boot()
          library_declarations={{id=gear.name,name=gear.name,family="mir",cap=2,cap_setting="cap"}}
          player.force.recipes={gears={valid=true,localised_name="Gears"}}
          player.force.technologies.automation={valid=true,localised_name="Automation"}
          prototypes={item={red={valid=true,localised_name="Red science"}}}
          local detail={effects={{type="change-recipe-productivity",recipe="gears",change=.1}},
            recipe_targets={"gears"},cost={count=100,time=30,ingredients={{name="red",amount=1}}},
            prerequisites={"automation"},recipe_benefits_state="available",
            recipe_benefits={{current_productivity_bonus=.1,maximum_productivity=3}},
            next_level_has_effective_benefit=true,recipe_benefits_only_effects=true}
          require("presentation.library_model").detail=function() return detail end
          local root=library.open(player,{selected=gear.name})
          local function facts() return research_content(root).mir_library_detail.mir_library_research_facts end
          local function changed(mutate,check)
            local previous=facts()
            previous.mir_library_production_results.add{type="label",name="old_snapshot",caption="old"}
            mutate();library.open(player)
            assert(facts()~=previous and not previous.valid,"changed selected facts were retained")
            assert(facts().mir_library_production_results.old_snapshot==nil,"changed facts retained an old snapshot")
            if check then check(facts()) end
            local current=facts();library.open(player)
            assert(facts()==current,"freshly rendered unchanged facts must now be retained")
          end
          changed(function() gear.level=4 end,function(f) assert(f.mir_library_detail_level.caption[2]==4) end)
          changed(function() library_declarations[1].cap=7 end,function(f) assert(f.mir_library_detail_cap.caption[2]==7) end)
          changed(function() detail.cost.count=250 end,function(f) assert(f.mir_library_detail_cost.caption[2]=="250") end)
          changed(function() detail.effects[1].change=.2 end,function(f) assert(f.mir_library_effect_1.caption[2]=="20") end)
          changed(function() detail.recipe_benefits[1].current_productivity_bonus=.4 end,
            function(f) assert(f.mir_library_productivity_current_cap.caption[2]=="40") end)
          changed(function() gear.localised_name="New native name" end,
            function(f) assert(f.mir_library_detail_heading.mir_library_detail_title.caption=="New native name") end)
          changed(function() prototypes.item.red.localised_name="New science" end,
            function(f) assert(f.mir_library_science_icons.mir_library_science_1.tooltip[2]=="New science") end)
          changed(function() player.force.technologies.automation.localised_name="New prerequisite" end,
            function(f) assert(f.mir_library_prerequisite_icons.mir_library_prerequisite_1.tooltip=="New prerequisite") end)
          changed(function() player.force.recipes.gears.localised_name="New recipe" end,
            function() assert(research_content(root).mir_library_detail.mir_library_recipe_list.items[1][3]=="New recipe") end)
          changed(function() player.open_factoriopedia_gui=function() end end,
            function() assert(research_content(root).mir_library_detail.mir_library_recipe_list.tooltip[1]=="mir-browser.recipe-select-hint") end)
          changed(function() player.force.current_research=nil;player.force.research_queue={} end,
            function(f) assert(f.mir_library_detail_context.mir_library_context_current==nil) end)
          changed(function() player.locale="de" end)
          changed(function() player.force.index=2 end)
          changed(function() storage.mir_library.players[1].geometry={width=704,height=604} end)
          changed(function() player.force.recipes.gears.valid=false;gear.localised_description="Visible description" end,
            function(f) assert(f.mir_library_detail_description.caption=="Visible description") end)
          changed(function() gear.localised_description="Changed description" end,
            function(f) assert(f.mir_library_detail_description.caption=="Changed description") end)
        ''')

    def test_detail_retention_declines_unsupported_or_overbudget_inputs_and_repairs_missing_children(self):
        self.lua.execute('''
          boot()
          local detail={effects={},cost={count=100,time=30,ingredients={}}}
          require("presentation.library_model").detail=function() return detail end
          local root=library.open(player,{selected=gear.name})
          local outer=research_content(root).mir_library_detail
          local function facts() return outer.mir_library_research_facts end
          local function rebuilt()
            local previous=facts();library.open(player)
            assert(facts()~=previous and not previous.valid,"unsafe/incomplete presentation stamp was reused")
          end
          outer.tags={};rebuilt()
          local stable=facts();library.open(player);assert(facts()==stable)
          facts().mir_library_detail_heading.destroy();rebuilt()
          gear.localised_description=string.rep("x",65537);rebuilt();rebuilt()
          gear.localised_description=nil
          detail.cost.extra=function() end;rebuilt();rebuilt()
          detail.cost.extra={[2]="sparse"};rebuilt();rebuilt()
          detail.cost.extra=detail.cost;rebuilt();rebuilt()
          detail.cost.extra={};for index=1,4096 do detail.cost.extra[index]=index end;rebuilt();rebuilt()
          detail.cost.extra=0/0;rebuilt();rebuilt()
          detail.cost.extra=nil;rebuilt()
          stable=facts();library.open(player);assert(facts()==stable)
        ''')

    def test_authored_research_presentation_uses_compact_facts_and_independent_recipes(self):
        # 8a3b190d:research_browser.lua729-805: horizontal 48px heading,
        # no generic recipe paragraph, science/prerequisite icons, separate list.
        self.lua.execute('''
          boot()
          player.display_resolution,player.display_scale={width=1280,height=720},.75
          gear.localised_description="generic productivity paragraph must remain in its tooltip"
          player.open_factoriopedia_gui=function() end
          player.force.recipes={gears={valid=true,localised_name="Gears"}}
          player.force.technologies.automation={valid=true,localised_name="Automation"}
          prototypes={item={red={valid=true,localised_name="Red science"},green={valid=true,localised_name="Green science"}}}
          require("presentation.library_model").detail=function()
            return {effects={{type="change-recipe-productivity",recipe="gears",change=.1}},
              recipe_targets={"gears"},cost={count=100,time=30,ingredients={{name="red",amount=1},{name="green",amount=2}}},
              prerequisites={"automation"}}
          end
          local root=library.open(player,{selected=gear.name})
          local outer=research_content(root).mir_library_detail
          local facts=outer.mir_library_research_facts
          assert(facts and facts.type=="scroll-pane" and facts.vertical_scroll_policy=="auto")
          local heading=facts.mir_library_detail_heading
          assert(heading.direction=="horizontal" and heading.mir_library_detail_icon.style.maximal_width==48)
          assert(heading.mir_library_detail_title.caption==gear.localised_name)
          assert(facts.mir_library_detail_description==nil and facts.mir_library_detail_family==nil,
            "recipe benefits must not repeat their generic description and selected research name")
          assert(facts.mir_library_detail_context.mir_library_context_queue_guidance==nil)
          local divider=facts.mir_library_detail_benefits_divider
          assert(divider.type=="line" and divider.direction=="horizontal")
          assert(divider.style.top_margin==12 and divider.style.bottom_margin==4
            and facts.mir_library_detail_benefits.style.bottom_margin==4,
            "sections must retain the native dividers and common section spacing")
          local science=facts.mir_library_science_icons
          assert(science.type=="table" and science.column_count>=2)
          assert(science.mir_library_science_1.sprite=="item/red" and science.mir_library_science_2.sprite=="item/green")
          assert(facts.mir_library_prerequisite_icons.mir_library_prerequisite_1.sprite=="technology/automation")
          assert(outer.mir_library_recipe_list.parent==outer and facts.mir_library_recipe_list==nil)
          assert(outer.mir_library_recipe_list.style.maximal_height==36,
            "one affected recipe uses one row, as in the authored interface")
          -- The separate one-row recipe list has a one-line heading, not a
          -- second toolbar. On a modern client reclaim the spare 42 pixels.
          assert(facts.style.maximal_height+36+28==outer.style.maximal_height,
            "the current recipe list must not reserve an invisible 70px header")
          local order={}
          for i,child in ipairs(facts._children) do order[child.name]=i end
          assert(order.mir_library_detail_requirements < order.mir_library_detail_cost
            and order.mir_library_detail_cost < order.mir_library_science_icons
            and order.mir_library_science_icons < order.mir_library_detail_context
            and order.mir_library_detail_context < order.mir_library_detail_level,
            "cost and required packs must precede potentially lengthy queue/status facts")
          player.open_factoriopedia_gui=nil
          library.open(player,{selected=gear.name})
          facts=outer.mir_library_research_facts
          assert(outer.mir_library_recipe_hint and facts.style.maximal_height+36+70==outer.style.maximal_height,
            "older clients without recipe navigation still need room for their wrapped explanatory hint")
          local sizes=require("presentation.library_layout").split_sizes(480,300)
          assert(sizes.columns==2,"the original400px pane boundary must not stack an adequate split window")
          assert(gear.level==3 and gear.enabled==false and player.force.research_progress==.5)
        ''')

    def test_short_research_details_reclaim_science_space_without_changing_facts(self):
        self.lua.execute(r'''
          boot()
          player.display_resolution,player.display_scale={width=1280,height=720},.75
          player.open_factoriopedia_gui=function() end
          player.force.recipes={gears={valid=true,localised_name="Gears"}}
          prototypes={item={red={valid=true,localised_name="Red science"},green={valid=true,localised_name="Green science"}}}
          require("presentation.library_model").detail=function()
            return {effects={{type="change-recipe-productivity",recipe="gears",change=.1}},
              recipe_targets={"gears"},cost={count=8000,time=3600,ingredients={{name="red",amount=1},{name="green",amount=1}}},
              prerequisites={}}
          end
          local queue,progress,level=player.force.research_queue,player.force.research_progress,gear.level
          local root=library.open(player,{selected=gear.name})
          local function details()
            root=player.gui.screen.mir_research_browser
            local outer=research_content(root).mir_library_detail
            return outer,outer.mir_library_research_facts
          end
          local outer,facts=details()
          assert(outer.style.maximal_height>=400 and facts.mir_library_detail_heading.mir_library_detail_icon.style.maximal_width==48)
          assert(facts.mir_library_detail_benefits_divider and facts.mir_library_detail_requirements_divider.style.top_margin==12)
          local cost=facts.mir_library_detail_cost.caption
          library.on_gui_click({player_index=1,element=root.mir_library_title.mir_library_layout_smaller})
          outer,facts=details()
          assert(outer.style.maximal_height<400 and outer.style.maximal_height>=200)
          assert(facts.mir_library_detail_heading.mir_library_detail_icon.style.maximal_width==32,
            "short detail pane must not reserve the roomy title icon height")
          assert(facts.mir_library_detail_benefits_divider==nil and facts.mir_library_detail_benefits,
            "short details need no redundant divider below the title")
          assert(facts.mir_library_detail_requirements_divider.style.top_margin==4,
            "keep the requirements separator but reclaim the extra margin")
          assert(facts.mir_library_detail_cost.caption[2]==cost[2] and facts.mir_library_detail_cost.caption[3]==cost[3])
          assert(facts.mir_library_science_icons.mir_library_science_1.sprite=="item/red"
            and facts.mir_library_science_icons.mir_library_science_2.sprite=="item/green"
            and outer.mir_library_recipe_list.items[1][3]=="Gears")
          assert(player.force.research_queue==queue and player.force.research_progress==progress and gear.level==level)
          library.on_gui_click({player_index=1,element=root.mir_library_title.mir_library_layout_reset})
          outer,facts=details()
          assert(outer.style.maximal_height>=400 and facts.mir_library_detail_heading.mir_library_detail_icon.style.maximal_width==48
            and facts.mir_library_detail_benefits_divider and facts.mir_library_detail_requirements_divider.style.top_margin==12,
            "returning to a roomy viewport must restore the full heading and spacing")
        ''')

    def test_settings_enum_values_use_native_labels_without_changing_raw_settings(self):
        self.lua.execute(r'''
          boot()
          local science="mir-science-pack-ingredient-policy"
          local action="mir-automatic-productivity-action"
          local speed="mir-prototype-speed-cap"
          local profile="mir-settings-profile-import"
          local imported="MIRSET1:enum-display-profile"
          helpers={encode_string=function(value) return value end,
            decode_string=function(value) return value end,
            json_to_table=function(value)
              if value=="enum-display-profile" then return {schema=1,kind="mir-settings-profile",
                settings={[science]="space",[speed]="bonus-100000"}} end
            end}
          settings.startup[science]={value="all-official"}
          settings.startup[action]={value="apply"}
          settings.startup[speed]={value="engine-default"}
          settings.startup[profile]={value=imported}
          local function field(name)
            local root=library.open(player,{tab="settings",settings_scope="options",settings_search=name})
            local dynamic=root.mir_library_tabs.mir_library_settings_content.mir_library_settings_dynamic
            assert(#dynamic.mir_library_settings_list.items==1)
            return dynamic.mir_library_settings_detail.mir_library_settings_fields.mir_library_setting_1_value
          end
          local value=field(science)
          assert(value.caption[1]=="mir-browser.setting-with-default"
            and type(value.caption[2])=="table"
            and value.caption[2][1]=="string-mod-setting.mir-science-pack-ingredient-policy-space"
            and value.caption[3][1]=="string-mod-setting.mir-science-pack-ingredient-policy-configured",
            "effective and default enum labels must match native startup settings")
          assert(value.tooltip[2][1]=="string-mod-setting.mir-science-pack-ingredient-policy-all-official"
            and value.tooltip[3][1]=="string-mod-setting.mir-science-pack-ingredient-policy-configured"
            and value.tooltip[4][1]=="mir-browser.source-mirset1")
          value=field(action)
          assert(type(value.caption)=="table"
            and value.caption[1]=="string-mod-setting.mir-automatic-productivity-action-apply"
            and value.tooltip[2][1]==value.caption[1]
            and value.tooltip[3][1]==value.caption[1],"default enum must also use the native option label")
          value=field(speed)
          assert(value.caption[2]=="bonus-100000" and value.tooltip[2][1]=="string-mod-setting.mir-prototype-speed-cap-engine-default",
            "accepted historical profile value outside current startup options must remain raw")
          value=field(profile)
          assert(value.caption[2]==imported and value.tooltip[2]==imported,
            "free-form profile text must remain a raw string")
          assert(settings.startup[science].value=="all-official" and settings.startup[action].value=="apply"
            and settings.startup[profile].value==imported)
          assert(require("research.settings").effective_values(settings.startup,helpers)[science]=="space")
          assert(gear.level==3 and gear.enabled==false and player.force.research_progress==.5)
        ''')

    def test_admitted_settings_enum_values_have_locale_labels(self):
        keys = set(self.lua.execute(r'''
          local catalogue=require("research.settings")
          local keys={}
          for _,name in ipairs(catalogue.registered_names()) do
            local spec=catalogue.spec(name)
            if spec.type=="string-setting" and type(spec.allowed_values)=="table" then
              for _,value in ipairs(spec.allowed_values) do keys[#keys+1]=name.."-"..value end
            end
          end
          return keys
        ''').values())
        self.assertIn("mir-science-pack-ingredient-policy-configured", keys)
        self.assertIn("mir-automatic-productivity-action-apply", keys)
        for locale in sorted((ROOT / "source/locale").iterdir()):
            available = set()
            for path in locale.glob("*.cfg"):
                section = ""
                for line in path.read_text(encoding="utf-8-sig").splitlines():
                    if line.startswith("[") and line.endswith("]"):
                        section = line[1:-1]
                    elif section == "string-mod-setting" and "=" in line:
                        available.add(line.split("=", 1)[0])
            self.assertFalse(keys - available, (locale.name, sorted(keys - available)))

    def test_other_options_follow_native_startup_order_and_keep_hidden_legacy_settings_last(self):
        self.lua.execute(r'''
          boot()
          local root=library.open(player,{tab="settings",settings_scope="options"})
          local page=root.mir_library_tabs.mir_library_settings_content
          local list=page.mir_library_settings_dynamic.mir_library_settings_list
          local positions={}
          for i=1,#list.items do
            list.selected_index=i
            library.on_gui_selection_state_changed({player_index=1,element=list})
            local key=storage.mir_library.players[1].setting_selected
            assert(type(key)=="string" and not positions[key],"each displayed setting group has one identity")
            positions[key]=i
          end
          -- Independent authored order anchors from the native startup screen:
          -- main options precede compatibility, then profile/import and diagnostics.
          local expected={"ips-require-space-gate", "mir-science-pack-ingredient-policy",
            "mir-lab-incompatibility-policy", "mir-automatic-productivity-action",
            "mir-automatic-create-research", "mir-automatic-require-reviewed-data",
            "mir-adjust-vanilla-weapon-speed-techs", "mir-settings-profile-import",
            "mir-debug-generation-report", "mir-debug-recipe-matches"}
          for i,key in ipairs(expected) do
            assert(positions[key],"missing setting group "..key)
            if i>1 then assert(positions[expected[i-1]]<positions[key],"native startup order differs at "..key) end
          end
          assert(positions["mir-automatic-compiler-mode"]>positions["mir-debug-recipe-matches"],
            "hidden legacy compiler control must not interrupt visible startup groups")
          assert(positions["mir-compiler-profile"]>positions["mir-debug-recipe-matches"],
            "hidden legacy profile must remain inspectable without interrupting visible startup groups")
          root=library.open(player,{tab="settings",settings_scope="research"})
          list=root.mir_library_tabs.mir_library_settings_content.mir_library_settings_dynamic.mir_library_settings_list
          local research_positions={}
          for i,caption in ipairs(list.items) do
            if type(caption)=="table" then research_positions[caption[1]]=i end
          end
          local prefix="technology-name.more-infinite-research."
          assert(research_positions[prefix.."research_advanced_circuit"]<research_positions[prefix.."research_gears"]
            and research_positions[prefix.."research_gears"]<research_positions[prefix.."research_belts"],
            "research settings must follow authored Advanced circuit, Iron gear wheel, Transport belt order")
          assert(gear.level==3 and player.force.research_progress==.5,
            "settings list ordering must not mutate native research")
        ''')

    def test_settings_widen_list_then_stack_without_losing_the_selected_setting(self):
        self.lua.execute(r'''
          boot()
          player.display_resolution,player.display_scale={width=1280,height=720},.75
          local root=library.open(player,{tab="settings",settings_scope="options"})
          local function panes()
            root=player.gui.screen.mir_research_browser
            local page=root.mir_library_tabs.mir_library_settings_content
            local dynamic=page.mir_library_settings_dynamic
            return page,dynamic,dynamic.mir_library_settings_list,dynamic.mir_library_settings_detail
          end
          local page,dynamic,list,detail=panes()
          assert(dynamic.column_count==2 and math.abs(list.style.maximal_width-detail.style.maximal_width)<=1,
            "at the observed normal width Settings needs a wider list than the Research 40 percent split")
          list.selected_index=3
          library.on_gui_selection_state_changed({player_index=1,element=list})
          local selected=storage.mir_library.players[1].setting_selected
          assert(selected and selected~="ips-require-space-gate")
          local count=#list.items
          library.on_gui_click({player_index=1,element=root.mir_library_title.mir_library_layout_smaller})
          page,dynamic,list,detail=panes()
          assert(dynamic.column_count==1 and list.style.maximal_width==detail.style.maximal_width,
            "one native narrower action must give long setting titles the full pane width")
          assert(dynamic._children[1]==dynamic.mir_library_settings_count
            and dynamic._children[2]==list and dynamic._children[3]==dynamic.mir_library_settings_scope_label
            and dynamic._children[4]==detail,"stack each heading with its own content")
          assert(#list.items==count and storage.mir_library.players[1].setting_selected==selected
            and list.selected_index==3 and page.mir_library_settings_query.text=="")
          library.on_gui_click({player_index=1,element=root.mir_library_title.mir_library_layout_reset})
          page,dynamic,list,detail=panes()
          assert(dynamic.column_count==2 and list.selected_index==3
            and storage.mir_library.players[1].setting_selected==selected)
          local research=require("presentation.library_layout").split_sizes(741,360)
          assert(research.columns==2 and research.list_width<research.detail_width,
            "Settings-specific layout must not change Research geometry")
        ''')

    def test_settings_actions_and_stacked_details_fit_the_page_or_its_vertical_scroll(self):
        self.lua.execute('''
          for _,width in ipairs{480,528,592,832} do
            helpers={write_file=function() error("layout refresh must not write an export") end}
            boot()
            library.open(player,{tab="settings",settings_scope="research"})
            storage.mir_library.players[1].geometry={width=width,height=360}
            local root=library.open(player,{tab="settings"})
            local page=root.mir_library_tabs.mir_library_settings_content
            local toolbar=page.mir_library_settings_toolbar
            local columns=page.style.maximal_width<700 and 2 or 4
            assert(toolbar.type=="table" and toolbar.column_count==columns,
              "Settings actions must wrap before a narrow page clips the fourth export button")
            local names={"settings_research","settings_options","export_settings","export_compact"}
            for _,name in ipairs(names) do
              local button=toolbar["mir_library_"..name]
              assert(button and button.parent==toolbar and button.style.maximal_width>0)
              assert(columns*button.style.maximal_width+(columns-1)*8<=page.style.maximal_width-24,
                "every action must remain inside the page including scrollbar space")
            end
            local dynamic=page.mir_library_settings_dynamic
            local list,detail=dynamic.mir_library_settings_list,dynamic.mir_library_settings_detail
            if dynamic.column_count==1 then
              assert(dynamic.style.minimal_height>=list.style.minimal_height+detail.style.minimal_height+48,
                "the containing table must contain both stacked panes and their headers")
              assert(page.vertical_scroll_policy=="auto" and page.horizontal_scroll_policy=="never")
            end
            for _,label in ipairs{detail.mir_library_settings_title,
              detail.mir_library_settings_fields.mir_library_setting_1_name,detail.mir_library_settings_fields.mir_library_setting_1_value} do
              assert(label.style.single_line==false and label.style.maximal_width<=detail.style.maximal_width-16,
                "localized names and provenance must wrap within the details viewport")
            end
            local selected=storage.mir_library.players[1].setting_selected
            library.on_gui_click({player_index=1,element=toolbar.mir_library_settings_options})
            assert(storage.mir_library.players[1].settings_scope=="options")
            -- Crossing just the toolbar breakpoint must keep it first,
            -- rather than appending the recreated actions below the panes.
            storage.mir_library.players[1].geometry={width=width==832 and 704 or 832,height=360}
            root=library.open(player,{tab="settings"})
            page=root.mir_library_tabs.mir_library_settings_content
            local live={}
            for _,child in ipairs(page._children) do if child.valid then live[#live+1]=child end end
            assert(live[1]==page.mir_library_settings_search_label and live[2]==page.mir_library_settings_query
              and live[3]==page.mir_library_settings_toolbar)
            assert(storage.mir_library.players[1].settings_scope=="options")
            assert(gear.level==3 and gear.enabled==false and player.force.research_progress==.5)
          end
        ''')

    def test_long_imported_profile_is_bounded_in_settings_without_changing_exact_values(self):
        profile = {"schema": 1, "kind": "mir-settings-profile", "metadata": {"note": "ä" * 512},
                   "settings": {"ips-cost-base-research_gears": 777}}
        imported = json.dumps(profile, ensure_ascii=False, separators=(",", ":"))
        # Put the historical 117-byte preview boundary inside a UTF-8 pair.
        if imported.encode("utf-8")[116] != 0xC3:
            profile["metadata"]["note"] = "x" + profile["metadata"]["note"]
            imported = json.dumps(profile, ensure_ascii=False, separators=(",", ":"))
        self.lua.globals().imported_profile_json = imported
        self.lua.globals().parse_profile_json = lambda text: self.lua.table_from(json.loads(text), recursive=True)
        self.lua.globals().valid_preview_utf8 = lambda text: isinstance(text, str) and text.endswith("...")
        self.lua.execute('''
          boot()
          local imported=imported_profile_json
          helpers={encode_string=function(value) return value end,
            decode_string=function() error("raw JSON imports must not use the encoded string decoder") end,
            json_to_table=parse_profile_json}
          assert(require("research.settings_profile").decode(imported,helpers)
            .settings["ips-cost-base-research_gears"]==777,"profile fixture must be accepted before display")
          settings.startup["mir-settings-profile-import"]={value=imported}
          settings.startup["ips-cost-base-research_gears"]={value=4242}
          local root=library.open(player,{tab="settings",settings_scope="options",settings_search="mir-settings-profile-import"})
          local detail=root.mir_library_tabs.mir_library_settings_content
            .mir_library_settings_dynamic.mir_library_settings_detail
          local shown=detail.mir_library_settings_fields.mir_library_setting_1_value.caption[2]
          assert(type(shown)=="string" and #shown<=120 and shown:sub(-3)=="...",
            "opaque imported profiles must not flood the ordinary Settings view")
          assert(shown:sub(1,8)==imported:sub(1,8) and valid_preview_utf8(shown))
          local source=detail.mir_library_settings_fields.mir_library_setting_1_value.tooltip
          assert(type(source[2])=="string" and #source[2]<=120)
          assert(settings.startup["mir-settings-profile-import"].value==imported)
          assert(settings.startup["ips-cost-base-research_gears"].value==4242)
          assert(require("research.settings").effective_values(settings.startup,helpers)
            ["ips-cost-base-research_gears"]==777,"display shortening changed imported effective settings")
          assert(gear.level==3 and gear.enabled==false and player.force.research_progress==.5)
        ''')

    def test_availability_entries_use_one_vertical_wrapping_bounded_viewport(self):
        self.lua.execute('''
          for _,width in ipairs{1024,640,480} do
            boot()
            local rows={}
            for index=1,24 do
              rows[index]={family=index%2==1 and "research_agricultural_growth_speed" or "research_spoilage_preservation",
                reason="requires-space-age"}
            end
            require("presentation.availability").rows=function()return rows end
            library.open(player)
            storage.mir_library.players[1].geometry={width=width,height=480}
            local queue,current,progress=player.force.research_queue,player.force.current_research,player.force.research_progress
            local root=library.open(player,{tab="availability"})
            local body=research_content(root)
            local viewport=body.mir_library_availability_viewport
            assert(viewport and viewport.type=="scroll-pane" and viewport.parent==body,
              "Availability explanations must not become adjacent Research table columns")
            assert(#body.children==1 and viewport.horizontal_scroll_policy=="never" and viewport.vertical_scroll_policy=="auto")
            assert(viewport.style.minimal_width==body.style.maximal_width-16
              and viewport.style.maximal_width==body.style.maximal_width-16)
            assert(viewport.style.minimal_height==body.style.maximal_height
              and viewport.style.maximal_height==body.style.maximal_height)
            local entries=availability_entries(root)
            assert(entries.type=="flow" and entries.direction=="vertical" and entries.parent==viewport)
            assert(entries.style.vertical_spacing==12 and entries.style.maximal_height==nil,
              "a long explanation list must grow inside its bounded native scroll viewport")
            assert(entries.style.minimal_width==viewport.style.maximal_width-16
              and entries.style.maximal_width==viewport.style.maximal_width-16)
            assert(#entries.children==24 and entries.mir_library_availability_24.valid)
            for index,row in ipairs(rows) do
              local label=entries["mir_library_availability_"..index]
              assert(label.type=="label" and label.parent==entries and entries.children[index]==label)
              assert(label.style.single_line==false and label.style.minimal_width==entries.style.maximal_width
                and label.style.maximal_width==entries.style.maximal_width,
                "each complete explanation must wrap across the full usable list width")
              assert(label.caption[1]=="mir-browser.availability-entry"
                and label.caption[2][1]=="technology-name.more-infinite-research."..row.family
                and label.caption[3][1]=="mir-browser.availability-"..row.reason)
            end
            rows={};library.open(player,{tab="availability"})
            entries=availability_entries(root)
            assert(#entries.children==1 and entries.mir_library_availability_empty.caption[1]=="mir-browser.availability-empty")
            assert(entries.mir_library_availability_empty.style.single_line==false
              and entries.mir_library_availability_empty.style.maximal_width==entries.style.maximal_width)
            assert(player.force.research_queue==queue and player.force.current_research==current
              and player.force.research_progress==progress and gear.level==3 and gear.enabled==false)
          end
        ''')

    def test_availability_retains_native_viewport_until_the_displayed_rows_change(self):
        self.lua.execute("""
          boot()
          local family = "research_spoilage_preservation"
          require("presentation.availability").rows = function()
            local rows = {}
            for index = 1, 24 do
              rows[index] = {family=family, reason="requires-space-age"}
            end
            return rows
          end
          local root = library.open(player, {tab="availability", query="research"})
          local body = research_content(root)
          local viewport = body.mir_library_availability_viewport
          local label = availability_entries(root).mir_library_availability_24
          local tabs = root.mir_library_tabs
          local native_current, native_progress = player.force.current_research, player.force.research_progress
          library.open(player, {tab="queue"})
          library.open(player, {tab="research"})
          assert(viewport.valid and body.mir_library_availability_viewport == viewport and label.valid,
            "tab return discarded the native scroll pane for unchanged rows")

          library.on_native_state_changed({force=player.force})
          library.on_native_refresh_tick()
          assert(viewport.valid and body.mir_library_availability_viewport == viewport and label.valid,
            "a same-view refresh discarded the native scroll pane")
          assert(root.mir_library_tabs == tabs and research_filters(root).mir_library_query.text == "research")

          family = "research_agricultural_growth_speed"
          library.on_native_state_changed({force=player.force})
          library.on_native_refresh_tick()
          assert(not viewport.valid and not label.valid and #availability_entries(root).children == 24)
          assert(availability_entries(root).mir_library_availability_24.caption[2][1]
            == "technology-name.more-infinite-research.research_agricultural_growth_speed")
          assert(player.force.current_research == native_current and player.force.research_progress == native_progress)
        """)

    def test_returning_from_availability_removes_its_projection_before_research(self):
        self.lua.execute('''
          for _,width in ipairs{592,528} do
          for _,empty in ipairs{false,true} do
            boot()
            require("presentation.availability").rows=function()
              return empty and {} or {{family="research_gears",reason="requires-space-age"}}
            end
            library.open(player)
            storage.mir_library.players[1].geometry={width=width,height=480}
            local root=library.open(player,{tab="research",visibility=3})
            local body=research_content(root)
            local name=empty and "mir_library_availability_empty" or "mir_library_availability_1"
            local viewport=body.mir_library_availability_viewport
            local old=availability_entries(root)[name]
            assert(viewport and viewport.valid and old and old.valid)
            local visibility=research_filters(root)["mir_library_filter_grid"]["mir_library_visibility_field"]["mir_library_visibility"]
            visibility.selected_index=1
            library.on_gui_selection_state_changed({player_index=1,element=visibility})
            assert(not viewport.valid and body.mir_library_availability_viewport==nil and not old.valid and body[name]==nil,
              "Availability labels must not survive into the ordinary Research grid")
            assert(body.mir_library_list_pane.mir_library_results.valid and body.mir_library_detail.valid)
            -- Repair a retained body produced by the intermediate mixed-layout draft.
            local orphan=body.add{type="label",name=name,caption="old projection"}
            library.open(player)
            assert(not orphan.valid and body[name]==nil)
            assert(body.mir_library_list_pane.mir_library_results.valid and body.mir_library_detail.valid)
          end
          end
        ''')

    def test_explicit_resize_does_not_read_the_clicked_element_after_layout_rebuild(self):
        self.lua.execute('''
          boot()
          local root=library.open(player,{selected=gear.name,search="gear"})
          local view=storage.mir_library.players[1]
          view.geometry={width=592,height=480}
          root=library.open(player)
          root.location={x=31,y=17}
          library.on_gui_location_changed({player_index=1,element=root})
          assert(research_content(root).type=="table")
          for _,action in ipairs{"layout_smaller","layout_larger","layout_smaller","layout_reset"} do
            local old=root
            player.display_resolution={width=action=="layout_smaller" and 480 or 1280,height=720}
            local button=root.mir_library_title["mir_library_"..action]
            local name=button.name
            rawset(button,"name",nil)
            local meta=getmetatable(button)
            local original_index=meta.__index
            meta.__index=function(target,key)
              if key=="name" then
                local ancestor=target
                while ancestor do
                  assert(ancestor.valid,"LuaGuiElement API call when LuaGuiElement invalid")
                  ancestor=ancestor._parent
                end
                return name
              end
              return original_index(target,key)
            end
            library.on_gui_click({player_index=1,element=button})
            root=player.gui.screen.mir_research_browser
            view=storage.mir_library.players[1]
            assert(root and root.valid and root~=old and not old.valid,
              "crossing the split/stacked boundary must replace the obsolete layout safely")
            assert(research_filters(root).mir_library_query.text=="gear" and view.selected==gear.name)
          end
          assert(view.geometry==nil and view.location==nil)
          assert(root.force_auto_center_calls>=1)
          assert(gear.level==3 and gear.enabled==false and player.force.research_progress==.5)
        ''')

    def test_new_native_lists_start_with_final_items_without_a_readback(self):
        for tab, name in (
            ("research", "mir_library_results"),
            ("settings", "mir_library_settings_list"),
            ("queue", "mir_library_queue_list"),
        ):
            with self.subTest(tab=tab):
                self.lua.execute('''
                  local tab, name = ...
                  local make_container = gui_container
                  local created, reads, writes = 0, 0, 0
                  gui_container = function(parent)
                    local container = make_container(parent)
                    local add = container.add
                    container.add = function(spec)
                      local element = add(spec)
                      if spec.name ~= name then return element end
                      created = created + 1
                      local items = spec.items
                      assert(type(items) == "table" and #items > 0 and spec.selected_index == 1,
                        "create the native list with its actual items and selection")
                      rawset(element, "items", nil)
                      local meta = getmetatable(element)
                      local read, write = meta.__index, meta.__newindex
                      meta.__index = function(target, key)
                        if key == "items" then reads = reads + 1; return items end
                        return read(target, key)
                      end
                      meta.__newindex = function(target, key, value)
                        if key == "items" then writes = writes + 1; items = value; return end
                        write(target, key, value)
                      end
                      return element
                    end
                    return container
                  end
                  boot()
                  local root = library.open(player, {tab = tab, selected = gear.name})
                  gui_container = make_container
                  assert(root and created == 1 and reads == 0 and writes == 0,
                    "fresh native lists do not need an items read or write after creation")
                ''', tab, name)

    def test_research_refresh_retains_list_controls_without_repositioning_unchanged_items(self):
        self.lua.execute('''
          boot()
          gear.localised_name={"", "Gear ", 3, true}
          local model=require("presentation.library_model")
          local original=model.rows
          model.rows=function(...)
            local rows=original(...)
            rows[1].name=gear.name
            return rows
          end
          local root=library.open(player,{selected=gear.name})
          local body=research_content(root)
          local list,actions=body.mir_library_list_pane.mir_library_results,body.mir_library_list_pane.mir_library_actions
          local detail=body.mir_library_detail
          local scroll_calls=0
          list.scroll_to_item=function() scroll_calls=scroll_calls+1 end
          local converted={}
          local function native_caption(value)
            local kind=type(value)
            if kind=="number" or kind=="boolean" then
              converted[kind]=true
              return tostring(value)
            end
            if kind~="table" then return value end
            local caption={}
            for index,parameter in ipairs(value) do caption[index]=native_caption(parameter) end
            return caption
          end
          local items,writes=native_caption(list.items),0
          assert(converted.number and converted.boolean,"exercise textual numeric and boolean captions")
          rawset(list,"items",nil)
          local meta=getmetatable(list)
          local previous_index,previous_write=meta.__index,meta.__newindex
          meta.__index=function(target,key)
            if key=="items" then return items end
            return previous_index(target,key)
          end
          meta.__newindex=function(target,key,value)
            if key=="items" then writes=writes+1;items=native_caption(value) else previous_write(target,key,value) end
          end
          library.open(player)
          assert(body.mir_library_list_pane.mir_library_results==list and list.valid and body.mir_library_list_pane.mir_library_actions==actions,
            "ordinary refresh must retain the native list and its interaction context")
          assert(body.mir_library_detail==detail and detail.valid)
          library.open(player,{tab="queue"})
          library.open(player,{tab="research"})
          assert(research_content(root).mir_library_list_pane.mir_library_results==list and list.valid)
          assert(scroll_calls==0,"unchanged lists must not be programmatically scrolled again")
          assert(writes==0,"unchanged native items must not be reassigned")
          gear.localised_name[3]=4
          library.open(player)
          assert(writes==1 and list.items[1][3][3]=="4","changed numeric parameters must update the retained list")
          model.rows=function(...)
            local rows=original(...);rows[1].name="Updated display name";return rows
          end
          library.open(player)
          assert(body.mir_library_list_pane.mir_library_results==list and writes==2 and list.items[1][3]=="Updated display name",
            "changed display names must update the retained native list")
          assert(gear.level==3 and gear.enabled==false and player.force.research_progress==.5)
        ''')

    def test_filter_excluding_selection_selects_the_first_matching_subject(self):
        self.lua.execute('''
          boot()
          local root=library.open(player,{family="all",selected=foreign.name})
          local list=research_content(root).mir_library_list_pane.mir_library_results
          local query=research_filters(root).mir_library_query
          query.text="gear"
          library.on_gui_text_changed({player_index=1,element=query})
          local body=research_content(root)
          assert(#list.items==1 and list.selected_index==1
            and storage.mir_library.players[1].selected==gear.name,
            "an excluded old selection must not leave a nonempty result list without details")
          assert(body.mir_library_list_pane.mir_library_results==list and list.valid)
          assert(body.mir_library_detail.mir_library_research_facts.mir_library_detail_heading.mir_library_detail_title.caption==gear.localised_name)
          assert(gear.level==3 and foreign.level==1 and player.force.research_progress==.5)
        ''')

    def test_settings_refresh_retains_its_list_and_search_context(self):
        self.lua.execute('''
          boot()
          local root=library.open(player,{tab="settings",settings_search="research_gears"})
          local content=root.mir_library_tabs.mir_library_settings_content
          local dynamic=content.mir_library_settings_dynamic
          local list,detail=dynamic.mir_library_settings_list,dynamic.mir_library_settings_detail
          local query=content.mir_library_settings_query
          local scroll_calls=0
          list.scroll_to_item=function() scroll_calls=scroll_calls+1 end
          library.open(player,{tab="settings"})
          library.on_gui_selection_state_changed({player_index=1,element=list})
          assert(dynamic.mir_library_settings_list==list and list.valid,
            "Settings selection must retain the native list")
          assert(dynamic.mir_library_settings_detail==detail and detail.valid)
          assert(content.mir_library_settings_query==query and query.text=="research_gears")
          assert(scroll_calls==0,"unchanged Settings lists must not be scrolled on refresh")
          assert(gear.level==3 and gear.enabled==false and player.force.research_progress==.5)
        ''')

    def test_settings_use_authored_short_field_names_and_honest_compact_numbers(self):
        self.lua.execute('''
          boot()
          settings.startup["ips-cost-growth-research_gears"]={value=1.23456789}
          local root=library.open(player,{tab="settings",settings_scope="research",settings_search="research_gears"})
          local detail=root.mir_library_tabs.mir_library_settings_content
            .mir_library_settings_dynamic.mir_library_settings_detail
          local keys={"enable","cost-base","cost-linear-increment","cost-growth","max-level","research-time","effect-per-level-percent"}
          for index,key in ipairs(keys) do
            assert(detail.mir_library_settings_fields["mir_library_setting_"..index.."_name"].caption[1]=="mir-browser.setting-"..key,
              "the group already names the research; standard field names must stay short")
          end
          local growth=detail.mir_library_settings_fields.mir_library_setting_4_value
          assert(growth.caption[1]=="mir-browser.setting-with-default" and growth.caption[2]=="≈ 1.23457","rounded display must be compact and visibly approximate")
          assert(growth.tooltip[2]=="≈ 1.23457" and growth.tooltip[4][1]=="mir-browser.source-direct")
          assert(detail.mir_library_settings_fields.mir_library_setting_5_value.caption[1]=="mir-browser.setting-unlimited")
          assert(settings.startup["ips-cost-growth-research_gears"].value==1.23456789,
            "presentation must not round configuration or profile values")
          assert(gear.level==3 and gear.enabled==false and player.force.research_progress==.5)
        ''')

    def test_effect_field_labels_keep_the_original_percentage_and_native_units(self):
        # Published4.7.3 direct-effects.lua plus descriptor.lua give exactly
        # these four native-unit stream contracts; productivity uses percent.
        # Its renderer keeps native-continuation labels generic.
        self.lua.execute('''
          boot()
          local catalog=require("research.settings")
          local native_units={research_inventory_capacity=true,research_character_reach=true,
            research_cargo_bay_unloading_distance=true,research_cargo_landing_pad_count=true}
          local checked,continuations,native=0,0,0
          library.open(player,{tab="settings",settings_scope="research",settings_search=""})
          for _,name in ipairs(catalog.registered_names()) do
            local spec=catalog.spec(name)
            if spec.key=="effect_percent" and spec.stream then
              local stream=spec.stream
              local percent=not stream.native_continuation and not native_units[stream.key]
              if not stream.native_continuation then
                assert((spec.type=="int-setting")== (native_units[stream.key]==true),
                  "the compact caption needs review when an authored unit changes: "..stream.key)
              end
              storage.mir_library.players[1].setting_selected=stream.key
              local root=library.open(player,{tab="settings"})
              local content=root.mir_library_tabs.mir_library_settings_content
              assert(storage.mir_library.players[1].setting_selected==stream.key)
              local field=content.mir_library_settings_dynamic.mir_library_settings_detail
                .mir_library_settings_fields.mir_library_setting_7_name
              assert(field.caption[1]=="mir-browser.setting-effect-per-level"..(percent and "-percent" or ""),
                "the seventh field repeats its title or misstates its units: "..stream.key)
              checked=checked+1
              if stream.native_continuation then continuations=continuations+1 end
              if native_units[stream.key] then native=native+1 end
            end
          end
          assert(checked>70 and continuations>0 and native==4)
          assert(gear.level==3 and gear.enabled==false and player.force.research_progress==.5)
        ''')

    def test_research_details_present_localized_benefits_before_requirements(self):
        self.lua.execute('''
          boot()
          player.display_resolution,player.display_scale={width=1280,height=720},.75
          gear.localised_description={"technology-description.research-speed"}
          local scripted={"modifier-description.more-infinite-research.agricultural_growth_speed","10"}
          local model=require("presentation.library_model")
          model.detail=function()
            return {effects_complete=true,effects={
              {type="laboratory-speed",modifier=.6},
              {type="worker-robot-storage",modifier=1},
              {type="nothing",effect_description=scripted},
              {type="change-recipe-productivity",recipe="gears",change=.1},
              {type="change-recipe-productivity",recipe="iron",change=.1}},
              cost={count=100,time=30,ingredients={{name="automation-science-pack",amount=1}}}}
          end
          local root=library.open(player,{selected=gear.name})
          local detail=research_content(root).mir_library_detail
          local position={}
          for index,child in ipairs(detail.mir_library_research_facts._children) do position[child.name]=index end
          assert(detail.mir_library_research_facts.mir_library_detail_benefits and detail.mir_library_research_facts.mir_library_detail_requirements,
            "Benefit and Research requirements must be clear sections")
          assert(position.mir_library_detail_benefits < position.mir_library_effect_1
            and position.mir_library_effect_1 < position.mir_library_detail_requirements
            and position.mir_library_detail_requirements < position.mir_library_detail_cost,
            "show what research improves before its requirements")
          assert(detail.mir_library_research_facts.mir_library_detail_description.caption==gear.localised_description)
          assert(detail.mir_library_research_facts.mir_library_detail_heading.mir_library_detail_icon.style.minimal_width==48
            and detail.mir_library_research_facts.mir_library_detail_heading.mir_library_detail_icon.style.minimal_height==48)
          assert(detail.mir_library_research_facts.mir_library_detail_heading.mir_library_detail_icon.resize_to_sprite==false
            and detail.mir_library_research_facts.mir_library_detail_heading.mir_library_detail_icon.style.stretch_image_to_widget_size==true,
            "the actual sprite must fit the box, not overlap the adjacent facts at native size")
          local speed=detail.mir_library_research_facts.mir_library_effect_1.caption
          assert(speed[2][1]=="gui-bonus.laboratory-speed" and speed[4]=="+60%")
          assert(detail.mir_library_research_facts.mir_library_effect_2.caption[4]=="+1")
          assert(detail.mir_library_research_facts.mir_library_effect_3.caption==scripted)
          assert(detail.mir_library_research_facts.mir_library_effect_4.caption[1]=="mir-browser.productivity-increment"
            and detail.mir_library_research_facts.mir_library_effect_5==nil,"identical per-recipe gains repeat the same fact")
          assert(gear.level==3 and gear.enabled==false and player.force.research_progress==.5)
        ''')

    def test_unsupported_effects_link_to_native_facts_without_raw_type_or_invented_numbers(self):
        self.lua.execute('''
          boot()
          local model=require("presentation.library_model")
          model.detail=function() return {effects={{type="future-foreign-effect",modifier=12345}}} end
          local root=library.open(player,{selected=gear.name})
          local detail=research_content(root).mir_library_detail
          assert(detail.mir_library_research_facts.mir_library_effect_1==nil)
          assert(detail.mir_library_research_facts.mir_library_other_effects.caption[1]=="mir-browser.effect-native-details")
          assert(research_content(root).mir_library_list_pane.mir_library_actions.mir_library_open_native.enabled)
          assert(gear.level==3 and gear.enabled==false)
        ''')

    def test_discovery_queue_uses_anonymous_labels_without_changing_native_entries(self):
        self.lua.execute('''
          boot()
          script={active_mods={base="2.1.23",discovery_tree="1.0.12"}}
          package.preload["presentation.library_model"]=nil
          package.loaded["presentation.library_model"],package.loaded["runtime.library"]=nil,nil
          library=require("runtime.library")
          local root=library.open(player,{tab="queue"})
          local list=root["mir_library_tabs"]["mir_library_queue_content"]["mir_library_queue_list"]
          assert(list.items[1][3][1]=="mir-browser.undiscovered-research")
          assert(player.force.research_queue[1]==gear and player.force.current_research==gear
            and player.force.research_progress==.5 and gear.enabled==false)
          gear.enabled=true -- fresh upstream discovery observation
          library.open(player,{tab="queue"})
          list=root["mir_library_tabs"]["mir_library_queue_content"]["mir_library_queue_list"]
          assert(list.items[1][3]==gear.localised_name)
        ''')

    def test_visible_pages_observe_only_the_force_data_they_use(self):
        self.lua.execute('''
          boot()
          script = {active_mods={base="2.1.23", discovery_tree="1.0.12"}}
          package.preload["presentation.library_model"] = nil
          package.loaded["presentation.library_model"], package.loaded["runtime.library"] = nil, nil
          library = require("runtime.library")
          local cap_reads, discovery_reads, revealed = 0, 0, false
          library.set_cap_provider(function(force)
            assert(force == player.force)
            cap_reads = cap_reads + 1
            return {[gear.name]=2}
          end)
          library.set_discovery_visibility_provider(function(force)
            assert(force == player.force)
            discovery_reads = discovery_reads + 1
            return {[gear.name]=revealed}
          end)

          gear.research_unit_count = 400
          local settings_root = library.open(player, {tab="settings", settings_search="research_gears"})
          local pane = settings_root.mir_library_tabs.mir_library_settings_content.mir_library_settings_dynamic.mir_library_settings_detail
          assert(pane.mir_library_settings_unavailable and not pane.mir_library_settings_price)
          assert(cap_reads == 0 and discovery_reads == 1, "Selected price needs only its discovery observation")
          discovery_reads = 0
          assert(library.open(player, {tab="settings", settings_scope="options"}))
          for _, tab in ipairs{"help", "availability"} do
            assert(library.open(player, {tab=tab, settings_search="gear"}))
            assert(cap_reads == 0 and discovery_reads == 0, tab .. " read unrelated force data")
          end

          local queue = player.force.research_queue
          local root = library.open(player, {tab="queue"})
          local content = root.mir_library_tabs.mir_library_queue_content
          local list = content.mir_library_queue_list
          assert(list.items[1][3][1] == "mir-browser.undiscovered-research")
          assert(cap_reads == 0 and discovery_reads == 1, "Queue repeated or widened the discovery read")
          revealed = true
          library.open(player, {tab="queue"})
          assert(list.items[1][3] == gear.localised_name and cap_reads == 0 and discovery_reads == 2)

          player.force.research_queue = nil
          library.open(player, {tab="queue"})
          assert(content.mir_library_queue_unavailable.visible and not content.mir_library_queue_empty.visible)
          player.force.research_queue = {}
          library.open(player, {tab="queue"})
          assert(content.mir_library_queue_empty.visible and not content.mir_library_queue_unavailable.visible)
          assert(cap_reads == 0 and discovery_reads == 2, "Queue observed discovery without any displayable entries")

          player.force.research_queue = queue
          library.open(player, {tab="research", visibility=1, selected=gear.name})
          local cap = research_content(root).mir_library_detail.mir_library_research_facts.mir_library_detail_cap
          assert(cap.caption[1] == "mir-browser.cap-finite" and cap.caption[2] == 2)
          assert(cap_reads == 1 and discovery_reads == 3, "Research lost its single force observation")
          assert(player.force.research_queue == queue and player.force.current_research == gear
            and player.force.research_progress == .5 and gear.enabled == false)
        ''')

    def test_settings_explain_a_foreign_continuation_without_claiming_its_controls(self):
        self.lua.execute('''
          boot()
          local runtime_catalogue=require("runtime.catalogue")
          runtime_catalogue.externally_supplied_continuation=function(id) return id=="braking-force-8" end
          local root=library.open(player,{tab="settings",settings_scope="research",settings_search="braking-force"})
          local detail=root["mir_library_tabs"]["mir_library_settings_content"]
            ["mir_library_settings_dynamic"]["mir_library_settings_detail"]
          assert(detail["mir_library_settings_external"].caption[1]=="mir-browser.settings-external-owner")
          assert(detail["mir_library_settings_external"].style.single_line==false)
        ''')

    def setUp(self):
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        self.lua.globals().player_root = (ROOT / "source").as_posix()
        self.lua.execute(MINIMAL_NATIVE_FACTS)
        self.lua.execute(r'''
          package.path = player_root .. "/?.lua;" .. player_root .. "/?/init.lua"
          package.cpath = ""

          package.preload["research.catalogue"] = function()
            return {
              gear_id = function() return "recipe-prod-research_gears-1" end,
              internal_credit_ids = function() return library_private_credit_ids or {} end,
              prepare = function() end,
              inactive_plates = function() return {} end,
              declared = function()
                return library_declarations or {
                  {id = "recipe-prod-research_gears-1", name = "Iron gear wheel productivity",
                    family = "mir", cap = 2, cap_setting = "ips-max-level-research_gears",
                    finite = false, max_level = "infinite"}
                }
              end
            }
          end

          local native_model = require("presentation.library_model")
          local observe_native_queue = native_model.observe_queue
          package.loaded["presentation.library_model"] = nil
          package.preload["presentation.library_model"] = function()
            local function copy(row, technology, queued_count, queue_index, current, display_name)
              local result = {
                id = row.id, name = display_name or row.name, family = row.family, finite = row.finite,
                max_level = row.max_level, cap = row.cap, cap_setting = row.cap_setting,
                cap_state = row.cap and "finite" or "unlimited",
                current_level = technology and technology.level or 1,
                researched = technology and technology.researched or false,
                enabled = technology and technology.enabled or false,
                visible = technology and technology.visible_when_disabled or false,
                queued_count = queued_count, queue_index = queue_index, current = current,
                prerequisites = {}
              }
              if current or queued_count > 0 then result.status = "queued"
              elseif result.enabled then result.status = "ready"
              else result.status = "locked" end
              return result
            end
            local function queue_facts(force, id)
              local count, first = 0, nil
              for index, queued in ipairs(force.research_queue or {}) do
                local name = type(queued) == "table" and queued.name or queued
                if name == id then
                  count = count + 1
                  if first == nil then first = index end
                end
              end
              local current = force.current_research
              local current_name = type(current) == "table" and current.name or current
              return count, first, current_name == id
            end
            return {
              observe_queue = observe_native_queue,
              setting_research = native_model.setting_research,
              prepare_declarations = function(rows) return {rows = rows} end,
              normalize = function(view)
                local mode = type(view.mode) == "number" and view.mode or 1
                if mode < 1 or mode > 3 or mode ~= math.floor(mode) then mode = 1 end
                local status = type(view.status) == "number" and view.status or 1
                if status < 1 or status > 4 or status ~= math.floor(status) then status = 1 end
                local page = type(view.page) == "number" and view.page or 1
                if page < 1 or page > 30000 or page ~= math.floor(page) then page = 1 end
                local sort = view.sort
                if sort ~= "progression" and sort ~= "native" and sort ~= "name-asc" and sort ~= "name-desc" then
                  sort = "progression"
                end
                local stable_sort = view.stable_sort
                if stable_sort ~= "progression" and stable_sort ~= "native" then stable_sort = "progression" end
                local visibility = type(view.visibility) == "number" and view.visibility or 1
                if visibility < 1 or visibility > 3 or visibility ~= math.floor(visibility) then visibility = 1 end
                local hidden = {}
                if type(view.hidden) == "table" then
                  for id, hidden_value in pairs(view.hidden) do
                    if hidden_value == true and type(id) == "string" then hidden[id] = true end
                  end
                end
                return {
                  query = type(view.search) == "string" and view.search or (type(view.query) == "string" and view.query or ""),
                  family = view.family == "mir" and "mir" or "all",
                  mode = mode,
                  status = status,
                  page = page,
                  sort = sort,
                  stable_sort = stable_sort,
                  visibility = visibility,
                  hidden = hidden,
                  selected = type(view.selected) == "string" and view.selected or nil
                }
              end,
              search_text = function(value)
                if type(value) ~= "string" then return nil end
                value = value:gsub("[A-Z]", function(letter) return string.char(string.byte(letter) + 32) end)
                return (value:gsub("\195\159", "ss"))
              end,
              rows = function(force, rows, view, translations)
                assert(type(translations) == "table")
                local output = {}
                for _, row in ipairs(rows) do
                  local technology = force.technologies[row.id]
                  local display_name = translations[row.id] or row.name
                  local name = string.lower(display_name)
                  local query = string.lower(view.query or view.search or "")
                  local queued_count, queue_index, current = queue_facts(force, row.id)
                  local copied = copy(row, technology, queued_count, queue_index, current, display_name)
                  if (view.family == "all" or row.family == view.family)
                    and (query == "" or string.find(name, query, 1, true))
                    and (view.status == 1
                      or (view.status == 2 and copied.status == "ready")
                      or (view.status == 3 and copied.status == "locked")
                      or (view.status == 4 and copied.status == "queued")) then
                    output[#output + 1] = copied
                  end
                end
                return output
              end,
              detail = function(force, rows, view, translations)
                for _, row in ipairs(rows) do
                  if row.id == view.selected then
                    local technology = force.technologies[row.id]
                    local effects, recipe_targets = {}, {}
                    for _, effect in ipairs(technology.prototype.effects or {}) do
                      effects[#effects + 1] = effect
                      if (effect.type == "unlock-recipe" or effect.type == "change-recipe-productivity")
                          and type(effect.recipe) == "string" then
                        recipe_targets[#recipe_targets + 1] = effect.recipe
                      end
                    end
                    return {cost = {count = 8000, time = 60,
                        ingredients = technology.research_unit_ingredients or {}},
                      prerequisites = {}, effects = effects, recipe_targets = recipe_targets}
                  end
                end
                return nil
              end
            }
          end

          function gui_style(style_name)
            local values = {}
            local function assert_int32(key, value)
              assert(type(value) == "number" and value == math.floor(value)
                and value >= -2147483648 and value <= 2147483647,
                "LuaStyle." .. key .. " requires an int32")
            end
            return setmetatable({}, {
              __index = function(_, key)
                if key=="name" then return style_name or "default" end
                if key=="width" or key=="height" then error("LuaStyle." .. key .. " is write only") end
                return values[key]
              end,
              __newindex = function(_, key, value)
                if key=="name" then error("LuaStyle.name is read only on2.0.77; assign LuaGuiElement.style") end
                if key == "width" then
                  assert_int32(key, value)
                  -- LuaStyle.width writes both bounds. Keep this host double
                  -- aligned with the native F200/F210 GUI contract.
                  values.minimal_width, values.maximal_width = value, value
                elseif key == "height" then
                  assert_int32(key, value)
                  values.minimal_height, values.maximal_height = value, value
                elseif key == "minimal_width" or key == "maximal_width"
                    or key == "minimal_height" or key == "maximal_height" then
                  assert_int32(key, value)
                  values[key] = value
                else
                  values[key] = value
                end
              end
            })
          end

          function copy_gui_tags(value)
            if type(value)~="table" then return value end
            local result={}
            for key,child in pairs(value) do result[key]=copy_gui_tags(child) end
            return result
          end

          function gui_container(parent)
            local value = {valid = true, parent = parent, _parent = parent, _children = {}, style = gui_style()}
            value.auto_center = true
            value.force_auto_center = function()
              assert(value.auto_center == true, "native force_auto_center requires an auto-centering frame")
              value.force_auto_center_calls = (value.force_auto_center_calls or 0) + 1
            end
            value.add = function(spec)
              if spec.type == "text-box" then
                assert(spec.read_only == nil and spec.word_wrap == nil,
                  "native text-box add accepts text/icon_selector; set read_only/word_wrap after creation")
              end
              if spec.type == "tabbed-pane" and spec.name == "mir_library_tabs" then
                assert(spec.selected_tab_index == nil, "MIR must select a tab only after add_tab entries exist")
              end
              local element = gui_container(value)
              for key, field in pairs(spec) do
                if key == "style" then element.style_name = field else element[key] = field end
              end
              local read_only_column_count = element.column_count
              local native_tags = copy_gui_tags(element.tags or {})
              local native_style = gui_style(element.style_name)
              rawset(element, "column_count", nil)
              rawset(element, "tags", nil)
              rawset(element, "style", nil)
              setmetatable(element, {
                __index = function(_, key)
                  if key == "column_count" then return read_only_column_count end
                  if key == "style" then return native_style end
                  if key == "children" then
                    local children={}
                    for _,child in ipairs(element._children) do if child.valid then children[#children+1]=child end end
                    return children
                  end
                  if key == "tags" then return copy_gui_tags(native_tags) end
                end,
                __newindex = function(target, key, field)
                  if key == "column_count" then error("LuaGuiElement.column_count is read only") end
                  if key == "style" then
                    assert(type(field)=="string","LuaGuiElement.style writes require a prototype name")
                    native_style=gui_style(field);rawset(target,"style_name",field);return
                  end
                  if key == "tags" then native_tags=copy_gui_tags(field);return end
                  rawset(target, key, field)
                end
              })
              table.insert(value._children, spec.index or #value._children + 1, element)
              if element.name then value[element.name] = element end
              element.destroy = function()
                if not element.valid then return end
                local name = element.name
                element.clear()
                element.valid = false
                if name then element._parent[name] = nil end
              end
              element.clear = function()
                for _, child in ipairs(element._children) do
                  child.destroy()
                end
                element._children = {}
              end
              element.scroll_to_item = function(index, mode)
                element.scrolled_to = {index = index, mode = mode}
              end
              element.scroll_to_element = function(target)
                assert(element.type == "scroll-pane" and target.valid)
                local ancestor = target.parent
                while ancestor and ancestor ~= element do ancestor = ancestor.parent end
                assert(ancestor == element, "scroll target must belong to this page")
                element.scrolled_to_element = target
                element.scroll_to_element_calls = (element.scroll_to_element_calls or 0) + 1
              end
              element.add_tab = function(tab, content)
                element._tabs = element._tabs or {}
                element._tabs[#element._tabs + 1] = {tab = tab, content = content}
              end
              return element
            end
            return value
          end

          function debug_tools(page)
            return page.mir_library_help_panes.mir_library_help_tools
          end
          function debug_report(page)
            return page.mir_library_help_panes.mir_library_report_panel
          end

          function research_page(root)
            local tabs = root and root["mir_library_tabs"]
            return tabs and tabs["mir_library_research_page"] or nil
          end
          function research_filters(root)
            local page = research_page(root)
            return page and page["mir_library_filters"] or nil
          end
          function research_content(root)
            local page = research_page(root)
            return page and page["mir_library_research_content"] or (root and root["mir_library_content"])
          end
          function availability_entries(root)
            return research_content(root).mir_library_availability_viewport.mir_library_availability_entries
          end

          function boot()
            storage = {}
            settings = {startup = {}}
            library_declarations = nil
            library_private_credit_ids = library_private_credit_ids or {}
            screen = gui_container(nil)
            gear = {valid = true, name = "recipe-prod-research_gears-1", level = 3,
              researched = true, enabled = false, visible_when_disabled = true,
              localised_name = "Iron gear wheel productivity",
              prototype = {max_level = 4294967295}}
            foreign = {valid = true, name = "foreign-research", level = 1,
              researched = false, enabled = true, visible_when_disabled = false,
              localised_name = "Foreign research", prototype = {max_level = 3}}
            player = {valid = true, index = 1, locale = "en", connected = true, gui = {screen = screen},
              display_resolution = {width = 1280, height = 720}, display_scale = 1,
              force = {
                index = 1, technologies = {[gear.name] = gear, [foreign.name] = foreign},
                research_queue = {gear}, current_research = gear, research_progress = .5,
                add_research = function() error("Library must not add native research") end,
                cancel_current_research = function() error("Library must not cancel native research") end
              }}
            player.set_shortcut_toggled = function(name, value)
              player.shortcut_name, player.shortcut_toggled = name, value
            end
            player.open_technology_gui = function(technology)
              player.opened_technology = technology
            end
            player.translation_requests, player.next_translation_id = {}, 0
            player.request_translation = function(localised)
              player.next_translation_id = player.next_translation_id + 1
              local request = {id = player.next_translation_id, localised = localised}
              player.translation_requests[#player.translation_requests + 1] = request
              return request.id
            end
            game = {tick = 0, get_player = function(index) return index == 1 and player or nil end}
            package.loaded["runtime.library"] = nil
            library = require("runtime.library")
          end

          function route_native_events(reload_library, caps_active, extra_events)
            native_handlers, native_ticks = {events={}}, {}
            native_cap_completions = 0
            native_policy_reset_force = nil
            caps_active = caps_active == true
            package.loaded["runtime.lifecycle"] = nil
            package.preload["runtime.lifecycle"] = function()
              return {caps_active=function() return caps_active end,cap_limits=function() return {} end,
                preflight=function()return {}end,
                on_init=function() end,on_configuration_changed=function() end,on_load=function() end,
                on_research_finished=function() native_cap_completions=native_cap_completions+1 end,
                on_technology_effects_reset=function(event) native_policy_reset_force=event.force end,
                on_force_created=function() end,on_force_reset=function() end,on_forces_merged=function() end}
            end
            script = {active_mods={base="2.1.23"},
              on_event=function(id,callback) native_handlers.events[id]=callback end,
              on_nth_tick=function(interval,callback) native_ticks[interval]=callback end,
              on_init=function(callback) native_handlers.init=callback end,
              on_load=function(callback) native_handlers.load=callback end,
              on_configuration_changed=function(callback) native_handlers.configuration=callback end}
            defines = {events={on_research_finished=1,on_gui_closed=2,on_research_started=3,
              on_research_cancelled=4,on_research_reversed=5,on_research_queued=6,on_research_moved=7,
              on_technology_effects_reset=8,on_force_reset=9,on_forces_merged=10,
              on_player_left_game=11,on_player_joined_game=12,on_player_changed_force=13}}
            for name,id in pairs(extra_events or {}) do defines.events[name]=id end
            remote = {interfaces={},add_interface=function(name,methods) remote.interfaces[name]=methods end}
            commands = {add_command=function() end}
            if reload_library then
              package.loaded["runtime.library"] = nil
              library = require("runtime.library")
            end
            package.loaded["runtime.bootstrap"] = nil
            require("runtime.bootstrap").register()
          end

          function boot_native_events()
            boot()
            library_private_credit_ids["mir-worker-storage-preservation-4"] = true
            install_worker_recovery_facts({player.force})
            gear.force, foreign.force = player.force, player.force
            route_native_events(false)
          end

          function open_routed(options)
            assert(remote.interfaces["more-infinite-research-browser"].open(1,options) == true)
            return player.gui.screen["mir_research_browser"]
          end

          function queued_rows()
            return #research_content(player.gui.screen["mir_research_browser"])["mir_library_list_pane"]["mir_library_results"].items
          end
        ''')

    def test_native_research_events_refresh_once_after_engine_state_settles_and_unsubscribe_on_close(self):
        self.lua.execute(r'''
          boot_native_events()
          assert(native_handlers.events[1] == nil and native_ticks[1] == nil)
          local model = require("presentation.library_model")
          local original_rows, row_calls = model.rows, 0
          model.rows = function(...)
            row_calls = row_calls + 1
            return original_rows(...)
          end
          local root = open_routed({status=4,selected=gear.name})
          assert(queued_rows() == 1)
          local initial_rows = row_calls
          assert(type(native_handlers.events[1]) == "function", "open Library did not subscribe to native research")
          local query = research_filters(root)["mir_library_query"]
          local subscription_needs, subscription_reads = library.native_subscription_needs, 0
          library.native_subscription_needs = function()
            subscription_reads = subscription_reads + 1
            return subscription_needs()
          end
          -- The callback can precede the final native queue transition.
          native_handlers.events[1]({research=gear})
          native_handlers.events[3]({research=gear})
          native_handlers.events[7]({force={index=2}})
          assert(subscription_reads == 0, "native events re-read view subscriptions after visiting open views")
          assert(queued_rows() == 1 and type(native_ticks[1]) == "function")
          assert(row_calls == initial_rows,
            "research-event bursts must defer catalogue work until the coalesced refresh tick")
          gear.level = 4
          player.force.research_queue, player.force.current_research, player.force.research_progress = {},nil,0
          local queue = player.force.research_queue
          native_ticks[1]({tick=1})
          assert(queued_rows() == 0 and native_ticks[1] == nil)
          assert(row_calls == initial_rows + 1,
            "one coalesced research-event burst must rebuild the catalogue only once")
          assert(player.gui.screen["mir_research_browser"] == root
            and research_filters(root)["mir_library_query"] == query and query.valid)
          assert(player.force.research_queue == queue and player.force.current_research == nil
            and player.force.research_progress == 0 and gear.level == 4)
          native_handlers.events[2]({player_index=1,element=root})
          for _, id in ipairs({1,3,4,5,6,7}) do assert(native_handlers.events[id] == nil) end
          assert(native_ticks[1] == nil and not library.native_subscription_needs()
            and row_calls == initial_rows + 1,
            "closing a settled view must leave no recurring catalogue work")
        ''')

    def test_pending_native_view_refresh_reconstructs_after_cold_load_without_game_or_save_writes(self):
        self.lua.execute(r'''
          boot_native_events()
          open_routed({status=4})
          native_handlers.events[6]({research=gear})
          player.force.research_queue, player.force.current_research, player.force.research_progress = {},nil,0
          local saved, view, available_game = storage, storage.mir_library.players[1], game
          assert(view.open and view.refresh_pending)
          game = nil
          route_native_events(true)
          native_handlers.load()
          assert(storage == saved and storage.mir_library.players[1] == view and view.open and view.refresh_pending)
          assert(type(native_handlers.events[1]) == "function" and type(native_ticks[1]) == "function")
          game = available_game
          native_ticks[1]({tick=1})
          assert(queued_rows() == 0 and native_ticks[1] == nil)
        ''')

    def test_native_events_refresh_the_actual_library_model_and_selected_detail(self):
        self.lua.execute(r'''
          -- Exercise the production query model as well as the actual GUI and
          -- bootstrap; the other controls isolate their GUI boundary with a
          -- small model double.
          package.preload["presentation.library_model"] = nil
          package.loaded["presentation.library_model"] = nil
          boot_native_events()
          local root = open_routed({status=4,selected=gear.name})
          assert(queued_rows() == 1)
          native_handlers.events[1]({research=gear})
          gear.level, gear.researched, gear.enabled = 4,false,true
          player.force.research_queue, player.force.current_research, player.force.research_progress = {},nil,0
          local queue = player.force.research_queue
          native_ticks[1]({tick=1})
          assert(queued_rows() == 0 and native_ticks[1] == nil)
          assert(open_routed({status=1,selected=gear.name}) == root)
          local detail = research_content(root)["mir_library_detail"]
          assert(detail.mir_library_research_facts["mir_library_detail_level"].caption[2] == 4)
          native_handlers.events[5]({research=gear})
          gear.level = 3
          native_ticks[1]({tick=2})
          assert(research_content(root)["mir_library_detail"].mir_library_research_facts["mir_library_detail_level"].caption[2] == 3)
          assert(player.force.research_queue == queue and player.force.current_research == nil
            and player.force.research_progress == 0 and gear.level == 3 and not gear.researched)
        ''')

    def test_closing_a_view_retains_independent_cap_research_callbacks(self):
        self.lua.execute(r'''
          boot_native_events()
          route_native_events(false,true)
          local root = open_routed()
          native_handlers.events[2]({player_index=1,element=root})
          assert(type(native_handlers.events[1]) == "function" and type(native_handlers.events[3]) == "function")
          assert(native_handlers.events[6] == nil and native_handlers.events[7] == nil and native_ticks[1] == nil)
          native_handlers.events[1]({research=gear})
          assert(native_cap_completions == 1 and native_ticks[1] == nil)
        ''')

    def test_queue_reversal_effect_reset_and_force_boundaries_route_live_native_views(self):
        self.lua.execute(r'''
          for _, id in ipairs({4,5,6,7,8,9,10}) do
            boot_native_events()
            open_routed({status=4})
            player.force.research_queue, player.force.current_research, player.force.research_progress = {},nil,0
            native_handlers.events[id]({research=gear,force=player.force,destination=player.force,source_index=2})
            if id == 8 then
              assert(native_policy_reset_force == player.force,
                "open-view effects reset displaced prototype-policy cleanup")
            end
            assert(type(native_ticks[1]) == "function", "native boundary did not schedule view refresh: "..id)
            native_ticks[1]({tick=1})
            assert(queued_rows() == 0 and native_ticks[1] == nil)
          end
        ''')

    def test_force_change_refreshes_an_open_queue_tab_without_a_translation_cache(self):
        self.lua.execute(r'''
          boot_native_events()
          local root = open_routed({tab="queue"})
          local content = root["mir_library_tabs"]["mir_library_queue_content"]
          assert(#content["mir_library_queue_list"].items == 1 and #player.translation_requests == 0)
          player.force = {index=2,technologies={[gear.name]=gear},research_queue={},research_progress=0}
          native_handlers.events[13]({player_index=1})
          assert(player.gui.screen["mir_research_browser"] == root)
          assert(#content["mir_library_queue_list"].items == 0,
            "force change kept the old queue when no translation cache existed")
        ''')

    def test_native_refresh_ignores_other_forces_and_foreign_frames_and_rejoins_live_views(self):
        self.lua.execute(r'''
          boot_native_events()
          local root = open_routed({status=4})
          native_handlers.events[7]({force={index=2}})
          assert(native_ticks[1] == nil)
          player.connected = false
          native_handlers.events[11]({player_index=1})
          assert(native_handlers.events[1] == nil and native_ticks[1] == nil and root.valid)
          player.connected = true
          native_handlers.events[12]({player_index=1})
          assert(storage.mir_library.players[1].open == true
            and type(native_handlers.events[1]) == "function")
          root.destroy()
          local foreign_root = screen.add{type="frame",name="mir_research_browser"}
          native_handlers.events[5]({research=gear})
          assert(foreign_root.valid and screen["mir_research_browser"] == foreign_root)
          assert(native_ticks[1] == nil and native_handlers.events[1] == nil)
          assert(storage.mir_library.translations.working == nil,
            "lost owned frame retained its working cache")
        ''')

    def test_join_without_an_owned_root_retires_open_view_subscriptions_but_keeps_issued_translation_ids(self):
        self.lua.execute(r'''
          boot_native_events()
          local root = open_routed()
          native_handlers.events[1]({research=gear})
          local state, view = storage, storage.mir_library.players[1]
          local ledger = state.mir_library.translations
          local issued = ledger.active[1].pending[1].request_id
          local requests, available_game = #player.translation_requests, game
          assert(view.open and view.refresh_pending and library.subscription_needs())

          -- Loading reconnects only local references. It must not consume the
          -- issued native ID or touch a game/GUI object.
          game = nil
          route_native_events(true)
          native_handlers.load()
          assert(storage == state and storage.mir_library.players[1] == view
            and ledger.active[1].pending[1].request_id == issued
            and view.open and view.refresh_pending)
          game = available_game

          root.destroy()
          native_handlers.events[12]({player_index=1})
          local open, pending = library.native_subscription_needs()
          assert(not open and not pending and not view.open and not view.refresh_pending)
          assert(native_handlers.events[1] == nil and native_ticks[1] == nil)
          assert(#player.translation_requests == requests and player.gui.screen["mir_research_browser"] == nil)
          assert(ledger.active[1] ~= nil and ledger.active[1].pending[1].request_id == issued
            and library.subscription_needs(), "issued IDs remain for bounded expiry cleanup")
          assert(type(native_ticks[61]) == "function")
        ''')

    def test_pending_view_refresh_retires_translation_work_after_the_owned_root_disappears(self):
        self.lua.execute(r'''
          boot_native_events()
          local root=open_routed()
          native_handlers.events[1]({research=gear})
          root.destroy()
          native_ticks[1]({tick=1})
          assert(storage.mir_library.translations.working==nil and native_ticks[1]==nil)
          assert(player.gui.screen["mir_research_browser"]==nil and #player.translation_requests==1)
          assert(library.subscription_needs(),"issued ID was discarded with the working cache")
        ''')

    def test_native_refresh_orders_pending_players_independently_of_saved_map_iteration(self):
        self.lua.execute(r'''
          boot_native_events()
          local order = {}
          player.set_shortcut_toggled = function(_, active) if active then order[#order+1]=1 end end
          local second = {valid=true,index=2,locale="de",connected=true,force=player.force,
            gui={screen=gui_container(nil)},request_translation=function() return nil end,
            set_shortcut_toggled=function(_, active) if active then order[#order+1]=2 end end}
          game.get_player = function(index) return index == 1 and player or index == 2 and second or nil end
          open_routed({status=4})
          assert(remote.interfaces["more-infinite-research-browser"].open(2,{status=4}))
          local views = storage.mir_library.players
          setmetatable(views, {__pairs=function()
            local index=3
            return function() index=index-1; if index>0 then return index,views[index] end end
          end})
          native_handlers.events[1]({research=gear})
          order = {}
          native_ticks[1]({tick=1})
          assert(table.concat(order,",") == "1,2", "pending view order follows hash/insertion traversal")
          assert(native_ticks[1] == nil and storage.mir_library.players[1].query == ""
            and storage.mir_library.players[2].query == "")
        ''')

    def test_authored_catalogue_builds_lazily_once_until_configuration_changes(self):
        self.lua.execute(r'''
          local catalogue = require("research.catalogue")
          local original, builds, family = catalogue.declared, 0, "mir"
          catalogue.declared = function()
            builds = builds + 1
            local rows = original()
            rows[1].family = family
            return rows
          end
          boot()
          library.on_init(); library.on_load()
          assert(builds == 0, "closed Library constructed authored catalogue during parse/init/load")
          local queue, current, progress = player.force.research_queue,
            player.force.current_research, player.force.research_progress
          local root = library.open(player, {selected=gear.name})
          assert(builds == 1, "one Library open rebuilt authored catalogue "..builds.." times")
          local model = require("presentation.library_model")
          local original_rows = model.rows
          local observed_level, observed_cache, observed_declarations
          model.rows = function(force, catalogue, view, labels, context, prepared)
            observed_level = force.technologies[gear.name].level
            observed_cache = context.recipe_search_cache
            observed_declarations = prepared
            return original_rows(force, catalogue, view, labels, context, prepared)
          end
          gear.level = 4
          local query = research_filters(root)["mir_library_query"]
          query.text = "gear"
          library.on_gui_text_changed({player_index=1,element=query})
          local original_cache = assert(observed_cache)
          local original_declarations = assert(observed_declarations)
          library.close(player)
          library.open(player)
          assert(observed_cache == original_cache, "reopen rebuilt the same prototype search cache")
          assert(observed_declarations == original_declarations, "reopen rebuilt unchanged declaration index")
          assert(builds == 1, "refresh/reopen rebuilt unchanged authored metadata")
          assert(observed_level == 4, "metadata cache retained stale native research facts")

          library.close(player)
          family = "research_updated"
          library.on_configuration_changed()
          assert(builds == 1, "configuration rebuilt metadata for a closed Library")
          library.open(player, {family=family, search="gear"})
          assert(builds == 2 and storage.mir_library.players[1].family == family,
            "configuration retained stale authored metadata")
          assert(observed_cache and observed_cache ~= original_cache, "configuration retained stale recipe IDs")
          assert(observed_declarations and observed_declarations ~= original_declarations,
            "configuration retained a stale declaration index")
          assert(player.force.research_queue == queue and player.force.current_research == current
            and player.force.research_progress == progress,
            "metadata reuse changed native research state")
        ''')

    def test_native_names_render_before_search_translation_and_in_selected_details(self):
        self.lua.execute(r'''
          boot()
          local gear_name = {"technology-name.more-infinite-research.research_gears", {"item-name.iron-gear-wheel"}}
          local science_name = {"item-name.fixture-science", "native parameter"}
          local prerequisite_name = {"technology-name.fixture-prerequisite"}
          gear.localised_name = gear_name
          library_declarations = {{id=gear.name, name=gear.name, family="research_gears"}}
          player.force.technologies["fixture-prerequisite"] = {valid=true, localised_name=prerequisite_name}
          prototypes = {item = {["fixture-science"]={valid=true, localised_name=science_name}}}
          require("presentation.library_model").detail = function()
            return {cost={count=8000,time=60,ingredients={{name="fixture-science",amount=2}}},
              prerequisites={"fixture-prerequisite"}, effects={}}
          end
          local native_queue = player.force.research_queue
          local root = library.open(player,{selected=gear.name,family="all"})
          local content = research_content(root)
          local detail = content["mir_library_detail"]
          assert(content["mir_library_list_pane"]["mir_library_results"].items[1][3] == gear_name,
            "first-open display exposed an ID while native localized name was available")
          assert(detail.mir_library_research_facts.mir_library_detail_heading["mir_library_detail_title"].caption == gear_name)
          assert(detail.mir_library_research_facts["mir_library_detail_family"] == nil)
          assert(detail.mir_library_research_facts.mir_library_science_icons["mir_library_science_1"].tooltip[2] == science_name)
          assert(detail.mir_library_research_facts.mir_library_prerequisite_icons["mir_library_prerequisite_1"].tooltip == prerequisite_name)
          assert(#player.translation_requests == 3, "display names changed existing search-translation scheduling")
          assert(player.force.research_queue == native_queue)
          -- The current force/prototype is authoritative after a refresh;
          -- do not retain a new display cache or flatten localized parameters.
          local replacement = {"technology-name.replaced-prerequisite", "second parameter"}
          player.force.technologies["fixture-prerequisite"].localised_name = replacement
          library.open(player)
          assert(research_content(root)["mir_library_detail"].mir_library_research_facts.mir_library_prerequisite_icons["mir_library_prerequisite_1"].tooltip == replacement)
        ''')

    def test_missing_or_invalid_native_detail_names_keep_identity_fallbacks(self):
        self.lua.execute(r'''
          boot()
          library_declarations = {{id=gear.name, name=gear.name, family="research_gears"}}
          gear.localised_name = nil
          prototypes = {item=setmetatable({}, {__index=function() error("native item lookup unavailable") end})}
          player.force.technologies["fixture-prerequisite"] = {valid=false,
            localised_name={"technology-name.must-not-appear"}}
          require("presentation.library_model").detail = function()
            return {cost={count=1,time=60,ingredients={{name="missing-science",amount=2}}},
              prerequisites={"fixture-prerequisite","missing-prerequisite"}, effects={}}
          end
          local root = library.open(player,{selected=gear.name,family="all"})
          local content = research_content(root)
          local detail = content["mir_library_detail"]
          assert(content["mir_library_list_pane"]["mir_library_results"].items[1][3] == gear.name)
          assert(detail.mir_library_research_facts["mir_library_detail_family"] == nil)
          assert(detail.mir_library_research_facts.mir_library_science_icons["mir_library_science_1"].caption[2] == "missing-science")
          assert(detail.mir_library_research_facts.mir_library_prerequisite_icons["mir_library_prerequisite_1"].caption == "fixture-prerequisite")
          assert(detail.mir_library_research_facts.mir_library_prerequisite_icons["mir_library_prerequisite_2"].caption == "missing-prerequisite")
        ''')

    def test_requested_view_fits_scaled_display_wraps_details_and_converts_native_ticks(self):
        self.lua.execute(r'''
          boot()
          player.display_resolution, player.display_scale = {width=1280,height=720}, 1.25
          local model = require("presentation.library_model")
          local long_ingredient = "very-long-native-science-ingredient-identifier-for-detail-width"
          model.detail = function()
            return {cost={count=8000,energy=3600,ingredients={{name=long_ingredient,amount=1}}},prerequisites={},
              effects={{type="change-recipe-productivity",change=.10000000149}}}
          end
          local root = library.open(player,{selected=gear.name,query="gear"})
          local root_width = root.style.maximal_width
          assert(root.style.minimal_width == root_width and root_width <= 1280/1.25
            and root.style.maximal_height <= 720/1.25)
          assert(root.auto_center == true and root.force_auto_center_calls == 1)
          local filters = research_filters(root)
          assert(filters.type == "flow" and filters.mir_library_filter_grid.column_count == 3)
          local family_style = filters["mir_library_filter_grid"]["mir_library_family_field"]["mir_library_family"].style
          assert(family_style.minimal_width == family_style.maximal_width and family_style.maximal_width <= 280)
          local content = research_content(root)
          assert(content.type == "table" and content.column_count == 2)
          assert(content.style.maximal_height < root.style.maximal_height and content.style.maximal_width < root_width)
          local detail = content["mir_library_detail"]
          assert(detail.type == "scroll-pane" and detail.horizontal_scroll_policy == "never")
          assert(detail.style.minimal_width < content.style.maximal_width
            and detail.style.maximal_width == 339)
          local cost = content["mir_library_detail"].mir_library_research_facts["mir_library_detail_cost"]
          assert(cost.caption[1] == "mir-browser.research-cost" and tonumber(cost.caption[3]) == 60)
          assert(cost.style.single_line == false and cost.style.maximal_width == detail.style.maximal_width-16)
          local science = detail.mir_library_research_facts.mir_library_science_icons["mir_library_science_1"]
          assert(science.caption[2] == long_ingredient and science.style.maximal_width == detail.style.maximal_width-16)
          assert(content["mir_library_detail"].mir_library_research_facts["mir_library_effect_1"].caption[2] == "10")
          assert(filters["mir_library_filter_grid"]["mir_library_family_field"]["mir_library_family_label"].caption[1] == "mir-browser.filter-scope")
          library.close(player)
          storage.mir_library.players[1].location = {x=17,y=29}
          player.display_resolution, player.display_scale = {width=1280,height=720}, 2
          root = library.open(player,{selected=gear.name})
          assert(research_filters(root).mir_library_filter_grid.column_count == 2)
          assert(root.style.minimal_width == root.style.maximal_width and root.style.maximal_width <= 640
            and root.style.maximal_height <= 360)
          assert(root.location.x == 17 and root.location.y == 29 and root.force_auto_center_calls == nil,
            "a saved drag location must win over native force_auto_center")
          ''')

    def test_explicit_open_restores_native_close_target_and_owned_drag_handle(self):
        self.lua.execute(r'''
          boot()
          local foreign = {valid=true, name="foreign-window"}
          player.opened = foreign
          local root = library.open(player, {query="gear"})
          assert(player.opened == root, "Esc/E cannot close a Library absent from native opened")
          local title = root["mir_library_title"]
          assert(title and title["mir_library_title_label"].caption[1] == "mir-browser.title")
          assert(title["mir_library_title_label"].style_name == "frame_title")
          local drag = title["mir_library_drag"]
          assert(drag and drag.type == "empty-widget" and drag.style_name == "draggable_space_header")
          assert(drag.parent == title and drag.drag_target == root,
            "the draggable widget must be a child of its owned screen frame")
          assert(drag.style.horizontally_stretchable and drag.style.maximal_height == 24)
          root.location = {x=91,y=44}
          library.on_gui_location_changed({player_index=1,element=root})
          -- Native Esc/E emits on_gui_closed for player.opened. Keep the
          -- actual close handler/ownership checks in the path under test.
          library.on_gui_closed({player_index=1,element=player.opened})
          assert(not root.valid and player.gui.screen["mir_research_browser"] == nil)
          assert(storage.mir_library.players[1].query == "gear"
            and storage.mir_library.players[1].location.x == 91)
          local reopened = library.open(player)
          assert(player.opened == reopened and reopened ~= root and reopened.location.y == 44)
          assert(foreign.valid, "opening/closing the Library destroyed a foreign GUI")
        ''')

    def test_science_production_snapshot_is_bounded_read_only_and_refuses_invalid_inputs(self):
        self.lua.execute(r'''
          local production = require("runtime.library_production")
          local force = {valid=true,index=4,name="player",get_item_production_statistics=function(surface)
            assert(surface.index == 2)
            return {valid=true,get_flow_count=function(spec)
              assert(spec.name.quality == "normal" and spec.count == false
                and spec.precision_index == defines.flow_precision_index.one_minute)
              return spec.category == "input" and 12.5 or 4.25
            end}
          end}
          local surface = {valid=true,index=2,name="nauvis"}
          local technology = {valid=true,name="science-tech",force=force,
            research_unit_ingredients={{name="automation-science-pack"},{name="logistic-science-pack"}}}
          defines = {flow_precision_index={one_minute=3}}
          game = {tick=1200}
          local report = assert(production.snapshot({force=force,surface=surface},technology))
          assert(report.tick == 1200 and report.force_name == "player" and report.surface_name == "nauvis")
          assert(#report.rows == 2 and report.rows[1].name == "automation-science-pack"
            and report.rows[1].produced == 12.5 and report.rows[1].consumed == 4.25
            and report.rows[1].balance == 8.25)
          technology.force = {valid=true,index=5}
          assert(production.snapshot({force=force,surface=surface},technology) == nil)
          technology.force = force
          technology.research_unit_ingredients[2] = technology.research_unit_ingredients[1]
          assert(production.snapshot({force=force,surface=surface},technology) == nil)
        ''')

    def test_older_engine_production_statistics_keep_force_scope_and_legacy_flow_arguments(self):
        self.lua.execute(r'''
          local production = require("runtime.library_production")
          local statistics = {valid=true,get_flow_count=function(spec)
            assert(type(spec.name) == "string" and spec.input ~= nil and spec.category == nil
              and spec.precision_index == defines.flow_precision_index.one_minute and spec.count == false)
            return spec.input and 9 or 3
          end}
          local force = {valid=true,index=8,name="player",item_production_statistics=statistics}
          local surface = {valid=true,index=4,name="nauvis"}
          local technology = {valid=true,name="older-science",force=force,
            research_unit_ingredients={{name="automation-science-pack"}}}
          defines = {flow_precision_index={one_minute=2}}
          game = {tick=600}
          local report = assert(production.snapshot({force=force,surface=surface},technology))
          assert(report.scope == "force" and report.surface_name == nil
            and report.rows[1].produced == 9 and report.rows[1].consumed == 3)
          force.item_production_statistics = nil
          assert(production.snapshot({force=force,surface=surface},technology) == nil)
        ''')

    def test_background_library_refresh_does_not_take_native_focus(self):
        self.lua.execute(r'''
          boot()
          local root = library.open(player)
          assert(player.opened == root)
          local foreign = {valid=true, name="foreign-window"}
          player.opened = foreign
          library.on_native_state_changed({force=player.force})
          library.on_native_refresh_tick()
          assert(player.opened == foreign and player.gui.screen["mir_research_browser"] == root,
            "native research refresh took focus from another GUI")
          local request = player.translation_requests[1]
          library.on_string_translated({player_index=1,id=request.id,translated=true,result="Translated gear"})
          assert(player.opened == foreign, "translation refresh took focus from another GUI")
          assert(library.open(player) == root and player.opened == root,
            "an explicit reopen must select the existing owned frame")
        ''')

    def test_tab_navigation_after_resizes_preserves_shared_chrome_and_independent_search(self):
        # Host-only composition control. This combines layout-size transitions
        # with tab switching; it is not a native screenshot or input verdict.
        self.lua.execute(r'''
          boot()
          player.display_resolution={width=1600,height=900}
          local root=library.open(player,{tab="research",query="gear",selected=gear.name})
          root.location={x=37,y=19}
          library.on_gui_location_changed({player_index=1,element=root})
          root=library.open(player,{tab="settings",settings_scope="options",settings_search="repair"})
          local view=storage.mir_library.players[1]
          local setting=view.setting_selected
          assert(view.query=="gear" and view.settings_query=="repair"
            and view.settings_scope=="options")
          local before_level,before_progress=gear.level,player.force.research_progress

          local function cycle()
            local frame=player.gui.screen.mir_research_browser
            local tabs=frame.mir_library_tabs
            local title=frame.mir_library_title
            local original_width,original_height=frame.style.minimal_width,frame.style.minimal_height
            local x,y=frame.location.x,frame.location.y
            local query=research_filters(frame).mir_library_query
            local settings_page=tabs.mir_library_settings_content
            local settings_query=settings_page.mir_library_settings_query
            local toolbar_columns=settings_page.mir_library_settings_toolbar.column_count
            local page_height=research_page(frame).style.minimal_height
            for _,index in ipairs({1,3,2,4,3,1,3,1}) do
              tabs.selected_tab_index=index
              library.on_gui_selected_tab_changed({player_index=1,element=tabs})
              assert(player.gui.screen.mir_research_browser==frame
                and frame.mir_library_tabs==tabs and frame.mir_library_title==title,
                "tab navigation must never rebuild or displace owned chrome")
              assert(frame.style.minimal_width==original_width
                and frame.style.minimal_height==original_height
                and frame.location.x==x and frame.location.y==y,
                "tab content must not resize or move the outer window")
              local live={}
              for _,child in ipairs(frame._children) do
                if child.valid then live[#live+1]=child end
              end
              assert(#live==2 and live[1]==title and live[2]==tabs,
                "tab-specific controls must remain beneath navigation")
              for _,name in ipairs({"research_page","queue_content","settings_content","help_content"}) do
                assert(tabs["mir_library_"..name].style.minimal_height==page_height,
                  "all tabs retain the same bounded page height")
              end
              assert(research_filters(frame).mir_library_query==query and query.text=="gear")
              local current_query=settings_page.mir_library_settings_query
              if current_query~=settings_query then
                -- Responsive toolbar column changes legitimately rebuild this
                -- field. Reject gratuitous replacement on ordinary tab changes.
                local new_columns=settings_page.mir_library_settings_toolbar.column_count
                assert(index==3 and new_columns~=toolbar_columns and not settings_query.valid,
                  "only a Settings toolbar breakpoint may replace its search field")
                settings_query,toolbar_columns=current_query,new_columns
              end
              assert(settings_query.valid and settings_query.text=="repair"
                and view.settings_query=="repair" and view.query=="gear",
                "switching tabs must preserve distinct Settings and Research searches")
            end
            assert(view.query=="gear" and view.settings_query=="repair"
              and view.settings_scope=="options" and view.setting_selected==setting
              and view.selected==gear.name)
            assert(gear.level==before_level and player.force.research_progress==before_progress)
          end
          cycle()
          for _,action in ipairs({"layout_smaller","layout_smaller","layout_larger","layout_larger"}) do
            root=player.gui.screen.mir_research_browser
            library.on_gui_click({player_index=1,element=root.mir_library_title["mir_library_"..action]})
            cycle()
          end
          player.display_resolution={width=640,height=480}
          root=library.open(player,{tab="settings"})
          assert(root==player.gui.screen.mir_research_browser)
          cycle()
        ''')

    def test_tab_navigation_stays_above_tab_specific_controls_and_preserves_personal_view(self):
        self.lua.execute(r'''
          boot()
          local root=library.open(player,{selected=gear.name,search="gear"})
          root.location={x=41,y=17}
          library.on_gui_location_changed({player_index=1,element=root})
          local title,tabs=root.mir_library_title,root.mir_library_tabs
          local page=research_page(root)
          local filters,body=research_filters(root),research_content(root)
          local query=filters.mir_library_query
          assert(root.mir_library_filters==nil and filters.parent==page and body.parent==page,
            "MIR4 keeps Research-only controls below the tabs, inside their own page")
          assert(page.type=="scroll-pane" and page.vertical_scroll_policy=="auto",
            "short windows must scroll inside the page instead of pushing navigation")
          local width,height=root.style.minimal_width,root.style.minimal_height
          local page_height=page.style.minimal_height
          local before_level,before_progress=gear.level,player.force.research_progress
          for _,index in ipairs({2,3,4,1,4,3,2,1}) do
            tabs.selected_tab_index=index
            library.on_gui_selected_tab_changed({player_index=1,element=tabs})
            assert(root==player.gui.screen.mir_research_browser and root.mir_library_title==title
              and root.mir_library_tabs==tabs and filters==research_filters(root) and query==filters.mir_library_query,
              "tab switches must retain the frame, navigation and personal input")
            local live={}
            for _,child in ipairs(root._children) do if child.valid then live[#live+1]=child end end
            assert(#live==2 and live[1]==title and live[2]==tabs,
              "no selected tab may insert a visible control row above navigation")
            assert(root.style.minimal_width==width and root.style.minimal_height==height
              and root.location.x==41 and root.location.y==17)
            for _,name in ipairs({"research_page","queue_content","settings_content","help_content"}) do
              assert(tabs["mir_library_"..name].style.minimal_height==page_height,
                "each tab must occupy the same bounded viewport")
            end
          end
          assert(query.text=="gear" and storage.mir_library.players[1].query=="gear"
            and storage.mir_library.players[1].selected==gear.name)
          assert(gear.level==before_level and player.force.research_progress==before_progress)
          -- A previously saved MIR5 root lacks the per-tab Research page.
          -- Rebuild that owned GUI once without changing the saved view.
          page.destroy()
          root.add{type="table",name="mir_library_filters",column_count=2}
          local replacement=library.open(player)
          assert(replacement~=root and not root.valid and research_page(replacement))
          assert(research_filters(replacement).mir_library_query.text=="gear"
            and storage.mir_library.players[1].selected==gear.name
            and replacement.location.x==41 and replacement.location.y==17)
        ''')

    def test_fractional_display_scale_writes_only_int32_gui_dimensions(self):
        self.lua.execute(r'''
          boot()
          -- 1042 / 1.25 - 32 is 801.6, and the three-column control calculation
          -- is fractional again. The native LuaStyle setters take int32 only.
          player.display_resolution, player.display_scale = {width=1042,height=768}, 1.25
          local root = library.open(player,{selected=gear.name})
          assert(root.style.minimal_width == 640 and root.style.maximal_width == 640)
          assert(root.style.minimal_height == 460 and root.style.maximal_height == 460)
          assert(root.force_auto_center_calls == 1)
          local filters = research_filters(root)
          local family = filters["mir_library_filter_grid"]["mir_library_family_field"]["mir_library_family"]
          assert(family.style.minimal_width == 178 and family.style.maximal_width == 178)
          local tabs = root["mir_library_tabs"]
          assert(tabs.style.maximal_width == 608)
          local content = research_content(root)
          assert(content.style.minimal_width == 592 and content.style.maximal_width == 592)
          assert(content.style.minimal_height == 164 and content.style.maximal_height == 164)
          assert(content.type == "table" and content.column_count == 2)
          assert(content["mir_library_list_pane"]["mir_library_results"].style.minimal_width == 225)
          assert(content["mir_library_detail"].style.minimal_width == 339)
        ''')

    def test_gui_name_filter_handles_the_library_root_widgets_and_invalid_elements(self):
        self.lua.execute('''
          boot()
          local invalid = setmetatable({valid = false}, {
            __index = function() error("read from an invalid GUI element") end,
          })
          assert(library.has_library_gui_name({element = {valid = true, name = "mir_research_browser"}}))
          assert(library.has_library_gui_name({element = {valid = true, name = "mir_library_query"}}))
          assert(not library.has_library_gui_name({element = {valid = true, name = "foreign_mir_library_query"}}))
          assert(not library.has_library_gui_name({element = invalid}))
          assert(not library.has_library_gui_name({}))
          assert(not library.has_library_gui_name(nil))
        ''')

    def test_research_library_opens_with_a_selected_split_detail_view(self):
        self.lua.execute(r'''
          boot()
          player.display_resolution,player.display_scale={width=1280,height=720},.75
          local root = library.open(player)
          local content = research_content(root)
          local results, detail = content["mir_library_list_pane"]["mir_library_results"], content["mir_library_detail"]
          assert(content.type == "table" and content.column_count == 2)
          assert(results.type == "list-box" and results.selected_index == 1)
          assert(detail.type == "scroll-pane" and detail.vertical_scroll_policy == "auto"
            and detail.horizontal_scroll_policy == "never")
          assert(detail.mir_library_research_facts.mir_library_detail_heading["mir_library_detail_title"].caption == gear.localised_name)
          assert(detail.mir_library_research_facts.mir_library_detail_heading["mir_library_detail_icon"].sprite == "technology/" .. gear.name)
          assert(results.style.maximal_width < detail.style.maximal_width)
          local title = root["mir_library_title"]
          assert(title["mir_library_layout_smaller"] and title["mir_library_layout_larger"]
            and title["mir_library_layout_reset"])

          local settings_root = library.open(player, {tab="settings"})
          local settings_content = settings_root["mir_library_tabs"]["mir_library_settings_content"]
          local panes = settings_content["mir_library_settings_dynamic"]
          assert(panes.type == "table" and panes.column_count == 2)
          assert(panes["mir_library_settings_list"].type == "list-box")
          assert(panes["mir_library_settings_detail"].type == "scroll-pane")
          assert(panes.style.maximal_height < settings_content.style.maximal_height)
          assert(panes["mir_library_settings_list"].style.minimal_height
            == panes["mir_library_settings_detail"].style.minimal_height)
          root = library.open(player, {tab="research", selected=gear.name})
          local actions = research_content(root)["mir_library_list_pane"]["mir_library_actions"]
          assert(actions["mir_library_inspect_settings"].enabled)
          library.on_gui_click({player_index=1, element=actions["mir_library_inspect_settings"]})
          assert(storage.mir_library.players[1].tab == "settings"
            and storage.mir_library.players[1].setting_selected == "research_gears")
        ''')

    def test_affected_recipe_selection_opens_factoriopedia_and_production_check_reads_flow_stats(self):
        self.lua.execute(r'''
          boot()
          local recipe_prototype = {valid=true,name="iron-gear-wheel",localised_name="Gear wheel"}
          gear.prototype.effects = {{type="change-recipe-productivity",recipe="iron-gear-wheel",change=.1}}
          gear.research_unit_ingredients = {{name="automation-science-pack",amount=1}}
          gear.force = player.force
          player.force.valid = true
          player.force.recipes = { ["iron-gear-wheel"] = {
            valid=true,name="iron-gear-wheel",localised_name="Gear wheel",prototype=recipe_prototype
          }}
          local statistics_reads, flow_reads = 0, 0
          player.force.get_item_production_statistics = function(surface)
            assert(surface == player.surface)
            statistics_reads = statistics_reads + 1
            return {valid=true,get_flow_count=function(spec)
              flow_reads = flow_reads + 1
              return spec.category == "input" and 20 or 8
            end}
          end
          player.surface = {valid=true,index=1,name="nauvis"}
          player.open_factoriopedia_gui = function(prototype) player.opened_recipe = prototype end
          defines = {flow_precision_index={one_minute=1}}
          game.tick = 240
          local queue, level = player.force.research_queue, gear.level
          library.open(player, {selected=gear.name})
          local content = research_content(player.gui.screen["mir_research_browser"])
          assert(statistics_reads == 0 and flow_reads == 0,
            "opening research details must not sample production without its explicit action")
          local recipes = content["mir_library_detail"]["mir_library_recipe_list"]
          assert(recipes and #recipes.items == 1 and recipes.items[1][3] == "Gear wheel")
          recipes.selected_index = 1
          library.on_gui_selection_state_changed({player_index=1,element=recipes})
          assert(player.opened_recipe == recipe_prototype)
          player.open_factoriopedia_gui = nil
          library.open(player, {selected=gear.name})
          content = research_content(player.gui.screen["mir_research_browser"])
          assert(statistics_reads == 0 and flow_reads == 0,
            "recipe navigation and rebuilding details must not poll production")
          recipes = content["mir_library_detail"]["mir_library_recipe_list"]
          assert(recipes.tooltip[1] == "mir-browser.recipe-list-only-hint"
            and content["mir_library_detail"]["mir_library_recipe_hint"].caption[1]
              == "mir-browser.recipe-list-only-hint")
          local check = content["mir_library_detail"].mir_library_research_facts["mir_library_production_check"]
          assert(check and check.caption[1] == "mir-browser.production-check")
          local retained_root = player.gui.screen["mir_research_browser"]
          local retained_query = research_filters(retained_root)["mir_library_query"]
          library.on_gui_click({player_index=1,element=check})
          assert(statistics_reads == 1 and flow_reads == 2,
            "one production action must read exactly the selected pack's two rates")
          assert(player.gui.screen["mir_research_browser"] == retained_root
            and research_filters(retained_root)["mir_library_query"] == retained_query,
            "a production action must patch its panel without rebuilding the retained controls")
          local panel = content["mir_library_detail"].mir_library_research_facts["mir_library_production_results"]
          assert(panel["mir_library_production_scope"].caption[1] == "mir-browser.production-scope")
          assert(panel["mir_library_production_snapshot"].caption[2] == "240")
          assert(panel["mir_library_production_row_1"].caption[1] == "mir-browser.production-row")
          assert(queue == player.force.research_queue and gear.level == level)
          player.display_resolution,player.display_scale={width=480,height=600},1.5
          player.opened_recipe=nil
          player.open_factoriopedia_gui=function(prototype) player.opened_recipe=prototype end
          local compact_root=library.open(player,{selected=gear.name})
          local facts=research_content(compact_root).mir_library_detail.mir_library_research_facts
          local compact_recipe=facts.mir_library_recipe_list
          assert(compact_recipe and compact_recipe.parent==facts)
          compact_recipe.selected_index=1
          library.on_gui_selection_state_changed({player_index=1,element=compact_recipe})
          assert(player.opened_recipe==recipe_prototype,"compact recipe navigation must keep working")
          player.opened_recipe=nil
          local wrong=facts.add{type="flow",name="wrong-parent"}
          local foreign=wrong.add{type="list-box",name="mir_library_recipe_list",selected_index=1}
          library.on_gui_selection_state_changed({player_index=1,element=foreign})
          assert(player.opened_recipe==nil,"a same-named control under an unowned parent must be inert")
          library.close(player)
          library.on_gui_click({player_index=1,element=check})
          assert(statistics_reads == 1 and flow_reads == 2,
            "a retired production action must not sample or reopen the closed Library")
        ''')

    def test_selected_live_productivity_limits_and_saturation_render_without_stale_values(self):
        self.lua.execute('''
          package.preload["presentation.library_model"] = nil
          package.loaded["presentation.library_model"] = nil
          boot()
          gear.researched, gear.enabled = false, true
          gear.level = 1
          player.force.research_queue, player.force.current_research = {}, nil
          gear.prototype.effects = {{type="change-recipe-productivity",recipe="gear",change=.1}}
          local recipe = {valid=true,name="gear",localised_name="Gear",productivity_bonus=0,
            prototype={maximum_productivity=3}}
          player.force.recipes = {gear=recipe}
          local function detail()
            local root = library.open(player,{selected=gear.name})
            return research_content(root)["mir_library_detail"].mir_library_research_facts
          end
          local first = detail()
          assert(first["mir_library_productivity_current_cap"]
            and first["mir_library_productivity_current_cap"].caption[2] == "0"
            and first["mir_library_productivity_current_cap"].caption[3] == "300",
            "selected details must show the actual recipe bonus and maximum")
          assert(first["mir_library_no_next_benefit"] == nil)
          recipe.productivity_bonus = 3
          local saturated = detail()
          assert(saturated["mir_library_productivity_current_cap"].caption[2] == "300"
            and saturated["mir_library_no_next_benefit"].caption[1] == "mir-browser.no-next-benefit")
          gear.prototype.effects[2] = {type="change-recipe-productivity",recipe="other-gear",change=.2}
          player.force.recipes["other-gear"] = {valid=true,name="other-gear",localised_name="Other gear",
            productivity_bonus=1.5,prototype={maximum_productivity=5}}
          recipe.productivity_bonus = .25
          local mixed = detail()["mir_library_productivity_current_cap"].caption
          assert(mixed[1] == "mir-browser.productivity-current-cap-range"
            and mixed[2] == "25" and mixed[3] == "150" and mixed[4] == "300" and mixed[5] == "500")
          recipe.productivity_bonus = 3
          player.force.recipes["other-gear"].productivity_bonus = 5
          gear.prototype.effects[3] = {type="unlock-recipe",recipe="another-benefit"}
          assert(detail()["mir_library_no_next_benefit"] == nil,
            "saturated recipe productivity must not deny other kinds of native benefit")
          gear.prototype.effects = {{type="change-recipe-productivity",recipe="gear",change=.1}}
          player.force.recipes.gear = nil
          local missing = detail()
          assert(missing["mir_library_live_detail_unavailable"].caption[1] == "mir-browser.live-detail-unavailable"
            and missing["mir_library_productivity_current_cap"] == nil
            and missing["mir_library_no_next_benefit"] == nil,
            "missing live facts must replace stale numbers without claiming saturation")
          player.force.recipes.gear = recipe
          recipe.prototype.maximum_productivity = 1e308
          assert(detail()["mir_library_live_detail_unavailable"] ~= nil,
            "unrepresentable percentages must not display invented infinite limits")
          assert(gear.level == 1 and gear.enabled and not gear.researched
            and #player.force.research_queue == 0)
        ''')

    def test_legacy_engine_prototype_collections_supply_library_recipe_and_item_names(self):
        self.lua.execute(r'''
          boot()
          prototypes = nil
          local recipe_name = {"recipe-name.iron-gear-wheel"}
          local item_name = {"item-name.automation-science-pack"}
          local recipe = {valid=true, name="iron-gear-wheel", localised_name=recipe_name,
            products={{type="item", name="automation-science-pack"}}}
          game.recipe_prototypes = { [recipe.name] = recipe }
          game.item_prototypes = { ["automation-science-pack"] = {
            valid=true, name="automation-science-pack", localised_name=item_name
          }}
          game.fluid_prototypes = {}
          gear.prototype.effects = {{type="unlock-recipe", recipe=recipe.name}}
          gear.research_unit_ingredients = {{name="automation-science-pack", amount=1}}
          gear.force = player.force
          player.force.valid = true
          player.force.item_production_statistics = {valid=true, get_flow_count=function(spec)
            assert(type(spec.name) == "string" and spec.input ~= nil and spec.category == nil)
            return spec.input and 12 or 4
          end}
          player.surface = {valid=true, index=1, name="nauvis"}
          defines = {flow_precision_index={one_minute=1}}
          game.tick = 600

          local root = library.open(player, {selected=gear.name})
          local function contains(value, target)
            if value == target then return true end
            if type(value) ~= "table" then return false end
            for _, child in ipairs(value) do if contains(child, target) then return true end end
            return false
          end
          assert(#player.translation_requests == 1
            and contains(player.translation_requests[1].localised, recipe_name[1])
            and contains(player.translation_requests[1].localised, item_name[1]),
            "Factorio 1.x game prototype collections must supply localized search names")

          local content = research_content(root)
          local detail = content["mir_library_detail"]
          local recipes = detail["mir_library_recipe_list"]
          assert(recipes and #recipes.items == 1 and recipes.items[1][3] == recipe_name,
            "the affected-recipe list must resolve through game.recipe_prototypes")
          local check = detail.mir_library_research_facts["mir_library_production_check"]
          library.on_gui_click({player_index=1, element=check})
          local production = detail.mir_library_research_facts["mir_library_production_results"]["mir_library_production_row_1"]
          assert(production and production.caption[2] == item_name,
            "the science snapshot must resolve names through game.item_prototypes")
        ''')

    def test_narrow_display_uses_a_scrollable_stacked_library(self):
        self.lua.execute(r'''
          boot()
          player.display_resolution, player.display_scale = {width=480,height=600}, 1.5
          local root = library.open(player, {selected=gear.name})
          local content = research_content(root)
          assert(content.type == "scroll-pane" and content.vertical_scroll_policy == "auto")
          assert(content["mir_library_list_pane"]["mir_library_actions"] and content["mir_library_list_pane"]["mir_library_results"]
            and content["mir_library_detail"])
          assert(content["mir_library_list_pane"]["mir_library_results"].style.minimal_height >= 76
            and content["mir_library_detail"].style.minimal_height >= 80)
          assert(content["mir_library_list_pane"]["mir_library_results"].style.maximal_width
            == content["mir_library_detail"].style.maximal_width
            and content["mir_library_list_pane"]["mir_library_results"].style.maximal_width <= content.style.maximal_width)
        ''')

    def test_title_close_button_closes_the_library_from_every_tab(self):
        self.lua.execute(r'''
          boot()
          local root = library.open(player, {tab="settings"})
          local close = root["mir_library_title"]["mir_library_close"]
          assert(close and close.sprite == "utility/close")
          library.on_gui_click({player_index=1, element=close})
          assert(root.valid == false and storage.mir_library.players[1].open == false)
        ''')

    def test_filter_click_is_inert_and_native_selection_updates_the_retained_window(self):
        self.lua.execute(r'''
          boot()
          local model = require("presentation.library_model")
          local original_rows, row_calls = model.rows, 0
          model.rows = function(...)
            row_calls = row_calls + 1
            return original_rows(...)
          end

          local root = library.open(player)
          local filters = research_filters(root)
          local status = filters["mir_library_filter_grid"]["mir_library_status_field"]["mir_library_status"]
          local query = filters["mir_library_query"]
          local initial_rows = row_calls
          library.on_gui_click({player_index=1, element=status})
          assert(row_calls == initial_rows,
            "clicking a native dropdown must not fall through to a catalogue rebuild")
          assert(player.gui.screen["mir_research_browser"] == root
            and filters["mir_library_filter_grid"]["mir_library_status_field"]["mir_library_status"] == status
            and filters["mir_library_query"] == query and status.valid and query.valid,
            "an inert dropdown click must keep the retained controls alive")

          status.selected_index = 4
          library.on_gui_selection_state_changed({player_index=1, element=status})
          assert(row_calls > initial_rows and storage.mir_library.players[1].status == 4,
            "the separate native selection event must apply the selected filter")
          assert(player.gui.screen["mir_research_browser"] == root
            and research_filters(root)["mir_library_filter_grid"]["mir_library_status_field"]["mir_library_status"] == status
            and research_filters(root)["mir_library_query"] == query,
            "filter selection must update the retained view without replacing the window or query")
        ''')

    def test_row_selection_reuses_one_catalogue_read_while_the_translation_scope_matches(self):
        self.lua.execute(r'''
          boot()
          local root = library.open(player, {family="all"})
          local list = research_content(root).mir_library_list_pane.mir_library_results
          local query = research_filters(root).mir_library_query
          local queue, current, progress = player.force.research_queue, player.force.current_research,
            player.force.research_progress
          local model = require("presentation.library_model")
          local rows, calls = model.rows, 0
          model.rows = function(...) calls = calls + 1; return rows(...) end

          list.selected_index = 1
          library.on_gui_selection_state_changed{player_index=1, element=list}
          assert(calls == 1, "a settled selection must use one catalogue observation")
          local selected = storage.mir_library.players[1].selected
          assert(selected ~= nil and list.selected_index == 1)

          -- A native locale change can precede its event. Retain the clicked
          -- identity from the displayed view and refresh the localized rows.
          player.locale = "de"
          calls = 0
          library.on_gui_selection_state_changed{player_index=1, element=list}
          assert(calls == 2 and storage.mir_library.players[1].selected == selected)
          assert(research_content(root).mir_library_list_pane.mir_library_results == list
            and research_filters(root).mir_library_query == query)
          assert(player.force.research_queue == queue and player.force.current_research == current
            and player.force.research_progress == progress)
        ''')

    def test_retained_filter_labels_follow_resize_within_the_same_column_band(self):
        self.lua.execute(r'''
          boot()
          local root=library.open(player,{query="gear",selected=gear.name})
          local filters=research_filters(root)
          local grid=filters.mir_library_filter_grid
          local query=filters.mir_library_query
          local title=root.mir_library_title
          local before_level,before_queue=gear.level,player.force.research_queue
          assert(grid.column_count==3)
          for _,action in ipairs({"larger","larger","smaller","smaller"}) do
            library.on_gui_click({player_index=1,element=title["mir_library_layout_"..action]})
            assert(research_filters(root)==filters and filters.mir_library_filter_grid==grid,
              "same-column resizing must retain the live filters")
            for _,name in ipairs({"family","status","mode","sort","visibility"}) do
              local field=grid["mir_library_"..name.."_field"]
              local label=field["mir_library_"..name.."_label"]
              local control=field["mir_library_"..name]
              assert(label.style.maximal_width==field.style.maximal_width,
                "localized filter captions must use the current field width after "..action)
              assert(control.style.maximal_width==field.style.maximal_width)
            end
            assert(filters.mir_library_query==query and query.text=="gear"
              and storage.mir_library.players[1].selected==gear.name)
          end
          assert(gear.level==before_level and player.force.research_queue==before_queue,
            "presentation resizing must leave native research unchanged")
        ''')

    def test_layout_controls_resize_reset_and_rebuild_an_outdated_saved_window(self):
        self.lua.execute(r'''
          boot()
          local root = library.open(player, {selected=gear.name})
          assert(root.style.minimal_width == 640 and root.style.minimal_height == 540)
          local title = root["mir_library_title"]
          root.location = {x=1200,y=680}
          library.on_gui_location_changed({player_index=1, element=root})
          library.on_gui_click({player_index=1, element=title["mir_library_layout_larger"]})
          assert(root.style.minimal_width == 704 and root.style.minimal_height == 604)
          assert(storage.mir_library.players[1].geometry.width == 704)
          assert(root.location.x <= player.display_resolution.width - root.style.maximal_width * player.display_scale
            and root.location.y <= player.display_resolution.height - root.style.maximal_height * player.display_scale)
          library.on_gui_click({player_index=1, element=title["mir_library_layout_smaller"]})
          assert(root.style.minimal_width == 640 and root.style.minimal_height == 540)
          root.location = {x=81,y=42}
          library.on_gui_location_changed({player_index=1, element=root})
          library.on_gui_click({player_index=1, element=title["mir_library_layout_reset"]})
          assert(root.style.minimal_width == 640 and root.style.minimal_height == 540)
          assert(storage.mir_library.players[1].geometry == nil and storage.mir_library.players[1].location == nil)
          assert(root.force_auto_center_calls == 2)

          local old = root
          old["mir_library_title"]["mir_library_layout_smaller"].destroy()
          research_content(old).type = "scroll-pane"
          root = library.open(player)
          assert(root and root ~= old and research_content(root).type == "table")
          assert(root["mir_library_title"]["mir_library_layout_smaller"] ~= nil)
          assert(storage.mir_library.players[1].selected == gear.name)
        ''')


    def test_search_byte_limits_keep_complete_utf8_in_both_tabs(self):
        cases = (
            ("x" * 161, "x" * 160),
            ("x" * 158 + "é", "x" * 158 + "é"),
            ("x" * 157 + "界", "x" * 157 + "界"),
            ("x" * 156 + "🚀", "x" * 156 + "🚀"),
            ("x" * 159 + "é-tail", "x" * 159),
            ("x" * 158 + "界-tail", "x" * 158),
            ("x" * 157 + "🚀-tail", "x" * 157),
            ("ä" * 78 + "abcé", "ä" * 78 + "abc"),
            ("界" * 54, "界" * 53),
            ("🚀" * 41, "🚀" * 40),
        )
        for number, (query, expected) in enumerate(cases):
            for route in ("gui-research", "gui-settings", "legacy-research", "legacy-settings",
                          "saved-research", "saved-settings"):
                with self.subTest(case=number, route=route):
                    self.lua.globals().utf8_query = query
                    self.lua.globals().utf8_expected = expected
                    self.lua.globals().utf8_route = route
                    self.lua.execute(r"""
                      boot()
                      local root = library.open(player, {query="copper", settings_search="repair"})
                      local view = storage.mir_library.players[1]
                      local before_level, before_queue = gear.level, player.force.research_queue
                      local before_current, before_progress = player.force.current_research, player.force.research_progress
                      local settings_route = utf8_route:find("settings", 1, true) ~= nil
                      if utf8_route:sub(1, 3) == "gui" then
                        if settings_route then library.open(player, {tab="settings"}) end
                        local field = settings_route and root.mir_library_tabs.mir_library_settings_content.mir_library_settings_query
                          or research_filters(root).mir_library_query
                        field.text = utf8_query
                        library.on_gui_text_changed({player_index=1, element=field})
                        assert(field.text == utf8_query, "typing must keep the current native text/caret context")
                      elseif utf8_route:sub(1, 6) == "legacy" then
                        local options = {tab=settings_route and "settings" or "research", search=utf8_query}
                        library.open(player, options)
                        assert(options.search == utf8_query, "legacy caller input must stay detached")
                      else
                        library.close(player)
                        local saved = storage.mir_library.players[1]
                        saved[settings_route and "settings_query" or "query"] = utf8_query:sub(1, 160)
                        root = library.open(player, {tab=settings_route and "settings" or "research"})
                      end
                      view = storage.mir_library.players[1]
                      local actual = settings_route and view.settings_query or view.query
                      assert(actual == utf8_expected and #actual <= 160,
                        "query byte budget must preserve complete UTF-8 characters")
                      assert((settings_route and view.query or view.settings_query) == (settings_route and "copper" or "repair"),
                        "queries must remain independent")
                      assert(player.gui.screen.mir_research_browser == root, "query rendering must retain the root")
                      library.close(player)
                      root = library.open(player)
                      local field = settings_route and root.mir_library_tabs.mir_library_settings_content.mir_library_settings_query
                        or research_filters(root).mir_library_query
                      assert(field.text == utf8_expected, "reopen must render the safe retained query")
                      assert(gear.level == before_level and player.force.research_queue == before_queue
                        and player.force.current_research == before_current and player.force.research_progress == before_progress,
                        "text presentation must leave native research untouched")
                    """)

    def test_legacy_remote_search_uses_selected_or_retained_tab_without_cross_query_writes(self):
        self.lua.execute(r'''
          boot()
          library.open(player, {query="gear", page=7})
          local view = storage.mir_library.players[1]
          view.scroll, view.scroll_to_selection = 7, true
          local before_level, before_queue = gear.level, player.force.research_queue
          local options = {tab="settings", settings_scope="options", search="repair"}
          library.open(player, options)
          view = storage.mir_library.players[1]
          assert(view.settings_query == "repair" and view.query == "gear",
            "legacy settings search must leave the research query unchanged")
          assert(view.page == 1, "legacy search must retain its published remote page reset")
          assert(view.scroll == 7 and view.scroll_to_selection == true,
            "explicit Settings search must retain Research scroll state")
          assert(options.search == "repair" and options.query == nil,
            "legacy search options must remain caller-owned")
          library.open(player, {search="default"})
          view = storage.mir_library.players[1]
          assert(view.tab == "settings" and view.settings_query == "default" and view.query == "gear",
            "legacy search without a tab must use the retained settings tab")
          assert(view.scroll == 7 and view.scroll_to_selection == true,
            "retained Settings search must retain Research scroll state")
          library.open(player, {search=""})
          view = storage.mir_library.players[1]
          assert(view.settings_query == "" and view.query == "gear",
            "empty legacy settings search must clear only that query")
          library.open(player, {tab="research", search="copper"})
          view = storage.mir_library.players[1]
          assert(view.query == "copper" and view.settings_query == "",
            "legacy research search must leave the settings query unchanged")
          assert(view.scroll == 1 and view.scroll_to_selection == nil,
            "Research search must still reset the Research scroll state")
          library.open(player, {tab="settings", search=string.rep("x", 161)})
          view = storage.mir_library.players[1]
          assert(view.settings_query == string.rep("x", 160) and view.query == "copper",
            "legacy settings search must retain the published 160-byte bound")
          library.open(player, {search="legacy", settings_search="explicit", query="iron"})
          view = storage.mir_library.players[1]
          assert(view.settings_query == "explicit" and view.query == "iron",
            "explicit internal query fields must retain their separate meanings")
          assert(gear.level == before_level and player.force.research_queue == before_queue,
            "legacy search must not change native research or queue state")
        ''')

    def test_repeated_resize_stays_within_display_bounds(self):
        self.lua.execute(r'''
          boot()
          local root = library.open(player, {selected=gear.name})
          local title = root["mir_library_title"]
          for _ = 1, 20 do
            library.on_gui_click({player_index=1, element=title["mir_library_layout_larger"]})
          end
          local geometry = storage.mir_library.players[1].geometry
          assert(geometry.width == 1256 and geometry.height == 696)
          assert(root.style.maximal_width == geometry.width and root.style.maximal_height == geometry.height)
          library.on_gui_click({player_index=1, element=title["mir_library_layout_smaller"]})
          assert(storage.mir_library.players[1].geometry.width < geometry.width
            and storage.mir_library.players[1].geometry.height < geometry.height)
        ''')

    def test_resize_reflows_actions_without_replacing_the_research_results(self):
        self.lua.execute(r'''
          boot()
          player.display_resolution = {width=1920,height=1080}
          local root = library.open(player, {query="gear"})
          local pane = research_content(root).mir_library_list_pane
          local results, actions = pane.mir_library_results, pane.mir_library_actions
          local items = results.items
          assert(actions.column_count == 5 and #items > 0)
          local scroll = {index = 1, mode = "user-position"}
          results.scrolled_to = scroll

          for _ = 1, 4 do
            library.on_gui_click({player_index=1, element=root.mir_library_title.mir_library_layout_smaller})
          end

          assert(pane.valid and not actions.valid and pane.mir_library_actions.column_count == 2)
          assert(results.valid and pane.mir_library_results == results,
            "changing the layout of the actions must preserve the native result list")
          assert(results.items == items and results.scrolled_to == scroll)
          assert(pane.children[1].name == "mir_library_count"
            and pane.children[2] == pane.mir_library_actions and pane.children[3] == results)
        ''')

    def test_display_changes_reflow_the_open_library_and_keep_research_state(self):
        self.lua.execute(r'''
          boot()
          player.display_resolution = {width=1920, height=1080}
          local root = library.open(player, {query="gear", selected=gear.name})
          local tabs = root.mir_library_tabs
          local query = research_filters(root).mir_library_query
          local results = research_content(root).mir_library_list_pane.mir_library_results
          local items, selection = results.items, results.selected_index
          local scroll = {index=1, mode="user-position"}
          results.scrolled_to = scroll
          root.location = {x=900, y=200}
          library.on_gui_location_changed({player_index=1, element=root})
          local level, progress = gear.level, player.force.research_progress
          assert(root.style.maximal_width == 960 and root.style.maximal_height == 810 and selection == 1)

          player.display_scale = 1.5
          library.on_player_display_changed({player_index=1, old_scale=1})
          assert(root.style.maximal_width == 640 and root.style.maximal_height == 540)

          player.display_resolution = {width=960, height=660}
          library.on_player_display_changed({player_index=1, old_resolution={width=1920, height=1080}})
          assert(root.style.maximal_width == 616 and root.style.maximal_height == 400)
          assert(root.location.x <= 36 and root.location.y <= 60)
          assert(root.valid and root.mir_library_tabs == tabs and tabs.selected_tab_index == 1)
          assert(research_filters(root).mir_library_query == query and query.text == "gear")
          assert(research_content(root).mir_library_list_pane.mir_library_results == results)
          assert(results.items == items and results.selected_index == selection and results.scrolled_to == scroll)
          assert(gear.level == level and player.force.research_progress == progress)

          library.close(player)
          local saved = storage.mir_library.players[1]
          library.on_player_display_changed({player_index=1, old_scale=1})
          assert(player.gui.screen.mir_research_browser == nil and storage.mir_library.players[1] == saved)
        ''')

    def test_layout_tables_recreate_for_column_changes_and_never_mutate_column_count(self):
        self.lua.execute(r'''
          boot()
          local root = library.open(player, {query="gear"})
          local original_root = root
          assert(research_filters(root).mir_library_filter_grid.column_count == 3)
          local filters = research_filters(root)
          filters["mir_library_filter_grid"]["mir_library_mode_field"]["mir_library_mode"].selected_index = 3
          library.on_gui_selection_state_changed({player_index=1, element=filters["mir_library_filter_grid"]["mir_library_mode_field"]["mir_library_mode"]})
          filters = research_filters(root)
          filters["mir_library_filter_grid"]["mir_library_status_field"]["mir_library_status"].selected_index = 4
          library.on_gui_selection_state_changed({player_index=1, element=filters["mir_library_filter_grid"]["mir_library_status_field"]["mir_library_status"]})
          filters = research_filters(root)
          filters["mir_library_filter_grid"]["mir_library_sort_field"]["mir_library_sort"].selected_index = 3
          library.on_gui_selection_state_changed({player_index=1, element=filters["mir_library_filter_grid"]["mir_library_sort_field"]["mir_library_sort"]})
          local original_tabs = root["mir_library_tabs"]
          for _ = 1, 3 do
            local larger = root["mir_library_title"]["mir_library_layout_larger"]
            library.on_gui_click({player_index=1, element=larger})
            root = player.gui.screen["mir_research_browser"]
          end
          assert(storage.mir_library.players[1].geometry.width == 832)
          assert(root == original_root and root.valid,
            "resizing the filters must retain the Library window")
          assert(original_tabs.valid and root["mir_library_tabs"] == original_tabs,
            "resizing within a split layout retains navigation and search")
          local live_children = {}
          for _, child in ipairs(root._children) do
            if child.valid then live_children[#live_children + 1] = child end
          end
          assert(#live_children == 2 and live_children[1] == root["mir_library_title"]
            and live_children[2] == root["mir_library_tabs"],
            "Research controls must stay inside their tab, below stable navigation")
          assert(research_filters(root).parent == research_page(root))
          assert(research_filters(root).mir_library_filter_grid.column_count == 3,
            "medium windows use two rows of labelled controls")
          filters = research_filters(root)
          assert(filters["mir_library_query"].text == "gear"
            and filters["mir_library_filter_grid"]["mir_library_mode_field"]["mir_library_mode"].selected_index == 3
            and filters["mir_library_filter_grid"]["mir_library_status_field"]["mir_library_status"].selected_index == 4
            and filters["mir_library_filter_grid"]["mir_library_sort_field"]["mir_library_sort"].selected_index == 3,
            "recreated GUI controls must reflect the saved per-player filter state")

          local query, old_grid = filters.mir_library_query, filters.mir_library_filter_grid
          for _=1,2 do
            library.on_gui_click({player_index=1,element=root.mir_library_title.mir_library_layout_larger})
          end
          filters=research_filters(root)
          assert(root==original_root and root.mir_library_tabs==original_tabs and filters.mir_library_query==query,
            "a filter-column change must retain the live root, tabs and query/caret")
          assert(not old_grid.valid and filters.mir_library_filter_grid.column_count==5,
            "wide windows rebuild the read-only grid into one row of five controls")
          assert(filters.mir_library_filter_grid.mir_library_mode_field.mir_library_mode.selected_index==3
            and filters.mir_library_filter_grid.mir_library_status_field.mir_library_status.selected_index==4
            and filters.mir_library_filter_grid.mir_library_sort_field.mir_library_sort.selected_index==3,
            "rebuilding the filter grid must preserve every selected value")

          root = library.open(player, {tab="settings", settings_scope="options", settings_search=""})
          local view = storage.mir_library.players[1]
          local selected_setting = view.setting_selected
          assert(view.settings_scope == "options" and selected_setting ~= nil)
          local settings = root["mir_library_tabs"]["mir_library_settings_content"]["mir_library_settings_dynamic"]
          assert(settings.column_count == 2)
          player.display_resolution = {width=480,height=400}
          root = library.open(player, {tab="settings"})
          view = storage.mir_library.players[1]
          assert(view.settings_scope == "options" and view.settings_query == ""
            and view.setting_selected == selected_setting,
            "narrow-layout reconstruction must preserve saved settings scope, query and selection")
          settings = root["mir_library_tabs"]["mir_library_settings_content"]["mir_library_settings_dynamic"]
          assert(settings.column_count == 1,
            "the settings detail table must be recreated as a stacked layout on a narrow display")

          root = library.open(player, {tab="availability"})
          assert(root == player.gui.screen["mir_research_browser"])
          assert(research_content(root).type == "scroll-pane",
            "a narrow single-column view must use a scroll pane without changing its column count")
        ''')

    def test_hide_show_and_restore_actions_are_personal_and_keep_native_research_unchanged(self):
        self.lua.execute(r'''
          boot()
          local model = require("presentation.library_model")
          local original_rows = model.rows
          model.rows = function(force, declarations, view, labels, context)
            local rows, visible = original_rows(force, declarations, view, labels, context), {}
            for _, row in ipairs(rows) do
              row.hidden = view.hidden[row.id] == true
              if (view.visibility == 1 and not row.hidden) or (view.visibility == 2 and row.hidden) then
                visible[#visible + 1] = row
              end
            end
            return visible
          end
          local queue, level = player.force.research_queue, gear.level
          local root = library.open(player, {selected=gear.name})
          local content = research_content(root)
          assert(content["mir_library_list_pane"]["mir_library_actions"]["mir_library_hide"].sprite == "utility/collapse")
          library.on_gui_click({player_index=1, element=content["mir_library_list_pane"]["mir_library_actions"]["mir_library_hide"]})
          assert(storage.mir_library.players[1].hidden[gear.name] == true)
          assert(#content["mir_library_list_pane"]["mir_library_results"].items == 0)
          assert(player.force.research_queue == queue and gear.level == level)

          local filters = research_filters(root)
          filters["mir_library_filter_grid"]["mir_library_visibility_field"]["mir_library_visibility"].selected_index = 2
          library.on_gui_selection_state_changed({player_index=1, element=filters["mir_library_filter_grid"]["mir_library_visibility_field"]["mir_library_visibility"]})
          assert(content["mir_library_list_pane"]["mir_library_results"].selected_index == 1)
          assert(content["mir_library_list_pane"]["mir_library_actions"]["mir_library_hide"].sprite == "utility/expand"
            and content["mir_library_list_pane"]["mir_library_actions"]["mir_library_hide"].tooltip[1] == "mir-browser.show-tooltip")
          library.on_gui_click({player_index=1, element=content["mir_library_list_pane"]["mir_library_actions"]["mir_library_hide"]})
          assert(storage.mir_library.players[1].hidden[gear.name] == nil
            and storage.mir_library.players[1].visibility == 1)
          assert(#content["mir_library_list_pane"]["mir_library_results"].items == 1 and content["mir_library_list_pane"]["mir_library_results"].selected_index == 1)

          library.on_gui_click({player_index=1, element=content["mir_library_list_pane"]["mir_library_actions"]["mir_library_hide"]})
          filters["mir_library_filter_grid"]["mir_library_visibility_field"]["mir_library_visibility"].selected_index = 2
          library.on_gui_selection_state_changed({player_index=1, element=filters["mir_library_filter_grid"]["mir_library_visibility_field"]["mir_library_visibility"]})
          library.on_gui_click({player_index=1, element=content["mir_library_list_pane"]["mir_library_actions"]["mir_library_show_hidden"]})
          assert(next(storage.mir_library.players[1].hidden) == nil
            and storage.mir_library.players[1].visibility == 1)
          assert(player.force.research_queue == queue and gear.level == level)
        ''')

    def test_two_players_reject_malformed_hidden_replacements_without_changing_views_or_research(self):
        self.lua.execute(r'''
          package.preload["presentation.library_model"] = nil
          package.loaded["presentation.library_model"] = nil
          boot()
          local peer = {valid=true, index=2, name="Bob", locale="de", connected=true,
            force=player.force, gui={screen=gui_container(nil)},
            display_resolution=player.display_resolution, display_scale=1}
          game.get_player = function(index) return index==1 and player or index==2 and peer or nil end

          -- Preserve the old fixture's full active-force witness rather than
          -- treating unchanged levels alone as unchanged native research.
          gear.saved_progress, foreign.saved_progress = .125, .25
          local function snapshot()
            local force, parts = player.force, {}
            local names = {}; for name in pairs(force.technologies) do names[#names+1]=name end
            table.sort(names)
            for _, name in ipairs(names) do
              local tech=force.technologies[name]
              for _, key in ipairs({"name","level","researched","enabled","visible_when_disabled","saved_progress"}) do
                parts[#parts+1]=name..":"..key.."="..tostring(tech[key])
              end
            end
            parts[#parts+1]="current="..force.current_research.name
            parts[#parts+1]="progress="..force.research_progress
            for index, tech in ipairs(force.research_queue) do parts[#parts+1]=index.."="..tech.name end
            return table.concat(parts,"|")
          end
          local native_before = snapshot()
          local root_a=library.open(player,{family="all",mode=1,hidden={gear.name},selected=foreign.name})
          local root_b=library.open(peer,{family="all",mode=3,hidden={},selected=gear.name})
          local function assert_views()
            local a,b=storage.mir_library.players[1],storage.mir_library.players[2]
            assert(a~=b and a.hidden~=b.hidden and a.mode==1 and b.mode==3,
              "players sharing a force must retain distinct personal views and hidden tables")
            assert(a.hidden[gear.name] and not a.hidden[foreign.name] and next(b.hidden)==nil,
              "invalid replacement or another player's action changed personal hidden choices")
            local ca,cb=research_content(root_a),research_content(root_b)
            assert(#ca.mir_library_list_pane.mir_library_results.items==1
              and ca.mir_library_list_pane.mir_library_results.items[1][3]==foreign.localised_name
              and a.selected==foreign.name and ca.mir_library_list_pane.mir_library_actions.mir_library_hide.sprite=="utility/collapse",
              "malformed hidden replacement changed the prior visible selection or action")
            assert(#cb.mir_library_list_pane.mir_library_results.items==1
              and cb.mir_library_list_pane.mir_library_results.items[1][3]==gear.localised_name
              and b.selected==gear.name and cb.mir_library_list_pane.mir_library_actions.mir_library_hide.sprite=="utility/collapse")
            assert(snapshot()==native_before,"Library personal views changed active native research")
          end
          assert_views()
          -- These three literal invalid payloads come from the historical
          -- personal-continuity fixture, independently of current validation.
          for _, invalid in ipairs({{[2]=gear.name},{gear.name,gear.name},{"no-such-technology"}}) do
            root_a=library.open(player,{hidden=invalid})
            assert_views()
          end

          library.open(player,{hidden={}})
          assert(next(storage.mir_library.players[1].hidden)==nil
            and #research_content(root_a).mir_library_list_pane.mir_library_results.items==2,
            "a valid empty replacement must actually clear the personal hidden list")
          root_a=library.open(player,{hidden={gear.name},selected=foreign.name})
          assert_views()
          -- Host reconstruction is a control, not a real save/reload result.
          library.on_load()
          root_a=library.open(player); root_b=library.open(peer)
          assert_views()
        ''')

    def test_limited_discovery_warning_is_personal_retained_and_uses_the_existing_count(self):
        self.lua.execute(r'''
          package.preload["presentation.library_model"] = nil
          package.loaded["presentation.library_model"] = nil
          boot()
          prototypes={recipe={},item={},fluid={}}
          gear.prototype.effects={}
          for index=1,129 do
            local id="recipe-"..index
            gear.prototype.effects[index]={type="unlock-recipe",recipe=id}
            prototypes.recipe[id]={localised_name=id,products={}}
          end
          local queue,current,progress=player.force.research_queue,player.force.current_research,player.force.research_progress
          local root=library.open(player,{selected=gear.name})
          local query=research_filters(root).mir_library_query
          local function indicator(frame)
            local content=research_content(frame)
            return content.mir_library_list_pane.mir_library_count
          end
          assert(indicator(root).tooltip and indicator(root).tooltip[1]=="mir-browser.discovery-limited",
            "limited localized discovery must warn on the existing result count")
          local request=player.translation_requests[1].id
          local fields={gear.localised_name}; for index=1,128 do fields[#fields+1]="recipe-"..index end
          library.on_string_translated{player_index=1,id=request,translated=true,result=table.concat(fields,"\31")}
          assert(indicator(root).tooltip[1]=="mir-browser.discovery-limited")
          assert(root==player.gui.screen.mir_research_browser and query==research_filters(root).mir_library_query)

          local peer={valid=true,index=2,name="Bob",locale="de",connected=true,force=player.force,
            gui={screen=gui_container(nil)},display_resolution=player.display_resolution,display_scale=1}
          game.get_player=function(index)return index==1 and player or index==2 and peer or nil end
          local peer_root=library.open(peer,{family="external"})
          assert(indicator(peer_root).tooltip==nil,"one player's bounded discovery warned an unrelated peer view")
          local working=storage.mir_library.translations.working[1].cache
          local epoch=storage.mir_library.translations.next_epoch
          package.loaded["runtime.library"]=nil
          library=require("runtime.library")
          local available_game=game;game=nil;library.on_load();game=available_game
          assert(storage.mir_library.translations.working[1].cache==working
            and storage.mir_library.translations.next_epoch==epoch,
            "cold-load reconnection changed durable discovery work")
          root=library.open(player)
          assert(#player.translation_requests==1 and indicator(root).tooltip[1]=="mir-browser.discovery-limited",
            "cold-load lost settled discovery limits or issued duplicate requests")
          player.display_resolution={width=480,height=400}
          root=library.open(player)
          assert(research_content(root).mir_library_list_pane.mir_library_count.tooltip[1]=="mir-browser.discovery-limited",
            "narrow layout lost the count warning")
          assert(indicator(peer_root).tooltip==nil)
          library.close(player);gear.prototype.effects={}
          root=library.open(player)
          assert(indicator(root).tooltip==nil,"a new complete discovery scope kept an old warning")
          assert(player.force.research_queue==queue and player.force.current_research==current
            and player.force.research_progress==progress and gear.level==3 and gear.enabled==false)
        ''')

    def test_actual_discovery_transport_and_callback_failures_warn_without_changing_research(self):
        self.lua.execute(r'''
          for _,opponent in ipairs({"transport","failed-callback","partial-composition"}) do
            boot()
            prototypes={recipe={casting={localised_name="Casting",products={{type="item",name="gold"}}}},
              item={gold={localised_name="Gold"}},fluid={}}
            gear.prototype.effects={{type="unlock-recipe",recipe="casting"}}
            if opponent=="transport" then player.request_translation=function()error("native transport refusal")end end
            local queue,current,progress=player.force.research_queue,player.force.current_research,player.force.research_progress
            local root=library.open(player)
            if opponent~="transport" then
              library.on_string_translated{player_index=1,id=player.translation_requests[1].id,
                translated=opponent~="failed-callback",result="Gear\31Casting"}
            end
            local content=research_content(root)
            local count=content.mir_library_list_pane.mir_library_count
            assert(count.tooltip and count.tooltip[1]=="mir-browser.discovery-limited",
              "actual host lost discovery failure metadata: "..opponent)
            local ledger=storage.mir_library.translations
            assert(ledger.active[1]==nil and ledger.working[1].cache.labels[gear.name]==nil,
              "failed discovery kept a native slot or published partial text")
            assert(player.force.research_queue==queue and player.force.current_research==current
              and player.force.research_progress==progress and gear.level==3 and gear.enabled==false)
          end
        ''')

    def test_older_discovery_cache_renews_only_on_open_and_retains_issued_request_rights(self):
        self.lua.execute(r'''
          boot()
          prototypes={recipe={casting={localised_name="Casting",products={}}},item={},fluid={}}
          gear.prototype.effects={{type="unlock-recipe",recipe="casting"}}
          local root=library.open(player)
          local ledger=storage.mir_library.translations
          local cache=ledger.working[1].cache
          -- Exact pre-correction working-cache shape: the issued ledger has
          -- no new fields, while derived work lacks discovery coverage data.
          cache.discovery_subjects,cache.discovery_limited=nil,nil
          local old_epoch,old_generation=ledger.next_epoch,cache.generation
          local first=player.translation_requests[1].id
          gear.prototype.effects={}
          package.loaded["runtime.library"]=nil;library=require("runtime.library")
          local available_game=game;game=nil;library.on_load();game=available_game
          assert(cache.discovery_subjects==nil and cache.discovery_limited==nil
            and cache.generation==old_generation and ledger.next_epoch==old_epoch
            and #ledger.active[1].pending==1,"on_load migrated older discovery work")
          root=library.open(player)
          assert(ledger.next_epoch==old_epoch+1 and cache.generation==old_generation+1
            and #player.translation_requests==2 and #ledger.active[1].pending==2,
            "valid open did not renew derived coverage while retaining the old issued slot")
          local allowed={request_id=true,key=true,scope=true,cache_generation=true,requested_tick=true}
          for _,pending in ipairs(ledger.active[1].pending) do
            local fields=0
            for key in pairs(pending) do assert(allowed[key],"discovery metadata changed the issued-ID ledger");fields=fields+1 end
            assert(fields==5)
          end
          library.on_string_translated{player_index=1,id=first,translated=true,result="invalid old composition"}
          assert(#ledger.active[1].pending==1)
          local content=research_content(root)
          local count=content.mir_library_list_pane.mir_library_count
          assert(count.tooltip==nil,"an old-scope discovery callback contaminated the renewed view")
          library.on_string_translated{player_index=1,id=player.translation_requests[2].id,
            translated=true,result="Complete current caption"}
          assert(ledger.active[1]==nil and cache.labels[gear.name]=="Complete current caption")
        ''')

    def test_unknown_saved_discovery_metadata_is_preserved_without_another_native_window(self):
        self.lua.execute(r'''
          boot()
          library.open(player)
          local ledger=storage.mir_library.translations
          local saved=ledger.working[1]
          saved.cache.discovery_limited="unknown-future-shape"
          local pending,epoch=ledger.active[1],ledger.next_epoch
          package.loaded["runtime.library"]=nil;library=require("runtime.library")
          local available_game=game;game=nil;library.on_load();game=available_game
          library.open(player)
          assert(ledger.working[1]==saved and saved.cache.discovery_limited=="unknown-future-shape"
            and ledger.active[1]==pending and ledger.next_epoch==epoch,
            "unrecognized saved discovery metadata or its issued rights were replaced")
          assert(#player.translation_requests==1,"unknown working metadata opened a second request window")
        ''')

    def test_pure_prototype_constructor_preserves_published_shortcut_identity(self):
        self.lua.globals().prototype_source = (ROOT / "source/presentation/shortcut.lua").as_posix()
        self.lua.execute('''
          local presentation = assert(loadfile(prototype_source))()
          local base = presentation.research_library_shortcut(false)
          assert(base.type == "shortcut" and base.name == "mir-research-browser")
          assert(base.action == "lua" and base.toggleable and base.order == "z[more-infinite-research]-a[research-browser]")
          assert(base.icon == "__base__/graphics/icons/lab.png" and base.icon_size == 64)
          local space_age = presentation.research_library_shortcut(true)
          assert(space_age.icon == "__space-age__/graphics/technology/research-productivity.png" and space_age.icon_size == 256)
          assert(base ~= space_age and base.small_icon == base.icon and space_age.small_icon == space_age.icon)
        ''')

    def test_all_shipped_locales_cover_the_recovered_library_tab_surface(self):
        required = {
            "availability", "availability-empty", "configuration-source", "count", "effective-values",
            "help", "help-summary", "productivity-increment", "queue-empty", "queue-tab",
            "not-added", "productivity-current-cap", "productivity-current-cap-range",
            "no-next-benefit", "live-detail-unavailable",
            "report-options", "report-settings", "report-omissions", "report-preview", "report-select", "report-local",
            "debug-refresh", "discovery-limited",
            "search-settings", "hide", "show", "show-hidden", "inspect-settings", "hide-tooltip",
            "show-tooltip", "layout-smaller",
            "layout-larger", "layout-reset",
            "science-ingredient", "scope-startup", "setting-off", "setting-on", "setting-provenance",
            "settings", "settings-count", "settings-empty", "settings-scope-options",
            "settings-scope-research", "source-direct", "source-mirset1", "source-default",
            "export-compact-tooltip", "profile-priority", "setting-cost-base",
        }
        locales = sorted((ROOT / "source/locale").glob("*/mir-library.cfg"))
        self.assertEqual(len(locales), 50)
        for path in locales:
            strings = dict(line.split("=", 1) for line in path.read_text(encoding="utf-8").splitlines()
                           if line and not line.startswith((";", "#", "[")) and "=" in line)
            self.assertTrue(required <= strings.keys(), path)
            # A change to the setting prototype itself can flag existing saves.
            # Keep the same explanation in the startup and runtime locale files.
            startup = (path.parent / "more-infinite-research.cfg").read_text(encoding="utf-8")
            help_text = next(line for line in startup.splitlines()
                             if line.startswith("mir-settings-profile-import=") and "/mir-settings-export" in line)
            self.assertIn(strings["profile-priority"], help_text, path)
            self.assertIn("false", strings["profile-priority"], path)
            self.assertIn("0", strings["profile-priority"], path)

    def test_en_and_de_localize_the_authored_availability_reasons(self):
        required = {
            "availability-entry", "availability-requires-space-age", "availability-native-research-productivity",
            "availability-not-available-in-bob-angel-profile", "availability-not-available-in-bobtech-angel-profile",
        }
        for language in ("en", "de"):
            path = ROOT / "source/locale" / language / "mir-library.cfg"
            keys = {line.split("=", 1)[0] for line in path.read_text(encoding="utf-8").splitlines()
                    if line and not line.startswith((";", "#", "[")) and "=" in line}
            self.assertTrue(required <= keys, path)
            names = ROOT / "source/locale" / language / "more-infinite-research.cfg"
            name_keys = {line.split("=", 1)[0] for line in names.read_text(encoding="utf-8").splitlines()
                         if line and not line.startswith((";", "#", "[")) and "=" in line}
            self.assertTrue({
                "more-infinite-research.research_agricultural_growth_speed",
                "more-infinite-research.research_spoilage_preservation",
                "more-infinite-research.research_lab_productivity",
            } <= name_keys, names)

    def test_availability_mode_searches_authored_rows_without_native_actions(self):
        self.lua.execute(r'''
          package.preload["presentation.library_model"] = nil
          package.loaded["presentation.library_model"] = nil
          script = {active_mods = {}}
          boot()
          local native_queue, native_current, native_progress = player.force.research_queue,
            player.force.current_research, player.force.research_progress

          local root = library.open(player, {tab = "availability"})
          assert(availability_entries(root)["mir_library_availability_1"] ~= nil and availability_entries(root)["mir_library_availability_2"] ~= nil
            and availability_entries(root)["mir_library_availability_empty"] == nil)
          local query = research_filters(root)["mir_library_query"]
          query.text = "spoilage-preservation"
          library.on_gui_text_changed({player_index = 1, element = query})
          assert(availability_entries(root)["mir_library_availability_1"].caption[2][1]
              == "technology-name.more-infinite-research.research_spoilage_preservation"
            and availability_entries(root)["mir_library_availability_2"] == nil)

          script.active_mods = {["space-age"] = "2.1.23"}
          query.text = ""
          library.on_gui_text_changed({player_index = 1, element = query})
          assert(availability_entries(root)["mir_library_availability_empty"] ~= nil,
            "Space Age must not show the two requires-Space-Age rows")

          local owner = {valid = true, prototype = {effects = {
            {type = "laboratory-productivity", modifier = .1}
          }}}
          player.force.technologies["research-productivity"] = owner
          library.open(player, {tab = "availability", query = "lab"})
          assert(availability_entries(root)["mir_library_availability_1"].caption[2][1]
              == "technology-name.more-infinite-research.research_lab_productivity"
            and availability_entries(root)["mir_library_availability_1"].caption[3][1]
              == "mir-browser.availability-native-research-productivity")

          owner.prototype.effects[1].modifier = .1001
          library.open(player, {tab = "availability", query = ""})
          assert(availability_entries(root)["mir_library_availability_empty"] ~= nil
            and availability_entries(root)["mir_library_availability_1"] == nil,
            "a malformed named native owner must not produce an explanation")
          assert(player.force.research_queue == native_queue and player.force.current_research == native_current
            and player.force.research_progress == native_progress and gear.level == 3 and gear.enabled == false)
        ''')

    def test_availability_searches_localized_names_and_reuses_resolved_labels(self):
        self.lua.execute(r'''
          package.preload["presentation.library_model"] = nil
          package.loaded["presentation.library_model"] = nil
          script = {active_mods = {}}
          boot()
          player.locale = "de"
          local queue, current, progress = player.force.research_queue,
            player.force.current_research, player.force.research_progress
          local name_prefix = "technology-name.more-infinite-research."
          local agriculture = name_prefix .. "research_agricultural_growth_speed"
          local spoilage = name_prefix .. "research_spoilage_preservation"
          local german = {[agriculture]="Wachstumsgeschwindigkeit der Landwirtschaft",
            [spoilage]="Schutz vor Verderb"}

          local root = library.open(player, {tab="availability"})
          assert(#player.translation_requests == 0)
          local query = research_filters(root).mir_library_query
          local function search(typed)
            query.text = typed
            library.on_gui_text_changed({player_index=1, element=query})
            assert(query.text == typed)
          end
          local function result()
            local entries = availability_entries(root)
            return #entries.children == 1 and entries.mir_library_availability_1
          end

          search("landwirtschaft")
          assert(#player.translation_requests == 2, "translate just the two visible availability families")
          assert(not availability_entries(root).mir_library_availability_empty, "pending search is not an empty result")
          local seen = {}
          for index = 1, 2 do
            local request = player.translation_requests[index]
            local key = request.localised[1]
            assert(german[key] and not seen[key], "unexpected translation request: " .. tostring(key))
            seen[key] = true
            library.on_string_translated({player_index=1, id=request.id, translated=true, result=german[key]})
          end
          assert(result().caption[2][1] == agriculture)
          search("VERDERB")
          assert(result().caption[2][1] == spoilage)
          search("spoilage-preservation")
          assert(result().caption[2][1] == spoilage)
          search("ein nicht vorhandener Eintrag")
          assert(availability_entries(root).mir_library_availability_empty.valid)
          assert(#player.translation_requests == 2, "the same families must reuse settled labels")
          assert(player.force.research_queue == queue and player.force.current_research == current
            and player.force.research_progress == progress and gear.level == 3 and not gear.enabled)
        ''')

    def test_availability_disregards_a_reply_for_a_family_that_has_become_available(self):
        self.lua.execute(r'''
          package.preload["presentation.library_model"] = nil
          package.loaded["presentation.library_model"] = nil
          script = {active_mods = {}}
          boot()
          player.locale = "de"
          local root = library.open(player, {tab="availability", query="Landwirtschaft"})
          local requests = player.translation_requests
          assert(#requests == 2)
          local name_prefix = "technology-name.more-infinite-research."
          assert(requests[1].localised[1] == name_prefix .. "research_agricultural_growth_speed")
          player.force.technologies["recipe-prod-research_agricultural_growth_speed-1"] = {valid=true}
          library.open(player)
          assert(#requests == 3 and requests[3].localised[1] == name_prefix .. "research_spoilage_preservation")

          library.on_string_translated({player_index=1,id=requests[1].id,translated=true,
            result="Wachstumsgeschwindigkeit der Landwirtschaft"})
          library.on_string_translated({player_index=1,id=requests[2].id,translated=true,result="Landwirtschaft"})
          local entries = availability_entries(root)
          assert(#entries.children == 0, "a former request must not publish into the changed list: "
            .. tostring(entries.children[1] and entries.children[1].name))
          library.on_string_translated({player_index=1,id=requests[3].id,translated=true,result="Schutz vor Verderb"})
          assert(availability_entries(root).mir_library_availability_empty.valid)
          assert(#requests == 3)
        ''')

    def test_availability_normalizes_detached_query_and_preserves_typed_text(self):
        self.lua.execute(r'''
          package.preload["presentation.library_model"] = nil
          package.loaded["presentation.library_model"] = nil
          script = {active_mods = {["space-age"] = "2.1.23"}}
          boot()
          player.force.technologies["research-productivity"] = {
            valid = true, prototype = {effects = {
              {type = "laboratory-productivity", modifier = .1}
            }}
          }
          local queue, current, progress = player.force.research_queue,
            player.force.current_research, player.force.research_progress
          for _, typed in ipairs{"  NATIVE--RESEARCH_PRODUCTIVITY  ",
              "native  research__productivity"} do
            local root = library.open(player, {tab="availability", query=typed})
            local entries = availability_entries(root)
            assert(entries.mir_library_availability_1 ~= nil
              and entries.mir_library_availability_empty == nil,
              "Availability lost canonical whitespace/separator matching")
            assert(storage.mir_library.players[1].query == typed
              and research_filters(root).mir_library_query.text == typed,
              "Availability canonicalization rewrote typed query bytes")
            library.close(player)
            root = library.open(player)
            assert(availability_entries(root).mir_library_availability_1 ~= nil
              and storage.mir_library.players[1].query == typed,
              "Availability query did not survive reopen")
          end
          assert(player.force.research_queue == queue and player.force.current_research == current
            and player.force.research_progress == progress,
            "Availability matching changed native research work")
        ''')

    def test_availability_uses_parse_time_effective_streams_without_profile_resolution_on_refresh(self):
        self.lua.execute(r'''
          local loads, rows_calls = 0, 0
          local streams = {research_material_lead = {enabled = false}}
          package.preload["runtime.configuration"] = function()
            loads = loads + 1
            return {streams = streams}
          end
          require("presentation.availability").rows = function(active_mods, selected_target, force, query, supplied_streams)
            rows_calls = rows_calls + 1
            assert(supplied_streams == streams and supplied_streams.research_material_lead.enabled == false)
            return {}
          end
          package.loaded["runtime.configuration"] = nil
          boot()

          local root = library.open(player, {tab = "availability"})
          local query = research_filters(root)["mir_library_query"]
          query.text = "lead"
          library.on_gui_text_changed({player_index = 1, element = query})
          assert(loads == 1 and rows_calls >= 2,
            "Availability must reuse one parse-time effective configuration across refreshes")
        ''')

    def test_default_closed_then_query_selection_location_native_navigation_and_reload_rebuild(self):
        self.lua.execute('''
          boot()
          library.on_init(); library.on_configuration_changed(); library.on_load()
          assert(next(storage) == nil and library.subscription_needs() == false)
          library.on_lua_shortcut({prototype_name = "mir-research-browser", player_index = 1})
          local root = player.gui.screen["mir_research_browser"]
          assert(root and player.shortcut_name == "mir-research-browser" and player.shortcut_toggled)
          assert(storage.mir_library.schema == 1 and storage.mir_library.players[1].query == ""
            and storage.mir_library.players[1].status == 1)
          library.on_gui_location_changed({player_index = 1, element = root,})
          root.location = {x = 91, y = 44}
          library.on_gui_location_changed({player_index = 1, element = root})
          local original_root = root
          local query = research_filters(root)["mir_library_query"]
          local original_query = query
          query.text = "gear"
          library.on_gui_text_changed({player_index = 1, element = query})
          root = player.gui.screen["mir_research_browser"]
          assert(root == original_root and research_filters(root)["mir_library_query"] == original_query)
          query.text = "gear wheel"
          library.on_gui_text_changed({player_index = 1, element = query})
          root = player.gui.screen["mir_research_browser"]
          assert(root == original_root and research_filters(root)["mir_library_query"] == original_query)
          local rows = research_content(root)["mir_library_list_pane"]["mir_library_results"]
          assert(#rows.items == 1 and rows.items[1][3] == "Iron gear wheel productivity")
          rows.selected_index = 1
          library.on_gui_selection_state_changed({player_index = 1, element = rows})
          root = player.gui.screen["mir_research_browser"]
          local state = storage.mir_library.players[1]
          assert(state.query == "gear wheel" and state.selected == gear.name and state.scroll == 1)
          assert(research_content(root)["mir_library_list_pane"]["mir_library_actions"]["mir_library_open_native"].sprite
            == "utility/side_menu_technology_icon")
          assert(state.location.x == 91 and state.location.y == 44)
          local before = storage.mir_library
          library.on_load()
          assert(storage.mir_library == before)
          library.on_gui_click({player_index = 1, element = research_content(root)["mir_library_list_pane"]["mir_library_actions"]["mir_library_open_native"]})
          assert(player.opened_technology == gear and player.gui.screen["mir_research_browser"] == nil)
          assert(not player.shortcut_toggled)
          library.open(player)
          root = player.gui.screen["mir_research_browser"]
          assert(root.location.x == 91 and root.location.y == 44)
          assert(research_content(root)["mir_library_list_pane"]["mir_library_results"].scrolled_to.index == 1)
          library.on_gui_click({player_index = 1, element = research_content(root)["mir_library_list_pane"]["mir_library_actions"]["mir_library_close"]})
          assert(player.gui.screen["mir_research_browser"] == nil and not player.shortcut_toggled)
        ''')

    def test_reopened_research_scroll_follows_the_selected_technology_after_reordering(self):
        self.lua.execute('''
          boot()
          local gear_row = {id=gear.name, name=gear.localised_name, family="mir"}
          local other_row = {id=foreign.name, name=foreign.localised_name, family="mir"}
          library_declarations = {other_row, gear_row}
          local function result_list(root)
            return research_content(root).mir_library_list_pane.mir_library_results
          end
          local results = result_list(library.open(player))
          assert(#results.items == 2 and results.items[2][2] == "[img=technology/" .. gear.name .. "] ")
          results.selected_index = 2
          library.on_gui_selection_state_changed({player_index=1, element=results})
          assert(storage.mir_library.players[1].selected == gear.name)
          assert(storage.mir_library.players[1].scroll == 2)
          library.close(player)

          local saved_view = storage.mir_library.players[1]
          local queue = player.force.research_queue
          library_declarations = {gear_row, other_row}
          package.loaded["runtime.library"] = nil
          library = require("runtime.library")
          library.on_load()
          assert(storage.mir_library.players[1] == saved_view)
          results = result_list(library.open(player))
          assert(results.selected_index == 1 and results.items[1][2] == "[img=technology/" .. gear.name .. "] ")
          assert(results.scrolled_to.index == 1, "reopened view must scroll to the selected technology's new row")

          library.close(player)
          storage.mir_library.players[1].scroll_to_selection = nil
          results = result_list(library.open(player))
          assert(results.selected_index == 1 and results.scrolled_to.index == 2,
            "older saved numeric scroll positions remain valid")
          library.close(player)
          results = result_list(library.open(player, {selected=foreign.name}))
          assert(results.selected_index == 2 and results.scrolled_to.index == 2)
          assert(player.force.research_queue == queue and player.force.current_research == gear
            and player.force.research_progress == .5)
        ''')

    def test_filters_and_foreign_events_are_bounded(self):
        self.lua.execute('''
          boot()
          library.on_gui_text_changed({player_index = 1, element = {valid = true, name = "foreign", text = "nope"}})
          assert(next(storage) == nil)
          library.open(player)
          local root = player.gui.screen["mir_research_browser"]
          local family = research_filters(root)["mir_library_filter_grid"]["mir_library_family_field"]["mir_library_family"]
          family.selected_index = 2
          library.on_gui_selection_state_changed({player_index = 1, element = family})
          root = player.gui.screen["mir_research_browser"]
          assert(#research_content(root)["mir_library_list_pane"]["mir_library_results"].items == 1)
          library.on_player_removed({player_index = 1})
          assert(storage.mir_library.players[1] == nil)
        ''')

    def test_pre_player_removal_destroys_only_the_owned_library_before_player_state_is_retired(self):
        self.lua.execute('''
          boot()
          local root = library.open(player, {query = "gear"})
          assert(root.valid and storage.mir_library.players[1].open == true)
          library.on_pre_player_removed({player_index = 1})
          assert(not root.valid and player.gui.screen["mir_research_browser"] == nil,
            "the owned Library root must be destroyed while its player is still available")
          assert(storage.mir_library.players[1].open == false,
            "pre-removal must close the persisted view before the post-removal cleanup")
          library.on_player_removed({player_index = 1})
          assert(storage.mir_library.players[1] == nil,
            "post-removal must retire the removed player's Library state")
        ''')

    def test_completed_or_closed_player_keeps_peer_translation_maintenance_until_its_reply(self):
        self.lua.execute(r'''
          for _,order in ipairs({"reply-first","close-first"}) do
            boot()
            local peer={valid=true,index=2,name="Bob",locale="de",connected=true,force=player.force,
              gui={screen=gui_container(nil)},display_resolution=player.display_resolution,display_scale=1,
              translation_requests={}}
            peer.request_translation=function(payload)
              peer.translation_requests[#peer.translation_requests+1]={id=202,localised=payload}
              return 202
            end
            player.request_translation=function(payload)
              player.translation_requests[#player.translation_requests+1]={id=101,localised=payload}
              return 101
            end
            game.get_player=function(index)return index==1 and player or index==2 and peer or nil end
            route_native_events(false,false,{on_string_translated=14})
            local open=remote.interfaces["more-infinite-research-browser"].open
            assert(open(1) and open(2))
            local first=player.gui.screen.mir_research_browser
            local second=peer.gui.screen.mir_research_browser
            local query=research_filters(second).mir_library_query
            local queue,current,progress=player.force.research_queue,player.force.current_research,player.force.research_progress
            local ledger=storage.mir_library.translations
            local peer_cache=ledger.working[2].cache
            local peer_pending=ledger.active[2].pending[1]
            assert(peer_pending.request_id==202 and #player.translation_requests==1
              and #peer.translation_requests==1)
            local reply=native_handlers.events[14]
            local close=native_handlers.events[defines.events.on_gui_closed]
            local function first_reply()
              reply{player_index=1,id=101,translated=true,result="First player caption"}
            end
            local function first_close()
              close{player_index=1,element=first}
            end
            if order=="reply-first" then first_reply();first_close()
            else first_close();first_reply() end

            assert(library.subscription_needs() and native_ticks[library.translation_maintenance_ticks]~=nil,
              "another player's issued translation must keep actual maintenance registered")
            assert(not first.valid and player.gui.screen.mir_research_browser==nil
              and ledger.active[1]==nil and ledger.working[1]==nil)
            assert(second.valid and peer.gui.screen.mir_research_browser==second
              and query==research_filters(second).mir_library_query and query.text=="",
              "completion/close replaced or edited the peer's owned view")
            assert(ledger.working[2].cache==peer_cache and ledger.active[2].pending[1].request_id==202
              and peer_cache.labels[gear.name]==nil and #peer.translation_requests==1,
              "completion/close consumed or relabelled the peer's issued work")
            reply{player_index=2,id=202,translated=true,result="Zahnrad des zweiten Spielers"}
            assert(not library.subscription_needs() and native_ticks[library.translation_maintenance_ticks]==nil,
              "the final peer callback must remove translation maintenance")
            assert(ledger.active[2]==nil and peer_cache.labels[gear.name]=="Zahnrad des zweiten Spielers")
            assert(research_content(second).mir_library_list_pane.mir_library_results.items[1][3]=="Zahnrad des zweiten Spielers"
              and second==peer.gui.screen.mir_research_browser and query==research_filters(second).mir_library_query)
            assert(player.force.research_queue==queue and player.force.current_research==current
              and player.force.research_progress==progress and gear.level==3 and gear.enabled==false)
          end
        ''')

    def test_translation_dispatch_is_open_connected_only_and_closed_callbacks_only_release(self):
        self.lua.execute('''
          boot()
          player.connected = false
          library.open(player)
          assert(#player.translation_requests == 0 and next(storage) == nil and library.subscription_needs() == false)
          library.close(player)

          player.connected = true
          library.open(player)
          assert(#player.translation_requests == 1 and library.subscription_needs())
          local gear_request = player.translation_requests[1].id
          library.close(player)
          assert(player.gui.screen["mir_research_browser"] == nil)
          library.on_translation_maintenance({tick = 1})
          assert(#player.translation_requests == 1 and library.subscription_needs())
          library.on_string_translated({player_index = 1, id = gear_request,
            translated = true, result = "Closed stale gear"})
          assert(library.subscription_needs() == false)
        ''')

    def test_base_literal_translation_names_reach_the_real_library_list_and_detail(self):
        self.lua.execute(r'''
          -- Factorio 2.1.23 Base has no item-name.electric-mining-drill.  The
          -- old emitted child therefore makes this native-like request double
          -- refuse eagerly before it can publish a Library label.
          local locale = {
            ["technology-name.more-infinite-research.research_mining_drill"] = "Erzförderer-Produktivität",
            ["technology-name.more-infinite-research.research_gears"] = "Eisenrad-Produktivität",
            ["item-name.iron-gear-wheel"] = "Eisenrad"
          }
          local function translate(value)
            if type(value) == "string" then
              if locale[value] ~= nil then return locale[value] end
              if string.find(value, "%-name%.") then
                error("unresolved F210 Base locale key: " .. value)
              end
              return value
            end
            assert(type(value) == "table" and type(value[1]) == "string", "invalid LocalisedString")
            local key = value[1]
            if key == "" then
              local parts = {}
              for index = 2, #value do parts[#parts + 1] = translate(value[index]) end
              return table.concat(parts)
            elseif key == "?" then
              for index = 2, #value do
                local ok, result = pcall(translate, value[index])
                if ok and result ~= "" then return result end
              end
              return ""
            end
            local text = assert(locale[key], "unresolved F210 Base locale key: " .. tostring(key))
            for index = 2, #value do
              local replacement = translate(value[index])
              text = string.gsub(text, "__" .. tostring(index - 1) .. "__", function() return replacement end)
            end
            return text
          end
          local old_shape = {
            "technology-name.more-infinite-research.research_mining_drill",
            {"item-name.electric-mining-drill"}
          }
          local old_ok, old_error = pcall(translate, old_shape)
          assert(not old_ok and string.find(old_error, "item-name.electric-mining-drill", 1, true),
            "the old unresolved child did not fail the native-like translator")

          -- Use the actual Base catalogue and data-stage constructor, then
          -- feed that emitted LocalisedString to the unmocked Library model.
          local modern_catalogue = require("compatibility.modern_catalogue")
          local definition
          for _, candidate in ipairs(modern_catalogue.select({}).definitions) do
            if candidate.key == "research_mining_drill" then definition = candidate; break end
          end
          assert(definition)
          local stream = {base_cost=8000, linear_increment=0, growth_factor=2,
            effect_percent=20, research_time=60, enabled=true}
          local emitted = require("research.modern").technology(definition,
            {options={}, streams={[definition.family]=stream}})
          assert(emitted.name == "recipe-prod-research_mining_drill-1"
            and #emitted.localised_name == 1
            and emitted.localised_name[1] == "technology-name.more-infinite-research.research_mining_drill")

          local gear_emitted = require("research.productivity").gears(stream)
          assert(gear_emitted.localised_name[2][1] == "item-name.iron-gear-wheel")
          package.preload["presentation.library_model"] = nil
          package.loaded["presentation.library_model"] = nil
          boot()
          local mining = {valid=true, name=emitted.name, level=1, researched=false, enabled=true,
            visible_when_disabled=true, localised_name=emitted.localised_name,
            prototype={max_level=4294967295, effects=emitted.effects}}
          gear = {valid=true, name=gear_emitted.name, level=1, researched=false, enabled=true,
            visible_when_disabled=true, localised_name=gear_emitted.localised_name,
            prototype={max_level=4294967295, effects=gear_emitted.effects}}
          player.force.technologies = {[mining.name]=mining, [gear.name]=gear}
          player.force.research_queue, player.force.current_research, player.force.research_progress = {},nil,0
          library_declarations = {
            {id=mining.name, family=definition.family, progression=1, native_order=definition.order,
              setting="ips-enable-" .. definition.family, cap_setting="ips-max-level-" .. definition.family,
              recipe="burner-mining-drill", locale_key=emitted.localised_name[1]},
            {id=gear.name, family="research_gears", progression=1, native_order="p[research_gears]",
              setting="ips-enable-research_gears", cap_setting="ips-max-level-research_gears",
              recipe="iron-gear-wheel", locale_key=gear_emitted.localised_name[1]}
          }
          player.request_translation = function(localised)
            local request = {id=player.next_translation_id + 1, localised=localised, result=translate(localised)}
            player.next_translation_id = request.id
            player.translation_requests[#player.translation_requests + 1] = request
            return request.id
          end
          local root = library.open(player, {selected=mining.name})
          assert(#player.translation_requests == 2)
          for _, request in ipairs(player.translation_requests) do
            library.on_string_translated({player_index=1, id=request.id, translated=true, result=request.result})
          end
          local content = research_content(root)
          local listed = content["mir_library_list_pane"]["mir_library_results"].items
          assert(#listed == 2 and (listed[1][3] == "Erzförderer-Produktivität" or listed[2][3] == "Erzförderer-Produktivität"))
          assert(listed[1][3] == "Eisenrad-Produktivität" or listed[2][3] == "Eisenrad-Produktivität",
            "the working gear LocalisedString regressed")
          assert(content["mir_library_detail"].mir_library_research_facts.mir_library_detail_heading["mir_library_detail_title"].caption == "Erzförderer-Produktivität")
        ''')

    def test_imported_finite_cap_keeps_zero_default_and_direct_provenance(self):
        # Accepted zero/direct/effective case from historical portable-core
        # blob 55be2847fae29855efac6a294887012827013eef.
        self.lua.execute(r'''
          package.preload["presentation.library_model"] = nil
          package.loaded["presentation.library_model"] = nil
          boot()
          local catalog = require("research.settings")
          local name = "ips-max-level-research_gears"
          assert(catalog.spec(name).default_value == 0)
          helpers = {encode_string=function(value) return value end,
            decode_string=function(value) return value end,
            json_to_table=function(value)
              assert(value == "finite-cap-profile")
              return {schema=1, kind="mir-settings-profile", settings={[name]=10}}
            end}
          settings.startup[name] = {value=0}
          settings.startup[catalog.import_setting_name] = {value="MIRSET1:finite-cap-profile"}
          local effective = catalog.effective_values(settings.startup, helpers)
          assert(effective[name] == 10, "valid zero direct/default cap blocked a finite imported value")
          library.set_cap_provider(function(force)
            assert(force == player.force)
            return {[gear.name]=effective[name]}
          end)
          local root = library.open(player, {selected=gear.name})
          local cap = research_content(root)["mir_library_detail"].mir_library_research_facts["mir_library_detail_cap"]
          assert(cap.caption[1] == "mir-browser.cap-finite" and cap.caption[2] == 10)
          library.open(player, {tab="settings", settings_scope="research", settings_search="research_gears"})
          local detail = root["mir_library_tabs"]["mir_library_settings_content"]
            ["mir_library_settings_dynamic"]["mir_library_settings_detail"]
          local value = detail.mir_library_settings_fields["mir_library_setting_" .. catalog.spec(name).field_index .. "_value"]
          assert(value.caption[1]=="mir-browser.setting-with-default" and value.caption[2] == "10"
            and value.tooltip[2][1] == "mir-browser.setting-unlimited"
            and value.tooltip[3][1] == "mir-browser.setting-unlimited"
            and value.tooltip[4][1] == "mir-browser.source-mirset1",
            "finite imported cap lost its valid zero default/direct provenance")
          assert(settings.startup[name].value == 0 and gear.level == 3 and gear.researched and not gear.enabled)
        ''')

    def test_localized_search_retains_selection_while_returning_tab_translations_arrive(self):
        self.lua.execute(r'''
          package.preload["presentation.library_model"] = nil
          package.loaded["presentation.library_model"] = nil
          boot()
          player.locale = "de"
          gear.localised_name = {"technology-name.fixture-robot-battery"}
          foreign.localised_name = {"technology-name.fixture-first-result"}
          library_declarations = {
            {id=foreign.name,name="Akku fallback",family="mir",finite=true,max_level=3}
          }
          -- A partial translated-search refresh can expose another matching
          -- row before the previously selected research's reply arrives.
          for index=1,7 do
            local id="unrelated-translation-"..index
            player.force.technologies[id]={valid=true,name=id,level=1,enabled=true,researched=false,
              visible_when_disabled=false,localised_name="Unrelated research",prototype={max_level=1}}
            library_declarations[#library_declarations+1]={id=id,name="Unrelated research",family="mir",finite=true,max_level=1}
          end
          library_declarations[#library_declarations+1]={id=gear.name,name="Robot battery",family="mir",finite=false,max_level="infinite"}
          local target_label="Arbeitsroboter Akkukapazität"
          local function translated(value)
            if type(value)=="string" then return value end
            if value[1]=="technology-name.fixture-robot-battery" then return target_label end
            if value[1]=="technology-name.fixture-first-result" then return "Akku fallback" end
            if value[1]=="?" then return translated(value[2]) end
            assert(value[1]=="")
            local result={}
            for index=2,#value do result[#result+1]=translated(value[index]) end
            return table.concat(result)
          end
          local function finish_requests(first,last)
            last=last or #player.translation_requests
            for index=first,last do
              local request=player.translation_requests[index]
              library.on_string_translated{player_index=1,id=request.id,translated=true,
                result=translated(request.localised)}
            end
          end
          local queue,current,progress=player.force.research_queue,player.force.current_research,player.force.research_progress
          local root=library.open(player,{selected=gear.name})
          finish_requests(1)
          library.open(player,{query="akku",selected=gear.name})
          assert(storage.mir_library.players[1].selected==gear.name)
          assert(#research_content(root).mir_library_list_pane.mir_library_results.items==2)
          local tabs=root.mir_library_tabs
          tabs.selected_tab_index=2
          library.on_gui_selected_tab_changed{player_index=1,element=tabs}
          local first=#player.translation_requests+1
          tabs.selected_tab_index=1
          library.on_gui_selected_tab_changed{player_index=1,element=tabs}
          assert(storage.mir_library.players[1].selected==gear.name,
            "returning before localized search is ready replaced the player's selected research")
          finish_requests(first,first+7)
          assert(#research_content(root).mir_library_list_pane.mir_library_results.items==1,
            "the partial refresh must expose the other matching research before the selected reply")
          assert(storage.mir_library.players[1].selected==gear.name,
            "a partial translation refresh replaced the player's selected research")
          finish_requests(first+8)
          assert(storage.mir_library.players[1].query=="akku" and storage.mir_library.players[1].selected==gear.name,
            "completed localized search did not retain the selected research")
          local list=research_content(root).mir_library_list_pane.mir_library_results
          assert(#list.items==2 and list.items[list.selected_index][3]=="Arbeitsroboter Akkukapazität")
          -- Once a completed search really excludes the former selection,
          -- choose its visible result rather than preserving stale focus.
          tabs.selected_tab_index=2
          library.on_gui_selected_tab_changed{player_index=1,element=tabs}
          first=#player.translation_requests+1
          target_label="Robot battery"
          tabs.selected_tab_index=1
          library.on_gui_selected_tab_changed{player_index=1,element=tabs}
          finish_requests(first)
          list=research_content(root).mir_library_list_pane.mir_library_results
          assert(#list.items==1 and list.selected_index==1 and storage.mir_library.players[1].selected==foreign.name,
            "a completed nonmatching search must still choose the visible research")
          assert(player.force.research_queue==queue and player.force.current_research==current
            and player.force.research_progress==progress and gear.level==3 and gear.researched and not gear.enabled)
        ''')

    def test_german_localized_search_casefolds_after_late_translation_and_reopen(self):
        self.lua.execute(r'''
          package.preload["presentation.library_model"] = nil
          package.loaded["presentation.library_model"] = nil
          local sharp_s = string.char(195, 159)
          local upper_a, lower_a = string.char(195, 132), string.char(195, 164)
          local upper_o, lower_o = string.char(195, 150), string.char(195, 182)
          local upper_u, lower_u = string.char(195, 156), string.char(195, 188)
          local normalizer_calls = {}
          helpers = {multilingual_to_lower = function(value)
            normalizer_calls[#normalizer_calls + 1] = value
            value = value:gsub(upper_a, lower_a):gsub(upper_o, lower_o):gsub(upper_u, lower_u)
            return (value:gsub("[A-Z]", function(letter) return string.char(string.byte(letter) + 32) end))
          end}
          local localized_label = "Fu" .. sharp_s .. " Gr" .. lower_o .. sharp_s .. "e "
            .. upper_a .. "rger " .. upper_u .. "bung"
          local uppercase_query = "GR" .. upper_o .. "SSE"
          boot()
          player.locale = "de"
          gear.localised_name = {"technology-name.fixture-german-library"}
          library_declarations = {
            {id=gear.name,name="Robot battery",family="mir",finite=false,max_level="infinite"}
          }
          local original_queue, original_current, original_progress = player.force.research_queue,
            player.force.current_research, player.force.research_progress
          local root = library.open(player, {query="FUSS", selected=gear.name})
          local function german_request(first)
            for index=first or 1,#player.translation_requests do
              local request = player.translation_requests[index]
              if type(request.localised) == "table"
                  and request.localised[1] == "technology-name.fixture-german-library" then
                return request
              end
            end
            return nil
          end
          local request = assert(german_request(), "localized row did not request its German label")
          assert(storage.mir_library.players[1].query == "FUSS"
            and #research_content(root).mir_library_list_pane.mir_library_results.items == 0,
            "the raw fallback must not masquerade as a translated German match")
          library.on_string_translated({player_index=1,id=request.id,translated=true,
            result=localized_label})
          local list = research_content(root).mir_library_list_pane.mir_library_results
          assert(#list.items == 1 and list.items[1][3] == localized_label,
            "a late German translation did not make its row discoverable")
          local query = research_filters(root).mir_library_query
          query.text = uppercase_query
          library.on_gui_text_changed({player_index=1,element=query})
          assert(#list.items == 1 and storage.mir_library.players[1].query == uppercase_query,
            "German uppercase query did not preserve its exact saved bytes")
          library.close(player)
          local first = #player.translation_requests + 1
          root = library.open(player)
          assert(storage.mir_library.players[1].query == uppercase_query
            and research_filters(root).mir_library_query.text == uppercase_query,
            "reopening lost the saved localized query")
          request = assert(german_request(first), "reopened localized row did not request its German label")
          library.on_string_translated({player_index=1,id=request.id,translated=true,
            result=localized_label})
          list = research_content(root).mir_library_list_pane.mir_library_results
          assert(#list.items == 1 and list.items[1][3] == localized_label,
            "saved German query did not match after its late reopen translation")
          assert(#normalizer_calls > 0, "Library rows did not call the injected native normalizer")
          assert(player.force.research_queue == original_queue and player.force.current_research == original_current
            and player.force.research_progress == original_progress and gear.level == 3 and gear.researched
            and not gear.enabled, "localized search changed native research state")
        ''')

    def test_search_without_native_translation_still_selects_a_visible_fallback(self):
        self.lua.execute(r'''
          package.preload["presentation.library_model"] = nil
          package.loaded["presentation.library_model"] = nil
          for case=1,2 do
            boot()
            if case==1 then player.request_translation=nil
            else player.request_translation=function() return nil end end
            local root=library.open(player,{family="all",query="foreign",selected=gear.name})
            local list=research_content(root).mir_library_list_pane.mir_library_results
            assert(#list.items==1 and list.selected_index==1 and storage.mir_library.players[1].selected==foreign.name,
              "an unavailable/refused translation API must not leave a raw search waiting for callbacks")
            assert(#player.translation_requests==0)
          end
        ''')

    def test_full_translation_callback_keeps_late_recipe_item_and_fluid_search_terms(self):
        # v4.7.3 research_browser_native_discovery_regressions.lua rejects the
        # original 1 KiB callback truncation; this is host coverage, not native input.
        self.lua.execute(r'''
          package.preload["presentation.library_model"] = nil
          package.loaded["presentation.library_model"] = nil
          boot()
          player.locale = "de"
          gear.localised_name = "Produktivitätsforschung"
          gear.prototype.effects = {{type="unlock-recipe", recipe="broad-recipe"}}
          prototypes = {
            recipe = {["broad-recipe"] = {
              localised_name=string.rep("Langes Rezept ", 100) .. "recipe-tail",
              products={{type="item", name="broad-item"}, {type="fluid", name="broad-fluid"}}
            }},
            item = {["broad-item"] = {localised_name="item-tail"}},
            fluid = {["broad-fluid"] = {localised_name="fluid-tail"}}
          }
          local function translated(value)
            if type(value) == "string" then return value end
            assert(type(value) == "table")
            if value[1] == "?" then return translated(value[2]) end
            assert(value[1] == "")
            local parts = {}
            for index=2,#value do parts[#parts+1] = translated(value[index]) end
            return table.concat(parts)
          end
          local native_queue, current = player.force.research_queue, player.force.current_research
          local root = library.open(player, {query="item-tail", selected=gear.name})
          local query = research_filters(root)["mir_library_query"]
          local request = player.translation_requests[1]
          assert(#player.translation_requests == 1)
          local payload = translated(request.localised)
          for _, term in ipairs({"recipe-tail", "item-tail", "fluid-tail"}) do
            assert(string.find(payload, term, 1, true) > 1024)
          end
          assert(#research_content(root)["mir_library_list_pane"]["mir_library_results"].items == 0)
          library.on_string_translated({player_index=1, id=request.id+999, translated=true, result=payload})
          assert(#research_content(root)["mir_library_list_pane"]["mir_library_results"].items == 0,
            "an unrelated callback published localized search data")
          library.on_string_translated({player_index=1, id=request.id, translated=true, result=payload})
          for _, term in ipairs({"recipe-tail", "item-tail", "fluid-tail"}) do
            query.text = term
            library.on_gui_text_changed({player_index=1, element=query})
            local listed = research_content(root)["mir_library_list_pane"]["mir_library_results"].items
            assert(#listed == 1 and listed[1][3] == "Produktivitätsforschung",
              "a late recipe/item/fluid term was lost through callback or refresh: " .. term)
            assert(player.gui.screen["mir_research_browser"] == root and root.valid
              and research_filters(root)["mir_library_query"] == query,
              "localized search rebuilt the owned window or query control")
          end
          assert(player.force.research_queue == native_queue and player.force.current_research == current
            and gear.level == 3 and gear.researched and not gear.enabled,
            "localized search changed native research state")
        ''')

    def test_all_view_scans_native_identities_once_and_family_change_invalidates_unissued_work(self):
        self.lua.execute('''
          boot()
          library.open(player)
          assert(#player.translation_requests == 1
            and player.translation_requests[1].localised == "Iron gear wheel productivity")
          local root = player.gui.screen["mir_research_browser"]
          local query = research_filters(root)["mir_library_query"]
          query.text = "gear"
          library.on_gui_text_changed({player_index = 1, element = query})
          assert(#player.translation_requests == 1)

          local family = research_filters(root)["mir_library_filter_grid"]["mir_library_family_field"]["mir_library_family"]
          family.selected_index = 2
          library.on_gui_selection_state_changed({player_index = 1, element = family})
          -- The first request remains a stale issued window; the all-family
          -- cache requests its current MIR row and actual foreign native row.
          assert(#player.translation_requests == 3)
          local old_id = player.translation_requests[1].id
          local all_gear = player.translation_requests[2].id
          local all_foreign = player.translation_requests[3].id
          library.on_string_translated({player_index = 1, id = old_id,
            translated = true, result = "old label"})
          library.on_string_translated({player_index = 1, id = all_gear,
            translated = true, result = "Gear translated"})
          library.on_string_translated({player_index = 1, id = all_foreign,
            translated = true, result = "Foreign translated"})
          root = player.gui.screen["mir_research_browser"]
          assert(research_content(root)["mir_library_list_pane"]["mir_library_results"].items[1][3] == "Gear translated")
        ''')

    def test_private_credit_holders_stay_out_of_library_selection_translation_and_native_open(self):
        self.lua.execute(r'''
          package.preload["presentation.library_model"] = nil
          package.loaded["presentation.library_model"] = nil
          local credits = {
            "mir-legacy-module-credit-speed-module",
            "mir-legacy-module-credit-productivity-module",
            "mir-legacy-module-credit-efficiency-module",
            "mir-legacy-cannon-credit-rocket-shooting-speed",
            "mir-native-credit-research_electric_shooting_speed-electric-positive",
            "zz-mir-native-credit-research_electric_shooting_speed-electric-negative",
            "mir-native-credit-research_electric_shooting_speed-tesla-positive",
            "zz-mir-native-credit-research_electric_shooting_speed-tesla-negative"
          }
          library_private_credit_ids = {}
          for _, id in ipairs(credits) do library_private_credit_ids[id] = true end
          boot()

          for index, id in ipairs(credits) do
            player.force.technologies[id] = {
              valid = true, name = id, level = index + 1, researched = true,
              enabled = false, visible_when_disabled = false, localised_name = "Private credit " .. index,
              prototype = {max_level = 4294967295}
            }
          end
          local original_queue = {credits[1], foreign.name, credits[2], gear.name, credits[3], credits[4]}
          player.force.research_queue, player.force.current_research, player.force.research_progress =
            original_queue, credits[1], .42
          local before_queue = {}
          for index, id in ipairs(original_queue) do before_queue[index] = id end
          local before_current, before_progress = player.force.current_research, player.force.research_progress

          local function assert_private_rows(root, label)
            local listed = {}
            for _, item in ipairs(research_content(root)["mir_library_list_pane"]["mir_library_results"].items) do listed[item[3]] = true end
            assert(listed[gear.localised_name] and listed[foreign.localised_name], label .. " dropped ordinary rows")
            for index, id in ipairs(credits) do
              assert(not listed[id] and not listed["Private credit " .. index], label .. " exposed private credit: " .. id)
            end
          end

          local root = library.open(player, {family = "all", selected = foreign.name})
          local view = storage.mir_library.players[1]
          assert(view.selected == foreign.name, "ordinary foreign selection was not retained")
          assert_private_rows(root, "no cap provider")
          assert(#player.translation_requests == 2,
            "private credit received a translation request")
          for _, request in ipairs(player.translation_requests) do
            for index = 1, #credits do
              assert(request.localised ~= "Private credit " .. index,
                "private credit translation was dispatched")
            end
          end

          library.set_cap_provider(function() error("unavailable cap provider") end)
          root = library.open(player)
          assert_private_rows(root, "failing cap provider")
          library.set_cap_provider(function() return "malformed caps" end)
          root = library.open(player)
          assert_private_rows(root, "malformed cap provider")
          library.set_cap_provider(function(force)
            assert(force == player.force)
            return {}
          end)
          root = library.open(player)
          assert_private_rows(root, "successful cap provider")

          library.open(player, {hidden = {foreign.name}})
          library.open(player, {selected = credits[1], hidden = {credits[2]}})
          view = storage.mir_library.players[1]
          assert(view.selected == foreign.name and view.hidden[foreign.name] == true
            and view.hidden[credits[2]] == nil,
            "private remote selection or hidden input replaced retained foreign state")

          root = library.open(player, {tab = "queue"})
          local queue_items = root["mir_library_tabs"]["mir_library_queue_content"]["mir_library_queue_list"].items
          assert(#queue_items == 2 and queue_items[1][3] == foreign.localised_name
            and queue_items[2][3] == gear.localised_name,
            "queue projection exposed private credit or changed ordinary native order")

          library.close(player)
          storage.mir_library.players[1].selected = credits[1]
          root = library.open(player, {tab = "research"})
          local actions = research_content(root)["mir_library_list_pane"]["mir_library_actions"]
          assert(storage.mir_library.players[1].selected == credits[1]
            and actions["mir_library_open_native"].enabled == false,
            "stale private selection was repaired or exposed as an openable row")
          library.on_gui_click({player_index = 1, element = actions["mir_library_open_native"]})
          assert(player.gui.screen["mir_research_browser"] == root and player.opened_technology == nil,
            "stale private selection opened native research or closed the Library")

          assert(player.force.research_queue == original_queue and #player.force.research_queue == #before_queue
            and player.force.current_research == before_current and player.force.research_progress == before_progress)
          for index, id in ipairs(before_queue) do
            assert(player.force.research_queue[index] == id, "Library changed native queue order")
          end
          for index, id in ipairs(credits) do
            local holder = player.force.technologies[id]
            assert(holder.level == index + 1 and holder.researched == true and holder.enabled == false,
              "Library changed private credit state")
          end
        ''')

    def test_all_view_native_translation_scan_is_bounded_before_request_dispatch(self):
        self.lua.execute('''
          boot()
          for index = 1, 30001 do
            local id = "native-" .. index
            player.force.technologies[id] = {valid = true, name = id, localised_name = id}
          end
          library.open(player, {family = "all"})
          assert(#player.translation_requests == 0 and library.subscription_needs() == false)
        ''')
    def test_translation_callback_checks_live_scope_and_discards_vanished_root(self):
        self.lua.execute('''
          boot()
          library.open(player)
          local id = player.translation_requests[1].id
          local root = player.gui.screen["mir_research_browser"]
          player.locale = "de"
          -- Native state may lead its locale-change event. The response frees
          -- the ID without applying the label to the stale cached scope.
          library.on_string_translated({player_index = 1, id = id,
            translated = true, result = "incorrect locale label"})
          assert(research_content(root)["mir_library_list_pane"]["mir_library_results"].items[1][3] == "Iron gear wheel productivity")
          assert(library.subscription_needs() == false)
          library.on_player_locale_changed({player_index = 1})
          assert(#player.translation_requests == 2)

          local locale_current = player.translation_requests[2].id
          player.force.index = 2
          library.on_string_translated({player_index = 1, id = locale_current,
            translated = true, result = "incorrect force label"})
          assert(research_content(root)["mir_library_list_pane"]["mir_library_results"].items[1][3] == "Iron gear wheel productivity")
          library.on_player_changed_force({player_index = 1})
          assert(#player.translation_requests == 3)

          local current = player.translation_requests[3].id
          root = player.gui.screen["mir_research_browser"]
          root.destroy()
          library.on_string_translated({player_index = 1, id = current,
            translated = true, result = "rootless label"})
          local view = storage.mir_library.players[1]
          local open, pending = library.native_subscription_needs()
          assert(player.gui.screen["mir_research_browser"] == nil and library.subscription_needs() == false)
          assert(view.open == false and view.refresh_pending == false and not open and not pending,
            "late rootless callback retained a native Library subscription")
        ''')

    def test_vanished_root_locale_and_force_invalidations_retire_native_view_flags(self):
        self.lua.execute('''
          boot()
          library.open(player)
          local root = player.gui.screen["mir_research_browser"]
          root.destroy()
          library.on_player_locale_changed({player_index = 1})
          library.on_player_changed_force({player_index = 1})
          local view = storage.mir_library.players[1]
          local open, pending = library.native_subscription_needs()
          assert(view.open == false and view.refresh_pending == false and not open and not pending,
            "rootless locale or force invalidation retained a native Library subscription")
          assert(#player.translation_requests == 1 and library.subscription_needs(),
            "invalidating a vanished root released its durable native request")
        ''')

    def test_malformed_translation_sidecar_and_active_window_are_preserved_without_new_requests(self):
        self.lua.execute('''
          boot()
          local unknown = {version = "future", retained = {request = 99}}
          storage.mir_library = {schema = 1, players = {}, translations = unknown}
          library.open(player)
          assert(storage.mir_library.translations == unknown and #player.translation_requests == 0)

          boot()
          local malformed = {pending = {{request_id = "not-a-native-id"}}}
          local ledger = {schema = 1, next_epoch = 0, active = {[1] = malformed}, retired = {}}
          storage.mir_library = {schema = 1, players = {}, translations = ledger}
          assert(not library.subscription_needs(), "an invalid issued window cannot drain")
          library.open(player)
          assert(storage.mir_library.translations == ledger and ledger.active[1] == malformed)
          assert(#player.translation_requests == 0 and not library.subscription_needs())
          library.on_translation_maintenance({tick = 1800})
          assert(ledger.active[1] == malformed and #player.translation_requests == 0)
        ''')

    def test_closed_translation_timer_stops_when_only_preserved_records_remain(self):
        self.lua.execute('''
          boot()
          library.open(player, {family = "all"})
          assert(#player.translation_requests == 2)
          library.close(player)
          local ledger = storage.mir_library.translations
          local invalid = {pending = {{request_id = "future-record"}}}
          local unaddressable = ledger.active[1]
          ledger.retired[2] = invalid
          ledger.active.unknown_index = unaddressable
          assert(library.subscription_needs(), "valid native requests still need their expiry")
          library.on_translation_maintenance({tick = 1000000})
          assert(ledger.active[1] == nil and not library.subscription_needs())
          assert(ledger.retired[2] == invalid and ledger.active.unknown_index == unaddressable)
          assert(#player.translation_requests == 2)
        ''')

    def test_pending_translations_survive_locale_change_close_and_reload(self):
        self.lua.execute('''
          boot()
          library.open(player, {family = "all"})
          assert(#player.translation_requests == 2)
          player.locale = "de"
          library.on_player_locale_changed({player_index = 1})
          assert(#player.translation_requests == 4)
          local pending = storage.mir_library.translations.active[1].pending
          assert(#pending == 4)
          local queue, current, progress = player.force.research_queue,
            player.force.current_research, player.force.research_progress
          library.close(player)
          assert(storage.mir_library.translations.working == nil)
          package.loaded["runtime.library"] = nil
          library = require("runtime.library")
          library.on_load()
          library.open(player, {family = "all"})
          assert(#player.translation_requests == 6,
            "valid old/current translation requests prevented a reopened Library from dispatching")
          for index = 1, 4 do
            library.on_string_translated({player_index = 1,
              id = player.translation_requests[index].id, translated = true, result = "STALE"})
          end
          library.on_string_translated({player_index = 1, id = player.translation_requests[5].id,
            translated = true, result = "Zahnrad"})
          library.on_string_translated({player_index = 1, id = player.translation_requests[6].id,
            translated = true, result = "Fremde Forschung"})
          local root = player.gui.screen["mir_research_browser"]
          assert(research_content(root)["mir_library_list_pane"]["mir_library_results"].items[1][3] == "Zahnrad")
          assert(not library.subscription_needs())
          assert(player.force.research_queue == queue and player.force.current_research == current
            and player.force.research_progress == progress)
        ''')

    def test_warm_and_cold_translation_replies_produce_equal_saved_work_and_native_requests(self):
        self.lua.execute(r'''
          boot()
          for index=1,18 do
            local name="foreign-cold-probe-"..index
            player.force.technologies[name]={valid=true,name=name,level=1,researched=false,
              enabled=true,visible_when_disabled=false,localised_name=name,prototype={max_level=1}}
          end
          library.open(player,{family="all"})
          assert(#player.translation_requests==16)
          local function clone(value)
            if type(value)~="table" then return value end
            local copied={}; for key,child in pairs(value) do copied[key]=clone(child) end
            return copied
          end
          local function equal(left,right)
            if type(left)~=type(right) then return false end
            if type(left)~="table" then return left==right end
            for key,value in pairs(left) do if not equal(value,right[key]) then return false end end
            for key in pairs(right) do if left[key]==nil then return false end end
            return true
          end
          local before,requests,warm=clone(storage),clone(player.translation_requests),library
          package.loaded["runtime.library"]=nil
          local cold=require("runtime.library")
          local function reply(module)
            for index=1,8 do
              module.on_string_translated{player_index=1,id=requests[index].id,
                translated=true,result="translated-"..index}
            end
          end
          player.translation_requests={}
          reply(warm)
          local warm_state,warm_requests=clone(storage),clone(player.translation_requests)
          storage=clone(before)
          player.translation_requests={}; player.next_translation_id=16
          local available_game=game
          game=nil
          cold.on_load()
          assert(equal(storage,before),"on_load changed saved translation work")
          game=available_game
          reply(cold)
          assert(equal(storage,warm_state),"cache warmth changed durable translation work")
          assert(equal(player.translation_requests,warm_requests),"cache warmth changed native requests")
          assert(#player.translation_requests==4 and #storage.mir_library.translations.active[1].pending==12)
        ''')

    def test_completed_open_translation_work_survives_load_and_is_retired_on_close(self):
        self.lua.execute(r'''
          boot()
          local root=library.open(player,{family="all"})
          for index=1,2 do
            library.on_string_translated{player_index=1,id=player.translation_requests[index].id,
              translated=true,result=index==1 and "Zahnrad" or "Fremde Forschung"}
          end
          assert(not library.subscription_needs())
          local ledger=storage.mir_library.translations
          local saved_cache=ledger.working[1].cache
          local epoch=ledger.next_epoch
          package.loaded["runtime.library"]=nil
          library=require("runtime.library")
          local available_game=game; game=nil
          library.on_load()
          assert(ledger.working[1].cache==saved_cache and ledger.next_epoch==epoch)
          game=available_game
          assert(library.open(player)==root and #player.translation_requests==2 and ledger.next_epoch==epoch)
          assert(research_content(root)["mir_library_list_pane"]["mir_library_results"].items[1][3]=="Zahnrad")
          library.close(player)
          assert(ledger.working==nil and ledger.active[1]==nil and not library.subscription_needs())
        ''')

    def test_issued_only_legacy_translation_sidecar_loads_read_only_and_drains_without_reissue(self):
        self.lua.execute(r'''
          boot()
          library.open(player,{family="all"})
          local ledger=storage.mir_library.translations
          -- Pre-correction MIR5 saved only issued IDs, without a working map.
          ledger.working=nil
          local pending=ledger.active[1].pending
          package.loaded["runtime.library"]=nil
          library=require("runtime.library")
          local available_game=game; game=nil
          library.on_load()
          assert(ledger.working==nil and ledger.active[1].pending==pending)
          game=available_game
          for index=1,2 do
            library.on_string_translated{player_index=1,id=player.translation_requests[index].id,
              translated=true,result="old-window"}
          end
          assert(ledger.working==nil and not library.subscription_needs() and #player.translation_requests==2)
          library.open(player,{family="all"})
          assert(#player.translation_requests==4 and ledger.working[1].schema==1)
        ''')

    def test_translation_maintenance_orders_open_players_before_issuing_native_retries(self):
        self.lua.execute(r'''
          boot()
          local order,next_id={},100
          player.request_translation=function() order[#order+1]=1;next_id=next_id+1;return next_id end
          local second={valid=true,index=2,locale="de",connected=true,force=player.force,
            gui={screen=gui_container(nil)},set_shortcut_toggled=function() end,
            request_translation=function() order[#order+1]=2;next_id=next_id+1;return next_id end}
          game.get_player=function(index) return index==1 and player or index==2 and second or nil end
          library.open(player,{family="all"}); library.open(second,{family="all"})
          setmetatable(storage.mir_library.translations.active,{__pairs=function(rows)
            local index=3
            return function() index=index-1;if index>0 then return index,rows[index] end end
          end})
          order={}
          library.on_translation_maintenance{tick=1800}
          assert(table.concat(order,",")=="1,1,2,2","native request order follows active-map traversal")
        ''')

    def test_configuration_invalidates_a_saved_open_working_cache_without_prior_on_load(self):
        self.lua.execute(r'''
          boot()
          library.open(player,{family="all"})
          for index=1,2 do
            library.on_string_translated{player_index=1,id=player.translation_requests[index].id,
              translated=true,result="old-configuration"}
          end
          local ledger=storage.mir_library.translations
          local old_cache,epoch=ledger.working[1].cache,ledger.next_epoch
          package.loaded["runtime.library"]=nil
          library=require("runtime.library")
          library.on_configuration_changed()
          assert(ledger.working[1].cache~=old_cache and ledger.next_epoch>epoch)
          assert(#player.translation_requests==4)
          assert(research_content(player.gui.screen["mir_research_browser"])["mir_library_list_pane"]["mir_library_results"].items[1][3]
            =="Iron gear wheel productivity","configuration retained old translated labels")
        ''')

    def test_unknown_saved_translation_work_is_preserved_and_cannot_issue_another_window(self):
        self.lua.execute(r'''
          boot()
          library.open(player,{family="all"})
          local ledger=storage.mir_library.translations
          local unknown={schema=77,cache={pending={99}}}
          ledger.working[1]=unknown
          package.loaded["runtime.library"]=nil
          library=require("runtime.library")
          library.on_load()
          library.open(player,{family="all"})
          assert(ledger.working[1]==unknown and #player.translation_requests==2)
          library.close(player)
          assert(ledger.working[1]==unknown and library.subscription_needs())
        ''')

    def test_translation_stale_scope_reload_and_reused_index_never_publish_old_labels(self):
        self.lua.execute('''
          boot()
          library.open(player, {family = "all"})
          local old_gear = player.translation_requests[1].id
          local old_foreign = player.translation_requests[2].id
          player.locale = "de"
          library.on_player_locale_changed({player_index = 1})
          assert(#player.translation_requests == 4)
          local locale_gear = player.translation_requests[3].id
          local locale_foreign = player.translation_requests[4].id
          library.on_string_translated({player_index = 1, id = old_gear,
            translated = true, result = "OLD GEAR"})
          library.on_string_translated({player_index = 1, id = old_foreign,
            translated = true, result = "OLD FOREIGN"})
          local root = player.gui.screen["mir_research_browser"]
          assert(research_content(root)["mir_library_list_pane"]["mir_library_results"].items[1][3] == "Iron gear wheel productivity")

          player.force.index = 2
          library.on_player_changed_force({player_index = 1})
          assert(#player.translation_requests == 6)
          local force_gear = player.translation_requests[5].id
          local force_foreign = player.translation_requests[6].id
          library.on_string_translated({player_index = 1, id = locale_gear,
            translated = true, result = "STALE LOCALE GEAR"})
          library.on_string_translated({player_index = 1, id = locale_foreign,
            translated = true, result = "STALE LOCALE FOREIGN"})
          root = player.gui.screen["mir_research_browser"]
          assert(research_content(root)["mir_library_list_pane"]["mir_library_results"].items[1][3] == "Iron gear wheel productivity")
          library.on_string_translated({player_index = 1, id = force_gear,
            translated = true, result = "Zahnrad"})
          library.on_string_translated({player_index = 1, id = force_foreign,
            translated = true, result = "Fremde Forschung"})
          root = player.gui.screen["mir_research_browser"]
          assert(research_content(root)["mir_library_list_pane"]["mir_library_results"].items[1][3] == "Zahnrad")

          local saved = storage.mir_library
          local reload_gear, reload_foreign = force_gear, force_foreign
          library.close(player)
          library.open(player)
          reload_gear, reload_foreign = player.translation_requests[7].id, player.translation_requests[8].id
          package.loaded["runtime.library"] = nil
          library = require("runtime.library")
          library.on_load()
          assert(storage.mir_library == saved and library.subscription_needs())
          library.on_string_translated({player_index = 1, id = reload_gear,
            translated = true, result = "late"})
          library.on_string_translated({player_index = 1, id = reload_foreign,
            translated = true, result = "late"})
          assert(library.subscription_needs() == false)

          assert(#player.translation_requests == 8
            and research_content(player.gui.screen["mir_research_browser"])["mir_library_list_pane"]["mir_library_results"].items[1][3] == "late",
            "same-scope callbacks were not restored consistently across load")
          -- A later explicit close/open starts the separate request lifetime
          -- used by the removed/reused-player regression below.
          library.close(player)
          library.open(player)
          local removed_gear, removed_foreign = player.translation_requests[9].id, player.translation_requests[10].id
          library.on_player_removed({player_index = 1})
          assert(storage.mir_library.players[1] == nil and library.subscription_needs())

          local prior_requests = #player.translation_requests
          screen = gui_container(nil)
          player = {
            valid = true, index = 1, locale = "en", connected = true, gui = {screen = screen},
            force = {index = 1, technologies = {[gear.name] = gear, [foreign.name] = foreign},
              research_queue = {}, current_research = nil},
            translation_requests = {}, next_translation_id = 100
          }
          player.set_shortcut_toggled = function() end
          player.request_translation = function(localised)
            player.next_translation_id = player.next_translation_id + 1
            player.translation_requests[#player.translation_requests + 1] = {id = player.next_translation_id, localised = localised}
            return player.next_translation_id
          end
          library.open(player)
          assert(#player.translation_requests == 0)
          library.on_translation_maintenance({tick = 1800})
          assert(#player.translation_requests == 1 and library.subscription_needs())
        ''')

    def test_retired_translation_callbacks_resume_an_open_reused_player_without_publishing_old_labels(self):
        self.lua.execute('''
          boot()
          library.open(player, {family = "all"})
          local old_gear, old_foreign = player.translation_requests[1].id, player.translation_requests[2].id
          library.on_player_removed({player_index = 1})
          assert(storage.mir_library.players[1] == nil and library.subscription_needs())

          screen = gui_container(nil)
          player = {
            valid = true, index = 1, locale = "en", connected = true, gui = {screen = screen},
            force = {index = 1, technologies = {[gear.name] = gear, [foreign.name] = foreign},
              research_queue = {}, current_research = nil},
            translation_requests = {}, next_translation_id = 100
          }
          player.set_shortcut_toggled = function() end
          player.request_translation = function(localised)
            player.next_translation_id = player.next_translation_id + 1
            local request = {id = player.next_translation_id, localised = localised}
            player.translation_requests[#player.translation_requests + 1] = request
            return request.id
          end
          library.open(player)
          local root = player.gui.screen["mir_research_browser"]
          assert(#player.translation_requests == 0 and root ~= nil,
            "reused index issued while retired native IDs remained")

          library.on_string_translated({player_index = 1, id = old_gear,
            translated = true, result = "old player gear"})
          assert(#player.translation_requests == 0
            and research_content(root)["mir_library_list_pane"]["mir_library_results"].items[1][3] == "Iron gear wheel productivity")
          library.on_string_translated({player_index = 1, id = old_foreign,
            translated = true, result = "old player foreign"})
          assert(#player.translation_requests == 1 and player.translation_requests[1].id == 101,
            "last retired callback did not resume the already open replacement player")
          assert(research_content(root)["mir_library_list_pane"]["mir_library_results"].items[1][3] == "Iron gear wheel productivity",
            "retired callback published into the replacement player's view")
        ''')

    def test_status_filter_persists_read_only_queue_context_and_cap_explanation(self):
        self.lua.execute('''
          boot()
          library.open(player)
          local root = player.gui.screen["mir_research_browser"]
          local status = research_filters(root)["mir_library_filter_grid"]["mir_library_status_field"]["mir_library_status"]
          status.selected_index = 4
          library.on_gui_selection_state_changed({player_index = 1, element = status})

          root = player.gui.screen["mir_research_browser"]
          local state = storage.mir_library.players[1]
          assert(state.status == 4 and research_filters(root)["mir_library_filter_grid"]["mir_library_status_field"]["mir_library_status"].selected_index == 4)
          local rows = research_content(root)["mir_library_list_pane"]["mir_library_results"]
          assert(#rows.items == 1 and rows.items[1][3] == "Iron gear wheel productivity")
          rows.selected_index = 1
          library.on_gui_selection_state_changed({player_index = 1, element = rows})

          root = player.gui.screen["mir_research_browser"]
          local detail = research_content(root)["mir_library_detail"]
          local context = detail.mir_library_research_facts["mir_library_detail_context"]
          assert(context["mir_library_context_status"].caption[1] == "mir-browser.context-status")
          assert(context["mir_library_context_current"].caption[1] == "mir-browser.context-current")
          assert(context["mir_library_context_queue_count"].caption[1] == "mir-browser.context-queue-count"
            and context["mir_library_context_queue_count"].caption[2] == 1)
          assert(context["mir_library_context_queue_position"].caption[1] == "mir-browser.context-queue-position"
            and context["mir_library_context_queue_position"].caption[2] == 1)
          assert(context["mir_library_context_queue_guidance"]==nil
            and research_content(root).mir_library_list_pane.mir_library_actions.mir_library_open_native.tooltip[1]=="mir-browser.native-queue-guidance")
          assert(detail.mir_library_research_facts["mir_library_detail_cap"].caption[1] == "mir-browser.cap-finite")

          local queue, current, progress = player.force.research_queue, player.force.current_research, player.force.research_progress
          local saved = storage.mir_library
          library.on_load()
          assert(storage.mir_library == saved and storage.mir_library.players[1].status == 4)
          library.close(player)
          library.open(player)
          root = player.gui.screen["mir_research_browser"]
          assert(research_filters(root)["mir_library_filter_grid"]["mir_library_status_field"]["mir_library_status"].selected_index == 4)
          assert(player.force.research_queue == queue and player.force.current_research == current
            and player.force.research_progress == progress)
        ''')

    def test_foreign_same_named_root_and_children_never_create_preferences_or_receive_callbacks(self):
        self.lua.execute('''
          boot()
          local foreign = player.gui.screen.add{type = "frame", name = "mir_research_browser"}
          local filters = foreign.add{type = "flow", name = "mir_library_filters"}
          local query = filters.add{type = "textfield", name = "mir_library_query", text = "foreign text"}
          local family = filters.add{type = "drop-down", name = "mir_library_family", selected_index = 2}
          local status = filters.add{type = "drop-down", name = "mir_library_status", selected_index = 4}
          local content = foreign.add{type = "flow", name = "mir_library_content"}
          local results = content.add{type = "list-box", name = "mir_library_results", selected_index = 1}
          local actions = content.add{type = "flow", name = "mir_library_actions"}
          local close = actions.add{type = "button", name = "mir_library_close"}
          local open_native = actions.add{type = "button", name = "mir_library_open_native"}
          foreign.location = {x = 17, y = 29}

          -- Ordinary entry points see the collision, leave it alone, and do
          -- not allocate a private player preference merely to reject it.
          assert(library.open(player) == nil)
          library.close(player)
          library.on_lua_shortcut({prototype_name = "mir-research-browser", player_index = 1})
          assert(next(storage) == nil and foreign.valid)
          assert(player.gui.screen["mir_research_browser"] == foreign and player.shortcut_toggled == nil)

          -- Every routed GUI callback must prove the tagged root and all of
          -- its ancestors, rather than accepting a globally shared name.
          query.text = "attempted mutation"
          library.on_gui_text_changed({player_index = 1, element = query})
          library.on_gui_selection_state_changed({player_index = 1, element = family})
          library.on_gui_selection_state_changed({player_index = 1, element = status})
          library.on_gui_selection_state_changed({player_index = 1, element = results})
          library.on_gui_click({player_index = 1, element = close})
          library.on_gui_click({player_index = 1, element = open_native})
          library.on_gui_location_changed({player_index = 1, element = foreign})
          library.on_gui_closed({player_index = 1, element = foreign})
          assert(next(storage) == nil and foreign.valid)
          assert(query.text == "attempted mutation" and family.selected_index == 2 and status.selected_index == 4)
          assert(player.gui.screen["mir_research_browser"] == foreign and player.opened_technology == nil)
        ''')

    def test_foreign_or_replaced_same_named_lifecycle_events_preserve_the_live_owned_window(self):
        self.lua.execute('''
          boot()
          local retired = library.open(player)
          library.close(player)
          local root = library.open(player, {query="gear", selected=gear.name})
          assert(retired ~= root and not retired.valid)
          root.location = {x=31, y=41}
          library.on_gui_location_changed({player_index=1, element=root})
          local function live_view() return storage.mir_library.players[1] end
          local peer = {query="peer search", location={x=61, y=71}}
          storage.mir_library.players[2] = peer
          local queue, current, progress = player.force.research_queue,
            player.force.current_research, player.force.research_progress
          local level, enabled = gear.level, gear.enabled
          local container = screen.add{type="flow", name="foreign_container"}
          local foreign_root = container.add{type="frame", name="mir_research_browser"}
          foreign_root.location = {x=901, y=902}
          local named_child = root.add{type="frame", name="mir_research_browser"}
          named_child.location = {x=701, y=702}

          for _, element in ipairs{foreign_root, named_child, retired} do
            library.on_gui_location_changed({player_index=1, element=element})
            assert(live_view().location.x == 31 and live_view().location.y == 41,
              "same-named foreign or stale roots must not replace the owned location")
            library.on_gui_closed({player_index=1, element=element})
            assert(root.valid and player.gui.screen["mir_research_browser"] == root
              and player.opened == root and player.shortcut_toggled == true,
              "same-named foreign or stale roots must not close the owned Library")
          end
          library.on_gui_closed({player_index=99, element=root})
          library.on_gui_closed({player_index=1})
          library.on_gui_closed(nil)
          assert(root.valid and live_view().query == "gear" and live_view().selected == gear.name)
          assert(storage.mir_library.players[2] == peer
            and peer.query == "peer search" and peer.location.x == 61)

          root.location = {x=83, y=94}
          library.on_gui_location_changed({player_index=1, element=root})
          assert(live_view().location.x == 83 and live_view().location.y == 94,
            "the actual owned root must still persist its position")
          library.on_gui_closed({player_index=1, element=root})
          assert(not root.valid and player.gui.screen["mir_research_browser"] == nil
            and player.shortcut_toggled == false and live_view().location.x == 83)
          assert(foreign_root.valid and storage.mir_library.players[2] == peer)
          assert(queue == player.force.research_queue and current == player.force.current_research
            and progress == player.force.research_progress and level == gear.level and enabled == gear.enabled,
            "GUI lifecycle events must preserve native research and the peer's personal view")
        ''')

    def test_real_model_readiness_uses_completed_disabled_and_trigger_explanations(self):
        self.lua.execute('''
          package.preload["presentation.library_model"] = nil
          package.loaded["presentation.library_model"] = nil
          boot()
          gear.prototype.hidden = false
          player.force.research_queue, player.force.current_research = {}, nil
          local function status()
            local root = library.open(player, {selected=gear.name})
            local context = research_content(root)["mir_library_detail"].mir_library_research_facts["mir_library_detail_context"]
            return context["mir_library_context_status"].caption[2][1]
          end
          assert(status() == "mir-browser.status-complete",
            "completed research must have its native completion explanation")
          gear.researched = false
          assert(status() == "mir-browser.status-disabled",
            "disabled research must have its native disablement explanation")
          gear.enabled = true
          gear.prototype.research_trigger = {type="craft-item", item="iron-plate", count=1}
          assert(status() == "mir-browser.status-locked",
            "the modern Library host must supply its trigger capability to the pure model")
        ''')

    def test_prerequisite_read_failure_does_not_display_ready_or_locked(self):
        self.lua.execute(r'''
          package.preload["presentation.library_model"] = nil
          boot()
          local force = player.force
          gear.enabled, gear.researched, gear.prototype.hidden = true, false, false
          local queue = {foreign}
          force.research_queue, force.current_research, force.research_progress = queue, foreign, .42
          local root = library.open(player, {tab="research", selected=gear.name, query=gear.name})
          local function refresh(status)
            assert(library.open(player, {tab="research", status=status}) == root)
            local content = research_content(root)
            return content.mir_library_list_pane.mir_library_count.caption, content.mir_library_detail
          end
          local function unavailable(label)
            return label[1] == "mir-browser.detail-unavailable"
              and label[2][1] == "mir-browser.research-requirements"
          end
          local function detail_status(detail)
            return detail.mir_library_research_facts.mir_library_detail_context.mir_library_context_status.caption[2]
          end

          gear.prerequisites = nil
          setmetatable(gear, {__index=function(_, key)
            if key == "prerequisites" then error("native prerequisites unavailable") end
          end})
          local count, detail = refresh(1)
          assert(count[1] == "mir-browser.count" and count[2] == 1)
          assert(unavailable(detail_status(detail)), "thrown prerequisite access supplied a known readiness status")
          assert(unavailable(refresh(2)), "Ready displayed a count from an incomplete observation")

          setmetatable(gear, nil)
          local invalid = setmetatable({name="invalid"}, {__index=function(_, key)
            if key == "researched" then error("native prerequisite state unavailable") end
          end})
          gear.prerequisites = {{name="automation", researched=true}, invalid}
          assert(unavailable(refresh(3)), "Locked displayed a count from an incomplete observation")
          count, detail = refresh(1)
          assert(unavailable(detail_status(detail)), "selection was lost after the incomplete Locked view")
          assert(detail.mir_library_research_facts.mir_library_prerequisite_icons == nil,
            "partial prerequisites were displayed")

          gear.prerequisites = {{name="automation", researched=false}}
          count, detail = refresh(3)
          assert(count[1] == "mir-browser.count" and count[2] == 1
            and detail_status(detail)[1] == "mir-browser.status-locked")
          gear.prerequisites[1].researched = true
          count, detail = refresh(2)
          assert(count[1] == "mir-browser.count" and count[2] == 1
            and detail_status(detail)[1] == "mir-browser.status-ready")
          assert(force.research_queue == queue and queue[1] == foreign
            and force.current_research == foreign and force.research_progress == .42)

          -- Complete-empty and unreadable prerequisites both have no icons.
          -- The retained queued detail must still update its availability.
          local repeated = {gear, foreign, gear}
          force.research_queue = repeated
          gear.prerequisites = {}
          count, detail = refresh(4)
          assert(detail_status(detail)[1] == "mir-browser.status-queued")
          assert(detail.mir_library_research_facts.mir_library_detail_prerequisites == nil)
          gear.prerequisites = {invalid}
          count, detail = refresh(4)
          assert(detail_status(detail)[1] == "mir-browser.status-queued" and count[2] == 1)
          assert(unavailable(detail.mir_library_research_facts.mir_library_detail_prerequisites.caption))
          gear.prerequisites = {}
          count, detail = refresh(4)
          assert(detail.mir_library_research_facts.mir_library_detail_prerequisites == nil)
          assert(force.research_queue == repeated and repeated[2] == foreign
            and force.current_research == foreign and force.research_progress == .42)
        ''')

    def test_research_queue_filter_and_details_distinguish_unavailable_empty_and_repeated(self):
        self.lua.execute(r'''
          package.preload["presentation.library_model"] = nil
          boot()
          local force = player.force
          local root = library.open(player, {tab="research", selected=gear.name})
          local function content() return research_content(root) end
          local list = content().mir_library_list_pane
          local function refresh(status)
            assert(library.open(player, {tab="research", selected=gear.name, status=status}) == root)
            return list.mir_library_count.caption
          end
          local function unavailable(label, subject)
            return label[1] == "mir-browser.detail-unavailable" and label[2][1] == subject
          end
          local original_progress = force.research_progress
          force.current_research = nil
          force.research_queue = {gear, {name=""}}
          assert(unavailable(refresh(4), "mir-browser.queue"), "partial queue projected as a matching count")
          assert(#list.mir_library_results.items == 0)
          assert(unavailable(content().mir_library_detail.mir_library_detail_empty.caption, "mir-browser.queue"))
          refresh(1)
          local facts = content().mir_library_detail.mir_library_research_facts.mir_library_detail_context
          assert(unavailable(facts.mir_library_context_status.caption[2], "mir-browser.queue"))
          assert(facts.mir_library_context_queue_count == nil)
          force.research_queue = {}
          local empty = refresh(4)
          assert(empty[1] == "mir-browser.count" and empty[2] == 0)
          force.research_queue, force.current_research = {gear, foreign, gear}, gear
          local observed = refresh(4)
          assert(observed[1] == "mir-browser.count" and observed[2] == 1)
          facts = content().mir_library_detail.mir_library_research_facts.mir_library_detail_context
          assert(facts.mir_library_context_queue_count.caption[2] == 2 and facts.mir_library_context_queue_position.caption[2] == 1)
          assert(force.research_progress == original_progress and force.research_queue[2] == foreign)
        ''')

    def test_failed_native_catalogue_iteration_is_not_displayed_as_zero_research(self):
        self.lua.execute(r'''
          package.preload["presentation.library_model"] = nil
          boot()
          local force = player.force
          local technologies = force.technologies
          local root = library.open(player, {tab="research", family="all", selected=gear.name})
          local function pane() return research_content(root).mir_library_list_pane end
          assert(#pane().mir_library_results.items > 0)
          setmetatable(technologies, {__pairs=function()
            local first = true
            return function()
              if first then first=false; return gear.name, gear end
              error("native catalogue observation failed", 0)
            end
          end})
          assert(library.open(player, {tab="research", family="all"}) == root)
          local count = pane().mir_library_count.caption
          assert(count[1] == "mir-browser.detail-unavailable" and count[2][1] == "mir-browser.research",
            "failed catalogue reported zero matching technologies")
          assert(#pane().mir_library_results.items == 0)
          assert(storage.mir_library.players[player.index].selected == gear.name)
          setmetatable(technologies, nil)
          assert(library.open(player, {tab="research", family="all"}) == root)
          assert(pane().mir_library_count.caption[1] == "mir-browser.count" and #pane().mir_library_results.items > 0)
        ''')

    def test_research_queue_filter_requires_observed_current_research(self):
        self.lua.execute(r'''
          package.preload["presentation.library_model"] = nil
          boot()
          local force = player.force
          force.current_research, force.research_queue = nil, {}
          local root = library.open(player, {tab="research", selected=gear.name, status=4})
          local pane = research_content(root).mir_library_list_pane
          local function refresh()
            assert(library.open(player, {tab="research", selected=gear.name, status=4}) == root)
            return pane.mir_library_count.caption
          end
          assert(refresh()[2] == 0)
          setmetatable(force, {__index=function(_, key)
            if key == "current_research" then error("unavailable active research") end
          end})
          local label = refresh()
          assert(label[1] == "mir-browser.detail-unavailable" and label[2][1] == "mir-browser.queue",
            "active research read failed but the queue filter reported an ordinary result")
          setmetatable(force, nil)
          force.current_research = {name=""}
          assert(refresh()[1] == "mir-browser.detail-unavailable")
          force.current_research, force.research_queue = gear, {gear,gear}
          assert(refresh()[2] == 1 and storage.mir_library.players[player.index].selected == gear.name)
        ''')

    def test_detail_lookup_failure_after_successful_enumeration_retains_focus(self):
        self.lua.execute(r'''
          package.preload["presentation.library_model"] = nil
          boot()
          local force = player.force
          local original = force.technologies
          local root = library.open(player, {tab="research", family="all", selected=gear.name})
          force.technologies = setmetatable({}, {
            __pairs=function() return next, original, nil end,
            __index=function(_, id)
              if id == gear.name then error("selected native research unavailable") end
              return original[id]
            end
          })
          assert(library.open(player, {tab="research", family="all"}) == root)
          local content = research_content(root)
          assert(#content.mir_library_list_pane.mir_library_results.items > 0)
          local empty = content.mir_library_detail.mir_library_detail_empty
          assert(empty and empty.caption[1] == "mir-browser.detail-unavailable"
            and empty.caption[2][1] == "mir-browser.research", "selected lookup failure rendered ordinary detail")
          assert(storage.mir_library.players[player.index].selected == gear.name)
          force.technologies = original
          assert(library.open(player, {tab="research", family="all"}) == root)
          assert(content.mir_library_detail.mir_library_research_facts and not content.mir_library_detail.mir_library_detail_empty)
        ''')

    def test_cap_provider_is_configured_without_force_extension_or_periodic_work(self):
        self.lua.execute('''
          package.preload["research.catalogue"] = nil
          package.preload["presentation.library_model"] = nil
          package.loaded["research.catalogue"] = nil
          package.loaded["presentation.library_model"] = nil
          boot()
          cap_calls = 0
          library.set_cap_provider(function(actual_force)
            assert(actual_force == player.force)
            cap_calls = cap_calls + 1
            return {[gear.name] = 2}
          end)
          library.on_load()
          assert(cap_calls == 0 and library.subscription_needs() == false)
          library.open(player)
          local root = player.gui.screen["mir_research_browser"]
          local detail = research_content(root)["mir_library_detail"]
          assert(cap_calls == 1 and detail.mir_library_research_facts["mir_library_detail_cap"] ~= nil)
          local rows = research_content(root)["mir_library_list_pane"]["mir_library_results"]
          rows.selected_index = 1
          library.on_gui_selection_state_changed({player_index = 1, element = rows})
          root = player.gui.screen["mir_research_browser"]
          detail = research_content(root)["mir_library_detail"]
          assert(cap_calls == 2)
          assert(detail.mir_library_research_facts["mir_library_detail_level"].caption[1] == "mir-browser.level-cap")
          -- The effective ceiling is two. The player did not configure a
          -- maximum of two and the Library must not say they did.
          local facts = detail.mir_library_research_facts
          local caption = facts.mir_library_detail_cap.caption
          assert(facts.mir_library_detail_level.caption[3] == 2)
          assert(caption[2][1] == "mir-browser.setting-max-level" and caption[4] == "ips-max-level-research_gears"
            and caption[6][1] == "mir-browser.setting-unlimited")
          local ok = pcall(function() library.set_cap_provider("not a function") end)
          assert(not ok)
        ''')

    def test_native_navigation_rejects_missing_selection_before_native_technology_lookup(self):
        self.lua.execute('''
          boot()
          library.open(player)
          local original_force = player.force
          player.force = setmetatable({}, {__index = function(_, key)
            error("missing selection read native force field: " .. tostring(key))
          end})
          library.on_gui_click({player_index = 1,
            element = {valid = true, name = "mir_library_open_native"}})
          assert(player.opened_technology == nil)
          player.force = original_force
        ''')

    def test_real_catalogue_and_model_handoff_filters_the_native_gear_row(self):
        self.lua.execute('''
          package.preload["research.catalogue"] = nil
          package.preload["presentation.library_model"] = nil
          package.loaded["research.catalogue"] = nil
          package.loaded["presentation.library_model"] = nil
          script = {active_mods={base="2.1.23"}}
          boot()
          -- Native callbacks cannot import modules, including cached ones.
          require = function(name) error("Library callback imported " .. name) end
          library.on_lua_shortcut({prototype_name = "mir-research-browser", player_index = 1})
          local root = player.gui.screen["mir_research_browser"]
          local query = research_filters(root)["mir_library_query"]
          query.text = "research_gears"
          library.on_gui_text_changed({player_index = 1, element = query})
          root = player.gui.screen["mir_research_browser"]
          local results = research_content(root)["mir_library_list_pane"]["mir_library_results"]
          assert(#results.items == 1 and results.items[1][3] == gear.localised_name)
          results.selected_index = 1
          library.on_gui_selection_state_changed({player_index = 1, element = results})
          assert(storage.mir_library.players[1].selected == gear.name)
          assert(research_content(player.gui.screen["mir_research_browser"])["mir_library_detail"] ~= nil)
        ''')

    def test_real_catalogue_library_handoff_keeps_the_default_worker_tail_literal(self):
        self.lua.execute(r'''
          -- Parse the same admitted default-worker route that control.lua
          -- retains: its retired level-4 row, public tail and private debit
          -- all have separate native identities.
          package.preload["research.catalogue"] = nil
          package.preload["presentation.library_model"] = nil
          package.loaded["research.catalogue"] = nil
          package.loaded["presentation.library_model"] = nil
          package.loaded["runtime.catalogue"] = nil
          package.loaded["runtime.library"] = nil
          script = {active_mods={base="2.1.23"}}

          local retired_id = "worker-robots-storage-4"
          local tail_id = "mir-worker-storage-default-4"
          local debit_id = "mir-worker-storage-head-4"
          local function prototype(name, maximum, hidden, effects)
            return {name=name, level=4, max_level=maximum, hidden=hidden == true,
              enabled=hidden ~= true, effects=effects}
          end
          local retired_prototype = prototype(retired_id, 4294967295, false, {{type="worker-robot-storage", modifier=1}})
          local tail_prototype = prototype(tail_id, 4294967295, false, {{type="worker-robot-storage", modifier=1}})
          local debit_prototype = prototype(debit_id, 4294967295, true, {})
          prototypes = {
            mod_data={["more-infinite-research-native-adoptions"]={data={
              schema=1, owners={}, worker_default_split=true
            }}},
            technology={[retired_id]=retired_prototype, [tail_id]=tail_prototype, [debit_id]=debit_prototype},
            get_history=function(kind, name)
              assert(kind == "technology")
              assert(name == retired_id or name == tail_id or name == debit_id)
              return {created="more-infinite-research"}
            end
          }
          boot()

          -- Native public stages deliberately share their localized technology
          -- caption.  The Library must present the separate authored stages
          -- without substituting either literal technology identity.
          local retired = {valid=true, name=retired_id, level=4, researched=true, enabled=false,
            visible_when_disabled=true, localised_name="Worker robot storage", prototype=retired_prototype}
          local tail = {valid=true, name=tail_id, level=7, researched=false, enabled=true,
            visible_when_disabled=true, localised_name="Worker robot storage", prototype=tail_prototype,
            research_unit_count=9100, research_unit_energy=60,
            research_unit_ingredients={{name="automation-science-pack", amount=1}}}
          local queue = {tail, tail}
          player.force.technologies[retired_id] = retired
          player.force.technologies[tail_id] = tail
          player.force.research_queue, player.force.current_research, player.force.research_progress = queue, tail, .625
          player.force.worker_robots_storage_bonus = 11

          local declarations = require("runtime.catalogue").declared()
          local declared = {}
          for _, row in ipairs(declarations) do declared[row.id] = row end
          assert(declared[retired_id] ~= nil and declared[tail_id] ~= nil,
            "the real default worker route lost a literal public identity")
          assert(declared[retired_id].fixed_maximum == 4 and declared[tail_id].fixed_maximum == nil,
            "the retired finite head and ordinary tail lost their separate contracts")

          local ordinary = library.open(player, {selected=gear.name})
          local ordinary_rows = research_content(ordinary).mir_library_list_pane.mir_library_results
          assert(ordinary_rows.items[1][3] == gear.localised_name,
            "an unrelated ordinary research should keep its native list caption")
          library.set_cap_provider(function(force)
            assert(force == player.force)
            return {[retired_id] = 4, [tail_id] = 8}
          end)

          local head_object, tail_object = player.force.technologies[retired_id], player.force.technologies[tail_id]
          local head_level, tail_level = retired.level, tail.level
          local head_enabled, tail_enabled = retired.enabled, tail.enabled
          local head_researched, tail_researched = retired.researched, tail.researched
          local head_visible, tail_visible = retired.visible_when_disabled, tail.visible_when_disabled
          local bonus, queue, current, progress = player.force.worker_robots_storage_bonus,
            player.force.research_queue, player.force.current_research, player.force.research_progress

          -- After parse, callbacks must consume those retained rows and never
          -- re-import a model or reconstruct a substituted ownership route.
          require = function(name) error("Library callback imported " .. tostring(name)) end
          local root = library.open(player, {family="worker-robots-storage", selected=tail_id, sort="name-asc"})
          local state = storage.mir_library.players[1]
          local content = research_content(root)
          local detail = content["mir_library_detail"]
          assert(state.selected == tail_id and detail["mir_library_research_facts"]
            ["mir_library_detail_heading"]["mir_library_detail_title"].caption == tail.localised_name,
            "Library selection or detail relabeled the ordinary default worker tail")

          local labels = {}
          for _, item in ipairs(content["mir_library_list_pane"]["mir_library_results"].items) do
            if item[2] == "[img=technology/" .. retired_id .. "] " then labels[retired_id] = item[3] end
            if item[2] == "[img=technology/" .. tail_id .. "] " then labels[tail_id] = item[3] end
          end
          local items = content["mir_library_list_pane"]["mir_library_results"].items
          assert(items[1][2] == "[img=technology/" .. tail_id .. "] "
            and items[2][2] == "[img=technology/" .. retired_id .. "] ",
            "same-caption stage labels must not override the established name sort")
          assert(labels[retired_id] and labels[tail_id] and labels[retired_id] ~= labels[tail_id],
            "same-caption public worker stages need distinct list choices")
          assert(labels[retired_id][1] == "mir-browser.list-stage-finite"
            and labels[retired_id][2] == "Worker robot storage"
            and labels[retired_id][3] == 4,
            "the finite public stage lost its authored endpoint")
          assert(labels[tail_id][1] == "mir-browser.list-stage-capped"
            and labels[tail_id][2] == "Worker robot storage"
            and labels[tail_id][3] == 4 and labels[tail_id][4] == 8,
            "the continuation must show its effective limit without exposing its internal ID")

          local actions = content["mir_library_list_pane"]["mir_library_actions"]
          library.on_gui_click({player_index=1, element=actions["mir_library_open_native"]})
          assert(player.opened_technology == tail and player.opened_technology ~= retired,
            "native Library handoff opened the retired worker head instead of the selected tail")
          assert(player.force.technologies[retired_id] == head_object and player.force.technologies[tail_id] == tail_object
            and retired.prototype == retired_prototype and tail.prototype == tail_prototype
            and retired.level == head_level and tail.level == tail_level
            and retired.enabled == head_enabled and tail.enabled == tail_enabled
            and retired.researched == head_researched and tail.researched == tail_researched
            and retired.visible_when_disabled == head_visible and tail.visible_when_disabled == tail_visible
            and player.force.worker_robots_storage_bonus == bonus
            and player.force.research_queue == queue and player.force.current_research == current
            and player.force.research_progress == progress
            and queue[1] == tail and queue[2] == tail,
            "Library navigation changed literal worker objects, levels, bonus or native queue state")

          -- Repeat the native finite endpoint only when the effective limit
          -- actually differs; an identical limit needlessly clips the label.
          library.set_cap_provider(function() return {[retired_id] = 2, [tail_id] = 8} end)
          local lower_cap_root = library.open(player, {family="worker-robots-storage", selected=retired_id})
          local lower_cap_items = research_content(lower_cap_root).mir_library_list_pane.mir_library_results.items
          local lower_cap_label
          for _, item in ipairs(lower_cap_items) do
            if item[2] == "[img=technology/" .. retired_id .. "] " then lower_cap_label = item[3] end
          end
          assert(lower_cap_label and lower_cap_label[1] == "mir-browser.list-stage-finite-capped"
            and lower_cap_label[3] == 4 and lower_cap_label[4] == 2,
            "a distinct effective finite limit must remain visible in the list label")
          library.set_cap_provider(function() return {[retired_id] = 4, [tail_id] = 8} end)

          -- The stage relationship belongs to the complete prepared
          -- declarations, not the current filtered list. Each lone visible
          -- native row retains its intrinsic finite/continuation distinction.
          player.force.research_queue, player.force.current_research, player.force.research_progress = {}, nil, 0
          local ready_root = library.open(player, {
            family = "worker-robots-storage", status = 2, selected = tail_id, sort = "name-asc"
          })
          local ready_items = research_content(ready_root)["mir_library_list_pane"]["mir_library_results"].items
          assert(#ready_items == 1 and ready_items[1][2] == "[img=technology/" .. tail_id .. "] "
            and ready_items[1][3][1] == "mir-browser.list-stage-capped"
            and ready_items[1][3][2] == "Worker robot storage"
            and ready_items[1][3][3] == 4 and ready_items[1][3][4] == 8,
            "a ready-only continuation lost its same-caption stage distinction")

          local complete_root = library.open(player, {
            family = "worker-robots-storage", status = 1, hidden = {tail_id}, selected = retired_id, sort = "name-asc"
          })
          local complete_items = research_content(complete_root)["mir_library_list_pane"]["mir_library_results"].items
          assert(retired.researched == true and #complete_items == 1
            and complete_items[1][2] == "[img=technology/" .. retired_id .. "] "
            and complete_items[1][3][1] == "mir-browser.list-stage-finite"
            and complete_items[1][3][2] == "Worker robot storage" and complete_items[1][3][3] == 4,
            "a completed-only finite stage lost its same-caption distinction")
        ''')

    def _assert_real_selected_catalogue_opens_without_runtime_imports(self, profile_name, target_id, expected_id):
        editions = json.loads((ROOT / "targets/editions.json").read_text(encoding="utf-8"))["targets"]
        profile = json.loads((ROOT / f"tests/profiles/{profile_name}.json").read_text(encoding="utf-8"))
        target = self.lua.table_from(editions[target_id])
        target["id"] = target_id
        self.lua.globals().selected_target = target
        self.lua.globals().selected_mods = self.lua.table_from({
            mod["name"]: mod["version"] for mod in profile["mods"] if mod["enabled"]
        })
        self.lua.globals().expected_id = expected_id
        self.lua.execute(r'''
          package.loaded["platform.target"] = selected_target
          script, mods = {active_mods=selected_mods}, selected_mods
          package.preload["research.catalogue"] = nil
          package.preload["presentation.library_model"] = nil
          package.loaded["research.catalogue"] = nil
          package.loaded["presentation.library_model"] = nil
          package.loaded["runtime.library"] = nil

          -- control.lua parsing: real selected adapters and their
          -- declarations load before Factorio begins callbacks.
          boot()
          local catalogue = package.loaded["research.catalogue"]
          local modern = package.loaded["compatibility.modern_catalogue"]
          assert(type(catalogue) == "table" and type(modern) == "table")
          local before = catalogue.declared()
          local found = false
          for _, row in ipairs(before) do
            if row.id == expected_id then found = true end
          end
          assert(found, "selected closure omitted " .. expected_id)

          local select, selections = modern.select, 0
          modern.select = function(...)
            selections = selections + 1
            return select(...)
          end
          -- Factorio rejects every require after parsing, including a
          -- cached module.  Library.open must consume its parsed rows.
          require = function(name) error("post-parse require: " .. tostring(name)) end

          before[1].id = "foreign"
          local after = catalogue.declared()
          assert(after[1].id == "recipe-prod-research_gears-1",
            "Library catalogue returned caller-owned rows")
          local root = library.open(player, {selected=gear.name})
          assert(root == player.gui.screen["mir_research_browser"]
            and storage.mir_library.players[1].selected == gear.name)
          assert(selections == 0, "Library rebuilt selected adapters after parsing")
        ''')

    def test_real_space_age_catalogue_opens_without_runtime_imports(self):
        self._assert_real_selected_catalogue_opens_without_runtime_imports(
            "space-age-f210-2123", "f210", "recipe-prod-research_agricultural_growth_speed-1")

    def test_real_py_catalogue_opens_without_runtime_imports(self):
        self._assert_real_selected_catalogue_opens_without_runtime_imports(
            "py-coal-f200-2077", "f200", "recipe-prod-research_material_py_log-1")

    def test_real_bob_core_catalogue_opens_without_runtime_imports(self):
        self._assert_real_selected_catalogue_opens_without_runtime_imports(
            "bob-core-f210-2123", "f210", "recipe-prod-research_material_tin-1")

    def test_level_modes_filter_real_native_rows_and_preserve_owned_personal_state(self):
        self.lua.execute('''
          package.preload["research.catalogue"], package.preload["presentation.library_model"] = nil, nil
          package.loaded["research.catalogue"], package.loaded["presentation.library_model"] = nil, nil
          boot()
          local native_queue, native_current = player.force.research_queue, player.force.current_research
          library.open(player, {family = "all", mode = 2, page = 7})
          local view = storage.mir_library.players[1]
          local root = player.gui.screen["mir_research_browser"]
          local filters, content = research_filters(root), research_content(root)
          local query, mode = filters["mir_library_query"], filters["mir_library_filter_grid"]["mir_library_mode_field"]["mir_library_mode"]
          assert(view.mode == 2 and view.page == 7 and mode.selected_index == 2)
          assert(#content["mir_library_list_pane"]["mir_library_results"].items == 1
            and content["mir_library_list_pane"]["mir_library_results"].items[1][3] == foreign.localised_name)

          mode.selected_index = 3
          library.on_gui_selection_state_changed({player_index = 1, element = mode})
          view = storage.mir_library.players[1]
          assert(view.mode == 3 and view.page == 1 and view.scroll == 1)
          assert(filters["mir_library_query"] == query and filters["mir_library_filter_grid"]["mir_library_mode_field"]["mir_library_mode"] == mode)
          assert(#content["mir_library_list_pane"]["mir_library_results"].items == 1
            and content["mir_library_list_pane"]["mir_library_results"].items[1][3] == gear.localised_name)

          library.open(player, {page = 7})
          for _, invalid in ipairs({0, 4, 1.5, "2", 0/0}) do
            library.open(player, {mode = invalid})
            view = storage.mir_library.players[1]
            assert(view.mode == 3 and view.page == 7, "invalid mode reset accepted state")
          end
          local foreign_root = player.gui.screen.add{type = "frame", name = "foreign-frame"}
          local foreign_filters = foreign_root.add{type = "flow", name = "mir_library_filters"}
          local spoof = foreign_filters.add{type = "drop-down", name = "mir_library_mode", selected_index = 1}
          library.on_gui_selection_state_changed({player_index = 1, element = spoof})
          view = storage.mir_library.players[1]
          assert(view.mode == 3 and view.page == 7, "foreign GUI changed the personal mode")
          mode.selected_index = 4
          library.on_gui_selection_state_changed({player_index = 1, element = mode})
          view = storage.mir_library.players[1]
          assert(view.mode == 3 and view.page == 7)

          library.close(player); library.on_load(); library.open(player)
          root = player.gui.screen["mir_research_browser"]
          assert(research_filters(root)["mir_library_filter_grid"]["mir_library_mode_field"]["mir_library_mode"].selected_index == 3
            and storage.mir_library.players[1].mode == 3)
          -- Published modes classify an effective capped infinity as finite.
          library.set_cap_provider(function() return {[gear.name] = 2} end)
          library.open(player, {mode = 2})
          assert(#research_content(root)["mir_library_list_pane"]["mir_library_results"].items == 2)
          assert(player.force.research_queue == native_queue and player.force.current_research == native_current
            and player.force.research_progress == .5 and gear.level == 3 and gear.enabled == false)
        ''')

    def test_historical_filter_order_hidden_page_and_selection_options_drive_real_library_state(self):
        self.lua.execute('''
          package.preload["research.catalogue"] = nil
          package.preload["presentation.library_model"] = nil
          package.loaded["research.catalogue"] = nil
          package.loaded["presentation.library_model"] = nil
          boot()

          library.open(player, {family = "all", status = 1, sort = "name-desc", page = 7,
            selected = gear.name})
          local view = storage.mir_library.players[1]
          local root = player.gui.screen["mir_research_browser"]
          assert(view.family == "all" and view.status == 1 and view.sort == "name-desc"
            and view.stable_sort == "progression" and view.page == 7
            and next(view.hidden) == nil and view.selected == gear.name)
          assert(research_filters(root)["mir_library_filter_grid"]["mir_library_sort_field"]["mir_library_sort"].selected_index == 4)
          local rows = research_content(root)["mir_library_list_pane"]["mir_library_results"]
          assert(#rows.items == 2 and rows.items[1][3] == gear.localised_name and rows.items[2][3] == foreign.localised_name)

          -- The historical page value survives reopening, but it was never a
          -- player-list paginator: the continuous list retains both rows.
          library.close(player)
          library.open(player)
          view = storage.mir_library.players[1]
          root = player.gui.screen["mir_research_browser"]
          rows = research_content(root)["mir_library_list_pane"]["mir_library_results"]
          assert(view.page == 7 and #rows.items == 2
            and rows.items[1][3] == gear.localised_name and rows.items[2][3] == foreign.localised_name)

          -- The valid dense remote list changes actual rendering and an
          -- explicit valid page wins over the normal filter page reset.
          library.open(player, {hidden = {foreign.name}, page = 7})
          view = storage.mir_library.players[1]
          root = player.gui.screen["mir_research_browser"]
          rows = research_content(root)["mir_library_list_pane"]["mir_library_results"]
          assert(view.hidden[foreign.name] and view.page == 7
            and #rows.items == 1 and rows.items[1][3] == gear.localised_name)

          -- Invalid remote-style values leave each previously accepted field
          -- untouched, including unknown selected and hidden technologies.
          library.open(player, {status = 5, sort = "invalid", page = 30001,
            selected = "unknown", hidden = {gear.name, "unknown"}})
          view = storage.mir_library.players[1]
          assert(view.status == 1 and view.sort == "name-desc" and view.page == 7
            and view.selected == gear.name and view.hidden[foreign.name]
            and not view.hidden[gear.name])

          -- A real filter operation resets the persisted historical page; the
          -- continuous current list deliberately does not pretend to paginate.
          local query = research_filters(root)["mir_library_query"]
          query.text = "research_gears"
          library.on_gui_text_changed({player_index = 1, element = query})
          view = storage.mir_library.players[1]
          assert(view.page == 1 and view.query == "research_gears")

          root = player.gui.screen["mir_research_browser"]
          local sort = research_filters(root)["mir_library_filter_grid"]["mir_library_sort_field"]["mir_library_sort"]
          sort.selected_index = 2
          library.on_gui_selection_state_changed({player_index = 1, element = sort})
          view = storage.mir_library.players[1]
          assert(view.sort == "native" and view.stable_sort == "native" and view.page == 1)

          local status = research_filters(root)["mir_library_filter_grid"]["mir_library_status_field"]["mir_library_status"]
          status.selected_index = 4
          library.on_gui_selection_state_changed({player_index = 1, element = status})
          view = storage.mir_library.players[1]
          assert(view.status == 4 and view.page == 1)
        ''')

    def test_real_model_host_preserves_hidden_visibility_and_full_family_callbacks(self):
        self.lua.execute('''
          package.preload["research.catalogue"] = function()
            return {internal_credit_ids = function() return {} end, prepare = function() end,
              inactive_plates = function() return {} end, declared = function()
              return {
                {id = "recipe-prod-research_gears-1", family = "research_gears", progression = 1,
                  native_order = "p[research_gears]"},
                {id = "agricultural-growth-speed", family = "research_agricultural_growth_speed", progression = 2,
                  native_order = "p[agricultural-growth-speed]"},
                {id = "spoilage-preservation", family = "research_spoilage_preservation", progression = 3,
                  native_order = "p[spoilage-preservation]"}
              }
            end}
          end
          package.preload["presentation.library_model"] = nil
          package.loaded["research.catalogue"], package.loaded["presentation.library_model"] = nil, nil
          boot()
          local native_queue, native_current = player.force.research_queue, player.force.current_research

          gear.localised_name = {"technology-name.more-infinite-research.research_gears", "Iron gear wheel"}
          -- The actual model receives authored descriptor metadata. Its gear
          -- selector is declaration-only: the foreign force row must not
          -- leak into it or cause a native catalogue traversal.
          library.open(player, {family = "research_gears", page = 7})
          local view = storage.mir_library.players[1]
          local root = player.gui.screen["mir_research_browser"]
          local filters, content = research_filters(root), research_content(root)
          local family, visibility = filters["mir_library_filter_grid"]["mir_library_family_field"]["mir_library_family"], filters["mir_library_filter_grid"]["mir_library_visibility_field"]["mir_library_visibility"]
          assert(view.family == "research_gears" and view.visibility == 1 and view.page == 7)
          assert(family.selected_index == 5 and visibility.selected_index == 1)
          assert(family.items[5] == gear.localised_name,
            "authored family caption dropped the complete native localization parameters")
          assert(#player.translation_requests == 1)
          assert(#content["mir_library_list_pane"]["mir_library_results"].items == 1
            and content["mir_library_list_pane"]["mir_library_results"].items[1][3] == gear.localised_name)

          library.close(player); library.on_load(); library.open(player)
          root = player.gui.screen["mir_research_browser"]
          filters, content = research_filters(root), research_content(root)
          family, visibility = filters["mir_library_filter_grid"]["mir_library_family_field"]["mir_library_family"], filters["mir_library_filter_grid"]["mir_library_visibility_field"]["mir_library_visibility"]
          assert(storage.mir_library.players[1].family == "research_gears"
            and filters["mir_library_filter_grid"]["mir_library_family_field"]["mir_library_family"].selected_index == 5
            and #content["mir_library_list_pane"]["mir_library_results"].items == 1
            and content["mir_library_list_pane"]["mir_library_results"].items[1][3] == gear.localised_name)

          -- External is the published native scope. It is the only selector
          -- here that includes the actual foreign technology.
          family = filters["mir_library_filter_grid"]["mir_library_family_field"]["mir_library_family"]
          family.selected_index = 3
          library.on_gui_selection_state_changed({player_index = 1, element = family})
          view = storage.mir_library.players[1]
          assert(view.family == "external" and view.page == 1
            and #content["mir_library_list_pane"]["mir_library_results"].items == 1
            and content["mir_library_list_pane"]["mir_library_results"].items[1][3] == foreign.localised_name)

          -- Remote-style input stays strict and cannot replace a persisted
          -- hidden-only selection or its explicitly retained page.
          library.open(player, {hidden = {foreign.name}, visibility = 2, page = 7})
          for _, invalid in ipairs({0, 4, 1.5, "2", 0/0}) do
            library.open(player, {visibility = invalid})
            view = storage.mir_library.players[1]
            assert(view.visibility == 2 and view.page == 7)
          end
          library.open(player, {family = "unknown-family"})
          view = storage.mir_library.players[1]
          assert(view.family == "external" and view.visibility == 2 and view.page == 7)
          local foreign_root = player.gui.screen.add{type = "frame", name = "foreign-visibility-frame"}
          local foreign_filters = foreign_root.add{type = "flow", name = "mir_library_filters"}
          local spoof = foreign_filters.add{type = "drop-down", name = "mir_library_visibility", selected_index = 1}
          library.on_gui_selection_state_changed({player_index = 1, element = spoof})
          view = storage.mir_library.players[1]
          assert(view.visibility == 2 and view.page == 7, "foreign GUI changed hidden visibility")
          visibility.selected_index = 3
          library.on_gui_selection_state_changed({player_index = 1, element = visibility})
          view = storage.mir_library.players[1]
          assert(view.visibility == 3 and view.page == 1)
          assert(availability_entries(root)["mir_library_availability_empty"] == nil)
          assert(availability_entries(root)["mir_library_availability_1"].caption[2][1]
              == "technology-name.more-infinite-research.research_agricultural_growth_speed"
            and availability_entries(root)["mir_library_availability_2"].caption[2][1]
              == "technology-name.more-infinite-research.research_spoilage_preservation")
          family.selected_index = 7
          library.on_gui_selection_state_changed({player_index = 1, element = family})
          view = storage.mir_library.players[1]
          assert(view.family == "external" and view.page == 1, "invalid owned family was accepted")

          visibility.selected_index = 1
          library.on_gui_selection_state_changed({player_index = 1, element = visibility})
          view = storage.mir_library.players[1]
          assert(view.visibility == 1 and view.page == 1 and view.scroll == 1)
          assert(#content["mir_library_list_pane"]["mir_library_results"].items == 0)
          assert(player.force.research_queue == native_queue and player.force.current_research == native_current
            and player.force.research_progress == .5 and gear.level == 3 and gear.enabled == false)
        ''')

    def test_configuration_migrates_published_browser_view_without_dropping_later_fidelity_fields(self):
        self.lua.execute(r'''
          package.preload["research.catalogue"], package.preload["presentation.library_model"] = nil, nil
          package.loaded["research.catalogue"], package.loaded["presentation.library_model"] = nil, nil
          boot()
          -- Independent captured schema-3 shape from the published 4.7 browser.
          -- These values are deliberately not derived from MIR5 migration code.
          local historical = {
            schema = 3, mode = 3, status = 2, page = 7, search = "historical gear",
            tab = "settings", setting_selection = "ips-cost-base-research_gears",
            settings_scope = "options", effect_page = 4, family = "all",
            sort = "name-asc", stable_sort = "native", settings_search = "cost tuning",
            visibility = 2, selected = gear.name, location = {x = 12, y = 19},
            scroll = 6, hidden = {["foreign-research"] = true},
            geometry = {width = 900, height = 700},
            report_settings = false, report_omissions = true,
            report_destination = "script-output/browser-1-42.txt"
          }
          local published_availability = {schema = 3, tab = "research", visibility = 3,
            family = "mir", mode = 1, status = 1, page = 1, sort = "progression"}
          storage.mir = {research_browser = {players = {
            [1] = historical, [2] = published_availability
          }}}
          local old = player.gui.screen.add{type = "frame", name = "mir_research_browser"}
          old.location = {x = 55, y = 66}
          old.add{type = "tabbed-pane", name = "mir_browser_tabs"}

          library.on_configuration_changed()

          local state = storage.mir_library
          local view = state.players[1]
          assert(view.query == "historical gear" and view.family == "all" and view.status == 2 and view.mode == 3)
          assert(view.selected == gear.name and view.scroll == 6 and view.page == 7 and view.visibility == 2)
          assert(view.sort == "name-asc" and view.stable_sort == "native"
            and view.hidden["foreign-research"])
          assert(view.tab == "settings" and view.settings_scope == "options"
            and view.settings_query == "cost tuning" and view.setting_selected == "ips-cost-base-research_gears")
          assert(view.geometry.width == 900 and view.geometry.height == 700)
          assert(state.players[2].tab == "research" and state.players[2].visibility == 3)
          -- The current frame location is the starting point, then the
          -- oversized saved frame is clamped fully onto the display.
          assert(view.location.x == 55 and view.location.y == 24)
          assert(storage.mir.research_browser.players[1] == historical)
          local preserved = state.legacy_browser
          assert(preserved.version == 1 and preserved.source == "storage.mir.research_browser")
          assert(preserved.authoritative_source == "storage.mir.research_browser")
          assert(preserved.snapshot_status[1].complete and not preserved.snapshot_status[1].truncated)
          assert(preserved.players[2].visibility == 3)
          local saved = preserved.players[1]
          assert(saved.mode == 3 and saved.status == 2 and saved.page == 7)
          assert(saved.tab == "settings" and saved.settings_scope == "options")
          assert(saved.sort == "name-asc" and saved.stable_sort == "native")
          assert(saved.settings_search == "cost tuning" and saved.visibility == 2)
          assert(saved.hidden["foreign-research"] and saved.geometry.width == 900)
          assert(saved.report_settings == false and saved.report_omissions == true)
          assert(old.valid == false)
          local root = player.gui.screen["mir_research_browser"]
          assert(root and root ~= old and research_filters(root) and root["mir_library_tabs"] and research_content(root))
          assert(player.shortcut_toggled == true)
        ''')

    def test_delivered_tabs_show_effective_startup_settings_and_keep_native_queue_authoritative(self):
        self.lua.execute(r'''
          boot()
          helpers = {
            encode_string = function(text) return text end,
            decode_string = function(text) return text end,
            json_to_table = function(text)
              if text == "library-profile" then return {
                schema = 1, kind = "mir-settings-profile", settings = {
                  ["ips-cost-base-research_gears"] = 777
                }
              } end
            end
          }
          settings = {startup = {
            ["ips-enable-research_gears"] = {value = false},
            ["ips-cost-base-research_gears"] = {value = 4242},
            ["mir-settings-profile-import"] = {value = "MIRSET1:library-profile"}
          }}
          library.open(player, {tab = "settings", settings_scope = "research", settings_search = "research_gears"})
          local root = player.gui.screen["mir_research_browser"]
          local tabs = root["mir_library_tabs"]
          assert(tabs.type == "tabbed-pane" and #tabs._tabs == 4 and tabs.selected_tab_index == 3)
          local settings_content = tabs["mir_library_settings_content"]
          local settings_dynamic = settings_content["mir_library_settings_dynamic"]
          assert(storage.mir_library.players[1].tab == "settings"
            and settings_dynamic["mir_library_settings_count"].caption[1] == "mir-browser.settings-count")
          local enabled = settings_dynamic["mir_library_settings_detail"].mir_library_settings_fields["mir_library_setting_1_value"]
          assert(enabled.caption[1] == "mir-browser.setting-with-default" and enabled.caption[2][1] == "mir-browser.setting-off"
            and enabled.tooltip[2][1] == "mir-browser.setting-off"
            and enabled.tooltip[3][1] == "mir-browser.setting-on"
            and enabled.tooltip[4][1] == "mir-browser.source-direct")
          local enabled_source = settings_dynamic["mir_library_settings_detail"].mir_library_settings_fields["mir_library_setting_1_source"]
          assert(enabled_source==nil and enabled.tooltip[4][1]=="mir-browser.source-direct")
          local cost = settings_dynamic["mir_library_settings_detail"].mir_library_settings_fields["mir_library_setting_2_value"]
          assert(cost.caption[1]=="mir-browser.setting-with-default" and cost.caption[2] == "777" and cost.tooltip[1] == "mir-browser.setting-provenance"
            and cost.tooltip[2] == "4242" and cost.tooltip[4][1] == "mir-browser.source-mirset1")
          local settings_query = settings_content["mir_library_settings_query"]
          settings_query.text = "gears"
          library.on_gui_text_changed({player_index = 1, element = settings_query})
          assert(settings_content["mir_library_settings_query"] == settings_query
            and settings_query.valid and settings_query.text == "gears")
          local settings_list = settings_dynamic["mir_library_settings_list"]
          settings_list.selected_index = 1
          library.on_gui_selection_state_changed({player_index = 1, element = settings_list})
          assert(storage.mir_library.players[1].setting_selected == "research_gears"
            and settings_content["mir_library_settings_query"] == settings_query)
          assert(#player.translation_requests > 0,
            "settings view should request translated setting labels for localized search")

          tabs.selected_tab_index = 2
          library.on_gui_selected_tab_changed({player_index = 1, element = tabs})
          local queue = tabs["mir_library_queue_content"]
          assert(storage.mir_library.players[1].tab == "queue"
            and #queue["mir_library_queue_list"].items == 1)
          local original_queue, original_current, original_progress = player.force.research_queue,
            player.force.current_research, player.force.research_progress
          queue["mir_library_queue_list"].selected_index = 1
          library.on_gui_selection_state_changed({player_index = 1, element = queue["mir_library_queue_list"]})
          assert(storage.mir_library.players[1].tab == "research"
            and storage.mir_library.players[1].selected == gear.name)
          assert(player.force.research_queue == original_queue and player.force.current_research == original_current
            and player.force.research_progress == original_progress)

          -- Published callers could still request Availability. It routed to
          -- Research's third visibility choice rather than a fifth tab.
          library.open(player, {tab = "availability"})
          assert(storage.mir_library.players[1].tab == "research"
            and storage.mir_library.players[1].visibility == 3)
          assert(availability_entries(root)["mir_library_availability_empty"] == nil)
          assert(availability_entries(root)["mir_library_availability_1"] ~= nil
            and availability_entries(root)["mir_library_availability_2"] ~= nil)
          tabs.selected_tab_index = 4
          library.on_gui_selected_tab_changed({player_index = 1, element = tabs})
          assert(debug_tools(tabs["mir_library_help_content"])["mir_library_help_versions"].caption[1]
            == "mir-browser.debug-versions")
          library.open(player,{tab="settings",settings_scope="research"})
          local toolbar=settings_content.mir_library_settings_toolbar
          assert(toolbar.mir_library_settings_research.toggled==true
            and toolbar.mir_library_settings_options.toggled==false)
          library.on_gui_click({player_index=1,element=toolbar.mir_library_settings_options})
          assert(storage.mir_library.players[1].settings_scope=="options"
            and toolbar.mir_library_settings_options.toggled==true
            and toolbar.mir_library_settings_research.toggled==false,
            "the native scope indicator must follow the actual saved view")
          library.on_gui_click({player_index=1,element=toolbar.mir_library_settings_research})
          assert(toolbar.mir_library_settings_research.toggled==true
            and toolbar.mir_library_settings_options.toggled==false)
          assert(player.force.research_queue==original_queue and player.force.current_research==original_current
            and player.force.research_progress==original_progress)
        ''')

    def test_localized_settings_search_survives_load_without_rebuilding_its_request_scope(self):
        self.lua.execute(r'''
          boot()
          local catalog = require("research.settings")
          local names, specs, setting_prototype = catalog.registered_names(), {}, nil
          for _, prototype in ipairs(catalog.prototypes()) do specs[prototype.name] = prototype end
          local target = names[1]
          assert(type(target) == "string" and specs[target] and specs[target].localised_name)
          local scope = catalog.spec(target).stream and "research" or "options"
          library.open(player, {tab="settings", settings_scope=scope})
          assert(#player.translation_requests > 0)
          local target_request
          for _, request in ipairs(player.translation_requests) do
            local function equal(left, right)
              if type(left) ~= type(right) then return false end
              if type(left) ~= "table" then return left == right end
              for key, value in pairs(left) do if not equal(value, right[key]) then return false end end
              for key in pairs(right) do if left[key] == nil then return false end end
              return true
            end
            if equal(request.localised, specs[target].localised_name) then target_request = request; break end
          end
          assert(target_request, "the settings translation batch omitted its first declared label")

          package.loaded["runtime.library"] = nil
          library = require("runtime.library")
          library.on_load()
          library.on_string_translated({player_index=1, id=target_request.id,
            translated=true, result="localized-setting-needle"})

          local root = player.gui.screen["mir_research_browser"]
          local content = root["mir_library_tabs"]["mir_library_settings_content"]
          local query = content["mir_library_settings_query"]
          query.text = "localized-setting-needle"
          library.on_gui_text_changed({player_index=1, element=query})
          local dynamic = content["mir_library_settings_dynamic"]
          local list = dynamic["mir_library_settings_list"]
          assert(#list.items == 1 and dynamic["mir_library_settings_count"].caption[2] == 1,
            "the localized field label should find its group after loading")
        ''')

    def test_german_localized_settings_search_casefolds_after_late_translation_and_reopen(self):
        self.lua.execute(r'''
          package.preload["presentation.library_model"] = nil
          package.loaded["presentation.library_model"] = nil
          local sharp_s = string.char(195, 159)
          local upper_o, lower_o = string.char(195, 150), string.char(195, 182)
          local normalizer_calls = {}
          helpers = {multilingual_to_lower = function(value)
            normalizer_calls[#normalizer_calls + 1] = value
            value = value:gsub(upper_o, lower_o)
            return (value:gsub("[A-Z]", function(letter) return string.char(string.byte(letter) + 32) end))
          end}
          local localized_label = "Gr" .. lower_o .. sharp_s .. "e der Forschung"
          local uppercase_query = "GR" .. upper_o .. "SSE"
          boot()
          player.locale = "de"
          local catalog = require("research.settings")
          local specs = {}
          for _, prototype in ipairs(catalog.prototypes()) do specs[prototype.name] = prototype end
          local target = assert(catalog.registered_names()[1])
          local scope = catalog.spec(target).stream and "research" or "options"
          local function equal(left, right)
            if type(left) ~= type(right) then return false end
            if type(left) ~= "table" then return left == right end
            for key, value in pairs(left) do if not equal(value, right[key]) then return false end end
            for key in pairs(right) do if left[key] == nil then return false end end
            return true
          end
          local function target_request(first)
            for index=first or 1,#player.translation_requests do
              local request = player.translation_requests[index]
              if equal(request.localised, specs[target].localised_name) then return request end
            end
            return nil
          end
          local root = library.open(player, {tab="settings", settings_scope=scope})
          local request = assert(target_request(), "settings label was not requested for translation")
          library.on_string_translated({player_index=1,id=request.id,translated=true,
            result=localized_label})
          local content = root.mir_library_tabs.mir_library_settings_content
          local query = content.mir_library_settings_query
          query.text = uppercase_query
          library.on_gui_text_changed({player_index=1,element=query})
          local dynamic = content.mir_library_settings_dynamic
          assert(#dynamic.mir_library_settings_list.items == 1
            and dynamic.mir_library_settings_count.caption[2] == 1
            and storage.mir_library.players[1].settings_query == uppercase_query,
            "late German settings translation did not casefold the query")
          library.close(player)
          root = library.open(player, {tab="settings"})
          content = root.mir_library_tabs.mir_library_settings_content
          assert(content.mir_library_settings_query.text == uppercase_query
            and storage.mir_library.players[1].settings_query == uppercase_query,
            "reopening lost the saved localized settings query")
          assert(#normalizer_calls > 0, "Settings did not call the injected native normalizer")
        ''')

    def test_settings_search_preserves_literal_repeated_spacing(self):
        self.lua.execute(r'''
          boot()
          local catalog = require("research.settings")
          local specs = {}
          for _, prototype in ipairs(catalog.prototypes()) do specs[prototype.name] = prototype end
          local target = assert(catalog.registered_names()[1])
          local scope = catalog.spec(target).stream and "research" or "options"
          local function equal(left, right)
            if type(left) ~= type(right) then return false end
            if type(left) ~= "table" then return left == right end
            for key, value in pairs(left) do if not equal(value, right[key]) then return false end end
            for key in pairs(right) do if left[key] == nil then return false end end
            return true
          end
          local root = library.open(player, {tab="settings", settings_scope=scope})
          local request
          for _, candidate in ipairs(player.translation_requests) do
            if equal(candidate.localised, specs[target].localised_name) then request = candidate; break end
          end
          assert(request, "settings label was not requested for the literal-spacing control")
          library.on_string_translated({player_index=1,id=request.id,translated=true,
            result="literal--spacing"})
          local content = root.mir_library_tabs.mir_library_settings_content
          local query = content.mir_library_settings_query
          query.text = "literal spacing"
          library.on_gui_text_changed({player_index=1,element=query})
          local dynamic = content.mir_library_settings_dynamic
          assert(#dynamic.mir_library_settings_list.items == 0
            and dynamic.mir_library_settings_count.caption[2] == 0,
            "settings search must retain repeated spacing after literal hyphen replacement")
        ''')

    def test_new_tab_and_settings_callbacks_do_not_claim_an_unowned_gui(self):
        self.lua.execute(r'''
          boot()
          local foreign = player.gui.screen.add{type = "frame", name = "mir_research_browser"}
          local tabs = foreign.add{type = "tabbed-pane", name = "mir_library_tabs"}
          tabs.selected_tab_index = 2
          local settings_content = tabs.add{type = "flow", name = "mir_library_settings_content"}
          local settings_query = settings_content.add{type = "textfield", name = "mir_library_settings_query", text = "foreign"}
          local settings_list = settings_content.add{type = "list-box", name = "mir_library_settings_list", selected_index = 1}
          local toolbar = settings_content.add{type = "flow", name = "mir_library_settings_toolbar"}
          local options = toolbar.add{type = "button", name = "mir_library_settings_options"}
          local queue_content = tabs.add{type = "flow", name = "mir_library_queue_content"}
          local queue_list = queue_content.add{type = "list-box", name = "mir_library_queue_list", selected_index = 1}

          library.on_gui_selected_tab_changed({player_index = 1, element = tabs})
          library.on_gui_text_changed({player_index = 1, element = settings_query})
          library.on_gui_selection_state_changed({player_index = 1, element = settings_list})
          library.on_gui_selection_state_changed({player_index = 1, element = queue_list})
          library.on_gui_click({player_index = 1, element = options})
          assert(next(storage) == nil and foreign.valid and settings_query.text == "foreign")
        ''')

    def test_configuration_marks_a_bounded_legacy_snapshot_without_mutating_its_authoritative_bucket(self):
        self.lua.execute(r'''
          boot()
          local historical = {schema = 3, search = "old", family = "all"}
          for index = 1, 600 do historical["retained-" .. index] = index end
          storage.mir = {research_browser = {players = {[1] = historical}}}

          library.on_configuration_changed()

          local preserved = storage.mir_library.legacy_browser
          local status = preserved.snapshot_status[1]
          assert(preserved.authoritative_source == "storage.mir.research_browser")
          assert(not status.complete and status.truncated and status.entry_limited)
          -- The exact historical record remains the full-fidelity authority.
          assert(storage.mir.research_browser.players[1] == historical)
          assert(historical["retained-600"] == 600)
        ''')

    def test_configuration_preserves_newer_private_view_and_does_not_claim_same_named_foreign_root(self):
        self.lua.execute(r'''
          boot()
          storage.mir_library = {
            schema = 1,
            players = {[1] = {
              schema = 1, query = "newer private query", family = "mir",
              selected = nil, location = {x = 7, y = 8}, scroll = 3
            }}
          }
          local historical = {
            schema = 3, mode = 1, status = 1, page = 1, search = "old query",
            tab = "research", family = "external", sort = "progression",
            stable_sort = "progression", settings_search = "", visibility = 1,
            selected = gear.name, location = {x = 10, y = 20}, scroll = 9
          }
          storage.mir = {research_browser = {players = {[1] = historical}}}
          local foreign = player.gui.screen.add{type = "frame", name = "mir_research_browser"}
          foreign.add{type = "flow", name = "unrelated_same_named_child"}

          library.on_configuration_changed()

          local view = storage.mir_library.players[1]
          assert(view.query == "newer private query" and view.family == "mir" and view.status == 1)
          assert(view.location.x == 7 and view.location.y == 8 and view.scroll == 3)
          assert(storage.mir_library.legacy_browser.players[1].family == "external")
          assert(foreign.valid and player.gui.screen["mir_research_browser"] == foreign)
          assert(player.shortcut_toggled == nil)
        ''')

    def test_source_keeps_event_registration_and_old_compiler_outside_the_slice(self):
        source = (ROOT / "source/runtime/library.lua").read_text()
        self.assertNotIn("script.on_event", source)
        self.assertNotIn("script.on_nth_tick", source)
        self.assertNotIn("remote.add_interface", source)
        self.assertNotIn("prototypes.mir", source)
        self.assertNotIn("force.caps", source)
        self.assertNotIn("game.create_player", source)
        self.assertNotIn("force.research_queue =", source)
        self.assertNotIn("force.add_research", source)
        self.assertNotIn("force.cancel_current_research", source)
        bootstrap = (ROOT / "source/runtime/bootstrap.lua").read_text()
        self.assertIn("library.has_library_gui_name", bootstrap)
        self.assertIn("on_gui_selected_tab_changed", bootstrap)


    def test_help_report_choices_are_owned_personal_retained_and_do_not_export_on_refresh(self):
        self.lua.execute(r'''
          local encodes,writes=0,{}
          script={active_mods={base="2.1.23",["more-infinite-research"]="5.0.21001"}}
          helpers={game_version="2.1.23",encode_string=function(text) encodes=encodes+1; return text end,
            decode_string=function(text) return text end,json_to_table=function() return nil end,
            write_file=function(path,data,append,index) writes[#writes+1]={path=path,data=data,index=index} end}
          boot()
          player.print=function() end
          local root=library.open(player,{tab="help"})
          local help=root.mir_library_tabs.mir_library_help_content
          local settings_box,omissions_box=debug_tools(help).mir_library_report_settings,debug_tools(help).mir_library_report_omissions
          assert(settings_box and settings_box.type=="checkbox" and settings_box.state==false)
          assert(omissions_box and omissions_box.type=="checkbox" and omissions_box.state==false)
          local preview=debug_report(help).mir_library_report_preview
          assert(preview and preview.read_only and preview.word_wrap and #writes==0 and encodes==0)
          settings_box.state=true
          library.on_gui_checked_state_changed({player_index=1,element=settings_box})
          assert(storage.mir_library.players[1].report_settings==true and encodes==1 and #writes==0,
            "report setting="..tostring(storage.mir_library.players[1].report_settings).." encodes="..encodes
              .." writes="..#writes.." preview="..preview.text:sub(1,180))
          omissions_box.state=true
          library.on_gui_checked_state_changed({player_index=1,element=omissions_box})
          assert(storage.mir_library.players[1].report_omissions==true and #writes==0)
          local after_change=encodes
          local text=preview.text
          library.open(player,{tab="help"})
          assert(debug_report(help).mir_library_report_preview==preview and preview.text==text and encodes==after_change)
          player.force.research_progress=.75
          library.on_gui_click({player_index=1,element=debug_tools(help).mir_library_report_refresh})
          assert(preview.text:find("Current research progress: 0.75",1,true))
          assert(#writes==0 and encodes==after_change+1)
          after_change=encodes
          local foreign_root=gui_container(nil).add({name="mir_research_browser",tags={}})
          local foreign_help=foreign_root.add({name="mir_library_tabs"}).add({name="mir_library_help_content"})
          local foreign_box=foreign_help.add({name="mir_library_report_settings",type="checkbox",state=false})
          library.on_gui_checked_state_changed({player_index=1,element=foreign_box})
          library.on_gui_checked_state_changed({player_index=2,element=settings_box})
          assert(storage.mir_library.players[1].report_settings==true and #writes==0 and encodes==after_change)
          preview.focus=function() preview.focused=true end
          preview.select_all=function() preview.selected_all=true end
          library.on_gui_click({player_index=1,element=debug_report(help).mir_library_report_select})
          assert(preview.focused and preview.selected_all and #writes==0)
          library.on_gui_click({player_index=1,element=debug_report(help).mir_library_export_diagnostics})
          assert(#writes==2 and writes[2].data==preview.text and writes[2].index==1)
          assert(debug_report(help).mir_library_export_profile.style.maximal_width
            <=debug_report(help).style.maximal_width,
            "an exported profile must fit inside the restored report pane")
          library.close(player)
          local closed_encodes=encodes
          library.on_gui_checked_state_changed({player_index=1,element=settings_box})
          assert(encodes==closed_encodes and #writes==2)
          package.loaded["runtime.library"]=nil
          library=require("runtime.library")
          library.on_load()
          root=library.open(player,{tab="help"})
          help=root.mir_library_tabs.mir_library_help_content
          assert(debug_tools(help).mir_library_report_settings.state and debug_tools(help).mir_library_report_omissions.state)
        ''')

    def test_report_choices_and_previews_stay_separate_for_players_sharing_a_force(self):
        self.lua.execute(r'''
          helpers={write_file=function() error("preview wrote a file") end,
            encode_string=function() error("unchecked preview encoded settings") end}
          boot()
          local peer={valid=true,index=2,name="Bob",locale="de",connected=true,force=player.force,
            gui={screen=gui_container(nil)},display_resolution=player.display_resolution,display_scale=1}
          game.get_player=function(index) return index==1 and player or index==2 and peer or nil end
          local first=library.open(player,{tab="help"}).mir_library_tabs.mir_library_help_content
          local second=library.open(peer,{tab="help"}).mir_library_tabs.mir_library_help_content
          debug_tools(first).mir_library_report_omissions.state=true
          library.on_gui_checked_state_changed({player_index=1,element=debug_tools(first).mir_library_report_omissions})
          assert(storage.mir_library.players[1].report_omissions==true)
          assert(storage.mir_library.players[2].report_omissions==false)
          assert(debug_report(first).mir_library_report_preview.text:find("authored availability",1,true))
          assert(not debug_report(second).mir_library_report_preview.text:find("authored availability",1,true))
          library.on_gui_checked_state_changed({player_index=2,element=debug_tools(first).mir_library_report_omissions})
          assert(storage.mir_library.players[2].report_omissions==false)
          assert(debug_tools(second).mir_library_report_omissions.state==false)
          library.on_player_removed({player_index=2})
          assert(storage.mir_library.players[2]==nil)
        ''')

    def test_existing_beta_help_pane_gains_report_controls_and_configuration_syncs_its_choices(self):
        self.lua.execute(r'''
          local encodes,writes=0,0
          script={active_mods={base="2.1.23",["more-infinite-research"]="5.0.21001"}}
          helpers={game_version="2.1.23",encode_string=function(text) encodes=encodes+1; return text end,
            decode_string=function(text) return text end,json_to_table=function() return nil end,
            write_file=function() writes=writes+1 end}
          boot()
          local root=library.open(player,{tab="help"})
          local help=root.mir_library_tabs.mir_library_help_content
          -- Exact published501 Help shape: two labels, export button and
          -- privacy guidance. Its root/tab ownership already matches MIR5.
          help.clear()
          help.add({type="label",name="mir_library_help_summary"})
          help.add({type="label",name="mir_library_help_queue"})
          help.add({type="button",name="mir_library_export_diagnostics"})
          help.add({type="label",name="mir_library_export_privacy"})
          library.on_configuration_changed({})
          library.on_native_refresh_tick()
          assert(debug_tools(help).mir_library_report_settings and debug_tools(help).mir_library_report_omissions,
            "existing beta Help did not gain the new controls")
          assert(debug_report(help).mir_library_report_preview and encodes==0 and writes==0)
          storage.mir={research_browser={players={[1]={report_settings=true,report_omissions=true}}}}
          storage.mir_library.players[1].report_settings=nil
          storage.mir_library.players[1].report_omissions=nil
          library.on_configuration_changed({})
          library.on_native_refresh_tick()
          assert(debug_tools(help).mir_library_report_settings.state and debug_tools(help).mir_library_report_omissions.state)
          assert(encodes==1 and writes==0)
          local preview=debug_report(help).mir_library_report_preview
          library.on_native_state_changed({force=player.force})
          library.on_native_refresh_tick()
          assert(encodes==1 and writes==0 and debug_report(help).mir_library_report_preview==preview)
        ''')

    def test_removed_player_report_choices_are_not_resurrected_from_retained_legacy_history(self):
        self.lua.execute(r'''
          boot()
          storage.mir={research_browser={players={[1]={search="old-account-private-query",
            report_settings=true,report_omissions=true}}}}
          library.on_configuration_changed({})
          local preserved=storage.mir_library.legacy_browser.players[1]
          assert(preserved.report_settings==true)
          library.on_player_removed({player_index=1})
          player.name="Different account"
          library.on_configuration_changed({})
          assert(storage.mir_library.players[1]==nil,"removed legacy player was imported again")
          library.open(player)
          assert(storage.mir_library.players[1].report_settings==false)
          assert(storage.mir_library.players[1].report_omissions==false)
          assert(storage.mir_library.players[1].query=="")
          assert(storage.mir_library.legacy_browser.players[1]==preserved)
          assert(preserved.search=="old-account-private-query" and preserved.report_settings==true)
        ''')

    def test_configuration_restores_legacy_report_choices_without_overwriting_current_choices(self):
        self.lua.execute(r'''
          boot()
          storage.mir={research_browser={players={[1]={report_settings=false,report_omissions=true}}}}
          library.on_configuration_changed({})
          local view=storage.mir_library.players[1]
          assert(view.report_settings==false and view.report_omissions==true)
          view.report_settings=true
          view.report_omissions=false
          library.on_configuration_changed({})
          assert(storage.mir_library.players[1].report_settings==true)
          assert(storage.mir_library.players[1].report_omissions==false)
          storage.mir=nil
          view=storage.mir_library.players[1]
          view.report_settings=nil
          view.report_omissions=nil
          library.on_configuration_changed({})
          assert(storage.mir_library.players[1].report_settings==false)
          assert(storage.mir_library.players[1].report_omissions==true)
          local before=storage.mir_library.players[1]
          library.on_load()
          assert(storage.mir_library.players[1]==before and before.report_omissions==true)
        ''')

    def test_support_exports_are_owned_local_and_inactive_on_research_views(self):
        def decode(text):
            try:
                value = json.loads(text)
            except (ValueError, TypeError):
                return None
            return self.lua.table_from(value, recursive=True)

        self.lua.globals().decode_export_json = decode
        self.lua.execute('''
          writes, messages = {}, {}
          helpers={game_version="2.1.23",json_to_table=decode_export_json,
            encode_string=function(text) return text end,decode_string=function(text) return text end,
            write_file=function(path,data,append,index)
              writes[#writes+1]={path=path,data=data,append=append,index=index}
            end}
          boot()
          player.name="Alice"
          player.print=function(message) messages[#messages+1]=message end
          script={active_mods={base="2.1.23",["more-infinite-research"]="5.0.21000"}}
          local before_level,before_enabled,before_progress=gear.level,gear.enabled,player.force.research_progress
          local root=library.open(player,{tab="research"})
          library.open(player,{tab="research"})
          assert(#writes==0)
          library.open(player,{tab="settings"})
          local content=root.mir_library_tabs.mir_library_settings_content
          local toolbar=content.mir_library_settings_toolbar
          local full=toolbar.mir_library_export_settings
          assert(full and toolbar.mir_library_export_compact and #writes==0 and not content.scrolled_to_element)
          library.on_gui_click({player_index=2,element=full})
          assert(#writes==0 and not content.scrolled_to_element)
          library.on_gui_click({player_index=1,element=full})
          assert(#writes==1 and writes[1].index==1 and writes[1].append==false)
          local preview=content.mir_library_export_profile
          assert(preview.read_only and preview.text .. "\\n"==writes[1].data)
          assert(content.scrolled_to_element==preview and content.scroll_to_element_calls==1,
            "successful export must reveal its copyable result in the settings page")
          library.on_gui_click({player_index=1,element=toolbar.mir_library_export_compact})
          assert(#writes==2 and not preview.valid)
          assert(content.mir_library_export_profile.text .. "\\n"==writes[2].data)
          local compact_preview=content.mir_library_export_profile
          assert(content.scrolled_to_element==compact_preview and content.scroll_to_element_calls==2)
          local writer=helpers.write_file
          helpers.write_file=function() error("disk denied") end
          library.on_gui_click({player_index=1,element=full})
          assert(#writes==2 and not compact_preview.valid and content.mir_library_export_profile==nil)
          assert(content.scroll_to_element_calls==2, "failed export must not scroll")
          assert(messages[#messages]:find("export failed",1,true))
          helpers.write_file=writer
          local foreign_screen=gui_container(nil)
          local foreign_root=foreign_screen.add({name="mir_research_browser",tags={}})
          local tabs=foreign_root.add({name="mir_library_tabs"})
          local settings_tab=tabs.add({name="mir_library_settings_content"})
          local foreign_toolbar=settings_tab.add({name="mir_library_settings_toolbar"})
          library.on_gui_click({player_index=1,element=foreign_toolbar.add({name="mir_library_export_settings"})})
          assert(#writes==2)
          library.open(player,{tab="help"})
          local help=root.mir_library_tabs.mir_library_help_content
          library.on_gui_click({player_index=1,element=debug_tools(help).mir_library_export_settings})
          assert(#writes==3 and help.scrolled_to_element==debug_report(help).mir_library_export_profile
            and help.scroll_to_element_calls==1)
          library.on_gui_click({player_index=1,element=debug_report(help).mir_library_export_diagnostics})
          assert(#writes==5 and writes[4].index==1 and writes[5].index==1)
          assert(writes[5].path=="more-infinite-research/mir.log")
          assert(help.scrolled_to_element==debug_report(help).mir_library_export_profile
            and help.scroll_to_element_calls==2)
          library.open(player,{tab="settings"})
          helpers.encode_string=function() return string.rep("x",1048577) end
          library.on_gui_click({player_index=1,element=full})
          local file_only=content.mir_library_export_profile
          assert(#writes==6 and file_only.type=="label" and content.scrolled_to_element==file_only
            and content.scroll_to_element_calls==3, "file-only result must also be visible")
          assert(gear.level==before_level and gear.enabled==before_enabled and player.force.research_progress==before_progress)
          library.close(player)
          library.on_gui_click({player_index=1,element=full})
          assert(#writes==6)
        ''')


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lua-runtime-dir", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.lua_runtime_dir.resolve(strict=True)))
    from lupa.lua52 import LuaRuntime
    result = unittest.TextTestRunner(verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(LibraryTests))
    sys.exit(0 if result.wasSuccessful() else 1)
