"""Independent full/individual BobTech continuation science and publication."""
import argparse
from copy import deepcopy
import gzip
import hashlib
import json
from pathlib import Path
import sys
import unittest

from lua_table_values import from_lua
import test_bob_plates_f210_pipeline as pipeline

ROOT = Path(__file__).resolve().parents[1]
CONTEXT = ROOT / "tests/fixtures/bob-tech-progression-f210-upstream-context.json.gz"
CONTEXT_SHA256 = "724E48BBACAA76FA18E692CA13A8D8314948EB60D6DDD49538700E99D37B3BD3"
ENGINE = "FE4A1DA30F322A0D0B8AEB3DF7276332222BAAA143E2352569B723E84B2B9060"
PUBLISHED = "B6EB9430056ABD384DB00F94929FE7DAC0A37441ACF4BC277946689682628852"


class BobTechProgressionF210PipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data = CONTEXT.read_bytes()
        if len(data) > 192 * 1024 or hashlib.sha256(data).hexdigest().upper() != CONTEXT_SHA256:
            raise AssertionError("BobTech upstream-only context identity/bound changed")
        cls.context = json.loads(gzip.decompress(data))
        pipeline.BobPlatesF210PipelineTests.setUpClass()

    def stage(self, case, *, raw=None, startup=None, mods=None):
        captured = self.context["cases"][case]
        lua = LuaRuntime(unpack_returned_tuples=True)
        # Capture the real runtime even when preflight raises. Only its Python
        # factory is supplied; every Lua module and stage executes unchanged.
        original = pipeline.LuaRuntime
        pipeline.LuaRuntime = lambda **options: lua
        try:
            pipeline.BobPlatesF210PipelineTests().stage("q097", startup_overrides=startup,
                raw_override=raw if raw is not None else captured["raw"], mods_override=mods if mods is not None else captured["selection"])
            return lua, None
        except Exception as error:
            return lua, str(error)
        finally:
            pipeline.LuaRuntime = original

    def test_exact_upstream_and_published_provenance_excludes_candidate_worlds(self):
        self.assertEqual("MIR5BobTechProgressionF210PipelineContextV1", self.context["schema"])
        self.assertEqual({"q005", "q113", "q114"}, set(self.context["cases"]))
        self.assertIn("no candidate world", self.context["scope"])
        for case in self.context["cases"].values():
            for arm in ("upstream", "published"):
                provenance = case["provenance"][arm]
                self.assertEqual(ENGINE, provenance["engine"]["sha256"])
                self.assertEqual("ea41cbc6d27626283db9d8bbf6211b2171b6e36a", provenance["source_head"])
                self.assertEqual(64, len(provenance["raw_sha256"]))
            self.assertEqual(PUBLISHED, case["provenance"]["published"]["mir_archive"]["sha256"])
            self.assertIsNone(case["provenance"]["upstream"]["mir_archive"])

    def test_full_pipeline_matches_all_ten_independent_published_continuations(self):
        for case, count in (("q005", 2), ("q113", 4), ("q114", 4)):
            with self.subTest(case=case):
                lua, error = self.stage(case)
                self.assertIsNone(error)
                emitted = from_lua(lua, lua.globals().emitted)
                expected = self.context["cases"][case]["expected"]
                self.assertEqual(count, len(expected))
                for name, published in expected.items():
                    self.assertIn(name, emitted)
                    self.assertEqual(pipeline._technology_contract(published),
                                     pipeline._technology_contract(emitted[name]), (case, name))

    def test_science_productivity_retains_the_individual_bobtech_space_age_cost(self):
        # The independent EA41 q114 published audit records the configured
        # Space Age tuple. The Base q113 omission was replaced by the authored
        # six-pack Base family, with eligible lab-input effects collected separately.
        base_packs = ["automation-science-pack", "logistic-science-pack", "chemical-science-pack",
                      "production-science-pack", "military-science-pack", "utility-science-pack"]
        advanced = "bob-advanced-logistic-science-pack"
        space_age_packs = base_packs + ["space-science-pack", "agricultural-science-pack",
            "metallurgic-science-pack", "electromagnetic-science-pack", "cryogenic-science-pack",
            "promethium-science-pack", advanced]
        identity = "recipe-prod-research_science_pack_productivity-1"
        for case, packs, producer_packs in (("q113", base_packs, base_packs + [advanced]),
                                             ("q114", space_age_packs, space_age_packs)):
            with self.subTest(case=case):
                lua, error = self.stage(case)
                self.assertIsNone(error)
                row = from_lua(lua, lua.globals().emitted)[identity]
                self.assertEqual({"count_formula": "8000*2^(L-1)", "time": 120,
                                  "ingredients": [[name, 1] for name in packs]}, row["unit"])
                self.assertEqual(packs, row["prerequisites"])
                self.assertCountEqual([{"type": "change-recipe-productivity", "recipe": name, "change": .1}
                                       for name in producer_packs], row["effects"])

        # The historical cost tuple must not replace collection of other lab-input producers.
        extra = "mir-fixture-extra-science-pack"
        raw = deepcopy(self.context["cases"]["q114"]["raw"])
        raw["item"][extra] = {"name": extra, "type": "item"}
        raw["recipe"][extra] = deepcopy(raw["recipe"]["automation-science-pack"])
        raw["recipe"][extra].update(name=extra, results=[{"type": "item", "name": extra, "amount": 1}])
        raw["lab"]["lab"]["inputs"].append(extra)
        lua, error = self.stage("q114", raw=raw)
        self.assertIsNone(error)
        row = from_lua(lua, lua.globals().emitted)[identity]
        self.assertEqual([[name, 1] for name in space_age_packs], row["unit"]["ingredients"])
        self.assertIn({"type": "change-recipe-productivity", "recipe": extra, "change": .1}, row["effects"])

    def q114_prepared(self, phase, quotes=None, *, case="q114", helper=None, startup=None):
        # Independent actual old12 facts, not read from the candidate or its quote validator.
        packs = ["automation-science-pack", "logistic-science-pack", "chemical-science-pack",
                 "production-science-pack", "military-science-pack", "utility-science-pack",
                 "space-science-pack", "agricultural-science-pack", "metallurgic-science-pack",
                 "electromagnetic-science-pack", "cryogenic-science-pack", "promethium-science-pack"]
        public = "recipe-prod-research_science_pack_productivity-1"
        formula, time, price = ("9000*3^(L-1)", 45, 27000) if startup else ("8000*2^(L-1)", 120, 16000)
        terms = [price, time * 60] + [entry for pack in packs for entry in (pack, 1)]
        default = [{"force": 1, "id": public, "level": 2, "terms": terms,
                    "count": 2, "formula": formula, "ignore_price": False, "multiplier": 1},
                   {"force": 2, "id": public, "level": 2, "terms": terms}]
        raw = deepcopy(self.context["cases"][case]["raw"])
        raw.setdefault("mod-data", {})["mir-prepared-recipe-work"] = {
            "type": "mod-data", "name": "mir-prepared-recipe-work",
            "data": {"q114_phase": phase, "quotes": default if quotes is None else quotes}}
        mods = deepcopy(self.context["cases"][case]["selection"])
        mods["mir-worker-storage-preparation"] = helper or ("0.1.1" if phase == "current" else "0.1.0")
        return self.stage(case, raw=raw, mods=mods, startup=startup)

    def test_q114_predecessor_terms_are_finite_preparation_only_and_phase_identical(self):
        public = "recipe-prod-research_science_pack_productivity-1"
        prefix = "mir-prepared-" + public + "-force-"
        repeated, parked = prefix + "1-paid-2", prefix + "2-paid"
        old = ["automation-science-pack", "logistic-science-pack", "chemical-science-pack",
               "production-science-pack", "military-science-pack", "utility-science-pack",
               "space-science-pack", "agricultural-science-pack", "metallurgic-science-pack",
               "electromagnetic-science-pack", "cryogenic-science-pack", "promethium-science-pack"]
        advanced = "bob-advanced-logistic-science-pack"
        for case in ("q005", "q113", "q114"):
            lua, error = self.stage(case)
            self.assertIsNone(error)
            emitted = from_lua(lua, lua.globals().emitted)
            self.assertFalse(any(name.startswith(prefix) or name == "mir-bobtech-science-productivity-old-terms-1"
                                 for name in emitted))
        matrices = {}
        for phase, packs in (("old", old), ("current", old + [advanced])):
            lua, error = self.q114_prepared(phase)
            self.assertIsNone(error)
            rows = from_lua(lua, lua.globals().emitted)
            self.assertEqual([[name, 1] for name in packs], rows[public]["unit"]["ingredients"])
            self.assertEqual(packs, rows[public]["prerequisites"])
            self.assertEqual(13, len(rows[public]["effects"]))
            self.assertEqual({"count_formula": "8000*2^(L-1)", "time": 120,
                              "ingredients": [[name, 1] for name in old]}, rows[repeated]["unit"])
            self.assertEqual(3, rows[repeated]["max_level"])
            self.assertTrue(rows[repeated]["upgrade"])
            self.assertEqual({"count": 16000, "time": 120,
                              "ingredients": [[name, 1] for name in old]}, rows[parked]["unit"])
            self.assertNotEqual("infinite", rows[parked].get("max_level"))
            for name in (repeated, parked):
                self.assertFalse(rows[name]["enabled"])
                self.assertFalse(rows[name]["visible_when_disabled"])
                self.assertFalse(rows[name].get("effects"))
            matrices[phase] = [rows[repeated], rows[parked], rows[public]["effects"]]
        self.assertEqual(matrices["old"], matrices["current"])
        for case in ("q005", "q113"):
            lua, error = self.q114_prepared("old", case=case)
            self.assertIsNotNone(error)
            self.assertIn("individual Space Age profile", error)
            self.assertEqual(0, lua.globals().technology_writes)
        lua, error = self.q114_prepared("old", helper="0.1.1")
        self.assertIn("invalid prepared BobTech science terms phase", error)
        self.assertEqual(0, lua.globals().technology_writes)
        lua, error = self.q114_prepared("current", helper="0.1.0")
        self.assertIn("invalid prepared BobTech science terms phase", error)
        self.assertEqual(0, lua.globals().technology_writes)
        custom = {"ips-cost-base-research_science_pack_productivity": 9000,
                  "ips-cost-growth-research_science_pack_productivity": 3,
                  "ips-research-time-research_science_pack_productivity": 45}
        for phase in ("old", "current"):
            lua, error = self.q114_prepared(phase, startup=custom)
            self.assertIsNone(error)
            row = from_lua(lua, lua.globals().emitted)[repeated]
            self.assertEqual("9000*3^(L-1)", row["unit"]["count_formula"])
            self.assertEqual(45, row["unit"]["time"])

    def test_q114_prepared_quote_opponents_refuse_before_publication(self):
        public = "recipe-prod-research_science_pack_productivity-1"
        old = ["automation-science-pack", "logistic-science-pack", "chemical-science-pack",
               "production-science-pack", "military-science-pack", "utility-science-pack",
               "space-science-pack", "agricultural-science-pack", "metallurgic-science-pack",
               "electromagnetic-science-pack", "cryogenic-science-pack", "promethium-science-pack"]
        quote = {"force": 1, "id": public, "level": 2, "terms": [16000, 7200] +
                 [entry for pack in old for entry in (pack, 1)], "count": 2,
                 "formula": "8000*2^(L-1)", "ignore_price": False, "multiplier": 1}
        for opponent in ("advanced", "duplicate", "amount", "count", "formula", "energy", "force", "phase", "foreign", "single", "overflow", "sparse"):
            with self.subTest(opponent=opponent):
                changed = deepcopy(quote);phase = "old";quotes = [changed]
                if opponent == "advanced": changed["terms"][2] = "bob-advanced-logistic-science-pack"
                elif opponent == "duplicate": changed["terms"][4] = changed["terms"][2]
                elif opponent == "amount": changed["terms"][3] = 2
                elif opponent == "count": changed["count"] = 1001
                elif opponent == "formula": changed["formula"] = "1"
                elif opponent == "energy": changed["terms"][1] = 60
                elif opponent == "force": quotes.append(deepcopy(changed))
                elif opponent == "phase": phase = "unrecognised"
                elif opponent == "foreign": changed["id"] = "foreign-research-1"
                elif opponent == "single": changed.pop("count")
                elif opponent == "overflow": changed["terms"][0] = 2**32
                elif opponent == "sparse": quotes = {1: changed, 3: deepcopy(changed)}
                lua, error = self.q114_prepared(phase, quotes)
                self.assertIsNotNone(error)
                self.assertEqual(0, lua.globals().technology_writes)
        for phase in ("old", "current"):
            lua, error = self.q114_prepared(phase, [])
            self.assertIsNone(error)
            emitted = from_lua(lua, lua.globals().emitted)
            self.assertFalse(any(name.startswith("mir-prepared-" + public) for name in emitted))
            self.assertEqual([[name, 1] for name in old + (["bob-advanced-logistic-science-pack"] if phase == "current" else [])],
                             emitted[public]["unit"]["ingredients"])

    def test_q114_direct_transition_requires_observed_absence_or_preparation(self):
        lua = LuaRuntime(unpack_returned_tuples=True)
        lua.execute("package.path = ... .. '/?.lua;' .. package.path", (ROOT / "source").as_posix())
        lua.execute(r"""
          local checkpoint_path, reader_path, native_path = ...
          local mir, helper = "more-infinite-research", "mir-worker-storage-preparation"
          local id, advanced = "recipe-prod-research_science_pack_productivity-1", "bob-advanced-logistic-science-pack"
          local active={base="2.1.25",["space-age"]="2.1.25",quality="2.1.25",["elevated-rails"]="2.1.25",
            recycler="2.1.25",bobtech="2.1.0",[mir]="5.0.21046"}
          local target={id="f210",distribution_version=active[mir]}
          local packs={"automation-science-pack","logistic-science-pack","chemical-science-pack",
            "production-science-pack","military-science-pack","utility-science-pack","space-science-pack",
            "agricultural-science-pack","metallurgic-science-pack","electromagnetic-science-pack",
            "cryogenic-science-pack","promethium-science-pack",advanced}
          local ingredients={};for _,name in ipairs(packs)do ingredients[#ingredients+1]={name=name,amount=1}end
          local prototype={name=id,level=1,max_level=4294967295,hidden=false,
            research_unit_count_formula="8000*2^(L-1)",research_unit_energy=7200,ignore_tech_cost_multiplier=false,
            research_unit_ingredients=ingredients,prerequisites={[advanced]={name=advanced}}}
          local function force(index,name,enabled,level,gate)
            local source={name=id,level=level,researched=false,saved_progress=0,enabled=true,prototype=prototype}
            local foreign={name="foreign-7",level=7,saved_progress=.125}
            return {index=index,name=name,research_enabled=enabled,technologies={[id]=source,[advanced]={researched=gate},
              [foreign.name]=foreign},research_queue={},research_progress=0}
          end
          local player,enemy=force(1,"player",true,3,true),force(2,"enemy",false,1,true)
          local messages={}
          local env=setmetatable({script={active_mods=active},game={forces={player,enemy}},storage={},
            log=function(message)messages[#messages+1]=message end,
            prototypes={technology={[id]=prototype},get_history=function()return {created=mir}end}}, {__index=_G})
          local checkpoint=assert(loadfile(checkpoint_path,"t",env))()
          local reader
          env.require=function(name)
            if name=="research.worker_storage_checkpoint" then return checkpoint end
            if name=="runtime.prepared_recipe_checkpoint" then return reader end
            if name=="platform.target" then return target end
            if name=="runtime.catalogue" then return {native_credit_groups=function()return {}end,
              native_credit_scalars=function()return {}end}end
            return require(name)
          end
          reader=assert(loadfile(reader_path,"t",env))()
          local native=assert(loadfile(native_path,"t",env))()
          local event={mod_startup_settings_changed=false,mod_changes={[mir]={old_version="5.0.21045",new_version=active[mir]}}}
          local function plan()return native.preflight_family_transition(event)end
          local function reject(set,undo,diagnostic)
            set();local ok,message=pcall(plan);undo()
            assert(not ok and tostring(message):find("MIR-Q114-PREPARE",1,true) and tostring(message):find(diagnostic,1,true),tostring(message))
            assert(next(env.storage)==nil and player.technologies[id].level==3 and player.technologies[id].enabled)
          end
          local source,gate=player.technologies[id],player.technologies[advanced]
          native.on_configuration_changed(event,plan());assert(next(env.storage)==nil)
          reject(function()player.research_queue={source};player.current_research=source;player.research_progress=.42 end,
            function()player.research_queue={};player.current_research=nil;player.research_progress=0 end,"old-price research is queued")
          reject(function()source.saved_progress=.27 end,function()source.saved_progress=0 end,"old-price research is parked")
          reject(function()gate.researched=false end,function()gate.researched=true end,"prior work is unproven")
          reject(function()enemy.technologies[advanced].researched=false end,
            function()enemy.technologies[advanced].researched=true end,"prior work is unproven")
          reject(function()event.mod_startup_settings_changed=true end,function()event.mod_startup_settings_changed=false end,"startup settings changed")
          reject(function()active.editor="1";event.mod_changes.editor={new_version="1"}end,
            function()active.editor=nil;event.mod_changes.editor=nil end,"another mod or engine changed")
          local prerequisite=prototype.prerequisites[advanced]
          reject(function()prototype.prerequisites[advanced]=nil end,function()prototype.prerequisites[advanced]=prerequisite end,"prerequisite is unavailable")
          reject(function()table.remove(ingredients)end,function()ingredients[13]={name=advanced,amount=1}end,"missing the advanced pack")
          -- A fresh map or an already current predecessor does not own old12
          -- paid terms; the guard must not become a blanket BobTech veto.
          source.saved_progress=.25
          assert(native.preflight_family_transition(nil,true))
          event.mod_changes[mir].old_version="5.0.21046";assert(plan())
          event.mod_changes[mir].old_version="5.0.21045"
          event.mod_changes.bobtech={new_version=active.bobtech};assert(plan());event.mod_changes.bobtech=nil
          assert(next(env.storage)==nil and source.saved_progress==.25)
          -- An old save whose absence cannot be inferred can still witness
          -- an empty quote set. Both phases must retain the full empty frame.
          source.saved_progress=0;gate.researched=false
          local current_ingredients=ingredients;local old_ingredients={}
          for i=1,12 do old_ingredients[i]=ingredients[i]end
          prototype.research_unit_ingredients=old_ingredients
          prototype.effects={{type="change-recipe-productivity",recipe="science-item",change=.1}}
          local contracts=require("research.native_credit_contracts")
          local previous={};for name,version in pairs(active)do previous[name]=version end;previous[mir]="5.0.21045"
          local saved={schema=1,purpose="q114-science-terms",mir=previous[mir],source_mods=previous,tick=100,
            was_paused=false,forces={},q114={id=id,terms=contracts.paid_family_terms(prototype),
              effects={["science-item"]=.1},completed={},detached={}}}
          for _,f in ipairs({player,enemy})do
            local main=f.technologies[id];main.visible_when_disabled=false;main.force=f
            f.recipes={["science-item"]={productivity_bonus=(main.level-1)*.1}}
            local frame=checkpoint.capture_queue_frame(f,function(_,technology)return technology.saved_progress end)
            frame.name=f.name;frame.levels={};frame.q114={level=main.level,researched=false,enabled=true,visible=false,
              saved_progress=0,bonuses={["science-item"]=f.recipes["science-item"].productivity_bonus}}
            saved.forces[f.index]=frame;saved.q114.completed[f.index]=main.level-1
          end
          env.game.tick=100;env.game.tick_paused=true;active[helper]="0.1.0"
          env.remote={interfaces={[helper]={checkpoint=true}},call=function()return saved end}
          local marker={q114_phase="old",quotes={}}
          env.prototypes.mod_data={["mir-prepared-recipe-work"]={data=marker}}
          reader=assert(loadfile(reader_path,"t",env))();native=assert(loadfile(native_path,"t",env))()
          native.on_configuration_changed(event)
          local state=assert(env.storage.mir_native_credits)
          assert(state.q114_handoff and not next(state.q114_handoff.transfers) and native.needs_research_events()
            and not state.prepared and env.game.tick_paused and source.level==3)
          assert(messages[#messages]=="[MIR BobTech preparation] Old-contract handoff verified and frozen.")
          local ok,message=pcall(native.on_research_finished,{research=source,by_script=false})
          assert(not ok and tostring(message):find("current-contract phase",1,true))
          marker.q114_phase="current";active[helper]="0.1.1";prototype.research_unit_ingredients=current_ingredients
          reader=assert(loadfile(reader_path,"t",env))();native=assert(loadfile(native_path,"t",env))();native.on_load()
          native.on_configuration_changed({mod_startup_settings_changed=false,mod_changes={
            [helper]={old_version="0.1.0",new_version="0.1.1"}}})
          assert(not state.q114_handoff and not native.needs_research_events() and not env.game.tick_paused
            and source.level==3 and source.enabled and math.abs(player.recipes["science-item"].productivity_bonus-.2)<1e-9)
          assert(messages[#messages]=="[MIR BobTech preparation] Current-contract handoff verified.")
        """, (ROOT / "source/research/worker_storage_checkpoint.lua").as_posix(),
            (ROOT / "source/runtime/prepared_recipe_checkpoint.lua").as_posix(),
            (ROOT / "source/runtime/native_credits.lua").as_posix())

    def test_q114_private_capture_observes_old_terms_and_all_owed_frames(self):
        lua = LuaRuntime(unpack_returned_tuples=True)
        lua.execute("package.path = ... .. '/?.lua;' .. package.path", (ROOT / "source").as_posix())
        lua.execute(r"""
          local checkpoint_path, contracts_path, control_path, recipe_checkpoint_path, native_credits_path = ...
          local mir, helper = "more-infinite-research", "mir-worker-storage-preparation"
          local id = "recipe-prod-research_science_pack_productivity-1"
          local original = {base="2.1.25", ["elevated-rails"]="2.1.25", quality="2.1.25",
            recycler="2.1.25", ["space-age"]="2.1.25", [mir]="5.0.21045", bobtech="2.1.0"}
          local active = {[helper]="0.1.0"}
          for name, version in pairs(original) do active[name] = version end
          local packs = {"automation-science-pack","logistic-science-pack","chemical-science-pack",
            "production-science-pack","military-science-pack","utility-science-pack","space-science-pack",
            "agricultural-science-pack","metallurgic-science-pack","electromagnetic-science-pack",
            "cryogenic-science-pack","promethium-science-pack"}
          local ingredients, effects = {}, {}
          for _, name in ipairs(packs) do
            ingredients[#ingredients+1] = {name=name, amount=1}
            effects[#effects+1] = {type="change-recipe-productivity",recipe=name,change=.1}
          end
          effects[#effects+1] = {type="change-recipe-productivity",recipe="bob-advanced-logistic-science-pack",change=.1}
          local prototype = {level=1, max_level=4294967295, hidden=false,
            research_unit_energy=7200, research_unit_count_formula="8000*2^(L-1)",
            ignore_tech_cost_multiplier=false, research_unit_ingredients=ingredients, effects=effects}
          local function force(index)
            local research = {name=id,level=index==3 and 1 or 2,researched=false,enabled=true,
              visible_when_disabled=false,saved_progress=index==2 and .27 or index==4 and .33 or 0,
              research_unit_count=index==3 and 8000 or 16000,research_unit_energy=7200,
              research_unit_ingredients=ingredients,research_unit_count_formula=prototype.research_unit_count_formula,
              prototype=prototype}
            local foreign = {name="foreign-research-7",level=7,saved_progress=index==1 and .125 or 0,
              research_unit_count=500,research_unit_energy=3600,research_unit_ingredients={{name=packs[1],amount=1}}}
            local queue = index==1 and {research,foreign,research} or index==2 and {foreign,research,research} or {}
            local recipes={}
            for _, effect in ipairs(effects) do recipes[effect.recipe]={productivity_bonus=index==3 and 0 or .1+index/10} end
            return {index=index,name="force"..index,technologies={[id]=research,[foreign.name]=foreign},recipes=recipes,
              research_queue=queue,current_research=queue[1],research_progress=index==1 and .42 or index==2 and .125 or 0}
          end
          local forces = {force(1),force(2),force(3),force(4)}
          local callback, inspect, config_changed, exported
          local creator=mir
          local env=setmetatable({game={tick=100,tick_paused=false,forces=forces,
            difficulty_settings={technology_price_multiplier=1}},storage={},log=function()end,
            prototypes={technology={[id]=prototype},get_history=function()return {created=creator}end},
            script={active_mods=active,on_configuration_changed=function(fn)config_changed=fn end},
            helpers={table_to_json=function(rows)return rows end,
              write_file=function(name,rows,append)assert(name=="mir-prepared-recipe-work.json" and not append);exported=rows end},
            commands={add_command=function(name,help,fn)assert(name=="mir-prepare-legacy-worker");callback=fn end},
            remote={add_interface=function(name,entries)assert(name==helper);inspect=entries.checkpoint end}}, {__index=_G})
          local checkpoint=assert(loadfile(checkpoint_path,"t",env))()
          local contracts=assert(loadfile(contracts_path,"t",env))()
          local runtime_started=false
          env.require=function(name)
            assert(not runtime_started,"Factorio require is restricted to control-stage loading")
            if name=="profile" then return original end
            if name=="research.worker_storage_checkpoint" then return checkpoint end
            if name=="research.native_credit_contracts" then return contracts end
            if name=="research.native_research_queue" or name=="compatibility.bob_core_selection"
                or name=="runtime.migration_outcome" then return require(name) end
            error(name)
          end
          for _, conflict in ipairs{{"angelssmelting"}, {"Krastorio2"}, {"space-exploration"},
              {"Krastorio2-spaced-out"}, {"pycoalprocessing"},
              {"boblibrary","bobores","bobplates","bobelectronics"}} do
            for _, name in ipairs(conflict) do original[name], active[name] = "1.0.0", "1.0.0" end
            callback=nil
            assert(loadfile(control_path,"t",env))()
            assert(not callback and not inspect() and not env.game.tick_paused and not exported)
            for _, name in ipairs(conflict) do original[name], active[name] = nil, nil end
          end
          assert(loadfile(control_path,"t",env))()
          runtime_started=true
          active.foreign="1.0.0";callback{parameter="prepare"}
          assert(not inspect() and not env.game.tick_paused and not exported);active.foreign=nil
          ingredients[12].name="bob-advanced-logistic-science-pack";callback{parameter="prepare"}
          assert(not inspect() and not env.game.tick_paused and not exported);ingredients[12].name=packs[12]
          creator="foreign";callback{parameter="prepare"}
          assert(not inspect() and not env.game.tick_paused and not exported);creator=mir
          local foreign=forces[1].technologies["foreign-research-7"]
          foreign.level=nil;callback{parameter="prepare"}
          assert(not inspect() and not env.game.tick_paused and not exported);foreign.level=7
          forces[1].research_queue[2]={name=foreign.name,level=8,saved_progress=.125,
            research_unit_count=500,research_unit_energy=3600,research_unit_ingredients=foreign.research_unit_ingredients}
          callback{parameter="prepare"}
          assert(not inspect() and not env.game.tick_paused and not exported)
          forces[1].research_queue[2]=foreign
          callback{parameter="prepare"}
          local saved=assert(inspect())
          assert(env.game.tick_paused and saved.purpose=="q114-science-terms" and saved.source_mods==original)
          assert(saved.mir==original[mir] and saved.q114.id==id and saved.q114.terms.science[packs[12]]==1)
          assert(saved.q114.completed[1]==1 and saved.q114.completed[2]==1 and saved.q114.completed[3]==0
            and saved.q114.completed[4]==1 and saved.q114.detached[4].progress==.33)
          assert(#exported==3 and exported[1].force==1 and exported[2].force==2 and exported[3].force==4)
          for _, quote in ipairs(exported) do
            assert(quote.id==id and quote.level==2 and quote.terms[1]==16000
              and quote.terms[2]==7200 and #quote.terms==26)
            assert(quote.force==4 and quote.count==nil and quote.formula==nil
              or quote.force~=4 and quote.count==2 and quote.formula=="8000*2^(L-1)")
          end
          local a,b=saved.forces[1],saved.forces[2]
          assert(a.queue[1]==id and a.queue[2]==foreign.name and a.queue[3]==id and a.levels[foreign.name]==7)
          assert(a.current_progress==.42 and a.queued_saved[foreign.name]==.125 and a.paid[id].terms[1]==16000)
          assert(b.queue[1]==foreign.name and b.queue[2]==id and b.queue[3]==id and b.current_progress==.125)
          assert(b.queued_saved[id]==.27 and b.q114.saved_progress==.27 and math.abs(b.q114.bonuses[packs[1]]-.3)<1e-12)
          assert(forces[1].research_progress==.42 and forces[2].technologies[id].saved_progress==.27)
          runtime_started=false
          -- Feed the actual captured snapshot and quotes to the old-phase
          -- runtime reader, before any prepared queue or credit application.
          active[mir]="5.0.21046"
          env.remote.interfaces={[helper]={checkpoint=true}}
          env.remote.call=function(name,operation)assert(name==helper and operation=="checkpoint");return inspect()end
          local marker={q114_phase="old",quotes=exported}
          env.prototypes.mod_data={["mir-prepared-recipe-work"]={data=marker}}
          for _, quote in ipairs(exported) do
            local holder=contracts.prepared_work_id(id,quote.force,quote.count and quote.level)
            forces[quote.force].technologies[holder]={name=holder,level=quote.count and 2 or 1,enabled=false,researched=false,saved_progress=0,
              research_unit_count=16000,research_unit_energy=7200,research_unit_ingredients=ingredients,
              research_unit_count_formula=quote.formula,
              prototype={level=quote.count and 2 or 1,max_level=quote.count and 3 or 1,
                ignore_tech_cost_multiplier=not quote.count,effects={}}}
          end
          local reader=assert(loadfile(recipe_checkpoint_path,"t",env))()
          runtime_started=true
          local event={mod_startup_settings_changed=false,mod_changes={[mir]={old_version=original[mir],new_version=active[mir]}}}
          local target={id="f210",distribution_version=active[mir]}
          local function plan() return reader.preflight_q114_old(event,target,function(reason)error(reason,0)end) end
          local function unchanged()
            assert(forces[1].research_progress==.42 and forces[2].technologies[id].saved_progress==.27
              and forces[4].technologies[id].saved_progress==.33)
            assert(forces[1].technologies[id].enabled and forces[2].technologies[id].enabled)
            for _,quote in ipairs(exported) do assert(not forces[quote.force].technologies[contracts.prepared_work_id(id,quote.force,quote.count and 2)].enabled)end
          end
          local result=plan()
          assert(result.source==saved and result.transfers[1][id].active==.42
            and result.transfers[2][id].parked==.27 and result.transfers[1][id].queued==2
            and result.transfers[2][id].series.last==3 and not result.transfers[3]
            and result.transfers[4][id].parked==.33 and result.transfers[4][id].queued==0 and not result.transfers[4][id].series)
          unchanged()
          local function opponent(set,undo,diagnostic)
            set();local ok,message=pcall(plan);undo()
            assert(not ok and tostring(message):find(diagnostic,1,true),tostring(message));unchanged()
          end
          opponent(function()event.mod_startup_settings_changed=true end,function()event.mod_startup_settings_changed=false end,"startup selection changed")
          opponent(function()active.foreign="1"end,function()active.foreign=nil end,"startup selection changed")
          opponent(function()env.game.tick=102 end,function()env.game.tick=100 end,"preparation expired")
          opponent(function()foreign.level=8 end,function()foreign.level=7 end,"queue or progress changed")
          local head=forces[2].current_research
          opponent(function()forces[2].current_research={name=head.name,level=8}end,function()forces[2].current_research=head end,"queue or progress changed")
          opponent(function()forces[2].technologies[id].saved_progress=.37 end,function()forces[2].technologies[id].saved_progress=.27 end,"queue or progress changed")
          local recipe=forces[2].recipes[packs[1]];local bonus=recipe.productivity_bonus
          opponent(function()recipe.productivity_bonus=0 end,function()recipe.productivity_bonus=bonus end,"earned bonuses changed")
          local holder=forces[1].technologies[contracts.prepared_work_id(id,1,2)]
          opponent(function()holder.prototype.max_level=4294967295 end,function()holder.prototype.max_level=3 end,"sequence differs")
          local single=forces[4].technologies[contracts.prepared_work_id(id,4)]
          opponent(function()single.prototype.max_level=2 end,function()single.prototype.max_level=1 end,"single-level holder is not finite")
          opponent(function()marker.quotes={exported[1]}end,function()marker.quotes=exported end,"does not cover")
          marker.q114_phase="current"; assert(plan()==nil);marker.q114_phase="old"
          runtime_started=false
          active[mir]=original[mir]
          callback{parameter="cancel"};assert(not inspect() and not env.game.tick_paused)
          config_changed{mod_startup_settings_changed=true,mod_changes={}}
          callback{parameter="prepare"};assert(not inspect() and not env.game.tick_paused)
          active[mir]="5.0.21046";callback=nil
          assert(loadfile(control_path,"t",env))()
          assert(callback==nil)
          -- Load the captured helper state on the successor and use the actual
          -- native credit entry point and shared queue mover. The force double
          -- supplies the native queue setter's names-to-technology behavior.
          env.storage[checkpoint.key]=saved;env.game.tick_paused=true
          local prior_require=env.require
          env.require=function(name)
            assert(not runtime_started,"Factorio require is restricted to control-stage loading")
            if name=="runtime.prepared_recipe_checkpoint" then return reader end
            if name=="platform.target" then return target end
            if name=="runtime.catalogue" then return {
              native_credit_groups=function()return {}end,native_credit_scalars=function()return {}end}end
            if name=="research.native_credit_definitions" or name=="runtime.native_credit_vectors"
                or name=="runtime.native_credit_work" or name=="platform.effect_value" then return require(name)end
            return prior_require(name)
          end
          for _,f in ipairs(forces) do
            local queue=f.research_queue;f.research_queue=nil
            for _,technology in pairs(f.technologies)do technology.force=f end
            setmetatable(f,{__index=function(_,key)if key=="research_queue" then return queue end end,
              __newindex=function(self,key,value)
                if key=="research_queue" then
                  queue={};for index,name in ipairs(value)do queue[index]=assert(self.technologies[name])end
                  self.current_research=queue[1];self.research_progress=0
                else rawset(self,key,value)end
              end})
          end
          local native_credits=assert(loadfile(native_credits_path,"t",env))()
          runtime_started=true
          local admitted=native_credits.preflight_family_transition(event)
          forces[4].technologies[id].saved_progress=.34
          local ok,message=pcall(native_credits.on_configuration_changed,event,admitted)
          assert(not ok and tostring(message):find("detached progress changed",1,true),tostring(message))
          assert(not env.storage.mir_native_credits)
          forces[4].technologies[id].saved_progress=.33;unchanged()
          admitted=native_credits.preflight_family_transition(event)
          native_credits.on_configuration_changed(event,admitted)
          local state=assert(env.storage.mir_native_credits)
          assert(state.q114_handoff.source==saved and native_credits.needs_research_events())
          assert(not state.prepared[3] and forces[3].technologies[id].enabled)
          for _,quote in ipairs(exported)do
            local f=forces[quote.force];local h=f.technologies[contracts.prepared_work_id(id,quote.force,quote.count and 2)]
            local held=assert(state.prepared[quote.force][id])
            assert(held.mode=="q114-old-price" and held.level==2 and held.terms[1]==16000
              and held.native_effects[packs[1]]==.1 and h.enabled and not f.technologies[id].enabled
              and f.technologies[id].level==2 and f.technologies[id].saved_progress==0)
          end
          local first=forces[1].technologies[contracts.prepared_work_id(id,1,2)]
          local second=forces[2].technologies[contracts.prepared_work_id(id,2,2)]
          assert(forces[1].research_queue[1]==first and forces[1].research_queue[2]==foreign
            and forces[1].research_queue[3]==first and forces[1].research_progress==.42 and foreign.saved_progress==.125)
          assert(forces[2].research_queue[1].name==foreign.name and forces[2].research_queue[2]==second
            and forces[2].research_queue[3]==second and second.saved_progress==.27 and forces[2].research_progress==.125)
          assert(#forces[4].research_queue==0 and single.saved_progress==.33)
          native_credits.on_load();assert(native_credits.needs_research_events())
          ok,message=pcall(native_credits.on_research_finished,{research=first,by_script=false})
          assert(not ok and tostring(message):find("current-contract phase",1,true) and forces[1].technologies[id].level==2)
          ok,message=pcall(native_credits.on_research_finished,{research=foreign,by_script=false})
          assert(not ok and tostring(message):find("current-contract phase",1,true))
          local held=state.prepared[1][id]
          ok,message=pcall(native_credits.on_research_cancelled,{force=forces[1],research={[first.name]=1}})
          assert(not ok and tostring(message):find("current-contract phase",1,true)
            and state.prepared[1][id]==held and forces[1].research_queue[3]==first and forces[1].research_progress==.42)
          ok,message=pcall(native_credits.preflight_family_transition,{})
          assert(not ok and tostring(message):find("current-contract phase",1,true) and state.q114_handoff)
          -- A separately versioned helper changes only the public science
          -- declaration. Reload the runtime with the persisted old handoff.
          marker.q114_phase="current";active[helper]="0.1.1"
          local current_event={mod_startup_settings_changed=false,mod_changes={
            [helper]={old_version="0.1.0",new_version="0.1.1"}}}
          runtime_started=false
          reader=assert(loadfile(recipe_checkpoint_path,"t",env))()
          native_credits=assert(loadfile(native_credits_path,"t",env))()
          runtime_started=true;native_credits.on_load()
          local function current_plan()return native_credits.preflight_family_transition(current_event)end
          local function remains_frozen()
            assert(state.q114_handoff and env.game.tick_paused and state.prepared[1][id]==held)
            assert(forces[1].research_queue[1]==first and forces[1].research_queue[3]==first and forces[1].research_progress==.42)
            assert(forces[2].research_queue[2]==second and second.saved_progress==.27 and single.saved_progress==.33)
          end
          local function current_opponent(set,undo,diagnostic)
            set();local passed,reason=pcall(current_plan);undo()
            assert(not passed and tostring(reason):find(diagnostic,1,true),tostring(reason));remains_frozen()
          end
          ok,message=pcall(current_plan)
          assert(not ok and tostring(message):find("missing the advanced pack",1,true));remains_frozen()
          local current_ingredients={}
          for _,ingredient in ipairs(ingredients)do current_ingredients[#current_ingredients+1]=ingredient end
          current_ingredients[#current_ingredients+1]={name="bob-advanced-logistic-science-pack",amount=1}
          prototype.research_unit_ingredients=current_ingredients
          for _,f in ipairs(forces)do f.technologies[id].research_unit_ingredients=current_ingredients end
          current_opponent(function()current_event.mod_changes[helper].old_version="0.0.9"end,
            function()current_event.mod_changes[helper].old_version="0.1.0"end,"does not match the frozen")
          current_opponent(function()env.game.tick=102 end,function()env.game.tick=100 end,"does not match the frozen")
          current_opponent(function()foreign.level=8 end,function()foreign.level=7 end,"queue or progress changed")
          current_opponent(function()exported[1].count=3 end,function()exported[1].count=2 end,"phase quote changed")
          current_opponent(function()held.level=3 end,function()held.level=2 end,"held work differs")
          local current_admission=current_plan()
          local prior_bonus=recipe.productivity_bonus;recipe.productivity_bonus=0
          ok,message=pcall(native_credits.on_configuration_changed,current_event,current_admission)
          assert(not ok and tostring(message):find("earned bonuses changed",1,true));recipe.productivity_bonus=prior_bonus
          remains_frozen()
          native_credits.on_configuration_changed(current_event,current_plan())
          assert(not state.q114_handoff and not env.game.tick_paused and native_credits.needs_research_events())
          assert(state.prepared[1][id]==held and first.research_unit_ingredients==ingredients and #ingredients==12
            and #forces[1].technologies[id].research_unit_ingredients==13)
          assert(forces[1].research_queue[1]==first and forces[1].research_queue[3]==first and forces[1].research_progress==.42
            and foreign.level==7 and foreign.saved_progress==.125 and second.saved_progress==.27 and single.saved_progress==.33)
          native_credits.on_configuration_changed({mod_changes={}})
          assert(state.prepared[1][id]==held and not state.q114_handoff)
          forces[1].technologies[first.name]=nil
          ok,message=pcall(native_credits.preflight_family_transition,{mod_changes={}})
          assert(not ok and tostring(message):find("Keep the preparation mod installed",1,true),tostring(message))
          forces[1].technologies[first.name]=first
          -- The independent native double applies the authored .1 recipe
          -- effects when an infinite public level is advanced by the engine.
          local fault=false
          local function native_public(f)
            local main=f.technologies[id];local level=main.level;main.level=nil
            setmetatable(main,{__index=function(_,key)if key=="level" then return level end end,
              __newindex=function(self,key,value)
                if key=="level" then
                  local delta=value-level;level=value
                  self.research_unit_count=8000*2^(level-1)
                  for _,effect in ipairs(effects)do
                    local r=f.recipes[effect.recipe];r.productivity_bonus=r.productivity_bonus+delta*.1
                  end
                  if fault then foreign.level=8 end
                else rawset(self,key,value)end
              end})
            return main
          end
          local main1,main2,main4=native_public(forces[1]),native_public(forces[2]),native_public(forces[4])
          local function award_amount(f,initial,amount)
            for _,effect in ipairs(effects)do
              assert(math.abs(f.recipes[effect.recipe].productivity_bonus-initial[effect.recipe]-amount)<1e-9)
            end
          end
          local function native_complete(f,h,continuing,next_queue,progress)
            if continuing then h.level=h.level+1;h.research_unit_count=h.research_unit_count*2 else h.researched=true end
            h.saved_progress=0;f.research_queue=next_queue;f.research_progress=progress or 0
          end
          ok,message=pcall(native_credits.on_research_finished,{research=first,by_script=true})
          assert(not ok and tostring(message):find("must finish through native research",1,true) and main1.level==2)
          native_complete(forces[1],first,true,{foreign.name,first.name},.125);foreign.saved_progress=0
          fault=true;ok,message=pcall(native_credits.on_research_finished,{research=first,by_script=false})
          assert(not ok and tostring(message):find("native current research changed",1,true)
            and state.prepared[1][id].level==2 and main1.level==3)
          -- A post-write mismatch requires reloading the protected input. The
          -- host double restores that original frame to exercise the successor.
          fault=false;main1.level=2;foreign.level=7;main1.enabled=false
          local _,restored=native_credits.on_research_finished{research=first,by_script=false}
          assert(restored==nil and main1.level==3 and not main1.enabled and first.enabled
            and state.prepared[1][id].level==3 and forces[1].research_queue[1]==foreign
            and forces[1].research_queue[2]==first and forces[1].research_progress==.125)
          award_amount(forces[1],a.q114.bonuses,.1)
          native_complete(forces[1],first,false,{})
          _,restored=native_credits.on_research_finished{research=first,by_script=false}
          assert(restored==main1 and main1.level==4 and main1.enabled and not first.enabled and not state.prepared[1])
          award_amount(forces[1],a.q114.bonuses,.2)
          assert(not native_credits.on_research_finished{research=first,by_script=false} and main1.level==4)
          -- Native cancellation retains a parked partial. After ordinary
          -- payment, abandoning the remaining zero-progress entry gives no
          -- second effect and reopens the thirteen-pack public level.
          local foreign2=forces[2].technologies[foreign.name]
          forces[2].research_queue={foreign2.name};forces[2].research_progress=.125
          assert(not native_credits.on_research_cancelled{force=forces[2],research={[second.name]=2}})
          assert(state.prepared[2][id] and second.saved_progress==.27 and not main2.enabled)
          forces[2].research_queue={second.name};forces[2].research_progress=.27
          native_complete(forces[2],second,true,{})
          native_credits.on_research_finished{research=second,by_script=false}
          assert(main2.level==3 and not main2.enabled and state.prepared[2][id].level==3)
          forces[2].research_queue={second.name};forces[2].research_queue={}
          _,restored=native_credits.on_research_cancelled{force=forces[2],research={[second.name]=1}}
          assert(restored==main2 and main2.level==3 and main2.enabled and not second.enabled and not state.prepared[2])
          award_amount(forces[2],b.q114.bonuses,.1)
          forces[4].research_queue={single.name};forces[4].research_progress=.33
          native_complete(forces[4],single,false,{})
          _,restored=native_credits.on_research_finished{research=single,by_script=false}
          assert(restored==main4 and main4.level==3 and main4.enabled and not single.enabled and not state.prepared[4])
          award_amount(forces[4],saved.forces[4].q114.bonuses,.1)
          assert(not next(state.prepared) and not native_credits.needs_research_events())
          -- The helper is now removable; ordinary current terms and earned
          -- effects survive the subsequent configuration and cold binding.
          for _,quote in ipairs(exported)do
            forces[quote.force].technologies[contracts.prepared_work_id(id,quote.force,quote.count and 2)]=nil
          end
          env.prototypes.mod_data={};active[helper]=nil
          runtime_started=false;reader=assert(loadfile(recipe_checkpoint_path,"t",env))()
          native_credits=assert(loadfile(native_credits_path,"t",env))();runtime_started=true
          native_credits.on_load()
          native_credits.on_configuration_changed({mod_startup_settings_changed=false,mod_changes={[helper]={old_version="0.1.1"}}})
          assert(not native_credits.needs_research_events() and main1.level==4 and main2.level==3 and main4.level==3)
          award_amount(forces[1],a.q114.bonuses,.2)
          award_amount(forces[2],b.q114.bonuses,.1)
          award_amount(forces[4],saved.forces[4].q114.bonuses,.1)
        """, (ROOT / "source/research/worker_storage_checkpoint.lua").as_posix(),
            (ROOT / "source/research/native_credit_contracts.lua").as_posix(),
            (ROOT / "tools/worker_storage_preparation.lua").as_posix(),
            (ROOT / "source/runtime/prepared_recipe_checkpoint.lua").as_posix(),
            (ROOT / "source/runtime/native_credits.lua").as_posix())

    def test_configured_time_cost_and_effect_preserve_the_native_science_choice(self):
        for case in ("q005", "q113", "q114"):
            with self.subTest(case=case):
                lua, error = self.stage(case, startup={"mir-cost-base-research-speed": 500,
                    "mir-research-time-research-speed": 45, "mir-effect-per-level-research-speed": 25})
                self.assertIsNone(error)
                actual = from_lua(lua, lua.globals().emitted)["research-speed-7"]
                expected = self.context["cases"][case]["expected"]["research-speed-7"]
                self.assertEqual(expected["unit"]["ingredients"], actual["unit"]["ingredients"])
                self.assertEqual(expected["prerequisites"], actual["prerequisites"])
                self.assertEqual(45, actual["unit"]["time"])
                # The historical configured base is level one's cost:
                # 500 * 1.5^6 = 5695.3125 when the native tail starts at seven.
                self.assertEqual("5695.3125*1.5^(L-7)", actual["unit"]["count_formula"])
                self.assertEqual([{"type": "laboratory-speed", "modifier": .25}], actual["effects"])

    def test_named_science_drift_refuses_before_any_technology_publication(self):
        for case, kind, name in (("q005", "recipe", "bob-alien-science-pack-blue"),
                                 ("q005", "lab", "bob-lab-alien"),
                                 ("q113", "recipe", "bob-advanced-logistic-science-pack"),
                                 ("q114", "technology", "bob-advanced-logistic-science-pack")):
            with self.subTest(case=case, kind=kind, name=name):
                raw = deepcopy(self.context["cases"][case]["raw"])
                raw[kind].pop(name)
                lua, error = self.stage(case, raw=raw)
                self.assertIsNotNone(error)
                self.assertIn("progression", error)
                self.assertEqual(0, lua.globals().technology_writes)

    def test_repeated_profile_bindings_do_not_expose_shared_core_tables(self):
        for case in ("q005", "q113", "q114"):
            with self.subTest(case=case):
                lua, error = self.stage(case)
                self.assertIsNone(error)
                self.assertTrue(lua.execute('''
                  local adapter = require("compatibility.modern_catalogue.bob_tech_progression")
                  local first = adapter.continuation_overrides(mods, data.raw)
                  local expected = first.research_speed.science
                  first.research_speed.science = "corrupted"
                  local second = adapter.continuation_overrides(mods, data.raw)
                  return first ~= second and first.research_speed ~= second.research_speed
                    and second.research_speed.science == expected
                '''))

    def test_unusable_or_conflicting_alien_output_probability_refuses_before_publication(self):
        for fields in ({"probability": 0}, {"independent_probability": 0},
                       {"probability": 1, "independent_probability": 1},
                       {"probability": float("nan")}, {"independent_probability": float("inf")},
                       {"shared_probability": {"min": 0, "max": 0}},
                       {"shared_probability": {"min": 0, "max": 2}}):
            with self.subTest(fields=fields):
                raw = deepcopy(self.context["cases"]["q005"]["raw"])
                product = raw["recipe"]["bob-alien-science-pack-blue"]["results"][0]
                for name in ("probability", "independent_probability", "shared_probability"):
                    product.pop(name, None)
                product.update(fields)
                lua, error = self.stage("q005", raw=raw)
                self.assertIsNotNone(error)
                self.assertIn("named alien science output changed: bob-alien-science-pack-blue", error)
                self.assertEqual(0, lua.globals().technology_writes)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lua-runtime-dir", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.lua_runtime_dir.resolve(strict=True)))
    from lupa.lua52 import LuaRuntime
    pipeline.LuaRuntime = LuaRuntime
    result = unittest.TextTestRunner(verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(BobTechProgressionF210PipelineTests))
    raise SystemExit(not result.wasSuccessful())
