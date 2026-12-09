# Ordered, same-edition native fixture legs. The existing archive-lease,
# resource governor and Invoke-NativeFixture remain the execution owners.
[CmdletBinding()]
param([Parameter(Mandatory)][string]$PacketPath,[Parameter(Mandatory)][string]$PacketSha256,[switch]$Plan)
$ErrorActionPreference='Stop';Set-StrictMode -Version Latest
function Require([bool]$condition,[string]$message){if(-not $condition){throw "[mir-native-fixture-chain] $message"}}
function Sha([string]$path){(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash}
function Assert-ChainLayout($packet,[string]$packetRoot,[bool]$execution){
  $result=[string]$packet.result;$job=Split-Path -Parent $result;$data=Join-Path $job 'data'
  $controlRoot=[string]$packet.control_root
  Require ([IO.Path]::IsPathFullyQualified($result) -and [IO.Path]::GetFullPath($result) -ceq $result -and
    (Split-Path -Leaf $result) -ceq 'result.json' -and (Split-Path -Leaf (Split-Path -Parent $job)) -ceq 'native-dispatch-results' -and
    -not (Test-Path -LiteralPath $result) -and -not (Test-Path -LiteralPath $data)) 'aggregate result layout differs'
  Require ([IO.Path]::IsPathFullyQualified($controlRoot) -and [IO.Path]::GetFullPath($controlRoot) -ceq $controlRoot -and
    (Split-Path -Leaf $controlRoot) -ceq (Split-Path -Leaf $job) -and
    (Split-Path -Parent $controlRoot) -ceq (Join-Path $packet.runner 'build/tmp') -and -not (Test-Path -LiteralPath $controlRoot)) 'control root differs'
  Require ((Split-Path -Leaf $packetRoot) -ceq (Split-Path -Leaf $job) -and
    (Split-Path -Parent $packetRoot) -ceq (Join-Path $packet.runner 'build/p')) 'packet job identity differs'
  if($execution -or (Test-Path -LiteralPath $job)){
    Require ((Test-Path -LiteralPath $job -PathType Container) -and
      ((Get-Item -LiteralPath $job).Attributes -band [IO.FileAttributes]::ReparsePoint) -eq 0) 'result job parent differs'
  }
  $seen=@{}
  Require ($packet.phases.Count -ge 1 -and $packet.phases.Count -le 16) 'bounded phase count differs'
  foreach($phase in $packet.phases){
    $name=[string]$phase.name;$previous=[string]$phase.predecessor
    Require ($name -cmatch '^[a-z0-9][a-z0-9-]{0,63}$' -and -not $seen.ContainsKey($name) -and
      $phase.target -cin @('f100','f110','f200','f210') -and
      $phase.control -ceq (Join-Path $controlRoot $name) -and $phase.data -ceq (Join-Path $data $name) -and
      $phase.archive_root -ceq (Join-Path (Join-Path $packetRoot 'archives') $name) -and
      $phase.fixture_source -ceq (Join-Path (Join-Path $packetRoot 'fixtures') $name) -and
      (-not $phase.observer_source -or $phase.observer_source -ceq (Join-Path (Join-Path $packetRoot 'observer') $phase.target))) 'phase layout differs'
    if($previous){Require ($seen.ContainsKey($previous) -and $seen[$previous] -ceq $phase.target) 'predecessor must be an earlier same-edition phase'}
    $seen[$name]=$phase.target
  }
}
function Save-ChainResult([string]$path,$result){
  $content=[Text.UTF8Encoding]::new($false).GetBytes(($result|ConvertTo-Json -Depth 70)+[Environment]::NewLine)
  $file=[IO.File]::Open($path,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
  try{$file.Write($content,0,$content.Length);$file.Flush($true)}finally{$file.Dispose()}
}
function ControlState([string]$library){
  $result=[ordered]@{}
  foreach($name in 'mod-list.json','mod-settings.dat','mod-settings.json','.mir-active-profile.json','.mir-library-preview-archive.json'){
    $file=Join-Path $library $name
    $result[$name]=if(Test-Path -LiteralPath $file){Sha $file}else{$null}
  }
  $result
}
function Assert-GitProjection($runner,$commit,[string]$directory,$members){
  $files=@(Get-ChildItem -LiteralPath $directory -Recurse -File -Force)
  Require ($members -is [Collections.IDictionary] -and $files.Count -eq $members.Count -and $files.Count -gt 0) 'fixture projection membership differs'
  foreach($file in $files){
    $relative=[IO.Path]::GetRelativePath($directory,$file.FullName).Replace('\','/')
    $source=[string]$members[$relative]
    Require (($file.Attributes -band [IO.FileAttributes]::ReparsePoint) -eq 0 -and $source -cmatch '^tests/fixtures/[A-Za-z0-9._/-]+$' -and -not $source.Contains('..')) 'projection source path differs'
    $expected=& git -C $runner rev-parse --verify ($commit+':'+$source)
    Require ($LASTEXITCODE -eq 0 -and $expected -cmatch '^[0-9a-f]{40}$') 'committed fixture blob absent'
    $actual=& git -C $runner hash-object --no-filters -- $file.FullName
    Require ($LASTEXITCODE -eq 0 -and $actual -ceq $expected) 'fixture projection differs from committed blob'
  }
}
function Get-ChainPlayerProvenance($packet,$phase){
  Require ($packet.pins.ContainsKey($phase.inventory)) 'release inventory pin absent'
  $inventory=Get-Content -LiteralPath $phase.inventory -Raw|ConvertFrom-Json -AsHashtable
  Require ($inventory.kind -ceq 'MIR5ReleaseAssetInventoryV1' -and $inventory.source.commit -cmatch '^[0-9a-f]{40}$' -and $inventory.source.source_tree -cmatch '^[0-9a-f]{40}$') 'release inventory identity differs'
  $tree=& git -C $packet.runner rev-parse --verify ($inventory.source.commit+':source')
  Require ($LASTEXITCODE -eq 0 -and $tree -ceq $inventory.source.source_tree) 'release inventory source tree differs'
  $asset=@($inventory.assets|Where-Object {$_.name -ceq (Split-Path -Leaf $phase.candidate) -and $_.target -ceq $phase.target})
  Require ($asset.Count -eq 1 -and $asset[0].archive_sha256 -cmatch '^[A-Fa-f0-9]{64}$' -and
    $asset[0].archive_sha256.ToUpperInvariant() -ceq $packet.pins[$phase.candidate] -and $asset[0].bytes -eq (Get-Item -LiteralPath $phase.candidate).Length) 'release inventory asset differs'
  [ordered]@{commit=$inventory.source.commit;tree=$tree;archive_sha256=$asset[0].archive_sha256.ToUpperInvariant();inventory_sha256=$packet.pins[$phase.inventory]}
}
Require ((Sha $PacketPath) -ceq $PacketSha256) 'packet identity differs'
$p=Get-Content -LiteralPath $PacketPath -Raw|ConvertFrom-Json -AsHashtable
$packetRoot=Split-Path -Parent ([IO.Path]::GetFullPath($PacketPath))
Require ($p.kind -ceq 'MIRNativeFixtureChainV1' -and $p.schema -eq 1 -and
  (& git -C $p.runner rev-parse HEAD) -ceq $p.runner_commit -and -not (& git -C $p.runner status --porcelain --untracked-files=no)) 'runner or packet identity differs'
Assert-ChainLayout $p $packetRoot (-not $Plan)
foreach($pin in $p.pins.GetEnumerator()){Require ((Sha $pin.Key) -ceq $pin.Value) "pinned input differs $($pin.Key)"}
$fixtureTree=& git -C $p.runner rev-parse --verify ($p.fixture_commit+':source')
Require ($LASTEXITCODE -eq 0 -and $p.fixture_commit -cmatch '^[0-9a-f]{40}$' -and $fixtureTree -ceq $p.candidate_tree) 'fixture commit or candidate tree differs'
$verifiedPlayers=[ordered]@{}
. (Join-Path $p.runner 'tools/lib/compatibility/LibraryActivation.ps1')
foreach($phase in $p.phases){
  foreach($file in @($phase.profile,$phase.storage,$phase.engine,$phase.candidate,$phase.fixture_zip)){
    Require ($p.pins.ContainsKey($file)) 'phase file pin absent'
  }
  Require ((Split-Path -Parent $phase.candidate) -ceq $phase.archive_root -and
    (Split-Path -Parent $phase.fixture_zip) -ceq $phase.archive_root -and $phase.candidate -cne $phase.fixture_zip -and
    $phase.expected_memory_mib -in @(2048,4096) -and $phase.max_output_mib -eq 128) 'phase archive or allocation differs'
  $verifiedPlayers[$phase.name]=Get-ChainPlayerProvenance $p $phase
  Assert-GitProjection $p.runner $p.fixture_commit $phase.fixture_source $phase.fixture_members
  Assert-MIRLibraryFixtureArchive -Archive $phase.fixture_zip -SourceDirectory $phase.fixture_source
  if($phase.observer_source){Assert-GitProjection $p.runner $p.fixture_commit $phase.observer_source $phase.observer_members}
  $profile=Get-Content -LiteralPath $phase.profile -Raw|ConvertFrom-Json -AsHashtable
  Require ($profile.target -ceq $phase.target -and $profile.engine.sha256 -ceq $p.pins[$phase.engine] -and
    $profile.archive_sha256[(Split-Path -Leaf $phase.candidate)] -ceq $p.pins[$phase.candidate] -and
    $profile.archive_sha256[(Split-Path -Leaf $phase.fixture_zip)] -ceq $p.pins[$phase.fixture_zip]) 'selected profile pins differ'
  $storagePlan=Get-Content -LiteralPath $phase.storage -Raw|ConvertFrom-Json -AsHashtable
  $paths=@{control=$phase.control;data=$phase.data;library=$phase.library}
  Require (@($storagePlan.roots).Count -eq 3) 'storage role count differs'
  foreach($row in $storagePlan.roots){
    Require ($paths.ContainsKey($row.role) -and $row.path -ceq $paths[$row.role]) 'storage role path differs'
    $paths.Remove($row.role)
  }
}
Require (@($verifiedPlayers.Values|Where-Object tree -CEQ $p.candidate_tree).Count -gt 0) 'no exact current candidate leg'
if($Plan){
  [pscustomobject]@{kind='MIRNativeFixtureChainPlanV1';packet_sha256=$PacketSha256;phases=@($p.phases|ForEach-Object{@{name=$_.name;target=$_.target;predecessor=$_.predecessor;cold_loads=2}});native_execution=$false}
  return
}
Require ($IsLinux -and $env:MIR_NATIVE_USE_HOST_MEMORY -ceq '1') 'native governor admission absent'
. (Join-Path $p.runner 'tools/lib/validation/NativeProbeResources.ps1')
. (Join-Path $p.runner 'tools/lib/compatibility/NativeArchiveLease.ps1')
. (Join-Path $p.runner 'tools/lib/validation/NativeSaveZipIntegrity.ps1')
$result=[ordered]@{kind='MIRNativeFixtureChainResultV1';status='failed';packet_sha256=$PacketSha256;fixture_commit=$p.fixture_commit;candidate_tree=$p.candidate_tree;completed=[ordered]@{};library_restored=$false;release_qualification=$false}
$controls=[ordered]@{};$lease=$null;$failure=$null
try{
  foreach($library in @($p.phases|ForEach-Object{$_.library}|Sort-Object -Unique)){
    $controls[$library]=ControlState $library
    Require (-not $controls[$library]['.mir-active-profile.json'] -and -not $controls[$library]['.mir-library-preview-archive.json']) 'prior archive or activation journal exists'
  }
  foreach($phase in $p.phases){
    $prior=if($phase.predecessor){$result.completed[$phase.predecessor]}else{$null}
    if($prior){Require ((Sha $prior.save) -ceq $prior.save_sha256) 'protected predecessor bytes differ'}
    $storage=Read-MIRLinuxWriteStorage -Path $phase.storage -Sha256 $p.pins[$phase.storage] -ControlRoot $phase.control -LibraryRoot $phase.library -MaxNewOutputBytes ($phase.max_output_mib*1MB)
    $observation=Get-MIRLinuxWriteStorageObservation -Storage $storage
    $libraryBudget=@($observation.roots|Where-Object role -CEQ 'library')[0]
    $bytes=(Get-Item -LiteralPath $phase.candidate).Length+(Get-Item -LiteralPath $phase.fixture_zip).Length
    Require ($bytes -lt $libraryBudget.peak_new_bytes-$libraryBudget.used_new_bytes-1MB) 'archive movement exceeds admitted library allocation'
    $archives=@($phase.candidate,$phase.fixture_zip)|ForEach-Object{@{file_name=(Split-Path -Leaf $_);source_path=$_;sha256=$p.pins[$_]}}
    $restored=$null
    $lease=Start-MIRNativeArchiveLease -LibraryDirectory $phase.library -OutputRoot $phase.archive_root -ArchiveSources $archives -MoveStagedArchives
    try{
      $sources=@($phase.fixture_source);if($phase.observer_source){$sources+=@($phase.observer_source)}
      $a=@{RepoRoot=$p.runner;ArchiveLibrary=$phase.library;FactorioBin=$phase.engine;ProfilePath=$phase.profile;FixtureSources=$sources;
        ExpectedMIRArchiveSha256=$p.pins[$phase.candidate];CaseName=$phase.case;OutputRoot=$phase.control;LinuxStoragePlanPath=$phase.storage;LinuxStoragePlanSha256=$p.pins[$phase.storage];
        ExpectedPeakMemoryMiB=$phase.expected_memory_mib;MaxNewOutputMiB=$phase.max_output_mib;TimeoutSeconds=180;Headless=$true;LibraryLock=$lease.library_lock}
      if($phase.observer_source){$a.ActiveModsObserver='mir-fixture-mir5-active-mods-observer'}
      if($prior){$a.InputSavePath=$prior.save;$a.ExpectedInputSaveSha256=$prior.save_sha256}
      & (Join-Path $p.runner 'tools/Invoke-NativeFixture.ps1') @a|Out-Null
      $nativePath=Join-Path $phase.data 'result.json'
      $native=Get-Content -LiteralPath $nativePath -Raw|ConvertFrom-Json -AsHashtable
      Require ($native.status -ceq 'passed-private-native-fixture' -and $native.initial.case -ceq $phase.case -and @($native.reloads).Count -eq 2 -and
        $native.library_control_restoration.status -ceq 'restored-direct-library-controls') 'native fixture result or cold count differs'
      if($prior){Require ($native.input_save_byte_identical -eq $true -and $native.input_save.sha256 -ceq $prior.save_sha256) 'protected predecessor changed'}
      $save=Join-Path $phase.data 'write-data/saves/mir5-native-complete.zip';$saveSha=Sha $save
      Assert-MIRNativeSaveZipIntegrity -Path $save -Name $phase.name
      foreach($cold in $native.reloads){Require ($cold.save_byte_identical -eq $true -and $cold.save_sha256 -ceq $saveSha -and $cold.result.case -ceq $phase.case) 'cold save identity differs'}
      $stage=[ordered]@{target=$phase.target;player_provenance=$verifiedPlayers[$phase.name];predecessor=$phase.predecessor;predecessor_sha256=if($prior){$prior.save_sha256}else{$null};native_result=$nativePath;native_result_sha256=Sha $nativePath;save=$save;save_sha256=$saveSha;initial=$native.initial;reloads=@($native.reloads|ForEach-Object{$_.result})}
    }finally{
      if(-not $lease.closed){$restored=Complete-MIRNativeArchiveLease -Lease $lease};$lease=$null
    }
    $stage.lease_restoration=$restored;$result.completed[$phase.name]=$stage
  }
  $result.status='passed'
}catch{$failure=$_.Exception.Message}
finally{
  try{
    if($lease -and -not $lease.closed){$null=Complete-MIRNativeArchiveLease -Lease $lease}
    foreach($library in $controls.Keys){Require ((ConvertTo-Json (ControlState $library) -Compress) -ceq (ConvertTo-Json $controls[$library] -Compress)) 'original direct-library controls differ'}
    foreach($pin in $p.pins.GetEnumerator()){Require ((Sha $pin.Key) -ceq $pin.Value) 'pinned input changed'}
    foreach($stage in $result.completed.Values){Require ((Sha $stage.save) -ceq $stage.save_sha256) 'completed protected save changed'}
    $result.library_restored=$true
  }catch{$failure=if($failure){$failure+' | restoration '+$_.Exception.Message}else{$_.Exception.Message}}
  if($failure){$result.status='failed';$result.failure=$failure}
  Save-ChainResult $p.result $result
}
if($failure){throw $failure}
