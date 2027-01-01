"""Pure Lua 5.2 controls for MIR 5 lifecycle wiring, not native evidence."""
import argparse
import json
from pathlib import Path
import sys
import unittest
from lifecycle_world import build_lifecycle_world

ROOT = Path(__file__).resolve().parents[1]


class LifecycleTests(unittest.TestCase):
    def setUp(self):
        self.lua = build_lifecycle_world(LuaRuntime, source_root=ROOT / "source")

    def test_malformed_cap_history_remains_isolated_during_play_after_reload(self):
        self.lua.execute(r"""
          local name="recipe-prod-research_gears-1"
          local gear, other=technology(name,6,true),technology("outside",1,false)
          local owner=force(1,{[name]=gear,outside=other},{gear,other},gear,.42)
          gear.force, other.force=owner,owner
          local queue=owner.research_queue
          local bad={schema=900,owned_disabled={}}
          local saved={mir_caps=bad}
          boot({[1]=owner},3,"",saved)
          handlers.load()
          assert(saved.mir_migration_report==nil and saved.mir_caps==bad)
          handlers.events[defines.events.on_research_finished]({research=gear})
          local report=assert(saved.mir_migration_report)
          assert(report.holds.caps and saved.mir_caps==bad)
          handlers.load()
          for _,name in ipairs({"on_research_started","on_research_finished","on_research_reversed",
              "on_research_cancelled","on_technology_effects_reset","on_force_created",
              "on_force_reset","on_forces_merged"}) do
            local event=defines.events[name]
            local handler=event and handlers.events[event]
            assert(handler,name)
            handler({research=gear, force=owner, destination=owner, source_index=2})
          end
          local lifecycle=require("runtime.lifecycle")
          lifecycle.record_completed_worker_cap(owner,true)
          lifecycle.reconcile_retired_paid_work(owner,"recipe-prod-research_electric_shooting_speed-1",8)
          handlers.configuration({})
          assert(saved.mir_caps==bad and saved.mir_migration_report==report)
          lifecycle.set_migration_protection(function()return {["worker-robots-storage"]=true} end)
          lifecycle.record_completed_worker_cap(owner,true)
          assert(owner.research_queue==queue and owner.current_research==gear and owner.research_progress==.42)
          assert(gear.enabled and gear.level==6 and not other.enabled and owner.cancelled==0)
        """)

    def test_admin_restore_changes_only_one_eligible_dedicated_weapon_flag(self):
        self.lua.execute(r"""
          local id="recipe-prod-research_rocket_shooting_speed-1"
          local active=technology("unrelated-current",1,true)
          local rocket=technology(id,2,false)
          rocket.prototype.effects={{type="gun-speed",ammo_category="rocket",modifier=.1}}
          rocket.saved_progress=.27
          local foreign=technology("weapon-shooting-speed-7",8,false)
          local other=technology(id,1,false)
          local a=force(1,{[id]=rocket,[foreign.name]=foreign,[active.name]=active},{active,active},active,.42)
          local b=force(2,{[id]=other})
          local queues=a.research_queue
          local function start(mods,cap)
            boot({player=a,other=b},0,"",nil,nil,0,mods,nil,
              {["ips-max-level-research_rocket_shooting_speed"]=cap})
            prototypes.get_history=function(kind,name)
              assert(kind=="technology" and name==id)
              return {created="more-infinite-research"}
            end
            return require("runtime.lifecycle").restore_dedicated_weapon_research
          end
          local restore=start({},0)
          assert(not pcall(restore,a,foreign.name) and not pcall(restore,a,"recipe-prod-research_electric_shooting_speed-1"))
          assert(not pcall(restore,nil,id))
          rocket.prototype.enabled=false
          assert(not pcall(restore,a,id) and rocket.enabled==false)
          rocket.prototype.enabled=true
          prototypes.get_history=function()return {created="another-mod"}end
          assert(not pcall(restore,a,id) and rocket.enabled==false)
          restore=start({},1)
          assert(not pcall(restore,a,id) and rocket.enabled==false)
          restore=start({discovery_tree="0.0.1"},0)
          assert(not pcall(restore,a,id) and rocket.enabled==false)
          restore=start({},0)
          local cap_state={schema=1,owned_disabled={[1]={[id]={disabled=false}}}}
          storage.mir_caps=cap_state
          assert(not pcall(restore,a,id) and storage.mir_caps==cap_state and rocket.enabled==false)
          storage.mir_caps=nil
          rocket.prototype.effects[1].ammo_category="cannon-shell"
          assert(not pcall(restore,a,id) and rocket.enabled==false)
          rocket.prototype.effects[1].ammo_category="rocket"
          assert(restore(a,id)==true and restore(a,id)==false)
          assert(rocket.enabled and rocket.level==2 and rocket.saved_progress==.27 and not rocket.researched
            and not rocket.visible_when_disabled and other.enabled==false and foreign.enabled==false)
          assert(a.current_research==active and a.research_queue==queues and a.research_progress==.42 and a.cancelled==0)
          assert(storage.mir_caps==nil,"manual restoration allocated cap authority")
        """)

    def test_registered_native_command_restores_each_supported_single_category(self):
        self.lua.execute(r"""
          for _, case in ipairs({{"rocket","rocket"},{"cannon","cannon-shell"},
              {"flamethrower","flamethrower"}}) do
            local id="recipe-prod-research_"..case[1].."_shooting_speed-1"
            local first, second=technology(id,1,false),technology(id,1,false)
            first.prototype.effects={{type="gun-speed",ammo_category=case[2],modifier=.1}}
            second.prototype.effects=first.prototype.effects
            local a,b=force(1,{[id]=first}),force(2,{[id]=second})
            local callbacks={}
            commands={add_command=function(name,_,callback)callbacks[name]=callback end}
            boot({["main force"]=a,["other"]=b},0,"")
            prototypes.get_history=function(kind,name)
              assert(kind=="technology" and name==id)
              return {created="more-infinite-research"}
            end
            local command=assert(callbacks["mir-native-continuation-recovery"])
            local arguments="restore-dedicated "..id.." "
            assert(not command({parameter=arguments.."unknown"}))
            assert(not first.enabled and not second.enabled)
            assert(command({parameter=arguments.."main force"}))
            assert(first.enabled and not second.enabled and first.level==1 and first.saved_progress==0)
            assert(command({parameter=arguments.."main force"}),"repeat command is not idempotent")
          end
        """)

    def test_nested_queue_start_keeps_cap_rights_attached_through_relaxation(self):
        self.lua.execute('''
          local name = "recipe-prod-research_gears-1"
          local gear, probe = technology(name, 6, true), technology("unrelated-probe", 1, true)
          local f = force(1, {[name]=gear, [probe.name]=probe}, {gear, probe}, gear, .42)
          gear.force, probe.force = f, f
          boot({[1]=f}, 3, "")
          local meta, nested, before, after = getmetatable(f), 0
          local write = meta.__newindex
          meta.__newindex = function(object, key, value)
            local current = object.current_research
            write(object, key, value)
            if key == "research_queue" and current ~= object.current_research and object.current_research then
              nested = nested + 1
              before = storage.mir_caps
              handlers.events[defines.events.on_research_started]({research=object.current_research})
              after = storage.mir_caps
            end
          end
          require("runtime.lifecycle").on_init()
          local state = storage.mir_caps
          assert(nested == 1 and before ~= nil and after == before,
            "nested queue callback detached the outer cap writer's state")
          assert(state == before and state.owned_disabled[1][name].disabled == true,
            "native disablement lost its durable restoration right")
          assert(not gear.enabled and gear.visible_when_disabled and gear.level == 6 and not gear.researched)
          assert(gear.saved_progress == .42)
          assert(f.current_research == probe and #f.research_queue == 1 and f.research_queue[1] == probe)

          -- A later independent force starts disabled by another owner. Its
          -- visibility write is ours; its enablement is never ours to restore.
          local foreign = technology(name, 6, false)
          local other = force(2, {[name]=foreign})
          foreign.force = other
          game.forces[2] = other
          require("runtime.lifecycle").on_force_created({force=other})
          assert(state.owned_disabled[2][name].disabled == false)
          local saved, queue = storage, f.research_queue
          boot({[1]=f, [2]=other}, 0, "", saved)
          require("runtime.lifecycle").on_configuration_changed({})
          assert(gear.enabled and not gear.visible_when_disabled,
            "relaxation did not restore the outer writer's actual flags")
          assert(not foreign.enabled and not foreign.visible_when_disabled,
            "relaxation changed the foreign enablement baseline")
          assert(gear.level == 6 and not gear.researched and foreign.level == 6 and not foreign.researched)
          assert(f.research_queue == queue and f.current_research == probe)
          assert(storage.mir_caps == nil, "completed outermost relaxation retained empty cap state")
        ''')

    def test_nested_queue_failure_unwinds_state_lifetime_without_replacing_error(self):
        self.lua.execute('''
          local name = "recipe-prod-research_gears-1"
          local gear, probe = technology(name, 6, true), technology("unrelated-probe", 1, true)
          local f = force(1, {[name]=gear, [probe.name]=probe}, {gear, probe}, gear, .42)
          gear.force, probe.force = f, f
          boot({[1]=f}, 3, "")
          local meta, sentinel = getmetatable(f), {}
          local write = meta.__newindex
          meta.__newindex = function(object, key, value)
            local current = object.current_research
            write(object, key, value)
            if key == "research_queue" and current ~= object.current_research then
              handlers.events[defines.events.on_research_started]({research=object.current_research})
              error(sentinel, 0)
            end
          end
          local ok, reason = pcall(require("runtime.lifecycle").on_init)
          assert(not ok and reason == sentinel, "reconciliation replaced the original structured error")
          meta.__newindex = write
          -- A later ordinary callback must be able to finish empty-state
          -- cleanup. An unbalanced transient depth would pin it indefinitely.
          handlers.events[defines.events.on_research_started]({research=probe})
          assert(storage.mir_caps == nil, "failed reconciliation left its state lifetime active")
          assert(gear.enabled and gear.level == 6 and not gear.researched)
          assert(f.current_research == probe and #f.research_queue == 1)
        ''')

    def test_required_restoration_catalogue_export_cannot_silently_drop_rights(self):
        for active in ({}, {"space-age": "2.1.23"}):
            for missing in (None, False, "wrong", 12):
                with self.subTest(active=active, missing=missing):
                    self.setUp()
                    self.lua.globals().bad_restoration_export = missing
                    self.lua.globals().active_selection = self.lua.table_from(active)
                    self.lua.execute('''
                      boot({},0,"",nil,nil,0,active_selection)
                      local catalogue=require("runtime.catalogue")
                      catalogue.restoration_only=bad_restoration_export
                      package.loaded["runtime.lifecycle"]=nil
                      local before=storage
                      local ok,reason=pcall(require,"runtime.lifecycle")
                      assert(not ok,"missing required restoration catalogue became an empty selection")
                      assert(tostring(reason):find("requires callable restoration_only",1,true))
                      assert(storage==before and next(storage)==nil,
                        "broken restoration interface allocated or rewrote cap rights")
                    ''')
        self.setUp()
        self.lua.execute('''
          boot({},0,"")
          local catalogue=require("runtime.catalogue")
          catalogue.restoration_only=function()return {}end
          package.loaded["runtime.lifecycle"]=nil
          local lifecycle=require("runtime.lifecycle")
          lifecycle.on_load()
          assert(next(storage)==nil,"valid empty restoration result initialized state")
        ''')

    def test_full_worker_owner_is_capped_from_first_four_and_public_head_stays_retired(self):
        self.lua.execute(r'''
          for _, configured in ipairs({0, 4, 8}) do
            local name, owner_name = "worker-robots-storage-4", "mir-worker-storage-default-4"
            local head, owner = technology(name, 4, false), technology(owner_name, 4)
            local f = force(91, {[name]=head, [owner_name]=owner}, {owner, owner}, owner, 0.37)
            head.force, owner.force = f, f
            boot({[91]=f}, 0, "", nil, nil, 0, nil, nil,
              {["mir-max-level-worker-robots-storage"]=configured})
            local catalogue, original = require("runtime.catalogue"), require("runtime.catalogue").declared
            catalogue.declared = function()
              local rows = original()
              for _, row in ipairs(rows) do if row.id == name then
                local ordinary = {};for key, value in pairs(row) do ordinary[key] = value end
                row.fixed_maximum, ordinary.id, ordinary.progression = 4, owner_name, 4
                rows[#rows+1] = ordinary;break
              end end
              return rows
            end
            package.loaded["runtime.lifecycle"] = nil
            local lifecycle = require("runtime.lifecycle")
            lifecycle.on_init()
            assert(lifecycle.cap_limits(f)[name] == 4)
            assert(lifecycle.cap_limits(f)[owner_name] == configured)
            assert(not head.enabled and owner.enabled and f.current_research == owner and f.research_progress == 0.37)
            assert(#f.research_queue == (configured == 4 and 1 or 2), "first native level cap discarded admitted work")
            -- The native owner completed its first ordinary level. The worker
            -- only settles the public prerequisite/debit; caps handle this event.
            owner.level, head.level = 5, 5
            f.research_queue, f.current_research, f.research_progress = {owner}, owner, 0.23
            lifecycle.on_research_finished({research=owner})
            assert(not head.enabled and owner.enabled == (configured ~= 4))
            if configured ~= 4 then assert(f.current_research == owner and f.research_progress == 0.23) end
          end
        ''')

    def test_split_worker_head_does_not_claim_an_external_disablement(self):
        self.lua.execute(r'''
          local name = "worker-robots-storage-4"
          local head, gate = technology(name, 5, false), technology("mir-worker-storage-head-4", 4, false)
          gate.researched = true
          local f = force(92, {[name]=head, [gate.name]=gate})
          head.force, gate.force = f, f
          boot({[92]=f}, 0)
          local catalogue, original = require("runtime.catalogue"), require("runtime.catalogue").declared
          catalogue.declared = function()
            local rows = original()
            for _, row in ipairs(rows) do if row.id == name then row.fixed_maximum = 4 end end
            return rows
          end
          package.loaded["runtime.lifecycle"] = nil
          local lifecycle = require("runtime.lifecycle")
          lifecycle.on_init()
          gate.researched, head.level = false, 4
          lifecycle.on_research_reversed({research=head})
          assert(not head.enabled, "head cap restored another mod's disablement")
        ''')

    def test_held_public_worker_cap_only_operates_on_the_admitted_current_row(self):
        self.lua.execute(r'''
          local name,alias_name="worker-robots-storage-4","mir-worker-storage-default-4"
          local canonical,alias,other=technology(name,10,true),technology(alias_name,20,false),technology("outside",1,true)
          local f=force(92,{[name]=canonical,[alias_name]=alias,outside=other},{other},other,.42)
          canonical.force,alias.force,other.force=f,f,f
          boot({[92]=f},3)
          local lifecycle=require("runtime.lifecycle")
          local limit,broad_hold=10,false
          lifecycle.set_migration_protection(function()
            return broad_hold or {["worker-robots-storage"]=true}
          end,function(force,restore)
            assert(force==f)
            if canonical.enabled or restore then return limit end
          end)
          local queue=f.research_queue
          lifecycle.on_configuration_changed({})
          assert(canonical.enabled and lifecycle.cap_limits(f)[name]==10)
          canonical.level=11
          lifecycle.on_forces_merged({destination=f,source_index=99},"worker-robots-storage")
          assert(canonical.enabled,"uncertain merge must keep its native work")
          broad_hold=true;lifecycle.on_research_finished({research=canonical})
          assert(canonical.enabled,"whole-force queue hold must win")
          broad_hold=false;lifecycle.on_research_finished({research=canonical})
          assert(not canonical.enabled and canonical.visible_when_disabled)
          assert(storage.mir_caps.owned_disabled[f.index][name].disabled==true)
          assert(lifecycle.cap_limits(f)[name]==10)
          limit=12;lifecycle.on_configuration_changed({})
          assert(canonical.enabled and not canonical.visible_when_disabled and canonical.level==11)
          assert(not alias.enabled and alias.level==20 and not alias.visible_when_disabled)
          assert(f.research_queue==queue and f.current_research==other and f.research_progress==.42)
          canonical.enabled=false;lifecycle.on_configuration_changed({})
          assert(not canonical.enabled,"foreign disablement must remain")
        ''')

    def test_split_worker_cap_restoration_right_follows_the_transferred_native_work(self):
        self.lua.execute(r'''
          for _, original_level in ipairs({4, 10}) do
          for _, proof in ipairs({-1, 0, 1}) do
            local name, tail_name = "worker-robots-storage-4", "mir-worker-storage-default-4"
            local head, tail, gate = technology(name, original_level, false), technology(tail_name, 4),
              technology("mir-worker-storage-head-4", 4, false)
            head.visible_when_disabled = true
            local f = force(93, {[name]=head, [tail_name]=tail, [gate.name]=gate})
            head.force, tail.force, gate.force = f, f, f
            local right = proof >= 0 and {disabled=proof == 1, visible_when_disabled=false} or nil
            local saved = right and {mir_caps={schema=1, owned_disabled={[93]={[name]=right}}}} or {}
            boot({[93]=f}, 0, "", saved)
            local catalogue, original = require("runtime.catalogue"), require("runtime.catalogue").declared
            catalogue.declared = function()
              local rows = original()
              for _, row in ipairs(rows) do
                if row.id == name then
                  local later = {}
                  for key, value in pairs(row) do later[key] = value end
                  row.fixed_maximum, later.id, later.progression = 4, tail_name, 4
                  rows[#rows + 1] = later
                  break
                end
              end
              return rows
            end
            package.loaded["runtime.lifecycle"] = nil
            local lifecycle = require("runtime.lifecycle")
            local transfer = {kind="default-native-owner-transfer", items={{force=f, phase="owned", moved=true}}}
            local cap_plan = lifecycle.preflight_worker_storage_split_caps(transfer)
            assert(not right or storage.mir_caps.owned_disabled[93][name] == right,
              "preflight consumed the old cap proof")
            -- Simulate only the worker's exact native flag/level transfer.
            tail.level, tail.enabled, tail.visible_when_disabled = head.level, head.enabled, head.visible_when_disabled
            head.level, gate.researched = original_level >= 5 and 5 or 4, original_level >= 5
            head.visible_when_disabled = original_level >= 5
            lifecycle.apply_worker_storage_split_caps(cap_plan)
            assert(not right or storage.mir_caps.owned_disabled[93][tail_name] == right,
              "the original cap proof was replaced or lost")
            lifecycle.on_init()
            assert(tail.enabled == (proof == 1), "unlimited tail restoration ignored exact prior ownership")
            assert(not head.enabled and head.visible_when_disabled == (original_level >= 5),
              "transferred cap proof re-enabled the retired public head")
            assert(tail.visible_when_disabled == (proof < 0), "tail visibility ownership did not follow its work")
          end
          end
        ''')

    def test_split_worker_cap_conflict_fails_without_consuming_either_right(self):
        self.lua.execute(r'''
          boot({}, 0)
          local lifecycle = require("runtime.lifecycle")
          local head, tail = {disabled=true}, {disabled=false}
          local rights = {["worker-robots-storage-4"]=head, ["mir-worker-storage-default-4"]=tail}
          storage.mir_caps = {schema=1, owned_disabled={[94]=rights}}
          local ok = pcall(lifecycle.preflight_worker_storage_split_caps,
            {kind="default-native-owner-transfer", items={{force={index=94}, phase="tail", moved=true}}})
          assert(not ok and rights["worker-robots-storage-4"] == head
            and rights["mir-worker-storage-default-4"] == tail, "conflicting cap proof was overwritten")
        ''')

    def test_full_worker_cap_raise_restores_only_actual_prior_enablement(self):
        self.lua.execute(r'''
          for _, settled in ipairs({false, true}) do
          for _, external in ipairs({false, true}) do
            local name, owner_name = "worker-robots-storage-4", "mir-worker-storage-default-4"
            local level = settled and 11 or 5
            local head, owner = technology(name, 5, false), technology(owner_name, level, not settled and not external)
            local tail = technology("unrelated-queued-research", 1)
            local f = force(97, {[name]=head, [owner_name]=owner, [tail.name]=tail}, {tail}, tail, .42)
            head.force, owner.force = f, f
            local function load_caps(maximum, saved)
              boot({[97]=f}, 0, "", saved, nil, 0, nil, nil, {["mir-max-level-worker-robots-storage"]=maximum})
              local catalogue, original = require("runtime.catalogue"), require("runtime.catalogue").declared
              catalogue.declared = function()
                local rows = original()
                for _, row in ipairs(rows) do if row.id == name then
                  local ordinary = {};for key, value in pairs(row) do ordinary[key] = value end
                  row.fixed_maximum, ordinary.id, ordinary.progression = 4, owner_name, 4
                  rows[#rows+1] = ordinary;break
                end end
                return rows
              end
              package.loaded["runtime.lifecycle"] = nil
              return require("runtime.lifecycle")
            end
            local lifecycle = load_caps(level - 1)
            if settled then lifecycle.record_completed_worker_cap(f, not external) else lifecycle.on_init() end
            assert(not owner.enabled and storage.mir_caps.owned_disabled[97][owner_name].disabled == not external)
            if settled and external then
              lifecycle.record_completed_worker_cap(f, true)
              assert(storage.mir_caps.owned_disabled[97][owner_name].disabled == false)
            end
            lifecycle = load_caps(level + 1, storage)
            lifecycle.on_configuration_changed({mod_changes={}, mod_startup_settings_changed=true})
            assert(owner.enabled == not external, "cap increase enabled a foreign-disabled native owner")
            assert(not head.enabled, "cap increase enabled the retired public head")
            assert(owner.level == level and not owner.visible_when_disabled)
            assert(f.current_research == tail and f.research_progress == .42 and #f.research_queue == 1)
          end
          end
        ''')

    def test_provider_handover_releases_positive_head_cap_rights_without_enabling_retired_owner(self):
        self.lua.execute(r'''
          for _, positive in ipairs({false,true}) do
          for _, incoming_enabled in ipairs({false,true}) do
          for _, already_enabled in ipairs({false,true}) do
            local public=technology("worker-robots-storage-4",4,already_enabled)
            public.researched,public.visible_when_disabled=true,true
            public.prototype.enabled,public.prototype.visible_when_disabled=incoming_enabled,false
            local owner=technology("mir-worker-storage-default-4",4,false)
            local private=technology("mir-worker-storage-preservation-4",8)
            local f=force(98,{[public.name]=public,[owner.name]=owner,[private.name]=private},{private},private,.42)
            boot({[98]=f},0)
            local right={disabled=positive,visible_when_disabled=false}
            storage.mir_caps={schema=1,owned_disabled={[98]={[public.name]=right,[owner.name]={disabled=true}}}}
            local lifecycle=require("runtime.lifecycle")
            local plan=lifecycle.preflight_worker_storage_split_caps({kind="default-native-provider-handover",items={{force=f}}})
            assert(public.enabled==already_enabled and public.visible_when_disabled)
            lifecycle.apply_worker_storage_split_caps(plan)
            assert(public.enabled==(already_enabled or positive and incoming_enabled))
            assert(not public.visible_when_disabled and public.level==4 and public.researched)
            assert(not owner.enabled and owner.level==4, "released cap right enabled retired default owner")
            assert(not storage.mir_caps.owned_disabled[98])
            assert(f.current_research==private and f.research_progress==.42 and #f.research_queue==1 and f.cancelled==0)
          end end end
        ''')

    def test_provider_handover_cap_revalidation_refuses_stale_rights_before_flag_writes(self):
        self.lua.execute(r'''
          local public=technology("worker-robots-storage-4",4,false)
          public.prototype.visible_when_disabled=false;public.visible_when_disabled=true
          local f=force(99,{[public.name]=public})
          boot({[99]=f},0)
          local right={disabled=true,visible_when_disabled=false}
          storage.mir_caps={schema=1,owned_disabled={[99]={[public.name]=right}}}
          local lifecycle=require("runtime.lifecycle")
          local plan=lifecycle.preflight_worker_storage_split_caps({kind="default-native-provider-handover",items={{force=f}}})
          right.disabled=false
          assert(not pcall(lifecycle.apply_worker_storage_split_caps,plan))
          assert(not public.enabled and public.visible_when_disabled and storage.mir_caps.owned_disabled[99][public.name]==right)
          right.disabled="invalid"
          assert(not pcall(lifecycle.preflight_worker_storage_split_caps,{kind="default-native-provider-handover",items={{force=f}}}))
          assert(not public.enabled and public.visible_when_disabled)
        ''')

    def test_provider_handover_installs_quota_only_after_native_work_is_settled(self):
        self.lua.execute(r'''
          boot({},1)
          local worker,lifecycle=require("runtime.worker_robot_storage"),require("runtime.lifecycle")
          local trace={};local function note(s)trace[#trace+1]=s end
          local native={kind="default-native-provider-handover"}
          worker.default_owner_preflight=function()note("native-preflight");return native end
          worker.default_owner_delegated=function(plan)return plan==native end
          worker.preflight=function(event,route,delegated)assert(delegated==native);note("legacy-preflight");return "quota"end
          lifecycle.preflight_worker_storage_split_caps=function(plan)assert(plan==native);note("caps-preflight");return "rights"end
          worker.default_owner_apply=function(plan)assert(plan==native);note("native-apply")end
          worker.apply=function(plan)assert(plan=="quota");note("quota-apply")end
          lifecycle.apply_worker_storage_split_caps=function(plan)assert(plan=="rights");note("rights-apply")end
          lifecycle.on_configuration_changed=function()note("caps-config")end
          handlers.configuration()
          assert(table.concat(trace,",")=="native-preflight,legacy-preflight,caps-preflight,native-apply,quota-apply,rights-apply,caps-config")
        ''')

    def test_worker_split_preflights_before_writes_and_settles_before_caps(self):
        self.lua.execute(r'''
          boot({}, 1)
          local worker, lifecycle = require("runtime.worker_robot_storage"), require("runtime.lifecycle")
          local trace = {}
          local function note(value) trace[#trace + 1] = value end
          worker.preflight = function() note("legacy-preflight");return "legacy" end
          worker.default_owner_preflight = function() note("split-preflight");return "split" end
          lifecycle.preflight_worker_storage_split_caps = function(plan)
            assert(plan == "split");note("caps-preflight");return "rights"
          end
          worker.apply = function(plan) assert(plan == "legacy");note("legacy-apply") end
          worker.default_owner_apply = function(plan) assert(plan == "split");note("split-apply") end
          lifecycle.apply_worker_storage_split_caps = function(plan)
            assert(plan == "rights");note("rights-apply")
          end
          lifecycle.on_configuration_changed = function() note("caps-config") end
          handlers.configuration()
          assert(table.concat(trace, ",") == "split-preflight,legacy-preflight,caps-preflight,legacy-apply,split-apply,rights-apply,caps-config",
            "worker/cap transfer performed writes before all preflights or applied caps too early")
          trace = {}
          worker.default_owner_on_research_finished = function() note("split-finished");return false end
          worker.on_research_event = function() note("legacy-finished");return false end
          lifecycle.caps_active = function() return true end
          lifecycle.on_research_finished = function() note("caps-finished") end
          local row = technology("worker-robots-storage-4", 5)
          row.force = force(95, {[row.name]=row})
          handlers.events[defines.events.on_research_finished]({research=row, by_script=false})
          assert(table.concat(trace, ",") == "split-finished,legacy-finished,caps-finished",
            "head cap ran before native queued work moved onto its stable tail")
          trace = {}
          worker.default_owner_mutating = function(event) return event.research.force.index == 95 end
          handlers.events[defines.events.on_research_finished]({research=row, by_script=false})
          assert(table.concat(trace, ",") == "split-finished,legacy-finished",
            "nested native split event reconciled caps during queue mutation")
          trace = {}
          row.force.index = 96
          handlers.events[defines.events.on_research_finished]({research=row, by_script=false})
          assert(table.concat(trace, ",") == "split-finished,legacy-finished,caps-finished",
            "native split guard suppressed another force's cap callback")
          trace = {}
          -- A changed, genuinely settled default holder fulfils its public
          -- prerequisite. The worker boundary now reports that separately
          -- from a durable deferred completion marker.
          worker.default_owner_on_research_finished = function() note("split-finished");return true,true end
          local tail = technology("mir-worker-storage-default-4", 5)
          row.force.technologies[tail.name] = tail
          tail.force = row.force
          lifecycle.on_research_finished = function(event) note(event.research.name) end
          handlers.events[defines.events.on_research_finished]({research=tail, by_script=false})
          assert(table.concat(trace, ",") == "split-finished,legacy-finished,mir-worker-storage-default-4,worker-robots-storage-4",
            "completion invoked an extra cap callback for a different technology")
          trace = {}
          worker.default_owner_on_research_finished = function() note("split-finished");return true,false end
          handlers.events[defines.events.on_research_finished]({research=tail, by_script=false})
          assert(table.concat(trace, ",") == "split-finished,legacy-finished,mir-worker-storage-default-4",
            "deferred native completion published the public worker cap callback")
        ''')

    def test_fixture_boot_reconstructs_the_runtime_catalogue_for_a_changed_mod_configuration(self):
        self.lua.execute(r'''
          -- The authored catalogue/support contract assigns plastic to the
          -- native plastic-bar-productivity owner specifically in Space Age.
          local name="plastic-bar-productivity"
          local function present()
            for _,row in ipairs(require("runtime.catalogue").declared()) do
              if row.id==name then return true end
            end
            return false
          end
          local world=force(1,{}, {},nil,nil)
          boot({[1]=world},0,"",nil,nil,0,{base="2.1.23"},nil,nil,false)
          assert(not present(),"Base fixture invented a Space Age native owner")
          boot({[1]=world},0,"",nil,nil,0,{base="2.1.23",["space-age"]="2.1.23"},nil,nil,false)
          assert(present(),"fixture reused the prior control state's Base catalogue")
        ''')

    def test_completed_native_prototype_creators_control_braking_caps_and_owned_restoration(self):
        editions = json.loads((ROOT / "targets/editions.json").read_text(encoding="utf-8"))["targets"]
        for target_id, engine in (("f200", "2.0.77"), ("f210", "2.1.23")):
            for space_age in (False, True):
                for creator in ("more-infinite-research", "foreign-owner"):
                    for originally_enabled in (False, True):
                        with self.subTest(target=target_id, space_age=space_age,
                                          creator=creator, enabled=originally_enabled):
                            self.setUp()
                            target = {**editions[target_id], "id": target_id}
                            self.lua.globals().selected_target = self.lua.table_from(target)
                            self.lua.globals().selected_engine = engine
                            self.lua.globals().selected_space_age = space_age
                            self.lua.globals().selected_creator = creator
                            self.lua.globals().originally_enabled = originally_enabled
                            self.lua.execute(r'''
                              package.loaded["platform.target"] = selected_target
                              local name = "braking-force-8"
                              local prototype_fields = {name=name, enabled=true, max_level=4294967295,
                                effects={{type="train-braking-force-bonus",modifier=.1}}}
                              local prototype = setmetatable({}, {__index=prototype_fields,
                                __newindex=function() error("cap mutated a prototype") end})
                              local native = {name=name,valid=true,level=11,researched=false,
                                prototype=prototype,saved_progress=0}
                              local braking = setmetatable({enabled=originally_enabled,visible_when_disabled=false},
                                {__index=native,__newindex=function(_,key) error("cap wrote native research "..key) end})
                              local current, other = technology("foreign-current",1,true), technology("foreign-other",1,true)
                              local world = force(7,{[name]=braking,[current.name]=current,[other.name]=other},
                                {current,braking,other},current,.42)
                              native.force,current.force,other.force = world,world,world
                              local world_meta = getmetatable(world)
                              local old_read,old_write = world_meta.__index,world_meta.__newindex
                              world_meta.__index=function(object,key)
                                if key=="train_braking_force_bonus" then return .75 end
                                return old_read(object,key)
                              end
                              world_meta.__newindex=function(object,key,value)
                                if key=="train_braking_force_bonus" then error("cap rewrote earned bonus") end
                                return old_write(object,key,value)
                              end
                              script={active_mods={base=selected_engine}}
                              if selected_space_age then script.active_mods["space-age"]=selected_engine end
                              mods=script.active_mods
                              helpers={game_version=selected_engine}
                              local saved={foreign_state={token="preserve"}}
                              local raw_require=require
                              local history_reads=0
                              local function parse(limit)
                                require=raw_require
                                local modules={}
                                for key in pairs(package.loaded) do
                                  if key:match("^runtime%.") or key:match("^research%.") or key:match("^compatibility%.") then
                                    modules[#modules+1]=key
                                  end
                                end
                                for _,key in ipairs(modules) do package.loaded[key]=nil end
                                settings={startup=startup_values(0,"",0)}
                                settings.startup["mir-max-level-braking-force"]={value=limit}
                                prototypes={recipe={},technology=setmetatable({[name]=prototype},
                                  {__pairs=function() error("enumerated completed prototype map") end}),
                                  get_history=function(kind,id)
                                    assert(kind=="technology" and id==name)
                                    history_reads=history_reads+1
                                    return {created=selected_creator}
                                  end}
                                game,storage=nil,nil
                                local lifecycle=require("runtime.lifecycle")
                                assert(game==nil and storage==nil,"control parse initialized native/saved state")
                                prototypes.get_history=function() error("callback read prototype provenance") end
                                require=function(id) error("post-parse require: "..id) end
                                game,storage={forces={[7]=world}},saved
                                return lifecycle
                              end
                              local lifecycle=parse(10)
                              local limits=lifecycle.cap_limits(world)
                              if selected_creator=="more-infinite-research" then
                                assert(limits[name]==10,"MIR-created continuation lost its configured cap")
                              else assert(limits[name]==nil,"foreign-created continuation acquired a MIR cap") end
                              assert(history_reads<=1,"unbounded creator lookups during control parse")
                              lifecycle.on_init()
                              local owned=selected_creator=="more-infinite-research"
                              assert(braking.enabled==(not owned and originally_enabled))
                              assert(braking.visible_when_disabled==owned)
                              local queue=world.research_queue
                              assert(#queue==(owned and 2 or 3) and queue[1]==current and queue[#queue]==other)
                              assert(world.current_research==current and world.research_progress==.42 and world.cancelled==0)
                              assert(braking.level==11 and braking.researched==false and world.train_braking_force_bonus==.75)
                              local record=storage.mir_caps and storage.mir_caps.owned_disabled[7]
                              if owned then assert(record[name].disabled==originally_enabled)
                              else assert(record==nil or record[name]==nil) end
                              local original_storage=storage
                              game=setmetatable({}, {__index=function() error("load read game") end})
                              storage=setmetatable({}, {__index=function(_, key)
                                assert(key=="mir_caps","load read unrelated saved state")
                              end,
                                __newindex=function() error("load wrote saved state") end})
                              lifecycle.on_load()
                              assert(history_reads<=1)
                              saved=original_storage
                              lifecycle=parse(0)
                              lifecycle.on_configuration_changed({})
                              assert(history_reads<=2,"configuration callback rescanned provenance")
                              assert(braking.enabled==originally_enabled and not braking.visible_when_disabled)
                              assert(braking.level==11 and world.train_braking_force_bonus==.75)
                              assert(world.current_research==current and world.research_progress==.42 and world.cancelled==0)
                              assert(saved.foreign_state.token=="preserve")
                              local remaining=saved.mir_caps and saved.mir_caps.owned_disabled[7]
                              assert(remaining==nil or remaining[name]==nil,"uncap retained restoration rights")
                            ''')

    def test_bob_angel_stages_use_named_effective_recipe_caps_without_losing_earned_levels(self):
        self.lua.execute('''
          local target = require("platform.target")
          target.id, target.factorio_version, target.cargo_research = "f200", "2.0", false
          local active = {
            base="2.0.77", angelsbioprocessing="2.0.3", angelsbioprocessinggraphics="2.0.0",
            angelspetrochem="2.0.3", angelspetrochemgraphics="2.0.1",
            angelsrefining="2.0.4", angelsrefininggraphics="2.0.0",
            angelssmelting="2.0.5", angelssmeltinggraphics="2.0.0",
            bobelectronics="2.1.1", boblibrary="2.1.0", bobores="2.1.2",
            bobplates="2.1.1", bobrevamp="2.1.1",
          }
          local family = "research_material_aluminium"
          local early_id, late_id = "recipe-prod-" .. family .. "-1", "recipe-prod-" .. family .. "-4"
          local named_routes = {
            research_material_aluminium = {"angels-plate-aluminium", "angels-plate-aluminium-2"},
            research_material_copper_tungsten = {"bob-copper-tungsten-alloy"},
            research_material_gold = {"angels-plate-gold", "angels-plate-gold-2", "angels-wire-gold-2"},
            research_material_tin = {"angels-plate-tin", "angels-plate-tin-2"},
            research_material_titanium = {"angels-plate-titanium", "angels-plate-titanium-2"},
          }
          local function proto(id, level, maximum, change)
            return {name=id, valid=true, enabled=true, hidden=false, level=level, max_level=maximum, effects={
              {type="change-recipe-productivity",recipe="angels-plate-aluminium",change=change},
              {type="change-recipe-productivity",recipe="angels-plate-aluminium-2",change=change},
            }}
          end
          local function material_history(kind, id)
            if kind == "technology" and (id == early_id or id == late_id) then
              return {created="more-infinite-research"}
            end
          end
          local one_point, two_points = .009999999776482582, .019999999552965164
          local native_changes = {[.5]=one_point, [1.49]=one_point, [2]=two_points, [2.9]=two_points}
          local function native_recipe_caps(first, second)
            local values = {}
            for _, routes in pairs(named_routes) do
              for _, name in ipairs(routes) do values[name] = {maximum_productivity=3} end
            end
            values["angels-plate-aluminium"] = {maximum_productivity=first}
            values["angels-plate-aluminium-2"] = {maximum_productivity=second}
            local reads = 0
            return setmetatable({}, {
              __index=function(_, name) reads = reads + 1; return values[name] end,
              __pairs=function() error("lifecycle scanned recipe prototypes") end,
            }), function() return reads end
          end
          -- Each native cap table is deliberately non-enumerable. Lifecycle
          -- may read declared recipe names but must not scan the foreign
          -- recipe catalogue or reconstruct recycling policy.
          local scenarios = {
            -- The selected 125% global prototype cap wins over the authored
            -- default: ceil(1.25 / .02) = 63.
            {percent=2, user=0, expected=63, earned=64, first=1.25, second=1.25},
            -- A technology remains useful until every effect is capped. The
            -- first named route has 400% and the second 200%, so its cap is
            -- max(ceil(4/.02), ceil(2/.02)) = 200 rather than 100.
            {percent=2, user=0, expected=200, earned=201, first=4, second=2},
            -- A genuine zero on one route cannot erase the useful sibling.
            {percent=2, user=0, expected=100, earned=101, first=0, second=2},
            -- The engine delivers one whole point at 1.49% and two at
            -- 2.9%. A raw division would retire either stream too early.
            {percent=1.49, user=0, expected=50, earned=51, first=.5, second=.5, lifted=1},
            {percent=2.9, user=0, expected=14, earned=15, first=.28, second=.28},
            {percent=.5, user=0, expected=25, earned=26, first=.25, second=.25, lifted=.5},
            -- Explicit user caps remain an upper bound after native caps.
            {percent=2, user=2, expected=2, earned=3, first=4, second=2},
            {percent=2, user=40, expected=40, earned=41, first=4, second=2},
          }
          for _, scenario in ipairs(scenarios) do
            local early, late = technology(early_id, 3, true), technology(late_id, scenario.earned, true)
            local change = native_changes[scenario.percent]
            early.researched = true
            early.prototype, late.prototype = proto(early_id, 1, 3, change), proto(late_id, 4, 4294967295, change)
            local sentinel = technology("foreign-earned", 72, false)
            local player = force(1, {[early_id]=early, [late_id]=late, [sentinel.name]=sentinel})
            local recipe_caps, recipe_reads = native_recipe_caps(scenario.first, scenario.second)
            boot({player}, 0, nil, nil, nil, 0, active, nil, {
              ["ips-effect-per-level-" .. family]=scenario.percent,
              ["ips-max-level-" .. family]=scenario.user,
            }, recipe_caps, nil, material_history)
            local limits = require("runtime.lifecycle").cap_limits(player)
            assert(limits[early_id] == scenario.expected and limits[late_id] == scenario.expected)
            assert(recipe_reads() == 2, "lifecycle did not cache the named native recipe caps")
            local declared = require("research.catalogue").declared()
            local material_count = 0
            local seen_families = {}
            for _, row in ipairs(declared) do
              if row.productivity_ceiling then
                material_count = material_count + 1
                assert(row.productivity_ceiling == 3 and row.ownership_kind == "authored_generated")
                assert(row.cap_setting == "ips-max-level-" .. row.family)
                assert(type(row.productivity_recipes) == "table" and #row.productivity_recipes > 0)
                local expected = named_routes[row.family]
                assert(expected and #expected == #row.productivity_recipes)
                for index, name in ipairs(expected) do assert(row.productivity_recipes[index] == name) end
                seen_families[row.family] = (seen_families[row.family] or 0) + 1
              end
            end
            assert(material_count == 10)
            for key in pairs(named_routes) do assert(seen_families[key] == 2) end
            for _, row in ipairs(declared) do
              if row.id == early_id then
                assert(row.productivity_recipes[1] == "angels-plate-aluminium"
                  and row.productivity_recipes[2] == "angels-plate-aluminium-2"
                  and row.productivity_recipes[3] == nil)
              end
            end
            handlers.init()
            assert(recipe_reads() == 2, "reconciliation re-read immutable native recipe caps")
            assert(late.level == scenario.earned and not late.researched and not late.enabled)
            assert(sentinel.level == 72 and not sentinel.enabled)
            assert(early.researched and early.level == 3)
            -- A new control stage with a higher useful limit restores only
            -- MIR's owned disablement, retaining the already earned level.
            local state = storage
            -- A returning paid identity supplies its own current prototype.
            -- No restoration right can come from the name or enabled bit alone.
            early.prototype = proto(early_id, 1, 3, one_point)
            late.prototype = proto(late_id, 4, 4294967295, one_point)
            if scenario.lifted then recipe_caps = native_recipe_caps(scenario.lifted, scenario.lifted) end
            boot({player}, 0, nil, state, nil, 0, active, nil, {
              ["ips-effect-per-level-" .. family]=.5,
            }, recipe_caps, nil, material_history)
            handlers.configuration({})
            assert(late.enabled and late.level == scenario.earned and not sentinel.enabled)
          end
          assert(package.loaded["compatibility.bob_angel_materials"] == nil)
          assert(package.loaded["research.generator"] == nil)
        ''')

    def test_positive_material_cap_requires_current_authority(self):
        self.lua.execute(r"""
          local target = require("platform.target")
          target.id, target.factorio_version, target.cargo_research = "f200", "2.0", false
          local active = {
            base="2.0.77", angelsbioprocessing="2.0.3", angelsbioprocessinggraphics="2.0.0",
            angelspetrochem="2.0.3", angelspetrochemgraphics="2.0.1",
            angelsrefining="2.0.4", angelsrefininggraphics="2.0.0",
            angelssmelting="2.0.5", angelssmeltinggraphics="2.0.0",
            bobelectronics="2.1.1", boblibrary="2.1.0", bobores="2.1.2",
            bobplates="2.1.1", bobrevamp="2.1.1",
          }
          local family = "research_material_aluminium"
          local id = "recipe-prod-" .. family .. "-4"
          local first, second = "angels-plate-aluminium", "angels-plate-aluminium-2"
          -- A 0.5% request emits one native point per level. The positive
          -- 25% recipe caps admit 25 useful levels, so 26 is over the cap.
          local native_point = .009999999776482582
          for _, scenario in ipairs({
            {creator="other-mod", change=native_point},
            {creator="more-infinite-research", change=.03},
            {change=native_point},
            {creator="more-infinite-research", change=native_point, owned=true},
          }) do
            local paid, parked = technology(id, 26, true), technology(id, 26, false)
            local next_up, later = technology("unrelated-next", 1, true), technology("unrelated-later", 2, true)
            local prototype = {name=id, valid=true, enabled=true, hidden=false, level=4, max_level=4294967295,
              effects={
                {type="change-recipe-productivity",recipe=first,change=scenario.change},
                {type="change-recipe-productivity",recipe=second,change=native_point},
              }}
            paid.prototype, parked.prototype = prototype, prototype
            parked.saved_progress = .17
            local queue = {paid,next_up,paid,later}
            local player = force(1, {[id]=paid, [next_up.name]=next_up, [later.name]=later}, queue, paid, .42)
            local companion = force(2, {[id]=parked})
            local observations = 0
            local function start(ceiling, saved, creator)
              boot({player,companion}, 0, nil, saved, nil, 0, active, nil, {
                ["ips-effect-per-level-" .. family]=.5,
              }, {
                [first]={maximum_productivity=ceiling}, [second]={maximum_productivity=ceiling},
              }, nil, function(kind, name)
                if kind == "technology" and name == id then
                  observations = observations + 1
                  if creator then return {created=creator} end
                  error("native history unavailable")
                end
              end)
              return require("runtime.lifecycle")
            end

            local lifecycle = start(.25, nil, scenario.creator)
            lifecycle.on_init()
            assert(paid.level == 26 and not paid.researched and parked.level == 26)
            assert(not parked.enabled and parked.saved_progress == .17)
            if scenario.owned then
              assert(observations == 1, "the same immutable material was checked separately by force")
              assert(lifecycle.cap_limits(player)[id] == 25)
              local saved = storage
              assert(not paid.enabled and paid.saved_progress == .42)
              assert(saved.mir_caps.owned_disabled[1][id].disabled == true)
              assert(saved.mir_caps.owned_disabled[2][id].disabled == false)
              local remaining = player.research_queue
              assert(#remaining == 2 and remaining[1] == next_up and remaining[2] == later)
              assert(player.current_research == next_up and player.research_progress == 0)

              -- An unobserved creator cannot restore the flag, consume paid
              -- work, or erase an existing restoration right.
              lifecycle = start(.5, saved)
              lifecycle.on_configuration_changed({})
              assert(not paid.enabled and paid.saved_progress == .42 and player.research_queue == remaining)
              assert(saved.mir_caps.owned_disabled[1][id].disabled == true)
              assert(saved.mir_caps.owned_disabled[2][id].disabled == false)
              lifecycle = start(.5, saved, scenario.creator)
              lifecycle.on_configuration_changed({})
              assert(paid.enabled and paid.saved_progress == .42 and not saved.mir_caps)
              assert(player.research_queue == remaining and not parked.enabled and parked.saved_progress == .17)
            else
              assert(paid.enabled and player.current_research == paid and player.research_progress == .42,
                "unverified cap changed live paid research")
              assert(paid.saved_progress == 0 and player.research_queue == queue and not storage.mir_caps)
              assert(not paid.visible_when_disabled and not parked.visible_when_disabled)
              assert(lifecycle.cap_limits(player)[id] == nil)
            end
          end
        """)

    def test_uniform_material_maximum_admits_only_the_authored_endpoint(self):
        self.lua.execute(r"""
          local target = require("platform.target")
          target.id, target.factorio_version, target.cargo_research = "f200", "2.0", false
          local active = {
            base="2.0.77", angelsbioprocessing="2.0.3", angelsbioprocessinggraphics="2.0.0",
            angelspetrochem="2.0.3", angelspetrochemgraphics="2.0.1",
            angelsrefining="2.0.4", angelsrefininggraphics="2.0.0",
            angelssmelting="2.0.5", angelssmeltinggraphics="2.0.0",
            bobelectronics="2.1.1", boblibrary="2.1.0", bobores="2.1.2",
            bobplates="2.1.1", bobrevamp="2.1.1",
          }
          local family, recipe = "research_material_aluminium", "angels-plate-aluminium"
          local name = "recipe-prod-" .. family .. "-1"
          -- Only the authored input is synthetic. The real catalogue and
          -- lifecycle must agree without reading a live maximum for authority.
          package.loaded["research.bob_angel_materials"] = {{
            key=family, productivity_ceiling=3, routes={{recipe=recipe}},
            early={id=name, order="aluminium", max_level="infinite"},
          }}
          local native_infinite = 4294967295
          local native_two_percent = .019999999552965164
          local function setup()
            local paid, foreign = technology(name, 5, true), technology(name, 5, false)
            local next_up = technology("unrelated-next", 1, true)
            foreign.saved_progress = .17
            local player = force(1, {[name]=paid, [next_up.name]=next_up}, {paid,next_up}, paid, .42)
            local companion = force(2, {[name]=foreign})
            return paid, foreign, next_up, player, companion
          end
          local function start(paid, foreign, player, companion, ceiling, saved, maximum, creator, change)
            local proto = {name=name, enabled=true, valid=true, hidden=false,
              level=1, max_level=maximum,
              effects={{type="change-recipe-productivity", recipe=recipe, change=change}}}
            paid.prototype, foreign.prototype = proto, proto
            boot({player,companion}, 0, nil, saved, nil, 0, active, nil,
              {["ips-effect-per-level-" .. family]=2}, {[recipe]={maximum_productivity=ceiling}}, nil,
              function(kind, id)
                if kind == "technology" and id == name then return {created=creator} end
              end)
            return require("runtime.lifecycle")
          end
          local function hold(paid, foreign, next_up, player, companion)
            local lifecycle = start(paid, foreign, player, companion, 0, nil,
              native_infinite, "more-infinite-research", native_two_percent)
            assert(lifecycle.cap_limits(player)[name] == nil)
            lifecycle.on_init()
            local saved = storage
            assert(not paid.enabled and paid.level == 5 and not paid.researched and paid.saved_progress == .42)
            assert(saved.mir_caps.owned_disabled[1][name].disabled == true and not saved.mir_caps.owned_disabled[2])
            assert(not foreign.enabled and foreign.saved_progress == .17)
            assert(#player.research_queue == 1 and player.current_research == next_up and player.research_progress == 0)
            return saved, player.research_queue
          end

          local paid, foreign, next_up, player, companion = setup()
          local saved, queue = hold(paid, foreign, next_up, player, companion)
          local restored = start(paid, foreign, player, companion, 3, saved,
            native_infinite, "more-infinite-research", native_two_percent)
          assert(restored.cap_limits(player)[name] == 150)
          restored.on_configuration_changed({})
          assert(paid.enabled and paid.level == 5 and not paid.researched and paid.saved_progress == .42)
          assert(not foreign.enabled and foreign.saved_progress == .17 and not storage.mir_caps)
          assert(player.research_queue == queue and player.current_research == next_up and player.research_progress == 0)

          for _, edited in ipairs({
            {3, "more-infinite-research", native_two_percent},
            {42, "more-infinite-research", native_two_percent},
            {native_infinite, "other-mod", native_two_percent},
            {native_infinite, "more-infinite-research", .03},
          }) do
            local paid, foreign, next_up, player, companion = setup()
            local lifecycle = start(paid, foreign, player, companion, 0, nil, table.unpack(edited))
            lifecycle.on_init()
            assert(paid.enabled and player.current_research == paid and player.research_progress == .42)
            assert(paid.saved_progress == 0 and not storage.mir_caps)

            local saved, queue = hold(paid, foreign, next_up, player, companion)
            lifecycle = start(paid, foreign, player, companion, 3, saved, table.unpack(edited))
            assert(lifecycle.cap_limits(player)[name] == nil)
            lifecycle.on_configuration_changed({})
            assert(not paid.enabled and paid.level == 5 and paid.saved_progress == .42)
            assert(not foreign.enabled and foreign.saved_progress == .17 and not storage.mir_caps)
            assert(player.research_queue == queue and player.current_research == next_up and player.research_progress == 0)
          end
        """)

    def test_bob_angel_cap_lookup_requires_native_recipe_prototypes_only_for_that_profile(self):
        self.lua.execute('''
          local target = require("platform.target")
          target.id, target.factorio_version, target.cargo_research = "f200", "2.0", false
          local active = {
            base="2.0.77", angelsbioprocessing="2.0.3", angelsbioprocessinggraphics="2.0.0",
            angelspetrochem="2.0.3", angelspetrochemgraphics="2.0.1",
            angelsrefining="2.0.4", angelsrefininggraphics="2.0.0",
            angelssmelting="2.0.5", angelssmeltinggraphics="2.0.0",
            bobelectronics="2.1.1", boblibrary="2.1.0", bobores="2.1.2",
            bobplates="2.1.1", bobrevamp="2.1.1",
          }
          local family = "research_material_aluminium"
          local id = "recipe-prod-" .. family .. "-1"
          local material = technology(id, 1, true)
          local change = .019999999552965164
          material.prototype = {name=id, valid=true, enabled=true, hidden=false, level=1, max_level=3, effects={
            {type="change-recipe-productivity",recipe="angels-plate-aluminium",change=change},
            {type="change-recipe-productivity",recipe="angels-plate-aluminium-2",change=change},
          }}
          local material_force = force(1, {[id]=material})
          -- Handler registration happens while loading control and must not
          -- inspect a native collection that is available only in callbacks.
          boot({material_force}, 0, nil, nil, nil, 0, active, nil, {
            ["ips-effect-per-level-" .. family]=2,
          }, false)
          local lifecycle = require("runtime.lifecycle")
          assert(lifecycle.caps_active())
          prototypes = {get_history=function(kind, name)
            if kind == "technology" and name == id then return {created="more-infinite-research"} end
          end}
          local ok, message = pcall(function() return lifecycle.cap_limits(material_force) end)
          assert(not ok and string.find(message, "missing Factorio 2.0 recipe prototypes", 1, true))

          -- An ordinary finite profile still reconciles a cap without ever
          -- touching `prototypes`: only qualified BA rows need this runtime
          -- native capability.
          local gear = technology("recipe-prod-research_gears-1", 6, true)
          local ordinary_force = force(2, {[gear.name]=gear})
          boot({ordinary_force}, 5)
          local modern_native_facts = prototypes
          prototypes = setmetatable({}, {__index=function() error("ordinary profile read prototypes") end})
          local limits = require("runtime.lifecycle").cap_limits(ordinary_force)
          assert(limits[gear.name] == 5)
          prototypes = modern_native_facts
          handlers.init()
          assert(gear.enabled == false and gear.level == 6)
        ''')

    def test_unlimited_control_registers_no_cap_handlers_or_storage(self):
        self.lua.execute('''
          boot({}, 0)
          local api = remote.interfaces["more-infinite-research.api.v1"]
          assert(type(api) == "table" and type(api.get_version) == "function"
            and type(api.get_capabilities) == "function" and type(api.get_research) == "function")
          assert(type(handlers.init) == "function" and type(handlers.configuration) == "function"
            and type(handlers.load) == "function")
          -- F210 has native recipe-productivity credit ownership even with
          -- every cap unlimited. Its force/reset callbacks are distinct from
          -- the cap research callbacks, which remain absent.
          for id = 1, 3 do assert(type(handlers.events[id]) == "function") end
          for id = 4, 7 do assert(handlers.events[id] == nil) end
          assert(type(handlers.events[8]) == "function"
            and remote.removed == false and next(storage) == nil)
          handlers.init(); handlers.configuration()
          assert(storage.mir_caps == nil and storage.mir_worker_storage_route.schema == 2,
            "unlimited settings did not retain only explicit worker route metadata")
          local before = next(storage)
          handlers.load()
          assert(before == next(storage), "on_load initialized or changed storage")
          local fresh = force(40, {}, {}, nil, nil)
          game.forces[40] = fresh
          handlers.events[defines.events.on_force_created]({force = fresh})
          handlers.events[defines.events.on_force_reset]({force = fresh})
          handlers.events[defines.events.on_forces_merged]({source_index = 41, destination = fresh})
          assert(storage.mir_caps == nil, "unlimited force cleanup allocated cap storage")
        ''')

    def test_space_age_caps_have_independent_named_ownership(self):
        self.lua.execute('''
          local name = "recipe-prod-research_agricultural_growth_speed-1"
          local native = technology(name, 3, true)
          local f = force(33, {[name] = native}, {}, nil, nil)
          boot({[33] = f}, 0, "", nil, nil, 0, {['space-age'] = '2.1.23'}, 2)
          handlers.init()
          assert(not native.enabled and native.visible_when_disabled)
          assert(storage.mir_caps.owned_disabled[33][name].disabled == true)
          local saved = storage

          boot({[33] = f}, 0, "", saved, nil, 0, {['space-age'] = '2.1.23'}, 0)
          handlers.configuration()
          assert(native.enabled and not native.visible_when_disabled and storage.mir_caps == nil,
            "unlimited agricultural setting did not restore only its own cap transition")
        ''')

    def test_covered_weapon_rows_keep_paid_work_and_cap_ownership_through_readmission(self):
        self.lua.execute('''
          for _,baseline in ipairs({true,false})do
            local name="recipe-prod-research_rocket_shooting_speed-1"
            local paid=technology(name,4,baseline)
            paid.saved_progress=.27
            paid.prototype.effects={{type="gun-speed",ammo_category="rocket",modifier=.1}}
            local effects=paid.prototype.effects
            local foreign=technology("foreign-research",2,false)
            local queue={paid,foreign}
            local f=force(47,{[name]=paid,[foreign.name]=foreign},{},nil,0)
            paid.force,foreign.force=f,f
            boot({[47]=f},0,"",nil,nil,0,nil,nil,
              {["ips-max-level-research_rocket_shooting_speed"]=3})
            handlers.init()
            local saved=storage
            assert(not paid.enabled and saved.mir_caps.owned_disabled[47][name].disabled==baseline)
            -- A later data stage retains this exact paid vector but delegates
            -- future research to its admitted external owner. Native resets
            -- can re-enable the row before MIR's configuration callback.
            -- Supply the distinct fractions only for the no-queue-write route.
            paid.prototype.enabled,paid.enabled=false,true
            f._queue,f.current_research,f.research_progress=queue,paid,.42
            boot({[47]=f},0,"",saved,nil,0,nil,nil,
              {["ips-max-level-research_rocket_shooting_speed"]=0})
            handlers.configuration()
            assert(not paid.enabled and paid.level==4 and paid.saved_progress==.27
              and paid.prototype.effects==effects and effects[1].modifier==.1,
              "coverage changed paid levels/effects/partial work")
            assert(f.research_queue==queue and f.current_research==paid and f.research_progress==.42
              and not foreign.enabled and f.cancelled==0,"coverage rewrote existing or foreign queue")
            assert(storage.mir_caps.owned_disabled[47][name].disabled==baseline,
              "coverage promoted or discarded prior cap ownership")
            paid.prototype.enabled=true
            handlers.configuration()
            assert(paid.enabled==baseline and storage.mir_caps==nil,
              "readmission restored a foreign right or lost MIR's own right")
          end
        ''')

    def test_retired_mixed_gun_readmission_restores_only_lifecycle_owned_disablement(self):
        self.lua.execute('''
          for _,baseline in ipairs({true,false}) do
            local name="recipe-prod-research_electric_shooting_speed-1"
            local paid=technology(name,4,baseline);paid.saved_progress=.27
            paid.prototype.effects={};paid.prototype.enabled=false
            local f=force(48,{[name]=paid},{paid},paid,.42);paid.force=f
            boot({[48]=f},0,"",nil,nil,0,{["space-age"]="2.0.0"},nil,
              {["ips-max-level-research_electric_shooting_speed"]=0})
            handlers.init();local saved=storage
            assert(not paid.enabled)
            if baseline then assert(saved.mir_caps.owned_disabled[48][name].disabled)
            else assert(saved.mir_caps==nil) end
            boot({[48]=f},0,"",saved,nil,0,{["space-age"]="2.0.0"},nil,
              {["ips-max-level-research_electric_shooting_speed"]=0})
            handlers.configuration()
            assert(not paid.enabled)
            if baseline then assert(storage.mir_caps.owned_disabled[48][name].disabled)
            else assert(storage.mir_caps==nil) end
            paid.prototype.enabled=true
            paid.prototype.effects={{type="gun-speed",ammo_category="tesla",modifier=.1}}
            handlers.configuration()
            assert(paid.enabled==baseline and storage.mir_caps==nil,
              "readmission enabled="..tostring(paid.enabled).." baseline="..tostring(baseline).." ledger="..tostring(storage.mir_caps))
            assert(paid.level==4 and paid.saved_progress==.27 and f.current_research==paid
              and f.research_queue[1]==paid and f.research_progress==.42 and f.cancelled==0,
              "work: level="..tostring(paid.level).." saved="..tostring(paid.saved_progress)
                .." current="..tostring(f.current_research==paid).." queue="..tostring(f.research_queue[1]==paid)
                .." progress="..tostring(f.research_progress).." cancelled="..tostring(f.cancelled))
          end
        ''')

    def test_unlimited_disabled_prototype_survives_effects_reset_and_force_boundaries(self):
        self.lua.execute('''
          local name = "recipe-prod-research_gears-1"
          local disabled = technology(name, 2, false)
          disabled.prototype.enabled, disabled.saved_progress = false, .27
          local foreign = technology("foreign-research", 4, false)
          local queue = {foreign}
          local f = force(34, {[name] = disabled, [foreign.name] = foreign}, queue, foreign, .42)
          disabled.force, foreign.force = f, f
          boot({[34] = f}, 0, "", nil, nil, 0, nil, nil,
            {["ips-enable-research_gears"] = false})
          local lifecycle = require("runtime.lifecycle")
          assert(not lifecycle.caps_active(), "control unexpectedly enabled finite caps")
          handlers.init()
          assert(not disabled.enabled and storage.mir_caps == nil,
            "already-disabled prototype allocated restoration rights")
          for _, id in ipairs({8, 2, 1, 3}) do
            assert(type(handlers.events[id]) == "function", "missing native boundary " .. id)
            -- The native engine re-enabled a retained disabled prototype. MIR
            -- must enforce its prototype policy without finite-cap callbacks.
            disabled.enabled = true
            handlers.events[id]({force=f, destination=f, source_index=999})
            assert(disabled.enabled == false, "native boundary re-enabled disabled research: " .. id)
            assert(disabled.level == 2 and disabled.researched == false and disabled.saved_progress == .27
              and disabled.visible_when_disabled == false, "native boundary changed earned technology state")
            assert(f.research_queue == queue and f.current_research == foreign and f.research_progress == .42
              and foreign.enabled == false and f.cancelled == 0, "native boundary changed unrelated work")
            assert(storage.mir_caps.owned_disabled[34][name].disabled == true,
              "actual policy write was not retained")
          end
        ''')

    def test_retired_paid_research_uses_only_owned_enablement_and_bounds_the_queue(self):
        self.lua.execute('''
          local id="recipe-prod-research_electric_shooting_speed-1"
          local main,untouched,foreign=technology(id,2,true),technology("foreign",1,true),technology(id,2,false)
          main.prototype.enabled,foreign.prototype.enabled=false,false
          main.saved_progress,untouched.saved_progress=.244,.31
          local owner=force(1,{[id]=main,foreign=untouched},{untouched},untouched,.12)
          local other=force(2,{[id]=foreign})
          main.force,untouched.force,foreign.force=owner,owner,other
          boot({owner,other},0)
          handlers.init()
          assert(not main.enabled and not foreign.enabled)
          local lifecycle=require("runtime.lifecycle")
          local owed=true
          lifecycle.set_retired_work_observer(function(f,name) return owed and f==owner and name==id end)
          lifecycle.reconcile_retired_paid_work(owner,id,2)
          lifecycle.reconcile_retired_paid_work(other,id,2)
          assert(main.enabled and not foreign.enabled)
          assert(owner.current_research==untouched and owner.research_progress==.12 and main.saved_progress==.244)
          lifecycle.on_technology_effects_reset({force=owner})
          assert(main.enabled, "ordinary reconciliation disabled an admitted paid row")
          owner.research_queue={main,main,untouched}
          owner.current_research,owner.research_progress=main,.244
          lifecycle.reconcile_retired_paid_work(owner,id,2)
          assert(#owner.research_queue==2 and owner.research_queue[1]==main and owner.research_queue[2]==untouched)
          assert(owner.research_progress==.244 and untouched.saved_progress==.31)
          owed=false;main.level=3;owner.research_progress=0
          lifecycle.reconcile_retired_paid_work(owner,id,nil)
          assert(not main.enabled and not foreign.enabled and main.level==3)
          assert(#owner.research_queue==1 and owner.research_queue[1]==untouched and untouched.saved_progress==.31)
        ''')

    def test_authored_cap_read_faults_preserve_actual_restoration_rights(self):
        for target_id in ("f200", "f210"):
            for origin in ("finite-cap", "prototype-policy"):
                for boundary in ("named-research", "effects-reset"):
                    for fault in ("none", "lookup", "prototype", "enabled"):
                        with self.subTest(target=target_id, origin=origin, boundary=boundary, fault=fault):
                            self.setUp()
                            for key, value in {"target_id": target_id, "origin": origin,
                                               "boundary": boundary, "fault": fault}.items():
                                self.lua.globals()[key] = value
                            self.lua.execute(r'''
                              local target = require("platform.target")
                              target.id, target.factorio_version = target_id, target_id == "f200" and "2.0" or "2.1"
                              local name = "recipe-prod-research_gears-1"
                              local owner, queued = technology(name, 3), technology("unrelated-queue", 1)
                              local foreign = technology("foreign-disabled", 2, false)
                              owner.saved_progress = .27
                              if origin == "prototype-policy" then owner.prototype.enabled = false end
                              local f = force(74, {[name]=owner,[queued.name]=queued,[foreign.name]=foreign}, {queued}, queued, .42)
                              owner.force, queued.force, f.worker_robots_storage_bonus = f, f, .17
                              -- A different finite family keeps normal research
                              -- callbacks active when this family is unlimited.
                              boot({[74]=f}, origin == "finite-cap" and 2 or 0, "", nil, nil, 0, nil, nil,
                                {["ips-max-level-research_copper"]=2})
                              handlers.init()
                              local state, right = storage.mir_caps, storage.mir_caps.owned_disabled[74][name]
                              assert(right and right.disabled and not owner.enabled,
                                "fixture did not establish an actual MIR disablement")
                              local visible = right.visible_when_disabled
                              local prototype, expected_phase = owner.prototype
                              if fault == "lookup" then
                                f.technologies[name] = nil
                                setmetatable(f.technologies, {__index=function(_, key)
                                  if key == name then error("authored lookup sentinel") end
                                end})
                                expected_phase = "technology lookup"
                              elseif fault == "prototype" then
                                owner.prototype = nil
                                setmetatable(owner, {__index=function(_, key)
                                  if key == "prototype" then error("authored prototype sentinel") end
                                end})
                                expected_phase = "prototype lookup"
                              elseif fault == "enabled" then
                                prototype.enabled = nil
                                setmetatable(prototype, {__index=function(_, key)
                                  if key == "enabled" then error("authored enabled sentinel") end
                                end})
                                expected_phase = "prototype enabled"
                              end
                              local callback, event
                              if boundary == "named-research" then
                                callback, event = handlers.events[defines.events.on_research_reversed], {research=owner}
                              else
                                callback, event = handlers.events[defines.events.on_technology_effects_reset], {force=f}
                              end
                              assert(type(callback) == "function", "ordinary callback is unavailable")
                              local ok, message = pcall(callback, event)
                              local retained = storage.mir_caps == state and state.owned_disabled[74]
                                and state.owned_disabled[74][name] == right
                              if fault == "none" then
                                assert(ok and retained, "healthy observation lost its actual cap right")
                              else
                                assert(not ok and retained, "authored read fault: callback_succeeded=" .. tostring(ok)
                                  .. "; right_retained=" .. tostring(retained))
                                message = tostring(message)
                                assert(message:find(name,1,true) and message:find(expected_phase,1,true)
                                  and message:find("authored " .. fault .. " sentinel",1,true),
                                  "read diagnostic omitted technology, phase or original cause")
                              end
                              assert(right.disabled and right.visible_when_disabled == visible
                                and owner.level == 3 and owner.saved_progress == .27 and not owner.enabled
                                and f.current_research == queued and f.research_progress == .42
                                and #f.research_queue == 1 and f.research_queue[1] == queued
                                and f.cancelled == 0 and f.worker_robots_storage_bonus == .17 and not foreign.enabled,
                                "native read boundary changed ownership or unrelated work")
                              if fault == "lookup" then setmetatable(f.technologies,nil); f.technologies[name] = owner
                              elseif fault == "prototype" then setmetatable(owner,nil); owner.prototype = prototype
                              elseif fault == "enabled" then setmetatable(prototype,nil) end
                              prototype.enabled, owner.level = true, 2
                              -- Host catch/retry only: after the readable
                              -- below-cap frame returns, the normal event must
                              -- still release the existing positive right.
                              handlers.events[defines.events.on_research_reversed]({research=owner})
                              assert(owner.enabled and storage.mir_caps == nil and not foreign.enabled
                                and f.current_research == queued and f.research_progress == .42
                                and owner.saved_progress == .27 and f.worker_robots_storage_bonus == .17,
                                "recovered observation did not restore the retained MIR-owned flag")
                            ''')

    def test_authored_cap_absent_technology_or_prototype_remains_an_ordinary_nonmatch(self):
        for missing in ("technology", "prototype", "enabled"):
            with self.subTest(missing=missing):
                self.setUp()
                self.lua.globals().missing = missing
                self.lua.execute(r'''
                  local name = "recipe-prod-research_gears-1"
                  local owner = technology(name, 3, false)
                  local f = force(75, {[name]=owner})
                  if missing == "technology" then f.technologies[name] = nil
                  elseif missing == "prototype" then owner.prototype = nil
                  else owner.prototype.enabled = nil end
                  boot({[75]=f}, 2)
                  handlers.init()
                  assert(not owner.enabled and storage.mir_caps == nil,
                    "legitimate missing authored observation was treated as an owned policy")
                ''')

    def test_policy_disabled_generated_prototype_reconciles_only_proven_mir_disablement(self):
        self.lua.execute('''
          local name = "recipe-prod-research_gears-1"
          -- An unlimited save still records the first real enabled-to-disabled
          -- transition for a retained data-policy prototype.
          local policy_disabled = technology(name, 2, true)
          policy_disabled.prototype.enabled = false
          local f = force(34, {[name] = policy_disabled}, {}, nil, nil)
          boot({[34] = f}, 0)
          handlers.init()
          assert(not policy_disabled.enabled and storage.mir_caps.owned_disabled[34][name].disabled,
            "disabled prototype was not reconciled on an unlimited save")
          policy_disabled.prototype.enabled = true
          handlers.configuration()
          assert(policy_disabled.enabled and storage.mir_caps == nil,
            "admitted unlimited prototype did not restore only MIR's write")

          -- A foreign pre-disablement never gains an enablement right, even
          -- while its matching authored prototype is disabled.
          local foreign_disabled = technology(name, 2, false)
          foreign_disabled.prototype.enabled = false
          local foreign_force = force(35, {[name] = foreign_disabled}, {}, nil, nil)
          boot({[35] = foreign_force}, 0)
          handlers.init()
          assert(storage.mir_caps == nil and not foreign_disabled.enabled)
          foreign_disabled.prototype.enabled = true
          handlers.configuration()
          assert(storage.mir_caps == nil and not foreign_disabled.enabled,
            "prototype admission re-enabled foreign disablement")

          -- A foreign finite-cap baseline cannot gain restoration rights from
          -- the separate authored-prototype policy after a native re-enable.
          local cap_foreign = technology(name, 3, false)
          local cap_foreign_force = force(37, {[name] = cap_foreign}, {}, nil, nil)
          boot({[37] = cap_foreign_force}, 2)
          handlers.init()
          local foreign_saved = storage
          assert(foreign_saved.mir_caps.owned_disabled[37][name].disabled == false)
          cap_foreign.prototype.enabled, cap_foreign.enabled = false, true
          boot({[37] = cap_foreign_force}, 2, "", foreign_saved)
          handlers.configuration()
          assert(not cap_foreign.enabled and storage.mir_caps.owned_disabled[37][name].disabled == false)
          foreign_saved = storage
          cap_foreign.prototype.enabled = true
          boot({[37] = cap_foreign_force}, 0, "", foreign_saved)
          handlers.configuration()
          assert(not cap_foreign.enabled and storage.mir_caps == nil,
            "authored policy promoted a foreign cap baseline into restoration rights")

          -- A finite cap right remains owned while the prototype is disabled;
          -- once it is admitted at a non-over-cap level, normal cap recovery
          -- restores that same recorded right.
          local cap_owned = technology(name, 3, true)
          local capped_force = force(36, {[name] = cap_owned}, {}, nil, nil)
          boot({[36] = capped_force}, 2)
          handlers.init()
          assert(not cap_owned.enabled and storage.mir_caps.owned_disabled[36][name].disabled)
          cap_owned.prototype.enabled = false
          handlers.configuration()
          assert(not cap_owned.enabled and storage.mir_caps.owned_disabled[36][name].disabled,
            "disabled prototype discarded a positive cap's owned right")
          cap_owned.force = capped_force
          handlers.events[defines.events.on_research_reversed]({research = cap_owned})
          assert(not cap_owned.enabled and storage.mir_caps.owned_disabled[36][name].disabled,
            "named research reconciliation discarded disabled-prototype ownership")
          cap_owned.level, cap_owned.prototype.enabled = 2, true
          handlers.configuration()
          assert(cap_owned.enabled and storage.mir_caps == nil,
            "admitted below-cap research did not restore the retained cap right")

          -- No force-enabled disabled prototype means no new durable state.
          local normal = technology(name, 1, true)
          local normal_force = force(37, {[name] = normal}, {}, nil, nil)
          boot({[37] = normal_force}, 0)
          handlers.init(); handlers.configuration()
          assert(storage.mir_caps == nil and normal.enabled,
            "ordinary unlimited technology allocated prototype-disablement state")
        ''')

    def test_competing_retirement_preserves_paid_work_and_restores_only_its_flags(self):
        self.lua.execute(r'''
          local target=require("platform.target")
          target.id, target.factorio_version = "f200", "2.0"
          local name = "recipe-prod-research_gears-1"
          local active, parked, idle, foreign = technology(name, 2, true), technology(name, 2, true),
            technology(name, 1, true), technology(name, 1, false)
          local other = technology("unrelated", 1, true)
          local f = force(51, {[name]=active,[other.name]=other}, {active,other}, active, .27)
          local p = force(52, {[name]=parked})
          local a = force(53, {[name]=idle})
          local b = force(54, {[name]=foreign})
          local forces = {[51]=f,[52]=p,[53]=a,[54]=b}
          active.force, parked.force, parked.saved_progress = f, p, .42
          local selection={base="2.0.77",ExpandedProductivityResearch="1.3.8"}
          local transport=require("research.native_adoption")
          local prototype=transport.prototype()
          local patch=transport.plan({["mod-data"]={[prototype.name]=prototype}},
            {}, nil, nil, nil, nil, nil, {[name]=true})
          transport.apply(patch)
          boot(forces,0,"",nil,nil,nil,selection,nil,nil,nil,{[prototype.name]=prototype})
          handlers.init()
          assert(active.enabled and f.current_research==active and f.research_progress==.27 and #f.research_queue==2)
          assert(parked.enabled and parked.saved_progress==.42 and not idle.enabled and not foreign.enabled)
          local owned=storage.mir_caps.owned_disabled
          assert(owned[53][name].disabled and not owned[51] and not owned[52] and not owned[54])

          f._queue, f.current_research, f.research_progress = {other}, other, 0
          handlers.events[defines.events.on_research_finished]({research=active})
          assert(not active.enabled and owned[51][name].disabled and f.research_queue[1]==other)
          handlers.events[defines.events.on_research_cancelled]({force=p,research={[name]=1}})
          assert(parked.enabled and parked.saved_progress==.42 and not owned[52])
          parked.saved_progress = 0
          handlers.events[defines.events.on_research_cancelled]({force=p,research={[name]=1}})
          assert(not parked.enabled and owned[52][name].disabled)

          local saved=storage
          boot(forces,0,"",saved,nil,nil,{base="2.0.77"})
          handlers.configuration()
          assert(active.enabled and parked.enabled and idle.enabled and not foreign.enabled)
          assert(storage.mir_caps==nil and f.research_queue[1]==other)
        ''')

    def test_inactive_caps_discard_restoration_rights_at_force_boundaries(self):
        for boundary in ("created", "reset", "merged"):
            with self.subTest(boundary=boundary):
                self.lua.globals().boundary = boundary
                self.lua.execute('''
                  local name = "recipe-prod-research_gears-1"
                  local original = technology(name, 2, true)
                  original.prototype.enabled = false
                  local old_force = force(34, {[name] = original}, {}, nil, nil)
                  boot({[34] = old_force}, 0)
                  handlers.init()
                  assert(not require("runtime.lifecycle").caps_active())
                  assert(storage.mir_caps.owned_disabled[34][name].disabled,
                    "fixture did not retain an actual prototype-disablement write")

                  -- A new/reset force's foreign disablement does not inherit
                  -- the old force's restoration right at the same index.
                  local foreign = technology(name, 2, false)
                  foreign.prototype.enabled = false
                  local current = technology("unrelated", 1, true)
                  local replacement = force(34, {[name] = foreign}, {current}, current, .75)
                  if boundary == "merged" then
                    -- The engine retains the destination force's research.
                    local destination = force(35, {}, {}, nil, nil)
                    old_force.valid = false
                    game.forces = {[35] = destination}
                    handlers.events[defines.events.on_forces_merged](
                      {source_index = 34, destination = destination})
                    -- Model later index reuse without a second callback that
                    -- could hide a missing merged-source cleanup.
                    game.forces[34] = replacement
                  else
                    game.forces[34] = replacement
                    local id = boundary == "created" and defines.events.on_force_created
                      or defines.events.on_force_reset
                    handlers.events[id]({force = replacement})
                  end
                  foreign.prototype.enabled = true
                  handlers.configuration()
                  assert(not foreign.enabled,
                    boundary .. " transferred old ownership to foreign disablement")
                  assert(storage.mir_caps == nil, boundary .. " retained stale ownership")
                  assert(replacement.current_research == current
                    and replacement.research_progress == .75
                    and #replacement.research_queue == 1
                    and replacement.research_queue[1] == current,
                    boundary .. " changed unrelated research progress")
                ''')

    def test_full_base_limits_are_precomputed_and_research_callbacks_touch_only_the_named_family(self):
        self.lua.execute('''
          local belt_name, brake_name = "recipe-prod-research_belts-1", "braking-force-8"
          local belts, braking = technology(belt_name, 5, true), technology(brake_name, 8, true)
          local raw, reads = {[belt_name] = belts, [brake_name] = braking}, {}
          local technologies = setmetatable({}, {__index = function(_, name)
            reads[name] = (reads[name] or 0) + 1
            return raw[name]
          end})
          local f = force(43, technologies, {}, nil, nil)
          belts.force, braking.force = f, f
          boot({[43] = f}, 0, "", nil, nil, 0, nil, nil, {
            ["ips-max-level-research_belts"] = 4,
            ["mir-max-level-braking-force"] = 7
          })
          assert(require("runtime.lifecycle").caps_active())
          handlers.init()
          assert(not belts.enabled and belts.visible_when_disabled)
          assert(not braking.enabled and braking.visible_when_disabled)
          local limits = require("runtime.lifecycle").cap_limits(f)
          assert(limits[belt_name] == 4 and limits[brake_name] == 7)
          reads = {}
          belts.level = 4
          handlers.events[defines.events.on_research_reversed]({research = belts})
          assert(belts.enabled and not belts.visible_when_disabled,
            "named family reversal did not restore its owned disablement")
          assert(not braking.enabled and braking.visible_when_disabled,
            "named family callback changed another family")
          assert((reads[brake_name] or 0) == 0,
            "research callback looked up an unrelated authored family")
        ''')

    def test_space_age_native_owner_needs_the_exact_authored_effect_contract(self):
        self.lua.execute('''
          local name = "low-density-structure-productivity"
          local function native_owner(effects)
            local value = technology(name, 3, true)
            value.prototype = {max_level = 4294967295, effects = effects}
            return value
          end
          local exact = native_owner({
            {type = "change-recipe-productivity", recipe = "low-density-structure", change = .1},
            {type = "change-recipe-productivity", recipe = "casting-low-density-structure", change = .1}
          })
          local f = force(44, {[name] = exact}, {}, nil, nil)
          exact.force = f
          boot({[44] = f}, 0, "", nil, nil, 0, {['space-age'] = '2.1.23'}, nil,
            {["ips-max-level-research_low_density_structure"] = 2})
          assert(require("runtime.lifecycle").caps_active())
          handlers.init()
          assert(not exact.enabled and exact.visible_when_disabled)
          assert(storage.mir_caps.owned_disabled[44][name].disabled == true)

          local malformed = native_owner({
            {type = "change-recipe-productivity", recipe = "low-density-structure", change = .1},
            {type = "change-recipe-productivity", recipe = "casting-low-density-structure", change = .2}
          })
          local malformed_force = force(45, {[name] = malformed}, {}, nil, nil)
          malformed.force = malformed_force
          boot({[45] = malformed_force}, 0, "", nil, nil, 0, {['space-age'] = '2.1.23'}, nil,
            {["ips-max-level-research_low_density_structure"] = 2})
          handlers.init()
          assert(malformed.enabled and not malformed.visible_when_disabled and storage.mir_caps == nil,
            "a malformed native owner gained cap ownership")
        ''')

    def test_native_cap_fault_retains_proven_right_until_ordinary_below_cap_restoration(self):
        # Host-only actual cap/lifecycle wiring. Both failures must abort before
        # the event path can interpret a read error as an absent native owner.
        # This is neither a Factorio cold load nor historical paid-work proof.
        self.lua.execute(r'''
          for _, fault in ipairs({"lookup", "prototype"}) do
            local name = "low-density-structure-productivity"
            local owner = technology(name, 3, true)
            owner.prototype = {max_level = 4294967295, effects = {
              {type = "change-recipe-productivity", recipe = "low-density-structure", change = .1},
              {type = "change-recipe-productivity", recipe = "casting-low-density-structure", change = .1}
            }}
            local queued = technology("unrelated-native-cap-queue", 1, true)
            local force_row = force(59, {[name] = owner, [queued.name] = queued}, {queued}, queued, .42)
            owner.force, queued.force = force_row, force_row
            force_row.worker_robots_storage_bonus = .17
            boot({[59] = force_row}, 0, "", nil, nil, 0,
              {["space-age"] = "2.1.23"}, nil,
              {["ips-max-level-research_low_density_structure"] = 2})
            handlers.init()
            local right = storage.mir_caps.owned_disabled[59][name]
            assert(right and right.disabled == true and not owner.enabled,
              "fixture did not record MIR's actual native cap-disablement right")
            local lifecycle = require("runtime.lifecycle")

            if fault == "lookup" then
              force_row.technologies[name] = nil
              setmetatable(force_row.technologies, {__index = function(_, key)
                if key == name then error("native cap lookup sentinel") end
                return nil
              end})
            else
              owner.prototype.max_level = nil
              setmetatable(owner.prototype, {__index = function(_, key)
                if key == "max_level" then error("native cap prototype sentinel") end
                return nil
              end})
            end
            local ok, message = pcall(lifecycle.on_research_finished, {research = owner})
            assert(not ok, "native owner read fault was treated as legitimate absence")
            local prefix = fault == "lookup" and "MIR native cap owner lookup failed for "
              or "MIR native cap owner admission failed for "
            assert(tostring(message):find(prefix .. name, 1, true)
              and tostring(message):find("native cap " .. fault, 1, true),
              "rejection discarded the native read phase, owner, or original cause")
            assert(storage.mir_caps.owned_disabled[59][name] == right and right.disabled == true
              and not owner.enabled and owner.level == 3,
              "unexpected native read lost a previously proved restoration right")
            assert(force_row.current_research == queued and force_row.research_progress == .42
              and #force_row.research_queue == 1 and force_row.research_queue[1] == queued
              and force_row.worker_robots_storage_bonus == .17,
              "failed admission rewrote unrelated queue, paid partial or bonus")

            if fault == "lookup" then
              setmetatable(force_row.technologies, nil)
              force_row.technologies[name] = owner
            else
              setmetatable(owner.prototype, nil)
              owner.prototype.max_level = 4294967295
            end
            owner.level = 2
            lifecycle.on_research_reversed({research = owner})
            assert(owner.enabled and not owner.visible_when_disabled,
              "valid below-cap event did not restore previously owned enablement")
            assert(force_row.current_research == queued and force_row.research_progress == .42
              and #force_row.research_queue == 1 and force_row.research_queue[1] == queued
              and force_row.worker_robots_storage_bonus == .17,
              "recovery changed unrelated current research, queue, partial work or bonus")
          end
        ''')

    def test_space_age_native_owner_effect_permutation_retains_only_proven_cap_rights(self):
        self.lua.execute('''
          local name = "low-density-structure-productivity"
          local first = {type = "change-recipe-productivity", recipe = "low-density-structure", change = .1}
          local second = {type = "change-recipe-productivity", recipe = "casting-low-density-structure", change = .1}
          local function native_owner(enabled, effects)
            local value = technology(name, 3, enabled)
            value.prototype = {max_level = 4294967295, effects = effects or {first, second}}
            return value
          end
          local function assert_queue(f, queued, progress, label)
            assert(f.research_queue[1] == queued and f.research_queue[2] == nil
              and f.current_research == queued and f.research_progress == progress, label)
          end

          -- A finite cap first records MIR's actual enabled-to-disabled write.
          -- Reordering two otherwise equal native productivity effects must not
          -- discard that right or disturb an unrelated valid queue/progress.
          local queued = technology("unrelated-owned-queue", 1, true)
          local owned = native_owner(true)
          local owned_force = force(47, {[name] = owned, [queued.name] = queued}, {queued}, queued, .42)
          owned.force, queued.force = owned_force, owned_force
          boot({[47] = owned_force}, 0, "", nil, nil, 0, {['space-age'] = '2.1.23'}, nil,
            {["ips-max-level-research_low_density_structure"] = 2})
          handlers.init()
          assert(not owned.enabled and owned.visible_when_disabled
            and storage.mir_caps.owned_disabled[47][name].disabled == true)
          assert_queue(owned_force, queued, .42, "initial native cap changed unrelated queue/progress")

          local saved = storage
          owned.prototype.effects = {second, first}
          boot({[47] = owned_force}, 0, "", saved, nil, 0, {['space-age'] = '2.1.23'}, nil,
            {["ips-max-level-research_low_density_structure"] = 2})
          handlers.configuration()
          assert(not owned.enabled and owned.visible_when_disabled and storage.mir_caps
            and storage.mir_caps.owned_disabled[47][name].disabled == true,
            "effect permutation discarded an owned native cap right")
          assert_queue(owned_force, queued, .42, "permuted native owner changed unrelated queue/progress")

          saved = storage
          boot({[47] = owned_force}, 0, "", saved, nil, 0, {['space-age'] = '2.1.23'})
          handlers.configuration()
          assert(owned.enabled and not owned.visible_when_disabled and storage.mir_caps == nil,
            "relaxed native cap did not restore the proven right after effect permutation")
          assert_queue(owned_force, queued, .42, "native cap relaxation changed unrelated queue/progress")

          -- The same permutation must not turn a foreign pre-disablement into
          -- a MIR enablement right. Its separately recorded visibility write is
          -- restored on relaxation, while enabled remains false.
          local foreign_queue = technology("unrelated-foreign-queue", 1, true)
          local foreign = native_owner(false)
          local foreign_force = force(48, {[name] = foreign, [foreign_queue.name] = foreign_queue},
            {foreign_queue}, foreign_queue, .27)
          foreign.force, foreign_queue.force = foreign_force, foreign_force
          boot({[48] = foreign_force}, 0, "", nil, nil, 0, {['space-age'] = '2.1.23'}, nil,
            {["ips-max-level-research_low_density_structure"] = 2})
          handlers.init()
          assert(not foreign.enabled and foreign.visible_when_disabled
            and storage.mir_caps.owned_disabled[48][name].disabled == false)
          assert_queue(foreign_force, foreign_queue, .27, "initial foreign cap changed queue/progress")

          saved = storage
          foreign.prototype.effects = {second, first}
          foreign.enabled = true -- Native reconfiguration exposes the row again.
          boot({[48] = foreign_force}, 0, "", saved, nil, 0, {['space-age'] = '2.1.23'}, nil,
            {["ips-max-level-research_low_density_structure"] = 2})
          handlers.configuration()
          assert(not foreign.enabled and foreign.visible_when_disabled and storage.mir_caps
            and storage.mir_caps.owned_disabled[48][name].disabled == false,
            "effect permutation changed foreign native disablement ownership")
          assert_queue(foreign_force, foreign_queue, .27, "permuted foreign owner changed queue/progress")

          saved = storage
          boot({[48] = foreign_force}, 0, "", saved, nil, 0, {['space-age'] = '2.1.23'})
          handlers.configuration()
          assert(not foreign.enabled and not foreign.visible_when_disabled and storage.mir_caps == nil,
            "relaxed native cap re-enabled foreign disablement after effect permutation")
          assert_queue(foreign_force, foreign_queue, .27, "foreign cap relaxation changed queue/progress")

          -- Equality is recipe/type/change/count based, not permissive: a
          -- duplicate replacement still cannot acquire native cap ownership.
          local duplicate = native_owner(true, {first, first})
          local duplicate_force = force(49, {[name] = duplicate}, {}, nil, nil)
          duplicate.force = duplicate_force
          boot({[49] = duplicate_force}, 0, "", nil, nil, 0, {['space-age'] = '2.1.23'}, nil,
            {["ips-max-level-research_low_density_structure"] = 2})
          handlers.init()
          assert(duplicate.enabled and not duplicate.visible_when_disabled and storage.mir_caps == nil,
            "duplicate native productivity recipe gained cap ownership")
        ''')

    def test_foreign_interface_collision_fails_without_removing_it(self):
        self.lua.execute('''
          storage = {}; settings = {startup = startup_values(0, "")}
          helpers = {}; game = {forces = {}}
          script = {on_init = function() end, on_configuration_changed = function() end,
            on_load = function() end, on_event = function() end}
          defines = {events = {}}
          local foreign = {}
          remote = {interfaces = {["more-infinite-research.api.v1"] = foreign}, removed = false}
          remote.add_interface = function() error("unexpected replacement") end
          remote.remove_interface = function() remote.removed = true end
          package.loaded["control"] = nil
          package.loaded["runtime.bootstrap"] = nil
          package.loaded["runtime.library"] = nil
          package.loaded["runtime.lifecycle"] = nil
          local ok, message = pcall(require, "control")
          assert(not ok and tostring(message):find("MIR API interface collision", 1, true))
          assert(remote.interfaces["more-infinite-research.api.v1"] == foreign and not remote.removed)
        ''')

    def test_native_owner_custom_effect_tuning_keeps_caps_bound_to_current_values(self):
        self.lua.execute('''
          local name="low-density-structure-productivity"
          local function candidate(change)
            local owner=technology(name,3,true)
            owner.prototype={max_level=4294967295,effects={
              {type="change-recipe-productivity",recipe="low-density-structure",change=change},
              {type="change-recipe-productivity",recipe="casting-low-density-structure",change=change}}}
            local value=force(46,{[name]=owner},{},nil,nil)
            owner.force=value
            return value,owner
          end
          local current,owner=candidate(.2)
          boot({[46]=current},0,"",nil,nil,0,{["space-age"]="2.1.23"},nil,
            {["ips-max-level-research_low_density_structure"]=2,
              ["ips-effect-per-level-research_low_density_structure"]=20})
          handlers.init()
          assert(not owner.enabled and storage.mir_caps.owned_disabled[46][name].disabled)
          owner.level=2
          handlers.events[7]({research=owner})
          assert(owner.enabled and not owner.visible_when_disabled)

          local foreign,unexpected=candidate(.1)
          boot({[46]=foreign},0,"",nil,nil,0,{["space-age"]="2.1.23"},nil,
            {["ips-max-level-research_low_density_structure"]=2,
              ["ips-effect-per-level-research_low_density_structure"]=20})
          handlers.init()
          assert(unexpected.enabled and storage.mir_caps == nil,
            "a stale default effect inherited configured owner cap rights")
        ''')

    def test_profile_cap_is_resolved_once_and_preserves_valid_current_progress(self):
        self.lua.execute('''
          local name = "recipe-prod-research_gears-1"
          local first = technology(name, 10, true)
          local second = technology(name, 11, true)
          local worker_probes = 0
          local f1_technologies = setmetatable({[name] = first}, {
            __index = function(value, key)
              if type(key) == "string" and key:find("worker-robots-speed", 1, true) then
                worker_probes = worker_probes + 1
                error("uncapped worker tail was probed")
              end
              return rawget(value, key)
            end
          })
          local f1 = force(1, f1_technologies, {first, first}, first, .42)
          local f2 = force(2, {[name] = second}, {}, nil, nil)
          first.force = f1
          boot({[1] = f1, [2] = f2}, 0, "{")
          assert(decoded_profiles == 1, "profile was not resolved during control parsing")
          handlers.init()
          handlers.events[defines.events.on_research_started]({research = first})
          handlers.events[defines.events.on_research_started]({research = first})
          assert(decoded_profiles == 1, "profile was decoded during a repeated research event")
          assert(worker_probes == 0, "uncapped worker tail was probed by gear events")
          assert(#f1.research_queue == 1 and f1.current_research == first and f1.research_progress == .42)
          assert(not second.enabled and second.visible_when_disabled and second.level == 11)
          assert(storage.mir_caps.schema == 1 and storage.mir_caps.owned_disabled[2][name].disabled)
          local saved_storage = storage
          local retained_handlers = handlers
          boot({[1] = f1, [2] = f2}, 0, "", saved_storage, retained_handlers)
          for id = 4, 7 do
            assert(handlers.events[id] == nil, "unlimited parse retained cap handler " .. id)
          end
          for id = 1, 3 do
            assert(type(handlers.events[id]) == "function",
              "native-credit force callback was removed by an unlimited cap profile")
          end
          assert(type(handlers.events[8]) == "function",
            "native-credit reset callback was removed by an unlimited cap profile")
          handlers.configuration()
          assert(second.enabled and not second.visible_when_disabled and storage.mir_caps == nil)
          handlers.configuration()
          assert(storage.mir_caps == nil, "unlimited callbacks allocated cap storage")
        ''')

    def test_unlimited_finished_gear_preserves_native_queue_and_progress_with_active_worker_cap(self):
        self.lua.execute('''
          -- This synthetic carry-over shape protects the runtime's read-only
          -- boundary; it does not claim an engine cause for it.
          local target = require("platform.target")
          target.id, target.factorio_version, target.cargo_research = "f200", "2.0", false
          target.minimum_base, target.distribution_version = "2.0.77", "5.0.20000"
          target.recipe_probability, target.receiver_limits = "probability", false
          local name = "recipe-prod-research_gears-1"
          local gear = technology(name, 2, true)
          local worker_probes = 0
          local technologies = setmetatable({[name] = gear}, {
            __index = function(value, key)
              if type(key) == "string" and key:find("worker-robots-speed", 1, true) then
                worker_probes = worker_probes + 1
              end
              return rawget(value, key)
            end
          })
          local queue, progress = {gear, gear}, .9988888888888875
          local state = {research_queue = queue, current_research = gear, research_progress = progress}
          local native = {valid = true, index = 41, technologies = technologies, cancelled = 0}
          native.cancel_current_research = function() native.cancelled = native.cancelled + 1 end
          local writes, guard_writes = {}, false
          local protected = setmetatable({}, {
            __index = function(_, key)
              if key == "research_queue" or key == "current_research" or key == "research_progress" then
                return state[key]
              end
              return native[key]
            end,
            __newindex = function(_, key, replacement)
              if key == "research_queue" or key == "current_research" or key == "research_progress" then
                if guard_writes then
                  writes[#writes + 1] = key
                  error("unlimited finished gear assigned native " .. key)
                end
                state[key] = replacement
                if key == "research_queue" then
                  local retained = false
                  for _, item in ipairs(replacement) do
                    if item == state.current_research then retained = true; break end
                  end
                  if not retained then
                    state.current_research = replacement[1]
                    state.research_progress = replacement[1] and 0 or nil
                  end
                end
                return
              end
              native[key] = replacement
            end
          })
          gear.force = protected
          -- Gear remains unlimited; only the unrelated finite worker setting
          -- makes lifecycle callbacks active for this F200 control instance.
          boot({[41] = protected}, 0, "", nil, nil, 2, {base = "2.0.77"})
          local lifecycle = require("runtime.lifecycle")
          assert(lifecycle.caps_active(), "finite worker cap did not activate lifecycle")
          handlers.init()
          local native_queue = protected.research_queue
          local native_current, native_progress = protected.current_research, protected.research_progress
          worker_probes = 0
          local finished = handlers.events[defines.events.on_research_finished]
          assert(type(finished) == "function", "active lifecycle did not bind research-finished")
          guard_writes = true
          finished({research = gear, by_script = false})
          assert(#writes == 0, "unlimited completed gear rewrote native research state")
          assert(worker_probes == 0, "unlimited gear completion probed unrelated worker tails")
          assert(protected.research_queue == native_queue and #native_queue == 2
              and native_queue[1] == gear and native_queue[2] == gear,
            "unlimited native queue identity or entries changed")
          assert(protected.current_research == native_current and protected.research_progress == native_progress,
            "unlimited current research or fractional progress changed")
          assert(gear.enabled and not gear.visible_when_disabled and gear.level == 2 and not gear.researched,
            "unlimited gear visibility or native completion state changed")
          assert(native.cancelled == 0, "unlimited completion used native cancellation")
        ''')

    def test_research_events_remove_queued_current_and_reject_unresolved_current(self):
        self.lua.execute('''
          local name = "recipe-prod-research_gears-1"
          local gear = technology(name, 11, true)
          local unrelated_first = technology("unrelated-first", 1, true)
          local unrelated_second = technology("unrelated-second", 1, true)
          local f = force(4, {[name] = gear},
            {gear, unrelated_first, unrelated_second}, gear, .65)
          gear.force = f
          unrelated_first.force = f
          unrelated_second.force = f
          boot({[4] = f}, 10)
          handlers.events[defines.events.on_research_started]({research = gear})
          assert(f.cancelled == 0, "lifecycle used cancellation for a queued current research")
          assert(#f.research_queue == 2 and f.research_queue[1] == unrelated_first
            and f.research_queue[2] == unrelated_second, "unrelated queue order changed")
          assert(f.current_research == unrelated_first and f.research_progress == 0,
            "removed current research transferred progress")
          assert(gear.saved_progress == .65)
          assert(not gear.enabled and gear.level == 11 and gear.researched == false)

          local unresolved = technology(name, 11, true)
          local unresolved_other = technology("unrelated-unresolved", 1, true)
          local f_unresolved = force(5, {[name] = unresolved}, {unresolved_other}, unresolved, .75)
          unresolved.force = f_unresolved
          unresolved_other.force = f_unresolved
          local ok, message = pcall(handlers.events[defines.events.on_research_started],
            {research = unresolved})
          assert(not ok and tostring(message):find("unsupported native research queue state", 1, true))
          assert(f_unresolved.cancelled == 0 and f_unresolved.current_research == unresolved
            and f_unresolved.research_progress == .75 and #f_unresolved.research_queue == 1
            and f_unresolved.research_queue[1] == unresolved_other,
            "unresolved current research was speculatively cancelled or rewritten")
        ''')

    def test_reversal_and_effect_reset_restore_only_mir_owned_cap_disablement(self):
        self.lua.execute('''
          local gear_name = "recipe-prod-research_gears-1"
          local worker_name = "worker-robots-speed-6"
          local gear = technology(gear_name, 3, true)
          local foreign = technology(gear_name, 3, false)
          local worker = technology(worker_name, 3, true)
          worker.prototype = {
            max_level = 4294967295,
            effects = {{type = "worker-robot-speed", modifier = .65}}
          }
          worker.prerequisites = {["worker-robots-speed-5"] = {name = "worker-robots-speed-5"}}
          local gear_force = force(30, {[gear_name] = gear}, {}, nil, nil)
          local worker_force = force(31, {[worker_name] = worker}, {}, nil, nil)
          local foreign_force = force(32, {[gear_name] = foreign}, {}, nil, nil)
          gear.force, worker.force, foreign.force = gear_force, worker_force, foreign_force
          boot({[30] = gear_force, [31] = worker_force, [32] = foreign_force}, 2, "", nil, nil, 2)
          assert(type(handlers.events[defines.events.on_research_reversed]) == "function")
          assert(type(handlers.events[defines.events.on_technology_effects_reset]) == "function")
          handlers.init()
          assert(not gear.enabled and gear.visible_when_disabled)
          assert(not worker.enabled and worker.visible_when_disabled)
          assert(not foreign.enabled and foreign.visible_when_disabled)
          assert(storage.mir_caps.owned_disabled[32][gear_name].disabled == false,
            "foreign disablement was claimed by MIR")

          gear.level = 2
          handlers.events[defines.events.on_research_reversed]({research = gear})
          assert(gear.enabled and not gear.visible_when_disabled,
            "research reversal did not restore MIR-owned gear disablement below its cap")

          foreign.level = 2
          handlers.events[defines.events.on_research_reversed]({research = foreign})
          assert(not foreign.enabled,
            "research reversal re-enabled a foreign-disabled gear technology")

          worker.level = 2
          handlers.events[defines.events.on_technology_effects_reset]({force = worker_force})
          assert(worker.enabled and not worker.visible_when_disabled,
            "effects reset did not restore MIR-owned worker disablement below its cap")
        ''')

    def test_worker_merge_qualification_does_not_suppress_other_family_caps(self):
        # The worker's real frame classifier is covered in worker-storage
        # controls. Supply its three outcomes here while using actual
        # bootstrap, lifecycle and caps to observe cross-family behavior.
        cases = [(outcome, "other", False) for outcome in ("unqualified", "qualified", "refused")]
        cases += [("unqualified", current, policy_disabled)
                  for current in ("public", "owner") for policy_disabled in (False, True)]
        cases += [("unqualified", "excluded-read-fault", False)]
        for target_id in ("f200", "f210"):
            for outcome, current_kind, policy_disabled in cases:
                with self.subTest(target_id=target_id, outcome=outcome,
                                  current=current_kind, policy_disabled=policy_disabled):
                    self.setUp()
                    self.lua.globals().target_id = target_id
                    self.lua.globals().outcome = outcome
                    self.lua.globals().current_kind = current_kind
                    self.lua.globals().policy_disabled = policy_disabled
                    self.lua.execute(r'''
                      local target = require("platform.target")
                      target.id, target.factorio_version = target_id, target_id == "f200" and "2.0" or "2.1"
                      local gear_name = "recipe-prod-research_gears-1"
                      local public_name, owner_name = "worker-robots-storage-4", "mir-worker-storage-default-4"
                      local gear, public, owner = technology(gear_name, 11), technology(public_name, 6), technology(owner_name, 8)
                      local other = technology("unrelated-research", 3)
                      local foreign = technology("recipe-prod-research_electronic_circuit-1", 1, false)
                      public.saved_progress, owner.saved_progress, other.saved_progress = .27, .19, .23
                      if policy_disabled then public.prototype.enabled, owner.prototype.enabled = false, false end
                      local current, queue, expected_queue = other, {other, public, gear, owner, public}, {other, public, owner, public}
                      if current_kind == "public" then
                        current, queue, expected_queue = public, {public, other, gear, owner, public}, {public, other, owner, public}
                      elseif current_kind == "owner" then
                        current, queue, expected_queue = owner, {owner, public, gear, owner, other}, {owner, public, owner, other}
                      end
                      local destination = force(8, {[gear_name]=gear, [public_name]=public, [owner_name]=owner,
                        [other.name]=other, [foreign.name]=foreign}, queue, current, .37)
                      for _, t in pairs(destination.technologies) do t.force = destination end
                      -- The split declaration is already independently checked
                      -- against mod-data/native contracts by the catalogue tests.
                      package.preload["runtime.catalogue"] = function()
                        local catalogue = dofile(player_root .. "/runtime/catalogue.lua")
                        local declared = catalogue.declared
                        catalogue.declared = function()
                          local rows = declared()
                          for _, row in ipairs(rows) do if row.id == public_name then
                            local tail = {}; for key, value in pairs(row) do tail[key] = value end
                            row.fixed_maximum, tail.id, tail.progression = 4, owner_name, 4
                            if policy_disabled then row.cancel_queued_when_unavailable, tail.cancel_queued_when_unavailable = true, true end
                            rows[#rows + 1] = tail; break
                          end end
                          return rows
                        end
                        return catalogue
                      end
                      local public_right, owner_right = {disabled=true,visible_when_disabled=false}, {disabled=true,visible_when_disabled=false}
                      local source_right = {disabled=true}
                      local saved = {mir_caps={schema=1,owned_disabled={
                        [7]={[gear_name]={disabled=true},[public_name]=source_right},
                        [8]={[public_name]=public_right,[owner_name]=owner_right,
                          [foreign.name]={disabled=false,visible_when_disabled=false}}
                      }}}
                      boot({[8]=destination}, 10, "", saved, nil, 0, nil, nil,
                        {["mir-max-level-worker-robots-storage"]=4})
                      if current_kind == "excluded-read-fault" then
                        local unavailable = setmetatable({}, {__index=function()
                          error("unqualified worker prototype must not be read by caps") end})
                        public.prototype, owner.prototype = unavailable, unavailable
                      end
                      local worker = require("runtime.worker_robot_storage")
                      worker.default_owner_on_forces_merged = function(event)
                        assert(event.source_index == 7 and event.destination == destination)
                        if outcome == "refused" then error("unproven worker merge identity") end
                        if outcome == "unqualified" then return false, "unqualified-native-merge-frame" end
                        return true, "native-merge-metadata-only"
                      end
                      local ok, message = pcall(handlers.events[defines.events.on_forces_merged],
                        {source_index=7,destination=destination})
                      if outcome == "refused" then
                        assert(not ok and tostring(message):find("unproven worker merge identity",1,true))
                        assert(gear.enabled and public.enabled and owner.enabled and #destination.research_queue == 5
                          and storage.mir_caps.owned_disabled[7] ~= nil, "worker refusal was swallowed or followed by writes")
                      else
                        assert(ok, message)
                        assert(not gear.enabled and gear.visible_when_disabled and gear.level == 11,
                          "unqualified worker merge suppressed an unrelated gear cap")
                        assert(not foreign.enabled, "merge reconciliation enabled foreign-disabled unrelated research")
                        assert(destination.current_research == current and destination.research_progress == .37
                          and other.saved_progress == .23 and public.saved_progress == .27 and owner.saved_progress == .19,
                          "merge reconciliation changed retained research work")
                        if outcome == "unqualified" then
                          assert(storage.mir_caps.owned_disabled[7][gear_name] == nil
                            and storage.mir_caps.owned_disabled[7][public_name] == source_right and source_right.disabled,
                            "merge either retained unrelated source caps or erased unqualified worker rights")
                          assert(public.enabled and owner.enabled and public.level == 6 and owner.level == 8
                            and not public.visible_when_disabled and not owner.visible_when_disabled,
                            "unqualified worker rows were reconciled")
                          assert(storage.mir_caps.owned_disabled[8][public_name] == public_right
                            and storage.mir_caps.owned_disabled[8][owner_name] == owner_right
                            and public_right.disabled and owner_right.disabled
                            and not public_right.visible_when_disabled and not owner_right.visible_when_disabled,
                            "unqualified destination worker cap rights were lost or changed")
                          assert(#destination.research_queue == #expected_queue, "worker queue entries were altered")
                          for i, retained in ipairs(expected_queue) do
                            assert(destination.research_queue[i] == retained, "worker work or queue order was altered")
                          end
                          -- A later native force boundary must discard retained
                          -- source rights before an index can identify a new force.
                          local fresh_public = technology(public_name, 4, false)
                          local fresh = force(7, {[public_name]=fresh_public})
                          fresh_public.force, game.forces[7] = fresh, fresh
                          handlers.events[defines.events.on_force_created]({force=fresh})
                          assert(storage.mir_caps.owned_disabled[7] == nil and not fresh_public.enabled,
                            "reused force index inherited the deferred worker restoration right")
                          storage.mir_caps.owned_disabled[7] = {[public_name]=source_right}
                          handlers.events[defines.events.on_force_reset]({force=fresh})
                          assert(storage.mir_caps.owned_disabled[7] == nil and not fresh_public.enabled,
                            "force reset retained an old deferred worker restoration right")
                        else
                          assert(storage.mir_caps.owned_disabled[7] == nil, "qualified merge retained source cap rights")
                          assert(not public.enabled and not owner.enabled and #destination.research_queue == 1,
                            "qualified worker merge bypassed its ordinary cap reconciliation")
                        end
                      end
                    ''')

    def test_force_registry_read_failure_cannot_retire_an_earned_cap_right(self):
        for target_id in ("f200", "f210"):
            for observation in ("healthy", "lookup-failure", "iteration-failure", "absent-force"):
                with self.subTest(target=target_id, observation=observation):
                    self.setUp()
                    self.lua.globals().target_id = target_id
                    self.lua.globals().observation = observation
                    self.lua.execute(r'''
                      local target = require("platform.target")
                      target.id, target.factorio_version = target_id, target_id == "f200" and "2.0" or "2.1"
                      local name = "recipe-prod-research_gears-1"
                      local owner, second = technology(name, 3), technology(name, 3)
                      local queued, foreign = technology("unrelated-queue", 1), technology("foreign-disabled", 2, false)
                      owner.saved_progress = .27
                      local f = force(74, {[name]=owner,[queued.name]=queued,[foreign.name]=foreign}, {queued}, queued, .42)
                      local other_force = force(95, {[name]=second})
                      owner.force, queued.force, second.force = f, f, other_force
                      boot({[74]=f,[95]=other_force}, 2)
                      handlers.init()
                      local lifecycle = require("runtime.lifecycle")
                      local state, right = storage.mir_caps, storage.mir_caps.owned_disabled[74][name]
                      local second_right = state.owned_disabled[95][name]
                      assert(right.disabled and second_right.disabled and not owner.enabled and not second.enabled,
                        "initial native cap writes did not establish restoration rights")
                      local registry = game.forces
                      if observation == "lookup-failure" or observation == "iteration-failure" then
                        game.forces = setmetatable({}, {
                          __index=function(_, index)
                            if observation == "lookup-failure" and index == 74 then error("force registry lookup sentinel") end
                            return registry[index]
                          end,
                          __pairs=function()
                            if observation == "iteration-failure" then error("force registry iteration sentinel") end
                            return next, registry, nil
                          end
                        })
                      elseif observation == "absent-force" then registry[95] = nil end
                      local ok, message = pcall(lifecycle.on_configuration_changed,
                        {mod_changes={},mod_startup_settings_changed=false})
                      local retained = storage.mir_caps == state and state.owned_disabled[74]
                        and state.owned_disabled[74][name] == right and right.disabled
                      if observation == "iteration-failure" then
                        assert(not ok and retained, "force read failure was mistaken for an absent force")
                        message = tostring(message)
                        assert(message:find("force registry iteration sentinel",1,true),
                          "force inventory failure omitted its original cause")
                      else assert(ok and retained, "ordinary force observation changed a valid cap right") end
                      if observation == "absent-force" then
                        assert(state.owned_disabled[95] == nil, "genuinely removed force retained obsolete cap rights")
                      else
                        assert(state.owned_disabled[95][name] == second_right and second_right.disabled,
                          "another force lost its restoration right")
                      end
                      assert(owner.level == 3 and owner.saved_progress == .27 and not owner.enabled
                        and f.current_research == queued and f.research_progress == .42
                        and #f.research_queue == 1 and f.research_queue[1] == queued and not foreign.enabled,
                        "force cleanup changed native or unrelated work")
                      game.forces, owner.level = registry, 2
                      lifecycle.on_research_reversed({research=owner})
                      assert(owner.enabled and not foreign.enabled and owner.saved_progress == .27
                        and f.current_research == queued and f.research_progress == .42,
                        "read recovery could not restore the actual MIR-owned enablement")
                    ''')

    def test_foreign_disable_and_force_lifecycle_cleanup_remain_owned(self):
        self.lua.execute('''
          local name = "recipe-prod-research_gears-1"
          local foreign = technology(name, 11, false)
          local source = force(7, {[name] = foreign}, {}, nil, nil)
          local destination = force(8, {[name] = technology(name, 10, true)}, {}, nil, nil)
          boot({[7] = source, [8] = destination}, 10)
          handlers.init()
          assert(not foreign.enabled and foreign.visible_when_disabled, "cap did not preserve foreign disablement")
          assert(storage.mir_caps.owned_disabled[7][name].disabled == false,
            "unexpected foreign disable ownership: " .. tostring(storage.mir_caps.owned_disabled[7][name].disabled))
          local saved_storage = storage
          boot({[7] = source, [8] = destination}, 0, "", saved_storage)
          handlers.configuration()
          assert(not foreign.enabled and not foreign.visible_when_disabled, "uncap changed foreign enablement or visibility")
          saved_storage = storage
          boot({[7] = source, [8] = destination}, 10, "", saved_storage)
          handlers.configuration()
          storage.mir_caps.owned_disabled[8] = {stale = {disabled = true}}
          handlers.events[defines.events.on_force_created]({force = destination})
          assert(storage.mir_caps.owned_disabled[8] == nil, "force creation retained stale ownership")
          storage.mir_caps.owned_disabled[8] = {stale = {disabled = true}}
          handlers.events[defines.events.on_force_reset]({force = destination})
          assert(storage.mir_caps.owned_disabled[8] == nil, "force reset retained stale ownership")
          storage.mir_caps.owned_disabled[7].stale = {disabled = true}
          source.valid = false
          handlers.events[defines.events.on_forces_merged]({source_index = 7, destination = destination})
          assert(storage.mir_caps == nil, "merged source retained ownership")
          saved_storage = storage
          boot({[7] = source, [8] = destination}, 0, "", saved_storage)
          handlers.configuration()
          assert(storage.mir_caps == nil, "uncap retained empty ownership state")
        ''')

    def test_admitted_native_worker_tail_cap_is_per_force_and_restores_owned_state(self):
        self.lua.execute('''
          local owner = "worker-robots-speed-6"
          local predecessor = "worker-robots-speed-5"
          local function native_tail(level, enabled, effects)
            local value = technology(owner, level, enabled)
            value.prototype = {
              max_level = 4294967295,
              effects = effects or {{type = "worker-robot-speed", modifier = .65}}
            }
            value.prerequisites = {[predecessor] = {name = predecessor}}
            return value
          end
          local admitted = native_tail(11, true)
          local gear = technology("recipe-prod-research_gears-1", 1, true)
          local f = force(12, {[owner] = admitted, [gear.name] = gear}, {}, nil, nil)
          admitted.force = f
          boot({[12] = f}, 0, "", nil, nil, 10)
          local lifecycle = require("runtime.lifecycle")
          assert(lifecycle.caps_active())
          local limits = lifecycle.cap_limits(f)
          assert(limits[owner] == 10 and limits["recipe-prod-research_gears-1"] == 0)
          limits[owner] = 99
          assert(lifecycle.cap_limits(f)[owner] == 10, "cap snapshot was shared")
          handlers.init()
          assert(not admitted.enabled and admitted.visible_when_disabled and admitted.level == 11)
          assert(storage.mir_caps.owned_disabled[12][owner].disabled)

          local saved_storage = storage
          boot({[12] = f}, 0, "", saved_storage, nil, 0)
          handlers.configuration()
          assert(admitted.enabled and not admitted.visible_when_disabled and storage.mir_caps == nil,
            "unlimited native cap did not restore MIR-owned state")
          assert(require("runtime.lifecycle").cap_limits(f)[owner] == 0,
            "Library snapshot did not expose the unlimited native cap")

          local foreign = native_tail(11, false)
          local foreign_force = force(13, {[owner] = foreign}, {}, nil, nil)
          foreign.force = foreign_force
          boot({[13] = foreign_force}, 0, "", nil, nil, 10)
          handlers.init()
          assert(not foreign.enabled and foreign.visible_when_disabled)
          assert(storage.mir_caps.owned_disabled[13][owner].disabled == false)
          saved_storage = storage
          boot({[13] = foreign_force}, 0, "", saved_storage, nil, 0)
          handlers.configuration()
          assert(not foreign.enabled and not foreign.visible_when_disabled,
            "native relaxation changed foreign enablement")

          local malformed = native_tail(11, true, {
            {type = "worker-robot-speed", modifier = .65},
            {type = "laboratory-speed", modifier = .1}
          })
          local malformed_force = force(14, {[owner] = malformed}, {}, nil, nil)
          malformed.force = malformed_force
          boot({[14] = malformed_force}, 0, "", nil, nil, 10)
          local malformed_limits = require("runtime.lifecycle").cap_limits(malformed_force)
          assert(malformed_limits[owner] == nil)
          handlers.init()
          assert(malformed.enabled and not malformed.visible_when_disabled and storage.mir_caps == nil,
            "malformed native tail was managed")
        ''')

    def test_cap_limits_owner_failure_keeps_presentation_inputs_read_only(self):
        self.lua.execute('''
          local owner = "worker-robots-speed-6"
          local six = technology(owner, 9, true)
          six.prototype = {max_level = 4294967295,
            effects = {{type = "worker-robot-speed", modifier = .65}}}
          six.prerequisites = {["worker-robots-speed-5"] = {name = "worker-robots-speed-5"}}
          local technologies = setmetatable({[owner] = six}, {__index = function(_, name)
            if name == "worker-robots-speed-7" then error("foreign lookup failure") end
            return nil
          end})
          local f = force(16, technologies, {six}, six, .37)
          local saved = {mir_caps = {schema = 1, owned_disabled = {}, preserved = {keep = true}}}
          boot({[16] = f}, 0, "", saved, nil, 10)
          local ok = pcall(function() return require("runtime.lifecycle").cap_limits(f) end)
          assert(not ok, "owner lookup failure produced a cap snapshot")
          assert(storage == saved and saved.mir_caps.preserved.keep
            and next(saved.mir_caps.owned_disabled) == nil,
            "cap presentation changed stored ownership")
          assert(f.current_research == six and f.research_progress == .37
            and #f.research_queue == 1 and f.research_queue[1] == six,
            "cap presentation rewrote native work")
        ''')

    def test_native_cap_observation_failure_preserves_right_and_later_restoration(self):
        for boundary in ("lookup", "predicate"):
            with self.subTest(boundary=boundary):
                self.setUp()
                self.lua.globals().fault_boundary = boundary
                self.lua.execute('''
                  local name="low-density-structure-productivity"
                  local exact=technology(name,3,true)
                  exact.prototype={max_level=4294967295,effects={
                    {type="change-recipe-productivity",recipe="low-density-structure",change=.1},
                    {type="change-recipe-productivity",recipe="casting-low-density-structure",change=.1}}}
                  local f=force(44,{[name]=exact},{},nil,nil);exact.force=f
                  boot({[44]=f},0,"",nil,nil,0,{["space-age"]="2.1.23"},nil,
                    {["ips-max-level-research_low_density_structure"]=2})
                  handlers.init()
                  local state=storage.mir_caps
                  local right=state.owned_disabled[44][name]
                  assert(not exact.enabled and right.disabled==true)
                  local technologies,prototype=f.technologies,exact.prototype
                  local cause={boundary=fault_boundary}
                  if fault_boundary=="lookup" then
                    f.technologies=setmetatable({},{__index=function(_,key)
                      if key==name then error(cause) end
                      return technologies[key]
                    end})
                  else
                    exact.prototype=setmetatable({},{__index=function()error(cause)end})
                  end
                  local lifecycle=require("runtime.lifecycle")
                  local ok,reason=pcall(lifecycle.on_research_finished,{research=exact})
                  assert(not ok and reason==cause,"unexpected owner failure lost its original cause")
                  assert(storage.mir_caps==state and state.owned_disabled[44][name]==right
                    and right.disabled==true and not exact.enabled,
                    "failed observation discarded restoration rights or changed native flags")
                  f.technologies,exact.prototype=technologies,prototype
                  exact.level=2
                  lifecycle.on_research_reversed{research=exact}
                  assert(exact.enabled and exact.level==2,
                    "recovery after the failed observation did not restore earned cap right")
                  lifecycle.on_research_reversed{research=exact}
                  assert(exact.enabled,"repeated reconciliation consumed restoration incorrectly")
                ''')

    def test_late_cap_observation_failure_precedes_all_force_writes(self):
        for callback in ("init", "configuration"):
            for kind in ("native", "authored"):
                with self.subTest(callback=callback, kind=kind):
                    self.setUp()
                    self.lua.globals().fault_callback = callback
                    self.lua.globals().fault_kind = kind
                    self.lua.execute('''
                      local name="low-density-structure-productivity"
                      local function owner()
                        local t=technology(name,3,true)
                        t.prototype={max_level=4294967295,effects={
                          {type="change-recipe-productivity",recipe="low-density-structure",change=.1},
                          {type="change-recipe-productivity",recipe="casting-low-density-structure",change=.1}}}
                        return t
                      end
                      local one,two=owner(),owner()
                      local f1=force(41,{[name]=one},{one},one,.37)
                      local f2=force(42,{[name]=two},{two},two,.29)
                      one.force,two.force=f1,f2
                      boot({f1,f2},2,"",nil,nil,0,{["space-age"]="2.1.23"},nil,
                        {["ips-max-level-research_low_density_structure"]=2})
                      local cause={boundary="late-"..fault_kind}
                      local original=f2.technologies
                      local rejected=fault_kind=="native" and name or "recipe-prod-research_gears-1"
                      f2.technologies=setmetatable({},{__index=function(_,key)
                        if key==rejected then error(cause) end
                        return original[key]
                      end})
                      local lifecycle=require("runtime.lifecycle")
                      local ok,reason=pcall(lifecycle["on_"..(fault_callback=="init" and "init" or "configuration_changed")],{})
                      assert(not ok and reason==cause,"late observation failure was hidden")
                      assert(storage.mir_caps==nil,"failed all-force admission allocated durable cap state")
                      assert(one.enabled and two.enabled and one.level==3 and two.level==3,
                        "late admission failure followed an earlier native cap write")
                      assert(f1.current_research==one and f1.research_progress==.37
                        and #f1.research_queue==1 and f2.current_research==two
                        and f2.research_progress==.29 and #f2.research_queue==1,
                        "failed admission changed unrelated paid work")
                    ''')

    def test_cap_admission_distinguishes_optional_shape_and_unexpected_failure(self):
        self.lua.execute('''
          local admission=require("runtime.cap_admission")
          local declaration={id="native-productivity",native_owner_identity="native-productivity",
            ownership_kind="nativeowner",native_admission={effect_type="change-recipe-productivity",recipes={"gear"}}}
          assert(not admission.admits_native_owner(function()return nil end,declaration))
          assert(not admission.admits_native_owner(function()return {name="other"}end,declaration))
          assert(not admission.admits_native_owner(function()error("must not query malformed declaration")end,{}))
          local cause={unexpected=true}
          local ok,reason=pcall(admission.admits_native_owner,function()error(cause)end,declaration)
          assert(not ok and reason==cause,"lookup error became optional absence")
          local exact={name=declaration.id,prototype={max_level=4294967295,effects={
            {type="change-recipe-productivity",recipe="gear",change=.1}}}}
          assert(admission.admits_native_owner(function()return exact end,declaration))
          exact.prototype.effects[2]={type="change-recipe-productivity",recipe="foreign",change=.1}
          assert(not admission.admits_native_owner(function()return exact end,declaration),
            "extra native effect was silently ignored")
          assert(not pcall(admission.admits_native_owner,false,declaration),
            "missing required lookup was treated as absent optional technology")
        ''')

    def test_cap_observation_failure_preserves_force_boundary_and_legacy_rights(self):
        for callback in ("on_force_created", "on_force_reset", "on_forces_merged", "on_configuration_changed"):
            with self.subTest(callback=callback):
                self.setUp()
                self.lua.globals().fault_callback = callback
                self.lua.execute('''
                  local name="recipe-prod-research_gears-1"
                  local main=technology(name,3,true)
                  local f=force(44,{[name]=main},{main},main,.37);main.force=f
                  local right={disabled=true}
                  local legacy={policy_version=3,retained="do not consume"}
                  local saved={mir={maximum_level_control=legacy},mir_caps={schema=1,
                    owned_disabled={[44]={[name]=right},[43]={[name]={disabled=true}}}}}
                  boot({[44]=f},2,"",saved,nil,0)
                  local original=f.technologies
                  local cause={boundary=fault_callback}
                  f.technologies=setmetatable({},{__index=function(_,key)
                    if key==name then error(cause)end
                    return original[key]
                  end})
                  local ok,reason=pcall(require("runtime.lifecycle")[fault_callback],
                    {force=f,destination=f,source_index=43})
                  assert(not ok and reason==cause,"force-boundary read failure was hidden")
                  assert(storage==saved and saved.mir.maximum_level_control==legacy
                    and saved.mir_caps.owned_disabled[44][name]==right
                    and saved.mir_caps.owned_disabled[43][name].disabled
                    and saved.mir_caps.legacy_caps_checked==nil,
                    "failed force admission cleared or consumed existing rights")
                  assert(main.enabled and main.level==3 and f.current_research==main
                    and f.research_progress==.37 and #f.research_queue==1,
                    "failed force admission rewrote research")
                ''')

    def test_published_worker_cap_boundary_preserves_earned_bonus_and_partial_work(self):
        self.lua.execute('''
          -- The old worker control independently fixes the inclusive 10 cap,
          -- repeated queued successor and earned 7.15 native bonus. General
          -- cap controls do not replace this named native-owner boundary.
          local id = "worker-robots-speed-6"
          local worker = technology(id,10,true)
          worker.prototype = {max_level=4294967295,
            effects={{type="worker-robot-speed",modifier=.65}}}
          worker.prerequisites = {["worker-robots-speed-5"]={name="worker-robots-speed-5"}}
          local f = force(61,{[id]=worker},{worker,worker},worker,.37)
          worker.force = f
          f.worker_robots_speed_modifier = 7.15
          boot({[61]=f},0,"",nil,nil,10)
          handlers.init()
          assert(#f.research_queue==1 and f.research_queue[1]==worker and worker.enabled,
            "inclusive worker cap lost the current level or retained an over-cap successor")
          assert(f.current_research==worker and f.research_progress==.37
            and f.worker_robots_speed_modifier==7.15,
            "worker cap changed partial work or earned native bonus")

          worker.level = 11
          handlers.events[defines.events.on_research_finished]({research=worker})
          assert(not worker.enabled and worker.level==11
            and f.worker_robots_speed_modifier==7.15,
            "above-cap disablement changed earned worker state")
          local saved = storage
          boot({[61]=f},0,"",saved,nil,0)
          handlers.configuration()
          assert(worker.enabled and not worker.visible_when_disabled and worker.level==11
            and f.worker_robots_speed_modifier==7.15,
            "owned worker relaxation changed earned state or failed restoration")
        ''')

    def test_k2_worker_variant_is_lazy_owned_and_does_not_inherit_another_effects_rights(self):
        self.lua.execute('''
          local name = "worker-robots-speed-7"
          local k2 = {Krastorio2 = "2.1.4", ['Krastorio2-spaced-out'] = "2.0.19",
            Krastorio2Assets = "2.1.0", ['k2so-assets'] = "1.0.7", ['space-age'] = "2.1.23"}
          local native = technology(name, 9, true)
          native.prototype = {max_level = 4294967295,
            effects = {{type = "worker-robot-speed", modifier = .6}}}
          native.prerequisites = {['worker-robots-speed-6'] = {name = "worker-robots-speed-6"}}
          local f = force(20, {[name] = native}, {}, nil, nil)
          native.force = f
          package.preload['compatibility.k2so_worker_speed'] = function() error("inactive adapter loaded") end
          boot({[20] = f}, 0, "", nil, nil, 8)
          assert(require('runtime.lifecycle').cap_limits(f)[name] == nil)
          assert(package.loaded['compatibility.k2so_worker_speed'] == nil)
          package.preload['compatibility.k2so_worker_speed'] = nil

          boot({[20] = f}, 0, "", nil, nil, 8, k2)
          assert(require('runtime.lifecycle').cap_limits(f)[name] == 8)
          handlers.init()
          assert(not native.enabled and native.visible_when_disabled)
          assert(storage.mir_caps.owned_disabled[20][name].worker_effect_modifier == .6)
          local saved = storage
          boot({[20] = f}, 0, "", saved, nil, 0, k2)
          handlers.configuration()
          assert(native.enabled and not native.visible_when_disabled and storage.mir_caps == nil)

          -- An untagged earlier private row only ever represented 0.65.
          native.enabled, native.visible_when_disabled = false, true
          saved = {mir_caps = {schema = 1, owned_disabled = {[20] = {[name] = {
            disabled = true, visible_when_disabled = false}}}}}
          boot({[20] = f}, 0, "", saved, nil, 0, k2)
          handlers.configuration()
          assert(not native.enabled and native.visible_when_disabled and storage.mir_caps == nil)

          -- A known 0.6 right cannot survive replacement by the 0.65 owner.
          saved = {mir_caps = {schema = 1, owned_disabled = {[20] = {[name] = {
            disabled = true, visible_when_disabled = false, worker_effect_modifier = .6}}}}}
          native.prototype.effects[1].modifier = .65
          boot({[20] = f}, 0, "", saved, nil, 0)
          handlers.configuration()
          assert(not native.enabled and native.visible_when_disabled and native.level == 9)
          assert(native.prototype.effects[1].modifier == .65 and storage.mir_caps == nil)
        ''')

    def test_worker_tail_binding_change_discards_stale_enablement_right(self):
        self.lua.execute('''
          local six = "worker-robots-speed-6"
          local seven = "worker-robots-speed-7"
          local function tail(name, predecessor, level, enabled, effects)
            local value = technology(name, level, enabled)
            value.prototype = {
              max_level = 4294967295,
              effects = effects or {{type = "worker-robot-speed", modifier = .65}}
            }
            value.prerequisites = {[predecessor] = {name = predecessor}}
            return value
          end
          local old_six = tail(six, "worker-robots-speed-5", 11, true)
          local f = force(15, {[six] = old_six}, {}, nil, nil)
          old_six.force = f
          boot({[15] = f}, 0, "", nil, nil, 10)
          handlers.init()
          assert(not old_six.enabled and storage.mir_caps.owned_disabled[15][six].disabled)

          old_six.prototype.effects = {
            {type = "worker-robot-speed", modifier = .65},
            {type = "laboratory-speed", modifier = .1}
          }
          local raw_technologies, tail_reads = f.technologies, 0
          f.technologies = setmetatable({}, {__index = function(_, name)
            if name == six or name == seven then tail_reads = tail_reads + 1 end
            return raw_technologies[name]
          end})
          handlers.configuration()
          assert(tail_reads == 2, "malformed tail selection examined more than two candidates")
          assert(storage.mir_caps == nil and not old_six.enabled and old_six.visible_when_disabled,
            "malformed upstream tail retained an enablement right or was re-enabled")

          local new_seven = tail(seven, six, 1, true)
          f.technologies[seven] = new_seven
          handlers.configuration()
          local limits = require("runtime.lifecycle").cap_limits(f)
          assert(limits[six] == nil and limits[seven] == 10,
            "higher-priority admitted tail did not replace the malformed binding")

          local saved_storage = storage
          boot({[15] = f}, 0, "", saved_storage, nil, 0)
          handlers.configuration()
          local foreign_replacement = tail(six, "worker-robots-speed-5", 11, false)
          f.technologies[six] = foreign_replacement
          handlers.configuration()
          assert(not foreign_replacement.enabled and not foreign_replacement.visible_when_disabled
              and storage.mir_caps == nil,
            "stale worker-six cap ownership re-enabled a foreign replacement")
        ''')

    def test_lifecycle_source_has_no_tick_or_runtime_generator_import(self):
        source = (ROOT / "source/runtime/lifecycle.lua").read_text()
        control = (ROOT / "source/control.lua").read_text(encoding="utf-8")
        bootstrap = (ROOT / "source/runtime/bootstrap.lua").read_text(encoding="utf-8")
        self.assertNotIn("on_tick", source)
        self.assertNotIn("generator", source.lower())
        self.assertNotIn("recycling_scope", source)
        self.assertNotIn("productivity_cap_scope", source)
        self.assertNotIn("game.recipe_prototypes", source)
        self.assertNotIn("cancel_current_research", source)
        self.assertNotIn("documented exception", source)
        self.assertNotIn("require(", source[source.index("function M.on_init"):])
        self.assertIn('require("runtime.bootstrap")', control)
        self.assertIn("function M.register()", bootstrap)
        self.assertIn("remote.add_interface", bootstrap)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lua-runtime-dir", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.lua_runtime_dir.resolve(strict=True)))
    from lupa.lua52 import LuaRuntime
    result = unittest.TextTestRunner(verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(LifecycleTests))
    sys.exit(0 if result.wasSuccessful() else 1)
