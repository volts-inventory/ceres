---
kind: trial
id: lib-1-practice
role: librarian
session: lib-1
refers_to: process-proposals environment-gap-row-ruling, mutation-survivors-to-qa; records/notes/arena-10.md; library/process/practice.md v14
---
# Trial: two process proposals (practice v14), and status of v12/v13

No role-proposals exist this run (artifacts/role-proposal is empty). Process proposals are trialled by adoption on trial (floor, "How practice changes"); no session was run, and none could test them before a later run.

## environment-gap-row-ruling: ADOPTED (on trial)
Evidence checked in records, not the proposal: arena-10.md (merge-1 refused on F6 NOT-RUN, cost ≈$0.55, ≈10 min; fix was eval-2 continue_from at $0.05); arena-game.md line 92 lists L45 Firefox as NOT-RUN; arena-6.md lists Firefox untested. So it recurs in 3 runs. Does not remove a floor step or weaken the merger rule (verdict still required). Risk: a clause wrongly waved through; guarded by "only a clause the stated check doesn't cover". Measure: no refusal for an environment-gap row; no later blind review finds a failure hidden behind an unmeasured clause.

## mutation-survivors-to-qa: ADOPTED (on trial)
Evidence: arena-10.md (5 of 18 mutants survived, all test gaps; accept-1 closed by hand for $0.39; mutation-1 saw EADDRINUSE noise from 4-5 parallel mutants; H3 2 vs 4 players mismatch); arena-10.md "Repair step is missing" for v9; arena-9 M5 survived unticketed. Cost of the fix ≈ qa-2's $0.25. Measure: survivors repaired with ≤ $0.30 and no spurious mutant failures; restore if the round costs more than it closes.

## Practice already on trial
arena-10 is the first run on v12 and v13 (and v11). Its notes: v12 held (79 rows in one full verdict, no second one needed), v13 HTTP rows held (R1 found and fixed), v11 held, v9 held for cost and value but exposed the missing repair step (now addressed by v14). One run each is not enough to keep or restore; they stay on trial. Needed: one more run each, ideally with a blind review (none of arena-10 exists yet). v6-v8, v10 unchanged for the reasons in the practice header.
