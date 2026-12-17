---
kind: decision
id: lead-4
role: lead
session: lead-4
refers_to: arena build-2/main 500b25f; build-notes round-2
---
# lead-4 decisions
1. build-2 ($8.92) fixed F1 (C35 flood), vendored tests-2 (C54), F3-F7, and added a headless browser smoke. There is no third builder
   round now: what's left is a test defect, not a product defect.
2. 06-tag [C24] flake (~50%, depends on which player is It). Options:
   a) ask the builder to change or skip it: rejected, because the builder must not edit QA tests;
   b) loosen C24: rejected, because the ledger is frozen;
   c) QA fixes the path (qa-3): chosen, following steward-1 step 2.
   The fixed test then has to be vendored into test/qa/. A small continue_from build-2 round will do that, together with any
   blocking findings from review-2/eval-2/mutation-1, all at once (practice). Before that, the new tests run in an
   offline job on 500b25f (practice: run new tests before vendoring).
3. Checks run in parallel on 500b25f now (practice "Keeping a run fast"): job-test-2, review-2, eval-2, mutation-1, with
   qa-3 alongside. The evaluator is told the 06-tag flake exists only through the mutation prompt, not the eval prompt (no bias).
4. The steward hasn't woken yet (steward-next: 2 builds or $25 or 150 min after its 1st decision; builds since then: 1, spend about +$16).
