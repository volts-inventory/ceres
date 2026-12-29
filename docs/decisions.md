# Decisions

Newest last. Each entry: date, decision, why.

## Open (decide with the user before building)

Nothing open.

## Made

- **2026-11-16: Start from scratch.** The previous attempt lives on `main` (it was
  in `reference/` on this branch until 2026-11-17); borrow concepts cautiously,
  never treat it as the spec.
- **2026-11-16: Purely agentic.** Agents do all the work, including validation.
  No code writes or judges the product. The old approach (hand-written gates,
  probes, plan repairs) is out.
- **2026-11-16: No defaults.** No preset models, team shapes, routing or
  escalation rules. Agents evaluate and choose, and record why.
- **2026-11-16: Cloud first, hybrid later.** Hybrid adds local models as options
  agents may choose; it adds no code.
- **2026-11-16: Any vendor.** Models from any provider, chosen per task by agents.
- **2026-11-16: Org chart is data.** One recursive team unit, expandable by
  declaration; leads may hire within budgets; the user sets the depth limit.
- **2026-11-16: No custom enforcement code.** Rules that must hold are met by
  platform configuration (`docs/enforcement.md`).
- **2026-11-16: Independence over trust.** No agent judges its own work;
  judgments rest on executed evidence from a different role.

- **2026-11-17: Runtime is `claude -p`.** Every agent session is a headless
  Claude Code run (`claude -p`) on the user's Max plan. Phase 1 is Claude models
  only, chosen per session with `--model`.
- **2026-11-17: Sandbox is Docker on the user's Mac.** Each role session runs in
  its own container, holding only that role's credentials and mounts. (Docker is
  not installed yet.)
- **2026-11-17: Git host is GitHub.**
- **2026-11-17: Limits come from the Max plan.** The plan's usage windows are
  shared with all of the user's Claude use, so they are the hard ceiling, not a
  per-run or per-team cap. Per session, `claude -p --max-budget-usd` stops a
  session at a dollar-equivalent amount the user sets.
- **2026-11-17: Phase 1 test ideas:** a small CLI, an API with storage, a web app
  with sign-up, and one bigger or non-web project.
- **2026-11-17: Agents orchestrate agents.** The intake agent starts other
  sessions itself; a launcher is added only if that blocks.

- **2026-11-17: One fresh container per session.** Every role session gets a new
  Docker container, discarded afterwards, mounting only that role's paths and
  holding only that role's credentials. Concurrency is a user-set limit.
- **2026-11-17: Seed role, option A.** The user owns one intake role describing
  only the process (read the idea and limits, ask questions, design the team,
  start it). It names no models, team shapes or numbers. Agents may propose
  changes through a trial; the user approves.

- **2026-11-17: Runs on macOS and Linux.** Standard Docker only: OrbStack on the
  user's Mac, Docker Engine on Linux. No host-specific features.

- **2026-11-17: One GitHub token, used only to push.** The user gives Ceres a
  single GitHub token. GitHub hosts the code and nothing else: no apps, branch
  protection or checks. All enforcement is local, through container mounts and
  which container holds the token (`docs/enforcement.md`).

- **2026-11-17: Tokens live in files outside the repo.** `~/Projects/Ceres/data/config/claude-token`
  and `~/Projects/Ceres/data/config/github-token`, mode 600. Each container receives only the
  tokens its role needs; the GitHub token goes only to the container that pushes.

- **2026-11-17: Setup done.** OrbStack (Docker 29.8.2) on the user's Mac; both
  token files in place. A container gets the Claude token as
  `CLAUDE_CODE_OAUTH_TOKEN` (confirmed headless in `runtime/Dockerfile`'s image).
  The GitHub token is a classic token, so it reaches every repo the user can.
  The user chose to keep it; it still goes only to the pushing container.

- **2026-11-17: A thin host launcher starts containers.** An agent holding the
  Docker socket would control the host and void the mounts, so agents write
  session requests and `runtime/launcher.py` starts them. It mounts exactly the
  role's declared paths and applies fixed rules no request can change: `policy/`,
  `status/` and `library/` read-only; `logs/` never mounted; the criteria ledger
  read-only once approved; requests over `policy/limits.yaml` refused. It makes no
  choices. The user picks the seed intake session's model and budget.

- **2026-11-17: Agents decide whatever the user didn't specify.** Intake no longer
  asks the user about disagreements on unspecified points; it decides, records
  the options and why, and marks those criteria in the ledger. The user is asked
  only when the idea contradicts itself or can't be built, and still approves the
  ledger. (Seed role v2.)

- **2026-11-17: Agents choose their toolchains.** The base image holds only
  Claude Code. Agents write `artifacts/toolchain/<name>/Dockerfile` (FROM the base
  image); a request names it and the launcher builds and caches it. Found in the
  first run: with no Python, nothing could be run or tested.
- **2026-11-17: Every agent decides what the user left open**, not only intake
  (session guide). Agents ask the user only for contradictions, scope changes,
  limits or gated actions.

- **2026-11-17: Shared library and records.** The folder holding the runs also
  holds `library/` (`seed/`: the user's roles, synced from this repo's `roles/`;
  `roles/`: roles adopted by trial) and `records/` (`sessions.jsonl`: facts the
  launcher appends per session; `notes/`: retrospectives). Agents read both when
  choosing.
- **2026-11-17: Each project is a git repo.** `repo.git` per run. A session whose
  role declares `repo` gets a fresh clone of the ref it asks for; its branches are
  kept as `<session>/<branch>`. Only a `repo-main` role moves main, fast-forward
  only. All git runs in containers. Pushing to GitHub is not wired yet.
- **2026-11-17: The process is required, and the user's.** `roles/process.md` lists
  the steps every run must have (tests from criteria, review, mutation, evaluator,
  saboteur, progress, acceptance, retrospective, library trial). Agents choose who
  and how; skipping a required step means the run isn't done.
- **2026-11-17: Three more seeds, owned by the user.** `librarian` (the only role
  that can write `library/roles/`, by trial), `auditor` (attacks the enforcement
  rules) and `process.md`.

- **2026-11-17: Runs wait out the Max plan's limits.** When a session stops on the
  plan's usage limit, the launcher pauses the run until the reset time Claude
  reports (or retries every 10 minutes if none is given), then resumes each
  interrupted session in the same conversation (`--resume`, with its home folder
  kept in `homes/`), with only its unspent budget. Its status reads
  `waiting-limit` meanwhile. Your Mac is enough: sessions mostly wait on the model.

- **2026-11-17: Every artifact version is kept.** The launcher commits the run's
  `artifacts/` to `history.git` (never mounted) after every session.

- **2026-11-17: Audit-1 and fixes.** The auditor ($2.13) reported every rule held.
  Checking its work found two gaps it missed: any run-local role could declare
  `repo-main` and move main, and the time limit was untested. Now only library
  roles may move main (a `merger` seed was added), killed sessions are marked as
  such, and a session whose cost is unknown counts its whole budget as spent.

- **2026-11-17: The team unit is held by the launcher.** A request may form a
  sub-team (`new_team`: name, budget, write paths, depth); its lead and everything
  it starts belong to it. The launcher refuses overspending, paths outside the
  team, and nesting past depth, and drops branches touching repo files outside the
  team's paths. New required limit: `team_depth`. Forming teams and splitting
  budgets stay the agents' decisions.

- **2026-11-17: Least interaction: agents decide everything.** The user gives the
  idea and limits. A `ledger-reviewer` seed approves the ledger (only it can write
  `artifacts/ledger-approval/`, which freezes the ledger); agents resolve
  contradictions and scope themselves. The user is reached only to raise a limit
  or act with their own credentials or money. Intake v4. Claude works through the
  plan and reports at milestone ends.

- **2026-11-17: Network is an allowlist the user sets.** Required `network` key in
  `limits.yaml`. Sessions run on an internal network; a per-run tinyproxy passes
  only those domains. No separate staffing check: the required request `reason`
  already records why, in the launcher-written records.

- **2026-11-17: The user approves the ledger, per the research.** Reverses the
  agent-approval part of the previous entry. The research's strongest evidence
  (ClarifyGPT, TiCoder) is that users choosing between examples where independent
  interpreters disagree stops shared misreadings. Intake v5 asks one batched
  question: the draft ledger, a choice with examples per disagreement, approve.
  Only `policy/approvals/` freezes the ledger. Everything else stays agent-decided.

- **2026-11-17: Launcher rules have attack tests.** `runtime/test_launcher.py`, run on
  every launcher change (per the research: each invariant paired with an
  adversarial test). The draft ledger is writable only by seed roles.

- **2026-11-17: The rest of the research, in.** A brief-only evaluator (process
  step 7); the launcher records every command a session ran
  (`status/<session>.commands.jsonl`) and acceptance checks verdicts against it;
  each team's `left_usd` is visible in `status/teams.json`; `roles/facts.md`
  holds model facts, since sessions can't browse provider docs.

- **2026-11-17: Model selection learns from outcomes.** Requests carry `task_type`
  (and `trial`/`compares` for deliberate experiments); retrospectives judge each
  session held/rework/failed with evidence; the launcher counts facts and
  outcomes into `records/table.md` by task type and model. The launcher only
  counts; agents choose, explore when records don't settle it, and say why.

- **2026-11-17: Shipping is autonomous; the launcher holds the GitHub token.**
  Supersedes "the GitHub token goes only to the container that pushes": no agent
  container gets it. A releaser seed writes `artifacts/release/release.yaml` (repo
  name, main's commit); after it ends the launcher creates the repo on the user's
  account, always private, and pushes main. It refuses any other commit, any repo
  it didn't create for this run, and bad names. First release: split-cli.

- **2026-11-17: A panel votes before the user is asked.** Three isolated panelist
  sessions on different models vote on every open ledger choice; the majority
  decides. The user approves once and picks only choices the panel marked
  product-defining and didn't agree on. Keeps the research's user check where
  shared misreadings matter (models' errors correlate), drops it for conventions.
  Intake v6; `isolated` roles get no `status/` mount.

- **2026-11-17: Scale before hybrid.** The user asked to get the company-scope
  pieces working instead of moving to hybrid: M6 is now Scale, hybrid is M7.
  Built as fixed launcher rules, no defaults: any number of repos per run, owned
  by teams; a done sub-team's unspent budget returns; budget-used in the records
  table (a fact); network-less jobs for offline checks. How many repos, which
  teams and budgets stay the agents' choice.
- **2026-11-18: Past builders as advisors (the user's idea).** A request with
  `consult: <session>` and the `advisor` seed reopens a forked copy of that
  finished session's conversation (`--resume --fork-session`), read-only, to
  answer a question from what it knew, checked against the current code; the
  answer is an `advice` artifact. When to consult is practice (filed as a
  proposal to arena-2's librarian). Keeps the why that handoff notes lose, for
  seams between parts and changes of owner.
- **2026-11-18: One main builder, independent checks (the user's direction).**
  arena-1's comparison: the solo session built the game in 21 min for $3.88 with
  cleaner code (blind review 6.5 vs the team's 7.5 overall; structure 8 vs 7,
  robustness 5 vs 8, tests 6 vs 8; solo had a one-request server crash). Practice
  v3 (on top of sensor-1's librarian-adopted v2): one `main-builder` seed owns the
  product across rounds; each fix round continues its conversation
  (`continue_from`, a launcher rule: same role and team, the earlier session's
  home and conversation resumed); QA tests, evaluator, brief-only evaluator,
  reviewer for untrusted input, and acceptance stay independent. Splitting is for
  large parts that share no files, with a reason. arena-1 was stopped by the user
  at $27.02 before its merge.
- **2026-11-17: A steward decides pivots; the user sets the time.** The user:
  "an hour plus is not acceptable", and an agent should check it; then the user
  asked that the steward decide on its own whether the run is stalled, on a model
  as capable as the run's best. No user number: the launcher keeps facts in
  `status/run.json` (spend, time, builds, since main moved) and wakes the steward
  seed after the first build, then when the steward's own decision asks
  (`steward-next.yaml`: after builds, spend or minutes), else after the next
  build. It runs on the run's most capable model by `facts.md` price, with that
  model's latest session budget. It is independent of the lead, judges progress,
  and decides continue, merge and ticket, redesign or cut scope; the lead follows
  it or records why not. The budget is the only ceiling.
- **2026-11-17: Intake's shape and the guide's advice are practice.** Intake v8
  keeps only its job (brief, criteria by independent interpreters, one question,
  final ledger, start the lead); how many interpreters, the reviewer and the panel
  moved to practice v1. The session guide keeps facts and rules; how to write
  prompts, wait and hand off moved to practice. Fixed: the launcher, facts, the
  user's inputs, and the guarding cores of merger, releaser and librarian.
- **2026-11-17: Practice is agent-owned; the seed is the floor.** The user: "it
  should all be agentically generated." `roles/process.md` keeps only what every
  run must do; how to do it well moved to `library/process/practice.md`, changed
  only by a `process-proposal` the librarian adopts on trial and later keeps or
  restores from records. Its v1 is the practice below, written by Claude and
  marked unproven, on trial from arena-1. Claude no longer edits practice from
  what it sees in runs; it fixes only the launcher and seeds when they break.
- **2026-11-17: A leaner, faster process (process.md v2, user's OK).** Floor
  steps always run (ledger, org, QA tests, build, one evaluation, merge,
  acceptance, retrospective, library); plan check, smoke check, review, mutation,
  brief-only evaluation, canary and progress are the lead's choice per product,
  recorded and judged in the records. A finding blocks a merge only if it names
  a ledger criterion and a failing reproduction. Builders run the frozen tests
  before ending; QA dry-runs its tests. Checks on one commit run together and one
  builder gets all blocking findings. Leads don't wait in a session: a request
  with `after_sessions` (launcher rule) starts their continuation when the
  sessions they need have ended. sensor-1 showed the cost of the old way: six
  fix cycles, one for a finding no criterion required.
- **2026-11-17: A solo baseline in arena-1.** The research found no token-matched
  single-agent vs multi-agent comparison at repo scale. In arena-1 one
  `solo-builder` session (seed role) builds the product alone from the same final
  ledger, in its own repo; the same independent evaluation judges both. If solo
  holds up, the process should scale with the product (agents choose how many
  steps a product needs from records) instead of `process.md` requiring all 14.
- **2026-11-17: Changing existing products is M7, before hybrid (M8).** The
  user asked to add to and modify existing projects. Runs can start from existing
  code (copied into `repos/`), carry an earlier run's ledger read-only, and ship
  as a fast-forward to a repo the user names. Not built yet.
- **2026-11-17: Plan limits from the plan's own report.** Claude Code's
  `rate_limit_event` gives each usage window's status, use and reset time. The
  launcher reads it from running sessions: a window no longer allowed pauses new
  starts until its exact reset; paused sessions resume after it. Error-text
  parsing stays only as a fallback. The report goes to `status/plan.json` and the
  dashboard. No threshold is preset for stopping early.
- **2026-11-17: Prompt writers get track records.** Outcomes carry a `cause`
  (worker, prompt, criteria, harness); session facts record the parent; the
  records table shows how each kind of session's prompts turned out. The session
  guide says how to write a prompt for another session (Anthropic's prompting
  guide; no prompt reviewer is imposed). lang-1: a lead's prompt leaked the planted
  defects to an evaluator and voided a canary.
- **2026-11-17: Commits carry the user's name.** `commit_author` is a required
  key in `policy/limits.yaml`; every session commits as it, and Claude Code's
  co-author line is turned off in each session's settings. Which session made a
  commit stays visible locally in its branch name (`<session>/<branch>`).
- **2026-11-17: Requests can wait for the user.** `after: policy/approvals/<file>`
  holds a request until the user writes that file; the launcher stays up while
  one waits. The asking session queues its own continuation (intake v7), so the
  step after the user's answer needs no one to restart anything.
- **2026-11-17: Handoffs keep depth.** A running session may start one successor
  with `handoff: true`; it gets the parent's depth and team. lang-1 ran five
  leads in a chain and its librarian then had no depth left to start trials.
- **2026-11-17: Librarian v2 reads all artifacts and repos.** lang-1's librarian
  could judge trials only from final messages; it also marked adopted roles
  `owner: user` (relabelled `librarian`; no rights depend on the field).
- **2026-11-17: Shipping is a per-run switch.** `release: github | none` is a
  required key in `policy/limits.yaml` (no default). With `none` the launcher
  pushes nothing and the process skips the release step; the user's test runs
  use `none`.
- **2026-11-17: One page per run for the user.** The launcher writes
  `logs/timeline.html` from status, records and history: each session's role,
  model, budget, cost, reason, artifacts written, final message and outcome.
  A view only; in `logs/` so agents can't read or shape it. `control-room/dashboard.py`
  serves every run's timeline, rebuilt per visit, read-only, on an address the
  user gives (the Mac's Tailscale IP, so only the user's devices reach it).

- **2026-11-18: QA's tests run before anyone depends on them.** In tinylang,
  sensor, arena-3 and arena-4, QA's blind tests arrived wrong (maps the ledger
  forbids, flaky helpers, never-run files) and drove most rounds after the product
  was ready; reviewers and evaluators found the real bugs. The user chose to keep
  QA independent (lasting tests for M7 changes and for parts at scale) over
  dropping it. Floor step 3 now says: a focused set per criterion; it runs against
  a build first, through a job with `tests: artifacts/tests` (mounted read-only,
  the requester's role must read it); QA fixes its own faults from that result and
  hands over only tests that ran. QA still never reads code; the job's command is
  the requester's, its output is test output.

- **2026-11-18: Waste sweep fixes (user: "Approval all").** (1) Cost: a resumed
  conversation's `total_cost_usd` is cumulative; the launcher charges each call its
  `model_usage_since_last_result`, and past records were corrected from the logs.
  (2) Tool `run a job`: a role with it requests jobs only (main-builder v2 has it;
  QA may adopt it by trial). (3) Read-mode repos are throwaway writable clones,
  never collected. (4) Jobs record the exact `commit`; a verdict may cite a job on
  that commit (floor steps 5 and 7, merger v3). (5) main-builder v2 reads
  `artifacts/contract` and `artifacts/change-request`. Practice is not edited:
  `records/notes/cost-correction-2026-11-18.md` tells the next librarian.

### 2026-11-19: ledger-reviewer v3 reads practice
Practice v10 (`abuse-rows-up-front`, adopted by lib-2 on arena-7) has intake add abuse rows to the ledger.
The ledger-reviewer seed checked only "traces to the idea or a decision", so it could flag those rows. lib-2
recommended a seed fix, and the user's "Redo arena" asked for the next run on it. v3 lets a criterion trace to
rows practice requires. This is a seed fix, not enforcement.

### 2026-11-19: merger v4 reads decisions and the final ledger
- In arena-8, merge-1 could not see the lead decision it was asked to apply ("artifacts/decision does not exist in my
  session"). It also read only the draft ledger, not the final one.
- v4 adds `artifacts/decision` and `artifacts/criteria-ledger-final`. A decision tells it which criteria the ticket
  covers and which risks a lead accepted. It never stands in for a verdict. This is the user's "Yes" (2026-11-19).
- The reviewer and evaluator reading build-notes is agent-owned (library/roles). It went in as a role-proposal for the
  librarian, not as an edit. The evaluator still does not read QA's tests, so its check stays independent.

### 2026-11-19: Every turn in a call is charged
In arena-9, build-2 recorded $0.06 but spent $1.54. A background task's notice added a second turn, with its own result,
inside one `claude -p` call, and reap counted only the last result. The launcher now sums `call_cost` over every result
event this call wrote. It skips log lines from earlier calls (`log_from`), so a resumed session isn't charged twice.
The arena-9 records are corrected, with a backup at `records/sessions.jsonl.bak-2026-11-19`. arena-3 to arena-8 showed no
such gap.

### 2026-11-19: A control-room frontend; home LAN and Tailscale, no login
The user wants a frontend to build before the next milestone. It shows every run's stages, agents, timeline and logs,
down to each session's conversation, and it can start runs and answer intake. The user: "it can be on my home lan, and
don't worry about login for now. It's my home lan, taiscale too." So it binds to the LAN and Tailscale addresses with
no login. Its actions do only what the user can already do: write limits and idea and start the launcher, and write the
user's approval file in their own words. It sets no defaults and judges nothing.
Mockups: https://claude.ai/artifact/F9HLsxHBPAB6g1prB15bcb

### 2026-11-19: The scorecard stays out of the website
The scorecard is the user's assistant's yardstick for comparing harness versions: fixed checks, frozen before any code
is read, one script for every build. The user: "keep doing it but keep it out of the website." It lives only in
`~/Projects/Ceres/data/runs/scorecard/`. Results reach agents through records and proposals, never as a gate. The control room
shows no scores. Each product gets a scorecard only when it's worth the setup.

### 2026-11-19 to 11-20: The control room, as it is now
Replaces four entries (as built, phone redesign, polish, v2); the history is in git.
- `control-room/dashboard.py` serves a JSON API and a React UI (`control-room/ui/`, built `dist/` committed).
  `control-room/runmodel.py` builds each run's model; all display tables (phases, office groups) live at its top. One
  watcher thread polls mtimes each second, tails transcripts by byte offset and streams RFC 7386 merge patches over SSE.
- Built around the user's tasks, phone first (bottom tab bar): Home (a waiting question, live runs, recent runs); a run
  page answering "how far along, what now, what's left to me" (tracker Idea·Spec·Build·Check·Ship·Learn with fix-round
  loops and a refused merge as "!", requirements passing, time and cost against past finished runs, a Now card, then
  Story · Agents (swimlanes by model) · Office · Logs); a finished run opens on its summary and replay; each session's
  conversation; Compare; Learning; Settings. The user rejected the org map and beads (v2 removed them).
- Office: an 8-bit view of the run's own roles at desks (dynamic per run, walking in from the door), live or replayed.
  A display grouping, like the phases: it judges nothing.
- Requirements are approximate ("≈"): rows from the final ledger, status from literal `PASS|FAIL <id>` or TAP lines in
  the newest test jobs on main's commit (a line may name several ids); the acceptance's own verdict is shown beside it.
- A run's time counts from approval to its last session before an idle hour after first acceptance; later sessions
  added by hand don't stretch it. Outcome and summary come from the newest acceptance's decision section, read not judged.
  A live launcher between sessions counts as running.
- The user's actions only: start (every limit key from the form; the form prefills from the newest run, a UI
  convenience, not a default; a "Push to GitHub when accepted" switch sets `release`), answer (only the question's
  `answer_file` under `policy/approvals/`, written once; approve needs every choice picked or a note), stop (SIGINT, then
  SIGTERM, then `docker kill` of the run's containers, after a typed confirm), and tokens (next entry).
- Against other sites in the user's browser: requests must name a bound address, `localhost`, `*.local` or `*.ts.net`;
  actions must be same-origin JSON. Agent-written markdown is sanitized.
- Get the code: a zip of each product repo (host `git archive`, read-only), plus a GitHub link when the launcher
  recorded a release. No scores anywhere (see the scorecard entry).
- The "quiet" alert needs `quiet_minutes` in `~/Projects/Ceres/data/config/control-room.json`; no default in code.
- Runs as a launchd service (`setup.sh`) so it survives logout and restarts if it stops; launchers it starts survive
  its restart. Colours are the user's violet scheme (`control-room/ui/src/theme.ts`).

### 2026-11-20: Tokens can be set from the control room, write-only

The user asked to set tokens in the UI and chose "Anywhere, write-only" over Tailscale-only or status-only, after
being told the LAN is plain http with no login (anyone on the Wi-Fi could replace a token; a token typed on the LAN
travels unencrypted; Tailscale is encrypted).
- Settings (`/settings`) shows each token as set or not set and when it changed, never the value or any part of it.
  `POST /api/settings/token` replaces `~/Projects/Ceres/data/config/<claude|github>-token` (mode 600, written whole then renamed),
  after a format check (`sk-ant-…`; `ghp_…`/`github_pat_…`). The value is never logged or returned.
- New run has a "Push to GitHub when accepted" switch (the existing `release: github|none` limit), next to the idea;
  it can't be turned on while no GitHub token is set.

### 2026-11-20: Repo layout: runtime, control room, docs
The user asked to clean up the repo ("Do all yes"). The control room (dashboard, run model, UI, fixtures, their
tests) moved from `runtime/` to `control-room/`; `runtime/` keeps the launcher, session image, proxy and session guide;
`setup.sh` moved to the root, with a root `README.md`. The raw research notes were removed (the two reports in
`docs/research/reports/` summarize them; the notes are in git history). `enforcement.md` stays its own doc: it is the
rule-by-rule map of what the platform enforces, not part of the role declarations. After the move, `setup.sh` was
re-run to point the launchd service at the new path.

### 2026-11-20: The project is named Ceres
The user named it Ceres, the Maker, who made the Dwarves and gave them their own will and craft, and asked for one name
throughout: "make sure nothing breaks". The GitHub repo is `volts-inventory/ceres` (GitHub names are ASCII); identifiers
use `ceres`: the `/ceres/...` paths inside sessions, the `ceres-session` and `ceres-proxy` images and `ceres-<run>-*`
containers, `~/.config/ceres` (tokens), `~/ceres-runs` and the `com.ceres.control-room` service.
- The shared library's adopted practice and two adopted roles (acceptance, builder) cited the old session paths and
  image name. With the user's explicit "Yes do it all", the names alone were updated in those three files by hand
  (no wording or rule changed); otherwise only the agents change them.
- Old runs keep working on the host: the runs and token folders were moved, and the old image name is kept as a local
  Docker tag because earlier runs' toolchain Dockerfiles start from it. Git history and the old branches keep the old
  name.

### 2026-11-20: setup.sh creates the shared library and records
The user asked that setup make them, not only a run's first start. The launcher's own first-start code is split out as
`launcher.py home HOME` (`init_home`), which `setup.sh` runs and every run start still runs. Same code, so nothing to
keep in step. It never overwrites practice, adopted roles or records; only `library/seed/` is recopied, as before.
Tested in `test_launcher.py`.

### 2026-11-20: The agents' learning is backed up and restored
The user wants a fresh setup to keep what the agents learned, from now on too ("Both"). `library/` and `records/` are
kept in `<runs>/learning.git`; the launcher commits and pushes them after every launcher finishes, to a private GitHub repo
of the user's choosing (set with `setup.sh --learning`; no repo is assumed). `setup.sh --learning` on a fresh
machine fetches it before anything else, so the library and records come back identical (checked file by file). A
failed push only notes it; the next save pushes everything since. The token is fetched-by-URL, never stored in git config.
- records: 229 session facts from before `parent` was recorded got it filled in from each run's status file (the table
  already read it from there; a fresh machine has no run folders). Backup: `records/sessions.jsonl.bak-2026-11-20`;
  `table.md` is byte-identical before and after on this machine.

### 2026-11-20: Enterprise apps are M8; hybrid moves to M9
The user approved the enterprise-apps milestone and the order "M7 first, then this, then other AI models": "Yeah that
order". M7 (change an existing product) comes first because enterprise work is mostly changing existing code. Services
in checks start with agents bundling them in toolchain images; launcher sidecars only if a run shows that falls short.

### 2026-11-20: M7 built: runs that change existing code
The user said "Yes" to starting M7. As built:
- `launcher.py start --from SOURCE` (repeatable): `run:RUN[/REPO]`, `github:OWNER/NAME`, `path:/DIR`, each with optional
  `@BRANCH` and `NAME=`. The code is copied into `repos/` as-is with its history (the branch becomes main), before any
  session, once per run; `status/sources.json` records the source, branch and starting commit. GitHub fetches run in a
  launcher-run container with the token, fetched by URL so the token is never stored.
- From an earlier run, its final ledger, decisions, acceptance, brief, idea and contracts are copied to
  `artifacts/earlier/<run>/`, mounted read-only for every role (not its tests or verdicts: the new run's checks are
  its own).
- Intake seed v9 reads the current product (intake-1 gets `read_repos`) and the earlier promises; the floor's ledger
  step adds "what must keep working" in a change run. How interpreters and others read the code is the agents' call.
- `release: update`: push each repo's main back to the GitHub repo and branch it came from, only if main descends from
  the starting commit, never forced; `start` refuses it when no source is from GitHub.
- The control room offers "Start from" an earlier run only. GitHub and folder sources stay on the command line: the
  control room has no login, so anyone on the network could otherwise pull the user's private repos (with the
  token) or any local repo into a run and download it. Open question for the user (below).
- Tested: 16 new launcher and dashboard tests; a real import of recipes-1 and of a private GitHub repo, and a no-op
  `release: update` push, on scratch copies.

### 2026-11-20: Control-room restarts replace the server
`AbandonProcessGroup` in the launchd service left the old python server (uv's child) holding the port on every
restart, so the new one failed and old code kept serving (found when recipes-2 and arena-11 started without
`--from`; both were stopped within a minute and removed). Removed: launchers already run in their own session, so a
restart doesn't touch them. Checked: after `kickstart -k` the old server is gone and the new code answers.

### 2026-11-20: Toolchain builds keep the host network
The user chose (b): accept it and document it. A build sees no run files or tokens; `docs/enforcement.md` says so.

### 2026-11-20: No up-front refusal of never-writable `writes:`
The user: "I don't want code, this needs to be agentic." The read-only mount already blocks such writes; no check is
added.

### 2026-11-20: GitHub and folder sources in the control room, no login
The user is fine with no login. New run offers an earlier run, a GitHub repo (fetched by the launcher with the token)
or a folder on this Mac; a GitHub source can push back on acceptance (`release: update`). Anyone who can open the
control room can start one.

### 2026-11-20: M8's first run
The user's picks: the roadmap's B2B example (multi-tenant, roles, SSO, SQL with migrations, background jobs, audit
log, per-seat billing), a $150 run cap, payments, email and identity provider faked by the agents (no keys, no new
harness code), no staging yet (it runs on this Mac). Stack, team shape and models are the agents'. Run: teams-1.
Secrets and staging get built only after this run shows what's needed.

### 2026-11-21: Intake asks how a UI should look (seed v10)
teams-1 was accepted with every criterion met but no visual design: the idea listed only features, and nothing asked
about look and feel. The user approved one line in the intake seed: when a product has a UI and the idea doesn't say how
it should look, that becomes one of the choices put to the user, with examples, and the ledger gets checkable criteria
for it. Who designs and reviews it stays the agents' call. teams-2 adds a design section and moves to PostgreSQL.

### 2026-12-01: M8 dropped; enterprise grade becomes M10, last; M6 next
The user: "I didn't mean enterprise app in the way that it supports the enterprise, I meant enterprise grade." M8's
business-app checklist (SSO, payments, staging) is dropped; a quality bar for any product (secure, reliable, polished,
maintainable, operable), judged by agents, becomes M10 after hybrid. teams-3 is dropped unfinished. Next: finish M6.

### 2026-12-01: The project is renamed Ceres
The user: change the name everywhere ("Everything"). Renamed: docs, seeds, code, the control room, the session
folder (`/ceres`), images (`ceres-session`, `ceres-proxy`, `ceres-tc-*`), containers, `~/ceres-runs`,
`~/.config/ceres`, the launchd service (`com.ceres.control-room`) and the GitHub repos (`ceres`, `ceres-learning`,
`ceres-change-test`). Kept for what agents already learned (their adopted roles and practice are theirs to change):
`/aule` is a link to `/ceres` in the session image, `aule-session` is a second tag of `ceres-session`, toolchains
`FROM aule-session` still build, and the control room reads old runs' `/aule/` paths. Old run logs and test fixtures
are history and keep the old name.

### 2026-12-01: Ceres's data lives in ~/Projects/ceres-data
The user asked to gather the rest in one folder under Projects: `runs/` (was `~/ceres-runs`), `apps/` (was
`~/ceres-apps`) and `config/` (tokens, was `~/.config/ceres`; mode 700, files 600, not in any git repo). The launchd
service file stays in `~/Library/LaunchAgents` (macOS reads it only there) and is kept: the user starts OrbStack by hand.

### 2026-12-02: The user hands over everything through M9; local models join as `local:` ids

The user: "I want you to handle everything up to m9", then "No input from me". I sign run approvals
for them through M9, quoting those words, with the recommended picks; merging to main, permission
settings and new enforcement code or defaults still wait for them. tactics-1's ledger was approved
this way.

M9 starts with local models, which need no keys: Ollama on the user's Mac (48 GB, M4 Pro) already
serves Anthropic's Messages API, and `claude -p` runs on it with tools (checked on the host and in a
container session). The launcher gained one fact-level facility, not a choice: a run's limits may name
`local_models: host:port`; a request's model `local:<name>` then runs with `ANTHROPIC_BASE_URL`
pointed at the proxy's relay (`local-models.internal`; Ollama refuses other host names) and without
the Claude token. The relay is one socat port in the run's proxy, so sessions reach that one address,
not the host. Which tasks use a local model stays the agents' choice from the facts and records. Only
the two Qwen models are listed in the facts; the other models on the Mac are the user's own chat
models. Ollama's 32K served context is left as the user set it and stated as a fact. Other vendors
need the user's API keys, so they wait for M10's hand-back.

### 2026-12-03: The old /aule name is dropped
The user OK'd changing the agents' library for it ("Can we drop aule refs", then "3"). Live roles (acceptance,
builder, interpreter-change, qa-change) and `practice.md` now say `/ceres/` and `ceres-session`; saved to learning.
Removed: the `/aule` link in the session image, the `aule-session` tag, and the launcher's `FROM aule-session`
allowance (a toolchain must start `FROM ceres-session`; tested). Kept: practice history files, and the launcher's
and control room's readers of old runs' logs, which still match `/aule/` paths.

### 2026-12-07: ceres-change-test deleted
The user: "Do it". The GitHub repo M7 used to prove a change run pushes back is deleted; M7 is done and nothing uses
it. Its mentions in `docs/runs.md` and above are history.

### 2026-12-07: One project folder, ~/Projects/Ceres
The user wants everything in one project folder. The code repo is now `~/Projects/Ceres/code` and the data
(was `~/Projects/ceres-data`) is `~/Projects/Ceres/data`. The data is beside the repo, not in it, so tokens stay
outside git. `~/Projects/Ceres/CLAUDE.md` (not in git) imports the repo's, so Claude still opens in `~/Projects/Ceres`.

### 2026-12-08: The local models are removed from the Mac
The user asked to delete Ceres's two local models since no run uses them: `qwen3.8:27b-nvfp4` and, confirmed after
checking nothing else needed it, `qwen3.6:27b-coding-mxfp8`. `roles/facts.md` now says there are none. The launcher's
`local:` support stays; to offer one again, install it and list it in the facts.

### 2026-12-08: from-scratch is now main

The user made the rebuild the main branch: `main` fast-forwarded from `3766f12`
(the old attempt's last commit) to `from-scratch`. That history was deleted on 2026-12-29 (the GitHub archive
on 2026-12-17, the last local copy after); this repo starts from one clean commit.

### 2026-12-08: The control room starts at boot, with no login
The user: the Mac is a headless server, so nothing should wait for a desktop login. The service moves from
`~/Library/LaunchAgents` to `/Library/LaunchDaemons`, still running as the user. OrbStack is still started by hand,
now with `./run.sh`: macOS blocks a boot service from its data without Full Disk Access, which the user skipped.

### 2026-12-08: The user hands over M10
Asked whether to start M10 with a small sign-in web app capped at $50, and what it should do, the user: "Yes complete 10
without my intervention". So: I pick the products (a web app, a game and a CLI, as the roadmap suggests), cap each run
at $50, sign run approvals quoting those words (recommended or panel-majority picks), and report at the end. The bar
goes to the agents in each idea, in the roadmap's words; no seed, practice or code changes to carry it. Trying the
products is still the user's part of the proof.

## 2026-12-09: M10's budget raised to $200

The user: "You can make it $200" (after M10 stopped at $144.95 of $150 with one of three products meeting the bar).
Next: game-3 and dupes-2, fix runs capped at $20 each, from game-2's main and dupes-1's unmerged build-2/main; up to
about $15 is left for one more short round. Open: starting two runs at the same moment raced in the launcher's shared
seed sync (`init_home` unlinked a file the other start had just removed); one start failed and was retried. Left alone.

## 2026-12-09: What agents learned ships in the repo as `learned/`

The user wants people starting from scratch to have the knowledge, with none of their projects leaking: "I just want
what was learned, roles etc." Checked first: the library holds no personal details or other projects, only Ceres's
own test-run names as evidence ("That's fine right they are all what you made up"), so those stay.
- `uv run runtime/launcher.py learned HOME` writes `learned/`: practice from "## The shape" on (rules only, the
  librarians' dated log left out), the adopted roles, `records/table.md` and a README. No history, notes or session
  facts. A copy only: the agents' library is not changed.
- A fresh home with no practice and no learning repo starts from it (practice, roles not already there, the table as
  `records/notes/learned-table.md`) instead of `runtime/bootstrap/practice.md`. A restore from a learning repo comes
  first and wins; a home with practice keeps its own. Tested.
- Refreshed by me at each milestone. First snapshot: practice v28, 15 roles.
- The user's OK covers this starting point, which is otherwise a preset in code.

## 2026-12-09: Librarians read newer `learned/` snapshots

The user: "Yes" to letting a home pick up lessons from a newer `learned/` pulled with Ceres, without overwriting its own.
- The launcher mounts this Ceres version's `learned/` read-only at `/ceres/learned` for a role that reads `learned`;
  no role can write it. Tested.
- The seed librarian (v4) reads it: if the snapshot is newer than the home's practice and than the last snapshot
  reviewed, each rule or role the library lacks is a proposal, adopted only through the usual trial and evidence;
  one the home's records contradict is skipped. It records what it took or left, and why.
- A home started from `learned/` gets `records/notes/learned-start.md` naming the snapshot it started from.

## 2026-12-09: game-3's cap raised to $25 mid-run (open: the launcher doesn't reread limits)

game-3's lead asked to raise `run_usd_max` from $20 to $25 for one more attempt at its hard-levels Must, with its own
stop rule. Approved on the user's behalf (well within the $200 for M10). Open: the launcher reads `policy/limits.yaml`
once at start, so a running launcher still enforces $20; a question asking the user to raise a limit can't take effect
until a fresh launcher (`launcher.py request` on the run) picks it up. Left alone during M10; to settle with the user.

- **2026-12-09: game-5, one more game round, $25 (M10 total about $222).** The user's OK after game-4's outside review
  failed on trivial dailies and one-idea hard levels. The user asked that we learn from it. The idea states why the last
  round fell short (its checks measured numbers, not ideas or fun) and asks the agents to judge as a player would and
  record the lesson for later products. How they do that is their call through practice and trials; nothing in code.

- **2026-12-11: M10 closed, no game-6.** The user: "Nah I just wanted ceres to be tested". The products were tests of
  Ceres, not goals. Two of three met the bar in outside reviews; the game fell short on creative design, which its own
  playtest gate caught in game-5. Open for the user: the three launcher flaws (the steward's reservation can starve the
  lead; limits aren't reread mid-run; simultaneous starts race in the home seed sync), and the launcher log that stayed
  empty in game-5 (output buffered).

- **2026-12-11: the four launcher flaws from M10, fixed (the user's OK).** Each with a test in `runtime/test_launcher.py`:
  - A request blocked only by a running launcher-started steward's reservation now waits in the queue until the steward
    ends; it is still refused if it wouldn't fit without that steward (game-2's lead was refused with $2.77 unspent).
  - `policy/limits.yaml` is reread whenever it changes; new limits apply to requests from then on, running sessions keep
    their budgets, and a bad edit is ignored and logged (game-3's raise to $25 didn't apply). `network` still applies at
    start only (the proxy takes it then).
  - The home's seed sync replaces each seed file in one step and removes only files gone from `roles/`, so two runs
    starting at once no longer race (game-3's FileNotFoundError).
  - The launcher writes each output line as it prints, so a log redirected to a file is live (game-5's stayed empty).

- **2026-12-15: alerts and try-it links, decided but paused; Ceres shut down.** The user chose C, no phone alerts:
  alerts and "try it now" links would show only in the control room, and in the user's chat assistant, when opened. Neither is built: the
  user paused the project. Still open for when it resumes: the user's OK for the launcher to serve a run's working
  build for the user to try (LAN and Tailscale only), and a note in the task asking runs for an early check.

- **2026-12-16: the repo stands alone, ready to go public (the user's ask).** Runs and tokens now live in `CERES_DATA`,
  else a `data` folder beside the repo (clone into `ceres/code` -> `ceres/data`); nothing assumes this Mac's paths.
  The README is rewritten for a new reader. The user's other projects and the private learning repo are no longer
  named in the docs. `learned/` is current (practice v32): a fresh setup with no learning repo starts from it. The
  learning repo stays private.

- **2026-12-17: published as a fresh repo with one commit; no license (the user's choice).** Rewriting the old repo's
  history wouldn't hide it: its 69 pull requests keep the old commits reachable on GitHub. So the old repo was renamed
  `ceres-archive` (private, full history, the old attempt included) and `ceres` starts from one commit of the current
  files, authored with the GitHub noreply address. Commits here use that address from now on.
- **2026-12-17: `ceres-archive` deleted from GitHub (the user).** Its pull requests are gone; the last local copy of the
  old history was deleted on 2026-12-29.
- **2026-12-17: M11 is "more useful than Claude Code alone" (the user's OK).** Vision approval before the build and
  "try it now" links mid-run, proven against the user building the same idea with Claude Code (`docs/roadmap.md`).
  Not started; the project is paused.
- **2026-12-17: M11 also automates the user (the user's OK).** Seven items in `docs/roadmap.md`: routine answers by a
  delegation setting, budget top-ups within a user-set reserve, an outside reviewer as a seed role, automatic restarts,
  run-end housekeeping, and agent pre-screening of builds and of the vision. The idea, the vision glance and one feel
  check stay the user's. Each launcher change and the seed role still need the user's OK when built.
- **2026-12-29: Ceres cleared from the owner's Mac, except this repo (the user).** `ceres-learning` deleted from GitHub
  (everything adopted is in `learned/`); the data folder (runs, apps, local learning, tokens), old worktrees, Docker
  images and networks, and every old branch, including `archive-main`, deleted. A restart is `./setup.sh` from this
  repo; agents begin from `learned/` (practice v32).
