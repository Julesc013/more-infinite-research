. (Join-Path $PSScriptRoot '../validation/ImmutableInputStaging.ps1')
. (Join-Path $PSScriptRoot 'LibraryActivation.ps1')

$script:MIRNativeArchiveLeaseNames = @(
  'more-infinite-research_5.0.21000.zip',
  'mir-fixture-mir5-api-beta_0.1.0.zip',
  'mir-fixture-mir5-library-multiplayer_0.3.0.zip'
)
$script:MIRNativeStagedArchiveName = '^(more-infinite-research|mir-fixture-[A-Za-z0-9._-]+|mir-worker-storage-default-native|mir-worker-storage-preparation)_[0-9]+[.][0-9]+[.][0-9]+[.]zip$'

function Move-MIRNativeStagedArchive {
  param([string]$Source,[string]$Destination,[switch]$Exchange)
  # A single rename preserves the inode across interruption. Never link, copy or
  # replace an unexpected file when a different writer occupies the destination.
  $rename = @'
import ctypes, os, sys
cwd = -100  # AT_FDCWD
flags = 2 if sys.argv[3] == 'exchange' else 1  # RENAME_EXCHANGE or RENAME_NOREPLACE
libc = ctypes.CDLL(None, use_errno=True)
if libc.renameat2(cwd, os.fsencode(sys.argv[1]), cwd, os.fsencode(sys.argv[2]), flags):
    raise OSError(os.strerror(ctypes.get_errno()))
'@
  $operation = if ($Exchange) { 'exchange' } else { 'move' }
  & python3 -I -c $rename $Source $Destination $operation
  if ($LASTEXITCODE -ne 0) { throw '[mir-native-archive-lease-staged-rename]' }
}

function Write-MIRNativeArchiveLeaseRecord {
  param([Parameter(Mandatory)][Collections.IDictionary]$Record,[Parameter(Mandatory)][string]$Path)
  $temporary = $Path + '.' + [guid]::NewGuid().ToString('N') + '.tmp'
  try {
    $bytes = [Text.Encoding]::UTF8.GetBytes(($Record | ConvertTo-Json -Depth 20) + "`n")
    $stream = [IO.File]::Open($temporary, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write, [IO.FileShare]::None)
    try { $stream.Write($bytes); $stream.Flush($true) } finally { $stream.Dispose() }
    [IO.File]::Move($temporary, $Path, $true)
  } finally {
    if (Test-Path -LiteralPath $temporary -PathType Leaf) { [IO.File]::Delete($temporary) }
  }
}

function Get-MIRNativeArchiveLeaseRecord {
  param([Parameter(Mandatory)][string]$Path)
  if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { throw "Native archive lease journal is missing: $Path" }
  Assert-MIRLibraryPath $Path
  if ((Get-Item -LiteralPath $Path -Force).Length -gt 1MB) { throw '[mir-native-archive-lease-size]' }
  return Get-Content -LiteralPath $Path -Force -Raw -Encoding UTF8 | ConvertFrom-Json -AsHashtable -DateKind String
}

function Set-MIRNativeArchiveReplayPlacement {
  param([Collections.IDictionary]$Record,[switch]$UseReplay)
  $swap = $Record.menu_replay
  if (-not $IsLinux -or -not $Record.Contains('move_staged_archives') -or $Record.move_staged_archives -cne $true -or
      $swap -isnot [Collections.IDictionary] -or $swap.file_name -cnotmatch '^more-infinite-research_[0-9]+[.][0-9]+[.][0-9]+[.]zip$' -or
      $swap.file_name -cin @($Record.entries.file_name) -or $swap.staged_path -isnot [string]) {
    throw '[mir-native-archive-replay-record]'
  }
  $staged = [IO.Path]::GetFullPath($swap.staged_path)
  $outputPrefix = [IO.Path]::GetFullPath($Record.output_root).TrimEnd('/') + '/'
  $libraryPrefix = [IO.Path]::GetFullPath($Record.library).TrimEnd('/') + '/'
  if (-not $staged.StartsWith($outputPrefix,[StringComparison]::Ordinal) -or $staged.StartsWith($libraryPrefix,[StringComparison]::Ordinal) -or
      [IO.Path]::GetFileName($staged) -cne $swap.file_name) { throw '[mir-native-archive-replay-path]' }
  foreach ($kind in @('published','replay')) {
    if ($swap[$kind] -isnot [Collections.IDictionary] -or $swap[$kind].sha256 -cnotmatch '^[A-F0-9]{64}$' -or
        $swap[$kind].identity -cnotmatch '^LINUX:[0-9A-F]{16}:[0-9A-F]{16}$') { throw '[mir-native-archive-replay-identity]' }
  }
  if ($swap.published.sha256 -ceq $swap.replay.sha256 -or $swap.published.identity -ceq $swap.replay.identity) {
    throw '[mir-native-archive-replay-identity]'
  }
  $path = Join-Path $Record.library $swap.file_name
  $placement = @($swap.published,$swap.replay)
  if ($UseReplay) { [array]::Reverse($placement) }
  $paths = @($path,$staged)
  $hasPlacement = {
    param([int]$Index,[int]$ExpectedIndex)
    (Get-MIRImmutableInputSha256 -Path $paths[$Index]) -ceq $placement[$ExpectedIndex].sha256 -and
      (Get-MIRImmutableInputFileIdentity -Path $paths[$Index]) -ceq $placement[$ExpectedIndex].identity
  }
  foreach ($file in $paths) { Assert-MIRLibraryPath $file }
  if ((& $hasPlacement 0 0) -and (& $hasPlacement 1 1)) { return }
  if (-not (& $hasPlacement 0 1) -or -not (& $hasPlacement 1 0)) { throw '[mir-native-archive-replay-changed]' }
  Move-MIRNativeStagedArchive -Source $path -Destination $staged -Exchange
  if (-not (& $hasPlacement 0 0) -or -not (& $hasPlacement 1 1)) { throw '[mir-native-archive-replay-verification]' }
}

function Invoke-MIRNativeArchiveLeaseReplay {
  param([string]$LibraryDirectory,[IO.FileStream]$LibraryLock,$Published,$Replay,[scriptblock]$Action,[int]$WaitMilliseconds)
  $journalPath = Join-Path $LibraryDirectory '.mir-library-preview-archive.json'
  Assert-MIRBorrowedLibraryLock -Lock $LibraryLock -LockPath (Join-Path $LibraryDirectory '.mir-library.lock')
  Assert-MIRLibraryIdle -WaitMilliseconds $WaitMilliseconds
  $record = Get-MIRNativeArchiveLeaseRecord -Path $journalPath
  Assert-MIRNativeArchiveLeaseRecord -Record $record -LibraryDirectory $LibraryDirectory
  if ($record.state -cne 'active' -or $record.owner_pid -ne $PID -or
      $record.owner_started_utc -cne (Get-Process -Id $PID).StartTime.ToUniversalTime().ToString('o') -or $record.Contains('menu_replay')) {
    throw '[mir-native-archive-replay-owner]'
  }
  $name = [IO.Path]::GetFileName($Published.path)
  if ([IO.Path]::GetFullPath($Published.path) -cne (Join-Path $LibraryDirectory $name)) { throw '[mir-native-archive-replay-path]' }
  $record.menu_replay = [ordered]@{file_name=$name;staged_path=[string]$Replay.path}
  foreach ($side in @(@{kind='published';archive=$Published},@{kind='replay';archive=$Replay})) {
    Assert-MIRLibraryPath $side.archive.path
    $record.menu_replay[$side.kind] = [ordered]@{sha256=[string]$side.archive.sha256;identity=(Get-MIRImmutableInputFileIdentity -Path $side.archive.path)}
  }
  Set-MIRNativeArchiveReplayPlacement -Record $record
  Write-MIRNativeArchiveLeaseRecord -Record $record -Path $journalPath
  try {
    Set-MIRNativeArchiveReplayPlacement -Record $record -UseReplay
    & $Action
  } finally {
    Assert-MIRLibraryIdle -WaitMilliseconds $WaitMilliseconds
    Set-MIRNativeArchiveReplayPlacement -Record $record
    $record.Remove('menu_replay')
    Write-MIRNativeArchiveLeaseRecord -Record $record -Path $journalPath
  }
}

function Assert-MIRNativeArchiveLeaseRecord {
  param([Parameter(Mandatory)][Collections.IDictionary]$Record,[Parameter(Mandatory)][string]$LibraryDirectory)
  $output = [IO.Path]::GetFullPath([string]$Record.output_root).TrimEnd('\','/')
  $outputPrefix = $output + [IO.Path]::DirectorySeparatorChar
  $repo = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../..')).TrimEnd('\','/')
  $repoPrefix = $repo + [IO.Path]::DirectorySeparatorChar
  $pathComparison = if ($IsWindows) { [StringComparison]::OrdinalIgnoreCase } else { [StringComparison]::Ordinal }
  $identityPattern = if ($IsLinux) { '^LINUX:[0-9A-F]{16}:[0-9A-F]{16}$' } else { '^[A-F0-9]{8}:[A-F0-9]{16}$' }
  $movesStaged = $Record.Contains('move_staged_archives') -and $Record.move_staged_archives -ceq $true
  Assert-MIRLibraryPath $output
  if (-not $output.StartsWith($repoPrefix,$pathComparison) -or
      [string]$Record.receipt_path -cne [IO.Path]::GetFullPath((Join-Path $output 'direct-library-archive-lease-receipt.json')) -or
      $Record.kind -cne 'MIRNativeArchiveLeaseV1' -or [int]$Record.schema -ne 1 -or
      [IO.Path]::GetFullPath([string]$Record.library) -cne [IO.Path]::GetFullPath($LibraryDirectory) -or
      ($Record.Contains('move_staged_archives') -and $Record.move_staged_archives -isnot [bool]) -or
      $Record.entries -isnot [array]) {
    throw '[mir-native-archive-lease-identity]'
  }
  $names = @($Record.entries | ForEach-Object { [string]$_.file_name })
  if ($movesStaged) {
    if (-not $IsLinux -or $names.Count -lt 1 -or $names.Count -gt 8 -or
        @($names | Where-Object { $_ -cnotmatch $script:MIRNativeStagedArchiveName }).Count -or
        @($names | Sort-Object -Unique).Count -ne $names.Count) { throw '[mir-native-archive-lease-staged-members]' }
  } elseif ($names.Count -ne $script:MIRNativeArchiveLeaseNames.Count -or
      (@($names | Sort-Object -Unique) -join '|') -cne (@($script:MIRNativeArchiveLeaseNames | Sort-Object) -join '|')) {
    throw '[mir-native-archive-lease-members]'
  }
  foreach ($row in $Record.entries) {
    if ($row.original_exists -isnot [bool] -or $row.unchanged -isnot [bool] -or
        $row.candidate_bytes -isnot [long] -or $row.original_bytes -isnot [long]) {
      throw '[mir-native-archive-lease-entry-type]'
    }
    $unchanged = [bool]$row.unchanged
    $candidateTemp = [string]$row.candidate_temp
    $backupPath = [string]$row.backup_path
    if ($movesStaged -and ($row.original_exists -ne $unchanged -or
        [string]$row.candidate_source -cne (Join-Path $output ([string]$row.file_name)))) {
      throw '[mir-native-archive-lease-staged-source]'
    }
    $validCandidateTemp = $false
    if ($unchanged) {
      $validCandidateTemp = -not [bool]$row.original_exists -or $candidateTemp -ceq ''
    } elseif ($movesStaged) {
      $validCandidateTemp = $candidateTemp -ceq [string]$row.candidate_source
    } elseif ($candidateTemp) {
      $fullTemp = [IO.Path]::GetFullPath($candidateTemp)
      $validCandidateTemp = [IO.Path]::GetDirectoryName($fullTemp) -ceq [IO.Path]::GetFullPath($LibraryDirectory) -and
        [IO.Path]::GetFileName($fullTemp) -cmatch ('^' + [regex]::Escape([string]$row.file_name) + '[.]mir-preview-[0-9a-f]{32}[.]tmp$')
    }
    $validBackup = $false
    if ([bool]$row.original_exists -and -not $unchanged -and $backupPath) {
      $fullBackup = [IO.Path]::GetFullPath($backupPath)
      $validBackup = $fullBackup.StartsWith($outputPrefix,$pathComparison) -and
        [IO.Path]::GetFileName($fullBackup) -ceq ([string]$row.file_name + '.original')
    } elseif (-not [bool]$row.original_exists -or $unchanged) { $validBackup = $backupPath -ceq '' }
    $validHashes = [string]$row.candidate_sha256 -cmatch '^[A-F0-9]{64}$' -and
      [string]$row.candidate_identity -cmatch $identityPattern
    if (-not $validHashes -or -not $validCandidateTemp -or -not $validBackup -or
        ([bool]$row.original_exists -and ([string]$row.original_sha256 -cnotmatch '^[A-F0-9]{64}$' -or
          [string]$row.original_identity -cnotmatch $identityPattern)) -or
        (-not [bool]$row.original_exists -and ($row.original_sha256 -cne '' -or $row.original_identity -cne '')) -or
        ($unchanged -and (-not [bool]$row.original_exists -or [string]$row.original_sha256 -cne [string]$row.candidate_sha256 -or
          [string]$row.original_identity -cne [string]$row.candidate_identity))) {
      throw '[mir-native-archive-lease-entry]'
    }
  }
}

function Restore-MIRNativeArchiveLeaseRecord {
  param(
    [Parameter(Mandatory)][Collections.IDictionary]$Record,
    [Parameter(Mandatory)][string]$JournalPath,
    [Parameter(Mandatory)][string]$LibraryDirectory
  )
  if ([IO.Path]::GetFullPath($JournalPath) -cne [IO.Path]::GetFullPath((Join-Path $LibraryDirectory '.mir-library-preview-archive.json'))) {
    throw '[mir-native-archive-lease-journal-path]'
  }
  Assert-MIRLibraryIdle -WaitMilliseconds 3000
  Assert-MIRNativeArchiveLeaseRecord -Record $Record -LibraryDirectory $LibraryDirectory
  $movesStaged = $Record.Contains('move_staged_archives') -and $Record.move_staged_archives -ceq $true
  $operations = [Collections.Generic.List[object]]::new()
  foreach ($row in $Record.entries) {
    $destination = Join-Path $LibraryDirectory ([string]$row.file_name)
    if (Test-Path -LiteralPath $destination) {
      Assert-MIRLibraryPath $destination
      if ((Get-Item -LiteralPath $destination).PSIsContainer) { throw '[mir-native-archive-lease-target-type]' }
      $destinationHash = Get-MIRImmutableInputSha256 -Path $destination
      $destinationIdentity = Get-MIRImmutableInputFileIdentity -Path $destination
    } else { $destinationHash = ''; $destinationIdentity = '' }
    $backupExists = [bool]$row.original_exists -and -not [bool]$row.unchanged -and (Test-Path -LiteralPath ([string]$row.backup_path) -PathType Leaf)
    if ($backupExists) {
      Assert-MIRLibraryPath ([string]$row.backup_path)
      if ((Get-MIRImmutableInputSha256 -Path ([string]$row.backup_path)) -cne [string]$row.original_sha256 -or
          (Get-MIRImmutableInputFileIdentity -Path ([string]$row.backup_path)) -cne [string]$row.original_identity -or
          (Get-Item -LiteralPath ([string]$row.backup_path)).Length -ne [long]$row.original_bytes) {
        throw '[mir-native-archive-lease-backup-changed]'
      }
    }
    $isOriginal = [bool]$row.original_exists -and $destinationHash -ceq [string]$row.original_sha256 -and $destinationIdentity -ceq [string]$row.original_identity
    $isCandidate = $destinationHash -ceq [string]$row.candidate_sha256 -and $destinationIdentity -ceq [string]$row.candidate_identity
    if ($destinationHash -and -not $isOriginal -and -not $isCandidate) { throw '[mir-native-archive-lease-target-changed]' }
    if ($isOriginal -and (Get-Item -LiteralPath $destination).Length -ne [long]$row.original_bytes) { throw '[mir-native-archive-lease-original-size]' }
    if ($isCandidate -and (Get-Item -LiteralPath $destination).Length -ne [long]$row.candidate_bytes) { throw '[mir-native-archive-lease-candidate-size]' }
    if ($isOriginal -and $backupExists) { throw '[mir-native-archive-lease-duplicate-original]' }
    if ([bool]$row.original_exists -and -not $isOriginal -and -not $backupExists) { throw '[mir-native-archive-lease-original-unrecoverable]' }
    if (-not [bool]$row.original_exists -and $backupExists) { throw '[mir-native-archive-lease-unexpected-backup]' }
    $tempExists = [string]$row.candidate_temp -and (Test-Path -LiteralPath ([string]$row.candidate_temp) -PathType Leaf)
    if ($movesStaged -and -not $row.unchanged -and ($tempExists -eq $isCandidate -or
        (-not $tempExists -and (Test-Path -LiteralPath ([string]$row.candidate_temp))))) {
      throw '[mir-native-archive-lease-staged-location]'
    }
    if ($tempExists) {
      Assert-MIRLibraryPath ([string]$row.candidate_temp)
      if ((Get-MIRImmutableInputSha256 -Path ([string]$row.candidate_temp)) -cne [string]$row.candidate_sha256 -or
          (Get-MIRImmutableInputFileIdentity -Path ([string]$row.candidate_temp)) -cne [string]$row.candidate_identity) {
        throw '[mir-native-archive-lease-temp-changed]'
      }
    }
    $operations.Add([pscustomobject]@{row=$row;destination=$destination;is_original=$isOriginal;is_candidate=$isCandidate;backup_exists=$backupExists;temp_exists=$tempExists})
  }

  if ($Record.Contains('menu_replay')) { Set-MIRNativeArchiveReplayPlacement -Record $Record }

  foreach ($operation in $operations) {
    $row = $operation.row
    if ($movesStaged) {
      if (-not $row.unchanged -and $operation.is_candidate) {
        Move-MIRNativeStagedArchive -Source $operation.destination -Destination ([string]$row.candidate_temp)
      }
    } elseif ($operation.backup_exists) {
      if ($operation.is_candidate) { [IO.File]::Delete($operation.destination) }
      [IO.File]::Move([string]$row.backup_path, $operation.destination, $false)
    } elseif (-not [bool]$row.original_exists -and $operation.is_candidate) {
      [IO.File]::Delete($operation.destination)
    }
    if (-not $movesStaged -and $operation.temp_exists) { [IO.File]::Delete([string]$row.candidate_temp) }
  }

  foreach ($row in $Record.entries) {
    $destination = Join-Path $LibraryDirectory ([string]$row.file_name)
    if ([bool]$row.original_exists) {
      if (-not (Test-Path -LiteralPath $destination -PathType Leaf) -or
          (Get-MIRImmutableInputSha256 -Path $destination) -cne [string]$row.original_sha256 -or
          (Get-MIRImmutableInputFileIdentity -Path $destination) -cne [string]$row.original_identity -or
          (Get-Item -LiteralPath $destination).Length -ne [long]$row.original_bytes) {
        throw '[mir-native-archive-lease-restore-verification]'
      }
    } elseif (Test-Path -LiteralPath $destination) { throw '[mir-native-archive-lease-absence-verification]' }
    if ($movesStaged -and -not $row.unchanged -and
        ((Get-MIRImmutableInputSha256 -Path $row.candidate_temp) -cne $row.candidate_sha256 -or
         (Get-MIRImmutableInputFileIdentity -Path $row.candidate_temp) -cne $row.candidate_identity)) {
      throw '[mir-native-archive-lease-staged-restore-verification]'
    }
  }
  $Record.state = 'completed'
  $Record.completed_utc = [DateTime]::UtcNow.ToString('o')
  $Record.owner_pid = $null
  $Record.terminal_record_sha256 = Get-MIRImmutableInputRecordSha256 -Record $Record
  Write-MIRNativeArchiveLeaseRecord -Record $Record -Path ([string]$Record.receipt_path)
  if (Test-Path -LiteralPath $JournalPath -PathType Leaf) { [IO.File]::Delete($JournalPath) }
}

function Start-MIRNativeArchiveLease {
  [CmdletBinding()]
  param(
    [Parameter(Mandatory)][string]$LibraryDirectory,
    [Parameter(Mandatory)][string]$OutputRoot,
    [Parameter(Mandatory)][Collections.IDictionary[]]$ArchiveSources,
    [switch]$MoveStagedArchives
  )
  $library = (Resolve-Path -LiteralPath $LibraryDirectory).Path
  $output = (Resolve-Path -LiteralPath $OutputRoot).Path
  Assert-MIRLibraryPath $library
  Assert-MIRLibraryPath $output
  $repo = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../..')).TrimEnd('\','/')
  $repoPrefix = $repo + [IO.Path]::DirectorySeparatorChar
  $pathComparison = if ($IsWindows) { [StringComparison]::OrdinalIgnoreCase } else { [StringComparison]::Ordinal }
  if (-not $output.StartsWith($repoPrefix,$pathComparison)) { throw '[mir-native-archive-lease-output-outside-checkout]' }
  if ([IO.Path]::GetPathRoot($library) -cne [IO.Path]::GetPathRoot($output)) { throw '[mir-native-archive-lease-volume]' }
  if ($MoveStagedArchives) {
    if (-not $IsLinux) { throw '[mir-native-archive-lease-staged-platform]' }
    $libraryMount = & findmnt -T $library --noheadings --output ID
    $outputMount = & findmnt -T $output --noheadings --output ID
    if ($LASTEXITCODE -ne 0 -or "$libraryMount" -cnotmatch '^\s*[0-9]+\s*$' -or $libraryMount -cne $outputMount) {
      throw '[mir-native-archive-lease-staged-mount]'
    }
  }
  Assert-MIRLibraryIdle -WaitMilliseconds 3000
  $lockPath = Join-Path $library '.mir-library-preview-archive.lock'
  $journalPath = Join-Path $library '.mir-library-preview-archive.json'
  if (Test-Path -LiteralPath $lockPath) { Assert-MIRLibraryPath $lockPath }
  if (Test-Path -LiteralPath $journalPath) { Assert-MIRLibraryPath $journalPath }
  try { $lock = [IO.File]::Open($lockPath, [IO.FileMode]::OpenOrCreate, [IO.FileAccess]::ReadWrite, [IO.FileShare]::None) }
  catch { throw '[mir-native-archive-lease-busy]' }
  $lease = $null
  $libraryLock = $null
  $preStaged = [Collections.Generic.List[object]]::new()
  $sourceHandles = [Collections.Generic.List[object]]::new()
  try {
    Assert-MIRLibraryIdle -WaitMilliseconds 3000
    if ($MoveStagedArchives) {
      $libraryLockPath = Join-Path $library '.mir-library.lock'
      if (Test-Path -LiteralPath $libraryLockPath) { Assert-MIRLibraryPath $libraryLockPath }
      $libraryLock = [IO.File]::Open($libraryLockPath, [IO.FileMode]::OpenOrCreate, [IO.FileAccess]::ReadWrite, [IO.FileShare]::None)
      Assert-MIRLibraryIdle -WaitMilliseconds 3000
      Restore-MIRAbandonedLibraryActivation -LibraryDirectory $library
    }
    if (Test-Path -LiteralPath $journalPath) {
      $old = Get-MIRNativeArchiveLeaseRecord -Path $journalPath
      if (-not $MoveStagedArchives -and $old.Contains('move_staged_archives')) { throw '[mir-native-archive-lease-staged-recovery-required]' }
      $owner = Get-Process -Id ([int]$old.owner_pid) -ErrorAction SilentlyContinue
      if ($null -ne $owner -and $owner.StartTime.ToUniversalTime().ToString('o') -ceq [string]$old.owner_started_utc) {
        throw '[mir-native-archive-lease-owner-alive]'
      }
      Restore-MIRNativeArchiveLeaseRecord -Record $old -JournalPath $journalPath -LibraryDirectory $library
    }
    $backupRoot = Join-Path $output 'direct-library-originals'
    $names = @($ArchiveSources | ForEach-Object { [string]$_.file_name })
    if ($MoveStagedArchives) {
      if ($names.Count -lt 1 -or $names.Count -gt 8 -or
          @($names | Where-Object { $_ -cnotmatch $script:MIRNativeStagedArchiveName }).Count -or
          @($names | Sort-Object -Unique).Count -ne $names.Count) { throw '[mir-native-archive-lease-staged-members]' }
    } else {
      if ($names.Count -ne $script:MIRNativeArchiveLeaseNames.Count -or
          (@($names | Sort-Object -Unique) -join '|') -cne (@($script:MIRNativeArchiveLeaseNames | Sort-Object) -join '|')) {
        throw '[mir-native-archive-lease-source-members]'
      }
      if (Test-Path -LiteralPath $backupRoot) { throw '[mir-native-archive-lease-output-exists]' }
      $null = [IO.Directory]::CreateDirectory($backupRoot)
    }
    $entries = [Collections.Generic.List[object]]::new()
    foreach ($input in $ArchiveSources) {
      $fileName = [string]$input.file_name
      $candidate = (Resolve-Path -LiteralPath ([string]$input.source_path)).Path
      Assert-MIRLibraryPath $candidate
      if ($MoveStagedArchives -and $candidate -cne (Join-Path $output $fileName)) { throw '[mir-native-archive-lease-staged-source]' }
      $candidatePrefix = $library.TrimEnd([IO.Path]::DirectorySeparatorChar,[IO.Path]::AltDirectorySeparatorChar) + [IO.Path]::DirectorySeparatorChar
      if ($candidate.StartsWith($candidatePrefix,$pathComparison)) { throw "[mir-native-archive-lease-source-in-library] $fileName" }
      $candidateSha = ([string]$input.sha256).ToUpperInvariant()
      if ($candidateSha -cnotmatch '^[A-F0-9]{64}$' -or (Get-MIRImmutableInputSha256 -Path $candidate) -cne $candidateSha) {
        throw "[mir-native-archive-lease-candidate-hash] $fileName"
      }
      $sourceHandle = [IO.File]::Open($candidate,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read)
      $sourceHandles.Add($sourceHandle)
      $destination = Join-Path $library $fileName
      $originalExists = Test-Path -LiteralPath $destination -PathType Leaf
      if ((Test-Path -LiteralPath $destination) -and -not $originalExists) { throw "[mir-native-archive-lease-target-type] $fileName" }
      if ($originalExists) {
        Assert-MIRLibraryPath $destination
        $originalSha = Get-MIRImmutableInputSha256 -Path $destination
        $originalIdentity = Get-MIRImmutableInputFileIdentity -Path $destination
        $originalBytes = (Get-Item -LiteralPath $destination).Length
      } else { $originalSha = ''; $originalIdentity = ''; $originalBytes = 0L }
      $unchanged = $originalExists -and $originalSha -ceq $candidateSha
      if ($MoveStagedArchives -and (($originalExists -and -not $unchanged) -or
          ($input.Contains('original_sha256') -and [string]$input.original_sha256 -cne $originalSha))) {
        throw "[mir-native-archive-lease-staged-conflict] $fileName"
      }
      $candidateTemp = ''
      $candidateIdentity = if ($unchanged) { $originalIdentity } else {
        if ($MoveStagedArchives) {
          $candidateTemp = $candidate
          Get-MIRImmutableInputFileIdentity -Path $candidate
        } else {
          $candidateTemp = Join-Path $library ($fileName + '.mir-preview-' + [guid]::NewGuid().ToString('N') + '.tmp')
          [IO.File]::Copy($candidate, $candidateTemp, $false)
          $stagedIdentity = Get-MIRImmutableInputFileIdentity -Path $candidateTemp
          $preStaged.Add([pscustomobject]@{path=$candidateTemp;sha256=$candidateSha;identity=$stagedIdentity})
          if ((Get-MIRImmutableInputSha256 -Path $candidateTemp) -cne $candidateSha) { throw "[mir-native-archive-lease-stage-hash] $fileName" }
          $stagedIdentity
        }
      }
      $backupPath = if ($originalExists -and -not $unchanged) { Join-Path $backupRoot ($fileName + '.original') } else { '' }
      $entries.Add([ordered]@{
        file_name=$fileName;candidate_sha256=$candidateSha;candidate_bytes=[long](Get-Item -LiteralPath $candidate).Length
        candidate_source=$candidate;candidate_temp=$candidateTemp;candidate_identity=$candidateIdentity
        original_exists=[bool]$originalExists;original_sha256=$originalSha;original_bytes=[long]$originalBytes
        original_identity=$originalIdentity;backup_path=$backupPath;unchanged=[bool]$unchanged;state='prepared'
      })
    }
    foreach ($row in $entries) {
      if ($row.unchanged) { continue }
      if ($row.original_exists) {
        if ([IO.Path]::GetPathRoot([string]$row.backup_path) -cne [IO.Path]::GetPathRoot($library)) { throw '[mir-native-archive-lease-backup-volume]' }
      }
    }
    $record = [ordered]@{
      schema=1;kind='MIRNativeArchiveLeaseV1';state='prepared';library=$library;output_root=$output
      owner_pid=$PID;owner_started_utc=(Get-Process -Id $PID).StartTime.ToUniversalTime().ToString('o')
      started_utc=[DateTime]::UtcNow.ToString('o');receipt_path=(Join-Path $output 'direct-library-archive-lease-receipt.json')
      entries=@($entries.ToArray())
    }
    if ($MoveStagedArchives) { $record.move_staged_archives = $true }
    Assert-MIRNativeArchiveLeaseRecord -Record $record -LibraryDirectory $library
    $lease = [pscustomobject]@{record=$record;journal_path=$journalPath;library=$library;lock=$lock;library_lock=$libraryLock;closed=$false}
    $lease | Add-Member -NotePropertyName source_handles -NotePropertyValue $sourceHandles
    Write-MIRNativeArchiveLeaseRecord -Record $record -Path $journalPath
    Write-MIRNativeArchiveLeaseRecord -Record $record -Path (Join-Path $output 'direct-library-archive-lease-prepared.json')
    foreach ($row in $record.entries) {
      if ($row.unchanged) { continue }
      $row.state = 'installing';$record.state = 'installing'
      Write-MIRNativeArchiveLeaseRecord -Record $record -Path $journalPath
      if ($row.original_exists) { [IO.File]::Move((Join-Path $library $row.file_name), [string]$row.backup_path, $false) }
      if ($MoveStagedArchives) {
        Move-MIRNativeStagedArchive -Source ([string]$row.candidate_temp) -Destination (Join-Path $library $row.file_name)
      } else {
        [IO.File]::Move([string]$row.candidate_temp, (Join-Path $library $row.file_name), $false)
      }
      if ((Get-MIRImmutableInputSha256 -Path (Join-Path $library $row.file_name)) -cne [string]$row.candidate_sha256 -or
          (Get-MIRImmutableInputFileIdentity -Path (Join-Path $library $row.file_name)) -cne [string]$row.candidate_identity) {
        throw "[mir-native-archive-lease-installed-identity] $($row.file_name)"
      }
      $row.state = 'installed';Write-MIRNativeArchiveLeaseRecord -Record $record -Path $journalPath
    }
    $record.state = 'active';Write-MIRNativeArchiveLeaseRecord -Record $record -Path $journalPath
    Write-MIRNativeArchiveLeaseRecord -Record $record -Path (Join-Path $output 'direct-library-archive-lease-prepared.json')
    return $lease
  } catch {
    $setupFailure = $_.Exception
    if ($null -ne $lease) {
      try { Restore-MIRNativeArchiveLeaseRecord -Record $lease.record -JournalPath $journalPath -LibraryDirectory $library }
      catch {
        $restoreFailure = $_.Exception
        foreach ($handle in $sourceHandles) { $handle.Dispose() }
        if ($libraryLock) { $libraryLock.Dispose() }
        $lock.Dispose()
        throw [InvalidOperationException]::new(
          "[mir-native-archive-lease-restoration-failed] setup failed: $($setupFailure.Message); restoration failed: $($restoreFailure.Message). The journal and verified backups were retained.",
          $restoreFailure
        )
      }
    } else {
      foreach ($staged in $preStaged) {
        if ((Test-Path -LiteralPath $staged.path -PathType Leaf) -and
            (Get-MIRImmutableInputSha256 -Path $staged.path) -ceq $staged.sha256 -and
            (Get-MIRImmutableInputFileIdentity -Path $staged.path) -ceq $staged.identity) {
          [IO.File]::Delete($staged.path)
        }
      }
    }
    foreach ($handle in $sourceHandles) { $handle.Dispose() }
    if ($libraryLock) { $libraryLock.Dispose() }
    $lock.Dispose()
    throw $setupFailure
  }
}

function Complete-MIRNativeArchiveLease {
  [CmdletBinding()]
  param([Parameter(Mandatory)]$Lease)
  if ($Lease.closed) { throw '[mir-native-archive-lease-closed]' }
  try {
    if ([int]$Lease.record.owner_pid -ne $PID) { throw '[mir-native-archive-lease-owner]' }
    if ($Lease.library_lock) {
      $journal = Get-MIRNativeArchiveLeaseRecord -Path $Lease.journal_path
      if ($journal.owner_pid -ne $PID -or $journal.owner_started_utc -cne $Lease.record.owner_started_utc -or
          $journal.output_root -cne $Lease.record.output_root) { throw '[mir-native-archive-lease-owner]' }
      $Lease.record = $journal
      # A staged activation borrows this lock. Its controls must be restored
      # before the selected archive is moved back out of the direct library.
      if (Test-Path -LiteralPath (Join-Path $Lease.library '.mir-active-profile.json')) { throw '[mir-native-archive-lease-activation-unrestored]' }
    }
    Restore-MIRNativeArchiveLeaseRecord -Record $Lease.record -JournalPath $Lease.journal_path -LibraryDirectory $Lease.library
    return [pscustomobject]$Lease.record
  } finally {
    $Lease.closed = $true
    foreach ($handle in @($Lease.source_handles)) { $handle.Dispose() }
    if ($Lease.library_lock) { $Lease.library_lock.Dispose() }
    $Lease.lock.Dispose()
  }
}
