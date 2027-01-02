"""Pure F210 Bob Core material controls from an independent no-Angel capture."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys
import unittest
from bob_electronics_oracle import OFFER_IDS, PRODUCTS
from repository_paths import reference_path
from worker_storage_recovery_fixture import expected_private_worker_row, expected_provider_credit_row


ROOT = Path(__file__).resolve().parents[1]
FACTS_PATH = ROOT / "tests/fixtures/bob-core-f210-captured-facts.json"


def _canonical_lf_sha256(path: Path) -> str:
    # This selected profile is governed by .gitattributes as text eol=lf.
    # Hash its canonical Git content so a Windows CRLF working copy and a
    # hosted LF checkout bind the same portable input; reject bare CR bytes
    # instead of accepting an ungoverned line-ending transformation.
    raw = path.read_bytes()
    canonical = raw.replace(b"\r\n", b"\n")
    if b"\r" in canonical:
        raise AssertionError(f"profile has non-Git line endings: {path}")
    return hashlib.sha256(canonical).hexdigest().upper()


def _lua_value(lua, value):
    if isinstance(value, dict):
        table = lua.table()
        for key, item in value.items():
            table[key] = _lua_value(lua, item)
        return table
    if isinstance(value, list):
        table = lua.table()
        for index, item in enumerate(value, 1):
            table[index] = _lua_value(lua, item)
        return table
    return value


def _plain(value):
    if not hasattr(value, "items"):
        return value
    items = dict(value.items())
    if items and set(items) == set(range(1, len(items) + 1)):
        return [_plain(items[index]) for index in range(1, len(items) + 1)]
    return {key: _plain(item) for key, item in items.items()}


class BobCoreMaterialTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.facts = json.loads(FACTS_PATH.read_text(encoding="utf-8"))
        cls.profile = reference_path(cls.facts["profile"])
        if _canonical_lf_sha256(cls.profile) != cls.facts["profile_sha256"]:
            raise AssertionError(f"hash-locked F210 Bob Core profile changed: {cls.profile}")
        reference = cls.facts["independent_reference"]
        if reference["candidate_output_used"] or reference["release_qualification"]:
            raise AssertionError("Bob Core source facts must remain independent, non-qualification evidence")
        run = reference["native_run"]
        if run["id"] != 40069301778 or run["artifact_id"] != 12550447321 or run["members_verified"] != 26:
            raise AssertionError("Bob Core facts must retain the verified independent capture chain")
        if cls.facts["totals"] != {"families": 7, "technology_rows": 14, "withheld_families": 9}:
            raise AssertionError("Bob Core facts must retain all seven captured families and fourteen rows")

    def setUp(self):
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
        self.catalogue = self.lua.execute('return require("compatibility.bob_core_materials")')
        self.generator = self.lua.execute('return require("research.generator")')

    def active_mods(self):
        return _lua_value(self.lua, self.facts["required_mods"])

    def values(self):
        streams = {family["key"]: deepcopy(self.facts["defaults"]) for family in self.facts["families"]}
        return _lua_value(self.lua, {"streams": streams})

    def raw_fixture(self):
        raw = {"item": {}, "recipe": {}, "technology": {}, "lab": {}}
        science = set()
        for family in self.facts["families"]:
            raw["item"][family["item"]] = {"icon": family["icon"], "icon_size": family["icon_size"]}
            for route in family["routes"]:
                recipe = {
                    "allow_productivity": True,
                    "ingredients": deepcopy(route["ingredients"]),
                    "results": deepcopy(route["results"]),
                }
                if "enabled" in route:
                    recipe["enabled"] = route["enabled"]
                raw["recipe"][route["recipe"]] = recipe
                if "owner" in route:
                    owner = raw["technology"].setdefault(route["owner"], {"effects": []})
                    owner.setdefault("effects", []).append({
                        "type": "unlock-recipe", "recipe": route["recipe"],
                    })
            for stage_name in ("early", "continuation"):
                stage = family[stage_name]
                science.update(stage["science"])
                for prerequisite in stage["prerequisites"]:
                    if prerequisite != family["early"]["id"]:
                        raw["technology"].setdefault(prerequisite, {})
        for name in science:
            raw["item"].setdefault(name, {})
        raw["lab"]["lab"] = {"inputs": sorted(science)}
        return _lua_value(self.lua, raw)

    def rows(self, values=None, raw=None, active_mods=None):
        return self.catalogue["technologies"](
            values or self.values(), raw or self.raw_fixture(), active_mods or self.active_mods()
        )

    def expected_ids(self):
        return [stage["id"] for family in self.facts["families"]
                for stage in (family["early"], family["continuation"])]

    def _hold_return(self, raw, family, values=None):
        expected = _plain(self.rows(values=values))
        for row in expected:
            if row["name"] in {family["early"]["id"], family["continuation"]["id"]}:
                row["enabled"] = False
                row["localised_description"] = ["", row["localised_description"], "\n",
                    ["technology-description.more-infinite-research.material_process_unavailable"]]
        before = _plain(raw)
        self.assertEqual(expected, _plain(self.rows(values=values, raw=raw)))
        self.assertEqual(before, _plain(raw))

    def test_each_published_core_material_retains_its_effects_on_a_process_return(self):
        # These seven no-Angel bindings inherit the published material_family
        # process rule. The Angel-specific route exceptions do not select.
        probes = 0
        for family in self.facts["families"]:
            for route in family["routes"]:
                for ingredient in route["ingredients"]:
                    for product in route["results"]:
                        for hidden in (False, True):
                            with self.subTest(family=family["key"], input=ingredient["name"], hidden=hidden):
                                raw = self.raw_fixture()
                                raw["recipe"]["test-material-return"] = _lua_value(self.lua, {
                                    "ingredients": [{"type": product.get("type", "item"),
                                                     "name": product["name"], "amount": 1}],
                                    "results": [{"type": ingredient.get("type", "item"),
                                                 "name": ingredient["name"], "amount": 1}],
                                    "enabled": not hidden, "hidden": hidden, "allow_productivity": False,
                                })
                                self._hold_return(raw, family)
                            probes += 1
        self.assertEqual(26, probes)

    def test_disabled_core_material_keeps_the_process_return_condition(self):
        raw = self.raw_fixture()
        raw["recipe"]["test-material-return"] = _lua_value(self.lua, {
            "ingredients": [{"name": "bob-bronze-alloy", "amount": 1}],
            "results": [{"name": "copper-plate", "amount": 1}],
        })
        values = self.values()
        for family in self.facts["families"]:
            values["streams"][family["key"]]["enabled"] = False
        family = next(row for row in self.facts["families"] if row["key"] == "research_material_bronze")
        self._hold_return(raw, family, values)

    def test_full_q006_retains_five_unavailable_pairs_and_safe_tin_lead(self):
        import test_bob_warfare_f210_pipeline as pipeline
        pipeline.LuaRuntime = LuaRuntime
        pipeline.BobWarfareF210PipelineTests.setUpClass()
        lua = pipeline.BobWarfareF210PipelineTests("runTest").stage("q006")
        rows = _plain(lua.globals().emitted)
        unavailable = {"research_material_bronze", "research_material_gunmetal", "research_material_invar",
                       "research_material_nitinol", "research_material_copper_tungsten"}
        for family in self.facts["families"]:
            for stage in (family["early"], family["continuation"]):
                row = rows[stage["id"]]
                self.assertEqual(family["key"] not in unavailable, row.get("enabled", True))
                self.assertEqual([{"type": "change-recipe-productivity", "recipe": route["recipe"], "change": .02}
                                  for route in family["routes"]], row["effects"])
                self.assertEqual(stage["max_level"], row["max_level"])
        self.assertEqual(1, lua.globals().technology_publications)

    def test_core_reuses_the_composition_owned_return_index(self):
        raw = self.raw_fixture()
        proof = self.lua.execute('return require("compatibility.material_returns")')
        context = proof["prepare"](raw)
        self.lua.globals().shared_return_context = context
        self.lua.globals().return_context_requests = 0
        provider = self.lua.eval(r'''function()
          return_context_requests = return_context_requests + 1
          return shared_return_context
        end''')
        proof["prepare"] = self.lua.eval('function() error("repeated recipe index") end')
        rows = self.catalogue["technologies"](self.values(), raw, self.active_mods(), provider)
        self.assertEqual(self.expected_ids(), [row["name"] for row in _plain(rows)])
        self.assertEqual(1, self.lua.globals().return_context_requests)

    def test_optional_return_result_keeps_required_and_malformed_inputs_strict(self):
        proof = self.lua.execute('return require("compatibility.material_returns")')
        raw = self.raw_fixture()
        raw["recipe"]["test-return"] = _lua_value(self.lua, {
            "ingredients": [{"name": "bob-tin-plate", "amount": 1}],
            "results": [{"name": "bob-tin-ore", "amount": 1}],
        })
        recipe = raw["recipe"]["bob-tin-plate"]
        context = proof["prepare"](raw)
        before = _plain(raw)
        args = (raw, recipe["results"], recipe["ingredients"], context, "bob-tin-plate")
        self.assertEqual("bob-tin-plate returns to item:bob-tin-ore", proof["find_return"](*args))
        with self.assertRaisesRegex(Exception, "MIR material return path: bob-tin-plate returns to item:bob-tin-ore"):
            proof["validate"](*args)
        self.assertEqual(before, _plain(raw))

        other = self.raw_fixture()
        with self.assertRaisesRegex(Exception, "belongs to another input"):
            proof["find_return"](other, recipe["results"], recipe["ingredients"], context, "bob-tin-plate")
        other["recipe"]["test-malformed"] = _lua_value(self.lua, {
            "ingredients": [{"name": "bob-tin-plate", "amount": 1}],
            "results": [{"amount": 1}],
        })
        with self.assertRaisesRegex(Exception, "unsupported process identity"):
            self.rows(raw=other)

    def test_complete_independent_catalogue_matches_all_fourteen_rows_and_named_routes(self):
        rows = _plain(self.rows())
        self.assertEqual(self.expected_ids(), [row["name"] for row in rows])
        self.assertEqual(self.facts["totals"]["technology_rows"], len(rows))
        by_id = {row["name"]: row for row in rows}
        self.assertEqual(len(rows), len(by_id))

        for family in self.facts["families"]:
            expected_recipes = [route["recipe"] for route in family["routes"]]
            for stage_name in ("early", "continuation"):
                stage = family[stage_name]
                row = by_id[stage["id"]]
                self.assertEqual("technology", row["type"])
                self.assertEqual(stage["level"], row["level"])
                self.assertTrue(row["upgrade"])
                self.assertEqual(stage["max_level"], row["max_level"])
                self.assertEqual(stage["order"], row["order"])
                self.assertEqual(stage["count_formula"], row["unit"]["count_formula"])
                self.assertEqual(stage["time"], row["unit"]["time"])
                self.assertEqual(stage["prerequisites"], row["prerequisites"])
                self.assertEqual(stage["science"], [ingredient[0] for ingredient in row["unit"]["ingredients"]])
                self.assertEqual(expected_recipes, [effect["recipe"] for effect in row["effects"]])
                self.assertTrue(all(
                    effect["type"] == "change-recipe-productivity" and effect["change"] == 0.02
                    for effect in row["effects"]
                ))
                self.assertEqual(family["icon"], row["icons"][0]["icon"])
                self.assertEqual(family["icon_size"], row["icons"][0]["icon_size"])
                self.assertEqual(stage["show_levels_info"], row.get("show_levels_info"))
                self.assertEqual(stage["visible_when_disabled"], row.get("visible_when_disabled"))
                self.assertEqual(stage["localised_name"], row["localised_name"])
                self.assertEqual(stage["localised_description"], row["localised_description"])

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
        self.assertEqual(rows, _plain(stage["batch"]))

    def test_settings_visibility_and_defaults_match_the_independent_capture(self):
        self.lua.globals().mods = self.active_mods()
        settings = self.lua.execute('package.loaded["research.settings"] = nil; return require("research.settings")')
        specs = {spec["name"]: _plain(spec) for spec in settings["prototypes"]().values()}
        prefixes = ("ips-enable-", "ips-cost-base-", "ips-cost-linear-increment-", "ips-cost-growth-",
                    "ips-max-level-", "ips-research-time-", "ips-effect-per-level-")
        for family in self.facts["visible_material_streams"]:
            for prefix in prefixes:
                self.assertNotIn("hidden", specs[f"{prefix}{family}"])
        for family in self.facts["families"]:
            defaults = self.facts["defaults"]
            self.assertEqual(defaults["enabled"], specs[f"ips-enable-{family['key']}"]["default_value"])
            self.assertEqual(defaults["base_cost"], specs[f"ips-cost-base-{family['key']}"]["default_value"])
            self.assertEqual(defaults["linear_increment"], specs[f"ips-cost-linear-increment-{family['key']}"]["default_value"])
            self.assertEqual(defaults["growth_factor"], specs[f"ips-cost-growth-{family['key']}"]["default_value"])
            self.assertEqual(defaults["max_level"], specs[f"ips-max-level-{family['key']}"]["default_value"])
            self.assertEqual(defaults["research_time"], specs[f"ips-research-time-{family['key']}"]["default_value"])
            self.assertEqual(defaults["effect_percent"], specs[f"ips-effect-per-level-{family['key']}"]["default_value"])

    def test_tuning_is_bounded_and_preserves_the_captured_stage_boundary(self):
        values = self.values()
        lead = values["streams"]["research_material_lead"]
        lead["base_cost"], lead["linear_increment"], lead["growth_factor"] = 250, 3, 2
        lead["research_time"], lead["effect_percent"] = 45, 3
        values["streams"]["research_material_tin"]["enabled"] = False
        rows = {row["name"]: row for row in _plain(self.rows(values=values))}
        self.assertEqual("(250+3*(L-1))*2^(L-1)", rows["recipe-prod-research_material_lead-1"]["unit"]["count_formula"])
        self.assertEqual("2072+250*(L-4)", rows["recipe-prod-research_material_lead-4"]["unit"]["count_formula"])
        self.assertEqual(45, rows["recipe-prod-research_material_lead-1"]["unit"]["time"])
        self.assertEqual(0.03, rows["recipe-prod-research_material_lead-4"]["effects"][0]["change"])
        self.assertEqual("100", rows["recipe-prod-research_material_lead-4"]["localised_description"][-1])
        self.assertFalse(rows["recipe-prod-research_material_tin-1"]["enabled"])
        self.assertEqual(3, rows["recipe-prod-research_material_lead-1"]["max_level"])
        self.assertEqual("infinite", rows["recipe-prod-research_material_lead-4"]["max_level"])

        values["streams"]["research_material_lead"]["max_level"] = 70
        bounded = {row["name"]: row for row in _plain(self.rows(values=values))}
        self.assertEqual("70", bounded["recipe-prod-research_material_lead-4"]["localised_description"][-1])

    def test_named_preflight_and_single_return_index_reject_safety_drift(self):
        poison = self.lua.eval('function(value) return setmetatable(value, {__pairs=function() error("global scan") end}) end')
        # The retained process rule needs one ingredient index. It does not
        # authorize a recipe pass per family or any technology-world scan.
        self.lua.globals().recipe_index_visits = 0
        counted = self.lua.eval(r'''function(value)
          return setmetatable(value, {__pairs=function(rows)
            recipe_index_visits = recipe_index_visits + 1
            return next, rows, nil
          end})
        end''')
        raw = self.raw_fixture()
        raw["recipe"] = counted(raw["recipe"])
        raw["technology"] = poison(raw["technology"])
        self.assertEqual(14, len(self.rows(raw=raw)))
        self.assertEqual(1, self.lua.globals().recipe_index_visits)

        explicit_default = self.raw_fixture()
        explicit_default["recipe"]["bob-tin-plate"]["enabled"] = True
        explicit_default["recipe"]["bob-lead-plate"]["enabled"] = True
        explicit_default["recipe"]["bob-nitinol-alloy"]["maximum_productivity"] = 3
        self.assertEqual(_plain(self.rows()), _plain(self.rows(raw=explicit_default)))

        baseline = _plain(self.rows())
        reskinned = self.raw_fixture()
        reskinned_item = reskinned["item"]["bob-lead-plate"]
        reskinned_item["icon"] = "__reskin__/graphics/icons/bob-lead-plate.png"
        reskinned_item["icon_size"] = 128
        reskinned_before = _plain(reskinned)
        self.assertEqual(baseline, _plain(self.rows(raw=reskinned)))
        self.assertEqual(reskinned_before, _plain(reskinned))
        missing_item = self.raw_fixture()
        missing_item["item"]["bob-lead-plate"] = None
        with self.assertRaisesRegex(Exception, "bob-lead-plate is unavailable"):
            self.rows(raw=missing_item)
        disabled = self.raw_fixture()
        disabled["recipe"]["bob-lead-plate"]["enabled"] = False
        with self.assertRaisesRegex(Exception, "bob-lead-plate changed"):
            self.rows(raw=disabled)
        pre_enabled = self.raw_fixture()
        pre_enabled["recipe"]["bob-bronze-alloy"]["enabled"] = True
        with self.assertRaisesRegex(Exception, "bob-bronze-alloy changed"):
            self.rows(raw=pre_enabled)
        missing_owner = self.raw_fixture()
        missing_owner["technology"]["bob-alloy-processing"] = None
        with self.assertRaisesRegex(Exception, "bob-alloy-processing no longer owns bob-bronze-alloy"):
            self.rows(raw=missing_owner)
        wrong_unlock = self.raw_fixture()
        wrong_unlock["technology"]["bob-zinc-processing"]["effects"][1]["type"] = "change-recipe-productivity"
        with self.assertRaisesRegex(Exception, "bob-zinc-processing no longer owns bob-gunmetal-alloy"):
            self.rows(raw=wrong_unlock)
        duplicate_unlock = self.raw_fixture()
        duplicate_unlock["technology"]["bob-invar-processing"]["effects"][2] = {
            "type": "unlock-recipe", "recipe": "bob-invar-alloy",
        }
        with self.assertRaisesRegex(Exception, "bob-invar-processing no longer owns bob-invar-alloy"):
            self.rows(raw=duplicate_unlock)
        wrong_route = self.raw_fixture()
        wrong_route["recipe"]["bob-copper-tungsten-alloy"]["ingredients"][2]["type"] = "item"
        with self.assertRaisesRegex(Exception, "bob-copper-tungsten-alloy changed"):
            self.rows(raw=wrong_route)
        capped = self.raw_fixture()
        capped["recipe"]["bob-nitinol-alloy"]["maximum_productivity"] = 4
        with self.assertRaisesRegex(Exception, "bob-nitinol-alloy changed"):
            self.rows(raw=capped)
        missing = self.raw_fixture()
        missing["technology"]["chemical-science-pack"] = None
        with self.assertRaisesRegex(Exception, "recipe-prod-research_material_lead-1 has missing prerequisite chemical-science-pack"):
            self.rows(raw=missing)

    def test_effective_productivity_exclusion_distinguishes_products_from_inputs(self):
        route = self.facts["families"][0]["routes"][0]
        baseline = _plain(self.rows())

        for field, value in (("ignored_by_stats", 1), ("ignored_by_productivity", False),
                             ("ignored_by_stats", False)):
            with self.subTest(field=field, value=value):
                excluded = self.raw_fixture()
                excluded["recipe"][route["recipe"]]["results"][1][field] = value
                excluded_before = _plain(excluded)
                with self.assertRaisesRegex(Exception, route["recipe"] + " changed"):
                    self.rows(raw=excluded)
                self.assertEqual(excluded_before, _plain(excluded))

        explicit_override = self.raw_fixture()
        recipe = explicit_override["recipe"][route["recipe"]]
        recipe["results"][1]["ignored_by_stats"] = 1
        recipe["results"][1]["ignored_by_productivity"] = 0
        recipe["ingredients"][1]["ignored_by_stats"] = 1
        explicit_before = _plain(explicit_override)
        self.assertEqual(baseline, _plain(self.rows(raw=explicit_override)))
        self.assertEqual(explicit_before, _plain(explicit_override))

    def test_profile_is_no_angel_only_and_outputs_are_detached(self):
        baseline = _plain(self.rows())
        self.lua.execute('target.minimum_base = "2.1.24"')
        self.assertEqual(baseline, _plain(self.rows()))
        changed = dict(self.facts["required_mods"])
        changed["bobtech"] = "newer"
        self.assertEqual(baseline, _plain(self.rows(active_mods=_lua_value(self.lua, changed))))
        assets_only = dict(self.facts["required_mods"])
        assets_only.update({"Krastorio2Assets": "2.1.0", "k2so-assets": "1.0.7"})
        self.assertEqual(baseline, _plain(self.rows(active_mods=_lua_value(self.lua, assets_only))))
        partial = dict(self.facts["required_mods"])
        del partial["bobtech"]
        self.assertEqual(0, len(self.rows(active_mods=_lua_value(self.lua, partial))))
        angel = dict(self.facts["required_mods"])
        angel["angelssmelting"] = "present"
        self.assertEqual(0, len(self.rows(active_mods=_lua_value(self.lua, angel))))
        for name in ("Krastorio2", "pycoalprocessing"):
            incompatible = dict(self.facts["required_mods"])
            incompatible[name] = "present"
            with self.assertRaisesRegex(Exception, "unsupported F210 Bob Core saved-profile transition"):
                self.rows(active_mods=_lua_value(self.lua, incompatible))

        first = self.rows()
        first[1]["effects"][1]["recipe"] = "corrupted"
        first[2]["prerequisites"][1] = "corrupted"
        first[3]["icons"][1]["icon"] = "corrupted"
        self.assertEqual(baseline, _plain(self.rows()))

    def test_science_catalogue_data_hook_and_library_availability_are_wired_without_force_mutation(self):
        rows, raw = self.rows(), self.raw_fixture()
        self.lua.globals().fixture_rows = rows
        self.lua.globals().fixture_raw = raw
        self.lua.globals().fixture_mods = self.active_mods()
        reports = self.lua.execute(r'''
          local science = require("research.science")
          local target = require("platform.target")
          return science.apply_family(fixture_rows, nil, {
            options={}, raw=fixture_raw, target=target, mods=fixture_mods,
          })
        ''')
        if isinstance(reports, tuple):
            reports = reports[0]
        expected = {
            stage["id"]: stage["science"]
            for family in self.facts["families"]
            for stage in (family["early"], family["continuation"])
        }
        for row in _plain(rows):
            self.assertEqual(expected[row["name"]], [ingredient[0] for ingredient in row["unit"]["ingredients"]])
        self.assertTrue(all(report["reason"] == "configured" for report in reports.values()))

        runtime = LuaRuntime(unpack_returned_tuples=True)
        runtime.globals().player_root = (ROOT / "source").as_posix()
        runtime.globals().mods = _lua_value(runtime, self.facts["required_mods"])
        runtime.execute(r'''
          package.path = player_root .. "/?.lua;" .. player_root .. "/?/init.lua"
          package.cpath = ""
          target = require("platform.target")
          target.id, target.factorio_version, target.minimum_base = "f210", "2.1", "2.1.23"
        ''')
        declared = _plain(runtime.execute('return require("research.catalogue").declared()'))
        for row in declared:
            self.assertEqual(row["id"] in set(self.expected_ids()), row.get("retain_unavailable_cap_right", False))
            self.assertEqual(row["id"] in set(self.expected_ids()), row.get("cancel_queued_when_unavailable", False))
        declared_by_id = {row["id"]: row for row in declared}
        expected_ids = self.expected_ids()
        self.assertEqual(expected_ids, [row["id"] for row in declared if row["id"] in set(expected_ids)])
        for family in self.facts["families"]:
            for stage in (family["early"], family["continuation"]):
                row = declared_by_id[stage["id"]]
                self.assertEqual(family["key"], row["family"])
                self.assertEqual(stage["level"], row["progression"])
                self.assertEqual(family["productivity_ceiling"], row["productivity_ceiling"])
                self.assertEqual([route["recipe"] for route in family["routes"]], row["productivity_recipes"])

        self.lua.globals().core_mods = self.active_mods()
        availability = self.lua.execute('return require("presentation.availability")')
        target = self.lua.eval('{id="f210", factorio_version="2.1", minimum_base="2.1.23", recipe_productivity=true}')
        empty_force = self.lua.execute(r'''
          local technologies = setmetatable({}, {
            __pairs=function() error("availability scanned force") end,
            __newindex=function() error("availability mutated force") end,
          })
          return {technologies=technologies}
        ''')
        effective = _lua_value(self.lua, {family: {"enabled": True} for family in self.facts["visible_material_streams"]})
        omitted = _plain(availability["rows"](self.lua.globals().core_mods, target, empty_force, "material", effective))
        self.assertEqual(self.facts["withheld_families"], [row["family"] for row in omitted])
        self.assertTrue(all(row["reason"] == "not-available-in-bob-core-profile" for row in omitted))
        asset_mods = dict(self.facts["required_mods"])
        asset_mods.update({"Krastorio2Assets": "2.1.0", "k2so-assets": "1.0.7"})
        self.assertEqual(omitted, _plain(availability["rows"](
            _lua_value(self.lua, asset_mods), target, empty_force, "material", effective
        )))
        angel_mods = dict(self.facts["required_mods"])
        angel_mods["angelssmelting"] = "present"
        self.assertEqual(0, len(availability["rows"](
            _lua_value(self.lua, angel_mods), target, empty_force, "material", effective
        )))
        effective["research_material_brass"]["enabled"] = False
        suppressed = _plain(availability["rows"](self.lua.globals().core_mods, target, empty_force, "brass", effective))
        self.assertEqual(0, len(suppressed))
        present = self.lua.execute('return {technologies={["recipe-prod-research_material_brass-1"]={valid=true}}}')
        self.assertEqual(0, len(availability["rows"](self.lua.globals().core_mods, target, present, "brass", _lua_value(self.lua, {"research_material_brass": {"enabled": True}}))))

        lua = LuaRuntime(unpack_returned_tuples=True)
        lua.globals().player_root = (ROOT / "source").as_posix()
        lua.globals().mods = _lua_value(lua, self.facts["required_mods"])
        lua.globals().fixture_raw = _lua_value(lua, _plain(raw))
        values = _plain(self.values())
        values["options"] = {}
        for family, (_, _, base, step, time, effect) in PRODUCTS.items():
            values["streams"][family] = {
                "enabled": True, "base_cost": base, "linear_increment": step,
                "growth_factor": 1, "max_level": 0, "research_time": time, "effect_percent": effect * 100,
            }
        lua.globals().fixture_values = _lua_value(lua, values)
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
          package.loaded["compatibility.modern_catalogue"] = nil
          package.preload["research.settings"] = function() return {resolve=function() return fixture_values end, default_value=function() return nil end} end
          package.preload["research.productivity"] = function()
            return {cost=require("research.cost").cost, gears=function()
              return {type="technology", name="fixture-gears",
                unit={time=1, ingredients={{"automation-science-pack", 1}}}}
            end}
          end
          local generator = require("research.generator")
          generator.install = function(rows, stage)
            stage.installs = (stage.installs or 0) + 1
            stage.installed = rows
          end
          package.preload["compatibility.modern_catalogue"] = function()
            local catalogue = assert(loadfile(player_root.."/compatibility/modern_catalogue.lua"))()
            return {bob_angel_f210_profile=require("compatibility.bob_angel_f210_profile").select,
              science_names=catalogue.science_names, science_ingredients=catalogue.science_ingredients,
              is_k2_base=function() return false end, is_k2so=function() return false end,
              is_f200_non_k2_space_exploration=function() return false end,
              retains_bob_native_continuations=function() return false end,
              native_owner_fallbacks=function() return {} end,
              continuations=function() return {{id="worker-robots-storage-4",family="worker-robots-storage",defaults={
                enabled=true,base_cost=200,effect_percent=1,growth_factor=1.5,
                linear_increment=0,max_level=0,research_time=60}}} end,
              select=function() return {
                bob_angel=false, definitions={}, continuations={}, exact_product_target_families={},
              } end}
          end
          package.preload["research.modern"] = function()
            -- Test the real constructor for the independent board holders.
            local construct_board = assert(loadfile(player_root.."/research/modern.lua"))().technology
            return {preflight_recipe_patches=function() end, preflight_native_owner_patches=function() return {} end,
              native_owner_product_targets=function() return {} end, preflight_collected_native_owner_targets=function() end,
              technologies=function() return {} end, technology=construct_board,
              apply_weapon_speed_overlap=function() end,
              continuation=function(definition, values)
                assert(definition.id=="worker-robots-storage-4"
                  and values.streams["worker-robots-storage"].effect_percent==1)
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
        installed = _plain(lua.globals().data["installed"])
        self.assertEqual(lua.globals().data["installs"], 1)
        self.assertEqual(next(row for row in installed if row["name"] == "mir-worker-storage-preservation-4"),
                         expected_private_worker_row("automation-science-pack"))
        emitted = {row["name"] for row in installed}
        self.assertTrue(set(self.expected_ids()) <= emitted)
        credit = next(row for row in installed if row["name"] == "mir-worker-storage-provider-credit-4")
        self.assertEqual(credit, expected_provider_credit_row())
        for row in installed:
            if row["name"] in OFFER_IDS:
                self.assertTrue(row["hidden"])
                self.assertFalse(row["enabled"])
                self.assertFalse(row["visible_when_disabled"])
                self.assertEqual("infinite", row["max_level"])
                self.assertEqual({}, row["effects"])
        self.assertEqual(emitted, set(self.expected_ids()) | OFFER_IDS | {
            "fixture-gears", "mir-worker-storage-preservation-4", "mir-worker-storage-provider-credit-4",
        })
        lua.execute(r'''
          data.installed = nil
          fixture_raw.recipe["test-material-return"] = {
            ingredients={{name="bob-bronze-alloy",amount=1}},
            results={{name="copper-plate",amount=1}},
            enabled=false,hidden=true,allow_productivity=false,
          }
          package.loaded["data-final-fixes"] = nil
          local ok, message = pcall(require, "data-final-fixes")
          assert(ok,tostring(message))
          local held = 0
          for _, row in ipairs(data.installed) do
            if row.name=="recipe-prod-research_material_bronze-1" or row.name=="recipe-prod-research_material_bronze-4" then
              assert(row.enabled==false and #row.effects==1 and row.effects[1].recipe=="bob-bronze-alloy"
                and row.effects[1].change==.02)
              held=held+1
            end
          end
          assert(held==2,"Both unavailable identities and their earned native effects must survive")
        ''')


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lua-runtime-dir", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.lua_runtime_dir.resolve(strict=True)))
    from lupa.lua52 import LuaRuntime

    result = unittest.TextTestRunner(verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(BobCoreMaterialTests)
    )
    sys.exit(0 if result.wasSuccessful() else 1)
