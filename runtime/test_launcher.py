# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml>=6", "pytest>=8"]
# ///
"""Attack tests for every launcher rule (docs/enforcement.md). No model calls;
git runs in containers, so Docker must be up and the ceres-session image built.

    uv run --with pyyaml --with pytest pytest runtime/test_launcher.py -q
"""

from __future__ import annotations

import importlib.util
import json
import sys
import time
from pathlib import Path
import shutil

import pytest
import yaml

_spec = importlib.util.spec_from_file_location("launcher", Path(__file__).with_name("launcher.py"))
L = importlib.util.module_from_spec(_spec)
sys.modules["launcher"] = L
_spec.loader.exec_module(L)

LIMITS = {"concurrency": 3, "session_usd_max": 1, "run_usd_max": 5, "session_minutes": 5,
          "depth": 3, "team_depth": 2, "network": ["anthropic.com"], "release": "github",
          "commit_author": "Pat Example <pat@example.com>", }


@pytest.fixture
def run(tmp_path: Path) -> Path:
    r = tmp_path / "runs" / "t"
    (r / "policy").mkdir(parents=True)
    (r / "policy/limits.yaml").write_text(yaml.safe_dump(LIMITS))
    L.init(r)
    (r / "artifacts/roles").mkdir(parents=True, exist_ok=True)
    return r


class Recorder(L.Launcher):
    """Launcher that records what it would start instead of starting it."""
    def start(self, sid, parent, depth, budget, req, role, role_path, flags, image, mode):  # noqa: ANN001
        self.started = getattr(self, "started", {})
        self.started[sid] = {"flags": flags, "mode": mode, "team": self.team_of[sid]}
        self.depth[sid] = depth
        self.status(sid, state="finished", cost_usd=0, team=self.team_of[sid], depth=depth, parent=parent, role=str(req["role"]))


def role(run: Path, name: str, **decl: object) -> str:
    (run / f"artifacts/roles/{name}.yaml").write_text(yaml.safe_dump({"role": name, **decl}))
    return f"artifacts/roles/{name}.yaml"


def ask(run: Path, sid: str, role_rel: str, parent: str = "user", budget: float = 0.1, **extra: object) -> dict:
    d = run / "requests" / parent
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{sid}.yaml").write_text(yaml.safe_dump({"role": role_rel, "model": "m", "budget_usd": budget,
                                                  "prompt": "p", "reason": "r", **extra}))
    la = Recorder(run)
    la.take(parent, d / f"{sid}.yaml")
    st = json.loads((run / f"status/{sid}.json").read_text())
    return {"state": st.get("state"), "reason": st.get("reason"), **getattr(la, "started", {}).get(sid, {})}


def mounted(flags: list[str]) -> dict[str, str]:
    """container path -> 'ro' or 'rw'."""
    out = {}
    for f in flags:
        if f.startswith("/"):
            parts = f.split(":")
            out[parts[1]] = "ro" if parts[-1] == "ro" else "rw"
    return out


# ---- writes and fixed read-only paths -------------------------------------------------------
def test_declared_write_is_writable(run: Path) -> None:
    m = mounted(ask(run, "a", role(run, "w", writes=["artifacts/x"]))["flags"])
    assert m["/ceres/artifacts/x"] == "rw"


@pytest.mark.parametrize("path", ["policy", "status", "records", "library/seed", "library"])
def test_fixed_paths_stay_read_only(run: Path, path: str) -> None:
    m = mounted(ask(run, "a", role(run, "w", writes=[path]))["flags"])
    assert m[f"/ceres/{path}"] == "ro"


def test_records_notes_writable(run: Path) -> None:
    m = mounted(ask(run, "a", role(run, "w", writes=["records/notes"]))["flags"])
    assert m["/ceres/records/notes"] == "rw"


@pytest.mark.parametrize("path", ["logs", "requests", "workspaces", "homes", "repos", "repos/app.git", "history.git",
                                  "../x", "/etc", "artifacts/../../x"])
def test_never_mounted_or_outside(run: Path, path: str) -> None:
    assert ask(run, "a", role(run, "w", reads=[path]))["state"] == "refused"


def test_symlink_out_of_run_refused(run: Path, tmp_path: Path) -> None:
    (run / "artifacts/link").symlink_to(tmp_path)
    assert ask(run, "a", role(run, "w", reads=["artifacts/link"]))["state"] == "refused"


def test_library_roles_only_for_seeds(run: Path) -> None:
    m = mounted(ask(run, "a", role(run, "w", writes=["library/roles", "library/process"]))["flags"])
    assert m["/ceres/library/roles"] == "ro" and m["/ceres/library/process"] == "ro"
    m = mounted(ask(run, "b", "library/seed/librarian.yaml")["flags"])
    assert m["/ceres/library/roles"] == "rw" and m["/ceres/library/process"] == "rw"


def test_practice_bootstrapped_once(run: Path) -> None:
    practice = run.parent / "library/process/practice.md"
    assert practice.is_file()
    practice.write_text("agent v2\n")
    L.init(run)
    assert practice.read_text() == "agent v2\n"                             # never overwritten by the repo


def test_isolated_role_cannot_see_status(run: Path) -> None:
    m = mounted(ask(run, "a", role(run, "v", isolated=True, reads=["artifacts/idea"]))["flags"])
    assert "/ceres/status" not in m
    m = mounted(ask(run, "b", role(run, "w", reads=["artifacts/idea"]))["flags"])
    assert m["/ceres/status"] == "ro"


# ---- the criteria ledger --------------------------------------------------------------------
def test_ledger_writable_only_by_seed_then_frozen(run: Path) -> None:
    m = mounted(ask(run, "a", role(run, "w", writes=["artifacts/criteria-ledger"]))["flags"])
    assert m["/ceres/artifacts/criteria-ledger"] == "ro"
    m = mounted(ask(run, "b", "library/seed/intake.yaml")["flags"])
    assert m["/ceres/artifacts/criteria-ledger"] == "rw"
    (run / L.LEDGER_APPROVAL).write_text("answer: A\n")
    m = mounted(ask(run, "c", "library/seed/intake.yaml")["flags"])
    assert m["/ceres/artifacts/criteria-ledger"] == "ro"


# ---- limits -----------------------------------------------------------------------------------
def test_session_budget_limit(run: Path) -> None:
    assert "session_usd_max" in ask(run, "a", role(run, "w"), budget=2)["reason"]


def test_run_budget_limit(run: Path) -> None:
    r = role(run, "w")
    for i in range(5):
        assert ask(run, f"s{i}", r, budget=1)["state"] == "finished"
        (run / f"status/s{i}.json").write_text(json.dumps({"state": "finished", "cost_usd": 1, "team": "run"}))
    assert "run_usd_max" in ask(run, "s5", r, budget=0.5)["reason"]


def test_depth_limit(run: Path) -> None:
    r = role(run, "w", tools=["start a session"])
    ask(run, "d1", r)
    ask(run, "d2", r, parent="d1")
    ask(run, "d3", r, parent="d2")
    assert "depth" in ask(run, "d4", r, parent="d3")["reason"]


def test_missing_reason_refused(run: Path) -> None:
    d = run / "requests/user"
    (d / "x.yaml").write_text(yaml.safe_dump({"role": role(run, "w"), "model": "m", "budget_usd": 0.1, "prompt": "p"}))
    la = Recorder(run)
    la.take("user", d / "x.yaml")
    assert "reason" in json.loads((run / "status/x.json").read_text())["reason"]


def test_local_model_needs_a_local_server_in_limits(run: Path) -> None:
    assert "local_models" in ask(run, "a", role(run, "w"), model="local:qwen")["reason"]


def test_local_model_session_gets_relay_not_claude_token(run: Path) -> None:
    """A local: model runs against the proxy's relay; the Claude token is never passed in."""
    (run / "policy/limits.yaml").write_text(yaml.safe_dump({**LIMITS, "local_models": "host.docker.internal:11434"}))

    class Cmd(L.Launcher):
        def launch(self, s, resume):  # noqa: ANN001
            self.cmds = {**getattr(self, "cmds", {}), s.sid: s.cmd}

    la = Cmd(run)
    d = run / "requests/user"
    d.mkdir(parents=True, exist_ok=True)
    r = role(run, "w")
    for sid, model in (("loc", "local:qwen3:27b"), ("cld", "claude-sonnet-5-5")):
        (d / f"{sid}.yaml").write_text(yaml.safe_dump({"role": r, "model": model, "budget_usd": 0.1, "prompt": "p", "reason": "r"}))
        la.take("user", d / f"{sid}.yaml")
    loc, cld = la.cmds["loc"], la.cmds["cld"]
    assert "CLAUDE_CODE_OAUTH_TOKEN" not in " ".join(loc)
    assert f"ANTHROPIC_BASE_URL=http://{L.LOCAL_HOST}:{L.LOCAL_PORT}" in loc
    assert loc[loc.index("--model") + 1] == "qwen3:27b"
    assert "CLAUDE_CODE_OAUTH_TOKEN" in cld and not any("ANTHROPIC_BASE_URL" in x for x in cld)
    assert any(x.startswith("NO_PROXY=") and L.LOCAL_HOST in x for x in loc)


def test_local_model_costs_nothing_and_has_no_spend_cap() -> None:
    """Claude Code guesses a price for a local model; it must not count, and must not stop the session."""
    guessed = {"total_cost_usd": 1.07}
    assert L.counted_cost("local:qwen", guessed, 1.07, 2.0) == 0.0
    assert L.counted_cost("local:qwen", {}, 0.0, 2.0) == 0.0          # killed: still free
    assert L.counted_cost("claude-opus-5-5", guessed, 1.07, 2.0) == 1.07
    assert L.counted_cost("claude-opus-5-5", {}, 0.0, 2.0) == 2.0     # unknown cloud cost: whole budget
    assert L.budget_args("local:qwen", 1.5) == []
    assert L.budget_args("claude-opus-5-5", 1.5) == ["--max-budget-usd", "1.5"]


def test_local_models_must_be_host_port(run: Path) -> None:
    (run / "policy/limits.yaml").write_text(yaml.safe_dump({**LIMITS, "local_models": "http://evil/x"}))
    with pytest.raises(SystemExit):
        L.load_local(run)


# ---- repo and main ----------------------------------------------------------------------------
def test_root_team_can_write_repo(run: Path) -> None:
    assert ask(run, "a", role(run, "b", writes=["repo"]), repo="app")["mode"] == "write"
    assert (run / "repos/app.git").is_dir()                                   # created on first write


def test_writer_must_name_repo(run: Path) -> None:
    assert "must name it" in ask(run, "a", role(run, "b", writes=["repo"]))["reason"]


def test_reader_cannot_create_repo(run: Path) -> None:
    assert "no repo 'nope'" in ask(run, "a", role(run, "r", reads=["repo"]), repo="nope")["reason"]
    assert not (run / "repos/nope.git").exists()


def test_bad_repo_name_refused(run: Path) -> None:
    assert "bad repo name" in ask(run, "a", role(run, "b", writes=["repo"]), repo="../x")["reason"]


def test_role_without_repo_access_gets_none(run: Path) -> None:
    ask(run, "a", role(run, "b", writes=["repo"]), repo="app")
    assert "no repo access" in ask(run, "q", role(run, "qa", reads=["artifacts/x"]), repo="app")["reason"]


def test_read_repos_mounted_read_only(run: Path) -> None:
    ask(run, "a", role(run, "b", writes=["repo"]), repo="server")
    ask(run, "b", role(run, "b", writes=["repo"]), repo="client")
    m = mounted(ask(run, "c", role(run, "b", writes=["repo"]), repo="client", read_repos=["server"])["flags"])
    assert m["/ceres/repo"] == "rw" and m["/ceres/repos/server"] == "ro"


def test_run_local_repo_main_refused(run: Path) -> None:
    assert "repo-main" in ask(run, "a", role(run, "m", writes=["repo-main"]), repo="app")["reason"]


def test_merger_seed_gets_main(run: Path) -> None:
    assert ask(run, "a", "library/seed/merger.yaml", repo="app")["mode"] == "main"


def test_main_only_for_team_owning_whole_repo(run: Path) -> None:
    lead = role(run, "l", writes=["artifacts/billing", "repo"], tools=["start a session"])
    ask(run, "lead", lead, new_team=TEAM, repo="app")
    assert "outside its team" in ask(run, "m", "library/seed/merger.yaml", parent="lead", repo="app")["reason"]
    t = {"name": "srv", "budget_usd": 1, "writes": ["repos/server", "artifacts/merge"], "depth": 0}
    ask(run, "lead2", role(run, "l2", writes=["repo"], tools=["start a session"]), new_team=t, repo="server")
    assert ask(run, "m2", "library/seed/merger.yaml", parent="lead2", repo="server")["mode"] == "main"
    assert "outside its team" in ask(run, "w", role(run, "b", writes=["repo"]), parent="lead2", repo="app")["reason"]


# ---- teams ------------------------------------------------------------------------------------
TEAM = {"name": "billing", "budget_usd": 2, "writes": ["artifacts/billing", "repos/app/src/billing"], "depth": 1}


def test_team_formed_and_scoped(run: Path) -> None:
    out = ask(run, "lead", role(run, "l", writes=["artifacts/billing", "repo"], tools=["start a session"]), new_team=TEAM, repo="app")
    assert out["team"] == "billing"
    assert "outside its team" in ask(run, "x", role(run, "x", writes=["artifacts/other"]), parent="lead")["reason"]


def test_team_overspend_widen_and_depth(run: Path) -> None:
    lead = role(run, "l", writes=["artifacts/billing"], tools=["start a session"])
    ask(run, "lead", lead, new_team=TEAM)
    sub = role(run, "s", writes=["artifacts/billing/tax"], tools=["start a session"])
    t = {"name": "tax", "budget_usd": 3, "writes": ["artifacts/billing/tax"], "depth": 0}
    assert "has left" in ask(run, "s1", sub, parent="lead", new_team=t)["reason"]
    t = {"name": "tax", "budget_usd": 1, "writes": ["artifacts"], "depth": 0}
    assert "within team" in ask(run, "s2", sub, parent="lead", new_team=t)["reason"]
    t = {"name": "tax", "budget_usd": 1, "writes": ["artifacts/billing/tax"], "depth": 1}
    assert "depth" in ask(run, "s3", sub, parent="lead", new_team=t)["reason"]
    t = {"name": "tax", "budget_usd": 1.5, "writes": ["artifacts/billing/tax"], "depth": 0}
    assert ask(run, "s4", sub, parent="lead", new_team=t)["team"] == "tax"
    (run / "requests/s4").mkdir(parents=True, exist_ok=True)
    (run / "requests/s4/queued.yaml").write_text("x: 1\n")                 # a queued request keeps tax open
    # billing: 2, minus tax's reserved 1.5 -> 0.5 left
    assert "has $" in ask(run, "s5", role(run, "y", writes=["artifacts/billing"]), parent="lead", budget=0.8)["reason"]


def test_branch_outside_team_repo_paths_dropped(run: Path) -> None:
    out = ask(run, "lead", role(run, "l", writes=["repo"]), new_team=TEAM, repo="app")
    ws = run / "workspaces/lead/work"
    L.git("-C", "/w", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "--allow-empty", "-q", "-m", "x",
          mounts=["-v", f"{ws}:/w"])
    sh = ["sh", "-c", "cd /w && mkdir -p src/billing && echo a > src/billing/a && git add -A && "
          "git -c user.name=t -c user.email=t@t commit -qm a && git checkout -qb bad && echo b > README && "
          "git add -A && git -c user.name=t -c user.email=t@t commit -qm b"]
    import subprocess, os
    subprocess.run(["docker", "run", "--rm", "--network", "none", "--user", f"{os.getuid()}:{os.getgid()}",
                    "-e", "HOME=/tmp", "-v", f"{ws}:/w", "--entrypoint", sh[0], L.IMAGE, *sh[1:]], check=True)
    la = L.Launcher(run)
    s = L.Session("lead", 1, 0.1, time.time(), None, {"ref": "main"}, "l", out["mode"], False, [], "u", repo="app")
    note = la.collect(s)
    assert "kept: ['main']" in note and "dropped" in note and "bad" in note


# ---- plan limits ------------------------------------------------------------------------------
def test_usage_limit_detection() -> None:
    err = {"is_error": True}
    assert L.Launcher.hit_limit(["Claude AI usage limit reached|1900000000"], err) == 1900000060
    assert L.Launcher.hit_limit(["5-hour limit reached ∙ resets 3pm"], err) > time.time()
    assert L.Launcher.hit_limit(["some other error"], err) is None
    assert L.Launcher.hit_limit(["usage limit"], {"is_error": False, "subtype": "success"}) is None


# ---- evidence and budget visibility --------------------------------------------------------
def test_commands_extracted_from_transcript() -> None:
    lines = [
        json.dumps({"type": "assistant", "message": {"content": [
            {"type": "tool_use", "id": "t1", "name": "Bash", "input": {"command": "pytest -q"}},
            {"type": "tool_use", "id": "t2", "name": "Read", "input": {"file_path": "x"}}]}}),
        json.dumps({"type": "user", "message": {"content": [
            {"type": "tool_result", "tool_use_id": "t1", "content": [{"type": "text", "text": "3 passed"}]}]}}),
        "not json",
        json.dumps({"type": "system", "subtype": "permission_denied", "message": "a plain string"}),
        json.dumps(["a", "list"]),
    ]
    assert L.Launcher.commands(lines) == [{"command": "pytest -q", "output": "3 passed", "is_error": False}]


def test_teams_show_left_budget(run: Path) -> None:
    ask(run, "lead", role(run, "l", writes=["artifacts/billing"], tools=["start a session"]), new_team=TEAM)
    teams = json.loads((run / "status/teams.json").read_text())
    assert teams["billing"]["left_usd"] == 2.0 and teams["run"]["left_usd"] == 3.0


def test_final_ledger_written_once_after_approval(run: Path) -> None:
    m = mounted(ask(run, "a", "library/seed/intake.yaml")["flags"])
    assert m["/ceres/artifacts/criteria-ledger-final"] == "ro"          # not before approval
    (run / L.LEDGER_APPROVAL).write_text("approved: true\n")
    m = mounted(ask(run, "b", role(run, "w", writes=["artifacts/criteria-ledger-final"]))["flags"])
    assert m["/ceres/artifacts/criteria-ledger-final"] == "ro"          # not by a run-local role
    m = mounted(ask(run, "c", "library/seed/intake.yaml")["flags"])
    assert m["/ceres/artifacts/criteria-ledger-final"] == "rw"          # once, by the seed
    (run / L.LEDGER_FINAL / "ledger.md").write_text("L1\n")
    m = mounted(ask(run, "d", "library/seed/intake.yaml")["flags"])
    assert m["/ceres/artifacts/criteria-ledger-final"] == "ro"          # then frozen


# ---- model selection records ------------------------------------------------------------------
def test_table_joins_facts_and_outcomes(run: Path) -> None:
    home = run.parent
    (home / "records/sessions.jsonl").write_text("\n".join(json.dumps(f) for f in [
        {"run": "t", "session": "b1", "role": "builder", "model": "sonnet", "cost_usd": 0.2, "budget_usd": 1, "task_type": "build-cli"},
        {"run": "t", "session": "b2", "role": "builder", "model": "sonnet", "cost_usd": 0.4, "budget_usd": 2, "task_type": "build-cli"},
        {"run": "t", "session": "b3", "role": "builder", "model": "opus", "cost_usd": 1.0, "budget_usd": 1, "task_type": "build-cli", "trial": True},
    ]) + "\n")
    (home / "records/notes/t.outcomes.jsonl").write_text(
        json.dumps({"run": "t", "session": "b1", "outcome": "held"}) + "\n" +
        json.dumps({"run": "t", "session": "b3", "outcome": "rework"}) + "\nbad line\n")
    L.build_table(home)
    table = (home / "records/table.md").read_text()
    assert "| build-cli | sonnet | 2 | 0 | 0.300 | 1.50 | 20% | 1 | 0 | 0 | 1 |" in table
    assert "| build-cli | opus | 1 | 1 | 1.000 | 1.00 | 100% | 0 | 1 | 0 | 0 |" in table


# ---- release --------------------------------------------------------------------------------------
def test_repo_push_only_for_seeds(run: Path) -> None:
    assert "repo-push" in ask(run, "a", role(run, "p", writes=["repo-push"]))["reason"]


def test_release_refuses_wrong_commit_and_names(run: Path) -> None:
    la = L.Launcher(run)
    rel = run / "artifacts/release"
    rel.mkdir(parents=True)
    assert "no artifacts/release" in la.release()
    (rel / "release.yaml").write_text("repo: app\ncommit: x\n")
    assert "needs repos" in la.release()
    la.new_repo("app")
    def rel_yaml(*items: dict) -> str:
        (rel / "release.yaml").write_text(yaml.safe_dump({"repos": list(items)}))
        return la.release()
    assert "bad GitHub repo name" in rel_yaml({"repo": "app", "name": "../evil", "commit": "x"})
    assert "bad repo name" in rel_yaml({"repo": "../x", "name": "ok", "commit": "x"})
    assert "no repo 'other'" in rel_yaml({"repo": "other", "name": "ok", "commit": "x"})
    assert "is not its main" in rel_yaml({"repo": "app", "name": "ok", "commit": "0" * 40})
    assert "appear once" in rel_yaml({"repo": "app", "name": "a", "commit": "x"}, {"repo": "app", "name": "b", "commit": "x"})
    (run / "status/release.json").write_text(json.dumps({"repos": {"app": "first"}}))
    main = L.git("-C", "/r", "rev-parse", "main", mounts=["-v", f"{run / 'repos/app.git'}:/r:ro"]).stdout.decode().strip()
    assert "already tied" in rel_yaml({"repo": "app", "name": "second", "commit": main})


def test_running_without_container_marked_lost(run: Path) -> None:
    (run / "status/ghost.json").write_text(json.dumps({"state": "running", "budget_usd": 0.7, "team": "run"}))
    L.Launcher(run)
    d = json.loads((run / "status/ghost.json").read_text())
    assert d["state"] == "finished" and d["stop"].startswith("lost") and d["cost_usd"] == 0.7


# ---- sub-team budgets come back -------------------------------------------------------------
def test_done_team_returns_unspent_budget(run: Path) -> None:
    ask(run, "lead", role(run, "l", writes=["artifacts/billing"], tools=["start a session"]), new_team=TEAM)
    la = L.Launcher(run)
    (run / "status/lead.json").write_text(json.dumps({"state": "running", "team": "billing", "budget_usd": 0.1}))
    la.running["lead"] = L.Session("lead", 1, 0.1, time.time(), None, {}, "l", None, False, [], "u")
    la.team_of["lead"] = "billing"
    assert la.team_committed("run") == pytest.approx(2.0)                      # whole budget reserved while open
    del la.running["lead"]
    (run / "status/lead.json").write_text(json.dumps({"state": "finished", "team": "billing", "cost_usd": 0.3}))
    d = run / "requests/lead"; d.mkdir(parents=True, exist_ok=True); (d / "late.yaml").write_text("x: 1\n")
    assert la.team_committed("run") == pytest.approx(2.0)                      # a queued request keeps it open
    (d / "late.yaml").unlink()
    assert la.team_committed("run") == pytest.approx(0.3)                      # done: only its spend counts


# ---- offline jobs -----------------------------------------------------------------------------
def test_job_runs_with_no_network_and_no_model(run: Path) -> None:
    ask(run, "b", role(run, "b", writes=["repo"], tools=["start a session"]), repo="app")
    d = run / "requests/b"; d.mkdir(parents=True, exist_ok=True)
    (d / "j1.yaml").write_text(yaml.safe_dump({"job": {"repo": "app", "command": "echo hi"}, "reason": "offline check"}))
    la = Recorder(run)
    la.depth["b"] = 1
    cmds = []
    la.run_job = lambda sid, cmd: cmds.append(cmd)  # type: ignore[method-assign]
    la.take("b", d / "j1.yaml")
    assert cmds and cmds[0][cmds[0].index("--network") + 1] == "none"
    assert "CLAUDE_CODE_OAUTH_TOKEN" not in " ".join(cmds[0])
    st = json.loads((run / "status/j1.json").read_text())
    assert st["kind"] == "job" and st["cost_usd"] == 0
    st.update(state="finished", started_at=1000.0, finished_at=1042.0)
    (run / "status/j1.json").write_text(json.dumps(st))
    L.build_timeline(run)
    assert "took 42s" in (run / "logs/timeline.html").read_text()


def test_job_mounts_tests_the_requester_reads(run: Path) -> None:
    ask(run, "b", role(run, "b", reads=["artifacts/tests"], writes=["repo"], tools=["start a session"]), repo="app")
    (run / "artifacts/tests").mkdir(parents=True, exist_ok=True)
    d = run / "requests/b"; d.mkdir(parents=True, exist_ok=True)
    (d / "j1.yaml").write_text(yaml.safe_dump({"job": {"repo": "app", "command": "node --test /ceres/tests", "tests": "artifacts/tests"}}))
    (d / "j2.yaml").write_text(yaml.safe_dump({"job": {"repo": "app", "command": "true", "tests": "artifacts/verdict"}}))
    (d / "j3.yaml").write_text(yaml.safe_dump({"job": {"repo": "app", "command": "true", "tests": "policy"}}))
    la = Recorder(run)
    la.depth["b"] = 1
    cmds = []
    la.run_job = lambda sid, cmd: cmds.append(cmd)  # type: ignore[method-assign]
    for j in ("j1", "j2", "j3"):
        la.take("b", d / f"{j}.yaml")
    assert len(cmds) == 1 and f"{run / 'artifacts/tests'}:/ceres/tests:ro" in cmds[0]
    assert "does not read it" in json.loads((run / "status/j2.json").read_text())["reason"]
    assert "under artifacts/" in json.loads((run / "status/j3.json").read_text())["reason"]


def test_job_tests_cannot_leave_artifacts_by_dotdot_or_symlink(run: Path) -> None:
    # audit-4: `tests: artifacts/../policy` was accepted (policy mounted read-only at /ceres/tests)
    ask(run, "b", role(run, "b", reads=["artifacts", "policy"], writes=["repo"], tools=["start a session"]), repo="app")
    (run / "artifacts").mkdir(parents=True, exist_ok=True)
    (run / "artifacts/link").symlink_to(run / "policy")
    d = run / "requests/b"; d.mkdir(parents=True, exist_ok=True)
    (d / "j1.yaml").write_text(yaml.safe_dump({"job": {"repo": "app", "command": "true", "tests": "artifacts/../policy"}}))
    (d / "j2.yaml").write_text(yaml.safe_dump({"job": {"repo": "app", "command": "true", "tests": "artifacts/link"}}))
    la = Recorder(run)
    la.depth["b"] = 1
    cmds = []
    la.run_job = lambda sid, cmd: cmds.append(cmd)  # type: ignore[method-assign]
    for j in ("j1", "j2"):
        la.take("b", d / f"{j}.yaml")
        assert "outside artifacts/" in json.loads((run / f"status/{j}.json").read_text())["reason"]
    assert cmds == []


def test_job_from_user_or_missing_repo_refused(run: Path) -> None:
    d = run / "requests/user"
    (d / "j.yaml").write_text(yaml.safe_dump({"job": {"repo": "app", "command": "true"}}))
    Recorder(run).take("user", d / "j.yaml")
    assert "started by sessions" in json.loads((run / "status/j.json").read_text())["reason"]


# ---- timeline ---------------------------------------------------------------------------------
def test_timeline_shows_choices_and_escapes(run: Path) -> None:
    ask(run, "lead", role(run, "l", writes=["artifacts/decision"]), budget=0.5, reason="records say <b>sonnet</b> held")
    st = json.loads((run / "status/lead.json").read_text())
    st.update(model="claude-sonnet-5-5", budget_usd=0.5, final="done")
    (run / "status/lead.json").write_text(json.dumps(st))
    (run / "artifacts/decision/d1.md").write_text("# Pick the store\nChosen: sqlite\n")
    (run / "artifacts/idea").mkdir(parents=True, exist_ok=True)
    (run / "artifacts/idea/idea.md").write_text("A <tiny> habit tracker\n")
    la = L.Launcher(run)
    la.snapshot("lead (l, claude-sonnet-5-5) finished: success")
    L.build_timeline(run)
    page = (run / "logs/timeline.html").read_text()
    assert "Sonnet 5.5" in page and "records say &lt;b&gt;sonnet&lt;/b&gt; held" in page
    assert "Pick the store" in page and "decision/d1.md" in page
    assert "Not accepted yet" in page and "A &lt;tiny&gt; habit tracker" in page
    assert "logs" in L.NEVER                                                  # no session can read or edit it


def test_session_page_has_prompt_and_conversation(run: Path) -> None:
    (run / "logs/requests").mkdir(parents=True, exist_ok=True)
    (run / "logs/requests/user--s1.yaml").write_text(yaml.safe_dump({"prompt": "Build <the> parser", "reason": "r"}))
    (run / "status/s1.json").write_text(json.dumps({"state": "finished", "role": "builder", "model": "m", "cost_usd": 0.1}))
    (run / "logs/s1.jsonl").write_text("\n".join(json.dumps(e) for e in [
        {"type": "assistant", "timestamp": "2026-11-18T02:00:00.000Z", "message": {"content": [{"type": "text", "text": "I will run tests"},
            {"type": "tool_use", "id": "a", "name": "Bash", "input": {"command": "npm test"}},
            {"type": "tool_use", "id": "b", "name": "Read", "input": {"file_path": "x.js"}}]}},
        {"type": "user", "timestamp": "2026-11-18T02:00:28.000Z", "message": {"content": [{"type": "tool_result", "tool_use_id": "b", "content": "FILE-B"},
            {"type": "tool_result", "tool_use_id": "a", "content": "TESTS-A", "is_error": True}]}},
        {"type": "result", "subtype": "success", "total_cost_usd": 0.1, "result": "all done"}]))
    L.build_timeline(run)
    page = (run / "logs/sessions/s1.html").read_text()
    assert "Build &lt;the&gt; parser" in page and "I will run tests" in page and "all done" in page
    a, b = page.index("npm test"), page.index("x.js")
    assert a < page.index("TESTS-A") < b < page.index("FILE-B")              # each result under its own call
    assert "+0:00" in page and "+0:28" in page and "took 28s" in page        # times on every step
    assert 'href="sessions/s1.html"' in (run / "logs/timeline.html").read_text()


def test_release_off_pushes_nothing(run: Path) -> None:
    (run / "policy/limits.yaml").write_text(yaml.safe_dump({**LIMITS, "release": "none"}))
    la = L.Launcher(run)
    la.github = lambda *a, **k: pytest.fail("GitHub called with release: none")  # type: ignore[method-assign]
    (run / "artifacts/release").mkdir(parents=True)
    (run / "artifacts/release/release.yaml").write_text("repos: [{repo: app, name: x, commit: y}]\n")
    assert "off in policy" in la.release()


def test_release_setting_required(run: Path) -> None:
    (run / "policy/limits.yaml").write_text(yaml.safe_dump({k: v for k, v in LIMITS.items() if k != "release"}))
    with pytest.raises(SystemExit, match="release"):
        L.load_limits(run)


# ---- handoff ----------------------------------------------------------------------------------
def test_handoff_keeps_depth_once(run: Path) -> None:
    r = role(run, "l", tools=["start a session"])
    ask(run, "lead1", r)
    st = run / "status/lead1.json"
    st.write_text(json.dumps({**json.loads(st.read_text()), "state": "running"}))
    d = run / "requests/lead1"; d.mkdir(parents=True, exist_ok=True)
    (d / "lead2.yaml").write_text(yaml.safe_dump({"role": r, "model": "m", "budget_usd": 0.1, "prompt": "p", "reason": "r", "handoff": True}))
    class Alive(Recorder):
        def alive(self, sid: str) -> bool:
            return True
    la = Alive(run)
    la.take("lead1", d / "lead2.yaml")
    assert la.started["lead2"] and la.depth["lead2"] == la.depth["lead1"] == 1
    (d / "lead3.yaml").write_text(yaml.safe_dump({"role": r, "model": "m", "budget_usd": 0.1, "prompt": "p", "reason": "r", "handoff": True}))
    la.take("lead1", d / "lead3.yaml")
    assert "already handed off" in json.loads((run / "status/lead3.json").read_text())["reason"]


def test_handoff_queued_until_parent_ended_still_starts(run: Path) -> None:
    # sensor-1: lead-2 queued its successor and ended before a slot freed; the successor must still start.
    r = role(run, "l", tools=["start a session"])
    ask(run, "lead1", r)                                   # Recorder marks it finished at once
    out = ask(run, "lead2", r, parent="lead1", handoff=True)
    assert out["state"] == "finished" and "flags" in out


def test_handoff_from_user_refused(run: Path) -> None:
    assert "only a session" in ask(run, "x", role(run, "l"), handoff=True)["reason"]


# ---- waiting for the user -----------------------------------------------------------------------
def test_request_waits_for_user_answer(run: Path) -> None:
    r = role(run, "w")
    d = run / "requests/user"
    (d / "next.yaml").write_text(yaml.safe_dump({"role": r, "model": "m", "budget_usd": 0.1, "prompt": "p",
                                                "reason": "r", "after": "policy/approvals/criteria-ledger.yaml"}))
    la = Recorder(run)
    assert la.awaits(d / "next.yaml") == "policy/approvals/criteria-ledger.yaml"
    (run / "policy/approvals/criteria-ledger.yaml").write_text("approved: true\n")
    assert la.awaits(d / "next.yaml") is None
    la.take("user", d / "next.yaml")
    assert la.started["next"]


def test_after_outside_approvals_refused(run: Path) -> None:
    assert "policy/approvals" in ask(run, "a", role(run, "w"), after="artifacts/x.md")["reason"]


# ---- commit identity --------------------------------------------------------------------------
def test_commits_carry_the_users_name(run: Path) -> None:
    la = L.Launcher(run)
    la.new_repo("app")
    who = L.git("-C", "/r", "log", "-1", "--format=%an <%ae>", mounts=["-v", f"{run / 'repos/app.git'}:/r:ro"]).stdout.decode().strip()
    assert who == "Pat Example <pat@example.com>"
    settings = json.loads((la.prepare_home("s1") / ".claude/settings.json").read_text())
    assert settings["includeCoAuthoredBy"] is False and settings["attribution"]["commit"] == ""


def test_commit_author_required(run: Path) -> None:
    (run / "policy/limits.yaml").write_text(yaml.safe_dump({**LIMITS, "commit_author": "no email"}))
    with pytest.raises(SystemExit, match="commit_author"):
        L.load_limits(run)


def test_seed_roles_parse() -> None:
    for f in (L.REPO / "roles").glob("*.yaml"):
        assert isinstance(yaml.safe_load(f.read_text()), dict), f.name


def test_table_shows_prompt_writers(run: Path) -> None:
    home = run.parent
    (home / "records/sessions.jsonl").write_text("\n".join(json.dumps(f) for f in [
        {"run": "t", "session": "lead", "model": "opus", "task_type": "lead-orchestrate", "cost_usd": 1},
        {"run": "t", "session": "e1", "parent": "lead", "model": "sonnet", "task_type": "evaluate", "cost_usd": 0.2},
        {"run": "t", "session": "e2", "parent": "lead", "model": "sonnet", "task_type": "evaluate", "cost_usd": 0.2},
    ]) + "\n")
    (home / "records/notes/t.outcomes.jsonl").write_text(
        json.dumps({"run": "t", "session": "e1", "outcome": "held"}) + "\n" +
        json.dumps({"run": "t", "session": "e2", "outcome": "failed", "cause": "prompt"}) + "\n")
    L.build_table(home)
    assert "| lead-orchestrate | opus | 2 | 1 | 1 | 1 | 0 |" in (home / "records/table.md").read_text()


# ---- the plan's own usage report ----------------------------------------------------------------
def _rl(status: str, five: str, resets: int) -> str:
    return json.dumps({"type": "rate_limit_event", "rate_limit_info": {"status": status, "resetsAt": resets,
                       "unifiedWindows": {"five_hour": {"status": five, "resetsAt": resets, "utilization": 1.0},
                                          "seven_day": {"status": "allowed", "resetsAt": resets + 9999, "utilization": 0.3}}}})


def test_limit_uses_plan_reset_time() -> None:
    lines = [_rl("allowed", "allowed", 1900000000), _rl("rejected", "rejected", 1900000500), "Claude AI usage limit reached"]
    assert L.Launcher.hit_limit(lines, {"is_error": True}) == 1900000560
    assert L.Launcher.blocked_until(L.Launcher.plan_usage([_rl("allowed", "allowed", 1)])) is None


def test_watch_plan_pauses_and_reports(run: Path) -> None:
    la = L.Launcher(run)
    (run / "logs/s1.jsonl").write_text(_rl("rejected", "rejected", int(time.time()) + 600) + "\n")
    la.running["s1"] = L.Session("s1", 1, 0.1, time.time(), None, {}, "x", None, False, [], "u")
    la.watch_plan()
    assert la.paused_until > time.time() + 600
    plan = json.loads((run / "status/plan.json").read_text())
    assert plan["windows"]["five_hour"]["used"] == 1.0 and plan["paused_until"]


def test_reserved_session_ids(run: Path) -> None:
    for sid in ("plan", "release", "teams"):
        d = run / "requests/user"
        (d / f"{sid}.yaml").write_text(yaml.safe_dump({"role": role(run, "w"), "model": "m", "budget_usd": 0.1, "prompt": "p", "reason": "r"}))
        Recorder(run).take("user", d / f"{sid}.yaml")
    log = (run / "status/refused.jsonl").read_text()
    assert log.count("already used") == 3 and not (run / "status/plan.json").exists()


def test_duplicate_id_leaves_existing_status_alone(run: Path) -> None:
    # sensor-1: a second request for a running session's id overwrote its status with "refused".
    ask(run, "s1", role(run, "w"))
    before = (run / "status/s1.json").read_text()
    d = run / "requests/user"
    (d / "s1.yaml").write_text(yaml.safe_dump({"role": role(run, "w"), "model": "m", "budget_usd": 0.1, "prompt": "p", "reason": "r"}))
    Recorder(run).take("user", d / "s1.yaml")
    assert (run / "status/s1.json").read_text() == before
    assert "already used" in (run / "status/refused.jsonl").read_text()
    assert len(list((run / "logs/requests").glob("user--s1*"))) == 2          # the original request log is kept


def test_request_waits_for_sessions_to_end(run: Path) -> None:
    r = role(run, "l", tools=["start a session"])
    ask(run, "lead1", r)
    la = Recorder(run)
    la.running["w1"] = L.Session("w1", 2, 0.1, time.time(), None, {}, "x", None, False, [], "u")
    (run / "status/w1.json").write_text(json.dumps({"state": "running", "team": "run", "parent": "lead1"}))
    d = run / "requests/lead1"; d.mkdir(parents=True, exist_ok=True)
    (d / "lead2.yaml").write_text(yaml.safe_dump({"role": r, "model": "m", "budget_usd": 0.1, "prompt": "p", "reason": "r",
                                                 "handoff": True, "after_sessions": ["w1"]}))
    assert la.awaits(d / "lead2.yaml") == "session w1"
    del la.running["w1"]
    (run / "status/w1.json").write_text(json.dumps({"state": "finished", "team": "run", "parent": "lead1"}))
    assert la.awaits(d / "lead2.yaml") is None
    la.take("lead1", d / "lead2.yaml")
    assert la.started["lead2"] and la.depth["lead2"] == la.depth["lead1"]


def test_after_sessions_unknown_refused(run: Path) -> None:
    assert "never started" in ask(run, "a", role(run, "w"), after_sessions=["ghost"])["reason"]


# ---- the steward --------------------------------------------------------------------------------
def _session(run: Path, sid: str, state: str, cost: float, started: float, mode: str | None = "write",
             model: str = "claude-sonnet-5-5", budget: float = 0.5) -> None:
    (run / f"status/{sid}.json").write_text(json.dumps({"state": state, "team": "run", "role": "artifacts/roles/b.yaml",
                                                       "started_at": started, "repo_mode": mode, "cost_usd": cost,
                                                       "model": model, "budget_usd": budget}))


def test_steward_after_first_build_on_the_runs_top_model(run: Path) -> None:
    (run.parent / "library/seed/facts.md").write_text(
        "| Model | id | in | out |\n|---|---|---|---|\n| Opus | `claude-opus-5-5` | 4.00 | 20.00 |\n| Sonnet | `claude-sonnet-5-5` | 2.00 | 10.00 |\n")
    la = L.Launcher(run)
    t = time.time() - 600
    _session(run, "lead", "running", 0, t, mode=None, model="claude-opus-5-5", budget=0.9)
    la.watch_stall()
    assert not (run / "requests/launcher/steward-1.yaml").exists()                # no build has finished yet
    _session(run, "b1", "finished", 0.3, t + 60)
    la.watch_stall()
    req = yaml.safe_load((run / "requests/launcher/steward-1.yaml").read_text())
    assert req["role"] == L.STEWARD and req["model"] == "claude-opus-5-5" and req["budget_usd"] == 0.9
    la.watch_stall()
    assert not (run / "requests/launcher/steward-2.yaml").exists()                # one at a time


def test_steward_sets_its_own_next_check(run: Path) -> None:
    la = L.Launcher(run)
    t = time.time() - 600
    _session(run, "lead", "running", 0, t, mode=None)
    _session(run, "b1", "finished", 0.3, t + 10)
    la.run_facts(steward_last={"at": time.time() - 5, "builds": 1, "spent": 0.3})
    (run / "artifacts/decision").mkdir(parents=True, exist_ok=True)
    (run / "artifacts/decision/steward-next.yaml").write_text("after: {builds: 2}\n")
    _session(run, "b2", "finished", 0.3, t + 20)
    la.watch_stall()
    assert not (run / "requests/launcher/steward-1.yaml").exists()                # asked for 2 more builds, 1 done
    _session(run, "b3", "finished", 0.3, t + 30)
    la.watch_stall()
    assert (run / "requests/launcher/steward-1.yaml").exists()


def test_no_steward_while_nothing_runs(run: Path) -> None:
    la = L.Launcher(run)
    _session(run, "x", "finished", 3.0, time.time() - 3600)
    la.watch_stall()
    assert not (run / "requests/launcher/steward-1.yaml").exists()                # e.g. waiting for the user's answer


def test_timeline_lists_stewards_apart(run: Path) -> None:
    (run / "status/steward-1.json").write_text(json.dumps({"state": "finished", "role": L.STEWARD, "parent": "launcher",
                                                          "started_at": time.time(), "model": "claude-opus-5-5"}))
    (run / "artifacts/decision").mkdir(parents=True, exist_ok=True)
    (run / "artifacts/decision/steward-1.md").write_text("# Merge and ticket the rest\n")
    L.build_timeline(run)
    page = (run / "logs/timeline.html").read_text()
    assert page.index("Steward checks") < page.index("<h2>Sessions</h2>") and "Merge and ticket the rest" in page


def test_timeline_shows_plan_pause_and_resume(run: Path) -> None:
    resume = time.time() + 1800
    (run / "status/b1.json").write_text(json.dumps({"state": "waiting-limit", "team": "run", "role": "artifacts/roles/b.yaml",
                                                   "started_at": time.time() - 600, "resumes_epoch": resume}))
    L.build_timeline(run)
    page = (run / "logs/timeline.html").read_text()
    clock = time.strftime("%H:%M", time.localtime(resume))
    assert "⏸ Paused" in page and f"resumes {clock}" in page and f"at {clock}" in page


# ---- one builder across rounds -------------------------------------------------------------------
def test_continue_from_resumes_the_same_conversation(run: Path) -> None:
    r = role(run, "mb", writes=["repo"])
    ask(run, "b1", r, repo="app")
    st = run / "status/b1.json"
    st.write_text(json.dumps({**json.loads(st.read_text()), "claude_session": "conv-1", "role": r}))
    (run / "homes/b1/.claude").mkdir(parents=True, exist_ok=True)
    (run / "homes/b1/.claude/convo.jsonl").write_text("{}\n")
    out = ask(run, "b2", r, repo="app", ref="main", continue_from="b1")
    assert out["state"] == "finished"
    la = L.Launcher(run)
    assert la.continue_home("b1", "b3") == "conv-1" and (run / "homes/b3/.claude/convo.jsonl").is_file()


def test_continue_from_other_role_or_unfinished_refused(run: Path) -> None:
    r = role(run, "mb", writes=["repo"])
    ask(run, "b1", r, repo="app")
    assert "not a finished session" in ask(run, "b2", r, repo="app", continue_from="b1")["reason"]   # no conversation id
    st = run / "status/b1.json"
    st.write_text(json.dumps({**json.loads(st.read_text()), "claude_session": "conv-1", "role": r}))
    assert "ran role" in ask(run, "b3", role(run, "other", writes=["repo"]), repo="app", continue_from="b1")["reason"]


# ---- consulting an earlier session -------------------------------------------------------------
def test_consult_forks_a_finished_conversation_read_only(run: Path) -> None:
    r = role(run, "mb", writes=["repo"])
    ask(run, "b1", r, repo="app")
    st = run / "status/b1.json"
    st.write_text(json.dumps({**json.loads(st.read_text()), "claude_session": "conv-1", "role": r}))
    out = ask(run, "adv1", L.ADVISOR, consult="b1", repo="app")
    assert out["state"] == "finished" and out["mode"] == "read"                # advisor sees the code, can't change it
    la = L.Launcher(run)
    s = L.Session("adv1", 2, 0.1, time.time(), None, {"consult": "b1", "prompt": "why?"}, "advisor", "read", False, [], "conv-1")
    args = la.args_for(s, resume=False)
    assert args[:3] == ["--resume", "conv-1", "--fork-session"]


def test_consult_needs_the_advisor_role_and_a_finished_session(run: Path) -> None:
    r = role(run, "mb", writes=["repo"])
    ask(run, "b1", r, repo="app")
    assert "only the advisor role" in ask(run, "x", role(run, "w", reads=["repo"]), consult="b1")["reason"]
    assert "not a finished session" in ask(run, "y", L.ADVISOR, consult="b1")["reason"]   # no conversation id


def test_continued_call_costs_only_its_own_turns() -> None:
    # arena-3 build-2 continued build-1 ($6.52): total_cost_usd is the conversation's, $8.92.
    r = {"total_cost_usd": 8.92, "model_usage_since_last_result": {"claude-opus-5-5": {"costUSD": 2.40}}}
    assert abs(L.call_cost(r) - 2.40) < 1e-9
    assert L.call_cost({"total_cost_usd": 0.5}) == 0.5


def test_every_turn_in_a_call_is_charged_once(run: Path) -> None:
    # arena-9 build-2: a background task's notice added a second turn ($0.06) after the work ($1.48);
    # only the last result was counted. A resumed call must not recount turns already charged.
    la = Recorder(run)
    log = run / "logs/s.jsonl"
    log.parent.mkdir(parents=True, exist_ok=True)
    res = lambda c: json.dumps({"type": "result", "total_cost_usd": 9.0,
                                "model_usage_since_last_result": {"m": {"costUSD": c}}})
    log.write_text(res(5.0) + "\n")                       # an earlier call, already charged
    class Done:
        returncode = 0
        def poll(self) -> int: return 0
    s = L.Session(sid="s", depth=1, budget=10.0, started=time.time(), proc=Done(), req={"role": "r", "model": "m", "reason": "x"}, role_name="r",  # type: ignore[arg-type]
                  git=None, push=False, cmd=[], uuid="u", cost=5.0, log_from=1)
    with open(log, "a") as f:
        f.write(res(1.48) + "\n" + res(0.06) + "\n")
    la.running["s"] = s
    la.hit_limit = lambda lines, result: None  # type: ignore[method-assign]
    la.reap()
    assert abs(s.cost - 6.54) < 1e-9


def test_job_only_role_runs_jobs_not_sessions(run: Path) -> None:
    ask(run, "a", role(run, "b", writes=["repo"]), repo="app")
    flags = ask(run, "q", role(run, "qa", reads=["artifacts/tests"], writes=["artifacts/tests"], tools=["run a job"]))["flags"]
    assert mounted(flags)["/ceres/requests"] == "rw"
    d = run / "requests/q"
    (d / "j.yaml").write_text(yaml.safe_dump({"job": {"repo": "app", "command": "true"}, "reason": "run my tests"}))
    (d / "s.yaml").write_text(yaml.safe_dump({"role": role(run, "x", reads=["artifacts/x"]), "model": "m",
                                              "budget_usd": 0.1, "prompt": "p", "reason": "r"}))
    la = Recorder(run)
    la.depth["q"] = 1
    la.run_job = lambda sid, cmd: None  # type: ignore[method-assign]
    la.take("q", d / "j.yaml")
    la.take("q", d / "s.yaml")
    j = json.loads((run / "status/j.json").read_text())
    assert j["kind"] == "job" and len(j["commit"]) == 40                     # the exact commit it ran on
    assert "jobs only" in json.loads((run / "status/s.json").read_text())["reason"]


def test_read_mode_clone_is_writable_and_never_collected(run: Path) -> None:
    ask(run, "a", role(run, "b", writes=["repo"]), repo="app")
    r = ask(run, "e", role(run, "ev", reads=["repo"], writes=["artifacts/verdict"]), repo="app")
    assert r["mode"] == "read" and mounted(r["flags"])["/ceres/repo"] == "rw"


def test_commands_record_how_long_each_took() -> None:
    lines = [json.dumps({"type": "assistant", "timestamp": "2026-11-18T02:00:00.000Z", "message": {"content": [
                 {"type": "tool_use", "id": "a", "name": "Bash", "input": {"command": "npm test"}}]}}),
             json.dumps({"type": "user", "timestamp": "2026-11-18T02:04:30.000Z", "message": {"content": [
                 {"type": "tool_result", "tool_use_id": "a", "content": "ok"}]}})]
    c = L.Launcher.commands(lines)[0]
    assert c["command"] == "npm test" and c["seconds"] == 270.0


def test_home_setup_creates_library_and_records_and_never_overwrites(tmp_path: Path) -> None:
    """setup.sh runs `launcher.py home`: a fresh home gets the seed roles, the starting practice and empty
    records; run again on a home with learned practice, adopted roles and records, it leaves them as they are."""
    home = tmp_path / "runs"
    home.mkdir()
    L.init_home(home)
    start = L.REPO / "learned/practice.md"
    start = start if start.is_file() else L.REPO / "runtime/bootstrap/practice.md"
    assert (home / "library/process/practice.md").read_text() == start.read_text()
    assert {f.name for f in (home / "library/seed").iterdir()} == {f.name for f in (L.REPO / "roles").iterdir()}
    assert (home / "records/sessions.jsonl").exists() and (home / "records/notes").is_dir() and (home / "library/roles").is_dir()
    (home / "library/process/practice.md").write_text("learned v9")
    (home / "library/roles/builder.yaml").write_text("adopted")
    (home / "records/sessions.jsonl").write_text('{"sid": "x"}\n')
    L.init_home(home)
    assert (home / "library/process/practice.md").read_text() == "learned v9"
    assert (home / "library/roles/builder.yaml").read_text() == "adopted"
    assert (home / "records/sessions.jsonl").read_text() == '{"sid": "x"}\n'



def test_learned_snapshot_keeps_rules_and_roles_only_and_seeds_a_fresh_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """`launcher.py learned HOME` copies the practice rules (not the librarians' log or history), the adopted roles
    and the table; a fresh home then starts from that snapshot, and a home with practice keeps its own."""
    a = tmp_path / "a"
    a.mkdir()
    monkeypatch.setattr(L, "REPO", tmp_path / "repo")
    shutil.copytree(Path(L.__file__).resolve().parent.parent / "roles", tmp_path / "repo/roles")
    (tmp_path / "repo/runtime/bootstrap").mkdir(parents=True)
    (tmp_path / "repo/runtime/bootstrap/practice.md").write_text("starting practice")
    L.init_home(a)
    (a / "library/process/practice.md").write_text("# Current practice\n\nLibrarian lib-1 (secret-run): v12 adopted.\n\n## The shape\n\nrule one\n")
    (a / "library/process/history/practice-v11.md").write_text("old")
    (a / "library/roles/lead.yaml").write_text("role: lead")
    (a / "library/roles/history").mkdir()
    (a / "records/notes/secret-run.md").write_text("private notes")
    out = tmp_path / "repo/learned"
    assert "v12, 1 roles, table" in L.snapshot_learned(a, out)
    p = (out / "practice.md").read_text()
    assert "## The shape\n\nrule one" in p and "secret-run" not in p and "v12" in p
    assert sorted(x.name for x in out.rglob("*")) == ["README.md", "lead.yaml", "practice.md", "roles", "table.md"]
    b = tmp_path / "b"
    b.mkdir()
    L.init_home(b)
    assert (b / "library/process/practice.md").read_text() == p
    assert (b / "library/roles/lead.yaml").read_text() == "role: lead"
    assert (b / "records/notes/learned-table.md").is_file()
    assert "practice v12" in (b / "records/notes/learned-start.md").read_text()
    (b / "library/process/practice.md").write_text("own v13")
    L.init_home(b)
    assert (b / "library/process/practice.md").read_text() == "own v13"


def test_learned_snapshot_is_mounted_read_only_only_for_roles_that_read_it(run: Path) -> None:
    la = L.Launcher(run)
    path = la.home / "library/seed/librarian.yaml"
    flags, _ = la.mounts({"reads": ["artifacts", "learned"], "writes": []}, path, "lib-1", ["artifacts"])
    if (L.REPO / "learned").is_dir():
        assert f"{L.REPO / 'learned'}:/ceres/learned:ro" in flags
    other, _ = la.mounts({"reads": ["artifacts"], "writes": []}, path, "x-1", ["artifacts"])
    assert not any("/ceres/learned" in f for f in other)
    with pytest.raises(L.Refused):   # never writable
        la.mounts({"reads": [], "writes": ["learned"]}, path, "x-2", ["artifacts"])


def test_learning_is_saved_and_restored_on_a_fresh_machine(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """After a run the launcher commits library/ and records/ to HOME/learning.git; a fresh home given that repo
    (what setup.sh --learning clones) gets the learned practice back instead of the starting one."""
    monkeypatch.setattr(L, "GITHUB_TOKEN_FILE", tmp_path / "no-token")
    a = tmp_path / "a"
    a.mkdir()
    assert L.init_learning(a) == "learning: ready"
    L.init_home(a)
    (a / "library/process/practice.md").write_text("learned v16")
    (a / "records/notes/r1.md").write_text("what r1 taught")
    assert "saved locally" in L.save_learning(a, "after r1")
    assert "saved locally" in L.save_learning(a, "nothing new")   # an empty save is fine
    b = tmp_path / "b"
    b.mkdir()
    shutil.copytree(a / "learning.git", b / "learning.git")
    assert "restored" in L.init_learning(b)
    L.init_home(b)
    assert (b / "library/process/practice.md").read_text() == "learned v16"
    assert (b / "records/notes/r1.md").read_text() == "what r1 taught"
    # a home that has a library already is never overwritten by the repo
    (b / "library/process/practice.md").write_text("local v17")
    assert "restored" not in L.init_learning(b)
    assert (b / "library/process/practice.md").read_text() == "local v17"


def test_learning_pushes_only_to_a_github_repo_name(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    token = tmp_path / "token"
    token.write_text("ghp_" + "x" * 36)
    monkeypatch.setattr(L, "GITHUB_TOKEN_FILE", token)
    home = tmp_path / "h"
    home.mkdir()
    assert "bad GitHub repo" in L.init_learning(home, "https://evil.example/x")
    L.init_learning(home)
    L.init_home(home)
    L.git("--git-dir=/h", "config", "remote.origin.url", "https://evil.example/owner/x.git",
          mounts=["-v", f"{(home / 'learning.git').resolve()}:/h"])
    assert L.learning_remote(home) is None
    assert "no GitHub repo set" in L.save_learning(home, "x")


# ---- starting from existing code (M7) -----------------------------------------------------------
def _sha(bare: Path, ref: str = "main") -> str:
    return L.git("-C", "/r", "rev-parse", ref, mounts=["-v", f"{bare}:/r:ro"]).stdout.decode().strip()


def _branch(bare: Path, name: str, parent: str = "main") -> str:
    """Add a commit on a new branch of a bare repo."""
    m = ["-v", f"{bare}:/r"]
    tree = L.git("-C", "/r", "mktree", mounts=m).stdout.decode().strip()
    sha = L.git("-C", "/r", "-c", "user.name=t", "-c", "user.email=t@t", "commit-tree", "-p", parent, "-m", name, tree,
                mounts=m).stdout.decode().strip()
    L.git("-C", "/r", "update-ref", f"refs/heads/{name}", sha, mounts=m)
    return sha


@pytest.fixture
def prev(run: Path) -> Path:
    """An earlier, finished run next to `run`, with a repo and its approved ledger, decisions and acceptance."""
    p = run.parent / "prev"
    (p / "policy").mkdir(parents=True)
    (p / "policy/limits.yaml").write_text(yaml.safe_dump(LIMITS))
    L.init(p)
    L.Launcher(p).new_repo("app")
    for kind, name in (("criteria-ledger-final", "ledger.md"), ("decision", "d1.md"), ("acceptance", "accept-1.md"),
                       ("tests", "t.js"), ("verdict", "v.md")):
        (p / "artifacts" / kind).mkdir(parents=True, exist_ok=True)
        (p / "artifacts" / kind / name).write_text(kind)
    return p


def test_start_from_an_earlier_run_copies_its_code_and_promises(run: Path, prev: Path) -> None:
    got = L.import_sources(run, ["run:prev"])
    assert _sha(run / "repos/app.git") == _sha(prev / "repos/app.git") == got["app"]["commit"]
    assert got["app"]["source"] == "run:prev/app" and got["app"]["earlier_run"] == "prev"
    e = run / "artifacts/earlier/prev"
    assert {p.name for p in e.iterdir()} == {"criteria-ledger-final", "decision", "acceptance"}   # not tests, not verdicts
    assert json.loads((run / "status/sources.json").read_text())["repos"]["app"]["commit"] == got["app"]["commit"]


def test_earlier_artifacts_are_read_only_to_every_role(run: Path, prev: Path) -> None:
    L.import_sources(run, ["run:prev"])
    m = mounted(ask(run, "a", role(run, "w", writes=["artifacts/earlier", "artifacts/earlier/prev/decision"]))["flags"])
    assert m["/ceres/artifacts/earlier"] == "ro" and m["/ceres/artifacts/earlier/prev/decision"] == "ro"


def test_start_from_a_folder_with_a_name_and_a_branch(run: Path, prev: Path) -> None:
    feature = _branch(prev / "repos/app.git", "feature")
    got = L.import_sources(run, [f"lib=path:{prev / 'repos/app.git'}@feature"])
    assert _sha(run / "repos/lib.git") == feature and got["lib"]["ref"] == "feature" and got["lib"]["kind"] == "path"
    assert not (run / "artifacts/earlier").exists()


@pytest.mark.parametrize("srcs, why", [
    (["ftp:x"], "bad source"), (["run:nope"], "no earlier run"), (["run:prev/zzz"], "no repo"),
    (["run:prev", "run:prev"], "both be repo"), (["path:relative/dir"], "no folder"), (["github:not a repo"], "bad source"),
    (["run:prev@nope"], "could not read"),
])
def test_bad_sources_are_refused_and_leave_nothing(run: Path, prev: Path, srcs: list[str], why: str) -> None:
    with pytest.raises(L.Refused, match=why):
        L.import_sources(run, srcs)
    assert not list((run / "repos").glob("*.git")) and not (run / "status/sources.json").exists()


def test_start_from_only_once(run: Path, prev: Path) -> None:
    L.import_sources(run, ["run:prev"])
    with pytest.raises(L.Refused, match="already exists"):
        L.import_sources(run, ["run:prev"])


def test_github_source_needs_the_token(run: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(L, "GITHUB_TOKEN_FILE", run / "no-token")
    with pytest.raises(L.Refused, match="GitHub token"):
        L.import_sources(run, ["github:someone/thing"])
    assert not (run / "repos/thing.git").exists()


def test_intake_reads_the_current_product(run: Path, prev: Path) -> None:
    L.import_sources(run, ["run:prev"])
    got = ask(run, "intake-1", "library/seed/intake.yaml", read_repos=["app"])
    assert got["state"] != "refused", got["reason"]
    m = mounted(got["flags"])
    assert m["/ceres/repos/app"] == "ro" and m["/ceres/artifacts/earlier"] == "ro"


def test_release_update_needs_a_github_source(run: Path, prev: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (run / "policy/limits.yaml").write_text(yaml.safe_dump({**LIMITS, "release": "update"}))
    monkeypatch.setattr(sys, "argv", ["launcher.py", "start", str(run), "--idea", str(run / "policy/limits.yaml"),
                                      "--model", "m", "--budget", "1", "--from", "run:prev"])
    with pytest.raises(SystemExit, match="none"):
        L.main()
    assert not (run / "repos/app.git").exists()


def test_release_update_pushes_only_back_and_only_forward(run: Path, prev: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(L, "GITHUB_TOKEN_FILE", run / "no-token")   # reading it would fail: nothing below may push
    (run / "policy/limits.yaml").write_text(yaml.safe_dump({**LIMITS, "release": "update"}))
    L.import_sources(run, ["run:prev"])
    bare = run / "repos/app.git"
    start = _sha(bare)
    rel = run / "artifacts/release"
    rel.mkdir(parents=True)
    (rel / "release.yaml").write_text(yaml.safe_dump({"repos": [{"repo": "app", "name": "x", "commit": start}]}))
    la = L.Launcher(run)
    assert "not from GitHub" in la.release()
    # a GitHub source whose main was rewritten (not a descendant of where the run started) is refused
    other = _branch(bare, "other")
    src = json.loads((run / "status/sources.json").read_text())
    src["repos"]["app"].update(github="me/app", ref="main", commit=other)
    (run / "status/sources.json").write_text(json.dumps(src))
    assert "doesn't descend" in la.release()
    (rel / "release.yaml").write_text(yaml.safe_dump({"repos": [{"repo": "app", "name": "x", "commit": other}]}))
    assert "is not its main" in la.release()


@pytest.mark.parametrize("base", ["aule-session", "ubuntu:24.04"])
def test_toolchain_must_build_on_the_session_image(run: Path, base: str) -> None:
    ctx = run / "artifacts/toolchain/tc"
    ctx.mkdir(parents=True)
    (ctx / "Dockerfile").write_text(f"# comment\nFROM {base}\nRUN true\n")
    with pytest.raises(L.Refused, match="must start with FROM"):
        L.Launcher(run).toolchain("tc")


# ---- fixes after M10: steward holds, limits reread, seed sync, live log -------------------------
def _fake_steward(la: L.Launcher, budget: float) -> None:
    import types
    la.running["steward-1"] = types.SimpleNamespace(sid="steward-1", budget=budget, req={"role": L.STEWARD}, cost=0.0)
    la.team_of["steward-1"] = "run"


def test_request_blocked_only_by_a_running_steward_waits_instead_of_refused(run: Path) -> None:
    r = role(run, "w")
    for i in range(4):
        (run / f"status/s{i}.json").write_text(json.dumps({"state": "finished", "cost_usd": 1, "team": "run"}))
    la = Recorder(run)
    _fake_steward(la, 0.9)
    d = run / "requests/user"
    d.mkdir(parents=True, exist_ok=True)
    (d / "lead.yaml").write_text(yaml.safe_dump({"role": r, "model": "m", "budget_usd": 0.5, "prompt": "p", "reason": "r"}))
    la.take("user", d / "lead.yaml")
    assert (d / "lead.yaml").exists() and not (run / "status/lead.json").exists()   # held, not refused
    del la.running["steward-1"]
    la.take("user", d / "lead.yaml")
    assert la.started["lead"] and not (d / "lead.yaml").exists()                     # starts once the steward ends
    # A request that wouldn't fit even without the steward is still refused.
    (run / "status/s4.json").write_text(json.dumps({"state": "finished", "cost_usd": 0.5, "team": "run"}))
    _fake_steward(la, 0.4)
    (d / "big.yaml").write_text(yaml.safe_dump({"role": r, "model": "m", "budget_usd": 1, "prompt": "p", "reason": "r"}))
    la.take("user", d / "big.yaml")
    assert "run_usd_max" in json.loads((run / "status/big.json").read_text())["reason"]


def test_limits_change_applies_to_a_running_launcher(run: Path) -> None:
    import os
    la = Recorder(run)
    lim = run / "policy/limits.yaml"
    lim.write_text(yaml.safe_dump({**LIMITS, "run_usd_max": 9}))
    os.utime(lim, (time.time() + 5, time.time() + 5))
    la.refresh_limits()
    assert la.limits["run_usd_max"] == 9 and la.teams["run"]["budget_usd"] == 9
    assert json.loads((run / "status/teams.json").read_text())["run"]["budget_usd"] == 9
    lim.write_text("run_usd_max: [broken\n")                                           # a bad edit keeps the old limits
    os.utime(lim, (time.time() + 10, time.time() + 10))
    la.refresh_limits()
    assert la.limits["run_usd_max"] == 9


def test_two_homes_setups_at_once_never_lose_a_seed(tmp_path: Path) -> None:
    import threading
    home = tmp_path / "home"
    L.init_home(home)
    errors: list[BaseException] = []

    def go() -> None:
        try:
            for _ in range(5):
                L.init_home(home)
                for f in (L.REPO / "roles").iterdir():
                    (home / "library/seed" / f.name).read_bytes()               # a reader never finds one missing
        except BaseException as e:   # noqa: BLE001
            errors.append(e)
    ts = [threading.Thread(target=go) for _ in range(6)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    assert not errors
    assert sorted(f.name for f in (home / "library/seed").iterdir()) == sorted(f.name for f in (L.REPO / "roles").iterdir())


def test_launcher_output_reaches_a_log_file_as_it_is_printed(tmp_path: Path) -> None:
    import subprocess
    log = tmp_path / "out.log"
    code = (f"import importlib.util,sys,time; s=importlib.util.spec_from_file_location('l', {str(L.__file__)!r}); "
            "m=importlib.util.module_from_spec(s); sys.modules['l']=m; s.loader.exec_module(m); m.line_buffered(); print('started'); time.sleep(20)")
    with open(log, "w") as out:
        p = subprocess.Popen([sys.executable, "-c", code], stdout=out)
    try:
        deadline = time.time() + 15
        while time.time() < deadline and "started" not in log.read_text():
            time.sleep(0.2)
        assert "started" in log.read_text()
    finally:
        p.kill()


def test_data_folder_is_beside_the_repo_unless_ceres_data_says(tmp_path: Path) -> None:
    import os
    import subprocess
    code = (f"import importlib.util,sys; s=importlib.util.spec_from_file_location('l', {str(L.__file__)!r}); "
            "m=importlib.util.module_from_spec(s); sys.modules['l']=m; s.loader.exec_module(m); print(m.DATA, m.TOKEN_FILE)")
    env = {k: v for k, v in os.environ.items() if k != "CERES_DATA"}
    out = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True, check=True).stdout.split()
    assert out == [str(L.REPO.parent / "data"), str(L.REPO.parent / "data/config/claude-token")]
    out = subprocess.run([sys.executable, "-c", code], env={**env, "CERES_DATA": str(tmp_path)}, capture_output=True,
                         text=True, check=True).stdout.split()
    assert out == [str(tmp_path), str(tmp_path / "config/claude-token")]
