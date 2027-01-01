---
title: "Physical Research Library selection after a native queue change"
status: prepared
applies_to: "MIR 5.0.67 Library selection verification"
audience: developer
doc_type: test-fixture
owner: mir-maintainers
---

# Physical Research Library selection after a native queue change

This starts with the Queue and Research click witnesses from [draft #3333](https://github.com/Julesc013/more-infinite-research/pull/3333) and the [two focused host controls](../../test_library.py). It uses three short external technology names in a fresh Factorio 2.0.77 Base world. The narrow source repair is [543f6b3e1](https://github.com/Julesc013/more-infinite-research/commit/543f6b3e1). The observer reads displayed GUI items and the native detail icon through public Factorio objects. It opens the Library through the shipped Browser interface. It raises no GUI event and reads no MIR storage.

## Pin and prepare each arm

Start with the exact affected package from [verified 5.0.66 delivery](../../../docs/progress.md#published-5066-maintenance-release) or the exact pre-repair 5.0.67 package if retained. Repeat with the corrected 5.0.67 package. Both arms use the same engine and game data, fixture members, default settings and ordinary player input. Use a new protected seed for each selected archive. A same-version test build still needs its own hash and exclusive direct library selection. The observer accepts only the exact version labels it is written for. The reviewed packet must separately pin the actual bytes.

Use [output admission and machine ownership](../../../docs/development.md#start-with-a-bounded-task). Bind full source commit and tree, engine and data digests, archive inventory and fixture hashes, launcher and observer identities, declared selection and startup settings. The profile contains Base 2.0.77, the selected F200 MIR archive and <code>a-mir-fixture-library-row-selection_0.1.0.zip</code>. Maintain the same engine patch and fixture payload in both arms. Preserve old #3333 profiles, exact seeds and preparation receipts under their own identities.

Stage the fixture through the existing [native seed runner](../../../tools/Invoke-NativeFixture.ps1) using a profile with the actual archive hashes. The seed arguments include <code>-FixtureSources</code> for this directory, <code>-ActiveModsObserver a-mir-fixture-library-row-selection</code>, <code>-ConsumerMarkers MIR5_LIBRARY_SELECTION_SEED</code>, <code>-ExpectedMIRArchiveSha256</code> and <code>-CreateOnly</code>. Use <code>-Headless</code> for a headless engine and the existing Linux write plan where applicable. Verify the emitted three identities, actual selection, engine, seed digest and library custody. A seed establishes data load only.

## One English client for the decisive clicks

Use an owned graphical session and the [Windows physical-input tool](../../../tools/Invoke-LibraryNativeInput.ps1) or the [governed Linux actor](../../../tools/Invoke-LibraryNativeInputLinux.py). Use an actual English client named <code>MIR5English</code> on the isolated fixture server, and its private loopback console for the commands below. The native adapter in #3333 is pinned to its original Windows seed and private 5.0.66 package. A controller adopting this scenario must bind this actor, current packet and fresh seed explicitly. There is no <code>Invoke-MultiplayerFixture.ps1 -FixtureCase library-row-selection-native</code> registration in this change.

| Step | Input and retained observation |
| --- | --- |
| Queue | Issue <code>/mir-library-selection-test queue</code> on the fixture server console. The <code>ready</code> marker and capture must show A/B and identify B at row two. Physically click B once. The pre-MIR observer records that actual event, checks B is still displayed and changes the native queue to B/A. The repaired arm enters Research displaying B and retains B/A. The previous handler predicts A under this ordering. |
| Research | After the repaired Queue observation, issue <code>/mir-library-selection-test research</code>. The queued filter shows A/B/C with A selected. Physically click B at row two. The pre-MIR observer removes A from the native queue, confirms B is still displayed at the clicked position and records the new B/C order. The repaired arm shows B at its new list position. The previous handler predicts C. To reproduce the Research failure independently on the prior arm, issue <code>/mir-library-selection-test research-first</code> on a separate copy of the same protected seed, since the normal two-click sequence stops at the Queue assertion. |
| Saved view | Issue <code>/mir-library-selection-test save</code>. The actual selected item and detail must both name B. Keep the generated <code>mir-library-selection-cold.zip</code> and its hash. Stop the original process. |
| Cold rejoin | Start a new server and client process using the exact saved ZIP as input and identical selected packages. Reconnect the same English player. Issue <code>/mir-library-selection-test reload</code>. Reopening the retained view with empty options must select B and show native queue B/C. Rehash the original saved ZIP. |

For each click use a current image from the reviewed owned window. Bind its coordinates to the actual capture hash, process identity, foreground client, size, locale and physical-input receipt. Join the <code>ready</code>, <code>input-before-mir</code> and <code>selection</code> markers by phase, player and native input tick. The observer changes the queue while the actual selection event is pending, with the earlier displayed item still present. Directly raised selection callbacks and scripted selection changes can exercise different timing.

If the observer runs after MIR, the displayed row has already updated, an expected event is missing, or the seed or capture is mismatched, preserve the failure and classify it as an instrumentation refusal. It supplies neither a stale-selection pass nor a demonstrated wrong navigation. The observer records the different selected ID before failing a genuine wrong-target case. In both valid click tests the queue after the observer's deliberate change, the queued levels, completion flags and zero paid work must remain stable. Never use this observer on a real invested save.

The retained receipt needs the actual hashes and process identities, admissions, rendered captures and physical-input receipts, raw phase logs, independent comparison, protected seed and cold output, and verified library/control restoration. This fixture covers the two selection handlers on its tested F200 closure. Continue to use the existing exact paid, board and metal, graphical multiplayer, edition and matched performance evidence for the integrated release. This plan was prepared without a native or graphical run.
