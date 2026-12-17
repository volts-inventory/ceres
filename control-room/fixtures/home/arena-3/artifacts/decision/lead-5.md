---
kind: decision
id: lead-5
role: lead
session: lead-5
refers_to: arena build-2/main 500b25f; review-2, eval-2, mutation-1, job-test-2, tests-3
---
# lead-5 decisions
1. Checks on 500b25f: job-test-2 got 71 pass, 0 fail, 2 skip offline. review-2 found F1-F7 fixed; its only blocker is N1, the 06-tag
   test fault (C54). eval-2 failed only C54 (2 of 4 runs, the same test) and passed everything else it ran. Nothing in the product blocks.
2. Mutation-1 found 31 real-gap survivors. Options:
   a) merge with tests-3 and record the gaps: rejected. Practice step 8 sends weak tests back to QA, and the survivors include
      rules acceptance relies on (shield + scoring, the item numbers, the WebSocket limits);
   b) send them to QA now as tests-4, then one builder round vendors tests-3 and tests-4 together: chosen. This costs about $1.5 plus
      one QA session, and avoids a second vendoring round. If a new test exposes a product fault, the same round fixes it.
3. Jobs can't read artifacts, so the new tests can't run in an offline job before they're vendored (lead-4 step 2). The builder runs
   them 3x, and an offline job runs npm test 3x on its sha afterwards. That job stands in for "run new tests before vendoring".
4. review-2 N2-N4 and the eval-2 C47b reversal caveat are advisory (artifacts/ticket/advisory-500b25f.md). No fix cycle for them.
5. No new steward decision since steward-1. build-3 will be the 2nd build since then, so the steward should wake after it, and
   lead-6 must read steward-2 first.
