# A fresh, disposable save has not yet acknowledged Lua console use. Use the
# existing loopback protocol and replay only its exact native confirmation.
param([Parameter(Mandatory)][string]$RconHelper,[Parameter(Mandatory)][int]$Port,[Parameter(Mandatory)][string]$ServerStdout)
$ErrorActionPreference='Stop'
. $RconHelper
$command='/silent-command rcon.print("MIR558-LIBRARY-MODE-CONSOLE-READY")'
$warning='Using Lua console commands will disable achievements. Please repeat the command to proceed.'
$attempt='[WARNING] Player <server> tried using the command "rcon.print("MIR558-LIBRARY-MODE-CONSOLE-READY")".'
$stamp='(?m)^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} '
$session=Open-MIRLoopbackRconSession -Port $Port -Password $env:MIR_LIBRARY_TEST_RCON
$observation=[ordered]@{stdout_path=$ServerStdout;prefix_bytes=0;prefix_sha256=$null;suffix='';suffix_bytes=0;suffix_sha256=$null;replayed=$false}
try {
    $prefixBytes=[IO.File]::ReadAllBytes($ServerStdout)
    if ($prefixBytes.Length -eq 0) { throw 'Owned server stdout is empty' }
    $observation.prefix_bytes=$prefixBytes.Length
    $observation.prefix_sha256=Get-MIRLoopbackRconSha256 $prefixBytes
    $first=Send-MIRLoopbackRconCommand -Session $session -Command $command
    # Factorio 2.1.24's fresh RCON response is empty; the exact confirmation
    # appears on owned stdout, not in factorio-current.log. Require both
    # newly appended native warning lines, not silence or a stale marker.
    if ($first.response.payload_text.Trim() -cin @('', $warning)) {
        $timer=[Diagnostics.Stopwatch]::StartNew()
        do {
            $latest=[IO.File]::ReadAllBytes($ServerStdout)
            if ($latest.Length -lt $prefixBytes.Length -or (Get-MIRLoopbackRconSha256 ([byte[]]$latest[0..($prefixBytes.Length-1)])) -cne $observation.prefix_sha256) { throw 'Owned server stdout prefix changed' }
            $observation.suffix_bytes=$latest.Length-$prefixBytes.Length
            if ($observation.suffix_bytes -gt 32768) { throw 'New console log suffix exceeds bound' }
            [byte[]]$newBytes=[byte[]]::new($observation.suffix_bytes)
            [Array]::Copy($latest,$prefixBytes.Length,$newBytes,0,$newBytes.Length)
            $observation.suffix=[Text.Encoding]::UTF8.GetString($newBytes)
            $observation.suffix_sha256=Get-MIRLoopbackRconSha256 $newBytes
            $attempts=[regex]::Matches($observation.suffix,$stamp+[regex]::Escape($attempt)+'\r?$')
            $warnings=[regex]::Matches($observation.suffix,$stamp+[regex]::Escape('[WARNING] '+$warning)+'\r?$')
            $pairs=[regex]::Matches($observation.suffix,'(?m)^(?<stamp>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) '+[regex]::Escape($attempt)+'\r?\n\k<stamp> '+[regex]::Escape('[WARNING] '+$warning)+'\r?\n')
            if ($attempts.Count -eq 1 -and $warnings.Count -eq 1 -and $pairs.Count -eq 1) {
                $null=Send-MIRLoopbackRconCommand -Session $session -Command $command
                $observation.replayed=$true
                break
            }
            Start-Sleep -Milliseconds 50
        } while ($timer.Elapsed.TotalSeconds -lt 2)
    }
} finally {
    $cleanup=@(Close-MIRLoopbackRconSession -Session $session)
}
$receipt=Get-MIRLoopbackRconReceipt -Session $session -Port $Port -AuthenticationRequestId $session.authentication_request_id -CleanupFacts $cleanup
$receipt | Add-Member -NotePropertyName new_stdout -NotePropertyValue ([pscustomobject]$observation)
$receipt | ConvertTo-Json -Depth 12
