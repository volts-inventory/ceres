# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml>=6", "pytest>=8"]
# ///
"""Tests for the control room (control-room/dashboard.py): API shapes on a small fake run tree,
path checks, and the three user actions with the spawn, signals and docker mocked.

    uv run --with pyyaml --with pytest pytest control-room/test_dashboard.py -q
"""

from __future__ import annotations

import http.client
import importlib.util
import json
import sys
import threading
import time
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest
import yaml

_spec = importlib.util.spec_from_file_location("dashboard", Path(__file__).with_name("dashboard.py"))
D = importlib.util.module_from_spec(_spec)
sys.modules["dashboard"] = D
_spec.loader.exec_module(D)

LIMITS = {"concurrency": 3, "session_usd_max": 5, "run_usd_max": 20, "session_minutes": 30, "depth": 3,
          "team_depth": 2, "network": ["anthropic.com", "pypi.org"], "release": "none",
          "commit_author": "Pat Example <pat@example.com>"}
QUESTION = """---
kind: question
id: q
answer_file: policy/approvals/ledger.yaml
---
# Approve the ledger

**C1. Who may join**
- A: anyone on the LAN. Example: a laptop joins.
- B (panel majority): only this computer.

**C2 Round length**
- **a** 3 minutes.
- **b** 5 minutes.

## How to answer
```yaml
approve: true
picks:
  C1: B
  C2: a
note: ""
```
"""


def ts(t: float) -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime(t))


@pytest.fixture
def home(tmp_path: Path) -> Path:
    h = tmp_path / "runs"
    (h / "library/process/history").mkdir(parents=True)
    (h / "library/process/practice.md").write_text("# Current practice\n\nVersion 3, on trial from the next run.\n\nVersion 2, kept. v2 is KEPT.\n")
    (h / "library/roles").mkdir()
    (h / "library/roles/qa.yaml").write_text(yaml.safe_dump({"role": "qa", "reads": ["artifacts/brief"], "version": 2}))
    (h / "library/seed").mkdir()
    (h / "library/seed/intake.yaml").write_text(yaml.safe_dump({"role": "intake", "reads": ["artifacts/idea"]}))
    (h / "records/notes").mkdir(parents=True)
    (h / "records/notes/r1.md").write_text("# r1 notes\n")
    (h / "records/table.md").write_text("| a | b |\n|---|---|\n")
    (h / "secret.txt").write_text("not for the web")
    r = h / "r1"
    for d in ("policy/approvals", "status", "logs/requests", "artifacts/question", "artifacts/decision", "artifacts/brief"):
        (r / d).mkdir(parents=True)
    (r / "policy/limits.yaml").write_text(yaml.safe_dump(LIMITS))
    t0 = 1_800_000_000.0
    (r / "status/run.json").write_text(json.dumps({"started_at": t0}))
    (r / "status/intake-1.json").write_text(json.dumps({"state": "finished", "started_at": t0, "finished_at": t0 + 120, "parent": "user",
                                                         "role": "library/seed/intake.yaml", "model": "claude-opus-5-5", "budget_usd": 2,
                                                         "cost_usd": 0.5, "stop": "success", "final": "done"}))
    (r / "status/qa-1.json").write_text(json.dumps({"state": "finished", "started_at": t0 + 200, "finished_at": t0 + 400, "parent": "intake-1",
                                                     "role": "library/roles/qa.yaml", "model": "claude-sonnet-5-5", "budget_usd": 1, "cost_usd": 0.2}))
    (r / "status/suite-1.json").write_text(json.dumps({"state": "finished", "kind": "job", "started_at": t0 + 410, "finished_at": t0 + 450,
                                                        "parent": "qa-1", "command": "npm test", "output": "ok", "exit_code": 0}))
    (r / "status/teams.json").write_text(json.dumps({"run": {"lead": "user", "budget_usd": 20, "left_usd": 19}}))
    (r / "status/intake-1.commands.jsonl").write_text(json.dumps({"command": "ls", "output": "x", "at": ts(t0 + 10), "seconds": 4.0}) + "\n")
    (r / "logs/requests/user--intake-1.yaml").write_text(yaml.safe_dump({"role": "library/seed/intake.yaml", "prompt": "Start the run.",
                                                                       "reason": "seed", "task_type": "intake"}))
    events = [
        {"type": "system", "subtype": "init", "model": "claude-opus-5-5", "session_id": "x"},
        {"type": "assistant", "timestamp": ts(t0 + 5), "message": {"content": [{"type": "text", "text": "Reading the idea."},
                                                                               {"type": "tool_use", "id": "t1", "name": "Bash", "input": {"command": "ls"}}]}},
        {"type": "user", "timestamp": ts(t0 + 9), "message": {"content": [{"type": "tool_result", "tool_use_id": "t1", "content": "idea.md"}]}},
        {"type": "result", "subtype": "success", "total_cost_usd": 0.5, "result": "done"},
    ]
    (r / "logs/intake-1.jsonl").write_text("\n".join(json.dumps(e) for e in events) + "\n")
    (r / "artifacts/question/q.md").write_text(QUESTION)
    (r / "artifacts/decision/d1.md").write_text("---\nsession: intake-1\n---\n# Picked the shape\n")
    (r / "artifacts/brief/brief.md").write_text("# Brief\n")
    return h


def test_runs_shape(home: Path) -> None:
    out = D.api_runs(home)
    assert [r["name"] for r in out["runs"]] == ["r1"]
    r = out["runs"][0]
    for k in ("state", "stages_now", "practice", "minutes", "cost", "questions", "launcher", "idea"):
        assert k in r
    assert "scorecard" not in r and "best_scorecard" not in out
    assert r["state"] == "waiting" and r["questions"][0]["answer_file"] == "policy/approvals/ledger.yaml"
    assert r["cost"] == pytest.approx(0.7)
    assert out["practice"]["version"] == 3



def test_unknown_role_is_other() -> None:
    assert D.stage_of("odd-1", "artifacts/roles/oddball.yaml", "", False) == "other"
    assert D.stage_of("qa-2", "artifacts/roles/qa-arena.yaml", "", False) == "checks"


def test_session_detail(home: Path) -> None:
    s = D.api_session(home, "r1", "intake-1")
    assert s["prompt"] == "Start the run." and s["reason"] == "seed"
    tools = [i for i in s["transcript"] if i["kind"] == "tool"]
    assert tools[0]["output"] == "idea.md" and tools[0]["seconds"] == 4.0
    assert s["commands"][0]["seconds"] == 4.0 and s["children"] == ["qa-1"]
    log = D.api_log(home, "r1", "intake-1", 1, 2)
    assert log["total"] == 4 and len(log["lines"]) == 2
    job = D.api_session(home, "r1", "suite-1")
    assert job["kind"] == "job" and job["prompt"] == "npm test"



def test_learning(home: Path) -> None:
    (home / "library/process/practice.md").write_text(
        "# Current practice\n\nVersion 3, on trial from the next run.\n\nVersion 2, kept. v2 is KEPT.\n\n"
        "## The shape\n\nOne builder.\n\n## Lessons from r1 (v3, on trial)\n\nSource: process-proposal fast-tests (r1).\n"
        "- If the ledger has real-time rules, scale the clock.\n")
    (home / "records/notes/scorecard-1.md").write_text("# Scorecard\n56 / 59\n")
    (home / "records/notes/r1.outcomes.jsonl").write_text(json.dumps({"run": "r1", "session": "intake-1", "outcome": "held"}) + "\n")
    (home / "records/sessions.jsonl").write_text(json.dumps({"run": "r1", "session": "intake-1", "task_type": "intake",
                                                             "model": "m", "cost_usd": 0.5, "minutes": 2}) + "\n")
    out = D.api_learning(home)
    v = {x["version"]: x["tags"] for x in out["timeline"]}
    assert "current" in v[3] and "on trial" in v[3] and "kept" in v[2]
    sec = {s["title"]: s for s in out["sections"]}
    assert sec["The shape"]["status"] == "base" and sec["The shape"]["applies_when"] == "—"
    r1 = sec["Lessons from r1"]
    assert r1["status"] == "on trial" and r1["learned_from"] == ["r1"] and r1["proposals"] == ["fast-tests"]
    assert "real-time" in r1["applies_when"] and r1["kinds"] == ["real-time"]
    assert out["costs"][0]["held"] == 1 and out["costs"][0]["mean_cost"] == 0.5
    assert [x["run"] for x in out["lessons"]] == ["r1"]
    assert "56 / 59" not in json.dumps(out)
    with pytest.raises(D.Refused):
        D.api_home_file(home, "records", "notes/scorecard-1.md")


def add_running(home: Path) -> None:
    """review-1 is running: its transcript's last tool call has no result yet."""
    r = home / "r1"
    t = time.time()
    (r / "status/review-1.json").write_text(json.dumps({"state": "running", "started_at": t - 120, "parent": "qa-1",
                                                         "role": "library/roles/reviewer.yaml", "model": "claude-opus-5-5", "budget_usd": 3}))
    events = [
        {"type": "assistant", "timestamp": ts(t - 100), "message": {"content": [{"type": "text", "text": "Running the suite."}]}},
        {"type": "assistant", "timestamp": ts(t - 90), "message": {"content": [{"type": "tool_use", "id": "a", "name": "Read", "input": {"file_path": "/ceres/repo/server/game.js"}}]}},
        {"type": "user", "timestamp": ts(t - 89), "message": {"content": [{"type": "tool_result", "tool_use_id": "a", "content": "x", "is_error": True}]}},
        {"type": "assistant", "timestamp": ts(t - 30), "message": {"content": [{"type": "tool_use", "id": "b", "name": "Bash", "input": {"command": "npm test"}}]}},
    ]
    (r / "logs/review-1.jsonl").write_text("\n".join(json.dumps(e) for e in events) + "\n")


@pytest.mark.parametrize("rel", ["../secret.txt", "artifacts/../../secret.txt", "/etc/passwd", "logs/intake-1.jsonl",
                                 "status/intake-1.json", "artifacts/../policy/../../secret.txt"])
def test_artifact_traversal_refused(home: Path, rel: str) -> None:
    with pytest.raises(D.Refused):
        D.api_artifact(home, "r1", rel, None)


def test_paths_refused(home: Path) -> None:
    for name in ("..", "../runs", "r1/../..", ".hidden"):
        with pytest.raises(D.Refused):
            D.get_run(home, name)
    with pytest.raises(D.Refused):
        D.api_home_file(home, "library", "../secret.txt")
    with pytest.raises(D.Refused):
        D.api_home_file(home, "records", "../../secret.txt")
    with pytest.raises(D.Refused):
        D.api_session(home, "r1", "../intake-1")
    with pytest.raises(D.Refused):
        D.api_artifact(home, "r1", "artifacts/brief/brief.md", "HEAD; rm -rf /")


@pytest.fixture
def server(home: Path):
    D.Handler.home = home
    D.Handler.hosts = set()
    srv = ThreadingHTTPServer(("127.0.0.1", 0), D.Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield srv.server_address[1]
    srv.shutdown()


def raw_get(port: int, path: str, host: str | None = None) -> tuple[int, bytes]:
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    c.putrequest("GET", path, skip_host=host is not None)
    if host is not None:
        c.putheader("Host", host)
    c.endheaders()
    r = c.getresponse()
    return r.status, r.read()


def test_http_traversal_refused(server: int) -> None:
    for path in ("/api/runs/r1/artifact?path=..%2F..%2Fsecret.txt", "/api/runs/..%2F/artifact?path=secret.txt",
                 "/api/library/file?path=..%2Fsecret.txt", "/assets/../../secret.txt", "/assets/%2e%2e/%2e%2e/%2e%2e/secret.txt"):
        code, body = raw_get(server, path)
        assert code in (403, 404, 400), path
        assert b"not for the web" not in body
    code, body = raw_get(server, "/api/v2/home")
    assert code == 200 and json.loads(body)["runs"][0]["name"] == "r1"


def test_host_and_origin_checks(home: Path) -> None:
    hosts = {"10.0.0.5:8765"}
    assert D.host_allowed("10.0.0.5:8765", hosts, 8765)
    assert D.host_allowed("mac.tail1234.ts.net:8765", hosts, 8765)
    assert not D.host_allowed("evil.example.com:8765", hosts, 8765)
    assert not D.host_allowed("mac.local:9999", hosts, 8765)


def test_post_needs_json_and_same_origin(server: int, home: Path) -> None:
    c = http.client.HTTPConnection("127.0.0.1", server, timeout=10)
    c.request("POST", "/api/runs/r1/stop", body="confirm=r1", headers={"Content-Type": "application/x-www-form-urlencoded"})
    assert c.getresponse().status == 415
    c = http.client.HTTPConnection("127.0.0.1", server, timeout=10)
    c.request("POST", "/api/runs/r1/stop", body=json.dumps({"confirm": "r1"}),
              headers={"Content-Type": "application/json", "Origin": "http://evil.example.com"})
    assert c.getresponse().status == 403


# ---- start --------------------------------------------------------------------

@pytest.fixture
def spawned(monkeypatch: pytest.MonkeyPatch) -> list:
    calls: list = []
    monkeypatch.setattr(D, "spawn", lambda cmd, log: calls.append((cmd, log)) or 4242)
    monkeypatch.setattr(D, "launcher_pids", lambda run, table=None: [])
    monkeypatch.setattr(D.shutil, "which", lambda name: "/opt/bin/uv")
    return calls


def start_body(**over: object) -> dict:
    b = {"name": "r2", "idea": "A tiny app.\n", "model": "claude-opus-5-5", "budget": 3, "limits": dict(LIMITS)}
    b.update(over)
    return b


def test_start_writes_limits_idea_and_spawns(home: Path, spawned: list) -> None:
    out = D.start_run(home, start_body())
    run = home / "r2"
    assert yaml.safe_load((run / "policy/limits.yaml").read_text()) == LIMITS
    assert list(yaml.safe_load((run / "policy/limits.yaml").read_text())) == list(D.LIMIT_ORDER)
    assert (run / "idea.md").read_text() == "A tiny app.\n"
    cmd, log = spawned[0]
    assert cmd == ["/opt/bin/uv", "run", "--quiet", "runtime/launcher.py", "start", str(run.resolve()), "--idea",
                   str(run.resolve() / "idea.md"), "--model", "claude-opus-5-5", "--budget", "3"]
    assert log == home / "r2-launcher.log" and out["pid"] == 4242


def test_start_spawn_is_detached(home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    seen = {}

    class P:
        pid = 7

    def fake(cmd, **kw):  # noqa: ANN001, ANN003
        seen.update(kw, cmd=cmd)
        return P()
    monkeypatch.setattr(D.subprocess, "Popen", fake)
    assert D.spawn(["uv", "x"], home / "x.log") == 7
    assert seen["start_new_session"] is True and seen["cwd"] == D.REPO and "shell" not in seen


@pytest.mark.parametrize("over", [{"name": "r1"}, {"name": "../evil"}, {"name": "-x"}, {"name": "library"}, {"idea": " "},
                                  {"model": ""}, {"budget": 0}, {"budget": 99}, {"model": "m; rm -rf /"}])
def test_start_refused(home: Path, spawned: list, over: dict) -> None:
    before = sorted(p.name for p in home.iterdir())
    with pytest.raises(D.Refused):
        D.start_run(home, start_body(**over))
    assert sorted(p.name for p in home.iterdir()) == before and not spawned


def test_start_from_an_earlier_run(home: Path, spawned: list) -> None:
    (home / "r1/repos/app.git").mkdir(parents=True)
    D.start_run(home, start_body(**{"from": "r1"}))
    cmd, _ = spawned[0]
    assert cmd[-2:] == ["--from", "run:r1"]


@pytest.mark.parametrize("prev", ["nope", "../r1", "r1/../..", "library", "r2", "github:me/x", "path:/etc", ["r1"]])
def test_start_from_only_an_earlier_run_with_code(home: Path, spawned: list, prev: object) -> None:
    """Only an earlier run here: GitHub and folder sources stay on the command line (no login on the network)."""
    (home / "r1/repos/app.git").mkdir(parents=True, exist_ok=True)
    before = sorted(p.name for p in home.iterdir())
    with pytest.raises(D.Refused):
        D.start_run(home, start_body(**{"from": prev}))
    assert sorted(p.name for p in home.iterdir()) == before and not spawned


@pytest.mark.parametrize("key", list(LIMITS))
def test_start_needs_every_limit(home: Path, spawned: list, key: str) -> None:
    lim = dict(LIMITS)
    del lim[key]
    with pytest.raises(D.Refused):
        D.start_run(home, start_body(limits=lim))
    assert not (home / "r2").exists() and not spawned


def test_start_refused_while_launcher_runs(home: Path, spawned: list, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(D, "launcher_pids", lambda run, table=None: [99])
    with pytest.raises(D.Refused):
        D.start_run(home, start_body())
    assert not (home / "r2").exists() and not spawned


def test_launcher_pids_matches_only_that_run(tmp_path: Path) -> None:
    run = tmp_path / "arena"
    run.mkdir()
    (tmp_path / "arena-10").mkdir()
    table = [f"11 uv run --quiet runtime/launcher.py start {run} --idea x --model m --budget 1",
             f"12 python runtime/launcher.py watch {tmp_path / 'arena-10'}",
             f"13 python runtime/launcher.py timeline {run}",
             f"14 python control-room/dashboard.py {tmp_path}"]
    assert D.launcher_pids(run, table) == [11]


# ---- answer -------------------------------------------------------------------

def test_answer_writes_once_under_approvals(home: Path) -> None:
    q = D.api_question(home, "r1")["questions"][0]
    ch = q["choices"]
    assert ch["nest"] == "picks" and ch["notes_key"] == "note"
    assert [(c["id"], [o["id"] for o in c["options"]]) for c in ch["choices"]] == [("C1", ["A", "B"]), ("C2", ["a", "b"])]
    out = D.answer(home, "r1", {"question": "artifacts/question/q.md", "approve": True, "picks": {"C1": "A", "C2": "b"},
                                "extra": {"max_players": "6"}, "notes": "Fine by me."})
    f = home / "r1/policy/approvals/ledger.yaml"
    assert out["written"] == "policy/approvals/ledger.yaml"
    y = yaml.safe_load(f.read_text())
    assert y == {"picks": {"C1": "A", "C2": "b"}, "max_players": "6", "approve": True, "note": "Fine by me."}
    assert "# written by the user in the control room" in f.read_text()
    with pytest.raises(D.Refused) as e:
        D.answer(home, "r1", {"question": "artifacts/question/q.md", "approve": False, "notes": "again"})
    assert e.value.code == 409 and yaml.safe_load(f.read_text())["approve"] is True


@pytest.mark.parametrize("target", ["policy/limits.yaml", "policy/approvals/../limits.yaml", "artifacts/x.yaml",
                                    "../policy/approvals/x.yaml", "policy/approvals/sub/x.yaml", "/tmp/x.yaml", ""])
def test_answer_refuses_files_outside_approvals(home: Path, target: str) -> None:
    (home / "r1/artifacts/question/bad.md").write_text(f"---\nanswer_file: {target}\n---\n# Q\n")
    before = (home / "r1/policy/limits.yaml").read_text()
    with pytest.raises(D.Refused):
        D.answer(home, "r1", {"question": "artifacts/question/bad.md", "approve": True})
    assert (home / "r1/policy/limits.yaml").read_text() == before
    assert list((home / "r1/policy/approvals").iterdir()) == []


@pytest.mark.parametrize("body", [{"question": "../question/q.md", "approve": True}, {"question": "artifacts/question/q.md"},
                                  {"question": "artifacts/question/q.md", "approve": True, "picks": {"approve": "false"}},
                                  {"question": "artifacts/question/q.md", "approve": True, "extra": {"a b": "c"}}])
def test_answer_refuses_bad_bodies(home: Path, body: dict) -> None:
    with pytest.raises(D.Refused):
        D.answer(home, "r1", body)
    assert not (home / "r1/policy/approvals/ledger.yaml").exists()


# ---- stop ---------------------------------------------------------------------

def test_stop_signals_launcher_and_kills_containers(home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    sent, killed = [], []
    monkeypatch.setattr(D, "launcher_pids", lambda run, table=None: [101, 102])
    monkeypatch.setattr(D, "kill", lambda pid, sig: sent.append((pid, sig)))
    monkeypatch.setattr(D, "alive", lambda pid: False)
    monkeypatch.setattr(D, "run_containers", lambda h, run: ["ceres-r1-qa-1", "ceres-r1-proxy"])
    monkeypatch.setattr(D, "docker_kill", lambda names: killed.extend(names))
    with pytest.raises(D.Refused):
        D.stop_run(home, "r1", {"confirm": "nope"})
    assert not sent and not killed
    out = D.stop_run(home, "r1", {"confirm": "r1"})
    assert sent == [(101, D.signal.SIGINT), (102, D.signal.SIGINT)]
    assert killed == ["ceres-r1-qa-1", "ceres-r1-proxy"] and out["terminated"] == []


def test_run_containers_only_this_run(home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (home / "r1-b/policy").mkdir(parents=True)

    class R:
        stdout = "ceres-r1-qa-1\nceres-r1-proxy\nceres-r1-b-qa-1\nceres-r1-unknown\nother\nceres-r10-qa-1\n"
    monkeypatch.setattr(D.subprocess, "run", lambda *a, **k: R())
    assert sorted(D.run_containers(home, home / "r1")) == ["ceres-r1-proxy", "ceres-r1-qa-1"]


def test_run_time_excludes_later_sessions() -> None:
    t = 1_800_000_000.0
    def row(sid, start, end, running=False, role="x", parent="lead"):
        return {"sid": sid, "start": start, "end": end, "state": "running" if running else "finished", "role": role, "parent": parent}
    rows = [row("intake-1", t, t + 600), row("accept-1", t + 700, t + 1200, role="acceptance"), row("retro-1", t + 1250, t + 1500),
            row("lib-2", t + 1500 + 3 * 3600, t + 1500 + 3 * 3600 + 300)]
    t0, t1, live, later = D.M.span(rows)
    assert (t0, t1, live, later) == (t, t + 1500, False, {"lib-2"})
    # a long wait before acceptance (the user's answer) is part of the run
    rows2 = [row("intake-1", t, t + 600), row("intake-2", t + 600 + 5 * 3600, t + 600 + 5 * 3600 + 60)]
    assert D.M.span(rows2)[3] == set()
    # picked up again: a later session running now makes the run live, nothing later
    rows3 = rows[:3] + [row("lib-2", t + 1500 + 3 * 3600, None, running=True)]
    t0, t1, live, later = D.M.span(rows3)
    assert live and later == set()


def test_home_and_run_page_agree_on_time() -> None:
    """Home rows, the metro, the Compare table and the run page use one run time: from the approval to the end."""
    import sys as _s
    _s.path.insert(0, str(Path(__file__).parent / "fixtures"))
    from make_fixtures import restore_mtimes
    fx = Path(__file__).parent / "fixtures/home"
    restore_mtimes(fx)
    for name in ("arena-10", "arena-3"):
        m = D.M.build(fx, fx / name, launcher_alive=False)
        assert m["minutesFrom"] == "approval"
        assert D.run_summary(fx, fx / name)["minutes"] == m["minutes"]
        assert next(l for l in D.api_metro(fx, [name])["lines"])["minutes"] == m["minutes"]

def test_approve_needs_every_choice_or_a_note(home: Path) -> None:
    body = {"question": "artifacts/question/q.md", "approve": True, "picks": {"C1": "A"}}
    with pytest.raises(D.Refused) as e:
        D.answer(home, "r1", body)
    assert "C2" in str(e.value)
    assert not (home / "r1/policy/approvals/ledger.yaml").exists()
    with pytest.raises(D.Refused):
        D.answer(home, "r1", {"question": "artifacts/question/q.md", "approve": False, "picks": {"C1": "A", "C2": "a"}})
    out = D.answer(home, "r1", {**body, "notes": "Take the panel's pick for C2."})
    assert yaml.safe_load(out["content"])["picks"] == {"C1": "A"}


def test_recommended_option(home: Path) -> None:
    ch = D.api_question(home, "r1")["questions"][0]["choices"]["choices"]
    assert [c["recommended"] for c in ch] == ["B", None]


def make_repo(home: Path, tmp: Path) -> str:
    """A bare repo r1/repos/app.git with one commit on main and one on feature."""
    import subprocess
    env = {"PATH": "/usr/bin:/bin:/opt/homebrew/bin", "HOME": str(tmp), "GIT_CONFIG_NOSYSTEM": "1",
           "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@x", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@x"}
    bare = home / "r1/repos/app.git"
    bare.parent.mkdir(parents=True)
    w = tmp / "w"
    for cmd in (["git", "init", "-q", "--bare", "-b", "main", str(bare)], ["git", "init", "-q", "-b", "main", str(w)]):
        subprocess.run(cmd, check=True, env=env)
    (w / "app.py").write_text("print('hi')\n")
    for cmd in (["git", "add", "."], ["git", "commit", "-qm", "one"], ["git", "push", "-q", str(bare), "main"],
                ["git", "checkout", "-qb", "feature"], ["git", "commit", "-q", "--allow-empty", "-m", "two"], ["git", "push", "-q", str(bare), "feature"]):
        subprocess.run(cmd, check=True, cwd=w, env=env)
    return subprocess.run(["git", "rev-parse", "main"], cwd=w, env=env, capture_output=True, text=True).stdout.strip()


def test_code_download(home: Path, tmp_path: Path) -> None:
    import io
    import zipfile
    sha = make_repo(home, tmp_path)
    code = D.api_code(home, "r1")["repos"]
    assert code[0]["repo"] == "app" and code[0]["ref"] == "main" and code[0]["label"] == f"main · {sha[:7]}"
    assert code[0]["github"] is None and set(code[0]["branches"]) == {"main", "feature"}
    fname, data = D.code_zip(home, "r1", "app", "main")
    assert fname == f"r1-app-{sha[:7]}.zip"
    assert zipfile.ZipFile(io.BytesIO(data)).namelist() == ["app/", "app/app.py"]
    for repo, ref in (("nope", "main"), ("app", "nope"), ("../app", "main"), ("app", "main; rm -rf /"), ("app", "--output=/tmp/x")):
        with pytest.raises(D.Refused):
            D.code_zip(home, "r1", repo, ref)
    # accepted when the newest acceptance names main's sha
    (home / "r1/artifacts/acceptance").mkdir()
    (home / "r1/artifacts/acceptance/a.md").write_text(f"# Acceptance\n\nVerdict: ACCEPTED main {sha[:7]}.\n")
    assert D.api_code(home, "r1")["repos"][0]["label"] == f"main · {sha[:7]} · accepted"


def test_github_link_only_when_recorded(home: Path, tmp_path: Path) -> None:
    make_repo(home, tmp_path)
    assert D.api_code(home, "r1")["repos"][0]["github"] is None
    (home / "r1/status/release.json").write_text(json.dumps({"owner": "pat", "private": True, "repos": {"app": "r1-app"}}))
    assert D.api_code(home, "r1")["repos"][0]["github"] == "https://github.com/pat/r1-app"
    (home / "r1/status/release.json").write_text(json.dumps({"owner": "pat", "repos": {"app": "javascript:alert(1)"}}))
    assert D.api_code(home, "r1")["repos"][0]["github"] is None


def test_metro_shape(home: Path) -> None:
    m = D.api_metro(home, None)
    assert m["lines"][0]["run"] == "r1" and "scorecard" not in m["lines"][0]


def test_running_session_in_model(home: Path) -> None:
    add_running(home)
    m = D.M.build(home, home / "r1", launcher_alive=True)
    assert m["state"] == "running" and [w["sid"] for w in m["now"]["working"]] == ["review-1"]
    w = m["now"]["working"][0]
    assert w["lastStep"]["label"] == "Bash · npm test" and w["lastStep"]["pending"] is True and w["text"] == "Running the suite."
    assert any(x["kind"] == "start" and x["sid"] == "review-1" for x in m["story"])
    lane = next(l for l in m["lanes"] if l["role"] == "reviewer")
    assert lane["sessions"][0]["state"] == "running" and lane["sessions"][0]["end"] is None


def test_v2_logs(home: Path) -> None:
    add_running(home)
    (home / "r1-launcher.log").write_text("started intake-1 (library/seed/intake.yaml) from user\nwaiting for the user\n")
    out = D.v2_logs(home, "r1", {})
    types = {e["type"] for e in out["events"]}
    assert all(e["error"] for e in out["events"] if e["type"] == "command") and {"message", "lifecycle"} <= types   # "what happened"
    assert any(e["id"] == "review-1~1" for e in out["events"])                     # an errored command shows under errors too
    allev = D.v2_logs(home, "r1", {"filter": "all", "limit": "3"})
    assert len(allev["events"]) == 3 and allev["cursor"] == allev["events"][-1]["id"]
    older = D.v2_logs(home, "r1", {"filter": "all", "limit": "3", "cursor": allev["cursor"]})
    assert not {e["id"] for e in older["events"]} & {e["id"] for e in allev["events"]}
    assert [e["text"] for e in D.v2_logs(home, "r1", {"filter": "commands", "agent": "intake-1"})["events"]] == ["Bash · ls"]
    assert [e["id"] for e in D.v2_logs(home, "r1", {"filter": "errors"})["events"]] == ["review-1~1"]
    with pytest.raises(D.Refused):
        D.v2_logs(home, "r1", {"filter": "nope"})


def get(port: int, path: str, headers: dict | None = None) -> tuple[int, dict, bytes]:
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=20)
    c.request("GET", path, headers=headers or {})
    r = c.getresponse()
    return r.status, dict(r.getheaders()), r.read()


def test_v2_run_model_etag(server: int) -> None:
    code, hdr, body = get(server, "/api/v2/runs/r1")
    assert code == 200 and json.loads(body)["run"] == "r1" and "rows" not in json.loads(body)["reqs"]
    code, _, _ = get(server, "/api/v2/runs/r1", {"If-None-Match": hdr["ETag"]})
    assert code == 304
    code, _, body = get(server, "/api/v2/runs/r1/reqs")
    assert code == 200 and "rows" in json.loads(body)
    code, _, body = get(server, "/api/v2/home")
    assert code == 200 and json.loads(body)["runs"][0]["name"] == "r1"
    assert get(server, "/api/v2/stream?scope=run:../x")[0] == 400


def read_events(resp, want: int, timeout: float = 15) -> list[tuple[str, str, dict]]:
    """Read SSE events (event, id, data) until `want` have arrived."""
    out, ev, eid, data = [], "", "", ""
    end = time.time() + timeout
    while len(out) < want and time.time() < end:
        line = resp.fp.readline().decode()
        if not line:
            break
        line = line.rstrip("\n")
        if line.startswith("event: "):
            ev = line[7:]
        elif line.startswith("id: "):
            eid = line[4:]
        elif line.startswith("data: "):
            data = line[6:]
        elif line == "" and ev:
            out.append((ev, eid, json.loads(data)))
            ev, eid, data = "", "", ""
    return out


def test_v2_stream_snapshot_patch_and_replay(server: int, home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(D, "launcher_pids", lambda run, table=None: [1])
    add_running(home)
    c = http.client.HTTPConnection("127.0.0.1", server, timeout=20)
    c.request("GET", "/api/v2/stream?scope=run:r1")
    r = c.getresponse()
    first = read_events(r, 2)
    assert [e[0] for e in first] == ["hello", "snapshot"] and first[1][2]["state"] == "running"
    snap_id = first[1][1]
    with open(home / "r1/logs/review-1.jsonl", "a") as fh:   # the session says something new
        fh.write(json.dumps({"type": "assistant", "timestamp": ts(time.time()), "message": {"content": [{"type": "text", "text": "All tests pass now."}]}}) + "\n")
    patch = read_events(r, 1)
    assert patch and patch[0][0] == "patch" and patch[0][2]["now"]["working"][0]["text"] == "All tests pass now."
    c.close()
    # reconnect with the snapshot's id: the missed patch is replayed, no snapshot
    c = http.client.HTTPConnection("127.0.0.1", server, timeout=20)
    c.request("GET", "/api/v2/stream?scope=run:r1", headers={"Last-Event-ID": snap_id})
    r = c.getresponse()
    ev = read_events(r, 2)
    assert [e[0] for e in ev] == ["hello", "patch"]
    c.close()


def test_idempotent_post(server: int, home: Path) -> None:
    body = json.dumps({"question": "artifacts/question/q.md", "approve": True, "picks": {"C1": "A", "C2": "a"}})
    hdr = {"Content-Type": "application/json", "Idempotency-Key": "k-1"}
    out = []
    for _ in range(2):
        c = http.client.HTTPConnection("127.0.0.1", server, timeout=20)
        c.request("POST", "/api/runs/r1/answer", body=body, headers=hdr)
        resp = c.getresponse()
        out.append((resp.status, json.loads(resp.read())))
    assert out[0] == out[1] and out[0][0] == 200      # the retry gets the first answer, not a 409


def test_tokens_are_write_only(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The control room replaces a token file (mode 600) and only ever reports set/when, never the value."""
    monkeypatch.setattr(D, "TOKEN_DIR", tmp_path / "ceres")
    assert D.token_status()["tokens"]["github"]["set"] is False
    secret = "ghp_" + "a1B2" * 9
    out = D.set_token({"name": "github", "value": f"  {secret}\n"})
    f = tmp_path / "ceres/github-token"
    assert f.read_text() == secret + "\n" and (f.stat().st_mode & 0o777) == 0o600
    assert out["tokens"]["github"]["set"] is True and secret not in json.dumps(out)
    for bad in ({"name": "github", "value": "hello"}, {"name": "claude", "value": secret}, {"name": "ssh", "value": secret},
                {"name": "github", "value": secret + "\nexport X=1"}):
        with pytest.raises(D.Refused) as e:
            D.set_token(bad)
        assert secret not in str(e.value)
    assert f.read_text() == secret + "\n"


def test_start_from_a_github_repo_or_folder(home: Path, spawned: list, tmp_path: Path) -> None:
    """The user chose no login for this (2026-11-20): GitHub and folder sources start from the control room too."""
    D.start_run(home, start_body(source="github:someone/lib@dev"))
    assert spawned[-1][0][-2:] == ["--from", "github:someone/lib@dev"]
    (tmp_path / "code").mkdir()
    D.start_run(home, start_body(name="r9", source=f"path:{tmp_path / 'code'}"))
    assert spawned[-1][0][-2:] == ["--from", f"path:{tmp_path / 'code'}"]


def test_update_release_needs_a_github_source(home: Path, spawned: list) -> None:
    with pytest.raises(D.Refused):
        D.start_run(home, start_body(limits={**LIMITS, "release": "update"}))
    D.start_run(home, start_body(source="github:someone/lib", limits={**LIMITS, "release": "update"}))
    assert spawned


@pytest.mark.parametrize("src", ["github:/etc", "github:a/b;rm", "path:rel", "path:/no/such/dir", "run:r1", "github:a/b c", ["x"]])
def test_start_refuses_a_bad_source(home: Path, spawned: list, src: object) -> None:
    before = sorted(p.name for p in home.iterdir())
    with pytest.raises(D.Refused):
        D.start_run(home, start_body(source=src))
    assert sorted(p.name for p in home.iterdir()) == before and not spawned


def test_limits_local_models_optional_and_checked() -> None:
    assert "local_models" not in D.limits_from(dict(LIMITS))
    assert D.limits_from({**LIMITS, "local_models": "host.docker.internal:11434"})["local_models"] == "host.docker.internal:11434"
    with pytest.raises(D.Refused):
        D.limits_from({**LIMITS, "local_models": "http://x/y"})
