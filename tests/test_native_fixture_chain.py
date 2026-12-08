"""Bounded chain layout and create-once custody controls (no native launch)."""
import os
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class NativeFixtureChainControls(unittest.TestCase):
    def test_provenance_binds_actual_git_projection_and_frozen_asset(self):
        script = r'''
$ErrorActionPreference='Stop';Set-StrictMode -Version Latest
$tokens=$null;$errors=$null;$ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_RUNNER,[ref]$tokens,[ref]$errors)
foreach($name in @('Require','Assert-GitProjection','Get-ChainPlayerProvenance')){
 $node=@($ast.FindAll({param($n)$n-is[Management.Automation.Language.FunctionDefinitionAst]-and$n.Name-ceq$name},$true))
 if($node.Count-ne1){throw "missing $name"};Invoke-Expression $node[0].Extent.Text
}
$repo=$env:MIR_TEST_REPO;$projection=$env:MIR_TEST_PROJECTION;$commit=$env:MIR_TEST_COMMIT
$map=@{'actor.lua'='tests/fixtures/proof/actor.lua'}
Assert-GitProjection $repo $commit $projection $map
foreach($opponent in @('wrong-blob','wrong-commit','wrong-member')){
 $bad=$map.Clone();$selectedCommit=$commit
 if($opponent-ceq'wrong-blob'){$bad['actor.lua']='tests/fixtures/proof/opponent.lua'}
 if($opponent-ceq'wrong-commit'){$selectedCommit='0'*40}
 if($opponent-ceq'wrong-member'){$bad['extra.lua']='tests/fixtures/proof/actor.lua'}
 $refused=$false;try{Assert-GitProjection $repo $selectedCommit $projection $bad}catch{$refused=$true}
 if(-not$refused){throw "unverified projection accepted $opponent"}
}
$inventory=$env:MIR_TEST_INVENTORY;$candidate=$env:MIR_TEST_CANDIDATE
$p=@{runner=$repo;pins=@{$inventory=(Get-FileHash -LiteralPath $inventory).Hash;$candidate=(Get-FileHash -LiteralPath $candidate).Hash}}
$phase=@{inventory=$inventory;candidate=$candidate;target='f200'}
$actual=Get-ChainPlayerProvenance $p $phase
if($actual.commit-cne$commit-or$actual.tree-cne$env:MIR_TEST_TREE){throw 'wrong verified provenance'}
foreach($opponent in @('wrong-target','wrong-archive-pin','wrong-source-tree','missing-inventory-pin')){
 $bad=$phase.Clone();$packet=@{runner=$repo;pins=$p.pins.Clone()}
 if($opponent-ceq'wrong-target'){$bad.target='f210'}
 if($opponent-ceq'wrong-archive-pin'){$packet.pins[$candidate]='F'*64}
 if($opponent-ceq'missing-inventory-pin'){$packet.pins.Remove($inventory)}
 if($opponent-ceq'wrong-source-tree'){
  $old=[IO.File]::ReadAllText($inventory);$v=$old|ConvertFrom-Json -AsHashtable;$v.source.source_tree='0'*40
  [IO.File]::WriteAllText($inventory,($v|ConvertTo-Json -Depth 10))
 }
 $refused=$false;try{Get-ChainPlayerProvenance $packet $bad|Out-Null}catch{$refused=$true}
 if($opponent-ceq'wrong-source-tree'){[IO.File]::WriteAllText($inventory,$old)}
 if(-not$refused){throw "unverified player provenance accepted $opponent"}
}
'''
        with tempfile.TemporaryDirectory(prefix="mir-chain-provenance-") as work:
            root = Path(work)
            repo, projection = root / "repo", root / "projection"
            source = repo / "source"
            fixture = repo / "tests/fixtures/proof"
            for directory in (source, fixture, projection):
                directory.mkdir(parents=True)
            (source / "source.lua").write_bytes(b"return true\n")
            (fixture / "actor.lua").write_bytes(b"return 1\n")
            (fixture / "opponent.lua").write_bytes(b"return 2\n")
            (projection / "actor.lua").write_bytes(b"return 1\n")
            subprocess.run(["git", "init", "-q", str(repo)], check=True)
            subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
            subprocess.run(["git", "-C", str(repo), "-c", "user.name=Fixture",
                            "-c", "user.email=fixture@example.invalid", "commit", "-qm", "proof"], check=True)
            commit = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
            tree = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD:source"], text=True).strip()
            candidate, inventory = root / "more-infinite-research_5.0.20059.zip", root / "inventory.json"
            candidate.write_bytes(b"test archive identity")
            inventory.write_text(json.dumps({"kind": "MIR5ReleaseAssetInventoryV1", "source": {"commit": commit, "source_tree": tree},
                                             "assets": [{"name": candidate.name, "target": "f200",
                                                         "archive_sha256": hashlib.sha256(candidate.read_bytes()).hexdigest().upper(),
                                                         "bytes": candidate.stat().st_size}]}), encoding="utf-8")
            result = subprocess.run(["pwsh", "-NoProfile", "-NonInteractive", "-Command", script],
                                    env=dict(os.environ, MIR_TEST_RUNNER=str(ROOT / "tools/Invoke-NativeFixtureChain.ps1"),
                                             MIR_TEST_REPO=str(repo), MIR_TEST_PROJECTION=str(projection),
                                             MIR_TEST_COMMIT=commit, MIR_TEST_TREE=tree, MIR_TEST_INVENTORY=str(inventory),
                                             MIR_TEST_CANDIDATE=str(candidate)), capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_exact_same_edition_dependency_and_fresh_result(self):
        script = r'''
$ErrorActionPreference='Stop';Set-StrictMode -Version Latest
$tokens=$null;$errors=$null;$ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_RUNNER,[ref]$tokens,[ref]$errors)
if($errors.Count){throw 'parse failed'}
foreach($name in @('Require','Assert-ChainLayout','Save-ChainResult')){
 $node=@($ast.FindAll({param($n)$n-is[Management.Automation.Language.FunctionDefinitionAst]-and$n.Name-ceq$name},$true))
 if($node.Count-ne1){throw "missing $name"};Invoke-Expression $node[0].Extent.Text
}
$runner=Join-Path $env:MIR_TEST_ROOT 'runner'
$root=Join-Path $runner 'build/p/chain-r01';$control=Join-Path $runner 'build/tmp/chain-r01'
$job=Join-Path $env:MIR_TEST_ROOT 'native-dispatch-results/chain-r01';$result=Join-Path $job 'result.json';$data=Join-Path $job 'data'
function phase($name,$target,$previous){
 @{name=$name;target=$target;predecessor=$previous;control=(Join-Path $control $name);data=(Join-Path $data $name);
   archive_root=(Join-Path $root "archives/$name");fixture_source=(Join-Path $root "fixtures/$name");observer_source=''}
}
$p=@{runner=$runner;control_root=$control;result=$result;phases=@((phase 'first' 'f100' ''),(phase 'second' 'f100' 'first'),(phase 'third' 'f200' ''))}
Assert-ChainLayout $p $root $false
if(Test-Path -LiteralPath $job){throw 'plan created result job'}
foreach($name in @('execution-parent','result','wrong-control','outside-data','outside-archive','outside-fixture','outside-observer','duplicate','cycle','cross-edition','unknown-predecessor','unsafe-name')){
 $bad=($p|ConvertTo-Json -Depth 12)|ConvertFrom-Json -AsHashtable;$execution=$false
 switch($name){
  execution-parent {$execution=$true}
  result {$bad.result=Join-Path $job 'previous.json'}
  wrong-control {$bad.control_root=Join-Path $runner 'build/tmp/other'}
  outside-data {$bad.phases[1].data=Join-Path $job 'other'}
  outside-archive {$bad.phases[1].archive_root=$root}
  outside-fixture {$bad.phases[1].fixture_source=$root}
  outside-observer {$bad.phases[1].observer_source=$root}
  duplicate {$bad.phases[1]=$bad.phases[0]}
  cycle {$bad.phases[0].predecessor='second'}
  cross-edition {$bad.phases[1].target='f210'}
  unknown-predecessor {$bad.phases[1].predecessor='missing'}
  unsafe-name {$bad.phases[1].name='../outside'}
 }
 $refused=$false;try{Assert-ChainLayout $bad $root $execution}catch{$refused=$true}
 if(-not$refused){throw "chain admitted $name"}
}
[IO.Directory]::CreateDirectory($job)|Out-Null
Assert-ChainLayout $p $root $true
Save-ChainResult $result @{status='failed';reason='retained adverse'}
$before=[IO.File]::ReadAllText($result)
$refused=$false;try{Save-ChainResult $result @{status='passed'}}catch{$refused=$true}
if(-not$refused-or[IO.File]::ReadAllText($result)-cne$before){throw 'previous result overwritten'}
$refused=$false;try{Assert-ChainLayout $p $root $true}catch{$refused=$true}
if(-not$refused){throw 'already completed result admitted'}
'''
        with tempfile.TemporaryDirectory(prefix="mir-chain-plan-") as work:
            result = subprocess.run(["pwsh", "-NoProfile", "-NonInteractive", "-Command", script],
                                    env=dict(os.environ, MIR_TEST_RUNNER=str(ROOT / "tools/Invoke-NativeFixtureChain.ps1"),
                                             MIR_TEST_ROOT=work), capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
