"""Host controls for the bounded F210 native provider add/remove/return actor."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "native-continuation-provider-roundtrip"
OBSERVER = ROOT / "tests" / "fixtures" / "active-mods-observer"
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
        self.assertEqual(info["version"], "0.1.4")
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
            data.raw[row[1]]["ips-"..row[2].."-research_character_mining_speed"]={minimum_value=0,maximum_value=100,default_value=row[3]}
          end
          assert(loadfile(settings_path))()
          assert(data.raw['int-setting']['ips-cost-base-research_character_mining_speed'].default_value==8)
          assert(data.raw['double-setting']['ips-cost-growth-research_character_mining_speed'].default_value==2)
          assert(data.raw['int-setting']['ips-research-time-research_character_mining_speed'].default_value==1)
        ''')
        control = FIXTURE / "control.lua"
        self.assertTrue(lua.eval("function(path) return loadfile(path) ~= nil end")(control.as_posix()))
        text = control.read_text(encoding="utf-8")
        for literal in ("route_for", "same_retained", "MAX_LEVEL=4294967295", "weapon-shooting-speed-8", "foreign_direct.saved_progress=.27",
                        "recipe-prod-research_character_crafting_speed-1", "mining_science", "force.add_research(direct)",
                        "game.server_save(\"mir5-native-complete\")", "on_load_read_only"):
            self.assertIn(literal, text)

    def test_retained_frame_comparison_is_directional_for_a_new_provider_force(self):
        source = (FIXTURE / "control.lua").read_text(encoding="utf-8")
        self.assertEqual(source.count("same_retained(state.frame,frame(state))"), 2)
        chunks = [source[source.index(first):source.index(last)] for first, last in (
            ("local function close", "local function state_table"),
            ("local function same(left,right)", "local function provider_present"),
            ("local function same_retained", "local function mark"),
        )]
        lua = LuaRuntime(unpack_returned_tuples=True)
        lua.execute("\n".join(chunks) + r'''
          local function frame(index)
            return {level=2,price=16,paid=4,bonus=.05,current={names={"mining","crafting"},progress=.25},
              science={{consumed=12}},foreign={disabled=true,parked=.27},abandonment={index=index}}
          end
          local before,added,removed=frame(0),frame(5),frame(5)
          assert(same_retained(before,added) and same_retained(added,removed))
          assert(not same_retained(added,before),"a prior force may not disappear")
          removed.current.progress=.24;assert(not same_retained(added,removed))
          removed=frame(6);assert(not same_retained(added,removed),"a prior force may not be reindexed")
        ''')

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
            $forceIndex=if($tuple[0]-ceq'source'){0}else{5}
            $w|Add-Member -NotePropertyMembers @{abandonment_force_index=$forceIndex;abandonment_weapon_rows_uninvested=$true;abandonment_weapon7_enabled=$true;abandonment_weapon7_visible=$false;abandonment_weapon8_enabled=$false;abandonment_weapon8_visible=$false}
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

    def test_post_cold_callback_retains_its_assertion_and_exact_command_sequence(self):
        # Exercise the actual PowerShell closure, not the native engine/RCON.
        # The fake transport records only its fixed local test commands.
        with tempfile.TemporaryDirectory(prefix="mir-continuation-rcon-closure-") as work:
            work = Path(work)
            helper, live, prepared = work / "rcon.ps1", work / "log.txt", work / "prepared.zip"
            helper.write_text(r'''
              function Invoke-MIRLoopbackRconCommands($Port,$Password,$Commands){
                if($Commands.Count-ne1){throw 'multiple commands'}
                if($Commands[0]-ceq'/mir-native-continuation-recovery prepare'){
                  Add-Content -LiteralPath $env:MIR_TEST_LIVE -Value 'MIR native-continuation preparation recorded; the game is paused.'
                }elseif($Commands[0]-ceq'/save mir5-native-continuation-prepared'){
                  [IO.File]::WriteAllText($env:MIR_TEST_PREPARED,'test save stand-in')
                  Add-Content -LiteralPath $env:MIR_TEST_LIVE -Value 'Saving finished'
                }else{throw 'unexpected command'}
                return [pscustomobject]@{loopback_only=$true;closed=($env:MIR_TEST_BAD-ne'yes');command_attempts=1;commands=@([pscustomobject]@{complete=$true})}
              }
            ''', encoding="utf-8")
            script = r'''
              $ErrorActionPreference='Stop';Set-StrictMode -Version Latest
              $tokens=$null;$errors=$null;$ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_RUNNER,[ref]$tokens,[ref]$errors)
              if($errors.Count){throw 'runner parse differs'}
              $fn=@($ast.FindAll({param($n)$n-is[Management.Automation.Language.FunctionDefinitionAst]-and$n.Name-ceq'Assert-Fixture'},$true))
              if($fn.Count-ne1){throw 'assertion helper differs'};Invoke-Expression $fn[0].Extent.Text
              $assignment=@($ast.FindAll({param($n)$n-is[Management.Automation.Language.AssignmentStatementAst]-and$n.Left.Extent.Text-ceq'$preparationCompletion'},$true))
              if($assignment.Count-ne1){throw 'recovery callback differs'}
              $rconPort=1;$rconPassword='transport stand-in';$rconHelper=$env:MIR_TEST_HELPER;$live=$env:MIR_TEST_LIVE;$prepared=$env:MIR_TEST_PREPARED
              $assertRecovery=${function:Assert-Fixture}
              $preparation=@{command_sent=$false;save_sent=$false;save_offset=0;prepare_receipt=$null;save_receipt=$null;acknowledgement_timer=$null}
              Set-Content -LiteralPath $live -Value 'Starting RCON interface'
              $env:MIR_TEST_BAD='no';Invoke-Expression $assignment[0].Extent.Text
              if((& $preparationCompletion)-ne$false-or-not$preparation.command_sent-or$preparation.save_sent){throw 'first command stage differs'}
              if((& $preparationCompletion)-ne$false-or-not$preparation.save_sent){throw 'save command stage differs'}
              if((& $preparationCompletion)-ne$true-or-not(Test-Path -LiteralPath $prepared)){throw 'completion differs'}
              $preparation=@{command_sent=$false;save_sent=$false;save_offset=0;prepare_receipt=$null;save_receipt=$null;acknowledgement_timer=$null}
              Set-Content -LiteralPath $live -Value 'Starting RCON interface';$env:MIR_TEST_BAD='yes';Invoke-Expression $assignment[0].Extent.Text
              $refused=$false;try{& $preparationCompletion|Out-Null}catch{$refused=$_.Exception.Message.Contains('RCON authentication or command receipt differs')}
              if(-not$refused-or$preparation.command_sent){throw 'bad receipt accepted'}
            '''
            result = subprocess.run(["pwsh", "-NoLogo", "-NoProfile", "-Command", script], cwd=ROOT,
                                    env=dict(os.environ, MIR_TEST_RUNNER=str(RUNNER), MIR_TEST_HELPER=str(helper),
                                             MIR_TEST_LIVE=str(live), MIR_TEST_PREPARED=str(prepared)), text=True,
                                    capture_output=True, check=False)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_runner_admits_each_exact_provider_roundtrip_closure(self):
        with tempfile.TemporaryDirectory(prefix="mir-provider-roundtrip-admission-") as work:
            work = Path(work)
            repo = work / "repo"
            canonical = repo / "tests/fixtures/native-continuation-provider-roundtrip"
            shutil.copytree(FIXTURE, canonical)
            projection = repo / "build/projected-roundtrip"
            projection.mkdir(parents=True)
            for name in ("control.lua", "data-final-fixes.lua", "info.json", "plan.lua", "settings-updates.lua"):
                shutil.copyfile(canonical / name, projection / name)
            observer = repo / "build/projected-observer"
            shutil.copytree(OBSERVER, observer)
            subprocess.run(["git", "init", "-q", str(repo)], check=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.email", "fixture@example.invalid"], check=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.name", "MIR fixture"], check=True)
            subprocess.run(["git", "-C", str(repo), "add", "tests/fixtures/native-continuation-provider-roundtrip"], check=True)
            subprocess.run(["git", "-C", str(repo), "commit", "-qm", "fixture source"], check=True)
            engine_data = work / "engine/data"
            (engine_data / "base").mkdir(parents=True)
            (engine_data / "base/info.json").write_text(json.dumps({"version": "2.1.25"}), encoding="utf-8")
            engine = work / "factorio"
            engine.write_bytes(b"roundtrip admission only")
            source_save = work / "source.zip"
            source_save.write_bytes(b"roundtrip predecessor")
            closure = [
                {"name": "base", "version": "2.1.25", "enabled": True},
                {"name": "more-infinite-research", "version": "5.0.21060", "enabled": True},
            ]
            provider = [
                {"name": "factorioplus", "version": "2.12.6", "enabled": True},
                {"name": "factorioplus-assets-turrets", "version": "1.0.0", "enabled": True},
                {"name": "factorioplus-assets-vehicles", "version": "1.0.1", "enabled": True},
                {"name": "birdengineer", "version": "1.0.2", "enabled": True},
                {"name": "koboldengineer", "version": "1.0.2", "enabled": True},
            ]
            suffix = [
                {"name": "mir-fixture-mir5-active-mods-observer", "version": "0.1.0", "enabled": True},
                {"name": "mir-fixture-native-continuation-provider-roundtrip", "version": "0.1.4", "enabled": True},
            ]
            archives = {
                "more-infinite-research_5.0.21060.zip": "A" * 64,
                "mir-fixture-mir5-active-mods-observer_0.1.0.zip": "A15A7D628D66953D2E0C4D4FA288F47CBF9C5678327C7EB3D23ADB5DC78331C0",
                "mir-fixture-native-continuation-provider-roundtrip_0.1.4.zip": "B" * 64,
            }
            provider_archives = {
                "factorioplus_2.12.6.zip": "3FD7C7937B8BCA6C8A44E7E42E0D983AD8FAD52D5DE23736EDBF9B777AD2BE17",
                "factorioplus-assets-turrets_1.0.0.zip": "0B9DB63CE2970564EFB81DFE60F06093C7DBCBAA9B78158B044E315ED8FC3DF1",
                "factorioplus-assets-vehicles_1.0.1.zip": "E4FFC13AC7C597A4D831386A19BB901C04C7DF05CEC240B86E0952BC1D05A3FB",
                "birdengineer_1.0.2.zip": "8A6C94418E402174BB2F10A5FCF0F1731E99FBB8D083EB807C83164842861E34",
                "koboldengineer_1.0.2.zip": "B1C5F0ED6D1A156D55A1EF28917F7ACA0676DFD65FD1B6AB94B5203EC2D7A5F3",
            }
            profiles = {}
            for stage in ("source", "added", "removed", "return"):
                enabled_provider = stage in {"added", "return"}
                profiles[stage] = {
                    "schema": 1, "kind": "native-continuation-provider-roundtrip", "stage": stage,
                    "target": "f210", "factorio_line": "2.1", "settings_mode": "Defaults",
                    "engine": {"version": "2.1.25", "sha256": "63787C3E163C6CB78BA3886C2ED27C4605A357A02D18822C547110E16EFF2544"},
                    "mods": closure + (provider if enabled_provider else []) + suffix,
                    "archive_sha256": {**archives, **(provider_archives if enabled_provider else {})},
                }
                (work / f"{stage}.json").write_text(json.dumps(profiles[stage]), encoding="utf-8")
            script = r'''
              $ErrorActionPreference='Stop';Set-StrictMode -Version Latest
              $tokens=$null;$errors=$null;$ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_RUNNER,[ref]$tokens,[ref]$errors)
              if($errors.Count){throw ($errors|Out-String)}
              foreach($name in @('Assert-Fixture','Get-FixtureSha','Test-NativeContinuationFamiliesRelativePath','Get-NativeContinuationProviderRoundtripFixture')){
                $node=@($ast.FindAll({param($n)$n-is[Management.Automation.Language.FunctionDefinitionAst]-and$n.Name-ceq$name},$true));if($node.Count-ne1){throw "missing $name"};Invoke-Expression $node[0].Extent.Text
              }
              function Get-FixtureSha([string]$Path){if((Resolve-Path -LiteralPath $Path).Path-ceq(Resolve-Path -LiteralPath $env:MIR_TEST_ENGINE).Path){return $env:MIR_TEST_ENGINE_SHA};return (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToUpperInvariant()}
              $common=@{Repo=$env:MIR_TEST_REPO;Sources=@($env:MIR_TEST_SOURCE,$env:MIR_TEST_OBSERVER);EngineData=$env:MIR_TEST_ENGINE_DATA;Engine=$env:MIR_TEST_ENGINE;ExpectedMIRSha256=('A'*64)}
              foreach($stage in @('source','added','removed','return')){
                $profile=Get-Content -LiteralPath (Join-Path $env:MIR_TEST_PROFILES ($stage+'.json')) -Raw|ConvertFrom-Json -AsHashtable
                $input=if($stage-ceq'source'){''}else{$env:MIR_TEST_SAVE};$hash=if($stage-ceq'source'){''}else{('C'*64)}
                $actual=Get-NativeContinuationProviderRoundtripFixture @common -Profile $profile -ProfileRows @($profile.mods) -InputSave $input -InputSha $hash
                if($actual.stage-cne$stage){throw ('wrong stage '+$stage)}
              }
              $profile=Get-Content -LiteralPath (Join-Path $env:MIR_TEST_PROFILES 'added.json') -Raw|ConvertFrom-Json -AsHashtable
              $profile.mods[2].enabled=$false;$rejected=$false
              try{Get-NativeContinuationProviderRoundtripFixture @common -Profile $profile -ProfileRows @($profile.mods) -InputSave $env:MIR_TEST_SAVE -InputSha ('C'*64)|Out-Null}catch{$rejected=$_.Exception.Message.Contains('selected closure differs')}
              if(-not$rejected){throw 'changed provider selection admitted'}
            '''
            env = dict(os.environ, MIR_TEST_RUNNER=str(RUNNER), MIR_TEST_REPO=str(repo), MIR_TEST_SOURCE=str(projection),
                       MIR_TEST_OBSERVER=str(observer), MIR_TEST_ENGINE_DATA=str(engine_data), MIR_TEST_ENGINE=str(engine),
                       MIR_TEST_ENGINE_SHA="63787C3E163C6CB78BA3886C2ED27C4605A357A02D18822C547110E16EFF2544",
                       MIR_TEST_PROFILES=str(work), MIR_TEST_SAVE=str(source_save))
            result = subprocess.run(["pwsh", "-NoLogo", "-NoProfile", "-Command", script], cwd=ROOT,
                                    env=env, text=True, capture_output=True, check=False)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lua-runtime-dir", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.lua_runtime_dir.resolve(strict=True)))
    from lupa.lua52 import LuaRuntime
    result = unittest.TextTestRunner(verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(NativeContinuationProviderRoundtripFixtureTests))
    sys.exit(0 if result.wasSuccessful() else 1)
