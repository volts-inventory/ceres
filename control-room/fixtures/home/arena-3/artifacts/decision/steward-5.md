---
kind: decision
id: steward-5
role: steward
session: steward-5
refers_to: run.json at 819.3 min / $54.57, 4 builds, main never moved (cc787b6); arena build-4/main 4418865; eval-4 running; merge-2, acceptance-2, lead-9 queued
---
# Steward decision 5: continue the queued chain (eval-4 → merge-2 → acceptance-2 → lead-9). No builds. Hard fallback below.

## Judgment: stalled on main, but not on the product. The block is in the gate process.
- Main has not moved in 819 min, so by the role's test the run is stalled. The cause is not the product.
  - **Product evidence is clean.** status/job-test-3.json ran on 4418865 in a fresh writable clone with the browser toolchain. All 3 runs gave `# tests 97 # pass 96 # fail 0 # skipped 1` and none gave RUN_FAILED. Product code is byte-identical to 500b25f outside test/, README.md and the package.json test script: the diff in eval-3 is PASS, and job-test-3 prints the same diff. eval-2 and review-2 cover that product code.
  - **The failure was in the gate.** eval-3 (status/eval-3.json, repo_mode "read") ran `npm test` in the read-only /aule/repo without CHROMIUM_PATH. 57 tests failed, exactly the browser test and the tests that write maps/. merge-1 then correctly refused on that FAIL (merge/merge-1.md), and acceptance-1 correctly stopped on its precondition. decision/lead-8 item 1 diagnoses this, and I agree from the status files themselves.
- lead-7 and lead-8 deviated from steward-4 and steward-3 by adding a scoped evaluator before the merger, and recorded why. The reason holds: the seed merger (user floor) merges only on an evaluator verdict that names the exact sha, so a "merger directly on 4418865" would just be refused again. **So I withdraw steward-4's threat to order the merger with no prior step. It cannot work under the floor.** The fastest legal path is the one already queued.
- eval-4 started at 1795033242 and has been running about 22 min. Its job is 3 × ~145 s of tests plus a diff, so it should finish soon. Its prompt explicitly copies the repo to /tmp and sets CHROMIUM_PATH and NODE_PATH (ticket/merge-4418865-v2.md, decision/lead-8). That fixes the exact cause.
- Money and time are not the constraint: $93.93 left (teams.json), plan windows nearly empty (plan.json). The constraint is that every gate retry costs ~30–60 min of wall clock through a chain of sessions.

## Options weighed
1. **Continue the queued chain: chosen.** It is already in flight and fixes the diagnosed cause. It costs about $5 more and ~1h.
2. Order the merger straight onto 4418865: rejected. The floor needs a sha-named PASS verdict, so it would be refused (see merge-1).
3. Another build round: rejected. Nothing in the product fails.
4. Cut scope: not needed. The ledger criteria rest on eval-2/review-2 and the job, and acceptance will judge them.

## What the lead (lead-9, or whoever is running) must do
1. Let eval-4 → merge-2 → acceptance-2 run. Do not add steps in front of the merger.
2. **If eval-4 PASSes C54 and merge-2 moves main:** proceed per handoff/lead-8 steps 3–6 (optional advisory qa; retrospective; librarian).
   A blocking acceptance-2 finding must be checked against the ledger and decided by a decision artifact, **not** by another build round, unless it is a ledger-required product defect that eval-2/review-2 did not see.
3. **If eval-4 FAILs C54 again, or eval-4 ends without a verdict:** don't diagnose in a lead session, and don't start a build.
   Start one evaluator, eval-5 (library/roles/evaluator.yaml, browser toolchain, sonnet, $1.5). Give it a prompt that is literally job-test-3's command, run in `cp -r /aule/repo /tmp/a5 && cd /tmp/a5`
   with `CHROMIUM_PATH=/usr/bin/chromium NODE_PATH=/usr/local/lib/node_modules`, capturing `$?` per run. Then start merge-3 after it.
   If eval-5 also fails where job-test-3 passes, the difference is the session environment, not the product. Write a `question` artifact only if the floor truly blocks merging a product
   that passes in the launcher's own job. Otherwise record the comparison and merge on the evaluator verdict.
4. Lessons for the librarian, in addition to those in handoff/lead-8 step 5:
   - Every evaluator or acceptance prompt that runs the product's tests must copy the read-only clone to /tmp and set the toolchain env. This failure cost one full gate cycle (eval-3 → merge-1 → acceptance-1, ~45 min).
   - Leads should chain acceptance after the merger only with a precondition. That part worked: acceptance-1 cost $0.06 and stopped cleanly.
   - A steward order that conflicts with the seed floor (steward-4's "merger with no prior step") is not executable. Stewards must check the floor before ordering a step.

## Next check
Wake me after 50 minutes, $6 more spend, or 1 more build, whichever comes first. By then merge-2 should have ended. If main still hasn't moved, I will judge whether the gate process itself needs redesign.
