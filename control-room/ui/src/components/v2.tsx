import { useMemo, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { Any, enc, getJSON, money, shortModel, useApi } from "../api";
import { C } from "../theme";

// Display tables for v2 screens.
export const GROUP_NAMES: Record<string, string> = { spec: "Spec", team: "Running the team", build: "Build", check: "Check", ship: "Ship · Learn" };
export const GROUP_COLORS: Record<string, string> = { spec: C.done, team: C.accent, build: C.live, check: C.warn, ship: C.dim };
export const MODEL_COLORS: Record<string, string> = { opus: "#A78BFA", sonnet: "#93C5FD", haiku: "#86EFAC", job: "#6F6888", other: "#6F6888" };
export const PHASE_GROUP: Record<string, string> = { spec: "Spec", build: "Build", check: "Check", ship: "Ship", learn: "Learn", idea: "Idea", later: "Later · after the run" };
const OUTCOME_ICON: Record<string, [string, string, string]> = {
  accepted: ["✓", "Accepted", C.live], "not accepted": ["✕", "Not accepted", C.danger], stopped: ["■", "Stopped", C.warn],
  running: ["●", "Running", C.live], ended: ["–", "Ended", C.mut],
};

export function dur(min: number | null | undefined): string {
  if (min == null || !isFinite(min)) return "—";
  const m = Math.round(min);
  return m >= 60 ? `${Math.floor(m / 60)}h${String(m % 60).padStart(2, "0")}m` : `${m} min`;
}
export const outcomeOf = (o: string) => OUTCOME_ICON[o] || OUTCOME_ICON.ended;

/** Idea·Spec·Build·Check·Ship·Learn: fix rounds are a loop badge, a refused merge a "!". */
/** Minutes a phase took: from its start to the next phase's start (the last one to `end`). */
function took(phases: Any[], i: number, end?: number | null): string {
  const p = phases[i];
  const next = phases.slice(i + 1).find((q) => q.at)?.at ?? end;
  if (!p.at || !next || next < p.at) return "—";
  const m = Math.round((next - p.at) / 60);
  return m >= 60 ? `${Math.floor(m / 60)}h${String(m % 60).padStart(2, "0")}` : `${m}m`;
}

export function Stepper({ phases, durations, end }: { phases: Any[]; durations?: boolean; end?: number | null }) {
  const shown = durations ? phases.filter((p) => p.key !== "idea") : phases;
  return (
    <ol className="stepper" aria-label="Progress" style={durations ? { gridTemplateColumns: `repeat(${shown.length}, minmax(0, 1fr))` } : undefined}>
      {shown.map((p, i) => (
        <li key={p.key} aria-current={p.status === "current" ? "step" : undefined} className={p.status}>
          <span className={`pip ${p.status === "current" ? "live" : ""}`} />
          <span className="lbl">{p.label}{p.loops ? ` ↺${p.loops}` : ""}{p.alert ? " !" : ""}</span>
          {durations && <span className="min">{took(shown, i, end)}</span>}
        </li>
      ))}
    </ol>
  );
}

export function PhaseBar({ phases }: { phases: Any[] }) {
  return <div className="segbar" aria-hidden>{phases.map((p) => <span key={p.key} className={p.status} />)}</div>;
}

/** One stacked bar: passing / failing / not yet, with its text equivalent and a link to the sources. */
export function ReqsBar({ name, reqs, verdict }: { name: string; reqs: Any; verdict?: string | null }) {
  if (!reqs || !reqs.total) return <div className="small mut">No requirement table found in the final ledger yet.</div>;
  const pct = (n: number) => `${(100 * n) / reqs.total}%`;
  return (
    <Link to={`/runs/${enc(name)}?reqs=1`} className="reqs" aria-label={`${reqs.passing} of ${reqs.total} requirements passing tests, ${reqs.failing} failing. Tap for the list.`}>
      <div className="stack" aria-hidden><i style={{ width: pct(reqs.passing), background: C.accent }} /><i style={{ width: pct(reqs.failing), background: C.danger }} /></div>
      <div className="row-k"><span><b>{reqs.passing} of {reqs.total}</b> requirements passing tests</span>{reqs.failing > 0 && <span style={{ color: C.danger }}>{reqs.failing} failing</span>}</div>
      <div className="tiny">≈ from the latest test run{reqs.commit ? ` on ${reqs.commit}` : ""}{reqs.onMain ? " (main)" : ""} · tap for sources</div>
      {verdict && <div className="tiny">The agents' own verdict: {verdict}</div>}
    </Link>
  );
}

export function Tiles({ m, now }: { m: Any; now: number }) {
  const b = m.baseline || {};
  const live = m.state === "running";
  const from = m.minutesFrom === "approval" ? m.approvedAt : m.startedAt;
  const mins = live && from ? (now - from) / 60 : m.minutes;
  let timeNote = "no past runs to compare";
  if (b.n && b.minutes) {
    const [lo, hi] = b.minutes;
    timeNote = live && mins < lo ? `past runs: ${Math.round(lo - mins)}–${Math.round(hi - mins)} min more` : `past runs: ${dur(lo)}–${dur(hi)} after approval`;
    timeNote += ` (${b.range === "middle" ? "middle of " : ""}${b.n} runs)`;
  }
  const costNote = b.n && b.costUsd ? `past runs: $${Math.round(b.costUsd[0])}–${Math.round(b.costUsd[1])} total (${b.range === "middle" ? "middle of " : ""}${b.n} runs)` : "no past runs to compare";
  return (
    <div className="tiles2">
      <div className="t2"><div className="k">{m.minutesFrom === "approval" ? "Time after approval" : "Time"}</div><div className="v mono">{dur(mins)}</div><div className="n">{timeNote}</div></div>
      <div className="t2"><div className="k">{live ? "Spent" : "Cost"}</div><div className="v mono">{money(m.costUsd)}</div><div className="n">{costNote}</div></div>
    </div>
  );
}

export function QuestionBar({ name, qs }: { name: string; qs: Any[] }) {
  if (!qs?.length) return null;
  return (
    <div className="qbar">
      <div style={{ flex: 1, minWidth: 0 }}>
        <div className="qt">{qs.length === 1 ? "1 question for you" : `${qs.length} questions for you`}</div>
        <div className="qs">{qs[0].title} · the run waits for it</div>
      </div>
      <Link className="btn warn" to={`/runs/${enc(name)}/answer`}>Answer</Link>
    </div>
  );
}

export function NowCard({ name, m, now }: { name: string; m: Any; now: number }) {
  const n = m.now || {};
  const working: Any[] = n.working || [];
  const quiet = (m.alerts || []).find((a: Any) => a.kind === "quiet");
  const ago = n.lastActivityAt ? Math.max(0, now - n.lastActivityAt) : null;
  const jobs = working.filter((w) => w.role === "job");
  return (
    <section className="nowcard">
      <div className="nk">Now</div>
      {n.leadLine && <div className="nl">{n.leadLine}</div>}
      <div className="chips2">
        {working.filter((w) => w.role !== "job").map((w) => (
          <Link key={w.sid} className="wchip" to={`/runs/${enc(name)}/s/${enc(w.sid)}`} title={w.text || w.lastStep?.label || ""}>
            <span className="dot live" />{w.name} · {Math.max(0, Math.round((now - w.since) / 60))} min
          </Link>
        ))}
        {jobs.length > 0 && <Link className="wchip" to={`/runs/${enc(name)}?tab=agents`}><span className="dot live" />Tests ×{jobs.length}</Link>}
        {!working.length && <span className="small mut">No session is working this second.</span>}
      </div>
      {quiet ? <div className="quiet">Quiet for {Math.round((now - quiet.since) / 60)} min</div>
        : ago != null && <div className="tiny">Last activity {ago < 90 ? `${Math.round(ago)} s` : `${Math.round(ago / 60)} min`} ago</div>}
    </section>
  );
}

/** Milestones grouped by phase, newest first; routine steps fold into "+N quiet steps". */
export function Story({ name, m, until, items }: { name: string; m: Any; until?: number; items?: Any[] }) {
  const [extra, setExtra] = useState<Any[]>([]);
  const [cursor, setCursor] = useState<string | null>(m.story?.cursor || null);
  const [q, setQ] = useSearchParams();
  const open = new Set((q.get("open") || "").split(",").filter(Boolean));
  const nav = useNavigate();
  const all: Any[] = (items || [...(m.story?.items || []), ...extra]).filter((i) => until == null || i.at <= until);
  const groups = useMemo(() => {
    const out: { phase: string; items: Any[] }[] = [];
    for (const it of all) {
      const phase = m.endedAt && it.at > m.endedAt + 60 ? "later" : it.phase;   // after the run ended, e.g. sessions started by hand
      const last = out[out.length - 1];
      if (last && last.phase === phase) last.items.push(it); else out.push({ phase, items: [it] });
    }
    return out;
  }, [all]);
  const toggle = (k: string) => { const n = new URLSearchParams(q); const s = new Set(open); s.has(k) ? s.delete(k) : s.add(k); n.set("open", [...s].join(",")); setQ(n, { replace: true }); };
  const go = (it: Any) => it.path && it.kind === "artifact" ? nav(`/runs/${enc(name)}/file?path=${enc(it.path)}`) : it.sid ? nav(`/runs/${enc(name)}/s/${enc(it.sid)}?at=${it.at}`) : it.path ? nav(`/runs/${enc(name)}/file?path=${enc(it.path)}`) : null;
  if (!all.length) return <div className="card mut s13">Nothing has happened yet.</div>;
  return (
    <section className="story">
      {groups.map((g, gi) => {
        const rows: Any[] = [];
        let quiet: Any[] = [];
        const flush = (k: string) => {
          if (!quiet.length) return;
          if (open.has(k)) quiet.forEach((x) => rows.push(x));
          else rows.push({ fold: k, n: quiet.length });
          quiet = [];
        };
        g.items.forEach((it, i) => { if (it.routine) quiet.push(it); else { flush(`${gi}-${i}`); rows.push(it); } });
        flush(`${gi}-end`);
        return (
          <div key={gi}>
            <div className="sg" style={{ color: g.phase === m.phases?.find((p: Any) => p.status === "current")?.key ? C.live : C.done }}>{PHASE_GROUP[g.phase] || g.phase}</div>
            {rows.map((it, i) => it.fold ? (
              <button key={`f${i}`} className="sfold" onClick={() => toggle(it.fold)}>+ {it.n} quiet step{it.n > 1 ? "s" : ""}</button>
            ) : (
              <button key={it.id} className={`si ${it.bad ? "bad" : ""}`} onClick={() => go(it)}>
                <span className="sm mono">{it.minute != null ? `+${it.minute}` : ""}</span>
                <span className="sb"><span className="st">{it.title}</span>{it.detail && <span className="sd">{it.detail}</span>}</span>
              </button>
            ))}
          </div>
        );
      })}
      {cursor && until == null && <button className="btn secondary block" onClick={() => getJSON(`/api/v2/runs/${enc(name)}/story?before=${enc(cursor)}`).then((d) => { setExtra([...extra, ...d.items]); setCursor(d.cursor); })}>Older steps</button>}
    </section>
  );
}

/** Swimlanes: a row per role, a bar per session by start and end, coloured by model. */
export function Lanes({ name, m, now, until }: { name: string; m: Any; now: number; until?: number }) {
  const [q, setQ] = useSearchParams();
  const openLane = q.get("lane");
  const lanes: Any[] = m.lanes || [];
  const t0: number = m.startedAt || now;
  const end = until ?? (m.state === "running" ? now : m.endedAt || now);
  const span = Math.max(60, end - t0);
  const x = (t: number) => `${Math.max(0, Math.min(100, (100 * (t - t0)) / span))}%`;
  const step = span / 60 <= 40 ? 10 : span / 60 <= 120 ? 30 : span / 60 <= 300 ? 60 : 120;
  const ticks: number[] = [];
  for (let mm = 0; mm <= span / 60; mm += step) ticks.push(mm);
  const working = lanes.reduce((n, l) => n + l.sessions.filter((s: Any) => s.state === "running").length, 0);
  const sessions = lanes.reduce((n, l) => n + l.sessions.length, 0);
  const setLane = (r: string | null) => { const n = new URLSearchParams(q); if (r) n.set("lane", r); else n.delete("lane"); setQ(n, { replace: true }); };
  let lastGroup = "";
  return (
    <section>
      <div className="lanes-head"><span><b>{m.counts?.sessions ?? sessions} sessions</b> · {m.counts?.roles} roles{working ? <span style={{ color: C.live }}> · {working} working</span> : null}</span><span className="tiny">tap a row</span></div>
      <div className="legend">{(["opus", "sonnet", "haiku", "job"] as const).map((k) => <span key={k}><i className="lg" style={{ background: MODEL_COLORS[k] }} /> {k === "job" ? "test job" : k[0].toUpperCase() + k.slice(1)}</span>)}{m.state === "running" && <span><i className="lg" style={{ background: C.live }} /> now</span>}</div>
      <div className="lanes">
        <div className="lane axis"><span /><div className="track">{ticks.map((t) => <span key={t} className="tick" style={{ left: x(t0 + t * 60) }}>{t}′</span>)}</div></div>
        <div className="lanes-body">
          {m.approvedAt && m.approvedAt > t0 && <div className="pre" style={{ width: `calc((100% - var(--lane-label)) * ${(Math.min(m.approvedAt, end) - t0) / span})` }} />}
          {lanes.map((l) => {
            const head = l.group !== lastGroup ? (lastGroup = l.group, <div key={`g${l.group}`} className="lg-head" style={{ color: GROUP_COLORS[l.group] }}>{GROUP_NAMES[l.group] || l.group}</div>) : null;
            const ss = l.sessions.filter((s: Any) => !until || (s.start && s.start <= until));
            const cost = ss.reduce((n: number, s: Any) => n + (s.cost || 0), 0);
            const isOpen = openLane === l.role;
            return (
              <div key={l.role}>
                {head}
                <button className={`lane ${isOpen ? "open" : ""}`} aria-expanded={isOpen} onClick={() => setLane(isOpen ? null : l.role)}>
                  <span className="ln"><span className="l1"><b>{l.name}</b> <span className="mut">×{l.sessions.length}</span></span><span className="lc mono">{cost ? money(cost) : ""}</span></span>
                  <span className="track">
                    {ss.map((s: Any) => {
                      const running = s.state === "running" && (!until || !s.end || s.end > until);
                      const e = running ? end : Math.min(s.end || s.start, end);
                      return <i key={s.sid} className={`bar ${running ? "run" : ""} ${s.state === "failed" ? "bad" : ""}`}
                        style={{ left: x(s.start), width: `max(5px, calc(${x(e)} - ${x(s.start)}))`, background: running ? C.live : MODEL_COLORS[s.model] }} />;
                    })}
                  </span>
                </button>
                {isOpen && (
                  <div className="lane-rows">
                    {l.sessions.map((s: Any) => (
                      <Link key={s.sid} className="lr" to={`/runs/${enc(name)}/s/${enc(s.sid)}`} style={{ color: s.state === "running" ? C.live : s.state === "failed" ? C.danger : C.fg }}>
                        <span><span className="mono">{s.sid}</span> <span className="mut">· {s.model === "job" ? "job" : shortModel(s.model)}{s.later ? " · later" : ""}</span><br /><span className="small mut">{s.what || "—"}</span></span>
                        <span className="small mut" style={{ textAlign: "right", whiteSpace: "nowrap" }}>{s.start ? Math.round((s.start - t0) / 60) : "?"}–{s.end ? Math.round((s.end - t0) / 60) : "…"}′<br />{s.model === "job" ? "free" : money(s.cost)} ›</span>
                      </Link>
                    ))}
                  </div>
                )}
              </div>
            );
          })}
          {m.state === "running" && !until && <div className="nowline" />}
        </div>
      </div>
      <div className="tiny" style={{ marginTop: 8 }}>Each bar is one session: where it sits is when it ran, its length how long it took. The shaded strip is before you approved the requirements.</div>
    </section>
  );
}

/** The requirements list, grouped by prefix, each row with its status and the exact evidence lines. */
export function ReqsSheet({ name, onClose }: { name: string; onClose: () => void }) {
  const { data, error } = useApi<Any>(`/api/v2/runs/${enc(name)}/reqs`);
  const [f, setF] = useState("all");
  const groups = useMemo(() => {
    const m = new Map<string, Any[]>();
    for (const r of (data?.rows || []) as Any[]) if (f === "all" || r.status === f) m.set(r.group, [...(m.get(r.group) || []), r]);
    return [...m.entries()];
  }, [data, f]);
  const link = (e: Any) => {
    const job = /^(?:logs|status)\/([a-z0-9-]+?)(?:\.job\.log|\.json)$/.exec(e.path);
    return job ? `/runs/${enc(name)}/s/${enc(job[1])}?tab=job` : `/runs/${enc(name)}/file?path=${enc(e.path)}`;
  };
  return (
    <section className="rsheet" role="dialog" aria-label="Requirements">
      <div className="head"><h2>Requirements</h2><button className="btn secondary sm" onClick={onClose}>Close</button></div>
      {error && <div className="err">{error}</div>}
      {data && <>
        <div className="small mut">≈ Rows from {data.ledger || "the final ledger"}; status from literal PASS/FAIL lines in {data.sources.map((s: Any) => s.sid).join(", ") || "no test job yet"}{data.commit ? ` on ${data.commit}` : ""}.</div>
        <div className="chips">{[["all", "All"], ["passing", "Passing"], ["failing", "Failing"], ["not-yet", "Not yet"]].map(([k, l]) => <button key={k} className={`chip ${f === k ? "sel" : ""}`} onClick={() => setF(k)}>{l} {k === "all" ? data.total : k === "passing" ? data.passing : k === "failing" ? data.failing : data.notYet}</button>)}</div>
        {groups.map(([g, rows]) => (
          <div key={g} className="rq-group">
            <div className="sg">{g}</div>
            {rows.map((r: Any) => (
              <details key={r.id} className="rq">
                <summary><span className="mono rid">{r.id}</span><span className="rt">{r.text}</span><span className={`rs ${r.status}`}>{r.status === "not-yet" ? "not yet" : r.status}</span></summary>
                {r.evidence.map((e: Any, i: number) => <Link key={i} className="ev mono" to={link(e)}>{e.path}:{e.line} — {e.text}</Link>)}
              </details>
            ))}
          </div>
        ))}
      </>}
    </section>
  );
}

const LIMIT_ROWS: [string, string, (v: Any) => string][] = [
  ["run_usd_max", "Run budget", (v) => money(Number(v), 0)], ["session_usd_max", "Most one session may spend", (v) => money(Number(v), 0)],
  ["concurrency", "Sessions at once", String], ["session_minutes", "Minutes before a session is stopped", String],
  ["depth", "Session depth", String], ["team_depth", "Team depth", String], ["release", "When accepted", (v) => ({ github: "Pushed to a new private GitHub repo", update: "Pushed back to the GitHub repo it came from (fast-forward)", none: "Kept on this Mac" } as Record<string, string>)[String(v)] || String(v)],
  ["network", "Network", (v) => (Array.isArray(v) ? (v.length > 4 ? `${v.slice(0, 4).join(", ")} +${v.length - 4}` : v.join(", ")) : String(v))],
  ["commit_author", "Commit author", String],
  ["local_models", "Local model server", String],
];

/** What's being built: a plain description, the idea as given, and the run's settings (read-only). */
export function WhatBlock({ name, m }: { name: string; m: Any }) {
  const s = m.settings || {};
  const lim = s.limits || {};
  return (
    <section className="card2 what">
      <div className="nk">{s.sources?.length ? "What's being changed" : "What's being built"}</div>
      <div className="wd">{m.description || m.title || "—"}</div>
      {s.sources?.length ? (
        <div className="small mut" style={{ marginTop: 6 }}>Starts from {s.sources.map((x: Any, i: number) => (
          <span key={x.repo}>{i ? ", " : ""}{x.earlierRun
            ? <Link to={`/runs/${enc(x.earlierRun)}`}>{x.earlierRun}</Link>
            : x.github ? <a href={`https://github.com/${x.github}`} target="_blank" rel="noreferrer">{x.github}</a> : x.source}
            {" "}· {x.repo} at <code>{x.commit.slice(0, 7)}</code></span>))}</div>
      ) : null}
      {m.idea?.text && (
        <details className="wx"><summary>Your idea</summary><pre className="idea">{m.idea.text.trim()}</pre>
          <Link className="tiny" to={`/runs/${enc(name)}/file?path=${enc(m.idea.path)}`}>{m.idea.path}</Link></details>
      )}
      <details className="wx"><summary>Settings</summary>
        <table className="st"><tbody>
          {LIMIT_ROWS.filter(([k]) => lim[k] != null).map(([k, label, f]) => <tr key={k}><th>{label}</th><td>{f(lim[k])}</td></tr>)}
          {s.intake && <tr><th>Intake session</th><td>{shortModel(s.intake.model)} · {money(s.intake.budget, 0)}</td></tr>}
          {s.practice && <tr><th>Practice followed</th><td><Link to="/learning">v{s.practice}</Link></td></tr>}
          {(s.answers || []).map((a: Any) => (
            <tr key={a.path}><th>Your answers</th><td>
              <div>{a.approve === true ? "Approved" : a.approve === false ? "Sent back" : "Answered"}{a.question ? <> · <Link to={`/runs/${enc(name)}/file?path=${enc(a.question)}`}>the question</Link></> : null}</div>
              {a.picks.map((p: Any) => <div key={p.id} className="pk"><b>{p.id} {p.pick}</b>{p.title ? ` · ${p.title}` : ""}{p.text ? <div className="tiny">{p.text}</div> : null}</div>)}
              {a.notes && <div className="pk">“{a.notes}”</div>}
              {a.comments.map((c: string, i: number) => <div key={i} className="tiny">{c}</div>)}
            </td></tr>
          ))}
          {s.ledger && <tr><th>Requirements</th><td><Link to={`/runs/${enc(name)}/file?path=${enc(s.ledger)}`}>The full ledger</Link></td></tr>}
        </tbody></table>
      </details>
    </section>
  );
}
