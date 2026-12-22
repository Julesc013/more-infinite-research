"""Pure controls for exact historical base-continuation target subsets."""
import argparse
import json
from pathlib import Path
import sys
import unittest
from generator_world import lua_table, native_chain_world

TESTS = Path(__file__).resolve().parent
ROOT = TESTS.parent
PLAYER = ROOT / "source"
ORACLE = TESTS / "fixtures/historical-continuation-native-oracle.json"


class HistoricalContinuationTests(unittest.TestCase):
    def setUp(self):
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        self.lua.globals().player_root = PLAYER.as_posix()
        self.lua.globals().native_chains = lua_table(self.lua, {
            target: native_chain_world(target) for target in ("f100", "f110")
        })
        self.lua.execute(r'''
          package.path = player_root .. "/?.lua;" .. player_root .. "/?/init.lua"
          package.cpath = ""
          contracts = require("compatibility.historical_continuations")
          constructor = require("research.historical_continuations")
          historical_settings = require("research.historical_direct_settings")

          function same(left, right, seen)
            if type(left) ~= type(right) then return false end
            if type(left) ~= "table" then return left == right end
            seen = seen or {}
            if seen[left] == right then return true end
            if seen[left] ~= nil then return false end
            seen[left] = right
            for key, value in pairs(left) do if not same(value, right[key], seen) then return false end end
            for key in pairs(right) do if left[key] == nil then return false end end
            return true
          end

          function source_time(family)
            return ({
              ["braking-force"]=60, ["inserter-capacity-bonus"]=30, ["research-speed"]=30,
              ["weapon-shooting-speed"]=60, ["worker-robots-storage"]=60, ["laser-shooting-speed"]=60,
            })[family]
          end

          function raw_for(target)
            local raw, contract = {technology={}, tool={}}, contracts.for_target(target)
            for _, row in ipairs(contract.rows) do
              for _, prerequisite in ipairs(row.prerequisites) do
                raw.technology[prerequisite] = {
                  icon="__base__/fake/" .. prerequisite .. ".png", icon_size=64,
                  order="other-" .. prerequisite, unit={count=1, time=30},
                }
              end
              for _, ingredient in ipairs(row.science) do raw.tool[ingredient[1]] = {} end
              local time = source_time(row.family)
              raw.technology[row.predecessor] = {
                icon="__base__/fake/" .. row.predecessor .. ".png", icon_size=64,
                localised_name={"technology-name." .. row.family},
                localised_description={"technology-description." .. row.family},
                order=row.order, unit={count=row.expected_predecessor_count, time=time},
              }
              if row.family == "inserter-capacity-bonus" then
                raw.technology[row.predecessor].effects = {
                  {type="inserter-stack-size-bonus", modifier=1}, {type="stack-inserter-capacity-bonus", modifier=2},
                }
              elseif row.family == "braking-force" then
                raw.technology[row.predecessor].effects = {{type="train-braking-force-bonus", modifier=.15}}
              end
              raw.technology[row.previous] = {
                icon="__base__/fake/" .. row.previous .. ".png", icon_size=64,
                order="previous-" .. row.previous, unit={count=row.expected_previous_count, time=time},
              }
              local earlier = {
                ["inserter-capacity-bonus"]={{type="stack-inserter-capacity-bonus", modifier=2}},
                ["braking-force"]={{type="train-braking-force-bonus", modifier=.15}},
                ["worker-robots-storage"]={{type="worker-robot-storage", modifier=row.numeric and "1" or 1}},
                ["research-speed"]={{type="laboratory-speed", modifier=.5}},
                ["laser-shooting-speed"]={{type="gun-speed", modifier=.4,
                  ammo_category=target == "f110" and "laser" or "laser-turret"}},
                ["weapon-shooting-speed"]={
                  {type="gun-speed", ammo_category="bullet", modifier=.3},
                  {type="gun-speed", ammo_category="shotgun-shell", modifier=.4},
                  {type="gun-speed", ammo_category="cannon-shell", modifier=.8},
                  {type="gun-speed", ammo_category="rocket", modifier=.9},
                },
              }
              raw.technology[row.previous].effects = earlier[row.family]
            end
            local function clone(value)
              if type(value) ~= "table" then return value end
              local result = {}
              for key, child in pairs(value) do result[key] = clone(child) end
              return result
            end
            -- Retain the independent historical source terms above while
            -- supplying the other native intervals required by the reader.
            for name, model in pairs(native_chains[target] or {}) do
              local row = raw.technology[name] or {}
              for key, value in pairs(model) do
                if row[key] == nil then row[key] = clone(value) end
              end
              if row.unit.ingredients == nil then row.unit.ingredients = clone(model.unit.ingredients) end
              raw.technology[name] = row
            end
            return raw
          end

          function values_for(target, startup)
            if target == "f013" or target == "f014" then return nil end
            return historical_settings.resolve(target, startup or {})
          end

          function by_name(rows, name)
            for _, row in ipairs(rows) do if row.name == name then return row end end
            return nil
          end

          function assert_projection(target, expected, permitted_extra)
            local actual = constructor.technologies(target, values_for(target), raw_for(target))
            local count, extras = 0, 0
            for id, wanted in pairs(expected) do
              local technology = by_name(actual, id)
              assert(technology, "missing historical continuation " .. id)
              assert(technology.order == wanted.order, "order differs for " .. id)
              assert(same(technology.prerequisites, wanted.prerequisites), "prerequisites differ for " .. id)
              assert(same(technology.effects, wanted.effects), "effects differ for " .. id)
              assert(same(technology.unit.ingredients, wanted.ingredients), "ingredients differ for " .. id)
              assert(technology.unit.time == wanted.unit_time, "research time differs for " .. id)
              local enabled = technology.enabled
              if enabled == nil then enabled = true end
              assert(enabled == wanted.enabled, "enabled differs for " .. id)
              if wanted.numeric then
                assert(technology.unit.count == wanted.unit_count and technology.unit.count_formula == nil,
                  "numeric unit differs for " .. id)
                assert(technology.level == nil and technology.upgrade == nil and technology.max_level == nil,
                  "numeric target invented level fields for " .. id)
              else
                assert(technology.unit.count == nil and technology.unit.count_formula == wanted.unit_count_formula,
                  "formula differs for " .. id)
                assert(technology.level == wanted.first_level and technology.upgrade and technology.max_level == "infinite",
                  "progression fields differ for " .. id)
              end
              assert(technology.hidden == wanted.hidden, "hidden differs for " .. id)
              assert(technology.visible_when_disabled == wanted.visible_when_disabled,
                "visibility differs for " .. id)
              count = count + 1
            end
            for _, technology in ipairs(actual) do
              if expected[technology.name] == nil then
                assert(technology.name == permitted_extra, "historical continuation surface differs")
                extras = extras + 1
              end
            end
            if permitted_extra == nil then
              assert(extras == 0 and count == #actual, "historical continuation surface differs")
            else
              assert(extras == 1 and count + extras == #actual,
                "historical continuation surface differs")
            end
          end
        ''')

    def _to_lua(self, value):
        if isinstance(value, list):
            return self.lua.table_from([self._to_lua(item) for item in value])
        if isinstance(value, dict):
            table = self.lua.table()
            for key, item in value.items():
                table[key] = self._to_lua(item)
            return table
        return value

    @staticmethod
    def _native_array(value):
        return [item for _, item in sorted(value.items(), key=lambda pair: int(pair[0]))]

    def test_selected_targets_preserve_historical_subsets_and_explicit_f018_forward_bridge(self):
        self.lua.execute(r'''
          local counts = {f013=2, f014=2, f015=4, f016=4, f017=5, f018=6, f100=6, f110=6}
          for target, count in pairs(counts) do
            local contract = contracts.for_target(target)
            assert(#contract.rows == count, target)
          end
          for _, target in ipairs({"f013", "f014"}) do
            local rows = constructor.technologies(target, nil, raw_for(target))
            assert(#rows == 2 and rows[1].unit.count and rows[1].unit.count_formula == nil)
          end
          for _, target in ipairs({"f015", "f016"}) do
            local rows = constructor.technologies(target, values_for(target), raw_for(target))
            assert(by_name(rows, "weapon-shooting-speed-7") == nil and by_name(rows, "laser-shooting-speed-8") == nil)
          end
          for _, target in ipairs({"f017"}) do
            local rows = constructor.technologies(target, values_for(target), raw_for(target))
            assert(by_name(rows, "weapon-shooting-speed-7") and by_name(rows, "laser-shooting-speed-8") == nil)
          end
          local f018 = constructor.technologies("f018", values_for("f018"), raw_for("f018"))
          local laser = by_name(f018, "laser-turret-speed-8")
          assert(laser and laser.effects[1].ammo_category == "laser-turret")
          assert(by_name(f018, "laser-shooting-speed-8") == nil and by_name(f018, "worker-robots-speed-6") == nil)
          local f100 = constructor.technologies("f100", values_for("f100"), raw_for("f100"))
          laser = by_name(f100, "laser-turret-speed-8")
          assert(laser and laser.effects[1].ammo_category == "laser-turret")
          assert(by_name(f100, "laser-shooting-speed-8") == nil and by_name(f100, "worker-robots-speed-6") == nil)
          local f110 = constructor.technologies("f110", values_for("f110"), raw_for("f110"))
          assert(by_name(f110, "laser-shooting-speed-8") and by_name(f110, "worker-robots-speed-6") == nil)
        ''')

    def test_f018_forward_laser_bridge_keeps_f100_source_costs_settings_and_canonical_f110_boundary(self):
        """This is current F018 save continuity intent, not the old F100 capture."""
        self.lua.execute(r'''
          local startup = {
            ["mir-max-level-laser-shooting-speed"]={value=8},
            ["mir-effect-per-level-laser-shooting-speed"]={value=75},
            ["mir-research-time-laser-shooting-speed"]={value=0},
          }
          local raw = raw_for("f100")
          local laser = by_name(constructor.technologies("f100", values_for("f100", startup), raw),
            "laser-turret-speed-8")
          assert(laser and laser.level == 8 and laser.upgrade and laser.max_level == 8)
          assert(laser.unit.count_formula == "1*(1025.15625*1.5^(L-8))" and laser.unit.time == 60)
          assert(same(laser.unit.ingredients, {
            {"automation-science-pack", 1}, {"chemical-science-pack", 1}, {"logistic-science-pack", 1},
            {"military-science-pack", 1}, {"utility-science-pack", 1},
          }))
          assert(#laser.effects == 1 and laser.effects[1].type == "gun-speed"
            and laser.effects[1].ammo_category == "laser-turret" and laser.effects[1].modifier == .75)
          assert(same(laser.prerequisites, {
            "chemical-science-pack", "laser-turret-speed-6", "laser-turret-speed-7",
            "logistic-science-pack", "military-science-pack", "utility-science-pack",
          }))

          local retained = by_name(constructor.technologies("f100", values_for("f100", {
            ["mir-max-level-laser-shooting-speed"]={value=7},
          }), raw_for("f100")), "laser-turret-speed-8")
          assert(retained.enabled == false and retained.max_level == "infinite")

          local canonical = by_name(constructor.technologies("f110", values_for("f110"), raw_for("f110")),
            "laser-shooting-speed-8")
          assert(canonical and canonical.effects[1].ammo_category == "laser"
            and by_name(constructor.technologies("f110", values_for("f110"), raw_for("f110")),
              "laser-turret-speed-8") == nil)
        ''')

    def test_f110_laser_bridge_migration_has_only_the_owned_legacy_mapping(self):
        migration = PLAYER / "migrations/more-infinite-research_5.0.0.json"
        self.assertEqual({"technology": [["laser-turret-speed-8", "laser-shooting-speed-8"]]},
                         json.loads(migration.read_text(encoding="utf-8")))

    def test_settings_preserve_disabled_identities_finite_caps_and_historical_formula(self):
        self.lua.execute(r'''
          local raw = raw_for("f017")
          local values = values_for("f017", {
            ["mir-enable-braking-force"]={value=false},
            ["mir-max-level-braking-force"]={value=9},
            ["mir-max-level-inserter-capacity-bonus"]={value=7},
            ["mir-research-time-inserter-capacity-bonus"]={value=0},
            ["mir-effect-per-level-inserter-capacity-bonus"]={value=8},
            ["mir-cost-base-research-speed"]={value=115},
            ["mir-cost-linear-increment-research-speed"]={value=20},
            ["mir-cost-growth-research-speed"]={value=1},
          })
          local rows = constructor.technologies("f017", values, raw)
          local braking = by_name(rows, "braking-force-8")
          assert(braking.enabled == false and braking.max_level == 9)
          local inserter = by_name(rows, "inserter-capacity-bonus-8")
          assert(inserter.enabled == false and inserter.max_level == "infinite")
          assert(inserter.unit.time == 30 and inserter.effects[1].modifier == 4 and inserter.effects[2].modifier == 8)
          local research = by_name(rows, "research-speed-7")
          assert(research.unit.count_formula == "1*(115+20*(L-7))")

          -- Zero retains the legacy named-chain inheritance sentinel.  A
          -- sub-one configured growth also reaches the historical floor.
          values = values_for("f017", {
            ["mir-cost-base-research-speed"]={value=0},
            ["mir-cost-growth-research-speed"]={value=0},
          })
          rows = constructor.technologies("f017", values, raw)
          research = by_name(rows, "research-speed-7")
          assert(research.unit.count_formula == "1*(500)")
          values = values_for("f017", {
            ["mir-cost-base-research-speed"]={value=0},
            ["mir-cost-growth-research-speed"]={value=.5},
          })
          rows = constructor.technologies("f017", values, raw)
          assert(by_name(rows, "research-speed-7").unit.count_formula == "1*(500)")

          rows = constructor.technologies("f017", values_for("f017", {
            ["mir-cost-base-inserter-capacity-bonus"]={value=0},
            ["mir-cost-growth-inserter-capacity-bonus"]={value=0},
          }), raw)
          assert(by_name(rows, "inserter-capacity-bonus-8").unit.count_formula
            == "1*(900.00004921875*1.5^(L-8))")

          -- The base coefficient is L=1. An explicitly retained steep growth
          -- still anchors a zero base from level 7 at exponent 6.
          values = values_for("f017", {
            ["mir-cost-base-inserter-capacity-bonus"]={value=0},
            ["mir-cost-growth-inserter-capacity-bonus"]={value=3.333333333333},
          })
          rows = constructor.technologies("f017", values, raw)
          assert(by_name(rows, "inserter-capacity-bonus-8").unit.count_formula
            == "1*(1999.986000042*3.33333^(L-8))")

          values = values_for("f017", {
            ["mir-max-level-research-speed"]={value=7},
          })
          rows = constructor.technologies("f017", values, raw)
          research = by_name(rows, "research-speed-7")
          assert(research.enabled == nil and research.max_level == 7)

          values = values_for("f018", {
            ["mir-enable-laser-shooting-speed"]={value=false},
            ["mir-effect-per-level-laser-shooting-speed"]={value=75},
          })
          rows = constructor.technologies("f018", values, raw_for("f018"))
          local laser = by_name(rows, "laser-turret-speed-8")
          assert(laser.enabled == false and laser.effects[1].ammo_category == "laser-turret"
            and laser.effects[1].modifier == .75)
        ''')

    def test_named_continuations_ignore_a_predecessor_display_reorder(self):
        for target in ("f013", "f014", "f015", "f016", "f017", "f018", "f100", "f110"):
            with self.subTest(target=target):
                self.lua.globals().target_under_test = target
                self.lua.execute(r'''
                  local target = target_under_test
                  local values = values_for(target)
                  local baseline = constructor.technologies(target, values, raw_for(target))
                  for _, name in ipairs({"inserter-capacity-bonus-7", "worker-robots-storage-3"}) do
                    local raw = raw_for(target)
                    raw.technology[name].order = "modded-display-order"
                    assert(same(constructor.technologies(target, values, raw), baseline), name)
                    assert(raw.technology[name].order == "modded-display-order")
                    raw.technology[name].order = nil
                    assert(same(constructor.technologies(target, values, raw), baseline), name)
                  end
                ''')

    def test_reordered_source_still_needs_a_usable_boundary(self):
        self.lua.execute(r'''
          for _, target in ipairs({"f014", "f017", "f110"}) do
            local function fails(edit)
              local raw = raw_for(target)
              local source = raw.technology["inserter-capacity-bonus-7"]
              source.order = "other"
              edit(raw, source)
              assert(not pcall(constructor.technologies, target, values_for(target), raw), target)
            end
            fails(function(_, source) source.unit.time = 0 end)
            fails(function(_, source) source.unit.count = 0/0 end)
            fails(function(_, source) source.unit.count = math.huge end)
            fails(function(_, source) source.unit.count = 600.5 end)
            fails(function(_, source) source.unit.count = 601; source.unit.count_formula = "L" end)
            fails(function(_, source)
              source.unit.count = 601
              source.effects = {{type="laboratory-speed",modifier=1}}
            end)
            fails(function(_, source)
              source.unit.count = 601
              source.effects[1].modifier, source.effects[2].modifier = 999, .01
            end)
            fails(function(_, source)
              source.unit.count = 601
              source.effects[3] = {type="laboratory-speed", modifier=.1}
            end)
            fails(function(_, source)
              source.unit.count = 601
              source.effects[2] = source.effects[1]
            end)
            fails(function(raw, source)
              raw.technology["inserter-capacity-bonus-6"].unit.count = 401
              source.effects[2].modifier = 3
            end)
            fails(function(raw)
              local earlier = raw.technology["inserter-capacity-bonus-6"]
              earlier.unit.count = 401
              earlier.effects = {{type="laboratory-speed",modifier=2}}
            end)
            fails(function(raw, source)
              source.unit.count = 601
              raw.technology["inserter-capacity-bonus-6"].effects[1].modifier = 7
            end)
            fails(function(raw) raw.tool = {} end)
            fails(function(raw) raw.technology["inserter-capacity-bonus-7"] = nil end)
          end
        ''')

    def test_finite_601_boundary_keeps_fixed_and_configured_historical_terms(self):
        self.lua.execute(r'''
          -- A finite source cost is not an ownership identity. Its exact
          -- captured 600 value must not prevent the valid 601 boundary.
          for _, target in ipairs({"f013", "f014", "f015", "f016", "f017", "f018", "f100", "f110"}) do
            local values = values_for(target)
            local baseline = constructor.technologies(target, values, raw_for(target))
            local raw = raw_for(target)
            raw.technology["inserter-capacity-bonus-7"].unit.count = 601
            local effects = raw.technology["inserter-capacity-bonus-7"].effects
            effects[1], effects[2] = effects[2], effects[1]
            local changed = constructor.technologies(target, values, raw)
            assert(same(changed, baseline), target)
            raw = raw_for(target)
            raw.technology["inserter-capacity-bonus-6"].unit.count = 401
            assert(same(constructor.technologies(target, values, raw), baseline), target)
            raw = raw_for(target)
            local storage = raw.technology["worker-robots-storage-3"]
            storage.unit.count = 451
            storage.effects = {{type="worker-robot-storage", modifier=(target=="f013" or target=="f014") and "1" or 1}}
            assert(same(constructor.technologies(target, values, raw), baseline), target)
            if raw.technology["braking-force-7"] then
              raw = raw_for(target)
              raw.technology["braking-force-7"].unit.count = 651
              raw.technology["research-speed-6"].unit.count = 501
              raw.technology["research-speed-6"].effects = {{type="laboratory-speed", modifier=.6}}
              assert(same(constructor.technologies(target, values, raw), baseline), target)
            end
            if target == "f018" or target == "f100" or target == "f110" then
              raw = raw_for(target)
              local category = target == "f110" and "laser" or "laser-turret"
              local name = target == "f110" and "laser-shooting-speed-" or "laser-turret-speed-"
              raw.technology[name .. "7"].effects = {{type="gun-speed", ammo_category=category, modifier=.5}}
              local earlier = raw.technology[name .. "6"]
              earlier.unit.count = earlier.unit.count + 1
              assert(same(constructor.technologies(target, values, raw), baseline), target)
              earlier.effects[1].ammo_category = "bullet"
              assert(not pcall(constructor.technologies, target, values, raw), target)
            end
          end

          -- The finite weapon level also rewards shells and rockets. Only
          -- the two specified MIR categories continue onto the next level.
          for _, target in ipairs({"f017", "f018", "f100", "f110"}) do
            local raw, values = raw_for(target), values_for(target)
            local weapon = raw.technology["weapon-shooting-speed-6"]
            local baseline = constructor.technologies(target, values, raw)
            weapon.unit.count = 601
            weapon.effects = {
              {type="gun-speed", ammo_category="rocket", modifier=1.3},
              {type="gun-speed", ammo_category="shotgun-shell", modifier=.4},
              {type="gun-speed", ammo_category="cannon-shell", modifier=1.5},
              {type="gun-speed", ammo_category="bullet", modifier=.4},
            }
            assert(same(constructor.technologies(target, values, raw), baseline), target)
            weapon.effects[3].ammo_category = "bullet"
            assert(not pcall(constructor.technologies, target, values, raw), target)
          end

          -- The 0.13/0.14 editions retain their historical fixed numeric
          -- identity even though their finite source count can differ.
          for _, target in ipairs({"f013", "f014"}) do
            local raw = raw_for(target)
            raw.technology["inserter-capacity-bonus-7"].unit.count = 601
            local inserter = by_name(constructor.technologies(target, nil, raw), "inserter-capacity-bonus-8")
            assert(inserter.unit.count == 914489 and inserter.unit.count_formula == nil, target)
          end

          -- Zero values retain their documented inheritance meaning. This
          -- newly admitted 601/400 pair legitimately changes only the
          -- zero/inherited formula and source-time result.
          local startup = {
            ["mir-cost-base-inserter-capacity-bonus"]={value=0},
            ["mir-cost-growth-inserter-capacity-bonus"]={value=0},
            ["mir-research-time-inserter-capacity-bonus"]={value=0},
          }
          local values = values_for("f017", startup)
          local baseline = by_name(constructor.technologies("f017", values, raw_for("f017")),
            "inserter-capacity-bonus-8")
          local raw = raw_for("f017")
          raw.technology["inserter-capacity-bonus-7"].unit.count = 601
          local inherited = by_name(constructor.technologies("f017", values, raw), "inserter-capacity-bonus-8")
          assert(inherited.unit.count_formula ~= baseline.unit.count_formula)
          assert(string.find(inherited.unit.count_formula, "1.5025^(L-8)", 1, true))
          assert(inherited.unit.time == 30)
        ''')

    def test_inheriting_changed_counts_requires_a_payable_first_level(self):
        self.lua.execute(r'''
          for _, target in ipairs({"f017", "f110"}) do
            local raw = raw_for(target)
            local prior = raw.technology["inserter-capacity-bonus-6"].unit
            local last = raw.technology["inserter-capacity-bonus-7"].unit
            local inherited = values_for(target, {
              ["mir-cost-base-inserter-capacity-bonus"]={value=0},
              ["mir-cost-growth-inserter-capacity-bonus"]={value=0},
            })
            local function formula(values)
              return by_name(constructor.technologies(target, values, raw),
                "inserter-capacity-bonus-8").unit.count_formula
            end
            local fixed = formula(values_for(target))
            prior.count, last.count = 1000000000, 2000000000
            assert(formula(inherited) == "1*(4000000000*2^(L-8))", target)
            -- A 4x ratio would ask for 6.4 billion. Leaving the earlier level
            -- at its stock 400 makes that ratio even larger.
            for _, previous in ipairs({400000000, 400}) do
              prior.count, last.count = previous, 1600000000
              local ok, reason = pcall(formula, inherited)
              assert(not ok and reason:find("first research price is not payable", 1, true), target)
              assert(formula(values_for(target)) == fixed, target)
              assert(prior.count == previous and last.count == 1600000000, target)
            end
          end
        ''')

    def test_historical_cost_fixture_checks_the_constructed_terms(self):
        fixture = TESTS / "fixtures/maintenance-historical-cost"
        self.lua.globals().fixture_path = fixture.as_posix()
        self.lua.execute(r'''
          for _, target in ipairs({"f013", "f014", "f015", "f016", "f017", "f018", "f100", "f110", "f017-inherited"}) do
            local key = target:sub(1, 4)
            local mode = (key == "f013" or key == "f014") and "numeric"
              or (target == key and "fixed" or "inherited")
            package.loaded["mir-historical-price-mode"] = mode
            data = {raw=raw_for(key)}
            settings = {startup={}}
            if mode == "inherited" then
              for _, spec in ipairs(historical_settings.prototypes(key)) do
                data.raw[spec.type] = data.raw[spec.type] or {}
                data.raw[spec.type][spec.name] = spec
              end
              dofile(fixture_path .. "/settings-updates.lua")
              for _, kind in ipairs({"int-setting", "double-setting"}) do
                for name, spec in pairs(data.raw[kind]) do settings.startup[name] = {value=spec.default_value} end
              end
            end
            dofile(fixture_path .. "/data.lua")
            for _, technology in ipairs(constructor.technologies(key, values_for(key, settings.startup), data.raw)) do
              data.raw.technology[technology.name] = technology
            end
            dofile(fixture_path .. "/data-final-fixes.lua")
            data.raw.technology["inserter-capacity-bonus-8"].unit.count_formula = "1"
            assert(not pcall(dofile, fixture_path .. "/data-final-fixes.lua"))
          end
        ''')

    def test_named_preflight_rejects_foreign_or_infinite_sources_before_output(self):
        self.lua.execute(r'''
          local values, raw = values_for("f110"), raw_for("f110")
          raw.technology["laser-shooting-speed-7"].max_level = "infinite"
          local delegated = constructor.technologies("f110", values, raw)
          assert(#delegated == 5 and not by_name(delegated, "laser-shooting-speed-8"))
          assert(raw.technology["laser-shooting-speed-7"].max_level == "infinite")

          raw = raw_for("f017")
          raw.technology["braking-force-7"].unit.count = 0
          local ok, message = pcall(constructor.technologies, "f017", values_for("f017"), raw)
          assert(not ok and string.find(message, "no finite source count for braking-force-7", 1, true))

          raw = raw_for("f110")
          raw.technology["laser-shooting-speed-7"].max_level = 6
          ok, message = pcall(constructor.technologies, "f110", values_for("f110"), raw)
          assert(not ok and string.find(message, "laser-shooting-speed", 1, true))

          raw = raw_for("f017")
          raw.technology["research-speed-7"] = {max_level="infinite"}
          ok, message = pcall(constructor.technologies, "f017", values_for("f017"), raw)
          assert(not ok and string.find(message, "identity is already owned: research-speed-7", 1, true))

          raw = raw_for("f018")
          raw.technology["laser-turret-speed-7"].unit.count = 0
          ok, message = pcall(constructor.technologies, "f018", values_for("f018"), raw)
          assert(not ok and string.find(message,
            "no finite source count for laser-turret-speed-7", 1, true))

          raw = raw_for("f100")
          raw.technology["laser-turret-speed-7"] = nil
          ok, message = pcall(constructor.technologies, "f100", values_for("f100"), raw)
          assert(not ok and string.find(message, "laser-turret-speed", 1, true))
        ''')

    def test_outputs_are_detached_and_use_only_named_source_rows(self):
        self.lua.execute(r'''
          local raw = raw_for("f110")
          raw.technology["worker-robots-speed-5"] = {max_level="infinite", unit={count=1, time=1}}
          local first = constructor.technologies("f110", values_for("f110"), raw)
          local laser = by_name(first, "laser-shooting-speed-8")
          laser.effects[1].modifier = 999
          laser.prerequisites[1] = "foreign"
          local second = constructor.technologies("f110", values_for("f110"), raw)
          laser = by_name(second, "laser-shooting-speed-8")
          assert(laser.effects[1].modifier == .5 and laser.prerequisites[1] == "chemical-science-pack")
        ''')

    def test_portable_native_characterization_matches_default_projection(self):
        """This is historical characterization, never MIR5 native qualification."""
        oracle = json.loads(ORACLE.read_text(encoding="utf-8"))
        self.assertEqual(oracle["schema"], 1)
        self.assertEqual(oracle["kind"], "MIR5HistoricalContinuationNativeCharacterizationV1")
        self.assertEqual(oracle["status"], "historical-characterization-not-mir5-native-qualification")
        self.assertTrue(oracle["limits"]["captured_fields_only"])
        self.assertIn("retains", oracle["limits"]["retained_disabled_identity"])
        admission = oracle["admission_evidence"]
        self.assertEqual(admission["kind"], "hash-verified-local-engine-base-prototype-and-archived-planner-evidence")
        self.assertIn("omits raw max_level", admission["finite_predecessor_policy"])
        self.assertEqual(len(admission["engine_sources"]), 7)
        for source in admission["engine_sources"]:
            self.assertRegex(source["factorio_version"], r"^(0\.1[3-7]|1\.[01])$")
            for member in source["files"]:
                self.assertTrue(member["path"].startswith("D:\\Programs\\Factorio\\"))
                self.assertRegex(member["sha256"], r"^[A-F0-9]{64}$")
        resolver = admission["archived_formula_resolver"]
        self.assertRegex(resolver["archive_sha256"], r"^[A-F0-9]{64}$")
        self.assertIn("base setting 0 inherits predecessor_count / growth^(first_level - 1)", resolver["rules"])

        self.lua.globals().admission_facts = self._to_lua(admission["named_predecessor_facts"])
        self.lua.execute(r'''
          for _, target in ipairs({"f013", "f014", "f015", "f016", "f017", "f100", "f110"}) do
            for _, row in ipairs(contracts.for_target(target).rows) do
              -- The portable F100 capture has five observed continuations.
              -- Its new legacy laser row is checked above as explicit F018
              -- forward-preservation intent, never relabelled historical
              -- native evidence.
              if not (target == "f100" and row.id == "laser-turret-speed-8") then
                local fact = admission_facts[row.id]
                assert(fact and row.predecessor == fact.predecessor.id and row.previous == fact.previous.id)
                assert(row.expected_predecessor_count == fact.predecessor.unit_count)
                assert(row.expected_previous_count == fact.previous.unit_count and row.order == fact.predecessor.order)
                assert(fact.raw_max_level == "omitted-native-finite-default")
              end
            end
          end
        ''')

        expected_counts = {"f013": 2, "f014": 2, "f015": 4, "f016": 4, "f017": 5, "f100": 5, "f110": 6}
        for capture in oracle["captures"]:
            target = capture["target"]
            with self.subTest(target=target):
                source = capture["source"]
                self.assertTrue(source["path"].startswith("C:\\"))
                self.assertRegex(source["sha256"], r"^[A-F0-9]{64}$")
                self.assertEqual(len(capture["technologies"]), expected_counts[target])

                expected = {}
                for observed in capture["technologies"]:
                    definition = observed["definition"]
                    numeric = "unit_count_formula" not in definition
                    identifier = observed["id"]
                    first_level = int(identifier.rsplit("-", 1)[1])
                    expected[identifier] = {
                        "effects": self._native_array(definition["effects"]),
                        "prerequisites": self._native_array(definition["prerequisites"]),
                        "ingredients": [
                            [ingredient["name"], ingredient["amount"]]
                            for ingredient in self._native_array(definition["ingredients"])
                        ],
                        "order": definition["order"],
                        "unit_time": definition["unit_energy"] // 60,
                        "enabled": observed.get("enabled", True),
                        "numeric": numeric,
                        "hidden": definition.get("hidden"),
                        "visible_when_disabled": observed.get("visible_when_disabled"),
                        "first_level": first_level,
                    }
                    if numeric:
                        expected[identifier]["unit_count"] = definition["unit_count"]
                    else:
                        expected[identifier]["unit_count_formula"] = definition["unit_count_formula"]
                self.lua.globals().native_expected = self._to_lua(expected)
                permitted_extra = ', "laser-turret-speed-8"' if target == "f100" else ""
                self.lua.execute(f'assert_projection("{target}", native_expected{permitted_extra})')


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lua-runtime-dir", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.lua_runtime_dir.resolve(strict=True)))
    from lupa.lua52 import LuaRuntime
    result = unittest.TextTestRunner(verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(HistoricalContinuationTests)
    )
    sys.exit(0 if result.wasSuccessful() else 1)
