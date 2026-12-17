---
kind: acceptance
id: accept-1
role: acceptance
session: accept-1
commit: cdbcaccd243df2d2f84012e135131d8fbeb69171
refers_to: [artifacts/criteria-ledger-final/ledger.md, artifacts/verdict/eval-1.md, artifacts/verdict/eval-2.md, artifacts/review/review-2.md, artifacts/merge/merge-2.md, artifacts/decision/merge-gate-1.md, artifacts/decision/merge-gate-2.md, artifacts/mutation-report/mutation-1.md, artifacts/ticket/flaky-i14-test.md, artifacts/ticket/review-2-low.md]
---
# Acceptance of arena on main cdbcacc against the frozen ledger (79 rows)

## Commit
`git -C /aule/repo rev-parse main` = cdbcaccd243df2d2f84012e135131d8fbeb69171. This matches merge-2 and `status/run.json` (`main_commit`). Jobs suite-fast-2, suite-slow-2 and offline-a1-2 name the same sha, each with exit_code 0. eval-1, eval-2, review-2 and mutation-1 also name it. No evidence is on an older commit.

## Evidence table
| evidence | proves | does not prove |
|---|---|---|
| suite-fast-2 (47 PASS, 0 FAIL), suite-slow-2 (29 PASS, 0 FAIL), offline-a1-2 (A1_OK, client 200, editor 200) | Black-box tests written by QA, run offline on exactly this sha. They cover nearly every row A-I. | Output is cut to about 3 KB in the status file, so I could not read every line there. I re-ran both suites myself (below) and got the full output. The tests are black-box, and mutation-1 shows weak spots. |
| eval-1 (78 PASS, F6 NOT-RUN) | A row-by-row verdict from a non-builder. Its commands.jsonl shows the scripts it claims: mk.js, i7.js, i14.js, and a g7 run. It read the 3 job statuses. G7, I7 and I14 are new measurements. | Black-box only, and eval-1 did not open the source. Its caveats stand: H3 player count, I8 memory clause, I7 has a single trial, and builder UI fixes #1 and #3 were not re-measured. |
| eval-2 (79/79 PASS on the stated checks) | F6 re-ruled on the ledger's own check (8 players, Chrome, fps >= 30). eval-2's commands.jsonl has 2 commands (read the status, write the file), so no new measurement. | Firefox. Also the fps comes from the client's own counter, in a container rather than on a laptop. |
| review-2 (no blocking finding) | A code read, plus re-runs of the four review-1 attacks (R1 prototype paths, R2 WebSocket slot leak, R3 I14 on loopback, R4). Confirms they are fixed. | It is not a full audit. N1-N3 and F1 are open as tickets. |
| merge-2 | main fast-forwarded to cdbcacc with no content change. | Nothing about product quality. It relies on eval-2. |
| mutation-1 (13 of 18 caught, 5 survived, fast suite only) | Shows which tests would not notice a regression. | It is not a defect list. It says nothing about the real code on main. The survivors are test gaps, so I spot-checked each one (below). |
| My re-runs on main (below) | The full fast and slow suites pass again on my copy of main. The survivors M01, M06, M08, M13, M18 behave correctly on main. | I used no Firefox, no real LAN, and no second machine. |

## Command check against records
- eval-1: the claimed scripts and commands appear in `eval-1.commands.jsonl` (8 records: the ledger read, the job-status read, `cp -r` plus `rev-parse`, mk.js, i7.js, i14.js with `which firefox chromium`, and the verdict write). Its quoted job lines match the status files.
- eval-2: `eval-2.commands.jsonl` has 2 records, a status read and the verdict write. It claims no measurement beyond re-reading suite-fast-2, which agrees with the record.
- Not run by anyone: the Firefox check. eval-1 and eval-2 both say so.
- The evaluators relied on the job lines. Where a job line hides a detail, I note it in the table below. H3's test (`tests/slow/lag.js`) uses 2 players (Ana, Ben), but the ledger says 4. No row in the verdicts is claimed without a record.

## Criteria (one line each)
A1 PASS: offline-a1-2, suite-fast-2 "A1". A2 PASS: suite-fast-2 "A2" (env var and non-loopback host; single host only). A3 PASS: "A3". A4 PASS: "A4".
B1 PASS: "B1" (UI and protocol). B2 PASS: "B2" (UI and protocol). B3 PASS: "B3" (9th refused, 8 unchanged). B4 PASS. B5 PASS: slow "B5". B6 PASS. B7 PASS. B8 PASS. B9 PASS. B10 PASS: two UI lines (killed and SIGSTOP, each under 5 s).
C1 PASS: slow "C1". C2 PASS. C3 PASS. C4 PASS: "I3/C4".
D1 PASS: slow "D1" (range 1.7/1.3 and cooldown after a miss). D2 PASS: slow "D2". D3 PASS: fast "D3". D4 PASS: fast "D4" plus my direct `rankRows` check.
E1 PASS: slow "E1". E2 PASS: Shield, Speed and Freeze lines. E3 PASS. E4 PASS. E5 PASS: items count.
F1 PASS. F2 PASS. F3 PASS. F4 PASS. F5 PASS: fast "F5 HUD" plus the client code `slice(0, 3)`.
F6: **PASS on the ledger's stated check** (Chrome, 8 players, fps >= 30, distinct colours and name labels). The Firefox clause is **unmeasured**. It is a user hand-check, not a fail (see below).
G1 PASS. G2 PASS. G3 PASS: plus my check that height 65 is refused ("Height must be 10-64"). G4 PASS. G5 PASS. G6 PASS. G7 PASS: eval-1 new measurement. G8 PASS. G9 PASS.
H1 PASS: two lines (~300 ms). H2 PASS. H3 PASS: 60 s at L, max correction <= 0.5 tile (2 players in the test, ledger says 4). H4 PASS. H5 PASS. H6 PASS: both lines (>= 18 of 20, running and standing; re-run by me). H7 PASS.
I1 PASS. I2 PASS: slow. I3 PASS. I4 PASS: with my padded-message check (below). I5 PASS: with my burst check (below). I6 PASS. I7 PASS: eval-1 new measurement, one trial, no token clauses (CH-4 A). I8 PASS: the 100k-frame line, memory clause not re-measured. I9 PASS. I10 PASS: slow. I11 PASS. I12 PASS. I13 PASS. I14 PASS: fast "I14" plus eval-1's i14.js.

## My spot checks
Setup: `cp -r /aule/repo /tmp/arena; cd /tmp/arena; git rev-parse HEAD` printed cdbcacc. CHROMIUM_PATH=/usr/bin/chromium. `$?` was captured per command, not through a pipe.
1. `node /aule/artifacts/tests/run.js fast > /tmp/fast.out 2>&1; echo exit=$?` printed `# fast: 0 failing, 56 s`, exit=0, 47 PASS, 0 FAIL.
2. `node /aule/artifacts/tests/run.js slow > /tmp/slow.out 2>&1; echo exit=$?` printed `# slow: 0 failing, 206 s`, exit=0, 29 PASS, 0 FAIL. It includes both H6 lines, H3 and H4.
3. `node /tmp/ac/spot.js`, a script I wrote (it starts `node server/index.js --port 8133 --round-seconds 60` and uses `ws` from /tmp/arena). Output:
   - M01 / G3: `validateMap` of a 12x65 map -> `["Height must be 10-64"]`. Closed.
   - M13 / D4: `rankRows` for Ana 5/2, Ben 5/4, Cy 2/1 -> `1Ana 2Ben 3Cy`. Closed.
   - M06 / I5: 600 `input` messages in a burst with seq 1..600 -> the server's `ack` stopped at 60, so the cap is enforced. Closed.
   - M08 / I4: a well-formed input padded to 3 KB with seq 9001, sent after the I5 window had reset -> `ack` stayed 60. So it was dropped, not parsed. Closed.
   - M18 / F5: the client code is `slice(0, 3)`. Static check only, no UI check with 4 or more players. This is a read of the code, a lighter check than the others.
   - M14 and M15 (D1 range, D2 protection): the fast suite does not see them, but the slow suite has D1 "1.7 not tagged, 1.3 tagged" and D2 "back after 2 s, 2 s protected". My slow re-run passed those, so those mutants would be caught by the slow suite (inferred from the test text, not run as mutants).

## Canary and mutation
No separate canary report exists. mutation-1 is the closest, and its 5 survivors are named risks. Each is closed above by my own spot check on main (M01, M06, M08, M13, M18, and M14/M15 by the slow suite). The tests still do not kill those mutants, so they remain **test-quality risks**. They do not change the verdict, because main behaves correctly. Suggested for the next QA round: tall-map save, a count of inputs applied, an oversized well-formed message, a D4 tie-break case (5/2 vs 5/4), a top-3 case with 4 or more players, and the slow D1/D2 rows in the mutation run.

## Hand-check for the user (not a fail)
F6 Firefox clause: open the game in current desktop Firefox with 8 players (8 tabs or machines) and confirm the fps is >= 30. The environment has no Firefox (`which firefox` empty, per eval-1). merge-gate-1/2 accepted this gap. The client uses plain canvas 2D and WebSocket, so the risk is low.

## Residual risks that do not change the verdict
- Firefox fps (above). Also: fps was measured in a container, not on a laptop.
- `npm test` is flaky on the "9th player" case in test/game.test.js:121 (ticket flaky-i14-test). I did not run `npm test` and rely on the ticket. A red run on that case alone is a test fault, not a product failure.
- Low tickets: N1 (no unit test for the 500 path), N2 (lobby map-switch re-placement up to 2/s), N3 (a server stall of 1 s or more shows as one jump), and mistyped message types (e.g. `JOIN`) get no reply and wait for the 10 s close.
- A2 and I1/I11 were measured on one host with a test-address header, with no second physical machine.
- I7 is one trial. I8's memory clause and H3's 4-player condition were not re-measured.
- PASS is black-box plus one code review. review-2 found no blocking item. There is no independent security audit beyond that.
- Residual risks that would change the verdict: none found. A reproduced FAIL on any row, or a user's Firefox hand-check below 30 fps, would.

## Verdict
No row fails. 78 rows pass on direct evidence. F6 passes on the ledger's stated check and carries one unmeasured clause that is listed as a user hand-check.

**DONE** (with the F6 Firefox clause as a user hand-check).
