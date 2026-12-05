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

    def q114_prepared(self, phase, quotes=None, *, case="q114", helper="0.1.0", startup=None):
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
        mods["mir-worker-storage-preparation"] = helper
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
        self.assertIsNone(error)
        rows = from_lua(lua, lua.globals().emitted)
        self.assertNotIn(repeated, rows)
        self.assertEqual([[name, 1] for name in old + [advanced]], rows[public]["unit"]["ingredients"])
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
        for opponent in ("advanced", "duplicate", "amount", "count", "formula", "energy", "force", "phase", "empty", "foreign", "single", "overflow", "sparse"):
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
                elif opponent == "empty": quotes = []
                elif opponent == "foreign": changed["id"] = "foreign-research-1"
                elif opponent == "single": changed.pop("count")
                elif opponent == "overflow": changed["terms"][0] = 2**32
                elif opponent == "sparse": quotes = {1: changed, 3: deepcopy(changed)}
                lua, error = self.q114_prepared(phase, quotes)
                self.assertIsNotNone(error)
                self.assertEqual(0, lua.globals().technology_writes)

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
