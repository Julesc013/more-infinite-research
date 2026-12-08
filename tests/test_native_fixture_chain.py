"""Bounded chain layout and create-once custody controls (no native launch)."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class NativeFixtureChainControls(unittest.TestCase):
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
