"""Complete Bob/Angel default publication against independent native references."""
import argparse
from copy import deepcopy
from generator_world import complete_native_chain_subset
import hashlib
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import recover_modern_catalogue as catalogue
from bob_electronics_oracle import PRODUCTS
from catalogue_presentation import expected_base_presentation_rows, expected_setting_presentation
from lua_table_values import from_lua as _plain, to_lua as _lua_value
from native_credit_oracle import NATIVE_CREDIT_DEFAULT_SCALAR, NATIVE_CREDIT_DESCRIPTORS, NATIVE_FAMILY_RECIPES, native_credit_carrier_rows, legacy_cannon_credit_rows, legacy_module_credit_rows, verified_public_rows
from worker_storage_recovery_fixture import expected_private_worker_row, expected_provider_credit_row

SETTINGS_INTENT = ROOT / "spec/inventory/bob-angel-f200-intent-r03.json"
SETTINGS_INTENT_SHA256 = "1D200906E8996F4049009EE6761E73C88FFC70824BC838496786A32EF927207C"
GROWTH_MAXIMUM = 1000


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def canonical_row_sha256(row):
    text = json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"
    return hashlib.sha256(text.encode("utf-8")).hexdigest().upper()


def expected_dormant_boards():
    # This legacy F200 Base profile lacks the qualified combined Space Age
    # route. It retains dormant identities without offering productivity.
    rows = {}
    for family, (recipe, owner, base, step, time, _) in PRODUCTS.items():
        name = f"recipe-prod-{family}-1"
        packs = ["automation-science-pack", "logistic-science-pack"]
        if owner == "bob-advanced-processing-unit":
            packs += ["chemical-science-pack", "production-science-pack"]
        rows[name] = {
            "type": "technology", "name": name, "level": 1, "max_level": "infinite",
            "upgrade": True, "enabled": False, "hidden": True, "visible_when_disabled": False,
            "order": f"p[{family}]", "effects": {}, "prerequisites": packs,
            "localised_name": ["", ["description.productivity-bonus"], ": ", [f"item-name.{recipe}"]],
            "localised_description": ["technology-description.more-infinite-research.recipe_productivity"],
            "unit": {
                "count_formula": f"{base}+{step}*(L-1)", "time": time,
                "ingredients": [[pack, 1] for pack in packs],
            },
            "icons": [
                {"icon": "__base__/graphics/icons/advanced-circuit.png", "icon_size": 64},
                {"icon": "__core__/graphics/icons/technology/constants/constant-recipe-productivity.png",
                 "icon_size": 128, "scale": .5, "shift": [50, 50], "floating": True},
            ],
        }
    return rows


def expected_dormant_board_settings():
    rows = []
    for family, (recipe, _, base, step, time, effect) in PRODUCTS.items():
        label = ["", ["description.productivity-bonus"], ": ", [f"item-name.{recipe}"]]
        settings = (
            ("enable", "bool-setting", True, None, None),
            ("cost-base", "int-setting", base, 1, 2**31 - 1),
            ("cost-linear-increment", "int-setting", step, 0, 2**31 - 1),
            ("cost-growth", "double-setting", 1, 1, GROWTH_MAXIMUM),
            ("max-level", "int-setting", 0, 0, 2**31 - 1),
            ("research-time", "int-setting", time, 0, 2**31 - 1),
            ("effect-per-level", "double-setting", effect * 100, .01, 1_000_000),
        )
        for index, (field, kind, default, minimum, maximum) in enumerate(settings):
            row = {
                "type": kind, "name": f"ips-{field}-{family}", "setting_type": "startup",
                "hidden": True, "default_value": default,
                "localised_name": [f"mod-setting-name.ips-{field}-stream", label],
                "localised_description": [f"mod-setting-description.ips-{field}-stream", label],
                "order": f"b-100-bob-electronics-productivity-{family}-{index}",
            }
            if minimum is not None:
                row.update(minimum_value=minimum, maximum_value=maximum)
            rows.append(row)
    return rows


class BobAngelCatalogueTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = json.loads((ROOT / "tests/fixtures/bob-angel-f200-catalogue-inputs.json").read_text())
        for name in ("published_oracle", "reviewed_intent"):
            record = cls.inputs[name]
            if sha256(ROOT / record["path"]) != record["sha256"]:
                raise AssertionError(f"independent Bob/Angel {name} changed")
        source = cls.inputs["source"]
        if (ROOT / source["path"]).is_file():
            if sha256(ROOT / source["path"]) != source["sha256"]:
                raise AssertionError("local native Bob/Angel input changed")
            native = json.loads((ROOT / source["path"]).read_text())
            # Every portable field is an actual native field. The subset is
            # developer custody, never the player catalogue or test output.
            for kind, rows in cls.inputs["raw"].items():
                for name, fields in rows.items():
                    for field, value in fields.items():
                        if native.get(kind, {}).get(name, {}).get(field) != value:
                            raise AssertionError(f"native input drifted: {kind}/{name}/{field}")
        profile = catalogue._inventory_profile(json.loads(
            (ROOT / cls.inputs["published_oracle"]["path"]).read_text()), "bob-angel-f200")
        cls.expected_data = catalogue._overlay_domain({}, catalogue._intended_domain(profile, "data"), "data")
        cls.expected_settings = catalogue._overlay_domain({}, catalogue._intended_domain(profile, "settings"), "settings")
        reviewed = catalogue._reviewed_differences(ROOT / cls.inputs["reviewed_intent"]["path"], "bob-angel-f200")
        if sha256(SETTINGS_INTENT) != SETTINGS_INTENT_SHA256:
            raise AssertionError("predeclared Bob/Angel growth-cap intent changed")
        r03 = catalogue._reviewed_differences(SETTINGS_INTENT, "bob-angel-f200")
        r03_data = [row for row in r03 if row["domain"] == "data"]
        settings_review = [row for row in r03 if row["domain"] == "settings"]
        if not catalogue._same(reviewed, r03_data):
            raise AssertionError("Bob/Angel r03 changed the retained r02 data dispositions")
        expected_growth_names = {
            name for name, row in cls.expected_settings["double-setting"].items()
            if name.startswith(("ips-cost-growth-", "mir-cost-growth-"))
        }
        if len(settings_review) != 121 or {row["name"] for row in settings_review} != expected_growth_names:
            raise AssertionError("Bob/Angel r03 growth-cap intent does not replace every and only named growth setting")
        for row in settings_review:
            before = cls.expected_settings[row["type"]][row["name"]]
            minimum = 1 if row["name"].startswith("ips-cost-growth-") else 0
            expected = deepcopy(before)
            expected["maximum_value"] = GROWTH_MAXIMUM
            if (row["type"] != "double-setting" or before.get("type") != "double-setting"
                    or before.get("setting_type") != "startup" or before.get("minimum_value") != minimum
                    or "maximum_value" in before
                    or canonical_row_sha256(before) != row.get("independent_before_sha256")
                    or not catalogue._same(expected, row["expected_candidate"])):
                raise AssertionError("Bob/Angel r03 growth-cap record is not an exact independent replacement: " + row["name"])
        catalogue._apply_reviewed(cls.expected_settings, settings_review, "settings")
        for rows in cls.expected_settings.values():
            for name, captured in rows.items():
                rows[name] = expected_setting_presentation(captured)
        # Derive every dormant carrier from the published public rows and
        # captured recipes, independently of candidate or player code.
        public_review = [row for row in reviewed if not row["name"].startswith("mir-native-credit-")]
        catalogue._apply_reviewed(cls.expected_data, public_review, "data")
        cls.expected_data["technology"] = expected_base_presentation_rows(cls.expected_data["technology"])
        # r02 remains an immutable twenty-carrier historical intent. Verify
        # it separately before adding the independently derived family pairs.
        original_credits = native_credit_carrier_rows(
            cls.expected_data["technology"], cls.inputs["raw"]["recipe"], family_recipes={})
        credits = native_credit_carrier_rows(cls.expected_data["technology"], cls.inputs["raw"]["recipe"])
        credit_review = {row["name"]: row["expected_candidate"] for row in reviewed
                         if row["name"].startswith("mir-native-credit-")}
        if len(reviewed) != 27 or len(public_review) != 7 or len(original_credits) != 20:
            raise AssertionError("Bob/Angel intent requires seven public dispositions and twenty exact dormant carriers")
        # Historical r02 intent precedes the independently justified map-price
        # correction. Prove that it is the only projected difference before
        # comparing every retained historical field.
        historical_credits = deepcopy(original_credits)
        for row in historical_credits.values():
            if row.pop("ignore_tech_cost_multiplier", None) is not True:
                raise AssertionError("current native credit carrier lacks the reviewed map-price exemption")
        if not catalogue._same(credit_review, historical_credits):
            raise AssertionError("Bob/Angel native comparison credit descriptors differ from independent published routes")
        for family, main_id, recipe in NATIVE_CREDIT_DESCRIPTORS:
            if main_id in cls.expected_data["technology"] and recipe in cls.inputs["raw"]["recipe"]:
                setting = cls.expected_settings["double-setting"]["ips-effect-per-level-" + family]
                if setting["default_value"] != 100 * NATIVE_CREDIT_DEFAULT_SCALAR:
                    raise AssertionError("Credit scalar lacks its independent captured setting default: " + family)
        cls.expected_complete_data = deepcopy(cls.expected_data)
        catalogue._apply_reviewed(cls.expected_complete_data, reviewed, "data")
        cls.expected_complete_data["technology"].update(credits)
        cls.expected_complete_data["technology"].update(legacy_module_credit_rows(cls.inputs["raw"]["recipe"]))
        cls.expected_complete_data["technology"].update(legacy_cannon_credit_rows(cls.expected_data["technology"]))
        families = {}
        fixed_credits = {}
        for family in NATIVE_FAMILY_RECIPES:
            main = cls.expected_data["technology"].get("recipe-prod-" + family + "-1")
            if main:
                families[family] = sorted([
                    {"recipe": effect["recipe"], "change": effect["change"]}
                    for effect in main["effects"] if effect["type"] == "change-recipe-productivity"
                ], key=lambda row: row["recipe"])
        # This independent oracle already identifies the published fixed
        # carrier rows and the raw recipe world.  The private construction
        # map records precisely the rows data-final-fixes emits; it is not
        # runtime credit history or a candidate-derived observation.
        for _family, main_id, recipe in NATIVE_CREDIT_DESCRIPTORS:
            if main_id in cls.expected_data["technology"] and recipe in cls.inputs["raw"]["recipe"]:
                fixed_credits[recipe] = NATIVE_CREDIT_DEFAULT_SCALAR
        expected_routes = {}
        for family, level in (("braking-force", 8), ("inserter-capacity-bonus", 8),
                              ("laser-shooting-speed", 8), ("research-speed", 7),
                              ("weapon-shooting-speed", 7), ("worker-robots-storage", 4)):
            predecessor = f"{family}-{level - 1}"
            expected_routes[family] = {"technology": f"{family}-{level}", "level": level,
                "predecessor": predecessor, "owned": True,
                "finite": [{"name": f"{family}-{native}", "max_level": native}
                           for native in range(1, level)]}
        cls.expected_complete_data["mod-data"] = {"more-infinite-research-native-adoptions": {
            "type": "mod-data", "name": "more-infinite-research-native-adoptions",
            "data": {"schema": 2, "owners": {}, "withheld": {}, "credits": families,
                     "continuations": expected_routes,
                     "fixed_credits": fixed_credits},
        }}
        cls.mods = {row["name"]: row["version"] for row in json.loads(
            (ROOT / "tests/profiles/bob-angel-f200-2077.json").read_text())["mods"] if row["enabled"]}

    def stage(self, raw=None, startup=None, expect_failure=False):
        lua = LuaRuntime(unpack_returned_tuples=True)
        lua.globals().player_root = (ROOT / "source").as_posix()
        lua.globals().mods = _lua_value(lua, self.mods)
        raw = complete_native_chain_subset(deepcopy(self.inputs["raw"] if raw is None else raw), "f200")
        for name, recipe in raw["recipe"].items():
            recipe.setdefault("type", "recipe")
            recipe.setdefault("name", name)
        lua.globals().captured_raw = _lua_value(lua, raw)
        lua.globals().captured_startup = _lua_value(lua, {} if startup is None else startup)
        lua.globals().expect_failure = expect_failure
        lua.execute(r'''
          package.path = player_root .. "/?.lua;" .. player_root .. "/?/init.lua"; package.cpath = ""
          local target = require("platform.target")
          target.id, target.factorio_version, target.minimum_base = "f200", "2.0", "2.0.77"
          target.distribution_version, target.cargo_research = "5.0.20000", false
          target.recipe_probability, target.receiver_limits, target.productivity_ignores_stats = "probability", false, true
          settings = {startup=captured_startup}; helpers={}; log=function()end
          emitted={}; publications=0; data={raw=captured_raw}
          data.raw["ammo-category"] = data.raw["ammo-category"] or { ["cannon-shell"] = {} }
          data.raw["ammo-category"]["cannon-shell"] = data.raw["ammo-category"]["cannon-shell"] or {}
          function data:extend(rows)
            publications=publications+1
            for _,row in ipairs(rows)do
              self.raw[row.type]=self.raw[row.type] or {}
              assert(self.raw[row.type][row.name]==nil,"duplicate "..row.name)
              self.raw[row.type][row.name]=row
              emitted[row.type]=emitted[row.type] or {};emitted[row.type][row.name]=row
            end
          end
          local ok, failure = pcall(function()
            assert(loadfile(player_root.."/data.lua"))()
            data_publications = publications
            assert(loadfile(player_root.."/data-final-fixes.lua"))()
          end)
          stage_ok, stage_failure = ok, failure
          if not ok and not expect_failure then error(failure, 0) end
        ''')
        return lua

    def assert_foreign_input_unchanged(self, lua, raw):
        actual = _plain(lua, lua.globals().data.raw)
        raw = _plain(lua, _lua_value(lua, complete_native_chain_subset(deepcopy(raw), "f200")))
        for kind, rows in raw.items():
            for name, row in rows.items():
                row = deepcopy(row)
                if kind == "recipe":
                    row.setdefault("type", "recipe")
                    row.setdefault("name", name)
                self.assertTrue(catalogue._same(row, actual[kind][name]), f"foreign {kind}/{name} changed")

    def test_complete_native_definitions_and_foreign_inputs(self):
        lua = self.stage()
        emitted = _plain(lua, lua.globals().emitted)
        complete = deepcopy(self.expected_complete_data)
        worker_holders = {
            "mir-worker-storage-preservation-4": expected_private_worker_row("automation-science-pack"),
            "mir-worker-storage-provider-credit-4": expected_provider_credit_row(),
        }
        board_holders = expected_dormant_boards()
        self.assertEqual(len(board_holders), 4)
        complete["technology"].update(worker_holders)
        complete["technology"].update(board_holders)
        self.assertTrue(catalogue._same(complete, emitted),
                        f"complete native output: {catalogue._changed_paths(complete, emitted)}")
        expected = deepcopy(self.expected_data)
        self.assertEqual(len(expected["technology"]), 67)
        public = verified_public_rows(
            {name: row for name, row in emitted["technology"].items()
             if name not in worker_holders and name not in board_holders},
            self.inputs["raw"]["recipe"].keys()
        )
        self.assertEqual(set(public), set(expected["technology"]))
        for name, row in expected["technology"].items():
            found = public[name]
            self.assertTrue(catalogue._same(row, found), f"{name}: {catalogue._changed_paths(row, found)}")
        # Neither the ordinary adapter nor material emission may mutate the
        # source recipe/technology/item/lab tables used for this construction.
        self.assert_foreign_input_unchanged(lua, self.inputs["raw"])
        self.assertEqual(lua.globals().publications, 2)  # shortcut, one complete technology publication
        declared = _plain(lua, lua.execute('return require("research.catalogue").declared()'))
        self.assertEqual({row["id"] for row in declared}, set(expected["technology"]))

    def test_disabled_named_water_gate_refuses_enabled_routes_before_publication(self):
        raw = deepcopy(self.inputs["raw"])
        raw["technology"]["angels-water-treatment"]["enabled"] = False
        lua = self.stage(raw=raw, expect_failure=True)
        self.assertFalse(lua.globals().stage_ok)
        self.assertIn("disabled required prerequisite angels-water-treatment", lua.globals().stage_failure)
        # The initial data stage has already emitted MIR's shortcut. The
        # admission check must add no later publication or Bob/Angel research.
        self.assertEqual(lua.globals().publications, lua.globals().data_publications)
        self.assertNotIn("recipe-prod-research_bullets-1",
                         _plain(lua, lua.globals().emitted).get("technology", {}))
        self.assert_foreign_input_unchanged(lua, raw)

        # The published independent rows name exactly which forward streams
        # use the gate. With all of those streams intentionally disabled, the
        # same foreign fact cannot suppress unrelated publication.
        startup = {}
        gated_rows = {
            name for name, row in self.expected_data["technology"].items()
            if "angels-water-treatment" in row.get("prerequisites", [])
        }
        self.assertIn("recipe-prod-research_bullets-1", gated_rows)
        for name in gated_rows:
            self.assertTrue(name.startswith("recipe-prod-") and name.endswith("-1"), name)
            startup["ips-enable-" + name[len("recipe-prod-"):-2]] = {"value": False}
        lua = self.stage(raw=raw, startup=startup)
        emitted = _plain(lua, lua.globals().emitted)
        self.assertEqual(lua.globals().publications, 2)
        for name in gated_rows:
            self.assertFalse(emitted["technology"][name]["enabled"], name)
        self.assert_foreign_input_unchanged(lua, raw)

    def test_875_published_settings_and_28_dormant_board_controls(self):
        lua = self.stage()
        rows = _plain(lua, lua.execute('return require("research.settings").prototypes()'))
        actual = {}
        for row in rows:
            actual.setdefault(row["type"], {})[row["name"]] = row
        expected = deepcopy(self.expected_settings)
        self.assertEqual(sum(len(rows) for rows in expected.values()), 875)
        dormant_settings = expected_dormant_board_settings()
        self.assertEqual(len(dormant_settings), 28)
        for row in dormant_settings:
            self.assertNotIn(row["name"], expected[row["type"]])
            expected[row["type"]][row["name"]] = row
        self.assertEqual(set(actual), set(expected))
        for kind, rows in expected.items():
            self.assertEqual(set(actual[kind]), set(rows))
            for name, row in rows.items():
                self.assertTrue(catalogue._same(row, actual[kind][name]),
                                f"{kind}/{name}: {catalogue._changed_paths(row, actual[kind][name])}")

    def test_dormant_credit_oracle_retains_excluded_routes_and_rejects_conflicting_effects(self):
        rows = deepcopy(self.expected_data["technology"])
        recipes = self.inputs["raw"]["recipe"]
        name = "recipe-prod-research_lubricant_productivity-1"
        self.assertFalse(any(effect.get("recipe") == "lubricant" for effect in rows[name]["effects"]))
        dormant = native_credit_carrier_rows(rows, recipes)
        for direction in ("positive", "negative"):
            row = dormant["mir-native-credit-research_lubricant_productivity-lubricant-" + direction]
            self.assertFalse(row["enabled"])
            self.assertTrue(row["hidden"])
        wrong = {"type": "change-recipe-productivity", "recipe": "lubricant", "change": 0.2}
        rows[name]["effects"].append(wrong)
        with self.assertRaisesRegex(AssertionError, "conflicting captured default route"):
            native_credit_carrier_rows(rows, recipes)
        wrong["change"] = NATIVE_CREDIT_DEFAULT_SCALAR
        rows[name]["effects"].append(deepcopy(wrong))
        with self.assertRaisesRegex(AssertionError, "conflicting captured default route"):
            native_credit_carrier_rows(rows, recipes)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lua-runtime-dir", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.lua_runtime_dir.resolve(strict=True)))
    from lupa.lua52 import LuaRuntime
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(BobAngelCatalogueTests))
    sys.exit(0 if result.wasSuccessful() else 1)
