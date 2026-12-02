[CmdletBinding()]
param(
  [switch]$PlanOnly,
  [switch]$Preflight,
  [switch]$Execute,
  [switch]$HostSwapSelfTest,
  [switch]$RepeatabilityDiagnostic,
  [string]$FactorioBin = '',
  [ValidatePattern('^[A-Fa-f0-9]{64}$')][string]$ExpectedFactorioSha256 = '',
  [ValidatePattern('^2[.](?:0|1)[.]\d+$')][string]$ExpectedEngineVersion = '2.1.23',
  [ValidatePattern('^2[.](?:0|1)$')][string]$ExpectedFactorioLine = '2.1',
  [string]$ArchiveLibrary = '',
  [string]$ProfilePath = '',
  [ValidatePattern('^[A-Fa-f0-9]{64}$')][string]$ExpectedProfileSha256 = '',
  [string]$PublishedArchive = '',
  [ValidatePattern('^[A-Fa-f0-9]{64}$')][string]$ExpectedPublishedSha256 = '',
  [string]$ReplayArchive = '',
  [ValidatePattern('^[A-Fa-f0-9]{64}$')][string]$ExpectedReplaySha256 = '',
  [string]$CandidateArchive = '',
  [ValidatePattern('^[A-Fa-f0-9]{64}$')][string]$ExpectedCandidateSha256 = '',
  [string]$OrdinaryPlayerConfigPath = '',
  [ValidatePattern('^[A-Fa-f0-9]{64}$')][string]$ExpectedOrdinaryPlayerConfigSha256 = '',
  [string]$PlayerDataPath = '',
  [ValidatePattern('^[A-Fa-f0-9]{64}$')][string]$ExpectedPlayerDataSha256 = '',
  [string]$LinuxObserverPath = '',
  [ValidatePattern('^[A-Fa-f0-9]{64}$')][string]$ExpectedLinuxObserverSha256 = '',
  [string]$LinuxStoragePlanPath = '',
  [ValidatePattern('^[A-Fa-f0-9]{64}$')][string]$LinuxStoragePlanSha256 = '',
  [string]$OutputRoot = '',
  [string]$ActiveModsObserver = '',
  [ValidateRange(1,300)][int]$TimeoutSeconds = 300,
  [ValidateRange(1,10240)][int]$ExpectedPeakMemoryMiB = 2048,
  [ValidateRange(1,8192)][int]$MaxNewOutputMiB = 512,
  [ValidateSet(8,64)][int]$CounterbalancedBlocks = 8,
  [ValidateRange(0,300)][int]$AdmissionWaitSeconds = 0,
  [ValidateRange(0,5000)][int]$LibraryIdleWaitMilliseconds = 5000,
  [double]$AaAbsoluteToleranceSeconds = 0,
  [double]$AaRelativeTolerancePercent = 0,
  [double]$ControlRegressionToleranceSeconds = 0,
  [double]$MinimumMirAddedTimeReductionPercent = 0,
  [AllowNull()][IO.FileStream]$LibraryLock = $null
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$activeModsObserver = $ActiveModsObserver.Trim()

function Get-MIR5MenuComparisonPolicy {
  $numeric = [ordered]@{
    aa_absolute_tolerance_seconds = [double]$AaAbsoluteToleranceSeconds
    aa_relative_tolerance_percent = [double]$AaRelativeTolerancePercent
    control_regression_tolerance_seconds = [double]$ControlRegressionToleranceSeconds
    minimum_mir_added_time_reduction_percent = [double]$MinimumMirAddedTimeReductionPercent
  }
  $declared = $true
  foreach($value in @($numeric.Values)) {
    if([double]::IsNaN([double]$value) -or [double]::IsInfinity([double]$value) -or [double]$value -le 0) {
      $declared = $false
      break
    }
  }
  if($numeric.minimum_mir_added_time_reduction_percent -lt 50 -or $numeric.minimum_mir_added_time_reduction_percent -gt 100) {
    $declared = $false
  }
  [pscustomobject][ordered]@{
    status = $(if($declared) {'declared-before-execution'} else {'required-before-execution'})
    same_version_aa_pilot = [ordered]@{
      arm = 'published-4.7'
      observations = 2
      absolute_tolerance_seconds = $numeric.aa_absolute_tolerance_seconds
      relative_tolerance_percent = $numeric.aa_relative_tolerance_percent
    }
    control_regression_tolerance_seconds = $numeric.control_regression_tolerance_seconds
    minimum_mir_added_time_reduction_percent = $numeric.minimum_mir_added_time_reduction_percent
    primary_samples_per_arm = [int]$CounterbalancedBlocks
    counterbalanced_blocks = [int]$CounterbalancedBlocks
    extension_policy = 'none; a refusal, error, or future extension requires a separately frozen plan and does not replace a declared sample'
    interpretation = 'The runner records raw observations only. A separately reviewed analysis applies these declared tolerances and never treats a non-significant result as equivalence.'
  }
}

function Add-MIR5MenuComparisonPolicyRequirements {
  param([Parameter(Mandatory)][AllowEmptyCollection()][Collections.Generic.List[object]]$Missing,[Parameter(Mandatory)]$Policy)
  $requirements = @(
    @('AaAbsoluteToleranceSeconds', [double]$Policy.same_version_aa_pilot.absolute_tolerance_seconds, 'positive-seconds-required'),
    @('AaRelativeTolerancePercent', [double]$Policy.same_version_aa_pilot.relative_tolerance_percent, 'positive-percent-required'),
    @('ControlRegressionToleranceSeconds', [double]$Policy.control_regression_tolerance_seconds, 'positive-seconds-required'),
    @('MinimumMirAddedTimeReductionPercent', [double]$Policy.minimum_mir_added_time_reduction_percent, 'at-least-50-and-at-most-100-percent-required')
  )
  foreach($requirement in $requirements) {
    $value = [double]$requirement[1]
    $valid = -not([double]::IsNaN($value) -or [double]::IsInfinity($value)) -and $value -gt 0
    if($requirement[0] -ceq 'MinimumMirAddedTimeReductionPercent') {
      $valid = $valid -and $value -ge 50 -and $value -le 100
    }
    if(-not $valid) {
      $Missing.Add([ordered]@{name=[string]$requirement[0];reason=[string]$requirement[2]})
    }
  }
}

function New-MIR5MenuComparisonPlan {
  $specifications = [Collections.Generic.List[object]]::new()
  foreach($arm in @('control-without-mir', 'published-4.7', 'replay', 'candidate-mir5')) {
    $specifications.Add([ordered]@{phase='warmup';arm=$arm;block=0;position=$specifications.Count+1})
  }
  $specifications.Add([ordered]@{phase='aa-pilot';arm='published-4.7';block=0;position=1})
  $specifications.Add([ordered]@{phase='aa-pilot';arm='published-4.7';block=0;position=2})
  # Repeat only this fixed four-row Latin cycle. With the default eight blocks
  # it produces the exact two-cycle R23 schedule; 64 blocks is sixteen cycles.
  $latinCycle = @(
    @('control-without-mir', 'published-4.7', 'replay', 'candidate-mir5'),
    @('published-4.7', 'replay', 'candidate-mir5', 'control-without-mir'),
    @('replay', 'candidate-mir5', 'control-without-mir', 'published-4.7'),
    @('candidate-mir5', 'control-without-mir', 'published-4.7', 'replay')
  )
  for($block = 1; $block -le $CounterbalancedBlocks; $block++) {
    $rotation = $latinCycle[($block - 1) % $latinCycle.Count]
    for($index = 0; $index -lt $rotation.Count; $index++) {
      $specifications.Add([ordered]@{phase='counterbalanced-comparison';arm=$rotation[$index];block=$block;position=$index+1})
    }
  }
  $rows = [Collections.Generic.List[object]]::new()
  $ordinal = 0
  foreach($specification in $specifications) {
    $ordinal++
    $rows.Add([ordered]@{
      ordinal = $ordinal
      phase = [string]$specification.phase
      arm = [string]$specification.arm
      block = [int]$specification.block
      position = [int]$specification.position
      label = ('{0:D2}-{1}-{2}' -f $ordinal, ([string]$specification.phase).ToLowerInvariant().Replace('/', '-').Replace(' ', '-'), [string]$specification.arm)
    })
  }
  return @($rows)
}

function New-MIR5MenuRepeatabilityDiagnosticPlan {
  $rows = [Collections.Generic.List[object]]::new()
  $rows.Add([ordered]@{
    ordinal = 1
    phase = 'repeatability-warmup'
    arm = 'published-4.7'
    block = 0
    position = 1
    label = '01-repeatability-warmup-published-4.7'
  })
  for($position = 1; $position -le 4; $position++) {
    $ordinal = $position + 1
    $rows.Add([ordered]@{
      ordinal = $ordinal
      phase = 'repeatability-observation'
      arm = 'published-4.7'
      block = 1
      position = $position
      label = ('{0:D2}-repeatability-observation-published-4.7' -f $ordinal)
    })
  }
  return @($rows)
}

function New-MIR5MenuComparisonPlanRecord {
  param([switch]$RepeatabilityDiagnostic)
  if($RepeatabilityDiagnostic) {
    $plan = @(New-MIR5MenuRepeatabilityDiagnosticPlan)
    $policy = Get-MIR5MenuComparisonPolicy
    $policy.PSObject.Properties.Remove('primary_samples_per_arm')
    $policy.PSObject.Properties.Remove('counterbalanced_blocks')
    $policy | Add-Member -NotePropertyName diagnostic_pair_count -NotePropertyValue 2
    $policy.interpretation = 'Report the fixed adjacent observation pairs1/2 and3/4 without selecting or extending samples. The retained comparison tolerances are not a diagnostic acceptance or release verdict.'
    return [pscustomobject][ordered]@{
      schema = 1
      kind = 'MIR5ResponsiveMenuRepeatabilityDiagnosticPlanV1'
      status = 'planned-not-executed'
      endpoint = 'ordinary-responsive-menu'
      samples = $plan
      fixed_before_execution = $true
      tolerance_policy = $policy
      diagnostic = [ordered]@{
        mode = 'published-only-repeatability'
        warmup_samples = 1
        observation_samples = 4
        comparison = $false
        release_qualification = $false
      }
      claims = [ordered]@{
        native_execution = $false
        performance_measurement = $false
        performance_comparison = $false
        release_qualification = $false
      }
      limitations = @(
        'This fixed five-launch published-only diagnostic is not a complete cohort, analyzer input, acceptance comparison, or release result.',
        'Execution still requires the declared frozen tolerance policy, a real credential-free engine-prepared player-data seed, and a root-owned exclusive native window.'
      )
    }
  }
  $plan = @(New-MIR5MenuComparisonPlan)
  $policy = Get-MIR5MenuComparisonPolicy
  [pscustomobject][ordered]@{
    schema = 1
    kind = 'MIR5ResponsiveMenuComparisonPlanV1'
    status = 'planned-not-executed'
    endpoint = 'ordinary-responsive-menu'
    samples = $plan
    fixed_before_execution = $true
    tolerance_policy = $policy
    claims = [ordered]@{
      native_execution = $false
      performance_measurement = $false
      performance_comparison = $false
      release_qualification = $false
    }
    limitations = @(
      'The plan is a private complete-candidate comparison design, not a performance result.',
      'Execution refuses an unspecified tolerance policy; a real credential-free engine-prepared player-data seed and a root-owned exclusive native window are also required.'
    )
  }
}

function Test-MIR5MenuRequiredInput {
  param([string]$Name, [string]$Path, [string]$Hash, [Collections.Generic.List[object]]$Missing)
  if([string]::IsNullOrWhiteSpace($Path)) {
    $Missing.Add([ordered]@{name=$Name; reason='path-required'})
    return
  }
  if(-not(Test-Path -LiteralPath $Path -PathType Leaf)) {
    $Missing.Add([ordered]@{name=$Name; reason='file-missing'; path=$Path})
  }
  if([string]::IsNullOrWhiteSpace($Hash) -or $Hash -cnotmatch '^[A-Fa-f0-9]{64}$') {
    $Missing.Add([ordered]@{name=$Name; reason='sha256-required'})
  }
}

function Get-MIR5MenuPreflight {
  $missing = [Collections.Generic.List[object]]::new()
  Test-MIR5MenuRequiredInput -Name 'FactorioBin' -Path $FactorioBin -Hash $ExpectedFactorioSha256 -Missing $missing
  if([string]::IsNullOrWhiteSpace($ArchiveLibrary) -or -not(Test-Path -LiteralPath $ArchiveLibrary -PathType Container)) {
    $missing.Add([ordered]@{name='ArchiveLibrary'; reason='directory-required'; path=$ArchiveLibrary})
  }
  Test-MIR5MenuRequiredInput -Name 'ProfilePath' -Path $ProfilePath -Hash $ExpectedProfileSha256 -Missing $missing
  Test-MIR5MenuRequiredInput -Name 'PublishedArchive' -Path $PublishedArchive -Hash $ExpectedPublishedSha256 -Missing $missing
  if(-not $RepeatabilityDiagnostic) {
    Test-MIR5MenuRequiredInput -Name 'ReplayArchive' -Path $ReplayArchive -Hash $ExpectedReplaySha256 -Missing $missing
    Test-MIR5MenuRequiredInput -Name 'CandidateArchive' -Path $CandidateArchive -Hash $ExpectedCandidateSha256 -Missing $missing
  }
  Test-MIR5MenuRequiredInput -Name 'OrdinaryPlayerConfigPath' -Path $OrdinaryPlayerConfigPath -Hash $ExpectedOrdinaryPlayerConfigSha256 -Missing $missing
  if([string]::IsNullOrWhiteSpace($PlayerDataPath)) {
    $missing.Add([ordered]@{
      name = 'PlayerDataPath'
      reason = 'actual-credential-free-engine-prepared-player-data-required'
      expected_engine_version = $ExpectedEngineVersion
    })
  } else {
    Test-MIR5MenuRequiredInput -Name 'PlayerDataPath' -Path $PlayerDataPath -Hash $ExpectedPlayerDataSha256 -Missing $missing
  }
  if(($IsLinux -and $Execute) -or $LinuxObserverPath -or $ExpectedLinuxObserverSha256){
    Test-MIR5MenuRequiredInput -Name 'LinuxObserverPath' -Path $LinuxObserverPath -Hash $ExpectedLinuxObserverSha256 -Missing $missing
    if(-not $IsLinux){$missing.Add([ordered]@{name='LinuxObserverPath';reason='linux-execution-required'})}
  }
  if($LinuxStoragePlanPath -or $LinuxStoragePlanSha256){
    Test-MIR5MenuRequiredInput -Name 'LinuxStoragePlanPath' -Path $LinuxStoragePlanPath -Hash $LinuxStoragePlanSha256 -Missing $missing
    if(-not $IsLinux){$missing.Add([ordered]@{name='LinuxStoragePlanPath';reason='linux-execution-required'})}
  }
  if([string]::IsNullOrWhiteSpace($OutputRoot)) {
    $missing.Add([ordered]@{name='OutputRoot'; reason='path-required'})
  }
  if(-not $ExpectedEngineVersion.StartsWith($ExpectedFactorioLine + '.', [StringComparison]::Ordinal)) {
    $missing.Add([ordered]@{name='ExpectedFactorioLine'; reason='must-match-expected-engine-family'; expected_engine_version=$ExpectedEngineVersion})
  }
  $policy = Get-MIR5MenuComparisonPolicy
  Add-MIR5MenuComparisonPolicyRequirements -Missing $missing -Policy $policy
  $planRecord = New-MIR5MenuComparisonPlanRecord -RepeatabilityDiagnostic:$RepeatabilityDiagnostic
  [pscustomobject][ordered]@{
    schema = 1
    kind = $(if($RepeatabilityDiagnostic) {'MIR5ResponsiveMenuRepeatabilityDiagnosticPreflightV1'} else {'MIR5ResponsiveMenuComparisonPreflightV1'})
    status = $(if($missing.Count) {'blocked-prerequisites'} else {'inputs-present-not-executed'})
    required_engine_version = $ExpectedEngineVersion
    required_factorio_line = $ExpectedFactorioLine
    tolerance_policy = $planRecord.tolerance_policy
    missing = @($missing)
    plan = @($planRecord.samples)
    claims = [ordered]@{native_execution=$false; performance_measurement=$false; performance_comparison=$false; release_qualification=$false}
  }
}

$repo = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
. (Join-Path $repo 'tools/lib/validation/ImmutableInputStaging.ps1')
. (Join-Path $repo 'tools/lib/validation/DirectLibraryStartupMeasurement.ps1')
if ($IsLinux) { . (Join-Path $repo 'tools/lib/compatibility/NativeArchiveLease.ps1') }

function Assert-MIR5MenuComparison {
  param([bool]$Condition, [string]$Code)
  if(-not $Condition) { throw "[mir5-menu-$Code]" }
}

function Assert-MIR5MenuSha256 {
  param([string]$Path, [string]$Expected, [string]$Code)
  $actual = Get-MIRImmutableInputSha256 -Path $Path
  Assert-MIR5MenuComparison ($actual -ceq $Expected.ToUpperInvariant()) $Code
  return $actual
}

function Read-MIR5MenuArchive {
  param([string]$Path, [string]$ExpectedSha256, [string]$Code)
  $resolved = (Resolve-Path -LiteralPath $Path).Path
  Assert-MIRLibraryPath $resolved
  $item = Get-Item -LiteralPath $resolved
  Assert-MIR5MenuComparison (-not $item.PSIsContainer -and $item.Length -gt 0 -and $item.Length -le 2GB) "$Code-size"
  $sha256 = Assert-MIR5MenuSha256 -Path $resolved -Expected $ExpectedSha256 -Code "$Code-sha256"
  $zip = [IO.Compression.ZipFile]::OpenRead($resolved)
  try {
    $entries = @($zip.Entries | Where-Object {$_.FullName -match '^[^/]+/info[.]json$'})
    Assert-MIR5MenuComparison ($entries.Count -eq 1 -and $entries[0].Length -gt 0 -and $entries[0].Length -le 64KB) "$Code-info"
    $reader = [IO.StreamReader]::new($entries[0].Open())
    try { $info = $reader.ReadToEnd() | ConvertFrom-Json -AsHashtable } finally { $reader.Dispose() }
  } finally { $zip.Dispose() }
  $root = $entries[0].FullName.Substring(0, $entries[0].FullName.Length - '/info.json'.Length)
  Assert-MIR5MenuComparison ([string]$info.name -ceq 'more-infinite-research') "$Code-name"
  Assert-MIR5MenuComparison ([string]$info.version -match '^\d+[.]\d+[.]\d+$') "$Code-version"
  Assert-MIR5MenuComparison ([IO.Path]::GetFileName($resolved) -ceq ('more-infinite-research_' + [string]$info.version + '.zip')) "$Code-filename"
  Assert-MIR5MenuComparison ($root -ceq ([string]$info.name + '_' + [string]$info.version)) "$Code-root"
  [pscustomobject][ordered]@{path=$resolved;sha256=$sha256;name=[string]$info.name;version=[string]$info.version;root=$root;factorio_version=[string]$info.factorio_version;bytes=[int64]$item.Length}
}

function Enter-MIR5MenuLibrarySwapLock {
  param([string]$LibraryDirectory, [int]$WaitMilliseconds, [AllowNull()][IO.FileStream]$LibraryLock)
  Assert-MIRLibraryIdle -WaitMilliseconds $WaitMilliseconds
  $library = (Resolve-Path -LiteralPath $LibraryDirectory).Path
  Assert-MIRLibraryPath $library
  $journal = Join-Path $library '.mir-active-profile.json'
  Assert-MIR5MenuComparison (-not(Test-Path -LiteralPath $journal)) 'library-active-profile'
  $lockPath = Join-Path $library '.mir-library.lock'
  if(Test-Path -LiteralPath $lockPath) { Assert-MIRLibraryPath $lockPath }
  if($null -eq $LibraryLock) {
    try { $lock = [IO.File]::Open($lockPath, [IO.FileMode]::OpenOrCreate, [IO.FileAccess]::ReadWrite, [IO.FileShare]::None) }
    catch { throw '[mir5-menu-library-busy]' }
  } else {
    Assert-MIRBorrowedLibraryLock -Lock $LibraryLock -LockPath $lockPath
    $lock = $LibraryLock
  }
  try {
    Assert-MIRLibraryIdle -WaitMilliseconds $WaitMilliseconds
    Assert-MIR5MenuComparison (-not(Test-Path -LiteralPath $journal)) 'library-active-profile'
    return $lock
  } catch {
    if($null -eq $LibraryLock) { $lock.Dispose() }
    throw
  }
}

function Test-MIR5MenuStagedReplay {
  param([string]$LibraryDirectory, [AllowNull()][IO.FileStream]$LibraryLock, [string]$ReplayPath)
  if (-not $IsLinux -or $null -eq $LibraryLock) { return $false }
  $journal = Join-Path $LibraryDirectory '.mir-library-preview-archive.json'
  if (-not (Test-Path -LiteralPath $journal)) { return $false }
  $lease = Get-MIRNativeArchiveLeaseRecord -Path $journal
  if (-not $lease.Contains('move_staged_archives') -or $lease.move_staged_archives -cne $true) { return $false }
  $leaseRoot = [IO.Path]::GetFullPath($lease.output_root).TrimEnd('/') + '/'
  Assert-MIR5MenuComparison ([IO.Path]::GetFullPath($ReplayPath).StartsWith($leaseRoot,[StringComparison]::Ordinal)) 'lease-replay-source'
  return $true
}

function Invoke-MIR5MenuReplaySwap {
  param(
    [string]$LibraryDirectory,
    [Parameter(Mandatory)]$Published,
    [Parameter(Mandatory)]$Replay,
    [int]$WaitMilliseconds,
    [Parameter(Mandatory)][scriptblock]$Action,
    [Parameter(Mandatory)][string]$RecordRoot,
    [AllowNull()][IO.FileStream]$LibraryLock
  )
  $library = (Resolve-Path -LiteralPath $LibraryDirectory).Path
  Assert-MIR5MenuComparison ([IO.Path]::GetDirectoryName([string]$Published.path) -ceq $library) 'published-library-location'
  Assert-MIR5MenuComparison ([IO.Path]::GetDirectoryName([string]$Replay.path) -cne $library) 'replay-source-location'
  Assert-MIR5MenuComparison ($Published.name -ceq $Replay.name -and $Published.version -ceq $Replay.version -and $Published.root -ceq $Replay.root) 'same-metadata-required'
  Assert-MIR5MenuComparison ($Published.sha256 -cne $Replay.sha256) 'replay-different-bytes-required'

  $swapId = [guid]::NewGuid().ToString('N')
  $retained = [string]$Published.path + '.mir5-menu-retained-' + $swapId
  $journalPath = Join-Path $RecordRoot ('swap-' + $swapId + '.json')
  $record = [ordered]@{
    kind = 'MIR5ResponsiveMenuArchiveSwapV1'
    status = 'prepared'
    id = $swapId
    library_archive = [string]$Published.path
    replay_source = [string]$Replay.path
    retained_library_path = $retained
    published_sha256 = [string]$Published.sha256
    replay_sha256 = [string]$Replay.sha256
    restored = $false
  }
  [IO.File]::WriteAllText($journalPath, ($record | ConvertTo-Json -Depth 12), [Text.UTF8Encoding]::new($false))

  if (Test-MIR5MenuStagedReplay -LibraryDirectory $library -LibraryLock $LibraryLock -ReplayPath $Replay.path) {
    $null = Enter-MIR5MenuLibrarySwapLock -LibraryDirectory $library -WaitMilliseconds $WaitMilliseconds -LibraryLock $LibraryLock
    $record.retained_library_path = $null
    $record.published_staging_path = $Replay.path
    try {
      $sample = Invoke-MIRNativeArchiveLeaseReplay -LibraryDirectory $library -LibraryLock $LibraryLock -Published $Published -Replay $Replay -Action $Action -WaitMilliseconds $WaitMilliseconds
      $record.status = 'restored'
      $record.restored = $true
    } catch {
      $record.status = 'lease-replay-failed'
      $record.restore_error = $_.Exception.Message
      throw
    } finally {
      [IO.File]::WriteAllText($journalPath, ($record | ConvertTo-Json -Depth 12), [Text.UTF8Encoding]::new($false))
    }
    return [pscustomobject][ordered]@{sample=$sample;swap=$record;swap_record=[IO.Path]::GetFileName($journalPath)}
  }

  $publishedMoved = $false
  $replayInstalled = $false
  $stageError = $null
  $lock = $null
  try {
    $lock = Enter-MIR5MenuLibrarySwapLock -LibraryDirectory $library -WaitMilliseconds $WaitMilliseconds -LibraryLock $LibraryLock
    Assert-MIR5MenuComparison (-not(Test-Path -LiteralPath $retained)) 'swap-retained-path'
    Assert-MIR5MenuComparison (Test-Path -LiteralPath $Published.path -PathType Leaf) 'published-missing-before-swap'
    Assert-MIR5MenuComparison (Test-Path -LiteralPath $Replay.path -PathType Leaf) 'replay-missing-before-swap'
    $null = Assert-MIR5MenuSha256 -Path $Published.path -Expected $Published.sha256 -Code 'published-before-swap'
    $null = Assert-MIR5MenuSha256 -Path $Replay.path -Expected $Replay.sha256 -Code 'replay-before-swap'
    [IO.File]::Move([string]$Published.path, $retained, $false)
    $publishedMoved = $true
    [IO.File]::Move([string]$Replay.path, [string]$Published.path, $false)
    $replayInstalled = $true
    $null = Assert-MIR5MenuSha256 -Path $Published.path -Expected $Replay.sha256 -Code 'replay-installed'
    $record.status = 'replay-installed'
    [IO.File]::WriteAllText($journalPath, ($record | ConvertTo-Json -Depth 12), [Text.UTF8Encoding]::new($false))
  } catch { $stageError = $_ }
  finally {
    if($null -ne $lock -and $null -eq $LibraryLock) { $lock.Dispose() }
  }

  $actionResult = $null
  try {
    if($null -ne $stageError) { throw $stageError }
    $actionResult = & $Action
    $record.status = 'action-completed-awaiting-restore'
  } finally {
    $restoreLock = $null
    try {
      if($publishedMoved -or $replayInstalled) {
        $restoreLock = Enter-MIR5MenuLibrarySwapLock -LibraryDirectory $library -WaitMilliseconds $WaitMilliseconds -LibraryLock $LibraryLock
        if($replayInstalled) {
          Assert-MIR5MenuComparison (Test-Path -LiteralPath $Published.path -PathType Leaf) 'replay-missing-before-restore'
          $null = Assert-MIR5MenuSha256 -Path $Published.path -Expected $Replay.sha256 -Code 'replay-before-restore'
          Assert-MIR5MenuComparison (-not(Test-Path -LiteralPath $Replay.path)) 'replay-source-occupied-before-restore'
          [IO.File]::Move([string]$Published.path, [string]$Replay.path, $false)
          $null = Assert-MIR5MenuSha256 -Path $Replay.path -Expected $Replay.sha256 -Code 'replay-restored'
        }
        if($publishedMoved) {
          Assert-MIR5MenuComparison (Test-Path -LiteralPath $retained -PathType Leaf) 'published-retained-missing'
          Assert-MIR5MenuComparison (-not(Test-Path -LiteralPath $Published.path)) 'published-destination-occupied-before-restore'
          $null = Assert-MIR5MenuSha256 -Path $retained -Expected $Published.sha256 -Code 'published-retained'
          [IO.File]::Move($retained, [string]$Published.path, $false)
          $null = Assert-MIR5MenuSha256 -Path $Published.path -Expected $Published.sha256 -Code 'published-restored'
        }
        $record.status = 'restored'
        $record.restored = $true
      } else {
        $record.status = 'not-swapped'
        $record.restored = $true
      }
    } catch {
      $record.status = 'restore-failed'
      $record.restore_error = $_.Exception.Message
      throw
    } finally {
      [IO.File]::WriteAllText($journalPath, ($record | ConvertTo-Json -Depth 12), [Text.UTF8Encoding]::new($false))
      if($null -ne $restoreLock -and $null -eq $LibraryLock) { $restoreLock.Dispose() }
    }
  }
  [pscustomobject][ordered]@{sample=$actionResult;swap=$record;swap_record=[IO.Path]::GetFileName($journalPath)}
}

function Invoke-MIR5MenuHostSwapSelfTest {
  # This is a host-only mutation control. It creates ordinary byte files under
  # this checkout's build/tmp, never launches Factorio, and deletes the exact
  # temporary root after exercising action failure and lock refusal.
  $temporaryRoot = Join-Path $repo ('build/tmp/mir5-menu-swap-host-' + [guid]::NewGuid().ToString('N'))
  [IO.Directory]::CreateDirectory($temporaryRoot) | Out-Null
  $temporaryParent = (Resolve-Path -LiteralPath (Join-Path $repo 'build/tmp')).Path
  $temporaryRoot = (Resolve-Path -LiteralPath $temporaryRoot).Path
  Assert-MIR5MenuComparison ($temporaryRoot.StartsWith($temporaryParent + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)) 'host-swap-root'

  try {
    $library = Join-Path $temporaryRoot 'library'
    $source = Join-Path $temporaryRoot 'source'
    $records = Join-Path $temporaryRoot 'records'
    [IO.Directory]::CreateDirectory($library) | Out-Null
    [IO.Directory]::CreateDirectory($source) | Out-Null
    [IO.Directory]::CreateDirectory($records) | Out-Null
    $publishedPath = Join-Path $library 'more-infinite-research_4.7.21000.zip'
    $replayPath = Join-Path $source 'more-infinite-research_4.7.21000.zip'
    [IO.File]::WriteAllText($publishedPath, 'published-bytes', [Text.UTF8Encoding]::new($false))
    [IO.File]::WriteAllText($replayPath, 'replay-bytes', [Text.UTF8Encoding]::new($false))
    $published = [pscustomobject]@{path=$publishedPath;name='more-infinite-research';version='4.7.21000';root='more-infinite-research_4.7.21000';sha256=(Get-MIRImmutableInputSha256 -Path $publishedPath)}
    $replay = [pscustomobject]@{path=$replayPath;name='more-infinite-research';version='4.7.21000';root='more-infinite-research_4.7.21000';sha256=(Get-MIRImmutableInputSha256 -Path $replayPath)}

    $governedActor = Get-Command -Name Invoke-MIRDirectLibraryResponsiveMenuSample -CommandType Function -ErrorAction Stop
    $closedActorName = { [string]$governedActor.Name }.GetNewClosure()
    Assert-MIR5MenuComparison ((& $closedActorName) -ceq 'Invoke-MIRDirectLibraryResponsiveMenuSample') 'host-governed-actor-closure'

    $actionFailureObserved = $false
    try {
      $action = {
        if([IO.File]::ReadAllText($publishedPath) -cne 'replay-bytes') {
          throw '[mir5-menu-host-action-replay-not-visible]'
        }
        throw '[mir5-menu-host-action-failure]'
      }.GetNewClosure()
      $null = Invoke-MIR5MenuReplaySwap -LibraryDirectory $library -Published $published -Replay $replay -WaitMilliseconds 0 -Action $action -RecordRoot $records
    } catch {
      if($_.Exception.Message -notmatch 'host-action-failure') { throw }
      $actionFailureObserved = $true
    }
    Assert-MIR5MenuComparison $actionFailureObserved 'host-action-failure-not-observed'
    Assert-MIR5MenuComparison ((Get-MIRImmutableInputSha256 -Path $publishedPath) -ceq $published.sha256) 'host-published-not-restored'
    Assert-MIR5MenuComparison ((Get-MIRImmutableInputSha256 -Path $replayPath) -ceq $replay.sha256) 'host-replay-not-restored'
    Assert-MIR5MenuComparison (@(Get-ChildItem -LiteralPath $library -Filter '*.mir5-menu-retained-*' -File).Count -eq 0) 'host-retained-left-behind'
    $actionJournal = @(Get-ChildItem -LiteralPath $records -Filter 'swap-*.json' -File | Sort-Object Name | Select-Object -Last 1)
    Assert-MIR5MenuComparison ($actionJournal.Count -eq 1) 'host-action-journal'
    $actionRecord = Get-Content -LiteralPath $actionJournal[0].FullName -Raw | ConvertFrom-Json -AsHashtable
    Assert-MIR5MenuComparison ($actionRecord.status -ceq 'restored' -and $actionRecord.restored -eq $true) 'host-action-receipt'

    $lockPath = Join-Path $library '.mir-library.lock'
    $held = [IO.File]::Open($lockPath, [IO.FileMode]::OpenOrCreate, [IO.FileAccess]::ReadWrite, [IO.FileShare]::None)
    try {
      $lockFailureObserved = $false
      try {
        $never = { throw '[mir5-menu-host-action-should-not-run]' }
        $null = Invoke-MIR5MenuReplaySwap -LibraryDirectory $library -Published $published -Replay $replay -WaitMilliseconds 0 -Action $never -RecordRoot $records
      } catch {
        if($_.Exception.Message -notmatch 'library-busy') { throw }
        $lockFailureObserved = $true
      }
      Assert-MIR5MenuComparison $lockFailureObserved 'host-lock-failure-not-observed'
      Assert-MIR5MenuComparison ((Get-MIRImmutableInputSha256 -Path $publishedPath) -ceq $published.sha256) 'host-lock-published-mutated'
      Assert-MIR5MenuComparison ((Get-MIRImmutableInputSha256 -Path $replayPath) -ceq $replay.sha256) 'host-lock-replay-mutated'

      $observeBorrowed = {
        if([IO.File]::ReadAllText($publishedPath) -cne 'replay-bytes') { throw '[mir5-menu-host-borrowed-replay-not-visible]' }
        return -not $held.SafeFileHandle.IsClosed
      }.GetNewClosure()
      $borrowed = Invoke-MIR5MenuReplaySwap -LibraryDirectory $library -Published $published -Replay $replay -WaitMilliseconds 0 -Action $observeBorrowed -RecordRoot $records -LibraryLock $held
      Assert-MIR5MenuComparison ($borrowed.sample -and $borrowed.swap.restored -and -not $held.SafeFileHandle.IsClosed) 'host-borrowed-lock-ownership'
      Assert-MIR5MenuComparison ((Get-MIRImmutableInputSha256 -Path $publishedPath) -ceq $published.sha256) 'host-borrowed-published-not-restored'
      Assert-MIR5MenuComparison ((Get-MIRImmutableInputSha256 -Path $replayPath) -ceq $replay.sha256) 'host-borrowed-replay-not-restored'
    } finally {
      $held.Dispose()
    }

    [pscustomobject][ordered]@{
      schema = 1
      kind = 'MIR5MenuSwapHostControlV1'
      status = 'passed'
      action_failure_restored = $true
      busy_lock_refused_without_mutation = $true
      borrowed_lock_remained_owned_after_restore = $true
      claims = [ordered]@{native_execution=$false;performance_measurement=$false;performance_comparison=$false;release_qualification=$false}
    }
  } finally {
    if(Test-Path -LiteralPath $temporaryRoot) {
      [IO.Directory]::Delete($temporaryRoot, $true)
    }
  }
}

if($HostSwapSelfTest) {
  Invoke-MIR5MenuHostSwapSelfTest
  return
}
if($RepeatabilityDiagnostic -and $CounterbalancedBlocks -ne 8) {
  throw '[mir5-menu-repeatability-diagnostic-sample-count]'
}
if($PlanOnly) {
  New-MIR5MenuComparisonPlanRecord -RepeatabilityDiagnostic:$RepeatabilityDiagnostic
  return
}

$preflightRecord = Get-MIR5MenuPreflight
if($Preflight -or $preflightRecord.status -ceq 'blocked-prerequisites') {
  $preflightRecord
  return
}
if(-not $Execute) {
  throw '[mir5-menu-execute-required] Review the preflight, then use -Execute only with exclusive native ownership.'
}

function Invoke-MIR5MenuComparisonSample {
  param(
    [Parameter(Mandatory)]$PlanRow,
    [Parameter(Mandatory)]$Context,
    [Parameter(Mandatory)]$Inputs,
    [Parameter(Mandatory)]$OrdinaryPlayerConfig,
    [Parameter(Mandatory)]$OrdinaryMenuPreparation,
    [Parameter(Mandatory)][string]$WriteDataRoot,
    [Parameter(Mandatory)][string]$RecordRoot
  )
  $runRoot = Join-Path $Context.root ('runs/' + [string]$PlanRow.label)
  # A replay action crosses a function boundary during the guarded library
  # swap. Capture the governed actor's command object, rather than resolving a
  # script-scoped function name from that nested closure.
  $menuSampleCommand = Get-Command -Name Invoke-MIRDirectLibraryResponsiveMenuSample -CommandType Function -ErrorAction Stop
  $invoke = {
    param($Archive)
    & $menuSampleCommand -RepoRoot $Inputs.repo -FactorioBin $Inputs.factorio.path -LibraryDirectory $Inputs.library -EngineDataDirectory $Inputs.engine_data -BaseRows $Inputs.base_rows -RunRoot $runRoot -WriteDataRoot $WriteDataRoot -Label ([string]$PlanRow.label) -Resources $Context -MirArchive $Archive -TimeoutSeconds $Inputs.timeout_seconds -OrdinaryPlayerConfig $OrdinaryPlayerConfig -OrdinaryMenuPreparation $OrdinaryMenuPreparation -ActiveModsObserver $Inputs.active_mods_observer -MenuActor $Inputs.menu_actor -LibraryLock $Inputs.library_lock
  }.GetNewClosure()
  if($PlanRow.arm -ceq 'control-without-mir') {
    return [pscustomobject][ordered]@{sample=(& $invoke $null); swap=$null; swap_record=$null}
  }
  if($PlanRow.arm -ceq 'published-4.7') {
    $archive = [pscustomobject]@{version=$Inputs.published.version}
    return [pscustomobject][ordered]@{sample=(& $invoke $archive); swap=$null; swap_record=$null}
  }
  if($PlanRow.arm -ceq 'replay') {
    $archive = [pscustomobject]@{version=$Inputs.replay.version}
    $action = { & $invoke $archive }.GetNewClosure()
    return Invoke-MIR5MenuReplaySwap -LibraryDirectory $Inputs.library -Published $Inputs.published -Replay $Inputs.replay -WaitMilliseconds $Inputs.library_idle_wait_milliseconds -Action $action -RecordRoot $RecordRoot -LibraryLock $Inputs.library_lock
  }
  if($PlanRow.arm -ceq 'candidate-mir5') {
    $archive = [pscustomobject]@{version=$Inputs.candidate.version}
    return [pscustomobject][ordered]@{sample=(& $invoke $archive); swap=$null; swap_record=$null}
  }
  throw '[mir5-menu-plan-arm]'
}

$resources = $null
$samples = [Collections.Generic.List[object]]::new()
$current = $null
$ordinaryMenuPreparation = $null
$inputRecord = $null
$developmentHealth = $null
try {
  $healthScript = Join-Path $repo 'tools/commands/workspace/Test-MIRDevelopmentHealth.ps1'
  Assert-MIR5MenuComparison (Test-Path -LiteralPath $healthScript -PathType Leaf) 'development-health-script'
  $health = & $healthScript -RepoRoot $repo -Mode Report -AsJson -MaxScanSeconds 1 -MaxEntriesPerRoot 100 | ConvertFrom-Json -Depth 32
  Assert-MIR5MenuComparison ($null -ne $health -and $null -ne $health.disk) 'development-health'
  if(-not $LinuxStoragePlanPath){
    Assert-MIR5MenuComparison ([int]$health.disk.free_mib -ge [int]$health.disk.minimum_free_mib) 'development-health-free-space'
  }
  Assert-MIR5MenuComparison ([string]$health.disk.build_budget_observation -notmatch '^over-budget') 'development-health-build-space'
  Assert-MIR5MenuComparison ([string]$health.disk.dist_budget_observation -notmatch '^over-budget') 'development-health-dist-space'
  $developmentHealth = [ordered]@{
    status=[string]$health.status
    free_mib=[int]$health.disk.free_mib
    minimum_free_mib=[int]$health.disk.minimum_free_mib
    build_budget_observation=[string]$health.disk.build_budget_observation
    dist_budget_observation=[string]$health.disk.dist_budget_observation
  }

  $library = (Resolve-Path -LiteralPath $ArchiveLibrary).Path
  Assert-MIRLibraryPath $library
  if($null -ne $LibraryLock) {
    Assert-MIRBorrowedLibraryLock -Lock $LibraryLock -LockPath (Join-Path $library '.mir-library.lock')
  }
  $profile = (Resolve-Path -LiteralPath $ProfilePath).Path
  $null = Assert-MIR5MenuSha256 -Path $profile -Expected $ExpectedProfileSha256 -Code 'profile-sha256'
  $profileRaw = (Get-Content -LiteralPath $profile -Raw).TrimStart([char]0xFEFF) | ConvertFrom-Json -AsHashtable
  Assert-MIR5MenuComparison ($profileRaw.mods -is [array] -and @($profileRaw.mods | Where-Object {$_.name -ceq 'more-infinite-research'}).Count -eq 0) 'profile-mir-row'

  $engineRoot = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent (Resolve-Path -LiteralPath $FactorioBin).Path))
  $engineData = Join-Path $engineRoot 'data'
  Assert-MIR5MenuComparison (Test-Path -LiteralPath $engineData -PathType Container) 'engine-data'
  $engine = Get-MIRDirectLibraryStartupEngineIdentity -FactorioBin $FactorioBin -EngineDataDirectory $engineData
  Assert-MIR5MenuComparison ($engine.sha256 -ceq $ExpectedFactorioSha256.ToUpperInvariant()) 'factorio-sha256'
  Assert-MIR5MenuComparison ($engine.base_version -ceq $ExpectedEngineVersion) 'engine-version'
  $linuxObserver = $null
  if($IsLinux){
    $observerPath = (Resolve-Path -LiteralPath $LinuxObserverPath).Path
    Assert-MIR5MenuComparison ((Get-Item -LiteralPath $observerPath).Length -le 32KB) 'linux-observer-size'
    $observerBytes = [IO.File]::ReadAllBytes($observerPath)
    $observerSha = [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($observerBytes))
    Assert-MIR5MenuComparison ($observerSha -ceq $ExpectedLinuxObserverSha256.ToUpperInvariant()) 'linux-observer-sha256'
    $definition = [Text.Encoding]::UTF8.GetString($observerBytes) | ConvertFrom-Json -AsHashtable
    Assert-MIR5MenuComparison ($definition.kind-ceq'MIRLinuxResponsiveMenuObserverV1'-and $definition.engine_sha256-ceq$engine.sha256) 'linux-observer-engine'
    $linuxObserver = [ordered]@{path=$observerPath;sha256=$observerSha;definition=$definition}
  }
  $menuActor = Get-MIRDirectLibraryResponsiveMenuActor -RepoRoot $repo -LinuxObserver $linuxObserver

  $published = Read-MIR5MenuArchive -Path $PublishedArchive -ExpectedSha256 $ExpectedPublishedSha256 -Code 'published'
  Assert-MIR5MenuComparison ([IO.Path]::GetDirectoryName($published.path) -ceq $library) 'published-library-location'
  $replay = $null
  $candidate = $null
  if($RepeatabilityDiagnostic) {
    Assert-MIR5MenuComparison ($published.factorio_version -ceq $ExpectedFactorioLine) 'archive-factorio-line'
  } else {
    $replay = Read-MIR5MenuArchive -Path $ReplayArchive -ExpectedSha256 $ExpectedReplaySha256 -Code 'replay'
    $candidate = Read-MIR5MenuArchive -Path $CandidateArchive -ExpectedSha256 $ExpectedCandidateSha256 -Code 'candidate'
    Assert-MIR5MenuComparison ([IO.Path]::GetDirectoryName($replay.path) -cne $library) 'replay-source-location'
    Assert-MIR5MenuComparison ([IO.Path]::GetDirectoryName($candidate.path) -ceq $library) 'candidate-library-location'
    Assert-MIR5MenuComparison ($published.name -ceq $replay.name -and $published.version -ceq $replay.version -and $published.root -ceq $replay.root) 'same-metadata-required'
    Assert-MIR5MenuComparison ($candidate.version -match '^5[.]' -and $candidate.version -cne $published.version) 'candidate-version'
    Assert-MIR5MenuComparison ($candidate.sha256 -cne $published.sha256 -and $candidate.sha256 -cne $replay.sha256) 'candidate-different-bytes-required'
    Assert-MIR5MenuComparison ($published.factorio_version -ceq $ExpectedFactorioLine -and $replay.factorio_version -ceq $ExpectedFactorioLine -and $candidate.factorio_version -ceq $ExpectedFactorioLine) 'archive-factorio-line'
    $null = Test-MIR5MenuStagedReplay -LibraryDirectory $library -LibraryLock $LibraryLock -ReplayPath $replay.path
  }

  $ordinaryPlayerConfig = Get-MIRDirectLibraryOrdinaryPlayerConfigInput -Path $OrdinaryPlayerConfigPath
  Assert-MIR5MenuComparison ($ordinaryPlayerConfig.sha256 -ceq $ExpectedOrdinaryPlayerConfigSha256.ToUpperInvariant()) 'ordinary-config-sha256'
  $playerData = Get-MIRDirectLibraryOrdinaryMenuPlayerDataInput -Path $PlayerDataPath -ExpectedEngineVersion $ExpectedEngineVersion
  Assert-MIR5MenuComparison ($playerData.sha256 -ceq $ExpectedPlayerDataSha256.ToUpperInvariant()) 'player-data-sha256'
  $baseRows = Read-MIRDirectLibraryStartupProfile -Path $profile
  $profileArchiveHashes = Get-MIRDirectLibraryStartupArchiveHashes -LibraryDirectory $library -EngineDataDirectory $engineData -BaseRows $baseRows -MirArchive $null
  Assert-MIRDirectLibraryStartupDeclaredInputs -ProfileDefinition $profileRaw -EngineIdentity $engine -ArchiveHashes $profileArchiveHashes -ErrorPrefix 'mir5-menu'

  $storageArguments = @{}
  if($LinuxStoragePlanPath){
    $storageArguments = @{LinuxStoragePlanPath=$LinuxStoragePlanPath;LinuxStoragePlanSha256=$LinuxStoragePlanSha256;LibraryRoot=$library}
  }
  $resources = New-MIRNativeProbeResourceContext -RepoRoot $repo -OutputRoot $OutputRoot `
    -ExpectedPeakMemoryMiB $ExpectedPeakMemoryMiB -MaxNewOutputMiB $MaxNewOutputMiB `
    -UseExactOutputRoot -InitialAdmissionWaitSeconds $AdmissionWaitSeconds @storageArguments
  [IO.Directory]::CreateDirectory($resources.root) | Out-Null
  $planRecord = New-MIR5MenuComparisonPlanRecord -RepeatabilityDiagnostic:$RepeatabilityDiagnostic
  $planPath = Join-Path $resources.root 'plan.json'
  [IO.File]::WriteAllText($planPath, ($planRecord | ConvertTo-Json -Depth 20), [Text.UTF8Encoding]::new($false))
  $planSha = Get-MIRImmutableInputSha256 -Path $planPath
  $writeDataRoot = Join-Path $resources.root 'write-data/ordinary-menu-shared'
  $ordinaryMenuPreparation = Initialize-MIRDirectLibraryOrdinaryMenuSharedWriteData -WriteDataRoot $writeDataRoot -PlayerData $playerData
  $inputRecord = [ordered]@{
    development_health=$developmentHealth
    factorio=$engine
    archive_library=$library
    borrowed_library_lock=($null -ne $LibraryLock)
    profile=[ordered]@{path=$profile;sha256=$ExpectedProfileSha256.ToUpperInvariant()}
    published=$published
    replay=$replay
    candidate=$candidate
    ordinary_player_config=[ordered]@{path=$ordinaryPlayerConfig.path;sha256=$ordinaryPlayerConfig.sha256;bytes=$ordinaryPlayerConfig.bytes}
    player_data=[ordered]@{path=$playerData.path;sha256=$playerData.sha256;bytes=$playerData.bytes;engine_version=$playerData.engine_version;kind=$playerData.kind}
    active_mods_observer=$(if([string]::IsNullOrWhiteSpace($activeModsObserver)){$null}else{$activeModsObserver})
  }
  if($AdmissionWaitSeconds -gt 0) { $inputRecord.initial_admission_wait = $resources.initial_admission_wait }
  if($storageArguments.Count){$inputRecord.linux_write_storage=$resources.policy.linux_write_storage}
  if($null-ne$linuxObserver){
    $inputRecord.linux_observer = [ordered]@{path=$linuxObserver.path;sha256=$linuxObserver.sha256}
  }
  $inputs = [pscustomobject]@{
    repo=$repo; factorio=$engine; library=$library; engine_data=$engineData; base_rows=$baseRows; published=$published; replay=$replay; candidate=$candidate
    timeout_seconds=$TimeoutSeconds; library_idle_wait_milliseconds=$LibraryIdleWaitMilliseconds; active_mods_observer=$activeModsObserver; menu_actor=$menuActor; library_lock=$LibraryLock
  }
  foreach($planRow in @($planRecord.samples)) {
    $current = $planRow
    $admission = Wait-MIRDirectLibraryStartupAdmission -Policy $resources.policy -WorkRoot $resources.control_root -EstimatedPeakBytes (Get-MIRNativeProbeRemainingOutputBytes -Context $resources) -ExpectedPeakMemoryBytes $resources.peak_memory_bytes -AdmissionWaitSeconds $AdmissionWaitSeconds -Phase ('menu-comparison:' + [string]$planRow.label)
    $sample = Invoke-MIR5MenuComparisonSample -PlanRow $planRow -Context $resources -Inputs $inputs -OrdinaryPlayerConfig $ordinaryPlayerConfig -OrdinaryMenuPreparation $ordinaryMenuPreparation -WriteDataRoot $writeDataRoot -RecordRoot $resources.root
    $samples.Add([ordered]@{plan=$planRow;prelaunch_admission_wait=$admission;observation=$sample.sample;archive_swap=$sample.swap;archive_swap_record=$sample.swap_record})
  }
  if($RepeatabilityDiagnostic) {
    $result = [pscustomobject][ordered]@{
      schema=1;kind='MIR5ResponsiveMenuRepeatabilityDiagnosticObservationV1';status='completed-diagnostic-observation-only';endpoint_class='ordinary-responsive-menu'
      plan=[ordered]@{path='plan.json';sha256=$planSha;fixed_before_execution=$true;tolerance_policy=$planRecord.tolerance_policy;samples=@($planRecord.samples)}
      diagnostic=[ordered]@{mode='published-only-repeatability';acceptance_comparison=$false;release_qualification=$false}
      inputs=$inputRecord;ordinary_menu_preparation=$ordinaryMenuPreparation;samples=@($samples)
      library_controls_restored=(-not(Test-Path -LiteralPath (Join-Path $library '.mir-active-profile.json')))
      claims=[ordered]@{native_execution=$true;performance_measurement=$false;performance_comparison=$false;release_qualification=$false}
      limitations=@('Fixed published-only repeatability observations only; this record is not analyzer input and computes no performance, acceptance, or release comparison.','The retained full cohort, its endpoint, tolerances, and adverse observations remain unchanged.','Full MIR5 package parity, gameplay, save continuity, Library fidelity, and release qualification remain outside this wrapper.')
    }
  } else {
    $result = [pscustomobject][ordered]@{
      schema=1;kind='MIR5ResponsiveMenuComparisonObservationV1';status='completed-observation-only';endpoint_class='ordinary-responsive-menu'
      plan=[ordered]@{path='plan.json';sha256=$planSha;fixed_before_execution=$true;tolerance_policy=$planRecord.tolerance_policy;samples=@($planRecord.samples)}
      inputs=$inputRecord;ordinary_menu_preparation=$ordinaryMenuPreparation;samples=@($samples)
      library_controls_restored=(-not(Test-Path -LiteralPath (Join-Path $library '.mir-active-profile.json')))
      claims=[ordered]@{native_execution=$true;performance_measurement=$false;performance_comparison=$false;release_qualification=$false}
      limitations=@('Raw owned-window menu observations only; no performance gate, score, or acceptance analysis is computed.','The complete candidate, exact published archive, control, and same-metadata replay bytes run under one declared F200/F210 engine-family policy.','Full MIR5 package parity, gameplay, save continuity, Library fidelity, and release qualification remain outside this wrapper.')
    }
  }
  Write-MIRNativeProbeResult -Context $resources -Record $result
  $result
} catch {
  if($null -ne $resources) {
    $waitFailure = $_.Exception.Data['mir441_prestart_admission_wait']
    $failure = [pscustomobject][ordered]@{
      schema=1;kind=$(if($RepeatabilityDiagnostic){'MIR5ResponsiveMenuRepeatabilityDiagnosticObservationV1'}else{'MIR5ResponsiveMenuComparisonObservationV1'});status='failed-observation-retained';endpoint_class='ordinary-responsive-menu'
      current_plan_row=$current;development_health=$developmentHealth;inputs=$inputRecord;ordinary_menu_preparation=$ordinaryMenuPreparation;samples_so_far=@($samples);error=$_.Exception.Message
      resource_admission=$_.Exception.Data['mir441_resource_admission']
      library_controls_restored=$(if([string]::IsNullOrWhiteSpace($ArchiveLibrary)){$false}else{-not(Test-Path -LiteralPath (Join-Path $ArchiveLibrary '.mir-active-profile.json'))})
      claims=[ordered]@{native_execution=$false;performance_measurement=$false;performance_comparison=$false;release_qualification=$false}
    }
    if($null -ne $waitFailure) {
      $failure | Add-Member -NotePropertyName prelaunch_admission_wait -NotePropertyValue $waitFailure
    }
    try { Write-MIRNativeProbeResult -Context $resources -Record $failure } catch { Write-Warning "[mir5-menu-failure-receipt] $($_.Exception.Message)" }
  }
  throw
}
