# One governed process tree owns a loopback host and two graphical clients.
[CmdletBinding(DefaultParameterSetName='Run')]
param(
  [Parameter(Mandatory,ParameterSetName='Run')][string]$ArchiveLibrary,
  [Parameter(Mandatory)][string]$FactorioBin,
  [Parameter(Mandatory)][string]$ProfilePath,
  [Parameter(Mandatory,ParameterSetName='Run')][string[]]$FixtureSources,
  [Parameter(Mandatory)][ValidatePattern('^[A-Fa-f0-9]{64}$')][string]$ExpectedMIRArchiveSha256,
  [Parameter(Mandatory,ParameterSetName='Run')][string]$OutputRoot,
  # Evaluate the existing paired Browser admission against exact profile and
  # engine inputs before any output, library activation or native launch.
  [Parameter(Mandatory,ParameterSetName='ValidateSelection')][switch]$ValidateSelectionOnly,
  [ValidateSet('library-multiplayer','library-paired-browser','scripted-effects-multiplayer','library-row-identity-native')][string]$FixtureCase='library-multiplayer',
  [string]$RetainedRowIdentitySeed,
  [string]$RetainedRowIdentityReceipt,
  [Parameter(ParameterSetName='Run')][int]$RowIdentityInteractiveSessionId,
  # The lower value admits only the bounded functional F200/F210 Library
  # sessions.  Its F210 use is conservative admission, not a measured peak.
  # Other multiplayer fixtures retain the existing 8 GiB process-tree ceiling.
  [ValidateSet(7168,8192)][int]$SessionExpectedPeakMemoryMiB=8192,
  [Parameter(ParameterSetName='Run')][switch]$CollectProcessMemoryObservations,
  [Parameter(ParameterSetName='Run')][switch]$CollectProcessLifetimePeaks,
  [Parameter(ParameterSetName='Run')][string]$CalibrationRestartSave,
  [Parameter(ParameterSetName='Run')][ValidatePattern('^[A-Fa-f0-9]{64}$')][string]$CalibrationRestartSha256,
  # This is an environment-only stop after the fixture's real 120-tick
  # two-client predicate.  It is deliberately opt-in so the qualified Library
  # session continues to use its original profile, identities and GUI path.
  [Parameter(ParameterSetName='Run')][switch]$StandaloneIdentityDiscovery,
  # The current Linux route receives two already-composed, hash-bound display
  # plans.  This wrapper does not own global host-idle/campaign admission or
  # create a second governor; the governed session owns their lifetime.
  [Parameter(ParameterSetName='Run')][System.Collections.IDictionary]$LinuxPrivateDisplays,
  # Fixed pinned allocator measurement control. Its exact descriptor scope
  # selects server-only R04 or the separately bound all-six native launch.
  [Parameter(ParameterSetName='Run')][System.Collections.IDictionary]$LinuxServerAllocator,
  # Bind the two sequential stages to separate write roots and budgets.
  [Parameter(ParameterSetName='Run')][string]$LinuxSessionStoragePlanPath,
  [Parameter(ParameterSetName='Run')][ValidatePattern('^[A-Fa-f0-9]{64}$')][string]$LinuxSessionStoragePlanSha256,
  [Parameter(ParameterSetName='Run')][string]$LinuxPreparationStoragePlanPath,
  [Parameter(ParameterSetName='Run')][ValidatePattern('^[A-Fa-f0-9]{64}$')][string]$LinuxPreparationStoragePlanSha256,
  # Validate the complete current Linux composition without creating a world,
  # starting a display, activating a client, or claiming a seed result.
  [Parameter(ParameterSetName='Run')][switch]$ComposeOnly,
  [Parameter(ParameterSetName='Run')][AllowNull()][IO.FileStream]$LibraryLock=$null,
  [string]$RepoRoot=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
$repo=(Resolve-Path -LiteralPath $RepoRoot).Path
. (Join-Path $repo 'tools/lib/validation/DirectLibraryStartupMeasurement.ps1')
. (Join-Path $repo 'tools/lib/validation/LinuxLibraryServerAllocator.ps1')
function Assert-Session([bool]$Condition,[string]$Message) {
  if(-not $Condition){throw "[mir5-multiplayer-fixture] $Message"}
}
$rowIdentity=$FixtureCase -ceq 'library-row-identity-native'
$rowIdentityPreparation=$null
if($rowIdentity){
  Assert-Session (-not ($StandaloneIdentityDiscovery -or $ComposeOnly -or $CalibrationRestartSave -or
    $CalibrationRestartSha256 -or $CollectProcessMemoryObservations -or $CollectProcessLifetimePeaks -or
    $LinuxPrivateDisplays -or $LinuxServerAllocator -or $LinuxSessionStoragePlanPath -or $LinuxSessionStoragePlanSha256 -or
    $LinuxPreparationStoragePlanPath -or $LinuxPreparationStoragePlanSha256)) 'Library row identity uses its exact Windows sequence'
  . (Join-Path $repo 'tools/lib/validation/LibraryRowIdentityScenario.ps1')
  $rowIdentityPreparation=Read-MIRLibraryRowIdentitySeed $RetainedRowIdentitySeed $RetainedRowIdentityReceipt $ProfilePath $FactorioBin $ExpectedMIRArchiveSha256
  $rowIdentityPins=Get-MIRLibraryRowIdentityPins
  if($ValidateSelectionOnly){
    [pscustomobject]@{kind='MIRLibraryRowIdentitySelectionV1';status='validated-selection-only';case=$FixtureCase;
      engine_sha256=$rowIdentityPins.engine;profile_sha256=$rowIdentityPins.profile;
      seed_sha256=$rowIdentityPins.seed;seed_receipt_sha256=$rowIdentityPins.seed_result;
      native_processes=0;archive_bodies_verified=$false;release_qualification=$false}
    return
  }
  Assert-MIRLibraryRowIdentityDesktop $RowIdentityInteractiveSessionId
  Assert-Session ($null -ne $LibraryLock) 'Library row identity requires the already owned direct-library lock'
}else{
  Assert-Session (-not ($RetainedRowIdentitySeed -or $RetainedRowIdentityReceipt -or $RowIdentityInteractiveSessionId)) 'unexpected Library row identity inputs'
}
$linuxServerAllocatorBinding=$null
if($PSBoundParameters.ContainsKey('LinuxServerAllocator')){
  Assert-Session ($null-ne$LinuxServerAllocator-and$IsLinux-and$FixtureCase-ceq'library-paired-browser'-and$null-ne$LinuxPrivateDisplays-and$CollectProcessMemoryObservations-and$CollectProcessLifetimePeaks-and-not$StandaloneIdentityDiscovery-and-not$ComposeOnly) 'allocator control requires the exact Linux paired Library run'
}
$useSessionStorage=$LinuxSessionStoragePlanPath -or $LinuxSessionStoragePlanSha256
$usePreparationStorage=$LinuxPreparationStoragePlanPath -or $LinuxPreparationStoragePlanSha256
$calibrationSource=$null
if($CalibrationRestartSave -or $CalibrationRestartSha256){
  Assert-Session ($FixtureCase -ceq 'library-paired-browser' -and $CalibrationRestartSave -and $CalibrationRestartSha256) 'calibration requires a paired Browser restart file and SHA-256'
  $calibrationSource=Get-Item -LiteralPath $CalibrationRestartSave
  Assert-Session ($calibrationSource -is [IO.FileInfo] -and -not $calibrationSource.LinkType) 'calibration restart input must be an ordinary file'
  $CalibrationRestartSha256=$CalibrationRestartSha256.ToUpperInvariant()
  Assert-Session ((Get-FileHash -LiteralPath $calibrationSource.FullName).Hash -ceq $CalibrationRestartSha256) 'calibration restart hash differs'
}
if($useSessionStorage -or $usePreparationStorage){
  Assert-Session ($IsLinux -and $null-ne$LinuxPrivateDisplays) 'write-destination plans require the Linux private-display route'
  Assert-Session ($LinuxSessionStoragePlanPath -and $LinuxSessionStoragePlanSha256) 'the session storage plan and SHA-256 must be supplied together'
  if(-not $ComposeOnly -or $usePreparationStorage){
    Assert-Session ($LinuxPreparationStoragePlanPath -and $LinuxPreparationStoragePlanSha256) 'the preparation storage plan and SHA-256 must be supplied together'
  }
}
$loopbackRconHelper=(Resolve-Path -LiteralPath (Join-Path $repo 'tools/lib/validation/LoopbackRcon.ps1')).Path
$loopbackRconHelperItem=Get-Item -LiteralPath $loopbackRconHelper
$loopbackRconHelperIdentity=[ordered]@{path=$loopbackRconHelper;bytes=[int64]$loopbackRconHelperItem.Length;sha256=(Get-FileHash -LiteralPath $loopbackRconHelper -Algorithm SHA256).Hash.ToUpperInvariant()}
Assert-Session (-not $CollectProcessLifetimePeaks -or ($CollectProcessMemoryObservations -and
  -not $StandaloneIdentityDiscovery -and $FixtureCase -cin @('library-multiplayer','library-paired-browser'))) 'lifetime peak counters require opted-in Library memory observations'
function Assert-MultiplayerFixtureSelection {
  param(
    [Parameter(Mandatory)][System.Collections.IDictionary]$Selection,
    [Parameter(Mandatory)][string]$EngineSha256,
    [Parameter(Mandatory)][string]$FixtureCase,
    [string]$ExpectedMIRArchiveSha256,
    [int]$SessionExpectedPeakMemoryMiB=0,
    [switch]$StandaloneIdentityDiscovery,
    [string]$RepoRoot
  )
  # These are the only fixed two-client selections admitted by this harness.
  # Profile kind and fixture case bind each row: F210 remains functional
  # Library-only, while F200 keeps the named paired Browser and Space Age
  # scripted closures distinct from the four-mod Library selections.
  $targets=@(
    [ordered]@{
      fixture_case='library-multiplayer';target='f200'
      kind='mir5-library-multiplayer-f200-native-selection';factorio_line='2.0';base='2.0.77'
      engine_sha256='D3BCFCA4DBEE407D472013B745CE2445D34AF6F021AACC5753EE0DAC54B56B0B';mir='5.0.20000';build_version=84539
      observer_sha256='723D1E7721449FC26040E5E6629416767BDC20AD79CF8723115846DB662A1F87'
      fixture_mods=@('mir-fixture-mir5-library-multiplayer@0.1.0')
      optional_archives=@('more-infinite-research_5.0.20000.zip','mir-fixture-mir5-library-multiplayer_0.1.0.zip')
    }
    [ordered]@{
      fixture_case='library-multiplayer';target='f200'
      kind='mir5-library-multiplayer-current-f200-native-selection';factorio_line='2.0';base='2.0.77'
      engine_sha256='D3BCFCA4DBEE407D472013B745CE2445D34AF6F021AACC5753EE0DAC54B56B0B';mir='5.0.20000';build_version=84539
      observer_sha256='723D1E7721449FC26040E5E6629416767BDC20AD79CF8723115846DB662A1F87'
      fixture_mods=@('mir-fixture-mir5-library-multiplayer@0.1.0')
      optional_archives=@('more-infinite-research_5.0.20000.zip','mir-fixture-mir5-library-multiplayer_0.1.0.zip')
    }
    [ordered]@{
      fixture_case='library-multiplayer';target='f200'
      kind='mir5-library-api-consumers-private-credits-f200-native-selection';factorio_line='2.0';base='2.0.77'
      engine_sha256='D3BCFCA4DBEE407D472013B745CE2445D34AF6F021AACC5753EE0DAC54B56B0B';mir='5.0.20000';build_version=84539
      observer_sha256='723D1E7721449FC26040E5E6629416767BDC20AD79CF8723115846DB662A1F87'
      mir_archive_sha256='1D45A54DB6F911F665A019897518E46D6614AE7E56903B067F93E116DFC2554F'
      fixture_mods=@('mir-fixture-mir5-library-multiplayer@0.3.0','mir-fixture-mir5-api-alpha@0.1.0','mir-fixture-mir5-api-beta@0.1.0')
      optional_archives=@('more-infinite-research_5.0.20000.zip','mir-fixture-mir5-library-multiplayer_0.3.0.zip','mir-fixture-mir5-api-alpha_0.1.0.zip','mir-fixture-mir5-api-beta_0.1.0.zip')
      api_consumer_archive_sha256=[ordered]@{
        'mir-fixture-mir5-api-alpha_0.1.0.zip'='C1A4DB67E8629B64882CF83B275346A3775CE0D93F62501890A778BEFC69DB12'
        'mir-fixture-mir5-api-beta_0.1.0.zip'='9A8ACE418C19CB868FF2A7CBCFC9A7424A2FBE12975842F768564D9B54F232CC'
      }
      session_expected_peak_memory_mib=7168;api_client_consumers=$true;private_credit_checks=$true
    }
    [ordered]@{
      fixture_case='library-multiplayer';target='f210'
      kind='mir5-library-multiplayer-f210-native-selection';factorio_line='2.1';base='2.1.23'
      engine_sha256='FE4A1DA30F322A0D0B8AEB3DF7276332222BAAA143E2352569B723E84B2B9060';mir='5.0.21000';build_version=87750
      observer_sha256='2E1BE5952D2A4CC5C74A0D149E075D247BA110A3FAE5B6768D3EAEBABCEF989C'
      fixture_mods=@('mir-fixture-mir5-library-multiplayer@0.1.0')
      optional_archives=@('more-infinite-research_5.0.21000.zip','mir-fixture-mir5-library-multiplayer_0.1.0.zip')
    }
    [ordered]@{
      fixture_case='library-multiplayer';target='f210-standalone'
      kind='mir5-library-multiplayer-standalone-f210-native-selection';factorio_line='2.1';base='2.1.23'
      engine_sha256='8DC3979B88784C111D51EC942F04345554635A1B93B7BD7CF536A1E7E903DB38';mir='5.0.21000';build_version=87750
      observer_sha256='A15A7D628D66953D2E0C4D4FA288F47CBF9C5678327C7EB3D23ADB5DC78331C0'
      fixture_mods=@('mir-fixture-mir5-library-multiplayer@0.1.0')
      optional_archives=@('more-infinite-research_5.0.21000.zip','mir-fixture-mir5-library-multiplayer_0.1.0.zip')
      standalone_f210=$true
    }
    [ordered]@{
      fixture_case='library-multiplayer';target='f210-standalone'
      kind='mir5-library-current504-standalone-f210-native-selection';factorio_line='2.1';base='2.1.23'
      engine_sha256='8DC3979B88784C111D51EC942F04345554635A1B93B7BD7CF536A1E7E903DB38';mir='5.0.21004';build_version=87750
      mir_archive_sha256='154707C40ED772A09387BF4FB673D337796FFBCEAF1C3C57EA7DB9C3F608E922'
      observer_sha256='A15A7D628D66953D2E0C4D4FA288F47CBF9C5678327C7EB3D23ADB5DC78331C0'
      fixture_mods=@('mir-fixture-mir5-library-multiplayer@0.1.0')
      optional_archives=@('more-infinite-research_5.0.21004.zip','mir-fixture-mir5-library-multiplayer_0.1.0.zip')
      session_expected_peak_memory_mib=7168;standalone_f210=$true
    }
    [ordered]@{
      fixture_case='library-multiplayer';target='f210-standalone'
      kind='mir5-library-api-consumers-standalone-f210-native-selection';factorio_line='2.1';base='2.1.23'
      engine_sha256='8DC3979B88784C111D51EC942F04345554635A1B93B7BD7CF536A1E7E903DB38';mir='5.0.21000';build_version=87750
      observer_sha256='A15A7D628D66953D2E0C4D4FA288F47CBF9C5678327C7EB3D23ADB5DC78331C0'
      mir_archive_sha256='2ABAF369E020D8AD18A0C04940A8811BECFA5E63E5B479C668E2D3A3123D032B'
      fixture_mods=@('mir-fixture-mir5-library-multiplayer@0.1.0','mir-fixture-mir5-api-alpha@0.1.0','mir-fixture-mir5-api-beta@0.1.0')
      optional_archives=@('more-infinite-research_5.0.21000.zip','mir-fixture-mir5-library-multiplayer_0.1.0.zip','mir-fixture-mir5-api-alpha_0.1.0.zip','mir-fixture-mir5-api-beta_0.1.0.zip')
      api_consumer_archive_sha256=[ordered]@{
        'mir-fixture-mir5-api-alpha_0.1.0.zip'='DB5ED843FA9D85A1ABDC22595E62D315CA1A2191C846208079F85D4D016CE904'
        'mir-fixture-mir5-api-beta_0.1.0.zip'='690004F145E8B0DD52B4030BD8B27F7B581495EEFAAC5CB3A2F30A23FCA08951'
      }
      standalone_f210=$true;api_client_consumers=$true
    }
    [ordered]@{
      fixture_case='library-multiplayer';target='f210-standalone'
      kind='mir5-library-api-consumers-current-standalone-f210-native-selection';factorio_line='2.1';base='2.1.23'
      engine_sha256='8DC3979B88784C111D51EC942F04345554635A1B93B7BD7CF536A1E7E903DB38';mir='5.0.21000';build_version=87750
      observer_sha256='A15A7D628D66953D2E0C4D4FA288F47CBF9C5678327C7EB3D23ADB5DC78331C0'
      mir_archive_sha256='A8D0A4590154F3106E59BDB269F1AEB3ED8CC523F18F00ED7D76DC89059F5B8D'
      fixture_mods=@('mir-fixture-mir5-library-multiplayer@0.1.0','mir-fixture-mir5-api-alpha@0.1.0','mir-fixture-mir5-api-beta@0.1.0')
      optional_archives=@('more-infinite-research_5.0.21000.zip','mir-fixture-mir5-library-multiplayer_0.1.0.zip','mir-fixture-mir5-api-alpha_0.1.0.zip','mir-fixture-mir5-api-beta_0.1.0.zip')
      api_consumer_archive_sha256=[ordered]@{
        'mir-fixture-mir5-api-alpha_0.1.0.zip'='DB5ED843FA9D85A1ABDC22595E62D315CA1A2191C846208079F85D4D016CE904'
        'mir-fixture-mir5-api-beta_0.1.0.zip'='690004F145E8B0DD52B4030BD8B27F7B581495EEFAAC5CB3A2F30A23FCA08951'
      }
      session_expected_peak_memory_mib=7168;standalone_f210=$true;api_client_consumers=$true
    }
    [ordered]@{
      fixture_case='library-multiplayer';target='f210-standalone'
      kind='mir5-library-api-consumers-current-space-age-standalone-f210-native-selection';factorio_line='2.1';base='2.1.23'
      engine_sha256='8DC3979B88784C111D51EC942F04345554635A1B93B7BD7CF536A1E7E903DB38';mir='5.0.21000';build_version=87750
      observer_sha256='A15A7D628D66953D2E0C4D4FA288F47CBF9C5678327C7EB3D23ADB5DC78331C0'
      mir_archive_sha256='A8D0A4590154F3106E59BDB269F1AEB3ED8CC523F18F00ED7D76DC89059F5B8D'
      fixture_mods=@('elevated-rails@2.1.23','quality@2.1.23','recycler@2.1.23','space-age@2.1.23','mir-fixture-mir5-library-multiplayer@0.2.0','mir-fixture-mir5-api-alpha@0.1.0','mir-fixture-mir5-api-beta@0.1.0')
      optional_archives=@('more-infinite-research_5.0.21000.zip','mir-fixture-mir5-library-multiplayer_0.2.0.zip','mir-fixture-mir5-api-alpha_0.1.0.zip','mir-fixture-mir5-api-beta_0.1.0.zip')
      api_consumer_archive_sha256=[ordered]@{
        'mir-fixture-mir5-api-alpha_0.1.0.zip'='DB5ED843FA9D85A1ABDC22595E62D315CA1A2191C846208079F85D4D016CE904'
        'mir-fixture-mir5-api-beta_0.1.0.zip'='690004F145E8B0DD52B4030BD8B27F7B581495EEFAAC5CB3A2F30A23FCA08951'
      }
      session_expected_peak_memory_mib=8192;standalone_f210=$true;api_client_consumers=$true;space_age_library=$true
    }
    [ordered]@{
      fixture_case='library-multiplayer';target='f210-standalone'
      kind='mir5-library-api-consumers-private-credits-standalone-f210-native-selection';factorio_line='2.1';base='2.1.23'
      engine_sha256='8DC3979B88784C111D51EC942F04345554635A1B93B7BD7CF536A1E7E903DB38';mir='5.0.21000';build_version=87750
      observer_sha256='A15A7D628D66953D2E0C4D4FA288F47CBF9C5678327C7EB3D23ADB5DC78331C0'
      mir_archive_sha256='2DDD2A4C967BEF07830218442AE4441BEECD5B9ECE0AC86B09A5F6586BBA80E5'
      fixture_mods=@('mir-fixture-mir5-library-multiplayer@0.3.0','mir-fixture-mir5-api-alpha@0.1.0','mir-fixture-mir5-api-beta@0.1.0')
      optional_archives=@('more-infinite-research_5.0.21000.zip','mir-fixture-mir5-library-multiplayer_0.3.0.zip','mir-fixture-mir5-api-alpha_0.1.0.zip','mir-fixture-mir5-api-beta_0.1.0.zip')
      api_consumer_archive_sha256=[ordered]@{
        'mir-fixture-mir5-api-alpha_0.1.0.zip'='DB5ED843FA9D85A1ABDC22595E62D315CA1A2191C846208079F85D4D016CE904'
        'mir-fixture-mir5-api-beta_0.1.0.zip'='690004F145E8B0DD52B4030BD8B27F7B581495EEFAAC5CB3A2F30A23FCA08951'
      }
      session_expected_peak_memory_mib=7168;standalone_f210=$true;api_client_consumers=$true;private_credit_checks=$true
    }
    [ordered]@{
      fixture_case='library-multiplayer';target='f210-standalone'
      kind='mir5-library-api-consumers-private-credits-space-age-standalone-f210-native-selection';factorio_line='2.1';base='2.1.23'
      engine_sha256='8DC3979B88784C111D51EC942F04345554635A1B93B7BD7CF536A1E7E903DB38';mir='5.0.21000';build_version=87750
      observer_sha256='A15A7D628D66953D2E0C4D4FA288F47CBF9C5678327C7EB3D23ADB5DC78331C0'
      mir_archive_sha256='2DDD2A4C967BEF07830218442AE4441BEECD5B9ECE0AC86B09A5F6586BBA80E5'
      fixture_mods=@('elevated-rails@2.1.23','quality@2.1.23','recycler@2.1.23','space-age@2.1.23','mir-fixture-mir5-library-multiplayer@0.3.0','mir-fixture-mir5-api-alpha@0.1.0','mir-fixture-mir5-api-beta@0.1.0')
      optional_archives=@('more-infinite-research_5.0.21000.zip','mir-fixture-mir5-library-multiplayer_0.3.0.zip','mir-fixture-mir5-api-alpha_0.1.0.zip','mir-fixture-mir5-api-beta_0.1.0.zip')
      api_consumer_archive_sha256=[ordered]@{
        'mir-fixture-mir5-api-alpha_0.1.0.zip'='DB5ED843FA9D85A1ABDC22595E62D315CA1A2191C846208079F85D4D016CE904'
        'mir-fixture-mir5-api-beta_0.1.0.zip'='690004F145E8B0DD52B4030BD8B27F7B581495EEFAAC5CB3A2F30A23FCA08951'
      }
      session_expected_peak_memory_mib=8192;standalone_f210=$true;api_client_consumers=$true;space_age_library=$true;private_credit_checks=$true
    }
    [ordered]@{
      fixture_case='library-multiplayer';target='f210-standalone'
      kind='mir5-library-restoration-cfeac3-space-age-standalone-f210-native-selection';factorio_line='2.1';base='2.1.23'
      engine_sha256='8DC3979B88784C111D51EC942F04345554635A1B93B7BD7CF536A1E7E903DB38';mir='5.0.21000';build_version=87750
      observer_sha256='A15A7D628D66953D2E0C4D4FA288F47CBF9C5678327C7EB3D23ADB5DC78331C0'
      mir_archive_sha256='1EF57E3ACD05BE9B1097AC3744C913933A7784FE6513F12C2771B0096CDB2029'
      fixture_mods=@('elevated-rails@2.1.23','quality@2.1.23','recycler@2.1.23','space-age@2.1.23','mir-fixture-mir5-library-multiplayer@0.3.0','mir-fixture-mir5-api-alpha@0.1.0','mir-fixture-mir5-api-beta@0.1.0')
      optional_archives=@('more-infinite-research_5.0.21000.zip','mir-fixture-mir5-library-multiplayer_0.3.0.zip','mir-fixture-mir5-api-alpha_0.1.0.zip','mir-fixture-mir5-api-beta_0.1.0.zip')
      api_consumer_archive_sha256=[ordered]@{
        'mir-fixture-mir5-api-alpha_0.1.0.zip'='DB5ED843FA9D85A1ABDC22595E62D315CA1A2191C846208079F85D4D016CE904'
        'mir-fixture-mir5-api-beta_0.1.0.zip'='0E48351A5D515506B133ED16FE265119D72EB781FA2A4473D1771C451C3EB633'
      }
      session_expected_peak_memory_mib=8192;standalone_f210=$true;api_client_consumers=$true;space_age_library=$true;private_credit_checks=$true
    }
    [ordered]@{
      fixture_case='library-multiplayer';target='standalone-identity-discovery'
      kind='mir5-library-standalone-identity-discovery-f210-selection';factorio_line='2.1';base='2.1.23'
      engine_sha256='8DC3979B88784C111D51EC942F04345554635A1B93B7BD7CF536A1E7E903DB38';mir='5.0.21000';build_version=87750
      observer_sha256='A15A7D628D66953D2E0C4D4FA288F47CBF9C5678327C7EB3D23ADB5DC78331C0'
      mir_archive_sha256='C563CB5B96C9E64CB3373BDB60CF5C8B7D3C97E93EADB8F924443C703CDC024D'
      fixture_mods=@('mir-fixture-mir5-library-multiplayer@0.1.1')
      optional_archives=@('more-infinite-research_5.0.21000.zip','mir-fixture-mir5-library-multiplayer_0.1.1.zip')
      fixture_archive_required=$true;standalone_identity_discovery=$true
    }
    [ordered]@{
      fixture_case='library-multiplayer';target='f210'
      kind='mir5-library-api-consumers-f210-native-selection';factorio_line='2.1';base='2.1.23'
      engine_sha256='FE4A1DA30F322A0D0B8AEB3DF7276332222BAAA143E2352569B723E84B2B9060';mir='5.0.21000';build_version=87750
      observer_sha256='2E1BE5952D2A4CC5C74A0D149E075D247BA110A3FAE5B6768D3EAEBABCEF989C'
      mir_archive_sha256='428A789CA03828D2F7F93EC65C49FD3157FD6D547CC569DDA2C0129D6504647A'
      fixture_mods=@('mir-fixture-mir5-library-multiplayer@0.1.0','mir-fixture-mir5-api-alpha@0.1.0','mir-fixture-mir5-api-beta@0.1.0')
      optional_archives=@('more-infinite-research_5.0.21000.zip','mir-fixture-mir5-library-multiplayer_0.1.0.zip','mir-fixture-mir5-api-alpha_0.1.0.zip','mir-fixture-mir5-api-beta_0.1.0.zip')
      api_client_consumers=$true
    }
    [ordered]@{
      # This is the current Linux-only fresh Library route.  It deliberately
      # remains a separate target: it does not retag the retained 2.1.23
      # Windows selections or make their receipts portable by assertion.
      fixture_case='library-multiplayer';target='f210-current-linux'
      kind='mir5-library-api-consumers-current-linux-f210-native-selection';factorio_line='2.1';base='2.1.24'
      engine_sha256='1CD21159CB48B92C7258407ECD9D52CFE900F276A52D4DDA9577DCDB27AFC0CF';mir='5.0.21017';build_version=87808
      observer_sha256='A15A7D628D66953D2E0C4D4FA288F47CBF9C5678327C7EB3D23ADB5DC78331C0'
      mir_archive_sha256='5B22C97C4E63456AC4F6F4C28784B039A1AE9A6B09886D15FF068B740421CB50'
      fixture_archive_sha256='CED93A4FDBB955E3C8FC82487CB27F1236AD7B4E4FFC95156737B2890BDBA862'
      fixture_archive_name='mir-fixture-mir5-library-multiplayer_0.1.2.zip'
      fixture_source_revision='3c6cf808745fe88741ceea0a33bf950cec8f8176'
      fixture_source_metadata='info-f210-current-517.json';fixture_version='0.1.2'
      fixture_mods=@('mir-fixture-mir5-library-multiplayer@0.1.2','mir-fixture-mir5-api-alpha@0.1.0','mir-fixture-mir5-api-beta@0.1.0')
      optional_archives=@('more-infinite-research_5.0.21017.zip','mir-fixture-mir5-library-multiplayer_0.1.2.zip','mir-fixture-mir5-api-alpha_0.1.0.zip','mir-fixture-mir5-api-beta_0.1.0.zip')
      api_consumer_archive_sha256=[ordered]@{
        'mir-fixture-mir5-api-alpha_0.1.0.zip'='DB5ED843FA9D85A1ABDC22595E62D315CA1A2191C846208079F85D4D016CE904'
        'mir-fixture-mir5-api-beta_0.1.0.zip'='943AF6BF26C0B4C0CE4861C1E25CAC0CB90DACF08A7A8229669A1DA481F01894'
      }
      session_expected_peak_memory_mib=7168;standalone_f210=$true;api_client_consumers=$true;linux_private_displays=$true
    }
    [ordered]@{
      # The responsive observer is a new current Linux target.  It does not
      # alter the retained fixed-grid fixture, archive, or historical profile.
      fixture_case='library-multiplayer';target='f210-current-linux-responsive'
      kind='mir5-library-api-consumers-current-linux-responsive-f210-native-selection';factorio_line='2.1';base='2.1.24'
      engine_sha256='1CD21159CB48B92C7258407ECD9D52CFE900F276A52D4DDA9577DCDB27AFC0CF';mir='5.0.21017';build_version=87808
      observer_sha256='A15A7D628D66953D2E0C4D4FA288F47CBF9C5678327C7EB3D23ADB5DC78331C0'
      mir_archive_sha256='5B22C97C4E63456AC4F6F4C28784B039A1AE9A6B09886D15FF068B740421CB50'
      fixture_archive_sha256='E7340D20575B726BF25BBBAC85257E82A6BF2B657A97C4C9A687A0500752CEFD'
      fixture_archive_name='mir-fixture-mir5-library-multiplayer_0.1.3.zip'
      fixture_source_revision='ef6e173a628fd8acd5e95975c40c515c2cc2ba23'
      fixture_source_metadata='info-f210-current-517-responsive.json';fixture_version='0.1.3'
      fixture_mods=@('mir-fixture-mir5-library-multiplayer@0.1.3','mir-fixture-mir5-api-alpha@0.1.0','mir-fixture-mir5-api-beta@0.1.0')
      optional_archives=@('more-infinite-research_5.0.21017.zip','mir-fixture-mir5-library-multiplayer_0.1.3.zip','mir-fixture-mir5-api-alpha_0.1.0.zip','mir-fixture-mir5-api-beta_0.1.0.zip')
      api_consumer_archive_sha256=[ordered]@{
        'mir-fixture-mir5-api-alpha_0.1.0.zip'='DB5ED843FA9D85A1ABDC22595E62D315CA1A2191C846208079F85D4D016CE904'
        'mir-fixture-mir5-api-beta_0.1.0.zip'='943AF6BF26C0B4C0CE4861C1E25CAC0CB90DACF08A7A8229669A1DA481F01894'
      }
      session_expected_peak_memory_mib=7168;standalone_f210=$true;api_client_consumers=$true;linux_private_displays=$true
    }
    [ordered]@{
      # This Availability-observer successor keeps the responsive route
      # separate from both the retained fixed-grid and 0.1.3 inputs.
      fixture_case='library-multiplayer';target='f210-current-linux-responsive-v014'
      kind='mir5-library-api-consumers-current-linux-responsive-v014-f210-native-selection';factorio_line='2.1';base='2.1.24'
      engine_sha256='1CD21159CB48B92C7258407ECD9D52CFE900F276A52D4DDA9577DCDB27AFC0CF';mir='5.0.21017';build_version=87808
      observer_sha256='A15A7D628D66953D2E0C4D4FA288F47CBF9C5678327C7EB3D23ADB5DC78331C0'
      mir_archive_sha256='5B22C97C4E63456AC4F6F4C28784B039A1AE9A6B09886D15FF068B740421CB50'
      fixture_archive_sha256='B3714EE98C860BCD873B9AA00678C93F1D74D55D22AE54E49C3B70811548C706'
      fixture_archive_name='mir-fixture-mir5-library-multiplayer_0.1.4.zip'
      fixture_source_revision='b96435710ab415dcff9aa5614fc9868956f6d5af'
      fixture_source_metadata='info-f210-current-517-responsive-v014.json';fixture_version='0.1.4'
      fixture_mods=@('mir-fixture-mir5-library-multiplayer@0.1.4','mir-fixture-mir5-api-alpha@0.1.0','mir-fixture-mir5-api-beta@0.1.0')
      optional_archives=@('more-infinite-research_5.0.21017.zip','mir-fixture-mir5-library-multiplayer_0.1.4.zip','mir-fixture-mir5-api-alpha_0.1.0.zip','mir-fixture-mir5-api-beta_0.1.0.zip')
      api_consumer_archive_sha256=[ordered]@{
        'mir-fixture-mir5-api-alpha_0.1.0.zip'='DB5ED843FA9D85A1ABDC22595E62D315CA1A2191C846208079F85D4D016CE904'
        'mir-fixture-mir5-api-beta_0.1.0.zip'='943AF6BF26C0B4C0CE4861C1E25CAC0CB90DACF08A7A8229669A1DA481F01894'
      }
      session_expected_peak_memory_mib=7168;standalone_f210=$true;api_client_consumers=$true;linux_private_displays=$true
    }
    [ordered]@{
      # This queue-context successor keeps the responsive 0.1.3/0.1.4 routes
      # immutable while binding the actual settled-queue display contract.
      fixture_case='library-multiplayer';target='f210-current-linux-responsive-v015'
      kind='mir5-library-api-consumers-current-linux-responsive-v015-f210-native-selection';factorio_line='2.1';base='2.1.24'
      engine_sha256='1CD21159CB48B92C7258407ECD9D52CFE900F276A52D4DDA9577DCDB27AFC0CF';mir='5.0.21017';build_version=87808
      observer_sha256='A15A7D628D66953D2E0C4D4FA288F47CBF9C5678327C7EB3D23ADB5DC78331C0'
      mir_archive_sha256='5B22C97C4E63456AC4F6F4C28784B039A1AE9A6B09886D15FF068B740421CB50'
      fixture_archive_sha256='CAC05BAE5E3D67D85681B9C0FEC376D71809A7A4E6811A274C6468ADD8ED36FC'
      fixture_archive_name='mir-fixture-mir5-library-multiplayer_0.1.5.zip'
      fixture_source_revision='0dac003903a317137cf993b5bd22074a3e5013a8'
      fixture_source_metadata='info-f210-current-517-responsive-v015.json';fixture_version='0.1.5'
      fixture_mods=@('mir-fixture-mir5-library-multiplayer@0.1.5','mir-fixture-mir5-api-alpha@0.1.0','mir-fixture-mir5-api-beta@0.1.0')
      optional_archives=@('more-infinite-research_5.0.21017.zip','mir-fixture-mir5-library-multiplayer_0.1.5.zip','mir-fixture-mir5-api-alpha_0.1.0.zip','mir-fixture-mir5-api-beta_0.1.0.zip')
      api_consumer_archive_sha256=[ordered]@{
        'mir-fixture-mir5-api-alpha_0.1.0.zip'='DB5ED843FA9D85A1ABDC22595E62D315CA1A2191C846208079F85D4D016CE904'
        'mir-fixture-mir5-api-beta_0.1.0.zip'='943AF6BF26C0B4C0CE4861C1E25CAC0CB90DACF08A7A8229669A1DA481F01894'
      }
      session_expected_peak_memory_mib=7168;standalone_f210=$true;api_client_consumers=$true;linux_private_displays=$true
    }
    [ordered]@{
      fixture_case='library-paired-browser';target='f200'
      kind='mir5-library-paired-browser-f200-native-selection';factorio_line='2.0';base='2.0.77'
      engine_sha256='D3BCFCA4DBEE407D472013B745CE2445D34AF6F021AACC5753EE0DAC54B56B0B';mir='4.7.20002';build_version=84539
      observer_sha256='723D1E7721449FC26040E5E6629416767BDC20AD79CF8723115846DB662A1F87'
      paired_arm='published'
      fixture_mods=@('mir-fixture-mir5-library-paired-browser@0.1.0','mir-fixture-mir5-library-paired-browser-arm-published@0.1.0')
      optional_archives=@('more-infinite-research_4.7.20002.zip','mir-fixture-mir5-library-paired-browser_0.1.0.zip','mir-fixture-mir5-library-paired-browser-arm-published_0.1.0.zip')
    }
    [ordered]@{
      fixture_case='library-paired-browser';target='f200'
      kind='mir5-library-paired-browser-f200-native-selection';factorio_line='2.0';base='2.0.77'
      engine_sha256='D3BCFCA4DBEE407D472013B745CE2445D34AF6F021AACC5753EE0DAC54B56B0B';mir='5.0.20000';build_version=84539
      observer_sha256='723D1E7721449FC26040E5E6629416767BDC20AD79CF8723115846DB662A1F87'
      paired_arm='mir5'
      fixture_mods=@('mir-fixture-mir5-library-paired-browser@0.1.0','mir-fixture-mir5-library-paired-browser-arm-mir5@0.1.0')
      optional_archives=@('more-infinite-research_5.0.20000.zip','mir-fixture-mir5-library-paired-browser_0.1.0.zip','mir-fixture-mir5-library-paired-browser-arm-mir5_0.1.0.zip')
    }
    [ordered]@{
      fixture_case='scripted-effects-multiplayer';target='f200'
      kind='mir5-scripted-effects-multiplayer-f200-space-age-native-selection';factorio_line='2.0';base='2.0.77'
      engine_sha256='D3BCFCA4DBEE407D472013B745CE2445D34AF6F021AACC5753EE0DAC54B56B0B';mir='5.0.20000';build_version=84539
      observer_sha256='723D1E7721449FC26040E5E6629416767BDC20AD79CF8723115846DB662A1F87'
      fixture_mods=@('elevated-rails@2.0.77','quality@2.0.77','space-age@2.0.77','mir-fixture-mir5-scripted-effects-multiplayer@0.1.0')
      optional_archives=@('more-infinite-research_5.0.20000.zip','mir-fixture-mir5-scripted-effects-multiplayer_0.1.0.zip')
    }
  )
  if ($FixtureCase -ceq 'library-paired-browser') {
    Assert-Session (-not [string]::IsNullOrWhiteSpace($RepoRoot)) 'paired Library archive register requires the repository root'
    $pins = @(Get-Content -LiteralPath (Join-Path $RepoRoot 'tests/fixtures/library-paired-browser/candidate-archives.lua'))
    Assert-Session ($pins.Count -ge 3 -and $pins[0] -ceq 'return {' -and $pins[-1] -ceq '}') 'paired Library archive register shape differs'
    $pairedBrowserArchives = [ordered]@{}
    foreach ($line in $pins[1..($pins.Count - 2)]) {
      Assert-Session ($line -cmatch '^  \{ version = "(5\.0\.200[0-9]{2})", sha256 = "([A-F0-9]{64})" \},$') 'paired Library archive register row differs'
      $version, $sha256 = $Matches[1], $Matches[2]
      $hashes = @($pairedBrowserArchives[$version] | Where-Object { $null -ne $_ })
      Assert-Session ($hashes -cnotcontains $sha256) 'duplicate paired Library archive binding'
      $pairedBrowserArchives[$version] = $hashes + $sha256
    }
    foreach($version in $pairedBrowserArchives.Keys){
      $targets+=,[ordered]@{
        fixture_case='library-paired-browser';target='f200'
        kind='mir5-library-paired-browser-f200-native-selection';factorio_line='2.0';base='2.0.77'
        engine_sha256='D3BCFCA4DBEE407D472013B745CE2445D34AF6F021AACC5753EE0DAC54B56B0B';mir=$version;build_version=84539
        observer_sha256='723D1E7721449FC26040E5E6629416767BDC20AD79CF8723115846DB662A1F87'
        mir_archive_sha256=$pairedBrowserArchives[$version]
        paired_arm='mir5'
        fixture_mods=@('mir-fixture-mir5-library-paired-browser@0.1.0','mir-fixture-mir5-library-paired-browser-arm-mir5@0.1.0')
        optional_archives=@("more-infinite-research_$version.zip",'mir-fixture-mir5-library-paired-browser_0.1.0.zip','mir-fixture-mir5-library-paired-browser-arm-mir5_0.1.0.zip')
      }
    }
    if ($Selection['kind'] -ceq 'mir5-library-paired-browser-linux-f200-native-selection') {
      foreach ($paired in @($targets | Where-Object {
        $_.fixture_case -ceq $FixtureCase -and ($_.paired_arm -ceq 'published' -or $_.Contains('mir_archive_sha256'))
      })) {
        $paired.kind = [string]$Selection['kind']
        $paired.engine_sha256 = '09D06EE8543BE7363DD7B061A943D377121D7941E6D3552F32E341D13AFD80A3'
        $paired.linux_private_displays = $true
        if ($paired.paired_arm -ceq 'published') {
          $paired.mir_archive_sha256 = 'F3943EB4D69CCDAC41BD9F922AD03A5C78F34F22D8E7FA5A88A7A658AB1010B7'
        }
      }
    }
  }
  # Two explicit disposable positive-state variants reuse the exact corrected
  # player/API/engine inputs, with separately named fixture0.4 metadata.
  foreach($baseKind in @('mir5-library-api-consumers-private-credits-f200-native-selection','mir5-library-api-consumers-private-credits-standalone-f210-native-selection')){
    $original=@($targets|Where-Object {$_.kind-ceq$baseKind})
    Assert-Session ($original.Count-eq1) 'positive-state base admission is ambiguous'
    $positive=[ordered]@{}
    foreach($entry in $original[0].GetEnumerator()){$positive[$entry.Key]=$entry.Value}
    $positive.kind=$baseKind.Replace('private-credits','positive-state')
    $positive.fixture_mods=@($positive.fixture_mods|ForEach-Object {$_.Replace('multiplayer@0.3.0','multiplayer@0.4.0')})
    $positive.optional_archives=@($positive.optional_archives|ForEach-Object {$_.Replace('multiplayer_0.3.0','multiplayer_0.4.0')})
    $positive.positive_private_state_checks=$true
    $targets+=,$positive
  }
  Assert-Session ($Selection.Contains('target') -and $Selection['target'] -is [string] -and $Selection.Contains('kind') -and $Selection['kind'] -is [string]) 'requires an admitted multiplayer fixture target'
  $mirRows=@($Selection['mods']|Where-Object { $_ -is [System.Collections.IDictionary] -and $_['name'] -is [string] -and $_['name'] -ceq 'more-infinite-research' -and $_['version'] -is [string] })
  $matches=@($targets|Where-Object {
    $_.fixture_case -ceq $FixtureCase -and $_.target -ceq [string]$Selection['target'] -and $_.kind -ceq [string]$Selection['kind'] -and
    $mirRows.Count -eq 1 -and $mirRows[0]['version'] -ceq $_.mir -and
    $(if($StandaloneIdentityDiscovery){$_.Contains('standalone_identity_discovery') -and $_.standalone_identity_discovery -eq $true}else{-not $_.Contains('standalone_identity_discovery')})
  })
  Assert-Session ($matches.Count -eq 1) 'requires an admitted multiplayer fixture target'
  $target=$matches[0]
  Assert-Session (($Selection['schema'] -is [int] -or $Selection['schema'] -is [long]) -and [int64]$Selection['schema'] -eq 1 -and $Selection['kind'] -ceq $target.kind -and $Selection['factorio_line'] -ceq $target.factorio_line -and $Selection['settings_mode'] -ceq 'Defaults') 'multiplayer fixture profile identity differs'
  Assert-Session ($Selection.Contains('engine') -and $Selection['engine'] -is [System.Collections.IDictionary]) 'multiplayer fixture profile engine is absent'
  $engine=$Selection['engine']
  Assert-Session ($engine.Count -eq 2 -and $engine['version'] -ceq $target.base -and $engine['sha256'] -ceq $target.engine_sha256 -and $EngineSha256 -ceq $target.engine_sha256) 'multiplayer fixture engine differs'
  $expectedMods=@(('base@'+$target.base),'mir-fixture-mir5-active-mods-observer@0.1.0',('more-infinite-research@'+$target.mir))+@($target.fixture_mods)
  Assert-Session ($Selection.Contains('mods') -and @($Selection['mods']).Count -eq $expectedMods.Count) 'multiplayer fixture mod closure count differs'
  $mods=[Collections.Generic.List[string]]::new()
  foreach($mod in @($Selection['mods'])){
    Assert-Session ($mod -is [System.Collections.IDictionary] -and $mod.Count -eq 3 -and $mod['name'] -is [string] -and $mod['version'] -is [string] -and $mod['enabled'] -is [bool] -and $mod['enabled'] -eq $true) 'multiplayer fixture mod row differs'
    [void]$mods.Add(([string]$mod['name'])+'@'+([string]$mod['version']))
  }
  Assert-Session ((@($mods|Sort-Object)-join '|') -ceq (@($expectedMods|Sort-Object)-join '|')) 'multiplayer fixture mod closure differs'
  Assert-Session ($Selection.Contains('archive_sha256') -and $Selection['archive_sha256'] -is [System.Collections.IDictionary]) 'multiplayer fixture archive binding is absent'
  $archives=$Selection['archive_sha256'];$observer='mir-fixture-mir5-active-mods-observer_0.1.0.zip'
  $allowedArchives=@($observer)+@($target.optional_archives)
  Assert-Session ($archives.Contains($observer) -and $archives[$observer] -ceq $target.observer_sha256) 'multiplayer fixture observer archive differs'
  $registryBoundMIR=$target.Contains('mir_archive_sha256')
  # Paired Browser's older unregistered profiles still bind their declared
  # archive to the caller's expected hash. Apply the same rule on both paths.
  if($registryBoundMIR -or ($FixtureCase -ceq 'library-paired-browser' -and $PSBoundParameters.ContainsKey('ExpectedMIRArchiveSha256'))){
    $mirArchive='more-infinite-research_'+$target.mir+'.zip'
    $selectedHash=$archives[$mirArchive]
    Assert-Session ($selectedHash -is [string] -and $selectedHash -cmatch '^[A-F0-9]{64}$' -and (-not $registryBoundMIR -or @($target.mir_archive_sha256) -ccontains $selectedHash)) 'multiplayer fixture MIR archive differs'
    if($PSBoundParameters.ContainsKey('ExpectedMIRArchiveSha256')){
      Assert-Session ($ExpectedMIRArchiveSha256 -cmatch '^[A-Fa-f0-9]{64}$' -and $ExpectedMIRArchiveSha256.ToUpperInvariant() -ceq $selectedHash) 'multiplayer fixture expected MIR archive differs'
    }
    if($registryBoundMIR){$target.mir_archive_sha256=$selectedHash}
  }
  if($target.Contains('session_expected_peak_memory_mib')){
    Assert-Session ($Selection.Contains('session_expected_peak_memory_mib') -and ($Selection['session_expected_peak_memory_mib'] -is [int] -or $Selection['session_expected_peak_memory_mib'] -is [long]) -and [int64]$Selection['session_expected_peak_memory_mib'] -eq [int64]$target.session_expected_peak_memory_mib) 'multiplayer fixture session admission differs'
    Assert-Session ($SessionExpectedPeakMemoryMiB -eq [int]$target.session_expected_peak_memory_mib) 'multiplayer fixture expected session admission differs'
  }
  if($target.Contains('space_age_library')){
    Assert-Session ($target.space_age_library -is [bool] -and $target.space_age_library -and $Selection.Contains('space_age_library') -and $Selection['space_age_library'] -is [bool] -and $Selection['space_age_library'] -eq $true) 'multiplayer fixture Space Age Library selection differs'
  }
  if($target.Contains('private_credit_checks')){
    Assert-Session ($target.private_credit_checks -is [bool] -and $target.private_credit_checks -and $Selection.Contains('private_credit_checks') -and $Selection['private_credit_checks'] -is [bool] -and $Selection['private_credit_checks'] -eq $true) 'multiplayer fixture private-credit selection differs'
  }else{
    Assert-Session (-not $Selection.Contains('private_credit_checks')) 'multiplayer fixture unexpected private-credit selection differs'
  }
  if($target.Contains('fixture_archive_required')){
    $fixtureArchive='mir-fixture-mir5-library-multiplayer_0.1.1.zip'
    Assert-Session ($target.fixture_archive_required -is [bool] -and $target.fixture_archive_required -and $archives.Contains($fixtureArchive) -and $archives[$fixtureArchive] -is [string] -and $archives[$fixtureArchive] -cmatch '^[A-F0-9]{64}$') 'standalone identity discovery fixture archive differs'
  }
  if($target.Contains('positive_private_state_checks')){
    Assert-Session ($Selection.Contains('positive_private_state_checks') -and $Selection.positive_private_state_checks -is [bool] -and $Selection.positive_private_state_checks) 'positive-state selection differs'
  }else{
    Assert-Session (-not $Selection.Contains('positive_private_state_checks')) 'unexpected positive-state selection'
  }
  if($target.Contains('api_consumer_archive_sha256')){
    $apiArchives=$target.api_consumer_archive_sha256
    Assert-Session ($apiArchives -is [System.Collections.IDictionary] -and $apiArchives.Count-eq2) 'standalone API consumer archive binding differs'
    foreach($entry in $apiArchives.GetEnumerator()){
      Assert-Session ($entry.Key -is [string] -and $entry.Value -is [string] -and $entry.Value -cmatch '^[A-F0-9]{64}$' -and $archives.Contains([string]$entry.Key) -and $archives[[string]$entry.Key] -ceq [string]$entry.Value) "standalone API consumer archive differs: $($entry.Key)"
    }
  }
  if($target.Contains('fixture_archive_sha256')){
    $currentFixtureBindings=[ordered]@{
      'mir-fixture-mir5-library-multiplayer_0.1.2.zip'=[ordered]@{metadata='info-f210-current-517.json';version='0.1.2'}
      'mir-fixture-mir5-library-multiplayer_0.1.3.zip'=[ordered]@{metadata='info-f210-current-517-responsive.json';version='0.1.3'}
      'mir-fixture-mir5-library-multiplayer_0.1.4.zip'=[ordered]@{metadata='info-f210-current-517-responsive-v014.json';version='0.1.4'}
      'mir-fixture-mir5-library-multiplayer_0.1.5.zip'=[ordered]@{metadata='info-f210-current-517-responsive-v015.json';version='0.1.5'}
    }
    $fixtureBinding=if($target.Contains('fixture_archive_name')){$currentFixtureBindings[[string]$target.fixture_archive_name]}else{$null}
    Assert-Session ($target.fixture_archive_sha256 -is [string] -and $target.fixture_archive_sha256 -cmatch '^[A-F0-9]{64}$' -and $target.Contains('fixture_archive_name') -and $target.fixture_archive_name -is [string] -and $null-ne$fixtureBinding) 'current Library fixture archive binding differs'
    # This projection archive is purposefully not part of the reusable profile
    # document: the profile's four library-control hashes bind Base/MIR/A15/
    # API consumers, while the wrapper binds this selected source projection
    # separately before it can activate the full six-mod session.
    Assert-Session ($target.optional_archives -ccontains $target.fixture_archive_name) 'current Library fixture archive selection differs'
    Assert-Session ($target.Contains('fixture_source_revision') -and $target.fixture_source_revision -is [string] -and $target.fixture_source_revision -cmatch '^[0-9a-f]{40}$' -and $target.Contains('fixture_source_metadata') -and $target.fixture_source_metadata -is [string] -and $target.fixture_source_metadata -ceq$fixtureBinding.metadata -and $target.Contains('fixture_version') -and $target.fixture_version -is [string] -and $target.fixture_version -ceq$fixtureBinding.version) 'current Library fixture source binding differs'
  }
  foreach($entry in $archives.GetEnumerator()){
    Assert-Session ($allowedArchives -ccontains [string]$entry.Key -and $entry.Value -is [string] -and $entry.Value -cmatch '^[A-F0-9]{64}$') 'multiplayer fixture archive binding differs'
  }
  Assert-Session ($FixtureCase -ceq 'library-multiplayer' -or $target.target -ceq 'f200') 'only F200 admits non-functional fixture cases'
  return [pscustomobject]$target
}
function Assert-StandaloneIdentityFixtureSource {
  param([Parameter(Mandatory)][string[]]$Sources)
  $matches=@(foreach($candidate in $Sources){
    $source=(Resolve-Path -LiteralPath $candidate).Path
    $infoPath=Join-Path $source 'info.json'
    Assert-Session (Test-Path -LiteralPath $infoPath -PathType Leaf) 'standalone identity discovery fixture info is absent'
    $info=Get-Content -LiteralPath $infoPath -Raw|ConvertFrom-Json -AsHashtable
    if([string]$info.name -ceq 'mir-fixture-mir5-library-multiplayer'){[pscustomobject]@{source=$source;info=$info}}
  })
  Assert-Session ($matches.Count-eq1) 'standalone identity discovery requires one staged Library fixture source'
  $fixture=$matches[0]
  Assert-Session ([string]$fixture.info.version -ceq '0.1.1' -and [string]$fixture.info.factorio_version -ceq '2.1') 'standalone identity discovery fixture identity differs'
  $settingsPath=Join-Path $fixture.source 'settings-updates.lua'
  Assert-Session (Test-Path -LiteralPath $settingsPath -PathType Leaf) 'standalone identity discovery fixture setting definition is absent'
  $settings=Get-Content -LiteralPath $settingsPath -Raw
  $setting=[regex]::Match($settings,'(?s)name\s*=\s*"mir5-library-standalone-identity-discovery".*?default_value\s*=\s*true')
  Assert-Session $setting.Success 'standalone identity discovery fixture setting is not enabled'
  return $fixture
}
function New-StandaloneIdentityFixtureStage {
  param([Parameter(Mandatory)][string[]]$Sources,[Parameter(Mandatory)][string]$OutputRoot)
  $templates=@(foreach($candidate in $Sources){
    $source=(Resolve-Path -LiteralPath $candidate).Path
    $infoPath=Join-Path $source 'info.json'
    if(Test-Path -LiteralPath $infoPath -PathType Leaf){
      $info=Get-Content -LiteralPath $infoPath -Raw|ConvertFrom-Json -AsHashtable
      if([string]$info.name-ceq'mir-fixture-mir5-library-multiplayer'){[pscustomobject]@{source=$source;info=$info}}
    }
  })
  Assert-Session ($templates.Count-eq1) 'standalone identity discovery requires one canonical Library fixture template'
  $template=$templates[0]
  $f210Info=Join-Path $template.source 'info-f210.json'
  Assert-Session (Test-Path -LiteralPath $f210Info -PathType Leaf) 'standalone identity discovery requires the canonical F210 fixture metadata'
  $stage=Join-Path $OutputRoot 'standalone-identity-fixture-source'
  Assert-Session (-not(Test-Path -LiteralPath $stage)) 'standalone identity discovery fixture stage already exists'
  $null=New-Item -ItemType Directory -Path $stage
  $info=Get-Content -LiteralPath $f210Info -Raw|ConvertFrom-Json -AsHashtable
  Assert-Session ([string]$info.name-ceq'mir-fixture-mir5-library-multiplayer' -and [string]$info.version-ceq'0.1.0' -and [string]$info.factorio_version-ceq'2.1') 'standalone identity discovery F210 fixture template differs'
  $info.version='0.1.1'
  [IO.File]::WriteAllText((Join-Path $stage 'info.json'),($info|ConvertTo-Json -Depth 8)+[Environment]::NewLine,[Text.UTF8Encoding]::new($false))
  foreach($name in @('control.lua','README.md')){
    $source=Join-Path $template.source $name
    Assert-Session (Test-Path -LiteralPath $source -PathType Leaf) "standalone identity discovery fixture template lacks $name"
    [IO.File]::Copy($source,(Join-Path $stage $name),$false)
  }
  $settingsSource=Join-Path $template.source 'settings-updates.lua'
  $settings=[IO.File]::ReadAllText($settingsSource)
  $matches=[regex]::Matches($settings,'default_value\s*=\s*false')
  Assert-Session ($matches.Count-eq1) 'standalone identity discovery setting template differs'
  $settings=[regex]::Replace($settings,'default_value\s*=\s*false','default_value = true',1)
  [IO.File]::WriteAllText((Join-Path $stage 'settings-updates.lua'),$settings,[Text.UTF8Encoding]::new($false))
  $archiveDirectory=Join-Path $OutputRoot 'standalone-identity-fixture-archive'
  $null=New-Item -ItemType Directory -Path $archiveDirectory
  $archive=Join-Path $archiveDirectory 'mir-fixture-mir5-library-multiplayer_0.1.1.zip'
  $stream=[IO.File]::Open($archive,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
  try{
    $zip=[IO.Compression.ZipArchive]::new($stream,[IO.Compression.ZipArchiveMode]::Create,$false)
    try{
      foreach($file in @(Get-ChildItem -LiteralPath $stage -Recurse -File|Sort-Object FullName)){
        $entry=$zip.CreateEntry('mir-fixture-mir5-library-multiplayer_0.1.1/'+[IO.Path]::GetRelativePath($stage,$file.FullName).Replace('\','/'),[IO.Compression.CompressionLevel]::Optimal)
        $entryStream=$entry.Open();$input=[IO.File]::OpenRead($file.FullName)
        try{$input.CopyTo($entryStream)}finally{$input.Dispose();$entryStream.Dispose()}
      }
    }finally{$zip.Dispose()}
  }finally{$stream.Dispose()}
  $fixture=Assert-StandaloneIdentityFixtureSource -Sources @($stage)
  Assert-MIRLibraryFixtureArchive -Archive $archive -SourceDirectory $fixture.source
  return [pscustomobject]@{source=$fixture.source;archive=$archive;sha256=(Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash.ToUpperInvariant()}
}
function New-LibraryPositiveFixtureSourceProjection {
  param([Parameter(Mandatory)][string]$RepoRoot,[Parameter(Mandatory)][string]$OutputRoot,[Parameter(Mandatory)][ValidateSet('f200','f210')][string]$Target)
  $canonical=Join-Path $RepoRoot 'tests/fixtures/library-multiplayer'
  $positive=Join-Path $RepoRoot 'tests/fixtures/library-positive-state'
  $bindings=[ordered]@{
    'control.lua'=(Join-Path $canonical 'control.lua')
    'settings-updates.lua'=(Join-Path $canonical 'settings-updates.lua')
    'data.lua'=(Join-Path $positive 'data.lua')
    'positive-state.lua'=(Join-Path $positive 'positive-state.lua')
    'info.json'=(Join-Path $positive ('info-'+$Target+'.json'))
  }
  $info=Get-Content -LiteralPath $bindings['info.json'] -Raw|ConvertFrom-Json -AsHashtable
  $line=if($Target-ceq'f200'){'2.0'}else{'2.1'}
  $base=if($Target-ceq'f200'){'2.0.77'}else{'2.1.23'}
  $mir=if($Target-ceq'f200'){'5.0.20000'}else{'5.0.21000'}
  Assert-Session ($info.name-ceq'mir-fixture-mir5-library-multiplayer' -and $info.version-ceq'0.4.0' -and $info.factorio_version-ceq$line -and ((@($info.dependencies)-join'|')-ceq('base >= '+$base+'|more-infinite-research = '+$mir))) 'positive-state metadata differs'
  foreach($path in $bindings.Values){Assert-Session (Test-Path -LiteralPath $path -PathType Leaf) 'positive-state source member is absent'}
  $stage=Join-Path $OutputRoot 'positive-state-library-fixture-source'
  Assert-Session (-not(Test-Path -LiteralPath $stage)) 'positive-state source stage already exists'
  $null=New-Item -ItemType Directory -Path $stage
  $members=@(foreach($entry in $bindings.GetEnumerator()){
    $destination=Join-Path $stage $entry.Key
    [IO.File]::Copy($entry.Value,$destination,$false)
    $expected=(Get-FileHash -LiteralPath $entry.Value -Algorithm SHA256).Hash
    Assert-Session ((Get-FileHash -LiteralPath $destination -Algorithm SHA256).Hash-ceq$expected) 'positive-state source projection differs'
    [ordered]@{path=$entry.Key;source=[IO.Path]::GetRelativePath($RepoRoot,$entry.Value).Replace('\','/');sha256=$expected}
  })
  Assert-Session (@(Get-ChildItem -LiteralPath $stage -File).Count-eq5) 'positive-state source member count differs'
  return [pscustomobject]@{source=$stage;canonical_source=$canonical;members=$members;source_metadata=('info-'+$Target+'.json');excluded_canonical_members=@('README.md','info.json','info-f210.json','info-f210-space-age.json','info-f210-private-credits.json')}
}
function Get-StandaloneF210NativeFixtureGitMembers {
  param(
    [Parameter(Mandatory)][string]$RepoRoot,
    [Parameter(Mandatory)][ValidatePattern('^[0-9a-f]{40}$')][string]$SourceRevision,
    [Parameter(Mandatory)][ValidateSet('library-multiplayer','active-mods-observer')][string]$FixtureDirectory
  )
  $prefix='tests/fixtures/'+$FixtureDirectory+'/'
  $paths=@(& git -C $RepoRoot ls-tree -r --name-only $SourceRevision -- ('tests/fixtures/'+$FixtureDirectory))
  Assert-Session ($LASTEXITCODE-eq0) "standalone F210 fixture source tree is unavailable: $FixtureDirectory"
  $names=@($paths|ForEach-Object {
    Assert-Session ($_.StartsWith($prefix,[StringComparison]::Ordinal)) "standalone F210 fixture source path differs: $FixtureDirectory"
    $_.Substring($prefix.Length)
  })
  return $names
}
function Get-StandaloneF210NativeFixtureRawGitMemberBytes {
  param(
    [Parameter(Mandatory)][string]$RepoRoot,
    [Parameter(Mandatory)][ValidatePattern('^[0-9a-f]{40}$')][string]$SourceRevision,
    [Parameter(Mandatory)][ValidateSet('library-multiplayer','active-mods-observer')][string]$FixtureDirectory,
    [Parameter(Mandatory)][string]$Member
  )
  $allowed=if($FixtureDirectory-ceq'library-multiplayer'){@('README.md','control.lua','info-f210-current-517-responsive-v015.json','info-f210-current-517-responsive-v014.json','info-f210-current-517-responsive.json','info-f210-current-517.json','info-f210-private-credits.json','info-f210-space-age.json','info-f210.json','info.json','settings-updates.lua')}else{@('data-final-fixes.lua','info-f200.json','info.json')}
  Assert-Session ($allowed-ccontains$Member) "standalone F210 fixture member is not admitted: $FixtureDirectory/$Member"
  $path='tests/fixtures/'+$FixtureDirectory+'/'+$Member
  $start=[Diagnostics.ProcessStartInfo]::new()
  $start.FileName='git';$start.UseShellExecute=$false;$start.RedirectStandardOutput=$true;$start.RedirectStandardError=$true
  foreach($argument in @('-C',$RepoRoot,'show',($SourceRevision+':'+$path))){$null=$start.ArgumentList.Add($argument)}
  $process=[Diagnostics.Process]::new();$process.StartInfo=$start
  Assert-Session ($process.Start()) "standalone F210 fixture raw Git read did not start: $FixtureDirectory/$Member"
  $bytes=[IO.MemoryStream]::new()
  try{
    $process.StandardOutput.BaseStream.CopyTo($bytes)
    $null=$process.StandardError.ReadToEnd()
    $process.WaitForExit()
    Assert-Session ($process.ExitCode-eq0) "standalone F210 fixture raw Git member is unavailable: $FixtureDirectory/$Member"
  } finally {$process.Dispose()}
  return ,$bytes.ToArray()
}
function New-StandaloneF210LibraryFixtureSourceProjection {
  param(
    [Parameter(Mandatory)][string]$RepoRoot,
    [Parameter(Mandatory)][string]$OutputRoot,
    [Parameter(Mandatory)][ValidatePattern('^[0-9a-f]{40}$')][string]$SourceRevision,
    [switch]$SpaceAgeLibrary,
    [switch]$PrivateCreditChecks,
    [ValidateSet('5.0.21000','5.0.21004','5.0.21017')][string]$MIRVersion='5.0.21000',
    [ValidateSet('info-f210-current-517.json','info-f210-current-517-responsive.json','info-f210-current-517-responsive-v014.json','info-f210-current-517-responsive-v015.json')][string]$CurrentLinuxMetadata='info-f210-current-517.json'
  )
  Assert-Session ($MIRVersion-cne'5.0.21004' -or (-not$SpaceAgeLibrary-and-not$PrivateCreditChecks)) 'current504 projection admits only the four-mod Base fixture'
  Assert-Session ($MIRVersion-ceq'5.0.21017' -or $CurrentLinuxMetadata-ceq'info-f210-current-517.json') 'current Linux fixture metadata admits only MIR 5.0.21017'
  # The checked-in fixture retains F200 metadata and its developer README.
  # Every F210 route stages precisely three runtime members. The selected
  # metadata is the only Base/Space Age distinction; it is copied unchanged.
  $canonical=(Resolve-Path -LiteralPath (Join-Path $RepoRoot 'tests/fixtures/library-multiplayer')).Path
  $canonicalNames=@(Get-StandaloneF210NativeFixtureGitMembers -RepoRoot $RepoRoot -SourceRevision $SourceRevision -FixtureDirectory 'library-multiplayer')
  $baseCanonical=@('README.md','control.lua','info-f210.json','info.json','settings-updates.lua')
  $spaceAgeMetadata='info-f210-space-age.json'
  $privateCreditMetadata='info-f210-private-credits.json'
  $currentLinuxMetadataOptions=@('info-f210-current-517.json','info-f210-current-517-responsive.json','info-f210-current-517-responsive-v014.json','info-f210-current-517-responsive-v015.json')
  $knownOptionalMetadata=@($spaceAgeMetadata,$privateCreditMetadata)+$currentLinuxMetadataOptions
  $expectedCanonical=$baseCanonical+@($canonicalNames|Where-Object {$knownOptionalMetadata-ccontains$_})
  Assert-Session ($canonicalNames.Count-eq$expectedCanonical.Count-and ((@($canonicalNames|Sort-Object)-join '|')-ceq(@($expectedCanonical|Sort-Object)-join '|'))) 'standalone F210 canonical Library fixture members differ'
  $f200Info=[Text.Encoding]::UTF8.GetString((Get-StandaloneF210NativeFixtureRawGitMemberBytes -RepoRoot $RepoRoot -SourceRevision $SourceRevision -FixtureDirectory 'library-multiplayer' -Member 'info.json'))|ConvertFrom-Json -AsHashtable
  $f210BaseInfo=[Text.Encoding]::UTF8.GetString((Get-StandaloneF210NativeFixtureRawGitMemberBytes -RepoRoot $RepoRoot -SourceRevision $SourceRevision -FixtureDirectory 'library-multiplayer' -Member 'info-f210.json'))|ConvertFrom-Json -AsHashtable
  Assert-Session ([string]$f200Info.name-ceq'mir-fixture-mir5-library-multiplayer' -and [string]$f200Info.version-ceq'0.1.0' -and [string]$f200Info.factorio_version-ceq'2.0') 'standalone F210 canonical F200 fixture metadata differs'
  Assert-Session ([string]$f210BaseInfo.name-ceq[string]$f200Info.name -and [string]$f210BaseInfo.version-ceq[string]$f200Info.version -and [string]$f210BaseInfo.factorio_version-ceq'2.1' -and ((@($f210BaseInfo.dependencies)-join '|')-ceq'base >= 2.1.23|more-infinite-research = 5.0.21000')) 'standalone F210 canonical Base fixture metadata differs'
  $metadata=if($MIRVersion-ceq'5.0.21017'){$CurrentLinuxMetadata}elseif($PrivateCreditChecks){$privateCreditMetadata}elseif($SpaceAgeLibrary){$spaceAgeMetadata}else{'info-f210.json'}
  if($MIRVersion-ceq'5.0.21017'){
    Assert-Session (-not$SpaceAgeLibrary-and-not$PrivateCreditChecks) 'current Linux Library projection admits only Base API consumers'
    Assert-Session ($currentLinuxMetadataOptions-ccontains$CurrentLinuxMetadata-and$canonicalNames-ccontains$CurrentLinuxMetadata) 'current Linux Library fixture metadata is absent'
    $currentInfo=[Text.Encoding]::UTF8.GetString((Get-StandaloneF210NativeFixtureRawGitMemberBytes -RepoRoot $RepoRoot -SourceRevision $SourceRevision -FixtureDirectory 'library-multiplayer' -Member $CurrentLinuxMetadata))|ConvertFrom-Json -AsHashtable
    $expectedCurrentVersions=[ordered]@{'info-f210-current-517.json'='0.1.2';'info-f210-current-517-responsive.json'='0.1.3';'info-f210-current-517-responsive-v014.json'='0.1.4';'info-f210-current-517-responsive-v015.json'='0.1.5'}
    $expectedCurrentVersion=$expectedCurrentVersions[$CurrentLinuxMetadata]
    Assert-Session ([string]$currentInfo.name-ceq[string]$f200Info.name -and [string]$currentInfo.version-ceq$expectedCurrentVersion -and [string]$currentInfo.factorio_version-ceq'2.1' -and ((@($currentInfo.dependencies)-join'|')-ceq'base >= 2.1.24|more-infinite-research = 5.0.21017')) 'current Linux Library fixture metadata differs'
  }
  if($SpaceAgeLibrary){
    Assert-Session ($canonicalNames-ccontains$spaceAgeMetadata) 'standalone F210 Space Age fixture metadata is absent'
    $f210SpaceAgeInfo=[Text.Encoding]::UTF8.GetString((Get-StandaloneF210NativeFixtureRawGitMemberBytes -RepoRoot $RepoRoot -SourceRevision $SourceRevision -FixtureDirectory 'library-multiplayer' -Member $spaceAgeMetadata))|ConvertFrom-Json -AsHashtable
    Assert-Session ([string]$f210SpaceAgeInfo.name-ceq[string]$f200Info.name -and [string]$f210SpaceAgeInfo.version-ceq'0.2.0' -and [string]$f210SpaceAgeInfo.factorio_version-ceq'2.1' -and ((@($f210SpaceAgeInfo.dependencies)-join '|')-ceq'base >= 2.1.23|space-age >= 2.1.23|more-infinite-research = 5.0.21000')) 'standalone F210 Space Age fixture metadata differs'
  }
  if($PrivateCreditChecks){
    Assert-Session ($canonicalNames-ccontains$privateCreditMetadata) 'standalone F210 private-credit fixture metadata is absent'
    $f210PrivateCreditInfo=[Text.Encoding]::UTF8.GetString((Get-StandaloneF210NativeFixtureRawGitMemberBytes -RepoRoot $RepoRoot -SourceRevision $SourceRevision -FixtureDirectory 'library-multiplayer' -Member $privateCreditMetadata))|ConvertFrom-Json -AsHashtable
    Assert-Session ([string]$f210PrivateCreditInfo.name-ceq[string]$f200Info.name -and [string]$f210PrivateCreditInfo.version-ceq'0.3.0' -and [string]$f210PrivateCreditInfo.factorio_version-ceq'2.1' -and ((@($f210PrivateCreditInfo.dependencies)-join '|')-ceq'base >= 2.1.23|? space-age >= 2.1.23|more-infinite-research = 5.0.21000')) 'standalone F210 private-credit fixture metadata differs'
  }
  $stage=Join-Path $OutputRoot 'standalone-f210-library-fixture-source'
  Assert-Session (-not(Test-Path -LiteralPath $stage)) 'standalone F210 fixture source stage already exists'
  $null=New-Item -ItemType Directory -Path $stage
  $bindings=[ordered]@{
    'control.lua'='control.lua'
    'settings-updates.lua'='settings-updates.lua'
    'info.json'=$metadata
  }
  $metadataBytes=Get-StandaloneF210NativeFixtureRawGitMemberBytes -RepoRoot $RepoRoot -SourceRevision $SourceRevision -FixtureDirectory 'library-multiplayer' -Member $metadata
  if($MIRVersion-ceq'5.0.21004'){
    # Keep the selected fixture's independent Lua protocol unchanged. Only its
    # exact player dependency changes; prior metadata remains byte-identical.
    $metadataText=[Text.Encoding]::UTF8.GetString($metadataBytes)
    Assert-Session ([regex]::Matches($metadataText,[regex]::Escape('more-infinite-research = 5.0.21000')).Count-eq1) 'current504 dependency projection differs'
    $metadataBytes=[Text.UTF8Encoding]::new($false).GetBytes($metadataText.Replace('more-infinite-research = 5.0.21000','more-infinite-research = 5.0.21004'))
  }
  foreach($entry in $bindings.GetEnumerator()){
    $bytes=if($entry.Key-ceq'info.json'){$metadataBytes}else{Get-StandaloneF210NativeFixtureRawGitMemberBytes -RepoRoot $RepoRoot -SourceRevision $SourceRevision -FixtureDirectory 'library-multiplayer' -Member $entry.Value}
    [IO.File]::WriteAllBytes((Join-Path $stage $entry.Key),$bytes)
  }
  $stageNames=@(Get-ChildItem -LiteralPath $stage -Recurse -File|ForEach-Object {[IO.Path]::GetRelativePath($stage,$_.FullName).Replace('\','/')})
  $runtimeNames=@($bindings.Keys|Sort-Object)
  Assert-Session ($stageNames.Count-eq$runtimeNames.Count-and ((@($stageNames|Sort-Object)-join '|')-ceq($runtimeNames-join '|'))) 'standalone F210 fixture projection members differ'
  foreach($entry in $bindings.GetEnumerator()){
    $bytes=if($entry.Key-ceq'info.json'){$metadataBytes}else{Get-StandaloneF210NativeFixtureRawGitMemberBytes -RepoRoot $RepoRoot -SourceRevision $SourceRevision -FixtureDirectory 'library-multiplayer' -Member $entry.Value}
    $expected=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($bytes))
    Assert-Session ((Get-FileHash -LiteralPath (Join-Path $stage $entry.Key) -Algorithm SHA256).Hash.ToUpperInvariant()-ceq$expected) "standalone F210 fixture projection bytes differ: $($entry.Key)"
  }
  $selectedCanonicalMembers=@($bindings.Values|Sort-Object -Unique)
  $excluded=@($canonicalNames|Where-Object {$selectedCanonicalMembers-cnotcontains$_}|Sort-Object)
  return [pscustomobject]@{source=$stage;source_revision=$SourceRevision;canonical_source=$canonical;members=@($bindings.Keys|Sort-Object|ForEach-Object {$sourceName=if($_-ceq'info.json'){$metadata}else{$_};[ordered]@{path=$_;source=$sourceName;sha256=(Get-FileHash -LiteralPath (Join-Path $stage $_) -Algorithm SHA256).Hash.ToUpperInvariant()}});source_metadata=$metadata;excluded_canonical_members=$excluded}
}
function New-StandaloneIdentityObserverSourceProjection {
  param(
    [Parameter(Mandatory)][string]$RepoRoot,
    [Parameter(Mandatory)][string]$ArchiveLibrary,
    [Parameter(Mandatory)][string]$OutputRoot,
    [Parameter(Mandatory)][ValidatePattern('^[0-9a-f]{40}$')][string]$SourceRevision,
    [Parameter(Mandatory)][ValidatePattern('^[A-Fa-f0-9]{64}$')][string]$ExpectedArchiveSha256
  )
  # info-f200.json is alternate-engine packaging metadata.  The immutable F210
  # A15 container intentionally consists only of its two 2.1 runtime members.
  $canonical=(Resolve-Path -LiteralPath (Join-Path $RepoRoot 'tests/fixtures/active-mods-observer')).Path
  $canonicalNames=@(Get-StandaloneF210NativeFixtureGitMembers -RepoRoot $RepoRoot -SourceRevision $SourceRevision -FixtureDirectory 'active-mods-observer')
  $expectedCanonical=@('data-final-fixes.lua','info-f200.json','info.json')
  Assert-Session ($canonicalNames.Count-eq$expectedCanonical.Count-and ((@($canonicalNames|Sort-Object)-join '|')-ceq(@($expectedCanonical|Sort-Object)-join '|'))) 'standalone identity discovery canonical observer source members differ'
  $info=[Text.Encoding]::UTF8.GetString((Get-StandaloneF210NativeFixtureRawGitMemberBytes -RepoRoot $RepoRoot -SourceRevision $SourceRevision -FixtureDirectory 'active-mods-observer' -Member 'info.json'))|ConvertFrom-Json -AsHashtable
  $f200Info=[Text.Encoding]::UTF8.GetString((Get-StandaloneF210NativeFixtureRawGitMemberBytes -RepoRoot $RepoRoot -SourceRevision $SourceRevision -FixtureDirectory 'active-mods-observer' -Member 'info-f200.json'))|ConvertFrom-Json -AsHashtable
  Assert-Session ([string]$info.name-ceq'mir-fixture-mir5-active-mods-observer' -and [string]$info.version-ceq'0.1.0' -and [string]$info.factorio_version-ceq'2.1') 'standalone identity discovery canonical F210 observer metadata differs'
  Assert-Session ([string]$f200Info.name-ceq[string]$info.name -and [string]$f200Info.version-ceq[string]$info.version -and [string]$f200Info.factorio_version-ceq'2.0') 'standalone identity discovery alternate F200 observer metadata differs'
  $archive=Join-Path (Resolve-Path -LiteralPath $ArchiveLibrary).Path 'mir-fixture-mir5-active-mods-observer_0.1.0.zip'
  Assert-Session ((Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash.ToUpperInvariant()-ceq$ExpectedArchiveSha256.ToUpperInvariant()) 'standalone identity discovery A15 observer archive differs'
  $runtimeNames=@('data-final-fixes.lua','info.json');$prefix=$info.name+'_'+$info.version+'/'
  $zip=[IO.Compression.ZipFile]::OpenRead($archive)
  try {
    $entryNames=@($zip.Entries|ForEach-Object {$_.FullName})
    $expectedEntries=@($runtimeNames|ForEach-Object {$prefix+$_})
    Assert-Session ($entryNames.Count-eq$expectedEntries.Count-and ((@($entryNames|Sort-Object)-join '|')-ceq(@($expectedEntries|Sort-Object)-join '|'))) 'standalone identity discovery A15 observer archive members differ'
    foreach($name in $runtimeNames){
      $expectedBytes=Get-StandaloneF210NativeFixtureRawGitMemberBytes -RepoRoot $RepoRoot -SourceRevision $SourceRevision -FixtureDirectory 'active-mods-observer' -Member $name
      $entry=$zip.GetEntry($prefix+$name)
      Assert-Session ($null-ne$entry-and $entry.Length-eq$expectedBytes.Length) "standalone identity discovery A15 observer member differs: $name"
      $stream=$entry.Open();try{$entryHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($stream))}finally{$stream.Dispose()}
      $expectedHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($expectedBytes))
      Assert-Session ($entryHash-ceq$expectedHash) "standalone identity discovery A15 observer bytes differ: $name"
    }
  } finally {$zip.Dispose()}
  $stage=Join-Path $OutputRoot 'standalone-identity-observer-source'
  Assert-Session (-not(Test-Path -LiteralPath $stage)) 'standalone identity discovery observer source stage already exists'
  $null=New-Item -ItemType Directory -Path $stage
  foreach($name in $runtimeNames){[IO.File]::WriteAllBytes((Join-Path $stage $name),(Get-StandaloneF210NativeFixtureRawGitMemberBytes -RepoRoot $RepoRoot -SourceRevision $SourceRevision -FixtureDirectory 'active-mods-observer' -Member $name))}
  $stageNames=@(Get-ChildItem -LiteralPath $stage -Recurse -File|ForEach-Object {[IO.Path]::GetRelativePath($stage,$_.FullName).Replace('\','/')})
  Assert-Session ($stageNames.Count-eq$runtimeNames.Count-and ((@($stageNames|Sort-Object)-join '|')-ceq(@($runtimeNames|Sort-Object)-join '|'))) 'standalone identity discovery observer projection members differ'
  foreach($name in $runtimeNames){$expected=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData((Get-StandaloneF210NativeFixtureRawGitMemberBytes -RepoRoot $RepoRoot -SourceRevision $SourceRevision -FixtureDirectory 'active-mods-observer' -Member $name)));Assert-Session ((Get-FileHash -LiteralPath (Join-Path $stage $name) -Algorithm SHA256).Hash.ToUpperInvariant()-ceq$expected) "standalone identity discovery observer projection bytes differ: $name"}
  Assert-MIRLibraryFixtureArchive -Archive $archive -SourceDirectory $stage
  return [pscustomobject]@{source=$stage;source_revision=$SourceRevision;canonical_source=$canonical;archive=$archive;sha256=$ExpectedArchiveSha256.ToUpperInvariant();members=@($runtimeNames|ForEach-Object {[ordered]@{path=$_;sha256=(Get-FileHash -LiteralPath (Join-Path $stage $_) -Algorithm SHA256).Hash.ToUpperInvariant()}});alternate_metadata='info-f200.json'}
}
function Resolve-StandaloneF210ApiConsumerSourceRevision {
  param([Parameter(Mandatory)][string]$RepoRoot)
  $revision=@(& git -C $RepoRoot rev-parse --verify 'HEAD^{commit}')
  Assert-Session ($LASTEXITCODE-eq0-and$revision.Count-eq1-and$revision[0]-cmatch'^[0-9a-f]{40}$') 'standalone API consumer source revision differs'
  return [string]$revision[0]
}
function Get-StandaloneF210ApiConsumerRawGitMemberBytes {
  param(
    [Parameter(Mandatory)][string]$RepoRoot,
    [Parameter(Mandatory)][ValidatePattern('^[0-9a-f]{40}$')][string]$SourceRevision,
    [Parameter(Mandatory)][ValidateSet('mir-fixture-mir5-api-alpha','mir-fixture-mir5-api-beta')][string]$FixtureName,
    [Parameter(Mandatory)][string]$Member
  )
  $shortName=if($FixtureName-ceq'mir-fixture-mir5-api-alpha'){'api-alpha'}else{'api-beta'}
  $runtimeNames=if($shortName-ceq'api-alpha'){@('control.lua','data.lua','graphics/icon.png','info.json')}else{@('control.lua','data-final-fixes.lua','graphics/icon.png','info.json')}
  Assert-Session (@($runtimeNames)+@('info-f200.json')-ccontains$Member) "standalone API consumer member is not admitted: $FixtureName/$Member"
  $start=[Diagnostics.ProcessStartInfo]::new()
  $start.FileName='git';$start.UseShellExecute=$false;$start.RedirectStandardOutput=$true;$start.RedirectStandardError=$true
  foreach($argument in @('-C',$RepoRoot,'show',($SourceRevision+':tests/fixtures/'+$shortName+'/'+$Member))){$null=$start.ArgumentList.Add($argument)}
  $process=[Diagnostics.Process]::new();$process.StartInfo=$start
  Assert-Session ($process.Start()) "standalone API consumer raw Git read did not start: $FixtureName/$Member"
  $bytes=[IO.MemoryStream]::new()
  try{
    $process.StandardOutput.BaseStream.CopyTo($bytes)
    $null=$process.StandardError.ReadToEnd()
    $process.WaitForExit()
    Assert-Session ($process.ExitCode-eq0) "standalone API consumer raw Git member differs: $FixtureName/$Member"
  } finally {$process.Dispose()}
  return ,$bytes.ToArray()
}
function New-StandaloneF210ApiConsumerSourceProjection {
  param(
    [Parameter(Mandatory)][string]$RepoRoot,
    [Parameter(Mandatory)][string]$ArchiveLibrary,
    [Parameter(Mandatory)][string]$OutputRoot,
    [Parameter(Mandatory)][ValidateSet('mir-fixture-mir5-api-alpha','mir-fixture-mir5-api-beta')][string]$FixtureName,
    [Parameter(Mandatory)][ValidatePattern('^[A-Fa-f0-9]{64}$')][string]$ExpectedArchiveSha256,
    [Parameter(Mandatory)][ValidatePattern('^[0-9a-f]{40}$')][string]$SourceRevision
  )
  $shortName=if($FixtureName-ceq'mir-fixture-mir5-api-alpha'){'api-alpha'}else{'api-beta'}
  $runtimeNames=if($shortName-ceq'api-alpha'){@('control.lua','data.lua','graphics/icon.png','info.json')}else{@('control.lua','data-final-fixes.lua','graphics/icon.png','info.json')}
  $expectedCanonical=@($runtimeNames)+@('info-f200.json')
  $sourcePrefix='tests/fixtures/'+$shortName+'/'
  $canonicalPaths=@(& git -C $RepoRoot ls-tree -r --name-only $SourceRevision -- ('tests/fixtures/'+$shortName))
  Assert-Session ($LASTEXITCODE-eq0-and$canonicalPaths.Count-eq$expectedCanonical.Count) "standalone API canonical source members differ: $FixtureName"
  $canonicalNames=@($canonicalPaths|ForEach-Object {Assert-Session ($_.StartsWith($sourcePrefix,[StringComparison]::Ordinal)) "standalone API canonical source path differs: $FixtureName"; $_.Substring($sourcePrefix.Length)})
  Assert-Session ($canonicalNames.Count-eq$expectedCanonical.Count-and ((@($canonicalNames|Sort-Object)-join'|')-ceq(@($expectedCanonical|Sort-Object)-join'|'))) "standalone API canonical source members differ: $FixtureName"
  $info=[Text.Encoding]::UTF8.GetString((Get-StandaloneF210ApiConsumerRawGitMemberBytes -RepoRoot $RepoRoot -SourceRevision $SourceRevision -FixtureName $FixtureName -Member 'info.json'))|ConvertFrom-Json -AsHashtable
  $f200Info=[Text.Encoding]::UTF8.GetString((Get-StandaloneF210ApiConsumerRawGitMemberBytes -RepoRoot $RepoRoot -SourceRevision $SourceRevision -FixtureName $FixtureName -Member 'info-f200.json'))|ConvertFrom-Json -AsHashtable
  Assert-Session ([string]$info.name-ceq$FixtureName-and[string]$info.version-ceq'0.1.0'-and[string]$info.factorio_version-ceq'2.1') "standalone API canonical F210 metadata differs: $FixtureName"
  Assert-Session ([string]$f200Info.name-ceq$FixtureName-and[string]$f200Info.version-ceq'0.1.0'-and[string]$f200Info.factorio_version-ceq'2.0') "standalone API alternate F200 metadata differs: $FixtureName"
  $archive=Join-Path (Resolve-Path -LiteralPath $ArchiveLibrary).Path ($FixtureName+'_0.1.0.zip')
  Assert-Session ((Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash.ToUpperInvariant()-ceq$ExpectedArchiveSha256.ToUpperInvariant()) "standalone API archive differs: $FixtureName"
  $stage=Join-Path $OutputRoot ('standalone-f210-'+$shortName+'-fixture-source')
  Assert-Session (-not(Test-Path -LiteralPath $stage)) "standalone API fixture stage already exists: $FixtureName"
  $null=New-Item -ItemType Directory -Path $stage
  foreach($name in $runtimeNames){
    $destination=Join-Path $stage $name
    [IO.Directory]::CreateDirectory((Split-Path -Parent $destination))|Out-Null
    [IO.File]::WriteAllBytes($destination,(Get-StandaloneF210ApiConsumerRawGitMemberBytes -RepoRoot $RepoRoot -SourceRevision $SourceRevision -FixtureName $FixtureName -Member $name))
  }
  $stageNames=@(Get-ChildItem -LiteralPath $stage -Recurse -File|ForEach-Object {[IO.Path]::GetRelativePath($stage,$_.FullName).Replace('\','/')})
  Assert-Session ($stageNames.Count-eq$runtimeNames.Count-and ((@($stageNames|Sort-Object)-join'|')-ceq(@($runtimeNames|Sort-Object)-join'|'))) "standalone API fixture projection members differ: $FixtureName"
  foreach($name in $runtimeNames){$expected=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData((Get-StandaloneF210ApiConsumerRawGitMemberBytes -RepoRoot $RepoRoot -SourceRevision $SourceRevision -FixtureName $FixtureName -Member $name)));Assert-Session ((Get-FileHash -LiteralPath (Join-Path $stage $name) -Algorithm SHA256).Hash.ToUpperInvariant()-ceq$expected) "standalone API fixture projection bytes differ: $FixtureName/$name"}
  Assert-MIRLibraryFixtureArchive -Archive $archive -SourceDirectory $stage
  return [pscustomobject]@{name=$FixtureName;source=$stage;source_revision=$SourceRevision;canonical_source=('tests/fixtures/'+$shortName);archive=$archive;sha256=$ExpectedArchiveSha256.ToUpperInvariant();members=@($runtimeNames|Sort-Object|ForEach-Object {[ordered]@{path=$_;sha256=(Get-FileHash -LiteralPath (Join-Path $stage $_) -Algorithm SHA256).Hash.ToUpperInvariant()}});alternate_metadata='info-f200.json'}
}
function Get-StandaloneIdentityFixtureSources {
  param(
    [Parameter(Mandatory)][string[]]$Sources,
    [Parameter(Mandatory)][string]$LibraryFixtureSource,
    [Parameter(Mandatory)][string]$StagedLibraryFixtureSource,
    [Parameter(Mandatory)][string]$StagedObserverSource,
    [Parameter(Mandatory)][string]$RepoRoot,
    [AllowNull()][hashtable]$StagedApiConsumerSources=$null
  )
  $stagedApiConsumers=if($null-eq$StagedApiConsumerSources){@{}}else{$StagedApiConsumerSources}
  $canonicalObserver=(Resolve-Path -LiteralPath (Join-Path $RepoRoot 'tests/fixtures/active-mods-observer')).Path
  $canonicalInfo=Get-Content -LiteralPath (Join-Path $canonicalObserver 'info.json') -Raw|ConvertFrom-Json -AsHashtable
  Assert-Session ([string]$canonicalInfo.name-ceq'mir-fixture-mir5-active-mods-observer' -and [string]$canonicalInfo.version-ceq'0.1.0' -and [string]$canonicalInfo.factorio_version-ceq'2.1') 'standalone identity discovery canonical observer source differs'
  $library=(Resolve-Path -LiteralPath $LibraryFixtureSource).Path
  $staged=(Resolve-Path -LiteralPath $StagedLibraryFixtureSource).Path
  $result=[Collections.Generic.List[string]]::new();$libraryCount=0;$observerCount=0;$apiCounts=@{}
  foreach($name in @('mir-fixture-mir5-api-alpha','mir-fixture-mir5-api-beta')){$apiCounts[$name]=0}
  foreach($candidate in $Sources){
    $source=(Resolve-Path -LiteralPath $candidate).Path
    $info=Get-Content -LiteralPath (Join-Path $source 'info.json') -Raw|ConvertFrom-Json -AsHashtable
    if([string]$info.name-ceq'mir-fixture-mir5-library-multiplayer'){
      Assert-Session ($source-ieq$library) 'standalone identity discovery Library source differs from its canonical template'
      $libraryCount++;$result.Add($staged)
    }elseif([string]$info.name-ceq'mir-fixture-mir5-active-mods-observer'){
      Assert-Session ($source-ieq$canonicalObserver) 'standalone identity discovery observer source differs from its canonical source'
      $observerCount++;$result.Add((Resolve-Path -LiteralPath $StagedObserverSource).Path)
    }elseif($apiCounts.ContainsKey([string]$info.name)){
      $name=[string]$info.name
      Assert-Session ($stagedApiConsumers.ContainsKey($name)) "standalone API consumer source is not admitted: $name"
      $stagedApiSource=$stagedApiConsumers[$name]
      Assert-Session ($stagedApiSource -is [string] -and -not[string]::IsNullOrWhiteSpace($stagedApiSource)) "standalone API consumer projection path differs: $name"
      $canonicalApi=(Resolve-Path -LiteralPath (Join-Path $RepoRoot ('tests/fixtures/'+$(if($name-ceq'mir-fixture-mir5-api-alpha'){'api-alpha'}else{'api-beta'})))).Path
      Assert-Session ($source-ieq$canonicalApi) "standalone API consumer source differs from its canonical template: $name"
      $apiCounts[$name]++
      $result.Add((Resolve-Path -LiteralPath $stagedApiSource).Path)
    }else{$result.Add($source)}
  }
  Assert-Session ($libraryCount-eq1) 'standalone identity discovery requires one canonical Library fixture source'
  Assert-Session ($observerCount -le 1) 'standalone identity discovery observer source is duplicated'
  $stagedObserver=(Resolve-Path -LiteralPath $StagedObserverSource).Path
  if($observerCount-eq0){$result.Add($stagedObserver)}
  $actualObserver=@($result|Where-Object {$_-ieq$stagedObserver})
  Assert-Session ($actualObserver.Count-eq1) 'standalone identity discovery requires one verified canonical observer source'
  foreach($name in @($stagedApiConsumers.Keys)){
    Assert-Session ($apiCounts.ContainsKey([string]$name)-and$apiCounts[[string]$name]-eq1) "standalone API consumer source count differs: $name"
  }
  return @($result.ToArray())
}
function Install-StandaloneIdentityFixtureArchive {
  param([Parameter(Mandatory)][string]$Library,[Parameter(Mandatory)]$Fixture)
  Assert-MIRLibraryIdle -WaitMilliseconds 3000
  $lockPath=Join-Path $Library '.mir-library-standalone-identity.lock'
  $lock=[IO.File]::Open($lockPath,[IO.FileMode]::CreateNew,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)
  try{
    $destination=Join-Path $Library 'mir-fixture-mir5-library-multiplayer_0.1.1.zip'
    Assert-Session (-not(Test-Path -LiteralPath $destination)) 'standalone identity discovery archive already exists in the direct library'
    [IO.File]::Copy([string]$Fixture.archive,$destination,$false)
    Assert-Session ((Get-FileHash -LiteralPath $destination -Algorithm SHA256).Hash.ToUpperInvariant() -ceq [string]$Fixture.sha256) 'standalone identity discovery archive copy differs'
    return [pscustomobject]@{path=$destination;sha256=[string]$Fixture.sha256;lock=$lock;removed=$false}
  }catch{$lock.Dispose();if(Test-Path -LiteralPath $lockPath){[IO.File]::Delete($lockPath)};throw}
}
function Remove-StandaloneIdentityFixtureArchive {
  param([Parameter(Mandatory)]$Install)
  if($Install.removed){return}
  try{
    Assert-MIRLibraryIdle -WaitMilliseconds 3000
    Assert-Session (Test-Path -LiteralPath $Install.path -PathType Leaf) 'standalone identity discovery archive disappeared before restoration'
    Assert-Session ((Get-FileHash -LiteralPath $Install.path -Algorithm SHA256).Hash.ToUpperInvariant() -ceq [string]$Install.sha256) 'standalone identity discovery archive changed before restoration'
    [IO.File]::Delete([string]$Install.path)
    $Install.removed=$true
  }finally{
    $lockPath=Join-Path (Split-Path -Parent $Install.path) '.mir-library-standalone-identity.lock'
    $Install.lock.Dispose()
    if(Test-Path -LiteralPath $lockPath){[IO.File]::Delete($lockPath)}
  }
}
function Invoke-MultiplayerFixturePreparation {
  param(
    [Parameter(Mandatory)][string]$ArchiveLibrary,
    [Parameter(Mandatory)][string]$FactorioBin,
    [Parameter(Mandatory)][string]$ProfilePath,
    [Parameter(Mandatory)][string[]]$FixtureSources,
    [Parameter(Mandatory)][string]$ExpectedMIRArchiveSha256,
    [Parameter(Mandatory)][string]$FixtureCase,
    [Parameter(Mandatory)][string]$PreparationRoot,
    [Parameter(Mandatory)][string]$RepoRoot,
    [string]$LinuxStoragePlanPath,
    [string]$LinuxStoragePlanSha256,
    [string]$LinuxSessionDataRoot,
    [AllowNull()][IO.FileStream]$LibraryLock=$null,
    [switch]$StandaloneIdentityDiscovery,
    $DiscoveryFixture,
    [scriptblock]$CreateOnlyInvoker
  )
  # A staged discovery fixture remains installed only after every CreateOnly
  # receipt and byte binding has been accepted.  Any malformed/missing receipt
  # exits through this one cleanup finally before the caller can start a host.
  $install=$null;$completed=$false
  try {
    $nativeArguments=@{
      ArchiveLibrary=$ArchiveLibrary;FactorioBin=$FactorioBin;ProfilePath=$ProfilePath;FixtureSources=$FixtureSources
      ExpectedMIRArchiveSha256=$ExpectedMIRArchiveSha256;ActiveModsObserver='mir-fixture-mir5-active-mods-observer'
      CaseName=$FixtureCase;OutputRoot=$PreparationRoot;CreateOnly=$true;ExpectedPeakMemoryMiB=4096;TimeoutSeconds=180;RepoRoot=$RepoRoot
    }
    if($null-ne$LibraryLock){$nativeArguments.LibraryLock=$LibraryLock}
    $preparationDataRoot=$PreparationRoot
    if($LinuxStoragePlanPath){
      $nativeArguments.MaxNewOutputMiB=128
      $storage=Read-MIRLinuxWriteStorage -Path $LinuxStoragePlanPath -Sha256 $LinuxStoragePlanSha256 -ControlRoot $PreparationRoot -LibraryRoot $ArchiveLibrary -MaxNewOutputBytes ($nativeArguments.MaxNewOutputMiB*1MB)
      $preparationDataRoot=($storage.roots | Where-Object role -CEQ 'data').path
      Assert-Session (-not (Test-MIR441PathContained -Root $LinuxSessionDataRoot -Path $preparationDataRoot -AllowEqual) -and
        -not (Test-MIR441PathContained -Root $preparationDataRoot -Path $LinuxSessionDataRoot -AllowEqual)) 'preparation and session data roots must be disjoint'
      $nativeArguments.LinuxStoragePlanPath=$LinuxStoragePlanPath
      $nativeArguments.LinuxStoragePlanSha256=$LinuxStoragePlanSha256
    }
    if($StandaloneIdentityDiscovery){$install=Install-StandaloneIdentityFixtureArchive -Library $ArchiveLibrary -Fixture $DiscoveryFixture}
    if($null-ne$CreateOnlyInvoker){& $CreateOnlyInvoker $nativeArguments|Out-Null}
    else{& (Join-Path $PSScriptRoot 'Invoke-NativeFixture.ps1') @nativeArguments|Out-Null}
    $prepared=Get-Content -LiteralPath (Join-Path $preparationDataRoot 'result.json') -Raw|ConvertFrom-Json
    Assert-Session ($prepared.status -ceq 'passed-private-native-runtime-load-only') 'native world preparation failed'
    if($StandaloneIdentityDiscovery){
      $actualFixture=@($prepared.fixtures|Where-Object {[IO.Path]::GetFileName([string]$_.archive) -ceq 'mir-fixture-mir5-library-multiplayer_0.1.1.zip'})
      Assert-Session ($actualFixture.Count-eq1 -and [string]$actualFixture[0].source -ceq [string]$DiscoveryFixture.source -and [string]$actualFixture[0].sha256 -ceq [string]$DiscoveryFixture.sha256) 'standalone identity discovery fixture bytes differ from its profile binding'
    }
    $seed=Join-Path $preparationDataRoot 'write-data/saves/seed.zip'
    Assert-Session ((Get-FileHash -LiteralPath $seed).Hash -ceq $prepared.seed_sha256) 'prepared seed differs'
    $completed=$true
    return [pscustomobject]@{prepared=$prepared;seed=$seed;install=$install}
  } finally {
    if(-not $completed -and $null-ne$install){Remove-StandaloneIdentityFixtureArchive -Install $install}
  }
}
function Assert-LinuxDisplayPinnedFile {
  param([Parameter(Mandatory)][string]$Path,[Parameter(Mandatory)][string]$Expected,[Parameter(Mandatory)][string]$Label,[ValidateRange(1,64MB)][int64]$MaximumBytes=256KB)
  Assert-Session ($Expected -cmatch '^[A-Fa-f0-9]{64}$' -and (Test-Path -LiteralPath $Path -PathType Leaf)) "$Label is absent"
  $item=Get-Item -LiteralPath $Path -Force
  Assert-Session (($item.Attributes -band [IO.FileAttributes]::ReparsePoint)-eq0 -and $item.Length-gt0-and$item.Length-le$MaximumBytes) "$Label identity differs"
  Assert-Session ((Get-FileHash -LiteralPath $item.FullName -Algorithm SHA256).Hash.ToUpperInvariant()-ceq$Expected.ToUpperInvariant()) "$Label hash differs"
  return $item.FullName
}
function Get-LinuxDisplayProbePythonPin {
  param([Parameter(Mandatory)][string]$ProbePath,[Parameter(Mandatory)][string]$PythonPath)
  try{$text=[Text.UTF8Encoding]::new($false,$true).GetString([IO.File]::ReadAllBytes($ProbePath))}catch{throw '[mir5-multiplayer-fixture] private display probe text differs'}
  $matches=@([regex]::Matches($text,'(?m)^\s*["''](?<path>[^"'']+)["'']\s*:\s*["''](?<hash>[A-F0-9]{64})["'']\s*,?\s*$')|Where-Object {$_.Groups['path'].Value-ceq$PythonPath})
  Assert-Session ($matches.Count-eq1) 'private display probe Python pin differs'
  return $matches[0].Groups['hash'].Value
}
function Invoke-LinuxDisplaySchema {
  param([Parameter(Mandatory)]$Binding,[Parameter(Mandatory)]$Role,[Parameter(Mandatory)][string]$Label,[scriptblock]$SchemaInvoker)
  if($null-ne$SchemaInvoker){& $SchemaInvoker $Binding $Role $Label;return}
  $start=[Diagnostics.ProcessStartInfo]::new();$start.FileName=[string]$Binding.python;$start.UseShellExecute=$false;$start.RedirectStandardOutput=$true;$start.RedirectStandardError=$true
  foreach($argument in @([string]$Binding.display_cli,'--module-sha256',[string]$Binding.display_module_sha256,'--mode','schema','--checkout',[string]$Binding.checkout,'--plan',[string]$Role.plan,'--plan-sha256',[string]$Role.plan_sha256)){$null=$start.ArgumentList.Add($argument)}
  $process=[Diagnostics.Process]::new();$process.StartInfo=$start
  Assert-Session ($process.Start()) "$Label schema process did not start"
  try{
    $stdout=$process.StandardOutput.ReadToEnd();$stderr=$process.StandardError.ReadToEnd();$process.WaitForExit()
    Assert-Session ($process.ExitCode-eq0-and[Text.UTF8Encoding]::new($false).GetByteCount($stdout)-le8KB-and[Text.UTF8Encoding]::new($false).GetByteCount($stderr)-le8KB) "$Label schema validation refused"
    $value=$stdout.Trim()|ConvertFrom-Json -AsHashtable
    Assert-Session ($value-is[Collections.IDictionary]-and$value.kind-ceq'MIRLinuxLibraryDisplayResultV1'-and$value.status-ceq'validated-schema-only'-and$value.role-ceq[string]$Role.role-and$value.display-ceq[string]$Role.display-and$value.factorio_processes-eq0) "$Label schema receipt differs"
  }finally{$process.Dispose()}
}
function New-LinuxPrivateDisplayRuntime {
  param([Parameter(Mandatory)][Collections.IDictionary]$Binding,[Parameter(Mandatory)]$Context,[scriptblock]$SchemaInvoker,[ValidatePattern('^[A-Fa-f0-9]{64}$')][string]$ExpectedProbeSha256='F2DF1A32CA48119010E5DBE42326B3ED46E13A01A08B487AFDF0CDA5B180B423')
  Assert-Session ($Binding.Keys.Count-eq6-and$Binding.Contains('python')-and$Binding.Contains('display_cli')-and$Binding.Contains('display_cli_sha256')-and$Binding.Contains('display_module_sha256')-and$Binding.Contains('checkout')-and$Binding.Contains('roles')) 'current Linux private-display plan shape differs'
  foreach($name in @('python','display_cli','checkout','display_cli_sha256','display_module_sha256')){Assert-Session ($Binding[$name]-is[string]-and-not[string]::IsNullOrWhiteSpace([string]$Binding[$name])) "current Linux private-display $name differs"}
  $pythonCandidate=Assert-LinuxDisplayPinnedFile -Path ([string]$Binding.python) -Expected ((Get-FileHash -LiteralPath ([string]$Binding.python) -Algorithm SHA256).Hash) -Label 'private display Python' -MaximumBytes 64MB
  $cli=Assert-LinuxDisplayPinnedFile -Path ([string]$Binding.display_cli) -Expected ([string]$Binding.display_cli_sha256) -Label 'private display CLI'
  $module=Assert-LinuxDisplayPinnedFile -Path (Join-Path (Split-Path -Parent $cli) 'lib/validation/LinuxLibraryDisplay.py') -Expected ([string]$Binding.display_module_sha256) -Label 'private display module'
  $checkout=(Resolve-Path -LiteralPath ([string]$Binding.checkout)).Path
  $checkoutItem=Get-Item -LiteralPath $checkout -Force
  Assert-Session ($checkoutItem.PSIsContainer-and(($checkoutItem.Attributes-band[IO.FileAttributes]::ReparsePoint)-eq0)) 'private display checkout differs'
  Assert-Session ((Join-Path $checkout 'build/p')-and(Test-Path -LiteralPath (Join-Path $checkout 'build/p') -PathType Container)) 'private display checkout build root differs'
  $roles=@($Binding.roles)
  Assert-Session ($roles.Count-eq2) 'current Linux private-display role count differs'
  $seen=[Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
  $probePath=$null;$probeHash=$null;$authenticatedPlans=@{}
  foreach($role in $roles){
    Assert-Session ($role-is[Collections.IDictionary]-and$role.Keys.Count-eq10) 'private display role envelope differs'
    foreach($name in @('locale','role','display','geometry','plan','plan_sha256','ready','result','role_root','authority')){Assert-Session ($role.Contains($name)-and$role[$name]-is[string]-and-not[string]::IsNullOrWhiteSpace([string]$role[$name])) "private display role field differs: $name"}
    $locale=[string]$role.locale;Assert-Session ($locale-cin@('en','de')-and$seen.Add($locale)) 'private display locales differ'
    Assert-Session ([string]$role.role-ceq('client-'+$locale)-and[string]$role.display-ceq$(if($locale-ceq'en'){':193'}else{':194'})-and[string]$role.geometry-ceq'1280x720') 'private display role identity differs'
    $planPath=Assert-LinuxDisplayPinnedFile -Path ([string]$role.plan) -Expected ([string]$role.plan_sha256) -Label ('private display '+$locale+' plan')
    try{$planBytes=[IO.File]::ReadAllBytes($planPath);$planText=[Text.UTF8Encoding]::new($false,$true).GetString($planBytes)}catch{throw '[mir5-multiplayer-fixture] private display plan text differs'}
    Assert-Session ($planBytes.Length-gt0-and$planBytes.Length-le8KB) 'private display plan exceeds bound'
    $sha=[Security.Cryptography.SHA256]::Create();try{$planHash=-join($sha.ComputeHash($planBytes)|ForEach-Object {$_.ToString('X2')})}finally{$sha.Dispose()}
    Assert-Session ($planHash-ceq[string]$role.plan_sha256.ToUpperInvariant()) 'private display plan changed while reading'
    try{$originalPlan=$planText|ConvertFrom-Json -AsHashtable}catch{throw '[mir5-multiplayer-fixture] private display plan JSON differs'}
    $authenticatedPlans[$locale]=[pscustomobject]@{path=$planPath;sha256=$planHash;raw=$planText;plan=$originalPlan}
    Assert-Session ($originalPlan-is[Collections.IDictionary]-and$originalPlan.Contains('probe_display')-and$originalPlan.probe_display-is[Collections.IDictionary]) 'private display plan probe differs'
    $probe=$originalPlan.probe_display
    Assert-Session ($probe.Keys.Count-eq3-and$probe.Contains('path')-and$probe.Contains('bytes')-and$probe.Contains('sha256')-and$probe.path-is[string]-and$probe.bytes-is[Int64]-and$probe.sha256-is[string]-and$probe.sha256-cmatch'^[A-Fa-f0-9]{64}$') 'private display plan probe shape differs'
    $resolvedProbe=Assert-LinuxDisplayPinnedFile -Path ([string]$probe.path) -Expected ([string]$probe.sha256) -Label ('private display '+$locale+' probe')
    Assert-Session ((Get-Item -LiteralPath $resolvedProbe -Force).Length-eq[Int64]$probe.bytes) 'private display plan probe bytes differ'
    Assert-Session ($null-eq$probePath-or($probePath-ceq$resolvedProbe-and$probeHash-ceq[string]$probe.sha256.ToUpperInvariant())) 'private display plans bind different probes'
    $probePath=$resolvedProbe;$probeHash=[string]$probe.sha256.ToUpperInvariant()
  }
  Assert-Session ($probeHash-ceq$ExpectedProbeSha256.ToUpperInvariant()) 'private display probe is not the qualified F2DF helper'
  $python=Assert-LinuxDisplayPinnedFile -Path $pythonCandidate -Expected (Get-LinuxDisplayProbePythonPin -ProbePath $probePath -PythonPath $pythonCandidate) -Label 'private display Python' -MaximumBytes 64MB
  foreach($role in $roles){
    Invoke-LinuxDisplaySchema -Binding ([ordered]@{python=$python;display_cli=$cli;display_module_sha256=[string]$Binding.display_module_sha256;checkout=$checkout}) -Role $role -Label ('private display '+[string]$role.locale+' original') -SchemaInvoker $SchemaInvoker
  }
  $runtimeBuild=Join-Path $Context.root 'build/p';$null=New-Item -ItemType Directory -Path $runtimeBuild
  $runtimePlans=Join-Path $Context.root 'display-plans';$null=New-Item -ItemType Directory -Path $runtimePlans
  $runtimeRoles=[Collections.Generic.List[object]]::new()
  foreach($role in @($roles|Sort-Object locale)){
    $locale=[string]$role.locale;$roleRoot=Join-Path $runtimeBuild ('client-'+$locale)
    Assert-Session (-not(Test-Path -LiteralPath $roleRoot));$null=New-Item -ItemType Directory -Path $roleRoot
    $admitted=$authenticatedPlans[$locale]
    Assert-Session ($null-ne$admitted-and$admitted.sha256-ceq[string]$role.plan_sha256.ToUpperInvariant()) 'private display authenticated plan is absent'
    $plan=$admitted.raw|ConvertFrom-Json -AsHashtable
    Assert-Session ($plan-is[Collections.IDictionary]) 'private display plan body differs'
    $leafPlanFields=@('schema','kind','role','geometry','role_root','deadline_seconds','xtigervnc','xauth','probe_display')
    Assert-Session ($plan.Keys.Count-eq$leafPlanFields.Count-and$admitted.plan.Keys.Count-eq$leafPlanFields.Count) 'private display admitted plan shape differs'
    foreach($field in $leafPlanFields){Assert-Session ($plan.Contains($field)-and$admitted.plan.Contains($field)) "private display admitted plan field differs: $field"}
    $sameGeometry=(@($plan.geometry)-join',')-ceq(@($admitted.plan.geometry)-join',')
    $sameProbe=($plan.probe_display.path-ceq$admitted.plan.probe_display.path)-and($plan.probe_display.bytes-eq$admitted.plan.probe_display.bytes)-and($plan.probe_display.sha256-ceq$admitted.plan.probe_display.sha256)
    Assert-Session (($plan.role-ceq[string]$role.role)-and($plan.role-ceq$admitted.plan.role)-and$sameGeometry-and($plan.deadline_seconds-eq$admitted.plan.deadline_seconds)-and$sameProbe) 'private display runtime plan differs from its admitted source'
    $plan.role_root=$roleRoot
    $runtimePlan=Join-Path $runtimePlans ('client-'+$locale+'.json')
    [IO.File]::WriteAllText($runtimePlan,(ConvertTo-Json -InputObject $plan -Depth 12 -Compress)+"`n",[Text.UTF8Encoding]::new($false))
    $runtimeHash=(Get-FileHash -LiteralPath $runtimePlan -Algorithm SHA256).Hash.ToUpperInvariant()
    $runtime=[ordered]@{locale=$locale;role=[string]$role.role;display=[string]$role.display;geometry=[string]$role.geometry;plan=$runtimePlan;plan_sha256=$runtimeHash;ready=(Join-Path $roleRoot 'display-ready.json');result=(Join-Path $roleRoot 'display-result.json');role_root=$roleRoot;authority=(Join-Path $roleRoot 'authority')}
    Invoke-LinuxDisplaySchema -Binding ([ordered]@{python=$python;display_cli=$cli;display_module_sha256=[string]$Binding.display_module_sha256;checkout=$Context.root}) -Role $runtime -Label ('private display '+$locale+' runtime') -SchemaInvoker $SchemaInvoker
    $runtimeRoles.Add([pscustomobject]$runtime)
  }
  return [ordered]@{python=$python;display_cli=$cli;display_cli_sha256=[string]$Binding.display_cli_sha256;display_module_sha256=[string]$Binding.display_module_sha256;checkout=$Context.root;probe_display=$probePath;probe_display_sha256=$probeHash;roles=@($runtimeRoles.ToArray())}
}
function New-MultiplayerSessionLayout {
  param(
    [Parameter(Mandatory)]$Context,[Parameter(Mandatory)][string]$EngineData,
    [Parameter(Mandatory)]$Target,[bool]$StandaloneClientNames=$false,[bool]$SingleEnglish=$false
  )
  if(-not(Test-Path -LiteralPath $Context.root)){$null=New-Item -ItemType Directory -Path $Context.root -ErrorAction Stop}
  $serverWrite=Join-Path $Context.root 'server';$null=New-Item -ItemType Directory -Path $serverWrite
  $null=New-Item -ItemType Directory -Path (Join-Path $serverWrite 'saves')
  $serverConfig=Join-Path $Context.root 'server.ini'
  New-MIRDirectLibraryStartupConfig -Path $serverConfig -EngineDataDirectory $EngineData -WriteDataDirectory $serverWrite
  $settings=Get-Content -LiteralPath (Join-Path $EngineData 'server-settings.example.json') -Raw|ConvertFrom-Json -AsHashtable
  $settings.name='MIR5 private loopback clients';$settings.description='';$settings.visibility=@{public=$false;lan=$false};$settings.require_user_verification=$false
  foreach($name in @('username','password','token','game_password')){$settings[$name]=''}
  $settings.max_players=if($SingleEnglish){1}else{2}
  $settings.auto_pause=$false;$settings.autosave_interval=0
  $serverSettings=Join-Path $Context.root 'server-settings.json'
  [IO.File]::WriteAllText($serverSettings,($settings|ConvertTo-Json -Depth 10),[Text.UTF8Encoding]::new($false))
  $udpProbes=@();$tcpProbe=$null
  try{
    foreach($index in 0..2){$probe=[Net.Sockets.UdpClient]::new([Net.Sockets.AddressFamily]::InterNetwork);$probe.Client.Bind([Net.IPEndPoint]::new([Net.IPAddress]::Loopback,0));$udpProbes+=,$probe}
    $udpPorts=@($udpProbes|ForEach-Object {[int]$_.Client.LocalEndPoint.Port})
    $tcpProbe=[Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback,0);$tcpProbe.Start();$rconPort=[int]$tcpProbe.LocalEndpoint.Port
  }finally{foreach($probe in $udpProbes){$probe.Dispose()};if($null-ne$tcpProbe){$tcpProbe.Stop()}}
  $clients=@();$clientIndex=1
  foreach($locale in $(if($SingleEnglish){@('en')}else{@('en','de')})){
    $write=Join-Path $Context.root ('client-'+$locale);$null=New-Item -ItemType Directory -Path $write
    $config=Join-Path $Context.root ('client-'+$locale+'.ini');New-MIRDirectLibraryStartupConfig -Path $config -EngineDataDirectory $EngineData -WriteDataDirectory $write -Graphics
    $text=[IO.File]::ReadAllText($config).Replace('locale=en',('locale='+$locale));[IO.File]::WriteAllText($config,$text,[Text.UTF8Encoding]::new($false))
    $name=if($StandaloneClientNames){'standalone-'+$locale}elseif($locale-ceq'en'){'MIR5English'}else{'MIR5Deutsch'}
    $platform=if($Target.PSObject.Properties['linux_private_displays']-and$Target.linux_private_displays-eq$true){'linux64'}else{'win64'}
    $player=@{'service-username'=$name;'service-token'='';'last-played-version'=@{game_version=$Target.base;build_version=$Target.build_version;build_mode='full';platform=$platform}}
    [IO.File]::WriteAllText((Join-Path $write 'player-data.json'),($player|ConvertTo-Json -Depth 5),[Text.UTF8Encoding]::new($false))
    $clients+=@{name=$name;locale=$locale;config=$config;write_data=$write;port=$udpPorts[$clientIndex]};$clientIndex++
  }
  return [pscustomobject]@{server_write=$serverWrite;server_config=$serverConfig;server_settings=$serverSettings;udp_ports=$udpPorts;server_port=$udpPorts[0];rcon_port=$rconPort;rcon_password=[guid]::NewGuid().ToString('D');clients=$clients}
}
if($ValidateSelectionOnly){
  Assert-Session ($FixtureCase -ceq 'library-paired-browser') 'selection-only admission is limited to the paired Browser fixture'
  $engine=(Resolve-Path -LiteralPath $FactorioBin).Path
  $profile=(Resolve-Path -LiteralPath $ProfilePath).Path
  $engineHash=(Get-FileHash -LiteralPath $engine -Algorithm SHA256).Hash.ToUpperInvariant()
  $profileHash=(Get-FileHash -LiteralPath $profile -Algorithm SHA256).Hash.ToUpperInvariant()
  $register=Join-Path $repo 'tests/fixtures/library-paired-browser/candidate-archives.lua'
  $registerHash=(Get-FileHash -LiteralPath $register -Algorithm SHA256).Hash.ToUpperInvariant()
  $selection=Get-Content -LiteralPath $profile -Raw|ConvertFrom-Json -AsHashtable
  $target=Assert-MultiplayerFixtureSelection -Selection $selection -EngineSha256 $engineHash -FixtureCase $FixtureCase -ExpectedMIRArchiveSha256 $ExpectedMIRArchiveSha256 -SessionExpectedPeakMemoryMiB $SessionExpectedPeakMemoryMiB -RepoRoot $repo
  Assert-Session ((Get-FileHash -LiteralPath $profile -Algorithm SHA256).Hash.ToUpperInvariant() -ceq $profileHash) 'selection profile changed during admission'
  Assert-Session ((Get-FileHash -LiteralPath $register -Algorithm SHA256).Hash.ToUpperInvariant() -ceq $registerHash) 'candidate archive register changed during admission'
  [pscustomobject][ordered]@{
    kind='MIR5PairedBrowserSelectionValidationV1';status='validated-selection-only';case=$FixtureCase
    controller_sha256=(Get-FileHash -LiteralPath $PSCommandPath -Algorithm SHA256).Hash.ToUpperInvariant();candidate_register_sha256=$registerHash
    engine_sha256=$engineHash;profile_sha256=$profileHash;mir_version=$target.mir;mir_archive_sha256=$ExpectedMIRArchiveSha256.ToUpperInvariant()
    paired_arm=$target.paired_arm;declared_archive_sha256=$selection.archive_sha256
    native_processes=0;archive_bodies_verified=$false;release_qualification=$false
  }
  return
}
$output=Resolve-MIR441RecoveryScratchPath -Path $OutputRoot
if($rowIdentity){
  $inputRoot=(Join-Path $repo 'build/tmp')+[IO.Path]::DirectorySeparatorChar
  Assert-Session ($output.StartsWith($inputRoot,[StringComparison]::OrdinalIgnoreCase)) 'Library row identity output must be under the physical input actor build root'
}
Assert-Session (-not(Test-Path -LiteralPath $output) -or @(Get-ChildItem -LiteralPath $output -Force).Count -eq 0) 'output is not empty'
$engine=(Resolve-Path -LiteralPath $FactorioBin).Path
$library=(Resolve-Path -LiteralPath $ArchiveLibrary).Path
if($null-ne$LibraryLock){
  Assert-Session (-not $StandaloneIdentityDiscovery) 'standalone identity discovery owns its archive separately'
  Assert-MIRBorrowedLibraryLock -Lock $LibraryLock -LockPath (Join-Path $library '.mir-library.lock')
}
$templateProfile=(Resolve-Path -LiteralPath $ProfilePath).Path
$profile=$templateProfile
$selection=Get-Content -LiteralPath $profile -Raw|ConvertFrom-Json -AsHashtable
$discoveryFixture=$null;$discoveryInstall=$null;$fixtureSourcesForRun=@($FixtureSources)
$standaloneObserver=$null;$standaloneLibraryFixture=$null
$standaloneApiConsumerFixtures=@{}
$standaloneApiConsumerSources=@{}
$standaloneFixtureSourceRevision=$null;$apiConsumerSourceRevision=$null
if($StandaloneIdentityDiscovery){
  # The checked-in functional profile is a template only.  The actual
  # environmental packet is assembled below from the standalone engine, C563,
  # A15 and the staged 0.1.1 fixture; it never relabels the FE4/2E profile.
  $null=Assert-MultiplayerFixtureSelection -Selection $selection -EngineSha256 'FE4A1DA30F322A0D0B8AEB3DF7276332222BAAA143E2352569B723E84B2B9060' -FixtureCase 'library-multiplayer'
  $standaloneFixtureSourceRevision=Resolve-StandaloneF210ApiConsumerSourceRevision -RepoRoot $repo
  $discoveryFixture=New-StandaloneIdentityFixtureStage -Sources $FixtureSources -OutputRoot $output
  $discoveryObserver=New-StandaloneIdentityObserverSourceProjection -RepoRoot $repo -ArchiveLibrary $library -OutputRoot $output -SourceRevision $standaloneFixtureSourceRevision -ExpectedArchiveSha256 'A15A7D628D66953D2E0C4D4FA288F47CBF9C5678327C7EB3D23ADB5DC78331C0'
  $fixtureSourcesForRun=Get-StandaloneIdentityFixtureSources -Sources $FixtureSources -LibraryFixtureSource (Join-Path $repo 'tests/fixtures/library-multiplayer') -StagedLibraryFixtureSource $discoveryFixture.source -StagedObserverSource $discoveryObserver.source -RepoRoot $repo
  $selection=[ordered]@{
    schema=1;kind='mir5-library-standalone-identity-discovery-f210-selection';target='standalone-identity-discovery';factorio_line='2.1';settings_mode='Defaults'
    engine=[ordered]@{version='2.1.23';sha256='8DC3979B88784C111D51EC942F04345554635A1B93B7BD7CF536A1E7E903DB38'}
    mods=@(
      [ordered]@{name='base';version='2.1.23';enabled=$true},
      [ordered]@{name='mir-fixture-mir5-active-mods-observer';version='0.1.0';enabled=$true},
      [ordered]@{name='more-infinite-research';version='5.0.21000';enabled=$true},
      [ordered]@{name='mir-fixture-mir5-library-multiplayer';version='0.1.1';enabled=$true}
    )
    archive_sha256=[ordered]@{
      'mir-fixture-mir5-active-mods-observer_0.1.0.zip'='A15A7D628D66953D2E0C4D4FA288F47CBF9C5678327C7EB3D23ADB5DC78331C0'
      'more-infinite-research_5.0.21000.zip'='C563CB5B96C9E64CB3373BDB60CF5C8B7D3C97E93EADB8F924443C703CDC024D'
      'mir-fixture-mir5-library-multiplayer_0.1.1.zip'=$discoveryFixture.sha256
    }
  }
  $profile=Join-Path $output 'standalone-identity-selection.json'
  [IO.File]::WriteAllText($profile,($selection|ConvertTo-Json -Depth 8)+[Environment]::NewLine,[Text.UTF8Encoding]::new($false))
}
$target=if($rowIdentity){
  Assert-Session ($fixtureSourcesForRun.Count -eq 1) 'Library row identity requires the single exact fixture projection'
  [pscustomobject]@{base='2.0.77';mir='5.0.20066';build_version=84539}
}else{
  Assert-MultiplayerFixtureSelection -Selection $selection -EngineSha256 (Get-FileHash -LiteralPath $engine).Hash -FixtureCase $FixtureCase -ExpectedMIRArchiveSha256 $ExpectedMIRArchiveSha256 -SessionExpectedPeakMemoryMiB $SessionExpectedPeakMemoryMiB -StandaloneIdentityDiscovery:$StandaloneIdentityDiscovery -RepoRoot $repo
}
if($null -ne $calibrationSource){Assert-Session ($target.paired_arm -ceq 'published') 'fixed restart calibration requires the published Browser arm'}
$standaloneF210=($target.PSObject.Properties['standalone_f210'] -and $target.standalone_f210 -eq $true)
$spaceAgeLibrary=($target.PSObject.Properties['space_age_library'] -and $target.space_age_library -eq $true)
$privateCreditChecks=($target.PSObject.Properties['private_credit_checks'] -and $target.private_credit_checks -eq $true)
$positivePrivateStateChecks=($target.PSObject.Properties['positive_private_state_checks'] -and $target.positive_private_state_checks -eq $true)
$usesLinuxPrivateDisplays=($target.PSObject.Properties['linux_private_displays'] -and $target.linux_private_displays -eq $true)
if($PSBoundParameters.ContainsKey('LinuxServerAllocator')){
  Assert-Session ($target.target-ceq'f200'-and$usesLinuxPrivateDisplays) 'allocator control differs from the exact Linux F200 paired target'
  $linuxServerAllocatorBinding=Get-MIRLinuxLibraryServerAllocatorBinding -Descriptor $LinuxServerAllocator -FixtureCase $FixtureCase -EngineSha256 $target.engine_sha256 -PrivateDisplays $usesLinuxPrivateDisplays -CollectMemory $CollectProcessMemoryObservations -CollectLifetimePeaks $CollectProcessLifetimePeaks
}
if($usesLinuxPrivateDisplays){
  Assert-Session ($LinuxPrivateDisplays -is [System.Collections.IDictionary]) 'current Linux Library selection requires two bound private-display plans'
  Assert-Session ($LinuxPrivateDisplays.Keys.Count -eq 6 -and $LinuxPrivateDisplays.Contains('python') -and $LinuxPrivateDisplays.Contains('display_cli') -and $LinuxPrivateDisplays.Contains('display_cli_sha256') -and $LinuxPrivateDisplays.Contains('display_module_sha256') -and $LinuxPrivateDisplays.Contains('checkout') -and $LinuxPrivateDisplays.Contains('roles')) 'current Linux private-display plan shape differs'
  Assert-Session ($LinuxPrivateDisplays.python -is [string] -and $LinuxPrivateDisplays.display_cli -is [string] -and $LinuxPrivateDisplays.checkout -is [string] -and $LinuxPrivateDisplays.display_cli_sha256 -is [string] -and $LinuxPrivateDisplays.display_module_sha256 -is [string] -and $LinuxPrivateDisplays.display_cli_sha256 -cmatch '^[A-Fa-f0-9]{64}$' -and $LinuxPrivateDisplays.display_module_sha256 -cmatch '^[A-Fa-f0-9]{64}$') 'current Linux private-display pins differ'
  Assert-Session (@($LinuxPrivateDisplays.roles).Count -eq 2) 'current Linux private-display role count differs'
}
if($standaloneF210){
  $standaloneFixtureSourceRevision=if($target.PSObject.Properties['fixture_source_revision']){[string]$target.fixture_source_revision}else{Resolve-StandaloneF210ApiConsumerSourceRevision -RepoRoot $repo}
  # Standalone Base and Space Age retain their 0.1.0/0.2.0 metadata; only the
  # two explicit private-credit selections stage the common 0.3.0 metadata.
  if($positivePrivateStateChecks){
    $standaloneLibraryFixture=New-LibraryPositiveFixtureSourceProjection -RepoRoot $repo -OutputRoot $output -Target 'f210'
  }else{
    $fixtureProjectionArguments=@{RepoRoot=$repo;OutputRoot=$output;SourceRevision=$standaloneFixtureSourceRevision;SpaceAgeLibrary=$spaceAgeLibrary;PrivateCreditChecks=$privateCreditChecks;MIRVersion=$target.mir}
    if($target.PSObject.Properties['fixture_source_metadata']){$fixtureProjectionArguments.CurrentLinuxMetadata=[string]$target.fixture_source_metadata}
    $standaloneLibraryFixture=New-StandaloneF210LibraryFixtureSourceProjection @fixtureProjectionArguments
  }
  $standaloneObserver=New-StandaloneIdentityObserverSourceProjection -RepoRoot $repo -ArchiveLibrary $library -OutputRoot $output -SourceRevision $standaloneFixtureSourceRevision -ExpectedArchiveSha256 ([string]$target.observer_sha256)
  if($target.PSObject.Properties['api_client_consumers']-and$target.api_client_consumers-eq$true){
    $apiConsumerSourceRevision=$standaloneFixtureSourceRevision
    foreach($name in @('mir-fixture-mir5-api-alpha','mir-fixture-mir5-api-beta')){
      $archiveName=$name+'_0.1.0.zip'
      $standaloneApiConsumerFixtures[$name]=New-StandaloneF210ApiConsumerSourceProjection -RepoRoot $repo -ArchiveLibrary $library -OutputRoot $output -FixtureName $name -ExpectedArchiveSha256 ([string]$target.api_consumer_archive_sha256[$archiveName]) -SourceRevision $apiConsumerSourceRevision
      $standaloneApiConsumerSources[$name]=[string]$standaloneApiConsumerFixtures[$name].source
    }
  }
  $canonicalLibrary=Join-Path $repo 'tests/fixtures/library-multiplayer'
  $fixtureSourcesForRun=Get-StandaloneIdentityFixtureSources -Sources $FixtureSources -LibraryFixtureSource $canonicalLibrary -StagedLibraryFixtureSource $standaloneLibraryFixture.source -StagedObserverSource $standaloneObserver.source -RepoRoot $repo -StagedApiConsumerSources $standaloneApiConsumerSources
}elseif($positivePrivateStateChecks){
  $positiveFixture=New-LibraryPositiveFixtureSourceProjection -RepoRoot $repo -OutputRoot $output -Target 'f200'
  $positiveSourceCount=0
  $fixtureSourcesForRun=@(foreach($candidate in $FixtureSources){
    $resolved=(Resolve-Path -LiteralPath $candidate).Path
    $info=Get-Content -LiteralPath (Join-Path $resolved 'info.json') -Raw|ConvertFrom-Json -AsHashtable
    if($info.name-ceq'mir-fixture-mir5-library-multiplayer'){
      Assert-Session ($resolved-ieq(Resolve-Path -LiteralPath (Join-Path $repo 'tests/fixtures/library-multiplayer')).Path) 'positive-state F200 requires the canonical Library template'
      $positiveSourceCount++;$positiveFixture.source
    }else{$resolved}
  })
  Assert-Session ($positiveSourceCount-eq1) 'positive-state F200 requires one canonical Library template'
}
# The normal standalone target remains the ordinary two-client Library
# contract.  Only the explicitly environmental discovery route needs its
# distinct synthetic labels.
$standaloneClientNames=$StandaloneIdentityDiscovery
Assert-Session ($FixtureCase -ceq 'library-multiplayer' -or $SessionExpectedPeakMemoryMiB -eq 8192) 'only the functional Library session may use the calibrated peak override'
Assert-Session (-not $StandaloneIdentityDiscovery -or ($FixtureCase -ceq 'library-multiplayer' -and $SessionExpectedPeakMemoryMiB -eq 7168 -and -not $CollectProcessMemoryObservations)) 'standalone identity discovery differs from its bounded Library-only contract'
Assert-Session (-not $StandaloneIdentityDiscovery -or $ExpectedMIRArchiveSha256.ToUpperInvariant() -ceq [string]$target.mir_archive_sha256) 'standalone identity discovery MIR archive differs'
$engineData=Join-Path (Get-Item -LiteralPath $engine).Directory.Parent.Parent.FullName 'data'
$preparation=Join-Path $output 'preparation'
$activation=$null;$resources=$null;$failure=$null
$linuxDisplayRuntime=$null
$preparationStorageArguments=@{}
if($usesLinuxPrivateDisplays){
  # Current Linux display plans must be schema-accepted before a CreateOnly
  # world is considered. Their runtime roots are always direct children of the
  # one future governed session root, never caller-selected sibling paths.
  $sessionStorageArguments=@{}
  if($useSessionStorage){
    $sessionStorageArguments=@{LinuxStoragePlanPath=$LinuxSessionStoragePlanPath;LinuxStoragePlanSha256=$LinuxSessionStoragePlanSha256;LibraryRoot=$library}
  }
  $resources=New-MIRNativeProbeResourceContext -RepoRoot $repo -OutputRoot (Join-Path $output 'session') -ExpectedPeakMemoryMiB $SessionExpectedPeakMemoryMiB -MaxNewOutputMiB 512 -UseExactOutputRoot @sessionStorageArguments
  if($usePreparationStorage){
    $preparationStorageArguments=@{LinuxStoragePlanPath=$LinuxPreparationStoragePlanPath;LinuxStoragePlanSha256=$LinuxPreparationStoragePlanSha256;LinuxSessionDataRoot=$resources.root}
  }
  $null=New-Item -ItemType Directory -Path $resources.root -Force
  $linuxDisplayRuntime=New-LinuxPrivateDisplayRuntime -Binding $LinuxPrivateDisplays -Context $resources
}
if($ComposeOnly){
  Assert-Session ($usesLinuxPrivateDisplays-and-not$StandaloneIdentityDiscovery-and$FixtureCase-ceq'library-multiplayer') 'ComposeOnly is limited to the current Linux Library selection'
  $baseRows=Read-MIRDirectLibraryStartupProfile -Path $profile
  $engineIdentity=Get-MIRDirectLibraryStartupEngineIdentity -FactorioBin $engine -EngineDataDirectory $engineData
  $declaredHashes=@{};foreach($entry in $selection.archive_sha256.GetEnumerator()){$declaredHashes[[string]$entry.Key]=[string]$entry.Value}
  $mirRows=@($selection.mods|Where-Object {[string]$_.name-ceq'more-infinite-research'-and$_.enabled-eq$true})
  Assert-Session ($mirRows.Count-eq1) 'ComposeOnly MIR archive selection differs'
  Assert-Session ($target.PSObject.Properties['fixture_archive_sha256']-and$null-ne$standaloneLibraryFixture) 'ComposeOnly current Library fixture projection is absent'
  $fixtureArchiveName=[string]$target.fixture_archive_name
  $fixtureArchive=Join-Path $library $fixtureArchiveName
  Assert-LinuxDisplayPinnedFile -Path $fixtureArchive -Expected ([string]$target.fixture_archive_sha256) -Label 'ComposeOnly current Library fixture archive' -MaximumBytes 64MB|Out-Null
  Assert-MIRLibraryFixtureArchive -Archive $fixtureArchive -SourceDirectory ([string]$standaloneLibraryFixture.source)
  $declaredHashes[$fixtureArchiveName]=[string]$target.fixture_archive_sha256
  $actualHashes=Get-MIRDirectLibraryStartupArchiveHashes -LibraryDirectory $library -EngineDataDirectory $engineData -BaseRows $baseRows -MirArchive ([pscustomobject]@{version=[string]$mirRows[0].version}) -ValidateDependencies
  Assert-Session ($actualHashes.Keys.Count-eq$declaredHashes.Keys.Count) 'ComposeOnly selected archive closure differs'
  foreach($name in $declaredHashes.Keys){Assert-Session ($actualHashes.ContainsKey($name)-and[string]$actualHashes[$name]-ceq[string]$declaredHashes[$name]) "ComposeOnly archive hash differs: $name"}
  Assert-MIRDirectLibraryStartupDeclaredInputs -ProfileDefinition $selection -EngineIdentity $engineIdentity -ArchiveHashes $actualHashes -ErrorPrefix 'mir5-multiplayer-compose'
  $layout=New-MultiplayerSessionLayout -Context $resources -EngineData $engineData -Target $target -StandaloneClientNames:$false
  $writeStoragePolicy=if($resources.PSObject.Properties['policy']){$resources.policy}else{$null}
  $ownsLease=$null-eq$LibraryLock
  $lease=if($ownsLease){[IO.File]::Open((Join-Path $library '.mir-library.lock'),[IO.FileMode]::OpenOrCreate,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)}else{$LibraryLock}
  $record=$null;$activation=$null
  try{
    try{
      $activation=Start-MIRLibraryActivation -LibraryDirectory $library -EngineDataDirectory $engineData -ProfilePath $profile -ArchiveHashes $actualHashes -SettingsMode Defaults -LibraryLock $lease
      Add-MIRNativeProbeLibraryActivation -Context $resources -Activation $activation
      $prospectiveSeed=Join-Path $layout.server_write 'saves/seed.zip'
      Assert-MIRLibraryLaunch -Activation $activation -FactorioBin $engine -WriteStoragePolicy $writeStoragePolicy -Arguments @('--config',$layout.server_config,'--mod-directory',$library,'--disable-audio','--no-log-rotation','--start-server',$prospectiveSeed,'--server-settings',$layout.server_settings,'--bind','127.0.0.1','--port',[string]$layout.server_port,'--rcon-bind',('127.0.0.1:'+ [string]$layout.rcon_port),'--rcon-password',$layout.rcon_password)
      foreach($client in $layout.clients){Assert-MIRLibraryLaunch -Activation $activation -FactorioBin $engine -WriteStoragePolicy $writeStoragePolicy -Arguments @('--config',$client.config,'--mod-directory',$library,'--disable-audio','--no-log-rotation','--window-size','1280x720','--mp-connect',('127.0.0.1:'+ [string]$layout.server_port),'--port',[string]$client.port)}
      $record=[ordered]@{
        kind='MIR5LibraryMultiplayerComposeV1';case=$FixtureCase;status='composed-zero-native'
        native_processes=0;factorio_processes=0;display_processes=0;engine=$engineIdentity
        profile_sha256=(Get-FileHash -LiteralPath $profile -Algorithm SHA256).Hash.ToUpperInvariant();archive_sha256=$actualHashes
        runtime_display=$linuxDisplayRuntime;session_root=$resources.root
        server_config_sha256=(Get-FileHash -LiteralPath $layout.server_config -Algorithm SHA256).Hash.ToUpperInvariant()
        client_config_sha256=@($layout.clients|ForEach-Object {(Get-FileHash -LiteralPath $_.config -Algorithm SHA256).Hash.ToUpperInvariant()})
        seed_status='not-created';release_qualification=$false
      }
      if($resources.PSObject.Properties['policy'] -and $resources.policy.PSObject.Properties['linux_write_storage']){
        $record.linux_write_storage=$resources.policy.linux_write_storage
      }
    }finally{
      if($null-ne$activation-and-not$activation.closed){
        $restoration=Complete-MIRLibraryActivation -Activation $activation
        if($null-ne$record){$record.library_control_restoration=$restoration}
      }
    }
  }finally{if($ownsLease){$lease.Dispose()}}
  Assert-Session ($null-ne$record) 'ComposeOnly did not reach a zero-native composition record'
  $record.process_runs=@($resources.runs.ToArray());Write-MIRNativeProbeResult -Context $resources -Record $record
  exit 0
}
if($rowIdentity){
  $seed=(Resolve-Path -LiteralPath $RetainedRowIdentitySeed).Path
  $prepared=$rowIdentityPreparation
  $archive=Join-Path $library $rowIdentityPins.actor_name
  Assert-MIRLibraryFixtureArchive -Archive $archive -SourceDirectory $fixtureSourcesForRun[0]
  $engineIdentity=Get-MIRDirectLibraryStartupEngineIdentity -FactorioBin $engine -EngineDataDirectory $engineData
  $rows=@($selection.mods)
  $archiveHashes=Get-MIRDirectLibraryStartupArchiveHashes -LibraryDirectory $library -EngineDataDirectory $engineData -BaseRows $rows -MirArchive $null -ValidateDependencies
  Assert-MIRDirectLibraryStartupDeclaredInputs -ProfileDefinition $selection -EngineIdentity $engineIdentity -ArchiveHashes $archiveHashes -ErrorPrefix 'mir-library-row-identity'
}else{
  $preparationResult=Invoke-MultiplayerFixturePreparation -ArchiveLibrary $library -FactorioBin $engine -ProfilePath $profile -FixtureSources $fixtureSourcesForRun -ExpectedMIRArchiveSha256 $ExpectedMIRArchiveSha256 -FixtureCase $FixtureCase -PreparationRoot $preparation -RepoRoot $repo -StandaloneIdentityDiscovery:$StandaloneIdentityDiscovery -DiscoveryFixture $discoveryFixture -LibraryLock $LibraryLock @preparationStorageArguments
  $prepared=$preparationResult.prepared;$seed=[string]$preparationResult.seed;$discoveryInstall=$preparationResult.install
}
$record=[ordered]@{
  kind=$(if($StandaloneIdentityDiscovery){'MIR5StandaloneIdentityDiscoveryNativeResultV1'}else{switch($FixtureCase){'library-multiplayer'{'MIR5LibraryMultiplayerNativeResultV1'};'library-paired-browser'{'MIR5LibraryPairedBrowserNativeResultV1'};'library-row-identity-native'{'MIRLibraryRowIdentityNativeResultV1'};default{'MIR5ScriptedEffectsMultiplayerNativeResultV1'}}});case=$FixtureCase;status='started';source_head=$prepared.source_head
  engine=$prepared.engine;profile=$prepared.profile;fixtures=$prepared.fixtures;mir_archive=$prepared.mir_archive
  preparation=$prepared;session_expected_peak_memory_mib=$SessionExpectedPeakMemoryMiB;release_qualification=$false;visual_review=$false
  standalone_identity_discovery=if($StandaloneIdentityDiscovery){[ordered]@{fixture_source=$discoveryFixture.source;fixture_archive_sha256=[string]$selection.archive_sha256['mir-fixture-mir5-library-multiplayer_0.1.1.zip'];observer_source_revision=$discoveryObserver.source_revision;observer_source=$discoveryObserver.source;observer_canonical_source=$discoveryObserver.canonical_source;observer_archive_sha256=$discoveryObserver.sha256;observer_members=$discoveryObserver.members;observer_alternate_metadata=$discoveryObserver.alternate_metadata;environmental_only=$true}}else{$null}
  standalone_f210=if($standaloneF210){[ordered]@{library_source_revision=$(if($standaloneLibraryFixture.PSObject.Properties['source_revision']){[string]$standaloneLibraryFixture.source_revision}else{$null});fixture_source=$standaloneLibraryFixture.source;fixture_canonical_source=$standaloneLibraryFixture.canonical_source;fixture_members=$standaloneLibraryFixture.members;fixture_source_metadata=$standaloneLibraryFixture.source_metadata;fixture_excluded_canonical_members=$standaloneLibraryFixture.excluded_canonical_members;observer_source_revision=$standaloneObserver.source_revision;observer_source=$standaloneObserver.source;observer_canonical_source=$standaloneObserver.canonical_source;observer_archive_sha256=$standaloneObserver.sha256;observer_members=$standaloneObserver.members;observer_alternate_metadata=$standaloneObserver.alternate_metadata;api_consumer_source_revision=$apiConsumerSourceRevision;private_credit_checks=$privateCreditChecks;steam_identity=$false}}else{$null}
  harness_sha256=(Get-FileHash -LiteralPath $PSCommandPath -Algorithm SHA256).Hash
}
if($rowIdentity){
  $record.row_identity_binding=[ordered]@{
    seed_receipt_sha256=$rowIdentityPins.seed_result
    engine_sha256=$engineIdentity.sha256
    selected_archive_sha256=$archiveHashes
    session_controller_sha256=(Get-FileHash -LiteralPath (Join-Path $PSScriptRoot 'Invoke-MultiplayerSession.ps1')).Hash
    scenario_sha256=(Get-FileHash -LiteralPath (Join-Path $PSScriptRoot 'lib/validation/LibraryRowIdentityScenario.ps1')).Hash
    desktop_session_id=$RowIdentityInteractiveSessionId
  }
}
if($null-ne$linuxServerAllocatorBinding){$record.linux_server_allocator=$linuxServerAllocatorBinding}
if($useSessionStorage){$record.linux_write_storage=$resources.policy.linux_write_storage}
try {
  if($null-eq$resources){$resources=New-MIRNativeProbeResourceContext -RepoRoot $repo -OutputRoot (Join-Path $output 'session') -ExpectedPeakMemoryMiB $SessionExpectedPeakMemoryMiB -MaxNewOutputMiB 512 -UseExactOutputRoot}
  $layout=New-MultiplayerSessionLayout -Context $resources -EngineData $engineData -Target $target -StandaloneClientNames:$standaloneClientNames -SingleEnglish:$rowIdentity
  $serverWrite=$layout.server_write;$serverConfig=$layout.server_config;$serverSettings=$layout.server_settings;$serverPort=$layout.server_port;$rconPort=$layout.rcon_port;$rconPassword=$layout.rcon_password;$clients=@($layout.clients)
  $record.loopback_ports=[ordered]@{udp=$layout.udp_ports;rcon_tcp=$rconPort;selection='OS-assigned temporary loopback bindings, released before native start'}
  $pairedArm=if($FixtureCase -ceq 'library-paired-browser'){$target.paired_arm}else{$null}
  $hashes=@{};foreach($entry in $selection.archive_sha256.GetEnumerator()){$hashes[$entry.Key]=$entry.Value}
  $hashes[[IO.Path]::GetFileName([string]$prepared.mir_archive.path)]=$ExpectedMIRArchiveSha256.ToUpperInvariant()
  foreach($fixture in $prepared.fixtures){$hashes[[IO.Path]::GetFileName([string]$fixture.archive)]=$fixture.sha256}
  $activation=Start-MIRLibraryActivation -LibraryDirectory $library -EngineDataDirectory $engineData -ProfilePath $profile -ArchiveHashes $hashes -SettingsMode Defaults -LibraryLock $LibraryLock
  Add-MIRNativeProbeLibraryActivation -Context $resources -Activation $activation
  $workingSeed=$seed
  if($rowIdentity){
    $workingSeed=Join-Path $serverWrite 'saves/row-identity-seed-working.zip'
    [IO.File]::Copy($seed,$workingSeed,$false)
    Assert-Session ((Get-FileHash -LiteralPath $workingSeed).Hash -ceq $rowIdentityPins.seed) 'Library row identity working seed copy differs'
    $record.working_seed=$workingSeed
  }
  # Validate the entire fixed launch set before starting the governed tree.
  Assert-MIRLibraryLaunch -Activation $activation -FactorioBin $engine -WriteStoragePolicy $resources.policy -Arguments @('--config',$serverConfig,'--mod-directory',$library,'--disable-audio','--no-log-rotation','--start-server',$workingSeed,'--server-settings',$serverSettings,'--bind','127.0.0.1','--port',[string]$serverPort,'--rcon-bind',('127.0.0.1:'+ $rconPort),'--rcon-password',$rconPassword)
  $clientGraphics=@(if($FixtureCase-ceq'scripted-effects-multiplayer' -or $spaceAgeLibrary){'--force-graphics-preset';'low';'--video-memory-usage';'low'})
  foreach($client in $clients){Assert-MIRLibraryLaunch -Activation $activation -FactorioBin $engine -WriteStoragePolicy $resources.policy -Arguments (@('--config',$client.config,'--mod-directory',$library,'--disable-audio','--no-log-rotation','--window-size','1280x720','--mp-connect',('127.0.0.1:'+ $serverPort),'--port',[string]$client.port)+$clientGraphics)}
  $screenshots=@(
    if($FixtureCase-ceq'library-multiplayer' -and -not $StandaloneIdentityDiscovery){
      foreach($client in $clients){foreach($stage in @('availability','initial','settled','rejoin','restart')){Join-Path $client.write_data ('script-output/mir5-library-multiplayer/'+$stage+'-*.png')}}
    }elseif($FixtureCase-ceq'library-paired-browser'){
      foreach($client in $clients){foreach($stage in @('first-open','first-open-settled','search','refresh','reopen','reopen-settled')){Join-Path $client.write_data ('script-output/mir5-library-paired-browser/'+$stage+'-*.png')}}
    }
  )
  $spec=[ordered]@{case=$FixtureCase;engine=$engine;engine_sha256=$selection.engine.sha256;archive_library=$library;workroot=$resources.root;seed_save=$workingSeed;seed_sha256=$prepared.seed_sha256;server_config=$serverConfig;server_settings=$serverSettings;server_write_data=$serverWrite;port=$serverPort;clients=$clients;expected_screenshots=$screenshots;rcon_port=$rconPort;rcon_password=$rconPassword;loopback_rcon=$loopbackRconHelperIdentity}
  if($rowIdentity){$spec.row_identity_session_id=$RowIdentityInteractiveSessionId}
  if($StandaloneIdentityDiscovery){
    $spec.standalone_identity_discovery=$true
    $spec.identity_discovery=[ordered]@{engine_sha256=[string]$target.engine_sha256;mir_archive_sha256=[string]$target.mir_archive_sha256;observer_archive_sha256=[string]$target.observer_sha256;fixture_version='0.1.1';join_budget_seconds=180;environmental_only=$true}
  }
  if($FixtureCase -ceq 'library-multiplayer'){
    $spec.library_witness_target=[ordered]@{engine_sha256=[string]$target.engine_sha256;base=[string]$target.base;mir=[string]$target.mir}
    if($target.PSObject.Properties['api_client_consumers']){
      Assert-Session ($target.api_client_consumers -is [bool] -and $target.api_client_consumers) 'API client consumer target differs'
      $spec.api_client_consumers=$true
    }
    if($spaceAgeLibrary){$spec.space_age_library=$true}
    if($privateCreditChecks){$spec.private_credit_checks=$true}
    if($positivePrivateStateChecks){$spec.positive_private_state_checks=$true}
  }
  if($usesLinuxPrivateDisplays){
    # Pass the checked role roots and their freshly bound plans to the session.
    $spec.linux_private_displays=$linuxDisplayRuntime
  }
  if($null -ne $pairedArm){$spec.paired_arm=$pairedArm}
  if($null -ne $calibrationSource){
    $anchor=Join-Path $serverWrite 'calibration-restart-input.zip'
    [IO.File]::Copy($calibrationSource.FullName,$anchor,$false)
    Assert-Session ((Get-FileHash -LiteralPath $anchor).Hash -ceq $CalibrationRestartSha256) 'calibration restart copy differs'
    $spec.calibration_restart=@{path=$anchor;sha256=$CalibrationRestartSha256}
  }
  if($CollectProcessMemoryObservations){
    Assert-Session ($FixtureCase -cin @('library-multiplayer','library-paired-browser')) 'process memory observations require a named Library fixture'
    $spec.process_memory_observations=$true
  }
  if($CollectProcessLifetimePeaks){$spec.process_memory_lifetime_peaks=$true}
  if($null-ne$linuxServerAllocatorBinding){$spec.linux_server_allocator=$linuxServerAllocatorBinding}
  $specRoot=$resources.root
  if($useSessionStorage){
    $spec.linux_write_storage=[ordered]@{
      session_plan=(Resolve-Path -LiteralPath $LinuxSessionStoragePlanPath).Path;session_sha256=$LinuxSessionStoragePlanSha256
      preparation_plan=(Resolve-Path -LiteralPath $LinuxPreparationStoragePlanPath).Path;preparation_sha256=$LinuxPreparationStoragePlanSha256
    }
    $specRoot=$resources.control_root
    $null=[IO.Directory]::CreateDirectory($specRoot)
  }
  $specPath=Join-Path $specRoot 'session-spec.json'
  [IO.File]::WriteAllText($specPath,($spec|ConvertTo-Json -Depth 8),[Text.UTF8Encoding]::new($false))
  $record.session_spec_sha256=(Get-FileHash -LiteralPath $specPath).Hash
  $pwsh=(Get-Command pwsh -ErrorAction Stop).Source
  $sessionArguments=@('-NoLogo','-NoProfile','-File',(Join-Path $PSScriptRoot 'Invoke-MultiplayerSession.ps1'),'-SpecPath',$specPath)
  if($rowIdentity -or $useSessionStorage -or $null-ne$linuxServerAllocatorBinding){$sessionArguments+=@('-ExpectedSpecSha256',$record.session_spec_sha256)}
  # Every display leaf has a hard 900-second maximum.  The containing session
  # cannot outlive that bound on the Linux route, including its teardown.
  $processArguments=@{Context=$resources;FilePath=$pwsh;Arguments=$sessionArguments;TimeoutSeconds=$(if($StandaloneIdentityDiscovery){220}elseif($usesLinuxPrivateDisplays){900}else{1000})}
  if(-not $StandaloneIdentityDiscovery -and -not $standaloneF210){$processArguments.FactorioSteamIdentity=$true}
  $record.process=Invoke-MIRNativeProbeProcess @processArguments
  $session=Get-Content -LiteralPath (Join-Path $resources.root 'session.json') -Raw|ConvertFrom-Json
  Assert-Session ($session.status -ceq $(if($rowIdentity){'passed-private-library-row-identity-session'}elseif($StandaloneIdentityDiscovery){'passed-private-standalone-identity-discovery'}else{'passed-private-two-client-session'})) 'native client session did not pass'
  if($null-ne$linuxServerAllocatorBinding){
    Assert-Session ($null-ne$session.PSObject.Properties['linux_server_allocator']) 'allocated session receipt is absent'
    $actualAllocator=$session.linux_server_allocator
    Assert-Session ($actualAllocator.path-ceq$linuxServerAllocatorBinding.path-and$actualAllocator.sha256-ceq$linuxServerAllocatorBinding.sha256-and$actualAllocator.bytes-eq$linuxServerAllocatorBinding.bytes) 'allocated session receipt differs'
  }
  $record.session=$session
  $record.status=$(if($rowIdentity){'passed-private-library-row-identity-fixture'}elseif($StandaloneIdentityDiscovery){'passed-private-standalone-identity-discovery-fixture'}else{'passed-private-two-client-fixture'})
} catch {
  $failure=$_;$record.status='failed';$record.failure=$_.Exception.Message
  $record.resource_admission=$_.Exception.Data['mir441_resource_admission']
} finally {
  try {
    if($null -ne $activation -and -not $activation.closed){$record.library_control_restoration=Complete-MIRLibraryActivation -Activation $activation}
    if($null-ne$discoveryInstall){Remove-StandaloneIdentityFixtureArchive -Install $discoveryInstall}
    $record.input_save_byte_identical=(Get-FileHash -LiteralPath $seed).Hash -ceq $prepared.seed_sha256
    Assert-Session $record.input_save_byte_identical 'original disposable seed changed'
  } catch {if($null -eq $failure){$failure=$_;$record.status='failed';$record.failure=$_.Exception.Message}}
  if($null -ne $resources){$record.process_runs=@($resources.runs.ToArray());Write-MIRNativeProbeResult -Context $resources -Record $record}
  elseif($null -ne $record.resource_admission){
    # Admission precedes context allocation. Preserve only bounded refusal
    # facts here; the full preparation/session record can contain secrets.
    try{
      $refusal=[ordered]@{
        kind='MIR5MultiplayerAdmissionRefusalV1';status='refused-before-session';case=$record.case
        source_head=$record.source_head;harness_sha256=$record.harness_sha256;engine=$record.engine
        profile_sha256=$record.profile.sha256;mir_archive_sha256=$record.mir_archive.sha256
        failure=$record.failure;resource_admission=$record.resource_admission
        native_session_started=$false;release_qualification=$false
      }
      $bytes=[Text.UTF8Encoding]::new($false).GetBytes(($refusal|ConvertTo-Json -Depth 12 -Compress)+"`n")
      Assert-Session ($bytes.Length -le 64KB) 'admission receipt exceeds diagnostic reserve'
      $path=Join-Path $output 'session-admission-refusal.json'
      $stream=[IO.File]::Open($path,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
      try{$stream.Write($bytes,0,$bytes.Length)}finally{$stream.Dispose()}
    }catch{
      # A diagnostic failure must not overwrite the original admission error.
      if($null -ne $failure){$failure.Exception.Data['admission_receipt_failure']=$_.Exception.Message}
    }
  }
}
if($null -ne $failure){throw $failure}
[pscustomobject]$record
