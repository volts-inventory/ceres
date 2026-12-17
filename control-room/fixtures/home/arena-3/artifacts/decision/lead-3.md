---
kind: decision
id: lead-3
role: lead
session: lead-3
refers_to: arena build-1/main 53ee4b7; review-1, eval-1, brief-1, tests-2, job-test-1
---
# lead-3 decisions
1. qa-2 finished (tests-2: 80x30 -> 64x30 maps, re-centred movement, 07-items flake fix). review-1 confirms tests-2
   pass on 53ee4b7 (04/07/11 12/12). No further qa round needed.
2. job-test-1 (offline, tests-1 vendored): 63 pass / 3 fail / 1 skip, exit 2 - consistent with the known tests-1 faults;
   product not implicated (review-1 F2, eval-1 C54).
3. Blocking: review-1 F1 (C35 server OOM via empty continuation frames) and C54 (npm test red; tests-2 not vendored).
   Non-blocking but batched into the one round (practice: all findings at once, cheaper than later rounds): F3 duplicate
   player on half-open reconnect, F4 lag-comp widening tag reach, F5/F6 weak unit tests, F7 README, eval-1 obs 3 item refill.
4. F4 reading of C24 (options: a) keep current min(now, past-target vs current-It) - allows 45-92 px; b) no lag comp -
   risks C47e 9/10 at 100 ms; c) compare both positions at the same server-recorded tick, view lag capped by measured
   RTT/2). Chose c: it satisfies C24's "server's positions within 32 px" literally and C47e's "server decides using its
   own positions", and removes the forged-view reach.
5. Browser gap (steward-1 step 5): built toolchain `browser` (headless Chromium + playwright-core, offline; job-browser-1
   exit 0). Given to build-2 for a UI smoke, and to be named for the evaluator re-run so 3, 7a, 37, 38 UI, 40, 44, 46, 47
   can move from UNTESTED to tested. Cost: $0 (toolchain), avoids passing browser criteria on inference.
6. brief-1: matches the idea, nothing blocking; its open point is the same browser gap (item 5).
