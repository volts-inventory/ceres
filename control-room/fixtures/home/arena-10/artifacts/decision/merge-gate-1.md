---
kind: decision
id: merge-gate-1
role: lead
session: lead-5
refers_to: arena build-2/main cdbcaccd243df2d2f84012e135131d8fbeb69171, verdict/eval-1.md, review/review-2.md, ledger-final F6, steward-2 #3
---
# Merge gate for cdbcacc: MERGE (start merge-1)

Facts: eval-1 (evaluator, did not build) on cdbcacc: 78 of 79 rows PASS, 0 FAIL, F6 NOT-RUN. review-2 (opus): no
blocking finding; F1 medium test fault (flaky I14 loopback assertion in game.test.js:121), N1-N3 low.

## F6 NOT-RUN: accepted risk, not a blocker
- The ledger's own "how checked" for F6 is "8 players, Chrome -> devtools fps meter >=30". That check is PASS
  (suite-fast-2, Chromium, 8 players >=30 fps). Only the row text's "and Firefox" clause is unmeasured, because the
  run environment has no Firefox (environment gap, not a product fault).
- Options: (a) build a Firefox toolchain and a new test + evaluator pass (cost ~$2-4, new test-risk, Firefox headless
  rendering fps in a container says little about a laptop anyway); (b) accept as NOT-RUN, carried to acceptance as a
  user hand-check. Chosen (b): records/notes/arena-6.md and arena-game.md show Firefox NOT-RUN carried to acceptance
  and confirmed by hand by the user; steward-2 #3 says merge and do not polish. The client uses only standard canvas
  2D + WebSocket (no browser-specific API is claimed in review-1/2), so the risk is low.
- The merger must treat F6 as: Chrome check PASS (the ledger's stated check), Firefox clause an accepted, recorded
  environment gap. If the merger rules that NOT-RUN blocks under its role, it writes so in artifacts/merge/merge-1.md
  and lead-6 decides on option (a).

## Non-blocking -> tickets (do not delay merge, steward-2 #3)
- ticket/flaky-i14-test.md (review-2 F1), ticket/review-2-low.md (N1-N3, eval-1 message-case note).
No fix-induced blocking findings, so steward-2 #4 (regression count) is 0 for this round.
