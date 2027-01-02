"""Pure controls for dormant, descriptor-bounded native migration-credit accounting."""
import argparse
from pathlib import Path
import sys
import tempfile
import unittest

from native_credit_world import build_native_credit_runtime_world, install_native_family_paid_world


ROOT = Path(__file__).resolve().parents[1]
PLAYER = ROOT / "source"


class NativeCreditRuntimeTests(unittest.TestCase):
    def setUp(self):
        self.lua = build_native_credit_runtime_world(
            LuaRuntime, target="f210", source_root=PLAYER
        )

    def test_queue_occurrences_and_investment_describe_the_same_first_level(self):
        work = self.lua.eval('require("runtime.native_credit_work")')
        # Observers have already selected the subject and admitted the frame.
        # No fractional payment is a second copy of the first queued level.
        for queued, saved, active, expected in (
            (0, 0, None, 0), (0, .42, None, 1), (0, 0, .42, 1),
            (0, .42, .42, 1), (1, 0, None, 1), (1, .42, .42, 1),
            (2, .42, .42, 2), (10, .999, None, 10),
        ):
            self.assertEqual(work.invested_count(queued, saved, active), expected)

    def test_cancellation_cannot_mint_an_obligation_or_erase_retained_payment(self):
        cancel = self.lua.eval('require("runtime.native_credit_work").remaining_after_cancellation')
        for before in range(7):
            for saved in (0, .42):
                remaining = before
                for cancelled in range(8):
                    with self.subTest(before=before, saved=saved, cancelled=cancelled):
                        self.assertEqual(cancel(before, cancelled, saved), remaining)
                    if remaining > 1 or (remaining and not saved):
                        remaining -= 1

    def test_prepared_complete_fixed_absence_retires_only_witnessed_empty_rows(self):
        self.lua = build_native_credit_runtime_world(LuaRuntime, target="f200", source_root=PLAYER)
        self.lua.execute(r'''
          local target=require("platform.target")
          target.distribution_version="5.0.20048"
          local fish,egg,copper="fish-breeding","pentapod-egg","copper-plate"
          local helper="mir-worker-storage-preparation"
          local kept={}
          for _,d in ipairs(descriptors) do
            if d.recipe==fish or d.recipe==egg or d.recipe==copper then kept[#kept+1]=d end
          end
          descriptors=kept
          local function start()
            target.id,target.distribution_version="f200","5.0.20048"
            storage,game={}, {forces={},tick=100,tick_paused=true}
            fixed_credit_scalars={[fish]=.25,[egg]=.25,[copper]=.25}
            prototypes={recipe={[fish]={},[egg]={},[copper]={}}}
            local original={base="2.0.77",quality="2.0.77",["elevated-rails"]="2.0.77",
              ["space-age"]="2.0.77",["more-infinite-research"]="5.0.20047"}
            script={active_mods={base="2.0.77",quality="2.0.77",["elevated-rails"]="2.0.77",
              ["more-infinite-research"]="5.0.20048",[helper]="0.1.2"}}
            local event={mod_startup_settings_changed=false,mod_changes={
              ["space-age"]={old_version="2.0.77"},["more-infinite-research"]={old_version="5.0.20047",new_version="5.0.20048"}}}
            local witness={schema=1,purpose="fixed-credit-empty-removal",tick=100,was_paused=false,
              mir="5.0.20047",source_mods=original,forces={}}
            local calls=0
            remote={interfaces={[helper]={checkpoint=true}},call=function(name,method)
              calls=calls+1;assert(name==helper and method=="checkpoint");return witness end}
            for index=1,2 do
              game.forces[index]=make_force(index,nil,nil,nil,{[fish]=.25,[egg]=.25,[copper]=.25})
              witness.forces[index]={[fish]=true,[egg]=true}
            end
            native_credits.on_init()
            local prior={}
            for index,f in pairs(game.forces) do
              prior[index]={}
              for _,recipe in ipairs({fish,egg}) do
                local d=descriptor_for(recipe)
                local t=f.technologies
                prior[index][recipe]={main=t[d.main_id],positive=t[d.positive_id],negative=t[d.negative_id]}
                t[d.positive_id],t[d.negative_id]=nil,nil
              end
              f.technologies[descriptor_for(fish).main_id]=nil
            end
            fixed_credit_scalars[fish],fixed_credit_scalars[egg]=nil,nil
            prototypes.recipe[fish],prototypes.recipe[egg]=nil,nil
            return event,witness,prior,function()return calls end
          end
          local function before_writes()
            local counts={}
            for index,f in pairs(game.forces) do
              counts[index]={}
              for name,s in pairs(f._states) do counts[index][name]=s.writes.level+s.writes.enabled end
            end
            return counts
          end
          local function unchanged(counts)
            for index,f in pairs(game.forces) do
              assert(ledger(f,fish) and ledger(f,egg) and ledger(f,copper))
              for name,s in pairs(f._states) do assert(counts[index][name]==s.writes.level+s.writes.enabled) end
            end
          end
          local diagnostic={
            ["wrong-target"]={"wrong-target",0},settings={"startup-settings-changed",0},
            ["settings-unavailable"]={"startup-settings-unavailable",0},
            ["settings-invalid"]={"startup-settings-unavailable",0},
            ["missing-interface"]={"missing-helper-interface",0},
            ["malformed-header"]={"malformed-checkpoint",1},["malformed-tail"]={"malformed-checkpoint",1},
            stale={"stale-checkpoint",1},unpaused={"stale-checkpoint",1},
            ["extra-mod"]={"selection-changed",1},["wrong-event"]={"identity-changed",1},
            ["unexpected-reported-change"]={"unexpected-reported-change",1},["missing-mir-event"]={"missing-mir-event",1}
          }
          local prefix="MIR fixed-credit removal preparation is stale or incompatible. Keep the original save and prepare it under the original selection."
          for _,opponent in ipairs({"unprepared","wrong-target","stale","unpaused","settings","settings-unavailable","settings-invalid",
              "missing-interface","malformed-header","malformed-tail","extra-mod","wrong-event","unexpected-reported-change","missing-mir-event",
              "missing-force","extra-force","missing-row","invalid-row","paid-offset","recipe-present",
              "holder-present","main-present","scalar-present","replaced-record"}) do
            local event,witness,prior,calls=start()
            local plan
            if opponent=="unprepared" then script.active_mods[helper]=nil
            elseif opponent=="wrong-target" then target.id="f210"
            elseif opponent=="stale" then game.tick=102
            elseif opponent=="unpaused" then game.tick_paused=false
            elseif opponent=="settings" then event.mod_startup_settings_changed=true
            elseif opponent=="settings-unavailable" then event.mod_startup_settings_changed=nil
            elseif opponent=="settings-invalid" then event.mod_startup_settings_changed=0
            elseif opponent=="missing-interface" then remote.interfaces[helper].checkpoint=nil
            elseif opponent=="malformed-header" then witness.schema=2
            elseif opponent=="malformed-tail" then witness.forces=false
            elseif opponent=="extra-mod" then script.active_mods.extra="1.0.0"
            elseif opponent=="wrong-event" then event.mod_changes["space-age"].old_version="2.0.76"
            elseif opponent=="unexpected-reported-change" then event.mod_changes.quality={old_version="2.0.76",new_version="2.0.77"}
            elseif opponent=="missing-mir-event" then event.mod_changes["more-infinite-research"]=nil
            elseif opponent=="missing-force" then witness.forces[2]=nil
            elseif opponent=="extra-force" then witness.forces[3]={}
            elseif opponent=="missing-row" then witness.forces[2][egg]=nil
            elseif opponent=="invalid-row" then witness.forces[2].unknown=true
            elseif opponent=="paid-offset" then ledger(game.forces[2],fish).offset=1
            elseif opponent=="recipe-present" then prototypes.recipe[fish]={}
            elseif opponent=="holder-present" then game.forces[2].technologies[descriptor_for(fish).positive_id]=prior[2][fish].positive
            elseif opponent=="main-present" then game.forces[2].technologies[descriptor_for(fish).main_id]=prior[2][fish].main
            elseif opponent=="scalar-present" then fixed_credit_scalars[fish]=.25
            elseif opponent=="replaced-record" then
              plan=native_credits.preflight_family_transition(event)
              storage.mir_native_credits.forces[2][fish]={included=true,offset=0}
            end
            local counts=before_writes()
            local ok,message=pcall(native_credits.on_configuration_changed,event,plan)
            assert(not ok and tostring(message):find("MIR",1,true),opponent..": "..tostring(message))
            local expected=diagnostic[opponent]
            if expected then
              assert(message==prefix.." [reason="..expected[1].."]",opponent..": "..tostring(message))
              assert(calls()==expected[2],opponent..": unexpected checkpoint read count")
            elseif opponent=="unprepared" then assert(calls()==0) end
            unchanged(counts)
          end
          local event,witness,prior,calls=start()
          local counts=before_writes()
          local plan=native_credits.preflight_family_transition(event)
          assert(calls()==1,"preflight checkpoint read count changed")
          unchanged(counts)
          for _,p in pairs(plan.fixed_credits) do assert(#p.retire==2 and #p.observations==1) end
          native_credits.on_configuration_changed(event,plan)
          assert(calls()==3,"configuration checkpoint read count changed")
          for _,f in pairs(game.forces) do
            assert(not ledger(f,fish) and not ledger(f,egg) and ledger(f,copper).offset==0)
            for _,recipe in ipairs({fish,egg}) do
              local d=descriptor_for(recipe)
              assert(not f.technologies[d.main_id] and not f.technologies[d.positive_id] and not f.technologies[d.negative_id])
            end
          end
          -- A re-added empty identity has no stale fixed credit to restore.
          script.active_mods["space-age"]="2.0.77";game.tick_paused=false
          fixed_credit_scalars[fish],fixed_credit_scalars[egg]=.25,.25
          prototypes.recipe[fish],prototypes.recipe[egg]={},{}
          for i=1,2 do game.forces[i]=make_force(i,nil,nil,nil,{[fish]=.25,[egg]=.25,[copper]=.25}) end
          native_credits.on_configuration_changed({mod_startup_settings_changed=false,
            mod_changes={["space-age"]={new_version="2.0.77"}}})
          for _,f in pairs(game.forces) do
            for _,recipe in ipairs({fish,egg}) do
              assert(ledger(f,recipe).included and ledger(f,recipe).offset==0)
              assert(holder(f,recipe,"positive").level==1 and holder(f,recipe,"negative").level==1)
            end
          end
        ''')

    def test_explicit_credit_world_consumes_source_root_and_isolates_world_state(self):
        calls = []

        def supplied_runtime(**kwargs):
            calls.append(kwargs)
            return LuaRuntime(**kwargs)

        with tempfile.TemporaryDirectory(prefix="mir-native-credit-world-") as directory:
            root = Path(directory)
            for relative in ("platform", "research", "runtime"):
                (root / relative).mkdir()
            (root / "platform/target.lua").write_text('return {id="f210"}\n', encoding="utf-8")
            (root / "research/native_credit_definitions.lua").write_text(
                """local rows={
                  {recipe="builder-probe",main_id="probe-main",positive_id="probe-positive",negative_id="probe-negative"},
                  {recipe="vgal-coal-crushing",main_id="galore-main",positive_id="galore-positive",negative_id="galore-negative"}}
                return {fixed_descriptors=function()return rows end,descriptors=function()return rows end}
                """, encoding="utf-8")
            (root / "runtime/catalogue.lua").write_text("return {}\n", encoding="utf-8")
            (root / "runtime/native_credits.lua").write_text(
                'return {identity="native-credits-"..require("platform.target").id}\n', encoding="utf-8")

            first = build_native_credit_runtime_world(supplied_runtime, target="f200", source_root=root)
            second = build_native_credit_runtime_world(supplied_runtime, target="f200", source_root=root)
            self.assertEqual([{"unpack_returned_tuples": True}] * 2, calls)
            self.assertIsNot(first, second)
            self.assertEqual("builder-probe", first.eval("descriptors[1].recipe"))
            self.assertEqual("builder-probe", second.eval("descriptors[1].recipe"))
            first.execute('storage.marker="first";package.loaded["runtime.native_credits"]={identity="first"}')
            self.assertEqual("first", first.eval("storage.marker"))
            self.assertIsNone(second.eval("storage.marker"))
            self.assertEqual("first", first.eval('package.loaded["runtime.native_credits"].identity'))
            self.assertEqual("native-credits-f200", second.eval('package.loaded["runtime.native_credits"].identity'))

            first = build_native_credit_runtime_world(supplied_runtime, target="f200", source_root=root)
            second = build_native_credit_runtime_world(supplied_runtime, target="f200", source_root=root)
            install_native_family_paid_world(first, target="f200")
            install_native_family_paid_world(second, target="f200")
            first.execute('foreign_creation="first";reload_credits();first_history=prototypes.get_history("technology","first").created')
            second.execute('foreign_creation="second";reload_credits();second_history=prototypes.get_history("technology","second").created')
            self.assertEqual([{"unpack_returned_tuples": True}] * 4, calls)
            self.assertEqual("foreign", first.eval("first_history"))
            self.assertEqual("foreign", second.eval("second_history"))
            self.assertEqual("more-infinite-research", first.eval('prototypes.get_history("technology","second").created'))
            self.assertEqual("more-infinite-research", second.eval('prototypes.get_history("technology","first").created'))

    def galore_force(self, included=False, retired=True):
        self.lua.globals().galore_included = included
        self.lua.globals().galore_retired = retired
        self.lua.execute('''
          for _,d in ipairs(native_credit_definitions.descriptors()) do
            if d.recipe=="vgal-coal-crushing" then descriptors[#descriptors+1]=d;galore=d end
          end
          assert(galore)
           fixed_credit_scalars[galore.recipe]=.17
          require("runtime.catalogue").galore_sulfur_retired=function()return galore_retired end
          script={active_mods={base="2.1.23",["space-age"]="2.1.23",
            ["fixture-galore-producer"]="0.1.0",["more-infinite-research"]="5.0.21003"}}
          f=make_force(1,{[galore.recipe]=galore_included},{[galore.main_id]=8},nil,{[galore.recipe]=.17})
          game.forces[1]=f
          t=f.technologies[galore.main_id]
          t.saved_progress=.27;f.research_queue={t};f.current_research=t;f.research_progress=.42
          beta_event={mod_startup_settings_changed=false,
            mod_changes={["more-infinite-research"]={old_version="5.0.21002",new_version="5.0.21003"}}}
        ''')

    def test_galore_beta_paid_credit_preserves_queue_and_stops_future_sulfur_gain(self):
        self.galore_force()
        self.lua.execute('''
          local queue=f.research_queue
          native_credits.on_configuration_changed(beta_event)
          local record=ledger(f,galore.recipe)
          assert(record.included==false and record.offset==7)
          assert(holder(f,galore.recipe,"positive").level==8)
          assert(holder(f,galore.recipe,"positive").prototype.effects[1].change==.17)
          assert(f.research_queue==queue and f.current_research==t and f.research_progress==.42 and t.saved_progress==.27)
          local writes=f._states[galore.positive_id].writes.level
          native_credits.on_configuration_changed()
          assert(f._states[galore.positive_id].writes.level==writes)
          -- The queued sulfur work keeps its investment, but future coal
          -- gains belong to carbon. A new sulfur completion earns no credit.
          f._states[galore.main_id].level=9
          native_credits.on_configuration_changed()
          assert(ledger(f,galore.recipe).offset==7 and holder(f,galore.recipe,"positive").level==8)
          assert(not native_credits.needs_research_events(),"public correction added a queue subscriber")
          assert(f.external_bonus==17.25 and f.reset_calls==0)
        ''')

    def test_galore_no_retirement_does_not_invent_an_old_sulfur_effect(self):
        self.galore_force(False,False)
        self.lua.execute('''
          native_credits.on_configuration_changed(beta_event)
          assert(ledger(f,galore.recipe).offset==0 and holder(f,galore.recipe,"positive").level==1)
        ''')

    def test_failed_galore_first_materialization_does_not_create_a_credit_record(self):
        self.galore_force()
        self.lua.execute('''
          local carrier = holder(f, galore.recipe, "positive")
          local setter = getmetatable(carrier).__newindex
          local attempted = false
          getmetatable(carrier).__newindex = function(row, key, value)
            if key == "level" then attempted = true; return end
            setter(row, key, value)
          end
          local ok, message = pcall(native_credits.on_configuration_changed, beta_event)
          assert(attempted and not ok and tostring(message):find("unverified native fixed credit write", 1, true), tostring(message))
          assert(ledger(f, galore.recipe) == nil)
        ''')

    def test_galore_pre_correction_503_to_next_release_has_the_same_paid_reader(self):
        self.galore_force()
        self.lua.execute('''
          script.active_mods["more-infinite-research"]="5.0.21004"
          beta_event.mod_changes["more-infinite-research"]={old_version="5.0.21003",new_version="5.0.21004"}
          native_credits.on_configuration_changed(beta_event)
          assert(ledger(f,galore.recipe).offset==7 and holder(f,galore.recipe,"positive").level==8)
        ''')

    def test_galore_prior_and_later_sulfur_ownership_keep_exact_signed_credit(self):
        self.galore_force(True,False)
        self.lua.execute('''
          native_credits.on_configuration_changed(beta_event)
          assert(ledger(f,galore.recipe).offset==0)
          set_included(f,galore.recipe,false)
          native_credits.on_configuration_changed()
          assert(ledger(f,galore.recipe).offset==7)
          f._states[galore.main_id].level=10
          set_included(f,galore.recipe,true)
          native_credits.on_configuration_changed()
          assert(ledger(f,galore.recipe).offset==-2 and holder(f,galore.recipe,"negative").level==3)
          assert(f.research_progress==.42 and t.saved_progress==.27)
        ''')

    def test_galore_unknown_first_mask_refuses_all_writes(self):
        for change in ("startup", "provider", "unknown-origin", "cross-edition"):
            with self.subTest(change=change):
                self.setUp()
                self.galore_force()
                self.lua.globals().opponent=change
                self.lua.execute('''
                  if opponent=="startup" then beta_event.mod_startup_settings_changed=true
                  elseif opponent=="provider" then beta_event.mod_changes["fixture-galore-producer"]={old_version="0.0.1",new_version="0.1.0"}
                  elseif opponent=="unknown-origin" then beta_event.mod_changes["more-infinite-research"].old_version="4.7.21003"
                  else beta_event.mod_changes["more-infinite-research"].old_version="5.0.20002" end
                  local ok,message=pcall(native_credits.on_configuration_changed,beta_event)
                  assert(not ok and tostring(message):find("Galore mask",1,true),"unknown paid mask admitted")
                  assert(storage.mir_native_credits==nil)
                  for _,s in pairs(f._states) do assert(s.writes.level==0 and s.writes.enabled==0) end
                ''')

    def test_required_catalogue_interfaces_fail_closed_before_credit_writes(self):
        self.lua.execute(r'''
          local force=make_force(1)
          game.forces[1]=force
          package.loaded["runtime.native_credits"]=nil
          package.loaded["runtime.catalogue"]={galore_sulfur_retired=function()return false end}
          local ok,message=pcall(require,"runtime.native_credits")
          assert(not ok and tostring(message):find("native_credit_groups",1,true),
            "missing native_credit_groups silently loaded native credits")
          assert(storage.mir_native_credits==nil,"missing native_credit_groups allocated a ledger")
          for _,state in pairs(force._states) do
            assert(state.writes.level==0 and state.writes.enabled==0,
              "missing native_credit_groups wrote a native carrier")
          end
        ''')
        self.setUp()
        self.galore_force()
        self.lua.execute(r'''
          local catalogue=require("runtime.catalogue")
          catalogue.galore_sulfur_retired=nil
          local queue,current,progress,saved=f.research_queue,f.current_research,f.research_progress,t.saved_progress
          local ok,message=pcall(native_credits.on_configuration_changed,beta_event)
          assert(not ok and tostring(message):find("galore_sulfur_retired",1,true),
            "missing galore_sulfur_retired silently entered paid Galore reconciliation")
          assert(storage.mir_native_credits==nil,"missing galore_sulfur_retired allocated a ledger")
          assert(f.research_queue==queue and f.current_research==current and f.research_progress==progress
            and t.saved_progress==saved,"missing galore_sulfur_retired changed research state")
          for _,state in pairs(f._states) do
            assert(state.writes.level==0 and state.writes.enabled==0,
              "missing galore_sulfur_retired wrote a native carrier")
          end
        ''')

    def test_required_catalogue_interfaces_accept_empty_groups_and_false_retirement(self):
        self.lua.execute(r'''
          package.loaded["runtime.native_credits"]=nil
          package.loaded["runtime.catalogue"]={
            native_credit_groups=function()return {} end,
             native_credit_scalars=function()return {} end,
            galore_sulfur_retired=function()return false end,
          }
          local ok,loaded=pcall(require,"runtime.native_credits")
          assert(ok,tostring(loaded))
          native_credits=loaded
          assert(not native_credits.needs_research_events())
        ''')
        # An empty construction map is legitimate only when no fixed carrier
        # holder exists.  A later normal harness has the emitted row map.
        self.setUp()
        self.galore_force(False,False)
        self.lua.execute(r'''
          native_credits.on_configuration_changed(beta_event)
          assert(ledger(f,galore.recipe).offset==0 and holder(f,galore.recipe,"positive").level==1,
            "false Galore retirement invented a paid sulfur credit")
        ''')

    def test_galore_merge_keeps_destination_credit_and_readonly_load(self):
        self.galore_force()
        self.lua.execute('''
          native_credits.on_configuration_changed(beta_event)
          local source=make_force(2,{}, {[galore.main_id]=4},nil,{[galore.recipe]=.17})
          game.forces[2]=source
          native_credits.on_configuration_changed(beta_event)
          set_included(source,galore.recipe,false);native_credits.on_configuration_changed()
          assert(ledger(source,galore.recipe).offset==3 and ledger(f,galore.recipe).offset==7)
          game.forces[2]=nil;source.valid=false
          native_credits.on_forces_merged({destination=f,source_index=2})
          assert(storage.mir_native_credits.forces[2]==nil)
          assert(ledger(f,galore.recipe).offset==7 and holder(f,galore.recipe,"positive").level==8)
          local writes=f._states[galore.positive_id].writes.level
          native_credits.on_load()
          assert(ledger(f,galore.recipe).offset==7 and f._states[galore.positive_id].writes.level==writes)
          assert(f.research_progress==.42 and t.saved_progress==.27)
        ''')

    def test_true_completed_level_one_to_false_writes_one_positive_credit_and_keeps_native_setter_hidden(self):
        self.lua.execute(r'''
          local fish = "fish-breeding"
           fixed_credit_scalars[fish]=.025
          local force = make_force(1, {}, {['recipe-prod-research_breeding-1']={level=1, researched=true}}, nil, {[fish]=.025})
          game.forces[force.index] = force
          native_credits.on_init()
          assert(ledger(force, fish).included == true and ledger(force, fish).offset == 0)
          assert(holder(force, fish, "positive").level == 1)

          set_included(force, fish, false)
          native_credits.on_configuration_changed()
          local record, positive, negative = ledger(force, fish), holder(force, fish, "positive"), holder(force, fish, "negative")
          assert(record.included == false and record.offset == 1)
          assert(positive.level == 2 and positive.enabled == false and positive.prototype.enabled == false)
          assert(positive.prototype.effects[1].change == .025 and negative.prototype.effects[1].change == -.025)
          assert(negative.level == 1 and negative.enabled == false)
          assert(force._states[positive.name].writes.level == 1 and force._states[positive.name].writes.enabled == 1)
          assert(force.external_bonus == 17.25 and force.reset_calls == 0)
        ''')

    def test_false_level_two_to_true_writes_one_negative_credit_and_repeats_idempotently(self):
        self.lua.execute(r'''
          local fish = "fish-breeding"
          local force = make_force(1, {[fish]=false}, {['recipe-prod-research_breeding-1']=2})
          game.forces[force.index] = force
          native_credits.on_init()
          assert(ledger(force, fish).included == false and ledger(force, fish).offset == 0)

          set_included(force, fish, true)
          native_credits.on_configuration_changed()
          local record, positive, negative = ledger(force, fish), holder(force, fish, "positive"), holder(force, fish, "negative")
          assert(record.included == true and record.offset == -1)
          assert(positive.level == 1 and negative.level == 2 and negative.enabled == false)
          local writes = force._states[negative.name].writes.level
          native_credits.on_configuration_changed()
          assert(ledger(force, fish).offset == -1 and negative.level == 2)
          assert(force._states[negative.name].writes.level == writes, "idempotent mask repeated a native level write")

          -- A level-one infinite holder can report one completed unit through
          -- researched=true. Its removal still goes through a level write.
          local rounded = make_force(2, {[fish]=false}, {['recipe-prod-research_breeding-1']=2})
          holder(rounded, fish, "positive").researched = true
          game.forces[2] = rounded
          native_credits.on_init()
          assert(ledger(rounded, fish).offset == 1)
          set_included(rounded, fish, true)
          native_credits.on_configuration_changed()
          local rounded_positive = holder(rounded, fish, "positive")
          assert(ledger(rounded, fish).offset == 0 and rounded_positive.level == 1
            and rounded_positive.researched == false and rounded_positive.enabled == false)
        ''')

    def test_first_observation_uses_native_carriers_without_inventing_a_historic_preference(self):
        self.lua.execute(r'''
          local fish = "fish-breeding"
          local force = make_force(1, {[fish]=false}, {['recipe-prod-research_breeding-1']={level=1, researched=true}}, {[fish]=3})
          -- An observed first baseline can contain two nonzero signed holders.
          local positive, negative = holder(force, fish, "positive"), holder(force, fish, "negative")
          force._states[positive.name].level = 5
          force._states[negative.name].level = 2
          game.forces[force.index] = force
          native_credits.on_init()
          local record = ledger(force, fish)
          assert(record.included == false and record.offset == 3)
          assert(positive.level == 5 and negative.level == 2)
          assert(force._states[positive.name].writes.level == 0 and force._states[negative.name].writes.level == 0)
        ''')

    def test_unverified_fixed_writes_preserve_the_existing_credit(self):
        for fault in ("signed-counts", "availability"):
            with self.subTest(fault=fault):
                self.setUp()
                self.lua.execute('''
                  local fault = ...
                  local recipe = "fish-breeding"
                  local force = make_force(1, {}, {['recipe-prod-research_breeding-1']=2})
                  game.forces[force.index] = force
                  native_credits.on_init()
                  local record = ledger(force, recipe)
                  local positive, negative = holder(force, recipe, "positive"), holder(force, recipe, "negative")
                  set_included(force, recipe, false)
                  local setter = getmetatable(positive).__newindex
                  getmetatable(positive).__newindex = function(row, key, value)
                    if fault == "availability" and key == "enabled" then return end
                    setter(row, key, value)
                    if fault == "signed-counts" and key == "level" then
                      force._states[positive.name].level = value + 1
                      force._states[negative.name].level = 2
                    end
                  end
                  if fault == "signed-counts" then
                    local negative_setter = getmetatable(negative).__newindex
                    getmetatable(negative).__newindex = function(row, key, value)
                      negative_setter(row, key, value)
                      if key == "level" then force._states[negative.name].level = value + 1 end
                    end
                  end
                  local ok, message = pcall(native_credits.on_configuration_changed)
                  if fault == "signed-counts" then
                    assert(positive.level == 3 and negative.level == 2, "expected equal signed drift with the correct net credit")
                  end
                  assert(not ok and tostring(message):find("unverified native fixed credit write", 1, true), tostring(message))
                  assert(ledger(force, recipe) == record and record.included == true and record.offset == 0)
                ''', fault)

    def test_fixed_credit_refuses_a_stale_prepared_main_count_before_writing(self):
        self.lua.execute('''
          local recipe = "fish-breeding"
          local force = make_force(1, {}, {['recipe-prod-research_breeding-1']=2})
          game.forces[force.index] = force
          native_credits.on_init()
          set_included(force, recipe, false)
          local plans = native_credits.preflight_family_transition()
          force._states['recipe-prod-research_breeding-1'].level = 3
          local ok, message = pcall(native_credits.on_configuration_changed, nil, plans)
          assert(not ok and tostring(message):find("stale native fixed credit levels", 1, true), tostring(message))
          assert(holder(force, recipe, "positive").level == 1)
          assert(ledger(force, recipe).included == true and ledger(force, recipe).offset == 0)
        ''')

    def test_ambiguous_published_first_upgrade_is_blocked_before_baseline_or_native_writes(self):
        self.lua.execute(r'''
          local fish = "fish-breeding"
          local force = make_force(1, {}, {['recipe-prod-research_breeding-1']=2})
          game.forces[force.index] = force
          local event = {mod_startup_settings_changed=true,
            mod_changes={['more-infinite-research']={old_version='4.7.20002', new_version='5.0.20000'}}}
          local positive = holder(force, fish, "positive")
          local ok, message = pcall(native_credits.preflight_legacy_preference_transition, event, true)
          assert(not ok and tostring(message):find("startup settings unchanged", 1, true))
          assert(storage.mir_native_credits == nil and positive.level == 1
            and force._states[positive.name].writes.level == 0,
            "ambiguous first upgrade allocated a ledger or wrote a native holder")

          -- A valid record is checked per force and recipe, not merely by the
          -- presence of a schema-shaped root bucket. A stale carrier offset
          -- cannot be used to bypass the migration block.
          native_credits.on_init()
          local record = ledger(force, fish)
          record.offset = 1
          ok, message = pcall(native_credits.preflight_legacy_preference_transition, event, true)
          assert(not ok and tostring(message):find("startup settings unchanged", 1, true))
          assert(positive.level == 1 and force._states[positive.name].writes.level == 0
            and record.offset == 1, "stale ledger caused a native correction before rejection")

          record.offset = 0
          record.included = not record.included
          ok, message = pcall(native_credits.preflight_legacy_preference_transition, event, true)
          assert(not ok and tostring(message):find("startup settings unchanged", 1, true))
          record.included = not record.included
          ok, message = pcall(native_credits.preflight_legacy_preference_transition, event, true)
          assert(ok, tostring(message))
          assert(positive.level == 1 and force._states[positive.name].writes.level == 0)

          -- All three published F200 4.7 distribution strings share the
          -- absent-setting-history contract; this is not a 4.7.20002-only
          -- exception.
          local earlier = make_force(2, {}, {['recipe-prod-research_breeding-1']=2})
          game.forces[earlier.index] = earlier
          event.mod_changes['more-infinite-research'].old_version = '4.7.20001'
          ok, message = pcall(native_credits.preflight_legacy_preference_transition, event, true)
          assert(not ok and tostring(message):find("startup settings unchanged", 1, true))
        ''')

    def test_473_first_upgrade_keeps_the_history_free_preference_safeguard(self):
        # The inspected 4.7.3 hotfix leaves the published 4.7 runtime and
        # migration producers unchanged. A new patch string cannot establish
        # an old preference that was never recorded in that save.
        self.lua.execute(r'''
          local cases = {
            {name="F200 fish", recipe="fish-breeding", main="recipe-prod-research_breeding-1", new_version="5.0.20000"},
            {name="F210 Base copper", recipe="copper-plate", main="recipe-prod-research_copper-1", new_version="5.0.21000"},
          }
          for _, case in ipairs(cases) do
            for _, included in ipairs({true, false}) do
              storage, game = {}, {forces={}}
              local force = make_force(1, {[case.recipe]=included}, {[case.main]=2})
              game.forces[1] = force
              local event = {mod_startup_settings_changed=true,
                mod_changes={['more-infinite-research']={old_version='4.7.20003', new_version=case.new_version}}}
              local function no_preflight_writes(label)
                assert(storage.mir_native_credits == nil, label .. " allocated a native-credit ledger")
                for _, state in pairs(force._states) do
                  assert(state.writes.level == 0 and state.writes.enabled == 0,
                    label .. " changed native research")
                end
              end

              local ok, message = pcall(native_credits.preflight_legacy_preference_transition, event, true)
              assert(not ok and tostring(message):find("startup settings unchanged", 1, true),
                case.name .. " 4.7.3 patch string bypassed the earned-credit ambiguity guard")
              no_preflight_writes(case.name .. " rejection")

              assert(pcall(native_credits.preflight_legacy_preference_transition, event, false))
              no_preflight_writes(case.name .. " unrelated-provider transition")

              event.mod_startup_settings_changed = false
              assert(pcall(native_credits.preflight_legacy_preference_transition, event, true))
              no_preflight_writes(case.name .. " unchanged-settings transition")

              -- A first unchanged-settings observation remains allowed. Once
              -- that valid ledger exists, a later changed-settings event is
              -- no longer an ambiguous history-free first observation.
              native_credits.on_init()
              assert(ledger(force, case.recipe) ~= nil, case.name .. " did not establish a valid ledger")
              event.mod_startup_settings_changed = true
              assert(pcall(native_credits.preflight_legacy_preference_transition, event, true))
            end
          end
        ''')

    def test_private_major_first_upgrade_keeps_the_published_47_preference_safeguard(self):
        self.lua.execute(r'''
          local cases = {
            {name="F200 fish", recipe="fish-breeding", main="recipe-prod-research_breeding-1", new_version="6.1.20002"},
            {name="F210 Base copper", recipe="copper-plate", main="recipe-prod-research_copper-1", new_version="6.1.21002"},
          }
          local function assert_no_preflight_writes(force, label)
            for _, state in pairs(force._states) do
              assert(state.writes.level == 0 and state.writes.enabled == 0,
                label .. " wrote native research during preflight")
            end
          end
          local function write_snapshot(force)
            local out = {}
            for name, state in pairs(force._states) do
              out[name] = {level=state.writes.level, enabled=state.writes.enabled}
            end
            return out
          end
          local function assert_same_writes(force, before, label)
            for name, state in pairs(force._states) do
              assert(before[name].level == state.writes.level and before[name].enabled == state.writes.enabled,
                label .. " wrote native research during preflight")
            end
          end
          for _, case in ipairs(cases) do
            local event = {mod_startup_settings_changed=true,
              mod_changes={['more-infinite-research']={old_version='4.7.20003', new_version=case.new_version}}}

            storage, game = {}, {forces={}}
            local earned = make_force(1, {[case.recipe]=true}, {[case.main]=2})
            game.forces[1] = earned
            local ok, message = pcall(native_credits.preflight_legacy_preference_transition, event, true)
            assert(not ok and tostring(message):find("startup settings unchanged", 1, true),
              case.name .. " private-major first upgrade bypassed the ambiguity refusal")
            assert(storage.mir_native_credits == nil)
            assert_no_preflight_writes(earned, case.name .. " rejection")

            assert(pcall(native_credits.preflight_legacy_preference_transition, event, false))
            assert_no_preflight_writes(earned, case.name .. " unrelated-provider transition")
            event.mod_startup_settings_changed = false
            assert(pcall(native_credits.preflight_legacy_preference_transition, event, true))
            assert_no_preflight_writes(earned, case.name .. " unchanged-settings transition")

            event.mod_startup_settings_changed = true
            native_credits.on_init()
            local record = ledger(earned, case.recipe)
            assert(record and record.included == true and record.offset == 0,
              case.name .. " did not establish its per-force, per-recipe ledger")
            local writes = write_snapshot(earned)
            assert(pcall(native_credits.preflight_legacy_preference_transition, event, true))
            assert_same_writes(earned, writes, case.name .. " valid ledger")
            record.offset = 1
            ok, message = pcall(native_credits.preflight_legacy_preference_transition, event, true)
            assert(not ok and tostring(message):find("startup settings unchanged", 1, true),
              case.name .. " stale ledger bypassed the ambiguity refusal")
            assert_same_writes(earned, writes, case.name .. " stale ledger rejection")

            storage, game = {}, {forces={}}
            local unearned = make_force(2, {[case.recipe]=true}, {[case.main]=1})
            game.forces[2] = unearned
            assert(pcall(native_credits.preflight_legacy_preference_transition, event, true))
            assert(storage.mir_native_credits == nil)
            assert_no_preflight_writes(unearned, case.name .. " unearned transition")
          end
        ''')

    def test_legacy_preflight_allows_unearned_or_nonmatching_configuration_events(self):
        self.lua.execute(r'''
          local force = make_force(1)
          game.forces[force.index] = force
          local exact = {mod_startup_settings_changed=true,
            mod_changes={['more-infinite-research']={old_version='4.7.20002', new_version='5.0.20000'}}}
          local ok, message = pcall(native_credits.preflight_legacy_preference_transition, exact, false)
          assert(ok, tostring(message))
          assert(storage.mir_native_credits == nil, "unearned overlap needed no historic ledger")

          local fish = "fish-breeding"
          force.technologies[descriptor_for(fish).main_id].level = 2
          local unchanged = {mod_startup_settings_changed=false,
            mod_changes={['more-infinite-research']={old_version='4.7.20002', new_version='5.0.20000'}}}
          ok, message = pcall(native_credits.preflight_legacy_preference_transition, unchanged, true)
          assert(ok, tostring(message))
          local different = {mod_startup_settings_changed=true,
            mod_changes={['more-infinite-research']={old_version='5.0.20000', new_version='5.0.20001'}}}
          ok, message = pcall(native_credits.preflight_legacy_preference_transition, different, true)
          assert(ok, tostring(message))
          assert(storage.mir_native_credits == nil)

          local missing_destination = {mod_startup_settings_changed=true,
            mod_changes={['more-infinite-research']={old_version='4.7.20002', new_version=''}}}
          ok, message = pcall(native_credits.preflight_legacy_preference_transition, missing_destination, true)
          assert(ok, tostring(message))
          local malformed_destination = {mod_startup_settings_changed=true,
            mod_changes={['more-infinite-research']={old_version='4.7.20002', new_version=false}}}
          ok, message = pcall(native_credits.preflight_legacy_preference_transition, malformed_destination, true)
          assert(ok, tostring(message))
          assert(storage.mir_native_credits == nil)
        ''')

    def test_effect_reset_force_boundaries_and_merge_preserve_only_explicit_carrier_state(self):
        self.lua.execute(r'''
          local fish = "fish-breeding"
          local source = make_force(1, {[fish]=false}, {['recipe-prod-research_breeding-1']=3}, {[fish]=1})
          local destination = make_force(2, {[fish]=false}, {['recipe-prod-research_breeding-1']=3}, {[fish]=2})
          game.forces[1], game.forces[2] = source, destination
          native_credits.on_init()
          assert(ledger(destination, fish).offset == 2)
          local positive, negative = holder(destination, fish, "positive"), holder(destination, fish, "negative")
          positive.enabled, negative.enabled = true, true
          local before_positive, before_negative = positive.level, negative.level
          native_credits.on_technology_effects_reset({force=destination})
          assert(positive.enabled == false and negative.enabled == false)
          assert(positive.level == before_positive and negative.level == before_negative and ledger(destination, fish).offset == 2)

          local positive_writes = destination._states[positive.name].writes.level
          ledger(destination, fish).offset = 1 -- stale pre-merge ledger must not win over native holders.
          game.forces[source.index] = nil
          native_credits.on_forces_merged({source_index=source.index, destination=destination})
          assert(storage.mir_native_credits.forces[source.index] == nil)
          assert(ledger(destination, fish).included == false and ledger(destination, fish).offset == 2)
          assert(destination._states[positive.name].writes.level == positive_writes, "merge overwrote actual holder counts")

          ledger(destination, fish).offset = -9 -- force.reset clears historic accounting, then observes native holders.
          native_credits.on_force_reset({force=destination})
          assert(ledger(destination, fish).offset == 2 and positive.enabled == false and negative.enabled == false)

          local created = make_force(3, {[fish]=false}, {['recipe-prod-research_breeding-1']=2}, {[fish]=-1})
          game.forces[created.index] = created
          native_credits.on_force_created({force=created})
          assert(ledger(created, fish).included == false and ledger(created, fish).offset == -1)
        ''')

    def test_early_effects_reset_holds_only_a_completely_absent_fixed_credit(self):
        self.lua.execute(r'''
          local fish, egg, copper = "fish-breeding", "pentapod-egg", "copper-plate"
          local breeding = descriptor_for(fish)
          local force = make_force(1, nil, {[breeding.main_id]=4}, {[fish]=2})
          local healthy = make_force(2)
          game.forces[1] = force
          native_credits.on_init()
          game.forces[2] = healthy
          local prior = ledger(force, fish)
          assert(prior.included and prior.offset == 2)
          local main = force.technologies[breeding.main_id]
          local positive = holder(force,fish,"positive")
          local egg_positive = holder(force,egg,"positive")
          fixed_credit_scalars[fish], fixed_credit_scalars[egg] = nil,nil
          prototypes = {recipe={}}
          for _, f in ipairs({force, healthy}) do
            -- Base retains breeding with distinct recipes on the same main.
            for _, name in ipairs({fish,egg}) do
              local credit = descriptor_for(name)
              set_included(f,name,false)
              f.technologies[credit.positive_id],f.technologies[credit.negative_id] = nil,nil
            end
            f.technologies[breeding.main_id].prototype.effects = {
              {type="change-recipe-productivity",recipe="angels-biter-small-breeding",change=.1},
            }
            holder(f,copper,"positive").enabled = true
          end
          local protected = holder(force,copper,"positive")
          local writes = force._states[protected.name].writes
          local enabled_writes, level_writes = writes.enabled, writes.level
          local reset = {force=force}

          local plan = native_credits.preflight_technology_effects_reset(reset)
          assert(plan.absent_credit and plan.absent_credit:find("recipe=fish-breeding",1,true))
          native_credits.on_technology_effects_reset(reset, plan)
          assert(ledger(force,fish)==prior and prior.included and prior.offset==2)
          assert(protected.enabled and writes.enabled==enabled_writes and writes.level==level_writes)

          native_credits.on_technology_effects_reset({force=healthy})
          assert(not holder(healthy,copper,"positive").enabled and ledger(healthy,fish)==nil)
          for _, opponent in ipairs({"recipe", "positive", "active-effect", "main-shape", "scalar", "schema", "other-credit"}) do
            if opponent=="recipe" then prototypes.recipe[fish]={}
            elseif opponent=="positive" then force.technologies[breeding.positive_id]=positive
            elseif opponent=="active-effect" then set_included(force,fish,true)
            elseif opponent=="main-shape" then main.prototype.max_level=2
            elseif opponent=="scalar" then fixed_credit_scalars[fish]=.1
            elseif opponent=="schema" then prior.included="malformed"
            else force.technologies[descriptor_for(egg).positive_id]=egg_positive end
            local ok, message = pcall(native_credits.on_technology_effects_reset, reset)
            assert(not ok and tostring(message):find("MIR",1,true),opponent..": "..tostring(message))
            assert(protected.enabled and writes.enabled==enabled_writes and writes.level==level_writes)
            prototypes.recipe[fish],fixed_credit_scalars[fish]=nil,nil
            force.technologies[breeding.positive_id],force.technologies[descriptor_for(egg).positive_id]=nil,nil
            prior.included=true
            main.prototype.max_level=UINT32_MAX
            set_included(force,fish,false)
          end
          local unexpected = {}
          setmetatable(prototypes.recipe,{__index=function()error(unexpected)end})
          local ok, problem = pcall(native_credits.on_technology_effects_reset,reset)
          assert(not ok and problem==unexpected,"unrelated engine read error was suppressed")
          setmetatable(prototypes.recipe,nil)

          local event={mod_changes={["space-age"]={old_version="2.1.28"}},mod_startup_settings_changed=false}
          local configuration, notices = native_credits.preflight_family_transition(event,nil,nil,nil,nil,true)
          assert(configuration.deferred[1] and not configuration.deferred[2] and #notices==1
            and notices[1].family==breeding.family and notices[1].force_index==1)
          native_credits.on_configuration_changed(event,configuration)
          assert(native_credits.is_deferred_force(1) and not native_credits.is_deferred_force(2))
          assert(ledger(force,fish)==prior and prior.included and prior.offset==2)
          assert(protected.enabled and writes.enabled==enabled_writes and writes.level==level_writes)
          assert(ledger(healthy,copper) and ledger(healthy,fish)==nil)
          assert(main.level==4 and positive.level==3,"the held frame must not grant or erase prior levels")
        ''')

    def test_malformed_or_missing_named_rows_retain_prior_rights_without_mutation(self):
        self.lua.execute(r'''
          local fish = "fish-breeding"
          local force = make_force(1, {}, {['recipe-prod-research_breeding-1']=2})
          game.forces[force.index] = force
          native_credits.on_init()
          local positive = holder(force, fish, "positive")
          set_included(force, fish, false)
          -- A coordinated foreign rewrite can make all three observed rows
          -- agree with each other.  It still cannot replace the data-stage
          -- raw scalar that authenticated this package's carrier pair.
          local negative = holder(force, fish, "negative")
          positive.prototype.effects[1].change = .2
          negative.prototype.effects[1].change = -.2
          for _, effect in ipairs(force.technologies[descriptor_for(fish).main_id].prototype.effects) do
            if effect.recipe == fish then effect.change = .2 end
          end
           local ok, message = pcall(native_credits.on_configuration_changed)
           assert(not ok and tostring(message):find("MIR%-FIXED%-CREDIT"),
             "coordinated changed fixed scalar silently omitted the paid row")
          assert(tostring(message):find("observed_positive=", 1, true)
            and tostring(message):find("observed_negative=", 1, true)
            and tostring(message):find("observed_main=", 1, true),
            "fixed-carrier refusal omitted actual scalar observations")
          assert(ledger(force, fish).included == true and ledger(force, fish).offset == 0)
          assert(positive.level == 1 and force._states[positive.name].writes.level == 0)

          positive.prototype.effects[1].change = .1
           local descriptor = descriptor_for(fish)
           local main = force.technologies[descriptor.main_id]
           force.technologies[descriptor.main_id] = nil
           ok, message = pcall(native_credits.on_configuration_changed)
           assert(not ok and tostring(message):find("MIR%-FIXED%-CREDIT"),
             "missing named fixed main silently omitted the paid row")
          assert(ledger(force, fish).included == true and ledger(force, fish).offset == 0)
           force.technologies[descriptor.main_id] = main

          storage.mir_native_credits.forces[force.index][fish] = {included="broken", offset=0}
           ok, message = pcall(native_credits.on_configuration_changed)
          assert(not ok and tostring(message):find("unsupported native credit record", 1, true))
          assert(positive.level == 1, "malformed ledger mutated a holder before rejection")
          storage.mir_native_credits.forces[force.index][fish] = {included=true, offset=math.huge}
          ok, message = pcall(native_credits.on_configuration_changed)
          assert(not ok and tostring(message):find("unsupported native credit record", 1, true))
        ''')

    def test_optional_absence_required_paid_evidence_quantized_zero_and_all_force_preflight(self):
        self.lua.execute(r'''
          local fish = "fish-breeding"
          local force = make_force(1)
          game.forces[force.index] = force
          native_credits.on_init()
          -- Galore was not constructed in this package: no declaration, no
          -- main effect and no signed pair is a real optional absence.
          assert(storage.mir_native_credits.forces[force.index]["vgal-coal-crushing"] == nil)
          local before = {}
          for name, state in pairs(force._states) do before[name] = {level=state.writes.level, enabled=state.writes.enabled} end
          storage.mir_native_credits.forces[force.index]["vgal-coal-crushing"] = {included=true, offset=0}
          local ok, message = pcall(native_credits.on_configuration_changed)
          assert(not ok and tostring(message):find("required%-fixed%-credit%-absent"),
            "a paid zero-offset record made optional absence acceptable")
          for name, state in pairs(force._states) do
            assert(state.writes.level == before[name].level and state.writes.enabled == before[name].enabled,
              "required-absence rejection wrote a carrier")
          end

          -- The raw positive declaration is nonzero even when the F200
          -- adapter observes its legitimate target quantum as zero.
          storage, game = {}, {forces={}}
          require("platform.target").id = "f200"
          local standard_descriptors, standard_scalars = descriptors, fixed_credit_scalars
          descriptors, fixed_credit_scalars = {}, {}
          for _, descriptor in ipairs(standard_descriptors) do
            if descriptor.recipe == fish then descriptors[#descriptors + 1] = descriptor end
          end
          fixed_credit_scalars[fish] = .00001
          local rounded = make_force(2, {[fish]=true}, {['recipe-prod-research_breeding-1']=2}, nil, {[fish]=0})
          game.forces[rounded.index] = rounded
          native_credits.on_init()
          assert(ledger(rounded, fish).included == true and ledger(rounded, fish).offset == 0,
            "a target-quantized zero was treated as an absent paid row")
          descriptors, fixed_credit_scalars = standard_descriptors, standard_scalars
          require("platform.target").id = "f210"

          storage, game = {}, {forces={}}
          local first = make_force(3)
          local later = make_force(4)
          game.forces[first.index], game.forces[later.index] = first, later
          local p, n = holder(later, fish, "positive"), holder(later, fish, "negative")
          p.prototype.effects[1].change, n.prototype.effects[1].change = .2, -.2
          for _, effect in ipairs(later.technologies[descriptor_for(fish).main_id].prototype.effects) do
            if effect.recipe == fish then effect.change = .2 end
          end
          ok, message = pcall(native_credits.on_init)
          assert(not ok and tostring(message):find("MIR%-FIXED%-CREDIT"),
            "later force fixed-scalar fault was silently admitted")
          assert(storage.mir_native_credits == nil,
            "later force fault allocated a native ledger before refusal")
          for _, state in pairs(first._states) do
            assert(state.writes.level == 0 and state.writes.enabled == 0,
              "later force fault allowed an earlier force carrier write")
          end
        ''')

    def test_fixed_carrier_uint32_projection_preflights_every_force(self):
        self.lua.execute(r'''
          local fish = "fish-breeding"
          local original_descriptors, original_scalars = descriptors, fixed_credit_scalars
          descriptors, fixed_credit_scalars = {}, {[fish]=.1}
          for _, descriptor in ipairs(original_descriptors) do
            if descriptor.recipe == fish then descriptors[#descriptors + 1] = descriptor end
          end
          local main_id = descriptor_for(fish).main_id
          local maximum_offset = UINT32_MAX - 1

          -- Level UINT32_MAX is a valid native carrier value for either sign.
          -- The projection must accept both extrema rather than treating the
          -- carrier's one-based level as an off-by-one refusal.
          local positive = make_force(1, {}, {[main_id]=2}, {[fish]=maximum_offset})
          local negative = make_force(2, {[fish]=false}, {[main_id]=2}, {[fish]=-maximum_offset})
          game.forces[positive.index], game.forces[negative.index] = positive, negative
          native_credits.on_init();native_credits.on_configuration_changed()
          assert(holder(positive, fish, "positive").level == UINT32_MAX and ledger(positive, fish).offset == maximum_offset)
          assert(holder(negative, fish, "negative").level == UINT32_MAX and ledger(negative, fish).offset == -maximum_offset)

          -- An included completed main would add one more positive unit. The
          -- target level becomes UINT32_MAX+1, so this must reject in the
          -- all-force preflight before an earlier ordinary force is changed.
          storage, game = {}, {forces={}}
          local first = make_force(1, {}, {[main_id]=2}, {[fish]=0})
          local later = make_force(2, {}, {[main_id]=2}, {[fish]=maximum_offset})
          local first_positive = holder(first, fish, "positive")
          local later_positive = holder(later, fish, "positive")
          local function range_bound(technology)
            local metatable = getmetatable(technology)
            local original = metatable.__newindex
            metatable.__newindex = function(object, key, value)
              if key == "level" and value > UINT32_MAX then error("fixture uint32 overflow", 0) end
              return original(object, key, value)
            end
          end
          range_bound(first_positive);range_bound(later_positive)
          local ordered = {[1]=first,[2]=later}
          setmetatable(ordered, {__pairs=function()
            local function iterate(_, key)
              if key == nil then return 1, first end
              if key == 1 then return 2, later end
            end
            return iterate, nil, nil
          end})
          game.forces = ordered
          native_credits.on_init()
          set_included(first, fish, false);set_included(later, fish, false)
          local ok, message = pcall(native_credits.on_configuration_changed)
          assert(not ok and tostring(message):find("projected carrier level exceeds the uint32 setter range", 1, true))
          assert(first._states[first_positive.name].writes.level == 0
            and later._states[later_positive.name].writes.level == 0,
            "later range refusal changed an earlier or overflowing carrier")

          -- A reset or reused force index deliberately discards its previous
          -- fixed-credit ledger. Its preflight still validates that stale
          -- record, but must use the fresh post-clear baseline rather than
          -- falsely projecting one more unit from old inclusion state.
          for _, boundary in ipairs({native_credits.on_force_created, native_credits.on_force_reset}) do
            storage, game = {}, {forces={}}
            local stale = make_force(7, {}, {[main_id]=2}, {[fish]=maximum_offset})
            game.forces[stale.index] = stale
            native_credits.on_init()
            set_included(stale, fish, false)
            local stale_positive = holder(stale, fish, "positive")
            local ok, message = pcall(boundary, {force=stale})
            assert(ok, message)
            assert(ledger(stale, fish).included == false and ledger(stale, fish).offset == maximum_offset)
            assert(stale._states[stale_positive.name].writes.level == 0,
              "fresh force boundary used a stale record to write a carrier")
          end
          descriptors, fixed_credit_scalars = original_descriptors, original_scalars
        ''')

    def test_collected_carrier_range_preflights_configuration_and_unfinished_completion(self):
        # These are independent synthetic native counts, not attainable lab
        # runs. Exercise the same one-based domain through two collected-credit
        # callers, including a valid earlier row before a later refusal.
        for phase in ("configuration", "completion"):
            for sign in (-1, 1):
                for overflow in (False, True):
                    with self.subTest(phase=phase, sign=sign, overflow=overflow):
                        self.setUp()
                        install_native_family_paid_world(self.lua, target="f210")
                        self.lua.execute(r'''
                          local phase, sign, overflow = ...
                          local family = "research_steel"
                          GROUPS={[family]={{recipe="alternate-steel",change=.17},
                            {recipe="steel-plate",change=.17}}}
                          reload_credits()
                          local rows=native_credit_definitions.collected_descriptors(GROUPS)
                          local first, last=rows[1],rows[2]
                          local before_mask, after_mask={},{}
                          for _, row in ipairs(rows) do
                            if sign==1 then before_mask[row.key]=true else after_mask[row.key]=true end
                          end
                          local force=make_collected_force(1,2,before_mask)
                          local main, foreign=force.technologies[first.main_id],force.technologies.foreign
                          local queue=phase=="completion" and {main,foreign} or {foreign}
                          force.research_queue,force.current_research=queue,queue[1]
                          -- One signed carrier must encode each completed-level
                          -- unit plus its initial level of one. Configuration
                          -- adjusts one unit; a pending completion adds one
                          -- more. Leave just enough space, or one unit less.
                          local maximum=UINT32_MAX-1
                          local start=maximum-(phase=="completion" and 2 or 1)+(overflow and 1 or 0)
                          local carrier_id=sign==1 and last.positive_id or last.negative_id
                          advance(force,carrier_id,start+1,false)
                          native_credits.on_init()
                          assert(record(force,family,last.recipe).offset==sign*start)

                          set_mask(force,after_mask,phase=="completion")
                          if phase=="completion" then
                            native_credits.on_configuration_changed()
                            assert(record(force,family,first.recipe).offset==sign)
                            assert(record(force,family,last.recipe).offset==sign*(start+1))
                            assert(native_credits.needs_research_events())
                            advance(force,main.name,3,false)
                          end
                          local counts={}
                          for name, state in pairs(force._states) do
                            counts[name]={state.writes.level,state.writes.enabled}
                          end
                          local saved={}
                          for _, row in ipairs(rows) do
                            local r=record(force,family,row.recipe)
                            saved[row.key]={record=r,offset=r.offset,completed=r.completed,
                              included=r.included,private=r.private,payable=r.payable,pending=r.pending}
                          end
                          local ok,message
                          if phase=="completion" then
                            ok,message=pcall(native_credits.on_research_finished,{research=main,by_script=false})
                          else
                            ok,message=pcall(native_credits.on_configuration_changed)
                          end
                          if overflow then
                            local reason=phase=="completion" and "unfinished credit exceeds native levels"
                              or "credit exceeds native level range"
                            assert(not ok and tostring(message):find(reason,1,true),tostring(message))
                            for name, state in pairs(force._states) do
                              assert(state.writes.level==counts[name][1] and state.writes.enabled==counts[name][2],
                                "a range refusal allowed a native write: "..name)
                            end
                            for _, row in ipairs(rows) do
                              local actual, prior=record(force,family,row.recipe),saved[row.key]
                              assert(actual==prior.record)
                              for _, field in ipairs({"offset","completed","included","private","payable","pending"}) do
                                assert(actual[field]==prior[field],"a range refusal changed "..field)
                              end
                            end
                            if phase=="completion" then assert(native_credits.needs_research_events()) end
                          else
                            assert(ok,tostring(message))
                            local r=record(force,family,last.recipe)
                            assert(r.offset==sign*maximum and r.pending==0)
                            assert(r.completed==(phase=="completion" and 2 or 1))
                            assert(force.technologies[carrier_id].level==UINT32_MAX)
                            assert(not force.technologies[carrier_id].enabled)
                            assert(record(force,family,first.recipe).offset==sign*(phase=="completion" and 2 or 1))
                            assert(not native_credits.needs_research_events())
                          end
                          local opposite_id=sign==1 and last.negative_id or last.positive_id
                          assert(force.technologies[opposite_id].level==1 and not force.technologies[opposite_id].enabled)
                          assert(force.research_queue==queue and force.current_research==queue[1]
                            and force.research_progress==.42)
                          no_foreign_write(force)
                        ''', phase, sign, overflow)

    def test_native_force_collection_userdata_is_iterated_at_configuration_boundaries(self):
        self.lua.globals().native_forces = object()
        self.lua.execute(r'''
          local force = make_force(1)
          local original_pairs = pairs
          assert(type(native_forces) == "userdata")
          pairs = function(value)
            if value == native_forces then return original_pairs({[1]=force}) end
            return original_pairs(value)
          end
          game.forces = native_forces
          native_credits.on_init()
          local fish = "fish-breeding"
          assert(ledger(force, fish).included == true)
          local descriptor = descriptor_for(fish)
          force.technologies[descriptor.main_id].level = 2
          set_included(force, fish, false)
          native_credits.on_configuration_changed()
          assert(ledger(force, fish).offset == 1)
          assert(force.technologies[descriptor.positive_id].level == 2)
        ''')

    def test_on_load_is_read_only_and_source_stays_descriptor_bounded(self):
        self.lua.execute(r'''
          local force = make_force(1)
          game.forces[1] = force
          native_credits.on_init()
          local retained = storage.mir_native_credits
          game, storage = nil, {sentinel=true}
          native_credits.on_load()
          assert(storage.sentinel == true)
          game, storage = {forces={[1]=force}}, retained
        ''')
        source = (PLAYER / "runtime/native_credits.lua").read_text(encoding="utf-8")
        self.assertIn('require("research.native_credit_definitions")', source)
        self.assertNotIn("Generator", source)
        # The original twelve pairs require no research subscription. The
        # five-family extension subscribes only for owed private queued work.
        self.lua.execute("assert(not native_credits.needs_research_events())")
        self.assertNotIn("on_tick", source)
        self.assertNotIn("reset_technology_effects", source)
        self.assertNotIn("productivity_bonus", source)
        self.assertNotIn("pairs(force.technologies)", source)
        self.assertNotIn("pairs(prototypes", source)
        self.assertIn("prototype.hidden ~= true", source)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lua-runtime-dir", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.lua_runtime_dir.resolve(strict=True)))
    from lupa.lua52 import LuaRuntime
    result = unittest.TextTestRunner(verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(NativeCreditRuntimeTests)
    )
    raise SystemExit(0 if result.wasSuccessful() else 1)
