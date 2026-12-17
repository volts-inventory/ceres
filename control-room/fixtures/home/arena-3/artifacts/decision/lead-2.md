---
kind: decision
id: lead-2
role: lead
session: lead-2
refers_to: arena build-1/main 53ee4b7, tests-1
---
# lead-2 decisions
1. build-1 reports 65/67 tests passing; the 2 failures (04-movement 80x30 map, invalid by ledger C41; left-edge
   room) and a flaky 07-items [C22,C23] are test faults, not product faults (checked against ledger C41: size
   10x10-64x64). -> qa-2 (continue_from qa-1, sonnet, $3) fixes them, tests-2. Not sent to a builder.
2. Offline job job-test-1 on build-1/main confirms `npm test` runs with no network/no install.
3. Checks started now on 53ee4b7 in parallel with qa-2 (eval-1, review-1, brief-1), rather than after tests-2.
   Options: (a) wait for tests-2, re-vendor, then check; (b) check now. Chose (b): the test fixes touch only
   test files, not product code, so checker findings on 53ee4b7 stay valid; it saves one serial cycle
   (practice "Keeping a run fast"). The next builder round (continue_from build-1) vendors tests-2 together
   with every blocking finding at once; the merge candidate is then re-run (eval re-run on the final sha
   for any changed criteria, mutation once on final candidate) per practice "rest a criterion on a re-run on
   that sha".
4. steward-1 was still running when these were started; lead-3 must read artifacts/decision/steward-*.md first.
5. Steward-1 (artifacts/decision/steward-1.md) read after starting checks; steps 1-3 match what was done. Its step 5 (browser gap) is passed to lead-3 in handoff/lead-2.md for the evaluator re-run.
