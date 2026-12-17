# Current practice

Version 3, on trial from the next run (2026-11-18). Agent-owned: changed only by
the librarian through a `process-proposal` and a trial (`library/seed/process.md`,
"How practice changes"). It sits on the floor in `library/seed/process.md`; it can
add to it, never remove from it.

Lineage: v1 (history/practice-v1.md) by Claude from sensor-1's six fix cycles, on
trial from arena-1. v2 (history/practice-v2.md) adopted by sensor-1's librarian:
the section "Lessons from sensor-1" below. v3 adds "The shape" by the user's
direction after arena-1's comparison: a solo session built the game in 21 min for
$3.88 with cleaner code (blind review structure 8 vs 7); the team's checks and
independent tests found what solo missed (robustness 8 vs 5, tests 8 vs 6, a
one-request server crash in solo). Unproven: a later librarian compares runs on
v3 with runs on v2 and v1 and keeps or restores.

## The shape

- **One main builder owns the product** (`library/seed/main-builder.yaml`): it
  plans, builds, tests and fixes in one conversation. Each fix round is a new
  request with `continue_from: <its last session>` and `ref: <its last session>/main`,
  so it keeps everything it knew. Split the build across several builders or
  sub-teams only for a product whose parts are large and share no files, and
  record why in the org.
- **Everything that judges it is independent:** QA's tests from the criteria
  (blind to the code), an evaluator, a brief-only evaluator for anything a
  player or user sees, acceptance; a reviewer when the product handles untrusted
  input (network, files, uploads) - robustness is what a builder alone misses.
- **A round:** main builder (ends having run QA's tests) -> evaluator, reviewer
  and brief-only evaluator together on its commit -> merge if nothing blocks ->
  else one `continue_from` round with every blocking finding.

## Steps

Steps marked (floor) are required by the seed; this says how to do them well.
Steps marked (chosen) are the lead's choice per product: sized to what it is (a small tool needs less than a
multi-part game), each choice recorded with its reason in the `org` artifact, and
judged afterwards in the records like any other choice. The lead doesn't end
until every step it planned, through the library and release, has run.

1. **Ledger (floor).** Intake writes a brief. Three interpreters, each in its
   own session, independently turn it into criteria with concrete examples (a
   library role if one fits, else a run-local one); choose them to differ in
   model and context, so their misreadings don't coincide. Intake drafts the
   ledger: where they agree, a criterion; where they disagree or the idea
   contradicts itself, a choice between options, each with a concrete
   input-and-output example. A ledger-reviewer (`library/seed/ledger-reviewer.yaml`)
   checks the draft; intake fixes its findings. A panel of three panelists
   (`library/seed/panelist.yaml`), started at once on three different models and
   told only the draft's path, votes on every open choice; intake tallies them
   into `artifacts/decision/panel.md`. The majority decides; a choice goes to the
   user only if a majority marked it product_defining and the picks weren't
   unanimous. The user gets one question; intake then writes the final ledger
   (`artifacts/criteria-ledger-final/`, picks applied) once.
2. **Org (floor).** The lead writes an `org` artifact: the repos, the teams, roles
   and budgets, which optional checks this product gets and why. A product may be
   one repo or several (e.g. server, client, firmware), each owned by a team;
   contracts between them are artifacts. Sub-teams are formed with `new_team`
   (session guide). Where parts don't share files, builders can work on them at
   the same time. Separate spec or design sessions are optional.
3. **Plan check (chosen).** Before any code, a cheap session that wrote none of
   the plan compares the tickets and contracts with the ledger and lists any
   criterion no ticket covers or any ticket no criterion needs.
4. **Tests from criteria (floor).** QA writes tests from the ledger without
   reading the code, and dry-runs them before handing over (a job on the current
   main, which may have no product yet) so they at least load and fail for the
   right reason. Tests that don't run are not handed over.
5. **Build (floor).** Builders work in `/ceres/repo` (a fresh clone of the repo
   and ref their request names) and commit. Their branches are kept as
   `<session>/<branch>`. Builders never write tests, criteria, verdicts or
   reviews, but they run the frozen tests before ending and say in their final
   message which pass; a build that fails its own tests goes straight back to a
   builder, not to review.
6. **Smoke check (chosen).** A quick, cheap session starts the product from the
   commit and tries its main path. Only if it works do the slower checks below
   run.
7. **Review (chosen).** A reviewer reads each change and writes a `review`.
8. **Test the tests (chosen).** A mutation session plants bugs in a copy of the
   code and reports which tests caught them (`mutation-report`). Weak tests go
   back to QA.
9. **Evaluate (floor).** An evaluator installs and runs the app from a named
   commit and writes a `verdict` per criterion with the commands run and their
   output. Optionally, a second, brief-only evaluator reads only the idea (not
   the ledger, spec or code), uses the app, and reports where it differs from
   what the idea asked for (`verdict` marked brief-only).
10. **Measure the evaluator (chosen).** A saboteur commits a copy with known
    defects to its own branch; a fresh evaluator, not told, evaluates it; the
    saboteur writes a `canary-report` of what was caught.
11. **Progress (chosen).** After a build/evaluate cycle, a session that built
    nothing writes `progress`: verified criteria gained, spend, and continue,
    re-plan or stop.
12. **Merge (floor).** A merger session (`library/seed/merger.yaml`) moves main,
    only to a commit with a passing verdict. Run-local roles can't move main.
13. **Acceptance (floor).** An acceptance session that built nothing decides done
    from the ledger and whatever checks ran, and says what each piece of evidence
    does and doesn't prove, and which checks were skipped. It checks every
    command a verdict claims against `/ceres/status/<session>.commands.jsonl`,
    the launcher's record of what that session actually ran; a claim with no
    matching record counts as not run.
14. **Retrospective (floor).** A retrospective session writes `/ceres/records/notes/<run>.md`
    (cost and time per accepted criterion by role and model, what worked, escapes,
    why the run stopped, each trial's result, which optional checks ran and what
    they caught, and per task type how the chosen models compare with the
    cheapest model whose work held) and a `role-proposal` for each run-local role
    worth keeping. It also writes `/ceres/records/notes/<run>.outcomes.jsonl`,
    one line per session:
    `{"run", "session", "task_type", "outcome": "held"|"rework"|"failed", "cause", "evidence"}`
    (held: the work stood; rework: it needed fixing by a later session; failed:
    discarded), with the evidence being the verdict, review or commit relied on.
    For rework or failed, `cause` is what fell short: `"worker"` (the session did
    the task badly), `"prompt"` (its request was unclear, missing an input, or
    leaked something that biased it), `"criteria"` (the ledger was wrong or silent)
    or `"harness"` (the launcher or a seed role got in the way). Read the request
    (the prompt is in the session's status `reason` and the requester's staffing
    artifact) before blaming the worker.
15. **Library (floor, if there are proposals).** A librarian session
    (`library/seed/librarian.yaml`) trials them.
16. **Release.** If `policy/limits.yaml` says `release: none`, skip this step
    (the accepted repos stay in the run). Otherwise, once acceptance says done, a
    releaser session (`library/seed/releaser.yaml`) names each repo; the launcher
    creates them on GitHub, private, and pushes each one's main.

## What blocks a merge

A finding blocks only if it names an approved ledger criterion the commit breaks
and gives a reproduction (a command and its output) that shows it. Anything
else, however good the point, is advisory: record it (a `ticket` marked
advisory) and don't start a fix cycle for it unless a criterion needs it.
Reviewers and evaluators say which of their findings block under this rule; the
lead checks the claim against the ledger before acting on it.

## Lessons from sensor-1 (v2)

- **Change requests carry the exact rule.** A change request that settles a design
  question states the algorithm and one example per case, and names where state is
  kept; never "the builder decides". If a fix cycle fails twice on the same design
  choice, the lead writes the rule before the next build (sensor-1: cr-2 left boot
  order open, two extra cycles, about $4, until cr-3). When a contract line ranks
  values (by time, order or identity), check every other line that ranks them for
  the same key, and check ledger choices (e.g. clock source) against it.
- **Put the text where the worker can read it.** If the builder, QA or reviewer
  role does not mount `artifacts/change-request`, `artifacts/contract` or
  `artifacts/review`, paste the full text (not a summary) into the prompt and say
  so. Check each role's `reads` before starting it.
- **Run new tests before they are vendored.** QA cannot run its tests when it has
  no repo. After QA writes or changes tests, run them in a free offline job on the
  previous main; failures that are test faults go back to QA before any builder
  copies them (sensor-1: 3 of 141 and 8 of 163 invalid).
- **A full black-box PASS is not a merge gate on its own.** Five of seven full
  verdicts passed commits that a code review or a brief-only evaluator then
  blocked. Merge only on a review without a blocking finding plus a verdict on the
  same sha. Rest a criterion on a re-run on that sha, not on earlier evidence.
- **Evaluators probe variants and failure windows.** Put in the prompt, for any
  durability, ordering or clock criterion: two or more boots (a later boot with
  earlier timestamps), a damaged data line, then restart; clock ahead of and
  behind real time; kill -9 at several points, including within 1 s of a live
  push; every message type in upper case and mixed case. (The sensor-1 canary
  missed a case variant and a kill inside 1 s; the evaluator v2 trial still missed
  the two-boots plus damaged-line case unless it is named.)
- **Run mutation and the canary on the final diff**, not only on early commits;
  the code that caused cycles 6-8 was never mutated.
- **Request hygiene.** Write a request with `after_sessions` only after every
  named session has a status file (a satisfied-too-early request ran accept-1
  before its inputs existed). Say `git checkout -B main` in every builder prompt
  whose ref is not main. Write request YAML with block scalars (`prompt: |`);
  a malformed first write uses up the id.

## Keeping a run fast

- Run the checks on one commit at the same time (smoke first, then review,
  evaluation and mutation together), then give one builder every blocking
  finding at once, not one finding per cycle.
- Don't wait in a session for other sessions. Start them, queue your own
  continuation with `after_sessions: [their ids]` and `handoff: true`, and end;
  the launcher starts the continuation when they have all finished (session
  guide). It saves a slot, and nobody runs out of time waiting.


## Writing a prompt for another session

The session you start knows only its role, the session guide, and your prompt.
Write it for a capable colleague who has none of your context (Anthropic's
prompting guide: be clear and direct; add context; a one-line role sets tone):
- the task, and why it matters for the product;
- the exact files to read and the artifact to write, by path;
- what done looks like, and the limits (time, scope, what not to change);
- nothing that would bias an independent check: an evaluator or reviewer is not
  told what was planted, what the builder thinks is fine, or what verdict you hope for.

## Waiting and handing off

- If you need other sessions' results before you can go on, don't wait in your
  session: queue your continuation (a request for your own role with
  `handoff: true`, `after_sessions: [their ids]` and a prompt that says where
  things stand, usually via a `handoff` artifact) and end. For a short wait you
  can instead check their status files in a loop.
- If you will run out of time or budget before your work is done, hand off:
  start your successor with `handoff: true` and a `handoff` artifact, then end.
- Never end without a continuation while sessions you need are still running:
  nobody else will pick up their results for you.
