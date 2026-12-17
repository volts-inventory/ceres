# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml>=6", "pytest>=8"]
# ///
"""Run-model tests on trimmed real runs (control-room/fixtures/home): snapshots of the stable parts
of each model, and byte-offset log tailing equal to reading the whole log.

    uv run --with pyyaml --with pytest pytest control-room/test_runmodel.py -q
    UPDATE_SNAPSHOTS=1 ... to rewrite control-room/fixtures/snapshots.json after an intended change
"""

from __future__ import annotations

import json
import re
import os
import random
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import runmodel as M  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent / "fixtures"))
from make_fixtures import restore_mtimes  # noqa: E402

HOME = Path(__file__).parent / "fixtures/home"
SNAP = Path(__file__).parent / "fixtures/snapshots.json"
RUNS = ["arena-10", "arena-3", "demo-q2", "arena-2"]


def stable(m: dict) -> dict:
    """The parts of a model that don't depend on the clock."""
    return {
        "state": m["state"], "outcome": m["outcome"], "title": m["title"],
        "phases": [(p["key"], p["status"], p["loops"], p["alert"]) for p in m["phases"]],
        "reqs": {k: m["reqs"][k] for k in ("total", "passing", "failing", "notYet", "commit", "onMain")},
        "reqRows": [(r["id"], r["status"]) for r in m["reqs"]["rows"][:12]],
        "story": [(i["kind"], i["phase"], i["title"], i["routine"]) for i in m["story"][:15]],
        "lanes": [(l["group"], l["role"], [s["sid"] for s in l["sessions"]]) for l in m["lanes"]],
        "counts": m["counts"], "questions": [q["title"] for q in m["questions"]],
        "summary": m.get("summary"), "baseline": {k: m["baseline"][k] for k in ("n", "runs", "minutes", "costUsd")},
        "later": m["later"],
    }


@pytest.fixture(scope="module")
def models() -> dict:
    restore_mtimes(HOME)   # a fresh checkout gives every file the checkout time
    return {r: M.build(HOME, HOME / r, launcher_alive=False) for r in RUNS}


def test_approval_time_does_not_need_mtimes(tmp_path: Path) -> None:
    """The approval time comes from the session that waited for the file, not the file's mtime."""
    import os
    import shutil
    home = tmp_path / "home"
    shutil.copytree(HOME / "arena-10", home / "arena-10")
    restore_mtimes(HOME)
    want = M.approval_times(HOME / "arena-10")
    for f in (home / "arena-10/policy/approvals").glob("*"):
        os.utime(f, (1, 1))
    got = M.approval_times(home / "arena-10")
    assert got == want and all(b == "fact" for _, b in got.values())


def test_snapshots(models: dict) -> None:
    got = {r: json.loads(json.dumps(stable(m))) for r, m in models.items()}
    if os.environ.get("UPDATE_SNAPSHOTS") or not SNAP.exists():
        SNAP.write_text(json.dumps(got, indent=1, sort_keys=True))
    want = json.loads(SNAP.read_text())
    for r in RUNS:
        assert got[r] == want[r], r


def test_model_shapes(models: dict) -> None:
    a10 = models["arena-10"]
    assert a10["outcome"] == "accepted" and a10["state"] == "ended"
    assert [p["key"] for p in a10["phases"]] == ["idea", "spec", "build", "check", "ship", "learn"]
    assert a10["reqs"]["basis"] == "approx" and a10["reqs"]["total"] > 0
    row = next(r for r in a10["reqs"]["rows"] if r["status"] == "passing")
    assert row["evidence"][0]["path"].startswith("artifacts/criteria-ledger-final/") and row["evidence"][-1]["text"].startswith("PASS")
    assert a10["summary"]["checks"], "acceptance's hand-check for the user"
    q = models["demo-q2"]
    assert q["questions"] and q["alerts"][0]["kind"] == "needs-you"
    stopped = models["arena-2"]
    assert stopped["state"] == "no-launcher" and stopped["outcome"] == "stopped"
    ids = [i["id"] for i in a10["story"]]
    assert len(ids) == len(set(ids)) and a10["story"] == sorted(a10["story"], key=lambda i: -i["at"])


def test_no_quiet_alert_without_config(models: dict, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(M, "CONFIG", tmp_path / "absent.json")
    m = M.build(HOME, HOME / "arena-2", launcher_alive=True)
    assert all(a["kind"] != "quiet" for a in m["alerts"])
    (tmp_path / "c.json").write_text(json.dumps({"quiet_minutes": 1}))
    monkeypatch.setattr(M, "CONFIG", tmp_path / "c.json")
    m = M.build(HOME, HOME / "arena-2", launcher_alive=True)
    assert m["state"] == "running" and any(a["kind"] == "quiet" for a in m["alerts"])


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_log_append_replay(tmp_path: Path, seed: int) -> None:
    """Feeding a transcript in random chunks (cut mid-line) gives the same steps as reading it whole."""
    src = max((HOME / "arena-10/logs").glob("*.jsonl"), key=lambda p: p.stat().st_size)
    data = src.read_bytes()
    dst = tmp_path / "log.jsonl"
    dst.write_bytes(b"")
    tail = M.LogTail(dst)
    rnd = random.Random(seed)
    i = 0
    while i < len(data):
        n = rnd.randint(1, 5000)
        with open(dst, "ab") as fh:
            fh.write(data[i:i + n])
        i += n
        tail.feed()
    assert tail.steps == M.steps_of(src)
    assert len(tail.steps) > 5


def test_sessions_started_by_hand_after_acceptance_do_not_stretch_the_run() -> None:
    # arena-10: lib-2, started by the user 16 min after close-out, made "time since approval" 2h33m instead of 2h17m.
    def s(sid: str, role: str, start: float, end: float, parent: str = "lead-1") -> dict:
        return {"sid": sid, "role": role, "start": start, "end": end, "state": "finished", "parent": parent}
    ss = [s("intake-1", "intake", 1, 10, "user"), s("build-1", "main-builder", 20, 60), s("accept-1", "acceptance", 70, 80),
          s("lib-1", "librarian", 81, 85), s("lib-2", "librarian", 100, 110, "user")]
    t0, t1, live, later = M.span(ss)
    assert (t0, t1, live) == (1, 85, False) and later == {"lib-2"}


def test_description_idea_settings(models: dict, tmp_path: Path) -> None:
    import shutil
    m = models["arena-10"]
    assert m["descriptionFrom"].startswith("artifacts/brief/") and m["description"].startswith("A small online multiplayer arena game")
    assert m["idea"]["text"].strip() and m["idea"]["path"] in ("artifacts/idea/idea.md", "idea.md")
    s = m["settings"]
    assert s["limits"]["run_usd_max"] and s["limits"]["network"] and s["intake"]["model"]
    assert s["answers"] and s["answers"][0]["picks"] and all(p["pick"] for p in s["answers"][0]["picks"])
    assert any(p["text"] for p in s["answers"][0]["picks"]), "option text from the question"
    assert s["ledger"].startswith("artifacts/criteria-ledger-final/")
    # no brief: the idea's first sentence
    shutil.copytree(HOME / "arena-10", tmp_path / "r")
    shutil.rmtree(tmp_path / "r/artifacts/brief")
    text, path = M.description(tmp_path / "r")
    assert path in ("artifacts/idea/idea.md", "idea.md") and text and text.rstrip("…") in " ".join(M.idea_text(tmp_path / "r")[0].split())


def test_office_desks_cover_every_role(models: dict) -> None:
    for r, m in models.items():
        roles = {s["role"] for s in M.sessions(HOME / r, M.statuses(HOME / r)) if s["start"]}
        desks = {d["role"]: d for d in m["office"]["desks"]}
        assert roles <= set(desks), r
        assert all(d["group"] in M.OFFICE_GROUPS for d in desks.values())
        slots = [(d["group"], d["slot"]) for d in desks.values()]
        assert len(slots) == len(set(slots)), "one desk per role"
    assert {d["role"]: d["group"] for d in models["arena-10"]["office"]["desks"]}.get("job") == "rig"


def test_unknown_role_gets_a_hot_desk() -> None:
    ss = [{"sid": "x-1", "role": "data-wrangler", "state": "finished", "start": 1.0, "end": 2.0, "kind": "session"},
          {"sid": "lead", "role": "lead", "state": "finished", "start": 1.0, "end": 2.0, "kind": "session"}]
    o = M.office(HOME / "arena-10", ss, {}, with_handovers=False)
    assert {d["role"]: d["group"] for d in o["desks"]} == {"data-wrangler": "hot", "lead": "corner"}


def test_a_live_launcher_between_sessions_is_still_running() -> None:
    """Nothing running and no questions, but the launcher is alive (it is starting the next session):
    the run is running, not ended, so the page doesn't flip to the finished view for a few seconds."""
    assert M.build(HOME, HOME / "arena-10", launcher_alive=True)["state"] == "running"
    assert M.build(HOME, HOME / "arena-10", launcher_alive=False)["state"] == "ended"


def test_ledger_rows_without_a_colon_and_two_part_ids(tmp_path: Path) -> None:
    """recipes-1's ledger writes rows as **R1 Title.** and **R-L5 ...** (no colon; two-letter-part ids)."""
    d = tmp_path / "artifacts/criteria-ledger-final"
    d.mkdir(parents=True)
    (d / "ledger.md").write_text("## Recipes\n\n**R1 Empty state.** Fresh state.\n\n**R-L5 Storage failure.** x\n\n**CH-9 When.** y\n")
    assert [r["id"] for r in M.ledger_rows(tmp_path)[0]] == ["R1", "R-L5", "CH-9"]
    assert M.TAP_RE.match("ok 3 - R-L1 recipe at the caps").group(2) == "R-L1"
    assert M.PASS_RE.match("FAIL R-L5 storage").group(2) == "R-L5"


def test_a_test_line_naming_two_rows_credits_both() -> None:
    m = M.TAP_RE.match("ok 34 - O3 + O5 every request is same-origin")
    assert [m.group(2)] + re.findall(M.ROW_ID, M.MORE_IDS_RE.match(m.group(3)).group(0)) == ["O3", "O5"]
    m = M.TAP_RE.match("ok 2 - R1 empty state, R2 later")
    assert re.findall(M.ROW_ID, M.MORE_IDS_RE.match(m.group(3)).group(0)) == []
