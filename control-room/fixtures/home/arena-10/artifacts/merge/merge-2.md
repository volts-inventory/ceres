---
kind: merge
id: merge-2
role: merger
refers_to: arena build-2/main cdbcaccd243df2d2f84012e135131d8fbeb69171
---
# merge-2: MERGED (fast-forward)

Commit: cdbcaccd243df2d2f84012e135131d8fbeb69171 (`git rev-parse HEAD` matches).
Verdict relied on: artifacts/verdict/eval-2.md (evaluator, not the builder): 79 rows, 79 PASS, 0 FAIL, 0 NOT-RUN, Overall PASS. F6 ruled PASS on the ledger's stated check (Chrome, 8 players, fps>=30); Firefox clause unmeasured, accepted by merge-gate-1/2 and listed as a user hand-check. Other rows carried from eval-1 (same commit).
Jobs checked: suite-fast-2, suite-slow-2, offline-a1-2 all name this commit, exit_code 0, no FAIL lines; F6 PASS line is in suite-fast-2.
Review: review-2 has no blocking finding (F1 flaky test and N1-N3 non-blocking, ticketed).
Action: origin/main (678e005, "start") was an ancestor; main fast-forwarded to cdbcacc. No file content changed.
main sha after: cdbcaccd243df2d2f84012e135131d8fbeb69171
