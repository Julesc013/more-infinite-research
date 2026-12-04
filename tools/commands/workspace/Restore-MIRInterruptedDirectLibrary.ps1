# Recover a stopped paired Library timing attempt from its reviewed evidence.
# BeforePath is the actor's terminal/before.json. TimingInputsPath is its inputs.json.
# Supply the observed journal and active mod-list hashes when those files remain.
[CmdletBinding()]
param(
  [Parameter(Mandatory)][string]$LibraryDirectory,
  [Parameter(Mandatory)][string]$BeforePath,
  [Parameter(Mandatory)][ValidatePattern('(?-i:^[0-9A-F]{64}$)')][string]$BeforeSha256,
  [Parameter(Mandatory)][string]$TimingInputsPath,
  [Parameter(Mandatory)][ValidatePattern('(?-i:^[0-9A-F]{64}$)')][string]$TimingInputsSha256,
  [Parameter(Mandatory)][ValidateRange(1,[int]::MaxValue)][int]$ExpectedOwnerPid,
  [ValidatePattern('(?-i:^[0-9A-F]{64}$)')][string]$ExpectedJournalSha256,
  [ValidatePattern('(?-i:^[0-9A-F]{64}$)')][string]$ExpectedActiveModListSha256
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot '../../lib/compatibility/LibraryActivation.ps1')

function Get-RecoveryFile([string]$Path) {
  try { $item = Get-Item -LiteralPath $Path -Force }
  catch [Management.Automation.ItemNotFoundException] { return $null }
  Assert-MIRLibraryPath $Path
  if ($item -isnot [IO.FileInfo]) { throw "[mir-interrupted-library-file] $Path" }
  if ($IsLinux) {
    # FileInfo alone also describes FIFOs and sockets on Linux. Check before opening.
    $mode = & /usr/bin/stat -c '%f' -- $Path
    if ($LASTEXITCODE -ne 0 -or $mode -isnot [string] -or $mode -cnotmatch '^8[0-9a-f]{3}$') {
      throw "[mir-interrupted-library-file] $Path"
    }
  }
  return $item
}

function Get-RecoveryState([string]$Path, [long]$MaxBytes) {
  $file = Get-RecoveryFile $Path
  if ($null -eq $file) { return @{exists=$false; bytes=0; sha256=''} }
  if ($file.Length -gt $MaxBytes) { throw "[mir-interrupted-library-size] $Path" }
  return @{exists=$true; bytes=$file.Length; sha256=(Get-MIRImmutableInputSha256 $Path)}
}

function Test-RecoveryState($Actual, $Expected) {
  return $Actual.exists -ceq $Expected.exists -and $Actual.bytes -eq $Expected.bytes -and $Actual.sha256 -ceq $Expected.sha256
}

function Read-RecoveryJson([string]$Path, [string]$Sha256, [long]$MaxBytes) {
  $file = Get-RecoveryFile $Path
  if ($null -eq $file) { throw "[mir-interrupted-library-json-file] $Path" }
  $stream = [IO.File]::Open($file.FullName, [IO.FileMode]::Open, [IO.FileAccess]::Read, [IO.FileShare]::Read)
  try {
    if ($stream.Length -gt $MaxBytes) { throw "[mir-interrupted-library-json-file] $Path" }
    $bytes = [byte[]]::new($stream.Length)
    $stream.ReadExactly($bytes, 0, $bytes.Length)
    if ($stream.Length -ne $bytes.Length) { throw "[mir-interrupted-library-pin] $Path" }
  } finally { $stream.Dispose() }
  if ([Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($bytes)) -cne $Sha256) {
    throw "[mir-interrupted-library-pin] $Path"
  }
  $json = [Text.UTF8Encoding]::new($false,$true).GetString($bytes)
  $document = [System.Text.Json.JsonDocument]::Parse($json)
  try {
    $pending = [Collections.Generic.Stack[System.Text.Json.JsonElement]]::new()
    $pending.Push($document.RootElement)
    while ($pending.Count) {
      $element = $pending.Pop()
      if ($element.ValueKind -eq 'Object') {
        $names = [Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
        foreach ($property in $element.EnumerateObject()) {
          if (-not $names.Add($property.Name)) { throw "[mir-interrupted-library-duplicate-key] $Path" }
          $pending.Push($property.Value)
        }
      } elseif ($element.ValueKind -eq 'Array') {
        foreach ($child in $element.EnumerateArray()) { $pending.Push($child) }
      }
    }
    return ,(ConvertFrom-Json -InputObject $json -AsHashtable -NoEnumerate -DateKind String)
  } finally { $document.Dispose() }
}

function Assert-RecoveryKeys($Object, [string[]]$Keys, [string]$Context) {
  if ($Object -isnot [Collections.IDictionary] -or $Object.Count -ne $Keys.Count) { throw $Context }
  foreach ($key in $Keys) { if ($Object.Keys -cnotcontains $key) { throw $Context } }
}

function Assert-RecoveryStateRow($Row, [string]$Context) {
  if ($Row.exists -isnot [bool] -or ($Row.bytes -isnot [int] -and $Row.bytes -isnot [long]) -or $Row.bytes -lt 0 -or
      $Row.sha256 -isnot [string] -or ($Row.exists -and $Row.sha256 -cnotmatch '^[0-9A-F]{64}$') -or
      (-not $Row.exists -and ($Row.bytes -ne 0 -or $Row.sha256 -cne ''))) { throw $Context }
}

function New-RecoveryArchive($Pin, [string]$NamePattern, [bool]$Borrowed) {
  Assert-RecoveryKeys $Pin @('path','bytes','sha256') '[mir-interrupted-library-archive-pin]'
  $state = @{exists=$true; bytes=$Pin.bytes; sha256=$Pin.sha256}
  Assert-RecoveryStateRow $state '[mir-interrupted-library-archive-pin]'
  if ($Pin.bytes -eq 0 -or $Pin.path -isnot [string] -or -not [IO.Path]::IsPathFullyQualified($Pin.path) -or
      [IO.Path]::GetFullPath($Pin.path) -cne $Pin.path) { throw '[mir-interrupted-library-archive-path]' }
  $name = [IO.Path]::GetFileName($Pin.path)
  if ($name -cnotmatch $NamePattern) { throw "[mir-interrupted-library-archive-name] $name" }
  $target = Join-Path $library $name
  if ($Borrowed -and $Pin.path -cne $target) { throw "[mir-interrupted-library-borrowed-path] $name" }
  if (-not $Borrowed -and $Pin.path.StartsWith($library + [IO.Path]::DirectorySeparatorChar, $pathComparison)) {
    throw "[mir-interrupted-library-source-path] $name"
  }
  return @{name=$name; target=$target; source=$Pin.path; expected=$state; borrowed=$Borrowed}
}

function Assert-RecoveryOwnerStopped {
  try { $owner = Get-Process -Id $ExpectedOwnerPid -ErrorAction Stop }
  catch {
    if ($_.FullyQualifiedErrorId -ceq 'NoProcessFoundForGivenId,Microsoft.PowerShell.Commands.GetProcessCommand') { return }
    throw
  }
  $owner.Dispose()
  throw '[mir-library-recovery-owner-alive]'
}

$library = (Resolve-Path -LiteralPath $LibraryDirectory).Path
if (-not [IO.Directory]::Exists($library)) { throw '[mir-interrupted-library-directory]' }
Assert-MIRLibraryPath $library
$pathComparison = if ($IsWindows) { [StringComparison]::OrdinalIgnoreCase } else { [StringComparison]::Ordinal }
$controlNames = @('mod-list.json','mod-settings.dat','mod-settings.json')
$journalName = '.mir-active-profile.json'
$journalPath = Join-Path $library $journalName
$absent = @{exists=$false; bytes=0; sha256=''}

$inputs = Read-RecoveryJson $TimingInputsPath $TimingInputsSha256 512KB
if ($inputs -isnot [Collections.IDictionary] -or $inputs.kind -isnot [string] -or $inputs.kind -cne 'MIRPairedLibraryRefreshCostInputV1' -or
    $inputs.library -isnot [string] -or $inputs.library -cne $library) { throw '[mir-interrupted-library-inputs]' }
Assert-RecoveryKeys $inputs.fixtures @('paired','arm-published','arm-mir5','observer') '[mir-interrupted-library-fixtures]'
$modPattern = '^more-infinite-research_[0-9]+\.[0-9]+\.[0-9]+\.zip$'
$fixturePattern = '^mir-fixture-mir5-library-paired-browser'
$archives = @(
  New-RecoveryArchive $inputs.candidate $modPattern $false
  New-RecoveryArchive $inputs.fixtures.paired.archive ($fixturePattern + '_0\.1\.0\.zip$') $false
  New-RecoveryArchive $inputs.fixtures.'arm-published'.archive ($fixturePattern + '-arm-published_0\.1\.0\.zip$') $false
  New-RecoveryArchive $inputs.fixtures.'arm-mir5'.archive ($fixturePattern + '-arm-mir5_0\.1\.0\.zip$') $false
  New-RecoveryArchive $inputs.published $modPattern $true
  New-RecoveryArchive $inputs.fixtures.observer.archive '^mir-fixture-mir5-active-mods-observer_0\.1\.0\.zip$' $true
)
$expectedNames = $controlNames + $journalName + @($archives.name)
$snapshot = Read-RecoveryJson $BeforePath $BeforeSha256 64KB
if ($snapshot -isnot [array] -or $snapshot.Count -ne $expectedNames.Count -or
    @($expectedNames | Sort-Object -Unique).Count -ne $expectedNames.Count) { throw '[mir-interrupted-library-before]' }
$before = @{}
foreach ($row in $snapshot) {
  Assert-RecoveryKeys $row @('path','exists','bytes','sha256') '[mir-interrupted-library-before-row]'
  Assert-RecoveryStateRow $row '[mir-interrupted-library-before-row]'
  if ($row.path -isnot [string]) { throw '[mir-interrupted-library-before-path]' }
  $name = [IO.Path]::GetFileName($row.path)
  if ($expectedNames -cnotcontains $name -or $row.path -cne (Join-Path $library $name) -or $before.ContainsKey($name)) {
    throw '[mir-interrupted-library-before-path]'
  }
  $before.Add($name, $row)
}
if ($before[$journalName].exists) { throw '[mir-interrupted-library-before-journal]' }
foreach ($archive in $archives) {
  $expected = if ($archive.borrowed) { $archive.expected } else { $absent }
  if (-not (Test-RecoveryState $before[$archive.name] $expected)) { throw "[mir-interrupted-library-before-archive] $($archive.name)" }
}

# Open the existing lease without creating anything on a refusal.
Assert-MIRLibraryIdle
$lockPath = Join-Path $library '.mir-library.lock'
if ($null -eq (Get-RecoveryFile $lockPath)) { throw '[mir-interrupted-library-lock-missing]' }
try { $lock = [IO.File]::Open($lockPath, [IO.FileMode]::Open, [IO.FileAccess]::ReadWrite, [IO.FileShare]::None) }
catch [IO.IOException] { throw '[mir-library-busy] Another activation owns the library.' }
try {
  Assert-MIRLibraryIdle
  Assert-RecoveryOwnerStopped
  foreach ($name in $controlNames + $journalName) {
    if ($null -ne (Get-RecoveryFile (Join-Path $library ($name + '.mir-new')))) {
      throw "[mir-interrupted-library-control-temporary] $name"
    }
  }
  $journal = $null
  if ($null -ne (Get-RecoveryFile $journalPath)) {
    $journal = Read-RecoveryJson $journalPath $ExpectedJournalSha256 12MB
    Assert-RecoveryKeys $journal @('kind','library','owner_pid','owner_started_utc','controls','archive_visibility_id','owned_archive_visibility') '[mir-interrupted-library-journal]'
    $ownerStart = [datetime]::MinValue
    if ($journal.kind -isnot [string] -or $journal.kind -cne 'MIRDirectLibraryActivationV1' -or
        $journal.library -isnot [string] -or $journal.library -cne $library -or
        ($journal.owner_pid -isnot [int] -and $journal.owner_pid -isnot [long]) -or $journal.owner_pid -ne $ExpectedOwnerPid -or
        $journal.owner_started_utc -isnot [string] -or $journal.owner_started_utc -cnotmatch '^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{7}Z$' -or
        -not [datetime]::TryParseExact($journal.owner_started_utc, 'o', [Globalization.CultureInfo]::InvariantCulture, [Globalization.DateTimeStyles]::RoundtripKind, [ref]$ownerStart) -or
        $journal.archive_visibility_id -isnot [string] -or $journal.archive_visibility_id -cnotmatch '^[0-9a-f]{32}$' -or
        $journal.owned_archive_visibility -isnot [array] -or $journal.owned_archive_visibility.Count -ne 0) {
      throw '[mir-interrupted-library-journal-identity]'
    }
    Assert-RecoveryKeys $journal.controls $controlNames '[mir-interrupted-library-journal-controls]'
    foreach ($name in $controlNames) {
      $backup = $journal.controls[$name]
      Assert-RecoveryKeys $backup @('exists','bytes','sha256') '[mir-interrupted-library-journal-control]'
      if ($backup.exists -isnot [bool] -or $backup.bytes -isnot [string] -or $backup.sha256 -isnot [string]) {
        throw "[mir-interrupted-library-journal-control] $name"
      }
      $decoded = [Convert]::FromBase64String($backup.bytes)
      $actualHash = if ($backup.exists) { [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($decoded)) } else { '' }
      $actual = @{exists=$backup.exists; bytes=$decoded.Length; sha256=$actualHash}
      if ($decoded.Length -gt 4MB -or $backup.sha256 -cne $actualHash -or
          -not (Test-RecoveryState $actual $before[$name])) { throw "[mir-interrupted-library-journal-backup] $name" }
    }
  }

  foreach ($name in $controlNames) {
    $actual = Get-RecoveryState (Join-Path $library $name) 4MB
    if (Test-RecoveryState $actual $before[$name]) { continue }
    # A Defaults activation removes both settings files and writes the pinned mod list.
    $ownedChange = if ($name -ceq 'mod-list.json') {
      $actual.exists -and $actual.sha256 -ceq $ExpectedActiveModListSha256
    } else { -not $actual.exists }
    if ($null -eq $journal -or -not $ownedChange) { throw "[mir-interrupted-library-foreign-control] $name" }
    if ($name -ceq 'mod-list.json') {
      $active = Read-RecoveryJson (Join-Path $library $name) $ExpectedActiveModListSha256 4MB
      Assert-RecoveryKeys $active @('mods') '[mir-interrupted-library-mod-list]'
      if ($active.mods -isnot [array] -or $active.mods.Count -eq 0) { throw '[mir-interrupted-library-mod-list]' }
    }
  }

  $retire = @(foreach ($archive in $archives) {
    if (-not (Test-RecoveryState (Get-RecoveryState $archive.source $archive.expected.bytes) $archive.expected)) {
      throw "[mir-interrupted-library-source] $($archive.name)"
    }
    if ($archive.borrowed) { continue }
    $actual = Get-RecoveryState $archive.target $archive.expected.bytes
    if (-not $actual.exists) { continue }
    if (-not (Test-RecoveryState $actual $archive.expected)) { throw "[mir-interrupted-library-staged-archive] $($archive.name)" }
    $archive
  })

  # All owned and borrowed inputs have passed before the first mutation.
  Assert-MIRLibraryIdle
  Assert-RecoveryOwnerStopped
  if ($null -ne $journal) {
    Restore-MIRLibraryControls -LibraryDirectory $library -Journal $journal
    foreach ($name in $controlNames) {
      if (-not (Test-RecoveryState (Get-RecoveryState (Join-Path $library $name) 4MB) $before[$name])) {
        throw "[mir-interrupted-library-readback] $name"
      }
    }
    if ((Get-RecoveryState $journalPath 12MB).sha256 -cne $ExpectedJournalSha256) { throw '[mir-interrupted-library-journal-changed]' }
    [IO.File]::Delete($journalPath)
  }
  foreach ($archive in $retire) {
    if (-not (Test-RecoveryState (Get-RecoveryState $archive.target $archive.expected.bytes) $archive.expected)) {
      throw "[mir-interrupted-library-staged-archive] $($archive.name)"
    }
    [IO.File]::Delete($archive.target)
  }

  foreach ($name in $expectedNames) {
    if (-not (Test-RecoveryState (Get-RecoveryState (Join-Path $library $name) $before[$name].bytes) $before[$name])) {
      throw "[mir-interrupted-library-readback] $name"
    }
  }
  foreach ($archive in $archives) {
    if (-not (Test-RecoveryState (Get-RecoveryState $archive.source $archive.expected.bytes) $archive.expected)) {
      throw "[mir-interrupted-library-source-readback] $($archive.name)"
    }
  }
  [pscustomobject]@{
    kind='MIRInterruptedDirectLibraryRecoveryV1'; status='restored'; library=$library; owner_pid=$ExpectedOwnerPid
    before_sha256=$BeforeSha256; timing_inputs_sha256=$TimingInputsSha256; journal_restored=($null -ne $journal)
    expected_journal_sha256=$ExpectedJournalSha256; expected_active_mod_list_sha256=$ExpectedActiveModListSha256
    retired_archives=@($retire | ForEach-Object { $_.name }); verified_pre_run_paths=$expectedNames
  }
} finally { $lock.Dispose() }
