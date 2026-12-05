# No Factorio, package, direct library, engine, systemd manager, or native
# governor is started. This is a disposable-spool control for the dispatcher.
[CmdletBinding()]
param([string]$RepoRoot=(Resolve-Path (Join-Path $PSScriptRoot '../..')).Path)

$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
$dispatcher=Join-Path $RepoRoot 'tools/commands/workspace/Invoke-MIRGunmetalNativeDispatcher.ps1'
$installer=Join-Path $RepoRoot 'tools/commands/workspace/Install-MIRGunmetalNativeDispatcher.ps1'
. $dispatcher
. $installer
$readDispatcherJournal = ${function:Get-MIRGunmetalDispatcherJournalTerminal}
$readNativeBlocker = ${function:Get-MIRGunmetalDispatcherNativeBlocker}

$script:checks=0
$script:launches=0
$script:fakeState='gone'
$script:fakeFactorioActive=$false
$script:nextLaunchState='active'
$script:fakeJournal=[pscustomobject]@{observed=$false;exit_code=$null}
$script:fakeInvocation='0123456789abcdef0123456789abcdef'

function Assert-Dispatcher {
  param([bool]$Condition,[string]$Name)
  if (-not $Condition) { throw "[gunmetal-dispatcher-control-$Name]" }
  $script:checks++
}

function Refuses-Dispatcher {
  param([scriptblock]$Action,[string]$Expected)
  $message = ''
  try {
    & $Action | Out-Null
  } catch {
    $message = $_.Exception.Message
  }
  Assert-Dispatcher $message.Contains($Expected) "$Expected observed=$message"
}

function Invoke-MIRGunmetalDispatcherSystemctl {
  param([Parameter(Mandatory)][string[]]$Arguments)
  switch ($script:fakeState) {
    'active' {
      return [pscustomobject]@{ exit_code = 0; lines = @('LoadState=loaded','ActiveState=active','SubState=running','MainPID=4242',('InvocationID='+$script:fakeInvocation),'Result=success','ExecMainCode=','ExecMainStatus=') }
    }
    'exited' {
      return [pscustomobject]@{ exit_code = 0; lines = @('LoadState=loaded','ActiveState=active','SubState=exited','MainPID=0',('InvocationID='+$script:fakeInvocation),'Result=success','ExecMainCode=exited','ExecMainStatus=0') }
    }
    'failed' {
      return [pscustomobject]@{ exit_code = 0; lines = @('LoadState=loaded','ActiveState=failed','SubState=failed','MainPID=0',('InvocationID='+$script:fakeInvocation),'Result=exit-code','ExecMainCode=exited','ExecMainStatus=1') }
    }
    'activating-without-pid' {
      return [pscustomobject]@{ exit_code = 0; lines = @('LoadState=loaded','ActiveState=activating','SubState=start','MainPID=0','InvocationID=','Result=success','ExecMainCode=','ExecMainStatus=') }
    }
    'query-partial' { return [pscustomobject]@{ exit_code = 0; lines = @('LoadState=loaded','ActiveState=active','MainPID=4242') } }
    'query-error' { return [pscustomobject]@{ exit_code = 1; lines = @('Failed to connect to bus') } }
    default {
      return [pscustomobject]@{ exit_code = 0; lines = @('LoadState=not-found','ActiveState=inactive','SubState=dead','MainPID=0','InvocationID=','Result=','ExecMainCode=','ExecMainStatus=') }
    }
  }
}
function Test-MIRGunmetalDispatcherFactorioActive {
  return $script:fakeFactorioActive
}

function Get-MIRGunmetalDispatcherNativeBlocker {
  param([string[]]$SharedLibraryRoots)
  & $readNativeBlocker -SharedLibraryRoots $SharedLibraryRoots -UserSliceRoot $script:fakeUserSliceRoot
}

function Invoke-MIRGunmetalDispatcherLauncher {
  param([Parameter(Mandatory)][string]$Path)
  $script:launches++
  $script:fakeState=$script:nextLaunchState
  return [pscustomobject]@{exit_code=0;lines=@('{"event":"systemd-launch-returned","exit_code":0}')}
}
function Get-MIRGunmetalDispatcherJournalTerminal {
  param([Parameter(Mandatory)][string]$InvocationId,[string]$Unit,[string]$PacketSha256)
  return $script:fakeJournal
}

function Invoke-MIRGunmetalDispatcherJournalctl {
  param([Parameter(Mandatory)][string[]]$Arguments)
  $script:journalReads++
  if ($Arguments[0] -clike 'USER_INVOCATION_ID=*') { return $script:journalManagerReply }
  return $script:journalHookReply
}

function Test-DispatcherExitJournal {
  $packet = 'A' * 64
  $unit = 'mir-native.service'
  $invocation = $script:fakeInvocation
  $args = @{ Unit = $unit; InvocationId = $invocation; PacketSha256 = $packet }
  $entry = @{
    _SYSTEMD_USER_UNIT = $unit
    _SYSTEMD_INVOCATION_ID = $invocation
    _TRANSPORT = 'stdout'
    MESSAGE = "MIR_NATIVE_SYSTEMD_EXIT_V1 invocation=$invocation packet=$packet result=success code=exited status=0"
  }
  $hook = $entry | ConvertTo-Json -Compress
  $exit = ConvertFrom-MIRGunmetalDispatcherExitJournal @args -HookRecords @($hook)
  Assert-Dispatcher ($exit.observed -and $exit.exit_code -eq 0 -and $exit.source -ceq 'systemd-exit-hook') 'collected-hook-exit-zero'

  $wrongUnit = $hook.Replace($unit,'another.service')
  $wrongInvocation = $hook.Replace($invocation,('1' * 32))
  $wrongPacket = $hook.Replace($packet,('B' * 64))
  $exit = ConvertFrom-MIRGunmetalDispatcherExitJournal @args -HookRecords @($wrongUnit,$wrongInvocation,$wrongPacket,'null','[]')
  Assert-Dispatcher (-not $exit.observed -and -not $exit.conflict) 'foreign-exit-records-ignored'

  $terminal = @{USER_INVOCATION_ID=$invocation;MESSAGE='Main process exited, code=exited, status=7/NOTRUNNING'} | ConvertTo-Json -Compress
  $exit = ConvertFrom-MIRGunmetalDispatcherExitJournal @args -ManagerRecords @($terminal)
  Assert-Dispatcher ($exit.observed -and $exit.exit_code -eq 7 -and $exit.source -ceq 'manager-journal') 'legacy-manager-exit-preserved'
  $exit = ConvertFrom-MIRGunmetalDispatcherExitJournal @args -ManagerRecords @($terminal) -HookRecords @($hook)
  Assert-Dispatcher (-not $exit.observed -and $exit.conflict) 'conflicting-exit-evidence-refused'
  $exit = ConvertFrom-MIRGunmetalDispatcherExitJournal @args -HookRecords @($hook,$hook)
  Assert-Dispatcher (-not $exit.observed -and $exit.conflict) 'duplicate-hook-evidence-refused'

  $timeout = $hook.Replace('result=success code=exited status=0','result=timeout code=killed status=TERM')
  $exit = ConvertFrom-MIRGunmetalDispatcherExitJournal @args -HookRecords @($timeout)
  Assert-Dispatcher ($exit.observed -and $null -eq $exit.exit_code -and $exit.service_result -ceq 'timeout' -and $exit.exit_status -ceq 'TERM') 'collected-timeout-preserved'

  $script:journalReads = 0
  $script:journalManagerReply = [pscustomobject]@{exit_code=0;lines=@($terminal);diagnostics=$false}
  $script:journalHookReply = [pscustomobject]@{exit_code=1;lines=@();diagnostics=$false}
  $exit = & $readDispatcherJournal @args
  Assert-Dispatcher ($exit.observed -and $exit.exit_code -eq 7 -and $script:journalReads -eq 2) 'absent-optional-grep-preserves-manager-exit'

  $script:journalReads = 0
  $script:journalManagerReply.lines = @()
  $exit = & $readDispatcherJournal @args
  Assert-Dispatcher (-not $exit.observed -and -not $exit.PSObject.Properties['incomplete'] -and
    $script:journalReads -eq 8) 'two-empty-journal-queries-confirm-no-terminal'

  $script:journalReads = 0
  $script:journalManagerReply.lines = @($terminal)
  $script:journalHookReply.diagnostics = $true
  $exit = & $readDispatcherJournal @args
  Assert-Dispatcher ($exit.incomplete -and -not $exit.observed -and $script:journalReads -eq 8) 'hook-query-error-does-not-count-as-no-match'

  $script:journalReads = 0
  $script:journalManagerReply = [pscustomobject]@{exit_code=1;lines=@();diagnostics=$true}
  $script:journalHookReply = [pscustomobject]@{exit_code=0;lines=@($hook);diagnostics=$false}
  $exit = & $readDispatcherJournal @args
  Assert-Dispatcher ($exit.incomplete -and -not $exit.observed -and $script:journalReads -eq 8) 'manager-query-error-keeps-conflict-check-pending'
}

$script:installState='success'
$script:installCalls=[Collections.Generic.List[string]]::new()
function Get-MIRGunmetalDispatcherInstallLinger { return [pscustomobject]@{exit_code=0;lines=@('yes')} }
function Invoke-MIRGunmetalDispatcherInstallSystemctl {
  param([Parameter(Mandatory)][string[]]$Arguments)
  $script:installCalls.Add(($Arguments -join ' '))
  if ($Arguments[0] -ceq 'show') {
    $unit = $Arguments[$Arguments.Count - 1]
    $unitPath = Join-Path $Plan.unit_directory $unit
    if (Test-Path -LiteralPath $unitPath -PathType Leaf) {
      return [pscustomobject]@{ exit_code = 0; lines = @('LoadState=loaded','ActiveState=inactive',('FragmentPath='+$unitPath),'DropInPaths=') }
    }
    return [pscustomobject]@{ exit_code = 4; lines = @('LoadState=not-found','ActiveState=inactive','FragmentPath=','DropInPaths=') }
  }
  if ($script:installState -ceq 'reload-fail' -and $Arguments[0] -ceq 'daemon-reload') {
    return [pscustomobject]@{ exit_code = 1; lines = @('reload failed') }
  }
  if ($script:installState -ceq 'enable-fail' -and $Arguments[0] -ceq 'enable') {
    return [pscustomobject]@{ exit_code = 1; lines = @('enable failed') }
  }
  return [pscustomobject]@{ exit_code = 0; lines = @() }
}

function New-DispatcherPolicy {
  param([Parameter(Mandatory)]$Control,[Parameter(Mandatory)][string]$RequestId,[Parameter(Mandatory)][string]$PacketText,[string]$ResultStatus='passed')
  $case=Join-Path $Control.checkout ('build/p/'+$RequestId)
  $resultDirectory=Join-Path $Control.result_root $RequestId
  [IO.Directory]::CreateDirectory($case)|Out-Null
  [IO.Directory]::CreateDirectory($resultDirectory)|Out-Null
  $launcher=Join-Path $case 'Launch-Transient.sh'
  $packet=Join-Path $case 'packet.json'
  $result=Join-Path $resultDirectory 'result.json'
  [IO.File]::WriteAllText($launcher,"#!/bin/bash`nexit 0`n",[Text.UTF8Encoding]::new($false))
  [IO.File]::WriteAllText($packet,('{"packet":"'+$PacketText+'"}'+"`n"),[Text.UTF8Encoding]::new($false))
  $policy=[ordered]@{schema=1;kind='MIRGunmetalNativeDispatcherPolicyV1';execution_account=[Environment]::UserName;spool_root=$Control.spool;allowed_checkout_root=$Control.checkout;allowed_result_root=$Control.result_root;native_unit='mir-native.service';approval=[ordered]@{request_id=$RequestId;owner=[Environment]::UserName;reviewed_by='independent-review';review_reference='https://example.invalid/review';execution_class='functional-not-timing';launcher_relative_path=('build/p/'+$RequestId+'/Launch-Transient.sh');launcher_sha256=(Get-FileHash -LiteralPath $launcher -Algorithm SHA256).Hash;packet_relative_path=('build/p/'+$RequestId+'/packet.json');packet_sha256=(Get-FileHash -LiteralPath $packet -Algorithm SHA256).Hash;result_path=$result;result_kind='MIRDispatcherControlResultV1';result_status=$ResultStatus}}
  $path=Join-Path $Control.root ($RequestId+'-policy.json')
  $policy|ConvertTo-Json -Depth 12|Set-Content -LiteralPath $path -NoNewline
  return Get-MIRGunmetalDispatcherPolicy -Path $path
}

function New-DispatcherControl {
  param([Parameter(Mandatory)][string]$Name,[string]$BaseDirectory=[IO.Path]::GetTempPath())
  $parent=(Resolve-Path -LiteralPath $BaseDirectory).Path.TrimEnd([IO.Path]::DirectorySeparatorChar)
  $root=Join-Path $parent ('mir-dispatcher-'+$Name+'-'+[guid]::NewGuid().ToString('N'))
  $control=[pscustomobject]@{root=$root;parent=$parent;checkout=(Join-Path $root 'checkout');result_root=(Join-Path $root 'result-root');spool=(Join-Path $root 'spool')}
  foreach($directory in @($control.checkout,$control.result_root,$control.spool)){[IO.Directory]::CreateDirectory($directory)|Out-Null}
  $control|Add-Member -NotePropertyName base -NotePropertyValue (New-DispatcherPolicy -Control $control -RequestId ('native-control-'+$Name) -PacketText 'base')
  return $control
}
function Write-DispatcherResult { param([Parameter(Mandatory)]$Policy,[string]$Status=$Policy.approval.result_status)[IO.File]::WriteAllText($Policy.approval.result_path,('{"kind":"MIRDispatcherControlResultV1","status":"'+$Status+'","packet_sha256":"'+$Policy.approval.packet_sha256+'"}'+"`n"),[Text.UTF8Encoding]::new($false)) }
function Read-DispatcherTerminal { param([Parameter(Mandatory)]$Control,[Parameter(Mandatory)][string]$RequestId) return (Get-Content -LiteralPath (Join-Path $Control.spool ('terminal/'+$RequestId+'.json')) -Raw|ConvertFrom-Json) }
function Remove-DispatcherControl {
  param([Parameter(Mandatory)]$Control)
  if (-not (Test-Path -LiteralPath $Control.root -PathType Container)) { return }
  $root = Get-Item -LiteralPath (Resolve-Path -LiteralPath $Control.root).Path
  if ($root.Parent.FullName -ne $Control.parent -or $root.Name -notlike 'mir-dispatcher-*' -or
      ($root.Attributes -band [IO.FileAttributes]::ReparsePoint)) { throw '[gunmetal-dispatcher-control-cleanup-path]' }
  [IO.Directory]::Delete($root.FullName, $true)
}

$controls=@()
try {
  $hostFiles=New-DispatcherControl -Name 'host-files';$controls+=@($hostFiles)
  $script:fakeUserSliceRoot=Join-Path $hostFiles.root 'user.slice'
  [IO.Directory]::CreateDirectory($script:fakeUserSliceRoot)|Out-Null

  # Gunmetal's real user manager records USER_INVOCATION_ID for a transient
  # unit. Do not silently switch back to the system-manager journal field.
  Assert-Dispatcher ((Get-Content -LiteralPath $dispatcher -Raw).Contains('USER_INVOCATION_ID=$InvocationId')) 'user-manager-journal-field-pinned'

  # Packet bytes are authenticated when a policy is read, before any request
  # snapshot, and again immediately before its launcher boundary.
  $identity=New-DispatcherControl -Name 'identity';$controls+=@($identity)
  [IO.File]::AppendAllText((Join-Path $identity.checkout 'build/p/native-control-identity/packet.json'),"changed`n")
  Refuses-Dispatcher {Get-MIRGunmetalDispatcherPolicy -Path $identity.base.path} '[mir-gunmetal-dispatcher-packet-hash]'
  $policyMutation=New-DispatcherControl -Name 'policy-mutation';$controls+=@($policyMutation)
  [IO.File]::AppendAllText($policyMutation.base.path," `n")
  Refuses-Dispatcher {New-MIRGunmetalDispatcherRequestSnapshot -BasePolicy $policyMutation.base -CandidatePolicy $policyMutation.base} '[mir-gunmetal-dispatcher-policy-source-hash]'

  # A controller success is a reviewed exact protocol conclusion, not a
  # generic exit code. The demonstrated source-controller conclusion is
  # admitted verbatim; pending independent review is deliberately not one.
  $precise=New-DispatcherControl -Name 'precise-status';$controls+=@($precise)
  $sourceConclusion=New-DispatcherPolicy -Control $precise -RequestId 'native-control-precise-source' -PacketText 'source' -ResultStatus 'source-earned-and-read-only-cold-observed'
  Write-DispatcherResult -Policy $sourceConclusion
  $sourceResult=Get-MIRGunmetalDispatcherResult -Approval $sourceConclusion.approval
  Assert-Dispatcher ($sourceResult.valid-and$sourceResult.status-ceq'source-earned-and-read-only-cold-observed') 'precise-controller-conclusion-bound'
  Refuses-Dispatcher {New-DispatcherPolicy -Control $precise -RequestId 'native-control-precise-awaiting' -PacketText 'awaiting' -ResultStatus 'completed-await-independent-review'} '[mir-gunmetal-dispatcher-policy-result-status]'

  # A submit crash may leave request.json durable before its pending pointer.
  # Retrying the exact reviewed policy adopts that snapshot; a second retry
  # adopts the exact pending pointer rather than minting another request.
  $snapshotRecovery=New-DispatcherControl -Name 'snapshot-recovery';$controls+=@($snapshotRecovery)
  New-MIRGunmetalDispatcherDirectories -Policy $snapshotRecovery.base
  $orphanSnapshot=New-MIRGunmetalDispatcherRequestSnapshot -BasePolicy $snapshotRecovery.base -CandidatePolicy $snapshotRecovery.base
  Assert-Dispatcher ($orphanSnapshot.recovered-eq$false) 'normal-snapshot-created-before-pointer'
  $recoveredSubmission=Submit-MIRGunmetalDispatcherApproved -Policy $snapshotRecovery.base
  Assert-Dispatcher ($recoveredSubmission.status-ceq'queued'-and(Test-Path -LiteralPath (Join-Path $snapshotRecovery.spool 'state/pending.json'))) 'normal-snapshot-retry-adopted'
  $repeatedSubmission=Submit-MIRGunmetalDispatcherApproved -Policy $snapshotRecovery.base
  Assert-Dispatcher ($repeatedSubmission.status-ceq'already-queued') 'normal-pending-retry-adopted'

  # One active job can carry exactly one distinct immutable successor. The
  # successor is a copied reviewed policy, not a mutable installed-policy read.
  $normal=New-DispatcherControl -Name 'normal';$controls+=@($normal)
  $script:fakeState='gone';$script:nextLaunchState='active';$script:fakeJournal=[pscustomobject]@{observed=$false;exit_code=$null}
  $queued=Submit-MIRGunmetalDispatcherApproved -Policy $normal.base
  Assert-Dispatcher ($queued.status-ceq'queued'-and(Test-Path -LiteralPath (Join-Path $normal.spool 'state/pending.signal'))) 'initial-policy-snapshotted-and-signalled'
  $first=Invoke-MIRGunmetalDispatcherConsume -Policy $normal.base
  Assert-Dispatcher ($first.status-ceq'submitted'-and$script:launches-eq1-and-not(Test-Path -LiteralPath (Join-Path $normal.spool 'state/pending.signal'))) 'active-launch-once-and-signal-consumed'
  $successor=New-DispatcherPolicy -Control $normal -RequestId 'native-control-normal-successor' -PacketText 'successor'
  $pending=Submit-MIRGunmetalDispatcherSuccessor -BasePolicy $normal.base -SuccessorPolicyPath $successor.path
  Assert-Dispatcher ($pending.request_id-ceq$successor.approval.request_id-and(Test-Path -LiteralPath (Join-Path $normal.spool ('requests/'+$successor.approval.request_id+'/policy.json')))) 'one-immutable-successor-snapshot'
  $secondSuccessor=New-DispatcherPolicy -Control $normal -RequestId 'native-control-normal-third' -PacketText 'third'
  Refuses-Dispatcher {Submit-MIRGunmetalDispatcherSuccessor -BasePolicy $normal.base -SuccessorPolicyPath $secondSuccessor.path} '[mir-gunmetal-dispatcher-pending-slot-not-empty]'
  $runningPath=Join-Path $normal.spool 'state/running.json'
  $pendingPath=Join-Path $normal.spool 'state/pending.json'
  $terminalPath=Join-Path $normal.spool ('terminal/'+$normal.base.approval.request_id+'.json')
  $runningHash=(Get-FileHash -LiteralPath $runningPath).Hash
  $runningBytes=[IO.File]::ReadAllBytes($runningPath)
  $pendingHash=(Get-FileHash -LiteralPath $pendingPath).Hash
  $runningRetry = Submit-MIRGunmetalDispatcherApproved -Policy $normal.base
  Assert-Dispatcher ($runningRetry.kind -ceq 'MIRGunmetalNativeDispatcherSubmissionV2' -and
    $runningRetry.status -ceq 'already-running' -and $runningRetry.receipt_path -ceq $runningPath -and
    $runningRetry.request_id -ceq $normal.base.approval.request_id -and
    $runningRetry.policy_sha256 -ceq $normal.base.policy_sha256 -and
    $runningRetry.invocation_id -ceq $script:fakeInvocation -and $script:launches -eq 1 -and
    (Get-FileHash -LiteralPath $runningPath).Hash -ceq $runningHash -and
    (Get-FileHash -LiteralPath $pendingPath).Hash -ceq $pendingHash) 'running-submit-retry-preserves-invocation-and-successor'
  $conflict = Get-Content -LiteralPath $normal.base.path -Raw | ConvertFrom-Json
  $conflict.approval.review_reference = 'control-conflicting-review'
  $conflictPath = Join-Path $normal.root 'conflicting-review.json'
  Write-MIRGunmetalDispatcherJson -Path $conflictPath -Value $conflict -NewOnly
  Refuses-Dispatcher { Submit-MIRGunmetalDispatcherSuccessor -BasePolicy $normal.base -SuccessorPolicyPath $conflictPath } '[mir-gunmetal-dispatcher-submit-retry-identity]'
  Assert-Dispatcher ($script:launches -eq 1 -and (Get-FileHash -LiteralPath $pendingPath).Hash -ceq $pendingHash) 'conflicting-submit-retry-preserves-successor'
  foreach($mode in @('query-error','query-partial')){
    $script:fakeState=$mode
    $observation=Invoke-MIRGunmetalDispatcherConsume -Policy $normal.base
    Assert-Dispatcher ($observation.status-ceq'waiting-for-native-unit-observation' -and $script:launches-eq1 -and
      (Test-Path -LiteralPath $runningPath) -and (Get-FileHash -LiteralPath $runningPath).Hash-ceq$runningHash -and
      (Get-FileHash -LiteralPath $pendingPath).Hash-ceq$pendingHash -and
      -not (Test-Path -LiteralPath $terminalPath)) "running-$mode-preserves-invocation-and-successor"
  }
  Write-DispatcherResult -Policy $normal.base
  $script:fakeState = 'gone'
  $script:fakeJournal = [pscustomobject]@{observed=$false;exit_code=$null;incomplete=$true}
  $observation = Invoke-MIRGunmetalDispatcherConsume -Policy $normal.base
  Assert-Dispatcher ($null -ne $observation -and $observation.status -ceq 'waiting-for-native-exit-journal-observation' -and
    $script:launches -eq 1 -and (Get-FileHash -LiteralPath $runningPath).Hash -ceq $runningHash -and
    (Get-FileHash -LiteralPath $pendingPath).Hash -ceq $pendingHash -and
    -not (Test-Path -LiteralPath $terminalPath)) 'journal-unavailable-preserves-invocation-and-successor'
  $script:fakeJournal = [pscustomobject]@{observed=$true;exit_code=0}
  $null=Invoke-MIRGunmetalDispatcherConsume -Policy $normal.base
  $terminal=Read-DispatcherTerminal -Control $normal -RequestId $normal.base.approval.request_id
  Assert-Dispatcher ($terminal.status-ceq'succeeded'-and$terminal.packet_sha256-ceq$normal.base.approval.packet_sha256-and$terminal.completion_envelope_sha256-match'^[A-F0-9]{64}$') 'packet-result-invocation-envelope-success'
  $terminalHash = Get-MIRGunmetalDispatcherSha256 $terminalPath
  [IO.File]::WriteAllBytes($runningPath, $runningBytes)
  $terminalRetry = Submit-MIRGunmetalDispatcherSuccessor -BasePolicy $normal.base -SuccessorPolicyPath $normal.base.path
  Assert-Dispatcher ($terminalRetry.status -ceq 'already-terminal' -and $terminalRetry.receipt_path -ceq $terminalPath -and
    $terminalRetry.terminal_status -ceq 'succeeded' -and $terminalRetry.dispatch_id -ceq $terminal.dispatch_id -and
    $script:launches -eq 1 -and (Get-MIRGunmetalDispatcherSha256 $terminalPath) -ceq $terminalHash -and
    (Get-MIRGunmetalDispatcherSha256 $runningPath) -ceq $runningHash -and
    (Get-MIRGunmetalDispatcherSha256 $pendingPath) -ceq $pendingHash) 'terminal-submit-retry-precedes-stale-running-receipt'
  $finalized = Invoke-MIRGunmetalDispatcherConsume -Policy $normal.base
  Assert-Dispatcher ($finalized.status -ceq 'running-terminal-finalized' -and $script:launches -eq 1) 'consumer-retains-terminal-cleanup-ownership'
  $script:fakeState='gone';$script:nextLaunchState='active';$null=Invoke-MIRGunmetalDispatcherConsume -Policy $normal.base
  Assert-Dispatcher ($script:launches-eq2-and(Get-MIRGunmetalDispatcherStateRecord -Policy $normal.base -Name running).request_id-ceq$successor.approval.request_id) 'successor-starts-only-after-prior-success'

  if ($IsLinux) {
    $queuedAfterLaunch = Submit-MIRGunmetalDispatcherSuccessor -BasePolicy $normal.base -SuccessorPolicyPath $secondSuccessor.path
    Assert-Dispatcher ($queuedAfterLaunch.status -ceq 'queued') 'separate-successor-queued-for-retired-retry'
    $unsubmitted = New-DispatcherPolicy -Control $normal -RequestId 'native-control-retired-unsubmitted' -PacketText 'unsubmitted'
    $retiredInputs = @{}
    foreach ($path in @($normal.base.approval.packet, $normal.base.approval.launcher, $unsubmitted.approval.packet)) {
      $retiredInputs[$path] = [IO.File]::ReadAllBytes($path)
    }
    $activeHash = Get-MIRGunmetalDispatcherSha256 $runningPath
    $successorPendingHash = Get-MIRGunmetalDispatcherSha256 $pendingPath
    $archivedPolicy = Join-Path (Get-MIRGunmetalDispatcherRequestDirectory -Policy $normal.base -RequestId $terminal.request_id) 'policy.json'
    try {
      Remove-Item -LiteralPath @($normal.base.approval.packet, $normal.base.approval.launcher)
      $approvedRetry = & $dispatcher -Mode SubmitApproved -PolicyPath $normal.base.path
      $successorRetry = & $dispatcher -Mode SubmitSuccessor -PolicyPath $successor.path -SuccessorPolicyPath $archivedPolicy
      foreach ($retry in @($approvedRetry, $successorRetry)) {
        Assert-Dispatcher ($retry.status -ceq 'already-terminal' -and $retry.terminal_status -ceq 'succeeded' -and
          $retry.receipt_path -ceq $terminalPath -and $retry.dispatch_id -ceq $terminal.dispatch_id -and
          $retry.policy_sha256 -ceq $normal.base.policy_sha256 -and $retry.side_effects -ceq 'none') 'retired-inputs-recover-completed-receipt'
      }
      [IO.File]::WriteAllText($normal.base.approval.launcher, 'changed launcher')
      Refuses-Dispatcher { & $dispatcher -Mode SubmitApproved -PolicyPath $normal.base.path } '[mir-gunmetal-dispatcher-launcher-hash]'
      Remove-Item -LiteralPath $normal.base.approval.launcher
      Refuses-Dispatcher { & $dispatcher -Mode SubmitSuccessor -PolicyPath $successor.path -SuccessorPolicyPath $conflictPath } '[mir-gunmetal-dispatcher-submit-retry-identity]'
      Refuses-Dispatcher { & $dispatcher -Mode SubmitSuccessor -PolicyPath $normal.base.path -SuccessorPolicyPath $successor.path } '[mir-gunmetal-dispatcher-path-missing]'
      Refuses-Dispatcher { & $dispatcher -Mode ValidatePolicy -PolicyPath $normal.base.path } '[mir-gunmetal-dispatcher-path-missing]'

      $terminalFile = Read-MIRGunmetalDispatcherJson -Path $terminalPath -IncludeBytes
      try {
        $terminalFile.value.packet_sha256 = '0'*64
        Write-MIRGunmetalDispatcherJson -Path $terminalPath -Value $terminalFile.value
        Refuses-Dispatcher { & $dispatcher -Mode SubmitApproved -PolicyPath $normal.base.path } '[mir-gunmetal-dispatcher-submit-retry-identity]'
      } finally { [IO.File]::WriteAllBytes($terminalPath, $terminalFile.bytes) }

      $archivedPolicyBytes = [IO.File]::ReadAllBytes($archivedPolicy)
      try {
        [IO.File]::WriteAllBytes($archivedPolicy, [IO.File]::ReadAllBytes($conflictPath))
        Refuses-Dispatcher { & $dispatcher -Mode SubmitApproved -PolicyPath $normal.base.path } '[mir-gunmetal-dispatcher-request-policy-hash]'
      } finally { [IO.File]::WriteAllBytes($archivedPolicy, $archivedPolicyBytes) }

      Remove-Item -LiteralPath $unsubmitted.approval.packet
      Refuses-Dispatcher { & $dispatcher -Mode SubmitSuccessor -PolicyPath $successor.path -SuccessorPolicyPath $unsubmitted.path } '[mir-gunmetal-dispatcher-path-missing]'
      $unsubmittedRequest = Get-MIRGunmetalDispatcherRequestDirectory -Policy $normal.base -RequestId $unsubmitted.approval.request_id
      Assert-Dispatcher ($script:launches -eq 2 -and -not (Test-Path -LiteralPath $unsubmittedRequest) -and
        (Get-MIRGunmetalDispatcherSha256 $terminalPath) -ceq $terminalHash -and
        (Get-MIRGunmetalDispatcherSha256 $pendingPath) -ceq $successorPendingHash -and
        (Get-MIRGunmetalDispatcherSha256 $runningPath) -ceq $activeHash) 'retired-retries-and-refusals-preserve-dispatch-state'
    } finally {
      foreach ($path in $retiredInputs.Keys) { [IO.File]::WriteAllBytes($path, $retiredInputs[$path]) }
    }
  }

  $withdrawal = New-DispatcherControl -Name 'withdrawal'; $controls += @($withdrawal)
  $null = Submit-MIRGunmetalDispatcherApproved -Policy $withdrawal.base
  $script:fakeState = 'gone'
  $null = Invoke-MIRGunmetalDispatcherConsume -Policy $withdrawal.base
  $beforeLaunches = $script:launches
  $duplicate = New-DispatcherPolicy -Control $withdrawal -RequestId 'native-control-withdrawal-duplicate' -PacketText 'duplicate'
  $queued = Submit-MIRGunmetalDispatcherSuccessor -BasePolicy $withdrawal.base -SuccessorPolicyPath $duplicate.path
  $withdrawArgs = @{Policy=$withdrawal.base; RequestId=$queued.request_id; PolicySha256=$queued.policy_sha256}
  $pendingPath = Join-Path $withdrawal.spool 'state/pending.json'
  $runningPath = Join-Path $withdrawal.spool 'state/running.json'
  $pendingHash = Get-MIRGunmetalDispatcherSha256 $pendingPath
  $runningHash = Get-MIRGunmetalDispatcherSha256 $runningPath
  Refuses-Dispatcher { Withdraw-MIRGunmetalDispatcherPending -Policy $withdrawal.base -RequestId 'native-control-withdrawal-other' -PolicySha256 $queued.policy_sha256 } '[mir-gunmetal-dispatcher-withdrawal-identity]'
  Refuses-Dispatcher { Withdraw-MIRGunmetalDispatcherPending -Policy $withdrawal.base -RequestId $queued.request_id -PolicySha256 ('0'*64) } '[mir-gunmetal-dispatcher-withdrawal-identity]'
  $heldLock = Enter-MIRGunmetalDispatcherLock -Policy $withdrawal.base
  try {
    Assert-Dispatcher ((Withdraw-MIRGunmetalDispatcherPending @withdrawArgs).status -ceq 'busy') 'withdrawal-uses-dispatcher-lock'
  } finally { $heldLock.Dispose() }
  foreach ($state in @('hold','intent')) {
    $statePath = Join-Path $withdrawal.spool "state/$state.json"
    Write-MIRGunmetalDispatcherJson -Path $statePath -Value @{request_id=$queued.request_id}
    Refuses-Dispatcher { Withdraw-MIRGunmetalDispatcherPending @withdrawArgs } '[mir-gunmetal-dispatcher-withdrawal-ineligible]'
    Remove-Item -LiteralPath $statePath
  }
  Assert-Dispatcher ((Get-MIRGunmetalDispatcherSha256 $pendingPath) -ceq $pendingHash) 'withdrawal-refusals-preserve-pending-bytes'
  $withdrawn = Withdraw-MIRGunmetalDispatcherPending @withdrawArgs
  Assert-Dispatcher ($withdrawn.status -ceq 'withdrawn' -and -not (Test-Path -LiteralPath $pendingPath) -and
    (Get-MIRGunmetalDispatcherSha256 $withdrawn.receipt_path) -ceq $pendingHash -and
    (Get-MIRGunmetalDispatcherSha256 $runningPath) -ceq $runningHash) 'withdrawal-retires-exact-pointer-and-preserves-unrelated-running'
  Refuses-Dispatcher { Submit-MIRGunmetalDispatcherSuccessor -BasePolicy $withdrawal.base -SuccessorPolicyPath $duplicate.path } '[mir-gunmetal-dispatcher-withdrawn-request-duplicate]'
  $replacement = New-DispatcherPolicy -Control $withdrawal -RequestId 'native-control-withdrawal-replacement' -PacketText 'different reviewed work'
  $null = Submit-MIRGunmetalDispatcherSuccessor -BasePolicy $withdrawal.base -SuccessorPolicyPath $replacement.path
  $replacementHash = Get-MIRGunmetalDispatcherSha256 $pendingPath
  Assert-Dispatcher ((Withdraw-MIRGunmetalDispatcherPending @withdrawArgs).status -ceq 'already-withdrawn' -and
    (Get-MIRGunmetalDispatcherSha256 $pendingPath) -ceq $replacementHash -and
    $script:launches -eq $beforeLaunches) 'withdrawal-retry-preserves-new-pending-request'
  Write-DispatcherResult -Policy $withdrawal.base
  $script:fakeState = 'gone'
  $null = Invoke-MIRGunmetalDispatcherConsume -Policy $withdrawal.base
  $null = Invoke-MIRGunmetalDispatcherConsume -Policy $withdrawal.base
  Assert-Dispatcher ($script:launches -eq ($beforeLaunches+1) -and
    (Get-MIRGunmetalDispatcherStateRecord -Policy $withdrawal.base -Name running).request_id -ceq $replacement.approval.request_id) 'only-new-request-launches-after-withdrawal'

  # A retained user-systemd oneshot reports ActiveState=active/SubState=exited.
  # That is a terminal property result, not a still-running native session.
  $retained=New-DispatcherControl -Name 'retained-exit';$controls+=@($retained)
  $null=Submit-MIRGunmetalDispatcherApproved -Policy $retained.base;$script:fakeState='gone';$script:nextLaunchState='active';$null=Invoke-MIRGunmetalDispatcherConsume -Policy $retained.base
  Write-DispatcherResult -Policy $retained.base;$script:fakeState='exited';$null=Invoke-MIRGunmetalDispatcherConsume -Policy $retained.base
  $retainedTerminal=Read-DispatcherTerminal -Control $retained -RequestId $retained.base.approval.request_id
  Assert-Dispatcher ($retainedTerminal.status-ceq'succeeded'-and$retainedTerminal.result.result.status-ceq'passed') 'retained-oneshot-exit-is-terminal-with-verbatim-status'
  Test-DispatcherExitJournal

  # An external timing service or a failed manager query leaves the same
  # request queued. A later timer wakeup can launch it after proven absence.
  $waiting=New-DispatcherControl -Name 'waiting-for-unit';$controls+=@($waiting)
  $null=Submit-MIRGunmetalDispatcherApproved -Policy $waiting.base
  $beforeLaunches=$script:launches
  $waitingPath=Join-Path $waiting.spool 'state/pending.json'
  $waitingHash=(Get-FileHash -LiteralPath $waitingPath).Hash
  foreach($mode in @('active','query-error','failed')) {
    $script:fakeState=$mode
    $wait=Invoke-MIRGunmetalDispatcherConsume -Policy $waiting.base
    Assert-Dispatcher ($wait.status -ceq 'waiting-for-native-unit' -and $wait.request_id -ceq $waiting.base.approval.request_id -and $script:launches -eq $beforeLaunches) "unit-$mode-defers-launch"
    Assert-Dispatcher ((Get-FileHash -LiteralPath $waitingPath).Hash -ceq $waitingHash -and
      -not (Test-Path -LiteralPath (Join-Path $waiting.spool 'state/pending.signal')) -and
      -not (Test-Path -LiteralPath (Join-Path $waiting.spool 'state/intent.json')) -and
      -not (Test-Path -LiteralPath (Join-Path $waiting.spool 'state/running.json')) -and
      -not (Test-Path -LiteralPath (Join-Path $waiting.spool ('terminal/'+$waiting.base.approval.request_id+'.json')))) "unit-$mode-preserves-pending-without-rearm"
  }
  $script:fakeState='gone'
  $script:nextLaunchState='active'
  $submitted=Invoke-MIRGunmetalDispatcherConsume -Policy $waiting.base
  $null=Invoke-MIRGunmetalDispatcherConsume -Policy $waiting.base
  $running=Get-MIRGunmetalDispatcherStateRecord -Policy $waiting.base -Name running
  Assert-Dispatcher ($submitted.status -ceq 'submitted' -and $script:launches -eq ($beforeLaunches+1) -and
    $running.packet_sha256 -ceq $waiting.base.approval.packet_sha256 -and -not (Test-Path -LiteralPath $waitingPath)) 'same-pending-launches-once-after-unit-disappears'

  # A controller in another account can remain live between Factorio samples.
  $peer=New-DispatcherControl -Name 'peer-service';$controls+=@($peer)
  $peerGroup=Join-Path $script:fakeUserSliceRoot 'user-9002.slice/user@9002.service/app.slice/mir-native.service'
  [IO.Directory]::CreateDirectory($peerGroup)|Out-Null
  $events=Join-Path $peerGroup 'cgroup.events'
  $pending=Join-Path $peer.spool 'state/pending.json'
  $script:fakeState='gone'
  $null=Submit-MIRGunmetalDispatcherApproved -Policy $peer.base
  $pendingHash=(Get-FileHash -LiteralPath $pending).Hash
  $beforeLaunches=$script:launches
  foreach($observation in @(
    @{events="populated 1`nfrozen 0`n";reason='native-service-active'}
    @{events="frozen 0`n";reason='native-service-state-unavailable'}
  )) {
    [IO.File]::WriteAllText($events,$observation.events)
    $wait=Invoke-MIRGunmetalDispatcherConsume -Policy $peer.base
    Assert-Dispatcher ($wait.status -ceq 'waiting-for-native-slot' -and $wait.reason -ceq $observation.reason -and
      $script:launches -eq $beforeLaunches) "peer-$($observation.reason)-defers-launch"
    Assert-Dispatcher ((Get-FileHash -LiteralPath $pending).Hash -ceq $pendingHash -and
      -not (Test-Path -LiteralPath (Join-Path $peer.spool 'state/intent.json')) -and
      -not (Test-Path -LiteralPath (Join-Path $peer.spool 'state/running.json'))) "peer-$($observation.reason)-preserves-pending"
  }
  [IO.File]::WriteAllText($events,"populated 0`nfrozen 0`n")
  $submitted=Invoke-MIRGunmetalDispatcherConsume -Policy $peer.base
  $null=Invoke-MIRGunmetalDispatcherConsume -Policy $peer.base
  Assert-Dispatcher ($submitted.status -ceq 'submitted' -and $script:launches -eq ($beforeLaunches+1)) 'peer-pending-launches-once-after-service-drains'

  # An external owner may hold a direct-library lease between game processes.
  # The installed policy watches both editions even for a job approved without
  # that list when its immutable snapshot was created.
  $shared = New-DispatcherControl -Name 'shared-activity'
  $controls += @($shared)
  $otherEdition = Join-Path $shared.root '2.0'
  $jobEdition = Join-Path $shared.root '2.1'
  $null = [IO.Directory]::CreateDirectory($otherEdition)
  $null = [IO.Directory]::CreateDirectory($jobEdition)
  $baseRecord = Get-Content -LiteralPath $shared.base.path -Raw | ConvertFrom-Json -AsHashtable
  $baseRecord['shared_library_roots'] = @($otherEdition, $jobEdition)
  $baseRecord | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath $shared.base.path -NoNewline
  $shared.base = Get-MIRGunmetalDispatcherPolicy -Path $shared.base.path
  $job = New-DispatcherPolicy -Control $shared -RequestId 'native-control-shared-job' -PacketText 'shared'
  $null = Submit-MIRGunmetalDispatcherSuccessor -BasePolicy $shared.base -SuccessorPolicyPath $job.path
  $pendingPath = Join-Path $shared.spool 'state/pending.json'
  $pendingHash = (Get-FileHash -LiteralPath $pendingPath).Hash
  $beforeLaunches = $script:launches
  $script:fakeState = 'gone'
  $lease = [IO.File]::Open((Join-Path $otherEdition '.mir-library.lock'), 'CreateNew', 'ReadWrite', 'None')
  try {
    foreach ($reason in @('factorio-active', 'shared-library-lease')) {
      $script:fakeFactorioActive = $reason -ceq 'factorio-active'
      $waitingForSlot = Invoke-MIRGunmetalDispatcherConsume -Policy $shared.base
      Assert-Dispatcher ($waitingForSlot.status -ceq 'waiting-for-native-slot' -and
        $waitingForSlot.reason -ceq $reason -and $waitingForSlot.request_id -ceq $job.approval.request_id -and
        $script:launches -eq $beforeLaunches) "$reason-defers-launch"
      $journal = ConvertTo-MIRGunmetalDispatcherJournalLine -Outcome $waitingForSlot | ConvertFrom-Json
      Assert-Dispatcher ($journal.status -ceq 'waiting-for-native-slot' -and $journal.side_effects -ceq 'pending-retained' -and
        $journal.request_id -ceq $job.approval.request_id -and $journal.reason -ceq $reason) "$reason-journal-record"
      Assert-Dispatcher ((Get-FileHash -LiteralPath $pendingPath).Hash -ceq $pendingHash -and
        -not (Test-Path -LiteralPath (Join-Path $shared.spool 'state/pending.signal')) -and
        -not (Test-Path -LiteralPath (Join-Path $shared.spool 'state/intent.json')) -and
        -not (Test-Path -LiteralPath (Join-Path $shared.spool 'state/running.json')) -and
        -not (Test-Path -LiteralPath (Join-Path $shared.spool ('terminal/' + $job.approval.request_id + '.json')))) "$reason-preserves-original-pending"
    }
  } finally {
    $lease.Dispose()
    $script:fakeFactorioActive = $false
  }
  $submitted = Invoke-MIRGunmetalDispatcherConsume -Policy $shared.base
  $null = Invoke-MIRGunmetalDispatcherConsume -Policy $shared.base
  $running = Get-MIRGunmetalDispatcherStateRecord -Policy $shared.base -Name running
  Assert-Dispatcher ($submitted.status -ceq 'submitted' -and $script:launches -eq ($beforeLaunches + 1) -and
    $running.packet_sha256 -ceq $job.approval.packet_sha256 -and -not (Test-Path -LiteralPath $pendingPath) -and
    -not (Test-Path -LiteralPath (Join-Path $jobEdition '.mir-library.lock'))) 'same-pending-launches-once-after-shared-lease-releases'

  # A durable intent is written before a launcher. Restart adopts only a live
  # unit and exact immutable snapshot; an absent unit becomes interrupted,
  # never a second launch.
  $adopt=New-DispatcherControl -Name 'adopt';$controls+=@($adopt)
  $null=Submit-MIRGunmetalDispatcherApproved -Policy $adopt.base;$snapshot=Get-MIRGunmetalDispatcherPending -Policy $adopt.base
  Write-MIRGunmetalDispatcherJson -Path (Join-Path $adopt.spool 'state/intent.json') -Value ([ordered]@{kind='MIRGunmetalNativeDispatcherLaunchIntentV1';request_id=$adopt.base.approval.request_id;request_snapshot_sha256=$snapshot.snapshot.request.policy_sha256;packet_sha256=$adopt.base.approval.packet_sha256;launcher_sha256=$adopt.base.approval.launcher_sha256;result_path=$adopt.base.approval.result_path;dispatch_id='aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa';written_utc='2026-11-21T00:00:00Z'})
  $beforeLaunches=$script:launches;$script:fakeState='active';$null=Invoke-MIRGunmetalDispatcherConsume -Policy $adopt.base
  $adopted=Get-MIRGunmetalDispatcherStateRecord -Policy $adopt.base -Name running
  Assert-Dispatcher ($adopted.launch.acknowledgement-ceq'adopted-after-durable-intent'-and$script:launches-eq$beforeLaunches) 'durable-intent-adopts-live-unit'
  $starting=New-DispatcherControl -Name 'intent-observation';$controls+=@($starting)
  $null=Submit-MIRGunmetalDispatcherApproved -Policy $starting.base
  $beforeLaunches=$script:launches;$script:fakeState='gone';$script:nextLaunchState='query-error'
  $startObservation=Invoke-MIRGunmetalDispatcherConsume -Policy $starting.base
  $intentPath=Join-Path $starting.spool 'state/intent.json'
  $startTerminalPath=Join-Path $starting.spool ('terminal/'+$starting.base.approval.request_id+'.json')
  Assert-Dispatcher ($startObservation.status-ceq'waiting-for-native-unit-observation' -and
    $script:launches-eq($beforeLaunches+1) -and (Test-Path -LiteralPath $intentPath) -and
    -not (Test-Path -LiteralPath $startTerminalPath)) 'acknowledgement-query-error-preserves-durable-intent'
  $intentHash=(Get-FileHash -LiteralPath $intentPath).Hash
  $intentRetry = Submit-MIRGunmetalDispatcherApproved -Policy $starting.base
  Assert-Dispatcher ($intentRetry.status -ceq 'already-starting' -and $intentRetry.receipt_path -ceq $intentPath -and
    -not $intentRetry.PSObject.Properties['invocation_id'] -and $script:launches -eq ($beforeLaunches+1) -and
    (Get-FileHash -LiteralPath $intentPath).Hash -ceq $intentHash) 'intent-submit-retry-preserves-unacknowledged-launch'
  foreach($mode in @('query-partial','activating-without-pid')){
    $script:fakeState=$mode
    $recoveryObservation=Invoke-MIRGunmetalDispatcherConsume -Policy $starting.base
    Assert-Dispatcher ($recoveryObservation.status-ceq'waiting-for-native-unit-observation' -and
      $script:launches-eq($beforeLaunches+1) -and (Test-Path -LiteralPath $intentPath) -and
      (Get-FileHash -LiteralPath $intentPath).Hash-ceq$intentHash -and
      -not (Test-Path -LiteralPath $startTerminalPath)) "intent-$mode-preserves-original-intent"
  }
  $script:fakeState='active';$recovered=Invoke-MIRGunmetalDispatcherConsume -Policy $starting.base
  $started=Get-MIRGunmetalDispatcherStateRecord -Policy $starting.base -Name running
  Assert-Dispatcher ($recovered.status-ceq'intent-adopted' -and
    $started.launch.start_ack.invocation_id-ceq$script:fakeInvocation -and
    $script:launches-eq($beforeLaunches+1)) 'observation-recovery-adopts-same-invocation-once'

  $absent=New-DispatcherControl -Name 'intent-absent';$controls+=@($absent)
  $null=Submit-MIRGunmetalDispatcherApproved -Policy $absent.base;$snapshot=Get-MIRGunmetalDispatcherPending -Policy $absent.base
  Write-MIRGunmetalDispatcherJson -Path (Join-Path $absent.spool 'state/intent.json') -Value ([ordered]@{kind='MIRGunmetalNativeDispatcherLaunchIntentV1';request_id=$absent.base.approval.request_id;request_snapshot_sha256=$snapshot.snapshot.request.policy_sha256;packet_sha256=$absent.base.approval.packet_sha256;launcher_sha256=$absent.base.approval.launcher_sha256;result_path=$absent.base.approval.result_path;dispatch_id='bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb';written_utc='2026-11-21T00:00:00Z'})
  $beforeLaunches=$script:launches;$script:fakeState='gone';$null=Invoke-MIRGunmetalDispatcherConsume -Policy $absent.base
  $terminal=Read-DispatcherTerminal -Control $absent -RequestId $absent.base.approval.request_id
  Assert-Dispatcher ($terminal.status-ceq'interrupted'-and$terminal.reason-ceq'intent-recovered-without-native-unit'-and$script:launches-eq$beforeLaunches) 'durable-intent-absence-is-terminal'

  # After an adverse terminal the reviewed successor stays held. A distinct
  # policy plus a recorded disposition can replace it; a colliding request ID
  # cannot amend the immutable held policy.
  $adverse=New-DispatcherControl -Name 'adverse';$controls+=@($adverse)
  $null=Submit-MIRGunmetalDispatcherApproved -Policy $adverse.base;$script:fakeState='gone';$script:nextLaunchState='active';$null=Invoke-MIRGunmetalDispatcherConsume -Policy $adverse.base
  $script:fakeState='gone';$script:fakeJournal=[pscustomobject]@{observed=$false;exit_code=$null};$null=Invoke-MIRGunmetalDispatcherConsume -Policy $adverse.base
  $held=New-DispatcherPolicy -Control $adverse -RequestId 'native-control-adverse-held' -PacketText 'unchanged'
  $null=Submit-MIRGunmetalDispatcherSuccessor -BasePolicy $adverse.base -SuccessorPolicyPath $held.path
  $beforeLaunches=$script:launches;$heldResult=Invoke-MIRGunmetalDispatcherConsume -Policy $adverse.base
  Assert-Dispatcher ($heldResult.status-ceq'held-after-adverse-terminal'-and$script:launches-eq$beforeLaunches-and(Test-Path -LiteralPath (Join-Path $adverse.spool 'state/pending.json'))-and-not(Test-Path -LiteralPath (Join-Path $adverse.spool 'state/pending.signal'))) 'adverse-holds-pending-without-path-loop-signal'
  $replacement=New-DispatcherPolicy -Control $adverse -RequestId 'native-control-adverse-replacement' -PacketText 'changed'
  $heldCollisionPath=Join-Path $adverse.root 'native-control-adverse-held-collision-policy.json'
  $heldCollisionRecord=Get-Content -LiteralPath $held.path -Raw|ConvertFrom-Json
  $heldCollisionRecord.approval.reviewed_by='different-independent-reviewer'
  $heldCollisionRecord|ConvertTo-Json -Depth 12|Set-Content -LiteralPath $heldCollisionPath -NoNewline
  $heldCollision=Get-MIRGunmetalDispatcherPolicy -Path $heldCollisionPath
  Refuses-Dispatcher {Replace-MIRGunmetalDispatcherHeldSuccessor -BasePolicy $adverse.base -SuccessorPolicyPath $heldCollision.path -DispositionReference 'reviewed'} '[mir-gunmetal-dispatcher-held-snapshot-policy-mismatch]'
  $holdRecord=Get-MIRGunmetalDispatcherStateRecord -Policy $adverse.base -Name hold
  $replacementSnapshot=New-MIRGunmetalDispatcherRequestSnapshot -BasePolicy $adverse.base -CandidatePolicy $replacement -PredecessorRequestId $holdRecord.predecessor_request_id -DispositionReference 'https://example.invalid/disposition'
  Set-MIRGunmetalDispatcherPending -Policy $adverse.base -Snapshot $replacementSnapshot -PredecessorRequestId $holdRecord.predecessor_request_id -DispositionReference 'https://example.invalid/disposition'
  $partialPendingPath = Join-Path $adverse.spool 'state/pending.json'
  $partialHoldPath = Join-Path $adverse.spool 'state/hold.json'
  $partialSignalPath = Join-Path $adverse.spool 'state/pending.signal'
  Remove-Item -LiteralPath $partialSignalPath
  $partialPendingHash = Get-MIRGunmetalDispatcherSha256 $partialPendingPath
  $partialHoldHash = Get-MIRGunmetalDispatcherSha256 $partialHoldPath
  Refuses-Dispatcher {Replace-MIRGunmetalDispatcherHeldSuccessor -BasePolicy $adverse.base -SuccessorPolicyPath $replacement.path -DispositionReference 'https://example.invalid/different-disposition'} '[mir-gunmetal-dispatcher-held-disposition-identity]'
  Refuses-Dispatcher {Replace-MIRGunmetalDispatcherHeldSuccessor -BasePolicy $adverse.base -SuccessorPolicyPath $held.path -DispositionReference 'https://example.invalid/disposition'} '[mir-gunmetal-dispatcher-held-disposition-identity]'
  Assert-Dispatcher ((Get-MIRGunmetalDispatcherSha256 $partialPendingPath) -ceq $partialPendingHash -and (Get-MIRGunmetalDispatcherSha256 $partialHoldPath) -ceq $partialHoldHash -and $script:launches -eq $beforeLaunches) 'held-partial-disposition-refuses-different-approval-before-writes'
  $resolution=Replace-MIRGunmetalDispatcherHeldSuccessor -BasePolicy $adverse.base -SuccessorPolicyPath $replacement.path -DispositionReference 'https://example.invalid/disposition'
  Assert-Dispatcher ($resolution.status-ceq'released'-and-not(Test-Path -LiteralPath (Join-Path $adverse.spool 'state/hold.json'))-and(Test-Path -LiteralPath (Join-Path $adverse.spool ('held/'+$holdRecord.predecessor_request_id+'-'+$replacement.approval.request_id+'.json')))) 'held-replacement-crash-recovered-idempotently'
  Assert-Dispatcher ((Get-MIRGunmetalDispatcherSha256 $partialPendingPath) -ceq $partialPendingHash -and -not (Test-Path -LiteralPath $partialSignalPath)) 'held-approval-recovers-with-the-original-pointer-and-recovery-timer'
  $script:fakeState='gone';$script:nextLaunchState='active';$null=Invoke-MIRGunmetalDispatcherConsume -Policy $adverse.base
  Assert-Dispatcher ($script:launches-eq($beforeLaunches+1)) 'disposed-successor-starts-once'
  if ($IsLinux) {
    Write-DispatcherResult -Policy $replacement
    $script:fakeState='gone'
    $script:fakeJournal=[pscustomobject]@{observed=$true;exit_code=0}
    $null=Invoke-MIRGunmetalDispatcherConsume -Policy $adverse.base
    Remove-Item -LiteralPath @($replacement.approval.packet, $replacement.approval.launcher)
    $replayed = & $dispatcher -Mode ReplaceHeldSuccessor -PolicyPath $adverse.base.path -SuccessorPolicyPath $replacement.path -DispositionReference 'https://example.invalid/disposition'
    Assert-Dispatcher ($replayed.status -ceq 'released' -and $replayed.receipt_path -ceq $resolution.receipt_path -and
      $replayed.side_effects -ceq 'none' -and $script:launches -eq ($beforeLaunches + 1)) 'retired-interrupted-replacement-keeps-its-recorded-disposition'
  }

  # A reviewer may also release the exact snapshot already held. The command
  # carries the new disposition reference but cannot mutate packet, launcher,
  # request ID, or policy bytes.
  $release=New-DispatcherControl -Name 'release';$controls+=@($release)
  $null=Submit-MIRGunmetalDispatcherApproved -Policy $release.base;$script:fakeState='gone';$script:nextLaunchState='active';$null=Invoke-MIRGunmetalDispatcherConsume -Policy $release.base
  $script:fakeState='gone';$script:fakeJournal=[pscustomobject]@{observed=$false;exit_code=$null};$null=Invoke-MIRGunmetalDispatcherConsume -Policy $release.base
  $releaseHeld=New-DispatcherPolicy -Control $release -RequestId 'native-control-release-held' -PacketText 'reviewed-successor'
  $null=Submit-MIRGunmetalDispatcherSuccessor -BasePolicy $release.base -SuccessorPolicyPath $releaseHeld.path
  $null=Invoke-MIRGunmetalDispatcherConsume -Policy $release.base
  $holdPath = Join-Path $release.spool 'state/hold.json'
  $originalHold = Read-MIRGunmetalDispatcherJson -Path $holdPath
  $originalHold.held_utc = '2026-11-21T15:36:52.6741800Z'
  Write-MIRGunmetalDispatcherJson -Path $holdPath -Value $originalHold
  $originalHoldSha256 = Get-MIRGunmetalDispatcherSha256 $holdPath
  $released=Replace-MIRGunmetalDispatcherHeldSuccessor -BasePolicy $release.base -SuccessorPolicyPath $releaseHeld.path -DispositionReference 'https://example.invalid/release-disposition'
  Assert-Dispatcher ($released.status-ceq'released'-and-not(Test-Path -LiteralPath $holdPath)) 'held-exact-snapshot-released-with-disposition'
  $archivedHold = Join-Path $release.spool ('held/' + $originalHold.predecessor_request_id + '-' + $releaseHeld.approval.request_id + '.json')
  Assert-Dispatcher ((Get-MIRGunmetalDispatcherSha256 $archivedHold) -ceq $originalHoldSha256) 'held-disposition-preserves-original-record-bytes'
  $releasePendingPath = Join-Path $release.spool 'state/pending.json'
  $releaseSignalPath = Join-Path $release.spool 'state/pending.signal'
  $releasePendingHash = Get-MIRGunmetalDispatcherSha256 $releasePendingPath
  $releaseSignalHash = Get-MIRGunmetalDispatcherSha256 $releaseSignalPath
  $releaseReceiptHash = Get-MIRGunmetalDispatcherSha256 $released.receipt_path
  $releaseLaunches = $script:launches
  $replayed = Replace-MIRGunmetalDispatcherHeldSuccessor -BasePolicy $release.base -SuccessorPolicyPath $releaseHeld.path -DispositionReference 'https://example.invalid/release-disposition'
  Assert-Dispatcher ($replayed.status -ceq $released.status -and $replayed.receipt_path -ceq $released.receipt_path -and $replayed.side_effects -ceq 'none') 'held-disposition-reconnect-returns-existing-receipt'
  Refuses-Dispatcher {Replace-MIRGunmetalDispatcherHeldSuccessor -BasePolicy $release.base -SuccessorPolicyPath $releaseHeld.path -DispositionReference 'https://example.invalid/different-disposition'} '[mir-gunmetal-dispatcher-held-disposition-identity]'
  $originalHold.held_utc = '2026-11-21T16:37:52.6741800Z'
  Write-MIRGunmetalDispatcherJson -Path $holdPath -Value $originalHold
  $differentHoldHash = Get-MIRGunmetalDispatcherSha256 $holdPath
  Refuses-Dispatcher {Replace-MIRGunmetalDispatcherHeldSuccessor -BasePolicy $release.base -SuccessorPolicyPath $releaseHeld.path -DispositionReference 'https://example.invalid/release-disposition'} '[mir-gunmetal-dispatcher-held-archive-conflict]'
  Assert-Dispatcher ((Get-MIRGunmetalDispatcherSha256 $holdPath) -ceq $differentHoldHash) 'held-disposition-replay-does-not-clear-a-changed-hold'
  Remove-Item -LiteralPath $holdPath
  Write-MIRGunmetalDispatcherBytes -Path $holdPath -Bytes ([IO.File]::ReadAllBytes($archivedHold))
  $replayed = Replace-MIRGunmetalDispatcherHeldSuccessor -BasePolicy $release.base -SuccessorPolicyPath $releaseHeld.path -DispositionReference 'https://example.invalid/release-disposition'
  Assert-Dispatcher ($replayed.receipt_path -ceq $released.receipt_path -and -not (Test-Path -LiteralPath $holdPath)) 'held-disposition-resumes-after-receipt-before-hold-removal'
  Assert-Dispatcher ((Get-MIRGunmetalDispatcherSha256 $releasePendingPath) -ceq $releasePendingHash -and (Get-MIRGunmetalDispatcherSha256 $releaseSignalPath) -ceq $releaseSignalHash -and (Get-MIRGunmetalDispatcherSha256 $released.receipt_path) -ceq $releaseReceiptHash -and (Get-MIRGunmetalDispatcherSha256 $archivedHold) -ceq $originalHoldSha256 -and $script:launches -eq $releaseLaunches) 'held-disposition-retries-preserve-records-and-launch-count'
  $beforeLaunches=$script:launches;$script:fakeState='gone';$script:nextLaunchState='active';$null=Invoke-MIRGunmetalDispatcherConsume -Policy $release.base
  Assert-Dispatcher ($script:launches-eq($beforeLaunches+1)) 'released-exact-snapshot-starts-once'
  $separate = New-DispatcherPolicy -Control $release -RequestId 'native-control-release-next' -PacketText 'separate-successor'
  $null = Submit-MIRGunmetalDispatcherSuccessor -BasePolicy $release.base -SuccessorPolicyPath $separate.path
  $separatePendingHash = Get-MIRGunmetalDispatcherSha256 $releasePendingPath
  $separateSignalHash = Get-MIRGunmetalDispatcherSha256 $releaseSignalPath
  $replayed = Replace-MIRGunmetalDispatcherHeldSuccessor -BasePolicy $release.base -SuccessorPolicyPath $releaseHeld.path -DispositionReference 'https://example.invalid/release-disposition'
  Assert-Dispatcher ($replayed.receipt_path -ceq $released.receipt_path -and (Get-MIRGunmetalDispatcherSha256 $releasePendingPath) -ceq $separatePendingHash -and (Get-MIRGunmetalDispatcherSha256 $releaseSignalPath) -ceq $separateSignalHash -and $script:launches -eq ($beforeLaunches + 1)) 'held-disposition-replay-after-launch-preserves-separate-successor'
  $script:fakeState='gone';$script:fakeJournal=[pscustomobject]@{observed=$false;exit_code=$null};$null=Invoke-MIRGunmetalDispatcherConsume -Policy $release.base
  $null = Invoke-MIRGunmetalDispatcherConsume -Policy $release.base
  $separateHoldHash = Get-MIRGunmetalDispatcherSha256 $holdPath
  $replayed = Replace-MIRGunmetalDispatcherHeldSuccessor -BasePolicy $release.base -SuccessorPolicyPath $releaseHeld.path -DispositionReference 'https://example.invalid/release-disposition'
  Assert-Dispatcher ($replayed.side_effects -ceq 'none' -and (Get-MIRGunmetalDispatcherSha256 $holdPath) -ceq $separateHoldHash) 'held-disposition-replay-preserves-a-later-hold'
  if ($IsLinux) {
    $releasedTerminalPath = Join-Path $release.spool ('terminal/'+$releaseHeld.approval.request_id+'.json')
    $releasedTerminalHash = Get-MIRGunmetalDispatcherSha256 $releasedTerminalPath
    Remove-Item -LiteralPath @($releaseHeld.approval.packet, $releaseHeld.approval.launcher)
    $replayed = & $dispatcher -Mode ReplaceHeldSuccessor -PolicyPath $release.base.path -SuccessorPolicyPath $releaseHeld.path -DispositionReference 'https://example.invalid/release-disposition'
    Assert-Dispatcher ($replayed.status -ceq 'released' -and $replayed.side_effects -ceq 'none' -and
      $replayed.receipt_path -ceq $released.receipt_path -and (Get-MIRGunmetalDispatcherSha256 $holdPath) -ceq $separateHoldHash -and
      (Get-MIRGunmetalDispatcherSha256 $releasePendingPath) -ceq $separatePendingHash -and
      (Get-MIRGunmetalDispatcherSha256 $releasedTerminalPath) -ceq $releasedTerminalHash -and
      $script:launches -eq ($beforeLaunches + 1)) 'retired-release-returns-disposition-and-preserves-later-hold'
  }
  $freshReplacement = New-DispatcherPolicy -Control $release -RequestId 'native-control-release-replacement' -PacketText 'replacement-successor'
  $replacementDisposition = 'https://example.invalid/replace-disposition'
  $replaced = Replace-MIRGunmetalDispatcherHeldSuccessor -BasePolicy $release.base -SuccessorPolicyPath $freshReplacement.path -DispositionReference $replacementDisposition
  $retriedReplacement = Replace-MIRGunmetalDispatcherHeldSuccessor -BasePolicy $release.base -SuccessorPolicyPath $freshReplacement.path -DispositionReference $replacementDisposition
  Assert-Dispatcher ($replaced.status -ceq 'replaced' -and $retriedReplacement.status -ceq 'replaced' -and $retriedReplacement.receipt_path -ceq $replaced.receipt_path -and $retriedReplacement.side_effects -ceq 'none' -and $script:launches -eq ($beforeLaunches + 1)) 'held-fresh-replacement-reconnect-preserves-disposition'

  if ($IsLinux) {
    $replaceRequest = @{Mode='ReplaceHeldSuccessor';PolicyPath=$release.base.path;SuccessorPolicyPath=$freshReplacement.path}
    $replacementPendingHash = Get-MIRGunmetalDispatcherSha256 $releasePendingPath
    $replacementReceiptHash = Get-MIRGunmetalDispatcherSha256 $replaced.receipt_path
    $packetBytes = [IO.File]::ReadAllBytes($freshReplacement.approval.packet)
    try {
      Remove-Item -LiteralPath $freshReplacement.approval.packet
      Refuses-Dispatcher { & $dispatcher @replaceRequest -DispositionReference $replacementDisposition } '[mir-gunmetal-dispatcher-path-missing]'
      Assert-Dispatcher ((Get-MIRGunmetalDispatcherSha256 $releasePendingPath) -ceq $replacementPendingHash -and
        (Get-MIRGunmetalDispatcherSha256 $replaced.receipt_path) -ceq $replacementReceiptHash -and
        $script:launches -eq ($beforeLaunches + 1)) 'uncompleted-replacement-with-missing-input-does-not-change-state'
    } finally { [IO.File]::WriteAllBytes($freshReplacement.approval.packet, $packetBytes) }

    $script:nextLaunchState='active'
    $null=Invoke-MIRGunmetalDispatcherConsume -Policy $release.base
    Write-DispatcherResult -Policy $freshReplacement
    $script:fakeState='gone'
    $script:fakeJournal=[pscustomobject]@{observed=$true;exit_code=0}
    $null=Invoke-MIRGunmetalDispatcherConsume -Policy $release.base
    $terminalPath = Join-Path $release.spool ('terminal/'+$freshReplacement.approval.request_id+'.json')
    $terminalFile = Read-MIRGunmetalDispatcherJson -Path $terminalPath -IncludeBytes
    Assert-Dispatcher ($terminalFile.value.status -ceq 'succeeded' -and $script:launches -eq ($beforeLaunches + 2)) 'replacement-reaches-terminal-once'
    Remove-Item -LiteralPath @($release.base.approval.packet, $release.base.approval.launcher, $freshReplacement.approval.packet, $freshReplacement.approval.launcher)
    $replayed = & $dispatcher @replaceRequest -DispositionReference $replacementDisposition
    Refuses-Dispatcher { & $dispatcher @replaceRequest -DispositionReference 'https://example.invalid/different-disposition' } '[mir-gunmetal-dispatcher-held-disposition-identity]'
    try {
      $terminalFile.value.packet_sha256 = '0'*64
      Write-MIRGunmetalDispatcherJson -Path $terminalPath -Value $terminalFile.value
      Refuses-Dispatcher { & $dispatcher @replaceRequest -DispositionReference $replacementDisposition } '[mir-gunmetal-dispatcher-submit-retry-identity]'
    } finally { [IO.File]::WriteAllBytes($terminalPath, $terminalFile.bytes) }
    $requestPath = Join-Path (Get-MIRGunmetalDispatcherRequestDirectory -Policy $release.base -RequestId $freshReplacement.approval.request_id) 'request.json'
    $requestFile = Read-MIRGunmetalDispatcherJson -Path $requestPath -IncludeBytes
    try {
      $requestFile.value.predecessor_request_id = ''
      $requestFile.value.disposition_reference = ''
      Write-MIRGunmetalDispatcherJson -Path $requestPath -Value $requestFile.value
      Refuses-Dispatcher { & $dispatcher @replaceRequest -DispositionReference $replacementDisposition } '[mir-gunmetal-dispatcher-submit-retry-identity]'
    } finally { [IO.File]::WriteAllBytes($requestPath, $requestFile.bytes) }
    Assert-Dispatcher ($replayed.status -ceq 'replaced' -and $replayed.side_effects -ceq 'none' -and
      $replayed.receipt_path -ceq $replaced.receipt_path -and
      (Get-MIRGunmetalDispatcherSha256 $replaced.receipt_path) -ceq $replacementReceiptHash -and
      -not (Test-Path -LiteralPath $releasePendingPath) -and $script:launches -eq ($beforeLaunches + 2)) 'retired-replacement-returns-disposition-without-requeueing'
  }

  # A terminal may have reached durable custody before cleanup of running,
  # pending, or last-terminal pointers. Both the running and fresh-start paths
  # finalize that exact terminal without invoking the launcher again.
  $terminalRecovery=New-DispatcherControl -Name 'terminal-recovery';$controls+=@($terminalRecovery)
  $null=Submit-MIRGunmetalDispatcherApproved -Policy $terminalRecovery.base;$script:fakeState='gone';$script:nextLaunchState='active';$null=Invoke-MIRGunmetalDispatcherConsume -Policy $terminalRecovery.base
  $savedRunning=Get-MIRGunmetalDispatcherStateRecord -Policy $terminalRecovery.base -Name running
  $savedSnapshot=Get-MIRGunmetalDispatcherRequestSnapshot -BasePolicy $terminalRecovery.base -RequestId $terminalRecovery.base.approval.request_id
  $savedSubmission=[pscustomobject]@{request_id=$savedSnapshot.request.request_id;policy_sha256=$savedSnapshot.request.policy_sha256}
  Write-DispatcherResult -Policy $terminalRecovery.base
  $terminalResult=[ordered]@{result=(Get-MIRGunmetalDispatcherResult -Approval $terminalRecovery.base.approval);journal=[ordered]@{observed=$true;exit_code=0;source='control'}}
  New-MIRGunmetalDispatcherTerminal -Policy $terminalRecovery.base -Running $savedRunning -Status succeeded -Reason 'control-terminal' -Result $terminalResult
  Write-MIRGunmetalDispatcherJson -Path (Join-Path $terminalRecovery.spool 'state/running.json') -Value $savedRunning
  Set-MIRGunmetalDispatcherPending -Policy $terminalRecovery.base -Snapshot $savedSubmission
  Remove-Item -LiteralPath (Join-Path $terminalRecovery.spool 'state/last-terminal.json') -Force
  $beforeLaunches=$script:launches;$finalizedRunning=Invoke-MIRGunmetalDispatcherConsume -Policy $terminalRecovery.base
  Assert-Dispatcher ($finalizedRunning.status-ceq'running-terminal-finalized'-and$script:launches-eq$beforeLaunches-and-not(Test-Path -LiteralPath (Join-Path $terminalRecovery.spool 'state/running.json'))-and-not(Test-Path -LiteralPath (Join-Path $terminalRecovery.spool 'state/pending.json'))) 'terminal-crash-finalizes-running-and-pending'
  Set-MIRGunmetalDispatcherPending -Policy $terminalRecovery.base -Snapshot $savedSubmission
  Remove-Item -LiteralPath (Join-Path $terminalRecovery.spool 'state/last-terminal.json') -Force
  $beforeLaunches=$script:launches;$finalizedStart=Invoke-MIRGunmetalDispatcherConsume -Policy $terminalRecovery.base
  Assert-Dispatcher ($finalizedStart.status-ceq'submitted'-and$script:launches-eq$beforeLaunches-and-not(Test-Path -LiteralPath (Join-Path $terminalRecovery.spool 'state/pending.json'))) 'terminal-crash-is-recognized-before-start'

  # The mock launcher only acknowledges the unit. The controller writes its
  # own receipt and reconciliation may publish its original bytes.
  $ownerCases = @(
    @{name='journal';state='gone';exit_code=0;expected='succeeded'},
    @{name='unit';state='exited';exit_code=$null;expected='succeeded'},
    @{name='wrong-packet';state='exited';exit_code=$null;expected='failed'},
    @{name='lowercase-packet';state='exited';exit_code=$null;expected='failed'},
    @{name='wrong-kind';state='exited';exit_code=$null;expected='failed'},
    @{name='wrong-status';state='exited';exit_code=$null;expected='failed'},
    @{name='missing';state='exited';exit_code=$null;expected='failed'},
    @{name='nonzero';state='gone';exit_code=7;expected='failed'},
    @{name='unobserved';state='gone';exit_code=$null;expected='interrupted'},
    @{name='destination-conflict';state='exited';exit_code=$null;expected='failed'},
    @{name='stale';state='gone';exit_code=$null;expected='rejected'}
  )
  $sharedDirectory=if($IsLinux){[Environment]::GetFolderPath([Environment+SpecialFolder]::UserProfile)}else{[IO.Path]::GetTempPath()}
  if ($IsLinux) {
    $ownerCases+=@(
      @{name='private-owner';expected='rejected'},
      @{name='private-destination';expected='rejected'}
    )
  }
  foreach ($case in $ownerCases) {
    $name = $case.name
    $baseDirectory=if($name -ceq 'private-destination'){'/tmp'}else{$sharedDirectory}
    $control = New-DispatcherControl -Name "owner-$name" -BaseDirectory $baseDirectory
    $controls += @($control)
    $policyRecord = Get-Content -LiteralPath $control.base.path -Raw | ConvertFrom-Json -AsHashtable
    $ownerDirectory = Join-Path $control.checkout 'controller-output'
    $null = [IO.Directory]::CreateDirectory($ownerDirectory)
    $ownerPath = Join-Path $ownerDirectory 'result.json'
    if($name -ceq 'private-owner'){
      $ownerPath=Join-Path '/var/tmp' ("mir-dispatcher-$([guid]::NewGuid().ToString('N'))/result.json")
    } elseif($name -ceq 'private-destination'){
      $ownerPath=Join-Path $sharedDirectory ("mir-dispatcher-$([guid]::NewGuid().ToString('N'))/result.json")
    }
    $policyRecord.approval.owner_result_path = $ownerPath
    if ($name -ceq 'journal') {
      Write-MIRGunmetalDispatcherJson -Path $control.base.path -Value $policyRecord
      Refuses-Dispatcher { Get-MIRGunmetalDispatcherPolicy -Path $control.base.path } '[mir-gunmetal-dispatcher-owner-result-schema]'
    }
    $policyRecord.schema = 2
    Write-MIRGunmetalDispatcherJson -Path $control.base.path -Value $policyRecord
    $policy = Get-MIRGunmetalDispatcherPolicy -Path $control.base.path
    $destination = $policy.approval.result_path
    $packetHash = switch -Case ($name) {
      'wrong-packet' { '0' * 64 }
      'lowercase-packet' { $policy.approval.packet_sha256.ToLowerInvariant() }
      default { $policy.approval.packet_sha256 }
    }
    $kind = if ($name -ceq 'wrong-kind') { 'DifferentResultV1' } else { 'MIRDispatcherControlResultV1' }
    $status = if ($name -ceq 'wrong-status') { 'completed-await-independent-review' } else { 'passed' }
    $receipt = @"
{
    "status" : "$status",
    "kind": "$kind",
    "packet_sha256" : "$packetHash"
}

"@ + "`n"
    $null = Submit-MIRGunmetalDispatcherApproved -Policy $policy
    $beforeLaunches = $script:launches
    $script:fakeState = 'gone'
    $script:nextLaunchState = 'active'
    if ($name -ceq 'stale') { [IO.File]::WriteAllText($ownerPath, $receipt) }
    $null = Invoke-MIRGunmetalDispatcherConsume -Policy $policy
    if ($case.expected -ceq 'rejected') {
      Assert-Dispatcher ($script:launches -eq $beforeLaunches) "owner-$name-rejected-before-launch"
    } else {
      Assert-Dispatcher ($script:launches -eq ($beforeLaunches + 1) -and
        -not (Test-Path -LiteralPath $destination)) "owner-$name-launch-without-publication"
      if ($name -cne 'missing') { [IO.File]::WriteAllText($ownerPath, $receipt) }
      if ($name -ceq 'destination-conflict') { [IO.File]::WriteAllText($destination, 'preserve conflicting destination') }
      $script:fakeState = $case.state
      $script:fakeJournal = [pscustomobject]@{observed=($null -ne $case.exit_code);exit_code=$case.exit_code}
      $null = Invoke-MIRGunmetalDispatcherConsume -Policy $policy
    }
    $terminal = Read-DispatcherTerminal -Control $control -RequestId $policy.approval.request_id
    Assert-Dispatcher ($terminal.status -ceq $case.expected) "owner-$name-terminal-status"
    if($name -cin @('private-owner','private-destination')){
      Assert-Dispatcher ($terminal.reason -ceq 'private-tmp-result-path' -and -not (Test-Path -LiteralPath $ownerPath)) "owner-$name-private-receipt-path"
    }
    if ($case.expected -ceq 'succeeded') {
      Assert-Dispatcher ((Get-FileHash -LiteralPath $destination).Hash -ceq
        (Get-FileHash -LiteralPath $ownerPath).Hash) "owner-$name-original-receipt-bytes"
    } elseif ($name -ceq 'destination-conflict') {
      Assert-Dispatcher ([IO.File]::ReadAllText($destination) -ceq 'preserve conflicting destination') 'owner-destination-conflict-preserved'
    } else {
      Assert-Dispatcher (-not (Test-Path -LiteralPath $destination)) "owner-$name-no-publication"
    }
  }

  $plan=& $installer -Mode Compose -PolicyPath $normal.base.path -InstallRoot (Join-Path $normal.root 'install') -UnitDirectory (Join-Path $normal.root 'units')
  Assert-Dispatcher ($plan.files['mir-native-dispatcher.path'].Contains(('PathExists='+$normal.spool+'/state/pending.signal'))) 'edge-triggered-path-consumer-composed'
  $timer = $plan.files['mir-native-dispatcher.timer']
  Assert-Dispatcher ($timer.Contains('OnActiveSec=1min') -and $timer.Contains('OnUnitInactiveSec=1min') -and
    $plan.files['mir-native-dispatcher.service'].Contains('NoNewPrivileges=yes')) 'bounded-timer-and-unit-hardening'
  Assert-Dispatcher ($plan.files['mir-native-dispatcher.service'].Contains('-JournalJson')) 'service-emits-json-journal-records'

  # A failed enable keeps only this transaction's bytes for a byte-identical
  # resume. Existing unrelated unit data is neither replaced nor removed.
  $installRoot=Join-Path $normal.root 'install-transaction'
  $unitRoot=Join-Path $normal.root 'units-transaction'
  [IO.Directory]::CreateDirectory($unitRoot)|Out-Null
  $unrelated=Join-Path $unitRoot 'unrelated.service';[IO.File]::WriteAllText($unrelated,'preserve',[Text.UTF8Encoding]::new($false))
  $installPlan=Get-MIRGunmetalDispatcherInstallPlan -PolicyPath $normal.base.path -InstallRoot $installRoot -UnitDirectory $unitRoot
  $script:installState='enable-fail';$script:installCalls.Clear()
  Refuses-Dispatcher {Invoke-MIRGunmetalDispatcherInstallLifecycle -Plan $installPlan -Action Install -TestOnly} '[mir-gunmetal-dispatcher-install-enable-resume-required]'
  $transaction=Read-MIRGunmetalDispatcherInstallTransaction -Plan $installPlan
  Assert-Dispatcher ($transaction.stage-ceq'enable-pending'-and(Test-Path -LiteralPath $unrelated)) 'enable-failure-preserves-owned-transaction-and-unrelated-unit'
  $script:installState='success';$resumed=Invoke-MIRGunmetalDispatcherInstallLifecycle -Plan $installPlan -Action Resume -TestOnly
  Assert-Dispatcher ($resumed.status-ceq'installed'-and(Read-MIRGunmetalDispatcherInstallTransaction -Plan $installPlan).stage-ceq'installed') 'identical-resume-completes-owned-install'
  $rolledBack=Undo-MIRGunmetalDispatcherInstall -Plan $installPlan
  Assert-Dispatcher ($rolledBack.status-ceq'rolled-back'-and(Test-Path -LiteralPath $unrelated)-and-not(Test-Path -LiteralPath (Join-Path $unitRoot 'mir-native-dispatcher.service'))) 'rollback-removes-only-owned-unit-files'
  $reloadPlan=Get-MIRGunmetalDispatcherInstallPlan -PolicyPath $normal.base.path -InstallRoot (Join-Path $normal.root 'install-reload') -UnitDirectory (Join-Path $normal.root 'units-reload')
  $script:installState='reload-fail'
  Refuses-Dispatcher {Invoke-MIRGunmetalDispatcherInstallLifecycle -Plan $reloadPlan -Action Install -TestOnly} '[mir-gunmetal-dispatcher-install-daemon-reload-resume-required]'
  Assert-Dispatcher ((Read-MIRGunmetalDispatcherInstallTransaction -Plan $reloadPlan).stage-ceq'reload-pending') 'reload-failure-is-resumable-transaction'
  $script:installState='success';$null=Invoke-MIRGunmetalDispatcherInstallLifecycle -Plan $reloadPlan -Action Resume -TestOnly;$null=Undo-MIRGunmetalDispatcherInstall -Plan $reloadPlan
  Assert-Dispatcher (-not(Test-Path -LiteralPath (Join-Path $normal.root 'install-reload'))) 'resumed-reload-transaction-rolls-back-owned-root'
} finally {
  foreach($control in @($controls)){Remove-DispatcherControl -Control $control}
}

[pscustomobject]@{kind='MIRGunmetalNativeDispatcherControlV2';status='passed';checks=$script:checks;native_execution=$false;gameplay_acceptance=$false;operational_scope='disposable spool state-machine control only'}
