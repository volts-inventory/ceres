"""The control room's run model: everything one run's screens show, built from the run's records.

Pure functions, no HTTP. It reads status/, logs/, artifacts/, policy/, history.git and requests/,
and never writes. Every display mapping (role -> phase, story titles, which steps are routine)
is a small table at the top of this file. Fields read approximately from agents' prose are
marked basis "approx" so the UI can show "≈" and link to the sources. No model calls.

    build(home, run, tails=None) -> RunModel (a dict; see control-room/README.md)
    LogTail: byte-offset tailing of a transcript; its steps equal steps() of the whole file.
"""

from __future__ import annotations

import importlib.util
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import yaml

if "launcher" in sys.modules:
    L = sys.modules["launcher"]
else:
    _spec = importlib.util.spec_from_file_location("launcher", Path(__file__).resolve().parent.parent / "runtime/launcher.py")
    L = importlib.util.module_from_spec(_spec)
    sys.modules["launcher"] = L
    _spec.loader.exec_module(L)

# ---- display tables ------------------------------------------------------------------

PHASES = [("idea", "Idea"), ("spec", "Spec"), ("build", "Build"), ("check", "Check"), ("ship", "Ship"), ("learn", "Learn")]

# role (file stem; "job" for jobs) -> phase. A role not listed goes by its id's prefix, else "check".
ROLE_PHASE = {
    "intake": "spec", "interpreter": "spec", "panelist": "spec", "ledger-reviewer": "spec",
    "lead": "build", "steward": "build", "progress": "build", "main-builder": "build", "builder": "build",
    "solo-builder": "build", "contract-writer": "build", "architect": "build", "qa": "build",
    "reviewer": "check", "evaluator": "check", "evaluator-brief-only": "check", "mutation": "check", "saboteur": "check", "job": "check",
    "merger": "ship", "acceptance": "ship", "releaser": "ship",
    "retrospective": "learn", "librarian": "learn", "trial-checker": "learn",
}
# Swimlane groups (phase-like, with the lead and steward on their own row group).
LANE_GROUP = {"lead": "team", "steward": "team", "progress": "team", "advisor": "team", "auditor": "team"}
LANE_GROUPS = [("spec", "Spec"), ("team", "Running the team"), ("build", "Build"), ("check", "Check"), ("ship", "Ship · Learn")]
ROLE_NAMES = {
    "intake": "Intake", "interpreter": "Interpreters", "panelist": "Panel", "ledger-reviewer": "Ledger review",
    "lead": "Lead", "steward": "Steward", "main-builder": "Builder", "builder": "Builder", "solo-builder": "Solo builder",
    "qa": "QA", "reviewer": "Reviewer", "evaluator": "Evaluators", "evaluator-brief-only": "Brief-only evaluator",
    "mutation": "Mutation tests", "saboteur": "Saboteur", "job": "Test jobs", "merger": "Merger", "acceptance": "Acceptance",
    "releaser": "Releaser", "retrospective": "Retro", "librarian": "Librarian",
}
# Story: an artifact kind's headline becomes an item; routine kinds collapse into "+N quiet steps".
ARTIFACT_STORY = {
    "brief": ("spec", "Intake restated the idea"), "criteria-ledger": ("spec", "Draft requirements"),
    "criteria-ledger-final": ("spec", "Requirements frozen"), "question": ("spec", "A question for you"),
    "org": ("build", "The lead planned the team"), "contract": ("build", "Contract for builder and QA"),
    "build-notes": ("build", "Builder finished a version"), "tests": ("build", "QA's tests"),
    "review": ("check", "Review"), "verdict": ("check", "Verdict"), "mutation-report": ("check", "Mutation report"),
    "merge": ("ship", "Merge"), "acceptance": ("ship", "Acceptance"), "release": ("ship", "Release"),
    "trial": ("learn", "Trial"), "process-proposal": ("learn", "Proposal"), "role-proposal": ("learn", "Role proposal"),
    "decision": (None, "Decision"),
}
ROUTINE_KINDS = {"staffing", "interpretation", "handoff", "roles", "toolchain", "ticket", "idea", "tickets", "change-request"}
ROUTINE_ROLES = {"interpreter", "panelist", "steward", "lead", "job"}
CONFIG = Path(os.environ.get("CERES_DATA") or Path(__file__).resolve().parent.parent.parent / "data").expanduser() / "config/control-room.json"   # the user's own settings, e.g. {"quiet_minutes": 10}
LATER_GAP = 3600

ROW_ID = r"[A-Z]{1,3}(?:-[A-Z]{1,3})?-?\d+[a-z]?"   # R1, F-3, R-L5, CH-9
PASS_RE = re.compile(rf"^\s*(PASS|FAIL)\s+({ROW_ID})\b(.*)$")
MORE_IDS_RE = re.compile(rf"(?:\s*(?:\+|,|&|and)\s*{ROW_ID}\b)*")   # further ids right after the first
TAP_RE = re.compile(rf"^\s*(ok|not ok)\s+\d+\s+-\s+({ROW_ID})\b(.*)$")


# ---- small helpers ---------------------------------------------------------------------

def read_json(p: Path) -> dict:
    try:
        d = json.loads(p.read_text())
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def read_yaml(p: Path) -> object:
    try:
        return yaml.safe_load(p.read_text())
    except (OSError, yaml.YAMLError):
        return None


def num(x: object) -> float | None:
    try:
        return float(x)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None


def mtime(p: Path) -> float:
    try:
        return p.stat().st_mtime
    except OSError:
        return 0.0


def front_matter(text: str) -> tuple[dict, str]:
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n?", text, re.S)
    if not m:
        return {}, text
    try:
        fm = yaml.safe_load(m.group(1))
    except yaml.YAMLError:
        fm = None
    return (fm if isinstance(fm, dict) else {}), text[m.end():]


def plain(text: str, n: int = 200) -> str:
    t = re.sub(r"[*`#_>]+", "", text)
    t = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", t)
    t = re.sub(r"\b([0-9a-f]{7})[0-9a-f]{5,33}\b", r"\1", t)
    t = " ".join(t.split())
    return t if len(t) <= n else t[: n - 1].rstrip() + "…"


def sentence(text: str, n: int = 160) -> str:
    s = plain(text, 800)
    m = re.match(r"(.{12,}?[.!?])(\s+[A-Z(\[]|$)", s)
    return plain(m.group(1) if m else s, n)


def headline(path: Path) -> str:
    try:
        text = path.read_text(errors="replace")[:6000]
    except OSError:
        return path.name
    fm, body = front_matter(text)
    for ln in body.splitlines():
        if ln.startswith("# "):
            return plain(ln[2:], 140)
    return plain(str(fm.get("title") or fm.get("id") or path.stem), 140)


def role_of(d: dict) -> str:
    if d.get("kind") == "job":
        return "job"
    return Path(str(d.get("role") or "")).stem or "other"


def phase_of_role(role: str, sid: str) -> str:
    if role in ROLE_PHASE:
        return ROLE_PHASE[role]
    for r, ph in ROLE_PHASE.items():
        if role.startswith(r + "-") or sid.startswith(r):
            return ph
    return "check"


def family(model: object) -> str:
    m = re.search(r"(haiku|sonnet|opus)", str(model or ""))
    return m.group(1) if m else "other"


# ---- transcripts: steps, and byte-offset tailing ------------------------------------------

def step_label(name: str, inp: dict) -> str:
    if name == "Bash":
        return "Bash · " + " ".join(str(inp.get("command") or "").split())[:90]
    for k in ("file_path", "path", "pattern", "url", "description"):
        if inp.get(k):
            v = re.sub(r"/(?:ceres|aule)/(?:repo/|repos/)?", "", " ".join(str(inp[k]).split()))
            return f"{name} {v[-80:] if k in ('file_path', 'path') else v[:80]}"
    return name


class LogTail:
    """Steps of a stream-json transcript ([at, kind, label, seconds or None, error]), read from a
    byte offset: feed() reads only what was appended since the last call."""

    def __init__(self, path: Path) -> None:
        self.path, self.offset, self.buf = path, 0, b""
        self.steps: list[list] = []
        self.calls: dict[str, list] = {}

    def feed(self) -> bool:
        try:
            size = self.path.stat().st_size
        except OSError:
            return False
        if size < self.offset:            # the file was replaced: start again
            self.__init__(self.path)
        if size == self.offset:
            return False
        with open(self.path, "rb") as fh:
            fh.seek(self.offset)
            data = fh.read(size - self.offset)
        self.offset = size
        lines = (self.buf + data).split(b"\n")
        self.buf = lines.pop()             # an unfinished last line waits for the next feed
        for line in lines:
            self.line(line.decode(errors="replace"))
        return True

    def line(self, line: str) -> None:
        if '"assistant"' not in line and '"tool_result"' not in line:
            return
        try:
            ev = json.loads(line)
        except ValueError:
            return
        if not isinstance(ev, dict) or ev.get("type") not in ("assistant", "user"):
            return
        at = L.stamp(ev.get("timestamp"))
        if at is None:
            return
        msg = ev.get("message") if isinstance(ev.get("message"), dict) else {}
        for c in msg.get("content") if isinstance(msg.get("content"), list) else []:
            if not isinstance(c, dict):
                continue
            t = c.get("type")
            if t == "tool_use":
                inp = c.get("input") if isinstance(c.get("input"), dict) else {}
                row = [round(at, 1), "tool", step_label(str(c.get("name")), inp), None, False]
                self.calls[str(c.get("id"))] = row
                self.steps.append(row)
            elif t == "tool_result" and str(c.get("tool_use_id")) in self.calls:
                row = self.calls[str(c.get("tool_use_id"))]
                row[3] = round(max(0.0, at - row[0]), 1)
                row[4] = bool(c.get("is_error"))
            elif t == "text" and str(c.get("text") or "").strip() and ev.get("type") == "assistant":
                self.steps.append([round(at, 1), "text", " ".join(str(c["text"]).split())[:200], 0, False])
            elif t == "thinking":
                self.steps.append([round(at, 1), "think", "thinking…", 0, False])


def steps_of(path: Path) -> list[list]:
    """All steps of a transcript, from scratch."""
    t = LogTail(path)
    t.feed()
    if t.buf:
        t.line(t.buf.decode(errors="replace"))
    return t.steps


# ---- records ------------------------------------------------------------------------------

def statuses(run: Path) -> dict[str, dict]:
    out = {}
    for st in (run / "status").glob("*.json"):
        if st.name in L.NOT_SESSIONS:
            continue
        d = read_json(st)
        if d:
            out[st.stem] = d
    return out


def history(run: Path) -> dict[str, list[str]]:
    """Session id -> artifact paths it wrote (from history.git commit subjects), read-only host git."""
    hg = run / "history.git"
    if not hg.is_dir():
        return {}
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null", "HOME": "/nonexistent"}
    try:
        r = subprocess.run(["git", "-c", "core.hooksPath=/dev/null", f"--git-dir={hg}", "log", "--reverse", "--name-only", "--format=@@%s"],
                           capture_output=True, env=env, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return {}
    out: dict[str, list[str]] = {}
    sid = None
    for line in r.stdout.decode(errors="replace").splitlines():
        if line.startswith("@@"):
            sid = line[2:].split(" ", 1)[0]
        elif line.strip() and sid:
            out.setdefault(sid, []).append(line.strip())
    return out


def sessions(run: Path, stats: dict[str, dict]) -> list[dict]:
    out = []
    for sid, d in stats.items():
        role = role_of(d)
        start = num(d.get("started_at"))
        if start is None:
            for q in (run / "logs" / f"{sid}.jsonl", run / "logs" / f"{sid}.job.log"):
                if q.is_file():
                    start = getattr(q.stat(), "st_birthtime", q.stat().st_mtime)
                    break
        out.append({"sid": sid, "role": role, "model": d.get("model"), "state": d.get("state"), "stop": d.get("stop"),
                    "start": start, "end": num(d.get("finished_at")), "cost": num(d.get("cost_usd")), "budget": num(d.get("budget_usd")),
                    "parent": d.get("parent"), "kind": "job" if d.get("kind") == "job" else "session", "killed": d.get("killed"),
                    "exit": d.get("exit_code"), "final": str(d.get("final") or ""), "output": str(d.get("output") or ""),
                    "repo_note": str(d.get("repo_note") or ""), "commit": d.get("commit"), "phase": phase_of_role(role, sid)})
    return sorted(out, key=lambda s: s["start"] or 0)


def failed(s: dict) -> bool:
    if s["state"] == "refused" or s.get("killed"):
        return True
    if s["kind"] == "job":
        return s["exit"] not in (None, 0, "0") and s["state"] == "finished"
    return s["state"] == "finished" and s["stop"] not in (None, "success")


def span(ss: list[dict]) -> tuple[float | None, float | None, bool, set[str]]:
    """Start, end, running, later sessions: the run ends at its last session before an idle hour
    after its first acceptance session ended, or before the first session the user started by hand
    after acceptance (sessions from there on are 'later')."""
    rows = [s for s in ss if s["start"] and s["state"] != "refused"]
    live = any(s["state"] in ("running", "waiting-limit") for s in rows)
    if not rows:
        return None, None, live, set()
    acc = min((s["end"] for s in rows if s["role"] == "acceptance" and s["end"]), default=None)
    covered = rows[0]["end"] or rows[0]["start"]
    later: set[str] = set()
    for s in rows[1:]:
        by_hand = s.get("parent") == "user" and acc is not None and s["start"] > acc   # started by the user after acceptance
        if later or by_hand or (acc is not None and covered >= acc and s["start"] > covered + LATER_GAP):
            later.add(s["sid"])
            continue
        covered = max(covered, s["end"] or s["start"])
    if any(s["state"] in ("running", "waiting-limit") for s in rows if s["sid"] in later):
        later = set()
    end = time.time() if live else max((s["end"] or s["start"]) for s in rows if s["sid"] not in later)
    return rows[0]["start"], end, live, later


def run_time(run: Path, ss: list[dict]) -> dict:
    """A run's time, the one definition every screen uses: minutes from the requirements' approval
    (else the first session's start) to the run's end, without later sessions; a running run ends now."""
    t0, t1, live, later = span(ss)
    a = approval_at(run)
    base = a if a and t0 and t1 and t0 <= a <= t1 else t0
    return {"minutes": round((t1 - base) / 60, 1) if base and t1 else None, "from": "approval" if base == a and a else "start",
            "since": base, "startedAt": t0, "endedAt": t1, "live": live, "later": later}


def approval_times(run: Path) -> dict[str, tuple[float, str]]:
    """When each answer file in policy/approvals/ was written: the start of the first session whose request
    waited on it (`after:`), which the launcher starts as soon as the file appears ("fact"); else the
    file's mtime ("approx": copies and checkouts reset it)."""
    waits: dict[str, float] = {}
    st = statuses(run)
    for f in (run / "logs/requests").glob("*--*.yaml") if (run / "logs/requests").is_dir() else []:
        req = read_yaml(f)
        after = str(req.get("after") or "") if isinstance(req, dict) else ""
        sid = f.stem.split("--", 1)[1]
        start = num(st.get(sid, {}).get("started_at"))
        if after.startswith("policy/approvals/") and start:
            name = after.split("/", 2)[2]
            waits[name] = min(waits.get(name, start), start)
    out = {}
    for p in (run / "policy/approvals").glob("*"):
        if p.is_file():
            out[p.name] = (waits[p.name], "fact") if p.name in waits else (mtime(p), "approx")
    return out


def approval_at(run: Path) -> float | None:
    ts = [t for t, _ in approval_times(run).values()]
    return min(ts) if ts else None


def questions(run: Path) -> list[dict]:
    out = []
    for f in sorted((run / "artifacts/question").glob("*.md")):
        fm, body = front_matter(f.read_text(errors="replace"))
        ans = str(fm.get("answer_file") or fm.get("answer_in") or "")
        if not re.match(r"^policy/approvals/[A-Za-z0-9._-]+$", ans) or ".." in ans:
            continue
        if not (run / ans).exists():
            title = next((plain(ln[2:], 120) for ln in body.splitlines() if ln.startswith("# ")), f.stem)
            out.append({"path": f"artifacts/question/{f.name}", "title": title, "answer_file": ans, "since": mtime(f)})
    return out


# ---- sections -------------------------------------------------------------------------------

def phases(run: Path, ss: list[dict], live: bool) -> list[dict]:
    """Idea·Spec·Build·Check·Ship·Learn: done, current or todo; fix rounds are loops on Check;
    a merge the launcher didn't move main for marks Ship with an alert."""
    reached: dict[str, float] = {"idea": ss[0]["start"] if ss and ss[0]["start"] else 0}
    for s in ss:
        if s["start"] and s["state"] != "refused" and s["phase"] not in reached:
            reached[s["phase"]] = s["start"]
    builds = [s for s in ss if s["role"] in ("main-builder", "builder", "solo-builder") and s["state"] != "refused"]
    loops = max(0, len(builds) - 1)
    refused = any(s["role"] == "merger" and "not moved" in s["repo_note"] for s in ss)
    running = [s for s in ss if s["state"] in ("running", "waiting-limit")]
    order = [k for k, _ in PHASES]
    if live and running:
        cur = max((order.index(s["phase"]) for s in running), default=0)
    else:
        cur = max((order.index(k) for k in reached), default=0)
    out = []
    for i, (k, label) in enumerate(PHASES):
        status = "done" if i < cur or (not live and k in reached) else "current" if i == cur and live else "todo"
        out.append({"key": k, "label": label, "status": status, "at": reached.get(k), "loops": loops if k == "check" else 0,
                    "alert": refused if k == "ship" else False, "basis": "fact"})
    return out


def ledger_rows(run: Path) -> tuple[list[dict], str | None]:
    """Requirement rows from the final criteria ledger: table rows, bullets or numbered items, best effort."""
    d = run / "artifacts/criteria-ledger-final"
    files = sorted(d.glob("*.md"), key=lambda f: (mtime(f), f.name)) if d.is_dir() else []
    if not files:
        return [], None
    f = files[-1]
    rel = f"artifacts/criteria-ledger-final/{f.name}"
    rows, seen, group = [], set(), ""
    for i, ln in enumerate(f.read_text(errors="replace").splitlines(), 1):
        h = re.match(r"^#{2,4}\s+(.*)", ln)
        if h:
            group = plain(h.group(1), 60)
            continue
        m = (re.match(rf"^\|\s*\**({ROW_ID})\**\s*\|\s*([^|]+)\|", ln)
             or re.match(rf"^\s*[-*]\s+\**({ROW_ID})\**[.:)]?\s+(.+)", ln)
             or re.match(rf"^\*\*({ROW_ID})[.:]?\s+(.+?)\*\*", ln)
             or re.match(r"^(\d{1,3})\.\s+\*\*(.+?)\*\*", ln))
        if m and m.group(1) not in seen:
            seen.add(m.group(1))
            gid = re.match(r"[A-Z]+", m.group(1))
            rows.append({"id": m.group(1), "group": gid.group(0) if gid else group, "section": group, "text": plain(m.group(2), 180),
                         "status": "not-yet", "evidence": [{"path": rel, "line": i, "text": plain(ln, 200)}]})
    return rows, rel


def requirements(run: Path, ss: list[dict]) -> dict:
    """Rows from the final ledger; status from literal PASS/FAIL <id> (or TAP ok/not ok N - <id>) lines in
    the newest test jobs on main's commit (or the newest commit any job ran on). Approx: tests are the
    agents', and a row may be covered by several lines."""
    rows, ledger = ledger_rows(run)
    main = str(read_json(run / "status/run.json").get("main_commit") or "")
    jobs = [s for s in ss if s["kind"] == "job" and s["state"] == "finished" and s["commit"]]
    commit = main if any(j["commit"] == main for j in jobs) else (jobs[-1]["commit"] if jobs else None)
    on = [j for j in jobs if j["commit"] == commit]
    by = {r["id"]: r for r in rows}
    sources = []
    for j in reversed(on):   # newest first: a newer line for the same id wins
        jl = run / "logs" / f"{j['sid']}.job.log"
        text = jl.read_text(errors="replace") if jl.is_file() else j["output"]
        hit = False
        for k, ln in enumerate(text.splitlines(), 1):
            m = PASS_RE.match(ln) or TAP_RE.match(ln)
            if not m:
                continue
            ok = m.group(1) in ("PASS", "ok")
            ids = [m.group(2)] + re.findall(ROW_ID, MORE_IDS_RE.match(m.group(3)).group(0))
            ev = {"path": f"logs/{j['sid']}.job.log" if jl.is_file() else f"status/{j['sid']}.json", "line": k, "text": plain(ln, 200)}
            for rid in ids:   # "ok 34 - O3 + O5 every request…" names two rows
                r = by.get(rid)
                if r is None:
                    continue
                hit = True
                if r["status"] == "not-yet":
                    r["status"] = "passing" if ok else "failing"
                    r["evidence"].append(ev)
                elif r["status"] == "passing" and not ok and len(r["evidence"]) and r["evidence"][-1]["path"] == ev["path"]:
                    r["status"] = "failing"   # a FAIL in the same job as a PASS: the row is not all passing
                    r["evidence"].append(ev)
        if hit:
            sources.append({"sid": j["sid"], "commit": (j["commit"] or "")[:7]})
    passing = sum(1 for r in rows if r["status"] == "passing")
    failing = sum(1 for r in rows if r["status"] == "failing")
    return {"total": len(rows), "passing": passing, "failing": failing, "notYet": len(rows) - passing - failing,
            "basis": "approx", "ledger": ledger, "sources": sources, "commit": (commit or "")[:7] or None,
            "onMain": bool(commit and commit == main), "rows": rows}


def acceptance(run: Path) -> dict | None:
    """The newest acceptance: its decision (as written), a one-line headline and the things it leaves to the user."""
    d = run / "artifacts/acceptance"
    files = sorted(d.glob("*.md"), key=lambda f: (mtime(f), f.name)) if d.is_dir() else []
    if not files:
        return None
    f = files[-1]
    text = f.read_text(errors="replace")
    body = front_matter(text)[1]
    dm = re.search(r"^#+\s*((?:decision|verdict|done|result|outcome)\b[^\n]*)\n((?:(?!#)[^\n]*\n?){0,30})", body, re.I | re.M)
    head = (dm.group(1) + "\n" + dm.group(2) if dm else body[:3000]).lower()
    no = re.search(r"not accepted|\breject|done:\s*no\b|not done|verdict:\W*(fail|not)", head)
    yes = re.search(r"\baccept(ed)?\b|\bdone\b|verdict:\W*(pass|accept)", head)
    outcome = ("not accepted" if no and (not yes or no.start() < yes.start()) else "accepted") if (no or yes) else None
    line = ""
    if dm:
        lead = re.sub(r"^(decision|verdict|result|outcome)\W*", "", dm.group(1), flags=re.I).strip()
        rest = " ".join(dm.group(2).split())
        line = sentence((lead + (". " if lead and not re.search(r"[.!?)]$", plain(lead)) else " ") + rest).strip(), 200)
    checks = []
    for m in re.finditer(r"^#+\s*([^\n]*(?:hand-check|for the user|check yourself|yourself|not verified|unverified|not run)[^\n]*)\n((?:(?!#)[^\n]*\n?){0,20})", body, re.I | re.M):
        items = [plain(re.sub(r"^\s*[-*\d.]+\s*", "", x), 200) for x in m.group(2).splitlines() if re.match(r"^\s*([-*]|\d+\.)\s", x)]
        checks += items or [sentence(m.group(2), 200)]
    for m in re.finditer(r"^\s*[-*]\s*Not run by anyone:\s*(.+)$", body, re.M | re.I):
        if not checks:
            checks.append(plain(m.group(1), 200))
    return {"path": f"artifacts/acceptance/{f.name}", "outcome": outcome, "line": line, "checks": [c for c in checks if c][:8],
            "title": headline(f)}


def lead_line(run: Path, ss: list[dict], tails: dict[str, list[list]]) -> tuple[str | None, str | None]:
    """The lead's latest one-line status: a running lead's last message, else the newest lead's final message."""
    leads = [s for s in ss if s["role"] == "lead" and s["state"] != "refused"]
    if not leads:
        return None, None
    s = leads[-1]
    if s["state"] == "running":
        text = next((x[2] for x in reversed(tails.get(s["sid"], [])) if x[1] == "text"), "")
        if text:
            return sentence(text, 180), s["sid"]
    return (sentence(s["final"], 180) or None), s["sid"]


def what_did(s: dict, run: Path, files: dict[str, list[str]]) -> str:
    """One line on what a session did: the first sentence of its final message, else the headline of
    what it wrote, else its job's last line."""
    if s["kind"] == "job":
        lines = [x for x in s["output"].splitlines() if x.strip()]
        p = sum(1 for x in lines if PASS_RE.match(x) and x.strip().startswith("PASS"))
        fl = sum(1 for x in lines if x.strip().startswith("FAIL"))
        if p or fl:
            return f"{p} pass" + (f", {fl} failing" if fl else "")
        return plain(lines[-1], 100) if lines else ("running" if s["state"] == "running" else "")
    if s["final"]:
        return sentence(s["final"], 120)
    for rel in files.get(s["sid"], []):
        if rel.endswith(".md") and (run / "artifacts" / rel).is_file():
            return headline(run / "artifacts" / rel)
    return "working" if s["state"] == "running" else ""


def lanes(run: Path, ss: list[dict], files: dict, later: set[str]) -> list[dict]:
    rows: dict[str, dict] = {}
    for s in ss:
        if s["state"] == "refused" and not s["start"]:
            continue
        g = LANE_GROUP.get(s["role"]) or (s["phase"] if s["phase"] in dict(LANE_GROUPS) else "check")
        if g == "learn":
            g = "ship"
        lane = rows.setdefault(s["role"], {"group": g, "role": s["role"], "name": ROLE_NAMES.get(s["role"], s["role"].replace("-", " ").capitalize()),
                                           "sessions": []})
        lane["sessions"].append({"sid": s["sid"], "model": "job" if s["kind"] == "job" else family(s["model"]), "start": s["start"],
                                 "end": s["end"] if s["state"] not in ("running", "waiting-limit") else None,
                                 "state": "failed" if failed(s) else ("running" if s["state"] in ("running", "waiting-limit") else s["state"]),
                                 "cost": s["cost"], "what": what_did(s, run, files), "later": s["sid"] in later})
    order = [g for g, _ in LANE_GROUPS]
    return sorted(rows.values(), key=lambda l: (order.index(l["group"]), min((x["start"] or 0) for x in l["sessions"])))


def story(run: Path, ss: list[dict], files: dict, t0: float | None) -> list[dict]:
    """Milestones, newest first: session starts and ends, artifact headlines, merges, approvals and test
    job summaries; routine steps are marked to collapse."""
    items: list[dict] = []
    by = {s["sid"]: s for s in ss}
    builds = 0
    for s in ss:
        if not s["start"]:
            continue
        name = ROLE_NAMES.get(s["role"], s["role"])
        routine = s["role"] in ROUTINE_ROLES
        if s["state"] == "refused":
            items.append({"at": s["start"], "kind": "refused", "phase": s["phase"], "title": f"The launcher refused {s['sid']}",
                          "detail": "", "sid": s["sid"], "routine": False})
            continue
        if s["role"] in ("main-builder", "builder", "solo-builder"):
            builds += 1
            title = "Builder started" if builds == 1 else f"Fix round {builds - 1} started"
            items.append({"at": s["start"], "kind": "start", "phase": "build" if builds == 1 else "check", "title": title,
                          "detail": f"{s['sid']} · {family(s['model'])}", "sid": s["sid"], "routine": False})
        elif not routine:
            items.append({"at": s["start"], "kind": "start", "phase": s["phase"], "title": f"{name} started",
                          "detail": f"{s['sid']} · {family(s['model']) if s['kind'] != 'job' else 'free'}", "sid": s["sid"], "routine": True})
        if s["kind"] == "job" and s["end"]:
            items.append({"at": s["end"], "kind": "tests", "phase": "check", "title": f"Test job {s['sid']}: {what_did(s, run, files) or 'ended'}",
                          "detail": f"exit {s['exit']} · free", "sid": s["sid"], "routine": False, "bad": failed(s)})
        elif s["end"] and s["state"] != "running":
            took = f"{round((s['end'] - s['start']) / 60)} min" if s["start"] else ""
            items.append({"at": s["end"], "kind": "finish", "phase": s["phase"], "title": f"{name} finished" + (f" in {took}" if took else ""),
                          "detail": " · ".join(x for x in (f"${s['cost']:.2f}" if s["cost"] else "", sentence(s["final"], 120)) if x),
                          "sid": s["sid"], "routine": routine, "bad": failed(s)})
        if s["role"] == "merger" and s["end"]:
            moved = "not moved" not in s["repo_note"]
            items.append({"at": s["end"] + 0.1, "kind": "merge", "phase": "ship", "title": "Merged to main" if moved else "Merge refused: main not moved",
                          "detail": plain(s["repo_note"], 140), "sid": s["sid"], "routine": False, "bad": not moved})
        for rel in files.get(sid := s["sid"], []):
            kind = rel.split("/")[0]
            if kind in ROUTINE_KINDS or not rel.endswith((".md", ".yaml")):
                continue
            ph, label = ARTIFACT_STORY.get(kind, (None, kind.replace("-", " ").capitalize()))
            p = run / "artifacts" / rel
            if not p.is_file():
                continue
            hl = headline(p)
            title = hl if hl.lower().startswith(label.lower().split()[0]) else f"{label}: {hl}"
            items.append({"at": (s["end"] or s["start"]) + 0.05, "kind": "artifact", "phase": ph or s["phase"], "title": title,
                          "detail": rel, "sid": sid, "routine": kind not in ARTIFACT_STORY, "path": f"artifacts/{rel}"})
    times = approval_times(run)
    for p in sorted((run / "policy/approvals").glob("*")):
        if p.is_file():
            y = read_yaml(p)
            ok = isinstance(y, dict) and y.get("approve")
            items.append({"at": times[p.name][0], "basis": times[p.name][1], "kind": "approval", "phase": "spec", "title": "You approved" if ok else "You answered",
                          "detail": p.name, "routine": False, "path": f"policy/approvals/{p.name}"})
    items.sort(key=lambda i: i["at"], reverse=True)
    for i, it in enumerate(items):
        it["id"] = f"{int(it['at'] * 10)}-{i}"
        it["minute"] = round((it["at"] - t0) / 60) if t0 else None
    return items


def config() -> dict:
    return read_json(CONFIG)


def baseline(home: Path, run: Path, idea: str | None, cache: dict | None = None) -> dict:
    """Time (from the requirements' approval to the end) and cost of past finished runs: the same idea when
    there are at least 2, else all finished runs; the middle range (min and max dropped) from 5 runs up."""
    rows = []
    for r in sorted(p for p in home.iterdir() if p.is_dir() and p != run and (p / "policy/limits.yaml").is_file()):
        ss = sessions(r, statuses(r))
        t0, t1, live, _ = span(ss)
        if live or not t0 or not t1 or not (r / "artifacts/acceptance").is_dir():
            continue
        start = approval_at(r) or t0
        rows.append((r.name, idea_key(r), (t1 - max(t0, min(start, t1))) / 60, sum(s["cost"] or 0 for s in ss)))
    same = [x for x in rows if idea and x[1] == idea]
    use = same if len(same) >= 2 else rows
    if not use:
        return {"n": 0, "runs": [], "minutes": None, "costUsd": None, "basis": "fact"}
    return {"n": len(use), "runs": [x[0] for x in use], "minutes": [round(v) for v in middle([x[2] for x in use])],
            "costUsd": [round(v, 2) for v in middle([x[3] for x in use])], "sameIdea": use is same,
            "from": "approval", "range": "middle" if len(use) >= 5 else "all", "basis": "fact"}


def middle(vals: list[float]) -> list[float]:
    """The range without the lowest and highest value when there are at least 5, else the whole range."""
    v = sorted(vals)
    if len(v) >= 5:
        v = v[1:-1]
    return [v[0], v[-1]]


def idea_key(run: Path) -> str | None:
    import hashlib
    for p in (run / "artifacts/idea/idea.md", run / "idea.md"):
        if p.is_file():
            return hashlib.sha1(" ".join(p.read_text(errors="replace").split()).lower().encode()).hexdigest()[:12]
    return None


def short_title(title: str) -> str:
    """'A small online multiplayer arena game for 2 to 8 players' -> 'Arena game': the last two words
    before the first 'for/that/with/where/which/in/to' (display only)."""
    head = re.split(r"\s*[:(,;]", plain(title, 200), maxsplit=1)[0]   # 'An offline recipe app (a PWA): ...'
    words = re.split(r"\s+(?:for|that|with|where|which|in|to|so|using)\s+", head, maxsplit=1)[0]
    words = re.sub(r"[^\w\s-]", "", words).split()
    words = [w for w in words if w.lower() not in ("a", "an", "the")]
    return " ".join(words[-2:]).capitalize() if words else ""


def idea_title(run: Path) -> str:
    for p in (run / "artifacts/idea/idea.md", run / "idea.md"):
        if p.is_file():
            return next((plain(ln, 80) for ln in p.read_text(errors="replace").splitlines() if ln.strip()), "")
    return ""


def parse_choices(md: str) -> dict:
    """The answer template's keys (from the question's example YAML) and, for each choice, the
    options the question lists. For display only: the user's answer is written as given."""
    tmpl: dict = {}
    nest: str | None = None
    for block in re.findall(r"```(?:ya?ml)?\s*\n(.*?)```", md, re.S):
        try:
            y = yaml.safe_load(block)
        except yaml.YAMLError:
            continue
        if isinstance(y, dict) and ("approve" in y or len(y) > 1):
            tmpl = y
            break
    ids: list[str] = []
    notes_key = "notes"
    for k, v in tmpl.items():
        if k in ("note", "notes"):
            notes_key = str(k)
        elif k == "approve":
            continue
        elif isinstance(v, dict):
            nest = str(k)
            ids += [str(x) for x in v]
        else:
            ids.append(str(k))
    lines = md.splitlines()
    choices = []
    for cid in ids:
        title, opts, start = "", [], None
        head = re.compile(r"^\s*(?:[-*]\s+)?\*\*\s*" + re.escape(cid) + r"(?![A-Za-z0-9-])[.:\s]*(.*?)\*\*(.*)$")
        for i, ln in enumerate(lines):
            m = head.match(ln)
            if m:
                title, start = (m.group(1) + " " + m.group(2)).strip(" .:*"), i
                break
        if start is not None:
            opt = re.compile(r"^\s*[-*]\s+(?:\*\*\s*([A-Za-z]|\d{1,2})(?:\*\*|[.):])|([A-Za-z]|\d{1,2})(?:[.):]|(?=\s\()))\s*(.*)$")
            for ln in lines[start + 1:]:
                if re.match(r"^\s*(#|\*\*)", ln):
                    break
                m = opt.match(ln)
                if m:
                    opts.append({"id": m.group(1) or m.group(2), "text": m.group(3).replace("**", "").strip()})
                elif opts and ln.strip() and not re.match(r"^\s*[-*]\s", ln):
                    opts[-1]["text"] += " " + ln.strip()
        rec = None
        tm = re.search(r"(?:recommended|default)\W+([A-Za-z]|\d{1,2})\b", title, re.I)
        if tm:
            rec = tm.group(1)
        for o in opts:
            if re.search(r"panel majority|recommended|panel \d-\d|\(panel\)|panel lean", o["text"], re.I):
                rec = rec or o["id"]
        choices.append({"id": cid, "title": re.sub(r"\s*\((?:recommended|default)[^)]*\)", "", title).strip(),
                        "options": opts, "recommended": rec})
    return {"ids": ids, "nest": nest, "notes_key": notes_key, "choices": choices}


def description(run: Path) -> tuple[str, str]:
    """One or two plain sentences on what is being built: the first two goals of the brief (or its first
    paragraph), else the idea's first sentence. Returns (text, source path)."""
    briefs = sorted((run / "artifacts/brief").glob("*.md"), key=lambda f: (mtime(f), f.name)) if (run / "artifacts/brief").is_dir() else []
    if briefs:
        body = front_matter(briefs[-1].read_text(errors="replace"))[1]
        g = re.search(r"^#+\s*goals?\b[^\n]*\n(.*?)(?=^#|\Z)", body, re.I | re.M | re.S)
        part = g.group(1) if g else body
        bullets: list[str] = []
        for x in part.splitlines():   # top-level bullets, with their wrapped continuation lines
            if re.match(r"^([-*]|\d+\.)\s", x):
                bullets.append(re.sub(r"^([-*]|\d+\.)\s+", "", x))
            elif bullets and x.startswith("  ") and not re.match(r"^\s+([-*]|\d+\.)\s", x):
                bullets[-1] += " " + x.strip()
        bullets = [plain(b, 220) for b in bullets]
        if bullets:
            text = " ".join(b if b.endswith((".", "!", "?")) else b + "." for b in bullets[:2])
            return plain(text, 320), f"artifacts/brief/{briefs[-1].name}"
        paras = [p for p in re.split(r"\n\s*\n", part) if p.strip() and not p.lstrip().startswith("#")]
        if paras:
            return sentence(paras[0], 320), f"artifacts/brief/{briefs[-1].name}"
    text, path = idea_text(run)
    return (sentence(text, 240) if text else ""), path


def idea_text(run: Path) -> tuple[str, str]:
    for rel in ("artifacts/idea/idea.md", "idea.md"):
        p = run / rel
        if p.is_file():
            return p.read_text(errors="replace")[:20000], rel
    return "", ""


def settings(run: Path, practice: int | None = None) -> dict:
    """What the user set for this run, as written: limits, the intake session's model and budget, the
    practice version followed, the user's answers (with the options' text from the question), and the ledger."""
    lim = read_yaml(run / "policy/limits.yaml")
    lim = lim if isinstance(lim, dict) else {}
    intake = read_json(run / "status/intake-1.json")
    answers = []
    qs = {}
    for f in sorted((run / "artifacts/question").glob("*.md")):
        fm, body = front_matter(f.read_text(errors="replace"))
        ans = str(fm.get("answer_file") or fm.get("answer_in") or "")
        qs[ans] = (f"artifacts/question/{f.name}", parse_choices(body))
    for p in sorted((run / "policy/approvals").glob("*")):
        if not p.is_file():
            continue
        text = p.read_text(errors="replace")
        y = read_yaml(p)
        y = y if isinstance(y, dict) else {}
        qpath, ch = qs.get(f"policy/approvals/{p.name}", (None, {"choices": [], "nest": None}))
        opts = {c["id"]: c for c in ch.get("choices", [])}
        flat = dict(y.get(ch["nest"]) or {}) if ch.get("nest") and isinstance(y.get(ch["nest"]), dict) else {}
        flat.update({k: v for k, v in y.items() if k not in ("approve", "note", "notes", ch.get("nest")) and not isinstance(v, dict)})
        picks = []
        for k, v in flat.items():
            c = opts.get(str(k))
            o = next((x for x in (c or {}).get("options", []) if x["id"] == str(v)), None)
            picks.append({"id": str(k), "pick": str(v), "title": (c or {}).get("title") or "", "text": plain(o["text"], 200) if o else ""})
        answers.append({"path": f"policy/approvals/{p.name}", "question": qpath, "approve": y.get("approve"), "picks": picks,
                        "notes": plain(str(y.get("notes") or y.get("note") or ""), 600),
                        "comments": [plain(ln.lstrip("# "), 300) for ln in text.splitlines() if ln.lstrip().startswith("#")]})
    led = sorted((run / "artifacts/criteria-ledger-final").glob("*.md"), key=lambda f: (mtime(f), f.name)) if (run / "artifacts/criteria-ledger-final").is_dir() else []
    return {"limits": {k: lim.get(k) for k in ("run_usd_max", "session_usd_max", "concurrency", "session_minutes", "depth",
                                                "team_depth", "release", "network", "commit_author") if k in lim},
            "intake": {"model": intake.get("model"), "budget": num(intake.get("budget_usd"))} if intake else None,
            "practice": practice, "answers": answers,
            "ledger": f"artifacts/criteria-ledger-final/{led[-1].name}" if led else None,
            "sources": sources(run)}


def sources(run: Path) -> list[dict]:
    """A change run's starting code, as the launcher recorded it (status/sources.json); [] for a new product."""
    reps = read_json(run / "status/sources.json").get("repos")
    out = []
    for name, r in (reps.items() if isinstance(reps, dict) else []):
        if isinstance(r, dict):
            out.append({"repo": str(name), "source": str(r.get("source") or ""), "commit": str(r.get("commit") or "")[:12],
                        "earlierRun": r.get("earlier_run"), "github": r.get("github")})
    return out


# ---- the Office view: desks by role group, and handovers that happened ---------------------------

# Display table: role -> office group (its desk cluster). A role not listed is placed by the UI at a spare desk; the floor grows a desk row when it runs out.
OFFICE_GROUP = {
    "intake": "spec", "interpreter": "spec", "panelist": "spec", "ledger-reviewer": "spec",
    "lead": "corner", "steward": "corner", "progress": "corner", "advisor": "corner", "auditor": "corner",
    "main-builder": "build", "builder": "build", "solo-builder": "build", "qa": "build", "contract-writer": "build", "architect": "build",
    "reviewer": "checks", "evaluator": "checks", "evaluator-brief-only": "checks", "mutation": "checks", "saboteur": "checks",
    "job": "rig",
    "merger": "ship", "acceptance": "ship", "releaser": "ship",
    "retrospective": "learn", "librarian": "learn", "trial-checker": "learn",
}
OFFICE_GROUPS = ["spec", "corner", "build", "checks", "rig", "ship", "learn", "hot"]

ART_RE = re.compile(r"/(?:ceres|aule)/artifacts/([A-Za-z0-9._-]+)(?:/([^\s'\"`;|&<>(){}]*))?")
REL_RE = re.compile(r"(?<![\w/.-])artifacts/([A-Za-z0-9._-]+)(?:/([^\s'\"`;|&<>(){}]*))?")
_REFS: dict[str, tuple[tuple, list]] = {}


def refs_of(log: Path, kinds: set[str]) -> list[tuple[float, str, str]]:
    """(at, kind, path or "") for each artifact a session's tool calls named (a Read of the file, or a
    command or search mentioning it). Cached by the log's size and mtime."""
    try:
        stamp = (log.stat().st_size, log.stat().st_mtime, tuple(sorted(kinds)))
    except OSError:
        return []
    hit = _REFS.get(str(log))
    if hit and hit[0] == stamp:
        return hit[1]
    out: list[tuple[float, str, str]] = []
    with open(log, errors="replace") as fh:
        for line in fh:
            if '"tool_use"' not in line or "artifacts" not in line:
                continue
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            at = L.stamp(ev.get("timestamp")) if isinstance(ev, dict) else None
            msg = ev.get("message") if isinstance(ev, dict) else None
            for c in (msg.get("content") if isinstance(msg, dict) else None) or []:
                if not isinstance(c, dict) or c.get("type") != "tool_use" or at is None:
                    continue
                text = json.dumps(c.get("input"), ensure_ascii=False)
                found = {(m.group(1), (m.group(2) or "").rstrip("/")) for rx in (ART_RE, REL_RE) for m in rx.finditer(text)}
                for k, p in found:
                    if k in kinds:
                        out.append((at, k, f"{k}/{p}" if p else ""))
    _REFS[str(log)] = (stamp, out)
    return out


def handovers(run: Path, ss: list[dict], files: dict[str, list[str]]) -> list[dict]:
    """Handovers that happened: a session named, in a tool call, an artifact another role's session had
    written before; attributed to the latest writer of that file (or kind) before the read."""
    adir = run / "artifacts"
    kinds = {p.name for p in adir.iterdir() if p.is_dir()} if adir.is_dir() else set()
    by = {s["sid"]: s for s in ss}
    writes = sorted(((by[sid]["end"] or by[sid]["start"]), sid, p.split("/")[0], p)
                    for sid, fs in files.items() if sid in by and by[sid]["start"] for p in fs)
    seen: set[tuple] = set()
    out = []
    for r in ss:
        log = run / "logs" / f"{r['sid']}.jsonl"
        if r["kind"] != "session" or not log.is_file():
            continue
        for at, kind, path in refs_of(log, kinds):
            cands = [w for w in writes if w[0] <= at + 1 and w[2] == kind and w[1] != r["sid"]
                     and (not path or w[3] == path or w[3].startswith(path + "/"))]
            if not cands:
                continue
            w = by[cands[-1][1]]
            if w["role"] == r["role"] or (w["sid"], r["sid"], kind) in seen:
                continue
            seen.add((w["sid"], r["sid"], kind))
            out.append({"at": round(at, 1), "from": w["role"], "to": r["role"], "kind": kind, "writer": w["sid"], "reader": r["sid"]})
    return sorted(out, key=lambda e: e["at"])


def office(run: Path, ss: list[dict], files: dict[str, list[str]], with_handovers: bool = True) -> dict:
    """Desks for the roles present (group and slot within it; unknown roles get a hot desk) and handovers."""
    desks, used = [], {}
    roles = []
    for s in ss:
        if s["role"] not in roles and not (s["state"] == "refused" and not s["start"]):
            roles.append(s["role"])
    for role in roles:
        g = OFFICE_GROUP.get(role) or next((v for k, v in OFFICE_GROUP.items() if role.startswith(k + "-")), "hot")
        used[g] = used.get(g, -1) + 1
        desks.append({"role": role, "group": g, "slot": used[g], "name": ROLE_NAMES.get(role, role.replace("-", " ").capitalize())})
    return {"desks": desks, "handovers": handovers(run, ss, files) if with_handovers else []}


# ---- the model ------------------------------------------------------------------------------

def build(home: Path, run: Path, tails: dict[str, list[list]] | None = None, launcher_alive: bool | None = None,
          base: dict | None = None, code: list | None = None, practice: int | None = None) -> dict:
    """The whole RunModel for one run. `tails` maps running session ids to their steps (from LogTail);
    when absent they are read from scratch."""
    stats = statuses(run)
    ss = sessions(run, stats)
    files = history(run)
    t0, t1, live, later = span(ss)
    if tails is None:
        tails = {s["sid"]: steps_of(run / "logs" / f"{s['sid']}.jsonl") for s in ss
                 if s["state"] in ("running", "waiting-limit") or s["role"] == "lead"
                 if (run / "logs" / f"{s['sid']}.jsonl").is_file()}
    running = [s for s in ss if s["state"] in ("running", "waiting-limit")]
    if launcher_alive is False and running:
        state = "no-launcher"
    elif running:
        state = "running"
    elif questions(run):
        state = "waiting"
    elif launcher_alive:
        state = "running"   # between sessions: one just ended, the launcher is starting the next
    else:
        state = "ended"
    working = []
    # Last activity: the newest step of a running transcript, or the newest start or end in status/.
    last_act = max([x for s in ss for x in (s["start"], s["end"]) if x], default=None) if running else None
    for s in running:
        st = tails.get(s["sid"], [])
        last = st[-1] if st else None
        if last:
            last_act = max(last_act or 0, last[0])
        working.append({"sid": s["sid"], "role": s["role"], "name": ROLE_NAMES.get(s["role"], s["role"]), "model": s["model"],
                        "since": s["start"], "lastStep": {"at": last[0], "kind": last[1], "label": last[2], "pending": last[1] == "tool" and last[3] is None} if last else None,
                        "text": next((sentence(x[2], 160) for x in reversed(st) if x[1] == "text"), None)})
    line, line_sid = lead_line(run, ss, tails)
    qs = questions(run)
    alerts = [{"kind": "needs-you", "since": q["since"]} for q in qs]
    cfg = config()
    quiet = num(cfg.get("quiet_minutes"))
    if running and quiet and last_act and time.time() - last_act > quiet * 60:
        alerts.append({"kind": "quiet", "since": last_act})
    acc = acceptance(run)
    limits = read_yaml(run / "policy/limits.yaml")
    reqs = requirements(run, ss)
    model = {
        "run": run.name, "state": state, "title": idea_title(run), "short": short_title(idea_title(run)),
        "description": description(run)[0], "descriptionFrom": description(run)[1],
        "idea": {"text": idea_text(run)[0], "path": idea_text(run)[1]}, "settings": settings(run, practice), "startedAt": t0, "endedAt": None if live else t1,
        "minutes": run_time(run, ss)["minutes"], "minutesFrom": run_time(run, ss)["from"],
        "costUsd": round(sum(s["cost"] or 0 for s in ss), 2),
        "limitUsd": num(limits.get("run_usd_max")) if isinstance(limits, dict) else None,
        "approvedAt": approval_at(run),
        "phases": phases(run, ss, live) if ss else [],
        "reqs": reqs,
        "now": {"leadLine": line, "leadSid": line_sid, "working": working, "lastActivityAt": last_act,
                "quietMinutes": quiet},
        "questions": qs, "alerts": alerts,
        "story": story(run, ss, files, t0),
        "lanes": lanes(run, ss, files, later),
        "office": office(run, ss, files),
        "later": sorted(later),
        "counts": {"sessions": sum(1 for s in ss if s["kind"] == "session"), "jobs": sum(1 for s in ss if s["kind"] == "job"),
                   "roles": len({s["role"] for s in ss if s["kind"] == "session"}), "working": len(running)},
        "acceptance": acc,
        "baseline": base if base is not None else baseline(home, run, idea_key(run)),
        "code": code or [],
    }
    if state == "no-launcher":
        outcome = "stopped"
    elif not live and acc:
        outcome = acc["outcome"] or "ended"
    elif not live and any(str(s["stop"] or "").startswith("lost") or s.get("killed") for s in ss):
        outcome = "stopped"
    else:
        outcome = "running" if live else ("stopped" if state == "no-launcher" else "ended")
    model["outcome"] = outcome
    if not live:
        st = next((x for x in model["phases"] if x["key"] == "check"), None)
        lines = []
        if st and st["loops"]:
            lines.append(f"{st['loops']} fix round{'s' if st['loops'] > 1 else ''} after the first build.")
        if any(x["key"] == "ship" and x["alert"] for x in model["phases"]):
            lines.append("A merge was refused (main not moved) before the final merge.")
        trials = list((run / "artifacts/trial").glob("*.md")) if (run / "artifacts/trial").is_dir() else []
        if trials:
            lines.append(f"The librarian wrote {len(trials)} trial{'s' if len(trials) > 1 else ''} for the next runs.")
        model["summary"] = {"outcome": outcome, "headline": acc["line"] if acc else "", "checks": acc["checks"] if acc else [],
                            "proven": reqs["passing"], "total": reqs["total"], "lines": lines[:3]}
    return model
