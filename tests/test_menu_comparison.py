"""Host controls for the governed MIR5 responsive-menu comparison plan.

These checks execute PowerShell planning, prerequisite, temporary archive-swap
and observer-loop controls with synthetic capture/OCR boundaries. They never
invoke ``-Execute``, Factorio, desktop capture/input, OCR or package construction.
"""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools/Invoke-MenuComparison.ps1"
DECLARED_POLICY = (
    "-AaAbsoluteToleranceSeconds 0.25 "
    "-AaRelativeTolerancePercent 5 "
    "-ControlRegressionToleranceSeconds 0.5 "
    "-MinimumMirAddedTimeReductionPercent 50"
)


def invoke_as_json(arguments: str) -> dict:
    command = (
        "& { . ./tools/Invoke-MenuComparison.ps1 "
        f"{arguments} }} | ConvertTo-Json -Depth 32 -Compress"
    )
    completed = subprocess.run(
        ["pwsh", "-NoProfile", "-Command", command],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=True,
    )
    return json.loads(completed.stdout)


def invoke_failure(arguments: str) -> subprocess.CompletedProcess[str]:
    command = (
        "$ErrorActionPreference = 'Stop'; & { . ./tools/Invoke-MenuComparison.ps1 "
        f"{arguments} }}"
    )
    return subprocess.run(
        ["pwsh", "-NoProfile", "-Command", command],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )


def powershell_literal(value: Path | str) -> str:
    return "'" + str(value).replace("'", "''") + "'"


def invoke_dispatch_as_json() -> dict:
    """Run only the wrapper's arm dispatcher against host-local function stubs."""
    escaped = str(SCRIPT).replace("'", "''")
    command = rf"""
$tokens=$null;$errors=$null
$ast=[System.Management.Automation.Language.Parser]::ParseFile('{escaped}',[ref]$tokens,[ref]$errors)
if($errors.Count){{throw ($errors | ForEach-Object {{$_.ToString()}})}}
$definition=@($ast.Find({{param($node) $node -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $node.Name -ceq 'Invoke-MIR5MenuComparisonSample'}},$true))
if($definition.Count -ne 1){{throw 'sample dispatcher missing or ambiguous'}}
$script:dispatches=[Collections.Generic.List[object]]::new()
$script:replay_swaps=0
function Invoke-MIRDirectLibraryResponsiveMenuSample {{
  param($RepoRoot,$FactorioBin,$LibraryDirectory,$EngineDataDirectory,$BaseRows,$RunRoot,$WriteDataRoot,$Label,$Resources,$MirArchive,$TimeoutSeconds,$OrdinaryPlayerConfig,$OrdinaryMenuPreparation,$ActiveModsObserver,$MenuActor,$LibraryLock)
  if($LibraryLock -cne 'owner-lock'){{throw 'sample lost its borrowed library lock'}}
  $script:dispatches.Add([ordered]@{{label=$Label;version=$(if($null -eq $MirArchive){{$null}}else{{[string]$MirArchive.version}})}})
  [pscustomobject]@{{label=$Label;version=$(if($null -eq $MirArchive){{$null}}else{{[string]$MirArchive.version}})}}
}}
function Invoke-MIR5MenuReplaySwap {{
  param($LibraryDirectory,$Published,$Replay,$WaitMilliseconds,$Action,$RecordRoot,$LibraryLock)
  if($LibraryLock -cne 'owner-lock'){{throw 'replay lost its borrowed library lock'}}
  $script:replay_swaps++
  [pscustomobject]@{{sample=(& $Action);swap=[ordered]@{{replay=$true}};swap_record='host-stub'}}
}}
. ([scriptblock]::Create($definition[0].Extent.Text))
$context=[pscustomobject]@{{root='host-root'}}
$inputs=[pscustomobject]@{{repo='repo';factorio=[pscustomobject]@{{path='factorio'}};library='library';engine_data='data';base_rows=@();published=[pscustomobject]@{{version='4.7.20002'}};replay=[pscustomobject]@{{version='4.7.20002'}};candidate=[pscustomobject]@{{version='5.0.20000'}};timeout_seconds=1;library_idle_wait_milliseconds=0;active_mods_observer='';menu_actor=$null;library_lock='owner-lock'}}
$ordinary=[pscustomobject]@{{}};$preparation=[pscustomobject]@{{}}
$control=Invoke-MIR5MenuComparisonSample -PlanRow ([pscustomobject]@{{arm='control-without-mir';label='control'}}) -Context $context -Inputs $inputs -OrdinaryPlayerConfig $ordinary -OrdinaryMenuPreparation $preparation -WriteDataRoot 'write-data' -RecordRoot 'records'
$candidate=Invoke-MIR5MenuComparisonSample -PlanRow ([pscustomobject]@{{arm='candidate-mir5';label='candidate'}}) -Context $context -Inputs $inputs -OrdinaryPlayerConfig $ordinary -OrdinaryMenuPreparation $preparation -WriteDataRoot 'write-data' -RecordRoot 'records'
$replay=Invoke-MIR5MenuComparisonSample -PlanRow ([pscustomobject]@{{arm='replay';label='replay'}}) -Context $context -Inputs $inputs -OrdinaryPlayerConfig $ordinary -OrdinaryMenuPreparation $preparation -WriteDataRoot 'write-data' -RecordRoot 'records'
[ordered]@{{
  dispatches=@($script:dispatches)
  candidate_swap_is_null=($null -eq $candidate.swap -and $null -eq $candidate.swap_record)
  control_swap_is_null=($null -eq $control.swap -and $null -eq $control.swap_record)
  replay_swaps=$script:replay_swaps
  replay_swap=$replay.swap
}} | ConvertTo-Json -Depth 12 -Compress
"""
    completed = subprocess.run(
        ["pwsh", "-NoProfile", "-Command", command],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=True,
    )
    return json.loads(completed.stdout)


def invoke_observer_attempts(states: list[str], null_first: bool = False) -> subprocess.CompletedProcess[str]:
    """Use the real loop/classifier with synthetic captures and no desktop APIs."""
    with tempfile.TemporaryDirectory() as temporary:
        command = r'''
. ./tools/lib/validation/responsive-menu/MenuObservation.ps1
. ./tools/lib/validation/responsive-menu/OwnedMenuWindow.ps1
$traceFixtureRoot=__ROOT__
$script:traceStates=[object[]](__STATES__|ConvertFrom-Json)
$script:traceRead=0;$script:traceCaptures=0;$script:traceActions=0;$script:traceSleeps=0
$script:nullFirst=__NULL_FIRST__
$traceFixtureImage=Join-Path $traceFixtureRoot 'latest-owned-window.png'
[IO.File]::WriteAllBytes($traceFixtureImage,[byte[]]@(17,34,51))
function Start-Sleep {
  param([int]$Milliseconds)
  if($Milliseconds-ne100){throw 'poll interval changed'}
  $script:traceSleeps++
}
function Save-MIROwnedMenuCapture {
  param($Process,$ExpectedStartUtc,$Path,$Diagnostics)
  $script:traceCaptures++;$Diagnostics.capture_requests++
  if($script:nullFirst-and$script:traceCaptures-eq1){return $null}
  $Diagnostics.captured_frames++
  [pscustomobject]@{path=$Path;capture_started_qpc=[Diagnostics.Stopwatch]::GetTimestamp();capture_completed_qpc=[Diagnostics.Stopwatch]::GetTimestamp()}
}
function Read-MIRMenuImage {
  param($Context,$ImagePath)
  if($script:traceRead-ge$script:traceStates.Count){throw 'returned without recognized response'}
  $state=$script:traceStates[$script:traceRead];$script:traceRead++
  $lines=switch($state){
    'main-menu' {@('main menu','single player','multiplayer','settings')}
    'settings-menu' {@('graphics','controls','interface','sounds')}
    'split-interface' {@('Settings','Graphics','Controls','I nte rface','Other','Mod settings','Back')}
    'missing-interface' {@('Graphics','Controls','Mod settings')}
    'wrong-interface' {@('Graphics','Controls','I nte rface s','Mod settings')}
    'punctuated-interface' {@('Graphics','Controls','I.nte rface','Mod settings')}
    'notice-with-split-interface' {@('Graphics','Controls','I nte rface','Mod settings','Notice')}
    'blocked' {@('error')}
    default {@('unrecognized')}
  }
  [pscustomobject]@{lines=@($lines|ForEach-Object {[pscustomobject]@{text=$_;normalized=(ConvertTo-MIRMenuText $_)}})}
}
function Send-MIROwnedMenuSettingsAction {
  param($Process,$ExpectedStartUtc,$Capture,$Observation,$Diagnostics)
  $script:traceActions++
  [pscustomobject]@{kind='host-synthetic-action';posted_qpc=[Diagnostics.Stopwatch]::GetTimestamp()}
}
$hostProcess=[Diagnostics.Process]::GetCurrentProcess()
try{
  $launch=[Diagnostics.Stopwatch]::GetTimestamp()
  $result=Wait-MIROwnedMenuResponse -Process $hostProcess -ExpectedStartUtc $hostProcess.StartTime.ToUniversalTime() -Ocr ([pscustomobject]@{}) -OutputRoot $traceFixtureRoot -LaunchQpc $launch -TimeoutSeconds 5
  [ordered]@{observation=$result;captures=$script:traceCaptures;actions=$script:traceActions;sleeps=$script:traceSleeps;reads=$script:traceRead;native_execution=$false}|ConvertTo-Json -Depth 20 -Compress
}finally{$hostProcess.Dispose()}
'''
        command = command.replace('__ROOT__', powershell_literal(temporary)).replace(
            '__STATES__', powershell_literal(json.dumps(states))
        ).replace('__NULL_FIRST__', '$true' if null_first else '$false')
        return subprocess.run(
            ['pwsh', '-NoProfile', '-Command', command], cwd=ROOT,
            text=True, capture_output=True, check=False,
        )


class MenuComparisonTests(unittest.TestCase):
    def test_menu_preflight_requires_a_pinned_linux_storage_plan(self):
        preflight = invoke_as_json("-Preflight -LinuxStoragePlanSha256 " + "A" * 64)
        self.assertIn({'name': 'LinuxStoragePlanPath', 'reason': 'path-required'},
                      preflight['missing'])
        self.assertFalse(preflight['claims']['native_execution'])

    def test_linux_receipt_requires_owned_click_distinct_labels_and_causal_response(self):
        with tempfile.TemporaryDirectory() as temporary:
            command = r'''
. ./tools/lib/validation/ResponsiveMenuRecord.ps1
$root=__ROOT__
$start='2026-12-02T14:44:00.000000Z'
$observer=@{main=@(('A'*64),('B'*64),('C'*64));settings=@(('D'*64),('E'*64),('F'*64));click=@(640,374)}
$window=@{process_id=42;handle=88;start_utc=$start;width=1280;height=720}
function New-Frame($Name,$Labels,$Before){
  $path=Join-Path $root ($Name+'.png')
  [IO.File]::WriteAllText($path,$Name)
  @{capture=@{window=$window;method='owned-x11-xwd-client';path=$path;sha256=(Get-FileHash $path).Hash
    capture_started_qpc=$Before;capture_completed_qpc=$Before+1};observed_qpc=$Before+2;label_sha256=$Labels}
}
$main=New-Frame 'main' $observer.main 200
$settings=New-Frame 'settings' $observer.settings 400
$action=@{kind='owned-window-settings-click';process_id=42;window_handle=88;posted_qpc=300;x=640;y=374;events=@(
  @{api='XTestFakeMotionEvent';x=640;y=374;accepted_by_xtest=$true},
  @{api='XTestFakeButtonEvent';button=1;down=$true;accepted_by_xtest=$true},
  @{api='XTestFakeButtonEvent';button=1;down=$false;accepted_by_xtest=$true}
)}
$observation=@{status='owned-menu-settings-response-observed';process_id=42;launch_qpc=100;clock_frequency=1000
  first_menu=$main;response=$settings;action=$action;confirmed_response_seconds=.302
  observer_max_iteration_seconds=.002;poll_interval_milliseconds=200}
$arguments=@{Observation=$observation;OwnedProcessId=42;OwnedProcessStartUtc=[datetime]$start
  LaunchBeforeQpc=100;LaunchAfterQpc=101;ClockFrequency=1000;ArtifactRoot=$root;LinuxObserver=$observer}
$result=Read-MIRDirectLibraryResponsiveMenuRecord @arguments
function Get-Refusal {
  try { Read-MIRDirectLibraryResponsiveMenuRecord @arguments | Out-Null; 'accepted' }
  catch { $_.Exception.Message }
}
$settings.label_sha256=$observer.main
$labels=Get-Refusal
$settings.label_sha256=$observer.settings
$action.events[2].accepted_by_xtest=$false
$click=Get-Refusal
$action.events[2].accepted_by_xtest=$true
$action.posted_qpc=401
$order=Get-Refusal
@{elapsed=$result.elapsed_seconds;labels=$labels;click=$click;order=$order}|ConvertTo-Json -Compress
'''.replace('__ROOT__', powershell_literal(temporary))
            result = subprocess.run(['pwsh', '-NoProfile', '-Command', command], cwd=ROOT,
                                    text=True, capture_output=True, check=True)
        observed = json.loads(result.stdout)
        self.assertEqual(observed['elapsed'], .302)
        self.assertEqual(observed['labels'], '[mir-responsive-menu-changed-settings-state]')
        self.assertEqual(observed['click'], '[mir-responsive-menu-linux-click-events]')
        self.assertEqual(observed['order'], '[mir-responsive-menu-challenge-response-order]')

    def test_prelaunch_refusal_keeps_exact_resource_snapshot_and_prior_samples(self):
        command = r"""
$ErrorActionPreference='Stop'; Set-StrictMode -Version Latest
$tokens=$null;$errors=$null
$path=(Resolve-Path ./tools/Invoke-MenuComparison.ps1).Path
$ast=[Management.Automation.Language.Parser]::ParseFile($path,[ref]$tokens,[ref]$errors)
if($errors.Count){throw $errors[0].Message}
$terminal=$ast.EndBlock.Statements[-1]
if($terminal -isnot [Management.Automation.Language.TryStatementAst] -or $terminal.CatchClauses.Count -ne 1){
  throw 'Menu observation failure handler moved'
}
$body=$terminal.CatchClauses[0].Body.Extent.Text
$refusingRun=[scriptblock]::Create('try {throw $original} catch ' + $body)
$resources=[pscustomobject]@{};$RepeatabilityDiagnostic=$false;$ArchiveLibrary=''
$current=@{label='36-control'};$developmentHealth=$null;$inputRecord=$null;$ordinaryMenuPreparation=$null
$samples=@(@{label='35-prior-candidate'})
function Write-MIRNativeProbeResult {param($Context,$Record) $script:receipt=$Record}
foreach($refused in @($true,$false)){
  $errorText=if($refused){'[mir441-resource-admission-cgroup]'}else{'independent failure'}
  $original=[InvalidOperationException]::new($errorText)
  $expected=$null
  if($refused){
    $expected=[ordered]@{snapshot=@{memory=@{cgroup_v2=@{effective_headroom_bytes=15000}}};limits=@{physical_bytes=12000};expected_peak_memory_bytes=9000}
    $original.Data['mir441_resource_admission']=$expected
  }
  $script:receipt=$null;$observed=$null
  try {. $refusingRun} catch {$observed=$_.Exception}
  if(-not[object]::ReferenceEquals($observed,$original)){
    throw ('Failure handler replaced the original error with ' + [string]$observed)
  }
  if($null-eq$script:receipt-or$script:receipt.status-cne'failed-observation-retained'-or
     $script:receipt.current_plan_row.label-cne'36-control'-or$script:receipt.samples_so_far[0].label-cne'35-prior-candidate'){
    throw 'Failure receipt lost the refused arm or prior observation'
  }
  if(-not[object]::ReferenceEquals($script:receipt.resource_admission,$expected)){
    throw 'Failure receipt lost or recomputed the admission observation'
  }
}
"""
        completed = subprocess.run(
            ["pwsh", "-NoProfile", "-Command", command], cwd=ROOT,
            text=True, capture_output=True, check=False,
        )
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)

    def test_foreground_context_is_opt_in_and_refusal_still_stops(self):
        command = r'''
. ./tools/lib/validation/responsive-menu/OwnedMenuWindow.ps1
$tokens=$null;$errors=$null
$ast=[System.Management.Automation.Language.Parser]::ParseFile((Resolve-Path ./tools/lib/validation/responsive-menu/OwnedMenuWindow.ps1),[ref]$tokens,[ref]$errors)
$native=@($ast.FindAll({param($n) $n -is [System.Management.Automation.Language.StringConstantExpressionAst] -and $n.Value.Contains('public static class MIROwnedMenuNative')},$true))[0].Value
$native=$native.Replace('[DllImport("user32.dll", SetLastError=true)] public static extern bool SystemParametersInfo(uint action, uint param, out uint value, uint flags);','public static int Calls=0; public static bool Available=true; public static bool SystemParametersInfo(uint action, uint param, out uint value, uint flags) { if(action!=0x2000 || param!=0 || flags!=0) throw new Exception("non-GET"); Calls++; value=200000; return Available; }')
$native=$native.Replace('[DllImport("user32.dll", SetLastError=true)] public static extern bool GetLastInputInfo(ref LastInputInfo info);','public static bool GetLastInputInfo(ref LastInputInfo info) { Calls++; info.tick=4294967290; return Available; }')
$native=$native.Replace('[DllImport("kernel32.dll")] public static extern uint GetTickCount();','public static uint GetTickCount() { Calls++; return 4; }')
$native=$native.Replace('[DllImport("user32.dll", SetLastError=true)] public static extern bool GetGUIThreadInfo(uint thread, ref GuiThreadInfo info);','public static uint Flags=6; public static bool GetGUIThreadInfo(uint thread, ref GuiThreadInfo info) { if(thread!=0) throw new Exception("thread"); Calls++; info.flags=Flags; return Available; }')
Add-Type -TypeDefinition $native
$script:sets=0
function Get-MIROwnedMenuMainWindowHandle { param($Process) return [IntPtr]42 }
function Get-MIROwnedMenuWindowProcessId { param($Handle) return $PID }
function Test-MIROwnedMenuWindowHandle { param($Handle) return $true }
function Test-MIROwnedMenuWindowVisible { param($Handle) return $true }
function Test-MIROwnedMenuWindowIconic { param($Handle) return $false }
function Get-MIROwnedMenuForegroundHandle { return [IntPtr]43 }
function Set-MIROwnedMenuForegroundHandle { param($Handle) $script:sets++; return $false }
$p=[Diagnostics.Process]::GetCurrentProcess()
try {
  $rows=@()
  foreach($mode in @('default','available','unavailable')) {
    [MIROwnedMenuNative]::Calls=0; [MIROwnedMenuNative]::Available=($mode-ne'unavailable')
    $d=New-MIROwnedMenuObserverDiagnostics
    if($mode-ne'default'){$d['foreground_context_enabled']=$true}
    try { Save-MIROwnedMenuCapture -Process $p -ExpectedStartUtc $p.StartTime.ToUniversalTime() -Path 'unused.png' -Diagnostics $d; throw 'refusal accepted' }
    catch { if($_.Exception.Message -notmatch 'mir-menu-foreground-request-refused'){throw} }
    $rows+=,[ordered]@{mode=$mode;calls=[MIROwnedMenuNative]::Calls;diagnostics=$d}
  }
  $flags=@()
  foreach($value in @(0,4,8,16)){
    [MIROwnedMenuNative]::Available=$true; [MIROwnedMenuNative]::Flags=$value
    $context=Get-MIROwnedMenuForegroundContext -ForegroundHandle ([IntPtr]43)
    $flags+=,[ordered]@{raw=$context.gui_thread.flags;menu=$context.gui_thread.menu_active}
  }
  [ordered]@{rows=$rows;sets=$script:sets;flags=$flags}|ConvertTo-Json -Depth 20 -Compress
} finally {$p.Dispose()}
'''
        completed = subprocess.run(['pwsh', '-NoProfile', '-Command', command], cwd=ROOT,
                                   text=True, capture_output=True, check=True)
        result = json.loads(completed.stdout)
        default, available, unavailable = result['rows']
        self.assertEqual(result['sets'], 3)
        self.assertEqual(result['flags'], [
            {'raw': 0, 'menu': False}, {'raw': 4, 'menu': True},
            {'raw': 8, 'menu': True}, {'raw': 16, 'menu': True},
        ])
        self.assertEqual(default['calls'], 0)
        self.assertNotIn('context', default['diagnostics']['foreground_request_last'])
        for row in result['rows']:
            self.assertEqual(row['diagnostics']['foreground_request_attempts'], 1)
            self.assertEqual(row['diagnostics']['captured_frames'], 0)
            self.assertEqual(row['diagnostics']['foreground_request_last']['status'], 'refused')
        self.assertEqual(available['calls'], 4)
        context = available['diagnostics']['foreground_request_last']['context']
        self.assertEqual(context['foreground_lock_timeout']['milliseconds'], 200000)
        self.assertEqual(context['last_input']['modulo_age_milliseconds'], 10)
        self.assertIn('non-monotonic', context['last_input']['chronology'])
        self.assertTrue(context['gui_thread']['menu_active'])
        self.assertTrue(context['gui_thread']['move_size_active'])
        context = unavailable['diagnostics']['foreground_request_last']['context']
        self.assertFalse(context['foreground_lock_timeout']['available'])
        self.assertIsNone(context['last_input']['modulo_age_milliseconds'])
        self.assertIsNone(context['gui_thread']['flags'])

    def test_diagnostic_preserves_process_receipt_and_selection_failures_before_stopping(self):
        with tempfile.TemporaryDirectory() as temporary:
            command = r'''
. ./tools/lib/validation/DirectLibraryStartupMeasurement.ps1
$root=__ROOT__; $script:scenario=''; $script:restored=0; $script:selectionChecks=0; $script:activations=@()
$engine=Join-Path $root 'factorio.exe'; [IO.File]::WriteAllText($engine,'fixture')
$write=Join-Path $root 'write'; [IO.Directory]::CreateDirectory($write)|Out-Null
[IO.File]::WriteAllText((Join-Path $write 'player-data.json'),'{}')
$script:settingsFile=Join-Path $root 'mod-settings.dat'; [IO.File]::WriteAllText($script:settingsFile,'fixture-settings')
$settingsPin=(Get-FileHash -LiteralPath $script:settingsFile).Hash
function Get-MIRImmutableInputSha256 { param($Path) if($Path -ceq $script:settingsFile){return (Get-FileHash -LiteralPath $Path).Hash}; return ('A'*64) }
function Write-MIRDirectLibraryStartupProfile { param($Path,$BaseRows,$MirArchive) [IO.File]::WriteAllText($Path,'{}') }
function New-MIRDirectLibraryOrdinaryPlayerConfig { param($PlayerConfigInput,$Path,$EngineDataDirectory,$WriteDataDirectory) [IO.File]::WriteAllText($Path,'fixture'); return @{source=@{};private_config=@{path=$Path;sha256=('A'*64);bytes=7};preserved_settings_sha256=('A'*64);overrides=@{}} }
function Get-MIRDirectLibraryStartupArchiveHashes { return @{} }
function Get-MIRDirectLibraryResponsiveMenuActor { return [pscustomobject]@{host='fixture';path='actor';sha256=('A'*64);observation_sha256=('A'*64);window_sha256=('A'*64)} }
function Start-MIRLibraryActivation { param($LibraryDirectory,$EngineDataDirectory,$ProfilePath,$ArchiveHashes,$SettingsMode,$SettingsPath,$SettingsSha256,$LibraryLock); $script:activations+=,@{mode=$SettingsMode;path=$SettingsPath;sha256=$SettingsSha256}; return [pscustomobject]@{library='fixture';closed=$false;selected=@()} }
function Add-MIRNativeProbeLibraryActivation { param($Context,$Activation) }
function Complete-MIRLibraryActivation { param($Activation) $script:restored++; $Activation.closed=$true }
function Assert-MIRLibraryLaunch { param($Activation,$FactorioBin,$Arguments) }
function Get-MIRDirectLibraryStartupTextSha256 { return ('A'*64) }
function Read-MIRDirectLibraryResponsiveMenuRecord { return [pscustomobject]@{elapsed_seconds=1} }
function Assert-MIRLibraryLoadedSelection { $script:selectionChecks++; if($script:scenario-eq'selection'){throw '[fixture-bad-selection]'}; return @() }
function Invoke-MIRNativeProbeProcess {
  param($Context,$FilePath,$Arguments,$TimeoutSeconds)
  $actorRoot=$Arguments[-1]; [IO.Directory]::CreateDirectory($actorRoot)|Out-Null
  [IO.File]::WriteAllText((Join-Path $write 'factorio-current.log'),"1.0 Factorio initialised`n")
  if($script:scenario-ne'missing') {
    $receipt=[ordered]@{kind='MIRDirectLibraryOwnedMenuObservationV1';status='observed-response-awaiting-parent-selection-validation';launch_spec_sha256=('A'*64);factorio_sha256=('A'*64);claims_library_selection_validation=$false;claims_final_acceptance=$false;observation=@{claims_factorio_acceptance=$false};process_id=123;process_start_utc='2026-01-01T00:00:00Z';launch_before_qpc=1;launch_after_qpc=2;clock_frequency=1;shutdown_cleanup_seconds=1;full_engine_cycle_seconds=2}
    if($script:scenario-eq'mismatch'){$receipt.launch_spec_sha256=('B'*64)}
    [IO.File]::WriteAllText((Join-Path $actorRoot 'actor-result.json'),($receipt|ConvertTo-Json -Depth 8))
  }
  if($script:scenario -ceq 'file-drift'){[IO.File]::WriteAllText($script:settingsFile,'changed')}
  return [pscustomobject]@{result=[pscustomobject]@{passed=($script:scenario-ne'process');timed_out=$false;exit_code=0;duration_seconds=2;peak_working_set_bytes=10;peak_sampled_private_bytes=5};ledger='fixture'}
}
$rows=@()
foreach($scenario in @('process','missing','mismatch','selection','valid','file-valid','file-bad-hash','file-missing','defaults-conflict','file-drift')) {
  $script:scenario=$scenario
  $run=Join-Path $root $scenario
  $argsForSettings=@{}
  if($scenario.StartsWith('file-')){$argsForSettings=@{SettingsMode='File';SettingsPath=$script:settingsFile;SettingsSha256=$settingsPin}}
  if($scenario -ceq 'file-bad-hash'){$argsForSettings.SettingsSha256='B'*64}
  if($scenario -ceq 'file-missing'){$argsForSettings.SettingsPath=Join-Path $root 'absent.dat'}
  if($scenario -ceq 'defaults-conflict'){$argsForSettings=@{SettingsPath=$script:settingsFile;SettingsSha256=$settingsPin}}
  try {
    $sample=Invoke-MIRDirectLibraryResponsiveMenuSample -RepoRoot $root -FactorioBin $engine -LibraryDirectory $root -EngineDataDirectory $root -BaseRows @('fixture') -RunRoot $run -WriteDataRoot $write -Label $scenario -Resources ([pscustomobject]@{root=$root}) -OrdinaryPlayerConfig @{} -OrdinaryMenuPreparation @{source=@{sha256="fixture"};destination=@{}} -ForegroundContextDiagnostic:($scenario -cne 'file-valid') @argsForSettings
    $rows+=,[ordered]@{scenario=$scenario;failure=$null;startup_settings=$sample.execution_controls.startup_settings;root_exists=(Test-Path $run)}
  } catch { $rows+=,[ordered]@{scenario=$scenario;failure=$_.Exception.Message;root_exists=(Test-Path $run)} }
}
[ordered]@{rows=$rows;restored=$script:restored;selection_checks=$script:selectionChecks;activations=$script:activations;settings_pin=$settingsPin}|ConvertTo-Json -Depth 8 -Compress
'''.replace('__ROOT__', powershell_literal(temporary))
            completed = subprocess.run(['pwsh', '-NoProfile', '-Command', command], cwd=ROOT,
                                       text=True, capture_output=True, check=True)
        result = json.loads(completed.stdout)
        self.assertEqual([r['failure'] for r in result['rows']], [
            '[mir-direct-startup-ordinary-menu-actor-process]',
            '[mir-direct-startup-ordinary-menu-actor-result]',
            '[mir-direct-startup-ordinary-menu-actor-inputs]',
            '[fixture-bad-selection]',
            '[mir-direct-startup-foreground-context-diagnostic-not-scored]',
            None,
            '[mir-direct-startup-ordinary-menu-settings-input]',
            '[mir-direct-startup-ordinary-menu-settings-input]',
            '[mir-direct-startup-ordinary-menu-default-settings-conflict]',
            '[mir-direct-startup-ordinary-menu-settings-input-drift]',
        ])
        self.assertEqual(result['selection_checks'], 4)
        self.assertEqual(result['restored'], 7)
        self.assertEqual([r['mode'] for r in result['activations']], ['Defaults'] * 5 + ['File'] * 2)
        self.assertTrue(all(r['sha256'] == result['settings_pin'] for r in result['activations'][-2:]))
        self.assertEqual(result['rows'][5]['startup_settings'], {
            'mode': 'File', 'sha256': result['settings_pin'], 'scope': 'functional-settings-input-not-scored'})
        self.assertFalse(any(r['root_exists'] for r in result['rows'][6:9]))

    def test_attempt_diagnostics_preserve_retry_phases_and_the_response_endpoint(self):
        states = ['unrecognized', 'main-menu', 'main-menu', 'settings-menu']
        completed = invoke_observer_attempts(states, null_first=True)
        self.assertEqual(completed.returncode, 0, completed.stderr)
        result = json.loads(completed.stdout)
        observation = result['observation']
        trace = observation['observer_attempt_diagnostics']
        self.assertEqual([r['state'] for r in trace['attempts']], states)
        self.assertEqual([r['phase'] for r in trace['attempts']], [
            'await-main-menu', 'await-main-menu',
            'await-settings-response', 'await-settings-response',
        ])
        self.assertEqual([r['ordinal'] for r in trace['attempts']], [1, 2, 3, 4])
        self.assertEqual(trace['limit'], 64)
        self.assertEqual(trace['omitted'], 0)
        self.assertEqual(result['captures'], 5)
        self.assertEqual(result['reads'], 4)
        self.assertEqual(result['actions'], 1)
        self.assertEqual(observation['capture_attempts'], 4)
        self.assertEqual(observation['poll_interval_milliseconds'], 100)
        self.assertLess(observation['first_menu']['observed_qpc'], observation['action']['posted_qpc'])
        self.assertLess(observation['action']['posted_qpc'], observation['response']['capture']['capture_started_qpc'])
        self.assertEqual(observation['confirmed_response_seconds'], (
            observation['response']['observed_qpc'] - observation['launch_qpc']
        ) / observation['clock_frequency'])
        for row in trace['attempts']:
            clocks = [row[k] for k in ('capture_started_qpc', 'capture_completed_qpc',
                                      'ocr_completed_qpc', 'classified_qpc', 'iteration_finished_qpc')]
            self.assertEqual(clocks, sorted(clocks))
            self.assertGreaterEqual(clocks[0], observation['launch_qpc'])
        self.assertFalse(result['native_execution'])
        self.assertFalse(observation['claims_factorio_acceptance'])

    def test_attempt_diagnostics_bound_retention_without_shortening_the_work_or_accepting_blocked_frames(self):
        completed = invoke_observer_attempts(['unrecognized'] * 70 + ['main-menu', 'settings-menu'])
        self.assertEqual(completed.returncode, 0, completed.stderr)
        result = json.loads(completed.stdout)
        observation = result['observation']
        trace = observation['observer_attempt_diagnostics']
        self.assertEqual(len(trace['attempts']), 64)
        self.assertEqual(trace['omitted'], 8)
        self.assertEqual(result['reads'], 72)
        self.assertEqual(result['actions'], 1)
        self.assertEqual(observation['capture_attempts'], 72)
        self.assertEqual(trace['attempts'][-1]['ordinal'], 64)
        self.assertEqual(observation['status'], 'owned-menu-settings-response-observed')
        for states in (['blocked'], ['main-menu', 'main-menu', 'blocked'],
                       ['main-menu', 'notice-with-split-interface']):
            refused = invoke_observer_attempts(states)
            self.assertNotEqual(refused.returncode, 0)
            self.assertIn('[mir-menu-blocked-or-loading-after-initialisation]', refused.stderr)

    def test_settings_response_joins_only_whitespace_in_the_interface_label(self):
        states = ['main-menu', 'missing-interface', 'wrong-interface', 'punctuated-interface', 'split-interface']
        completed = invoke_observer_attempts(states)
        self.assertEqual(completed.returncode, 0, completed.stderr)
        result = json.loads(completed.stdout)
        observation = result['observation']
        self.assertEqual([row['state'] for row in observation['observer_attempt_diagnostics']['attempts']],
                         ['main-menu', 'unrecognized', 'unrecognized', 'unrecognized', 'settings-menu'])
        self.assertEqual(result['actions'], 1)
        self.assertLess(observation['action']['posted_qpc'], observation['response']['capture']['capture_started_qpc'])
        self.assertEqual(observation['response']['ocr']['lines'][3],
                         {'text': 'I nte rface', 'normalized': 'interface'})

    def test_occlusion_reports_only_process_relation_and_rejects_every_other_root(self):
        command = r'''
. ./tools/lib/validation/responsive-menu/OwnedMenuWindow.ps1
$tokens=$null;$errors=$null
$ast=[System.Management.Automation.Language.Parser]::ParseFile((Resolve-Path ./tools/lib/validation/responsive-menu/OwnedMenuWindow.ps1),[ref]$tokens,[ref]$errors)
if($errors.Count){throw 'window helper parse failure'}
$native=@($ast.FindAll({param($node) $node -is [System.Management.Automation.Language.StringConstantExpressionAst] -and $node.Value.Contains('public static class MIROwnedMenuNative')},$true))
if($native.Count-ne1){throw 'window native boundary absent or ambiguous'}
$declaration='[DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);'
$double=@'
public static uint FixtureCandidatePid = 1234;
  public static uint FixtureThread = 1;
  public static int FixtureIdentityReads = 0;
  public static uint GetWindowThreadProcessId(IntPtr h, out uint pid) {
    FixtureIdentityReads++;
    pid = FixtureCandidatePid;
    return FixtureThread;
  }
'@
if(-not$native[0].Value.Contains($declaration)){throw 'native identity seam differs'}
# Compile the real equality/status helper, doubling only the Win32 lookup.
Add-Type -TypeDefinition $native[0].Value.Replace($declaration,$double)
$script:probeIndex=0;$script:coveredProbe=-1;$script:hitRoot=[IntPtr]43
function Get-MIROwnedMenuPointRoot {
  param([int]$X,[int]$Y)
  $index=$script:probeIndex;$script:probeIndex++
  if($index-eq$script:coveredProbe){return $script:hitRoot}
  return [IntPtr]42
}
$records=@()
foreach($covered in @(0,4)){
  foreach($case in @(
    @{pid=1234;thread=1;root=43;hit='other-window';relation='owned-process'},
    @{pid=4321;thread=1;root=43;hit='other-window';relation='other-process'},
    @{pid=1234;thread=0;root=43;hit='other-window';relation='unresolved'},
    @{pid=0;thread=1;root=43;hit='other-window';relation='unresolved'},
    @{pid=4321;thread=1;root=0;hit='no-window';relation='unresolved'}
  )){
    $script:probeIndex=0;$script:coveredProbe=$covered;$script:hitRoot=[IntPtr]$case.root
    [MIROwnedMenuNative]::FixtureCandidatePid=$case.pid
    [MIROwnedMenuNative]::FixtureThread=$case.thread
    [MIROwnedMenuNative]::FixtureIdentityReads=0
    $record=Get-MIROwnedMenuOcclusion -Handle ([IntPtr]42) -OwnedProcessId 1234 -X 0 -Y 0 -Width 2560 -Height 1440
    if($null-eq$record-or$record.probe_index-ne$covered-or$record.hit-cne$case.hit-or$record.hit_process_relation-cne$case.relation){throw 'covered window accepted or misclassified'}
    if(($record.Keys-join',')-cne'probe_index,probe_x,probe_y,owned_x,owned_y,owned_width,owned_height,hit,hit_process_relation'){throw 'diagnostic exposes fields beyond own geometry and category'}
    $expectedReads=if($case.root-eq0){0}else{1}
    if([MIROwnedMenuNative]::FixtureIdentityReads-ne$expectedReads){throw 'unexpected identity lookup'}
    $records+=$record
  }
}
$script:probeIndex=0;$script:coveredProbe=-1
[MIROwnedMenuNative]::FixtureIdentityReads=0
$clear=Get-MIROwnedMenuOcclusion -Handle ([IntPtr]42) -OwnedProcessId 1234 -X 0 -Y 0 -Width 2560 -Height 1440
if($null-ne$clear-or[MIROwnedMenuNative]::FixtureIdentityReads-ne0){throw 'clear window changed or queried another process'}
[ordered]@{covered_rejections=$records.Count;clear_window_unchanged=$true;native_execution=$false}|ConvertTo-Json -Compress
'''
        completed = subprocess.run(
            ["pwsh", "-NoProfile", "-Command", command], cwd=ROOT,
            text=True, capture_output=True, check=True,
        )
        result = json.loads(completed.stdout)
        self.assertEqual(result["covered_rejections"], 10)
        self.assertTrue(result["clear_window_unchanged"])
        self.assertFalse(result["native_execution"])

    @unittest.skipUnless(sys.platform == "win32", "exercises the Windows System.Drawing writer")
    def test_owned_capture_png_writer_replaces_an_existing_longer_file(self):
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "latest-owned-window.png"
            command = rf'''
Add-Type -AssemblyName System.Drawing
. ./tools/lib/validation/responsive-menu/OwnedMenuWindow.ps1
$target={powershell_literal(target)}
[IO.File]::WriteAllBytes($target,[byte[]]::new(65536))
$source=[Drawing.Bitmap]::new(2,2)
$roundtrip=$null
try {{
  $source.SetPixel(0,0,[Drawing.Color]::FromArgb(255,17,34,51))
  $source.SetPixel(1,1,[Drawing.Color]::FromArgb(255,68,85,102))
  $written=Save-MIROwnedMenuBitmapPng -Bitmap $source -Path $target
  $bytes=[IO.File]::ReadAllBytes($target)
  $iend='0,0,0,0,73,69,78,68,174,66,96,130'
  $tail=[int[]]$bytes[($bytes.Length-12)..($bytes.Length-1)]
  if($bytes.Length-ge65536-or(($tail-join',')-cne$iend)){{throw 'capture image retained stale trailing bytes'}}
  $roundtrip=[Drawing.Bitmap]::new($target)
  if($roundtrip.GetPixel(0,0).ToArgb()-ne$source.GetPixel(0,0).ToArgb()-or$roundtrip.GetPixel(1,1).ToArgb()-ne$source.GetPixel(1,1).ToArgb()){{throw 'capture image pixels changed'}}
  [ordered]@{{path=$written;bytes=$bytes.Length;iend_is_terminal=$true;pixels_preserved=$true;native_execution=$false}}|ConvertTo-Json -Compress
}} finally {{
  if($null-ne$roundtrip){{$roundtrip.Dispose()}}
  $source.Dispose()
}}
'''
            completed = subprocess.run(
                ["pwsh", "-NoProfile", "-Command", command], cwd=ROOT,
                text=True, capture_output=True, check=True,
            )
            result = json.loads(completed.stdout)
            self.assertTrue(target.samefile(result["path"]))
            self.assertLess(result["bytes"], 65536)
            self.assertTrue(result["iend_is_terminal"])
            self.assertTrue(result["pixels_preserved"])
            self.assertFalse(result["native_execution"])

    def test_fixed_four_arm_two_cycle_plan_keeps_warmups_aa_pilot_and_latin_square(self):
        record = invoke_as_json(f"-PlanOnly {DECLARED_POLICY}")
        self.assertEqual(record["status"], "planned-not-executed")
        self.assertTrue(record["fixed_before_execution"])
        self.assertFalse(record["claims"]["native_execution"])
        self.assertEqual(record["tolerance_policy"]["status"], "declared-before-execution")
        self.assertEqual(record["tolerance_policy"]["counterbalanced_blocks"], 8)
        self.assertEqual(record["tolerance_policy"]["primary_samples_per_arm"], 8)
        self.assertEqual(record["tolerance_policy"]["extension_policy"].split(";", 1)[0], "none")

        rows = record["samples"]
        self.assertEqual(len(rows), 38)
        self.assertEqual([row["ordinal"] for row in rows], list(range(1, 39)))
        self.assertEqual(len({row["label"] for row in rows}), 38)

        arms = ["control-without-mir", "published-4.7", "replay", "candidate-mir5"]
        warmups = [row for row in rows if row["phase"] == "warmup"]
        self.assertEqual([row["arm"] for row in warmups], arms)
        pilot = [row for row in rows if row["phase"] == "aa-pilot"]
        self.assertEqual([row["arm"] for row in pilot], ["published-4.7", "published-4.7"])
        primary = [row for row in rows if row["phase"] == "counterbalanced-comparison"]
        self.assertEqual(len(primary), 32)
        expected_cycle = [
            ["control-without-mir", "published-4.7", "replay", "candidate-mir5"],
            ["published-4.7", "replay", "candidate-mir5", "control-without-mir"],
            ["replay", "candidate-mir5", "control-without-mir", "published-4.7"],
            ["candidate-mir5", "control-without-mir", "published-4.7", "replay"],
        ]
        self.assertEqual(
            [[row["arm"] for row in primary[index:index + 4]] for index in range(0, 32, 4)],
            expected_cycle * 2,
        )
        expected_primary = []
        for block, arms_in_block in enumerate(expected_cycle * 2, start=1):
            for position, arm in enumerate(arms_in_block, start=1):
                ordinal = 6 + len(expected_primary) + 1
                expected_primary.append({
                    "phase": "counterbalanced-comparison",
                    "arm": arm,
                    "block": block,
                    "position": position,
                    "label": f"{ordinal:02d}-counterbalanced-comparison-{arm}",
                })
        self.assertEqual(
            [{field: row[field] for field in expected_primary[0]} for row in primary],
            expected_primary,
        )
        for arm in arms:
            self.assertEqual(sorted(row["block"] for row in primary if row["arm"] == arm), list(range(1, 9)))
            self.assertEqual(sorted(row["position"] for row in primary if row["arm"] == arm), [1, 1, 2, 2, 3, 3, 4, 4])

    def test_published_only_repeatability_diagnostic_is_fixed_five_launches_and_not_a_comparison_plan(self):
        record = invoke_as_json(f"-PlanOnly -RepeatabilityDiagnostic {DECLARED_POLICY}")
        self.assertEqual(record["kind"], "MIR5ResponsiveMenuRepeatabilityDiagnosticPlanV1")
        self.assertEqual(record["status"], "planned-not-executed")
        self.assertEqual(record["endpoint"], "ordinary-responsive-menu")
        self.assertTrue(record["fixed_before_execution"])
        self.assertEqual(record["diagnostic"], {
            "mode": "published-only-repeatability",
            "warmup_samples": 1,
            "observation_samples": 4,
            "comparison": False,
            "release_qualification": False,
        })
        self.assertFalse(record["claims"]["native_execution"])
        self.assertFalse(record["claims"]["performance_comparison"])
        self.assertFalse(record["claims"]["release_qualification"])
        self.assertEqual(record["tolerance_policy"]["control_regression_tolerance_seconds"], 0.5)
        self.assertEqual(record["tolerance_policy"]["same_version_aa_pilot"]["relative_tolerance_percent"], 5)
        self.assertEqual(record["tolerance_policy"]["diagnostic_pair_count"], 2)
        self.assertNotIn("primary_samples_per_arm", record["tolerance_policy"])
        self.assertNotIn("counterbalanced_blocks", record["tolerance_policy"])
        self.assertEqual(
            record["samples"],
            [
                {"ordinal": 1, "phase": "repeatability-warmup", "arm": "published-4.7", "block": 0,
                 "position": 1, "label": "01-repeatability-warmup-published-4.7"},
                *[
                    {"ordinal": ordinal, "phase": "repeatability-observation", "arm": "published-4.7", "block": 1,
                     "position": ordinal - 1,
                     "label": f"{ordinal:02d}-repeatability-observation-published-4.7"}
                    for ordinal in range(2, 6)
                ],
            ],
        )
        refused = invoke_failure(f"-PlanOnly -RepeatabilityDiagnostic -CounterbalancedBlocks 64 {DECLARED_POLICY}")
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("repeatability-diagnostic-sample-count", refused.stderr + refused.stdout)

    def test_repeatability_preflight_does_not_require_replay_or_candidate_inputs(self):
        record = invoke_as_json(f"-Preflight -RepeatabilityDiagnostic {DECLARED_POLICY}")
        self.assertEqual(record["kind"], "MIR5ResponsiveMenuRepeatabilityDiagnosticPreflightV1")
        self.assertEqual(len(record["plan"]), 5)
        missing = {row["name"]: row["reason"] for row in record["missing"]}
        self.assertIn("PublishedArchive", missing)
        self.assertNotIn("ReplayArchive", missing)
        self.assertNotIn("CandidateArchive", missing)

    def test_sixty_four_block_plan_repeats_the_fixed_latin_cycle_with_balanced_positions(self):
        record = invoke_as_json(f"-PlanOnly -CounterbalancedBlocks 64 -MaxNewOutputMiB 8192 {DECLARED_POLICY}")
        self.assertEqual(record["tolerance_policy"]["counterbalanced_blocks"], 64)
        self.assertEqual(record["tolerance_policy"]["primary_samples_per_arm"], 64)
        rows = record["samples"]
        self.assertEqual(len(rows), 262)
        self.assertEqual([row["ordinal"] for row in rows], list(range(1, 263)))
        self.assertEqual(len({row["label"] for row in rows}), 262)
        self.assertEqual([row["arm"] for row in rows if row["phase"] == "warmup"], [
            "control-without-mir", "published-4.7", "replay", "candidate-mir5",
        ])
        self.assertEqual([row["arm"] for row in rows if row["phase"] == "aa-pilot"], ["published-4.7", "published-4.7"])
        primary = [row for row in rows if row["phase"] == "counterbalanced-comparison"]
        self.assertEqual(len(primary), 256)
        cycle = [
            ["control-without-mir", "published-4.7", "replay", "candidate-mir5"],
            ["published-4.7", "replay", "candidate-mir5", "control-without-mir"],
            ["replay", "candidate-mir5", "control-without-mir", "published-4.7"],
            ["candidate-mir5", "control-without-mir", "published-4.7", "replay"],
        ]
        self.assertEqual(
            [[row["arm"] for row in primary[index:index + 4]] for index in range(0, 256, 4)],
            cycle * 16,
        )
        for arm in ("control-without-mir", "published-4.7", "replay", "candidate-mir5"):
            arm_rows = [row for row in primary if row["arm"] == arm]
            self.assertEqual(sorted(row["block"] for row in arm_rows), list(range(1, 65)))
            self.assertEqual(sorted(row["position"] for row in arm_rows), [1] * 16 + [2] * 16 + [3] * 16 + [4] * 16)

    def test_counterbalanced_block_count_refuses_undeclared_values(self):
        for blocks in (0, 7, 9, 63, 65):
            refused = invoke_failure(f"-PlanOnly -CounterbalancedBlocks {blocks} {DECLARED_POLICY}")
            self.assertNotEqual(refused.returncode, 0)
            self.assertIn("CounterbalancedBlocks", refused.stderr + refused.stdout)

    def test_declared_ten_gib_peak_is_admitted_by_the_menu_parameter_contract_only(self):
        plan = invoke_as_json(f"-PlanOnly -ExpectedPeakMemoryMiB 10240 {DECLARED_POLICY}")
        self.assertEqual(plan["status"], "planned-not-executed")
        refused = invoke_failure(f"-PlanOnly -ExpectedPeakMemoryMiB 10241 {DECLARED_POLICY}")
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("ExpectedPeakMemoryMiB", refused.stderr + refused.stdout)

    def test_plan_marks_undeclared_tolerances_and_preflight_requires_them(self):
        plan = invoke_as_json("-PlanOnly")
        self.assertEqual(plan["tolerance_policy"]["status"], "required-before-execution")
        self.assertFalse(plan["claims"]["performance_measurement"])

        record = invoke_as_json("-Preflight")
        self.assertEqual(record["status"], "blocked-prerequisites")
        self.assertFalse(record["claims"]["native_execution"])
        missing = {row["name"]: row["reason"] for row in record["missing"]}
        self.assertEqual(missing["AaAbsoluteToleranceSeconds"], "positive-seconds-required")
        self.assertEqual(missing["AaRelativeTolerancePercent"], "positive-percent-required")
        self.assertEqual(missing["ControlRegressionToleranceSeconds"], "positive-seconds-required")
        self.assertEqual(
            missing["MinimumMirAddedTimeReductionPercent"],
            "at-least-50-and-at-most-100-percent-required",
        )
        self.assertEqual(missing["CandidateArchive"], "path-required")

    def test_f200_preflight_accepts_the_exact_engine_family_but_requires_real_inputs(self):
        record = invoke_as_json(
            f"-Preflight -ExpectedEngineVersion 2.0.77 -ExpectedFactorioLine 2.0 {DECLARED_POLICY}"
        )
        self.assertEqual(record["required_engine_version"], "2.0.77")
        self.assertEqual(record["required_factorio_line"], "2.0")
        self.assertEqual(record["tolerance_policy"]["status"], "declared-before-execution")
        seed = [row for row in record["missing"] if row["name"] == "PlayerDataPath"]
        self.assertEqual(seed, [{
            "name": "PlayerDataPath",
            "reason": "actual-credential-free-engine-prepared-player-data-required",
            "expected_engine_version": "2.0.77",
        }])

        mismatched = invoke_as_json(
            f"-Preflight -ExpectedEngineVersion 2.0.77 -ExpectedFactorioLine 2.1 {DECLARED_POLICY}"
        )
        line = [row for row in mismatched["missing"] if row["name"] == "ExpectedFactorioLine"]
        self.assertEqual(line, [{
            "name": "ExpectedFactorioLine",
            "reason": "must-match-expected-engine-family",
            "expected_engine_version": "2.0.77",
        }])

    def test_fully_present_preflight_accepts_an_empty_missing_collection(self):
        """A valid preflight must not turn its empty diagnostic list into an error."""
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            library = root / "library"
            library.mkdir()
            files = {
                "factorio": root / "factorio.exe",
                "profile": root / "profile.json",
                "published": root / "published.zip",
                "replay": root / "replay.zip",
                "candidate": root / "candidate.zip",
                "ordinary": root / "player-config.ini",
                "player_data": root / "player-data.json",
            }
            for path in files.values():
                path.write_text("present", encoding="utf-8")
            digest = "A" * 64
            arguments = " ".join(
                [
                    "-Preflight",
                    "-ExpectedEngineVersion 2.0.77",
                    "-ExpectedFactorioLine 2.0",
                    f"-FactorioBin {powershell_literal(files['factorio'])}",
                    f"-ExpectedFactorioSha256 {digest}",
                    f"-ArchiveLibrary {powershell_literal(library)}",
                    f"-ProfilePath {powershell_literal(files['profile'])}",
                    f"-ExpectedProfileSha256 {digest}",
                    f"-PublishedArchive {powershell_literal(files['published'])}",
                    f"-ExpectedPublishedSha256 {digest}",
                    f"-ReplayArchive {powershell_literal(files['replay'])}",
                    f"-ExpectedReplaySha256 {digest}",
                    f"-CandidateArchive {powershell_literal(files['candidate'])}",
                    f"-ExpectedCandidateSha256 {digest}",
                    f"-OrdinaryPlayerConfigPath {powershell_literal(files['ordinary'])}",
                    f"-ExpectedOrdinaryPlayerConfigSha256 {digest}",
                    f"-PlayerDataPath {powershell_literal(files['player_data'])}",
                    f"-ExpectedPlayerDataSha256 {digest}",
                    f"-OutputRoot {powershell_literal(root / 'output')}",
                    DECLARED_POLICY,
                ]
            )
            record = invoke_as_json(arguments)

        self.assertEqual(record["status"], "inputs-present-not-executed")
        self.assertEqual(record["missing"], [])
        self.assertEqual(record["tolerance_policy"]["status"], "declared-before-execution")
        self.assertEqual(len(record["plan"]), 38)

    def test_fully_present_repeatability_preflight_needs_no_replay_or_candidate_bytes(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            library = root / "library"
            library.mkdir()
            files = {
                "factorio": root / "factorio.exe",
                "profile": root / "profile.json",
                "published": root / "published.zip",
                "ordinary": root / "player-config.ini",
                "player_data": root / "player-data.json",
            }
            for path in files.values():
                path.write_text("present", encoding="utf-8")
            digest = "A" * 64
            arguments = " ".join(
                [
                    "-Preflight -RepeatabilityDiagnostic",
                    "-ExpectedEngineVersion 2.0.77",
                    "-ExpectedFactorioLine 2.0",
                    f"-FactorioBin {powershell_literal(files['factorio'])}",
                    f"-ExpectedFactorioSha256 {digest}",
                    f"-ArchiveLibrary {powershell_literal(library)}",
                    f"-ProfilePath {powershell_literal(files['profile'])}",
                    f"-ExpectedProfileSha256 {digest}",
                    f"-PublishedArchive {powershell_literal(files['published'])}",
                    f"-ExpectedPublishedSha256 {digest}",
                    f"-OrdinaryPlayerConfigPath {powershell_literal(files['ordinary'])}",
                    f"-ExpectedOrdinaryPlayerConfigSha256 {digest}",
                    f"-PlayerDataPath {powershell_literal(files['player_data'])}",
                    f"-ExpectedPlayerDataSha256 {digest}",
                    f"-OutputRoot {powershell_literal(root / 'output')}",
                    DECLARED_POLICY,
                ]
            )
            record = invoke_as_json(arguments)

        self.assertEqual(record["status"], "inputs-present-not-executed")
        self.assertEqual(record["missing"], [])
        self.assertEqual(record["kind"], "MIR5ResponsiveMenuRepeatabilityDiagnosticPreflightV1")
        self.assertEqual(len(record["plan"]), 5)

    def test_candidate_and_control_use_direct_library_selection_while_only_replay_swaps(self):
        result = invoke_dispatch_as_json()
        self.assertEqual(
            result["dispatches"],
            [
                {"label": "control", "version": None},
                {"label": "candidate", "version": "5.0.20000"},
                {"label": "replay", "version": "4.7.20002"},
            ],
        )
        self.assertTrue(result["control_swap_is_null"])
        self.assertTrue(result["candidate_swap_is_null"])
        self.assertEqual(result["replay_swaps"], 1)
        self.assertEqual(result["replay_swap"], {"replay": True})

    def test_host_swap_control_restores_bytes_after_action_failure_and_refuses_busy_lock(self):
        record = invoke_as_json("-HostSwapSelfTest")
        self.assertEqual(record["status"], "passed")
        self.assertTrue(record["action_failure_restored"])
        self.assertTrue(record["busy_lock_refused_without_mutation"])
        self.assertTrue(record["borrowed_lock_remained_owned_after_restore"])
        self.assertFalse(record["claims"]["native_execution"])

    def test_wrapper_uses_the_governed_actor_and_has_no_custody_launcher(self):
        source = SCRIPT.read_text(encoding="utf-8")
        self.assertIn("Invoke-MIRDirectLibraryResponsiveMenuSample", source)
        self.assertIn("Initialize-MIRDirectLibraryOrdinaryMenuSharedWriteData", source)
        self.assertIn("Get-MIRDirectLibraryOrdinaryMenuPlayerDataInput", source)
        self.assertIn("Assert-MIRLibraryIdle", source)
        self.assertIn("-MaxScanSeconds 1 -MaxEntriesPerRoot 100", source)
        self.assertIn("-Execute only with exclusive native ownership", source)
        self.assertIn("CandidateArchive", source)
        self.assertIn("candidate-mir5", source)
        self.assertIn("RepeatabilityDiagnostic", source)
        self.assertIn("MIR5ResponsiveMenuRepeatabilityDiagnosticObservationV1", source)
        self.assertIn(
            "Assert-MIRDirectLibraryStartupDeclaredInputs -ProfileDefinition $profileRaw "
            "-EngineIdentity $engine -ArchiveHashes $profileArchiveHashes -ErrorPrefix 'mir5-menu'",
            source,
        )
        self.assertIn("ExpectedFactorioLine", source)
        self.assertNotIn("Invoke-PrototypeCapture", source)
        self.assertNotIn("Invoke-NativeFixture", source)
        self.assertNotIn("git ", source)


if __name__ == "__main__":
    unittest.main(verbosity=2)
