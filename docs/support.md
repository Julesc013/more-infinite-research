---
title: "Support and upgrade guide"
status: current
applies_to: "MIR players and upgrades"
audience: player
doc_type: guide
owner: mir-maintainers
last_reviewed: 2026-12-31
supersedes: []
superseded_by: []
source_of_truth_for:
  - mir-replacement-support-guide
---

# Support and upgrade guide

Choose the matching Factorio edition, keep a protected copy of your save, and use the instructions for your actual upgrade or error. [GitHub releases](https://github.com/Julesc013/more-infinite-research/releases) identify each release and its maturity; [developer progress](progress.md) records the precise tested scope. A beta is not a stable acceptance verdict.

## Contents

| I want to… | Go to |
| --- | --- |
| Download the right edition | [Factorio editions](#mir5-editions) · [Older best-effort builds](#additional-best-effort-historical-builds) |
| Safely update an existing save | [First upgrade](#first-upgrade) · [Same-edition and historical upgrades](#same-edition-and-historical-upgrades) · [Recorded cross-edition routes](#requested-published-cross-edition-routes) |
| Resolve a legacy recipe-history error | [Space Exploration preparation](#preparing-a-space-exploration-save) · [Py Coal preparation](#preparing-a-py-coal-save) · [Modified research prices](#preserve-a-modified-science-price) |
| Keep worker cargo research and bonuses | [Upgrade MIR before other mods](#updating-mir-5021011-before-changing-other-mods) · [Factorio 1.1 to 2.0](#moving-a-factorio-11-save-to-20) · [Factorio 1.1 to 2.1](#moving-a-factorio-11-save-to-21) · [Factorio 1.0 to 2.1](#moving-a-factorio-10-save-to-21) · [Space Age preparation](#preparing-a-mir-47-space-age-worker-save) · [Provider changes](#preparing-worker-cargo-research-before-adding-a-provider) |
| Check another mod's tested scope | [Tested mod combinations](#tested-mod-combinations) |
| Lower the cost of inserter capacity | [Startup settings and paid progress](#inserter-capacity-prices) |
| Change a mod extending native research | [Prepare native continuation changes](#changing-mod-extended-native-research) |
| Resolve an integration-specific problem | [Tin and zinc](#tin-and-zinc-with-bob-and-angel) · [Productivity providers](#productivity-providers-and-preferences) · [Mining-drill productivity](#mining-drill-productivity) · [BobTech](#preparing-a-bobtech-space-age-save) · [Krastorio 2 Spaced Out](#continuing-krastorio-2-spaced-out-material-research) · [Planet access](#researched-planet-still-locked) |
| Recover research or report a bug | [4.2.1 incident](#recovery-from-the-421-incident) · [Safe diagnosis and exports](#safe-diagnosis) · [Support limits](#support-limits) · [Performance claims](#performance-claims) |

<a id="candidate-editions"></a>

## MIR5 editions

- Choose the package for the Factorio version you actually run. Do not choose another package because its number is larger.

- Only the appropriate Base version is required. Compatibility load-order dependencies are hidden and optional; install another mod only if you want its content. When present, any declared minimum version still applies. See [tested mod combinations](#tested-mod-combinations) for observed integrations and their limits.

- MIR 5 and later player ZIP downloads use **MIR x.x.x for Factorio x.x.x (zip)**. The first version is MIR's release; the Factorio version is that archive's declared minimum. Best-effort builds retain the limits below.

| Factorio family | Minimum version | Player-facing scope |
| --- | --- | --- |
| 2.1 | 2.1.23 | Research, Library and supported Space Age content when its official mods are enabled. |
| 2.0 | 2.0.77 | Research and Library. |
| 1.1 | 1.1.110 | Historical direct-effect subset; no Library or recipe productivity. |
| 1.0 | 1.0.0 | Historical direct-effect subset; no Library or recipe productivity. |
| 0.17 | 0.17.79 | Historical direct-effect subset. |
| 0.16 | 0.16.51 | Historical direct-effect subset; no built-in research queue. |
| 0.15 | 0.15.40 | Historical direct-effect subset; no built-in research queue. |
| 0.14 | 0.14.23 | Historical direct-effect subset. |
| 0.13 | 0.13.20 | Historical direct-effect subset. |

- Recipe productivity and the Research Library are available only on Factorio 2.0 and 2.1. Space Age research needs the relevant official content, science and labs. Historical editions do not gain Library, recipe-productivity or expansion features.

- Factorio 0.13 and 0.14 cannot show later numeric infinite-research levels. Factorio 0.13 through 0.16 have no built-in research queue.

- GitHub prereleases are beta releases. Stable Mod Portal releases use the identical tested GitHub ZIPs. Check each release's notes for its tested scope, upgrade instructions and known limits.

## Additional best-effort historical builds

| Factorio family | Availability | Important limit |
| --- | --- | --- |
| 0.18.47 | GitHub-only experimental package | MIR 5.0.65 passed a Base-game load and crash smoke test. Save upgrades and gameplay remain unqualified. |
| 0.6.4 through 0.12.35 | GitHub-only best-effort, finite data-only packages | No mod settings, runtime features, Library or save migrations; these builds have not been tested in-game for MIR 5. Packages for 0.6 through 0.8 must be extracted into the mods folder. |
| 0.1.2 through 0.5.3 | No package | The required engine or prototype inputs are unavailable. |

- Minimums for the seven older builds: **0.6.4**, **0.7.5**, **0.8.8**, **0.9.8**, **0.10.12**, **0.11.22** and **0.12.35**.
- Best-effort packages do not extend normal support. Preserve your original save and installation files before trying one.

## Tested mod combinations

A hidden optional dependency specifies load order when the other mod is installed. Each entry below identifies what was observed with the named versions. For a different save, startup settings or mod selection, keep the original files and test a copy.

| Mod or expansion | Factorio and mod versions | Observed behavior and recovery |
| --- | --- | --- |
| Factorio+ | 1.0.0 with 0.1.1, 1.1.110 with 0.2.99, and 2.0.77 with 2.7.7 (Base and Space Age) | In the 5.0.60 qualification, the provider kept finite weapon level 7. Ordinary lab research completed the next two MIR levels, followed by cold reloads. [Changing a provider](#changing-mod-extended-native-research) · [2.0 expansion evidence](../spec/evidence/mir560-f200-factorio-plus-space-age-r02.json) |
| Factorio+ | 2.1.23, 2.1.25 and 2.1.26 Base, and 2.1.26 Space Age, with 2.12.6 and its required add-ons | MIR 5.0.60 kept the provider's finite weapon level 7 and extended the chain. The 2.1.25 save test kept completed foreign research and refused removal with invested weapon work. A different test completed a prepared removal and return with the affected rows uninvested. [Lab evidence](../spec/evidence/mir560-native-continuation-labs-r04.json) · [Save test](../spec/evidence/mir560-native-provider-install-r02.json) · [Prepared round trip](../spec/evidence/mir560-native-provider-roundtrip-r10.json) |
| Science group and Plutonium Energy | 2.1.23 with Space Age, Science group 1.13.0 and Plutonium Energy 1.9.2 | With the same science packs and quantities in a different order, the upgrade kept paid weapon research. Labs completed the level and the result survived two reloads. If a pack or quantity has actually changed, check the [migration report](#first-upgrade). |
| PyBlock | 2.1.23 with PyBlock 3.3.1 | Braking force, inserter capacity, laser speed, research speed, weapon speed and worker cargo all worked in a new world and when adding MIR to an existing PyBlock save. [Tested prices and lab conditions](implementation/mir5063-maintenance.md#reported-behavior-and-changes) |
| Space Exploration | 2.0.77 with 0.7.57 | Update normally to 5.0.20063. With worker cargo capped at 10, the tested save kept its paid science, reached level 10 and rejected level 11. Use the optional preparation command from the original 4.7.20002 save if you need to recover exact earlier prices or recipe bonuses. Keep its helper while it carries old-priced work. [Space Exploration preparation](#preparing-a-space-exploration-save) |
| Planet Ferrum | 2.1.25 with Planet Ferrum 0.1.5 and PlanetsLib 2.4.0 | The prepared worker cargo removal and reinstall route covers the tested cargo state. [Worker cargo recovery](#removing-or-reinstalling-a-worker-cargo-provider) |
| Muria | 2.1.23 with Muria 1.9.5 in the recorded reduced profile | The published 5.0.21002 replay refused unsafe provider addition and removal and preserved the original save. See the tested circumstances before changing a running save. [Refusal evidence](../spec/evidence/muria-provider-refusal-native-chain-r01.json) · [Support limits](#support-limits) |

## First upgrade

**Before changing MIR or Factorio:**

1. Back up your save, installed mods and startup settings.
2. Update MIR and open the save normally. To isolate any changes, keep your Factorio version, other mods and startup settings on the first load. In Factorio 2.0 and 2.1, **Sync mods with save** is available in **Load game**. Hold Ctrl when clicking sync to request the exact saved mod versions. [Factorio mod syncing](https://wiki.factorio.com/Mods#Automatic_mod_sync_for_saves_and_multiplayer_games)
3. If MIR shows a research warning, you can dismiss it and keep playing. **View changes**, the Research Library Help tab or `/mir-migration-report` gives details. A retained bonus can differ from the previous save, and MIR may skip a correction when it cannot confirm earlier paid research or ownership.
4. To keep the old world available for recovery, save the updated world under a new name and reload it. Factorio can apply migrations before showing the map and can autosave. Keep the original copy, mods and settings together.

If a migrated bonus or paid level matters to you, you can try the matching exact recovery from the original world. The recovered copy starts from that save's progress. It cannot incorporate changes you made in the updated world. [Space Exploration](#preparing-a-space-exploration-save) · [Py Coal](#preparing-a-py-coal-save) · [Worker cargo](#preparing-a-mir-47-space-age-worker-save)

Published MIR 4.7.3 upgrades have recorded results within their stated conditions for these cross-version paths:

| From Factorio | To Factorio | Recorded scope |
| --- | --- | --- |
| 1.0 | 1.1 | Published-save upgrade with retained research and useful follow-up research. |
| 1.0 | 2.1 | Published-save upgrade with retained research and useful follow-up research. |
| 1.1 | 2.1 | Published-save upgrade with retained research and useful follow-up research. |
| 2.0 Base game | 2.1 Base game | Published-save upgrade with retained Base-game research and state. |

- These routes do not automatically cover different expansion, provider, startup-setting or mod combinations. Older histories and best-effort editions retain their stated limits. A successful load is not proof that every earned effect or queued research state was preserved.

### Updating older Base-game MIR saves

For the following controlled older saves, installing MIR 4.7.3 in the original Factorio family first preserved research that a direct update could not safely establish. Use the matching package from [MIR 4.7.3](https://github.com/Julesc013/more-infinite-research/releases/tag/v4.7.3).

| Original save | First update and save separately | Next verified route |
| --- | --- | --- |
| MIR 1.9.2 or 2.5.11 on Factorio 2.0.77 | MIR 4.7.20003 on Factorio 2.0.77 | MIR 5.0.21056 on Factorio 2.1.26 |
| MIR 2.2.0 or 3.2.11 on Factorio 2.1.26 | MIR 4.7.21003 on Factorio 2.1.26 | MIR 5.0.21055 on Factorio 2.1.26 |

Keep the original startup settings and mod selection at each step. After each update, inspect earned bonuses, the active and parked research and queue; save under a new name and reload. These tests covered Base-game saves with earned and unfinished research. They do not establish the same path for a different modpack or arbitrary historical save.

For a separately tested official Space Age save on Factorio 2.1.26, MIR 3.2.11 → MIR 4.7.21003 → MIR 5.0.21057 preserved earned discovery and iron productivity, partial and parked research and the queue. Keep the same engine, official mods and startup settings at each step; this result does not cover invested historical worker or other recipe-family research with unknown terms. For additional mods or unavailable predecessor facts, use the [Space Age preparation procedure](#preparing-a-mir-47-space-age-worker-save).

### Updating MIR 5.0.21011 before changing other mods

If the first load reports `MIR worker storage history: default transfer requires the unchanged mod selection`, keep the untouched original save. Do not remove research or reset its level to make the save load.

1. On a separate copy, restore the original non-MIR mods, their versions and startup settings using **Sync mods with save** as described above.
2. Install the [MIR 5.0.45 beta](https://github.com/Julesc013/more-infinite-research/releases/tag/v5.0.45) package `more-infinite-research_5.0.21045.zip` and disable the older MIR version. Do not add, remove or update other mods on this first load.
3. Load the copy, inspect cargo capacity and the research queue, including active and paused work, then save under a new name and exit.
4. Make the intended add-on change on a copy of that accepted intermediate save. Inspect the state again, save and reload before adopting it.

A controlled Factorio 2.1.23 to 2.1.24 test reproduced the simultaneous Far Reach 2.1.0 addition refusal in both MIR 5.0.21014 and 5.0.21045. The staged MIR-first update preserved the worker research, earned cargo capacity, ordered queue and unfinished work; ordinary research completed and two subsequent reloads passed. This establishes the staged route for the tested selection, not arbitrary add-ons or the [original reported installation](https://github.com/Julesc013/more-infinite-research/issues/1944). If the first stage still refuses, keep the original and its mod/settings selection; do not force a transfer.

### Moving a Factorio 1.1 save to 2.0

Use the normal save-loading procedure for ordinary MIR updates within the same Factorio engine. When moving a save from Factorio 1.1.110 to 2.0.77, Factorio can clear active Worker Robot Cargo Size research before MIR reads the save. The preparation command records the original queue, price and unfinished work in the 1.1 copy. MIR restores them automatically on the verified route with unchanged research prices and science packs. MIR 5.0.26 includes this procedure in both editions.

1. Keep the original save, mod selection and startup settings. Update MIR in Factorio 1.1.110 and open a copy with the existing selection and settings.
2. Run `/mir-worker-storage-recovery prepare` as an administrator. Save the paused copy under a new name and exit. Advancing a simulation tick expires the preparation. Use `/mir-worker-storage-recovery cancel` to abandon it and restore the previous pause state.
3. Open that copy with the matching MIR edition in Factorio 2.0.77. Check earned cargo, active and parked research, and the queue before saving under a new name.

### Moving a Factorio 1.1 save to 2.1

MIR 5.0.55 adds the prepared route from Factorio 1.1.110 to 2.1.26. Use steps 1 and 2 above while still running Factorio 1.1; the verified historical route used MIR 5.0.11054 for this stage. Then open the paused copy in Factorio 2.1.26 with MIR 5.0.21055 or a compatible successor, preserving the mod selection and research settings. Check earned effects, active and parked work and queue order before saving separately. An unprepared direct upgrade from MIR 1.9.9 is not the verified path. If preparation or loading refuses, retain the original save and inputs rather than resetting its research.

### Moving a Factorio 1.0 save to 2.1

The tested original MIR 1.8.9 / Factorio 1.0.0 route uses a Factorio 1.1.110 intermediate rather than a direct jump. Keep the original save, mods and settings throughout.

1. Open a copy in Factorio 1.1.110 with the matching historical MIR 1.9.9 and the inherited settings. Check the research and save separately.
2. Update that copy to MIR 5.0.11055 in Factorio 1.1 and follow the paused preparation procedure above.
3. Open the prepared copy with MIR 5.0.21055 in Factorio 2.1.26, check the earned effects, unfinished research and ordered queue, then save and reload separately.

This controlled route preserved ordinary earned mining research, active and parked work, and uninvested worker cargo state through two cold loads. Other mod selections or materially different historical research require their own validation; do not overwrite the only original save.

### Preparing a Space Exploration save

For an ordinary update from MIR 4.7.20002 on Factorio 2.0.77 and Space Exploration 0.7.57, open a copy with 5.0.20063. If MIR shows a warning, choose **View changes** to check which adjustments it skipped. You can keep playing without running a command. If you want the exact earlier recipe effects or paid research that cannot be recovered during ordinary loading, use the untouched save with this optional local command. It records the old research under the original mods and startup settings, then upgrades a separate copy. This procedure uses the original Factorio executable and mod ZIPs, PowerShell 7 and Python 3.11 or later. The command keeps the save on your machine and downloads the two public intermediate MIR ZIPs if needed.

#### Updating a Space Exploration save using local preparation

1. Start with the untouched MIR 4.7.20002 save, Factorio 2.0.77, Space Exploration 0.7.57 and the original mod ZIPs. Extract the [5.0.63 source ZIP](https://codeload.github.com/Julesc013/more-infinite-research/zip/refs/tags/v5.0.63). Obtain the Factorio 2.0 ZIP `more-infinite-research_5.0.20063.zip` and `SHA256SUMS.txt` from [MIR 5.0.63](https://github.com/Julesc013/more-infinite-research/releases/tag/v5.0.63). [Run the local recovery command](development.md#upgrade-a-space-exploration-save-in-one-command). If an original archive is missing, [find its saved version](development.md#manual-preparation).
2. After the command reports `upgraded`, read the three paths in `result.json`. Open `successor_save` with MIR 5.0.20063, the helper ZIP at `archive` and the same other mods. Use a copy of `startup_settings` as `mod-settings.dat` in that mod folder. Keep the original files and check the earned bonuses, unfinished research and queue on the new save. If the command stops, continue using the original save in 4.7.20002 and check the log from the stage that stopped.
3. If the upgrade uses a temporary technology to carry the old payment terms or effects, keep the helper installed until every transferred level finishes, including parked research. Then save a separate copy, disable the helper and reload. Check the earned bonuses and the next ordinary research level before adopting that copy. [Verified helper removal](progress.md#helper-removal-after-repeated-prepared-recipe-work)

The optional route to 5.0.20063 passed two reloads on a representative save. [Direct upgrade and recovery results](implementation/mir5063-maintenance.md#reported-behavior-and-changes)

The earlier 5.0.20062 recovery tests preserved original worker prices and partial research, along with 15 completed LDS levels and separate histories with and without old casting bonuses. Both histories earned the next bonus through ordinary labs and passed cold reloads. The exact reporter save and complete mod selection are unavailable. [Qualification results and scope](progress.md#5062-space-exploration-save-recovery)

For a save already recovered using 5.0.20032, the tested low-density-structure case also allowed removing the helper after cancelling and parking the paid recipe work. Check the bonuses, parked progress and queue in a separate copy. Keep the helper until unfinished worker cargo research at an older price finishes. [5.0.20032 cancellation and helper removal](progress.md#cancelling-prepared-recipe-research-and-removing-the-helper) · [Worker cargo recovery](#preserve-a-modified-science-price)

#### Updating a prepared Space Exploration save

If you already have the exact prepared 5.0.20051 save, its helper and the `result.json` that names that save, pass the receipt and save to the local command to resume from there. Keep both saves. Without the matching receipt or helper, start from the untouched 4.7.20002 save. The 5.0.20059 handoff allows Factorio to adopt the new display order of a startup setting before the current native history check runs. Keep the other mods and startup settings through these steps. For Factorio+ or another provider that changes native research chains, first establish the applicable route. [Resume the command](development.md#upgrade-a-space-exploration-save-in-one-command) · [Safe diagnosis](#safe-diagnosis)

### Preparing a Py Coal save

If `MIR-CREDIT-HISTORY` stops an upgrade from MIR 4.7.20002 on Factorio 2.0.77 with Py Coal Processing 3.0.44, Py Coal Processing Graphics 3.0.9 and Py Post-processing 3.0.42, start with the untouched save and its original mod ZIPs. This route covers saves with no earned or unfinished legacy infinite worker cargo research and an unchanged cargo bonus. Use the preparation tool and the Factorio 2.0 archive from the release that supplies Py Coal recovery. The procedure records the recipe effects in the older environment and checks the upgraded copy through two reloads. [Preparation command](development.md#upgrade-a-space-exploration-save-in-one-command)

Keep the original save. After a successful upgrade, use the new save, generated helper ZIP and recovered startup settings with the same other mods. Check the earned bonuses, unfinished research and queue before adopting the new save.

### Preparing a MIR 4.7 Space Age worker save

Changed technologies can conceal the price or progress of worker cargo research from MIR 4.7.21003. For exact recovery, use the untouched original, exact saved mod archives, synchronized official Space Age mods and its original Factorio 2.1 patch. The [local one-command preparation](development.md#upgrade-a-mir-47-space-age-save-in-one-command) uses the release's tools, corrected ZIP and checksum to prepare and upgrade a separate copy. Check the worker price, earned cargo, active and parked work and queue. Keep the original and retain the helper through outstanding work. If a combined MIR and Factorio update reports an uncertain transfer, try updating MIR first on a protected copy under the original engine, mods and settings. Save that copy separately before changing Factorio. A separate copy prepared on the original engine can attempt a synchronized forward 2.1 patch. Exact transfer still requires agreement between the captured and current research.

### Removing Space Age from a MIR5 save

If removing Space Age fails with `MIR-FIXED-CREDIT` and `required-fixed-credit-absent`, restore the original save with Space Age and the old mod versions enabled. The mod cannot tell from the replaced research alone whether the vanished identity was empty or had earned or unfinished work. Do not remove more mods or discard research to force a load.

MIR 5.0.48 supplies a [local preparation procedure](development.md#prepare-an-empty-fixed-credit-space-age-removal) for the named Factorio 2.0.77 route. It preserved unrelated research and handled removal and re-addition when the disappearing fixed-credit identities were entirely uninvested. Its historical development test passed removal of the helper after re-addition and refused a separate save with paid research. Use a qualified release and its matching helper, keep the original save and apply the recovered startup settings exactly. If the prepared route reports changed settings or a paid or unknown history, keep the original and review what Factorio retained before adopting a converted copy. For exact recovery, try upgrading only MIR under the original selection before preparing again. After a successful return, save a separate copy and check its retained research after disabling only the helper. [Tested scope](progress.md#frozen-5048-exact-modern-package-qualification)

### Preparing a BobTech Space Age save

If an upgrade stops with `MIR-Q114-PREPARE`, restore the untouched earlier MIR 5 save. The corrected Science productivity continuation adds the Advanced Logistic Science Pack to the new research price. Previously queued or parked levels must retain their original twelve-pack price and already-earned bonuses; do not discard them or change the original settings to force a direct load.

1. Keep the original Factorio 2.1 patch, synchronized official Space Age mods, Bob's Technology and Bob's Library archives and all other saved mod versions. Use the preparation tools, Factorio 2.1 ZIP and checksum from the release that supplies this correction. [BobTech one-command upgrade](development.md#upgrade-a-bobtech-space-age-save-in-one-command)
2. Run preparation against the untouched save. The command captures the old research, prepares the outstanding levels at their original price, upgrades a separate copy and verifies its saved mod selection and two cold starts. It returns the upgraded save, recovered startup settings and the matching generated helper ZIP. You do not need to send your save to anyone or have a GitHub account.
3. Load the upgraded copy with that exact helper and the remaining original mods and settings. Check the earned productivity, current and parked science research and queue. Keep the helper and original engine patch while any force still has outstanding old-price work; cancellation may leave parked work. Do not remove the helper or update the engine merely because research is no longer at the front of the queue. After all transfers settle, test a separate save copy without the helper before adopting it.

The controlled Linux route starts from MIR 5.0.21044 with Factorio 2.1.24, Bob's Technology 3.0.0 and Bob's Library 3.0.1. It does not establish the same result for arbitrary settings, add-on combinations, older saves or Windows execution. A direct upgrade may succeed when absence of old-price work is independently established; otherwise the preparation refusal protects the original obligation.

### Tin and zinc with Bob and Angel

- Public MIR 5.0.65 can show the material startup settings while omitting the technologies, even in a new game. Starting another map will not fix that version.
- On Factorio 2.1 with the full Bob and Angel selections, unlock each metal's smelting and second casting technologies to start **Productivity: Tin plate** or **Productivity: Zinc plate**. Each level improves both liquid casting and making plates from rolls.
- MIR 5.0.66 stopped at level three. From 5.0.67, finish level three and unlock utility science to continue. Tin uses automation and utility packs. Zinc also uses logistic packs. In the narrower BobTech and Angel Smelting Space Age selection, tin uses automation and space packs from level four.
- At default prices the first five levels cost 200, 400, 800, 1,600 and 1,800 units. The base price, linear increment and growth determine the level-four price using the same formula as the first three levels. Each later level adds one base price. Research time and effect settings apply across the entire chain.
- A maximum level of zero removes the player limit. Factorio still limits recipe productivity. With the usual +300% recipe ceiling and +2% per level, MIR stops offering further levels at 150. A lower configured maximum stops new spending sooner.
- An imported **recipe productivity ceiling** of zero leaves no bonus available. Return to the previous supported ceiling or the engine default to resume paused research. The full Bob and Angel casting routes also pause above +300%. Check the research queue before restarting a paid level.
- On Factorio 2.0, check which Bob and Angel mods are enabled. In the tested Base setup without BobTech, only aluminium, copper-tungsten, gold, tin and titanium switches changed the available research. In the tested Space Age setup with BobTech and the full Bob and Angel selection, MIR offered neither Tin nor Zinc plate research. The new casting continuations in 5.0.67 require Factorio 2.1.
- Factorio 2.0 uses whole percentage points for these material bonuses. From MIR 5.0.67 the range is +1% to +32,766% per level. MIR keeps the whole points you requested and any higher point Factorio already awarded by rounding. For example, +1.49% gives +1%, +1.99999999% keeps +2%, and +53% gives the full +53%. Your original setting stays in your profile. The corrected rate also applies to earned levels.
- Factorio 2.1 stores material bonuses in steps of 0.01 percentage points, up to +100,000% per level. MIR keeps Factorio's conversion from the percentage you set to the bonus stored on each recipe. At a rounding boundary, +1.265% gives +1.27% and +0.495% gives +0.49%. Set at most two decimal places to pick a precise step. A +6.25% bonus reaches a +25% ceiling in four levels.
- **Keep an untouched save before changing Bob’s or Angel’s mods.** Update MIR with the original selection and settings first. With the tested full and direct Bob selections, each process keeps its own earned levels and paid science. Research for an inactive process is paused. Restore the original selection and queue it again to finish the remaining science. If an older MIR update or mod switch already lost payment, go back to the backup from before that switch.
- When changing between earlier BobTech and Bob-only selections, keep a copy with the original mods. Some older tin stages shared a name across different recipes. Remove MIR itself only after keeping a backup that still loads with MIR and the original providers.
- A startup switch can cover several mod combinations. In the Research Library, choose **Research → Show → Not added** to see which materials your setup lacks. Other mods can change the recipes, their unlocks or who supplies the bonus. An unsafe route can pause research. After the route returns, check for parked work and queue it again if needed.

### Board productivity with Bob and Angel

- With the full Bob and Angel selection on Factorio 2.0 Space Age or 2.1 Base or Space Age, complete **Electronics** for the Wooden board and Basic circuit board upgrades. Unlock the **Advanced processing unit** for the Multi-layer circuit board and Advanced processing unit upgrades.
- Each technology starts at level one and can continue through the recipe's useful productivity levels. The early boards start at 200 units per pack and give +2% per level with automation and logistic science. The advanced products start at 1,000 units per pack and give +5% per level with automation, logistic, chemical and production science.
- Each family has a startup switch and controls for the effect, base cost, linear increment, growth, research time and maximum level. A maximum of zero removes the player limit.
- Another mod can change a recipe, its unlock or its productivity owner. Check **Research → Show → Not added** in the Research Library for withheld offers in the full selection. Keep an untouched save before changing mods or ceiling settings.

### Productivity providers and preferences

- On Factorio 2.0.77, a 0.01% recipe-productivity reward in an unmodded Base research family can still resolve to zero. The minimum for multi-stage material research above applies only to those material families.

- Use this additional caution only for a Factorio 2.0 save from MIR 4.7 with overlapping productivity from a known provider when you plan to change that provider, MIR's preference or relevant startup settings, especially as part of a move from Factorio 2.0 to 2.1:

1. Keep the original Factorio version, enabled mods and startup settings.
2. Upgrade the copied save to the matching MIR 5 package.
3. Inspect research and effects, save the copy and reload it.
4. Only then change the provider, preference, settings or Factorio version.

- When the earlier productivity preference is uncertain, MIR keeps the loaded research and lists the affected adjustment in its report.

### Mining-drill productivity

**Mining-drill manufacturing productivity** produces extra drill items when you craft the listed recipes. For the resource output of a placed drill or pump, check **Mining productivity** and the rules of the installed mods. In Space Exploration, core miners and core-miner add-ons can have their own extraction rules.

### Removing Space Is Fake on Factorio 2.0

On Factorio 2.0.77, MIR 5.0.22 admits a direct upgrade from MIR 5.0.3 that removes Space Is Fake 1.0.60 and its unused cr-commons 1.0.27 dependency. This requires the unchanged official Space Age mods, default worker cargo settings and no earned, current, queued or parked repeating worker cargo research on any force.

For a save outside that direct route, keep Space Is Fake installed for the first load. An accepted load with the original selection and settings lets MIR record the worker research contract before you remove the mod.

1. Keep the original save. Load a copy with the same Factorio version, add-ons and startup settings. If you are upgrading MIR, make that the only mod update in this load.
2. Check the current research, paid progress, queue and earned bonuses. Save under a new name and exit.
3. Remove Space Is Fake and load the new save with the MIR version and startup settings from step 1. Keep any shared dependency still required by your other enabled mods. Check the queue and bonuses again before replacing your working save.

The staged upgrade from MIR 5.0.3 to 5.0.18 preserved queued mining and plastic research, unfinished progress and earned recipe bonuses. A separate replay from MIR 5.0.3 to 5.0.23 kept paid worker cargo at its original price and let ordinary labs finish the level after removing Space Is Fake 1.0.60 and cr-commons 1.0.27. Both replays used Factorio 2.0.77. The combined 5.0.23 upgrade and removal on the paid save stopped before saving. [Paid worker cargo replay](https://github.com/Julesc013/more-infinite-research/issues/446#issuecomment-7122084174)

### Upgrading MIR 4.7.20002 with Space Exploration

On Factorio 2.0.77 with Space Exploration 0.7.57, keep MIR and add-on updates in separate loads when the save has earned or unfinished worker cargo research.

1. Keep the original save, its startup settings and the exact add-on ZIPs. Preserve locally modified add-ons even if their version numbers stayed the same. Work on a separate copy.
2. If you have already saved the add-on update successfully under MIR 4.7.20002, use a protected copy of that save with its matching mods and settings for the MIR upgrade. Otherwise try the MIR upgrade with the original add-on selection and exact MIR settings.
3. Check the cargo bonus, current research and queue. If the upgrade succeeds, save the copy under a new name and cold-load it before making a separate add-on change. If the upgrade refuses, keep the original and its previous selection.

The staged procedure preserved paid worker level 9, completed levels 9 and 10 in the lab and held the cap at 10 in the tested Space Halls Fix profile. The legacy `/mir-worker-storage-recovery prepare` procedure covers a different worker contract. [Staged Space Halls test](https://github.com/Julesc013/more-infinite-research/issues/446#issuecomment-7093996018)


#### Preserve a modified science price

If an add-on changes the price while worker cargo research is paid or queued, keep the old add-on active until you have prepared the copy. The witnessed procedure records the old price while Factorio still exposes it.

For the MIR upgrade with the original add-ons still installed, use the 5.0.37 preparation tools and the Factorio 2.0 ZIP. The tested Linux route starts from MIR 4.7.20002 on Factorio 2.0.77 with Space Exploration 0.7.57. It preserved the old price and paid work through ordinary lab research and two cold loads. Keep the original save and the preparation helper. Check the worker price, cargo bonus and research queue on the upgraded copy. [One-command upgrade](development.md#upgrade-a-space-exploration-save-in-one-command) · [5.0.37 downloads](https://github.com/Julesc013/more-infinite-research/releases/tag/v5.0.37) · [Verified worker replay](progress.md#ordinary-lab-payment-after-5037-space-exploration-recovery)

To prepare for an add-on change, use the witnessed procedure below.

1. Create the preparation mod with the exact original archive selection, saved mod checksums and observed formula. Follow the [preparation commands](development.md#prepare-a-witnessed-legacy-worker-save).
2. On a copy in MIR 4.7.20002, enable the preparation mod, run `/mir-prepare-legacy-worker prepare`, save under a new name and exit. Open that copy in MIR5 with the same preparation mod, old add-on and startup settings.
3. With the old add-on still enabled in MIR5, run `/mir-prepare-legacy-worker prepare-addon-change`. Save another copy and exit. Open that copy with the new add-on and the same preparation mod.
4. Keep the preparation mod enabled until the old-priced work has finished and ordinary worker cargo owns the earned levels again. Check the price, cargo and queue before replacing your working copy.

### Preparing worker cargo research before adding a provider

- First upgrade a copy with the protected original's previous enabled mods and exact MIR settings, then save separately before changing a provider or settings. MIR 5.0.12 transfers admitted default worker cargo history automatically to permanent native research on Factorio 2.0 and 2.1. The legacy preparation command is not needed after that transfer.

- The legacy procedure below was tested before permanent worker ownership. Once the save has a permanent owner, use a preparation procedure that explicitly covers its provider and research state. MIR cannot infer erased levels or progress from an older, unknown or already-clamped save. Keep the protected pre-change original; do not grant levels manually to bypass a refusal.

- The legacy procedure below applies only to compatible older MIR default-source sessions that provide the command and have no permanent-owner record. It covers the ordinary Base-game and Space Age worker cargo contract beginning at level 4. K2, Space Exploration and other overhaul preparation are outside this legacy recovery scope; their ordinary public research is retained. A different authored worker contract has an empty supporting holder and cannot be prepared.

- The named Factorio 2.1.23 test adds Secretas 1.0.38 to a prepared copy, preserves earned bonuses and current/queued/suspended work, completes further research, and passes two cold reloads. Legacy preparation on Factorio 2.0 and the full Ferrum profile remain unqualified; keep the protected original and test a disposable copy.

1. Keep the protected original save, previous enabled mods and exact MIR settings. Use a compatible older default-source copy without a permanent-owner record before adding the worker cargo provider.
2. Run `/mir-worker-storage-recovery prepare`. It checks every force and the native research contract before moving earned and unfinished work to supporting native research. A refusal leaves the original recovery path necessary; do not grant levels manually.
3. On success, save under a new name and exit immediately. Do not research the reset public worker level 4 or otherwise continue that preparation session.
4. Add the intended finite worker cargo provider while retaining the MIR settings, including its worker enable switch and level cap. Load the prepared copy and check cargo capacity, all forces, unrelated current progress and queue order before saving and reloading it.

- An already-clamped save cannot prove the lost old level or progress. Return to a protected pre-change original copy; installing MIR and a new provider together does not perform this preparation. Adding MIR to an existing provider or upgrading with the same provider does not grant that provider's finite stages.
- Only the old queued occurrences or detached partial level may finish at the matching old cost; the supporting research then stops. Use `/mir-worker-storage-recovery resume <force-name>` to append detached partial work while keeping the current unrelated research. Originally disabled work retains its lock and cannot be resumed by this command.
- Keep the worker cap and enable setting unchanged during preparation, provider entry and while any preserved work remains. After provider entry and retirement of all preserved work, ordinary cap and enable changes are allowed without changing its earned native benefit. Changed research costs, science, effects or prerequisites still refuse. The prepared procedure below covers the verified provider removal and reinstall. Factorio's native research merge rules determine what survives when forces have independent partial levels.

### Removing or reinstalling a worker cargo provider

The prepared removal and reinstallation were verified on Factorio 2.1.25 with Planet Ferrum 0.1.5 and PlanetsLib 2.4.0. Use a MIR build that includes the `prepare-removal` command.

1. Keep the original save and its mod versions and MIR startup settings. Load a copy with the provider still installed.
2. Run `/mir-worker-storage-recovery prepare-removal` as an administrator. MIR records the provider's earned cargo, unfinished research and queue positions, then pauses the game. To abandon the preparation while the provider is present, run `/mir-worker-storage-recovery cancel-removal`.
3. Save the paused copy under a new name and exit. Disable the provider and any dependencies that the remaining mods no longer use. Load the prepared copy with the same MIR version and settings. Check the earned cargo and remaining research queue before saving under a new name.
4. To resume the provider's unfinished work, reinstall the same provider and dependency versions with the same MIR settings. Load a copy of the latest save. The provider's research returns with its original price and progress alongside research completed while it was absent.

If a provider prerequisite is unavailable after reinstalling, MIR keeps the affected research at its saved price and progress. Once the prerequisite is available, use `/mir-worker-storage-recovery resume <force-name>` as an administrator to restore the parked queue entries. A prerequisite already earlier in the queue can finish in the normal order.

If either transition refuses, keep the corresponding pre-change save and its previous mod selection. The protected save is the source of the paid work and earned cargo.

### Overlapping weapon-speed research

- MIR keeps a compatible external infinite weapon or laser chain under its original owner's control. Starting in 5.0.60, MIR checks dedicated-category coverage against the selected infinite owner, including when its first level differs from the vanilla chain. A finite foreign level by itself does not replace dedicated infinite research. A hidden owner, a hidden direct prerequisite or a cancelling effect leaves the separate dedicated option available on a fresh world if that option is enabled in startup settings. The external infinite row and its script-controlled unlocks remain under the other mod's control. Check the original mod selection, the research's owner and its science requirements if the expected dedicated research is unavailable. [Compatibility contract](../spec/compatibility.md#shared-native-continuation-admission-in-5060)

- MIR separates electric and Tesla contributions when an admitted owner covers one category of their shared research. Published 5.0.4 introduced this preservation behavior. The later development replay checked earned contributions, queue and paid fractions under its recorded settings. Different prices, science or mod selections need their own verification. Keep the protected original and its matching settings if the old paid category selection cannot be established. [Published changelog](../CHANGELOG.md) · [Recorded replay](progress.md#development-electric-and-tesla-credit-replay-2026-11-30)

### Restoring a dedicated weapon option

Factorio can retain a disabled research flag when you update an existing save, even when MIR now considers the technology available. On a backup copy with the original mod selection and startup settings, an administrator can restore one eligible MIR rocket, cannon or flamethrower option for a named force. Run the command with the technology ID and the force name. For example, the default force is usually `player`.

```
/mir-native-continuation-recovery restore-dedicated recipe-prod-research_rocket_shooting_speed-1 player
```

This changes the selected availability flag only. It preserves completed levels, modifiers, queued or unfinished work and other forces. The command refuses externally created research, current hidden or disabled prototypes, an existing cap record, an exhausted cap, active native preparation and Discovery Tree-controlled availability. Electric and Tesla research continue to use their own paid-effect handling. If a known provider owns availability for the force, leave its flags alone and follow its recovery instructions. Check that the intended option is available before continuing and reopen the Research Library if necessary.

### Inserter capacity prices

On stock Factorio 2.1, the default level 8 price is 914,488 research units. MIR keeps that price because changing it during an upgrade can erase science already spent on the level.

For a **new world**, open **Settings → Mod settings → Startup**. Under Infinite inserter capacity, set both **level-1 cost coefficient** (`mir-cost-base-inserter-capacity-bonus`) and **exponential multiplier** (`mir-cost-growth-inserter-capacity-bonus`) to `0` where available. Leave **additive cost per level** at 0 for this example. On stock Factorio 2.1 the selected prices are 400 and 600. Level 8 then costs about 900 units and each following level costs 1.5 times as much. Overhauls and research cost multipliers can change these prices.

On an existing world, check every force for affected research with paid progress, including progress saved after switching topics. Finish that research before lowering its price. Then try the settings on a separate copy. Factorio can discard paid progress when a level's new price is lower than the amount already spent. Keep the existing settings if there is paid work you want to preserve. Factorio 0.13 and 0.14 have a fixed inserter capacity price.

### Why a price can differ from the setting

- For an extension that begins at level 8, a positive level-1 cost coefficient grows seven times before the first MIR level. On stock Factorio 2.1 at normal map price, changing only the inserter coefficient to 0 gives about 2,000 units. Changing only the multiplier to 0 gives about 3,417. Set both to 0 for about 900. A multiplier of 1 stops exponential growth.
- For Space Age steel, plastic, processing unit, low density structure and rocket fuel productivity, the stock first level costs 1,500 units with the three price settings left at their defaults. When an override is supported, changing any one of base, additive cost or multiplier uses all three MIR values together. Setting only the multiplier to 1.5 can therefore raise the first price to 8,000. To return to native pricing, restore all three defaults and check imported overrides.
- On Factorio 2.0 and 2.1, open **Research Library → Settings → Research settings** and select the research. When one visible technology matches, MIR shows the current level, research units, science packs and time for your force. The count already includes any applicable map multiplier. Hover over a setting to see its source. A valid imported value takes priority over a direct edit, even when the imported value is zero.
- Select **Refresh observations** before changing costs. Active and saved work estimate the research units already credited toward this level. Actual science pack consumption can differ. A queue entry alone does not mean you have paid. If the result is unavailable, keep the current terms until you can check in the research screen. Each force and each world needs its own check.
- Before switching profiles, keep a full export and the original profile string. Clearing **Import MIR settings profile** restores the underlying direct settings for every imported key on restart. Check other worlds using those settings too.

### Changing mod-extended native research

Since 5.0.60, MIR keeps valid finite research supplied by other mods on Factorio 1.0, 1.1, 2.0 and 2.1 and starts its own research at the next connected level. Use the procedure that matches your save.

| Situation | What to do |
| --- | --- |
| Adding or updating only MIR | Open a backup copy with the same Factorio version, other mod versions and saved startup settings. Check research and reload before making a separate change. [First upgrade](#first-upgrade) |
| Updating a Base-only 5.0.59 save from Factorio 2.1.23 to 2.1.25 with 5.0.61 | Keep the original startup settings. Open a backup copy and check paid progress and the queue before adopting it. [Exact upgrade evidence](../spec/evidence/mir561-stock-base-load-reproduction.json) |
| Updating a prepared 5.0.20051 Space Exploration save | Use the original helper and receipt to resume the local upgrade. Keep Factorio 2.0.77, Space Exploration 0.7.57, the other mod versions and the recovered startup settings. [Prepared Space Exploration update](#updating-a-prepared-space-exploration-save) |
| Changing a provider after upgrading MIR | You can change the provider and review the loaded research. Before you change mods, keep a backup with the old versions and settings. Use the preparation steps below for supported transfers. |
| An overhaul update removes a research level or changes what it does | Finish paid work first if possible. If the new research line is incompatible, MIR may skip extending it. Factorio can discard levels and queued or paid work before MIR can inspect them. **View changes** identifies the affected research. Reinstalling the mod alone may leave the research reset. For the original progress, reopen the backup with the original mods and settings. |
| Changing modern worker cargo providers | Use the cargo-specific procedure for [addition](#preparing-worker-cargo-research-before-adding-a-provider) or [removal and reinstall](#removing-or-reinstalling-a-worker-cargo-provider). |
| Removing MIR, saving, then reinstalling | Try it on a separate copy. Factorio can discard earned levels and paid work when the corresponding technologies disappear. Reinstalling MIR uses the state still present in the converted copy. Keep the original with MIR installed if you want to recover that research. |
| Recovering after a refusal | Reopen the protected original with its matching mod versions and settings. Keep the refused copy and its log for diagnosis. |
| Starting a new game | Choose the mods before creating the save. Old-save preparation is only for changes to a saved research history. |

When the research report lists a changed mod selection, the versions come from Factorio's load event. If you want to compare the old research, open the original under its recorded Factorio version, enabled mods and startup settings. You can send the prior MIR version, Factorio log, mod list and startup settings through [Safe diagnosis](#safe-diagnosis).

For a later provider change on a save running a MIR build that includes this command:

1. Keep the original save, mod archives and startup settings. Load a separate copy with its existing selection, not the proposed new one.
2. As a game administrator or on the server console, run `/mir-native-continuation-recovery prepare`. This records the native continuation terms and research state while they are still observable and pauses the game. If only one clearly identified family will change, for example weapon shooting speed, use `/mir-native-continuation-recovery prepare weapon-shooting-speed`; omit the family list to prepare all supported continuations, or list the affected families separated by commas.
3. Save the paused game under a distinct name without advancing the simulation. Exit, change the mod selection, and load that copy once. Inspect earned bonuses, levels, remaining paid progress, queue and disabled research before saving a new copy and reloading.
4. To abandon preparation while still using the unchanged original selection, run `/mir-native-continuation-recovery cancel` to restore the original pause state. If loading refuses an unobserved or invested changed identity, return to the protected original selection. Do not reset research, alter levels, or assume an empty-looking destination proves the original was empty.

This command admits a changed route only when the earlier rights are accounted for. It cannot reconstruct arbitrary historical costs, refund research or transfer invested work between incompatible identities. A refused older save that cannot first load 5.0.60 with its original route needs its exact former mod versions, settings, save and error for a targeted migration. For modern worker cargo, continue using the separate [worker recovery procedure](#preparing-worker-cargo-research-before-adding-a-provider); its paid cargo and queue transfers remain the established technology-specific operation.

### Same-edition and historical upgrades

- Recorded same-edition cases cover retained research, effects, partial work and reload behavior for the normal Factorio families. The observed 2.1 cases include Base and selected Space Age content; the observed 2.0 cases include Base and a selected provider/preference boundary. Earlier editions have narrower historical state coverage. Treat a different modpack, setting, provider or DLC change as its own case.

- MIR preserves earned levels when a cap later limits future work. It only reverses a disablement it recorded itself; another mod can independently change a technology's availability. Hidden supporting technologies can preserve historical investments and should not be removed as cosmetic clutter.

- On Factorio 2.0.77, an update that adds technologies can re-enable script-disabled research with no recorded owner. Check any research locks you rely on when testing the upgrade on a copied save; MIR cannot reconstruct the missing ownership.

- Use the Research Library on Factorio 2.0 and 2.1 to inspect research, queues, settings and availability. Search, filters and language preferences are personal. The Library uses Factorio's built-in research queue; it is not a second research planner.

## Observed same-edition upgrade cases

| Factorio family | Recorded player-facing boundary |
| --- | --- |
| 2.1 | Base and selected Space Age research, queued or detached work, new research, save and reload. |
| 2.0 | Base research and saved work, plus a selected provider/preference transition. |
| 1.1 and 1.0 | Retained research/effects, queue or partial work where supported, useful follow-up research and reload. |
| 0.13 through 0.17 | Historical mining/state preservation within each engine's capability subset. |

- These are scoped observations, not universal modpack, provider, multiplayer or performance guarantees. See [progress](progress.md) for technical qualification detail.

## Requested published cross-edition routes

- The four published cross-edition routes above are closed within their recorded scopes. Keep direct mod upgrades, engine changes, DLC changes, provider changes and startup-setting changes separate so a problem can be identified safely.

- When a route is outside those scopes, preserve the original save and ask for support before changing more than one variable. Use an intermediate engine or MIR release only when the engine requires it or the recorded upgrade procedure specifies it.

## Continuing Krastorio 2 Spaced Out material research

With Krastorio 2 Spaced Out and Space Age, silicon, glass and rare metals productivity each have a technology that ends at level 3 and a separate continuation that starts at level 4.

To make a material's research unlimited, enable it and set its maximum level to `0` in MIR's startup settings. Load the save with MIR enabled. After finishing the first three levels and unlocking Space Science Pack, select the level-four continuation in Factorio's research tree.

## Researched planet still locked

- MIR preserves ambiguous locks rather than deciding that another mod was wrong. If you deliberately need a one-time repair for an official Space Age planet on Factorio 2.1 with Space Age enabled, use a copy of the save and first confirm that no enabled mod intends the lock.

- Lua console commands disable achievements for that save. This example checks the current player's force and Vulcanus only when its researched technology contains the matching native unlock effect:

```lua
/c local f=game.player.force; local n="vulcanus"; local t=f.technologies["planet-discovery-"..n]; for _,e in pairs(t and t.researched and t.prototype.effects or {}) do if e.type=="unlock-space-location" and e.space_location==n and not f.is_space_location_unlocked(n) then f.unlock_space_location(n) end end
```

- Replace `vulcanus` with `gleba`, `fulgora` or `aquilo` for another official discovery. On a server, replace `game.player.force` with `game.forces["force-name"]` for the intended force. If the technology has no matching effect, the command does nothing; keep the save and report the configuration instead of granting research manually.

## Recovery from the 4.2.1 incident

- This is historical recovery guidance, not an MIR 5 upgrade result.

- Upgrade directly from MIR 4.2.0 or 4.2.1 to the [4.2.2 hotfix](https://github.com/Julesc013/more-infinite-research/releases/tag/v4.2.2); do not install 4.2.1 as an intermediate step.
- Keep the original save and a pre-update backup.
- If you saved after 4.2.1 removed research, load a copy of the pre-update backup directly with 4.2.2. Reinstalling a definition cannot recreate levels or bonuses already erased from a resaved file.
- Do not remove MIR or downgrade an already-resaved factory as an assumed recovery.

- See [issue #621](https://github.com/Julesc013/more-infinite-research/issues/621) and the [hotfix notes](https://github.com/Julesc013/more-infinite-research/releases/download/v4.2.2/release-notes.md) for the historical fix.

## Safe diagnosis

- Use the [bug report form](https://github.com/Julesc013/more-infinite-research/issues/new?template=bug.yml) for crashes, loading failures and mod compatibility problems. Describe what happened and what you expected. You do not need a complete diagnosis or a repeatable case to report it.

- The [support collector](../SUPPORT.md#collect-the-available-files-in-one-zip) gathers available engine logs, the mod list, installed MIR identities and existing MIR exports into one local ZIP. It works when startup fails before MIR can export anything. Exact mod settings and a selected original save can be included explicitly in the same collection; review those private inputs before sharing.

- We retain supplied evidence with the case and own reproduction, reduction and verification. Keep the original save and matching selection; you do not need to remove mods one by one or test speculative releases to complete a report. A reduced test or diagnostic change does not close an unresolved original configuration.

- Add Factorio/MIR versions and relevant mods if known; “not sure” is fine.
- Give reproduction steps if you have them. Preserve the original save and matching mods/settings, and use a copy for further testing.
- Optional: attach error text, a screenshot, `factorio-current.log`, a settings export or a small save. Check attachments for personal information before sharing.

- On Factorio 2.0/2.1, Library **Export Settings** creates a full settings profile that can help with configuration problems. If the game fails before MIR loads, send the engine log or error text instead.
- **Export Compact** omits settings equal to their defaults. On import, omitted keys keep the receiving installation’s own settings, which can differ even on the same version. Use the full export to reproduce the effective values of shared settings.
- Use `/mir-settings-export` or `/mir-settings-export compact` for the same exports in Factorio’s console. Enter `/help mir-settings-export` for syntax.
- Find the settings file at `script-output/more-infinite-research/settings/mir-settings-profile.txt` in Factorio's user-data folder.
- Check a shared string with `/mir-settings-import-check <profile-string>` before choosing to use it.
- To apply it, paste the string into the `mir-settings-profile-import` startup setting and restart Factorio.
- Exporting and checking a profile never applies settings or changes research. Profiles do not back up other mods, map settings or research.

- **Export Diagnostics** or `/mir-diagnostics-export` replaces the latest support report at `script-output/more-infinite-research/mir.log` and exports the full settings profile.
- Diagnostics list active mod names and versions up to the report limit and show how many entries were omitted.
- In Library **Help**, **Startup settings** and **Omission reasons** choose the preview/report sections for your player. Omission reasons cover the current authored Availability facts. **Refresh observations** updates the snapshot and **Select text to copy** selects it; neither writes files. **Export Diagnostics** always writes the full settings profile separately, even when its inline report section is unchecked.
- Attach `factorio-current.log` separately for startup or crash problems; MIR cannot copy the engine log.
- File-write errors leave gameplay unchanged. A partial export may still leave its already-written settings file.

- Exports stay local and are never uploaded automatically. Review them before sharing: settings metadata can include your player name, and engine logs can include usernames and local paths.

## Support limits

- On Factorio 2.1.23, MIR 5.0.2 can stop at `MIR5 K2SO material catalogue: kr-glass changed` with Krastorio 2: Spaced Out and Crushing Industry. [MIR 5.0.3](https://github.com/Julesc013/more-infinite-research/releases/tag/v5.0.3) fixes the [reported failure](https://github.com/Julesc013/more-infinite-research/issues/1651) in the tested reduced selection. The reporter's complete 564-name mod selection remains unverified; keep the original save and matching mods/settings when upgrading.

- A [Factorio+ startup report](https://mods.factorio.com/mod/more-infinite-research/discussion/6b1a04f4e8ce543633b7c16f) identifies duplicate `weapon-shooting-speed-7` on the 5.0 line. See the [tested Factorio+ combinations](#tested-mod-combinations) for the pinned native startup and ordinary research results. The reporter's exact selection remains unknown. Factorio+ 2.9.5 is also incompatible with Factorio 2.1.26's removed `fuel_category` item property even without MIR. Keep the original save and startup settings, and use the [prepared native-change procedure](#changing-mod-extended-native-research) instead of changing paid levels or removing MIR as a generic workaround.

- When another mod already provides an infinite native research chain, MIR preserves that research. The Library explains when MIR's settings do not control it. On Factorio 2.1, Muria keeps its finite weapon-speed levels 7 and 8; MIR adds infinite research from level 9.

- MIR 5.0.8 restored research-speed level 8 after another mod's finite level 7 in the tested Factorio 2.1.23 setup. For the first older-save upgrade, keep the same non-MIR mods, their versions and startup settings. Review the upgrade report if shown, save a separate copy and reload before making later changes. If the report identifies an unknown earlier owner, its historical adjustment may need the original save and matching mod selection.

- Adding or removing Muria replaces weapon-research identities. The MIR 5.0.21002 tests refused those changes on the tested save. Keep the original save and check weapon research in the upgraded copy. Starting with both mods or first installing MIR alongside Muria has separate qualification. [Tested Muria profile](../spec/evidence/muria-provider-refusal-native-chain-r01.json)

- With Discovery Tree, ordinary Library lists, search, details and queue labels follow each force's discovery state. Private earned-research holders stay internal. Before removing Discovery Tree, follow its own instructions: select **None** and turn off its essential-tech option. MIR does not reveal all hidden research on removal.

- Factorio can reset whether individual technologies are enabled when an upgrade changes research prototypes. If a technology controlled by another mod changes unexpectedly, keep the upgraded copy for diagnosis and reopen the original with the previous engine, mods and startup settings. The technology's owner needs the state from that original configuration to restore its setting reliably. [Factorio migration behavior](https://lua-api.factorio.com/latest/auxiliary/migrations.html#lua-migrations)

- MIR does not claim universal modpack support. Results apply to their actual Factorio version, MIR package, mod set, settings, save and action. A safe outcome may be a workaround, a request for a reproducible save, a documented limitation or a refusal to change ambiguous saved state.

## Performance claims

- Release measurements apply to the recorded packages, engine versions, mod selections and workloads. For the first MIR 5 stable release, see the [5.0.58 acceptance record](progress.md#first-stable-5058-exact-freeze-and-reviewed-acceptance).

- Whole-game startup, save loading, Library use and factory simulation are separate measurements. A successful load, a smaller package or one quick scenario is not a general performance result. See the release notes for known limits. Detailed test records are in [developer progress](progress.md).
- For startup investigations, keep total responsive-menu time, matched added delay and approximate stage intervals separate. The [offline timing guide](startup-diagnostics.md) explains what retained engine logs can show. `mir.log` remains a support snapshot; attach the engine log separately. Internal checkpoints, when needed for a diagnostic reproduction, do not provide a loading-screen progress bar or a reliable time-remaining estimate.
