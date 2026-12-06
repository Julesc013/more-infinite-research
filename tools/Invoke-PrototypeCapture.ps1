# Native data-stage observer for modern MIR archive custody. It creates no map,
# save, gameplay, menu, or release claim; its payload is Factorio --dump-data.
[CmdletBinding()]
param(
  [Parameter(Mandatory)][string]$ArchiveLibrary,
  [Parameter(Mandatory)][string]$FactorioBin,
  [Parameter(Mandatory)][string]$ProfilePath,
  [Parameter(Mandatory)][string]$OutputRoot,
  [string]$MIRArchive = '',
  [string]$ExpectedMIRArchiveSha256 = '',
  [switch]$StageExternalMIRArchive,
  [string]$SettingsPath = '',
  [string]$ExpectedSettingsSha256 = '',
  [string]$ActiveModsObserver = '',
  [string]$LinuxStoragePlanPath = '',
  [string]$LinuxStoragePlanSha256 = '',
  [ValidateRange(30,600)][int]$TimeoutSeconds = 240,
  [ValidateRange(64,8192)][int]$ExpectedPeakMemoryMiB = 1024,
  [ValidateRange(16,8192)][int]$MaxNewOutputMiB = 512,
  [ValidateRange(0,60)][int]$AdmissionWaitSeconds = 30,
  # Explicit CLI selection: headless distributions omit the GUI audio option.
  [switch]$Headless,
  [switch]$ValidateOnly,
  [string]$RepoRoot = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

function Assert-MIR5PrototypeCapture {
  param([bool]$Condition, [Parameter(Mandatory)][string]$Message)
  if (-not $Condition) { throw "[mir5-prototype-capture] $Message" }
}

function Assert-MIR5PrototypeCaptureExternalStagingAllowance {
  param([Parameter(Mandatory)]$Observation, [Parameter(Mandatory)][long]$ArchiveBytes)
  $control = @($Observation.roots | Where-Object role -CEQ 'control')
  $library = @($Observation.roots | Where-Object role -CEQ 'library')
  Assert-MIR5PrototypeCapture ($control.Count -eq 1 -and $library.Count -eq 1) 'external MIR staging requires one admitted control and library root'
  Assert-MIR5PrototypeCapture ($control[0].mount_id -eq $library[0].mount_id -and $control[0].device -ceq $library[0].device) 'external MIR staging requires matching control and library mounts'
  foreach ($allocation in @($control[0],$library[0])) {
    $remaining = [long]$allocation.peak_new_bytes - [long]$allocation.used_new_bytes
    Assert-MIR5PrototypeCapture ($ArchiveBytes -gt 0 -and $ArchiveBytes -le ($remaining - 1MB)) "external MIR archive exceeds remaining $($allocation.role) allocation"
  }
}

function Get-MIR5PrototypeCaptureSha256 {
  param([Parameter(Mandatory)][string]$Path)
  (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToUpperInvariant()
}

function Get-MIR5PrototypeCaptureArguments {
  param(
    [Parameter(Mandatory)][string]$ConfigPath,
    [Parameter(Mandatory)][string]$LibraryDirectory,
    [switch]$Headless
  )
  $arguments = @('--config',$ConfigPath,'--mod-directory',$LibraryDirectory,'--no-log-rotation')
  $arguments += @(Get-MIRNativeAudioArguments -Headless:$Headless)
  return $arguments + @('--dump-data')
}

function Test-MIR5PrototypeCaptureContainedPath {
  param([Parameter(Mandatory)][string]$Root, [Parameter(Mandatory)][string]$Path)
  $resolvedRoot = [IO.Path]::GetFullPath($Root).TrimEnd('\', '/')
  $resolvedPath = [IO.Path]::GetFullPath($Path)
  $resolvedPath.StartsWith($resolvedRoot + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)
}

function Get-MIR5PrototypeCaptureMIRArchive {
  param(
    [Parameter(Mandatory)][string]$Archive,
    [Parameter(Mandatory)][string]$Library,
    [Parameter(Mandatory)][string]$ExpectedSha256,
    [Parameter(Mandatory)][string]$EngineLine,
    [switch]$External
  )
  Assert-MIR5PrototypeCapture ($ExpectedSha256 -match '^[A-Fa-f0-9]{64}$') 'MIR archive requires a 64-character expected SHA-256'
  $path = (Resolve-Path -LiteralPath $Archive).Path
  if ($External) {
    Assert-MIRLibraryPath $path
    Assert-MIR5PrototypeCapture ([IO.Path]::GetDirectoryName($path) -cne $Library) 'external MIR archive must be outside the selected direct library'
  } else {
    Assert-MIR5PrototypeCapture ([IO.Path]::GetDirectoryName($path) -ceq $Library) 'MIR archive must already be installed in the selected direct library'
  }
  Assert-MIR5PrototypeCapture ((Get-MIR5PrototypeCaptureSha256 $path) -ceq $ExpectedSha256.ToUpperInvariant()) 'MIR archive SHA-256 differs from expected input'

  Add-Type -AssemblyName System.IO.Compression
  $zip = [IO.Compression.ZipFile]::OpenRead($path)
  try {
    $entries = @($zip.Entries | Where-Object { $_.FullName -match '^[^/]+/info[.]json$' })
    Assert-MIR5PrototypeCapture ($entries.Count -eq 1 -and $entries[0].Length -le 64KB) 'MIR archive lacks one bounded rooted info.json'
    $root = $entries[0].FullName.Substring(0, $entries[0].FullName.Length - ('info.json').Length).TrimEnd('/')
    $reader = [IO.StreamReader]::new($entries[0].Open())
    try { $info = $reader.ReadToEnd() | ConvertFrom-Json -AsHashtable } finally { $reader.Dispose() }
    Assert-MIR5PrototypeCapture ([string]$info.name -ceq 'more-infinite-research') 'MIR archive name differs'
    Assert-MIR5PrototypeCapture ([string]$info.version -match '^(?:[1-3][.]\d{1,5}[.]\d{1,5}|[45][.]\d{1,5}[.]\d{5})$') 'MIR archive must use numeric MIR1-3 source or MIR4-5 extended distribution versions'
    Assert-MIR5PrototypeCapture ([string]$info.factorio_version -ceq $EngineLine) 'MIR archive Factorio family differs from selected engine'
    Assert-MIR5PrototypeCapture ($root -ceq ([string]$info.name + '_' + [string]$info.version)) 'MIR archive root differs from metadata'
    Assert-MIR5PrototypeCapture ([IO.Path]::GetFileName($path) -ceq ($root + '.zip')) 'MIR archive filename differs from metadata'
    [pscustomobject][ordered]@{path=$path;sha256=Get-MIR5PrototypeCaptureSha256 $path;name=[string]$info.name;version=[string]$info.version;factorio_version=[string]$info.factorio_version;root=$root}
  } finally { $zip.Dispose() }
}

function Get-MIR5PrototypeCaptureSettingsArguments {
  param(
    [Parameter(Mandatory)][Collections.IDictionary]$ProfileDefinition,
    [string]$Path = '',
    [string]$ExpectedSha256 = ''
  )
  $hasPath = -not [string]::IsNullOrWhiteSpace($Path)
  $hasHash = -not [string]::IsNullOrWhiteSpace($ExpectedSha256)
  Assert-MIR5PrototypeCapture ($hasPath -eq $hasHash) 'SettingsPath and ExpectedSettingsSha256 must be supplied together'
  $mode = if ($ProfileDefinition.ContainsKey('settings_mode')) { [string]$ProfileDefinition.settings_mode } else { 'Defaults' }

  if (-not $hasPath) {
    Assert-MIR5PrototypeCapture ($mode -cne 'File') 'File settings profile requires explicit SettingsPath and ExpectedSettingsSha256'
    Assert-MIR5PrototypeCapture ($mode -ceq 'Defaults') 'profile settings_mode must be Defaults or File'
    Assert-MIR5PrototypeCapture (-not $ProfileDefinition.ContainsKey('settings_sha256')) 'Defaults profile must not declare settings_sha256'
    return [ordered]@{SettingsMode='Defaults';SettingsPath=$null;SettingsSha256=$null;SettingsBytes=$null}
  }

  Assert-MIR5PrototypeCapture ($ExpectedSha256 -match '^[A-Fa-f0-9]{64}$') 'ExpectedSettingsSha256 requires a 64-character SHA-256'
  Assert-MIR5PrototypeCapture ($mode -ceq 'File') 'File settings require profile settings_mode File'
  Assert-MIR5PrototypeCapture ($ProfileDefinition.ContainsKey('settings_sha256') -and [string]$ProfileDefinition.settings_sha256 -match '^[A-Fa-f0-9]{64}$') 'File settings profile requires a 64-character settings_sha256'
  $expected = $ExpectedSha256.ToUpperInvariant()
  $profileExpected = ([string]$ProfileDefinition.settings_sha256).ToUpperInvariant()
  Assert-MIR5PrototypeCapture ($profileExpected -ceq $expected) 'File settings profile SHA-256 differs from expected input'
  Assert-MIR5PrototypeCapture (Test-Path -LiteralPath $Path -PathType Leaf) 'SettingsPath must name an existing regular file'
  # The activation helper applies this same reparse-point rule immediately
  # before its controlled library mutation. Reject it before admission too.
  Assert-MIRLibraryPath $Path
  $resolved = (Resolve-Path -LiteralPath $Path).Path
  $item = Get-Item -LiteralPath $resolved -Force
  Assert-MIR5PrototypeCapture ($item -is [IO.FileInfo] -and -not ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) 'SettingsPath must name an unlinked regular file'
  Assert-MIR5PrototypeCapture ($item.Length -le 4MB) 'SettingsPath exceeds the control-file budget'
  $actual = Get-MIR5PrototypeCaptureSha256 $resolved
  Assert-MIR5PrototypeCapture ($actual -ceq $expected) 'SettingsPath SHA-256 differs from expected input'
  return [ordered]@{SettingsMode='File';SettingsPath=$resolved;SettingsSha256=$expected;SettingsBytes=[int64]$item.Length}
}

function Get-MIR5PrototypeCaptureFatalDiagnostic {
  param([AllowNull()][string]$Text)
  if ([string]::IsNullOrEmpty($Text)) { return $null }
  [regex]::Match($Text, '(?im)^\s*\d+[.]\d+\s+Error\b.*$|^Error while running event\b.*$|\bException at tick\b|\bnon-recoverable error\b|^stack traceback:$')
}

function Assert-MIR5PrototypeCaptureNoFatalDiagnostic {
  param([Parameter(Mandatory)][string]$Path, [Parameter(Mandatory)][string]$Kind)
  if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { return }
  $fatal = Get-MIR5PrototypeCaptureFatalDiagnostic ([IO.File]::ReadAllText($Path))
  if ($null -ne $fatal -and $fatal.Success) {
    throw "native $Kind diagnostic is fatal: $($fatal.Value)"
  }
}

function Get-MIR5PrototypeCaptureFailureDiagnostic {
  param(
    [Parameter(Mandatory)][string]$LogPath,
    [Parameter(Mandatory)][string]$OutputRoot
  )
  $log = Get-Item -LiteralPath $LogPath -Force -ErrorAction SilentlyContinue
  if ($log -isnot [IO.FileInfo] -or $log.Length -gt 8MB -or
    ($log.Attributes -band [IO.FileAttributes]::ReparsePoint)) { return }
  $fatal = Get-MIR5PrototypeCaptureFatalDiagnostic ([IO.File]::ReadAllText($log.FullName))
  if ($null -eq $fatal -or -not $fatal.Success) { return }
  $message = $fatal.Value.Trim()
  [ordered]@{
    path=[IO.Path]::GetRelativePath($OutputRoot,$log.FullName).Replace('\','/')
    message=$message.Substring(0,[Math]::Min(2048,$message.Length))
    truncated=$message.Length -gt 2048
  }
}

function Get-MIR5PrototypeCaptureDumpFile {
  param([Parameter(Mandatory)][string]$Path, [Parameter(Mandatory)][string]$OutputRoot)
  Assert-MIR5PrototypeCapture (Test-Path -LiteralPath $Path -PathType Leaf) "required dump is absent: $([IO.Path]::GetFileName($Path))"
  $item = Get-Item -LiteralPath $Path
  Assert-MIR5PrototypeCapture ($item.Length -gt 0) "dump is empty: $($item.Name)"
  Assert-MIR5PrototypeCapture (([IO.File]::ReadAllText($item.FullName)) | Test-Json) "dump is not valid JSON: $($item.Name)"
  [ordered]@{path=[IO.Path]::GetRelativePath($OutputRoot,$item.FullName).Replace('\','/');bytes=[int64]$item.Length;sha256=Get-MIR5PrototypeCaptureSha256 $item.FullName}
}

$repo = (Resolve-Path -LiteralPath $RepoRoot).Path
$library = (Resolve-Path -LiteralPath $ArchiveLibrary).Path
$engine = (Resolve-Path -LiteralPath $FactorioBin).Path
Assert-MIR5PrototypeCapture (Test-Path -LiteralPath $engine -PathType Leaf) 'Factorio executable is absent'
$engineRoot = (Get-Item -LiteralPath $engine).Directory.Parent.Parent.FullName
$engineData = Join-Path $engineRoot 'data'
Assert-MIR5PrototypeCapture (Test-Path -LiteralPath (Join-Path $engineData 'base/info.json') -PathType Leaf) 'Factorio data/base metadata is absent'
$base = Get-Content -LiteralPath (Join-Path $engineData 'base/info.json') -Raw | ConvertFrom-Json -AsHashtable
Assert-MIR5PrototypeCapture ([string]$base.version -match '^\d+[.]\d+[.]\d+$') 'Factorio base version is invalid'
$engineLine = ([version][string]$base.version).ToString(2)

$profileInput = (Resolve-Path -LiteralPath $ProfilePath).Path
$profileDefinition = (Get-Content -LiteralPath $profileInput -Raw).TrimStart([char]0xFEFF) | ConvertFrom-Json -AsHashtable
Assert-MIR5PrototypeCapture ($profileDefinition.ContainsKey('mods') -and $profileDefinition.mods -is [array]) 'profile must contain a mods array'
Assert-MIR5PrototypeCapture (@($profileDefinition.mods | Where-Object { [string]$_.name -ceq 'more-infinite-research' }).Count -eq 0) 'profile must omit MIR; MIRArchive is the sole explicit MIR selection'
$hasMIRArchive = -not [string]::IsNullOrWhiteSpace($MIRArchive)
$activeModsObserver = $ActiveModsObserver.Trim()
Assert-MIR5PrototypeCapture ($hasMIRArchive -eq (-not [string]::IsNullOrWhiteSpace($ExpectedMIRArchiveSha256))) 'MIRArchive and ExpectedMIRArchiveSha256 must be supplied together'
Assert-MIR5PrototypeCapture (-not $StageExternalMIRArchive -or ($IsLinux -and $hasMIRArchive -and $LinuxStoragePlanPath -and $LinuxStoragePlanSha256)) 'external MIR staging requires Linux, an exact archive and a bound storage plan'

# LibraryActivation receives only generic immutable-input primitives. The
# existing direct-library and governed-resource modules remain the host.
$identityModule = New-Module -Name MIR5PrototypeCaptureImmutableInputs -ArgumentList (Join-Path $repo 'tools/lib/validation/ImmutableInputStaging.ps1') -ScriptBlock {
  param($Path)
  . $Path
  Export-ModuleMember -Function Get-MIRImmutableInputSha256, Get-MIRImmutableInputFileIdentity, Assert-MIRCheckoutHardLinkBoundary
}
Import-Module $identityModule -Force
. (Join-Path $repo 'tools/lib/validation/DirectLibraryStartupMeasurement.ps1')

$captureSettings = Get-MIR5PrototypeCaptureSettingsArguments -ProfileDefinition $profileDefinition -Path $SettingsPath -ExpectedSha256 $ExpectedSettingsSha256
$baseRows = @(Read-MIRDirectLibraryStartupProfile -Path $profileInput)
$mir = if ($hasMIRArchive) { Get-MIR5PrototypeCaptureMIRArchive -Archive $MIRArchive -Library $library -ExpectedSha256 $ExpectedMIRArchiveSha256 -EngineLine $engineLine -External:$StageExternalMIRArchive } else { $null }
$engineIdentity = Get-MIRDirectLibraryStartupEngineIdentity -FactorioBin $engine -EngineDataDirectory $engineData
$preflightMir = if (-not $StageExternalMIRArchive) { $mir }
$archiveHashes = Get-MIRDirectLibraryStartupArchiveHashes -LibraryDirectory $library -EngineDataDirectory $engineData -BaseRows $baseRows -MirArchive $preflightMir -ValidateDependencies:(-not $StageExternalMIRArchive)
Assert-MIRDirectLibraryStartupDeclaredInputs -ProfileDefinition $profileDefinition -EngineIdentity $engineIdentity -ArchiveHashes $archiveHashes -ErrorPrefix 'mir5-prototype-capture'

$buildTmp = Join-Path $repo 'build/tmp'
$output = [IO.Path]::GetFullPath($OutputRoot)
Assert-MIR5PrototypeCapture (Test-MIR5PrototypeCaptureContainedPath -Root $buildTmp -Path $output) 'OutputRoot must be a new directory beneath build/tmp'
if($ValidateOnly){
  # Use the actual capture selection, not a separately reconstructed caller
  # preflight. For external staging the full dependency/lease validation still
  # belongs to execution, and no native process or output is created here.
  Assert-MIR5PrototypeCapture (-not(Test-Path -LiteralPath $output) -or
    ((Test-Path -LiteralPath $output -PathType Container) -and @(Get-ChildItem -LiteralPath $output -Force).Count-eq0)) 'OutputRoot must be empty'
  $storageObservation=$null
  if($LinuxStoragePlanPath -or $LinuxStoragePlanSha256){
    $storage=Read-MIRLinuxWriteStorage -Path $LinuxStoragePlanPath -Sha256 $LinuxStoragePlanSha256 -ControlRoot $output -LibraryRoot $library -MaxNewOutputBytes ([int64]$MaxNewOutputMiB*1MB)
    $storageObservation=Get-MIRLinuxWriteStorageObservation -Storage $storage
  }
  return [pscustomobject][ordered]@{kind='MIR5PrototypeCapturePreflightV1';status='validated-selection-only';engine=$engineIdentity;
    profile_sha256=Get-MIR5PrototypeCaptureSha256 $profileInput;settings=$captureSettings;mir_archive=$mir;archive_sha256=$archiveHashes;
    external_staging=[bool]$StageExternalMIRArchive;storage=$storageObservation;native_processes=0;release_qualification=$false}
}
# Startup needs the current checkpoint and a small advisory sample. A full
# branch custody audit is separate from this already-pinned native execution.
& (Join-Path $repo 'tools/commands/workspace/Test-MIRDevelopmentHealth.ps1') -Mode Hook -MaxWorktrees 2 -MaxBranches 4 -MaxScanSeconds 2 -MaxEntriesPerRoot 500 | Out-Host

$resources = $null
$activation = $null
$archiveLease = $null
$factorioLog = $null
$pendingFailure = $null
$record = [ordered]@{
  schema=1;kind='MIR5PrototypeCaptureV1';status='prepared';endpoint_class='factorio-data-stage-dump-only'
  claims=[ordered]@{gameplay=$false;menu=$false;save=$false;release_qualification=$false}
  source_head=[string](& git -C $repo rev-parse HEAD)
  harness=[ordered]@{
    path=[IO.Path]::GetRelativePath($repo,$PSCommandPath).Replace('\','/')
    sha256=Get-MIR5PrototypeCaptureSha256 $PSCommandPath
    direct_library_startup_measurement_sha256=Get-MIR5PrototypeCaptureSha256 (Join-Path $repo 'tools/lib/validation/DirectLibraryStartupMeasurement.ps1')
    native_probe_resources_sha256=Get-MIR5PrototypeCaptureSha256 (Join-Path $repo 'tools/lib/validation/NativeProbeResources.ps1')
    library_activation_sha256=Get-MIR5PrototypeCaptureSha256 (Join-Path $repo 'tools/lib/compatibility/LibraryActivation.ps1')
  }
  engine=[ordered]@{path=$engineIdentity.path;sha256=$engineIdentity.sha256;base_version=$engineIdentity.base_version;factorio_version=$engineLine}
  headless_requested=[bool]$Headless
  profile_input=[ordered]@{path=$profileInput;sha256=Get-MIR5PrototypeCaptureSha256 $profileInput}
  settings=[ordered]@{mode=$captureSettings.SettingsMode;path=$captureSettings.SettingsPath;sha256=$captureSettings.SettingsSha256;bytes=$captureSettings.SettingsBytes}
  mir_archive=$mir
  active_mods_observer=$null
  budget=[ordered]@{timeout_seconds=$TimeoutSeconds;expected_peak_memory_mib=$ExpectedPeakMemoryMiB;max_new_output_mib=$MaxNewOutputMiB}
  native_qualification=$false
}

try {
  [GC]::Collect(); [GC]::WaitForPendingFinalizers(); [GC]::Collect()
  $storageArguments = @{}
  if ($LinuxStoragePlanPath -or $LinuxStoragePlanSha256) {
    $storageArguments = @{
      LinuxStoragePlanPath=$LinuxStoragePlanPath
      LinuxStoragePlanSha256=$LinuxStoragePlanSha256
      LibraryRoot=$library
    }
  } else {
    $record.initial_admission_wait = Wait-MIRDirectLibraryStartupAdmission -Policy ([pscustomobject]@{minimum_free_ram_gib=4}) -WorkRoot $output -EstimatedPeakBytes ([int64]$MaxNewOutputMiB*1MB) -ExpectedPeakMemoryBytes ([int64]$ExpectedPeakMemoryMiB*1MB) -AdmissionWaitSeconds $AdmissionWaitSeconds -Phase 'prototype-capture-initial'
  }
  $resources = New-MIRNativeProbeResourceContext -RepoRoot $repo -OutputRoot $output -ExpectedPeakMemoryMiB $ExpectedPeakMemoryMiB -MaxNewOutputMiB $MaxNewOutputMiB -UseExactOutputRoot @storageArguments
  $launchStorageArguments = @{}
  if ($storageArguments.Count) {
    $record.linux_write_storage = $resources.policy.linux_write_storage
    $record.linux_write_storage_helper_sha256 = Get-MIR5PrototypeCaptureSha256 (Join-Path $repo 'tools/lib/validation/LinuxWriteStorage.ps1')
    $launchStorageArguments.WriteStoragePolicy = $resources.policy
  }
  $run = $resources.root
  # Also retain a failure receipt if staging or exact dependency validation
  # refuses before the normal write-data tree is needed.
  $null = [IO.Directory]::CreateDirectory($run)
  if ($StageExternalMIRArchive) {
    # The existing staged lease owns the direct-library rename and recovery.
    # Copy only the immutable candidate into admitted control scratch; never
    # use a hardlink or move the frozen original across the checkout boundary.
    $archiveLeasePath = Join-Path $repo 'tools/lib/compatibility/NativeArchiveLease.ps1'
    . $archiveLeasePath
    $record.harness.native_archive_lease_sha256 = Get-MIR5PrototypeCaptureSha256 $archiveLeasePath
    $record.external_mir_archive = $mir
    $size = (Get-Item -LiteralPath $mir.path).Length
    $record.external_archive_storage_before_copy = Get-MIRLinuxWriteStorageObservation -Storage $resources.policy.linux_write_storage
    Assert-MIR5PrototypeCaptureExternalStagingAllowance -Observation $record.external_archive_storage_before_copy -ArchiveBytes $size
    $stage = Join-Path $output 'archive-lease'
    $null = [IO.Directory]::CreateDirectory($stage)
    $name = [IO.Path]::GetFileName($mir.path)
    $staged = Join-Path $stage $name
    [IO.File]::Copy($mir.path,$staged,$false)
    $archiveLease = Start-MIRNativeArchiveLease -LibraryDirectory $library -OutputRoot $stage -ArchiveSources @(@{file_name=$name;source_path=$staged;sha256=$mir.sha256}) -MoveStagedArchives
    $record.external_archive_storage_after_lease = Get-MIRLinuxWriteStorageObservation -Storage $resources.policy.linux_write_storage
    $mir = Get-MIR5PrototypeCaptureMIRArchive -Archive (Join-Path $library $name) -Library $library -ExpectedSha256 $ExpectedMIRArchiveSha256 -EngineLine $engineLine
    $record.mir_archive = $mir
    $archiveHashes = Get-MIRDirectLibraryStartupArchiveHashes -LibraryDirectory $library -EngineDataDirectory $engineData -BaseRows $baseRows -MirArchive $mir -ValidateDependencies
    Assert-MIRDirectLibraryStartupDeclaredInputs -ProfileDefinition $profileDefinition -EngineIdentity $engineIdentity -ArchiveHashes $archiveHashes -ErrorPrefix 'mir5-prototype-capture'
  }
  $writeData = Join-Path $run 'write-data'
  $factorioLog = Join-Path $writeData 'factorio-current.log'
  $dumpRoot = Join-Path $writeData 'script-output'
  # F200 writes its settings dump before creating this parent directory.
  [IO.Directory]::CreateDirectory($dumpRoot) | Out-Null
  $selection = Join-Path $run 'selection.json'
  Write-MIRDirectLibraryStartupProfile -Path $selection -BaseRows $baseRows -MirArchive $mir
  $config = Join-Path $run 'config.ini'
  New-MIRDirectLibraryStartupConfig -Path $config -EngineDataDirectory $engineData -WriteDataDirectory $writeData
  $activationArguments = @{LibraryDirectory=$library;EngineDataDirectory=$engineData;ProfilePath=$selection;ArchiveHashes=$archiveHashes;SettingsMode=$captureSettings.SettingsMode}
  if ($null -ne $archiveLease) { $activationArguments.LibraryLock = $archiveLease.library_lock }
  if ($captureSettings.SettingsMode -ceq 'File') {
    $activationArguments.SettingsPath = $captureSettings.SettingsPath
    $activationArguments.SettingsSha256 = $captureSettings.SettingsSha256
  }
  $activation = Start-MIRLibraryActivation @activationArguments
  Add-MIRNativeProbeLibraryActivation -Context $resources -Activation $activation
  $record.generated_selection = [ordered]@{
    path=[IO.Path]::GetRelativePath($run,$selection).Replace('\','/')
    sha256=Get-MIR5PrototypeCaptureSha256 $selection
    mods=(Get-Content -LiteralPath $selection -Raw | ConvertFrom-Json -AsHashtable).mods
  }
  $record.selected_archives = @($activation.selected | ForEach-Object {
    [ordered]@{name=[string]$_.name;version=[string]$_.version;builtin=[bool]$_.builtin;path=[string]$_.path;sha256=[string]$_.sha256}
  } | Sort-Object name,version)
  if (-not [string]::IsNullOrWhiteSpace($activeModsObserver)) {
    $observerRows = @($activation.selected | Where-Object { [string]$_.name -ceq $activeModsObserver })
    Assert-MIR5PrototypeCapture ($observerRows.Count -eq 1) 'ActiveModsObserver must be selected exactly once'
    $observer = $observerRows[0]
    Assert-MIR5PrototypeCapture (-not [bool]$observer.builtin -and [string]$observer.sha256 -match '^[A-Fa-f0-9]{64}$') 'ActiveModsObserver must be a hash-bound archive'
    $record.active_mods_observer = [ordered]@{
      name=[string]$observer.name
      version=[string]$observer.version
      archive=[IO.Path]::GetFileName([string]$observer.path)
      sha256=[string]$observer.sha256
    }
  }

  $arguments = @(Get-MIR5PrototypeCaptureArguments -ConfigPath $config -LibraryDirectory $activation.library -Headless:$Headless)
  $record.arguments = $arguments
  Assert-MIRLibraryLaunch -Activation $activation -FactorioBin $engine -Arguments $arguments -RequireLoadedSelection -ActiveModsObserver $activeModsObserver @launchStorageArguments
  $native = Invoke-MIRNativeProbeFactorioProcess -Context $resources -FilePath $engine -Arguments $arguments -TimeoutSeconds $TimeoutSeconds -AdmissionWaitSeconds $AdmissionWaitSeconds -AdmissionPhase 'prototype-capture-engine'
  $record.process = $native.result
  Assert-MIR5PrototypeCapture ([bool]$native.result.passed -and -not [bool]$native.result.timed_out -and [int]$native.result.exit_code -eq 0) 'Factorio dump process must exit naturally with code zero'

  Assert-MIR5PrototypeCapture (Test-Path -LiteralPath $factorioLog -PathType Leaf) 'Factorio did not produce factorio-current.log'
  Assert-MIR5PrototypeCaptureNoFatalDiagnostic -Path $factorioLog -Kind 'Factorio'
  foreach ($diagnostic in @($native.stdout,$native.stderr,(Join-Path $run 'process-1.stdout.txt'),(Join-Path $run 'process-1.stderr.txt')) | Select-Object -Unique) {
    if ($null -ne $diagnostic -and -not [string]::IsNullOrWhiteSpace([string]$diagnostic)) {
      Assert-MIR5PrototypeCaptureNoFatalDiagnostic -Path ([string]$diagnostic) -Kind 'process'
    }
  }

  $record.loaded_selection = Assert-MIRLibraryLoadedSelection -Activation $activation -LogPath $factorioLog -LatestInvocation -ActiveModsObserver $activeModsObserver
  Assert-MIR5PrototypeCapture (Test-Path -LiteralPath $dumpRoot -PathType Container) 'Factorio dump script-output directory is absent'
  $jsonDumps = @(Get-ChildItem -LiteralPath $dumpRoot -File -Filter '*.json')
  $unexpected = @($jsonDumps | Where-Object { $_.Name -cnotin @('data-raw-dump.json','mod-settings-dump.json') })
  Assert-MIR5PrototypeCapture ($unexpected.Count -eq 0) 'Factorio produced an unexpected JSON dump'
  $dataRaw = Get-MIR5PrototypeCaptureDumpFile -Path (Join-Path $dumpRoot 'data-raw-dump.json') -OutputRoot $run
  $modSettingsPath = Join-Path $dumpRoot 'mod-settings-dump.json'
  $record.dumps = [ordered]@{
    data_raw=$dataRaw
    mod_settings=if(Test-Path -LiteralPath $modSettingsPath -PathType Leaf){Get-MIR5PrototypeCaptureDumpFile -Path $modSettingsPath -OutputRoot $run}else{$null}
  }
  $record.status = 'completed-data-stage-observation-only'
} catch {
  $record.status = 'failed'
  $record.failure = $_.Exception.Message
  $record.resource_admission = $_.Exception.Data['mir441_resource_admission']
  $pendingFailure = $_
  if ($null -ne $factorioLog -and $record.failure.StartsWith('[mir441-process-exit] ',[StringComparison]::Ordinal)) {
    try {
      $diagnostic = Get-MIR5PrototypeCaptureFailureDiagnostic -LogPath $factorioLog -OutputRoot $run
      if ($null -ne $diagnostic) { $record.native_fatal_diagnostic = $diagnostic }
    } catch {
      $record.native_fatal_diagnostic_error = $_.Exception.Message
    }
  }
} finally {
  if ($null -ne $activation -and -not $activation.closed) {
    try {$record.library_control_restoration = Complete-MIRLibraryActivation -Activation $activation}
    catch {
      $record.library_control_restoration_failure = $_.Exception.Message
      if ($null -eq $pendingFailure) {$record.status='failed';$record.failure=$_.Exception.Message;$pendingFailure=$_}
    }
  }
  $record.library_controls_restored = -not (Test-Path -LiteralPath (Join-Path $library '.mir-active-profile.json'))
  if ($null -ne $archiveLease -and -not $archiveLease.closed) {
    try { $record.external_archive_restoration = Complete-MIRNativeArchiveLease -Lease $archiveLease }
    catch {
      $record.external_archive_restoration_failure = $_.Exception.Message
      if ($null -eq $pendingFailure) {$record.status='failed';$record.failure=$_.Exception.Message;$pendingFailure=$_}
    }
  }
  if ($null -ne $resources) {
    $record.process_runs = @($resources.runs.ToArray())
    try {Write-MIRNativeProbeResult -Context $resources -Record $record}
    catch {
      if ($null -eq $pendingFailure) {$record.status='failed';$record.failure=$_.Exception.Message;$pendingFailure=$_}
    }
  }
}
if ($null -ne $pendingFailure) { throw $pendingFailure }
[pscustomobject]$record
