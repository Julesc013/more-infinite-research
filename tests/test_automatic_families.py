"""Independent controls for historical F200 manufacturing research and its admission."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
from historical_sources import read_captured_settings, read_published_source
from repository_paths import reference_path
import sys
import unittest

from native_credit_oracle import verified_public_rows
from worker_storage_recovery_fixture import expected_private_worker_row
from test_generator import expected_worker_default_split_rows


ROOT = Path(__file__).resolve().parents[1]
FACTS_PATH = ROOT / "tests/fixtures/automatic-families-f200-captured-facts.json"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def _lua_value(lua, value):
    if isinstance(value, dict):
        result = lua.table()
        for key, nested in value.items():
            result[key] = _lua_value(lua, nested)
        return result
    if isinstance(value, list):
        result = lua.table()
        for index, nested in enumerate(value, start=1):
            result[index] = _lua_value(lua, nested)
        return result
    return value


def _plain(value):
    if not hasattr(value, "items"):
        return value
    values = dict(value.items())
    if values and set(values) == set(range(1, len(values) + 1)):
        return [_plain(values[index]) for index in range(1, len(values) + 1)]
    return {key: _plain(nested) for key, nested in values.items()}


def _load_generator_harness():
    """Use the existing complete data-final host world, not a name-only mock."""
    path = ROOT / "tests/test_generator.py"
    spec = importlib.util.spec_from_file_location("_automatic_family_generator_harness", path)
    if spec is None or spec.loader is None:
        raise AssertionError("cannot load the MIR5 Generator host harness")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.build_generator_world(
        LuaRuntime, source_root=ROOT / "source",
        science_sources=module.SCIENCE_SOURCE_ORACLE["profiles"],
        material_native=module.K2SO_MATERIAL_NATIVE,
    )


class AutomaticFamilyNonEmissionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.facts = json.loads(FACTS_PATH.read_text(encoding="utf-8"))
        if cls.facts.get("kind") != "mir5-f200-automatic-family-non-emission-facts":
            raise AssertionError("automatic-family captured-fact fixture kind drifted")
        if cls.facts["target"] != {
            "id": "f200", "factorio_version": "2.0", "minimum_base": "2.0.77"
        }:
            raise AssertionError("automatic-family facts no longer name F200 Base 2.0.77")

        for group, paths in (
            ("observer_fixture", (("info_path", "info_sha256"), ("settings_path", "settings_sha256"))),
            ("historical_source_evidence", (
                ("streams_path", "streams_sha256"),
                ("providers_path", "providers_sha256"),
                ("matcher_path", "matcher_sha256"),
                ("historical_settings_path", "historical_settings_sha256"),
            )),
            ("historical_fixture_only_evidence", (("create_path", "create_sha256"), ("load_path", "load_sha256"))),
        ):
            record = cls.facts[group]
            for path_key, hash_key in paths:
                if group == "observer_fixture":
                    path = reference_path(record[path_key])
                    if _sha256(path) != record[hash_key]:
                        raise AssertionError(f"automatic-family source evidence changed: {path}")
                elif path_key == "historical_settings_path":
                    read_captured_settings(ROOT, record[path_key], record[hash_key])
                else:
                    read_published_source(ROOT, record[path_key], record[hash_key])

        profile = reference_path(cls.facts["profile"])
        if _sha256(profile) != cls.facts["profile_sha256"]:
            raise AssertionError("automatic-family profile selection changed")
        parsed_profile = json.loads(profile.read_text(encoding="utf-8"))
        if (parsed_profile.get("target") != "f200"
                or parsed_profile.get("engine", {}).get("version") != "2.0.77"):
            raise AssertionError("automatic-family profile no longer selects F200 Base 2.0.77")

        absent = cls.facts["published_raw"]["absent_generated_ids"]
        if absent != [
            "mir-auto-prod-manufacturing-assembling-machine-1",
            "mir-auto-prod-manufacturing-lab-1",
        ]:
            raise AssertionError("automatic-family non-emission identities drifted")
        routes = cls.facts["native_routes"]
        if [route["recipe"] for route in routes] != [
            "assembling-machine-1", "assembling-machine-2", "assembling-machine-3", "lab"
        ]:
            raise AssertionError("automatic-family native route scope drifted")
        if any(route["allow_productivity"] != "omitted" for route in routes):
            raise AssertionError("automatic-family disposition requires omitted native productivity permission")

    @staticmethod
    def _verify_raw_routes(raw, facts):
        for route in facts["native_routes"]:
            item = raw.get("item", {}).get(route["item"])
            recipe = raw.get("recipe", {}).get(route["recipe"])
            entity = raw.get(route["entity_type"], {}).get(route["place_result"])
            if (not isinstance(item, dict) or item.get("icon") != route["item_icon"]
                    or item.get("place_result") != route["place_result"]
                    or not isinstance(entity, dict)):
                raise AssertionError(f"automatic-family item/entity fact drifted: {route['item']}")
            if (not isinstance(recipe, dict) or recipe.get("enabled") is not route["enabled"]
                    or recipe.get("hidden") is not None
                    or recipe.get("allow_productivity") is not None
                    or recipe.get("maximum_productivity") is not None
                    or recipe.get("ingredients") != route["ingredients"]
                    or recipe.get("results") != route["results"]):
                raise AssertionError(f"automatic-family recipe fact drifted: {route['recipe']}")

    @staticmethod
    def _verify_published_settings(raw, facts):
        settings = raw.get("bool-setting", {})
        for name, value in facts["observer_fixture"]["resolved_startup_defaults"].items():
            if name in settings:
                actual = settings[name].get("default_value")
            else:
                actual = raw.get("string-setting", {}).get(name, {}).get("default_value")
            if actual != value:
                raise AssertionError(f"automatic-family observer setting drifted: {name}")

    def test_portable_disposition_pins_old_explicit_gate_and_fixture_only_history(self):
        evidence = self.facts["historical_source_evidence"]
        matcher = read_published_source(ROOT, evidence["matcher_path"], evidence["matcher_sha256"]).decode("utf-8")
        self.assertIn(evidence["matcher_required_literal"], matcher)

        streams = read_published_source(ROOT, evidence["streams_path"], evidence["streams_sha256"]).decode("utf-8")
        providers = read_published_source(ROOT, evidence["providers_path"], evidence["providers_sha256"]).decode("utf-8")
        settings = read_captured_settings(
            ROOT, evidence["historical_settings_path"], evidence["historical_settings_sha256"]
        ).decode("utf-8")
        for family in ("research_auto_assembling_machine", "research_auto_lab"):
            self.assertIn(family, streams)
            self.assertIn(family, providers)
            self.assertIn(family, settings)

        history = self.facts["historical_fixture_only_evidence"]
        for key in ("create_path", "load_path"):
            text = read_published_source(ROOT, history[key], history[key.replace("_path", "_sha256")]).decode("utf-8")
            self.assertIn(history["emitted_identity"], text)
            self.assertIn(history["fixture_recipe"], text)
            self.assertIn(history["withheld_family_log"], text)
        self.assertEqual(
            self.facts["disposition"]["f200_base"], "withhold-both-automatic-identities"
        )

    def test_local_matched_capture_proves_opt_in_and_no_generated_auto_ids_when_present(self):
        upstream_info = self.facts["upstream_raw"]
        published_info = self.facts["published_raw"]
        upstream_path = ROOT / upstream_info["path"]
        published_path = ROOT / published_info["path"]
        if not (upstream_path.is_file() and published_path.is_file()):
            self.skipTest("developer-custody raw captures are optional; portable facts remain checked")
        self.assertEqual(_sha256(upstream_path), upstream_info["sha256"])
        self.assertEqual(_sha256(published_path), published_info["sha256"])
        upstream = json.loads(upstream_path.read_text(encoding="utf-8"))
        published = json.loads(published_path.read_text(encoding="utf-8"))
        self._verify_raw_routes(upstream, self.facts)
        self._verify_raw_routes(published, self.facts)

        emitted = set(published.get("technology", {})) - set(upstream.get("technology", {}))
        self.assertEqual(len(emitted), published_info["generated_technology_count"])
        self.assertTrue(emitted, "matched published capture has no generated rows")
        self.assertTrue(emitted.isdisjoint(published_info["absent_generated_ids"]))

        settings_path = ROOT / published_info["settings_path"]
        if settings_path.is_file():
            self.assertEqual(_sha256(settings_path), published_info["settings_sha256"])
            self._verify_published_settings(json.loads(settings_path.read_text(encoding="utf-8")), self.facts)

    def test_full_f200_data_final_pipeline_keeps_opt_in_but_does_not_emit_automatic_ids(self):
        lua = _load_generator_harness()
        lua.globals().automatic_facts = _lua_value(lua, self.facts)
        lua.execute(r'''
          local target = require("platform.target")
          target.id, target.factorio_version, target.minimum_base = "f200", "2.0", "2.0.77"
          target.distribution_version, target.cargo_research = "5.0.20000", false
          target.recipe_probability, target.receiver_limits = "probability", false
          target.productivity_ignores_stats = true
          package.loaded["research.settings"] = nil
          config = require("research.settings")

          local startup = defaults()
          for name, value in pairs(automatic_facts.observer_fixture.resolved_startup_defaults) do
            assert(startup[name] ~= nil, "missing retained automatic setting " .. name)
            startup[name].value = value
          end
          local values = config.resolve(startup)
          assert(values.options["mir-automatic-create-research"] == true)
          assert(values.options["mir-automatic-require-reviewed-data"] == false)
          assert(values.options["mir-automatic-productivity-action"] == "apply")
          assert(values.options["mir-automatic-compiler-mode"] == "safe-attach")

          mods = {base = "2.0.77"}
          data = full_world(mods)
          for _, route in ipairs(automatic_facts.native_routes) do
            data.raw.item[route.item] = {icon=route.item_icon, place_result=route.place_result}
            data.raw.recipe[route.recipe] = {
              enabled=route.enabled, ingredients=route.ingredients, results=route.results
            }
            data.raw[route.entity_type] = data.raw[route.entity_type] or {}
            data.raw[route.entity_type][route.place_result] = {}
          end
          settings, helpers, log = {startup=startup}, nil, function() end
          assert(dofile(data_final_path) == nil)
          assert(data.writes == 1)
          local emitted = {}
          for _, row in ipairs(data.emitted) do emitted[row.name] = true end
          for _, name in ipairs(automatic_facts.published_raw.absent_generated_ids) do
            assert(not emitted[name], "unqualified automatic family emitted: " .. name)
          end
          for _, route in ipairs(automatic_facts.native_routes) do
            assert(data.raw.recipe[route.recipe].allow_productivity == nil,
              "Base route acquired a productivity permission: " .. route.recipe)
          end
        ''')
        emitted = {
            row["name"]: _plain(row)
            for row in lua.globals().data.emitted.values()
        }
        self.assertEqual(emitted.pop("mir-worker-storage-preservation-4"), expected_private_worker_row())
        canonical = expected_private_worker_row()
        canonical.update(name="worker-robots-storage-4", hidden=False)
        for field in ("enabled", "visible_when_disabled", "order"):
            canonical.pop(field)
        for name, expected in expected_worker_default_split_rows(canonical).items():
            if name in ("mir-worker-storage-head-4", "mir-worker-storage-provider-credit-4"):
                expected["prerequisites"] = {}  # Empty Lua array in this host view.
            self.assertEqual(emitted.pop(name), expected)
        public = verified_public_rows(
            emitted,
            {str(name) for name in lua.globals().data.raw.recipe.keys()},
        )
        self.assertEqual(len(public), self.facts["published_raw"]["generated_technology_count"])

    def test_lab_manufacturing_keeps_the_published_identity_in_an_eligible_opt_in(self):
        # Observed in MIR 4.7.20003 with Total Productivity 2.0.5 on Base 2.0.77.
        # Exact source data-raw SHA-256:
        # 0065C700700855CA804B059CBFB791F550DF38BA30E21E0F1F5BDB0C041893C0.
        lua = _load_generator_harness()
        lua.execute(r'''
          local target = require("platform.target")
          target.id, target.factorio_version, target.minimum_base = "f200", "2.0", "2.0.77"
          target.distribution_version, target.cargo_research = "5.0.20000", false
          target.recipe_probability, target.receiver_limits = "probability", false
          package.loaded["research.settings"] = nil
          config = require("research.settings")

          local lab_id = "mir-auto-prod-manufacturing-lab-1"
          local assembler_id = "mir-auto-prod-manufacturing-assembling-machine-1"
          local science = {"automation-science-pack", "logistic-science-pack",
            "chemical-science-pack", "production-science-pack"}
          local function run(overrides, alter_world)
            mods = {base="2.0.77", Productivity="2.0.5"}
            local startup = defaults()
            for key, value in pairs(overrides) do startup[key].value = value end
            settings, data, helpers, log = {startup=startup}, full_world(mods), nil, function() end
            data.raw.item.lab = {place_result="lab"}
            data.raw.lab.lab = {inputs=science}
            data.raw.item["assembling-machine-1"] = {place_result="assembling-machine-1"}
            data.raw["assembling-machine"] = {["assembling-machine-1"]={}}
            for _, name in ipairs({"lab", "assembling-machine-1", "assembling-machine-2", "assembling-machine-3"}) do
              data.raw.recipe[name] = {type="recipe", name=name, enabled=false, allow_productivity=true,
                ingredients={{type="item", name="electronic-circuit", amount=10}},
                results={{type="item", name=name, amount=1}}}
            end
            if alter_world then alter_world(data.raw) end
            dofile(data_final_path)
            assert(data.writes == 1)
            local lab
            for _, row in ipairs(data.emitted) do
              assert(row.name ~= assembler_id, "the published closure withheld assembler manufacturing")
              if row.name == lab_id then assert(lab == nil); lab = row end
            end
            return lab
          end

          local opt_in = {["mir-automatic-create-research"]=true, ["mir-automatic-require-reviewed-data"]=false}
          local lab = assert(run(opt_in), "the published Lab manufacturing identity disappeared")
          assert(lab.type == "technology" and lab.level == 1 and lab.max_level == "infinite" and lab.upgrade)
          assert(lab.hidden ~= true and lab.enabled ~= false and lab.order == "p[research_auto_lab]")
          assert(lab.localised_name[1] == "" and lab.localised_name[2] == "Lab manufacturing productivity")
          assert(lab.localised_description[1] == "technology-description.more-infinite-research.recipe_productivity")
          assert(lab.unit.count_formula == "8000*2^(L-1)" and lab.unit.time == 60)
          assert(#lab.prerequisites == 4 and #lab.unit.ingredients == 4)
          for index, pack in ipairs(science) do
            assert(lab.prerequisites[index] == pack and lab.unit.ingredients[index][1] == pack
              and lab.unit.ingredients[index][2] == 1)
          end
          assert(#lab.effects == 1 and lab.effects[1].type == "change-recipe-productivity"
            and lab.effects[1].recipe == "lab" and lab.effects[1].change == .02)
          assert(lab.icons[1].icon == "__base__/graphics/icons/lab.png" and lab.icons[1].icon_size == 64)

          assert(run({["mir-automatic-compiler-mode"]="safe-generate"}), "legacy opt-in was lost")
          assert(run({}) == nil, "default controls created an experimental prototype")
          assert(run({["mir-automatic-create-research"]=true}) == nil, "reviewed data was still required")
          for _, action in ipairs({"preview", "disabled"}) do
            opt_in["mir-automatic-productivity-action"] = action
            assert(run(opt_in) == nil, "automatic action " .. action .. " created research")
          end
          opt_in["mir-automatic-productivity-action"] = nil
          assert(run(opt_in, function(raw) raw.recipe.lab.allow_productivity = false end) == nil)
          assert(run(opt_in, function(raw) raw.recipe.lab.results[1].ignored_by_productivity = 1 end) == nil)
          assert(run(opt_in, function(raw) raw.lab.lab = nil end) == nil)
          assert(run(opt_in, function(raw) raw.recipe.lab = nil end) == nil)
          assert(run(opt_in, function(raw) raw.lab.lab.inputs = {"automation-science-pack"} end) == nil)
          local foreign = {type="technology", name=lab_id}
          local ok, failure = pcall(run, opt_in, function(raw) raw.technology[lab_id] = foreign end)
          assert(not ok and tostring(failure):find("duplicate technology " .. lab_id, 1, true))
          assert(data.writes == 0 and data.raw.technology[lab_id] == foreign)

          local function declaration(creator)
            script = {active_mods=mods}
            prototypes = {technology={[lab_id]=lab}, get_history=function(kind, name)
              assert(kind == "technology" and name == lab_id)
              return {created=creator}
            end}
            package.loaded["runtime.catalogue"] = nil
            for _, row in ipairs(require("runtime.catalogue").declared()) do
              if row.id == lab_id then return row end
            end
          end
          local row = assert(declaration("more-infinite-research"))
          assert(row.family == "research_auto_lab" and row.ownership_kind == "authored_generated"
            and row.cap_setting == "ips-max-level-research_auto_lab")
          assert(declaration("another-mod") == nil, "MIR adopted a foreign prototype by name")
        ''')

    def test_factorio_21_historical_manufacturing_uses_its_named_recipe_and_science(self):
        lua = _load_generator_harness()
        lua.execute(r'''
          local target = require("platform.target")
          assert(target.id == "f210" and target.recipe_probability == "independent_probability")
          local lab_id = "mir-auto-prod-manufacturing-lab-1"
          local assembler_id = "mir-auto-prod-manufacturing-assembling-machine-1"
          local assembler = "assembling-machine-1"
          local science = {"automation-science-pack", "logistic-science-pack",
            "chemical-science-pack", "production-science-pack"}

          local function emitted_manufacturing(probability, alter_world)
            mods = {base="2.1.24", ["elevated-rails"]="2.1.24", ["recipe-tweaker"]="0.2.2", glib="0.2.3"}
            local startup = defaults()
            startup["mir-automatic-create-research"].value = true
            startup["mir-automatic-require-reviewed-data"].value = false
            settings, data, helpers, log = {startup=startup}, full_world(mods), nil, function() end
            for _, name in ipairs(science) do
              data.raw.item[name] = {type="item", name=name}
              data.raw.tool[name] = nil
            end
            data.raw.item.lab = {place_result="lab"}
            data.raw.lab.lab = {inputs=science}
            data.raw.recipe.lab = {type="recipe", name="lab", allow_productivity=true,
              ingredients={{type="item", name="electronic-circuit", amount=10}},
              results={{type="item", name="lab", amount=1, independent_probability=probability}}}
            data.raw.item[assembler] = {place_result=assembler}
            data.raw["assembling-machine"] = {[assembler]={}}
            data.raw.recipe[assembler] = {type="recipe", name=assembler, enabled=false, allow_productivity=true,
              ingredients={{type="item", name="electronic-circuit", amount=3},
                {type="item", name="iron-gear-wheel", amount=5}, {type="item", name="iron-plate", amount=9}},
              results={{type="item", name=assembler, amount=1}}}
            if alter_world then alter_world(data.raw, startup) end
            dofile(data_final_path)
            local found = {}
            for _, row in ipairs(data.emitted) do
              if row.name == lab_id or row.name == assembler_id then
                assert(found[row.name] == nil)
                found[row.name] = row
              end
            end
            return found
          end

          assert(emitted_manufacturing(1)[lab_id], "Factorio 2.1 science items must admit deterministic Lab research")
          local admitted = emitted_manufacturing(nil)
          assert(admitted[lab_id], "The omitted probability must admit deterministic Lab research")
          -- Published MIR 3.1.9 native data on 2.1.24 with Recipe Tweaker.
          -- Verified archive SHA-256 CE7E094588E773FDDCF6EB95310E030C5A7CE2C14E65B4B917B229514F635B17.
          local row = assert(admitted[assembler_id], "historical assembler manufacturing identity disappeared")
          assert(row.type == "technology" and row.level == 1 and row.upgrade and row.max_level == "infinite")
          assert(row.enabled ~= false and row.hidden ~= true and row.order == "p[research_auto_assembling_machine]")
          assert(row.localised_name[1] == "" and row.localised_name[2] == "Assembling machine manufacturing productivity")
          assert(row.icons[1].icon == "__base__/graphics/icons/assembling-machine-3.png" and row.icons[1].icon_size == 64)
          assert(row.unit.count_formula == "8000*2^(L-1)" and row.unit.time == 60)
          assert(#row.prerequisites == 4 and #row.unit.ingredients == 4)
          for index, pack in ipairs(science) do
            assert(row.prerequisites[index] == pack and row.unit.ingredients[index][1] == pack
              and row.unit.ingredients[index][2] == 1)
          end
          assert(#row.effects == 1 and row.effects[1].type == "change-recipe-productivity"
            and row.effects[1].recipe == assembler and row.effects[1].change == .02)

          local random_lab = emitted_manufacturing(0.5)
          assert(random_lab[lab_id] == nil and random_lab[assembler_id], "a random Lab recipe must affect only Lab research")
          local denied_assembler = emitted_manufacturing(nil, function(raw) raw.recipe[assembler].allow_productivity = false end)
          assert(denied_assembler[lab_id] and denied_assembler[assembler_id] == nil)
          assert(emitted_manufacturing(nil, function(raw) raw.item[assembler].place_result = "other" end)[assembler_id] == nil)
          assert(emitted_manufacturing(nil, function(raw, startup)
            startup["mir-automatic-create-research"].value = false
          end)[assembler_id] == nil)

          local function declaration(creator)
            script = {active_mods=mods}
            prototypes = {technology={[assembler_id]=row}, get_history=function(kind, name)
              assert(kind == "technology" and name == assembler_id)
              return {created=creator}
            end}
            package.loaded["runtime.catalogue"] = nil
            for _, candidate in ipairs(require("runtime.catalogue").declared()) do
              if candidate.id == assembler_id then return candidate end
            end
          end
          local owned = assert(declaration("more-infinite-research"))
          assert(owned.family == "research_auto_assembling_machine" and owned.ownership_kind == "authored_generated"
            and owned.cap_setting == "ips-max-level-research_auto_assembling_machine")
          assert(declaration("another-mod") == nil, "MIR adopted a foreign assembler prototype by name")
        ''')


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lua-runtime-dir", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.lua_runtime_dir.resolve(strict=True)))
    from lupa.lua52 import LuaRuntime
    result = unittest.TextTestRunner(verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(AutomaticFamilyNonEmissionTests)
    )
    sys.exit(0 if result.wasSuccessful() else 1)
