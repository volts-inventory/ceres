---
kind: acceptance
id: acceptance-1
role: acceptance (acceptance-1)
refers_to: main cc787b62e97285e81fd952a1fd17c11ae98e71dc
---
# Acceptance-1: NOT ACCEPTED (precondition failed, stopped)

Instruction: if main was not moved to 4418865, say so and stop.

- artifacts/merge/merge-1.md says "NOT merged": C54 (`npm test` exit 0) failed 3 times in eval-3 (97 tests, 40 pass, 57 fail), so the merger left main where it was.
- `git rev-parse main` in /aule/repo gives cc787b62e97285e81fd952a1fd17c11ae98e71dc, not 4418865.

Decision: not accepted. There is no merged commit to accept.

Skipped: I did not assess the ledger, verdicts, reviews, mutation report or advisory. I did not run the browser-only criteria (C3, C7a, C20, C37, C40, C44, C46, C47) or check commands against the commands.jsonl files. All of these stay unverified by me.

Next step: diagnose the 57 test failures (environment, such as CHROMIUM_PATH or port, or the tests themselves), fix them, re-evaluate, merge, and then re-run acceptance.
