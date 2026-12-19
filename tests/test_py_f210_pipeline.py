"""Independent F210 Py HighTech data-final pipeline control.

The two raw contexts are upstream-only. Published MIR4 rows remain in the
separate captured-facts fixture, so this control never manufactures expected
behaviour from a current candidate data stage.
"""

import argparse
from copy import deepcopy
import gzip
import hashlib
import json
import math
from pathlib import Path
import sys
import unittest

from catalogue_presentation import expected_base_presentation_rows
from lua_table_values import to_lua as _lua_value


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / "source"
CONTEXT_PATH = ROOT / "tests/fixtures/py-f210-upstream-context.json.gz"
FACTS_PATH = ROOT / "tests/fixtures/py-f210-captured-facts.json.gz"
MAX_CONTEXT_BYTES = 2 * 1024 * 1024
F210_SHA256 = "FE4A1DA30F322A0D0B8AEB3DF7276332222BAAA143E2352569B723E84B2B9060"
CONTINUATION_IDS = {
    "braking-force-8",
    "inserter-capacity-bonus-8",
    "laser-shooting-speed-8",
    "research-speed-7",
    "weapon-shooting-speed-7",
    "worker-robots-storage-4",
}
DISABLED_BATTERY = "recipe-prod-research_batteries-1"


def _plain(value):
    if not hasattr(value, "items"):
        return value
    items = dict(value.items())
    if items and set(items) == set(range(1, len(items) + 1)):
        return [_plain(items[index]) for index in range(1, len(items) + 1)]
    return {key: _plain(nested) for key, nested in items.items()}


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


class PyF210PipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if CONTEXT_PATH.stat().st_size > MAX_CONTEXT_BYTES:
            raise AssertionError("Py F210 upstream context exceeds its 2 MiB compressed ceiling")
        with gzip.open(CONTEXT_PATH, "rt", encoding="utf-8") as stream:
            cls.context = json.load(stream)
        with gzip.open(FACTS_PATH, "rt", encoding="utf-8") as stream:
            cls.facts = json.load(stream)
        if cls.context.get("schema") != "MIR5PyF210UpstreamPipelineContextV1":
            raise AssertionError("Py F210 upstream context schema changed")
        if cls.facts.get("schema") != "MIR5PyF210CapturedFactsV1":
            raise AssertionError("Py F210 captured facts schema changed")

    @staticmethod
    def _capture_key(case):
        return {
            "q001": "q001_py_hightech_base",
            "q003": "q003_py_hightech_productivity_base",
        }[case]

    def stage(self, case, startup=None, mutate=None):
        context = self.context["cases"][case]
        lua = LuaRuntime(unpack_returned_tuples=True)
        lua.globals().player_root = SOURCE_ROOT.as_posix()
        raw = deepcopy(context["raw"])
        for name, technology in raw["technology"].items():
            technology.setdefault("type", "technology")
            technology.setdefault("name", name)
        for name, recipe in raw["recipe"].items():
            recipe.setdefault("type", "recipe")
            recipe.setdefault("name", name)
        if mutate is not None:
            mutate(raw)
        lua.globals().captured_raw = _lua_value(lua, raw)
        lua.globals().active_mods = _lua_value(lua, deepcopy(context["selection"]))
        lua.globals().startup_values = _lua_value(lua, startup or {})
        lua.execute(r'''
          package.path = player_root .. "/?.lua;" .. player_root .. "/?/init.lua"
          package.cpath = ""
          mods, script, helpers, log = active_mods, nil, {}, function() end
          settings = {startup = startup_values}
          emitted, publications = {}, 0
          data = {raw = captured_raw}
          function data:extend(rows)
            publications = publications + 1
            for _, row in ipairs(rows) do
              self.raw[row.type] = self.raw[row.type] or {}
              assert(self.raw[row.type][row.name] == nil, "duplicate " .. row.type .. ":" .. row.name)
              self.raw[row.type][row.name] = row
              emitted[row.type] = emitted[row.type] or {}
              emitted[row.type][row.name] = row
            end
          end
          local target = require("platform.target")
          target.id, target.factorio_version, target.minimum_base = "f210", "2.1", "2.1.23"
          target.distribution_version, target.cargo_research = "5.0.21000", true
          target.recipe_probability, target.receiver_limits, target.productivity_ignores_stats = "independent_probability", true, true
          assert(loadfile(player_root .. "/data.lua"))()
          emitted, publications = {}, 0
          assert(loadfile(player_root .. "/data-final-fixes.lua"))()
        ''')
        return lua

    def _expected_capture(self, case):
        return self.facts["captures"][self._capture_key(case)]

    def _technology_rows(self, lua):
        return _plain(lua.globals().emitted).get("technology", {})

    def test_context_is_bounded_upstream_only_and_preserves_observation_scope(self):
        self.assertLessEqual(CONTEXT_PATH.stat().st_size, MAX_CONTEXT_BYTES)
        self.assertEqual(self.context["facts_fixture"]["path"], "tests/fixtures/py-f210-captured-facts.json.gz")
        self.assertEqual(self.context["facts_fixture"]["expected_published_productivity_rows_per_case"], 49)
        self.assertEqual(self.context["facts_fixture"]["expected_published_continuations_per_case"], 6)
        self.assertIn("upstream", self.context["projection_rules"]["source"])
        self.assertIn("no published or candidate prototype dump", self.context["projection_rules"]["source"])
        for case in ("q001", "q003"):
            context = self.context["cases"][case]
            expected = self._expected_capture(case)
            capture = context["capture"]
            self.assertEqual("MIR5PrototypeCaptureV1", capture["kind"])
            self.assertEqual("completed-data-stage-observation-only", capture["status"])
            self.assertFalse(capture["native_qualification"])
            self.assertEqual(F210_SHA256, capture["engine"]["sha256"])
            self.assertEqual(expected["arms"]["upstream"]["result_sha256"], capture["result_sha256"])
            self.assertEqual(expected["data_raw"]["upstream"]["sha256"], context["source_data_raw_dump_sha256"])
            self.assertEqual(expected["data_raw"]["upstream"]["bytes"], context["source_data_raw_dump_bytes"])
            self.assertIn("pyhightech", context["selection"])
            self.assertIn("pycoalprocessing", context["selection"])
            self.assertIn("pyalienlife", context["selection"])
            self.assertEqual("py_productivity" in context["selection"], case == "q003")
            self.assertTrue(context["raw"]["recipe"])
            self.assertTrue(context["raw"]["technology"])
            self.assertTrue(context["raw"]["lab"])
            self.assertNotIn("candidate", context["raw"])
            self.assertNotIn("published", context["raw"])
            for arm in ("published", "candidate"):
                self.assertEqual(expected["arms"][arm], self.context["nonqualification_scope"][case][arm])

    def assert_full_pipeline(self, case):
        rows = self._technology_rows(self.stage(case))
        expected = self._expected_capture(case)
        published = expected_base_presentation_rows(expected["published_rows"])
        continuations = expected["published_continuations"]
        actual_productivity = {
            name: row for name, row in rows.items()
            if name.startswith("recipe-prod-research_") and name != DISABLED_BATTERY
        }
        self.assertEqual(set(published), set(actual_productivity), case)
        self.assertEqual(published, actual_productivity, case)
        self.assertEqual(CONTINUATION_IDS, {row["name"] for row in continuations.values()})
        self.assertEqual(
            {row["name"]: row for row in continuations.values()},
            {name: rows[name] for name in CONTINUATION_IDS},
            case,
        )
        battery = rows[DISABLED_BATTERY]
        self.assertFalse(battery["enabled"])
        # An empty Factorio Lua table has no array shape when read through
        # Lupa. Assert its semantic emptiness instead of inventing a list
        # representation for this deliberately effect-free saved identity.
        self.assertFalse(battery["effects"])
        self.assertEqual(DISABLED_BATTERY, battery["name"])
        return rows

    def test_q001_full_data_final_matches_independent_published_rows_and_continuations(self):
        self.assert_full_pipeline("q001")

    def test_q003_productivity_addon_is_separately_selected_and_matches_its_independent_rows(self):
        q001_rows = self.assert_full_pipeline("q001")
        q003_rows = self.assert_full_pipeline("q003")
        q001_expected = self._expected_capture("q001")["published_rows"]
        q003_expected = self._expected_capture("q003")["published_rows"]
        changed = {name for name in q001_expected if q001_expected[name] != q003_expected[name]}
        self.assertEqual(
            {
                "recipe-prod-research_copper-1", "recipe-prod-research_copper_cable-1",
                "recipe-prod-research_engine-1", "recipe-prod-research_gears-1", "recipe-prod-research_iron-1",
                "recipe-prod-research_iron_sticks-1", "recipe-prod-research_sulfur-1",
            },
            changed,
        )
        for name in changed:
            self.assertNotEqual(q001_rows[name], q003_rows[name], name)

    def test_py_breeding_keeps_named_recipients_when_cultivation_adds_unrelated_products(self):
        def add_cultivation(raw):
            recipes = raw["recipe"]
            flora = {
                "ingredients": [{"type": "item", "name": "native-flora", "amount": 5}],
                "results": [{"type": "item", "name": "native-flora", "amount": 20}],
                "categories": ["cultivation"], "maximum_productivity": 1000000,
            }
            for name in ("flora-cultivation", "flora-cultivation-2", "flora-cultivation-3"):
                recipes[name] = deepcopy(flora)
            recipes["moss-cultivation"] = {
                "ingredients": [{"type": "item", "name": "stone", "amount": 24}],
                "results": [
                    {"type": "item", "name": "stone", "amount_min": 6, "amount_max": 12,
                     "independent_probability": 0.5},
                    {"type": "item", "name": "moss", "amount": 1, "independent_probability": 0.08},
                ],
                "categories": ["washer"], "maximum_productivity": 1000000,
            }
            recipes["sap-cultivation"] = {
                "ingredients": [{"type": "item", "name": "wood-seedling", "amount": 12}],
                "results": [
                    {"type": "item", "name": "saps", "amount_min": 0, "amount_max": 2,
                     "independent_probability": 0.1},
                    {"type": "item", "name": "log", "amount": 4},
                ],
                "allow_productivity": True, "categories": ["fwf"], "maximum_productivity": 1000000,
            }

        breeding = "recipe-prod-research_breeding-1"
        expected = self._expected_capture("q001")["published_rows"][breeding]
        lua = self.stage("q001", mutate=add_cultivation)
        self.assertEqual(34, len(expected["effects"]))
        self.assertEqual(expected["effects"], self._technology_rows(lua)[breeding]["effects"])
        self.assertEqual(1, lua.globals().publications)

        def lacks_named_recipient(raw):
            add_cultivation(raw)
            raw["recipe"].pop("xeno-rc-breeding")

        def denies_named_recipient(raw):
            add_cultivation(raw)
            raw["recipe"]["xeno-rc-breeding"]["allow_productivity"] = False

        for mutate in (lacks_named_recipient, denies_named_recipient):
            with self.subTest(mutate=mutate.__name__):
                with self.assertRaisesRegex(Exception, "MIR product targets changed required family research_breeding"):
                    self.stage("q001", mutate=mutate)

    def test_incompatible_family_is_reported_without_losing_the_rest_of_the_catalogue(self):
        def incompatible(raw):
            raw["technology"]["braking-force-7"]["effects"][0]["modifier"] = -0.15

        def split_labs(raw):
            raw["item"]["fixture-extra-science"] = {}
            raw["lab"]["fixture-second-lab"] = {"inputs": ["fixture-extra-science"]}
            raw["technology"]["braking-force-7"]["unit"]["ingredients"].append(["fixture-extra-science", 1])

        for mutate, reason in (
            (incompatible, "requires a single train-braking-force-bonus"),
            (split_labs, "no lab accepts this science vector"),
        ):
            with self.subTest(reason=reason):
                lua = self.stage("q001", mutate=mutate)
                rows = self._technology_rows(lua)
                self.assertEqual(CONTINUATION_IDS - {"braking-force-8"}, CONTINUATION_IDS.intersection(rows))
                self.assertIn("recipe-prod-research_breeding-1", rows)
                transport = lua.globals().data.raw["mod-data"]["more-infinite-research-native-adoptions"]["data"]
                self.assertIn(reason, transport["continuations"]["braking-force"])
                self.assertEqual(1, lua.globals().publications)

    def test_each_omitted_live_family_is_safe_for_downstream_publication(self):
        for successor in sorted(CONTINUATION_IDS):
            family, level = successor.rsplit("-", 1)
            predecessor = f"{family}-{int(level) - 1}"

            def has_only_an_unrelated_effect(raw):
                raw["technology"][predecessor]["effects"] = [{"type": "unlock-recipe", "recipe": "iron-plate"}]

            with self.subTest(family=family):
                lua = self.stage("q001", mutate=has_only_an_unrelated_effect)
                rows = self._technology_rows(lua)
                self.assertEqual(CONTINUATION_IDS - {successor}, CONTINUATION_IDS.intersection(rows))
                transport = lua.globals().data.raw["mod-data"]["more-infinite-research-native-adoptions"]["data"]
                self.assertIn(predecessor, transport["continuations"][family])
                self.assertEqual(1, lua.globals().publications)

    def test_unpayable_native_successor_is_local_and_a_payable_setting_keeps_it(self):
        def extended_inserter(raw):
            terminal = deepcopy(raw["technology"]["inserter-capacity-bonus-7"])
            terminal.update(name="inserter-capacity-bonus-8", level=8, max_level=15,
                            prerequisites=["inserter-capacity-bonus-7"])
            terminal["unit"].update(count=2500)
            raw["technology"][terminal["name"]] = terminal

        family = "inserter-capacity-bonus"
        successor = f"{family}-16"
        lua = self.stage("q001", mutate=extended_inserter)
        self.assertEqual(1, lua.globals().publications)
        rows = self._technology_rows(lua)
        self.assertEqual(CONTINUATION_IDS - {f"{family}-8"}, CONTINUATION_IDS.intersection(rows))
        self.assertNotIn(successor, rows)
        transport = lua.globals().data.raw["mod-data"]["more-infinite-research-native-adoptions"]["data"]
        self.assertIn(f"{successor}: first research price is not payable", transport["continuations"][family])
        native = lua.globals().data.raw.technology[f"{family}-8"]
        self.assertEqual((15, 2500), (native.max_level, native.unit.count))

        lua = self.stage("q001", startup={f"mir-cost-growth-{family}": {"value": 1}}, mutate=extended_inserter)
        self.assertEqual(1, lua.globals().publications)
        rows = self._technology_rows(lua)
        self.assertEqual("200", rows[successor]["unit"]["count_formula"])
        self.assertIn(f"{family}-8", rows[successor]["prerequisites"])

    def test_cache_costs_quantities_and_display_order_are_live_on_all_six_families(self):
        # Upstream PyBlock 3.3.1 cache blob 82eb78160266085cea1facbce88b740aa510b60d.
        # Overlay its six reported economics onto the independent Py capture.
        # Reversal and time independently demonstrate order and live duration.
        counts = {
            "braking-force-8": (3600, 3600), "inserter-capacity-bonus-8": (1600, 3600),
            "laser-shooting-speed-8": (3600, 3600), "research-speed-7": (1300, 3600),
            "weapon-shooting-speed-7": (750, 3600), "worker-robots-storage-4": (1300, 3600),
        }

        def live_terms(raw):
            for name, (previous, last) in counts.items():
                family, start = name.rsplit("-", 1)
                level = int(start)
                raw["technology"][f"{family}-{level-2}"]["unit"]["count"] = previous
                terminal = raw["technology"][f"{family}-{level-1}"]
                terminal["order"] = f"fixture-{family}"
                terminal["unit"]["count"] = last
                terminal["unit"]["time"] = 601
                for pack in terminal["unit"]["ingredients"]:
                    if pack[0] == "military-science-pack":
                        pack[1] = 30
                terminal["unit"]["ingredients"].reverse()

        inherited = {
            f"{prefix}{name.rsplit('-', 1)[0]}": {"value": 0}
            for name in counts
            for prefix in ("mir-cost-base-", "mir-cost-growth-", "mir-research-time-")
        }
        rows = self._technology_rows(self.stage("q001", startup=inherited, mutate=live_terms))
        old = {row["name"]: row for row in self._expected_capture("q001")["published_continuations"].values()}
        for name, (previous, last) in counts.items():
            family = name.rsplit("-", 1)[0]
            row = rows[name]
            with self.subTest(family=family):
                self.assertEqual(f"fixture-{family}", row["order"])
                self.assertEqual(601, row["unit"]["time"])
                self.assertTrue(math.isclose(float(row["unit"]["count_formula"].split("*")[0]),
                                             last * max(1, last / previous), rel_tol=1e-5))
                original_packs = dict(old[name]["unit"]["ingredients"])
                original_packs["military-science-pack"] = 30
                self.assertEqual(original_packs, dict(row["unit"]["ingredients"]))
                self.assertEqual(old[name]["effects"], row["effects"])
                self.assertEqual(set(old[name]["prerequisites"]), set(row["prerequisites"]))

        rows = self._technology_rows(self.stage("q001", startup={
            "mir-cost-base-inserter-capacity-bonus": {"value": 200},
            "mir-cost-growth-inserter-capacity-bonus": {"value": 3.333333333333},
            "mir-research-time-inserter-capacity-bonus": {"value": 90},
        }, mutate=live_terms))
        inserter = rows["inserter-capacity-bonus-8"]["unit"]
        self.assertEqual(old["inserter-capacity-bonus-8"]["unit"]["count_formula"], inserter["count_formula"])
        self.assertEqual(90, inserter["time"])

    def test_nondefault_py_stream_cost_time_and_effect_are_applied_after_preflight(self):
        rows = self._technology_rows(self.stage("q001", {
            "ips-cost-base-research_plastic": {"value": 300},
            "ips-cost-linear-increment-research_plastic": {"value": 10},
            "ips-cost-growth-research_plastic": {"value": 1.5},
            "ips-research-time-research_plastic": {"value": 40},
            "ips-effect-per-level-research_plastic": {"value": 17},
        }))
        plastic = rows["recipe-prod-research_plastic-1"]
        self.assertEqual("(300+10*(L-1))*1.5^(L-1)", plastic["unit"]["count_formula"])
        self.assertEqual(40, plastic["unit"]["time"])
        self.assertEqual([0.17] * 6, [effect["change"] for effect in plastic["effects"]])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lua-runtime-dir", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.lua_runtime_dir.resolve(strict=True)))
    from lupa.lua52 import LuaRuntime
    result = unittest.TextTestRunner(verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(PyF210PipelineTests)
    )
    sys.exit(0 if result.wasSuccessful() else 1)
