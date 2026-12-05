# MIR4-CANONICAL-DEVELOPMENT-HEALTH-CHECK
[CmdletBinding()]
param(
  [string]$RepoRoot = '',
  [ValidateSet('Report','Hook','AdmitOutput','RecoverOutput')][string]$Mode = 'Report',
  [switch]$AsJson,
  [string]$OutputPath = '',
  [string[]]$AdditionalOutputPaths = @(),
  [ValidateRange(0, [long]::MaxValue)][long]$PlannedBytes = 0,
  [ValidateRange(0, [long]::MaxValue)][long]$OutstandingBytes = 0,
  [scriptblock]$RunBatch,
  [switch]$ManagedPackageWriter,
  [string]$RecoveryBatchId = '',
  [string]$RecoveryReference = '',
  [ValidateRange(1, 60)][int]$MaxScanSeconds = 15,
  [ValidateRange(1, 100000)][int]$MaxEntriesPerRoot = 10000,
  [ValidateRange(1, 128)][int]$MaxWorktrees = 16,
  [ValidateRange(1, 512)][int]$MaxBranches = 128,
  [ValidateRange(1, 3650)][int]$OldWorktreeDays = 14,
  [ValidateRange(1, 3650)][int]$OldBranchDays = 30,
  [ValidateRange(0, 65536)][int]$BuildBudgetMiB = 16384,
  [ValidateRange(0, 65536)][int]$DistBudgetMiB = 4096,
  [ValidateRange(1, 65536)][int]$MinimumFreeMiB = 20480,
  [datetime]$NowUtc = [datetime]::UtcNow
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$comparison = if ($IsWindows) { [StringComparison]::OrdinalIgnoreCase } else { [StringComparison]::Ordinal }

function Resolve-MIRDevelopmentHealthRepoRoot {
  param([Parameter(Mandatory)][AllowEmptyString()][string]$Candidate)
  if ([string]::IsNullOrWhiteSpace($Candidate)) { $Candidate = Join-Path $PSScriptRoot '../../..' }
  if (-not (Test-Path -LiteralPath $Candidate -PathType Container)) { throw "Repository root is absent: $Candidate" }
  $resolved = (Resolve-Path -LiteralPath $Candidate).Path.TrimEnd([IO.Path]::DirectorySeparatorChar, [IO.Path]::AltDirectorySeparatorChar)
  $gitRoot = @(& git -C $resolved rev-parse --show-toplevel 2>$null)
  if ($LASTEXITCODE -ne 0 -or $gitRoot.Count -ne 1 -or [string]::IsNullOrWhiteSpace([string]$gitRoot[0])) { throw "Repository root is not a readable Git worktree: $resolved" }
  $canonical = (Resolve-Path -LiteralPath ([string]$gitRoot[0])).Path.TrimEnd([IO.Path]::DirectorySeparatorChar, [IO.Path]::AltDirectorySeparatorChar)
  if (-not $canonical.Equals($resolved, $comparison)) { throw "Repository root must name the Git worktree root, not a descendant: $resolved" }
  return $canonical
}

function Invoke-MIRDevelopmentHealthGit {
  param([Parameter(Mandatory)][string]$Repository,[Parameter(Mandatory)][string[]]$Arguments)
  $lines = @(& git -C $Repository @Arguments 2>$null)
  return [pscustomobject]@{ succeeded = ($LASTEXITCODE -eq 0); lines = @($lines | ForEach-Object { [string]$_ }) }
}

function Get-MIRDevelopmentHealthAgeDays {
  param([Parameter(Mandatory)][long]$UnixSeconds,[Parameter(Mandatory)][datetime]$Now)
  try { return [Math]::Max(0,[int][Math]::Floor(($Now.ToUniversalTime() - [DateTimeOffset]::FromUnixTimeSeconds($UnixSeconds).UtcDateTime).TotalDays)) } catch { return $null }
}

function Get-MIRDevelopmentHealthDirtyState {
  param([Parameter(Mandatory)][string]$Repository,[ValidateRange(1,256)][int]$ExampleLimit=12)
  $status = Invoke-MIRDevelopmentHealthGit -Repository $Repository -Arguments @('status','--porcelain=v1','--untracked-files=normal')
  if (-not $status.succeeded) { return [pscustomobject]@{ readable=$false; count=$null; examples=@(); operations=@() } }
  # An index may be byte-clean while Git still waits for a merge/rebase/cherry-pick
  # commit. Check the per-worktree Git directory instead of guessing from porcelain.
  $gitPath=Invoke-MIRDevelopmentHealthGit -Repository $Repository -Arguments @('rev-parse','--git-path','MERGE_HEAD')
  $operations=@()
  if($gitPath.succeeded-and$gitPath.lines.Count-eq1){
    $mergePath=if([IO.Path]::IsPathRooted([string]$gitPath.lines[0])){[string]$gitPath.lines[0]}else{Join-Path $Repository ([string]$gitPath.lines[0])}
    $gitStateRoot=Split-Path -Parent ([IO.Path]::GetFullPath($mergePath))
    foreach($name in @('MERGE_HEAD','CHERRY_PICK_HEAD','REVERT_HEAD','BISECT_LOG')){
      if(Test-Path -LiteralPath (Join-Path $gitStateRoot $name) -PathType Leaf){$operations+=switch($name){'MERGE_HEAD'{'merge'}'CHERRY_PICK_HEAD'{'cherry-pick'}'REVERT_HEAD'{'revert'}'BISECT_LOG'{'bisect'}}}
    }
    foreach($name in @('rebase-merge','rebase-apply')){
      if(Test-Path -LiteralPath (Join-Path $gitStateRoot $name) -PathType Container){$operations+='rebase'}
    }
  }else{$operations+='git-state-unreadable'}
  return [pscustomobject]@{ readable=$true; count=@($status.lines).Count; examples=@($status.lines | Select-Object -First $ExampleLimit); operations=@($operations|Sort-Object -Unique) }
}

function Get-MIRDevelopmentHealthBoundedDirectorySize {
  param(
    [Parameter(Mandatory)][string]$Root,
    [Parameter(Mandatory)][Diagnostics.Stopwatch]$Stopwatch,
    [ValidateRange(1,60000)][int]$MaxMilliseconds,
    [ValidateRange(1,100000)][int]$MaxEntries
  )
  if (-not (Test-Path -LiteralPath $Root -PathType Container)) {
    return [pscustomobject]@{ path=$Root; exists=$false; bytes=[int64]0; bytes_is_lower_bound=$false; entries=0; complete=$true; limit='absent'; reparse_points_skipped=0; errors=0 }
  }
  $rootItem = Get-Item -LiteralPath $Root -Force
  if (($rootItem.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) {
    return [pscustomobject]@{ path=$Root; exists=$true; bytes=[int64]0; bytes_is_lower_bound=$true; entries=0; complete=$false; limit='root-reparse-point'; reparse_points_skipped=1; errors=0 }
  }
  $pending = [Collections.Generic.Stack[string]]::new();$pending.Push($rootItem.FullName)
  [int64]$bytes=0;$entries=0;$reparsePoints=0;$errors=0;$limit=''
  while($pending.Count -gt 0) {
    if($Stopwatch.ElapsedMilliseconds -ge $MaxMilliseconds){$limit='time-budget';break}
    $directory=$pending.Pop()
    try {
      foreach($child in [IO.DirectoryInfo]::new($directory).EnumerateFileSystemInfos()) {
        if($Stopwatch.ElapsedMilliseconds -ge $MaxMilliseconds){$limit='time-budget';break}
        $entries++;if($entries -gt $MaxEntries){$limit='entry-budget';break}
        try {
          # Enumeration supplies cached metadata. Recheck it before counting
          # an entry so disappearance or a replacement does not go unnoticed.
          $child.Refresh()
          $attributes=$child.Attributes
          if([int]$attributes -eq -1){$errors++;continue}
          if(($attributes -band [IO.FileAttributes]::ReparsePoint)-ne 0){$reparsePoints++;continue}
          if(($attributes -band [IO.FileAttributes]::Directory)-ne 0){$pending.Push($child.FullName)}
          elseif($child -is [IO.FileInfo]){$bytes+=[int64]$child.Length}
          else{$errors++}
        } catch {$errors++}
      }
    } catch {$errors++}
    if(-not[string]::IsNullOrWhiteSpace($limit)){break}
  }
  # Unreadable or disappearing entries make the sum incomplete even when the
  # time and entry budgets were not exhausted. Never report that lower bound
  # as proof that the directory is within its disk budget.
  if([string]::IsNullOrWhiteSpace($limit)-and$errors-gt0){$limit='read-errors'}
  $complete=[string]::IsNullOrWhiteSpace($limit)
  return [pscustomobject]@{ path=$rootItem.FullName; exists=$true; bytes=$bytes; bytes_is_lower_bound=(-not$complete); entries=$entries; complete=$complete; limit=if($complete){'none'}else{$limit}; reparse_points_skipped=$reparsePoints; errors=$errors }
}

function Get-MIRDevelopmentHealthWorktrees {
  param(
    [Parameter(Mandatory)][string]$Repository,[Parameter(Mandatory)][string]$CurrentRoot,
    [ValidateRange(1,128)][int]$Limit,[ValidateRange(1,3650)][int]$OldDays,[Parameter(Mandatory)][datetime]$Now,[bool]$IncludeUniqueCommitCounts = $true
  )
  $listed=Invoke-MIRDevelopmentHealthGit -Repository $Repository -Arguments @('worktree','list','--porcelain')
  if(-not$listed.succeeded){return [pscustomobject]@{readable=$false;truncated=$false;rows=@()}}
  $records=[Collections.Generic.List[object]]::new();$current=$null
  foreach($line in @($listed.lines)+@('')) {
    if([string]::IsNullOrWhiteSpace($line)){if($null-ne$current){$records.Add([pscustomobject]$current);$current=$null};continue}
    if($line.StartsWith('worktree ')){if($null-ne$current){$records.Add([pscustomobject]$current)};$current=[ordered]@{path=$line.Substring(9);head='';branch='';detached=$false;prunable=$false}}
    elseif($null-ne$current-and$line.StartsWith('HEAD ')){$current.head=$line.Substring(5)}
    elseif($null-ne$current-and$line.StartsWith('branch ')){$current.branch=$line.Substring(7).Replace('refs/heads/','')}
    elseif($null-ne$current-and$line-eq'detached'){$current.detached=$true}
    elseif($null-ne$current-and$line.StartsWith('prunable')){$current.prunable=$true}
  }
  $rows=[Collections.Generic.List[object]]::new();$truncated=$records.Count-gt$Limit
  foreach($record in @($records|Select-Object -First $Limit)) {
    $resolvedPath=$record.path
    try {
      $exists=Test-Path -LiteralPath $record.path -PathType Container
      if($exists){$resolvedPath=(Resolve-Path -LiteralPath $record.path).Path.TrimEnd([IO.Path]::DirectorySeparatorChar,[IO.Path]::AltDirectorySeparatorChar)}
    } catch [System.UnauthorizedAccessException] {
      # A different account can register a private worktree in this shared
      # Git store. Its existence and custody are unknown to this process.
      $exists=$null
    }
    $isCurrent=$exists-and$resolvedPath.Equals($CurrentRoot,$comparison)
    $dirty=if($exists){Get-MIRDevelopmentHealthDirtyState -Repository $resolvedPath}else{[pscustomobject]@{readable=$false;count=$null;examples=@();operations=@()}}
    $lastCommit=if($exists){Invoke-MIRDevelopmentHealthGit -Repository $resolvedPath -Arguments @('log','-1','--format=%ct')}else{$null}
    $commitSeconds=if($null-ne$lastCommit-and$lastCommit.succeeded-and$lastCommit.lines.Count-eq1-and$lastCommit.lines[0]-match'^\d+$'){[long]$lastCommit.lines[0]}else{$null}
    $ageDays=if($null-ne$commitSeconds){Get-MIRDevelopmentHealthAgeDays -UnixSeconds $commitSeconds -Now $Now}else{$null}
    # A fresh worktree can be checked out at an old commit. Its per-worktree
    # .git file is created by `git worktree add`, so use that age for cleanup
    # review instead of treating the commit date as the worktree's age.
    $worktreeGit=if($exists){Get-Item -LiteralPath (Join-Path $resolvedPath '.git') -Force -ErrorAction SilentlyContinue}else{$null}
    $worktreeAgeDays=if($null-ne$worktreeGit){[Math]::Max(0,[int][Math]::Floor(($Now.ToUniversalTime()-$worktreeGit.CreationTimeUtc).TotalDays))}else{$null}
    $unique=if($exists-and$IncludeUniqueCommitCounts){Invoke-MIRDevelopmentHealthGit -Repository $resolvedPath -Arguments @('rev-list','--count','HEAD','--not','--remotes')}else{$null}
    $uniqueCount=if($null-ne$unique-and$unique.succeeded-and$unique.lines.Count-eq1-and$unique.lines[0]-match'^\d+$'){[int]$unique.lines[0]}else{$null}
    $rows.Add([pscustomobject][ordered]@{
      path=$record.path;current=$isCurrent;exists=$exists;head=$record.head;branch=$record.branch;detached=[bool]$record.detached;prunable=[bool]$record.prunable;dirty=$dirty;last_commit_age_days=$ageDays;worktree_age_days=$worktreeAgeDays;unique_commit_count=$uniqueCount
      review_needed=(-not$isCurrent)-and((-not$exists)-or(-not$dirty.readable)-or[bool]$record.prunable-or@($dirty.operations).Count-gt0-or($null-ne$worktreeAgeDays-and$worktreeAgeDays-ge$OldDays))
      preservation=if((-not$exists)-or(-not$dirty.readable)){'preserve-unreadable-worktree'}elseif(@($dirty.operations).Count-gt0){'preserve-in-progress-git-operation'}elseif($dirty.count-gt0){'preserve-dirty-worktree'}elseif($null-ne$uniqueCount-and$uniqueCount-gt0){'preserve-unique-commits'}elseif(-not$IncludeUniqueCommitCounts){'unique-commits-not-scanned'}else{'review-before-any-removal'}
    })
  }
  return [pscustomobject]@{readable=$true;truncated=$truncated;rows=@($rows)}
}

function Get-MIRDevelopmentHealthBranches {
  param(
    [Parameter(Mandatory)][string]$Repository,[string]$CurrentBranch,
    [ValidateRange(1,512)][int]$Limit,[ValidateRange(1,3650)][int]$OldDays,[Parameter(Mandatory)][datetime]$Now,[bool]$IncludeUniqueCommitCounts = $true
  )
  $listed=Invoke-MIRDevelopmentHealthGit -Repository $Repository -Arguments @('for-each-ref','--format=%(refname:short)%09%(upstream:short)%09%(committerdate:unix)','refs/heads')
  if(-not$listed.succeeded){return [pscustomobject]@{readable=$false;truncated=$false;rows=@()}}
  $truncated=$listed.lines.Count-gt$Limit;$rows=[Collections.Generic.List[object]]::new()
  foreach($line in @($listed.lines|Select-Object -First $Limit)) {
    $parts=@($line-split"`t",3);if($parts.Count-ne3){continue}
    $name=[string]$parts[0];$upstream=[string]$parts[1];$seconds=if($parts[2]-match'^\d+$'){[long]$parts[2]}else{$null}
    $ageDays=if($null-ne$seconds){Get-MIRDevelopmentHealthAgeDays -UnixSeconds $seconds -Now $Now}else{$null}
    $unique=if($IncludeUniqueCommitCounts){Invoke-MIRDevelopmentHealthGit -Repository $Repository -Arguments @('rev-list','--count',$name,'--not','--remotes')}else{$null}
    $uniqueCount=if($null-ne$unique-and$unique.succeeded-and$unique.lines.Count-eq1-and$unique.lines[0]-match'^\d+$'){[int]$unique.lines[0]}else{$null}
    $isCurrent=(-not[string]::IsNullOrWhiteSpace($CurrentBranch))-and$name-ceq$CurrentBranch
    $rows.Add([pscustomobject][ordered]@{
      name=$name;current=$isCurrent;upstream=$upstream;last_commit_age_days=$ageDays;unique_commit_count=$uniqueCount
      # A new task branch normally has no upstream until its first push. Give
      # it a short grace period, then require an explicit cleanup disposition.
      review_needed=(-not$isCurrent)-and($null-ne$ageDays)-and(($ageDays-ge$OldDays)-or([string]::IsNullOrWhiteSpace($upstream)-and$ageDays-ge7))
      preservation=if($null-ne$uniqueCount-and$uniqueCount-gt0){'preserve-unique-commits'}elseif(-not$IncludeUniqueCommitCounts){'unique-commits-not-scanned'}else{'review-before-any-deletion'}
    })
  }
  return [pscustomobject]@{readable=$true;truncated=$truncated;rows=@($rows)}
}

function Get-MIRDevelopmentHealthCurrentBranch {
  param([Parameter(Mandatory)][string]$Repository)
  $branch=Invoke-MIRDevelopmentHealthGit -Repository $Repository -Arguments @('symbolic-ref','--quiet','--short','HEAD')
  if($branch.succeeded-and$branch.lines.Count-eq1){return [string]$branch.lines[0]};return ''
}

function Get-MIRDevelopmentHealthUpstream {
  param([Parameter(Mandatory)][string]$Repository)
  $upstream=Invoke-MIRDevelopmentHealthGit -Repository $Repository -Arguments @('rev-parse','--abbrev-ref','--symbolic-full-name','@{upstream}')
  if(-not$upstream.succeeded-or$upstream.lines.Count-ne1){return [pscustomobject]@{configured=$false;name='';ahead=$null;behind=$null}}
  $name=[string]$upstream.lines[0];$counts=Invoke-MIRDevelopmentHealthGit -Repository $Repository -Arguments @('rev-list','--left-right','--count',"$name...HEAD")
  $ahead=$null;$behind=$null
  if($counts.succeeded-and$counts.lines.Count-eq1-and$counts.lines[0]-match'^(\d+)\s+(\d+)$'){$behind=[int]$Matches[1];$ahead=[int]$Matches[2]}
  return [pscustomobject]@{configured=$true;name=$name;ahead=$ahead;behind=$behind}
}

if($Mode-eq'Hook'){
  # Hooks sample only; they cannot become another disk-growth source or block Git/GitHub work.
  $MaxScanSeconds=[Math]::Min($MaxScanSeconds,4);$MaxEntriesPerRoot=[Math]::Min($MaxEntriesPerRoot,512);$MaxWorktrees=[Math]::Min($MaxWorktrees,8);$MaxBranches=[Math]::Min($MaxBranches,64)
}
$repo=Resolve-MIRDevelopmentHealthRepoRoot -Candidate $RepoRoot
if ($Mode -in @('AdmitOutput','RecoverOutput')) {
  if ([string]::IsNullOrWhiteSpace($OutputPath)) { throw 'Output admission or recovery requires a specific output path.' }
  if ($Mode -eq 'RecoverOutput') {
    if ($RunBatch -or $ManagedPackageWriter -or $PlannedBytes -or $OutstandingBytes -or $AdditionalOutputPaths.Count -or
        $RecoveryBatchId -cnotmatch '^[0-9a-f]{32}$' -or [string]::IsNullOrWhiteSpace($RecoveryReference)) {
      throw 'Output recovery requires an exact interrupted batch ID and a reviewed stopped-process-tree reference; it admits no writer.'
    }
  } elseif ($PlannedBytes -le 0 -or $RecoveryBatchId -or $RecoveryReference -or ($ManagedPackageWriter -and -not $RunBatch)) {
    throw 'Output admission requires a positive byte allowance; recovery is a separate operation.'
  }
  $ownership = Get-Item -LiteralPath (Join-Path $repo '.git') -Force
  if (-not $ownership.PSIsContainer -or ($ownership.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
    throw 'Admit output against the primary checkout so worktrees share one allocation.'
  }

  $target = [IO.Path]::GetFullPath($OutputPath, $repo)
  $relative = [IO.Path]::GetRelativePath($repo, $target)
  $kind = ($relative -split '[\\/]')[0]
  if (-not ($kind.Equals('build', $comparison) -or $kind.Equals('dist', $comparison))) {
    throw 'Output admission covers paths under the primary checkout build or dist directory.'
  }
  $directory = Join-Path $repo $kind
  $targets = @($target) + @($AdditionalOutputPaths | ForEach-Object { [IO.Path]::GetFullPath($_, $repo) })
  function Get-MIROutputExistingPath([string]$Output) {
    $relative = [IO.Path]::GetRelativePath($repo, $Output)
    $allocation = ($relative -split '[\\/]')[0]
    if (-not $allocation.Equals($kind, $comparison)) { throw 'All outputs must use the same primary allocation.' }
    if ($relative.Equals($allocation, $comparison)) { throw 'Name a specific output inside the allocated directory.' }
    $nearest = $null
    for ($path = $Output; -not $path.Equals($repo, $comparison); $path = [IO.Path]::GetDirectoryName($path)) {
      $item = Get-MIROutputItem $path
      if ($null -ne $item) {
        if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Output path contains a reparse point.' }
        if (-not $path.Equals($Output, $comparison) -and -not $item.PSIsContainer) { throw "Output parent is not a directory: $path" }
        if ($null -eq $nearest) { $nearest = $path }
      }
    }
    if ($null -eq $nearest) { $nearest = $repo }
    return $nearest
  }
  function Get-MIROutputMount([string]$Path) {
    $mount = @(& findmnt -T $Path -n -o ID,MAJ:MIN)
    if ($LASTEXITCODE -ne 0 -or $mount.Count -ne 1 -or [string]::IsNullOrWhiteSpace([string]$mount[0])) {
      throw "Cannot identify output mount for $Path"
    }
    return ([string]$mount[0]).Trim()
  }
  function Confirm-MIROutputLocations {
    $allocationPath = if (Test-Path -LiteralPath $directory -PathType Container) { $directory } else { $repo }
    $mountIdentity = if ($IsLinux) { Get-MIROutputMount $allocationPath } else { $null }
    foreach ($output in $targets) {
      $nearest = Get-MIROutputExistingPath $output
      if ($IsLinux -and (Get-MIROutputMount $nearest) -cne $mountIdentity) {
        throw "Output is on a different mount from its allocation: $output"
      }
    }
    return $mountIdentity
  }

  $lock = $null
  $finishedBatch = $false
  $batchId = $null
  function Get-MIROutputLeasePath([string]$Id, [string]$Suffix) {
    return Join-Path $ownership.FullName "mir-development-output-$Id.$Suffix"
  }
  function Get-MIROutputItem([string]$Path) {
    try { return Get-Item -LiteralPath $Path -Force -ErrorAction Stop }
    catch [System.Management.Automation.ItemNotFoundException] { return $null }
  }
  function Confirm-MIROutputReceiptFile([string]$Path) {
    $item = Get-MIROutputItem $Path
    if ($null -ne $item -and ($item.PSIsContainer -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint))) {
      throw "Output ownership receipt is unavailable: $Path"
    }
    return $item
  }
  function Read-MIROutputWriter([string]$Id) {
    $path = Get-MIROutputLeasePath $Id 'writer.json'
    $entry = Confirm-MIROutputReceiptFile $path
    if (-not $entry) { return $null }
    if ($entry.Length -gt 4096) { throw 'Interrupted writer receipt is unreadable.' }
    $writer = Get-Content -LiteralPath $path -Raw | ConvertFrom-Json -AsHashtable
    if ($writer.batch_id -cne $Id -or $writer.kind -cne 'MIRDevelopmentOutputWriterV1' -or
        $writer.pid -isnot [long] -or $writer.pid -le 0 -or $writer.pid -gt [int]::MaxValue -or $writer.terminal -isnot [bool]) {
      throw 'Interrupted writer receipt does not identify the previous output batch.'
    }
    return $writer
  }
  function Clear-MIROutputBatch([string]$Id) {
    # The caller holds the same exclusive lock and has established that this
    # synchronous writer cannot write again. Clear only its ownership metadata.
    foreach ($suffix in @('pending.json','writer.json','writer.tmp','revoked.json')) {
      $path = Get-MIROutputLeasePath $Id $suffix
      if (Confirm-MIROutputReceiptFile $path) { [IO.File]::Delete($path) }
    }
    $lock.SetLength(0); $lock.Flush($true)
  }
  try {
    $lockPath = Join-Path $ownership.FullName 'mir-development-output.lock'
    $null = Confirm-MIROutputReceiptFile $lockPath
    $lock = [IO.File]::Open($lockPath, 'OpenOrCreate', 'ReadWrite', 'None')
    if ($lock.Length) {
      if ($lock.Length -gt 4096) { throw 'Interrupted output ownership record is unreadable; preserve it for reviewed recovery.' }
      $reader = [IO.StreamReader]::new($lock, [Text.Encoding]::UTF8, $false, 1024, $true)
      try { $previous = $reader.ReadToEnd() | ConvertFrom-Json -AsHashtable } finally { $reader.Dispose() }
      if ($previous.kind -cne 'MIRDevelopmentOutputBatchV1' -or $previous.batch_id -cnotmatch '^[0-9a-f]{32}$' -or
          $previous.allocation -cnotin @('build','dist')) { throw 'Interrupted output ownership record is invalid; preserve it for reviewed recovery.' }
      foreach ($field in @('current_bytes','planned_bytes','reserved_bytes','allocation_bytes','minimum_free_bytes','controller_pid')) {
        if (-not $previous.ContainsKey($field) -or $previous[$field] -isnot [long] -or $previous[$field] -lt 0) {
          throw "[mir-output-lease-bounds] Invalid or missing $field in interrupted output ownership record; preserve it for reviewed recovery."
        }
      }
      if ($previous.planned_bytes -le 0 -or $previous.allocation_bytes -le 0 -or $previous.minimum_free_bytes -le 0 -or
          $previous.controller_pid -le 0 -or ($IsLinux -and [string]::IsNullOrWhiteSpace($previous.mount_identity))) {
        throw 'Interrupted output ownership record lacks its original admission bounds.'
      }
      $pendingPath = Get-MIROutputLeasePath $previous.batch_id 'pending.json'
      $writer = Read-MIROutputWriter $previous.batch_id
      $terminal = $null -ne $writer -and $writer.terminal
      if ($Mode -eq 'RecoverOutput' -and ($RecoveryBatchId -cne $previous.batch_id -or $kind -cne $previous.allocation)) {
        throw 'Output recovery does not identify the interrupted allocation and batch.'
      }
      if (-not $terminal) {
        if ($Mode -ne 'RecoverOutput') {
          throw "[mir-output-owner-unresolved] Interrupted output batch $($previous.batch_id) has no terminal writer receipt; establish stopped-process-tree custody before recovery."
        }
        if (Confirm-MIROutputReceiptFile $pendingPath) {
          # The delayed package callback and recovery contend for this same
          # pending body. If the writer wins, do not clear its claim.
          try { [IO.File]::Move($pendingPath, (Get-MIROutputLeasePath $previous.batch_id 'revoked.json')) }
          catch { if (Confirm-MIROutputReceiptFile $pendingPath) { throw } }
        }
        # The writer may have claimed just before our pending-path check.
        # Its PID is registered before the atomic claim, never afterwards.
        $writer = Read-MIROutputWriter $previous.batch_id
        $terminal = $null -ne $writer -and $writer.terminal
        if ($writer -and -not $terminal) {
          $absent = $false
          try { $null = Get-Process -Id $writer.pid -ErrorAction Stop }
          catch {
            if ($_.FullyQualifiedErrorId -cne 'NoProcessFoundForGivenId,Microsoft.PowerShell.Commands.GetProcessCommand') { throw }
            $absent = $true
          }
          if (-not $absent) { throw "[mir-output-owner-live] Interrupted output writer $($writer.pid) may still be running." }
        }
      }
      $previousDirectory = Join-Path $repo $previous.allocation
      $previousItem = Get-MIROutputItem $previousDirectory
      if ($previousItem -and (-not $previousItem.PSIsContainer -or ($previousItem.Attributes -band [IO.FileAttributes]::ReparsePoint))) {
        throw 'Interrupted output allocation is no longer a direct directory.'
      }
      $previousMount = if (Test-Path -LiteralPath $previousDirectory -PathType Container) { $previousDirectory } else { $repo }
      if ($IsLinux -and (Get-MIROutputMount $previousMount) -cne $previous.mount_identity) { throw 'Interrupted output allocation mount changed.' }
      $recoveryClock = [Diagnostics.Stopwatch]::StartNew()
      $recovered = Get-MIRDevelopmentHealthBoundedDirectorySize -Root $previousDirectory -Stopwatch $recoveryClock -MaxMilliseconds ($MaxScanSeconds * 1000) -MaxEntries $MaxEntriesPerRoot
      if (-not $recovered.complete -or $recovered.reparse_points_skipped) { throw '[mir-output-recovery-accounting] Interrupted output allocation cannot be completely accounted for.' }
      $priorGrowth = [Math]::Max(0L, $recovered.bytes - $previous.current_bytes)
      $priorDrive = if ($IsWindows) { [IO.Path]::GetPathRoot($previousDirectory) } else { $previousMount }
      $priorFree = [IO.DriveInfo]::new($priorDrive).AvailableFreeSpace
      $withinPrior = $priorGrowth -le $previous.planned_bytes -and
        ([decimal]$recovered.bytes + $previous.reserved_bytes) -le $previous.allocation_bytes -and
        $priorFree -ge ([decimal]$previous.reserved_bytes + $previous.minimum_free_bytes)
      $recovery = [pscustomobject]@{kind='MIRDevelopmentOutputRecoveryV1'; batch_id=$previous.batch_id; allocation=$previous.allocation;
        current_bytes=$recovered.bytes; growth_bytes=$priorGrowth; free_bytes=$priorFree; within_previous_allowance=$withinPrior; reconciled=$false;
        planned_bytes=$previous.planned_bytes; reserved_bytes=$previous.reserved_bytes; allocation_bytes=$previous.allocation_bytes;
        terminal_writer_receipt=$terminal; recovery_reference=$RecoveryReference}
      if (-not $withinPrior -and $Mode -ne 'RecoverOutput') {
        if ($AsJson) { $recovery | ConvertTo-Json -Compress } else { $recovery }
        throw "[mir-output-recovery-overrun] Interrupted output batch $($previous.batch_id) exceeded its previous admission. Review the retained output before recovery."
      }
      Clear-MIROutputBatch $previous.batch_id
      $recovery.reconciled = $true
      if ($AsJson) { $recovery | ConvertTo-Json -Compress } else { $recovery }
      if ($Mode -eq 'RecoverOutput') { return }
    } elseif ($Mode -eq 'RecoverOutput') {
      throw 'No interrupted output batch to recover.'
    }
    $admittedMount = Confirm-MIROutputLocations
    $clock = [Diagnostics.Stopwatch]::StartNew()
    $usage = Get-MIRDevelopmentHealthBoundedDirectorySize -Root $directory -Stopwatch $clock -MaxMilliseconds ($MaxScanSeconds * 1000) -MaxEntries $MaxEntriesPerRoot
    if (-not $usage.complete -or $usage.reparse_points_skipped) { throw "Cannot admit output with incomplete allocation accounting in $directory ($($usage.limit))." }
    $allocation = if ($kind -eq 'build') { $BuildBudgetMiB * 1MB } else { $DistBudgetMiB * 1MB }
    $required = [decimal]$PlannedBytes + $OutstandingBytes
    if ($required + $usage.bytes -gt $allocation) {
      throw "Output exceeds the fixed $kind allocation. Used $($usage.bytes) bytes, planned $PlannedBytes, reserved $OutstandingBytes, allocation $allocation."
    }
    $drivePath = if ($IsWindows) { [IO.Path]::GetPathRoot($directory) } else { $directory }
    if (-not (Test-Path -LiteralPath $drivePath)) { $drivePath = $repo }
    $available = [IO.DriveInfo]::new($drivePath).AvailableFreeSpace
    if ($required + $MinimumFreeMiB * 1MB -gt $available) { throw 'Output would use the filesystem reserve.' }
    $admission = [pscustomobject]@{ kind='MIRDevelopmentOutputAdmissionV1'; output=$target; outputs=$targets; planned_bytes=$PlannedBytes;
      reserved_bytes=$OutstandingBytes; current_bytes=$usage.bytes; allocation_bytes=$allocation; free_bytes=$available }
    if ($AsJson) { $admission | ConvertTo-Json -Compress } else { $admission }
    if ($RunBatch) {
      if ($ManagedPackageWriter) {
        $batchId = [guid]::NewGuid().ToString('N')
        $batch = @{kind='MIRDevelopmentOutputBatchV1'; batch_id=$batchId; allocation=$kind; mount_identity=$admittedMount;
          controller_pid=[long]$PID; current_bytes=[long]$usage.bytes; planned_bytes=$PlannedBytes; reserved_bytes=$OutstandingBytes;
          allocation_bytes=[long]$allocation; minimum_free_bytes=[long]($MinimumFreeMiB * 1MB)}
        $bytes = [Text.Encoding]::UTF8.GetBytes(($batch | ConvertTo-Json -Compress))
        $lock.Position = 0; $lock.Write($bytes, 0, $bytes.Length); $lock.Flush($true)
        $pending = [IO.File]::Open((Get-MIROutputLeasePath $batchId 'pending.json'), 'CreateNew', 'Write', 'None')
        try {
          $body = [Text.Encoding]::UTF8.GetBytes((@{kind='MIRDevelopmentOutputPendingV1'; batch_id=$batchId} | ConvertTo-Json -Compress))
          $pending.Write($body, 0, $body.Length); $pending.Flush($true)
        } finally { $pending.Dispose() }
        $previousBatchEnvironment = [Environment]::GetEnvironmentVariable('MIR_DEVELOPMENT_OUTPUT_BATCH_ID')
        [Environment]::SetEnvironmentVariable('MIR_DEVELOPMENT_OUTPUT_BATCH_ID', $batchId)
      }
      $batchError = $null
      $batchCompleted = $false
      try {
        & $RunBatch
        $batchCompleted = $true
      } catch { $batchError = $_ }
      finally {
        if ($ManagedPackageWriter) {
          [Environment]::SetEnvironmentVariable('MIR_DEVELOPMENT_OUTPUT_BATCH_ID', $previousBatchEnvironment)
          $writer = Read-MIROutputWriter $batchId
          if (-not $writer -or -not $writer.terminal) { throw 'Managed package writer did not establish terminal ownership; retain the interrupted batch for recovery.' }
        }
        $clock.Restart()
        $after = Get-MIRDevelopmentHealthBoundedDirectorySize -Root $directory -Stopwatch $clock -MaxMilliseconds ($MaxScanSeconds * 1000) -MaxEntries $MaxEntriesPerRoot
        $closeoutError = $null
        $growth = [Math]::Max(0L, $after.bytes - $usage.bytes)
        $freeAfter = [IO.DriveInfo]::new($drivePath).AvailableFreeSpace
        $locationsStable = $false
        try {
          if ((Confirm-MIROutputLocations) -cne $admittedMount) { throw 'Output mount changed after admission.' }
          $locationsStable = $true
        } catch { $closeoutError = $_.Exception.Message }
        if ($ManagedPackageWriter -and $locationsStable -and $after.complete -and -not $after.reparse_points_skipped) {
          $finishedBatch = $true
        }
        if (-not $after.complete -or $after.reparse_points_skipped) {
          $closeoutError = "Output closeout could not account for the allocated directory ($($after.limit))."
        } elseif ($growth -gt $PlannedBytes -or ([decimal]$after.bytes + $OutstandingBytes) -gt $allocation -or
            $freeAfter -lt ([decimal]$OutstandingBytes + $MinimumFreeMiB * 1MB)) {
          $closeoutError = "Output exceeded its admission. Growth $growth bytes, allowance $PlannedBytes, used $($after.bytes), allocation $allocation, reserved $OutstandingBytes, free $freeAfter."
        }
        if ($closeoutError) {
          if ($batchError) { throw [InvalidOperationException]::new($closeoutError, $batchError.Exception) }
          throw $closeoutError
        }
        $closed = [pscustomobject]@{ kind='MIRDevelopmentOutputCloseoutV1'; output=$target; outputs=$targets; growth_bytes=$growth;
          allocation_bytes=$allocation; current_bytes=$after.bytes; reserved_bytes=$OutstandingBytes; free_bytes=$freeAfter; batch_succeeded=$batchCompleted }
        if ($AsJson) { $closed | ConvertTo-Json -Compress } else { $closed }
      }
      if ($batchError) { throw $batchError }
    }
  } finally {
    if ($null -ne $lock) {
      try { if ($finishedBatch) { Clear-MIROutputBatch $batchId } } finally { $lock.Dispose() }
    }
  }
  return
}
$currentBranch=Get-MIRDevelopmentHealthCurrentBranch -Repository $repo;$dirty=Get-MIRDevelopmentHealthDirtyState -Repository $repo;$upstream=Get-MIRDevelopmentHealthUpstream -Repository $repo
$includeUniqueCommitCounts = $Mode -ne 'Hook'
$worktrees=Get-MIRDevelopmentHealthWorktrees -Repository $repo -CurrentRoot $repo -Limit $MaxWorktrees -OldDays $OldWorktreeDays -Now $NowUtc -IncludeUniqueCommitCounts $includeUniqueCommitCounts
$branches=Get-MIRDevelopmentHealthBranches -Repository $repo -CurrentBranch $currentBranch -Limit $MaxBranches -OldDays $OldBranchDays -Now $NowUtc -IncludeUniqueCommitCounts $includeUniqueCommitCounts
# Keep the directory budget independent of Git inspection. Scan delivery files
# first with at most half the budget, then give build the remaining time.
$directoryScan = [Diagnostics.Stopwatch]::StartNew()
$dist = Get-MIRDevelopmentHealthBoundedDirectorySize -Root (Join-Path $repo 'dist') -Stopwatch $directoryScan -MaxMilliseconds ($MaxScanSeconds * 500) -MaxEntries $MaxEntriesPerRoot
$build = Get-MIRDevelopmentHealthBoundedDirectorySize -Root (Join-Path $repo 'build') -Stopwatch $directoryScan -MaxMilliseconds ($MaxScanSeconds * 1000) -MaxEntries $MaxEntriesPerRoot
$drivePath=if($IsWindows){[IO.Path]::GetPathRoot($repo)}else{$repo}
$drive=[IO.DriveInfo]::new($drivePath);$freeMiB=[int][Math]::Floor($drive.AvailableFreeSpace/1MB);$buildMiB=[int][Math]::Ceiling($build.bytes/1MB);$distMiB=[int][Math]::Ceiling($dist.bytes/1MB)
$oldWorktrees=@($worktrees.rows|Where-Object review_needed);$oldBranches=@($branches.rows|Where-Object review_needed);$attention=@()
if($dirty.readable-and$dirty.count-gt0){$attention+="dirty:$($dirty.count)"}
if(@($dirty.operations).Count-gt0){$attention+='git-operation:'+(@($dirty.operations)-join ',')}
if(-not$upstream.configured){$attention+='upstream:missing'}elseif(($null-ne$upstream.ahead-and$upstream.ahead-gt0)-or($null-ne$upstream.behind-and$upstream.behind-gt0)){$attention+="upstream:ahead=$($upstream.ahead),behind=$($upstream.behind)"}
$buildBudgetObservation=if($buildMiB-gt$BuildBudgetMiB){if($build.complete){'over-budget'}else{'over-budget-lower-bound'}}elseif($build.complete){'within-budget'}else{'incomplete-lower-bound'}
$distBudgetObservation=if($distMiB-gt$DistBudgetMiB){if($dist.complete){'over-budget'}else{'over-budget-lower-bound'}}elseif($dist.complete){'within-budget'}else{'incomplete-lower-bound'}
if($buildMiB-gt$BuildBudgetMiB){$attention+="build:$buildMiB-MiB-over-$BuildBudgetMiB"};if(-not$build.complete){$attention+="build-scan:$($build.limit)-lower-bound"}
if($distMiB-gt$DistBudgetMiB){$attention+="dist:$distMiB-MiB-over-$DistBudgetMiB"};if(-not$dist.complete){$attention+="dist-scan:$($dist.limit)-lower-bound"}
if($freeMiB-lt$MinimumFreeMiB){$attention+="free:$freeMiB-MiB-below-$MinimumFreeMiB"}
if($oldWorktrees.Count-gt0){$attention+="worktrees:review-$($oldWorktrees.Count)"};if($oldBranches.Count-gt0){$attention+="branches:review-$($oldBranches.Count)"};if($worktrees.truncated){$attention+='worktrees:truncated'};if($branches.truncated){$attention+='branches:truncated'}
$checkpointReasons = @()
if($dirty.readable-and$dirty.count-gt0){$checkpointReasons+="dirty:$($dirty.count)"}
if(@($dirty.operations).Count-gt0){$checkpointReasons+='git-operation:'+(@($dirty.operations)-join ',')}
if($upstream.configured-and$null-ne$upstream.ahead-and$upstream.ahead-gt0){$checkpointReasons+="upstream-ahead:$($upstream.ahead)"}
if($freeMiB-lt$MinimumFreeMiB){$checkpointReasons+="free:$freeMiB-MiB-below-$MinimumFreeMiB"}
if($buildMiB-gt$BuildBudgetMiB){$checkpointReasons+="build:$buildMiB-MiB-over-$BuildBudgetMiB"}
if($distMiB-gt$DistBudgetMiB){$checkpointReasons+="dist:$distMiB-MiB-over-$DistBudgetMiB"}
if($oldWorktrees.Count-gt0){$checkpointReasons+="worktrees:review-$($oldWorktrees.Count)"}
if($oldBranches.Count-gt0){$checkpointReasons+="branches:review-$($oldBranches.Count)"}
$buildDisplay="$buildMiB-MiB" + $(if($build.bytes_is_lower_bound){'+'}else{''})
$distDisplay="$distMiB-MiB" + $(if($dist.bytes_is_lower_bound){'+'}else{''})
$summaryParts=@("branch=$currentBranch","dirty=$($dirty.count)","git-operation="+$(if(@($dirty.operations).Count-gt0){@($dirty.operations)-join ','}else{'none'}),"build=$buildDisplay","dist=$distDisplay","free=$freeMiB-MiB")
if($attention.Count-gt0){$summaryParts+=('attention='+($attention-join','))}else{$summaryParts+='attention=none'}
$hookMessage='MIR development health (advisory; no files changed): '+($summaryParts-join'; ');if($hookMessage.Length-gt900){$hookMessage=$hookMessage.Substring(0,897)+'...'}
$report=[pscustomobject][ordered]@{
  kind='MIRDevelopmentWorkspaceHealthV1';mode=$Mode.ToLowerInvariant();status=if($attention.Count-gt0){'attention'}else{'within-advisory-budgets'};repository=$repo;observed_at_utc=$NowUtc.ToUniversalTime().ToString('o');side_effects='none-report-only'
  scan_limits=[ordered]@{max_scan_seconds=$MaxScanSeconds;max_entries_per_root=$MaxEntriesPerRoot;max_worktrees=$MaxWorktrees;max_branches=$MaxBranches}
  disk=[ordered]@{free_mib=$freeMiB;minimum_free_mib=$MinimumFreeMiB;build_budget_mib=$BuildBudgetMiB;dist_budget_mib=$DistBudgetMiB;build_budget_observation=$buildBudgetObservation;dist_budget_observation=$distBudgetObservation;build=$build;dist=$dist}
  git=[ordered]@{current_branch=$currentBranch;dirty=$dirty;upstream=$upstream;worktrees=$worktrees;branches=$branches};attention=@($attention)
  checkpoint_required=($checkpointReasons.Count-gt0);checkpoint_reasons=@($checkpointReasons)
  actions=@([pscustomobject]@{kind='checkpoint';command='git status --short';automatic=$false},[pscustomobject]@{kind='worktree-review';command='git worktree list --porcelain';automatic=$false},[pscustomobject]@{kind='branch-review';command='git branch -vv';automatic=$false},[pscustomobject]@{kind='safe-storage-audit';command='.\\tools\\commands\\workspace\\Remove-MIRStaleArtifacts.ps1 -RepoRoot . -AllWorktrees -OlderThanDays 7 -PassThru';automatic=$false},[pscustomobject]@{kind='safe-storage-clean-after-audit';command='.\\tools\\commands\\workspace\\Remove-MIRStaleArtifacts.ps1 -RepoRoot . -AllWorktrees -OlderThanDays 7 -Apply';automatic=$false})
  hook_message=$hookMessage
}
if($AsJson){$report|ConvertTo-Json -Depth 12 -Compress}else{Write-Output $hookMessage;Write-Output 'Suggested next step: run the named storage audit before any cleanup; review dirty or unique worktrees and branches before any Git removal.'}
