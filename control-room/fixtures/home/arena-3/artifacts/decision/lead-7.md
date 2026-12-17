---
kind: decision
id: lead-7
role: lead
session: lead-7
refers_to: arena build-4/main 4418865 (build-4); steward-3; lead-6
---
# lead-7 decisions
1. build-4 changed only package.json (`--test-concurrency=1`). It ran 97/97 pass 3 times with no skips (build-notes/round-4.md), so no advisory-tests-4 ticket exists.
2. job-test-3 (free, offline, browser toolchain) runs `npm test` 3x on build-4/main and prints `git diff --stat` since 1132ff8 and the non-test diff since 500b25f.
   This is steward-3 step 2.
3. **Deviation from steward-3 step 2 ("no review or eval re-run needed"), recorded here:** the seed merger (library/seed/merger.yaml, user-owned floor)
   merges only on a verdict that names the exact commit. eval-2 names 500b25f and FAILs C54. No verdict names 4418865, so a merger would refuse, and
   main would not move before steward-3's deadline. Options:
   a) merger on eval-2: rejected. Wrong sha and a C54 FAIL, so the floor forbids it.
   b) a full re-evaluation: rejected. It would be about $5 and 1h+ for code that is byte-identical to 500b25f outside tests/README/package.json.
   c) **chosen:** a scoped evaluator eval-3 (library/roles/evaluator.yaml, sonnet, $2) on build-4/main. It covers C54 (`npm test` exit 0, 3 runs) and records
      `git diff --stat 500b25f..4418865` to show the product didn't change. Its scope is set by ticket/merge-4418865.md, which the merger reads.
      The other criteria rest on eval-2 + review-2 for the identical product code; acceptance judges that. Sonnet: the evaluator row in records/table.md
      shows sonnet used 9% of a $2.50 budget, and the task is mechanical.
4. merge-1 (seed merger, sonnet, $1) is queued with after_sessions [eval-3, job-test-3]. acceptance-1 (library/roles/acceptance.yaml, sonnet, $2.5, browser)
   is queued after merge-1. lead-8 is queued after acceptance-1 to run the retrospective and the librarian, and the advisory qa round (steward-3 step 4) if acceptance has no blocking finding.
   I'm queueing the chain so main can move without waiting on another lead session, as steward-3's deadline requires.
