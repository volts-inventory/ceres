---
kind: decision
id: merge-gate-2
role: lead
session: lead-6
refers_to: arena build-2/main cdbcaccd243df2d2f84012e135131d8fbeb69171, merge/merge-1.md, verdict/eval-1.md, decision/merge-gate-1.md, ledger-final F6, steward-2 #3
---
# merge-1 refused on F6 NOT-RUN: unblock by re-ruling F6 (merger's option 1)

Fact: merge-1 (status finished, $0.11) did not merge; main unchanged (repo_note: no main ref exists yet; build-2/main
kept). Sole reason: eval-1's overall line is NOT PASS because F6 is NOT-RUN; a decision cannot stand in for a verdict.

Options:
1. eval-2 = `continue_from: eval-1` (same evaluator, same context, ~$0.1-0.5) re-rules F6 on cdbcacc against the
   ledger's own "how checked" column (8 players, Chrome, fps >=30, already measured PASS in suite-fast-2) and states
   the Firefox clause of the row text as unmeasured in this environment, listed for a user hand-check at acceptance.
   The evaluator decides the ruling itself; I do not dictate the outcome.
2. Firefox toolchain + new test + evaluator (~$2-4, new test risk, container Firefox fps says little about a laptop).
Chosen 1: it is what the merger itself named as sufficient; cheapest; steward-2 #3 says merge, don't polish;
precedent records/notes/arena-6.md and arena-game.md (Firefox carried to user hand-check). If eval-2 still rules
NOT-RUN overall, lead-7 takes option 2.

Sequence: eval-2 now; mutation-1 now in parallel on build-2/main (same sha = final diff, practice "run mutation on
the final diff"; not a gate for merge); merge-2 queued after eval-2; lead-7 (handoff) after merge-2 reads the merge
result (practice v11) and starts accept-1, then queues retro-1 and lib-1 after accept-1. accept-1 is not queued now
because main does not exist until merge-2 succeeds.
