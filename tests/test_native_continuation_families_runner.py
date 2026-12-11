"""Exercise native-continuation-families runner admission without launching Factorio."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "tools" / "Invoke-NativeFixture.ps1"
FIXTURE = ROOT / "tests" / "fixtures" / "native-continuation-families"
OBSERVER = ROOT / "tests" / "fixtures" / "active-mods-observer"


TARGETS = (
    ("f100", False, {
        "target": "f100", "line": "1.0", "base": "1.0.0",
        "engine": "E4BB738FA201F3199AB150F9D782C938643CFD7DC5252D56275A4569750D589B",
        "mir": "5.0.10060",
    }),
    ("f110", False, {
        "target": "f110", "line": "1.1", "base": "1.1.110",
        "engine": "5E92C6FED40EB6EB5CBA607CBFE40880F5314EF08837265A0C8CB266CE642104",
        "mir": "5.0.11060",
    }),
    ("f200", False, {
        "target": "f200", "line": "2.0", "base": "2.0.77",
        "engine": "09D06EE8543BE7363DD7B061A943D377121D7941E6D3552F32E341D13AFD80A3",
        "mir": "5.0.20060",
    }),
    ("f210-synthetic-minimum", False, {
        "target": "f210", "line": "2.1", "base": "2.1.23",
        "engine": "D6A900050FA17F44AADAD036A0E044043CFF7EF9B72DE8B690DADED3570681BA",
        "mir": "5.0.21060",
    }),
    ("f210-synthetic-stable", False, {
        "target": "f210", "line": "2.1", "base": "2.1.25",
        "engine": "63787C3E163C6CB78BA3886C2ED27C4605A357A02D18822C547110E16EFF2544",
        "mir": "5.0.21060",
    }),
    ("f210-synthetic-latest", False, {
        "target": "f210", "line": "2.1", "base": "2.1.26",
        "engine": "41DB83B32D0818EA8B6097566ADE48E86DD7248B7E4995D3EDDEF9AE1CB3927D",
        "mir": "5.0.21060",
    }),
    ("f210-factorio-plus", True, {
        "target": "f210", "line": "2.1", "base": "2.1.25",
        "engine": "63787C3E163C6CB78BA3886C2ED27C4605A357A02D18822C547110E16EFF2544",
        "mir": "5.0.21060", "plus": "2.12.6",
    }),
)


class NativeContinuationFamiliesRunnerTests(unittest.TestCase):
    def test_strict_native_payment_and_effect_witness(self):
        # Literal independent expectations, not a copied product-generated
        # formula or a successful-looking count of result objects.
        script = r'''
          $ErrorActionPreference='Stop';Set-StrictMode -Version Latest
          $tokens=$null;$errors=$null
          $ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_RUNNER,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw 'runner parse failed'}
          foreach($name in @('Assert-Fixture','Assert-NativeContinuationFamiliesWitness')){
            $node=@($ast.FindAll({param($n)$n-is[Management.Automation.Language.FunctionDefinitionAst]-and$n.Name-ceq$name},$true))
            if($node.Count-ne1){throw 'witness function missing'};Invoke-Expression $node[0].Extent.Text
          }
          foreach($target in @('f100','f110','f200','f210')){
            $cats=switch($target){'f100'{@('bullet','shotgun-shell','beltfed-bullet')}'f210'{@('bullet','shotgun-shell','beltfed-bullet','box-ammo','sniper-shell')}default{@('bullet','shotgun-shell','beltfed-bullet','sniper-shell')}}
            $representation=if($target-ceq'f210'){'count-excludes-stored'}else{'tool-stack'}
            $fixture=[pscustomobject]@{factorio_plus=$true;target=$target;effect_categories=$cats}
            $packs=@('automation-science-pack','logistic-science-pack','chemical-science-pack','military-science-pack','utility-science-pack','space-science-pack')
            $payments=@(foreach($pair in @(@('weapon-shooting-speed-7','foreign',800),@('weapon-shooting-speed-8','mir-first',1025),@('weapon-shooting-speed-8','mir-second',1537))){
              [pscustomobject]@{name=$pair[0];role=$pair[1];price=$pair[2];expected_price=$pair[2];science=@(foreach($pack in $packs){[pscustomobject]@{name=$pack;consumed=$pair[2];representation=$representation}})}
            })
            $effects=@(foreach($cat in $cats){[pscustomobject]@{type='gun-speed';category=$cat;per_level=.1;before=.25;after=.45}})
            $w=[pscustomobject]@{target=$target;foreign_lab_completions=1;mir_lab_completions=2;unit_price_checks=3;science_payment_checks=18;queue_empty=$true;force_rows_verified=1;science_representation=$representation;on_load_read_only=$false;two_cold_reload_witness=$false;paid_research=$payments;native_effect_deltas=[pscustomobject]@{'weapon-shooting-speed-8'=$effects}}
            Assert-NativeContinuationFamiliesWitness $w $fixture 'initial'
            $w.on_load_read_only=$true;$w.two_cold_reload_witness=$true
            Assert-NativeContinuationFamiliesWitness $w $fixture 'reload'
            $payments[1].science[0].consumed=1024
            $refused=$false;try{Assert-NativeContinuationFamiliesWitness $w $fixture 'reload'}catch{$refused=$true};if(-not$refused){throw 'incorrect native payment accepted'}
            $payments[1].science[0].consumed=1025;$effects[0].after=.35
            $refused=$false;try{Assert-NativeContinuationFamiliesWitness $w $fixture 'reload'}catch{$refused=$true};if(-not$refused){throw 'incorrect earned effect accepted'}
          }
        '''
        result = subprocess.run(["pwsh", "-NoLogo", "-NoProfile", "-Command", script], cwd=ROOT,
                                env=dict(os.environ, MIR_TEST_RUNNER=str(RUNNER)), text=True,
                                capture_output=True, check=False)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_pinned_synthetic_and_current_factorio_plus_compositions_refuse_opponents(self):
        for label, factorio_plus, expected in TARGETS:
            target = expected["target"]
            with self.subTest(target=label), tempfile.TemporaryDirectory(prefix="mir-native-family-runner-") as work:
                work = Path(work)
                repo = work / "repo"
                canonical = repo / "tests" / "fixtures" / "native-continuation-families"
                shutil.copytree(FIXTURE, canonical)
                source = repo / "build" / "projected-continuation"
                source.mkdir(parents=True)
                shutil.copyfile(canonical / ("info.json" if target == "f210" else f"info-{target}.json"), source / "info.json")
                for name in ("data-updates.lua", "control.lua", "settings-updates.lua"):
                    shutil.copyfile(canonical / name, source / name)
                observer = None
                if target == "f210":
                    observer = repo / "build" / "projected-observer"
                    shutil.copytree(OBSERVER, observer)
                subprocess.run(["git", "init", "-q", str(repo)], check=True)
                subprocess.run(["git", "-C", str(repo), "config", "user.email", "fixture@example.invalid"], check=True)
                subprocess.run(["git", "-C", str(repo), "config", "user.name", "MIR fixture"], check=True)
                subprocess.run(["git", "-C", str(repo), "add", "tests/fixtures/native-continuation-families"], check=True)
                subprocess.run(["git", "-C", str(repo), "commit", "-qm", "fixture source"], check=True)
                engine_data = work / "engine" / "data"
                (engine_data / "base").mkdir(parents=True)
                (engine_data / "base" / "info.json").write_text(json.dumps({"version": expected["base"]}), encoding="utf-8")
                engine = work / "factorio"
                engine.write_bytes(b"host admission only")
                mods = [{"name": "base", "version": expected["base"], "enabled": True}]
                archives = {
                    f"more-infinite-research_{expected['mir']}.zip": "A" * 64,
                    "mir-fixture-native-continuation-families_0.1.1.zip": "B" * 64,
                }
                sources = [str(source)]
                if factorio_plus:
                    mods += [
                        {"name": "factorioplus", "version": "2.12.6", "enabled": True},
                        {"name": "factorioplus-assets-turrets", "version": "1.0.0", "enabled": True},
                        {"name": "factorioplus-assets-vehicles", "version": "1.0.1", "enabled": True},
                        {"name": "birdengineer", "version": "1.0.2", "enabled": True},
                        {"name": "koboldengineer", "version": "1.0.2", "enabled": True},
                        {"name": "mir-fixture-mir5-active-mods-observer", "version": "0.1.0", "enabled": True},
                    ]
                    archives.update({
                        "factorioplus_2.12.6.zip": "3FD7C7937B8BCA6C8A44E7E42E0D983AD8FAD52D5DE23736EDBF9B777AD2BE17",
                        "factorioplus-assets-turrets_1.0.0.zip": "0B9DB63CE2970564EFB81DFE60F06093C7DBCBAA9B78158B044E315ED8FC3DF1",
                        "factorioplus-assets-vehicles_1.0.1.zip": "E4FFC13AC7C597A4D831386A19BB901C04C7DF05CEC240B86E0952BC1D05A3FB",
                        "birdengineer_1.0.2.zip": "8A6C94418E402174BB2F10A5FCF0F1731E99FBB8D083EB807C83164842861E34",
                        "koboldengineer_1.0.2.zip": "B1C5F0ED6D1A156D55A1EF28917F7ACA0676DFD65FD1B6AB94B5203EC2D7A5F3",
                        "mir-fixture-mir5-active-mods-observer_0.1.0.zip": "A15A7D628D66953D2E0C4D4FA288F47CBF9C5678327C7EB3D23ADB5DC78331C0",
                    })
                    sources.append(str(observer))
                mods += [
                    {"name": "more-infinite-research", "version": expected["mir"], "enabled": True},
                    {"name": "mir-fixture-native-continuation-families", "version": "0.1.1", "enabled": True},
                ]
                profile = {
                    "schema": 1, "kind": "native-continuation-families", "target": target,
                    "factorio_line": expected["line"], "settings_mode": "Defaults",
                    "engine": {"version": expected["base"], "sha256": expected["engine"]},
                    "mods": mods, "archive_sha256": archives,
                }
                profile_path = work / "profile.json"
                profile_path.write_text(json.dumps(profile), encoding="utf-8")
                script = r'''
                  $ErrorActionPreference='Stop';Set-StrictMode -Version Latest
                  $tokens=$null;$errors=$null
                  $ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_RUNNER,[ref]$tokens,[ref]$errors)
                  if($errors.Count){throw ($errors|Out-String)}
                  foreach($name in @('Assert-Fixture','Get-FixtureSha','Test-NativeContinuationFamiliesRelativePath','Get-NativeContinuationFamiliesFixture')){
                    $node=@($ast.FindAll({param($n) $n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -ceq $name},$true))
                    if($node.Count -ne 1){throw "missing admission helper: $name"}
                    Invoke-Expression $node[0].Extent.Text
                  }
                  function Get-FixtureSha([string]$Path){
                    if((Resolve-Path -LiteralPath $Path).Path -ceq (Resolve-Path -LiteralPath $env:MIR_TEST_ENGINE).Path){return $env:MIR_TEST_ENGINE_SHA}
                    return (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToUpperInvariant()
                  }
                  $profile=Get-Content -LiteralPath $env:MIR_TEST_PROFILE -Raw|ConvertFrom-Json -AsHashtable
                  $parameters=@{Repo=$env:MIR_TEST_REPO;Profile=$profile;ProfileRows=@($profile.mods);Sources=@($env:MIR_TEST_SOURCES -split [IO.Path]::PathSeparator);EngineData=$env:MIR_TEST_ENGINE_DATA;Engine=$env:MIR_TEST_ENGINE;ExpectedMIRSha256=('A'*64)}
                  $value=Get-NativeContinuationFamiliesFixture @parameters
                  if($value.target -cne $env:MIR_TEST_TARGET -or $value.mir_version -cne $env:MIR_TEST_MIR){throw 'wrong admitted binding'}
                  function Refuse([scriptblock]$Change,[string]$Message){
                    $copy=Get-Content -LiteralPath $env:MIR_TEST_PROFILE -Raw|ConvertFrom-Json -AsHashtable
                    $opposing=@{};foreach($key in $parameters.Keys){$opposing[$key]=$parameters[$key]};$opposing.Profile=$copy;$opposing.ProfileRows=@($copy.mods)
                    & $Change $opposing $copy
                    $rejected=$false
                    try{Get-NativeContinuationFamiliesFixture @opposing|Out-Null}catch{$rejected=$_.Exception.Message.Contains($Message)}
                    if(-not $rejected){throw ('opponent admitted or failed for wrong reason: '+$Message)}
                  }
                  Refuse {param($p,$x)$x.kind='other'} 'profile metadata differs'
                  Refuse {param($p,$x)$p.ExpectedMIRSha256=('0'*64)} 'archive hash differs'
                  Refuse {param($p,$x)$p.Sources=@()} 'projected fixture sources differ'
                  Refuse {param($p,$x)$x.mods[0].version='0.0.0';$p.ProfileRows=@($x.mods)} 'selected closure differs'
                  $member=Join-Path $env:MIR_TEST_SOURCE 'control.lua';$bytes=[IO.File]::ReadAllBytes($member);[IO.File]::AppendAllText($member,"`n-- opponent")
                  Refuse {param($p,$x)} 'projected raw member differs';[IO.File]::WriteAllBytes($member,$bytes)
                  if($env:MIR_TEST_FACTORIO_PLUS -ceq 'True'){
                    Refuse {param($p,$x)$x.mods[2].enabled=$false;$p.ProfileRows=@($x.mods)} 'selected closure differs'
                  }
                '''
                env = dict(os.environ, MIR_TEST_RUNNER=str(RUNNER), MIR_TEST_PROFILE=str(profile_path),
                           MIR_TEST_REPO=str(repo), MIR_TEST_SOURCE=str(source), MIR_TEST_ENGINE_DATA=str(engine_data),
                           MIR_TEST_ENGINE=str(engine), MIR_TEST_ENGINE_SHA=expected["engine"],
                           MIR_TEST_TARGET=target, MIR_TEST_MIR=expected["mir"], MIR_TEST_FACTORIO_PLUS=str(factorio_plus),
                           MIR_TEST_SOURCES=os.pathsep.join(sources))
                result = subprocess.run(["pwsh", "-NoLogo", "-NoProfile", "-Command", script], cwd=ROOT,
                                        env=env, text=True, capture_output=True, check=False)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
