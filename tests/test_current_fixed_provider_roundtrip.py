"""Independent host preflight and phase selectors; no Factorio process."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests/fixtures/current-fixed-provider-roundtrip"
FACTS = ROOT / "tests/fixtures/competing-fixed-f200-sa-captured-facts.json"
NAME = "mir-fixture-f200-current-fixed-provider-roundtrip"
MIR = "5.0.20059"
ENGINE_SHA = "C9AC91D318BDBCCE5AFAAC30D48F4B71DC38AF257712A5D4D4C4FEB625737198"
MIR_SHA = "7271136FCA0F57265959DF027078A6E3EFFD6836A77938C65189CA9327DD611B"
OBSERVER = "mir-fixture-mir5-active-mods-observer"
OBSERVER_SHA = "723D1E7721449FC26040E5E6629416767BDC20AD79CF8723115846DB662A1F87"
PROVIDERS = {
    "plates-n-circuit-productivity": "0.0.2", "Science_packs_productivity": "0.0.1",
    "bioflux-productivity": "0.1.0", "fish-productivity": "1.0.0",
}
STAGES = {
    "preferred": ("0.5.0", True, True), "foreign": ("0.6.0", False, True),
    "removed": ("0.7.0", False, False), "readded": ("0.8.0", False, True),
}
BIOFLUX = "recipe-prod-research_bioflux-1"
BREEDING = "recipe-prod-research_breeding-1"


def lua_value(lua, value):
    if isinstance(value, dict):
        return lua.table_from({k: lua_value(lua, v) for k, v in value.items()})
    if isinstance(value, list):
        return lua.table_from([lua_value(lua, v) for v in value])
    return value


def selected(stage):
    version, _, providers = STAGES[stage]
    mods = {name: "2.0.77" for name in ("base", "elevated-rails", "quality", "space-age")}
    mods.update({"more-infinite-research": MIR, NAME: version, "mir-fixture-mir5-active-mods-observer": "0.1.0"})
    if providers:
        mods.update(PROVIDERS)
    return mods


class CurrentFixedProviderRoundTripTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        captured = json.loads(FACTS.read_text(encoding="utf-8"))
        cls.facts = {item["key"]: item for item in captured["providers"]}

    def setUp(self):
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        self.lua.execute(r'''
function fixture_environment(root, raw, mods, preference)
  local env={data={raw=raw},mods=mods,settings={startup={['mir-prefer-this-mod-for-competing-techs']={value=preference}}}}
  local loaded={}; env.require=function(name)
    assert(name=='phase' or name=='data-facts','unexpected fixture module')
    if loaded[name] then return loaded[name] end
    local fn,message=loadfile(root..'/'..name..'.lua','t',env); assert(fn,message); loaded[name]=fn(); return loaded[name]
  end
  env._G=env;setmetatable(env,{__index=_G});return env
end
function run_data(root, stage, raw, mods, preference)
  local env=fixture_environment(root,raw,mods,preference)
  local fn,message=loadfile(root..'/'..stage..'/settings-updates.lua','t',env);assert(fn,message)
  local ok,reason=pcall(fn); if not ok then return {ok=false,message=tostring(reason),raw=raw} end
  fn,message=loadfile(root..'/'..stage..'/data-final-fixes.lua','t',env);assert(fn,message)
  ok,reason=pcall(fn); return {ok=ok,message=tostring(reason),raw=raw}
end
function check_event(root, mods, preference, stage, event)
  local p=fixture_environment(root,{},mods,preference).require('phase')
  local selected,version=p.select(mods,stage);local ok,message=pcall(p.check_transition,mods,selected,version,event)
  return ok,tostring(message)
end
function parse_control(root)
  local callbacks,reads={events={}},{ }
  local env=fixture_environment(root,{}, {},false)
  env.settings=nil;env.game=nil;env.storage=nil
  env.script={on_init=function(f)callbacks.init=f end,on_load=function(f)callbacks.load=f end,
    on_configuration_changed=function(f)callbacks.changed=f end,on_event=function(e,f)callbacks.events[e]=f end}
  env.defines={events={on_tick=1,on_research_finished=2},inventory={lab_input=1}}
  setmetatable(env,{__index=function(_,key)
    if key=='game' or key=='storage' or key=='settings' then reads[key]=(reads[key]or 0)+1 end
    return _G[key]
  end})
  local fn,message=loadfile(root..'/control.lua','t',env);assert(fn,message)
  local ok,reason=pcall(fn);return {ok=ok,message=tostring(reason),reads=reads,callbacks=callbacks}
end
''')

    def raw(self, stage):
        _, prefer, providers = STAGES[stage]
        retired = providers and not prefer
        bioflux = deepcopy(self.facts["bioflux"]["arms"]["published"]["mir_rows"][BIOFLUX])
        fish = self.facts["fish"]
        breeding = deepcopy((fish["foreign_remaining_mir_rows"] if retired else fish["arms"]["published"]["mir_rows"])[BREEDING])
        technologies = {BIOFLUX: bioflux, BREEDING: breeding}
        if providers:
            for key in ("bioflux", "fish", "plates"):
                for name, row in self.facts[key]["arms"]["upstream"]["provider_rows"].items():
                    if name in ("bioflux-productivity", "fish-breeding-productivity", "electric-circuit-productivity", "basic-plate-productivity"):
                        technologies[name] = deepcopy(row)
        adoption = {"competing_retirements": {BIOFLUX: True}} if retired else {}
        return {"technology": technologies, "bool-setting": {"mir-prefer-this-mod-for-competing-techs": {"default_value": not prefer}},
                "mod-data": {"more-infinite-research-native-adoptions": {"data": adoption}}}

    def invoke_data(self, stage, raw=None, mods=None):
        return self.lua.eval("run_data")(str(FIXTURE), stage, lua_value(self.lua, raw or self.raw(stage)),
                                        lua_value(self.lua, mods or selected(stage)), STAGES[stage][1])

    def test_exact_phase_metadata(self):
        for stage, (version, _, present) in STAGES.items():
            candidate = FIXTURE / stage
            metadata = json.loads((candidate / "info.json").read_text(encoding="utf-8"))
            self.assertEqual((NAME, version, "2.0"), (metadata["name"], metadata["version"], metadata["factorio_version"]))
            self.assertEqual(set(metadata["dependencies"]), {"base >= 2.0.77", "space-age = 2.0.77", f"more-infinite-research = {MIR}"}
                             | ({f"{k} = {v}" for k, v in PROVIDERS.items()} if present else set()))
            for filename in ("settings-updates.lua", "data-final-fixes.lua"):
                self.assertIn(f'"{stage}"', (candidate / filename).read_text(encoding="utf-8"))

    def test_exact_private_profiles_reuse_prior_provider_and_observer_hashes(self):
        receipt = json.loads((ROOT / "spec/evidence/competing-owned-provider-roundtrip-5058-native-chain.json").read_text(encoding="utf-8"))
        self.assertEqual("v5.0.58", receipt["source_release"])
        self.assertEqual(["0.1.0", "0.2.0", "0.3.0", "0.4.0"], [stage["fixture_version"] for stage in receipt["stages"]])
        provider_hashes = {f'{row["name"]}_{row["version"]}.zip': row["sha256"] for row in receipt["profile"]["providers"]}
        self.assertEqual(OBSERVER_SHA, receipt["profile"]["observer_sha256"])
        self.assertEqual(ENGINE_SHA, receipt["engine"]["sha256"])
        for stage, (_, _, present) in STAGES.items():
            profile = json.loads((ROOT / f"tests/profiles/current-fixed-provider-roundtrip-{stage}-f200-2077.json").read_text(encoding="utf-8"))
            self.assertEqual((profile["schema"], profile["kind"], profile["stage"], profile["target"],
                              profile["factorio_line"], profile["settings_mode"]),
                             (1, "current-fixed-provider-roundtrip", stage, "f200", "2.0", "Defaults"))
            self.assertEqual({"version": "2.0.77", "sha256": ENGINE_SHA}, profile["engine"])
            self.assertTrue(all(row["enabled"] for row in profile["mods"]))
            self.assertEqual(len(selected(stage)), len(profile["mods"]))
            self.assertEqual(selected(stage), {row["name"]: row["version"] for row in profile["mods"]})
            expected = {f"more-infinite-research_{MIR}.zip": MIR_SHA, f"{OBSERVER}_0.1.0.zip": OBSERVER_SHA}
            self.assertEqual(expected | (provider_hashes if present else {}), profile["archive_sha256"])

    def test_preflight_exact_current_retirement_before_acceleration(self):
        for stage, (_, prefer, present) in STAGES.items():
            with self.subTest(stage=stage):
                result = self.invoke_data(stage)
                self.assertTrue(result["ok"], result["message"])
                raw = result["raw"]
                self.assertEqual(prefer, raw["bool-setting"]["mir-prefer-this-mod-for-competing-techs"]["default_value"])
                for name in (BIOFLUX, BREEDING) + (("bioflux-productivity", "fish-breeding-productivity") if present else ()):
                    unit = raw["technology"][name]["unit"]
                    self.assertEqual(("1", 1), (unit["count_formula"], unit["time"]))
                if present:
                    self.assertEqual("1000+1000*(L-1)", raw["technology"]["electric-circuit-productivity"]["unit"]["count_formula"])
                    self.assertEqual("2500+2500*(L-1)", raw["technology"]["basic-plate-productivity"]["unit"]["count_formula"])
        cases = []
        wrong = self.raw("foreign"); wrong["mod-data"]["more-infinite-research-native-adoptions"]["data"] = {}
        cases.append(wrong)
        wrong = self.raw("foreign"); wrong["technology"][BIOFLUX]["enabled"] = False
        cases.append(wrong)
        wrong = self.raw("foreign"); wrong["technology"]["basic-plate-productivity"]["unit"]["count_formula"] = "1"
        cases.append(wrong)
        wrong = self.raw("foreign"); wrong["technology"][BREEDING]["effects"][0]["change"] = .2
        cases.append(wrong)
        for raw in cases:
            result = self.invoke_data("foreign", raw=raw)
            self.assertFalse(result["ok"])
            self.assertEqual("8000*2^(L-1)", result["raw"]["technology"][BIOFLUX]["unit"]["count_formula"])
        mods = selected("removed"); mods["fish-productivity"] = "1.0.0"
        self.assertFalse(self.invoke_data("removed", mods=mods)["ok"])
        mods = selected("preferred"); mods["more-infinite-research"] = "5.0.20058"
        self.assertFalse(self.invoke_data("preferred", mods=mods)["ok"])
        mods = selected("preferred"); mods[NAME] = "0.1.0"
        self.assertFalse(self.invoke_data("preferred", mods=mods)["ok"])

    def test_exact_provider_events_and_no_unrelated_change(self):
        for stage, previous in (("foreign", "0.5.0"), ("removed", "0.6.0"), ("readded", "0.7.0")):
            version, prefer, _ = STAGES[stage]
            changes = {NAME: {"old_version": previous, "new_version": version}}
            if stage == "removed":
                changes.update({name: {"old_version": v} for name, v in PROVIDERS.items()})
            if stage == "readded":
                changes.update({name: {"new_version": v} for name, v in PROVIDERS.items()})
            event = {"mod_startup_settings_changed": True, "mod_changes": changes}
            check = self.lua.eval("check_event")
            args = (str(FIXTURE), lua_value(self.lua, selected(stage)), prefer, stage)
            self.assertTrue(check(*args, lua_value(self.lua, event))[0])
            wrong = deepcopy(event); wrong["mod_changes"]["more-infinite-research"] = {"old_version": "5.0.20058", "new_version": MIR}
            self.assertFalse(check(*args, lua_value(self.lua, wrong))[0])
            wrong = deepcopy(event); wrong["mod_changes"][NAME]["old_version"] = "0.4.0"
            self.assertFalse(check(*args, lua_value(self.lua, wrong))[0])
            wrong = deepcopy(event)
            if stage == "foreign":
                wrong["mod_startup_settings_changed"] = False
            else:
                del wrong["mod_changes"]["fish-productivity"]
            self.assertFalse(check(*args, lua_value(self.lua, wrong))[0])

    def test_control_parse_and_bounded_authority(self):
        result = self.lua.eval("parse_control")(str(FIXTURE))
        self.assertTrue(result["ok"], result["message"])
        self.assertEqual([], list(result["reads"].keys()))
        callbacks = result["callbacks"]
        for name in ("init", "load", "changed"):
            self.assertIsNotNone(callbacks[name])
        self.assertIsNotNone(callbacks["events"][1]); self.assertIsNotNone(callbacks["events"][2])
        body = (FIXTURE / "control.lua").read_text(encoding="utf-8")
        for forbidden in ("enable_all_prototypes", "research_all_technologies", "storage.mir_", "reset_technology_effects", "4.7.20002"):
            self.assertNotIn(forbidden, body)
        self.assertNotRegex(body, r"\.researched\s*=\s*true")
        load = body.split("script.on_load(function()", 1)[1].split("end)", 1)[0]
        self.assertNotIn("game.", load)
        self.assertIn("on_research_finished", body)
        self.assertIn("cold load changed complete native frame", body)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--lua-runtime-dir", type=Path, required=True)
    args, extra = parser.parse_known_args()
    sys.path.insert(0, str(args.lua_runtime_dir.resolve(strict=True)))
    from lupa.lua52 import LuaRuntime
    unittest.main(argv=[sys.argv[0], *extra])
