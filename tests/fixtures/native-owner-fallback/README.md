---
title: "Named unknown-cost fallback fixture"
status: prepared
applies_to: "MIR unpublished 5.0.11 F210 qualification"
audience: developer
doc_type: reference
owner: mir-maintainers
last_reviewed: 2026-11-09
supersedes: []
superseded_by: []
---

# Named unknown-cost fallback fixture

- Recover the existing eligible C503 r02 case: one unknown-polynomial foreign steel owner and one independently authored uncovered steel recipe. [The definition](definition.json) retains exact original paths, hashes, expectations and remaining admission checks; [the original review](../../../spec/evidence/candidate503-fallback-native-aero-review-r01.json) remains scoped to its actual old execution.
- Preserve all behavior. Only strict MIR and fixture version pins change to `5.0.21011` and `0.2.0`; the three helper Lua bodies are unchanged. The original invalid r01 producer and its failure remain historical evidence.
- Stage `control.lua` as the scenario actor. Package only the four files in `helper/` as `mir-fixture-native-owner-fallback`; that mod has no control stage. Do not package this parent directory or execute the actor twice.
- Expect configured cost `2/3/1.25`, one-second time and 17% reward; one actual lab completion grants only the named fixture recipe its 17%, consumes two of each four science packs, stops the lab, saves and survives two read-only cold loads. Native steel/casting/bullet rewards remain unearned and the foreign control remains unchanged.
- Read raw Git members from one exact committed revision before staging. Windows working-tree line endings are not interchangeable with those source hashes.
- The [profile](../../profiles/native-owner-fallback-current-f210-2123.json) declares seven mods but deliberately has no archive hashes. It is preparation only. Black Glass must bind the final reviewed player, fixture, engine/API/data and existing controller, complete guarded composition and obtain independent admission before running it. No native, physical-manufacturing, arbitrary-settings, client, performance or stable acceptance follows from these files.

## Paid settings transition (prepared, not executed)

Use the same named uncovered steel producer, untouched original `helper/data-updates.lua` and `helper/settings-updates.lua`, [transition metadata](transition-info.json) as `info.json` and [transition actor](transition-control.lua) as `control.lua`. Do not include the historical 0.2.0 final-fixes assertion, which intentionally requires its other literal cost. Keep both original sources and their recorded hashes. The new variant independently checks both native prototypes and the exact loaded closure in actual control; the [host control](../../test_native_owner_fallback.py) checks both endpoint construction terms and the unchanged unknown-polynomial foreign owner. This is one fixture archive with the same MIR 5.0.21047 and Factorio 2.1.23 selection in both legs.

Use the existing `tools/write_mod_settings_dat.py` and `Invoke-NativeFixture.ps1` with the [single prepared selection](../../profiles/native-owner-fallback-paid-transition-f210.json), exact bound archive/profile/engine hashes and the existing guarded storage/lease procedure. The same-process durable staged archive owner lends its `-LibraryLock`; the runner restores each activation before the owner restores the archives. The file-settings admission names this exact case/engine; bind separate `settings_sha256` fields to the two generated settings files. Supply `ips-cost-base-research_steel=4`, `ips-cost-linear-increment-research_steel=4`, `ips-cost-growth-research_steel=1.25`, `ips-research-time-research_steel=1`, `ips-effect-per-level-research_steel=17` for the source. The successor settings file differs only in base `8`; use the protected completed source save via `-InputSavePath` and its exact SHA-256, and verify the successor's originally saved settings/roster. Run case `native-owner-fallback-paid-transition` and the existing initial/reload marker path. Each leg saves `mir5-native-complete` and has two read-only cold reloads. The actor's host compile is syntax-only; no native job has been admitted yet.

Independent expected work: source level one is four units and ordinary lab payment consumes four of each of four packs, granting +17% only to the residual recipe. Source level two is ten units; two units active are explicitly seeded at 20%, one unit parked on another force is seeded at 25% of its four-unit level one, and unrelated active research is seeded at 42%. The successor must retain the earned effect, each original paid-unit numerator, identities and ordered queues while the intentionally changed prices become 15 and 8 units. Thus active progress is 2/15 and parked is 1/8, not unchanged fractions. The next ordinary player level requires 13 additional units and grants the second +17%; the parked/foreign frame remains unchanged. The fixture never overwrites successor paid progress, reads MIR private storage, or claims seeded work was lab-earned. A refusal or mismatch is adverse evidence; diagnose the native observation before changing any expectation or adding a product workaround. This is the named same-identity price transition, not an unrecognized foreign-owner transfer or unprepared historical mask recovery.
