"""Rebuild the run-model test fixtures: trimmed copies of real runs (read-only source).

    uv run --with pyyaml python control-room/fixtures/make_fixtures.py ~/aule-runs SANDBOX_HOME

Each fixture keeps status/, policy/, the final ledger, acceptance, question and decision
artifacts, and the start of each transcript and job log, so it stays small. meta.json records each
copied file's mtime, since git checkouts reset them; the tests restore them (restore_mtimes)."""

import json
import shutil
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent / "home"
PICK = [("arena-10", 0), ("arena-3", 0), ("demo-q2", 1), ("arena-2", 0)]   # (run, source index)
KINDS = ("criteria-ledger-final", "acceptance", "question", "decision", "trial", "merge", "brief", "idea")


def trim(src: Path, dst: Path, lines: int, width: int) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    with open(src, errors="replace") as fh, open(dst, "w") as out:
        for i, ln in enumerate(fh):
            if i >= lines:
                break
            out.write(ln if len(ln) <= width else ln[:width] + "\n")


def main() -> None:
    sources = [Path(a).expanduser() for a in sys.argv[1:3]]
    if OUT.exists():
        shutil.rmtree(OUT)
    for name, si in PICK:
        src, dst = sources[si] / name, OUT / name
        for d in ("status", "policy"):
            if (src / d).is_dir():
                shutil.copytree(src / d, dst / d, ignore=shutil.ignore_patterns("*.commands.jsonl"))
        for k in KINDS:
            if (src / "artifacts" / k).is_dir():
                shutil.copytree(src / "artifacts" / k, dst / "artifacts" / k)
        if (src / "idea.md").is_file():
            shutil.copy(src / "idea.md", dst / "idea.md")
        for f in (src / "logs").glob("*.jsonl"):
            trim(f, dst / "logs" / f.name, 20, 4000)   # lines over 4000 chars are cut and won't parse: dropped
        for f in (src / "logs").glob("*.job.log"):
            trim(f, dst / "logs" / f.name, 400, 400)
        for f in (src / "logs/requests").glob("*.yaml") if (src / "logs/requests").is_dir() else []:
            (dst / "logs/requests").mkdir(parents=True, exist_ok=True)
            shutil.copy(f, dst / "logs/requests" / f.name)
    meta = {}
    for name, si in PICK:
        src = sources[si] / name
        for f in sorted((OUT / name).rglob("*")):
            if f.is_file():
                rel = f.relative_to(OUT / name)
                meta[f"{name}/{rel}"] = (src / rel).stat().st_mtime
    (OUT.parent / "meta.json").write_text(json.dumps(meta, indent=0, sort_keys=True))


def restore_mtimes(home: Path = OUT) -> None:
    """Set each fixture file's mtime to the source file's, from meta.json."""
    import os
    for rel, t in json.loads((home.parent / "meta.json").read_text()).items():
        p = home / rel
        if p.is_file():
            os.utime(p, (t, t))


if __name__ == "__main__":
    main()
