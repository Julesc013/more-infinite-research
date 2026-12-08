# A fresh, disposable save has not yet acknowledged Lua console use. Use the
# existing loopback protocol and replay only its exact native confirmation.
param([Parameter(Mandatory)][string]$RconHelper,[Parameter(Mandatory)][int]$Port)
$ErrorActionPreference='Stop'
. $RconHelper
$command='/silent-command rcon.print("MIR558-LIBRARY-MODE-CONSOLE-READY")'
$warning='Using Lua console commands will disable achievements. Please repeat the command to proceed.'
$session=Open-MIRLoopbackRconSession -Port $Port -Password $env:MIR_LIBRARY_TEST_RCON
try {
    $first=Send-MIRLoopbackRconCommand -Session $session -Command $command
    if ($first.response.payload_text.Trim() -ceq $warning) {
        $null=Send-MIRLoopbackRconCommand -Session $session -Command $command
    }
} finally {
    $cleanup=@(Close-MIRLoopbackRconSession -Session $session)
}
Get-MIRLoopbackRconReceipt -Session $session -Port $Port -AuthenticationRequestId $session.authentication_request_id -CleanupFacts $cleanup | ConvertTo-Json -Depth 12
