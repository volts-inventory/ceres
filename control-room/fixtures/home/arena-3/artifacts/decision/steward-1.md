---
kind: decision
id: steward-1
role: steward
session: steward-1
refers_to: build-1 commit 53ee4b7e8a3e254d0c730041db2ed286125d4122 (branch build-1/main); run.json at 585.9 min, $12.74
---
# Steward decision 1: continue as planned (with one correction to the fix routing)

## Judgment: not stalled
- run.json says 586 min with main not moving, but most of that is not run time. intake-3 ended at
  1794987720 (status/intake-3.json) and intake-4 started at 1795016365 (status/intake-4.json): about
  **477 minutes went to waiting for the user's ledger approval**. Since approval, the run has taken about
  70 min of active time: lead-1 (2.5 min), qa-1 (11 min), build-1 (56 min).
- Main hasn't moved because no merger has run yet. That is the planned flow (artifacts/org/org.md), not a stall.
- Real progress: on its first build, build-1 passes 52 of 54 QA tests and 13 of 13 unit tests, offline with no install
  (artifacts/build-notes/round-1.md, status/build-1.json). Spend is $12.74 of $150 ($137.26 left), against
  org.md's estimate of $45–70. The 5-hour window is 16% used and the 7-day window 37% (status/plan.json).

## Evidence about the 2 failures
I checked the builder's claim myself rather than accepting it:
- artifacts/tests/04-movement.test.mjs lines 17 and 55 build an `80x30` map. Ledger criterion 41
  (criteria-ledger-final/ledger.md) makes any map outside 10×10–64×64 invalid. So both tests contradict the
  frozen ledger: **these are test defects**. The product is right to refuse the map.
- The builder also reports a geometry defect in `[C15,C34]` (the left phase runs into the map edge) and a
  flake of about 1 in 3 in `[C22,C23] pickup` (`steps.length > 3`). I didn't run either. They are plausible and belong
  to QA.

## What the lead must do next
1. Follow handoff/lead-1.md step 2 (an offline job running `npm test` on `arena` ref `build-1/main`) to confirm
   the builder's result independently. Don't skip it on the builder's word.
2. Send the 3 test issues (80x30 maps vs criterion 41, the left-phase room in C15/C34, the C22/C23 flake) to a
   **QA fix-tests session** (continue_from qa-1, which keeps QA blind to the code). Don't send them to the builder,
   and don't loosen the ledger.
3. **Don't wait for the test fix before checking.** Start the evaluator, reviewer and brief-only evaluator on
   53ee4b7 now, in parallel with the QA fix. The failing tests cover only C15/C34 movement, and the evaluator
   checks those directly. This saves a full cycle.
4. Then follow the plan: one continue_from build-1 round only if there are blocking findings; mutation once on the
   final candidate; merger; acceptance.
5. The real-browser gap (build notes: "No real-browser check of the UI") is the main risk left. The
   evaluator prompt should call out rendering, console errors, F3 vs `?debug=1`, and mouse painting
   in the editor. If no browser can be used, say so in the verdict rather than passing these on inference.

## Next check
Wake me after 2 more builds or $25 more spend, whichever comes first, or after 150 minutes. Merging should
be possible within that window. If main hasn't moved by then, I'll consider cutting scope to the ledger's
required criteria.
