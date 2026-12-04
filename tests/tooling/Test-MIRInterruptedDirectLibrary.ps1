# Offline controls for a stopped timing attempt. All mutations use disposable files.
[CmdletBinding()]
param()

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../..')).Path
$recover = Join-Path $repo 'tools/commands/workspace/Restore-MIRInterruptedDirectLibrary.ps1'
. (Join-Path $repo 'tools/lib/compatibility/LibraryActivation.ps1')

$script:checks = 0
$controlNames = @('mod-list.json','mod-settings.dat','mod-settings.json')
$journalName = '.mir-active-profile.json'
$utf8 = [Text.UTF8Encoding]::new($false)

function Assert-RecoveryTest([bool]$Condition, [string]$Name) {
  if (-not $Condition) { throw "[mir-interrupted-library-test] $Name" }
  $script:checks++
}

function Write-TestJson([string]$Path, $Value) {
  [IO.File]::WriteAllText($Path, (ConvertTo-Json -InputObject $Value -Depth 10), $utf8)
}

function Get-TestState([string]$Path) {
  if (-not [IO.File]::Exists($Path)) { return @{path=$Path; exists=$false; bytes=0; sha256=''} }
  return @{path=$Path; exists=$true; bytes=([IO.FileInfo]::new($Path)).Length; sha256=(Get-MIRImmutableInputSha256 $Path)}
}

function Get-TestArchivePin([string]$Path) {
  $zip = [IO.Compression.ZipFile]::Open($Path, [IO.Compression.ZipArchiveMode]::Create)
  try {
    $writer = [IO.StreamWriter]::new($zip.CreateEntry('fixture.txt').Open())
    try { $writer.Write([IO.Path]::GetFileName($Path)) } finally { $writer.Dispose() }
  } finally { $zip.Dispose() }
  $state = Get-TestState $Path
  return @{path=$Path; bytes=$state.bytes; sha256=$state.sha256}
}

function Assert-TestSnapshot($Rows, [string]$Context) {
  foreach ($row in $Rows) {
    $actual = Get-TestState $row.path
    Assert-RecoveryTest ($actual.exists -ceq $row.exists -and $actual.bytes -eq $row.bytes -and $actual.sha256 -ceq $row.sha256) "$Context $($row.path)"
  }
}

function Invoke-TestCase([scriptblock]$Check, [switch]$OriginalControls) {
  $testRoot = [IO.Directory]::CreateTempSubdirectory('mir-interrupted-library-').FullName
  $caseLibrary = Join-Path $testRoot 'library'
  $retained = Join-Path $testRoot 'retained'
  $journalPath = Join-Path $caseLibrary $journalName
  $lockPath = Join-Path $caseLibrary '.mir-library.lock'
  $modListPath = Join-Path $caseLibrary 'mod-list.json'
  $tempNames = @(
    'more-infinite-research_5.0.20040.zip',
    'mir-fixture-mir5-library-paired-browser_0.1.0.zip',
    'mir-fixture-mir5-library-paired-browser-arm-published_0.1.0.zip',
    'mir-fixture-mir5-library-paired-browser-arm-mir5_0.1.0.zip'
  )
  try {
    [void][IO.Directory]::CreateDirectory($caseLibrary)
    [void][IO.Directory]::CreateDirectory($retained)
    [IO.File]::WriteAllBytes($lockPath, [byte[]]::new(0))
    $sources = @(foreach ($name in $tempNames) { Get-TestArchivePin (Join-Path $retained $name) })
    $staged = @($tempNames | ForEach-Object { Join-Path $caseLibrary $_ })
    $published = Get-TestArchivePin (Join-Path $caseLibrary 'more-infinite-research_4.7.20002.zip')
    $observer = Get-TestArchivePin (Join-Path $caseLibrary 'mir-fixture-mir5-active-mods-observer_0.1.0.zip')
    $sentinel = Get-TestArchivePin (Join-Path $caseLibrary 'outside-snapshot_1.0.0.zip')
    if ($OriginalControls) {
      [IO.File]::WriteAllText($modListPath, '{"mods":[]}', $utf8)
      [IO.File]::WriteAllBytes((Join-Path $caseLibrary 'mod-settings.dat'), [byte[]]@(0,255,10,13))
      [IO.File]::WriteAllText((Join-Path $caseLibrary 'mod-settings.json'), '{"original":true}', $utf8)
    }
    $before = @(
      foreach ($name in $controlNames + $journalName) { Get-TestState (Join-Path $caseLibrary $name) }
      foreach ($path in $staged + @($published.path,$observer.path)) { Get-TestState $path }
    )
    $beforePath = Join-Path $testRoot 'before.json'
    Write-TestJson $beforePath $before
    $inputsPath = Join-Path $testRoot 'inputs.json'
    Write-TestJson $inputsPath @{
      kind='MIRPairedLibraryRefreshCostInputV1'; library=$caseLibrary; candidate=$sources[0]; published=$published
      fixtures=@{paired=@{archive=$sources[1]}; 'arm-published'=@{archive=$sources[2]}; 'arm-mir5'=@{archive=$sources[3]}; observer=@{archive=$observer}}
    }
    $backups = @{}
    foreach ($name in $controlNames) {
      $path = Join-Path $caseLibrary $name
      $backups[$name] = Read-MIRLibraryControl $path
      [IO.File]::Delete($path)
    }
    $journal = @{
      kind='MIRDirectLibraryActivationV1'; library=$caseLibrary; owner_pid=[int]::MaxValue
      owner_started_utc='2026-12-04T12:12:36.6725875Z'; controls=$backups
      archive_visibility_id='382b695fcda54179affb33f945aa5efe'; owned_archive_visibility=@()
    }
    Write-TestJson $journalPath $journal
    [IO.File]::WriteAllText($modListPath, '{"mods":[{"name":"base","enabled":true,"version":"2.0.77"}]}', $utf8)
    for ($index = 0; $index -lt $staged.Count; $index++) { [IO.File]::Copy($sources[$index].path, $staged[$index]) }
    $parameters = @{
      LibraryDirectory=$caseLibrary; BeforePath=$beforePath; BeforeSha256=(Get-MIRImmutableInputSha256 $beforePath)
      TimingInputsPath=$inputsPath; TimingInputsSha256=(Get-MIRImmutableInputSha256 $inputsPath)
      ExpectedOwnerPid=$journal.owner_pid; ExpectedJournalSha256=(Get-MIRImmutableInputSha256 $journalPath)
      ExpectedActiveModListSha256=(Get-MIRImmutableInputSha256 $modListPath)
    }
    & $Check
  } finally {
    # Remove only this invocation's flat temporary directories and files.
    $tempParent = [IO.Path]::GetFullPath([IO.Path]::GetTempPath()).TrimEnd('\','/')
    if ([IO.Path]::GetDirectoryName($testRoot) -cne $tempParent) { throw '[mir-interrupted-library-test-cleanup-path]' }
    foreach ($directory in @($caseLibrary,$retained,$testRoot)) {
      foreach ($item in Get-ChildItem -LiteralPath $directory -Force) {
        if ($item.PSIsContainer) { [IO.Directory]::Delete($item.FullName) } else { [IO.File]::Delete($item.FullName) }
      }
      [IO.Directory]::Delete($directory)
    }
  }
}

function Assert-RecoveryRefusal([string]$Expected) {
  $observed = @(Get-ChildItem -LiteralPath $caseLibrary,$retained -File -Force | ForEach-Object { Get-TestState $_.FullName })
  $actual = ''
  try { & $recover @parameters | Out-Null } catch { $actual = $_.Exception.Message }
  Assert-RecoveryTest ($actual.Contains($Expected)) "expected $Expected, observed $actual"
  Assert-TestSnapshot $observed $Expected
  Assert-RecoveryTest (@(Get-ChildItem -LiteralPath $caseLibrary,$retained -File -Force).Count -eq $observed.Count) 'refusal creates no files'
}

Invoke-TestCase {
  $lease = [IO.File]::Open($lockPath, [IO.FileMode]::Open, [IO.FileAccess]::ReadWrite, [IO.FileShare]::None)
  try { Restore-MIRAbandonedLibraryActivation -LibraryDirectory $caseLibrary } finally { $lease.Dispose() }
  Assert-RecoveryTest (-not [IO.File]::Exists($journalPath) -and -not [IO.File]::Exists($modListPath)) 'existing recovery restores controls'
  Assert-RecoveryTest (@($staged | Where-Object { [IO.File]::Exists($_) }).Count -eq 4) 'existing recovery leaves all four archives staged'
  $result = & $recover @parameters
  Assert-RecoveryTest (-not $result.journal_restored -and $result.retired_archives.Count -eq 4) 'recovery removes the exact remaining staged copies'
  Assert-TestSnapshot $before 'old fails and new passes'
  Assert-RecoveryTest ((Get-MIRImmutableInputSha256 $sentinel.path) -ceq $sentinel.sha256) 'unrelated archive preserved'
  $result = & $recover @parameters
  Assert-RecoveryTest ($result.retired_archives.Count -eq 0 -and -not $result.journal_restored) 'retry after verified recovery'
}

Invoke-TestCase -OriginalControls {
  [IO.File]::Delete($staged[0])
  $result = & $recover @parameters
  Assert-RecoveryTest ($result.journal_restored -and $result.retired_archives.Count -eq 3) 'journal plus partially retired archives'
  Assert-TestSnapshot $before 'nonempty original controls and borrowed archives restored'
  foreach ($pin in $sources) { Assert-RecoveryTest ((Get-MIRImmutableInputSha256 $pin.path) -ceq $pin.sha256) 'retained archive source preserved' }
}

Invoke-TestCase {
  $journal.owned_archive_visibility = @(@{original_name='outside-snapshot_1.0.0.zip'; hidden_name='../../foreign'; sha256=$sentinel.sha256})
  Write-TestJson $journalPath $journal
  $parameters.ExpectedJournalSha256 = Get-MIRImmutableInputSha256 $journalPath
  Assert-RecoveryRefusal '[mir-interrupted-library-journal-identity]'
}

Invoke-TestCase -OriginalControls {
  $bytes = $utf8.GetBytes('different original bytes')
  $journal.controls['mod-list.json'].bytes = [Convert]::ToBase64String($bytes)
  $journal.controls['mod-list.json'].sha256 = [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($bytes))
  Write-TestJson $journalPath $journal
  $parameters.ExpectedJournalSha256 = Get-MIRImmutableInputSha256 $journalPath
  Assert-RecoveryRefusal '[mir-interrupted-library-journal-backup]'
}

Invoke-TestCase {
  [IO.File]::WriteAllText($journalPath, ('{"owner_pid":1,' + [IO.File]::ReadAllText($journalPath).Substring(1)), $utf8)
  $parameters.ExpectedJournalSha256 = Get-MIRImmutableInputSha256 $journalPath
  Assert-RecoveryRefusal '[mir-interrupted-library-duplicate-key]'
}

Invoke-TestCase {
  $parameters.ExpectedOwnerPid = $PID
  Assert-RecoveryRefusal '[mir-library-recovery-owner-alive]'
  $parameters.ExpectedOwnerPid = [int]::MaxValue - 1
  Assert-RecoveryRefusal '[mir-interrupted-library-journal-identity]'
}

Invoke-TestCase {
  $stash = [IO.File]::ReadAllBytes($staged[3])
  $stash[0] = 0
  [IO.File]::WriteAllBytes($staged[3], $stash)
  Assert-RecoveryRefusal '[mir-interrupted-library-staged-archive]'
}

Invoke-TestCase {
  $stash = [IO.File]::ReadAllBytes($sources[3].path)
  $stash[0] = 0
  [IO.File]::WriteAllBytes($sources[3].path, $stash)
  Assert-RecoveryRefusal '[mir-interrupted-library-source]'
}

Invoke-TestCase {
  $stash = [IO.File]::ReadAllBytes($observer.path)
  $stash[0] = 0
  [IO.File]::WriteAllBytes($observer.path, $stash)
  Assert-RecoveryRefusal '[mir-interrupted-library-source]'
}

Invoke-TestCase {
  [IO.File]::WriteAllText($modListPath, '{"mods":[]}', $utf8)
  Assert-RecoveryRefusal '[mir-interrupted-library-foreign-control]'
  [IO.File]::Delete($journalPath)
  Assert-RecoveryRefusal '[mir-interrupted-library-foreign-control]'
}

Invoke-TestCase {
  $parameters.ExpectedJournalSha256 = 'A' * 64
  Assert-RecoveryRefusal '[mir-interrupted-library-pin]'
}

Invoke-TestCase {
  [IO.File]::WriteAllText($modListPath, '{"mods":{}}', $utf8)
  $parameters.ExpectedActiveModListSha256 = Get-MIRImmutableInputSha256 $modListPath
  Assert-RecoveryRefusal '[mir-interrupted-library-mod-list]'
}

Invoke-TestCase {
  $row = $before | Where-Object path -CEQ $staged[0]
  $row.exists = $true
  $row.bytes = $sources[0].bytes
  $row.sha256 = $sources[0].sha256
  Write-TestJson $beforePath $before
  $parameters.BeforeSha256 = Get-MIRImmutableInputSha256 $beforePath
  Assert-RecoveryRefusal '[mir-interrupted-library-before-archive]'
}

Invoke-TestCase {
  [IO.File]::WriteAllBytes((Join-Path $caseLibrary 'mod-settings.dat.mir-new'), [byte[]]@(0))
  Assert-RecoveryRefusal '[mir-interrupted-library-control-temporary]'
}

Invoke-TestCase {
  $lease = [IO.File]::Open($lockPath, [IO.FileMode]::Open, [IO.FileAccess]::ReadWrite, [IO.FileShare]::None)
  try {
    $failure = ''
    try { & $recover @parameters | Out-Null } catch { $failure = $_.Exception.Message }
    Assert-RecoveryTest ($failure.Contains('[mir-library-busy]')) 'exclusively leased library refuses recovery'
  } finally { $lease.Dispose() }
  Assert-RecoveryTest ((Get-MIRImmutableInputSha256 $journalPath) -ceq $parameters.ExpectedJournalSha256) 'lease refusal preserves journal'
}

if ($IsLinux) {
  Invoke-TestCase {
    [IO.File]::Delete($staged[3])
    [void][IO.File]::CreateSymbolicLink($staged[3], (Join-Path $retained 'missing'))
    $failure = ''
    try { & $recover @parameters | Out-Null } catch { $failure = $_.Exception.Message }
    Assert-RecoveryTest ($failure.Contains('[mir-library-reparse]')) 'dangling staged link refuses recovery'
    Assert-RecoveryTest ((Get-MIRImmutableInputSha256 $journalPath) -ceq $parameters.ExpectedJournalSha256) 'link refusal preserves journal'
  }
}

Write-Output "Interrupted direct-library recovery passed $script:checks offline assertions."
