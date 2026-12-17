import { useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { Any, clock, enc, money, shortModel, useApi } from "../api";
import { Empty, ErrorState, Loading } from "../components/bits";
import { Markdown } from "../md";

const PARTS: [string, string][] = [["playbook", "Playbook"], ["changes", "Changes"], ["roles", "Roles"], ["costs", "Costs"], ["lessons", "Lessons"]];

/** What the harness has learned: its playbook (practice.md), how it changed, adopted roles, costs, and each run's lessons. */
export default function Learning() {
  const { data, error, reload } = useApi<Any>("/api/learning", null);
  const [q, setQ] = useSearchParams();
  const part = PARTS.some(([k]) => k === q.get("part")) ? q.get("part")! : "playbook";
  if (!data && error) return <main className="page"><ErrorState error={error} retry={reload} /></main>;
  if (!data) return <Loading />;
  return (
    <main className="page">
      <div>
        <h1>Learning</h1>
        <div className="s13 mut">What the agents have learned across runs. They own it: rules change only through their proposals and trials.</div>
      </div>
      <div className="tabs fill" role="tablist" style={{ borderBottom: "1px solid var(--line)" }}>
        {PARTS.map(([k, l]) => <button key={k} role="tab" aria-selected={part === k} className={`tab ${part === k ? "on" : ""}`} onClick={() => setQ({ part: k })}>{l}</button>)}
      </div>
      {part === "playbook" && <Playbook data={data} />}
      {part === "changes" && <Changes data={data} />}
      {part === "roles" && <Roles data={data} />}
      {part === "costs" && <Costs rows={data.costs} />}
      {part === "lessons" && <Lessons items={data.lessons} />}
    </main>
  );
}

function StatusPill({ s }: { s: string }) {
  return <span className={`pill ${s.replace(/\s+/g, "-")}`}>{s === "base" ? "base rule" : s}</span>;
}

const ORDER: Record<string, number> = { "on trial": 0, restored: 1, kept: 2, base: 3 };

function Playbook({ data }: { data: Any }) {
  const [kind, setKind] = useState("");
  const secs: Any[] = [...data.sections].sort((a, b) => (ORDER[a.status] ?? 9) - (ORDER[b.status] ?? 9) || (b.version || 0) - (a.version || 0));
  const shown = kind ? secs.filter((s) => s.applies_when === "—" || s.kinds.includes(kind)) : secs;
  const lately: Any[] = data.timeline.slice(0, 3);
  return (
    <>
      <div className="learn-grid">
      <section className="card">
        <div className="label">What changed lately</div>
        <div className="list">
          {lately.map((v) => (
            <Link key={v.version} className="it" to="/learning?part=changes">
              <span><b>v{v.version}</b> <span className="s13 mut">{v.header}</span></span>
              <span className="chips">{v.tags.map((t: string) => <StatusPill key={t} s={t} />)}</span>
            </Link>
          ))}
        </div>
      </section>
      <section className="card">
        <div className="label">Which rules would a product follow?</div>
        <div className="chips">
          <button className={`chip ${!kind ? "sel" : ""}`} onClick={() => setKind("")}>all rules</button>
          {data.kinds.map((k: string) => <button key={k} className={`chip ${kind === k ? "sel" : ""}`} aria-pressed={kind === k} onClick={() => setKind(k)}>{k}</button>)}
        </div>
        <div className="small mut" style={{ marginTop: 8 }}>{kind ? `${shown.length} of ${secs.length} sections: those with no condition, plus those whose condition mentions a ${kind}.` : `${secs.length} sections; rules on trial first.`} Conditions are read approximately from each section's own text.</div>
      </section>
      </div>
      <section className="card" style={{ padding: "4px 12px" }}>
        {shown.map((s, i) => {
          const from = s.learned_from.length || s.proposals.length || s.notes?.length;
          return (
            <details key={i} className="rule">
              <summary><span className="rule-title">{s.title}</span><StatusPill s={s.status} />{s.version && <span className="small mut">v{s.version}</span>}</summary>
              <div className="rule-body">
                {(s.applies_when !== "—" || from) && (
                  <div className="kv" style={{ marginBottom: 10 }}>
                    {s.applies_when !== "—" && <div><div className="k">Applies when</div><div className="v s13">{s.applies_when}</div></div>}
                    {from ? <div><div className="k">Learned from</div><div className="v s13">
                      {s.learned_from.map((r: string) => <span key={r}><Link to={`/runs/${enc(r)}`}>{r}</Link> </span>)}
                      {s.proposals.map((p: string) => <span key={p} className="mono small">{p} </span>)}
                      {(s.notes || []).map((n: string) => <span key={n}><Link to={`/file?area=records&path=${enc(`notes/${n}.md`)}`}>{n} notes</Link> </span>)}
                    </div></div> : null}
                  </div>
                )}
                <Markdown text={s.text} />
              </div>
            </details>
          );
        })}
      </section>
    </>
  );
}

function Changes({ data }: { data: Any }) {
  return (
    <section className="card">
      <div className="label">Playbook versions, newest first</div>
      <div className="f">
        {data.timeline.map((v: Any) => (
          <div key={v.version} style={{ borderLeft: "2px solid var(--accent-line)", paddingLeft: 14 }}>
            <div className="head"><h2>v{v.version}</h2><span className="chips">{v.tags.map((t: string) => <StatusPill key={t} s={t} />)}</span></div>
            <div className="s13 mut" style={{ margin: "4px 0" }}>{v.header}</div>
            <details><summary className="s13" style={{ color: "var(--accent)", minHeight: 36 }}>The change and its evidence</summary><p className="s13" style={{ whiteSpace: "pre-wrap" }}>{v.change}</p></details>
            <div className="chips" style={{ marginTop: 6 }}>
              {v.runs.map((r: string) => <Link key={r} className="chip" to={`/runs/${enc(r)}`}>{r}</Link>)}
              {v.trials.map((t: Any) => <Link key={t.path} className="chip" to={`/runs/${enc(t.run)}/file?path=${enc(t.path)}`}>trial: {t.path.split("/").pop()}</Link>)}
              {v.previous && <Link className="chip" to={`/file?area=library&path=${enc(v.previous)}`}>text before v{v.version}</Link>}
            </div>
          </div>
        ))}
        {data.older.length > 0 && (
          <div className="chips"><span className="small mut" style={{ alignSelf: "center" }}>Older texts:</span>
            {data.older.map((o: Any) => <Link key={o.path} className="chip" to={`/file?area=library&path=${enc(o.path)}`}>v{o.version}</Link>)}</div>
        )}
      </div>
    </section>
  );
}

function Roles({ data }: { data: Any }) {
  return (
    <div className="learn-grid">
      <section className="card">
        <div className="label">Adopted roles (library/roles), each through a trial</div>
        <div className="list">
          {data.roles.map((r: Any) => (
            <details key={r.path} style={{ borderTop: "1px solid var(--line)", padding: "4px 0" }}>
              <summary style={{ minHeight: 44, display: "flex", alignItems: "center", gap: 10, cursor: "pointer" }}>
                <b>{r.name}</b>{r.version != null && <span className="pill kept">v{r.version}</span>}<span className="s13 mut" style={{ flex: 1, minWidth: 0 }}>{r.purpose}</span>
              </summary>
              <div className="s13" style={{ padding: "6px 0 10px" }}>
                <div className="mut">Lineage: {r.lineage || "—"}</div>
                <div className="chips" style={{ marginTop: 8 }}>
                  <Link className="chip" to={`/file?area=library&path=${enc(r.path)}`}>current text</Link>
                  {r.history.map((h: string) => <Link key={h} className="chip" to={`/file?area=library&path=${enc(h)}`}>{h.split("/").pop()}</Link>)}
                </div>
              </div>
            </details>
          ))}
        </div>
      </section>
      <section className="card">
        <div className="label">Seed roles (the user's, in library/seed)</div>
        <div className="chips">{data.seeds.map((s: Any) => <Link key={s.path} className="chip" to={`/file?area=library&path=${enc(s.path)}`}>{s.name}</Link>)}</div>
      </section>
    </div>
  );
}

function Costs({ rows }: { rows: Any[] }) {
  const [sort, setSort] = useState<"cost" | "mean_cost" | "mean_minutes" | "sessions">("cost");
  const sorted = useMemo(() => [...rows].sort((a, b) => b[sort] - a[sort]), [rows, sort]);
  const max = Math.max(...rows.map((r) => r.mean_cost), 0.01);
  if (!rows.length) return <section className="card"><Empty>No session records yet.</Empty></section>;
  return (
    <section className="card">
      <div className="head"><span className="label" style={{ margin: 0 }}>By task type and model · records/sessions.jsonl</span>
        <select aria-label="Sort" value={sort} onChange={(e) => setSort(e.target.value as typeof sort)} style={{ minHeight: 40, background: "var(--bg)", color: "var(--fg)", border: "1px solid var(--line2)", borderRadius: 9, padding: "6px 10px" }}>
          <option value="cost">total cost</option><option value="mean_cost">mean cost</option><option value="mean_minutes">mean minutes</option><option value="sessions">sessions</option>
        </select></div>
      <div className="list" style={{ marginTop: 8 }}>
        {sorted.map((r) => (
          <div key={r.task + r.model} style={{ borderTop: "1px solid var(--line)", padding: "9px 2px" }}>
            <div className="head"><span><b>{r.task}</b> <span className="mut s13">· {shortModel(r.model)}</span></span>
              <span className="mono s13">{money(r.mean_cost)} · {r.mean_minutes} min <span className="mut">mean of {r.sessions}</span></span></div>
            <div style={{ height: 6, borderRadius: 3, background: "var(--line)", marginTop: 6 }}><div style={{ width: `${(100 * r.mean_cost) / max}%`, height: 6, borderRadius: 3, background: "var(--accent)" }} /></div>
            {(r.held || r.rework || r.failed) ? <div className="small mut" style={{ marginTop: 4 }}>retro outcomes: {r.held} held · <span className={r.rework ? "warn" : ""}>{r.rework} rework</span> · <span className={r.failed ? "err" : ""}>{r.failed} failed</span></div> : null}
          </div>
        ))}
      </div>
    </section>
  );
}

function Lessons({ items }: { items: Any[] }) {
  if (!items.length) return <section className="card"><Empty>No retrospectives yet.</Empty></section>;
  return (
    <div className="learn-grid">
      {items.map((l) => (
        <details key={l.path} className="card">
          <summary style={{ cursor: "pointer", listStyle: "none", minHeight: 44 }}>
            <div className="head"><h2>{l.is_run ? <Link to={`/runs/${enc(l.run)}`}>{l.run}</Link> : l.run}</h2><span className="small mut">{clock(l.at)}</span></div>
            <div className="s13 mut" style={{ marginTop: 6, whiteSpace: "pre-wrap", display: "-webkit-box", WebkitLineClamp: 4, WebkitBoxOrient: "vertical", overflow: "hidden" }}>{l.summary}</div>
          </summary>
          <div style={{ marginTop: 10 }}><Markdown text={l.text} /></div>
        </details>
      ))}
    </div>
  );
}
