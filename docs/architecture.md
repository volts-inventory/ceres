# Architecture

Ceres is a cloud-first harness in which agents, working as people in roles,
turn an idea into a working codebase. Agents do every piece of the work. Ceres
itself writes no code that builds, checks or judges the product, and ships no
defaults.

Research behind every claim here: `docs/research/reports/`.

## Principles

1. **Agents do the work.** Intake, org design, spec, design, review, tickets,
   staffing, tests, build, evaluation, integration, release, retrospective.
2. **No defaults.** No preset model per role, team shape, routing rule, retry
   count or escalation policy. Agents choose per task, by evaluating options
   (trials, their own recorded results), and record why.
3. **No custom enforcement code.** Rules that must hold even when an agent
   misbehaves are met by container mounts, credentials and the user's limits,
   applied by the launcher, which makes no decisions (`docs/enforcement.md`). See
   `docs/enforcement.md`.
4. **No agent judges its own work.** Every deciding judgment rests on something
   that ran, and comes from a different role (a different credential) than the
   one that did the work.
5. **Agents talk through artifacts, not chat.** Every handoff is a versioned
   document with a defined shape (`roles/artifacts.md`).
6. **Numbers come from the user.** Budgets, time limits, concurrency and depth
   are set per run by the user. Facts (prices, context limits) come from
   providers. Everything else is an agent's recorded decision.

## Pieces

- **Runtime.** Every agent session is a headless Claude Code run (`claude -p`)
  on the user's Max plan, in a fresh Docker container on the user's machine
  (`runtime/Dockerfile`). Agents add toolchains as images of their own.
- **Launcher** (`runtime/launcher.py`). Starts a container per session request,
  mounting only what the role declares, and holds every session to the user's
  limits. It waits out plan usage limits and resumes. It makes no decisions.
- **Run folder.** Per project: the user's `policy/`, the agents' `artifacts/`
  (every version kept in `history.git`), the product's repos in `repos/<name>.git` (as many as the agents choose), session
  `status/` and host-only `logs/`. Layout: `runtime/launcher.py`.
- **Role library** (shared by all runs). The user's seeds (`roles/`, recopied
  into `library/seed/` at every launcher start: advisor, auditor, intake,
  ledger-reviewer, librarian, main-builder, merger, panelist, releaser,
  solo-builder, steward; `process.md`, the floor; `facts.md`, model facts; plus
  `roles/artifacts.md`), current practice (`library/process/practice.md`,
  agent-owned) and roles adopted by trial (`library/roles/`). See `docs/roles.md`.
- **Records** (shared by all runs). Facts of every session, appended by the
  launcher (`records/sessions.jsonl`), and retrospectives (`records/notes/`).
  Agents cite them when choosing roles and models.
- **Timeline** (`RUN/logs/timeline.html`, per run). The launcher's view of the
  records for the user: every session with its role, model, cost, reason, what
  it wrote and its outcome. Rebuilt after each session; no session can see it.

## The team unit

The org chart is data. One recursive unit, formed by the session that starts its
lead (`new_team` in the request, `runtime/session.md`):

```yaml
name: <team>
budget_usd: <its share of the parent team's budget>
writes: [<paths within the parent's writes: artifacts/..., repos/<name>, repos/<name>/...>]
depth: <team levels it may still create below it>
```

The launcher holds every team to its limits: a session or sub-team can't spend
more than its team has left (a sub-team's whole budget is reserved in its
parent until the team is done, then only its spend counts), can't write outside
the team's paths, and can't nest deeper than the team's depth. A team may own
whole repos (only then can its merger move their main) or parts of one; branches
touching repo files outside its parts aren't kept. Sessions can read other
repos' main read-only (`read_repos`), so teams build against each other's code.
The root team `run` has the run budget, all paths and the user's `team_depth`.
Which teams exist, who leads them and how budget is split are the agents'
decisions; contracts between teams are artifacts.

## Flow

Every step is done by agents. `roles/process.md` (the user's seed) sets only the
floor every run meets: ledger, org, QA tests, build, one evaluation, merge,
acceptance, retrospective, library, release rule. How to run the steps well is
current practice, `library/process/practice.md`, which agents own: a
retrospective proposes a change from the records, the librarian adopts it on
trial, and a later librarian keeps or restores it from the runs that used it.
Practice can add to the floor, never remove from it. The user gives the idea and the limits, answers one question (approving the
ledger, and picking only the split, product-defining choices left after the
panel), and otherwise
acts only to raise a limit or use their own credentials or money. Agents make
every other decision.

| # | Step | Who (agents) | Bound by |
|---|---|---|---|
| 0 | Limits | User writes `policy/limits.yaml` | Launcher refuses requests over it |
| 1 | Intake | Intake writes the brief | Seed role |
| 2 | Clarification | Several interpreters write criteria independently; a ledger-reviewer checks the draft; three isolated panelists vote on open choices; the user approves, picking only split product-defining choices | Panelists can't see each other's votes; ledger read-only once the user approves |
| 3 | Org design | Lead designs the team from the library and records | Depth and spend limits |
| 4 | Spec and design | Optional; skipping is recorded | Write paths per role |
| 5 | Review (chosen) | Plan check before code; reviewer per change, a separate session | Reviews are its write path only |
| 6 | Tickets | Lead or architect; each mapped to criteria | Write paths per role |
| 7 | Staffing | Whoever starts a session picks role, model and budget from records and facts, and writes a `staffing` artifact | Records are launcher-written |
| 8 | Tests | QA writes tests from criteria without seeing the code; they run against a build as a job with `tests: artifacts/tests` before anyone depends on them | QA's role doesn't mount the repo |
| 9 | Test the tests (chosen) | Mutation session plants bugs in a copy | Its own clone |
| 10 | Build | The main-builder seed owns the product, continuing its own conversation each round (`continue_from`); practice splits builders only for parts that share no files. Fresh clone, own branch; runs QA's tests before ending | Builders can't write tests, criteria or verdicts; the main builder may run jobs, not start sessions |
| 11 | Evaluation | Smoke check first (chosen); the evaluator runs the app from a named commit; optionally a brief-only evaluator and a canary measure of the evaluator; checks on one commit run together. A verdict may cite a job on that exact commit instead of rerunning a suite | Command records and job status show what really ran |
| 12 | Steward | The launcher wakes the steward seed (after the first build, then when it asks); it decides continue, merge what passes, redesign the stuck part, or cut scope, and the lead follows it or records why not. A `progress` report per cycle is optional; leads queue their continuation with `after_sessions` | The lead neither starts nor prompts the steward |
| 13 | Merge | A `repo-main` role merges only verdict-passing commits (a verdict citing a job counts if the job ran that commit) | Launcher moves main only for that role, fast-forward |
| 14 | Done | Acceptance (built nothing) decides from the ledger and whatever checks ran, naming any skipped, checking verdict claims against command records and job status | |
| 15 | Release | Only if limits say `release: github` (with `none` it is skipped): the releaser seed names a GitHub repo for each repo's accepted main; the launcher creates them (private) and pushes | GitHub token never in a session; only main, only a repo this run created |
| 16 | Retrospective | Writes `records/notes/` (notes and outcomes) and role and process proposals | |
| 17 | Library | Librarian trials role and practice proposals and adopts what holds | Only seed roles write `library/roles/` and `library/process/` |

Across steps: `continue_from` resumes a finished session's conversation (same
role and team), so one builder keeps what it knew. `consult` with the advisor
seed reopens a read-only copy of a finished session's conversation to answer a
question (`advice`). A job (a role with the `run a job` tool, or one that starts
sessions) runs a command on a clone with no network and no model; its status
names the exact commit. A solo-builder seed may build the same ledger alone, in
its own repo, as a baseline for what the team process adds.

## Learning

Per-run team designs and run-local roles are free. A role change is adopted only
after the librarian (not its author) trials the proposed and current versions on
the same held-out task, on the same model, and compares what ran. A practice
change (a `process-proposal` backed by records) is adopted on trial; a later
librarian keeps it or restores the previous version from the records of runs on
it. Each version is kept in `history/` so it can be rolled back. Skills written once from memory don't help; skills refined
against an independent check do (research report 2, Q3).

## Phases

1. **Cloud.** Any cloud model, any vendor, until the feasibility bar in
   `docs/roadmap.md` is met.
2. **Hybrid.** Local models join the catalog as more options. They are chosen
   only where their own recorded results hold up. No new code.
