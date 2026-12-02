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
if($engineIdentity.base_version -cnotin @('2.0.77','2.1.24','2.1.25')){
  throw 'Use the exact Factorio 2.0.77, 2.1.24 or 2.1.25 installation that produced the protected save.'
}
$library=(Resolve-Path -LiteralPath $ArchiveLibrary).Path
$budget=[Math]::Ceiling((2 * $original.Length)/1MB)+64
if($budget -gt 8192){throw 'The protected save exceeds the preparation output bound.'}
$reader=Join-Path $repo 'tools/read_save_mod_checksums.py'
$builder=Join-Path $repo 'tools/build_worker_storage_preparation.py'
function Invoke-PreparationPython([string]$Script,[string[]]$Arguments) {
  $output=& $Python -B $Script @Arguments
  if($LASTEXITCODE-ne0){throw "The save or startup witness failed verification in $(Split-Path -Leaf $Script)."}
  ($output -join "`n") | ConvertFrom-Json -AsHashtable -ErrorAction Stop
}

$saved=Invoke-PreparationPython $reader @($original.FullName,'--list-saved-mods')
if($saved.engine -cne $engineIdentity.base_version -or $saved.save_sha256.ToUpperInvariant() -cne $saveHash `
    -or -not $saved.mods.Contains('more-infinite-research') -or $saved.mods.Contains('mir-worker-storage-preparation')){
  throw 'Use an untouched predecessor save and its exact Factorio installation.'
}
$mirVersion=$saved.mods['more-infinite-research'].version
$spaceExploration=$saved.engine -ceq '2.0.77'
if($spaceExploration){
  if($mirVersion -cne '4.7.20002' -or -not $saved.mods.Contains('space-exploration') -or $saved.mods['space-exploration'].version -cne '0.7.57'){
    throw 'Use an untouched MIR 4.7.20002 and Space Exploration 0.7.57 predecessor save.'
  }
}else{
  if($mirVersion -cne '4.7.21003' -or $saved.mods.Contains('space-exploration')){
    throw 'Use an untouched MIR 4.7.21003 Space Age predecessor save.'
  }
  foreach($name in @('base','elevated-rails','quality','recycler','space-age')){
    if(-not $saved.mods.Contains($name) -or $saved.mods[$name].version -cne $saved.engine){
      throw "The predecessor must include $name at Factorio $($saved.engine)."
    }
  }
}
$rows=@($saved.mods.GetEnumerator() | ForEach-Object {
  [pscustomobject]@{name=$_.Key;version=$_.Value.version;enabled=$true}
})
$hashes=Get-MIRDirectLibraryStartupArchiveHashes -LibraryDirectory $library -EngineDataDirectory $engineData `
  -BaseRows $rows -MirArchive $null

$ctx=New-MIRNativeProbeResourceContext -RepoRoot $repo -OutputRoot $OutputRoot -UseExactOutputRoot `
  -ExpectedPeakMemoryMiB 4096 -MaxNewOutputMiB $budget -LibraryRoot $library `
  -LinuxStoragePlanPath $LinuxStoragePlanPath -LinuxStoragePlanSha256 $LinuxStoragePlanSha256
$settings=Join-Path $ctx.root 'recovered-startup.dat'
$working=Join-Path $ctx.root 'protected-copy.zip'
$prepareDir=Join-Path $ctx.root 'prepare'
$prepared=Join-Path $prepareDir 'saves/mir-prepared.zip'
$server=Join-Path $ctx.root 'server.json'
$rconHelper=Join-Path $repo 'tools/lib/validation/LoopbackRcon.ps1'

function Invoke-PreparationServer([string]$Directory,[object[]]$Mods,[Collections.IDictionary]$ArchiveHashes,[string]$PreparedPath) {
  if((Get-MIRImmutableInputSha256 -Path $working) -cne $saveHash){throw 'The working copy changed before loading.'}
  [void][IO.Directory]::CreateDirectory($Directory)
  $profile=Join-Path $Directory 'profile.json'
  @{mods=$Mods;archive_sha256=$ArchiveHashes} | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $profile -Encoding utf8
  $config=Join-Path $Directory 'config.ini'
  New-MIRDirectLibraryStartupConfig -Path $config -EngineDataDirectory $engineData -WriteDataDirectory $Directory
  $log=Join-Path $Directory 'factorio-current.log'
  $udp=[Net.Sockets.UdpClient]::new([Net.IPEndPoint]::new([Net.IPAddress]::Loopback,0))
  try{$port=$udp.Client.LocalEndPoint.Port}finally{$udp.Dispose()}
  $tcp=[Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback,0)
  $tcp.Start()
  try{$rconPort=$tcp.LocalEndpoint.Port}finally{$tcp.Stop()}
  $password=[guid]::NewGuid().ToString('N')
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
  $state=@{sent=$false;saving=$false;saveOffset=0}
  $done={
    Set-StrictMode -Version Latest
    if(-not (Test-Path -LiteralPath $log -PathType Leaf)){return $false}
    # PowerShell reads with sharing enabled while Factorio keeps its log writer open.
    $text=[string](Get-Content -LiteralPath $log -Raw -Encoding utf8)
    if($text.Contains('Recipe productivity preparation unavailable')){throw 'MIR could not verify the old recipe history.'}
    if($text.Contains('The old mod selection or startup settings changed') -or
       $text.Contains('Worker preparation refused:') -or $text.Contains('Error while running event')){
      throw 'The predecessor rejected preparation. See the local Factorio log.'
    }
    if(-not $state.sent -and $text.Contains('Starting RCON interface')){
      $result=& $verification.python -B $verification.reader $verification.original --factorio-log $log --with-preparation
      if($LASTEXITCODE-ne0){throw 'The preparation process did not load the verified predecessor configuration.'}
      $proof=($result -join "`n") | ConvertFrom-Json -AsHashtable
      if($proof.save_sha256.ToUpperInvariant() -cne $verification.save_hash){throw 'The protected original changed before preparation.'}
      . $verification.rcon
      $null=Invoke-MIRLoopbackRconCommands -Port $rconPort -Password $password -Commands @('/mir-prepare-legacy-worker prepare')
      $state.sent=$true
      return $false
    }
    if($state.sent -and -not $state.saving -and $text.Contains('Worker research recorded.')){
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

$lease=[IO.File]::Open((Join-Path $library '.mir-library.lock'),'OpenOrCreate','ReadWrite','None')
$installed=$null
$workingCreated=$false
$package=$null
$deliveryPackage=$null
$verified=$false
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
  $package=Invoke-PreparationPython $builder @($original.FullName,'--verify-at-startup','--output-directory',$ctx.root)
  $helperHash=$package.archive_sha256.ToUpperInvariant()
  if($package.original_save_sha256.ToUpperInvariant() -cne $saveHash){throw 'The protected save changed during preparation.'}
  $leaf=Split-Path -Leaf $package.archive
  $helperPath=Join-Path $library $leaf
  if(-not (Test-Path -LiteralPath $helperPath)){
    # Validate bytes beside the destination before the library can see the ZIP.
    $temporary=$helperPath+'.'+[guid]::NewGuid().ToString('N')+'.tmp'
    $temporaryCreated=$false
    try{
      $source=[IO.File]::OpenRead($package.archive)
      try{
        $destination=[IO.File]::Open($temporary,'CreateNew','Write','None')
        $temporaryCreated=$true
        try{$source.CopyTo($destination);$destination.Flush($true)}finally{$destination.Dispose()}
      }finally{$source.Dispose()}
      if((Get-MIRImmutableInputSha256 -Path $temporary) -cne $helperHash){throw 'The staged preparation helper changed before installation.'}
      Assert-MIRLibraryIdle
      [IO.File]::Move($temporary,$helperPath,$false)
      $installed=$helperPath
      $temporaryCreated=$false
    }finally{
      if($temporaryCreated){[IO.File]::Delete($temporary)}
    }
  }elseif((Get-MIRImmutableInputSha256 -Path $helperPath) -cne $helperHash){
    throw 'A different preparation helper already occupies the archive filename.'
  }
  $hashes[$leaf]=$helperHash
  $rows+=,[pscustomobject]@{name='mir-worker-storage-preparation';version='0.1.0';enabled=$true}
  $null=Invoke-PreparationServer $prepareDir $rows $hashes $prepared
  if((Get-MIRImmutableInputSha256 -Path $original.FullName) -cne $saveHash){throw 'The protected original changed.'}
  $preparedRoster=Invoke-PreparationPython $reader @($prepared,'--verify-prepared-save')
  if($preparedRoster.engine -cne $saved.engine -or $preparedRoster.mods.Count -ne $saved.mods.Count+1 `
      -or -not $preparedRoster.mods.Contains('mir-worker-storage-preparation') `
      -or $preparedRoster.mods['mir-worker-storage-preparation'].version -cne '0.1.0'){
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
  if($spaceExploration){
    $quotes=Join-Path $prepareDir 'script-output/mir-prepared-recipe-work.json'
    if(-not (Test-Path -LiteralPath $quotes -PathType Leaf)){
      throw 'The preparation run did not export recipe work. Keep the original save and retry preparation.'
    }
    $deliveryPackage=Invoke-PreparationPython $builder @($original.FullName,'--factorio-log',
      (Join-Path $prepareDir 'factorio-current.log'),'--recipe-work',$quotes,'--output-directory',
      (Join-Path $ctx.root 'successor-helper'))
    if($deliveryPackage.original_save_sha256.ToUpperInvariant() -cne $saveHash){
      throw 'The original save changed before packaging the successor helper.'
    }
  }
  $verified=$true
}finally{
  try{
    if($null-ne$installed){
      if((Get-MIRImmutableInputSha256 -Path $installed) -cne $helperHash){throw 'The temporary helper changed before cleanup.'}
      Remove-Item -LiteralPath $installed -ErrorAction Stop
    }
  }finally{
    try{$lease.Dispose()}finally{
      try{
        if($workingCreated){Remove-Item -LiteralPath $working -ErrorAction Stop}
      }finally{
        if($null-ne$package -and (-not $verified -or $deliveryPackage.archive -cne $package.archive)){
          if((Get-MIRImmutableInputSha256 -Path $package.archive) -cne $helperHash){throw 'The staged helper changed before cleanup.'}
          Remove-Item -LiteralPath $package.archive -ErrorAction Stop
        }
        if(-not $verified -and $null-ne$deliveryPackage -and $deliveryPackage.archive -cne $package.archive){
          if((Get-MIRImmutableInputSha256 -Path $deliveryPackage.archive) -cne $deliveryPackage.archive_sha256.ToUpperInvariant()){
            throw 'The successor helper changed before cleanup.'
          }
          Remove-Item -LiteralPath $deliveryPackage.archive -ErrorAction Stop
        }
      }
    }
  }
}
$receipt=[ordered]@{kind='MIRLegacyPreparationResultV1';status='prepared';original_sha256=$saveHash;
  archive=$deliveryPackage.archive;archive_sha256=$deliveryPackage.archive_sha256.ToUpperInvariant();prepared_save=$prepared;
  prepared_sha256=$preparedRoster.save_sha256.ToUpperInvariant();startup_settings=$settings;startup_sha256=$settingsHash}
Write-MIRNativeProbeResult -Context $ctx -Record $receipt
$receipt | ConvertTo-Json -Compress
