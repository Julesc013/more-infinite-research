"""Exact input selection for the bounded ordinary stable patch anchor.

This is a host-only independent tuple/projection check, not a Factorio pass.
"""
import json
import os
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests/fixtures/stable-anchor-upgrade"
NAME = "mir-fixture-mir5-stable-anchor-upgrade"
MIR = "more-infinite-research"
FACTS = {
    "f100": ("1.0.0", "E4BB738FA201F3199AB150F9D782C938643CFD7DC5252D56275A4569750D589B",
             "C8BE140C777E1B8292D22AA25B59146E9272106A538995F340CC5BEE84CF6F5B",
             "003AB89F9C669FB6F2E7AB897C93EEB56B07EC78E8494719AAE1B9B61695A2D4"),
    "f110": ("1.1.110", "5E92C6FED40EB6EB5CBA607CBFE40880F5314EF08837265A0C8CB266CE642104",
             "9E5A176AEC521481B4B0CF1653225F58C3EB70C20BB2D62FC15489C5561B4797",
             "35BE59E13BDFDE395DA5B862303D9830F0A2F7268DD81F655DB7F4345622CFA6"),
    "f200": ("2.0.77", "C9AC91D318BDBCCE5AFAAC30D48F4B71DC38AF257712A5D4D4C4FEB625737198",
             "CBA44848811453E9D38B21BA41A99DD1CF895E518FF407C1CCA344EDE263903E",
             "7271136FCA0F57265959DF027078A6E3EFFD6836A77938C65189CA9327DD611B"),
    "f210": ("2.1.26", "41DB83B32D0818EA8B6097566ADE48E86DD7248B7E4995D3EDDEF9AE1CB3927D",
             "15BE14DCF6BF19A123CC5A663E99D3AF1D8F5AAACD3CEB46A05CA92B8879C7E2",
             "CA7C588EB21A04B0915C5107FAE3F6A0303A75877AEC29072DE85383FF60C426"),
}


class StableAnchorSelectionTests(unittest.TestCase):
    def test_runner_admits_only_exact_role_and_observes_payment_witness(self):
        script = r'''
$ErrorActionPreference='Stop';Set-StrictMode -Version Latest
$tokens=$null;$errors=$null;$ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_RUNNER,[ref]$tokens,[ref]$errors)
if($errors.Count){throw 'runner parse failed'}
foreach($name in @('Assert-Fixture','Get-StableAnchorSelection','Assert-StableAnchorWitness')){
 $node=@($ast.FindAll({param($n)$n-is[Management.Automation.Language.FunctionDefinitionAst]-and$n.Name-ceq$name},$true))
 if($node.Count-ne1){throw 'stable anchor function absent'}
 Invoke-Expression $node[0].Extent.Text
}
foreach($target in @('f100','f110','f200','f210')){
 foreach($role in @('source','successor')){
  $next=$role-ceq'successor'
  $file=Join-Path $env:MIR_TEST_PROFILES ("stable-anchor-upgrade-$target-$role.json")
  $p=Get-Content -LiteralPath $file -Raw|ConvertFrom-Json -AsHashtable
  $actor=$p.mods[2];$mir=$p.mods[1]
  $fixtureZip=$actor.name+'_'+$actor.version+'.zip';$mirZip=$mir.name+'_'+$mir.version+'.zip';$hash=$p.archive_sha256[$mirZip]
  $p.archive_sha256[$fixtureZip]='C'*64
  $input=if($next){'protected.zip'}else{''};$sha=if($next){'D'*64}else{''}
  $selection=Get-StableAnchorSelection $p $hash $input $sha 1 $false
  if($selection.role-cne$role-or$selection.target-cne$target-or$selection.legacy-ne($target-in@('f100','f110'))-or$selection.mir-cne$mir.version-or$selection.fixture_version-cne$actor.version){throw 'wrong admitted anchor'}
  foreach($opponent in @('roster','hash','fixture-hash','engine','role','target','mode','count','input','settings')){
   $bad=($p|ConvertTo-Json -Depth 12)|ConvertFrom-Json -AsHashtable;$badHash=$hash;$badInput=$input;$badSha=$sha;$badCount=1;$badMode=$false
   switch($opponent){
    roster {$bad.mods[0].version='1.0.1'}
    hash {$badHash='A'*64}
    fixture-hash {$bad.archive_sha256.Remove($fixtureZip)}
    engine {$bad.engine.version='0.0.0'}
    role {$bad.stage='other'}
    target {$bad.target=$target.ToUpperInvariant()}
    mode {$badMode=$true}
    count {$badCount=2}
    input {if($next){$badInput='';$badSha=''}else{$badInput='protected.zip';$badSha='D'*64}}
    settings {$bad.settings_mode='File'}
   }
   $refused=$false;try{Get-StableAnchorSelection $bad $badHash $badInput $badSha $badCount $badMode|Out-Null}catch{$refused=$true}
   if(-not$refused){throw "stable anchor selection accepted $target $role $opponent"}
  }
  foreach($phase in @('initial','reload')){
   $w=@{case='stable-anchor-upgrade';stage=$phase;target=$target;role=$role;mir=$selection.mir;fixture_version=$selection.fixture_version;
    actual_source_completions=1;actual_successor_completions=[int]$next;source_readback_before_successor_lab=$next;source_paid_units=8;
    partial_paid_units=4.0;successor_paid_units=if($next){12}else{0};level=if($next){3}else{2};next_price=if($next){32}else{16};
    startup_settings_checked=7;on_load_read_only=$phase-ceq'reload';mining_baseline=1;mining_bonus=if($next){1.1}else{1.05};
    foreign_saved_progress=.27;foreign_saved_progress_origin='fixture-seeded';foreign_enabled=$false;foreign_visible=$false;
    foreign_queue='braking-force-1';foreign_queue_progress=.42;queue=if($next){'braking-force-1'}else{'recipe-prod-research_character_mining_speed-1,braking-force-1'};
    current_progress=if($next){0}else{.25}}
   $representation=if($target-ceq'f210'){'count-excludes-stored'}else{'tool-stack'}
   foreach($pack in 'military-science-pack','utility-science-pack'){
    $w["first_${pack}_remaining"]=24;$w["source_${pack}_remaining"]=20;$w["source_${pack}_representation"]=$representation
    if($next){$w["successor_${pack}_remaining"]=20;$w["successor_${pack}_representation"]=$representation}
   }
   Assert-StableAnchorWitness ([pscustomobject]$w) $selection $phase
   foreach($key in @('partial_paid_units','mining_bonus','foreign_queue_progress','current_progress','source_military-science-pack_remaining','on_load_read_only')){
    $bad=$w.Clone();$bad[$key]=if($key-ceq'on_load_read_only'){-not$w[$key]}else{999}
    $refused=$false;try{Assert-StableAnchorWitness ([pscustomobject]$bad) $selection $phase}catch{$refused=$true}
    if(-not$refused){throw "stable anchor accepted incorrect $key"}
   }
  }
 }
}
'''
        result = subprocess.run(["pwsh", "-NoProfile", "-NonInteractive", "-Command", script],
                                env=dict(os.environ, MIR_TEST_RUNNER=str(ROOT / "tools/Invoke-NativeFixture.ps1"),
                                         MIR_TEST_PROFILES=str(ROOT / "tests/profiles")),
                                text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_single_shared_actor_and_five_member_projections(self):
        self.assertEqual({p.name for p in FIXTURE.glob("*.lua")},
                         {"control.lua", "settings-updates.lua", "data-final-fixes.lua"})
        expected_roles = {f"{target}-{stage}" for target in FACTS for stage in ("source", "successor")}
        self.assertEqual({p.name for p in FIXTURE.iterdir() if p.is_dir()}, expected_roles)
        for p in FIXTURE.iterdir():
            if p.is_dir():
                with self.subTest(projection=p.name):
                    self.assertEqual({member.name for member in p.iterdir()}, {"info.json", "plan.lua"})

    def test_exact_public_and_private_engine_and_stage_pairs(self):
        versions = set()
        for index, (target, (engine, engine_sha, public_sha, private_sha)) in enumerate(FACTS.items()):
            previous = f"0.{index * 2 + 1}.0"
            old_mir = f"5.0.{target[1:]}58"
            for stage_index, (stage, patch, archive_sha) in enumerate(
                    (("source", "58", public_sha), ("successor", "59", private_sha))):
                with self.subTest(target=target, stage=stage):
                    name = f"{target}-{stage}"
                    version = f"0.{index * 2 + stage_index + 1}.0"
                    mir = f"5.0.{target[1:]}{patch}"
                    line = ".".join(engine.split(".")[:2])
                    info = json.loads((FIXTURE / name / "info.json").read_text(encoding="utf-8"))
                    profile = json.loads((ROOT / f"tests/profiles/stable-anchor-upgrade-{name}.json").read_text(encoding="utf-8"))
                    self.assertEqual((info["name"], info["version"], info["factorio_version"]), (NAME, version, line))
                    self.assertEqual(info["dependencies"], [f"base = {engine}", f"{MIR} = {mir}"])
                    self.assertEqual((profile["schema"], profile["kind"], profile["target"], profile["stage"],
                                      profile["factorio_line"], profile["settings_mode"]),
                                     (1, "stable-anchor-upgrade", target, stage, line, "Defaults"))
                    self.assertEqual(profile["engine"], {"version": engine, "sha256": engine_sha})
                    self.assertEqual(profile["mods"], [{"name": n, "version": v, "enabled": True}
                                                       for n, v in (("base", engine), (MIR, mir), (NAME, version))])
                    self.assertEqual(profile["archive_sha256"], {f"{MIR}_{mir}.zip": archive_sha})
                    self.assertRegex(archive_sha, r"^[0-9A-F]{64}$")
                    self.assertRegex(engine_sha, r"^[0-9A-F]{64}$")
                    expected_plan = (f'return {{target="{target}",role="{stage}",engine="{engine}",mir="{mir}",source_mir="{old_mir}",\n'
                                     f'  fixture="{NAME}",version="{version}",prior="{previous}",legacy={str(index < 2).lower()}}}\n')
                    self.assertEqual((FIXTURE / name / "plan.lua").read_text(encoding="utf-8"), expected_plan)
                    self.assertNotIn(version, versions)
                    versions.add(version)
        self.assertEqual(len(versions), 8)


if __name__ == "__main__":
    unittest.main()
