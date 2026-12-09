# Narrow fresh-view owner using the existing native process governor, staged
# archive lease, direct activation and retained graphical process actor.
param([Parameter(Mandatory)][string]$PacketPath,[Parameter(Mandatory)][string]$ExpectedPacketSha256,[switch]$Plan)
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
function Require([bool]$ok,[string]$message){if(-not$ok){throw "[mir-library-mode-owner] $message"}}
function Sha([string]$path){(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash}
function Json([string]$path){Get-Content -LiteralPath $path -Raw|ConvertFrom-Json -AsHashtable -DateKind String}
function Pin($row){Require ((Test-Path -LiteralPath $row.path -PathType Leaf)-and(Get-Item -LiteralPath $row.path).Length-eq$row.bytes-and(Sha $row.path)-ceq$row.sha256) "input differs $($row.path)"}
Require ($IsLinux-and(Sha $PacketPath)-ceq$ExpectedPacketSha256) 'exact Linux packet differs'
$p=Json $PacketPath
Require ($p.schema-eq1-and$p.kind-ceq'MIR558LibraryModePacketV1'-and$p.owner_sha256-ceq(Sha $PSCommandPath)) 'packet owner differs'
$repo=(Resolve-Path -LiteralPath $p.runner).Path
Require ((git -C $repo rev-parse HEAD)-ceq$p.source_head-and(git -C $repo rev-parse 'HEAD^{tree}')-ceq$p.source_tree-and-not(git -C $repo status --porcelain)) 'runner differs'
foreach($row in $p.pins){Pin $row}
Require ($p.engine.sha256-ceq'1CD21159CB48B92C7258407ECD9D52CFE900F276A52D4DDA9577DCDB27AFC0CF'-and$p.player_archive_sha256-ceq'15BE14DCF6BF19A123CC5A663E99D3AF1D8F5AAACD3CEB46A05CA92B8879C7E2') 'exact .58 engine/package differs'
Require (-not(Test-Path -LiteralPath $p.context_root)-and-not(Test-Path -LiteralPath $p.data_root)-and-not(Test-Path -LiteralPath $p.result)) 'preserve existing outputs'
if($Plan){[pscustomobject]@{kind='MIR558LibraryModePlanV1';native_execution=$false;packet_sha256=$ExpectedPacketSha256;pins=$p.pins.Count;steps=$p.ordinary_steps;data_root=$p.data_root}|ConvertTo-Json -Depth 6;return}
Require ($env:MIR_NATIVE_USE_HOST_MEMORY-ceq'1') 'governed functional native execution required'
. (Join-Path $repo 'tools/lib/validation/DirectLibraryStartupMeasurement.ps1')
. (Join-Path $repo 'tools/lib/compatibility/NativeArchiveLease.ps1')
function Controls($library){$v=[ordered]@{};foreach($n in 'mod-list.json','mod-settings.dat','mod-settings.json','.mir-active-profile.json','.mir-library-preview-archive.json'){$f=Join-Path $library $n;$v[$n]=if(Test-Path -LiteralPath $f){Sha $f}else{$null}};$v}
$before=Controls $p.library
Require (-not$before['.mir-active-profile.json']-and-not$before['.mir-library-preview-archive.json']) 'active library journal'
$r=[ordered]@{kind='MIR558LibraryModeOwnerResultV1';status='failed';packet_sha256=$ExpectedPacketSha256;restored=$false;native_attempted=$false}
$lease=$null;$activation=$null;$context=$null
try{
  $context=New-MIRNativeProbeResourceContext -RepoRoot $repo -OutputRoot $p.context_root -ExpectedPeakMemoryMiB 7168 -MaxNewOutputMiB 224 -UseExactOutputRoot -LibraryRoot $p.library -LinuxStoragePlanPath $p.storage_plan.path -LinuxStoragePlanSha256 $p.storage_plan.sha256
  Require ($context.root-ceq$p.data_root) 'governed data directory differs'
  $null=[IO.Directory]::CreateDirectory($p.root)
  $sources=@($p.staging_archives|ForEach-Object{@{file_name=(Split-Path -Leaf $_.path);source_path=$_.path;sha256=$_.sha256}})
  $lease=Start-MIRNativeArchiveLease -LibraryDirectory $p.library -OutputRoot $p.archive_root -ArchiveSources $sources -MoveStagedArchives
  $hashes=@{};foreach($archive in $p.archives){Pin $archive;$hashes[(Split-Path -Leaf $archive.path)]=$archive.sha256}
  $engineData=Join-Path (Get-Item -LiteralPath $p.engine.path).Directory.Parent.Parent.FullName 'data'
  $activation=Start-MIRLibraryActivation -LibraryDirectory $p.library -EngineDataDirectory $engineData -ProfilePath $p.profile.path -ArchiveHashes $hashes -SettingsMode Defaults -LibraryLock $lease.library_lock
  $args=@($p.actor.path,'--packet',$PacketPath,'--packet-sha256',$ExpectedPacketSha256)
  $null=Invoke-MIRNativeProbeProcess -Context $context -FilePath $p.python.path -Arguments ($args+@('--mode','compose')) -TimeoutSeconds 60
  $composed=Join-Path $p.root 'actor-compose-result.json';$composition=Json $composed;$compositionHash=Sha $composed
  Require ($composition.status-ceq'composed-zero-native'-and$composition.factorio_processes-eq0-and$composition.display_processes-eq0-and$composition.input_events-eq0) 'zero-native composition differs'
  $r.composition_sha256=$compositionHash
  $r.native_attempted=$true
  $null=Invoke-MIRNativeProbeProcess -Context $context -FilePath $p.python.path -Arguments ($args+@('--mode','execute','--composition-sha256',$compositionHash)) -TimeoutSeconds 900
  $result=Join-Path $p.root 'actor-result.json';$actor=Json $result
  Require ($actor.status-ceq'observed-exact-5058-two-client-mode-cold-host'-and$actor.native_world_preserved-and$actor.restored_views-and$actor.steps-eq$p.ordinary_steps.Count-and$actor.save_requests-eq1-and$actor.input_save_unchanged-and$actor.cleanup.verified) 'native view endpoint differs'
  $r.actor_result=@{path=$result;sha256=(Sha $result)};$r.status='passed'
}catch{$r.error=$_.Exception.Message;$r.status='failed'}finally{
  try{
    if($activation-and-not$activation.closed){$r.library_restoration=Complete-MIRLibraryActivation -Activation $activation}
    if($lease-and-not$lease.closed){$r.archive_restoration=Complete-MIRNativeArchiveLease -Lease $lease}
    $after=Controls $p.library;foreach($name in $before.Keys){Require ($after[$name]-ceq$before[$name]) "original control differs $name"}
    foreach($row in $p.pins){Pin $row}
    $r.restored=$true
  }catch{$r.restoration_error=$_.Exception.Message;$r.status='failed'}
  if($context){$r.resource_runs=@($context.runs.ToArray())}
  $stream=[IO.File]::Open($p.result,'CreateNew','Write','None');try{$b=[Text.UTF8Encoding]::new($false).GetBytes(($r|ConvertTo-Json -Depth 80)+"`n");$stream.Write($b,0,$b.Length);$stream.Flush($true)}finally{$stream.Dispose()}
}
if($r.status-cne'passed'-or-not$r.restored){exit 1}
