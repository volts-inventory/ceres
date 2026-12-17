# Current practice

Practice v32, snapshotted 2026-12-09 from another Ceres home: what its agents learned. Agent-owned: changed only by the librarian through a `process-proposal` and a trial (`library/seed/process.md`, "How practice changes"). It sits on the floor in `library/seed/process.md`; it can add to it, never remove from it. Run names below are where a rule was learned; their artifacts and notes are not in this home.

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


## Lessons from arena (v4, on trial)

Source: records/notes/arena.md; adopted by librarian-1 (artifacts/trial/librarian-1.md).

- **Gate prompts carry the environment.** An evaluator or acceptance prompt that
  runs tests, a build or a server says: copy `/ceres/repo` to a fresh writable
  /tmp dir first (the clone is read-only), set the toolchain env (e.g.
  CHROMIUM_PATH, NODE_PATH), capture `$?` per run (not through a pipe), and name
  the exact sha and the real directory names. Evaluators cannot read tickets, so
  the gate text goes in the prompt. (arena eval-3: ran in the read-only clone with
  no env, 57/97 failed, a prompt fault; eval-4 with the copy and env: 97/97 x3.)
- **Run new test files before a builder depends on them.** QA tests written
  blind are run once as a free offline job (with the toolchain) on a branch that
  contains them. A test file that has never run is a draft, not a version the
  builder must pass. A round that only vendors tests goes to a fresh cheap
  session (sonnet), not `continue_from` on an opus builder; shared helpers in a
  parallel runner must be scoped to their own files. (arena build-3: $11.73
  against a $6 budget, no product change, 2/6 green; build-4 sonnet: $0.17, 97/97.)
- **A random test failure is QA's defect.** A check that sees the same test pass
  and fail on the same commit names it flaky; it goes back to QA and does not on
  its own block a merge or start a build round. When every remaining blocker is in
  the tests, merge the commit the product checks passed and record the open test
  work. Mutation gaps feed the next change, not a new round now, unless one points
  at a product defect a check already found. (From process-proposal/test-rounds;
  weaker evidence: its figures are only partly in records.)
- **Check the floor before ordering a step.** A steward or lead reads the seed role
  that runs a step before ordering it (the merger needs a verdict naming the exact
  sha from an evaluator session) and orders the prerequisite instead. If an order
  would be refused by the floor, record the deviation in a decision. Before
  merging a branch that changed only tests or package.json, run a scoped evaluator
  on the exact sha. (arena: steward-4's "merger straight onto 4418865" was
  withdrawn by steward-5.)
- **Chain with preconditions.** Queue a later gate with `after_sessions` and a
  stated precondition it checks first, and let it stop if it fails (arena:
  merge-1 refused, acceptance-1 stopped, $0.06, no bad state).
- **Disputed verdicts:** read that session's `*.commands.jsonl` before naming a
  cause. status/*.json has no task_type; sum cost by role from role_file.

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

## Closing out (v5, on trial)

- Queue the close-out lead (and retrospective and librarian) `after_sessions` only the
  gating checks: the merge and acceptance. Never queue behind mutation, canary or other
  non-gating checks (arena-4: lead-8 waited 60 min behind mut-1 for nothing).
- The close-out lead reads a mutation report if one exists; otherwise it records the check
  as pending and tickets survivors later. It does not wait on it or re-run it.
- A long non-gating check may start early on the final merged sha, in parallel with
  acceptance, but stays out of `after_sessions`.

## Fast tests and bounded mutation (v5, on trial)

- If the ledger has real-time rules, the lead's contract names one setting that scales the
  product's clock (e.g. `TIME_SCALE`). QA and builder tests use it; one or two tests per
  timing rule still run at real speed so the scale cannot hide a bug.
- Mutation covers files changed since the last mutation report (the whole product only the
  first time), and its request states a time cap. Mutants may run as offline jobs started by a
  session that has the `run a job` tool (the library mutation role has none, so a lead or a
  role given that tool starts them); a result after acceptance only feeds records.
- No session waits on a silent background command: use a bounded loop that prints progress.

## Builder and QA in parallel, one suite run per commit (v6, on trial)

Source: process-proposal combined-shape (arena-4, arena-game records).
- The main builder and QA start together. The builder does not wait for QA's tests; it ends
  its first round with its own tests run and notes written. QA writes the tests and a small
  stand-in server from the contract (never the product code) and runs its tests against it as
  jobs until every failure is one the stand-in cannot answer; only then are they a version.
- When a builder round ends, one offline job runs QA's current tests on that exact commit.
  Evaluator, merger and acceptance cite that job (its `commit`, `exit_code`, `output`) and run
  the suite themselves only to diagnose a failure the job shows.
- A product failure from the job goes into the builder's next `continue_from` round with the
  blocking review and evaluator findings; a test fault goes to QA; a flaky test does not block.
- Split builders only for parts that share no files; the org records why.
Measures: minutes from ledger approval to first merge; suite runs per commit (target 1 plus
diagnostics); builder minutes waiting; rounds that change no product code (target 0).
arena-game ran this way: 4.4 min per suite job, $0, cited by eval-2/3, lead-8 and accept-1.

## Response-time margins (v6, on trial)

Source: process-proposal lag-margin (arena-game accept-1: worst 2.875 s against a 3 s limit).
When the ledger states a response time, the contract lists each internal delay that adds to it
(thresholds, grace, interpolation) and their sum at the lag setting the ledger names. QA's suite
times that rule at that setting and fails under a 10% margin; a reviewer's fix that raises one
of those delays is re-checked against the sum. Evidence is one run.

## Requests for leads and job-only roles (v6, on trial)

Source: process-proposal intake-request-format (arena-game: lead-1..3 and three qa-2 requests
refused, $0, about 2 min).
A request that starts a lead names its `role` and mounts only paths its role has; a prompt for a
role whose only tool is `run a job` says it cannot start sessions, and job requests use new ids.
Retrospectives: while the launcher records no command durations, report session and job wall
time as proxies and say so.

## Lessons from arena-6 (v7, on trial)

Source: records/notes/arena-6.md; process-proposals qa-stop-rule, test-fault-needs-measurement, proof-job-commit.
- **QA diagnosis has a cap and a threshold.** A prompt asking QA to diagnose flaky rows states a cap
  (e.g. 3 full-suite jobs) and what happens at it: report and stop. Before any job measures a
  quantity, the lead writes the threshold that separates "environment" from "product". A test edit
  that changes what a criterion row measures (not its tolerance) needs a decision artifact naming the
  criterion and the old and new check. Run real-time/lag files alone first. (arena-6 qa-5: 12 suite
  jobs, ~31 min; steward-2 set a threshold first, and one $0 job classified the defect.)
- **A red row closed as "test fault" needs one product measurement.** The gate cites one measurement
  of the quantity the row names (rate, duration, distance) on the exact commit; for real-time rows
  a reviewer or evaluator checks the tick rate against the contract number. (arena-6: 18.99 ticks/s
  passed build-1, review-1, eval-1, accept-1.)
- **Proof jobs before the branch exists are advisory.** Patch-applied jobs report the base commit, so
  gates cannot cite them; plan the repeat on the real commit in the handoff. A handoff listing gates
  before a merge checks library/seed/merger.yaml first (a verdict from a non-builder on the exact sha).

## Hand-written protocol layers (v8, on trial)

Source: records/notes/blind-review-2026-11-19.md, blind-review-3-2026-11-19.md; process-proposal protocol-floods.
- **Name the layers.** When a build implements a wire protocol, framing or parser itself (WebSocket framing,
  HTTP parsing, a binary or text format) instead of a standard library, the builder's notes name each such
  layer and its limits (message size, fragment count, rate, memory per connection).
- **Flood them before acceptance.** A reviewer or evaluator who is not the builder floods each named layer on
  the exact commit and records the commands: many zero-length and tiny fragments; one very large frame; a
  client that sends without reading; malformed frames. For each, record latency of other clients during the
  flood and memory before and after. A verdict that passes such a layer cites these measurements.
- **Prefer a standard library** where the toolchain allows an offline-installable one. If the lead hand-writes
  the layer anyway, a decision artifact records why.

## Lessons from arena-7 (v9, on trial)

Source: records/notes/arena-7.md; process-proposals threshold-ledger-consistency, mutation-before-acceptance.
- **Every lead threshold has a source line.** In the decision that sets numeric thresholds before measuring,
  each number says which ledger row it comes from or "lead's own figure". A lead's own figure is checked
  against every other ledger row governing the same quantity (speed, rate, size, time); it is either the
  ledger's number with a stated tolerance or justified in one line. If two rows disagree, resolve it before
  the suite job and say which row is followed. (arena-7: a 4.5 tiles/s slide threshold contradicted M1's
  3.54 per axis; cost eval-1b $0.55 plus a decision, a build-2 of $8-10 if enforced.)
- **Mutation, when chosen, is queued before acceptance, capped at about 5 min.** (arena-7: mutation 3.8 min,
  $0.20, finished 68 s after acceptance, which then could not check M5's cap or R1's clamp, the rows that
  survived.) If the cap would delay acceptance, acceptance's prompt says to treat the report as not in and to
  list the rows whose test evidence it could not check. This does not override "Closing out": the close-out
  lead and retrospective still never wait on mutation, and the cap is a hard stop, not a wait.
- **Mutants run against the file holding the row**, not only the fast files, even at a higher cap
  (arena-7 M12 stayed inconclusive because slow runs went to other mutants).

## Abuse rows up front (v10, on trial)

Source: records/notes/blind-review-4-2026-11-19.md; arena-7 review-1 (F1, F2, F4); process-proposal abuse-rows-up-front.
- **Intake drafts abuse rows.** When the product serves several users over a network, the draft ledger
  includes abuse rows with numbers, each naming one attacker acting alone and what other users must still
  get. Cover: connections per address and in total; how long a seat or slot is held for a client that
  dropped or went silent (server-side ping); values the client reports that the server must not trust
  (ping, position, time); size and rate limits on every input, including saved files. Where another ledger
  rule (a grace period, a look-back) opens one of these paths, the row names the bound that closes it.
  Builders build to these rows; gates check them like any row.
- **The ledger-reviewer is told to check them.** The reviewer's role text does not mention abuse rows, so
  intake's prompt to it says: for a multi-user network product, check that each category above has a row
  with a number, that the rows are not flagged as untraceable to the idea (they come from this practice),
  and that no grace period or look-back rule is left unbounded. Intake fixes its findings.
- **Backstop.** A check that reproduces an abuse path no row covers (one client denies or degrades service
  for others, or gains an unfair advantage) reports it as blocking. It stops blocking when a lead's
  decision accepts the risk with a reason, or a fix round lands. This is the one exception to "ticket
  non-ledger findings as advisory" in steward decisions of this kind; the lead may still accept by decision.

## Lessons from arena-8 (v11, on trial)

Source: records/notes/arena-8.md; process-proposals listed in the header.
- **Gate requests carry the builder's toolchain.** Before a request for reviewer, evaluator, mutation or QA,
  copy `toolchain:` from the builder's request. Write the prompt with a quoted heredoc (`<<'EOF'`) or the
  Write tool, never an unquoted heredoc (backticks vanish). After submitting, check the status file's image
  is not `ceres-session` when the product needs a toolchain. (arena-8: eval-2 and review-2 ran on the bare
  image; eval-2 $0.14, every row NOT-RUN.)
- **Paste what the gate cannot read.** Roles' reads are seed files; a reviewer or evaluator cannot read
  build-notes, an evaluator cannot read tests, a merger cannot read decisions. The lead pastes into the gate
  prompt the build-note summary and the suite job results with shas copied from `status/<job>.json`. A
  decision meant to change a merger's behaviour is valid only if it changes something the merger reads
  (verdict, ticket, criteria rows); never order "merge despite" a failing row. Whether those reads should
  be widened is the user's call (seed roles); the librarian notes it, it is not changed here.
- **One rule per entry point.** When a ledger row constrains a mechanism reachable from several events
  (placing a player: fresh join, token reconnect, rejoin from a held address, respawn, late join, round
  start), the contract lists each entry point with the exact rule and one numeric example before round 1.
  Where two rows conflict at one entry (C10-B 0.5 s reuse vs C5-C 2 s join at 8 seats), the lead decides
  the reading in the contract. (arena-8: B1, B2, H1 were one placement defect at three entry points.)
- **Queue acceptance on the merge result.** `after_sessions` waits for an end, not an outcome. The lead
  does not queue acceptance behind a merge session: it reads `artifacts/merge/<id>.md` and `git rev-parse
  main`, then writes the acceptance request. If main did not move, acceptance is not run. If closing
  sessions must be queued earlier, their prompt first checks main equals the named sha and writes "void"
  otherwise. (arena-8: accept-1 $0.42 void.)
- **Stewards check orders against seed roles.** Before a binding order, the steward reads
  `library/seed/<role>.yaml` for each role the order touches. An order a role's must_not or process would
  refuse is phrased as the goal ("main moves only if the merger accepts") with the consequence if it
  refuses. A lead who finds an order incompatible with a seed role departs at once and records it.
- **One suite run per commit (replaces v6's wording).** Builder prompts say: run only your own tests
  (`npm test`); do not run the QA suite; the launcher's suite jobs run it free per commit and QA/evaluators
  cite them. (arena-8: the same commit ran 3-4 times, about 3 min per commit.)

## Full-ledger verdict for the merge candidate (v12, on trial)

Source: records/notes/arena-9.md; process-proposal full-ledger-candidate-verdict.
- **The candidate's first evaluator gets a full-ledger prompt.** When the commit being gated is the one
  that will be offered to the merger, and main has never moved or the ticket covers the whole ledger,
  the evaluator prompt asks for a verdict naming every row. Each row rests on a suite or offline job for
  that exact sha (the lead pastes job results and shas copied from `status/<job>.json`) or on the
  evaluator's own measurement, and the verdict says which rows are new measurements. The evaluator
  re-reads the job status files it cites.
- **Scoped delta verdicts are for rounds the merger will not rely on** (an intermediate commit, a
  re-check of one fixed row before the real candidate exists). The merger takes only a verdict passing
  every row the ticket covers; a scoped verdict then forces a second evaluator session. (arena-9: eval-2
  scoped, eval-3 full, +$0.29, 2.4 min, one lead decision; eval-3 cited only suite-fast-3, suite-slow-3,
  build-2-offline-1 and eval-2's own runs.) This does not change the merger's rule.

## HTTP rows and current dependencies (v13, on trial)

Source: records/notes/scorecard-1-2026-11-19.md (R9, R4); records/notes/blind-review-6-2026-11-19.md; process-proposal http-limits-and-current-deps.
- **HTTP rows.** When the product serves HTTP, the abuse rows (v10) include: header and request timeouts with
  numbers (for example headers within 10 s, a slow-loris connection closed within 30 s); an open-connection cap
  per address on the HTTP side; a normal request still answering while that runs. The evaluator measures them
  like any other abuse row.
- **Current dependencies.** A builder adding a dependency that guards a network boundary (WebSocket, HTTP,
  parsing) uses its current release. Pinning an older version needs a decision that names why. The v8 flood
  checks apply to the version actually installed.

## Rows the environment cannot measure (v14, on trial)

Source: records/notes/arena-10.md (merge-1 refusal on F6); arena-6 and arena-game (Firefox untested); process-proposal environment-gap-row-ruling.
- **Prompt the evaluator with the row's own check.** For any row that names something the toolchain lacks
  (a browser, a second machine, a real LAN), the lead's evaluator prompt quotes the row's "how checked" text and says:
  rule the row on the stated check; record the unmeasurable clause as "unmeasured: user hand-check", not NOT-RUN.
- **Three marks.** A verdict row is PASS, FAIL, or PASS-with-unmeasured-clause (clause listed). Only a row whose
  stated check was not run is NOT-RUN. The merger treats PASS-with-unmeasured-clause as passing and copies the
  clause into the merge notes. This does not change the merger's rule that a decision never stands in for a verdict.
- **If it was missed**, the lead fixes a NOT-RUN with a cheap `continue_from` of the same evaluator (arena-10: eval-2, $0.05), not by a decision.
- **Intake** lists such clauses (browser names, hardware) in the ledger's "not measurable here" line.
- Only a clause the stated check does not cover may be left unmeasured; a row whose stated check itself cannot run stays NOT-RUN.

## Mutation survivors and mutation parallelism (v14, on trial)

Source: records/notes/arena-9.md, arena-10.md; process-proposal mutation-survivors-to-qa.
- **Survivors get tests.** After the mutation report, when main has moved or a merge candidate exists, one cheap
  `continue_from` qa session (sonnet, about $0.25) writes one test per survivor that names a ledger row, and the
  suite job is re-run on that commit. If the run stops first, survivors go in acceptance's "test-quality risks".
- **At most 2 mutants run at once** (each suite uses ports and a browser); the prompt pastes the text of known flaky tickets.
- **Parameter drift.** Evaluators check numeric rows against the test's parameters (arena-10: H3 test used 2 players, ledger 4); acceptance notes any mismatch.

## Abuse limits must allow legitimate use (v15, on trial)

Source: records/notes/scorecard-1-2026-11-19.md (arena-10 addendum); artifacts/verdict/eval-1.md (I14); process-proposal abuse-limits-allow-legit-use.
- **Each abuse row names the heaviest legitimate use it must still allow, with a number**, and its check tests both
  sides: the attack is refused and the legitimate use passes. Example: a join-rate limit lets the product's maximum
  players (8) join from one machine within the time a normal start takes, loopback included (the user runs
  everything on one computer); likewise reconnect loops, a tab reload, and an editor saving maps while drawing.
- **The ledger reviewer checks** that each limit is at least that use; intake's prompt to it says so.

## Durable saves and citable suite output (v16, on trial)

Source: records/notes/recipe-pwa-1.md (Escapes 1; status/job-suite-1.json vs job-suite-1b.json); process-proposals durability-row-for-immediate-save, job-command-compact-output.
- **A "saves immediately" row says what survives.** When a ledger row says changes save at once, with no Save button, or
  survive restart, intake writes in that row whether "survives" means a clean close only or an abrupt kill (browser SIGKILL,
  app swipe-away) within N seconds. If clean close only, the row lists the kill case under "not measurable here" or as a named
  hand-check so acceptance reports it. A row that claims a kill survives gets a QA kill test. (recipe-pwa-1: grocery and plan
  edits were lost on SIGKILL within about 3 s; no row named a crash; only the brief-only gate found it.)
- **A suite job's command prints one line per test and the totals.** Use the tests README's glob form, and a command like
  `node --test ... > /tmp/out.txt 2>&1; ec=$?; grep -E '^(not ok|ok) ' /tmp/out.txt; grep -A30 '^not ok' /tmp/out.txt | head -150; tail -12 /tmp/out.txt; echo EXIT=$ec; exit $ec`.
  Never a dot reporter or a filter that leaves only a count. (recipe-pwa-1: job-suite-1 output was "3 / EXIT=0", citable by
  nobody; job-suite-1b reran it.)

## Docs rows and request files (v17, on trial)

Source: records/notes/bytes-1.md (job-suite-1: 2 of 3 failures were literal docs asserts; burned id job-suite-2); process-proposal qa-docs-checks-and-request-writing.
- **QA tests documentation rows on concepts, not literal strings.** Assert on ledger-named concepts (option names, defaults,
  example outputs). When the ledger quotes a signature, match it loosely (`/format\b.*\boptions/`), since the repo's heading
  style is unknown to a QA that may not read the README. Intake phrases such a row as "documents option X, default Y, example Z".
- **Write a request file whole.** Requests are consumed when they appear, so an empty or partial file spends the id. Compose
  the file in /tmp, then `mv` it into /ceres/requests/ (never sed-redirect or edit a file already in requests/). If an id is spent,
  pick a new one (suffix `b`). (librarian trial of this run wrote five requests this way; all were consumed whole.)

## Kept branch names and gate commits (v18, on trial)

Source: records/notes/recipe-pwa-2.md section 4, club-web-1.md (evalc-1 refused for `canary-1/canary-1`), arena-10.md line 76; process-proposal branch-ref-check (artifacts/trial/lib-1-recipe-pwa-2.md). Same slip in three runs, twice in one.
- **A session's kept branch is `<its own session id>/<branch name in its clone>`.** `repo_note` shows only the second part (build-1 note
  `['main']` kept `build-1/main`; build-2, which continued build-1 on `build-1/main`, noted `['build-1/main']` and kept `build-2/build-1/main`).
  Do not read the note as the ref. A `continue_from` builder's next ref is its own id prefixed again.
- **Before a gate job, evaluator or merger is queued, the lead writes the expected ref and head sha** (from the builder's final message or
  build-notes) in its decision or request. The job's status `commit` must equal that sha before anyone evaluates or merges on it; if not, the
  job did not run for this commit. A steward decision that names a branch derives it from the rule and the session id.
- **Change runs: baseline on the old main (v19, on trial).** QA runs its suite as a job on the old main before the build is gated; the lead
  records which failures are expected (each tied to a ledger row). The evaluator and acceptance cite that job as the evidence that "must keep
  working" rows are unchanged. (change-test-1: qa-1-job-1, 42 pass / 49 fail, all explained; accept-1 relied on it.)

## Builder test scope and signed inbound events (v20, on trial)

Source: records/notes/tracker-1.md (lines 28, 70); status/build-1 and build-3 commands.jsonl; job-suite-1..3; review-2 R2-1; mut-1 M4; process-proposals builder-skip-full-suite, inbound-event-tenancy-row.
- **Builders run their own rows, not the full QA suite.** The builder's prompt says: run the test files for the rows you touched plus your own
  `npm test`; the full QA suite runs once per commit as a launcher job and the lead hands you its result. (tracker-1: build-1 ran the 105-test
  suite in-session (155 s) minutes before job-suite-1 ran it on the same commit; build-3 ran it 2+ times, 157 s and 156 s, before job-suite-3.)
  Watch: the job's first fail count (tracker-1: 6, 1, 0) must not rise.
- **Tenancy rows with a signed inbound event add a cross-org example.** When the ledger has a tenancy row and a provider-signed inbound
  path (webhook), QA's tests and the evaluator's row list include: a validly signed event for org B naming an object id of org A changes
  nothing of A's. The mutation step mutates the lookup that resolves the object (drop the org scope) on that path too. (tracker-1: a signed
  Globex event flipped an Acme invoice to paid on 9e1b8e3; only review-2 found it; mut-1 killed the HTTP-path mutant but not the webhook one.)

## Skipped QA files, QA dry run, user-wait time (v21, on trial)

Source: records/notes/tracker-change-1.md; artifacts/decision/steward-2.md; artifacts/tests/triage-qa-2.md; status/job-suite-1, suite-2; process-proposals builder-whole-suite-or-state-skip, qa-first-draft-failures-and-suite-time, separate-user-wait-from-intake-time.
- **A builder that skips QA files says so.** Its final message and build notes list the QA files it did not run and why (v20 lets it skip). The lead
  runs the whole suite as one job on the commit before eval, as before. Measure: no round where a skipped file first fails at the gate; the
  steward does not have to dig the skip out of the command record. (tracker-change-1: build-2 ran 5 files, steward-2 had to infer that ui,
  forms, safe, mobile, keep and remind were skipped; suite-2 passed 89/89.)
- **QA's dry run is the whole suite in file order, and each test creates its own data.**  (v22: only when a real build exists to run against; blind QA, see the v22 section.) No test depends on rows, users or ports another
  file left behind (a removed user, a seeded name, a migrations table in row counts, a random port). Time claims in the QA README come from
  a job's `seconds`, not an estimate; leads size mutation caps from that. Measure: the first suite job's first-fail count, with at most 2 test
  faults (tracker-change-1: 10 first-fails, 9 of them test faults after five per-file dry runs; README said ~7 min, jobs took 199-224 s).
- **User-wait time is not run time.** Time between a `question` artifact and its answer file is excluded from stall and "main has not moved"
  judgments by leads and stewards, and run notes report active minutes and waiting minutes separately. (tracker-change-1: ~112 of "127 min
  of intake" was the user's answer; both stewards quoted 127.) Measure: steward decisions cite active minutes.
- v20 stays on trial: tracker-change-1 first-fail count was 10 against 6 at tracker-1, but 9 were QA test faults that v20 does not touch,
  and the signed-inbound-event row held (accept-1 spot check). The builder-time measure is not comparable (different task). One more run needed.

## Prompt read-back, QA fault ruling, mutation evidence (v22, on trial)

Source: records/notes/hex-tactics.md; artifacts/decision/lead-1-prompt-fault.md; artifacts/decision/steward-2.md; status/mut-1.commands.jsonl (one `python3: command not found`); process-proposals hex-tactics-prompt-check, hex-tactics-qa-fault-ruling, hex-tactics-mutation-evidence.
- **Read back every request before leaving it.** After writing a request (quoted heredoc, v11/v17), the lead greps the file for each command and row id its prompt must name (e.g. `npm run smoke`, `npm run bot`, the builder's own-rows test scope of v20). If one is missing, start the request again under a new id, queued behind `after_sessions` so nothing was consumed; never edit a queued file (v17). Measure: no request in a run misses a named command. (hex-tactics: an unquoted heredoc removed two commands from build-srv and build-bot; build-bot proved only against a stand-in until round 2.)
- **A builder's "the test is wrong" is a claim, not a ruling.** When a builder says QA tests fail through test faults, the lead sends the table to QA by `continue_from` (~$0.13) and runs the suite job on QA's corrected tests at the same sha, in parallel with the gates. Do not accept the builder's self-clearing. (hex-tactics: build-srv-2 called 9-10 of 11 failures test faults; qa-2 fixed 11 for $0.13 and suite-srv-2b passed; no row hidden.)
- **Blind QA with a stub expects about 10 first-fails.** When QA writes in parallel with builders without a real server, record that ~10 first-fails are expected (hex-tactics 11, tracker-change-1 10) and measure the QA-fix round's count instead of the "at most 2" target.
- **Mutation sessions leave evidence and use only what the image has.** The mutation role writes the mutant list (file:line, diff, result) and its harness script to `artifacts/mutation-report/<id>/` so acceptance can re-run any survivor. For node products the prompt says use node only (the hexnode image has no python3) or the toolchain installs python3. When a survivor maps to a row a gate already failed once (hex-tactics m22, replayFormat, found by eval-1), the lead queues the qa gap-pass `continue_from` (~$0.25) instead of skipping it. Measure: acceptance re-runs a survivor from the report.

## Parser fix rounds, hostile-input rows, priced last fix, local models, lead handoffs (v23, on trial)

Source: records/notes/mdn-1.md; process-proposals mdn-1-fix-round-parser, mdn-1-ledger-hostile-rows, mdn-1-steward-cap, mdn-1-local-models, mdn-1-lead-handoffs.
- **A fix round that rewrites a scanner or parser needs a regression oracle.** The fix prompt says "keep behaviour on well-formed input" and requires a differential or property test against a simple reference (slow reference parser or the pre-fix version on a generated corpus), the adversarial perf inputs, and a regression test per earlier finding. Its gate is an opus review of the diff plus the suite; a black-box eval does not replace it. (mdn-1: each of 3 rounds on lib/parse.js introduced a new defect; evals passed three times over review blockers.)
- **Hostile-input row.** Intake adds to every ledger that parses user text one row: malformed or hostile input gives the same result as the sibling well-formed input, with no hang and no silent loss; fixture holds stray quote/angle/paren/bracket characters, one very long line and a long run of one delimiter. QA writes a test from it. Mutation is re-run on the final sha when the last fix round touched code the mutation covered. (mdn-1: F1 reached main because no row named it.)
- **Steward cap may allow one priced fix.** Keep the cap on rounds, worded "no build-N for new findings; a single scoped fix of a blocker found by the last gate is allowed if the lead records its price (the previous build's cost is a good estimate) and adds a regression test". A merge over a reviewer's DO NOT MERGE records that this price was considered.
- **Local models: short structured tasks only.** Votes and tie-breaks off the critical path. No prose or code review until a trial passes with a wall-clock cap. A local trial request has `budget_usd` at most $0.5, the lead states a stop at 20 min, and no second local trial is queued before the first ends. Counted cost of a local session is a price guess; read it apart from cloud spend. (mdn-1: panel held 10/10 but 80x slower; interp-3 and review-local-1 produced nothing.)
- **Fewer lead sessions.** A lead hands off or continues only at a real wait point (a gate pending on after_sessions). Housekeeping (writing gate-N, recording a trial result) is done before the lead ends. Measure: leads per run and their cost against mdn-1's 9 leads, $6.43. Sonnet leads for pure ordering are not yet tried; a lead may choose it with `trial: true`.


## Time-dependent rules, merge verdict sha, job refs, priced fix scope (v24, on trial)

Source: records/notes/home-care-1.md; process-proposals home-care-1-clock P1-P4.
- **Move the clock.** For any row with dates, windows or repeats (due dates, expiry, retry, reset), the QA, evaluator, review and regression-test prompts list the case "event on day N, same action on day N+k". A fix round's prompt says the same, and a reviewer's proposed fix for such a rule is not exempt: its regression test must move the clock past the event. A lead that re-measures a time-dependent row names the time case, not only the row id. (home-care: R2-1's fix became B3-1; eval-3, review-2's test and build-3's test were all same-day.)
- **Name the verdict before ordering a merge.** A steward or lead ordering a merge names the evaluator verdict artifact and checks its commit equals the merge sha; if it differs, an evaluator is ordered first. The seed merger needs a verdict for the exact commit. (home-care: steward-2 skipped an evaluator; lead-5 added eval-3, $0.31.)
- **Job refs.** Take the ref from the builder's repo_note literally, longest chain name first (e.g. build-3/build-2/build-1/main). Put the expected sha in the request's reason and compare the job status `commit` to it before citing the result. (home-care: job-suite-6 ran on the previous commit; three ref slips in total.)
- **Priced fix is not limited to abuse paths.** The v23 single priced fix may cover a defect on a common user action of a must-row, not only abuse paths; the lead records its price and the regression test. A steward cap or a user prompt saying "no build-N" still binds; the lead then records the price of the unused fix in the residual decision so acceptance and the user can weigh it. (home-care: KNOWN-1 had a under-$2 fix and test, unused.)

## Merge line follows the ledger, wake point, steward no-news, extreme valid values (v25, on trial)

Source: records/notes/home-2.md; artifacts/verdict/eval-2.md line 54 (MERGE with FAIL on N12), accept-2; process-proposals home-2-merge-line-vs-ledger, home-2-no-lead-chain, home-2-steward-spacing, home-2-valid-extreme-values.
- **The merge line follows the ledger, not a round label.** The lead's gate prompt gives the evaluator the ledger's row-by-row Must/Should/KEEP map. A FAIL on any row or clause the ledger marks Must or KEEP, whichever round built the code, makes the line DO NOT MERGE. So does a FAIL where one request takes the server down, on any row. A merger that still merges copies the FAIL into its notes. (home-2: E-1 hang, N12 is Must in the ledger; eval-2 ruled MERGE because the clause sat in the Should round.)
- **One wake point before an unattended merge.** A lead that queues eval then merge in one chain and ends either queues a short lead continuation (ceiling $0.4) with after_sessions on the eval, ahead of the merge, or makes the merge request wait on an `after:` file the lead writes. A lead that leaves out a gate job writes in its decision which check it gave up and its price. A job may use after_sessions and the ref `build-N/main`, so it can be queued unattended. This is the "wait point" v23 already allows.
- **A steward with no new evidence ends at once.** If nothing has finished since the previous steward (no build, verdict, merge; spend moved only by that steward), it writes a one-line decision and stops. (home-2: steward-3 started 0.5 s after steward-2, cost $0.19, said it added nothing.) Waking is the launcher's; the user may add a minimum gap there.
- **Hostile-input fixture includes valid extremes.** Add the largest and smallest valid date, count, length and year, and one loop-bound check on any code that steps through dates or counts. When a Should round has no QA, the lead names which hostile rows the evaluator must run. (home-2: `due:"9999-12-31"` with a weekday repeat froze the server; all malformed-input lines passed.)
- **Amends v24 priced fix:** when the unused fix price is recorded, also state the budget left (left_usd) so the user can judge it. (home-2: $2.07 recorded, $1.43 left.)

## Priced gaps, evaluator-requested review, crash rows, sh jobs, KEEP data, intake in the plan (v26, on trial)

Source: records/notes/home-3.md; process-proposal home-3-priced-gaps.
- **Price a toolchain before dropping a row for a missing tool.** Before "not built / not measurable for lack of X" (a browser, a database, a compiler), the decision states the price of a `toolchain:` image that adds X (one build, reused) beside the price of dropping the row. (home-3: Q7/Q9 dropped for no Chromium, never priced.)
- **Review when the evaluator asks.** If a verdict says "pair with a code review" and the run has a cleanup, lock, restore or similar row, the lead orders a review or records its price and the price of the defect class it would find. A sonnet source-reading review on a short file list (about $0.3) is the cheap option. Declining for budget is allowed if the price is named. (home-3: both evaluators asked; declined at about $0.8; Q8's cleanStale miss was visible in source.)
- **Crash and cleanup rows are tested with a real killed process.** The builder's prompt for any crash, kill, restore or stale-file cleanup row says: kill a real process with -9 on a realistic file, then list every file in the directory; fabricated names alone do not count. (home-3: Q8 journal/-wal/-shm siblings.)
- **Jobs run under sh.** A job command needing bash syntax (PIPESTATUS, arrays, `[[ ]]`) is wrapped in `bash -c '...'`. (home-3: base-1 exit 2 on a clean baseline.)
- **KEEP rows name their evidence at freeze.** A KEEP row says where its data or earlier tests come from and that the run mounts them, or is marked "unmeasured: user hand-check" before the freeze; the lead checks the mount in org. (home-3: KEEP-1 unmeasured.)
- **Intake is in the org plan.** The org budget plan lists intake spend so far, so the Must, Should and closing split is honest. (home-3: plan about $5, intake had used $3.3.)

## Failure-first job output, labelled stricter bars (v27, on trial)

Source: records/notes/beamline.md; process-proposals beamline-job-output-order, beamline-fix-round-bar.
- **Suite jobs print failures first.** A suite job command prints `not ok` lines with their details first (or uses a failure-only reporter), `ok` lines last or not at all, and the totals line at the very end, so the 16k output cut cannot hide the failures. Keep the totals so a passing count is still citable. (beamline: job-suite-1, 276 tests, 15 failures cut by the cap; job-suite-1d re-run needed before lead-2 could rule.)
- **A stricter fix-round bar is labelled.** When a lead sends a fix round a bar stricter than the ledger, the ruling says "scope beyond the ledger", and the gate prompt gives the evaluator the ledger's text as the merge line, so the verdict is not bent by the stricter bar. At freeze, a ledger row naming "a level" or "a screen" says which set (all, or a sample). (beamline: lead-4 wrote "G4 every screen", ledger said "a level"; eval-2 said DO NOT MERGE on it.) Not adopted: any rule that the stricter bar blocks a merge.

## Gate prerequisites, merge condition a merger accepts (v28, kept)

Source: records/notes/dedup.md; status/eval-2.json (image ceres-session, no toolchain, all rows NOT-RUN, $0.30), status/merge-1.json (refused); process-proposal gate-prereqs.
- **Check a gate's prerequisites before queueing it.** Compare the prompt with the role's `reads` and tools: name no artifact the role does not mount (the evaluator does not read artifacts/review; put the repros in the prompt or a mounted artifact), and copy `toolchain:` from the build request to every gate session that has no job tool (v11 already said so; dedup eval-2 still missed it, so the lead checks it in the request file before writing it).
- **Write the merge condition as evidence a merger accepts.** The merge prompt names a verdict (or commit-matched suite and lint jobs plus a review) naming the sha. Do not queue a merge "only on eval-N PASS" unless eval-N's request has been checked as above. A gate that cannot run is reported and re-queued at once, not discovered after it ends.
- **A binding steward decision that relaxes a gate is copied into the merge request**, with the verdict that replaces it, or a verdict session that can run is started. A decision cannot stand in for a verdict (dedup: steward-3 relaxed eval-2, merge-1 correctly refused, main never moved, acceptance void).
- Not adopted: the idle-gap alert (cause not established in records) and reviewer-ceiling changes (untested sonnet review); a lead may try them with trial: true.
Restore history/practice-v27.md (or this section) if a run on v28 shows the prerequisite check adding a session or delay with no gate failure avoided, or a merge condition written this way letting a merge through that the ledger's line forbids.

## Search work, kill by PID, continue_from pricing, limit check (v29, on trial)

Source: records/notes/beamline-change-3.md; steward-1; status/build-lv-1.json (opus, $4.50, exit 143, 0 commits), status/build-kb-1.json and build-kb-2.json ($1.85, then $2.15 on a $1.4 ceiling); process-proposal retro-3-structural-search-and-caps items 1-4.
- **Generate-and-filter work is not done in a session's conversation.** Two runs on two models (sonnet in beamline-change, opus here) spent a whole ceiling searching in-session despite a written ban. The lead splits it: a script session writes the generator and checker, the searches run as $0 jobs. The prompt requires a commit within 15 minutes and after every change (a session with no commit is worth $0 if killed), and no in-session command over 30 s.
- **Never `pkill -f` or `pgrep -f <pattern>` in a session**: the pattern is in the session's own command line, so it kills its own shell (build-lv-1). Record a PID (`$!`, a pidfile) and kill that.
- **Price `continue_from` with its inherited context.** Ceiling = the predecessor's cost x about 1.2 plus the new work; for a small task start a fresh session. Never set it below the predecessor's cost.
- **After a user raises a limit, check `status/teams.json` before planning on it.** If the run budget there differs from policy/limits.yaml, write a decision stating which figure the plan uses and why, and report the difference to the user (the launcher applies the raise, not an agent). In this run the raise was absent from teams.json and the lead dropped a round it had been approved for.
- Not adopted: the QA "report by 70% of budget" rule with a $2 floor, and "gate a good candidate before another build round" (one run each); a lead may try them with trial: true.
Restore history/practice-v28.md (or this section) if a run on v29 shows a script session plus $0 search jobs costing more than the in-session search it replaced with no better yield, or the continue_from ceiling rule making a resume cost more than a fresh session.

## Where to request records/library sessions; budget asks (v30, on trial)

Source: process-proposal retro-from-run-level (dedup-change-1); status/retro-1.json and status/lib-1.json (both refused: role writes records/notes and library/roles outside team `build` writes ['artifacts','repos/dedup'], requested by lead-5; the user had to restart them as retro-1b and lib-1b); status/lead-1.json and status/steward-1.json (refused: ask above what the run had left).
- **A role that writes `records/` or `library/` (retrospective, librarian) cannot be requested from inside a sub-team** whose writes exclude those paths. Request them from a session in the `run` team (intake or run-level lead), or give the sub-team `records/notes`, `library/roles`, `library/process` in `new_team.writes` when it is created. A lead that finds its team lacks them says so in its handoff.
- **Check `status/teams.json` `left_usd` before every budget ask** (new_team, sessions, steward) and ask for no more than is left.
- Not adopted: "QA runs each new test against a hand-written trivial-correct model before handoff" (one run, 4 of 80 tests faulty, no comparison; overlaps the v22 QA dry run); a lead may try it with trial: true.
Restore history/practice-v29.md (or this section) if a run on v30 shows a sub-team given records/library paths writing outside its task, or an extra session spent on the routing with no refusal avoided.

## Toolchain smoke job, no lead waits on advisory jobs, builder branches, Must/Should ledger check, job template (v31, on trial)

Source: records/notes/beamline-change-4.md; steward-1..7; status/job-base-1.json (pw image `npm ci --offline` died, same as records/notes/arena-7.md); lead-3/lead-4 handoffs; status/lv-search-*.json (5 refused); status/lvr-levels.json (sh "Bad substitution"); accept-1 T-1; process-proposals bl4-p1..p5.
- **Smoke-test a toolchain before anything depends on it.** Whoever writes a toolchain queues, as its first action, a no-model job on that image running the product's real tools (e.g. `node -e "require('playwright')"`, eslint, tsc, one trivial test) and printing INSTALL-OK. No builder or plan step starts until it printed. Bake `node_modules` into the image and check the lockfile; do not restore from a copied npm cache at job time (failed in two runs).
- **A lead continuation waits only on jobs that gate its next decision for that line.** Advisory or comparison jobs never gate a lead (lead-3 waited on a 60+ min job, lead-4 on advisory jobs; each cost 30-60 min). Submit every independent line's jobs in the lead's first action, queue a verifier per line, and end. Prefer jobs of 45 min or less (dates, TZs, keyboard, npm test, levels as separate jobs); a killed job is not a product failure.
- **A builder does not request jobs on its own branch** (branches exist only after it ends; five jobs were refused). Its prompt says so; it ends with a build-note naming the commit sha and the kept branch `<session id>/<branch>`; the lead submits jobs afterwards. A `continue_from` session's kept branch is named after its own id (e.g. `lvf-1/lv-2/lv-1/main`): the build-note states it exactly.
- **Ledger review: a Must row may not need anything that lives under a Should.** For each Must row the reviewer lists the artifacts, flags and builds it needs and moves any under a Should into that row or marks that part conditional (row 2.2 needed 3.1; found only at acceptance).
- **Evidence the ledger asks for by job on the merge candidate is queued by the lead on the merge result** (after_sessions the merger), not left to acceptance. The merger has no job tool and its in-session suite may exceed its timeout; the lead's job gives the merge commit its verdict.
- **Job command template:** `bash -c '...'` (v26), each step printing `<NAME>-EXIT $?`, the HEAD sha, INSTALL-OK and the test count.
- Not adopted: a known-good Dockerfile kept in the library (it holds roles and practice only; copy it into the run's toolchain artifact); job `ref` as a bare sha (unverified that the launcher accepts it); a `job-evidence` artifact per job (one run); "a lead never idles" as a hard rule beyond the above.
Restore history/practice-v30.md (or this section) if a run on v31 shows the smoke job adding a session with no defect found, a lead ending without verifying a gating job's result, or the Must/Should check changing a ledger row the user approved without a recorded reason.

## Kept branch from repo_note, job timeouts, priced fix round, early merge of green lines (v32, on trial)

Source: records/notes/beamline-change-5.md (main never moved, $20.97, 8 requests refused, j2-pw killed with no output, lead-4 short by ~$1.7 for a fix round); steward-3 and steward-5; process-proposal beamline-5-chain.
- **The kept branch is read from `status/<builder>.json` repo_note, never from build notes or assumption.** It is `<id>/<cloned ref>` (bl-int cloned bl-lv/main, kept `bl-int/bl-lv/main`; its notes said `bl-int/main` and were wrong). The lead copies the exact ref into the handoff before queuing any job, kit or session on it. This overrides the v31 line that trusts the build-note.
- **Every $0 job runs under its own `timeout N`** (N below the job kill, 45 min or less) and prints partial results as it goes. Split browser suites per file or engine so one hang costs one slice (j2-pw ran all suites and engines in one command and left six rows with no evidence). Rows left without evidence by a killed job are reported as unmeasured, not failed.
- **The plan reserves a fix round with its replay.** If the ledger has playtest, judge or browser rows, a FAIL costs the builder continuation, the replay of kit, testers and judge on the fixed sha (about $2.4 here), the eval, and end steps. The lead states this reserve in the plan and shrinks scope before building if it is not there. Do not order "no fix rounds": that makes any FAIL terminal. (Complements v24's priced last fix.)
- **A merge point before the end.** When a line passes its own gates and has a verdict naming its sha, the lead has it merged without waiting for the other lines (bl-dy and bl-sh were green and unmerged while a late FAIL zeroed the run). Full-run ledger rows still need the full verdict. The steward flags it at its first check when the plan has one merge at the end and builds are done.
- **Generative builders (levels, QA tests):** the prompt requires build-notes committed early and at each milestone, so a ceiling stop leaves notes. Known-red tests (obsolete or stale) are fixed in the integrator's prompt, not left for the eval.
- Not adopted: raising ceilings above past averages (one run; a lead may try it with trial: true).
Restore history/practice-v31.md (or this section) if a run on v32 shows an early merge of a sha whose verdict did not cover its ledger rows, a timeout wrapper hiding a real failure as unmeasured, or the fix reserve preventing a build the ledger required with no FAIL happening.
