import { useEffect, useRef, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { Any, enc, getJSON, hhmm } from "../api";
import { C } from "../theme";

const FILTERS: [string, string][] = [["happened", "What happened"], ["all", "Everything"], ["commands", "Commands"], ["errors", "Errors"], ["lifecycle", "Starts & ends"]];
const ICON_COLOR: Record<string, string> = { lead: C.accent, steward: C.accent, launcher: C.dim };

function icon(sid: string): [string, string] {
  const base = sid.replace(/-\d+$/, "");
  const letter = sid === "launcher" ? "⚙" : base.slice(0, 1).toUpperCase();
  return [letter, ICON_COLOR[base] || (/(eval|review|qa|suite|test|mutation)/.test(base) ? C.warn : /(build|merge|accept)/.test(base) ? C.live : C.done)];
}

/** The run's log, newest first: filter chips, search, an agent filter, Follow while running, Load older. */
export default function LogsV2({ name, live }: { name: string; live: boolean }) {
  const [q, setQ] = useSearchParams();
  const filter = q.get("filter") || "happened", agent = q.get("agent") || "";
  const [text, setText] = useState(q.get("q") || "");
  const [follow, setFollow] = useState(live);
  const [events, setEvents] = useState<Any[]>([]);
  const [cursor, setCursor] = useState<string | null>(null);
  const [agents, setAgents] = useState<string[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const nav = useNavigate();
  const es = useRef<EventSource | null>(null);
  const qs = (cur?: string | null) => `/api/v2/runs/${enc(name)}/logs?filter=${enc(filter)}${agent ? `&agent=${enc(agent)}` : ""}${q.get("q") ? `&q=${enc(q.get("q")!)}` : ""}${cur ? `&cursor=${enc(cur)}` : ""}`;
  const set = (k: string, v: string) => { const n = new URLSearchParams(q); if (v) n.set(k, v); else n.delete(k); setQ(n, { replace: true }); };

  useEffect(() => {
    setLoading(true);
    getJSON(qs()).then((d) => { setEvents(d.events); setCursor(d.cursor); setAgents(d.agents); setError(null); }).catch((e) => setError(e.message)).finally(() => setLoading(false));
  }, [name, filter, agent, q.get("q")]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    const t = setTimeout(() => { if (text !== (q.get("q") || "")) set("q", text); }, 350);
    return () => clearTimeout(t);
  }, [text]); // eslint-disable-line react-hooks/exhaustive-deps
  // Follow: new events arrive on the stream and are added on top (filtered here the same way the server does).
  useEffect(() => {
    if (!live || !follow) return;
    const open = () => {
      if (document.hidden || es.current) return;
      const s = new EventSource(`/api/v2/stream?scope=${enc(`logs:${name}`)}`);
      s.addEventListener("log", (e) => {
        const add: Any[] = JSON.parse((e as MessageEvent).data).filter((x: Any) =>
          (filter === "all" || (filter === "happened" && (x.type !== "command" || x.error)) || (filter === "commands" && x.type === "command")
            || (filter === "errors" && x.error) || (filter === "lifecycle" && x.type === "lifecycle"))
          && (!agent || x.sid === agent) && (!q.get("q") || x.text.toLowerCase().includes(q.get("q")!.toLowerCase())));
        if (add.length) setEvents((cur) => [...add.reverse(), ...cur].slice(0, 2000));
      });
      es.current = s;
    };
    const close = () => { es.current?.close(); es.current = null; };
    const vis = () => (document.hidden ? close() : open());
    open();
    document.addEventListener("visibilitychange", vis);
    return () => { close(); document.removeEventListener("visibilitychange", vis); };
  }, [live, follow, name, filter, agent, q.get("q")]); // eslint-disable-line react-hooks/exhaustive-deps

  return (
    <section className="logs2">
      <div className="chips" role="tablist">
        {FILTERS.map(([k, l]) => <button key={k} role="tab" aria-selected={filter === k} className={`chip ${filter === k ? "sel" : ""}`} onClick={() => set("filter", k === "happened" ? "" : k)}>{l}</button>)}
      </div>
      <div className="logbar">
        <input type="search" placeholder="Search" value={text} onChange={(e) => setText(e.target.value)} aria-label="Search the log" />
        <select aria-label="Agent" value={agent} onChange={(e) => set("agent", e.target.value)}>
          <option value="">all agents</option>{agents.map((a) => <option key={a} value={a}>{a}</option>)}
        </select>
        {live && <label className="toggle"><input type="checkbox" checked={follow} onChange={(e) => setFollow(e.target.checked)} /> Follow</label>}
      </div>
      {error && <div className="banner-err">{error}</div>}
      {loading && !events.length ? <div className="skel" style={{ height: 300 }} /> : !events.length ? <div className="card mut s13">Nothing matches.</div> : (
        <div className="loglist2">
          {events.map((e) => {
            const [ic, col] = icon(e.sid);
            return (
              <button key={e.id} className={`ll ${e.type} ${e.error ? "error" : ""}`} onClick={() => e.sid !== "launcher" && (e.type === "decision" && e.path ? nav(`/runs/${enc(name)}/file?path=${enc(e.path)}`) : nav(`/runs/${enc(name)}/s/${enc(e.sid)}?at=${e.at}`))}>
                <span className="ic" style={{ borderColor: col, color: col }} aria-hidden>{ic}</span>
                <span className="lb"><span className="lh"><span className="who mono">{e.sid}</span><span className="t mono">{hhmm(e.at)}</span></span>
                  <span className="lt">{e.text}{e.seconds >= 1 ? <span className="sec"> {Math.round(e.seconds)}s</span> : null}</span></span>
              </button>
            );
          })}
          {cursor && <button className="btn secondary block" onClick={() => getJSON(qs(cursor)).then((d) => { setEvents([...events, ...d.events]); setCursor(d.cursor); })}>Load older</button>}
        </div>
      )}
    </section>
  );
}
