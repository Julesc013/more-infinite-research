"""Explicit construction for the lifecycle host-control world; not a native model."""
from pathlib import Path

from worker_storage_recovery_fixture import MINIMAL_NATIVE_FACTS


def build_lifecycle_world(runtime_factory, *, source_root):
    """Create one isolated lifecycle fixture without importing executable tests."""
    lua = runtime_factory(unpack_returned_tuples=True)
    lua.globals().player_root = Path(source_root).as_posix()
    lua.execute(MINIMAL_NATIVE_FACTS)
    lua.execute('''
          package.path = player_root .. "/?.lua;" .. player_root .. "/?/init.lua"
          package.cpath = ""

          function technology(name, level, enabled)
            return {name = name, level = level, researched = false,
              enabled = enabled ~= false, visible_when_disabled = false,
              prototype = {enabled = true}, saved_progress = 0}
          end

          function force(index, technologies, queue, current, progress)
            local value = {valid = true, index = index, technologies = technologies,
              _queue = queue or {}, current_research = current, research_progress = progress,
              cancelled = 0}
            value.cancel_current_research = function()
              value.cancelled = value.cancelled + 1
              value.current_research = nil
              value.research_progress = nil
              value._queue = {}
            end
            return setmetatable(value, {
              __index = function(self, key)
                if key == "research_queue" then return rawget(self, "_queue") end
                return rawget(self, key)
              end,
              __newindex = function(self, key, replacement)
                if key ~= "research_queue" then rawset(self, key, replacement); return end
                rawset(self, "_queue", replacement)
                local current_research = rawget(self, "current_research")
                local retained = false
                for _, item in ipairs(replacement) do
                  if item == current_research then retained = true; break end
                end
                if not retained then
                  local progress = rawget(self, "research_progress")
                  if current_research and type(progress) == "number" and progress > 0 and progress < 1 then
                    current_research.saved_progress = progress
                  end
                  rawset(self, "current_research", replacement[1])
                  rawset(self, "research_progress", replacement[1] and 0 or nil)
                end
              end
            })
          end

          function startup_values(raw_cap, profile, worker_cap)
            return {
              ["ips-max-level-research_gears"] = {value = raw_cap},
              ["ips-enable-research_gears"] = {value = true},
              ["ips-cost-base-research_gears"] = {value = 8000},
              ["ips-cost-linear-increment-research_gears"] = {value = 0},
              ["ips-cost-growth-research_gears"] = {value = 2},
              ["ips-research-time-research_gears"] = {value = 60},
              ["ips-effect-per-level-research_gears"] = {value = 10},
              ["mir-max-level-worker-robots-speed"] = {value = worker_cap or 0},
              ["mir-settings-profile-import"] = {value = profile or ""}
            }
          end

          function boot(forces, raw_cap, profile, saved_storage, retained_handlers, worker_cap, active_mods,
              agriculture_cap, extra_caps, recipe_caps, native_mod_data, native_prototype_history,
              native_technology_prototypes)
            storage = saved_storage or {}
            settings = {startup = startup_values(raw_cap, profile, worker_cap)}
            if agriculture_cap ~= nil then
              settings.startup["ips-max-level-research_agricultural_growth_speed"] = {value = agriculture_cap}
            end
            for name, value in pairs(extra_caps or {}) do settings.startup[name] = {value = value} end
            decoded_profiles = 0
            helpers = {
              json_to_table = function(_) decoded_profiles = decoded_profiles + 1
                return {schema = 1, kind = "mir-settings-profile", settings = {
                  ["ips-max-level-research_gears"] = 10
                }}
              end,
              decode_string = function(value) return value end,
              encode_string = function(value) return value end
            }
            logs = {}
            log = function(message) logs[#logs + 1] = message end
            game = {forces = forces, difficulty_settings = {spoil_time_modifier = 1}}
            -- A false value exercises an unavailable collection; omission
            -- supplies an empty recipe collection. The separate provenance
            -- control explicitly supplies completed technology prototypes.
            if recipe_caps == false then
              prototypes = nil
            else
              prototypes = {recipe = recipe_caps or {}, mod_data = native_mod_data,
                get_history = native_prototype_history, technology = native_technology_prototypes}
            end
            install_worker_recovery_facts(forces)
            mods = active_mods or {}
            handlers = retained_handlers or {events = {}}
            handlers.events = handlers.events or {}
            script = {
              active_mods = active_mods or {},
              on_init = function(handler) handlers.init = function(event) install_worker_recovery_facts();return handler(event) end end,
              on_configuration_changed = function(handler) handlers.configuration = function(event) install_worker_recovery_facts();return handler(event) end end,
              on_load = function(handler) handlers.load = handler end,
              on_event = function(id, handler) handlers.events[id] = handler and function(event)
                local force=event and rawget(event,"force")
                if not force and event and type(event.research)=="table" then force=rawget(event.research,"force") end
                if force then install_worker_recovery_facts({force}) end
                return handler(event)
              end or nil end,
              on_nth_tick = function(interval, handler)
                handlers.nth = handlers.nth or {}
                handlers.nth[interval] = handler
              end
            }
            defines = {events = {
              on_force_created = 1, on_force_reset = 2, on_forces_merged = 3,
              on_research_finished = 4, on_research_started = 5, on_research_cancelled = 6,
              on_research_reversed = 7, on_technology_effects_reset = 8
            }}
            remote = {interfaces = {}, removed = false}
            remote.add_interface = function(name, functions) remote.interfaces[name] = functions end
            remote.remove_interface = function(_) remote.removed = true end
            package.loaded["control"] = nil
            package.loaded["runtime.bootstrap"] = nil
            package.loaded["runtime.worker_robot_storage"] = nil
            package.loaded["runtime.library"] = nil
            package.loaded["runtime.catalogue"] = nil
            package.loaded["runtime.lifecycle"] = nil
            package.loaded["runtime.configuration"] = nil
            package.loaded["runtime.native_credits"] = nil
            -- Each boot models a fresh native control stage. Startup settings
            -- capture that stage's mod profile; do not reuse a Base instance
            -- while testing a subsequent K2 stage in the same host Lua VM.
            package.loaded["research.settings"] = nil
            package.loaded["research.catalogue"] = nil
            control = require("control")
          end
        ''')
    return lua
