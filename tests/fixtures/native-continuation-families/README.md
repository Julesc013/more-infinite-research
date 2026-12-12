---
title: "Native six-family finite-continuation fixture"
status: planned-native-execution
applies_to: "MIR 5.0.60 repair candidate"
audience: developer
doc_type: test-fixture
owner: mir-maintainers
last_reviewed: 2026-12-11
---

# Native continuation families

This private fixture creates one finite, payable provider stage at the first MIR continuation tier for braking force, inserter capacity, laser shooting speed, research speed, weapon shooting speed and worker robot storage. Its `data-updates.lua` stage deliberately completes before MIR's `data-final-fixes.lua` reader, regardless of optional dependency order, and uses the existing native fixture runner's separately pinned MIR archive; it has no player authority.

The control completes each foreign finite stage through a real accelerated Base lab and then completes two successive levels of the selected MIR infinite technology through the same ordinary lab. It checks independently declared provider and MIR vectors, selected identity, foreign retention, generated level movement and Force deltas, `by_script=false` completion, exact first/second native integer prices, consumed science and two cold-load markers. Inputs are injected into the lab by the fixture, so the scenario demonstrates research consumption and effect application, not factory production economics. When an authentic Factorio+ archive is selected, the data fixture intentionally adds no synthetic stages; the controller pays Factorio+'s actual finite weapon stage and then two MIR successors.

Synthetic provider stages cost four automation packs. The synthetic-only settings stage configures the existing MIR controls (base 8, growth 1, linear increment 8, time 1), so each admitted successor pays exactly 8 and 16 native units without multi-million-unit laboratory runs. Independent host controls retain default and inherited-growth formula expectations; these synthetic gameplay results prove the selected configured contract rather than default prices. Authentic Factorio+ uses the unchanged release defaults: finite 800 of each declared pack, then native integer 1025 and 1537 from the actual coefficient 1025.15625 and growth 1.5. The fixture checks the exposed price and actual payment rather than treating its formula as payment evidence.

F100 uses the historical `laser-turret-speed` prefix and exercises all six families, including the finite `weapon-shooting-speed-7` to MIR8 route. F110, F200 and F210 use `laser-shooting-speed` and exercise the same six families.

The package source has target-specific metadata files. A native packet must project the selected `info-f100.json`, `info-f110.json` or `info-f200.json` as archive `info.json` from raw Git blobs; `info.json` is the F210 member. Do not package all four metadata files or substitute a working-tree copy for the selected raw bytes.

This fixture is not a replacement for real Factorio+ archive runs, provider removal/return or protected-save qualification. It is the grouped synthetic native route needed to establish the shared continuation invariant economically before those separate inputs are exercised.

## Factorio+ ordinary-lab arm

The retained provider-only profiles are the authoritative starting inputs: `factorio-plus-011-base-f100-100.json`, `factorio-plus-0299-base-f110-11110.json`, `factorio-plus-277-base-f200-2077.json` and `factorio-plus-2126-base-f210-2125.json`. They intentionally omit MIR. At candidate freeze, make a checkout-local, hash-bound execution profile with `schema: 1`, `kind: native-continuation-families`, its target and exact engine fields. Add exactly one candidate MIR archive and this fixture to the selected provider profile; the current F210 arm additionally retains the pinned assets, character dependencies and active-mods observer. Preserve the provider profile bytes and record the candidate profile as execution evidence. Do not edit a provider-only profile to make it look like the frozen candidate.

Every retained authentic provider row has count 800, time 60, direct prerequisites `weapon-shooting-speed-6` and `space-science-pack` where supplied by that provider, and six one-unit science inputs: automation, logistic, chemical, military, utility and space. The F100 0.1.1 row declares bullet, shotgun-shell, cannon-shell, rocket and beltfed-bullet; F110 0.2.99 and F200 2.7.7 add sniper-shell; current F210 2.12.6 additionally has box-ammo. The fixture asserts each exact provider vector. F100/F110 preserve their historical admitted weapon vector; F200/F210 apply the current dedicated cannon/rocket overlap, retaining four F200 categories and five F210 categories (including box-ammo). The controller reads the loaded technology's own prerequisites and research ingredients, inserts only those ingredients into its accelerated ordinary lab, and requires each finish event to be `by_script=false`. At speed 14,400, the finite 800-unit stage takes roughly 200 ticks before its two generated MIR levels; it therefore does not need an inflated timeout or a synthetic payment result.

For a fresh candidate arm, run the existing fixture runner once after the candidate and projected fixture archives have been admitted to the exclusive direct library. The normal runner protocol creates the fresh save, waits for the `initial` marker, then starts that save twice and requires two independent `reload` markers:

```powershell
./tools/Invoke-NativeFixture.ps1 `
  -ArchiveLibrary <exact-direct-library> `
  -FactorioBin <hash-pinned-engine> `
  -ProfilePath <frozen-candidate-profile> `
  -FixtureSources <one-target-specific-raw-Git projection> `
  -ExpectedMIRArchiveSha256 <candidate-SHA256> `
  -CaseName native-continuation-families `
  -OutputRoot <admitted-output-root> `
  -LinuxStoragePlanPath <selected-plan> `
  -LinuxStoragePlanSha256 <selected-plan-SHA256> `
  -Headless
```

For the current F210 Factorio+ arm, pass both the continuation projection and the retained observer projection in `-FixtureSources`, and pass `-ActiveModsObserver mir-fixture-mir5-active-mods-observer`. For F100/F110, do not pass `-HistoricalTarget`: the named case reads its pinned target and selects the existing historical server/create/load/two-cold-reload protocol itself.

### Earned-provider installation arm

`info-provider-install.json` is a separate private 0.1.3 actor; the earlier 0.1.2 fresh-run and 0.1.3 installation bytes remain in their respective native receipts. The new 0.1.4 fresh-run projection versions the shared control after installation support was added and binds the exact final candidate; fresh F210 Factorio+ admits the two exact 2.1.25/2.1.26 engine tuples, whereas the separate installation remains bound to 2.1.25. Run `native-continuation-provider-install` first with the unchanged F210 Factorio+ closure, the 0.1.3 projection, `-MIRAbsent`, and no input save. It pays the authentic finite `weapon-shooting-speed-7`, records its exact six-pack payment and effect vector, then saves and cold-loads twice. Run the successor with the same actor/archive and provider closure, add only the exact candidate MIR 5.0.21060 ZIP, and pass that source save plus its SHA-256. The actor authenticates the source row before paying two ordinary `weapon-shooting-speed-8` levels and cold-loads twice. This is a controlled installation route, not evidence for provider removal or replacement.

The source projection must contain exactly `info.json` for the selected target, `data-updates.lua`, `settings-updates.lua` and `control.lua`; for F100/F110/F200 the target-specific metadata source is renamed to projected `info.json`. The runner, not this fixture, owns library staging/restoration, output admission, save custody and the cold reload process.
