[CmdletBinding()]
param(
  [Parameter(Mandatory)][string]$FactorioBin,
  [Parameter(Mandatory)][string]$ArchiveLibrary,
  [Parameter(Mandatory)][string]$CampaignPlanPath,
  [Parameter(Mandatory)][string]$CampaignPlanSha256,
  [string]$RepoRoot=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
)
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'

function Assert-MIRActiveRuntime([bool]$Condition,[string]$Message) {
  if(-not $Condition){throw "[mir-active-runtime] $Message"}
}
function Get-MIRActiveRuntimeFile([string]$Path) {
  $item=Get-Item -LiteralPath $Path -Force
  Assert-MIRActiveRuntime ($item -is [IO.FileInfo] -and -not ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) "not an ordinary file: $Path"
  [ordered]@{path=$item.FullName;sha256=(Get-FileHash -LiteralPath $item.FullName -Algorithm SHA256).Hash.ToUpperInvariant();bytes=[long]$item.Length}
}
function Read-MIRActiveRuntimeTiming([string]$Text) {
  $updates=[regex]::Matches($Text,'(?m)^\s*Performed (\d+) updates in ([0-9]+(?:\.[0-9]+)?) ms\r?$')
  $summary=[regex]::Matches($Text,'(?m)^\s*avg: ([0-9]+(?:\.[0-9]+)?) ms, min: ([0-9]+(?:\.[0-9]+)?) ms, max: ([0-9]+(?:\.[0-9]+)?) ms\r?$')
  Assert-MIRActiveRuntime ($updates.Count-eq1-and$summary.Count-eq1-and$updates[0].Groups[1].Value-ceq'25000'-and$updates[0].Index-lt$summary[0].Index) 'benchmark timing summary differs'
  $parse={param($v) [double]::Parse($v,[Globalization.CultureInfo]::InvariantCulture)}
  $total=&$parse $updates[0].Groups[2].Value
  $average=&$parse $summary[0].Groups[1].Value
  $min=&$parse $summary[0].Groups[2].Value
  $max=&$parse $summary[0].Groups[3].Value
  Assert-MIRActiveRuntime ([double]::IsFinite($total)-and[double]::IsFinite($average)-and[double]::IsFinite($min)-and[double]::IsFinite($max)-and$total-gt0-and$average-gt0-and$min-ge0-and$min-le$average-and$average-le$max-and[math]::Abs($total/25000-$average)-le0.00051) 'benchmark timing values differ'
  [ordered]@{updates=25000;total_milliseconds=$total;average_milliseconds_per_tick=$average;minimum_milliseconds_per_tick=$min;maximum_milliseconds_per_tick=$max}
}
function Read-MIRActiveRuntimeMarker([string]$Text,[string]$Kind,[string]$Stage) {
  function Assert-UniqueMarkerKeys($Element){
    if($Element.ValueKind-eq[Text.Json.JsonValueKind]::Object){
      $keys=[Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
      foreach($property in $Element.EnumerateObject()){
        Assert-MIRActiveRuntime ($keys.Add($property.Name)) 'duplicate physical marker JSON key'
        Assert-UniqueMarkerKeys $property.Value
      }
    }elseif($Element.ValueKind-eq[Text.Json.JsonValueKind]::Array){foreach($item in $Element.EnumerateArray()){Assert-UniqueMarkerKeys $item}}
  }
  $rows=@([regex]::Matches($Text,'\[MIR5_RUNTIME_ACTIVE\] (\{[^\r\n]+\})')|ForEach-Object {
    $raw=$_.Groups[1].Value
    $document=[Text.Json.JsonDocument]::Parse($raw,[Text.Json.JsonDocumentOptions]@{MaxDepth=32})
    try{Assert-UniqueMarkerKeys $document.RootElement}finally{$document.Dispose()}
    $raw|ConvertFrom-Json -AsHashtable -Depth 32
  }|Where-Object {$_.kind-ceq$Kind-and$_.stage-ceq$Stage})
  $status=if($Stage-ceq'complete'){'passed'}else{'pending'}
  Assert-MIRActiveRuntime ($rows.Count-eq1-and$rows[0].status-ceq$status) "missing unique $Kind $Stage marker"
  $rows[0]
}
function Read-MIRActiveRuntimeMarkerPair([string]$Text,[string]$Kind) {
  $tokens=[regex]::Matches($Text,'\[MIR5_RUNTIME_ACTIVE\]')
  $rows=@([regex]::Matches($Text,'\[MIR5_RUNTIME_ACTIVE\] (\{[^\r\n]+\})')|ForEach-Object {$_.Groups[1].Value|ConvertFrom-Json -AsHashtable})
  Assert-MIRActiveRuntime ($tokens.Count-eq2-and$rows.Count-eq2-and$rows[0].kind-ceq$Kind-and$rows[0].stage-ceq'start'-and$rows[1].kind-ceq$Kind-and$rows[1].stage-ceq'complete') 'native active marker pair differs'
  [ordered]@{start=(Read-MIRActiveRuntimeMarker $Text $Kind start);complete=(Read-MIRActiveRuntimeMarker $Text $Kind complete)}
}
function Read-MIRActiveRuntimeMarkerChannels([string]$Log,[string]$Stdout,[string]$Kind) {
  $pair=Read-MIRActiveRuntimeMarkerPair $Log $Kind
  $stdoutChannel='timing-only'
  if($Stdout.Contains('[MIR5_RUNTIME_ACTIVE]')){
    $stdoutPair=Read-MIRActiveRuntimeMarkerPair $Stdout $Kind
    foreach($stage in 'start','complete'){
      Assert-MIRActiveRuntime (($pair[$stage]|ConvertTo-Json -Depth 20 -Compress)-ceq($stdoutPair[$stage]|ConvertTo-Json -Depth 20 -Compress)) 'stdout/log physical markers differ'
    }
    $stdoutChannel='matching-start-complete'
  }
  [ordered]@{start=$pair.start;complete=$pair.complete;channels=[ordered]@{native_log='start-complete';stdout=$stdoutChannel;timing='stdout'}}
}
function Assert-MIRActiveRuntimePhysical($Marker,[string]$Kind,[string]$Stage,[string]$Arm,[int]$Tier) {
  $complete=$Stage-ceq'complete'
  $w=$Marker.witnesses
  Assert-MIRActiveRuntime ($Marker.kind-ceq$Kind-and$Marker.stage-ceq$Stage-and$Marker.status-ceq$(if($complete){'passed'}else{'pending'})-and$w.pending_physical_work-is[bool]-and$w.pending_physical_work-eq(-not$complete)) 'physical marker identity or pending work differs'
  if($Kind-ceq'repair-stress'){
    Assert-MIRActiveRuntime ($w.total_eligible_walls-eq1000-and$w.first_capacity_walls-eq256-and$w.eligible_overflow_walls-eq744-and$w.initial_changed-eq$(if($complete){256}else{0})) 'repair physical witness differs'
    if($complete){Assert-MIRActiveRuntime ($w.reactivation_changed-eq8) 'repair reactivation witness differs'}
  }else{
    Assert-MIRActiveRuntime ($w.real_lab_agriculture_completions-eq2-and$w.native_planting_events.observed-eq$(if($complete){2*$Tier}else{0})) 'agriculture lab or planting witness differs'
    if($Stage-cne'prepared'){
      $expectedArm=if($Arm-ceq'published'){'published-4.7.21002'}else{'candidate-defaults-mir5'}
      Assert-MIRActiveRuntime ($w.tier-eq$Tier-and$w.arm-ceq$expectedArm-and$w.native_towers.player-eq$Tier-and$w.native_towers.foreign_zero_research-eq$Tier-and$w.native_planting_events.expected-eq(2*$Tier)) 'agriculture physical scale/arm witness differs'
    }
  }
}
function Get-MIRActiveRuntimeSchedule([string]$Analyzer) {
  $program='import json,sys;sys.path.insert(0,sys.argv[1]);from analyze_runtime_benchmark import _schedule_template;print(json.dumps(_schedule_template()))'
  $raw=& python3 -I -B -c $program (Split-Path -Parent $Analyzer)
  Assert-MIRActiveRuntime ($LASTEXITCODE-eq0) 'portable schedule import failed'
  $schedule=@(($raw -join "`n")|ConvertFrom-Json -AsHashtable)
  Assert-MIRActiveRuntime ($schedule.Count-eq68) 'portable schedule cardinality differs'
  return $schedule
}
function Get-MIRActiveRuntimeProfileId($Schedule) {
  if($Schedule.scenario-ceq'repair-active'){return 'repair-'+$Schedule.arm}
  return 'agriculture-'+$Schedule.arm+'-'+$Schedule.tier
}
function Assert-MIRActiveRuntimeRunOrder([object[]]$ProfileIds,[object[]]$Schedule,[object[]]$Runs) {
  $ids=@($ProfileIds|ForEach-Object {'seed-'+$_})+@($ProfileIds|ForEach-Object {'pilot-'+$_})+@($Schedule|ForEach-Object {$_.id})
  Assert-MIRActiveRuntime ($ids.Count-eq84-and$Runs.Count-eq84-and(@($Runs|ForEach-Object {$_.id})-join'|')-ceq($ids-join'|')) 'predeclared execution order differs'
}
function Add-MIRActiveRuntimeAdoptedMeasurement($Adopted,$Summary,$Pids) {
  $raw=Get-MIRActiveRuntimeFile $Adopted.item.result.path
  Assert-MIRActiveRuntime ($raw.sha256-ceq$Adopted.item.result.sha256-and$raw.bytes-eq$Adopted.item.result.bytes) 'verified R02 adopted measurement changed'
  Assert-MIRActiveRuntime ($Pids.Add([int]$Adopted.pid)) 'duplicate adopted native process PID'
  $Summary.completed+=@($Adopted.item)
}
function Read-MIRActiveRuntime560Plan($Plan,$Reference,[string]$Repo,[object[]]$Schedule) {
  Assert-MIRActiveRuntime (-not$Plan.Contains('seed_adoption')-and-not$Plan.Contains('measurement_adoption')) 'fresh .60 cohort cannot adopt .59 results'
  Assert-MIRActiveRuntime ($Plan.cohort-ceq'frozen560-linux'-and$Plan.candidate.version-ceq'5.0.21060'-and$Plan.published.version-ceq'4.7.21002') 'fresh .60 cohort identity differs'
  $bindingRef=Get-MIRActiveRuntimeFile $Plan.candidate_binding.path
  Assert-MIRActiveRuntime ($bindingRef.sha256-ceq$Plan.candidate_binding.sha256-and$bindingRef.bytes-eq$Plan.candidate_binding.bytes) 'fresh .60 candidate binding differs'
  $binding=Get-Content -LiteralPath $bindingRef.path -Raw|ConvertFrom-Json -AsHashtable
  Assert-MIRActiveRuntime ($binding.schema-eq1-and$binding.kind-ceq'MIR5ActiveRuntimeCandidateBindingV1'-and$binding.status-ceq'frozen-inputs-not-executed'-and$binding.cohort-ceq'frozen560-linux') 'fresh .60 candidate binding identity differs'
  Assert-MIRActiveRuntime (($binding.candidate|ConvertTo-Json -Compress)-ceq($Plan.candidate|ConvertTo-Json -Compress)-and($binding.published|ConvertTo-Json -Compress)-ceq($Plan.published|ConvertTo-Json -Compress)-and($binding.engine|ConvertTo-Json -Compress)-ceq($Plan.engine|ConvertTo-Json -Compress)) 'fresh .60 bound archive identity differs'
  Assert-MIRActiveRuntime (($binding.profiles|ConvertTo-Json -Depth 12 -Compress)-ceq($Plan.profiles|ConvertTo-Json -Depth 12 -Compress)-and($binding.fixture_projections|ConvertTo-Json -Depth 20 -Compress)-ceq($Plan.fixture_projections|ConvertTo-Json -Depth 20 -Compress)) 'fresh .60 bound projection differs'
  $profileIds=@('repair-published','repair-candidate')+@(foreach($tier in @(1,32,128)){foreach($arm in @('published','candidate-defaults')){"agriculture-$arm-$tier"}})
  Assert-MIRActiveRuntime (@($Plan.profiles).Count-eq8)
  $profiles=[ordered]@{}
  foreach($id in $profileIds){
    $row=@($Plan.profiles|Where-Object id -CEQ $id)
    Assert-MIRActiveRuntime ($row.Count-eq1) "fresh .60 profile identity differs: $id"
    $profile=Get-MIRActiveRuntimeFile $row[0].profile.path
    Assert-MIRActiveRuntime ($profile.sha256-ceq$row[0].profile.sha256-and$profile.bytes-eq$row[0].profile.bytes) "fresh .60 profile hash differs: $id"
    $selection=Get-Content -LiteralPath $profile.path -Raw|ConvertFrom-Json -AsHashtable
    Assert-MIRActiveRuntime ($selection.settings_mode-ceq'Defaults'-and$selection.engine.version-ceq'2.1.23'-and$selection.engine.sha256-ceq$Plan.engine.sha256) "fresh .60 profile selection differs: $id"
    $mir=@($selection.mods|Where-Object {$_.enabled-and$_.name-ceq'more-infinite-research'})
    Assert-MIRActiveRuntime ($mir.Count-eq1-and$mir[0].version-ceq$(if($id.Contains('published')){'4.7.21002'}else{'5.0.21060'})) "fresh .60 selected MIR differs: $id"
    $expected=@($selection.mods|Where-Object {$_.enabled-and$_.name.StartsWith('mir-fixture-',[StringComparison]::Ordinal)}|ForEach-Object {"$($_.name)@$($_.version)"}|Sort-Object)
    $actual=@(foreach($source in $row[0].fixture_sources){$info=Get-Content -LiteralPath (Join-Path (Resolve-Path -LiteralPath $source).Path 'info.json') -Raw|ConvertFrom-Json -AsHashtable;"$($info.name)@$($info.version)"})
    $actual=@($actual|Sort-Object)
    Assert-MIRActiveRuntime (($actual-join'|')-ceq($expected-join'|')) "fresh .60 fixture source selection differs: $id"
    $profiles[$id]=@{definition=$selection;profile=$profile;fixture_sources=@($row[0].fixture_sources)}
  }
  Assert-MIRActiveRuntimeRunOrder -ProfileIds $profileIds -Schedule $Schedule -Runs @($Plan.runs)
  $runInputs=[ordered]@{};$roots=[Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
  foreach($run in $Plan.runs){
    $storageRef=Get-MIRActiveRuntimeFile $run.storage_plan_path
    Assert-MIRActiveRuntime ($storageRef.sha256-ceq$run.storage_plan_sha256-and$storageRef.bytes-le16KB) "fresh .60 storage plan identity differs: $($run.id)"
    $storage=Get-Content -LiteralPath $storageRef.path -Raw|ConvertFrom-Json -AsHashtable
    $data=@($storage.roots|Where-Object role -CEQ 'data');$control=@($storage.roots|Where-Object role -CEQ 'control')
    Assert-MIRActiveRuntime ($data.Count-eq1-and$control.Count-eq1-and$control[0].path-ceq$run.control_root) 'fresh .60 storage roles differ'
    foreach($path in @($run.control_root,$data[0].path)){
      $full=[IO.Path]::GetFullPath($path).TrimEnd([IO.Path]::DirectorySeparatorChar)
      Assert-MIRActiveRuntime ([IO.Path]::IsPathFullyQualified($path)-and$full-ceq$path-and(-not(Test-Path -LiteralPath $path)-or@(Get-ChildItem -LiteralPath $path -Force).Count-eq0)-and$roots.Add($full)) 'fresh .60 output root differs'
    }
    $runInputs[$run.id]=@{id=$run.id;control_root=$run.control_root;data_root=$data[0].path;storage_plan_path=$storageRef.path;storage_plan_sha256=$storageRef.sha256}
  }
  $lease=$Plan.archive_lease
  Assert-MIRActiveRuntime (@($lease.sources).Count-eq6-and@($lease.sources|Where-Object {$_.file_name-ceq([IO.Path]::GetFileName($Plan.candidate.path))}).Count-eq1) 'fresh .60 archive lease differs'
  foreach($source in $lease.sources){$ref=Get-MIRActiveRuntimeFile $source.source_path;Assert-MIRActiveRuntime ($ref.sha256-ceq$source.sha256-and$ref.path-ceq(Join-Path $lease.root $source.file_name)) 'fresh .60 lease source differs'}
  [ordered]@{plan=$Plan;reference=$Reference;profiles=$profiles;run_inputs=$runInputs;profile_ids=$profileIds}
}
function Read-MIRActiveRuntimePlan([string]$Path,[string]$Sha256,[string]$Repo,[object[]]$Schedule) {
  $reference=Get-MIRActiveRuntimeFile $Path
  Assert-MIRActiveRuntime ($reference.sha256-ceq$Sha256.ToUpperInvariant()-and$reference.bytes-le256KB) 'campaign plan identity differs'
  $plan=Get-Content -LiteralPath $reference.path -Raw | ConvertFrom-Json -AsHashtable
  Assert-MIRActiveRuntime ($plan.schema-eq1-and$plan.kind-ceq'MIR5ActiveRuntimeLinuxCampaignV1') 'campaign kind differs'
  if($plan.cohort-ceq'frozen560-linux'){return Read-MIRActiveRuntime560Plan $plan $reference $Repo $Schedule}
  Assert-MIRActiveRuntime ($plan.candidate.commit-ceq'a54cf4ae8c6cf59f20b76ff87110fdff40deeaeb'-and$plan.candidate.source_tree-ceq'361e2ab77f0ee20071f4ac0e9e9c9dfd2b3deee4'-and$plan.candidate.version-ceq'5.0.21059'-and$plan.candidate.sha256-ceq'CA7C588EB21A04B0915C5107FAE3F6A0303A75877AEC29072DE85383FF60C426') 'candidate freeze differs'
  Assert-MIRActiveRuntime ($plan.published.version-ceq'4.7.21002'-and$plan.published.sha256-ceq'A4BB8F47232C689B267EF434F557187A8795C47280FA464169DE917FB579517F'-and$plan.engine.version-ceq'2.1.23'-and$plan.engine.sha256-ceq'D6A900050FA17F44AADAD036A0E044043CFF7EF9B72DE8B690DADED3570681BA') 'published/engine freeze differs'
  $profiles=[ordered]@{}
  $profileIds=@('repair-published','repair-candidate')+@(foreach($tier in @(1,32,128)){foreach($arm in @('published','candidate-defaults')){"agriculture-$arm-$tier"}})
  Assert-MIRActiveRuntime (@($plan.profiles).Count-eq8) 'profile cardinality differs'
  foreach($id in $profileIds){
    $rows=@($plan.profiles|Where-Object id -CEQ $id)
    Assert-MIRActiveRuntime ($rows.Count-eq1) "profile identity differs: $id"
    $row=$rows[0]
    $want=Join-Path $Repo "tests/profiles/runtime-frozen559-$id-f210-2123-linux.json"
    $profile=Get-MIRActiveRuntimeFile $row.profile_path
    Assert-MIRActiveRuntime ($profile.path-ceq$want-and$profile.sha256-ceq$row.profile_sha256) "profile hash/path differs: $id"
    $selection=Get-Content -LiteralPath $profile.path -Raw|ConvertFrom-Json -AsHashtable
    $expectedSources=@($selection.mods|Where-Object {$_.enabled-and$_.name.StartsWith('mir-fixture-',[StringComparison]::Ordinal)})
    Assert-MIRActiveRuntime (@($row.fixture_sources).Count-eq$expectedSources.Count) "fixture sources cardinality differs: $id"
    $actualSources=@(foreach($source in $row.fixture_sources){
      $sourceRoot=(Resolve-Path -LiteralPath $source).Path
      $info=Get-Content -LiteralPath (Join-Path $sourceRoot 'info.json') -Raw|ConvertFrom-Json -AsHashtable
      "$($info.name)@$($info.version)"
    })
    Assert-MIRActiveRuntime ((@($actualSources|Sort-Object)-join'|')-ceq(@($expectedSources|ForEach-Object {"$($_.name)@$($_.version)"}|Sort-Object)-join'|')) "fixture source selection differs: $id"
    $profiles[$id]=@{definition=$selection;profile=$profile;fixture_sources=@($row.fixture_sources)}
  }
  Assert-MIRActiveRuntimeRunOrder -ProfileIds $profileIds -Schedule $Schedule -Runs @($plan.runs)
  $runInputs=[ordered]@{};$roots=[Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
  foreach($run in $plan.runs){
    $storageRef=Get-MIRActiveRuntimeFile $run.storage_plan_path
    Assert-MIRActiveRuntime ($storageRef.sha256-ceq$run.storage_plan_sha256-and$storageRef.bytes-le16KB) "storage plan identity differs: $($run.id)"
    $storage=Get-Content -LiteralPath $storageRef.path -Raw|ConvertFrom-Json -AsHashtable
    $data=@($storage.roots|Where-Object role -CEQ 'data')
    $control=@($storage.roots|Where-Object role -CEQ 'control')
    Assert-MIRActiveRuntime ($data.Count-eq1-and$control.Count-eq1-and$control[0].path-ceq$run.control_root) 'storage roles differ'
    foreach($path in @($run.control_root,$data[0].path)){
      $fullPath=[IO.Path]::GetFullPath($path).TrimEnd([IO.Path]::DirectorySeparatorChar)
      Assert-MIRActiveRuntime ([IO.Path]::IsPathFullyQualified($path)-and$fullPath-ceq$path-and(-not(Test-Path -LiteralPath $path)-or@(Get-ChildItem -LiteralPath $path -Force).Count-eq0)) "run root is noncanonical/nonempty: $path"
      foreach($existing in $roots){
        Assert-MIRActiveRuntime (-not($existing-ceq$fullPath-or$fullPath.StartsWith($existing+[IO.Path]::DirectorySeparatorChar,[StringComparison]::Ordinal)-or$existing.StartsWith($fullPath+[IO.Path]::DirectorySeparatorChar,[StringComparison]::Ordinal))) 'run roots overlap'
      }
      Assert-MIRActiveRuntime ($roots.Add($fullPath)) 'run root duplicates'
    }
    $runInputs[$run.id]=@{id=$run.id;control_root=$run.control_root;data_root=$data[0].path;storage_plan_path=$storageRef.path;storage_plan_sha256=$storageRef.sha256}
  }
  $expectedLease=@('more-infinite-research_5.0.21059.zip','mir-fixture-mir5-repair-stress_0.1.1.zip','mir-fixture-mir5-repair-stress_0.2.5.zip','mir-fixture-mir5-agriculture-scale_0.1.6.zip','mir-fixture-mir5-agriculture-scale-arm-candidate-defaults_0.1.5.zip','mir-fixture-mir5-agriculture-scale-arm-published_0.1.1.zip')
  $lease=$plan.archive_lease
  Assert-MIRActiveRuntime (@($lease.sources).Count-eq6-and(@($lease.sources|ForEach-Object {$_.file_name}|Sort-Object)-join'|')-ceq(@($expectedLease|Sort-Object)-join'|')) 'lease member set differs'
  foreach($source in $lease.sources){
    $ref=Get-MIRActiveRuntimeFile $source.source_path
    Assert-MIRActiveRuntime ($ref.path-ceq(Join-Path $lease.root $source.file_name)-and$ref.sha256-ceq$source.sha256) 'lease member bytes/path differ'
    if($source.file_name-ceq$expectedLease[0]){Assert-MIRActiveRuntime ($source.sha256-ceq$plan.candidate.sha256) 'candidate lease hash differs'}
  }
  [ordered]@{plan=$plan;reference=$reference;profiles=$profiles;run_inputs=$runInputs;profile_ids=$profileIds}
}
function Invoke-MIRActiveRuntimeObservation($Campaign,$Run,$Schedule,$Seed,$Lease,[string]$Repo,[string]$Engine,[string]$EngineData,[string]$Library,$EngineIdentity) {
  $profileId=Get-MIRActiveRuntimeProfileId $Schedule
  $selection=$Campaign.profiles[$profileId]
  $activeKind=if($Schedule.scenario-ceq'repair-active'){'repair-stress'}else{'agriculture-scale'}
  $record=[ordered]@{kind='MIR5ActiveRuntimeLinuxObservationV1';status='prepared';id=$Run.id;scenario=$Schedule.scenario;tier=$Schedule.tier;arm=$Schedule.arm;phase=$Schedule.phase;ordinal=$Schedule.ordinal;block=$Schedule.block;scored=$Schedule.phase-ceq'scored';campaign_plan_sha256=$Campaign.reference.sha256;profile=$selection.profile;engine=$EngineIdentity;performance_acceptance=$false;release_qualification=$false}
  $context=$null;$activation=$null;$failure=$null;$ownedSeed=$null;$sampler=$null
  try {
    Assert-MIRActiveRuntime ((Get-MIRActiveRuntimeFile $selection.profile.path).sha256-ceq$selection.profile.sha256) 'profile bytes changed'
    $hashes=Get-MIRDirectLibraryStartupArchiveHashes -LibraryDirectory $Library -EngineDataDirectory $EngineData -BaseRows @($selection.definition.mods) -MirArchive $null -ValidateDependencies
    Assert-MIRDirectLibraryStartupDeclaredInputs -ProfileDefinition $selection.definition -EngineIdentity $EngineIdentity -ArchiveHashes $hashes -ErrorPrefix 'mir-active-runtime'
    foreach($source in $selection.fixture_sources){
      $info=Get-Content -LiteralPath (Join-Path $source 'info.json') -Raw|ConvertFrom-Json -AsHashtable
      Assert-MIRLibraryFixtureArchive -Archive (Join-Path $Library ($info.name+'_'+$info.version+'.zip')) -SourceDirectory $source
    }
    foreach($leaseSource in $Campaign.plan.archive_lease.sources){
      if($hashes.Contains($leaseSource.file_name)){Assert-MIRActiveRuntime ($hashes[$leaseSource.file_name]-ceq$leaseSource.sha256) 'leased archive hash changed'}
    }
    $record.archives=$hashes
    $context=New-MIRNativeProbeResourceContext -RepoRoot $Repo -OutputRoot $Run.control_root -ExpectedPeakMemoryMiB 4096 -MaxNewOutputMiB 120 -UseExactOutputRoot -LinuxStoragePlanPath $Run.storage_plan_path -LinuxStoragePlanSha256 $Run.storage_plan_sha256 -LibraryRoot $Library
    $record.linux_write_storage=$context.policy.linux_write_storage
    $writeData=Join-Path $context.root 'write-data'
    [void][IO.Directory]::CreateDirectory($writeData)
    $config=Join-Path $context.root 'config.ini'
    New-MIRDirectLibraryStartupConfig -Path $config -EngineDataDirectory $EngineData -WriteDataDirectory $writeData
    $record.config=Get-MIRActiveRuntimeFile $config
    $sourceSeed=Get-MIRActiveRuntimeFile $Seed.path
    Assert-MIRActiveRuntime ($sourceSeed.sha256-ceq$Seed.sha256-and$sourceSeed.bytes-gt0) 'seed bytes differ'
    $null=Get-MIRNativeProbeRemainingOutputBytes -Context $context
    $ownedSeed=Join-Path $context.root 'fresh-owned-active-seed.zip'
    Assert-MIRActiveRuntime ($sourceSeed.bytes-lt(Get-MIRNativeProbeRemainingOutputBytes -Context $context)) 'seed copy exceeds output limit'
    [IO.File]::Copy($sourceSeed.path,$ownedSeed,$false)
    $ownedRef=Get-MIRActiveRuntimeFile $ownedSeed
    Assert-MIRActiveRuntime ($ownedRef.sha256-ceq$sourceSeed.sha256-and$ownedRef.bytes-eq$sourceSeed.bytes) 'owned seed bytes differ'
    $record.seed=[ordered]@{source_path=$sourceSeed.path;source_sha256=$sourceSeed.sha256;owned_path=$ownedRef.path;owned_sha256=$ownedRef.sha256;owned_leaf='fresh-owned-active-seed.zip';bytes=$ownedRef.bytes}
    $activation=Start-MIRLibraryActivation -LibraryDirectory $Library -EngineDataDirectory $EngineData -ProfilePath $selection.profile.path -ArchiveHashes $hashes -SettingsMode Defaults -LibraryLock $Lease.library_lock
    Add-MIRNativeProbeLibraryActivation -Context $context -Activation $activation
    $record.settings_mode='Defaults'
    $record.settings_before_launch=[ordered]@{
      mod_settings_dat_exists=(Test-Path -LiteralPath (Join-Path $Library 'mod-settings.dat'))
      mod_settings_json_exists=(Test-Path -LiteralPath (Join-Path $Library 'mod-settings.json'))
      mod_list=Get-MIRActiveRuntimeFile (Join-Path $Library 'mod-list.json')
    }
    Assert-MIRActiveRuntime (-not$record.settings_before_launch.mod_settings_dat_exists-and-not$record.settings_before_launch.mod_settings_json_exists) 'Defaults selection unexpectedly has settings files'
    $record.command=@('--benchmark','<fresh-owned-active-seed.zip>','--benchmark-ticks','25000','--benchmark-runs','1','--benchmark-sanitize')
    $arguments=@('--config',$config,'--mod-directory',$Library,'--no-log-rotation')+@(Get-MIRNativeAudioArguments -Headless)+@('--benchmark',$ownedSeed,'--benchmark-ticks','25000','--benchmark-runs','1','--benchmark-sanitize')
    $record.actual_arguments=$arguments
    $observer='mir-fixture-mir5-active-mods-observer'
    Assert-MIRLibraryLaunch -Activation $activation -FactorioBin $Engine -Arguments $arguments -RequireLoadedSelection -ActiveModsObserver $observer -WriteStoragePolicy $context.policy
    $sampler=New-MIROwnedProcessMemorySampler -ExpectedSlots @(@{phase='benchmark';role='factorio'}) -Context benchmark -LinuxPrivateMemory
    $clock=[pscustomobject]@{registration=$null;exit_utc=$null}
    $registerMemory=${function:Register-MIROwnedProcessMemoryProcess}
    $sampleMemory=${function:Add-MIROwnedProcessMemorySample}
    $completeMemory=${function:Complete-MIROwnedProcessMemoryProcess}
    $sampleCallback={
      param($event)
      if($null-eq$clock.registration){$clock.registration=& $registerMemory -Sampler $sampler -Phase benchmark -Role factorio -Process $event.process}
      & $sampleMemory -Sampler $sampler
    }.GetNewClosure()
    $exitCallback={
      param($event)
      $clock.exit_utc=[DateTime]::UtcNow.ToString('o')
      & $completeMemory -Sampler $sampler -Registration $clock.registration -NaturalExit
    }.GetNewClosure()
    $runReceipt=Invoke-MIRNativeProbeFactorioProcess -Context $context -FilePath $Engine -Arguments $arguments -TimeoutSeconds 900 -SampleMilliseconds 250 -OwnedProcessSampleCallback $sampleCallback -OwnedProcessExitCallback $exitCallback -LinuxMeasureChildRss
    $memoryPath=Join-Path $context.root 'child-memory.json'
    $memory=Write-MIROwnedProcessMemoryObservationReceipt -Sampler $sampler -Path $memoryPath
    $memoryRef=Get-MIRActiveRuntimeFile $memoryPath
    $record.memory=$memoryRef
    if($null-ne$memory.PSObject.Properties['terminal_readback']){$record.memory.terminal_readback=$memory.terminal_readback}
    Assert-MIRActiveRuntime ($memory.status-ceq'complete-observation'-and$memory.observations.Count-gt0-and$null-ne$clock.exit_utc-and$runReceipt.result.exit_code-eq0-and-not$runReceipt.result.timed_out-and-not$runReceipt.result.completion_predicate_observed) 'process/memory observation incomplete'
    $measured=$runReceipt.result.measured_child_rss
    $child=$measured.child.record
    $wait4=$measured.exit.record
    Assert-MIRActiveRuntime ($measured.measurement-ceq'linux-wait4-child-ru_maxrss'-and$child.child_pid-eq$clock.registration.pid-and$wait4.child_pid-eq$child.child_pid-and$wait4.exit_status-eq0-and$wait4.termination_signal-eq0-and$wait4.maximum_rss_bytes-gt0) 'wait4 child identity differs'
    $record.memory.maximum_sampled_rss_bytes=[long](($memory.observations|Measure-Object -Property smaps_rss_bytes -Maximum).Maximum)
    $record.memory.maximum_sampled_private_bytes=[long](($memory.observations|Measure-Object -Property private_bytes -Maximum).Maximum)
    $record.memory.peak_working_set_bytes=[long]$wait4.maximum_rss_bytes
    Assert-MIRActiveRuntime ($record.memory.maximum_sampled_rss_bytes-gt0-and$record.memory.maximum_sampled_private_bytes-gt0) 'child memory counters differ'
    $record.memory.actual_pid=[int]$child.child_pid
    $record.memory.start_utc=$clock.registration.start_utc
    $record.memory.exit_observed_utc=$clock.exit_utc
    $record.raw_artifacts=[ordered]@{stdout=Get-MIRActiveRuntimeFile $runReceipt.stdout;stderr=Get-MIRActiveRuntimeFile $runReceipt.stderr;resource_ledger=Get-MIRActiveRuntimeFile $runReceipt.ledger;fixture_log=Get-MIRActiveRuntimeFile (Join-Path $writeData 'factorio-current.log')}
    $stdout=[IO.File]::ReadAllText($runReceipt.stdout)
    $log=[IO.File]::ReadAllText($record.raw_artifacts.fixture_log.path)
    foreach($text in @($stdout,$log,[IO.File]::ReadAllText($runReceipt.stderr))){
      Assert-MIRActiveRuntime (-not[regex]::IsMatch($text,'(?im)^\s*\d+[.]\d+\s+Error\b|^Error while running event\b|\bException at tick\b|\bnon-recoverable error\b|^stack traceback:$')) 'fatal native diagnostic'
    }
    $record.loaded_selection=Assert-MIRLibraryLoadedSelection -Activation $activation -LogPath $record.raw_artifacts.fixture_log.path -ActiveModsObserver $observer
    $record.timing=Read-MIRActiveRuntimeTiming $stdout
    $markers=Read-MIRActiveRuntimeMarkerChannels $log $stdout $activeKind
    $start=$markers.start
    $complete=$markers.complete
    Assert-MIRActiveRuntimePhysical $start $activeKind start $Schedule.arm $Schedule.tier
    Assert-MIRActiveRuntimePhysical $complete $activeKind complete $Schedule.arm $Schedule.tier
    $record.physical_markers=[ordered]@{start=$start;complete=$complete;channels=$markers.channels;fixture_log=$record.raw_artifacts.fixture_log.path;fixture_log_sha256=$record.raw_artifacts.fixture_log.sha256;stdout=$record.raw_artifacts.stdout.path;stdout_sha256=$record.raw_artifacts.stdout.sha256}
    $record.status='observed-not-performance-accepted'
  }catch{
    $failure=$_;$record.status='failed';$record.failure=$_.Exception.Message
  }finally{
    try{
      if($null-ne$activation-and-not$activation.closed){$record.library_control_restoration=Complete-MIRLibraryActivation -Activation $activation}
      if($null-ne$ownedSeed){
        $record.seed_integrity_after_sample=[ordered]@{checkpoint='after-sample';sample_id=$Run.id}
        foreach($pair in @(@('source',$Seed.path),@('owned',$ownedSeed))){
          $actual=Get-MIRActiveRuntimeFile $pair[1]
          $record.seed_integrity_after_sample[$pair[0]]=[ordered]@{expected_sha256=$Seed.sha256;actual_sha256=$actual.sha256;unchanged=$actual.sha256-ceq$Seed.sha256}
          Assert-MIRActiveRuntime ($actual.sha256-ceq$Seed.sha256) 'benchmark changed seed bytes'
        }
      }
    }catch{
      $record.status='failed';$record.restoration_or_integrity_failure=$_.Exception.Message
      if($null-eq$failure){$failure=$_}
    }finally{
      if($null-ne$context){
        $record.process_runs=@($context.runs.ToArray())
        Write-MIRNativeProbeResult -Context $context -Record $record
      }
    }
  }
  if($null-ne$failure){throw $failure}
  return $record
}

Assert-MIRActiveRuntime $IsLinux 'Linux only'
$repo=(Resolve-Path -LiteralPath $RepoRoot).Path
$engine=(Resolve-Path -LiteralPath $FactorioBin).Path
$library=(Resolve-Path -LiteralPath $ArchiveLibrary).Path
$engineData=Join-Path (Get-Item -LiteralPath $engine).Directory.Parent.Parent.FullName 'data'
. (Join-Path $repo 'tools/lib/validation/DirectLibraryStartupMeasurement.ps1')
. (Join-Path $repo 'tools/lib/validation/NativeProbeCommon.ps1')
. (Join-Path $repo 'tools/lib/validation/OwnedProcessMemorySampler.ps1')
. (Join-Path $repo 'tools/lib/compatibility/NativeArchiveLease.ps1')
$analyzer=Join-Path $repo 'tools/analyze_runtime_benchmark.py'
$planRef=Get-MIRActiveRuntimeFile $CampaignPlanPath
Assert-MIRActiveRuntime ($planRef.sha256-ceq$CampaignPlanSha256.ToUpperInvariant()-and$planRef.bytes-le256KB) 'campaign plan identity differs'
$rawPlan=Get-Content -LiteralPath $planRef.path -Raw|ConvertFrom-Json -AsHashtable
Assert-MIRActiveRuntime ((Get-MIRActiveRuntimeFile $analyzer).sha256-ceq$rawPlan.analyzer_sha256) 'schedule analyzer hash differs'
$runnerCommit=(& git -C $repo rev-parse HEAD)
Assert-MIRActiveRuntime ($LASTEXITCODE-eq0-and$runnerCommit-ceq$rawPlan.runner_commit-and$repo-ceq$rawPlan.repo_root) 'runner commit/checkout differs'
$trackedChanges=@(& git -C $repo status --porcelain=v1 --untracked-files=no)
Assert-MIRActiveRuntime ($LASTEXITCODE-eq0-and$trackedChanges.Count-eq0) 'executing tracked tree is dirty'
$schedule=@(Get-MIRActiveRuntimeSchedule $analyzer)
$campaign=Read-MIRActiveRuntimePlan -Path $CampaignPlanPath -Sha256 $CampaignPlanSha256 -Repo $repo -Schedule $schedule
# Use the independent owner's exact committed projection and allocation check
# before opening the lease, not only after native output has been produced.
$python=Get-Command python3 -CommandType Application -ErrorAction Stop | Select-Object -First 1
$preflight='import json,sys;sys.path.insert(0,sys.argv[1]);from analyze_runtime_benchmark import _linux_validate_plan;from pathlib import Path;c=_linux_validate_plan(json.loads(Path(sys.argv[2]).read_bytes()),prelaunch=True);a=c.get("seed_adoption");m=c.get("measurement_adoption");print(json.dumps({"kind":"exact-native-inputs-verified","adopted_seeds":[{"item":v["item"],"active_seed":v["active_seed"]} for v in a["seeds"].values()] if a else [],"prior_finished_utc":a["ended"].isoformat() if a else None,"adopted_measurements":[{"item":v["item"],"pid":v["pid"]} for v in m["measurements"].values()] if m else [],"prior_measurements_finished_utc":m["ended"].isoformat() if m else None}))'
$preflightOutput=@(& $python.Source -B -c $preflight (Split-Path -Parent $analyzer) $CampaignPlanPath)
Assert-MIRActiveRuntime ($LASTEXITCODE-eq0-and$preflightOutput.Count-eq1) 'independent pre-native input validation failed'
$validated=$preflightOutput[0]|ConvertFrom-Json -AsHashtable -DateKind String
Assert-MIRActiveRuntime ($validated.kind-ceq'exact-native-inputs-verified') 'independent pre-native input validation failed'
$adoptedSeeds=[ordered]@{}
if($campaign.plan.Contains('seed_adoption')){
  Assert-MIRActiveRuntime (@($validated.adopted_seeds).Count-eq8) 'independent R01 seed adoption count differs'
  foreach($entry in $validated.adopted_seeds){
    Assert-MIRActiveRuntime ($entry.item.id-in@($campaign.profile_ids|ForEach-Object {'seed-'+$_})-and-not$adoptedSeeds.Contains($entry.item.id)) 'independent R01 adopted seed identity differs'
    $adoptedSeeds[$entry.item.id]=$entry
  }
}else{Assert-MIRActiveRuntime (@($validated.adopted_seeds).Count-eq0) 'undeclared R01 seed adoption'}
$adoptedMeasurements=[ordered]@{}
if($campaign.plan.Contains('measurement_adoption')){
  Assert-MIRActiveRuntime ($adoptedSeeds.Count-eq8-and@($validated.adopted_measurements).Count-eq44) 'independent R02 measurement adoption count differs'
  $prefix=@($campaign.profile_ids|ForEach-Object {'pilot-'+$_})+@($schedule[0..35]|ForEach-Object {$_.id})
  Assert-MIRActiveRuntime ((@($validated.adopted_measurements|ForEach-Object {$_.item.id})-join'|')-ceq($prefix-join'|')) 'independent R02 exact measured prefix differs'
  foreach($entry in $validated.adopted_measurements){$adoptedMeasurements[$entry.item.id]=$entry}
}else{Assert-MIRActiveRuntime (@($validated.adopted_measurements).Count-eq0) 'undeclared R02 measurement adoption'}
$sourceTree=(& git -C $repo rev-parse 'HEAD:source')
Assert-MIRActiveRuntime ($LASTEXITCODE-eq0-and$sourceTree-ceq$campaign.plan.candidate.source_tree) 'execution source tree differs'
$candidateTree=(& git -C $repo rev-parse ($campaign.plan.candidate.commit+':source'))
Assert-MIRActiveRuntime ($LASTEXITCODE-eq0-and$candidateTree-ceq$sourceTree) 'candidate committed source tree differs'
$candidateRef=Get-MIRActiveRuntimeFile $campaign.plan.candidate.path
$inventoryRef=Get-MIRActiveRuntimeFile $campaign.plan.candidate.inventory_path
$publishedRef=Get-MIRActiveRuntimeFile $campaign.plan.published.path
Assert-MIRActiveRuntime ($candidateRef.sha256-ceq$campaign.plan.candidate.sha256-and$inventoryRef.sha256-ceq$campaign.plan.candidate.inventory_sha256-and$publishedRef.sha256-ceq$campaign.plan.published.sha256-and$publishedRef.path-ceq(Join-Path $library 'more-infinite-research_4.7.21002.zip')) 'frozen source archive or inventory identity differs'
$engineIdentity=Get-MIRDirectLibraryStartupEngineIdentity -FactorioBin $engine -EngineDataDirectory $engineData
Assert-MIRActiveRuntime ($engineIdentity.path-ceq$campaign.plan.engine.path-and$engineIdentity.sha256-ceq$campaign.plan.engine.sha256-and$engineIdentity.base_version-ceq$campaign.plan.engine.version) 'actual engine differs'
$summaryPath=Join-Path $campaign.plan.archive_lease.root 'active-runtime-campaign-result.json'
Assert-MIRActiveRuntime (-not(Test-Path -LiteralPath $summaryPath)) 'campaign terminal result already exists'
$summary=[ordered]@{kind='MIR5ActiveRuntimeLinuxCampaignResultV1';status='running';campaign_plan=$campaign.reference;controller=Get-MIRActiveRuntimeFile $PSCommandPath;analyzer=Get-MIRActiveRuntimeFile $analyzer;source_head=$runnerCommit;source_tree=$sourceTree;candidate_archive=$candidateRef;frozen_inventory=$inventoryRef;published_archive=$publishedRef;started_utc=[DateTime]::UtcNow.ToString('o');performance_acceptance=$false;release_qualification=$false;completed=@()}
if($adoptedSeeds.Count){
  Assert-MIRActiveRuntime ([DateTimeOffset]::Parse($validated.prior_finished_utc)-lt[DateTimeOffset]::Parse($summary.started_utc)) 'adopted seed interval is not before the fresh campaign'
  $summary.seed_adoption=$campaign.plan.seed_adoption
}
if($adoptedMeasurements.Count){
  Assert-MIRActiveRuntime ([DateTimeOffset]::Parse($validated.prior_measurements_finished_utc)-lt[DateTimeOffset]::Parse($summary.started_utc)) 'adopted measured interval is not before the fresh campaign'
  $summary.measurement_adoption=$campaign.plan.measurement_adoption
}
$lease=$null;$failure=$null;$current=$null;$seeds=[ordered]@{};$pids=[Collections.Generic.HashSet[int]]::new()
try{
  $lease=Start-MIRNativeArchiveLease -LibraryDirectory $library -OutputRoot $campaign.plan.archive_lease.root -ArchiveSources @($campaign.plan.archive_lease.sources) -MoveStagedArchives
  foreach($id in $campaign.profile_ids){
    $current=$campaign.run_inputs['seed-'+$id]
    if($adoptedSeeds.Contains($current.id)){
      $adopted=$adoptedSeeds[$current.id]
      $rawResult=Get-MIRActiveRuntimeFile $adopted.item.result.path
      $rawSeed=Get-MIRActiveRuntimeFile $adopted.active_seed.path
      Assert-MIRActiveRuntime ($rawResult.sha256-ceq$adopted.item.result.sha256-and$rawResult.bytes-eq$adopted.item.result.bytes-and$rawSeed.sha256-ceq$adopted.active_seed.sha256) 'verified R01 adopted seed changed'
      $seeds[$id]=$adopted.active_seed
      $summary.completed+=@($adopted.item)
      continue
    }
    $profile=$campaign.profiles[$id]
    $kind=if($id.StartsWith('repair-')){'repair-stress'}else{'agriculture-scale'}
    $hash=if($id.Contains('published')){$campaign.plan.published.sha256}else{$campaign.plan.candidate.sha256}
    $record=& (Join-Path $repo 'tools/Invoke-NativeFixture.ps1') -ArchiveLibrary $library -FactorioBin $engine -ProfilePath $profile.profile.path -FixtureSources $profile.fixture_sources -ExpectedMIRArchiveSha256 $hash -ActiveModsObserver 'mir-fixture-mir5-active-mods-observer' -CaseName ($kind+'-active') -OutputRoot $current.control_root -LinuxStoragePlanPath $current.storage_plan_path -LinuxStoragePlanSha256 $current.storage_plan_sha256 -ExpectedPeakMemoryMiB 4096 -MaxNewOutputMiB 120 -ActiveSeedOnly -ActiveSeedKind $kind -Headless -LibraryLock $lease.library_lock -RepoRoot $repo -TimeoutSeconds 600
    Assert-MIRActiveRuntime ($record.status-ceq'passed-private-native-active-seed-preparation') 'seed status differs'
    Assert-MIRActiveRuntimePhysical $record.active_preparation.marker $kind prepared '' 0
    $seeds[$id]=$record.active_seed
    $summary.completed+=@{id=$current.id;status=$record.status;result=Get-MIRActiveRuntimeFile (Join-Path $current.data_root 'result.json')}
  }
  foreach($id in $campaign.profile_ids){
    $current=$campaign.run_inputs['pilot-'+$id]
    if($adoptedMeasurements.Contains($current.id)){
      Add-MIRActiveRuntimeAdoptedMeasurement $adoptedMeasurements[$current.id] $summary $pids
      continue
    }
    $first=@($schedule|Where-Object {(Get-MIRActiveRuntimeProfileId $_)-ceq$id})[0]
    $pilot=@{scenario=$first.scenario;tier=$first.tier;arm=$first.arm;phase='pilot';ordinal=$null;block=$null}
    $record=Invoke-MIRActiveRuntimeObservation $campaign $current $pilot $seeds[$id] $lease $repo $engine $engineData $library $engineIdentity
    Assert-MIRActiveRuntime ($pids.Add($record.memory.actual_pid)) 'duplicate actual process PID'
    $summary.completed+=@{id=$current.id;status=$record.status;result=Get-MIRActiveRuntimeFile (Join-Path $current.data_root 'result.json')}
  }
  foreach($sample in $schedule){
    $current=$campaign.run_inputs[$sample.id]
    if($adoptedMeasurements.Contains($current.id)){
      Add-MIRActiveRuntimeAdoptedMeasurement $adoptedMeasurements[$current.id] $summary $pids
      continue
    }
    $id=Get-MIRActiveRuntimeProfileId $sample
    $record=Invoke-MIRActiveRuntimeObservation $campaign $current $sample $seeds[$id] $lease $repo $engine $engineData $library $engineIdentity
    Assert-MIRActiveRuntime ($pids.Add($record.memory.actual_pid)) 'duplicate actual process PID'
    $summary.completed+=@{id=$current.id;status=$record.status;result=Get-MIRActiveRuntimeFile (Join-Path $current.data_root 'result.json')}
  }
  Assert-MIRActiveRuntime ($summary.completed.Count-eq84-and$pids.Count-eq76) 'campaign result or measured process identity cardinality differs'
  $summary.status='observed-not-performance-accepted'
}catch{
  $failure=$_;$summary.status='failed';$summary.failure=$_.Exception.Message
  if($null-ne$current){
    $summary.failed_id=$current.id
    $resultPath=Join-Path $current.data_root 'result.json'
    if(Test-Path -LiteralPath $resultPath -PathType Leaf){$summary.failed_result=Get-MIRActiveRuntimeFile $resultPath}
  }
}finally{
  try{
    if($null-ne$lease-and-not$lease.closed){
      $null=Complete-MIRNativeArchiveLease -Lease $lease
      $summary.archive_lease_restored=$true
      $summary.archive_lease_restoration=Get-MIRActiveRuntimeFile (Join-Path $campaign.plan.archive_lease.root 'direct-library-archive-lease-receipt.json')
    }
  }catch{
    $summary.archive_lease_restored=$false
    $summary.status='failed';$summary.archive_lease_restoration_failure=$_.Exception.Message
    if($null-eq$failure){$failure=$_}
  }finally{
    $summary.finished_utc=[DateTime]::UtcNow.ToString('o')
    $payload=[Text.UTF8Encoding]::new($false).GetBytes(($summary|ConvertTo-Json -Depth 30)+"`n")
    $leaseExisting=[int64](Get-ChildItem -LiteralPath $campaign.plan.archive_lease.root -Recurse -File -Force | Measure-Object Length -Sum).Sum
    Assert-MIRActiveRuntime ($leaseExisting+$payload.Length-le[int64]$campaign.plan.allocation.lease_peak_new_bytes) 'aggregate archive-lease receipt exceeds its admitted peak'
    $stream=[IO.File]::Open($summaryPath,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
    try{$stream.Write($payload,0,$payload.Length);$stream.Flush($true)}finally{$stream.Dispose()}
  }
}
if($null-ne$failure){throw $failure}
[pscustomobject]$summary
