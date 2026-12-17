# The process every run follows: the floor

Owned by the user. Every role in a run follows it. It sets only what every run
must do, whatever the product; how to do it well is current practice,
`library/process/practice.md`, which agents improve by trial (below). Agents
choose who does each step, with which model, and record why (a `staffing`
artifact per session), and decide everything the user left open.

## The floor

A run is not done until each of these has happened, each by a session separate
from the one whose work it checks. The lead doesn't end without a continuation
until every step has run.

1. **Ledger.** Interpreters independent of each other turn the idea into
   criteria with examples; open choices are settled by agents (practice says
   how); the user approves once, picking only what agents leave to them. Intake
   then writes the final ledger (`artifacts/criteria-ledger-final/`, picks
   applied) once; every later step works from it. In a change run (the run
   started from existing code: `/ceres/status/sources.json`), the ledger also
   says what must keep working: every earlier criterion
   (`artifacts/earlier/`) the change doesn't alter, and the product's existing
   tests. Those are criteria like any other, evaluated and accepted the same way.
2. **Org.** The lead writes an `org` artifact: repos, teams, roles, budgets, which
   checks this product gets, and why.
3. **Tests from criteria.** QA writes tests from the ledger without reading the code:
   a focused set, each criterion's examples and limits, not every variation. Before a
   builder or a gate depends on them, they run against a build (a job with
   `tests: artifacts/tests` on the build's commit); QA reads that result, fixes its
   own faults, and hands over only tests that have run. A test that has never run is
   a draft.
4. **Build.** Builders work in `/ceres/repo` (a fresh clone of the repo and ref
   their request names) and commit. Builders never write tests, criteria,
   verdicts or reviews.
5. **Evaluate.** At least one evaluator that built nothing installs and runs the
   product from a named commit and writes a `verdict` per criterion with the
   commands run and their output. For a suite already run on that exact commit
   by a launcher job, the verdict may cite the job (`status/<job>.json`, its
   `commit`, `exit_code` and `output`) instead of running it again.
6. **Merge.** A merger session (`library/seed/merger.yaml`) moves main, only to a
   commit with a passing verdict.
7. **Acceptance.** A session that built nothing decides done from the ledger and
   the evidence, says what each piece proves and which checks were skipped, and
   checks every command a verdict claims against
   `/ceres/status/<session>.commands.jsonl` (or, for a cited job, its status
   file and commit); a claim with no matching record counts as not run.
8. **Retrospective.** A session writes `/ceres/records/notes/<run>.md` (cost and
   time per accepted criterion by role and model, what worked, escapes, why the
   run stopped, each trial's result) and `/ceres/records/notes/<run>.outcomes.jsonl`,
   one line per session:
   `{"run", "session", "task_type", "outcome": "held"|"rework"|"failed", "cause", "evidence"}`
   (`cause` for rework or failed: `"worker"`, `"prompt"`, `"criteria"` or
   `"harness"`; read the request before blaming the worker). It writes a
   `role-proposal` for each run-local role worth keeping, and a
   `process-proposal` for each change to practice the run's evidence supports.
9. **Library.** A librarian session (`library/seed/librarian.yaml`) trials role
   and process proposals.
10. **Release.** If `policy/limits.yaml` says `release: none`, skip it. Otherwise,
    once acceptance says done, a releaser (`library/seed/releaser.yaml`) names
    each repo; with `release: github` the launcher creates them on GitHub,
    private, and pushes main; with `release: update` it pushes each repo's main
    back to the GitHub repo and branch it came from, as a fast-forward only.

## How practice changes

Practice (`library/process/practice.md`) is agents' to improve, never by
assertion: a `process-proposal` names the change, the evidence from records that
motivates it, and what should improve (time, cost, escapes, criteria held). The
librarian adopts it as the next version, marked on trial with the run it starts
from, and moves the old version to `library/process/history/`. A later librarian,
once records cover enough runs on it, compares them with runs on the previous
version and keeps it or restores the previous one, recording the evidence. Nothing
in practice can remove a floor step.

## Choosing models and budgets

Before choosing, read `/ceres/records/table.md` (sessions, cost and outcomes by
task type and model), `/ceres/library/seed/facts.md` (models, prices, limits)
and `/ceres/records/notes/`. Cite what you relied on. Give every request a
`task_type` (a short label for the kind of work, reusing labels already in the
table where they fit). Size budgets from the table's `Budget used` column, not
from a guess: an unspent session budget returns when it ends, but while it runs
it holds budget that other work can't use. To check something with no network
(does the product run offline?), use a job (session guide).

When the records don't settle the choice for a task type (few sessions, close
results, nothing rated), decide whether to explore: send one piece of that work
to another model on purpose, with `trial: true` and `compares:` naming what it is
compared against, and say why in the reason. A trial is a recorded experiment,
not a new default. Each team's remaining budget is in
`/ceres/status/teams.json` (`left_usd`); plan so the product is in a working,
evaluated state before it runs out.
