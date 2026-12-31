---
title: "Paid F210 tin and zinc and physical casting"
status: current
applies_to: "MIR 5.0.66 and 5.0.67 on the pinned Factorio 2.1.23 and 2.1.28 profiles"
audience: developer
doc_type: test-fixture
owner: mir-maintainers
---

# Paid F210 tin and zinc and physical casting

## Infinite continuation on Factorio 2.1.28

Use `infinite.lua` as `control.lua` with the same facts, production code and all-enabled settings as the paid 5.0.66 full profile. Use fixture version 0.3.0. Start from the protected Base or Space Age 5.0.66 completion with 65 prerequisite lab technologies, eight triggers and six paid casting levels. A fresh map cannot stand in for that save.

The observer furnishes only the new utility science unlock. It checks both native stages and the public API, pays 1,600 and 1,800 units per metal with the existing 100 labs, then pays one unit of a 2,000-unit bill for each metal. Tin must be parked and Zinc active with Military still queued. Each casting machine must produce 444 plates over 101 crafts. Read back both payments, the queue and all four physical outputs after each of two independent cold loads. Keep the original save and all package, fixture and profile hashes with the receipts.

## Historical 5.0.66 transition on Factorio 2.1.23

This disposable test separates three outcomes in the full combined Base and Space Age profiles. Published 5.0.21065 starts a fresh map with both native material technologies absent, then records the unchanged four casting routes and produces a protected save. The private 5.0.21066 package optionally gets a separate fresh prototype admission check. Its full gameplay arm uses a byte-protected copy of the completed published map and changes only MIR.

## Gameplay acceptance

- Enable the existing two startup switches. The synthetic actor calibrates the existing first price to 16, multiplicative growth to 2, linear growth to zero and unit time to one second on both sides. It keeps the authored effect rate, prerequisites, finite cap and science vector intact. This test measures the calibrated bill. Ordinary default prices remain outside its evidence.
- Supply only the four named Angel smelting and casting prerequisites and the two named science prerequisites. The actor never sets a MIR technology's research completion, writes research progress or grants recipe productivity. It normally queues the two enabled visible MIR rows. An ordinary unmodified module-free lab spends 16 red packs for tin and 16 red plus 16 green packs for zinc. Both exact native completions advance from level one to level two with a 32-unit next price and two independently named +2% recipe effects. The finite stage ends at level three.
- Observe `recipe-prod-research_material_tin-casting-1` and `recipe-prod-research_material_zinc-casting-1` as the two playable technologies. Neither has a `-casting-4` continuation. The old direct `-1` and `-4` IDs for tin on both profiles and for zinc on Base remain hidden and dormant. Their prototypes are enabled so runtime can record the force disablement. The force rows are disabled and carry no recipe effects.
- Exercise all four unchanged recipes. A real `angels-casting-machine-4` runs each direct caster with exactly 4,040 units of molten fluid. A real `assembling-machine-1` runs each roll-to-plate route with exactly 101 rolls because the upstream `-2` variants use advanced crafting. Each ordinary module-free machine emits 404 plates in the published source and 412 after one learned level. The native residual bonus bar is approximately 0.02 after the paid bonus batch.
- Pay one more real red pack toward tin level two and park the lab at 1/32 progress with landfill behind it. The unrelated force separately spends one real red pack on automation, queues landfill and remains at 1/10 progress with zero tin or zinc reward.
- Save each arm and verify native observations again in two fresh read-only processes. Preserve all production logs and compare the unchanged original predecessor and completed save digests. A fresh prototype arm observes listed native technologies through the runtime API, with graphical Library and any other provider version outside this test.

## Preparation and execution

The original published comparison used [dc66ee92](https://github.com/Julesc013/more-infinite-research/commit/dc66ee922f7bee06fc3c6497e7bc411223c707a4). The earlier scored candidate used [260baf4e](https://github.com/Julesc013/more-infinite-research/commit/260baf4ee7685a40a2012ea6d9c130aa9394aa1c) with the same 0.1.3 observer and runner. Use those revisions to verify the earlier observer's receipts. The current 0.2.0 observer requires its own published source arm, candidate arm and cold observations. Each observation must match the single runner recorded in its packet. The [availability-only comparison](../bob-angel-f210-availability-native/README.md) has different expectations.

The narrower Space Age BobTech transition can use `facts.narrow_rows(force)` after MIR has applied force disablement. It checks active direct tin, dormant casting tin with no effects and dormant casting zinc with both Angel recipe effects. The packet below selects the two full Bob and Angel profiles.

Use the exact reviewed private preview and manifest. Preparation reconstructs every member from the recorded player commit. Keep generated profiles, direct-library paths and receipts in private storage. After the paid successor passes, run the [unsafe ceiling and return](CEILING-REPLAY.md) on its protected completed save.

```powershell
$fixture = 'tests/fixtures/bob-angel-f210-metals-native/prepare.py'
python -B $fixture prepare --engine $engine --library $library --published $published --output $sourcePacketDir
python -B $fixture prepare --engine $engine --library $library --published $published --candidate $candidate --candidate-metadata $preview --candidate-sha256 $candidateSha --output $upgradePacketDir
```

The first command can prepare the two published arms while the candidate is being reviewed. The second command emits both upgrade and optional fresh arms. It binds the candidate metadata, source tree and exact bytes, and must reproduce the same synthetic actor and published profile hashes as the source-only packet. No game, archive activation or library change occurs during either preparation.

Use the admitted caller's existing Windows direct-library lease and only the packet's two selected MIR and actor archives for staging. Each profile retains the passive observer and pinned provider closure. Borrow the caller's existing exclusive lock. Protect original inputs and preserve the controller's library restoration receipt and any adverse results.

```powershell
$plan = Get-Content -LiteralPath $packetPath -Raw | ConvertFrom-Json -AsHashtable
$arm = $plan.arms[$armName]
$invoke = $arm.args
$invoke['ArchiveLibrary'] = $plan.library
$invoke['LibraryLock'] = $ownedLock
$invoke['OutputRoot'] = $admittedArmOutput
if ($arm.predecessor) {
    $invoke['InputSavePath'] = $verifiedPublishedSave
    $invoke['ExpectedInputSaveSha256'] = $verifiedPublishedSaveSha
}
./tools/Invoke-NativeFixture.ps1 @invoke
```

Run Base and Space Age as separate arms. Score a published arm before selecting its same-profile completed save for an upgrade. The stock runner copies that hash-bound original to the owned output root. Use each optional fresh arm's own invocation and output root.

```powershell
python -B $fixture verify --packet $packetPath --packet-sha256 $packetSha --arm $armName --result $resultPath
python -B $fixture verify --packet $packetPath --packet-sha256 $packetSha --arm $upgradeArmName --result $upgradeResultPath --predecessor-sha256 $verifiedPublishedSaveSha
```
