"""Host-only controls for one-shot historical cap restoration; not save evidence."""
import argparse
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]


class LegacyCapsLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        self.lua.globals().player_root = (ROOT / "source").as_posix()
        self.lua.execute('''
          package.path = player_root .. "/?.lua;" .. player_root .. "/?/init.lua"
          package.cpath = ""
          gear_name = "recipe-prod-research_gears-1"
          agriculture_name = "recipe-prod-research_agricultural_growth_speed-1"
          spoilage_name = "recipe-prod-research_spoilage_preservation-1"
          function technology(name)
            return {name = name, level = 3, researched = false, enabled = false,
              visible_when_disabled = true, prototype = {enabled = true}}
          end
          function force(index, technologies)
            return {index = index, valid = true, technologies = technologies,
              research_queue = {}, research_progress = .42}
          end
          function modern_queued_force(index, technologies, queue, current, progress, drop_disabled)
            local f = {index=index,valid=true,technologies=technologies,_queue=queue,
              current_research=current,research_progress=progress,research_enabled=true,
              recipes={bronze={productivity_bonus=.08},lead={productivity_bonus=.08}},queue_writes=0}
            f.disable_research=function() error("force-global pause is not this correction") end
            f.enable_research=function() error("force-global switch is not this correction") end
            return setmetatable(f, {__index=function(self,key)
              if key=="research_queue" then return rawget(self,"_queue") end
            end, __newindex=function(self,key,value)
              if key~="research_queue" then rawset(self,key,value);return end
              if drop_disabled then
                local accepted={}
                for _,technology in ipairs(value) do
                  if technology.enabled then accepted[#accepted+1]=technology end
                end
                value=accepted
              end
              rawset(self,"queue_writes",self.queue_writes+1)
              rawset(self,"_queue",value)
              rawset(self,"current_research",value[1])
              -- Deliberately provide no automatic saved-work guarantee.
              rawset(self,"research_progress",value[1] and 0 or nil)
            end})
          end
          function worker(name)
            local result = technology(name)
            result.prototype = {max_level = 4294967295,
              effects = {{type = "worker-robot-speed", modifier = .65}}}
            local predecessor = name == "worker-robots-speed-7"
              and "worker-robots-speed-6" or name == "worker-robots-speed-10"
              and "worker-robots-speed-9" or "worker-robots-speed-5"
            result.prerequisites = {[predecessor] = {name = predecessor}}
            return result
          end
          -- Synthetic rows use the published V3 field/identity contract.
          -- Only a native upgrade of the immutable published save can qualify
          -- actual predecessor provenance and engine persistence.
          function legacy(names, indexes)
            local old = {policy_version = 3, managed_technologies = {},
              disabled_by_cap = {}, visibility_by_cap = {}, unique = {keep = true}}
            for _, name in ipairs(names) do
              local gear = name == gear_name
              local direct = name == agriculture_name or name == spoilage_name
              local continuation = name == "braking-force-8"
              local native_owner = name == "low-density-structure-productivity"
              local setting = gear and "ips-max-level-research_gears"
                or direct and "ips-max-level-" .. (name == agriculture_name
                  and "research_agricultural_growth_speed" or "research_spoilage_preservation")
                or continuation and "mir-max-level-braking-force"
                or native_owner and "ips-max-level-research_low_density_structure"
                or "mir-max-level-worker-robots-speed"
              local source = (gear or direct) and "generated-stream"
                or continuation and "base-continuation"
                or "native-owner"
              -- Only the predecessor-storage decoder uses this tuple. The
              -- published F210 V3 generated binding recorded `emit`; MIR5's
              -- live cap provenance is intentionally not represented here.
              local operation = (gear or direct) and "emit"
                or continuation and "emit_base_extension"
                or native_owner and "preserve_native_owner"
                or "native-owner-cap"
              local key = table.concat({name, setting, source, operation}, "\\0")
              old.managed_technologies[name] = {technology = name, setting = setting,
                source = source, operation = operation, policy_transport = "transported-v3",
                ownership_kind = "transported-v3", legacy = false, selected = 2,
                binding_fingerprint = "mir32-1234abcd"}
              for _, index in ipairs(indexes) do
                old.disabled_by_cap[index] = old.disabled_by_cap[index] or {}
                old.visibility_by_cap[index] = old.visibility_by_cap[index] or {}
                old.disabled_by_cap[index][name] = {policy_version = 3, force_index = index,
                  cap = 2, binding_fingerprint = "mir32-1234abcd", ownership_key = key,
                  ownership_kind = "transported-v3", enabled_before_cap = true}
                old.visibility_by_cap[index][name] = {policy_version = 3, force_index = index,
                  ownership_key = key, ownership_kind = "transported-v3", value = false}
              end
            end
            return old
          end
          -- Exact generated-stream V3 tuple for a retained Bob material ID.
          -- This proves only the cap restoration right, not recipe feasibility.
          function material_legacy(name, family, index)
            local setting = "ips-max-level-" .. family
            local key = table.concat({name,setting,"generated-stream","emit"}, "\\0")
            return {policy_version=3,managed_technologies={
              [name]={technology=name,setting=setting,source="generated-stream",operation="emit",
                policy_transport="transported-v3",ownership_kind="transported-v3",legacy=false,
                selected=2,binding_fingerprint="mir32-1234abcd"}},
              disabled_by_cap={[index]={[name]={policy_version=3,force_index=index,cap=2,
                binding_fingerprint="mir32-1234abcd",ownership_key=key,
                ownership_kind="transported-v3",enabled_before_cap=true}}},
              visibility_by_cap={[index]={[name]={policy_version=3,force_index=index,
                ownership_key=key,ownership_kind="transported-v3",value=false}}}}
          end
          -- Public policy-v1 retained only its exact managed tuple, a true
          -- disable marker, and (in the later 09eb cohort) an optional
          -- visibility boolean.  This helper is intentionally not a full
          -- old-engine model.
          function schema1(index, entries)
            local old = {policy_version = 1, managed_technologies = {},
              disabled_by_cap = {[index] = {}}, unowned_disabled_by_cap = {[index] = {}},
              unique = {keep = true}}
            for _, entry in ipairs(entries) do
              old.managed_technologies[entry.name] = {source = entry.source,
                operation = entry.operation, setting = entry.setting,
                selected = entry.selected or 2}
              if entry.disabled ~= false then old.disabled_by_cap[index][entry.name] = true end
              if entry.visibility ~= nil then
                old.visibility_by_cap = old.visibility_by_cap or {}
                old.visibility_by_cap[index] = old.visibility_by_cap[index] or {}
                old.visibility_by_cap[index][entry.name] = entry.visibility
              end
            end
            return old
          end
          -- Exact published F200 4.7.20002 maximum-level controller shape
          -- for its generated gear stream.  Its V3 policy was settings-derived
          -- because the 2.0 target did not carry the later finalizer binding.
          function f200_gear_legacy(index, cap)
            local name, setting = gear_name, "ips-max-level-research_gears"
            local source, operation = "generated-stream", "runtime-settings-transport"
            local kind = "settings-derived-v3"
            local key = table.concat({"nil", setting, source, operation}, "\\0")
            return {policy_version = 3, unique = {keep = true},
              managed_technologies = {[name] = {setting = setting,
                source = source, operation = operation, policy_transport = kind,
                ownership_kind = kind, legacy = false, selected = cap,
                native_finite_stage = false}},
              disabled_by_cap = {[index] = {[name] = {policy_version = 3, force_index = index,
                cap = cap, ownership_key = key,
                ownership_kind = kind, enabled_before_cap = true}}},
              visibility_by_cap = {[index] = {[name] = {policy_version = 3, force_index = index,
                ownership_key = key, ownership_kind = kind, value = false}}},
              unowned_disabled_by_cap = {[index] = {}}
            }
          end
          -- The same published F200 controller recorded a settings-derived
          -- V3 ownership row for either one of the two exact native worker
          -- tails. Runtime still has to revalidate its current .65 effect.
          function f200_worker_legacy(index, cap, name)
            name = name or "worker-robots-speed-6"
            local setting = "mir-max-level-worker-robots-speed"
            local source, operation = "native-owner", "native-owner-cap"
            local kind = "settings-derived-v3"
            local key = table.concat({"nil", setting, source, operation}, "\\0")
            return {policy_version = 3, unique = {keep = true},
              managed_technologies = {[name] = {setting = setting,
                source = source, operation = operation, policy_transport = kind,
                ownership_kind = kind, legacy = false, selected = cap,
                native_finite_stage = false}},
              disabled_by_cap = {[index] = {[name] = {policy_version = 3, force_index = index,
                cap = cap, ownership_key = key,
                ownership_kind = kind, enabled_before_cap = true}}},
              visibility_by_cap = {[index] = {[name] = {policy_version = 3, force_index = index,
                ownership_key = key, ownership_kind = kind, value = false}}},
              unowned_disabled_by_cap = {[index] = {}}
            }
          end
          function boot(forces, old, current, options)
            options = options or {}
            script = {active_mods = options.active_mods or {}}
            storage = {mir = {maximum_level_control = old, unrelated = {keep = true}},
              mir_caps = current}
            game = {forces = forces}
            mods = options.active_mods or {}
            local target = require("platform.target")
            if options.target_id == "f200" then
              target.id, target.factorio_version, target.minimum_base = "f200", "2.0", "2.0.77"
              target.distribution_version, target.cargo_research = "5.0.20000", false
              target.recipe_probability, target.receiver_limits = "probability", false
              target.productivity_ignores_stats = true
            else
              target.id, target.factorio_version, target.minimum_base = "f210", "2.1", "2.1.23"
              target.distribution_version, target.cargo_research = "5.0.21000", true
              target.recipe_probability, target.receiver_limits = "independent_probability", true
              target.productivity_ignores_stats = false
            end
            package.loaded["research.catalogue"] = nil
            package.loaded["runtime.catalogue"] = nil
            package.loaded["research.settings"] = nil
            -- Include the selected profile's real defaults for runtime-only
            -- rows. The historical controls below retain their explicit inputs.
            local streams = require("research.settings").resolve({}).streams
            for _, row in ipairs(require("research.catalogue").declared()) do
              local value = {enabled = options.enabled ~= false, max_level = options.limit or 0}
              if row.productivity_ceiling ~= nil then
                value.effect_percent = 2
                prototypes = prototypes or {recipe={}}
                for _, name in ipairs(row.productivity_recipes) do
                  prototypes.recipe[name] = {maximum_productivity=3}
                end
              end
              if row.family == "research_agricultural_growth_speed" and options.agriculture then
                value = options.agriculture
              elseif row.family == "research_spoilage_preservation" and options.spoilage then
                value = options.spoilage
              end
              streams[row.family] = value
            end
            package.loaded["runtime.configuration"] = {
              enabled = options.enabled ~= false, max_level = options.limit or 0,
              worker_robots_speed_max_level = options.worker_limit or 0,
              streams = streams,
              agricultural_growth_speed = options.agriculture,
              spoilage_preservation = options.spoilage}
            package.loaded["runtime.lifecycle"] = nil
            lifecycle = require("runtime.lifecycle")
          end
          function f200_to_f210_event(old_version, new_version)
            return {mod_changes = {['more-infinite-research'] = {
              old_version = old_version or "4.7.20003", new_version = new_version or "5.0.21000"}}}
          end
        ''')

    def test_k2_historical_worker_right_is_bound_to_the_admitted_native_effect(self):
        self.lua.execute('''
          local name = "worker-robots-speed-7"
          local k2 = {Krastorio2 = "2.1.4", ['Krastorio2-spaced-out'] = "2.0.19",
            Krastorio2Assets = "2.1.0", ['k2so-assets'] = "1.0.7", ['space-age'] = "2.1.23"}
          local native = worker(name)
          native.level, native.prototype.effects[1].modifier = 9, .6
          local f = force(7, {[name] = native})
          local old = legacy({name}, {7})
          old.managed_technologies[name].selected = 8
          old.disabled_by_cap[7][name].cap = 8
          boot({[7] = f}, old, nil, {active_mods = k2, worker_limit = 8})
          lifecycle.on_configuration_changed()
          assert(not native.enabled and native.visible_when_disabled)
          assert(storage.mir_caps.owned_disabled[7][name].worker_effect_modifier == .6)
          assert(old.disabled_by_cap[7][name].enabled_before_cap
            and old.visibility_by_cap[7][name].value == false)
          local saved = storage.mir_caps
          boot({[7] = f}, old, saved, {active_mods = k2, worker_limit = 0})
          lifecycle.on_configuration_changed()
          assert(native.enabled and not native.visible_when_disabled and native.level == 9)
          assert(native.prototype.effects[1].modifier == .6)
          assert(storage.mir_caps.legacy_caps_checked and next(storage.mir_caps.owned_disabled) == nil)
          native.enabled = false
          lifecycle.on_configuration_changed()
          assert(not native.enabled, "old K2 rights were imported twice")
        ''')

    def test_fresh_unlimited_config_and_load_do_not_allocate_or_use_game(self):
        self.lua.execute('''
          boot({}, nil)
          lifecycle.on_configuration_changed()
          assert(storage.mir_caps == nil)
          local before = storage.mir
          game = setmetatable({}, {__index = function() error("game used on load") end})
          lifecycle.on_load()
          assert(storage.mir == before and storage.mir_caps == nil)
        ''')

    def test_owned_and_foreign_restoration_keep_old_bucket_unchanged(self):
        self.lua.execute('''
          local owned, foreign = technology(gear_name), technology(gear_name)
          local old = legacy({gear_name}, {1, 2})
          old.disabled_by_cap[2][gear_name] = nil
          boot({[1] = force(1, {[gear_name] = owned}),
            [2] = force(2, {[gear_name] = foreign})}, old)
          lifecycle.on_configuration_changed()
          assert(owned.enabled and not owned.visible_when_disabled and owned.level == 3)
          assert(not foreign.enabled and not foreign.visible_when_disabled and foreign.level == 3)
          assert(storage.mir.maximum_level_control == old and old.unique.keep)
          assert(old.disabled_by_cap[1][gear_name].enabled_before_cap)
          assert(old.visibility_by_cap[2][gear_name].value == false)
          assert(storage.mir.unrelated.keep and storage.mir_caps.legacy_caps_checked == true)
          assert(next(storage.mir_caps.owned_disabled) == nil)
        ''')

    def test_f200_settings_derived_gear_right_restores_only_on_the_f200_catalogue(self):
        self.lua.execute('''
          local player, foreign = technology(gear_name), technology(gear_name)
          player.level, player.researched = 3, false
          player.enabled, player.visible_when_disabled = false, true
          foreign.level, foreign.researched = 3, false
          foreign.enabled, foreign.visible_when_disabled = false, false
          local player_force = force(1, {[gear_name] = player})
          player_force.research_queue, player_force.current_research, player_force.research_progress = {player}, player, .42
          local foreign_force = force(2, {[gear_name] = foreign})
          local old = f200_gear_legacy(1, 2)
          boot({[1] = player_force, [2] = foreign_force}, old, nil,
            {target_id = "f200", limit = 40})
          local binding, generated = nil, 0
          for _, row in ipairs(require("research.catalogue").declared()) do
            if row.ownership_kind == "authored_generated" then
              generated = generated + 1
              local f200_binding = row.legacy_binding
              assert(f200_binding and (f200_binding.source == "generated-stream"
                or f200_binding.source == "base-continuation")
                and f200_binding.operation == "runtime-settings-transport"
                and f200_binding.target == "f200"
                and f200_binding.policy_transport == "settings-derived-v3"
                and f200_binding.ownership_kind == "settings-derived-v3",
                "an F200 generated declaration gained a non-published cap identity")
            end
            if row.id == gear_name then binding = row.legacy_binding end
          end
          assert(generated > 1, "F200 control parse did not retain its named generated catalogue")
          assert(binding and binding.source == "generated-stream"
            and binding.operation == "runtime-settings-transport" and binding.target == "f200"
            and binding.policy_transport == "settings-derived-v3"
            and binding.ownership_kind == "settings-derived-v3")
          local limits = lifecycle.cap_limits(player_force)
          assert(limits[gear_name] == 40, "F200 current cap was not the configured successor value")
          lifecycle.on_configuration_changed()
          assert(player.level == 3 and player.researched == false
            and player.enabled and not player.visible_when_disabled,
            "F200 owned cap relaxation changed earned state or missed restoration")
          assert(player_force.research_queue[1] == player and player_force.current_research == player
            and player_force.research_progress == .42,
            "F200 owned cap relaxation changed a valid queued level or progress")
          assert(not foreign.enabled and not foreign.visible_when_disabled and foreign.level == 3,
            "F200 restoration claimed the foreign force's disablement")
          assert(storage.mir_caps.legacy_caps_checked and next(storage.mir_caps.owned_disabled) == nil
            and old.unique.keep and old.disabled_by_cap[1][gear_name].cap == 2,
            "F200 import changed predecessor evidence or left stale ownership")

          -- The same old bucket is not a valid predecessor on ordinary F210,
          -- where the current named gear declaration has transported `emit`
          -- identity.  A direct cross-engine event is required separately.
          local f210 = technology(gear_name)
          f210.level, f210.enabled, f210.visible_when_disabled = 3, false, true
          local f210_force = force(1, {[gear_name] = f210})
          boot({[1] = f210_force}, old, nil, {target_id = "f210", limit = 40})
          lifecycle.on_configuration_changed()
          assert(not f210.enabled and f210.visible_when_disabled
            and storage.mir_caps.legacy_caps_checked
            and storage.mir_caps.owned_disabled[1] == nil,
            "F210 accepted an F200 settings-derived restoration right")
        ''')

    def test_f200_hop_map_is_built_only_for_its_first_exact_configuration(self):
        self.lua.execute('''
          local legacy = require("runtime.legacy_caps")
          local construct, calls = legacy.f200_direct_hop_allowlist, 0
          legacy.f200_direct_hop_allowlist = function(...)
            calls = calls + 1
            return construct(...)
          end
          boot({}, nil, nil, {target_id = "f210"})
          assert(calls == 0, "ordinary F210 parsing constructed a predecessor map")
          lifecycle.on_configuration_changed()
          assert(calls == 0, "fresh F210 configuration constructed a predecessor map")

          local old = f200_gear_legacy(1, 2)
          local function predecessor()
            local item = technology(gear_name)
            item.level, item.enabled, item.visible_when_disabled = 3, false, true
            boot({[1] = force(1, {[gear_name] = item})}, old, nil,
              {target_id = "f210", limit = 40})
          end
          predecessor()
          assert(calls == 0)
          lifecycle.on_configuration_changed()
          assert(calls == 0, "unproven F210 configuration constructed a predecessor map")
          predecessor()
          lifecycle.on_configuration_changed(f200_to_f210_event())
          assert(calls == 1, "exact F200 transition did not construct its one predecessor map")
          lifecycle.on_configuration_changed(f200_to_f210_event())
          assert(calls == 1, "completed F200 import reconstructed its predecessor map")
        ''')

    def test_direct_f200_to_f210_event_restores_only_the_proven_owned_right(self):
        self.lua.execute('''
          local player, foreign = technology(gear_name), technology(gear_name)
          player.level, player.researched = 3, false
          player.enabled, player.visible_when_disabled = false, true
          foreign.level, foreign.researched = 3, false
          foreign.enabled, foreign.visible_when_disabled = false, false
          local player_force = force(1, {[gear_name] = player})
          player_force.research_queue, player_force.current_research, player_force.research_progress =
            {player}, player, .42
          local foreign_force = force(2, {[gear_name] = foreign})
          local old = f200_gear_legacy(1, 2)
          boot({[1] = player_force, [2] = foreign_force}, old, nil,
            {target_id = "f210", limit = 40})
          lifecycle.on_configuration_changed(f200_to_f210_event())
          assert(player.enabled and not player.visible_when_disabled and player.level == 3
            and player.researched == false, "exact direct F200 event missed its owned cap restoration")
          assert(player_force.research_queue[1] == player and player_force.current_research == player
            and player_force.research_progress == .42,
            "direct F200 restoration rewrote a valid queue or progress")
          assert(not foreign.enabled and not foreign.visible_when_disabled and foreign.level == 3,
            "direct F200 restoration claimed the foreign force's disablement")
          assert(storage.mir_caps.legacy_caps_checked and next(storage.mir_caps.owned_disabled) == nil
            and old.disabled_by_cap[1][gear_name].enabled_before_cap,
            "direct F200 restoration changed predecessor evidence or kept ownership")

          -- Current MIR5 ownership, including a tombstone, remains ahead of
          -- the exceptional predecessor reader.
          local retained = technology(gear_name)
          retained.level, retained.enabled, retained.visible_when_disabled = 3, false, true
          local current = {schema = 1, owned_disabled = {[1] = {[gear_name] = false}}}
          boot({[1] = force(1, {[gear_name] = retained})}, old, current,
            {target_id = "f210", limit = 40})
          lifecycle.on_configuration_changed(f200_to_f210_event())
          assert(not retained.enabled and retained.visible_when_disabled
            and current.owned_disabled[1][gear_name] == false and current.legacy_caps_checked,
            "direct F200 import displaced an existing MIR5 ownership decision")
        ''')

    def test_live_enabled_v3_first_off_write_retains_only_newly_imported_cap_right(self):
        self.lua.execute('''
          -- R10 observes this exact boundary: the protected V3 row has a
          -- positive disable proof and visibility value=true, while the live
          -- player technology is enabled even though its authored prototype
          -- is disabled.  MIR makes the first force-level true -> false write.
          local function exercise(label, target_id, event, old)
            local player, foreign = technology(gear_name), technology(gear_name)
            player.level, player.researched, player.saved_progress = 3, false, .27
            player.enabled, player.visible_when_disabled, player.prototype.enabled = true, true, false
            foreign.level, foreign.researched, foreign.saved_progress = 3, false, .27
            foreign.enabled, foreign.visible_when_disabled, foreign.prototype.enabled = false, true, false
            local player_force = force(1, {[gear_name] = player})
            local foreign_force = force(2, {[gear_name] = foreign})
            old = old or f200_gear_legacy(1, 2)
            old.visibility_by_cap[1][gear_name].value = true
            boot({[1] = player_force, [2] = foreign_force}, old, nil,
              {target_id = target_id, enabled = false, limit = 2})
            lifecycle.on_configuration_changed(event)
            local saved, owned = storage.mir_caps, storage.mir_caps.owned_disabled[1][gear_name]
            assert(saved.legacy_caps_checked and owned.disabled == true
              and owned.visible_when_disabled == true,
              label .. " did not retain the observed MIR first-off write")
            assert(not player.enabled and player.visible_when_disabled and player.level == 3
              and player.researched == false and player.saved_progress == .27,
              label .. " changed player earned or saved state during first-off capture")
            assert(not foreign.enabled and foreign.visible_when_disabled and foreign.level == 3
              and foreign.researched == false and foreign.saved_progress == .27,
              label .. " claimed the independently disabled foreign force")
            assert(old.disabled_by_cap[1][gear_name].enabled_before_cap
              and old.visibility_by_cap[1][gear_name].value == true and old.unique.keep,
              label .. " altered its exact predecessor evidence")

            -- A cold parse/load and repeated disabled configuration has no
            -- import opportunity. The durable row, not a callback-local
            -- signal, must remain the same exact two-field ownership row.
            local retained = owned
            boot({[1] = player_force, [2] = foreign_force}, old, saved,
              {target_id = target_id, enabled = false, limit = 2})
            lifecycle.on_load()
            lifecycle.on_configuration_changed()
            assert(storage.mir_caps == saved and saved.owned_disabled[1][gear_name] == retained
              and retained.disabled == true and retained.visible_when_disabled == true,
              label .. " lost its one-time first-off ownership across reload")
            for key in pairs(retained) do
              assert(key == "disabled" or key == "visible_when_disabled",
                label .. " persisted callback-local import state")
            end

            -- Prototype admission resumes only after the first-off record is
            -- persisted; finite current settings are deliberately relaxed.
            player.prototype.enabled, foreign.prototype.enabled = true, true
            boot({[1] = player_force, [2] = foreign_force}, old, saved,
              {target_id = target_id, enabled = true, limit = 40})
            lifecycle.on_configuration_changed()
            assert(player.enabled and player.visible_when_disabled and player.level == 3
              and player.researched == false and player.saved_progress == .27,
              label .. " did not restore its proven cap right after re-admission")
            assert(not foreign.enabled and foreign.visible_when_disabled and foreign.level == 3
              and foreign.researched == false and foreign.saved_progress == .27,
              label .. " restored a foreign force after re-admission")
            assert(saved.legacy_caps_checked and next(saved.owned_disabled) == nil,
              label .. " reread legacy state or retained stale cap ownership")
          end

          exercise("same-engine F200", "f200", nil)
          exercise("exact F200-to-F210", "f210", f200_to_f210_event())
          exercise("ordinary transported F210", "f210", nil, legacy({gear_name}, {1}))
        ''')

    def test_live_enabled_v3_first_off_never_upgrades_current_or_unproven_right(self):
        self.lua.execute('''
          local function assert_no_right(label, old, current)
            local item = technology(gear_name)
            item.level, item.researched, item.saved_progress = 3, false, .27
            item.enabled, item.visible_when_disabled, item.prototype.enabled = true, true, false
            local f = force(1, {[gear_name] = item})
            boot({[1] = f}, old, current, {target_id = "f210", enabled = false, limit = 2})
            lifecycle.on_configuration_changed(f200_to_f210_event())
            local saved = storage.mir_caps
            local record = saved.owned_disabled[1] and saved.owned_disabled[1][gear_name]
            assert(not item.enabled and item.visible_when_disabled and item.level == 3
              and item.researched == false and item.saved_progress == .27,
              label .. " changed live state before re-admission")
            assert(type(record) ~= "table" or record.disabled ~= true,
              label .. " gained a fresh MIR enablement right")

            item.prototype.enabled = true
            boot({[1] = f}, old, saved, {target_id = "f210", enabled = true, limit = 40})
            lifecycle.on_configuration_changed()
            assert(not item.enabled and item.visible_when_disabled and item.level == 3
              and item.researched == false and item.saved_progress == .27,
              label .. " restored without a newly imported positive V3 proof")
            assert(saved.legacy_caps_checked and saved.owned_disabled[1] == nil,
              label .. " reread legacy state after its one-time decision")
          end

          local current_negative = {schema = 1, owned_disabled = {
            [1] = {[gear_name] = {disabled = false, visible_when_disabled = true}}}}
          assert_no_right("current disabled=false", f200_gear_legacy(1, 2), current_negative)

          local current_visibility_only = {schema = 1, owned_disabled = {
            [1] = {[gear_name] = {visible_when_disabled = true}}}}
          assert_no_right("current visibility-only", f200_gear_legacy(1, 2), current_visibility_only)

          local missing = f200_gear_legacy(1, 2)
          missing.visibility_by_cap[1][gear_name].value = true
          missing.disabled_by_cap[1][gear_name] = nil
          assert_no_right("missing V3 disable proof", missing, nil)

          local corrupt = f200_gear_legacy(1, 2)
          corrupt.visibility_by_cap[1][gear_name].value = true
          corrupt.disabled_by_cap[1][gear_name].enabled_before_cap = false
          assert_no_right("corrupt V3 disable proof", corrupt, nil)

          local unowned = f200_gear_legacy(1, 2)
          unowned.visibility_by_cap[1][gear_name].value = true
          unowned.unowned_disabled_by_cap[1][gear_name] = true
          assert_no_right("unowned V3 disable proof", unowned, nil)
        ''')

    def test_earlier_published_f200_v3_hops_keep_regular_f210_reader_and_boundaries(self):
        self.lua.execute('''
          -- Archive inspection establishes these as the published F200 V3
          -- controller versions: 5d covers 4.2rc/stable through 4.4.1 and
          -- 48 covers 4.4.2 through 4.6.  They use the same settings-derived
          -- source tuple, but cannot be admitted by an unbounded old-version
          -- prefix or by the ordinary F210 transported reader alone.
          local published = {
            "4.2.20000", "4.2.20001", "4.2.20002", "4.3.20000",
            "4.4.20000", "4.4.20001", "4.4.20002",
            "4.5.20000", "4.5.20001", "4.5.20002", "4.6.20000"
          }
          for index, version in ipairs(published) do
            local item = technology(gear_name)
            item.level, item.researched = 3, false
            item.enabled, item.visible_when_disabled = false, true
            local source = f200_gear_legacy(index, 2)
            boot({[index] = force(index, {[gear_name] = item})}, source, nil,
              {target_id = "f210", limit = 40})
            lifecycle.on_configuration_changed(f200_to_f210_event(version))
            assert(item.enabled and not item.visible_when_disabled
              and item.level == 3 and item.researched == false
              and storage.mir_caps.legacy_caps_checked
              and storage.mir_caps.owned_disabled[index] == nil,
              "published F200 V3 hop was not restored: " .. version)
            assert(source.disabled_by_cap[index][gear_name].enabled_before_cap
              and source.visibility_by_cap[index][gear_name].value == false,
              "published F200 V3 source evidence was altered: " .. version)
          end

          -- This synthetic collision does not represent the published F210
          -- archive, whose exact metadata is4.2.21000. Its normal
          -- transported record must continue through the ordinary reader when
          -- the event has that colliding version, rather than being consumed
          -- only as an F200 predecessor.
          local f210 = technology(gear_name)
          f210.level, f210.researched = 3, false
          f210.enabled, f210.visible_when_disabled = false, true
          local transported = legacy({gear_name}, {80})
          boot({[80] = force(80, {[gear_name] = f210})}, transported, nil,
            {target_id = "f210", limit = 40})
          lifecycle.on_configuration_changed(f200_to_f210_event("4.2.20000"))
          assert(f210.enabled and not f210.visible_when_disabled
            and storage.mir_caps.legacy_caps_checked and next(storage.mir_caps.owned_disabled) == nil,
            "colliding F210 V3 record lost its ordinary transported reader")

          -- Neither the already-published V1 4.1 F200 version nor absent
          -- patch codecs can select the extra settings-derived V3 bridge.
          for index, version in ipairs({"4.1.20000", "4.2.20003", "4.4.20003", "4.8.20000"}) do
            local item = technology(gear_name)
            item.enabled, item.visible_when_disabled = false, true
            local source = f200_gear_legacy(index, 2)
            boot({[index] = force(index, {[gear_name] = item})}, source, nil,
              {target_id = "f210", limit = 40})
            lifecycle.on_configuration_changed(f200_to_f210_event(version))
            assert(not item.enabled and item.visible_when_disabled
              and storage.mir_caps.legacy_caps_checked
              and storage.mir_caps.owned_disabled[index] == nil,
              "unpublished or non-V3 F200 codec gained a bridge: " .. version)
          end
        ''')

    def test_442_f200_worker_hop_keeps_current_and_foreign_boundaries(self):
        self.lua.execute('''
          local name = "worker-robots-speed-6"
          local player, foreign = worker(name), worker(name)
          player.level, player.researched = 3, false
          player.enabled, player.visible_when_disabled = false, true
          foreign.level, foreign.researched = 3, false
          foreign.enabled, foreign.visible_when_disabled = false, false
          local player_force = force(1, {[name] = player})
          player_force.research_queue, player_force.current_research, player_force.research_progress =
            {player}, player, .42
          local source = f200_worker_legacy(1, 2, name)
          boot({[1] = player_force, [2] = force(2, {[name] = foreign})}, source, nil,
            {target_id = "f210", worker_limit = 40})
          lifecycle.on_configuration_changed(f200_to_f210_event("4.4.20002"))
          assert(player.enabled and not player.visible_when_disabled and player.level == 3
            and player_force.research_queue[1] == player and player_force.current_research == player
            and player_force.research_progress == .42
            and not foreign.enabled and not foreign.visible_when_disabled
            and storage.mir_caps.legacy_caps_checked and next(storage.mir_caps.owned_disabled) == nil,
            "published 4.4.20002 worker hop changed earned, queue, or foreign state")

          -- A current MIR5 decision wins even for this earlier direct-hop
          -- predecessor; the exceptional reader cannot overwrite a tombstone.
          local retained = worker(name)
          retained.enabled, retained.visible_when_disabled = false, true
          local current = {schema = 1, owned_disabled = {[1] = {[name] = false}}}
          boot({[1] = force(1, {[name] = retained})}, source, current,
            {target_id = "f210", worker_limit = 40})
          lifecycle.on_configuration_changed(f200_to_f210_event("4.4.20002"))
          assert(not retained.enabled and retained.visible_when_disabled
            and current.owned_disabled[1][name] == false and current.legacy_caps_checked,
            "earlier worker predecessor displaced current MIR5 ownership")

          local invalid = worker(name)
          invalid.enabled, invalid.visible_when_disabled = false, true
          invalid.prototype.effects[1].modifier = .66
          boot({[3] = force(3, {[name] = invalid})}, f200_worker_legacy(3, 2, name), nil,
            {target_id = "f210", worker_limit = 40})
          lifecycle.on_configuration_changed(f200_to_f210_event("4.4.20002"))
          assert(not invalid.enabled and invalid.visible_when_disabled
            and storage.mir_caps.legacy_caps_checked and storage.mir_caps.owned_disabled[3] == nil,
            "earlier worker predecessor bypassed current native-owner admission")
        ''')

    def test_47_f200_worker_hop_keeps_current_false_tombstone(self):
        self.lua.execute('''
          -- The existing 4.7 bridge has the same current-MIR5 precedence
          -- boundary as the newly admitted 4.4.2 worker predecessor. A
          -- literal false is a durable current decision, not a malformed row
          -- to discard before either exceptional reader observes it.
          local name = "worker-robots-speed-6"
          local retained = worker(name)
          retained.enabled, retained.visible_when_disabled = false, true
          local current = {schema = 1, owned_disabled = {[1] = {[name] = false}}}
          boot({[1] = force(1, {[name] = retained})}, f200_worker_legacy(1, 2, name), current,
            {target_id = "f210", worker_limit = 40})
          lifecycle.on_configuration_changed(f200_to_f210_event("4.7.20003"))
          assert(not retained.enabled and retained.visible_when_disabled
            and current.owned_disabled[1][name] == false and current.legacy_caps_checked,
            "4.7 worker predecessor displaced a current MIR5 false tombstone")
        ''')

    def test_f200_to_f210_bridge_refuses_missing_wrong_or_malformed_event(self):
        self.lua.execute('''
          local old = f200_gear_legacy(1, 2)
          local function refused(event, index)
            local item = technology(gear_name)
            item.level, item.enabled, item.visible_when_disabled = 3, false, true
            boot({[1] = force(1, {[gear_name] = item})}, old, nil,
              {target_id = "f210", limit = 40})
            lifecycle.on_configuration_changed(event)
            assert(not item.enabled and item.visible_when_disabled
              and storage.mir_caps.legacy_caps_checked and storage.mir_caps.owned_disabled[1] == nil,
              "F210 bridge admitted non-exact event " .. index)
          end
          refused(nil, 1)
          refused(f200_to_f210_event("4.7.21003", "5.0.21000"), 2)
          refused(f200_to_f210_event("4.7.20003", "5.0.21001"), 3)
          refused({mod_changes = {['more-infinite-research'] = {
            old_version = "4.7.20003", new_version = false}}}, 4)
          refused({mod_changes = {['more-infinite-research'] = false}}, 5)
        ''')

    def test_f200_to_f210_bridge_revalidates_the_current_native_worker_tail(self):
        self.lua.execute('''
          local name = "worker-robots-speed-6"
          local invalid = worker(name)
          invalid.level, invalid.researched = 3, false
          invalid.enabled, invalid.visible_when_disabled = false, true
          invalid.prototype.effects[1].modifier = .66
          local old = f200_worker_legacy(1, 2, name)
          boot({[1] = force(1, {[name] = invalid})}, old, nil,
            {target_id = "f210", worker_limit = 40})
          lifecycle.on_configuration_changed(f200_to_f210_event())
          assert(not invalid.enabled and invalid.visible_when_disabled and invalid.level == 3
            and storage.mir_caps.legacy_caps_checked and storage.mir_caps.owned_disabled[1] == nil,
            "direct F200 bridge accepted a mismatched current F210 native worker")
        ''')

    def test_disabled_f200_family_defers_a_proven_cap_right_until_reenabled_and_relaxed(self):
        self.lua.execute('''
          local item = technology(gear_name)
          item.enabled, item.visible_when_disabled, item.prototype.enabled = false, true, false
          local f, old = force(1, {[gear_name] = item}), f200_gear_legacy(1, 2)

          -- The disabled startup setting produces a retained, disabled data
          -- prototype. The prior V3 row proves MIR, rather than a foreign
          -- actor, performed the force-level disablement.
          boot({[1] = f}, old, nil, {target_id = "f200", enabled = false, limit = 2})
          lifecycle.on_configuration_changed()
          local saved = storage.mir_caps
          local retained = saved.owned_disabled[1][gear_name]
          assert(saved.legacy_caps_checked and retained.disabled
            and retained.visible_when_disabled == false)
          assert(not item.enabled and item.visible_when_disabled and item.prototype.enabled == false
            and old.disabled_by_cap[1][gear_name].enabled_before_cap)

          -- Re-enabling the family alone must retain the proven disablement
          -- while its configured cap remains below the earned level.
          item.prototype.enabled = true
          boot({[1] = f}, old, saved, {target_id = "f200", enabled = true, limit = 2})
          lifecycle.on_configuration_changed()
          assert(not item.enabled and item.visible_when_disabled
            and saved.owned_disabled[1][gear_name].disabled)

          boot({[1] = f}, old, saved, {target_id = "f200", enabled = true, limit = 40})
          lifecycle.on_configuration_changed()
          assert(item.enabled and not item.visible_when_disabled and item.level == 3
            and saved.legacy_caps_checked and next(saved.owned_disabled) == nil)
        ''')

    def test_first_live_enabled_v3_import_retains_its_new_finite_cap_write(self):
        self.lua.execute('''
          local function check(target, event, transported)
            local item = technology(gear_name)
            item.enabled, item.prototype.enabled, item.saved_progress = true, true, .27
            local f = force(1, {[gear_name] = item})
            local old = transported and legacy({gear_name}, {1}) or f200_gear_legacy(1, 2)
            old.visibility_by_cap[1][gear_name].value = true
            boot({[1] = f}, old, nil, {target_id = target, enabled = true, limit = 2})
            lifecycle.on_configuration_changed(event)
            local saved = storage.mir_caps
            assert(not item.enabled and saved.owned_disabled[1][gear_name].disabled == true,
              "the first exact positive V3 import lost its new finite-cap disablement right")
            assert(item.level == 3 and not item.researched and item.saved_progress == .27)
            -- A cold load must reconstruct subscriptions without replaying
            -- the transient proof or altering its durable positive result.
            lifecycle.on_load()
            assert(saved.owned_disabled[1][gear_name].disabled == true and not item.enabled)
            boot({[1] = f}, old, saved, {target_id = target, enabled = true, limit = 40})
            lifecycle.on_configuration_changed()
            assert(item.enabled and item.visible_when_disabled and item.level == 3
              and not item.researched and item.saved_progress == .27
              and saved.legacy_caps_checked and next(saved.owned_disabled) == nil,
              "relaxation failed to restore the exact newly owned finite-cap write")
          end
          check("f200", nil, false)
          check("f210", f200_to_f210_event(), false)
          check("f210", nil, true)
        ''')

    def test_first_live_enabled_worker_v3_import_retains_only_its_own_cap_write(self):
        self.lua.execute('''
          local name = "worker-robots-speed-6"
          local item, foreign = worker(name), worker(name)
          item.level, item.enabled, item.saved_progress = 7, true, .27
          foreign.level, foreign.enabled, foreign.saved_progress = 7, false, .19
          local probe = technology("braking-force-1")
          local f = force(1, {[name] = item, [probe.name] = probe})
          f.research_queue, f.current_research, f.research_progress = {probe}, probe, .42
          local other = force(2, {[name] = foreign})
          local old = f200_worker_legacy(1, 6, name)
          boot({[1] = f, [2] = other}, old, nil, {target_id = "f210", worker_limit = 6})
          lifecycle.on_configuration_changed(f200_to_f210_event("4.4.20002"))
          local saved = storage.mir_caps
          assert(not item.enabled and saved.owned_disabled[1][name].disabled == true
            and saved.owned_disabled[1][name].worker_effect_modifier == .65,
            "the exact admitted native worker lost its newly written cap right")
          assert(not foreign.enabled and saved.owned_disabled[2][name].disabled == false)
          boot({[1] = f, [2] = other}, old, saved, {target_id = "f210", worker_limit = 40})
          lifecycle.on_configuration_changed()
          assert(item.enabled and item.level == 7 and not item.researched and item.saved_progress == .27
            and f.research_queue[1] == probe and f.current_research == probe and f.research_progress == .42)
          assert(not foreign.enabled and foreign.level == 7 and foreign.saved_progress == .19
            and saved.legacy_caps_checked and next(saved.owned_disabled) == nil,
            "worker relaxation changed foreign rights, earned state or unrelated work")
        ''')

    def test_live_enabled_first_cap_never_promotes_existing_or_unproven_rows(self):
        self.lua.execute('''
          local function check(current, old, label)
            local item = technology(gear_name)
            item.enabled, item.prototype.enabled = true, true
            local f = force(1, {[gear_name] = item})
            boot({[1] = f}, old, current, {target_id = "f200", enabled = true, limit = 2})
            lifecycle.on_configuration_changed()
            local saved = storage.mir_caps
            assert(not item.enabled and saved.owned_disabled[1][gear_name].disabled == false,
              label .. " gained a positive right from an older import")
            boot({[1] = f}, old, saved, {target_id = "f200", enabled = true, limit = 40})
            lifecycle.on_configuration_changed()
            assert(not item.enabled and next(saved.owned_disabled) == nil,
              label .. " was incorrectly enabled after relaxation")
          end
          check({schema = 1, owned_disabled = {[1] = {[gear_name] =
            {disabled = false, visible_when_disabled = true}}}}, f200_gear_legacy(1, 2), "current negative")
          check({schema = 1, owned_disabled = {[1] = {[gear_name] =
            {visible_when_disabled = true}}}}, f200_gear_legacy(1, 2), "existing visibility-only")
          local missing = f200_gear_legacy(1, 2)
          missing.disabled_by_cap[1][gear_name] = nil
          check(nil, missing, "missing V3 positive proof")
          local unowned = f200_gear_legacy(1, 2)
          unowned.unowned_disabled_by_cap[1][gear_name] = true
          check(nil, unowned, "unowned V3 marker")
        ''')

    def test_disabled_f200_direct_hop_defers_the_exact_right_until_f210_reenable(self):
        self.lua.execute('''
          local item = technology(gear_name)
          item.enabled, item.visible_when_disabled, item.prototype.enabled = false, true, false
          local f, old = force(1, {[gear_name] = item}), f200_gear_legacy(1, 2)

          boot({[1] = f}, old, nil, {target_id = "f210", enabled = false, limit = 2})
          lifecycle.on_configuration_changed(f200_to_f210_event())
          local saved = storage.mir_caps
          assert(saved.legacy_caps_checked and saved.owned_disabled[1][gear_name].disabled
            and not item.enabled and item.prototype.enabled == false)

          item.prototype.enabled = true
          boot({[1] = f}, old, saved, {target_id = "f210", enabled = true, limit = 40})
          lifecycle.on_configuration_changed()
          assert(item.enabled and not item.visible_when_disabled and item.level == 3
            and saved.legacy_caps_checked and next(saved.owned_disabled) == nil)
        ''')

    def test_disabled_family_never_defers_a_missing_or_unowned_legacy_disablement(self):
        self.lua.execute('''
          local function assert_foreign_disablement_is_retained(old, label)
            local item = technology(gear_name)
            item.enabled, item.visible_when_disabled, item.prototype.enabled = false, true, false
            local f = force(1, {[gear_name] = item})
            boot({[1] = f}, old, nil, {target_id = "f200", enabled = false, limit = 2})
            lifecycle.on_configuration_changed()
            local saved = storage.mir_caps
            local record = saved.owned_disabled[1] and saved.owned_disabled[1][gear_name]
            assert(type(record) ~= "table" or record.disabled ~= true,
              label .. " gained a MIR enablement right while disabled")

            item.prototype.enabled = true
            boot({[1] = f}, old, saved, {target_id = "f200", enabled = true, limit = 40})
            lifecycle.on_configuration_changed()
            -- Visibility is independently owned by the validated old V3 row;
            -- only force enablement remains unavailable without the proof.
            assert(not item.enabled and not item.visible_when_disabled
              and saved.legacy_caps_checked and saved.owned_disabled[1] == nil,
              label .. " enabled a foreign or unproven disablement after re-enable")
          end

          local missing = f200_gear_legacy(1, 2)
          missing.disabled_by_cap[1][gear_name] = nil
          assert_foreign_disablement_is_retained(missing, "missing V3 disablement")

          local unowned = f200_gear_legacy(1, 2)
          unowned.unowned_disabled_by_cap[1][gear_name] = true
          assert_foreign_disablement_is_retained(unowned, "unowned V3 disablement")
        ''')

    def test_f200_mir5_finite_cap_ledger_restores_on_later_f210_relaxation(self):
        self.lua.execute('''
          local item = technology(gear_name)
          item.level, item.researched = 3, false
          item.enabled, item.visible_when_disabled = false, true
          local f = force(1, {[gear_name] = item})
          local old = f200_gear_legacy(1, 2)
          boot({[1] = f}, old, nil, {target_id = "f200", limit = 2})
          lifecycle.on_configuration_changed()
          local saved = storage.mir_caps
          assert(saved.legacy_caps_checked and saved.owned_disabled[1][gear_name].disabled
            and saved.owned_disabled[1][gear_name].visible_when_disabled == false
            and not item.enabled and item.visible_when_disabled,
            "F200 MIR5 finite cap did not retain its proven ownership ledger")

          -- This route does not reread the F200 bucket: it restores only the
          -- current MIR5 record after current F210 prototype admission.
          boot({[1] = f}, old, saved, {target_id = "f210", limit = 40})
          lifecycle.on_configuration_changed()
          assert(item.enabled and not item.visible_when_disabled and item.level == 3
            and item.researched == false and saved.legacy_caps_checked
            and next(saved.owned_disabled) == nil,
            "F200 MIR5 ownership ledger was not restored by its F210 successor")
          assert(old.disabled_by_cap[1][gear_name].enabled_before_cap
            and old.visibility_by_cap[1][gear_name].value == false,
            "later F210 reconciliation altered the F200 predecessor bucket")
        ''')

    def test_f200_settings_derived_worker_right_restores_only_the_exact_native_tail(self):
        self.lua.execute('''
          local name = "worker-robots-speed-6"
          local player, foreign = worker(name), worker(name)
          player.level, player.researched = 3, false
          player.enabled, player.visible_when_disabled = false, true
          foreign.level, foreign.researched = 3, false
          foreign.enabled, foreign.visible_when_disabled = false, false
          local player_force = force(1, {[name] = player})
          player_force.research_queue, player_force.current_research, player_force.research_progress =
            {player}, player, .42
          local foreign_force = force(2, {[name] = foreign})
          local old = f200_worker_legacy(1, 2, name)
          boot({[1] = player_force, [2] = foreign_force}, old, nil,
            {target_id = "f200", worker_limit = 40})
          assert(lifecycle.cap_limits(player_force)[name] == 40,
            "F200 current worker successor cap was not configured")
          lifecycle.on_configuration_changed()
          assert(player.level == 3 and not player.researched and player.enabled
            and not player.visible_when_disabled,
            "F200 worker restoration changed earned state or missed its owned disable")
          assert(player_force.research_queue[1] == player and player_force.current_research == player
            and player_force.research_progress == .42,
            "F200 worker restoration changed a valid queued level or progress")
          assert(not foreign.enabled and not foreign.visible_when_disabled and foreign.level == 3,
            "F200 worker restoration claimed a foreign disable")
          assert(storage.mir_caps.legacy_caps_checked and next(storage.mir_caps.owned_disabled) == nil
            and old.disabled_by_cap[1][name].cap == 2,
            "F200 worker import changed predecessor evidence or retained stale ownership")

          -- Native tuple validation remains ahead of persistence decoding. An
          -- old F200 row cannot restore a similar foreign worker effect.
          local invalid = worker(name)
          invalid.level, invalid.researched = 3, false
          invalid.enabled, invalid.visible_when_disabled = false, true
          invalid.prototype.effects[1].modifier = .66
          boot({[1] = force(1, {[name] = invalid})}, old, nil,
            {target_id = "f200", worker_limit = 40})
          lifecycle.on_configuration_changed()
          assert(not invalid.enabled and invalid.visible_when_disabled and invalid.level == 3
            and storage.mir_caps.legacy_caps_checked
            and storage.mir_caps.owned_disabled[1] == nil,
            "F200 worker import accepted a non-published native effect")
        ''')

    def test_schema1_f200_fallback_and_f210_planned_rows_preserve_owned_state_only(self):
        self.lua.execute('''
          -- The V1 09eb public controller's no-mod-data path used this exact
          -- F200 runtime-settings tuple.  The source cap is two; current F200
          -- first retains the earned level and later restores only its own
          -- disablement when the current cap is unlimited.
          local player, foreign = technology(gear_name), technology(gear_name)
          player.level, player.researched = 3, false
          player.enabled, player.visible_when_disabled = false, true
          foreign.level, foreign.researched = 3, false
          foreign.enabled, foreign.visible_when_disabled = false, false
          local player_force, foreign_force = force(1, {[gear_name] = player}), force(2, {[gear_name] = foreign})
          local old = schema1(1, {{name = gear_name, setting = "ips-max-level-research_gears",
            source = "generated-stream", operation = "runtime-settings-transport", selected = 2, visibility = false}})
          old.disabled_by_cap[2] = {[gear_name] = false}
          boot({[1] = player_force, [2] = foreign_force}, old, nil,
            {target_id = "f200", limit = 2})
          lifecycle.on_configuration_changed()
          local saved = storage.mir_caps
          assert(not player.enabled and player.visible_when_disabled
            and saved.owned_disabled[1][gear_name].disabled
            and saved.owned_disabled[1][gear_name].visible_when_disabled == false,
            "schema1 source cap did not retain its owned finite state")
          assert(not foreign.enabled and foreign.visible_when_disabled
            and saved.owned_disabled[2][gear_name].disabled == false,
            "schema1 false foreign marker gained an enablement right")

          player_force.research_queue, player_force.current_research, player_force.research_progress =
            {player}, player, .42
          boot({[1] = player_force, [2] = foreign_force}, old, saved,
            {target_id = "f200", limit = 0})
          lifecycle.on_configuration_changed()
          assert(player.enabled and not player.visible_when_disabled
            and player.level == 3 and player.researched == false
            and player_force.research_queue[1] == player and player_force.current_research == player
            and player_force.research_progress == .42,
            "schema1 cap relaxation changed owned earned state or progress")
          assert(not foreign.enabled and not foreign.visible_when_disabled and foreign.level == 3
            and saved.legacy_caps_checked and next(saved.owned_disabled) == nil,
            "schema1 cap relaxation restored a foreign false marker")
          assert(old.unique.keep and old.disabled_by_cap[1][gear_name] == true,
            "schema1 import changed predecessor evidence")

          -- F210's planned V1 tuple is independently admitted from the
          -- current authored generated row; no predecessor version label or
          -- F200 special event selects this reader.
          local planned = technology(gear_name)
          planned.level, planned.researched = 3, false
          planned.enabled, planned.visible_when_disabled = false, true
          local planned_old = schema1(3, {{name = gear_name, setting = "ips-max-level-research_gears",
            source = "generated-stream", operation = "emit", selected = 2, visibility = false}})
          boot({[3] = force(3, {[gear_name] = planned})}, planned_old, nil,
            {target_id = "f210", limit = 0})
          lifecycle.on_configuration_changed()
          assert(planned.enabled and not planned.visible_when_disabled and planned.level == 3
            and storage.mir_caps.legacy_caps_checked and next(storage.mir_caps.owned_disabled) == nil,
            "schema1 planned F210 tuple was not restored through current admission")
        ''')

    def test_schema1_base_continuation_optional_visibility_and_native_tail_boundary(self):
        self.lua.execute('''
          -- The compiled V1 continuation was an independently named emitted
          -- row.  A missing visibility map proves only the true disable
          -- marker, never a visibility restoration.
          local braking = technology("braking-force-8")
          braking.level, braking.researched = 3, false
          braking.enabled, braking.visible_when_disabled = false, false
          local continuation_old = schema1(51, {{name = braking.name,
            setting = "mir-max-level-braking-force", source = "base-continuation",
            operation = "emit_base_extension", selected = 2}})
          boot({[51] = force(51, {[braking.name] = braking})}, continuation_old, nil,
            {target_id = "f210", active_mods = {['space-age'] = '2.1.23'}, limit = 0})
          lifecycle.on_configuration_changed()
          assert(braking.enabled and not braking.visible_when_disabled and braking.level == 3
            and storage.mir_caps.legacy_caps_checked and next(storage.mir_caps.owned_disabled) == nil,
            "schema1 continuation changed an uncaptured visibility baseline")

          -- Schema1 never grants the later native-owner/worker-speed tail a
          -- right, even where current native preflight recognises the .65
          -- owner.  It remains disabled and no MIR5 row is persisted.
          local name, tail = "worker-robots-speed-6", worker("worker-robots-speed-6")
          tail.enabled, tail.visible_when_disabled = false, true
          local worker_old = schema1(7, {{name = name,
            setting = "mir-max-level-worker-robots-speed", source = "native-owner",
            operation = "native-owner-cap", selected = 2, visibility = false}})
          boot({[7] = force(7, {[name] = tail})}, worker_old, nil,
            {target_id = "f210", worker_limit = 0})
          lifecycle.on_configuration_changed()
          assert(not tail.enabled and tail.visible_when_disabled
            and storage.mir_caps.legacy_caps_checked and storage.mir_caps.owned_disabled[7] == nil,
            "schema1 granted a later native worker tail restoration right")
        ''')

    def test_schema1_f200_transport_tuple_maps_to_current_f210_emissions(self):
        self.lua.execute('''
          -- The public schema-1 F200 component persisted the same finite
          -- settings transport for both producer classes.  Current F210
          -- admission identifies their emitted forms as `emit` and
          -- `emit_base_extension`; the historical tuple must not be rejected
          -- merely because the successor has those current operation names.
          local gear, braking = technology(gear_name), technology("braking-force-8")
          gear.level, gear.researched = 3, false
          gear.enabled, gear.visible_when_disabled = false, true
          braking.level, braking.researched = 3, false
          braking.enabled, braking.visible_when_disabled = false, true
          local old = schema1(23, {
            {name = gear_name, setting = "ips-max-level-research_gears",
              source = "generated-stream", operation = "runtime-settings-transport",
              selected = 2, visibility = false},
            {name = braking.name, setting = "mir-max-level-braking-force",
              source = "base-continuation", operation = "runtime-settings-transport",
              selected = 2, visibility = false}
          })
          boot({[23] = force(23, {[gear.name] = gear, [braking.name] = braking})}, old, nil,
            {target_id = "f210", limit = 0})
          lifecycle.on_configuration_changed()
          assert(gear.enabled and not gear.visible_when_disabled
            and braking.enabled and not braking.visible_when_disabled
            and gear.level == 3 and braking.level == 3
            and storage.mir_caps.legacy_caps_checked
            and next(storage.mir_caps.owned_disabled) == nil,
            "schema1 F200 transport tuple did not restore current F210 emitted rows")
          assert(old.unique.keep
            and old.managed_technologies[gear.name].operation == "runtime-settings-transport"
            and old.managed_technologies[braking.name].operation == "runtime-settings-transport",
            "schema1 cross-hop altered predecessor tuple evidence")
        ''')

    def test_schema1_rejects_unadmitted_or_current_state_and_is_never_read_on_load(self):
        self.lua.execute('''
          local item = technology(gear_name)
          item.enabled, item.visible_when_disabled = false, true
          local old = schema1(1, {{name = gear_name, setting = "ips-max-level-research_gears",
            source = "generated-stream", operation = "emit", selected = 2, visibility = false}})
          boot({[1] = force(1, {[gear_name] = item})}, old)
          lifecycle.on_load()
          assert(storage.mir_caps == nil and not item.enabled and item.visible_when_disabled,
            "on_load imported a schema1 predecessor right")
          lifecycle.on_configuration_changed()
          assert(item.enabled and not item.visible_when_disabled and storage.mir_caps.legacy_caps_checked)

          local current_item = technology(gear_name)
          current_item.enabled, current_item.visible_when_disabled = false, true
          local current = {schema = 1, owned_disabled = {
            [1] = {[gear_name] = {disabled = false, visible_when_disabled = false}}}}
          boot({[1] = force(1, {[gear_name] = current_item})}, old, current)
          lifecycle.on_configuration_changed()
          assert(not current_item.enabled and not current_item.visible_when_disabled
            and current.legacy_caps_checked,
            "schema1 overwrote current MIR5 ownership")

          local disabled_prototype = technology(gear_name)
          disabled_prototype.enabled, disabled_prototype.visible_when_disabled = false, true
          disabled_prototype.prototype.enabled = false
          boot({[1] = force(1, {[gear_name] = disabled_prototype})}, old)
          lifecycle.on_configuration_changed()
          assert(not disabled_prototype.enabled and disabled_prototype.visible_when_disabled
            and storage.mir_caps.legacy_caps_checked and storage.mir_caps.owned_disabled[1] == nil,
            "schema1 imported a row without current prototype admission")

          local malformed = schema1(1, {{name = gear_name, setting = "ips-max-level-research_gears",
            source = "generated-stream", operation = "emit", selected = 2, visibility = false}})
          malformed.policy_version = 2
          local malformed_item = technology(gear_name)
          malformed_item.enabled, malformed_item.visible_when_disabled = false, true
          boot({[1] = force(1, {[gear_name] = malformed_item})}, malformed)
          lifecycle.on_configuration_changed()
          assert(not malformed_item.enabled and malformed_item.visible_when_disabled
            and storage.mir_caps.legacy_caps_checked,
            "an unknown schema gained schema1 restoration authority")
          malformed.policy_version = 1
          lifecycle.on_configuration_changed()
          assert(not malformed_item.enabled and malformed_item.visible_when_disabled,
            "one-time marker reread a repaired schema1 bucket")
        ''')

    def test_marker_survives_empty_map_and_prevents_later_reimport(self):
        self.lua.execute('''
          local item = technology(gear_name)
          local old = legacy({gear_name}, {1})
          local f = force(1, {[gear_name] = item})
          boot({[1] = f}, old)
          lifecycle.on_configuration_changed()
          local saved = storage.mir_caps
          assert(saved and saved.legacy_caps_checked and item.enabled)
          item.enabled, item.visible_when_disabled = false, true
          boot({[1] = f}, old, saved)
          lifecycle.on_load()
          lifecycle.on_configuration_changed()
          assert(not item.enabled and item.visible_when_disabled,
            "untouched historical rows reclaimed a later foreign disable")
          -- Reusing an index must not create a second opportunity to import.
          local replacement = technology(gear_name)
          game.forces[1] = force(1, {[gear_name] = replacement})
          lifecycle.on_force_created({force = game.forces[1]})
          lifecycle.on_configuration_changed()
          assert(not replacement.enabled and replacement.visible_when_disabled)
          assert(storage.mir_caps == saved and saved.legacy_caps_checked)
        ''')

    def test_current_mir5_rights_win_over_historical_disable_rights(self):
        self.lua.execute('''
          local item = technology(gear_name)
          local current = {schema = 1, owned_disabled = {
            [1] = {[gear_name] = {visible_when_disabled = false}}}}
          boot({[1] = force(1, {[gear_name] = item})}, legacy({gear_name}, {1}), current)
          lifecycle.on_configuration_changed()
          assert(not item.enabled and not item.visible_when_disabled)
          assert(storage.mir_caps == current and current.legacy_caps_checked)
        ''')

    def test_current_tombstone_blocks_import_and_non_table_force_map_is_rejected(self):
        self.lua.execute('''
          local item = technology(gear_name)
          local current = {schema = 1, owned_disabled = {
            [1] = {[gear_name] = false}}}
          boot({[1] = force(1, {[gear_name] = item})}, legacy({gear_name}, {1}), current)
          lifecycle.on_configuration_changed()
          assert(current.owned_disabled[1][gear_name] == false and current.legacy_caps_checked)
          assert(not item.enabled and item.visible_when_disabled,
            "a tombstone gained a historical enablement right")

          local malformed_item = technology(gear_name)
          local malformed = {schema = 1, owned_disabled = {[1] = "preserved-malformed-row"}}
          boot({[1] = force(1, {[gear_name] = malformed_item})}, legacy({gear_name}, {1}), malformed)
          local ok, message = pcall(lifecycle.on_configuration_changed)
          assert(not ok and tostring(message):find("current ownership", 1, true))
          assert(malformed.owned_disabled[1] == "preserved-malformed-row"
            and not malformed_item.enabled and malformed_item.visible_when_disabled)
        ''')

    def test_non_table_legacy_bucket_cannot_crash_or_grant_ownership(self):
        self.lua.execute('''
          for _, old in ipairs({true, 7, "legacy"}) do
            local item = technology(gear_name)
            boot({[1] = force(1, {[gear_name] = item})}, old)
            lifecycle.on_configuration_changed()
            assert(not item.enabled and item.visible_when_disabled
              and storage.mir.maximum_level_control == old
              and storage.mir_caps.legacy_caps_checked
              and next(storage.mir_caps.owned_disabled) == nil,
              "malformed predecessor gained authority or lost its original value")
            lifecycle.on_configuration_changed()
            assert(not item.enabled and item.visible_when_disabled,
              "repeated configuration imported malformed predecessor rights")
          end
        ''')

    def test_unrecognized_old_state_is_examined_only_once(self):
        self.lua.execute('''
          local item, old = technology(gear_name), legacy({gear_name}, {1})
          old.policy_version = 2
          boot({[1] = force(1, {[gear_name] = item})}, old)
          lifecycle.on_configuration_changed()
          assert(not item.enabled and item.visible_when_disabled)
          assert(storage.mir_caps and storage.mir_caps.legacy_caps_checked)
          old.policy_version = 3
          lifecycle.on_configuration_changed()
          assert(not item.enabled and item.visible_when_disabled)
        ''')

    def test_worker_admission_is_revalidated_even_when_new_limit_is_zero(self):
        self.lua.execute('''
          local name = "worker-robots-speed-6"
          local item = worker(name)
          boot({[1] = force(1, {[name] = item})}, legacy({name}, {1}))
          lifecycle.on_configuration_changed()
          assert(item.enabled and not item.visible_when_disabled)
          local invalid = worker(name)
          invalid.prototype.effects[1].modifier = .66
          boot({[1] = force(1, {[name] = invalid})}, legacy({name}, {1}))
          lifecycle.on_configuration_changed()
          assert(not invalid.enabled and invalid.visible_when_disabled)
          local lower, higher = worker(name), worker("worker-robots-speed-7")
          boot({[1] = force(1, {[name] = lower, [higher.name] = higher})}, legacy({name}, {1}))
          lifecycle.on_configuration_changed()
          assert(not lower.enabled and lower.visible_when_disabled,
            "superseded worker tail gained restoration rights")
        ''')

    def test_all_force_legacy_decode_precedes_marker_and_ownership_commit(self):
        for target_id in ("f200", "f210"):
            for policy_version in (1, 3):
                for fault in ("none", "collection", "lookup", "enabled", "visibility", "admission"):
                    with self.subTest(target=target_id, policy=policy_version, fault=fault):
                        self.setUp()
                        for key, value in {"target_id": target_id, "policy_version": policy_version,
                                           "fault": fault}.items():
                            self.lua.globals()[key] = value
                        self.lua.execute(r'''
                          local forces, owners, queues, old = {}, {}, {}, nil
                          local decode_force, eligible_imports, fault_reads, observing = nil, 0, 0, true
                          local copper_name = "recipe-prod-research_copper-1"
                          for index=1,3 do
                            local i = index
                            local owner, queued = technology(gear_name), technology("unrelated-queue")
                            queued.enabled, owner.saved_progress = true, .27
                            local enabled, visible = false, true
                            owner.enabled, owner.visible_when_disabled = nil, nil
                            setmetatable(owner, {__index=function(_,key)
                              if key=="enabled" then
                                if decode_force==i and fault=="enabled" then fault_reads=fault_reads+1;error("legacy enabled sentinel") end
                                return enabled
                              elseif key=="visible_when_disabled" then
                                if decode_force==i and fault=="visibility" then fault_reads=fault_reads+1;error("legacy visibility sentinel") end
                                return visible
                              end
                            end,__newindex=function(t,key,value)
                              if key=="enabled" then enabled=value
                              elseif key=="visible_when_disabled" then visible=value
                              else rawset(t,key,value) end
                            end})
                            owner.prototype = setmetatable({}, {__index=function(_,key)
                              if key=="enabled" then
                                -- Admission now runs for all forces before the
                                -- decoder starts; fail one later force there.
                                if observing and fault=="admission" and i==2 then
                                  fault_reads=fault_reads+1;error("legacy admission sentinel")
                                end
                                return true
                              end
                            end})
                            local technologies = {[queued.name]=queued}
                            if i==3 then technologies[copper_name]=technology(copper_name) end
                            setmetatable(technologies,{__index=function(_,name)
                              if name==gear_name then
                                if decode_force==i and fault=="lookup" then fault_reads=fault_reads+1;error("legacy lookup sentinel") end
                                return owner
                              end
                            end})
                            local f = modern_queued_force(i,technologies,{queued},queued,.42,false)
                            owner.force,queued.force,f.worker_robots_storage_bonus=f,f,.17
                            f.technologies=nil
                            local mt,read=getmetatable(f),getmetatable(f).__index
                            mt.__index=function(t,key)
                              if key=="technologies" then
                                if decode_force==i and fault=="collection" then fault_reads=fault_reads+1;error("legacy collection sentinel") end
                                return technologies
                              end
                              return read(t,key)
                            end
                            forces[i],owners[i],queues[i]=f,owner,queued
                            local bucket
                            if policy_version==1 then
                              bucket=schema1(i,{{name=gear_name,setting="ips-max-level-research_gears",source="generated-stream",
                                operation=target_id=="f200" and "runtime-settings-transport" or "emit",visibility=false}})
                            elseif target_id=="f200" then bucket=f200_gear_legacy(i,2)
                            else bucket=legacy({gear_name},{i}) end
                            if old==nil then old=bucket else
                              old.disabled_by_cap[i],old.visibility_by_cap[i]=bucket.disabled_by_cap[i],bucket.visibility_by_cap[i]
                            end
                          end
                          local stale, copper_right = {disabled=true}, {disabled=true,visible_when_disabled=false}
                          local first_map, third_map = {stale=stale}, {[gear_name]=false,[copper_name]=copper_right}
                          local owned = {[1]=first_map,[3]=third_map}
                          local current = {schema=1,owned_disabled=owned,preserved={keep=true}}
                          boot(forces,old,current,{target_id=target_id})
                          local decoder = require("runtime.legacy_caps")
                          local method=policy_version==1 and "import_boolean_for_force" or "import_for_force"
                          local original, late_marker, early_mutation, import_calls = decoder[method],false,false,0
                          decoder[method]=function(bucket,force,candidates,current_owned,allowed)
                            import_calls=import_calls+1
                            late_marker=late_marker or current.legacy_caps_checked==true
                            early_mutation=early_mutation or current.owned_disabled~=owned or owned[1]~=first_map
                              or first_map.stale~=stale or owned[3]~=third_map or third_map[copper_name]~=copper_right
                            if current_owned==nil or current_owned[gear_name]==nil then
                              eligible_imports=eligible_imports+1
                              if eligible_imports==2 and observing then decode_force=force.index end
                            end
                            local ok,rows,facts=pcall(original,bucket,force,candidates,current_owned,allowed)
                            decode_force=nil
                            if not ok then error(rows,0) end
                            return rows,facts
                          end
                          local ok,message=pcall(lifecycle.on_configuration_changed)
                          observing,decode_force=false,nil
                          if fault~="none" then
                            assert(fault_reads>0, "fault was not reached")
                            assert(not ok and current.legacy_caps_checked==nil and not early_mutation
                              and storage.mir_caps==current and current.owned_disabled==owned
                              and owned[1]==first_map and first_map.stale==stale and owned[2]==nil
                              and owned[3]==third_map and third_map[gear_name]==false and third_map[copper_name]==copper_right,
                              "failed legacy read consumed the marker or mutated prior ownership")
                            assert(tostring(message):find("legacy "..fault.." sentinel",1,true), "native failure cause was hidden")
                            for i=1,3 do
                              assert(not owners[i].enabled and owners[i].visible_when_disabled
                                and forces[i].queue_writes==0, "later-force failure applied an earlier native restoration")
                            end
                            fault="none"
                            lifecycle.on_configuration_changed()
                          else
                            assert(ok,message)
                            assert(not late_marker and not early_mutation, "legacy import committed before every force was decoded")
                          end
                          assert(current.legacy_caps_checked and current.preserved.keep
                            and storage.mir.maximum_level_control==old and old.unique.keep,
                            "successful import lost its one-time marker or old bucket")
                          assert(owners[1].enabled and owners[2].enabled and not owners[3].enabled
                            and not owners[1].visible_when_disabled and not owners[2].visible_when_disabled
                            and forces[3].technologies[copper_name].enabled,
                            "retry lost a proven right or replaced existing MIR5/foreign authority")
                          for i=1,3 do
                            assert(owners[i].level==3 and owners[i].saved_progress==.27 and forces[i].current_research==queues[i]
                              and forces[i].research_progress==.42 and #forces[i].research_queue==1
                              and forces[i].research_queue[1]==queues[i] and forces[i].queue_writes==0
                              and forces[i].worker_robots_storage_bonus==.17, "legacy import changed unrelated work")
                          end
                          local completed_calls=import_calls
                          lifecycle.on_configuration_changed()
                          assert(import_calls==completed_calls, "one-time import was repeated after commit")
                        ''')

    def test_pending_legacy_import_observes_completed_worker_cap_transfer(self):
        for target_id in ("f200", "f210"):
            for transfer_kind in ("split", "handover"):
                for positive in (False, True):
                    with self.subTest(target=target_id, transfer=transfer_kind, positive=positive):
                        self.setUp()
                        for key, value in {"target_id": target_id, "transfer_kind": transfer_kind,
                                           "positive": positive}.items():
                            self.lua.globals()[key] = value
                        self.lua.execute(r'''
                          local public_name,tail_name="worker-robots-storage-4","mir-worker-storage-default-4"
                          local public,tail,gear,queued=technology(public_name),technology(tail_name),
                            technology(gear_name),technology("unrelated-queue")
                          public.level,tail.level,queued.enabled=10,4,true
                          public.prototype.visible_when_disabled=false
                          tail.visible_when_disabled,gear.saved_progress=false,.27
                          local f=modern_queued_force(1,{[public_name]=public,[tail_name]=tail,
                            [gear_name]=gear,[queued.name]=queued},{queued,queued},queued,.42,false)
                          public.force,tail.force,gear.force,queued.force=f,f,f,f
                          f.worker_robots_storage_bonus=.17
                          local right={disabled=positive,visible_when_disabled=false}
                          local owned={[public_name]=right}
                          local state={schema=1,owned_disabled={[1]=owned}}
                          local old=target_id=="f200" and f200_gear_legacy(1,2) or legacy({gear_name},{1})
                          boot({[1]=f},old,state,{target_id=target_id})
                          local catalogue,original=require("runtime.catalogue"),require("runtime.catalogue").declared
                          if transfer_kind=="split" then
                            catalogue.declared=function()
                              local rows=original()
                              for _,row in ipairs(rows) do if row.id==public_name then
                                local later={};for key,value in pairs(row) do later[key]=value end
                                row.fixed_maximum,later.id,later.progression=4,tail_name,4
                                rows[#rows+1]=later;break
                              end end
                              return rows
                            end
                          end
                          package.loaded["runtime.lifecycle"]=nil
                          lifecycle=require("runtime.lifecycle")
                          local prototype_reads=0
                          gear.prototype=setmetatable({}, {__index=function(_,key)
                            if key=="enabled" then prototype_reads=prototype_reads+1;return true end
                          end})
                          local admissions=lifecycle.preflight(true)
                          local reads_before_transfer=prototype_reads
                          local native_plan={kind=transfer_kind=="split" and "default-native-owner-transfer"
                            or "default-native-provider-handover",items={{force=f,phase="owned",moved=true}}}
                          local rights=lifecycle.preflight_worker_storage_split_caps(native_plan)
                          -- Supply only the native worker setter result; the
                          -- actual cap-right transfer and importer run below.
                          if transfer_kind=="split" then
                            tail.level,tail.enabled,tail.visible_when_disabled=public.level,public.enabled,public.visible_when_disabled
                            public.level=5
                          end
                          lifecycle.apply_worker_storage_split_caps(rights)
                          local settled_owned=state.owned_disabled[1]
                          local decoder,decode_calls=require("runtime.legacy_caps"),0
                          local decode=decoder.import_for_force
                          decoder.import_for_force=function(...)
                            decode_calls=decode_calls+1
                            assert(state.legacy_caps_checked==nil and state.owned_disabled[1]==settled_owned,
                              "decoder used a replaced map or consumed marker")
                            assert(owned[public_name]==nil,"decoder preceded worker cap retirement")
                            if transfer_kind=="split" then
                              assert(owned[tail_name]==right and not tail.enabled and tail.visible_when_disabled,
                                "decoder did not see the transferred restoration right")
                            else
                              assert(owned[tail_name]==nil and public.enabled==positive and not public.visible_when_disabled,
                                "decoder observed pre-handover ownership or flags")
                            end
                            return decode(...)
                          end
                          lifecycle.on_configuration_changed(nil,admissions)
                          assert(decode_calls==1 and prototype_reads==reads_before_transfer,
                            "application repeated immutable admission or legacy decoding")
                          assert(storage.mir_caps==state and state.legacy_caps_checked
                            and storage.mir.maximum_level_control==old and old.unique.keep
                            and gear.enabled and not gear.visible_when_disabled,
                            "pending legacy import lost its independent proven right")
                          if transfer_kind=="split" then
                            assert(tail.enabled==positive and not tail.visible_when_disabled
                              and not public.enabled and owned[public_name]~=right,
                              "pre-transfer cap map was reinstalled or retired public head restored")
                          else
                            assert(public.enabled==positive and not public.visible_when_disabled and not tail.enabled
                              and (state.owned_disabled[1] or {})[public_name]==nil
                              and (state.owned_disabled[1] or {})[tail_name]==nil,
                              "legacy import reinstalled a retired provider-handover right")
                          end
                          assert(f.queue_writes==0 and f.current_research==queued and f.research_progress==.42
                            and #f.research_queue==2 and f.research_queue[1]==queued and f.research_queue[2]==queued
                            and gear.saved_progress==.27 and f.worker_robots_storage_bonus==.17,
                            "composed import changed unrelated work")
                        ''')

    def test_first_legacy_import_read_failure_does_not_allocate_a_consumed_marker(self):
        for target_id in ("f200", "f210"):
          for structured in (False, True):
            with self.subTest(target=target_id, structured=structured):
                self.setUp()
                self.lua.globals().target_id = target_id
                self.lua.globals().structured_cause = structured
                self.lua.execute(r'''
                  local item = technology(gear_name)
                  local f = force(1,{[gear_name]=item})
                  local old = target_id=="f200" and f200_gear_legacy(1,2) or legacy({gear_name},{1})
                  boot({[1]=f},old,nil,{target_id=target_id})
                  local cause = structured_cause and setmetatable({}, {__tostring=function()
                    error("structured cause must not be stringified") end}) or "first legacy visibility sentinel"
                  item.visible_when_disabled=nil
                  setmetatable(item,{__index=function(_,key)
                    if key=="visible_when_disabled" then error(cause) end
                  end})
                  local ok,message=pcall(lifecycle.on_configuration_changed)
                  assert(not ok and storage.mir_caps==nil and storage.mir.maximum_level_control==old
                    and not item.enabled and item.level==3 and f.research_progress==.42,
                    "first import read failure consumed an unrecorded legacy right")
                  if structured_cause then assert(message==cause, "original native cause was replaced")
                  else assert(tostring(message):find(gear_name,1,true)
                    and tostring(message):find("first legacy visibility sentinel",1,true)) end
                  setmetatable(item,nil);item.visible_when_disabled=true
                  lifecycle.on_configuration_changed()
                  assert(item.enabled and not item.visible_when_disabled and storage.mir_caps.legacy_caps_checked,
                    "recovered first import did not restore its proven legacy right")
                ''')

    def test_worker_owner_preflight_failure_preserves_legacy_import_marker_and_queue(self):
        self.lua.execute('''
          local function run(fault)
            local six = worker("worker-robots-speed-6")
            local technologies = {[six.name] = six}
            if fault == "lookup" then
              setmetatable(technologies, {__index = function(_, name)
                if name == "worker-robots-speed-7" then error("foreign lookup failure") end
                return nil
              end})
            else
              local seven = worker("worker-robots-speed-7")
              seven.prototype.max_level = nil
              setmetatable(seven.prototype, {__index = function(_, key)
                if key == "max_level" then error("foreign property read failure") end
                return nil
              end})
              technologies[seven.name] = seven
            end
            local f = modern_queued_force(1, technologies, {six}, six, .42, false)
            local current = {schema = 1, owned_disabled = {}, preserved = {keep = true}}
            boot({[1] = f}, legacy({six.name}, {1}), current)
            local ok = pcall(lifecycle.on_configuration_changed)
            assert(not ok, "worker-owner failure was treated as an absent owner")
            assert(storage.mir_caps == current and current.legacy_caps_checked == nil
              and current.preserved.keep and next(current.owned_disabled) == nil,
              "worker-owner preflight consumed the legacy import marker")
            assert(f.queue_writes == 0 and f.current_research == six and f.research_progress == .42
              and #f.research_queue == 1 and f.research_queue[1] == six,
              "worker-owner preflight rewrote the native queue")
          end
          run("lookup")
          run("admission")
        ''')

    def test_worker_owner_preflight_consumes_an_absent_owner_without_a_second_lookup(self):
        self.lua.execute('''
          local reads = {}
          local technologies = setmetatable({}, {__index = function(_, name)
            if name == "worker-robots-speed-7" or name == "worker-robots-speed-6"
                or name == "worker-robots-speed-10" then
              reads[name] = (reads[name] or 0) + 1
              if reads[name] > 1 then error("worker owner was re-read after preflight") end
            end
            return nil
          end})
          local f = force(1, technologies)
          boot({[1] = f}, legacy({}, {}), nil)
          lifecycle.on_configuration_changed()
          assert(storage.mir_caps.legacy_caps_checked == true and next(storage.mir_caps.owned_disabled) == nil,
            "absent worker owner did not preserve ordinary one-shot import behavior")
          assert(reads["worker-robots-speed-7"] == 1 and reads["worker-robots-speed-6"] == 1
            and reads["worker-robots-speed-10"] == 1,
            "legacy import did not consume the recorded absent worker owner")
        ''')

    def test_se_tail_ten_cap_survives_ordinary_event_without_claiming_foreign_ownership(self):
        # The pre-fix 6/7-only selection is retained in PR review evidence.
        # Keep this host control self-contained so shallow CI can exercise the
        # lifecycle invariant without needing to fetch that historical tree.
        self.lua.execute('''
          local six = worker("worker-robots-speed-6")
          six.prototype.max_level = 6
          local seven = worker("worker-robots-speed-7")
          seven.prototype.max_level = 7
          local player = worker("worker-robots-speed-10")
          player.level, player.enabled = 11, true
          local foreign = worker("worker-robots-speed-10")
          foreign.level, foreign.enabled = 11, false
          local player_force = force(1, {[six.name] = six, [seven.name] = seven,
            [player.name] = player})
          local foreign_force = force(2, {[six.name] = worker(six.name),
            [seven.name] = worker(seven.name), [foreign.name] = foreign})
          foreign_force.technologies[six.name].prototype.max_level = 6
          foreign_force.technologies[seven.name].prototype.max_level = 7
          boot({[1] = player_force, [2] = foreign_force}, nil, nil, {worker_limit = 10})
          lifecycle.on_configuration_changed()
          local saved = storage.mir_caps and storage.mir_caps.owned_disabled or {}
          assert(not player.enabled and saved[1] and saved[1][player.name]
            and saved[1][player.name].disabled == true,
            "current configuration must cap the admitted SE tail ten")
          assert(not foreign.enabled and saved[2] and saved[2][foreign.name]
            and saved[2][foreign.name].disabled == false,
            "current configuration must retain the foreign-disable baseline")
          player.enabled = true
          lifecycle.on_research_finished({force = player_force, research = player})
          assert(not player.enabled and saved[1][player.name].disabled == true,
            "ordinary tail-ten completion released MIR's cap ownership")
          lifecycle.on_research_finished({force = foreign_force, research = foreign})
          assert(not foreign.enabled and saved[2][foreign.name].disabled == false,
            "ordinary tail-ten completion claimed a foreign disablement")
        ''')

    def test_historical_worker_allowlist_does_not_create_tail_ten_restoration_rights(self):
        self.lua.execute('''
          local name = "worker-robots-speed-10"
          local tail = worker(name)
          tail.level, tail.enabled, tail.visible_when_disabled = 11, false, true
          local predecessor = f200_worker_legacy(1, 10, name)
          boot({[1] = force(1, {[name] = tail})}, predecessor, nil,
            {target_id = "f200", worker_limit = 0})
          lifecycle.on_configuration_changed()
          assert(not tail.enabled and tail.visible_when_disabled
            and storage.mir_caps.legacy_caps_checked
            and next(storage.mir_caps.owned_disabled) == nil,
            "unpublished historical tail ten acquired a restoration right")
        ''')

    def test_disabled_gear_feature_never_gains_enablement_from_old_or_current_rights(self):
        self.lua.execute('''
          local item = technology(gear_name)
          local current = {schema = 1, owned_disabled = {
            [1] = {[gear_name] = {disabled = true, visible_when_disabled = false}}}}
          boot({[1] = force(1, {[gear_name] = item})}, legacy({gear_name}, {1}), current,
            {enabled = false, limit = 2})
          assert(not lifecycle.caps_active())
          lifecycle.on_configuration_changed()
          assert(not item.enabled and item.visible_when_disabled)
          assert(current.owned_disabled[1] == nil and current.legacy_caps_checked)
        ''')

    def test_policy_disabled_generated_prototype_rejects_a_v3_enablement_right(self):
        self.lua.execute('''
          local policy_disabled = technology(gear_name)
          policy_disabled.prototype.enabled = false
          local old = legacy({gear_name}, {1})
          boot({[1] = force(1, {[gear_name] = policy_disabled})}, old)
          lifecycle.on_configuration_changed()
          assert(not policy_disabled.enabled and policy_disabled.visible_when_disabled)
          assert(storage.mir_caps.legacy_caps_checked
            and storage.mir_caps.owned_disabled[1] == nil,
            "policy-disabled prototype imported an old cap enablement right")

          -- A normally enabled prototype still imports and restores the exact
          -- published V3 right when the current cap is unlimited.
          local ordinary = technology(gear_name)
          local ordinary_old = legacy({gear_name}, {2})
          boot({[2] = force(2, {[gear_name] = ordinary})}, ordinary_old)
          lifecycle.on_configuration_changed()
          assert(ordinary.enabled and not ordinary.visible_when_disabled)
          assert(storage.mir_caps.legacy_caps_checked
            and next(storage.mir_caps.owned_disabled) == nil)
        ''')

    def test_unavailable_material_keeps_exact_v3_cap_right_dormant_until_readmission(self):
        self.lua.execute('''
          local name, family = "recipe-prod-research_material_bronze-1", "research_material_bronze"
          local selected = {base="2.1.23",['space-age']="2.1.23",boblibrary="3.0.1",
            bobores="3.0.0",bobplates="3.0.2",bobelectronics="3.0.0",bobtech="3.0.1"}
          local item = technology(name)
          item.prototype.enabled, item.saved_progress = false, .27
          local f = force(1, {[name]=item})
          local old = material_legacy(name,family,1)
          boot({[1]=f},old,nil,{active_mods=selected})
          lifecycle.on_configuration_changed()
          local owned = storage.mir_caps.owned_disabled[1]
          assert(owned and owned[name] and owned[name].disabled==true,
            "exact material cap right was discarded while unavailable")
          assert(not item.enabled and item.level==3 and item.saved_progress==.27 and f.research_progress==.42)
          local saved = storage.mir_caps
          lifecycle.on_technology_effects_reset({force=f})
          assert(not item.enabled and saved.owned_disabled[1][name].disabled)

          item.prototype = {name=name, enabled=true, valid=true, hidden=false, level=1, max_level=3,
            effects={{type="change-recipe-productivity",recipe="bob-bronze-alloy",change=.02}}}
          boot({[1]=f},old,saved,{active_mods=selected})
          prototypes.get_history = function(kind, id)
            assert(kind == "technology" and id == name)
            return {created="more-infinite-research"}
          end
          lifecycle.on_configuration_changed()
          assert(item.enabled and not item.visible_when_disabled and item.level==3 and item.saved_progress==.27)
          assert(storage.mir_caps.legacy_caps_checked and next(storage.mir_caps.owned_disabled)==nil)
          assert(old.disabled_by_cap[1][name].enabled_before_cap==true)
        ''')

    def test_unavailable_material_does_not_create_negative_or_foreign_legacy_rights(self):
        self.lua.execute('''
          local name, family = "recipe-prod-research_material_bronze-1", "research_material_bronze"
          local selected = {base="2.1.23",['space-age']="2.1.23",boblibrary="3.0.1",
            bobores="3.0.0",bobplates="3.0.2",bobelectronics="3.0.0",bobtech="3.0.1"}
          for _, kind in ipairs({"negative","missing","wrong-binding","current-foreign"}) do
            local item = technology(name)
            item.prototype.enabled = false
            local f = force(1,{[name]=item})
            local old = material_legacy(name,family,1)
            local current
            if kind=="negative" then old.disabled_by_cap[1][name].enabled_before_cap=false end
            if kind=="missing" then old.disabled_by_cap[1][name]=nil end
            if kind=="wrong-binding" then old.managed_technologies[name].operation="other" end
            if kind=="current-foreign" then
              current={schema=1,owned_disabled={[1]={[name]={disabled=false}}}}
            end
            boot({[1]=f},old,current,{active_mods=selected})
            lifecycle.on_configuration_changed()
            local saved=storage.mir_caps
            assert(not item.enabled)
            local owned=saved.owned_disabled[1]
            assert(not owned or not owned[name] or owned[name].disabled~=true,kind)
            item.prototype.enabled=true
            boot({[1]=f},old,saved,{active_mods=selected})
            lifecycle.on_configuration_changed()
            assert(not item.enabled,"foreign enablement right manufactured: "..kind)
          end
        ''')

    def test_actual_unavailable_work_regression_uses_native_saved_progress_and_preserves_foreign_state(self):
        baseline = "6560ba2bf2c088d94a3273b60d8237aa2fcc914b"
        for corrected in (False, True):
            with self.subTest(corrected=corrected):
                self.setUp()
                self.lua.globals().corrected = corrected
                for module in ("caps", "lifecycle"):
                    self.lua.globals()["baseline_" + module] = subprocess.check_output(
                        ["git", "show", f"{baseline}:source/runtime/{module}.lua"], cwd=ROOT
                    ).decode("utf-8")
                self.lua.execute('''
                  local bronze_name = "recipe-prod-research_material_bronze-4"
                  local lead_name = "recipe-prod-research_material_lead-4"
                  local tin_name = "recipe-prod-research_material_tin-4"
                  local bronze, lead, automation, tin = technology(bronze_name), technology(lead_name),
                    technology("automation"), technology(tin_name)
                  bronze.level, bronze.enabled, bronze.saved_progress = 5, true, 0
                  bronze.prototype.enabled = false
                  lead.level, lead.enabled, lead.saved_progress = 5, true, .27
                  automation.level, automation.enabled, automation.saved_progress = 1, true, 0
                  tin.level, tin.saved_progress, tin.prototype.enabled = 4, .17, false
                  local player = modern_queued_force(1,{[bronze_name]=bronze,[lead_name]=lead,
                    automation=automation},{bronze,bronze,automation},bronze,.42)
                  local probe = technology("automation");probe.level,probe.enabled=1,true
                  local foreign_lead=technology(lead_name);foreign_lead.saved_progress=.17
                  local foreign = modern_queued_force(2,{automation=probe,[tin_name]=tin,[lead_name]=foreign_lead},
                    {probe},probe,.31)
                  local selected={base="2.1.23",['space-age']="2.1.23",boblibrary="3.0.1",
                    bobores="3.0.0",bobplates="3.0.2",bobelectronics="3.0.1",bobtech="3.0.0",
                    bobassembly="3.0.2",bobenemies="3.0.1",bobequipment="3.0.0",bobgreenhouse="3.0.1",
                    bobinserters="3.0.0",boblogistics="3.0.2",bobmining="3.0.2",bobmodules="3.0.1",
                    bobpower="3.0.1",bobrevamp="3.0.1",bobvehicleequipment="3.0.0",bobwarfare="3.0.2"}
                  boot({[1]=player,[2]=foreign},nil,nil,{active_mods=selected})
                  if not corrected then
                    package.loaded["runtime.caps"] = assert(load(baseline_caps,"0CB9-caps","t",_G))()
                    lifecycle = assert(load(baseline_lifecycle,"0CB9-lifecycle","t",_G))()
                  end
                  lifecycle.on_configuration_changed()
                  -- Actual8DC diagnostic: enabled=false alone does not stop
                  -- already-current native lab work. One more set adds .01.
                  if player.current_research then player.research_progress=player.research_progress+.01 end
                  if corrected then
                    assert(player.current_research==automation and player.research_progress==.01)
                    assert(#player.research_queue==1 and player.research_queue[1]==automation)
                    assert(bronze.saved_progress==.42 and lead.saved_progress==.27)
                    lifecycle.on_technology_effects_reset({force=player})
                    assert(bronze.saved_progress==.42 and lead.saved_progress==.27)
                    assert(storage.mir_caps.owned_disabled[1][bronze_name].disabled==true)
                  else
                    assert(player.current_research==bronze and math.abs(player.research_progress-.43)<1e-12,
                      "the exact old source must reproduce the native42-to43 failure")
                    assert(#player.research_queue==3 and bronze.saved_progress==0)
                  end
                  assert(not bronze.enabled and bronze.level==5 and not bronze.researched)
                  assert(player.recipes.bronze.productivity_bonus==.08 and player.recipes.lead.productivity_bonus==.08)
                  assert(foreign.current_research==probe and foreign.research_progress==.31
                    and #foreign.research_queue==1 and foreign.research_queue[1]==probe)
                  assert(not tin.enabled and tin.saved_progress==.17 and foreign_lead.saved_progress==.17)
                  assert(player.research_enabled and foreign.research_enabled)
                  assert(storage.mir.unrelated.keep)
                ''')

    def test_unavailable_investment_is_saved_before_another_cap_rewrites_the_queue(self):
        self.lua.execute('''
          local name="recipe-prod-research_material_bronze-4"
          local bronze=technology(name)
          bronze.level,bronze.enabled,bronze.saved_progress,bronze.prototype.enabled=5,true,0,false
          local capped=worker("worker-robots-speed-6");capped.level,capped.enabled,capped.saved_progress=11,true,0
          local eligible=technology("automation");eligible.level,eligible.enabled,eligible.saved_progress=1,true,0
          local f=modern_queued_force(1,{[name]=bronze,[capped.name]=capped,automation=eligible},
            {bronze,bronze,capped,eligible},bronze,.42,true)
          local selected={base="2.1.23",['space-age']="2.1.23",boblibrary="3.0.1",
            bobores="3.0.0",bobplates="3.0.2",bobelectronics="3.0.1",bobtech="3.0.0"}
          boot({[1]=f},nil,nil,{active_mods=selected,worker_limit=10})
          lifecycle.on_configuration_changed()
          assert(bronze.saved_progress==.42,
            "a cap rewrite dropped the disabled current before its investment was saved")
          assert(f.queue_writes==2 and f.current_research==eligible and f.research_progress==0)
          assert(#f.research_queue==1 and f.research_queue[1]==eligible)
          assert(not bronze.enabled and bronze.level==5 and not capped.enabled and capped.level==11)
          assert(f.recipes.bronze.productivity_bonus==.08 and f.research_enabled)
        ''')

    def test_scripted_families_import_their_exact_rights_and_a_disabled_family_cannot_reclaim_them(self):
        self.lua.execute('''
          local agriculture, spoilage = technology(agriculture_name), technology(spoilage_name)
          local old = legacy({agriculture_name, spoilage_name}, {1})
          boot({[1] = force(1, {[agriculture_name] = agriculture, [spoilage_name] = spoilage})}, old,
            nil, {active_mods = {['space-age'] = '2.1.23'},
              agriculture = {enabled = true, max_level = 2},
              spoilage = {enabled = true, max_level = 2}})
          lifecycle.on_configuration_changed()
          local owned = storage.mir_caps.owned_disabled[1]
          assert(owned[agriculture_name].disabled and owned[spoilage_name].disabled)
          assert(not agriculture.enabled and agriculture.visible_when_disabled)
          assert(not spoilage.enabled and spoilage.visible_when_disabled)

          local saved = storage.mir_caps
          boot({[1] = force(1, {[agriculture_name] = agriculture, [spoilage_name] = spoilage})}, old,
            saved, {active_mods = {['space-age'] = '2.1.23'},
              agriculture = {enabled = true, max_level = 0},
              spoilage = {enabled = true, max_level = 0}})
          lifecycle.on_configuration_changed()
          assert(agriculture.enabled and spoilage.enabled)
          assert(not agriculture.visible_when_disabled and not spoilage.visible_when_disabled)
          assert(storage.mir_caps.legacy_caps_checked and next(storage.mir_caps.owned_disabled) == nil)

          agriculture.enabled, agriculture.visible_when_disabled = false, true
          local disabled_old = legacy({agriculture_name}, {1})
          boot({[1] = force(1, {[agriculture_name] = agriculture})}, disabled_old, nil,
            {active_mods = {['space-age'] = '2.1.23'},
              agriculture = {enabled = false, max_level = 2},
              spoilage = {enabled = true, max_level = 0}})
          lifecycle.on_configuration_changed()
          assert(not agriculture.enabled and agriculture.visible_when_disabled,
            "disabled scripted feature gained a predecessor enablement right")
          assert(storage.mir_caps.legacy_caps_checked and next(storage.mir_caps.owned_disabled) == nil)
        ''')

    def test_complete_catalogue_imports_a_continuation_and_exact_space_age_owner(self):
        self.lua.execute('''
          local continuation = technology("braking-force-8")
          local owner = technology("low-density-structure-productivity")
          owner.prototype = {max_level = 4294967295, effects = {
            {type = "change-recipe-productivity", recipe = "low-density-structure", change = .1},
            {type = "change-recipe-productivity", recipe = "casting-low-density-structure", change = .1}
          }}
          local f = force(51, {[continuation.name] = continuation, [owner.name] = owner})
          local old = legacy({continuation.name, owner.name}, {51})
          boot({[51] = f}, old, nil, {active_mods = {['space-age'] = '2.1.23'}, limit = 2})
          lifecycle.on_configuration_changed()
          local owned = storage.mir_caps.owned_disabled[51]
          assert(owned and owned[continuation.name] and owned[owner.name]
            and owned[continuation.name].disabled and owned[owner.name].disabled,
            "exact full-catalogue predecessors did not import")
          assert(not continuation.enabled and not owner.enabled
            and continuation.visible_when_disabled and owner.visible_when_disabled)

          local saved = storage.mir_caps
          boot({[51] = f}, old, saved, {active_mods = {['space-age'] = '2.1.23'}, limit = 0})
          lifecycle.on_configuration_changed()
          assert(continuation.enabled and owner.enabled
            and not continuation.visible_when_disabled and not owner.visible_when_disabled,
            "unlimited current settings did not restore the imported exact rights")
        ''')

    def test_init_does_not_import_predecessor_rights(self):
        self.lua.execute('''
          local item = technology(gear_name)
          boot({[1] = force(1, {[gear_name] = item})}, legacy({gear_name}, {1}))
          lifecycle.on_init()
          assert(not item.enabled and item.visible_when_disabled and storage.mir_caps == nil)
          lifecycle.on_configuration_changed()
          assert(item.enabled and not item.visible_when_disabled)
        ''')

    def test_stale_force_index_exception_is_contained_during_cleanup(self):
        self.lua.execute('''
          local item = technology(gear_name)
          local current = {schema = 1, owned_disabled = {
            [999] = {[gear_name] = {disabled = true, visible_when_disabled = false}}}}
          local forces = setmetatable({[1] = force(1, {[gear_name] = item})}, {
            __index = function(_, index) error("Invalid force index " .. tostring(index)) end})
          boot(forces, nil, current)
          lifecycle.on_configuration_changed()
          assert(storage.mir_caps == nil and not item.enabled and item.visible_when_disabled)
        ''')


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lua-runtime-dir", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.lua_runtime_dir.resolve(strict=True)))
    from lupa.lua52 import LuaRuntime
    result = unittest.TextTestRunner(verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(LegacyCapsLifecycleTests))
    sys.exit(0 if result.wasSuccessful() else 1)
