# Prepare a separate copy under its verified original Factorio configuration.
[CmdletBinding()]
param(
  [Parameter(Mandatory)][string]$OriginalSave,
  [Parameter(Mandatory)][string]$FactorioBin,
  [Parameter(Mandatory)][string]$ArchiveLibrary,
  [Parameter(Mandatory)][string]$OutputRoot,
  [string]$RepoRoot=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path,
  [string]$Python=$(
    if ($IsWindows -or -not (Get-Command python3 -CommandType Application -ErrorAction SilentlyContinue)) {
      'python'
    } else {
      'python3'
    }
  ),
  [string]$UpgradeArchive='',
  [string]$UpgradeArchiveSha256='',
  [string]$PreparedRecoveryReceipt='',
  [switch]$FixedCreditRemoval,
  [AllowNull()][IO.FileStream]$LibraryLock=$null,
  [string]$LinuxStoragePlanPath='',
  [string]$LinuxStoragePlanSha256=''
)

Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
$repo=(Resolve-Path -LiteralPath $RepoRoot).Path
. (Join-Path $repo 'tools/lib/validation/DirectLibraryStartupMeasurement.ps1')

$original=(Get-Item -LiteralPath $OriginalSave -ErrorAction Stop)
if($original -isnot [IO.FileInfo]){throw 'Supply the original Factorio save ZIP.'}
$saveHash=Get-MIRImmutableInputSha256 -Path $original.FullName
$engine=(Resolve-Path -LiteralPath $FactorioBin).Path
$engineData=Join-Path (Get-Item -LiteralPath $engine).Directory.Parent.Parent.FullName 'data'
$engineIdentity=Get-MIRDirectLibraryStartupEngineIdentity -FactorioBin $engine -EngineDataDirectory $engineData
if($engineIdentity.base_version -cne '2.0.77' -and $engineIdentity.base_version -cnotmatch '^2\.1\.[0-9]+$'){
  throw 'Use the exact supported Factorio 2.0.77 or 2.1 installation that produced the protected save.'
}
$library=(Resolve-Path -LiteralPath $ArchiveLibrary).Path
$upgrade= -not [string]::IsNullOrWhiteSpace($UpgradeArchive) -or -not [string]::IsNullOrWhiteSpace($UpgradeArchiveSha256)
$resumePrepared= -not [string]::IsNullOrWhiteSpace($PreparedRecoveryReceipt)
if($FixedCreditRemoval -and $upgrade){throw 'Prepare the protected source first; the fixed-credit removal mode does not perform an automatic successor load.'}
if($upgrade -and ([string]::IsNullOrWhiteSpace($UpgradeArchive) -or $UpgradeArchiveSha256 -cnotmatch '^[0-9A-Fa-f]{64}$')){
  throw 'Supply both the successor ZIP and its SHA-256.'
}
if($resumePrepared -and (-not $upgrade -or $FixedCreditRemoval)){
  throw 'Resuming a prepared Space Exploration save requires the final successor ZIP and SHA-256.'
}
$reader=Join-Path $repo 'tools/read_save_mod_checksums.py'
$builder=Join-Path $repo 'tools/build_worker_storage_preparation.py'
function Invoke-PreparationPython([string]$Script,[string[]]$Arguments) {
  $output=& $Python -B $Script @Arguments
  if($LASTEXITCODE-ne0){throw "The save or startup witness failed verification in $(Split-Path -Leaf $Script)."}
  ($output -join "`n") | ConvertFrom-Json -AsHashtable -ErrorAction Stop
}

$saved=Invoke-PreparationPython $reader @($original.FullName,'--list-saved-mods')
if($saved.engine -cne $engineIdentity.base_version -or $saved.save_sha256.ToUpperInvariant() -cne $saveHash `
    -or -not $saved.mods.Contains('more-infinite-research')){
  throw 'Use an untouched predecessor save and its exact Factorio installation.'
}
if($saved.mods.Contains('mir-worker-storage-preparation') -ne $resumePrepared){
  throw 'Use the untouched predecessor, or provide the receipt for the exact prepared Space Exploration successor.'
}
$mirVersion=$saved.mods['more-infinite-research'].version
$legacy200=$saved.engine -ceq '2.0.77'
$spaceExploration=$false
$q114=$false
if(-not $legacy200 -and $mirVersion -cmatch '^5\.0\.210(?<patch>[0-9]{2})$'){
  $q114=[int]$Matches['patch'] -le 45 -and $saved.mods.Contains('bobtech')
}
if($resumePrepared -and -not $legacy200){
  throw 'Resuming preparation requires a saved Factorio 2.0.77 Space Exploration successor.'
}
if($FixedCreditRemoval){
  $modernFixed=$mirVersion -cmatch '^5\.(?<minor>0|[1-9][0-9]{0,4})\.200[0-9]{2}$' -and [int]$Matches['minor'] -le 65535
  if(-not $legacy200 -or -not $modernFixed -or $saved.mods.Contains('space-exploration')){
    throw 'Fixed-credit removal requires an untouched MIR5 Factorio 2.0.77 Space Age predecessor.'
  }
  foreach($name in @('base','elevated-rails','quality','space-age')){
    if(-not $saved.mods.Contains($name) -or $saved.mods[$name].version -cne '2.0.77'){
      throw "The predecessor must include $name at Factorio 2.0.77."
    }
  }
}elseif($legacy200){
  $spaceExploration=$saved.mods.Contains('space-exploration') -and $saved.mods['space-exploration'].version -ceq '0.7.57'
  $pyCoal= -not $saved.mods.Contains('space-exploration')
  foreach($pair in @(@('base','2.0.77'),@('pycoalprocessing','3.0.44'),@('pycoalprocessinggraphics','3.0.9'),@('pypostprocessing','3.0.42'))){
    if(-not $saved.mods.Contains($pair[0]) -or $saved.mods[$pair[0]].version -cne $pair[1]){$pyCoal=$false}
  }
  if(($resumePrepared -and -not $spaceExploration) -or
      (-not $resumePrepared -and ($mirVersion -cne '4.7.20002' -or -not ($spaceExploration -or $pyCoal)))){
    throw 'Use an untouched MIR 4.7.20002 Space Exploration 0.7.57 or exact Py Coal predecessor save.'
  }
}else{
  if(-not $q114 -and ($mirVersion -cne '4.7.21003' -or $saved.engine -cnotin @('2.1.23','2.1.24','2.1.25') -or $saved.mods.Contains('space-exploration'))){
    throw 'Use an untouched MIR 4.7.21003 Space Age predecessor save.'
  }
  foreach($name in @('base','elevated-rails','quality','recycler','space-age')){
    if(-not $saved.mods.Contains($name) -or $saved.mods[$name].version -cne $saved.engine){
      throw "The predecessor must include $name at Factorio $($saved.engine)."
    }
  }
}
if($q114 -and -not $upgrade){throw 'BobTech preparation requires the corrected Factorio 2.1 MIR successor ZIP and SHA-256.'}
$recoveryStages=@()
if($upgrade){
  $upgradeFile=Get-Item -LiteralPath $UpgradeArchive -ErrorAction Stop
  $codec=if($legacy200){'200'}else{'210'}
  $edition=if($legacy200){'2.0'}else{'2.1'}
  $minimumPatch=if($q114){46}elseif($legacy200){33}else{47}
  if($upgradeFile -isnot [IO.FileInfo] -or $upgradeFile.Name -cnotmatch "^more-infinite-research_(?<version>5\.0\.$codec(?<patch>[0-9]{2}))\.zip$"){
    throw "The successor must be a MIR 5.0 Factorio $edition archive."
  }
  $upgradeVersion=$Matches['version']
  $upgradePatch=[int]$Matches['patch']
  if($upgradePatch -lt $minimumPatch -or (Get-MIRImmutableInputSha256 -Path $upgradeFile.FullName) -cne $UpgradeArchiveSha256.ToUpperInvariant()){
    throw 'The successor archive name or SHA-256 does not match.'
  }
  $archiveProof=Invoke-PreparationPython $reader @($upgradeFile.FullName,'--verify-archive')
  if($archiveProof.evidence -cne 'archive-zip-crc' -or $archiveProof.archive_sha256.ToUpperInvariant() -cne $UpgradeArchiveSha256.ToUpperInvariant()){
    throw 'The successor archive failed ZIP integrity verification.'
  }
  Add-Type -AssemblyName System.IO.Compression.FileSystem
  $zip=[IO.Compression.ZipFile]::OpenRead($upgradeFile.FullName)
  try{
    $entries=@($zip.Entries | Where-Object FullName -CEQ "more-infinite-research_$upgradeVersion/info.json")
    if($entries.Count -ne 1){throw 'The successor archive has no unique info.json.'}
    $stream=[IO.StreamReader]::new($entries[0].Open())
    try{$info=$stream.ReadToEnd() | ConvertFrom-Json -AsHashtable}finally{$stream.Dispose()}
    if($info.name -cne 'more-infinite-research' -or $info.version -cne $upgradeVersion -or $info.factorio_version -cne $edition){
      throw 'The successor archive has an unexpected identity.'
    }
  }finally{$zip.Dispose()}
  if($spaceExploration -and $upgradePatch -ge 60){
    # 5.0.51 accepts the original prepared state. 5.0.59 saves it with
    # the current settings order before the generic history guard exists.
    $recoveryStages=@(
      [pscustomobject]@{Version='5.0.20051';Tag='v5.0.51';Bytes=1227502;Sha256='C81C0D4E25D55B90CA6A15DBB1FA995C6A3C92AE5B32AD64E9437D34EEB01C58'},
      [pscustomobject]@{Version='5.0.20059';Tag='v5.0.59';Bytes=1419346;Sha256='7271136FCA0F57265959DF027078A6E3EFFD6836A77938C65189CA9327DD611B'}
    )
  }
}
$resumeRecord=$null
if($resumePrepared){
  if($recoveryStages.Count -ne 2 -or $mirVersion -cne $recoveryStages[0].Version -or
     $saved.mods['mir-worker-storage-preparation'].version -cne '0.1.0'){
    throw 'The prepared input must be the verified 5.0.20051 Space Exploration successor with its 0.1.0 helper.'
  }
  $resumeRecord=Get-Content -LiteralPath $PreparedRecoveryReceipt -Raw | ConvertFrom-Json -AsHashtable
  if($resumeRecord['kind'] -cne 'MIRLegacyPreparationResultV1' -or $resumeRecord['status'] -cne 'upgraded' -or
     $resumeRecord['successor_sha256'] -ine $saveHash -or $resumeRecord['candidate_sha256'] -ine $recoveryStages[0].Sha256 -or
     $resumeRecord['archive_sha256'] -cnotmatch '^[0-9A-Fa-f]{64}$' -or
     $resumeRecord['startup_sha256'] -cnotmatch '^[0-9A-Fa-f]{64}$' -or $resumeRecord['archive'] -isnot [string]){
    throw 'The receipt must identify the exact saved 5.0.20051 successor, its helper and startup settings.'
  }
  $resumeHelper=Get-Item -LiteralPath $resumeRecord.archive -ErrorAction Stop
  if($resumeHelper -isnot [IO.FileInfo] -or $resumeHelper.Name -cne 'mir-worker-storage-preparation_0.1.0.zip' -or
     (Get-MIRImmutableInputSha256 -Path $resumeHelper.FullName) -ine $resumeRecord.archive_sha256){
    throw 'The prepared successor helper differs from its recovery receipt.'
  }
  $recoveryStages=@($recoveryStages[1])
}
$budget=[Math]::Ceiling(((2 + 2 * [int]$upgrade + [int]$q114 + 2 * $recoveryStages.Count) * $original.Length)/1MB)+64
if($budget -gt 8192){throw 'The protected save exceeds the preparation output bound.'}
$rows=@($saved.mods.GetEnumerator() | ForEach-Object {
  [pscustomobject]@{name=$_.Key;version=$_.Value.version;enabled=$true}
})
$archiveRows=if($resumePrepared){
  @($rows | Where-Object name -CNotIn @('more-infinite-research','mir-worker-storage-preparation'))
}else{$rows}
$hashes=Get-MIRDirectLibraryStartupArchiveHashes -LibraryDirectory $library -EngineDataDirectory $engineData `
  -BaseRows $archiveRows -MirArchive $null

$ctx=New-MIRNativeProbeResourceContext -RepoRoot $repo -OutputRoot $OutputRoot -UseExactOutputRoot `
  -ExpectedPeakMemoryMiB 4096 -MaxNewOutputMiB $budget -LibraryRoot $library `
  -LinuxStoragePlanPath $LinuxStoragePlanPath -LinuxStoragePlanSha256 $LinuxStoragePlanSha256
$settings=Join-Path $ctx.root 'recovered-startup.dat'
$working=Join-Path $ctx.root 'protected-copy.zip'
$prepareDir=Join-Path $ctx.root 'prepare'
$prepared=Join-Path $prepareDir 'saves/mir-prepared.zip'
$server=Join-Path $ctx.root 'server.json'
$rconHelper=Join-Path $repo 'tools/lib/validation/LoopbackRcon.ps1'

function New-PreparationPorts {
  $udp=[Net.Sockets.UdpClient]::new([Net.IPEndPoint]::new([Net.IPAddress]::Loopback,0))
  try{$port=$udp.Client.LocalEndPoint.Port}finally{$udp.Dispose()}
  $tcp=[Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback,0);$tcp.Start()
  try{$rcon=$tcp.LocalEndpoint.Port}finally{$tcp.Stop()}
  @{port=$port;rcon=$rcon;password=[guid]::NewGuid().ToString('N')}
}

function Invoke-PreparationServer([string]$Directory,[object[]]$Mods,[Collections.IDictionary]$ArchiveHashes,[string]$PreparedPath) {
  if((Get-MIRImmutableInputSha256 -Path $working) -cne $saveHash){throw 'The working copy changed before loading.'}
  [void][IO.Directory]::CreateDirectory($Directory)
  $profile=Join-Path $Directory 'profile.json'
  @{mods=$Mods;archive_sha256=$ArchiveHashes} | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $profile -Encoding utf8
  $config=Join-Path $Directory 'config.ini'
  New-MIRDirectLibraryStartupConfig -Path $config -EngineDataDirectory $engineData -WriteDataDirectory $Directory
  $log=Join-Path $Directory 'factorio-current.log'
  $ports=New-PreparationPorts; $port=$ports.port; $rconPort=$ports.rcon; $password=$ports.password
  $arguments=@('--config',$config,'--mod-directory',$library,'--no-log-rotation',
    '--start-server',$working,'--bind','127.0.0.1','--port',[string]$port,'--server-settings',$server,
    '--rcon-bind',"127.0.0.1:$rconPort",'--rcon-password',$password)
  [void][IO.Directory]::CreateDirectory((Split-Path -Parent $PreparedPath))
  $verification=@{python=$Python;reader=$reader;original=$original.FullName;rcon=$rconHelper;save_hash=$saveHash}
  $saveName=[IO.Path]::GetFileNameWithoutExtension($PreparedPath)
  $saveTarget=Join-Path (Split-Path -Parent $PreparedPath) $saveName
  $saveStart='Saving game as '+$saveTarget.Replace('\','/')
  $saveEvent='(?m)^[ \t]*[0-9]+\.[0-9]+ Info AppManager(?:States)?\.cpp:[0-9]+: (Saving game as [^\r\n]+|Saving finished)\r?$'
  $pathComparison=if($IsWindows){[StringComparison]::OrdinalIgnoreCase}else{[StringComparison]::Ordinal}
  $captureMarker=if($FixedCreditRemoval){'Fixed credit removal recorded.'}elseif($q114){'BobTech science terms recorded.'}else{'Worker research recorded.'}
  $operation=if($FixedCreditRemoval){'prepare-fixed-removal'}else{'prepare'}
  $state=@{sent=$false;saving=$false;saveOffset=0}
  $done={
    Set-StrictMode -Version Latest
    if(-not (Test-Path -LiteralPath $log -PathType Leaf)){return $false}
    # PowerShell reads with sharing enabled while Factorio keeps its log writer open.
    $text=[string](Get-Content -LiteralPath $log -Raw -Encoding utf8)
    if($text.Contains('Recipe productivity preparation unavailable')){throw 'MIR could not verify the old recipe history.'}
    if($text.Contains('The old mod selection or startup settings changed') -or
       $text.Contains('Worker preparation refused:') -or $text.Contains('Fixed credit removal preparation refused:') -or $text.Contains('Error while running event')){
      throw 'The predecessor rejected preparation. See the local Factorio log.'
    }
    if(-not $state.sent -and $text.Contains('Starting RCON interface')){
      $result=& $verification.python -B $verification.reader $verification.original --factorio-log $log --with-preparation
      if($LASTEXITCODE-ne0){throw 'The preparation process did not load the verified predecessor configuration.'}
      $proof=($result -join "`n") | ConvertFrom-Json -AsHashtable
      if($proof.save_sha256.ToUpperInvariant() -cne $verification.save_hash){throw 'The protected original changed before preparation.'}
      . $verification.rcon
      $null=Invoke-MIRLoopbackRconCommands -Port $rconPort -Password $password -Commands @("/mir-prepare-legacy-worker $operation")
      $state.sent=$true
      return $false
    }
    if($state.sent -and -not $state.saving -and $text.Contains($captureMarker)){
      . $verification.rcon
      $state.saveOffset=$text.Length
      $null=Invoke-MIRLoopbackRconCommands -Port $rconPort -Password $password -Commands @('/save mir-prepared')
      $state.saving=$true
      return $false
    }
    if(-not $state.saving -or $text.Length -le $state.saveOffset -or
       -not (Test-Path -LiteralPath $PreparedPath -PathType Leaf)){return $false}
    $savingRequested=$false
    foreach($entry in [regex]::Matches($text.Substring($state.saveOffset),$saveEvent)){
      $event=$entry.Groups[1].Value.Replace('\','/')
      if($savingRequested -and $event -ceq 'Saving finished'){return $true}
      $savingRequested=$event.Equals($saveStart,$pathComparison)
    }
    return $false
  }.GetNewClosure()
  $activation=Start-MIRLibraryActivation -LibraryDirectory $library -EngineDataDirectory $engineData `
    -ProfilePath $profile -ArchiveHashes $ArchiveHashes -SettingsMode File -SettingsPath $settings `
    -SettingsSha256 $settingsHash -LibraryLock $lease
  try{
    Add-MIRNativeProbeLibraryActivation -Context $ctx -Activation $activation
    Assert-MIRLibraryLaunch -Activation $activation -FactorioBin $engine -Arguments $arguments -WriteStoragePolicy $ctx.policy
    $null=Invoke-MIRNativeProbeFactorioProcess -Context $ctx -FilePath $engine -Arguments $arguments `
      -TimeoutSeconds 180 -CompletionPredicate $done
  }finally{
    $null=Complete-MIRLibraryActivation -Activation $activation
  }
}

function Install-UpgradeArchive([string]$Source,[string]$Name,[string]$ExpectedHash) {
  $target=Join-Path $library $Name
  if(Test-Path -LiteralPath $target){
    if((Get-MIRImmutableInputSha256 -Path $target) -cne $ExpectedHash){throw 'A different preparation helper already occupies the archive filename.'}
    return $null
  }
  $temp=$target+'.'+[guid]::NewGuid().ToString('N')+'.tmp'
  $created=$false
  try{
    $inputStream=[IO.File]::OpenRead($Source)
    try{
      $outputStream=[IO.File]::Open($temp,'CreateNew','Write','None'); $created=$true
      try{$inputStream.CopyTo($outputStream);$outputStream.Flush($true)}finally{$outputStream.Dispose()}
    }finally{$inputStream.Dispose()}
    if((Get-MIRImmutableInputSha256 -Path $temp) -cne $ExpectedHash){throw 'The staged preparation helper changed before installation.'}
    Assert-MIRLibraryIdle
    [IO.File]::Move($temp,$target,$false); $created=$false
    return $target
  }finally{if($created){[IO.File]::Delete($temp)}}
}

function Get-RecoveryArchive([pscustomobject]$Stage,[string]$Name,[string]$Destination) {
  $local=Join-Path $library $Name
  if(Test-Path -LiteralPath $local){
    $archive=Get-Item -LiteralPath $local -ErrorAction Stop
    if($archive -isnot [IO.FileInfo] -or $archive.Length -ne $Stage.Bytes -or
       (Get-MIRImmutableInputSha256 -Path $local) -cne $Stage.Sha256){
      throw "The local $Name differs from the verified recovery archive."
    }
    return @{path=$local;downloaded=$false}
  }
  $client=[Net.Http.HttpClient]::new()
  try{
    $client.Timeout=[TimeSpan]::FromSeconds(45)
    $client.MaxResponseContentBufferSize=$Stage.Bytes+1
    $url="https://github.com/Julesc013/more-infinite-research/releases/download/$($Stage.Tag)/$Name"
    $response=$client.GetAsync($url).GetAwaiter().GetResult()
    try{
      $null=$response.EnsureSuccessStatusCode()
      $bytes=$response.Content.ReadAsByteArrayAsync().GetAwaiter().GetResult()
    }finally{$response.Dispose()}
  }finally{$client.Dispose()}
  if($bytes.Length -ne $Stage.Bytes -or [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($bytes)) -cne $Stage.Sha256){
    throw "The downloaded $Name differs from the verified recovery archive."
  }
  [void][IO.Directory]::CreateDirectory((Split-Path -Parent $Destination))
  $stream=[IO.File]::Open($Destination,'CreateNew','Write','None')
  try{$stream.Write($bytes,0,$bytes.Length)}finally{$stream.Dispose()}
  return @{path=$Destination;downloaded=$true}
}

function New-UpgradeRoster([object[]]$Mods,[string]$Version) {
  foreach($mod in $Mods){
    if($mod.name -ceq 'more-infinite-research'){
      [pscustomobject]@{name=$mod.name;version=$Version;enabled=$true}
    }else{$mod}
  }
}

$migrationFallbackMarker='[MIR migration] incomplete historical research'

function Invoke-UpgradeServer([string]$Directory,[string]$InputSave,[string]$OutputSave,[object[]]$Mods,[Collections.IDictionary]$ArchiveHashes,[string]$RequiredMarker='') {
  [void][IO.Directory]::CreateDirectory($Directory)
  $profile=Join-Path $Directory 'profile.json'
  @{mods=$Mods;archive_sha256=$ArchiveHashes} | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $profile -Encoding utf8
  $config=Join-Path $Directory 'config.ini'
  New-MIRDirectLibraryStartupConfig -Path $config -EngineDataDirectory $engineData -WriteDataDirectory $Directory
  $log=Join-Path $Directory 'factorio-current.log'
  $ports=New-PreparationPorts; $port=$ports.port; $rconPort=$ports.rcon; $password=$ports.password
  $arguments=@('--config',$config,'--mod-directory',$library,'--no-log-rotation','--start-server',$InputSave,
    '--bind','127.0.0.1','--port',[string]$port,'--server-settings',$server,
    '--rcon-bind',"127.0.0.1:$rconPort",'--rcon-password',$password)
  $rconScript=$rconHelper
  $saveName=[IO.Path]::GetFileNameWithoutExtension($OutputSave)
  $incompleteMarker=$migrationFallbackMarker
  $state=@{sent=$false;offset=0}
  $done={
    Set-StrictMode -Version Latest
    if(-not (Test-Path -LiteralPath $log -PathType Leaf)){return $false}
    $text=[string](Get-Content -LiteralPath $log -Raw -Encoding utf8)
    if($text.Contains($incompleteMarker)){throw 'MIR used its playable fallback. Exact recovery could not verify the upgrade.'}
    if($text.Contains('Error while running event') -or $text.Contains('Recipe productivity preparation unavailable') -or
       $text.Contains('Worker preparation refused:')){throw 'The successor rejected the prepared save.'}
    if(-not $state.sent -and $text.Contains('Starting RCON interface') -and $text.Contains('Hosting game at IP ADDR:')){
      if($RequiredMarker -and -not $text.Contains($RequiredMarker)){return $false}
      if([string]::IsNullOrEmpty($OutputSave)){return $true}
      [void][IO.Directory]::CreateDirectory((Split-Path -Parent $OutputSave))
      . $rconScript
      $state.offset=$text.Length
      $null=Invoke-MIRLoopbackRconCommands -Port $rconPort -Password $password -Commands @("/save $saveName")
      $state.sent=$true
      return $false
    }
    if(-not $state.sent -or -not (Test-Path -LiteralPath $OutputSave -PathType Leaf)){return $false}
    $target=(Join-Path (Split-Path -Parent $OutputSave) $saveName).Replace('\','/')
    $comparison=if($IsWindows){[StringComparison]::OrdinalIgnoreCase}else{[StringComparison]::Ordinal}
    $started=$false
    foreach($entry in [regex]::Matches($text.Substring($state.offset),'(?m)^[ \t]*[0-9]+\.[0-9]+ Info AppManager(?:States)?\.cpp:[0-9]+: (Saving game as [^\r\n]+|Saving finished)\r?$')){
      $event=$entry.Groups[1].Value.Replace('\','/')
      if($started -and $event -ceq 'Saving finished'){return $true}
      $started=$event.Equals('Saving game as '+$target,$comparison)
    }
    return $false
  }.GetNewClosure()
  $activation=Start-MIRLibraryActivation -LibraryDirectory $library -EngineDataDirectory $engineData `
    -ProfilePath $profile -ArchiveHashes $ArchiveHashes -SettingsMode File -SettingsPath $settings `
    -SettingsSha256 $settingsHash -LibraryLock $lease
  try{
    Add-MIRNativeProbeLibraryActivation -Context $ctx -Activation $activation
    Assert-MIRLibraryLaunch -Activation $activation -FactorioBin $engine -Arguments $arguments -WriteStoragePolicy $ctx.policy
    $null=Invoke-MIRNativeProbeFactorioProcess -Context $ctx -FilePath $engine -Arguments $arguments `
      -TimeoutSeconds 180 -CompletionPredicate $done
  }finally{$null=Complete-MIRLibraryActivation -Activation $activation}
  return $log
}

function Assert-UpgradeLog([string]$Log,[string]$Save,[string]$ExpectedHash) {
  if(([string](Get-Content -LiteralPath $Log -Raw -Encoding utf8)).Contains($migrationFallbackMarker)){
    throw 'MIR used its playable fallback. Exact recovery could not verify the upgrade.'
  }
  $proof=Invoke-PreparationPython $reader @($Save,'--factorio-log',$Log)
  if($proof.save_sha256.ToUpperInvariant() -cne $ExpectedHash){throw 'The successor save changed during verification.'}
}

function Read-VerifiedSuccessor([string]$Save,[string]$Log,[string]$Version,[string]$HelperVersion) {
  $roster=Invoke-PreparationPython $reader @($Save,'--verify-prepared-save')
  if($roster.engine -cne $saved.engine -or $roster.mods.Count -ne $preparedRoster.mods.Count -or
     $roster.settings_sha256.ToUpperInvariant() -cne $settingsHash){throw 'The successor save has unexpected engine, roster or settings.'}
  foreach($name in $preparedRoster.mods.Keys){
    $expectedVersion=if($name -ceq 'more-infinite-research'){$Version}
      elseif($name -ceq 'mir-worker-storage-preparation'){$HelperVersion}else{$preparedRoster.mods[$name].version}
    if(-not $roster.mods.Contains($name) -or $roster.mods[$name].version -cne $expectedVersion){throw "The successor roster changed $name unexpectedly."}
    if($name -cnotin @('more-infinite-research','mir-worker-storage-preparation') -and
       $roster.mods[$name].data_checksum -ne $preparedRoster.mods[$name].data_checksum){throw "The successor changed the data checksum for $name."}
  }
  Assert-UpgradeLog $Log $Save ($roster.save_sha256.ToUpperInvariant())
  return $roster
}

$ownsLibraryLock=$null-eq$LibraryLock
$lockPath=Join-Path $library '.mir-library.lock'
if($ownsLibraryLock){$lease=[IO.File]::Open($lockPath,'OpenOrCreate','ReadWrite','None')}
else{$lease=$LibraryLock;Assert-MIRBorrowedLibraryLock -Lock $lease -LockPath $lockPath}
$installed=$null
$helperHash=''
$upgradeInstalled=$null
$upgradeHelperInstalled=$null
$upgradeHelperHash=''
$upgradeHash=''
$workingCreated=$false
$package=$null
$deliveryPackage=$null
$oldPhasePackage=$null
$oldPhaseSave=$null
$oldPhaseHash=$null
$bridgeLibraryCopies=@()
$bridgeDownloads=@()
$recoveryHandoffs=@()
$verified=$false
$libraryCleanupVerified=$false
$preparationReady=$false
try{
  Assert-MIRLibraryIdle
  [void][IO.Directory]::CreateDirectory($ctx.root)
  $originalStream=[IO.File]::OpenRead($original.FullName)
  try{
    # CreateNew claims the output before writing any settings or helper archive.
    $workingStream=[IO.File]::Open($working,'CreateNew','Write','None')
    $workingCreated=$true
    try{
      # A previous job may have released its working copy after admission.
      $workingName=[IO.Path]::GetFileName($working)
      $otherOutput=Get-ChildItem -LiteralPath $ctx.root -Force |
        Where-Object Name -CNE $workingName | Select-Object -First 1
      if($null-ne$otherOutput){throw '[mir-native-probe-exact-output-not-empty] Use a fresh preparation output directory.'}
      $originalStream.CopyTo($workingStream)
    }finally{$workingStream.Dispose()}
  }finally{$originalStream.Dispose()}
  $recovered=Invoke-PreparationPython $reader @($original.FullName,'--write-saved-startup',$settings)
  if($recovered.save_sha256.ToUpperInvariant() -cne $saveHash){throw 'The protected save changed before preparation.'}
  $settingsHash=$recovered.settings_sha256.ToUpperInvariant()
  $serverSettings=Get-Content -LiteralPath (Join-Path $engineData 'server-settings.example.json') -Raw |
    ConvertFrom-Json -AsHashtable
  $serverSettings.name='MIR local save preparation'
  $serverSettings.description=''
  $serverSettings.visibility=@{public=$false;lan=$false}
  foreach($field in @('username','password','token','game_password')){$serverSettings[$field]=''}
  $serverSettings.require_user_verification=$false
  $serverSettings.auto_pause=$true
  $serverSettings.autosave_interval=0
  $serverSettings.max_players=1
  [IO.File]::WriteAllText($server,($serverSettings | ConvertTo-Json -Depth 10),[Text.UTF8Encoding]::new($false))
  if($resumePrepared){
    $prepared=$working
    $preparedRoster=Invoke-PreparationPython $reader @($prepared,'--verify-prepared-save')
    if($preparedRoster.save_sha256.ToUpperInvariant() -cne $saveHash -or
       $preparedRoster.settings_sha256.ToUpperInvariant() -cne $settingsHash -or
       $settingsHash -ine $resumeRecord.startup_sha256){
      throw 'The prepared successor or its startup settings differ from the exact recovery receipt.'
    }
    $leaf=$resumeHelper.Name
    $deliveryPackage=@{archive=$resumeHelper.FullName;archive_sha256=$resumeRecord.archive_sha256.ToUpperInvariant()}
    $hashes[$leaf]=$deliveryPackage.archive_sha256
  }else{
    $buildArguments=@($original.FullName,'--verify-at-startup','--output-directory',$ctx.root)
    if($FixedCreditRemoval){$buildArguments+=@('--fixed-credit-removal')}
    $package=Invoke-PreparationPython $builder $buildArguments
    $helperHash=$package.archive_sha256.ToUpperInvariant()
    if($package.original_save_sha256.ToUpperInvariant() -cne $saveHash){throw 'The protected save changed during preparation.'}
    $leaf=Split-Path -Leaf $package.archive
    if($upgrade -and (Test-Path -LiteralPath (Join-Path $library $leaf))){throw 'The preparation helper filename is occupied; preserve the existing archive before retrying.'}
    if($q114 -and (Test-Path -LiteralPath (Join-Path $library 'mir-worker-storage-preparation_0.1.1.zip'))){
      throw 'The current-contract helper filename is occupied; preserve the existing archive before retrying.'
    }
    $helperPath=Join-Path $library $leaf
    $installed=Install-UpgradeArchive $package.archive $leaf $helperHash
    $hashes[$leaf]=$helperHash
    $sourceHelperVersion=if($FixedCreditRemoval){'0.1.2'}else{'0.1.0'}
    $rows+=,[pscustomobject]@{name='mir-worker-storage-preparation';version=$sourceHelperVersion;enabled=$true}
    $null=Invoke-PreparationServer $prepareDir $rows $hashes $prepared
    if((Get-MIRImmutableInputSha256 -Path $original.FullName) -cne $saveHash){throw 'The protected original changed.'}
    $preparedRoster=Invoke-PreparationPython $reader @($prepared,'--verify-prepared-save')
    if($preparedRoster.engine -cne $saved.engine -or $preparedRoster.mods.Count -ne $saved.mods.Count+1 `
        -or -not $preparedRoster.mods.Contains('mir-worker-storage-preparation') `
        -or $preparedRoster.mods['mir-worker-storage-preparation'].version -cne $sourceHelperVersion){
      throw 'The new save does not record the preparation helper.'
    }
    foreach($name in $saved.mods.Keys){
      if(-not $preparedRoster.mods.Contains($name) -or $preparedRoster.mods[$name].version -cne $saved.mods[$name].version `
          -or $preparedRoster.mods[$name].data_checksum -ne $saved.mods[$name].data_checksum){
        throw "The prepared save changed the predecessor configuration for $name."
      }
    }
    if($preparedRoster.settings_sha256.ToUpperInvariant() -cne $settingsHash){
      throw 'The prepared save changed the predecessor startup settings. Keep using the original save.'
    }
    $deliveryPackage=$package
    if(-not $FixedCreditRemoval -and ($legacy200 -or $q114)){
      $quotes=Join-Path $prepareDir 'script-output/mir-prepared-recipe-work.json'
      if(-not (Test-Path -LiteralPath $quotes -PathType Leaf)){
        throw 'The preparation run did not export recipe work. Keep the original save and retry preparation.'
      }
      $quoteArguments=@($original.FullName,'--factorio-log',(Join-Path $prepareDir 'factorio-current.log'),'--recipe-work',$quotes)
      if($q114){
        $oldPhasePackage=Invoke-PreparationPython $builder ($quoteArguments+@('--q114-phase','old','--output-directory',(Join-Path $ctx.root 'old-phase-helper')))
        if($oldPhasePackage.original_save_sha256.ToUpperInvariant() -cne $saveHash -or
           (Split-Path -Leaf $oldPhasePackage.archive) -cne 'mir-worker-storage-preparation_0.1.0.zip'){
          throw 'The old-contract helper does not identify the protected predecessor.'
        }
        $quoteArguments+=@('--q114-phase','current')
      }
      $deliveryPackage=Invoke-PreparationPython $builder ($quoteArguments+@('--output-directory',(Join-Path $ctx.root 'successor-helper')))
      if($deliveryPackage.original_save_sha256.ToUpperInvariant() -cne $saveHash){
        throw 'The original save changed before packaging the successor helper.'
      }
      if($q114 -and (Split-Path -Leaf $deliveryPackage.archive) -cne 'mir-worker-storage-preparation_0.1.1.zip'){
        throw 'The current-contract helper has an unexpected identity.'
      }
    }
  }
  $preparationReady=$true
  if($upgrade){
    if(-not $resumePrepared){
      # Both helpers use the same name. Only switch the archive installed here.
      if($null -eq $installed -or (Get-MIRImmutableInputSha256 -Path $installed) -cne $helperHash){throw 'The owned preparation helper changed before switching.'}
      Assert-MIRLibraryIdle
      Remove-Item -LiteralPath $installed -ErrorAction Stop
      $installed=$null
    }
    $firstHelper=if($q114){$oldPhasePackage}else{$deliveryPackage}
    $upgradeHelperHash=$firstHelper.archive_sha256.ToUpperInvariant()
    $upgradeHelperInstalled=Install-UpgradeArchive $firstHelper.archive $leaf $upgradeHelperHash
    if($null -eq $upgradeHelperInstalled -and -not $resumePrepared){throw 'The successor helper filename became occupied.'}
    $upgradeHash=$UpgradeArchiveSha256.ToUpperInvariant()
    $successorHashes=@{};foreach($key in $hashes.Keys){$successorHashes[$key]=$hashes[$key]}
    [void]$successorHashes.Remove("more-infinite-research_$mirVersion.zip")
    $successorHashes[$upgradeFile.Name]=$upgradeHash
    $successorHashes[$leaf]=$upgradeHelperHash
    $successorRows=@(New-UpgradeRoster $rows $upgradeVersion)
    $successor=Join-Path $ctx.root 'upgrade/saves/mir-upgraded.zip'
    $preparedHash=$preparedRoster.save_sha256.ToUpperInvariant()
    if((Get-MIRImmutableInputSha256 -Path $prepared) -cne $preparedHash){throw 'The prepared input changed before upgrading.'}
    $upgradeInput=$prepared
    $upgradeInputHash=$preparedHash
    $helperVersion='0.1.0'
    $requiredMarker=''
    foreach($stage in $recoveryStages){
      $bridgeName="more-infinite-research_$($stage.Version).zip"
      $download=Join-Path $ctx.root "recovery-archives/$bridgeName"
      $bridge=Get-RecoveryArchive $stage $bridgeName $download
      if($bridge.downloaded){$bridgeDownloads+=@{path=$bridge.path;hash=$stage.Sha256}}
      $installedBridge=Install-UpgradeArchive $bridge.path $bridgeName $stage.Sha256
      if($null-ne$installedBridge){$bridgeLibraryCopies+=@{path=$installedBridge;hash=$stage.Sha256}}
      $bridgeHashes=$successorHashes.Clone()
      [void]$bridgeHashes.Remove($upgradeFile.Name)
      $bridgeHashes[$bridgeName]=$stage.Sha256
      $bridgeRows=@(New-UpgradeRoster $rows $stage.Version)
      $bridgeDir=Join-Path $ctx.root "recovery-$($stage.Version)"
      $bridgeSave=Join-Path $bridgeDir 'saves/mir-recovered.zip'
      if((Get-MIRImmutableInputSha256 -Path $upgradeInput) -cne $upgradeInputHash){
        throw "The protected input changed before the $($stage.Version) recovery stage."
      }
      $bridgeLog=Invoke-UpgradeServer $bridgeDir $upgradeInput $bridgeSave $bridgeRows $bridgeHashes
      $bridgeRoster=Read-VerifiedSuccessor $bridgeSave $bridgeLog $stage.Version $helperVersion
      if((Get-MIRImmutableInputSha256 -Path $upgradeInput) -cne $upgradeInputHash){
        throw "The $($stage.Version) recovery stage changed its input save."
      }
      $bridgeSaveHash=$bridgeRoster.save_sha256.ToUpperInvariant()
      $recoveryHandoffs+=[ordered]@{version=$stage.Version;archive_sha256=$stage.Sha256;
        input_sha256=$upgradeInputHash;save=$bridgeSave;save_sha256=$bridgeSaveHash;startup_sha256=$settingsHash}
      $upgradeInput=$bridgeSave
      $upgradeInputHash=$bridgeSaveHash
    }
    $upgradeInstalled=Install-UpgradeArchive $upgradeFile.FullName $upgradeFile.Name $upgradeHash
    if($q114){
      $oldPhaseSave=Join-Path $ctx.root 'old-phase/saves/mir-old-phase.zip'
      $oldLog=Invoke-UpgradeServer (Join-Path $ctx.root 'old-phase') $prepared $oldPhaseSave $successorRows $successorHashes '[MIR BobTech preparation] Old-contract handoff verified and frozen.'
      $oldRoster=Read-VerifiedSuccessor $oldPhaseSave $oldLog $upgradeVersion $helperVersion
      $oldPhaseHash=$oldRoster.save_sha256.ToUpperInvariant()
      if((Get-MIRImmutableInputSha256 -Path $prepared) -cne $preparedHash){throw 'The prepared input changed in the old-contract phase.'}
      if($null -eq $upgradeHelperInstalled -or (Get-MIRImmutableInputSha256 -Path $upgradeHelperInstalled) -cne $upgradeHelperHash){
        throw 'The owned old-contract helper changed before switching.'
      }
      Assert-MIRLibraryIdle
      Remove-Item -LiteralPath $upgradeHelperInstalled -ErrorAction Stop
      $upgradeHelperInstalled=$null
      $currentLeaf=Split-Path -Leaf $deliveryPackage.archive
      if(Test-Path -LiteralPath (Join-Path $library $currentLeaf)){throw 'The current-contract helper filename is occupied.'}
      $upgradeHelperHash=$deliveryPackage.archive_sha256.ToUpperInvariant()
      $upgradeHelperInstalled=Install-UpgradeArchive $deliveryPackage.archive $currentLeaf $upgradeHelperHash
      if($null -eq $upgradeHelperInstalled){throw 'The current-contract helper filename became occupied.'}
      [void]$successorHashes.Remove($leaf)
      $successorHashes[$currentLeaf]=$upgradeHelperHash
      $helperVersion='0.1.1'
      $successorRows=@($successorRows | ForEach-Object {
        if($_.name -ceq 'mir-worker-storage-preparation') {[pscustomobject]@{name=$_.name;version=$helperVersion;enabled=$true}} else {$_}
      })
      $upgradeInput=$oldPhaseSave
      $upgradeInputHash=$oldPhaseHash
      $requiredMarker='[MIR BobTech preparation] Current-contract handoff verified.'
    }
    if((Get-MIRImmutableInputSha256 -Path $upgradeInput) -cne $upgradeInputHash){throw 'The verified input changed before the final upgrade.'}
    $upgradeLog=Invoke-UpgradeServer (Join-Path $ctx.root 'upgrade') $upgradeInput $successor $successorRows $successorHashes $requiredMarker
    $successorRoster=Read-VerifiedSuccessor $successor $upgradeLog $upgradeVersion $helperVersion
    $successorHash=$successorRoster.save_sha256.ToUpperInvariant()
    foreach($phase in @('cold1','cold2')){
      if((Get-MIRImmutableInputSha256 -Path $successor) -cne $successorHash){throw 'The successor save changed before cold loading.'}
      $coldLog=Invoke-UpgradeServer (Join-Path $ctx.root $phase) $successor '' $successorRows $successorHashes
      Assert-UpgradeLog $coldLog $successor $successorHash
    }
    if((Get-MIRImmutableInputSha256 -Path $prepared) -cne $preparedHash -or
       (Get-MIRImmutableInputSha256 -Path $original.FullName) -cne $saveHash){throw 'An input save changed during the upgrade.'}
    if((Get-MIRImmutableInputSha256 -Path $upgradeInput) -cne $upgradeInputHash){throw 'The verified input changed during the final upgrade.'}
  }
  if((Get-MIRImmutableInputSha256 -Path $deliveryPackage.archive) -cne $deliveryPackage.archive_sha256.ToUpperInvariant() -or
     (Get-MIRImmutableInputSha256 -Path $settings) -cne $settingsHash){throw 'The delivered helper or recovered settings changed before final verification.'}
  $verified=$true
}finally{
  try{
    $cleanupErrors=[Collections.Generic.List[string]]::new()
    $ownedArchives=@(@{path=$installed;hash=$helperHash},@{path=$upgradeHelperInstalled;hash=$upgradeHelperHash},
        @{path=$upgradeInstalled;hash=$upgradeHash})+$bridgeLibraryCopies
    foreach($owned in $ownedArchives) {
      if($null-eq$owned.path){continue}
      try{
        if((Get-MIRImmutableInputSha256 -Path $owned.path) -cne $owned.hash){throw "Owned archive changed before cleanup: $($owned.path)"}
        Remove-Item -LiteralPath $owned.path -ErrorAction Stop
      }catch{$cleanupErrors.Add($_.Exception.Message)}
    }
    if($cleanupErrors.Count){throw ($cleanupErrors -join [Environment]::NewLine)}
    $libraryCleanupVerified=$true
  }finally{
    try{if($ownsLibraryLock){$lease.Dispose()}}catch{$libraryCleanupVerified=$false;throw}finally{
      try{
        if($workingCreated){Remove-Item -LiteralPath $working -ErrorAction Stop}
      }finally{
        $stagedCleanup=@($bridgeDownloads)
        $retireQ114=$verified -and $libraryCleanupVerified
        if($null-ne$package -and (-not $verified -or $deliveryPackage.archive -cne $package.archive) -and
           (-not $q114 -or $retireQ114)){
          $stagedCleanup+=@{path=$package.archive;hash=$helperHash}
        }
        if(-not $q114 -and -not $preparationReady -and $null-ne$package -and $null-ne$deliveryPackage -and
           $deliveryPackage.archive -cne $package.archive){
          $stagedCleanup+=@{path=$deliveryPackage.archive;hash=$deliveryPackage.archive_sha256.ToUpperInvariant()}
        }
        # On an adverse BobTech phase or unsuccessful library closeout, retain
        # each unique save/helper and its logs. Verification alone is not delivery.
        if($q114 -and $retireQ114){
          $stagedCleanup+=@{path=$oldPhasePackage.archive;hash=$oldPhasePackage.archive_sha256.ToUpperInvariant()}
          $stagedCleanup+=@{path=$oldPhaseSave;hash=$oldPhaseHash}
        }
        $stagedErrors=[Collections.Generic.List[string]]::new()
        foreach($owned in $stagedCleanup){
          try{
            if((Get-MIRImmutableInputSha256 -Path $owned.path) -cne $owned.hash){throw "Owned staged input changed before cleanup: $($owned.path)"}
            Remove-Item -LiteralPath $owned.path -ErrorAction Stop
          }catch{$stagedErrors.Add($_.Exception.Message)}
        }
        if($stagedErrors.Count){throw ($stagedErrors -join [Environment]::NewLine)}
      }
    }
  }
}
$retainedPrepared=if($resumePrepared){$original.FullName}else{$prepared}
$receipt=[ordered]@{kind='MIRLegacyPreparationResultV1';status='prepared';original_sha256=$saveHash;
  archive=$deliveryPackage.archive;archive_sha256=$deliveryPackage.archive_sha256.ToUpperInvariant();prepared_save=$retainedPrepared;
  prepared_sha256=$preparedRoster.save_sha256.ToUpperInvariant();startup_settings=$settings;startup_sha256=$settingsHash}
if($upgrade){$receipt.status='upgraded';$receipt['successor_save']=$successor;$receipt['successor_sha256']=$successorHash;$receipt['candidate_sha256']=$upgradeHash;$receipt['cold_loads']=2}
if($recoveryHandoffs.Count){$receipt['recovery_handoffs']=$recoveryHandoffs}
if($q114){$receipt['q114_phases']=@('old','current');$receipt['old_phase_sha256']=$oldPhaseHash}
if($FixedCreditRemoval){$receipt['purpose']='fixed-credit-empty-removal'}
Write-MIRNativeProbeResult -Context $ctx -Record $receipt
$receipt | ConvertTo-Json -Compress
