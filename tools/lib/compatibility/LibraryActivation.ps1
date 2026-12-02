# Serial activation over the existing archive library. No archive staging.
. (Join-Path $PSScriptRoot 'ModPortal.ps1')
. (Join-Path $PSScriptRoot '../validation/ImmutableInputStaging.ps1')

function Assert-MIRLibraryPath {
  param([string]$Path)
  $item=Get-Item -LiteralPath $Path -Force -ErrorAction Stop
  while($null -ne $item){
    if($item.Attributes -band [IO.FileAttributes]::ReparsePoint){throw "[mir-library-reparse] $Path"}
    $item=if($item -is [IO.DirectoryInfo]){$item.Parent}else{$item.Directory}
  }
}

function Assert-MIRLibraryIdle {
  param([ValidateRange(0,5000)][int]$WaitMilliseconds=0)
  # Conservatively refuse even a personal client whose command line is unknown.
  # A stopped process tree can remain enumerable briefly after its root exits.
  # Restoration may wait under the library lock; this never terminates a client.
  $timer=[Diagnostics.Stopwatch]::StartNew()
  do {
    $observed=@(Get-Process -Name factorio -ErrorAction SilentlyContinue)
    $busy=$observed.Count -gt 0
    foreach($process in $observed){if($process -is [IDisposable]){$process.Dispose()}}
    if(-not $busy){return}
    if($timer.ElapsedMilliseconds-ge$WaitMilliseconds){throw '[mir-library-factorio-active] Wait for the existing client to exit.'}
    Start-Sleep -Milliseconds ([int][Math]::Max(1,[Math]::Min(100,($WaitMilliseconds-$timer.ElapsedMilliseconds))))
  } while($true)
}

function Test-MIRLibraryModName {
  param([AllowNull()][string]$Name)
  # Factorio permits names (including spaces) beyond the Portal's narrower
  # alphabet. Validate the local filename boundary, not a Portal-only rule.
  return (-not [string]::IsNullOrWhiteSpace($Name) -and $Name.Length -le 100 -and
    $Name -ceq $Name.Trim() -and $Name -notmatch '[\\/:*?"<>|\x00-\x1f]')
}

function Read-MIRLibraryControl {
  param([string]$Path)
  if(-not(Test-Path -LiteralPath $Path)){return [ordered]@{exists=$false;bytes='';sha256=''}}
  Assert-MIRLibraryPath $Path
  if((Get-Item -LiteralPath $Path).PSIsContainer -or (Get-Item -LiteralPath $Path).Length -gt 4MB){throw "[mir-library-control-size] $Path"}
  $bytes=[IO.File]::ReadAllBytes($Path)
  return [ordered]@{exists=$true;bytes=[Convert]::ToBase64String($bytes);sha256=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($bytes))}
}

function Write-MIRLibraryControl {
  param([string]$Path,[byte[]]$Bytes,[switch]$Absent)
  if(Test-Path -LiteralPath $Path){Assert-MIRLibraryPath $Path}
  if($Absent){[IO.File]::Delete($Path);return}
  # Replace the small file atomically; never modify an old hard-linked inode.
  $temp=$Path+'.mir-new'
  if(Test-Path -LiteralPath $temp){Assert-MIRLibraryPath $temp;[IO.File]::Delete($temp)}
  $stream=[IO.File]::Open($temp,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
  try{$stream.Write($Bytes);$stream.Flush($true)}finally{$stream.Dispose()}
  [IO.File]::Move($temp,$Path,$true)
}

function Restore-MIRLibraryControls {
  param([string]$LibraryDirectory,$Journal)
  if($Journal.kind -cne 'MIRDirectLibraryActivationV1' -or $Journal.library -cne $LibraryDirectory){throw '[mir-library-recovery-identity]'}
  # Validate every backup before restoring controls or owned archive names.
  # Old V1 journals did not own legacy JSON: leave that possibly foreign file
  # untouched unless its fixed optional row is present. Paths never come from
  # the journal. Restoration is repeatable if interrupted halfway through.
  $names=@('mod-list.json','mod-settings.dat')
  if($Journal.controls.Contains('mod-settings.json')){$names+='mod-settings.json'}
  $decoded=@{}
  foreach($name in $names){
    $row=$Journal.controls[$name]
    if($null -eq $row -or $row.exists -isnot [bool] -or $row.bytes -isnot [string] -or $row.sha256 -isnot [string]){throw '[mir-library-recovery-control]'}
    try{$bytes=[Convert]::FromBase64String($row.bytes)}catch{throw '[mir-library-recovery-control]'}
    if($bytes.Length -gt 4MB -or ($row.exists -and [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($bytes)) -cne $row.sha256) -or
      (-not $row.exists -and ($bytes.Length -ne 0 -or $row.sha256 -ne ''))){throw '[mir-library-recovery-hash]'}
    $decoded[$name]=$bytes
  }
  Restore-MIRLibraryOwnedArchiveVisibility -LibraryDirectory $LibraryDirectory -Journal $Journal
  foreach($name in $names){Write-MIRLibraryControl -Path (Join-Path $LibraryDirectory $name) -Bytes $decoded[$name] -Absent:(-not $Journal.controls[$name].exists)}
}

function Restore-MIRAbandonedLibraryActivation {
  param([string]$LibraryDirectory)
  # The caller owns the direct-library lock and has verified Factorio is idle.
  $journalPath=Join-Path $LibraryDirectory '.mir-active-profile.json'
  if(-not(Test-Path -LiteralPath $journalPath)){return}
  Assert-MIRLibraryPath $journalPath
  if((Get-Item -LiteralPath $journalPath -Force).Length -gt 12MB){throw '[mir-library-recovery-size]'}
  $old=Get-Content -LiteralPath $journalPath -Force -Raw|ConvertFrom-Json -AsHashtable -DateKind String
  $owner=Get-Process -Id ([int]$old.owner_pid) -ErrorAction SilentlyContinue
  if($null -ne $owner -and $owner.StartTime.ToUniversalTime().ToString('o') -ceq $old.owner_started_utc){throw '[mir-library-recovery-owner-alive]'}
  Restore-MIRLibraryControls -LibraryDirectory $LibraryDirectory -Journal $old
  [IO.File]::Delete($journalPath)
}

function Assert-MIRLibraryOwnedArchiveCheckout {
  param([string]$LibraryDirectory)
  $repo=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../..')).TrimEnd('\','/')
  $library=[IO.Path]::GetFullPath($LibraryDirectory)
  if(-not $library.StartsWith($repo+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)){
    throw '[mir-library-owned-version-checkout] Legacy MIR version selection requires a checkout-local flat library.'
  }
  Assert-MIRLibraryPath $library
}

function Restore-MIRLibraryOwnedArchiveVisibility {
  param([string]$LibraryDirectory,$Journal)
  # Journals written before the legacy version selector contain only controls.
  # Do not turn an absent member (or @($null)) into a phantom archive row.
  if(-not $Journal.Contains('owned_archive_visibility')){return}
  if($null-eq$Journal.owned_archive_visibility-or$Journal.owned_archive_visibility-isnot[array]){throw '[mir-library-owned-version-journal]'}
  $planned=@($Journal.owned_archive_visibility)
  if(-not $planned.Count){return}
  Assert-MIRLibraryOwnedArchiveCheckout $LibraryDirectory
  if($planned.Count-gt64){throw '[mir-library-owned-version-budget]'}
  $validated=@(foreach($row in $planned){
    if($row.original_name-cnotmatch '^(more-infinite-research|mir-fixture-[A-Za-z0-9._-]+)_[0-9]+[.][0-9]+[.][0-9]+[.]zip$'-or
      $row.hidden_name-cne($row.original_name+'.mir-hidden-'+$Journal.archive_visibility_id)-or
      $Journal.archive_visibility_id-cnotmatch '^[0-9a-f]{32}$'-or$row.sha256-cnotmatch '^[0-9A-F]{64}$'){
      throw '[mir-library-owned-version-journal]'
    }
    $original=Join-Path $LibraryDirectory $row.original_name
    $hidden=Join-Path $LibraryDirectory $row.hidden_name
    $hasOriginal=Test-Path -LiteralPath $original -PathType Leaf
    $hasHidden=Test-Path -LiteralPath $hidden -PathType Leaf
    if($hasOriginal-eq$hasHidden){throw '[mir-library-owned-version-recovery-ambiguous]'}
    $actual=if($hasOriginal){$original}else{$hidden}
    Assert-MIRLibraryPath $actual
    if((Get-MIRImmutableInputFileIdentity $actual)-cne$row.file_identity-or
      (Get-MIRImmutableInputSha256 $actual)-cne$row.sha256){throw '[mir-library-owned-version-recovery-identity]'}
    [pscustomobject]@{original=$original;hidden=$hidden;restore=$hasHidden}
  })
  if(@($planned|Group-Object original_name|Where-Object Count -GT 1).Count){throw '[mir-library-owned-version-journal]'}
  foreach($row in $validated){if($row.restore){[IO.File]::Move($row.hidden,$row.original,$false)}}
}

function Get-MIRLibraryInventory {
  param([string]$LibraryDirectory,[string]$EngineDataDirectory)
  Assert-MIRLibraryPath $LibraryDirectory
  Assert-MIRLibraryPath $EngineDataDirectory
  $files=@(Get-ChildItem -LiteralPath $LibraryDirectory -Force)
  if($files.Count -gt 4096 -or @($files|Where-Object PSIsContainer).Count){throw '[mir-library-not-flat] Only the flat archive library is supported.'}
  $rows=[Collections.Generic.List[object]]::new()
  foreach($file in @($files|Where-Object Extension -EQ '.zip')){
    Assert-MIRLibraryPath $file.FullName
    $zip=[IO.Compression.ZipFile]::OpenRead($file.FullName)
    try{
      $entries=@($zip.Entries|Where-Object FullName -Match '^[^/]+/info[.]json$')
      if($entries.Count -ne 1 -or $entries[0].Length -gt 64KB){throw "[mir-library-mod-metadata] $($file.Name)"}
      $reader=[IO.StreamReader]::new($entries[0].Open())
      try{$info=$reader.ReadToEnd()|ConvertFrom-Json -AsHashtable}finally{$reader.Dispose()}
    }finally{$zip.Dispose()}
    if(-not(Test-MIRLibraryModName $info.name) -or $info.version -cnotmatch '^\d+[.]\d+[.]\d+$' -or
      $file.Name -cne ($info.name+'_'+$info.version+'.zip')){throw "[mir-library-ambiguous-archive] $($file.Name)"}
    $rows.Add([pscustomobject]@{name=$info.name;version=$info.version;info=$info;path=$file.FullName;builtin=$false;identity=Get-MIRImmutableInputFileIdentity $file.FullName;sha256='';bytes=$file.Length})
  }
  foreach($directory in @(Get-ChildItem -LiteralPath $EngineDataDirectory -Directory)){
    $metadata=Join-Path $directory.FullName 'info.json'
    if($directory.Name -ceq 'core' -or -not(Test-Path -LiteralPath $metadata -PathType Leaf)){continue}
    Assert-MIRLibraryPath $metadata
    $info=Get-Content -LiteralPath $metadata -Raw|ConvertFrom-Json -AsHashtable
    $rows.Add([pscustomobject]@{name=$info.name;version=$info.version;info=$info;path=$metadata;builtin=$true;identity=Get-MIRImmutableInputFileIdentity $metadata;sha256='';bytes=(Get-Item -LiteralPath $metadata).Length})
  }
  if(@($rows|Group-Object name,version|Where-Object Count -GT 1).Count){throw '[mir-library-duplicate-mod-version]'}
  return $rows.ToArray()
}

function Assert-MIRLibraryDependencies {
  param([object[]]$Selected)
  $enabled=@{};foreach($row in $Selected){$enabled[$row.name]=$row}
  foreach($row in $Selected){
    $deps=if($row.info.ContainsKey('dependencies')){@($row.info.dependencies)}else{@('base')}
    foreach($text in $deps){
      $dep=ConvertFrom-MIRDependencyString -Dependency $text
      if($dep.kind -ceq 'incompatible'){
        if($enabled.ContainsKey($dep.name)){throw "[mir-library-incompatible] $($row.name): $text"};continue
      }
      if(-not $enabled.ContainsKey($dep.name)){
        if($dep.required){throw "[mir-library-dependency-missing] $($row.name): $text"};continue
      }
      $constraint=[regex]::Match($text,'\s+(>=|<=|=|>|<)\s*(\d+\.\d+(?:\.\d+)?)\s*$')
      if($constraint.Success){
        $expected=[version]$constraint.Groups[2].Value
        if($expected.Build -lt 0){$expected=[version]::new($expected.Major,$expected.Minor,0)}
        $compare=([version]$enabled[$dep.name].version).CompareTo($expected)
        $ok=switch($constraint.Groups[1].Value){'>='{$compare -ge 0};'<='{$compare -le 0};'='{$compare -eq 0};'>'{$compare -gt 0};'<'{$compare -lt 0}}
        if(-not $ok){throw "[mir-library-dependency-version] $($row.name): $text"}
      }elseif($text -match '[<>=]'){throw "[mir-library-dependency-syntax] $text"}
    }
  }
}

function Assert-MIRBorrowedLibraryLock {
  param([Parameter(Mandatory)][IO.FileStream]$Lock,[Parameter(Mandatory)][string]$LockPath)
  try{if($Lock.SafeFileHandle.IsClosed){throw '[mir-library-borrowed-lock-closed]'};$lockName=$Lock.Name}catch{throw '[mir-library-borrowed-lock-closed]'}
  if(-not$Lock.CanRead-or-not$Lock.CanWrite){throw '[mir-library-borrowed-lock-access]'}
  $comparison=if($IsWindows){[StringComparison]::OrdinalIgnoreCase}else{[StringComparison]::Ordinal}
  if(-not[string]::Equals([IO.Path]::GetFullPath($lockName),[IO.Path]::GetFullPath($LockPath),$comparison)){throw '[mir-library-borrowed-lock-path]'}
  $probe=$null
  try{$probe=[IO.File]::Open($LockPath,[IO.FileMode]::OpenOrCreate,[IO.FileAccess]::ReadWrite,[IO.FileShare]::ReadWrite)}catch [IO.IOException]{}
  finally{if($null-ne$probe){$probe.Dispose()}}
  if($null-ne$probe){throw '[mir-library-borrowed-lock-exclusive]'}
}

function Start-MIRLibraryActivation {
  [CmdletBinding()]
  param(
    [Parameter(Mandatory)][string]$LibraryDirectory,
    [Parameter(Mandatory)][string]$EngineDataDirectory,
    [Parameter(Mandatory)][string]$ProfilePath,
    [Parameter(Mandatory)][Collections.IDictionary]$ArchiveHashes,
    [ValidateSet('Defaults','File')][string]$SettingsMode='Defaults',
    [string]$SettingsPath='',[string]$SettingsSha256='',
    [string[]]$PrePinMIROwnedArchiveNames=@(),
    [string[]]$HideDisabledMIROwnedFixtureArchiveNames=@(),
    [AllowNull()][IO.FileStream]$LibraryLock=$null
  )
  if(-not(Test-Path -LiteralPath $LibraryDirectory -PathType Container)){
    throw "[mir-library-missing] Supply the exact selected archive library: $LibraryDirectory"
  }
  $library=(Resolve-Path -LiteralPath $LibraryDirectory).Path
  Assert-MIRLibraryPath $library
  Assert-MIRLibraryIdle
  $lockPath=Join-Path $library '.mir-library.lock'
  if(Test-Path -LiteralPath $lockPath){Assert-MIRLibraryPath $lockPath}
  $ownsLibraryLock=$null-eq$LibraryLock
  if($ownsLibraryLock){
    try{$lock=[IO.File]::Open($lockPath,[IO.FileMode]::OpenOrCreate,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)}catch{throw '[mir-library-busy] Another activation owns the library.'}
  }else{
    $lock=$LibraryLock
    Assert-MIRBorrowedLibraryLock -Lock $lock -LockPath $lockPath
  }
  $handles=[Collections.Generic.List[object]]::new();$journal=$null
  $journalPath=Join-Path $library '.mir-active-profile.json'
  try{
    Assert-MIRLibraryIdle
    Restore-MIRAbandonedLibraryActivation -LibraryDirectory $library
    $inventory=@(Get-MIRLibraryInventory -LibraryDirectory $library -EngineDataDirectory $EngineDataDirectory)
    $profile=Read-MIRLibraryControl $ProfilePath
    if(-not $profile.exists){throw '[mir-library-profile-missing]'}
    $definition=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($profile.bytes)).TrimStart([char]0xFEFF)|ConvertFrom-Json -AsHashtable
    if($definition.mods -isnot [array] -or @($definition.mods|Group-Object name|Where-Object Count -GT 1).Count){throw '[mir-library-profile-rows]'}
    foreach($row in $definition.mods){if($row.enabled -isnot [bool] -or -not(Test-MIRLibraryModName $row.name)){throw '[mir-library-profile-row]'}}
    $requested=@($definition.mods|Where-Object {$_.enabled -ceq $true})
    if(@($requested|Where-Object name -CEQ 'base').Count -ne 1){throw '[mir-library-base-required]'}
    $selected=[Collections.Generic.List[object]]::new()
    foreach($request in $requested){
      if($request.version -cnotmatch '^\d+[.]\d+[.]\d+$'){throw "[mir-library-version-required] $($request.name)"}
      $matches=@($inventory|Where-Object {$_.name -ceq $request.name -and $_.version -ceq $request.version})
      if($matches.Count -ne 1){throw "[mir-library-version-missing] $($request.name) $($request.version)"}
      $row=$matches[0]
      $handle=[IO.File]::Open($row.path,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read)
      $handles.Add($handle)
      $row.sha256=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($handle))
      $handle.Position=0
      if(-not $row.builtin){
        $name=[IO.Path]::GetFileName($row.path)
        if(-not $ArchiveHashes.Contains($name) -or $ArchiveHashes[$name] -cnotmatch '^[0-9A-F]{64}$'){throw "[mir-library-hash-required] $name"}
        if($row.sha256 -cne $ArchiveHashes[$name]){throw "[mir-library-hash-mismatch] $name"}
        $base=@($inventory|Where-Object {$_.builtin -and $_.name -ceq 'base'})
        $line=(([version]$base[0].version).ToString(2))
        if($row.info.factorio_version -cne $line -and -not($line -ceq '1.0' -and $row.info.factorio_version -ceq '0.18')){throw "[mir-library-engine-line] $name"}
      }
      $selected.Add($row)
    }
    if($ArchiveHashes.Count -ne @($selected|Where-Object {-not $_.builtin}).Count){throw '[mir-library-unused-hash]'}
    Assert-MIRLibraryDependencies -Selected $selected.ToArray()
    $visibilityId=[guid]::NewGuid().ToString('N')
    $visibility=@()
    # An empty conditional result from a caller binds as null in PowerShell.
    # Modern engines do not need the historical owned-name selector.  Older
    # engines also inspect disabled archive names, so a narrowly bounded
    # package fresh-load may hide its unselected owned fixture names in the
    # same durable transaction as an exact selected version.
    if($null-eq$PrePinMIROwnedArchiveNames){$PrePinMIROwnedArchiveNames=@()}
    if($null-eq$HideDisabledMIROwnedFixtureArchiveNames){$HideDisabledMIROwnedFixtureArchiveNames=@()}
    $ownedVisibilityNames=@($PrePinMIROwnedArchiveNames)+@($HideDisabledMIROwnedFixtureArchiveNames)
    if($ownedVisibilityNames.Count){
      Assert-MIRLibraryOwnedArchiveCheckout $library
      if(@($ownedVisibilityNames|Sort-Object -Unique).Count-ne$ownedVisibilityNames.Count){throw '[mir-library-owned-version-names]'}
      $base=@($selected|Where-Object {$_.builtin-and$_.name-ceq'base'})[0]
      if(([version]$base.version)-ge[version]'0.17.0'){throw '[mir-library-owned-version-engine]'}
      foreach($name in $PrePinMIROwnedArchiveNames){
        if($name-cne'more-infinite-research'-and$name-cnotmatch '^mir-fixture-[A-Za-z0-9._-]+$'){throw '[mir-library-owned-version-dependency-forbidden]'}
        $chosen=@($selected|Where-Object name -CEQ $name)
        if($chosen.Count-ne1-or$chosen[0].builtin){throw '[mir-library-owned-version-selection]'}
        foreach($other in @($inventory|Where-Object {$_.name-ceq$name-and$_.version-cne$chosen[0].version})){
          $filename=[IO.Path]::GetFileName($other.path)
          $hidden=$filename+'.mir-hidden-'+$visibilityId
          if(Test-Path -LiteralPath (Join-Path $library $hidden)){throw '[mir-library-owned-version-destination]'}
          $visibility+=@{original_name=$filename;hidden_name=$hidden;file_identity=$other.identity;sha256=Get-MIRImmutableInputSha256 $other.path}
        }
      }
      foreach($name in $HideDisabledMIROwnedFixtureArchiveNames){
        if($name-cnotmatch '^mir-fixture-[A-Za-z0-9._-]+$'){throw '[mir-library-owned-version-dependency-forbidden]'}
        if(@($selected|Where-Object name -CEQ $name).Count){throw '[mir-library-owned-version-disabled-selection]'}
        $hiddenRows=@($inventory|Where-Object {$_.name-ceq$name -and (-not $_.builtin)})
        if(-not $hiddenRows.Count){throw '[mir-library-owned-version-disabled-missing]'}
        foreach($other in $hiddenRows){
          $filename=[IO.Path]::GetFileName($other.path)
          $hidden=$filename+'.mir-hidden-'+$visibilityId
          if(Test-Path -LiteralPath (Join-Path $library $hidden)){throw '[mir-library-owned-version-destination]'}
          $visibility+=@{original_name=$filename;hidden_name=$hidden;file_identity=$other.identity;sha256=Get-MIRImmutableInputSha256 $other.path}
        }
      }
      if($visibility.Count-gt64){throw '[mir-library-owned-version-budget]'}
    }
    $settings=$null
    if($SettingsMode -ceq 'File'){
      $settings=Read-MIRLibraryControl $SettingsPath
      if(-not $settings.exists -or $settings.sha256 -cne $SettingsSha256){throw '[mir-library-settings-hash]'}
    }elseif($SettingsPath -or $SettingsSha256){throw '[mir-library-default-settings-conflict]'}
    $activeRows=@(foreach($name in @($inventory.name|Sort-Object -Unique)){
      $chosen=@($selected|Where-Object name -CEQ $name)
      if($chosen.Count){[ordered]@{name=$name;enabled=$true;version=$chosen[0].version}}else{[ordered]@{name=$name;enabled=$false}}
    })
    $activeBytes=[Text.UTF8Encoding]::new($false).GetBytes((@{mods=$activeRows}|ConvertTo-Json -Depth 8))
    $controls=@{};foreach($name in @('mod-list.json','mod-settings.dat','mod-settings.json')){$controls[$name]=Read-MIRLibraryControl (Join-Path $library $name)}
    $preparedJournal=[ordered]@{kind='MIRDirectLibraryActivationV1';library=$library;owner_pid=$PID;owner_started_utc=(Get-Process -Id $PID).StartTime.ToUniversalTime().ToString('o');controls=$controls;archive_visibility_id=$visibilityId;owned_archive_visibility=$visibility}
    $journalBytes=[Text.UTF8Encoding]::new($false).GetBytes(($preparedJournal|ConvertTo-Json -Depth 8))
    # Three individually valid backups must still fit the existing recovery
    # reader's aggregate bound. Refuse before assigning a live transaction.
    if($journalBytes.Length-gt12MB){throw '[mir-library-recovery-size]'}
    $journal=$preparedJournal
    Write-MIRLibraryControl -Path $journalPath -Bytes $journalBytes
    foreach($row in $visibility){[IO.File]::Move((Join-Path $library $row.original_name),(Join-Path $library $row.hidden_name),$false)}
    if($visibility.Count){$inventory=@(Get-MIRLibraryInventory -LibraryDirectory $library -EngineDataDirectory $EngineDataDirectory)}
    Write-MIRLibraryControl -Path (Join-Path $library 'mod-list.json') -Bytes $activeBytes
    # Prevent legacy JSON fallback in Defaults and in the existing binary File
    # mode. File still pins only mod-settings.dat; this adds no legacy File API.
    Write-MIRLibraryControl -Path (Join-Path $library 'mod-settings.json') -Absent
    if($null -eq $settings){Write-MIRLibraryControl -Path (Join-Path $library 'mod-settings.dat') -Absent}else{Write-MIRLibraryControl -Path (Join-Path $library 'mod-settings.dat') -Bytes ([Convert]::FromBase64String($settings.bytes))}
    return [pscustomobject]@{library=$library;engine_data=(Resolve-Path -LiteralPath $EngineDataDirectory).Path;lock=$lock;owns_library_lock=$ownsLibraryLock;handles=$handles;journal=$journal;selected=$selected.ToArray();inventory=$inventory;mod_list_bytes=$activeBytes;profile_sha256=$profile.sha256;closed=$false}
  }catch{
    if($null -ne $journal){try{Assert-MIRLibraryIdle;Restore-MIRLibraryControls -LibraryDirectory $library -Journal $journal;[IO.File]::Delete($journalPath)}catch{Write-Warning 'Library controls require recovery; the durable journal was retained.'}}
    foreach($handle in $handles){$handle.Dispose()};if($ownsLibraryLock){$lock.Dispose()};throw
  }
}

function Start-MIRPackageLibraryActivation {
  param(
    [Parameter(Mandatory)][string]$LibraryDirectory,
    [Parameter(Mandatory)][string]$EngineDataDirectory,
    [Parameter(Mandatory)][string]$ProfilePath,
    [Parameter(Mandatory)][string]$Version,
    [Parameter(Mandatory)][string]$CandidateSha256,
    [switch]$EnableSpaceAge,
    [switch]$HideDisabledOwnedFixtureArchives
  )
  # A package smoke uses the same library transaction as progression/upgrade
  # consumers. Only this small selection document is generated for the run.
  . (Join-Path $PSScriptRoot '../validation/ResourceGovernor.ps1')
  $profile=Resolve-MIR441RecoveryScratchPath -Path $ProfilePath
  $inventory=@(Get-MIRLibraryInventory -LibraryDirectory $LibraryDirectory -EngineDataDirectory $EngineDataDirectory)
  $disabledFixtures=@()
  if($HideDisabledOwnedFixtureArchives){
    $base=@($inventory|Where-Object {$_.builtin-and$_.name-ceq'base'})
    if($base.Count-ne1){throw '[mir-package-library-disabled-fixture-engine]'}
    $baseVersion=[version]$base[0].version
    if($baseVersion.Major-ne0-or$baseVersion.Minor-ne13){throw '[mir-package-library-disabled-fixture-engine]'}
    $disabledFixtures=@($inventory|Where-Object {(-not $_.builtin) -and $_.name -match '^mir-fixture-[A-Za-z0-9._-]+$'}|ForEach-Object name|Sort-Object -Unique)
  }
  $names=@('base');if($EnableSpaceAge){
    $names+=@('quality','elevated-rails','space-age')
    if(@($inventory|Where-Object {$_.builtin -and $_.name -ceq 'recycler'}).Count){$names+='recycler'}
  }
  $mods=@(foreach($name in $names){
    $rows=@($inventory|Where-Object {$_.builtin -and $_.name -ceq $name})
    if($rows.Count -ne 1){throw "[mir-package-library-builtin] $name"}
    @{name=$name;version=$rows[0].version;enabled=$true}
  })
  $mods+=@{name='more-infinite-research';version=$Version;enabled=$true}
  [IO.Directory]::CreateDirectory((Split-Path -Parent $profile))|Out-Null
  [IO.File]::WriteAllText($profile,(@{mods=$mods}|ConvertTo-Json -Depth 8),[Text.UTF8Encoding]::new($false))
  $activation=@{LibraryDirectory=$LibraryDirectory;EngineDataDirectory=$EngineDataDirectory;ProfilePath=$profile;ArchiveHashes=@{("more-infinite-research_$Version.zip")=$CandidateSha256}}
  if($HideDisabledOwnedFixtureArchives){
    $activation.PrePinMIROwnedArchiveNames=@('more-infinite-research')
    $activation.HideDisabledMIROwnedFixtureArchiveNames=$disabledFixtures
  }
  return Start-MIRLibraryActivation @activation
}

function Test-MIRLibraryJsonElementEquivalent {
  param([Parameter(Mandatory)][System.Text.Json.JsonElement]$Left,[Parameter(Mandatory)][System.Text.Json.JsonElement]$Right)
  if($Left.ValueKind-ne$Right.ValueKind){return $false}
  switch($Left.ValueKind){
    Object {
      $leftProperties=@($Left.EnumerateObject());$rightProperties=@($Right.EnumerateObject())
      if($leftProperties.Count-ne$rightProperties.Count){return $false}
      $leftValues=[Collections.Generic.Dictionary[string,System.Text.Json.JsonElement]]::new([StringComparer]::Ordinal)
      foreach($property in $leftProperties){if($leftValues.ContainsKey($property.Name)){return $false};$leftValues.Add($property.Name,$property.Value)}
      $rightNames=[Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
      foreach($property in $rightProperties){
        if(-not$rightNames.Add($property.Name)-or-not$leftValues.ContainsKey($property.Name)){return $false}
        if(-not(Test-MIRLibraryJsonElementEquivalent -Left $leftValues[$property.Name] -Right $property.Value)){return $false}
      }
      return $true
    }
    Array {
      if($Left.GetArrayLength()-ne$Right.GetArrayLength()){return $false}
      for($index=0;$index-lt$Left.GetArrayLength();$index++){if(-not(Test-MIRLibraryJsonElementEquivalent -Left $Left[$index] -Right $Right[$index])){return $false}}
      return $true
    }
    String {return [StringComparer]::Ordinal.Equals($Left.GetString(),$Right.GetString())}
    Number {return $Left.GetRawText()-ceq$Right.GetRawText()}
    True {return $true}
    False {return $true}
    Null {return $true}
    default {return $false}
  }
}

function Assert-MIRLibraryFixtureArchive {
  param([Parameter(Mandatory)][string]$Archive,[Parameter(Mandatory)][string]$SourceDirectory)
  Assert-MIRLibraryPath $SourceDirectory
  if(-not(Test-Path -LiteralPath $Archive -PathType Leaf)){throw "[mir-library-fixture-missing] Install the prepared fixture once: $Archive"}
  Assert-MIRLibraryPath $Archive
  $info=Get-Content -LiteralPath (Join-Path $SourceDirectory 'info.json') -Raw|ConvertFrom-Json
  $files=@(Get-ChildItem -LiteralPath $SourceDirectory -Recurse -File)
  $zip=[IO.Compression.ZipFile]::OpenRead($Archive)
  try{
    if($zip.Entries.Count-ne$files.Count){throw '[mir-library-fixture-membership]'}
    foreach($file in $files){
      Assert-MIRLibraryPath $file.FullName
      $relative=[IO.Path]::GetRelativePath($SourceDirectory,$file.FullName).Replace('\','/')
      $entry=$zip.GetEntry($info.name+'_'+$info.version+'/'+$relative)
      if($null-eq$entry){throw "[mir-library-fixture-member] $relative"}
      if($relative-ceq'info.json'){
        if($entry.Length-gt1048576-or$file.Length-gt1048576){throw "[mir-library-fixture-member] $relative"}
        $sourceStream=$null;$archiveStream=$null;$sourceDocument=$null;$archiveDocument=$null
        $metadataMatches=$false
        try{
          $sourceStream=[IO.File]::OpenRead($file.FullName);$archiveStream=$entry.Open()
          $sourceDocument=[System.Text.Json.JsonDocument]::Parse($sourceStream);$archiveDocument=[System.Text.Json.JsonDocument]::Parse($archiveStream)
          $metadataMatches=Test-MIRLibraryJsonElementEquivalent -Left $sourceDocument.RootElement -Right $archiveDocument.RootElement
        }catch{throw "[mir-library-fixture-json] $relative"}finally{
          if($null-ne$sourceDocument){$sourceDocument.Dispose()};if($null-ne$archiveDocument){$archiveDocument.Dispose()}
          if($null-ne$sourceStream){$sourceStream.Dispose()};if($null-ne$archiveStream){$archiveStream.Dispose()}
        }
        if(-not$metadataMatches){throw "[mir-library-fixture-metadata] $relative"}
        continue
      }
      if($entry.Length-ne$file.Length){throw "[mir-library-fixture-member] $relative"}
      $stream=$entry.Open()
      try{$hash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($stream))}finally{$stream.Dispose()}
      if($hash-cne(Get-MIRImmutableInputSha256 $file.FullName)){throw "[mir-library-fixture-source] $relative"}
    }
  }finally{$zip.Dispose()}
}

function Assert-MIRLibraryActivation {
  param([Parameter(Mandatory)]$Activation,[object[]]$OwnedProcesses=@())
  if($Activation.closed -or -not $Activation.lock.CanRead){throw '[mir-library-activation-closed]'}
  if($OwnedProcesses.Count){
    # A lifecycle stage may have a server and clients sharing one unchanged
    # selection. Every existing engine must be a still-owned direct child.
    $running=@(Get-Process -Name factorio -ErrorAction SilentlyContinue)
    if($running.Count-ne$OwnedProcesses.Count){throw '[mir-library-unowned-process]'}
    foreach($process in $running){
      $owned=@($OwnedProcesses|Where-Object Id -EQ $process.Id)
      $parent=Get-CimInstance Win32_Process -Filter "ProcessId=$($process.Id)"
      if($owned.Count-ne1-or$owned[0].HasExited-or$owned[0].StartTime-ne$process.StartTime-or$parent.ParentProcessId-ne$PID){throw '[mir-library-unowned-process]'}
    }
  }else{
    # Serial stages retain the lock while a completed engine disappears from
    # process enumeration. Never exempt or terminate an observable client.
    Assert-MIRLibraryIdle -WaitMilliseconds 3000
  }
  $current=@(Get-MIRLibraryInventory -LibraryDirectory $Activation.library -EngineDataDirectory $Activation.engine_data)
  $signature={param($rows) @($rows|Sort-Object path|ForEach-Object {$_.path+'|'+$_.identity+'|'+$_.version}) -join "`n"}
  if((& $signature $current) -cne (& $signature $Activation.inventory)){throw '[mir-library-inventory-changed]'}
  # Reassert the complete selection before each launch; keep settings produced
  # by a previous create/reload within this activation private to this run.
  if($OwnedProcesses.Count){
    # Do not rewrite shared controls while the server or another client lives.
    $control=Read-MIRLibraryControl (Join-Path $Activation.library 'mod-list.json')
    if(-not$control.exists){throw '[mir-library-live-selection]'}
    $actual=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($control.bytes)).TrimStart([char]0xFEFF)|ConvertFrom-Json
    $expected=[Text.Encoding]::UTF8.GetString($Activation.mod_list_bytes)|ConvertFrom-Json
    $selection={param($rows) @($rows|Sort-Object name|ForEach-Object {
      if($_.name -isnot [string] -or -not(Test-MIRLibraryModName $_.name) -or $_.enabled -isnot [bool]){throw '[mir-library-live-selection]'}
      $version=''
      if($_.enabled){
        $property=$_.PSObject.Properties['version']
        if($null-ne$property){
          if($property.Value -isnot [string] -or $property.Value -cnotmatch '^\d+[.]\d+[.]\d+$'){throw '[mir-library-live-selection]'}
          $version=$property.Value
        }else{
          # Normal native exit removes enabled version properties. Accept that
          # serialization only when it still resolves to the exact selection:
          # one numeric greatest version across the unchanged whole inventory.
          # Keep incompatible alternatives in this conservative comparison and
          # refuse numeric ties; never rewrite a live client's controls.
          $name=$_.name
          $available=@($current|Where-Object name -CEQ $name|Sort-Object {[version]$_.version} -Descending)
          if(-not$available.Count){throw '[mir-library-live-selection]'}
          $greatest=[version]$available[0].version
          if(@($available|Where-Object {([version]$_.version)-eq$greatest}).Count-ne1){throw '[mir-library-live-selection]'}
          $version=[string]$available[0].version
        }
      }
      $_.name+'|'+[string]$_.enabled+'|'+$version
    })-join "`n"}
    if((& $selection $actual.mods)-cne(& $selection $expected.mods)){throw '[mir-library-live-selection]'}
  }else{Write-MIRLibraryControl -Path (Join-Path $Activation.library 'mod-list.json') -Bytes $Activation.mod_list_bytes}
}

function Get-MIRLibraryLatestInvocationText {
  param([Parameter(Mandatory)][string]$Text)
  $starts=[regex]::Matches($Text,'(?m)^[ \t]*[0-9]+\.[0-9]+ [0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}; Factorio [0-9]+\.[0-9]+\.[0-9]+ ')
  if($starts.Count-eq0){throw '[mir-library-loaded-invocation] Native launch boundary is absent.'}
  return $Text.Substring($starts[$starts.Count-1].Index)
}

function Assert-MIRLibraryLoadedSelection {
  param([Parameter(Mandatory)]$Activation,[Parameter(Mandatory)][string]$LogPath,[switch]$LatestInvocation,[string]$ActiveModsObserver='',[ValidateSet('data-final-fixes.lua','control.lua')][string]$ActiveModsObserverScript='data-final-fixes.lua')
  $text=[IO.File]::ReadAllText($LogPath)
  if($LatestInvocation){
    $text=Get-MIRLibraryLatestInvocationText -Text $text
  }
  $matches=[regex]::Matches($text,'(?m)Loading mod (?:settings )?([^\r\n]+?) (\d+\.\d+\.\d+) \(')
  # Historical engines print numeric components without leading zeroes. The
  # archive selection above still requires the exact declared version string.
  $observed=@($matches|ForEach-Object {$_.Groups[1].Value+'@'+([version]$_.Groups[2].Value).ToString()}|Where-Object {$_ -notlike 'core@*'}|Sort-Object -Unique)
  $expected=@($Activation.selected|ForEach-Object {$_.name+'@'+([version]$_.version).ToString()}|Sort-Object -Unique)
  if($ActiveModsObserver){
    # Asset-only mods have no Lua-stage loading line. An explicitly selected,
    # hash-bound fixture may report Factorio's full mods table instead. Never
    # infer a missing version from filenames or ignore contradictory log rows.
    if(@($Activation.selected|Where-Object name -CEQ $ActiveModsObserver).Count-ne1){throw '[mir-library-loaded-observer] Observer is not selected.'}
    $pattern='(?m)^[ \t]*[0-9]+\.[0-9]+ Script @__'+[regex]::Escape($ActiveModsObserver)+'__/'+[regex]::Escape($ActiveModsObserverScript)+':[0-9]+: \[MIR_ACTIVE_MODS\] ([^\r\n]+)\r?$'
    $reports=[regex]::Matches($text,$pattern)
    if($reports.Count-ne1){throw '[mir-library-loaded-observation] Expected one complete native mod table.'}
    $rows=@($reports[0].Groups[1].Value.Split('|'))
    $complete=@(foreach($row in $rows){
      if($row -cnotmatch '^(.+)@(\d+\.\d+\.\d+)$'){throw '[mir-library-loaded-observation] Invalid mod identity.'}
      $Matches[1]+'@'+([version]$Matches[2]).ToString()
    })
    if(@($complete|Sort-Object -Unique).Count-ne$complete.Count -or @($observed|Where-Object {$_ -cnotin $expected}).Count){throw '[mir-library-loaded-selection] Duplicate or contradictory native identity.'}
    $observed=@($complete|Sort-Object)
  }
  if(($observed -join '|') -cne ($expected -join '|')){throw '[mir-library-loaded-selection] Actual mod names/versions differ from the profile.'}
  return $observed
}

function Get-MIRLibraryScriptNames {
  param([Parameter(Mandatory)]$Row)
  $names=@('settings.lua','settings-updates.lua','settings-final-fixes.lua','data.lua','data-updates.lua','data-final-fixes.lua','control.lua')
  if($Row.builtin){
    foreach($name in $names){
      $path=Join-Path (Split-Path -Parent $Row.path) $name
      try{$attributes=[IO.File]::GetAttributes($path)}
      catch [IO.FileNotFoundException]{continue}
      catch [IO.DirectoryNotFoundException]{continue}
      Assert-MIRLibraryPath $path
      if($attributes -band [IO.FileAttributes]::Directory){throw "[mir-library-script-shape] $($Row.name): $name"}
      $name
    }
    return
  }
  $zip=[IO.Compression.ZipFile]::OpenRead($Row.path)
  try{
    $metadata=@($zip.Entries|Where-Object FullName -Match '^[^/]+/info[.]json$')
    if($metadata.Count-ne1){throw "[mir-library-mod-metadata] $($Row.name)"}
    $prefix=$metadata[0].FullName.Substring(0,$metadata[0].FullName.Length-'info.json'.Length)
    foreach($name in $names){if($null-ne$zip.GetEntry($prefix+$name)){$name}}
  }finally{$zip.Dispose()}
}

function Assert-MIRLibraryObservationCoverage {
  param([Parameter(Mandatory)]$Activation,[string]$ActiveModsObserver='',
    [ValidateSet('data-final-fixes.lua','control.lua')][string]$ActiveModsObserverScript='data-final-fixes.lua')
  $hasObserver=-not [string]::IsNullOrWhiteSpace($ActiveModsObserver)
  if($hasObserver){
    $observers=@($Activation.selected|Where-Object name -CEQ $ActiveModsObserver)
    if($observers.Count-ne1-or$observers[0].builtin-or[string]$observers[0].sha256-cnotmatch'^[A-Fa-f0-9]{64}$'){
      throw '[mir-library-loaded-observer] A selected hash-bound archive observer is required.'
    }
  }
  $withoutLoadingScript=[Collections.Generic.List[string]]::new()
  foreach($row in $Activation.selected){
    $scripts=@(Get-MIRLibraryScriptNames -Row $row)
    if(@($scripts|Where-Object {$_-cne'control.lua'}).Count-eq0){$withoutLoadingScript.Add($row.name+'@'+$row.version)}
    if($hasObserver-and$row.name-ceq$ActiveModsObserver-and$ActiveModsObserverScript-cnotin$scripts){
      throw "[mir-library-loaded-observer-script] $ActiveModsObserver lacks $ActiveModsObserverScript"
    }
  }
  if($withoutLoadingScript.Count-and-not$hasObserver){
    throw "[mir-library-loaded-observer-required] Selected mods have no Lua-stage loading entry: $($withoutLoadingScript -join ', '); select a hash-bound active-mod observer."
  }
}

function Assert-MIRLibraryLaunch {
  param([Parameter(Mandatory)]$Activation,[string]$FactorioBin,[string[]]$Arguments,[object[]]$OwnedProcesses=@(),
    [switch]$RequireLoadedSelection,[string]$ActiveModsObserver='',
    [ValidateSet('data-final-fixes.lua','control.lua')][string]$ActiveModsObserverScript='data-final-fixes.lua',
    $WriteStoragePolicy=$null)
  . (Join-Path $PSScriptRoot '../validation/ResourceGovernor.ps1')
  foreach($arg in $Arguments){
    if($arg -match '^(?:--(?:sync-mods|apply-update|download|update-mods)(?:=|$)|--(?:config|mod-directory)=|-c$)'){throw '[mir-library-acquisition-or-ambiguous-argument]'}
  }
  foreach($flag in @('--config','--mod-directory')){
    $indices=@(0..($Arguments.Count-1)|Where-Object {$Arguments[$_] -ceq $flag})
    if($indices.Count -ne 1 -or $indices[0]+1 -ge $Arguments.Count){throw '[mir-library-launch-path-argument]'}
  }
  $mods=$Arguments[[Array]::IndexOf($Arguments,'--mod-directory')+1]
  if([IO.Path]::GetFullPath($mods) -cne $Activation.library){throw '[mir-library-launch-directory]'}
  $configArgument=$Arguments[[Array]::IndexOf($Arguments,'--config')+1]
  # The optional policy comes from the executing probe's admitted context.
  # Recheck each external write path against its exact live data-mount pin;
  # callers without that context retain the checkout-local launch boundary.
  $configPath=if($null -eq $WriteStoragePolicy){Resolve-MIR441RecoveryScratchPath -Path $configArgument}else{Resolve-MIR441ProcessOutputPath -Policy $WriteStoragePolicy -Path $configArgument}
  $config=[IO.File]::ReadAllText($configPath)
  foreach($entry in @('read-data','write-data')){
    $matches=[regex]::Matches($config,"(?m)^\s*$entry\s*=\s*(.+?)\s*$")
    if($matches.Count -ne 1){throw '[mir-library-launch-config]'}
    if($entry -ceq 'write-data'){
      $writePath=$matches[0].Groups[1].Value
      if($null -eq $WriteStoragePolicy){$null=Resolve-MIR441RecoveryScratchPath -Path $writePath}else{$null=Resolve-MIR441ProcessOutputPath -Policy $WriteStoragePolicy -Path $writePath}
    }
    elseif([IO.Path]::GetFullPath($matches[0].Groups[1].Value) -cne $Activation.engine_data){throw '[mir-library-launch-engine-data]'}
  }
  $engineData=Join-Path (Split-Path -Parent (Split-Path -Parent (Split-Path -Parent ([IO.Path]::GetFullPath($FactorioBin))))) 'data'
  if($engineData -cne $Activation.engine_data){throw '[mir-library-launch-engine]'}
  if($config -notmatch '(?m)^enable-new-mods=false\s*$'){throw '[mir-library-auto-enable]'}
  foreach($process in $OwnedProcesses){if([IO.Path]::GetFullPath($process.Path)-cne[IO.Path]::GetFullPath($FactorioBin)){throw '[mir-library-owned-engine]'}}
  Assert-MIRLibraryActivation -Activation $Activation -OwnedProcesses $OwnedProcesses
  if($RequireLoadedSelection-or-not[string]::IsNullOrWhiteSpace($ActiveModsObserver)){
    Assert-MIRLibraryObservationCoverage -Activation $Activation -ActiveModsObserver $ActiveModsObserver -ActiveModsObserverScript $ActiveModsObserverScript
  }
}

function Complete-MIRLibraryActivation {
  param([Parameter(Mandatory)]$Activation)
  if($Activation.closed){throw '[mir-library-activation-closed]'}
  $ownsLibraryLock=$true
  if($null-ne$Activation.PSObject.Properties['owns_library_lock']){
    if($Activation.owns_library_lock-isnot[bool]){throw '[mir-library-activation-lock-ownership]'}
    $ownsLibraryLock=[bool]$Activation.owns_library_lock
  }
  # Keep the lock and archive handles if an engine still uses this selection.
  Assert-MIRLibraryIdle -WaitMilliseconds 3000
  try{
    Restore-MIRLibraryControls -LibraryDirectory $Activation.library -Journal $Activation.journal
    [IO.File]::Delete((Join-Path $Activation.library '.mir-active-profile.json'))
    $hiddenCount=if($Activation.journal.Contains('owned_archive_visibility')){@($Activation.journal.owned_archive_visibility).Count}else{0}
    return [ordered]@{status='restored-direct-library-controls';profile_sha256=$Activation.profile_sha256;library_lock_released=$ownsLibraryLock;dependency_payload_bytes_copied=0;archive_links_created=0;archive_extractions=0;owned_archive_names_temporarily_hidden=$hiddenCount;selected=@($Activation.selected|Select-Object name,version,path,builtin,identity,sha256,bytes)}
  }finally{
    foreach($handle in $Activation.handles){$handle.Dispose()};if($ownsLibraryLock){$Activation.lock.Dispose()};$Activation.closed=$true
  }
}
