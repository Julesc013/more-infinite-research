---
title: "F210 casting continuation profile switch"
status: current
applies_to: "Private Factorio 2.1.28 and MIR 5.0.67 qualification"
audience: developer
doc_type: test-fixture
owner: mir-maintainers
---

# F210 casting continuation profile switch

Start from the scored **full Space Age** 0.3.0 save produced by the infinite continuation observer on Factorio 2.1.28. Verify the exact save hash and its two cold receipts. Both materials must have earned levels through 5 at their ordinary prices. Tin has one paid unit parked and Zinc has one paid unit active at the 2,000-unit level 6. Military is queued behind Zinc. The fixture uses the original stopped labs and again observes the completed casting outputs.

| Actor version | Protected predecessor | Selection and expected result |
|---|---|---|
| 0.3.1 | 0.3.0 | Narrow BobTech. The four prior casting stages retain their literal identities. Tin becomes an inert hidden pair and its alternative BobTech pair starts uninvested. The hidden Zinc pair keeps its +10% effects. Zinc leaves the queue with its paid unit parked. Tin remains parked and Military moves to the front with zero paid units. |
| 0.3.2 | 0.3.1 | Full Space Age again. Both casting tails are enabled at level 6 and still have 1/2000 parked. Both materials have +10% productivity. Military remains current. |
| 0.3.3 | 0.3.1 | Optional capped full return. Both configured caps are 5. The same casting tails stay disabled at level 6 with their one unit parked, 2,000-unit quotes and full earned effects. |
| 0.3.4 | 0.3.3 | Optional cap relaxation. Both caps return to 0. The same tails, payments, bonus and Military queue match an ordinary return. |
| 0.3.5 | 0.3.2 or 0.3.4 | Optional payment. Observe the returned state, then select each tail ahead of Military in turn. Ordinary labs spend exactly 1,999 additional units for each metal. The two original tails reach level 7, cost 2,200 and award +12%. Military returns to the front at zero work. |

Use the exact MIR 5.0.21067 package from the protected predecessor in every phase. For the full closure reuse its accepted 2.1.28 input selection. For narrow, use [the narrow BobTech engine and upstream archive rows](../../profiles/bob-tech-f210-2128-5067.json). Substitute the switch actor for that profile’s fresh lab actor. The full-only mods must leave as a group and return at the same versions. The controller rejects changes to common mods.

Project the existing actor name `mir-fixture-bob-angel-metals-native` with the version from the table. Emit `info.json`, the same `facts.lua` and `production.lua`, the verified all-enabled startup actor from 0.3.0, and `continuation_switch.lua` as `control.lua`. Rebuild the dependencies to pin the actual destination closure, including Factorio Base 2.1.28, Space Age 2.1.28 and MIR 5.0.21067. Restore the governed direct library after each run. Never reuse the historical calibrated 16-unit and one-second settings. Keep all twenty enable switches true, both base prices at 200, linear increments at 0, growth at 2, time at 30 and bonuses at 2%. Apply a startup cap of 5 to both metals only for the 0.3.3 arm. Use zero in every other arm and no MIRSET1 override.

Pass `-CaseName bob-angel-f210-continuation-switch`, the projected actor and active observer source directories, the exact candidate ZIP hash, and the accepted preceding save path and SHA-256 to the governed `Invoke-NativeFixture.ps1` run. Use its ordinary protected-input and two-cold-load path. Every phase must emit `initial` and two matching `reload` receipts with the intended actor version. Require restored library controls, unchanged protected input bytes and unchanged completed save bytes across cold reads. The existing 0.3.0 fixture supplies the source proof. The 0.3.1–0.3.4 controller only observes loaded research and saves a new witness. The 0.3.5 actor reports both the returned-before-payment state and the state after real payment.

The current 2.1.28 predecessor has no companion force. Its unrelated Military entry is checked in all phases. A predecessor that genuinely includes the companion force and lab also runs the optional checks for their Automation and Landfill queue, 1/10 progress and zero plate rewards. These checks cover the specified profiles and startup settings. They supply no claim about older shared Tin aliases or other provider transitions.
