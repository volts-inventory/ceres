# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml>=6"]
# ///
"""The control room: a JSON API over what the launcher records, plus the web UI in ui/dist.

It shows the records and judges nothing. It takes only the three actions the user can
already take by hand: start a run (write policy/limits.yaml and idea.md, then run
`launcher.py start`), answer a question (write the user's answer file under
policy/approvals/), and stop a run (stop its launcher and its containers). It listens
only on the addresses the user gives (home LAN and Tailscale; no login, the user's call).

    uv run control-room/dashboard.py HOME --bind ADDRESS [--bind ADDRESS ...] --port PORT
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import mimetypes
import os
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import runmodel as M  # noqa: E402

_spec = importlib.util.spec_from_file_location("launcher", Path(__file__).resolve().parent.parent / "runtime/launcher.py")
L = importlib.util.module_from_spec(_spec)
sys.modules["launcher"] = L
_spec.loader.exec_module(L)

REPO = Path(__file__).resolve().parent.parent
DIST = Path(__file__).resolve().parent / "ui/dist"
NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$")
ANSWER_RE = re.compile(r"^policy/approvals/[A-Za-z0-9._-]+$")
KEY_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$")
REV_RE = re.compile(r"^[0-9a-f]{7,40}$")
DOMAIN_RE = re.compile(r"^[a-z0-9.-]+$")
LIMIT_ORDER = ("concurrency", "session_usd_max", "run_usd_max", "session_minutes", "depth", "team_depth",
               "network", "release", "commit_author")
MAX_TEXT = 1_000_000

# Stages are only a display grouping. A session goes under the first stage whose words
# include its role (file stem), its task_type or its id without the trailing number;
# a word also matches as a prefix before "-" (qa-arena -> qa). Jobs go under checks.
# Anything else is shown under "other". "answer" holds the user's approval files.
STAGES: list[tuple[str, str, tuple[str, ...]]] = [
    ("intake", "Intake", ("intake", "interpreter", "interp", "interpret-idea", "panelist", "panel", "panel-vote",
                          "ledger-reviewer", "ledger-review", "review-ledger")),
    ("answer", "Your answer", ()),
    ("build", "Build", ("lead", "lead-orchestrate", "main-builder", "builder", "solo-builder", "build", "build-product",
                        "fix-product", "fix-build", "contract-writer", "write-contract", "architect", "progress",
                        "progress-report", "steward")),
    ("checks", "Checks", ("qa", "write-tests", "fix-tests", "reviewer", "review", "review-code", "review-change",
                          "evaluator", "eval", "evaluate", "mutation", "mutation-test", "saboteur", "plant-defects",
                          "check-run", "suite")),
    ("merge", "Merge", ("merger", "merge", "merge-main")),
    ("accept", "Accept", ("acceptance", "accept", "accept-run", "releaser", "release")),
    ("retro", "Retro · library", ("retrospective", "retro", "librarian", "lib", "trial-checker")),
    ("other", "Other", ()),
]


class Refused(Exception):
    """An action or path the control room won't take; the message says why."""

    def __init__(self, msg: str, code: int = 400) -> None:
        super().__init__(msg)
        self.code = code


# ---- small helpers ---------------------------------------------------------

def read_json(p: Path) -> dict:
    try:
        d = json.loads(p.read_text())
        return d if isinstance(d, dict) else {}
    except (OSError, json.JSONDecodeError, UnicodeDecodeError):
        return {}


def read_yaml(p: Path) -> object:
    try:
        return yaml.safe_load(p.read_text())
    except (OSError, yaml.YAMLError, UnicodeDecodeError):
        return None


def num(x: object) -> float | None:
    try:
        return float(x)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None


def inside(base: Path, rel: str) -> Path:
    """base/rel, resolved, refused unless it stays inside base."""
    if not isinstance(rel, str) or not rel or "\0" in rel or rel.startswith(("/", "~")):
        raise Refused("bad path")
    p = (base / rel).resolve()
    b = base.resolve()
    if p != b and b not in p.parents:
        raise Refused("path outside the allowed folder", 403)
    return p


def front_matter(text: str) -> tuple[dict, str]:
    """YAML front matter (between --- lines at the top) and the body."""
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n?", text, re.S)
    if not m:
        return {}, text
    try:
        fm = yaml.safe_load(m.group(1))
    except yaml.YAMLError:
        fm = None
    return (fm if isinstance(fm, dict) else {}), text[m.end():]


def title_of(text: str, fallback: str) -> str:
    for ln in text.splitlines():
        if ln.startswith("# "):
            return ln[2:].strip()
    return fallback


def stage_of(sid: str, role_file: str, task_type: str, is_job: bool) -> str:
    if is_job:
        return "checks"
    stem = Path(role_file).stem if role_file else ""
    base = re.sub(r"-\d+$", "", sid)
    cands = [c for c in (stem, task_type, base) if c]
    for key, _, words in STAGES:
        for c in cands:
            if any(c == w or c.startswith(w + "-") for w in words):
                return key
    return "other"


# ---- runs -------------------------------------------------------------------

def runs(home: Path) -> list[Path]:
    out = [p for p in home.iterdir() if NAME_RE.match(p.name) and p.is_dir() and (p / "policy/limits.yaml").is_file()]
    return sorted(out, key=lambda p: started_at(p) or 0, reverse=True)


def started_at(run: Path) -> float | None:
    r = read_json(run / "status/run.json")
    if r.get("started_at"):
        return num(r["started_at"])
    try:
        return (run / "policy/limits.yaml").stat().st_mtime
    except OSError:
        return None


def get_run(home: Path, name: str) -> Path:
    if not isinstance(name, str) or not NAME_RE.match(name):
        raise Refused("bad run name")
    run = inside(home, name)
    if not (run / "policy/limits.yaml").is_file():
        raise Refused("no such run", 404)
    return run


def request_of(run: Path, sid: str) -> dict:
    return L.request_of(run, sid)


def statuses(run: Path) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for st in (run / "status").glob("*.json"):
        if st.name in L.NOT_SESSIONS:
            continue
        d = read_json(st)
        if not d:
            continue
        if not d.get("started_at"):
            log = next((q for q in (run / "logs" / f"{st.stem}.jsonl", run / "logs" / f"{st.stem}.job.log") if q.is_file()), st)
            s = log.stat()
            d["started_at"] = getattr(s, "st_birthtime", s.st_mtime)
        out[st.stem] = d
    return out


def facts_of(home: Path, run: Path) -> dict[str, dict]:
    out: dict[str, dict] = {}
    p = home / "records/sessions.jsonl"
    try:
        lines = p.read_text().splitlines()
    except OSError:
        return out
    for line in lines:
        try:
            f = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(f, dict) and f.get("run") == run.name:
            out[str(f.get("session"))] = f
    return out


_cache: dict[tuple, object] = {}
_cache_lock = threading.Lock()


def cached(key: tuple, stamp: object, make):  # noqa: ANN001, ANN201
    with _cache_lock:
        hit = _cache.get(key)
        if hit is not None and hit[0] == stamp:  # type: ignore[index]
            return hit[1]  # type: ignore[index]
    val = make()
    with _cache_lock:
        _cache[key] = (stamp, val)
    return val


def mtime(p: Path) -> float:
    try:
        return p.stat().st_mtime
    except OSError:
        return 0.0


def practice_version(home: Path, run: Path, stats: dict[str, dict]) -> int | None:
    """The practice version a run's sessions were given: the header of practice.md as read in the
    run's first transcripts; else the version in place when the run started (from when each
    history/practice-vN.md was set aside)."""
    order = sorted(stats, key=lambda s: num(stats[s].get("started_at")) or 0)
    logs = [run / "logs" / f"{s}.jsonl" for s in order[:4]]
    logs = [p for p in logs if p.is_file()]

    def scan() -> int | None:
        rx = re.compile(r"Current practice(?:\\n|\s)+Version (\d+)")
        for p in logs:
            try:
                with open(p, errors="replace") as fh:
                    for line in fh:
                        m = rx.search(line)
                        if m:
                            return int(m.group(1))
            except OSError:
                continue
        t = started_at(run)
        hist = home / "library/process/history"
        if t is None or not hist.is_dir():
            return None
        v = 1
        for f in hist.glob("practice-v*.md"):
            m = re.fullmatch(r"practice-v(\d+)\.md", f.name)
            if m and mtime(f) <= t:
                v = max(v, int(m.group(1)) + 1)
        return v
    return cached(("practice", str(run)), tuple((str(p), mtime(p)) for p in logs), scan)


def questions(run: Path) -> list[dict]:
    """Question artifacts, each with its answer file and whether that file exists yet."""
    out = []
    qdir = run / "artifacts/question"
    for f in sorted(qdir.glob("*.md")) if qdir.is_dir() else []:
        text = f.read_text(errors="replace")
        fm, _ = front_matter(text)
        ans = str(fm.get("answer_file") or fm.get("answer_in") or "")
        ok = bool(ANSWER_RE.match(ans)) and ".." not in ans
        out.append({"path": str(f.relative_to(run)), "title": title_of(text, f.name), "answer_file": ans if ok else None,
                    "answered": bool(ok and (run / ans).exists()), "valid": ok})
    return out


def process_table() -> list[str]:
    try:
        r = subprocess.run(["ps", "-axo", "pid=,command="], capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return []
    return r.stdout.splitlines()


def launcher_pids(run: Path, table: list[str] | None = None) -> list[int]:
    """Processes running launcher.py start/request/watch for this run."""
    want = run.resolve()
    pids = []
    for line in process_table() if table is None else table:
        parts = line.split()
        if len(parts) < 4 or not parts[0].isdigit():
            continue
        args = parts[1:]
        for i, a in enumerate(args[:-2]):
            if a.endswith("launcher.py") and args[i + 1] in ("start", "request", "watch"):
                target = Path(args[i + 2]).expanduser()
                cands = [target] if target.is_absolute() else [run.parent / target, REPO / target]
                if any(c.resolve() == want for c in cands):
                    pids.append(int(parts[0]))
                break
    return pids


def run_containers(home: Path, run: Path) -> list[str]:
    """Running containers named ceres-<run>-<session or proxy> of this run (never another run's)."""
    try:
        r = subprocess.run(["docker", "ps", "--format", "{{.Names}}"], capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return []
    known = {p.stem for p in (run / "status").glob("*.json")} | {"proxy"}
    longer = [p.name for p in home.iterdir() if p.is_dir() and p.name != run.name and p.name.startswith(run.name + "-")]
    out = []
    for name in r.stdout.split():
        pre = f"ceres-{run.name}-"
        if not name.startswith(pre) or any(name.startswith(f"ceres-{o}-") for o in longer):
            continue
        if name[len(pre):] in known:
            out.append(name)
    return out


LATER_GAP = 3600   # an idle hour: sessions started after it are "later sessions", not part of the run's time


def plain(text: str, n: int = 200) -> str:
    """Text without markdown marks, with commit hashes cut to 7 characters."""
    t = re.sub(r"[*`#_>]+", "", text)
    t = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", t)
    t = re.sub(r"\b([0-9a-f]{7})[0-9a-f]{5,33}\b", r"\1", t)
    t = " ".join(t.split())
    return t if len(t) <= n else t[: n - 1].rstrip() + "…"


def first_sentence(md: str) -> str:
    """The first sentence of the first paragraph that states an outcome (accept, done, verdict,
    rows, criteria), else of the first paragraph; headings, tables, code and lists are skipped."""
    _, body = front_matter(md)
    paras = [" ".join(ln.strip() for ln in p.splitlines() if not ln.lstrip().startswith("#")) for p in re.split(r"\n\s*\n", body)][:40]
    paras = [p for p in paras if p and not re.match(r"^(#|\||---|```|[-*+] |\d+[.)] )", p)]
    key = re.compile(r"\b(accept|done|verdict|rows?|criteri|pass(es|ed)?|fail)", re.I)
    strong = re.compile(r"^\W*(verdict|decision|done|accept(ed)?|not accepted|all \d+|every)\b", re.I)
    pick = next((p for p in paras if strong.search(plain(p, 80))), None) or \
        next((p for p in paras if key.search(p) and "rev-parse" not in p and not p.rstrip().endswith("?")), paras[0] if paras else "")
    s = plain(pick, 600)
    m = re.match(r"(.{20,}?[.!?])(\s+[A-Z(\[]|$)", s)
    return plain(m.group(1) if m else s, 220)


def outcome_of(run: Path, running: bool, stats: dict[str, dict]) -> tuple[str, str]:
    """(outcome, one-line summary), as the records say: the newest acceptance artifact's decision
    (accepted / not accepted), else stopped (a session lost or killed when its launcher stopped),
    else ended; the summary is that artifact's first sentence, else the retrospective note's."""
    acc = sorted((run / "artifacts/acceptance").glob("*.md"), key=mtime) if (run / "artifacts/acceptance").is_dir() else []
    outcome, summary = ("running" if running else "ended"), ""
    if acc:
        text = acc[-1].read_text(errors="replace")
        body = front_matter(text)[1]
        # The decision section when there is one ("## Verdict", "## Decision", "## Done: yes"), else the opening.
        dm = re.search(r"^#+\s*((?:decision|verdict|done|result|outcome)\b[^\n]*)\n((?:(?!#)[^\n]*\n?){0,30})", body, re.I | re.M)
        lead = re.sub(r"^(decision|verdict|result|outcome)\W*", "", dm.group(1), flags=re.I).strip() if dm else ""
        lead = lead + "." if lead and not re.search(r"[.!?)]$", plain(lead)) else lead
        sec = (lead + "\n\n" + dm.group(2)) if dm else ""
        head = (dm.group(1) + "\n" + dm.group(2) if dm else body[:3000])[:3000].lower()
        no = re.search(r"not accepted|\breject|done:\s*no\b|not done|verdict:\W*(fail|not)", head)
        yes = re.search(r"\baccept(ed)?\b|\bdone\b|verdict:\W*(pass|accept)", head)
        o = ("not accepted" if no and (not yes or no.start() < yes.start()) else "accepted") if (no or yes) else ""
        if not running and o:
            outcome = o
        summary = (first_sentence(sec) if sec.strip() else "") or first_sentence(text)
        if len(summary) < 25 and sec.strip():   # "DONE" alone: add what follows it
            summary = plain(" ".join(sec.split()), 200)
    if outcome == "ended" and any(str(d.get("stop") or "").startswith("lost") or d.get("killed") for d in stats.values()):
        outcome = "stopped"
    if not summary:
        note = run.parent / "records/notes" / f"{run.name}.md"
        if note.is_file():
            summary = first_sentence(note.read_text(errors="replace"))
    return outcome, summary


def run_summary(home: Path, run: Path, table: list[str] | None = None) -> dict:
    stats = statuses(run)
    launcher = bool(launcher_pids(run, table))
    running = [s for s, d in stats.items() if d.get("state") == "running"]
    paused = [s for s, d in stats.items() if d.get("state") == "waiting-limit"]
    rt = M.run_time(run, M.sessions(run, stats))
    t0, t1, later = rt["startedAt"], rt["endedAt"], rt["later"]
    outcome, summary = outcome_of(run, bool((running or paused) and launcher), stats)
    if (running or paused) and not launcher and outcome == "ended":
        outcome = "stopped"
    roles = {Path(str(d.get("role"))).stem for d in stats.values() if d.get("kind") != "job" and d.get("role")}
    qs = [q for q in questions(run) if q["valid"] and not q["answered"]]
    limits = read_yaml(run / "policy/limits.yaml") or {}
    acc = sorted((run / "artifacts/acceptance").glob("*.md"), key=mtime) if (run / "artifacts/acceptance").is_dir() else []
    acc_title = title_of(acc[-1].read_text(errors="replace"), acc[-1].name) if acc else None
    stage_now = sorted({stage_of(s, str(stats[s].get("role") or ""), str(request_of(run, s).get("task_type") or ""),
                                 stats[s].get("kind") == "job") for s in running})
    if (running or paused) and not launcher:
        state = "no-launcher"   # status files say running, but no launcher process is running for this run
    elif running or paused:
        state = "paused" if paused and not running else "running"
    elif qs:
        state = "waiting"
    elif launcher:
        state = "running"   # between sessions: one just ended, the launcher is starting the next
    else:
        state = "ended"
    return {
        "name": run.name, "state": state, "running": sorted(running), "paused": sorted(paused),
        "stages_now": stage_now, "sessions": sum(1 for d in stats.values() if d.get("kind") != "job"),
        "jobs": sum(1 for d in stats.values() if d.get("kind") == "job"),
        "cost": round(sum(num(d.get("cost_usd")) or 0 for d in stats.values()), 4),
        "run_usd_max": num(limits.get("run_usd_max")) if isinstance(limits, dict) else None,
        "started": t0, "ended": t1, "minutes": rt["minutes"], "minutesFrom": rt["from"], "later": sorted(later),
        "roles": len(roles), "outcome": outcome, "summary": summary, "title": plain(idea_of(run)[1], 80),
        "checks": len((M.acceptance(run) or {}).get("checks") or []),
        "short": M.short_title(idea_of(run)[1]),
        "description": M.description(run)[0],
        "idea": idea_of(run)[0], "idea_title": idea_of(run)[1],
        "practice": practice_version(home, run, stats), "questions": qs, "acceptance": plain(acc_title or "", 120) or None, "launcher": launcher,
        "released": (run / "status/release.json").is_file(),
    }


def api_runs(home: Path) -> dict:
    table = process_table()
    items = [run_summary(home, r, table) for r in runs(home)]
    for it in items:
        if it["outcome"] != "running":
            run = home / it["name"]
            stamp = tuple(mtime(p) for p in sorted((run / "repos").glob("*.git/packed-refs")) + sorted((run / "repos").glob("*.git/refs/heads"))) + \
                (mtime(run / "artifacts/acceptance"), mtime(run / "status/release.json"))
            it["code"] = cached(("code", str(run)), stamp, lambda n=it["name"]: api_code(home, n)["repos"])
    pv = home / "library/process/practice.md"
    head = pv.read_text(errors="replace")[:4000] if pv.is_file() else ""
    m = re.search(r"Version (\d+)(?:, ([^(.]*))?", head)
    return {"runs": items, "plan": plan_usage(home), "practice": {"version": int(m.group(1)) if m else None,
                                                                  "status": (m.group(2) or "").strip() if m else ""},
            "now": time.time()}


def history(run: Path) -> dict[str, list[tuple[str, str]]]:
    """Session id -> [(git status letter, artifact path)], from history.git (read with host git, read-only)."""
    hg = run / "history.git"
    if not hg.is_dir():
        return {}
    stamp = (mtime(hg / "refs/heads/main"), mtime(hg / "packed-refs"), mtime(hg / "logs/HEAD"))

    def make() -> dict:
        r = git_ro(hg, "log", "--reverse", "--name-status", "--format=@@%s")
        out: dict[str, list[tuple[str, str]]] = {}
        sid = None
        for line in r.splitlines():
            if line.startswith("@@"):
                sid = line[2:].split(" ", 1)[0]
            elif line.strip() and sid:
                parts = line.split("\t")
                if len(parts) >= 2:
                    out.setdefault(sid, []).append((parts[0][0], parts[-1]))
        return out
    return cached(("history", str(run)), stamp, make)


def git_ro(gitdir: Path, *args: str) -> str:
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null",
           "HOME": "/nonexistent", "GIT_TERMINAL_PROMPT": "0"}
    try:
        r = subprocess.run(["git", "-c", "core.hooksPath=/dev/null", f"--git-dir={gitdir}", *args],
                           capture_output=True, env=env, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return r.stdout.decode(errors="replace") if r.returncode == 0 else ""


def waits_of(run: Path, sid: str, d: dict) -> list[list[float]]:
    """[start, seconds] for each shell command the session waited on, from status/<sid>.commands.jsonl,
    or, while it runs, from its transcript."""
    cf = run / "status" / f"{sid}.commands.jsonl"
    log = run / "logs" / f"{sid}.jsonl"

    def make() -> list[list[float]]:
        cmds: list[dict] = []
        if cf.is_file():
            for line in cf.read_text(errors="replace").splitlines():
                try:
                    c = json.loads(line)
                    if isinstance(c, dict):
                        cmds.append(c)
                except json.JSONDecodeError:
                    continue
        elif log.is_file():
            cmds = L.Launcher.commands(log.read_text(errors="replace").splitlines())
        out = []
        for c in cmds:
            t, s = L.stamp(c.get("at")), num(c.get("seconds"))
            if t is not None and s is not None:
                out.append([round(t, 1), s])
        return out
    src = cf if cf.is_file() else log
    return cached(("waits", str(run), sid), (str(src), mtime(src)), make)


def session_item(run: Path, sid: str, d: dict, facts: dict, files: dict) -> dict:
    req = request_of(run, sid)
    is_job = d.get("kind") == "job"
    role_file = str(d.get("role") or req.get("role") or "")
    task_type = str(req.get("task_type") or facts.get("task_type") or "")
    start = num(d.get("started_at"))
    end = num(d.get("finished_at"))
    if d.get("state") == "finished" and not end:
        log = next((q for q in (run / "logs" / f"{sid}.job.log", run / "logs" / f"{sid}.jsonl") if q.is_file()), None)
        end = mtime(log) if log else None
        if end is None and facts.get("minutes") is not None and start:
            end = start + float(facts["minutes"]) * 60
    return {
        "id": sid, "parent": str(d.get("parent") or "user"), "kind": "job" if is_job else "session",
        "role": "job" if is_job else (Path(role_file).stem if role_file else "?"), "role_file": role_file or None,
        "model": d.get("model") or req.get("model"), "state": d.get("state"), "stop": d.get("stop"),
        "reason_refused": d.get("reason") if d.get("state") == "refused" else None,
        "cost": num(d.get("cost_usd")), "budget": num(d.get("budget_usd") or req.get("budget_usd")),
        "started": start, "finished": end, "team": d.get("team"), "task_type": task_type or None,
        "trial": bool(req.get("trial") or facts.get("trial")), "stage": stage_of(sid, role_file, task_type, is_job),
        "handed_off_to": d.get("handed_off_to"), "continues": d.get("continues"), "consults": d.get("consults"),
        "exit_code": d.get("exit_code"), "resumes_epoch": d.get("resumes_epoch"), "killed": d.get("killed"),
        "wrote": [p for _, p in files.get(sid, [])][:200],
        "final": str(d.get("final") or d.get("output") or "")[:400],
    }


# ---- maps: stations (metro) and the org map ---------------------------------
# Display groupings only. A session joins the first group whose roles include its role
# file's stem (or the stem starts with role + "-"); jobs go to "jobs"; the rest to "other".
ORG_GROUPS: list[tuple[str, str, tuple[str, ...]]] = [
    ("intake", "Intake", ("intake", "interpreter", "panelist", "ledger-reviewer")),
    ("steward", "Steward", ("steward",)),
    ("lead", "Lead", ("lead",)),
    ("jobs", "Jobs", ()),
    ("builder", "Builder", ("main-builder", "builder", "solo-builder", "subbuilder", "contract-writer", "architect")),
    ("qa", "QA", ("qa",)),
    ("reviewer", "Reviewer", ("reviewer",)),
    ("evaluator", "Evaluators", ("evaluator", "mutation", "saboteur", "progress")),
    ("merge", "Merge · accept", ("merger", "acceptance", "releaser")),
    ("library", "Retro · library", ("retrospective", "librarian", "trial-checker")),
    ("other", "Other", ()),
]


def group_of(s: dict) -> str:
    if s["kind"] == "job":
        return "jobs"
    stem = Path(s["role_file"]).stem if s.get("role_file") else str(s.get("role") or "")
    for key, _, words in ORG_GROUPS:
        if any(stem == w or stem.startswith(w + "-") for w in words):
            return key
    return "other"


def approval_at(run: Path) -> float | None:
    return M.approval_at(run)


def run_sessions(home: Path, run: Path) -> list[dict]:
    stats = statuses(run)
    facts = facts_of(home, run)
    files = history(run)
    order = sorted(stats, key=lambda s: num(stats[s].get("started_at")) or 0)
    out = []
    for sid in order:
        it = session_item(run, sid, stats[sid], facts.get(sid, {}), files)
        it["group"] = group_of(it)
        it["repo_note"] = stats[sid].get("repo_note")
        out.append(it)
    return out


def stations(run: Path, sessions: list[dict]) -> list[dict]:
    """The stages a run reached, in order, as recorded: its approval, first build, first checks,
    each later build (a fix round) and the checks after it, each merge (refused when the launcher's
    repo_note says main was not moved), each acceptance, and the first retro/library session."""
    t0 = approval_at(run)
    started = [s for s in sessions if s["started"] and s["state"] != "refused"]
    if not started:
        return []
    out: list[dict] = []
    if t0:
        out.append({"at": t0, "label": "approved", "kind": "stop"})
    else:
        t0 = started[0]["started"]
        out.append({"at": t0, "label": "start", "kind": "stop"})
    builds = merges = accepts = 0
    need_check, library = False, False
    for s in started:
        if s["started"] < t0:
            continue
        g = s["group"]
        if g == "builder":
            builds += 1
            out.append({"at": s["started"], "label": "build" if builds == 1 else ("fix" if builds == 2 else f"fix {builds - 1}"),
                        "kind": "stop" if builds == 1 else "fix", "session": s["id"]})
            need_check = True
        elif g in ("reviewer", "evaluator") and need_check:
            out.append({"at": s["started"], "label": "checks" if builds <= 1 else "re-check", "kind": "stop", "session": s["id"]})
            need_check = False
        elif s["role"] == "merger" or (g == "merge" and "merge" in s["id"]):
            merges += 1
            refused = "not moved" in str(s.get("repo_note") or "")
            out.append({"at": s["started"], "label": ("merge refused" if refused else "merge") + (f" {merges}" if merges > 1 and not refused else ""),
                        "kind": "refused" if refused else "stop", "session": s["id"]})
        elif g == "merge" and s["role"] == "acceptance" or s["stage"] == "accept" and g == "merge":
            accepts += 1
            out.append({"at": s["started"], "label": "accept" if accepts == 1 else f"accept {accepts}", "kind": "stop", "session": s["id"]})
        elif g == "library" and not library:
            library = True
            out.append({"at": s["started"], "label": "library", "kind": "stop", "session": s["id"]})
    return out


def run_span(sessions: list[dict]) -> tuple[float | None, float | None, bool, set[str]]:
    """runmodel.span over session items (one definition of a run's end and its later sessions)."""
    return M.span([{"sid": x["id"], "start": x["started"], "end": x["finished"], "state": x["state"], "role": x["role"],
                    "parent": x["parent"]} for x in sessions])


def idea_of(run: Path) -> tuple[str | None, str]:
    for p in (run / "artifacts/idea/idea.md", run / "idea.md"):
        if p.is_file():
            text = p.read_text(errors="replace")
            norm = " ".join(text.split()).lower()
            first = next((ln.strip("# ").strip() for ln in text.splitlines() if ln.strip()), "")
            return hashlib.sha1(norm.encode()).hexdigest()[:12], first[:160]
    return None, ""


def api_metro(home: Path, names: list[str] | None) -> dict:
    """One line per run: its stations in minutes after the approval, and its end."""
    all_runs = runs(home)
    ideas = {r.name: idea_of(r)[0] for r in all_runs}
    if not names:
        newest = all_runs[0].name if all_runs else None
        same = [r.name for r in all_runs if newest and ideas[r.name] and ideas[r.name] == ideas[newest]]
        names = (same if len(same) >= 2 else [r.name for r in all_runs])[:4]
        chosen_by = "same idea as the newest run" if len(same) >= 2 else "newest runs"
    else:
        chosen_by = "picked"
    lines = []
    for n in names:
        run = get_run(home, n)
        ss = run_sessions(home, run)
        st = stations(run, ss)
        _, t1, live, later = run_span(ss)
        summ = run_summary(home, run)
        extra = {"outcome": summ["outcome"], "sessions": summ["sessions"], "roles": summ["roles"]}
        if not st:
            lines.append({"run": n, "stations": [], "minutes": None, "live": live, **extra})
            continue
        t0 = st[0]["at"]
        st = [x for x in st if x.get("session") not in later]
        lines.append({"run": n, "live": live, "practice": practice_version(home, run, statuses(run)),
                      "stations": [{**x, "minute": round((x["at"] - t0) / 60, 1)} for x in st],
                      "minutes": summ["minutes"],
                      "cost": round(sum(s["cost"] or 0 for s in ss), 2), **extra,
                      "fixes": sum(1 for x in st if x["kind"] == "fix")})
    return {"lines": lines, "chosen_by": chosen_by,
            "available": [{"run": r.name, "idea": ideas[r.name], "started": started_at(r)} for r in all_runs]}


def practice_versions(text: str) -> list[dict]:
    """Each version paragraph of practice.md, with the words it uses about itself: on trial, KEPT, restored."""
    paras = re.split(r"\n(?=Version \d+, )", text)
    kept: set[int] = set()
    restored: set[int] = set()
    for rx, bucket in ((r"\bKEPT\b", kept), (r"\b(?:restored|reverted)\b", restored)):
        for m in re.finditer(rx, text, re.I if bucket is restored else 0):
            window = re.split(r"[.;]\s", text[max(0, m.start() - 80):m.start()])[-1]
            bucket.update(int(v) for v in re.findall(r"(?<!practice-)\bv(\d+)\b", window))
    out = []
    for i, p in enumerate(paras):
        m = re.match(r"Version (\d+), ([^\n]*)", p)
        if not m:
            continue
        v = int(m.group(1))
        tags = ["current"] if not out else []
        if "on trial" in m.group(2):
            tags.append("on trial")
        if v in kept:
            tags.append("kept")
        if v in restored:
            tags.append("restored")
        out.append({"version": v, "header": m.group(2), "text": p.split("\n\n")[0][:4000], "tags": tags})
    return out


# ---- activity: what running sessions are doing, and every session's steps for replay ---------

TAIL_BYTES = 262144


def short_path(s: str) -> str:
    return re.sub(r"/(?:ceres|aule)/(?:repo/|repos/)?", "", s)


def step_label(name: str, inp: dict) -> str:
    """"Bash · npm test", "Edit server/game.js", "Read ledger.md": the action in a few words."""
    if name == "Bash":
        return "Bash · " + " ".join(str(inp.get("command") or "").split())[:80]
    for k in ("file_path", "path", "pattern", "url", "description"):
        if inp.get(k):
            v = short_path(" ".join(str(inp[k]).split()))
            return f"{name} {v[-80:] if k in ('file_path', 'path') else v[:80]}"
    return name


def steps(lines: list[str]) -> list[list]:
    """[at, kind, label, seconds or None, error] for each step in transcript lines: tool calls (with how
    long they took; None while pending), assistant text and thinking."""
    out: list[list] = []
    calls: dict[str, list] = {}
    for line in lines:
        if '"assistant"' not in line and '"tool_result"' not in line:
            continue
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(ev, dict) or ev.get("type") not in ("assistant", "user"):
            continue
        at = L.stamp(ev.get("timestamp"))
        if at is None:
            continue
        msg = ev.get("message") if isinstance(ev.get("message"), dict) else {}
        for c in msg.get("content") if isinstance(msg.get("content"), list) else []:
            if not isinstance(c, dict):
                continue
            t = c.get("type")
            if t == "tool_use":
                inp = c.get("input") if isinstance(c.get("input"), dict) else {}
                row = [round(at, 1), "tool", step_label(str(c.get("name")), inp), None, False]
                calls[str(c.get("id"))] = row
                out.append(row)
            elif t == "tool_result" and str(c.get("tool_use_id")) in calls:
                row = calls[str(c.get("tool_use_id"))]
                row[3] = round(max(0.0, at - row[0]), 1)
                row[4] = bool(c.get("is_error"))
            elif t == "text" and str(c.get("text") or "").strip() and ev.get("type") == "assistant":
                out.append([round(at, 1), "text", " ".join(str(c["text"]).split())[:140], 0, False])
            elif t == "thinking":
                out.append([round(at, 1), "think", "thinking…", 0, False])
    return out


def all_steps(log: Path) -> list[list]:
    def make() -> list[list]:
        with open(log, errors="replace") as fh:
            return steps(fh.read().splitlines())
    return cached(("steps", str(log)), (mtime(log), log.stat().st_size), make)


def clip(s: str, n: int = 20000) -> tuple[str, bool]:
    if len(s) <= n:
        return s, False
    head, tail = n // 4, n - n // 4
    return s[:head] + f"\n... [{len(s) - n} chars cut] ...\n" + s[-tail:], True


def transcript(log: Path) -> list[dict]:
    """The conversation from a stream-json transcript: texts, thinking, tool calls with their
    results and how long each took, and each call's result line."""
    def make() -> list[dict]:
        items: list[dict] = []
        tools: dict[str, dict] = {}
        with open(log, errors="replace") as fh:
            for line in fh:
                try:
                    ev = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if not isinstance(ev, dict):
                    continue
                t, at, sub = ev.get("type"), L.stamp(ev.get("timestamp")), ev.get("parent_tool_use_id")
                if t == "system" and ev.get("subtype") == "init":
                    items.append({"kind": "init", "model": ev.get("model"), "at": at})
                elif t == "result":
                    items.append({"kind": "result", "subtype": ev.get("subtype"), "is_error": ev.get("is_error"),
                                  "cost": L.call_cost(ev), "turns": ev.get("num_turns"),
                                  "text": clip(str(ev.get("result") or ""), 6000)[0], "at": at})
                elif t in ("assistant", "user"):
                    msg = ev.get("message") if isinstance(ev.get("message"), dict) else {}
                    content = msg.get("content")
                    if isinstance(content, str):
                        content = [{"type": "text", "text": content}]
                    for c in content if isinstance(content, list) else []:
                        if not isinstance(c, dict):
                            continue
                        ct = c.get("type")
                        if ct == "text" and str(c.get("text") or "").strip():
                            text, cut = clip(str(c["text"]))
                            items.append({"kind": "text", "role": t, "text": text, "cut": cut, "at": at, "sub": sub})
                        elif ct == "thinking" and str(c.get("thinking") or "").strip():
                            items.append({"kind": "thinking", "text": clip(str(c["thinking"]))[0], "at": at, "sub": sub})
                        elif ct == "tool_use":
                            inp = c.get("input") if isinstance(c.get("input"), dict) else {}
                            it = {"kind": "tool", "id": c.get("id"), "name": c.get("name"),
                                  "input": clip(json.dumps(inp, indent=1, ensure_ascii=False), 8000)[0],
                                  "summary": tool_summary(str(c.get("name")), inp), "output": None,
                                  "is_error": False, "at": at, "seconds": None, "sub": sub}
                            tools[str(c.get("id"))] = it
                            items.append(it)
                        elif ct == "tool_result" and str(c.get("tool_use_id")) in tools:
                            out = c.get("content")
                            if isinstance(out, list):
                                out = "\n".join(str(x.get("text", "")) if x.get("type") == "text" else f"[{x.get('type')}]"
                                                for x in out if isinstance(x, dict))
                            it = tools[str(c.get("tool_use_id"))]
                            it["output"], it["cut"] = clip(str(out))
                            it["is_error"] = bool(c.get("is_error"))
                            if it["at"] is not None and at is not None:
                                it["seconds"] = round(at - it["at"], 1)
        return items
    return cached(("transcript", str(log)), (mtime(log), log.stat().st_size), make)


def tool_summary(name: str, inp: dict) -> str:
    for k in ("command", "file_path", "pattern", "path", "url", "description", "prompt"):
        if inp.get(k):
            return " ".join(str(inp[k]).split())[:240]
    return ""


def api_session(home: Path, name: str, sid: str) -> dict:
    run = get_run(home, name)
    if not L.ID_RE.match(sid or ""):
        raise Refused("bad session id")
    st = run / "status" / f"{sid}.json"
    if not st.is_file():
        raise Refused("no such session", 404)
    d = statuses(run).get(sid) or read_json(st)
    facts = facts_of(home, run).get(sid, {})
    files = history(run)
    item = session_item(run, sid, d, facts, files)
    req = request_of(run, sid)
    log = run / "logs" / f"{sid}.jsonl"
    commands = []
    cf = run / "status" / f"{sid}.commands.jsonl"
    if cf.is_file():
        for line in cf.read_text(errors="replace").splitlines():
            try:
                c = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(c, dict):
                out, cut = clip(str(c.get("output") or ""))
                commands.append({"command": c.get("command"), "output": out, "cut": cut, "at": L.stamp(c.get("at")),
                                 "seconds": num(c.get("seconds")), "is_error": c.get("is_error")})
    elif log.is_file():
        for c in L.Launcher.commands(log.read_text(errors="replace").splitlines()):
            commands.append({"command": c.get("command"), "output": c.get("output"), "at": L.stamp(c.get("at")),
                             "seconds": num(c.get("seconds")), "is_error": c.get("is_error")})
    kids = [s for s, x in statuses(run).items() if str(x.get("parent")) == sid]
    job_log = run / "logs" / f"{sid}.job.log"
    status_fields = {k: v for k, v in d.items() if k not in ("final", "output")}
    return {
        **item, "status": status_fields, "final_full": str(d.get("final") or ""),
        "reason": req.get("reason") or d.get("reason"), "prompt": req.get("prompt") or d.get("command"),
        "request": {k: v for k, v in req.items() if k != "prompt"}, "facts": facts,
        "waits": waits_of(run, sid, d) if item["kind"] == "session" else [],
        "commands": commands, "children": sorted(kids),
        "transcript": transcript(log) if log.is_file() else [],
        "log_lines": sum(1 for _ in open(log, "rb")) if log.is_file() else 0,
        "job_output": clip(job_log.read_text(errors="replace"), 200000)[0] if job_log.is_file() else (d.get("output") if item["kind"] == "job" else None),
        "wrote_detail": [{"change": c, "path": f"artifacts/{p}"} for c, p in files.get(sid, [])],
        "now": time.time(),
    }


def api_log(home: Path, name: str, sid: str, offset: int, limit: int) -> dict:
    run = get_run(home, name)
    if not L.ID_RE.match(sid or ""):
        raise Refused("bad session id")
    log = run / "logs" / f"{sid}.jsonl"
    if not log.is_file():
        log = run / "logs" / f"{sid}.job.log"
    if not log.is_file():
        raise Refused("no log", 404)
    limit = max(1, min(limit, 1000))
    offset = max(0, offset)
    lines, total = [], 0
    with open(log, errors="replace") as fh:
        for i, line in enumerate(fh):
            total = i + 1
            if offset <= i < offset + limit:
                lines.append(clip(line.rstrip("\n"), 20000)[0])
    return {"offset": offset, "limit": limit, "total": total, "lines": lines}


# ---- files ------------------------------------------------------------------

def read_text_file(p: Path) -> dict:
    if not p.is_file():
        raise Refused("no such file", 404)
    size = p.stat().st_size
    with open(p, "rb") as fh:
        data = fh.read(MAX_TEXT)
    return {"text": data.decode(errors="replace"), "size": size, "truncated": size > MAX_TEXT, "at": mtime(p)}


def api_artifact(home: Path, name: str, rel: str, rev: str | None) -> dict:
    run = get_run(home, name)
    if not isinstance(rel, str) or not rel.startswith(("artifacts/", "policy/")):
        raise Refused("only artifacts/ and policy/ files", 403)
    p = inside(run, rel)
    out: dict = {"path": rel}
    hist_rel = rel[len("artifacts/"):] if rel.startswith("artifacts/") else None
    if rev:
        if not REV_RE.match(rev) or not hist_rel:
            raise Refused("bad revision")
        text = git_ro(run / "history.git", "show", "--no-textconv", f"{rev}:{hist_rel}")
        out.update(text=text[:MAX_TEXT], size=len(text), truncated=len(text) > MAX_TEXT, rev=rev)
    else:
        out.update(read_text_file(p))
    out["history"] = []
    if hist_rel and (run / "history.git").is_dir():
        for line in git_ro(run / "history.git", "log", "--format=%H%x09%at%x09%s", "--", hist_rel).splitlines():
            parts = line.split("\t", 2)
            if len(parts) == 3:
                out["history"].append({"rev": parts[0], "at": num(parts[1]), "subject": parts[2],
                                       "session": parts[2].split(" ", 1)[0]})
    return out


GITHUB_RE = re.compile(r"^https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
REPO_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,62}$")


def git_bytes(gitdir: Path, *args: str) -> bytes | None:
    """Host git, read-only: no system or global config, hooks off, no prompts; None on failure."""
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null",
           "HOME": "/nonexistent", "GIT_TERMINAL_PROMPT": "0"}
    try:
        r = subprocess.run(["git", "-c", "core.hooksPath=/dev/null", "-c", "protocol.allow=never", f"--git-dir={gitdir}", *args],
                           capture_output=True, env=env, timeout=120)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout if r.returncode == 0 else None


def branches(gitdir: Path) -> list[tuple[str, str, float]]:
    """(branch, sha, commit time) for each branch of a bare repo, newest first."""
    out = git_bytes(gitdir, "for-each-ref", "--sort=-committerdate", "--format=%(refname:short)%09%(objectname)%09%(committerdate:unix)", "refs/heads")
    rows = []
    for line in (out or b"").decode(errors="replace").splitlines():
        parts = line.split("\t")
        if len(parts) == 3 and re.fullmatch(r"[0-9a-f]{40}", parts[1]):
            rows.append((parts[0], parts[1], num(parts[2]) or 0.0))
    return rows


def github_urls(run: Path) -> dict[str, str]:
    """Repo name -> its GitHub URL, as status/release.json records the launcher's push (https://github.com/ only)."""
    rel = read_json(run / "status/release.json")
    owner = str(rel.get("owner") or "")
    out = {}
    for repo, gh in (rel.get("repos") or {}).items() if isinstance(rel.get("repos"), dict) else []:
        url = str(gh) if str(gh).startswith("https://") else f"https://github.com/{owner}/{gh}"
        if GITHUB_RE.match(url):
            out[str(repo)] = url
    if rel.get("repo") and owner:
        url = f"https://github.com/{owner}/{rel['repo']}"
        if GITHUB_RE.match(url):
            out.setdefault(str(rel["repo"]), url)
    return out


def api_code(home: Path, name: str) -> dict:
    """Each product repo of a run with the ref to download: main (and whether the newest acceptance
    names its sha), else the newest branch (not accepted); plus a recorded GitHub link."""
    run = get_run(home, name)
    acc = sorted((run / "artifacts/acceptance").glob("*.md"), key=mtime) if (run / "artifacts/acceptance").is_dir() else []
    acc_text = acc[-1].read_text(errors="replace") if acc else ""
    outcome, _ = outcome_of(run, False, statuses(run))
    gh = github_urls(run)
    repos = []
    for d in sorted((run / "repos").glob("*.git")) if (run / "repos").is_dir() else []:
        repo = d.name[:-4]
        if not REPO_RE.match(repo) or not d.is_dir():
            continue
        bs = branches(d)
        if not bs:
            continue
        main = next((b for b in bs if b[0] == "main"), None)
        ref, sha = (main[0], main[1]) if main else (bs[0][0], bs[0][1])
        accepted = bool(main and outcome == "accepted" and sha[:7] in acc_text)
        label = f"{ref} · {sha[:7]}" + (" · accepted" if accepted else "" if main else " · not accepted")
        repos.append({"repo": repo, "ref": ref, "sha": sha, "label": label, "accepted": accepted,
                      "file": f"{run.name}-{repo}-{sha[:7]}.zip", "github": gh.get(repo),
                      "branches": [b[0] for b in bs]})
    return {"run": run.name, "repos": repos}


def code_zip(home: Path, name: str, repo: str, ref: str) -> tuple[str, bytes]:
    """A zip of one branch of a run's repo (git archive), refusing any repo or branch that doesn't exist."""
    run = get_run(home, name)
    if not isinstance(repo, str) or not REPO_RE.match(repo):
        raise Refused("bad repo name")
    d = run / "repos" / f"{repo}.git"
    if not d.is_dir() or d.resolve().parent != (run / "repos").resolve():
        raise Refused("no such repo", 404)
    bs = {b[0]: b[1] for b in branches(d)}
    if ref not in bs:
        raise Refused("no such branch", 404)
    data = git_bytes(d, "archive", "--format=zip", f"--prefix={repo}/", bs[ref])
    if data is None:
        raise Refused("git archive failed", 500)
    return f"{run.name}-{repo}-{bs[ref][:7]}.zip", data


def api_questions(home: Path) -> dict:
    """Every question across runs, newest first: whether it waits, and the answer file if written."""
    out = []
    for r in runs(home):
        for q in questions(r):
            if not q["valid"]:
                continue
            f = r / q["path"]
            ans = r / q["answer_file"] if q["answer_file"] else None
            out.append({**q, "run": r.name, "at": mtime(f),
                        "answer": ans.read_text(errors="replace")[:4000] if ans and ans.is_file() else None,
                        "answered_at": mtime(ans) if ans and ans.is_file() else None})
    out.sort(key=lambda q: (q["answered"], -(q["at"] or 0)))
    return {"questions": out}


def api_question(home: Path, name: str) -> dict:
    run = get_run(home, name)
    out = []
    for q in questions(run):
        text = (run / q["path"]).read_text(errors="replace")
        fm, body = front_matter(text)
        out.append({**q, "front_matter": fm, "markdown": body, "choices": parse_choices(body)})
    return {"questions": out}


parse_choices = M.parse_choices


def answer(home: Path, name: str, body: dict) -> dict:
    """Write the user's answer file named by the question's front matter; never overwrite."""
    run = get_run(home, name)
    qrel = body.get("question")
    if not isinstance(qrel, str) or not re.fullmatch(r"artifacts/question/[A-Za-z0-9._-]+\.md", qrel):
        raise Refused("bad question path")
    qf = inside(run, qrel)
    if not qf.is_file():
        raise Refused("no such question", 404)
    text = qf.read_text(errors="replace")
    fm, md = front_matter(text)
    ans = str(fm.get("answer_file") or fm.get("answer_in") or "")
    if not ANSWER_RE.match(ans) or ".." in ans:
        raise Refused(f"the question's answer file {ans!r} is not under policy/approvals/", 403)
    target = inside(run, ans)
    if target.parent != (run / "policy/approvals").resolve():
        raise Refused("answer file must be directly in policy/approvals/", 403)
    if target.exists():
        raise Refused(f"{ans} already exists; it is never overwritten", 409)
    if not isinstance(body.get("approve"), bool):
        raise Refused("approve must be true or false")
    picks = body.get("picks") or {}
    extra = body.get("extra") or {}
    notes = body.get("notes") or ""
    if not isinstance(picks, dict) or not isinstance(extra, dict) or not isinstance(notes, str):
        raise Refused("bad answer")
    for k, v in list(picks.items()) + list(extra.items()):
        if not isinstance(k, str) or not KEY_RE.match(k) or not isinstance(v, str) or len(v) > 4000:
            raise Refused(f"bad answer key or value: {k!r}")
        if k in ("approve", "note", "notes"):
            raise Refused(f"{k!r} is set by its own field")
    tmpl = parse_choices(md)
    picks = {k: v.strip() for k, v in picks.items() if v.strip()}
    missing = [c for c in tmpl["ids"] if c not in picks]
    if body["approve"] and missing and not notes.strip():
        raise Refused(f"pick every choice ({', '.join(missing)} left) or write a note saying what to do with them")
    if not body["approve"] and not notes.strip():
        raise Refused("say in the notes what should change")
    out: dict = {}
    if tmpl["nest"]:
        nested = {k: v for k, v in picks.items() if k in tmpl["ids"]}
        if nested:
            out[tmpl["nest"]] = nested
        picks = {k: v for k, v in picks.items() if k not in tmpl["ids"]}
    out.update(picks)
    out.update({k: v.strip() for k, v in extra.items() if v.strip()})
    out["approve"] = body["approve"]
    out[tmpl["notes_key"]] = notes.strip()
    content = (yaml.safe_dump(out, sort_keys=False, allow_unicode=True, width=1000)
               + f"# written by the user in the control room, {time.strftime('%Y-%m-%d %H:%M %Z')}\n")
    with open(target, "x") as fh:
        fh.write(content)
    return {"written": ans, "content": content}


# ---- start and stop ---------------------------------------------------------

# ---- tokens: write-only from the control room (the user's call, 2026-11-20) ------------------------
TOKEN_DIR = L.DATA / "config"
TOKENS = {   # name -> (file, what it is, a format check: not proof the token works)
    "claude": ("claude-token", "Claude Code OAuth token (claude setup-token); sessions run on it",
               re.compile(r"sk-ant-[A-Za-z0-9_-]{20,300}")),
    "github": ("github-token", "GitHub token; the launcher pushes accepted repos with it, never a session",
               re.compile(r"(?:gh[pousr]_[A-Za-z0-9]{20,255}|github_pat_[A-Za-z0-9_]{20,255})")),
}


def token_status() -> dict:
    """Whether each token is set and when it changed. Never the value, nor any part of it."""
    out = {}
    for k, (fname, what, _) in TOKENS.items():
        f = TOKEN_DIR / fname
        ok = f.is_file() and f.stat().st_size > 0
        out[k] = {"set": ok, "changed": f.stat().st_mtime if ok else None, "what": what, "file": str(TOKEN_DIR / fname)}
    return {"tokens": out}


def set_token(body: dict) -> dict:
    """Replace one token file (mode 600, written whole then renamed). The value is never logged or sent back."""
    name, value = body.get("name"), body.get("value")
    if name not in TOKENS:
        raise Refused("unknown token")
    if not isinstance(value, str):
        raise Refused("send the token as text")
    value = value.strip()
    if not TOKENS[name][2].fullmatch(value):
        raise Refused(f"that doesn't look like a {name} token ({'sk-ant-…' if name == 'claude' else 'ghp_… or github_pat_…'})")
    TOKEN_DIR.mkdir(parents=True, exist_ok=True)
    os.chmod(TOKEN_DIR, 0o700)
    tmp = TOKEN_DIR / f".{TOKENS[name][0]}.tmp"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as fh:
        fh.write(value + "\n")
    os.chmod(tmp, 0o600)
    os.replace(tmp, TOKEN_DIR / TOKENS[name][0])
    return token_status()


def new_run_prefill(home: Path) -> dict:
    """The newest run's limits and intake model/budget, to prefill the form (UI convenience only)."""
    rs = runs(home)
    if not rs:
        return {"from": None, "limits": None, "model": None, "budget": None}
    run = rs[0]
    st = read_json(run / "status/intake-1.json")
    req = request_of(run, "intake-1")
    lim = read_yaml(run / "policy/limits.yaml")
    return {"from": run.name, "limits": lim if isinstance(lim, dict) else None,
            "model": st.get("model") or req.get("model"), "budget": num(st.get("budget_usd") or req.get("budget_usd"))}


def limits_from(form: dict) -> dict:
    """policy/limits.yaml from the form: every key required, nothing filled in."""
    if not isinstance(form, dict):
        raise Refused("limits missing")
    missing = [k for k in LIMIT_ORDER if form.get(k) in (None, "", [])]
    if missing:
        raise Refused(f"limits missing: {', '.join(missing)}")
    out: dict = {}
    for k in L.LIMIT_KEYS:
        v = num(form[k])
        if v is None or v <= 0:
            raise Refused(f"{k} must be a positive number")
        out[k] = int(v) if float(v).is_integer() else v
    net = form["network"]
    if isinstance(net, str):
        net = [x for x in re.split(r"[\s,]+", net) if x]
    if not isinstance(net, list) or not net or not all(isinstance(d, str) and DOMAIN_RE.match(d.lower()) for d in net):
        raise Refused("network must be a list of plain domains")
    out["network"] = [d.lower() for d in net]
    if form["release"] not in ("github", "update", "none"):
        raise Refused("release must be github, update or none")
    out["release"] = form["release"]
    if not isinstance(form["commit_author"], str) or not L.AUTHOR_RE.match(form["commit_author"].strip()):
        raise Refused('commit_author must be "Name <email>"')
    out["commit_author"] = form["commit_author"].strip()
    if form.get("local_models"):   # optional: the user's local model server (host:port)
        if not re.match(r"^[a-z0-9.-]+:\d{1,5}$", str(form["local_models"]).strip()):
            raise Refused("local_models must be host:port, e.g. host.docker.internal:11434")
        out["local_models"] = str(form["local_models"]).strip()
    return out


def spawn(cmd: list[str], log: Path) -> int:
    """Start the launcher detached (its own session, output to log), as the user would with nohup."""
    with open(log, "ab") as out:
        p = subprocess.Popen(cmd, cwd=REPO, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT,
                             start_new_session=True)
    return p.pid


SOURCE_RE = re.compile(r"^(?:(?P<kind>github):(?P<gh>[A-Za-z0-9-]{1,39}/[A-Za-z0-9._-]{1,100})|(?P<pk>path):(?P<dir>/[^@\s]*))(?:@(?P<ref>[A-Za-z0-9._/-]+))?$")


def start_run(home: Path, body: dict) -> dict:
    name = body.get("name")
    if not isinstance(name, str) or not NAME_RE.match(name):
        raise Refused("bad run name: letters, digits, '.', '_' and '-', starting with a letter or digit")
    run = inside(home, name)
    if run.parent != home.resolve() or name in ("library", "records"):
        raise Refused("bad run name")
    if run.exists() or run.is_symlink():
        raise Refused(f"{name} already exists", 409)
    if launcher_pids(run):
        raise Refused(f"a launcher is already running for {name}", 409)
    idea, model, budget = body.get("idea"), body.get("model"), body.get("budget")
    if not isinstance(idea, str) or not idea.strip():
        raise Refused("idea missing")
    if not isinstance(model, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:\[\]-]{0,99}", model):
        raise Refused("model missing or not a model id")
    b = num(budget)
    if b is None or b <= 0:
        raise Refused("intake budget must be a positive number")
    limits = limits_from(body.get("limits"))
    if b > limits["session_usd_max"]:
        raise Refused("intake budget is over session_usd_max")
    # a change run starts from existing code: an earlier run here, a GitHub repo or a folder on this Mac. The user chose
    # no login for this (2026-11-20): anyone who can open the control room can start one.
    prev, source = body.get("from"), body.get("source")
    if prev not in (None, "") and source not in (None, ""):
        raise Refused("start from an earlier run or a source, not both")
    if prev not in (None, ""):
        if not isinstance(prev, str) or not NAME_RE.match(prev) or prev in ("library", "records") or prev == name:
            raise Refused("bad earlier run to start from")
        pr = inside(home, prev)
        if pr.parent != home.resolve() or not any((pr / "repos").glob("*.git")):
            raise Refused(f"{prev} has no code to start from")
    src = None
    if source not in (None, ""):
        m = SOURCE_RE.match(source.strip()) if isinstance(source, str) else None
        if not m:
            raise Refused("bad source: github:OWNER/NAME or path:/FOLDER, optionally @BRANCH")
        kind, what = ("github", m["gh"]) if m["kind"] else ("path", m["dir"])
        if kind == "path" and not Path(what).is_dir():
            raise Refused(f"no folder {what} on this Mac")
        src = f"{kind}:{what}" + (f"@{m['ref']}" if m["ref"] else "")
    if limits["release"] == "update" and not (src or "").startswith("github:"):
        raise Refused("pushing back (release: update) needs a GitHub source")
    uv = shutil.which("uv")
    if not uv:
        raise Refused("Can't start: the launcher isn't set up on this machine (uv isn't on the control room's PATH).", 500)
    run.mkdir()
    (run / "policy").mkdir()
    (run / "policy/limits.yaml").write_text(yaml.safe_dump(limits, sort_keys=False, default_flow_style=None, width=1000))
    (run / "idea.md").write_text(idea.rstrip() + "\n")
    cmd = [uv, "run", "--quiet", "runtime/launcher.py", "start", str(run), "--idea", str(run / "idea.md"),
           "--model", model, "--budget", f"{b:g}"] + (["--from", f"run:{prev}"] if prev else []) + (["--from", src] if src else [])
    pid = spawn(cmd, home / f"{name}-launcher.log")
    return {"started": name, "pid": pid, "command": cmd, "log": f"{name}-launcher.log"}


def alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def kill(pid: int, sig: int) -> None:
    try:
        os.kill(pid, sig)
    except (ProcessLookupError, PermissionError):
        pass


def docker_kill(names: list[str]) -> None:
    if names:
        subprocess.run(["docker", "kill", *names], capture_output=True, timeout=60)


def stop_run(home: Path, name: str, body: dict) -> dict:
    """Stop the run's launcher (Ctrl-C, then SIGTERM if it lingers) and kill its containers."""
    run = get_run(home, name)
    if body.get("confirm") != name:
        raise Refused("confirm with the run's name")
    pids = launcher_pids(run)
    for p in pids:
        kill(p, signal.SIGINT)
    deadline = time.time() + 10
    while time.time() < deadline and any(alive(p) for p in pids):
        time.sleep(0.5)
    left = [p for p in pids if alive(p)]
    for p in left:
        kill(p, signal.SIGTERM)
    names = run_containers(home, run)
    docker_kill(names)
    return {"stopped": name, "launcher_pids": pids, "terminated": left, "containers": names}


# ---- library, records, plan ----------------------------------------------

def run_log(home: Path, name: str) -> list[dict]:
    """Every event of a run, oldest first, each with a stable id: its sessions' tool calls (with
    duration and error) and messages from logs/<sid>.jsonl; starts, finishes, refusals and kills
    from status/; job output from logs/<sid>.job.log; and the launcher's own HOME/<run>-launcher.log
    (its lines carry no time, so each takes the time of the event it names, else the one before)."""
    run = get_run(home, name)
    logs = sorted((run / "logs").glob("*.jsonl")) + sorted((run / "logs").glob("*.job.log"))
    launcher_log = home / f"{run.name}-launcher.log"
    stamp = (tuple((p.name, mtime(p), p.stat().st_size) for p in logs), mtime(run / "status"),
             max((mtime(p) for p in (run / "status").glob("*.json")), default=0), mtime(launcher_log))

    def make() -> list[dict]:
        ss = run_sessions(home, run)
        files = history(run)
        ev: list[dict] = []
        for s in ss:
            sid = s["id"]
            req = request_of(run, sid)
            if s["state"] == "refused":
                ev.append({"id": f"{sid}~refused", "at": s["started"] or 0, "sid": sid, "type": "lifecycle", "error": True,
                           "text": f"refused by the launcher: {s.get('reason_refused') or ''}"[:400]})
                continue
            if not s["started"]:
                continue
            who = "job (no network)" if s["kind"] == "job" else f"{s['role']} · {M.family(s['model'])} · ${s['budget'] or 0:g}"
            why = str(req.get("reason") or "")
            ev.append({"id": f"{sid}~start", "at": s["started"], "sid": sid, "type": "lifecycle", "error": False,
                       "text": f"started · {who} · by {s['parent']}" + (f" — {' '.join(why.split())[:200]}" if why else "")})
            log = run / "logs" / f"{sid}.jsonl"
            if s["kind"] == "session" and log.is_file():
                for i, (at, kind, label, secs, *rest) in enumerate(all_steps(log)):
                    if kind == "think":
                        continue
                    err = bool(rest and rest[0])
                    ev.append({"id": f"{sid}~{i}", "at": at, "sid": sid, "type": "command" if kind == "tool" else "message",
                               "text": label, "seconds": secs, "error": err})
            if s["finished"] and s["state"] not in ("running", "waiting-limit"):
                kinds = sorted({p.split("/")[0] for _, p in files.get(sid, [])})
                bad = (s.get("stop") not in (None, "success")) or bool(s.get("killed"))
                if s["kind"] == "job":
                    jl = run / "logs" / f"{sid}.job.log"
                    out = jl.read_text(errors="replace") if jl.is_file() else str(s.get("final") or "")
                    lines = [x for x in out.splitlines() if x.strip()]
                    code = s.get("exit_code")
                    bad = code not in (None, 0, "0")
                    ev.append({"id": f"{sid}~end", "at": s["finished"], "sid": sid, "type": "lifecycle", "error": bad,
                               "text": f"job ended, exit {code}: {lines[-1][:160] if lines else '(no output)'}",
                               "detail": clip(out, 4000)[0]})
                else:
                    for i, p in enumerate(sorted({p for _, p in files.get(sid, []) if p.startswith("decision/")})):
                        f = run / "artifacts" / p
                        title = title_of(f.read_text(errors="replace")[:4000], p) if f.is_file() else p
                        ev.append({"id": f"{sid}~dec~{i}", "at": s["finished"], "sid": sid, "type": "decision", "error": False,
                                   "text": f"decision: {plain(title, 160)}", "path": f"artifacts/{p}"})
                    ev.append({"id": f"{sid}~end", "at": s["finished"], "sid": sid, "type": "lifecycle", "error": bad,
                               "text": f"{'killed' if s.get('killed') else 'finished'}: {s.get('stop') or '?'} · {money_s(s.get('cost'))}"
                                       + (f" → {', '.join(kinds)}" if kinds else "")})
        ev.sort(key=lambda e: e["at"])
        if launcher_log.is_file():
            times = {}
            for e in ev:
                if e["id"].endswith("~start"):
                    times[("started", e["sid"])] = e["at"]
                elif e["id"].endswith("~end"):
                    times[("finished", e["sid"])] = e["at"]
            last = ev[0]["at"] if ev else 0
            extra = []
            for i, line in enumerate(launcher_log.read_text(errors="replace").splitlines()):
                if not line.strip():
                    continue
                m = re.match(r"^(started|finished|refused|resumed)\s+([a-z0-9][a-z0-9-]*)", line)
                at = times.get((m.group(1), m.group(2))) if m else None
                last = at or last
                extra.append({"id": f"launcher~{i}", "at": last, "sid": "launcher", "type": "lifecycle",
                              "error": bool(re.search(r"refused|error|Traceback|failed", line, re.I)), "text": line[:400]})
            ev = sorted(ev + extra, key=lambda e: e["at"])
        return ev
    return cached(("runlog", str(run)), stamp, make)


def money_s(x: object) -> str:
    v = num(x)
    return f"${v:.2f}" if v is not None else "$?"


# ---- learning: what the harness has learned ------------------------------------

RUN_NAME_RE = re.compile(r"\b[a-z][a-z0-9]*(?:-[a-z0-9]+)*-\d+\b")
APPLIES_RES = [re.compile(p, re.I) for p in (
    r"\b(?:if|when|where) the (?:ledger|product|idea|run|contract) (?:has|states|serves|is|uses|needs|names)\s+([^.;:\n]{3,70})",
    r"\b(?:for|in) (network servers?|real-time [a-z ]{2,30}|multiplayer [a-z ]{2,30}|web apps?|CLIs?|HTTP [a-z ]{0,30}|browser [a-z ]{2,30})",
    r"\bonly (?:for|when) ([^.;:\n]{3,70})",
)]
KIND_WORDS = {"network server": ("network", "server", "socket", "websocket", "http"), "real-time": ("real-time", "realtime", "lag", "tick", "timing"),
              "web / browser": ("browser", "web", "html", "page"), "game": ("game", "player", "multiplayer"),
              "cli": ("cli", "command line"), "http api": ("http", "api")}


def no_scores(text: str) -> str:
    """Drop references to scorecard results (scores stay off the site)."""
    text = re.sub(r"\s*\([^()]*scorecard[^()]*\)", "", text, flags=re.I)
    text = re.sub(r"records/notes/scorecard-[^\s;,)]*\s*(?:\([^)]*\))?[;,]?\s*", "", text)
    return text


def practice_sections(home: Path, text: str) -> list[dict]:
    """practice.md split at its '## ' sections, each with its status, what it was learned from and
    when it applies, read approximately from its own words."""
    vers = practice_versions(text)
    kept = {v["version"] for v in vers if "kept" in v["tags"]}
    restored = {v["version"] for v in vers if "restored" in v["tags"]}
    run_names = {p.name for p in runs(home)}
    out = []
    for part in re.split(r"\n(?=## )", text)[1:]:
        head, _, body = part.partition("\n")
        title = head[3:].strip()
        m = re.search(r"\(v(\d+)(?:,\s*([^)]*))?\)", title)
        v = int(m.group(1)) if m else None
        status = ("restored" if v in restored else "kept" if v in kept else "on trial" if m and "trial" in (m.group(2) or "")
                  else "kept" if v else "base")
        src = " ".join(re.findall(r"^Source:\s*(.*)$", body, re.M))
        lm = re.search(r"Lessons from ([A-Za-z0-9-]+)", title)
        named = {r for r in RUN_NAME_RE.findall(src)} | ({lm.group(1)} if lm else set())
        learned = sorted(r for r in named if r in run_names)
        notes = sorted(r for r in named if r not in run_names and (home / "records/notes" / f"{r}.md").is_file())
        props = sorted(set(re.findall(r"process-proposals? ([a-z0-9][a-z0-9-]+)", src)))
        applies = "—"
        for rx in APPLIES_RES:
            am = rx.search(body)
            if am:
                applies = am.group(0).strip()[:90]
                break
        clean = "\n".join(ln for ln in body.strip().splitlines() if not ln.startswith("Source:"))
        low = (applies if applies != "—" else "").lower()
        kinds = [k for k, words in KIND_WORDS.items() if any(w in low for w in words)]
        out.append({"title": re.sub(r"\s*\(v\d+[^)]*\)", "", title), "version": v, "status": status, "text": no_scores(clean)[:6000],
                    "learned_from": learned, "notes": notes, "proposals": props, "applies_when": applies, "kinds": kinds})
    return out


def trial_index(home: Path) -> dict[str, str]:
    """trial file name -> run that holds artifacts/trial/<name>."""
    out: dict[str, str] = {}
    for r in runs(home):
        d = r / "artifacts/trial"
        for f in d.glob("*") if d.is_dir() else []:
            out.setdefault(f.name, r.name)
    return out


def api_learning(home: Path) -> dict:
    lib = home / "library"
    practice = lib / "process/practice.md"
    text = practice.read_text(errors="replace") if practice.is_file() else ""
    trials = trial_index(home)
    timeline = []
    hist = {int(m.group(1)): f for f in (lib / "process/history").glob("practice-v*.md")
            if (m := re.fullmatch(r"practice-v(\d+)\.md", f.name))}
    for v in practice_versions(text):
        tl = []
        for t in re.findall(r"artifacts/trial/([A-Za-z0-9._-]+)", v["text"]):
            if t in trials and (trials[t], t) not in tl:
                tl.append((trials[t], t))
        ev = sorted({r for r in RUN_NAME_RE.findall(v["header"] + " " + v["text"]) if (home / r).is_dir()})
        timeline.append({"version": v["version"], "tags": v["tags"], "header": no_scores(v["header"]), "change": no_scores(v["text"]),
                         "runs": ev, "trials": [{"run": r, "path": f"artifacts/trial/{t}"} for r, t in tl],
                         "previous": f"process/history/practice-v{v['version'] - 1}.md" if (v["version"] - 1) in hist else None})
    older = [{"version": n, "path": f"process/history/{f.name}", "at": mtime(f)} for n, f in sorted(hist.items(), reverse=True)
             if n not in {t["version"] for t in timeline}]
    roles = []
    for f in sorted((lib / "roles").glob("*.yaml")):
        y = read_yaml(f)
        y = y if isinstance(y, dict) else {}
        roles.append({"path": f"roles/{f.name}", "name": f.stem, "version": y.get("version"), "purpose": y.get("purpose"),
                      "lineage": no_scores(str(y.get("lineage") or "")), "at": mtime(f),
                      "history": [f"roles/history/{h.name}" for h in sorted((lib / "roles/history").glob(f"{f.stem}-v*.yaml"))]})
    seeds = [{"path": f"seed/{f.name}", "name": f.stem} for f in sorted((lib / "seed").glob("*.yaml"))]
    return {"sections": practice_sections(home, text), "timeline": timeline, "older": older, "roles": roles, "seeds": seeds,
            "costs": cost_table(home), "lessons": run_lessons(home), "kinds": list(KIND_WORDS)}


def cost_table(home: Path) -> list[dict]:
    """Per task type and model: sessions, mean cost and minutes (records/sessions.jsonl), and the
    retrospectives' held / rework / failed counts (records/notes/*.outcomes.jsonl)."""
    rec = home / "records"
    outcome: dict[tuple[str, str], str] = {}
    for f in (rec / "notes").glob("*.outcomes.jsonl"):
        for line in f.read_text(errors="replace").splitlines():
            try:
                o = json.loads(line)
                outcome[(str(o["run"]), str(o["session"]))] = str(o.get("outcome"))
            except (json.JSONDecodeError, KeyError, TypeError):
                continue
    agg: dict[tuple[str, str], dict] = {}
    p = rec / "sessions.jsonl"
    for line in p.read_text(errors="replace").splitlines() if p.is_file() else []:
        try:
            f = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(f, dict):
            continue
        k = (str(f.get("task_type") or f.get("role") or "?"), str(f.get("model") or "?"))
        a = agg.setdefault(k, {"task": k[0], "model": k[1], "sessions": 0, "cost": 0.0, "minutes": 0.0, "held": 0, "rework": 0, "failed": 0})
        a["sessions"] += 1
        a["cost"] += num(f.get("cost_usd")) or 0
        a["minutes"] += num(f.get("minutes")) or 0
        o = outcome.get((str(f.get("run")), str(f.get("session"))))
        if o in ("held", "rework", "failed"):
            a[o] += 1
    out = []
    for a in agg.values():
        n = a["sessions"]
        out.append({**a, "mean_cost": round(a["cost"] / n, 3), "mean_minutes": round(a["minutes"] / n, 1),
                    "cost": round(a["cost"], 2), "minutes": round(a["minutes"], 1)})
    return sorted(out, key=lambda a: -a["cost"])


def run_lessons(home: Path) -> list[dict]:
    """Each run's retrospective note (records/notes/<run>.md, a note with an outcomes file or named
    for a run; never the scorecard's), with its first lines as a summary."""
    d = home / "records/notes"
    names = {p.name for p in runs(home)}
    out = []
    for f in sorted(d.glob("*.md"), key=mtime, reverse=True) if d.is_dir() else []:
        if f.stem.startswith("scorecard") or not (f.stem in names or (d / f"{f.stem}.outcomes.jsonl").is_file()):
            continue
        text = no_scores(f.read_text(errors="replace"))
        lines = [ln for ln in text.splitlines() if ln.strip() and not ln.startswith("---")]
        out.append({"run": f.stem, "path": f"notes/{f.name}", "title": title_of(text, f.stem), "at": mtime(f),
                    "summary": "\n".join(ln for ln in lines[1:6]), "text": text[:40000], "is_run": f.stem in names})
    return out


def api_home_file(home: Path, area: str, rel: str) -> dict:
    """A file under HOME/library or HOME/records."""
    if area not in ("library", "records"):
        raise Refused("bad area", 404)
    if area == "records" and re.search(r"(^|/)scorecard", rel):
        raise Refused("scores stay off the site", 404)
    return {"path": f"{area}/{rel}", **read_text_file(inside(home / area, rel))}


def plan_usage(home: Path) -> dict | None:
    """The plan's latest usage report (Launcher.plan_usage), from the newest transcript of any run."""
    try:
        logs = sorted((p for r in runs(home) for p in (r / "logs").glob("*.jsonl")), key=mtime, reverse=True)
    except OSError:
        return None
    for log in logs[:5]:
        with open(log, "rb") as fh:
            fh.seek(max(0, log.stat().st_size - 65536))
            info = L.Launcher.plan_usage(fh.read().decode(errors="replace").splitlines())
        if not info:
            continue
        windows = []
        for name, w in (info.get("unifiedWindows") or {}).items():
            if isinstance(w, dict):
                windows.append({"name": name, "used": num(w.get("utilization")), "resets_at": num(w.get("resetsAt")),
                                "status": w.get("status")})
        return {"windows": windows, "status": info.get("status"), "as_of": mtime(log), "from": log.parent.parent.name}
    return None


# ---- live updates -------------------------------------------------------------

def signature(home: Path) -> dict[str, float]:
    """Per run, the newest change to its status files, questions or approvals."""
    out: dict[str, float] = {}
    for r in runs(home):
        best = 0.0
        for d in (r / "status", r / "artifacts/question", r / "policy/approvals"):
            if d.is_dir():
                best = max(best, mtime(d))
                for f in d.iterdir():
                    if f.name not in L.NOT_SESSIONS:   # run.json and plan.json are rewritten every few seconds
                        best = max(best, mtime(f))
        out[r.name] = best
    return out


# ---- v2: one watcher, run models, merge patches ------------------------------------------------

BOOT = f"{int(time.time()):x}"
RING = 64            # patches kept per run for Last-Event-ID replay
ACTIVE_FOR = 600     # a run someone looked at stays watched this long after the last request


def merge_patch(old: dict, new: dict) -> dict:
    """An RFC 7386 merge patch of the top-level sections that changed (whole sections are replaced)."""
    patch = {k: v for k, v in new.items() if old.get(k) != v}
    patch.update({k: None for k in old if k not in new})
    return patch


def apply_patch(doc: dict, patch: dict) -> dict:
    out = dict(doc)
    for k, v in patch.items():
        if v is None:
            out.pop(k, None)
        elif isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = apply_patch(out[k], v)
        else:
            out[k] = v
    return out


class RunState:
    def __init__(self, run: Path) -> None:
        self.run = run
        self.tails: dict[str, M.LogTail] = {}
        self.model: dict | None = None
        self.rev = 0
        self.ring: list[tuple[int, dict]] = []
        self.stamp: tuple = ()
        self.seen = 0.0


class Watcher:
    """The only thread that reads run files for v2: once a second it checks mtimes, reads appended
    transcript bytes (LogTail), and rebuilds a run's model when something changed; subscribers wait
    on a condition and receive merge patches of the sections that changed (at most one per second)."""

    def __init__(self, home: Path) -> None:
        self.home = home
        self.runs: dict[str, RunState] = {}
        self.cond = threading.Condition()
        self.tick = 0
        self.home_rev = 0
        self.lock = threading.Lock()
        self.base: dict[str, tuple] = {}
        self.thread: threading.Thread | None = None

    def start(self) -> None:
        if not self.thread:
            self.thread = threading.Thread(target=self.loop, daemon=True)
            self.thread.start()

    def loop(self) -> None:
        while True:
            try:
                self.poll()
            except Exception as e:  # noqa: BLE001 - a bad file must not stop the watcher
                print(f"watcher: {e!r}", file=sys.stderr)
            time.sleep(1)

    def state(self, name: str) -> RunState:
        run = get_run(self.home, name)
        with self.lock:
            st = self.runs.get(name)
            if st is None:
                st = self.runs[name] = RunState(run)
            st.seen = time.time()
        return st

    def stamp_of(self, st: RunState) -> tuple:
        run = st.run
        files = list((run / "status").glob("*.json"))
        return (len(files), max((mtime(f) for f in files if f.name not in L.NOT_SESSIONS), default=0), mtime(run / "status"),
                mtime(run / "artifacts"), mtime(run / "policy/approvals"), mtime(run / "artifacts/question"),
                mtime(run / "history.git/refs/heads/main"), mtime(run / "requests"))

    def refresh(self, st: RunState, force: bool = False) -> bool:
        """Read new transcript bytes and rebuild the model if anything changed; True if it did."""
        stats = M.statuses(st.run)
        want = {sid for sid, d in stats.items() if d.get("state") in ("running", "waiting-limit")}
        leads = sorted((sid for sid, d in stats.items() if M.role_of(d) == "lead"), key=lambda s: num(stats[s].get("started_at")) or 0)
        want |= set(leads[-1:])
        grew = False
        for sid in want:
            log = st.run / "logs" / f"{sid}.jsonl"
            if sid not in st.tails and log.is_file():
                st.tails[sid] = M.LogTail(log)
            if sid in st.tails and st.tails[sid].feed():
                grew = True
        for sid in list(st.tails):
            if sid not in want:
                del st.tails[sid]
        stamp = self.stamp_of(st)
        if not (force or grew or stamp != st.stamp or st.model is None):
            return False
        st.stamp = stamp
        model = M.build(self.home, st.run, tails={k: t.steps for k, t in st.tails.items()},
                        launcher_alive=bool(launcher_pids(st.run)), base=self.baseline(st.run), code=self.code(st.run.name),
                        practice=practice_version(self.home, st.run, statuses(st.run)))
        old = st.model or {}
        patch = merge_patch(old, model)
        if not patch and st.model is not None:
            return False
        st.model = model
        st.rev += 1
        st.ring = (st.ring + [(st.rev, patch)])[-RING:]
        return True

    def baseline(self, run: Path) -> dict:
        key = (run.name, len(runs(self.home)))
        hit = self.base.get(run.name)
        if hit and hit[0] == key and time.time() - hit[1] < 600:
            return hit[2]
        b = M.baseline(self.home, run, M.idea_key(run))
        self.base[run.name] = (key, time.time(), b)
        return b

    def code(self, name: str) -> list:
        try:
            return api_code(self.home, name)["repos"]
        except Refused:
            return []

    def poll(self) -> None:
        self.tick += 1
        changed = False
        now = time.time()
        with self.lock:
            states = list(self.runs.values())
        for st in states:
            live = st.model is not None and st.model.get("state") in ("running", "waiting")
            if now - st.seen > ACTIVE_FOR and not live:
                continue
            if self.refresh(st):
                changed = True
        sig = signature(self.home)
        if sig != getattr(self, "_sig", None):
            self._sig = sig
            self.home_rev += 1
            changed = True
        if changed:
            with self.cond:
                self.cond.notify_all()

    def model(self, name: str) -> RunState:
        st = self.state(name)
        if st.model is None:
            self.refresh(st, force=True)
        return st


WATCH: Watcher | None = None


def watcher(home: Path) -> Watcher:
    global WATCH
    if WATCH is None or WATCH.home != home:
        WATCH = Watcher(home)
        WATCH.start()
    return WATCH


def model_view(m: dict, story_limit: int = 60) -> dict:
    """The model as the run page first needs it: requirement rows and older story items load separately."""
    v = dict(m)
    v["reqs"] = {k: x for k, x in m["reqs"].items() if k != "rows"}
    v["story"] = {"items": m["story"][:story_limit], "more": len(m["story"]) > story_limit,
                  "cursor": m["story"][story_limit - 1]["id"] if len(m["story"]) > story_limit else None}
    return v


def api_v2_home(home: Path) -> dict:
    """Home: the runs list, the running runs' progress, waiting questions, plan and practice."""
    base = api_runs(home)
    w = watcher(home)
    live = []
    for r in base["runs"]:
        if r["state"] in ("running", "paused"):
            m = w.model(r["name"]).model or {}
            live.append({"run": r["name"], "title": m.get("title"), "description": m.get("description"), "phases": m.get("phases"), "reqs": model_view(m)["reqs"] if m else None,
                         "leadLine": (m.get("now") or {}).get("leadLine"), "working": (m.get("now") or {}).get("working"),
                         "startedAt": m.get("startedAt"), "costUsd": m.get("costUsd")})
    return {**base, "live": live, "questionsAll": api_questions(home)["questions"]}


def v2_logs(home: Path, name: str, q: dict) -> dict:
    """The run's log, newest first, paged by cursor (the id of the oldest event already shown)."""
    ev = run_log(home, name)
    filt = q.get("filter") or "happened"
    agent, text = q.get("agent") or "", (q.get("q") or "").lower()
    keep = {"happened": lambda e: e["type"] in ("message", "lifecycle", "decision") or e["error"],
            "all": lambda e: True, "commands": lambda e: e["type"] == "command",
            "errors": lambda e: e["error"], "lifecycle": lambda e: e["type"] == "lifecycle"}.get(filt)
    if keep is None:
        raise Refused("bad filter")
    out = [e for e in reversed(ev) if keep(e) and (not agent or e["sid"] == agent) and (not text or text in e["text"].lower() or text in e["sid"])]
    cur = q.get("cursor")
    if cur:
        idx = next((i for i, e in enumerate(out) if e["id"] == cur), None)
        out = out[idx + 1:] if idx is not None else out
    try:
        limit = max(1, min(int(q.get("limit", 80)), 300))
    except ValueError:
        raise Refused("bad limit")
    page = out[:limit]
    return {"events": page, "cursor": page[-1]["id"] if len(out) > limit else None, "agents": sorted({e["sid"] for e in ev}),
            "newest": ev[-1]["id"] if ev else None}


IDEMPOTENT: dict[str, tuple[float, int, dict]] = {}


# ---- HTTP -------------------------------------------------------------------

def host_allowed(host: str, hosts: set[str], port: int | None) -> bool:
    if not hosts:
        return True
    if host in hosts:
        return True
    m = re.fullmatch(r"([A-Za-z0-9.-]+):(\d+)", host)
    if not m or (port is not None and int(m.group(2)) != port):
        return False
    name = m.group(1).lower().rstrip(".")
    return name == "localhost" or name.endswith((".local", ".ts.net"))


class Handler(BaseHTTPRequestHandler):
    home: Path
    hosts: set[str] = set()
    port: int | None = None
    protocol_version = "HTTP/1.1"

    def send(self, code: int, body: bytes, kind: str, extra: dict | None = None) -> None:
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        for k, v in (extra or {"Cache-Control": "no-store"}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def json(self, code: int, data: object) -> None:
        self.send(code, json.dumps(data, default=str).encode(), "application/json")

    def host_ok(self) -> bool:
        """Only requests addressed to a bound address, or to a name no outside DNS can point here
        (localhost, *.local, a Tailscale *.ts.net name): no DNS rebinding."""
        return host_allowed(self.headers.get("Host", ""), self.hosts, self.port)

    def do_HEAD(self) -> None:  # noqa: N802
        self.do_GET()

    def do_GET(self) -> None:  # noqa: N802
        if not self.host_ok():
            return self.send(403, b"wrong host", "text/plain")
        u = urlsplit(self.path)
        path, q = unquote(u.path), {k: v[-1] for k, v in parse_qs(u.query).items()}
        try:
            if path.startswith("/api/"):
                return self.api_get(path[4:], q)
            if path.startswith("/run/"):
                return self.old_timeline(path)
            return self.static(path)
        except Refused as e:
            return self.json(e.code, {"error": str(e)})

    def api_get(self, path: str, q: dict) -> None:
        h = self.home
        parts = [p for p in path.split("/") if p]
        if parts[:1] == ["v2"]:
            return self.api_v2(parts[1:], q)
        if parts == ["plan"]:
            return self.json(200, plan_usage(h))
        if parts == ["new-run"]:
            return self.json(200, new_run_prefill(h))
        if parts == ["settings"]:
            return self.json(200, token_status())
        if parts == ["metro"]:
            names = [n for n in q.get("runs", "").split(",") if n][:12]
            return self.json(200, api_metro(h, names or None))
        if parts == ["questions"]:
            return self.json(200, api_questions(h))
        if parts == ["learning"]:
            return self.json(200, api_learning(h))
        if len(parts) == 2 and parts[0] in ("library", "records") and parts[1] == "file":
            return self.json(200, api_home_file(h, parts[0], q.get("path", "")))
        if len(parts) >= 2 and parts[0] == "runs":
            name = parts[1]
            if parts[2:] == ["artifact"]:
                return self.json(200, api_artifact(h, name, q.get("path", ""), q.get("rev")))
            if parts[2:] == ["code"]:
                return self.json(200, api_code(h, name))
            if len(parts) == 4 and parts[2] == "code" and parts[3].endswith(".zip"):
                fname, data = code_zip(h, name, parts[3][:-4], q.get("ref", ""))
                return self.send(200, data, "application/zip", {"Content-Disposition": f'attachment; filename="{fname}"',
                                                                "Cache-Control": "no-store"})
            if parts[2:] == ["questions"]:
                return self.json(200, api_question(h, name))
            if len(parts) == 4 and parts[2] == "sessions":
                return self.json(200, api_session(h, name, parts[3]))
            if len(parts) == 5 and parts[2] == "sessions" and parts[4] == "log":
                try:
                    off, lim = int(q.get("offset", 0)), int(q.get("limit", 200))
                except ValueError:
                    raise Refused("bad offset or limit")
                return self.json(200, api_log(h, name, parts[3], off, lim))
        raise Refused("not found", 404)

    def api_v2(self, parts: list[str], q: dict) -> None:
        h = self.home
        if parts == ["home"]:
            return self.json(200, api_v2_home(h))
        if parts == ["stream"]:
            return self.stream(q.get("scope", "home"), q.get("last"))
        if len(parts) >= 2 and parts[0] == "runs":
            name = parts[1]
            if len(parts) == 2:
                st = watcher(h).model(name)
                tag = f'"{BOOT}-{st.rev}"'
                if self.headers.get("If-None-Match") == tag:
                    return self.send(304, b"", "application/json", {"ETag": tag, "Cache-Control": "no-cache"})
                body = json.dumps({**model_view(st.model), "rev": st.rev, "boot": BOOT}, default=str).encode()
                return self.send(200, body, "application/json", {"ETag": tag, "Cache-Control": "no-cache"})
            if parts[2:] == ["story"]:
                items = watcher(h).model(name).model["story"]
                before = q.get("before")
                if before:
                    idx = next((i for i, x in enumerate(items) if x["id"] == before), -1)
                    items = items[idx + 1:]
                lim = max(1, min(int(q.get("limit", "60") or 60), 300))
                return self.json(200, {"items": items[:lim], "more": len(items) > lim, "cursor": items[lim - 1]["id"] if len(items) > lim else None})
            if parts[2:] == ["reqs"]:
                return self.json(200, watcher(h).model(name).model["reqs"])
            if parts[2:] == ["logs"]:
                return self.json(200, v2_logs(h, name, q))
            if len(parts) == 4 and parts[2] == "sessions":
                return self.json(200, api_session(h, name, parts[3]))
        raise Refused("not found", 404)

    def stream(self, scope: str, last: str | None) -> None:
        """Server-sent events for one scope: home | run:<run> | logs:<run>. Sends hello, then a snapshot
        (or, with Last-Event-ID / ?last= from this boot, the missed patches), then patches as the
        watcher sees changes, log events for logs scopes, and a ping every 25 s."""
        m = re.fullmatch(r"(home)|(run|logs):([A-Za-z0-9][A-Za-z0-9._-]{0,99})", scope or "")
        if not m:
            raise Refused("bad scope")
        kind, name = (m.group(1) or m.group(2)), m.group(3)
        w = watcher(self.home)
        st = w.model(name) if name else None
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.end_headers()
        self.close_connection = True

        def emit(event: str, data: object, eid: str | None = None) -> None:
            self.wfile.write((f"id: {eid}\n" if eid else "") .encode() + f"event: {event}\ndata: {json.dumps(data, default=str)}\n\n".encode())
            self.wfile.flush()

        try:
            self.wfile.write(b"retry: 3000\n\n")
            emit("hello", {"boot": BOOT, "scope": scope})
            last = self.headers.get("Last-Event-ID") or last
            if kind == "run":
                sent = 0
                lb, _, lr = (last or "").partition("-")
                if lb == BOOT and lr.isdigit() and any(r == int(lr) + 1 for r, _ in st.ring):
                    for r, patch in st.ring:
                        if r > int(lr):
                            emit("patch", patch, f"{BOOT}-{r}")
                    sent = st.rev
                else:
                    emit("snapshot", {**model_view(st.model), "rev": st.rev, "boot": BOOT}, f"{BOOT}-{st.rev}")
                    sent = st.rev
            elif kind == "home":
                emit("snapshot", api_v2_home(self.home), f"{BOOT}-h{w.home_rev}")
                sent = w.home_rev
            else:
                seen = {e["id"] for e in run_log(self.home, name)}
                sent = 0
            beat = time.time()
            while True:
                with w.cond:
                    w.cond.wait(timeout=25)
                if kind == "run":
                    st = w.state(name)
                    for r, patch in st.ring:
                        if r > sent:
                            emit("patch", patch, f"{BOOT}-{r}")
                            sent = r
                elif kind == "home":
                    if w.home_rev != sent or any(s.rev and s.model and s.model.get("state") == "running" for s in w.runs.values()):
                        sent = w.home_rev
                        emit("snapshot", api_v2_home(self.home), f"{BOOT}-h{sent}")
                        time.sleep(1)
                else:
                    w.state(name)
                    new = [e for e in run_log(self.home, name) if e["id"] not in seen]
                    if new:
                        seen |= {e["id"] for e in new}
                        emit("log", new[-50:])
                if time.time() - beat >= 25:
                    self.wfile.write(b": ping\n\n")
                    self.wfile.flush()
                    beat = time.time()
        except (BrokenPipeError, ConnectionResetError, OSError):
            return

    def do_POST(self) -> None:  # noqa: N802
        if not self.host_ok():
            return self.send(403, b"wrong host", "text/plain")
        origin = self.headers.get("Origin")
        if origin and urlsplit(origin).netloc != self.headers.get("Host", ""):
            return self.json(403, {"error": "cross-origin request refused"})
        if not self.headers.get("Content-Type", "").startswith("application/json"):
            return self.json(415, {"error": "send JSON"})
        try:
            n = int(self.headers.get("Content-Length") or 0)
            if n > 2_000_000:
                raise Refused("too large", 413)
            body = json.loads(self.rfile.read(n) or b"{}")
            if not isinstance(body, dict):
                raise Refused("send a JSON object")
            parts = [p for p in unquote(urlsplit(self.path).path).split("/") if p]
            key = self.headers.get("Idempotency-Key")
            if key:
                now = time.time()
                for k in [k for k, v in IDEMPOTENT.items() if now - v[0] > 600]:
                    IDEMPOTENT.pop(k, None)
                hit = IDEMPOTENT.get(f"{key}:{self.path}")
                if hit:
                    return self.json(hit[1], hit[2])
            try:
                result = self.post(parts, body)
            except Refused as e:
                result = (e.code, {"error": str(e)})
            if key:
                IDEMPOTENT[f"{key}:{self.path}"] = (time.time(), result[0], result[1])
            return self.json(result[0], result[1])
        except Refused as e:
            return self.json(e.code, {"error": str(e)})
        except (json.JSONDecodeError, ValueError):
            return self.json(400, {"error": "bad JSON"})

    def post(self, parts: list[str], body: dict) -> tuple[int, dict]:
        if True:
            if parts == ["api", "runs"]:
                return 200, start_run(self.home, body)
            if parts == ["api", "settings", "token"]:
                return 200, set_token(body)
            if len(parts) == 4 and parts[:2] == ["api", "runs"] and parts[3] == "answer":
                return 200, answer(self.home, parts[2], body)
            if len(parts) == 4 and parts[:2] == ["api", "runs"] and parts[3] == "stop":
                return 200, stop_run(self.home, parts[2], body)
        raise Refused("not found", 404)

    def old_timeline(self, path: str) -> None:
        """The launcher's own timeline page, as before (rebuilt on each visit)."""
        m = re.fullmatch(r"/run/([^/]+)(/|/sessions/([a-z0-9][a-z0-9-]{0,62})\.html|/timeline\.html)?", path)
        if not m:
            raise Refused("not found", 404)
        run = get_run(self.home, m.group(1))
        if m.group(2) is None:
            return self.send(302, b"", "text/plain", {"Location": f"/run/{run.name}/"})
        L.build_timeline(run)
        if m.group(3):
            f = run / "logs/sessions" / f"{m.group(3)}.html"
            if not f.is_file():
                raise Refused("not found", 404)
            return self.send(200, f.read_bytes(), "text/html; charset=utf-8")
        page = (run / "logs/timeline.html").read_text()
        back = f'<p><a href="/runs/{run.name}">← control room</a></p>'
        return self.send(200, page.replace("<main>", "<main>" + back, 1).encode(), "text/html; charset=utf-8")

    def static(self, path: str) -> None:
        rel = path.lstrip("/")
        if rel.startswith("assets/") or rel in ("favicon.svg", "favicon.ico"):
            f = inside(DIST, rel)
            if f.is_file():
                kind = mimetypes.guess_type(f.name)[0] or "application/octet-stream"
                return self.send(200, f.read_bytes(), kind, {"Cache-Control": "public, max-age=31536000, immutable"})
            raise Refused("not found", 404)
        index = DIST / "index.html"
        if not index.is_file():
            return self.send(500, b"ui/dist is missing: run npm run build in control-room/ui", "text/plain")
        return self.send(200, index.read_bytes(), "text/html; charset=utf-8")

    def handle(self) -> None:
        try:
            super().handle()
        except (ConnectionResetError, BrokenPipeError):
            pass   # a browser dropped a kept-alive connection

    def log_message(self, *args: object) -> None:
        pass


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("home", type=Path, help="the folder holding the runs")
    ap.add_argument("--bind", required=True, action="append", help="address to listen on (repeatable), e.g. the Tailscale IP")
    ap.add_argument("--port", type=int, required=True)
    a = ap.parse_args()
    Handler.home = a.home.resolve()
    Handler.hosts = {f"{b}:{a.port}" for b in a.bind} | {f"[{b}]:{a.port}" for b in a.bind if ":" in b}
    Handler.port = a.port
    ThreadingHTTPServer.daemon_threads = True
    servers = [ThreadingHTTPServer((b, a.port), Handler) for b in a.bind]
    for b, srv in zip(a.bind, servers):
        print(f"control room on http://{b}:{a.port}/")
        if srv is not servers[-1]:
            threading.Thread(target=srv.serve_forever, daemon=True).start()
    servers[-1].serve_forever()


if __name__ == "__main__":
    main()
