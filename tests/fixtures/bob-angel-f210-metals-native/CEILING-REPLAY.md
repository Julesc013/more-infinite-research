---
title: "F210 casting ceiling hold and return"
status: current
applies_to: "Private Factorio 2.1.23 Bob and Angel paid casting replay"
audience: developer
doc_type: test-fixture
owner: mir-maintainers
---

# F210 casting ceiling hold and return

Begin with a scored `0.2.0` paid successor save for the chosen full Bob and Angel profile. Use the same exact private MIR archive through both stages. The protected paid result and its two cold reads establish one earned tin and zinc level, 1/32 actual progress in the next tin level, unrelated landfill queued behind it and the companion force's partial automation work.

The projected `0.2.1` actor raises both roll-to-plate recipe ceilings to 5 in its data-final pass after MIR. It checks disabled tin and zinc casting research on both forces, 1/32 native tin work parked, landfill still queued and now current, unchanged companion queue and 1/10 payment, and the two retained +2% player rewards and physical-production observations. The `0.2.2` actor removes the late ceiling changes. It checks restored enablement for the observed MIR-disabled rows, continued parked work, retained rewards and the same unrelated queues. Both verify the dormant direct material rows and read technology, queue, progress, effect, lab and force state. Both use ordinary server saves and two independent cold reads.

Run from the fixture checkout with hash-verified input evidence and the existing exclusive direct-library lease. The source packet and native receipt are the actual paid successor for the hold, then the actual hold for the return.

```powershell
$probe = 'tests/fixtures/bob-angel-f210-metals-native/prepare_ceiling_overlay.py'
$sourceArgs = @(
    '--source-packet', $sourcePacket,
    '--source-packet-sha256', $sourcePacketSha,
    '--source-result', $sourceResult,
    '--source-result-sha256', $sourceResultSha
)
python -B $probe prepare --phase hold --form base @sourceArgs --output $freshPlanDirectory
```

The packet names the runner arm `base-hold` and pins the runner's protected input arguments. Start it through the existing governed Windows wrapper with a fresh admitted output root and borrowed exclusive library lock. Stage only the pinned MIR archive and the phase's actor from the packet. Verify the actual hold receipt before composing the return. Use `--phase return` with the hold packet, hold result and their respective hashes. To run Space Age independently, pass `--form space_age` and the same-profile evidence.

```powershell
python -B $probe verify --packet $packetPath --packet-sha256 $packetSha --arm $armName --result $resultPath
```

Record both phase packets, logs, save seals and control restoration. A phase decision covers the exact named ceiling changes and paid inputs, with other provider changes outside its scope.
