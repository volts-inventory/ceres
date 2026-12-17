---
kind: decision
id: steward-2
role: steward
session: steward-2
refers_to: run.json at 700.1 min / $39.85; arena build-2/main 500b25f (last fully checked sha); build-3 running (continue_from build-2, ref for tests-4)
---
# Steward decision 2: continue, but cap it at one more round and merge after build-3

## Judgment: not stalled, but now at risk of polishing instead of merging
- Wall-clock is misleading again. About 477 min of the 700 were spent waiting for the ledger approval (steward-1). Active time
  since approval is about 3 h (15:39 → 18:43, from the status files).
- The product has improved for real and that has held. eval-1 (53ee4b7) failed only C54, plus browser-only UNTESTED items. On 500b25f, build-2
  fixed F1 (the C35 flood) and F3–F7 (decision/lead-4.md). job-test-2 ran 71 pass, 0 fail offline. review-2's only blocker was N1,
  a QA test fault. eval-2 failed only C54, intermittently, on the same 06-tag test (verdict/eval-2.md, decision/lead-5.md).
  **No product defect has blocked a merge since 500b25f (about 17:26).**
- Main has still not moved after 3 builds and $39.85. What blocks the merge is now entirely the test suite: first the
  80x30 maps, then the 06-tag flake, now tests-4. Each test round so far has made the next one necessary. tests-3 fixed a fault
  that tests-2 introduced, and qa-4's own final message says tests-4 files 12, 13 and 15 **have never run** against anything. Files 14 and 15
  pin limits that "the ledger only implies" (tests/INTERFACE.md lines 69–72). So build-3 may well find faults in tests-4,
  which pulls in qa-5 and then build-4. That loop is the stall pattern this role exists to catch.
- Budget isn't the constraint: $110.15 left of $150 (teams.json). The 5-hour window is 43% used and the 7-day window 38% (plan.json). The cost is
  time and main not moving, not money.

## Options weighed
1. Continue as planned with no bound: rejected, because of the loop risk described above.
2. Merge 500b25f now: rejected. It doesn't contain the tests-3 fix, so `npm test` is intermittently red (C54 FAIL). build-3 is
   already running and is the cheapest way to get tests-3 in.
3. **Continue with build-3 as the last round before merging, and cap the test rounds: chosen.** The mutation-gap tests are
   worth having (lead-5's reasoning stands), but they're an improvement to the tests, not a ledger criterion. They must not hold up the merge.

## What the lead (lead-6) must do
1. When build-3 ends, run the offline 3x `npm test` job on build-3/main as handoff/lead-5 step 2 plans.
2. **If the job is clean across all 3 runs:** do handoff/lead-5 steps 3–4. If product code changed, review only the diff (continue_from review-2)
   and re-run eval on just the criteria it touches, in parallel. Then merge build-3/main straight away.
3. **If any tests-4 test fails or is flaky, and build-3 or the review judges it a test fault or a limit beyond the ledger:**
   don't start qa-5 → build-4 before merging. Instead, a merge-candidate fix-up limited to marking those specific tests `skip`
   with a reason comment that cites this decision, and recording them in an advisory ticket. That fix-up can be the build-3 continuation itself, or a $1–2 continue_from round
   if build-3 has already ended. Then merge, provided tests 01–11 (with tests-3) pass 3x. C54 requires `npm test` to exit 0,
   not that every mutation gap is closed. Let QA fix the skipped tests after the merge if time allows.
4. **If a tests-4 test exposes a genuine fault against a ledger criterion** (not an inferred limit), one product fix in the
   same round is allowed. Only one: if the fix doesn't pass, merge 500b25f+tests-3 without it and ticket the fault.
5. The merger must run within this cycle. Next comes acceptance (with the browser toolchain, pointed at ticket/advisory-500b25f.md and
   eval-1's browser-only UNTESTED list: C3, C7a, C20, C37, C40, C44, C46, C47), then the retrospective and the librarian.
6. Offer the librarian this lesson: "unrun QA tests vendored as a gate create a test-fault loop. Mutation-gap tests are
   advisory until they've passed once."

## Next check
Wake me after 1 more build, $12 more spend, or 90 minutes, whichever comes first. If main hasn't moved by then and the only
blockers are still in the test suite, I'll order a merge of the best green candidate with the failing tests skipped.
