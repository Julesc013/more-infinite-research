param([Parameter(Mandatory)][string]$PacketPath,[Parameter(Mandatory)][string]$ExpectedPacketSha256,[switch]$Plan)
# Adopted corrected r03 controller SHA256
# 19C38B1C6682A4A0B665F993FE8B289331558AC1399A382850CC3A26BEBAB7C4.
# Retain its direct-library lease and resource context; fork while absent.
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
function Sha([string]$Path) { (Get-FileHash -LiteralPath $Path).Hash }
function Assert-UniqueInputPin($Pins,$Consumed) {
    $count=0
    foreach ($pin in $Pins) {
        if ($pin.path -ceq $Consumed.path -and $pin.sha256 -ceq $Consumed.sha256) { $count++ }
    }
    if ($count -ne 1) { throw "A consumed input is not uniquely hash-pinned: $($Consumed.path)" }
}
if ((Sha $PacketPath) -cne $ExpectedPacketSha256) { throw 'Lifecycle packet differs.' }
$packet=Get-Content -LiteralPath $PacketPath -Raw | ConvertFrom-Json -AsHashtable
foreach ($pin in $packet.inputs) {
    if ((Sha $pin.path) -cne $pin.sha256) { throw "Input differs at $($pin.path)" }
}
if ($packet.archive.version -cne '5.0.21058' -or
    $packet.archive.sha256 -cne '15BE14DCF6BF19A123CC5A663E99D3AF1D8F5AAACD3CEB46A05CA92B8879C7E2' -or
    (Split-Path $packet.archive.path -Leaf) -cne 'more-infinite-research_5.0.21058.zip' -or
    $packet.current_engine.version -cne '2.1.25' -or
    $packet.current_engine.sha256 -cne '63787C3E163C6CB78BA3886C2ED27C4605A357A02D18822C547110E16EFF2544') {
    throw 'This absence lifecycle witness requires the exact stable F210 package and specified engine.'
}
$expectedMods=@{
    'planet-ferrum'=@('0.1.5','82272AA6A3161009C793B8CEA378860A571126E52C43417F431B81730A3910D4')
    'PlanetsLib'=@('2.4.0','68CF46F019A8F2CD21FE4B534129DF17D910E67FD2781DFDB7A94D129C04F618')
    'Return-Inserter'=@('1.0.0','B8DD1A212A768E717FB7259C8B2968FBA88D3B2D894D382E80567A5A6714B26F')
    'spider-launcher'=@('2.9.87','25E1235F77986E17E03DBFF7D73CB96F6DFE83223A0F98F5AD3E12BCE01FCA3D')
    'mir-fixture-cargo-prerequisite'=@('0.1.0','D3368D16AB86FBAFFD9FB6180A4AA8470CF2C75391669B5950E336D5019CEE94')
}
$selected=@($packet.providers)+@($packet.addons)+@($packet.fixture)
if ($packet.providers.Count -ne 2 -or $packet.addons.Count -ne 2 -or $selected.Count -ne $expectedMods.Count -or
    $packet.providers.name -cnotcontains 'planet-ferrum' -or $packet.providers.name -cnotcontains 'PlanetsLib') {
    throw 'The exact provider/add-on selection differs.'
}
$seen=@{}
foreach ($mod in $selected) {
    $expected=$expectedMods[$mod.name]
    if ($expectedMods.Keys -cnotcontains $mod.name -or -not $expected -or $seen.ContainsKey($mod.name) -or
        $mod.version -cne $expected[0] -or $mod.sha256 -cne $expected[1]) {
        throw 'A pinned provider/add-on/fixture differs.'
    }
    $seen[$mod.name]=$true
}
if ($packet.server.sha256 -cne '8DEA06FA06020F14121F7A66CFD775DF0CEEC627DB394121C36B423A1655D2A0' -or
    $packet.protected_original_sha256 -cne '1037041A262321A30E698AD441AD51E724E2CA9117AA7F54D3B96E049C8D75A6') {
    throw 'The exact protected source or original server controls differ.'
}
if ((Get-Content -LiteralPath $packet.server.path -Raw | ConvertFrom-Json -AsHashtable).auto_pause -ne $false) {
    throw 'Exact unattended server must run without connected players.'
}
$seedPins=@(@{path=$packet.protected_original;sha256=$packet.protected_original_sha256},
    @{path=$packet.predecessor;sha256=$packet.predecessor_sha256},$packet.actor,$packet.seed_provenance)
foreach ($consumed in @($packet.archive,$packet.current_engine,$packet.fixture,$packet.server) + @($packet.providers) + @($packet.addons) + $seedPins) {
    Assert-UniqueInputPin $packet.inputs $consumed
}
$provenance=Get-Content -LiteralPath $packet.seed_provenance.path -Raw | ConvertFrom-Json -AsHashtable
if ($provenance.kind -cne 'MIRFerrumAbsenceActorSeedV1' -or
    $provenance.source_sha256 -cne '93E8E7ACA2CC0D3EC74F7BE300DA67D9F65CED4222DD4DC9C4CF9977EBA0DB0B' -or
    $provenance.source_member_sha256 -cne '3E20098B7A25A0D0761C35E27C61788496E9430CC74B34501392E22F99003371' -or
    $provenance.unchanged_members -ne 55 -or $provenance.output -cne $packet.predecessor -or
    $provenance.actor -cne $packet.actor.path -or
    $provenance.output_sha256 -cne $packet.predecessor_sha256 -or $provenance.actor_sha256 -cne $packet.actor.sha256 -or
    $provenance.member -cne 'provider-outgoing/control.lua') { throw 'The reviewed actor-only seed derivation differs.' }
Assert-UniqueInputPin $packet.inputs @{path=$provenance.source;sha256=$provenance.source_sha256}
$actions=@('untouched','merge','reset')
$absentModes=@('removal','absence-action','absence-cold')
if ($Plan) {
    $rows=@(@{name='preparation';mode='preparation';provider=$true},@{name='removal';mode='removal';provider=$false})
    foreach ($action in $actions) {
        $rows+=@(@{name="absence-$action";mode='absence-action';provider=$false;action=$action},
            @{name="absence-$action-cold";mode='absence-cold';provider=$false},
            @{name="return-$action";mode='return';provider=$true;action=$action},
            @{name="return-$action-cold1";mode='return-cold';provider=$true},
            @{name="return-$action-cold2";mode='return-cold';provider=$true})
    }
    [pscustomobject]@{kind='MIRWorkerProviderAbsenceForceLifecyclePlanV1';packet_sha256=$ExpectedPacketSha256;
        archive_sha256=$packet.archive.sha256;engine_sha256=$packet.current_engine.sha256;stages=$rows;
        native_execution=$false;provider_removal_source='one immutable actually paid save'} | ConvertTo-Json -Depth 5
    return
}
if ($env:MIR_NATIVE_USE_HOST_MEMORY -cne '1') { throw 'Expected host-managed native memory.' }
. (Join-Path $packet.runner 'tools/lib/validation/DirectLibraryStartupMeasurement.ps1')
. (Join-Path $packet.runner 'tools/lib/validation/LoopbackRcon.ps1')

function Write-Json([string]$Path,$Value) {
    $stream=[IO.File]::Open($Path,'CreateNew','Write','None')
    try { $stream.Write([Text.Encoding]::UTF8.GetBytes(($Value | ConvertTo-Json -Depth 24))) }
    finally { $stream.Dispose() }
}
function Read-LiveLog([string]$Path) {
    if (-not (Test-Path -LiteralPath $Path)) { return '' }
    $file=[IO.File]::Open($Path,'Open','Read','ReadWrite')
    try {
        $reader=[IO.StreamReader]::new($file)
        try { return $reader.ReadToEnd() } finally { $reader.Dispose() }
    } finally { $file.Dispose() }
}
function Test-RecoveryLog([string]$Log, [string]$Expected, [int]$After = 0) {
    if ($After -lt 0 -or $After -gt $Log.Length) { throw 'Native log rewound after the recovery command.' }
    $record = [regex]::Match($Log.Substring($After), '\[MIR worker recovery\] ([^\r\n]+)\r?\n')
    if (-not $record.Success) { return $false }
    $actual = $record.Groups[1].Value
    if (-not $actual.Contains($Expected, [StringComparison]::Ordinal)) {
        throw "Expected recovery log '$Expected'; observed '$actual'."
    }
    return $true
}

function Order-FrameValue($Value) {
    if ($Value -is [System.Collections.IDictionary]) {
        $keys=[string[]]@($Value.Keys)
        [Array]::Sort($keys,[StringComparer]::Ordinal)
        $ordered=[ordered]@{}
        foreach ($key in $keys) { $ordered[$key]=Order-FrameValue $Value[$key] }
        return ,$ordered
    }
    if ($Value -is [System.Collections.IList]) {
        $rows=@()
        foreach ($row in $Value) { $rows+=,(Order-FrameValue $row) }
        return ,$rows
    }
    return ,$Value
}
function Frame-Key($Frame) {
    ConvertTo-Json -InputObject (Order-FrameValue $Frame) -Depth 24 -Compress
}

function Assert-AbsenceReady($Frame) {
    $current = $Frame.current
    $parked = $Frame.parked
    $physical = 'physical-projectile-damage-1'
    if ($Frame.action -ne $false -or $current.bonus -ne 6 -or $parked.bonus -ne 5 -or
        $current.name -cne 'mir-paid-current' -or $parked.name -cne 'mir-paid-parked' -or
        $current.index -eq $parked.index -or $current.lab_unit -ne 6 -or $parked.lab_unit -ne 7 -or
        $current.current -cne $physical -or $parked.current -cne $physical -or
        ($current.queue -join '/') -cne $physical -or ($parked.queue -join '/') -cne $physical -or
        ($current.queue_levels -join '/') -cne '1' -or ($parked.queue_levels -join '/') -cne '1' -or
        $current.progress -ne 0 -or $parked.progress -ne 0 -or
        $current.owner.level -ne 7 -or $current.owner.price -ne 2278 -or $current.owner.saved -ne 0 -or
        $parked.owner.level -ne 5 -or $parked.owner.price -ne 1012 -or
        $parked.owner.saved -ne 0.23000439174322565 -or
        $current.credit.level -ne 4 -or $parked.credit.level -ne 5 -or
        $current.credit.enabled -or $parked.credit.enabled -or
        $current.tier5 -ne $false -or $parked.tier6 -ne $false -or
        $current.lab_active -or $parked.lab_active) {
        throw 'The independently expected detached paid work and unrelated head were not observed during absence.'
    }
}

function Assert-SameMembers($Expected, $Observed, [string[]]$Members, [string]$Where) {
    foreach ($member in $Members) {
        if ((Frame-Key $Expected[$member]) -cne (Frame-Key $Observed[$member])) {
            throw "$Where changed $member."
        }
    }
}

function Assert-AbsenceAction([string]$Action, $Ready, $Before, $After) {
    if ($Before.action -cne $Action -or $After.action -cne $Action) { throw 'Absence action identity differs.' }
    Assert-SameMembers $Ready $Before @('current','parked','secondary_lab') 'Before explicit force action'
    Assert-SameMembers $Before $After @('current') "Native destination during $Action"
    if ($Action -ceq 'untouched') {
        Assert-SameMembers $Before $After @('parked','secondary_lab') 'Untouched absence control'
    }
    if ($Action -ceq 'merge' -and ($After.action -cne 'merge' -or $After.parked -ne $false)) {
        throw 'The merged source force is still visible during absence.'
    }
    if ($Action -ceq 'merge' -and ($After.secondary_lab.lab_unit -ne 7 -or
        $After.secondary_lab.lab_force_name -cne $After.current.name -or
        $After.secondary_lab.lab_force_index -ne $After.current.index -or
        (Frame-Key $Before.secondary_lab.packs) -cne (Frame-Key $After.secondary_lab.packs))) {
        throw 'The native merge did not retain the source lab inventory under the destination identity.'
    }
    if ($Action -ceq 'reset' -and ($After.action -cne 'reset' -or $After.parked -eq $false -or
        $After.parked.index -ne $Before.parked.index -or $After.parked.name -cne $Before.parked.name -or
        $After.parked.bonus -ne 0 -or $After.parked.queue.Count -ne 0 -or $After.parked.queue_levels.Count -ne 0 -or $After.parked.current -ne $false -or
        $After.parked.progress -ne 0 -or $After.parked.owner.level -ne 4 -or $After.parked.owner.saved -ne 0 -or
        $After.parked.credit.level -ne 4 -or $After.parked.credit.enabled -or
        $After.parked.credit.researched -or $After.parked.credit.saved -ne 0)) {
        throw 'The actual reset did not clear the old native provider credit and paid research during absence.'
    }
    if ($Action -ceq 'reset' -and ($After.secondary_lab.lab_unit -ne 7 -or
        $After.secondary_lab.lab_force_index -ne $After.parked.index -or
        (Frame-Key $Before.secondary_lab.packs) -cne (Frame-Key $After.secondary_lab.packs))) {
        throw 'The native force reset changed the unrelated lab identity or inventory.'
    }
}

function Assert-Returned([string]$Action, $Frame, $Absent) {
    $current=$Frame.current
    $parked=$Frame.parked
    $physical='physical-projectile-damage-1'
    if ($Frame.action -cne $Action -or $current.bonus -ne 6 -or $current.private.level -ne 7 -or
        $current.private.saved -ne 0 -or $current.private.price -ne 2278 -or
        $current.credit.level -ne 4 -or $current.credit.enabled -or -not $current.head.researched -or
        $current.tier5.level -ne 5 -or $current.tier5.researched -or
        $current.tier5.saved -ne 0.1875 -or $current.tier5.price -ne 1012 -or
        $current.current -cne $physical -or $current.progress -ne 0 -or
        ($current.queue -join '/') -cne "$physical/worker-robots-storage-5/worker-robots-storage-6" -or
        ($current.queue_levels -join '/') -cne '1/5/6' -or
        $current.tier6.level -ne 6 -or $current.tier6.price -ne 1518 -or $current.tier6.saved -ne 0) {
        throw "The $Action return did not preserve the independent destination's original paid terms and ordered queue."
    }
    Assert-SameMembers $Absent.current $current @('physical') 'Unrelated destination research across provider return'
    if ($Action -cne 'merge') {
        Assert-SameMembers $Absent.parked $parked @('physical') 'Unrelated source research across provider return'
    }
    if ($Action -ceq 'merge' -and $parked -ne $false) { throw 'Restoration resurrected the destroyed source.' }
    if ($Action -ceq 'reset' -and ($parked -eq $false -or $parked.bonus -ne 0 -or
        $parked.queue.Count -ne 0 -or $parked.queue_levels.Count -ne 0 -or $parked.current -ne $false -or $parked.progress -ne 0 -or
        $parked.private.saved -ne 0 -or $parked.credit.level -ne 4 -or $parked.credit.enabled -or
        $parked.tier5.researched -or $parked.tier5.saved -ne 0 -or
        $parked.tier6.researched -or $parked.tier6.saved -ne 0)) {
        throw 'Provider restoration resurrected the explicitly reset source rights.'
    }
    if ($Action -ceq 'untouched' -and ($parked.bonus -ne 5 -or $parked.private.level -ne 5 -or
        $parked.private.saved -ne 0.23000439174322565 -or $parked.private.price -ne 1012 -or
        $parked.credit.level -ne 4 -or $parked.credit.enabled -or -not $parked.tier5.researched -or
        $parked.tier6.saved -ne 0.3125 -or $parked.tier6.price -ne 1518 -or
        $parked.gate -or $parked.tier6.enabled -or ($parked.queue -join '/') -cne $physical -or
        ($parked.queue_levels -join '/') -cne '1')) {
        throw 'The untouched positive control did not retain its parked old work and prerequisite.'
    }
}

function Assert-Resumed($Returned,$Resumed) {
    Assert-SameMembers $Returned $Resumed @('current') 'Untouched source resume'
    if ($Resumed.action -cne 'untouched' -or $Resumed.parked.bonus -ne 5 -or
        ($Resumed.parked.queue -join '/') -cne 'physical-projectile-damage-1/worker-robots-storage-6' -or
        ($Resumed.parked.queue_levels -join '/') -cne '1/6' -or
        -not $Resumed.parked.gate -or -not $Resumed.parked.tier6.enabled -or
        $Resumed.parked.tier6.saved -ne 0.3125 -or $Resumed.parked.tier6.price -ne 1518 -or
        $Resumed.parked.private.saved -ne 0.23000439174322565) {
        throw 'The untouched control could not resume its exact old paid work behind the native head.'
    }
}

function Assert-Payment([string]$Action, $Started, $Closed, $Unchanged) {
    if ($Started.action -cne $Action -or $Closed.action -cne $Action -or
        $Started.current.current -cne 'worker-robots-storage-5' -or $Started.current.progress -ne 0.1875 -or
        $Started.current.tier5.price -ne 1012 -or $Started.current.bonus -ne 6 -or
        ($Started.current.queue -join '/') -cne 'worker-robots-storage-5/worker-robots-storage-6' -or
        ($Started.current.queue_levels -join '/') -cne '5/6' -or
        -not $Closed.current.physical.researched -or -not $Closed.current.tier5.researched -or
        $Closed.current.bonus -ne 7 -or $Closed.current.credit.level -ne 4 -or $Closed.current.credit.enabled -or
        $Closed.current.current -cne 'worker-robots-storage-6' -or $Closed.current.progress -ne 0 -or
        ($Closed.current.queue -join '/') -cne 'worker-robots-storage-6' -or ($Closed.current.queue_levels -join '/') -cne '6' -or
        $Closed.current.tier6.level -ne 6 -or $Closed.current.tier6.price -ne 1518 -or
        $Closed.current.tier6.researched -or $Closed.current.tier6.saved -ne 0 -or
        $Closed.current.lab_speed -ne $Unchanged.current.lab_speed) {
        throw 'Ordinary native research did not pay the original destination remainder exactly once.'
    }
    $packs=@('automation-science-pack','logistic-science-pack','chemical-science-pack','production-science-pack','utility-science-pack','ferrum-robotics-science-pack')
    if ($Closed.spent.Count -ne $packs.Count) { throw 'The native provider payment pack set differs.' }
    foreach ($pack in $packs) {
        if (-not $Closed.spent.Contains($pack) -or [math]::Abs($Closed.spent[$pack]-823) -gt 1.05) {
            throw "The original provider remainder debit differs for $pack."
        }
    }
    Assert-SameMembers $Unchanged $Closed @('parked','secondary_lab') 'Unrelated source during destination payment'
    if ($Closed.current.lab_active -or -not $Closed.current.lab_disabled_by_script) {
        throw 'The destination lab continued beyond the captured payment.'
    }
}

function Invoke-Stage([string]$Name,[string]$Mode,$Engine,$Archive,[string]$InputSave,[string]$SaveFile,[string]$Marker,[string]$Action='') {
    if ($Mode -cnotin @('preparation','removal','absence-action','absence-cold','return','return-cold') -or
        ($Mode -cin @('absence-action','return') -and $Action -cnotin @('untouched','reset','merge'))) {
        throw 'Unsupported fixture stage or action.'
    }
    $inputSha=Sha $InputSave
    $data=Join-Path $packet.results $Name
    $null=[IO.Directory]::CreateDirectory((Join-Path $data 'saves'))
    $nativeLog=Join-Path $data 'factorio-current.log'
    $config=Join-Path $data 'config.ini'
    $profile=Join-Path $packet.scratch "$Name-profile.json"
    $outputSave=if($SaveFile) { Join-Path $data "saves/$SaveFile" } else { '' }
    $mods=@('base','elevated-rails','quality','recycler','space-age' | ForEach-Object {
        @{name=$_;version=$Engine.version;enabled=$true}
    })
    $mods+=@{name='more-infinite-research';version=$Archive.version;enabled=$true}
    $archiveName=Split-Path $Archive.path -Leaf
    $archives=[ordered]@{$archiveName=$Archive.sha256}
    $addons=@($packet.addons)+@($packet.fixture)
    if ($Mode -cnotin $absentModes) { $addons+=@($packet.providers) }
    $temporaryArchives=@($Archive,$packet.fixture)
    foreach ($addon in $addons) {
        $mods+=@{name=$addon.name;version=$addon.version;enabled=$true}
        $archives[(Split-Path $addon.path -Leaf)]=$addon.sha256
    }
    Write-Json $profile @{schema=1;target='f210';settings_mode='Defaults';mods=$mods;archive_sha256=$archives}
    New-MIRDirectLibraryStartupConfig -Path $config -EngineDataDirectory $Engine.data -WriteDataDirectory $data
    $temporary=[Collections.Generic.List[object]]::new()
    $activation=$null
    $failure=$null
    try {
        foreach ($input in $temporaryArchives) {
            $staged=Join-Path $packet.library (Split-Path $input.path -Leaf)
            if (Test-Path -LiteralPath $staged) { throw 'The owned test archive path is in use.' }
            $copy=$staged + '.mir-provider-absence-' + [guid]::NewGuid().ToString('N')
            try {
                [IO.File]::Copy($input.path,$copy,$false)
                if ((Sha $copy) -cne $input.sha256) { throw 'Staged diagnostic archive differs.' }
                $identity=Get-MIRImmutableInputFileIdentity $copy
                [IO.File]::Move($copy,$staged,$false)
                $temporary.Add(@{path=$staged;sha256=$input.sha256;identity=$identity})
            } finally {
                if (Test-Path -LiteralPath $copy) { [IO.File]::Delete($copy) }
            }
        }
        $activation=Start-MIRLibraryActivation -LibraryDirectory $packet.library -EngineDataDirectory $Engine.data -ProfilePath $profile -ArchiveHashes $archives -LibraryLock $lock
        Add-MIRNativeProbeLibraryActivation -Context $context -Activation $activation
        $argv=@('--config',$config,'--mod-directory',$packet.library,'--no-log-rotation')

        $needsCommands = $Mode -cin @('preparation','absence-action','return')
        $admin = @{}
        $socket=[Net.Sockets.UdpClient]::new([Net.IPEndPoint]::new([Net.IPAddress]::Loopback,0))
        try { $port=$socket.Client.LocalEndPoint.Port } finally { $socket.Dispose() }
        $argv+=@('--bind','127.0.0.1','--port',[string]$port,'--server-settings',$packet.server.path,'--start-server',$InputSave)
        if ($needsCommands) {
            $listener=[Net.Sockets.TcpListener]::new([Net.IPEndPoint]::new([Net.IPAddress]::Loopback,0))
            try { $listener.Start(); $rconPort=$listener.LocalEndpoint.Port } finally { $listener.Stop() }
            $password=[guid]::NewGuid().ToString('N')
            $argv+=@('--rcon-bind',"127.0.0.1:$rconPort",'--rcon-password',$password)
        }
        $invoke=@{Context=$context;FilePath=$Engine.path;Arguments=$argv;TimeoutSeconds=160}
        $markerText='"phase":"' + $Marker + '"'
        $saveCommand = if ($SaveFile) { '/save ' + [IO.Path]::GetFileNameWithoutExtension($SaveFile) } else { '' }
        $expectedRecovery = switch -CaseSensitive ($Mode) {
            'preparation' { 'Recorded provider research in this paused copy' }
            'return' { if ($Action -ceq 'untouched') { 'Restored the parked provider research queue.' } else { '' } }
            default { '' }
        }
        $invoke.CompletionPredicate = {
            $log = Read-LiveLog $nativeLog
            if ($Mode -ceq 'preparation' -and -not $admin.Contains('prepare') -and $log.Contains($markerText)) {
                $admin.recoveryOffset = $log.Length
                $admin.prepare = Invoke-MIRLoopbackRconCommands -Port $rconPort -Password $password -Commands @(
                    '/mir-worker-storage-recovery prepare-removal', $saveCommand)
                Write-Json (Join-Path $data 'preparation-commands.json') $admin.prepare
            }
            if ($Mode -ceq 'absence-action' -and -not $admin.Contains('action') -and $log.Contains('"phase":"ready"')) {
                $admin.action = Invoke-MIRLoopbackRconCommands -Port $rconPort -Password $password -Commands @(
                    "/mir-test-provider-absence-lifecycle $Action")
                Write-Json (Join-Path $data 'action-commands.json') $admin.action
            }
            if ($Mode -ceq 'absence-action' -and $admin.Contains('action') -and
                $log.Contains($markerText) -and -not $admin.Contains('save')) {
                $admin.save = Invoke-MIRLoopbackRconCommands -Port $rconPort -Password $password -Commands @($saveCommand)
                Write-Json (Join-Path $data 'save-command.json') $admin.save
            }
            if ($Mode -ceq 'return' -and $Action -ceq 'untouched' -and -not $admin.Contains('resume') -and
                $log.Contains('"phase":"returned"')) {
                $admin.recoveryOffset = $log.Length
                $admin.resume = Invoke-MIRLoopbackRconCommands -Port $rconPort -Password $password -Commands @(
                    '/mir-test-provider-absence-lifecycle resume-untouched','/mir-worker-storage-recovery resume mir-paid-parked')
                Write-Json (Join-Path $data 'resume-commands.json') $admin.resume
            }
            $recoveryVerified = -not $expectedRecovery -or ($admin.Contains('recoveryOffset') -and (Test-RecoveryLog $log $expectedRecovery $admin.recoveryOffset))
            if ($Mode -ceq 'return' -and -not $admin.Contains('pay') -and $recoveryVerified -and
                $log.Contains('"phase":"returned"') -and ($Action -cne 'untouched' -or $log.Contains('"phase":"resumed"'))) {
                $admin.pay = Invoke-MIRLoopbackRconCommands -Port $rconPort -Password $password -Commands @(
                    '/mir-test-provider-absence-lifecycle pay')
                Write-Json (Join-Path $data 'payment-command.json') $admin.pay
            }
            $log.Contains($markerText) -and $recoveryVerified -and
                (-not $outputSave -or ((Test-Path -LiteralPath $outputSave) -and $log.Contains('Saving finished')))
        }
        Assert-MIRLibraryLaunch -Activation $activation -FactorioBin $Engine.path -Arguments $argv -WriteStoragePolicy $context.policy
        try { $null=Invoke-MIRNativeProbeFactorioProcess @invoke } catch { $failure=$_.Exception.Message }
    } finally {
        if ($null -ne $activation) {
            $restored=Complete-MIRLibraryActivation -Activation $activation
            if ($restored.status -cne 'restored-direct-library-controls') { throw 'Library restoration failed.' }
        }
        foreach ($item in $temporary) {
            if ((Sha $item.path) -cne $item.sha256 -or (Get-MIRImmutableInputFileIdentity $item.path) -cne $item.identity) {
                throw 'The diagnostic archive changed. Preserve it for recovery.'
            }
            [IO.File]::Delete($item.path)
        }
    }
    if ((Sha $InputSave) -cne $inputSha) { throw 'Protected input save changed.' }
    if (-not (Test-Path -LiteralPath $nativeLog)) { throw "Missing $Name native log. $failure" }
    $log=[IO.File]::ReadAllText($nativeLog)
    $frames=[ordered]@{}
    if ($failure) { throw "$Name native process failed. $failure See $nativeLog" }
    foreach ($match in [regex]::Matches($log,'\[mir-provider-(?:(?:return|removal)-native|absence-lifecycle)\] (\{[^\r\n]+\})')) {
        $frame=$match.Groups[1].Value | ConvertFrom-Json -AsHashtable
        if ($frames.Contains($frame.phase) -or $frame.mods.Count -ne $mods.Count) { throw "$Name observation identity differs." }
        foreach ($mod in $mods) {
            if ($frame.mods[$mod.name] -cne $mod.version) { throw "Unexpected loaded mod $($mod.name) in $Name" }
        }
        $frames[$frame.phase]=$frame
    }
    if ($Marker -and -not $frames.Contains($Marker)) { throw "$Name lacks its $Marker frame. $nativeLog" }
    Write-Json (Join-Path $data 'observed.json') $frames
    if ($outputSave) {
        & /usr/bin/python3 -B -c 'import sys, zipfile; assert zipfile.ZipFile(sys.argv[1]).testzip() is None' $outputSave
        if ($LASTEXITCODE) { throw "$Name saved archive integrity failed." }
    }
    return @{name=$Name;frames=$frames;log_sha256=(Sha $nativeLog);input_sha256=$inputSha;
        save=$outputSave;save_sha256=if($outputSave){Sha $outputSave}else{$null};restored=$true}
}

$result=[ordered]@{kind='MIRWorkerProviderAbsenceForceLifecycleNativeV1';status='failed';packet_sha256=$ExpectedPacketSha256;archive_sha256=$packet.archive.sha256;engine_sha256=$packet.current_engine.sha256;stages=@();restored=$false}
$lock=$null
$savedControls=$null
try {
    Assert-MIRLibraryIdle -WaitMilliseconds 0
    $context=New-MIRNativeProbeResourceContext -RepoRoot $packet.runner -OutputRoot $packet.scratch -UseExactOutputRoot `
      -ExpectedPeakMemoryMiB 4096 -MaxNewOutputMiB 128 -LinuxStoragePlanPath $packet.storage.path `
      -LinuxStoragePlanSha256 $packet.storage.sha256 -LibraryRoot $packet.library
    if ($context.root -cne $packet.results) { throw 'Native write destination differs.' }
    $null=[IO.Directory]::CreateDirectory($packet.scratch)
    $journal=Join-Path $packet.library '.mir-active-profile.json'
    $lockPath=Join-Path $packet.library '.mir-library.lock'
    Assert-MIRLibraryPath $packet.library
    if (Test-Path -LiteralPath $lockPath) { Assert-MIRLibraryPath $lockPath }
    $lock=[IO.File]::Open($lockPath,'OpenOrCreate','ReadWrite','None')
    if (Test-Path -LiteralPath $journal) { throw 'An earlier library activation requires custody.' }
    $savedControls=@{}
    foreach ($name in @('mod-list.json','mod-settings.dat','mod-settings.json')) {
        $savedControls[$name]=Read-MIRLibraryControl (Join-Path $packet.library $name)
    }

    $archive=$packet.archive
    $engine=$packet.current_engine
    $prepared=Invoke-Stage 'preparation' 'preparation' $engine $archive $packet.predecessor 'provider-checkpoint.zip' 'prepare-ready'
    $result.stages += ,$prepared
    $removed=Invoke-Stage 'removal' 'removal' $engine $archive $prepared.save 'provider-removal-successor.zip' 'closed'
    $result.stages += ,$removed
    $before,$after=$removed.frames.restored,$removed.frames.closed
    if ($before.current.level -ne 6 -or $after.current.level -ne 7 -or $after.current.bonus -ne 6 -or
        $after.parked.bonus -ne 5 -or $after.credits['mir-paid-current'] -ne 4 -or $after.credits['mir-paid-parked'] -ne 5) {
        throw 'Provider removal did not retain the independently expected earned effect and ordinary cargo.'
    }
    foreach ($pack in $before.current.packs.Keys) {
        $spent=$before.current.packs[$pack]+$after.supplied[$pack]-$after.current.packs[$pack]
        if ([math]::Abs($spent-1518) -gt 1.05) { throw "Original ordinary payment price differs for $pack." }
    }

    # Each action forks the same immutable, actually paid provider-absent save.
    # A refusal or native discrepancy stops the batch; never return a failed copy.
    foreach ($action in $actions) {
        $changed=Invoke-Stage "absence-$action" 'absence-action' $engine $archive $removed.save 'provider-absence-successor.zip' 'after' $action
        $result.stages += ,$changed
        Assert-AbsenceReady $changed.frames.ready
        Assert-AbsenceAction $action $changed.frames.ready $changed.frames.before $changed.frames.after
        $coldAbsent=Invoke-Stage "absence-$action-cold" 'absence-cold' $engine $archive $changed.save '' 'cold-absence'
        $result.stages += ,$coldAbsent
        Assert-SameMembers $changed.frames.after $coldAbsent.frames['cold-absence'] @('current','parked','secondary_lab','action') "Absent $action cold load"

        $returned=Invoke-Stage "return-$action" 'return' $engine $archive $changed.save 'provider-return-successor.zip' 'closed' $action
        $result.stages += ,$returned
        Assert-Returned $action $returned.frames.returned $changed.frames.after
        if ($returned.frames.returned.current.index -ne $changed.frames.after.current.index -or
            ($action -cne 'merge' -and $returned.frames.returned.parked.index -ne $changed.frames.after.parked.index)) {
            throw 'Provider restoration changed the live force identity.'
        }
        $prePayment=$returned.frames.returned
        if ($action -ceq 'untouched') {
            Assert-Resumed $returned.frames.returned $returned.frames.resumed
            $prePayment=$returned.frames.resumed
        }
        Assert-Payment $action $returned.frames.started $returned.frames.closed $prePayment
        foreach ($cold in 1,2) {
            $reopened=Invoke-Stage "return-$action-cold$cold" 'return-cold' $engine $archive $returned.save '' 'cold'
            $result.stages += ,$reopened
            Assert-SameMembers $returned.frames.closed $reopened.frames.cold @('current','parked','secondary_lab','action','spent','supplied') "Returned $action cold $cold"
        }
    }
    $result.protected_input_sha256=Sha $packet.protected_original
    $result.diagnostic_save_sha256=Sha $packet.predecessor
    $result.status='passed'
} catch {
    $result.error=$_.Exception.Message
} finally {
    try {
        if ($null -ne $savedControls) {
            if (Test-Path -LiteralPath $journal) { throw 'An active restoration journal remains.' }
            foreach ($name in $savedControls.Keys) {
                $actual=Read-MIRLibraryControl (Join-Path $packet.library $name)
                if ($actual.exists -ne $savedControls[$name].exists -or $actual.sha256 -cne $savedControls[$name].sha256) {
                    throw "The shared library control differs: $name"
                }
            }
            foreach ($input in @($packet.archive,$packet.fixture)) {
                if (Test-Path -LiteralPath (Join-Path $packet.library (Split-Path $input.path -Leaf))) {
                    throw 'A temporary diagnostic archive remains.'
                }
            }
            foreach ($pin in $packet.inputs) {
                if ((Sha $pin.path) -cne $pin.sha256) { throw "A protected input changed: $($pin.path)" }
            }
            $result.restored=$true
        }
    } catch {
        $result.cleanup_error=$_.Exception.Message
        $result.status='failed'
    } finally {
        if ($null -ne $lock) { $lock.Dispose() }
    }
    Write-Json $packet.result_path $result
}
if ($result.status -cne 'passed' -or -not $result.restored) { exit 1 }
exit 0
