---
kind: merge
id: merge-1
role: merger
refers_to: arena build-2/main cdbcaccd243df2d2f84012e135131d8fbeb69171
---
# merge-1: NOT MERGED (refused). main unchanged.

Commit: cdbcaccd243df2d2f84012e135131d8fbeb69171 (`git rev-parse HEAD` and `build-2/main` both match).
Verdict relied on: artifacts/verdict/eval-1.md (evaluator eval-1, not the builder).

Checked and fine:
- Jobs suite-fast-2, suite-slow-2 and offline-a1-2 each name commit cdbcacc..., exit_code 0.
- review-2 has no blocking finding.

Why I refuse:
- eval-1 records F6 as **NOT-RUN** and its overall line reads "NOT PASS (78 PASS, 1 NOT-RUN: F6)".
- My rule: merge only if the verdict passes every criterion the ticket covers. A decision never stands in for a verdict.
- merge-gate-1 accepts the F6 risk. That is a lead's risk acceptance, not a passing verdict. It also does not remove F6 from the ticket's coverage.
- The ledger row F6 says "Chrome and Firefox". Its "how checked" column says Chrome only, and that check passed in Chromium. eval-1 still ruled the row NOT-RUN overall. I can't override the evaluator's ruling.

How to unblock (either one):
1. Ask eval (a new evaluator session) to re-rule F6 for this commit against the ledger's stated check (Chrome, 8 players, fps >= 30). A PASS verdict on that basis with the Firefox clause waived by decision is enough for me.
2. Run the Firefox check (option (a) in merge-gate-1) and get a PASS verdict.
Then request a merger again for the same commit. A fast-forward is possible, since main is an ancestor of build-2/main.

main sha after: unchanged. I did not change any ref.
