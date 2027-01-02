# Disposable native scenarios share only the process/library custody host.
[CmdletBinding()]
param(
  [Parameter(Mandatory)][string]$ArchiveLibrary,
  [Parameter(Mandatory)][string]$FactorioBin,
  [Parameter(Mandatory)][string]$ProfilePath,
  [AllowEmptyCollection()][string[]]$FixtureSources=@(),
  [string]$ExpectedMIRArchiveSha256='',
  [string]$ActiveModsObserver='',
  [Parameter(Mandatory)][string]$CaseName,
  [Parameter(Mandatory)][string]$OutputRoot,
  [string]$LinuxStoragePlanPath='',
  [string]$LinuxStoragePlanSha256='',
  [string[]]$ConsumerMarkers=@(),
  [ValidateSet('load','configuration')][string]$ProductionConsumerStage='load',
  # Empty retains the F200/F210 runner byte path.  A selected reduced target
  # uses the compatible historical server/reload path below.
  [string]$HistoricalTarget='',
  [string]$HistoricalFixtureMetadataPath='',
  # A first-stable package loader check, not a historical gameplay fixture.
  [switch]$HistoricalLoadOnly,
  # A distinct predecessor -> MIR5 fixture protocol. It deliberately shares
  # the historical engine runner but not the fresh historical-native identity.
  [ValidateSet('','published','mir5')][string]$HistoricalTransitionStage='',
  [string]$HistoricalTransitionFixtureMetadataPath='',
  # The one fresh published F110 source leg for the F110 -> F200 engine hop.
  # It uses the F110 process path without becoming a historical fixture protocol.
  [switch]$F110PublishedCrossSource,
  # Direct protected4.7.3 F110 save to the current same-edition successor.
  [switch]$F110SameEditionSuccessor,
  # The one protected published MIR1 F110 save admitted directly to the
  # current F210 successor.  This stays on the normal modern runner path.
  [switch]$LandmarkMIR1F110F210Successor,
  # The MIR5 F100 -> F110 laser identity/effect-category boundary.
  [ValidateSet('','source','successor')][string]$F100F110LaserStage='',
  # Exact published4.7.3 F100 witness extension and its two forward endpoints.
  [ValidateSet('','source','bridge','f110','f210')][string]$PublishedF100ForwardStage='',
  [switch]$CreateOnly,
  # Active runtime seeds are earned by the selected fixture before the
  # benchmark loads the save.  This is deliberately narrower than CreateOnly:
  # agriculture must complete its two real labs before the pending planting
  # save exists, while repair must stop before its first post-load damage.
  [switch]$ActiveSeedOnly,
  [ValidateSet('','repair-stress','agriculture-scale')][string]$ActiveSeedKind='',
  [switch]$MIRAbsent,
  [string]$InputSavePath='',
  [string]$ExpectedInputSaveSha256='',
  [string]$SettingsPath='',
  [string]$SettingsSha256='',
  # The sealed 1.1.110 member is read before F210 activation.  It is a
  # distinct input from the F210-formatted settings file passed to Factorio.
  [string]$LandmarkMIR1SourceSettingsPath='',
  [string]$LandmarkMIR1SourceSettingsSha256='',
  # A narrowly scoped, post-witness native recovery preparation.  It loads
  # the fixture's completed save through the existing loopback RCON helper,
  # records an all-family recovery snapshot, and saves a distinct output.
  [switch]$NativeContinuationRecoveryPrepare,
  [ValidateRange(30,600)][int]$TimeoutSeconds=180,
  [ValidateRange(128,8192)][int]$ExpectedPeakMemoryMiB=512,
  [ValidateRange(16,128)][int]$MaxNewOutputMiB=128,
  [ValidateRange(0,60)][int]$AdmissionWaitSeconds=30,
  [switch]$Headless,
  [AllowNull()][IO.FileStream]$LibraryLock=$null,
  [string]$RepoRoot=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest

function Assert-Fixture([bool]$Condition,[string]$Message) {
  if(-not $Condition){throw "[mir5-native-fixture] $Message"}
}
function Get-FixtureSha([string]$Path) {
  (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToUpperInvariant()
}
function Get-StableAnchorSelection([Collections.IDictionary]$Profile,[string]$MIRSha,[string]$InputSave,[string]$InputSha,[int]$FixtureSourceCount,[bool]$ConflictingMode) {
  $targets=@{
    f100=@{line='1.0';engine='1.0.0';ccc='100';actor=1;engine_sha='E4BB738FA201F3199AB150F9D782C938643CFD7DC5252D56275A4569750D589B';source_sha='003AB89F9C669FB6F2E7AB897C93EEB56B07EC78E8494719AAE1B9B61695A2D4'}
    f110=@{line='1.1';engine='1.1.110';ccc='110';actor=3;engine_sha='5E92C6FED40EB6EB5CBA607CBFE40880F5314EF08837265A0C8CB266CE642104';source_sha='35BE59E13BDFDE395DA5B862303D9830F0A2F7268DD81F655DB7F4345622CFA6'}
    f200=@{line='2.0';engine='2.0.77';ccc='200';actor=5;engine_sha='09D06EE8543BE7363DD7B061A943D377121D7941E6D3552F32E341D13AFD80A3';source_sha='7271136FCA0F57265959DF027078A6E3EFFD6836A77938C65189CA9327DD611B'}
    f210=@{line='2.1';engine='2.1.26';ccc='210';actor=7;engine_sha='41DB83B32D0818EA8B6097566ADE48E86DD7248B7E4995D3EDDEF9AE1CB3927D';source_sha='CA7C588EB21A04B0915C5107FAE3F6A0303A75877AEC29072DE85383FF60C426'}
  }
  $target=[string]$Profile['target'];$role=[string]$Profile['stage']
  Assert-Fixture (-not $ConflictingMode -and $FixtureSourceCount -eq 1 -and $Profile['schema'] -eq 1 -and
    $Profile['kind'] -ceq 'stable-anchor-upgrade' -and $target -cin @('f100','f110','f200','f210') -and $role -cin @('source','successor')) 'stable anchor selection differs'
  $row=$targets[$target];$successor=$role -ceq 'successor'
  $anchor=$Profile['release_anchor']
  $sameActor=$anchor -is [Collections.IDictionary] -and $anchor['same_actor'] -eq $true
  if($sameActor){
    $fixtureName='mir-fixture-mir5-stable-anchor-upgrade';$fixtureVersion=[string]$anchor['fixture_version']
    $minorPaidMining=[string]$anchor['route'] -ceq 'minor-paid-mining'
    if($minorPaidMining){
      # The first 5.1 paid-work witness keeps the existing same-actor protocol
      # while pinning the public 5.0.64 F210 package and its 2.1.28 engine.
      # It is deliberately one direct mining-speed path, rather than a generic
      # future-minor selector.
      Assert-Fixture ($target -ceq 'f210') 'minor paid mining anchor target differs'
      $row=@{line='2.1';engine='2.1.28';engine_sha='2903BC4C02F4FE2E00098156B4C6BF63DEABD33B61768EB3ECA3239BED3ADA56';source_sha='1ED308D6D5A24D6F5DFCD492C610B4C9050B8C3CE757F7F94F921305D8DA3E7D'}
      $sourceVersion='5.0.21064';$successorVersion='5.1.21000'
      $projection='f210-5064-510'
    }else{
      Assert-Fixture ([string]$anchor['route'] -ceq '') 'same-actor stable anchor route differs'
      $sourceVersion='5.0.'+$row.ccc+'59';$successorVersion='5.0.'+$row.ccc+'60'
      $projection=$target+'-5960'
      $rolling65=@{
        f100=@{engine='1.0.0';engine_sha='99F1CE207A04296EF7D797E4A98AA98DDE4F02EE653C9DF736AC33A676FD4F70';
          source_sha='2C2B53920B6B391AF23442B1599AA8616B9C241B01D88383F19C39741D62DD6A';successor_shas=@('13807D7C03C4B629C997202855CB3B30D580E78CDD6FB1559476B846C623359A','09B4EF48086B00091931F09FCEDBB2F044FFC15D7BBA336ABEF83C9F5A3B4153');fixture='0.14.0'}
        f110=@{engine='1.1.110';engine_sha='B7B4B834FCA2E32AFA9D3476EB42CC09B02F1205BE97F688DC6FC6ACE7BA8FE1';
          source_sha='B78C97CACA2F039AAF33CE8A08AD6AD10B6BA5FD989B8217AC09EE516BF5944A';successor_shas=@('8CD59DAD686FA331F103F55C149413960F3AD3A7334268992939175AFDC52422','A68339FA3600CF5D0C53EB24A4010F9C08F6FDEA7B0ADDAEA4ACAA652EDF0448');fixture='0.15.0'}
        f200=@{engine='2.0.77';engine_sha='D3BCFCA4DBEE407D472013B745CE2445D34AF6F021AACC5753EE0DAC54B56B0B';
          source_sha='5FEF0EA01C97D89195517D0E0B7EC64DDAE36A809324F2D3D97823CF14657712';successor_shas=@('869D55B6A4A4CE7A82EA2736C4765F568B9A15DD4954106AFB145034C45366D8','FBF799314435AE0102BB0AA256A59FB3E72BC52B14A75B48613FC22C6C1C48A7');fixture='0.16.0'}
        f210=@{engine='2.1.28';engine_sha='2903BC4C02F4FE2E00098156B4C6BF63DEABD33B61768EB3ECA3239BED3ADA56';
          source_sha='3F193162F2F4F328E887012179DE5445AAEA9A385E6B27B26B4EAEAE8CCA629B';successor_shas=@('9C77481101D340CE613E27ECF4A945B73E4697C7EC659A4D0938AD825799D601','8728D8A784FDF335281B7B3CC390560116E8299D27E5EA657A3B145BE04DAAB8');fixture='0.17.0'}
      }[$target]
      $rollingSource='5.0.'+$row.ccc+'65';$rollingSuccessor='5.0.'+$row.ccc+'66'
      if($rolling65 -and [string]$anchor['origin_mir'] -ceq $rollingSource -and
          [string]$anchor['successor_mir'] -ceq $rollingSuccessor){
        $sourceVersion=$rollingSource;$successorVersion=$rollingSuccessor;$projection=$target+'-6566'
        $row.engine=$rolling65.engine;$row.engine_sha=$rolling65.engine_sha;$row.source_sha=$rolling65.source_sha
        Assert-Fixture ($fixtureVersion -ceq $rolling65.fixture -and
          [string]$anchor['successor_archive_sha256'] -cin $rolling65.successor_shas) "same-actor $target 5.0.65 to 5.0.66 archive or fixture differs"
      }
      $currentSource='5.0.'+$row.ccc+'66';$currentSuccessor='5.0.'+$row.ccc+'67'
      if([string]$anchor['origin_mir'] -ceq $currentSource -and
          [string]$anchor['successor_mir'] -ceq $currentSuccessor){
        $rolling66=@{
          f100=@{source_sha='09B4EF48086B00091931F09FCEDBB2F044FFC15D7BBA336ABEF83C9F5A3B4153';
            successor_sha='75CB5B0690323025DF46761950E009DB4708ED5B1BB3D769723419651E93019E';
            fixture='0.18.0';fixture_sha='4F41C460698DA602CD583F0ADB3626294009FA4175B1B1FC52C263C9486953B9'}
          f110=@{source_sha='A68339FA3600CF5D0C53EB24A4010F9C08F6FDEA7B0ADDAEA4ACAA652EDF0448';
            successor_sha='78424F3CC36EDF434894D46C44B171B3D0AAA0CF99FE586E8740645DB8CD3C13';
            fixture='0.19.0';fixture_sha='8243940003BE31F1C672BAB9483F43AA2219AA27BDD13A66A3C851B5DA1BCCEF'}
          f200=@{source_sha='FBF799314435AE0102BB0AA256A59FB3E72BC52B14A75B48613FC22C6C1C48A7';
            successor_sha='7CF9CDE7F6DF66E4FF8A335664A7B18E82FDCBB24561FE52AC5FA6E71E524476';
            fixture='0.20.0';fixture_sha='3CBDD9070D9A5BEC2B43929C48BBCA0CF8C37F53C6846B9C80F503F066F53F06'}
          f210=@{source_sha='8728D8A784FDF335281B7B3CC390560116E8299D27E5EA657A3B145BE04DAAB8';
            successor_sha='19B6FB5E6C7C4415D910131F922CDE781DBE8838D6FE5015AC347C4CAF9C0A6E';
            fixture='0.21.0';fixture_sha='2747833BD131E36811D2152D15AFBD5EB3F853BF456491CFE5854BD27E37C624'}
        }[$target]
        $sourceVersion=$currentSource;$successorVersion=$currentSuccessor;$projection=$target+'-6667'
        $row.engine=$rolling65.engine;$row.engine_sha=$rolling65.engine_sha;$row.source_sha=$rolling66.source_sha
        Assert-Fixture ($fixtureVersion -ceq $rolling66.fixture -and
          [string]$anchor['successor_archive_sha256'] -ceq $rolling66.successor_sha -and
          [string]$anchor['fixture_archive_sha256'] -ceq $rolling66.fixture_sha) "same-actor $target 5.0.66 to 5.0.67 archive or fixture differs"
      }
    }
    $mirVersion=if($successor){$successorVersion}else{$sourceVersion}
    # The rolling 5.0.59 -> 5.0.60 check also needs the stable 2.1.25
    # distribution. Keep the earlier 2.1.26 actor and its receipts intact.
    if($projection -ceq 'f210-5960' -and $Profile['engine'] -is [Collections.IDictionary] -and
        [string]$Profile.engine.version -ceq '2.1.25'){
      $row.engine='2.1.25'
      $row.engine_sha='63787C3E163C6CB78BA3886C2ED27C4605A357A02D18822C547110E16EFF2544'
      $projection='f210-5960-2125'
      Assert-Fixture ($fixtureVersion -ceq '0.13.0') 'same-actor stable 2.1.25 fixture version differs'
    }
    if($minorPaidMining){
      Assert-Fixture ($fixtureVersion -ceq '0.14.0') 'minor paid mining fixture version differs'
    }
    $fixtureArchive=$fixtureName+'_'+$fixtureVersion+'.zip';$mirArchive='more-infinite-research_'+$mirVersion+'.zip'
    Assert-Fixture ($Profile['factorio_line'] -ceq $row.line -and $Profile['settings_mode'] -ceq 'Defaults' -and
      $Profile['engine'] -is [Collections.IDictionary] -and [string]$Profile.engine.version -ceq $row.engine -and
      [string]$Profile.engine.sha256 -ceq $row.engine_sha -and $MIRSha -cmatch '^[A-Fa-f0-9]{64}$') 'same-actor stable anchor engine/settings differ'
    Assert-Fixture ((-not $successor -and -not $InputSave -and -not $InputSha) -or
      ($successor -and $InputSave -and $InputSha -cmatch '^[A-Fa-f0-9]{64}$')) 'same-actor stable anchor predecessor binding differs'
    Assert-Fixture ([string]$anchor['origin_mir'] -ceq $sourceVersion -and [string]$anchor['origin_archive_sha256'] -ceq $row.source_sha -and
      [string]$anchor['successor_mir'] -ceq $successorVersion -and [string]$anchor['successor_archive_sha256'] -cmatch '^[A-F0-9]{64}$' -and
      [string]$anchor['fixture_name'] -ceq $fixtureName -and $fixtureVersion -cmatch '^0[.]\d+[.]0$' -and
      [string]$anchor['fixture_archive_sha256'] -cmatch '^[A-F0-9]{64}$') 'same-actor stable anchor materialization differs'
    $expectedMIRSha=if($successor){[string]$anchor['successor_archive_sha256']}else{$row.source_sha}
    $wanted=@{base=$row.engine;'more-infinite-research'=$mirVersion;$fixtureName=$fixtureVersion}
    Assert-Fixture (@($Profile['mods']).Count -eq 3) 'same-actor stable anchor requires three exact selected mods'
    foreach($mod in $Profile.mods){
      Assert-Fixture ($wanted.ContainsKey($mod.name) -and $mod.enabled -eq $true -and $mod.version -ceq $wanted[$mod.name]) 'same-actor stable anchor mod roster differs'
      $wanted.Remove($mod.name)
    }
    $archives=$Profile['archive_sha256']
    Assert-Fixture ($wanted.Count -eq 0 -and $archives -is [Collections.IDictionary] -and $archives.Count -eq 2 -and
      [string]$archives[$mirArchive] -ceq $expectedMIRSha -and $MIRSha.ToUpperInvariant() -ceq $expectedMIRSha -and
      [string]$archives[$fixtureArchive] -ceq [string]$anchor['fixture_archive_sha256']) 'same-actor stable anchor archive authority differs'
    $route=if($minorPaidMining){'minor-paid-mining'}else{''}
    return [ordered]@{target=$target;role=$role;line=$row.line;engine=$row.engine;engine_sha256=$row.engine_sha;mir=$mirVersion;
      source_mir=$sourceVersion;successor_mir=$successorVersion;same_actor=$true;fixture_name=$fixtureName;fixture_version=$fixtureVersion;projection=$projection;
      fixture_archive_sha256=[string]$anchor['fixture_archive_sha256'];source_archive_sha256=$row.source_sha;
      successor_archive_sha256=[string]$anchor['successor_archive_sha256'];protected_input_sha256=$InputSha.ToUpperInvariant();legacy=$target -in @('f100','f110');route=$route}
  }
  Assert-Fixture ($Profile['factorio_line'] -ceq $row.line -and $Profile['settings_mode'] -ceq 'Defaults' -and
    $Profile['engine'] -is [Collections.IDictionary] -and $Profile.engine.version -ceq $row.engine -and
    $Profile.engine.sha256 -cmatch '^[A-F0-9]{64}$' -and $MIRSha -cmatch '^[A-Fa-f0-9]{64}$') 'stable anchor engine/settings differ'
  Assert-Fixture ((-not $successor -and -not $InputSave -and -not $InputSha) -or
    ($successor -and $InputSave -and $InputSha -cmatch '^[A-Fa-f0-9]{64}$')) 'stable anchor predecessor binding differs'
  $mirVersion='5.0.'+$row.ccc+$(if($successor){'59'}else{'58'})
  $fixtureName='mir-fixture-mir5-stable-anchor-upgrade';$fixtureVersion='0.'+($row.actor+[int]$successor)+'.0'
  $wanted=@{base=$row.engine;'more-infinite-research'=$mirVersion;$fixtureName=$fixtureVersion}
  Assert-Fixture (@($Profile['mods']).Count -eq 3) 'stable anchor requires three exact selected mods'
  foreach($mod in $Profile.mods){
    Assert-Fixture ($wanted.ContainsKey($mod.name) -and $mod.enabled -eq $true -and $mod.version -ceq $wanted[$mod.name]) 'stable anchor mod roster differs'
    $wanted.Remove($mod.name)
  }
  $archives=$Profile['archive_sha256'];$fixtureArchive=$fixtureName+'_'+$fixtureVersion+'.zip'
  Assert-Fixture ($wanted.Count -eq 0 -and $archives -is [Collections.IDictionary] -and $archives.Count -eq 2 -and
    $archives['more-infinite-research_'+$mirVersion+'.zip'] -ceq $MIRSha.ToUpperInvariant() -and
    $archives[$fixtureArchive] -cmatch '^[A-F0-9]{64}$') 'stable anchor archive authority differs'
  [ordered]@{target=$target;role=$role;line=$row.line;engine=$row.engine;mir=$mirVersion;same_actor=$false;fixture_name=$fixtureName;fixture_version=$fixtureVersion;legacy=$target -in @('f100','f110');protected_input_sha256=$InputSha.ToUpperInvariant()}
}
function Test-StableAnchorRelativePath([string]$Path) {
  return ($Path -cne '..' -and -not $Path.StartsWith('..'+[IO.Path]::DirectorySeparatorChar) -and
    $Path -cnotmatch '^[A-Za-z]:' -and -not $Path.StartsWith('\') -and -not $Path.StartsWith('/') -and
    -not [IO.Path]::IsPathRooted($Path) -and -not [IO.Path]::IsPathFullyQualified($Path))
}
function Assert-StableAnchorSameActorProjection([string]$Repo,$Fixture,$Selection) {
  if(-not $Selection.same_actor){return}
  $root=(Resolve-Path -LiteralPath $Repo).Path
  $source=(Resolve-Path -LiteralPath $Fixture.source).Path
  Assert-Fixture (Test-StableAnchorRelativePath ([IO.Path]::GetRelativePath($root,$source))) 'same-actor stable anchor projection leaves executing checkout'
  $canonical=Join-Path $root ('tests/fixtures/stable-anchor-upgrade/'+$Selection.projection)
  $members=[ordered]@{
    'info.json'=Join-Path $canonical 'info.json'
    'plan.lua'=Join-Path $canonical 'plan.lua'
    'control.lua'=Join-Path $root 'tests/fixtures/stable-anchor-upgrade/control.lua'
    'settings-updates.lua'=Join-Path $root 'tests/fixtures/stable-anchor-upgrade/settings-updates.lua'
    'data-final-fixes.lua'=Join-Path $root 'tests/fixtures/stable-anchor-upgrade/data-final-fixes.lua'
  }
  $actual=@(Get-ChildItem -LiteralPath $source -File -Force|ForEach-Object {$_.Name}|Sort-Object)
  Assert-Fixture (@(Get-ChildItem -LiteralPath $source -Directory -Force).Count -eq 0 -and $actual.Count -eq $members.Count -and (($actual -join "`n") -ceq (($members.Keys|Sort-Object) -join "`n"))) 'same-actor stable anchor projection membership differs'
  $head=(& git -C $root rev-parse HEAD).Trim()
  Assert-Fixture ($LASTEXITCODE -eq 0 -and $head -cmatch '^[0-9a-f]{40}$') 'same-actor stable anchor revision is unavailable'
  # Resolve the ordered member set in two Git processes. A missing member
  # or partial command result cannot be accepted as a successful projection.
  $names=@($members.Keys)
  $specs=foreach($name in $names){
    $expected=(Resolve-Path -LiteralPath $members[$name]).Path
    $head+':'+([IO.Path]::GetRelativePath($root,$expected)).Replace('\','/')
  }
  $paths=foreach($name in $names){Join-Path $source $name}
  $expectedBlobs=@(& git -C $root rev-parse @specs)
  Assert-Fixture ($LASTEXITCODE -eq 0 -and $expectedBlobs.Count -eq $names.Count) 'same-actor stable anchor canonical members unavailable'
  $historicalProjection=$Selection.projection -cin @('f100-5960','f110-5960','f200-5960','f210-5960','f210-5960-2125','f210-5064-510')
  $rollingProjection=$Selection.projection -cin @('f100-6566','f110-6566','f200-6566','f210-6566','f100-6667','f110-6667','f200-6667','f210-6667')
  if($historicalProjection -or $rollingProjection){
    # The reviewed cohorts share these settings and data members and pin their
    # own control. A later checkout can still verify all three exact blobs.
    $controlBlob=if($historicalProjection){'ebbf95e6c071df52f1e6fb2f027b1eabf0150a13'}else{'e33a2c04d84ddef37cb800fac0042493960bc1c3'}
    $expectedBlobs[[array]::IndexOf($names,'control.lua')]=$controlBlob
    $expectedBlobs[[array]::IndexOf($names,'settings-updates.lua')]='9dc102f2284be54351052d99ce5f7279cfd2985c'
    $expectedBlobs[[array]::IndexOf($names,'data-final-fixes.lua')]='51622a0917139d13c3a7a6d5eec12357e9885b78'
  }
  $actualBlobs=@(& git hash-object --no-filters -- @paths)
  Assert-Fixture ($LASTEXITCODE -eq 0 -and $actualBlobs.Count -eq $names.Count) 'same-actor stable anchor projected members unavailable'
  for($i=0;$i -lt $names.Count;$i++){
    Assert-Fixture ($expectedBlobs[$i] -cmatch '^[0-9a-f]{40}$' -and $actualBlobs[$i] -ceq $expectedBlobs[$i]) "same-actor stable anchor projected raw member differs: $($names[$i])"
  }
  $info=Get-Content -LiteralPath (Join-Path $source 'info.json') -Raw|ConvertFrom-Json -AsHashtable
  Assert-Fixture ([string]$info.name -ceq $Selection.fixture_name -and [string]$info.version -ceq $Selection.fixture_version -and
    [string]$info.factorio_version -ceq $Selection.line -and ((@($info.dependencies) -join "`n") -ceq (('base = '+$Selection.engine)+"`n(?) more-infinite-research"))) 'same-actor stable anchor projected metadata differs'
  $plan=Get-Content -LiteralPath (Join-Path $source 'plan.lua') -Raw
  foreach($literal in @(
    ('target="'+$Selection.target+'"'),('engine="'+$Selection.engine+'"'),('source_mir="'+$Selection.source_mir+'"'),
    ('successor_mir="'+$Selection.successor_mir+'"'),('source_archive_sha256="'+$Selection.source_archive_sha256+'"'),
    ('fixture="'+$Selection.fixture_name+'"'),('version="'+$Selection.fixture_version+'"'),'same_actor=true')){
    Assert-Fixture ($plan.Contains($literal)) "same-actor stable anchor plan differs: $literal"
  }
  if($Selection.route -ceq 'minor-paid-mining'){
    Assert-Fixture ($plan.Contains('minor_paid_mining=true')) 'minor paid mining anchor plan differs'
  }
  if($rollingProjection){Assert-Fixture ($plan.Contains('mir_only=true')) 'rolling stable anchor requires an MIR-only upgrade'}
}
function Assert-StableAnchorWitness($Witness,$Selection,[string]$Stage) {
  $successor=$Selection.role -ceq 'successor'
  $paid=[double]$Witness.partial_paid_units
  Assert-Fixture ($Witness.case -ceq 'stable-anchor-upgrade' -and $Witness.stage -ceq $Stage -and $Witness.target -ceq $Selection.target -and
    $Witness.role -ceq $Selection.role -and $Witness.mir -ceq $Selection.mir -and $Witness.fixture_version -ceq $Selection.fixture_version -and
    [int]$Witness.actual_source_completions -eq 1 -and [int]$Witness.actual_successor_completions -eq [int]$successor -and
    [bool]$Witness.source_readback_before_successor_lab -eq $successor -and [double]$Witness.source_paid_units -eq 8 -and
    $paid -ge 4 -and $paid -lt 16 -and [int]$Witness.level -eq $(if($successor){3}else{2}) -and
    [int]$Witness.next_price -eq $(if($successor){32}else{16}) -and [int]$Witness.startup_settings_checked -gt 0 -and
    [bool]$Witness.on_load_read_only -eq ($Stage -ceq 'reload')) 'stable anchor completion/paid identity differs'
  Assert-Fixture ([Math]::Abs([double]$Witness.successor_paid_units-$(if($successor){16-$paid}else{0})) -lt .000001 -and
    [Math]::Abs([double]$Witness.mining_bonus-[double]$Witness.mining_baseline-$(if($successor){.1}else{.05})) -lt .000001 -and
    [Math]::Abs([double]$Witness.foreign_saved_progress-.27) -lt .000001 -and $Witness.foreign_saved_progress_origin -ceq 'fixture-seeded' -and
    $Witness.foreign_enabled -eq $false -and $Witness.foreign_visible -eq $false -and $Witness.foreign_queue -ceq 'braking-force-1' -and
    [Math]::Abs([double]$Witness.foreign_queue_progress-.42) -lt .000001 -and
    $Witness.queue -ceq $(if($successor){'braking-force-1'}else{'recipe-prod-research_character_mining_speed-1,braking-force-1'}) -and
    [Math]::Abs([double]$Witness.current_progress-$(if($successor){0}else{$paid/16})) -lt .000001) 'stable anchor protected queue or foreign work differs'
  $representations=if($Selection.target -ceq 'f210'){@('count-excludes-stored','count-includes-stored')}else{@('tool-stack')}
  foreach($pack in 'military-science-pack','utility-science-pack'){
    Assert-Fixture ([Math]::Abs([double]$Witness.("first_"+$pack+"_remaining")-24) -lt .0001 -and
      [Math]::Abs([double]$Witness.("source_"+$pack+"_remaining")-(24-$paid)) -lt .0001 -and
      $Witness.("source_"+$pack+"_representation") -cin $representations) 'stable anchor source science differs'
    if($successor){
      Assert-Fixture ([Math]::Abs([double]$Witness.("successor_"+$pack+"_remaining")-(16+$paid)) -lt .0001 -and
        $Witness.("successor_"+$pack+"_representation") -cin $representations) 'stable anchor successor science differs'
    }
  }
}
function Read-LandmarkMIR1F110SourceSettings([string]$Repo,[string]$Path,[string]$Sha256) {
  Assert-Fixture ($Path -and $Sha256 -ceq '48C07B22C82A8A646F4CB1F42BE8BC181A9891D75BD5F55593EF0AF0C097F3F9') 'landmark source settings custody differs'
  $resolved=(Resolve-Path -LiteralPath $Path).Path
  Assert-Fixture ((Get-Item -LiteralPath $resolved -Force).Length -eq 292 -and (Get-FixtureSha $resolved) -ceq $Sha256) 'landmark source settings bytes differ'
  $python=Get-Command python3 -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
  if($null -eq $python){$python=Get-Command python -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1}
  Assert-Fixture ($null -ne $python) 'landmark source settings reader requires Python 3'
  $text=@(& $python.Source -B (Join-Path $Repo 'tools/read_mod_settings_dat.py') $resolved)
  Assert-Fixture ($LASTEXITCODE -eq 0) 'landmark source settings reader refused the sealed member'
  $decoded=($text -join [Environment]::NewLine)|ConvertFrom-Json -AsHashtable
  $startup=$decoded.startup
  Assert-Fixture ([string]$decoded.engine -ceq '1.1.110' -and $startup -is [Collections.IDictionary] -and $startup.Count -eq 3 -and [double]$startup['ips-cost-base-research_character_mining_speed'] -eq 8 -and [double]$startup['ips-cost-growth-research_character_mining_speed'] -eq 2 -and [double]$startup['ips-research-time-research_character_mining_speed'] -eq 1) 'landmark source settings terms differ'
  [ordered]@{path=$resolved;sha256=$Sha256;bytes=292;engine='1.1.110';base=8;growth=2;time=1}
}
function New-FixtureWorkingInputSave([string]$InputSave,[string]$ExpectedSha256,$Resources) {
  $source=(Resolve-Path -LiteralPath $InputSave).Path
  $expected=$ExpectedSha256.ToUpperInvariant()
  $sourceItem=Get-Item -LiteralPath $source -Force
  Assert-Fixture ($sourceItem -is [IO.FileInfo] -and $sourceItem.Length -gt 0 -and (Get-FixtureSha $source) -ceq $expected) 'protected input save changed before working-copy admission'
  $root=[IO.Path]::GetFullPath([string]$Resources.root)
  Assert-Fixture ((Test-Path -LiteralPath $root -PathType Container) -and -not (($sourceItem.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0)) 'working input save root or protected source differs'
  $working=[IO.Path]::GetFullPath((Join-Path $root 'input-save-working.zip'))
  $comparison=if($IsWindows){[StringComparison]::OrdinalIgnoreCase}else{[StringComparison]::Ordinal}
  Assert-Fixture ($working.StartsWith($root.TrimEnd([IO.Path]::DirectorySeparatorChar,[IO.Path]::AltDirectorySeparatorChar)+[IO.Path]::DirectorySeparatorChar,$comparison) -and -not (Test-Path -LiteralPath $working)) 'working input save path is not a fresh owned child'
  $remaining=Get-MIRNativeProbeRemainingOutputBytes -Context $Resources
  Assert-Fixture ([int64]$sourceItem.Length -lt [int64]$remaining) 'working input save exceeds the declared native output budget'
  $sourceStream=$null;$workingStream=$null;$created=$false;$copyFailure=$null
  try {
    $sourceStream=[IO.File]::Open($source,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read)
    $workingStream=[IO.File]::Open($working,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
    $created=$true
    $sourceStream.CopyTo($workingStream)
    $workingStream.Flush($true)
  } catch {
    $copyFailure=$_
  } finally {
    if($null -ne $workingStream){$workingStream.Dispose()}
    if($null -ne $sourceStream){$sourceStream.Dispose()}
  }
  if($null -ne $copyFailure){
    if($created -and (Test-Path -LiteralPath $working -PathType Leaf)){Remove-Item -LiteralPath $working -Force}
    throw $copyFailure
  }
  try {
    $workingItem=Get-Item -LiteralPath $working -Force
    Assert-Fixture ($workingItem -is [IO.FileInfo] -and $workingItem.Length -eq $sourceItem.Length -and (Get-FixtureSha $source) -ceq $expected -and (Get-FixtureSha $working) -ceq $expected) 'working input save byte verification differs'
    $null=Get-MIRNativeProbeRemainingOutputBytes -Context $Resources
    return [ordered]@{mode='copy';protected_path=$source;protected_sha256=$expected;protected_bytes=[int64]$sourceItem.Length;path=$working;sha256=$expected;bytes=[int64]$workingItem.Length}
  } catch {
    if(Test-Path -LiteralPath $working -PathType Leaf){Remove-Item -LiteralPath $working -Force}
    throw
  }
}
function Get-FixtureSettingsArguments([Collections.IDictionary]$ProfileDefinition,[string]$Path,[string]$Sha256,[bool]$RestrictedMode,[string]$InputSave,[string]$Case) {
  $mode=if($ProfileDefinition.Contains('settings_mode')){[string]$ProfileDefinition.settings_mode}else{'Defaults'}
  if(-not $Path -and -not $Sha256){
    # Retained Protected* labels describe source-save custody and keep the
    # existing Defaults activation arguments. File alone opts into this seam.
    Assert-Fixture ($mode -cne 'File') 'file settings require explicit path and hash'
    return @{SettingsMode='Defaults'}
  }
  $finiteSpeedSave = $Case -ceq 'native-research-speed-finite' -and $InputSave
  $paidLab = $ProfileDefinition['engine'] -is [Collections.IDictionary] -and (
    ($Case -ceq 'f210-rails-optin-lab-paid' -and $ProfileDefinition['engine']['version'] -ceq '2.1.24') -or
    ($Case -ceq 'native-owner-fallback-paid-transition' -and $ProfileDefinition['engine']['version'] -ceq '2.1.23'))
  # The prepared removal owns a protected original save and recovered startup
  # values. Defaults are not evidence of unchanged settings on this route.
  $fixedRemovalProtected = -not $RestrictedMode -and $InputSave -and $Case -ceq 'scripted-effects-space-age-removal' -and
    $ProfileDefinition['kind'] -ceq 'scripted-effects-space-age-removal-protected' -and $ProfileDefinition['schema'] -eq 1 -and
    $ProfileDefinition['target'] -ceq 'f200' -and $ProfileDefinition['factorio_line'] -ceq '2.0' -and
    $ProfileDefinition['engine'] -is [Collections.IDictionary] -and $ProfileDefinition['engine']['version'] -ceq '2.0.77'
  $landmarkMir1=@{
    f100=@{factorio_line='1.0';mir_version='1.8.9';settings_sha256='8AF41CF85508178523F96D375267FCF1188AE2ADC20D084676B942B270F62707';header='010000000000000000';archive_sha256='F9A7C245A12763362FB4A838FD9560C3AFE29FE0166E7E575617A26CB7F8B51A'}
    f110=@{factorio_line='1.1';mir_version='1.9.9';settings_sha256='48C07B22C82A8A646F4CB1F42BE8BC181A9891D75BD5F55593EF0AF0C097F3F9';header='010001006E00000000';archive_sha256='E250F85BE20DE647112F7D2F96209CEA00774AEE7DCADE262291F1123B2F6843'}
  }
  $landmarkTarget=[string]$ProfileDefinition.target
  $landmarkExpected=if($landmarkMir1.ContainsKey($landmarkTarget)){$landmarkMir1[$landmarkTarget]}else{$null}
  $landmarkSource=$null -ne $landmarkExpected -and $RestrictedMode -and $Case -ceq 'historical-transition' -and
    [string]$ProfileDefinition.kind -ceq 'landmark-mir1-source-stage' -and $ProfileDefinition.schema -eq 1 -and
    [string]$ProfileDefinition.factorio_line -ceq [string]$landmarkExpected.factorio_line -and
    [string]$ProfileDefinition.settings_sha256 -ceq [string]$landmarkExpected.settings_sha256 -and
    $ProfileDefinition.archive_sha256 -is [Collections.IDictionary] -and $ProfileDefinition.archive_sha256.Count -eq 1 -and
    [string]$ProfileDefinition.archive_sha256['more-infinite-research_'+$landmarkExpected.mir_version+'.zip'] -ceq [string]$landmarkExpected.archive_sha256
  $landmarkF110F210=$RestrictedMode -and $Case -ceq 'landmark-mir1-f110-f210-successor' -and
    [string]$ProfileDefinition.kind -ceq 'landmark-mir1-f110-f210-successor' -and $ProfileDefinition.schema -eq 1 -and
    [string]$ProfileDefinition.stage -ceq 'direct' -and [string]$ProfileDefinition.target -ceq 'f210' -and
    [string]$ProfileDefinition.factorio_line -ceq '2.1' -and
    $ProfileDefinition['engine'] -is [Collections.IDictionary] -and [string]$ProfileDefinition.engine.version -ceq '2.1.26' -and
    [string]$ProfileDefinition.settings_sha256 -ceq '3FC40AC0F02C27D936081864BBBFA685F5068E898D674CBFB632BB0F1A2D999A' -and
    $ProfileDefinition.archive_sha256 -is [Collections.IDictionary] -and
    [string]$ProfileDefinition.archive_sha256['more-infinite-research_5.0.21053.zip'] -ceq '8A4C6EE3E6C5EAB3F4AB41096B85D31D311F6080C9573372E6C72FC5885E3684'
  Assert-Fixture ((-not $RestrictedMode -and [string]$ProfileDefinition.target -ceq 'f210' -and ($finiteSpeedSave -or $paidLab)) -or $fixedRemovalProtected -or $landmarkSource -or $landmarkF110F210) 'file settings require an admitted fixture case'
  Assert-Fixture ($Path -and $Sha256 -cmatch '^[A-Fa-f0-9]{64}$' -and $mode -ceq 'File' -and $ProfileDefinition.Contains('settings_sha256') -and [string]$ProfileDefinition.settings_sha256 -ceq $Sha256.ToUpperInvariant()) 'file settings profile/path/hash declaration differs'
  $resolved=(Resolve-Path -LiteralPath $Path).Path
  Assert-Fixture ((Test-Path -LiteralPath $resolved -PathType Leaf) -and (Get-FixtureSha $resolved) -ceq $Sha256.ToUpperInvariant()) 'file settings hash differs'
  Assert-Fixture ((Get-Item -LiteralPath $resolved).Length -le 4MB) 'file settings exceed the control-file budget'
  $bytes=[IO.File]::ReadAllBytes($resolved)
  $expectedHeader=if($landmarkSource){[string]$landmarkExpected.header}elseif($landmarkF110F210){'020001001A00000000'}elseif($fixedRemovalProtected){'020000004D00000000'}else{'020001001700000000'}
  Assert-Fixture ($bytes.Length -ge 9 -and [Convert]::ToHexString($bytes[0..8]) -ceq $expectedHeader) 'file settings header differs'
  return @{SettingsMode='File';SettingsPath=$resolved;SettingsSha256=$Sha256.ToUpperInvariant()}
}
function Get-FixtureCreateArguments([string]$Seed,[string]$Case,[bool]$OnlyCreate) {
  $arguments=@('--create',$Seed)
  # Matched disposable workloads share a declared terrain seed. Active source
  # preparation also uses this path before its pending-work save is written.
  if(($OnlyCreate -and $Case -ceq 'library-paired-browser') -or $Case -cin @('repair-stress-active','agriculture-scale-active')) {
    $arguments+=@('--map-gen-seed','424242')
  }
  return $arguments
}
function Assert-DeclaredFixtureInputs([Collections.IDictionary]$ProfileDefinition,$EngineIdentity,[Collections.IDictionary]$ArchiveHashes) {
  Assert-MIRDirectLibraryStartupDeclaredInputs -ProfileDefinition $ProfileDefinition -EngineIdentity $EngineIdentity -ArchiveHashes $ArchiveHashes -ErrorPrefix 'mir5-native-fixture'
}
function Assert-FixtureLog([string]$Text) {
  Assert-Fixture (-not [regex]::IsMatch($Text,'(?im)^\s*\d+[.]\d+\s+Error\b|^Error while running event\b|\bException at tick\b|\bnon-recoverable error\b|^stack traceback:$')) 'fatal native diagnostic'
}
function Test-F110PublishedCrossSourceRelativePath([string]$Path) {
  return (
    $Path -cne '..' -and
    -not $Path.StartsWith('..'+[IO.Path]::DirectorySeparatorChar) -and
    $Path -cnotmatch '^[A-Za-z]:' -and
    -not $Path.StartsWith('\') -and
    -not $Path.StartsWith('/') -and
    -not [IO.Path]::IsPathRooted($Path) -and
    -not [IO.Path]::IsPathFullyQualified($Path)
  )
}
function Get-F110PublishedCrossSourceFixture([string]$Repo,[hashtable]$ProfileDefinition,[object[]]$ProfileRows,[string[]]$Sources,[string]$EngineData,[string]$Engine,[string]$ExpectedMIRSha256,[string]$Case,[bool]$Historical,[bool]$HistoricalTransition,[bool]$Create,[bool]$Absent,[bool]$Active,[string]$ActiveKind,[string]$InputSave,[string]$InputSaveSha256,[string]$Observer,[object[]]$Markers,[string]$HistoricalTarget,[string]$HistoricalMetadata,[string]$TransitionStage,[string]$TransitionMetadata,[string]$ExpectedEngineSha256='B7B4B834FCA2E32AFA9D3476EB42CC09B02F1205BE97F688DC6FC6ACE7BA8FE1',[bool]$SameEditionSuccessor=$false) {
  Assert-Fixture (-not $Historical -and -not $HistoricalTransition -and -not $Create -and -not $Absent -and -not $Active) 'F110 published cross source permits only a fresh installed-MIR source run'
  if($SameEditionSuccessor){
    Assert-Fixture ([string]::IsNullOrWhiteSpace($ActiveKind) -and -not [string]::IsNullOrWhiteSpace($InputSave) -and $InputSaveSha256.ToUpperInvariant() -ceq 'D524AA78440F242B179A1E9BC40BF89B87C1A66E99F64C14D3250DEAEBB69253') 'F110 same-edition successor requires the protected D524 source save'
  }else{
    Assert-Fixture ([string]::IsNullOrWhiteSpace($ActiveKind) -and [string]::IsNullOrWhiteSpace($InputSave) -and [string]::IsNullOrWhiteSpace($InputSaveSha256)) 'F110 published cross source does not accept active or input-save modes'
  }
  $mirVersion='4.7.11003'
  if($SameEditionSuccessor){
    $mirRows=@($ProfileRows|Where-Object name -CEQ 'more-infinite-research')
    Assert-Fixture ($mirRows.Count -eq 1 -and $mirRows[0].version -is [string] -and $mirRows[0].version -cmatch '\A5\.0\.110[0-9]{2}\z') 'F110 same-edition successor profile differs'
    $mirVersion=$mirRows[0].version
  }
  $projectVersion=$SameEditionSuccessor -and $mirVersion -cne '5.0.11000'
  $fixtureVersion=if($SameEditionSuccessor){'0.3.0'}else{'0.1.0'}
  $profileKind=if($SameEditionSuccessor){'mir5-f110-same-edition-successor'}else{'mir5-f110-f200-transition-source'}
  $mirSha=if($SameEditionSuccessor){'1C3D982CD048D3C83BF75108F1F9AC769CE0DC833A2DE056CDE16EF8AE2925A9'}else{'66C127D8BFC1919FA88F19D2D9B3047316A1B90401CAA05A6D05979B7A099D1E'}
  Assert-Fixture ([string]::IsNullOrWhiteSpace($Observer) -and $Markers.Count -eq 0) 'F110 published cross source does not accept modern observers or consumers'
  Assert-Fixture ([string]::IsNullOrWhiteSpace($HistoricalTarget) -and [string]::IsNullOrWhiteSpace($HistoricalMetadata) -and [string]::IsNullOrWhiteSpace($TransitionStage) -and [string]::IsNullOrWhiteSpace($TransitionMetadata)) 'F110 published cross source does not accept historical fixture parameters'
  Assert-Fixture ($Case -ceq 'f110-f200-transition') 'F110 published cross source case differs'
  Assert-Fixture ($ExpectedMIRSha256 -cmatch '\A[A-Fa-f0-9]{64}\z' -and ($projectVersion -or $ExpectedMIRSha256.ToUpperInvariant() -ceq $mirSha)) 'F110 published cross source MIR archive hash differs'
  $expectedRows=@('base|1.1.110|True',('more-infinite-research|'+$mirVersion+'|True'),('mir-fixture-mir5-f110-f200-transition|'+$fixtureVersion+'|True'))
  $actualRows=@($ProfileRows|ForEach-Object {[string]$_.name+'|'+[string]$_.version+'|'+[string]$_.enabled})
  Assert-Fixture ($actualRows.Count -eq $expectedRows.Count -and (($actualRows -join "`n") -ceq ($expectedRows -join "`n"))) 'F110 published cross source profile differs'
  Assert-Fixture ($ProfileDefinition.schema -eq 1 -and [string]$ProfileDefinition.kind -ceq $profileKind -and [string]$ProfileDefinition.target -ceq 'f110' -and [string]$ProfileDefinition.factorio_line -ceq '1.1' -and [string]$ProfileDefinition.settings_mode -ceq 'Defaults') 'F110 published cross source profile metadata differs'
  Assert-Fixture ($ProfileDefinition.engine -is [Collections.IDictionary] -and [string]$ProfileDefinition.engine.version -ceq '1.1.110' -and [string]$ProfileDefinition.engine.sha256 -ceq $ExpectedEngineSha256) 'F110 published cross source profile engine differs'
  Assert-Fixture ($ProfileDefinition.archive_sha256 -is [Collections.IDictionary] -and $ProfileDefinition.archive_sha256.Count -eq 1 -and [string]$ProfileDefinition.archive_sha256['more-infinite-research_'+$mirVersion+'.zip'] -ceq $ExpectedMIRSha256.ToUpperInvariant()) 'F110 published cross source profile archive differs'
  $base=Get-Content -LiteralPath (Join-Path $EngineData 'base/info.json') -Raw|ConvertFrom-Json -AsHashtable
  Assert-Fixture ([string]$base.version -ceq '1.1.110') 'F110 published cross source base differs'
  Assert-Fixture ((Get-FixtureSha $Engine) -ceq $ExpectedEngineSha256) 'F110 published cross source executable differs'
  Assert-Fixture ($Sources.Count -eq 1) 'F110 published cross source requires one fixture source'
  $repoRoot=(Resolve-Path -LiteralPath $Repo).Path
  $source=(Resolve-Path -LiteralPath $Sources[0]).Path
  $sourceRelative=[IO.Path]::GetRelativePath($repoRoot,$source)
  Assert-Fixture (Test-F110PublishedCrossSourceRelativePath $sourceRelative) 'F110 published cross source fixture must remain inside executing checkout'
  $canonical=Join-Path $repoRoot $(if($SameEditionSuccessor){'tests/fixtures/f110-f200-transition/f110/successor'}else{'tests/fixtures/f110-f200-transition/f110/published-4.7.3'})
  $shared=Join-Path $repoRoot 'tests/fixtures/f110-f200-transition/shared'
  $authoritative=[ordered]@{
    'catalogue.lua'=Join-Path $canonical 'catalogue.lua'
    'control.lua'=Join-Path $canonical 'control.lua'
    'data-final-fixes.lua'=Join-Path $canonical 'data-final-fixes.lua'
    'info.json'=Join-Path $canonical 'info.json'
    'settings-updates.lua'=Join-Path $canonical 'settings-updates.lua'
    'fixture_control.lua'=Join-Path $shared 'control.lua'
    'fixture_data_final.lua'=Join-Path $shared 'data-final-fixes.lua'
  }
  $files=@(Get-ChildItem -LiteralPath $source -Recurse -File -Force)
  $directories=@(Get-ChildItem -LiteralPath $source -Recurse -Directory -Force)
  $actual=@($files|ForEach-Object {[IO.Path]::GetRelativePath($source,$_.FullName).Replace('\','/')}|Sort-Object)
  $expected=@($authoritative.Keys|Sort-Object)
  Assert-Fixture ($directories.Count -eq 0 -and $actual.Count -eq $expected.Count -and (($actual -join "`n") -ceq ($expected -join "`n"))) 'F110 published cross source stage members differ'
  foreach($relative in $expected){
    $actualPath=Join-Path $source $relative
    $resolvedActual=(Resolve-Path -LiteralPath $actualPath).Path
    $actualRelative=[IO.Path]::GetRelativePath($source,$resolvedActual)
    Assert-Fixture (Test-F110PublishedCrossSourceRelativePath $actualRelative) "F110 published cross source stage member leaves composition: $relative"
    $expectedPath=$authoritative[$relative]
    Assert-Fixture (Test-Path -LiteralPath $expectedPath -PathType Leaf) "F110 published cross source authoritative member missing: $relative"
    $resolvedExpected=(Resolve-Path -LiteralPath $expectedPath).Path
    $expectedRelative=[IO.Path]::GetRelativePath($repoRoot,$resolvedExpected)
    Assert-Fixture (Test-F110PublishedCrossSourceRelativePath $expectedRelative) "F110 published cross source authoritative member leaves checkout: $relative"
    if($projectVersion -and $relative -cin @('info.json','data-final-fixes.lua','fixture_control.lua')){
      $utf8=[Text.UTF8Encoding]::new($false,$true)
      $sourceText=$utf8.GetString([IO.File]::ReadAllBytes($resolvedExpected))
      Assert-Fixture ([regex]::Matches($sourceText,'5\.0\.11000').Count -eq 1) "F110 successor version anchor differs: $relative"
      $projected=$utf8.GetBytes($sourceText.Replace('5.0.11000',$mirVersion))
      $expectedHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($projected))
    }else{
      $expectedHash=Get-FixtureSha $resolvedExpected
    }
    Assert-Fixture ((Get-FixtureSha $resolvedActual) -ceq $expectedHash) "F110 published cross source stage member differs: $relative"
  }
  $info=Get-Content -LiteralPath (Join-Path $source 'info.json') -Raw|ConvertFrom-Json -AsHashtable
  Assert-Fixture ([string]$info.name -ceq 'mir-fixture-mir5-f110-f200-transition' -and [string]$info.version -ceq $fixtureVersion -and [string]$info.factorio_version -ceq '1.1') 'F110 published cross source fixture identity differs'
  Assert-Fixture ((@($info.dependencies) -join "`n") -ceq (('base >= 1.1.110',('more-infinite-research = '+$mirVersion)) -join "`n")) 'F110 published cross source fixture dependencies differ'
  [pscustomobject][ordered]@{source=$source;name=[string]$info.name;version=[string]$info.version}
}
function Get-F100F110LaserFixture([string]$Repo,[hashtable]$Profile,[string[]]$Sources,[string]$EngineData,[string]$Engine,[string]$MIRSha,[string]$Case,[string]$Stage,[bool]$OtherModes,[string]$InputSave,[string]$InputSha,[string]$ExpectedEngineSha='') {
  Assert-Fixture ($Stage -cin @('source','successor') -and -not $OtherModes) 'laser transition requires one exclusive full fixture stage'
  Assert-Fixture ($Case -ceq 'f100-f110-laser-transition') 'laser transition case differs'
  $sourceStage=$Stage -ceq 'source'
  $target=if($sourceStage){'f100'}else{'f110'}
  $line=if($sourceStage){'1.0'}else{'1.1'}
  $baseVersion=if($sourceStage){'1.0.0'}else{'1.1.110'}
  $mirVersion=if($sourceStage){'5.0.10000'}else{'5.0.11000'}
  $fixtureVersion=if($sourceStage){'0.1.0'}else{'0.2.0'}
  if(-not $ExpectedEngineSha){$ExpectedEngineSha=if($sourceStage){'99F1CE207A04296EF7D797E4A98AA98DDE4F02EE653C9DF736AC33A676FD4F70'}else{'B7B4B834FCA2E32AFA9D3476EB42CC09B02F1205BE97F688DC6FC6ACE7BA8FE1'}}
  if($sourceStage){
    Assert-Fixture (-not $InputSave -and -not $InputSha) 'laser source must create its own fresh save'
  }else{
    Assert-Fixture ($InputSave -and $InputSha -cmatch '^[A-Fa-f0-9]{64}$' -and $Profile.ContainsKey('protected_source_sha256') -and $InputSha.ToUpperInvariant() -ceq [string]$Profile.protected_source_sha256) 'laser successor requires the pinned protected source save'
  }
  Assert-Fixture ($Profile.schema -eq 1 -and [string]$Profile.kind -ceq 'mir-f100-f110-laser-transition' -and [string]$Profile.stage -ceq $Stage -and [string]$Profile.target -ceq $target -and [string]$Profile.factorio_line -ceq $line -and [string]$Profile.settings_mode -ceq 'Defaults') 'laser profile metadata differs'
  $expectedRows=@(('base|'+$baseVersion+'|True'),('more-infinite-research|'+$mirVersion+'|True'),('mir-fixture-f100-f110-laser|'+$fixtureVersion+'|True'))
  $actualRows=@($Profile.mods|ForEach-Object {[string]$_.name+'|'+[string]$_.version+'|'+[string]$_.enabled})
  Assert-Fixture ($actualRows.Count -eq 3 -and ($actualRows -join "`n") -ceq ($expectedRows -join "`n")) 'laser selected closure differs'
  Assert-Fixture ($MIRSha -cmatch '^[A-Fa-f0-9]{64}$' -and $Profile.archive_sha256 -is [Collections.IDictionary] -and $Profile.archive_sha256.Count -eq 1 -and [string]$Profile.archive_sha256['more-infinite-research_'+$mirVersion+'.zip'] -ceq $MIRSha.ToUpperInvariant()) 'laser MIR archive pin differs'
  $base=Get-Content -LiteralPath (Join-Path $EngineData 'base/info.json') -Raw|ConvertFrom-Json -AsHashtable
  Assert-Fixture ([string]$base.version -ceq $baseVersion -and [string]$Profile.engine.version -ceq $baseVersion -and [string]$Profile.engine.sha256 -ceq $ExpectedEngineSha -and (Get-FixtureSha $Engine) -ceq $ExpectedEngineSha) 'laser engine pin differs'
  Assert-Fixture ($Sources.Count -eq 1) 'laser transition requires one composed fixture'
  $repoRoot=(Resolve-Path -LiteralPath $Repo).Path
  $source=(Resolve-Path -LiteralPath $Sources[0]).Path
  Assert-Fixture (Test-F110PublishedCrossSourceRelativePath ([IO.Path]::GetRelativePath($repoRoot,$source))) 'laser fixture leaves executing checkout'
  $canonical=Join-Path $repoRoot ('tests/fixtures/f100-f110-laser/'+$Stage)
  $shared=Join-Path $repoRoot 'tests/fixtures/f100-f110-laser/shared'
  $members=[ordered]@{}
  foreach($name in @('info.json','stage.lua','control.lua','data-final-fixes.lua','settings-updates.lua')){$members[$name]=Join-Path $canonical $name}
  $members['fixture_control.lua']=Join-Path $shared 'control.lua'
  $members['fixture_data_final.lua']=Join-Path $shared 'data-final-fixes.lua'
  $members['fixture_settings.lua']=Join-Path $shared 'settings-updates.lua'
  $files=@(Get-ChildItem -LiteralPath $source -File -Force)
  Assert-Fixture ($files.Count -eq $members.Count -and @(Get-ChildItem -LiteralPath $source -Directory -Force).Count -eq 0) 'laser fixture membership differs'
  foreach($name in $members.Keys){
    $actual=Join-Path $source $name
    Assert-Fixture (Test-Path -LiteralPath $actual -PathType Leaf) 'laser composed member absent'
    $resolved=(Resolve-Path -LiteralPath $actual).Path
    Assert-Fixture (Test-F110PublishedCrossSourceRelativePath ([IO.Path]::GetRelativePath($source,$resolved))) 'laser composed member leaves fixture'
    $expected=(Resolve-Path -LiteralPath $members[$name]).Path
    Assert-Fixture (Test-F110PublishedCrossSourceRelativePath ([IO.Path]::GetRelativePath($repoRoot,$expected))) 'laser canonical member leaves checkout'
    Assert-Fixture ((Get-FixtureSha $actual) -ceq (Get-FixtureSha $members[$name])) ('laser canonical member differs: '+$name)
  }
  $info=Get-Content -LiteralPath (Join-Path $source 'info.json') -Raw|ConvertFrom-Json -AsHashtable
  Assert-Fixture ([string]$info.name -ceq 'mir-fixture-f100-f110-laser' -and [string]$info.version -ceq $fixtureVersion -and [string]$info.factorio_version -ceq $line) 'laser fixture info differs'
  return [pscustomobject]@{source=$source;name=[string]$info.name;version=$fixtureVersion;stage=$Stage;factorio_version=$line}
}
function Read-PublishedF100DirectRefusal([string]$Repo,[Collections.IDictionary]$Binding,[string]$InputSha) {
  Assert-Fixture ($null -ne $Binding) 'published F100 bridge requires retained refusal bodies'
  function Read-RefusalBody($Reference,[int]$MaximumBytes) {
    Assert-Fixture ($Reference -is [Collections.IDictionary] -and $Reference.path -is [string] -and $Reference.sha256 -cmatch '^[A-F0-9]{64}$') 'refusal body reference differs'
    $path=if([IO.Path]::IsPathRooted($Reference.path)){$Reference.path}else{Join-Path $Repo $Reference.path}
    $file=Get-Item -LiteralPath $path -ErrorAction Stop
    Assert-Fixture (-not $file.PSIsContainer -and $file.Length -gt 0 -and $file.Length -le $MaximumBytes -and (Get-FixtureSha $file.FullName) -ceq $Reference.sha256) 'retained refusal body length/hash differs'
    [pscustomobject]@{path=$file.FullName;text=[IO.File]::ReadAllText($file.FullName)}
  }
  function Read-RefusalJson([string]$Text) {
    $document=[Text.Json.JsonDocument]::Parse($Text,[Text.Json.JsonDocumentOptions]@{MaxDepth=32})
    function Test-UniqueRefusalKeys($Element) {
      if($Element.ValueKind -eq [Text.Json.JsonValueKind]::Object){
        $keys=[Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
        foreach($property in $Element.EnumerateObject()){
          Assert-Fixture ($keys.Add($property.Name)) 'duplicate refusal JSON property'
          Test-UniqueRefusalKeys $property.Value
        }
      }elseif($Element.ValueKind -eq [Text.Json.JsonValueKind]::Array){foreach($item in $Element.EnumerateArray()){Test-UniqueRefusalKeys $item}}
    }
    try{Test-UniqueRefusalKeys $document.RootElement}finally{$document.Dispose()}
    $Text|ConvertFrom-Json -AsHashtable -Depth 32
  }
  $resultBody=Read-RefusalBody $Binding.result 2MB
  $profileBody=Read-RefusalBody $Binding.profile 128KB
  $stdoutBody=Read-RefusalBody $Binding.stdout 2MB
  $ledgerBody=Read-RefusalBody $Binding.ledger 2MB
  $result=Read-RefusalJson $resultBody.text
  $direct=Read-RefusalJson $profileBody.text
  $endpoint=$Binding.endpoint
  Assert-Fixture ($endpoint -is [Collections.IDictionary] -and $endpoint.target -cin @('f110','f210') -and $endpoint.mir_sha256 -cmatch '^[A-F0-9]{64}$' -and $endpoint.fixture_sha256 -cmatch '^[A-F0-9]{64}$' -and $endpoint.source_revision -cmatch '^[a-f0-9]{40}$' -and $endpoint.harness_sha256 -cmatch '^[A-F0-9]{64}$') 'direct refusal endpoint pins differ'
  $tuple=if($endpoint.target -ceq 'f110'){@('1.1','1.1.110','5.0.11000','0.4.0','B7B4B834FCA2E32AFA9D3476EB42CC09B02F1205BE97F688DC6FC6ACE7BA8FE1')}else{@('2.1','2.1.23','5.0.21000','0.5.0','8DC3979B88784C111D51EC942F04345554635A1B93B7BD7CF536A1E7E903DB38')}
  $line,$base,$mir,$fixture,$engineSha=$tuple
  Assert-Fixture ($direct.schema -eq 1 -and $direct.kind -ceq 'published-f100-forward' -and $direct.stage -ceq $endpoint.target -and $direct.target -ceq $endpoint.target -and $direct.factorio_line -ceq $line -and $direct.settings_mode -ceq 'Defaults' -and $direct.predecessor_origin -ceq 'published-f100-4.7.10003' -and $direct.protected_source_sha256 -ceq $InputSha) 'direct refusal profile/source differs'
  Assert-Fixture ($direct.engine.version -ceq $base -and $direct.engine.sha256 -ceq $engineSha -and $result.engine.base_version -ceq $base -and $result.engine.sha256 -ceq $engineSha) 'direct refusal destination engine differs'
  $selected=@($direct.mods|ForEach-Object {[string]$_.name+'|'+[string]$_.version+'|'+[string]$_.enabled})
  $wanted=@(('base|'+$base+'|True'),('more-infinite-research|'+$mir+'|True'),('mir-fixture-mir5-historical-transition|'+$fixture+'|True'))
  Assert-Fixture ($selected.Count -eq 3 -and ($selected-join "`n") -ceq ($wanted-join "`n") -and $direct.archive_sha256.Count -eq 2 -and $direct.archive_sha256['more-infinite-research_'+$mir+'.zip'] -ceq $endpoint.mir_sha256 -and $direct.archive_sha256['mir-fixture-mir5-historical-transition_'+$fixture+'.zip'] -ceq $endpoint.fixture_sha256) 'direct refusal selected archives differ'
  Assert-Fixture ($result.kind -ceq 'MIR5NativeFixtureV1' -and $result.status -ceq 'failed' -and $result.case -ceq 'published-f100-forward' -and $result.source_dirty -is [bool] -and -not $result.source_dirty -and $result.source_head -cmatch '^[a-f0-9]{40}$' -and $result.input_save.sha256 -ceq $InputSha -and $result.input_save_byte_identical -is [bool] -and $result.input_save_byte_identical) 'actual direct refusal result/source differs'
  Assert-Fixture ($result.profile.sha256 -ceq $Binding.profile.sha256 -and $result.mir_archive.sha256 -ceq $endpoint.mir_sha256 -and @($result.fixtures).Count -eq 1 -and $result.fixtures[0].sha256 -ceq $endpoint.fixture_sha256) 'actual direct refusal profile/archive result differs'
  Assert-Fixture ($result.source_head -ceq $endpoint.source_revision -and $result.harness_sha256 -ceq $endpoint.harness_sha256) 'actual direct refusal source/harness differs'
  $route=$result.published_f100_forward
  Assert-Fixture ($route.stage -ceq $endpoint.target -and $route.target -ceq $endpoint.target -and $route.role -ceq 'successor' -and $route.predecessor_origin -ceq 'published-f100-4.7.10003' -and $route.protected_input_sha256 -ceq $InputSha) 'actual direct refusal route differs'
  Assert-Fixture (@($result.process_runs).Count -eq 1) 'direct refusal requires exactly one actual failed engine'
  $run=$result.process_runs[0]
  Assert-Fixture ($run.status -ceq 'interrupted' -and [IO.Path]::GetFullPath($run.stdout) -ceq $stdoutBody.path -and [IO.Path]::GetFullPath($run.ledger) -ceq $ledgerBody.path -and $run.error -ceq $result.failure -and $run.error -match '^(\[mir441-process-exit\]|fatal native production diagnostic)') 'direct refusal actual failed process differs'
  $ledger=@($ledgerBody.text -split '\r?\n'|Where-Object {-not [string]::IsNullOrWhiteSpace($_)}|ForEach-Object {Read-RefusalJson $_})
  $running=@($ledger|Where-Object {$_.Contains('process') -and $_.process.phase -ceq 'running' -and ($_.process.id -is [int] -or $_.process.id -is [long]) -and $_.process.id -gt 0})
  Assert-Fixture ($running.Count -gt 0 -and $ledger[-1].phase -ceq 'interrupted' -and $ledger[-1].timed_out -is [bool] -and -not $ledger[-1].timed_out -and $ledger[-1].error -ceq $run.error) 'direct refusal lacks a governed native start/failure'
  $header='(?m)^\s*\d+[.]\d+\s+\d{4}-\d{2}-\d{2}[^\r\n]*; Factorio '+[regex]::Escape($base)+' \('
  $format='(?m)^\s*\d+[.]\d+\s+Error[^\r\n]*Map version 1[.]0[.]0(?:-\d+)? cannot be loaded because it is lower than the minimum input version \(\d+[.]\d+[.]\d+(?:-\d+)?\)[.]\r?$'
  Assert-Fixture ($stdoutBody.text -match $header -and $stdoutBody.text -cmatch $format) 'direct refusal is not an actual native engine save-format diagnostic'
  [pscustomobject]@{target=$endpoint.target;input_sha256=$InputSha;result_sha256=$Binding.result.sha256;profile_sha256=$Binding.profile.sha256;stdout_sha256=$Binding.stdout.sha256;ledger_sha256=$Binding.ledger.sha256;engine_sha256=$engineSha;mir_sha256=$endpoint.mir_sha256;fixture_sha256=$endpoint.fixture_sha256;process_id=$running[0].process.id}
}
function Get-PublishedF100ForwardFixture([string]$Repo,[hashtable]$Profile,[string[]]$Sources,[string]$EngineData,[string]$Engine,[string]$MIRSha,[string]$Case,[string]$Stage,[string]$InputSave,[string]$InputSha) {
  Assert-Fixture ($Stage -cin @('source','bridge','f110','f210') -and $Case -ceq 'published-f100-forward') 'published F100 forward stage/case differs'
  $tuple=switch -CaseSensitive ($Stage){
    'source' {@('f100','1.0','1.0.0','4.7.10003','0.2.0','99F1CE207A04296EF7D797E4A98AA98DDE4F02EE653C9DF736AC33A676FD4F70')}
    'bridge' {@('f110','1.1','1.1.110','4.7.11003','0.3.0','B7B4B834FCA2E32AFA9D3476EB42CC09B02F1205BE97F688DC6FC6ACE7BA8FE1')}
    'f110' {@('f110','1.1','1.1.110','5.0.11000','0.4.0','B7B4B834FCA2E32AFA9D3476EB42CC09B02F1205BE97F688DC6FC6ACE7BA8FE1')}
    'f210' {@('f210','2.1','2.1.23','5.0.21000','0.5.0','8DC3979B88784C111D51EC942F04345554635A1B93B7BD7CF536A1E7E903DB38')}
  }
  $target,$line,$baseVersion,$mirVersion,$fixtureVersion,$engineSha=$tuple
  $refusalReadback=$null
  Assert-Fixture ($InputSave -and $InputSha -cmatch '^[A-Fa-f0-9]{64}$' -and $Profile.protected_source_sha256 -ceq $InputSha.ToUpperInvariant()) 'published F100 forward requires its exact protected input'
  if($Stage -ceq 'source'){
    Assert-Fixture ($InputSha.ToUpperInvariant() -ceq '219EF20F63B4A85FA2386BD50A81228B28F006D9731F24E069A657BB13F45811' -and $MIRSha.ToUpperInvariant() -ceq 'C04F3543EBF99D2B76B2C9193EA0886381B7CDDF2F2C1610310E7961B24BE0E1') 'published F100 original source/MIR pin differs'
  }elseif($Stage -ceq 'bridge'){
    Assert-Fixture ($MIRSha.ToUpperInvariant() -ceq '66C127D8BFC1919FA88F19D2D9B3047316A1B90401CAA05A6D05979B7A099D1E') 'published F100 bridge requires exact published MIR'
    $refusalReadback=Read-PublishedF100DirectRefusal -Repo $Repo -Binding $Profile.engine_bridge_refusal -InputSha $InputSha.ToUpperInvariant()
  }
  Assert-Fixture ($Profile.schema -eq 1 -and $Profile.kind -ceq 'published-f100-forward' -and $Profile.stage -ceq $Stage -and $Profile.target -ceq $target -and $Profile.factorio_line -ceq $line -and $Profile.settings_mode -ceq 'Defaults' -and $Profile.predecessor_origin -ceq 'published-f100-4.7.10003') 'published F100 forward profile metadata differs'
  $expected=@(('base|'+$baseVersion+'|True'),('more-infinite-research|'+$mirVersion+'|True'),('mir-fixture-mir5-historical-transition|'+$fixtureVersion+'|True'))
  $actual=@($Profile.mods|ForEach-Object {[string]$_.name+'|'+[string]$_.version+'|'+[string]$_.enabled})
  Assert-Fixture ($actual.Count -eq 3 -and ($actual -join "`n") -ceq ($expected -join "`n")) 'published F100 forward selected closure differs'
  $archives=$Profile.archive_sha256
  Assert-Fixture ($MIRSha -cmatch '^[A-Fa-f0-9]{64}$' -and $archives -is [Collections.IDictionary] -and $archives.Count -eq 2 -and $archives['more-infinite-research_'+$mirVersion+'.zip'] -ceq $MIRSha.ToUpperInvariant() -and $archives['mir-fixture-mir5-historical-transition_'+$fixtureVersion+'.zip'] -cmatch '^[A-F0-9]{64}$') 'published F100 forward archive pins differ'
  $base=Get-Content -LiteralPath (Join-Path $EngineData 'base/info.json') -Raw | ConvertFrom-Json -AsHashtable
  Assert-Fixture ($base.version -ceq $baseVersion -and $Profile.engine.version -ceq $baseVersion -and $Profile.engine.sha256 -ceq $engineSha -and (Get-FixtureSha $Engine) -ceq $engineSha) 'published F100 forward engine pin differs'
  Assert-Fixture ($Sources.Count -eq 1) 'published F100 forward requires one composed fixture'
  $repoRoot=(Resolve-Path -LiteralPath $Repo).Path
  $source=(Resolve-Path -LiteralPath $Sources[0]).Path
  Assert-Fixture (Test-F110PublishedCrossSourceRelativePath ([IO.Path]::GetRelativePath($repoRoot,$source))) 'published F100 forward source leaves checkout'
  $canonical=Join-Path $repoRoot ('tests/fixtures/published-f100-forward/'+$Stage)
  $members=[ordered]@{}
  foreach($name in @('info.json','stage.lua','control.lua','data-final-fixes.lua','settings-updates.lua')){$members[$name]=Join-Path $canonical $name}
  $members['fixture_control.lua']=Join-Path $repoRoot 'tests/fixtures/published-f100-forward/shared/control.lua'
  $members['fixture_data_final.lua']=Join-Path $repoRoot 'tests/fixtures/published-f100-forward/shared/data-final-fixes.lua'
  Assert-Fixture (@(Get-ChildItem -LiteralPath $source -File -Force).Count -eq 7 -and @(Get-ChildItem -LiteralPath $source -Directory -Force).Count -eq 0) 'published F100 forward membership differs'
  foreach($name in $members.Keys){
    $path=(Resolve-Path -LiteralPath (Join-Path $source $name)).Path
    $expectedPath=(Resolve-Path -LiteralPath $members[$name]).Path
    Assert-Fixture ((Test-F110PublishedCrossSourceRelativePath ([IO.Path]::GetRelativePath($source,$path))) -and (Test-F110PublishedCrossSourceRelativePath ([IO.Path]::GetRelativePath($repoRoot,$expectedPath)))) 'published F100 forward member leaves checkout/composition'
    Assert-Fixture ((Get-FixtureSha $path) -ceq (Get-FixtureSha $expectedPath)) ('published F100 forward canonical member differs: '+$name)
  }
  $info=Get-Content -LiteralPath (Join-Path $source 'info.json') -Raw|ConvertFrom-Json -AsHashtable
  Assert-Fixture ($info.name -ceq 'mir-fixture-mir5-historical-transition' -and $info.version -ceq $fixtureVersion -and $info.factorio_version -ceq $line -and (@($info.dependencies)-join "`n") -ceq (@(('base >= '+$baseVersion),('more-infinite-research = '+$mirVersion))-join "`n")) 'published F100 forward fixture info differs'
  [pscustomobject]@{source=$source;name=$info.name;version=$fixtureVersion;stage=$Stage;factorio_version=$line;target=$target;role=if($Stage -in @('f110','f210')){'successor'}else{$Stage};refusal_readback=$refusalReadback}
}
function Read-FixtureResult([string]$Text,[string]$Stage) {
  $rows=@([regex]::Matches($Text,'\[MIR5_NATIVE_FIXTURE\] RESULT (\{[^\r\n]+\})') | ForEach-Object {$_.Groups[1].Value | ConvertFrom-Json} | Where-Object {$_.case -ceq $CaseName -and $_.stage -ceq $Stage})
  Assert-Fixture ($rows.Count -eq 1 -and $rows[0].status -ceq 'passed') "missing unique passed $Stage witness for $CaseName"
  $rows[0]
}

function Test-NativeContinuationFamiliesRelativePath([string]$Path) {
  return ($Path -cne '..' -and -not $Path.StartsWith('..'+[IO.Path]::DirectorySeparatorChar) -and
    $Path -cnotmatch '^[A-Za-z]:' -and -not $Path.StartsWith('\') -and -not $Path.StartsWith('/') -and
    -not [IO.Path]::IsPathRooted($Path) -and -not [IO.Path]::IsPathFullyQualified($Path))
}

function Get-NativeContinuationFamiliesFixture([string]$Repo,[hashtable]$Profile,[object[]]$ProfileRows,[string[]]$Sources,
  [string]$EngineData,[string]$Engine,[string]$ExpectedMIRSha256,[string]$ProviderInstallStage='',[bool]$MIRIsAbsent=$false,
  [string]$InputSave='',[string]$InputSha='') {
  $targets=[ordered]@{
    f100=@{line='1.0';base='1.0.0';engine='E4BB738FA201F3199AB150F9D782C938643CFD7DC5252D56275A4569750D589B';mir='5.0.10060';plus='0.1.1';plus_sha='F784BD957645C85A4C9AB1EA616B364D6CA11C20E2BBAE9072EF78038879E254'}
    f110=@{line='1.1';base='1.1.110';engine='5E92C6FED40EB6EB5CBA607CBFE40880F5314EF08837265A0C8CB266CE642104';mir='5.0.11060';plus='0.2.99';plus_sha='7CDBCE5480E8A8C404BBEEC3C1708CA73364CA79B5EF533512F44FAB9B080485'}
    f200=@{line='2.0';base='2.0.77';engine='09D06EE8543BE7363DD7B061A943D377121D7941E6D3552F32E341D13AFD80A3';mir='5.0.20060';plus='2.7.7';plus_sha='BB64164466ED51B1D852F97047FA3AEF8FCB40B7E33688CDE46B24F957007C8B'}
    f210=@{line='2.1';base='2.1.26';engine='41DB83B32D0818EA8B6097566ADE48E86DD7248B7E4995D3EDDEF9AE1CB3927D';mir='5.0.21060';plus='2.12.6';plus_sha='3FD7C7937B8BCA6C8A44E7E42E0D983AD8FAD52D5DE23736EDBF9B777AD2BE17';plus_base='2.1.25';plus_engine='63787C3E163C6CB78BA3886C2ED27C4605A357A02D18822C547110E16EFF2544';synthetic_min_base='2.1.23';synthetic_min_engine='D6A900050FA17F44AADAD036A0E044043CFF7EF9B72DE8B690DADED3570681BA';synthetic_stable_base='2.1.25';synthetic_stable_engine='63787C3E163C6CB78BA3886C2ED27C4605A357A02D18822C547110E16EFF2544'}
  }
  $target=[string]$Profile.target
  $providerInstall=$ProviderInstallStage -in @('source','successor')
  $fixtureVersion=if($providerInstall){'0.1.3'}else{'0.1.4'}
  $spaceAge=$Profile.Contains('factorio_plus_space_age')
  # 2.0 exposes the three original official Space Age modules.  Recycler is
  # a separate official module only on the qualified 2.1 closure.
  $officialModules=@(switch($target){
    'f200' {@('elevated-rails','quality','space-age')}
    'f210' {@('elevated-rails','quality','recycler','space-age')}
    default {@()}
  })
  $sourceActor=$ProviderInstallStage -ceq 'source'
  $successorActor=$ProviderInstallStage -ceq 'successor'
  Assert-Fixture ($targets.Contains($target)) 'native continuation families target differs'
  $expected=$targets[$target]
  $plus=@($ProfileRows|Where-Object {$_.name -ceq 'factorioplus' -and $_.enabled})
  Assert-Fixture ($plus.Count -in @(0,1)) 'native continuation families Factorio+ selection is ambiguous'
  if($spaceAge){
    Assert-Fixture ($Profile.factorio_plus_space_age -is [bool] -and $Profile.factorio_plus_space_age -and
      $officialModules.Count -gt 0 -and $plus.Count -eq 1 -and -not $providerInstall) 'native continuation families Space Age arm differs'
  }
  $engineBase=[string]$expected.base
  $engineSha=[string]$expected.engine
  if($target -ceq 'f210' -and $plus.Count -eq 1){
    # The earned-provider install uses its one sealed 2.1.25 source tuple.
    # The fresh authenticated Factorio+ leg also admits the exact latest
    # engine tuple; never treat a different engine digest as equivalent.
    if($providerInstall){
      $engineBase=[string]$expected.plus_base
      $engineSha=[string]$expected.plus_engine
    }else{
      $profileVersion=[string]$Profile.engine.version
      $profileSha=[string]$Profile.engine.sha256
      $plusMatch=($profileVersion -ceq [string]$expected.plus_base -and $profileSha -ceq [string]$expected.plus_engine) -or
        ($profileVersion -ceq [string]$expected.base -and $profileSha -ceq [string]$expected.engine) -or
        ($profileVersion -ceq [string]$expected.synthetic_min_base -and $profileSha -ceq [string]$expected.synthetic_min_engine)
      Assert-Fixture $plusMatch 'native continuation families authentic F210 engine differs'
      $engineBase=$profileVersion
      $engineSha=$profileSha
    }
  }elseif($target -ceq 'f210'){
    $profileVersion=[string]$Profile.engine.version
    $profileSha=[string]$Profile.engine.sha256
    $syntheticMatch=($profileVersion -ceq [string]$expected.base -and $profileSha -ceq [string]$expected.engine) -or
      ($profileVersion -ceq [string]$expected.synthetic_min_base -and $profileSha -ceq [string]$expected.synthetic_min_engine) -or
      ($profileVersion -ceq [string]$expected.synthetic_stable_base -and $profileSha -ceq [string]$expected.synthetic_stable_engine)
    Assert-Fixture $syntheticMatch 'native continuation families synthetic F210 engine differs'
    $engineBase=$profileVersion
    $engineSha=$profileSha
  }
  $profileKind=if($providerInstall){'native-continuation-provider-install'}else{'native-continuation-families'}
  $mirHashValid=if($sourceActor){$MIRIsAbsent -and [string]::IsNullOrWhiteSpace($ExpectedMIRSha256)}else{(-not $MIRIsAbsent) -and $ExpectedMIRSha256 -cmatch '^[A-Fa-f0-9]{64}$'}
  Assert-Fixture ($mirHashValid -and $Profile.schema -eq 1 -and [string]$Profile.kind -ceq $profileKind -and
    [string]$Profile.factorio_line -ceq $expected.line -and [string]$Profile.settings_mode -ceq 'Defaults' -and
    (-not $providerInstall -or ($target -ceq 'f210' -and ($sourceActor -or $successorActor) -and
      (($sourceActor -and -not $InputSave -and -not $InputSha) -or ($successorActor -and $InputSave -and $InputSha -cmatch '^[A-Fa-f0-9]{64}$' -and (Get-FixtureSha $InputSave) -ceq $InputSha.ToUpperInvariant()))))) 'native continuation families profile metadata differs'
  Assert-Fixture ($Profile.engine -is [Collections.IDictionary] -and [string]$Profile.engine.version -ceq $engineBase -and
    [string]$Profile.engine.sha256 -ceq $engineSha) 'native continuation families profile engine differs'
  $base=Get-Content -LiteralPath (Join-Path $EngineData 'base/info.json') -Raw|ConvertFrom-Json -AsHashtable
  Assert-Fixture ([string]$base.version -ceq $engineBase -and (Get-FixtureSha $Engine) -ceq $engineSha) 'native continuation families selected engine differs'
  $expectedRows=@('base|'+$engineBase+'|True')
  if($spaceAge){
    foreach($official in $officialModules){
      $meta=Get-Content -LiteralPath (Join-Path $EngineData ($official+'/info.json')) -Raw|ConvertFrom-Json -AsHashtable
      Assert-Fixture ([string]$meta.name -ceq $official -and [string]$meta.version -ceq $engineBase) 'native continuation families official module differs'
      $expectedRows+=($official+'|'+$engineBase+'|True')
    }
  }
  if($plus.Count -eq 1){
    Assert-Fixture ([string]$plus[0].version -ceq $expected.plus) 'native continuation families Factorio+ version differs'
    $expectedRows+=@('factorioplus|'+$expected.plus+'|True')
    if($target -ceq 'f210'){$expectedRows+=@('factorioplus-assets-turrets|1.0.0|True','factorioplus-assets-vehicles|1.0.1|True','birdengineer|1.0.2|True','koboldengineer|1.0.2|True','mir-fixture-mir5-active-mods-observer|0.1.0|True')}
  }
  if(-not $sourceActor){$expectedRows+=@('more-infinite-research|'+$expected.mir+'|True')}
  $expectedRows+=@('mir-fixture-native-continuation-families|'+$fixtureVersion+'|True')
  $actualRows=@($ProfileRows|ForEach-Object {[string]$_.name+'|'+[string]$_.version+'|'+[string]$_.enabled})
  Assert-Fixture ($actualRows.Count -eq $expectedRows.Count -and (($actualRows -join "`n") -ceq ($expectedRows -join "`n"))) ('native continuation families selected closure differs: expected '+($expectedRows -join ',')+'; actual '+($actualRows -join ','))
  $archives=$Profile.archive_sha256
  $expectedArchives=[ordered]@{}
  if(-not $sourceActor){$expectedArchives['more-infinite-research_'+$expected.mir+'.zip']=$ExpectedMIRSha256.ToUpperInvariant()}
  $expectedArchives['mir-fixture-native-continuation-families_'+$fixtureVersion+'.zip']=$null
  if($plus.Count -eq 1){
    $expectedArchives['factorioplus_'+$expected.plus+'.zip']=$expected.plus_sha
    if($target -ceq 'f210'){$expectedArchives['factorioplus-assets-turrets_1.0.0.zip']='0B9DB63CE2970564EFB81DFE60F06093C7DBCBAA9B78158B044E315ED8FC3DF1';$expectedArchives['factorioplus-assets-vehicles_1.0.1.zip']='E4FFC13AC7C597A4D831386A19BB901C04C7DF05CEC240B86E0952BC1D05A3FB';$expectedArchives['birdengineer_1.0.2.zip']='8A6C94418E402174BB2F10A5FCF0F1731E99FBB8D083EB807C83164842861E34';$expectedArchives['koboldengineer_1.0.2.zip']='B1C5F0ED6D1A156D55A1EF28917F7ACA0676DFD65FD1B6AB94B5203EC2D7A5F3';$expectedArchives['mir-fixture-mir5-active-mods-observer_0.1.0.zip']='A15A7D628D66953D2E0C4D4FA288F47CBF9C5678327C7EB3D23ADB5DC78331C0'}
  }
  Assert-Fixture ($archives -is [Collections.IDictionary] -and $archives.Count -eq $expectedArchives.Count) 'native continuation families archive inventory differs'
  foreach($name in $expectedArchives.Keys){
    $actual=[string]$archives[$name]
    if($expectedArchives[$name] -eq $null){Assert-Fixture ($actual -cmatch '^[A-F0-9]{64}$') 'native continuation families fixture archive hash differs'}
    else{Assert-Fixture ($actual -ceq [string]$expectedArchives[$name]) "native continuation families archive hash differs: $name"}
  }
  $candidates=@($Sources|ForEach-Object {
    $path=(Resolve-Path -LiteralPath $_).Path
    $infoPath=Join-Path $path 'info.json'
    if(Test-Path -LiteralPath $infoPath -PathType Leaf){
      $info=Get-Content -LiteralPath $infoPath -Raw|ConvertFrom-Json -AsHashtable
      if([string]$info.name -ceq 'mir-fixture-native-continuation-families'){$path}
    }
  })
  $expectedSourceCount=if($target -ceq 'f210' -and $plus.Count -eq 1){2}else{1}
  Assert-Fixture ($Sources.Count -eq $expectedSourceCount -and $candidates.Count -eq 1) 'native continuation families projected fixture sources differ'
  $root=(Resolve-Path -LiteralPath $Repo).Path
  $source=$candidates[0]
  Assert-Fixture (Test-NativeContinuationFamiliesRelativePath ([IO.Path]::GetRelativePath($root,$source))) 'native continuation families projection leaves executing checkout'
  $actual=@(Get-ChildItem -LiteralPath $source -File -Force|ForEach-Object {$_.Name}|Sort-Object)
  Assert-Fixture (@(Get-ChildItem -LiteralPath $source -Directory -Force).Count -eq 0 -and $actual.Count -eq 4 -and (($actual -join "`n") -ceq (('control.lua','data-updates.lua','info.json','settings-updates.lua') -join "`n"))) 'native continuation families projection members differ'
  $head=(& git -C $root rev-parse HEAD).Trim()
  Assert-Fixture ($LASTEXITCODE -eq 0 -and $head -cmatch '^[0-9a-f]{40}$') 'native continuation families fixture revision is unavailable'
  $targetInfo=if($providerInstall){'info-provider-install.json'}elseif($target -ceq 'f210'){'info.json'}else{'info-'+$target+'.json'}
  $sourceFiles=@{'info.json'=$targetInfo;'data-updates.lua'='data-updates.lua';'control.lua'='control.lua';'settings-updates.lua'='settings-updates.lua'}
  foreach($actualName in $sourceFiles.Keys){
    $relative='tests/fixtures/native-continuation-families/'+$sourceFiles[$actualName]
    $expectedBlob=(& git -C $root rev-parse ($head+':'+$relative)).Trim()
    $actualBlob=(& git hash-object --no-filters (Join-Path $source $actualName)).Trim()
    Assert-Fixture ($LASTEXITCODE -eq 0 -and $expectedBlob -cmatch '^[0-9a-f]{40}$' -and $actualBlob -ceq $expectedBlob) "native continuation families projected raw member differs: $actualName"
  }
  $info=Get-Content -LiteralPath (Join-Path $source 'info.json') -Raw|ConvertFrom-Json -AsHashtable
  $minimumBase=if($providerInstall){'2.1.25'}else{$expected.line}
  Assert-Fixture ([string]$info.name -ceq 'mir-fixture-native-continuation-families' -and [string]$info.version -ceq $fixtureVersion -and
    [string]$info.factorio_version -ceq $expected.line -and ((@($info.dependencies) -join "`n") -ceq (('base >= '+$minimumBase)+"`n(?) more-infinite-research"))) 'native continuation families fixture metadata differs'
  $effectCategories=@()
  if($plus.Count -eq 1){
    $effectCategories=switch($target){
      'f100' {@('bullet','shotgun-shell','beltfed-bullet')}
      'f110' {@('bullet','shotgun-shell','beltfed-bullet','sniper-shell')}
      'f200' {@('bullet','shotgun-shell','beltfed-bullet','sniper-shell')}
      'f210' {@('bullet','shotgun-shell','beltfed-bullet','box-ammo','sniper-shell')}
    }
  }
  [pscustomobject]@{target=$target;line=$expected.line;legacy=($target -in @('f100','f110'));factorio_plus=($plus.Count -eq 1);source=$source;mir_version=$expected.mir;effect_categories=$effectCategories;provider_install_stage=$ProviderInstallStage;fixture_version=$fixtureVersion}
}

function Assert-NativeContinuationFamiliesWitness($Result,$Fixture,[string]$Stage) {
  $providerInstallStage=if($Fixture.PSObject.Properties['provider_install_stage']){[string]$Fixture.provider_install_stage}else{''}
  if($providerInstallStage -ceq 'source'){
    $representations=@('count-excludes-stored','count-includes-stored')
    Assert-Fixture ($null -ne $Result -and $Stage -in @('initial','reload') -and [string]$Result.target -ceq 'f210' -and
      [string]$Result.provider_install_stage -ceq 'source' -and -not [bool]$Result.source_provider_retained -and
      [int]$Result.foreign_lab_completions -eq 1 -and [int]$Result.mir_lab_completions -eq 0 -and [int]$Result.unit_price_checks -eq 1 -and
      [int]$Result.science_payment_checks -eq 6 -and [bool]$Result.queue_empty -and [int]$Result.force_rows_verified -eq 1 -and
      [string]$Result.science_representation -in $representations -and [bool]$Result.on_load_read_only -eq ($Stage -ceq 'reload') -and
      [bool]$Result.two_cold_reload_witness -eq ($Stage -ceq 'reload')) "native continuation provider-install source $Stage witness differs"
    $payments=@($Result.paid_research)
    Assert-Fixture ($payments.Count -eq 1 -and [string]$payments[0].name -ceq 'weapon-shooting-speed-7' -and
      [string]$payments[0].role -ceq 'foreign' -and [int]$payments[0].price -eq 800 -and [int]$payments[0].expected_price -eq 800 -and
      @($payments[0].science).Count -eq 6) "native continuation provider-install source terms differ"
    foreach($science in @($payments[0].science)){Assert-Fixture ([double]$science.consumed -eq 800 -and [string]$science.representation -in $representations) "native continuation provider-install source science differs"}
    $sourceCategories=@('bullet','shotgun-shell','cannon-shell','rocket','beltfed-bullet','box-ammo','sniper-shell')
    $vectors=@($Result.native_effect_deltas.PSObject.Properties)
    Assert-Fixture ($vectors.Count -eq 1 -and [string]$vectors[0].Name -ceq 'weapon-shooting-speed-7' -and @($vectors[0].Value).Count -eq $sourceCategories.Count) "native continuation provider-install source effects differ"
    for($index=0;$index -lt $sourceCategories.Count;$index++){
      $effect=$vectors[0].Value[$index]
      Assert-Fixture ([string]$effect.type -ceq 'gun-speed' -and [string]$effect.category -ceq [string]$sourceCategories[$index] -and
        [Math]::Abs([double]$effect.per_level-.1) -lt .000001 -and $null -ne $effect.before -and $null -ne $effect.after -and
        [Math]::Abs([double]$effect.after-[double]$effect.before-.1) -lt .000001) "native continuation provider-install source effect differs"
    }
    return
  }
  $rows=if($Fixture.factorio_plus){1}else{6};$foreign=$rows;$mir=$rows*2
  $representations=if($Fixture.target -ceq 'f210'){@('count-excludes-stored','count-includes-stored')}else{@('tool-stack')}
  Assert-Fixture ($null -ne $Result -and $Stage -in @('initial','reload') -and [string]$Result.target -ceq $Fixture.target -and
    [int]$Result.foreign_lab_completions -eq $foreign -and [int]$Result.mir_lab_completions -eq $mir -and
    [int]$Result.unit_price_checks -eq ($foreign+$mir) -and [int]$Result.science_payment_checks -ge ($foreign+$mir) -and
    [bool]$Result.queue_empty -and [int]$Result.force_rows_verified -eq $rows -and [string]$Result.science_representation -in $representations -and
    [bool]$Result.on_load_read_only -eq ($Stage -ceq 'reload') -and [bool]$Result.two_cold_reload_witness -eq ($Stage -ceq 'reload')) "native continuation families $Stage witness differs"
  if($providerInstallStage -ceq 'successor'){
    Assert-Fixture ([string]$Result.provider_install_stage -ceq 'successor' -and [bool]$Result.source_provider_retained) "native continuation provider-install successor did not retain source provider"
  }
  $payments=@($Result.paid_research)
  Assert-Fixture ($payments.Count -eq ($foreign+$mir)) "native continuation families $Stage paid-research rows differ"
  foreach($payment in $payments){
    Assert-Fixture ([string]$payment.name -match '^[a-z0-9-]+$' -and [string]$payment.role -in @('foreign','mir-first','mir-second') -and [int]$payment.price -gt 0 -and [int]$payment.expected_price -eq [int]$payment.price -and @($payment.science).Count -gt 0) "native continuation families $Stage paid-research terms differ"
    foreach($science in @($payment.science)){Assert-Fixture ([string]$science.name -match '^[a-z0-9-]+$' -and [double]$science.consumed -gt 0 -and [string]$science.representation -in $representations) "native continuation families $Stage consumed-science differs"}
  }
  $laser=if($Fixture.target -ceq 'f100'){'laser-turret-speed'}else{'laser-shooting-speed'}
  $expectedPayments=if($Fixture.factorio_plus){@(
    'weapon-shooting-speed-7|foreign|800','weapon-shooting-speed-8|mir-first|1025','weapon-shooting-speed-8|mir-second|1537'
  )}else{@(
    'braking-force-8|foreign|4','braking-force-9|mir-first|8','braking-force-9|mir-second|16',
    'inserter-capacity-bonus-8|foreign|4','inserter-capacity-bonus-9|mir-first|8','inserter-capacity-bonus-9|mir-second|16',
    ($laser+'-8|foreign|4'),($laser+'-9|mir-first|8'),($laser+'-9|mir-second|16'),
    'research-speed-7|foreign|4','research-speed-8|mir-first|8','research-speed-8|mir-second|16',
    'worker-robots-storage-4|foreign|4','worker-robots-storage-5|mir-first|8','worker-robots-storage-5|mir-second|16',
    'weapon-shooting-speed-7|foreign|4','weapon-shooting-speed-8|mir-first|8','weapon-shooting-speed-8|mir-second|16'
  )}
  for($index=0;$index -lt $expectedPayments.Count;$index++){
    $term=$expectedPayments[$index] -split '\|';$payment=$payments[$index]
    Assert-Fixture ([string]$payment.name -ceq $term[0] -and [string]$payment.role -ceq $term[1] -and [int]$payment.price -eq [int]$term[2]) "native continuation families $Stage exact payment differs"
  }
  if($Fixture.factorio_plus){
    $foreignPayment=@($payments|Where-Object {[string]$_.role -ceq 'foreign'})
    Assert-Fixture ($foreignPayment.Count -eq 1 -and [string]$foreignPayment[0].name -ceq 'weapon-shooting-speed-7' -and [int]$foreignPayment[0].price -eq 800 -and @($foreignPayment[0].science).Count -eq 6) "native continuation families $Stage Factorio+ provider terms differ"
    foreach($science in @($foreignPayment[0].science)){Assert-Fixture ([double]$science.consumed -eq 800) "native continuation families $Stage Factorio+ provider science differs"}
    $expectedPacks=@('automation-science-pack','chemical-science-pack','logistic-science-pack','military-science-pack','space-science-pack','utility-science-pack')
    foreach($payment in $payments){
      $actualPacks=@($payment.science|ForEach-Object {[string]$_.name}|Sort-Object)
      Assert-Fixture (($actualPacks -join '|') -ceq ($expectedPacks -join '|')) "native continuation families $Stage Factorio+ payment science inventory differs"
      foreach($science in @($payment.science)){Assert-Fixture ([double]$science.consumed -eq [double]$payment.price) "native continuation families $Stage Factorio+ exact payment differs"}
    }
    $vectors=@($Result.native_effect_deltas.PSObject.Properties)
    Assert-Fixture ($vectors.Count -eq 1 -and [string]$vectors[0].Name -ceq 'weapon-shooting-speed-8') "native continuation families $Stage Factorio+ native vector identity differs"
    $effects=@($vectors[0].Value)
    Assert-Fixture ($effects.Count -eq $Fixture.effect_categories.Count) "native continuation families $Stage Factorio+ native vector count differs"
    for($index=0;$index -lt $effects.Count;$index++){
      Assert-Fixture ([string]$effects[$index].type -ceq 'gun-speed' -and [string]$effects[$index].category -ceq [string]$Fixture.effect_categories[$index] -and [Math]::Abs([double]$effects[$index].per_level-.1) -lt .000001 -and $null -ne $effects[$index].before -and $null -ne $effects[$index].after -and [Math]::Abs([double]$effects[$index].after-[double]$effects[$index].before-.2) -lt .000001) "native continuation families $Stage Factorio+ native effect differs"
    }
  }else{
    $vectors=@($Result.native_effect_deltas.PSObject.Properties)
    Assert-Fixture ($vectors.Count -eq 6) "native continuation families $Stage synthetic native vector count differs"
    $legacy=[string]$Fixture.target -in @('f100','f110')
    $weapon=@('gun-speed|bullet|0.1','gun-speed|shotgun-shell|0.1')
    $inserter=if($legacy){@('inserter-stack-size-bonus||2','stack-inserter-capacity-bonus||4')}else{@('inserter-stack-size-bonus||2','bulk-inserter-capacity-bonus||4')}
    $laserCategory=if($Fixture.target -ceq 'f100'){'laser-turret'}else{'laser'}
    $researchModifier='0.4'
    $expectedVectors=[ordered]@{
      'braking-force-9'=@('train-braking-force-bonus||0.15')
      'inserter-capacity-bonus-9'=$inserter
      'research-speed-8'=@('laboratory-speed||'+$researchModifier)
      'worker-robots-storage-5'=@('worker-robot-storage||1')
      'weapon-shooting-speed-8'=$weapon
    }
    $expectedVectors[$laser+'-9']=@('gun-speed|'+$laserCategory+'|0.5')
    foreach($name in $expectedVectors.Keys){
      $effects=@($Result.native_effect_deltas.$name);$expected=@($expectedVectors[$name])
      Assert-Fixture ($effects.Count -eq $expected.Count) "native continuation families $Stage synthetic native vector count differs: $name"
      for($index=0;$index -lt $expected.Count;$index++){
        $term=$expected[$index] -split '\|';$effect=$effects[$index]
        $category=if($term[1] -ceq ''){$null}else{$term[1]}
        Assert-Fixture ([string]$effect.type -ceq $term[0] -and [string]$effect.category -ceq [string]$category -and [Math]::Abs([double]$effect.per_level-[double]$term[2]) -lt .000001 -and $null -ne $effect.before -and $null -ne $effect.after -and [Math]::Abs([double]$effect.after-[double]$effect.before-2*[double]$term[2]) -lt .000001) "native continuation families $Stage synthetic native effect differs: $name/$index"
      }
    }
  }
}

# The add/remove/return witness is deliberately a single current-engine actor.
# Its four materialized profiles differ only in the declared provider closure
# and the expected input save; the fixture archive and MIR candidate remain
# byte-identical throughout the sequence.
function Get-NativeContinuationProviderRoundtripFixture([string]$Repo,[hashtable]$Profile,[object[]]$ProfileRows,[string[]]$Sources,
  [string]$EngineData,[string]$Engine,[string]$ExpectedMIRSha256,[string]$InputSave,[string]$InputSha) {
  $engineVersion='2.1.25';$engineSha='63787C3E163C6CB78BA3886C2ED27C4605A357A02D18822C547110E16EFF2544'
  $mirVersion='5.0.21060';$fixtureName='mir-fixture-native-continuation-provider-roundtrip';$fixtureVersion='0.1.4'
  $stage=[string]$Profile.stage
  Assert-Fixture ($ExpectedMIRSha256 -cmatch '^[A-Fa-f0-9]{64}$' -and $Profile.schema -eq 1 -and
    [string]$Profile.kind -ceq 'native-continuation-provider-roundtrip' -and [string]$Profile.target -ceq 'f210' -and
    $stage -in @('source','added','removed','return') -and [string]$Profile.factorio_line -ceq '2.1' -and
    [string]$Profile.settings_mode -ceq 'Defaults') 'native continuation provider roundtrip metadata differs'
  Assert-Fixture ($Profile.engine -is [Collections.IDictionary] -and [string]$Profile.engine.version -ceq $engineVersion -and
    [string]$Profile.engine.sha256 -ceq $engineSha) 'native continuation provider roundtrip engine differs'
  $base=Get-Content -LiteralPath (Join-Path $EngineData 'base/info.json') -Raw|ConvertFrom-Json -AsHashtable
  Assert-Fixture ([string]$base.version -ceq $engineVersion -and (Get-FixtureSha $Engine) -ceq $engineSha) 'native continuation provider roundtrip selected engine differs'
  $provider=$stage -in @('added','return')
  Assert-Fixture ((($stage -ceq 'source') -and -not $InputSave -and -not $InputSha) -or
    (($stage -in @('added','removed','return')) -and $InputSave -and $InputSha -cmatch '^[A-Fa-f0-9]{64}$')) 'native continuation provider roundtrip predecessor binding differs'
  $observerName='mir-fixture-mir5-active-mods-observer';$observerVersion='0.1.0';$observerSha='A15A7D628D66953D2E0C4D4FA288F47CBF9C5678327C7EB3D23ADB5DC78331C0'
  $expectedRows=@(('base|'+$engineVersion+'|True'),('more-infinite-research|'+$mirVersion+'|True'))
  if($provider){$expectedRows+=@('factorioplus|2.12.6|True','factorioplus-assets-turrets|1.0.0|True','factorioplus-assets-vehicles|1.0.1|True','birdengineer|1.0.2|True','koboldengineer|1.0.2|True')}
  $expectedRows+=@(($observerName+'|'+$observerVersion+'|True'),($fixtureName+'|'+$fixtureVersion+'|True'))
  $actualRows=@($ProfileRows|ForEach-Object {[string]$_.name+'|'+[string]$_.version+'|'+[string]$_.enabled})
  Assert-Fixture ($actualRows.Count -eq $expectedRows.Count -and (($actualRows -join "`n") -ceq ($expectedRows -join "`n"))) 'native continuation provider roundtrip selected closure differs'
  $archives=$Profile.archive_sha256
  $expectedArchives=[ordered]@{('more-infinite-research_'+$mirVersion+'.zip')=$ExpectedMIRSha256.ToUpperInvariant();($observerName+'_'+$observerVersion+'.zip')=$observerSha;($fixtureName+'_'+$fixtureVersion+'.zip')=$null}
  if($provider){
    $expectedArchives['factorioplus_2.12.6.zip']='3FD7C7937B8BCA6C8A44E7E42E0D983AD8FAD52D5DE23736EDBF9B777AD2BE17'
    $expectedArchives['factorioplus-assets-turrets_1.0.0.zip']='0B9DB63CE2970564EFB81DFE60F06093C7DBCBAA9B78158B044E315ED8FC3DF1'
    $expectedArchives['factorioplus-assets-vehicles_1.0.1.zip']='E4FFC13AC7C597A4D831386A19BB901C04C7DF05CEC240B86E0952BC1D05A3FB'
    $expectedArchives['birdengineer_1.0.2.zip']='8A6C94418E402174BB2F10A5FCF0F1731E99FBB8D083EB807C83164842861E34'
    $expectedArchives['koboldengineer_1.0.2.zip']='B1C5F0ED6D1A156D55A1EF28917F7ACA0676DFD65FD1B6AB94B5203EC2D7A5F3'
  }
  Assert-Fixture ($archives -is [Collections.IDictionary] -and $archives.Count -eq $expectedArchives.Count) 'native continuation provider roundtrip archive inventory differs'
  foreach($name in $expectedArchives.Keys){
    $actual=[string]$archives[$name]
    if($expectedArchives[$name] -eq $null){Assert-Fixture ($actual -cmatch '^[A-F0-9]{64}$') 'native continuation provider roundtrip fixture archive hash differs'}
    else{Assert-Fixture ($actual -ceq [string]$expectedArchives[$name]) "native continuation provider roundtrip archive hash differs: $name"}
  }
  $candidates=@($Sources|ForEach-Object {
    $path=(Resolve-Path -LiteralPath $_).Path;$infoPath=Join-Path $path 'info.json'
    if(Test-Path -LiteralPath $infoPath -PathType Leaf){$info=Get-Content -LiteralPath $infoPath -Raw|ConvertFrom-Json -AsHashtable;if([string]$info.name -ceq $fixtureName){$path}}
  })
  $observers=@($Sources|ForEach-Object {
    $path=(Resolve-Path -LiteralPath $_).Path;$infoPath=Join-Path $path 'info.json'
    if(Test-Path -LiteralPath $infoPath -PathType Leaf){$info=Get-Content -LiteralPath $infoPath -Raw|ConvertFrom-Json -AsHashtable;if([string]$info.name -ceq $observerName -and [string]$info.version -ceq $observerVersion){$path}}
  })
  Assert-Fixture ($Sources.Count -eq 2 -and $candidates.Count -eq 1 -and $observers.Count -eq 1 -and $candidates[0] -cne $observers[0]) 'native continuation provider roundtrip fixture/observer sources differ'
  $root=(Resolve-Path -LiteralPath $Repo).Path;$source=$candidates[0]
  Assert-Fixture (Test-NativeContinuationFamiliesRelativePath ([IO.Path]::GetRelativePath($root,$source))) 'native continuation provider roundtrip projection leaves executing checkout'
  $members=@('control.lua','data-final-fixes.lua','info.json','plan.lua','settings-updates.lua')
  $actual=@(Get-ChildItem -LiteralPath $source -File -Force|ForEach-Object {$_.Name}|Sort-Object)
  Assert-Fixture (@(Get-ChildItem -LiteralPath $source -Directory -Force).Count -eq 0 -and $actual.Count -eq $members.Count -and (($actual -join "`n") -ceq (($members|Sort-Object) -join "`n"))) 'native continuation provider roundtrip projection members differ'
  $head=(& git -C $root rev-parse HEAD).Trim();Assert-Fixture ($LASTEXITCODE -eq 0 -and $head -cmatch '^[0-9a-f]{40}$') 'native continuation provider roundtrip revision is unavailable'
  foreach($name in $members){
    $relative='tests/fixtures/native-continuation-provider-roundtrip/'+$name
    $expectedBlob=(& git -C $root rev-parse ($head+':'+$relative)).Trim();$actualBlob=(& git hash-object --no-filters (Join-Path $source $name)).Trim()
    Assert-Fixture ($LASTEXITCODE -eq 0 -and $expectedBlob -cmatch '^[0-9a-f]{40}$' -and $actualBlob -ceq $expectedBlob) "native continuation provider roundtrip projected raw member differs: $name"
  }
  $info=Get-Content -LiteralPath (Join-Path $source 'info.json') -Raw|ConvertFrom-Json -AsHashtable
  Assert-Fixture ([string]$info.name -ceq $fixtureName -and [string]$info.version -ceq $fixtureVersion -and [string]$info.factorio_version -ceq '2.1' -and
    ((@($info.dependencies) -join "`n") -ceq (('base >= '+$engineVersion)+"`n"+('more-infinite-research = '+$mirVersion)+"`n(?) factorioplus"))) 'native continuation provider roundtrip fixture metadata differs'
  [pscustomobject]@{stage=$stage;provider=$provider;target='f210';source=$source;mir_version=$mirVersion;fixture_name=$fixtureName;fixture_version=$fixtureVersion;observer_name=$observerName;observer_source=$observers[0]}
}

function Assert-NativeContinuationProviderRoundtripWitness($Result,$Fixture,[string]$Stage) {
  $expectMir=if($Fixture.provider){'weapon-shooting-speed-8'}else{''}
  $expectMaximum=if($Fixture.provider){7}else{4294967295}
  $expectOwner=if($Fixture.provider){'factorioplus'}else{'more-infinite-research'}
  Assert-Fixture ($null -ne $Result -and $Stage -in @('initial','reload') -and [string]$Result.target -ceq $Fixture.target -and
    [string]$Result.route -ceq $Fixture.stage -and [bool]$Result.provider_present -eq $Fixture.provider -and
    [string]$Result.canonical_weapon -ceq 'weapon-shooting-speed-7' -and [string]$Result.mir_weapon -ceq $expectMir -and [string]$Result.weapon_7_owner -ceq $expectOwner -and
    [int64]$Result.weapon_7_max_level -eq $expectMaximum -and [bool]$Result.weapon_rows_unresearched -and
    [string]$Result.unrelated_research -ceq 'recipe-prod-research_character_mining_speed-1' -and [int]$Result.unrelated_level -eq 2 -and
    [int]$Result.unrelated_next_price -eq 16 -and [double]$Result.unrelated_paid_units -gt 0 -and [double]$Result.unrelated_paid_units -lt 16 -and
    [string]$Result.current_research -ceq 'recipe-prod-research_character_mining_speed-1' -and
    ((@($Result.research_queue) -join ',') -ceq 'recipe-prod-research_character_mining_speed-1,recipe-prod-research_character_crafting_speed-1') -and
    [bool]$Result.foreign_disabled -and [bool]$Result.foreign_hidden -and [math]::Abs([double]$Result.foreign_saved_progress-.27) -lt .000001 -and
    [string]$Result.foreign_current_research -ceq 'recipe-prod-research_character_crafting_speed-1' -and [math]::Abs([double]$Result.foreign_queue_progress-.42) -lt .000001 -and
    [bool]$Result.on_load_read_only -eq ($Stage -ceq 'reload') -and [bool]$Result.two_cold_reload_witness -eq ($Stage -ceq 'reload')) "native continuation provider roundtrip $Stage witness differs"
  Assert-Fixture ((($Fixture.stage -ceq 'source' -and [int]$Result.abandonment_force_index -eq 0) -or
      ($Fixture.stage -cne 'source' -and [int]$Result.abandonment_force_index -gt 0)) -and
    $Result.abandonment_weapon_rows_uninvested -eq $true -and $Result.abandonment_weapon7_enabled -is [bool] -and
    $Result.abandonment_weapon7_visible -is [bool] -and $Result.abandonment_weapon8_enabled -is [bool] -and
    $Result.abandonment_weapon8_visible -is [bool]) "native continuation provider roundtrip $Stage abandonment-force witness differs"
  $science=@($Result.mining_science)
  Assert-Fixture ($science.Count -eq 2) "native continuation provider roundtrip $Stage mining science rows differ"
  foreach($name in @('military-science-pack','utility-science-pack')){
    $row=@($science|Where-Object {[string]$_.name -ceq $name})
    Assert-Fixture ($row.Count -eq 1 -and [double]$row[0].supplied -eq 32 -and [math]::Abs([double]$row[0].consumed-8-[double]$Result.unrelated_paid_units) -lt .000001 -and [math]::Abs([double]$row[0].remaining-24+[double]$Result.unrelated_paid_units) -lt .000001 -and [string]$row[0].representation -in @('count-excludes-stored','count-includes-stored')) "native continuation provider roundtrip $Stage mining science debit differs: $name"
  }
}

function Assert-LandmarkMIR1SourceWitness($Result,$Fixture,[string]$Stage) {
  Assert-Fixture ($null -ne $Result -and $Fixture.landmark_mir1_source -and $Fixture.stage -ceq 'published' -and $Stage -in @('initial','reload')) 'landmark MIR1 source witness declaration differs'
  $direct=[string]$Fixture.definition.direct
  $queue=@($Result.research_queue)
  Assert-Fixture ([string]$Result.target -ceq [string]$Fixture.target -and [string]$Result.transition_stage -ceq 'published' -and
    [string]$Result.direct -ceq $direct -and [int]$Result.source_direct_lab_completions -eq 1 -and
    [string]$Result.source_direct_origin -ceq 'real-lab-paid' -and [int]$Result.source_direct_paid_science_per_pack -eq 8 -and
    [math]::Abs([double]$Result.mining_bonus-0.05) -lt 0.0000001) "landmark MIR1 $Stage paid source witness differs"
  Assert-Fixture ([string]$Result.current_research -ceq $direct -and [math]::Abs([double]$Result.research_progress-0.42) -lt 0.0000001 -and
    [string]$Result.active_research_origin -ceq 'fixture-seeded' -and [bool]$Result.queue_api -and [bool]$Result.research_queue_enabled -and
    [string]$Result.research_queue_origin -ceq 'fixture-seeded' -and $queue.Count -eq 2 -and [string]$queue[0] -ceq $direct -and [string]$queue[1] -ceq 'braking-force-1') "landmark MIR1 $Stage active queue witness differs"
  Assert-Fixture ([math]::Abs([double]$Result.foreign_saved_progress-0.27) -lt 0.0000001 -and
    [string]$Result.foreign_saved_progress_origin -ceq 'fixture-seeded') "landmark MIR1 $Stage parked foreign witness differs"
}
function Assert-PublishedF100ForwardWitness($Result,$Fixture,[string]$Stage) {
  Assert-Fixture ($Stage -in @('initial','reload') -and $null -ne $Result -and $null -ne $Fixture) 'published F100 forward witness declaration differs'
  Assert-Fixture ([string]$Result.role -ceq [string]$Fixture.role -and [string]$Result.target -ceq [string]$Fixture.target) "published F100 forward $Stage role/target differs"
}
function Read-ActiveFixtureMarker([string]$Text,[string]$Kind,[string]$Stage) {
  Assert-Fixture ($Kind -in @('repair-stress','agriculture-scale') -and $Stage -in @('prepared','start','complete')) 'active fixture marker selector differs'
  $rows=@([regex]::Matches($Text,'\[MIR5_RUNTIME_ACTIVE\] (\{[^\r\n]+\})') | ForEach-Object {$_.Groups[1].Value | ConvertFrom-Json} | Where-Object {
    [string]$_.kind -ceq $Kind -and [string]$_.stage -ceq $Stage
  })
  $expectedStatus=if($Stage -ceq 'complete'){'passed'}else{'pending'}
  Assert-Fixture ($rows.Count -eq 1 -and [string]$rows[0].status -ceq $expectedStatus) "missing unique active $Stage witness for $Kind"
  $rows[0]
}
function Test-HistoricalFixtureSaveComplete([string]$Path) {
  # Early engines do not print the later "Saving finished" message. A closed,
  # readable save with its native level member is their completion boundary;
  # the two actual native reloads below establish loadability separately.
  $stream=$null;$zip=$null
  try {
    $stream=[IO.File]::Open($Path,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::None)
    $zip=[IO.Compression.ZipArchive]::new($stream,[IO.Compression.ZipArchiveMode]::Read)
    $root=[IO.Path]::GetFileNameWithoutExtension($Path)
    foreach($name in @('level.dat','level-init.dat')){
      $entry=$zip.GetEntry($root+'/'+$name)
      if($null -ne $entry -and $entry.Length -gt 0){return $true}
    }
    return $false
  } catch { return $false }
  finally {if($null -ne $zip){$zip.Dispose()};if($null -ne $stream){$stream.Dispose()}}
}
function Read-ConsumerResults([string]$Text,[string]$Stage) {
  $results=[ordered]@{}
  foreach($marker in $ConsumerMarkers){
    Assert-Fixture ($marker -cmatch '^[A-Z][A-Z0-9_]+$') 'consumer marker name is invalid'
    $pattern='\['+[regex]::Escape($marker)+'\] RESULT (\{[^\r\n]+\})'
    $rows=@([regex]::Matches($Text,$pattern) | ForEach-Object {$_.Groups[1].Value | ConvertFrom-Json})
    Assert-Fixture ($rows.Count -eq 1 -and $rows[0].stage -ceq $Stage) "missing unique $Stage consumer witness for $marker"
    $results[$marker]=$rows[0]
  }
  $results
}
function Get-FixtureActiveModsObserver([string]$Name,[object[]]$ProfileRows,[object[]]$FixtureInputs) {
  $name=$Name.Trim()
  if([string]::IsNullOrWhiteSpace($name)){return $null}
  $profileMatches=@($ProfileRows | Where-Object {[string]$_.name -ceq $name})
  Assert-Fixture ($profileMatches.Count -eq 1) 'ActiveModsObserver must appear exactly once in the profile'
  Assert-Fixture ([bool]$profileMatches[0].enabled) 'ActiveModsObserver must be selected exactly once'
  $sourceMatches=@($FixtureInputs | Where-Object {[string]$_.name -ceq $name})
  Assert-Fixture ($sourceMatches.Count -eq 1) 'ActiveModsObserver must be a verified FixtureSources input'
  $source=$sourceMatches[0]
  Assert-Fixture ([string]$profileMatches[0].version -ceq [string]$source.version) 'ActiveModsObserver selected version differs from verified FixtureSources input'
  Assert-Fixture ([string]$source.sha256 -cmatch '^[a-fA-F0-9]{64}$') 'ActiveModsObserver verified archive hash is invalid'
  [ordered]@{name=[string]$source.name;version=[string]$source.version;source=[string]$source.source;archive=[string]$source.archive;sha256=[string]$source.sha256}
}
function Assert-ActiveFixtureSelection([string]$Kind,[object[]]$ProfileRows,[object[]]$MirRows) {
  Assert-Fixture ($Kind -in @('repair-stress','agriculture-scale')) 'active seed kind differs'
  Assert-Fixture ($MirRows.Count -eq 1) 'active seed MIR role differs'
  $selector=if($Kind -ceq 'repair-stress'){'mir-fixture-mir5-repair-stress-active'}else{'mir-fixture-mir5-agriculture-scale-active'}
  $selected=@($ProfileRows | Where-Object {[string]$_.name -ceq $selector -and [bool]$_.enabled})
  Assert-Fixture ($selected.Count -eq 1 -and [string]$selected[0].version -ceq '0.1.0') 'active seed selector differs'
  $baseFixture=if($Kind -ceq 'repair-stress'){'mir-fixture-mir5-repair-stress'}else{'mir-fixture-mir5-agriculture-scale'}
  # Linux 559 is a new measured cohort with newly versioned actors on both arms.
  # Retain independent admission of the earlier, immutable fixture tuples below.
  $baseRows=@($ProfileRows|Where-Object {[string]$_.name-ceq$baseFixture-and[bool]$_.enabled})
  $mirVersion=[string]$MirRows[0].version
  $newRepair=$Kind-ceq'repair-stress'-and(@($baseRows|Where-Object {[string]$_.version-cin@('0.1.1','0.2.5','0.2.6')}).Count-gt0-or$mirVersion-cin@('5.0.21059','5.0.21060'))
  $activeAgricultureArms=@($ProfileRows|Where-Object {
    if(-not[bool]$_.enabled){return $false}
    $name=[string]$_.name
    $version=[string]$_.version
    ($name-ceq($baseFixture+'-arm-published')-and$version-ceq'0.1.1')-or
      ($name-ceq($baseFixture+'-arm-candidate-defaults')-and$version-cin@('0.1.5','0.1.6'))
  })
  $newAgriculture=$Kind-ceq'agriculture-scale'-and(@($baseRows|Where-Object {[string]$_.version-cin@('0.1.6','0.1.7')}).Count-gt0-or$mirVersion-cin@('5.0.21059','5.0.21060')-or$activeAgricultureArms.Count-gt0)
  if($newRepair-or$newAgriculture){
    Assert-Fixture ($mirVersion-cin@('4.7.21002','5.0.21059','5.0.21060')) 'active seed MIR role differs'
    $expected=if($newRepair){if($mirVersion-ceq'4.7.21002'){'0.1.1'}elseif($mirVersion-ceq'5.0.21060'){'0.2.6'}else{'0.2.5'}}elseif($mirVersion-ceq'5.0.21060'-or($mirVersion-ceq'4.7.21002'-and$baseRows.Count-eq1-and[string]$baseRows[0].version-ceq'0.1.7')){'0.1.7'}else{'0.1.6'}
    Assert-Fixture ($baseRows.Count-eq1-and[string]$baseRows[0].version-ceq$expected) 'active seed core differs'
    if($newAgriculture){
      $armRows=@($ProfileRows|Where-Object {[bool]$_.enabled-and([string]$_.name).StartsWith($baseFixture+'-arm-',[StringComparison]::Ordinal)})
      $armName=if($mirVersion-ceq'4.7.21002'){$baseFixture+'-arm-published'}else{$baseFixture+'-arm-candidate-defaults'}
      $armVersion=if($mirVersion-ceq'4.7.21002'){'0.1.1'}elseif($mirVersion-ceq'5.0.21060'){'0.1.6'}else{'0.1.5'}
      Assert-Fixture ($armRows.Count-eq1-and[string]$armRows[0].name-ceq$armName-and[string]$armRows[0].version-ceq$armVersion) 'active agriculture arm differs'
      Assert-Fixture (@($ProfileRows|Where-Object {[bool]$_.enabled-and[string]$_.name-ceq($baseFixture+'-paired')-and[string]$_.version-ceq'0.1.0'}).Count-eq1) '559 active agriculture paired selector differs'
      $tierRows=@($ProfileRows|Where-Object {[bool]$_.enabled-and([string]$_.name).StartsWith($baseFixture+'-matched-tier-',[StringComparison]::Ordinal)})
      Assert-Fixture ($tierRows.Count-eq1-and[string]$tierRows[0].name-cin@(($baseFixture+'-matched-tier-1'),($baseFixture+'-matched-tier-32'),($baseFixture+'-matched-tier-128'))-and[string]$tierRows[0].version-ceq'0.1.0') '559 active agriculture tier differs'
    }
    return
  }
  $expectedBaseVersion=if($Kind -ceq 'repair-stress'){
    if([string]$MirRows[0].version -ceq '4.7.21002'){'0.1.0'}elseif([string]$MirRows[0].version -cin @('5.0.21000','5.0.21001','5.0.21005')){'0.2.0'}elseif([string]$MirRows[0].version -ceq '5.0.21010'){'0.2.1'}elseif([string]$MirRows[0].version -ceq '5.0.21047'){'0.2.2'}elseif([string]$MirRows[0].version -ceq '5.0.21048'){'0.2.3'}elseif([string]$MirRows[0].version -ceq '5.0.21057'){'0.2.4'}else{''}
  }elseif([string]$MirRows[0].version -ceq '5.0.21010'){'0.1.1'}elseif([string]$MirRows[0].version-ceq'5.0.21047'){'0.1.3'}elseif([string]$MirRows[0].version-ceq'5.0.21048'){'0.1.4'}elseif([string]$MirRows[0].version-ceq'5.0.21057'){'0.1.5'}elseif([string]$MirRows[0].version-ceq'4.7.21002'-and@($ProfileRows|Where-Object {[string]$_.name-ceq$baseFixture-and[bool]$_.enabled-and[string]$_.version-ceq'0.1.5'}).Count-eq1){'0.1.5'}elseif([string]$MirRows[0].version-ceq'4.7.21002'-and@($ProfileRows|Where-Object {[string]$_.name-ceq$baseFixture-and[bool]$_.enabled-and[string]$_.version-ceq'0.1.4'}).Count-eq1){'0.1.4'}elseif([string]$MirRows[0].version-ceq'4.7.21002'-and@($ProfileRows|Where-Object {[string]$_.name-ceq$baseFixture-and[bool]$_.enabled-and[string]$_.version-ceq'0.1.3'}).Count-eq1){'0.1.3'}else{'0.1.0'}
  Assert-Fixture (-not [string]::IsNullOrWhiteSpace($expectedBaseVersion)) 'active repair MIR role is unsupported'
  Assert-Fixture (@($ProfileRows | Where-Object {[string]$_.name -ceq $baseFixture -and [bool]$_.enabled -and [string]$_.version -ceq $expectedBaseVersion}).Count -eq 1) 'active seed base fixture differs'
  # The final private R06 comparison uses one matched fixture core for both arms.
  if($Kind-ceq'agriculture-scale'-and[string]$MirRows[0].version-cin@('5.0.21047','5.0.21048','5.0.21057')){
    $expectedArm=if([string]$MirRows[0].version-ceq'5.0.21057'){'0.1.4'}elseif([string]$MirRows[0].version-ceq'5.0.21048'){'0.1.3'}else{'0.1.2'}
    Assert-Fixture (@($ProfileRows|Where-Object {[string]$_.name-ceq'mir-fixture-mir5-agriculture-scale-arm-candidate-defaults'-and[bool]$_.enabled-and[string]$_.version-ceq$expectedArm}).Count-eq1) 'active final agriculture arm differs'
  }
  if($Kind-ceq'agriculture-scale'-and[string]$MirRows[0].version-ceq'4.7.21002'-and$expectedBaseVersion-cin@('0.1.3','0.1.4','0.1.5')){
    Assert-Fixture (@($ProfileRows|Where-Object {[string]$_.name-ceq'mir-fixture-mir5-agriculture-scale-arm-published'-and[bool]$_.enabled-and[string]$_.version-ceq'0.1.0'}).Count-eq1) 'active final published agriculture arm differs'
  }
}
function Get-HistoricalFixtureTarget([string]$Target,[string]$MetadataPath) {
  $allowed=@('f013','f014','f015','f016','f017','f018','f100','f110')
  Assert-Fixture ($Target -in $allowed) 'historical target is unsupported'
  $metadata=(Resolve-Path -LiteralPath $MetadataPath).Path
  $value=Get-Content -LiteralPath $metadata -Raw|ConvertFrom-Json -AsHashtable
  Assert-Fixture ($value.kind -ceq 'MIR5HistoricalNativeFixtureV1' -and $value.schema -eq 1) 'historical fixture metadata differs'
  Assert-Fixture ([string]$value.name -ceq 'mir-fixture-mir5-historical-native' -and [string]$value.version -ceq '0.1.0') 'historical fixture identity differs'
  $selected=$value.targets[$Target]
  Assert-Fixture ($null -ne $selected) 'historical fixture lacks selected target'
  foreach($field in @('factorio_version','minimum_base','mir_version','direct','direct_effect','continuation','continuation_mode')){
    Assert-Fixture ($selected.ContainsKey($field) -and -not [string]::IsNullOrWhiteSpace([string]$selected[$field])) "historical fixture target lacks $field"
  }
  Assert-Fixture ($Target -cmatch '^f(?:013|014|015|016|017|018|100|110)$') 'historical target literal identity differs'
  foreach($field in @('direct','continuation')){
    Assert-Fixture ([string]$selected[$field] -cmatch '^[a-z0-9][a-z0-9_-]*$') "historical target $field is not a literal-safe identifier"
  }
  $sciencePolicy=''
  if($selected.ContainsKey('science_policy')){
    $sciencePolicy=[string]$selected.science_policy
    Assert-Fixture ($sciencePolicy -ceq 'all' -and $Target -in @('f017','f018','f100','f110')) 'historical science policy differs'
  }
  $directScience=@($selected.direct_science)
  Assert-Fixture ($directScience.Count -gt 0) 'historical target lacks direct science'
  foreach($name in $directScience){Assert-Fixture ([string]$name -cmatch '^[a-z0-9][a-z0-9_-]*$') 'historical direct science is not a literal-safe identifier'}
  Assert-Fixture ([double]$selected.direct_effect -gt 0 -and [double]$selected.direct_effect -le 1) 'historical target direct effect differs'
  Assert-Fixture ([string]$selected.continuation_mode -in @('numeric-witness','lab')) 'historical continuation mode differs'
  if([string]$selected.continuation_mode -ceq 'numeric-witness'){
    foreach($field in @('continuation_count','continuation_energy_ticks')){
      Assert-Fixture ($selected.ContainsKey($field) -and [double]$selected[$field] -gt 0 -and [double]$selected[$field] -eq [math]::Floor([double]$selected[$field])) "historical numeric continuation lacks $field"
    }
  }else{
    $continuationScience=@($selected.continuation_science)
    Assert-Fixture ($continuationScience.Count -gt 0) 'historical lab continuation lacks science'
    foreach($name in $continuationScience){Assert-Fixture ([string]$name -cmatch '^[a-z0-9][a-z0-9_-]*$') 'historical continuation science is not a literal-safe identifier'}
  }
  if($Target -ceq 'f018'){
    Assert-Fixture ([string]$selected.factorio_version -ceq '0.18' -and [string]$selected.minimum_base -ceq '0.18.47' -and [string]$selected.mir_version -ceq '5.0.01800') 'F018 historical target identity differs'
    Assert-Fixture ([string]$selected.direct -ceq 'recipe-prod-research_character_mining_speed-1' -and [double]$selected.direct_effect -eq 0.1) 'F018 historical direct contract differs'
    Assert-Fixture ([string]$selected.continuation -ceq 'laser-turret-speed-8' -and [string]$selected.continuation_mode -ceq 'lab') 'F018 historical continuation differs'
    Assert-Fixture ([string]$selected.continuation_settings_family -ceq 'laser-shooting-speed' -and [string]$selected.continuation_gun_speed_ammo -ceq 'laser-turret' -and [double]$selected.continuation_effect_delta -eq 0.01) 'F018 historical continuation effect differs'
    $expectedF018DirectScience=if($sciencePolicy -ceq 'all'){
      @('military-science-pack','utility-science-pack','automation-science-pack','logistic-science-pack','chemical-science-pack','production-science-pack','space-science-pack')
    }else{@('military-science-pack','utility-science-pack')}
    $expectedF018ContinuationScience=if($sciencePolicy -ceq 'all'){
      @('automation-science-pack','chemical-science-pack','logistic-science-pack','military-science-pack','utility-science-pack','production-science-pack','space-science-pack')
    }else{@('automation-science-pack','chemical-science-pack','logistic-science-pack','military-science-pack','utility-science-pack')}
    Assert-Fixture ((@($selected.direct_science) -join "`n") -ceq ($expectedF018DirectScience -join "`n")) 'F018 historical direct science differs'
    Assert-Fixture ((@($selected.continuation_science) -join "`n") -ceq ($expectedF018ContinuationScience -join "`n")) 'F018 historical continuation science differs'
  }
  [pscustomobject][ordered]@{path=$metadata;sha256=Get-FixtureSha $metadata;name=[string]$value.name;version=[string]$value.version;target=$Target;factorio_version=[string]$selected.factorio_version;minimum_base=[string]$selected.minimum_base;mir_version=[string]$selected.mir_version;science_policy=$sciencePolicy;definition=$selected}
}
function Get-HistoricalLoadOnlyTarget([string]$Repo,[string]$Target,[string]$Case,[bool]$Create,[bool]$ConflictingInput,[object[]]$Sources) {
  Assert-Fixture ($Target -cin @('f013','f014','f015','f016','f017','f100','f110') -and $Case -ceq 'historical-load-only' -and $Create -and -not $ConflictingInput -and @($Sources).Count -eq 0) 'historical load-only requires one stable historical target, CreateOnly and no fixture/transition/settings inputs'
  Get-HistoricalFixtureTarget -Target $Target -MetadataPath (Join-Path $Repo 'tests/fixtures/historical-native/metadata.json')
}
function Assert-HistoricalLoadOnlyProfile([Collections.IDictionary]$Profile,[object[]]$Rows,$Target,[string]$MIRSha256) {
  Assert-Fixture ($Profile['target'] -ceq $Target.target -and $Profile['factorio_line'] -ceq $Target.factorio_version -and $Profile['settings_mode'] -ceq 'Defaults') 'historical load-only profile target/settings differ'
  Assert-Fixture ($Profile['engine'] -is [Collections.IDictionary] -and $Profile['engine']['version'] -ceq $Target.minimum_base -and [string]$Profile['engine']['sha256'] -cmatch '^[A-Fa-f0-9]{64}$') 'historical load-only requires the exact minimum engine pin'
  $base=@($Rows|Where-Object {$_['name'] -ceq 'base' -and $_['version'] -ceq $Target.minimum_base -and $_['enabled'] -is [bool] -and $_['enabled']})
  $mir=@($Rows|Where-Object {$_['name'] -ceq 'more-infinite-research' -and $_['enabled'] -is [bool] -and $_['enabled']})
  Assert-Fixture ($Rows.Count -eq 2 -and $base.Count -eq 1 -and $mir.Count -eq 1) 'historical load-only requires exactly enabled Base and MIR'
  $codec=$Target.target.Substring(1)
  Assert-Fixture ([string]$mir[0]['version'] -cmatch ('^5\.[0-9]+\.'+$codec+'[0-9]{2}$')) 'historical load-only MIR edition/version differs'
  $archive='more-infinite-research_'+$mir[0]['version']+'.zip'
  Assert-Fixture ($MIRSha256 -cmatch '^[A-Fa-f0-9]{64}$' -and $Profile['archive_sha256'] -is [Collections.IDictionary] -and $Profile['archive_sha256'].Count -eq 1 -and ([string]$Profile['archive_sha256'][$archive]).ToUpperInvariant() -ceq $MIRSha256.ToUpperInvariant()) 'historical load-only requires the exact sole MIR archive pin'
}
function ConvertTo-HistoricalFixtureTargetLiteral($Fixture) {
  $value=$Fixture.definition
  $lines=[Collections.Generic.List[string]]::new()
  $lines.Add('return {')
  $lines.Add(('  id="{0}",' -f $Fixture.target))
  foreach($field in @('mir_version','direct','continuation','continuation_mode')){
    $lines.Add(('  {0}="{1}",' -f $field,[string]$value[$field]))
  }
  if($Fixture.science_policy -ceq 'all'){$lines.Add('  science_policy="all",')}
  $effect=[double]$value.direct_effect
  $lines.Add(('  direct_effect={0},' -f $effect.ToString('0.################',[Globalization.CultureInfo]::InvariantCulture)))
  if($value.ContainsKey('queue_api') -and [bool]$value.queue_api){$lines.Add('  queue_api=true,')}
  foreach($field in @('continuation_settings_family','continuation_gun_speed_ammo')){
    if($value.ContainsKey($field)){
      Assert-Fixture ([string]$value[$field] -cmatch '^[a-z0-9][a-z0-9_-]*$') "historical target $field is not a literal-safe identifier"
      $lines.Add(('  {0}="{1}",' -f $field,[string]$value[$field]))
    }
  }
  if($value.ContainsKey('continuation_effect_delta')){
    $continuationEffect=[double]$value.continuation_effect_delta
    Assert-Fixture ($continuationEffect -gt 0 -and $continuationEffect -le 1) 'historical continuation effect differs'
    $lines.Add(('  continuation_effect_delta={0},' -f $continuationEffect.ToString('0.################',[Globalization.CultureInfo]::InvariantCulture)))
  }
  $directScience=@($value.direct_science|ForEach-Object {'"'+[string]$_+'"'})
  $lines.Add(('  direct_science={0},' -f ('{'+($directScience -join ',')+'}')))
  if([string]$value.continuation_mode -ceq 'numeric-witness'){
    $lines.Add(('  continuation_count={0},' -f [int64]$value.continuation_count))
    $lines.Add(('  continuation_energy_ticks={0},' -f [int64]$value.continuation_energy_ticks))
  }else{
    $continuationScience=@($value.continuation_science|ForEach-Object {'"'+[string]$_+'"'})
    $lines.Add(('  continuation_science={0},' -f ('{'+($continuationScience -join ',')+'}')))
  }
  $lines.Add('}')
  ($lines -join "`n")+"`n"
}
function Assert-HistoricalFixtureArchive([string]$Archive,[string]$SourceDirectory,$Fixture) {
  Assert-Fixture (Test-Path -LiteralPath $Archive -PathType Leaf) "historical fixture archive is absent: $Archive"
  $source=(Resolve-Path -LiteralPath $SourceDirectory).Path
  $root=$Fixture.name+'_'+$Fixture.version
  $expectedInfo=[ordered]@{
    name=$Fixture.name;version=$Fixture.version;factorio_version=$Fixture.factorio_version
    dependencies=@(('base >= '+$Fixture.minimum_base),('more-infinite-research = '+$Fixture.mir_version))
  }
  $zip=[IO.Compression.ZipFile]::OpenRead($Archive)
  try {
    $files=@($zip.Entries|Where-Object {-not $_.FullName.EndsWith('/')})
    $expected=@(@('control.lua','settings-updates.lua','data-final-fixes.lua','target.lua','target-literal.lua','info.json')|ForEach-Object {$root+'/'+$_}|Sort-Object)
    Assert-Fixture ($files.Count -eq $expected.Count -and ((@($files.FullName|Sort-Object) -join "`n") -ceq ($expected -join "`n"))) 'historical fixture archive membership differs'
    foreach($name in @('control.lua','settings-updates.lua','data-final-fixes.lua','target.lua')){
      $entry=$zip.GetEntry($root+'/'+$name);$path=Join-Path $source $name
      Assert-Fixture ($null -ne $entry -and $entry.Length -eq (Get-Item -LiteralPath $path).Length) "historical fixture member differs: $name"
      $stream=$entry.Open();try{$hash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($stream))}finally{$stream.Dispose()}
      Assert-Fixture ($hash -ceq (Get-FixtureSha $path)) "historical fixture source hash differs: $name"
    }
    $literal=ConvertTo-HistoricalFixtureTargetLiteral $Fixture
    $literalBytes=[Text.UTF8Encoding]::new($false).GetBytes($literal)
    $literalEntry=$zip.GetEntry($root+'/target-literal.lua')
    Assert-Fixture ($null -ne $literalEntry -and $literalEntry.Length -eq $literalBytes.Length) 'historical fixture target literal length differs'
    $literalStream=$literalEntry.Open();try{$literalHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($literalStream))}finally{$literalStream.Dispose()}
    $expectedLiteralHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($literalBytes))
    Assert-Fixture ($literalHash -ceq $expectedLiteralHash) 'historical fixture target literal hash differs'
    $infoEntry=$zip.GetEntry($root+'/info.json');Assert-Fixture ($null -ne $infoEntry -and $infoEntry.Length -le 64KB) 'historical fixture info is absent'
    $reader=[IO.StreamReader]::new($infoEntry.Open());try{$info=$reader.ReadToEnd()|ConvertFrom-Json -AsHashtable}finally{$reader.Dispose()}
    Assert-Fixture ([string]$info.name -ceq $expectedInfo.name -and [string]$info.version -ceq $expectedInfo.version -and [string]$info.factorio_version -ceq $expectedInfo.factorio_version) 'historical fixture info identity differs'
    foreach($field in @('title','author')){
      Assert-Fixture ($info.ContainsKey($field) -and $info[$field] -is [string] -and -not [string]::IsNullOrWhiteSpace($info[$field])) "historical fixture info $field must be a nonempty string"
    }
    Assert-Fixture ((@($info.dependencies) -join "`n") -ceq ($expectedInfo.dependencies -join "`n")) 'historical fixture dependencies differ'
  } finally {$zip.Dispose()}
}
function Get-HistoricalTransitionFixtureTarget([string]$Target,[string]$MetadataPath,[string]$Stage) {
  $expectedTargets=[ordered]@{
    f013=@{factorio_version='0.13';published_mir_version='4.7.01302';mir_version='5.0.01300'}
    f014=@{factorio_version='0.14';published_mir_version='4.7.01402';mir_version='5.0.01400'}
    f015=@{factorio_version='0.15';published_mir_version='4.7.01502';mir_version='5.0.01500'}
    f016=@{factorio_version='0.16';published_mir_version='4.7.01602';mir_version='5.0.01600'}
    f017=@{factorio_version='0.17';published_mir_version='4.7.01702';mir_version='5.0.01700'}
    f018=@{factorio_version='0.18';published_mir_version='1.8.0';mir_version='5.0.01800'}
    f100=@{factorio_version='1.0';published_mir_version='4.7.10002';mir_version='5.0.10000'}
    f110=@{factorio_version='1.1';published_mir_version='4.7.11002';mir_version='5.0.11000'}
  }
  $metadata=(Resolve-Path -LiteralPath $MetadataPath).Path
  $value=Get-Content -LiteralPath $metadata -Raw|ConvertFrom-Json -AsHashtable
  Assert-Fixture ($value.kind -ceq 'MIR5HistoricalTransitionFixtureV1' -and $value.schema -eq 1) 'historical transition fixture metadata differs'
  $landmarkMir1Source=$value.ContainsKey('landmark_origin')
  $expectedFixtureVersion=if($landmarkMir1Source){'0.1.1'}else{'0.1.0'}
  Assert-Fixture ([string]$value.name -ceq 'mir-fixture-mir5-historical-transition' -and [string]$value.version -ceq $expectedFixtureVersion) 'historical transition fixture identity differs'
  if($landmarkMir1Source){
    Assert-Fixture (-not $value.ContainsKey('predecessor_release') -and [string]$value.landmark_origin -ceq 'mir1-final-source-r01') 'landmark MIR1 transition origin differs'
    Assert-Fixture ($value.origin_receipt -is [Collections.IDictionary] -and
      [string]$value.origin_receipt.path -ceq 'spec/evidence/mir5-landmark-mir1-public-origins-r01.json' -and
      [string]$value.origin_receipt.sha256 -ceq 'D506BE2A49C8EAA6B43B21BF5134AEDC6C748C11CDD9289D90830F0859262965') 'landmark MIR1 origin receipt differs'
    $expectedTargets=[ordered]@{
      f100=@{factorio_version='1.0';minimum_base='1.0.0';published_mir_version='1.8.9';published_source_commit='8cdc87db5a686b12b1aa3c6f432ae8e4b74a4309';published_release_id=370983676;published_asset_id=515435107;published_archive_sha256='F9A7C245A12763362FB4A838FD9560C3AFE29FE0166E7E575617A26CB7F8B51A'}
      f110=@{factorio_version='1.1';minimum_base='1.1.110';published_mir_version='1.9.9';published_source_commit='2243cfd31c0d6c575782c5b004514c3845d1907c';published_release_id=370983669;published_asset_id=515435068;published_archive_sha256='E250F85BE20DE647112F7D2F96209CEA00774AEE7DCADE262291F1123B2F6843'}
    }
    Assert-Fixture ((@($value.targets.Keys|Sort-Object)-join ',') -ceq 'f100,f110') 'landmark MIR1 transition target set differs'
  }
  $predecessorRelease=$null
  if($value.ContainsKey('predecessor_release')){
    Assert-Fixture (-not $landmarkMir1Source) 'historical transition origin selectors conflict'
    Assert-Fixture ($value.predecessor_release -is [string] -and $value.predecessor_release -ceq 'v4.7.3') 'historical transition predecessor release is unsupported'
    Assert-Fixture ($value.ContainsKey('published_release_id') -and (($value.published_release_id -is [int]) -or ($value.published_release_id -is [long])) -and [long]$value.published_release_id -eq 422732162) 'historical transition published release id differs'
    Assert-Fixture ($value.ContainsKey('published_tag_source') -and $value.published_tag_source -is [string] -and $value.published_tag_source -ceq '8643cc91bc915e008556a5315dbb0a743247e7ab') 'historical transition published tag source differs'
    $predecessorRelease=[string]$value.predecessor_release
    $expected473TargetSets=[ordered]@{
      'f013,f014,f015,f016'=[ordered]@{
        f013=@{factorio_version='0.13';published_mir_version='4.7.01303';mir_version='5.0.01300';published_archive_sha256='3918B10A0902FABD09BEA6D1F0E7EFF06B20B84F3D8CC5EC73E36FEDAAE64D4D'}
        f014=@{factorio_version='0.14';published_mir_version='4.7.01403';mir_version='5.0.01400';published_archive_sha256='85C7798BD6DC80FAA021AB0F33519B57A740B8D3969E695A82BA55634BA1C87A'}
        f015=@{factorio_version='0.15';published_mir_version='4.7.01503';mir_version='5.0.01500';published_archive_sha256='0F8DD4DD21B8D1542FF5EDF96FDC38F75C9AB3CE577DF29C5E9DE99E0643B510'}
        f016=@{factorio_version='0.16';published_mir_version='4.7.01603';mir_version='5.0.01600';published_archive_sha256='DAC63B9B14278C952B1020F9AE600C1437A9812C79CBBA17DE3CB15AF0CED6BD'}
      }
      'f017,f100'=[ordered]@{
        f017=@{factorio_version='0.17';minimum_base='0.17.79';published_mir_version='4.7.01703';mir_version='5.0.01700';published_archive_sha256='9BCF1813BBDCBBD90088D74672CEF639FBC96689604673E529CF3AA8FC8D89AF'}
        f100=@{factorio_version='1.0';minimum_base='1.0.0';published_mir_version='4.7.10003';mir_version='5.0.10000';published_archive_sha256='C04F3543EBF99D2B76B2C9193EA0886381B7CDDF2F2C1610310E7961B24BE0E1'}
      }
    }
    $targetSet=@($value.targets.Keys|Sort-Object)-join ','
    Assert-Fixture ($expected473TargetSets.Contains($targetSet)) '4.7.3 historical transition target set differs'
    $expectedTargets=$expected473TargetSets[$targetSet]
  }
  $allowed=@($expectedTargets.Keys)
  Assert-Fixture ($Target -in $allowed) 'historical transition target is unsupported'
  Assert-Fixture ($Stage -in $(if($landmarkMir1Source){@('published')}else{@('published','mir5')})) 'historical transition stage is unsupported'
  $selected=$value.targets[$Target]
  Assert-Fixture ($null -ne $selected) 'historical transition fixture lacks selected target'
  $requiredFields=@('factorio_version','minimum_base','published_mir_version','published_archive_sha256','direct','direct_effect','successor_mode')
  if(-not $landmarkMir1Source){$requiredFields+=,'mir_version'}
  foreach($field in $requiredFields){
    Assert-Fixture ($selected.ContainsKey($field) -and -not [string]::IsNullOrWhiteSpace([string]$selected[$field])) "historical transition target lacks $field"
  }
  $expected=$expectedTargets[$Target]
  Assert-Fixture ([string]$selected.factorio_version -ceq [string]$expected.factorio_version) 'historical transition factorio version differs'
  if($expected.ContainsKey('minimum_base')){Assert-Fixture ([string]$selected.minimum_base -ceq [string]$expected.minimum_base) 'historical transition minimum base differs'}
  if($landmarkMir1Source){
    foreach($field in @('published_source_commit','published_release_id','published_asset_id','published_archive_sha256')){
      Assert-Fixture ($selected.ContainsKey($field) -and [string]$selected[$field] -ceq [string]$expected[$field]) "landmark MIR1 $field differs"
    }
    Assert-Fixture (-not $selected.ContainsKey('mir_version') -and -not $selected.ContainsKey('mir5_archive_sha256')) 'landmark MIR1 source declares a successor'
  }
  $successorVersion=if($landmarkMir1Source){$null}else{[string]$selected.mir_version}
  $successorMatches=$landmarkMir1Source -or $successorVersion -ceq $expected.mir_version
  $successorHash=''
  if($null -ne $predecessorRelease -and $selected.ContainsKey('mir5_archive_sha256')){
    # Preserve the original fixture version unless an exact same-edition successor is pinned.
    $editionPrefix=$expected.mir_version.Substring(0,$expected.mir_version.Length-2)
    $successorMatches=$successorVersion -cmatch ('\A'+[regex]::Escape($editionPrefix)+'[0-9]{2}\z')
    Assert-Fixture ($selected.mir5_archive_sha256 -is [string] -and $selected.mir5_archive_sha256 -cmatch '\A[A-Fa-f0-9]{64}\z') 'historical transition MIR5 archive hash differs'
    $successorHash=$selected.mir5_archive_sha256.ToUpperInvariant()
  }
  Assert-Fixture ([string]$selected.published_mir_version -ceq [string]$expected.published_mir_version -and $successorMatches) 'historical transition MIR versions differ'
  Assert-Fixture ([string]$selected.published_archive_sha256 -cmatch '^[A-Fa-f0-9]{64}$') 'historical transition published archive hash differs'
  if($null -ne $predecessorRelease -or $landmarkMir1Source){Assert-Fixture ([string]$selected.published_archive_sha256 -ceq [string]$expected.published_archive_sha256) 'historical transition published archive hash differs'}
  Assert-Fixture ([string]$selected.direct -cmatch '^[a-z0-9][a-z0-9_-]*$') 'historical transition direct is not a literal-safe identifier'
  $directScience=@($selected.direct_science)
  Assert-Fixture ($directScience.Count -gt 0) 'historical transition target lacks direct science'
  foreach($name in $directScience){Assert-Fixture ([string]$name -cmatch '^[a-z0-9][a-z0-9_-]*$') 'historical transition direct science is not a literal-safe identifier'}
  Assert-Fixture ([double]$selected.direct_effect -gt 0 -and [double]$selected.direct_effect -le 1) 'historical transition direct effect differs'
  $expectedMode=if($Target -in @('f013','f014')){'preservation-only'}else{'lab'}
  Assert-Fixture ([string]$selected.successor_mode -ceq $expectedMode) 'historical transition successor mode differs'
  $queue=[bool]($selected.ContainsKey('queue_api') -and $selected.queue_api)
  if($expectedMode -ceq 'lab'){
    Assert-Fixture ($selected.ContainsKey('partial_progress') -and [double]$selected['partial_progress'] -gt 0 -and [double]$selected['partial_progress'] -lt 1) 'historical transition partial progress differs'
  }else{
    Assert-Fixture (-not $selected.ContainsKey('partial_progress') -and -not $queue -and -not $selected.ContainsKey('queue_probe')) 'preservation-only historical transition declares successor state'
  }
  if($queue){
    Assert-Fixture ($selected.ContainsKey('queue_probe') -and [string]$selected['queue_probe'] -cmatch '^[a-z0-9][a-z0-9_-]*$') 'historical transition queue probe is not a literal-safe identifier'
  }elseif($selected.ContainsKey('queue_probe')){throw '[mir5-native-fixture] historical transition non-queue target declares a queue probe'}
  if($Target -ceq 'f018'){
    Assert-Fixture ([string]$selected.published_archive_sha256 -ceq 'D785E6EBE7A72E6E9F01A3F89774A6AA30479430410447F603FEF1E0B9BD7B24') 'F018 historical transition published archive hash differs'
    Assert-Fixture ([string]$selected.mir5_archive_sha256 -ceq '7803FC661DEFA441D1E9D508D1CA80029E619201BBECB0BF113D60D3D3ABEEB9') 'F018 historical transition MIR5 archive hash differs'
    $successorHash=[string]$selected.mir5_archive_sha256
    Assert-Fixture ($selected.ContainsKey('foreign_force_name') -and [string]$selected.foreign_force_name -ceq 'mir5-historical-transition-foreign') 'F018 historical transition foreign force differs'
    Assert-Fixture ($selected.ContainsKey('foreign_saved_progress') -and [double]$selected.foreign_saved_progress -gt 0 -and [double]$selected.foreign_saved_progress -lt 1) 'F018 historical transition foreign progress differs'
    Assert-Fixture ([string]$selected.published_unit_count_formula -ceq '8000 * 2^(L-1)' -and [string]$selected.mir5_unit_count_formula -ceq '1*(8000*2^(L-1))') 'F018 historical transition cost contract differs'
  }elseif($landmarkMir1Source){
    Assert-Fixture ($selected.ContainsKey('foreign_force_name') -and [string]$selected.foreign_force_name -ceq 'mir5-landmark-mir1-source-foreign') 'landmark MIR1 foreign force differs'
    Assert-Fixture ($selected.ContainsKey('foreign_saved_progress') -and [double]$selected.foreign_saved_progress -eq 0.27) 'landmark MIR1 foreign progress differs'
    Assert-Fixture ([string]$selected.landmark_unit_count_formula -ceq '8*2^(L-1)' -and [double]$selected.landmark_unit_time -eq 1 -and [double]$selected.landmark_paid_science_per_pack -eq 8) 'landmark MIR1 real-payment unit differs'
    $expectedSettings=[ordered]@{
      'ips-cost-base-research_character_mining_speed'=8
      'ips-cost-growth-research_character_mining_speed'=2
      'ips-research-time-research_character_mining_speed'=1
    }
    Assert-Fixture ($selected.landmark_source_settings -is [Collections.IDictionary] -and $selected.landmark_source_settings.Count -eq $expectedSettings.Count) 'landmark MIR1 settings differ'
    foreach($name in $expectedSettings.Keys){
      Assert-Fixture ($selected.landmark_source_settings.ContainsKey($name) -and [double]$selected.landmark_source_settings[$name] -eq [double]$expectedSettings[$name]) "landmark MIR1 setting differs: $name"
    }
  }elseif($selected.ContainsKey('foreign_force_name') -or $selected.ContainsKey('foreign_saved_progress') -or $selected.ContainsKey('published_unit_count_formula') -or $selected.ContainsKey('mir5_unit_count_formula')){
    throw '[mir5-native-fixture] non-F018 historical transition declares F018-only state'
  }
  $version=if($Stage -ceq 'published'){[string]$selected.published_mir_version}else{$successorVersion}
  $archiveHash=if($Stage -ceq 'published'){[string]$selected.published_archive_sha256}else{$successorHash}
  [pscustomobject][ordered]@{path=$metadata;sha256=Get-FixtureSha $metadata;name=[string]$value.name;version=[string]$value.version;target=$Target;stage=$Stage;factorio_version=[string]$selected.factorio_version;minimum_base=[string]$selected.minimum_base;mir_version=$version;archive_sha256=$archiveHash;landmark_mir1_source=$landmarkMir1Source;successor_mir_version=$successorVersion;definition=$selected}
}
function ConvertTo-HistoricalTransitionFixtureTargetLiteral($Fixture) {
  $value=$Fixture.definition
  $lines=[Collections.Generic.List[string]]::new()
  $lines.Add('return {')
  $lines.Add(('  id="{0}",' -f [string]$Fixture.target))
  foreach($field in @('stage','mir_version')){$lines.Add(('  {0}="{1}",' -f $field,[string]$Fixture.$field))}
  $lines.Add(('  direct="{0}",' -f [string]$value.direct))
  $lines.Add(('  direct_effect={0},' -f ([double]$value.direct_effect).ToString('0.################',[Globalization.CultureInfo]::InvariantCulture)))
  $lines.Add(('  successor_mode="{0}",' -f [string]$value.successor_mode))
  if([string]$value.successor_mode -ceq 'lab'){$lines.Add(('  partial_progress={0},' -f ([double]$value.partial_progress).ToString('0.################',[Globalization.CultureInfo]::InvariantCulture)))}
  $science=@($value.direct_science|ForEach-Object {'"'+[string]$_+'"'})
  $lines.Add(('  direct_science={0},' -f ('{'+($science -join ',')+'}')))
  if($Fixture.landmark_mir1_source){
    $lines.Add('  landmark_mir1_source=true,')
    $lines.Add(('  landmark_unit_count_formula="{0}",' -f [string]$value.landmark_unit_count_formula))
    $lines.Add(('  landmark_unit_time={0},' -f ([double]$value.landmark_unit_time).ToString('0.################',[Globalization.CultureInfo]::InvariantCulture)))
    $lines.Add(('  landmark_paid_science_per_pack={0},' -f ([double]$value.landmark_paid_science_per_pack).ToString('0.################',[Globalization.CultureInfo]::InvariantCulture)))
    $settings=@($value.landmark_source_settings.Keys|Sort-Object|ForEach-Object {
      ('["{0}"]={1}' -f $_,([double]$value.landmark_source_settings[$_]).ToString('0.################',[Globalization.CultureInfo]::InvariantCulture))
    })
    $lines.Add(('  landmark_source_settings={0},' -f ('{'+($settings -join ',')+'}')))
  }
  if($value.ContainsKey('queue_api') -and [bool]$value.queue_api){
    $lines.Add('  queue_api=true,')
    $lines.Add(('  queue_probe="{0}",' -f [string]$value.queue_probe))
  }
  if([string]$Fixture.target -ceq 'f018' -or $Fixture.landmark_mir1_source){
    $lines.Add(('  foreign_force_name="{0}",' -f [string]$value.foreign_force_name))
    $lines.Add(('  foreign_saved_progress={0},' -f ([double]$value.foreign_saved_progress).ToString('0.################',[Globalization.CultureInfo]::InvariantCulture)))
  }
  $lines.Add('}')
  ($lines -join "`n")+"`n"
}
function Assert-HistoricalTransitionFixtureArchive([string]$Archive,[string]$SourceDirectory,$Fixture) {
  Assert-Fixture (Test-Path -LiteralPath $Archive -PathType Leaf) "historical transition fixture archive is absent: $Archive"
  $source=(Resolve-Path -LiteralPath $SourceDirectory).Path
  $root=$Fixture.name+'_'+$Fixture.version
  $expectedInfo=[ordered]@{
    name=$Fixture.name;version=$Fixture.version;factorio_version=$Fixture.factorio_version
    dependencies=@(('base >= '+$Fixture.minimum_base),('more-infinite-research = '+$Fixture.mir_version))
  }
  $zip=[IO.Compression.ZipFile]::OpenRead($Archive)
  try {
    $files=@($zip.Entries|Where-Object {-not $_.FullName.EndsWith('/')})
    $expected=@(@('control.lua','settings-updates.lua','data-final-fixes.lua','target.lua','target-literal.lua','info.json')|ForEach-Object {$root+'/'+$_}|Sort-Object)
    Assert-Fixture ($files.Count -eq $expected.Count -and ((@($files.FullName|Sort-Object) -join "`n") -ceq ($expected -join "`n"))) 'historical transition fixture archive membership differs'
    foreach($name in @('control.lua','settings-updates.lua','data-final-fixes.lua','target.lua')){
      $entry=$zip.GetEntry($root+'/'+$name);$path=Join-Path $source $name
      Assert-Fixture ($null -ne $entry -and $entry.Length -eq (Get-Item -LiteralPath $path).Length) "historical transition fixture member differs: $name"
      $stream=$entry.Open();try{$hash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($stream))}finally{$stream.Dispose()}
      Assert-Fixture ($hash -ceq (Get-FixtureSha $path)) "historical transition fixture source hash differs: $name"
    }
    $literal=ConvertTo-HistoricalTransitionFixtureTargetLiteral $Fixture
    $literalBytes=[Text.UTF8Encoding]::new($false).GetBytes($literal)
    $literalEntry=$zip.GetEntry($root+'/target-literal.lua')
    Assert-Fixture ($null -ne $literalEntry -and $literalEntry.Length -eq $literalBytes.Length) 'historical transition fixture target literal length differs'
    $literalStream=$literalEntry.Open();try{$literalHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($literalStream))}finally{$literalStream.Dispose()}
    $expectedLiteralHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($literalBytes))
    Assert-Fixture ($literalHash -ceq $expectedLiteralHash) 'historical transition fixture target literal hash differs'
    $infoEntry=$zip.GetEntry($root+'/info.json');Assert-Fixture ($null -ne $infoEntry -and $infoEntry.Length -le 64KB) 'historical transition fixture info is absent'
    $reader=[IO.StreamReader]::new($infoEntry.Open());try{$info=$reader.ReadToEnd()|ConvertFrom-Json -AsHashtable}finally{$reader.Dispose()}
    Assert-Fixture ([string]$info.name -ceq $expectedInfo.name -and [string]$info.version -ceq $expectedInfo.version -and [string]$info.factorio_version -ceq $expectedInfo.factorio_version) 'historical transition fixture info identity differs'
    foreach($field in @('title','author')){
      Assert-Fixture ($info.ContainsKey($field) -and $info[$field] -is [string] -and -not [string]::IsNullOrWhiteSpace($info[$field])) "historical transition fixture info $field must be a nonempty string"
    }
    Assert-Fixture ((@($info.dependencies) -join "`n") -ceq ($expectedInfo.dependencies -join "`n")) 'historical transition fixture dependencies differ'
  } finally {$zip.Dispose()}
}
function New-HistoricalFixtureServerSettings([string]$Path,[string]$EngineData,[string]$FactorioVersion) {
  Assert-Fixture ($FactorioVersion -in @('0.13','0.14','0.15','0.16','0.17','0.18','1.0','1.1')) 'historical server target differs'
  $settings=Get-Content -LiteralPath (Join-Path $EngineData 'server-settings.example.json') -Raw | ConvertFrom-Json -AsHashtable
  $settings.name='MIR private historical fixture'
  $settings.description=''
  $settings.visibility=if($FactorioVersion -ceq '0.13'){'hidden'}else{@{public=$false;lan=$false}}
  foreach($field in @('username','password','token')){$settings[$field]=''}
  foreach($field in @('verify_user_identity','require_user_verification')){
    if($settings.ContainsKey($field)){$settings[$field]=$false}
  }
  $settings.auto_pause=$false
  [IO.File]::WriteAllText($Path,($settings|ConvertTo-Json -Depth 10)+"`n",[Text.UTF8Encoding]::new($false))
  $arguments=@('--server-settings',$Path)
  # F013 uses a CLI switch rather than the later auto_pause JSON field. Its
  # binary has no --bind option; hidden visibility keeps it unadvertised.
  if($FactorioVersion -ceq '0.13'){$arguments+='--no-auto-pause'}
  else{$arguments+=@('--bind','127.0.0.1')}
  [pscustomobject][ordered]@{path=$Path;sha256=Get-FixtureSha $Path;visibility=$settings.visibility;auto_pause=$false;arguments=$arguments}
}
function New-ModernFixtureServerSettings([string]$Path,[string]$EngineData) {
  $template=Join-Path $EngineData 'server-settings.example.json'
  $settings=Get-Content -LiteralPath $template -Raw | ConvertFrom-Json -AsHashtable
  $settings.name='MIR private native fixture'
  $settings.description=''
  $settings.visibility=@{public=$false;lan=$false}
  $settings.username='';$settings.password='';$settings.token='';$settings.game_password=''
  $settings.require_user_verification=$false
  $settings.auto_pause=$false
  $settings.autosave_interval=0
  $settings.max_players=1
  [IO.File]::WriteAllText($Path,($settings | ConvertTo-Json -Depth 10),[Text.UTF8Encoding]::new($false))
  [pscustomobject][ordered]@{template=$template;template_sha256=Get-FixtureSha $template;path=$Path;sha256=Get-FixtureSha $Path}
}
function New-FixtureLoopbackRconPort {
  $listener=[Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback,0)
  try {
    $listener.Start()
    return [int]$listener.LocalEndpoint.Port
  } finally {$listener.Stop()}
}
function Invoke-FixtureStage([string]$Name,[string[]]$StageArguments,[scriptblock]$Completion=$null) {
  $live=Join-Path $writeData 'factorio-current.log'
  if(Test-Path -LiteralPath $live){Remove-Item -LiteralPath $live}
  $arguments=@('--config',$config,'--mod-directory',$activation.library,'--no-log-rotation')
  if(-not $historicalProcess){
    $arguments+=@(Get-MIRNativeAudioArguments -Headless:$Headless)
  }elseif(-not $historical -or $historicalFixture.factorio_version -notin @('0.13','0.14')){
    # Keep the older-engine exception tied to the historical fixture metadata;
    # the F110 published source leg is an explicit 1.1 process-mode caller.
    $arguments+=@(Get-MIRNativeAudioArguments -Headless:$Headless)
  }
  $arguments+=$StageArguments
  # Historical process modes keep their separately qualified log protocol.
  Assert-MIRLibraryLaunch -Activation $activation -FactorioBin $engine -Arguments $arguments -RequireLoadedSelection:(-not $historicalProcess) -ActiveModsObserver $activeModsObserverName -WriteStoragePolicy $resources.policy
  if($IsLinux -and $historicalProcessVersion -ceq "0.14"){
    # Factorio 0.14 checks removal of this scratch directory at each launch.
    [IO.Directory]::CreateDirectory((Join-Path $writeData 'temp/currently-playing')) | Out-Null
  }
  # Completed host parsing/interop allocations need not occupy commit while a
  # later native stage waits for admission. Keep every governor limit intact.
  [GC]::Collect(); [GC]::WaitForPendingFinalizers(); [GC]::Collect()
  $native=Invoke-MIRNativeProbeFactorioProcess -Context $resources -FilePath $engine -Arguments $arguments -TimeoutSeconds $TimeoutSeconds -CompletionPredicate $Completion -AdmissionWaitSeconds $AdmissionWaitSeconds -AdmissionPhase ('fixture-'+$Name)
  $log=Join-Path $resources.root ($Name+'.factorio.log')
  Assert-Fixture (Test-Path -LiteralPath $live -PathType Leaf) "$Name native log absent"
  Copy-Item -LiteralPath $live -Destination $log
  foreach($path in @($log,$native.stdout,$native.stderr)){Assert-FixtureLog ([IO.File]::ReadAllText($path))}
  Assert-Fixture ($native.result.passed -and -not $native.result.timed_out) "$Name process failed"
  if($null -ne $Completion){
    Assert-Fixture $native.result.completion_predicate_observed "$Name exited before a live completion"
  }else{
    Assert-Fixture ($native.result.exit_code -eq 0) "$Name natural exit was not zero"
  }
  [ordered]@{process=$native;log=$log;log_sha256=Get-FixtureSha $log;loaded_selection=Assert-MIRLibraryLoadedSelection -Activation $activation -LogPath $log -LatestInvocation -ActiveModsObserver $activeModsObserverName}
}

$repo=(Resolve-Path -LiteralPath $RepoRoot).Path
$library=(Resolve-Path -LiteralPath $ArchiveLibrary).Path
$engine=(Resolve-Path -LiteralPath $FactorioBin).Path
$activeModsObserverName=$ActiveModsObserver.Trim()
$engineData=Join-Path (Get-Item -LiteralPath $engine).Directory.Parent.Parent.FullName 'data'
$historical=-not [string]::IsNullOrWhiteSpace($HistoricalTarget)
$historicalLoad=[bool]$HistoricalLoadOnly
Assert-Fixture ($historicalLoad -or $FixtureSources.Count -gt 0) 'a fixture source is required outside historical load-only'
$historicalTransition=-not [string]::IsNullOrWhiteSpace($HistoricalTransitionStage)
$f110PublishedCrossSource=[bool]$F110PublishedCrossSource
$f110SameEditionSuccessor=[bool]$F110SameEditionSuccessor
$landmarkMIR1F110F210Successor=[bool]$LandmarkMIR1F110F210Successor
$laserTransition=-not [string]::IsNullOrWhiteSpace($F100F110LaserStage)
$publishedF100Forward=-not [string]::IsNullOrWhiteSpace($PublishedF100ForwardStage)
Assert-Fixture (-not ($f110PublishedCrossSource -and $f110SameEditionSuccessor)) 'select only one F110 transition stage'
Assert-Fixture (-not ($landmarkMIR1F110F210Successor -and ($f110PublishedCrossSource -or $f110SameEditionSuccessor -or $historical -or $historicalTransition -or $laserTransition -or $publishedF100Forward))) 'landmark F110 F210 successor is exclusive'
$historicalProcess=$historical -or $f110PublishedCrossSource -or $f110SameEditionSuccessor -or $laserTransition
if($publishedF100Forward){$historicalProcess=$PublishedF100ForwardStage -cne 'f210'}
$historicalProcessVersion=''
$historicalFixture=$null
$landmarkMIR1F110SourceSettings=$null
$activeSeed=[bool]$ActiveSeedOnly
if($activeSeed){
  Assert-Fixture ($ActiveSeedKind -in @('repair-stress','agriculture-scale')) 'active seed kind differs'
  Assert-Fixture (-not $historical -and -not $historicalTransition -and -not $f110PublishedCrossSource -and -not $f110SameEditionSuccessor -and -not $landmarkMIR1F110F210Successor -and -not $laserTransition -and -not $publishedF100Forward -and -not $CreateOnly -and -not $MIRAbsent) 'active seed requires a modern installed-MIR fixture run'
  Assert-Fixture (-not $InputSavePath -and -not $ExpectedInputSaveSha256) 'active seed must begin from its own fresh fixture save'
  $expectedCase=if($ActiveSeedKind -ceq 'repair-stress'){'repair-stress-active'}else{'agriculture-scale-active'}
  Assert-Fixture ($CaseName -ceq $expectedCase) 'active seed case differs'
}
if($historicalLoad){
  $conflictingInput=$publishedF100Forward -or $laserTransition -or $historicalTransition -or $f110PublishedCrossSource -or $f110SameEditionSuccessor -or $landmarkMIR1F110F210Successor -or $activeSeed -or $ActiveSeedKind -or $MIRAbsent -or $InputSavePath -or $ExpectedInputSaveSha256 -or $SettingsPath -or $SettingsSha256 -or $LandmarkMIR1SourceSettingsPath -or $LandmarkMIR1SourceSettingsSha256 -or $activeModsObserverName -or $ConsumerMarkers.Count -gt 0 -or $HistoricalFixtureMetadataPath -or $HistoricalTransitionFixtureMetadataPath
  $historicalLoadTarget=Get-HistoricalLoadOnlyTarget -Repo $repo -Target $HistoricalTarget -Case $CaseName -Create ([bool]$CreateOnly) -ConflictingInput ([bool]$conflictingInput) -Sources $FixtureSources
}
if($publishedF100Forward){
  Assert-Fixture (-not $historical -and -not $historicalTransition -and -not $f110PublishedCrossSource -and -not $f110SameEditionSuccessor -and -not $laserTransition -and -not $CreateOnly -and -not $MIRAbsent -and -not $activeSeed -and -not $ActiveSeedKind -and -not $activeModsObserverName -and $ConsumerMarkers.Count -eq 0 -and -not $HistoricalFixtureMetadataPath -and -not $HistoricalTransitionFixtureMetadataPath) 'published F100 forward modes are exclusive'
  $historicalProcessVersion=if($PublishedF100ForwardStage -ceq 'source'){'1.0'}elseif($PublishedF100ForwardStage -ceq 'f210'){''}else{'1.1'}
}elseif($laserTransition){
  Assert-Fixture (-not $historical -and -not $historicalTransition -and -not $f110PublishedCrossSource -and -not $f110SameEditionSuccessor -and -not $CreateOnly -and -not $MIRAbsent -and -not $activeSeed -and -not $ActiveSeedKind -and -not $activeModsObserverName -and $ConsumerMarkers.Count -eq 0 -and -not $HistoricalFixtureMetadataPath -and -not $HistoricalTransitionFixtureMetadataPath) 'laser transition modes are exclusive'
  $historicalProcessVersion=if($F100F110LaserStage -ceq 'source'){'1.0'}else{'1.1'}
}elseif($f110PublishedCrossSource -or $f110SameEditionSuccessor){
  $historicalProcessVersion='1.1'
}elseif($landmarkMIR1F110F210Successor){
  Assert-Fixture (-not $CreateOnly -and -not $MIRAbsent -and -not $activeSeed -and -not $ActiveSeedKind -and $CaseName -ceq 'landmark-mir1-f110-f210-successor' -and $ConsumerMarkers.Count -eq 0 -and -not $HistoricalFixtureMetadataPath -and -not $HistoricalTransitionFixtureMetadataPath -and $FixtureSources.Count -eq 2 -and $InputSavePath -and $ExpectedInputSaveSha256 -ceq 'F7B5BF9CDBE9627963AB40533AF7621EA10EE1741AA9CAA05D78D9DBD0940388' -and $activeModsObserverName -ceq 'mir-fixture-mir5-active-mods-observer') 'landmark F110 F210 successor inputs differ'
  $landmarkMIR1F110SourceSettings=Read-LandmarkMIR1F110SourceSettings -Repo $repo -Path $LandmarkMIR1SourceSettingsPath -Sha256 $LandmarkMIR1SourceSettingsSha256
  $expectedSuccessor=(Resolve-Path -LiteralPath (Join-Path $RepoRoot 'tests/fixtures/historical-transition/f210-successor')).Path
  $actualSources=@($FixtureSources | ForEach-Object {(Resolve-Path -LiteralPath $_).Path})
  Assert-Fixture (@($actualSources | Where-Object {$_ -ceq $expectedSuccessor}).Count -eq 1) 'landmark F110 F210 successor fixture source differs'
  $observerProjection=@($actualSources | Where-Object {$_ -cne $expectedSuccessor})
  Assert-Fixture ($observerProjection.Count -eq 1) 'landmark F210 observer projection differs'
  $observerSource=Join-Path $RepoRoot 'tests/fixtures/active-mods-observer'
  $observerFiles=@(Get-ChildItem -LiteralPath $observerProjection[0] -Recurse -File)
  Assert-Fixture ($observerFiles.Count -eq 2) 'landmark F210 observer projection membership differs'
  foreach($member in @('info.json','data-final-fixes.lua')){
    $projected=Join-Path $observerProjection[0] $member
    Assert-Fixture ((Get-FixtureSha $projected) -ceq (Get-FixtureSha (Join-Path $observerSource $member))) "landmark F210 observer projection $member differs"
  }
}elseif($historicalTransition){
  Assert-Fixture $historical 'historical transition requires a historical target'
  Assert-Fixture (-not $CreateOnly -and -not $MIRAbsent) 'historical transition requires an installed MIR predecessor or successor'
  Assert-Fixture ($CaseName -ceq 'historical-transition' -and $ConsumerMarkers.Count -eq 0) 'historical transition uses its own marker without modern consumers'
  Assert-Fixture ([string]::IsNullOrWhiteSpace($activeModsObserverName)) 'historical transition does not select a modern active-mod observer'
  Assert-Fixture ([string]::IsNullOrWhiteSpace($HistoricalFixtureMetadataPath)) 'historical transition must not use fresh historical metadata'
  Assert-Fixture ($FixtureSources.Count -eq 1 -and -not [string]::IsNullOrWhiteSpace($HistoricalTransitionFixtureMetadataPath)) 'historical transition requires one source and its metadata'
  if($HistoricalTransitionStage -ceq 'published'){
    Assert-Fixture (-not $InputSavePath -and -not $ExpectedInputSaveSha256) 'published historical transition must create a fresh predecessor save'
  }else{
    Assert-Fixture ($InputSavePath -and $ExpectedInputSaveSha256 -cmatch '^[a-fA-F0-9]{64}$') 'MIR5 historical transition requires an immutable predecessor save hash'
  }
  $historicalFixture=Get-HistoricalTransitionFixtureTarget -Target $HistoricalTarget -MetadataPath $HistoricalTransitionFixtureMetadataPath -Stage $HistoricalTransitionStage
  $historicalProcessVersion=$historicalFixture.factorio_version
  $base=Get-Content -LiteralPath (Join-Path $engineData 'base/info.json') -Raw|ConvertFrom-Json -AsHashtable
  Assert-Fixture ([string]$base.version -ceq $historicalFixture.minimum_base) 'historical transition engine base differs from target metadata'
}elseif($historicalLoad){
  $historicalFixture=$historicalLoadTarget
  $historicalProcessVersion=$historicalFixture.factorio_version
  $base=Get-Content -LiteralPath (Join-Path $engineData 'base/info.json') -Raw|ConvertFrom-Json -AsHashtable
  Assert-Fixture ([string]$base.version -ceq $historicalFixture.minimum_base) 'historical load-only engine base differs from target metadata'
}elseif($historical){
  Assert-Fixture (-not $CreateOnly -and -not $MIRAbsent -and -not $InputSavePath -and -not $ExpectedInputSaveSha256) 'historical fixtures require a fresh full run'
  Assert-Fixture ($CaseName -ceq 'historical-native' -and $ConsumerMarkers.Count -eq 0) 'historical fixtures use their own marker without modern consumers'
  Assert-Fixture ([string]::IsNullOrWhiteSpace($activeModsObserverName)) 'historical fixtures do not select a modern active-mod observer'
  Assert-Fixture ([string]::IsNullOrWhiteSpace($HistoricalTransitionFixtureMetadataPath)) 'fresh historical fixture must not use transition metadata'
  Assert-Fixture ($FixtureSources.Count -eq 1 -and -not [string]::IsNullOrWhiteSpace($HistoricalFixtureMetadataPath)) 'historical fixtures require one source and its metadata'
  $historicalFixture=Get-HistoricalFixtureTarget -Target $HistoricalTarget -MetadataPath $HistoricalFixtureMetadataPath
  $historicalProcessVersion=$historicalFixture.factorio_version
  $base=Get-Content -LiteralPath (Join-Path $engineData 'base/info.json') -Raw|ConvertFrom-Json -AsHashtable
  Assert-Fixture ([string]$base.version -ceq $historicalFixture.minimum_base) 'historical fixture engine base differs from target metadata'
}else{
  Assert-Fixture ([string]::IsNullOrWhiteSpace($HistoricalFixtureMetadataPath) -and [string]::IsNullOrWhiteSpace($HistoricalTransitionFixtureMetadataPath)) 'modern fixture runs do not accept historical metadata'
}
$inputSave=$null
if($InputSavePath -or $ExpectedInputSaveSha256){
  Assert-Fixture (-not $f110PublishedCrossSource -and -not $CreateOnly -and -not $activeSeed -and -not $MIRAbsent -and $InputSavePath -and $ExpectedInputSaveSha256 -cmatch '^[a-fA-f0-9]{64}$') 'an input save requires a full fixture run and exact hash'
  $inputSave=(Resolve-Path -LiteralPath $InputSavePath).Path
  Assert-Fixture ((Test-Path -LiteralPath $inputSave -PathType Leaf) -and [IO.Path]::GetExtension($inputSave) -ceq '.zip') 'input save is not a ZIP file'
  Assert-Fixture ((Get-FixtureSha $inputSave) -ceq $ExpectedInputSaveSha256.ToUpperInvariant()) 'input save hash differs'
}
$identityModule=New-Module -Name MIR5FixtureIdentity -ArgumentList (Join-Path $repo 'tools/lib/validation/ImmutableInputStaging.ps1') -ScriptBlock {
  param($Path)
  . $Path
  Export-ModuleMember -Function Get-MIRImmutableInputSha256,Get-MIRImmutableInputFileIdentity,Assert-MIRCheckoutHardLinkBoundary
}
Import-Module $identityModule -Force
. (Join-Path $repo 'tools/lib/validation/DirectLibraryStartupMeasurement.ps1')
$profile=(Resolve-Path -LiteralPath $ProfilePath).Path
$profileDefinition=Get-Content -LiteralPath $profile -Raw | ConvertFrom-Json -AsHashtable
$rows=@($profileDefinition.mods)
$nativeContinuationFamilies=$CaseName -ceq 'native-continuation-families'
$nativeContinuationProviderInstall=$CaseName -ceq 'native-continuation-provider-install'
$nativeContinuationFixture=$null
if($nativeContinuationFamilies -or $nativeContinuationProviderInstall){
  $installSource=$nativeContinuationProviderInstall -and [string]$profileDefinition.stage -ceq 'source'
  $installSuccessor=$nativeContinuationProviderInstall -and [string]$profileDefinition.stage -ceq 'successor'
  if($nativeContinuationProviderInstall){
    Assert-Fixture (-not $historical -and -not $historicalLoad -and -not $historicalTransition -and -not $f110PublishedCrossSource -and
      -not $f110SameEditionSuccessor -and -not $landmarkMIR1F110F210Successor -and -not $laserTransition -and -not $publishedF100Forward -and
      -not $CreateOnly -and -not $activeSeed -and -not $ActiveSeedKind -and -not $SettingsPath -and -not $SettingsSha256 -and
      $ConsumerMarkers.Count -eq 0 -and -not $HistoricalFixtureMetadataPath -and -not $HistoricalTransitionFixtureMetadataPath -and
      $activeModsObserverName -ceq 'mir-fixture-mir5-active-mods-observer' -and (($installSource -and $MIRAbsent -and -not $InputSavePath -and -not $ExpectedInputSaveSha256) -or
        ($installSuccessor -and -not $MIRAbsent -and $InputSavePath -and $ExpectedInputSaveSha256 -cmatch '^[a-fA-F0-9]{64}$'))) 'native continuation provider install permits only its declared F210 source/successor protocol'
  }else{
  Assert-Fixture (-not $historical -and -not $historicalLoad -and -not $historicalTransition -and -not $f110PublishedCrossSource -and -not $f110SameEditionSuccessor -and -not $landmarkMIR1F110F210Successor -and -not $laserTransition -and -not $publishedF100Forward -and -not $CreateOnly -and -not $activeSeed -and -not $ActiveSeedKind -and -not $MIRAbsent -and -not $InputSavePath -and -not $ExpectedInputSaveSha256 -and -not $SettingsPath -and -not $SettingsSha256 -and $ConsumerMarkers.Count -eq 0 -and -not $HistoricalFixtureMetadataPath -and -not $HistoricalTransitionFixtureMetadataPath) 'native continuation families permits only its fresh defaults protocol'
  }
  $installStage=if($nativeContinuationProviderInstall){[string]$profileDefinition.stage}else{''}
  $nativeContinuationFixture=Get-NativeContinuationFamiliesFixture -Repo $repo -Profile $profileDefinition -ProfileRows $rows -Sources $FixtureSources -EngineData $engineData -Engine $engine -ExpectedMIRSha256 $ExpectedMIRArchiveSha256 -ProviderInstallStage $installStage -MIRIsAbsent ([bool]$MIRAbsent) -InputSave $inputSave -InputSha $ExpectedInputSaveSha256
  if($nativeContinuationFixture.factorio_plus -and $nativeContinuationFixture.target -ceq 'f210'){
    Assert-Fixture ($activeModsObserverName -ceq 'mir-fixture-mir5-active-mods-observer') 'native continuation families current Factorio+ run requires its active-mods observer'
  }else{Assert-Fixture ([string]::IsNullOrWhiteSpace($activeModsObserverName)) 'native continuation families observer selection differs'}
  if($nativeContinuationFixture.legacy){$historicalProcess=$true;$historicalProcessVersion=$nativeContinuationFixture.line}
}
$nativeContinuationProviderRoundtrip=$CaseName -ceq 'native-continuation-provider-roundtrip'
$nativeContinuationProviderRoundtripFixture=$null
if($nativeContinuationProviderRoundtrip){
  Assert-Fixture (-not $historical -and -not $historicalLoad -and -not $historicalTransition -and -not $f110PublishedCrossSource -and
    -not $f110SameEditionSuccessor -and -not $landmarkMIR1F110F210Successor -and -not $laserTransition -and -not $publishedF100Forward -and
    -not $CreateOnly -and -not $activeSeed -and -not $ActiveSeedKind -and -not $MIRAbsent -and -not $SettingsPath -and -not $SettingsSha256 -and
    $ConsumerMarkers.Count -eq 0 -and -not $HistoricalFixtureMetadataPath -and -not $HistoricalTransitionFixtureMetadataPath -and
    $activeModsObserverName -ceq 'mir-fixture-mir5-active-mods-observer') 'native continuation provider roundtrip permits only its declared F210 transition protocol'
  $nativeContinuationProviderRoundtripFixture=Get-NativeContinuationProviderRoundtripFixture -Repo $repo -Profile $profileDefinition -ProfileRows $rows `
    -Sources $FixtureSources -EngineData $engineData -Engine $engine -ExpectedMIRSha256 $ExpectedMIRArchiveSha256 -InputSave $inputSave -InputSha $ExpectedInputSaveSha256
}
$nativeContinuationRecoveryPrepare=[bool]$NativeContinuationRecoveryPrepare
if($nativeContinuationRecoveryPrepare){
  Assert-Fixture (($nativeContinuationFamilies -or $nativeContinuationProviderRoundtrip -or ($nativeContinuationProviderInstall -and $installSuccessor)) -and -not $historicalProcess -and -not $CreateOnly -and
    -not $activeSeed -and -not $MIRAbsent) 'native continuation recovery preparation is limited to the current continuation witnesses'
}
$stableAnchor=$null
if($CaseName -ceq 'stable-anchor-upgrade'){
  $conflictingAnchorMode=$historicalProcess -or $historicalTransition -or $landmarkMIR1F110F210Successor -or $publishedF100Forward -or
    $CreateOnly -or $MIRAbsent -or $activeSeed -or $ActiveSeedKind -or $SettingsPath -or $SettingsSha256 -or
    $activeModsObserverName -or $ConsumerMarkers.Count -gt 0 -or $LandmarkMIR1SourceSettingsPath -or $LandmarkMIR1SourceSettingsSha256
  $stableAnchor=Get-StableAnchorSelection $profileDefinition $ExpectedMIRArchiveSha256 $inputSave $ExpectedInputSaveSha256 $FixtureSources.Count ([bool]$conflictingAnchorMode)
  if($stableAnchor.legacy){$historicalProcess=$true;$historicalProcessVersion=$stableAnchor.line}
}
$selectedSettings=Get-FixtureSettingsArguments -ProfileDefinition $profileDefinition -Path $SettingsPath -Sha256 $SettingsSha256 -RestrictedMode ($historicalProcess -or $historicalTransition -or $landmarkMIR1F110F210Successor -or $CreateOnly -or $activeSeed -or $MIRAbsent -or $publishedF100Forward) -InputSave $inputSave -Case $CaseName
if($historicalTransition -and $historicalFixture.landmark_mir1_source){
  Assert-Fixture ($HistoricalTransitionStage -ceq 'published' -and [string]$profileDefinition.target -ceq [string]$historicalFixture.target -and
    [string]$profileDefinition.factorio_line -ceq [string]$historicalFixture.factorio_version -and
    $selectedSettings.SettingsMode -ceq 'File') 'landmark MIR1 source profile differs'
}
if($historicalLoad){Assert-HistoricalLoadOnlyProfile -Profile $profileDefinition -Rows $rows -Target $historicalFixture -MIRSha256 $ExpectedMIRArchiveSha256}
$publishedF100Fixture=$null
if($publishedF100Forward){
  $publishedF100Fixture=Get-PublishedF100ForwardFixture -Repo $repo -Profile $profileDefinition -Sources $FixtureSources -EngineData $engineData -Engine $engine -MIRSha $ExpectedMIRArchiveSha256 -Case $CaseName -Stage $PublishedF100ForwardStage -InputSave $InputSavePath -InputSha $ExpectedInputSaveSha256
}
$landmarkMIR1F110F210=$null
if($landmarkMIR1F110F210Successor){
  Assert-Fixture ($selectedSettings.SettingsMode -ceq 'File' -and [string]$profileDefinition.engine.sha256 -ceq '41DB83B32D0818EA8B6097566ADE48E86DD7248B7E4995D3EDDEF9AE1CB3927D' -and [string]$profileDefinition.source.protected_save_sha256 -ceq $ExpectedInputSaveSha256.ToUpperInvariant() -and [string]$profileDefinition.source.settings.sha256 -ceq '48C07B22C82A8A646F4CB1F42BE8BC181A9891D75BD5F55593EF0AF0C097F3F9' -and [int]$profileDefinition.source.settings.bytes -eq 292 -and [string]$profileDefinition.successor_fixture.name -ceq 'mir-fixture-mir5-historical-transition' -and [string]$profileDefinition.successor_fixture.version -ceq '0.1.2') 'landmark F110 F210 successor profile differs'
  $landmarkMIR1F110F210=[ordered]@{protected_input_sha256=$ExpectedInputSaveSha256.ToUpperInvariant();source_settings_sha256=[string]$profileDefinition.source.settings.sha256;source_result_sha256=[string]$profileDefinition.source.source_result.sha256;source_seal_sha256=[string]$profileDefinition.source.source_seal_sha256;engine_sha256=[string]$profileDefinition.engine.sha256}
}
$laserFixture=$null
if($laserTransition){
  $laserFixture=Get-F100F110LaserFixture -Repo $repo -Profile $profileDefinition -Sources $FixtureSources -EngineData $engineData -Engine $engine -MIRSha $ExpectedMIRArchiveSha256 -Case $CaseName -Stage $F100F110LaserStage -OtherModes:$false -InputSave $InputSavePath -InputSha $ExpectedInputSaveSha256
}
$inventory=@(Get-MIRLibraryInventory -LibraryDirectory $library -EngineDataDirectory $engineData)
$mirRows=@($rows | Where-Object {$_.name -ceq 'more-infinite-research' -and $_.enabled})
$f110CrossSourceFixture=$null
if($f110PublishedCrossSource -or $f110SameEditionSuccessor){
  $f110Engine=@{}
  if($IsLinux -and $f110SameEditionSuccessor){
    $f110Engine.ExpectedEngineSha256='5E92C6FED40EB6EB5CBA607CBFE40880F5314EF08837265A0C8CB266CE642104'
  }
  $f110CrossSourceFixture=Get-F110PublishedCrossSourceFixture -Repo $repo -ProfileDefinition $profileDefinition -ProfileRows $rows -Sources $FixtureSources -EngineData $engineData -Engine $engine -ExpectedMIRSha256 $ExpectedMIRArchiveSha256 -Case $CaseName -Historical $historical -HistoricalTransition $historicalTransition -Create $CreateOnly -Absent $MIRAbsent -Active $activeSeed -ActiveKind $ActiveSeedKind -InputSave $InputSavePath -InputSaveSha256 $ExpectedInputSaveSha256 -Observer $activeModsObserverName -Markers $ConsumerMarkers -HistoricalTarget $HistoricalTarget -HistoricalMetadata $HistoricalFixtureMetadataPath -TransitionStage $HistoricalTransitionStage -TransitionMetadata $HistoricalTransitionFixtureMetadataPath -SameEditionSuccessor $f110SameEditionSuccessor @f110Engine
}
$mir=@()
if($MIRAbsent){
  Assert-Fixture ($mirRows.Count -eq 0 -and $ExpectedMIRArchiveSha256 -ceq '') 'MIR absence requires a profile without MIR or its hash'
}else{
  Assert-Fixture ($mirRows.Count -eq 1 -and $ExpectedMIRArchiveSha256 -match '^[a-fA-F0-9]{64}$') 'one pinned MIR selection is required'
  $mir=@($inventory | Where-Object {$_.name -ceq 'more-infinite-research' -and $_.version -ceq $mirRows[0].version})
  Assert-Fixture ($mir.Count -eq 1 -and (Get-FixtureSha $mir[0].path) -ceq $ExpectedMIRArchiveSha256.ToUpperInvariant()) 'MIR archive hash differs'
  if($historicalTransition){
    Assert-Fixture ([string]$mirRows[0].version -ceq [string]$historicalFixture.mir_version) 'historical transition profile MIR version differs'
    if($historicalFixture.archive_sha256){
      $archiveRole=if($HistoricalTransitionStage -ceq 'published'){'published'}else{'MIR5'}
      Assert-Fixture ($ExpectedMIRArchiveSha256.ToUpperInvariant() -ceq $historicalFixture.archive_sha256) "historical transition $archiveRole archive hash differs"
    }
  }
}
if($activeSeed){Assert-ActiveFixtureSelection $ActiveSeedKind $rows $mirRows}
$fixtureInputs=@();$fixtureBindings=@()
if($historical -and -not $historicalLoad){
  $source=(Resolve-Path -LiteralPath $FixtureSources[0]).Path
  Assert-Fixture ((Split-Path -Parent $historicalFixture.path) -ceq $source) 'historical fixture metadata is not beside its source'
  $archive=Join-Path $library ($historicalFixture.name+'_'+$historicalFixture.version+'.zip')
  if($historicalTransition){
    Assert-HistoricalTransitionFixtureArchive -Archive $archive -SourceDirectory $source -Fixture $historicalFixture
  }else{
    Assert-HistoricalFixtureArchive -Archive $archive -SourceDirectory $source -Fixture $historicalFixture
  }
  Assert-Fixture (@($rows | Where-Object {$_.enabled -and $_.name -ceq $historicalFixture.name -and $_.version -ceq $historicalFixture.version}).Count -eq 1) 'historical fixture is not selected exactly once'
  $archiveSha=Get-FixtureSha $archive
  $fixtureInputs+=@{source=$source;archive=$archive;sha256=$archiveSha}
  $fixtureBindings+=@{name=$historicalFixture.name;version=$historicalFixture.version;source=$source;archive=$archive;sha256=$archiveSha}
}else{
  foreach($source in $FixtureSources){
    $source=(Resolve-Path -LiteralPath $source).Path
    $info=Get-Content -LiteralPath (Join-Path $source 'info.json') -Raw | ConvertFrom-Json
    $archive=Join-Path $library ($info.name+'_'+$info.version+'.zip')
    Assert-MIRLibraryFixtureArchive -Archive $archive -SourceDirectory $source
    Assert-Fixture (@($rows | Where-Object {$_.enabled -and $_.name -ceq $info.name -and $_.version -ceq $info.version}).Count -eq 1) 'fixture is not selected exactly once'
    $archiveSha=Get-FixtureSha $archive
    $fixtureInputs+=@{source=$source;archive=$archive;sha256=$archiveSha}
    $fixtureBindings+=@{name=[string]$info.name;version=[string]$info.version;source=$source;archive=$archive;sha256=$archiveSha}
  }
}
if($f110PublishedCrossSource -or $f110SameEditionSuccessor){
  Assert-Fixture ($fixtureBindings.Count -eq 1 -and [string]$fixtureBindings[0].name -ceq $f110CrossSourceFixture.name -and [string]$fixtureBindings[0].version -ceq $f110CrossSourceFixture.version -and [string]$fixtureBindings[0].source -ceq $f110CrossSourceFixture.source) 'F110 published cross source fixture selection differs'
}
if($laserTransition){Assert-Fixture ($fixtureBindings.Count -eq 1 -and [string]$fixtureBindings[0].name -ceq $laserFixture.name -and [string]$fixtureBindings[0].version -ceq $laserFixture.version -and [string]$fixtureBindings[0].source -ceq $laserFixture.source) 'laser fixture selection differs'}
if($publishedF100Forward){Assert-Fixture ($fixtureBindings.Count -eq 1 -and [string]$fixtureBindings[0].name -ceq $publishedF100Fixture.name -and [string]$fixtureBindings[0].version -ceq $publishedF100Fixture.version -and [string]$fixtureBindings[0].source -ceq $publishedF100Fixture.source) 'published F100 forward fixture selection differs'}
if($stableAnchor){
  Assert-Fixture ($fixtureBindings.Count -eq 1 -and $fixtureBindings[0].name -ceq $stableAnchor.fixture_name -and $fixtureBindings[0].version -ceq $stableAnchor.fixture_version) 'stable anchor fixture selection differs'
  if($stableAnchor.same_actor){Assert-StableAnchorSameActorProjection -Repo $repo -Fixture $fixtureBindings[0] -Selection $stableAnchor}
}
if($landmarkMIR1F110F210Successor){
  $successor=@($fixtureBindings | Where-Object {[string]$_.name -ceq 'mir-fixture-mir5-historical-transition' -and [string]$_.version -ceq '0.1.2'})
  Assert-Fixture ($successor.Count -eq 1 -and $fixtureBindings.Count -eq 2) 'landmark F110 F210 successor fixture selection differs'
}
$activeModsObserverBinding=Get-FixtureActiveModsObserver -Name $activeModsObserverName -ProfileRows $rows -FixtureInputs $fixtureBindings
$engineIdentity=Get-MIRDirectLibraryStartupEngineIdentity -FactorioBin $engine -EngineDataDirectory $engineData
$archiveHashes=Get-MIRDirectLibraryStartupArchiveHashes -LibraryDirectory $library -EngineDataDirectory $engineData -BaseRows $rows -MirArchive $null -ValidateDependencies
Assert-DeclaredFixtureInputs -ProfileDefinition $profileDefinition -EngineIdentity $engineIdentity -ArchiveHashes $archiveHashes
& (Join-Path $repo 'tools/commands/workspace/Test-MIRDevelopmentHealth.ps1') -Mode Hook -MaxWorktrees 2 -MaxBranches 4 -MaxScanSeconds 2 -MaxEntriesPerRoot 500 | Out-Host
$resources=$null;$activation=$null;$failure=$null
$record=[ordered]@{
  kind='MIR5NativeFixtureV1';status='prepared';case=$CaseName;headless_requested=[bool]$Headless
  source_head=[string](& git -C $repo rev-parse HEAD)
  source_dirty=(@(& git -C $repo status --porcelain=v1).Count -gt 0)
  harness_sha256=Get-FixtureSha $PSCommandPath
  native_probe_sha256=Get-FixtureSha (Join-Path $repo 'tools/lib/validation/NativeProbeResources.ps1')
  governor_sha256=Get-FixtureSha (Join-Path $repo 'tools/lib/validation/ResourceGovernor.ps1')
  engine=$engineIdentity
  profile=@{path=$profile;sha256=Get-FixtureSha $profile};fixtures=$fixtureInputs
  historical_target=if($historical){@{id=$historicalFixture.target;metadata_path=$historicalFixture.path;metadata_sha256=$historicalFixture.sha256;factorio_version=$historicalFixture.factorio_version;minimum_base=$historicalFixture.minimum_base;mir_version=if($historicalLoad){[string]$mirRows[0].version}else{$historicalFixture.mir_version}}}else{$null}
  historical_transition=if($historicalTransition){@{stage=$HistoricalTransitionStage;published_archive_sha256=[string]$historicalFixture.definition.published_archive_sha256;predecessor_mir_version=[string]$historicalFixture.definition.published_mir_version;successor_mir_version=$historicalFixture.successor_mir_version}}else{$null}
  native_continuation_families=if($nativeContinuationFamilies -or $nativeContinuationProviderInstall){@{target=$nativeContinuationFixture.target;factorio_line=$nativeContinuationFixture.line;factorio_plus=[bool]$nativeContinuationFixture.factorio_plus;legacy_process=[bool]$nativeContinuationFixture.legacy;fixture_source=$nativeContinuationFixture.source;mir_version=$nativeContinuationFixture.mir_version;provider_install_stage=[string]$nativeContinuationFixture.provider_install_stage;fixture_version=[string]$nativeContinuationFixture.fixture_version}}else{$null}
  native_continuation_provider_roundtrip=if($nativeContinuationProviderRoundtrip){@{target=$nativeContinuationProviderRoundtripFixture.target;stage=$nativeContinuationProviderRoundtripFixture.stage;provider_present=[bool]$nativeContinuationProviderRoundtripFixture.provider;fixture_source=$nativeContinuationProviderRoundtripFixture.source;mir_version=$nativeContinuationProviderRoundtripFixture.mir_version}}else{$null}
  mir_archive=if($MIRAbsent){$null}else{@{path=$mir[0].path;sha256=$ExpectedMIRArchiveSha256.ToUpperInvariant()}}
  observation=if($historicalLoad){'historical-native-base-mir-create-load-only'}elseif($CreateOnly){'native-create-runtime-load-only'}elseif($activeSeed){'native-active-save-preparation-only'}elseif($nativeContinuationRecoveryPrepare){'native-fixture-production-two-cold-reloads-and-continuation-recovery-preparation'}else{'native-fixture-production-and-two-cold-reloads'}
  max_new_output_mib=$MaxNewOutputMiB
  input_save=if($inputSave){@{path=$inputSave;sha256=$ExpectedInputSaveSha256.ToUpperInvariant();bytes=[int64](Get-Item -LiteralPath $inputSave -Force).Length}}else{$null}
  release_qualification=$false
}
if($selectedSettings.SettingsMode -ceq 'File'){$record.settings=@{mode='File';path=$selectedSettings.SettingsPath;sha256=$selectedSettings.SettingsSha256}}
if($laserTransition){$record.f100_f110_laser_transition=@{stage=$F100F110LaserStage;factorio_version=$historicalProcessVersion}}
if($publishedF100Forward){$record.published_f100_forward=@{stage=$PublishedF100ForwardStage;target=$publishedF100Fixture.target;role=$publishedF100Fixture.role;predecessor_origin='published-f100-4.7.10003';protected_input_sha256=$ExpectedInputSaveSha256.ToUpperInvariant()}}
if($landmarkMIR1F110F210Successor){$record.landmark_mir1_f110_f210_successor=$landmarkMIR1F110F210;$record.landmark_mir1_f110_source_settings=$landmarkMIR1F110SourceSettings}
if($publishedF100Forward -and $PublishedF100ForwardStage -ceq 'bridge'){$record.published_f100_forward.engine_bridge_refusal_readback=$publishedF100Fixture.refusal_readback}
if($stableAnchor){$record.stable_anchor=$stableAnchor}
try{
  # Compile the Windows native reader before releasing temporary allocations.
  # Linux admission uses its proc/cgroup observer, with no Windows Add-Type.
  if($IsWindows){$null=Get-MIR441PhysicalMemorySnapshot}
  [GC]::Collect(); [GC]::WaitForPendingFinalizers(); [GC]::Collect()
  $storageArguments=@{}
  if($LinuxStoragePlanPath -or $LinuxStoragePlanSha256){
    $storageArguments=@{LinuxStoragePlanPath=$LinuxStoragePlanPath;LinuxStoragePlanSha256=$LinuxStoragePlanSha256;LibraryRoot=$library}
  }else{
    $record.initial_admission_wait=Wait-MIRDirectLibraryStartupAdmission -Policy ([pscustomobject]@{minimum_free_ram_gib=4}) -WorkRoot $OutputRoot -EstimatedPeakBytes ([int64]$MaxNewOutputMiB*1MB) -ExpectedPeakMemoryBytes ([int64]$ExpectedPeakMemoryMiB*1MB) -AdmissionWaitSeconds $AdmissionWaitSeconds -Phase 'fixture-initial'
  }
  $resources=New-MIRNativeProbeResourceContext -RepoRoot $repo -OutputRoot $OutputRoot -ExpectedPeakMemoryMiB $ExpectedPeakMemoryMiB -MaxNewOutputMiB $MaxNewOutputMiB -UseExactOutputRoot @storageArguments
  if($storageArguments.Count){
    $record.linux_write_storage=$resources.policy.linux_write_storage
    $record.linux_write_storage_helper_sha256=Get-FixtureSha (Join-Path $repo 'tools/lib/validation/LinuxWriteStorage.ps1')
  }
  $writeData=Join-Path $resources.root 'write-data'
  [IO.Directory]::CreateDirectory((Join-Path $writeData 'saves')) | Out-Null
  $workingInputSave=$null
  if($inputSave){
    # A retained source save is provenance, never the engine's writable
    # --start-server argument.  The copy is ordinary context output, so the
    # existing resource ledger charges it before any Factorio process begins.
    $workingInputSave=New-FixtureWorkingInputSave -InputSave $inputSave -ExpectedSha256 $ExpectedInputSaveSha256 -Resources $resources
    $record.input_save_working_copy=$workingInputSave
  }
  $config=Join-Path $resources.root 'config.ini'
  if($historicalProcess){
    # Older engines use the retained direct-library minimal form.  Do not
    # inherit modern option keys into F013--F110.
    $historicalConfig=@('[path]',"read-data=$($engineData.Replace('\','/'))","write-data=$($writeData.Replace('\','/'))",'', '[other]','check-updates=false','enable-new-mods=false') -join "`n"
    [IO.File]::WriteAllText($config,$historicalConfig+"`n",[Text.UTF8Encoding]::new($false))
  }else{
    New-MIRDirectLibraryStartupConfig -Path $config -EngineDataDirectory $engineData -WriteDataDirectory $writeData
  }
  # A same-process durable archive-lease owner can lend its existing lock.
  # LibraryActivation validates it and restores controls without closing it.
  $activationArguments=@{LibraryDirectory=$library;EngineDataDirectory=$engineData;ProfilePath=$profile;ArchiveHashes=$archiveHashes;SettingsMode='Defaults';LibraryLock=$LibraryLock}
  if($selectedSettings.SettingsMode -ceq 'File'){$activationArguments.SettingsMode='File';$activationArguments.SettingsPath=$selectedSettings.SettingsPath;$activationArguments.SettingsSha256=$selectedSettings.SettingsSha256}
  # F013--F016 inspect every owned archive name before applying mod-list.json.
  # Preserve single-version external libraries. Coexisting owned versions
  # use the existing checkout-local selector and identity/hash restoration.
  if($historical -and ($historicalFixture.target -in @('f013','f014','f015','f016'))){
    $otherMirVersions=@($inventory | Where-Object {$_.name -ceq 'more-infinite-research' -and $_.version -cne $mirRows[0].version})
    if($historicalTransition -or $otherMirVersions.Count -gt 0){
      $activationArguments.PrePinMIROwnedArchiveNames=@('more-infinite-research')
    }
  }
  $activation=Start-MIRLibraryActivation @activationArguments
  Add-MIRNativeProbeLibraryActivation -Context $resources -Activation $activation
  if($null -ne $activeModsObserverBinding){
    $actualObserver=@($activation.selected | Where-Object {[string]$_.name -ceq $activeModsObserverBinding.name})
    Assert-Fixture ($actualObserver.Count -eq 1) 'ActiveModsObserver must be selected exactly once in the activation'
    $actualObserver=$actualObserver[0]
    Assert-Fixture ([string]$actualObserver.version -ceq [string]$activeModsObserverBinding.version) 'ActiveModsObserver activation version differs from verified FixtureSources input'
    Assert-Fixture ((Get-FixtureSha ([string]$actualObserver.path)) -ceq [string]$activeModsObserverBinding.sha256) 'ActiveModsObserver activation archive differs from verified FixtureSources input'
    $record.active_mods_observer=[ordered]@{name=[string]$actualObserver.name;version=[string]$actualObserver.version;source=[string]$activeModsObserverBinding.source;archive=[string]$actualObserver.path;sha256=Get-FixtureSha ([string]$actualObserver.path)}
  }
  $activeSave=if($activeSeed){Join-Path $writeData 'saves/mir5-native-active.zip'}else{$null}
  $seed=if($null -ne $workingInputSave){[string]$workingInputSave.path}else{$null}
  if(-not $seed){
    # `game.server_save` does not write from Factorio's single-player
    # --create context.  Repair's active preparation therefore earns its
    # sole closed pending save directly at the active-save destination.
    # Agriculture still creates seed.zip and has its existing server stage.
    $seed=if($activeSeed -and $ActiveSeedKind -ceq 'repair-stress'){$activeSave}else{Join-Path $writeData 'saves/seed.zip'}
    $createArguments=@(Get-FixtureCreateArguments -Seed $seed -Case $CaseName -OnlyCreate ([bool]$CreateOnly))
    $record.create=Invoke-FixtureStage 'create' $createArguments
    $record.create.consumers=Read-ConsumerResults ([IO.File]::ReadAllText($record.create.log)) 'init'
    Assert-Fixture (Test-Path -LiteralPath $seed -PathType Leaf) 'seed save absent'
    if($historicalLoad){
      . (Join-Path $repo 'tools/lib/validation/NativeSaveZipIntegrity.ps1')
      Assert-MIRNativeSaveZipIntegrity -Path $seed -Name 'Historical load-only'
      $record.create.save_crc_verified=$true
    }
  }
  $record.seed_sha256=Get-FixtureSha $seed
  $live=Join-Path $writeData 'factorio-current.log'
  if($activeSeed){
    if($ActiveSeedKind -ceq 'repair-stress'){
      Assert-Fixture ($seed -ceq $activeSave) 'active repair create save target differs'
      $record.active_preparation=@{stage='create';marker=(Read-ActiveFixtureMarker ([IO.File]::ReadAllText($record.create.log)) 'repair-stress' 'prepared')}
    }else{
      $server=Join-Path $resources.root 'server-settings.json'
      $record.server_settings=New-ModernFixtureServerSettings $server $engineData
      $activeSaveComplete=${function:Test-HistoricalFixtureSaveComplete}
      $activeCompletion={
        if(-not(Test-Path -LiteralPath $live -PathType Leaf)){return $false}
        $stream=[IO.File]::Open($live,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::ReadWrite)
        $reader=[IO.StreamReader]::new($stream)
        try{$text=$reader.ReadToEnd()}finally{$reader.Dispose();$stream.Dispose()}
        if([regex]::IsMatch($text,'(?im)^\s*\d+[.]\d+\s+Error\b|^Error while running event\b|\bException at tick\b|\bnon-recoverable error\b|^stack traceback:$')){throw 'fatal native active preparation diagnostic'}
        if(-not(Test-Path -LiteralPath $activeSave -PathType Leaf)){return $false}
        try {
          $markers=@([regex]::Matches($text,'\[MIR5_RUNTIME_ACTIVE\] (\{[^\r\n]+\})') | ForEach-Object {$_.Groups[1].Value | ConvertFrom-Json} | Where-Object {
            [string]$_.kind -ceq 'agriculture-scale' -and [string]$_.stage -ceq 'prepared'
          })
        } catch {return $false}
        if($markers.Count -ne 1 -or [string]$markers[0].status -cne 'pending'){return $false}
        return $text.Contains('Saving finished') -and (& $activeSaveComplete $activeSave)
      }.GetNewClosure()
      $record.active_preparation=Invoke-FixtureStage 'active-prepare' @('--server-settings',$server,'--bind','127.0.0.1','--start-server',$seed) $activeCompletion
      $record.active_preparation.marker=Read-ActiveFixtureMarker ([IO.File]::ReadAllText($record.active_preparation.log)) 'agriculture-scale' 'prepared'
    }
    Assert-Fixture ((Test-Path -LiteralPath $activeSave -PathType Leaf) -and (Test-HistoricalFixtureSaveComplete $activeSave)) 'active fixture save is absent or not closed'
    $record.active_seed=[ordered]@{path=$activeSave;sha256=Get-FixtureSha $activeSave;marker_stage='prepared';kind=$ActiveSeedKind;physical_work='deferred until the benchmark loads this exact active save';preparation_outside_timed_benchmark=$true}
    $record.status='passed-private-native-active-seed-preparation'
  }elseif(-not $CreateOnly){
  $complete=Join-Path $writeData 'saves/mir5-native-complete.zip'
  $historicalSaveComplete=${function:Test-HistoricalFixtureSaveComplete}
  $completion={
    if(-not(Test-Path -LiteralPath $live -PathType Leaf)){return $false}
    $stream=[IO.File]::Open($live,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::ReadWrite)
    $reader=[IO.StreamReader]::new($stream)
    try{$text=$reader.ReadToEnd()}finally{$reader.Dispose();$stream.Dispose()}
    if([regex]::IsMatch($text,'(?im)^\s*\d+[.]\d+\s+Error\b|^Error while running event\b|\bException at tick\b|\bnon-recoverable error\b|^stack traceback:$')){throw 'fatal native production diagnostic'}
    if(-not $text.Contains('[MIR5_NATIVE_FIXTURE] RESULT ')){return $false}
    if(($f110PublishedCrossSource -or $f110SameEditionSuccessor) -and -not $text.Contains('[MIR5_NATIVE_FIXTURE] RESULT {"case":"f110-f200-transition","stage":"initial"')){return $false}
    if($landmarkMIR1F110F210Successor -and -not $text.Contains('[MIR5_NATIVE_FIXTURE] RESULT {"case":"landmark-mir1-f110-f210-successor","stage":"initial"')){return $false}
    if($laserTransition -and -not $text.Contains('[MIR5_NATIVE_FIXTURE] RESULT {"case":"f100-f110-laser-transition","stage":"initial","role":"'+$F100F110LaserStage+'"')){return $false}
    if($publishedF100Forward -and -not $text.Contains('[MIR5_NATIVE_FIXTURE] RESULT {"case":"published-f100-forward","stage":"initial","role":"'+$publishedF100Fixture.role+'","target":"'+$publishedF100Fixture.target+'"')){return $false}
    if($nativeContinuationFamilies -and -not $text.Contains('[MIR5_NATIVE_FIXTURE] RESULT {"case":"native-continuation-families","stage":"initial","status":"passed","target":"'+$nativeContinuationFixture.target+'"')){return $false}
    if($nativeContinuationProviderInstall -and -not $text.Contains('[MIR5_NATIVE_FIXTURE] RESULT {"case":"native-continuation-provider-install","stage":"initial","status":"passed","target":"'+$nativeContinuationFixture.target+'"')){return $false}
    if($nativeContinuationProviderRoundtrip -and -not $text.Contains('[MIR5_NATIVE_FIXTURE] RESULT {"case":"native-continuation-provider-roundtrip","stage":"initial","status":"passed","target":"'+$nativeContinuationProviderRoundtripFixture.target+'","route":"'+$nativeContinuationProviderRoundtripFixture.stage+'"')){return $false}
    if($historicalProcess){return & $historicalSaveComplete $complete}
    return (Test-Path -LiteralPath $complete -PathType Leaf) -and $text.Contains('Saving finished')
  }.GetNewClosure()
  if($historicalProcess){
    $serverSettings=New-HistoricalFixtureServerSettings (Join-Path $resources.root 'server-settings.json') $engineData $historicalProcessVersion
    $record.historical_server_settings=$serverSettings
    $historicalServerArguments=@($serverSettings.arguments)
    $record.production=Invoke-FixtureStage 'production' ($historicalServerArguments+@('--start-server',$seed)) $completion
    $record.historical_server_mode='start-server-two-cold-reloads'
  }else{
    $server=Join-Path $resources.root 'server-settings.json'
    $record.server_settings=New-ModernFixtureServerSettings $server $engineData
    $record.production=Invoke-FixtureStage 'production' @('--server-settings',$server,'--bind','127.0.0.1','--start-server',$seed) $completion
  }
  $record.production.consumers=Read-ConsumerResults ([IO.File]::ReadAllText($record.production.log)) $ProductionConsumerStage
  $record.initial=Read-FixtureResult ([IO.File]::ReadAllText($record.production.log)) 'initial'
  if($nativeContinuationFamilies){Assert-NativeContinuationFamiliesWitness $record.initial $nativeContinuationFixture 'initial'}
  if($nativeContinuationProviderInstall){Assert-NativeContinuationFamiliesWitness $record.initial $nativeContinuationFixture 'initial'}
  if($nativeContinuationProviderRoundtrip){Assert-NativeContinuationProviderRoundtripWitness $record.initial $nativeContinuationProviderRoundtripFixture 'initial'}
  if($stableAnchor){Assert-StableAnchorWitness $record.initial $stableAnchor 'initial'}
  if($publishedF100Forward){Assert-PublishedF100ForwardWitness $record.initial $publishedF100Fixture 'initial'}
  if($laserTransition){Assert-Fixture ([string]$record.initial.role -ceq $F100F110LaserStage) 'laser initial role differs'}
  if($historicalTransition){Assert-Fixture ([string]$record.initial.transition_stage -ceq $HistoricalTransitionStage) 'historical transition predecessor or successor witness differs'}
  if($historicalTransition -and $historicalFixture.landmark_mir1_source){Assert-LandmarkMIR1SourceWitness $record.initial $historicalFixture 'initial'}
  if($landmarkMIR1F110F210Successor){
    Assert-Fixture ([bool]$record.initial.source_readback_before_successor_lab -and [int]$record.initial.source_base_cost -eq 8 -and [int]$record.initial.source_growth -eq 2 -and [int]$record.initial.source_time -eq 1 -and [int]$record.initial.source_level -eq 2 -and [int]$record.initial.source_level_price -eq 16 -and [Math]::Abs([double]$record.initial.source_mining_bonus - .05) -lt .000001 -and [string]$record.initial.source_current_research -ceq 'recipe-prod-research_character_mining_speed-1' -and [Math]::Abs([double]$record.initial.source_research_progress - .42) -lt .000001 -and (@($record.initial.source_research_queue) -join ',') -ceq 'recipe-prod-research_character_mining_speed-1,braking-force-1' -and [Math]::Abs([double]$record.initial.source_foreign_saved_progress - .27) -lt .000001 -and [int]$record.initial.successor_direct_lab_completions -eq 1 -and [Math]::Abs([double]$record.initial.successor_mining_bonus - .1) -lt .000001 -and [string]$record.initial.successor_current_research -ceq 'braking-force-1' -and (@($record.initial.successor_research_queue) -join ',') -ceq 'braking-force-1' -and [bool]$record.initial.successor_lab_disabled_by_script -and [Math]::Abs([double]$record.initial.successor_science_remaining_equivalents - 22.72) -lt .000001 -and [string]$record.initial.successor_science_representation -cin @('count-excludes-stored','count-includes-stored') -and [Math]::Abs([double]$record.initial.foreign_saved_progress - .27) -lt .000001) 'landmark F110 F210 initial witness differs'
  }
  $saveHash=Get-FixtureSha $complete
  $record.reloads=@()
  foreach($ordinal in 1..2){
    $reloadArguments=if($historicalProcess){$historicalServerArguments+@('--start-server',$complete)}else{@('--benchmark',$complete,'--benchmark-ticks','1','--benchmark-runs','1','--benchmark-sanitize')}
    $reloadCompletion=$null
    if($historicalProcess){
      $reloadCompletion={
        if(-not(Test-Path -LiteralPath $live -PathType Leaf)){return $false}
        $stream=[IO.File]::Open($live,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::ReadWrite)
        $reader=[IO.StreamReader]::new($stream)
        try{$text=$reader.ReadToEnd()}finally{$reader.Dispose();$stream.Dispose()}
        if([regex]::IsMatch($text,'(?im)^\s*\d+[.]\d+\s+Error\b|^Error while running event\b|\bException at tick\b|\bnon-recoverable error\b|^stack traceback:$')){throw 'fatal native historical reload diagnostic'}
        $reloadCase=if($f110PublishedCrossSource -or $f110SameEditionSuccessor){'f110-f200-transition'}elseif($laserTransition){'f100-f110-laser-transition'}elseif($historicalTransition){'historical-transition'}elseif($stableAnchor){'stable-anchor-upgrade'}else{'historical-native'}
        $reloadTransition=if($historicalTransition){',"transition_stage":"'+$HistoricalTransitionStage+'"'}else{''}
        $reloadForward=''
        if($publishedF100Forward){$reloadCase='published-f100-forward';$reloadForward=',"role":"'+$publishedF100Fixture.role+'","target":"'+$publishedF100Fixture.target+'"'}
        if($nativeContinuationFamilies){return $text.Contains('[MIR5_NATIVE_FIXTURE] RESULT {"case":"native-continuation-families","stage":"reload","status":"passed","target":"'+$nativeContinuationFixture.target+'"')}
        if($nativeContinuationProviderInstall){return $text.Contains('[MIR5_NATIVE_FIXTURE] RESULT {"case":"native-continuation-provider-install","stage":"reload","status":"passed","target":"'+$nativeContinuationFixture.target+'"')}
        if($nativeContinuationProviderRoundtrip){return $text.Contains('[MIR5_NATIVE_FIXTURE] RESULT {"case":"native-continuation-provider-roundtrip","stage":"reload","status":"passed","target":"'+$nativeContinuationProviderRoundtripFixture.target+'","route":"'+$nativeContinuationProviderRoundtripFixture.stage+'"')}
        return $text.Contains('[MIR5_NATIVE_FIXTURE] RESULT {"case":"'+$reloadCase+'","stage":"reload"'+$reloadTransition+$reloadForward)
      }.GetNewClosure()
    }
    $stage=Invoke-FixtureStage ('reload-'+$ordinal) $reloadArguments $reloadCompletion
    $result=Read-FixtureResult ([IO.File]::ReadAllText($stage.log)) 'reload'
    if($nativeContinuationFamilies){Assert-NativeContinuationFamiliesWitness $result $nativeContinuationFixture 'reload'}
    if($nativeContinuationProviderInstall){Assert-NativeContinuationFamiliesWitness $result $nativeContinuationFixture 'reload'}
    if($nativeContinuationProviderRoundtrip){Assert-NativeContinuationProviderRoundtripWitness $result $nativeContinuationProviderRoundtripFixture 'reload'}
    if($stableAnchor){Assert-StableAnchorWitness $result $stableAnchor 'reload'}
    if($publishedF100Forward){Assert-PublishedF100ForwardWitness $result $publishedF100Fixture 'reload'}
    if($laserTransition){Assert-Fixture ([string]$result.role -ceq $F100F110LaserStage) 'laser reload role differs'}
    if($historicalTransition){Assert-Fixture ([string]$result.transition_stage -ceq $HistoricalTransitionStage) 'historical transition reload witness differs'}
    if($historicalTransition -and $historicalFixture.landmark_mir1_source){Assert-LandmarkMIR1SourceWitness $result $historicalFixture 'reload'}
    if($landmarkMIR1F110F210Successor){Assert-Fixture ([bool]$result.two_cold_reload_witness -and [bool]$result.on_load_read_only -and [int]$result.successor_direct_lab_completions -eq 1 -and [string]$result.successor_current_research -ceq 'braking-force-1' -and [Math]::Abs([double]$result.foreign_saved_progress - .27) -lt .000001) 'landmark F110 F210 reload witness differs'}
    $stage.consumers=Read-ConsumerResults ([IO.File]::ReadAllText($stage.log)) 'load'
    Assert-Fixture ((Get-FixtureSha $complete) -ceq $saveHash) 'cold reload changed completed save bytes'
    $record.reloads+=@{ordinal=$ordinal;stage=$stage;result=$result;save_sha256=$saveHash;save_byte_identical=$true}
  }
  if($nativeContinuationRecoveryPrepare){
    # Keep the completed save as a protected recovery source.  Preparation
    # writes only the separately named output after two ordinary cold reads.
    $recoveryInputHash=$saveHash
    $prepared=Join-Path $writeData 'saves/mir5-native-continuation-prepared.zip'
    $recoveryServer=Join-Path $resources.root 'native-continuation-recovery-server-settings.json'
    $record.native_continuation_recovery_preparation=[ordered]@{input_path=$complete;input_sha256=$recoveryInputHash;prepared_path=$prepared;command='/mir-native-continuation-recovery prepare';all_tracked_families=$true}
    $rconPort=New-FixtureLoopbackRconPort;$rconPassword=[guid]::NewGuid().ToString('N')
    $rconHelper=Join-Path $repo 'tools/lib/validation/LoopbackRcon.ps1'
    $recoverySettings=New-ModernFixtureServerSettings $recoveryServer $engineData
    $preparation=@{command_sent=$false;save_sent=$false;save_offset=0;prepare_receipt=$null;save_receipt=$null;acknowledgement_timer=$null}
    $assertRecovery=${function:Assert-Fixture}
    $preparationCompletion={
      if(-not(Test-Path -LiteralPath $live -PathType Leaf)){return $false}
      $stream=[IO.File]::Open($live,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::ReadWrite)
      $reader=[IO.StreamReader]::new($stream)
      try{$text=$reader.ReadToEnd()}finally{$reader.Dispose();$stream.Dispose()}
      if([regex]::IsMatch($text,'(?im)^\s*\d+[.]\d+\s+Error\b|^Error while running event\b|\bException at tick\b|\bnon-recoverable error\b|^stack traceback:$')){throw 'fatal native continuation recovery preparation diagnostic'}
      if(-not $preparation.command_sent -and $text.Contains('Starting RCON interface')){
        . $rconHelper
        $preparation.prepare_receipt=Invoke-MIRLoopbackRconCommands -Port $rconPort -Password $rconPassword -Commands @('/mir-native-continuation-recovery prepare')
        & $assertRecovery ($preparation.prepare_receipt.loopback_only -and $preparation.prepare_receipt.closed -and $preparation.prepare_receipt.command_attempts -eq 1 -and $preparation.prepare_receipt.commands.Count -eq 1 -and $preparation.prepare_receipt.commands[0].complete) 'native continuation recovery preparation RCON authentication or command receipt differs'
        $preparation.command_sent=$true;$preparation.acknowledgement_timer=[Diagnostics.Stopwatch]::StartNew()
        return $false
      }
      if($preparation.command_sent -and -not $preparation.save_sent){
        if(-not $text.Contains('MIR native-continuation preparation recorded; the game is paused.')){
          & $assertRecovery ($null -ne $preparation.acknowledgement_timer -and $preparation.acknowledgement_timer.Elapsed.TotalSeconds -lt 15) 'native continuation recovery preparation acknowledgement timed out'
          return $false
        }
        . $rconHelper
        $preparation.save_offset=$text.Length
        $preparation.save_receipt=Invoke-MIRLoopbackRconCommands -Port $rconPort -Password $rconPassword -Commands @('/save mir5-native-continuation-prepared')
        & $assertRecovery ($preparation.save_receipt.loopback_only -and $preparation.save_receipt.closed -and $preparation.save_receipt.command_attempts -eq 1 -and $preparation.save_receipt.commands.Count -eq 1 -and $preparation.save_receipt.commands[0].complete) 'native continuation recovery prepared-save RCON receipt differs'
        $preparation.save_sent=$true
        return $false
      }
      return $preparation.save_sent -and (Test-Path -LiteralPath $prepared -PathType Leaf) -and $text.Substring($preparation.save_offset).Contains('Saving finished')
    }.GetNewClosure()
    $record.native_continuation_recovery_preparation.stage=Invoke-FixtureStage 'native-continuation-recovery-prepare' @('--server-settings',$recoverySettings.path,'--bind','127.0.0.1','--start-server',$complete,'--rcon-bind',('127.0.0.1:'+$rconPort),'--rcon-password',$rconPassword) $preparationCompletion
    Assert-Fixture ((Get-FixtureSha $complete) -ceq $recoveryInputHash) 'native continuation recovery preparation changed completed input bytes'
    Assert-Fixture ((Test-Path -LiteralPath $prepared -PathType Leaf) -and (Test-HistoricalFixtureSaveComplete $prepared)) 'native continuation recovery prepared save is absent or not closed'
    $record.native_continuation_recovery_preparation.prepared_sha256=Get-FixtureSha $prepared
    $record.native_continuation_recovery_preparation.input_byte_identical=$true
    $record.native_continuation_recovery_preparation.acknowledgement_wait_seconds=[Math]::Round($preparation.acknowledgement_timer.Elapsed.TotalSeconds,3)
    $record.native_continuation_recovery_preparation.prepare_rcon=$preparation.prepare_receipt
    $record.native_continuation_recovery_preparation.save_rcon=$preparation.save_receipt
  }
  $record.status='passed-private-native-fixture'
  }else{
    $record.status='passed-private-native-runtime-load-only'
  }
}catch{
  $record.status='failed';$record.failure=$_.Exception.Message;$record.resource_admission=$_.Exception.Data['mir441_resource_admission'];$failure=$_
}finally{
  try{
    if($null -ne $activation -and -not $activation.closed){$record.library_control_restoration=Complete-MIRLibraryActivation -Activation $activation}
    if($inputSave){
      $record.input_save_byte_identical=(Get-FixtureSha $inputSave) -ceq $ExpectedInputSaveSha256.ToUpperInvariant()
      Assert-Fixture $record.input_save_byte_identical 'native fixture changed the supplied historical save'
    }
    if($null -ne $workingInputSave){
      Assert-Fixture (Test-Path -LiteralPath $workingInputSave.path -PathType Leaf) 'native fixture working input save is absent after engine execution'
      $finalItem=Get-Item -LiteralPath $workingInputSave.path -Force
      $record.input_save_working_copy_final=@{path=[string]$workingInputSave.path;sha256=Get-FixtureSha $workingInputSave.path;bytes=[int64]$finalItem.Length}
    }
  }catch{
    $record.library_control_restoration_failure=$_.Exception.Message
    if($null -eq $failure){$record.status='failed';$record.failure=$_.Exception.Message;$failure=$_}
  }finally{
    if($null -ne $resources){
      $record.process_runs=@($resources.runs.ToArray())
      Write-MIRNativeProbeResult -Context $resources -Record $record
    }
  }
}
if($null -ne $failure){throw $failure}
[pscustomobject]$record
