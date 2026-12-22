---
title: "MIR 5.1 architecture review"
status: proposed
applies_to: "5.1 planning against 5.0.64"
audience: maintainer-and-contributor
doc_type: implementation-plan
owner: mir-maintainers
last_reviewed: 2026-12-22
supersedes: []
superseded_by: []
source_of_truth_for:
  - mir51-architecture-review
---

# Where MIR should become simpler

This is supporting evidence for the [completion plan](mir5-completion-plan.md#integration-order). That plan owns order and acceptance. The [architecture contract](../../spec/architecture.md) owns boundaries. Proposals below leave the released code and existing qualification requirements in force. Retire a proposal if its measured cost exceeds the saving or if its supposed common operation has two meanings.

## What changed during maintenance

Count physical lines including blanks and comments under `source/` at each published tag. Use `git ls-tree -r --name-only v5.0.64 -- source`, retain `.lua` paths and count lines in the corresponding Git blobs, repeating at each tag. The starting development commit is `a64f2f34936af1a8a56699bdb417298a5cd30e18`. Its player tree matches 5.0.64. The earlier intake in the completion plan remains a historical measurement.

| Tag | Lua files | All Lua lines | Runtime | Research | Compatibility | Generator | Continuation history |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 5.0.59 | 165 | 45,194 | 17,777 | 10,031 | 13,978 | 143 | 0 |
| 5.0.60 | 171 | 47,418 | 19,338 | 10,219 | 14,419 | 143 | 1,246 |
| 5.0.61 | 171 | 47,476 | 19,396 | 10,219 | 14,419 | 143 | 1,304 |
| 5.0.62 | 174 | 48,568 | 20,385 | 10,219 | 14,513 | 143 | 1,431 |
| 5.0.63 | 176 | 48,569 | 20,679 | 10,321 | 14,118 | 143 | 1,431 |
| 5.0.64 | 176 | 48,755 | 20,767 | 10,396 | 14,118 | 143 | 1,447 |

The three directory columns are subsets. Generator and continuation history are individual files within them. Runtime accounts for 2,990 of 3,561 net new lines (84%). Besides `native_continuation_history.lua`, bootstrap grew by 357, migration reporting by 281 and worker storage by 274. The finalizer grew by one. A file-size rule could conceal complexity elsewhere. These deltas point first to preservation and recovery. They cannot establish why an author chose a boundary or whether any given line is redundant.

The earlier betas tell a different part of the story. The [initial canonical Generator](https://github.com/Julesc013/more-infinite-research/commit/c7c815d831c434a45d1965fe7e4acc1f0de3786d) already received native tables. Its later edits on the development history improved [collision diagnostics](https://github.com/Julesc013/more-infinite-research/commit/cd0abb121572b67468883497612f890f14fb02cb) and [error classification](https://github.com/Julesc013/more-infinite-research/commit/bee38b3c8eb734a9f32b4abbd02131cd0bc1c554). Review upstream responsibilities even where this file is unchanged.

| Selected source file | 5.0.0 | 5.0.28 | 5.0.58 | 5.0.64 |
| --- | ---: | ---: | ---: | ---: |
| `research/generator.lua` | 128 | 143 | 143 | 143 |
| `data-final-fixes.lua` | 265 | 497 | 513 | 514 |
| `research/modern.lua` | 480 | 685 | 686 | 635 |
| `compatibility/modern_catalogue.lua` | 1,173 | 1,412 | 1,463 | 1,403 |
| `api/v1/data.lua` | 340 | 335 | 335 | 335 |

The finalizer grew by 249 lines from the first public beta. Of these, 232 were already present as net growth by 5.0.28. It holds consequential family decisions. The immediate question is which decisions it can stop making. Moving everything into the Generator would retain the same complexity and mix distinct stages.

In 5.0.64, worker storage (4,478), the Library controller (3,555) and native credits (2,151) make up 10,184 of 20,767 runtime lines. A literal `require` scan of source-local dotted module names finds 411 distinct caller/target pairs and 79 files with one apparent caller. It misses dynamic, SDK and engine entry points. Never use zero or one caller alone as permission to delete.

A second screen trims lines, skips blank and `--`-prefixed lines and counts each position covered by a repeated window of ten remaining lines once. Of 42,961 substantive lines in 5.0.64, 1,604 participate in a match, down from 1,606 in 5.0.59. Requiring at least one match in another file leaves 879 positions in 21 files. Four modern catalogue variants account for 580 of those and runtime for 88. Neither screen found a match in the three largest controllers. For those, trace who observes the same queue, interprets a payment or decides whether a write is safe. Preserve intentional differences in authored balance and independent historical fixtures.

## Decisions by responsibility

| First experiment | Change to try | What must survive or stop the change |
| --- | --- | --- |
| Generator and finalizer | Keep local validation and publication together. Both `research/modern.lua` via the finalizer and `api/v1/data.lua` already reach `generator.install`. Trace their upstream construction for one infinite recipe family. Move common assembly of resolved native units, effects and prerequisites into the same Generator file if that removes an implementation. Leave a separate helper only for distinct dependencies or reuse. | Keep target and provider admission, public argument validation, historical reconstruction and runtime out. Compare the whole admitted output and refused writes, imports and allocations across reduced and modern editions. Do not reward moving orchestration behind a one-line façade. |
| Gear construction | `compatibility/gear_bindings.lua` validates and copies a selected recipe list. `research/productivity.lua` copies the binding again. The finalizer can then replace the science list. Resolve the selected science and recipes first, check once per trust boundary and build one detached native result. Try folding the small Base, Space Age and K2SO facts into the selected branch. Retain K2 Base's distinct preflight. | Run missing recipe, malformed input, partial K2SO, Bob/Angel science, disabled and alias-mutation cases. Keep the current leaves where package exclusion or inactive loading is cheaper. Remove the forwarding `productivity.cost` only after checking all consumers and public paths. |
| Space Age scripted effects | Share the item and technology validator and agriculture construction in `compatibility/space_age_scripted_effects`. Express each spoilage pack set and diagnostic context as selected facts. Try a single owner for selection and assembly. | Preserve K2SO's omissions, missing-item diagnostics and inactive behaviour. Compare ordered ingredients, amounts and prerequisites. Avoid an inherited template with long chains of corrections. |
| Small mappings and parallel policies | Place `k2so_worker_speed.lua`'s scalar with the selected speed facts if no dormant table is forced in. Compare duplicate portions of competing productivity and lifecycle, then legacy module and cannon credits. | Speed is distinct from storage. Share only a proven identical predicate or read. Keep original producer acceptance and authority distinct. A ten-line match is a lead. |
| Worker storage, native credits and history | Keep a visible lifecycle owner. Isolate frozen interpretation when it can leave the ordinary path. Reuse existing queue observations, counts and readback where event contracts agree. Move current family facts to declarations. | Do not collapse completion, unsettled queue, active and parked progress into a generic record. The historical reader cannot issue writes. Keep compatible schemas and the current exact recovery path. |
| Library | Keep event routing, view ownership and closely coupled widget work together until a change shows independent demand. Keep detached presentation in `presentation/library_model.lua`. Test reuse before extracting anything. A cold reader for earlier personal state is a candidate if package and load behaviour improve. | Preserve personal selection, hidden rows, localisation lifetimes, force changes, reconnect, unavailable states and the closed-view budget. Keep GUI handles and native objects outside reusable declarations. |
| Provider catalogues | Compare common Base/Space Age and SE/K2+SE entries by identity, activation, packs, costs, effects, settings and order. Share an exact common row only when both use the same rule for the same reason. Bind deliberate differences at selection. | No universal catalogue plus a sequence of patches. A provider adding one known semantic should change its facts, activation, locale and focused evidence. A novel operation needs an explicit implementation and opposing example. |

## Worked example of a boundary worth changing

At [5.0.64 in the finalizer](https://github.com/Julesc013/more-infinite-research/blob/v5.0.64/source/data-final-fixes.lua#L254-L367), worker preparation straddles the main science pass. The finalizer selects baseline mods, searches a list of continuations for default level four, copies two settings maps when a stream is absent, constructs the authored contract, searches the output batch, checks finite prerequisites and ingredients, chooses the holder and later adds credit, ordinary owner and debit rows. The decision is distributed across the finalizer, modern constructor and recovery helpers. The retained historical contract and the currently visible continuation can have different terms even under the same name.

Try an explicit default declaration lookup and a constructor accepting one resolved stream. Have the selected builder return the named public candidate with its output instead of scanning the batch again. Use this only when it costs less than the existing bounded searches. Keep default authorship independent from foreign selections. The existing science context still owns the main pass. Keep the required order visible in the finalizer.

| Point | Contract to preserve |
| --- | --- |
| Before science selection | Resolve the authored default and verify public and finite availability. Missing input can justify only the existing uninvested identity. A foreign row cannot establish historical terms. |
| At the science boundary | Apply the intended player policy to eligible rows. Keep the disabled provider credit's mechanism independent. Compare the detached default and recovery holder after adaptation, including SE and prepared histories. |
| After adaptation | Construct the owner and head debit using their own rules. Preserve the unit linkage between the validated public default and its paired ordinary owner. Keep the debit free of unrelated end-game requirements. |

There is an intentional assignment `owner.unit = worker_default_public.unit`. An in-place change to that unit reaches both outputs. Replacing one entire unit table is different. Test both behaviours, plus an independent caller/template mutation, hidden finite fallback, unavailable stream and deliberately changed pack quantity. Keep external inputs detached. The paired rows do not justify sharing ordinary arrays elsewhere. Both `runtime/worker_robot_storage.lua` and `runtime/worker_storage_producer.lua` import `research/worker_storage_recovery.lua`, so adding a heavy data-stage dependency there would also affect runtime. Compare keeping its shared checks pure and placing construction alongside the existing data-only constructor. Reject any change that merely relocates the searches or makes a live path load the Generator.

## Compute at the earliest valid point

1. **Repository and packaging.** Validate stable keys, shape, target membership and local references. Check the reachable package closure. Keep expectations independent. A packaged edition cannot know the player's installed graph.
2. **Settings and prototype passes.** Resolve each relevant value with its source and policy version. Choose one applicable provider per owned operation, then inspect only the affected prototypes at the last point required for that decision. Reuse `science.prepare` and already admitted continuations. Avoid a second normalisation pass or a new general-purpose intermediate language. Preflight the complete intended local batch before the first controlled write. Later foreign edits require separate observation.
3. **Configuration or affected lifecycle event.** Separate immutable evidence of earlier terms from current settings. Observe actual force state, check authority and compute only the necessary change. For a shared change validate every affected force before mutation. Recheck volatile facts just before each write and verify its result. Reject a stale decision. A failure during application cannot assume engine rollback.
4. **Presentation.** Prepare detached declarations and static family choices once per relevant configuration, localising labels within the appropriate translation lifetime. Share a queue snapshot only inside an unchanged force/render operation. Discard it on mutation, event return or force change. No saved queue cache, indefinite price cache or background polling.

For worker storage, author stable IDs, producer/version ranges, predecessor relationships, science quantities, historical representations, aliases, level boundaries and effect vectors as bounded facts. Keep historical values frozen independently of current declarations. Code still decides whether the evidence uniquely identifies a producer, whether the operation is owned, what an event permits and whether the write succeeded. Never grant a provider permission by matching a name. Isolate a hold to the smallest proven independent operation. If another operation shares the same queue or entitlement, prove its independence first.

## Exploratory checks on 5.0.64

The four comparisons below reproduced under both Lua 5.2 and 5.4 with Lupa 2.6 on the [5.0.64 player tree](https://github.com/Julesc013/more-infinite-research/tree/v5.0.64/source) (`b6484394ed14fc21af86876c0cd050fd921e64a5`). Each trial changed only an in-memory copy or its inputs. Carry the relevant cases into independent controls before replacing production code. The counts measure synthetic observations. Native gameplay, latency and retained memory still need their own evidence.

- **Paid count.** Compare the exact worker `snapshot` allowance expression with `native_credit_work.invested_count` over the product of occurrences {0, 1, 2, 10}, saved and active fractions each {0, 0.42, 0.999} and current identity {same, other, absent}. Supplying only saved progress differs on two of 108 arithmetic inputs. Both have zero occurrences, zero saved and positive same-technology active progress. Passing a positive indicator if either eligible source is positive matches all 108. Some combinations can be invalid native frames. This says nothing about admitting those frames, counting paid units, adding the fractions or changing cancellation rules.
- **Library.** Wrap catalogue indexing and `force.research_queue` in counters. Prepare declarations, reset counters, then project list and selected detail. Compare all returned fields and errors recursively with a temporary model using `prepared.by_id` and one render-local queue result including unavailable values. Catalogue sizes 1, 32 and 128, distinct first/middle/last/external selections and empty, repeated-name, repeated-object, invalid and throwing queues gave 50 matching projection pairs. For a last selection among 128 with repeated names, extra catalogue reads fell from 128 to zero and queue reads from two to one. Include malformed duplicates, stale forces, partial data, translations and mid-interaction mutation before shipping. A detail-only request must remain cheap.
- **Worker construction.** Compare the [finalizer's preparation](../../source/data-final-fixes.lua) with the unchanged continuation constructor given just the selected stream or its authored default. Base and Space Age, five unrelated stream counts (0, 1, 32, 123, 512) and missing, default or customised input gave 30 equal outputs before science selection. With the stream missing and 123 unrelated streams, the original copied 125 map entries. With the stream present it copied none. Try the direct lookup first. The [paired units and later science pass](#worked-example-of-a-boundary-worth-changing) still need independent checks.
- **Gear construction.** Keep validation and read the selected recipe list directly in [the constructor](../../source/research/productivity.lua). Base, Space Age, K2 Base and K2SO crossed with two values each for enablement, cap, growth and linear increment gave 64 matching results. Mutating the input and output separately left the other intact. Both implementations refused the same eight malformed bindings with matching reasons. The selected lists held one to four recipes. Removing this second copy is a small simplification to consider when changing the constructor.

### Where shared counting stops

The [credit helper](../../source/runtime/native_credit_work.lua) already handles recipe and gun counts. Its cancellation rule matched 112 independent cases on each host version (0–6 prior obligations, 0–7 cancellations and either zero or 42% saved). Cancel one occurrence at a time, retaining the last invested level only if a right existed. The worker instead checks its recorded level limit and can wait for the native queue to settle. Keep that decision with the worker.

Use the [first paid-work comparison](mir5-completion-plan.md#first-paid-work-comparison) to decide whether sharing the remaining count removes a second decision. A count has no authority to admit a transfer, choose a historical price or write a queue. Drop the extraction if the caller still has to reconstruct the same rule or an otherwise inactive edition must load more code without a compensating saving.

## Requirements to retire or qualify

| Tempting measure | Replace it with |
| --- | --- |
| A tiny Generator, uniformly short files, few files or negative line growth on every change | Count active policy implementations, mandatory call sites, import cost and the files an ordinary addition actually touches. Count the whole path, including the finalizer, tooling and tests. Record LOC as context. |
| All variations in data, a single global resolver or no broad read ever | Data for repeated facts, code for new semantics, and one owner per mutable decision. Bound and measure any discovery required for an existing capability. A data interpreter can be harder to verify than a small function. |
| A green test count, a single timing sample or one cheap aggregate | Show the adverse case fails, retain independent expectations and original per-scenario performance limits. Separate setup, cold load, gameplay, latency and memory. Record environmental noise, failed attempts and matched reruns. |
| Never touch old code, or remove everything old in a minor release | Classify private, public, persistent and historical surfaces separately. Delete obsolete private implementations after proving replacement. Version public breaks. Prove direct upgrade or preserve a reader for every supported origin. Never derive old rights from the latest catalogue. |
| Every machine runs every test or all scripts must be in one language | One canonical operation, one admitted run for identical inputs and the affected native cases. Keep adapters for real platform needs. Measure total elapsed time, peak scratch and recovery cost. Retain the exact release matrix. |

At the baseline, `tests/` contains 263 Python, 791 Lua and 20 PowerShell files including fixtures. `tools/` has 28 Python and 40 PowerShell files. Count tracked blobs by extension recursively. Review by operation before retiring files. Prioritise duplicate profile setup, expected-result extraction, package inspection and evidence cleanup. Keep one portable implementation and make a platform wrapper forward arguments and exit status. Compare paths with spaces, offline operation, provenance, refusal, interruption and cleanup. An independent verifier must not import the producer it checks.

Two concrete test debts are [the Space Exploration catalogue control](../../tests/test_space_exploration_catalogue.py), which pins an exact local import statement, and [the Library control](../../tests/test_library.py), which checks bootstrap spellings and forbidden source fragments. Trace actual imports in applicable and inactive packages, capture registered events and exercise handlers with queue writes trapped. Deliberately introduce a wrong profile, extra handler or unauthorised write and require the replacement to fail. Then allow a harmless private rename. Keep exact checks for public import paths, stable IDs, target contents, migrations, frozen historical terms, language keys and release integrity. Retain a narrow static prohibition wherever dynamic coverage cannot enforce the contract.

For each experiment record before/after owners, touched files by role, observed operations, cold and active costs where affected, relevant negative controls and the implementation retired. If a consolidation broadens activation, obscures authority, or makes the next equivalent addition harder, abandon it. The [work packages](mir5-completion-plan.md#work-packages) own follow-through.
