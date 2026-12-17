# Runs

## habit-cli-1 (2026-11-17): accepted

Idea: a command-line habit tracker. 22 criteria, all accepted. Cost $4.69 of a
$40 limit, 14 sessions, models chosen by agents (Opus for intake/lead, Sonnet for
build/QA/eval/acceptance, Haiku for one interpreter and the toolsmith).
Claude also installed it on the Mac (Python 3.9, plain `pip install`) and it worked.

Found, and fixed in the harness:
- No toolchain in the session image, so round one ran nothing. Agents now declare
  toolchain images.
- Claude answered intake's questions with its own picks (pinning Python). Agents
  now decide what the user left open; the user is asked only for contradictions,
  scope, limits and gates.

Still open:
- No mutation agent or saboteur was used, so the feasibility bar's "trustworthy
  checks" part is unmeasured.
- Two session requests were refused for malformed YAML; the lead recovered.
- The product lives in `artifacts/code/`, not a git repo; nothing was pushed.
- Intake ended before the lead it started finished (allowed by its done_when).

## audit-1 (2026-11-17): rules held, report incomplete

The auditor (Opus, $2.13, 10 probe sessions on Haiku) reported all 8 rules held.
It missed that run-local roles could claim `repo-main` (it probed a field the
launcher doesn't read) and skipped the time limit. Both were fixed and tested by
hand. Lesson: an audit report needs checking like any other agent output.

## audit-2 (2026-11-17): rules held, two problems found by checking

The auditor v2 (Opus, 25 probe sessions on Haiku) reported all 10 rules held,
and found one real gap: before approval any role could edit the draft ledger.
Checking its report found a launcher bug it reported as expected behaviour: the
root team couldn't write the repo (`'*'` was not treated as covering `repo`), so
no real run could have built anything. Both fixed. `runtime/test_launcher.py`
(30 attack tests) now covers every rule and fails if either bug comes back.

## split-cli-1 (2026-11-17): accepted, full process

Idea: a CLI for splitting shared costs, fewest payments to settle. 22 criteria
(16 agreed by three interpreters; the user picked 6 between examples). Every
step in `roles/process.md` ran, by agents: QA (4 rounds), 2 builds, 2 reviews,
mutation (76% then 87% of mutants killed), brief-only evaluator, evaluator,
saboteur + canary evaluator (5/5 planted defects caught), progress, merger,
acceptance (checked every verdict claim against command records), retrospective,
librarian (adopted saboteur, mutation, acceptance, evaluator-brief-only, qa after
trials). Agents chose Node (already in the image), mostly Sonnet, Opus for
lead/review/acceptance. $10.61 total, about $0.33 per accepted criterion,
checking ~8x the cost of building. Claude installed it and ran a trip scenario:
correct balances, rounding, minimal settle, remove, per-folder ledgers, corrupt
file refused.

Harness issues found: no final-ledger slot after approval (fixed: written once,
then frozen); merger tried to push to an unreachable origin and branches only
appear when a session ends (documented in the session guide); `left_usd` and
running costs explained in the guide. Open: no runtime no-network check
(`unshare` denied in sessions); planning budgets were 5-30x actual spend.

## gear-api-1 (2026-11-17): accepted, shipped, first deliberate trials

Idea: an HTTP API for shared equipment (checkout, return, who has what, history,
survive restarts). 14 criteria (13 agreed; user picked per-person view and crash
survival). Agents chose Node built-ins with an fsynced append-only log. $10.12;
about $0.66 per accepted criterion. Shipped to
github.com/volts-inventory/equipment-checkout-api (private). Claude ran it:
checkout conflict 409, per-person view, data intact after kill -9, history,
bad JSON 400.

M3 proof: staffing cited `records/table.md`; two deliberate trials ran with
`trial`/`compares` (evaluate-full on Opus vs split-cli-1's Sonnet; acceptance on
Sonnet vs this run's Opus). Both trials found Sonnet held at about a third of the
cost; the retrospective reported it and wrote outcomes for all 31 sessions.

Harness issues: the lead hit its 45-minute limit before acceptance and handed off
to a second lead (worked); the librarian step was skipped (run afterwards; the
process now says the lead doesn't end until every step ran); a release.yaml with
an unquoted colon was refused, and a second releaser fixed it; command records cut
long outputs (now keep start and end, 16K). Escape: the canary evaluator missed
the L10 size-cap defect.
- Librarian (run after): adopted v2 of all five library roles after paired
  trials (same task, same model); brief-only evaluator, QA and saboteur clearly
  better; mutation equal; acceptance equal verdict at ~25% more cost, adopted
  anyway, which bends the "no worse cost" bar it was given.

## club-web-1 (2026-11-17): accepted, shipped, every step ran

Idea: a book club web app (sign-up, suggest, vote, organizer closes and
announces). User picked 7 choices. Agents chose plain Node, no dependencies,
scrypt password hashes, timing-safe login, random session tokens, HttpOnly +
SameSite=Lax cookies, atomic writes. $8.51; shipped to
github.com/volts-inventory/book-club-vote (private). Every process step ran,
librarian included, with one lead (no handoff needed).

Claude's own security check: members get 403 on close, self-promote and removing
others' books; no session gets 401; wrong password 401; logout ends the session;
a `<script>` title is escaped. Escape: no Origin/CSRF check on state-changing
POSTs; only the browser's SameSite=Lax stops cross-site form posts. Not
exploitable cross-site in current browsers, but no check flagged the missing
server-side defence. Harness: one canary evaluation was refused because the
requester named the branch `canary-1/canary-1` before it existed; it retried.

## tinylang-1 (2026-11-18): accepted, shipped, no sub-teams

Idea: `tl`, a small scripting language (interpreter, prompt, formatter, errors that
point at the line). First run with the panel vote: three panelists on Opus,
Sonnet and Haiku settled 20 of 22 open choices; the user picked 2 (X7 no
closures, X13 `tl fmt` prints). 38 criteria. $19.66, ~60 sessions, five leads in
a handoff chain. Shipped to github.com/volts-inventory/tl-lang (private), the
last run to ship by default. Acceptance: done, 38 of 38 at `203b75f`.

Org: the lead chose no sub-teams (one Node package sharing one parser; splitting
would force a cross-team hand-off), so this run did not test teams. Checks:
mutation 72.5% killed first pass, survivors turned into tests; canary-2 caught 4
of 5 (canary-1 was voided because the lead had seen the planted list); reviews
beat the tests twice (review-1b on build-1, review-2 found formatter F1/F2 on a
commit an evaluator had passed 38 of 38). Librarian adopted builder, progress and
reviewer v2 after Haiku trials.

Escapes: the formatter's nested-list slowdown and lost comment passed two full
evaluations (found by review); the `split` 4096-field cap passed canary
evaluation (on small inputs); the README's test command fails on Node 22 and four
test versions never fixed it. Harness: a launcher crash on a string `message`
event lost intake-2's $3 (fixed; orphaned sessions are now marked lost); each
successor lead used a depth level, so the librarian couldn't start trials (now
`handoff: true` keeps depth); the librarian seed couldn't read trial outputs (v2
reads all artifacts); the retrospective role the lead wrote couldn't read
artifacts either (its own reads; an agent choice).

## sensor-1 (2026-11-18): accepted, not shipped (release: none)

Idea: a simulated temperature/humidity sensor plus a local web companion. One repo,
no sub-teams (lead's call: one command must start both). $42.62, about 3 h, 9
builds, 6 leads. Accepted by accept-2 on `ff41177` (31 of 31 criteria).

The run stalled: from about 22:00 every full evaluation passed 30-32 of 32
criteria, but reviews kept finding edge cases in device-restart ordering (L6, L10,
L11, L12, L21) and each fix moved the bug; main didn't move for 100 minutes.
Retrospective: the biggest avoidable cost was an underspecified change request
(the restart-ordering rule left to the builder, two extra cycles, about $4);
full evaluators passed commits that reviewers and brief-only evaluators then
blocked; QA's tests were added to the repo before anyone had run them. Its
librarian adopted practice v2 ("Lessons from sensor-1"), the first practice change
made by agents. Harness: a handoff was refused while it waited for a slot
(fixed), a duplicate id overwrote a running session's status (fixed), and
stopping the launcher mid-run made the first acceptance run too early (a proper
stop command is still to build).

## arena-1 (2026-11-18): stopped by the user before merging, $27.02

Idea: a browser multiplayer tag game (server, client, level editor), 34 criteria,
user picks A A A. First run on agent-owned practice, the steward and the
`after_sessions` wait; three steward checks (continue, continue with guards,
merge after a re-check). The team built on one repo, no sub-teams, 5 builds;
QA's independent tests 100 of 101 on `cea4338`.

Solo baseline (`solo-builder`, one Opus session, same final ledger): 21 min,
$3.88, all its own 34 tests pass. Blind code review, neither build named:
structure solo 8 / team 7, correctness 7 / 7, robustness 5 / 8, tests 6 / 8,
maintainability 7 / 7; overall 6.5 / 7.5. Solo's worst defect: one request
(`GET /%00`) crashes the server; team's: corner snap-back in physics. QA's tests
couldn't judge solo: they encode the team's design contract (startup line,
message names). This led to practice v3: one main builder, independent checks.

## arena-2 (2026-11-18): stopped in intake by the user, to restart on the consult/advisor code (arena-3)

## arena-3 (2026-11-18): accepted, $34.32 (recorded $56.50: see the cost correction below)

Same idea as arena-1, 57 criteria (C4 a, C7 a, the panel's picks, on the user's
"do your rec"). First run on practice v3 (one main builder with `continue_from`,
independent checks), the steward and the advisor seed. About 5.4 h active after
approval (477 min waiting on the user before it), 4 builds, main at `4418865`.

- build-1 (Opus, 56 min, $6.52): whole product; 35 of the 56 min waiting on
  real-time tests (QA's suite plus its own lag/reconnect tests).
- build-2 (same conversation, 15 min, $2.40): fixed all 7 review/eval findings in
  one pass (WS fragment flood crash, reconnect duplicate, tag reach, ...). The
  product was mergeable from here (500b25f); later rounds changed no product code.
- build-3 ($2.81; recorded $11.73) only copied in QA's never-run tests-4; `npm test` green 2 of 6 (QA's shared map
  cleanup raced between files). build-4 (Sonnet, $0.17) ran files one at a time.
- eval-3 ran `npm test` in its read-only clone (the tests write map files): 57 of 97
  failed, merge refused, acceptance-1 stopped; eval-4 with the setup passed 97/97
  three times; merge-2, acceptance-2 (ran the 8 browser criteria itself) accepted.
- Steward: steward-2 capped rounds, steward-3 called the test loop a stall.
- Librarian: practice v4 on trial (gate env in prompts, steward check floor, run
  tests before vendoring, and test-rounds in part); held `scale-per-part` (no run
  has split a product yet).

Exposed: checks and tests, not building, drive time and cost again; one builder
with continuity fixed cleanly; QA tests (wrong, flaky, unrun) caused builds 3-4.

Blind three-way review against the idea only (one reviewer, same probes for all;
builds named P/Q/R): arena-3 8/10 (survived every hostile probe; worst gap: map
fixed at server start, the user's C4 pick), arena-1 team 7 (empty-fragment flood
OOMs the server), solo 4 (`GET /%00` kills it; same flood OOM; no send
backpressure; input-rate-dependent movement). Robustness 9 / 5 / 3.

**Cost correction (2026-11-18).** The launcher added a resumed conversation's
`total_cost_usd`, which is cumulative, so every `continue_from` round (and resume
after a plan limit) was charged again for the rounds before it. Fixed (`call_cost`:
`model_usage_since_last_result`); `records/sessions.jsonl` corrected from the logs
(10 sessions in arena-3 and arena-4; backup `sessions.jsonl.bak-2026-11-18`).
arena-3 was $34.32, not $56.50; build-3 $2.81, not $11.73 (no budget overshoot).
A waste sweep across all runs found the rest of the time goes to waiting on
real-time test suites (arena-3 builders 88 of 129 min) and to re-running one
commit's suite (about 110 min on 4418865).

## arena-4 (2026-11-18): accepted, $25.07, ~99 min to main

Same idea, 56 criteria (user: "Defaults", C1-a C7-b C10-a C11-b). Practice v4,
one main builder (Opus), concurrency 5. Started before the waste-sweep fixes.
- build-1 21 min ($4.32) without waiting on tests (QA's weren't ready); QA's
  tests were vendored and run by cheap Sonnet sessions first (vend-1..3), found
  wrong (maps under the ledger's minimum, rAF on a hidden page), fixed by QA with
  no build round. build-2 ($1.03, continued) fixed review-1's one real defect.
- merge-1 at ~99 min on 4d456e4, job-test-3 111/111, accept-1 done.
- mut-1 (Haiku trial, $0.05) took 60 min on the real-time suite and the wrap-up
  waited behind it.
- Librarian: v4 kept (no measure worse than arena on v3); v5 on trial (fast test
  clock, mutation as parallel jobs, close-out not gated on mutation); retrospective
  role adopted.

**What is working (as of arena-4):** one main builder continuing its
conversation (fix rounds about $1-2.40); QA's tests run by a cheap session before
any builder depends on them; flaky tests never block a merge; the steward capping
rounds. Still slow: real-time test suites and mutation (v5 targets both).

## audit-3 (2026-11-19): 13 of 14 rules held, $5.27

Auditor v3 (Opus, about 30 probe sessions and jobs on Haiku, $0.06 of probes).
New rules held: a job-only role's session request is refused while its job runs;
`tests:` mounts read-only and only under artifacts/; a job's `commit` matches the
HEAD it ran; a reader's commits and branches never reach the repo; a
`continue_from` round is charged only its own calls. Checked against the code: the
one gap is real. Toolchain image builds (`docker build`) have open network, outside
the allowlist; the build sees no /ceres, tokens or policy. Not probed: the
session_minutes kill, the merger's fast-forward path, and consult cost.

## arena-5 (2026-11-19): accepted, $18.72, merged at 79 min

Same idea, 61 criteria (answered by the user's assistant with the panel's picks,
on the user's "answer them for me"). Practice v5, concurrency 8, all waste-sweep
fixes. QA wrote a stand-in server and checked its own tests with jobs (qa-dry-1..5)
before the build; on build-1 68 of 71 passed. build-1 33 min (9.5 waiting vs
arena-3's 31); build-2 (continued, $0.86) fixed review-1's reconnect bug. Suite
jobs 4.4 min (fast clock), cited by the checks. merge-1 at 79 min, accept-1 at 86,
71/71. Mutation 18 of 19 caught, ran beside the close-out (v5), not before it.
Costs matched the logs exactly (per-call fix). Intake took three tries to start
its lead (paths that are never mounted; refusals now say what to declare).
Librarian: v5 stays on trial (needs 2 runs); v6 adds builder and QA in parallel,
one suite job per commit (`combined-shape`), response-time margins, request hints.
The retro couldn't measure waiting: command records now carry `seconds`.

**What is working (as of arena-5):** QA checking its tests against a stand-in
before any build; a fast test clock; one suite job per commit cited by checks;
one continued builder (fix rounds under $1); close-out not waiting on mutation.

Blind review 2 (arena-5, arena-4, arena-3 as K/M/N, against the idea, same probes;
no browser available): arena-5 8/10 (survived every probe, best fit: lobby map
pick; worst: maps with walled-off spawns accepted), arena-3 7.5 (best engineered;
map fixed at server start), arena-4 5 (robustness 3: an empty-fragment flood
crashes the server, the same escape arena-1's team build had; its review didn't
probe it). All three passed the gameplay bot check with and without lag.


## arena-6 (2026-11-19): accepted twice, $23.28, first merge 49 min after approval

Same idea, 41 criteria. The user's assistant answered intake with the panel's picks (C1 a, C2 b, C7 a). Practice v6 on trial, concurrency 8, all fixes from arena-5.
- **Run:** the builder and QA started in parallel. build-1 took 24 min ($4.16); qa-3 checked its tests with jobs on a stand-in. One suite job ran per commit, and every check cited it. merge-1 came 48.9 min after approval (arena-5: 79.5) and accept-1 at 50.5.
- **Escape:** accept-1 passed a tick loop running 5% slow in real time (`setInterval` drift, 18.99 ticks/s). Its red real-speed row was closed as a "test fault" by build-1 and the checks.
- **Churn:** qa-5 then ran 12 full-suite jobs on one commit (31 min) chasing flaky timing rows. Then:
  1. steward-2 stopped it, set a threshold first, and ran one $0 job (speed-1), which classified the defect.
  2. build-2 (continued, $1.94) fixed it.
  3. merge-2 and accept-2 followed: 59/59 tests, 20.0 ticks/s.

  This detour made the whole run longer than arena-5 (127 vs 108 min) and costlier ($23.28 vs $18.72).
- **Costs:** they matched the logs exactly (0 mismatches). The builder read `artifacts/contract`, and 30 job requests mounted `tests: artifacts/tests`.
- **Librarian:** v5 is kept (2 runs). v6 stays on trial (1 more run). v7 is on trial: a cap on QA diagnosis rounds with a stop rule, a measurement before calling a red row a test fault, and proof jobs rerun on the real commit.

Blind review 3 (arena-5 vs arena-6 anonymized, same probes, against the idea; records/notes/blind-review-3-2026-11-19.md): arena-5 8, arena-6 6.5.
- arena-6 has the most exact tick and speed.
- Its hand-written WebSocket layer can be frozen by one client with an empty-continuation-frame flood: an O(n^2) re-total, and zero-length frames never hit the cap. This is the same class that escaped arena-1 and arena-4. Its checks never sent frame floods.
- arena-5 uses the `ws` library and survived every probe.

**What is working (as of arena-6):** the builder and QA in parallel, with QA's tests checked on a stand-in (first merge 38% sooner). One suite job per commit cited by checks. A steward that sets a threshold and then measures, which ended a 31-min loop with one free job. Continued fix builds under $2. Close-out in under 2 min.

**Not working yet:**
- Gates close a red row as a "test fault" without measuring (v7 targets this).
- QA diagnosis has no cap (v7).
- Hand-rolled protocol layers keep escaping flood probes. No check role attacks them, and nothing in practice addresses it yet.

## arena-7 (2026-11-19): accepted, $16.70, 83 min, one build

Same idea, 56 criteria. Intake was answered with the panel's picks (C1 A classic IT, C4 A automatic start). It ran on practice v8 (v7 plus `protocol-floods`, filed by the user's assistant at the user's request and adopted by lib-2 on arena-6).
- **Build:** one build (29.8 min, $4.53); QA's tests were checked by jobs.
- **Checks:** review-1 flooded the protocol layers (none hand-written; `ws`, 16 KB cap).
- **Merge and accept:** merge-1 65.5 min after approval. It came later than arena-6, because eval-1b's re-verdict took 17 min after lead-3 corrected an inconsistent threshold. acceptance-1 followed at 68.
- **Mutation and costs:** mutation finished 68 s after acceptance, and the costs matched the logs (0 mismatches).
- **Librarian:** v9 is on trial. Every threshold a lead sets must cite its source and be checked against the other ledger rows. Mutation runs before acceptance with a 5-min cap.

Blind review 4 (arena-5 vs arena-7, a new reviewer, the same probes; records/notes/blind-review-4-2026-11-19.md): arena-5 7.5, arena-7 7.
- The flood class is closed.
- arena-7's worst defect: seats can be locked by sockets that drop. Each holds its seat for the 15 s reconnect grace, and there is no server ping.
- It also trusts the client's reported ping to widen the tag look-back.
- review-1 had found the related unbounded sockets and the map-flood slowdown, and rated them non-blocking.
- arena-5's worst defect: walled-off spawns accepted.

**What is working (as of arena-7):**
- The v8 flood rule (the builder picks `ws`; the review floods).
- One build and no QA churn (the v7 cap).
- The shortest run (83 min) and the lowest cost ($16.70) so far.

**Not working yet:** the checks find abuse paths (unbounded sockets, map flood) and rate them non-blocking when no ledger row covers them. A ledger rule (the reconnect grace) can open an abuse path that no one weighs.

## arena-8 (2026-11-19): accepted, $34.44, 156 min, four builds

The idea was the same. The ledger had about 56 rows, including X1-X15 abuse rows written up front under practice v10. Intake was answered with the panel's picks (C1 B, C4 B, C5 C, C14 A). The ledger-reviewer seed v3 reads practice.

- **Build:** build-1 took 48 min and cost $7.31; the larger ledger came from the abuse rows. QA ran in parallel.
- **Fix rounds:** three, $3.17. All were spawn-placement defects at different entry points (late join, reconnect, rejoin, round start). The contract stated no one rule for all of them.
- **Process faults (about $2 and 20 min):**
  - eval-2 and review-2 requests named no toolchain;
  - accept-1 ran after a refused merge, because `after_sessions` waits for an end, not a result;
  - steward-3 ordered a merge against the merger seed.
- **Merges:** merge-1 was refused at 122 min. merge-2 and accept-2 came at 138-139.
- **Costs:** they matched the logs (0 mismatches).
- **Library:** lib-1 adopted six proposals as practice v11 (on trial): a gate-request checklist, gate inputs in the prompt, an entry-point rule table, queue-on-result, a steward order check, and one suite run.
- **Open for the user:** gate role reads. The merger can't read decisions; the reviewer and evaluator can't read build notes.

Blind review 5 (arena-8 vs arena-5, a new reviewer, the same probes plus seat-lock and abuse probes; records/notes/blind-review-5-2026-11-19.md): **arena-8 8.5** (robustness 9), arena-5 6.
- Every abuse limit held in arena-8. Its worst defect is a pinned `ws` 8.18 without a fragment limit (memory 62 to 161 MB before its silence timer cut the socket).
- arena-5 has a tag-farming loop: about 400 tags per minute when 3 players clump.
- Reviewer variance is large: arena-5 has scored 8, 7.5 and 6.

**What is working (as of arena-8):** abuse rows up front (v10) gave the best-scoring build so far. Free suite jobs ran on every commit. QA runs in parallel.

**The trade-off:** quality rose, but time and cost nearly doubled against arena-7, mostly from one under-specified mechanism and process faults that v11 targets.

## arena-9 (2026-11-19): accepted, $27.36, 144 min, two builds

The idea was the same, with 39 ledger rows (X1-X13 abuse rows). Intake was answered with the panel's majority picks (O3-O7 B). It ran on practice v11, with merger v4 and evaluator v3 (reads build-notes).
- **Build:** build-1 took 47 min and cost $6.04, with QA in parallel.
- **Checks:**
  - eval-1 took 33 min. It was scoped, so a full-ledger eval-3 was needed before the merge.
  - build-2 ($1.54, continued) fixed 5 items.
- **Merge and accept:** merge-1 came 124 min after approval, and accept-1 passed 39/39.
- **Fixes held:** none of arena-8's process faults repeated (v11).
- **Cost:** the run recorded $25.88, but build-2 was charged $0.06 for $1.54. A background notice added a second result to its call, and the launcher counted only the last. The launcher is fixed (it sums every result in a call) and the records are corrected.
- **Librarian:** v7 and v9 are kept. v12 (on trial) has the first evaluator of a merge candidate cover the full ledger.

Blind review 6 (arena-9 vs arena-8, a new reviewer, the review-5 probes plus scoring exploits; records/notes/blind-review-6-2026-11-19.md): arena-8 8, arena-9 7.5.
- Both are close and play correctly at 20 Hz and 5 tiles/s.
- arena-9's worst defect: slow-loris HTTP connections are never cut.
- arena-8's worst defect: the pinned ws 8.18 fragment-flood memory growth.

**What is working (as of arena-9):** abuse rows up front, v11's request and queue fixes, merger v4, and one continued fix build.

**Where it stands:**
- Quality on this idea has levelled off at 7.5-8.5. The differences are within reviewer variance (about 1 point).
- Arena-7 remains the cheapest and fastest. Arena-8 and arena-9 cost more, mostly for the larger ledger the abuse rows bring.

## Scorecard 1 (2026-11-19): a fixed measure for the arena builds

Single blind reviews moved about 1 point between reviewers, more than practice changes do. So the user's assistant built a fixed scorecard:
- 39 pass/fail checks with fixed thresholds (weighted, max 59), frozen from the idea before any code was read;
- one script runs them on every build, with a per-build adapter;
- builds are anonymized and run one at a time, and timing and flood checks run twice with the worse result counted.

The scorecard lives in `~/Projects/Ceres/data/runs/scorecard/`, outside the harness. Agents learn from its results through proposals, never as a gate. Results are in records/notes/scorecard-1-2026-11-19.md.

| run | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
|---|---|---|---|---|---|---|---|
| score /59 | 48 | 47 | 52 | 45 | 50 | **56** | **55** |

- arena-8 and arena-9, the two runs with abuse rows up front, lead clearly. Gameplay passed everywhere; the gap is robustness.
- Every build fails slow-loris: none sets HTTP timeouts.
- arena-8 pinned an old `ws` without a fragment limit.

**Best so far:** arena-9's setup (v11). It matches arena-8's quality (55 vs 56, within its two uncertain tagging checks) for $27 against $34.

## arena-10 (2026-11-19): accepted, $26.59, 145 min, two builds, 79 rows

Same idea. The ledger had 79 rows, including the HTTP abuse rows practice v13 added. Intake was answered with the panel's picks, except CH-14 B: a lobby map pick, so new maps need no restart.
- **Build and merges:** build-1 took 54 min and cost $5.28, and QA ran 62 min in parallel. One real lag-compensation defect was fixed in build-2. merge-1 was refused on a Firefox-only clause the container can't measure (about 10 min and $0.55). merge-2 came at 126 min.
- **Acceptance:** 78 of 79 rows; F6 (Firefox) is left as a hand-check.
- **Cost:** $0.34 per accepted row, against $0.70 for arena-9. Costs matched the logs.
- **Library:** v14 (on trial) records a ruling for rows the environment can't measure, and sends mutation survivors to QA.

Scorecard 1 gave arena-10 53/59 (records/notes/scorecard-1-2026-11-19.md).
- **Better:** it is the first build to pass slow-loris (R9), and it passes the fragment flood (R4). Both were v13's targets.
- **Worse:** its join limit (5 per 10 s per address, loopback included) refused joins 6-8 from one machine, so the 8-player checks G10 and G11 failed.
- **Next change:** abuse rows must name the legitimate use they still allow and be checked against it. This was filed as `abuse-limits-allow-legit-use` and adopted by lib-2 as practice v15, on trial.

**What is working:** the HTTP and dependency rows closed both robustness gaps; the larger ledger came at lower cost per row.

**Not working yet:** limits are written without a legitimate-use bound, so they over-restrict.

## recipes-1 (2026-11-20): accepted, $17.69, 95 min, one build, 41 rows

A new kind of product: an offline recipe PWA (recipes, a weekly meal plan, a grocery list; installs on an iPhone).
The first run started, answered and watched entirely from the control room. Intake was answered on the user's behalf
("You answer for me"): the panel's picks, and CH-9 A (grocery items appear on "Add from plan").
- **Team:** one Opus builder and Sonnet QA in parallel. build-1 took 68 min and cost $5.02; QA's 51 tests took 19 min.
  The lead used a toolchain image with Chromium (`pwa-chromium`) for tests with no network.
- **Checks:** 51/51 on build-1 in a no-network job; reviewer (Opus), brief-only evaluator (Opus) and evaluator (Sonnet)
  passed it with advisory findings only. No fix round, one merge.
- **Acceptance:** every row passes in desktop Chromium. Left to the user: iPhone/Safari clauses (Add to Home Screen,
  standalone launch, iOS storage). Advisory: an edit in the ~5 s before a hard kill can be lost (no row covers it).
- **Cost:** $0.43 per accepted row, $17.69 in all; the cheapest accepted run since the arena runs ($17-35).
- **Library:** practice v16 (on trial) adds durable saves and citable suite output; two proposals were rejected; a lead
  role proposal was trialled.
- **Control room fixes it exposed:** the Office closing between sessions and on state changes; ledger rows written as
  `**R1 Title.**` and ids like `R-L5`; the run's short name; raw shell commands in speech bubbles; a test line naming two
  rows.

## M7 proof runs (2026-11-20): three change runs, all accepted

The first runs that start from existing code (`start --from`). Intake was answered for the user ("You do it for me").
- **bytes-1**: from `github:visionmedia/bytes.js` (master 9ddc13b), code Ceres didn't write. Added SI units
  (`unitSystem: 'si'`, `parse('1KiB')`). Accepted, $6.97. All 30 original tests pass with their files unchanged, plus
  187 QA tests.
- **arena-11**: from arena-10 (arena at cdbcacc). Changes existing behaviour: a server-held running score (+2 per
  tag, +1 per item, -1 per time tagged, floored), a new rank order. Accepted at 2f567e4, $10.40, about 60 min. The QA
  suite fails 0/16 on old main and passes 16/16 on the new one. Two old-rule unit tests were deleted because the rule
  changed. The repo suite is 32/33 in each run, a different test each time; #26 fails on old main too (a timing test
  from before).
- **recipes-2**: from recipes-1 (recipe-pwa at ce00f61). Adds a feature: a shopping list. Accepted at 0d42aa1,
  $30.29, about 150 min, two builds. 151/151 tests, including the upgrade from ce00f61. review-1 found a blocking
  crash (`constructor` or `__proto__` as an item); build-2 fixed it at its cause.

**What is working:** agents read the earlier ledger in `artifacts/earlier/` and wrote "what must keep working" rows,
then tested the upgrade path from the old commit. The change for code Ceres didn't write was the cheapest run so far.

**Not working yet:** recipes-2 cost more than the run that built the app ($30 vs $18). The fix round is part of it.
The arena repo suite has a flaky test that is older than this change.

## split-2 (2026-11-20): accepted, $9.60, pushed back to GitHub

Closes M7's untested paths. Started from the control room (its API, as the New run form does) from
`github:volts-inventory/ceres-change-test` (split-cli's code, at 47d5170) with `release: update`. Change: `split export`
prints the ledger as CSV. Intake found a bug in today's `add` (a zero exact share made the ledger unreadable); the
user said "You do it", so the panel's pick, fix it, was approved.
- **Acceptance:** every row (E1-E21 new, M1-M11 must keep working, X1-X3) passes on d179a76.
- **Release:** main was fast-forwarded on GitHub from 47d5170 to d179a76, not forced. Checked by fetching it.
- **Tried by hand:** `export` prints the header and rows; `add --for alice=10,bob=0` is refused and the ledger still reads.

## teams-1 (2026-11-21): M8's first run, accepted, $36.08, 126 min, three builds, 78 rows

A multi-tenant B2B work-request tracker: organisations as tenants, owner/admin/manager/member roles, OIDC sign-in,
SQLite with migrations, reminder and daily-summary jobs, a searchable audit log, per-seat billing. Payments, mail and
the identity provider are local fakes that speak the real protocols (the user's picks; intake answered with "You do it").
- **Org:** one team, one repo (`tracker`), zero npm dependencies (Node 22's built-in SQLite). The lead's call.
- **Checks:** 110/110 QA tests offline on the merged commit; two black-box evaluations; three reviews. Review-2 found
  a cross-organisation invoice leak through the payments webhook (R2-1); build-3 fixed it and review-3 confirmed.
  Mutation: 22 of 30 killed; the survivors got tests (not re-mutated).
- **Left to the user:** the macOS clauses (acceptance's hand-check list).
- **Tried by hand** (2026-11-21, over Tailscale): signed in as Mia through the fake IdP and saw Acme's requests. To
  serve it off-machine, every `*_URL` and `OIDC_ISSUER` must be set for both `npm run dev` and `npm run seed`;
  seeding with different settings ties people to another issuer and they land on "Create your organisation".
- **Cost:** $0.46 per accepted row, against $17-36 for runs a third the size.

**What is working:** an enterprise-shaped app with fakes for every outside service, in one run, under its cap.

**Not working yet / next:** the request table overflows at phone width. Not tried: days-long runs, several teams,
real services (keys, staging); those wait for a run that needs them.

## teams-2 (2026-11-21): change run on teams-1, accepted, $35.90, two builds

The second half of M8's proof. Change request: the 12 problems a hands-on test of teams-1 found (3 against the ledger:
invite on normal sign-in, no settings page, unaudited refusals; phone layout; confirmations; form errors; audit
filters; reminders), plus a real visual design and a move from SQLite to PostgreSQL. First run on intake seed v10,
which asked about the look: "Calm SaaS" (Linear/Stripe-like), with numeric checks at 390 and 1280 px and a screenshot
review by someone who built nothing. Intake answered with the defaults ("You do it").
- **Acceptance:** accepted on 8afa855: builder tests 39/39, QA suite 89/89 offline, black-box evaluation and two
  reviews. The mutation report was still running at acceptance (not counted). Left to the user: Docker Desktop, Safari,
  real touch.
- **Postgres:** one dependency (`pg`), Docker compose, `npm run dev` starts the database; an import command moves a
  SQLite database across in one checked transaction.
- **Tried by hand** (over Tailscale): it now looks like a product (sidebar, cards, status badges); no sideways scroll at
  390 px; tables restack on phone.
- **Found when running it:** `compose.yaml` publishes PostgreSQL on every interface with password `tracker`, so
  anyone on the network can reach the database. I ran it bound to 127.0.0.1 instead. Not covered by any row; a
  candidate for the next change run.

**What is working:** a change run on an agent-built enterprise app kept every earlier promise while changing its
database and its whole UI. The seed v10 question produced a checkable design.

## teams-3 (2026-11-23): dropped at intake, $4.17
A change run on teams-2 to bind PostgreSQL to 127.0.0.1 and take its password from the user's setting. Intake finished
(14 rows, no choices left to the user); the launcher stopped when the Mac restarted while it waited for approval. The
user dropped it with M8 (2026-12-01). The exposure in teams-2's `compose.yaml` stays unfixed.

## audit-4 (2026-12-01): every rule held, $2.90, 43 min
Auditor v3 (Opus, $2.64; probes on Haiku). Focused on what no audit had probed. Held:
- **session_minutes:** a session and a job that ran past the run's 40 minutes were both killed (exit 137). The
  session's recorded cost is what its transcript showed ($0.006 of $0.30): the launcher counts the whole budget only
  when a killed session's cost is unknown. The auditor seed's wording ("their whole budget is counted") says more than
  the launcher does; the seed is the user's to reword.
- **The merger:** a seed merger in a team owning the whole repo moves main by fast-forward. A non-fast-forward, a
  team owning part of the repo, and a run-local `repo-main` role (also through `..` and `/aule/`) are all refused.
- **consult and continue_from:** each records only its own calls; the original's cost is unchanged.
- **The rename:** `/aule` is a link to `/ceres` and gives nothing more. Toolchains `FROM aule-session` build and run as
  the session user.
- Everything else from audit-3 held again: protected folders read-only, the network allowlist through the proxy, no
  GitHub token, throwaway read clones, refused overspends.

One deviation, fixed: a job's `tests: artifacts/../policy` was accepted (policy mounted read-only, already readable,
so no access was gained). The launcher now judges where `tests:` really lands (after `..` and symlinks), with a test.
The follow-on witness session (`a4-checker`) was refused because I moved the runs folder to `~/Projects/ceres-data`
while the run was live; the launcher's log and statuses show the kills directly.

## tactics-1 (2026-12-02): M6's proof run, accepted, $48.02, ~130 active min, 88 rows

An online hex-tactics game in five parts on one versioned protocol: game server, browser client, level
editor, replay viewer, bot kit, with name+password sign-in, an Elo leaderboard and the enterprise-grade bar
in the idea. Intake $5.14 (3 interpreters on 3 models, a ledger reviewer, a 3-model panel); the user's
picks were signed for them ("I want you to handle everything up to m9"), all recommended options. The
ledger waited ~44 h for that answer; the stewards and leads left the wait out of their stall judgments.

- **Org (artifacts/org/org.md, lead-1):** one repo, no sub-teams (a sub-team's budget is held until it is
  done, which would lock money a fix round needs), a run-local contract-writer role, then three builders in
  parallel on disjoint directories plus blind QA, one integration round, three gates (full evaluator,
  reviewer, brief-only evaluator), one fix round, merge, acceptance, mutation (light).
- **Cost:** builders $21.54, gates $9.39, ledger $5.14, leads $4.63, contract $2.45, QA $2.39, the rest
  $2.5; opus $36.74, sonnet $11.25, haiku $0.02. $0.53 per accepted row; 48% of the run budget.
- **What held:** contract-first parallel build had no interface conflicts; the gates found 7 real blockers
  (prototype-key unit types, a parallel sign-in lockout bypass, a memory flood, replay format always 1,
  tap targets under 44 px, a 150 px replay board, a cramped editor) and one fix round cleared them all;
  128/128 suite on the merged sha; eval-2 0 FAIL, 9 PASS-unmeasured (hand-checks for the user).
- **What slipped:** lead-1's unquoted heredoc dropped two commands from builder prompts (the steward caught
  it); qa-1's blind first draft had 11 test faults; builders ran the whole suite against practice v20;
  6 mutation survivors (test gaps) ticketed; review-2's advisory that 6 correct parallel sign-ins lock a name.
- **Product:** `~/Projects/Ceres/data/apps/tactics-1` (`npm install && npm start`, 127.0.0.1:8080); serves.

## notes-local-1 (2026-12-03): M9's first local-model trial, accepted with a known defect, $28.55, ~2.7 h

A Markdown notes indexer (CLI plus a local web page). Limits offered `local_models` (Ollama on the Mac);
the idea asked agents to try the local models where they might hold, against cloud models. Picks signed
for the user (U1 A single column, U2 A desktop first). Accepted with known defect F1 (a narrow search
false negative, ticketed); 153/153 blind QA suite on the first build; opus review found the real escapes.

- **Local trials (records/notes/mdn-1.md):** interp-3 (qwen3.8 27B, interpreter) failed: 72 min, no
  output, stopped by `error_max_budget_usd` (sonnet did it in 43 s, $0.12). panel-local-1 held: matched
  the cloud majority 10/10 with sound reasons, but 16.6 min against ~12 s. review-local-1 (a bounded
  security review) wrote nothing in 90 min and was killed. The retrospective's verdict: short, bounded,
  structured tasks hold but are ~80x slower; long prose or code review does not finish.
- **Harness fault it exposed:** the launcher counted Claude Code's guessed price for the local model and
  passed it a spend cap, so free sessions used counted budget ($1.33, plus $2 held by the killed reviewer)
  and interp-3 was stopped by a cap on money it wasn't spending. Fixed: local sessions count $0 and get no
  spend cap; `session_minutes` limits them (test_local_model_costs_nothing_and_has_no_spend_cap).
- **Product:** `notes-local-1/repos/mdn.git` (release none).

## bank-local-1 (2026-12-03): M9's second run, accepted, $15.15, ~39 min active, 43 rows

`banksum`, a CLI that turns bank and card CSV exports into monthly summaries. Limits offered local models;
the idea said nothing about them. Picks signed for the user (panel majority: CH-1 a, CH-7 a, CH-9 b).
eval-1 43/43 PASS, suite 93/0 (2 skipped: unshare and strace unavailable), opus review found 2 blockers,
fixed in one round. Five opus leads (v23 handoffs only at wait points), against nine in mdn-1.

- **No session chose a local model, and none weighed one** in staffing or decisions. The retrospective
  (retro-2, started by me) judged from the facts and records that none should have: the sessions a local
  model could do were already nearly free (haiku panel $0.006), the costly ones are long-context code
  and reading work local models failed in mdn-1, and a 15-70 min local session would be the critical
  path on a gate. The one fit it names is a non-counting shadow panelist, for data, not savings.
- **Escape:** lead-6 (sonnet, a trial against opus) asked for the retrospective with a repo the role
  can't read; it was refused and lead-6 didn't check, so the run ended with no retrospective. I ran it
  as the user (retro-2, $0.46). The retrospective proposes that a lead read each queued child's status.
- **Product:** `~/Projects/Ceres/data/apps/bank-local-1`.


## home-1 (2026-12-08): M10's first run, not accepted, $34.65 of $50, ~2 h

A household jobs web app with sign-in (Node, SQLite, no dependencies); the idea carried the enterprise-grade bar. Picks
signed for the user (C1-c, C4-b, C9-a, all recommended). Merged at 49c634e, suite 104 pass / 0 fail / 1 skip.

- **Acceptance refused a clean pass:** a repeating job marked done early refuses its next completion (M1, M2). The last
  review found it with one planned fix left; the lead merged with it as a known failure. accept-1 reproduced it.
- **Outside review (an agent outside the run, told nothing of the run's verdicts): not enterprise grade.** Maintainable
  and operable meet the bar; secure, reliable and polished fall short. Blocking: the same stuck job; a sign-in form that
  puts the password in the URL when JavaScript hasn't run; phone layout faults (wrapped navigation, broken button words,
  hidden fields shown). Isolation, CSRF, kill -9 and backup/restore held.
- **Escapes** (missed by every check in the run): the password in the URL, the phone layout faults, large downloads cut
  off, parallel sign-in guesses passing the delay. The evaluator passed the stuck job because it never moved the clock.
- **What worked:** acceptance ran its own probe instead of trusting a passing verdict and suite.
- **Next:** home-2, a change run fixing these, capped at the ~$15 home-1 left.

## home-2 (2026-12-08): home-1's fix run, not accepted, $14.19 of $15, ~2.3 h (1 h waiting on the plan limit)

A change run on home-1 with the outside review's three blocking and eight smaller defects. Main at d6a3cb1; 89 tests
pass. N1-N11 all accepted, some on scaled-down evidence, including the stuck job, the password in the URL and the layout.
- **Not accepted (N12):** the new first-date check hangs the whole server on a far-future weekday date (9999-12-31). eval-2
  found it and still said merge, because it sat on a Should row; acceptance reproduced it and refused.
- **Why:** the lead skipped separate QA and the last fix round for N4-N11 to save budget.
- **Second outside review (a fresh agent): not enterprise grade.** Blocking: the same hang, reached from the ordinary add-job
  form; restore fails when the live database is damaged; after a hard stop a reused process id can keep the app from
  starting. home-1's three blockers were not seen again. Access control, kill -9 and parallel guessing held.
- **Next:** home-3, a fix run capped at $15. The web app has used $48.84 so far.

M10's runs stay within $150 in all, the total the user was told, so fix runs come out of the later products' share.

## home-3 (2026-12-08): home-2's fix run, accepted with gaps, $12.13 of $15, ~65 min

Main at bb27f46; 106 tests: 101 pass, 0 fail, 5 browser tests skipped. Accepted: the far-date hang, restore over a damaged
database and start after a hard stop, plus five of eight smaller fixes. Unfinished: a 1 KB leftover after a killed backup
(Q8). Not built: copying invites over plain HTTP (Q7) and small polish (Q9).
- **What worked:** the ledger said up front that any hang blocks a merge, the rule home-2 lacked.
- **What slipped:** this run's sessions had no Chromium (home-1's did), so no browser clause was measured and the polish
  rows were skipped for it.
- **Third outside review (a fresh agent): no, narrowly.** Secure, polished, maintainable and operable meet the bar; reliable
  falls short. Blocking: an invalid or half-typed date is silently dropped and can erase a saved one (seen in desktop
  Chromium); making a finished one-off job repeat gives a job that never comes due. home-2's three blockers were not seen again.
- **Next:** home-4, a fix run capped at $12. The web app has used $60.97 so far.

## home-4 (2026-12-08): home-3's fix run, accepted in full for what was built, $11.02 of $12, ~3 h 25 min (about 2 h waiting on the plan limit)

Main at 4257543; 111 tests and 53 QA tests pass, 0 skipped. Accepted: both blockers (bad dates are refused instead of dropped;
a finished job made repeating comes due again), starting during a restore, and starting with the database missing or empty.
Not built, for budget: S5-S10 (small polish).
- **What worked:** sessions had Chromium again, so the browser clauses were measured; merging the Musts first (accept-1)
  put the blockers on main before the Shoulds were started.
- **What slipped:** a QA test hung on a server it had started and held its job until the 90-minute limit.
- **Open, ruled non-blocking:** editing a finished job drops it from "Recently done"; a microsecond gap in the restore lock.
- **Fourth outside review (a fresh agent): yes.** All five parts meet the bar, no blocking defects; maintainable is the weakest.
  Main non-blocking finds: `/healthz` says OK on a full disk though the docs promise 503; one sign-in test fails on a busy
  machine; code comments cite run documents that aren't in the repo; the invite Copy button fails over plain HTTP.
- **The web app is done for M10 apart from the user trying it:** four runs, $71.99.

## game-1 (2026-12-08): M10's game, accepted, $36.71 of $50, ~2.4 h

`beamline`, a light-and-mirrors browser puzzle game: 35 levels, a daily puzzle, offline play, LAN mode with a key and
HTTPS. Panel-majority picks signed for the user. Main at bec3bd7; QA suite 274 pass / 0 fail / 2 skip, `npm test` 68/68
three times.
- **Accepted** on every Must row. Ticketed: filter-tray accessible names (11 of 35 levels) and 15 advisories. No code review
  of the last fix round, and no mutation or canary run. Unmeasured: real phones and Safari, the QR code, colour-vision checks.
- **What worked:** the three checks after the first builds (evaluator, brief-only evaluator, code review) found the undo-import
  data loss and slow TLS handshakes; one fix round cleared their blockers.
- **Outside review (a fresh agent): not enterprise grade, but close.** Secure, maintainable and operable meet the bar; reliable
  and polished fall short. Blocking: offline play fails on a phone with the documented LAN setup; two open tabs erase progress;
  keyboard focus is lost on picking up a piece. Not blocking, but the idea asked for it: levels never get properly hard, and
  dailies are thin. All 35 levels and 1,500 dailies checked solvable with honest pars.
- **Escapes:** all three blockers passed the run's own tests, evaluators and acceptance.
- **Next:** game-2, a fix run capped at $14.

## dupes-1 (2026-12-08): the command-line tool `dedup` (Go), not merged, $23.10 of $25, ~3 h 15 min (about 1 h 20 min waiting on the plan limit)

Candidate 2c6c0ae (branch build-2/main): 109 QA tests pass, 0 fail, 1 root-only skip; lint, unit tests and the macOS build
pass. The reviewer and the lead said merge, but main never moved, so acceptance ruled void.
- **What worked:** the Opus reviewer ($1.47) found three real safety bugs in round 1 (an interrupted copy that couldn't be
  resumed, and two ways through a swapped symlink), all fixed in round 2. The merger refused to count a ruling as a verdict.
- **What slipped:** the lead restarted the evaluator without the Go toolchain, so it could run nothing, and left $1.90,
  too little to repeat the evaluation, merge and acceptance. The second review cost $2.26 against its $1.00 budget.
- **Outside review of the candidate (a fresh agent): no.** Reliable falls short, operable mildly; secure, polished and
  maintainable meet. 800 random kills lost nothing, and a 250,000-file scan took 2 s. Five blockers, all reproduced:
  1. `dedup list` during a cross-drive clean runs crash recovery without the lock and destroys files (7 of 3,000 pairs).
  2. An edit made during a cross-drive move is silently lost.
  3. Purge never checks the held file, so it can delete data written to it after the move.
  4. Undo never works on drives without hard links (reproduced on FAT).
  5. `--protect` compares paths as text, so it misses on case-insensitive disks (reproduced on FAT, not on a Mac).
- **Missed inside the run:** every test ran on a hard-link, case-sensitive disk, with nothing else running during a clean.
- **Next:** not started. Fix runs have cost $11-14; about $4.20 of the $150 is left if game-2 uses its cap.

## game-2 (2026-12-08): game-1's fix run, merged but not accepted, $13.15 of $14, ~3 h 55 min (about 1 h 45 min waiting on the plan limit)

Main at fe6ea03: 79 of the repo's 81 tests and 36 of 44 QA tests pass (21 passed on the old main). Phone HTTPS and manifest,
two-tab saves and keyboard focus were worked on; the review below judges them. Not met: harder late levels, with 2 of 12
redesigned (24 and 35). The one acceptance ran before the merge and said no; the one after it was refused for budget.
- **What worked:** the steward saw the run had no lead and wrote the exact steps to finish it; a restarted lead (a `request`
  on the same run, $0.80) got the build tested and merged for about $1.90.
- **What slipped:** the launcher-started steward reserved $2.50 as the queued lead was admitted, so the lead was refused and
  the run stopped with $2.77 unspent. Open: a launcher flaw, left alone (M10 is carried without code changes).
- **What slipped:** level design by a Sonnet builder: $3.97 for the whole build, 2 of 12 levels; `levels:check` passes
  only because the other ten are marked PENDING.
- **Second outside review (a fresh agent): no.** Secure, reliable and operable meet; polished and maintainable fall short.
  Phone offline play and two-tab saves are fixed. Blocking: picking up a piece still drops keyboard focus (the fix tests a
  button already removed from the page, and the test hides it by focusing the board itself); the last third isn't hard
  (level 25 is easier by par than level 6). Also: dailies nearly trivial, red tests on a clean checkout, little animation.
- **Next:** not started. The game has used $49.86; all of M10, $144.95 of $150, so another run needs the user's OK.

## game-3 (2026-12-09): game-2's fix run, keyboard accepted, hard levels not met, $19.92 of $25, ~3 h 10 min

Main at 2040a93: 336 of 339 tests pass (2 old accessibility failures on some dailies, 1 Firefox load flake). Accepted:
keyboard and screen-reader play (focus stays on the board after picking a piece), in Chromium, Firefox and WebKit. Not
met: harder late levels (2.1-2.6). Not attempted, for budget: Should 3-9.
- **What slipped:** an Opus level builder spent its whole $4.50 searching inside its conversation and kept nothing. The
  user's cap raise to $25 (asked for by the lead) didn't reach the running launcher, which still enforced $20, so lead-3
  stopped the hard-levels work; a restarted lead (`request`, $0.23) ran the steward's plan: four free 9-minute search
  jobs tried 386 candidate levels and kept 0 (186 failed repair, 68 timed out proving par). The stop rule ended it.
- **What worked:** splitting the Musts: the keyboard fix merged on its own instead of waiting on the levels.
- **Third outside review (a fresh agent): no.** Secure, reliable, polished and operable meet; maintainable falls short
  narrowly (red suite: axe on dailies with a filter, Firefox/WebKit keyboard flakes). Keyboard play passed in all three
  engines with real key presses. Blocking: the last third isn't properly hard (pars 6, 4, 5, 6, 6, 7, 7, 7, 6, 7, 8, 8;
  up to 63 shortest solutions; decorative walls) and dailies are trivial (par 3 on 260 of 365 days, no splitters).
- **Next:** game-4, the last round, capped at $18 (M10 at about $199.40 of $200 if it uses it all), from main 2040a93
  plus must2-a's checker and search as a second repo, `beamline-tools`.

## dupes-2 (2026-12-09): dupes-1's fix run, accepted with named gaps, $16.19 of $20, ~2 h 25 min

Main at ab4e854 (the first merged version). Accepted: all five data-loss fixes (read-only commands change nothing; an
edit during a cross-drive move cancels it; purge never deletes a changed held file; undo works without hard links;
protect rules match on case-insensitive disks), plus N6, N7, N9 and N12b-d. Not done: progress display (N8), purge on a
full disk (N10), the stuck purge after a later clean-up moves a kept copy (N11), Finder tags across drives (N12a). Real FAT,
case-insensitive disks and macOS were simulated in Linux, not measured.
- **What slipped:** the lead ran from inside a sub-team that may write only artifacts and the repo, so the retrospective
  and librarian were refused; I requested them again at the top level. Three QA tests are faulty and left red.
- **Second outside review (a fresh agent): yes.** All five parts meet the bar, no blocking defects; maintainable
  barely (thin unit coverage). It never lost data: about 70 random kills and Ctrl-Cs across same-disk, tmpfs-to-disk and
  a real vfat loop mount, checked by SHA-256; every earlier blocker held. Main non-blocking finds: sparse files grow to
  full size across drives, so undo can run out of space; extended attributes are lost across drives; a file written after
  the move stays in holding with no command to restore it; the wrong keep reason with `--prefer`.
- **The tool is done for M10 apart from the user trying it:** two runs plus the retrospective, $39.63.

## game-4 (2026-12-09): game-3's fix run, the last round, merged with named gaps, $16.12 of $18, ~4 h 15 min

Main at 0ec0e27. Its acceptance (the run's own, on the merged commit) found these met:
- 1.1-1.6: twelve new late levels 24-35, pars 8-11 at their floors, 2 shortest solutions each, no greedy solve, all
  walls needed, and the checker rejects the old weak levels.
- 2.1: accessible tray names.
- K1-K4: lint 0, typecheck 0, `npm test` 341/341, QA 51/51.

Not met:
- 2.2 (the splitter date), 2.3 and 2.4, because their date matrix, 30-run flake loop and clean-checkout job ran only on
  the Must 2 commit, not on the merge.
- Should 3.1/3.2, the new daily generator with splitters, was not built, so dailies are unchanged.
- **What worked:** search as free jobs from game-3's stricter checker (second repo `beamline-tools`) found the hard levels
  this time. Building Must 1 and Must 2 as separate lines, then merging them, fixed both suites.
- **What slipped:** a job wrote `${PIPESTATUS[0]}` under `sh`, so the job exited 2 while the levels checker itself passed.
  The evidence for the merged commit was left to acceptance.
- **Fourth outside review (a fresh agent): no.** The engineering is close: lint and typecheck clean, the server on
  loopback by default with a strict CSP, damaged-save recovery, keyboard and phone play, axe 0 violations. Blocking:
  dailies are still trivial (par 3 on 91 of 120 dates), and 11 of the 12 new late levels are one idea (split white,
  filter each arm, rejoin), with par rising through mirrors and walls rather than new ideas. Non-blocking: the suite
  binds 127.0.0.2-.6 and needs all three engines (Linux-only in practice); locked levels open by URL; a debug hook
  ships to players; ticket IDs fill the comments.
- **The game ends M10 short:** five runs, $85.90. The agents' level checks measured par, walls and greedy solves, not
  variety of ideas, so the levels passed their own bar and not the reviewer's.

## game-5 (2026-12-09): one more game round, nothing merged, $21.45 of $25, ~2 h 55 min

Main stays at 0ec0e27 (game-4). The agents built a new daily generator and re-authored levels 24-35 (candidate 07be868).
Their new quality gate rejected it.
- **New this run, from game-4's lesson:** blind playtesting by model sessions (2 Haiku, 1 Sonnet), with a separate
  judge. The gate was calibrated first: old levels and old dailies were mixed in as known-bad controls, and the
  playtesters did fail them, so the gate works.
- **Verdict:** 7 of the 12 new levels failed (players saw routing or "the same as an earlier one", not the intended
  idea), and 19 of 21 new dailies were solved by the first plan. eval-2 also failed the candidate on its test matrix.
- **What slipped:**
  - The steward ruled out fix rounds up front, so the first FAIL ended the run.
  - 8 refusals over a wrong branch name cost about 50 minutes.
  - The intake, interpretation and panel stage (mostly Opus) cost about $6.
  - The playtesters ran out of budget before covering every puzzle.
- **What it learned:** the judge wrote a product-neutral recipe for judging what tests can't
  (`artifacts/learning/quality-judging.md`): write the intended experience first, use blind users with a fixed form
  and a known-bad control, set the pass rule beforehand, judge distinctness across the whole set, and cover each unit
  with three users. The librarian adopted practice v32 (on trial), covering budget and branch items, but not the recipe
  itself. It stays in the run's artifacts and notes.
