---
title: "Wooden board paid research round trip"
status: current
applies_to: "Combined Bob and Angel on Factorio 2.1.23 with MIR 5.0.21067"
audience: developer
doc_type: test-fixture
owner: mir-maintainers
---

# Wooden board paid research round trip

Use the same exact MIR player ZIP, Factorio binary and game data, full Bob and Angel mod closure and default startup settings in all three phases. The actor uses the candidate's normal technology and never writes a paid fraction or completion level. Its fixture packages differ only in the actor version. The actor is an exact dependency consumer of MIR, so the hold applies its recipe cap after MIR has published its technology. Run Base or Space Age independently using the corresponding exact admitted closure. Use fresh disposable maps.

| Phase and actor | Independent witness |
| --- | --- |
| Source 0.1.0 | On two forces, make ten copper plates in five ordinary furnace crafts to earn Electronics. Buy Wooden board level 1 in 20 unmodified labs with 200 automation and 200 logistic packs per force. Spend 40 units on the active force and 20 on the other force toward the next 400-unit bill. Leave the first active at 0.10 with landfill then military behind it, and park the other at 0.05 by replacing its queue with those same two followers. A separate foreign force has the board explicitly disabled before any withholding. |
| Hold 0.2.0 | Change only the final Wooden board recipe productivity cap to zero. The MIR board keeps its native identity, infinite maximum, +2-point effect, earned level and 400-unit bill. Neither force can buy it. The 0.10 active payment parks and the other 0.05 remains parked. Both unaffected queues are now landfill then military and their progress is zero. Observe the held recipe bonus alongside cap zero. The foreign flag remains disabled. |
| Return 0.3.0 | Remove the late change. Both previously available forces reopen, with the same parked fractions and untouched successor queues. Queue the affected board at the head on the active force and require the real 0.10 to resume. Pay exactly 360 units per pack in labs and observe the second ordinary finish, next 600-unit bill and +4 points. The other force keeps its 0.05 payment and +2 points, with the separate foreign force still disabled. |

The actor checks stopped machines and labs, native creator and effect identities, pack debit, active and detached fractions, queue order, and per-force bonus. Each phase emits one initial result and has two read-only cold reloads compared with that saved phase. Source to hold tests a late ineffective offer and return checks usable payment again. Removing Bob Electronics, switching to a partial profile, recovering an absent recipe ID, other engines and graphical or performance acceptance are separate scenarios.

## Prepare exact launch inputs

Use the [governed runner procedure](../../../docs/development.md#test-selection) and an admitted fresh output directory. Supply the full commit containing this fixture, the verified combined Defaults profile from the prior native manufacturing preparation, and the exact candidate archive. The profile may contain the earlier paid-board observer. The preparation replaces that actor only, preserves other selected dependency hashes, and rebinds MIR to the exact supplied archive.

```powershell
$fixture = 'tests/fixtures/bob-electronics-paid-roundtrip-native'
$planHead = python -B "$fixture/prepare.py" --revision $fixtureCommit `
  --profile $combinedProfile --profile-sha256 $verifiedProfileSha `
  --mir $mirArchive --mir-sha256 $verifiedMirSha --output $freshPlanRoot | ConvertFrom-Json
if ((Get-FileHash -LiteralPath $planHead.plan -Algorithm SHA256).Hash -cne $planHead.sha256) {
  throw 'Prepared round-trip plan digest differs'
}
$plan = Get-Content -LiteralPath $planHead.plan -Raw | ConvertFrom-Json
```

Record the plan digest. The preparation uses only committed blobs for the three package members and the standard fixture packager. It produces three external installation candidates, their raw-member projections and profiles with exact actor and MIR package hashes. Read back the selected profile hash and actor archive before scheduling. Keep the generic active-mod observer from the input profile and its exact raw projection. Its archive and all other selected dependencies stay in the governed direct library.

Run each role in order through the existing dispatcher and native chain owner, with one borrowed exclusive direct-library lease. For a direct runner arm use the matching plan profile, observer and actor projections, the verified engine path and hash, the exact MIR archive hash, and a fresh output and storage plan. Use the following existing arguments and add the platform-specific storage and lease arguments from the governed packet.

```powershell
$arm = $plan.phases.$role
if ((Get-FileHash -LiteralPath $arm.profile -Algorithm SHA256).Hash -cne $arm.profile_sha256) {
  throw 'Selected profile digest differs'
}
$nativeArgs = @{
  ArchiveLibrary = $directLibrary
  FactorioBin = $verifiedEngine
  ProfilePath = $arm.profile
  FixtureSources = @($verifiedActiveModsObserverProjection, $arm.fixture)
  ActiveModsObserver = 'mir-fixture-mir5-active-mods-observer'
  CaseName = $plan.case
  ExpectedMIRArchiveSha256 = $plan.mir_sha256
  OutputRoot = $freshStageRoot
  Headless = $true
}
if ($role -ne 'source') {
  $nativeArgs.InputSavePath = $protectedPredecessorSave
  $nativeArgs.ExpectedInputSaveSha256 = $verifiedPredecessorSaveSha
}
.\tools\Invoke-NativeFixture.ps1 @nativeArgs
```

For hold, bind the source's passed result and its complete save. For return, bind the passed hold result and its complete save. Read back both cold reloads, emitted role, full selected closure, engine, runner, profile, actor and MIR hashes, restored library controls and unchanged predecessor bytes. Preserve failed logs and receipts. Record the hash of the actual successor save after the two cold reads. A staging packet or syntax pass alone provides no native payment evidence.

## Foreign force choice after the Angel configuration callback

The original full-profile 2.1.23 return is an adverse control. Angel's Refining 2.1.3 resets technologies and enables every prototype whose enabled flag is true in its configuration callback. A Base-only observer before Angel saw the foreign board disabled and the paid actor after MIR saw it enabled. Keep those original receipts and the separate read-only diagnostic. The controlled round trip asks whether MIR preserves a force's current explicit disable set after Angel's reset.

Prepare the original three-phase packet as above. Add the same exact companion archive to all three selections before starting a fresh source, then use the resulting packet through the normal native runner. It leaves the candidate and all three paid actor archives byte-identical. Include `$plan.foreign_choice.projection` in each arm's `FixtureSources` and stage its exact archive with the corresponding actor.

```powershell
$controlled = python -B "$fixture/foreign-choice/prepare.py" --revision $companionCommit --plan $planHead.plan --plan-sha $planHead.sha256 --output $freshControlledPlanRoot | ConvertFrom-Json
if ((Get-FileHash -LiteralPath $controlled.plan -Algorithm SHA256).Hash -cne $controlled.sha256) {
  throw 'Controlled round-trip plan digest differs'
}
$plan = Get-Content -LiteralPath $controlled.plan -Raw | ConvertFrom-Json
```

On each transition the companion requires the full profile's enabled foreign flag, then disables that one offer. The unchanged paid actor checks the resulting flag and completes the normal paid observations. In addition to each ordinary runner readback, require the native audit of the initial hold and return logs. It requires the actual Angel, companion, MIR and paid actor order and the logged flag change and subsequent result. If that order or the incoming flag differs, this controlled case has failed.

```powershell
python -B "$fixture/foreign-choice/audit.py" --hold-stdout $holdInitialStdout --return-stdout $returnInitialStdout
```
