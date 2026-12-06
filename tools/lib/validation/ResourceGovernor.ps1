Set-StrictMode -Version Latest
. (Join-Path $PSScriptRoot 'NativeProbeCommon.ps1')
. (Join-Path $PSScriptRoot 'LinuxWriteStorage.ps1')

function Test-MIR441UseLinuxHostMemory {
  return ($IsLinux -and $env:MIR_NATIVE_USE_HOST_MEMORY -ceq '1')
}

function Get-MIR441PhysicalMemorySnapshot {
  if (-not $IsWindows) { throw '[mir441-resource-monitor-windows-required]' }
  if ($null -eq ('MIR441MemoryNative' -as [type])) {
    Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class MIR441MemoryNative {
  [StructLayout(LayoutKind.Sequential)] public struct Info {
    public uint Size;
    public UIntPtr CommitTotal,CommitLimit,CommitPeak,PhysicalTotal,PhysicalAvailable,SystemCache,KernelTotal,KernelPaged,KernelNonpaged,PageSize;
    public uint Handles,Processes,Threads;
  }
  [DllImport("psapi.dll",SetLastError=true)] static extern bool GetPerformanceInfo(out Info info,uint size);
  public static Info Read() {
    Info info;
    if(!GetPerformanceInfo(out info,(uint)Marshal.SizeOf(typeof(Info)))) throw new System.ComponentModel.Win32Exception();
    return info;
  }
}
'@
  }
  $info=[MIR441MemoryNative]::Read();$page=$info.PageSize.ToUInt64()
  return [pscustomobject][ordered]@{total_bytes=[int64]($info.PhysicalTotal.ToUInt64()*$page);free_bytes=[int64]($info.PhysicalAvailable.ToUInt64()*$page);committed_bytes=[int64]($info.CommitTotal.ToUInt64()*$page);commit_limit_bytes=[int64]($info.CommitLimit.ToUInt64()*$page)}
}

function Resolve-MIR441LinuxObservationFailureCode {
  param([string]$Code)
  if($Code-match'^mir441-linux-[a-z0-9-]+$'-or$Code-cin@('mir441-owned-root-identity','mir441-owned-child-identity','mir441-owned-session-identity')){return $Code}
  return 'mir441-resource-linux-observer'
}

function Invoke-MIR441LinuxResourceObservation {
  param(
    [Parameter(Mandatory)][ValidateSet('snapshot','mount-identity','storage-usage','process-identity','process-tree')][string]$Operation,
    [int]$ProcessId=0,
    [int64]$RootStartTicks=0,
    [int64]$SessionId=0,
    [string]$Path='',
    [ValidateSet('control','data','library')][string]$StorageRole
  )
  if(-not$IsLinux){throw '[mir441-resource-linux-required]'}
  $python=Get-Command python3 -ErrorAction SilentlyContinue
  $helper=Join-Path $PSScriptRoot 'LinuxResourceObservation.py'
  if($null-eq$python-or-not(Test-Path -LiteralPath $helper -PathType Leaf)){throw '[mir441-resource-linux-observer-unavailable]'}
  $arguments=[Collections.Generic.List[string]]::new();[void]$arguments.Add($Operation)
  if($Operation -cin @('mount-identity','storage-usage')){
    if([string]::IsNullOrWhiteSpace($Path)){throw '[mir441-resource-linux-mount-identity]'}
    [void]$arguments.Add('--path');[void]$arguments.Add($Path)
    if($Operation -ceq 'storage-usage'){
      if(-not $StorageRole){throw '[mir441-linux-storage-usage]'}
      [void]$arguments.Add('--storage-role');[void]$arguments.Add($StorageRole)
    }
  }elseif($Operation-cne'snapshot'){
    if($ProcessId-le0){throw '[mir441-resource-linux-process-identity]'}
    [void]$arguments.Add('--pid');[void]$arguments.Add([string]$ProcessId)
    if($Operation-ceq'process-tree'){
      if($RootStartTicks-le0){throw '[mir441-resource-linux-process-identity]'}
      [void]$arguments.Add('--root-start-ticks');[void]$arguments.Add([string]$RootStartTicks)
      if($SessionId-gt0){[void]$arguments.Add('--session-id');[void]$arguments.Add([string]$SessionId)}
    }
  }
  $lines=@(& $python.Source $helper @arguments 2>&1);$exit=$LASTEXITCODE
  if($lines.Count-ne1){throw '[mir441-resource-linux-observer-output]'}
  try{$envelope=([string]$lines[0]|ConvertFrom-Json -Depth 100)}catch{throw '[mir441-resource-linux-observer-json]'}
  if($exit-ne0-or$null-eq$envelope-or-not[bool]$envelope.ok){
    $code=Resolve-MIR441LinuxObservationFailureCode -Code ([string]$envelope.code)
    $failure=[InvalidOperationException]::new('['+$code+']')
    if($null-ne$envelope-and$null-ne$envelope.PSObject.Properties['detail']){
      $failure.Data['mir441_linux_observation']=$envelope.detail
    }
    throw $failure
  }
  return $envelope.value
}

function Get-MIR441LinuxProcessIdentity {
  param([Parameter(Mandatory)][int]$ProcessId)
  # The helper reads only the owned PID's stat identity.  It never inspects a
  # command line or environment, so unrelated process data stays out of the
  # watchdog evidence.
  $probe=Invoke-MIR441LinuxResourceObservation -Operation process-identity -ProcessId $ProcessId
  if(($null -ne $probe.PSObject.Properties['exited']) -and [bool]$probe.exited){throw '[mir441-owned-root-identity]'}
  return $probe
}

function Wait-MIR441LinuxLaunchReceipt {
  param([Parameter(Mandatory)][Diagnostics.Process]$Process,[Parameter(Mandatory)][string]$Path,[ValidateRange(1,5)][int]$TimeoutSeconds=2)
  $deadline=[DateTimeOffset]::UtcNow.AddSeconds($TimeoutSeconds)
  while($true){
    if(Test-Path -LiteralPath $Path -PathType Leaf){
      try{$item=Get-Item -LiteralPath $Path -Force -ErrorAction Stop}catch{throw '[mir441-resource-linux-launch-receipt]'}
      if(($item.Attributes-band[IO.FileAttributes]::ReparsePoint)-or-not($item-is[IO.FileInfo])-or$item.Length-le0-or$item.Length-gt1024){throw '[mir441-resource-linux-launch-receipt]'}
      try{$receipt=([IO.File]::ReadAllText($item.FullName,[Text.UTF8Encoding]::new($false))|ConvertFrom-Json -Depth 4)}catch{throw '[mir441-resource-linux-launch-receipt]'}
      $names=@($receipt.PSObject.Properties.Name|Sort-Object)
      if($names.Count-ne4-or($names-join',')-cne'kind,pid,session_id,start_ticks'-or[string]$receipt.kind-cne'MIR441LinuxNativeLaunchV1'-or$receipt.pid-isnot[Int64]-or$receipt.start_ticks-isnot[Int64]-or$receipt.session_id-isnot[Int64]){throw '[mir441-resource-linux-launch-receipt]'}
      try{[int]$mirLinuxRootPid=$receipt.pid;[int64]$startTicks=$receipt.start_ticks;[int64]$sessionId=$receipt.session_id}catch{throw '[mir441-resource-linux-launch-receipt]'}
      if($mirLinuxRootPid-ne$Process.Id-or$mirLinuxRootPid-le0-or$startTicks-le0-or$sessionId-ne$mirLinuxRootPid){throw '[mir441-resource-linux-launch-receipt]'}
      $identity=Invoke-MIR441LinuxResourceObservation -Operation process-identity -ProcessId $mirLinuxRootPid
      if(($null -eq $identity.PSObject.Properties['exited']) -or -not [bool]$identity.exited){
        if(([int64]$identity.start_ticks -ne $startTicks) -or ([int64]$identity.session_id -ne $sessionId)){throw '[mir441-resource-linux-launch-receipt]'}
      }else{
        # A session cannot be reallocated while it still has a member. This
        # preserves owned orphans if the session leader exits before polling.
        $null=Invoke-MIR441LinuxResourceObservation -Operation process-tree -ProcessId $mirLinuxRootPid -RootStartTicks $startTicks -SessionId $sessionId
      }
      return [pscustomobject][ordered]@{pid=$mirLinuxRootPid;start_ticks=$startTicks;session_id=$sessionId;kind='MIR441LinuxNativeLaunchV1'}
    }
    if([DateTimeOffset]::UtcNow-ge$deadline){throw '[mir441-resource-linux-launch-receipt]'}
    Start-Sleep -Milliseconds 10
  }
}

function Write-MIR441LinuxLaunchAck {
  param([Parameter(Mandatory)][IO.TextWriter]$Writer,[Parameter(Mandatory)]$RootIdentity)
  $ack=[ordered]@{kind='MIR441LinuxNativeAckV1';pid=[int64]$RootIdentity.pid;start_ticks=[int64]$RootIdentity.start_ticks;session_id=[int64]$RootIdentity.session_id}
  try{$Writer.WriteLine(($ack|ConvertTo-Json -Compress));$Writer.Flush()}catch{throw '[mir441-resource-linux-launch-ack]'}
}

function Read-MIR441LinuxMeasuredChildReceipt {
  param([Parameter(Mandatory)][string]$Path,[Parameter(Mandatory)]$RootIdentity,$ChildIdentity=$null,[int]$ExitCode=0)
  try{
    $item=Get-Item -LiteralPath $Path -Force -ErrorAction Stop
    if($item-isnot[IO.FileInfo]-or($item.Attributes-band[IO.FileAttributes]::ReparsePoint)-or$item.Length-le0-or$item.Length-gt1024){throw 'leaf'}
    $raw=[IO.File]::ReadAllBytes($item.FullName)
    if($raw.Length-le0-or$raw.Length-gt1024){throw 'length'}
    $value=[Text.UTF8Encoding]::new($false,$true).GetString($raw)|ConvertFrom-Json -Depth 4
    $fields=@('root_pid','root_start_ticks','session_id','child_pid','child_start_ticks')
    $kind='MIR441LinuxMeasuredChildV1'
    if($null-ne$ChildIdentity){$fields+=@('exit_status','termination_signal','maximum_rss_bytes');$kind='MIR441LinuxMeasuredChildExitV1'}
    if((@($value.PSObject.Properties.Name|Sort-Object)-join',')-cne(@($fields+@('kind')|Sort-Object)-join',')-or$value.kind-cne$kind){throw 'shape'}
    foreach($name in $fields){if($value.$name-isnot[Int64]){throw 'integer'}}
    if($value.root_pid-ne$RootIdentity.pid-or$value.root_start_ticks-ne$RootIdentity.start_ticks-or$value.session_id-ne$RootIdentity.session_id-or
      $value.child_pid-le0-or$value.child_pid-gt[Int32]::MaxValue-or$value.child_pid-eq$RootIdentity.pid-or$value.child_start_ticks-lt$RootIdentity.start_ticks){throw 'identity'}
    if($null-ne$ChildIdentity){
      if($value.child_pid-ne$ChildIdentity.child_pid-or$value.child_start_ticks-ne$ChildIdentity.child_start_ticks-or
        $value.exit_status-ne$ExitCode-or$value.exit_status-lt0-or$value.exit_status-gt255-or$value.termination_signal-lt0-or$value.termination_signal-gt64-or
        ($value.termination_signal-gt0-and$value.exit_status-ne(128+$value.termination_signal))-or$value.maximum_rss_bytes-le0){throw 'exit'}
    }
    return [pscustomobject][ordered]@{record=$value;sha256=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($raw));raw_base64=[Convert]::ToBase64String($raw)}
  }catch{throw '[mir441-resource-linux-measured-child-receipt]'}
}

function Resolve-MIR441LinuxExecutableTarget {
  param([Parameter(Mandatory)][string]$Path)
  $item=Get-Item -LiteralPath $Path -Force -ErrorAction Stop
  if($item-isnot[IO.FileInfo]){throw '[mir441-resource-linux-measured-child-executable]'}
  $target=[IO.File]::ResolveLinkTarget($item.FullName,$true)
  if($null-ne$target){return $target.FullName}
  return $item.FullName
}

function Stop-MIR441LinuxPreAckLauncher {
  param([Diagnostics.Process]$Process,$Identity=$null)
  if($null-eq$Process-or$Process.HasExited){return}
  if($null-ne$Identity){
    $current=Invoke-MIR441LinuxResourceObservation -Operation process-identity -ProcessId $Process.Id
    if(($null-ne$current.PSObject.Properties['exited'])-and[bool]$current.exited){return}
    if(([int]$current.pid-ne[int]$Identity.pid)-or([int64]$current.start_ticks-ne[int64]$Identity.start_ticks)){throw '[mir441-owned-root-identity]'}
  }
  # Target exec is ACK-gated. Before an ACK this Process is the launcher only.
  $Process.Kill($true);[void]$Process.WaitForExit(3000)
}

function Resolve-MIR441RecoveryScratchPath {
  param([Parameter(Mandatory)][string]$Path)
  $repo=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../..'))
  $comparison=if($IsWindows){[StringComparison]::OrdinalIgnoreCase}else{[StringComparison]::Ordinal}
  $full=[IO.Path]::GetFullPath($Path);$admitted=$false
  foreach($relative in @('build/tmp','build/p')) {
    $root=[IO.Path]::GetFullPath((Join-Path $repo $relative)).TrimEnd('\','/')
    if($full.Equals($root,$comparison)-or$full.StartsWith($root+[IO.Path]::DirectorySeparatorChar,$comparison)){$admitted=$true}
  }
  if(-not$admitted){throw "[mir441-resource-output-root] $full"}
  $current=$full
  while($current){
    if(Test-Path -LiteralPath $current){if((Get-Item -LiteralPath $current -Force).Attributes-band[IO.FileAttributes]::ReparsePoint){throw '[mir441-resource-output-reparse]'}}
    $parent=[IO.Directory]::GetParent($current)
    $current=if($null-ne$parent){$parent.FullName}else{$null}
  }
  return $full
}

function Resolve-MIR441ExistingDirectoryAncestor {
  param([Parameter(Mandatory)][string]$Path)
  $candidate=[IO.Path]::GetFullPath($Path)
  while(-not(Test-Path -LiteralPath $candidate -PathType Container)){
    $parent=Split-Path -Parent $candidate
    if([string]::IsNullOrWhiteSpace($parent)-or$parent-ceq$candidate){throw '[mir441-resource-linux-work-filesystem]'}
    $candidate=$parent
  }
  try{$item=Get-Item -LiteralPath $candidate -Force -ErrorAction Stop}catch{throw '[mir441-resource-linux-work-filesystem]'}
  if(-not($item-is[IO.DirectoryInfo])){throw '[mir441-resource-linux-work-filesystem]'}
  return $item.FullName
}

function Get-MIR441LinuxVolumeDevice {
  param([Parameter(Mandatory)]$Volume)
  # Linux snapshots intentionally use [ordered]@{} rows. Those are
  # OrderedDictionary instances: member access adapts keys, but PSObject
  # properties do not enumerate those keys. Read IDictionary rows directly;
  # retain the PSCustomObject path for controlled callers and tests.
  if($Volume-is[Collections.IDictionary]){
    if(-not$Volume.Contains('device')-or-not$Volume.Contains('mount_id')){throw '[mir441-resource-linux-mount-device]'}
    $deviceValue=$Volume['device'];$mountValue=$Volume['mount_id']
  }else{
    $deviceProperty=$Volume.PSObject.Properties['device'];$mountProperty=$Volume.PSObject.Properties['mount_id']
    if($null-eq$deviceProperty-or$null-eq$mountProperty){throw '[mir441-resource-linux-mount-device]'}
    $deviceValue=$deviceProperty.Value;$mountValue=$mountProperty.Value
  }
  if($deviceValue-isnot[string]-or[string]::IsNullOrWhiteSpace([string]$deviceValue)-or($mountValue-isnot[int]-and$mountValue-isnot[long])-or[int64]$mountValue-le0){
    throw '[mir441-resource-linux-mount-device]'
  }
  $match=[regex]::Match([string]$deviceValue,'^(?<major>[0-9]+):(?<minor>[0-9]+)$')
  if(-not$match.Success){throw '[mir441-resource-linux-mount-device]'}
  [uint64]$major=0;[uint64]$minor=0
  if(-not[uint64]::TryParse($match.Groups['major'].Value,[ref]$major)-or-not[uint64]::TryParse($match.Groups['minor'].Value,[ref]$minor)){
    throw '[mir441-resource-linux-mount-device]'
  }
  return "$major`:$minor"
}

function Get-MIR441ResourceSnapshot {
  param([Parameter(Mandatory)][string]$WorkRoot)
  if($IsLinux){
    $linux=Invoke-MIR441LinuxResourceObservation -Operation snapshot
    $memory=[pscustomobject][ordered]@{total_bytes=[int64]$linux.memory.total_bytes;free_bytes=[int64]$linux.memory.available_bytes;cgroup_v2=$linux.cgroup_v2}
    $fullWorkRoot=[IO.Path]::GetFullPath($WorkRoot)
    $workMount=Invoke-MIR441LinuxResourceObservation -Operation mount-identity -Path $fullWorkRoot
    $systemMount=Invoke-MIR441LinuxResourceObservation -Operation mount-identity -Path '/'
    $workDrive=[IO.DriveInfo]::new((Resolve-MIR441ExistingDirectoryAncestor -Path $fullWorkRoot));$systemDrive=[IO.DriveInfo]::new('/')
    if(-not$workDrive.IsReady-or-not$systemDrive.IsReady-or[string]$workMount.filesystem_type-cne'ext4'){throw '[mir441-resource-linux-work-filesystem]'}
    return [pscustomobject][ordered]@{
      observed_at=[DateTimeOffset]::UtcNow.ToString('o');work_root=$fullWorkRoot;platform=[ordered]@{os='linux';memory_policy='MemAvailable is physical-RAM headroom; Committed_AS and CommitLimit are not admission fields';commit_policy='inapplicable'}
      memory=$memory
      work_volume=[ordered]@{name=[string]$workMount.mount_point;mount_id=[int64]$workMount.mount_id;device=[string]$workMount.device;free_bytes=[int64]$workDrive.AvailableFreeSpace;total_bytes=[int64]$workDrive.TotalSize;filesystem_type=[string]$workMount.filesystem_type}
      system_volume=[ordered]@{name=$systemDrive.Name;mount_id=[int64]$systemMount.mount_id;device=[string]$systemMount.device;free_bytes=[int64]$systemDrive.AvailableFreeSpace;total_bytes=[int64]$systemDrive.TotalSize;filesystem_type=$systemDrive.DriveFormat}
    }
  }
  $memory=Get-MIR441PhysicalMemorySnapshot
  $workDrive=[IO.DriveInfo]::new([IO.Path]::GetPathRoot([IO.Path]::GetFullPath($WorkRoot)))
  $systemDrive=[IO.DriveInfo]::new([IO.Path]::GetPathRoot([Environment]::SystemDirectory))
  return [pscustomobject][ordered]@{observed_at=[DateTimeOffset]::UtcNow.ToString('o');memory=$memory;work_volume=[ordered]@{name=$workDrive.Name;free_bytes=[int64]$workDrive.AvailableFreeSpace;total_bytes=[int64]$workDrive.TotalSize};system_volume=[ordered]@{name=$systemDrive.Name;free_bytes=[int64]$systemDrive.AvailableFreeSpace;total_bytes=[int64]$systemDrive.TotalSize}}
}

function Get-MIR441ResourceLimits {
  param([Parameter(Mandatory)]$Policy,[Parameter(Mandatory)]$Snapshot)
  # Physical headroom retains the authored caller policy.  CommitLimit includes
  # pagefile capacity, so its reserve instead tracks installed physical memory:
  # a pagefile resize must not change the retained execution margin.
  $value={param($name) $property=$Policy.PSObject.Properties[$name];if($null-ne$property){[double]$property.Value*1GB}else{[double]0}}
  if(-not$IsLinux){
    return [pscustomobject]@{
      physical_bytes=[int64][Math]::Max([Math]::Max(2GB,[double]$Snapshot.memory.total_bytes*.2),[Math]::Max((&$value 'minimum_free_ram_gib'),(&$value 'hard_stop_free_ram_gib')))
      commit_bytes=[int64][Math]::Max(2GB,[double]$Snapshot.memory.total_bytes*.2)
      system_bytes=[int64][Math]::Max(20GB,[Math]::Max((&$value 'system_drive_hard_stop_free_gib'),(&$value 'system_drive_target_free_gib')))
      work_bytes=[int64][Math]::Max(20GB,(&$value 'work_volume_reserve_gib'))
    }
  }
  return [pscustomobject][ordered]@{
    physical_bytes=[int64][Math]::Max([Math]::Max(2GB,[double]$Snapshot.memory.total_bytes*.2),[Math]::Max((&$value 'minimum_free_ram_gib'),(&$value 'hard_stop_free_ram_gib')))
    system_bytes=[int64][Math]::Max(20GB,[Math]::Max((&$value 'system_drive_hard_stop_free_gib'),(&$value 'system_drive_target_free_gib')))
    work_bytes=[int64][Math]::Max(20GB,(&$value 'work_volume_reserve_gib'))
    commit_bytes=$null
    commit_policy='inapplicable-linux-not-committed-as-or-swap'
  }
}

function Assert-MIR441ResourceAdmission {
  param([Parameter(Mandatory)]$Policy,[Parameter(Mandatory)][string]$WorkRoot,[int64]$EstimatedPeakBytes=0,[int64]$ExpectedPeakMemoryBytes=0)
  $null=Resolve-MIR441RecoveryScratchPath -Path $WorkRoot
  if($EstimatedPeakBytes-lt0-or$EstimatedPeakBytes-gt8GB-or$ExpectedPeakMemoryBytes-lt0){throw '[mir441-resource-staging-budget]'}
  $snapshot=Get-MIR441ResourceSnapshot -WorkRoot $WorkRoot;$limits=Get-MIR441ResourceLimits -Policy $Policy -Snapshot $snapshot
  $storageProperty=$Policy.PSObject.Properties['linux_write_storage']
  if($null -ne $storageProperty){
    if(-not $IsLinux){throw '[mir-linux-storage-linux-required]'}
    $control=@($storageProperty.Value.roots | Where-Object role -CEQ 'control')[0]
    if([IO.Path]::GetFullPath($WorkRoot) -cne $control.path){throw '[mir-linux-storage-control-root]'}
    $storageObservation=Get-MIRLinuxWriteStorageObservation -Storage $storageProperty.Value
    $snapshot | Add-Member -NotePropertyName write_storage -NotePropertyValue $storageObservation
    $limits.system_bytes=$null;$limits.work_bytes=$null
  }
  $failure=''
  $useHostMemory=Test-MIR441UseLinuxHostMemory
  if($useHostMemory){$snapshot.platform.memory_policy='Linux manages memory; the runner records physical and cgroup usage without applying a projected memory reserve'}
  if(-not $useHostMemory -and [int64]$snapshot.memory.free_bytes-lt$limits.physical_bytes+$ExpectedPeakMemoryBytes){$failure='[mir441-resource-admission-memory]'}
  elseif($IsLinux -and -not $useHostMemory -and $null-ne$snapshot.memory.cgroup_v2.effective_headroom_bytes-and[int64]$snapshot.memory.cgroup_v2.effective_headroom_bytes-lt$limits.physical_bytes+$ExpectedPeakMemoryBytes){$failure='[mir441-resource-admission-cgroup]'}
  elseif(-not$IsLinux-and[int64]$snapshot.memory.commit_limit_bytes-[int64]$snapshot.memory.committed_bytes-lt$limits.commit_bytes+$ExpectedPeakMemoryBytes){$failure='[mir441-resource-admission-commit]'}
  elseif($null -eq $storageProperty){
    [int64]$systemOutputAllowance=2*$EstimatedPeakBytes
    if($IsLinux){
      $systemDevice=Get-MIR441LinuxVolumeDevice -Volume $snapshot.system_volume
      $workDevice=Get-MIR441LinuxVolumeDevice -Volume $snapshot.work_volume
      if($systemDevice-cne$workDevice){$systemOutputAllowance=0L}
    }
    if([int64]$snapshot.system_volume.free_bytes-lt$limits.system_bytes+$systemOutputAllowance){$failure='[mir441-resource-admission-system-disk]'}
    elseif([int64]$snapshot.work_volume.free_bytes-lt$limits.work_bytes+2*$EstimatedPeakBytes){$failure='[mir441-resource-admission-work-disk]'}
  }
  if($failure){
    # Retain the actual throwing snapshot; a later sample cannot explain a
    # prelaunch refusal or live interruption. Admission thresholds are exact.
    $exception=[InvalidOperationException]::new($failure)
    $exception.Data['mir441_resource_admission']=[ordered]@{
      snapshot=$snapshot;limits=$limits;estimated_peak_bytes=$EstimatedPeakBytes;
      expected_peak_memory_bytes=$ExpectedPeakMemoryBytes
    }
    throw $exception
  }
  return $snapshot
}

# This is deliberately a pre-start helper.  It uses the governor's existing
# admission decision and thresholds, but gives a transient physical-memory or
# commit refusal a bounded opportunity to recover before an owned process has
# been created.  A state object may be supplied to span the ordinary first
# check and the under-lock recheck with one deadline.
function New-MIR441PreStartAdmissionWait {
  param(
    [ValidateRange(0,300)][int]$AdmissionWaitSeconds=0,
    [Parameter(Mandatory)][string]$Phase
  )
  $started=[DateTimeOffset]::UtcNow
  [pscustomobject][ordered]@{
    phase=$Phase;admission_wait_seconds=$AdmissionWaitSeconds;status='not-requested';
    attempt_count=0;refusal_count=0;elapsed_seconds=0.0;first_refusal=$null;
    last_refusal=$null;last_error=$null;started_at=$started.ToString('o');
    deadline_at=$started.AddSeconds($AdmissionWaitSeconds).ToString('o');admission=$null
  }
}

function Wait-MIR441PreStartResourceAdmission {
  param(
    [Parameter(Mandatory)]$Policy,
    [Parameter(Mandatory)][string]$WorkRoot,
    [Parameter(Mandatory)][int64]$EstimatedPeakBytes,
    [Parameter(Mandatory)][int64]$ExpectedPeakMemoryBytes,
    [Parameter(Mandatory)]$State
  )
  if([int]$State.admission_wait_seconds -eq 0){return $State}
  $started=[DateTimeOffset]::Parse([string]$State.started_at)
  $deadline=[DateTimeOffset]::Parse([string]$State.deadline_at)
  while($true){
    if([DateTimeOffset]::UtcNow -ge $deadline){
      $State.status='capacity-timeout'
      $State.elapsed_seconds=[Math]::Round(([DateTimeOffset]::UtcNow-$started).TotalSeconds,3)
      $timeout=[InvalidOperationException]::new($(if([int]$State.refusal_count -gt 0){[string]$State.last_error}else{'[mir441-resource-admission-wait-timeout]'}))
      $timeout.Data['mir_direct_startup_admission_wait']=$State
      $timeout.Data['mir441_prestart_admission_wait']=$State
      throw $timeout
    }
    $State.attempt_count=[int]$State.attempt_count+1
    try {
      $admission=Assert-MIR441ResourceAdmission -Policy $Policy -WorkRoot $WorkRoot -EstimatedPeakBytes $EstimatedPeakBytes -ExpectedPeakMemoryBytes $ExpectedPeakMemoryBytes
      $State.status=if([int]$State.refusal_count -gt 0){'admitted-after-wait'}else{'admitted-without-wait'}
      $State.elapsed_seconds=[Math]::Round(([DateTimeOffset]::UtcNow-$started).TotalSeconds,3)
      $State.admission=$admission
      return $State
    } catch {
      $message=$_.Exception.Message
      if($message -cnotin @('[mir441-resource-admission-memory]','[mir441-resource-admission-commit]')){throw}
      $snapshot=Get-MIR441ResourceSnapshot -WorkRoot $WorkRoot
      $refusal=[ordered]@{observed_at=[DateTimeOffset]::UtcNow.ToString('o');error=$message;snapshot=$snapshot}
      if($null -eq $State.first_refusal){$State.first_refusal=$refusal}
      $State.last_refusal=$refusal;$State.last_error=$message
      $State.refusal_count=[int]$State.refusal_count+1
      $State.elapsed_seconds=[Math]::Round(([DateTimeOffset]::UtcNow-$started).TotalSeconds,3)
      if([DateTimeOffset]::UtcNow -ge $deadline){
        $State.status='capacity-timeout'
        $_.Exception.Data['mir_direct_startup_admission_wait']=$State
        $_.Exception.Data['mir441_prestart_admission_wait']=$State
        throw
      }
      $remaining=[Math]::Max(0.0,($deadline-[DateTimeOffset]::UtcNow).TotalSeconds)
      # Leave a small bounded scheduling margin for the last exact governor
      # check.  The deadline itself still rejects a late launch.
      $sleepMilliseconds=[Math]::Max(1,[Math]::Min(500,[int][Math]::Floor($remaining*1000)-25))
      Start-Sleep -Milliseconds $sleepMilliseconds
    }
  }
}

function Assert-MIR441PreStartAdmissionWaitState {
  param([Parameter(Mandatory)]$State)
  try {
    $seconds=[int]$State.admission_wait_seconds
    $phase=[string]$State.phase
    $started=[DateTimeOffset]::Parse([string]$State.started_at)
    $deadline=[DateTimeOffset]::Parse([string]$State.deadline_at)
  } catch { throw '[mir441-resource-prestart-wait-state]' }
  if($seconds -lt 1 -or $seconds -gt 300 -or [string]::IsNullOrWhiteSpace($phase) -or $deadline -ne $started.AddSeconds($seconds)){
    throw '[mir441-resource-prestart-wait-state]'
  }
}

function Test-MIR441RetiredDirectory {
  param([Parameter(Mandatory)][IO.DirectoryInfo]$Directory)
  return -not([IO.Directory]::Exists($Directory.FullName)-or[IO.File]::Exists($Directory.FullName))
}

function Get-MIR441TreeUsage {
  param([Parameter(Mandatory)][string]$Path)
  [int64]$bytes=0;[int64]$files=0;$complete=$true;$reparsePoints=0;$watch=[Diagnostics.Stopwatch]::StartNew()
  if(Test-Path -LiteralPath $Path -PathType Container){
    $pending=[Collections.Generic.Stack[IO.DirectoryInfo]]::new();$pending.Push([IO.DirectoryInfo]::new([IO.Path]::GetFullPath($Path)))
    while($pending.Count){
      $directory=$pending.Pop()
      try {
        foreach($item in $directory.EnumerateFileSystemInfos()){
          if($item.Attributes-band[IO.FileAttributes]::ReparsePoint){$complete=$false;$reparsePoints++;continue}
          if($item-is[IO.DirectoryInfo]){$pending.Push($item)}else{$bytes+=$item.Length;$files++}
          if($files-ge10000-or$watch.Elapsed.TotalSeconds-ge2){return [pscustomobject][ordered]@{files=$files;bytes=$bytes;complete=$false;stopped_by=$(if($files-ge10000){'file-limit'}else{'time-limit'});elapsed_ms=$watch.Elapsed.TotalMilliseconds;reparse_points=$reparsePoints}}
        }
      } catch [IO.DirectoryNotFoundException] {
        # A constructor can retire a queued directory while this live scan is
        # running. Ignore only actual disappearance; replacements and all
        # other I/O failures still stop the governed process.
        if(-not(Test-MIR441RetiredDirectory -Directory $directory)){throw}
      }
    }
  }
  return [pscustomobject][ordered]@{files=$files;bytes=$bytes;complete=$complete;stopped_by=$(if($complete){$null}else{'reparse-point'});elapsed_ms=$watch.Elapsed.TotalMilliseconds;reparse_points=$reparsePoints}
}

function Get-MIR441OwnedProcessTree {
  param([Parameter(Mandatory)][Diagnostics.Process]$Process,[Parameter(Mandatory)][datetime]$StartedUtc,$RootIdentity=$null)
  if($IsLinux){
    if($null-eq$RootIdentity){$RootIdentity=Get-MIR441LinuxProcessIdentity -ProcessId $Process.Id}
    $sessionId=if($null-ne$RootIdentity.PSObject.Properties['session_id']){[int64]$RootIdentity.session_id}else{0L}
    $tree=Invoke-MIR441LinuxResourceObservation -Operation process-tree -ProcessId $Process.Id -RootStartTicks ([int64]$RootIdentity.start_ticks) -SessionId $sessionId
    $children=@($tree.children|ForEach-Object {[pscustomobject]@{id=[int]$_.id;start_ticks=[int64]$_.start_ticks;session_id=[int64]$_.session_id}})
    return [pscustomobject][ordered]@{
      working_set_bytes=[int64]$tree.working_set_bytes;private_bytes=[int64]$tree.private_bytes;children=$children
      root_exited=[bool]$tree.root_exited;root_identity=$tree.root_identity
      private_measure=[string]$tree.private_measure;private_resident_bytes=[int64]$tree.private_resident_bytes;private_swap_bytes=[int64]$tree.private_swap_bytes
      released_address_space_members=@($tree.released_address_space_members)
    }
  }
  # Query only direct children of processes we have already established as
  # owned.  A full Win32_Process snapshot retained every machine process on
  # each watchdog sample even when the governed process had no children.
  $ids=[Collections.Generic.HashSet[int]]::new();$owned=[Collections.Generic.List[int]]::new();$pending=[Collections.Generic.Queue[int]]::new();$createdUtcById=[Collections.Generic.Dictionary[int,datetime]]::new()
  $rootId=[int]$Process.Id;[void]$ids.Add($rootId);$owned.Add($rootId);$pending.Enqueue($rootId)
  while($pending.Count){
    $parentId=$pending.Dequeue()
    foreach($row in @(Get-CimInstance -ClassName Win32_Process -Filter ("ParentProcessId=$parentId") -ErrorAction Stop)){
      $childId=[int]$row.ProcessId
      $createdUtc=$null
      if($row.CreationDate){$createdUtc=$row.CreationDate.ToUniversalTime()}
      if($null-ne$createdUtc-and$createdUtc-ge$StartedUtc-and$ids.Add($childId)){
        [void]$createdUtcById.Add($childId,$createdUtc);$owned.Add($childId);$pending.Enqueue($childId)
      }
    }
  }
  [int64]$working=0;[int64]$private=0;$children=@()
  foreach($id in $owned){
    $p=$null
    try{
      $p=Get-Process -Id $id -ErrorAction Stop
      if($id-ne$rootId){
        if($p.HasExited){continue}
        $childStarted=$p.StartTime
        if($null-eq$childStarted){
          if($p.HasExited){continue}
          throw '[mir441-owned-child-identity]'
        }
        $childStartedUtc=$childStarted.ToUniversalTime();$capturedStartedUtc=$createdUtcById[$id]
        # Win32_Process CreationDate is microsecond precision.  Bind only at
        # that common precision, while retaining the complete process value.
        [int64]$childTicks=$childStartedUtc.Ticks;[int64]$capturedTicks=$capturedStartedUtc.Ticks
        if(($childTicks-($childTicks%10))-ne($capturedTicks-($capturedTicks%10))){throw '[mir441-owned-child-identity]'}
      }
      $working+=$p.WorkingSet64;$private+=$p.PrivateMemorySize64
      if($id-ne$rootId){$children+=[pscustomobject]@{id=$p.Id;started_utc=$childStartedUtc}}
    }catch [Microsoft.PowerShell.Commands.ProcessCommandException]{}catch [InvalidOperationException]{
      if($null-ne$p-and$p.HasExited){continue}
      throw
    }finally{if($null-ne$p){$p.Dispose()}}
  }
  return [pscustomobject]@{working_set_bytes=$working;private_bytes=$private;children=$children}
}

function Stop-MIR441OwnedProcess {
  param([Diagnostics.Process]$Process,[object[]]$Children=@(),$RootIdentity=$null)
  if($IsLinux){
    foreach($child in $Children){
      $p=$null
      try{
        $identity=Invoke-MIR441LinuxResourceObservation -Operation process-identity -ProcessId ([int]$child.id)
        if(($null -ne $identity.PSObject.Properties['exited']) -and [bool]$identity.exited){continue}
        if([int64]$identity.start_ticks -ne [int64]$child.start_ticks){throw '[mir441-owned-child-identity]'}
        if(($null -ne $RootIdentity) -and ($null -ne $RootIdentity.PSObject.Properties['session_id']) -and ([int64]$identity.session_id -ne [int64]$RootIdentity.session_id)){throw '[mir441-owned-session-identity]'}
        $p=Get-Process -Id ([int]$child.id) -ErrorAction Stop
        if(-not$p.HasExited){$p.Kill($true);[void]$p.WaitForExit(3000)}
      }catch [Microsoft.PowerShell.Commands.ProcessCommandException]{}catch [InvalidOperationException]{
        if($null-ne$p-and$p.HasExited){continue}
        throw
      }finally{if($null-ne$p){$p.Dispose()}}
    }
    if($null-ne$Process-and-not$Process.HasExited){
      if($null-eq$RootIdentity){throw '[mir441-owned-root-identity]'}
      $current=Get-MIR441LinuxProcessIdentity -ProcessId $Process.Id
      if(([int]$current.pid -ne [int]$RootIdentity.pid) -or ([int64]$current.start_ticks -ne [int64]$RootIdentity.start_ticks)){throw '[mir441-owned-root-identity]'}
      $Process.Kill($true);[void]$Process.WaitForExit(3000)
    }
    return
  }
  if($null-ne$Process-and-not$Process.HasExited){[void]$Process.CloseMainWindow();if(-not$Process.WaitForExit(200)){$Process.Kill($true);[void]$Process.WaitForExit(3000)}}
  foreach($child in $Children){
    $p=$null
    try{
      $p=Get-Process -Id $child.id -ErrorAction Stop
      if($p.HasExited){continue}
      $childStarted=$p.StartTime
      if($null-eq$childStarted){
        if($p.HasExited){continue}
        throw '[mir441-owned-child-identity]'
      }
      if($childStarted.ToUniversalTime()-eq$child.started_utc){$p.Kill($true);[void]$p.WaitForExit(3000)}
    }catch [Microsoft.PowerShell.Commands.ProcessCommandException]{}catch [InvalidOperationException]{
      if($null-ne$p-and$p.HasExited){continue}
      throw
    }finally{if($null-ne$p){$p.Dispose()}}
  }
}

function New-MIR441LinuxExecutionAccountLock {
  if(-not$IsLinux){return $null}
  $mirLinuxUserProfile=[Environment]::GetFolderPath([Environment+SpecialFolder]::UserProfile)
  if([string]::IsNullOrWhiteSpace($mirLinuxUserProfile)){throw '[mir441-resource-linux-account-lock-home]'}
  $directory=$mirLinuxUserProfile
  foreach($part in @('.local','state','mir')){
    $directory=Join-Path $directory $part
    if(-not(Test-Path -LiteralPath $directory)){
      try{New-Item -ItemType Directory -Path $directory -ErrorAction Stop|Out-Null}catch{throw '[mir441-resource-linux-account-lock-directory]'}
    }
    try{$item=Get-Item -LiteralPath $directory -Force -ErrorAction Stop}catch{throw '[mir441-resource-linux-account-lock-directory]'}
    if(-not($item -is [IO.DirectoryInfo])-or($item.Attributes-band[IO.FileAttributes]::ReparsePoint)){throw '[mir441-resource-linux-account-lock-directory]'}
  }
  $path=Join-Path $directory 'native-heavy.lock'
  if(Test-Path -LiteralPath $path){
    try{$item=Get-Item -LiteralPath $path -Force -ErrorAction Stop}catch{throw '[mir441-resource-linux-account-lock-path]'}
    if(-not($item -is [IO.FileInfo])-or($item.Attributes-band[IO.FileAttributes]::ReparsePoint)){throw '[mir441-resource-linux-account-lock-path]'}
  }
  try{$stream=[IO.File]::Open($path,[IO.FileMode]::OpenOrCreate,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)}catch{throw '[mir441-resource-linux-account-heavy-job-active]'}
  return [pscustomobject][ordered]@{stream=$stream;path=$path;scope='linux-execution-account'}
}

function Get-MIR441LinuxCgroupEventDelta {
  param([Parameter(Mandatory)]$Baseline,[Parameter(Mandatory)]$Current)
  $before=@($Baseline.ancestors);$after=@($Current.ancestors)
  if($before.Count -ne $after.Count){throw '[mir441-resource-linux-cgroup-identity]'}
  $rows=@();$leafAdverse=$false
  for($index=0;$index -lt $before.Count;$index++){
    $left=$before[$index];$right=$after[$index]
    if([string]$left.relative_path -cne [string]$right.relative_path){throw '[mir441-resource-linux-cgroup-identity]'}
    if([string]$left.control_applicability -cne [string]$right.control_applicability){throw '[mir441-resource-linux-cgroup-identity]'}
    if([string]$left.control_applicability -ceq 'root-control-not-applicable'){
      $rows+=[pscustomobject][ordered]@{path=[string]$left.relative_path;scope='shared-ancestor-not-attributed';control_applicability='root-control-not-applicable';events=$null;events_local=$null;pressure=$right.pressure}
      continue
    }
    $events=[ordered]@{};$local=[ordered]@{}
    foreach($field in @('events','events_local')){
      $leftFields=$left.$field;$rightFields=$right.$field
      foreach($name in @($leftFields.PSObject.Properties.Name|Sort-Object)){
        if($null-eq$rightFields.PSObject.Properties[$name]){throw '[mir441-resource-linux-cgroup-identity]'}
        [int64]$delta=[int64]$rightFields.$name - [int64]$leftFields.$name
        if($delta -lt 0){throw '[mir441-resource-linux-cgroup-identity]'}
        if($field-ceq'events'){$events[$name]=$delta}else{$local[$name]=$delta}
      }
    }
    $isLeaf=($index -eq 0)
    if($isLeaf -and (([int64]$local.high -gt 0) -or ([int64]$local.max -gt 0) -or ([int64]$local.oom -gt 0) -or ([int64]$local.oom_kill -gt 0))){$leafAdverse=$true}
    $rows+=[pscustomobject][ordered]@{path=[string]$left.relative_path;scope=$(if($isLeaf){'leaf-local-attributable'}else{'shared-ancestor-not-attributed'});control_applicability='applicable';events=$events;events_local=$local;pressure=$right.pressure}
  }
  return [pscustomobject][ordered]@{leaf_local_adverse=$leafAdverse;ancestors=$rows}
}

function Invoke-MIR441OwnedProcessObservation {
  param(
    [scriptblock]$Callback,
    [Parameter(Mandatory)][Diagnostics.Process]$Process,
    [Parameter(Mandatory)][datetime]$StartedUtc,
    [Parameter(Mandatory)][Diagnostics.Stopwatch]$Timer,
    [switch]$NaturalExit
  )
  if ($null -eq $Callback) { return }
  $event = [pscustomobject][ordered]@{
    process = $Process
    pid = [int]$Process.Id
    started_utc = $StartedUtc.ToString('o')
    elapsed_monotonic_milliseconds = [Math]::Round([double]$Timer.Elapsed.TotalMilliseconds, 3)
    natural_exit = [bool]$NaturalExit
  }
  $output = @(& $Callback $event)
  if ($output.Count -ne 0) { throw '[mir441-resource-observation-callback-output]' }
}

# A direct Factorio server accepts one stdin line as a console command. This is
# deliberately one reviewed /c input, not a general command queue or callback
# surface. The receipt keeps hashes and timing, never command or log text.
function Get-MIR441TextSha256 {
  param([Parameter(Mandatory)][string]$Text)
  $bytes=[Text.UTF8Encoding]::new($false).GetBytes($Text)
  $hash=[Security.Cryptography.SHA256]::HashData($bytes)
  return ([Convert]::ToHexString($hash)).ToLowerInvariant()
}

function Get-MIR441FactorioConsoleStartupField {
  param([Parameter(Mandatory)]$Definition,[Parameter(Mandatory)][string]$Name,[switch]$Optional)
  if($Definition-is[Collections.IDictionary]) {
    if(-not$Definition.Contains($Name)) {if($Optional){return $null};throw '[mir441-factorio-console-startup-field]'}
    return $Definition[$Name]
  }
  $property=$Definition.PSObject.Properties[$Name]
  if($null-eq$property) {if($Optional){return $null};throw '[mir441-factorio-console-startup-field]'}
  return $property.Value
}

function New-MIR441FactorioConsoleStartup {
  param([Parameter(Mandatory)]$Definition)
  $names=if($Definition-is[Collections.IDictionary]){@($Definition.Keys|ForEach-Object {[string]$_})}else{@($Definition.PSObject.Properties.Name)}
  if(@($names|Where-Object {$_-notin @('command','ready_marker','confirmation_marker')}).Count-ne0) {throw '[mir441-factorio-console-startup-field]'}
  $command=Get-MIR441FactorioConsoleStartupField -Definition $Definition -Name command
  $ready=Get-MIR441FactorioConsoleStartupField -Definition $Definition -Name ready_marker
  $confirmation=Get-MIR441FactorioConsoleStartupField -Definition $Definition -Name confirmation_marker -Optional
  if($command-isnot[string]-or$ready-isnot[string]-or($null-ne$confirmation-and$confirmation-isnot[string])) {throw '[mir441-factorio-console-startup-field]'}
  if($null-eq$confirmation){$confirmation=''}
  foreach($value in @($command,$ready,$confirmation)) {
    if($value.IndexOf([char]0)-ge0-or$value.IndexOf("`r")-ge0-or$value.IndexOf("`n")-ge0) {throw '[mir441-factorio-console-startup-newline]'}
  }
  # Console log witnesses are fixed Factorio ASCII literals. Keeping marker
  # matching ASCII avoids silently changing a split UTF-8 log sequence while
  # the command itself remains valid bounded UTF-8.
  if(@($ready.ToCharArray()+$confirmation.ToCharArray()|Where-Object {[int][char]$_-gt127}).Count-ne0){throw '[mir441-factorio-console-startup-marker]'}
  $utf8=[Text.UTF8Encoding]::new($false,$true)
  try {$commandBytes=$utf8.GetByteCount($command);$readyBytes=$utf8.GetByteCount($ready);$confirmationBytes=$utf8.GetByteCount($confirmation)}catch{throw '[mir441-factorio-console-startup-utf8]'}
  # Match the existing direct-Factorio argument payload ceiling. This remains
  # one reviewed console line, not a transport for a command sequence.
  if($commandBytes-lt4-or$commandBytes-gt16384-or-not$command.StartsWith('/c ',[StringComparison]::Ordinal)-or[string]::IsNullOrWhiteSpace($command.Substring(3))) {throw '[mir441-factorio-console-startup-command]'}
  if($readyBytes-lt1-or$readyBytes-gt512-or($confirmationBytes-ne0-and($confirmationBytes-lt1-or$confirmationBytes-gt512))){throw '[mir441-factorio-console-startup-marker]'}
  if($confirmationBytes-ne0-and$ready-ceq$confirmation){throw '[mir441-factorio-console-startup-marker]'}
  return [pscustomobject][ordered]@{
    command=$command;ready_marker=$ready;confirmation_marker=$confirmation
    receipt=[ordered]@{
      schema=1;kind='MIR441FactorioConsoleStartupReceiptV1'
      command_sha256=Get-MIR441TextSha256 $command;command_bytes=$commandBytes
      ready_marker_sha256=Get-MIR441TextSha256 $ready;confirmation_marker_sha256=$(if($confirmationBytes-eq0){$null}else{Get-MIR441TextSha256 $confirmation})
      ready_marker_observed=$false;ready_elapsed_monotonic_milliseconds=$null
      confirmation_marker_observed=$false;confirmation_elapsed_monotonic_milliseconds=$null
      send_count=0;sends=[Collections.Generic.List[object]]::new()
      send_attempt_count=0;send_attempts=[Collections.Generic.List[object]]::new();delivery_unknown=$false
    }
    streams=[Collections.Generic.List[object]]::new();ready_marker_seen=$false;confirmation_marker_seen=$false
  }
}

function Get-MIR441FactorioConsoleExceptionChain {
  param([Parameter(Mandatory)][Exception]$Exception,[ValidateRange(1,8)][int]$MaximumDepth=4)
  # Exception messages can include caller-controlled command or credential
  # text. Retain only the bounded exception type/HResult chain in the receipt.
  $chain=[Collections.Generic.List[object]]::new();$current=$Exception;$depth=0
  while($null-ne$current-and$depth-lt$MaximumDepth){
    $chain.Add([ordered]@{type=[string]$current.GetType().FullName;hresult=[int64]$current.HResult})
    $current=$current.InnerException;$depth++
  }
  return [ordered]@{members=@($chain.ToArray());truncated=($null-ne$current)}
}

function Add-MIR441FactorioConsoleStartupOutput {
  param([Parameter(Mandatory)]$State,[Parameter(Mandatory)][string]$Kind,[Parameter(Mandatory)][string]$Path)
  $State.streams.Add([pscustomobject]@{kind=$Kind;path=$Path;offset=0L;tail='';confirmation_tail='';confirmation_start_offset=$null})
}

function Update-MIR441FactorioConsoleStartupOutput {
  param([Parameter(Mandatory)]$State,[ValidateRange(1024,1048576)][int]$MaximumBytes=65536)
  $updated=$false;$buffer=[byte[]]::new($MaximumBytes);$encoding=[Text.UTF8Encoding]::new($false)
  foreach($stream in $State.streams){
    if(-not(Test-Path -LiteralPath $stream.path -PathType Leaf)){continue}
    $reader=$null
    try {
      $reader=[IO.File]::Open($stream.path,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::ReadWrite)
      if($reader.Length-lt$stream.offset){throw '[mir441-factorio-console-output-regressed]'}
      $reader.Position=$stream.offset
      $readOffset=[int64]$stream.offset
      $read=$reader.Read($buffer,0,$buffer.Length)
      if($read-le0){continue}
      $stream.offset+=$read
      $text=$encoding.GetString($buffer,0,$read)
      # Search the complete bounded read together with the retained overlap
      # before trimming. A marker at the front of a log burst must not vanish
      # merely because the tail only retains the newest 8192 characters.
      $tail=($stream.tail+$text)
      if(-not$State.ready_marker_seen-and$tail.IndexOf($State.ready_marker,[StringComparison]::Ordinal)-ge0){$State.ready_marker_seen=$true}
      $stream.tail=if($tail.Length-gt8192){$tail.Substring($tail.Length-8192)}else{$tail}
      if($State.receipt.send_count-ge1){
        # The first command commits the per-stream byte boundary captured
        # immediately before its successful write. Bytes before that boundary
        # predate the command even when the bounded reader has not
        # reached it yet, so it cannot request a replay.
        $confirmationStart=[int64]$stream.confirmation_start_offset
        $confirmationOffset=[Math]::Max(0L,$confirmationStart-$readOffset)
        if($confirmationOffset-lt$read){
          $confirmationText=$encoding.GetString($buffer,[int]$confirmationOffset,$read-[int]$confirmationOffset)
          $confirmationTail=($stream.confirmation_tail+$confirmationText)
          if($State.confirmation_marker.Length-gt0-and-not$State.confirmation_marker_seen-and$confirmationTail.IndexOf($State.confirmation_marker,[StringComparison]::Ordinal)-ge0){$State.confirmation_marker_seen=$true}
          $stream.confirmation_tail=if($confirmationTail.Length-gt8192){$confirmationTail.Substring($confirmationTail.Length-8192)}else{$confirmationTail}
        }
      }
      $updated=$true
    } finally {if($null-ne$reader){$reader.Dispose()}}
  }
  return $updated
}

function Send-MIR441FactorioConsoleStartupLine {
  param([Parameter(Mandatory)]$State,[Parameter(Mandatory)][IO.StreamWriter]$Writer,[Parameter(Mandatory)][Diagnostics.Stopwatch]$Timer,[Parameter(Mandatory)][ValidateSet('command','confirmation-replay')][string]$Kind)
  if([bool]$State.receipt.delivery_unknown){throw '[mir441-factorio-console-delivery-unknown]'}
  if(($Kind-ceq'command'-and$State.receipt.send_count-ne0)-or($Kind-ceq'confirmation-replay'-and$State.receipt.send_count-ne1)){throw '[mir441-factorio-console-send-order]'}
  # Capture each stream before WriteLine/Flush. A Factorio response can be
  # appended synchronously by Flush, so a post-flush measurement is too late
  # to distinguish that response from unread pre-command output.
  $preWriteBoundaries=[Collections.Generic.List[object]]::new()
  foreach($stream in $State.streams){
    try {
      $bytes=if(Test-Path -LiteralPath $stream.path -PathType Leaf){[int64](Get-Item -LiteralPath $stream.path).Length}else{0L}
      $preWriteBoundaries.Add([ordered]@{kind=$stream.kind;path=$stream.path;bytes=$bytes})
    } catch {throw '[mir441-factorio-console-baseline]'}
  }
  $priorSend=if($Kind-ceq'confirmation-replay'){$State.receipt.sends[$State.receipt.sends.Count-1]}else{$null}
  if($Kind-ceq'confirmation-replay'){
    # Reject a regressed stream before repeating the one allowed command.
    # This leaves the receipt truthful: no second command was delivered.
    foreach($boundary in $preWriteBoundaries){
      $priorBoundary=@($priorSend.output_boundaries|Where-Object {$_.kind-ceq$boundary.kind-and$_.path-ceq$boundary.path})
      if(-not[bool]$priorSend.output_boundaries_complete-or$priorBoundary.Count-ne1-or[int64]$boundary.bytes-lt[int64]$priorBoundary[0].bytes){throw '[mir441-factorio-console-baseline]'}
    }
  }
  $State.receipt.send_attempt_count++
  $attempt=[ordered]@{order=[int]$State.receipt.send_attempt_count;kind=$Kind;command_sha256=Get-MIR441TextSha256 $State.command;phase='write';delivery='unknown';exception_chain=$null}
  try {$Writer.WriteLine($State.command)}catch{
    $attempt.exception_chain=Get-MIR441FactorioConsoleExceptionChain -Exception $_.Exception
    $State.receipt.send_attempts.Add($attempt);$State.receipt.delivery_unknown=$true
    throw '[mir441-factorio-console-write]'
  }
  $attempt.phase='flush'
  try {$Writer.Flush()}catch{
    $attempt.exception_chain=Get-MIR441FactorioConsoleExceptionChain -Exception $_.Exception
    $State.receipt.send_attempts.Add($attempt);$State.receipt.delivery_unknown=$true
    throw '[mir441-factorio-console-write]'
  }
  $attempt.delivery='writer-flushed';$State.receipt.send_attempts.Add($attempt)
  $State.receipt.send_count++
  $send=[ordered]@{
    order=$State.receipt.send_count;kind=$Kind;command_sha256=Get-MIR441TextSha256 $State.command
    elapsed_monotonic_milliseconds=[Math]::Round([double]$Timer.Elapsed.TotalMilliseconds,3)
    pre_write_output_boundaries=[Collections.Generic.List[object]]::new()
    output_boundaries=[Collections.Generic.List[object]]::new();output_boundaries_complete=$false
  }
  # Record that WriteLine and Flush succeeded before observing output files.
  # A post-send observation failure must not turn an already-delivered command
  # into a receipt that claims no command was sent.
  $State.receipt.sends.Add($send)
  foreach($boundary in $preWriteBoundaries){
    $send.pre_write_output_boundaries.Add([ordered]@{kind=$boundary.kind;path=$boundary.path;bytes=[int64]$boundary.bytes})
  }
  if($Kind-ceq'command'){
    for($index=0;$index-lt$State.streams.Count;$index++){
      # Commit pre-write snapshots only after WriteLine and Flush succeeded.
      # The post-flush boundaries below remain separate observational facts.
      $State.streams[$index].confirmation_start_offset=[int64]$preWriteBoundaries[$index].bytes
      $State.streams[$index].confirmation_tail=''
    }
  }
  foreach($stream in $State.streams){
    try {
      $bytes=if(Test-Path -LiteralPath $stream.path -PathType Leaf){[int64](Get-Item -LiteralPath $stream.path).Length}else{0L}
      # Each boundary is a conservative post-flush floor.  Output present at
      # or before it may have arrived too quickly to attribute to this send.
      $send.output_boundaries.Add([ordered]@{kind=$stream.kind;path=$stream.path;bytes=$bytes})
      if($Kind-ceq'confirmation-replay'){
        $priorBoundary=@($priorSend.output_boundaries|Where-Object {$_.kind-ceq$stream.kind-and$_.path-ceq$stream.path})
        if(-not[bool]$priorSend.output_boundaries_complete-or$priorBoundary.Count-ne1-or$bytes-lt[int64]$priorBoundary[0].bytes){throw '[mir441-factorio-console-baseline]'}
      }
    } catch {throw '[mir441-factorio-console-baseline]'}
  }
  $send.output_boundaries_complete=$true
}

function Assert-MIR441CaptureLeaves {
  param([Parameter(Mandatory)][string[]]$Paths)
  if($IsLinux){
    # A FIFO/socket can look like a FileInfo in PowerShell. Inspect all
    # capture leaves without opening them or following a symbolic link.
    $python=Get-Command python3 -ErrorAction SilentlyContinue
    if($null-eq$python){throw '[mir441-resource-output-leaf]'}
    $probe=@'
import os, stat, sys
for path in sys.argv[1:]:
    try:
        mode = os.lstat(path).st_mode
    except FileNotFoundError:
        continue
    if not stat.S_ISREG(mode):
        sys.exit(1)
'@
    try{& $python.Source -I -B -c $probe @Paths | Out-Null}catch{throw '[mir441-resource-output-leaf]'}
    if($LASTEXITCODE-ne0){throw '[mir441-resource-output-leaf]'}
  }else{
    foreach($path in $Paths){
      if((Test-Path -LiteralPath $path) -and (Get-Item -LiteralPath $path -Force) -isnot [IO.FileInfo]){throw '[mir441-resource-output-leaf]'}
    }
  }
}

function Invoke-MIR441MonitoredProcess {
  param(
    [Parameter(Mandatory)][string]$FilePath,[Parameter(Mandatory)][string[]]$Arguments,
    [Parameter(Mandatory)][string]$WorkRoot,[Parameter(Mandatory)][string]$LedgerPath,[Parameter(Mandatory)]$Policy,
    [int64]$EstimatedPeakBytes=0,[int64]$ExpectedPeakMemoryBytes=0,
    [ValidateRange(1,5)][int]$SampleSeconds=1,[ValidateRange(1,86400)][int]$TimeoutSeconds=900,
    [ValidateSet(0,250)][int]$SampleMilliseconds=0,
    [scriptblock]$OwnedProcessSampleCallback=$null,
    [scriptblock]$OwnedProcessExitCallback=$null,
    [switch]$LinuxMeasureChildRss,
    [string]$StdoutPath='',[string]$StderrPath='',[switch]$AllowNonZeroExit,
    [switch]$FactorioSteamIdentity,
    $PreStartAdmissionWait=$null,
    [scriptblock]$CompletionPredicate=$null,
    $FactorioConsoleStartup=$null
  )
  if ($SampleMilliseconds -eq 250 -and $null -eq $OwnedProcessSampleCallback) { throw '[mir441-resource-observation-callback-required]' }
  if ($SampleMilliseconds -eq 0 -and $null -ne $OwnedProcessSampleCallback) { throw '[mir441-resource-observation-cadence-required]' }
  if ($null -ne $OwnedProcessExitCallback -and $null -eq $OwnedProcessSampleCallback) { throw '[mir441-resource-observation-exit-callback-requires-sample]' }
  # Benchmark observations close on natural exit; live marker endpoints keep
  # the existing completion-predicate path without observation callbacks.
  if ($null -ne $CompletionPredicate -and $null -ne $OwnedProcessSampleCallback) { throw '[mir441-resource-observation-completion-predicate]' }
  if($LinuxMeasureChildRss-and(-not$IsLinux-or$SampleMilliseconds-ne250-or$null-ne$FactorioConsoleStartup-or$null-ne$CompletionPredicate)){
    throw '[mir441-resource-linux-measured-child-mode]'
  }
  $consoleStartup=$null
  if($null-ne$FactorioConsoleStartup){
    if(-not$FactorioSteamIdentity){throw '[mir441-factorio-console-identity-required]'}
    $consoleStartup=New-MIR441FactorioConsoleStartup -Definition $FactorioConsoleStartup
    if([string]::IsNullOrWhiteSpace($StdoutPath)-and[string]::IsNullOrWhiteSpace($StderrPath)){throw '[mir441-factorio-console-output-required]'}
  }
  $work=Resolve-MIR441RecoveryScratchPath -Path $WorkRoot;$ledger=Resolve-MIR441ProcessOutputPath -Policy $Policy -Path $LedgerPath
  $splitStorage=$null -ne $Policy.PSObject.Properties['linux_write_storage']
  $useHostMemory=Test-MIR441UseLinuxHostMemory
  $memoryEnforcement=if($useHostMemory){'linux-host-managed'}else{'sampled-watchdog-not-hard-cap'}
  $pathComparison=if($IsWindows){[StringComparison]::OrdinalIgnoreCase}else{[StringComparison]::Ordinal}
  $outputPaths=@(foreach($path in @($ledger,$StdoutPath,$StderrPath)|Where-Object {$_}){
    $resolved=Resolve-MIR441ProcessOutputPath -Policy $Policy -Path $path
    if(-not $splitStorage -and -not$resolved.StartsWith($work.TrimEnd('\','/')+[IO.Path]::DirectorySeparatorChar,$pathComparison)){throw '[mir441-resource-output-work-root]'}
    $resolved
  })
  Assert-MIR441CaptureLeaves -Paths $outputPaths
  if($EstimatedPeakBytes-le0-or$ExpectedPeakMemoryBytes-le0){throw '[mir441-resource-peak-budget-required]'}
  if($null -ne $PreStartAdmissionWait){Assert-MIR441PreStartAdmissionWaitState -State $PreStartAdmissionWait}
  if($null -ne $PreStartAdmissionWait){
    $admission=(Wait-MIR441PreStartResourceAdmission -Policy $Policy -WorkRoot $work -EstimatedPeakBytes $EstimatedPeakBytes -ExpectedPeakMemoryBytes $ExpectedPeakMemoryBytes -State $PreStartAdmissionWait).admission
  }else{
    $admission=Assert-MIR441ResourceAdmission -Policy $Policy -WorkRoot $work -EstimatedPeakBytes $EstimatedPeakBytes -ExpectedPeakMemoryBytes $ExpectedPeakMemoryBytes
  }
  $before=$null
  if(-not $splitStorage){$before=Get-MIR441TreeUsage -Path $work;if(-not$before.complete){throw ('[mir441-resource-output-scan-incomplete] '+($before|ConvertTo-Json -Compress))}}
  $lockPath=Join-Path ([IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../..'))) 'build/tmp/mir-heavy.lock'
  $null=Resolve-MIR441RecoveryScratchPath -Path $lockPath
  New-Item -ItemType Directory -Force -Path (Split-Path -Parent $lockPath)|Out-Null
  try{$lock=[IO.File]::Open($lockPath,[IO.FileMode]::OpenOrCreate,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)}catch{throw '[mir441-resource-heavy-job-active]'}
  $process=$null;$streams=@();$copies=@();$ledgerStream=$null;$children=@();$temp=Join-Path $work ('temp-'+[guid]::NewGuid().ToString('N'));$launchReceipt='';$launchAck='';$preAckIdentity=$null;$peak=0L;$privatePeak=0L;$started=$null;$rootIdentity=$null;$timer=$null;$timedOut=$false;$completionObserved=$false;$naturalExitFailure=$null;$inputWriter=$null;$accountLock=$null;$linuxCgroupBaseline=$null;$primaryFailure=$null
  $measuredChild=$null;$measuredProcess=$null;$measuredStarted=$null;$measuredExecutable=$null;$measuredSamples=0;$measuredExit=$null
  $writeLedger={
    param($Value)
    $bytes=[Text.UTF8Encoding]::new($false).GetBytes((ConvertTo-MIR441CanonicalJson -Value $Value -Compress))
    $ledgerStream.Write($bytes,0,$bytes.Length)
    $ledgerStream.Flush()
  }
  $cleanupFacts=[Collections.Generic.List[object]]::new()
  # Cleanup must not replace the process failure it is trying to contain. Each
  # fact is deliberately small and serializable so callers can retain an
  # interrupted receipt without inferring that every later cleanup succeeded.
  $recordCleanup={
    param([Parameter(Mandatory)][string]$Step,[bool]$Attempted,[scriptblock]$Action=$null)
    $fact=[ordered]@{step=$Step;attempted=[bool]$Attempted;succeeded=$true;error=$null}
    if($Attempted){
      try{$null=& $Action}catch{$fact.succeeded=$false;$fact.error=$_.Exception.Message}
    }
    [void]$cleanupFacts.Add([pscustomobject]$fact)
  }.GetNewClosure()
  $attachCleanupFacts={
    param([Parameter(Mandatory)]$Failure)
    $failed=@($cleanupFacts|Where-Object {-not $_.succeeded})
    if($failed.Count-eq0){return $false}
    $exception=if($Failure-is[Management.Automation.ErrorRecord]){$Failure.Exception}else{$Failure}
    $exception.Data['mir441_process_cleanup_facts']=@($cleanupFacts)
    # Keep the historical summary key for existing consumers while providing
    # the complete per-step record to new custody readers.
    $exception.Data['mir441_process_cleanup']=($failed|ForEach-Object { $_.step+': '+$_.error })-join'; '
    return $true
  }.GetNewClosure()
  # This is deliberately outside the output-writing try/catch: contention is
  # a prelaunch refusal, not an interrupted governed execution. Its scope is
  # the current Linux execution account, never a host-wide scheduler claim.
  try{$accountLock=New-MIR441LinuxExecutionAccountLock}catch{
    $accountLockFailure=$_
    & $recordCleanup 'account-lock-dispose' $false $null
    & $recordCleanup 'main-lock-dispose' ($null-ne$lock) { $lock.Dispose() }
    $null=& $attachCleanupFacts $accountLockFailure
    throw $accountLockFailure
  }
  try{
    # Check again under the lock, before any job output or worker is allocated.
    if($null -ne $PreStartAdmissionWait){
      $admission=(Wait-MIR441PreStartResourceAdmission -Policy $Policy -WorkRoot $work -EstimatedPeakBytes $EstimatedPeakBytes -ExpectedPeakMemoryBytes $ExpectedPeakMemoryBytes -State $PreStartAdmissionWait).admission
    }else{
      if($IsLinux){$admission=Assert-MIR441ResourceAdmission -Policy $Policy -WorkRoot $work -EstimatedPeakBytes $EstimatedPeakBytes -ExpectedPeakMemoryBytes $ExpectedPeakMemoryBytes}else{$null=Assert-MIR441ResourceAdmission -Policy $Policy -WorkRoot $work -EstimatedPeakBytes $EstimatedPeakBytes -ExpectedPeakMemoryBytes $ExpectedPeakMemoryBytes}
    }
    if($IsLinux){$linuxCgroupBaseline=$admission.memory.cgroup_v2}
    foreach($path in $outputPaths){$null=Resolve-MIR441ProcessOutputPath -Policy $Policy -Path $path}
    Assert-MIR441CaptureLeaves -Paths $outputPaths
    New-Item -ItemType Directory -Force -Path $temp|Out-Null
    $createdCaptureParent=$false
    # All destinations were revalidated under the admitted lock. A split
    # data root or contained capture subdirectory may not exist yet.
    $captureParents=@($outputPaths|ForEach-Object {Split-Path -Parent $_}|Select-Object -Unique)
    foreach($parent in $captureParents){
      if(-not (Test-Path -LiteralPath $parent -PathType Container)){
        [IO.Directory]::CreateDirectory($parent)|Out-Null
        $createdCaptureParent=$true
      }
    }
    foreach($path in $outputPaths){$null=Resolve-MIR441ProcessOutputPath -Policy $Policy -Path $path}
    if($IsLinux){
      $tempMount=Invoke-MIR441LinuxResourceObservation -Operation mount-identity -Path ([IO.Path]::GetFullPath($temp))
      if([string]$tempMount.filesystem_type-cne'ext4'-or[int64]$tempMount.mount_id-ne[int64]$admission.work_volume.mount_id){throw '[mir441-resource-linux-temp-filesystem]'}
    }
    $start=[Diagnostics.ProcessStartInfo]::new();$start.UseShellExecute=$false;$start.CreateNoWindow=$true;$start.WorkingDirectory=$work
    $start.Environment['TEMP']=$temp;$start.Environment['TMP']=$temp;$start.Environment['TMPDIR']=$temp
    # Factorio only needs these fixed Steam identifiers in its owned child.
    # Keep this narrow option separate from the governor's custody variables:
    # callers cannot supply arbitrary child environment keys or replace TEMP/TMP.
    if($FactorioSteamIdentity){$start.Environment['SteamAppId']='427520';$start.Environment['SteamGameId']='427520'}
    if($IsLinux){
      $python=Get-Command python3 -ErrorAction SilentlyContinue;$launcher=Join-Path $PSScriptRoot 'LinuxNativeLaunch.py'
      if($null-eq$python-or-not(Test-Path -LiteralPath $launcher -PathType Leaf)-or-not[IO.Path]::IsPathRooted($FilePath)){throw '[mir441-resource-linux-launcher-unavailable]'}
      $launchReceipt=Join-Path $temp 'linux-native-launch.json'
      $start.FileName=$python.Source
      $launchArguments=@('-I',$launcher,'--receipt',$launchReceipt)
      if($LinuxMeasureChildRss){
        $measuredExecutable=Resolve-MIR441LinuxExecutableTarget -Path $FilePath
        if($measuredExecutable-ceq(Resolve-MIR441LinuxExecutableTarget -Path $python.Source)){throw '[mir441-resource-linux-measured-child-executable]'}
        $launchArguments+='--measure-child'
      }
      foreach($argument in $launchArguments+@('--',$FilePath)+$Arguments){[void]$start.ArgumentList.Add($argument)}
    }else{
      $start.FileName=$FilePath
      foreach($argument in $Arguments){[void]$start.ArgumentList.Add($argument)}
    }
    $start.RedirectStandardOutput=[bool]$StdoutPath;$start.RedirectStandardError=[bool]$StderrPath
    $start.RedirectStandardInput=($IsLinux-or$null-ne$consoleStartup)
    if($start.RedirectStandardInput){$start.StandardInputEncoding=[Text.UTF8Encoding]::new($false)}
    # Reserve streaming capture handles before the child can start. A missing
    # or unwritable destination must not leave an unobserved native process.
    # Keep one owned append handle, so later samples cannot reopen a special
    # file or a replaced leaf. Prior ledger contents and JSON lines remain.
    $ledgerStream=[IO.File]::Open($ledger,[IO.FileMode]::Append,[IO.FileAccess]::Write,[IO.FileShare]::Read)
    foreach($pair in @(@($StdoutPath,'StandardOutput'),@($StderrPath,'StandardError'))){if($pair[0]){
      # A console marker must become visible before the child exits. Keep the
      # existing buffered capture for ordinary actors; the opt-in tail reader
      # uses a one-byte destination buffer so its shared read observes writes.
      $stream=if($null-ne$consoleStartup){[IO.FileStream]::new($pair[0],[IO.FileMode]::Create,[IO.FileAccess]::Write,[IO.FileShare]::Read,1,[IO.FileOptions]::Asynchronous)}else{[IO.File]::Create($pair[0])}
      $streams+=@([pscustomobject]@{property=$pair[1];stream=$stream})
    }}
    if($splitStorage-and$createdCaptureParent){$null=Get-MIRLinuxWriteStorageObservation -Storage $Policy.linux_write_storage}
    $process=[Diagnostics.Process]::new();$process.StartInfo=$start
    if(-not$process.Start()){throw '[mir441-process-start]'}
    $started=$process.StartTime.ToUniversalTime();$timer=[Diagnostics.Stopwatch]::StartNew();if($IsLinux){$preAckIdentity=Invoke-MIR441LinuxResourceObservation -Operation process-identity -ProcessId $process.Id;$rootIdentity=Wait-MIR441LinuxLaunchReceipt -Process $process -Path $launchReceipt}
    # Streaming capture avoids retaining the complete child output in RAM.
    foreach($capture in $streams){$copies+=$process.($capture.property).BaseStream.CopyToAsync($capture.stream)}
    if($IsLinux){
      $inputWriter=$process.StandardInput;$inputWriter.NewLine="`n";$inputWriter.AutoFlush=$true
      Write-MIR441LinuxLaunchAck -Writer $inputWriter -RootIdentity $rootIdentity
    }
    if($null-ne$consoleStartup){
      $inputWriter=$process.StandardInput;$inputWriter.NewLine="`n";$inputWriter.AutoFlush=$true
      if($StdoutPath){Add-MIR441FactorioConsoleStartupOutput -State $consoleStartup -Kind stdout -Path $StdoutPath}
      if($StderrPath){Add-MIR441FactorioConsoleStartupOutput -State $consoleStartup -Kind stderr -Path $StderrPath}
    }
    while($true){
      $tree=Get-MIR441OwnedProcessTree -Process $process -StartedUtc $started -RootIdentity $rootIdentity
      $children=if($IsLinux){@(@($children)+@($tree.children)|Sort-Object id,start_ticks -Unique)}else{@(@($children)+@($tree.children)|Sort-Object id,started_utc -Unique)}
      $peak=[Math]::Max($peak,[int64]$tree.working_set_bytes)
      $privatePeak=[Math]::Max($privatePeak,[int64]$tree.private_bytes)
      # A reaction margin cancels before the retained reserve, subject to sampling latency.
      # A tiny declared output budget must remain admissible at its authored
      # reserve. Larger jobs retain the longstanding 32 MiB live scan margin.
      $liveEstimatedPeakBytes=[int64][Math]::Min([int64]32MB,[int64]$EstimatedPeakBytes)
      $sample=Assert-MIR441ResourceAdmission -Policy $Policy -WorkRoot $work -EstimatedPeakBytes $liveEstimatedPeakBytes -ExpectedPeakMemoryBytes 64MB
      $cgroupDelta=$null;if($IsLinux){$cgroupDelta=Get-MIR441LinuxCgroupEventDelta -Baseline $linuxCgroupBaseline -Current $sample.memory.cgroup_v2}
      # Preserve the triggering process observation before enforcing its budget.
      # Private bytes can exceed working set during graphical resource loading.
      $processRecord=[ordered]@{id=$process.Id;working_set_bytes=$tree.working_set_bytes;private_bytes=$tree.private_bytes;peak_working_set_bytes=$peak;peak_sampled_private_bytes=$privatePeak;expected_peak_memory_bytes=$ExpectedPeakMemoryBytes;phase='running';memory_enforcement=$memoryEnforcement}
      if($IsLinux){$processRecord.start_identity=$rootIdentity;$processRecord.root_exited=$tree.root_exited;$processRecord.private_measure=$tree.private_measure;$processRecord.private_resident_bytes=$tree.private_resident_bytes;$processRecord.private_swap_bytes=$tree.private_swap_bytes;$processRecord.released_address_space_members=@($tree.released_address_space_members);$processRecord.cgroup_events=$cgroupDelta;$processRecord.clock_scope='linux-launcher-session-inclusive'}
      $sample|Add-Member -NotePropertyName process -NotePropertyValue $processRecord
      $null=Resolve-MIR441ProcessOutputPath -Policy $Policy -Path $ledger
      & $writeLedger $sample
      if($IsLinux-and$cgroupDelta.leaf_local_adverse){throw '[mir441-resource-linux-cgroup-local-event]'}
      if(-not $useHostMemory -and ($tree.working_set_bytes-gt$ExpectedPeakMemoryBytes-or$tree.private_bytes-gt$ExpectedPeakMemoryBytes)){throw '[mir441-resource-process-budget]'}
      if(-not $splitStorage){
        $usage=Get-MIR441TreeUsage -Path $work;if(-not$usage.complete){throw ('[mir441-resource-output-scan-incomplete] '+($usage|ConvertTo-Json -Compress))}
        if($usage.bytes-$before.bytes-gt$EstimatedPeakBytes){throw '[mir441-resource-output-budget]'}
      }
      if($process.HasExited){
        if($LinuxMeasureChildRss){
          if($null-eq$measuredChild){$measuredChild=Read-MIR441LinuxMeasuredChildReceipt -Path (Join-Path $temp 'linux-native-launch.child.json') -RootIdentity $rootIdentity}
          $measuredExit=Read-MIR441LinuxMeasuredChildReceipt -Path (Join-Path $temp 'linux-native-launch.exit.json') -RootIdentity $rootIdentity -ChildIdentity $measuredChild.record -ExitCode $process.ExitCode
          if($null-eq$measuredProcess-or$measuredSamples-lt1){throw '[mir441-resource-linux-measured-child-unobserved]'}
          Invoke-MIR441OwnedProcessObservation -Callback $OwnedProcessExitCallback -Process $measuredProcess -StartedUtc $measuredStarted -Timer $timer -NaturalExit
        }else{
          Invoke-MIR441OwnedProcessObservation -Callback $OwnedProcessExitCallback -Process $process -StartedUtc $started -Timer $timer -NaturalExit
        }
        break
      }
      if($null-ne$consoleStartup-and(Update-MIR441FactorioConsoleStartupOutput -State $consoleStartup)){
        if(-not$consoleStartup.receipt.ready_marker_observed-and$consoleStartup.ready_marker_seen){
          $consoleStartup.receipt.ready_marker_observed=$true
          $consoleStartup.receipt.ready_elapsed_monotonic_milliseconds=[Math]::Round([double]$timer.Elapsed.TotalMilliseconds,3)
          Send-MIR441FactorioConsoleStartupLine -State $consoleStartup -Writer $inputWriter -Timer $timer -Kind command
        }
        if($consoleStartup.receipt.send_count-eq1-and$consoleStartup.confirmation_marker.Length-gt0-and$consoleStartup.confirmation_marker_seen){
          $consoleStartup.receipt.confirmation_marker_observed=$true
          $consoleStartup.receipt.confirmation_elapsed_monotonic_milliseconds=[Math]::Round([double]$timer.Elapsed.TotalMilliseconds,3)
          Send-MIR441FactorioConsoleStartupLine -State $consoleStartup -Writer $inputWriter -Timer $timer -Kind confirmation-replay
        }
      }
      if($timer.Elapsed.TotalSeconds-ge$TimeoutSeconds){$timedOut=$true;throw '[mir441-process-timeout]'}
      if($null-ne$CompletionPredicate){
        $decision=@(& $CompletionPredicate)
        if($decision.Count-ne1-or$decision[0]-isnot[bool]){throw '[mir441-process-completion-predicate-invalid]'}
        if($decision[0]){$completionObserved=$true;break}
      }
      if($LinuxMeasureChildRss){
        $childPath=Join-Path $temp 'linux-native-launch.child.json'
        if($null-eq$measuredChild-and(Test-Path -LiteralPath $childPath)){$measuredChild=Read-MIR441LinuxMeasuredChildReceipt -Path $childPath -RootIdentity $rootIdentity}
        if($null-ne$measuredChild){
          $record=$measuredChild.record
          $matching=@($tree.children|Where-Object {$_.id-eq$record.child_pid})
          if($matching.Count-gt1-or($matching.Count-eq1-and($matching[0].start_ticks-ne$record.child_start_ticks-or$matching[0].session_id-ne$record.session_id))){throw '[mir441-resource-linux-measured-child-identity]'}
          if($matching.Count-eq1){
            $observedExecutable=$null
            try{$observedExecutable=Resolve-MIR441LinuxExecutableTarget -Path ('/proc/'+$record.child_pid+'/exe')}catch [IO.IOException]{}catch [System.Management.Automation.ItemNotFoundException]{}
            if($observedExecutable-ceq$measuredExecutable){
              if($null-eq$measuredProcess){
                try{$measuredProcess=[Diagnostics.Process]::GetProcessById([int]$record.child_pid);$measuredStarted=$measuredProcess.StartTime.ToUniversalTime()}
                catch [ArgumentException]{if($null-ne$measuredProcess){$measuredProcess.Dispose();$measuredProcess=$null}}
                catch [InvalidOperationException]{if($null-ne$measuredProcess){$measuredProcess.Dispose();$measuredProcess=$null}}
                if($null-ne$measuredProcess){
                  $identity=Invoke-MIR441LinuxResourceObservation -Operation process-identity -ProcessId $record.child_pid
                  if($null-ne$identity.PSObject.Properties['exited']){$measuredProcess.Dispose();$measuredProcess=$null}
                  elseif($identity.start_ticks-ne$record.child_start_ticks-or$identity.session_id-ne$record.session_id){throw '[mir441-resource-linux-measured-child-identity]'}
                }
              }
              if($null-ne$measuredProcess-and-not$measuredProcess.HasExited){
                Invoke-MIR441OwnedProcessObservation -Callback $OwnedProcessSampleCallback -Process $measuredProcess -StartedUtc $measuredStarted -Timer $timer
                $measuredSamples++
              }
            }elseif($null-ne$observedExecutable-and$measuredSamples-gt0){throw '[mir441-resource-linux-measured-child-executable]'}
          }
        }
      }else{
        Invoke-MIR441OwnedProcessObservation -Callback $OwnedProcessSampleCallback -Process $process -StartedUtc $started -Timer $timer
      }
      $waitMilliseconds=if($SampleMilliseconds -eq 250){250}else{$SampleSeconds*1000}
      [void]$process.WaitForExit($waitMilliseconds)
    }
    Stop-MIR441OwnedProcess -Process $process -Children $children -RootIdentity $rootIdentity
    foreach($copy in $copies){$null=$copy.GetAwaiter().GetResult()}
    $process.Refresh();$peak=[Math]::Max($peak,[int64]$process.PeakWorkingSet64)
    $passed=$completionObserved-or$process.ExitCode-eq0
    $completedLedger=[ordered]@{observed_at=[DateTimeOffset]::UtcNow.ToString('o');phase='completed';exit_code=$process.ExitCode;peak_working_set_bytes=$peak;peak_sampled_private_bytes=$privatePeak;completion_predicate_observed=$completionObserved}
    if($IsLinux){$completedLedger.clock_scope='linux-launcher-session-inclusive'}
    if($LinuxMeasureChildRss){
      $completedLedger.measured_child_rss=[ordered]@{
        executable=$measuredExecutable;child=$measuredChild;exit=$measuredExit;sample_callbacks=$measuredSamples;measurement='linux-wait4-child-ru_maxrss'
      }
    }
    $null=Resolve-MIR441ProcessOutputPath -Policy $Policy -Path $ledger
    & $writeLedger $completedLedger
    # Native process timestamps keep watchdog sampling overhead out of engine timing.
    $completed=[pscustomobject][ordered]@{status=$(if($passed){'passed'}else{'failed'});exit_code=$process.ExitCode;timed_out=$false;passed=$passed;completion_predicate_observed=$completionObserved;duration_seconds=[Math]::Round(($process.ExitTime-$process.StartTime).TotalSeconds,6);peak_working_set_bytes=$peak;peak_sampled_private_bytes=$privatePeak;admission=$admission}
    if($IsLinux){$completed|Add-Member -NotePropertyName clock_scope -NotePropertyValue 'linux-launcher-session-inclusive'}
    if($LinuxMeasureChildRss){
      $completed|Add-Member -NotePropertyName measured_child_rss -NotePropertyValue $completedLedger.measured_child_rss
    }
    if($null-ne$consoleStartup){$completed|Add-Member -NotePropertyName console_startup -NotePropertyValue $consoleStartup.receipt}
    if($null -ne $PreStartAdmissionWait){$completed|Add-Member -NotePropertyName admission_wait -NotePropertyValue $PreStartAdmissionWait}
    if($process.ExitCode-ne0-and-not$AllowNonZeroExit-and-not$completionObserved){
      # Preserve the observed terminal before the same strict nonzero refusal.
      # Callers can retain this failed result without treating it as a timeout.
      $naturalExitFailure=[InvalidOperationException]::new("[mir441-process-exit] $($process.ExitCode)")
      $naturalExitFailure.Data['mir441_process_result']=$completed
      throw $naturalExitFailure
    }
    return $completed
  }catch{
    $failure=$_;$primaryFailure=$failure
    if($null-ne$consoleStartup){$failure.Exception.Data['mir441_factorio_console_startup']=$consoleStartup.receipt}
    if($LinuxMeasureChildRss-and($null-ne$measuredChild-or$null-ne$measuredExit)){
      $failure.Exception.Data['mir441_measured_child_rss']=[ordered]@{executable=$measuredExecutable;child=$measuredChild;exit=$measuredExit;sample_callbacks=$measuredSamples;measurement='linux-wait4-child-ru_maxrss'}
    }
    $isNaturalExitFailure=[object]::ReferenceEquals($failure.Exception,$naturalExitFailure)
    # A callback or unrelated failure cannot supply this reserved terminal.
    if(-not$isNaturalExitFailure){$failure.Exception.Data.Remove('mir441_process_result')}
    if($null-ne$process-and$null-ne$rootIdentity){try{$tree=Get-MIR441OwnedProcessTree -Process $process -StartedUtc $started -RootIdentity $rootIdentity;$children=@($children+$tree.children)}catch{}}
    & $recordCleanup 'process-stop-on-failure' ($null-ne$process) {
      if($IsLinux-and$null-eq$rootIdentity){Stop-MIR441LinuxPreAckLauncher -Process $process -Identity $preAckIdentity}else{Stop-MIR441OwnedProcess -Process $process -Children $children -RootIdentity $rootIdentity}
    }
    if(-not$isNaturalExitFailure){
      & $recordCleanup 'interrupted-ledger-write' $true {
        $null=Resolve-MIR441ProcessOutputPath -Policy $Policy -Path $ledger
        $interrupted=[ordered]@{observed_at=[DateTimeOffset]::UtcNow.ToString('o');phase='interrupted';timed_out=$timedOut;error=$failure.Exception.Message;resource_admission=$failure.Exception.Data['mir441_resource_admission'];peak_working_set_bytes=$peak;peak_sampled_private_bytes=$privatePeak}
        $observation=$failure.Exception.Data['mir441_linux_observation']
        if($null-ne$observation){$interrupted.linux_observation=$observation}
        $measuredReceipt=$failure.Exception.Data['mir441_measured_child_rss']
        if($null-ne$measuredReceipt){$interrupted.measured_child_rss=$measuredReceipt}
        if($null-ne$ledgerStream){& $writeLedger $interrupted}else{
          Assert-MIR441CaptureLeaves -Paths @($ledger)
          Write-MIR441Json -Value $interrupted -Path $ledger -Append
        }
      }
    }
    throw $failure
  }finally{
    # Every disposal is isolated: a closed stdin pipe, for example, must not
    # prevent stream/process/temp/lock cleanup or hide the original failure.
    & $recordCleanup 'process-stop-finally' ($null-ne$process) {
      if($IsLinux-and$null-eq$rootIdentity){Stop-MIR441LinuxPreAckLauncher -Process $process -Identity $preAckIdentity}else{Stop-MIR441OwnedProcess -Process $process -Children $children -RootIdentity $rootIdentity}
    }
    foreach($copy in $copies){
      & $recordCleanup 'output-copy-wait' $true { $null=$copy.Wait(3000) }
    }
    foreach($capture in $streams){
      & $recordCleanup 'output-stream-dispose' $true { $capture.stream.Dispose() }
    }
    & $recordCleanup 'ledger-stream-dispose' ($null-ne$ledgerStream) { $ledgerStream.Dispose() }
    & $recordCleanup 'stdinwriter-dispose' ($null-ne$inputWriter) { $inputWriter.Dispose() }
    & $recordCleanup 'process-dispose' ($null-ne$process) { $process.Dispose() }
    & $recordCleanup 'measured-child-dispose' ($null-ne$measuredProcess) { $measuredProcess.Dispose() }
    & $recordCleanup 'temporary-root-remove' $true {
      if(Test-Path -LiteralPath $temp){
        $null=Resolve-MIR441RecoveryScratchPath -Path $temp
        Remove-Item -LiteralPath $temp -Recurse -Force
      }
    }
    & $recordCleanup 'account-lock-dispose' ($null-ne$accountLock) {
      if($null-ne$accountLock.stream){$accountLock.stream.Dispose()}
    }
    & $recordCleanup 'main-lock-dispose' ($null-ne$lock) { $lock.Dispose() }
    $cleanupFailed=@($cleanupFacts|Where-Object {-not $_.succeeded})
    if($cleanupFailed.Count-gt0){
      if($null-ne$primaryFailure){
        $null=& $attachCleanupFacts $primaryFailure
      }else{
        $cleanupFailure=[InvalidOperationException]::new('[mir441-process-cleanup]')
        $null=& $attachCleanupFacts $cleanupFailure
        if($null-ne$consoleStartup){$cleanupFailure.Data['mir441_factorio_console_startup']=$consoleStartup.receipt}
        throw $cleanupFailure
      }
    }
  }
}
