# Control room

The user's website over the runs: it shows what the launcher records and takes only the user's own actions.
Tests: `uv run --with pyyaml --with pytest pytest control-room -q`.

- `dashboard.py`: the control room, a website for the user's own devices (home LAN and
  Tailscale; no login, the user's call):
  `uv run control-room/dashboard.py <data>/runs --bind <LAN IP> --bind <Tailscale IP> --port <port>`.
  It serves a JSON API (`/api/...`) over what the launcher records, and the web UI from
  `ui/dist/`. v2 is progress first: Home (a waiting question, running runs with their phase bar and
  the lead's line, recent runs as one-line rows); each run (question bar, a tracker with
  Idea·Spec·Build·Check·Ship·Learn, requirements passing tests (≈, tap for the rows and evidence) and
  time and cost against past runs; a Now card while it runs; tabs Story, Agents (swimlanes), Logs;
  a finished run opens on its summary, code download and replay); each session; Compare; Learning.
  The model behind a run page is `runmodel.py` (pure functions, display tables at the top); one
  watcher thread polls mtimes each second, tails transcripts by byte offset and rebuilds a run's
  model when something changed. API: `/api/v2/home`, `/api/v2/runs/<run>` (ETag), `/story`, `/reqs`,
  `/logs?cursor&filter`, `/api/v2/stream?scope=home|run:<r>|logs:<r>` (SSE: hello, snapshot, merge
  patches with Last-Event-ID replay, log, 25 s ping). A "quiet" alert appears only if
  `<data>/config/control-room.json` sets `quiet_minutes`. POSTs accept an Idempotency-Key.
  Each finished run offers its code as a zip (`/api/runs/<run>/code/<repo>.zip?ref=<branch>`, host
  `git archive`, read-only) and a GitHub link if the launcher recorded one. Colours live in `ui/src/theme.ts`. It shows the records and judges nothing; phases, stages, the metro map and the swimlanes
  are display groupings (small tables in `runmodel.py` and `dashboard.py`). It takes only
  the user's three actions: **start a run** (writes `policy/limits.yaml` with every key from the
  form and `idea.md`; optionally starting from existing code: an earlier run's (`--from run:NAME`), a GitHub repo
  (`github:OWNER/NAME[@BRANCH]`) or a folder on this Mac (`path:/DIR`); no login, the user's choice 2026-11-20), then runs `runtime/launcher.py start` detached, output in `HOME/<run>-launcher.log`;
  the form prefills from the newest run, nothing is defaulted), **answer a question** (writes the
  question's `answer_file`, only under that run's `policy/approvals/`, never overwriting), and
  **stop a run** (Ctrl-C to its launcher, then `docker kill` of its `ceres-<run>-*` containers,
  after a typed confirm). Requests must name a bound address, `localhost`, a `*.local` or a
  `*.ts.net` host; actions must be same-origin JSON. `/run/<name>/` still serves the launcher's
  own `logs/timeline.html` (rebuilt on each visit, as before).
- `ui/`: the control room's frontend (React + Vite + TypeScript). The built `ui/dist/` is
  committed, so running needs no Node. After changing `ui/src/`, rebuild and commit `dist/`:
  `cd control-room/ui && npm install && npm run build`. `npm run dev` serves it with hot reload,
  proxying `/api` to a control room on `127.0.0.1:8799`.
- `test_runmodel.py`: run-model snapshots on trimmed real runs (`fixtures/`, rebuilt by
  `fixtures/make_fixtures.py`) and log tailing equal to a full read.
- `test_dashboard.py`: the control room's API shapes, path checks and actions (spawn, signals
  and docker mocked): `uv run --with pyyaml --with pytest pytest control-room/test_dashboard.py -q`.
