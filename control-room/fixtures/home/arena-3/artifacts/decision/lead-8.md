---
kind: decision
id: lead-8
role: lead
session: lead-8
refers_to: arena build-4/main 4418865; eval-3, merge-1, acceptance-1, job-test-3; steward-4
---
# lead-8 decisions
1. **Diagnosis: eval-3's C54 FAIL comes from its environment, not the product.** Evidence:
   - status/eval-3.commands.jsonl: eval-3 ran `npm test` inside `/aule/repo`, a read-only clone (status/eval-3.json repo_mode "read").
     It didn't set CHROMIUM_PATH. The 57 failures are the browser test and the QA tests that write maps/ (editor save, --map loading), which are exactly the ones that need write access or the browser.
   - eval-2 copied the repo to a writable /tmp/a2 and set CHROMIUM_PATH (status/eval-2.commands.jsonl). eval-3's prompt didn't say to.
   - job-test-3 (free, a fresh writable clone, browser toolchain) ran `npm test` 3 times on 4418865 and got `# fail 0` each time
     (97 tests, 96 pass, 1 skipped) with no RUN_FAILED, so all 3 exited 0. That meets steward-4's "3/3 clean → merge" condition.
2. Options:
   a) Ask the merger to merge on job-test-3: rejected. The seed merger (user floor) needs an evaluator-session verdict naming the sha, and a job isn't one.
   b) Another build round: rejected. Nothing in the product is wrong, and steward-3 and steward-4 forbid more rounds.
   c) **Chosen:** a scoped re-evaluation, eval-4 (library/roles/evaluator.yaml, sonnet, $1.5, browser toolchain), with explicit environment steps:
      `cp -r /aule/repo /tmp/a4`, run there, and set `CHROMIUM_PATH=/usr/bin/chromium NODE_PATH=/usr/local/lib/node_modules`. It also names the one skipped test.
      Ticket: ticket/merge-4418865-v2.md. Then merge-2 (seed merger, sonnet, $1), acceptance-2 (sonnet, $2.5, browser), and lead-9 (opus, $5), all chained by after_sessions.
      Sonnet: eval-3 cost $0.11 and merge-1 $0.06. The work is mechanical, and the failure was in the prompt, not the model.
3. Steward-4 said that if main hasn't moved, its next decision orders the merger straight onto 4418865. If a steward decision arrives while this chain is queued, it binds and lead-9 follows it.
4. Lesson for the librarian: evaluator prompts and roles must say to copy /aule/repo to a writable /tmp dir before running tests (the session clone is read-only for evaluators), and to set the toolchain env vars.
