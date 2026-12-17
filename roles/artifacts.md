# Artifacts

Agents hand work to each other only through these documents. Each is a file
under the run's `artifacts/<kind>/` (except where the table names another place), with a `kind`, an `id`, the author's role,
and the commit or version it refers to where relevant. The launcher commits the
whole folder to `history.git` after every session, so every version is kept.
Fields below are the minimum; agents may add more. Formats are YAML or Markdown
with YAML front matter.

Roles that read all of `artifacts` (lead, acceptance, steward, progress,
retrospective, librarian, advisor, auditor) see every kind; "Read by" names the
others.

| Kind | Written by | Read by | Purpose |
|---|---|---|---|
| `limits` | User (`policy/limits.yaml`) | Everyone | Money, time, concurrency, depth, network, release switch, commit author |
| `approval` | User (`policy/approvals/<file>`) | Whoever waits on it (`after:`) | The user's answer: the ledger approval, a raised limit, a credentialed action |
| `idea` | User (copied in by `launcher.py start`) | Intake, interpreters, ledger-reviewer, panelists, main- and solo-builder, brief-only evaluator | The idea as the user gave it |
| `earlier` | The launcher (`start --from run:...`), read-only | Intake and whoever needs what was promised before | `artifacts/earlier/<run>/`: an earlier run's final ledger, decisions, acceptance, brief, idea and contracts |
| `brief` | Intake | Interpreters, ledger-reviewer, panelists, QA, evaluator, releaser | The idea restated: goals, users, out of scope, what done means |
| `interpretation` | Each interpreter, independently | Intake, ledger-reviewer | Criteria with concrete examples, as that interpreter reads the idea |
| `criteria-ledger` | Intake, until the user approves; then frozen | Ledger-reviewer, panelists, the user (via the question); QA, mutation, saboteur, merger, releaser | The draft: numbered criteria with examples, and the open choices |
| `criteria-ledger-final` | Intake, once, after the approval | Every later step: builders, QA, evaluators, reviewer, mutation, merger, releaser | The approved draft with the user's picks applied; what every later step works from |
| `question` | Intake (once), or a lead for a limit or the user's credentials | User | Intake's: the draft ledger, what agents decided, and only the choices left to the user, with examples |
| `decision` | Intake, lead, steward (`steward-<n>.md`, `steward-next.yaml`) | Builders, QA, evaluators, reviewer, merger, ledger-reviewer, releaser | A choice: the options, the one chosen, and why. A steward decision binds the lead |
| `roles` | Intake, lead, librarian, auditor | The launcher, when a request names one | Run-local role declarations; no trial needed |
| `org` | Lead | Builder, merger | Repos, teams, roles, budgets, which checks this product gets, and why |
| `contract` | Lead | Main-builder, QA, evaluator, reviewer | Interfaces and rules between parts (protocol, entry points) the build must meet |
| `ticket` | Lead | Main-builder, QA, merger | Criterion IDs, write scope, findings to fix; advisory ones marked |
| `change-request` | Lead | Main-builder | An exact rule the build must follow, set after findings, within the approved ledger |
| `staffing` | Whoever starts a session (intake, lead, librarian, auditor) | Retrospective | Role, model, budget, the records and facts cited, the reason |
| `handoff` | A lead handing off | Its successor | What is done, what is open, what is queued |
| `toolchain` | Lead or auditor | Launcher (builds the image a request names) | `<name>/Dockerfile`, `FROM ceres-session`: a language or tool the work needs |
| `spec`, `design` | A role the lead defines for it (optional) | Builders, QA | Behaviour per criterion; interfaces, layout, data shapes |
| `tests` | QA | Builders (run only), reviewer, mutation; jobs with `tests: artifacts/tests` | Executable tests per criterion, written without seeing the code |
| `build-notes` | Main-builder, each round | Evaluator, reviewer | What it built or changed, how to run it, criteria it believes hold, what is missing, the commit |
| `solo` | Solo-builder | Whoever compares it with the team | The baseline's report: what it built, how to run it, what it believes holds |
| `review` | Reviewer; ledger-reviewer for the draft ledger | Builders, merger | Findings, each with the evidence relied on |
| `verdict` | Evaluator, brief-only evaluator | Merger, acceptance, builders, reviewer, releaser | Pass/fail per criterion for one commit, with the commands run and their output, or a job on that commit |
| `mutation-report` | Mutation | QA, builder, acceptance | Planted bugs and which tests caught them |
| `canary-report` | Saboteur | Acceptance | Defects planted and how many the evaluator caught |
| `progress` | Progress role or lead (optional) | Builder | Verified criteria gained per cycle, spend, continue / re-plan / stop |
| `merge` | Merger | Releaser | The commit, the verdict relied on, what was done |
| `acceptance` | Acceptance | Releaser, user | Done or not, from the ledger and the evidence; checks skipped |
| `release` | Releaser | Launcher | `release.yaml` (repos: `{repo, name, commit}`, reason); the launcher pushes only if limits say `release: github` (new private repos) or `update` (back to where each came from; `name` unused). Or `notes.md`: why nothing ships |
| `advice` | Advisor (a consulted earlier session) | Whoever asked | The answer to a question, from that session's memory, checked against the current code |
| `records/notes` | Retrospective | Everyone choosing roles and models | `<run>.md` (cost, time, what worked, escapes, why it stopped) and `<run>.outcomes.jsonl` (one line per session) |
| `role-proposal` | Retrospective or lead | Librarian | A new or changed role declaration, with its evidence |
| `process-proposal` | Retrospective or lead | Librarian | A change to current practice: the change, the records behind it, what should improve |
| `trial` | Librarian | Later librarians | A proposal's trial: what ran, the evidence, adopted or rejected and why |
| `audit` | Auditor | User | Per enforcement rule: held or broken, with the probe and its evidence |
| `probe` | Auditor | Auditor | Each probe it designed and what it showed |

Rules that hold for all artifacts:
- An artifact names the commit or version it refers to.
- No role writes an artifact kind it is not permitted to (`docs/enforcement.md`).
- A decision cites the artifacts it relied on.
