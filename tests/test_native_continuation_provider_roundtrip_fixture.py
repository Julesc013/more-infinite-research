"""Host controls for the bounded F210 native provider add/remove/return actor."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "native-continuation-provider-roundtrip"
RUNNER = ROOT / "tools" / "Invoke-NativeFixture.ps1"


class NativeContinuationProviderRoundtripFixtureTests(unittest.TestCase):
    def _data_world(self, provider):
        lua = LuaRuntime(unpack_returned_tuples=True)
        lua.globals().fixture_path = (FIXTURE / "data-final-fixes.lua").as_posix()
        lua.globals().has_provider = provider
        lua.execute(r'''
          table.deepcopy=function(value)
            local out={};for key,item in pairs(value) do out[key]=type(item)=="table" and table.deepcopy(item) or item end;return out
          end
          local seven={name="weapon-shooting-speed-7",max_level=has_provider and "single" or "infinite",level=7}
          local technologies={["weapon-shooting-speed-7"]=seven}
          if has_provider then technologies["weapon-shooting-speed-8"]={name="weapon-shooting-speed-8",max_level="infinite",level=8} end
          data={raw={technology=technologies,lab={lab={name="lab",researching_speed=1}}},extend=function(_,rows)
            for _,row in ipairs(rows) do data.raw.lab[row.name]=row end
          end}
          mods=has_provider and {factorioplus="2.12.6"} or {}
          assert(loadfile(fixture_path))()
        ''')
        return lua

    def test_metadata_and_data_stage_observe_both_real_identity_routes(self):
        info = json.loads((FIXTURE / "info.json").read_text(encoding="utf-8"))
        self.assertEqual(info["name"], "mir-fixture-native-continuation-provider-roundtrip")
        self.assertEqual(info["version"], "0.1.0")
        self.assertEqual(info["factorio_version"], "2.1")
        self.assertEqual(info["dependencies"], ["base >= 2.1.25", "more-infinite-research = 5.0.21060", "(?) factorioplus"])
        for provider in (False, True):
            with self.subTest(provider=provider):
                raw = self._data_world(provider).globals().data.raw
                self.assertEqual(raw.technology["weapon-shooting-speed-7"].max_level, "single" if provider else "infinite")
                self.assertEqual(raw.technology["weapon-shooting-speed-8"] is not None, provider)
                self.assertEqual(raw.lab["mir-native-continuation-provider-roundtrip-lab"].researching_speed, 1)

    def test_real_startup_terms_and_runtime_actor_are_present_and_parseable(self):
        lua = LuaRuntime(unpack_returned_tuples=True)
        lua.globals().settings_path = (FIXTURE / "settings-updates.lua").as_posix()
        lua.execute(r'''
          data={raw={['int-setting']={},['double-setting']={}}}
          for _,row in ipairs{{'int-setting','cost-base',99},{'double-setting','cost-growth',99},{'int-setting','research-time',99}} do
            data.raw[row[1]]["mir-"..row[2].."-research_character_mining_speed"]={minimum_value=0,maximum_value=100,default_value=row[3]}
          end
          assert(loadfile(settings_path))()
          assert(data.raw['int-setting']['mir-cost-base-research_character_mining_speed'].default_value==8)
          assert(data.raw['double-setting']['mir-cost-growth-research_character_mining_speed'].default_value==2)
          assert(data.raw['int-setting']['mir-research-time-research_character_mining_speed'].default_value==1)
        ''')
        control = FIXTURE / "control.lua"
        self.assertTrue(lua.eval("function(path) return loadfile(path) ~= nil end")(control.as_posix()))
        text = control.read_text(encoding="utf-8")
        for literal in ("route_for", "same_retained", "MAX_LEVEL=4294967295", "weapon-shooting-speed-8", "foreign_direct.saved_progress=.27",
                        "recipe-prod-research_character_crafting_speed-1", "mining_science", "force.add_research(direct)",
                        "game.server_save(\"mir5-native-complete\")", "on_load_read_only"):
            self.assertIn(literal, text)

    def test_runner_witness_and_post_cold_rcon_preparation_are_strict(self):
        script = r'''
          $ErrorActionPreference='Stop';Set-StrictMode -Version Latest
          $tokens=$null;$errors=$null;$ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_RUNNER,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw ($errors|Out-String)}
          foreach($name in @('Assert-Fixture','Assert-NativeContinuationProviderRoundtripWitness')){
            $node=@($ast.FindAll({param($n)$n-is[Management.Automation.Language.FunctionDefinitionAst]-and$n.Name-ceq$name},$true))
            if($node.Count-ne1){throw "missing $name"};Invoke-Expression $node[0].Extent.Text
          }
          foreach($tuple in @(@('source',$false,'',4294967295,'more-infinite-research'),@('added',$true,'weapon-shooting-speed-8',7,'factorioplus'),@('removed',$false,'',4294967295,'more-infinite-research'),@('return',$true,'weapon-shooting-speed-8',7,'factorioplus'))){
            $fixture=[pscustomobject]@{target='f210';stage=$tuple[0];provider=$tuple[1]}
            $science=@([pscustomobject]@{name='military-science-pack';supplied=32;consumed=12;remaining=20;representation='count-excludes-stored'},[pscustomobject]@{name='utility-science-pack';supplied=32;consumed=12;remaining=20;representation='count-includes-stored'})
            $w=[pscustomobject]@{target='f210';route=$tuple[0];provider_present=$tuple[1];canonical_weapon='weapon-shooting-speed-7';mir_weapon=$tuple[2];weapon_7_owner=$tuple[4];weapon_7_max_level=$tuple[3];weapon_rows_unresearched=$true;unrelated_research='recipe-prod-research_character_mining_speed-1';unrelated_level=2;unrelated_next_price=16;unrelated_paid_units=4;current_research='recipe-prod-research_character_mining_speed-1';research_queue=@('recipe-prod-research_character_mining_speed-1','recipe-prod-research_character_crafting_speed-1');foreign_disabled=$true;foreign_hidden=$true;foreign_saved_progress=.27;foreign_current_research='recipe-prod-research_character_crafting_speed-1';foreign_queue_progress=.42;mining_science=$science;on_load_read_only=$false;two_cold_reload_witness=$false}
            Assert-NativeContinuationProviderRoundtripWitness $w $fixture 'initial'
            $w.on_load_read_only=$true;$w.two_cold_reload_witness=$true;Assert-NativeContinuationProviderRoundtripWitness $w $fixture 'reload'
            $w.weapon_rows_unresearched=$false;$refused=$false;try{Assert-NativeContinuationProviderRoundtripWitness $w $fixture 'reload'}catch{$refused=$true};if(-not$refused){throw 'weapon grant was accepted'}
          }
        '''
        result = subprocess.run(["pwsh", "-NoLogo", "-NoProfile", "-Command", script], cwd=ROOT,
                                env=dict(os.environ, MIR_TEST_RUNNER=str(RUNNER)), text=True, capture_output=True, check=False)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        runner = RUNNER.read_text(encoding="utf-8")
        for literal in ("[switch]$NativeContinuationRecoveryPrepare", "Invoke-MIRLoopbackRconCommands", "acknowledgement_timer", "acknowledgement timed out",
                        "/mir-native-continuation-recovery prepare", "MIR native-continuation preparation recorded; the game is paused.",
                        "/save mir5-native-continuation-prepared", "native continuation recovery preparation changed completed input bytes"):
            self.assertIn(literal, runner)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lua-runtime-dir", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.lua_runtime_dir.resolve(strict=True)))
    from lupa.lua52 import LuaRuntime
    result = unittest.TextTestRunner(verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(NativeContinuationProviderRoundtripFixtureTests))
    sys.exit(0 if result.wasSuccessful() else 1)
