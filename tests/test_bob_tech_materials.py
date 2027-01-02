"""Bounded F210 BobTech material admission checks; no MIR5 native result claimed."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys
import unittest
import zipfile

from historical_sources import PUBLISHED_COMMIT, read_published_source
from worker_storage_recovery_fixture import expected_private_worker_row, expected_provider_credit_row
from lua_table_values import from_lua as _plain, to_lua as _lua_value


ROOT = Path(__file__).resolve().parents[1]
FACTS_PATH = ROOT / "tests/fixtures/bob-tech-f210-captured-facts.json"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


class BobTechMaterialTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.facts = json.loads(FACTS_PATH.read_text(encoding="utf-8"))
        if cls.facts["historical_input_source_commit"] != PUBLISHED_COMMIT:
            raise AssertionError("F210 BobTech historical source identity changed")
        read_published_source(ROOT, cls.facts["profile"], cls.facts["profile_sha256"])
        for evidence in cls.facts["qualification_evidence"]:
            read_published_source(ROOT, evidence["path"], evidence["sha256"])

        # The independent source package is retained with the repository. A
        # clean hosted checkout may omit distribution custody; semantic tests
        # below still execute from the committed compact fact record.
        source = cls.facts["published_source"]
        package = ROOT / source["path"]
        if package.is_file():
            if _sha256(package) != source["sha256"]:
                raise AssertionError("published F210 source package changed")
            with zipfile.ZipFile(package) as archive:
                if _sha256_bytes(archive.read(source["member"])) != source["member_sha256"]:
                    raise AssertionError("published F210 productivity source member changed")

    def setUp(self):
        # Preserve the exact historical five-row facts. Append the new
        # continuation using independently specified science and prices.
        self.facts = deepcopy(type(self).facts)
        self.facts["families"][0]["continuation"] = {
            "id": "recipe-prod-research_material_tin-bobtech-4",
            "level": 4, "max_level": "infinite", "order": "p[research_material_tin__continuation]",
            "count_formula": "1600+200*(L-4)", "time": 30,
            "science": ["automation-science-pack", "space-science-pack"],
            "prerequisites": ["automation-science-pack", "angels-tin-smelting-1", "angels-tin-casting-2",
                              "space-science-pack", "recipe-prod-research_material_tin-1"],
        }
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        self.lua.globals().player_root = (ROOT / "source").as_posix()
        self.lua.execute(r'''
          package.path = player_root .. "/?.lua;" .. player_root .. "/?/init.lua"
          package.cpath = ""
          target = require("platform.target")
          target.id, target.factorio_version, target.minimum_base = "f210", "2.1", "2.1.23"
          target.distribution_version, target.cargo_research = "5.0.21000", true
          target.recipe_probability, target.receiver_limits = "independent_probability", true
          target.productivity_ignores_stats = true
        ''')
        self.catalogue = self.lua.execute('return require("compatibility.bob_tech_materials")')
        self.generator = self.lua.execute('return require("research.generator")')

    def active_mods(self):
        return _lua_value(self.lua, self.facts["required_mods"])

    def values(self):
        streams = {}
        for family in self.facts["families"]:
            streams[family["key"]] = {
                "enabled": True, "base_cost": 200, "linear_increment": 0,
                "growth_factor": 2, "max_level": 0, "research_time": 30,
                "effect_percent": 2,
            }
        return _lua_value(self.lua, {"streams": streams})

    def raw_fixture(self):
        raw = {
            "item": {}, "tool": {name: {} for name in self.facts["laboratory"]["inputs"]},
            "recipe": {}, "technology": {},
            "lab": {self.facts["laboratory"]["name"]: {"inputs": deepcopy(self.facts["laboratory"]["inputs"])}},
        }
        for family in self.facts["families"]:
            raw["item"][family["item"]] = {
                "icon": family["icon"], "icon_size": family["icon_size"],
            }
            for route in family["routes"]:
                raw["recipe"][route["recipe"]] = {
                    "enabled": False, "allow_productivity": True,
                    "maximum_productivity": route["maximum_productivity"],
                    "ingredients": deepcopy(route["ingredients"]),
                    "results": deepcopy(route["results"]),
                }
                owner = raw["technology"].setdefault(route["owner"], {
                    "prerequisites": deepcopy(route["owner_prerequisites"]),
                    "unit": {"ingredients": deepcopy(route["owner_science"])},
                    "effects": [],
                })
                owner["effects"].append({"type": "unlock-recipe", "recipe": route["recipe"]})
            for stage_name in ("early", "continuation"):
                stage = family.get(stage_name)
                if stage:
                    for prerequisite in stage["prerequisites"]:
                        if prerequisite != family["early"]["id"]:
                            raw["technology"].setdefault(prerequisite, {})
        return _lua_value(self.lua, raw)

    def rows(self, values=None, raw=None, active_mods=None):
        return self.catalogue["technologies"](
            values or self.values(), raw or self.raw_fixture(), active_mods or self.active_mods()
        )

    def test_exact_six_rows_preserve_stage_boundaries_and_named_routes(self):
        rows = _plain(self.lua, self.rows())
        self.assertEqual(self.facts["totals"]["technology_rows"] + 1, len(rows))
        by_id = {row["name"]: row for row in rows}
        self.assertEqual(len(rows), len(by_id))
        expected_ids = []
        for family in self.facts["families"]:
            expected_ids.append(family["early"]["id"])
            if family.get("continuation"):
                expected_ids.append(family["continuation"]["id"])
        self.assertEqual(expected_ids, [row["name"] for row in rows])

        for family in self.facts["families"]:
            expected_recipes = [route["recipe"] for route in family["routes"]]
            for stage_name in ("early", "continuation"):
                stage = family.get(stage_name)
                if not stage:
                    continue
                row = by_id[stage["id"]]
                self.assertEqual("technology", row["type"])
                self.assertEqual(stage["level"], row["level"])
                self.assertTrue(row["upgrade"])
                self.assertEqual(stage["max_level"], row["max_level"])
                self.assertEqual(stage["order"], row["order"])
                # Published finite-runtime-cap presentation keeps these
                # infinite prototype identities visible without native level
                # information. The real BobTech fixture checks the same fields.
                if stage_name == "continuation":
                    self.assertIs(row.get("show_levels_info"), False)
                    self.assertIs(row.get("visible_when_disabled"), True)
                else:
                    self.assertIsNone(row.get("show_levels_info"))
                    self.assertIsNone(row.get("visible_when_disabled"))
                self.assertEqual(stage["count_formula"], row["unit"]["count_formula"])
                self.assertEqual(stage["time"], row["unit"]["time"])
                self.assertEqual(stage["prerequisites"], row["prerequisites"])
                self.assertEqual(stage["science"], [
                    ingredient[0] for ingredient in row["unit"]["ingredients"]
                ])
                self.assertEqual(expected_recipes, [
                    effect["recipe"] for effect in row["effects"]
                ])
                self.assertTrue(all(
                    effect["type"] == "change-recipe-productivity" and effect["change"] == 0.02
                    for effect in row["effects"]
                ))
                self.assertEqual(family["icon"], row["icons"][0]["icon"])
                self.assertEqual(family["icon_size"], row["icons"][0]["icon_size"])

        tin_tail = self.facts["families"][0]["withheld_continuation"]
        # The original direct tail belongs to Bob smelting. Narrow Angel
        # casting has its own paid continuation after the published Tin 1-3.
        self.assertNotIn(tin_tail["id"], by_id)
        self.assertIn("recipe-prod-research_material_tin-bobtech-4", by_id)
        for family in self.facts["withheld_families"]:
            self.assertNotIn(f"recipe-prod-{family}-1", by_id)
            self.assertNotIn(f"recipe-prod-{family}-4", by_id)

        self.lua.globals().fixture_raw = self.raw_fixture()
        stage = self.lua.execute(r'''
          local stage = {raw=fixture_raw, writes=0}
          function stage:extend(batch) self.writes = self.writes + 1; self.batch = batch end
          return stage
        ''')
        self.generator["install"](self.rows(), stage)
        self.assertEqual(1, stage["writes"])
        self.assertEqual(rows, _plain(self.lua, stage["batch"]))

    def test_omitted_native_productivity_ceiling_preserves_the_same_six_rows(self):
        # RecipePrototype.maximum_productivity defaults to 3 in F210. The
        # upstream Angel source omits it; native prototype dumps spell it out.
        # Admission must inspect the effective value without editing raw input.
        baseline = _plain(self.lua, self.rows())
        raw = self.raw_fixture()
        names = [route["recipe"] for family in self.facts["families"]
                 for route in family["routes"]]
        for name in names:
            raw["recipe"][name]["maximum_productivity"] = None
        self.assertEqual(baseline, _plain(self.lua, self.rows(raw=raw)))
        self.assertTrue(all(raw["recipe"][name]["maximum_productivity"] is None
                            for name in names))

    def test_explicit_nondefault_or_invalid_productivity_ceilings_still_refuse(self):
        for family in self.facts["families"]:
            for route in family["routes"]:
                for value in (0, 2, 4, False, "3", float("nan"), float("inf")):
                    with self.subTest(recipe=route["recipe"], value=value):
                        raw = self.raw_fixture()
                        raw["recipe"][route["recipe"]]["maximum_productivity"] = value
                        with self.assertRaisesRegex(Exception, route["recipe"] + " changed"):
                            self.rows(raw=raw)

    def test_settings_change_tuning_without_erasing_finite_or_tail_boundaries(self):
        values = self.values()
        gunmetal = values["streams"]["research_material_gunmetal"]
        gunmetal["base_cost"] = 250
        gunmetal["linear_increment"] = 3
        gunmetal["growth_factor"] = 2
        gunmetal["research_time"] = 45
        gunmetal["effect_percent"] = 3
        gunmetal["enabled"] = False
        values["streams"]["research_material_tin"]["enabled"] = False
        rows = {row["name"]: row for row in _plain(self.lua, self.rows(values=values))}
        self.assertEqual("(250+3*(L-1))*2^(L-1)", rows["recipe-prod-research_material_gunmetal-1"]["unit"]["count_formula"])
        self.assertEqual("2072+250*(L-4)", rows["recipe-prod-research_material_gunmetal-4"]["unit"]["count_formula"])
        self.assertEqual(45, rows["recipe-prod-research_material_gunmetal-1"]["unit"]["time"])
        self.assertEqual(45, rows["recipe-prod-research_material_gunmetal-4"]["unit"]["time"])
        self.assertEqual(0.03, rows["recipe-prod-research_material_gunmetal-1"]["effects"][0]["change"])
        self.assertEqual(0.03, rows["recipe-prod-research_material_gunmetal-4"]["effects"][0]["change"])
        self.assertFalse(rows["recipe-prod-research_material_tin-1"]["enabled"])
        self.assertFalse(rows["recipe-prod-research_material_gunmetal-1"]["enabled"])
        self.assertFalse(rows["recipe-prod-research_material_gunmetal-4"]["enabled"])
        self.assertEqual(3, rows["recipe-prod-research_material_gunmetal-1"]["max_level"])
        self.assertEqual("infinite", rows["recipe-prod-research_material_gunmetal-4"]["max_level"])

    def test_default_science_policy_keeps_each_authored_vector_in_the_named_f210_lab(self):
        rows = self.rows()
        raw = self.raw_fixture()
        self.lua.globals().fixture_rows = rows
        self.lua.globals().fixture_raw = raw
        self.lua.globals().fixture_mods = self.active_mods()
        reports = self.lua.execute(r'''
          local science = require("research.science")
          local target = require("platform.target")
          local reports = science.apply_family(fixture_rows, nil, {
            options={}, raw=fixture_raw, target=target, mods=fixture_mods,
          })
          return reports
        ''')
        expected = {
            family[stage_name]["id"]: family[stage_name]["science"]
            for family in self.facts["families"]
            for stage_name in ("early", "continuation")
            if family.get(stage_name)
        }
        actual_rows = _plain(self.lua, rows)
        for row in actual_rows:
            self.assertNotEqual(False, row.get("enabled"), row["name"])
            self.assertEqual(expected[row["name"]], [ingredient[0] for ingredient in row["unit"]["ingredients"]])
        self.assertTrue(all(report["reason"] == "configured" for report in reports.values()))

    def test_profile_gate_ignores_target_minimum_metadata_but_keeps_the_same_raw_contract(self):
        self.lua.globals().mods = self.active_mods()
        baseline_settings = _plain(self.lua, self.lua.execute(
            'package.loaded["research.settings"] = nil; return require("research.settings").prototypes()'
        ))
        baseline = _plain(self.lua, self.rows())
        self.assertEqual(6, len(baseline))
        self.lua.execute('target.id, target.factorio_version, target.minimum_base = "f200", "2.0", "2.0.77"')
        self.assertEqual(0, len(self.rows()))
        self.lua.execute('target.id, target.factorio_version, target.minimum_base = "f210", "2.0", "2.1.24"')
        self.assertEqual(0, len(self.rows()))
        self.lua.execute('target.id, target.factorio_version, target.minimum_base = "f210", "2.1", "2.1.23"')
        self.lua.execute('target.minimum_base = "2.1.24"')
        self.assertEqual(baseline, _plain(self.lua, self.rows()))
        self.assertEqual(baseline_settings, _plain(self.lua, self.lua.execute(
            'package.loaded["research.settings"] = nil; return require("research.settings").prototypes()'
        )))

        # Captured versions lock the qualified evidence, but an unchanged named
        # raw contract remains applicable across an official patch or graphics
        # package version change.  Semantic admission remains validate_raw.
        for changed in ("base", "space-age", "bobtech", "angelssmeltinggraphics"):
            mods = dict(self.facts["required_mods"])
            mods[changed] = "2.1.24" if changed in ("base", "space-age") else "changed"
            self.assertEqual(baseline, _plain(self.lua, self.rows(active_mods=_lua_value(self.lua, mods))))

        changed = dict(self.facts["required_mods"])
        changed["bobtech"] = "changed"
        wrong_io = self.raw_fixture()
        wrong_io["recipe"]["angels-plate-invar"]["results"][1]["amount"] = 5
        with self.assertRaisesRegex(Exception, "angels-plate-invar changed"):
            self.rows(raw=wrong_io, active_mods=_lua_value(self.lua, changed))
        wrong_owner = self.raw_fixture()
        wrong_owner["technology"]["angels-gunmetal-smelting-1"]["effects"][1]["type"] = "change-recipe-productivity"
        with self.assertRaisesRegex(Exception, "angels-gunmetal-smelting-1 no longer owns angels-plate-gunmetal"):
            self.rows(raw=wrong_owner, active_mods=_lua_value(self.lua, changed))
        for marker in self.facts["forbidden_markers"]:
            mods = dict(self.facts["required_mods"])
            mods[marker] = "present"
            if marker in ("Krastorio2Assets", "k2so-assets"):
                # Keep the captured historical marker list unchanged. The
                # actual asset archives contain no overhaul entrypoints and
                # do not change this named recipe/owner contract.
                self.assertEqual(baseline, _plain(self.lua, self.rows(active_mods=_lua_value(self.lua, mods))))
                with self.assertRaisesRegex(Exception, "angels-plate-invar changed"):
                    self.rows(raw=wrong_io, active_mods=_lua_value(self.lua, mods))
            else:
                with self.assertRaisesRegex(Exception, "unsupported F210 BobTech saved-profile transition"):
                    self.rows(active_mods=_lua_value(self.lua, mods))

        partial = dict(self.facts["required_mods"])
        del partial["angelssmelting"]
        self.assertEqual(0, len(self.rows(active_mods=_lua_value(self.lua, partial))))
        unrelated = {**self.facts["required_mods"], "unrelated-observer": "0.1.0"}
        self.assertEqual(6, len(self.rows(active_mods=_lua_value(self.lua, unrelated))))

    def test_complete_changed_bobtech_closure_declares_settings_before_raw_preflight(self):
        # Settings are declared before data-final emission. This must fail
        # there too, rather than hiding the three setting families and later
        # omitting their established technology IDs.
        changed = dict(self.facts["required_mods"])
        changed["base"] = "2.1.24"
        self.lua.globals().mods = _lua_value(self.lua, changed)
        settings = self.lua.execute('package.loaded["research.settings"] = nil; return require("research.settings")')
        self.assertIsNotNone(settings)

    def test_route_availability_and_productivity_flags_still_refuse(self):
        for field, value in (("allow_productivity", False), ("enabled", True), ("hidden", True)):
            changed = self.raw_fixture()
            changed["recipe"]["angels-plate-tin"][field] = value
            with self.assertRaisesRegex(Exception, "angels-plate-tin changed: availability or productivity flags"):
                self.rows(raw=changed)

    def test_named_item_reskin_is_unconsumed_but_item_presence_remains_required(self):
        baseline = _plain(self.lua, self.rows())
        reskinned = self.raw_fixture()
        reskinned_item = reskinned["item"]["bob-tin-plate"]
        reskinned_item["icon"] = "__reskin__/graphics/icons/bob-tin-plate.png"
        reskinned_item["icon_size"] = 128
        before = _plain(self.lua, reskinned)
        self.assertEqual(baseline, _plain(self.lua, self.rows(raw=reskinned)))
        self.assertEqual(before, _plain(self.lua, reskinned))

        missing = self.raw_fixture()
        missing["item"]["bob-tin-plate"] = None
        with self.assertRaisesRegex(Exception, "bob-tin-plate is unavailable"):
            self.rows(raw=missing)

    def test_hidden_or_disabled_space_science_withholds_only_the_late_stages(self):
        normal = _plain(self.lua, self.rows())
        for field, value in (("enabled", False), ("hidden", True)):
            raw = self.raw_fixture()
            raw["technology"]["space-science-pack"][field] = value
            stages = self.rows(raw=raw)
            self.catalogue["check_science"](stages, raw)
            rows = {row["name"]: row for row in _plain(self.lua, stages)}
            for early, tail in zip(normal[::2], normal[1::2]):
                self.assertEqual(early, rows[early["name"]])
                retained = rows[tail["name"]]
                self.assertFalse(retained["enabled"])
                self.assertEqual(tail["effects"], retained["effects"])
                self.assertEqual(tail["unit"], retained["unit"])

    def test_shared_science_selection_can_retire_white_before_gate_admission(self):
        raw = self.raw_fixture()
        raw["technology"]["space-science-pack"]["enabled"] = False
        stages = self.rows(raw=raw)
        active = self.active_mods()
        active["space-is-fake"] = "1.0.78"
        self.lua.eval('function(rows, raw, active) require("research.science").apply_family('
                      'rows, nil, {raw=raw, options={}, mods=active, target=require("platform.target")}) end')(
                          stages, raw, active)
        self.catalogue["check_science"](stages, raw)
        for row in _plain(self.lua, stages):
            self.assertNotIn("space-science-pack", row["prerequisites"])
            self.assertNotIn("space-science-pack", [pair[0] for pair in row["unit"]["ingredients"]])
            self.assertTrue(row.get("enabled", True), row["name"])

    def test_named_preflight_rejects_route_owner_and_stage_drift_without_scanning(self):
        poison = self.lua.eval('function(value) return setmetatable(value, {__pairs=function() error("global scan") end}) end')
        raw = self.raw_fixture()
        raw["recipe"] = poison(raw["recipe"])
        raw["technology"] = poison(raw["technology"])
        self.assertEqual(6, len(self.rows(raw=raw)))

        wrong_cap = self.raw_fixture()
        wrong_cap["recipe"]["angels-plate-gunmetal"]["maximum_productivity"] = 2
        with self.assertRaisesRegex(Exception, "angels-plate-gunmetal changed"):
            self.rows(raw=wrong_cap)

        wrong_io = self.raw_fixture()
        wrong_io["recipe"]["angels-plate-invar"]["results"][1]["amount"] = 5
        with self.assertRaisesRegex(Exception, "angels-plate-invar changed"):
            self.rows(raw=wrong_io)

        wrong_probability = self.raw_fixture()
        wrong_probability["recipe"]["angels-plate-tin"]["results"][1]["shared_probability"] = {"min": 0.1, "max": 1}
        with self.assertRaisesRegex(Exception, "angels-plate-tin changed"):
            self.rows(raw=wrong_probability)

        wrong_owner = self.raw_fixture()
        wrong_owner["technology"]["angels-gunmetal-smelting-1"]["effects"][1]["type"] = "change-recipe-productivity"
        with self.assertRaisesRegex(Exception, "angels-gunmetal-smelting-1 no longer owns angels-plate-gunmetal"):
            self.rows(raw=wrong_owner)

        missing_tail_gate = self.raw_fixture()
        missing_tail_gate["technology"]["space-science-pack"] = None
        with self.assertRaisesRegex(Exception, "recipe-prod-research_material_tin-bobtech-4 has missing prerequisite space-science-pack"):
            self.rows(raw=missing_tail_gate)

    def test_ordinary_recipe_rows_have_the_same_meaning_in_both_consumers(self):
        family = deepcopy(self.facts["families"][0])
        for route in family["routes"]:
            route["enabled"] = False
        definition = _lua_value(self.lua, family)
        preflight = self.lua.eval(r'''function(raw, definition)
          require("compatibility.material_routes").preflight(raw, definition,
            function(message) error(message, 0) end)
          return true
        end''')
        for module, method in (("material_routes", "preflight"), ("bob_tech_materials", "technologies")):
            actual = self.lua.eval(
                'debug.getinfo(require("compatibility.' + module + '").' + method + ', "S").source'
            )
            self.assertEqual("@" + (ROOT / "source/compatibility" / (module + ".lua")).as_posix(),
                             actual.replace("\\", "/"))

        # These cases describe ordinary deterministic recipe semantics, not
        # the spelling or location of either consumer's validation function.
        cases = [
            ("ordinary", {}, {}, True),
            ("certain legacy probability", {"probability": 1}, {}, True),
            ("certain independent probability", {"independent_probability": 1}, {}, True),
            ("full shared probability", {"shared_probability": {"min": 0, "max": 1}}, {}, True),
            ("zero catalyst", {"catalyst_amount": 0}, {}, True),
            ("zero extra yield", {"extra_count_fraction": 0}, {}, True),
            ("ingredient statistics", {}, {"ignored_by_stats": 1}, True),
            ("explicit productivity zero", {"ignored_by_productivity": 0, "ignored_by_stats": 1}, {}, True),
            ("wrong result", {"name": "wrong-material"}, {}, False),
            ("wrong type", {"type": "fluid"}, {}, False),
            ("wrong amount", {"amount": 5}, {}, False),
            ("random legacy yield", {"probability": 0.5}, {}, False),
            ("random independent yield", {"independent_probability": 0.5}, {}, False),
            ("partial shared probability", {"shared_probability": {"min": 0.1, "max": 1}}, {}, False),
            ("catalyst", {"catalyst_amount": 1}, {}, False),
            ("extra yield", {"extra_count_fraction": 0.5}, {}, False),
            ("productivity exclusion", {"ignored_by_productivity": 1}, {}, False),
            ("native stats exclusion", {"ignored_by_stats": 1}, {}, False),
            ("invalid numeric exclusion", {"ignored_by_productivity": False}, {}, False),
            ("wrong ingredient amount", {}, {"amount": 41}, False),
        ]
        baseline = _plain(self.lua, self.rows())
        recipe_name = family["routes"][0]["recipe"]
        for name, product_fields, ingredient_fields, accepted in cases:
            with self.subTest(case=name):
                raw = self.raw_fixture()
                recipe = raw["recipe"][recipe_name]
                for key, value in product_fields.items():
                    recipe["results"][1][key] = _lua_value(self.lua, value)
                for key, value in ingredient_fields.items():
                    recipe["ingredients"][1][key] = _lua_value(self.lua, value)
                # JSON distinguishes false from numeric zero in this ownership
                # check, unlike Python's ordinary equality for those values.
                before = json.dumps(_plain(self.lua, raw), sort_keys=True)
                if accepted:
                    self.assertEqual(baseline, _plain(self.lua, self.rows(raw=raw)))
                    self.assertIs(preflight(raw, definition), True)
                else:
                    with self.assertRaisesRegex(Exception, recipe_name + " changed"):
                        self.rows(raw=raw)
                    with self.assertRaisesRegex(Exception, recipe_name + " changed"):
                        preflight(raw, definition)
                self.assertEqual(before, json.dumps(_plain(self.lua, raw), sort_keys=True))

    def test_effective_productivity_exclusion_distinguishes_products_from_inputs(self):
        route = self.facts["families"][0]["routes"][0]
        baseline = _plain(self.lua, self.rows())

        for field, value in (("ignored_by_stats", 1), ("ignored_by_productivity", False),
                             ("ignored_by_stats", False)):
            with self.subTest(field=field, value=value):
                excluded = self.raw_fixture()
                excluded["recipe"][route["recipe"]]["results"][1][field] = value
                excluded_before = _plain(self.lua, excluded)
                with self.assertRaisesRegex(Exception, route["recipe"] + " changed"):
                    self.rows(raw=excluded)
                self.assertEqual(excluded_before, _plain(self.lua, excluded))

        explicit_override = self.raw_fixture()
        recipe = explicit_override["recipe"][route["recipe"]]
        recipe["results"][1]["ignored_by_stats"] = 1
        recipe["results"][1]["ignored_by_productivity"] = 0
        recipe["ingredients"][1]["ignored_by_stats"] = 1
        explicit_before = _plain(self.lua, explicit_override)
        self.assertEqual(baseline, _plain(self.lua, self.rows(raw=explicit_override)))
        self.assertEqual(explicit_before, _plain(self.lua, explicit_override))

    def test_outputs_are_detached_and_catalogue_metadata_names_exact_routes_and_boundaries(self):
        first = self.rows()
        first[1]["effects"][1]["recipe"] = "corrupted"
        first[2]["prerequisites"][1] = "corrupted"
        first[3]["icons"][1]["icon"] = "corrupted"
        second = _plain(self.lua, self.rows())
        self.assertEqual("angels-plate-tin", second[0]["effects"][0]["recipe"])
        self.assertEqual("angels-gunmetal-smelting-1", second[2]["prerequisites"][0])
        self.assertEqual(self.facts["families"][1]["icon"], second[3]["icons"][0]["icon"])

        self.lua.globals().mods = self.active_mods()
        catalogue = self.lua.execute('package.loaded["research.catalogue"] = nil; return require("research.catalogue")')
        declared = {
            row["id"]: _plain(self.lua, row)
            for row in catalogue["declared"]().values()
            if row["id"].startswith("recipe-prod-research_material_")
        }
        zinc = declared["recipe-prod-research_material_zinc-casting-1"]
        self.assertEqual((1, 3), (zinc["progression"], zinc["productivity_ceiling"]))
        self.assertEqual(["angels-plate-zinc", "angels-plate-zinc-2"], zinc["productivity_recipes"])
        self.assertEqual("ips-max-level-research_material_zinc", zinc["cap_setting"])
        self.assertEqual({
            "recipe-prod-research_material_tin-1",
            "recipe-prod-research_material_tin-bobtech-4",
            "recipe-prod-research_material_gunmetal-1",
            "recipe-prod-research_material_gunmetal-4",
            "recipe-prod-research_material_invar-1",
            "recipe-prod-research_material_invar-4",
            "recipe-prod-research_material_zinc-casting-1",
            "recipe-prod-research_material_zinc-casting-4",
        }, set(declared))
        for family in self.facts["families"]:
            recipes = [route["recipe"] for route in family["routes"]]
            for stage_name in ("early", "continuation"):
                stage = family.get(stage_name)
                if not stage:
                    continue
                key = family["key"]
                stage_maximum = stage["max_level"]
                if stage_maximum == "infinite":
                    stage_maximum = 2**32 - 1
                self.assertEqual({
                    "id": stage["id"], "family": key, "progression": stage["level"],
                    "native_order": stage["order"], "setting": f"ips-enable-{key}",
                    "cap_setting": f"ips-max-level-{key}",
                    "settings": [f"ips-{part}-{key}" for part in (
                        "enable", "cost-base", "cost-linear-increment", "cost-growth",
                        "max-level", "research-time", "effect-per-level",
                    )],
                    "recipe": recipes[0], "locale_key": "description.productivity-bonus",
                    "productivity_ceiling": family["productivity_ceiling"],
                    "productivity_recipes": recipes, "ownership_kind": "authored_generated",
                    "material_stage_max_level": stage_maximum,
                    "retain_unavailable_cap_right": True,
                    "cancel_queued_when_unavailable": True,
                    "legacy_binding": {"source": "generated-stream", "operation": "emit"},
                }, declared[stage["id"]])
        self.assertTrue(declared.keys().isdisjoint(catalogue["internal_credit_ids"]().keys()))

        partial = dict(self.facts["required_mods"])
        del partial["angelssmeltinggraphics"]
        self.lua.globals().mods = _lua_value(self.lua, partial)
        catalogue, material_declaration_loaded = self.lua.execute(r'''
          package.loaded["research.catalogue"] = nil
          package.loaded["research.bob_tech_materials"] = nil
          local catalogue = require("research.catalogue")
          local rows = catalogue.declared()
          return rows, package.loaded["research.bob_tech_materials"] ~= nil
        ''')
        self.assertTrue(declared.keys().isdisjoint(row["id"] for row in catalogue.values()))
        self.assertFalse(material_declaration_loaded)

    def test_only_the_three_admitted_family_settings_are_visible(self):
        self.lua.globals().mods = self.active_mods()
        settings = self.lua.execute('package.loaded["research.settings"] = nil; return require("research.settings")')
        specs = {spec["name"]: _plain(self.lua, spec) for spec in settings["prototypes"]().values()}
        for family in self.facts["families"]:
            for prefix in ("ips-enable-", "ips-cost-base-", "ips-cost-linear-increment-", "ips-cost-growth-", "ips-max-level-", "ips-research-time-", "ips-effect-per-level-"):
                self.assertNotIn("hidden", specs[f"{prefix}{family['key']}"])
        self.assertTrue(specs["ips-enable-research_material_aluminium"]["hidden"])

    def test_data_final_hook_appends_the_exact_profile_rows_before_the_single_install(self):
        lua = LuaRuntime(unpack_returned_tuples=True)
        lua.globals().player_root = (ROOT / "source").as_posix()
        lua.globals().mods = _lua_value(lua, self.facts["required_mods"])
        lua.globals().fixture_raw = _lua_value(lua, _plain(self.lua, self.raw_fixture()))
        fixture_values = _plain(self.lua, self.values())
        fixture_values["options"] = {}
        lua.globals().fixture_values = _lua_value(lua, fixture_values)
        authored_worker = expected_private_worker_row()
        authored_worker.update(name="worker-robots-storage-4", hidden=False)
        for field in ("enabled", "visible_when_disabled", "order"):
            authored_worker.pop(field)
        lua.globals().fixture_worker = _lua_value(lua, authored_worker)
        lua.execute(r'''
          package.path = player_root .. "/?.lua;" .. player_root .. "/?/init.lua"
          package.cpath = ""
          data = {raw=fixture_raw}
          local science_context = {}
          settings, helpers, log = {startup={}}, {}, function() end
          package.preload["research.settings"] = function()
            return {resolve=function() return fixture_values end, default_value=function() return nil end}
          end
          package.preload["research.productivity"] = function()
            return {gears=function() return {type="technology", name="fixture-gears", unit={time=1, ingredients={{"automation-science-pack", 1}}}} end}
          end
          package.preload["research.generator"] = function()
            return {install=function(rows, stage) stage.installs=(stage.installs or 0)+1;stage.installed=rows end}
          end
          package.preload["compatibility.modern_catalogue"] = function()
            return {bob_angel_f210_profile=require("compatibility.bob_angel_f210_profile").select,
              is_k2_base=function() return false end, is_k2so=function() return false end,
              is_f200_non_k2_space_exploration=function() return false end,
              retains_bob_native_continuations=function() return false end,
              native_owner_fallbacks=function() return {} end,
              continuations=function() return {{id="worker-robots-storage-4",family="worker-robots-storage",defaults={
                enabled=true,base_cost=200,effect_percent=1,growth_factor=1.5,
                linear_increment=0,max_level=0,research_time=60}}} end,
              select=function() return {bob_angel=false, bob_tech_materials=true, definitions={}, continuations={},
                exact_product_target_families={}} end}
          end
          package.preload["research.modern"] = function()
            return {preflight_recipe_patches=function() end, preflight_native_owner_patches=function() return {} end,
              native_owner_product_targets=function() return {} end, preflight_collected_native_owner_targets=function() end,
              technologies=function() return {} end, apply_weapon_speed_overlap=function() end,
              technology=function(definition)
                return {type="technology", name=definition.id, level=1, max_level="infinite",
                  prerequisites={definition.owner}}
              end,
              continuation=function(definition, values)
                assert(definition.id=="worker-robots-storage-4" and definition.family=="worker-robots-storage")
                assert(values.streams[definition.family]==definition.defaults and definition.defaults.effect_percent==1)
                assert(fixture_values.streams[definition.family]==nil, "recovery changed the resolved profile")
                return fixture_worker
              end,
              retain_external_weapon_coverage=function(selection, rows, context)
                assert(#selection.definitions==0 and context==science_context)
                context.ownership_checked=true
              end,
              apply_native_owner_patches=function() end, apply_recipe_patches=function() end}
          end
          package.preload["research.product_target_extension"] = function()
            return {extend=function() end, retain_galore_carbon_owner=function() return false end}
          end
          package.preload["research.science"] = function()
            return {prepare=function(environment)
              assert(environment.raw==fixture_raw)
              science_context.environment=environment;return science_context
            end,apply_family=function(rows, bindings, environment, context)
              assert(context==science_context and context.environment==environment and context.ownership_checked==true)
            end}
          end
          local native_credits = require("research.native_credit_definitions")
          native_credits.append = function() end
          native_credits.collected_descriptors = function(groups)
            assert(next(groups)==nil,"isolated material hook unexpectedly collected native families")
            return {}
          end
          require("data-final-fixes")
        ''')
        installed = _plain(lua, lua.globals().data["installed"])
        self.assertEqual(lua.globals().data["installs"], 1)
        worker = next(row for row in installed if row["name"] == "mir-worker-storage-preservation-4")
        self.assertEqual(worker, expected_private_worker_row("automation-science-pack"))
        emitted = {row["name"] for row in installed}
        expected = {
            "recipe-prod-research_material_tin-1",
            "recipe-prod-research_material_tin-bobtech-4",
            "recipe-prod-research_material_gunmetal-1",
            "recipe-prod-research_material_gunmetal-4",
            "recipe-prod-research_material_invar-1",
            "recipe-prod-research_material_invar-4",
        }
        self.assertTrue(expected <= emitted)
        credit = next(row for row in installed if row["name"] == "mir-worker-storage-provider-credit-4")
        self.assertEqual(credit, expected_provider_credit_row())
        board_holders = {
            "recipe-prod-research_bob_wooden_board-1",
            "recipe-prod-research_bob_basic_circuit_board-1",
            "recipe-prod-research_bob_multi_layer_circuit_board-1",
            "recipe-prod-research_bob_advanced_processing_unit-1",
        }
        for row in installed:
            if row["name"] in board_holders:
                self.assertTrue(row["hidden"])
                self.assertFalse(row["enabled"])
                self.assertFalse(row["effects"])
        self.assertEqual(emitted, expected | board_holders | {
            "fixture-gears", "mir-worker-storage-preservation-4", "mir-worker-storage-provider-credit-4",
        })
        self.assertNotIn("recipe-prod-research_material_tin-4", emitted)


def _sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest().upper()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lua-runtime-dir", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.lua_runtime_dir.resolve(strict=True)))
    from lupa.lua52 import LuaRuntime

    result = unittest.TextTestRunner(verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(BobTechMaterialTests)
    )
    sys.exit(0 if result.wasSuccessful() else 1)
