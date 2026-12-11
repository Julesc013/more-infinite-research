"""Execute the real MIR-absence admission guard without launching Factorio."""
import json
import os
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]


class NativeFixtureModeControls(unittest.TestCase):
    def test_559_adopted_seed_handoff_preserves_exact_original_receipts(self):
        # Execute the real controller's pure JSON handoff and interval guard;
        # no engine, archive lease, profile activation or output is opened.
        script = r"""
$ErrorActionPreference='Stop';Set-StrictMode -Version Latest
$text=[IO.File]::ReadAllText($env:MIR_TEST_CONTROLLER)
function Section([string]$First,[string]$Last){
  $start=$text.IndexOf($First,[StringComparison]::Ordinal)
  $end=$text.IndexOf($Last,$start,[StringComparison]::Ordinal)
  if($start-lt0-or$end-le$start){throw 'controller handoff section missing'}
  [scriptblock]::Create($text.Substring($start,$end-$start))
}
function Assert-MIRActiveRuntime([bool]$Condition,[string]$Message){if(-not$Condition){throw $Message}}
function Reject([string]$Name,[scriptblock]$Action){$caught=$false;try{&$Action|Out-Null}catch{$caught=$true};if(-not$caught){throw "adverse handoff accepted: $Name"}}
$read=Section '$validated=$preflightOutput[0]' '$sourceTree='
$interval=Section 'if($adoptedSeeds.Count){' '$lease=$null'
$ids=@('repair-published','repair-candidate','agriculture-published-1','agriculture-candidate-defaults-1',
       'agriculture-published-32','agriculture-candidate-defaults-32','agriculture-published-128','agriculture-candidate-defaults-128')
$pin=[ordered]@{prior_plan=@{sha256=('A'*64)};prior_result=@{sha256=('B'*64)};seal=@{sha256=('C'*64)}}
$campaign=@{plan=[ordered]@{seed_adoption=$pin};profile_ids=$ids}
$rows=@(foreach($id in $ids){
  @{item=@{id='seed-'+$id;status='passed-private-native-active-seed-preparation';
    result=@{path='original/'+$id+'/result.json';sha256=('D'*64);bytes=1};
    adopted_from=@{prior_plan_sha256=('A'*64);prior_result_sha256=('B'*64);seal_sha256=('C'*64)}};
    active_seed=@{path='original/'+$id+'/save.zip';sha256=('E'*64);bytes=1}}
})
$packet=@{kind='exact-native-inputs-verified';adopted_seeds=$rows;prior_finished_utc='2026-12-09T02:20:00Z';adopted_measurements=@();prior_measurements_finished_utc=$null}
$preflightOutput=@(($packet|ConvertTo-Json -Depth 10 -Compress))
. $read
if($adoptedSeeds.Count-ne8-or$adoptedSeeds['seed-repair-published'].item.result.path-cne'original/repair-published/result.json' -or
   $adoptedSeeds['seed-repair-published'].item.adopted_from.seal_sha256-cne('C'*64)){throw 'old receipt or provenance changed'}
$summary=[ordered]@{started_utc='2026-12-09T03:00:00Z'}
. $interval
if($summary.seed_adoption.seal.sha256-cne('C'*64)){throw 'adoption provenance not retained'}
Reject 'overlapping interval' {$summary=[ordered]@{started_utc='2026-12-09T02:19:00Z'};. $interval}
$packet.adopted_seeds=@($rows[0..6])+@($rows[0]);$preflightOutput=@(($packet|ConvertTo-Json -Depth 10 -Compress))
Reject 'duplicate seed' {. $read}
$packet.adopted_seeds=$rows;$preflightOutput=@(($packet|ConvertTo-Json -Depth 10 -Compress))
$campaign.plan=[ordered]@{}
Reject 'undeclared adoption' {. $read}
$campaign.plan=[ordered]@{seed_adoption=$pin;measurement_adoption=$pin}
$schedule=@(1..68|ForEach-Object {@{id="sample-$_"}})
$prefix=@($ids|ForEach-Object {'pilot-'+$_})+@($schedule[0..35]|ForEach-Object {$_.id})
$measured=@(foreach($id in $prefix){@{item=@{id=$id;status='observed-not-performance-accepted';result=@{path='original/'+$id+'/result.json';sha256=('D'*64);bytes=1};adopted_from=@{prior_plan_sha256=('A'*64);prior_result_sha256=('B'*64);seal_sha256=('C'*64)}};pid=123}})
$packet.adopted_measurements=$measured;$packet.prior_measurements_finished_utc='2026-12-09T03:20:00Z'
$preflightOutput=@(($packet|ConvertTo-Json -Depth 10 -Compress))
. $read
if($adoptedMeasurements.Count-ne44-or$adoptedMeasurements[$prefix[-1]].item.result.path-cne('original/'+$prefix[-1]+'/result.json')){throw 'old measured receipt identity changed'}
$summary=[ordered]@{started_utc='2026-12-09T04:00:00Z'}
. $interval
if($summary.measurement_adoption.seal.sha256-cne('C'*64)){throw 'measurement provenance not retained'}
Reject 'overlapping measured interval' {$summary=[ordered]@{started_utc='2026-12-09T03:19:00Z'};. $interval}
$packet.adopted_measurements=@($measured[0..42])+@($measured[0])
$preflightOutput=@(($packet|ConvertTo-Json -Depth 10 -Compress))
Reject 'wrong measured prefix' {. $read}
"""
        result = subprocess.run(["pwsh", "-NoProfile", "-Command", script], cwd=ROOT,
                                env=dict(os.environ, MIR_TEST_CONTROLLER=str(ROOT / "tools/Invoke-ActiveRuntimeBenchmark.ps1")),
                                text=True, capture_output=True)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)

    def test_linux_paired_library_allocator_pin_has_only_server_and_all_six_scopes(self):
        script = r"""
$ErrorActionPreference='Stop';Set-StrictMode -Version Latest
. $env:MIR_TEST_ALLOCATOR_HELPER
function Reject([scriptblock]$Action,[string]$Expected){
  $caught=$null
  try{&$Action|Out-Null}catch{$caught=$_.Exception.Message}
  if($caught-ne$Expected){throw "unexpected adverse result: $caught"}
}
$pin=[ordered]@{path='/usr/lib/x86_64-linux-gnu/libjemalloc.so.2';sha256='51952FFE97354B56197C9B765582023D435CFBE1930B0C03B778BDB5FAA1FFF5';bytes=843416L}
$binding=Assert-MIRLinuxLibraryServerAllocatorDescriptor -Descriptor $pin
if($binding.path-cne$pin.path-or$binding.sha256-cne$pin.sha256-or$binding.bytes-ne$pin.bytes-or$binding.scope-cne'server-only'){throw 'exact server-only allocator pin differs'}
$allSix=[ordered]@{path=$pin.path;sha256=$pin.sha256;bytes=$pin.bytes;scope='all-six'}
$allSixBinding=Assert-MIRLinuxLibraryServerAllocatorDescriptor -Descriptor $allSix
if($allSixBinding.scope-cne'all-six'){throw 'exact all-six allocator scope differs'}
foreach($field in ('path','sha256','bytes')){
  $bad=@{};foreach($key in $pin.Keys){$bad[$key]=$pin[$key]}
  $bad[$field]='unadmitted'
  Reject {Assert-MIRLinuxLibraryServerAllocatorDescriptor -Descriptor $bad} '[mir5-linux-library-server-allocator-descriptor]'
}
$bad=@{};foreach($key in $pin.Keys){$bad[$key]=$pin[$key]};$bad['tuning']='anything'
Reject {Assert-MIRLinuxLibraryServerAllocatorDescriptor -Descriptor $bad} '[mir5-linux-library-server-allocator-descriptor]'
if((Assert-MIRLinuxLibraryServerAllocatorDescriptor -Descriptor ([ordered]@{path=$pin.path;sha256=$pin.sha256;bytes=$pin.bytes;scope='server-only'})).scope-cne'server-only'){throw 'explicit normalized server-only scope differs'}
foreach($scope in @('ALL-SIX','all-six ','other')){
  $bad=[ordered]@{path=$pin.path;sha256=$pin.sha256;bytes=$pin.bytes;scope=$scope}
  Reject {Assert-MIRLinuxLibraryServerAllocatorDescriptor -Descriptor $bad} '[mir5-linux-library-server-allocator-descriptor]'
}
foreach($scope in @($null,0)){
  $bad=[ordered]@{path=$pin.path;sha256=$pin.sha256;bytes=$pin.bytes;scope=$scope}
  Reject {Assert-MIRLinuxLibraryServerAllocatorDescriptor -Descriptor $bad} '[mir5-linux-library-server-allocator-descriptor]'
}
$bad=[ordered]@{path=$pin.path;sha256=$pin.sha256;bytes=$pin.bytes;scope=[string[]]@('all-six')}
Reject {Assert-MIRLinuxLibraryServerAllocatorDescriptor -Descriptor $bad} '[mir5-linux-library-server-allocator-descriptor]'
$engine='09D06EE8543BE7363DD7B061A943D377121D7941E6D3552F32E341D13AFD80A3'
Assert-MIRLinuxLibraryServerAllocatorContext -Linux $true -FixtureCase library-paired-browser -EngineSha256 $engine -PrivateDisplays $true -CollectMemory $true -CollectLifetimePeaks $true
foreach($case in @(
  @{Linux=$false;FixtureCase='library-paired-browser';EngineSha256=$engine;PrivateDisplays=$true;CollectMemory=$true;CollectLifetimePeaks=$true},
  @{Linux=$true;FixtureCase='library-multiplayer';EngineSha256=$engine;PrivateDisplays=$true;CollectMemory=$true;CollectLifetimePeaks=$true},
  @{Linux=$true;FixtureCase='library-paired-browser';EngineSha256='other';PrivateDisplays=$true;CollectMemory=$true;CollectLifetimePeaks=$true},
  @{Linux=$true;FixtureCase='library-paired-browser';EngineSha256=$engine;PrivateDisplays=$false;CollectMemory=$true;CollectLifetimePeaks=$true},
  @{Linux=$true;FixtureCase='library-paired-browser';EngineSha256=$engine;PrivateDisplays=$true;CollectMemory=$false;CollectLifetimePeaks=$true},
  @{Linux=$true;FixtureCase='library-paired-browser';EngineSha256=$engine;PrivateDisplays=$true;CollectMemory=$true;CollectLifetimePeaks=$false})){
  Reject {Assert-MIRLinuxLibraryServerAllocatorContext @case} '[mir5-linux-library-server-allocator-context]'
}
foreach($actor in @('server-initial','server-restart','client-initial-en','client-initial-de','client-restart-en','client-restart-de')){
  $start=[Diagnostics.ProcessStartInfo]::new()
  $start.Environment.Clear()
  $start.Environment['EXISTING']='stock'
  Set-MIRLinuxLibraryServerAllocatorEnvironment -Descriptor $binding -Actor $actor -Environment $start.Environment
  if($start.Environment['EXISTING']-cne'stock'){throw 'stock environment changed'}
  if($actor.StartsWith('server-')){
    if($start.Environment['LD_PRELOAD']-cne$binding.path-or$start.Environment.Count-ne2){throw 'server control differs'}
  }elseif($start.Environment.ContainsKey('LD_PRELOAD')-or$start.Environment.Count-ne1){throw 'client gained loader control'}
  if($null-ne(Get-MIRLinuxLibraryServerAllocatorPreExecPlan -Descriptor $binding -Actor $actor)){throw 'server-only control gained taskset launch'}
  $allSixStart=[Diagnostics.ProcessStartInfo]::new();$allSixStart.Environment.Clear();$allSixStart.Environment['EXISTING']='stock'
  Set-MIRLinuxLibraryServerAllocatorEnvironment -Descriptor $allSixBinding -Actor $actor -Environment $allSixStart.Environment
  if($allSixStart.Environment['EXISTING']-cne'stock'-or$allSixStart.Environment['LD_PRELOAD']-cne$allSixBinding.path-or$allSixStart.Environment.Count-ne2){throw 'all-six loader control differs'}
  $plan=Get-MIRLinuxLibraryServerAllocatorPreExecPlan -Descriptor $allSixBinding -Actor $actor
  $expected=if($actor.StartsWith('server-')){'1,5'}else{'0-7'}
  if($plan.cpu_mask-cne$expected-or$plan.Keys.Count-ne1){throw 'all-six fixed CPU mask differs'}
}
foreach($actor in @('helper','observer','server-extra','client-rejoin-en')){
  Reject {Set-MIRLinuxLibraryServerAllocatorEnvironment -Descriptor $binding -Actor $actor -Environment @{}} '[mir5-linux-library-server-allocator-actor]'
  Reject {Get-MIRLinuxLibraryServerAllocatorPreExecPlan -Descriptor $allSixBinding -Actor $actor} '[mir5-linux-library-server-allocator-actor]'
}
foreach($variable in ('LD_PRELOAD','MALLOC_CONF','GLIBC_TUNABLES')){
  $envs=@{$variable='foreign'}
  Reject {Set-MIRLinuxLibraryServerAllocatorEnvironment -Descriptor $binding -Actor 'client-initial-en' -Environment $envs} '[mir5-linux-library-server-allocator-inherited-environment]'
  Reject {Set-MIRLinuxLibraryServerAllocatorEnvironment -Descriptor $binding -Actor 'server-initial' -Environment $envs} '[mir5-linux-library-server-allocator-inherited-environment]'
}
"""
        result = subprocess.run(["pwsh", "-NoProfile", "-Command", script], cwd=ROOT,
                                env=dict(os.environ, MIR_TEST_ALLOCATOR_HELPER=str(ROOT / "tools/lib/validation/LinuxLibraryServerAllocator.ps1")),
                                text=True, capture_output=True)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        wrapper = (ROOT / "tools/Invoke-MultiplayerFixture.ps1").read_text()
        session = (ROOT / "tools/Invoke-MultiplayerSession.ps1").read_text()
        self.assertIn("$spec.linux_server_allocator=$linuxServerAllocatorBinding", wrapper)
        self.assertIn("if($useSessionStorage -or $null-ne$linuxServerAllocatorBinding){$sessionArguments+=@('-ExpectedSpecSha256'", wrapper)
        self.assertIn("Get-MIRLinuxLibraryServerAllocatorBinding -Descriptor $spec.linux_server_allocator", session)
        # Only Start-Native owns the optional native peer injection and its
        # fixed pre-exec wrapper. Private-display and helper launches remain
        # outside this body.
        body = session.split("function Start-Native(", 1)[1].split("function Read-DisplayReady(", 1)[0]
        self.assertEqual(1, session.count("Set-MIRLinuxLibraryServerAllocatorEnvironment"))
        self.assertEqual(1, session.count("Get-MIRLinuxLibraryServerAllocatorPreExecLaunch"))
        self.assertEqual(1, session.count("Assert-MIRLinuxLibraryServerAllocatorPostExecIdentity"))
        self.assertIn("if($null-ne$linuxServerAllocatorBinding)", body)
        self.assertLess(body.index("Set-MIRLinuxLibraryServerAllocatorEnvironment"), body.index("$process.Start()"))
        self.assertIn("$start.FileName=[string]$preExecLaunch.path", body)
        self.assertIn("@($preExecLaunch.arguments)+@($engine)", body)
        self.assertLess(body.index("Assert-MIRLinuxLibraryServerAllocatorPostExecIdentity"), body.index("Register-MIROwnedProcessMemoryProcess"))
        self.assertIn("$result.linux_allocator_pre_exec=$launches", session)
        self.assertIn("start_ticks=[int64]$identity.Value.start_ticks", session)
        helper = (ROOT / "tools/lib/validation/LinuxLibraryServerAllocator.ps1").read_text()
        self.assertIn("$taskset='/usr/bin/taskset'", helper)
        self.assertIn("Read-MIRLinuxOwnedProcessStat -ProcessId $Process.Id -IncludeParentProcessId", helper)
        self.assertIn("Get-MIRLinuxLibraryServerAllocatorOwnerIdentity", helper)
        self.assertIn("$ownerProcessId=$PID", helper)
        self.assertIn("Read-MIRLinuxLibraryServerAllocatorExecutableTarget -ProcessId ([int]$owner.pid)", helper)
        self.assertIn("$identity.parent_pid-ne$owner.pid", helper)
        self.assertIn("start_ticks=[int64]$initial.start_ticks", helper)

    def test_allocator_postexec_accepts_only_exact_owned_preexec_then_taskset_or_engine(self):
        # Host double of the narrow post-exec readback only. It uses a real
        # harmless current process, but no taskset/Factorio/native fixture.
        script = r"""
$ErrorActionPreference='Stop';Set-StrictMode -Version Latest
. $env:MIR_TEST_ALLOCATOR_HELPER
function Reject([scriptblock]$Action,[string]$Expected){
  $caught=$null;try{&$Action|Out-Null}catch{$caught=$_.Exception.Message}
  if($caught-ne$Expected){throw "unexpected adverse result: $caught"}
}
$script:process=[Diagnostics.Process]::GetCurrentProcess();$script:childStatCalls=0;$script:driftAt=0;$script:targets=@();$script:targetIndex=0;$script:expired=$false
$script:ownerPid=424242;$script:ownerStart=666;$script:childParent=$script:ownerPid;$script:ownerImage=$null
function Get-MIRLinuxLibraryServerAllocatorPreExecLaunch {
  param($Descriptor,[string]$Actor)
  [ordered]@{path='/usr/bin/taskset';arguments=@('-c','0-7')}
}
function Get-MIRLinuxLibraryServerAllocatorOwnerIdentity {
  [ordered]@{pid=$script:ownerPid;start_ticks=[long]$script:ownerStart}
}
function Assert-MIRLinuxLibraryServerAllocatorSameOwnerIdentity {
  param($Expected)
  if($Expected.pid-ne$script:ownerPid-or$Expected.start_ticks-ne$script:ownerStart){throw '[mir5-linux-library-server-allocator-taskset-exec-identity]'}
  [ordered]@{pid=$script:ownerPid;start_ticks=[long]$script:ownerStart}
}
function Read-MIRLinuxOwnedProcessStat {
  param([int]$ProcessId,[switch]$IncludeParentProcessId)
  if($ProcessId-eq$script:ownerPid){return [pscustomobject]@{pid=$ProcessId;state='R';parent_pid=1L;start_ticks=[long]$script:ownerStart}}
  $script:childStatCalls++
  [pscustomobject]@{pid=$ProcessId;state='R';parent_pid=[long]$script:childParent;start_ticks=[long]$(if($script:driftAt-ne0-and$script:childStatCalls-ge$script:driftAt){778}else{777})}
}
function Read-MIRLinuxLibraryServerAllocatorExecutableTarget {
  param([int]$ProcessId)
  if($ProcessId-eq$script:ownerPid){return [pscustomobject]@{status='observed';target=$script:ownerImage}}
  $value=$script:targets[[Math]::Min($script:targetIndex,$script:targets.Count-1)];$script:targetIndex++
  if($value-ceq'unavailable'){return [pscustomobject]@{status='unavailable';reason='io'}}
  if($value-ceq'permission'){throw [UnauthorizedAccessException]::new('denied')}
  return [pscustomobject]@{status='observed';target=$value}
}
function Get-MIRLinuxLibraryServerAllocatorPostExecDeadline {if($script:expired){[DateTime]::UtcNow.AddMilliseconds(-1)}else{[DateTime]::UtcNow.AddSeconds(1)}}
$script:ownerImage=(Get-Item -LiteralPath (Join-Path $PSHOME $(if($IsWindows){'pwsh.exe'}else{'pwsh'}))).FullName
$engine=(Get-Item -LiteralPath (Join-Path $PSHOME 'System.Management.Automation.dll')).FullName
$descriptor=[ordered]@{path='/usr/lib/x86_64-linux-gnu/libjemalloc.so.2';sha256='51952FFE97354B56197C9B765582023D435CFBE1930B0C03B778BDB5FAA1FFF5';bytes=843416L;scope='all-six'}
$script:targets=@($script:ownerImage,'/usr/bin/taskset',$engine);$script:targetIndex=0;$script:childStatCalls=0;$script:childParent=$script:ownerPid;$script:driftAt=0;$script:expired=$false
$receipt=Assert-MIRLinuxLibraryServerAllocatorPostExecIdentity -Descriptor $descriptor -Actor client-initial-de -Process $script:process -Engine $engine
if($receipt.pid-ne$script:process.Id-or$receipt.start_ticks-ne777-or$receipt.executable-cne$engine-or$receipt.cpu_mask-cne'0-7'-or$receipt.exe_read_attempts-ne3-or$receipt.exe_unavailable_count-ne0){throw 'owned pre-exec then taskset readback differs'}
$script:targets=@('/usr/bin/taskset',$engine);$script:targetIndex=0;$script:childStatCalls=0;$script:childParent=$script:ownerPid;$script:driftAt=0
$skipReceipt=Assert-MIRLinuxLibraryServerAllocatorPostExecIdentity -Descriptor $descriptor -Actor client-initial-de -Process $script:process -Engine $engine
if($skipReceipt.exe_read_attempts-ne2-or$skipReceipt.exe_unavailable_count-ne0){throw 'taskset skip readback differs'}
$script:targets=@($engine);$script:targetIndex=0;$script:childStatCalls=0;$script:childParent=$script:ownerPid;$script:driftAt=0
$engineReceipt=Assert-MIRLinuxLibraryServerAllocatorPostExecIdentity -Descriptor $descriptor -Actor client-initial-de -Process $script:process -Engine $engine
if($engineReceipt.exe_read_attempts-ne1){throw 'engine skip readback differs'}
$script:ownerPid=$script:process.Id;$script:targets=@($engine);$script:targetIndex=0;$script:childStatCalls=0;$script:childParent=$script:ownerPid;$script:driftAt=0
Reject {Assert-MIRLinuxLibraryServerAllocatorPostExecIdentity -Descriptor $descriptor -Actor client-initial-de -Process $script:process -Engine $engine} '[mir5-linux-library-server-allocator-taskset-exec-identity]'
$script:ownerPid=424242
$script:targets=@('/bin/sh');$script:targetIndex=0;$script:childStatCalls=0;$script:childParent=$script:ownerPid;$script:driftAt=0
Reject {Assert-MIRLinuxLibraryServerAllocatorPostExecIdentity -Descriptor $descriptor -Actor client-initial-de -Process $script:process -Engine $engine} '[mir5-linux-library-server-allocator-taskset-exec-target] /bin/sh'
$script:targets=@($script:ownerImage);$script:targetIndex=0;$script:childStatCalls=0;$script:childParent=424243;$script:driftAt=0
Reject {Assert-MIRLinuxLibraryServerAllocatorPostExecIdentity -Descriptor $descriptor -Actor client-initial-de -Process $script:process -Engine $engine} '[mir5-linux-library-server-allocator-taskset-exec-identity]'
$script:targets=@('/usr/bin/taskset',$script:ownerImage);$script:targetIndex=0;$script:childStatCalls=0;$script:childParent=$script:ownerPid;$script:driftAt=0
Reject {Assert-MIRLinuxLibraryServerAllocatorPostExecIdentity -Descriptor $descriptor -Actor client-initial-de -Process $script:process -Engine $engine} ('[mir5-linux-library-server-allocator-taskset-exec-reversal] '+$script:ownerImage)
$script:targets=@($engine);$script:targetIndex=0;$script:childStatCalls=0;$script:childParent=$script:ownerPid;$script:driftAt=2
Reject {Assert-MIRLinuxLibraryServerAllocatorPostExecIdentity -Descriptor $descriptor -Actor client-initial-de -Process $script:process -Engine $engine} '[mir5-linux-library-server-allocator-taskset-exec-identity]'
$script:targets=@('unavailable');$script:targetIndex=0;$script:childStatCalls=0;$script:childParent=$script:ownerPid;$script:driftAt=0;$script:expired=$true
Reject {Assert-MIRLinuxLibraryServerAllocatorPostExecIdentity -Descriptor $descriptor -Actor client-initial-de -Process $script:process -Engine $engine} '[mir5-linux-library-server-allocator-taskset-exec-timeout] attempts=1 unavailable=1 last=io'
$script:targets=@('permission');$script:targetIndex=0;$script:childStatCalls=0;$script:childParent=$script:ownerPid;$script:driftAt=0;$script:expired=$false
Reject {Assert-MIRLinuxLibraryServerAllocatorPostExecIdentity -Descriptor $descriptor -Actor client-initial-de -Process $script:process -Engine $engine} 'denied'
"""
        result = subprocess.run(["pwsh", "-NoProfile", "-Command", script], cwd=ROOT,
                                env=dict(os.environ, MIR_TEST_ALLOCATOR_HELPER=str(ROOT / "tools/lib/validation/LinuxLibraryServerAllocator.ps1")),
                                text=True, capture_output=True)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)

    def test_allocator_parent_projection_is_opt_in_and_rejects_unusable_proc_parent(self):
        # The normal sampler receipt deliberately retains its existing shape;
        # only the allocator asks the shared procfs reader for a direct parent.
        script = r"""
$ErrorActionPreference='Stop';Set-StrictMode -Version Latest
. $env:MIR_TEST_OWNED_PROCESS_SAMPLER
function Reject([scriptblock]$Action){
  try{&$Action|Out-Null}catch{return}
  throw 'expected proc parent rejection'
}
$fields=@('S','432')+@(1..17|ForEach-Object{'0'})+@('777')
$text='234 (owned task) '+($fields-join' ')
$ordinary=ConvertFrom-MIRLinuxOwnedProcessStat -Text $text -ProcessId 234
if($ordinary.PSObject.Properties.Name-ccontains'parent_pid'){throw 'ordinary proc projection gained parent'}
$withParent=ConvertFrom-MIRLinuxOwnedProcessStat -Text $text -ProcessId 234 -IncludeParentProcessId
if($withParent.pid-ne234-or$withParent.state-cne'S'-or$withParent.parent_pid-ne432-or$withParent.start_ticks-ne777){throw 'parent proc projection differs'}
foreach($parent in @('0','bad')){
  $bad=@('S',$parent)+@(1..17|ForEach-Object{'0'})+@('777')
  Reject {ConvertFrom-MIRLinuxOwnedProcessStat -Text ('234 (owned task) '+($bad-join' ')) -ProcessId 234 -IncludeParentProcessId}
}
"""
        result = subprocess.run(["pwsh", "-NoProfile", "-Command", script], cwd=ROOT,
                                env=dict(os.environ, MIR_TEST_OWNED_PROCESS_SAMPLER=str(ROOT / "tools/lib/validation/OwnedProcessMemorySampler.ps1")),
                                text=True, capture_output=True)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)

    def test_559_linux_campaign_gate_reads_real_marker_timing_and_schedule_functions(self):
        # Static PowerShell AST extraction executes only the pure controller
        # functions. No library, engine, process, output or lease is opened.
        script = r"""
$ErrorActionPreference='Stop'; Set-StrictMode -Version Latest
$tokens=$null; $errors=$null
$ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_CONTROLLER,[ref]$tokens,[ref]$errors)
if($errors.Count){throw 'controller parser refused'}
foreach($name in @('Assert-MIRActiveRuntime','Read-MIRActiveRuntimeTiming','Read-MIRActiveRuntimeMarker','Read-MIRActiveRuntimeMarkerPair','Read-MIRActiveRuntimeMarkerChannels','Assert-MIRActiveRuntimePhysical','Get-MIRActiveRuntimeProfileId','Assert-MIRActiveRuntimeRunOrder','Get-MIRActiveRuntimeFile','Add-MIRActiveRuntimeAdoptedMeasurement')){
  $nodes=@($ast.FindAll({param($n)$n-is[Management.Automation.Language.FunctionDefinitionAst]-and$n.Name-ceq$name},$true))
  if($nodes.Count-ne1){throw "expected one controller function: $name"}
  Invoke-Expression $nodes[0].Extent.Text
}
function Reject([scriptblock]$Action){
  $ok=$false
  try{&$Action | Out-Null}catch{$ok=$true}
  if(-not$ok){throw 'adverse gate was accepted'}
}
$timingText="Performed 25000 updates in 12500.000 ms"+[char]10+"avg: 0.500 ms, min: 0.100 ms, max: 1.000 ms"
$timing=Read-MIRActiveRuntimeTiming $timingText
if($timing.updates-ne25000-or$timing.average_milliseconds_per_tick-ne0.5){throw 'timing parse differs'}
Reject {Read-MIRActiveRuntimeTiming ($timingText.Replace('25000','24999'))}
Reject {Read-MIRActiveRuntimeTiming ($timingText+[char]10+$timingText)}
Reject {Read-MIRActiveRuntimeTiming ($timingText.Replace('0.500','0.750'))}
Reject {Read-MIRActiveRuntimeTiming ($timingText.Replace('0.100','1.100'))}
$repair=[ordered]@{kind='repair-stress';stage='complete';status='passed';witnesses=[ordered]@{total_eligible_walls=1000;first_capacity_walls=256;eligible_overflow_walls=744;initial_changed=256;pending_physical_work=$false;reactivation_changed=8}}
$markerText='[MIR5_RUNTIME_ACTIVE] '+($repair|ConvertTo-Json -Compress -Depth 10)
$startRepair=[ordered]@{kind='repair-stress';stage='start';status='pending';witnesses=@{pending_physical_work=$true}}
$startText='[MIR5_RUNTIME_ACTIVE] '+($startRepair|ConvertTo-Json -Compress)
$pair=$startText+[char]10+$markerText
$sanitized=Read-MIRActiveRuntimeMarkerChannels $pair $timingText 'repair-stress'
if($sanitized.channels.stdout-cne'timing-only'-or$sanitized.channels.native_log-cne'start-complete'){throw 'sanitized stdout channel differs'}
$both=Read-MIRActiveRuntimeMarkerChannels $pair ($pair+[char]10+$timingText) 'repair-stress'
if($both.channels.stdout-cne'matching-start-complete'){throw 'matching stdout channel differs'}
foreach($opponent in @($startText,$markerText,($pair+[char]10+$startText),($pair.Replace('"reactivation_changed":8','"reactivation_changed":7')),($pair+[char]10+'[MIR5_RUNTIME_ACTIVE] malformed'))){
  Reject {Read-MIRActiveRuntimeMarkerChannels $pair $opponent 'repair-stress'}
}
Reject {Read-MIRActiveRuntimeMarkerChannels $markerText $timingText 'repair-stress'}
$parsed=Read-MIRActiveRuntimeMarker $markerText 'repair-stress' complete
Assert-MIRActiveRuntimePhysical $parsed 'repair-stress' complete published 0
Reject {Read-MIRActiveRuntimeMarker ($markerText+[char]10+$markerText) 'repair-stress' complete}
Reject {Read-MIRActiveRuntimeMarker ($markerText.Replace('"status":"passed"','"status":"pending","status":"passed"')) 'repair-stress' complete}
Reject {Read-MIRActiveRuntimeMarker $markerText 'repair-stress' start}
$parsed.witnesses.reactivation_changed=7
Reject {Assert-MIRActiveRuntimePhysical $parsed 'repair-stress' complete published 0}
$ag=[ordered]@{kind='agriculture-scale';stage='start';status='pending';witnesses=[ordered]@{tier=32;arm='candidate-defaults-mir5';real_lab_agriculture_completions=2;pending_physical_work=$true;native_towers=@{player=32;foreign_zero_research=32};native_planting_events=@{observed=0;expected=64}}}
Assert-MIRActiveRuntimePhysical $ag 'agriculture-scale' start 'candidate-defaults' 32
Reject {Assert-MIRActiveRuntimePhysical $ag 'agriculture-scale' start 'published' 32}
Reject {Assert-MIRActiveRuntimePhysical $ag 'agriculture-scale' start 'candidate-defaults' 128}
$ag.witnesses.native_planting_events.observed=1
Reject {Assert-MIRActiveRuntimePhysical $ag 'agriculture-scale' start 'candidate-defaults' 32}
$profiles=@('repair-published','repair-candidate','agriculture-published-1','agriculture-candidate-defaults-1','agriculture-published-32','agriculture-candidate-defaults-32','agriculture-published-128','agriculture-candidate-defaults-128')
$schedule=@(1..68|ForEach-Object {@{id="sample-$_"}})
$runs=@($profiles|ForEach-Object {@{id="seed-$_"}})+@($profiles|ForEach-Object {@{id="pilot-$_"}})+$schedule
Assert-MIRActiveRuntimeRunOrder -ProfileIds $profiles -Schedule $schedule -Runs $runs
$wrong=@($runs);$wrong[16]=@{id='replacement'}
Reject {Assert-MIRActiveRuntimeRunOrder -ProfileIds $profiles -Schedule $schedule -Runs $wrong}
Reject {Assert-MIRActiveRuntimeRunOrder -ProfileIds $profiles -Schedule $schedule -Runs $runs[0..82]}
if((Get-MIRActiveRuntimeProfileId @{scenario='repair-active';arm='candidate';tier=0})-cne'repair-candidate'){throw 'repair mapping differs'}
if((Get-MIRActiveRuntimeProfileId @{scenario='agriculture-active';arm='candidate-defaults';tier=128})-cne'agriculture-candidate-defaults-128'){throw 'agriculture mapping differs'}
$ref=Get-MIRActiveRuntimeFile (Join-Path $PWD 'tests/profiles/runtime-frozen559-repair-published-f210-2123-linux.json')
$source=[ordered]@{item=[ordered]@{id='pilot-repair-published';status='observed-not-performance-accepted';result=$ref;adopted_from=@{prior_plan_sha256='original'}};pid=12345}
$summary=[ordered]@{completed=@()}
$pids=[Collections.Generic.HashSet[int]]::new()
Add-MIRActiveRuntimeAdoptedMeasurement $source $summary $pids
if($summary.completed.Count-ne1-or$summary.completed[0].result.path-cne$ref.path-or$summary.completed[0].adopted_from.prior_plan_sha256-cne'original'){throw 'adoption must retain original receipt identity'}
Reject {Add-MIRActiveRuntimeAdoptedMeasurement $source $summary $pids}
$source.pid=12346
$source.item.result.sha256='incorrect'
Reject {Add-MIRActiveRuntimeAdoptedMeasurement $source $summary $pids}
if($summary.completed.Count-ne1-or$pids.Count-ne1){throw 'adverse attempt changed adopted result/pid count'}

"""
        result = subprocess.run(["pwsh", "-NoProfile", "-Command", script], cwd=ROOT,
                                env=dict(os.environ, MIR_TEST_CONTROLLER=str(ROOT / "tools/Invoke-ActiveRuntimeBenchmark.ps1")),
                                text=True, capture_output=True)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)

    def test_559_linux_profiles_bind_exact_measured_roster(self):
        files = sorted((ROOT / "tests/profiles").glob("runtime-frozen559-*-f210-2123-linux.json"))
        self.assertEqual(8, len(files))
        seen = set()
        official = {name: "2.1.23" for name in ("base", "elevated-rails", "quality", "recycler", "space-age")}
        for path in files:
            value = json.loads(path.read_text())
            candidate = "candidate" in path.name
            mir = "5.0.21059" if candidate else "4.7.21002"
            expected = dict(official, **{"more-infinite-research": mir, "mir-fixture-mir5-active-mods-observer": "0.1.0"})
            if "-repair-" in path.name:
                workload = "repair-stress"
                expected["mir-fixture-mir5-repair-stress"] = "0.2.5" if candidate else "0.1.1"
                expected["mir-fixture-mir5-repair-stress-active"] = "0.1.0"
            else:
                tier = int(path.name.split("-f210")[0].split("-")[-1])
                workload = "agriculture-scale-" + str(tier)
                expected.update({"mir-fixture-mir5-agriculture-scale": "0.1.6",
                                 "mir-fixture-mir5-agriculture-scale-paired": "0.1.0",
                                 f"mir-fixture-mir5-agriculture-scale-matched-tier-{tier}": "0.1.0",
                                 "mir-fixture-mir5-agriculture-scale-active": "0.1.0"})
                expected["mir-fixture-mir5-agriculture-scale-arm-" + ("candidate-defaults" if candidate else "published")] = "0.1.5" if candidate else "0.1.1"
            seen.add((workload, candidate))
            self.assertEqual({"version": "2.1.23", "sha256": "D6A900050FA17F44AADAD036A0E044043CFF7EF9B72DE8B690DADED3570681BA"}, value["engine"])
            self.assertEqual("Defaults", value["settings_mode"])
            self.assertEqual(len(expected), len(value["mods"]))
            self.assertTrue(all(row["enabled"] is True for row in value["mods"]))
            self.assertEqual(expected, {row["name"]: row["version"] for row in value["mods"]})
            self.assertEqual("CA7C588EB21A04B0915C5107FAE3F6A0303A75877AEC29072DE85383FF60C426" if candidate else
                             "A4BB8F47232C689B267EF434F557187A8795C47280FA464169DE917FB579517F",
                             value["archive_sha256"][f"more-infinite-research_{mir}.zip"])
            self.assertEqual("A15A7D628D66953D2E0C4D4FA288F47CBF9C5678327C7EB3D23ADB5DC78331C0",
                             value["archive_sha256"]["mir-fixture-mir5-active-mods-observer_0.1.0.zip"])
        self.assertEqual({(w, c) for w in ("repair-stress", "agriculture-scale-1", "agriculture-scale-32", "agriculture-scale-128") for c in (True, False)}, seen)

    def test_matched_active_profiles_keep_prior_548_557_and_refuse_wrong_559_identities(self):
        # Independent literal release tuples; these are selection controls, not native results.
        cases = []

        def add(kind, mir, core, active="0.1.0", arm=None, tier=None, accepted=True):
            stem = "mir-fixture-mir5-" + kind
            rows = [{"name": stem, "version": core, "enabled": True}]
            if active is not None:
                rows.append({"name": stem + "-active", "version": active, "enabled": True})
            if arm is not None:
                role = "published" if mir == "4.7.21002" else "candidate-defaults"
                rows.append({"name": stem + "-arm-" + role, "version": arm, "enabled": True})
            if tier is not None:
                rows.append({"name": stem + "-paired", "version": "0.1.0", "enabled": True})
                rows.append({"name": stem + f"-matched-tier-{tier}", "version": "0.1.0", "enabled": True})
            cases.append(dict(kind=kind, mir=mir, rows=rows, accepted=accepted))

        for mir, repair, agriculture, defaults in (("5.0.21048", "0.2.3", "0.1.4", "0.1.3"),
                                                    ("5.0.21057", "0.2.4", "0.1.5", "0.1.4")):
            add("repair-stress", "4.7.21002", "0.1.0")
            add("repair-stress", mir, repair)
            for tier in (1, 32, 128):
                add("agriculture-scale", "4.7.21002", agriculture, arm="0.1.0", tier=tier)
                add("agriculture-scale", mir, agriculture, arm=defaults, tier=tier)
        add("repair-stress", "5.0.21057", "0.2.3", accepted=False)
        add("agriculture-scale", "5.0.21057", "0.1.4", arm="0.1.4", tier=1, accepted=False)
        add("agriculture-scale", "5.0.21057", "0.1.5", arm="0.1.3", tier=32, accepted=False)
        add("agriculture-scale", "5.0.21057", "0.1.5", active=None, arm="0.1.4", tier=128, accepted=False)
        add("repair-stress", "4.7.21002", "0.1.1")
        add("repair-stress", "5.0.21059", "0.2.5")
        add("repair-stress", "5.0.21059", "0.2.4", accepted=False)
        add("repair-stress", "5.0.21060", "0.2.6")
        add("repair-stress", "5.0.21060", "0.2.5", accepted=False)
        add("repair-stress", "5.0.21057", "0.2.5", accepted=False)
        add("repair-stress", "4.7.21002", "0.1.1", active=None, accepted=False)
        for tier in (1, 32, 128):
            add("agriculture-scale", "4.7.21002", "0.1.6", arm="0.1.1", tier=tier)
            add("agriculture-scale", "5.0.21059", "0.1.6", arm="0.1.5", tier=tier)
            add("agriculture-scale", "4.7.21002", "0.1.7", arm="0.1.1", tier=tier)
            add("agriculture-scale", "5.0.21060", "0.1.7", arm="0.1.6", tier=tier)
            add("agriculture-scale", "5.0.21060", "0.1.6", arm="0.1.6", tier=tier, accepted=False)
            add("agriculture-scale", "4.7.21002", "0.1.6", arm="0.1.0", tier=tier, accepted=False)
            add("agriculture-scale", "5.0.21059", "0.1.5", arm="0.1.5", tier=tier, accepted=False)
            add("agriculture-scale", "5.0.21060", "0.1.7", arm="0.1.5", tier=tier, accepted=False)
        add("agriculture-scale", "5.0.21059", "0.1.6", arm="0.1.4", tier=1, accepted=False)
        add("agriculture-scale", "4.7.21002", "0.1.5", arm="0.1.1", tier=1, accepted=False)
        add("agriculture-scale", "5.0.21059", "0.1.6", arm="0.1.5", tier=1, active=None, accepted=False)
        add("agriculture-scale", "5.0.21059", "0.1.6", arm="0.1.5", tier=2, accepted=False)
        add("agriculture-scale", "5.0.21059", "0.1.6", arm="0.1.5", tier=1, accepted=False)
        cases[-1]["rows"] = [r for r in cases[-1]["rows"] if not r["name"].endswith("-paired")]
        self.assertEqual(56, len(cases))
        script = r'''
$ErrorActionPreference='Stop'; Set-StrictMode -Version Latest
$tokens=$null; $errors=$null
$ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_RUNNER,[ref]$tokens,[ref]$errors)
if($errors.Count){throw 'runner parse failed'}
foreach($name in @('Assert-Fixture','Assert-ActiveFixtureSelection')){
 $nodes=@($ast.FindAll({param($n)$n-is[Management.Automation.Language.FunctionDefinitionAst]-and$n.Name-ceq$name},$true))
 if($nodes.Count-ne1){throw 'active admission function absent'}
 Invoke-Expression $nodes[0].Extent.Text
}
foreach($case in ($env:MIR_TEST_CASES | ConvertFrom-Json -AsHashtable)){
 $ok=$true;try{Assert-ActiveFixtureSelection $case.kind $case.rows @(@{version=$case.mir})}catch{$ok=$false}
 if($ok-ne$case.accepted){throw ('active tuple admission differs: '+($case|ConvertTo-Json -Compress -Depth 6))}
}
'''
        result = subprocess.run(['pwsh', '-NoProfile', '-NonInteractive', '-Command', script],
                                env=dict(os.environ, MIR_TEST_RUNNER=str(ROOT / 'tools/Invoke-NativeFixture.ps1'),
                                         MIR_TEST_CASES=json.dumps(cases)), capture_output=True, text=True)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)

    def test_active_repair_admission_binds_current_fixture_and_retains_old_tuples(self):
        script = r'''
$ErrorActionPreference='Stop'; Set-StrictMode -Version Latest
$tokens=$null; $errors=$null
$ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_RUNNER,[ref]$tokens,[ref]$errors)
if($errors.Count){throw 'runner parse failed'}
foreach($name in @('Assert-Fixture','Assert-ActiveFixtureSelection')){
 $nodes=@($ast.FindAll({param($n)$n-is[Management.Automation.Language.FunctionDefinitionAst]-and$n.Name-ceq$name},$true))
 if($nodes.Count-ne1){throw 'active admission function absent'}
 Invoke-Expression $nodes[0].Extent.Text
}
$profile=Get-Content -LiteralPath $env:MIR_TEST_PROFILE -Raw | ConvertFrom-Json -AsHashtable
$mir=@($profile.mods | Where-Object {$_.name-ceq'more-infinite-research'})
Assert-ActiveFixtureSelection 'repair-stress' $profile.mods $mir
foreach($case in @(
 @{mir='4.7.21002'; fixture='0.1.0'; selector='0.1.0'; accepted=$true},
 @{mir='5.0.21000'; fixture='0.2.0'; selector='0.1.0'; accepted=$true},
 @{mir='5.0.21001'; fixture='0.2.0'; selector='0.1.0'; accepted=$true},
 @{mir='5.0.21005'; fixture='0.2.0'; selector='0.1.0'; accepted=$true},
 @{mir='5.0.21010'; fixture='0.2.1'; selector='0.1.0'; accepted=$true},
 @{mir='5.0.21047'; fixture='0.2.2'; selector='0.1.0'; accepted=$true},
 @{mir='5.0.21047'; fixture='0.2.1'; selector='0.1.0'; accepted=$false},
 @{mir='5.0.21048'; fixture='0.2.2'; selector='0.1.0'; accepted=$false},
 @{mir='5.0.21048'; fixture='0.2.3'; selector='0.1.0'; accepted=$true},
 @{mir='5.0.21047'; fixture='0.2.3'; selector='0.1.0'; accepted=$false},
 @{mir='5.0.21010'; fixture='0.2.0'; selector='0.1.0'; accepted=$false},
 @{mir='5.0.21005'; fixture='0.2.1'; selector='0.1.0'; accepted=$false},
 @{mir='5.0.21009'; fixture='0.2.1'; selector='0.1.0'; accepted=$false},
 @{mir='5.0.21011'; fixture='0.2.1'; selector='0.1.0'; accepted=$false},
 @{mir='5.0.20010'; fixture='0.2.1'; selector='0.1.0'; accepted=$false},
 @{mir='5.0.21010'; fixture='0.2.1'; selector='0.2.0'; accepted=$false},
 @{mir='5.0.21010'; fixture='0.2.1'; selector=''; accepted=$false}
)){
 $rows=@(@{name='mir-fixture-mir5-repair-stress';version=$case.fixture;enabled=$true})
 if($case.selector){$rows+=@{name='mir-fixture-mir5-repair-stress-active';version=$case.selector;enabled=$true}}
 $ok=$true;try{Assert-ActiveFixtureSelection 'repair-stress' $rows @(@{version=$case.mir})}catch{$ok=$false}
 if($ok-ne$case.accepted){throw ('active tuple admission differs: '+($case|ConvertTo-Json -Compress))}
}
$calls=@($ast.FindAll({param($n)$n-is[Management.Automation.Language.CommandAst]-and$n.Extent.Text-ceq'Assert-ActiveFixtureSelection $ActiveSeedKind $rows $mirRows'},$true))
if($calls.Count-ne1){throw 'active runner does not call admission'}
'''
        result = subprocess.run(['pwsh', '-NoProfile', '-NonInteractive', '-Command', script],
                                env=dict(os.environ, MIR_TEST_RUNNER=str(ROOT / 'tools/Invoke-NativeFixture.ps1'),
                                         MIR_TEST_PROFILE=str(ROOT / 'tests/profiles/repair-stress-active-current-f210-2123.json')),
                                capture_output=True, text=True)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)

    def test_active_agriculture_admission_binds_current_core_and_retains_old(self):
        script = r'''
$ErrorActionPreference='Stop'; Set-StrictMode -Version Latest
$tokens=$null; $errors=$null
$ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_RUNNER,[ref]$tokens,[ref]$errors)
if($errors.Count){throw 'runner parse failed'}
foreach($name in @('Assert-Fixture','Assert-ActiveFixtureSelection')){
 $nodes=@($ast.FindAll({param($n)$n-is[Management.Automation.Language.FunctionDefinitionAst]-and$n.Name-ceq$name},$true))
 if($nodes.Count-ne1){throw 'active admission function absent'}
 Invoke-Expression $nodes[0].Extent.Text
}
foreach($tier in @(1,32,128)){
 $profile=Get-Content -LiteralPath (Join-Path $env:MIR_TEST_PROFILES "agriculture-active-matched-current-defaults-$tier-f210-2123.json") -Raw | ConvertFrom-Json -AsHashtable
 $mir=@($profile.mods | Where-Object {$_.name-ceq'more-infinite-research'})
 Assert-ActiveFixtureSelection 'agriculture-scale' $profile.mods $mir
}
foreach($case in @(
 @{mir='5.0.21005'; core='0.1.0'; selector='0.1.0'; accepted=$true},
 @{mir='4.7.21002'; core='0.1.0'; selector='0.1.0'; accepted=$true},
 @{mir='5.0.21010'; core='0.1.1'; selector='0.1.0'; accepted=$true},
 @{mir='5.0.21047'; core='0.1.3'; selector='0.1.0'; arm='0.1.2'; accepted=$true},
 @{mir='4.7.21002'; core='0.1.3'; selector='0.1.0'; published='0.1.0'; accepted=$true},
 @{mir='5.0.21047'; core='0.1.2'; selector='0.1.0'; arm='0.1.2'; accepted=$false},
 @{mir='4.7.21002'; core='0.1.2'; selector='0.1.0'; published='0.1.0'; accepted=$false},
 @{mir='4.7.21002'; core='0.1.3'; selector='0.1.0'; accepted=$false},
 @{mir='4.7.21002'; core='0.1.3'; selector='0.1.0'; published='0.1.1'; accepted=$false},
 @{mir='5.0.21047'; core='0.1.0'; selector='0.1.0'; arm='0.1.2'; accepted=$false},
 @{mir='5.0.21047'; core='0.1.3'; selector='0.1.0'; arm='0.1.1'; accepted=$false},
 @{mir='5.0.21048'; core='0.1.3'; selector='0.1.0'; arm='0.1.2'; accepted=$false},
 @{mir='5.0.21048'; core='0.1.4'; selector='0.1.0'; arm='0.1.3'; accepted=$true},
 @{mir='4.7.21002'; core='0.1.4'; selector='0.1.0'; published='0.1.0'; accepted=$true},
 @{mir='4.7.21002'; core='0.1.4'; selector='0.1.0'; accepted=$false},
 @{mir='5.0.21048'; core='0.1.4'; selector='0.1.0'; arm='0.1.2'; accepted=$false},
 @{mir='5.0.21047'; core='0.1.4'; selector='0.1.0'; arm='0.1.3'; accepted=$false},
 @{mir='5.0.21047'; core='0.1.0'; selector='0.1.0'; arm='0.1.0'; accepted=$false},
 @{mir='5.0.21047'; core='0.1.0'; selector='0.1.0'; accepted=$false},
 @{mir='5.0.21047'; core='0.1.1'; selector='0.1.0'; arm='0.1.2'; accepted=$false},
 @{mir='5.0.21010'; core='0.1.0'; selector='0.1.0'; accepted=$false},
 @{mir='5.0.21005'; core='0.1.1'; selector='0.1.0'; accepted=$false},
 @{mir='5.0.21009'; core='0.1.1'; selector='0.1.0'; accepted=$false},
 @{mir='5.0.21010'; core='0.1.1'; selector='0.2.0'; accepted=$false},
 @{mir='5.0.21010'; core='0.1.1'; selector=''; accepted=$false}
)){
 $rows=@(@{name='mir-fixture-mir5-agriculture-scale';version=$case.core;enabled=$true})
 if($case.selector){$rows+=@{name='mir-fixture-mir5-agriculture-scale-active';version=$case.selector;enabled=$true}}
 if($case.ContainsKey('arm')){$rows+=@{name='mir-fixture-mir5-agriculture-scale-arm-candidate-defaults';version=$case.arm;enabled=$true}}
 if($case.ContainsKey('published')){$rows+=@{name='mir-fixture-mir5-agriculture-scale-arm-published';version=$case.published;enabled=$true}}
 $ok=$true;try{Assert-ActiveFixtureSelection 'agriculture-scale' $rows @(@{version=$case.mir})}catch{$ok=$false}
 if($ok-ne$case.accepted){throw ('agriculture tuple admission differs: '+($case|ConvertTo-Json -Compress))}
}
'''
        result = subprocess.run(['pwsh', '-NoProfile', '-NonInteractive', '-Command', script],
                                env=dict(os.environ, MIR_TEST_RUNNER=str(ROOT / 'tools/Invoke-NativeFixture.ps1'),
                                         MIR_TEST_PROFILES=str(ROOT / 'tests/profiles')),
                                capture_output=True, text=True)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)

    def test_retained_protected_profile_metadata_keeps_default_activation_arguments(self):
        script = r'''
$ErrorActionPreference='Stop';Set-StrictMode -Version Latest
$tokens=$null;$errors=$null
$ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_RUNNER,[ref]$tokens,[ref]$errors)
if($errors.Count){throw 'runner parse failed'}
foreach($name in @('Assert-Fixture','Get-FixtureSettingsArguments')){
 $nodes=@($ast.FindAll({param($n)$n-is[Management.Automation.Language.FunctionDefinitionAst]-and$n.Name-ceq$name},$true))
 if($nodes.Count-ne1){throw 'settings admission function absent'}
 Invoke-Expression $nodes[0].Extent.Text
}
$retained=@{
 'migration-origins-1.0.0-successor-f200-2077.json'='ProtectedSourceSave'
 'migration-origins-1.0.0-successor-f210-2123.json'='ProtectedOriginalF200SourceSave'
 'migration-origins-1.1.0-successor-f210-2123.json'='ProtectedOriginalF200SourceSavePendingNative'
 'discovery-recovery-successor-control-a575-f210-2123.json'='ProtectedOriginalSourceSavePendingNative'
}
foreach($file in $retained.Keys){
 $profile=Get-Content -LiteralPath (Join-Path $env:MIR_TEST_PROFILES $file) -Raw|ConvertFrom-Json -AsHashtable
 if($profile.settings_mode-cne$retained[$file]){throw 'retained profile shape changed'}
 foreach($restricted in @($false,$true)){
  foreach($inputSave in @('','protected.zip')){
   $actual=Get-FixtureSettingsArguments $profile '' '' $restricted $inputSave 'retained-case'
   if($actual.Count-ne1-or$actual.SettingsMode-cne'Defaults'){throw ('retained activation differs: '+$file)}
  }
 }
}
$legacyWithoutMetadata=Get-FixtureSettingsArguments @{target='f200'} '' '' $true '' 'retained-case'
if($legacyWithoutMetadata.Count-ne1-or$legacyWithoutMetadata.SettingsMode-cne'Defaults'){throw 'absent metadata activation changed'}
'PASS actual retained protected-source profile activation arguments'
'''
        result = subprocess.run(['pwsh', '-NoProfile', '-NonInteractive', '-Command', script],
                                env=dict(os.environ, MIR_TEST_RUNNER=str(ROOT / 'tools/Invoke-NativeFixture.ps1'),
                                         MIR_TEST_PROFILES=str(ROOT / 'tests/profiles')),
                                capture_output=True, text=True)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)

    def test_explicit_file_settings_require_exact_declared_bounded_inputs(self):
        script = r'''
$ErrorActionPreference='Stop';Set-StrictMode -Version Latest
$tokens=$null;$errors=$null
$ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_RUNNER,[ref]$tokens,[ref]$errors)
if($errors.Count){throw 'runner parse failed'}
foreach($name in @('Assert-Fixture','Get-FixtureSha','Get-FixtureSettingsArguments')){
 $nodes=@($ast.FindAll({param($n)$n-is[Management.Automation.Language.FunctionDefinitionAst]-and$n.Name-ceq$name},$true))
 if($nodes.Count-ne1){throw 'settings admission function absent'}
 Invoke-Expression $nodes[0].Extent.Text
}
$file=Join-Path $env:MIR_TEST_OUTPUT 'settings.dat'
[IO.File]::WriteAllBytes($file,[Convert]::FromHexString('020001001700000000050000000000'))
$hash=Get-FixtureSha $file
$defaults=Get-FixtureSettingsArguments @{settings_mode='Defaults'} '' '' $false '' 'old-case'
if($defaults.Count-ne1-or$defaults.SettingsMode-cne'Defaults'){throw 'default path changed'}
foreach($mode in @('valid','no-explicit-inputs','missing-path','missing-hash','defaults-profile','protected-profile','declaration','content-hash','header','oversize','restricted','no-save','wrong-case','wrong-target','lab-source','lab-upgrade','lab-wrong-engine','lab-no-engine','lab-restricted','fallback-source','fallback-upgrade','fallback-wrong-engine','fallback-no-engine','fallback-restricted','fallback-wrong-target','fallback-wrong-case')){
 $profile=@{settings_mode='File';settings_sha256=$hash;target='f210'}
 $settingsArguments=@{ProfileDefinition=$profile;Path=$file;Sha256=$hash;RestrictedMode=$false;InputSave='protected.zip';Case='native-research-speed-finite'}
 if($mode-ceq'no-explicit-inputs'){$settingsArguments.Path='';$settingsArguments.Sha256=''}
 if($mode-ceq'missing-path'){$settingsArguments.Path=''}
 if($mode-ceq'missing-hash'){$settingsArguments.Sha256=''}
 if($mode-ceq'defaults-profile'){$profile.settings_mode='Defaults'}
 if($mode-ceq'protected-profile'){$profile.settings_mode='ProtectedSourceSave'}
 if($mode-ceq'declaration'){$profile.settings_sha256='A'*64}
 if($mode-ceq'content-hash'){$settingsArguments.Sha256='A'*64;$profile.settings_sha256='A'*64}
 if($mode-ceq'header'){
  $bad=Join-Path $env:MIR_TEST_OUTPUT 'bad.dat';[IO.File]::WriteAllBytes($bad,[byte[]]::new(9))
  $settingsArguments.Path=$bad;$settingsArguments.Sha256=Get-FixtureSha $bad;$profile.settings_sha256=$settingsArguments.Sha256
 }
 if($mode-ceq'oversize'){
  $large=Join-Path $env:MIR_TEST_OUTPUT 'large.dat';$stream=[IO.File]::Create($large);try{$stream.SetLength(4MB+1)}finally{$stream.Dispose()}
  $settingsArguments.Path=$large;$settingsArguments.Sha256=Get-FixtureSha $large;$profile.settings_sha256=$settingsArguments.Sha256
 }
 if($mode-ceq'restricted'){$settingsArguments.RestrictedMode=$true}
 if($mode-ceq'no-save'){$settingsArguments.InputSave=''}
 if($mode-ceq'wrong-case'){$settingsArguments.Case='historical-native'}
 if($mode-ceq'wrong-target'){$profile.target='f200'}
 if($mode.StartsWith('lab-')){
  $settingsArguments.Case='f210-rails-optin-lab-paid'
  $profile.engine=@{version='2.1.24'}
  if($mode-ceq'lab-source'){$settingsArguments.InputSave=''}
  if($mode-ceq'lab-wrong-engine'){$profile.engine.version='2.1.23'}
  if($mode-ceq'lab-no-engine'){$profile.Remove('engine')}
  if($mode-ceq'lab-restricted'){$settingsArguments.RestrictedMode=$true}
 }
 if($mode.StartsWith('fallback-')){
  $settingsArguments.Case='native-owner-fallback-paid-transition'
  $profile.engine=@{version='2.1.23'}
  if($mode-ceq'fallback-source'){$settingsArguments.InputSave=''}
  if($mode-ceq'fallback-wrong-engine'){$profile.engine.version='2.1.24'}
  if($mode-ceq'fallback-no-engine'){$profile.Remove('engine')}
  if($mode-ceq'fallback-restricted'){$settingsArguments.RestrictedMode=$true}
  if($mode-ceq'fallback-wrong-target'){$profile.target='f200'}
  if($mode-ceq'fallback-wrong-case'){$settingsArguments.Case='native-owner-fallback'}
 }
 $accepted=$true;try{$selected=Get-FixtureSettingsArguments @settingsArguments}catch{$accepted=$false}
 if($accepted-ne($mode-cin@('valid','lab-source','lab-upgrade','fallback-source','fallback-upgrade'))){throw ('settings guard differs: '+$mode)}
 if($accepted-and($selected.SettingsMode-cne'File'-or$selected.SettingsSha256-cne$hash-or$selected.SettingsPath-cne$file)){throw 'selected settings changed'}
}
$preparedFile=Join-Path $env:MIR_TEST_OUTPUT 'prepared-settings.dat'
[IO.File]::WriteAllBytes($preparedFile,[Convert]::FromHexString('020000004D00000000050000000000'))
$preparedHash=Get-FixtureSha $preparedFile
foreach($mode in @('valid','no-save','restricted','wrong-case','wrong-kind','wrong-schema','wrong-target','wrong-line','wrong-engine','wrong-header','wrong-hash','defaults')){
 $profile=@{schema=1;kind='scripted-effects-space-age-removal-protected';target='f200';factorio_line='2.0';engine=@{version='2.0.77'};settings_mode='File';settings_sha256=$preparedHash}
 $preparedArguments=@{ProfileDefinition=$profile;Path=$preparedFile;Sha256=$preparedHash;RestrictedMode=$false;InputSave='protected.zip';Case='scripted-effects-space-age-removal'}
 if($mode-ceq'no-save'){$preparedArguments.InputSave=''}
 if($mode-ceq'restricted'){$preparedArguments.RestrictedMode=$true}
 if($mode-ceq'wrong-case'){$preparedArguments.Case='other-case'}
 if($mode-ceq'wrong-kind'){$profile.kind='other-kind'}
 if($mode-ceq'wrong-schema'){$profile.schema=2}
 if($mode-ceq'wrong-target'){$profile.target='f210'}
 if($mode-ceq'wrong-line'){$profile.factorio_line='2.1'}
 if($mode-ceq'wrong-engine'){$profile.engine.version='2.0.76'}
 if($mode-ceq'wrong-header'){$preparedArguments.Path=$file;$preparedArguments.Sha256=$hash;$profile.settings_sha256=$hash}
 if($mode-ceq'wrong-hash'){$profile.settings_sha256='A'*64}
 if($mode-ceq'defaults'){$profile.settings_mode='Defaults'}
 $accepted=$true;try{$selected=Get-FixtureSettingsArguments @preparedArguments}catch{$accepted=$false}
 if($accepted-ne($mode-ceq'valid')){throw ('prepared-removal settings guard differs: '+$mode)}
 if($accepted-and($selected.SettingsMode-cne'File'-or$selected.SettingsSha256-cne$preparedHash-or$selected.SettingsPath-cne$preparedFile)){throw 'prepared settings changed'}
}
$source=[IO.File]::ReadAllText($env:MIR_TEST_RUNNER)
foreach($binding in @('$selectedSettings=Get-FixtureSettingsArguments', '$activationArguments.SettingsPath=$selectedSettings.SettingsPath', '$activationArguments.SettingsSha256=$selectedSettings.SettingsSha256', '[AllowNull()][IO.FileStream]$LibraryLock=$null', 'SettingsMode=''Defaults'';LibraryLock=$LibraryLock}', '$activation=Start-MIRLibraryActivation @activationArguments')){
 if(-not$source.Contains($binding)){throw 'actual activation bypasses admitted settings'}
}
'PASS explicit settings guard and activation binding'
'''
        import tempfile
        with tempfile.TemporaryDirectory(prefix="finite-settings-guard-") as directory:
            result = subprocess.run(['pwsh', '-NoProfile', '-NonInteractive', '-Command', script],
                                    env=dict(os.environ, MIR_TEST_RUNNER=str(ROOT / 'tools/Invoke-NativeFixture.ps1'),
                                             MIR_TEST_OUTPUT=directory), capture_output=True, text=True)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)

    def test_only_named_matched_workloads_add_fixed_map_seed_to_actual_stage_arguments(self):
        script = r'''
$ErrorActionPreference='Stop';Set-StrictMode -Version Latest
$tokens=$null;$errors=$null
$ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_RUNNER,[ref]$tokens,[ref]$errors)
if($errors.Count){throw 'runner parse failed'}
$function=@($ast.FindAll({param($n)$n-is[Management.Automation.Language.FunctionDefinitionAst]-and$n.Name-ceq'Get-FixtureCreateArguments'},$true))
if($function.Count-ne1){throw 'create argument boundary missing'}
Invoke-Expression $function[0].Extent.Text
$seed='C:\owned checkout\seed.zip'
foreach($case in @('library-paired-browser','library-multiplayer','repair-stress-active','agriculture-scale-active','agriculture-scale','historical-native')){
 foreach($only in @($false,$true)){
  $actual=@(Get-FixtureCreateArguments $seed $case $only)
  $expected=@('--create',$seed)
  if(($case-ceq'library-paired-browser'-and$only)-or$case-cin@('repair-stress-active','agriculture-scale-active')){$expected+=@('--map-gen-seed','424242')}
  if(($actual|ConvertTo-Json -Compress)-cne($expected|ConvertTo-Json -Compress)){throw 'creation inputs differ'}
 }
}
$assignment=@($ast.FindAll({param($n)$n-is[Management.Automation.Language.AssignmentStatementAst]-and$n.Left.Extent.Text-ceq'$createArguments'},$true))
if($assignment.Count-ne1-or-not$assignment[0].Right.Extent.Text.Contains('Get-FixtureCreateArguments -Seed $seed -Case $CaseName -OnlyCreate ([bool]$CreateOnly)')){throw 'actual creation bypasses seed selection'}
$call=@($ast.FindAll({param($n)$n-is[Management.Automation.Language.CommandAst]-and$n.Extent.Text-ceq"Invoke-FixtureStage 'create' $"+'createArguments'},$true))
if($call.Count-ne1){throw 'actual create stage bypasses selected arguments'}
'PASS fixed paired creation arguments'
'''
        result = subprocess.run(['pwsh', '-NoProfile', '-NonInteractive', '-Command', script],
                                env=dict(os.environ, MIR_TEST_RUNNER=str(ROOT / 'tools/Invoke-NativeFixture.ps1')),
                                capture_output=True, text=True)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)

    def test_protected_input_save_is_copied_and_only_the_owned_copy_reaches_start_server(self):
        script = r'''
$ErrorActionPreference='Stop';Set-StrictMode -Version Latest
$tokens=$null;$errors=$null
$ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_RUNNER,[ref]$tokens,[ref]$errors)
if($errors.Count){throw 'runner parse failed'}
foreach($name in @('Assert-Fixture','Get-FixtureSha','New-FixtureWorkingInputSave')){
 $node=@($ast.FindAll({param($n)$n-is[Management.Automation.Language.FunctionDefinitionAst]-and$n.Name-ceq$name},$true))
 if($node.Count-ne1){throw "working input helper missing: $name"};Invoke-Expression $node[0].Extent.Text
}
$seedAssignment=@($ast.FindAll({param($n)
 $n -is [Management.Automation.Language.AssignmentStatementAst] -and $n.Left.Extent.Text -ceq '$seed' -and $n.Right.Extent.Text.Contains('$workingInputSave.path')
},$true))
$modernProduction=@($ast.FindAll({param($n)
 $n -is [Management.Automation.Language.AssignmentStatementAst] -and $n.Left.Extent.Text -ceq '$record.production' -and $n.Right.Extent.Text.Contains("'--server-settings',`$server,'--bind','127.0.0.1','--start-server',`$seed")
},$true))
if($seedAssignment.Count-ne1-or$modernProduction.Count-ne1){throw 'actual owned seed to modern start-server route missing or ambiguous'}
function Get-MIRNativeProbeRemainingOutputBytes {param($Context) return [int64]$Context.remaining}
$source=Join-Path $env:MIR_TEST_TEMP 'protected-source.zip';$owned=Join-Path $env:MIR_TEST_TEMP 'owned-context'
[IO.Directory]::CreateDirectory($owned)|Out-Null
$original=[Text.Encoding]::UTF8.GetBytes('protected-native-save-bytes')
[IO.File]::WriteAllBytes($source,$original)
$expected=Get-FixtureSha $source
$resources=[pscustomobject]@{root=$owned;remaining=[int64]1MB}
$working=New-FixtureWorkingInputSave -InputSave $source -ExpectedSha256 $expected -Resources $resources
if($working.mode-cne'copy'-or$working.path-ceq$source-or$working.protected_path-cne$source-or$working.sha256-cne$expected-or$working.bytes-ne$original.Length){throw 'working-copy initial receipt differs'}
$inputSave=$source;$workingInputSave=$working;$seed=$null
. ([scriptblock]::Create($seedAssignment[0].Extent.Text))
$record=[ordered]@{};$server=Join-Path $owned 'server-settings.json';$completion=$null;$script:engineStart=''
function Invoke-FixtureStage {param([string]$Name,[string[]]$StageArguments,[scriptblock]$Completion)
 $index=[array]::IndexOf([string[]]$StageArguments,'--start-server')
 if($Name-cne'production'-or$index-lt0-or$index-eq($StageArguments.Count-1)){throw 'engine double did not receive an actual production start-server argument'}
 $script:engineStart=[string]$StageArguments[$index+1]
 [IO.File]::WriteAllBytes($script:engineStart,[Text.Encoding]::UTF8.GetBytes('graceful-engine-save-back'))
 return [pscustomobject]@{stage=$Name;arguments=@($StageArguments)}
}
. ([scriptblock]::Create($modernProduction[0].Extent.Text))
if($script:engineStart-cne$working.path-or(Get-FixtureSha $source)-cne$expected-or(Get-FixtureSha $working.path)-ceq$expected-or$record.production.arguments[$record.production.arguments.Count-1]-cne$working.path){throw 'owned-copy production route or protected-source preservation differs'}
# This is the exact former direct seed assignment, exercised with the same
# production statement and graceful engine double.  It proves why retaining
# only a post-run protected-source hash is insufficient without the copy.
[IO.File]::WriteAllBytes($source,$original)
$inputSave=$source;$seed=$inputSave;$record=[ordered]@{};$script:engineStart=''
. ([scriptblock]::Create($modernProduction[0].Extent.Text))
if($script:engineStart-cne$source-or(Get-FixtureSha $source)-ceq$expected){throw 'direct protected-source counterfactual did not expose the graceful save-back mutation'}
[IO.File]::WriteAllBytes($source,$original)
Remove-Item -LiteralPath $working.path -Force
foreach($mode in @('wrong-pin','budget','preexisting')){
 $resources.remaining=[int64]1MB
 if($mode-ceq'wrong-pin'){$hash='0'*64}else{$hash=$expected}
 if($mode-ceq'budget'){$resources.remaining=[int64]$original.Length}
 if($mode-ceq'preexisting'){[IO.File]::WriteAllBytes($working.path,[Text.Encoding]::UTF8.GetBytes('do-not-overwrite'))}
 $refused=$false;try{New-FixtureWorkingInputSave -InputSave $source -ExpectedSha256 $hash -Resources $resources|Out-Null}catch{$refused=$true}
 if(-not$refused){throw "prelaunch input-copy refusal missing: $mode"}
 if($mode-ceq'preexisting'){
  if([Text.Encoding]::UTF8.GetString([IO.File]::ReadAllBytes($working.path))-cne'do-not-overwrite'){throw 'prelaunch copy overwrote an existing owned output'}
  Remove-Item -LiteralPath $working.path -Force
 }elseif(Test-Path -LiteralPath $working.path){throw "prelaunch rejection left a partial working copy: $mode"}
 if((Get-FixtureSha $source)-cne$expected){throw "prelaunch rejection changed protected source: $mode"}
}
'PASS protected source stays immutable while the actual start-server argument is writable owned output'
'''
        import tempfile
        with tempfile.TemporaryDirectory(prefix="native-fixture-working-copy-") as directory:
            result = subprocess.run(['pwsh', '-NoProfile', '-NonInteractive', '-Command', script],
                                    env=dict(os.environ, MIR_TEST_RUNNER=str(ROOT / 'tools/Invoke-NativeFixture.ps1'),
                                             MIR_TEST_TEMP=directory), capture_output=True, text=True)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)

    def test_absent_full_and_create_modes_refuse_any_mir_selection_or_hash(self):
        script = r'''
$ErrorActionPreference='Stop'; Set-StrictMode -Version Latest
$tokens=$null; $errors=$null
$ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_RUNNER,[ref]$tokens,[ref]$errors)
if($errors.Count){throw 'runner parse failed'}
$nodes=@($ast.FindAll({param($node)
  $node -is [Management.Automation.Language.IfStatementAst] -and
  $node.Clauses[0].Item1.Extent.Text -ceq '$MIRAbsent' -and
  $node.Clauses[0].Item2.Extent.Text.Contains('Assert-Fixture')
},$true))
if($nodes.Count -ne 1){throw 'exact MIR absence admission not found'}
$body=[scriptblock]::Create($nodes[0].Clauses[0].Item2.Extent.Text.TrimStart('{').TrimEnd('}'))
function Assert-Fixture([bool]$Condition,[string]$Message){if(-not $Condition){throw $Message}}
$rows=@()
foreach($CreateOnly in @($false,$true)){
 foreach($count in @(0,1,2)){
  foreach($ExpectedMIRArchiveSha256 in @('',('A'*64))){
   $mirRows=@(for($index=0;$index-lt$count;$index++){@{name='more-infinite-research';version='5.0.21000'}})
   $accepted=$true; $reason=$null
   try {& $body} catch {$accepted=$false; $reason=$_.Exception.Message}
   $rows+=@{create_only=$CreateOnly; count=$count; hash_supplied=($ExpectedMIRArchiveSha256-ne''); accepted=$accepted; reason=$reason}
  }
 }
}
ConvertTo-Json -InputObject $rows -Depth 4 -Compress
'''
        env = dict(os.environ, MIR_TEST_RUNNER=str(ROOT / 'tools/Invoke-NativeFixture.ps1'))
        result = subprocess.run(['pwsh', '-NoProfile', '-Command', script], env=env,
                                capture_output=True, text=True)
        self.assertEqual(0, result.returncode, result.stderr)
        rows = json.loads(result.stdout)
        self.assertEqual(12, len(rows))
        for row in rows:
            with self.subTest(row=row):
                admitted = row['count'] == 0 and not row['hash_supplied']
                self.assertEqual(admitted, row['accepted'])
                if not admitted:
                    self.assertIn('MIR absence requires a profile without MIR or its hash', row['reason'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
