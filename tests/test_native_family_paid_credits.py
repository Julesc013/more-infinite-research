"""Independent contribution-mask/unfinished-work controls for five MIR families.

Fake native technologies expose signed completed-level effects. No engine,
save, renderer or scientific-work qualification follows from these controls.
"""
import argparse
import json
import math
import struct
from pathlib import Path
import sys
import unittest

from generator_world import build_generator_world, lua_table, plain_lua, read_generator_fixture_inputs
from bootstrap_control_world import install_bootstrap_control_world
from native_credit_world import build_native_credit_runtime_world, install_native_family_paid_world


ROOT = Path(__file__).resolve().parents[1]
SCIENCE_SOURCE_ORACLE, K2SO_MATERIAL_NATIVE = read_generator_fixture_inputs()


class NativeFamilyPaidCreditsTests(unittest.TestCase):
    def setUp(self):
        self.lua = build_native_credit_runtime_world(
            LuaRuntime, target="f210", source_root=ROOT / "source"
        )
        install_native_family_paid_world(self.lua, target="f210")

    FAMILIES = ("research_low_density_structure", "research_plastic",
                "research_processing_unit", "research_rocket_fuel", "research_steel")

    def minimum_pipeline(self, target):
        """Run real settings/data stages; only the native scalar is an oracle."""
        stage = build_generator_world(
            LuaRuntime, source_root=ROOT / "source",
            science_sources=SCIENCE_SOURCE_ORACLE["profiles"],
            material_native=K2SO_MATERIAL_NATIVE,
        )
        stage.globals().case_target = target
        stage.execute(r'''
          local t=require("platform.target");t.id=case_target
          local base=case_target=="f200" and "2.0.77" or "2.1.23"
          t.factorio_version=case_target=="f200" and "2.0" or "2.1";t.minimum_base=base
          mods={base=base};package.loaded["research.settings"]=nil;config=require("research.settings")
          local startup={};minimum_settings={}
          for _,row in ipairs(config.prototypes())do
            startup[row.name]={value=row.default_value}
            for _,family in ipairs({"research_low_density_structure","research_plastic",
                "research_processing_unit","research_rocket_fuel","research_steel"})do
              if row.name=="ips-effect-per-level-"..family then
                assert(row.minimum_value==.01 and row.hidden~=true)
                startup[row.name].value=.01;minimum_settings[family]=true
              end
            end
          end
          settings,data,helpers,log={startup=startup},full_world(mods,true),nil,function()end
          function data:extend(rows)
            self.writes=self.writes+1;self.emitted=rows
            for _,row in ipairs(rows)do self.raw[row.type]=self.raw[row.type] or {};self.raw[row.type][row.name]=row end
          end
          dofile(player_root.."/data.lua");dofile(data_final_path)
          emitted_groups=data.raw["mod-data"]["more-infinite-research-native-adoptions"].data.credits
          emitted_prototypes=data.raw.technology
          local resolved=config.resolve(startup)
          for family in pairs(minimum_settings)do
            assert(resolved.streams[family].effect_percent==.01 and #emitted_groups[family]==1)
            local row=emitted_groups[family][1];assert(row.change==.0001)
          end
        ''')
        g = stage.globals()
        return (plain_lua(g.emitted_groups),
                plain_lua(g.emitted_prototypes))

    def minimum_runtime(self, target, family, pipeline):
        self.setUp()
        groups, prototypes = pipeline
        row = next(row for row in self.observed_oracle(target)["cases"]
                   if float(row["authored_literal"]) == .0001)
        self.assertEqual(0 if target == "f200" else 1, row["native_units"])
        g = self.lua.globals()
        g.case_family, g.case_target = family, target
        g.emitted_groups = lua_table(self.lua, {family: groups[family]})
        g.emitted_prototypes = lua_table(self.lua, prototypes)
        g.native_units = row["native_units"]
        self.lua.execute(r'''
          GROUPS=emitted_groups
          local base=case_target=="f200" and "2.0.77" or "2.1.23"
          reload_credits({base=base,["more-infinite-research"]=case_target=="f200" and "5.0.20011" or "5.0.21011"},case_target)
          native_change=case_target=="f200" and 0 or native_units/10000
          d=native_credit_definitions.collected_descriptors(GROUPS)[1]
          force=make_collected_force(1,1,{[d.key]=true})
          for _,id in ipairs({d.main_id,d.positive_id,d.negative_id})do
            local prototype=emitted_prototypes[id]
            assert(prototype.max_level=="infinite" and #prototype.effects==1)
            prototype.level=prototype.level or 1;prototype.max_level=UINT32_MAX
            local effect=prototype.effects[1]
            assert(effect.recipe==d.recipe and math.abs(effect.change)==.0001)
            effect.change=id==d.negative_id and -native_change or native_change
            force._states[id].prototype=prototype
          end
          main=force.technologies[d.main_id];positive=force.technologies[d.positive_id]
          negative=force.technologies[d.negative_id];foreign=force.technologies.foreign
          foreign.saved_progress=.27;queue={main,foreign};force.research_queue=queue
          force.current_research=main;main.saved_progress=.31
          function effective_contribution()
            local function completed(t)return t.level-1+(t.researched and 1 or 0)end
            local total=completed(positive)*positive.prototype.effects[1].change
              +completed(negative)*negative.prototype.effects[1].change
            for _,e in ipairs(main.prototype.effects)do total=total+completed(main)*e.change end
            return total
          end
          function assert_partial_and_foreign()
            assert(force.research_queue==queue and queue[1]==main and queue[2]==foreign
              and force.current_research==main and force.research_progress==.42
              and main.saved_progress==.31 and foreign.saved_progress==.27)
            no_foreign_write(force)
          end
          function minimum_mask(included,private)
            set_mask(force,included and {[d.key]=true} or {},private)
            if included then main.prototype.effects[1].change=native_change end
          end
        ''')

    def test_valid_minimum_settings_data_pipeline_initializes_all_five_families(self):
        for target in ("f200", "f210"):
            pipeline = self.minimum_pipeline(target)
            for family in self.FAMILIES:
                with self.subTest(target=target, family=family):
                    self.minimum_runtime(target, family, pipeline)
                    self.lua.execute(r'''
                      native_credits.on_init()
                      local r=record(force,d.family,d.recipe)
                      assert(r.included and r.offset==0 and r.completed==0 and not r.private
                        and r.pending==0 and r.payable and main.level==1)
                      assert(positive.level==1 and negative.level==1 and effective_contribution()==0)
                      assert(native_change==(case_target=="f200" and 0 or .0001))
                      for _,state in pairs(force._states)do assert(state.writes.level==0 and state.writes.enabled==0) end
                      assert_partial_and_foreign()
                    ''')

    def test_zero_native_reward_retains_integer_paid_counts_and_unfinished_work(self):
        pipeline = self.minimum_pipeline("f200")
        for family in self.FAMILIES:
            with self.subTest(family=family):
                self.minimum_runtime("f200", family, pipeline)
                self.lua.execute(r'''
                  native_credits.on_init();advance(force,d.main_id,4,false)
                  native_credits.on_configuration_changed()
                  local r=record(force,d.family,d.recipe)
                  assert(r.offset==0 and r.completed==3 and effective_contribution()==0)
                  minimum_mask(false,true);native_credits.on_configuration_changed()
                  r=record(force,d.family,d.recipe)
                  assert(r.offset==3 and r.completed==3 and r.private and not r.included
                    and r.payable and r.pending==1 and native_credits.needs_research_events())
                  assert(positive.level==4 and negative.level==1 and effective_contribution()==0)
                  -- A known queued paid mask, not the zero aggregate, proves
                  -- this one completion. A duplicate event cannot mint a count.
                  advance(force,d.main_id,4,true)
                  native_credits.on_research_finished({research=main,by_script=false})
                  assert(r.offset==4 and r.completed==4 and r.pending==0 and not r.payable)
                  assert(positive.level==5 and negative.level==1 and effective_contribution()==0)
                  native_credits.on_research_finished({research=main,by_script=false})
                  assert(r.offset==4 and positive.level==5 and not native_credits.needs_research_events())
                  minimum_mask(true,false);native_credits.on_configuration_changed()
                  r=record(force,d.family,d.recipe)
                  assert(r.offset==0 and r.completed==4 and r.included and not r.private
                    and r.pending==0 and r.payable)
                  assert(positive.level==1 and negative.level==1 and main.level==4 and main.researched)
                  assert(effective_contribution()==0);assert_partial_and_foreign()
                ''')

    def test_zero_native_reward_refuses_corrupt_named_shapes_before_writes(self):
        pipeline = self.minimum_pipeline("f200")
        opponents = {
            "main-nonzero": 'main.prototype.effects[1].change=.0001',
            "main-near-zero": 'main.prototype.effects[1].change=5e-9',
            "negative-nonzero": 'negative.prototype.effects[1].change=-.0001',
            "negative-near-zero": 'negative.prototype.effects[1].change=-5e-9',
            "positive-nonzero": 'positive.prototype.effects[1].change=.01',
            "negative-recipe": 'negative.prototype.effects[1].recipe="foreign"',
            "main-duplicate": 'main.prototype.effects[2]=main.prototype.effects[1]',
            "carrier-extra": 'positive.prototype.effects[2]=positive.prototype.effects[1]',
            "carrier-visible": 'positive.prototype.hidden=false',
            "carrier-enabled": 'negative.prototype.enabled=true',
            "carrier-max": 'positive.prototype.max_level=99',
            "main-identity": 'main.prototype.name="foreign"',
            "noninteger-count": 'advance(force,d.positive_id,1.5,false)',
            "false-completion": 'force._states[d.negative_id].researched=0',
            "foreign-custody": '''foreign_creation=d.positive_id
              reload_credits({base="2.0.77",["more-infinite-research"]="5.0.20011"},"f200")''',
        }
        for family in self.FAMILIES:
            for name, corrupt in opponents.items():
                with self.subTest(family=family, opponent=name):
                    self.minimum_runtime("f200", family, pipeline)
                    self.lua.globals().corrupt = corrupt
                    self.lua.execute(r'''
                      local ok=pcall(function()assert(loadstring(corrupt))();native_credits.on_init()end)
                      assert(not ok and storage.mir_native_credits==nil)
                      for _,state in pairs(force._states)do assert(state.writes.level==0 and state.writes.enabled==0) end
                      assert_partial_and_foreign()
                    ''')

    def test_zero_native_reward_cannot_prove_unknown_or_inconsistent_paid_history(self):
        pipeline = self.minimum_pipeline("f200")
        for family in self.FAMILIES:
            for opponent in ("unknown-paid", "unknown-private-work", "unproven-offset",
                             "saved-offset", "missing-mask", "backwards-completed"):
                with self.subTest(family=family, opponent=opponent):
                    self.minimum_runtime("f200", family, pipeline)
                    self.lua.globals().opponent = opponent
                    self.lua.execute(r'''
                      local state,records,history,r
                      if opponent=="saved-offset" or opponent=="missing-mask" or opponent=="backwards-completed" then
                        native_credits.on_init();state=storage.mir_native_credits
                        records=state.forces[1];history=state.families[1];r=records[d.key]
                        if opponent=="saved-offset" then r.offset=1 end
                        if opponent=="missing-mask" then state.families[1]=nil end
                        if opponent=="backwards-completed" then r.completed=1 end
                      elseif opponent=="unknown-paid" then advance(force,d.main_id,4,false)
                      elseif opponent=="unknown-private-work" then minimum_mask(false,true)
                      else advance(force,d.positive_id,2,false) end
                      local before=r and {r.included,r.offset,r.private,r.payable,r.pending,r.completed}
                      local ok=pcall(native_credits.on_configuration_changed,{
                        mod_startup_settings_changed=false,mod_changes={}})
                      assert(not ok and storage.mir_native_credits==state)
                      if state then
                        assert(state.forces[1]==records and records[d.key]==r)
                        assert(opponent=="missing-mask" and state.families[1]==nil
                          or opponent~="missing-mask" and state.families[1]==history)
                        local after={r.included,r.offset,r.private,r.payable,r.pending,r.completed}
                        for i=1,6 do assert(after[i]==before[i]) end
                      end
                      for _,s in pairs(force._states)do assert(s.writes.level==0 and s.writes.enabled==0) end
                      assert_partial_and_foreign()
                    ''')

    def test_unconstructed_noncollected_carrier_is_an_optional_absence(self):
        self.lua.execute(r'''
          -- Neither the data-stage declaration nor any named holder is
          -- present. This is optional absence, unlike a zero-valued emitted
          -- carrier whose authenticated raw scalar is still nonzero.
          GROUPS={};reload_credits()
          local force={index=1,valid=true,technologies={}};game.forces[1]=force
          native_credits.on_init()
          assert(ledger(force,"copper-plate")==nil)
        ''')

    def test_undeclared_zero_fixed_carriers_refuse_before_writes(self):
        self.lua.execute(r'''
          GROUPS={};reload_credits()
          local force=make_force(1,nil,nil,nil,{["copper-plate"]=0});game.forces[1]=force
          local positive=holder(force,"copper-plate","positive")
          local negative=holder(force,"copper-plate","negative")
          local ok, message=pcall(native_credits.on_init)
          assert(not ok and tostring(message):find("undeclared-fixed-credit-present",1,true))
          assert(storage.mir_native_credits==nil and positive.level==1 and negative.level==1)
          for _,state in pairs(force._states)do
            assert(state.writes.level==0 and state.writes.enabled==0)
          end
        ''')

    def precision_attempt(self, target, family, authored, actual=None, units=None):
        self.setUp()
        g = self.lua.globals()
        g.case_family, g.case_target = family, target
        g.case_base = "2.0.77" if target == "f200" else "2.1.23"
        g.case_mir = "5.0.20011" if target == "f200" else "5.0.21011"
        g.authored_change = authored
        if units is not None:
            if target == "f200":
                g.native_change = struct.unpack("<f", struct.pack("<f", units / 100))[0]
            else:
                # The native probe compared this exact Lua operation with the
                # actual effect. Its static unit count is independent of MIR.
                g.native_units = units
                self.lua.execute("native_change=native_units/10000")
        else:
            g.native_change = actual
        self.lua.execute(r'''
          GROUPS={[case_family]={{recipe="multi-native",change=authored_change}}}
          reload_credits({base=case_base,["space-age"]=case_base,
            ["more-infinite-research"]=case_mir},case_target)
          local force=make_collected_force(1,1,{[key(case_family,"multi-native")]=true})
          for _,d in ipairs(native_credit_definitions.collected_descriptors(GROUPS))do
            force.technologies[d.main_id].prototype.effects[1].change=native_change
            force.technologies[d.positive_id].prototype.effects[1].change=native_change
            force.technologies[d.negative_id].prototype.effects[1].change=
              type(native_change)=="number" and -native_change or native_change
          end
          local foreign=force.technologies.foreign;foreign.saved_progress=.27
          local queue={foreign};force.research_queue=queue
          observed_ok,observed_error=pcall(native_credits.on_init)
          assert(force.research_queue==queue and queue[1]==foreign
            and foreign.saved_progress==.27 and foreign.level==3)
          if not observed_ok then
            assert(storage.mir_native_credits==nil,"failed preflight wrote storage")
            for _,state in pairs(force._states)do
              assert(state.writes.level==0 and state.writes.enabled==0,
                "failed preflight wrote native state")
            end
          end
          no_foreign_write(force)
        ''')
        return bool(g.observed_ok), str(g.observed_error)

    @staticmethod
    def observed_oracle(target):
        path = ROOT / "tests/fixtures" / ("native-effect-conversion-" + target + ".json")
        oracle = json.loads(path.read_text())
        assert oracle["target"] == target
        assert len(oracle["cases"]) == (20 if target == "f200" else 36)
        assert all(type(row["native_units"]) is int for row in oracle["cases"])
        if target == "f210":
            assert all(row["actual_equals_round4_divide"] is True for row in oracle["cases"])
        return oracle

    def test_native_effect_precision_on_init_across_all_five_families(self):
        for target in ("f200", "f210"):
            for row in self.observed_oracle(target)["cases"]:
                authored, units = float(row["authored_literal"]), row["native_units"]
                if authored <= 0:
                    continue  # Signed carrier symmetry is exercised by each positive tuple.
                for family in self.FAMILIES:
                    with self.subTest(target=target, family=family, authored=authored):
                        ok, error = self.precision_attempt(target, family, authored, units=units)
                        self.assertTrue(ok, error)

    def test_adjacent_actual_native_quanta_refuse_before_writes(self):
        for target in ("f200", "f210"):
            for row in self.observed_oracle(target)["cases"]:
                authored, units = float(row["authored_literal"]), row["native_units"]
                if authored <= 0:
                    continue
                for opponent in (units - 1, units + 1):
                    for family in self.FAMILIES:
                        with self.subTest(target=target, family=family, authored=authored, units=opponent):
                            ok, error = self.precision_attempt(target, family, authored, units=opponent)
                            self.assertFalse(ok, error)

    def test_former_float32_f210_fixture_is_an_opponent_not_native_evidence(self):
        # Preserve Aero aab51b88's original tuples and former verdicts. Native
        # r02/r03 disproved this transport for F210; only the exact quarter
        # happens to be the same value in both representations.
        cases = [(str(v), v, v, True) for v in (.1, .17, .25, .3, .7, 1.17, 3.3)]
        cases += [
            ("four-decimal-example", .56789, .5678, True),
            ("different-effect", .3, .31, False), ("zero", .3, 0, False),
            ("negative", .3, -.3, False), ("one-quantum-low", .3, .2999, False),
            ("one-quantum-high", .3, .3001, False), ("below-truncated", .56789, .5677, False),
            ("above-truncated", .56789, .5679, False), ("large-valid", 999.1, 999.1, True),
            ("large-quantum-low", 999.1, 999.0999, False),
            ("large-quantum-high", 999.1, 999.1001, False),
        ]
        for name, authored, supplied, former_wanted in cases:
            for family in self.FAMILIES:
                with self.subTest(case=name, family=family, former_verdict=former_wanted):
                    actual = struct.unpack("<f", struct.pack("<f", supplied))[0]
                    ok, error = self.precision_attempt("f210", family, authored, actual=actual)
                    self.assertEqual(name == "0.25", ok, error)

    def precision_functions(self):
        # Inspect private closures only in this host test; no production API or
        # diagnostic hook exists. Expected bit patterns come from Python struct.
        self.lua.execute(r'''
          local function upvalue(fn,wanted)
            for i=1,100 do
              local name,value=debug.getupvalue(fn,i)
              if name==wanted then return value end
              if name==nil then break end
            end
            error("missing private test subject "..wanted)
          end
          local observations=upvalue(native_credits.preflight_family_transition,"family_observations")
          local inspect=upvalue(observations,"inspect_with_mask")
          precision_match=upvalue(inspect,"native_effect_change_matches")
          precision_binary32=upvalue(precision_match,"binary32")
        ''')
        return self.lua.globals().precision_match, self.lua.globals().precision_binary32

    def test_binary32_rne_normal_subnormal_ties_zero_and_overflow(self):
        _, cast = self.precision_functions()
        tie = 1 + 2 ** -24
        values = [0.0, -0.0, 2 ** -149, 2 ** -150, 3 * 2 ** -150,
                  math.nextafter(2 ** -150, math.inf),
                  (2 ** 23 - 1) * 2 ** -149, (2 ** 23 - .5) * 2 ** -149,
                  2 ** -126, tie, math.nextafter(tie, 0), math.nextafter(tie, math.inf),
                  1 + 3 * 2 ** -24, (2 - 2 ** -23) * 2 ** 127,
                  (2 - 2 ** -24) * 2 ** 127, 1e300, math.inf, math.nan]
        reciprocal = self.lua.eval("function(v)return 1/precision_binary32(v)end")
        for value in values + [-v for v in values if v != 0]:
            with self.subTest(value=value):
                try:
                    expected = struct.unpack("<f", struct.pack("<f", value))[0]
                except OverflowError:
                    expected = math.copysign(math.inf, value)
                actual = cast(value)
                if math.isnan(expected):
                    self.assertTrue(math.isnan(actual))
                else:
                    self.assertEqual(expected, actual)
                    if expected == 0:
                        # Lupa can marshal Lua zero as Python int0; inspect its
                        # sign inside Lua rather than losing it at the bridge.
                        self.assertEqual(math.copysign(math.inf, expected), reciprocal(value))

    def test_precision_range_nonfinite_false_and_zero_corruption(self):
        cases = [("f200", 327.67, 32767, True), ("f200", 327.68, 1, False),
                 ("f210", 1000, 10000000, True), ("f210", 1000.00001, 10000000, False),
                 ("f200", 2 ** -149, 0, True), ("f210", .00001, 0, True),
                 ("f200", .3, 0, False), ("f210", .3, 0, False)]
        for target, authored, units, wanted in cases:
            for family in self.FAMILIES:
                with self.subTest(target=target, authored=authored, family=family):
                    ok, error = self.precision_attempt(target, family, authored, units=units)
                    self.assertEqual(wanted, ok, error)
        for actual in (False, True, math.nan, math.inf, -math.inf):
            for target in ("f200", "f210"):
                ok, error = self.precision_attempt(target, "research_steel", .3, actual=actual)
                self.assertFalse(ok, error)
        self.setUp()
        match, _ = self.precision_functions()
        for actual, authored in ((False, .3), (.3, False), (.3, 0), (.3, -.3),
                                 (.3, math.nan), (.3, math.inf), (math.inf, .3)):
            self.assertFalse(match(actual, authored))
        self.lua.execute('require("platform.target").id="unqualified"')
        self.assertFalse(match(.3, .3))

    def test_native_precision_keeps_paid_credit_and_foreign_partial_work(self):
        for target, family in ((t, f) for t in ("f200", "f210") for f in self.FAMILIES):
            with self.subTest(target=target, family=family):
                self.setUp()
                self.lua.globals().case_family = family
                self.lua.globals().case_target = target
                self.lua.globals().case_base = "2.0.77" if target == "f200" else "2.1.23"
                self.lua.globals().case_mir = "5.0.20011" if target == "f200" else "5.0.21011"
                if target == "f200":
                    self.lua.globals().native_change = struct.unpack("<f", struct.pack("<f", 30 / 100))[0]
                else:
                    self.lua.execute("native_change=3000/10000")
                self.lua.execute(r'''
                  GROUPS={[case_family]={{recipe="multi-native",change=.3}}}
                  reload_credits({base=case_base,["space-age"]=case_base,
                    ["more-infinite-research"]=case_mir},case_target)
                  local force=make_collected_force(1,1,{[key(case_family,"multi-native")]=true})
                  local d=native_credit_definitions.collected_descriptors(GROUPS)[1]
                  local main=force.technologies[d.main_id]
                  local positive,negative=force.technologies[d.positive_id],force.technologies[d.negative_id]
                  main.prototype.effects[1].change=native_change
                  positive.prototype.effects[1].change=native_change
                  negative.prototype.effects[1].change=-native_change
                  local foreign=force.technologies.foreign;foreign.saved_progress=.27
                  local queue={foreign};force.research_queue=queue
                  native_credits.on_init();advance(force,d.main_id,4,false)
                  local earned=3*native_change
                  set_mask(force,{},true);native_credits.on_configuration_changed()
                  assert(record(force,case_family,"multi-native").offset==3)
                  assert(positive.level==4 and negative.level==1 and main.level==4)
                  close((positive.level-negative.level)*positive.prototype.effects[1].change,earned)
                  set_mask(force,{[key(case_family,"multi-native")]=true})
                  main.prototype.effects[1].change=native_change
                  native_credits.on_configuration_changed()
                  assert(record(force,case_family,"multi-native").offset==0)
                  assert(positive.level==1 and negative.level==1 and main.level==4)
                  close((main.level-1)*main.prototype.effects[1].change,earned)
                  assert(force.research_queue==queue and queue[1]==foreign and foreign.saved_progress==.27)
                  no_foreign_write(force)
                ''')

    def test_invalid_family_error_is_printable_and_preserves_preflight(self):
        self.lua.execute(r'''
          GROUPS={research_low_density_structure={{recipe="multi-native",change=.3}}};reload_credits()
          local force=make_collected_force(1,1,{[key("research_low_density_structure","multi-native")]=true})
          local d=native_credit_definitions.collected_descriptors(GROUPS)[1]
          force.technologies[d.main_id].prototype.effects[1].change=.31
          force.technologies[d.positive_id].prototype.effects[1].change=.31
          force.technologies[d.negative_id].prototype.effects[1].change=-.31
          local ok,message=pcall(native_credits.on_init)
          assert(not ok and storage.mir_native_credits==nil)
          for _,state in pairs(force._states)do
            assert(state.writes.level==0 and state.writes.enabled==0)
          end
          no_foreign_write(force)
          observed_error=tostring(message)
        ''')
        message = self.lua.globals().observed_error
        self.assertIn('family="research_low_density_structure"', message)
        self.assertIn('recipe="multi-native"', message)
        self.assertIn("expected_change=0.3", message)
        self.assertIn("positive.change=0.31", message)
        self.assertNotIn("\0", message)
        self.assertLess(len(message), 8000)

    def test_two_histories_keep_distinct_paid_masks_at_identical_destination(self):
        self.lua.execute(r'''
          local steel="research_steel";local simple=key(steel,"alternate-steel");local multi=key(steel,"multi-native")
          local a=make_collected_force(1,8,{[simple]=true})
          local b=make_collected_force(2,1,{[simple]=true})
          native_credits.on_init()
          set_mask(a,{[simple]=true,[multi]=true});set_mask(b,{[simple]=true,[multi]=true})
          native_credits.on_configuration_changed()
          advance(b,"recipe-prod-research_steel-1",8,false)
          close(own_contribution(a,steel,"multi-native"),0)
          close(own_contribution(b,steel,"multi-native"),7*.17)
          set_mask(a,{},true);set_mask(b,{},true)
          native_credits.on_configuration_changed()
          close(own_contribution(a,steel,"alternate-steel"),7*.17)
          close(own_contribution(b,steel,"alternate-steel"),7*.17)
          close(own_contribution(a,steel,"multi-native"),0)
          close(own_contribution(b,steel,"multi-native"),7*.17)
          assert(record(a,steel,"multi-native").offset==0 and record(b,steel,"multi-native").offset==7)
          no_foreign_write(a);no_foreign_write(b)
        ''')

    def test_same_recipe_in_two_families_has_distinct_native_credit_rights(self):
        self.lua.execute(r'''
          local steel,lds="research_steel","research_low_density_structure"
          local force=make_collected_force(1,5,{[key(steel,"multi-native")]=true})
          native_credits.on_init()
          set_mask(force,{[key(lds,"multi-native")]=true})
          native_credits.on_configuration_changed()
          assert(record(force,steel,"multi-native")~=record(force,lds,"multi-native"))
          assert(record(force,steel,"multi-native").offset==4)
          assert(record(force,lds,"multi-native").offset==-4)
          close(own_contribution(force,steel,"multi-native"),4*.17)
          close(own_contribution(force,lds,"multi-native"),0)
          no_foreign_write(force)
        ''')

    def test_existing_private_queue_finishes_old_mask_once_without_new_canonical_bonus(self):
        self.lua.execute(r'''
          local family,id="research_steel","recipe-prod-research_steel-1"
          local force=make_collected_force(1,8,{[key(family,"alternate-steel")]=true})
          local main=force.technologies[id];force.research_queue={main,force.technologies.foreign};force.current_research=main
          local queue=force.research_queue
          native_credits.on_init();set_mask(force,{},true);native_credits.on_configuration_changed()
          assert(force.research_queue==queue and force.current_research==main and force.research_progress==.42)
          close(own_contribution(force,family,"alternate-steel"),7*.17)
          advance(force,id,8,true)
          native_credits.on_research_finished({research=main,by_script=false})
          close(own_contribution(force,family,"alternate-steel"),8*.17)
          close(own_contribution(force,family,"steel-plate"),0)
          close(own_contribution(force,family,"multi-native"),0)
          native_credits.on_research_finished({research=main,by_script=false})
          close(own_contribution(force,family,"alternate-steel"),8*.17)
          advance(force,id,9,false)
          native_credits.on_research_finished({research=main,by_script=false})
          close(own_contribution(force,family,"alternate-steel"),8*.17)
          advance(force,id,10,false)
          native_credits.on_research_finished({research=main,by_script=true})
          close(own_contribution(force,family,"alternate-steel"),8*.17)
          no_foreign_write(force)
        ''')

    def test_cancelled_private_queue_cannot_be_reused_for_credit(self):
        self.lua.execute(r'''
          local family,id="research_steel","recipe-prod-research_steel-1"
          local force=make_collected_force(1,8,{[key(family,"alternate-steel")]=true})
          local main=force.technologies[id]
          force.research_queue={main,main};force.current_research=main
          native_credits.on_init();set_mask(force,{},true);native_credits.on_configuration_changed()
          assert(native_credits.needs_research_events())
          local saved=storage
          storage=setmetatable({}, {__index=function(_,name)
            assert(name~="mir_native_credits", "unrelated cancellation read the credit ledger")
            return saved[name]
          end})
          assert(not native_credits.on_research_cancelled({force=force,research={foreign=1}}))
          storage=saved
          assert(record(force,family,"alternate-steel").pending==2)
          force.research_queue={force.technologies.foreign};force.current_research=force.technologies.foreign
          assert(native_credits.on_research_cancelled({force=force,research={[id]=2,foreign=1}}))
          assert(not native_credits.needs_research_events())
          advance(force,id,9,false);native_credits.on_research_finished({research=main,by_script=true})
          close(own_contribution(force,family,"alternate-steel"),7*.17)
          no_foreign_write(force)
        ''')

    def test_paid_recipe_completion_only_observes_its_own_native_family(self):
        for fault in ("unrelated", "affected", "no_pending_in_family"):
            with self.subTest(fault=fault):
                self.setUp()
                self.lua.execute(r'''
                  local fault=...
                  local steel,lds="research_steel","research_low_density_structure"
                  local selected,unrelated
                  for _,row in ipairs(native_credit_definitions.collected_descriptors(GROUPS)) do
                    if row.family==steel and row.recipe=="alternate-steel" then selected=row end
                    if row.family==lds then unrelated=row end
                  end
                  local force=make_collected_force(1,8,{[selected.key]=true})
                  local main=force.technologies[selected.main_id]
                  force.research_queue={main,force.technologies.foreign};force.current_research=main
                  native_credits.on_init();set_mask(force,{},true);native_credits.on_configuration_changed()
                  local owed=record(force,steel,selected.recipe)
                  assert(owed.pending==1 and owed.payable and native_credits.needs_research_events())

                  local broken=fault=="affected" and selected or unrelated
                  force.technologies[broken.positive_id]=nil
                  local valid,diagnostic=pcall(native_credits.preflight_family_transition)
                  assert(not valid and tostring(diagnostic):find(broken.positive_id,1,true),tostring(diagnostic))

                  if fault=="no_pending_in_family" then main=force.technologies[unrelated.main_id] end
                  advance(force,main.name,8,true)
                  local accepted,result=pcall(native_credits.on_research_finished,{research=main,by_script=false})
                  if fault=="affected" then
                    assert(not accepted and tostring(result):find(broken.positive_id,1,true),tostring(result))
                  else
                    assert(accepted,tostring(result))
                  end
                  if fault=="unrelated" then
                    assert(owed.pending==0 and owed.completed==8 and not native_credits.needs_research_events())
                    close(own_contribution(force,steel,selected.recipe),8*.17)
                  else
                    assert(owed.pending==1 and owed.completed==7 and native_credits.needs_research_events())
                  end
                  no_foreign_write(force)
                ''', fault)

    def test_configuration_refuses_stale_unfinished_recipe_work(self):
        for timing in ("before_apply", "earlier_force_setter", "own_carrier_setter",
                       "active_fraction", "saved_fraction", "parked_work", "resumed_work"):
            with self.subTest(timing=timing):
                self.setUp()
                self.lua.globals().cancellation_timing = timing
                self.lua.execute(r'''
                  local family,id="research_steel","recipe-prod-research_steel-1"
                  local recipe="alternate-steel"
                  local descriptor
                  for _,row in ipairs(native_credit_definitions.collected_descriptors(GROUPS)) do
                    if row.family==family and row.recipe==recipe then descriptor=row end
                  end
                  local mask={[key(family,recipe)]=true}
                  local a=make_collected_force(1,8,mask)
                  local b=make_collected_force(2,8,mask)
                  native_credits.on_init()
                  for _,force in ipairs({a,b}) do
                    local main=force.technologies[id]
                    force.current_research=main;force.research_queue={main,force.technologies.foreign}
                    main.saved_progress=.31
                    if cancellation_timing=="parked_work" then main.saved_progress=0 end
                    if cancellation_timing=="resumed_work" then
                      force.current_research=force.technologies.foreign
                      force.research_queue={force.current_research}
                    end
                    set_mask(force,{},true)
                  end
                  local plans=native_credits.preflight_family_transition()
                  local first,later=plans[1].force,plans[2].force
                  local target=cancellation_timing=="earlier_force_setter" and later or first
                  local original=record(target,family,recipe)
                  if cancellation_timing=="parked_work" or cancellation_timing=="resumed_work" then
                    local foreign=target.technologies.foreign
                    local main=target.technologies[id]
                    local parked=cancellation_timing=="parked_work"
                    if parked then
                      main.saved_progress=target.research_progress
                      target.research_queue={foreign};target.current_research=foreign
                    else
                      target.research_progress=main.saved_progress
                      target.research_queue={main,foreign};target.current_research=main
                      main.saved_progress=0
                    end
                    local queue=target.research_queue
                    native_credits.on_configuration_changed(nil,plans)
                    local settled=record(target,family,recipe)
                    assert(settled.pending==1 and settled.payable and not settled.included)
                    assert(target.research_queue==queue)
                    if parked then
                      assert(target.current_research==foreign and main.saved_progress==.42)
                    else
                      assert(target.current_research==main and target.research_progress==.31 and main.saved_progress==0)
                    end
                    no_foreign_write(target)
                    return
                  end
                  local function cancel()
                    local foreign=target.technologies.foreign
                    target.research_queue={foreign};target.current_research=foreign
                    target.technologies[id].saved_progress=0
                  end
                  if cancellation_timing=="before_apply" then cancel()
                  elseif cancellation_timing=="active_fraction" then target.research_progress=.13
                  elseif cancellation_timing=="saved_fraction" then target.technologies[id].saved_progress=.13
                  else
                    local positive=first.technologies[descriptor.positive_id]
                    local meta=getmetatable(positive)
                    local set=meta.__newindex
                    meta.__newindex=function(object,field,value)
                      set(object,field,value)
                      if field=="level" then cancel() end
                    end
                  end
                  local ok,message=pcall(native_credits.on_configuration_changed,nil,plans)
                  assert(not ok and message:find("unfinished work changed during transition",1,true),tostring(message))
                  assert(record(target,family,recipe)==original and original.pending==0)
                  local levels=target._states[descriptor.positive_id].writes.level
                  assert(levels==(cancellation_timing=="own_carrier_setter" and 1 or 0))
                  if cancellation_timing=="active_fraction" or cancellation_timing=="saved_fraction" then
                    assert(target.research_queue[1]==target.technologies[id] and #target.research_queue==2)
                  else
                    assert(target.research_queue[1]==target.technologies.foreign and #target.research_queue==1)
                  end
                  no_foreign_write(first);no_foreign_write(later)
                ''')

    def test_recipe_ledger_requires_unchanged_paid_levels_and_verified_carrier_writes(self):
        for change in ("unchanged", "offset_cancels", "later_main", "ignored_carrier_write", "carrier_left_enabled"):
            with self.subTest(change=change):
                self.setUp()
                self.lua.globals().paid_change = change
                self.lua.execute(r'''
                  local family,recipe="research_steel","alternate-steel"
                  local descriptor
                  for _,row in ipairs(native_credit_definitions.collected_descriptors(GROUPS)) do
                    if row.family==family and row.recipe==recipe then descriptor=row end
                  end
                  local mask={[key(family,recipe)]=true}
                  local a=make_collected_force(1,8,mask)
                  local b=make_collected_force(2,8,mask)
                  native_credits.on_init()
                  set_mask(a,{},true);set_mask(b,{},true)
                  local plans=native_credits.preflight_family_transition()
                  local first,later=plans[1].force,plans[2].force
                  local target=paid_change=="later_main" and later or first
                  local original=record(target,family,recipe)
                  local first_positive=first._states[descriptor.positive_id]
                  if paid_change=="offset_cancels" then
                    first_positive.level=2
                    first._states[descriptor.negative_id].level=2
                  elseif paid_change~="unchanged" then
                    local meta=getmetatable(first.technologies[descriptor.positive_id])
                    local set=meta.__newindex
                    meta.__newindex=function(object,field,value)
                      if paid_change=="carrier_left_enabled" and field=="enabled" then return end
                      local level=first_positive.level
                      set(object,field,value)
                      if field=="level" then
                        if paid_change=="later_main" then
                          later._states[descriptor.main_id].level=9
                        elseif paid_change=="ignored_carrier_write" then
                          first_positive.level=level
                        end
                      end
                    end
                  end
                  local ok,message=pcall(native_credits.on_configuration_changed,nil,plans)
                  if paid_change=="unchanged" then
                    assert(ok,tostring(message))
                    for _,force in ipairs({first,later}) do
                      assert(record(force,family,recipe).offset==7)
                      assert(force.technologies[descriptor.positive_id].level==8)
                    end
                  else
                    assert(not ok and message:find("paid levels changed during transition",1,true),tostring(message))
                    assert(record(target,family,recipe)==original and original.offset==0)
                    local writes=target._states[descriptor.positive_id].writes.level
                    local attempted=paid_change=="ignored_carrier_write" or paid_change=="carrier_left_enabled"
                    assert(writes==(attempted and 1 or 0))
                    assert(target._states[descriptor.negative_id].writes.level==0)
                    if paid_change=="later_main" then assert(record(first,family,recipe).offset==7) end
                  end
                  no_foreign_write(first);no_foreign_write(later)
                ''')

    def test_pending_recipe_completion_settles_only_after_both_carriers_are_verified(self):
        for fault in ("none", "ignored_level", "carrier_left_enabled", "earlier_level_changes"):
            with self.subTest(fault=fault):
                self.setUp()
                self.lua.execute(r'''
                  local fault=...
                  local family,id="research_steel","recipe-prod-research_steel-1"
                  GROUPS={[family]={{recipe="alternate-steel",change=.17},{recipe="steel-plate",change=.17}}}
                  reload_credits()
                  local descriptors=native_credit_definitions.collected_descriptors(GROUPS)
                  local first,last=descriptors[1],descriptors[2]
                  local force=make_collected_force(1,8,{[first.key]=true,[last.key]=true})
                  local main=force.technologies[id]
                  force.research_queue={main,force.technologies.foreign};force.current_research=main
                  native_credits.on_init();set_mask(force,{},true);native_credits.on_configuration_changed()
                  local before_first=record(force,family,first.recipe)
                  local before_last=record(force,family,last.recipe)
                  assert(before_first.offset==7 and before_first.pending==1)
                  assert(before_last.offset==7 and before_last.pending==1)
                  local carrier=force.technologies[last.positive_id]
                  local meta=getmetatable(carrier)
                  local set=meta.__newindex
                  meta.__newindex=function(object,field,value)
                    if fault=="carrier_left_enabled" and field=="enabled" then return end
                    if fault=="ignored_level" and field=="level" then return end
                    set(object,field,value)
                    if fault=="earlier_level_changes" and field=="level" then
                      force._states[first.positive_id].level=8
                    end
                  end
                  advance(force,id,8,true)
                  local ok,message=pcall(native_credits.on_research_finished,{research=main})
                  if fault=="none" then
                    assert(ok,tostring(message))
                    for _,descriptor in ipairs({first,last}) do
                      close(own_contribution(force,family,descriptor.recipe),8*.17)
                      assert(record(force,family,descriptor.recipe).pending==0)
                    end
                    assert(not native_credits.needs_research_events())
                  else
                    assert(not ok and tostring(message):find("paid levels changed during transition",1,true),tostring(message))
                    assert(record(force,family,first.recipe)==before_first)
                    assert(record(force,family,last.recipe)==before_last)
                    for _,saved in ipairs({before_first,before_last}) do
                      assert(saved.offset==7 and saved.completed==7 and saved.pending==1 and saved.payable)
                    end
                    assert(native_credits.needs_research_events())
                  end
                  no_foreign_write(force)
                ''', fault)

    def test_unknown_first_paid_upgrade_refuses_before_storage_or_native_writes(self):
        self.lua.execute(r'''
          local fresh=make_collected_force(1,1,{})
          local old=make_collected_force(2,8,{},true)
          local ok,message=pcall(native_credits.on_configuration_changed,{mod_startup_settings_changed=true,
            mod_changes={["more-infinite-research"]={old_version="4.7.21003",new_version="5.0.21003"}}})
          assert(not ok and tostring(message):find("native family",1,true),"unknown old paid mask was fabricated")
          assert(storage.mir_native_credits==nil,"refusal allocated credit state")
          for _,force in ipairs({fresh,old}) do for _,state in pairs(force._states) do
            assert(state.writes.level==0 and state.writes.enabled==0,"late refusal mutated earlier native state")
          end end
        ''')

    def test_incomplete_queue_refuses_before_family_credit_writes(self):
        self.lua.execute(r'''
          for _,mode in ipairs({"incomplete", "unavailable"}) do
            storage={};game.forces={}
            local first=make_collected_force(1,1,{},true)
            local later=make_collected_force(2,1,{},true)
            local main=later.technologies["recipe-prod-research_steel-1"]
            local foreign=later.technologies.foreign
            later.current_research=foreign
            later.research_queue=mode=="incomplete" and {foreign,[3]=main} or nil
            local queue=later.research_queue
            local ok,message=pcall(native_credits.on_configuration_changed)
            assert(not ok and tostring(message):find("native queue",1,true)
              and tostring(message):find(mode,1,true),tostring(message))
            assert(storage.mir_native_credits==nil)
            for _,force in ipairs({first,later}) do for _,state in pairs(force._states) do
              assert(state.writes.level==0 and state.writes.enabled==0)
            end end
            assert(later.research_queue==queue and later.current_research==foreign)
          end
        ''')

    def test_unknown_paid_mask_error_contains_the_failed_identity_and_transition(self):
        # A normal copied error must identify the refused earning history;
        # opening the Library or exporting a report is impossible after this.
        self.lua.execute(r'''
          GROUPS={research_steel={{recipe="steel-plate",change=.17}}}
          reload_credits({base="2.1.24",["more-infinite-research"]="5.0.21009",
            ["space-age"]="2.1.24"})
          local force=make_collected_force(2,8,{},true)
          local main=force.technologies["recipe-prod-research_steel-1"]
          main.saved_progress=.27
          force.research_queue={main,force.technologies.foreign};force.current_research=main
          local queue=force.research_queue
          local ok,message=pcall(native_credits.on_configuration_changed,{
            mod_startup_settings_changed=true,mod_changes={
              ["more-infinite-research"]={old_version="4.7.21003",new_version="5.0.21009"},
              base={old_version="2.1.23",new_version="2.1.24"}}})
          assert(not ok,"unknown earning history was accepted")
          message=tostring(message)
          for _,text in ipairs({"MIR-CREDIT-HISTORY", "family=research_steel", "recipe=steel-plate",
            "technology=recipe-prod-research_steel-1", "force=2", "completed=7", "included=false",
            "private=true", "queued=1", "current_research=recipe-prod-research_steel-1",
            "active_progress=0.42", "saved_progress=0.27", "offset=0",
            "source=4.7.21003", "destination=5.0.21009", "base=2.1.24",
            "startup_changed=true", "ledger=absent", "family_history=absent"}) do
            assert(message:find(text,1,true),"copied error omits "..text..": "..message)
          end
          assert(not message:find("Preparing a Space Exploration save",1,true))
          assert(storage.mir_native_credits==nil,"diagnostics allocated credit state")
          assert(force.research_queue==queue and force.current_research==main
            and main.saved_progress==.27 and force.research_progress==.42)
          for _,state in pairs(force._states) do assert(state.writes.level==0 and state.writes.enabled==0) end
          no_foreign_write(force)
        ''')

    def test_unknown_paid_mask_error_does_not_attribute_unrelated_work(self):
        self.lua.execute(r'''
          GROUPS={research_steel={{recipe="steel-plate",change=.17}}}
          reload_credits({base="2.1.24",["more-infinite-research"]="5.0.21009"})
          local force=make_collected_force(1,3,{},true)
          local foreign=force.technologies.foreign
          force.current_research=foreign;force.research_queue={foreign}
          local ok,message=pcall(native_credits.on_configuration_changed)
          assert(not ok and tostring(message):find("current_research=foreign",1,true)
            and tostring(message):find("active_progress=not-current",1,true),tostring(message))
          assert(force.current_research==foreign and force.research_progress==.42)
          force.current_research=nil;force.research_queue={}
          ok,message=pcall(native_credits.on_configuration_changed)
          assert(not ok and tostring(message):find("current_research=none",1,true)
            and tostring(message):find("active_progress=not-current",1,true),tostring(message))
          assert(storage.mir_native_credits==nil)
          no_foreign_write(force)
        ''')

    def test_unknown_paid_mask_error_distinguishes_unchanged_mir_from_absent_event(self):
        self.lua.execute(r'''
          GROUPS={research_steel={{recipe="steel-plate",change=.17}}}
          reload_credits({base="2.1.24",["more-infinite-research"]="5.0.21009"})
          make_collected_force(1,3,{},true)
          local ok,message=pcall(native_credits.on_configuration_changed,{
            mod_startup_settings_changed=false,mod_changes={foreign={old_version="1.0",new_version="1.1"}}})
          assert(not ok and tostring(message):find("source=5.0.21009",1,true)
            and tostring(message):find("startup_changed=false",1,true),tostring(message))
          ok,message=pcall(native_credits.on_configuration_changed)
          assert(not ok and tostring(message):find("source=unknown",1,true)
            and tostring(message):find("startup_changed=unknown",1,true),tostring(message))
          assert(storage.mir_native_credits==nil)
        ''')

    def test_unknown_paid_mask_context_is_bounded_printable_even_at_utf8_boundary(self):
        for kind in ("controls", "utf8-boundary"):
            with self.subTest(kind=kind):
                self.setUp()
                self.lua.globals().context_kind = kind
                self.lua.execute(r'''
                  local source=context_kind=="controls" and "old\0\n\r\t\127\128\194\133\195\169"
                    or string.rep("a",95).."\195\169"..string.rep("z",500)
                  local force=make_collected_force(1,8,{},true)
                  local ok,message=pcall(native_credits.on_configuration_changed,{
                    mod_startup_settings_changed=true,mod_changes={
                      ["more-infinite-research"]={old_version=source,new_version="5.0.21003"}}})
                  assert(not ok,"unknown context acquired historical authority")
                  message=tostring(message)
                  local context=message:match("%[MIR%-CREDIT%-HISTORY .+%]")
                  assert(context and not context:find("[%z\1-\31\127-\255]"),"nonprintable diagnostic context")
                  assert(#context<4096,"unbounded diagnostic context")
                  assert(context:find("\\xC3",1,true),"UTF8 byte identity was lost at the boundary")
                  if context_kind=="controls" then
                    assert(context:find("\\x00",1,true) and context:find("\\x80",1,true))
                  end
                  assert(storage.mir_native_credits==nil)
                  for _,state in pairs(force._states) do assert(state.writes.level==0 and state.writes.enabled==0) end
                ''')

    def _plain_beta_base(self, edition="f210", extra=False):
        # These five one-recipe public masks are independently retained in all
        # six published 5.0.0-5.0.2 Base ZIP observations (18 controlled cases).
        recipes = {"research_low_density_structure": "low-density-structure",
                   "research_plastic": "plastic-bar", "research_processing_unit": "processing-unit",
                   "research_rocket_fuel": "rocket-fuel", "research_steel": "steel-plate"}
        self.lua.globals().base_edition = edition
        self.lua.execute('GROUPS={};published_base_mask={}')
        for family, recipe in recipes.items():
            self.lua.globals().base_family = family
            self.lua.globals().base_recipe = recipe
            self.lua.execute('''
              GROUPS[base_family]={{recipe=base_recipe,change=base_family=="research_steel" and .17 or .1}}
              published_base_mask[key(base_family,base_recipe)]=true
            ''')
        if extra:
            self.lua.execute('''
              GROUPS.research_steel[2]={recipe="new-unpaid-steel",change=.17}
              published_base_mask[key("research_steel","new-unpaid-steel")]=true
            ''')
        self.lua.execute('''
          local f200=base_edition=="f200"
          BASE_ACTIVE={base=f200 and "2.0.77" or "2.1.23",
            ["more-infinite-research"]=f200 and "5.0.20003" or "5.0.21003"}
          reload_credits(BASE_ACTIVE,base_edition)
        ''')

    def test_plain_base_six_published_beta_origins_keep_original_paid_masks_and_work(self):
        for edition, prefix in (("f200", "5.0.200"), ("f210", "5.0.210")):
            for patch in ("00", "01", "02"):
                with self.subTest(edition=edition, patch=patch):
                    self.setUp()
                    self._plain_beta_base(edition, extra=True)
                    self.lua.globals().old_base_beta = prefix + patch
                    self.lua.execute('''
                      local force=make_collected_force(1,8,published_base_mask,false)
                      local main=force.technologies["recipe-prod-research_steel-1"]
                      main.saved_progress=.27;force.research_queue={main,force.technologies.foreign}
                      force.current_research=main;local queue=force.research_queue
                      native_credits.on_configuration_changed({mod_startup_settings_changed=false,
                        mod_changes={["more-infinite-research"]={old_version=old_base_beta,
                          new_version=BASE_ACTIVE["more-infinite-research"]}}})
                      for family,recipes in pairs(GROUPS) do
                        close(own_contribution(force,family,recipes[1].recipe),7*recipes[1].change)
                        assert(record(force,family,recipes[1].recipe).included==true)
                      end
                      close(own_contribution(force,"research_steel","new-unpaid-steel"),0)
                      assert(record(force,"research_steel","new-unpaid-steel").offset==-7,
                        "new candidate output was mistaken for the historical paid mask")
                      assert(force.research_queue==queue and force.current_research==main
                        and main.saved_progress==.27 and force.research_progress==.42)
                      no_foreign_write(force)
                    ''')

    def test_plain_beta_f210_exact_patch24_preserves_known_mask_and_work(self):
        self._plain_beta_base(extra=True)
        self.lua.execute('''
          BASE_ACTIVE.base="2.1.24";BASE_ACTIVE["more-infinite-research"]="5.0.21028"
          reload_credits(BASE_ACTIVE,"f210",nil,"5.0.21028")
          local force=make_collected_force(1,2,published_base_mask,false)
          local main=force.technologies["recipe-prod-research_low_density_structure-1"]
          main.saved_progress=.27;local queue={main,force.technologies.foreign}
          force.research_queue=queue;force.current_research=main
          storage.mir_native_credits={schema=1,forces={}}
          native_credits.on_configuration_changed({mod_startup_settings_changed=false,mod_changes={
            base={old_version="2.1.23",new_version="2.1.24"},
            ["more-infinite-research"]={old_version="5.0.21000",new_version="5.0.21028"}}})
          for family,recipes in pairs(GROUPS) do
            close(own_contribution(force,family,recipes[1].recipe),recipes[1].change)
            assert(record(force,family,recipes[1].recipe).included==true)
          end
          close(own_contribution(force,"research_steel","new-unpaid-steel"),0)
          assert(record(force,"research_steel","new-unpaid-steel").offset==-1)
          assert(main.level==2 and main.saved_progress==.27 and force.research_queue==queue
            and force.current_research==main and force.research_progress==.42)
          no_foreign_write(force)
        ''')

    def test_plain_beta_f210_patch24_rejects_unproven_inputs_before_writes(self):
        for opponent in ("old-engine", "new-engine", "active-engine", "old-beta",
                         "destination", "new-mismatch", "startup", "unknown-startup", "active-extra",
                         "added-extra", "changed-extra", "removed-extra", "incomplete-mask"):
            with self.subTest(opponent=opponent):
                self.setUp()
                self._plain_beta_base(extra=True)
                self.lua.globals().opponent = opponent
                self.lua.execute('''
                  BASE_ACTIVE.base="2.1.24";BASE_ACTIVE["more-infinite-research"]="5.0.21028"
                  local changes={base={old_version="2.1.23",new_version="2.1.24"},
                    ["more-infinite-research"]={old_version="5.0.21000",new_version="5.0.21028"}}
                  local changed=false
                  if opponent=="old-engine" then changes.base.old_version="2.1.22" end
                  if opponent=="new-engine" then changes.base.new_version="2.1.25" end
                  if opponent=="active-engine" then BASE_ACTIVE.base="2.1.25" end
                  if opponent=="old-beta" then changes["more-infinite-research"].old_version="5.0.21001" end
                  if opponent=="destination" then BASE_ACTIVE["more-infinite-research"]="5.0.20028";changes["more-infinite-research"].new_version="5.0.20028" end
                  if opponent=="new-mismatch" then changes["more-infinite-research"].new_version="5.0.21029" end
                  if opponent=="startup" then changed=true end
                  if opponent=="unknown-startup" then changed=nil end
                  if opponent=="active-extra" then BASE_ACTIVE.foreign="1.0.0" end
                  if opponent=="added-extra" then BASE_ACTIVE.foreign="1.0.0";changes.foreign={new_version="1.0.0"} end
                  if opponent=="changed-extra" then BASE_ACTIVE.foreign="1.0.0";changes.foreign={old_version="0.9.0",new_version="1.0.0"} end
                  if opponent=="removed-extra" then changes.foreign={old_version="1.0.0"} end
                  if opponent=="incomplete-mask" then GROUPS.research_plastic=nil end
                  reload_credits(BASE_ACTIVE,"f210",nil,"5.0.21028")
                  local force=make_collected_force(1,2,published_base_mask,false)
                  local main=force.technologies["recipe-prod-research_low_density_structure-1"]
                  main.saved_progress=.27;local queue={main,force.technologies.foreign}
                  force.research_queue=queue;force.current_research=main
                  local ok,message=pcall(native_credits.on_configuration_changed,
                    {mod_startup_settings_changed=changed,mod_changes=changes})
                  assert(not ok and tostring(message):find("native family",1,true),opponent.." admitted")
                  assert(storage.mir_native_credits==nil)
                  for _,state in pairs(force._states) do assert(state.writes.level==0 and state.writes.enabled==0) end
                  assert(main.level==2 and main.saved_progress==.27 and force.research_queue==queue
                    and force.current_research==main and force.research_progress==.42)
                  no_foreign_write(force)
                ''')

    def test_known_base_origin_with_only_new_mods_preserves_paid_and_unfinished_work(self):
        # The old public Base mask is independently fixed by the published
        # 5.0.0-5.0.2 contract. Newly added mods had no old earning rights.
        for edition, prefix in (("f200", "5.0.200"), ("f210", "5.0.210")):
            for patch in ("00", "01", "02"):
                for private, level in ((False, 8), (True, 8), (True, 1)):
                    with self.subTest(edition=edition, patch=patch, private=private, level=level):
                        self.setUp()
                        self._plain_beta_base(edition, extra=True)
                        self.lua.globals().old_base_beta = prefix + patch
                        self.lua.globals().private_destination = private
                        self.lua.globals().old_level = level
                        self.lua.execute('''
                          local destination=base_edition=="f200" and "5.0.20012" or "5.0.21012"
                          BASE_ACTIVE["more-infinite-research"]=destination
                          BASE_ACTIVE.provider="1.0.0";BASE_ACTIVE.observer="2.0.0"
                          reload_credits(BASE_ACTIVE,base_edition,nil,destination)
                          local force=make_collected_force(1,old_level,
                            private_destination and {} or published_base_mask,private_destination)
                          local main=force.technologies["recipe-prod-research_steel-1"]
                          local detached=force.technologies["recipe-prod-research_plastic-1"]
                          detached.saved_progress=.31
                          main.saved_progress=.27;local queue={main,main,force.technologies.foreign}
                          force.research_queue=queue;force.current_research=main
                          native_credits.on_configuration_changed({mod_startup_settings_changed=false,
                            mod_changes={["more-infinite-research"]={old_version=old_base_beta,
                              new_version=BASE_ACTIVE["more-infinite-research"]},
                              provider={new_version="1.0.0"},observer={new_version="2.0.0"}}})
                          local function preserved()
                            for family,recipes in pairs(GROUPS) do
                              close(own_contribution(force,family,recipes[1].recipe),(old_level-1)*recipes[1].change)
                            end
                            close(own_contribution(force,"research_steel","new-unpaid-steel"),0)
                            assert(main.level==old_level and not main.researched and main.saved_progress==.27)
                            assert(detached.level==old_level and detached.saved_progress==.31
                              and not detached.researched)
                            assert(force.research_queue==queue and force.current_research==main
                              and force.research_progress==.42)
                            no_foreign_write(force)
                          end
                          preserved()
                          for _=1,2 do
                            reload_credits(BASE_ACTIVE,base_edition,nil,destination);native_credits.on_load()
                            native_credits.on_configuration_changed();preserved()
                          end
                          if private_destination then
                            local paid=record(force,"research_steel","steel-plate")
                            local unpaid=record(force,"research_steel","new-unpaid-steel")
                            assert(paid.private and paid.payable and paid.pending==2)
                            assert(unpaid.private and not unpaid.payable and unpaid.pending==2)
                            -- The simulated native completion consumes the saved fraction.
                            main.saved_progress=0
                            advance(force,main.name,old_level+1,false)
                            native_credits.on_research_finished({research=main,by_script=false})
                            close(own_contribution(force,"research_steel","steel-plate"),old_level*.17)
                            close(own_contribution(force,"research_steel","new-unpaid-steel"),0)
                            native_credits.on_research_finished({research=main,by_script=false})
                            assert(paid.pending==1 and unpaid.pending==1)
                            force.research_queue={force.technologies.foreign}
                            force.current_research=force.technologies.foreign
                            native_credits.on_research_cancelled({force=force,research={[main.name]=1}})
                            advance(force,main.name,old_level+2,false)
                            native_credits.on_research_finished({research=main,by_script=true})
                            close(own_contribution(force,"research_steel","steel-plate"),old_level*.17)
                            close(own_contribution(force,"research_steel","new-unpaid-steel"),0)
                            local plastic=GROUPS.research_plastic[1]
                            local suspended=record(force,"research_plastic",plastic.recipe)
                            assert(suspended.private and suspended.payable and suspended.pending==1)
                            detached.saved_progress=0
                            advance(force,detached.name,old_level+1,false)
                            native_credits.on_research_finished({research=detached,by_script=false})
                            close(own_contribution(force,"research_plastic",plastic.recipe),old_level*plastic.change)
                            assert(suspended.pending==0)
                          end
                        ''')

    def test_current_added_mod_claim_cannot_replace_a_proven_old_base_closure(self):
        for opponent in ("missing-change", "old-present", "old-false", "old-number", "old-empty",
                         "updated-provider", "wrong-new", "removed-provider", "startup", "startup-unknown",
                         "engine-change", "wrong-mir-new", "wrong-destination", "unknown-origin", "incomplete-old-mask"):
            with self.subTest(opponent=opponent):
                self.setUp()
                self._plain_beta_base(extra=True)
                self.lua.globals().opponent = opponent
                self.lua.execute('''
                  BASE_ACTIVE.provider="1.0.0"
                  local changes={["more-infinite-research"]={old_version="5.0.21002",new_version="5.0.21003"},
                    provider={new_version="1.0.0"}}
                  local changed=false
                  if opponent=="missing-change" then changes.provider=nil end
                  if opponent=="old-present" then changes.provider.old_version="1.0.0" end
                  if opponent=="old-false" then changes.provider.old_version=false end
                  if opponent=="old-number" then changes.provider.old_version=1 end
                  if opponent=="old-empty" then changes.provider.old_version="" end
                  if opponent=="updated-provider" then changes.provider.old_version="0.9.0" end
                  if opponent=="wrong-new" then changes.provider.new_version="2.0.0" end
                  if opponent=="removed-provider" then changes.removed={old_version="1.0.0"} end
                  if opponent=="startup" then changed=true end
                  if opponent=="startup-unknown" then changed=nil end
                  if opponent=="engine-change" then changes.base={old_version="2.1.22",new_version="2.1.23"} end
                  if opponent=="wrong-mir-new" then changes["more-infinite-research"].new_version="5.0.21012" end
                  if opponent=="wrong-destination" then
                    BASE_ACTIVE["more-infinite-research"]="5.0.20012"
                    changes["more-infinite-research"].new_version="5.0.20012"
                  end
                  if opponent=="unknown-origin" then changes["more-infinite-research"].old_version="5.0.21003" end
                  if opponent=="incomplete-old-mask" then GROUPS.research_plastic=nil end
                  reload_credits(BASE_ACTIVE,"f210")
                  local force=make_collected_force(1,8,{},true)
                  local main=force.technologies["recipe-prod-research_steel-1"]
                  main.saved_progress=.27;local queue={main,force.technologies.foreign}
                  force.research_queue=queue;force.current_research=main
                  local ok,message=pcall(native_credits.on_configuration_changed,
                    {mod_startup_settings_changed=changed,mod_changes=changes})
                  assert(not ok and tostring(message):find("native family",1,true),"unproven old Base profile admitted")
                  assert(storage.mir_native_credits==nil,"refusal allocated a baseline")
                  for _,state in pairs(force._states) do assert(state.writes.level==0 and state.writes.enabled==0) end
                  assert(main.level==8 and main.saved_progress==.27 and force.research_queue==queue
                    and force.current_research==main and force.research_progress==.42)
                  no_foreign_write(force)
                ''')

    def test_absent_history_cannot_distinguish_two_old_masks_at_identical_native_state(self):
        self.lua.execute(r'''
          reload_credits({base="2.1.24",["space-age"]="2.1.24",["more-infinite-research"]="5.0.21012"})
          local family,recipe="research_steel","steel-plate"
          local paid=make_collected_force(1,8,{[key(family,recipe)]=true})
          local unpaid=make_collected_force(2,8,{})
          -- Opposing old public outputs require different retained credits.
          close(own_contribution(paid,family,recipe),7*.17)
          close(own_contribution(unpaid,family,recipe),0)
          set_mask(paid,{},true);set_mask(unpaid,{},true)
          for name,a in pairs(paid._states) do
            local b=unpaid._states[name]
            assert(a.level==b.level and a.researched==b.researched and a.enabled==b.enabled)
            assert(a.prototype.hidden==b.prototype.hidden and #a.prototype.effects==#b.prototype.effects)
            for i,e in ipairs(a.prototype.effects) do
              local other=b.prototype.effects[i]
              assert(e.type==other.type and e.recipe==other.recipe and e.change==other.change)
            end
          end
          for _,force in ipairs({paid,unpaid}) do
            local ok,message=pcall(native_credits.preflight_family_transition,{
              mod_startup_settings_changed=false,mod_changes={
                ["more-infinite-research"]={old_version="5.0.21009",new_version="5.0.21012"}}},false,force)
            assert(not ok and tostring(message):find("unknown first paid mask",1,true))
            for _,state in pairs(force._states) do assert(state.writes.level==0 and state.writes.enabled==0) end
            no_foreign_write(force)
          end
          assert(storage.mir_native_credits==nil)
        ''')

    def test_plain_beta_base_reader_refuses_changed_unknown_or_foreign_inputs_before_writes(self):
        for opponent in ("startup", "added-provider", "removed-provider", "engine-change",
                         "unknown-beta", "wrong-edition", "private-main", "incomplete-old-mask"):
            with self.subTest(opponent=opponent):
                self.setUp()
                self._plain_beta_base()
                self.lua.globals().opponent = opponent
                self.lua.execute('''
                  local changes={["more-infinite-research"]={old_version="5.0.21002",new_version="5.0.21003"}}
                  local changed=opponent=="startup"
                  if opponent=="added-provider" then BASE_ACTIVE.foreign="1.0.0" end
                  if opponent=="removed-provider" then changes.foreign={old_version="1.0.0"} end
                  if opponent=="engine-change" then changes.base={old_version="2.1.22",new_version="2.1.23"} end
                  if opponent=="unknown-beta" then changes["more-infinite-research"].old_version="5.0.21003" end
                  if opponent=="wrong-edition" then changes["more-infinite-research"].old_version="5.0.20002" end
                  if opponent=="incomplete-old-mask" then GROUPS.research_plastic=nil end
                  reload_credits(BASE_ACTIVE,"f210")
                  local force=make_collected_force(1,8,published_base_mask,opponent=="private-main")
                  local ok,message=pcall(native_credits.on_configuration_changed,
                    {mod_startup_settings_changed=changed,mod_changes=changes})
                  assert(not ok and tostring(message):find("native family",1,true),"unsafe baseline admitted")
                  assert(storage.mir_native_credits==nil,"refusal allocated a baseline")
                  for _,state in pairs(force._states) do assert(state.writes.level==0 and state.writes.enabled==0) end
                  no_foreign_write(force)
                ''')

    def _published_m4_base(self, origin="f200", destination="f210"):
        # Read preserved published observations, never today's declarations.
        # The protected 4.7.20003 Base hop retains these five public identities;
        # modern-f210-470 independently records the same one-recipe Base mask.
        inventory = json.loads((Path(__file__).resolve().parents[1] / "spec" / "inventory" /
                                ("modern-" + origin + "-470.json")).read_text())
        profile = next(p for p in inventory["profiles"] if p["id"] == "base-" + origin)
        families = ("low_density_structure", "plastic", "processing_unit", "rocket_fuel", "steel")
        additions = profile["published_output"]["data"]["additions"]
        self.lua.execute('GROUPS={};published_base_mask={}')
        for family in families:
            row = next(r["row"] for r in additions if r["type"] == "technology"
                       and r["name"] == "recipe-prod-research_" + family + "-1")
            self.assertEqual(len(row["effects"]), 1)
            effect = row["effects"][0]
            self.assertEqual(effect["type"], "change-recipe-productivity")
            self.lua.globals().base_family = "research_" + family
            self.lua.globals().base_recipe = effect["recipe"]
            self.lua.globals().base_change = effect["change"]
            self.lua.execute('''
              GROUPS[base_family]={{recipe=base_recipe,change=base_change}}
              published_base_mask[key(base_family,base_recipe)]=true
            ''')
        self.lua.globals().base_destination = destination
        self.lua.execute('''
          GROUPS.research_steel[2]={recipe="new-unpaid-steel",change=.1}
          published_base_mask[key("research_steel","new-unpaid-steel")]=true
          BASE_ACTIVE={base=base_destination=="f200" and "2.0.77" or "2.1.23",
            ["more-infinite-research"]=base_destination=="f200" and "5.0.20003" or "5.0.21003"}
          reload_credits(BASE_ACTIVE,base_destination)
        ''')

    def _published_data_only_base(self, version="1.1.0", destination="f210"):
        # MIR1.1/1.2 use their independent source fixture catalogues. MIR1.0
        # uses its published conditional producer contract, not a claim that
        # all four identities occurred in the protected21-row source roster.
        origin = "110" if version == "1.1.0" else "120"
        self.lua.globals().old_catalogue_path = (
            Path(__file__).resolve().parents[1] / "tests" / "fixtures" /
            "migration-origins" / ("f200-" + origin + "-source") / "catalogue.lua").as_posix()
        self.lua.globals().old_data_version = version
        self.lua.globals().data_destination = destination
        self.lua.execute(r'''
          local old
          if old_data_version=="1.0.0" then
            old={rows={}}
            local original={low_density_structure="low-density-structure",plastic="plastic-bar",
              processing_unit="processing-unit",rocket_fuel="rocket-fuel"}
            for name,recipe in pairs(original) do
              old.rows["recipe-prod-research_"..name.."-1"]={effects={
                {type="change-recipe-productivity",recipe=recipe,change=.1}}}
            end
          else old=assert(loadfile(old_catalogue_path))() end
          old_families={"low_density_structure","plastic","processing_unit","rocket_fuel"}
          GROUPS={};data_mask={}
          for _,name in ipairs(old_families) do
            local family="research_"..name
            local row=assert(old.rows["recipe-prod-"..family.."-1"])
            assert(#row.effects==1 and row.effects[1].type=="change-recipe-productivity")
            local effect=row.effects[1]
            GROUPS[family]={{recipe=effect.recipe,change=effect.change}}
            data_mask[key(family,effect.recipe)]=true
          end
          assert(old.rows["recipe-prod-research_steel-1"]==nil)
          GROUPS.research_steel={{recipe="steel-plate",change=.1}}
          data_mask[key("research_steel","steel-plate")]=true
          GROUPS.research_plastic[2]={recipe="new-unpaid-plastic",change=.1}
          data_mask[key("research_plastic","new-unpaid-plastic")]=true
          local version=data_destination=="f200" and "5.0.20006" or "5.0.21006"
          DATA_ACTIVE={base=data_destination=="f200" and "2.0.77" or "2.1.23",
            ["more-infinite-research"]=version}
          reload_credits(DATA_ACTIVE,data_destination,nil,version)
          force=make_collected_force(1,2,data_mask,false)
          advance(force,"recipe-prod-research_steel-1",1,false)
          plastic=force.technologies["recipe-prod-research_plastic-1"]
          force.research_queue={force.technologies.foreign,plastic}
          force.current_research=force.technologies.foreign
          force.technologies["recipe-prod-research_low_density_structure-1"].saved_progress=.27
          data_event={mod_startup_settings_changed=false,
            mod_changes={["more-infinite-research"]={old_version=old_data_version,new_version=version}}}
          if data_destination=="f210" then
            data_event.mod_changes.base={old_version="2.0.77",new_version="2.1.23"}
          end
        ''')

    def test_published_data_only_base_preserves_four_paid_families_and_new_zero_steel(self):
        for version in ("1.0.0", "1.1.0", "1.2.0"):
            for destination in ("f200", "f210"):
                with self.subTest(version=version, destination=destination):
                    self.setUp()
                    self._published_data_only_base(version, destination)
                    self.lua.execute(r'''
                      local queue,current=force.research_queue,force.current_research
                      native_credits.on_configuration_changed(data_event)
                      for _,name in ipairs(old_families) do
                        local family="research_"..name;local recipe=GROUPS[family][1].recipe
                        close(own_contribution(force,family,recipe),.1)
                        assert(record(force,family,recipe).offset==0)
                      end
                      close(own_contribution(force,"research_plastic","new-unpaid-plastic"),0)
                      assert(record(force,"research_plastic","new-unpaid-plastic").offset==-1)
                      close(own_contribution(force,"research_steel","steel-plate"),0)
                      assert(force.research_queue==queue and force.current_research==current
                        and force.research_progress==.42
                        and force.technologies["recipe-prod-research_low_density_structure-1"].saved_progress==.27)
                      local writes=0
                      for _,s in pairs(force._states) do writes=writes+s.writes.level+s.writes.enabled end
                      native_credits.on_configuration_changed()
                      local after=0
                      for _,s in pairs(force._states) do after=after+s.writes.level+s.writes.enabled end
                      assert(after==writes,"reconciliation repeated paid credit writes")
                      advance(force,"recipe-prod-research_steel-1",2,false)
                      native_credits.on_configuration_changed(data_event)
                      close(own_contribution(force,"research_steel","steel-plate"),.1)
                      assert(record(force,"research_steel","steel-plate").offset==0,
                        "complete MIR5 history was replaced by an old absent-family mask")
                      no_foreign_write(force)
                    ''')

    def test_data_only_known_startup_change_matches_staged_module_disable_and_retuning(self):
        for version in ("1.0.0", "1.1.0", "1.2.0"):
            for destination in ("f200", "f210"):
                with self.subTest(version=version, destination=destination):
                    self.setUp()
                    self._published_data_only_base(version, destination)
                    self.lua.execute(r'''
                      -- The actual effective-setting contract supplies the new
                      -- coefficient and disabled-module intent independently.
                      local values=require("research.settings").resolve({
                        ["ips-enable-research_modules"]={value=false},
                        ["ips-effect-per-level-research_plastic"]={value=17}})
                      assert(values.streams.research_modules.enabled==false)
                      assert(values.streams.research_plastic.effect_percent==17)
                      local selected=values.streams.research_plastic.effect_percent/100
                      local staged=force
                      native_credits.on_configuration_changed(data_event)
                      -- A later settings reload replaces prototype coefficients,
                      -- while the engine retains completed/signed native levels.
                      GROUPS.research_plastic[1].change=selected
                      local installed=require("platform.target").distribution_version
                      reload_credits(DATA_ACTIVE,data_destination,nil,installed)
                      for _,d in ipairs(native_credit_definitions.collected_descriptors(GROUPS)) do
                        if d.family=="research_plastic" and d.recipe=="plastic-bar" then
                          for _,effect in ipairs(staged.technologies[d.main_id].prototype.effects) do
                            if effect.recipe==d.recipe then effect.change=fixture_effect(selected) end
                          end
                          staged.technologies[d.positive_id].prototype.effects[1].change=fixture_effect(selected)
                          staged.technologies[d.negative_id].prototype.effects[1].change=-fixture_effect(selected)
                        end
                      end
                      local direct=make_collected_force(2,2,data_mask,false)
                      advance(direct,"recipe-prod-research_steel-1",1,false)
                      data_event.mod_startup_settings_changed=true
                      native_credits.on_configuration_changed(data_event)
                      for _,name in ipairs(old_families) do
                        local family="research_"..name;local recipe=GROUPS[family][1].recipe
                        local expected=family=="research_plastic" and 17/100 or 10/100
                        close(own_contribution(staged,family,recipe),expected)
                        close(own_contribution(direct,family,recipe),expected)
                      end
                      for _,target in ipairs({staged,direct}) do
                        close(own_contribution(target,"research_plastic","new-unpaid-plastic"),0)
                        close(own_contribution(target,"research_steel","steel-plate"),0)
                        no_foreign_write(target)
                      end
                      assert(staged.research_queue[2]==plastic and staged.research_progress==.42
                        and staged.technologies["recipe-prod-research_low_density_structure-1"].saved_progress==.27)
                    ''')

    def test_original_100_trimmed_family_has_no_invented_paid_credit(self):
        for destination in ("f200", "f210"):
            with self.subTest(destination=destination):
                self.setUp()
                self._published_data_only_base("1.0.0", destination)
                self.lua.execute(r'''
                  -- Model an original recipe covered before MIR1.0 ran:
                  -- trim_conflicts suppressed its entire one-recipe family.
                  -- Its newly emitted destination identity starts unearned.
                  advance(force,plastic.name,1,false)
                  force.research_queue={force.technologies.foreign}
                  local queue,current=force.research_queue,force.current_research
                  native_credits.on_configuration_changed(data_event)
                  close(own_contribution(force,"research_plastic","plastic-bar"),0)
                  close(own_contribution(force,"research_plastic","new-unpaid-plastic"),0)
                  assert(record(force,"research_plastic","plastic-bar").offset==0)
                  close(own_contribution(force,"research_processing_unit","processing-unit"),.1)
                  close(own_contribution(force,"research_steel","steel-plate"),0)
                  assert(force.research_queue==queue and force.current_research==current
                    and force.research_progress==.42)
                  no_foreign_write(force)
                ''')

    def test_data_only_first_mask_refuses_unproven_inputs_and_impossible_steel_investment(self):
        opponents = ("invalid-startup", "unknown-startup", "provider", "removed-provider", "observer", "space-age",
                     "unknown-origin", "missing-engine", "wrong-old-engine", "wrong-current-engine", "unqualified-later-hop",
                     "inconsistent-destination", "private-main", "incomplete-old-mask",
                     "paid-steel", "queued-steel", "saved-steel")
        for opponent in opponents:
            with self.subTest(opponent=opponent):
                self.setUp()
                self._published_data_only_base()
                self.lua.globals().opponent = opponent
                self.lua.execute(r'''
                  if opponent=="invalid-startup" then data_event.mod_startup_settings_changed="true" end
                  if opponent=="unknown-startup" then data_event.mod_startup_settings_changed=nil end
                  if opponent=="provider" then DATA_ACTIVE.provider="1.0.0" end
                  if opponent=="removed-provider" then data_event.mod_changes.provider={old_version="1.0.0"} end
                  if opponent=="observer" then DATA_ACTIVE["mir-fixture-observer"]="0.1.0" end
                  if opponent=="space-age" then DATA_ACTIVE["space-age"]="2.1.23" end
                  if opponent=="unknown-origin" then data_event.mod_changes["more-infinite-research"].old_version="1.1.1" end
                  if opponent=="missing-engine" then data_event.mod_changes.base=nil end
                  if opponent=="wrong-old-engine" then data_event.mod_changes.base.old_version="2.0.76" end
                  if opponent=="wrong-current-engine" then DATA_ACTIVE.base="2.1.24" end
                  if opponent=="unqualified-later-hop" then data_event.mod_changes.base.new_version="2.1.26";DATA_ACTIVE.base="2.1.26" end
                  if opponent=="inconsistent-destination" then data_event.mod_changes["more-infinite-research"].new_version="5.0.21007" end
                  if opponent=="incomplete-old-mask" then GROUPS.research_processing_unit=nil end
                  reload_credits(DATA_ACTIVE,"f210")
                  if opponent=="private-main" then plastic.prototype.hidden=true end
                  local steel=force.technologies["recipe-prod-research_steel-1"]
                  if opponent=="paid-steel" then advance(force,steel.name,2,false) end
                  if opponent=="queued-steel" then force.research_queue[#force.research_queue+1]=steel end
                  if opponent=="saved-steel" then steel.saved_progress=.27 end
                  local ok,message=pcall(native_credits.on_configuration_changed,data_event)
                  assert(not ok and tostring(message):find("native family",1,true),"unproven source admitted")
                  assert(next(storage)==nil,"refusal wrote persistent state")
                  for _,s in pairs(force._states) do
                    assert(s.writes.level==0 and s.writes.enabled==0,"refusal changed native levels/flags")
                  end
                  no_foreign_write(force)
                ''')

    def test_published_f200_m4_base_direct_upgrade_keeps_only_original_paid_mask(self):
        cases = ((False, "5.0.20003"), (True, "5.0.20003"), (False, "5.1.20000"), (True, "5.1.20000"))
        for full_bootstrap, successor in cases:
            for explicit_base in (False, True):
                with self.subTest(bootstrap=full_bootstrap, explicit_base=explicit_base, successor=successor):
                    self.setUp()
                    self._published_m4_base("f200", "f200")
                    self.lua.globals().successor = successor
                    self.lua.execute("""
                      BASE_ACTIVE["more-infinite-research"]=successor
                      require("platform.target").distribution_version=successor
                    """)
                    if full_bootstrap:
                        install_bootstrap_control_world(self.lua, source_root=ROOT / "source")
                        self.lua.execute('''
                          local real_credits,real_target=native_credits,require("platform.target")
                          install_modules(false,false,false,true);install_runtime(nil,BASE_ACTIVE);game.forces={}
                          package.preload["runtime.native_credits"]=function()return real_credits end
                          package.preload["platform.target"]=function()return real_target end
                          load_control()
                        ''')
                    self.lua.globals().full_bootstrap = full_bootstrap
                    self.lua.globals().explicit_base = explicit_base
                    self.lua.execute('''
                      local force=make_collected_force(1,8,published_base_mask,false)
                      local main=force.technologies["recipe-prod-research_steel-1"]
                      main.saved_progress=.27;force.research_queue={main,force.technologies.foreign}
                      force.current_research=main;local queue=force.research_queue
                      local changes={["more-infinite-research"]={old_version="4.7.20003",new_version=successor}}
                      if explicit_base then changes.base={old_version="2.0.77",new_version="2.0.77"} end
                      local callback=full_bootstrap and handlers.configuration or native_credits.on_configuration_changed
                      callback({mod_startup_settings_changed=false,mod_changes=changes})
                      for family,recipes in pairs(GROUPS) do
                        close(own_contribution(force,family,recipes[1].recipe),.7)
                      end
                      close(own_contribution(force,"research_steel","new-unpaid-steel"),0)
                      assert(record(force,"research_steel","new-unpaid-steel").offset==-7)
                      assert(force.research_queue==queue and force.current_research==main
                        and main.saved_progress==.27 and force.research_progress==.42)
                      no_foreign_write(force)
                    ''')

    def test_published_m4_base_with_only_new_mods_preserves_known_paid_mask(self):
        for target, patch in (("f200", False), ("f210", False), ("f210", True)):
            for explicit_base in (False, True):
                with self.subTest(target=target, patch=patch, explicit_base=explicit_base):
                    self.setUp()
                    self._published_m4_base(target, target)
                    self.lua.globals().base_target = target
                    self.lua.globals().base_patch = patch
                    self.lua.globals().explicit_base = explicit_base
                    self.lua.execute('''
                      local old=base_target=="f200" and "4.7.20003" or "4.7.21003"
                      local changes={["more-infinite-research"]={old_version=old,
                        new_version=BASE_ACTIVE["more-infinite-research"]},
                        ["new-extra-a"]={new_version="1.2.3"},["new-extra-b"]={new_version="2.3.4"}}
                      BASE_ACTIVE["new-extra-a"]="1.2.3";BASE_ACTIVE["new-extra-b"]="2.3.4"
                      if explicit_base then changes.base={old_version=BASE_ACTIVE.base,new_version=BASE_ACTIVE.base} end
                      if base_patch then BASE_ACTIVE.base="2.1.24";changes.base={old_version="2.1.23",new_version="2.1.24"} end
                      reload_credits(BASE_ACTIVE,base_target)
                      local force=make_collected_force(1,8,published_base_mask,false)
                      local main=force.technologies["recipe-prod-research_steel-1"]
                      local detached=force.technologies["recipe-prod-research_plastic-1"]
                      main.saved_progress=.27;detached.saved_progress=.31
                      local queue={main,main,force.technologies.foreign}
                      force.research_queue=queue;force.current_research=main
                      native_credits.on_configuration_changed({mod_startup_settings_changed=false,mod_changes=changes})
                      for family,recipes in pairs(GROUPS) do
                        close(own_contribution(force,family,recipes[1].recipe),.7)
                      end
                      close(own_contribution(force,"research_steel","new-unpaid-steel"),0)
                      assert(record(force,"research_steel","new-unpaid-steel").offset==-7)
                      assert(main.level==8 and not main.researched and main.saved_progress==.27
                        and detached.level==8 and detached.saved_progress==.31
                        and force.research_queue==queue and force.current_research==main and force.research_progress==.42)
                      for _=1,2 do
                        reload_credits(BASE_ACTIVE,base_target);native_credits.on_load()
                        native_credits.on_configuration_changed()
                        close(own_contribution(force,"research_steel","steel-plate"),.7)
                        close(own_contribution(force,"research_steel","new-unpaid-steel"),0)
                        assert(force.research_queue==queue and main.saved_progress==.27 and detached.saved_progress==.31)
                      end
                      no_foreign_write(force)
                    ''')

    def test_m4_added_mod_route_requires_complete_prior_base_proof_before_writes(self):
        opponents = ("missing-change", "old-present", "updated", "removed", "wrong-new", "malformed",
                     "metatable", "startup", "unknown-startup", "invalid-startup", "unknown-origin",
                     "wrong-engine", "wrong-destination", "cross-engine", "private-main", "incomplete-old-mask")
        for target in ("f200", "f210"):
            for opponent in opponents:
                with self.subTest(target=target, opponent=opponent):
                    self.setUp()
                    self._published_m4_base(target, target)
                    self.lua.globals().base_target = target
                    self.lua.globals().opponent = opponent
                    self.lua.execute('''
                      local old=base_target=="f200" and "4.7.20003" or "4.7.21003"
                      BASE_ACTIVE.extra="1.0.0"
                      local changes={["more-infinite-research"]={old_version=old,
                        new_version=BASE_ACTIVE["more-infinite-research"]},extra={new_version="1.0.0"}}
                      local startup=false
                      if opponent=="missing-change" then changes.extra=nil end
                      if opponent=="old-present" then changes.extra.old_version="1.0.0" end
                      if opponent=="updated" then changes.extra.old_version="0.9.0" end
                      if opponent=="removed" then changes.gone={old_version="1.0.0"} end
                      if opponent=="wrong-new" then changes.extra.new_version="2.0.0" end
                      if opponent=="malformed" then changes.extra=false end
                      if opponent=="metatable" then changes.extra=setmetatable({}, {__index={new_version="1.0.0"}}) end
                      if opponent=="startup" then startup=true end
                      if opponent=="unknown-startup" then startup=nil end
                      if opponent=="invalid-startup" then startup="false" end
                      if opponent=="unknown-origin" then changes["more-infinite-research"].old_version=old.."0" end
                      if opponent=="wrong-engine" then BASE_ACTIVE.base=base_target=="f200" and "2.0.76" or "2.1.22" end
                      if opponent=="wrong-destination" then
                        BASE_ACTIVE["more-infinite-research"]=base_target=="f200" and "5.0.21003" or "5.0.20003"
                        changes["more-infinite-research"].new_version=BASE_ACTIVE["more-infinite-research"]
                      end
                      if opponent=="cross-engine" then
                        BASE_ACTIVE.base=base_target=="f200" and "2.1.23" or "2.0.77"
                        BASE_ACTIVE["more-infinite-research"]=base_target=="f200" and "5.0.21003" or "5.0.20003"
                        changes["more-infinite-research"].new_version=BASE_ACTIVE["more-infinite-research"]
                        changes.base={old_version=base_target=="f200" and "2.0.77" or "2.1.23",new_version=BASE_ACTIVE.base}
                      end
                      if opponent=="incomplete-old-mask" then GROUPS.research_plastic=nil end
                      reload_credits(BASE_ACTIVE,base_target)
                      local force=make_collected_force(1,8,published_base_mask,opponent=="private-main")
                      local main=force.technologies["recipe-prod-research_steel-1"]
                      main.saved_progress=.27;local queue={main,main,force.technologies.foreign}
                      force.research_queue=queue;force.current_research=main
                      local ok,message=pcall(native_credits.on_configuration_changed,
                        {mod_startup_settings_changed=startup,mod_changes=changes})
                      assert(not ok and tostring(message):find("native family",1,true),"unproven M4 old Base closure admitted")
                      assert(next(storage)==nil,"refusal allocated MIR history")
                      for _,s in pairs(force._states) do assert(s.writes.level==0 and s.writes.enabled==0) end
                      assert(force.research_queue==queue and force.current_research==main and force.research_progress==.42
                        and main.level==8 and main.saved_progress==.27)
                      no_foreign_write(force)
                    ''')

    def test_unproven_f200_base_direct_route_never_applies_historical_credit(self):
        opponents=("startup", "unknown-startup", "unchanged-provider", "removed-provider", "observer",
                   "unknown-origin", "wrong-family", "wrong-active-engine", "engine-change",
                   "inconsistent-engine-event", "private-main", "incomplete-old-mask")
        for full_bootstrap in (False, True):
            for opponent in opponents:
                with self.subTest(bootstrap=full_bootstrap, opponent=opponent):
                    self.setUp()
                    self._published_m4_base("f200", "f200")
                    if full_bootstrap:
                        install_bootstrap_control_world(self.lua, source_root=ROOT / "source")
                        self.lua.execute('''
                          local real_credits,real_target=native_credits,require("platform.target")
                          install_modules(false,false,false,true);install_runtime(nil,BASE_ACTIVE);game.forces={}
                          package.preload["runtime.native_credits"]=function()return real_credits end
                          package.preload["platform.target"]=function()return real_target end
                          load_control()
                        ''')
                    self.lua.globals().full_bootstrap = full_bootstrap
                    self.lua.globals().opponent = opponent
                    self.lua.execute('''
                      local changes={["more-infinite-research"]={old_version="4.7.20003",new_version="5.0.20003"}}
                      local changed=false
                      if opponent=="startup" then changed=true end
                      if opponent=="unknown-startup" then changed=nil end
                      if opponent=="unchanged-provider" then BASE_ACTIVE.ExpandedProductivityResearch="1.0.0" end
                      if opponent=="observer" then BASE_ACTIVE["mir-fixture-observer"]="0.1.0" end
                      if opponent=="removed-provider" then changes.foreign={old_version="1.0.0"} end
                      if opponent=="unknown-origin" then changes["more-infinite-research"].old_version="4.7.20004" end
                      if opponent=="wrong-family" then
                        BASE_ACTIVE["more-infinite-research"]="5.0.21003"
                        changes["more-infinite-research"].new_version="5.0.21003"
                      end
                      if opponent=="wrong-active-engine" then BASE_ACTIVE.base="2.0.78" end
                      if opponent=="engine-change" then changes.base={old_version="2.0.76",new_version="2.0.77"} end
                      if opponent=="inconsistent-engine-event" then changes.base={old_version="2.0.78",new_version="2.0.78"} end
                      if opponent=="incomplete-old-mask" then GROUPS.research_plastic=nil end
                      local installed_script=script
                      reload_credits(BASE_ACTIVE,"f200")
                      if full_bootstrap then installed_script.active_mods=script.active_mods;script=installed_script end
                      local fresh=make_collected_force(1,1,{},false)
                      local force=make_collected_force(2,8,published_base_mask,opponent=="private-main")
                      local main=force.technologies["recipe-prod-research_steel-1"]
                      main.saved_progress=.27;force.research_queue={main,force.technologies.foreign}
                      force.current_research=main;local queue=force.research_queue
                      local event={mod_startup_settings_changed=changed,mod_changes=changes}
                      local callback=full_bootstrap and handlers.configuration or native_credits.on_configuration_changed
                      local ok,message=pcall(callback,event)
                      if full_bootstrap then
                        assert(ok,message)
                        local current=storage.mir_native_credits
                        local unresolved = opponent=="private-main" or opponent=="incomplete-old-mask"
                        if unresolved then
                          assert(current.deferred[force.index] and current.forces[force.index]==nil)
                        else
                          local family = "research_steel"
                          assert(current.families[force.index][family].current_only)
                          assert(record(force,family,"new-unpaid-steel").offset==0)
                          close(own_contribution(force,family,"new-unpaid-steel"),.7)
                        end
                        assert(lifecycle_calls.configuration==event and library_calls.configuration==event)
                      else
                        assert(not ok and tostring(message):find("native family",1,true),"unproven F200 direct mask admitted")
                        assert(next(storage)==nil,"refusal wrote MIR storage")
                      end
                      for _,f in ipairs({fresh,force}) do
                        for _,state in pairs(f._states) do assert(state.writes.level==0 and state.writes.enabled==0) end
                        no_foreign_write(f)
                      end
                      assert(force.research_queue==queue and force.current_research==main
                        and main.saved_progress==.27 and force.research_progress==.42)
                    ''')

    def test_published_m4_base_same_engine_and_exact_hop_preserve_only_old_paid_mask(self):
        cases = (("f210", "5.0.21003"), ("f200", "5.0.21003"), ("f200", "5.0.21004"),
                 ("f210", "5.1.21000"), ("f200", "5.1.21000"))
        for origin, destination in cases:
            with self.subTest(origin=origin, destination=destination):
                self.setUp()
                self._published_m4_base(origin)
                self.lua.globals().cross_engine = origin == "f200"
                self.lua.globals().destination = destination
                self.lua.execute('''
                  BASE_ACTIVE["more-infinite-research"]=destination;reload_credits(BASE_ACTIVE,"f210",nil,destination)
                  local force=make_collected_force(1,8,published_base_mask,false)
                  local main=force.technologies["recipe-prod-research_steel-1"]
                  main.saved_progress=.27;force.research_queue={main,force.technologies.foreign}
                  force.current_research=main;local queue=force.research_queue
                  local changes={["more-infinite-research"]={old_version=cross_engine and "4.7.20003" or "4.7.21003",
                    new_version=destination}}
                  if cross_engine then changes.base={old_version="2.0.77",new_version="2.1.23"} end
                  native_credits.on_configuration_changed({mod_startup_settings_changed=false,mod_changes=changes})
                  for family,recipes in pairs(GROUPS) do
                    close(own_contribution(force,family,recipes[1].recipe),7*recipes[1].change)
                    assert(record(force,family,recipes[1].recipe).offset==0)
                  end
                  close(own_contribution(force,"research_steel","new-unpaid-steel"),0)
                  assert(record(force,"research_steel","new-unpaid-steel").offset==-7,
                    "current output fabricated old earning rights")
                  assert(force.research_queue==queue and force.current_research==main
                    and main.saved_progress==.27 and force.research_progress==.42)
                  no_foreign_write(force)
                ''')

    def test_published_f210_m4_base_exact_patch24_hop_preserves_only_old_paid_mask(self):
        """The observed Base patch hop retains its fixed mask for an F210 successor."""
        cases = (("5.0.21015", False), ("5.0.21016", False), ("5.0.21025", False), ("5.0.21025", True))
        for successor, add_foreign in cases:
            with self.subTest(successor=successor, add_foreign=add_foreign):
                self.setUp()
                self._published_m4_base("f210")
                self.lua.globals().successor = successor
                self.lua.globals().add_foreign = add_foreign
                self.lua.execute('''
          BASE_ACTIVE.base="2.1.24";BASE_ACTIVE["more-infinite-research"]=successor
          local changes={base={old_version="2.1.23",new_version="2.1.24"},
            ["more-infinite-research"]={old_version="4.7.21003",new_version=successor}}
          if add_foreign then
            BASE_ACTIVE.foreign="1.0.0";changes.foreign={new_version="1.0.0"}
          end
          reload_credits(BASE_ACTIVE,"f210",nil,successor)
          local force=make_collected_force(1,8,published_base_mask,false)
          local main=force.technologies["recipe-prod-research_steel-1"]
          main.saved_progress=.27;force.research_queue={main,force.technologies.foreign}
          force.current_research=main;local queue=force.research_queue
          native_credits.on_configuration_changed({mod_startup_settings_changed=false,mod_changes=changes})
          for family,recipes in pairs(GROUPS) do
            close(own_contribution(force,family,recipes[1].recipe),7*recipes[1].change)
            assert(record(force,family,recipes[1].recipe).offset==0)
          end
          close(own_contribution(force,"research_steel","new-unpaid-steel"),0)
          assert(record(force,"research_steel","new-unpaid-steel").offset==-7)
          assert(force.research_queue==queue and force.current_research==main
            and main.saved_progress==.27 and force.research_progress==.42)
          no_foreign_write(force)
        ''')

    def test_published_f210_m4_base_patch24_reader_refuses_other_inputs_before_writes(self):
        opponents = ("old-below-floor", "downgrade", "missing-base", "new-mismatch", "cross-family",
                     "changed-settings", "updated-extra", "invalid-settings-flag")
        for opponent in opponents:
            with self.subTest(opponent=opponent):
                self.setUp()
                self._published_m4_base("f210")
                self.lua.globals().opponent = opponent
                self.lua.execute('''
                  BASE_ACTIVE.base="2.1.24";BASE_ACTIVE["more-infinite-research"]="5.0.21015"
                  local changed=false
                  local changes={base={old_version="2.1.23",new_version="2.1.24"},
                    ["more-infinite-research"]={old_version="4.7.21003",new_version="5.0.21015"}}
                  if opponent=="old-below-floor" then changes.base.old_version="2.1.22" end
                  if opponent=="downgrade" then
                    BASE_ACTIVE.base="2.1.23";changes.base={old_version="2.1.24",new_version="2.1.23"}
                  end
                  if opponent=="missing-base" then changes.base=nil end
                  if opponent=="new-mismatch" then
                    BASE_ACTIVE["more-infinite-research"]="5.0.21016"
                  end
                  if opponent=="cross-family" then
                    BASE_ACTIVE["more-infinite-research"]="5.0.20015"
                    changes["more-infinite-research"].new_version="5.0.20015"
                  end
                  if opponent=="changed-settings" then changed=true end
                  if opponent=="updated-extra" then
                    BASE_ACTIVE.foreign="1.0.0";changes.foreign={old_version="0.9.0",new_version="1.0.0"}
                  end
                  if opponent=="invalid-settings-flag" then changed="false" end
                  reload_credits(BASE_ACTIVE,"f210",nil,"5.0.21015")
                  local fresh=make_collected_force(1,1,{},false)
                  local force=make_collected_force(2,8,published_base_mask,false)
                  local main=force.technologies["recipe-prod-research_steel-1"]
                  main.saved_progress=.27;force.research_queue={main,force.technologies.foreign}
                  force.current_research=main;local queue=force.research_queue
                  local ok,message=pcall(native_credits.on_configuration_changed,
                    {mod_startup_settings_changed=changed,mod_changes=changes})
                  assert(not ok and tostring(message):find("unknown first paid mask",1,true),
                    "unproven patch24 route admitted: "..opponent.." "..tostring(message))
                  assert(next(storage)==nil,"refusal wrote MIR storage")
                  for _,f in ipairs({fresh,force}) do
                    for _,state in pairs(f._states) do
                      assert(state.writes.level==0 and state.writes.enabled==0,"refusal mutated native state")
                    end
                    no_foreign_write(f)
                  end
                  assert(force.research_queue==queue and force.current_research==main
                    and main.saved_progress==.27 and force.research_progress==.42)
                ''')

    def test_published_m4_engine_hop_known_mask_does_not_require_unchanged_settings_flag(self):
        for full_bootstrap, destination_engine in ((bootstrap, engine)
                for bootstrap in (False, True) for engine in ("2.1.23", "2.1.24", "2.1.26")):
            for changed in (False, True):
                with self.subTest(bootstrap=full_bootstrap, changed=changed, engine=destination_engine):
                    self.setUp()
                    self._published_m4_base()
                    self.lua.globals().destination_engine = destination_engine
                    self.lua.execute('BASE_ACTIVE.base=destination_engine;reload_credits(BASE_ACTIVE,"f210")')
                    if full_bootstrap:
                        install_bootstrap_control_world(self.lua, source_root=ROOT / "source")
                        self.lua.execute('''
                          local real_credits,real_target=native_credits,require("platform.target")
                          install_modules(false,false,false,true);install_runtime(nil,BASE_ACTIVE);game.forces={}
                          package.preload["runtime.native_credits"]=function()return real_credits end
                          package.preload["platform.target"]=function()return real_target end
                          load_control()
                        ''')
                    self.lua.globals().changed_startup = changed
                    self.lua.globals().full_bootstrap = full_bootstrap
                    self.lua.execute('''
                      local force=make_collected_force(1,8,published_base_mask,false)
                      local main=force.technologies["recipe-prod-research_steel-1"]
                      -- The current recipe set differs. Its extra route has no
                      -- historical right, while a removed old effect keeps it.
                      set_mask(force,{[key("research_steel","new-unpaid-steel")]=true},false)
                      main.saved_progress=.27;force.research_queue={main,force.technologies.foreign}
                      force.current_research=main;local queue=force.research_queue
                      local event={mod_startup_settings_changed=changed_startup,mod_changes={
                        base={old_version="2.0.77",new_version=destination_engine},
                        ["more-infinite-research"]={old_version="4.7.20003",new_version="5.0.21003"}}}
                      local callback=full_bootstrap and handlers.configuration or native_credits.on_configuration_changed
                      callback(event)
                      for family,recipes in pairs(GROUPS) do
                        close(own_contribution(force,family,recipes[1].recipe),7*recipes[1].change)
                        assert(record(force,family,recipes[1].recipe).offset==7)
                      end
                      close(own_contribution(force,"research_steel","new-unpaid-steel"),0)
                      assert(record(force,"research_steel","new-unpaid-steel").offset==-7)
                      assert(force.research_queue==queue and force.current_research==main
                        and main.saved_progress==.27 and force.research_progress==.42)
                      no_foreign_write(force)
                    ''')

    def test_unproven_published_m4_base_hop_never_applies_historical_credit(self):
        opponents = ("invalid-startup", "unknown-startup", "added-provider", "unchanged-provider", "removed-provider",
                     "observer", "unknown-origin", "wrong-destination", "wrong-current-version", "missing-engine",
                     "other-source-patch", "older-destination-patch", "noncanonical-destination-patch", "future-engine",
                     "wrong-active-engine", "future-minor", "same-engine-future-patch", "inconsistent-same-engine",
                     "private-main", "incomplete-old-mask")
        for full_bootstrap, changed_flag in ((False, False), (False, True), (True, False), (True, True)):
            for opponent in opponents:
                with self.subTest(bootstrap=full_bootstrap, changed=changed_flag, opponent=opponent):
                    self.setUp()
                    self._published_m4_base()
                    if full_bootstrap:
                        install_bootstrap_control_world(self.lua, source_root=ROOT / "source")
                        self.lua.execute('''
                          local real_credits,real_target=native_credits,require("platform.target")
                          install_modules(false,false,false,true);install_runtime(nil,BASE_ACTIVE);game.forces={}
                          package.preload["runtime.native_credits"]=function()return real_credits end
                          package.preload["platform.target"]=function()return real_target end
                          load_control()
                        ''')
                    self.lua.globals().opponent = opponent
                    self.lua.globals().full_bootstrap = full_bootstrap
                    self.lua.globals().changed_flag = changed_flag
                    self.lua.execute('''
                      local changes={base={old_version="2.0.77",new_version="2.1.23"},
                        ["more-infinite-research"]={old_version="4.7.20003",new_version="5.0.21003"}}
                      local changed=changed_flag
                      if opponent=="invalid-startup" then changed="true" end
                      if opponent=="unknown-startup" then changed=nil end
                      if opponent=="added-provider" or opponent=="unchanged-provider" then
                        BASE_ACTIVE.ExpandedProductivityResearch="1.0.0"
                      end
                      if opponent=="added-provider" then changes.ExpandedProductivityResearch={new_version="1.0.0"} end
                      if opponent=="removed-provider" then changes.ExpandedProductivityResearch={old_version="1.0.0"} end
                      if opponent=="observer" then BASE_ACTIVE["mir-fixture-observer"]="0.1.0" end
                      if opponent=="unknown-origin" then changes["more-infinite-research"].old_version="4.7.20004" end
                      if opponent=="wrong-destination" then changes["more-infinite-research"].new_version="5.0.21004" end
                      if opponent=="wrong-current-version" then
                        BASE_ACTIVE["more-infinite-research"]="5.0.20003"
                        changes["more-infinite-research"].new_version="5.0.20003"
                      end
                      if opponent=="missing-engine" then changes.base=nil end
                      if opponent=="other-source-patch" then changes.base.old_version="2.0.76" end
                      if opponent=="older-destination-patch" then changes.base.new_version="2.1.22";BASE_ACTIVE.base="2.1.22" end
                      if opponent=="noncanonical-destination-patch" then changes.base.new_version="2.1.026";BASE_ACTIVE.base="2.1.026" end
                      if opponent=="future-engine" then changes.base.new_version="2.2.0";BASE_ACTIVE.base="2.2.0" end
                      if opponent=="wrong-active-engine" then BASE_ACTIVE.base="2.1.24" end
                      if opponent=="future-minor" then
                        BASE_ACTIVE["more-infinite-research"]="5.1.21000"
                        changes["more-infinite-research"].new_version="5.1.21000"
                      end
                      if opponent=="same-engine-future-patch" then
                        changes["more-infinite-research"].old_version="4.7.21003"
                        changes.base=nil;BASE_ACTIVE.base="2.1.24"
                      end
                      if opponent=="inconsistent-same-engine" then
                        changes["more-infinite-research"].old_version="4.7.21003"
                        changes.base.old_version="2.0.77";changes.base.new_version="2.0.77"
                      end
                      if opponent=="incomplete-old-mask" then GROUPS.research_plastic=nil end
                      local installed_script=script
                      reload_credits(BASE_ACTIVE,"f210")
                      if full_bootstrap then installed_script.active_mods=script.active_mods;script=installed_script end
                      local fresh=make_collected_force(1,1,{},false)
                      local force=make_collected_force(2,8,published_base_mask,opponent=="private-main")
                      local event={mod_startup_settings_changed=changed,mod_changes=changes}
                      local callback=full_bootstrap and handlers.configuration or native_credits.on_configuration_changed
                      local ok,message=pcall(callback,event)
                      if full_bootstrap then
                        assert(ok,message or opponent)
                        local later_force=storage.mir_native_credits
                        local unresolved = opponent=="private-main" or opponent=="incomplete-old-mask"
                        local expected = unresolved and "recipe-credit-unresolved" or "recipe-current-baseline"
                        local reported = false
                        for _, notice in ipairs(storage.mir_migration_report.entries) do
                          if notice.force_index==force.index and notice.code==expected then
                            assert(notice.disposition==(unresolved and "held" or "observed"))
                            reported = true
                          end
                        end
                        assert(reported,opponent)
                        if unresolved then
                          assert(not later_force.forces[force.index] and later_force.deferred[force.index])
                        else
                          local family = "research_steel"
                          assert(later_force.families[force.index][family].current_only)
                          assert(record(force,family,"new-unpaid-steel").offset==0)
                          close(own_contribution(force,family,"new-unpaid-steel"),.7)
                        end
                        assert(lifecycle_calls.configuration==event and library_calls.configuration==event)
                      else
                        assert(not ok and tostring(message):find("native family",1,true),"unproven hop admitted: "..opponent)
                        assert(next(storage)==nil,"refusal wrote MIR storage")
                      end
                      for _,f in ipairs({fresh,force}) do
                        for _,state in pairs(f._states) do assert(state.writes.level==0 and state.writes.enabled==0,
                          "refusal mutated native state") end
                        no_foreign_write(f)
                      end
                    ''')

    def _prepared_se_credit_world(self, level=16, raw=.1, observed=None, cast_raw=.1):
        g = self.lua.globals()
        g.se_level, g.se_raw, g.se_observed, g.se_cast_raw = level, raw, observed, cast_raw
        self.lua.execute(r'''
          local lds, processing = "research_low_density_structure", "research_processing_unit"
          local cast = "casting-low-density-structure"
          local ordinary_effect = fixture_effect
          function fixture_effect(raw)
            if raw == se_raw and se_observed ~= nil then return se_observed end
            return ordinary_effect(raw)
          end
          GROUPS = {
            [lds]={{recipe="low-density-structure",change=se_raw},{recipe=cast,change=se_cast_raw}},
            [processing]={{recipe="se-processing-unit-holmium",change=.1}},
          }
          reload_credits({base="2.0.77",["space-exploration"]="0.7.57",
            ["more-infinite-research"]="5.0.20031"}, "f200", nil, "5.0.20031")
          force = make_collected_force(1,se_level,{
            [key(lds,"low-density-structure")]=true,[key(lds,cast)]=true,
            [key(processing,"se-processing-unit-holmium")]=true,
          },false)
          local terms={formula="8000*2^(L-1)",energy=3600,ignore_price=false,science={test=1}}
          prepared = {schema=1, families={research_plastic=false,research_rocket_fuel=false,research_steel=false,
            [lds]={effects={["low-density-structure"]=fixture_effect(se_raw)},terms=terms,invested=true},
            [processing]={effects={["se-processing-unit-holmium"]=fixture_effect(.1)},terms=terms,invested=true}}}
          event={mod_startup_settings_changed=false,mod_changes={
            ["more-infinite-research"]={old_version="4.7.20002",new_version="5.0.20031"}}}
        ''')

    def test_se_first_unfinished_public_work_requires_the_predecessor_terms(self):
        for case in ("empty", "queued", "active", "parked", "startup-changed", "provider-changed"):
            with self.subTest(case=case):
                self.setUp()
                self._prepared_se_credit_world(level=1)
                self.lua.globals().work_case = case
                self.lua.execute(r'''
                  local family = "research_low_density_structure"
                  local recipe = "low-density-structure"
                  local main = force.technologies["recipe-prod-"..family.."-1"]
                  local foreign = force.technologies.foreign
                  local prototype = main.prototype
                  prototype.research_unit_count_formula = "8000*2^(L-1)"
                  prototype.research_unit_energy = 3600
                  prototype.ignore_tech_cost_multiplier = false
                  prototype.research_unit_ingredients = {{name="test",amount=1}}
                  prepared.families.research_processing_unit.invested = false
                  if work_case == "queued" then
                    force.research_queue = {foreign,main}
                    force.current_research = foreign
                  elseif work_case == "parked" then
                    main.saved_progress = .27
                    prepared.families[family].detached = {[force.index]={level=1,progress=.27}}
                  elseif work_case ~= "empty" then
                    force.research_queue = {main,foreign}
                    force.current_research = main
                    force.research_progress = .25
                  end
                  event.mod_startup_settings_changed = work_case == "startup-changed"
                  if work_case == "provider-changed" then
                    script.active_mods["space-exploration"] = "0.7.58"
                    event.mod_changes["space-exploration"] = {old_version="0.7.57",new_version="0.7.58"}
                  end
                  local queue, current = force.research_queue, force.current_research
                  local active, parked = force.research_progress, main.saved_progress
                  local function assert_work_kept()
                    assert(main.level == 1 and not main.researched and main.saved_progress == parked)
                    assert(force.research_queue == queue and force.current_research == current
                      and force.research_progress == active)
                    no_foreign_write(force)
                  end
                  local function assert_no_writes()
                    assert(next(storage) == nil)
                    for _, state in pairs(force._states) do
                      assert(state.writes.level == 0 and state.writes.enabled == 0)
                    end
                    assert_work_kept()
                  end
                  local ok, result = pcall(native_credits.preflight_family_transition,event)
                  assert_no_writes()
                  if work_case == "empty" then
                    assert(ok,result)
                    native_credits.on_configuration_changed(event,result)
                    assert_work_kept()
                    close(own_contribution(force,family,recipe),0)
                    return
                  end
                  assert(not ok and tostring(result):find("unknown first paid mask",1,true),
                    "unwitnessed public work passed: "..tostring(result))
                  local recovery = tostring(result):find("Preparing a Space Exploration save",1,true)
                  if work_case == "startup-changed" or work_case == "provider-changed" then
                    assert(recovery == nil)
                    return
                  end
                  assert(recovery)
                  prototype.research_unit_count_formula = "16000*2^(L-1)"
                  ok, result = pcall(native_credits.preflight_family_transition,event,nil,nil,prepared)
                  assert(not ok and tostring(result):find("prepared unfinished recipe research terms differ",1,true),
                    tostring(result))
                  assert_no_writes()
                  prototype.research_unit_count_formula = "8000*2^(L-1)"
                  local plan = native_credits.preflight_family_transition(event,nil,nil,prepared)
                  assert_no_writes()
                  native_credits.on_configuration_changed(event,plan)
                  assert_work_kept()
                  close(own_contribution(force,family,recipe),0)
                  if work_case == "active" then
                    advance(force,main.name,2,false)
                    native_credits.on_research_finished({research=main,by_script=false})
                    close(own_contribution(force,family,recipe),.1)
                    close(own_contribution(force,family,"casting-low-density-structure"),.1)
                  end
                ''')

    def test_prepared_se_masks_keep_casting_credit_only_when_the_source_earned_it(self):
        for paid_casting in (False, True):
            with self.subTest(paid_casting=paid_casting):
                self.setUp()
                self._prepared_se_credit_world()
                self.lua.globals().paid_casting = paid_casting
                self.lua.execute(r'''
                  local lds, cast = "research_low_density_structure", "casting-low-density-structure"
                  if paid_casting then prepared.families[lds].effects[cast]=fixture_effect(.1) end
                  local ok, message=pcall(native_credits.preflight_family_transition,event)
                  assert(not ok and tostring(message):find("Preparing a Space Exploration save",1,true), message)
                  assert(tostring(message):find("MIR-CREDIT-HISTORY",1,true), message)
                  assert(tostring(message):find("https://github.com/Julesc013/more-infinite-research/blob/main/docs/support.md#preparing-a-space-exploration-save",1,true), message)
                  assert(tostring(message):find("no save upload or GitHub account is required",1,true), message)
                  assert(next(storage)==nil)
                  local plan=native_credits.preflight_family_transition(event,nil,nil,prepared)
                  assert(next(storage)==nil)
                  native_credits.on_configuration_changed(event,plan)
                  close(own_contribution(force,lds,cast),paid_casting and 1.5 or 0)
                  close(own_contribution(force,lds,"low-density-structure"),1.5)
                  close(own_contribution(force,"research_processing_unit","se-processing-unit-holmium"),1.5)
                  assert(record(force,lds,cast).offset==(paid_casting and 0 or -15))
                  local main=force.technologies["recipe-prod-research_low_density_structure-1"]
                  advance(force,main.name,17,false)
                  native_credits.on_research_finished({research=main,by_script=false})
                  local followup={mod_startup_settings_changed=false,
                    mod_changes={["mir-fixture-unrelated"]={old_version="0.1.0",new_version="0.1.1"}}}
                  local followup_plan=native_credits.preflight_family_transition(followup)
                  native_credits.on_configuration_changed(followup,followup_plan)
                  close(own_contribution(force,lds,cast),paid_casting and 1.6 or .1)
                  close(own_contribution(force,lds,"low-density-structure"),1.6)
                  close(own_contribution(force,"research_processing_unit","se-processing-unit-holmium"),1.5)
                  assert(record(force,lds,cast).offset==(paid_casting and 0 or -15))
                  no_foreign_write(force)
                ''')

    def test_direct_public_recipe_baseline_retains_native_levels_and_both_signed_carriers(self):
        for cast_current, signed in ((True, False), (True, True), (False, True)):
            with self.subTest(cast_current=cast_current, signed=signed):
                self.setUp()
                self._prepared_se_credit_world()
                self.lua.globals().cast_current = cast_current
                self.lua.globals().signed = signed
                self.lua.execute(r'''
                  local lds, cast = "research_low_density_structure", "casting-low-density-structure"
                  local plain, processing = "low-density-structure", "research_processing_unit"
                  local id = "recipe-prod-"..lds.."-1"
                  local mask = {[key(lds,plain)]=true,[key(lds,cast)]=cast_current,
                    [key(processing,"se-processing-unit-holmium")]=true}
                  set_mask(force,mask,false)
                  local positive, negative = "mir-credit-pos", "mir-credit-neg"
                  for _, row in ipairs(native_credit_definitions.collected_descriptors(GROUPS)) do
                    if row.recipe == cast then positive, negative = row.positive_id, row.negative_id end
                  end
                  local main = force.technologies[id]
                  local carrier_pos, carrier_neg = force.technologies[positive], force.technologies[negative]
                  local positive_level, negative_level = signed and 3 or 1, signed and 4 or 1
                  local offset = positive_level - negative_level
                  advance(force,positive,positive_level,false)
                  advance(force,negative,negative_level,false)
                  local queue = {main,force.technologies.foreign,main}
                  force.research_queue, force.current_research, force.research_progress = queue,main,.25
                  main.saved_progress = .17
                  if not signed then
                    queue = {force.technologies.foreign}
                    force.research_queue, force.current_research = queue,queue[1]
                  end
                  event.mod_startup_settings_changed = true
                  local plan, notices = native_credits.preflight_family_transition(event,nil,nil,nil,nil,true)
                  assert(next(storage)==nil and #plan==1 and #notices==2)
                  for _, notice in ipairs(notices) do
                    assert(notice.code=="recipe-current-baseline" and notice.force_index==force.index)
                  end
                  native_credits.on_configuration_changed(event,plan)
                  local histories=storage.mir_native_credits.families[force.index]
                  assert(histories[lds].current_only and histories[lds].recipes[plain] and histories[lds].recipes[cast])
                  assert(main.level==16 and main.saved_progress==.17 and force.research_progress==.25)
                  assert(force.research_queue==queue and force.current_research==queue[1])
                  assert(not signed or queue[3]==main)
                  assert(carrier_pos.level==positive_level and carrier_neg.level==negative_level)
                  assert(record(force,lds,cast).offset==offset)
                  close(own_contribution(force,lds,plain),1.5)
                  close(own_contribution(force,lds,cast),(cast_current and 1.5 or 0) + .1*offset)
                  for _, state in pairs(force._states) do assert(state.writes.level==0 and state.writes.enabled==0) end
                  local exact_event={mod_startup_settings_changed=false,mod_changes=event.mod_changes}
                  local exact, reason=pcall(native_credits.preflight_family_transition,exact_event,nil,nil,prepared)
                  assert(not exact and tostring(reason):find("requires earlier exact recipe history",1,true),reason)

                  reload_credits(script.active_mods,"f200",nil,"5.0.20031")
                  native_credits.on_load()
                  assert(not native_credits.needs_research_events())
                  advance(force,id,17,false)
                  native_credits.on_research_finished({research=main,by_script=false})
                  local followup={mod_startup_settings_changed=false,
                    mod_changes={["mir-fixture-unrelated"]={old_version="0.1.0",new_version="0.1.1"}}}
                  local later, later_notices = native_credits.preflight_family_transition(followup,nil,nil,nil,nil,true)
                  assert(#later_notices==0 and next(later.deferred)==nil)
                  native_credits.on_configuration_changed(followup,later)
                  close(own_contribution(force,lds,plain),1.6)
                  close(own_contribution(force,lds,cast),(cast_current and 1.6 or 0) + .1*offset)
                  assert(carrier_pos.level==positive_level and carrier_neg.level==negative_level)
                  local merge={destination=force,source_index=2}
                  native_credits.on_forces_merged(merge,native_credits.preflight_forces_merged(merge))
                  assert(storage.mir_native_credits.families[force.index][lds].current_only)
                  assert(carrier_pos.level==positive_level and carrier_neg.level==negative_level)
                  no_foreign_write(force)
                ''')

    def test_playable_recipe_ledger_hold_keeps_a_later_force_out_of_writes_and_events(self):
        self._prepared_se_credit_world()
        self.lua.execute(r'''
          local lds, cast = "research_low_density_structure", "casting-low-density-structure"
          local id = "recipe-prod-"..lds.."-1"
          local last=make_collected_force(3,16,{[key(lds,cast)]=true},true)
          local unrelated=make_collected_force(2,1,{[key(lds,cast)]=true},false)
          local bad={["invalid\0key"]={included=true,offset=.25}}
          storage.mir_native_credits={schema=1,forces={[3]=bad}}
          local late_main=last.technologies[id]
          late_main.saved_progress=.28
          last.research_queue={late_main}
          last.current_research, last.research_progress=late_main,.32

          local plan, notices=native_credits.preflight_family_transition(event,nil,nil,nil,nil,true)
          assert(#plan==2 and #notices==3 and plan.deferred[3]==true)
          assert(storage.mir_native_credits.deferred==nil)
          native_credits.on_configuration_changed(event,plan)
          assert(storage.mir_native_credits.deferred[3]==true and storage.mir_native_credits.forces[3]==bad)
          close(own_contribution(force,lds,cast),1.5)
          assert(record(unrelated,lds,cast).included)

          -- A different force still has known private work and activates
          -- the shared native completion and cancellation subscriptions.
          local queued=unrelated.technologies[id]
          unrelated.research_queue, unrelated.current_research, unrelated.research_progress = {queued},queued,.25
          set_mask(unrelated,{},true)
          local later,later_notices=native_credits.preflight_family_transition({},nil,nil,nil,nil,true)
          assert(#later==2 and #later_notices==1 and later.deferred[3])
          native_credits.on_configuration_changed({},later)

          reload_credits(script.active_mods,"f200",nil,"5.0.20031")
          native_credits.on_load()
          assert(native_credits.needs_research_events())
          advance(last,id,17,false)
          native_credits.on_research_finished({research=late_main,by_script=false})
          native_credits.on_research_cancelled({force=last,research={[id]=1}})
          native_credits.on_technology_effects_reset({force=last})
          native_credits.on_force_reset({force=last})
          advance(unrelated,id,2,false)
          native_credits.on_research_finished({research=queued,by_script=false})
          close(own_contribution(unrelated,lds,cast),.1)
          local merge={destination=last,source_index=unrelated.index}
          game.forces[unrelated.index]=nil
          native_credits.on_forces_merged(merge,native_credits.preflight_forces_merged(merge))
          assert(storage.mir_native_credits.forces[unrelated.index]==nil)
          assert(storage.mir_native_credits.forces[3]==bad and last.research_progress==.32 and late_main.saved_progress==.28)
          for _, state in pairs(last._states) do assert(state.writes.level==0 and state.writes.enabled==0) end
          local later,later_notices=native_credits.preflight_family_transition({},nil,nil,nil,nil,true)
          assert(#later==1 and #later_notices==1 and later.deferred[3])
          native_credits.on_configuration_changed({},later)
          close(own_contribution(force,lds,cast),1.5)
          no_foreign_write(force)
        ''')

    def test_changed_py_coal_provider_does_not_bypass_unfinished_recipe_history(self):
        for version in ("3.0.43", None):
            with self.subTest(new_version=version):
                self.setUp()
                self._prepared_se_credit_world(level=1)
                self.lua.globals().new_postprocessing = version
                self.lua.execute(r'''
                  local mods = {base="2.0.77", pycoalprocessing="3.0.44", pycoalprocessinggraphics="3.0.9",
                    pypostprocessing=new_postprocessing, ["more-infinite-research"]="5.0.20031"}
                  reload_credits(mods, "f200", nil, "5.0.20031")
                  event.mod_changes.pypostprocessing = {old_version="3.0.42", new_version=new_postprocessing}
                  local main = force.technologies["recipe-prod-research_low_density_structure-1"]
                  local foreign = force.technologies.foreign
                  local queue = {main, foreign}
                  force.research_queue, force.current_research, force.research_progress = queue, main, .25
                  local ok, message = pcall(native_credits.preflight_family_transition,event)
                  assert(not ok and tostring(message):find("unknown first paid mask",1,true), message)
                  assert(not tostring(message):find("Preparing a Py Coal save",1,true), message)
                  assert(next(storage)==nil)
                  for _, state in pairs(force._states) do
                    assert(state.writes.level==0 and state.writes.enabled==0)
                  end
                  assert(force.research_queue==queue and force.current_research==main and force.research_progress==.25)
                  no_foreign_write(force)
                ''')

    def test_prepared_py_coal_requires_and_preserves_witnessed_recipe_history(self):
        self._prepared_se_credit_world(level=2)
        self.lua.execute(r'''
          local family, recipe = "research_low_density_structure", "low-density-structure"
          local mods = {base="2.0.77", pycoalprocessing="3.0.44", pycoalprocessinggraphics="3.0.9",
            pypostprocessing="3.0.42", ["more-infinite-research"]="5.0.20031"}
          reload_credits(mods, "f200", nil, "5.0.20031")
          local checkpoint = require("research.worker_storage_checkpoint")
          local original = {base=mods.base, pycoalprocessing=mods.pycoalprocessing,
            pycoalprocessinggraphics=mods.pycoalprocessinggraphics, pypostprocessing=mods.pypostprocessing,
            ["more-infinite-research"]="4.7.20002"}
          assert(checkpoint.legacy_preparation_profile(original) == "published472-py-coal")
          local ok, message = pcall(native_credits.preflight_family_transition,event)
          assert(not ok and tostring(message):find("Preparing a Py Coal save",1,true), message)
          assert(next(storage)==nil)

          mods.pypostprocessing = "3.0.43"
          assert(not pcall(native_credits.preflight_family_transition,event,nil,nil,prepared))
          mods.pypostprocessing = original.pypostprocessing
          event.mod_startup_settings_changed = true
          assert(not pcall(native_credits.preflight_family_transition,event,nil,nil,prepared))
          event.mod_startup_settings_changed = false
          assert(next(storage)==nil)

          local plan = native_credits.preflight_family_transition(event,nil,nil,prepared)
          native_credits.on_configuration_changed(event,plan)
          close(own_contribution(force,family,recipe),.1)
          close(own_contribution(force,family,"casting-low-density-structure"),0)
          no_foreign_write(force)
        ''')

    def test_prepared_se_requires_the_original_native_recipe_quantum(self):
        # F200 observed 56 hundredths for .56789 and 30 for .3. The .53 row
        # exercises a native 53-hundredth value that maps to 52 if reauthored.
        for raw, current, historical, admitted in (
            (.56789, .56000000238418579, .56000000238418579, True),
            (.3, .30000001192092896, .30000001192092896, True),
            (.8, .80000001192092896, .80000001192092896, True),
            (.56789, .56000000238418579, .5699999928474426, False),
            (.5299999713897705, .5199999809265137, .5299999713897705, False),
        ):
            with self.subTest(raw=raw, historical=historical):
                self.setUp()
                self._prepared_se_credit_world(raw=raw, observed=current)
                self.lua.globals().historical, self.lua.globals().admitted = historical, admitted
                self.lua.execute(r'''
                  local family, recipe = "research_low_density_structure", "low-density-structure"
                  prepared.families[family].effects[recipe] = historical
                  local ok, reason = pcall(native_credits.preflight_family_transition, event)
                  assert(not ok and tostring(reason):find("unknown first paid mask", 1, true), reason)
                  ok, reason = pcall(native_credits.preflight_family_transition, event, nil, nil, prepared)
                  assert(next(storage) == nil)
                  for _, row in pairs(force._states) do assert(row.writes.level == 0 and row.writes.enabled == 0) end
                  if not admitted then
                    assert(not ok and tostring(reason):find("no matching carrier", 1, true), tostring(reason))
                    return
                  end
                  assert(ok, reason)
                  native_credits.on_configuration_changed(event, reason)
                  assert(record(force,family,recipe).offset == 0)
                  assert(record(force,family,"casting-low-density-structure").offset == -15)
                  no_foreign_write(force)
                ''')

    def test_prepared_se_credit_rejects_unverified_history_before_writes(self):
        for opponent in (
            'event.mod_startup_settings_changed=true',
            'prepared.families.research_plastic=nil',
            'prepared.families.research_low_density_structure.effects["retired-recipe"]=.1',
            'prepared.families.research_low_density_structure.effects["low-density-structure"]=.2',
            'local main=force.technologies["recipe-prod-research_low_density_structure-1"];'
            'main.saved_progress=.25;main.prototype.research_unit_count_formula="4000*2^(L-1)";'
            'main.prototype.research_unit_energy=3600;main.prototype.ignore_tech_cost_multiplier=false;'
            'main.prototype.research_unit_ingredients={{name="test",amount=1}}',
        ):
            with self.subTest(opponent=opponent):
                self.setUp()
                self._prepared_se_credit_world()
                self.lua.execute(opponent + r'''
                  assert(not pcall(native_credits.preflight_family_transition,event,nil,nil,prepared))
                  assert(next(storage)==nil)
                  for _,row in pairs(force._states) do assert(row.writes.level==0 and row.writes.enabled==0) end
                ''')

    def test_prepared_changed_price_finishes_one_old_level_and_credits_the_old_mask(self):
        for case in ("active", "parked", "stale-quote", "repeated", "same-price-retirement", "unsupported-effect",
                     "native-retirement", "older-mixed-record", "changed-held-quantum", "retirement-drops-follower",
                     "retirement-reorders-followers", "retirement-advances-current", "retirement-advances-follower",
                     "progress-switches-current"):
            with self.subTest(case=case):
                self.setUp()
                raw = {"native-retirement": .3, "changed-held-quantum": .53}.get(case, .1)
                cast_raw = .8 if case in ("native-retirement", "older-mixed-record") else .1
                observed = .5199999809265137 if case == "changed-held-quantum" else None
                self._prepared_se_credit_world(raw=raw, observed=observed, cast_raw=cast_raw)
                self.lua.globals().case = case
                self.lua.execute(r'''
                  local contracts=require("research.native_credit_contracts")
                  local family="research_low_density_structure"
                  local id="recipe-prod-"..family.."-1"
                  local main, foreign=force.technologies[id],force.technologies.foreign
                  local same_price=case=="same-price-retirement" or case=="unsupported-effect"
                    or case=="native-retirement" or case=="older-mixed-record" or case=="changed-held-quantum"
                  if same_price then
                    set_mask(force,{[key(family,"casting-low-density-structure")]=true,
                      [key("research_processing_unit","se-processing-unit-holmium")]=true},false)
                    main.prototype.research_unit_count_formula="8000*2^(L-1)"
                    main.prototype.research_unit_energy,main.prototype.ignore_tech_cost_multiplier=3600,false
                    main.prototype.research_unit_ingredients={{name="test",amount=1}}
                  end
                  local series=case=="repeated" and {first=16,last=17,formula="128*2^(L-16)",ignore_price=true,multiplier=1}
                  local holder_id=contracts.prepared_work_id(id,1,series and series.first)
                  local holder=make_technology(holder_id,{effects={}},1,false,false)
                  if series then
                    holder.prototype.level,holder.prototype.max_level=16,17
                    holder.prototype.ignore_tech_cost_multiplier=true
                    holder.research_unit_count_formula,holder.level=series.formula,16
                    holder.enabled=false
                  end
                  force.technologies[holder_id]=holder; holder.force=force
                  local current_price=same_price and 128 or 8000
                  main.research_unit_count, main.saved_progress=current_price,0
                  holder.research_unit_count, holder.research_unit_energy, holder.saved_progress=128,3600,0
                  holder.research_unit_ingredients={{name="test",amount=1}}
                  local retirement_advances = case=="retirement-advances-current"
                  local progress_switches = case=="progress-switches-current"
                  local active = case~="parked" and not retirement_advances
                  local queue = active and {main,foreign} or {foreign}
                  if series then queue[3]=main end
                  if case=="retirement-reorders-followers" then
                    local follower=make_technology("second-foreign",{effects={}},1,false,true)
                    follower.saved_progress=0
                    force.technologies[follower.name]=follower
                    queue[3]=follower
                  end
                  force.research_queue=nil
                  force.current_research=queue[1]; force.research_progress=active and (same_price and .25 or .004) or .31
                  foreign.saved_progress=retirement_advances and 0 or .19
                  local row=prepared.families[family]
                  if not active then
                    main.saved_progress=.004
                    row.detached={[1]={level=16,progress=.25}}
                  end
                  local active_progress=force.research_progress
                  if progress_switches then force.research_progress=nil end
                  setmetatable(force,{
                    __index=function(_,key)
                      if key=="research_queue" then return queue end
                      if key=="research_progress" and progress_switches then return active_progress end
                    end,
                    __newindex=function(self,key,value)
                      if key=="research_queue" then
                        queue={}
                        for i,name in ipairs(value) do queue[i]=assert(self.technologies[name]) end
                        self.current_research=queue[1]; self.research_progress=0
                      elseif key=="research_progress" and progress_switches then
                        active_progress=value
                        if value==.25 then self.current_research=foreign end
                      else rawset(self,key,value) end
                    end,
                  })
                  local transfer={id=id,holder=holder_id,level=16,terms={128,3600,"test",1},current_count=current_price,
                    active=active and .25 or 0,parked=active and 0 or .25,
                    queued=series and 2 or active and 1 or 0,effects=row.effects,series=series or nil,
                    includes_current_effects=same_price}
                  local transfers={[1]={[id]=transfer}}
                  if case=="stale-quote" then
                    holder.research_unit_count=129
                    local ok,reason=pcall(native_credits.preflight_family_transition,event,nil,nil,prepared,transfers)
                    assert(not ok and tostring(reason):find("changed before transfer",1,true),reason)
                    assert(next(storage)==nil and not holder.enabled and main.enabled and queue[1]==main)
                    return
                  end
                  if same_price then
                    local ok,reason=pcall(native_credits.preflight_family_transition,event,nil,nil,prepared)
                    assert(not ok and tostring(reason):find("lost an effect",1,true),reason)
                    assert(next(storage)==nil and main.enabled and not holder.enabled)
                  end
                  if case=="unsupported-effect" then
                    table.insert(main.prototype.effects,{type="worker-robot-storage",modifier=1})
                    local ok,reason=pcall(native_credits.preflight_family_transition,event,nil,nil,prepared,transfers)
                    assert(not ok and tostring(reason):find("unsupported successor effect",1,true),reason)
                    assert(next(storage)==nil and main.enabled and not holder.enabled)
                    return
                  end
                  local plan=native_credits.preflight_family_transition(event,nil,nil,prepared,transfers)
                  local expected_failure
                  if retirement_advances or case=="retirement-drops-follower" or case=="retirement-reorders-followers"
                      or case=="retirement-advances-follower" then
                    local metatable=getmetatable(main)
                    local write=metatable.__newindex
                    metatable.__newindex=function(self,key,value)
                      write(self,key,value)
                      if key~="enabled" or value~=false then return end
                      if retirement_advances then
                        assert(queue[1]==foreign and force.current_research==foreign)
                        foreign.level=foreign.level+1
                        return
                      end
                      assert(queue[1]==holder and queue[2]==foreign)
                      if case=="retirement-drops-follower" then table.remove(queue,2)
                      elseif case=="retirement-advances-follower" then
                        local fraction=foreign.saved_progress
                        foreign.level=foreign.level+1;foreign.saved_progress=fraction
                      else queue[2],queue[3]=queue[3],queue[2] end
                    end
                    local expected=case=="retirement-drops-follower" and "dropped" or "reordered"
                    expected_failure=retirement_advances and "native current research changed during prepared recipe transfer"
                      or case=="retirement-advances-follower" and "native queued research level changed during prepared recipe transfer"
                      or "native queue "..expected.." prepared recipe work"
                  elseif progress_switches then
                    expected_failure="native current research changed during prepared recipe transfer"
                  end
                  if expected_failure then
                    local ok,reason=pcall(native_credits.on_configuration_changed,event,plan)
                    assert(not main.enabled, "the source retirement was not reached")
                    assert(not progress_switches or force.current_research==foreign, "the progress setter did not switch current research")
                    assert(not ok, "prepared recipe transfer accepted corrupted native research")
                    assert(tostring(reason):find(expected_failure,1,true),reason)
                    local state=storage.mir_native_credits
                    assert(state.forces[1]==nil and (not state.prepared or state.prepared[1]==nil))
                    return
                  end
                  native_credits.on_configuration_changed(event,plan)
                  assert(native_credits.needs_research_events() and not main.enabled and main.saved_progress==0)
                  assert(holder.enabled and not holder.researched and holder.saved_progress==(active and 0 or .25))
                  assert(queue[1]==(active and holder or foreign) and (not active or queue[2]==foreign))
                  assert(force.research_progress==(active and .25 or .31) and foreign.saved_progress==.19)
                  if series then assert(queue[3]==holder and #queue==3) end
                  close(own_contribution(force,family,"low-density-structure"),15*se_raw)
                  close(own_contribution(force,family,"casting-low-density-structure"),0)
                  -- Removing the helper while the debt is outstanding must be refused before writes.
                  force.technologies[holder_id]=nil
                  assert(not pcall(native_credits.preflight_family_transition,{}))
                  force.technologies[holder_id]=holder
                  if case=="older-mixed-record" then
                    local held=storage.mir_native_credits.prepared[1][id]
                    -- Earlier saves retained old native values alongside authored successor values.
                    held.native_effects=nil
                    held.effects={["low-density-structure"]=.10000000149011612,["casting-low-density-structure"]=.8}
                  end
                  native_credits.on_load()
                  native_credits.on_configuration_changed({})
                  if case=="changed-held-quantum" then
                    local before=storage.mir_native_credits.prepared[1][id]
                    local prior={}
                    for name,state in pairs(force._states) do
                      prior[name]={state.writes.level,state.writes.enabled}
                    end
                    -- Crossing this binary32 multiplication boundary changes one whole F200 hundredth.
                    GROUPS[family][1].change=.530000004
                    reload_credits(script.active_mods,"f200",nil,"5.0.20031")
                    for _,d in ipairs(native_credit_definitions.collected_descriptors(GROUPS)) do
                      if d.family==family and d.recipe=="low-density-structure" then
                        force.technologies[d.positive_id].prototype.effects[1].change=.5299999713897705
                        force.technologies[d.negative_id].prototype.effects[1].change=-.5299999713897705
                      end
                    end
                    local ok, reason=pcall(native_credits.preflight_family_transition,{})
                    assert(not ok and tostring(reason):find("held recipe lost an earned effect carrier",1,true),tostring(reason))
                    assert(storage.mir_native_credits.prepared[1][id]==before and queue[1]==holder)
                    for name,state in pairs(force._states) do
                      assert(state.writes.level==prior[name][1] and state.writes.enabled==prior[name][2])
                    end
                    return
                  end
                  if not active then
                    force.research_queue={holder_id,"foreign"}
                    force.research_progress=.25; holder.saved_progress=0
                  end
                  local final=17
                  if series then
                    holder.level,holder.research_unit_count=17,256
                    force.research_queue={"foreign",holder_id}
                    local changed, ordinary=native_credits.on_research_finished({research=holder,by_script=false})
                    assert(not changed and ordinary==main and main.level==17 and not main.enabled)
                    assert(holder.enabled and force.research_queue[2]==holder and foreign.saved_progress==.19)
                    close(own_contribution(force,family,"low-density-structure"),1.6)
                    native_credits.on_load()
                    native_credits.on_configuration_changed({})
                    assert(native_credits.needs_research_events() and not main.enabled)
                    final=18
                  end
                  holder.researched=true; force.research_queue={"foreign"}
                  local changed,ordinary=native_credits.on_research_finished({research=holder,by_script=false})
                  assert(changed and ordinary==main and main.level==final and main.enabled and not holder.enabled)
                  assert(not native_credits.needs_research_events() and queue[1]==foreign and foreign.saved_progress==.19)
                  close(own_contribution(force,family,"low-density-structure"),(final-1)*se_raw)
                  close(own_contribution(force,family,"casting-low-density-structure"),same_price and se_cast_raw or 0)
                  native_credits.on_research_finished({research=holder,by_script=false})
                  assert(main.level==final)
                  force.technologies[holder_id]=nil
                  native_credits.on_configuration_changed({})
                  assert(main.level==final and main.research_unit_count==current_price)
                  no_foreign_write(force)
                ''')

    def test_fresh_force_lifecycle_drops_only_its_obsolete_prepared_recipe_work(self):
        for event_name in ("on_force_reset", "on_force_created"):
            with self.subTest(event=event_name):
                self.setUp()
                self._prepared_se_credit_world(level=1)
                self.lua.globals().event_name = event_name
                self.lua.execute(r'''
                  local family, recipe = "research_low_density_structure", "low-density-structure"
                  local id = "recipe-prod-" .. family .. "-1"
                  local mask = {[key(family,recipe)]=true}
                  local other = make_collected_force(17,1,mask,false)
                  native_credits.on_init()
                  local ledger = storage.mir_native_credits
                  local other_records = ledger.forces[17]
                  local other_work = {[id]={holder="prepared-for-another-force",level=1}}
                  -- Factorio already reset or created this force when the handler runs.
                  ledger.prepared = {[1]={[id]={holder="obsolete-prepared-holder",level=1}}, [17]=other_work}
                  native_credits.on_load()
                  assert(native_credits.needs_research_events())
                  force = make_collected_force(1,1,mask,false)
                  force.research_progress = 0
                  native_credits[event_name]({force=force})
                  assert(ledger.prepared[1]==nil and ledger.prepared[17]==other_work)
                  assert(ledger.forces[17]==other_records and game.forces[17]==other)
                  assert(record(force,family,recipe).completed==0 and record(force,family,recipe).offset==0)
                  assert(force.technologies[id].enabled and #force.research_queue==0)
                  assert(native_credits.needs_research_events())
                  no_foreign_write(force)
                  no_foreign_write(other)
                ''')

    def test_prepared_se_checks_completed_recipe_levels_before_any_credit_write(self):
        for change in ("unchanged", "lost-level", "extra-level", "empty-to-paid",
                       "missing-force", "later-force", "stale"):
            with self.subTest(change=change):
                self.setUp()
                self._prepared_se_credit_world()
                self.lua.globals().change = change
                self.lua.execute(r'''
                  local lds, processing = "research_low_density_structure", "research_processing_unit"
                  local families=prepared.families
                  local other=make_collected_force(2,8,{
                    [key(lds,"low-density-structure")]=true,
                    [key(lds,"casting-low-density-structure")]=true,
                    [key(processing,"se-processing-unit-holmium")]=true,
                  },false)
                  families[lds].completed={[force.index]=15,[other.index]=7}
                  families[processing].completed={[force.index]=15,[other.index]=7}
                  local function set_level(owner,level) advance(owner,"recipe-prod-"..lds.."-1",level,false) end
                  if change=="lost-level" then set_level(force,15)
                  elseif change=="extra-level" then set_level(force,17)
                  elseif change=="empty-to-paid" then families[lds].completed[force.index]=0
                  elseif change=="missing-force" then families[processing].completed[force.index]=nil
                  elseif change=="later-force" then set_level(other,7) end
                  local ok,result=pcall(native_credits.preflight_family_transition,event,nil,nil,prepared)
                  if change=="stale" then
                    assert(ok,result)
                    set_level(force,15)
                    ok,result=pcall(native_credits.on_configuration_changed,event,result)
                  end
                  if change=="unchanged" then
                    assert(ok,result)
                    native_credits.on_configuration_changed(event,result)
                    close(own_contribution(force,lds,"low-density-structure"),1.5)
                    close(own_contribution(force,lds,"casting-low-density-structure"),0)
                    close(own_contribution(force,processing,"se-processing-unit-holmium"),1.5)
                    close(own_contribution(other,lds,"low-density-structure"),.7)
                    close(own_contribution(other,lds,"casting-low-density-structure"),0)
                    close(own_contribution(other,processing,"se-processing-unit-holmium"),.7)
                  else
                    assert(not ok and tostring(result):find("prepared completed recipe levels changed",1,true),tostring(result))
                    if change=="later-force" then assert(tostring(result):find("on force 2:",1,true),tostring(result)) end
                    assert(next(storage)==nil)
                    for _,owner in ipairs({force,other}) do
                      for _,row in pairs(owner._states) do assert(row.writes.level==0 and row.writes.enabled==0) end
                    end
                  end
                  no_foreign_write(force);no_foreign_write(other)
                ''')

    def test_prepared_se_checks_detached_recipe_work_before_any_credit_write(self):
        for change in ("unchanged", "forgot-progress", "changed-level", "queued", "malformed", "unexpected", "stale"):
            with self.subTest(change=change):
                self.setUp()
                self._prepared_se_credit_world()
                self.lua.globals().change = change
                self.lua.execute(r'''
                  local lds, processing = "research_low_density_structure", "research_processing_unit"
                  local second = make_collected_force(2,16,{
                    [key(lds,"low-density-structure")]=true,[key(lds,"casting-low-density-structure")]=true,
                    [key(processing,"se-processing-unit-holmium")]=true,
                  },false)
                  local function parked(owner, family, progress)
                    local row=prepared.families[family]
                    row.detached = {[owner.index]={level=16,progress=progress}}
                    local technology=owner.technologies["recipe-prod-"..family.."-1"]
                    local terms=technology.prototype
                    terms.research_unit_count_formula="8000*2^(L-1)"
                    terms.research_unit_energy=3600; terms.ignore_tech_cost_multiplier=false
                    terms.research_unit_ingredients={{name="test",amount=1}}
                    technology.saved_progress=progress
                    return technology
                  end
                  local first=parked(force,lds,.27)
                  local last=parked(second,processing,.31)
                  if change=="forgot-progress" then last.saved_progress=0
                  elseif change=="changed-level" then prepared.families[processing].detached[2].level=15
                  elseif change=="queued" then second.research_queue={last};second.current_research=last
                  elseif change=="malformed" then prepared.families[processing].detached[2]=false
                  elseif change=="unexpected" then prepared.families[processing].detached={} end
                  local ok, result=pcall(native_credits.preflight_family_transition,event,nil,nil,prepared)
                  if change=="stale" then
                    assert(ok,result)
                    last.saved_progress=.34
                    ok, result=pcall(native_credits.on_configuration_changed,event,result)
                  end
                  assert(next(storage)==nil)
                  for _,owner in ipairs({force,second}) do
                    for _,row in pairs(owner._states) do assert(row.writes.level==0 and row.writes.enabled==0) end
                  end
                  if change=="unchanged" then
                    assert(ok,result)
                    native_credits.on_configuration_changed(event,result)
                    assert(first.saved_progress==.27 and last.saved_progress==.31)
                    close(own_contribution(force,lds,"low-density-structure"),1.5)
                    close(own_contribution(second,processing,"se-processing-unit-holmium"),1.5)
                  else
                    assert(not ok and tostring(result):find("prepared detached recipe research changed",1,true),tostring(result))
                  end
                ''')

    def _same_engine_unknown_paid_mask(self, opponent):
        self._published_m4_base("f210")
        self.lua.globals().unchanged_mod = opponent
        self.lua.execute('''
          BASE_ACTIVE[unchanged_mod]="1.0.0"
          if unchanged_mod=="space-age" then BASE_ACTIVE[unchanged_mod]="2.1.23" end
          reload_credits(BASE_ACTIVE,"f210")
          same_engine_event={mod_startup_settings_changed=false,
            mod_changes={["more-infinite-research"]={old_version="4.7.21003",new_version="5.0.21003"}}}
          function assert_unknown_mask_refuses(callback)
            local fresh=make_collected_force(1,1,{},false)
            local force=make_collected_force(2,8,published_base_mask,false)
            local main=force.technologies["recipe-prod-research_steel-1"]
            main.saved_progress=.27;force.research_queue={main,force.technologies.foreign}
            force.current_research=main;local queue=force.research_queue
            local ok,message=pcall(callback,same_engine_event)
            assert(not ok and tostring(message):find("unknown first paid mask",1,true),
              "unchanged "..unchanged_mod.." fabricated a first paid mask: "..tostring(message))
            assert(next(storage)==nil,"refusal wrote MIR storage")
            for _,f in ipairs({fresh,force}) do
              for _,state in pairs(f._states) do
                assert(state.writes.level==0 and state.writes.enabled==0,"refusal mutated native state")
              end
              no_foreign_write(f)
            end
            assert(force.research_queue==queue and force.current_research==main
              and main.saved_progress==.27 and force.research_progress==.42,"refusal changed invested work")
          end
        ''')

    def test_same_engine_unchanged_mods_cannot_prove_a_first_paid_mask(self):
        for opponent in ("mir-fixture-observer", "ExpandedProductivityResearch", "space-age"):
            with self.subTest(opponent=opponent):
                self.setUp()
                self._same_engine_unknown_paid_mask(opponent)
                self.lua.execute('assert_unknown_mask_refuses(native_credits.preflight_family_transition)')

    def _add_published_sif_recipients(self):
        # The production boundary requires all five published identities and
        # eleven recipes, independently authored in the preserved SIF fixture.
        published = json.loads((Path(__file__).parent / "fixtures" /
                                "sif-retained-manufacturing" / "expectations.json").read_text())
        for row in published["rows"]:
            family = json.dumps(row["family"])
            self.lua.execute(f"GROUPS[{family}]=GROUPS[{family}] or {{}}")
            for recipe in row["recipes"]:
                name = json.dumps(recipe)
                scalar = ".17" if row["family"] == "research_steel" else ".1"
                self.lua.execute(f'''local rows=GROUPS[{family}];local seen=false
                  for _,row in ipairs(rows) do if row.recipe=={name} then seen=true end end
                  if not seen then rows[#rows+1]={{recipe={name},change={scalar}}} end''')

    def test_exact_502_sif_origin_preserves_only_its_authored_canonical_mask(self):
        self._add_published_sif_recipients()
        self.lua.execute(r'''
          reload_credits({base="2.0.77",["space-age"]="2.0.77",["space-is-fake"]="1.0.60",
            ["more-infinite-research"]="5.0.20003"},"f200")
          local family="research_steel"
          local force=make_collected_force(1,8,{[key(family,"alternate-steel")]=true})
          native_credits.on_configuration_changed({mod_startup_settings_changed=true,
            mod_changes={["more-infinite-research"]={old_version="5.0.20002",new_version="5.0.20003"}}})
          close(own_contribution(force,family,"steel-plate"),7*.17)
          close(own_contribution(force,family,"casting-steel"),7*.17)
          close(own_contribution(force,family,"alternate-steel"),0)
          close(own_contribution(force,family,"multi-native"),0)
          assert(record(force,family,"steel-plate").included==false)
          no_foreign_write(force)
        ''')

    def _published_473_sif_current_fixture(self):
        self.lua.execute("GROUPS={}")
        self._add_published_sif_recipients()
        self.lua.execute(r'''
          -- Default published paid amounts and identities come from the
          -- independent retained fixture, not the destination's recipe scan.
          for _,rows in pairs(GROUPS) do for _,row in ipairs(rows) do row.change=.1 end end
          reload_credits({base="2.0.77",["elevated-rails"]="2.0.77",quality="2.0.77",
            ["space-age"]="2.0.77",["space-is-fake"]="1.0.60",["cr-commons"]="1.0.27",
            ["more-infinite-research"]="5.0.20010",
            ["mir-fixture-mir5-sif-retained-manufacturing"]="0.5.0",
            ["mir-fixture-mir5-active-mods-observer"]="0.1.0"},"f200")
          sif_paid_rows={"research_low_density_structure","research_plastic",
            "research_processing_unit","research_rocket_fuel","research_steel"}
          local mask={}
          for family,rows in pairs(GROUPS) do
            for _,row in ipairs(rows) do mask[key(family,row.recipe)]=true end
          end
          sif_force=make_collected_force(1,1,mask,true)
          for index,family in ipairs(sif_paid_rows) do
            local id="recipe-prod-"..family.."-1"
            sif_force._states[id].level=index+1
            sif_force.technologies[id].saved_progress=index/10
          end
          sif_queue={sif_force.technologies.foreign,
            sif_force.technologies["recipe-prod-research_plastic-1"]}
          sif_force.research_queue=sif_queue;sif_force.current_research=sif_queue[1]
          sif_event={mod_startup_settings_changed=false,mod_changes={
            ["more-infinite-research"]={old_version="4.7.20003",new_version="5.0.20010"}}}
          function assert_sif_paid_state_unchanged()
            for index,family in ipairs(sif_paid_rows) do
              local main=sif_force.technologies["recipe-prod-"..family.."-1"]
              assert(main.level==index+1 and not main.researched and main.saved_progress==index/10)
            end
            assert(sif_force.research_queue==sif_queue and sif_force.current_research==sif_queue[1]
              and sif_force.research_progress==.42,"paid queue/progress changed")
            no_foreign_write(sif_force)
          end
        ''')

    def test_473_sif_same_fixture_mir_only_event_preserves_all_eleven_paid_routes(self):
        self._published_473_sif_current_fixture()
        self.lua.execute(r'''
          local plan=native_credits.preflight_family_transition(sif_event)
          assert(next(storage)==nil,"preflight wrote MIR storage")
          for _,state in pairs(sif_force._states) do
            assert(state.writes.level==0 and state.writes.enabled==0,"preflight changed native state")
          end
          assert_sif_paid_state_unchanged()
          native_credits.on_configuration_changed(sif_event,plan)
          local count=0
          for index,family in ipairs(sif_paid_rows) do
            for _,row in ipairs(GROUPS[family]) do
              count=count+1
              close(own_contribution(sif_force,family,row.recipe),index*.1)
              assert(record(sif_force,family,row.recipe).included==true,"published paid route lost")
            end
          end
          assert(count==11,"published paid vector changed")
          assert_sif_paid_state_unchanged()
        ''')

    def test_473_sif_first_paid_mask_refuses_changed_fixture_or_startup_inputs(self):
        for opponent in ("fixture-version", "startup-settings"):
            with self.subTest(opponent=opponent):
                self.setUp()
                self._published_473_sif_current_fixture()
                self.lua.globals().sif_opponent = opponent
                self.lua.execute(r'''
                  if sif_opponent=="fixture-version" then
                    sif_event.mod_changes["mir-fixture-mir5-sif-retained-manufacturing"]=
                      {old_version="0.1.0",new_version="0.5.0"}
                  else sif_event.mod_startup_settings_changed=true end
                  local ok,message=pcall(native_credits.preflight_family_transition,sif_event)
                  assert(not ok and tostring(message):find("unknown first paid mask",1,true),
                    "changed inputs invented a first paid mask: "..tostring(message))
                  assert(next(storage)==nil,"refusal wrote MIR storage")
                  for _,state in pairs(sif_force._states) do
                    assert(state.writes.level==0 and state.writes.enabled==0,"refusal changed native state")
                  end
                  assert_sif_paid_state_unchanged()
                ''')

    def test_unknown_zero_completed_private_investment_cannot_invent_a_baseline(self):
        for kind in ("queued", "detached-partial"):
            with self.subTest(kind=kind):
                self.setUp()
                self.lua.globals().investment_kind = kind
                self.lua.execute(r'''
                  local id="recipe-prod-research_steel-1"
                  local force=make_collected_force(1,1,{},true)
                  local main=force.technologies[id]
                  if investment_kind=="queued" then force.research_queue={main};force.current_research=main
                  else main.saved_progress=.27 end
                  local ok,message=pcall(native_credits.on_configuration_changed,{mod_startup_settings_changed=true,
                    mod_changes={["more-infinite-research"]={old_version="4.7.21003",new_version="5.0.21003"}}})
                  assert(not ok and tostring(message):find("native family",1,true),"zero completed discarded original investment")
                  assert(storage.mir_native_credits==nil,"unknown invested baseline wrote storage")
                  for _,state in pairs(force._states) do assert(state.writes.level==0 and state.writes.enabled==0) end
                  assert(main.saved_progress==(investment_kind=="detached-partial" and .27 or nil))
                  no_foreign_write(force)
                ''')

    def test_known_502_sif_zero_completed_queue_keeps_its_canonical_right(self):
        self._add_published_sif_recipients()
        self.lua.execute(r'''
          reload_credits({base="2.0.77",["space-age"]="2.0.77",["space-is-fake"]="1.0.60",
            ["more-infinite-research"]="5.0.20003"},"f200")
          local family,id="research_steel","recipe-prod-research_steel-1"
          local force=make_collected_force(1,1,{},true)
          local main=force.technologies[id]
          force.research_queue={main,main,force.technologies.foreign};force.current_research=main
          local queue=force.research_queue
          native_credits.on_configuration_changed({mod_startup_settings_changed=true,
            mod_changes={["more-infinite-research"]={old_version="5.0.20002",new_version="5.0.20003"}}})
          assert(record(force,family,"steel-plate").payable==true,"known first queue lost canonical reward")
          assert(record(force,family,"steel-plate").pending==2 and native_credits.needs_research_events())
          for completed=1,2 do
            advance(force,id,completed,true);native_credits.on_research_finished({research=main})
            close(own_contribution(force,family,"steel-plate"),completed*.17)
            close(own_contribution(force,family,"casting-steel"),completed*.17)
            close(own_contribution(force,family,"alternate-steel"),0)
          end
          advance(force,id,3,true);native_credits.on_research_finished({research=main})
          close(own_contribution(force,family,"steel-plate"),2*.17)
          assert(not native_credits.needs_research_events())
          assert(force.research_queue==queue and force.current_research==main and force.research_progress==.42)
          no_foreign_write(force)
        ''')

    def test_disappearing_paid_recipe_cannot_be_silently_forgotten(self):
        self.lua.execute(r'''
          local family,id="research_steel","recipe-prod-research_steel-1"
          local force=make_collected_force(1,8,{[key(family,"alternate-steel")]=true})
          native_credits.on_init();set_mask(force,{},true);native_credits.on_configuration_changed()
          local prior=record(force,family,"alternate-steel").offset
          for i=#GROUPS[family],1,-1 do if GROUPS[family][i].recipe=="alternate-steel" then table.remove(GROUPS[family],i) end end
          force.technologies["mir-native-credit-research_steel-alternate-steel-positive"]=nil
          force.technologies["mir-native-credit-research_steel-alternate-steel-negative"]=nil
          reload_credits()
          local ok,message=pcall(native_credits.on_configuration_changed,{})
          assert(not ok and tostring(message):find("native family",1,true),"missing paid route silently retired")
          assert(record(force,family,"alternate-steel").offset==prior)
          no_foreign_write(force)
        ''')

    def test_false_pending_right_survives_another_configuration_without_minting(self):
        self.lua.execute(r'''
          local family,id="research_steel","recipe-prod-research_steel-1"
          local force=make_collected_force(1,8,{})
          local main=force.technologies[id];force.research_queue={main};force.current_research=main
          native_credits.on_init()
          -- The changed private vector would pay a recipe the old work did
          -- not earn. Its literal false right must survive a second config.
          set_mask(force,{[key(family,"alternate-steel")]=true},true)
          native_credits.on_configuration_changed();native_credits.on_configuration_changed()
          assert(record(force,family,"alternate-steel").payable==false)
          advance(force,id,8,true);native_credits.on_research_finished({research=main})
          close(own_contribution(force,family,"alternate-steel"),0)
          no_foreign_write(force)
        ''')

    def test_removing_all_groups_cannot_bypass_prior_paid_state(self):
        self.lua.execute(r'''
          local family="research_steel"
          local force=make_collected_force(1,8,{[key(family,"alternate-steel")]=true})
          native_credits.on_init();set_mask(force,{},true);native_credits.on_configuration_changed()
          GROUPS={};reload_credits()
          local ok,message=pcall(native_credits.on_configuration_changed,{})
          assert(not ok and tostring(message):find("native family",1,true))
          assert(record(force,family,"alternate-steel").offset==7)
        ''')

    def test_empty_family_baseline_proves_a_later_recipe_was_not_paid(self):
        self.lua.execute(r'''
          local family,id="research_steel","recipe-prod-research_steel-1"
          local force=make_collected_force(1,8,{})
          GROUPS[family]={};reload_credits();native_credits.on_init()
          GROUPS[family]={{recipe="alternate-steel",change=.17}}
          reload_credits();set_mask(force,{[key(family,"alternate-steel")]=true})
          native_credits.on_configuration_changed()
          close(own_contribution(force,family,"alternate-steel"),0)
          assert(record(force,family,"alternate-steel").offset==-7)
        ''')

    def test_read_only_load_rebinds_only_an_existing_pending_right(self):
        self.lua.execute(r'''
          local family,id="research_steel","recipe-prod-research_steel-1"
          local force=make_collected_force(1,8,{[key(family,"alternate-steel")]=true})
          local main=force.technologies[id];force.research_queue={main};force.current_research=main
          native_credits.on_init();assert(not native_credits.needs_research_events())
          set_mask(force,{},true);native_credits.on_configuration_changed()
          local before=record(force,family,"alternate-steel")
          assert(native_credits.needs_research_events())
          reload_credits();assert(not native_credits.needs_research_events())
          local saved=game;game=nil;native_credits.on_load();game=saved
          assert(native_credits.needs_research_events() and record(force,family,"alternate-steel")==before)
          for _,state in pairs(force._states) do state.writes.level=0;state.writes.enabled=0 end
          native_credits.on_load()
          for _,state in pairs(force._states) do assert(state.writes.level==0 and state.writes.enabled==0) end
          native_credits.on_research_cancelled({force=force,research={[id]=1}})
          assert(not native_credits.needs_research_events())
        ''')

    def test_each_main_and_carrier_requires_its_own_creation_custody(self):
        self.lua.execute(r'''
          local row=require("research.native_credit_definitions").collected_descriptors(GROUPS)[1]
          for _,name in ipairs({row.main_id,row.positive_id,row.negative_id}) do
            foreign_creation=name
            local ok,message=pcall(reload_credits)
            assert(not ok and tostring(message):find("creation custody",1,true))
            assert(storage.mir_native_credits==nil)
          end
        ''')

    def test_empty_first_paid_group_cannot_invent_a_complete_old_mask(self):
        self.lua.execute(r'''
          local family,id="research_steel","recipe-prod-research_steel-1"
          local original=GROUPS
          for _,kind in ipairs({"earned","queued","detached-partial"}) do
            storage={};game.forces={};GROUPS=original;reload_credits()
            local force=make_collected_force(1,kind=="earned" and 8 or 1,{},true)
            local main=force.technologies[id]
            if kind=="queued" then force.research_queue={main};force.current_research=main
            elseif kind=="detached-partial" then main.saved_progress=.27 end
            GROUPS={[family]={}};reload_credits()
            local ok,message=pcall(native_credits.on_configuration_changed,{mod_startup_settings_changed=true,
              mod_changes={["more-infinite-research"]={old_version="4.7.21003",new_version="5.0.21003"}}})
            assert(not ok and tostring(message):find("native family",1,true),"empty first group fabricated "..kind.." mask")
            assert(storage.mir_native_credits==nil,"empty-group refusal wrote a baseline")
            for _,state in pairs(force._states) do assert(state.writes.level==0 and state.writes.enabled==0) end
          end
        ''')

    def test_empty_group_still_requires_the_named_main_and_its_creation_history(self):
        self.lua.execute(r'''
          local family,id="research_steel","recipe-prod-research_steel-1"
          local force=make_collected_force(1,1,{},true)
          GROUPS={[family]={}};foreign_creation=id
          local ok,message=pcall(reload_credits)
          assert(not ok and tostring(message):find("creation custody",1,true),"empty group bypassed main custody")
          foreign_creation=nil;reload_credits();force.technologies[id]=nil
          ok,message=pcall(native_credits.on_configuration_changed,{})
          assert(not ok and tostring(message):find("native family",1,true),"empty group ignored a missing main")
          assert(storage.mir_native_credits==nil)
        ''')

    def test_credit_parse_does_not_import_the_inactive_sif_adapter(self):
        self.lua.execute(r'''
          local name="compatibility.modern_catalogue.sif_retained"
          package.loaded[name]=nil;package.preload[name]=function()error("inactive SIF adapter imported")end
          reload_credits()
          assert(package.loaded[name]==nil)
          local definitions=require("research.native_credit_definitions")
          local first=definitions.published_sif_contracts()
          first[1].recipes[1][1]="tampered"
          assert(definitions.published_sif_contracts()[1].recipes[1][1]=="casting-low-density-structure")
          local sets=definitions.published_sif_paid_recipe_sets();sets.research_steel["steel-plate"]=nil
          assert(definitions.published_sif_paid_recipe_sets().research_steel["steel-plate"])
          local contracts=require("research.native_credit_contracts")
          local base=contracts.published_beta_base_paid_recipe_sets()
          base.research_steel["steel-plate"]=nil;base.research_plastic=nil
          local again=contracts.published_beta_base_paid_recipe_sets()
          assert(again.research_steel["steel-plate"] and again.research_plastic["plastic-bar"])
        ''')

    def test_configuration_counts_the_native_queue_per_force_and_phase(self):
        self.lua.execute(r'''
          local family,id="research_steel","recipe-prod-research_steel-1"
          local force=make_collected_force(1,8,{[key(family,"alternate-steel")]=true})
          local main=force.technologies[id]
          native_credits.on_init()
          local scans=0
          force.research_queue=setmetatable({main,main,force.technologies.foreign},{__ipairs=function(values)
            scans=scans+1
            return function(rows,index)index=index+1;if rows[index] then return index,rows[index] end end,values,0
          end})
          force.current_research=main;set_mask(force,{},true)
          native_credits.on_configuration_changed()
          -- Preflight, pre-write validation, application and post-setter
          -- validation can each count the queue once across all five rows.
          assert(scans<=4,"native queue counting exceeded the per-force phase bound")
          assert(record(force,family,"alternate-steel").pending==2)
          no_foreign_write(force)
        ''')


    def test_force_merge_retains_destination_rights_and_discards_source_research(self):
        # LuaGameScript.merge_forces retains destination technologies/bonuses;
        # it does not combine source research. Native engine runs remain required.
        cases = [(kind, earned) for kind in ("empty", "earned", "signed", "queued", "partial", "cancelled")
                 for earned in (0, 7)]
        for source_kind, earned in cases:
            with self.subTest(source=source_kind, destination_earned=earned):
                self.setUp()
                self._add_published_sif_recipients()
                self.lua.globals().source_kind = source_kind
                self.lua.globals().destination_earned = earned
                self.lua.execute('''
                  reload_credits({base="2.0.77",["space-age"]="2.0.77",["space-is-fake"]="1.0.60",
                    ["more-infinite-research"]="5.0.20003"},"f200")
                  local family,id="research_steel","recipe-prod-research_steel-1"
                  local destination=make_collected_force(1,destination_earned+1,{},true)
                  local source=make_collected_force(17,source_kind=="earned" and 8 or 1,{},true)
                  local main,source_main=destination.technologies[id],source.technologies[id]
                  destination.research_queue={main,main,destination.technologies.foreign}
                  destination.current_research=main;main.saved_progress=.27
                  if source_kind=="queued" then source.research_queue={source_main};source.current_research=source_main end
                  if source_kind=="partial" then source_main.saved_progress=.19 end
                  native_credits.on_configuration_changed({mod_startup_settings_changed=true,
                    mod_changes={["more-infinite-research"]={old_version="5.0.20002",new_version="5.0.20003"}}})
                  if source_kind=="signed" then
                    for _,d in ipairs(native_credit_definitions.collected_descriptors(GROUPS)) do
                      if d.family==family and d.recipe=="steel-plate" then
                        source._states[d.positive_id].level=6;source._states[d.negative_id].level=4
                        record(source,family,"steel-plate").offset=2
                      end
                    end
                  end
                  assert(record(destination,family,"steel-plate").payable==true)
                  assert(record(destination,family,"alternate-steel").payable==false)
                  local queue=destination.research_queue
                  local order={};for i,t in ipairs(queue) do order[i]=t.name end
                  local source_index=source.index
                  game.forces[source_index]=nil;source.valid=false -- native post-merge invalidation
                  native_credits.on_forces_merged({source_index=source_index,destination=destination})
                  assert(storage.mir_native_credits.forces[source_index]==nil
                    and storage.mir_native_credits.families[source_index]==nil,"source history survived native destruction")
                  assert(record(destination,family,"steel-plate").payable==true
                    and record(destination,family,"steel-plate").pending==2,"destination pending right was reset")
                  assert(record(destination,family,"alternate-steel").payable==false
                    and record(destination,family,"alternate-steel").pending==2,"literal-false right was changed")
                  assert(native_credits.needs_research_events())
                  native_credits.on_load();assert(native_credits.needs_research_events(),"load lost pending subscription")
                  close(own_contribution(destination,family,"steel-plate"),destination_earned*.17)
                  local completions=2
                  if source_kind=="cancelled" then
                    native_credits.on_research_cancelled({force=destination,research={[id]=1}})
                    completions=1
                    assert(record(destination,family,"steel-plate").pending==1)
                  end
                  for completed=1,completions do
                    advance(destination,id,destination_earned+completed,true);native_credits.on_research_finished({research=main})
                    close(own_contribution(destination,family,"steel-plate"),(destination_earned+completed)*.17)
                    close(own_contribution(destination,family,"casting-steel"),(destination_earned+completed)*.17)
                    close(own_contribution(destination,family,"alternate-steel"),0)
                  end
                  assert(not native_credits.needs_research_events())
                  advance(destination,id,destination_earned+completions+1,true);native_credits.on_research_finished({research=main})
                  close(own_contribution(destination,family,"steel-plate"),(destination_earned+completions)*.17)
                  assert(destination.research_queue==queue and #queue==#order)
                  for i,t in ipairs(queue) do assert(t.name==order[i],"destination queue order changed") end
                  assert(destination.current_research==main and destination.research_progress==.42 and main.saved_progress==.27)
                  no_foreign_write(destination)
                ''')

    def test_force_merge_refuses_inconsistent_destination_before_any_mir_write(self):
        for broken in ("offset", "record", "history", "completed"):
            with self.subTest(broken=broken):
                self.setUp()
                self._add_published_sif_recipients()
                self.lua.globals().broken = broken
                self.lua.execute('''
                  reload_credits({base="2.0.77",["space-age"]="2.0.77",["space-is-fake"]="1.0.60",
                    ["more-infinite-research"]="5.0.20003"},"f200")
                  local family,id="research_steel","recipe-prod-research_steel-1"
                  local destination=make_collected_force(1,1,{},true)
                  local source=make_collected_force(17,1,{},true)
                  local main=destination.technologies[id]
                  destination.research_queue={main};destination.current_research=main
                  native_credits.on_configuration_changed({mod_startup_settings_changed=true,
                    mod_changes={["more-infinite-research"]={old_version="5.0.20002",new_version="5.0.20003"}}})
                  local state=storage.mir_native_credits
                  if broken=="offset" then record(destination,family,"steel-plate").offset=7 end
                  if broken=="record" then state.forces[1][key(family,"steel-plate")]=nil end
                  if broken=="history" then state.families[1][family]=nil end
                  if broken=="completed" then record(destination,family,"steel-plate").completed=1 end
                  local before={}
                  for index,force in ipairs({destination,source}) do
                    before[index]={}
                    for name,s in pairs(force._states) do before[index][name]={s.writes.level,s.writes.enabled} end
                  end
                  local destination_records,source_records=state.forces[1],state.forces[17]
                  local history=state.families[1]
                  local ok,message=pcall(native_credits.on_forces_merged,{source_index=17,destination=destination})
                  assert(not ok and tostring(message):find("native family",1,true),"inconsistent destination admitted")
                  assert(state.forces[1]==destination_records and state.forces[17]==source_records
                    and state.families[1]==history,"refusal cleared existing history")
                  for index,force in ipairs({destination,source}) do
                    for name,s in pairs(force._states) do
                      assert(s.writes.level==before[index][name][1] and s.writes.enabled==before[index][name][2],
                        "late merge refusal mutated native state")
                    end
                  end
                  no_foreign_write(destination)
                ''')


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lua-runtime-dir", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.lua_runtime_dir.resolve(strict=True)))
    from lupa.lua52 import LuaRuntime
    unittest.main(argv=[sys.argv[0]])
