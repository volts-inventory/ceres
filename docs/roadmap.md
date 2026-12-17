# Plan

One milestone at a time, in order. Each ends with a test or run that proves it,
and the docs updated. Nothing outside the current milestone without the user's OK.

## M0: Foundation (done, 2026-11-17)

Launcher and image; seeds (intake, librarian, auditor, merger, process); shared
library and records; git repo per project; artifact history; agent-chosen
toolchains; plan-limit waits; the team unit. Proven by: the habit-tracker run
(`docs/runs.md`), audit-1 and hand tests of every launcher rule.

## M1: Close the safety gaps (done, 2026-11-17)

- Done: network allowlist (internal network + per-run proxy); staffing reasons
  (required `reason`, kept in records).
- Audit-2: the auditor attacks every rule, including network and teams; I check
  its report by hand.

Done when: audit-2's findings are fixed and verified by hand.

## M2: One full run through the whole process (done, 2026-11-17: split-cli-1)

A new small idea, run with no help from me beyond what the user would do. Every
step in `roles/process.md` must happen, from the ledger to the librarian.

Done when: every step left its artifact; the mutation and canary reports exist;
the retrospective wrote records; the librarian trialled the proposals; the user
tried the app. Fix only what the run exposes in the harness, never the app.

## M3: Model selection that learns (done, 2026-11-17: gear-api-1 trials)

Agents already choose models with a recorded reason, from `facts.md` and
`records/sessions.jsonl`. What's missing, per the research:
- Outcomes in the records: link each session to whether its work held up (its
  ticket's verdict, review findings, escapes), so records show quality as well
  as cost.
- A task-type view: task type x model -> cost per accepted ticket, success rate,
  sample size, built from the records for whoever is choosing.
- Deliberate exploration: when records for a task type are thin or close, try
  another model on purpose and record it as a trial, not a default.
- Measurement: cost per accepted criterion by model, and how far choices fall
  short of the best model in hindsight.

Built: `task_type`/`trial`/`compares` on requests; retrospectives write
`records/notes/<run>.outcomes.jsonl`; the launcher builds `records/table.md`;
split-cli-1's outcomes are backfilled. Labels from past runs are inconsistent
(e.g. builder vs build-product); the process now asks agents to reuse labels.

Done when: across M2 and the next run, staffing reasons cite outcome records by
task type, at least one deliberate trial ran and was recorded, and the
retrospective reports the measurements above.

## M4: Shipping (done, 2026-11-17: github.com/volts-inventory/split-cli, private)

- Push: a releaser seed names the repo; the launcher (holding the token) creates
  it private and pushes the accepted main. No user step.

Done when: an accepted run's main is on GitHub, pushed by the harness.

## M5: Range (phase 1 feasibility; ran)

Status: gear-api-1, club-web-1, tinylang-1 and sensor-1 ran, all accepted
(`docs/runs.md`); the user has not yet recorded the bar below as met.

Run the other test ideas: an API with storage, a web app with sign-up, and one
bigger or non-web project that needs sub-teams.

Done when the feasibility bar holds across them:
1. Working: an independent evaluator, plus the user trying the app, confirms every
   approved criterion.
2. Trustworthy checks: planted defects are caught (canary reports) and planted
   bugs fail the tests (mutation reports).
3. Affordable: cost per accepted criterion and wall time are recorded, and the
   user judges them acceptable. No target is preset.

Measure every run: cost and time per accepted criterion by step and role; escapes
(bugs the user finds that every check missed); evaluator recall; mutation catch
rate; loops and stalls; why the run stopped.

## M6: Scale (done, 2026-12-03)

Status: done. tactics-1 (five parts on one protocol) was accepted for $48.02; its lead recorded the org with reasons (one repo, no sub-teams because a sub-team's held budget would lock fix money, contract-first parallel builders) and the retrospective put cost per stage, $0.53 per row and the models against the cheapest that held (`docs/runs.md`). The rules held in audit-3 and audit-4. Not yet shown: a run that actually forms sub-teams; no product so far has needed one.

Make the company-scope pieces work before adding other models.
- Built: several repos per run (`repos/<name>.git`, created by the first team
  allowed to write one; teams own whole repos or parts; `read_repos` to build
  against another team's main; release pushes each repo); a done sub-team's
  unspent budget returns to its parent; `Budget used` in `records/table.md` so
  agents size budgets from records; jobs (a command, no model, `--network none`)
  for offline checks, with `tests:` mounts and the exact `commit` they ran on;
  a per-run timeline page (`logs/timeline.html`) so the user sees every agent,
  model, reason, decision and outcome in one place; the steward seed, woken by
  the launcher; `continue_from` (one builder across rounds); `consult` (the
  advisor seed); per-call cost for resumed conversations; practice versions
  adopted on trial and kept or restored by the librarian.
- Seen so far: tinylang-1 and sensor-1 leads each chose one repo and one team,
  with recorded reasons (one shared parser; one command must start both parts;
  runs this size cost $6-9). That is the agents' call, not a gap: no org shape
  is required.
- Status: the multiplayer game (arena) ran: arena-3 to arena-8 (and arena-11, a change run) were accepted; audit-3
  held 13 of 14 rules. The toolchain-build network question is settled (`docs/decisions.md`, 2026-11-20). audit-4
  (2026-12-01) probed the rest (the session_minutes kill, the merger's path, consult and continue_from cost): all held,
  one small `tests:` deviation fixed. Every lead so far chose one team and one repo, so the split itself is untested;
  the last M6 run is a product of five separate parts.
- To prove: a product big enough that splitting could pay (several substantial
  parts, 60+ criteria), e.g. a multiplayer game: server, browser client, level
  editor. Then audit-3 on the new rules.

Done when: that run is accepted; whatever org its lead chose is recorded with
reasons, and the retrospective says what it cost versus the alternative; the new
rules (repos, budget return, jobs, handoff depth, waiting for the user, release
switch, commit name, plan-limit pauses) held in the run or in audit-3, with
audit-3's findings fixed.

## M7: Change an existing product (done, 2026-11-20)

Status: done, 2026-11-20 (`docs/runs.md`, M7 proof runs): recipes-2 added a feature, arena-11 changed scoring and
bytes-1 changed bytes.js, all accepted with the earlier criteria and the original tests still passing. Built:
`launcher.py start --from` (earlier run, GitHub repo or folder), the earlier run's promises read-only in
`artifacts/earlier/`, intake seed v9, `release: update`, and "Start from" in the control room.

Runs so far start from an empty repo. Most real work changes something that
exists: add a feature, fix a bug, change behaviour, across one or more repos.
- Start a run from existing code: the user names the source (a repo or run this
  machine has, or one of their GitHub repos); the launcher copies it into the
  run's `repos/` as-is. If Ceres built it, the earlier run's approved ledger
  and decisions come along read-only, so agents know what was promised before.
- The idea is a change request. Intake and interpreters read the current product
  (and its earlier ledger) to write the change as criteria, including what must
  keep working. The rest of the process is unchanged: QA, build, review, checks,
  merge, acceptance.
- Shipping updates the product's existing repo only if the user's limits say so
  (a fast-forward push to a repo the user names), never a force push.

Done when: two runs change products from earlier runs (one adds a feature, one
changes existing behaviour), each accepted with every earlier criterion still
holding, plus one run on code Ceres didn't build.

## M8: Enterprise apps (dropped, 2026-12-01)

Dropped by the user: "enterprise" meant enterprise grade, not apps that serve enterprises. Its runs (teams-1,
teams-2) stay in `docs/runs.md`; the quality bar moved to M10. teams-3 (a database-exposure fix) was dropped unfinished.

## M9: Beyond Claude (phase 2, hybrid) (done for local models, 2026-12-03)

Done: local models are options agents may choose (`local:<name>`, Ollama on the Mac), trialled in
notes-local-1 against cloud models and recorded (short bounded tasks hold, ~80x slower; long reading and
code work fails or stalls); in bank-local-1 the agents' retrospective recorded from those records why no
session should use one. Open: other vendors (OpenAI, Google, ...) need the user's API keys; they wait for
the user at M10. The Ollama context per model is the user's setting.

Other vendors' and local models as options agents may choose, through the same
roles and launcher. Agents trial them and use them only where their records hold
up. No code to make up for weaker models.

Status (2026-12-02, handed to me by the user through M9): local models work. A model written as
`local:<name>` runs its session on the user's Mac through Ollama, via a one-address relay in the run's
proxy; the facts list the two Qwen 27B models with measured speed and the 32K served context. Other
vendors (OpenAI, Google, ...) need the user's API keys and a translating gateway; they wait for the
user at M10's hand-back.

Done when: in runs whose limits offer local models, agents trial them on tasks of their choosing
against cloud models, record the results in `records/`, and the records say where (if anywhere) a
local model held up; at least one later session picks a local model because of those records, or
the agents record why none qualifies.

## M10: Enterprise grade (the user's ask, 2026-12-01; last before full company scope) (closed 2026-12-11)

Whatever the product, it ships to the standard a serious company would put its name on: secure by default (nothing
open to the network, no fixed secrets, inputs checked, access enforced), reliable (errors, bad input, restarts),
polished (a real design, phone and desktop, accessible), maintainable (clean code, real tests, docs a new developer can
pick up) and operable (clear setup, config, and a way to see what it is doing). Agents set and judge the bar through
their practice and the seeds; no checks in code. teams-2's exposed database is the kind of miss this targets.

Status (2026-12-09, $218.97 spent: $200 plus game-5's $25 the user added): two of three products meet the bar in their outside reviews.
- Web app (home-1 to home-4, $71.99): meets it.
- Command-line tool (dupes-1, dupes-2, $39.63): meets it.
- Game (game-1 to game-5, $107.35): falls short. The engineering is close, but dailies are trivial and the hard levels
  repeat one idea. game-5 added a blind playtest gate that caught this, but its new levels and dailies failed it too.
- Closed by the user (2026-12-11): the products were tests of Ceres, not wanted for themselves, so no game-6.
  Finding: Ceres reaches enterprise-grade engineering and can now judge creative quality (a blind playtest gate),
  but can't yet produce good creative design. The apps stay in `data/apps/` to try. The launcher flaws it exposed were fixed on
  2026-12-11 (`docs/decisions.md`).


Proven by: several different products (e.g. an app, a game, a CLI), each judged against that bar by an independent
reviewer agent outside the run, and tried by the user; each holds up.

## M11: More useful than Claude Code alone (the user's ask, 2026-12-17; next when the project resumes)

Ceres won't beat a person steering Claude Code in real time. It should win when the person can't or won't sit there:
the same quality for a fraction of their time. The user's effort moves to the start and stays small: the idea, a few
minutes approving the vision, one or two "try it now" checks, then a finished product.

What changes:
- **See the vision before the build.** The user approves something concrete, not only a requirements list: screens or a
  clickable mockup for an app, sample levels for a game, sample output for a tool. How to make it is the agents'
  choice; the idea asks for it, and the floor in `roles/process.md` changes only with the user's OK.
- **Try it mid-run.** When a run has a working build it can ask the user to try it: the launcher serves that build on
  the user's own network only (LAN and Tailscale, like the control room), and the question shows in the control room
  with a link. No phone alerts (the user's choice, 2026-12-15). The launcher change needs the user's OK when built.

Automate as much of the user as possible (the user's ask, 2026-12-17). What stays theirs: the idea, a glance at the
vision, and one "does this feel right?" check. Everything else:
1. **Routine answers.** A delegation setting in the user's limits, e.g. "approve with the panel majority unless a
   choice is split on product feel"; the launcher answers by it and asks the user only otherwise. (Launcher change.)
2. **Budget top-ups.** A reserve the user sets, e.g. "up to $10 more per run"; raises within it need no ask.
   (Launcher change; a user limit, not a default.)
3. **The outside review.** An independent reviewer every run ends with, told nothing of the run's own verdicts.
   (New seed role.)
4. **Restarts.** The launcher requeues a lead that ends with budget left and the work unfinished. (Launcher change.)
5. **Housekeeping.** At run end the launcher records the run, places the finished app in `<data>/apps/`, and refreshes
   `learned/`. (Launcher change.)
6. **Pre-screened builds.** Agent playtesters and testers try a build before the user gets a "try it now" link.
7. **Pre-screened vision.** Agents critique the mockup or samples against the idea before the user sees it.

Items 6 and 7 are the agents' call: the idea asks for them. Items 1, 2, 4 and 5 and the seed role in item 3 each need
the user's OK when built, with tests.

Proven by: the same ideas (at least a web app and one other kind) built twice, once by Ceres and once by the user
with Claude Code for a fixed time (e.g. two hours). The same outside reviewer, told nothing of which is which,
judges both against the M10 bar. Recorded for each: the review result, the cost, and the user's own minutes, which
the automation above should keep to minutes per project. Ceres
passes if it matches or beats the review result with a fraction of the user's time. If it doesn't, the records say
where it falls short.

## Later: full company scope

New kinds of work (SaaS, games, firmware, security, infrastructure, data), with no
packs written ahead: agents write the roles each run needs, as they already do (16 run-local
roles so far, e.g. tactics-1's contract-writer), and adopt the ones that hold across runs
through trials. Deeper teams only when records
show quality holds at the extra depth. Sessions on more than one machine, if
one Mac's concurrency becomes the limit.
