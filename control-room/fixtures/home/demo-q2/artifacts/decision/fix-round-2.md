---
kind: decision
id: fix-round-2
role: lead
session: lead-3
refers_to: arena build-1/main e810ce9e6470a9fd5868d7a2fb471631911998f4; review-1; eval-brief-1; triage-1; ledger-final
---
# Scope of build-2 (one combined fix round, org-1 step 4)

1. **H6 standing ack stall** - product fault per triage-1 (lead's contract reading: every received, non-I5-dropped
   input advances `ack`, also while gone/frozen/protected/countdown). review-1 could not reproduce it in isolation and
   suspects the bot's socket closing under load; the builder must find the cause with evidence. If the cause is the
   test (server never received the seq, or socket closed by the test side), the builder reports it and QA fixes it.
2. **review-1 R1, R2** (blocking) - fix as the reviewer directs.
3. **review-1 R3 (I14 loopback 10 joins/10 s)** - options: (a) record a loopback exception, (b) 5 per 10 s for every
   address. **Decision: (b).** The frozen ledger's I14 has no exception (I1 has one for *connections*, I14 does not),
   and I1's "8 tabs on localhost all join" has no time bound, so tabs 6-8 joining after the 10 s window still meets
   I1. The client must show "Too many joins, wait" readably so the 6th tab's user can retry.
4. **eval-brief-1 problems a ledger row covers** (included): #1 two players on the same spawn tile while free spawns
   exist (G7 allows sharing only when players outnumber spawns; D2/B6 fairness); #2 editor fast drag leaves gaps (G1
   "drag across 5 tiles -> those 5 become walls"); #3 64x64 map off-screen and scoreboard below the fold (G2 allows
   64x64; F2/F3 need the scoreboard seen) - scale the view to fit the window. #7 unnamed skip (I9 "skipped with a
   message naming it") - log it.
5. **Not included** (no ledger row or minor, recorded so it is not lost): brief #4 edge tiles, #5 glyph fonts (may
   switch to shapes if trivial), #6 auto-reconnect, #8 unsaved-edit warning, #9 top-3 tie ranks; review R5-R7.
   R4 (map spam) is cheap: included as "ignore same-name map, rate-limit map messages" if it costs little.
