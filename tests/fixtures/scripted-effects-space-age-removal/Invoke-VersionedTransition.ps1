# One bounded public .58 -> private .59 candidate native witness. Reuse the existing preparation,
# direct-library lease and native fixture owners; this controller owns only
# the six named legs and their protected input/result relationships.
[CmdletBinding()]
param([Parameter(Mandatory)][string]$PacketPath,[Parameter(Mandatory)][string]$PacketSha256,[switch]$ValidateOnly)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
function Require([bool]$v,[string]$m){if(-not $v){throw $m}}
function Sha([string]$path){(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash}
Require ((Sha $PacketPath) -ceq $PacketSha256) 'packet hash differs'
$p=Get-Content -LiteralPath $PacketPath -Raw|ConvertFrom-Json -AsHashtable
Require ($p.kind -ceq 'MIRVersionedFixedCreditTransitionPacketV1') 'packet kind differs'
Require ((& git -C $p.repo rev-parse HEAD) -ceq $p.head -and -not (& git -C $p.repo status --porcelain --untracked-files=no)) 'runner changed'
function Check-Input($inputRow){
  Require ((Get-Item -LiteralPath $inputRow.path).Length -eq $inputRow.bytes -and (Sha $inputRow.path) -ceq $inputRow.sha256) "input changed $($inputRow.path)"
}
foreach($pin in @($p.pins)){Check-Input $pin}
foreach($row in @($p.predecessor,$p.candidate,$p.engine,$p.source_fixture.archive,$p.continuation_fixture.archive,$p.source_profile)){Check-Input $row}
$MIR_MOD='more-infinite-research';$FIXTURE_MOD='mir-fixture-mir5-scripted-effects-space-age-removal';$HELPER_MOD='mir-worker-storage-preparation'
Require ($p.predecessor.version -ceq '5.0.20058' -and $p.predecessor.sha256 -ceq 'CBA44848811453E9D38B21BA41A99DD1CF895E518FF407C1CCA344EDE263903E' -and
  $p.candidate.version -ceq '5.0.20059' -and $p.candidate.bytes -eq 1419346 -and
  $p.candidate.sha256 -ceq '7271136FCA0F57265959DF027078A6E3EFFD6836A77938C65189CA9327DD611B') 'wrong public predecessor or frozen successor'
Require ($p.engine.sha256 -ceq 'C9AC91D318BDBCCE5AFAAC30D48F4B71DC38AF257712A5D4D4C4FEB625737198') 'wrong observed headless engine'
Require ($p.source_fixture.archive.version -ceq '0.1.8' -and $p.continuation_fixture.archive.version -ceq '0.1.9') 'wrong fixture versions'
foreach($row in @($p.predecessor,$p.candidate)){Require ([IO.Path]::GetFileName($row.path) -ceq ($MIR_MOD+'_'+$row.version+'.zip')) 'MIR archive name differs'}
. (Join-Path $p.repo 'tools/lib/compatibility/LibraryActivation.ps1')
foreach($fixture in @($p.source_fixture,$p.continuation_fixture)){
  Require ([IO.Path]::GetFileName($fixture.archive.path) -ceq ($FIXTURE_MOD+'_'+$fixture.archive.version+'.zip')) 'fixture archive name differs'
  foreach($name in @('info.json','control.lua','data-final-fixes.lua')){
    $file=Join-Path $fixture.source $name
    Require (@($p.pins|Where-Object path -CEQ $file).Count -eq 1) "missing exact fixture projection pin: $file"
  }
  $info=Get-Content -LiteralPath (Join-Path $fixture.source 'info.json') -Raw|ConvertFrom-Json
  Require ($info.name -ceq $FIXTURE_MOD -and $info.version -ceq $fixture.archive.version) 'fixture projection identity differs'
  Assert-MIRLibraryFixtureArchive -Archive $fixture.archive.path -SourceDirectory $fixture.source
}
foreach($name in @('control.lua','data-final-fixes.lua')){Require ((Sha (Join-Path $p.source_fixture.source $name)) -ceq (Sha (Join-Path $p.continuation_fixture.source $name))) 'continuation actor or data changed'}
$template=Get-Content -LiteralPath $p.source_profile.path -Raw|ConvertFrom-Json -AsHashtable
$expected=@{base='2.0.77';'elevated-rails'='2.0.77';quality='2.0.77';'space-age'='2.0.77';$MIR_MOD='5.0.20058';$FIXTURE_MOD='0.1.8'}
Require ($template.settings_mode -ceq 'Defaults' -and $template.engine.version -ceq '2.0.77' -and $template.engine.sha256 -ceq $p.engine.sha256 -and @($template.mods).Count -eq $expected.Count) 'source profile identity differs'
foreach($row in $template.mods){Require ($expected.ContainsKey($row.name) -and $row.enabled -eq $true -and $row.version -ceq $expected[$row.name]) 'source selection differs';$expected.Remove($row.name)}
Require ($expected.Count -eq 0 -and $template.archive_sha256.Count -eq 2 -and $template.archive_sha256[[IO.Path]::GetFileName($p.predecessor.path)] -ceq $p.predecessor.sha256 -and $template.archive_sha256[[IO.Path]::GetFileName($p.source_fixture.archive.path)] -ceq $p.source_fixture.archive.sha256) 'source archive declarations differ'
$groups=@{lease=@('source','target','helper-free','paid-source','paid-target');legs=@('source','absence','return','helper-free','paid-source','opposition');preparation=@('positive','paid')}
function Assert-ResultLayout([string]$resultPath,[string[]]$dataPaths,[bool]$execution){
  Require ([IO.Path]::IsPathFullyQualified($resultPath) -and [IO.Path]::GetFullPath($resultPath) -ceq $resultPath -and
    [IO.Path]::GetFileName($resultPath) -ceq 'result.json') 'aggregate result path differs'
  $job=[IO.Path]::GetDirectoryName($resultPath)
  Require ([IO.Path]::GetFileName([IO.Path]::GetDirectoryName($job)) -ceq 'native-dispatch-results') 'aggregate result is outside dispatcher job layout'
  $data=Join-Path $job 'data'
  Require (-not (Test-Path -LiteralPath $resultPath) -and -not (Test-Path -LiteralPath $data)) 'prior aggregate result or data root already exists'
  if($execution -or (Test-Path -LiteralPath $job)){
    Require (Test-Path -LiteralPath $job -PathType Container) 'launcher did not create aggregate result parent'
    $jobItem=Get-Item -LiteralPath $job
    Require (($jobItem.Attributes -band [IO.FileAttributes]::ReparsePoint) -eq 0) 'aggregate result parent is a link'
  }
  Require ($dataPaths.Count -eq 13) 'aggregate result data-root count differs'
  foreach($path in $dataPaths){
    Require ([IO.Path]::IsPathFullyQualified($path) -and [IO.Path]::GetFullPath($path) -ceq $path -and
      [IO.Path]::GetDirectoryName($path) -ceq $data -and -not (Test-Path -LiteralPath $path)) 'role data root is outside new dispatcher job data layout'
  }
}
$roots=[Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
$dataPaths=@()
foreach($group in $groups.Keys){
  Require ($p[$group].Count -eq $groups[$group].Count) 'unexpected job role count'
  foreach($role in $groups[$group]){
    $leg=$p[$group][$role];Require ($null -ne $leg -and $roots.Add($leg.control) -and $roots.Add($leg.data)) 'missing or duplicate job roots'
    $dataPaths+=@([string]$leg.data)
    Check-Input $leg.storage
  }
}
Assert-ResultLayout $p.result $dataPaths (-not $ValidateOnly)
if($ValidateOnly){return [pscustomobject]@{kind=$p.kind;status='validated-selection-only';packet_sha256=$PacketSha256;native_processes=0;release_qualification=$false}}
. (Join-Path $p.repo 'tools/lib/validation/NativeProbeResources.ps1')
. (Join-Path $p.repo 'tools/lib/compatibility/NativeArchiveLease.ps1')
Assert-MIRLibraryIdle
$controls=@('mod-list.json','mod-settings.dat','mod-settings.json','.mir-active-profile.json','.mir-library-preview-archive.json')
function ControlState {
  $out=[ordered]@{}
  foreach($name in $controls){$f=Join-Path $p.library $name;$out[$name]=if(Test-Path -LiteralPath $f){Sha $f}else{$null}}
  $out
}
$before=ControlState
Require ($null -eq $before['.mir-active-profile.json'] -and $null -eq $before['.mir-library-preview-archive.json']) 'previous journal present'
$lease=$null;$leaseRole=$null;$failure=$null;$receipts=[ordered]@{};$completed=[ordered]@{};$prepared=[ordered]@{};$observations=[ordered]@{};$opposition=$null;$after=$null
function Start-CreditLease($leg,$inputs){
  $storage=Read-MIRLinuxWriteStorage -Path $leg.storage.path -Sha256 $leg.storage.sha256 -ControlRoot $leg.control -LibraryRoot $p.library -MaxNewOutputBytes 32MB
  $observation=Get-MIRLinuxWriteStorageObservation -Storage $storage
  $control=@($observation.roots|Where-Object role -CEQ 'control');$lib=@($observation.roots|Where-Object role -CEQ 'library')
  Require ($control.Count -eq 1 -and $lib.Count -eq 1 -and $control[0].mount_id -eq $lib[0].mount_id -and $control[0].device -ceq $lib[0].device) 'archive stage mounts differ'
  $bytes=0;foreach($inputRow in $inputs){$bytes+=[long]$inputRow.bytes}
  foreach($row in @($control[0],$lib[0])){Require ($bytes -le ($row.peak_new_bytes-$row.used_new_bytes-1MB)) 'no remaining archive staging allocation'}
  [IO.Directory]::CreateDirectory($leg.control)|Out-Null
  $sources=@(foreach($inputRow in $inputs){
    $name=[IO.Path]::GetFileName($inputRow.path);$out=Join-Path $leg.control $name
    [IO.File]::Copy($inputRow.path,$out,$false)
    Require ((Get-Item -LiteralPath $out).Length -eq $inputRow.bytes -and (Sha $out) -ceq $inputRow.sha256) 'archive copy differs'
    @{file_name=$name;source_path=$out;sha256=$inputRow.sha256}
  })
  $owned=Start-MIRNativeArchiveLease -LibraryDirectory $p.library -OutputRoot $leg.control -ArchiveSources $sources -MoveStagedArchives
  $observations[$leg.control]=@{before=$observation;after=Get-MIRLinuxWriteStorageObservation -Storage $storage}
  $owned
}
function Close-CreditLease($owned){
  Require (-not (Test-Path -LiteralPath (Join-Path $p.library '.mir-active-profile.json'))) 'activation unrestored: retain lease journal'
  $result=Complete-MIRNativeArchiveLease -Lease $owned
  Require (($before|ConvertTo-Json -Compress) -ceq ((ControlState)|ConvertTo-Json -Compress)) 'lease did not restore original controls'
  Require (-not (Test-Path -LiteralPath (Join-Path $p.library ($HELPER_MOD+'_0.1.2.zip')))) 'unexpected residual helper'
  $result
}
function Write-Profile($role,$archive,$fixture,$helper,[bool]$spaceAge,$root,$settings){
  $profile=Get-Content -LiteralPath $p.source_profile.path -Raw|ConvertFrom-Json -AsHashtable
  foreach($row in $profile.mods){if($row.name -ceq $MIR_MOD){$row.version=$archive.version}elseif($row.name -ceq $FIXTURE_MOD){$row.version=$fixture.archive.version}elseif($row.name -ceq 'space-age'){$row.enabled=$spaceAge}}
  $profile.archive_sha256=[ordered]@{};$profile.archive_sha256[[IO.Path]::GetFileName($archive.path)]=$archive.sha256;$profile.archive_sha256[[IO.Path]::GetFileName($fixture.archive.path)]=$fixture.archive.sha256
  if($helper){$profile.mods+=@(@{name=$HELPER_MOD;version='0.1.2';enabled=$true});$profile.archive_sha256[[IO.Path]::GetFileName($helper.path)]=$helper.sha256}
  if($settings){
    Require ((Sha $settings.path) -ceq $settings.sha256) 'recovered startup settings changed'
    $profile.kind='scripted-effects-space-age-removal-protected';$profile.settings_mode='File';$profile.settings_sha256=$settings.sha256
  }
  $path=Join-Path $root ('profile-'+$role+'.json')
  [IO.File]::WriteAllText($path,($profile|ConvertTo-Json -Depth 12),[Text.UTF8Encoding]::new($false))
  $path
}
function Leg-Args($role,$archive,$fixture,$profile,$owned,$protected,$settings){
  $leg=$p.legs[$role]
  $legArgs=@{RepoRoot=$p.repo;ArchiveLibrary=$p.library;FactorioBin=$p.engine.path;ProfilePath=$profile;FixtureSources=@($fixture.source);
    ExpectedMIRArchiveSha256=$archive.sha256;CaseName='scripted-effects-space-age-removal';OutputRoot=$leg.control;LinuxStoragePlanPath=$leg.storage.path;LinuxStoragePlanSha256=$leg.storage.sha256;
    ExpectedPeakMemoryMiB=2048;MaxNewOutputMiB=128;TimeoutSeconds=180;Headless=$true;LibraryLock=$owned.library_lock}
  if($protected){Require ((Sha $protected.path) -ceq $protected.sha256) "protected input changed $role";$legArgs.InputSavePath=$protected.path;$legArgs.ExpectedInputSaveSha256=$protected.sha256}
  Require (($null -ne $protected) -eq ($null -ne $settings)) "protected startup setting binding differs $role"
  if($settings){Require ((Sha $settings.path) -ceq $settings.sha256) "recovered settings changed $role";$legArgs.SettingsPath=$settings.path;$legArgs.SettingsSha256=$settings.sha256}
  $legArgs
}
function Run-Positive($role,$archive,$fixture,$profile,$owned,$protected,$expectedRole,$settings){
  $leg=$p.legs[$role];$legArgs=Leg-Args $role $archive $fixture $profile $owned $protected $settings
  $r=& (Join-Path $p.repo 'tools/Invoke-NativeFixture.ps1') @legArgs
  $r=@($r|Where-Object {$null -ne $_.PSObject.Properties['kind'] -and $_.kind -ceq 'MIR5NativeFixtureV1'})
  Require ($r.Count -eq 1 -and $r[0].status -ceq 'passed-private-native-fixture' -and @($r[0].reloads).Count -eq 2) "native result absent $role"
  $r=$r[0];Require ($r.initial.role -ceq $expectedRole -and $r.library_control_restoration.status -ceq 'restored-direct-library-controls') "native phase or restoration differs $role"
  if($protected){Require ($r.input_save_byte_identical -and $r.input_save.sha256 -ceq $protected.sha256 -and (Sha $protected.path) -ceq $protected.sha256) 'protected predecessor changed'}
  if($settings){Require ($r.settings.mode -ceq 'File' -and $r.settings.sha256 -ceq $settings.sha256 -and (Sha $settings.path) -ceq $settings.sha256) 'activated startup settings differ'}
  $save=Join-Path $leg.data 'write-data/saves/mir5-native-complete.zip';$saveSha=Sha $save
  foreach($reload in $r.reloads){Require ($reload.save_byte_identical -and $reload.save_sha256 -ceq $saveSha) 'cold reload changed save'}
  [ordered]@{role=$expectedRole;path=$save;sha256=$saveSha;predecessor_sha256=if($protected){$protected.sha256}else{$null};result_sha256=Sha (Join-Path $leg.data 'result.json');profile_sha256=Sha $profile}
}
function Prepare-Protected($role,$protected,$owned){
  $leg=$p.preparation[$role]
  $prepareArgs=@{OriginalSave=$protected.path;FactorioBin=$p.engine.path;ArchiveLibrary=$p.library;OutputRoot=$leg.control;RepoRoot=$p.repo;FixedCreditRemoval=$true;
    LibraryLock=$owned.library_lock;LinuxStoragePlanPath=$leg.storage.path;LinuxStoragePlanSha256=$leg.storage.sha256}
  $result=& (Join-Path $p.repo 'tools/Invoke-MIRLegacyPreparation.ps1') @prepareArgs
  $matched=@($result|Where-Object {$_ -is [string] -and $_.StartsWith('{"kind":"MIRLegacyPreparationResultV1"')})
  Require ($matched.Count -eq 1) 'preparation result absent'
  $r=$matched[0]|ConvertFrom-Json -AsHashtable
  Require ($r.status -ceq 'prepared' -and $r.purpose -ceq 'fixed-credit-empty-removal' -and $r.original_sha256 -ceq $protected.sha256 -and (Sha $protected.path) -ceq $protected.sha256) 'source preparation result differs'
  Require ((Sha $r.prepared_save) -ceq $r.prepared_sha256 -and (Sha $r.archive) -ceq $r.archive_sha256 -and ([IO.Path]::GetFileName($r.archive) -ceq ($HELPER_MOD+'_0.1.2.zip')) -and (Sha $r.startup_settings) -ceq $r.startup_sha256) 'prepared copy, settings or helper differs'
  Require (-not (Test-Path -LiteralPath (Join-Path $p.library ($HELPER_MOD+'_0.1.2.zip')))) 'source preparation helper not retired from library'
  $r
}
function Helper-Input($r){@{path=$r.archive;bytes=(Get-Item -LiteralPath $r.archive).Length;sha256=$r.archive_sha256}}
function Prepared-Input($r){@{path=$r.prepared_save;sha256=$r.prepared_sha256}}
function Settings-Input($r){@{path=$r.startup_settings;sha256=$r.startup_sha256}}
try{
  Require (-not (Test-Path -LiteralPath (Join-Path $p.library ($HELPER_MOD+'_0.1.2.zip')))) 'helper archive already occupied'
  $leaseRole='source';$lease=Start-CreditLease $p.lease.source @($p.predecessor,$p.source_fixture.archive)
  $profile=Write-Profile source $p.predecessor $p.source_fixture $null $true $p.lease.source.control
  $completed.source=Run-Positive source $p.predecessor $p.source_fixture $profile $lease $null 'source-complete'
  $prepared.positive=Prepare-Protected positive $completed.source $lease
  $settings=Settings-Input $prepared.positive
  $receipts[$leaseRole]=Close-CreditLease $lease;$lease=$null
  $helper=Helper-Input $prepared.positive
  $leaseRole='target';$lease=Start-CreditLease $p.lease.target @($p.candidate,$p.source_fixture.archive,$helper)
  $profile=Write-Profile absence $p.candidate $p.source_fixture $helper $false $p.lease.target.control $settings
  $completed.absence=Run-Positive absence $p.candidate $p.source_fixture $profile $lease (Prepared-Input $prepared.positive) 'absent-complete' $settings
  $profile=Write-Profile return $p.candidate $p.source_fixture $helper $true $p.lease.target.control $settings
  $completed.return=Run-Positive return $p.candidate $p.source_fixture $profile $lease $completed.absence 'return-complete' $settings
  $receipts[$leaseRole]=Close-CreditLease $lease;$lease=$null
  $leaseRole='helper-free';$lease=Start-CreditLease $p.lease[$leaseRole] @($p.candidate,$p.continuation_fixture.archive)
  $profile=Write-Profile $leaseRole $p.candidate $p.continuation_fixture $null $true $p.lease[$leaseRole].control $settings
  $completed[$leaseRole]=Run-Positive $leaseRole $p.candidate $p.continuation_fixture $profile $lease $completed.return 'helper-removed-complete' $settings
  $receipts[$leaseRole]=Close-CreditLease $lease;$lease=$null
  $leaseRole='paid-source';$lease=Start-CreditLease $p.lease[$leaseRole] @($p.predecessor,$p.continuation_fixture.archive)
  $profile=Write-Profile $leaseRole $p.predecessor $p.continuation_fixture $null $true $p.lease[$leaseRole].control $settings
  $completed[$leaseRole]=Run-Positive $leaseRole $p.predecessor $p.continuation_fixture $profile $lease $completed.source 'paid-opponent-complete' $settings
  $prepared.paid=Prepare-Protected paid $completed[$leaseRole] $lease
  Require ($prepared.paid.startup_sha256 -ceq $settings.sha256) 'paid predecessor settings changed'
  $settings=Settings-Input $prepared.paid
  $receipts[$leaseRole]=Close-CreditLease $lease;$lease=$null
  $helper=Helper-Input $prepared.paid
  $leaseRole='paid-target';$lease=Start-CreditLease $p.lease[$leaseRole] @($p.candidate,$p.continuation_fixture.archive,$helper)
  $profile=Write-Profile opposition $p.candidate $p.continuation_fixture $helper $false $p.lease[$leaseRole].control $settings
  $legArgs=Leg-Args opposition $p.candidate $p.continuation_fixture $profile $lease (Prepared-Input $prepared.paid) $settings
  $refusal=$null;try{& (Join-Path $p.repo 'tools/Invoke-NativeFixture.ps1') @legArgs|Out-Null}catch{$refusal=$_.Exception.Message}
  Require ($refusal -and $refusal -match '\[mir441-process-exit\] 1') 'paid opposition did not exit at the expected native failure'
  $leg=$p.legs.opposition;$resultPath=Join-Path $leg.data 'result.json';$native=Get-Content -LiteralPath $resultPath -Raw|ConvertFrom-Json -AsHashtable
  $log=Join-Path $leg.data 'write-data/factorio-current.log';$raw=[IO.File]::ReadAllText($log)
  Require ($native.status -ceq 'failed' -and @($native.process_runs).Count -eq 1 -and $raw -match 'MIR-FIXED-CREDIT force=1 recipe=fish-breeding[^\r\n]*reason=required-fixed-credit-absent' -and
    $raw -match 'Error while running event more-infinite-research::on_configuration_changed' -and $raw -notmatch '\[MIR5_NATIVE_FIXTURE\] RESULT' -and $raw -notmatch 'MIR unexpectedly admitted removal') 'not the exact product paid-row refusal'
  $opposition=[ordered]@{verdict='expected-product-refusal';result_sha256=Sha $resultPath;log_sha256=Sha $log;profile_sha256=Sha $profile;prepared_sha256=$prepared.paid.prepared_sha256;failure=$refusal}
}catch{$failure=$_.Exception.Message;Write-Host "Native adverse: $failure"}
finally{
  try{
    if($null -ne $lease -and -not $lease.closed){$receipts[$leaseRole]=Close-CreditLease $lease}
    $after=ControlState;Require (($before|ConvertTo-Json -Compress) -ceq ($after|ConvertTo-Json -Compress)) 'original library controls differ'
    foreach($row in @($p.predecessor,$p.candidate,$p.source_fixture.archive,$p.continuation_fixture.archive)){Check-Input $row}
    foreach($row in $completed.Values){Require ((Sha $row.path) -ceq $row.sha256) 'completed protected save changed'}
    foreach($row in $prepared.Values){Require ((Sha $row.prepared_save) -ceq $row.prepared_sha256 -and (Sha $row.startup_settings) -ceq $row.startup_sha256) 'prepared copy or recovered settings changed'}
    Require (-not (Test-Path -LiteralPath (Join-Path $p.library ($HELPER_MOD+'_0.1.2.zip')))) 'unexpected residual helper'
  }catch{$failure=if($failure){$failure+' | restoration '+$_.Exception.Message}else{$_.Exception.Message}}
  $status=if($failure){'failed'}else{'passed'}
  $result=[ordered]@{kind='MIRVersionedFixedCreditTransitionResultV1';status=$status;packet_sha256=$PacketSha256;failure=$failure;completed=$completed;preparation=$prepared;opposition=$opposition;archive_lease_restorations=$receipts;prior_controls=$before;final_controls=$after;storage_observations=$observations}
  $body=[Text.UTF8Encoding]::new($false).GetBytes(($result|ConvertTo-Json -Depth 35)+"`n")
  $stream=[IO.File]::Open($p.result,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
  try{$stream.Write($body,0,$body.Length);$stream.Flush($true)}finally{$stream.Dispose()}
}
if($failure){throw $failure}
