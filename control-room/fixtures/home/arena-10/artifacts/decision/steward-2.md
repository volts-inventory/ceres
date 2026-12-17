---
kind: decision
id: steward-2
role: steward
session: steward-2
refers_to: arena build-1/main e810ce9e6470a9fd5868d7a2fb471631911998f4; build-2 (running, continue_from build-1); triage-1; fix-round-2; handoff lead-3; steward-1
---
# Steward check 2 — decision: CONTINUE AS PLANNED (with three tightening instructions)

## Is the run stalled? No.
113 min elapsed, $18.97 spent, $123.0 left in team `run` (status/teams.json); plan windows 25% (5h) / 1% (7d), no
pause risk (status/plan.json). Main has not moved, but org-1 only merges after a full verdict + review on one sha,
and the first candidate has only now finished its gates. Evidence of durable progress since steward-1:
- **suite-fast-1** (job, e810ce9): 47/47 PASS, incl. F6 8 players ≥30 fps and B10 SIGSTOP — two of steward-1's three
  open gaps now have a passing measurement from QA's suite, not the builder's word.
- **offline-a1-1**: A1_OK, READY in ~0.5 s, client/editor 200.
- **suite-slow-1**: 24 PASS / 5 FAIL. triage-1 classified 4 as test faults (C2 map violated G3; E1/E2 item-coordinate
  unit left open by contract-1) — fixed by qa-2 for $0.25 (tests v2), not yet run on product. 1 product fault: H6
  standing-target ack stall, reproduced twice (suite-slow-1, lag-alone-1), while H1–H5 and H6-moving pass — so H3
  (60 s at L) is now measured passing too.
- review-1: 3 blocking (R1 `/static/__proto__` hang/lockout, R2 wsCount leak, R3 I14 loopback 10 vs 5) — concrete,
  reproduced, small. eval-brief-1: game works end to end; 4 ledger-covered issues.
- build-2 started ~11 min ago as the single combined fix round (fix-round-2), continue_from build-1, $8.
So the failing set is small, well localised (one netcode row, three server-hardening items, four UI/fairness items),
and no fix has yet caused a new finding. Spend on product so far ≈ $5.3, far under org-1's ~$60 re-plan line.

## Risks
1. **H6-standing ping-pong.** triage-1 says product fault; review-1 could not reproduce it and suspects the bot's socket
   under load. If build-2 and QA disagree, it can eat rounds. It is the one row that has failed twice.
2. **Test v2 has never run against the product.** The 4 "test faults" are only presumed fixed; E2 Shield may still be
   a product issue (triage-1 item 2 says so explicitly).
3. **No full-ledger verdict yet** (eval-1 is not started); merge cannot happen before it. That is the critical path.
4. lead-4 queueing is asserted by lead-3's final, not visible to me; if build-2 ends and no lead-4 status appears,
   nothing continues.

## What the lead (lead-4) must do next
1. Proceed exactly as handoff lead-3 steps 1–4: suite-fast-2, suite-slow-2, offline-a1-2 on build-2's sha; eval-1 and
   review-2 on the same sha, started together with the job results.
2. **H6-standing bound:** if it still fails on build-2, do not start build-3 for it alone. First require evidence
   which side drops the seq (server log of received input seqs vs bot send log — one job, $0, or qa-3 sonnet ≤$2 adding
   that logging to the test). Decide test vs product from that evidence, and write it down before any round 3.
3. **Merge as soon as one sha has a full passing verdict and no blocking review**; non-ledger items from fix-round-2 §5
   and review R4–R7 stay tickets and must not delay merge-1. If after build-2 only non-blocking or advisory findings
   remain, merge that sha rather than polishing.
4. If eval-1/review-2 produce new blocking findings in areas build-2 touched (regressions from fixes), list them as such
   in the triage; two consecutive rounds of fix-induced findings is a redesign signal I will act on.

## When to look again
After 50 minutes or 2 more finished builds, whichever first (steward-next.yaml): by then build-2's gates (suites,
eval-1, review-2) should be done and main should either have moved or have one clearly named blocker.
