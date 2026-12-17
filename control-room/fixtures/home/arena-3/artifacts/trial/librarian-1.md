---
kind: trial
id: librarian-1
role: librarian (librarian-1, arena)
refers_to: artifacts/role-proposal/*, artifacts/process-proposal/*; library/process/practice.md v4
---
# Librarian decisions for arena

## Process proposals (evidence from records/notes/arena.md and status files)
- **gate-env-in-prompts: adopted** into practice v4 (on trial). Evidence: eval-3 vs eval-4 vs job-test-3, in records/notes/arena.md (prompt attribution) and the commands records.
- **run-tests-before-vendoring: adopted** (merged with test-rounds). Evidence: build-3 $11.73 vs build-4 $0.17, in arena.md. Step 4 and the v2 lesson already said to dry-run tests; v4 adds the fresh-cheap-session rule.
- **steward-check-floor: adopted.** Evidence: steward-4/5, lead-7/8 decisions, arena.md item 3; acceptance-1 chain cost $0.06.
- **test-rounds: adopted in part** (flaky tests are QA's defect; merge when only tests block; mutation gaps feed the next change). Its figures come from the user's account of "arena-3"; only parts appear in records/notes/arena.md (tests-4 never run, steward-2 cap), so it is marked as weaker evidence in practice.
- **scale-per-part: not adopted (waiting).** No run has split a product; the proposal says it is unproven, and its records evidence (sensor-1) shows the regression chain was caused by an underspecified change request (sensor-1.md escape 2), which v2 already covers. The consult addendum has no record of use either. Revisit when a run splits a product or a run uses `consult`, with rounds per part as the measure. Not rejected: it is the user's direction and stays recorded here.

Practice v3 itself was on trial: only one run (arena) is on v3 in records; the other runs' notes (sensor-1 and earlier) are on v1/v2 and no run has the same task mix, so keep-or-restore cannot be judged yet. Arena on v3 held (57 criteria accepted, $55.44) but spent 49% on three opus build rounds, against the v3 "one main builder" shape that arena used. At least one more run on v3/v4 with notes is needed. v3 is kept on trial inside v4.

## Role proposals
- **lead: not adopted.** No trial ran. A fair trial needs a held-out ledger and a full chain of sessions (opus leads cost ~$0.4-1 each, plus workers), which does not fit this session's $3 and no past run's ledger is mounted as a held-out task. The proposal's two edits are already carried by practice v4 (gate env, floor check, run tests as a job). Next librarian: trial the run-local role at artifacts/roles/lead.yaml on the next run's lead task (staffed by someone other than the role's author) with must_not unchanged.
- **retrospective: not adopted.** No trial ran, for the same reason (only arena's status data is mounted, and arena was the author's own task, not held-out). Retro-1 itself ran the role and it produced arena.md and the outcomes file, which is useful but not a trial. Its one edit (read *.commands.jsonl when a verdict is disputed; status lacks task_type) is added to practice v4 as the last lesson. Next librarian: trial on another run's data.

Cost of this librarian session: small; no trial sessions started.
