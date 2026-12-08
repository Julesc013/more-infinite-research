---
title: "Ferrum detached-provider force lifecycle witness"
status: current
applies_to: "Exact published MIR 5.0.58 / Factorio 2.1.25, named Ferrum profile"
audience: developer
doc_type: test-fixture
owner: mir-maintainers
last_reviewed: 2026-12-09
supersedes: []
superseded_by: []
---

# Force lifecycle while the cargo provider is absent

This is one bounded WP-06/08/13 preservation witness. The previous [native provider removal/return](../../../docs/progress.md#prepared-worker-cargo-provider-removal-and-return-2026-11-25) and [force lifecycle after provider return](../../../docs/progress.md#ferrum-provider-work-through-force-reset-and-merge) remain separate actual results. This fixture forks the detached schema-1 absence stage, **before** restoration. The [exact published .58 r02 chain](../../../spec/evidence/ferrum-provider-absence-5058-native-chain.json) passed all 17 native stages and independent custody/readback on the named inputs; preparation or host controls alone are never native qualification.

## Immutable inputs

The actor and controller adopt the exact retained r03 scenario from [#2903](https://github.com/Julesc013/more-infinite-research/pull/2903#issuecomment-7370402308). Preserve the old executed bodies and result; do not relabel them as this witness. The old actor hash is `3E20098B7A25A0D0761C35E27C61788496E9430CC74B34501392E22F99003371`; the corrected r03 controller hash is `19C38B1C6682A4A0B665F993FE8B289331558AC1399A382850CC3A26BEBAB7C4`. The inspected old archive locators are in that execution's retained custody, not repo dependencies. The stable player ZIP is reused, not rebuilt.

| Input | Exact selection |
| --- | --- |
| Factorio | 2.1.25 headless, `63787C3E163C6CB78BA3886C2ED27C4605A357A02D18822C547110E16EFF2544`; Base, Elevated Rails, Quality, Recycler and Space Age at the engine's own version |
| MIR | `more-infinite-research_5.0.21058.zip`, `15BE14DCF6BF19A123CC5A663E99D3AF1D8F5AAACD3CEB46A05CA92B8879C7E2` |
| Provider phase only | Planet Ferrum 0.1.5 and PlanetsLib 2.4.0 (both omitted in absence) |
| Unchanged add-ons | Return Inserter 1.0.0, Spider Launcher 2.9.87, existing data-only `mir-fixture-cargo-prerequisite` 0.1.0 |
| Original protected save | `1037041A262321A30E698AD441AD51E724E2CA9117AA7F54D3B96E049C8D75A6` from the earlier provider addition |
| Retained actor-only seed | `provider-lifecycle-seed.zip`, `93E8E7ACA2CC0D3EC74F7BE300DA67D9F65CED4222DD4DC9C4CF9977EBA0DB0B`, 56 members |

Use `prepare_seed.py --source <retained-seed> --actor <reviewed-control.lua> --actor-sha256 <exact-hash> --output <fresh-save> --receipt <fresh-json>` on an admitted destination. It checks the original actor and archive hashes, substitutes only `provider-outgoing/control.lua`, verifies all 55 other member contents and the original archive again, and creates a provenance receipt. It never modifies the protected source or an existing output. The derived ZIP is a controlled diagnostic copy, not the reporter's original save.

## Reviewed execution

Use one exact archive per edition's direct library and the existing [governed native dispatcher](../../../docs/development.md#coordinate-native-execution-and-independent-review-through-github) and Linux write plan. Bind the controller, actor, derived save/provenance, exact old seed and original, selected binaries/archives, server controls, existing runner and storage plan by SHA-256 in the reviewed packet. The controller takes `-PacketPath <packet> -ExpectedPacketSha256 <hash> -Plan` for the read-only exact input and stage review. Actual execution requires the approved dispatcher/native resource context and exact direct-library restoration, not ad hoc launches. No copied dependency library or hand-edited save state is needed.

| Stage | Independent expectation |
| --- | --- |
| Prepare on the stable package, then remove both providers | Real MIR preparation and ordinary absent cargo payment consume 1,518 units of each of six packs; destination cargo 6, parked force cargo 5; unrelated physical-research head remains. |
| Fork untouched, merge, and reset copies | All start from the same immutable absent save. The server-only fixture emits `ready`, `before`, and settled `after`; one action per copy. Reset uses the native force reset and must clear old credit/paid work on that force, not the other. Merge destroys precisely the source and preserves destination research and the source lab under the destination identity, without summing research rights. A refusal or divergent frame stops the packet and is retained. |
| Reopen each absent successor | Independent `cold-absence` frame matches the saved post-action observation; no new action or save. |
| Restore the exact providers, then research | Destination resumes the original 18.75% of a 1,012-unit tier. Untouched source retains the gated 31.25% of a 1,518-unit tier and its parked ordinary work; only that arm exercises the actual existing MIR resume operation. Reset/destroyed rights never return. Ordinary destination lab completes the unrelated head and pays the old cargo remainder (823 of each of six packs within the existing native debit tolerance), earning cargo 7. Secondary lab inventory is not used. |
| Two cold readbacks per returned save | Same exact saved bytes independently opened; ordered queue/levels, flags, active/parked state, per-force identity, lab/inventory and payment frames match. |

The actor observes game-native research and only uses test-owned fixture prerequisites, laboratory input/speed/isolation and explicit native force operations. It neither reads/writes MIR's private records nor sets research progress, cargo bonus or earned provider levels. The old source's unrelated physical head is uninvested in this selected scenario; do not claim a paid foreign active-head witness, arbitrary provider replacement, unknown-history recovery, or reproduction of an unavailable original report. The existing [host control](../../test_ferrum_worker_storage_native.py) checks fixture admission, actor-only derivation and comparison shape separately from native outcomes. Keep the exact terminal, result, original/derived input hashes and adverse logs, verify exclusive library restoration, and retire only owned scratch after custody readback.
