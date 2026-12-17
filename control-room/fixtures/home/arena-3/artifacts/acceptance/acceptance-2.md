---
kind: acceptance
id: acceptance-2
role: acceptance
refers_to: arena main 441886588683ecc268b8d1f55f17d4be68c23677
ledger: artifacts/criteria-ledger-final/ledger.md (frozen)
---
# Acceptance 2: arena main

**Verdict: ACCEPTED.** I found no blocking finding. Every ledger criterion I could tie to evidence passes. The open items below are gaps in evidence or advisory defects, and each has a stated reason it doesn't block.

## Main

- `git -C /aule/repo rev-parse main` printed `441886588683ecc268b8d1f55f17d4be68c23677`. This matches `artifacts/merge/merge-2.md`, which says main was fast-forwarded from cc787b6. The precondition holds.
- `git diff --stat 500b25f..HEAD` (re-recorded in eval-4) touches only `test/`, `README.md` and the `package.json` test script. I confirmed in my copy at 4418865 that `git diff 500b25f HEAD -- server public tools maps shared` is empty (the `git diff --stat` printed nothing).
- Product code on main is therefore byte-identical to the code that eval-2, review-2 and the mutation report examined at 500b25f. Their product evidence applies to main. The one thing they can't cover is the test suite, which changed after 500b25f.

## Evidence: what it proves and what it doesn't

| Evidence | sha | Proves | Does not prove |
|---|---|---|---|
| verdict/eval-4 | 4418865 (exact) | C54: `npm test` exited 0 in 3 sequential runs, 97/97 pass, 0 skipped (~703 s each). `/aule/status/eval-4.commands.jsonl` records the commands and the outputs show `tests 97`, `pass 97`, `fail 0`. | No other criterion (it says so). It is black-box and read no source. |
| status/job-test-3 (cited in ticket v2) | 4418865 | Independent: 3× `npm test` with fail 0. | Same scope as above. |
| verdict/eval-3 (C54 FAIL) | 4418865 | Nothing against main. The failure came from running in a read-only clone without CHROMIUM_PATH (decision/lead-8). eval-4 reran the same command with the environment fixed. | – |
| verdict/eval-2 | 500b25f | Black-box browser and WebSocket results for most criteria (C1, C2, C6–C9, C11–C17, C20–C25, C28–C31, C35, C37–C40, C44, C46–C49, C52). Product code is unchanged on main. | Its C54 FAIL (2 of 4 runs red) was the flaky QA test in `06-tag.test.mjs`, a test fault. The suite changed afterwards, and eval-4 covers the new suite. NOT-RUN or UNTESTED there: C4 (LAN, other than the printed URL), C18, C19, C26, C27, C32, the C10 60 s run, the shield ring, the greyed avatar in C49, the `+1` float, and the C23 same-type restart. |
| review/review-2 | 500b25f | F1–F7 from review-1 are fixed in code (WS frame and fragment caps, token takeover, same-tick lag compensation, test fixes). Hijack and token-leak checks found nothing. | N1 (the flaky test) was open when the review was written. The fix, tests-3, is in main per eval-4 (97 tests, 06-tag changed). |
| mutation-report r2 | 500b25f | 49 of 80 non-equivalent mutants killed (61%). The product is unchanged on main. | The 31 survivors are gaps in the tests, not defects in the product. They list the criteria with weak test cover: C26, C23, C27, C49 token and name, WS limits, C41 `version`. The report does not say whether tests-3 and the tests added in 4418865 (`12-gap-tag-items`, `13-gap-reconnect`, `14-gap-wslimits`, `15-gap-maps`) kill them. Those four files match the survivor groups, but I did not re-run mutants. |
| ticket/advisory-500b25f | 500b25f | Lists N2, N3, N4 and the C47b reversal caveat. | – |
| My own browser run (below) | 4418865 | The eight browser-only criteria eval-1 left UNTESTED. | One run each, localhost only. |

## My browser spot checks (main, headless chromium)

Setup: `rm -rf /tmp/acc && cp -r /aule/repo /tmp/acc`, `HEAD` = 4418865. I started `PORT=8400 node server/index.js` and `node tools/lag-proxy.js --listen 8401 --target 8400 --rtt 100 --jitter 20`. I drove the pages with `/usr/local/lib/node_modules/playwright-core` (`/usr/bin/chromium`, `--no-sandbox`). The script is `/tmp/accs/b.mjs` (3 players: Ann and Ben direct, Cy and Di through the proxy). The read-only clone was copied as instructed.

| Criterion | Result | What I saw |
|---|---|---|
| C3 | PASS | `/` has the name box and Join (`#joinBtn` count 1). `/editor` loaded. Console errors, page errors and failed requests collected on both pages: none from the product. The one console warning was `Canvas2D: Multiple readback operations using getImageData…`, caused by my own pixel-hash probe. |
| C7a | PASS | F3 shows the overlay: own position rendered and server (px and tile), ping, snapshot age, snapshots/s, frame ms, server tick, effects with seconds. `window.__arenaDebug` has `ownRendered`, `ownServer`, `others`, `pingMs`, `snapshotAgeMs`, `snapshotsPerSec`, `frameMs`, `serverTick`, `interpDelayTicks`, `pendingInputs`, `effects`, `phase`. The overlay is hidden before F3 (eval-2 checked the default; I saw it shown after F3). |
| C20 | PASS | Ben's `__arenaDebug.others` followed Ann moving right 1.5 s: x went 80 → 380, which is 300 px in 1.5 s (200 px/s). Max jump per frame 3.98 px (one tick is 6.67 px), max snapshot age 40 ms. |
| C37 | PASS | Editor grid 32×24 (768×576 canvas), counts line `32x24 tiles, 0 spawn point(s), 0 item spot(s)`. I painted a drag across tiles (2,2)→(10,2) with the mouse; the canvas changed. The spawn and item tools placed 2 spawns and 1 item (`2 spawn point(s), 1 item spot(s)`). The look-alike claim ("looks like the game's top-down view") rests on a screenshot at `/tmp/accs/editor.png` that I did not judge; I leave it to eval-2's equivalent PARTIAL. The 10–64 resize I did not exercise. |
| C40 | PASS | After Save (`Saved accring`), a fresh tab listed the map, `Open` gave `Opened accring`, the counts matched, and the canvas pixel hash equals the hash of the original drawing. |
| C44 | PASS | After the drag, Ctrl+Z gave a canvas hash identical to the blank grid; Ctrl+Y restored the drawn hash. |
| C46 | PASS | Direct: HUD `Ping 1 ms`. Through the 100 ms proxy: readings 107, 104, 93, 107, 88, 102, and HUD `Ping 111 ms`. All within ±20 ms of 100. The above-1000 ms `Connection poor` case is from eval-2 (HUD showed it at a 1200 ms RTT). |
| C47a | PASS | At 100 ms RTT the own avatar moved 8.1–25.1 ms after the key press (5 trials: 25.1, 8.2, 8.1, 15.4, 12.1), under 50 ms. |
| C47b | PASS (with eval-2's caveat) | Another tab watching a player that reversed direction every 1.2 s for 19 s: max jump 5.5 px, longest gap between position changes inside movement 66.5 ms (< 100 ms). eval-2 saw 150–170 ms stalls with a reversal every 250 ms, which is a harsher pattern than "continuous movement". |
| C47c | PASS | Holding `A` against the wall: min rendered x 236, last server x 236. The rendered x never went below the server's position, so there was no snap-back. Sampled every 50 ms, so this can't rule out a 1-frame excursion. |
| C47d | PASS | After everyone stopped, Cy's own rendered position `(466.67, 272)` equals what Di sees `(466.67, 272)`. |
| C47e, C48 | not rerun by me | C48 PASS in eval-2. C47e rests on the browser unit test `client-tag-lag` (10/10 hits in review-2) and eval-2's 12/12. |

My run also reproduced C11, C14 and C44 behaviour along the way (the second player joined and the countdown ran), but I did not record those separately.

## Per-criterion summary

- **Passed on direct evidence for main or identical product code:** C1–C3, C5–C9, C11–C17, C20–C25, C28–C31, C35, C37–C40, C44, C46–C49, C52, C54 (eval-2 and my run, plus eval-4 for C54).
- **Passed by review or test coverage, with no black-box run on this sha:** C19, C26, C27, C32–C34, C36, C41–C43, C45, C50, C51, C53, C55.
  - C26: I read `server/game.js:244-248`. The pair protection is set before the shield check, so a blocked tag starts the 2 s cooldown for that pair. The shield is consumed, `return` leaves the tagger as It, and no bonus is paid. This is a code read, not a run, and mutant M14/M90 survived. I judge the behaviour correct.
  - C27: points item `score += 1` (`game.js:219`), tag bonus `C.TAG_BONUS`, seconds-not-It counter. Arithmetic over a full 180 s round was not re-measured by anyone (eval-2 NOT-RUN).
- **C4:** the LAN URL is printed and the server answers on the LAN address (eval-1); eval-2 did not re-run it. Same-host LAN check is thin, but the product code is unchanged since eval-1's finding and nothing in the diff touches the bind address.

## Canary and mutation risks

- The mutation report has no separate canary section. Its survivors are the named risks, and I treat them as "evidence thin", not "product wrong". My spot checks: C26 by code read (above), C49 token-vs-name (M39) by eval-2's Mallory/forged-token run (a token with another name resumed Ben, a forged token did not resume), C41 `version` check (M70) unchecked by me. None is a verdict-changing risk.
- Tests-3 and the four `gap` test files in 4418865 were added after the mutation report; they target the same gaps. I did not re-run mutants against them.

## Findings

**Blocking: none.**

**Advisory, not blocking (agreed with the advisory ticket):**
- N2 (C49): two live tabs holding the same token (Duplicate tab) take the player from each other about once a second. Every C49 example still passes. This is a real defect in an edge case the criterion doesn't describe. It should be fixed in a later round.
- N3: lag-compensation cap ignores the interpolation delay and a client can inflate its RTT. Bounded. Anti-cheat beyond server authority is out of scope (ledger §C).
- N4: JSON `pong` ignores the send-buffer cap. Bounded at about 20 MB in review-2's test, not reproduced.
- C47b reversal stall (150–170 ms at a 250 ms reversal cadence). The criterion says "30 s of continuous movement"; straight and 1.2 s reversal runs pass. I accept it; whoever wants to read C47b strictly should fix it.

## Residual risks

Do not change the verdict:
- The browser-only items I ran were single runs on localhost; C47c is sampled at 50 ms.
- Duration: the full `npm test` takes about 12 minutes (703 s), which is slow for "runs offline" but not a criterion failure (C54 sets no time limit).
- eval-4 and review-2 are black-box and a code review respectively; no review was done on the final test changes (the diff to `test/` is 566 added lines). The tests only add checks, and the product is untouched, so the risk is a weak test rather than a product defect.

Would change the verdict if found:
- A product change after 500b25f. There is none (empty diff over `server public tools maps shared`).
- A C54 failure on main. Three recorded runs and the job run show none. I did not run `npm test` myself.
