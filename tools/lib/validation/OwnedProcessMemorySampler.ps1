Set-StrictMode -Version Latest

$script:MIROwnedProcessMemoryIntervalMilliseconds = 250
$script:MIROwnedProcessMemoryMaximumDurationSeconds = 900
$script:MIROwnedProcessMemoryMaximumObservations = 12000
$script:MIROwnedProcessMemoryMaximumOutputBytes = 8MB
$script:MIROwnedProcessMemoryPhases = @('initial', 'rejoin', 'restart')
$script:MIROwnedProcessMemoryRoles = @('server', 'client-en', 'client-de')
$script:MIROwnedProcessMemoryBenchmarkPhase = 'benchmark'
$script:MIROwnedProcessMemoryBenchmarkRole = 'factorio'
$script:MIRLinuxOwnedPrivateMemoryMeasure = 'smaps_rollup_private_resident_plus_swap'

function ConvertFrom-MIRLinuxOwnedPrivateMemory {
  param([Parameter(Mandatory)][string[]]$Lines,[switch]$IncludeRss)
  # Match the private-memory definition in LinuxResourceObservation.py. Read
  # in-process so each 250 ms sampling cycle need only open one file per peer.
  $counters = @{}
  $counterNames = if ($IncludeRss) { 'Private_(?:Clean|Dirty|Hugetlb)|Swap|Rss' } else { 'Private_(?:Clean|Dirty|Hugetlb)|Swap' }
  foreach ($line in $Lines) {
    if ($line -cnotmatch "^($counterNames):") { continue }
    if ($line -cnotmatch ('^({0}):\s*([0-9]+)\s+kB\s*$' -f $counterNames) -or
        $counters.ContainsKey($Matches[1])) { throw 'linux-private-memory-counter' }
    $counters[$Matches[1]] = [long]$Matches[2]
  }
  if (-not ($counters.ContainsKey('Private_Clean') -and $counters.ContainsKey('Private_Dirty') -and
      $counters.ContainsKey('Swap'))) { throw 'linux-private-memory-counter-missing' }
  $residentKiB = $counters.Private_Clean + $counters.Private_Dirty
  if ($counters.ContainsKey('Private_Hugetlb')) { $residentKiB += $counters.Private_Hugetlb }
  $memory = @{ resident = [long]($residentKiB * 1KB); swap = [long]($counters.Swap * 1KB) }
  if ($IncludeRss) {
    if (-not $counters.ContainsKey('Rss')) { throw 'linux-private-memory-counter-missing' }
    $memory.rss = [long]($counters.Rss * 1KB)
  }
  return $memory
}

function Read-MIRLinuxOwnedPrivateMemory {
  param([Parameter(Mandatory)][int]$ProcessId,[switch]$IncludeRss)
  ConvertFrom-MIRLinuxOwnedPrivateMemory -Lines ([IO.File]::ReadAllLines("/proc/$ProcessId/smaps_rollup")) -IncludeRss:$IncludeRss
}

function ConvertFrom-MIRLinuxOwnedProcessStat {
  param([Parameter(Mandatory)][string]$Text,[Parameter(Mandatory)][int]$ProcessId,[switch]$IncludeParentProcessId)
  # Match LinuxResourceObservation.read_proc_stat: comm may contain spaces
  # or parentheses, and starttime is procfs field 22 (index 19 after comm).
  $close = $Text.LastIndexOf(')')
  if ($close -lt 3 -or -not $Text.StartsWith("$ProcessId (",[StringComparison]::Ordinal)) {
    throw 'linux-owned-process-stat'
  }
  $fields = @($Text.Substring($close + 1).Trim() -split '\s+')
  [long]$ticks = 0
  if ($fields.Count -le 19 -or $fields[0] -cnotmatch '^[A-Za-z]$' -or
      $fields[19] -cnotmatch '^[0-9]+$' -or -not [long]::TryParse($fields[19],[ref]$ticks) -or $ticks -le 0) {
    throw 'linux-owned-process-stat'
  }
  if($IncludeParentProcessId){
    [long]$parent=0
    if($fields.Count-le1-or$fields[1]-cnotmatch '^[0-9]+$'-or-not [long]::TryParse($fields[1],[ref]$parent)-or$parent-le0){
      throw 'linux-owned-process-stat'
    }
    return [pscustomobject]@{ pid=$ProcessId; state=[string]$fields[0]; parent_pid=$parent; start_ticks=$ticks }
  }
  return [pscustomobject]@{ pid=$ProcessId; state=[string]$fields[0]; start_ticks=$ticks }
}

function Read-MIRLinuxOwnedProcessStat {
  param([Parameter(Mandatory)][int]$ProcessId,[switch]$IncludeParentProcessId)
  # Only a missing procfs path establishes absence. Permission, parse and
  # other I/O failures are not absence and remain observation failures.
  try { $text = [IO.File]::ReadAllText("/proc/$ProcessId/stat") }
  catch [IO.FileNotFoundException] {
    if($IncludeParentProcessId){return [pscustomobject]@{pid=$ProcessId;state='absent';parent_pid=$null;start_ticks=$null}}
    return [pscustomobject]@{pid=$ProcessId;state='absent';start_ticks=$null}
  }
  catch [IO.DirectoryNotFoundException] {
    if($IncludeParentProcessId){return [pscustomobject]@{pid=$ProcessId;state='absent';parent_pid=$null;start_ticks=$null}}
    return [pscustomobject]@{pid=$ProcessId;state='absent';start_ticks=$null}
  }
  catch [IO.IOException] {
    # A task may vanish after the kernel opened stat (ESRCH). Read it once
    # more solely to establish terminal state. A second live read never
    # converts the earlier I/O failure into a valid live sample.
    $firstFailure = $_
    try { $text = [IO.File]::ReadAllText("/proc/$ProcessId/stat") }
    catch [IO.FileNotFoundException] {
      if($IncludeParentProcessId){return [pscustomobject]@{pid=$ProcessId;state='absent';parent_pid=$null;start_ticks=$null}}
      return [pscustomobject]@{pid=$ProcessId;state='absent';start_ticks=$null}
    }
    catch [IO.DirectoryNotFoundException] {
      if($IncludeParentProcessId){return [pscustomobject]@{pid=$ProcessId;state='absent';parent_pid=$null;start_ticks=$null}}
      return [pscustomobject]@{pid=$ProcessId;state='absent';start_ticks=$null}
    }
    $stat = ConvertFrom-MIRLinuxOwnedProcessStat -Text $text -ProcessId $ProcessId -IncludeParentProcessId:$IncludeParentProcessId
    if ($stat.state -cin @('Z','X')) { return $stat }
    throw $firstFailure
  }
  ConvertFrom-MIRLinuxOwnedProcessStat -Text $text -ProcessId $ProcessId -IncludeParentProcessId:$IncludeParentProcessId
}

function Test-MIRLinuxBenchmarkPrivateMemoryContext {
  param([Parameter(Mandatory)]$Sampler)
  return ($Sampler.linux_private_memory -and $null -ne $Sampler.PSObject.Properties['context'] -and
    $Sampler.context -ceq 'benchmark')
}

function Get-MIRLinuxOwnedBenchmarkTerminalState {
  param([Parameter(Mandatory)]$Registration)
  $stat = Read-MIRLinuxOwnedProcessStat -ProcessId $Registration.pid
  if ($stat.pid -ne $Registration.pid) { throw 'linux-owned-process-identity' }
  if ($stat.state -ceq 'absent' -and $null -eq $stat.start_ticks) { return 'absent' }
  if ($stat.start_ticks -ne $Registration.linux_start_ticks) { throw 'linux-owned-process-identity' }
  if ($stat.state -cin @('Z','X')) { return $stat.state }
  return $null
}

function Set-MIRLinuxBenchmarkTerminalMemoryPending {
  param(
    [Parameter(Mandatory)]$Sampler,[Parameter(Mandatory)]$Registration,
    [Parameter(Mandatory)][ValidateSet('linux-private-memory-unreadable','process-sample-unreadable',
      'process-exited-before-read','process-exited-after-read')][string]$Reason
  )
  if (-not (Test-MIRLinuxBenchmarkPrivateMemoryContext -Sampler $Sampler) -or
      $Registration.observation_count -lt 1 -or $null -ne $Registration.terminal_pending) { return $false }
  try { $state = Get-MIRLinuxOwnedBenchmarkTerminalState -Registration $Registration }
  catch { return $false }
  if ($null -eq $state) { return $false }
  # There is only one benchmark slot. Defer this single incomplete final
  # attempt; never add an invented zero-valued or partial private sample.
  $Registration.terminal_pending = [ordered]@{
    phase=[string]$Registration.phase;role=[string]$Registration.role
    pid=[int]$Registration.pid;start_ticks=[long]$Registration.linux_start_ticks
    start_utc=[string]$Registration.start_utc;cycle=[int]$Sampler.cycle
    elapsed_monotonic_milliseconds=[Math]::Round([double]$Sampler.clock.Elapsed.TotalMilliseconds,3)
    terminal_state=$state;reason=$Reason;prior_observation_count=[int]$Registration.observation_count
  }
  return $true
}

function Get-MIROwnedProcessMemoryAllowedSlots {
  param([Parameter(Mandatory)][ValidateSet('multiplayer', 'benchmark')][string]$Context)
  if ($Context -ceq 'benchmark') {
    return @([pscustomobject][ordered]@{
      phase = $script:MIROwnedProcessMemoryBenchmarkPhase
      role = $script:MIROwnedProcessMemoryBenchmarkRole
    })
  }
  return @(
    foreach ($phase in $script:MIROwnedProcessMemoryPhases) {
      foreach ($role in $script:MIROwnedProcessMemoryRoles) {
        [pscustomobject][ordered]@{ phase = $phase; role = $role }
      }
    }
  )
}

function Set-MIROwnedProcessMemoryIncomplete {
  param([Parameter(Mandatory)]$Sampler,[Parameter(Mandatory)][string]$Reason)
  if (-not $Sampler.incomplete_reasons.Contains($Reason)) { [void]$Sampler.incomplete_reasons.Add($Reason) }
  $Sampler.incomplete = $true
}

function Set-MIROwnedProcessMemoryNextDue {
  param([Parameter(Mandatory)]$Sampler)
  $elapsed = [double]($Sampler.clock.Elapsed.TotalMilliseconds)
  $interval = [double]($Sampler.target_interval_milliseconds)
  $Sampler.next_due_monotonic_milliseconds = ([Math]::Floor($elapsed / $interval) + 1) * $interval
}

function New-MIROwnedProcessMemorySampler {
  param(
    [Parameter(Mandatory)][object[]]$ExpectedSlots,
    [ValidateSet('multiplayer', 'benchmark')][string]$Context = 'multiplayer',
    [switch]$IncludeLifetimePeaks,
    [switch]$LinuxPrivateMemory
  )
  if ($IncludeLifetimePeaks -and $Context -cne 'multiplayer') { throw '[mir5-owned-process-memory-peak-context]' }
  if ($LinuxPrivateMemory -and (-not $IsLinux -or $Context -cne 'benchmark')) { throw '[mir5-owned-process-memory-linux-private-context]' }
  $allowedSlots = @(Get-MIROwnedProcessMemoryAllowedSlots -Context $Context)
  $maximumSlots = $allowedSlots.Count
  if ($ExpectedSlots.Count -lt 1 -or $ExpectedSlots.Count -gt $maximumSlots) { throw '[mir5-owned-process-memory-slot-count]' }
  $expected = [Collections.Generic.Dictionary[string, object]]::new([StringComparer]::Ordinal)
  foreach ($slot in $ExpectedSlots) {
    $phase = [string]$slot.phase
    $role = [string]$slot.role
    if (-not @($allowedSlots | Where-Object { $_.phase -ceq $phase -and $_.role -ceq $role }).Count) {
      throw '[mir5-owned-process-memory-slot]'
    }
    $key = "$phase/$role"
    if ($expected.ContainsKey($key)) { throw '[mir5-owned-process-memory-duplicate-slot]' }
    $expected.Add($key, [pscustomobject][ordered]@{ phase=$phase; role=$role })
  }
  $peakClockReference = if ($IncludeLifetimePeaks) { [DateTime]::UtcNow.ToString('o') } else { $null }
  $clock = [Diagnostics.Stopwatch]::StartNew()
  $sampler = [ordered]@{
    kind = 'MIR5OwnedProcessMemoryObservationV1'
    target_interval_milliseconds = $script:MIROwnedProcessMemoryIntervalMilliseconds
    maximum_duration_seconds = $script:MIROwnedProcessMemoryMaximumDurationSeconds
    maximum_observations = $script:MIROwnedProcessMemoryMaximumObservations
    maximum_serialized_bytes = [int64]$script:MIROwnedProcessMemoryMaximumOutputBytes
    expected_slots = $expected
    registrations = [Collections.Generic.Dictionary[string, object]]::new([StringComparer]::Ordinal)
    observations = [Collections.Generic.List[object]]::new()
    incomplete_reasons = [Collections.Generic.List[string]]::new()
    incomplete = $false
    closed = $false
    clock = $clock
    next_due_monotonic_milliseconds = 0.0
    cycle = 0
    include_lifetime_peaks = $IncludeLifetimePeaks.IsPresent
    linux_private_memory = $IsLinux -and ($IncludeLifetimePeaks.IsPresent -or $LinuxPrivateMemory.IsPresent)
    peak_clock_reference_utc_before_start = $peakClockReference
  }
  if ($Context -ceq 'benchmark') {
    $sampler.context = 'benchmark'
  }
  return [pscustomobject]$sampler
}

function Register-MIROwnedProcessMemoryProcess {
  param(
    [Parameter(Mandatory)]$Sampler,
    [Parameter(Mandatory)][ValidateSet('initial', 'rejoin', 'restart', 'benchmark')][string]$Phase,
    [Parameter(Mandatory)][ValidateSet('server', 'client-en', 'client-de', 'factorio')][string]$Role,
    [Parameter(Mandatory)][Diagnostics.Process]$Process
  )
  $key = "$Phase/$Role"
  if ($Sampler.closed -or -not $Sampler.expected_slots.ContainsKey($key) -or $Sampler.registrations.ContainsKey($key)) {
    Set-MIROwnedProcessMemoryIncomplete -Sampler $Sampler -Reason 'registration-contract'
    return $null
  }
  try {
    if ($Process.HasExited) { throw 'exited' }
    $registration = [pscustomobject][ordered]@{
      phase = $Phase; role = $Role; process = $Process; pid = [int]$Process.Id
      start_utc = $Process.StartTime.ToUniversalTime().ToString('o')
      closed = $false; observation_count = 0
      lifetime_peak_counters = $null
    }
    if (Test-MIRLinuxBenchmarkPrivateMemoryContext -Sampler $Sampler) {
      $identity = Read-MIRLinuxOwnedProcessStat -ProcessId $registration.pid
      if ($identity.pid -ne $registration.pid -or $identity.state -cin @('Z','X','absent') -or
          $null -eq $identity.start_ticks -or $identity.start_ticks -le 0) { throw 'linux-owned-process-identity' }
      $registration | Add-Member -NotePropertyName linux_start_ticks -NotePropertyValue ([long]$identity.start_ticks)
      $registration | Add-Member -NotePropertyName terminal_pending -NotePropertyValue $null
      $registration | Add-Member -NotePropertyName terminal_readback -NotePropertyValue $null
    }
    $Sampler.registrations.Add($key, $registration)
    return $registration
  } catch {
    Set-MIROwnedProcessMemoryIncomplete -Sampler $Sampler -Reason 'registration-process-unreadable'
    return $null
  }
}

function Add-MIROwnedProcessMemorySample {
  param([Parameter(Mandatory)]$Sampler)
  if ($Sampler.closed -or $Sampler.incomplete) { return }
  $elapsed = [double]($Sampler.clock.Elapsed.TotalMilliseconds)
  if ($elapsed -gt ([double]($Sampler.maximum_duration_seconds) * 1000)) {
    Set-MIROwnedProcessMemoryIncomplete -Sampler $Sampler -Reason 'duration-limit'
    return
  }
  if ($elapsed -lt [double]($Sampler.next_due_monotonic_milliseconds)) { return }
  Set-MIROwnedProcessMemoryNextDue -Sampler $Sampler
  $active = @($Sampler.registrations.Values | Where-Object { -not $_.closed } | Sort-Object phase, role)
  $terminalContext = Test-MIRLinuxBenchmarkPrivateMemoryContext -Sampler $Sampler
  if ($terminalContext) { $active = @($active | Where-Object { $null -eq $_.terminal_pending }) }
  if ($active.Count -eq 0) { return }
  if (($Sampler.observations.Count + $active.Count) -gt [int]($Sampler.maximum_observations)) {
    Set-MIROwnedProcessMemoryIncomplete -Sampler $Sampler -Reason 'observation-limit'
    return
  }
  $Sampler.cycle++
  foreach ($registration in $active) {
    try {
      $process = $registration.process
      if ($process.HasExited) {
        if ($terminalContext -and (Set-MIRLinuxBenchmarkTerminalMemoryPending -Sampler $Sampler -Registration $registration -Reason 'process-exited-before-read')) { return }
        throw 'exited'
      }
      $process.Refresh()
      if ([int]$process.Id -ne [int]$registration.pid -or
          $process.StartTime.ToUniversalTime().ToString('o') -cne [string]$registration.start_utc) {
        Set-MIROwnedProcessMemoryIncomplete -Sampler $Sampler -Reason 'process-identity-drift'
        return
      }
      if ($terminalContext) {
        try { $state = Get-MIRLinuxOwnedBenchmarkTerminalState -Registration $registration }
        catch {
          Set-MIROwnedProcessMemoryIncomplete -Sampler $Sampler -Reason 'process-identity-drift'
          return
        }
        if ($null -ne $state) {
          if (Set-MIRLinuxBenchmarkTerminalMemoryPending -Sampler $Sampler -Registration $registration -Reason 'process-exited-before-read') { return }
          Set-MIROwnedProcessMemoryIncomplete -Sampler $Sampler -Reason 'process-sample-unreadable'
          return
        }
      }
      $observation = [ordered]@{
        cycle = [int]($Sampler.cycle)
        elapsed_monotonic_milliseconds = [Math]::Round([double]($Sampler.clock.Elapsed.TotalMilliseconds), 3)
        phase = [string]$registration.phase
        role = [string]$registration.role
        pid = [int]$registration.pid
        start_utc = [string]$registration.start_utc
        working_set_bytes = [int64]$process.WorkingSet64
        private_bytes = [int64]$process.PrivateMemorySize64
      }
      if ($Sampler.linux_private_memory) {
        $readStarted = $Sampler.clock.Elapsed.TotalMilliseconds
        $includeRss = $null -ne $Sampler.PSObject.Properties['context'] -and $Sampler.context -ceq 'benchmark'
        try {
          if ($includeRss) { $memory = Read-MIRLinuxOwnedPrivateMemory -ProcessId $registration.pid -IncludeRss }
          else { $memory = Read-MIRLinuxOwnedPrivateMemory -ProcessId $registration.pid }
        }
        catch {
          if ($terminalContext -and (Set-MIRLinuxBenchmarkTerminalMemoryPending -Sampler $Sampler -Registration $registration -Reason 'linux-private-memory-unreadable')) { return }
          Set-MIROwnedProcessMemoryIncomplete -Sampler $Sampler -Reason 'linux-private-memory-unreadable'
          return
        }
        $readFinished = $Sampler.clock.Elapsed.TotalMilliseconds
        $process.Refresh()
        if ($process.HasExited) {
          if ($terminalContext -and (Set-MIRLinuxBenchmarkTerminalMemoryPending -Sampler $Sampler -Registration $registration -Reason 'process-exited-after-read')) { return }
          Set-MIROwnedProcessMemoryIncomplete -Sampler $Sampler -Reason 'process-identity-drift'
          return
        }
        if ($process.StartTime.ToUniversalTime().ToString('o') -cne $registration.start_utc) {
          Set-MIROwnedProcessMemoryIncomplete -Sampler $Sampler -Reason 'process-identity-drift'
          return
        }
        if ($terminalContext) {
          try { $state = Get-MIRLinuxOwnedBenchmarkTerminalState -Registration $registration }
          catch {
            Set-MIROwnedProcessMemoryIncomplete -Sampler $Sampler -Reason 'process-identity-drift'
            return
          }
          if ($null -ne $state) {
            if (Set-MIRLinuxBenchmarkTerminalMemoryPending -Sampler $Sampler -Registration $registration -Reason 'process-exited-after-read') { return }
            Set-MIROwnedProcessMemoryIncomplete -Sampler $Sampler -Reason 'process-identity-drift'
            return
          }
        }
        $observation.elapsed_monotonic_milliseconds = [Math]::Round($readFinished, 3)
        $observation.vm_data_bytes = $observation.private_bytes
        $observation.private_bytes = [long]($memory.resident + $memory.swap)
        $observation.private_resident_bytes = $memory.resident
        $observation.private_swap_bytes = $memory.swap
        if ($includeRss) { $observation.smaps_rss_bytes = $memory.rss }
        $observation.private_read_milliseconds = [Math]::Round($readFinished - $readStarted, 3)
      }
      $Sampler.observations.Add([pscustomobject]$observation)
      $registration.observation_count++
    } catch {
      if ($terminalContext -and (Set-MIRLinuxBenchmarkTerminalMemoryPending -Sampler $Sampler -Registration $registration -Reason 'process-sample-unreadable')) { return }
      Set-MIROwnedProcessMemoryIncomplete -Sampler $Sampler -Reason 'process-sample-unreadable'
      return
    }
  }
}

function Complete-MIROwnedProcessMemoryProcess {
  param([Parameter(Mandatory)]$Sampler,$Registration,[switch]$NaturalExit)
  if ($null -eq $Registration -or $Sampler.closed -or $Registration.closed) { return }
  $key = "$($Registration.phase)/$($Registration.role)"
  if (-not $Sampler.registrations.ContainsKey($key) -or
      ((Test-MIRLinuxBenchmarkPrivateMemoryContext -Sampler $Sampler) -and
        -not [object]::ReferenceEquals($Sampler.registrations[$key],$Registration))) {
    Set-MIROwnedProcessMemoryIncomplete -Sampler $Sampler -Reason 'completion-contract'
    return
  }
  if (-not $NaturalExit) {
    Add-MIROwnedProcessMemorySample -Sampler $Sampler
  }
  if ((Test-MIRLinuxBenchmarkPrivateMemoryContext -Sampler $Sampler) -and $null -ne $Registration.terminal_pending) {
    $state = $null
    if ($NaturalExit) {
      try { $state = Get-MIRLinuxOwnedBenchmarkTerminalState -Registration $Registration }
      catch { $state = $null }
    }
    if ($NaturalExit -and $null -ne $state) {
      $readback = $Registration.terminal_pending
      $readback.natural_exit = $true
      $readback.completion_elapsed_monotonic_milliseconds = [Math]::Round([double]$Sampler.clock.Elapsed.TotalMilliseconds,3)
      $Registration.terminal_readback = [pscustomobject]$readback
    } else {
      Set-MIROwnedProcessMemoryIncomplete -Sampler $Sampler -Reason 'terminal-readback-unconfirmed'
    }
  }
  if ($Sampler.include_lifetime_peaks) {
    try {
      $process = $Registration.process
      if ($NaturalExit -or $process.HasExited) { throw 'peak-process-exited' }
      $process.Refresh()
      if ([int]$process.Id -ne [int]$Registration.pid -or
          $process.StartTime.ToUniversalTime().ToString('o') -cne [string]$Registration.start_utc) {
        throw 'peak-process-identity'
      }
      $workingPeak = [int64]$process.PeakWorkingSet64
      # Linux ProcessInfo exposes the resident high-water mark but has no paged peak.
      $pagedPeak = if (-not $IsLinux) { [int64]$process.PeakPagedMemorySize64 }
      if ($workingPeak -le 0 -or ($null -ne $pagedPeak -and $pagedPeak -lt 0)) { throw 'peak-counter-unavailable' }
      # Read the OS high-water values at the existing close boundary. This
      # does not insert a sub-250ms sample into the periodic observations.
      $Registration.lifetime_peak_counters = [pscustomobject][ordered]@{
        phase = [string]$Registration.phase; role = [string]$Registration.role
        pid = [int]$Registration.pid; start_utc = [string]$Registration.start_utc
        observed_utc = [DateTime]::UtcNow.ToString('o')
        elapsed_monotonic_milliseconds = [Math]::Round([double]$Sampler.clock.Elapsed.TotalMilliseconds, 3)
        working_set_peak_bytes = $workingPeak
        paged_memory_peak_bytes = $pagedPeak
      }
    } catch {
      Set-MIROwnedProcessMemoryIncomplete -Sampler $Sampler -Reason 'lifetime-peak-unavailable-or-identity-drift'
    }
  }
  $Registration.closed = $true
  if ([int]$Registration.observation_count -lt 1) {
    Set-MIROwnedProcessMemoryIncomplete -Sampler $Sampler -Reason 'missing-process-observation'
  }
}

function Get-MIROwnedProcessMemorySleepMilliseconds {
  param([Parameter(Mandatory)]$Sampler,[ValidateRange(1,200)][int]$MaximumDelayMilliseconds=200)
  if ($Sampler.closed -or $Sampler.incomplete -or @($Sampler.registrations.Values | Where-Object { -not $_.closed }).Count -eq 0) {
    return $MaximumDelayMilliseconds
  }
  $remaining = [double]($Sampler.next_due_monotonic_milliseconds) - [double]($Sampler.clock.Elapsed.TotalMilliseconds)
  return [Math]::Max(1, [Math]::Min($MaximumDelayMilliseconds, [int][Math]::Ceiling($remaining)))
}

function ConvertTo-MIROwnedProcessMemoryObservationBytes {
  param([Parameter(Mandatory)]$Receipt)
  $json = $Receipt | ConvertTo-Json -Depth 8 -Compress
  return ,[Text.UTF8Encoding]::new($false).GetBytes($json)
}

function Get-MIROwnedProcessMemoryObservationReceipt {
  param([Parameter(Mandatory)]$Sampler)
  foreach ($key in $Sampler.expected_slots.Keys) {
    if (-not $Sampler.registrations.ContainsKey($key)) { Set-MIROwnedProcessMemoryIncomplete -Sampler $Sampler -Reason 'missing-expected-process' }
    elseif (-not $Sampler.registrations[$key].closed) { Set-MIROwnedProcessMemoryIncomplete -Sampler $Sampler -Reason 'open-process-registration' }
  }
  $Sampler.closed = $true
  $receipt = [ordered]@{
    kind = $Sampler.kind
    status = $(if ($Sampler.incomplete) { 'incomplete-observation' } else { 'complete-observation' })
    performance_acceptance = $false
    target_interval_milliseconds = [int]($Sampler.target_interval_milliseconds)
    maximum_duration_seconds = [int]($Sampler.maximum_duration_seconds)
    maximum_observations = [int]($Sampler.maximum_observations)
    maximum_serialized_bytes = [int64]$script:MIROwnedProcessMemoryMaximumOutputBytes
    observations = @($Sampler.observations)
    incomplete_reasons = @($Sampler.incomplete_reasons)
  }
  if ($Sampler.include_lifetime_peaks) {
    $peaks = @(
      foreach ($registration in @($Sampler.registrations.Values | Sort-Object phase, role)) {
        if ($null -eq $registration.lifetime_peak_counters) {
          Set-MIROwnedProcessMemoryIncomplete -Sampler $Sampler -Reason 'missing-lifetime-peak-counters'
        } else { $registration.lifetime_peak_counters }
      }
    )
    $receipt.lifetime_peak_counters = $peaks
    $receipt.lifetime_peak_observer = [ordered]@{
      utc_reference_before_stopwatch_start = $Sampler.peak_clock_reference_utc_before_start
      cutoff = 'OS high-water counters read before the owned stop;later exit/deinitialization is excluded'
      working_set_peak_bytes = 'System.Diagnostics.Process.PeakWorkingSet64'
      paged_memory_peak_bytes = 'System.Diagnostics.Process.PeakPagedMemorySize64;not sampled private_bytes'
      changes_periodic_observations = $false
    }
    if ($IsLinux) {
      $receipt.lifetime_peak_observer.platform = 'linux'
      $receipt.lifetime_peak_observer.paged_memory_peak_bytes = $null
      $receipt.lifetime_peak_observer.sampled_private_bytes = $script:MIRLinuxOwnedPrivateMemoryMeasure
    }
    $receipt.status = if ($Sampler.incomplete) { 'incomplete-observation' } else { 'complete-observation' }
    $receipt.incomplete_reasons = @($Sampler.incomplete_reasons)
  }
  if ($null -ne $Sampler.PSObject.Properties['context'] -and $Sampler.context -ceq 'benchmark') {
    $receipt.context = 'benchmark'
    if ($Sampler.linux_private_memory) {
      $receipt.sampled_private_measure = $script:MIRLinuxOwnedPrivateMemoryMeasure
      $receipt.sampled_rss_diagnostic_measure = 'smaps_rollup_Rss'
      foreach ($registration in $Sampler.registrations.Values) {
        if ($null -ne $registration.terminal_pending -and $null -eq $registration.terminal_readback) {
          Set-MIROwnedProcessMemoryIncomplete -Sampler $Sampler -Reason 'terminal-readback-unconfirmed'
        } elseif ($null -ne $registration.terminal_readback) {
          $receipt.terminal_readback = $registration.terminal_readback
        }
      }
      $receipt.status = if ($Sampler.incomplete) { 'incomplete-observation' } else { 'complete-observation' }
      $receipt.incomplete_reasons = @($Sampler.incomplete_reasons)
    }
  }
  $bytes = ConvertTo-MIROwnedProcessMemoryObservationBytes -Receipt $receipt
  if ($bytes.Length -gt [int64]$script:MIROwnedProcessMemoryMaximumOutputBytes) {
    $Sampler.observations.Clear()
    Set-MIROwnedProcessMemoryIncomplete -Sampler $Sampler -Reason 'serialized-output-limit'
    $receipt.status = 'incomplete-observation'
    $receipt.observations = @()
    $receipt.incomplete_reasons = @($Sampler.incomplete_reasons)
    $bytes = ConvertTo-MIROwnedProcessMemoryObservationBytes -Receipt $receipt
  }
  if ($bytes.Length -gt [int64]$script:MIROwnedProcessMemoryMaximumOutputBytes) {
    throw '[mir5-owned-process-memory-receipt-limit]'
  }
  return [pscustomobject]$receipt
}

function Write-MIROwnedProcessMemoryObservationReceipt {
  param(
    [Parameter(Mandatory)]$Sampler,
    [Parameter(Mandatory)][string]$Path
  )
  $receipt = Get-MIROwnedProcessMemoryObservationReceipt -Sampler $Sampler
  $bytes = ConvertTo-MIROwnedProcessMemoryObservationBytes -Receipt $receipt
  if ($bytes.Length -gt [int64]$script:MIROwnedProcessMemoryMaximumOutputBytes) {
    throw '[mir5-owned-process-memory-receipt-limit]'
  }
  [IO.File]::WriteAllBytes($Path, $bytes)
  return $receipt
}
