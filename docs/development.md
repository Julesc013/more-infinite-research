---
title: "Development guide"
status: current
applies_to: "MIR development"
audience: developer
doc_type: how-to
owner: mir-maintainers
last_reviewed: 2026-12-23
supersedes: []
superseded_by: []
source_of_truth_for:
  - mir-replacement-development-guide
---

# Development guide

Use the [completion plan](implementation/mir5-completion-plan.md) for the agreed design and work packages, [TODO](todo.md) for the next ready work, [roadmap](roadmap.md) for milestone outcomes, and [progress](progress.md) for dated implementation, qualification and delivery evidence. These pages reference the existing requirements and incident IDs; they do not create another request ledger or make planned behavior available in the product.

Prefer Linux and headless Factorio for qualification. Ubuntu runs the routine required CI checks. Batch save migrations, ordinary labs, effects, queues and other applicable checks on the governed Linux runner using the exact engine and profiles. Select an available governed machine or engine distribution when it can produce the same decisive observations: machine, operating system and display mode are not independent acceptance gates. For actual player input, rendering or client lifecycle, prefer the pinned Linux desktop engine with the existing private displays and physical input runner; use an actual affected platform for platform-specific behavior. Headless results do not establish graphical behavior, and Linux results do not establish Windows-specific behavior. Keep matched performance controls on an equivalent execution topology. Use the [publication procedure](#github-publication-after-a-reviewed-verdict) for GitHub.

## Build a local ZIP

Install Git and Python 3 and make both available in your terminal. The package writer uses Python's standard library; building a ZIP does not need Factorio, a private worker or release credentials. Install PowerShell 7 (`pwsh`) for governed output under the primary checkout's `build` or `dist`. The commands use `python3` on Linux. If your installation exposes that interpreter as `python`, use that command name. From a new checkout:

```powershell
git clone --branch dev https://github.com/Julesc013/more-infinite-research.git
cd more-infinite-research
git switch -c fix/my-change
$mirLocalVersion = (Get-Content -LiteralPath source/info.json -Raw | ConvertFrom-Json).version
$mirLocalOutput = "build/packages/local/more-infinite-research_$mirLocalVersion.zip"
python3 -B tools/package.py --source source --target f210 --output $mirLocalOutput
```

After cloning and selecting your task branch in a POSIX shell, the equivalent build commands are:

```sh
mir_local_version=$(python3 -c 'import json; print(json.load(open("source/info.json"))["version"])')
python3 -B tools/package.py --source source --target f210 --output "build/packages/local/more-infinite-research_$mir_local_version.zip"
```

This builds the Factorio 2.1 edition from your working tree. The ZIP is under `build/packages/local`; an existing file is preserved rather than overwritten. It keeps MIR's official mod identity and replaces the installed MIR when selected in Factorio. Back up your save and matching mods/settings, then test a copy. A successful build checks packaging, not gameplay or upgrade safety.

| What you want to do | Start here |
|---|---|
| Build or customize a local ZIP | The command above, then [local builds and forks](#local-development-builds-upstream-changes-and-advanced-forks) for other edition/version choices |
| Change a feature | The [source responsibility map](architecture.md#where-to-change-a-feature), its task-specific [contract](../spec/README.md#task-routing), then [affected tests](#test-selection) |
| Publish an official release | The [source version rules](#source-release-versions-and-maturity), [asset freeze](#offline-player-asset-freeze) and [GitHub publication procedure](#github-publication-after-a-reviewed-verdict) |

`source/` is the editable player code; `tests/` contains reusable checks; `tools/` builds and verifies; `spec/` defines requirements. Keep temporary output under the existing `build/` locations and accepted delivery in `dist/`. **Do not delete all of `build/`: `build/qualification` contains retained results, saves and review records.** The custody guidance below explains the other output locations.

## Development line and maintenance branches

`dev` is dedicated to MIR5 in the canonical layout: `source/`, `spec/`, `docs/`, `tests/`, `tools/`, `targets/` and `sdk/`. Implement the final product directly in those roots. Tests use version-neutral roles such as `published` and `successor`; fixture IDs, product versions and immutable historical references keep their actual identities.

The permanent remote branches and integration PR bases are `main`, `dev`, and `legacy`. A `release/**` ref is a bounded release task branch, not a permanent integration base; the retired `release/4.0` line remains available through its exact published tag `v4.0.0`. MIR4 maintenance starts from the exact published tag that needs a fix, currently `v4.7.3`, on a bounded task branch. Check and tag that release from its maintenance branch. Keep its implementation in the preserved Git refs rather than restoring a parallel MIR4 source or documentation tree on `dev`. Any shared correction needed by MIR5 receives its own reviewed integration.

Keep only `main`, `dev`, and `legacy` as long-lived branches. Keep task and release branches while their work is active or a named review, open pull request (as head or base), running or pending job, or custody obligation still depends on them. Once a task is complete or intentionally closed and none of those dependencies remains, preserve its exact current remote head under an immutable, unique archive tag (for example, `archive/branches/<task-branch>`), read back the remote tag and verify that it resolves to the same full commit SHA, then delete only the unchanged task branch. GitHub automatically removes merged PR branches in this repository: for a completed PR whose branch will be removed on merge, create and verify the exact-head archive tag before merging, recheck that the PR head has not moved immediately before the merge, and do not merge while another open PR, active job, or named custody still needs the branch. Creating a tag alone does not authorize deleting an active branch. Never move or overwrite an existing tag: if the archive name is occupied by a different object, choose a unique collision-free name and verify its identity instead. Preserve the evidence, contributor commits, published tags and original PR record; a new task uses a new branch from the appropriate retained source.

For an ordinary same-repository `dev` task PR, run `python -B tools/merge_reviewed_dev.py --pr <number> --head <full-reviewed-head> --base <full-reviewed-dev> --tree <full-reviewed-tree> --account <expected-GitHub-login> --plan` from the existing checkout containing these objects. The plan is read-only and checks the exact PR and remote refs, ancestry, reviewed tree, latest successful canonical Actions job IDs bound to the PR and base, branch dependencies and archive name. After the coordinator confirms the reviewed reference and releases all active job/review/custody dependencies, use the same exact arguments with `--apply --reviewed-ref <receipt-or-reference> --custody-released` instead of `--plan`. The command archives and reads back the head, rechecks the PR, then performs the normal checked squash merge and verifies the resulting tree and parent against the reviewed inputs. Keep one active integration coordinator: GitHub's merge head guard does not lock the base, so the helper checks the base before merging and verifies its exact parent afterward. A moved or divergent base requires a new reviewed decision; an uncertain response requires reconciliation of the exact PR, not a blind retry. Read the resulting remote branch state and perform normal clean local fast-forward and retirement separately. This helper has no main promotion, release, branch deletion or administration authority.

Main promotion and canonical source-release tags follow the reviewed verdict for their declared maturity and the publication gates. The first 5.0 beta had specific Library and performance deferrals. The [5.0.58 first-stable verdict](progress.md#first-stable-5058-exact-freeze-and-reviewed-acceptance) records how its applicable gates closed. For each successor use its declared maturity, actual affected requirements and the current upgrade tier. Package integrity, exact source/package/controller provenance, upgrade safety and checked publication apply to every release. Current documentation and canonical paths do not imply release qualification. The maintainer handles Mod Portal publication; agent-managed releases remain GitHub-only.

Use neutral names for new output batches: `build/host-gate` for hosted control output, `build/qualification` for new test evidence and packets, and `build/packages` for new candidate package custody. Raw native execution uses the existing governor-admitted checkout-local `build/tmp` or `build/p` scratch roots; preserve hash-verified retained evidence under `build/qualification` after the run. Accepted delivery remains in `dist`. Existing `build/mir5` paths are retained where exact receipts or active frozen jobs consume them; preserve those bytes and locators instead of moving recorded evidence or retargeting a live job.

The native-fixture runner has a Linux write-destination mode selected with `-LinuxStoragePlanPath` and `-LinuxStoragePlanSha256`. `-OutputRoot` remains a fresh checkout-local ext4 control directory. The plan's separate external `data` directory receives saves, config, stdout/stderr, resource ledgers and results. Use the installed user dispatcher for a reviewed unattended native packet. Its path watcher and timer recovered a queued request after interruption, restarted after the submitting SSH session disconnected, acknowledged a new native process and recorded a completed cold load with library restoration. Retain the request, process acknowledgement, terminal and result together. [Installed dispatcher restart and custody](https://github.com/Julesc013/more-infinite-research/issues/446#issuecomment-7070839113)

For a headless case that needs the simulation to run without connected players, set `auto_pause` to `false` in the private server settings and verify the generated file before launch. Require the fixture's first-tick or workload marker in the exact run log. Record map opening and actual simulation progress as separate checkpoints.

Submit a reviewed job to the installed dispatcher with `-Mode SubmitSuccessor -PolicyPath <installed policy> -SuccessorPolicyPath <reviewed job policy>`. This verifies the execution account, spool, scheduling checkout, result root and native unit before writing the pending request. When a native case uses a separate short checkout for display sockets, keep its scheduled launcher under the installed checkout and pin the separate launcher by hash.

If a submission response is lost, retry with the same reviewed policy. The dispatcher requires the pinned live inputs for a new submission or an `already-queued`, `already-starting` or `already-running` reply. After the packet and launcher are retired, it can still return `already-terminal` by checking the matching policy, retained request snapshot and terminal record. The advanced reply carries the receipt path and dispatch ID, plus the invocation ID for an acknowledged run or the outcome for a terminal request. Receipt recovery is read-only and preserves any independently queued successor.

Retry `ReplaceHeldSuccessor` with the same reviewed policy and disposition reference. The dispatcher preserves the original hold record and keeps the approved decision in `requests/<ID>/held-disposition.json`. With the launch inputs present, a matching retry can finish removing the matching hold after an interruption. After the successor reaches a verified terminal, the same command recovers the disposition from the retained policy, request snapshot, hold and terminal, even after retiring the launcher and packet. The terminal recovery is read-only. A different policy or reference cannot replace a recorded approval. The recovery timer observes the approved pointer if an interruption prevented its launch signal. Keep the receipt with the native result and original hold.

Write the approved uppercase packet SHA-256 into the controller's `packet_sha256` result field. The dispatcher compares this field exactly when it reconciles the result with the systemd invocation. If the controller produces a different representation, preserve its original result and the dispatcher terminal for review.

When a controller writes its final `result.json` to a separate job data directory, use a schema-2 policy with `approval.owner_result_path` set to that exact absolute path. Keep it on a governed filesystem visible to both the native unit and the dispatcher. The installed dispatcher uses systemd's `PrivateTmp` and rejects schema-2 receipt paths under `/tmp` and `/var/tmp` before launching. Keep `approval.result_path` at its distinct destination under the configured result root. Both files must be absent at launch. After the acknowledged systemd invocation exits successfully, the dispatcher checks the owner's result kind, terminal status and uppercase packet hash, then publishes its original bytes at `result_path`. An identical destination is safe to recover after interruption. An absent or invalid owner result, a conflicting destination file or an unsuccessful exit leaves a failed or interrupted receipt. Use a dispatcher that supports schema 2. Schema-1 jobs continue to write directly to `result_path`.

Linux mount IDs belong to the executing mount namespace. When changing native unit isolation properties, check the storage plans and required helper imports in that service context before launching Factorio. For shared-home native data roots, the reviewed ordinary native service can preserve the host mount pins while the separate dispatcher retains its own temporary-directory isolation.

Withdraw an unissued request owned by that dispatcher account with `-Mode WithdrawPending -PolicyPath <installed policy> -ExpectedRequestId <queued ID> -ExpectedPolicySha256 <queued policy SHA-256>`. The dispatcher moves the exact pointer to `state/withdrawn-<ID>.json` under its normal lock and leaves the immutable request snapshot in place. A retry with the same identity returns the receipt. Held requests still require reviewed disposition, and a withdrawn ID stays retired. A separate running request continues normally. Retain the receipt before cleaning the withdrawn job's inputs.

The dispatcher retains the same pending request while the native unit is occupied, the manager cannot confirm its absence, or a Factorio process is visible. On Gunmetal, it also reads the service's cgroup state across systemd user accounts. This keeps the slot reserved while a timing controller is alive between samples, even when it has released the direct-library lease. Set the installed policy's optional `shared_library_roots` array to the absolute direct-library directories that share the machine. The dispatcher waits while any of their `.mir-library.lock` files is held or unavailable to inspect. The timer checks again without changing the approved packet. The runner still takes its own library lock at launch. [Linux cgroup state](https://docs.kernel.org/admin-guide/cgroup-v2.html#un-populated-notification)

Launch memory-heavy cases on the dedicated Linux execution host with `MIR_NATIVE_USE_HOST_MEMORY=1` and `MemoryMax=infinity` on the native service. Read the service's `EffectiveMemoryMax` to account for parent cgroups. Linux manages memory pressure while the runner records host and process memory and cgroup events alongside disk, output and timeout controls. The disk monitor records filesystem and inode availability every five minutes. [Full-memory Foundation III dispatch](https://github.com/Julesc013/more-infinite-research/issues/446#issuecomment-7074902249)

For a capped Linux native unit using projected memory admission, both available host memory and effective cgroup headroom must cover the declared workload peak and the governor's physical reserve. Effective headroom accounts for memory already charged under the limiting cgroup. [Queue admission readback](progress.md#independent-paid-worker-queue-readback-on-published-5037)

### Paired Browser pre-launch validation

For a prospective paired Browser comparison, check both arms before submitting the native packet: `tools/Invoke-MultiplayerFixture.ps1 -ValidateSelectionOnly -FixtureCase library-paired-browser -FactorioBin <exact-executable> -ProfilePath <exact-profile> -ExpectedMIRArchiveSha256 <selected-hash> -RepoRoot <exact-staged-controller-checkout>`. Use the actual candidate register, not a reconstructed list or an earlier controller. This evaluates the same selection/expected-archive rule as execution, returning the controller/register/engine/profile hashes and declared archive closure without creating a world, output directory, library activation or native process. Selection validation does not verify archive bodies, fixture projections, resource admission, display composition or any gameplay/performance result. Verify those through the existing exact stage/body/governor checks. The standalone discovery and full Linux Library `-ComposeOnly` route are separate. For a retained older controller without this mode, execute its existing actual selection function offline under its original source identity before dispatch.

The Linux private-display multiplayer launcher accepts `-LinuxSessionStoragePlanPath` and `-LinuxSessionStoragePlanSha256` for the 512 MiB governed session. `-ComposeOnly` uses that pair to validate the session without creating a seed. An actual run also needs `-LinuxPreparationStoragePlanPath` and `-LinuxPreparationStoragePlanSha256` for the 128 MiB seed stage. The two plans bind checkout-local control roots at `OutputRoot/session` and `OutputRoot/preparation`, the same selected archive library, and disjoint external data roots. Each stage writes its result to its own data root. The session actor checks the hash of its specification in the control root and revalidates both plans before reading the seed or using the session data root. Use fresh job roots for the run following composition and retain the composition record.

The small JSON plan has `schema: 1`, the acknowledged `execution_account`, and exactly three `roots` rows with roles `control`, `data` and `library`. Each row supplies an absolute directory `path`, observed `mount_id`, `device` (`major:minor`), `mount_point`, `filesystem_type`, and positive integer `peak_new_bytes` and `reserve_bytes`. Pin the actual mounts for that boot; changing mount identity requires a newly reviewed plan, not automatic fallback. Control and data roots must be empty, disjoint job directories; the library must equal the selected existing archive library. External hardlink staging is unavailable in this mode. Repository/account locks must share the control filesystem. The plan identity and helper hash are retained in the fixture receipt.

Historical finite-worker and SE cargo packets retain their frozen helper pins. Their `Validate`/`Compose` modes report a local helper mismatch with both expected and observed identities, without importing that helper or allocating a native context; this is unavailable input, not admission. `Execute` still requires the original exact helpers before any execution boundary. Use the matching historical checkout for an original packet, or prepare and review a separately identified current packet. Do not overwrite old pins or relabel its native evidence when shared tooling changes.

Budget the actual job's simultaneous files, including input-save copies, predecessor/successor saves, logs and control restoration journals. State the allocation and write-burst margin in the packet. The split Linux observer charges the larger of logical file growth and allocated block growth in each job root. It measures directory, Unix socket and named pipe allocation by metadata and credits only allocated growth against the outstanding physical reservation. Admission adds the remaining budgets per filesystem device and counts the largest declared margin once for that device. Library measurements require regular files at the eight known control and journal filenames, including legacy JSON and atomic-write temporaries. Dependency archives remain shared inputs. Live samples recheck mount identity, free capacity and bounded new output. The checks run at admission and during watchdog sampling. Retain unique results and adverse evidence, verify their custody, then remove the owned disposable job directories.

## Start with a bounded task

Read root agent instructions, the [specification index](../spec/README.md), and the one or two relevant contracts. Inspect current `git status`, exact source and active jobs once. Preserve dirty/untracked work and unique receipts. Do not reset to a historical planning commit.

Use the primary `more-infinite-research` checkout and `git switch <branch>` after checking for local changes, branch ownership and active jobs. A separate branch normally needs no second checkout. Use an extra worktree only when two checkouts must be live together or switching would put unfinished work at risk. Check `git worktree list` and reuse an idle clean worktree where ownership permits. Put any necessary new worktree in `../worktrees/<short-task-name>` beside the repository, for example `Projects/Factorio/worktrees/mir-fix`. The fallback is the Git-ignored `.worktrees/<short-task-name>` inside the repository. Keep older paths in historical receipts and active machine-specific assignments until those jobs retire.

Use `build/tmp` for temporary output, `build/qualification` for working evidence, `build/packages` for candidates and `dist` for accepted delivery. Keep Git worktrees out of build and temporary directories. Do not create `.task-builds` or `task-builds` for new work. Build, temporary and auxiliary checkout folders may be permanently cleared between sessions. Before closing a job, identify a verified durable copy and locator for any irreplaceable result, original input or adverse evidence outside those folders.

Before writing output, budget the peak new bytes for the selected inputs, concurrent outputs and staging on each destination. Reuse existing exact archives and idle clean checkouts when ownership permits. Prepare only the files this job needs and clear completed staging before accumulating another batch.

Run local batches that write under the primary checkout's `build` or `dist` through `Test-MIRDevelopmentHealth.ps1 -Mode AdmitOutput` with the output path, planned peak new bytes and the batch script. Account for other outstanding writes with `-OutstandingBytes`. The guard holds one lock for governed writers, checks the fixed directory allocation and filesystem reserve, and refuses incomplete accounting before starting the batch. It remeasures the directory at closeout and reports any overrun. The `tools/package.py` command already performs this admission for managed ZIP outputs; invoke it directly so it owns the lock once. Replace the older outer `AdmitOutput -RunBatch { ... tools/package.py ... }` wrappers rather than nesting them; they intentionally refuse while their own lock is held. Name an optional package record in the same primary allocation and specify additional outstanding reservations with `--outstanding-bytes`. The command reports admission and closeout on stderr and returns its package JSON on stdout. Failed writes and cooperative interruptions can retain partial output for inspection; a later admission counts those bytes. A managed package batch records its lease before launching its single writer. Forced controller termination does not release that lease: later admission refuses until the exact writer reports terminal, then completely remeasures the interrupted allocation and applies the original allowance and reserve before admitting another batch. An interrupted overrun remains adverse and requires reviewed recovery before another admission. The terminal receipt proves that the writer will not make further package writes, not that its package or original closeout passed. External package outputs and imported package construction retain their existing caller-owned admission. Direct worktree output to the approved primary destination. Use the native runner's existing write plan for its separately governed external roots. Direct filesystem writes require a machine-level quota for hard enforcement.

If the managed writer cannot report terminal, the coordinator verifies that the owned controller, writer and any relevant children have stopped, preserves the interrupted outputs and process-closure evidence, then runs the same guard with `-Mode RecoverOutput -OutputPath <specific-path-in-the-interrupted-allocation> -RecoveryBatchId <ID-from-the-refusal> -RecoveryReference <reviewed-stopped-process-tree-receipt>`. Recovery uses the exclusive admission lock, refuses a recorded live writer or failed process lookup, revokes an unclaimed pending package lease, and completely scans the interrupted allocation; it does not admit any writer. For an overrun, the recovery reference also identifies the reviewed retained-output disposition; the result retains the adverse original allowance check rather than treating recovery as successful closeout. Do not clear or replace the ownership files manually. A late callback cannot claim a revoked lease. Generic `RunBatch` callers still own their synchronous process-tree closure; this package-specific protection is not a machine-wide process supervisor or a filesystem quota.

Finish each job by verifying custody of its required inputs, results and failure evidence, then removing its disposable copies and temporary staging on every machine that wrote them. After remote readback and any required review, check a disposable worktree for tracked changes, untracked files, ignored output, active processes and unique commits. Preserve any needed material first. Remove the completed clean checkout with `git worktree remove <path>` in the same task and verify both the filesystem and `git worktree list`. Retain dirty work and active inputs. Report any blocker and exact location. Preserve historical receipts with their original paths.

When a later replay consumes a generated save, read the saved ZIP back from its retained archive, check the ZIP integrity and compare its bytes with the recorded SHA-256 before retiring the execution copy. Use the retained member as the input to the later replay.

On Linux, the storage optimizer previews eligible duplicates. Its hardlink conversion requires enforced file sharing to protect the retained source during replacement. Use the existing verified job cleanup for disposable Linux outputs. [Storage optimizer](../tools/commands/workspace/Optimize-MIRArtifactStorage.ps1)

Preview `tools/commands/workspace/Remove-MIRStaleArtifacts.ps1` for stale typed output and apply it to the verified disposable scope. `-MaxPlanEntries` bounds the number of artifact candidates. `-MaxTrackedReferenceMatches` independently bounds the reference scan, and an incomplete scan protects the affected artifacts. Report what was removed, any retained locations and the actual free-space change on each affected volume.

A useful task packet is short:

```text
Outcome:
Existing requirement/incident IDs:
Input source/package/engine refs:
Permitted files:
Independent expected behavior:
Simplest implementation and work bound:
Tests and actual existing commands:
Stop condition:
```

For the first port, recover actual identity/tuning/settings from the pinned baseline. Do not invent a cleaner-looking replacement ID. Host expected output must not be generated from the candidate and then declared independent.

## Community bugs and request continuity

Maintain the [existing community request ledger](../spec/programmes/community-requests.json) through `CONT-15`; preserve original IDs, MIR 4 crash/failure evidence, unresolved bugs and technology-tuning requests. Carry them into affected MIR 5 work and regression selection rather than closing them because the architecture changes. `SCI-UNLOCK-01` records the recurring approved science binding startup failures, the reported unsuccessful mod-removal attempts and missing reproduction evidence. Its original observation remains unverified until exact affected-package qualification supports functional closure. This intake does not claim a fix.

Use the original report's GitHub issue and linked canonical incident as its completion authorities, following [report resolution](../spec/verification.md#report-resolution). Keep unresolved actionable player failures active when a release umbrella closes. Only an individual maintainer-authorized inactive tracker disposition after reasonably available investigation may close the tracker as incomplete or not planned; retain the original unverified incident, exact missing inputs and reopening condition. A tracker disposition never claims a functional fix or waives a required defect. Retain existing request IDs and source links; do not create another ledger. A Mod Portal post can be linked from the maintained issue without asking its author to repost or manage GitHub.

One acknowledged owner records the next concrete action and carries the case through the following evidence boundaries. Assigning a name or posting a comment does not establish active execution; use the existing coordination procedure below when a worker is unavailable.

| State | Evidence the maintainer must hold |
| --- | --- |
| Reported | Original symptom or intended use, retained attachments and exact input identities where available. |
| Reproduced | The failing package exhibits the reported behavior; a reduced mechanism and the original configuration have separate verdicts. |
| Repaired | The old implementation fails the regression, the candidate passes, and adjacent families/references and lifecycle boundaries have been checked. |
| Qualified | The actual candidate package passes the affected original-input and state-preservation scenarios. |
| Delivered | The tested version and downloadable artifact are identified and delivery is verified. |

Fill the [PR report-resolution section](../.github/PULL_REQUEST_TEMPLATE.md) with the original report, scope, reproduction, regression, native/preservation applicability, delivery and remaining limits. Use `Related to` for diagnostic, partial, unverified or functional-candidate work. Automatic closing keywords require `Report scope: complete` and populated evidence fields; the existing `branch-policy` check examines the body and introduced commit messages and reruns when the description changes. Passing this check does not qualify a save or validate the truth of a receipt. Independent review owns that assessment before manual or automatic closure.

For a suggestion, retain the intended outcome, decide accepted/declined/deferred/superseded with a reason, and write a small observable acceptance scenario before implementation. Keep the requester's proposed mechanism separate from the intended benefit. Ask a focused clarification only when unresolved intent prevents a correct decision; do the available investigation first and combine necessary questions. The requester need not design the implementation, minimize a modpack or validate a release on our behalf.

Preserve raw private inputs separately from public summaries. The [support collector](../scripts/Collect-MIRPlayerReport.ps1) can gather startup logs and existing MIR exports; its explicit settings/save options capture additional exact inputs. Its manifest records missing, truncated, unreadable and excluded material. A settings hash, redacted excerpt or stale runtime export cannot recreate absent original bytes. Read those limitations before calling a bundle reproducible, and search retained custody before requesting a new attachment.

## Work in small vertical slices

The additional F001–F012 request is a separate best-effort GitHub delivery obligation under the [target contract](../spec/targets.md#additional-historical-editions), with the nine stable editions retaining release priority. Buildable extra editions receive explicit feature/installation/qualification limits; unavailable inputs do not become invented support or implicit release blockers. The separate [early target record](../targets/early-editions.json) selects only the actual finite data adapter. F018/0.18.47 remains selected by the ordinary target record but is permanently GitHub-only experimental/best effort: its target-specific scope is metadata/package information and an actual0.18 native load/crash smoke, not a stable save, modpack, science, client or performance campaign.

Follow the maintainer's [edition scheduling order and product priorities](../spec/targets.md#primary-target-and-earlier-editions) when selecting MIR5 work. Preserve the nine stable editions through the same capability-based source and version encoding, with common feature, setting and presentation semantics wherever native capabilities permit. F018 uses the same shared implementation and codec but remains explicitly experimental/best effort. Scheduling priority does not waive final current-package and affected native checks for every stable delivered target subset. Reuse exact unchanged evidence under its original identity and state remaining gaps by edition; an unqualified stable edition remains an open release obligation.

Make a native family work end to end, then exercise a different native effect, a staged/native-owner integration and stateful caps/runtime. Keep partial packages off production saves. A successful tiny package is not a full-product migration or performance claim.

Use one implementer, one independent review responsibility and one test worker within the existing three-slot capacity. Workers must have nonoverlapping edits. Reuse running native campaigns; at most one heavy scenario per admitted machine. Exact archive libraries/settings are preserved and restored by existing qualified tools.

## Coordinate native execution and independent review through GitHub

Trusted MIR checkouts default to GPT-6.2 Sol at medium effort for the coordinator and generic delegated work. Select an explicit higher-effort model for a disputed migration or release decision. The named review profiles carry their own settings. Use ordinary programs for builds, catalogue inspection, hashing and waiting on jobs. Give a worker one input revision, an owned file set, an independent expected result and a stopping condition. [Recovery workflow](implementation/architecture-regression-response-2026-11-18.md#gunmetal-and-the-model-budget)

One integration owner coordinates the current branch, the sole native-test lane and release. The current branch and frozen test inputs are named in [progress](progress.md). An independent reviewer checks pushed commits and may prepare corrections on separate branches and PRs. Use a bounded file responsibility in each task/PR, fetch remote changes before integration, and reconcile overlapping edits explicitly. Never reset another worker's changes, force-push a shared review branch or substitute a moving branch head for a test's full source commit.

Issue comments record assignments and results; they do not start an idle Codex session. Confirm execution through an actual session response or runner job and its result. If a session is unavailable, carry urgent work forward in a separate branch through the available authorized execution lane, retain one integration owner and reconcile any late work before integration. Do not wait for an unreachable session or assume its disconnected process stopped. The existing native runner executes its reviewed named tasks; its smoke result establishes readiness, not gameplay acceptance or agent steering.

Push each reviewable unit promptly. Commit bodies and PR descriptions record the concrete defect or outcome, changed behavior, independent expected result, actual commands and results, exact source/package identities where applicable, and remaining limitations. Finish required checks and merge completed units into `dev` while later qualification continues. Merge updated `dev` into an already published work branch when needed; preserve the commit identities that reviewers and native workers consume. Keep frozen-input custody branches reachable until their jobs and evidence readback finish.

Before requesting a merge, read back the expected PR head and require successful completed results for every required check, including `branch-policy`, `verification-plan`, `native-tooling-controls` and `host-controls`. A `gh pr merge --auto` request can complete immediately when server rules do not require a pending check; it is not evidence that the checks passed. Keep this explicit verification even when the maintainer account can merge, and do not change repository controls to bypass it. After main promotion, verify the new main commit's checks and exact reviewed tree again before tagging or publication.

After verified MIR5 publication and local delivery, continue authorized bug fixes, measured performance improvements and stress qualification for the next source release. Use actual review findings and observed failures to select that work. The first stable release and each successor retain their own acceptance records.

## Local development builds, upstream changes and advanced forks

For a local replacement build, keep the official mod name `more-infinite-research`. Factorio selects one enabled version of a named mod, so this is an upgrade-style replacement of the installed MIR rather than a side-by-side installation. That identity deliberately keeps the packaged `__more-infinite-research__` imports, existing settings, technologies, migration history and API consumers pointed at the local build.

Start from `dev`; `main` contains the published release. The [local build command](#build-a-local-zip) above selects the current Factorio 2.1 edition without using the release tooling.

`--target` selects an implemented edition and derives its numeric version from `source/info.json`; it is not native qualification. For a one-off same-name package without target adaptation, use a valid five-digit distribution version and a matching output filename:

```powershell
python3 tools/package.py --source source --version 5.0.21000 --output build/packages/local/more-infinite-research_5.0.21000.zip
```

`--version` and `--target` are intentionally mutually exclusive. `--version` retains the source target's CCC edition codec while changing `info.json`, the generated changelog and the runtime API product version together for a same-edition local package; selecting a different CCC requires `--target` adaptation. To change a selected edition's local version or ordinary presentation metadata, edit the working-tree `source/info.json` while retaining the official name, then use `--target`; the target packager derives the selected edition's version, Factorio line and minimum Base dependency from that source codec and the tracked target record. Do not use `tools/release.py` for this: it freezes the official source-release identity across the retained editions and rejects a private mod name or invalid source codec. The F006–F012 best-effort data-only path separately regenerates its finite metadata, so it is not a private-branding path.

A higher private version can complicate selecting a later official build. Keeping MIR's name preserves identity, not proof that your changed prototypes/effects are save-compatible. Preserve the original save and matching archives/settings before testing; switching back to an official ZIP is not an automatic undo. Factorio records applied migration filenames per save, so rebuilding a ZIP does not rerun an already applied migration. Do not rename migrations to force replay; see the [native migration rules](https://lua-api.factorio.com/latest/auxiliary/migrations.html).

Maintain the shared cumulative migration set under the [migration contract](../spec/migrations.md#required-origin-coverage). The retained modern-origin inventory starts at MIR 1.0.0, whose tag targets Factorio 2.0, and includes all applicable published origins. For 5.0.0 prioritize exact 4.7.3 stable-edition upgrades and each materially distinct known older identity/effect/settings/schema/ownership boundary; unchanged patch labels do not require separate bespoke migration files or campaigns. Unknown histories remain explicitly deferred/unverified, not guessed or counted as passed. Recover actual filenames, mappings and necessary readers without restoring retired subsystems. A new filename is required for new exactly-once work on saves that already applied an older migration; idempotent current reconciliation is separate. Preserve origin saves and keep future MIR 5 forward-upgrade obligations, exact evidence and engine/edition limits.

Before sharing a proposed change upstream, inspect the plan, run the narrow affected controls and repository checks, and commit the bounded change. Create your own GitHub fork when ready to contribute, add its URL as a separate remote, push the feature branch there and open a PR targeting official dev. Keep personal version/branding edits out of an unrelated upstream fix. Official repository push permission is unnecessary for a local build or contribution. A local package, passing host control or successful load is not release, compatibility or native acceptance. Keep original saves and use a disposable profile for experiments.

For a companion or extension, use the documented [MIR API/SDK](api.md) and declare the official dependency. Check its documented API version and target capability, and handle optional absence. The API guide records the qualified modern subset and its limits; whole-product stable acceptance remains separate.

An advanced renamed fork is a separate product-design task, not a metadata-only build option. Before attempting it, audit its own absolute `__more-infinite-research__` imports, API/browser/settings interfaces, settings and generated technology identities, locale/shortcut/command names, `mod_changes` and active-mod references, native ownership/override/aggregate-contribution behavior, migration policy and every external consumer. Keep Base and upstream-mod recipe/prototype IDs intact; decide explicitly which fork-owned identities change and how effects interact when both products load. Factorio already gives each mod its own `storage`/legacy `global` Lua state, so do not apply a blanket storage rename. Likewise, preserve or deliberately replace only the fork's own migration history after a save-compatibility decision. A renamed fork needs its own exact package, load, API-consumer, save and coexistence evidence; it inherits none from the official package.

## Changelog ownership and formatting

Edit the root [CHANGELOG.md](../CHANGELOG.md) as the single authored release history. Keep each Markdown paragraph or bullet on one logical line and use editor soft wrapping; aim for short readable sentences rather than manually wrapping repository prose. Retain the selected MIR1–3 master releases once, all MIR4 and later source releases, and edition-specific historical scope. Reduced backport logs are not separate master release entries.

Run `python3 -B tools/changelog.py --write` after an edit. The small formatter writes the tracked [source/changelog.txt](../source/changelog.txt) projection with Factorio separators, indentation and132-character lines. Every release header retains its source version across editions. A private same-edition build changes only the current header to its selected source version; historical entries remain unchanged. Check freshness with `python3 -B tools/changelog.py`; never hand-edit the projection. Commit both files together. The [reconciliation inventory](../spec/inventory/changelog-history.json) preserves the exact prior history fingerprints and recovery sources; it is outside player packages.

## Before creating an abstraction

Show the real repeated code or concrete safety boundary, why native Factorio behavior is insufficient, what new state it retains, and which tests protect its removal/replacement. Do not create an adapter for an imagined future engine or an API function without a consumer.

Code should be concise enough to follow, not minified. Prefer ordinary arrays/maps and direct field changes. Do not hide complexity in generated data. Explain any shared Generator growth together with the total declarations/adapters/UI/tooling footprint.

## Development tools

Python is the primary implementation language for portable developer automation; Lua remains the player and native-fixture language. The existing PowerShell entry points still run the host plan and own substantial native process, workspace and GitHub administration. Their presence is not evidence of duplicate behavior. Consolidate overlapping responsibilities through a staged replacement, preserving working commands and qualified process/save custody until their replacements are reviewed.

| Responsibility | Current executable owner | Consolidation direction |
| --- | --- | --- |
| Package construction, release freeze/readback, changelog formatting and offline analysis | The existing Python tools, including `package.py`, `release.py`, `verify_public_release.py` and `changelog.py` | Share matching mechanics and keep their distinct mutation and provenance boundaries. |
| Ordered host-control selection and invocation | `tests/Test-MIR5HostControls.ps1`, with `-Plan` and `-ControlPath` | Move portable selection/execution to Python in one bounded cutover; retain one ordered control declaration and delegate from compatible PowerShell entry points. This replacement is planned, not available yet. |
| Native execution, archive-library ownership, storage admission and evidence collection | Existing governed PowerShell runners and their platform helpers | Extract only mechanics with the same contract; keep Windows/Linux process and display differences explicit. |
| Fixture construction and independent assertions | Python host controls and Lua native fixtures | Use ordinary helper modules for shared builders; keep independently specified prices, histories and expected results separate from production declarations. |

Before each tooling extraction, name its real callers, current command, replacement boundary and observable benefit: less repeated policy, a simpler contributor command or measured setup/execution savings. Transfer selection order, argument and exit behavior, runtime pins, cancellation, deadlines, output limits and preserved adverse records before retiring the old implementation. Update actual callers and this guide in the same reviewable unit. Do not maintain two independently edited control lists, create a second scheduler or require a language rewrite before continuing ready product work. There is no implemented `mir test` command.

The [historical source input list](../tests/historical-source-inputs.json) gives local setup and both host-control CI jobs the exact Git revisions they need. Run `pwsh -File tools/commands/workspace/Get-MIRHistoricalSources.ps1` to obtain missing objects from `origin`, or add `-VerifyOnly` to check a checkout offline. The controls still bind their own captured paths and SHA-256 hashes. Readers such as `tests/historical_sources.py` remain offline and reject unavailable or changed evidence.

The routine branch policy, host plan, host controls and native tooling checks use Ubuntu with PowerShell Core. The bound host workflow installs the pinned Linux Lupa 2.6 wheel for CPython 3.14 and verifies its Lua 5.2 backend. The host and historical public package workflows share the pinned zlib-ng build and require the historical archive hashes. Windows PowerShell 5.1 player-report compatibility is a manual workflow option. [Host workflow](../.github/workflows/validate.yml) · [Historical package reconstruction](../.github/workflows/worker-storage-public-inputs.yml)

Do not add executable sibling `test_*.py` imports as reusable libraries. When touching an existing coupled test, move its shared world/build/conversion operation into an ordinary helper with explicit inputs and migrate its actual consumers together. Preserve meaningful differences such as sparse Lua tables, `nil` versus `false`, mutation isolation and historical provenance. Sharing a builder must not make a candidate's output the authority for its own expected result.

Bound subprocess lifetime and output at the owning runner, including cancellation and child-process cleanup. Retain ownership checks, library restoration, original saves and failed/partial receipts. New shared launch or collection helpers must preserve those guarantees and must not infer native acceptance from a successful launch or an infrastructure receipt. Record preparation, execution and collection time separately when evaluating a tooling optimization; raw file or language counts are not elapsed-time evidence.

Use the governed native fixture runner with an exact engine, profile and archives for new gameplay work. The original private gear-slice command pinned to the first MIR5 build remains available in Git with its historical evidence. [Current fixture runner](../tools/Invoke-NativeFixture.ps1) · [Original gear-slice script](https://github.com/Julesc013/more-infinite-research/blob/c7c815d831c434a45d1965fe7e4acc1f0de3786d/tools/Invoke-NativeSlice.ps1)

For ordered same-edition save transitions use the shared [native fixture chain owner](../tools/Invoke-NativeFixtureChain.ps1), rather than another per-campaign lease/process script. A reviewed `MIRNativeFixtureChainV1` packet names the exact checkout/head, fixture commit, candidate tree, independently verified release inventories, all input hashes, raw projection-member to committed Git-blob mappings, separate stage archives/projections/profiles/storage plans, prior same-edition phase (or fresh source) and absent dispatcher result/control roots. `-Plan -PacketPath <packet> -PacketSha256 <hash>` checks the ordered graph and projected input identities without running Factorio. The existing native dispatcher must admit execution. Each successful leg uses the original runner, lends its durable archive lock, verifies the protected predecessor, observes two cold loads and returns one complete save and receipt; aggregate results are create-once, including failure. Keep special prepared transfers and real-client scenarios in their existing specific owners when their admission or observation differs.

For an exact historical package loader-only check, use the same runner with `-HistoricalLoadOnly -CreateOnly -HistoricalTarget f013 -CaseName historical-load-only` (select the corresponding stable historical target). Omit fixture sources and fixture metadata; supply a Defaults profile with exactly enabled Base and MIR, the target and Factorio line, the minimum engine/version SHA-256, and the sole selected MIR ZIP SHA-256. Supply the same SHA-256 as `-ExpectedMIRArchiveSha256`. The legacy process path verifies the loaded selection, natural create exit, save ZIP integrity and restored library controls; it performs no lab, migration or cold-reload qualification. Use the existing governed output/storage admission and retain the exact result before disposing of the fresh map.

A protected Factorio 2.0.77 save can be checked against a previously witnessed configuration before replay. Run `python3 -B tools/read_save_mod_checksums.py <save.zip> --witness <witness.json>`. The witness is a JSON object keyed by mod name, with `version` and `data_checksum` in each row. Record the save SHA-256 from the result, verify the actual archive bytes against the original SHA-256 inventory and replay the predecessor to establish the historical research price.

## Test selection

For a bounded host batch, use `-ControlPath` with exact paths from the driver. For example, `./tests/Test-MIR5HostControls.ps1 -LuaRuntimeDir $luaRuntime -ControlPath 'tests/test_library.py','tests/test_library_model.py'` runs those two scripts in plan order. Adding `-Plan` prints the selected rows. Invoke from PowerShell, or use `pwsh -Command` with a PowerShell array literal; an external `pwsh -File` comma-joined argument is one string, not separate paths. A selection containing only non-Lua controls does not resolve or require Lupa; a selection containing a Lua control retains the pinned-runtime prerequisite. Invoking the driver with only the pinned Lua directory runs the full host gate. It uses `python3` when the system provides Python under that name alone.

Follow [verification](../spec/verification.md). Run cheap affected checks first, native slices for changed gameplay, migrations/clients when state is affected, and the full relevant frozen-candidate campaign before release. A documentation typo is not a new native campaign. A new engine is not covered by an old native receipt.

Use English for release notes, progress updates, player-facing screenshots and visual-design reviews. Explicitly set `locale=en` in private graphical review configurations rather than inheriting a machine or previous fixture locale. Review batches use English only unless the maintainer requests another language. A bilingual or localized regression remains separately labelled evidence, not a substitute for the English preview. Never remove supported translations or change a normal player's preferences as an incidental test operation.

Use [the shared test version aliases](../tests/mir_test_versions.py) wherever a test needs an edition's distribution version: `current_alias("f210")` follows the first authored source-release heading in `CHANGELOG.md`, while `alias_for("5.0.16", "f200")` selects an explicit source release and edition. Each alias supplies `distribution_version`, `python_literal`, `lua_literal`, `json_literal`, `dependency`, `archive_root`, `archive_name` and `archive_path(directory)`, so Python expectations, embedded Lua, JSON, dependency metadata and ZIP paths share one test-only mapping for all declared editions. Keep independent codec golden vectors, invalid-version opponents, published migration filenames and historical/native input pins explicit; a formatting alias does not make different editions or saved histories interchangeable. Tests must not derive expected versions from the production encoder they are checking.

The ATAN, K2, automatic-family and BobTech controls bind their recorded historical selectors, qualification source and automatic-family logs; the named prerequisite-repair control binds its published 4.7.3 source; the automatic worker owner-contract regression binds exact `411b74c364bee277b7f8bedc80679aa602935682`; the published5.0.17 cap-admission regression binds three hashed producer modules from exact `17e78c4d5d339413668e30e8eb422b915d390179`, byte-identical to their published B0BF archive members; F210 capture and prepared-fixture controls bind their recorded raw sources and runtime members; the Library render fixture binds its retained0.1.4 actor from `2fd5d0fcfd1e4173284bbae8d61a8293d439977c` and the retained0.1.5 pre-active-mod actor from `15f1c5d02574873dbbac7957c254acc2563b7341`. Before running these controls in a shallow checkout, run the shared [historical source setup](../tools/commands/workspace/Get-MIRHistoricalSources.ps1) that CI uses. The readers have no network, moving-HEAD or current-file fallback. Historical package-helper receipts remain immutable; when the helper later changes, current code must instead prove exact selected-member and archive-output equivalence. Current MIR5 settings/catalogue assertions continue to read current source.

A test correction needs independent evidence. A resource refusal is not a pass, fail or timing sample. A path-only rename still needs package member equality and final-layout smoke, because import and package mistakes are real defects.

The [Linux Library input child](../tools/Invoke-LibraryNativeInputLinux.py) consumes one hash-bound legacy `MIRLibraryNativeInputV1` action and a separately hash-bound private-X/process binding. Its `--validate-only` mode checks the finite schema without opening X or observing a process. Execution is Linux-only, targets one owned English or German client on a private local display, and permits only the existing bounded ASCII text, mouse click/drag and Escape/E/Tab actions. The distinct Linux-only `MIRLinuxLibraryNativeClearTextV1` request has one `clear` action, which issues only Ctrl+A then Backspace under the same identity, focus and lifetime guards; it is not a general chord, Unicode or command channel. It does not launch a client, select mods, operate saves, supervise a campaign or qualify GUI delivery. The governed caller must retain raw streams and input receipts, bind its deadline and exact process/window identities, and observe the actual native GUI outcome separately. Unicode input remains a distinct unqualified boundary; the existing Windows child is unchanged.

The [Linux Library display child](../tools/Invoke-LibraryLinuxDisplay.py) starts one hash-bound private local display for a fixed English or German client role. Its schema mode does not launch X. The governed parent owns host-idle checks, resource and campaign admission, the finite peer-display receipts, client lifecycle and Library assertions. The child verifies only its selected display's absence, binary/helper pins, spawned process lifetime, local socket/lock, restricted viewer socket, authority file and absence of network listeners; it stops on caller control, EOF or a bounded deadline and preserves changed foreign objects during cleanup. A successful display receipt proves infrastructure custody only and does not qualify a client, GUI, export or stable behavior.

For interactive graphical Factorio work on Gunmetal, start the XFCE desktop session and use the configured RDP connection from Aero 15X or Black Glass. Use SSH for setup and evidence collection. Record the session's engine, profile and renderer with any result that depends on them.

For unattended forced-stop cleanup, a reviewed graphical launcher opts into the guarded recovery in the [Linux exit recorder](../tools/commands/workspace/Record-MIRGunmetalNativeExit.sh). Bind `--recover-displays` with the exact Python and display entrypoint paths, matching display module SHA-256 and actual case root. Pass the session directory for multiplayer runs so the recorder can find the fixture's `display-plans/client-*.json` and the matching readiness receipts. The recovery verifies the retained process, listener and filesystem identities before moving an abandoned slot into custody. The exit recorder keeps the original service outcome. The paired native rehearsal forced a stop and reused both recovered addresses. [Display recovery rehearsal](https://github.com/Julesc013/more-infinite-research/pull/2339)

Keep the recovery arguments for a requested stop. Systemd can report `SERVICE_RESULT=success` alongside `EXIT_CODE=killed` and `EXIT_STATUS=TERM`. An exit is clean only when the manager reports `success`, `exited` and `0` together. Before admitting another direct-library job, verify the original controls and archive hashes under the library lock. If the stopped actor left an activation journal or owned archive copies, retain the journal and use the existing library restoration routines with the protected pre-run state and staged archive pins.

For the paired Library refresh timing actor using Defaults settings, [Restore-MIRInterruptedDirectLibrary.ps1](../tools/commands/workspace/Restore-MIRInterruptedDirectLibrary.ps1) can restore a stopped attempt. First retain the terminal receipt, `terminal/before.json`, `inputs.json`, the existing journal and the active `mod-list.json`. Supply the stopped PowerShell owner's PID and the retained hashes of the snapshot, timing inputs, journal and active mod list as applicable. Keep the original input archives available at their pinned paths. Under the existing library lock the command checks for a stopped owner, verifies the staged archives against retained inputs, restores the controls and checks the complete pre-run snapshot. Retain the recovery readback before admitting the next job.

When a job supplies its own `ExecStopPost` cleanup, wait for cleanup to finish and end the wrapper with `exec /usr/bin/bash <exit-recorder> <packet-sha256>`. The recorder keeps the stop process identity required for systemd journal attribution. A child process can emit the same text without the trusted unit and invocation fields. Let cleanup errors exit before recording success, and retain the controller output and dispatcher terminal if attribution is missing. [Systemd journal fields](https://www.freedesktop.org/software/systemd/man/latest/systemd.journal-fields.html#Trusted%20Journal%20Fields)

The [Linux Library capture child](../tools/Invoke-LibraryLinuxCapture.py) reuses the input child's process/window identity checks for one hash-bound read-only capture on the English or German private display. The caller pins the entrypoint and supplies the separate input/window helper hashes; both helpers are verified before their source is evaluated. It preserves bounded raw XWD and stderr, converts only the admitted TrueColor or complete identity-DirectColor format to PNG, and refuses existing output names. The one-second presentation wait remains subject to independent phase-to-image review. Its `--validate-only` path checks schemas and input hashes without live process or X access. The caller owns admission, displays, clients, phase association and cleanup. Every capture receipt retains `native_gui_acceptance=false`; a separate review records acceptance.

For a historical source oracle, reuse a trusted exact-input reference or observe the unmodified published archive's data/settings defaults before accelerating a save fixture; compare archived functions where needed. Keep host environments faithful to the separate settings, game-data and runtime stages: raw setting prototypes/defaults belong to the settings stage, while game data reads effective `settings.startup` values. Never supply raw setting prototypes in a mock game-data stage. Validate unit ingredients and prerequisites independently; a gate may add a prerequisite without adding an ingredient. Preserve original captures and failed fixture receipts when correcting expectations. The [MIR1.1 reference](../spec/evidence/migration-origin-110-published-defaults-native-chain-r01.json) and [fixture adverses](../spec/evidence/modern-origin-fixture-native-adverses-r01.json) show these boundaries.

For a native fixture, the caller must provision the selected, hash-pinned ZIP in the direct library before invoking `Invoke-NativeFixture.ps1`; that runner verifies fixtures but never packages or stages them. Build each `FixtureSources` directory as a checkout-local temporary projection containing exactly the package record's members, then verify it against the selected container before admission. For a committed input, package with `--revision <full-commit>` and project the selected raw Git blobs from that same commit; do not copy a Windows working tree whose `autocrlf` policy may have changed the selected Lua or JSON bytes. A deliberately local, unpinned experiment may use its working-tree bytes, but it is not interchangeable with a strict profile archive pin. Do not pass a canonical fixture directory wholesale when it includes alternate metadata such as `info-f200.json` that is intentionally absent from the selected F210 ZIP.

For an existing stage fixture that composes stage wrappers with shared Lua files, the packager has no shared-member selector. Project only those exact raw Git blobs, retain a per-member source commit/path/blob/hash/byte mapping, and package that ordinary temporary directory with the unchanged packager. Its `source_commit` remains truthfully null; the separate mapping and selected archive hash establish the committed provenance. Do not modify the packager's Git reader to disguise the projection as a tracked root. Pass that exact member projection to the fixture guard. If an already installed observer has identical verified members but different ZIP-container bytes, retain both containers and create an explicitly hash-bound execution-profile copy selecting the existing archive; never replace it or silently reinterpret the original profile's pin. The generic fixture runner binds case and initial/reload markers; a multi-stage case controller must additionally bind the expected role, stage order and each protected predecessor save hash.

```powershell
$revision = git rev-parse HEAD
$packageRecord = python3 .\tools\package.py --source $canonicalFixtureSource --revision $revision --output $selectedArchive | ConvertFrom-Json
$projection = Join-Path $OutputRoot 'fixture-source'
if (Test-Path -LiteralPath $projection) { throw "Preserve existing fixture projection: $projection" }
$sourceRoot = 'tests/fixtures/<selected-fixture>' # repository-relative; not an absolute working-tree path
@'
from pathlib import Path
import subprocess, sys
revision, source_root, projection, *members = sys.argv[1:]
for member in members:
    raw = subprocess.check_output(["git", "show", f"{revision}:{source_root}/{member}"])
    destination = Path(projection, member)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(raw)
'@ | python3 - $revision $sourceRoot $projection $packageRecord.members.path
.\tools\Invoke-NativeFixture.ps1 -ArchiveLibrary $library -FixtureSources $projection <other exact arguments>
```

The library archive must already match the profile's selected archive SHA256; a same-name container with different bytes is refused. The projection is caller-owned temporary input, not a ZIP extraction, dependency copy or a substitute for the profile's engine/archive admission. Do not pipe `git show` through text cmdlets when creating that projection: its selected blobs are binary input, even where an individual member happens to be text.

The F200 profile-native witness is the narrowly admitted alternate-metadata case: use `--fixture-info info-f200.json` together with `--revision <full-commit>` when packaging its direct `tests/fixtures/<fixture>` source. The packager reads that alternate as a raw Git blob from the selected commit and emits it only as archive `info.json`, recording its source path, blob, hash and byte count; shared fixture members remain raw Git members from that same commit. This selector rejects player source, untracked or path-like metadata names, and `--target` or `--version`, so it cannot materialize a player edition or rewrite the exact fixture metadata.

For a pinned headless engine, pass `-Headless` to `tools/Invoke-PrototypeCapture.ps1` or `tools/Invoke-NativeFixture.ps1`. Both use the shared CLI selector to omit the graphical audio option and record the declared selection; prototype captures also record the full argument vector. The default graphical arguments and existing historical0.13/0.14 audio exclusions remain unchanged. Select the actual distribution explicitly alongside its exact engine/profile hashes; the operating system and executable filename do not establish CLI capabilities.

When the exact MIR ZIP is frozen outside the direct library, use `Invoke-PrototypeCapture.ps1 -StageExternalMIRArchive -MIRArchive <frozen-zip> -ExpectedMIRArchiveSha256 <hash>` with the Linux bound storage plan. Admission precedes the single owned staging copy; reobserve the remaining control/library allocations and matching mounts before copying, then reobserve the installed lease before capture. The existing staged archive lease holds the library lock, refuses differing same-name archives and restores the controls before returning the staged archive. Retain the original frozen ZIP and both lease receipts until readback; retire the admitted duplicate with the validated scratch. On interruption, preserve the journals and use the existing staged lease recovery before another capture; do not remove the installed archive or journal manually. This is a data-stage observation only.

Probes claiming the complete loaded-mod selection check its observability before launching the engine. A selected mod without a Lua settings or data-stage entry requires an explicitly selected, hash-bound `-ActiveModsObserver` whose reporting script is present. Use the existing read-only active-mods fixture when needed. The shared launch guard serves prototype captures, replay captures, ordinary-menu measurements and modern fixture stages; historical process modes retain their established log protocol. A successful preflight does not prove the loaded selection: the actual native log must still supply the complete, consistent names and versions, including asset-only mods.

## Prepare a witnessed legacy worker save

Use an existing MIR source checkout that contains `tools/Invoke-MIRLegacyPreparation.ps1`. The 5.0.32 release archives predate this command. The recovery source is public and available without a GitHub account.

If Git is installed, run these commands in PowerShell 7 to fetch the pinned recovery sources without checking out the test fixtures or evidence.

```powershell
git clone --branch dev --depth 1 --no-tags --filter=blob:none --sparse https://github.com/Julesc013/more-infinite-research.git mir-recovery
git -C mir-recovery fetch --depth 1 --no-tags --filter=blob:none origin 5ce159421169e8e8e424e3d1b7ec2a4e8212b403
git -C mir-recovery switch --detach FETCH_HEAD
git -C mir-recovery sparse-checkout set tools source/research
Set-Location mir-recovery
```

If you prefer a ZIP download, extract the same pinned source snapshot into a writable folder and open that folder in PowerShell 7. The full source download is about 122 MiB. [Download the pinned source ZIP](https://codeload.github.com/Julesc013/more-infinite-research/zip/5ce159421169e8e8e424e3d1b7ec2a4e8212b403)

### Get the matching preparation tools

For a 5.0.63 Space Exploration upgrade, [download the matching preparation source ZIP](https://codeload.github.com/Julesc013/more-infinite-research/zip/refs/tags/v5.0.63), extract it and open the extracted directory in PowerShell 7. You can use the ZIP without a GitHub account or Git. If you already use Git, the following fetches just the preparation sources:

```powershell
git clone --branch v5.0.63 --depth 1 --filter=blob:none --sparse https://github.com/Julesc013/more-infinite-research.git mir-recovery
git -C mir-recovery sparse-checkout set tools source/research source/compatibility
Set-Location mir-recovery
```

### Run preparation locally

To prepare the copy locally, exit Factorio and run the command below with PowerShell 7 and Python 3.11 or later. On Linux, the command uses `python3` when available. Pass `-Python` to select a specific interpreter. Use the untouched original save, the exact Factorio installation and a writable directory containing the original mod ZIPs. The command accepts the MIR 4.7.20002 and Space Exploration 0.7.57 route on Factorio 2.0.77, and the MIR 4.7.21003 worker route with synchronized Space Age mods on Factorio 2.1.23, 2.1.24, 2.1.25 or 2.1.26. Use a fresh output directory under `build/tmp` or `build/p`.

```powershell
& ./tools/Invoke-MIRLegacyPreparation.ps1 `
  -OriginalSave path/to/original-save.zip `
  -FactorioBin path/to/factorio/bin/x64/factorio `
  -ArchiveLibrary path/to/original-mod-archives `
  -OutputRoot build/tmp/legacy-preparation
```

The command checks the saved mod versions before reserving resources for Factorio or creating output. It recovers the startup settings and uses one private Factorio server launch. The command compares that server's startup checksums with the untouched save before asking it to record the original research on a paused copy. A separate old settings file or startup log is unnecessary. The command waits for Factorio to finish writing the requested save, then checks all ZIP member CRCs, the saved mod selection and startup settings before reporting success. The result names the prepared save, recovered settings and preparation ZIP. Keep these three files together for the first MIR5 load with the original add-ons. The original save stays on your machine and the command restores the archive directory controls. Managed Linux runs with a separate data destination use the existing `-LinuxStoragePlanPath` and `-LinuxStoragePlanSha256` options.

### Upgrade a Space Exploration save in one command

On Factorio 2.0.77 with Space Exploration 0.7.57, run the local command against the untouched MIR 4.7.20002 save. Choose a writable archive directory with the original saved mods and a fresh output directory. The command captures paid research under the original mod versions, verifies and saves each handoff through 5.0.20051 and 5.0.20059, then updates and cold-loads the final 5.0.20063 save twice. It uses matching intermediate ZIPs from the archive directory or downloads and verifies those two public assets. A successful `result.json` reports `upgraded` and names `successor_save`, `archive` and `startup_settings`. Use those three files with MIR 5.0.20063 and the same add-ons. Keep the original save and mod ZIPs.

Open PowerShell 7 in the extracted source directory. Substitute your paths and the SHA-256 for `more-infinite-research_5.0.20063.zip` from the release's `SHA256SUMS.txt` in the command below.

```powershell
& ./tools/Invoke-MIRLegacyPreparation.ps1 `
  -OriginalSave 'C:/path/to/original-save.zip' `
  -FactorioBin 'C:/path/to/Factorio-2.0.77/bin/x64/factorio.exe' `
  -ArchiveLibrary 'C:/path/to/original-mod-archives' `
  -UpgradeArchive 'C:/path/to/more-infinite-research_5.0.20063.zip' `
  -UpgradeArchiveSha256 '<copy the SHA256 here>' `
  -OutputRoot build/tmp/legacy-recovery-5063
```

To resume an exact 5.0.20051 save produced by the earlier command, pass the saved `successor_save` as `-OriginalSave` and add `-PreparedRecoveryReceipt path/to/earlier-output/result.json`. Keep the matching helper at the path recorded in that receipt, keep the same other mods and choose a new output directory. The command verifies the save, helper and startup settings, then begins with the 5.0.20059 handoff. If the receipt or helper is missing, run from the untouched 4.7.20002 save. Retain the `recovery_handoffs` and stage logs if a load fails.

For the verified older-price worker cargo route on Linux, use `v5.0.37` in the sparse checkout command above. Pass `more-infinite-research_5.0.20037.zip` and its SHA-256 from the same release, leaving the original add-on selection intact. Use the generated successor, helper and startup settings together with MIR 5.0.20037. Keep the helper enabled through the remaining paid worker research. [5.0.37 downloads](https://github.com/Julesc013/more-infinite-research/releases/tag/v5.0.37) · [Ordinary lab and cold-load evidence](progress.md#ordinary-lab-payment-after-5037-space-exploration-recovery)

For the supported Py Coal upgrade, use the same command with the Factorio 2.0 ZIP, checksum and preparation tool from the release that includes Py Coal recovery. Start with the old save and keep the original mod selection and startup settings through the first upgraded save. [Py Coal recovery scope](support.md#preparing-a-py-coal-save)

### Upgrade a MIR 4.7 Space Age save in one command

If the direct upgrade reports an unverified add-on predecessor, the worker history needs a witness from the original configuration; an apparently empty loaded worker is not proof that older work was absent. Keep the original save and all its saved mod versions and startup settings. Use the exact same Factorio 2.1.23, 2.1.24, 2.1.25 or 2.1.26 engine and synchronized official mods. Obtain the source tools and Factorio 2.1 ZIP and checksum from the release supplying this route (minimum MIR 5.0.47 for Factorio 2.1.23–2.1.25, MIR 5.0.57 for Factorio 2.1.26).

Run the [local preparation command](#run-preparation-locally) with the original save and add `-UpgradeArchive path/to/more-infinite-research_5.0.21047.zip` and `-UpgradeArchiveSha256 <sha256 from SHA256SUMS.txt>`, using a fresh output directory. The existing command witnesses every force's worker state under the original archives, opens a separate prepared copy with the corrected MIR, verifies its saved roster/startup settings and checks two cold starts. This does not qualify changing the engine patch or mod selection during that first transfer. The returned helper stays with the upgraded save until outstanding worker work has been settled; check the actual paid research and queue before adopting the copy. Do not force a transfer if the historical and current work contracts differ.

### Prepare an empty fixed-credit Space Age removal

MIR 5.0.48 contains the fixed-credit removal route from #3135. The exact published 5.0.20047 to frozen 5.0.20048 positive and paid-opposing native route passed; the earlier private qualification retains its original package identity. [Exact evidence](progress.md#frozen-5048-exact-modern-package-qualification) A missing signed-credit row and a zero recorded offset do not establish that its old research was uninvested. Keep the untouched save, exact source engine, saved archives and startup settings. Run the existing local preparation command with the additional `-FixedCreditRemoval` switch and no `-UpgradeArchive` arguments. Use a fresh bounded output directory.

```powershell
pwsh -NoProfile -File tools/Invoke-MIRLegacyPreparation.ps1 -OriginalSave path/to/original.zip -FactorioBin path/to/factorio -ArchiveLibrary path/to/original-mods -OutputRoot path/to/prepared-removal -FixedCreditRemoval
```

The command returns `prepared_save`, `startup_settings` and the matching private helper `archive` (0.1.2). It verifies the original version/checksum roster and the separately saved paused copy; it does not automatically remove Space Age or claim a successor pass. Use only a successor package containing the fixed-credit correction, activate the returned startup settings file exactly, leave every other mod unchanged, and keep the helper for the qualified removal/re-addition sequence. If the load reports changed startup settings, stop: a matching file or unchanged visible values does not override the engine report. Restore the untouched original. Test a MIR-only upgrade under the original full selection on a separate save, then prepare anew before attempting a later removal. Do not turn an unverified staged route into a new direct-removal guarantee. After successful re-addition, save a separate copy, disable only the preparation helper and check the complete returned frame and cold reloads before adopting it; the exact F200 helper-free continuation passed. The native guard admits only fully uninvested disappearing named identities on every affected force. An invested, partial or unobservable row remains refused; never use a different helper, edit the witness or delete the original. The [exact Linux result](progress.md#prepared-fixed-credit-removal-and-native-space-age-return) covers the controlled prepared route; the separate actual paid opposition refused with the original paid work preserved and no successor. Other profiles and Windows preparation remain separate.

### Upgrade a BobTech Space Age save in one command

For the MIR 5 BobTech Space Age route, use the tools from the source tag of the release supplying the corrected science-productivity contract, alongside that release's Factorio 2.1 ZIP and matching checksum. If using the sparse checkout procedure above, include the compatibility declarations: `git -C mir-recovery sparse-checkout set tools source/research source/compatibility`. Do not use the 5.0.33 tools for this correction.

Exit Factorio. In the selected source checkout, run the command with PowerShell 7 and Python 3.11 or later. Use the same Factorio 2.1 patch that produced the protected save, a writable directory containing its exact original archives, a separate corrected MIR ZIP, and a fresh output directory. Replace the example paths and checksum with your verified inputs.

```powershell
& ./tools/Invoke-MIRLegacyPreparation.ps1 `
  -OriginalSave path/to/untouched-MIR5-save.zip `
  -FactorioBin path/to/factorio/bin/x64/factorio `
  -ArchiveLibrary path/to/original-mod-archives `
  -OutputRoot build/tmp/bobtech-preparation `
  -UpgradeArchive path/to/more-infinite-research_5.0.21046.zip `
  -UpgradeArchiveSha256 <sha256 from SHA256SUMS.txt>
```

The procedure verifies the predecessor save and startup checksums, captures the actual research terms, then runs the old-contract transfer and current-contract handoff in order. A successful result reports `upgraded`, `q114_phases` containing `old` and `current`, `cold_loads` equal to 2, and the `successor_save`, `archive` and `startup_settings` paths. Use those three delivered files with the corrected MIR ZIP and identical remaining mods. The old-phase helper is internal to the command, not a second helper to install. Retain the delivered helper at its exact engine patch until all outstanding old-price research has settled. [Player instructions and scope](support.md#preparing-a-bobtech-space-age-save)

For a prepared Space Age save, capture under the exact original known Factorio patch. The one-command procedure uses that same engine. A separate protected prepared copy may attempt a canonical forward 2.1 patch with all five official mods updated together and their exact original versions reported by Factorio. If an older helper pins the source patch exactly, prepare again from the untouched original with the current command. Keep the original third-party add-ons and worker settings on the first MIR5 load. The worker checkpoint must corroborate every captured worker term, bonus, force flag, paid work and queue before transfer. Refuse and retain the original if any observation differs; do not infer native qualification for an untested future engine.

On the verified development route, finish the transferred active worker level and save the 2.1.25 upgrade before disabling the preparation mod. Open a separate copy with the same settings and remaining mods. Check the cargo bonus, unfinished research and queue, then save and reload the copy before adopting it. [Space Age replay](progress.md#factorio-21-prepared-worker-upgrade-and-helper-removal)

For Space Exploration, follow the [support guide's preparation and upgrade steps](support.md#preparing-a-space-exploration-save). The published 5.0.32 recipe replay supports removing the helper after ordinary completion or while the transferred recipe progress is parked. Some unfinished older-price worker cargo research requires the helper until its own transfer settles. [Published casting replay](progress.md#local-preparation-of-the-protected-foundry-save) · [Cancellation and helper removal](progress.md#cancelling-prepared-recipe-research-and-removing-the-helper) · [Development replay for uncapped worker research](progress.md#current-local-preparation-and-helper-removal-for-uncapped-worker-research)

When a development build uses a separate technology to retain the old recipe terms or effects, keep the helper enabled until every transferred level finishes, including parked research. After the last transferred level completes, save under a new name, disable the helper and open that copy with the same remaining mods and settings. Check the next ordinary level and retained recipe bonuses before adopting the copy. [Verified helper removal after repeated recipe work](progress.md#helper-removal-after-repeated-prepared-recipe-work)

### Manual preparation

The steps below use the preparation tools in the selected checkout.

If the old startup log is missing, run `python3 -B tools/read_save_mod_checksums.py <save.zip> --list-saved-mods`. Use the saved versions to locate the old archives, then start Factorio with that selection and the original startup settings. Check the new startup log against the untouched save before loading the predecessor. The roster includes saved data checksums for comparison. Archive bytes, startup settings and old research effects still require their own verification.

The save reader supports the observed Factorio 2.0.77, 2.1.23, 2.1.24, 2.1.25 and 2.1.26 map formats. Use `--write-saved-startup <new-file>` to recover the scalar startup settings and `--factorio-log <log-file>` to verify the exact engine patch and saved mod checksums. The receipt identifies the settings-file format separately when it differs from the save's engine. These operations establish the predecessor configuration. Paid research effects and unfinished work still come from the running predecessor.

The manual procedure uses the same predecessor profiles as the local command. Use the settings already in the save. Keep the untouched save, exact mod archives and startup settings. Start Factorio with that installation and selection and retain its `factorio-current.log` as `original-factorio.log`. The builder compares the log's native checksums and reported versions with the original save. Keep the archive hashes and startup settings with the original. Asset-only mods may have no version line in the log. The preparation mod also checks the complete live version selection when the command runs.

For the Space Age worker route, keep the exact original engine and add-on selection when capturing the prepared copy. The destination may keep that patch or attempt the witnessed synchronized forward path described above. The checkpoint records the worker contract, settings, force flags and paid work. Both the verified 2.1.24 and 2.1.25 replays kept the preparation mod selected through both cold loads. [Prepared Space Age worker replays](progress.md#prepared-space-age-worker-transfer-with-an-unlisted-add-on)

If the original `mod-settings.dat` is missing, use the matching Factorio 2.0.77 headless installation to sync a protected save copy. First verify that the exact saved mod versions are available in the test setup. Use a disposable configuration and mod directory because Factorio rewrites the mod selection and settings. The shared direct-library runner deliberately refuses sync operations.

```powershell
& path/to/factorio --config path/to/test-config.ini --mod-directory path/to/test-mods --sync-mods path/to/protected-copy.zip
```

Start Factorio again with the recovered settings and exact selection to produce a fresh startup log. Verify that log against the untouched save before using it as the preparation witness. The [native sync observation](progress.md#factorio-2077-recovery-of-saved-startup-settings) verifies a nondefault saved startup value on the exact headless engine. The predecessor still supplies the paid research evidence during preparation.

The builder packages `tools/worker_storage_preparation.lua` as the private mod's `control.lua`. The player editions share the checkpoint reader, and the Factorio 1.1 edition registers its own engine-upgrade command. Keep earlier preparation archives with their original witness and hash.

```powershell
python3 -B tools/build_worker_storage_preparation.py path/to/original-save.zip --factorio-log path/to/original-factorio.log --output-directory build/worker-preparation
```

Enable the generated ZIP and restart with the original selection and settings. Open a separate copy of the original save. Before invoking the command, check the new startup log against the untouched save. The check allows the one preparation-mod row and requires the original checksums for all other mods.

```powershell
python3 -B tools/read_save_mod_checksums.py path/to/original-save.zip --factorio-log path/to/factorio-current.log --with-preparation
```

When that check passes, run `/mir-prepare-legacy-worker prepare` as an administrator. If it reports that recipe productivity preparation is unavailable, stop and keep the original save. Otherwise, save the paused copy under a new name and exit. For Space Exploration, the successful command writes `script-output/mir-prepared-recipe-work.json` in the Factorio user data directory of the administrator or server that ran it. Keep the export and the startup log from that run with the paused copy.

For the Space Exploration successor, build the helper again with both of those files, even if the recipe export contains an empty list.

```powershell
python3 -B tools/build_worker_storage_preparation.py path/to/original-save.zip --factorio-log path/to/factorio-current.log --recipe-work path/to/script-output/mir-prepared-recipe-work.json --output-directory build/worker-preparation-successor
```

Use the resulting helper ZIP for the Space Exploration upgrade. For Space Age, use the original preparation ZIP. Open the paused copy with the qualified MIR5 archive and the same add-ons and settings. Verify the earned effects, unfinished research and queue, then save the successor separately. For an existing JSON witness, the builder and checksum reader still accept `--witness path/to/original-mods.json` when generating the initial helper. Later add-on or settings changes have separate acceptance cases.

For a later add-on change that affects the worker price, the qualification build accepts `--previous-formula` with the exact formula observed in the witnessed predecessor. Use that preparation archive from the beginning. With MIR5 and the old add-on still loaded, run `/mir-prepare-legacy-worker prepare-addon-change` and save another paused copy. Keep the same engine, MIR5 archive, Space Exploration, preparation mod and startup settings for the add-on change. Retain the preparation mod until the old-priced work has finished and the ordinary worker owns the earned levels again. Verify the pack cost, earned cargo, remaining queue and cold loads in this case before offering the procedure to players.

### Recover a missing Factorio 2.0.77 startup settings file

Use the protected save to reconstruct its startup settings when the original `mod-settings.dat` is missing. The reader writes a startup settings file at a new path and reports both hashes and the saved roster. Keep the output with the protected save and exact predecessor archives.

```powershell
python3 -B tools/read_save_mod_checksums.py path/to/original-save.zip --write-saved-startup path/to/recovered/mod-settings.dat
```

Use the recovered settings with the exact archived versions and verify a fresh startup log before witnessing paid research. The [protected Foundry replay](progress.md#saved-startup-settings-recovery-on-the-protected-foundry-predecessor) matched all 22 saved mod checksums. For settings beyond the bounded reader's format or size, use Factorio's `--sync-mods` in a disposable setup with the exact archives available. [Factorio command reference](https://wiki.factorio.com/Command_line_parameters)

## Recover an exact published catalogue

`tools/recover_modern_catalogue.py recover` accepts `--published-version` for an exact same-target MIR4.7 numeric distribution, such as `4.7.21003` or `4.7.20003`. Omitting it retains the original `4.7.21000`/`4.7.20000` recovery contract. Every supplied published arm, including optional K2SO, must match that version; engine, archive, capture-hash and paired-input checks still apply. MIR5 is never admitted as the published oracle.

For the outstanding default F2104.7.3 row-set check, the native owner can use `tests/profiles/base-f210-2123.json` and `tests/profiles/space-age-f210-2123.json`. Both select only their exact official2.1.23 closure and Defaults, omitting MIR and every gameplay fixture. Capture a no-MIR and exact B6 arm for each through `tools/Invoke-PrototypeCapture.ps1`; the published arms pass `-MIRArchive` and `-ExpectedMIRArchiveSha256` together. Bind the real engine/library/output/resource inputs under the existing exclusive native assignment. A seeded or accelerated upgrade fixture is not an unmodified default reference.

After those four actual captures, the following recovery command uses their caller-supplied roots and a new output path. It does not run Factorio or turn host/synthetic captures into native evidence:

```powershell
$recoveryArguments = @(
  '--target', 'f210', '--published-version', '4.7.21003',
  '--base-no-mir', $baseNoMirCapture, '--base-published', $baseB6Capture,
  '--space-age-no-mir', $spaceAgeNoMirCapture, '--space-age-published', $spaceAgeB6Capture,
  '--output', $newCataloguePath
)
python3 -B tools/recover_modern_catalogue.py recover @recoveryArguments
```

Preserve `spec/inventory/modern-f210-470.json` and existing receipts as the original fixed4.7.21000 inputs. Compare the newly recovered complete B6 public/native-owner rows with the finite upgrade fixture plan before claiming complete B6 coverage. Resolve omissions or deliberate differences independently; raw catalogue recovery alone does not qualify MIR5 effects, saves, clients or performance.

## Isolated client launches

Use the governed Gunmetal runner for unattended graphical checks. For interactive diagnosis, start an Xfce session when needed and use RDP from Aero 15X or Black Glass. Use SSH to submit jobs and collect their results. Keep interactive sessions clear of admitted timing runs.

Reuse the selected engine by its exact executable path. Keep each client's ordinary `config.ini`, `write-data`, logs and saves beneath that assignment's existing `build/tmp` output root; keep verified dependency archives in the engine-family direct `testmods` library. Each client needs a separate writable directory, not a second game installation or a `TestProfiles` directory inside Steam. The existing native harness generates these configurations and owns their restoration/custody.

`--config` selects a normal `config.ini`, whose `[path]` section supplies explicit `read-data` and `write-data` paths; it does not select an alternate `config-path.cfg` or disable Steamworks. Leave the installed `config-path.cfg`, Steam Cloud settings, normal profile and Steam depot untouched. The installed `use-system-read-write-data-directories` option controls default data paths, not Steam authentication. See the official [command-line options](https://wiki.factorio.com/Command_line_parameters) and [application-directory guide](https://wiki.factorio.com/Application_directory).

Factorio's [developer explanation for2.1](https://forums.factorio.com/viewtopic.php?t=131164) says the Steam build uses Steam Cloud player data while the non-Steam build uses local data. The retained exact2.1.23 client attempts in [progress](progress.md) independently observe failed Steam initialization with Steam closed and one Cloud-backed identity with Steam available. Path isolation therefore does not establish two distinct client identities. Keep the strict multiplayer oracles and require a supported exact-engine route before another full attempt; headless results do not substitute for graphical clients.

## Contribution completion

Return exact changed files/responsibilities, real commands/results, active regressions covered, any measured seconds/uncertainty, unresolved gaps and next action. No generic 'all tests passed' when native tests were unavailable. Stop after the assigned batch; new work gets a new bounded assignment.

Release and branch/control permissions remain explicit. Documentation adoption is not permission to publish or change repository security controls.

## Bounded menu repeatability diagnostic

The [prepared command](../spec/evidence/f210-menu-repeatability-prepared-command-r01.json) investigates the retained failed A/A control. The native execution owner first supplies the original actor/log/resource bodies for independent review, freezes a quiet native window and verifies actual pinned inputs. No new run is needed to export existing records. This packet remains unexecuted; presence preflight is not native acceptance.

Use `tools/Invoke-MenuComparison.ps1 -RepeatabilityDiagnostic` for one published warmup and four published observations. It uses the same resource/direct-library/actor helpers and endpoint, validates the existing profile’s declared archives, and gives the result a distinct diagnostic kind. The ordinary8/64-block comparison remains the separate acceptance path; no diagnostic observation can substitute for its retained failed pilot. Replay and candidate parameters are unnecessary in diagnostic mode.

Linux execution takes `-LinuxObserverPath` and `-ExpectedLinuxObserverSha256`. Freeze the observer with the exact engine and graphics configuration for the whole comparison. The `MIRLinuxResponsiveMenuObserverV1` JSON contains the `engine_sha256`, tool pins under `tools` for `xtigervnc`, `xauth`, `probe_display`, `xwd`, `xwininfo` and `xprop`, three label `rectangles`, separate `main` and `settings` SHA-256 arrays, and the Settings `click` coordinate. Tool pins use `path`, `bytes` and `sha256`. Each rectangle contains left, top, right, bottom, luminance cutoff and whether the label is bright. The observer uses the [verified 1280×720 Linux interaction](progress.md#linux-responsive-main-menu-pilot) and a private display. Preserve the matching rendered references and adverse controls with the plan. The runner records the chosen observer independently of the unchanged comparison schedule.

When the Linux timing controller stages a candidate through `Start-MIRNativeArchiveLease -MoveStagedArchives`, keep the replay ZIP under the same owned input directory and call `Invoke-MenuComparison.ps1` from the same PowerShell process with `-LibraryLock $lease.library_lock`. The runner checks the replay location before launching any samples. The samples and replay swaps use that exclusive lock. The lease journals both archive identities before the exchange so recovery can return each ZIP to its original path after an interruption. The enclosing controller closes the lease after the comparison and retains the restoration receipt.

On Linux, `-LinuxStoragePlanPath` and `-LinuxStoragePlanSha256` select the same admitted control, data and library volumes as prototype capture. Pass the plan's control directory as `-OutputRoot` and its library directory as `-ArchiveLibrary`. The governor applies the plan's device, budget and reserve checks to the actual write paths. It also checks the workload's peak and the physical RAM reserve against available host and cgroup headroom.

The [six original pilot actor/log/resource bodies](../spec/evidence/f210-menu-aa-pilot-source-records-r01.json) have now been independently rehashed and reviewed; the [retained diagnosis](../spec/evidence/f210-menu-repeatability-diagnosis-r01.json) records same-clock phase arithmetic and its limits. Body delivery/review is complete. Owner scheduling, actual preflight and caller freeze remain pending; the original failed A/A verdict and full final-candidate performance requirement remain unchanged.

The plan-only command starts no Factorio process:

```powershell
.\tools\Invoke-MenuComparison.ps1 -PlanOnly -RepeatabilityDiagnostic `
  -AaAbsoluteToleranceSeconds 0.5 -AaRelativeTolerancePercent 5 `
  -ControlRegressionToleranceSeconds 0.5 -MinimumMirAddedTimeReductionPercent 50
```

On the native owner, read the prepared command’s `parameters` as the splatted argument table; first use `-Preflight`, then `-Execute` only after its body-review/quiet-window/input/custody conditions are satisfied. Preserve all five outcomes and any adverse/partial record. Compare adjacent observation pairs1/2 and3/4 without selection or extension. Retain full actor JSONs, per-sample engine logs, owned captures and governed ledgers. The actor records aggregate capture attempts and first-render/action/response, not a per-attempt timeline. Uncollected activity/thermal telemetry stays unobserved. A reviewed diagnostic precedes one complete final-candidate comparison; changing a demonstrably unsuitable method requires an explicit protocol correction with the original failure preserved.

## Source release versions and maturity

Use one source release `MAJOR.MINOR.PATCH`, tag `vMAJOR.MINOR.PATCH` and title `MIR MAJOR.MINOR.PATCH`. Package versions retain `MAJOR.MINOR.FFFPP`, with `100 * edition_code + source_patch` padded to five digits. For source5.0.2, F210 is5.0.21002 and F013 is5.0.01302. Keep the source patch in00–99; after99, start a new minor line. Internal commits, builds, merges and test batches do not consume official versions. Keep the current version for ordinary private builds and use isolated output directories.

Prepare a new source version only for a new public release: align the canonical F210 `source/info.json` distribution version, its `source/platform/target.lua` literal and the current master source-version changelog entry, then render `source/changelog.txt`. The offline release tool derives its source label, tag, title and all edition filenames from those committed inputs rather than a fixed5.0.0 constant. It does not choose maturity, create tags, publish or change versions automatically.

GitHub's `prerelease` flag is the maturity decision. Select and review it explicitly before publication; no beta counter, RC suffix or minimum prerelease sequence exists. Prereleases stay GitHub-only and disclose the actual acceptance scope and unresolved gates. Stable releases still need complete applicable stable acceptance. Stable Portal uploads use the identical tested GitHub ZIPs and checksums for the nine Portal editions, without metadata conversion or rebuild. The maintainer owns those uploads; F018 and early best-effort editions remain GitHub-only.

### Daily release cadence

At the daily 18:00 Australia/Sydney review, identify the next deciding check and any eligible maintenance release. An urgent qualified fix may ship earlier. Use the [5.1 development stages](roadmap.md#development-stages-and-publication) to decide when a GitHub prerelease is useful. The checkpoint does not require publication.

[5.0.64 is the stable baseline for 5.1](progress.md#published-5064-maintenance-release). Develop, review and test on [the temporary integration branch](roadmap.md#planning-and-handoff) `dev-5.1` until the maintainer decides on integration. For an urgent 5.0 defect, reproduce it on the affected published package and branch the repair from the applicable stable tag. Reconcile later stable fixes and intentional changes on `main` before promotion. Keep 5.1 changes out of the repair. Qualify and deliver the repair independently, then carry its regression and applicable correction into `dev-5.1`. Refresh the actual release origins and reassess affected evidence.

At freeze, classify the candidate by the [release-tier upgrade matrix](../spec/migrations.md#release-tier-upgrade-matrix). Before first stable, routine patches focus on recent MIR5 under Factorio 2.1 plus affected engine/history cases; after first stable, batch the most recent public stable MIR5 and every intervening public release to the candidate independently on Factorio 1.0, 1.1, 2.0 and 2.1. The first stable and first prerelease/first stable/designated final stable of each new minor have additional applicable historical-major and cross-engine modded-save coverage. Use exact latest/final stable game versions for each family, the actual published MIR artifacts and retained source saves; run the affected checks first on the governed headless Linux lane, preserve original inputs and two cold reloads, and avoid an exhaustive historical Cartesian product. Test cumulative first-stable→latest where inexpensive without turning optional coverage into a routine release hold. Known required failures and other acceptance gates remain decisive.

At the start of the batch, use [the worklist](todo.md) to name the coordinator, the candidate scope, the smallest decisive checks and their owners. Start the longest affected check early enough to leave time for review, publication and download verification. Prefer the governed Linux runner and batch headless Factorio checks for save and gameplay invariants wherever their required observations permit. Use an available governed alternative rather than wait for a named machine, and real graphical clients where the behavior requires them. Keep one active native job and at most one pending job, including across machines. Reuse exact archives and still-applicable evidence. Before submitting an adapted native case, verify the launcher's controller hashes, the staged archive names and hashes, and fixture dependencies against the selected package version. Check the command's output ceiling against the sum of the reviewed per-root peaks and preserve each volume's reserve. For a known regression, preserve the failure on the earlier published package and verify the expected behavior on the successor using separate copies of the same protected input.

When a check stalls, read the existing launch receipt, process and log first. Fix a launcher or host failure there, or move to an available governed Linux path that tests the same behavior. Reproduce Factorio data-stage, save-load and gameplay failures at the stage where they occur. Retry when the runner, inputs, instrumentation or implementation has changed in a way that can answer the recorded question. If a player save is unavailable, reproduce the failing mechanism from the report with controlled inputs and record the scope that still needs verification. If the old environment holds facts needed to preserve paid work, qualify a local preparation route and document any direct-upgrade limit explicitly.

As soon as an open gate puts a planned release at risk, record the exact failed or pending gate, the owner, the next decisive check and the next decision time in the worklist. Act as soon as the risk is known. Finish a progressing check, switch to an equivalent governed test, or qualify an independent candidate. At the checkpoint, record the release and public verification receipt, or the reason the slot was skipped. For any held candidate, record what changed since its last decision and what its owner will do by the next one. Keep a held change on its review branch where possible, or preserve its commits and evidence through a checked removal from the candidate. Compare any narrower candidate with the current public tag and verify that it carries forward all previously shipped fixes and passes its applicable upgrade and publication gates. Leave the held work assigned and reuse the evidence that still applies.

The 5.0.33 and 5.0.34 recoveries used protected reproductions, native comparisons and verified delivery. Their remaining player-specific and stable scope is recorded with the evidence. [5.0.33 upgrade](progress.md#5033-hold-on-unprepared-space-exploration-recipe-history) · [5.0.33 delivery](progress.md#published-5033-beta) · [5.0.34 delivery](progress.md#published-5034-beta)

Freeze the checked source and build the candidate once. Use the [publication procedure](#github-publication-after-a-reviewed-verdict) to read back the draft, publish, verify anonymous downloads and install matching bytes and notes in the synchronized primary checkout. Close the batch by [reclaiming verified staging duplicates](#start-with-a-bounded-task) while keeping original saves, adverse evidence and the delivered packages in custody.

### Superseding a held candidate

Before a newer patch supersedes a held candidate, stop its pending publisher and identify where its undelivered changes reach players. Preserve the exact hold, source tag, draft ID and asset hashes. Retire the matching draft by exact release ID when authorized, verify its absence on GitHub, and keep the original version reserved as history.

Never replace a published version's ZIPs with different contents or move its tag. A corrected public package set needs a new source release. GitHub releases remain mutable for administration, while package bytes, original records and hashes are preserved. Numeric tags do not encode prerelease maturity: consumers must check GitHub release metadata. Historical MIR4 versions and prior inventories keep their exact original refs and mappings.

## Offline player asset freeze

Build and qualify the existing edition ZIPs once. For stable Portal delivery, hand the identical selected files and their checksum records to the maintainer. The former compact Portal converter is retired; no channel-specific package or conversion test remains in the active workflow.

The [release adapter](../tools/release.py) builds ten target packages from one committed player tree and its tracked edition record: nine stable editions plus the GitHub-only experimental F018 package. For release delivery, explicitly include the buildable best-effort early cohort from that same commit. Select a full commit and a new output directory outside the checkout:

```powershell
python3 tools/release.py --source source --revision <full-commit> --output ../mir5-freeze/<new-directory> --early-target-record targets/early-editions.json
python3 tools/release.py --source source --output ../mir5-freeze/<new-directory> --verify
```

The output contains the nine stable ZIPs and the GitHub-only experimental F018 ZIP in `SHA256SUMS.txt`, plus seven best-effort F006–F012 ZIPs and `SHA256SUMS-early.txt`, all bound by `MIR5ReleaseAssetInventoryV1.json`. The F018 asset explicitly records `support: experimental-best-effort-github-only`; verification rejects a missing or altered disposition. This classifies its metadata/package and native load/crash-smoke scope without asserting a native pass or expanding the stable matrix. The optional `early_cohort` explicitly records missing native qualification, delivery mode and its exact target-record blob; it does not expand or qualify the retained native matrix. F006–F008 require extraction before use. Omitting the early selector retains the ten-target freeze format for source reconstruction; it is not the complete intended release inventory when the early cohort is buildable.

Use the canonical inventory verifier for the freeze. An independent checksum reader must interpret the GNU `*` binary marker following the hash as a marker, not part of the ZIP filename. On member readback, ZIP root and `info.json` identify the distribution edition/version; the rendered changelog retains the authored source release version. The [independent 5.0.58 rehearsal](progress.md#independent-5058-maintainer-rehearsal) distinguishes these identities and byte-identical assets from inventory source-revision metadata.

The inventory binds the source commit/trees, edition records, complete package members, archive bytes and frozen controller identity: both Python tools, Python/zlib versions and compression policy. Verification rebuilds the recorded packages in temporary custody and compares exact bytes; an independent verifier's local controller provenance must be recorded separately. Existing freeze destinations and changed, absent, extra, cross-record or misidentified assets are refused. The early closure is checked before creating an output directory. Preserve failed output for inspection.

This command performs no signing, tagging or publication and grants no native-test acceptance. A stable release still needs every applicable verdict in [verification](../spec/verification.md), administration and separate release-immutability checks, exact main/tag reconciliation and public download readback. For a GitHub prerelease, follow the [publication procedure](#github-publication-after-a-reviewed-verdict) for the verdict, outstanding checks and safeguards applicable to that candidate. Agent-managed publication is GitHub-only for all releases; the maintainer handles Mod Portal publication, credentials and readback. The maintainer separately authorizes unsigned MIR5 publication when the enrolled signing key is unavailable; retain accurate checksums and do not describe them as signatures. Accepted packages must also reach the primary checkout's `dist` with verified hashes. The inventory is developer custody; public assets remain individual player ZIPs and useful integrity files.

## GitHub publication after a reviewed verdict

This MIR5 procedure uses the maintainer's explicit publication authorization. It requires a reviewed verdict for the declared maturity. Keep the enrolled signing observation as history. An unsigned MIR5 release contains checksums without a claimed signature. The coordinator designates one active publisher on any available authorized maintainer machine with verified `Julesc013` credentials; use `gh auth status --hostname github.com` and `gh api --hostname github.com user --jq .login` in that session. If authentication or machine availability prevents publication, move the existing exact freeze and its release custody to another verified maintainer session, reconciling the remote tag, draft ID and staged assets before continuing. Do not create a second publisher or draft, rebuild qualified bytes, or waive any release gate. Linux/headless is the preferred qualification route, not a prerequisite for publishing or reading back already-qualified assets; the applicable required CI and native evidence gates still apply. On Black Glass, the machine's Windows identity policy applies to any use of its credentials.

1. Select the source release and intended GitHub maturity, and record a fresh independent verdict for that exact candidate. Stable publication requires every applicable verdict in [verification](../spec/verification.md), including retained scope, current positive fixtures, native/save/client results, performance, layout and all nine supported edition identities. For a GitHub prerelease record completed, failed and unverified scopes, any applicable authorized deferral and its update-specific release note. The first 5.0 beta's Library and performance deferrals are historical. Select current gates from the changed behavior and current tier, including package integrity, exact source/package/controller provenance, upgrade safety and normal publication checks. Complete README, documentation and changelog without inventing observations.
2. Freeze one committed candidate with the offline adapter above. Retain its inventory and acceptance evidence in developer custody. Keep every selected ZIP and checksum file unchanged through publication. The nine supported editions carry the actual qualification stated for this release; stable publication requires full applicable acceptance. F018 and optional historical artifacts retain their explicit best-effort limits. Run development health before output batches. Re-run the existing `tools/commands/release/Test-MIRGitHubAdministration.ps1` and the separate read-only release-immutability probe immediately before publication; both must pass. Never enable immutable releases or change repository controls to make publication succeed.
3. Finish required PR/check/promotion work and read back `origin/main`. When `main` and `dev` have diverged, use one promotion commit on the current published `main` with the exact reviewed tree. Keep issue-closing directives in their original development PRs. The main pull request's branch-policy check reads the candidate commit and checks that its release notes and upload text match the source version and each other. Require its entire tree to equal the reviewed release tree, or review and qualify any differences before continuing. If the promotion produces another commit with the identical tree, record both full commits and that equality; this does not rename an earlier native execution. Verify the frozen inventory and exact accepted package hashes again. Do not rebuild or replace accepted public assets during publication.
4. Read `release.tag` and `release.title` from the frozen inventory rather than hardcoding5.0.0 in the publication command. Reconcile that remote tag and existing releases before creating anything. An existing tag must resolve to the reviewed main commit, and an existing release must match the tag and intended state. Preserve unexpected objects rather than deleting or force-updating them. After the declared verdict, create and push the canonical tag against the read-back main commit. An unsigned annotated tag is authorized when the enrolled key is unavailable.
5. Prepare concise UTF-8 notes: a summary, player-visible changes and a support-guide link. Include edition requirements or limitations only when new, changed or necessary for this update. Finalize the [notes draft](release-notes.md) against the reviewed verdict; remove its source front matter from the uploaded body. The [upload text](upload-text.txt) records its channel and fields. Use the inventory title without repeating it as a body heading. Create or reuse one draft and retain its numeric release ID. Set `draft=true` and explicitly select `prerelease=true` for a prerelease or `prerelease=false` for stable; maturity is separate from package content. Use structured API fields or `gh release create ... --notes-file <file>`, without interpolating multiline prose into shell commands. Reconcile a lost response by reading existing objects/release ID before retrying creation.
6. Derive the complete public set from `assets` plus any `early_cohort.assets` and their checksum files; stage exactly those individual ZIPs and sums in the draft. Keep canonical filenames and use each inventory asset's `label`: `MIR MAJOR.MINOR.PATCH for Factorio x.y.z (zip)`, with the source release version and exact package minimum, without `+`. Link release notes to the [support guide](support.md) for standing edition limits and installation instructions; repeat only new, changed or update-specific limitations. Label `SHA256SUMS.txt` as `SHA256 checksums` and `SHA256SUMS-early.txt` as `SHA256 checksums (early editions)`. For older frozen inventories without `label`, derive it from their unchanged `release.source_version` and asset `minimum_base`; do not rewrite the inventory or packages. Keep the developer inventory, bundles, upload instructions and receipts out of public assets. Reconcile existing asset IDs/names before a retry; do not overwrite a mismatched asset automatically. Download every staged asset and compare lengths and SHA256 hashes with the frozen inventory and sums.
7. Verify tag/main identity, title/body, complete inventory-derived names/labels, the explicit prerelease flag and mutable-release probes, then publish that same release ID. A prerelease uses `make_latest="false"`; only an appropriate stable release may be selected as latest. These GitHub metadata fields do not modify ZIPs. Read the release ID after a lost response rather than creating another release, and record its URL, maturity and publication state. See [GitHub's release fields](https://docs.github.com/en/rest/releases/releases#create-a-release).
8. Download every inventory-selected public asset anonymously with no authorization header and verify exact bytes/hashes. Copy the identical ZIPs, sums, matching release notes and upload text into primary `dist`, with hash verification. Retain developer inventory and publication/download receipts separately. Synchronize the primary branch with its remote and dispose only of completed clean disposable work after readback. Verified GitHub delivery completes that release's distribution; a prerelease does not complete stable qualification. The maintainer uploads the same ZIPs to Portal only for stable releases.

For a reviewed correction to an already-published GitHub description, keep the tag, frozen assets, original tagged notes and earlier receipts. Commit the corrected matching notes and upload text, then use a fresh public readback with `--public-notes-revision <full-reviewed-commit>`. The commit must be in the clean, synchronized primary checkout history. Readback compares the public body against that revision before and after asset downloads, binds the revision to any resume checkpoint and records its digest separately. The installed delivery retains the original tagged notes. Draft and promotion checks continue to use the tagged notes.

Before creating the tag, run `python3 -B tools/verify_public_release.py --promotion-only --tag-commit <commit>` from the canonical checkout. This checks the current remote main commit and its latest required GitHub Actions results.

After the complete GitHub draft is staged, run the release readback command with `--draft` and a fresh receipt directory. It checks the GitHub account, repeats the promotion check and records the successful check IDs. The same reviewed inventory, tag commit, release ID and maturity bind the tagged notes, authenticated draft metadata and all freshly downloaded assets. The receipt holds the checked copies for publication.

Run the [anonymous readback command](../tools/verify_public_release.py) from the primary checkout after publication. Supply the earlier reviewed inventory hash, checked tag commit, release ID and chosen maturity. The command reads the release notes from that commit, verifies the anonymous assets, and keeps mismatched existing delivery files and verified staging available for reconciliation.

```powershell
python3 -B tools/verify_public_release.py --frozen <freeze-directory> --inventory-sha256 <sha256> --tag-commit <commit> --release-id <id> --maturity prerelease --receipt build/qualification/<new-readback-directory>
```

Use `--maturity stable` for a qualified stable release.

If delivery stops after the anonymous assets are verified, keep the receipt directory and staged files. Rerun the same command with `--resume` and the same `--receipt` after restoring a clean, synchronized primary checkout. It rechecks the public identity and the retained hashes before installation.

## Determinism and visual context

Read [the architecture explainer](architecture.md) once, then only the relevant spec/diagram. For ordering, runtime, migration or package work, include [determinism](../spec/determinism.md) in the task packet. Do not supply all diagrams or old transcripts to every task.

The imported pack's original case catalogue remains a set of requirement examples rather than an execution receipt. Current host controls exercise implemented player behavior and tooling; exact native results live in the linked evidence chains and [progress](progress.md). Do not infer product acceptance from the old case statuses, rename an earlier execution, or copy a candidate's unexpected output into its oracle.

The `source_selection.path`/SHA256 objects in the Bob/Angel and Bob Core profiles describe historical derivation inputs in published commit `bd9774f323b6eb1561c1d9ff0c91ecc3f7acd1d1`; they are not current runner paths. Both complete source-selection documents and BobTech's three qualification inputs match that Git object byte-for-byte. Current `mods`, archive hashes and engine/settings fields remain the execution inputs. Removing the historical MIR4 runner or observer files from the active tree never changes these captured source identities.

K2SO's `source_profile` in the comparison inventory and the MIR4 fixture-contract paths in the runtime-continuity inventory likewise refer to that published Git commit. The K2 profile's original SHA256 `DC6EE665BDE9D734CF325F1C91902914CE6D6EB79038C1F6A4D7A52425E2F788` matches the published blob exactly. These historical records do not reactivate the old runner, current `.mir` authority or compiled MIR4 observer.
