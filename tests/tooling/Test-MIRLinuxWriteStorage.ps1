# No Factorio is launched. The opt-in Linux child exercises the real governor;
# default controls remain observation/composition only. Expectations are exact.
[CmdletBinding()]
param(
  [string]$RepoRoot=(Resolve-Path (Join-Path $PSScriptRoot '../..')).Path,
  [string]$LinuxDataTestParent='',
  [string]$LinuxLibraryRoot='',
  [switch]$GovernedSplitChild
)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
. (Join-Path $RepoRoot 'tools/lib/validation/NativeProbeResources.ps1')
if($GovernedSplitChild -and (-not $IsLinux -or -not $LinuxDataTestParent -or -not $LinuxLibraryRoot)){
  throw 'Governed split-path control requires actual Linux data/library test roots.'
}
$checks=0
function Assert-Storage([bool]$Condition,[string]$Name){if(-not $Condition){throw "[storage-control-$Name]"};$script:checks++}
function Refuses-Storage([scriptblock]$Action,[string]$Expected){
  $message='';try{& $Action | Out-Null}catch{$message=$_.Exception.Message}
  Assert-Storage ($message.Contains($Expected)) "$Expected observed=$message"
}
function New-StorageRow([string]$Device,[long]$Peak,[long]$Used,[long]$Reserve,[long]$Free,[long]$Mount=42){
  [pscustomobject]@{device=$Device;mount_id=$Mount;peak_new_bytes=$Peak;used_new_bytes=$Used;allocated_new_bytes=$Used;reserve_bytes=$Reserve;free_bytes=$Free}
}

# Exact boundary, then one byte below; no 20 GiB constant participates.
$data=New-StorageRow '8:2' 1000 0 200 1200
$volumes=@(Assert-MIRLinuxWriteCapacity -Rows @($data))
Assert-Storage ($volumes.Count -eq 1 -and $volumes[0].remaining_bytes -eq 1000 -and $volumes[0].reserve_bytes -eq 200) 'exact-initial-boundary'
$data.free_bytes=1199
Refuses-Storage {Assert-MIRLinuxWriteCapacity -Rows @($data)} '[mir-linux-storage-capacity]'
$data.used_new_bytes=400;$data.allocated_new_bytes=400;$data.free_bytes=800
$null=Assert-MIRLinuxWriteCapacity -Rows @($data)
Assert-Storage $true 'live-remaining-plus-margin'
$data.free_bytes=799
Refuses-Storage {Assert-MIRLinuxWriteCapacity -Rows @($data)} '[mir-linux-storage-capacity]'
$data.used_new_bytes=1001
Refuses-Storage {Assert-MIRLinuxWriteCapacity -Rows @($data)} '[mir441-resource-output-budget]'
$data.used_new_bytes=-1
Refuses-Storage {Assert-MIRLinuxWriteCapacity -Rows @($data)} '[mir-linux-storage-observation]'
$sparse=New-StorageRow '8:2' 1000 900 200 1090
$sparse.allocated_new_bytes=100
Refuses-Storage {Assert-MIRLinuxWriteCapacity -Rows @($sparse)} '[mir-linux-storage-capacity]'
$sparse.free_bytes=1100
$volume=@(Assert-MIRLinuxWriteCapacity -Rows @($sparse))[0]
Assert-Storage ($volume.remaining_bytes -eq 900) 'sparse-bytes-preserve-physical-reservation'

# Bind mounts share one capacity pool. Add peaks, retain one maximum margin,
# and use the lower observed free count rather than adding free space.
$control=New-StorageRow '8:1' 100 0 30 370 41
$library=New-StorageRow '8:1' 200 0 70 999 42
$volumes=@(Assert-MIRLinuxWriteCapacity -Rows @($control,$library))
Assert-Storage ($volumes.Count -eq 1 -and $volumes[0].remaining_bytes -eq 300 -and $volumes[0].reserve_bytes -eq 70 -and $volumes[0].free_bytes -eq 370) 'shared-device-budget'
$control.free_bytes=369
Refuses-Storage {Assert-MIRLinuxWriteCapacity -Rows @($control,$library)} '[mir-linux-storage-capacity]'
$control.free_bytes=130;$library.device='8:2';$library.free_bytes=270
$volumes=@(Assert-MIRLinuxWriteCapacity -Rows @($control,$library))
Assert-Storage ($volumes.Count -eq 2) 'distinct-destinations-no-system-disk-row'
$library.device='bad'
Refuses-Storage {Assert-MIRLinuxWriteCapacity -Rows @($control,$library)} '[mir441-resource-linux-mount-device]'
if(-not $IsLinux){
  Refuses-Storage {Read-MIRLinuxWriteStorage -Path 'unused' -Sha256 ('A'*64) -ControlRoot $RepoRoot -LibraryRoot $RepoRoot -MaxNewOutputBytes 1MB} '[mir-linux-storage-linux-required]'
}

$scratch=Join-Path $RepoRoot ('build/tmp/linux-write-controls-'+[guid]::NewGuid().ToString('N'))
try{
  [IO.Directory]::CreateDirectory($scratch) | Out-Null
  $dataRoot=Join-Path $scratch 'data';$controlRoot=Join-Path $scratch 'control';$libraryRoot=Join-Path $scratch 'library'
  foreach($directory in @($dataRoot,$controlRoot,$libraryRoot)){[IO.Directory]::CreateDirectory($directory) | Out-Null}
  $filesystemRoot=[IO.Path]::GetPathRoot($scratch)
  Assert-Storage ((Resolve-MIRLinuxWritePath -Path $filesystemRoot) -ceq $filesystemRoot) 'filesystem-root-metadata'
  $minimal=Join-Path $scratch 'legacy-scan';[IO.Directory]::CreateDirectory($minimal) | Out-Null
  $junction=Join-Path $minimal 'excluded'
  New-Item -ItemType $(if($IsWindows){'Junction'}else{'SymbolicLink'}) -Path $junction -Target $libraryRoot | Out-Null
  try{
    Refuses-Storage {Get-MIRNativeProbeRemainingOutputBytes -Context ([pscustomobject]@{aliases=@();root=$minimal})} '[mir441-resource-output-scan-incomplete] '
  }finally{[IO.Directory]::Delete($junction)}
  if($LinuxDataTestParent -or $LinuxLibraryRoot){
    if(-not $IsLinux -or -not $LinuxDataTestParent -or -not $LinuxLibraryRoot){throw 'Linux mount controls require both explicit existing input roots.'}
    $parent=Resolve-MIRLinuxWritePath -Path $LinuxDataTestParent
    if(-not (Test-Path -LiteralPath $parent -PathType Container)){throw 'Missing external test parent.'}
    $external=Join-Path $parent ('write-storage-control-'+[guid]::NewGuid().ToString('N'))
    try{
      [IO.Directory]::CreateDirectory($external) | Out-Null
      $planRoots=@()
      foreach($spec in @(@('control',$controlRoot,1MB),@('data',$external,2MB),@('library',$LinuxLibraryRoot,1MB))){
        $mount=Invoke-MIR441LinuxResourceObservation -Operation mount-identity -Path $spec[1]
        $planRoots += [ordered]@{role=$spec[0];path=$spec[1];peak_new_bytes=[long]$spec[2];reserve_bytes=1MB;mount_id=$mount.mount_id;device=$mount.device;mount_point=$mount.mount_point;filesystem_type=$mount.filesystem_type}
      }
      $plan=[ordered]@{schema=1;execution_account=[Environment]::UserName;roots=$planRoots}
      $planPath=Join-Path $scratch 'storage.json'
      function Read-StorageControlPlan {
        param([switch]$ActiveJobRoots)
        $plan | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $planPath
        Read-MIRLinuxWriteStorage -Path $planPath -Sha256 (Get-FileHash -LiteralPath $planPath).Hash -ControlRoot $controlRoot -LibraryRoot $LinuxLibraryRoot -MaxNewOutputBytes 4MB -ActiveJobRoots:$ActiveJobRoots
      }
      $storage=Read-StorageControlPlan
      $observed=Get-MIRLinuxWriteStorageObservation -Storage $storage
      Assert-Storage ($observed.roots.Count -eq 3 -and @($observed.roots | Where-Object used_new_bytes -NE 0).Count -eq 0) 'actual-linux-mounted-roots'
      [IO.File]::WriteAllBytes((Join-Path $external 'observed.bin'),[byte[]]::new(113))
      Refuses-Storage {Read-StorageControlPlan} '[mir-linux-storage-job-not-empty]'
      $activeStorage=Read-StorageControlPlan -ActiveJobRoots
      $observed=Get-MIRLinuxWriteStorageObservation -Storage $activeStorage
      $dataGrowth=@($observed.roots | Where-Object role -CEQ 'data')[0]
      $allocated=[int64]((& /usr/bin/du -sB1 -- $external) -split '\s+')[0]
      Assert-Storage ($dataGrowth.logical_new_bytes -eq 113 -and $dataGrowth.allocated_new_bytes -eq $allocated -and
        $dataGrowth.used_new_bytes -eq $allocated -and $allocated -gt 113) 'actual-linux-data-allocation'
      $plan.roots[1].peak_new_bytes=113L
      Refuses-Storage {Read-StorageControlPlan -ActiveJobRoots} '[mir441-resource-output-budget]'
      $plan.roots[1].peak_new_bytes=2MB
      Remove-Item -LiteralPath (Join-Path $external 'observed.bin')
      $sparse=Join-Path $controlRoot 'sparse.bin'
      $sparseStream=[IO.File]::Open($sparse,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
      try{$sparseStream.SetLength(256KB)}finally{$sparseStream.Dispose()}
      $observed=Get-MIRLinuxWriteStorageObservation -Storage $activeStorage
      $controlGrowth=@($observed.roots | Where-Object role -CEQ 'control')[0]
      Assert-Storage ($controlGrowth.logical_new_bytes -eq 256KB -and $controlGrowth.used_new_bytes -eq 256KB -and
        $controlGrowth.allocated_new_bytes -lt 128KB) 'sparse-logical-budget-preserved'
      $plan.roots[0].peak_new_bytes=128KB
      Refuses-Storage {Read-StorageControlPlan -ActiveJobRoots} '[mir441-resource-output-budget]'
      $plan.roots[0].peak_new_bytes=1MB
      Remove-Item -LiteralPath $sparse
      $python=(Get-Command python3 -ErrorAction Stop).Source
      $bindSocket='import os, socket, sys; os.chdir(sys.argv[1]); listener=socket.socket(socket.AF_UNIX); listener.bind(sys.argv[2])'
      $ownedSocket=Join-Path $controlRoot 'runtime.sock'
      & $python -I -B -c $bindSocket $controlRoot 'runtime.sock'
      Assert-Storage ($LASTEXITCODE -eq 0) 'bind-owned-unix-socket'
      try{
        $observed=Get-MIRLinuxWriteStorageObservation -Storage $activeStorage
        $controlGrowth=@($observed.roots | Where-Object role -CEQ 'control')[0]
        $allocated=[int64]((& /usr/bin/du -sB1 -- $controlRoot) -split '\s+')[0]
        Assert-Storage ($controlGrowth.logical_new_bytes -eq 0 -and $controlGrowth.used_new_bytes -eq $allocated) 'owned-unix-socket-metadata-only'
      }finally{[IO.File]::Delete($ownedSocket)}
      $librarySocket=Join-Path $LinuxLibraryRoot 'mod-list.json.mir-new'
      Assert-Storage (-not (Test-Path -LiteralPath $librarySocket)) 'fresh-library-control-name'
      & $python -I -B -c $bindSocket $LinuxLibraryRoot 'mod-list.json.mir-new'
      Assert-Storage ($LASTEXITCODE -eq 0) 'bind-library-control-opponent'
      try{Refuses-Storage {Get-MIRLinuxWriteStorageObservation -Storage $activeStorage} '[mir-linux-storage-library-control]'}
      finally{[IO.File]::Delete($librarySocket)}
      $linkedOutput=Join-Path $controlRoot 'linked-output'
      New-Item -ItemType SymbolicLink -Path $linkedOutput -Target $external | Out-Null
      try{
        $scanError=''
        try{$null=Get-MIRLinuxWriteStorageObservation -Storage $activeStorage}catch{$scanError=$_.Exception.Message}
        $scanPrefix='[mir441-resource-output-scan-incomplete] '
        Assert-Storage ($scanError.StartsWith($scanPrefix,[StringComparison]::Ordinal)) 'split-incomplete-scan-stops'
        $detail=$scanError.Substring($scanPrefix.Length)|ConvertFrom-Json
        Assert-Storage ($detail.root_role -ceq 'control' -and $detail.usage.stopped_by -ceq 'reparse-point' -and $detail.usage.reparse_points -eq 1 -and -not $detail.usage.complete) 'split-incomplete-scan-detail'
      }finally{[IO.Directory]::Delete($linkedOutput)}
      $plan.roots[1].mount_id++
      Refuses-Storage {Read-StorageControlPlan} '[mir-linux-storage-mount-changed]'
      $plan.roots[1].mount_id--
      $plan.execution_account='not-the-execution-owner'
      Refuses-Storage {Read-StorageControlPlan} '[mir-linux-storage-execution-account]'
      $plan.execution_account=[Environment]::UserName
      # This opponent changes only data placement. Keep its mount pins true
      # to that path so a separate data filesystem does not reject the stale
      # mount/path pair before the intended checkout-containment predicate.
      $dataRow=$plan.roots[1]
      $plan.roots[1]=[ordered]@{}
      foreach($key in $dataRow.Keys){$plan.roots[1][$key]=$dataRow[$key]}
      $plan.roots[1].path=$controlRoot
      foreach($key in @('mount_id','device','mount_point','filesystem_type')){
        $plan.roots[1][$key]=$plan.roots[0][$key]
      }
      Refuses-Storage {Read-StorageControlPlan} '[mir-linux-storage-data-external]'
      $plan.roots[1]=$dataRow
      $link=Join-Path $scratch 'linked-data'
      New-Item -ItemType SymbolicLink -Path $link -Target $external | Out-Null
      Refuses-Storage {Resolve-MIRLinuxWritePath -Path $link} '[mir-linux-storage-reparse]'
      Remove-Item -LiteralPath $link
      # Run the real library launch path/config guards against this actual
      # external data mount. Only final archive activation observation is
      # substituted: this host control never leases the supplied library.
      . (Join-Path $RepoRoot 'tools/lib/compatibility/LibraryActivation.ps1')
      $activationGuard=${function:Assert-MIRLibraryActivation}
      $script:storageLaunchObservations=0
      function Assert-MIRLibraryActivation {param($Activation,$OwnedProcesses) $script:storageLaunchObservations++}
      $launchConfig=Join-Path $external 'config.ini'
      $launchWrite=Join-Path $external 'write-data'
      try{
        [IO.Directory]::CreateDirectory($launchWrite) | Out-Null
        $launchEngine=Join-Path $scratch 'launch-engine/bin/x64/factorio'
        $launchData=Join-Path $scratch 'launch-engine/data'
        [IO.Directory]::CreateDirectory($launchData) | Out-Null
        [IO.File]::WriteAllText($launchConfig,"[path]`nread-data=$launchData`nwrite-data=$launchWrite`n[other]`nenable-new-mods=false`n")
        $launchActivation=[pscustomobject]@{library=$LinuxLibraryRoot;engine_data=$launchData}
        $launchArguments=@('--config',$launchConfig,'--mod-directory',$LinuxLibraryRoot)
        $launchPolicy=[pscustomobject]@{linux_write_storage=$storage}
        Refuses-Storage {Assert-MIRLibraryLaunch -Activation $launchActivation -FactorioBin $launchEngine -Arguments $launchArguments} '[mir441-resource-output-root]'
        Assert-MIRLibraryLaunch -Activation $launchActivation -FactorioBin $launchEngine -Arguments $launchArguments -WriteStoragePolicy $launchPolicy
        Assert-Storage ($script:storageLaunchObservations -eq 1) 'external-config-launch-observation'
        # Exercise the actual generic fixture stage's handoff too. Stop at
        # the process boundary after its real path/library launch validation.
        $tokens=$null;$parseErrors=$null
        $runnerAst=[Management.Automation.Language.Parser]::ParseFile((Join-Path $RepoRoot 'tools/Invoke-NativeFixture.ps1'),[ref]$tokens,[ref]$parseErrors)
        $stage=@($runnerAst.FindAll({param($node) $node -is [Management.Automation.Language.FunctionDefinitionAst] -and $node.Name -ceq 'Invoke-FixtureStage'},$true))
        Assert-Storage ($parseErrors.Count -eq 0 -and $stage.Count -eq 1) 'actual-fixture-stage-source'
        Invoke-Expression $stage[0].Extent.Text
        $processActor=${function:Invoke-MIRNativeProbeFactorioProcess}
        function Invoke-MIRNativeProbeFactorioProcess {throw '[storage-control-before-native-process]'}
        try{
          $config=$launchConfig;$writeData=$launchWrite;$activation=$launchActivation;$engine=$launchEngine
          $historicalProcess=$true;$historical=$true;$historicalFixture=@{factorio_version='0.13'}
          $historicalProcessVersion=$historicalFixture.factorio_version
          $activeModsObserverName='';$resources=[pscustomobject]@{policy=$launchPolicy};$TimeoutSeconds=30;$AdmissionWaitSeconds=0
          Refuses-Storage {Invoke-FixtureStage -Name 'launch-composition-control' -StageArguments @('--create','unused.zip')} '[storage-control-before-native-process]'
        }finally{Set-Item Function:Invoke-MIRNativeProbeFactorioProcess $processActor}
        Assert-Storage ($script:storageLaunchObservations -eq 2) 'generic-fixture-admitted-launch-handoff'
        $dataPin=@($storage.roots | Where-Object role -CEQ 'data')[0]
        $dataPin.mount_id++
        try{Refuses-Storage {Assert-MIRLibraryLaunch -Activation $launchActivation -FactorioBin $launchEngine -Arguments $launchArguments -WriteStoragePolicy $launchPolicy} '[mir-linux-storage-mount-changed]'}finally{$dataPin.mount_id--}
        [IO.File]::WriteAllText($launchConfig,"[path]`nread-data=$launchData`nwrite-data=$controlRoot`n[other]`nenable-new-mods=false`n")
        Refuses-Storage {Assert-MIRLibraryLaunch -Activation $launchActivation -FactorioBin $launchEngine -Arguments $launchArguments -WriteStoragePolicy $launchPolicy} '[mir-linux-storage-output-path]'
        Assert-Storage ($script:storageLaunchObservations -eq 2) 'bad-launch-paths-stop-before-activation'
      }finally{
        Set-Item Function:Assert-MIRLibraryActivation $activationGuard
        if(Test-Path -LiteralPath $launchConfig){Remove-Item -LiteralPath $launchConfig}
        if(Test-Path -LiteralPath $launchWrite){[IO.Directory]::Delete($launchWrite)}
      }
      if($GovernedSplitChild){
        # Exercise the existing actor, not its later mock: real POSIX session,
        # control working directory/TEMP, external data captures and cleanup.
        # The admitted data root is absent, as in a fresh dispatcher packet.
        Assert-Storage (@(Get-ChildItem -LiteralPath $external -Force).Count -eq 0) 'fresh-data-root-empty'
        [IO.Directory]::Delete($external)
        $plan | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $planPath
        $context=New-MIRNativeProbeResourceContext -RepoRoot $RepoRoot -OutputRoot $controlRoot -ExpectedPeakMemoryMiB 128 -MaxNewOutputMiB 4 -UseExactOutputRoot -LinuxStoragePlanPath $planPath -LinuxStoragePlanSha256 (Get-FileHash -LiteralPath $planPath).Hash -LibraryRoot $LinuxLibraryRoot
        $payload=Join-Path $context.root 'split-child.bin'
        Assert-Storage (-not (Test-Path -LiteralPath $external)) 'admission-does-not-create-data-root'
        Refuses-Storage {Invoke-MIR441MonitoredProcess -FilePath $python -Arguments @('-I','-B','-c','import sys; open(sys.argv[1], "xb").close()',$payload) -WorkRoot $controlRoot -Policy $context.policy -LedgerPath (Join-Path $external 'refused.jsonl') -StdoutPath (Join-Path $controlRoot 'outside.log') -EstimatedPeakBytes 1MB -ExpectedPeakMemoryBytes 128MB -TimeoutSeconds 30} '[mir-linux-storage-output-path]'
        Assert-Storage (-not (Test-Path -LiteralPath $external) -and -not (Test-Path -LiteralPath (Join-Path $controlRoot 'outside.log'))) 'refused-capture-creates-no-data-or-child-output'
        [IO.Directory]::CreateDirectory($external)|Out-Null
        $opposingCapture=Join-Path $external 'must-not-open.stdout'
        foreach($kind in @('directory','fifo')){
          $badLedger=Join-Path $external ('bad-ledger-'+$kind)
          if($kind -ceq 'directory'){[IO.Directory]::CreateDirectory($badLedger)|Out-Null}
          else{& $python -I -B -c 'import os, sys; os.mkfifo(sys.argv[1])' $badLedger;Assert-Storage ($LASTEXITCODE -eq 0) 'create-bad-ledger-fifo'}
          try{
            Refuses-Storage {Invoke-MIR441MonitoredProcess -FilePath $python -Arguments @('-I','-B','-c','import sys; open(sys.argv[1], "xb").close()',$payload) -WorkRoot $controlRoot -Policy $context.policy -LedgerPath $badLedger -StdoutPath $opposingCapture -EstimatedPeakBytes 1MB -ExpectedPeakMemoryBytes 128MB -TimeoutSeconds 30} '[mir441-resource-output-leaf]'
            Assert-Storage (-not (Test-Path -LiteralPath $payload) -and -not (Test-Path -LiteralPath $opposingCapture)) "bad-ledger-$kind-before-child-and-capture"
          }finally{
            if($kind -ceq 'directory'){[IO.Directory]::Delete($badLedger)}else{[IO.File]::Delete($badLedger)}
          }
        }
        [IO.Directory]::Delete($external)
        $actor=@'
import json, os, socket, stat, sys, time
assert all(os.path.isfile(path) for path in sys.argv[2:]), "capture handles not reserved before child"
with open(sys.argv[1], "xb") as output:
    output.write(b"Z" * 65536)
cwd, temp = os.getcwd(), os.environ["TMPDIR"]
with socket.socket(socket.AF_UNIX) as listener:
    os.chdir(temp)
    listener.bind("runtime.sock")
    has_socket = stat.S_ISSOCK(os.lstat("runtime.sock").st_mode)
    os.mkfifo("runtime.pipe", 0o600)
    has_pipe = stat.S_ISFIFO(os.lstat("runtime.pipe").st_mode)
    os.chdir(cwd)
    time.sleep(2)
print(json.dumps({"cwd": cwd, "temp": temp, "pid": os.getpid(), "session": os.getsid(0),
                  "has_socket": has_socket, "has_pipe": has_pipe}))
'@
        $run=Invoke-MIRNativeProbeProcess -Context $context -FilePath $python -Arguments @('-I','-B','-c',$actor,$payload,(Join-Path $external 'process-1.stdout.txt'),(Join-Path $external 'process-1.stderr.txt'),(Join-Path $external 'process-1.resources.jsonl')) -TimeoutSeconds 30
        $witness=Get-Content -LiteralPath $run.stdout -Raw | ConvertFrom-Json
        Assert-Storage ($run.result.passed -and $run.result.exit_code -eq 0 -and $witness.cwd -ceq $controlRoot) 'governed-child-control-cwd'
        Assert-Storage ((Test-MIR441PathContained -Root $controlRoot -Path $witness.temp) -and -not (Test-Path -LiteralPath $witness.temp)) 'governed-child-owned-temp-cleanup'
        Assert-Storage ($witness.pid -eq $witness.session -and $witness.has_socket -and $witness.has_pipe) 'governed-child-owned-session-and-ipc'
        foreach($capture in @($run.stdout,$run.stderr,$run.ledger)){
          Assert-Storage ((Test-MIR441PathContained -Root $external -Path $capture) -and (Test-Path -LiteralPath $capture -PathType Leaf)) 'governed-child-data-capture-file'
        }
        $monitor=@(Get-Content -LiteralPath $run.ledger | Where-Object {$_} | ForEach-Object {$_ | ConvertFrom-Json})
        Assert-Storage ($monitor.Count -ge 2 -and @($monitor | Where-Object {$null -ne $_.PSObject.Properties['phase'] -and $_.phase -ceq 'completed'}).Count -eq 1 -and $monitor[-1].phase -ceq 'completed' -and $monitor[-1].exit_code -eq 0) 'governed-child-monitor-completion'
        Assert-Storage (@($monitor | Where-Object {$null -ne $_.PSObject.Properties['process'] -and $_.process.phase -ceq 'running'}).Count -ge 1) 'governed-child-monitor-live-sample'
        Assert-Storage (@(Get-ChildItem -LiteralPath $controlRoot -Force).Count -eq 0) 'governed-child-control-residue'
        $payloadBytes=[IO.File]::ReadAllBytes($payload)
        Assert-Storage ($payloadBytes.Length -eq 65536 -and @($payloadBytes|Where-Object {$_ -ne 90}).Count -eq 0) 'governed-child-external-file'
        Write-MIRNativeProbeResult -Context $context -Record ([ordered]@{kind='MIRLinuxGovernedSplitChildControlV1';passed=$true;factorio_started=$false;child=$witness;data_root=$context.root;payload_sha256=(Get-FileHash -LiteralPath $payload).Hash})
        Assert-Storage (Test-Path -LiteralPath (Join-Path $external 'result.json') -PathType Leaf) 'governed-child-result-custody'
      }
    }finally{
      # Recheck the actual mount before removing the single fresh child; never
      # delete the supplied parent, archive library or an unmounted fallback.
      if($null -ne (Get-Variable storage -ErrorAction SilentlyContinue)){$null=Get-MIRLinuxWriteStorageObservation -Storage $storage}
      Remove-MIR441ContainedTree -AdmittedRoot $parent -Path $external
    }
  }
  if($IsLinux){
    # Only the eight named controls belong to the library allowance.
    [IO.File]::WriteAllBytes((Join-Path $libraryRoot 'dependency.zip'),[byte[]]::new(4096))
    $names=@('mod-list.json','mod-settings.json.mir-new','.mir-active-profile.json.mir-new')
    $sizes=@(11,7,19)
    for($i=0;$i -lt $names.Count;$i++){[IO.File]::WriteAllBytes((Join-Path $libraryRoot $names[$i]),[byte[]]::new($sizes[$i]))}
    $usage=(Get-MIRLinuxWriteUsage -Path $libraryRoot -Role library).usage
    $blocks=(& /usr/bin/stat -c '%b' -- ($names | ForEach-Object {Join-Path $libraryRoot $_}) | Measure-Object -Sum).Sum
    Assert-Storage ($usage.files -eq 3 -and $usage.bytes -eq 37 -and $usage.allocated_bytes -eq 512*$blocks) 'library-control-only-accounting'
  }
  $pin=[pscustomobject]@{role='data';path=$dataRoot;device='8:2';mount_id=42L;mount_point=$scratch;filesystem_type='exfat'}
  $policy=[pscustomobject]@{linux_write_storage=[pscustomobject]@{roots=@($pin)}}
  $script:storageTestMount=[pscustomobject]@{device='8:2';mount_id=42L;mount_point=$scratch;filesystem_type='exfat'}
  function Invoke-MIR441LinuxResourceObservation {param($Operation,$Path) $script:storageTestMount}
  $log=Join-Path $dataRoot 'process.stdout.txt'
  Assert-Storage ((Resolve-MIR441ProcessOutputPath -Policy $policy -Path $log) -ceq $log) 'data-output-composition'
  Refuses-Storage {Resolve-MIR441ProcessOutputPath -Policy $policy -Path (Join-Path $controlRoot 'escape.log')} '[mir-linux-storage-output-path]'
  $missingParent=Join-Path $scratch 'missing-parent'
  $pin.path=Join-Path $missingParent 'data'
  try{
    Refuses-Storage {Resolve-MIR441ProcessOutputPath -Policy $policy -Path (Join-Path $pin.path 'process.stdout.txt')} '[mir-linux-storage-data-parent-missing]'
    Assert-Storage (-not (Test-Path -LiteralPath $missingParent)) 'missing-outside-data-parent-not-created'
  }finally{$pin.path=$dataRoot}
  $captureLink=Join-Path $dataRoot 'linked-capture'
  New-Item -ItemType $(if($IsWindows){'Junction'}else{'SymbolicLink'}) -Path $captureLink -Target $controlRoot | Out-Null
  try{
    Refuses-Storage {Resolve-MIR441ProcessOutputPath -Policy $policy -Path (Join-Path $captureLink 'escape.log')} '[mir-linux-storage-reparse]'
    Assert-Storage (-not (Test-Path -LiteralPath (Join-Path $controlRoot 'escape.log'))) 'linked-capture-no-write'
  }finally{[IO.Directory]::Delete($captureLink)}
  $script:storageTestMount.mount_id=99L
  Refuses-Storage {Resolve-MIR441ProcessOutputPath -Policy $policy -Path $log} '[mir-linux-storage-mount-changed]'
  $script:storageTestMount.mount_id=42L;$script:storageTestMount.device='8:1'
  Refuses-Storage {Resolve-MIR441ProcessOutputPath -Policy $policy -Path $log} '[mir-linux-storage-mount-changed]'
  $script:storageTestMount.device='8:2';$script:storageTestMount.filesystem_type='ext4'
  Refuses-Storage {Resolve-MIR441ProcessOutputPath -Policy $policy -Path $log} '[mir-linux-storage-mount-changed]'

  $script:storageTestObservation=[pscustomobject]@{roots=@(
    [pscustomobject]@{role='control';used_new_bytes=10L;peak_new_bytes=100L},
    [pscustomobject]@{role='data';used_new_bytes=20L;peak_new_bytes=200000L},
    [pscustomobject]@{role='library';used_new_bytes=30L;peak_new_bytes=100L})}
  function Get-MIRLinuxWriteStorageObservation {param($Storage) $script:storageTestObservation}
  $context=[pscustomobject]@{root=$dataRoot;control_root=$controlRoot;policy=$policy;max_new_output_bytes=200200L;result_reserve_bytes=64KB;process_index=0;runs=[Collections.Generic.List[object]]::new()}
  Assert-Storage ((Get-MIRNativeProbeRemainingOutputBytes -Context $context -IncludeResultReserve) -eq 199980) 'data-budget-bounds-remaining'
  function Invoke-MIR441MonitoredProcess {
    param($FilePath,$Arguments,$WorkRoot,$Policy,$EstimatedPeakBytes,$ExpectedPeakMemoryBytes,$LedgerPath,$StdoutPath,$StderrPath,$TimeoutSeconds,$CompletionPredicate)
    $script:storageTestInvocation=$PSBoundParameters
    [pscustomobject]@{passed=$true}
  }
  $context | Add-Member -NotePropertyName peak_memory_bytes -NotePropertyValue 1GB
  $null=Invoke-MIRNativeProbeProcess -Context $context -FilePath 'mock-engine' -Arguments @('--mock')
  Assert-Storage ($script:storageTestInvocation.WorkRoot -ceq $controlRoot -and $script:storageTestInvocation.StdoutPath -ceq (Join-Path $dataRoot 'process-1.stdout.txt') -and $script:storageTestInvocation.LedgerPath -ceq (Join-Path $dataRoot 'process-1.resources.jsonl')) 'actor-control-data-split'
  Refuses-Storage {Add-MIRNativeProbeImmutableLease -Context $context -Lease ([pscustomobject]@{})} '[mir-linux-storage-no-external-hardlinks]'
}finally{
  # Only this exact fresh, contained test tree is disposable.
  Remove-MIR441ContainedTree -AdmittedRoot (Join-Path $RepoRoot 'build/tmp') -Path $scratch
}
Write-Output "Linux write-storage controls passed: $checks; no native execution."
