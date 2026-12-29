---
title: "F210 Bob and Angel native material availability"
status: prepared
applies_to: "Private MIR 5.0.66 availability review"
audience: developer
doc_type: test-fixture
owner: mir-maintainers
---

# F210 Bob and Angel native material availability

Run four fresh, one-process headless arms on the exact Windows Factorio 2.1.23 standalone distribution. Within each profile, the published F210 5.0.21065 and reviewed draft F210 5.0.21066 share the same built-in modules, direct dependency archives, Defaults selection, and fixture. The Base and Space Age closures come from the retained full profiles. The original Base capture used another exact 2.1.23 executable. Both new comparisons use the pinned standalone executable. The thirty-two unique direct-library archive hashes are checked during preparation.

The fixture enables the twenty material startup defaults in its own settings stage and independently checks the native and resolved values. It observes the corresponding 140 startup settings for presence and visibility. After the selected mod initializers, it reads the forty named early and continuation identities from `game.forces.player.technologies`. It calls the installed MIR archive's actual `presentation.availability.rows` with the same target, native force and resolved startup streams used by the Research Library. It does not alter the technologies, grant research, or launch a graphical client.

| Profile | Published 5.0.65 expectation | Draft 5.0.66 expectation | Native production rows |
| --- | --- | --- | --- |
| Full Base | No material explanation from the prior profile branches | Nineteen combined Bob and Angel explanations | Both copper-tungsten stages exist, are public and enabled, and apply productivity to the Bob copper-tungsten alloy recipe |
| Full Space Age | Eleven narrower BobTech and Angel explanations | Twenty combined Bob and Angel explanations | All forty named material stages are absent |

Fresh captured omissions expect `not-added`. A genuinely existing hidden stage would require separate observed `withheld` evidence. No such stage is synthesized. The independent scorer compares the two packages' entire observed material/settings frame, checks the ordered explanations, and retains the original public results under their own identities.

```powershell
python -B ./tests/fixtures/bob-angel-f210-availability-native/prepare.py prepare `
  --engine $factorio2123 --library $direct21 --published $stableF210 --output build/tmp/availability-plan
```

Use the exact packet digest and each named `runner_arguments` set with the existing `Invoke-NativeFixture.ps1`. The coordinator supplies `ArchiveLibrary`, a borrowed exclusive `LibraryLock` and a fresh `OutputRoot` named for that arm under the batch root. Use the existing approved Windows staging procedure for absent copies of the exact MIR and synthetic fixture ZIPs. Check existing identical files in place and retain the original controls/restoration receipt. All Bob and Angel archives and the existing passive observer stay in the original direct library.

```powershell
python -B ./tests/fixtures/bob-angel-f210-availability-native/prepare.py verify `
  --packet $packet --packet-sha256 $packetHash --run-root $nativeBatchRoot
```

Retain each exact engine log, native result, seed hash and original custody record. If native package/module import or prototype admission refuses, retain that stage as evidence and inspect it before resubmission. This packet observes presentation data in a real engine. It cannot establish GUI rendering, reporter reproduction, material restoration, a later engine, an upgrade, or stable release qualification.
