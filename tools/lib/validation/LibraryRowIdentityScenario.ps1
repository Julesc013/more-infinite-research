# Exact #3328 F200 physical-input case. Pins identify the retained seed
# cohort and do not extend the historical multiplayer case registrations.
function Get-MIRLibraryRowIdentityPins {
  [ordered]@{
    engine='D3BCFCA4DBEE407D472013B745CE2445D34AF6F021AACC5753EE0DAC54B56B0B'
    profile='8C17F1391E1D149BF78F68AF3ED9EF1D7B43E9B354E8AFCB3750F37E6C12F056'
    mir='97BFBEC3E45225C77AB46CD3D130DB77BE3BF4A64E574AF0BFDFFFD2AA0FB2D4'
    fixture='5D4FC98E22CC6CBB9497F34B09ADEBD133385B491FA258CB7F115B2BB41B8E93'
    seed='E8FFAF9E86385555D718D86563F7292BA946F69F9B4A3137FA5745795AF71103'
    seed_result='FCD998E2FA1336ECFBAD0D887E3E29C95E7BF0A29E736574CC5CBE28E35C8159'
    seed_harness='8890B1CC920E6C8F667DAA1266820E0FB4A185FF12347FD56E49E6488A17FE7C'
    seed_source='3b11d8333be1cfdf5cfb9905ff801021df16a61f'
    input='A4404BAE6ADCAD88ADFD0C949FA415DFA3D91DF916724ED186834D45F142B366'
    window='16690F31241D232BF8161F40854EB33CCDE176ADA6AF11A11CA0ABE2CF344583'
    actor_name='a-mir-fixture-library-row-identity_0.1.2.zip'
    closure=@('a-mir-fixture-library-row-identity@0.1.2','base@2.0.77','more-infinite-research@5.0.20066')
  }
}

function Assert-MIRLibraryRowIdentitySessionId([int]$Declared,[int]$Actual,[long]$Console) {
  Assert-Session ($Declared -gt 0 -and $Declared -eq $Actual -and $Console -ge 0 -and
    $Console -lt [uint32]::MaxValue -and $Actual -ne $Console) 'Library row identity needs a distinct isolated Windows interactive session'
}

function Assert-MIRLibraryRowIdentityDesktop([int]$Declared) {
  Assert-Session ($IsWindows -and [Environment]::UserInteractive) 'Library row identity needs a Windows interactive desktop'
  if($null -eq ('MIRLibraryRowIdentityDesktop' -as [type])){
    Add-Type -TypeDefinition @'
using System.Runtime.InteropServices;
public static class MIRLibraryRowIdentityDesktop {
  [DllImport("kernel32.dll")] public static extern uint WTSGetActiveConsoleSessionId();
}
'@
  }
  Assert-MIRLibraryRowIdentitySessionId $Declared (Get-Process -Id $PID).SessionId ([MIRLibraryRowIdentityDesktop]::WTSGetActiveConsoleSessionId())
}

function Read-MIRLibraryRowIdentitySeed([string]$Save,[string]$Receipt,[string]$Profile,[string]$Engine,[string]$MirSha) {
  $p=Get-MIRLibraryRowIdentityPins
  foreach($pin in @(@($Save,$p.seed),@($Receipt,$p.seed_result),@($Profile,$p.profile),@($Engine,$p.engine))){
    Assert-Session ($pin[0] -and (Test-Path -LiteralPath $pin[0] -PathType Leaf)) 'Library row identity requires the four exact input files'
    Assert-Session ((Get-FileHash -LiteralPath $pin[0]).Hash -ceq $pin[1]) 'Library row identity reviewed input digest differs'
  }
  Assert-Session ($MirSha.ToUpperInvariant() -ceq $p.mir) 'Library row identity MIR archive digest differs'
  $result=Get-Content -LiteralPath $Receipt -Raw | ConvertFrom-Json -AsHashtable
  Assert-Session ($result.kind -ceq 'MIR5NativeFixtureV1' -and $result.status -ceq 'passed-private-native-runtime-load-only' -and
    $result.case -ceq 'library-row-identity-native' -and $result.source_head -ceq $p.seed_source -and -not $result.source_dirty -and
    $result.harness_sha256 -ceq $p.seed_harness -and $result.seed_sha256 -ceq $p.seed -and
    $result.engine.sha256 -ceq $p.engine -and $result.profile.sha256 -ceq $p.profile -and $result.mir_archive.sha256 -ceq $p.mir -and
    @($result.fixtures).Count -eq 1 -and $result.fixtures[0].sha256 -ceq $p.fixture -and
    (@($result.create.loaded_selection) -join '|') -ceq ($p.closure -join '|') -and
    $result.library_control_restoration.status -ceq 'restored-direct-library-controls') 'Library row identity seed receipt differs'
  $result
}

function Read-MIRLibraryRowIdentityEvents([string]$Text) {
  foreach($match in [regex]::Matches($Text,'\[MIR_LIBRARY_ROW_IDENTITY\] (\{[^\r\n]+\})')){
    $match.Groups[1].Value | ConvertFrom-Json -AsHashtable
  }
}

function Assert-MIRLibraryRowIdentityClick([object[]]$Rows,[string]$Phase,[int]$Player,[int]$AfterTick) {
  $prefix='mirrowidentity-'
  $expected=switch -CaseSensitive ($Phase){
    short {$prefix+'b'} '161' {$prefix+('c'*(161-$prefix.Length))}
    '200' {$prefix+('d'*(200-$prefix.Length))} queue {$prefix+'b'}
    persist {$prefix+('d'*(200-$prefix.Length))} default {throw 'unexpected Library click phase'}
  }
  $rowsForPhase=@($Rows|Where-Object {$_.Contains('phase') -and $_.phase -ceq $Phase})
  Assert-Session ($rowsForPhase.Count -eq 2) "Library click $Phase did not emit exactly one paired observation"
  $inputRow,$selection=$rowsForPhase
  Assert-Session ($inputRow.stage -ceq 'input-before-mir' -and $selection.stage -ceq 'selection' -and
    $inputRow.player -eq $Player -and $selection.player -eq $Player -and $inputRow.index -ge 1 -and
    $inputRow.tick -eq $inputRow.event_tick -and $inputRow.event_tick -gt $AfterTick -and
    $selection.input_tick -eq $inputRow.event_tick -and $selection.tick -gt $selection.input_tick -and
    $inputRow.displayed -ceq $expected -and $selection.selected -ceq $expected -and $selection.length -eq $expected.Length) "Library click $Phase identity or timing differs"
  $before=$prefix+'a|'+$prefix+'b'
  $after=$prefix+'b|'+$prefix+'a'
  if($Phase -ceq 'queue'){
    Assert-Session ($inputRow.index -eq 2 -and ($inputRow.queue_before -join '|') -ceq $before -and
      ($inputRow.queue_after -join '|') -ceq $after) 'Library stale Queue event did not observe the displayed row across the native reorder'
  }
  Assert-Session (($selection.queue -join '|') -ceq $(if($Phase -cin @('queue','persist')){$after}else{''})) "Library click $Phase changed the native queue"
  [ordered]@{input=$inputRow;selection=$selection}
}

function Read-MIRLibraryRowIdentityReview([string]$Path,[string]$Phase,[string]$CaptureSha,[int]$Width,[int]$Height) {
  $item=Get-Item -LiteralPath $Path -Force
  Assert-Session ($item -is [IO.FileInfo] -and -not $item.LinkType -and $item.Length -le 4096) 'Library point review has an invalid file identity'
  $bytes=[IO.File]::ReadAllBytes($item.FullName)
  Assert-Session ($bytes.Length -gt 0 -and $bytes.Length -le 4096) 'Library point review has an invalid size'
  $review=[Text.UTF8Encoding]::new($false,$true).GetString($bytes) | ConvertFrom-Json -AsHashtable
  Assert-Session ($review.Count -eq 5 -and $review.schema -eq 1 -and $review.phase -ceq $Phase -and
    $review.capture_sha256 -ceq $CaptureSha -and (Test-LibraryInteger $review.x) -and (Test-LibraryInteger $review.y) -and
    $review.x -ge 2 -and $review.y -ge 2 -and $review.x -lt ($Width-2) -and $review.y -lt ($Height-2)) 'Library point review is stale, misbound or outside the captured client'
  [ordered]@{x=[int]$review.x;y=[int]$review.y;sha256=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($bytes))}
}

function Write-MIRLibraryRowIdentityJson([string]$Path,$Body) {
  $bytes=[Text.UTF8Encoding]::new($false).GetBytes(($Body | ConvertTo-Json -Depth 12)+"`n")
  $stream=[IO.File]::Open($Path,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::Read)
  try{$stream.Write($bytes,0,$bytes.Length);$stream.Flush($true)}finally{$stream.Dispose()}
}

function Wait-MIRLibraryRowIdentityStage([string]$Stage) {
  Wait-For "Library row identity $Stage" {
    $events=@(Read-MIRLibraryRowIdentityEvents (Read-LogText $identityLog))
    $matches=@($events|Where-Object stage -CEQ $Stage)
    Assert-Session ($matches.Count -le 1) "duplicate Library $Stage marker"
    if($matches.Count){return $matches[0]}
  }
}

function Invoke-MIRLibraryRowIdentityCommand([string]$Command) {
  Assert-Session ($Command -cin @('research','queue','save','reload')) 'unexpected Library fixture console command'
  $receipt=Invoke-MIRLoopbackRconCommands -Port $rconPort -Password $rconPassword -Commands @("/mir-library-identity-test $Command")
  Assert-Session ($receipt.loopback_only -and $receipt.closed -and $receipt.command_attempts -eq 1 -and
    $receipt.commands[0].complete) "Library $Command console receipt differs"
  Write-MIRLibraryRowIdentityJson (Join-Path $workroot "row-identity-$Command-rcon.json") $receipt
}

function Assert-MIRLibraryRowIdentityLoaded([string]$Log) {
  $pins=Get-MIRLibraryRowIdentityPins
  $found=@([regex]::Matches((Read-LogText $Log),'\[MIR_ACTIVE_MODS\] ([^\r\n]+)'))
  Assert-Session ($found.Count -eq 1 -and $found[0].Groups[1].Value.Trim() -ceq ($pins.closure -join '|')) 'Library row identity native loaded selection differs'
}

function Invoke-MIRLibraryRowIdentityClick($Client,[string]$Phase,[int]$Player,[int]$AfterTick) {
  Assert-MIRLibraryRowIdentityDesktop $spec.row_identity_session_id
  Assert-Session ($Client.process.SessionId -eq $spec.row_identity_session_id) 'owned Factorio input session differs'
  $start=$Client.process.StartTime.ToUniversalTime()
  $step=Join-Path $workroot "row-identity-$Phase"
  $null=New-Item -ItemType Directory -Path $step
  $diagnostics=New-MIROwnedMenuObserverDiagnostics
  $capture=Wait-For "owned English $Phase client capture" {
    Assert-MIRLibraryRowIdentityDesktop $spec.row_identity_session_id
    Save-MIROwnedMenuCapture -Process $Client.process -ExpectedStartUtc $start -Path (Join-Path $step 'capture.png') -Diagnostics $diagnostics
  }
  Assert-Session ($capture.window.width -eq 1280 -and $capture.window.height -eq 720) 'Library input requires the admitted 1280 by 720 window'
  $captureSha=Get-SessionHash $capture.path
  $reviewPath=Join-Path $step 'review.json'
  Write-MIRLibraryRowIdentityJson (Join-Path $step 'request.json') @{
    schema=1;phase=$Phase;capture=$capture;capture_sha256=$captureSha;review_path=$reviewPath
  }
  $point=Wait-For "reviewed physical Library point $Phase" {
    if(Test-Path -LiteralPath $reviewPath){
      Read-MIRLibraryRowIdentityReview $reviewPath $Phase $captureSha $capture.window.width $capture.window.height
    }
  }
  $prior=@(Read-MIRLibraryRowIdentityEvents (Read-LogText $identityLog))
  Assert-Session (-not @($prior|Where-Object {$_.Contains('phase') -and $_.phase -ceq $Phase}).Count) 'Library selection occurred before the reviewed input'
  $window=Get-MIROwnedMenuWindow -Process $Client.process -ExpectedStartUtc $start
  Assert-Session ($null -ne $window -and ($window|ConvertTo-Json -Compress) -ceq ($capture.window|ConvertTo-Json -Compress) -and
    (Get-SessionHash $capture.path) -ceq $captureSha) 'captured Library input target changed'
  Assert-MIRLibraryRowIdentityDesktop $spec.row_identity_session_id
  $file=Join-Path $step 'input.json'
  Write-MIRLibraryRowIdentityJson $file @{
    schema=1;kind='MIRLibraryNativeInputV1';role='client-en';action='click';process_id=$Client.process.Id
    process_start_utc=$start.ToString('o');engine_sha256=$engineSha
    client_width=$window.width;client_height=$window.height;x=$point.x;y=$point.y
  }
  $inputSha=Get-SessionHash $file
  $receipt=(& $identityInput -SpecPath $file -SpecSha256 $inputSha -OutputRoot $step) | ConvertFrom-Json -AsHashtable
  Assert-Session ($receipt.status -ceq 'input-sent-native-readback-required' -and $receipt.input_events_sent -eq 2 -and
    $receipt.process_id -eq $Client.process.Id -and $receipt.spec_sha256 -ceq $inputSha) 'physical Library click receipt differs'
  $witness=Wait-For "independent native $Phase click observation" {
    $events=@(Read-MIRLibraryRowIdentityEvents (Read-LogText $identityLog))
    if(@($events|Where-Object {$_.stage -ceq 'selection' -and $_.phase -ceq $Phase}).Count){
      Assert-MIRLibraryRowIdentityClick $events $Phase $Player $AfterTick
    }
  }
  $witness.capture_sha256=$captureSha
  $witness.review_sha256=$point.sha256
  $witness.input_receipt_sha256=Get-SessionHash (Join-Path $step 'input-actor-result.json')
  Write-MIRLibraryRowIdentityJson (Join-Path $step 'observed.json') $witness
  $witness
}

function Get-MIRLibraryRowIdentityProcess($Record) {
  [ordered]@{pid=$Record.process.Id;start_utc=$Record.process.StartTime.ToUniversalTime().ToString('o')}
}

function Invoke-MIRLibraryRowIdentityProtocol {
  $pins=Get-MIRLibraryRowIdentityPins
  $identityInput=Join-Path $repoRoot 'tools/Invoke-LibraryNativeInput.ps1'
  $windowHelper=Join-Path $repoRoot 'tools/lib/validation/responsive-menu/OwnedMenuWindow.ps1'
  Assert-Session ((Get-SessionHash $identityInput) -ceq $pins.input -and
    (Get-SessionHash $windowHelper) -ceq $pins.window) 'Library input or window helper changed'
  . $windowHelper
  Initialize-MIROwnedMenuWindow
  $identityLog=Join-Path $serverWriteData 'factorio-current.log'
  $server=Start-Server 'server-initial' $seed
  $initialServerIdentity=Get-MIRLibraryRowIdentityProcess $server
  Wait-For 'initial row identity loopback server' {(Read-LogText $identityLog).Contains('Starting RCON interface')} | Out-Null
  $connected=@(Start-Clients 'initial')
  Assert-Session ($connected.Count -eq 1) 'expected one real initial Library client'
  $client=$connected[0]
  $initialClientIdentity=Get-MIRLibraryRowIdentityProcess $client
  Assert-MIRLibraryRowIdentityLoaded $identityLog
  Assert-MIRLibraryRowIdentityLoaded $client.native_log_path
  Invoke-MIRLibraryRowIdentityCommand 'research'
  $ready=Wait-MIRLibraryRowIdentityStage 'research-ready'
  Assert-Session ($ready.player -gt 0 -and $ready.selected -ceq 'mirrowidentity-a' -and
    $ready.resolution.width -eq 1280 -and $ready.resolution.height -eq 720) 'Library research preparation observation differs'
  $tick=$ready.tick
  $steps=@(foreach($phase in 'short','161','200','queue','persist'){
    if($phase -ceq 'queue'){
      Invoke-MIRLibraryRowIdentityCommand 'queue'
      $queue=Wait-MIRLibraryRowIdentityStage 'queue-ready'
      Assert-Session ($queue.player -eq $ready.player -and ($queue.queue -join '|') -ceq 'mirrowidentity-a|mirrowidentity-b' -and
        $queue.displayed[1][1] -ceq '2. ' -and $queue.displayed[1][2][1] -ceq 'MIR row identity B') 'Library displayed queue preparation differs'
      $tick=$queue.tick
    }
    $step=Invoke-MIRLibraryRowIdentityClick $client $phase $ready.player $tick
    $tick=$step.selection.tick
    $step
  })
  Invoke-MIRLibraryRowIdentityCommand 'save'
  $saved=Wait-MIRLibraryRowIdentityStage 'saved'
  $save=Join-Path $serverWriteData 'saves/mir-library-identity-cold.zip'
  Wait-For 'completed row identity save' {(Read-LogText $identityLog).Contains('Saving finished') -and (Test-SaveReady $save)} | Out-Null
  $saveSha=Get-SessionHash $save
  Stop-Record $client
  Stop-Record $server
  $initialLog=Join-Path $workroot 'row-identity-initial.factorio.log'
  [IO.File]::Copy($identityLog,$initialLog,$false)
  $restart=Join-Path $serverWriteData 'saves/mir-library-identity-working.zip'
  [IO.File]::Copy($save,$restart,$false)
  Assert-Session ((Get-SessionHash $restart) -ceq $saveSha) 'Library cold working save differs'
  $server=Start-Server 'server-restart' $restart
  Wait-For 'cold row identity loopback server' {(Read-LogText $server.stdout).Contains('Starting RCON interface')} | Out-Null
  $connected=@(Start-Clients 'restart')
  Assert-Session ($connected.Count -eq 1) 'expected one real restarted Library client'
  $client=$connected[0]
  $restartServerIdentity=Get-MIRLibraryRowIdentityProcess $server
  $restartClientIdentity=Get-MIRLibraryRowIdentityProcess $client
  Assert-Session ([string]::CompareOrdinal($restartServerIdentity.start_utc,$initialServerIdentity.start_utc) -gt 0 -and
    [string]::CompareOrdinal($restartClientIdentity.start_utc,$initialClientIdentity.start_utc) -gt 0) 'Library cold readback process identities differ'
  Assert-MIRLibraryRowIdentityLoaded $identityLog
  Assert-MIRLibraryRowIdentityLoaded $client.native_log_path
  Invoke-MIRLibraryRowIdentityCommand 'reload'
  $cold=Wait-MIRLibraryRowIdentityStage 'reloaded'
  Assert-Session ($saved.player -eq $ready.player -and $cold.player -eq $saved.player -and
    $cold.selected -ceq ('mirrowidentity-'+('d'*185)) -and $cold.selected -ceq $saved.selected -and
    ($cold.queue -join '|') -ceq 'mirrowidentity-b|mirrowidentity-a' -and
    ($cold.queue -join '|') -ceq ($saved.queue -join '|') -and
    (Get-SessionHash $save) -ceq $saveSha -and (Get-SessionHash $seed) -ceq $seedHash) 'Library cold selection, queue or protected save differs'
  Stop-Record $client
  Stop-Record $server
  $restartLog=Join-Path $workroot 'row-identity-restart.factorio.log'
  [IO.File]::Copy($identityLog,$restartLog,$false)
  [ordered]@{schema=1;kind='MIRLibraryRowIdentitySessionV1';case='library-row-identity-native';
    status='passed-private-library-row-identity-session';steps=$steps;saved=$saved;reloaded=$cold;seed_sha256=$seedHash;
    save_sha256=$saveSha;initial_server=$initialServerIdentity;initial_client=$initialClientIdentity;
    restart_server=$restartServerIdentity;restart_client=$restartClientIdentity;initial_log_sha256=(Get-SessionHash $initialLog);
    restart_log_sha256=(Get-SessionHash $restartLog)}
}
