---
title: "Physical Research Library selection and cold readback"
status: prepared
applies_to: "Private MIR 5.0.66 F200 Library review"
audience: developer
doc_type: test-fixture
owner: mir-maintainers
---

# Physical Research Library selection and cold readback

The case uses the exact Library fix head `d0fc76e8b5b0e5e9dae037254ce18c0b43756f75`, the Windows Factorio 2.0.77 binary and one fresh disposable Base world. A single observer declares two short technologies and two legal name-boundary witnesses, 161 and 200 ASCII bytes. The packet's independent expectation identifies each by its full name. The observer compares actual list items and the detail's native technology sprite. The test uses no private MIR state, player-source edits or raised GUI events.

```powershell
python -B ./tests/fixtures/library-row-identity-native/prepare.py --engine $factorio2077 `
  --output build/tmp/library-row-identity-plan
```

Use the exact seed argument set in the hash-reviewed packet with the existing governed `Invoke-NativeFixture.ps1`. Adopt its fresh `CreateOnly` result and byte-identical native save. The smallest headless check is the seed marker with both long names and actual Base, MIR and observer selection. It establishes prototype admission only.

## Graphical owner procedure

The `library-row-identity-native` multiplayer case consumes the retained r04 preparation receipt and seed. The seed SHA-256 is `E8FFAF9E86385555D718D86563F7292BA946F69F9B4A3137FA5745795AF71103`. The receipt SHA-256 is `FCD998E2FA1336ECFBAD0D887E3E29C95E7BF0A29E736574CC5CBE28E35C8159`. Use the r04 packet's exact raw fixture-source projection. The driver verifies the selected archive bodies and copies the retained seed into the new owned output tree.

```powershell
$case = @{
    FixtureCase = 'library-row-identity-native'
    FactorioBin = $factorio2077
    ProfilePath = Join-Path $PWD 'tests/profiles/library-row-identity-native-f200-2077.json'
    ExpectedMIRArchiveSha256 = '97BFBEC3E45225C77AB46CD3D130DB77BE3BF4A64E574AF0BFDFFFD2AA0FB2D4'
    RetainedRowIdentitySeed = $r04Seed
    RetainedRowIdentityReceipt = $r04Receipt
}
./tools/Invoke-MultiplayerFixture.ps1 @case -ValidateSelectionOnly

$run = @{
    ArchiveLibrary = $library
    LibraryLock = $ownedLock
    FixtureSources = $r04FixtureProjection
    OutputRoot = Join-Path $PWD 'build/tmp/library-row-identity-graphical'
    RowIdentityInteractiveSessionId = $isolatedWindowsSessionId
}
./tools/Invoke-MultiplayerFixture.ps1 @case @run
```

The graphical command requires an independently admitted Windows interactive session distinct from the active physical console, a foreground-capable desktop and an actual owned English client rendered at 1280 by 720. Run the graphical command from that session. A guest that reports its own session as the active console fails the desktop guard. Keep the direct library exclusively locked, stage only the exact two owned disposable packages if needed and restore library controls and staging custody before releasing the lock. The driver retains the original seed and receipt. The selection-only command verifies the four input pins without opening the library or starting native processes.

The session issues one `request.json` for each click under `session/row-identity-<phase>/`. Review its bound `capture.png` from a separate desktop to keep the Factorio window foreground and unobscured, then identify the target from the actual rendered rows. Publish UTF-8 `review.json` atomically from a new temporary file beside it. Use exactly the five fields `schema` (1), `phase`, `capture_sha256`, and integer client-relative pixels `x` and `y`. A review file only supplies coordinates. The existing native actor verifies foreground window ownership and emits the physical input, and the independent in-game observer checks its result.

| Step | Action in the owned session | Required native observation |
| --- | --- | --- |
| Research | Bring up the authored isolated server and connect only the real English player `MIR5English`. Send `/mir-library-identity-test research` through the existing loopback console, then physically click short B, the 161-byte row and the 200-byte row in order. | Each actual input receipt is paired with one `input-before-mir` log and the same event tick in a `selection` log. The exact technology sprite identifies the selected row and detail. The native queue stays empty. |
| Stale queue click | Send `/mir-library-identity-test queue`. Review the real capture showing A at row one and B at row two. Physically click B at row two once. | The fixture sees the real GUI-selection event with Queue still selected, records the displayed B and exact native A/B order, then changes the native order to B/A before MIR handles that same event. It requires B to remain visibly in the clicked position during the callback. The next native observation must select B in Research while the native queue remains B/A and unpaid. |
| Save | Physically select the 200-byte Research row again. Send `/mir-library-identity-test save`. | The final selection and `saved` witness contain the full ID and the B/A queue. Retain the generated ZIP digest and the actual initial process/client identities. |
| Cold read | Close the owned host and client, start a fresh host process from that exact ZIP, and reconnect the same actual English player. Send `/mir-library-identity-test reload` once. | The same player index, full 200-byte detail and native B/A queue survive. The original ZIP rehashes byte-identical. Preserve fresh process identities and controls restoration. |

The finite observer depends only on Base. Its mod name sorts before MIR in the exact selected closure. The bundled Factorio 2.0.77 data-lifecycle documentation says dependencies and then internal names determine runtime event order. The race checks that order operationally by requiring the pre-MIR Queue state, exact pair and unchanged displayed item in the real callback. If the event reaches the observer too late or if Factorio refreshes the list inside the callback, preserve the result as an instrumentation refusal. The next decisive native check is the actual displayed item and queue at that callback, with no script-raised selection substituted.

For every physical click, use an actual capture from the owned window. Bind the captured coordinates to the real process ID, UTC start time, executable hash and validated client dimensions through `Invoke-LibraryNativeInput.ps1`. The complete terminal evidence consists of the hashes of the packet, archives, seed and cold ZIP, captures, input receipts, native observer logs and the existing library-restoration receipt. An isolated input process and literal observed bounds remain required before graphical execution. Native clicks, exact native event ordering and cold persistence remain pending after offline preparation.
