# Runtime

The launcher and the image sessions run in. The control room is in `../control-room/`.

- `Dockerfile`: the one image every session runs in (`docker build -t ceres-session runtime/`).
- `session.md`: the guide every session gets before its role.
- `launcher.py`: starts a fresh container per session request. It makes no choices.
- `proxy/`: the per-run egress proxy.
- `bootstrap/practice.md`: the practice a new library starts from (copied once; the agents own it after that).
- `test_launcher.py`: attack tests for every launcher rule; run before any
  launcher change lands: `uv run --with pyyaml --with pytest pytest runtime/test_launcher.py -q`.

## A run

A run is a folder (outside this repo), inside a folder that holds all runs
(e.g. `<data>/runs/`, where `<data>` is `CERES_DATA` or the `data` folder beside the repo); that parent also holds the shared `library/` and
`records/`. Before starting, write `policy/limits.yaml`
in it. Every key is required; there are no defaults.

```yaml
concurrency: <sessions at once>
session_usd_max: <most one session may spend>
run_usd_max: <most the whole run may spend>
session_minutes: <wall time before a session is killed>
depth: <how many levels of sessions may start sessions>
team_depth: <how many levels of sub-teams may be formed>
network: [<domains sessions may reach; each includes its subdomains>]
release: <github: push each accepted repo to a new private GitHub repo; update: push it back to the GitHub repo it came from (fast-forward only); none: keep them here>
commit_author: "<Name> <email>"   # every commit in the product carries this, e.g. your GitHub noreply address
local_models: host.docker.internal:11434   # optional: your local model server (Anthropic-compatible, e.g. Ollama);
                                           # sessions may then use models named local:<name> (roles/facts.md)
```

`commit_author` must have the form `Name <email>`, or the launcher won't start.

`network` must include `anthropic.com` (the model API) plus whatever the agents'
work needs, e.g. package registries (`pypi.org`, `files.pythonhosted.org`,
`registry.npmjs.org`). Sessions sit on an internal Docker network with no route
out; a per-run proxy (`proxy/`) lets through only these domains. A request for
anything else fails with a 403, which the agent sees.

The steward (the independent session that decides what a stalled run does) has
no setting: the launcher runs it on the most capable model the run's sessions
use (by `facts.md` price), with that model's latest session budget, capped at
`session_usd_max`. It is woken only while some other session is running.
A request that would fit the budget but for a running steward's reservation waits
for that steward to end instead of being refused.

You may edit `policy/limits.yaml` while a run is going: the launcher rereads it and
applies it to requests from then on (running sessions keep their budgets). The
`network` list is the exception: the proxy takes it at start. A bad edit is
ignored and logged.

`setup.sh` has already created the runs folder's shared `library/` and `records/`
(`launcher.py home HOME`; a run's first start does it too).

Then:

    uv run runtime/launcher.py start RUN_DIR --idea idea.md --model <model> --budget <usd> [--from SOURCE ...]

To change an existing product, add `--from` once per repo (the idea is then the change request):
`run:RUN[/REPO]` (an earlier run here: its repo's main, plus its approved ledger, decisions and acceptance,
read-only, in `artifacts/earlier/`), `github:OWNER/NAME` (fetched with your token by the launcher; its default
branch) or `path:/DIR` (a git repo on this machine). Each may end in `@BRANCH` and start with `NAME=` (the repo's
name in the run). The code comes in as-is with its history; `status/sources.json` records where from and the commit.

You choose the intake session's model and budget: no agent exists yet to choose
them. Agents decide everything after that; they write a `question` artifact only
to ask for a higher limit or an action needing your own credentials. The
launcher exits when nothing is running or queued and no request is held on
`after:` (waiting for your approval). `watch` resumes the queue. `launcher.py
request` queues a session by hand and then also runs the queue (and restarts the
run's proxy), so use it only when no launcher is running for that run.
Every `start`, `request` or `watch` recopies `HOME/library/seed/` from this repo's
`roles/` (each file replaced in one step; files gone from `roles/` removed), so edits
made there are overwritten. The product is in
`RUN_DIR/repos/<name>.git`, one or more repos (main is what passed); clone them to use them.
Transcripts are in `RUN_DIR/logs/`, and each session's outcome is in `RUN_DIR/status/`.
`RUN_DIR/logs/timeline.html` shows the whole run in one page: each session's
role, model, budget and cost, who started it and why, what it wrote (decisions
open inline), how it ended and how its work was rated, plus teams and your
approvals. Each session links to `logs/sessions/<id>.html`: its prompt and whole
conversation (messages, tool calls and results). The launcher rebuilds these after every session; `launcher.py timeline RUN_DIR`
rebuilds it by hand.
