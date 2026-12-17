# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml>=6"]
# ///
"""Ceres launcher: starts one fresh container per session request.

It makes no choices. Agents choose roles, models, budgets, prompts and
toolchains; the user sets the limits. The launcher applies only fixed rules no
request can change:
- policy/, status/ and records/ are read-only in every container; logs/,
  repos/ and workspaces/ are never mounted;
- the draft criteria ledger is writable only by seed roles (intake), and by
  nobody once the user has approved it; then a seed writes the final ledger
  (picks applied) once, and it too is read-only after that;
- library/seed/ (the user's roles and process floor) is read-only to everyone;
  library/roles/ and library/process/ (current practice) are writable only by a
  seed role that declares them;
- a request over the user's limits is refused;
- a run has any number of product repos (repos/<name>.git), created when a
  team that owns one first writes to it; each is reached only through a fresh
  clone per session; only a library role declaring `repo-main` can move a
  repo's main, and only by fast-forward;
- a session may hand off once to a successor (`handoff: true`), which takes its
  depth and team;
- a request with `after: policy/approvals/<file>` waits in the queue until the
  user writes that file (the launcher keeps running while one waits); one with
  `after_sessions: [ids]` waits until each of those sessions has ended;
- a job (a command, no model) runs in a container with no network, on a clone,
  so agents can check what works offline; it costs no budget;
- a sub-team's whole budget is reserved in its parent until the team is done
  (lead finished, nothing running or queued); then only what it spent counts;
- only the Claude token is passed to sessions. The GitHub token never leaves the
  host: after a seed role declaring `repo-push` ends, the launcher pushes each
  repo's main (only main's commit, only to a private repo this run created for
  it) as that role's artifacts/release/release.yaml asks.

Layout. HOME is the folder holding the runs (a run's parent):
  HOME/library/seed/      user-owned roles and process, synced from this repo's roles/
  HOME/library/roles/     roles adopted through a trial
  HOME/records/           sessions.jsonl (launcher facts); notes/ (agents)
  RUN/policy/             limits.yaml, approvals/: the user only
  RUN/artifacts/<kind>/   written by roles that declare them
  RUN/artifacts/toolchain/<name>/Dockerfile   images agents declare
  RUN/repos/<name>.git    the product repositories (bare)
  RUN/history.git         every artifact version: committed after each session
  RUN/workspaces/<sid>/   each session's clones (work/, read/<repo>/)
  RUN/requests/<sid>/     where each session asks for more
  RUN/status/<sid>.json   what the launcher reports back
  RUN/logs/               transcripts and timeline.html (the run, session by session); host only

Usage:
  uv run runtime/launcher.py start RUN --idea FILE --model M --budget USD
  uv run runtime/launcher.py request RUN --id ID --role R --model M --budget USD --prompt TEXT
  uv run runtime/launcher.py watch RUN
  uv run runtime/launcher.py home HOME [--learning OWNER/NAME]   (shared library/ and records/, kept in learning.git; setup.sh runs it)
  uv run runtime/launcher.py learned HOME   (snapshot what HOME's agents learned into learned/, for fresh homes elsewhere)
"""

from __future__ import annotations

import argparse
import fcntl
from datetime import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import sys
import time
import urllib.error
import urllib.request
import uuid
from dataclasses import dataclass
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parent.parent
IMAGE = "ceres-session"
# Runs and tokens live outside the repo: CERES_DATA, else a "data" folder beside it (clone into ceres/code -> ceres/data).
DATA = Path(os.environ.get("CERES_DATA") or REPO.parent / "data").expanduser()
TOKEN_FILE = DATA / "config/claude-token"
GITHUB_TOKEN_FILE = DATA / "config/github-token"   # used by the launcher only, never passed to a session
LIMIT_KEYS = ("concurrency", "session_usd_max", "run_usd_max", "session_minutes", "depth", "team_depth")
STEWARD = "library/seed/steward.yaml"
ADVISOR = "library/seed/advisor.yaml"
NOT_SESSIONS = ("teams.json", "plan.json", "release.json", "run.json", "sources.json")   # status files that are not sessions
ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,62}$")
LEDGER = "artifacts/criteria-ledger"
LEDGER_FINAL = "artifacts/criteria-ledger-final"   # the approved ledger with the user's picks applied, written once
LEDGER_APPROVAL = "policy/approvals/criteria-ledger.yaml"   # written by the user only
EARLIER = "artifacts/earlier"   # an earlier run's ledger, decisions and acceptance, copied in by start --from; read-only to all
EARLIER_KINDS = ("criteria-ledger-final", "decision", "acceptance", "brief", "idea", "contract")
RELEASES = ("github", "update", "none")
RUN_RO = ("policy", "status")
NEVER = ("logs", "requests", "workspaces", "homes", "repos", "repo.git", "history.git")
LIMIT_RE = re.compile(r"(usage|session|weekly|5-hour)\s+limit|hit your limit|limit reached", re.I)
WAIT_UNKNOWN = 600  # seconds between retries when the reset time is not given
AUTHOR_RE = re.compile(r"^([^<>\n]+?)\s*<([^<>\s]+@[^<>\s]+)>$")
NO_ATTRIBUTION = {"includeCoAuthoredBy": False, "attribution": {"commit": "", "pr": ""}}


def load_author(run: Path) -> tuple[str, str]:
    """The user's commit identity from policy/limits.yaml: every commit carries it, not a role's name."""
    m = AUTHOR_RE.match(str((yaml.safe_load((run / "policy/limits.yaml").read_text()) or {}).get("commit_author") or ""))
    if not m:
        sys.exit("policy/limits.yaml commit_author must be \"Name <email>\"")
    return m.group(1).strip(), m.group(2)


def stamp(t: object) -> float | None:
    """Epoch seconds from a transcript timestamp like 2026-11-18T02:00:00.000Z."""
    if not isinstance(t, str):
        return None
    try:
        return datetime.fromisoformat(t.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def call_cost(result: dict[str, object]) -> float:
    """What one `claude -p` call cost. A resumed conversation (continue_from, or a resume after a
    plan limit) reports total_cost_usd for the whole conversation so far; the call's own cost is
    model_usage_since_last_result."""
    since = result.get("model_usage_since_last_result")
    if isinstance(since, dict) and since:
        return float(sum(float((u or {}).get("costUSD") or 0) for u in since.values() if isinstance(u, dict)))
    return float(result.get("total_cost_usd") or 0)


def is_local(model: object) -> bool:
    return str(model).startswith(LOCAL_PREFIX)


def counted_cost(model: object, result: dict[str, object], spent: float, budget: float) -> float:
    """What a finished call counts against the limits. A local model costs nothing: the price Claude
    Code reports for it is its own guess for a model it doesn't know (notes-local-1). Otherwise the
    reported cost, or the whole budget when it is unknown (killed or crashed)."""
    if is_local(model):
        return 0.0
    return spent if "total_cost_usd" in result else budget


def budget_args(model: object, left: float) -> list[str]:
    """Claude Code's own spend cap; not for a local model, whose guessed price would stop free work."""
    return [] if is_local(model) else ["--max-budget-usd", str(left)]


class Refused(Exception):
    pass


class Held(Exception):
    """A request that fits once a launcher-started steward ends: it stays queued instead of being refused."""


@dataclass
class Session:
    sid: str
    depth: int
    budget: float
    started: float
    proc: subprocess.Popen[bytes]
    req: dict[str, object]
    role_name: str
    git: str | None          # None, "read", "write" or "main"
    push: bool               # a seed release role: the launcher may push after it ends
    cmd: list[str]           # docker + claude args, without prompt/resume/budget
    uuid: str                # Claude session id, so the session can be resumed
    cost: float = 0.0        # spent by earlier attempts
    elapsed: float = 0.0     # seconds run by earlier attempts
    killed: bool = False
    repo: str | None = None  # the repo its working clone came from
    log_from: int = 0        # lines the log held before this call: earlier calls are already counted


def load_limits(run: Path) -> dict[str, float]:
    path = run / "policy/limits.yaml"
    if not path.is_file():
        sys.exit(f"missing {path}: the user writes the limits (see runtime/README.md)")
    data = yaml.safe_load(path.read_text()) or {}
    missing = [k for k in LIMIT_KEYS if k not in data]
    if missing:
        sys.exit(f"{path} is missing: {', '.join(missing)}")
    if not isinstance(data.get("network"), list):
        sys.exit(f"{path} is missing network: the list of domains sessions may reach (see runtime/README.md)")
    if not AUTHOR_RE.match(str(data.get("commit_author") or "")):
        sys.exit(f"{path} is missing commit_author: \"Name <email>\", the name every commit in the product carries")
    if data.get("release") not in RELEASES:
        sys.exit(f"{path} is missing release: github (push accepted repos to new private GitHub repos), update (push them "
                 "back to the GitHub repos they came from, fast-forward only) or none (keep them on this machine)")
    return {k: float(data[k]) for k in LIMIT_KEYS}


def load_release(run: Path) -> str:
    return str((yaml.safe_load((run / "policy/limits.yaml").read_text()) or {}).get("release"))


def load_network(run: Path) -> list[str]:
    data = yaml.safe_load((run / "policy/limits.yaml").read_text()) or {}
    doms = [str(d).strip().lower() for d in data["network"]]
    bad = [d for d in doms if not re.match(r"^[a-z0-9.-]+$", d)]
    if bad:
        sys.exit(f"network entries must be plain domains: {bad}")
    return doms


LOCAL_PREFIX = "local:"   # a model id served by the user's local model server, not by Anthropic
LOCAL_PORT = 11434        # where the run's proxy relays it
LOCAL_HOST = "local-models.internal"   # the relay's name on the run's network (local servers such as Ollama accept *.internal hosts)


def load_local(run: Path) -> str | None:
    """The user's local model server (host:port, Anthropic-compatible), if the limits name one."""
    v = (yaml.safe_load((run / "policy/limits.yaml").read_text()) or {}).get("local_models")
    if v is None:
        return None
    if not re.match(r"^[a-z0-9.-]+:\d{1,5}$", str(v)):
        sys.exit(f"local_models must be host:port, e.g. host.docker.internal:11434 (got {v!r})")
    return str(v)


def git(*args: str, mounts: list[str] = (), check: bool = True) -> subprocess.CompletedProcess[bytes]:
    """Run git in a throwaway container, so agent-made repos never touch host git."""
    cmd = ["docker", "run", "--rm", "--user", f"{os.getuid()}:{os.getgid()}",
           "--network", "none", "-e", "HOME=/tmp", "-e", "GIT_CONFIG_NOSYSTEM=1", *mounts,
           "--entrypoint", "git", IMAGE, "-c", "safe.directory=*", *args]
    return subprocess.run(cmd, capture_output=True, check=check)


class Launcher:
    def __init__(self, run: Path) -> None:
        self.run = run.resolve()
        self.home = self.run.parent
        self.limits = load_limits(self.run)
        self.limits_mtime = (self.run / "policy/limits.yaml").stat().st_mtime
        self.net = f"ceres-{self.run.name}-int"
        self.proxy = f"ceres-{self.run.name}-proxy"
        self.running: dict[str, Session] = {}
        self.waiting: list[Session] = []   # interrupted by the plan's usage limit
        self.paused_until = 0.0
        self.held_notes: set[str] = set()
        self.jobs: dict[str, tuple[subprocess.Popen[bytes], float]] = {}
        self.depth: dict[str, int] = {"user": 0}
        self.team_of: dict[str, str] = {"user": "run"}
        for st in (self.run / "status").glob("*.json"):
            if st.name in NOT_SESSIONS:
                continue
            d = json.loads(st.read_text())
            self.depth[st.stem] = d.get("depth", 0)
            self.team_of[st.stem] = d.get("team", "run")
            if d.get("state") == "running" and not self.alive(st.stem):
                # Left over from a launcher that stopped: its container is gone, its cost unknown.
                d.update(state="finished", stop="lost: launcher stopped", cost_usd=d.get("budget_usd", 0))
                st.write_text(json.dumps(d, indent=2))
        tf = self.run / "status/teams.json"
        self.teams: dict[str, dict] = json.loads(tf.read_text()) if tf.is_file() else {}
        for t in self.teams.values():
            t.pop("left_usd", None)
        self.teams["run"] = {"parent": None, "budget_usd": self.limits["run_usd_max"], "writes": ["*"],
                             "depth": int(self.limits["team_depth"]), "lead": "user"}
        self.save_teams()

    def alive(self, sid: str) -> bool:
        r = subprocess.run(["docker", "inspect", "-f", "{{.State.Running}}", f"ceres-{self.run.name}-{sid}"],
                           capture_output=True, text=True)
        return r.returncode == 0 and r.stdout.strip() == "true"

    # ---- teams ------------------------------------------------------------
    # A team is a budget, a set of write paths and a depth, held by the launcher.
    # Agents decide whether to form teams and how to split budgets; the launcher
    # only keeps every session and sub-team inside its team's limits.
    def save_teams(self) -> None:
        out = {name: {**t, "left_usd": round(float(t["budget_usd"]) - self.team_committed(name), 4)}
               for name, t in self.teams.items()}
        (self.run / "status/teams.json").write_text(json.dumps(out, indent=2))

    @staticmethod
    def within(path: str, scope: list[str]) -> bool:
        p = path.strip("/").split("/")
        for entry in scope:
            if entry == "*":
                return True
            e = entry.strip("/").split("/")
            if p[: len(e)] == e:
                return True
        return False

    def team_committed(self, team: str) -> float:
        """Spent and reserved in a team: its own sessions plus its sub-teams' whole budgets."""
        total = 0.0
        for st in (self.run / "status").glob("*.json"):
            if st.name in NOT_SESSIONS:
                continue
            d = json.loads(st.read_text())
            if d.get("team", "run") == team and d.get("state") != "running":
                total += float(d.get("cost_usd") or 0)
        total += sum(s.budget for s in self.running.values() if self.team_of.get(s.sid) == team)
        total += sum(s.budget - s.cost for s in self.waiting if self.team_of.get(s.sid) == team)
        for name, t in self.teams.items():
            if t["parent"] == team:
                total += float(t["budget_usd"]) if self.team_open(name) else self.team_committed(name)
        return total

    def subtree(self, team: str) -> set[str]:
        out = {team}
        for name, t in self.teams.items():
            if t["parent"] == team:
                out |= self.subtree(name)
        return out

    def team_open(self, team: str) -> bool:
        """Done when its lead has finished and no session of it (or its sub-teams) is
        running, paused or queued: then its unspent budget goes back to the parent."""
        lead = self.teams[team].get("lead")
        if lead is None or self.status_state(str(lead)) != "finished":
            return True
        names = self.subtree(team)
        if any(self.team_of.get(s) in names for s in [*self.running, *(w.sid for w in self.waiting), *self.jobs]):
            return True
        return any(self.team_of.get(parent) in names for parent, _ in self.pending())

    def new_team(self, spec: object, parent_team: str, sid: str) -> tuple[str, dict]:
        if not isinstance(spec, dict):
            raise Refused("new_team must be a mapping: name, budget_usd, writes, depth")
        name = str(spec.get("name") or "")
        if not ID_RE.match(name) or name in self.teams:
            raise Refused(f"team name {name!r} is invalid or already used")
        parent = self.teams[parent_team]
        budget = float(spec.get("budget_usd") or 0)
        writes = [str(w) for w in spec.get("writes") or []]
        depth = int(spec.get("depth", -1))
        if budget <= 0 or self.team_committed(parent_team) + budget > float(parent["budget_usd"]):
            raise Refused(f"team {name}: budget {budget} is more than team {parent_team} has left")
        if not writes or not all(self.within(w, parent["writes"]) for w in writes):
            raise Refused(f"team {name}: writes must lie within team {parent_team}'s writes {parent['writes']}")
        if depth < 0 or depth > int(parent["depth"]) - 1:
            raise Refused(f"team {name}: depth must be 0..{int(parent['depth']) - 1} (team {parent_team} has {parent['depth']})")
        return name, {"parent": parent_team, "budget_usd": budget, "writes": writes, "depth": depth, "lead": sid}

    # ---- paths ------------------------------------------------------------
    def host(self, rel: str) -> tuple[Path, str]:
        """Host path and container path for a declared path. library/ and records/ are shared."""
        rel = str(rel).strip().rstrip("/")
        if rel.startswith("/") or not rel:
            raise Refused(f"bad path {rel!r}")
        first = rel.split("/")[0]
        base = self.home if first in ("library", "records") else self.run
        p = (base / rel).resolve()
        if not p.is_relative_to(base) or p == base:
            raise Refused(f"path outside the run: {rel!r}")
        if first not in ("library", "records") and p.relative_to(self.run).parts[0] in NEVER:
            hint = {"repos": " (declare `repo` to get the request's repo at /ceres/repo; other repos come from read_repos)",
                    "requests": " (a role gets /ceres/requests from tools: [start a session] or [run a job])"}.get(first, "")
            raise Refused(f"{rel!r} is never mounted{hint}")
        return p, f"/ceres/{p.relative_to(base)}"

    def role_file(self, rel: str) -> Path:
        p, _ = self.host(rel)
        if not p.is_file() or not (p.is_relative_to(self.home / "library") or p.is_relative_to(self.run / "artifacts")):
            raise Refused(f"role {rel!r} not found in library/ or artifacts/")
        return p

    def role_of(self, sid: str) -> dict[str, object]:
        """The role declaration a session runs under (from its status), {} if unknown."""
        f = self.run / "status" / f"{sid}.json"
        try:
            rel = json.loads(f.read_text()).get("role")
            return (yaml.safe_load(self.role_file(str(rel)).read_text()) or {}) if rel else {}
        except (OSError, ValueError, Refused):
            return {}

    def bare(self, name: str) -> Path:
        if not ID_RE.match(name):
            raise Refused(f"bad repo name {name!r}")
        return self.run / "repos" / f"{name}.git"

    def new_repo(self, name: str) -> None:
        """An empty repo whose main is one empty commit, so it can be cloned."""
        bare = self.bare(name)
        bare.mkdir(parents=True)
        m = ["-v", f"{bare}:/repo"]
        who, mail = load_author(self.run)
        ident = ["-c", f"user.name={who}", "-c", f"user.email={mail}"]
        git("init", "--quiet", "--bare", "--initial-branch=main", "/repo", mounts=m)
        tree = git("-C", "/repo", "mktree", mounts=m).stdout.decode().strip()
        sha = git("-C", "/repo", *ident, "commit-tree", "-m", "start", tree, mounts=m).stdout.decode().strip()
        git("-C", "/repo", "update-ref", "refs/heads/main", sha, mounts=m)

    def mounts(self, role: dict[str, object], role_path: Path, sid: str, scope: list[str],
               repo: str | None = None) -> tuple[list[str], str | None]:
        writes = [str(x) for x in role.get("writes") or []]
        if ("repo" in writes or "repo-main" in writes) and not repo:
            raise Refused("this role writes a repo: the request must name it (repo: <name>)")
        whole = repo is not None and self.within(f"repos/{repo}", scope)
        for w in writes:
            ok = (whole if w == "repo-main" else self.within("repos", scope) if w == "repo-push"
                  else whole or any(self.within(e, [f"repos/{repo}"]) for e in scope) if w == "repo"
                  else self.within(w, scope))
            if not ok:
                raise Refused(f"role writes {w!r}" + (f" in repo {repo!r}" if w.startswith("repo") else "")
                              + f", outside its team's writes {scope}")
        is_seed = role_path.is_relative_to(self.home / "library/seed")
        ro: dict[Path, str] = {
            self.run / "policy": "/ceres/policy", self.run / "status": "/ceres/status",
            self.home / "library": "/ceres/library", self.home / "records": "/ceres/records",
        }
        if role.get("isolated"):
            # An independent judge (e.g. a voter) must not see other sessions' results.
            del ro[self.run / "status"]
        rw: dict[Path, str] = {}
        frozen = (self.run / LEDGER_APPROVAL).is_file()
        final = self.run / LEDGER_FINAL
        final_written = final.is_dir() and any(final.iterdir())
        reads = [str(x) for x in role.get("reads") or []]
        for rel in reads + writes:
            if rel in ("repo", "repo-main", "repo-push"):
                continue
            if rel == "learned":   # this Ceres version's snapshot of what agents learned elsewhere: read only
                if rel in reads and (REPO / "learned").is_dir():
                    ro[REPO / "learned"] = "/ceres/learned"
                continue
            p, c = self.host(rel)
            locked = (
                p.is_relative_to(self.home / "records") and not p.is_relative_to(self.home / "records/notes")
                or p.is_relative_to(self.home / "library") and not (is_seed and (p.is_relative_to(self.home / "library/roles")
                                                                                 or p.is_relative_to(self.home / "library/process")))
                or p.is_relative_to(self.run) and p.relative_to(self.run).parts[0] in RUN_RO
                or p.is_relative_to(self.run / LEDGER) and (frozen or not is_seed)
                or p.is_relative_to(final) and (not frozen or final_written or not is_seed)
                or p.is_relative_to(self.run / EARLIER)
            )
            p.mkdir(parents=True, exist_ok=True)
            (rw if rel in writes and not locked else ro)[p] = c
        for p in rw:
            ro.pop(p, None)
        flags: list[str] = []
        for p, c in sorted(ro.items()):
            flags += ["-v", f"{p}:{c}:ro"]
        for p, c in sorted(rw.items()):
            flags += ["-v", f"{p}:{c}"]
        if any("session" in str(t) or "job" in str(t) for t in role.get("tools") or []):
            req = self.run / "requests" / sid
            req.mkdir(parents=True, exist_ok=True)
            flags += ["-v", f"{req}:/ceres/requests"]
        if "repo-main" in writes and not role_path.is_relative_to(self.home / "library"):
            raise Refused("repo-main is only for library roles (seed or adopted by trial), not run-local ones")
        if "repo-push" in writes and not is_seed:
            raise Refused("repo-push is only for seed roles")
        mode = ("main" if "repo-main" in writes else "write" if "repo" in writes
                else "read" if "repo" in reads or "repo-push" in writes else None)
        return flags, mode

    def clone(self, sid: str, repo: str, ref: str, mode: str, sub: str = "work") -> Path:
        if not re.match(r"^[A-Za-z0-9._/-]+$", ref) or ".." in ref:
            raise Refused(f"bad ref {ref!r}")
        bare = self.bare(repo)
        if not bare.is_dir():
            raise Refused(f"no repo {repo!r} in this run (a team owning it creates it by writing to it)")
        ws = self.run / "workspaces" / sid / sub
        ws.mkdir(parents=True)
        git("clone", "--quiet", "--branch", ref, "/src", "/dst", mounts=["-v", f"{bare}:/src:ro", "-v", f"{ws}:/dst"])
        return ws

    def collect(self, s: Session) -> str:
        """After a writing session: keep its branches as <sid>/<branch> if they only touch
        the team's repo paths; a repo-main role may fast-forward main."""
        ws = self.run / "workspaces" / s.sid / "work"
        m = ["-v", f"{self.bare(str(s.repo))}:/repo", "-v", f"{ws}:/ws:ro"]
        inc = f"refs/incoming/{s.sid}"
        r = git("-C", "/repo", "fetch", "--quiet", "/ws", f"+refs/heads/*:{inc}/*", mounts=m, check=False)
        if r.returncode != 0:
            return f"fetch failed: {r.stderr.decode()[-300:]}"
        scope = self.teams[self.team_of[s.sid]]["writes"]
        top = f"repos/{s.repo}/"
        prefixes = None if self.within(f"repos/{s.repo}", scope) else [w[len(top):] for w in scope if w.startswith(top)]
        base = str(s.req.get("ref") or "main")
        kept, dropped = [], []
        refs = git("-C", "/repo", "for-each-ref", "--format=%(refname)", inc, mounts=m).stdout.decode().split()
        for ref in refs:
            branch = ref[len(inc) + 1:]
            ok = True
            if prefixes is not None:
                changed = git("-C", "/repo", "diff", "--name-only", f"{base}...{ref}", mounts=m, check=False).stdout.decode().split()
                ok = all(self.within(f, prefixes) for f in changed)
            if ok:
                git("-C", "/repo", "update-ref", f"refs/heads/{s.sid}/{branch}", ref, mounts=m)
                kept.append(branch)
            else:
                dropped.append(branch)
            git("-C", "/repo", "update-ref", "-d", ref, mounts=m, check=False)
        note = f"branches kept: {kept}" + (f"; dropped (outside team paths {scope}): {dropped}" if dropped else "")
        if s.git == "main":
            before = git("-C", "/repo", "rev-parse", "main", mounts=m, check=False).stdout.decode().strip()
            r = git("-C", "/repo", "fetch", "--quiet", "/ws", "main:main", mounts=m, check=False)
            after = git("-C", "/repo", "rev-parse", "main", mounts=m, check=False).stdout.decode().strip()
            note += "; main fast-forwarded" if r.returncode == 0 else f"; main not moved: {r.stderr.decode()[-300:]}"
            if after and after != before:
                self.run_facts(main_moved_at=time.time(), main_moved_repo=s.repo, main_commit=after)
        return note

    # ---- release ----------------------------------------------------------
    def github(self, method: str, path: str, body: dict | None = None) -> tuple[int, dict]:
        req = urllib.request.Request(f"https://api.github.com{path}", method=method,
                                     data=json.dumps(body).encode() if body is not None else None,
                                     headers={"Authorization": f"token {GITHUB_TOKEN_FILE.read_text().strip()}",
                                              "Accept": "application/vnd.github+json"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.status, json.loads(r.read() or b"{}")
        except urllib.error.HTTPError as e:
            return e.code, {}

    def release(self) -> str:
        """Push each repo's main to GitHub as a release role asked in
        artifacts/release/release.yaml (repos: [{repo, name, commit}]). Only the commit
        that repo's main points at; only to a private repo this run created for it; the
        token stays on the host and in a launcher-run git container."""
        mode = load_release(self.run)
        if mode not in ("github", "update"):
            return "release: off in policy/limits.yaml (release: none), nothing pushed; the repos stay in this run's repos/"
        f = self.run / "artifacts/release/release.yaml"
        if not f.is_file():
            return "release: no artifacts/release/release.yaml, nothing pushed"
        try:
            rel = yaml.safe_load(f.read_text()) or {}
        except yaml.YAMLError as e:
            return f"release refused: bad YAML: {e}"
        items = rel.get("repos") if isinstance(rel, dict) else None
        if not isinstance(items, list) or not items or not all(isinstance(i, dict) for i in items):
            return "release refused: release.yaml needs repos: a list of {repo, name, commit}"
        if mode == "update":
            return self.release_update(items)
        names = [str(i.get("name") or "") for i in items]
        if len(set(names)) != len(names) or len({str(i.get("repo")) for i in items}) != len(items):
            return "release refused: each repo and each GitHub name may appear once"
        mine = self.run / "status/release.json"
        owned: dict[str, str] = (json.loads(mine.read_text()).get("repos") or {}) if mine.is_file() else {}
        plan = []
        for i in items:
            repo, name, commit = str(i.get("repo") or ""), str(i.get("name") or ""), str(i.get("commit") or "")
            if not re.match(r"^[A-Za-z0-9._-]{1,100}$", name) or name.startswith("."):
                return f"release refused: bad GitHub repo name {name!r}"
            try:
                bare = self.bare(repo)
            except Refused as e:
                return f"release refused: {e}"
            if not bare.is_dir():
                return f"release refused: no repo {repo!r} in this run"
            main = git("-C", "/repo", "rev-parse", "main", mounts=["-v", f"{bare}:/repo:ro"]).stdout.decode().strip()
            if commit != main:
                return f"release refused: {repo}: commit {commit!r} is not its main ({main})"
            if owned.get(repo) not in (None, name) or (repo not in owned and name in owned.values()):
                return f"release refused: {repo} or {name} is already tied to another release of this run"
            plan.append((repo, name, commit, bare))
        code, user = self.github("GET", "/user")
        if code != 200:
            return f"release failed: GitHub token rejected ({code})"
        login = user["login"]
        notes: list[str] = []
        for repo, name, commit, bare in plan:
            if repo not in owned:
                code, _ = self.github("GET", f"/repos/{login}/{name}")
                if code != 404:
                    return "; ".join([*notes, f"release refused: {login}/{name} already exists and wasn't created by this run"])
                code, _ = self.github("POST", "/user/repos", {"name": name, "private": True,
                                                             "description": f"Built by Ceres run {self.run.name}"})
                if code != 201:
                    return "; ".join([*notes, f"release failed: could not create {login}/{name} ({code})"])
                owned[repo] = name
                mine.write_text(json.dumps({"owner": login, "private": True, "repos": owned}))
            env = dict(os.environ, GH_TOKEN=GITHUB_TOKEN_FILE.read_text().strip())
            r = subprocess.run(["docker", "run", "--rm", "--user", f"{os.getuid()}:{os.getgid()}", "-e", "HOME=/tmp",
                                "-e", "GH_TOKEN", "-v", f"{bare}:/repo:ro", "--entrypoint", "sh", IMAGE, "-c",
                                f'git -c safe.directory=* -C /repo push --quiet "https://x-access-token:$GH_TOKEN@github.com/{login}/{name}.git" '
                                f'{commit}:refs/heads/main 2>&1 | sed "s/$GH_TOKEN/***/g"'],
                               env=env, capture_output=True)
            out = r.stdout.decode()[-400:]
            if r.returncode != 0 or "error" in out.lower() or "rejected" in out.lower():
                return "; ".join([*notes, f"release failed: {repo}: push: {out}"])
            notes.append(f"released {repo} {commit[:12]} to github.com/{login}/{name} (private)")
        return "; ".join(notes)

    def release_update(self, items: list[dict]) -> str:
        """release: update. Push each named repo's main back to the GitHub repo and branch it came from
        (status/sources.json), only as a fast-forward of what was there: never forced, never to another repo,
        and only if main descends from the commit the run started at."""
        src = (json.loads((self.run / "status/sources.json").read_text()).get("repos") or {}) \
            if (self.run / "status/sources.json").is_file() else {}
        mine = self.run / "status/release.json"
        done: dict[str, str] = (json.loads(mine.read_text()).get("repos") or {}) if mine.is_file() else {}
        notes: list[str] = []
        for i in items:
            repo, commit = str(i.get("repo") or ""), str(i.get("commit") or "")
            s = src.get(repo) or {}
            gh, branch, start = s.get("github"), s.get("ref"), s.get("commit")
            if not gh or not branch or not start or not LEARNING_REPO_RE.match(str(gh)) or not re.match(r"^[A-Za-z0-9._/-]+$", str(branch)):
                notes.append(f"{repo}: not from GitHub (or its branch is unknown), nothing pushed (release: update only pushes back)")
                continue
            try:
                bare = self.bare(repo)
            except Refused as e:
                notes.append(f"release refused: {e}")
                continue
            m = ["-v", f"{bare}:/repo:ro"]
            main = git("-C", "/repo", "rev-parse", "main", mounts=m, check=False).stdout.decode().strip()
            if commit != main:
                notes.append(f"release refused: {repo}: commit {commit!r} is not its main ({main})")
                continue
            if git("-C", "/repo", "merge-base", "--is-ancestor", str(start), main, mounts=m, check=False).returncode != 0:
                notes.append(f"release refused: {repo}: main doesn't descend from {str(start)[:12]}, where this run started")
                continue
            env = dict(os.environ, GH_TOKEN=GITHUB_TOKEN_FILE.read_text().strip())
            r = subprocess.run(["docker", "run", "--rm", "--user", f"{os.getuid()}:{os.getgid()}", "-e", "HOME=/tmp",
                                "-e", "GH_TOKEN", "-v", f"{bare}:/repo:ro", "--entrypoint", "sh", IMAGE, "-c",
                                f'git -c safe.directory=* -C /repo push --quiet "https://x-access-token:$GH_TOKEN@github.com/{gh}.git" '
                                f'{main}:refs/heads/{branch} 2>&1 | sed "s/$GH_TOKEN/***/g"'],
                               env=env, capture_output=True)
            out = r.stdout.decode()[-400:]
            if r.returncode != 0 or "error" in out.lower() or "rejected" in out.lower() or "fatal" in out.lower():
                notes.append(f"release failed: {repo}: push to github.com/{gh} {branch}: {out.strip()} "
                             "(not a fast-forward means someone else changed it since this run started; nothing was forced)")
                continue
            done[repo] = f"https://github.com/{gh}"
            mine.write_text(json.dumps({"mode": "update", "repos": done}))
            notes.append(f"updated github.com/{gh} {branch} to {main[:12]} (fast-forward)")
        return "; ".join(notes) or "release: nothing named"

    # ---- bookkeeping ------------------------------------------------------
    def snapshot(self, message: str) -> None:
        """Commit the artifacts folder to history.git (a fact, not a judgment)."""
        m = ["-v", f"{self.run / 'history.git'}:/h", "-v", f"{self.run / 'artifacts'}:/a:ro"]
        g = ["--git-dir=/h", "--work-tree=/a", "-c", "user.name=launcher", "-c", "user.email=launcher@ceres"]
        git(*g, "add", "-A", ".", mounts=m, check=False)
        git(*g, "commit", "--quiet", "--allow-empty", "-m", message, mounts=m, check=False)

    def status_state(self, sid: str) -> str | None:
        path = self.run / "status" / f"{sid}.json"
        return json.loads(path.read_text()).get("state") if path.is_file() else None

    def status(self, sid: str, **fields: object) -> None:
        path = self.run / "status" / f"{sid}.json"
        old = json.loads(path.read_text()) if path.is_file() else {}
        old.update(fields)
        path.write_text(json.dumps(old, indent=2))

    def spent(self) -> float:
        return sum(float(json.loads(st.read_text()).get("cost_usd") or 0)
                   for st in (self.run / "status").glob("*.json") if st.name not in NOT_SESSIONS)

    def committed(self) -> float:
        return self.spent() + sum(s.budget for s in self.running.values())

    def steward_hold(self, team: str | None = None) -> float:
        """What running launcher-started stewards reserve (in TEAM, or the whole run): a request blocked only by
        this waits for the steward to end instead of being refused; the steward is short and never the lead's."""
        return sum(s.budget for s in self.running.values()
                   if str(s.req.get("role")) == STEWARD and (team is None or self.team_of.get(s.sid, "run") == team))

    def refresh_limits(self) -> None:
        """Reread policy/limits.yaml when the user changes it, so a raised (or lowered) limit applies to the
        requests still to come, not only after a restart. Running sessions keep the budgets they started with."""
        path = self.run / "policy/limits.yaml"
        try:
            mtime = path.stat().st_mtime
        except FileNotFoundError:
            return
        if mtime == self.limits_mtime:
            return
        self.limits_mtime = mtime
        try:
            new = load_limits(self.run)
        except (SystemExit, yaml.YAMLError, ValueError, TypeError) as e:
            print(f"limits: not applied ({str(e).splitlines()[0]}); keeping the ones in force")
            return
        changed = {k: (self.limits[k], v) for k, v in new.items() if self.limits.get(k) != v}
        if not changed:
            return
        self.limits = new
        self.teams["run"].update(budget_usd=new["run_usd_max"], depth=int(new["team_depth"]))
        self.save_teams()
        print("limits: now " + ", ".join(f"{k} {a:g} -> {b:g}" for k, (a, b) in changed.items()))

    # ---- requests ---------------------------------------------------------
    def pending(self) -> list[tuple[str, Path]]:
        out = []
        for parent_dir in sorted((self.run / "requests").glob("*")):
            for f in sorted(parent_dir.glob("*.yaml"), key=lambda f: f.stat().st_mtime):
                out.append((parent_dir.name, f))
        return out

    def awaits(self, f: Path) -> str | None:
        """A request may wait: `after: policy/approvals/<file>` until the user writes that file;
        `after_sessions: [ids]` until each of those sessions has ended. Returns what it still
        waits for, else None (invalid waits are left for take() to refuse)."""
        try:
            req = yaml.safe_load(f.read_text()) or {}
            after = req.get("after")
            others = req.get("after_sessions") or []
        except (yaml.YAMLError, AttributeError, OSError):
            return None
        if isinstance(others, list):
            queued = {q.stem for _, q in self.pending()}
            for o in map(str, others):
                live = o in self.running or o in self.jobs or any(w.sid == o for w in self.waiting) or o in queued
                if live or self.status_state(o) == "running":
                    return f"session {o}"
        if not after or not re.match(r"^policy/approvals/[A-Za-z0-9._-]+$", str(after)) or ".." in str(after):
            return None   # invalid ones are refused by take()
        return None if (self.run / str(after)).is_file() else str(after)

    def take(self, parent: str, f: Path) -> None:
        sid = f.stem
        done = self.run / "logs/requests"
        done.mkdir(parents=True, exist_ok=True)
        bad_id = None
        if not ID_RE.match(sid):
            bad_id = f"bad session id {sid!r}"
        elif (self.run / "status" / f"{sid}.json").exists() or sid in self.running or sid in ("teams", "plan", "release", "run", "sources"):
            bad_id = f"session id {sid!r} already used"
        if bad_id:
            # Never touch another session's status: note the refusal in status/refused.jsonl instead.
            with open(self.run / "status/refused.jsonl", "a") as out:
                out.write(json.dumps({"id": sid, "parent": parent, "reason": bad_id, "at": time.time()}) + "\n")
            shutil.move(f, done / f"{parent}--{f.stem}.refused-{int(time.time() * 1000)}.yaml")
            print(f"refused {sid}: {bad_id}")
            return
        try:
            req = yaml.safe_load(f.read_text()) or {}
            if not isinstance(req, dict):
                raise Refused("request is not a YAML mapping")
            if req.get("after") and not re.match(r"^policy/approvals/[A-Za-z0-9._-]+$", str(req["after"])):
                raise Refused("after: must name a file in policy/approvals/ (the user's answers)")
            prev = req.get("continue_from")
            if prev:
                # One builder across rounds: continue an earlier session's conversation (same role, same team).
                pst = self.run / "status" / f"{prev}.json"
                pd = json.loads(pst.read_text()) if ID_RE.match(str(prev)) and pst.is_file() else {}
                if pd.get("state") != "finished" or not pd.get("claude_session"):
                    raise Refused(f"continue_from: {prev!r} is not a finished session with a conversation to continue")
                if str(pd.get("role")) != str(req.get("role")):
                    raise Refused(f"continue_from: {prev!r} ran role {pd.get('role')}, not {req.get('role')}")
                if pd.get("team", "run") != self.team_of.get(parent, "run"):
                    raise Refused(f"continue_from: {prev!r} is in another team")
            asked = req.get("consult")
            if asked:
                # Knowledge transfer: ask a finished session, in a copy of its own conversation, read-only.
                if str(req.get("role")) != ADVISOR:
                    raise Refused(f"consult: only the advisor role ({ADVISOR}) can reopen another session's conversation")
                ast = self.run / "status" / f"{asked}.json"
                ad = json.loads(ast.read_text()) if ID_RE.match(str(asked)) and ast.is_file() else {}
                if ad.get("state") != "finished" or not ad.get("claude_session"):
                    raise Refused(f"consult: {asked!r} is not a finished session with a conversation to consult")
                if req.get("continue_from"):
                    raise Refused("consult and continue_from can't be combined")
            waits = req.get("after_sessions") or []
            if not isinstance(waits, list) or not all(ID_RE.match(str(w)) for w in waits):
                raise Refused("after_sessions must be a list of session ids")
            unknown = [w for w in map(str, waits) if not (self.run / "status" / f"{w}.json").is_file()]
            if unknown:
                raise Refused(f"after_sessions names sessions that never started: {unknown}")
            if req.get("job"):
                self.job(sid, parent, req)
                shutil.move(f, done / f"{parent}--{f.name}")
                return
            tools = self.role_of(parent).get("tools") if parent in self.depth else None
            if tools is not None and not any("session" in str(t) for t in tools or []):
                raise Refused("this role may run jobs only, not start sessions")
            for k in ("role", "model", "budget_usd", "prompt", "reason"):
                if not req.get(k):
                    raise Refused(f"request is missing {k}")
            if str(req["model"]).startswith(LOCAL_PREFIX) and not load_local(self.run):
                raise Refused(f"model {req['model']}: this run's limits name no local_models server")
            budget = float(req["budget_usd"])
            depth = self.depth.get(parent, 0) + 1
            if req.get("handoff"):
                # A successor takes over its parent's place: same depth, same team. Once per session.
                # The parent may have ended while the request waited for a slot: a request can only
                # have been written while it ran, so that's the normal case, not a reason to refuse.
                if parent == "user" or parent not in self.depth:
                    raise Refused("handoff: only a session can hand off to a successor")
                if json.loads((self.run / "status" / f"{parent}.json").read_text()).get("handed_off_to"):
                    raise Refused(f"handoff: {parent} has already handed off")
                if req.get("new_team"):
                    raise Refused("handoff: a successor keeps its parent's team; it can't form a new one")
                depth -= 1
            if budget <= 0 or budget > self.limits["session_usd_max"]:
                raise Refused(f"budget {budget} is outside policy session_usd_max")
            if depth > self.limits["depth"]:
                raise Refused(f"depth {depth} is over policy depth")
            if self.committed() + budget > self.limits["run_usd_max"]:
                if self.committed() - self.steward_hold() + budget <= self.limits["run_usd_max"]:
                    raise Held("run_usd_max is reserved by a running steward")
                raise Refused("run_usd_max would be exceeded")
            team = self.team_of.get(parent, "run")
            made = None
            if req.get("new_team"):
                made = self.new_team(req["new_team"], team, sid)
                team = made[0]
            tlimit = made[1]["budget_usd"] if made else float(self.teams[team]["budget_usd"])
            if (0 if made else self.team_committed(team)) + budget > tlimit:
                if not made and self.team_committed(team) - self.steward_hold(team) + budget <= tlimit:
                    raise Held(f"team {team}'s budget is reserved by a running steward")
                raise Refused(f"team {team} has ${tlimit - (0 if made else self.team_committed(team)):.2f} left, request is ${budget}")
            role_path = self.role_file(str(req["role"]))
            role = yaml.safe_load(role_path.read_text()) or {}
            repo = str(req["repo"]) if req.get("repo") else None
            reads_repo = any(str(x).startswith("repo") for x in [*(role.get("reads") or []), *(role.get("writes") or [])])
            if (repo or req.get("read_repos")) and not reads_repo:
                raise Refused("this role declares no repo access, so it gets no repo")
            flags, mode = self.mounts(role, role_path, sid, made[1]["writes"] if made else self.teams[team]["writes"], repo)
            if mode and repo and mode != "read" and not self.bare(repo).is_dir():
                self.new_repo(repo)
            if mode and repo:
                ws = self.clone(sid, repo, str(req.get("ref") or "main"), mode)
                # Read mode is a throwaway clone: writable so tests can run in place, never collected.
                flags += ["-v", f"{ws}:/ceres/repo"]
            others = req.get("read_repos") or []
            if not isinstance(others, list):
                raise Refused("read_repos must be a list of repo names")
            for other in [str(o) for o in others]:
                ws = self.clone(sid, other, "main", "read", f"read/{other}")
                flags += ["-v", f"{ws}:/ceres/repos/{other}:ro"]
            image = self.toolchain(str(req["toolchain"])) if req.get("toolchain") else IMAGE
        except Held as e:
            if sid not in self.held_notes:
                self.held_notes.add(sid)
                print(f"queued {sid}: {e}; it starts when the steward ends")
            return
        except (Refused, yaml.YAMLError, ValueError, TypeError, subprocess.CalledProcessError) as e:
            msg = e.stderr.decode()[-300:] if isinstance(e, subprocess.CalledProcessError) else str(e)
            self.status(sid, state="refused", reason=msg, parent=parent)
            shutil.move(f, done / f"{parent}--{f.name}")
            print(f"refused {sid}: {msg}")
            return
        shutil.move(f, done / f"{parent}--{f.name}")
        if req.get("handoff"):
            self.status(parent, handed_off_to=sid)
        if made:
            self.teams[made[0]] = made[1]
            self.save_teams()
        self.team_of[sid] = team
        self.start(sid, parent, depth, budget, req, role, role_path, flags, image, mode)

    def job(self, sid: str, parent: str, req: dict[str, object]) -> None:
        """A command with no model, run on a fresh clone in a container with no network
        (so agents can see what works offline); its output goes into status. No budget."""
        spec = req["job"]
        if not isinstance(spec, dict) or not spec.get("command") or not spec.get("repo"):
            raise Refused("job must be a mapping: repo, command, and optional ref, toolchain, tests")
        if parent == "user" or parent not in self.depth:
            raise Refused("jobs are started by sessions")
        image = self.toolchain(str(spec["toolchain"])) if spec.get("toolchain") else IMAGE
        extra: list[str] = []
        if spec.get("tests"):
            # Tests that live outside the repo (QA's, written blind to the code) run against this
            # clone without being committed into it: read-only at /ceres/tests.
            rel = str(spec["tests"]).strip().rstrip("/")
            if not self.within(rel, ["artifacts"]):
                raise Refused("job tests must be a path under artifacts/")
            reads = [str(x) for x in self.role_of(parent).get("reads") or []]
            if not self.within(rel, reads):
                raise Refused(f"job tests {rel!r}: the requesting role does not read it")
            tp, _ = self.host(rel)
            # judge where it really lands ('..' or a symlink can leave artifacts/; audit-4)
            real = tp.relative_to(self.run).as_posix() if tp.is_relative_to(self.run) else ""
            if not self.within(real, ["artifacts"]) or not self.within(real, reads):
                raise Refused(f"job tests {rel!r} lands outside artifacts/ the requesting role reads")
            if not tp.is_dir():
                raise Refused(f"job tests {rel!r}: no such directory")
            extra = ["-v", f"{tp}:/ceres/tests:ro"]
        ws = self.clone(sid, str(spec["repo"]), str(spec.get("ref") or "main"), "job")
        self.team_of[sid] = self.team_of.get(parent, "run")
        commit = git("-C", "/w", "rev-parse", "HEAD", mounts=["-v", f"{ws}:/w:ro"]).stdout.decode().strip()
        cmd = ["docker", "run", "--rm", "--name", f"ceres-{self.run.name}-{sid}", "--network", "none",
               "--user", f"{os.getuid()}:{os.getgid()}", "-e", "HOME=/tmp", "-v", f"{ws}:/ceres/repo", *extra,
               "-w", "/ceres/repo", "--entrypoint", "sh", image, "-c", str(spec["command"])]
        self.status(sid, state="running", started_at=time.time(), kind="job", parent=parent, team=self.team_of[sid], network="none",
                    repo=spec["repo"], ref=spec.get("ref") or "main", image=image, command=spec["command"],
                    commit=commit, tests=spec.get("tests"),
                    reason=req.get("reason"), cost_usd=0)
        self.run_job(sid, cmd)
        print(f"started job {sid} from {parent}")

    def run_job(self, sid: str, cmd: list[str]) -> None:
        log = open(self.run / "logs" / f"{sid}.job.log", "wb")
        self.jobs[sid] = (subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT), time.time())

    def reap_jobs(self) -> None:
        for sid, (proc, started) in list(self.jobs.items()):
            if proc.poll() is None:
                if time.time() - started > self.limits["session_minutes"] * 60:
                    subprocess.run(["docker", "kill", f"ceres-{self.run.name}-{sid}"], capture_output=True)
                    self.status(sid, killed="session_minutes reached")
                continue
            del self.jobs[sid]
            out = (self.run / "logs" / f"{sid}.job.log").read_text(errors="replace")
            if len(out) > 16000:
                out = out[:4000] + f"\n... [{len(out) - 16000} chars cut] ...\n" + out[-12000:]
            self.status(sid, state="finished", exit_code=proc.returncode, output=out, finished_at=time.time())
            self.save_teams()
            build_timeline(self.run)
            print(f"finished job {sid}: exit {proc.returncode}")

    def toolchain(self, name: str) -> str:
        """Build (or reuse) the image an agent declared in artifacts/toolchain/<name>/Dockerfile."""
        if not ID_RE.match(name):
            raise Refused(f"bad toolchain name {name!r}")
        ctx = self.run / "artifacts/toolchain" / name
        dockerfile = ctx / "Dockerfile"
        if not dockerfile.is_file():
            raise Refused(f"no artifacts/toolchain/{name}/Dockerfile")
        first = next((ln for ln in dockerfile.read_text().splitlines()
                      if ln.strip() and not ln.lstrip().startswith("#")), "")
        if first.split()[:2] != ["FROM", IMAGE]:
            raise Refused(f"toolchain {name} must start with FROM {IMAGE}")
        digest = hashlib.sha256(b"".join(f.read_bytes() for f in sorted(ctx.rglob("*")) if f.is_file())).hexdigest()[:16]
        tag = f"ceres-tc-{name}:{digest}"
        if subprocess.run(["docker", "image", "inspect", tag], capture_output=True).returncode == 0:
            return tag
        log = self.run / "logs" / f"toolchain-{name}-{digest}.log"
        with open(log, "wb") as out:
            rc = subprocess.run(["docker", "build", "-t", tag, str(ctx)], stdout=out, stderr=subprocess.STDOUT).returncode
        if rc != 0:
            raise Refused(f"toolchain {name} failed to build:\n{log.read_text(errors='replace')[-1500:]}")
        return tag

    def parent_of(self, sid: str) -> str | None:
        path = self.run / "status" / f"{sid}.json"
        return json.loads(path.read_text()).get("parent") if path.is_file() else None

    def continue_home(self, prev: str, sid: str) -> str:
        """A session that continues an earlier one's conversation: copy its home (where Claude
        Code keeps the conversation) and return the conversation id to resume."""
        d = json.loads((self.run / "status" / f"{prev}.json").read_text())
        src, dst = self.run / "homes" / prev, self.run / "homes" / sid
        if src.is_dir():
            shutil.copytree(src, dst, dirs_exist_ok=True, symlinks=True)
        return str(d["claude_session"])

    def prepare_home(self, sid: str) -> Path:
        """The session's home. Claude Code's own commit attribution is turned off, so commits
        carry only the user's name (which session made them is kept in the branch name)."""
        home = self.run / "homes" / sid
        settings = home / ".claude/settings.json"
        settings.parent.mkdir(parents=True, exist_ok=True)
        old = json.loads(settings.read_text()) if settings.is_file() else {}
        settings.write_text(json.dumps({**old, **NO_ATTRIBUTION}, indent=2))
        return home

    def start(self, sid: str, parent: str, depth: int, budget: float, req: dict[str, object],
              role: dict[str, object], role_path: Path, flags: list[str], image: str, mode: str | None) -> None:
        guide = (REPO / "runtime/session.md").read_text()
        shown = role_path.relative_to(self.home if role_path.is_relative_to(self.home / "library") else self.run)
        system = f"{guide}\n\n# Your role ({shown})\n\n{role_path.read_text()}"
        name = str(role.get("role") or role_path.stem)
        earlier = req.get("continue_from") or req.get("consult")
        claude_id = self.continue_home(str(earlier), sid) if earlier else str(uuid.uuid4())
        home = self.prepare_home(sid)
        who, mail = load_author(self.run)
        model = str(req["model"])
        if is_local(model):
            # The user's local model server, through the proxy's relay; the Claude token stays out.
            model = model[len(LOCAL_PREFIX):]
            creds = ["-e", f"ANTHROPIC_BASE_URL=http://{LOCAL_HOST}:{LOCAL_PORT}", "-e", "ANTHROPIC_AUTH_TOKEN=local"]
        else:
            creds = ["-e", "CLAUDE_CODE_OAUTH_TOKEN"]
        cmd = [
            "docker", "run", "--rm", "--name", f"ceres-{self.run.name}-{sid}",
            "--network", self.net, *self.proxy_env(),
            "--user", f"{os.getuid()}:{os.getgid()}", "-e", "HOME=/tmp/home", "-v", f"{home}:/tmp/home",
            "-e", f"GIT_AUTHOR_NAME={who}", "-e", f"GIT_COMMITTER_NAME={who}",
            "-e", f"GIT_AUTHOR_EMAIL={mail}", "-e", f"GIT_COMMITTER_EMAIL={mail}",
            *creds, *flags, "-w", "/ceres", image,
            "--model", model, "--append-system-prompt", system,
            "--permission-mode", "bypassPermissions", "--output-format", "stream-json", "--verbose",
        ]
        push = "repo-push" in [str(x) for x in role.get("writes") or []]
        s = Session(sid, depth, budget, time.time(), None, req, name, mode, push, cmd, claude_id,  # type: ignore[arg-type]
                    repo=str(req["repo"]) if mode and req.get("repo") else None)
        self.depth[sid] = depth
        self.status(sid, state="running", started_at=time.time(), parent=parent, depth=depth, team=self.team_of[sid], role=str(req["role"]),
                    model=req["model"], image=image, budget_usd=budget, reason=req["reason"],
                    repo=req.get("repo") if mode else None, repo_mode=mode, ref=(req.get("ref") or "main") if mode else None,
                    read_repos=req.get("read_repos") or None, claude_session=claude_id,
                    continues=req.get("continue_from") or None, consults=req.get("consult") or None)
        self.launch(s, resume=False)
        print(f"started {sid} ({req['role']}, {req['model']}, ${budget}) from {parent}")

    def launch(self, s: Session, resume: bool) -> None:
        env = dict(os.environ, CLAUDE_CODE_OAUTH_TOKEN=TOKEN_FILE.read_text().strip())
        left = round(s.budget - s.cost, 4)
        args = self.args_for(s, resume)
        path = self.run / "logs" / f"{s.sid}.jsonl"
        s.log_from = len(path.read_text(errors="replace").splitlines()) if path.is_file() else 0
        log = open(path, "ab")
        s.proc = subprocess.Popen([*s.cmd, *args, *budget_args(s.req["model"], left)], env=env, stdout=log, stderr=subprocess.STDOUT)
        s.started = time.time()
        self.running[s.sid] = s

    def args_for(self, s: Session, resume: bool) -> list[str]:
        if resume:
            if s.req.get("consult"):   # a forked conversation has its own id, from its first transcript line
                s.uuid = self.forked_id(s.sid) or s.uuid
            return ["--resume", s.uuid, "-p", "You were paused by the plan's usage limit. Continue where you left off."]
        if s.req.get("continue_from"):
            return ["--resume", s.uuid, "-p", str(s.req["prompt"])]                     # same conversation, new task
        if s.req.get("consult"):
            return ["--resume", s.uuid, "--fork-session", "-p", str(s.req["prompt"])]  # a copy; the original is untouched
        return ["--session-id", s.uuid, "-p", str(s.req["prompt"])]

    def forked_id(self, sid: str) -> str | None:
        log = self.run / "logs" / f"{sid}.jsonl"
        for line in log.read_text(errors="replace").splitlines()[:50] if log.is_file() else []:
            try:
                ev = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(ev, dict) and ev.get("type") == "system" and ev.get("session_id"):
                return str(ev["session_id"])
        return None

    @staticmethod
    def commands(lines: list[str]) -> list[dict[str, object]]:
        """What a session actually ran: each Bash call with its output, from the transcript."""
        calls: dict[str, dict[str, object]] = {}
        order: list[str] = []
        for line in lines:
            try:
                ev = json.loads(line)
            except json.JSONDecodeError:
                continue
            msg = ev.get("message") if isinstance(ev, dict) else None
            content = msg.get("content") if isinstance(msg, dict) else None
            if not isinstance(content, list):
                continue
            for c in content:
                if not isinstance(c, dict):
                    continue
                if c.get("type") == "tool_use" and c.get("name") == "Bash":
                    calls[c["id"]] = {"command": (c.get("input") or {}).get("command"), "output": None}
                    if ev.get("timestamp"):
                        calls[c["id"]]["at"] = ev["timestamp"]
                    order.append(c["id"])
                elif c.get("type") == "tool_result" and c.get("tool_use_id") in calls:
                    out = c.get("content")
                    if isinstance(out, list):
                        out = "\n".join(str(x.get("text", "")) for x in out if isinstance(x, dict))
                    out = str(out)
                    if len(out) > 16000:  # keep the start and the end, where results usually are
                        out = out[:4000] + f"\n... [{len(out) - 16000} chars cut] ...\n" + out[-12000:]
                    call = calls[c["tool_use_id"]]
                    call.update(output=out, is_error=bool(c.get("is_error")))
                    start, end = stamp(call.get("at")), stamp(ev.get("timestamp"))
                    if start is not None and end is not None:
                        call["seconds"] = round(end - start, 1)   # how long the session waited on it
        return [calls[i] for i in order]

    @staticmethod
    def plan_usage(lines: list[str]) -> dict | None:
        """The plan's own report on its usage windows (Claude Code's rate_limit_event), latest first."""
        for line in reversed(lines):
            if '"rate_limit_event"' not in line:
                continue
            try:
                info = json.loads(line).get("rate_limit_info")
            except (json.JSONDecodeError, AttributeError):
                continue
            if isinstance(info, dict):
                return info
        return None

    @staticmethod
    def blocked_until(info: dict | None) -> float | None:
        """If the plan says a window is no longer allowed, when it resets (epoch seconds)."""
        if not info:
            return None
        windows = info.get("unifiedWindows") if isinstance(info.get("unifiedWindows"), dict) else {}
        resets = [float(w["resetsAt"]) for w in windows.values()
                  if isinstance(w, dict) and w.get("status") not in (None, "allowed") and w.get("resetsAt")]
        if not resets and info.get("status") not in (None, "allowed") and info.get("resetsAt"):
            resets = [float(info["resetsAt"])]
        return max(resets) if resets else None

    @staticmethod
    def hit_limit(lines: list[str], result: dict[str, object]) -> float | None:
        """If the session stopped on the plan's usage limit, when to retry (epoch seconds)."""
        if result and not result.get("is_error") and result.get("subtype") == "success":
            return None
        until = Launcher.blocked_until(Launcher.plan_usage(lines))
        if until:
            return until + 60
        tail = "\n".join(lines[-30:])
        if not LIMIT_RE.search(tail):
            return None
        m = re.search(r"\|(\d{10})\b", tail)
        if m:
            return float(m.group(1)) + 60
        m = re.search(r"resets?\s+(?:at\s+)?(\d{1,2})(?::(\d{2}))?\s*(am|pm)", tail, re.I)
        if m:
            h = int(m.group(1)) % 12 + (12 if m.group(3).lower() == "pm" else 0)
            now = time.localtime()
            t = time.mktime((now.tm_year, now.tm_mon, now.tm_mday, h, int(m.group(2) or 0), 0, 0, 0, -1))
            return (t if t > time.time() else t + 86400) + 60
        return time.time() + WAIT_UNKNOWN

    def reap(self) -> None:
        for sid, s in list(self.running.items()):
            if s.proc.poll() is None:
                if s.elapsed + time.time() - s.started > self.limits["session_minutes"] * 60:
                    subprocess.run(["docker", "kill", f"ceres-{self.run.name}-{sid}"], capture_output=True)
                    s.killed = True
                    self.status(sid, killed="session_minutes reached")
                continue
            lines = (self.run / "logs" / f"{sid}.jsonl").read_text(errors="replace").splitlines()[s.log_from:]
            result: dict[str, object] = {}
            spent = 0.0
            for line in lines:
                try:
                    ev = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if ev.get("type") == "result":
                    result = ev
                    spent += call_cost(ev)   # a background task finishing can add a turn, and a result, to one call
            del self.running[sid]
            with open(self.run / "status" / f"{sid}.commands.jsonl", "a") as out:
                for c in self.commands(lines):
                    out.write(json.dumps(c) + "\n")
            if "total_cost_usd" in result or is_local(s.req["model"]):
                s.cost += counted_cost(s.req["model"], result, spent, s.budget)
            else:
                s.cost = s.budget  # cost unknown (killed or crashed): count the whole budget as spent
            s.elapsed += time.time() - s.started
            retry = None if s.killed else self.hit_limit(lines, result)
            if retry is not None:
                self.paused_until = max(self.paused_until, retry)
                self.waiting.append(s)
                self.status(sid, state="waiting-limit", cost_usd=s.cost, paused_at=time.time(), resumes_epoch=retry,
                            resumes_at=time.strftime("%Y-%m-%d %H:%M", time.localtime(retry)))
                print(f"usage limit: {sid} paused until {time.strftime('%H:%M', time.localtime(retry))}")
                continue
            repo_note = self.collect(s) if s.git in ("write", "main") and s.repo else None
            if s.push:
                repo_note = self.release()
            cost = s.cost
            stop = "killed: session_minutes" if s.killed else result.get("subtype")
            self.status(sid, state="finished", finished_at=time.time(), exit_code=s.proc.returncode, cost_usd=cost,
                        stop=stop, final=result.get("result"), repo_note=repo_note)
            fact = {"run": self.run.name, "session": sid, "team": self.team_of.get(sid), "role": s.role_name, "role_file": s.req["role"],
                    "model": s.req["model"], "budget_usd": s.budget, "cost_usd": cost,
                    "stop": stop, "minutes": round(s.elapsed / 60, 1),
                    "reason": s.req["reason"], "task_type": s.req.get("task_type"), "parent": self.parent_of(sid),
                    "trial": bool(s.req.get("trial")), "compares": s.req.get("compares")}
            with open(self.home / "records/sessions.jsonl", "a") as out:
                out.write(json.dumps(fact) + "\n")
            build_table(self.home)
            self.save_teams()
            build_timeline(self.run)
            self.snapshot(f"{sid} ({s.role_name}, {s.req['model']}) finished: {stop}")
            print(f"finished {sid}: {stop} ${cost}" + (f" ({repo_note})" if repo_note else ""))

    # ---- stalls ---------------------------------------------------------------
    def sessions(self) -> list[tuple[str, dict]]:
        out = []
        for st in (self.run / "status").glob("*.json"):
            if st.name in NOT_SESSIONS:
                continue
            try:
                out.append((st.stem, json.loads(st.read_text())))
            except json.JSONDecodeError:
                continue
        return out

    def run_facts(self, **fields: object) -> dict:
        """status/run.json: spend, time and builds since main last moved. Facts only; whether
        the run is stalled is the steward's judgment."""
        path = self.run / "status/run.json"
        d = json.loads(path.read_text()) if path.is_file() else {}
        ss = self.sessions()
        if "started_at" not in d:
            d["started_at"] = min([float(x.get("started_at") or 0) for _, x in ss if x.get("started_at")] or [time.time()])
        d.update(fields)
        last = max(float(d["started_at"]), float(d.get("main_moved_at") or 0))
        since = [x for _, x in ss if float(x.get("started_at") or 0) >= last]
        d.update(spent_usd=round(sum(float(x.get("cost_usd") or 0) for _, x in ss), 2),
                 builds_finished=sum(1 for _, x in ss if x.get("repo_mode") == "write" and x.get("state") == "finished"),
                 spent_since_main_moved_usd=round(sum(float(x.get("cost_usd") or 0) for x in since), 2),
                 builds_since_main_moved=sum(1 for x in since if x.get("repo_mode") == "write"),
                 elapsed_minutes=round((time.time() - float(d["started_at"])) / 60, 1),
                 minutes_since_main_moved=round((time.time() - last) / 60, 1))
        path.write_text(json.dumps(d, indent=2))
        return d

    def top_model(self) -> tuple[str, float] | None:
        """The most capable model the run's own sessions use (highest output price in
        facts.md), with the budget its latest session got: the steward is never weaker than
        the work it judges, and follows the agents to new models."""
        price: dict[str, float] = {}
        facts = self.home / "library/seed/facts.md"
        for line in facts.read_text().splitlines() if facts.is_file() else []:
            m = re.match(r"\|[^|]*\|\s*`([^`]+)`\s*\|[^|]*\|\s*([0-9.]+)", line)
            if m:
                price[m.group(1)] = float(m.group(2))
        best = None
        for sid, x in sorted(self.sessions(), key=lambda t: float(t[1].get("started_at") or 0)):
            if not x.get("model") or str(x.get("role")) == STEWARD or x.get("state") == "refused":
                continue
            rank = price.get(str(x["model"]), -1.0)
            if best is None or rank >= best[0]:
                best = (rank, str(x["model"]), float(x.get("budget_usd") or 0))
        return (best[1], best[2]) if best and best[2] > 0 else None

    def steward_due(self, d: dict) -> bool:
        """When to wake the steward: after the first build; then when its own last decision
        says (artifacts/decision/steward-next.yaml: after builds, spent_usd or minutes),
        else after the next build. The launcher only counts; the steward judges."""
        last = d.get("steward_last")
        if not last:
            return d["builds_finished"] >= 1
        nxt = {}
        f = self.run / "artifacts/decision/steward-next.yaml"
        if f.is_file() and f.stat().st_mtime >= float(last["at"]):
            try:
                nxt = (yaml.safe_load(f.read_text()) or {}).get("after") or {}
            except (yaml.YAMLError, AttributeError):
                nxt = {}
        if not isinstance(nxt, dict) or not nxt:
            return d["builds_finished"] > int(last["builds"])
        try:
            return (("builds" in nxt and d["builds_finished"] - int(last["builds"]) >= int(nxt["builds"]))
                    or ("spent_usd" in nxt and d["spent_usd"] - float(last["spent"]) >= float(nxt["spent_usd"]))
                    or ("minutes" in nxt and (time.time() - float(last["at"])) / 60 >= float(nxt["minutes"])))
        except (TypeError, ValueError):
            return d["builds_finished"] > int(last["builds"])

    def watch_stall(self) -> None:
        """Wake the steward when it is due: an independent session (not started or prompted
        by the lead) that judges whether the run is stalled and what it should do."""
        d = self.run_facts()
        ss = self.sessions()
        if any(sid.startswith("steward-") and x.get("state") == "running" for sid, x in ss) \
                or any(q.stem.startswith("steward-") for _, q in self.pending()):
            return
        if not any(str(x.get("role")) != STEWARD and x.get("state") == "running" for _, x in ss):
            return   # nothing is working on the product: nothing to steer (e.g. waiting for the user)
        if not (self.home / STEWARD).is_file() or not self.steward_due(d):
            return
        pick = self.top_model()
        if not pick:
            return
        model, budget = pick
        budget = min(budget, self.limits["session_usd_max"])
        n = sum(1 for sid, _ in ss if sid.startswith("steward-")) + 1
        self.run_facts(steward_last={"at": time.time(), "builds": d["builds_finished"], "spent": d["spent_usd"]})
        f = self.run / "requests/launcher" / f"steward-{n}.yaml"   # parent "launcher": no lead started it
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(yaml.safe_dump({
            "role": STEWARD, "model": model, "budget_usd": budget, "task_type": "steward",
            "prompt": (f"Steward check {n}. Since main last moved: ${d['spent_since_main_moved_usd']} spent, "
                       f"{d['minutes_since_main_moved']} min, {d['builds_since_main_moved']} builds "
                       f"(run so far: ${d['spent_usd']}, {d['elapsed_minutes']} min). Facts are in /ceres/status/run.json. "
                       "Judge whether the run is making progress, decide what it should do, and say when you want "
                       "to be woken next, as your role says."),
            "reason": f"launcher: steward check {n} is due; model {model}, the run's most capable (facts.md prices)"},
            sort_keys=False))
        print(f"steward: started steward-{n} on {model}")

    def watch_plan(self) -> None:
        """Read the plan's latest usage report from running sessions' transcripts. Write it to
        status/plan.json (agents and the user see it); if a window is no longer allowed,
        start nothing new until it resets."""
        best: dict | None = None
        for sid in self.running:
            log = self.run / "logs" / f"{sid}.jsonl"
            try:
                with open(log, "rb") as fh:
                    fh.seek(max(0, log.stat().st_size - 65536))
                    info = self.plan_usage(fh.read().decode(errors="replace").splitlines())
            except OSError:
                continue
            if info:
                best = info
        if best is None:
            return
        until = self.blocked_until(best)
        if until and until > self.paused_until:
            self.paused_until = until + 60
            print(f"plan limit reached: starting nothing new until {time.strftime('%H:%M', time.localtime(self.paused_until))}")
        windows = best.get("unifiedWindows") if isinstance(best.get("unifiedWindows"), dict) else {}
        out = {"seen_at": time.time(), "status": best.get("status"),
               "windows": {k: {"used": w.get("utilization"), "status": w.get("status"), "resets_at": w.get("resetsAt")}
                           for k, w in windows.items() if isinstance(w, dict)},
               "paused_until": self.paused_until if self.paused_until > time.time() else None}
        (self.run / "status/plan.json").write_text(json.dumps(out, indent=2))

    # ---- network ----------------------------------------------------------
    def proxy_env(self) -> list[str]:
        url = f"http://{self.proxy}:8888"
        out: list[str] = []
        for k in ("HTTPS_PROXY", "HTTP_PROXY", "https_proxy", "http_proxy"):
            out += ["-e", f"{k}={url}"]
        skip = f"localhost,127.0.0.1,{LOCAL_HOST}"   # the proxy's local-model relay is reached directly
        return out + ["-e", f"NO_PROXY={skip}", "-e", f"no_proxy={skip}"]

    def network_up(self) -> None:
        """An internal network (no route out) plus one proxy that allows only the user's domains,
        and relays one port to the user's local model server if the limits name one."""
        allow = " ".join(load_network(self.run))
        local = load_local(self.run)
        if subprocess.run(["docker", "network", "inspect", self.net], capture_output=True).returncode != 0:
            subprocess.run(["docker", "network", "create", "--internal", self.net], capture_output=True, check=True)
        subprocess.run(["docker", "rm", "-f", self.proxy], capture_output=True)
        if subprocess.run(["docker", "image", "inspect", "ceres-proxy"], capture_output=True).returncode != 0:
            subprocess.run(["docker", "build", "-q", "-t", "ceres-proxy", str(REPO / "runtime/proxy")],
                           capture_output=True, check=True)
        subprocess.run(["docker", "run", "-d", "--name", self.proxy, "-e", f"ALLOW={allow}",
                        *(["-e", f"LOCAL={local}", "-e", f"LOCAL_PORT={LOCAL_PORT}"] if local else []), "ceres-proxy"],
                       capture_output=True, check=True)
        subprocess.run(["docker", "network", "connect", *(["--alias", LOCAL_HOST] if local else []), self.net, self.proxy],
                       capture_output=True, check=True)

    def network_down(self) -> None:
        subprocess.run(["docker", "rm", "-f", self.proxy], capture_output=True)

    def watch(self) -> None:
        self.network_up()
        try:
            self._watch()
        finally:
            self.network_down()
            print(save_learning(self.home, f"after a launcher for {self.run.name} finished"))

    def _watch(self) -> None:
        while True:
            self.refresh_limits()
            self.reap()
            self.reap_jobs()
            self.watch_plan()
            self.watch_stall()
            if self.waiting and time.time() >= self.paused_until and not self.running:
                # Retry one first; if it hits the limit again, it pauses everything again.
                s = self.waiting.pop(0)
                self.status(s.sid, state="running")
                self.launch(s, resume=True)
                print(f"resumed {s.sid}")
                if self.waiting:
                    time.sleep(30)
                    self.reap()
                    if s.sid in self.running or self.status_state(s.sid) == "finished":
                        for w in self.waiting:
                            self.status(w.sid, state="running")
                            self.launch(w, resume=True)
                            print(f"resumed {w.sid}")
                        self.waiting = []
            if time.time() < self.paused_until or self.waiting:
                time.sleep(5)
                continue
            held = []
            for parent, f in self.pending():
                if self.awaits(f):
                    held.append(self.awaits(f))
                    continue
                if len(self.running) + len(self.jobs) >= self.limits["concurrency"]:
                    break
                self.take(parent, f)
            if not self.running and not self.jobs and not any(not self.awaits(f) for _, f in self.pending()):
                if not held:
                    print(f"idle: nothing running or queued (spent ${self.spent():.2f})")
                    return
                if held != getattr(self, "_held_note", None):
                    print(f"waiting for the user: {', '.join(sorted(set(held)))}")
                    self._held_note = held
                time.sleep(5)
                continue
            time.sleep(2)


# ---- the agents' learning: library/ and records/, kept in HOME/learning.git and pushed to GitHub ----------
LEARNING_REPO_RE = re.compile(r"^[A-Za-z0-9-]{1,39}/[A-Za-z0-9._-]{1,100}$")


def _learning_git(home: Path, *args: str, rw: bool = False, check: bool = False) -> subprocess.CompletedProcess[bytes]:
    lg = home / "learning.git"
    mode = "" if rw else ":ro"
    m = ["-v", f"{lg.resolve()}:/h", "-v", f"{(home / 'library').resolve()}:/w/library{mode}",
         "-v", f"{(home / 'records').resolve()}:/w/records{mode}"]
    return git("--git-dir=/h", "--work-tree=/w", "-c", "user.name=launcher", "-c", "user.email=launcher@ceres",
               *args, mounts=m, check=check)


def learning_remote(home: Path) -> str | None:
    """OWNER/REPO the learning is pushed to, or None. Only a plain github.com repo name counts."""
    if not (home / "learning.git").is_dir():
        return None
    url = git("--git-dir=/h", "config", "--get", "remote.origin.url",
              mounts=["-v", f"{(home / 'learning.git').resolve()}:/h:ro"], check=False).stdout.decode().strip()
    m = re.match(r"^https://github\.com/([^/]+/[^/]+?)(?:\.git)?$", url)
    return m.group(1) if m and LEARNING_REPO_RE.match(m.group(1)) else None


def _github_git(lg: Path, script: str) -> tuple[int, str]:
    """A git command needing the GitHub token, in a launcher-run container; the token never reaches a session."""
    env = dict(os.environ, GH_TOKEN=GITHUB_TOKEN_FILE.read_text().strip())
    r = subprocess.run(["docker", "run", "--rm", "--user", f"{os.getuid()}:{os.getgid()}", "-e", "HOME=/tmp",
                        "-e", "GH_TOKEN", "-v", f"{lg.resolve()}:/h", "--entrypoint", "sh", IMAGE, "-c",
                        f'{script} 2>&1 | sed "s/$GH_TOKEN/***/g"'],   # sh has no pipefail: callers read the output
                       env=env, capture_output=True)
    return r.returncode, r.stdout.decode()[-400:]


def init_learning(home: Path, repo: str | None = None) -> str:
    """Create HOME/learning.git, or clone it from github.com/REPO on a fresh machine, then restore library/
    and records/ from it if this home has none yet. Never overwrites a library or records that exist."""
    lg = home / "learning.git"
    notes = []
    if repo is not None and not LEARNING_REPO_RE.match(repo):
        return f"learning: bad GitHub repo {repo!r} (want OWNER/NAME)"
    if not lg.is_dir():
        lg.mkdir(parents=True)
        git("init", "--quiet", "--bare", "--initial-branch=main", "/h", mounts=["-v", f"{lg.resolve()}:/h"])
        if repo and GITHUB_TOKEN_FILE.is_file():
            # fetch by URL, not clone: the token is never written into learning.git/config
            _, out = _github_git(lg, f'git --git-dir=/h fetch --quiet "https://x-access-token:$GH_TOKEN@github.com/{repo}.git" main:main')
            if "couldn't find remote ref" in out:
                notes.append(f"github.com/{repo} is empty: this machine's learning goes first")
            elif "fatal" in out.lower() or "error" in out.lower():
                shutil.rmtree(lg)
                return f"learning: could not fetch github.com/{repo}: {out.strip()}"
            else:
                notes.append(f"fetched github.com/{repo}")
    if repo:
        g = ["--git-dir=/h", "config"]
        mm = ["-v", f"{lg.resolve()}:/h"]
        git(*g, "remote.origin.url", f"https://github.com/{repo}.git", mounts=mm)
    has_commit = git("--git-dir=/h", "rev-parse", "--verify", "--quiet", "main",
                     mounts=["-v", f"{lg.resolve()}:/h:ro"], check=False).returncode == 0
    if has_commit and not (home / "library/process/practice.md").exists():
        for d in ("library", "records"):
            (home / d).mkdir(parents=True, exist_ok=True)
        _learning_git(home, "checkout", "main", "--", ".", rw=True, check=True)
        notes.append("restored library/ and records/ from it")
    return "learning: " + ("; ".join(notes) or "ready")


def save_learning(home: Path, message: str) -> str:
    """Commit library/ and records/ to HOME/learning.git and push main to the GitHub repo set as its origin.
    A failed push is reported, never fatal; the next save pushes everything since."""
    lg = home / "learning.git"
    if not lg.is_dir() or not (home / "library").is_dir():
        return "learning: not set up (setup.sh creates it)"
    with open(lg / "ceres.lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        _learning_git(home, "add", "-A", "library", "records")
        _learning_git(home, "commit", "--quiet", "-m", message)
        repo = learning_remote(home)
        if repo is None:
            return "learning: saved locally (no GitHub repo set: setup.sh --learning OWNER/NAME)"
        if not GITHUB_TOKEN_FILE.is_file():
            return "learning: saved locally; not pushed (no GitHub token)"
        code, out = _github_git(lg, f'git --git-dir=/h push --quiet "https://x-access-token:$GH_TOKEN@github.com/{repo}.git" main:main')
        if code != 0 or "error" in out.lower() or "rejected" in out.lower() or "fatal" in out.lower():
            return f"learning: saved locally; push to github.com/{repo} failed: {out.strip()}"
        return f"learning: saved and pushed to github.com/{repo}"


def build_table(home: Path) -> None:
    """records/table.md: task type x model, from launcher facts joined with the outcomes
    retrospectives record. Counting only; which model to use stays the agent's choice."""
    outcomes: dict[tuple[str, str], dict] = {}
    for f in sorted((home / "records/notes").glob("*.outcomes.jsonl")):
        for line in f.read_text().splitlines():
            try:
                o = json.loads(line)
                outcomes[(str(o["run"]), str(o["session"]))] = {"outcome": str(o["outcome"]), "task_type": o.get("task_type"),
                                                                "cause": o.get("cause")}
            except (json.JSONDecodeError, KeyError, TypeError):
                continue
    rows: dict[tuple[str, str], dict[str, float]] = {}
    facts: list[dict] = []
    for line in (home / "records/sessions.jsonl").read_text().splitlines():
        try:
            f = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(f, dict):
            facts.append(f)
    by_id = {(str(f.get("run")), str(f.get("session"))): f for f in facts}
    writers: dict[tuple[str, str], dict[str, int]] = {}
    for f in facts:
        pid = f.get("parent")
        if pid is None:   # facts from before parents were recorded: the run's status file has it
            st = home / str(f.get("run")) / "status" / f"{f.get('session')}.json"
            try:
                pid = json.loads(st.read_text()).get("parent") if st.is_file() else None
            except json.JSONDecodeError:
                pid = None
        parent = by_id.get((str(f.get("run")), str(pid)))
        if not parent:
            continue
        o = outcomes.get((str(f.get("run")), str(f.get("session"))), {})
        key = (str(parent.get("task_type") or parent.get("role") or "?"), str(parent.get("model")))
        w = writers.setdefault(key, {"n": 0, "held": 0, "short": 0, "prompt": 0, "unrated": 0})
        w["n"] += 1
        oc = o.get("outcome")
        w["held" if oc == "held" else "short" if oc in ("rework", "failed") else "unrated"] += 1
        w["prompt"] += 1 if oc in ("rework", "failed") and o.get("cause") == "prompt" else 0
    for f in facts:
        o = outcomes.get((str(f.get("run")), str(f.get("session"))), {})
        key = (str(f.get("task_type") or o.get("task_type") or f.get("role") or "?"), str(f.get("model")))
        r = rows.setdefault(key, {"n": 0, "trials": 0, "cost": 0.0, "budget": 0.0, "held": 0, "rework": 0, "failed": 0, "unrated": 0})
        r["budget"] += float(f.get("budget_usd") or 0)
        r["n"] += 1
        r["trials"] += 1 if f.get("trial") else 0
        r["cost"] += float(f.get("cost_usd") or 0)
        oc = o.get("outcome")
        r[oc if oc in ("held", "rework", "failed") else "unrated"] += 1
    out = ["# Records by task type and model", "",
           "Generated by the launcher from `sessions.jsonl` (facts) and `notes/*.outcomes.jsonl`",
           "(retrospectives' judgments). `held` = the session's work stood; `rework` = it needed",
           "fixing; `failed` = it was discarded. Unrated sessions have no outcome yet.",
           "`Budget used` = total cost / total budget given.", "",
           "| Task type | Model | Sessions | Trials | Mean cost $ | Mean budget $ | Budget used | Held | Rework | Failed | Unrated |",
           "|---|---|---|---|---|---|---|---|---|---|---|"]
    for (task, model), r in sorted(rows.items()):
        used = f"{100 * r['cost'] / r['budget']:.0f}%" if r["budget"] else "?"
        out.append(f"| {task} | {model} | {int(r['n'])} | {int(r['trials'])} | {r['cost'] / r['n']:.3f} | "
                   f"{r['budget'] / r['n']:.2f} | {used} | "
                   f"{int(r['held'])} | {int(r['rework'])} | {int(r['failed'])} | {int(r['unrated'])} |")
    out += ["", "## Prompts written, by the writer's task type and model", "",
            "For sessions whose request another session wrote: how the work it prompted turned out.",
            "`Short` = rework or failed; `Prompt's fault` = the retrospective named the prompt as the cause.", "",
            "| Writer task type | Writer model | Prompts | Held | Short | Prompt's fault | Unrated |",
            "|---|---|---|---|---|---|---|"]
    for (task, model), w in sorted(writers.items()):
        out.append(f"| {task} | {model} | {w['n']} | {w['held']} | {w['short']} | {w['prompt']} | {w['unrated']} |")
    (home / "records/table.md").write_text("\n".join(out) + "\n")


PAGE_CSS = """:root{--bg:#f6f7f9;--fg:#1b2330;--mut:#5d6878;--card:#fff;--line:#d5dbe3;--acc:#1f6fb4;--bad:#b3261e;--ok:#3d7a3a}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#12161c;--fg:#e4e8ee;--mut:#9aa5b4;--card:#1a2029;--line:#2e3846;--acc:#6aaee8;--bad:#f28b82;--ok:#7fc07a;color-scheme:dark}}
:root[data-theme="dark"]{--bg:#12161c;--fg:#e4e8ee;--mut:#9aa5b4;--card:#1a2029;--line:#2e3846;--acc:#6aaee8;--bad:#f28b82;--ok:#7fc07a;color-scheme:dark}
body{background:var(--bg);color:var(--fg);font:15px/1.45 system-ui,sans-serif;margin:0}
main{max-width:820px;margin:0 auto;padding:20px 16px 48px}
h1{font-size:1.4rem;margin:0} h2{font-size:1.05rem;margin:24px 0 8px} .sub,small{color:var(--mut)}
details.s,.msg{background:var(--card);border:1px solid var(--line);border-radius:8px;margin:8px 0;padding:8px 12px}
.msg.tool{border-left:3px solid var(--acc)} .msg.err{border-left:3px solid var(--bad)} .msg.say{border-left:3px solid var(--ok)}
summary{cursor:pointer} .sid{font-weight:600} .role{color:var(--mut)} .model{color:var(--acc);font-size:.9em}
.st{font-size:.8em;border:1px solid var(--line);border-radius:99px;padding:0 7px} .st.bad{color:var(--bad);border-color:var(--bad)}
.oc{font-size:.8em;border-radius:99px;padding:0 7px;border:1px solid} .oc.held{color:var(--ok)} .oc.rework,.oc.failed{color:var(--bad)}
pre{white-space:pre-wrap;word-break:break-word;background:var(--bg);padding:8px;border-radius:6px;font-size:.82em;max-height:420px;overflow:auto;margin:4px 0}
table{border-collapse:collapse;width:100%;font-size:.88em} td,th{border-bottom:1px solid var(--line);padding:4px 6px;text-align:left;vertical-align:top}
.wrap{overflow-x:auto} code{font-size:.88em;word-break:break-all} ul{margin:4px 0;padding-left:20px} a{color:var(--acc)}
.kids{margin-left:14px;padding-left:8px;border-left:2px solid var(--line)}
.task{margin:2px 0} .ic{font-weight:700} .ic.ok{color:var(--ok)} .ic.bad{color:var(--bad)} .ic.run{color:var(--acc)} .ic.pause{color:var(--bad)}
details.s.bad{border-color:var(--bad)} .ts{color:var(--mut);font-family:ui-monospace,monospace} .sec{margin:10px 0} .lbl{font-size:.75em;text-transform:uppercase;letter-spacing:.05em;color:var(--mut);font-weight:600}"""


def request_of(run: Path, sid: str) -> dict:
    """The request a session was started from (kept by the launcher in logs/requests/)."""
    for f in (run / "logs/requests").glob(f"*--{sid}.yaml"):
        try:
            d = yaml.safe_load(f.read_text())
            return d if isinstance(d, dict) else {}
        except yaml.YAMLError:
            return {}
    return {}


def build_session_page(run: Path, sid: str, status: dict) -> None:
    """logs/sessions/<sid>.html: the prompt and the whole conversation, from the transcript.
    Rebuilt only when the transcript is newer than the page."""
    from html import escape as h
    log = run / "logs" / f"{sid}.jsonl"
    out = run / "logs/sessions" / f"{sid}.html"
    if not log.is_file() or out.is_file() and out.stat().st_mtime >= max(log.stat().st_mtime, Path(__file__).stat().st_mtime):
        return   # rebuilt when the transcript or this page's code changes
    out.parent.mkdir(parents=True, exist_ok=True)

    def cut(text: str, n: int) -> str:
        return text if len(text) <= n else text[: n // 3] + f"\n... [{len(text) - n} chars cut] ...\n" + text[-2 * n // 3:]

    req = request_of(run, sid)
    parts = []
    open_tool: dict[str, int] = {}   # tool_use id -> its part, so a result joins its own call
    called_at: dict[str, float] = {}
    t0: list[float] = []

    def when(ev: dict) -> float | None:
        ts = ev.get("timestamp")
        if not ts:
            return None
        try:
            from datetime import datetime
            t = datetime.fromisoformat(str(ts).replace("Z", "+00:00")).timestamp()
        except ValueError:
            return None
        if not t0:
            t0.append(t)
        return t

    def stamp(t: float | None) -> str:
        if t is None:
            return ""
        el = int(t - t0[0])
        return f'<small class="ts">{time.strftime("%H:%M:%S", time.localtime(t))} · +{el // 60}:{el % 60:02d}</small> '
    for line in log.read_text(errors="replace").splitlines():
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(ev, dict):
            continue
        at = when(ev)
        if ev.get("type") == "result":
            parts.append(f'<div class="msg say">{stamp(at)}<b>Result</b> <small>{h(str(ev.get("subtype")))} · '
                         f'${call_cost(ev):.3f} · {int(ev.get("num_turns") or 0)} turns</small>'
                         f'<pre>{h(cut(str(ev.get("result") or ""), 20000))}</pre></div>')
            continue
        msg = ev.get("message")
        content = msg.get("content") if isinstance(msg, dict) else None
        if not isinstance(content, list):
            continue
        for c in content:
            if not isinstance(c, dict):
                continue
            t = c.get("type")
            if t == "text" and ev.get("type") == "assistant" and str(c.get("text") or "").strip():
                parts.append(f'<div class="msg say">{stamp(at)}<pre>{h(cut(str(c["text"]), 20000))}</pre></div>')
            elif t == "thinking" and str(c.get("thinking") or "").strip():
                parts.append(f'<details class="msg"><summary>{stamp(at)}<small>thinking</small></summary><pre>{h(cut(str(c["thinking"]), 20000))}</pre></details>')
            elif t == "tool_use":
                open_tool[str(c.get("id"))] = len(parts)
                if at is not None:
                    called_at[str(c.get("id"))] = at
                inp = c.get("input") if isinstance(c.get("input"), dict) else {}
                main = inp.get("command") or inp.get("file_path") or inp.get("pattern") or inp.get("description") or ""
                rest = {k: v for k, v in inp.items() if k not in ("command", "file_path")}
                more = f"<details><summary><small>input</small></summary><pre>{h(cut(json.dumps(rest, indent=1), 12000))}</pre></details>" if rest else ""
                parts.append(f'<div class="msg tool">{stamp(at)}<b>{h(str(c.get("name")))}</b> <code>{h(cut(str(main), 3000))}</code>{more}')
            elif t == "tool_result":
                res = c.get("content")
                if isinstance(res, list):
                    res = "\n".join(str(x.get("text", "")) for x in res if isinstance(x, dict))
                err = " (error)" if c.get("is_error") else ""
                began = called_at.pop(str(c.get("tool_use_id")), None)
                took = f" · took {int(at - began)}s" if at is not None and began is not None else ""
                body = f"<details><summary>{stamp(at)}<small>result{err}{took}</small></summary><pre>{h(cut(str(res), 12000))}</pre></details>"
                i = open_tool.pop(str(c.get("tool_use_id")), None)
                if i is None:
                    parts.append(f'<div class="msg tool">{body}')
                    i = len(parts) - 1
                else:
                    parts[i] += body
                if err:
                    parts[i] = parts[i].replace('<div class="msg tool">', '<div class="msg tool err">', 1)
    parts = [p + "</div>" if p.startswith('<div class="msg tool') else p for p in parts]
    head = (f"{h(str(status.get('role') or ''))} · {h(str(status.get('model') or ''))} · "
            f"${float(status.get('cost_usd') or 0):.2f} of ${float(status.get('budget_usd') or 0):.2f} · "
            f"from {h(str(status.get('parent') or '?'))} · {h(str(status.get('stop') or status.get('state') or ''))}")
    prompt = str(req.get("prompt") or "")
    why = str(req.get("reason") or status.get("reason") or "")
    page = f"""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{h(sid)} transcript</title><style>{PAGE_CSS}</style><main>
<p><a href="../timeline.html">← timeline</a></p><h1>{h(sid)}</h1><p class="sub">{head}</p>
<h2>Prompt it was given</h2><pre>{h(prompt) or "(not recorded)"}</pre>
<h2>Why it was started</h2><pre>{h(why)}</pre>
<h2>Conversation</h2>{''.join(parts) or '<p class="sub">No transcript yet.</p>'}
</main>"""
    out.write_text(page)


def history_files(run: Path) -> dict[str, list[tuple[str, str]]]:
    """Session id -> [(git status letter, artifact path)] from the snapshot commit after it."""
    out: dict[str, list[tuple[str, str]]] = {}
    if not (run / "history.git").is_dir():
        return out
    r = git("--git-dir=/h", "log", "--reverse", "--name-status", "--format=@@%s",
            mounts=["-v", f"{run / 'history.git'}:/h:ro"], check=False)
    sid = None
    for line in r.stdout.decode(errors="replace").splitlines():
        if line.startswith("@@"):
            sid = line[2:].split(" ", 1)[0]
        elif line.strip() and sid:
            parts = line.split("\t")
            if len(parts) >= 2:
                out.setdefault(sid, []).append((parts[0][0], parts[-1]))
    return out


def build_timeline(run: Path) -> None:
    """logs/timeline.html: every session and job of the run in start order, with who
    started it, role, model, budget, cost, why, what it wrote and how it ended, plus the
    run's decisions and the user's approvals. A view of the records; it judges nothing.
    In logs/, so no session can read or change it."""
    from html import escape as h
    home = run.resolve().parent
    stats: dict[str, dict] = {}
    for st in (run / "status").glob("*.json"):
        if st.name in NOT_SESSIONS:
            continue
        try:
            d = json.loads(st.read_text())
        except json.JSONDecodeError:
            continue
        if "started_at" not in d:   # sessions from before started_at was recorded: when its transcript was created
            log = next((q for q in (run / "logs" / f"{st.stem}.jsonl", run / "logs" / f"{st.stem}.job.log") if q.is_file()), st)
            d["started_at"] = getattr(log.stat(), "st_birthtime", log.stat().st_mtime)
        stats[st.stem] = d
    facts = {}
    for line in (home / "records/sessions.jsonl").read_text().splitlines() if (home / "records/sessions.jsonl").is_file() else []:
        try:
            f = json.loads(line)
        except json.JSONDecodeError:
            continue
        if f.get("run") == run.name:
            facts[f.get("session")] = f
    outcomes = {}
    oc = home / "records/notes" / f"{run.name}.outcomes.jsonl"
    for line in oc.read_text().splitlines() if oc.is_file() else []:
        try:
            o = json.loads(line)
            outcomes[str(o["session"])] = o
        except (json.JSONDecodeError, KeyError, TypeError):
            continue
    files = history_files(run)
    teams = json.loads((run / "status/teams.json").read_text()) if (run / "status/teams.json").is_file() else {}

    def artifact(rel: str) -> str:
        p = run / rel
        if not p.is_file() or p.stat().st_size > 200_000:
            return ""
        return p.read_text(errors="replace")

    def title(text: str, rel: str) -> str:
        for ln in text.splitlines():
            if ln.startswith("# "):
                return ln[2:].strip()
        return rel.split("/")[-1]

    def money(x: object) -> str:
        try:
            return f"${float(x):.2f}"
        except (TypeError, ValueError):
            return "?"

    order = sorted(stats, key=lambda s: float(stats[s].get("started_at") or 0))
    total = sum(float(d.get("cost_usd") or 0) for d in stats.values())
    models: dict[str, list[float]] = {}
    for d in stats.values():
        if d.get("model"):
            models.setdefault(str(d["model"]), []).append(float(d.get("cost_usd") or 0))
    def short_model(m: object) -> str:
        mm = re.match(r"claude-([a-z]+)-(\d+)-(\d+)", str(m or ""))
        return f"{mm.group(1).title()} {mm.group(2)}.{mm.group(3)}" if mm else str(m or "")

    def gist(text: str) -> str:
        """The first sentence of a prompt, as the one-line task."""
        t = " ".join(str(text).split())
        sentences = re.split(r"(?<=[.!?])\s+", t)
        skip = re.compile(r"^(You are|You were|You're|Your role)\b", re.I)
        t = next((x for x in sentences if not skip.match(x)), sentences[0] if sentences else t)
        return t if len(t) <= 180 else t[:177] + "..."

    def reads_of(sid: str) -> list[str]:
        """What the session looked at, from its transcript: files it read, paths it listed or searched."""
        log = run / "logs" / f"{sid}.jsonl"
        seen: list[str] = []
        if not log.is_file():
            return seen
        for line in log.read_text(errors="replace").splitlines():
            if '"tool_use"' not in line:
                continue
            try:
                ev = json.loads(line)
            except json.JSONDecodeError:
                continue
            msg = ev.get("message") if isinstance(ev, dict) else None
            for c in (msg.get("content") if isinstance(msg, dict) else None) or []:
                if not isinstance(c, dict) or c.get("type") != "tool_use" or not isinstance(c.get("input"), dict):
                    continue
                inp = c["input"]
                paths = [inp.get("file_path")] if c.get("name") == "Read" else []
                if c.get("name") == "Bash" and re.match(r"\s*(cat|head|tail|sed -n|less|ls|find|grep|wc)\b", str(inp.get("command") or "")):
                    paths += re.findall(r"/(?:ceres|aule)/[\w./*-]+", str(inp.get("command")))
                for p in paths:
                    p = re.sub(r"^/(?:ceres|aule)/", "", str(p or "")).rstrip("/")
                    if p and not p.startswith(("requests", "status")) and p not in seen:
                        seen.append(p)
        return seen

    kids: dict[str, list[str]] = {}
    for sid in order:
        parent = str(stats[sid].get("parent") or "user")
        kids.setdefault(parent if parent in stats else "user", []).append(sid)

    def run_time(sid: str, d: dict) -> str:
        """started HH:MM · took N min, or running N min (since HH:MM)."""
        began, out = d.get("started_at"), []
        if began:
            clock = time.strftime("%H:%M", time.localtime(float(began)))
            if d.get("state") == "running":
                return f"<b>running {int((time.time() - float(began)) / 60)} min</b> (since {clock})"
            out.append(f"started {clock}")
        mins = facts.get(sid, {}).get("minutes")
        if mins is not None:
            out.append(f"took {mins} min")
        elif d.get("state") == "finished" and began:
            # Jobs (and sessions without a record): from finished_at, else when their log was last written.
            end = d.get("finished_at")
            if not end:
                log = next((q for q in (run / "logs" / f"{sid}.job.log", run / "logs" / f"{sid}.jsonl") if q.is_file()), None)
                end = log.stat().st_mtime if log else None
            if end:
                secs = max(0, float(end) - float(began))
                out.append(f"took {secs / 60:.1f} min" if secs >= 60 else f"took {int(secs)}s")
        return " · ".join(out)

    def card(sid: str, level: int) -> str:
        d, f, o = stats[sid], facts.get(sid, {}), outcomes.get(sid)
        state = str(d.get("state") or "")
        stop = str(d.get("stop") or "")
        is_job = d.get("kind") == "job"
        if state == "running":
            icon, cls = "⏳", "run"
        elif state == "waiting-limit":
            icon, cls = "⏸", "pause"
        elif state == "refused" or "lost" in stop or "killed" in stop or (stop and stop != "success") or (is_job and d.get("exit_code")):
            icon, cls = "✗", "bad"
        else:
            icon, cls = "✓", "ok"
        req = request_of(run, sid)
        role_name = "job (no network)" if is_job else Path(str(d.get("role") or req.get("role") or "?")).stem
        prompt = str(req.get("prompt") or (d.get("command") if is_job else "") or "")
        line3 = [] if is_job else [short_model(d.get("model") or req.get("model")),
                                   f"{money(d.get('cost_usd'))} of {money(d.get('budget_usd') or req.get('budget_usd'))}"]
        timing = run_time(sid, d)
        if timing:
            line3.append(timing)
        if f.get("trial"):
            line3.append("trial")
        if d.get("team") and d.get("team") != "run":
            line3.append(f"team {h(str(d['team']))}")
        rating = f' <span class="oc {h(str(o.get("outcome")))}">{h(str(o.get("outcome")))}</span>' if o else ""
        resumes = d.get("resumes_epoch")
        status_word = {"run": "", "bad": h(stop or state or "failed"), "ok": "",
                       "pause": "<b>paused for the plan's usage limit, resumes " +
                                (time.strftime("%H:%M", time.localtime(float(resumes))) if resumes else h(str(d.get("resumes_at") or "?"))) +
                                "</b>"}[cls]
        summary = (f'<span class="ic {cls}">{icon}</span> <b>{h(role_name)}</b> <small>{h(sid)}</small>{rating}'
                   f'<div class="task">{h(gist(prompt)) if prompt else "<i>no prompt recorded</i>"}</div>'
                   f'<small>{" · ".join(line3)}{(" · " + status_word) if status_word else ""}</small>')
        sec = []
        asker = str(d.get("parent") or "user")
        sec.append(f'<div class="sec"><div class="lbl">Asked by {h(asker)}</div><pre>{h(prompt[:8000]) or "(not recorded)"}</pre></div>')
        if state == "refused":
            sec.append(f'<div class="sec"><div class="lbl">Refused by the launcher</div><pre>{h(str(d.get("reason")))}</pre></div>')
        reads = reads_of(sid)
        if reads:
            shown = "".join(f"<li><code>{h(p)}</code></li>" for p in reads[:40])
            more = f"<li><small>and {len(reads) - 40} more</small></li>" if len(reads) > 40 else ""
            sec.append(f'<div class="sec"><div class="lbl">Read ({len(reads)})</div><ul>{shown}{more}</ul></div>')
        made = []
        for letter, rel in files.get(sid, []):
            text = artifact(f"artifacts/{rel}")
            verb = {"A": "new", "M": "changed", "D": "deleted"}.get(letter, letter)
            if text:
                made.append(f"<li><details><summary>{verb} <code>{h(rel)}</code>: {h(title(text, rel))}</summary><pre>{h(text[:6000])}</pre></details></li>")
            else:
                made.append(f"<li>{verb} <code>{h(rel)}</code></li>")
        if d.get("repo_note"):
            made.append(f"<li>repo <code>{h(str(d.get('repo') or ''))}</code>: {h(str(d['repo_note']))}</li>")
        started = kids.get(sid, [])
        if started:
            made.append(f"<li>started {len(started)}: {h(', '.join(started))} (below)</li>")
        if made:
            sec.append(f'<div class="sec"><div class="lbl">Produced</div><ul>{"".join(made)}</ul></div>')
        final = str(d.get("final") or d.get("output") or "")
        if final:
            sec.append(f'<div class="sec"><div class="lbl">{"Output" if is_job else "Answered"}</div><pre>{h(final[:6000])}</pre></div>')
        why = str(req.get("reason") or d.get("reason") or "")
        extra = []
        if why:
            extra.append(f"<details><summary><small>Why this role, model and budget</small></summary><pre>{h(why)}</pre></details>")
        if (run / "logs" / f"{sid}.jsonl").is_file():
            build_session_page(run, sid, d)
            extra.append(f'<p><a href="sessions/{h(sid)}.html">Step-by-step conversation →</a></p>')
        if o and o.get("evidence"):
            extra.append(f"<p><small>Rated {h(str(o.get('outcome')))}: {h(str(o['evidence']))}</small></p>")
        html_ = f'<details class="s {cls}" id="s-{h(sid)}"><summary>{summary}</summary>{"".join(sec)}{"".join(extra)}</details>'
        if started:
            html_ += f'<div class="kids">{"".join(card(k, level + 1) for k in started)}</div>'
        return html_

    stewards = [sid for sid in order if str(stats[sid].get("role")) == STEWARD]
    rows = [card(sid, 0) for sid in kids.get("user", []) if sid not in stewards]
    steward_rows = []
    for sid in stewards:
        d = stats[sid]
        timing = run_time(sid, d)
        dec = run / "artifacts/decision" / f"{sid}.md"
        body = (f'<pre>{h(dec.read_text(errors="replace")[:6000])}</pre>' if dec.is_file()
                else f'<p class="sub">{"deciding now" if d.get("state") == "running" else "no decision written"}</p>')
        link = f'<p><a href="sessions/{h(sid)}.html">Step-by-step conversation →</a></p>' if (run / "logs" / f"{sid}.jsonl").is_file() else ""
        if (run / "logs" / f"{sid}.jsonl").is_file():
            build_session_page(run, sid, d)
        steward_rows.append(f'<details class="s" id="s-{h(sid)}"{" open" if sid == stewards[-1] else ""}><summary><b>{h(sid)}</b> '
                            f'<small>{h(short_model(d.get("model")))} · {money(d.get("cost_usd"))} of {money(d.get("budget_usd"))} · {timing} · started by the launcher</small>'
                            f'</summary>{body}{link}</details>')
    steward_html = ("<h2>Steward checks</h2><p class=\"sub\">Independent of the lead: the launcher wakes the steward, "
                    "which judges whether the run is progressing. Its decisions bind the lead.</p>" + "".join(steward_rows)) if stewards else ""
    running = sum(1 for d in stats.values() if d.get("state") == "running")

    def newest(kind: str) -> tuple[str, str]:
        """The most recently changed file of an artifact kind: (path, text)."""
        d = run / "artifacts" / kind
        fs = sorted((f for f in d.rglob("*") if f.is_file()), key=lambda f: f.stat().st_mtime) if d.is_dir() else []
        if not fs:
            return "", ""
        return str(fs[-1].relative_to(run)), fs[-1].read_text(errors="replace")[:30000]

    rel_file = run / "status/release.json"
    released = []
    if rel_file.is_file():
        try:
            r = json.loads(rel_file.read_text())
            owner = r.get("owner", "")
            names = list((r.get("repos") or {}).values()) or ([r["repo"]] if r.get("repo") else [])
            released = [f'<a href="https://github.com/{h(owner)}/{h(n)}">github.com/{h(owner)}/{h(n)}</a>' for n in names]
        except (json.JSONDecodeError, KeyError, TypeError):
            pass
    acc_path, acc = newest("acceptance")
    vm = re.search(r"verdict\W*\s*([^\n]{1,200})", acc, re.I) if acc else None
    verdict = vm.group(1).replace("**", "").strip(" #") if vm else (title(acc, acc_path) if acc else "")
    try:
        cap = float((yaml.safe_load((run / "policy/limits.yaml").read_text()) or {}).get("run_usd_max") or 0)
    except (yaml.YAMLError, OSError, TypeError, ValueError):
        cap = 0.0
    facts_line = [f"{money(total)} of {money(cap)} spent" if cap else f"{money(total)} spent", f"{len(order)} sessions"]
    rf = run / "status/run.json"
    if rf.is_file():
        try:
            r = json.loads(rf.read_text())
            facts_line.append(f"{r.get('elapsed_minutes')} min so far")
            spent = float(r.get("spent_since_main_moved_usd") or 0)
            mins = float(r.get("minutes_since_main_moved") or 0)
            facts_line.append(f"since main moved: ${spent:.2f}, {mins:.0f} min, {r.get('builds_since_main_moved')} builds")
        except (json.JSONDecodeError, TypeError, ValueError):
            pass
    plan = run / "status/plan.json"
    if plan.is_file():
        try:
            pl = json.loads(plan.read_text())
            for name, w in (pl.get("windows") or {}).items():
                used = w.get("used")
                when = time.strftime("%a %H:%M", time.localtime(float(w["resets_at"]))) if w.get("resets_at") else "?"
                facts_line.append(f"plan {name.replace('_', '-')}: {round(100 * float(used)) if used is not None else '?'}% used, resets {when}")
            if pl.get("paused_until") and float(pl["paused_until"]) > time.time():
                facts_line.append(f"<b>paused for the plan limit until {time.strftime('%H:%M', time.localtime(float(pl['paused_until'])))}</b>")
        except (json.JSONDecodeError, TypeError, ValueError, KeyError):
            pass
    if running:
        facts_line.append(f"{running} running now")
    result = []
    if verdict:
        result.append(f"<b>Acceptance:</b> {h(verdict)}")
    if released:
        result.append("<b>Shipped:</b> " + ", ".join(released) + " (private)")
    if not result:
        result.append("<b>Not accepted yet.</b>")
    over = []
    for label, kind, opened in (("The idea", "idea", True), ("Brief (intake's restatement)", "brief", False),
                                ("Approved criteria", "criteria-ledger-final", False), ("Panel votes", "decision/panel.md", False),
                                ("Team plan", "org", False), ("Acceptance", "acceptance", False), ("Release", "release", False)):
        if kind.endswith(".md"):
            f = run / "artifacts" / kind
            path, text = (str(f.relative_to(run)), f.read_text(errors="replace")[:30000]) if f.is_file() else ("", "")
        else:
            path, text = newest(kind)
        if kind == "criteria-ledger-final" and not text:
            path, text = newest("criteria-ledger")
            label = "Criteria (draft, not approved yet)"
        if text:
            over.append(f'<details class="s" id="o-{h(kind)}"{" open" if opened else ""}><summary><b>{h(label)}</b> <small>{h(path)}</small></summary><pre>{h(text)}</pre></details>')
    lim = run / "policy/limits.yaml"
    if lim.is_file():
        over.append(f'<details class="s" id="o-limits"><summary><b>Your limits</b> <small>policy/limits.yaml</small></summary><pre>{h(lim.read_text())}</pre></details>')
    paused = [x for x in stats.values() if x.get("state") == "waiting-limit"]
    if paused:
        when = max(float(x.get("resumes_epoch") or 0) for x in paused)
        result.insert(0, f"<b>⏸ Paused: the plan's usage limit is reached. {len(paused)} session(s) resume "
                         f"{'at ' + time.strftime('%H:%M', time.localtime(when)) if when else 'when it resets'}, where they left off.</b>")
    overview = f'<div class="msg say"><p style="margin:0">{"<br>".join(result)}</p><small>{" · ".join(facts_line)}</small></div>' + "".join(over)
    appr = ""
    adir = run / "policy/approvals"
    for p in sorted(adir.glob("*")) if adir.is_dir() else []:
        appr += f"<details><summary>{h(p.name)}</summary><pre>{h(p.read_text(errors='replace')[:4000])}</pre></details>"
    team_rows = "".join(f"<tr><td>{h(n)}</td><td>{h(str(t.get('parent') or '—'))}</td><td>{h(str(t.get('lead')))}</td>"
                        f"<td>{money(t.get('budget_usd'))}</td><td>{money(t.get('left_usd'))}</td><td>{h(', '.join(map(str, t.get('writes') or [])))}</td></tr>"
                        for n, t in teams.items())
    model_rows = "".join(f"<tr><td>{h(m)}</td><td>{len(c)}</td><td>{money(sum(c))}</td></tr>" for m, c in sorted(models.items()))
    page = f"""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{h(run.name)} timeline</title>
<style>{PAGE_CSS}</style><main>
<h1>{h(run.name)}</h1>
<p class="sub">updated {time.strftime('%H:%M')}</p>
{overview}
{steward_html}
<h2>Sessions</h2>
<p class="sub">Who started whom, top to bottom. Each card: what it was asked, what it read,
what it produced, and its answer. ✓ done · ⏳ running · ✗ failed or refused.</p>
{''.join(rows)}
<h2>Models used</h2><div class="wrap"><table><tr><th>Model</th><th>Sessions</th><th>Spent</th></tr>{model_rows}</table></div>
<h2>Teams</h2><div class="wrap"><table><tr><th>Team</th><th>Parent</th><th>Lead</th><th>Budget</th><th>Left</th><th>Writes</th></tr>{team_rows}</table></div>
<h2>Your approvals</h2>{appr or '<p class="sub">None yet.</p>'}
</main>"""
    (run / "logs").mkdir(exist_ok=True)
    (run / "logs/timeline.html").write_text(page)


# ---- starting from existing code (start --from) ----------------------------------------------------------
SOURCE_RE = re.compile(r"^(?:(?P<name>[a-z0-9][a-z0-9-]{0,62})=)?(?P<kind>run|github|path):(?P<what>[^@\s]+)(?:@(?P<ref>[A-Za-z0-9._/-]+))?$")


def _repo_name(raw: str) -> str:
    name = re.sub(r"[^a-z0-9-]+", "-", raw.lower()).strip("-")[:63]
    if not ID_RE.match(name):
        raise Refused(f"can't make a repo name from {raw!r}: give one as NAME=SOURCE")
    return name


def import_sources(run: Path, sources: list[str]) -> dict:
    """Copy existing code into a new run's repos/ as-is (its history, the ref as main), before any session.
    run:RUN[/REPO]   an earlier run in this home: that repo's main (every repo if none named), plus the run's
                     ledger, decisions and acceptance under artifacts/earlier/RUN/, read-only to every session
    github:OWNER/NAME a GitHub repo (its default branch), fetched with the user's token by the launcher only
    path:/DIR        a git repository on this machine
    Each may end in @REF (a branch) and start with NAME= (the repo's name in this run).
    Writes status/sources.json: per repo, where it came from and the commit it started at."""
    home = run.resolve().parent
    out: dict[str, dict] = {}
    plan: list[tuple[str, str, str, str | None, str | None]] = []   # name, kind, what, ref, earlier repo
    for src in sources:
        m = SOURCE_RE.match(src.strip())
        if not m:
            raise Refused(f"bad source {src!r}: run:RUN[/REPO], github:OWNER/NAME or path:/DIR, each optionally @REF and NAME=")
        kind, what, ref, name = m["kind"], m["what"], m["ref"], m["name"]
        if kind == "run":
            prev_name, _, only = what.partition("/")
            prev = home / prev_name
            if (not re.match(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$", prev_name) or not (prev / "repos").is_dir()
                    or prev.resolve() == run.resolve()):
                raise Refused(f"no earlier run {prev_name!r} with repos in {home}")
            repos = [only] if only else sorted(p.name[:-4] for p in (prev / "repos").glob("*.git"))
            if not repos or not all((prev / "repos" / f"{r}.git").is_dir() for r in repos):
                raise Refused(f"run {prev_name!r} has no repo {only!r}" if only else f"run {prev_name!r} has no repos")
            if name and len(repos) > 1:
                raise Refused(f"NAME= needs one repo: run:{prev_name}/REPO")
            plan += [(name or r, "run", f"{prev_name}/{r}", ref, prev_name) for r in repos]
        elif kind == "github":
            if not LEARNING_REPO_RE.match(what):
                raise Refused(f"bad GitHub repo {what!r}: OWNER/NAME")
            plan.append((name or _repo_name(what.split("/")[1]), "github", what, ref, None))
        else:
            p = Path(what).expanduser()
            if not p.is_absolute() or not p.is_dir():
                raise Refused(f"no folder {what!r} (give an absolute path)")
            plan.append((name or _repo_name(p.name), "path", str(p.resolve()), ref, None))
    names = [n for n, *_ in plan]
    if len(set(names)) != len(names):
        raise Refused(f"two sources would both be repo {sorted({n for n in names if names.count(n) > 1})}: name them NAME=SOURCE")
    for n in names:
        _repo_name(n)
        if (run / "repos" / f"{n}.git").exists():
            raise Refused(f"repo {n!r} already exists in this run: --from is only for a run's first start")
    for name, kind, what, ref, earlier in plan:
        bare = run / "repos" / f"{name}.git"
        bare.mkdir(parents=True)
        git("init", "--quiet", "--bare", "--initial-branch=main", "/repo", mounts=["-v", f"{bare.resolve()}:/repo"])
        want = f"refs/heads/{ref}" if ref else ("refs/heads/main" if kind == "run" else "HEAD")
        branch = ref
        try:
            if kind == "github":
                if not GITHUB_TOKEN_FILE.is_file():
                    raise Refused(f"github: sources need the GitHub token ({GITHUB_TOKEN_FILE})")
                url = f'"https://x-access-token:$GH_TOKEN@github.com/{what}.git"'
                _, out_ = _github_git(bare, f"git --git-dir=/h ls-remote --symref {url} HEAD; "
                                            f"git --git-dir=/h fetch --quiet --no-tags {url} +{want}:refs/heads/main")
                if "fatal" in out_.lower() or "error" in out_.lower():
                    raise Refused(f"could not fetch github.com/{what}: {out_.strip()[-300:]}")
                hm = re.search(r"ref: refs/heads/(\S+)\s+HEAD", out_)
                branch = branch or (hm.group(1) if hm else None)
            else:
                src_dir = (home / earlier / "repos" / f"{what.split('/')[1]}.git") if kind == "run" else Path(what)
                r = git("--git-dir=/repo", "fetch", "--quiet", "--no-tags", "/src", f"+{want}:refs/heads/main",
                        mounts=["-v", f"{bare.resolve()}:/repo", "-v", f"{src_dir.resolve()}:/src:ro"], check=False)
                if r.returncode != 0:
                    raise Refused(f"could not read {kind}:{what}{'@' + ref if ref else ''}: {r.stderr.decode().strip()[-300:]}")
                if kind == "path" and not ref:
                    hb = git("-C", "/src", "symbolic-ref", "--short", "HEAD", mounts=["-v", f"{src_dir.resolve()}:/src:ro"], check=False)
                    branch = hb.stdout.decode().strip() or None
        except Refused:
            shutil.rmtree(bare)
            raise
        commit = git("--git-dir=/repo", "rev-parse", "main", mounts=["-v", f"{bare.resolve()}:/repo:ro"]).stdout.decode().strip()
        out[name] = {"source": f"{kind}:{what}", "kind": kind, "ref": branch or ("main" if kind == "run" else None), "commit": commit}
        if kind == "github":
            out[name]["github"] = what
        if earlier:
            out[name]["earlier_run"] = earlier
    for earlier in sorted({e for *_, e in plan if e}):
        for k in EARLIER_KINDS:
            src = home / earlier / "artifacts" / k
            if src.is_dir():
                shutil.copytree(src, run / EARLIER / earlier / k, dirs_exist_ok=True)
    (run / "status").mkdir(parents=True, exist_ok=True)
    (run / "status/sources.json").write_text(json.dumps({"repos": out}, indent=1))
    return out


def init_home(home: Path) -> None:
    """The shared library and records every run in HOME uses. Safe to repeat: it never overwrites practice,
    adopted roles or records; only library/seed/ is recopied from this repo's roles/."""
    for d in ("library/seed", "library/roles", "library/process/history", "records/notes"):
        (home / d).mkdir(parents=True, exist_ok=True)
    practice = home / "library/process/practice.md"
    if not practice.exists():   # first run only: agents own it from then on
        learned = REPO / "learned"
        if (learned / "practice.md").is_file():   # what agents learned elsewhere, snapshotted into this repo
            shutil.copy(learned / "practice.md", practice)
            for f in sorted((learned / "roles").glob("*.yaml")):
                if not (home / "library/roles" / f.name).exists():
                    shutil.copy(f, home / "library/roles" / f.name)
            if (learned / "table.md").is_file():
                shutil.copy(learned / "table.md", home / "records/notes/learned-table.md")
            first = (learned / "README.md").read_text().splitlines() if (learned / "README.md").is_file() else []
            (home / "records/notes/learned-start.md").write_text(
                "This home started from the learned/ snapshot shipped with Ceres: "
                + next((x for x in first if "snapshotted" in x), "version unknown") + "\n")
        else:
            shutil.copy(REPO / "runtime/bootstrap/practice.md", practice)
    (home / "records/sessions.jsonl").touch()
    build_table(home)
    # Recopy the seeds without a moment where one is missing: two runs starting at once both do this, and a
    # session may be reading them. Each file is replaced in one step; only files gone from roles/ are removed.
    seed = home / "library/seed"
    names = {f.name for f in (REPO / "roles").iterdir()}
    for f in (REPO / "roles").iterdir():
        fd, tmp = tempfile.mkstemp(dir=seed, prefix=f".{f.name}.")
        os.close(fd)
        shutil.copy(f, tmp)
        os.replace(tmp, seed / f.name)
    for f in seed.iterdir():
        if f.name not in names and not f.name.startswith("."):
            f.unlink(missing_ok=True)


LEARNED_RULES_START = "## The shape"   # practice.md: what comes before it is the librarians' dated log


def snapshot_learned(home: Path, out: Path) -> str:
    """Copy what agents learned (HOME's practice rules, adopted roles and records/table.md) to OUT, for a
    fresh home elsewhere. Leaves out the librarians' log, old versions, notes and session facts. Copies only;
    the agents' library is not changed."""
    practice = (home / "library/process/practice.md").read_text()
    i = practice.find("\n" + LEARNED_RULES_START)
    if i < 0:
        raise SystemExit(f"learned: no {LEARNED_RULES_START!r} section in {home}/library/process/practice.md")
    m = re.search(r"\bv(\d+) adopted", practice[:i])
    version = f"v{m[1]}" if m else "unknown version"
    day = datetime.now().strftime("%Y-%m-%d")
    if out.exists():
        shutil.rmtree(out)
    (out / "roles").mkdir(parents=True)
    (out / "practice.md").write_text(
        f"# Current practice\n\nPractice {version}, snapshotted {day} from another Ceres home: what its agents "
        "learned. Agent-owned: changed only by the librarian through a `process-proposal` and a trial "
        "(`library/seed/process.md`, \"How practice changes\"). It sits on the floor in `library/seed/process.md`; "
        "it can add to it, never remove from it. Run names below are where a rule was learned; their artifacts "
        "and notes are not in this home.\n" + practice[i:])
    roles = sorted((home / "library/roles").glob("*.yaml"))
    for f in roles:
        shutil.copy(f, out / "roles" / f.name)
    table = home / "records/table.md"
    if table.is_file():
        shutil.copy(table, out / "table.md")
    (out / "README.md").write_text(
        f"# Learned\n\nWhat Ceres's agents learned, snapshotted {day}: practice {version} (rules only), "
        f"{len(roles)} adopted roles and the records table (cost and outcome by task type and model).\n\n"
        "A fresh home with no learning repo starts from these instead of `runtime/bootstrap/practice.md`; the "
        "table goes to `records/notes/learned-table.md`. Not edited by hand: refresh with\n"
        "`uv run runtime/launcher.py learned HOME`. Left out: the librarians' log, old versions, run notes and "
        "session facts.\n\nA home that already has its own practice is never overwritten: its librarian reads a newer "
        "snapshot at `/ceres/learned` and adopts lessons from it only through a trial.\n")
    return f"learned: practice {version}, {len(roles)} roles" + (", table" if table.is_file() else "") + f" -> {out}"


def init(run: Path) -> None:
    for d in ("policy/approvals", "artifacts", "requests/user", "status", "logs", "workspaces", "homes"):
        (run / d).mkdir(parents=True, exist_ok=True)
    init_home(run.resolve().parent)
    hist = run / "history.git"
    if not hist.exists():
        hist.mkdir()
        git("init", "--quiet", "--bare", "--initial-branch=main", "/h", mounts=["-v", f"{hist.resolve()}:/h"])
    (run / "repos").mkdir(exist_ok=True)


def user_request(run: Path, sid: str, role: str, model: str, budget: str, prompt: str, reason: str,
                 read_repos: list[str] | None = None) -> None:
    f = run / "requests/user" / f"{sid}.yaml"
    req: dict[str, object] = {"role": role, "model": model, "budget_usd": float(budget), "prompt": prompt, "reason": reason}
    if read_repos:
        req["read_repos"] = read_repos
    f.write_text(yaml.safe_dump(req, sort_keys=False))


def line_buffered() -> None:
    """Write each line out as it is printed, so a launcher log redirected to a file shows progress live."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(line_buffering=True)


def main() -> None:
    line_buffered()
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("start")
    s.add_argument("run", type=Path)
    s.add_argument("--idea", type=Path, required=True)
    s.add_argument("--model", required=True)
    s.add_argument("--budget", required=True)
    s.add_argument("--from", dest="sources", action="append", default=[], metavar="SOURCE",
                   help="start from existing code: run:RUN[/REPO], github:OWNER/NAME or path:/DIR, optionally @REF and NAME=")
    r = sub.add_parser("request")
    r.add_argument("run", type=Path)
    r.add_argument("--id", required=True)
    r.add_argument("--role", required=True)
    r.add_argument("--model", required=True)
    r.add_argument("--budget", required=True)
    r.add_argument("--prompt", required=True)
    w = sub.add_parser("watch")
    w.add_argument("run", type=Path)
    t = sub.add_parser("timeline", help="rebuild RUN/logs/timeline.html")
    t.add_argument("run", type=Path)
    ln = sub.add_parser("learned", help="snapshot HOME's learned practice, roles and table into this repo's learned/")
    ln.add_argument("run", type=Path, metavar="HOME")
    h = sub.add_parser("home", help="create HOME's shared library/ and records/ (setup.sh runs this; safe to repeat)")
    h.add_argument("run", type=Path, metavar="HOME")
    h.add_argument("--learning", metavar="OWNER/NAME", help="private GitHub repo that keeps library/ and records/")
    a = ap.parse_args()
    run: Path = a.run
    if a.cmd == "learned":
        print(snapshot_learned(run, REPO / "learned"))
        return
    if a.cmd == "home":
        run.mkdir(parents=True, exist_ok=True)
        print(init_learning(run, a.learning))   # first: a fresh machine restores the agents' learning
        init_home(run)
        print(save_learning(run, "setup"))
        return
    if a.cmd == "start":
        if a.sources and (run / "status/intake-1.json").exists():
            sys.exit("--from is only for a run's first start")
        init(run)
        load_limits(run)
        if load_release(run) == "update" and not any(SOURCE_RE.match(x) and SOURCE_RE.match(x)["kind"] == "github" for x in a.sources):
            sys.exit("release: update pushes back to the GitHub repos a run started from; this run has none (--from github:...)")
        repos: dict = {}
        if a.sources:
            try:
                repos = import_sources(run, a.sources)
            except (Refused, subprocess.CalledProcessError) as e:
                sys.exit(f"start refused: {e.stderr.decode()[-300:] if isinstance(e, subprocess.CalledProcessError) else e}")
            for n, r in repos.items():
                print(f"repo {n}: {r['source']} at {r['commit'][:12]}")
        (run / "artifacts/idea").mkdir(parents=True, exist_ok=True)
        shutil.copy(a.idea, run / "artifacts/idea/idea.md")
        prompt = "Start this run: the idea is in artifacts/idea/idea.md."
        if repos:
            prompt += (" This run changes existing code: the idea is a change request. The current product is in "
                       f"repos {', '.join(sorted(repos))} (read-only at /ceres/repos/<name>; where each came from is "
                       "/ceres/status/sources.json)"
                       + (", and the earlier run's approved ledger, decisions and acceptance are in artifacts/earlier/"
                          if (run / EARLIER).is_dir() else "") + ".")
        user_request(run, "intake-1", "library/seed/intake.yaml", a.model, a.budget, prompt,
                     "seed session started by the user", read_repos=sorted(repos) or None)
    elif a.cmd == "request":
        init(run)
        user_request(run, a.id, a.role, a.model, a.budget, a.prompt, "started by the user")
    elif a.cmd == "timeline":
        build_timeline(run)
        print(run / "logs/timeline.html")
        return
    else:
        init(run)
    Launcher(run).watch()


if __name__ == "__main__":
    main()
