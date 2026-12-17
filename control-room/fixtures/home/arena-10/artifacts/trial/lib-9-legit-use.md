---
kind: trial
id: lib-9-legit-use
role: librarian
session: lib-9
refers_to: process-proposal abuse-limits-allow-legit-use; library/process/practice.md v15 (previous v14)
---
# Trial: abuse-limits-allow-legit-use: ADOPTED (on trial, practice v15)

No session was run: process proposals are trialled by adoption on trial (floor, "How practice changes").

## Evidence checked in records
- records/notes/scorecard-1-2026-11-19.md, arena-10 addendum: score 53/59 vs 56 (arena-8) and 55 (arena-9); G10 and G11 (8 players) failed because the abuse limit of 5 joins per 10 s per address, loopback included, refused joins 6-8 from one machine. The scorecard calls it "a legitimate-use failure caused by an over-tight abuse row". The same build passed R9 and R4.
- This run's verdict artifacts/verdict/eval-1.md row I14: the evaluator measured 8 joins from 127.0.0.1 -> 5 welcomes, 3 "Too many joins" and marked it PASS. The ledger row (draft-1 I1/I9/I14 style) tested only the refusal, so the gate passed what the scorecard failed. That is the escape this change targets.
- Not confirmed in records: the proposal's E4 claim (1 save/s limit answering 429 to normal editor saves). The scorecard text I found has no E4 note; only I9's ledger text and eval-brief-1 line 48 show the 1/s limit. I did not rely on it.
- Idea: "run all of it on my own computer", so one-address use is the main case (per the proposal; consistent with the 8-seat requirement).

## Why adopt
Evidence comes from records, not the proposal's say-so: one measured regression (2 weighted checks, ≈3 points) caused by a limit, with a verdict that passed it. The change removes no floor step and does not weaken abuse checks (both sides are tested). Cost: a few words per abuse row and one extra check each.

## Measure
Next run on v15: no legitimate-use check (G10, G11, editor saves) fails because of a limit, while R4, R6-R9, R11 still pass. Restore v14 if an abuse check regresses or the pairing adds a builder round with no defect. One run is needed; a blind or scorecard pass of it is preferable.

## Practice already on trial
Unchanged: v6-v14 statuses as in the practice header.
