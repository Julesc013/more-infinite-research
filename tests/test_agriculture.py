"""Pure Lua 5.2 controls for MIR5 agricultural-growth mutation, not native evidence."""
import argparse
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]


class AgricultureTests(unittest.TestCase):
    def setUp(self):
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        self.lua.globals().player_root = (ROOT / "source").as_posix()
        self.lua.execute(r'''
          package.path = player_root .. "/?.lua;" .. player_root .. "/?/init.lua"
          package.cpath = ""
          agriculture = require("runtime.agriculture")

          function force(name, level, valid)
            local technologies = {}
            if level ~= nil then technologies[agriculture.technology_name] = {level = level} end
            return {name = name, valid = valid ~= false, technologies = technologies}
          end

          function mock_game(forces, tick)
            return {forces = forces, tick = tick or 100}
          end

          function plant(owner, grown, valid, reject_write)
            local raw = {tick_grown = grown}
            local value = {valid = valid ~= false, force = owner, writes = 0}
            return setmetatable(value, {
              __index = function(_, key) return raw[key] end,
              __newindex = function(self, key, replacement)
                if key ~= "tick_grown" then rawset(self, key, replacement); return end
                if reject_write then error("native tick_grown write rejected") end
                raw[key] = replacement
                rawset(self, "writes", self.writes + 1)
              end
            })
          end
        ''')

    def test_tower_force_wins_and_invalid_tower_falls_back_to_plant_force(self):
        self.lua.execute('''
          local tower_force, plant_force = force("tower", 5), force("plant", 3)
          local game = mock_game({}, 100)
          local planted = plant(plant_force, 200)
          local result = agriculture.on_tower_planted_seed(game,
            {enabled = true, per_level_percent = 10},
            {tower = {valid = true, force = tower_force}, plant = planted, tick = 100})
          assert(result.applied and result.level == 4)
          assert(planted.tick_grown == 168 and planted.writes == 1)

          local fallback = plant(plant_force, 200)
          local fallback_result = agriculture.on_tower_planted_seed(game,
            {enabled = true, per_level_percent = 10},
            {tower = {valid = false, force = tower_force}, plant = fallback, tick = 100})
          assert(fallback_result.applied and fallback_result.level == 2)
          assert(fallback.tick_grown == 182 and fallback.writes == 1)
        ''')

    def test_research_reversal_reads_the_current_force(self):
        self.lua.execute('''
          local owner = force("agriculture", 4)
          local game = mock_game({}, 100)
          local before = plant(owner, 200)
          local first = agriculture.on_tower_planted_seed(game,
            {enabled = true, per_level_percent = 10},
            {tower = {valid = true, force = owner}, plant = before, tick = 100})
          assert(first.applied and first.level == 3 and before.tick_grown == 175)

          owner.technologies[agriculture.technology_name].level = 2
          local after = plant(owner, 200)
          local reversed = agriculture.on_tower_planted_seed(game,
            {enabled = true, per_level_percent = 10},
            {tower = {valid = true, force = owner}, plant = after, tick = 100})
          assert(reversed.applied and reversed.level == 1 and after.tick_grown == 190)
        ''')

    def test_fractional_remainder_uses_one_tick_minimum_and_multiplier_is_capped(self):
        self.lua.execute('''
          local owner = force("agriculture", 10)
          local game = mock_game({}, 100)
          local almost_grown = plant(owner, 102)
          local result = agriculture.on_tower_planted_seed(game,
            {enabled = true, per_level_percent = 100},
            {tower = {valid = true, force = owner}, plant = almost_grown, tick = 100})
          assert(result.applied and result.multiplier == 10 and almost_grown.tick_grown == 101)
          local one_tick = plant(owner, 101)
          local unchanged = agriculture.on_tower_planted_seed(game,
            {enabled = true, per_level_percent = 100},
            {tower = {valid = true, force = owner}, plant = one_tick, tick = 100})
          assert(not unchanged.applied and unchanged.reason == "already-growing" and one_tick.writes == 0)
        ''')

    def test_invalid_plant_native_read_and_native_write_failures_do_not_escape_or_mutate(self):
        self.lua.execute('''
          local owner = force("agriculture", 2)
          local game = mock_game({}, 100)
          local invalid = setmetatable({valid = false, force = owner}, {
            __index = function(_, key) error("invalid plant read " .. tostring(key)) end
          })
          local invalid_result = agriculture.on_tower_planted_seed(game,
            {enabled = true, per_level_percent = 10},
            {tower = {valid = true, force = owner}, plant = invalid, tick = 100})
          assert(not invalid_result.applied and invalid_result.reason == "invalid-plant")

          local unreadable = setmetatable({valid = true, force = owner}, {
            __index = function(_, key)
              if key == "tick_grown" then error("native tick_grown read rejected") end
            end
          })
          local read_result = agriculture.on_tower_planted_seed(game,
            {enabled = true, per_level_percent = 10},
            {tower = {valid = true, force = owner}, plant = unreadable, tick = 100})
          assert(not read_result.applied and read_result.reason == "tick-grown-unreadable")

          local unwritable = plant(owner, 200, true, true)
          local write_result = agriculture.on_tower_planted_seed(game,
            {enabled = true, per_level_percent = 10},
            {tower = {valid = true, force = owner}, plant = unwritable, tick = 100})
          assert(not write_result.applied and write_result.reason == "tick-grown-write-failed")
          assert(unwritable.tick_grown == 200 and unwritable.writes == 0)
        ''')

    def test_missing_research_does_not_read_or_write_the_plant(self):
        self.lua.execute('''
          local no_research = force("agriculture", nil)
          local game = mock_game({}, 100)
          local plant_probe = setmetatable({valid = true, force = no_research}, {
            __index = function(_, key) error("missing research read " .. tostring(key)) end,
            __newindex = function(_, key) error("missing research write " .. tostring(key)) end
          })
          local result = agriculture.on_tower_planted_seed(game,
            {enabled = true, per_level_percent = 10},
            {tower = {valid = true, force = no_research}, plant = plant_probe, tick = 100})
          assert(not result.applied and result.reason == "missing-research")
        ''')

    def test_disabled_path_does_not_access_game_or_event(self):
        self.lua.execute('''
          local poison = setmetatable({}, {__index = function(_, key)
            error("disabled agriculture read " .. tostring(key))
          end})
          local facts = agriculture.on_tower_planted_seed(poison, {enabled = false}, poison)
          assert(not facts.active and not facts.applied)
        ''')

    def test_source_has_no_registration_storage_or_retired_runtime_imports(self):
        source = (ROOT / "source/runtime/agriculture.lua").read_text(encoding="utf-8")
        self.assertNotIn("require(", source)
        self.assertNotIn("script.on_", source)
        self.assertNotIn("storage.", source)
        self.assertNotIn("prototypes.mir", source)
        self.assertNotIn("Generator", source)

    def test_active_bursts_do_one_useful_write_per_plant_without_world_or_catalogue_scan(self):
        self.lua.execute('''
          for _, count in ipairs({1,32,128,512}) do
            local lookups,scans,writes=0,0,0
            local owner=force("player",nil)
            owner.technologies=setmetatable({}, {__index=function(_,name)
              assert(name==agriculture.technology_name);lookups=lookups+1;return{level=3}
            end,__pairs=function()error("technology catalogue enumerated")end})
            local game={tick=1000}
            local unrelated=setmetatable({}, {__pairs=function()scans=scans+1;error("factory enumerated")end,
              __index=function()scans=scans+1;error("factory read")end})
            game.forces,game.surfaces,game.entity_prototypes,game.technology_prototypes=unrelated,unrelated,unrelated,unrelated
            for index=1,count do
              local target=plant(owner,1060)
              local facts=agriculture.on_tower_planted_seed(game,{enabled=true,per_level_percent=15},
                {tick=1000,plant=target,tower={valid=true,force=owner}})
              assert(facts.applied and target.tick_grown==1045 and target.writes==1)
              writes=writes+target.writes
            end
            assert(writes==count and lookups==count and scans==0)
          end
        ''')


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lua-runtime-dir", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.lua_runtime_dir.resolve(strict=True)))
    from lupa.lua52 import LuaRuntime
    result = unittest.TextTestRunner(verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(AgricultureTests))
    sys.exit(0 if result.wasSuccessful() else 1)
