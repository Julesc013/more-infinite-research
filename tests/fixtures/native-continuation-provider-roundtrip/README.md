---
title: Native continuation provider roundtrip fixture
---

This private F210 actor begins with Base 2.1.25 and MIR 5.0.21060, then uses the same fixture archive and unchanged MIR archive for Factorio+ 2.12.6 addition, removal, and return. Every materialized profile includes the exact active-mods observer 0.1.0 as a second fixture source. The profile declares one of `source`, `added`, `removed`, or `return`; only the latter three take the immediately preceding completed save as their hash-pinned input.

The source actor earns one ordinary, unrelated MIR mining level, retains partial work and a queue on the next level, and parks a disabled foreign-force row. The affected weapon continuation is never researched. Every stage asserts the canonical no-provider `weapon-shooting-speed-7` route or the Factorio+ finite level 7 plus MIR level 8 route, then the generic runner saves and performs two cold reads.

Pass `-NativeContinuationRecoveryPrepare` only after a normal actor run. The existing runner then reloads that completed save over loopback RCON, authenticates `/mir-native-continuation-recovery prepare`, requires the pause acknowledgement, and saves `mir5-native-continuation-prepared.zip` without modifying the completed input.
