---
title: "Compatibility and binding"
status: current
applies_to: "MIR development"
audience: developer
doc_type: specification
owner: mir-maintainers
last_reviewed: 2026-12-11
supersedes: []
superseded_by: []
source_of_truth_for:
  - mir-replacement-compatibility-specification
---

# Compatibility and binding

`COMP-01` — Compatibility supplies explicit variants, exact target bindings and meaningful field checks. The Generator does not know ecosystem names. Adding an adapter must not introduce a whole-modpack fingerprint or another inference engine.

The Factorio2.0.77 and Space Exploration0.7.57 upgrade from published4.7.20002 or5.0.20017 may restore SE's six authored scripted `conquest` defaults with matching MIR package identity, unchanged Base and SE, and no Krastorio 2 or Space Age. The startup-settings flag and consistent updates to other installed mods allow the same native checks. Require a valid AI-controlled `conquest` force with no players or current, queued or saved research work, six finite zero values, SE's nine completed finite unlock-only basic technologies and baseline levels across the technology table. Additional completed finite recipe unlocks such as night vision satisfy the same proof. Mixed, unavailable and invested states skip the optional restore. Preflight before MIR writes and confirm the same force and eligible state after native reconciliation. A changed observation that invalidates the plan skips the restore. When eligible, write the six values and read them back. This rule restores SE's canonical system-force policy. Intentional independent all-zero overrides have the same observable state, and each supported upgrade retains its exact archive and save qualification obligations.

Record the native conquest force after successful restoration or after observing the complete authored policy on an eligible force during initialization or configuration. Coherent later add-on additions, updates or removals may reuse that evidence with MIR, Base and the SE provider unchanged. Require the same force, all six zero values and the uninvested research frame before and after native reconciliation. A writable boundary that observes a different, unsupported or noncanonical policy retires the previous reference. Ordinary cold loads perform no new policy writes.

A direct same-edition Factorio 2.0.77 upgrade from published MIR 4.7.3 may adopt the default worker cargo owner after a startup change when the current authored Base worker contract matches and every force proves that the infinite worker row has no earned, current, queued or parked work. Check each configuration change against the active mod versions. Preserve unrelated research progress, queue order and enablement. A global startup flag supplies no authority over paid worker work.

A direct Factorio 2.0.77 upgrade from MIR 5.0.20003 may use the same empty-worker transfer when it removes only Space Is Fake 1.0.60 and its cr-commons 1.0.27 dependency, with Base, Space Age, Elevated Rails and Quality at their unchanged 2.0.77 versions. Require the resolved six-pack worker defaults and a complete uninvested native worker frame for every force. The protected replay observed unchanged worker terms, bonuses and queues despite Factorio reporting a startup change. Preserve the documented staged path for invested or unrecognized worker histories, and qualify the successor's independent owed recipe benefits and research. [Exact entry comparison](https://github.com/Julesc013/more-infinite-research/issues/446#issuecomment-7078171892)

For an admitted external `weapon-shooting-speed-7` or `laser-shooting-speed-8`, count only finite positive native gun-speed coverage from an enabled infinite owner whose unchanged science vector has current authored source support and one accepting lab; a missing or disabled direct prerequisite grants no coverage. Do not discover arbitrary foreign owners or recursively prove their progression. A fully covered dedicated MIR stream retains its historical identity, level boundary, cost and complete earned-effect vector with future research disabled, including across cap relaxation and force/reset boundaries. Partial mixed-category coverage still requires preservation of the covered paid contribution and useful uncovered progression; disabling the entire mixed stream or deleting an earned effect does not satisfy that obligation. Preserve all foreign fields and keep unrelated/internal duplicate protection strict. For the pending 5.0.60 repair, apply the weapon coverage decision to the exact connected infinite owner selected by the finite-chain reader, including an admitted external 8 or later. The selector must receive that identity explicitly. Finite levels, disconnected rows and foreign lookalikes supply no perpetual coverage.

A fully covered MIR productivity row retains its native research default and effect vector. Data carries the exact retirement identity to the existing runtime lifecycle. Current, queued and parked research stays payable, and the lifecycle retires the row once that work is finished. A later preference or provider change restores a flag only when the lifecycle recorded its own write. An inherited disabled flag with no recorded writer retains its native state.

<a id="named-finite-weapon-continuation-5060-required-correction-not-yet-qualified"></a>

### Finite weapon continuations in 5.0.60

Required for the pending repair. For the authored native weapon-speed family, admit an ordinary connected finite extension by its observed identities, ranges, direct anchors, usable science, research terms and supported positive gun-speed effects. A second provider meeting the same contract uses the same operation. Preserve each foreign prototype in full. Emit the immediate successor through the edition's existing constructor, or retain an existing infinite owner when its role and coverage are independently established. Reject malformed or ambiguous occupancy before MIR publication. Scope observation to this connected family. Preserve the Generator's duplicate check, the Base route, Muria's existing level 9 and the rights of foreign owners. [Worker comparison and decision](../docs/implementation/mir5060-maintenance.md#what-worker-storage-can-share)

Factorio+ is the first reported instance. In the captured inputs, foreign finite 7 leads to MIR8. Claim a named provider version only against its actual archive, final composition and native results. Apply dedicated-effect overlap to the admitted generated row. On Factorio 2.0/2.1, construction, current creator, cap settings and Library must agree on the same native identity. On 1.0/1.1, share the finite observation and use the reduced constructor, native cap and bounded API. The [finite transition policy](migrations.md#finite-transition-policy) governs saved rights independently. A matching current chain alone cannot authorize transfer of prior earned, active or queued research.

## Three binding paths

The modern Space Age electric/Tesla stream is the sole authored two-category exception: omit only qualified externally covered categories from its future public effects and preserve paid counts with four exact private native holders. A retired category has a positive holder and a zero-effect negative holder; an included category has a negative native offset and no positive credit in its settled representation. Negative holder names sort after the authored public and positive identities. This bounded representation needs its affected native reset/save/provider qualification; it is not a guarantee about arbitrary foreign technology ordering. The existing lifecycle alone owns public disablement/restoration. Unfinished wholly retired work keeps only its recorded payable mask through finite completion/cancellation callbacks; an ordinary public partial stream uses its new future mask without recurring bonus maintenance. An unchanged published beta0–3 first upgrade can establish its original two-category mask; unknown first paid retirement refuses before MIR writes rather than deriving historical rights from the candidate.

1. **Exact:** named recipe, owner, prerequisites and science vector. Prefer this when it preserves the existing effect coverage.
2. **Finite alternatives:** a short, flat authored list selected by relevant current fields. Reject nested alternatives; do not interpret recursive acquisition trees. No transitive production-route search or guessed progression.
3. **Bounded collection:** a retained broad contract may collect matching recipes for an already-authored research family in one relevant pass. Build a typed-product → interested-family map, then visit product entries once and emit only approved matches. Work is proportional to visited input plus actual matches/output, not families multiplied by all recipes.

The recovered prerequisite repairs are independent named F200/F210 bindings, not a foreign-technology planner. With active Angel Smelting, an enabled `modules` technology may drop only its disabled `angels-silver-smelting-1` prerequisite. With both Astroponics and Planet Muluna active and the declared `astroponics` → `space-science-pack` edge present, the sole recovered cycle binding performs one iterative proof over only prerequisite edges reachable from `space-science-pack`; if that finite reached subgraph returns to `astroponics`, it removes only the declared first edge. Each reached technology and edge is visited at most once, so the proof is O(reached V + reached E); it neither enumerates the prototype world nor performs recursive planning, researchability checks or factory acquisition. Other mods and non-reachable prerequisites remain untouched, and future behavior outside these named inputs remains unqualified.

`COMP-02` — A collector may select targets; it must not invent technology identities, science, prerequisites or family meaning. It lives outside the Generator. A public API call does not trigger global collection. Repeated calls cannot silently initiate repeated world passes. Scope any reusable result to the data-stage phase in which its inputs are valid; later foreign prototype edits invalidate that assumption. Prefer one explicit integration point over a generic invalidation system.

The retained science-pack productivity family includes every current lab input that resolves to a concrete ItemPrototype, independently of the research-ingredient policy. When that authored family is selected and not explicitly replaced by an exact profile binding, collect and locally sort/deduplicate those input names once, then add one typed-item rule at the family's normal weight to the existing recipe pass. Preserve static-rule precedence, disabled producer eligibility and the collector's yield/type/productivity-denial/recycling safeguards. This selects producer effects without examining foreign research owners or inventing progression; an absent or exact-bound family does not inspect labs.

Do not silently shrink old product-based targeting to one vanilla recipe. Conversely, a shared output name does not prove arbitrary recycler/catalyst economics safe. Preserve relevant quantity, type, probability, ignored-productivity and excluded-return semantics. Where an obligation cannot be expressed safely in the allowed mechanisms, record the exact conflict and withhold the affected completeness claim.

For the recovered named `vgal-coal-crushing` overlap, a positive admitted public carbon research owns future productivity when available. Keep sulfur's other recipe effects, identity, cost, progress and queued work; if carbon is unavailable, retain the useful sulfur route. Generic multi-output recipes keep their existing rules. Preserve already-paid beta sulfur contributions through the existing dormant signed credits; future sulfur completions do not repeat the retired coal bonus. The unmodified historical planned-owner assertion applies to forward-earning research, with the two exact private preservation holders checked separately. First paid transitions from the known pre-correction5.0.0–5.0.3 bindings require unchanged engine/mod/settings inputs; unresolved MIR4 or simultaneous-change masks require independent evidence before admission. Host controls do not close the affected native upgrade/save/reload or actual upstream-profile obligations.

## Activation and load order

Check only relevant active mods/settings before importing an integration body. Production admission and exact test locks differ: a tested tuple is evidence; a blanket tuple fingerprint is not automatically the best applicability rule. Relax a restriction only after identifying the fields it protects. Do not claim all future patches work because a recipe name exists.

For Bob/Angel combined behavior, use one explicit combined rule where needed. Do not assume independently correct integrations compose automatically. Define priority and affected IDs, not last-writer-wins order. No arbitrary `priority` system that resolves every unknown pair.

Data stages and dependencies are part of each adapter's contract. If a consumer requires MIR prototypes before its updates, do not move them all into MIR final-fixes. Later third-party finalizers may still change them; state the qualified load-order boundary. [Factorio lifecycle](https://lua-api.factorio.com/latest/auxiliary/data-lifecycle.html)

## Outcome classes

| Situation | Required action |
|---|---|
| Optional upstream mod absent | Do not import adapter; ordinary non-applicability |
| New optional contribution explicitly disabled | Apply its documented disable policy |
| Supported native owner already supplies effect | Retain owner or perform the exact authored extension; no duplicate bonus |
| Known variant differs | Select an approved alternative, or report unsupported input |
| Existing saved identity would disappear | Apply a qualified preservation/migration rule or block that upgrade; not a silent skip |
| Duplicate owner/name or malformed required definition | Programming/conflict error, caught before release; no swallowed failure |
| Unknown mod changes unowned content | Leave it alone; no fabricated support claim |

## Science and graph constraints

Use authored Base/Space Age progression, with relevant adapter checks for modded vectors. Preserve non-tool research items where the target supports them. A recipe existing is not proof that it is usable or that its progression is correct. A union of multiple labs' inputs is not proof that one lab accepts the vector.

Broad science/lab policies retain their actual settings semantics. No new full-factory acquisition solver. Keep known source types explicit: recipe, named resource, and supported rocket-trigger/payload/output relationships. The cryogenic regression suite must distinguish missing/zero/wrong typed outputs, disabled triggers, independently seeded alternatives and self-supporting cycles.

For `all`, an unfamiliar lab input may use one context-scoped direct-source collection outside the Generator. Support an initially enabled positive item recipe, or a no-prerequisite owner with an independent craft-item trigger or finite research unit using already-authored direct seeds in one accepting lab. Validate every difficulty form, retain item/fluid distinctions, and attach only the selected owner for a newly appended pack. Existing ingredients do not gain inferred gates. Explicit source contracts do not fall through to generic discovery; the separately authored modern recipe-replacement exception below is the only additional direct-source case. Without either a missing unbound input or that failed opted-in source, selection performs no direct-source collection. This restores the direct class witnessed by the published 4.7.3 synthetic fixture; it does not prove factory acquisition or traverse transitive foreign research. Other unbound cases retain their actual unresolved disposition and are not completeness claims.

Preserve published4.7.3's named direct-recipe replacement on F200/F210 through an explicit opt-in on the relevant authored recipe-source contracts. For a selected policy addition or other explicit source validation, first validate the canonical source; a healthy canonical source retains priority without collecting alternatives. Only a failed opted-in source may use one context-scoped selected typed-product replacement pass governed by the independent direct-source rules above; this pass is separate from unfamiliar-pack collection. Collect relevant replacement products in one pass, select deterministically, retain ingredient amounts and unrelated authored prerequisites, and replace a canonical source gate, where one is added, with the selected replacement owner's gate or no source gate for an initially enabled replacement. This applies to affected policy additions, not only `all`; it does not infer gates for untouched configured ingredients. Rocket, resource, payload and other non-recipe contracts do not acquire this fallback. No repeated per-family recipe scans, recursive ownership checks or transitive acquisition proof are permitted. Native qualification must distinguish the named-replacement case from the separate unfamiliar-pack case and retain each exact predecessor/candidate identity.

Author MIR-to-MIR prerequisites in a declared acyclic order. Adding nodes pointing into an acyclic prior graph does not create a cycle only if no external path points back into the new nodes. Do not claim that condition for arbitrary foreign finalizers. A feature that deliberately edits old prerequisites may require a single scoped linear check; review it explicitly rather than reintroducing repeated graph planning.

## Support evidence

`COMP-03` — Record a dependency-valid engine/mod/settings/profile and separate declared, loaded, researchable, effect-observed, physically productive, migrated, reloaded, multiplayer-tested and measured states. AAI, Bob, Angel, BZ, Py, K2, SE, K2SE and IR are ecosystem names, not interchangeable test environments. K2SO and K2SE are different integrations. Existing delivered scope is retained; undeveloped coverage remains the existing backlog.
