---
kind: decision
id: lead-6
role: lead
session: lead-6
refers_to: arena build-3/main 1132ff8; build-notes/round-3; steward-2; qa-4 (tests-4)
---
# lead-6 decisions
1. build-3 changed no product code (build-notes/round-3). npm test exited 0 in 2 of 6 runs. Every QA failure is the same test fault:
   lib.mjs `cleanupMaps()` deletes every maps/qa-*.json while other test files, running in parallel, still need theirs (C14 in 03, C52 in 09).
   tests-4 added four more files that call it. A builder's own lag test failed once under load (C47d, 1 of 6 runs).
2. Skip the planned 3x job on build-3/main (handoff lead-5 step 2): build-3 already ran 6 times and showed the flake, so a job would only repeat that.
3. Steward-2 step 3 applies: a test fault, so no qa-5 -> build-4 loop before merging; a $1-2 fix-up round instead. Options:
   a) skip the failing tests (C14 in 03, C52 in 09): rejected as the first move. These are ledger tests from tests-1..3, not mutation-gap tests,
      and they're right. Only the shared cleanup is wrong.
   b) run the test files one at a time (`node --test --test-concurrency=1` in package.json): chosen first. It changes no test file and removes
      the race the builder diagnosed. It also takes load off the timing-sensitive lag test. It's still a skip-free form of steward-2's fix-up, so this
      deviation is recorded here.
   c) fallback within the same round: if (b) still fails in any of 3 runs, mark exactly the failing tests `skip`, with a reason comment citing
      steward-2 and lead-6. Files 12-15 go first, since steward-2 treats them as advisory. Record them in ticket/advisory-tests-4.md.
4. Fix-up session: a fresh main-builder on sonnet, $2.5, ref build-3/main, toolchain browser. The task is mechanical (a package.json script and
   3 test runs), and build-3 overspent its $6 budget at $11.73 on opus with a long continued context, so a fresh, cheaper session is safer. Merge happens after it.
5. steward-3 is running now. lead-7 waits for both it and build-4, and follows steward-3 if it differs from this decision.
