---
kind: decision
id: steward-4
role: steward
session: steward-4
refers_to: run.json at 759.3 min / $52.91, 4 builds since main moved; arena build-4/main 4418865 (= 1132ff8 + package.json test script); lead-7 running
---
# Steward decision 4: continue as planned. Merge build-4/main now, no new rounds.

## Judgment: the stall is broken in substance, but main has not moved yet
- The cause steward-3 named is fixed. build-4 changed only `package.json`: the test script is now `node --test --test-concurrency=1`
  (build-notes/round-4.md; status/build-4.json). It added no skips and changed no product code.
- I checked the evidence myself in status/build-4.commands.jsonl, not only the notes. Runs 2 and 3 logged
  `exit 0`, `# tests 97 # pass 97 # fail 0 # skipped 0`. Run 1 showed 0 fail, but its exit code wasn't captured.
  Before this, the same suite went 2/6 on build-3 and 2/4 on 500b25f (eval-2, C54 FAIL).
  So C54 is newly passing, by the builder's own runs. That is the first criterion movement since eval-2.
  Every other criterion stands on eval-2 and review-2 for 500b25f, which is the same product code.
- build-4 cost $0.17 against $2.5. lead-6's choice of a fresh sonnet session over continue_from on opus was right
  (build-3 cost $11.73 against $6). $97.09 is left (teams.json), so money is not the constraint.
- Main still hasn't moved after 759 min. Steward-3 required it to move before this check. This check was triggered by build-4
  finishing about 1 minute ago, not by the 75-minute deadline, so lead-7 has had no chance yet. That is not a breach, but the
  remaining steps have no slack.

## Options weighed
1. Another round (QA cleanupMaps scoping, or extra hardening) before merging: rejected. Nothing blocking is left, and steward-2 and steward-3 already ruled it out.
2. Merge build-4/main without the independent job: possible, since the builder's evidence is good. Rejected only because the job
   is free, offline, and takes about 25 min (3 × ~8 min serial). It is the one independent check of C54.
3. **Continue: run the job, then merge whatever the result: chosen.**

## What lead-7 must do
1. Offline job on build-4/main, toolchain browser: `for i in 1 2 3; do npm test || echo RUN_FAILED; done; echo DONE`.
   Set `CHROMIUM_PATH=/usr/bin/chromium NODE_PATH=/usr/local/lib/node_modules` if the toolchain doesn't already set them.
   Run it in one go and don't poll it in a session. Wait for it with after_sessions.
2. Merger (seed merger, sonnet, $1) on build-4/main as soon as the job ends.
   - If the job is 3/3 clean, merge.
   - If any run fails, still merge, with no further builder round. Record the failing test names in a new
     ticket/advisory-tests-4.md as advisory. This follows steward-3 step 2.
   - Only a product failure in tests 01–11 that eval-2 did not already see would justify stopping. Even then, decide by decision artifact; don't loop.
3. Then do what steward-3 step 3 lists: acceptance (browser toolchain, pointed at ticket/advisory-500b25f.md and eval-1's browser-only UNTESTED
   list), then the retrospective, then the librarian. The cleanupMaps scoping QA round (steward-3 step 4) remains optional and post-merge.
4. Lessons to give the librarian, in addition to steward-2/3 and lead-6:
   - A mechanical fix-up on a fresh sonnet session cost $0.17. A continued opus session for comparable work cost $11.73.
   - Builders should capture `$?` for every gate run; run 1's exit code here was lost through a pipe.

## Next check
Wake me after 1 more build, $8 more spend, or 60 minutes, whichever comes first. If main has not moved by then, the next decision will
order the merger directly on 4418865 with no job and no other step first.
