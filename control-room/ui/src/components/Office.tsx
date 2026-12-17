import { useEffect, useMemo, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { Any, elapsed, enc, money, shortModel, useWidth } from "../api";
import { dur } from "./v2";
import { draw, grid, LAND, path, placeDesks, PORT, type Actor, type DeskInfo, type Pt } from "../office/scene";

/* The Office: a GBA-style top-down pixel office where the run's roles are sprites. One canvas at the
 * map's logical size, scaled by an integer factor (pixelated); names, bubbles, the HUD and the session
 * card are HTML on top so text stays crisp. Driven only by the run model: lanes, now.working, story,
 * office.desks and office.handovers (handovers that happened). */

const NAMES: Record<string, string> = {
  intake: "Intake", interpreter: "Interp", panelist: "Panel", "ledger-reviewer": "Ledger", lead: "Lead", steward: "Steward",
  "main-builder": "Builder", builder: "Builder", "solo-builder": "Solo", qa: "QA", reviewer: "Review", evaluator: "Eval",
  "evaluator-brief-only": "Brief eval", mutation: "Mutants", saboteur: "Saboteur", job: "Test rig", merger: "Merge",
  acceptance: "Accept", releaser: "Release", retrospective: "Retro", librarian: "Library",
};
const STEP = [1, 0, 2, 0];

function hash(s: string): number {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619);
  return h >>> 0;
}
function plainStep(st: Any): string {
  if (!st) return "";
  if (st.kind === "think") return "thinking…";
  const l: string = st.label || "";
  if (l.startsWith("Bash · ")) return plainCommand(l.slice(7));
  const m = /^(Read|Edit|Write|Grep|Glob|WebFetch|Task)\s+(.*)$/.exec(l);
  if (m) return `${({ Read: "reading", Edit: "editing", Write: "writing", Grep: "searching", Glob: "looking for", WebFetch: "fetching", Task: "delegating" } as Record<string, string>)[m[1]]} ${m[2].split("/").pop()}`;
  return l.slice(0, 56);
}
/** A shell command as a few plain words: what it does and to which file, not the command itself. */
function plainCommand(cmd: string): string {
  const parts = cmd.split(/\s*(?:&&|;|\|\||\|)\s*/).map((x) => x.trim()).filter((x) => x && !/^(cd|export|set|echo|true)\b/.test(x));
  const c = parts[0] || cmd;
  const file = (c.match(/[\w.-]+\.(?:[a-z]{1,5})\b/g) || []).filter((f) => !/^\d/.test(f)).pop();
  const tool = (c.match(/^(?:\w+=\S+\s+)*(\S+)/) || [])[1]?.split("/").pop() || "";
  if (/(^|\s)(--test\b|test\b|pytest|jest|vitest|playwright test|go test|cargo test)/.test(c) && !/^(cat|sed|head|tail|less|grep|rg)$/.test(tool)) return "running the tests…";
  if (/^(cat|sed|head|tail|less|nl|wc|jq)$/.test(tool)) return file ? `reading ${file}` : "reading a file";
  if (/^(grep|rg|ag|find|ls|tree|fd)$/.test(tool)) return file ? `searching ${file}` : "looking around the code";
  if (tool === "git") return `git ${(c.match(/^git\s+(\w+)/) || [])[1] || ""}`.trim();
  if (/^(npm|npx|pnpm|yarn|node|python3?|uv|pip|go|cargo|make)$/.test(tool)) return file ? `running ${file}` : `running ${tool}`;
  if (/^(curl|wget)$/.test(tool)) return "checking the app over HTTP";
  if (/^(mkdir|cp|mv|rm|touch|chmod)$/.test(tool)) return "tidying files";
  return "running a command";
}
/** Position along a path after `d` pixels, with the facing direction. */
function along(p: Pt[], d: number): { x: number; y: number; dir: string; moving: boolean } {
  for (let i = 1; i < p.length; i++) {
    const [ax, ay] = p[i - 1], [bx, by] = p[i];
    const seg = Math.abs(bx - ax) + Math.abs(by - ay);
    if (d <= seg) {
      const t = seg ? d / seg : 1;
      const dir = Math.abs(bx - ax) > Math.abs(by - ay) ? (bx > ax ? "right" : "left") : (by > ay ? "down" : "up");
      return { x: ax + (bx - ax) * t, y: ay + (by - ay) * t, dir, moving: true };
    }
    d -= seg;
  }
  const last = p[p.length - 1];
  return { x: last[0], y: last[1], dir: "down", moving: false };
}

type Role = { role: string; group: string; tile: Pt; name: string; ss: Any[]; cur: Any | null; last: Any | null; state: "working" | "done" | "idle"; failed: boolean; model: string };

export default function Office({ name, m, now }: { name: string; m: Any; now: number }) {
  const [wrapRef, width] = useWidth<HTMLDivElement>();
  const canvas = useRef<HTMLCanvasElement | null>(null);
  const stage = useRef<HTMLDivElement | null>(null);
  const [full, setFull] = useState(false);
  const [sel, setSel] = useState<string | null>(null);
  const [replay, setReplay] = useState(false);
  const [t, setT] = useState(0);
  const [play, setPlay] = useState(false);
  const [frame, setFrame] = useState(0);
  const [visible, setVisible] = useState(true);
  const reduced = typeof window !== "undefined" && !!window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
  useEffect(() => {   // ?office_t=<minutes> opens the time-lapse at that minute (deep link)
    const v = new URLSearchParams(window.location.search).get("office_t");
    if (v != null && !isNaN(Number(v))) { setReplay(true); setT(Number(v) * 60); }
  }, []);
  const finished = m.state === "ended";
  const t0: number = m.startedAt || now;
  // the replay runs to the last thing that happened, including sessions after the run (Story's "Later")
  const lastEnd: number = Math.max(m.endedAt || 0, ...(m.lanes || []).flatMap((l: Any) => l.sessions.map((s: Any) => s.end || 0)));
  const span = Math.max(60, (finished ? lastEnd : now) - t0);
  const runEnd = (m.endedAt || now) - t0;
  const at = finished && replay ? t0 + t : now;
  // story updates near this moment; an agent posting one sits at its desk while its bubble shows
  const storyWin = finished && replay ? Math.max(30, span / 60) : 6;
  const recent: Any[] = (m.story?.items || []).filter((it: Any) => it.at <= at && at - it.at < storyWin);
  const sidRole: Record<string, string> = useMemo(() => {
    const o: Record<string, string> = {};
    for (const l of m.lanes || []) for (const s of l.sessions) o[s.sid] = l.role;
    return o;
  }, [m.lanes]);
  const posting = new Set(recent.filter((it) => it.sid && !it.routine).map((it) => sidRole[it.sid]).filter(Boolean));
  const hold = finished && replay ? storyWin : 0;   // a short session stays visible at the desk in a time-lapse
  const celebrate = finished && !replay;
  const f = reduced ? 0 : frame;

  const portrait = width > 0 && width < 600;
  const { M, tiles } = useMemo(() => placeDesks(portrait ? PORT : LAND, m.office?.desks || []), [portrait, m.office]);
  const W = M.cols * 16, H = M.rows * 16;
  const availH = typeof window === "undefined" ? 800 : full ? window.innerHeight - 110 : portrait ? 100000 : window.innerHeight - 200;
  // whole steps keep pixels even; below 2× (small phones) fit the width instead of dropping to a tiny 1×
  const fit = Math.min((width || W) / W, availH / H);
  const scale = fit >= 2 ? Math.floor(fit) : Math.max(1, Math.floor(fit * 20) / 20);
  const G = useMemo(() => grid(M), [M]);

  // roles at this moment, from the model
  const roles: Role[] = useMemo(() => {
    const lanes: Record<string, Any> = Object.fromEntries((m.lanes || []).map((l: Any) => [l.role, l]));
    return (m.office?.desks || []).map((d: Any) => {
      const tile = tiles[d.role];
      const ss: Any[] = (lanes[d.role]?.sessions || []).filter((s: Any) => s.start && s.start <= at);
      const cur = ss.find((s) => (s.state === "running" && !(finished && s.end && s.end + hold <= at)) || (s.end && s.end + hold > at)) || null;
      const last = ss[ss.length - 1] || null;
      const atDesk = !!cur || (ss.length > 0 && posting.has(d.role));
      return { role: d.role, group: d.group, tile, name: NAMES[d.role] || d.name, ss, cur, last, state: atDesk ? "working" : ss.length ? "done" : "idle",
        failed: !!(last && last.state === "failed" && !cur), model: (cur || last)?.model || "other" };
    });
  }, [m.lanes, m.office, at, tiles, finished, hold, posting.size, [...posting].join()]);
  const question = (m.questions || []).length > 0;

  // ~10 fps, paused when hidden or offscreen; reduced motion draws one still frame
  useEffect(() => {
    if (reduced || !visible) return;
    let raf = 0, last = 0;
    const loop = (ts: number) => { if (ts - last >= 95) { last = ts; setFrame((x) => x + 1); } raf = requestAnimationFrame(loop); };
    raf = requestAnimationFrame(loop);
    return () => cancelAnimationFrame(raf);
  }, [reduced, visible]);
  useEffect(() => {
    const el = stage.current;
    if (!el || typeof IntersectionObserver === "undefined") return;
    const io = new IntersectionObserver(([e]) => setVisible(e.isIntersecting && !document.hidden));
    io.observe(el);
    const vis = () => setVisible(!document.hidden);
    document.addEventListener("visibilitychange", vis);
    return () => { io.disconnect(); document.removeEventListener("visibilitychange", vis); };
  }, []);
  useEffect(() => {
    if (!play) return;
    const id = window.setInterval(() => setT((x) => { const n = Math.min(span, x + span / 600); if (n >= span) setPlay(false); return n; }), 80);
    return () => clearInterval(id);
  }, [play, span]);

  // actors: at desks, wandering the lounge, or celebrating
  const actors: Actor[] = useMemo(() => {
    const out: Actor[] = [];
    const done = roles.filter((r) => r.role !== "job" && r.state === "done");
    // walking in through the door when a session starts, and out to the lounge when it ends: ~3 s live,
    // squeezed to ~1 s of a time-lapse (1/50 of the replay span) so the replay doesn't wait on it
    const clock = finished && replay ? at : Date.now() / 1000;
    const walkDur = finished && replay ? span / 50 : 3;
    const doorPt: Pt = [M.door[0] + 10, M.wallRows * 16 + 8];
    const walking = (p: Pt[], since: number, h: number) => {
      const len = p.slice(1).reduce((n, q, i) => n + Math.abs(q[0] - p[i][0]) + Math.abs(q[1] - p[i][1]), 0);
      const pos = along(p, len * Math.min(1, since / walkDur));
      return { x: pos.x, y: pos.y, frame: pos.moving ? `${pos.dir}${STEP[Math.floor((f + h) / 2) % 4]}` : "idle0" };
    };
    const pongers = !celebrate && done.length >= 2 ? done.slice(0, 2).map((r) => r.role) : [];
    let party = 0;
    for (const r of roles) {
      if (r.role === "job" || r.state === "idle") continue;
      const h = hash(r.role);
      const deskX = r.tile[0] * 16 + 17, deskY = r.tile[1] * 16 + 24;
      if (celebrate) {
        const p = M.party[party++ % M.party.length];
        out.push({ role: r.role, model: r.model, x: p[0], y: p[1], frame: reduced ? "cheer0" : (Math.floor((f + h) / 3) % 2 ? "cheer1" : "cheer0"), state: r.state, failed: r.failed });
        continue;
      }
      if (r.role === "lead" && question) { out.push({ role: r.role, model: r.model, x: deskX + 14, y: deskY + 4, frame: "sign", state: r.state, failed: r.failed }); continue; }
      if (r.state === "working" && !reduced && r.cur?.start && clock - r.cur.start >= 0 && clock - r.cur.start < walkDur) {
        out.push({ role: r.role, model: r.model, state: r.state, failed: r.failed, ...walking(path(M, G, doorPt, [deskX, deskY]), clock - r.cur.start, h) });
        continue;
      }
      if (r.state === "working") { out.push({ role: r.role, model: r.model, x: deskX, y: deskY, frame: (f + h) % 4 < 2 ? "sit0" : "sit1", state: r.state, failed: r.failed }); continue; }
      const pi = pongers.indexOf(r.role);
      if (pi >= 0) { const p = M.pongSpots[pi]; out.push({ role: r.role, model: r.model, x: p[0], y: p[1], frame: pi ? "left0" : "right0", state: r.state, failed: r.failed }); continue; }
      const pts = M.lounge;
      const left = r.last?.end ? clock - (r.last.end + hold) : -1;
      if (!reduced && left >= 0 && left < walkDur) {
        const leg = 110 + (h % 60), dest = pts[(h + Math.floor((f + h) / leg)) % pts.length];
        out.push({ role: r.role, model: r.model, state: r.state, failed: r.failed, ...walking(path(M, G, [deskX, deskY], dest), left, h) });
        continue;
      }
      if (reduced) { const p = pts[h % pts.length]; out.push({ role: r.role, model: r.model, x: p[0], y: p[1], frame: "idle0", state: r.state, failed: r.failed }); continue; }
      const leg = 110 + (h % 60), k = Math.floor((f + h) / leg), u = (f + h) % leg;
      const a = pts[(h + k) % pts.length], b = pts[(h + k + 1) % pts.length];
      const pos = along(path(M, G, a, b), u * 1.4);
      out.push({ role: r.role, model: r.model, x: pos.x, y: pos.y, state: r.state, failed: r.failed,
        frame: pos.moving ? `${pos.dir}${STEP[Math.floor(u / 2) % 4]}` : ((f + h) % 30 === 0 ? "idle1" : "idle0") });
    }
    return out;
  }, [roles, f, celebrate, question, reduced, M, G, at, finished, replay, span, hold]);

  const desks: DeskInfo[] = roles.map((r) => ({ role: r.role, tile: r.tile, state: r.state, failed: r.failed, job: r.role === "job", jobFailed: r.role === "job" && r.failed }));
  const planes = useMemo(() => {
    const win = finished && replay ? Math.max(20, span / 150) : 4;
    const tile = Object.fromEntries(roles.map((r) => [r.role, [r.tile[0] * 16 + 16, r.tile[1] * 16] as Pt]));
    return (m.office?.handovers || []).filter((h: Any) => h.at <= at && at - h.at < win && tile[h.from] && tile[h.to]).slice(-4)
      .map((h: Any) => ({ a: tile[h.from], b: tile[h.to], p: Math.min(1, (at - h.at) / win) }));
  }, [m.office, at, roles, finished, replay, span]);
  const cur = (m.phases || []).find((p: Any) => p.status === "current") || (m.phases || []).filter((p: Any) => p.at && p.at <= at).slice(-1)[0];
  const dogPts = M.dog, dh = 7;
  const dk = Math.floor((f + dh) / 140), du = (f + dh) % 140;
  const dogSleep = celebrate || dk % 3 === 2 || reduced;
  const dogPos = dogSleep ? { x: M.dogBed[0], y: M.dogBed[1], moving: false } : along(path(M, G, dogPts[dk % dogPts.length], dogPts[(dk + 1) % dogPts.length]), du * 1.2);

  useEffect(() => {
    const ctx = canvas.current?.getContext("2d");
    if (!ctx) return;
    draw(ctx, M, {
      f, reduced, desks, actors, planes, printing: recent.some((it) => it.kind === "artifact"), celebrate, accepted: m.outcome === "accepted",
      question, quiet: (m.alerts || []).some((a: Any) => a.kind === "quiet"), board: cur ? `${cur.label}${cur.loops ? ` @${cur.loops}` : ""}` : "PLAN",
      now: new Date(), pongPlay: actors.filter((a) => M.pongSpots.some((p) => p[0] === a.x && p[1] === a.y)).length >= 2,
      coffee: actors.some((a) => Math.abs(a.x - M.coffeeSpot[0]) < 8 && Math.abs(a.y - M.coffeeSpot[1]) < 8),
      dog: { x: dogPos.x, y: dogPos.y, sleep: dogSleep, frame: Math.floor(f / 2) },
    });
  });

  // bubbles: at most 3; story events first, then working roles in turn every 4 s
  const bubbles = useMemo(() => {
    const out: { role: string; text: string }[] = [];
    const atDesk = new Set(roles.filter((r) => r.state === "working").map((r) => r.role));
    for (const it of recent) if (it.sid && !it.routine && out.length < 2 && atDesk.has(sidRole[it.sid]) && !out.some((o) => o.role === sidRole[it.sid])) out.push({ role: sidRole[it.sid], text: it.title });
    const live = Object.fromEntries((m.now?.working || []).map((w: Any) => [w.sid, w]));
    const working = roles.filter((r) => r.state === "working" && r.role !== "job" && !out.some((o) => o.role === r.role));
    const rot = Math.floor(now / 4);
    for (let i = 0; i < working.length && out.length < 3; i++) {
      const r = working[(rot + i) % working.length];
      const w = r.cur ? live[r.cur.sid] : null;
      out.push({ role: r.role, text: !finished && w ? (rot % 2 && w.text ? w.text : plainStep(w.lastStep) || w.text || "working…") : (r.cur?.what || "working…") });
    }
    const short = (x: string) => (x.length > 46 ? x.slice(0, 45) + "…" : x);
    return out.slice(0, portrait ? 2 : 3).map((b) => ({ ...b, text: short(b.text) }));
  }, [roles, m.now, sidRole, recent, now, finished, portrait]);

  const posOf = (role: string): Pt | null => {
    const a = actors.find((x) => x.role === role);
    if (a) return [a.x, a.y - (a.frame.startsWith("sit") ? 22 : 26)];
    const r = roles.find((x) => x.role === role);
    return r ? [r.tile[0] * 16 + 16, r.tile[1] * 16 - 8] : null;
  };
  const tap = (e: React.MouseEvent) => {
    const rect = (e.currentTarget as HTMLElement).getBoundingClientRect();
    const x = (e.clientX - rect.left) / scale, y = (e.clientY - rect.top) / scale;
    const reach = Math.max(12, 22 / scale);   // a 44-px target once scaled
    let best: string | null = null, bd = 1e9;
    for (const r of roles) {
      const a = actors.find((q) => q.role === r.role);
      for (const [px, py] of [[r.tile[0] * 16 + 16, r.tile[1] * 16 + 6], ...(a ? [[a.x, a.y - 12]] : [])] as Pt[]) {
        const d = Math.hypot(px - x, py - y);
        if (d < reach && d < bd) { bd = d; best = r.role; }
      }
    }
    setSel(best);
  };
  const selR = roles.find((r) => r.role === sel);

  return (
    <section className={`office ${full ? "office-full" : ""}`} ref={wrapRef}>
      <div className="office-stage" ref={stage} style={{ width: W * scale, height: H * scale }} onClick={tap}>
        <canvas ref={canvas} width={W} height={H} style={{ width: W * scale, height: H * scale }} role="img"
          aria-label={`The office. Working: ${roles.filter((r) => r.state === "working").map((r) => r.name).join(", ") || "nobody"}.`} />
        <div className="hud mono" aria-hidden>
          <span>{cur ? `${cur.label}${cur.loops ? ` ↺${cur.loops}` : ""}` : "—"}</span>
          {m.reqs?.total ? <span>{m.reqs.passing}/{m.reqs.total} ✓</span> : null}
          <span>{finished && replay ? dur(t / 60) : finished ? dur(m.minutes) : m.startedAt ? elapsed(now - m.startedAt) : ""}</span>
          <span>{money(finished && replay ? (m.lanes || []).reduce((n: number, l: Any) => n + l.sessions.reduce((k: number, x: Any) => k + (x.start <= at ? (x.end && x.end > at ? (x.cost || 0) * (at - x.start) / Math.max(1, x.end - x.start) : x.cost || 0) : 0), 0), 0) : m.costUsd)}</span>
        </div>
        <button className="office-fs" aria-label={full ? "Leave full screen" : "Full screen"} onClick={(e) => { e.stopPropagation(); setFull(!full); }}>{full ? "×" : "⤢"}</button>
        {scale >= 1.75 && roles.filter((r) => r.role !== "job").map((r) => (
          <span key={r.role} className={`plate ${r.state}`} title={r.name} style={{ left: (r.tile[0] * 16 + 16) * scale, top: (r.tile[1] * 16 + 30) * scale, maxWidth: 31 * scale, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{r.name}</span>
        ))}
        {bubbles.reduce((kept: { role: string; text: string; p: Pt }[], b) => {   // a bubble that would cover another one waits its turn
          const p = posOf(b.role);
          if (p && !kept.some((k) => Math.abs(k.p[0] - p[0]) * scale < 190 && Math.abs(k.p[1] - p[1]) * scale < 70)) kept.push({ ...b, p });
          return kept;
        }, []).map((b) => {
          const p = b.p;
          return p ? <div key={b.role + b.text} className="bubble" style={{ left: Math.min(Math.max(p[0] * scale, 70), W * scale - 70), top: p[1] * scale }}>{b.text}</div> : null;
        })}
      </div>
      {selR && (
        <div className="card2 office-card">
          <div className="head"><b>{selR.name}</b><button className="link-btn" onClick={() => setSel(null)}>Close</button></div>
          {(() => {
            const s = selR.cur || selR.last;
            if (!s) return <div className="small mut">Not started yet.</div>;
            const w = (m.now?.working || []).find((x: Any) => x.sid === s.sid);
            return <>
              <div className="small mono">{s.sid} · {s.model === "job" ? "job" : shortModel(s.model)} · {s.state === "running" && !finished ? elapsed(now - s.start) : s.end ? dur((s.end - s.start) / 60) : "—"} · {s.model === "job" ? "free" : money(s.cost)}</div>
              <div className="s13">{w?.text || s.what || "—"}</div>
              <div className="btn-row"><Link className="btn sm" to={`/runs/${enc(name)}/s/${enc(s.sid)}`}>Open conversation</Link><Link className="btn secondary sm" to={`/runs/${enc(name)}?tab=logs&agent=${enc(s.sid)}`}>See in Logs</Link></div>
            </>;
          })()}
        </div>
      )}
      {finished && (
        <div className="office-controls">
          {!replay ? <button className="replay-btn" onClick={() => { setReplay(true); setT(0); setPlay(true); }}>▶ Watch it as a time-lapse</button> : <>
            <button className="play" aria-label={play ? "Pause" : "Play"} onClick={() => { if (!play && t >= span) setT(0); setPlay(!play); }}>{play ? "❚❚" : "▶"}</button>
            <label className="small mut" style={{ flex: 1 }}>minute {Math.round(t / 60)} of {dur(span / 60)}{span - runEnd > 60 ? (t > runEnd ? " · after the run" : ` · run ends at ${Math.round(runEnd / 60)}′`) : ""}
              <input type="range" min={0} max={span} step={span / 600} value={t} aria-label="Replay time" onChange={(e) => { setPlay(false); setT(parseFloat(e.target.value)); }} /></label>
            <button className="btn secondary sm" onClick={() => { setReplay(false); setPlay(false); }}>Done</button>
          </>}
        </div>
      )}
    </section>
  );
}
