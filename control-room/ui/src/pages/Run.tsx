import { useEffect, useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { Any, enc, getJSON, money, postJSON, useNow } from "../api";
import { useRun } from "../store";
import { useToast } from "../components/bits";
import LogsV2 from "../components/LogsV2";
import Office from "../components/Office";
import Code from "../components/Code";
import { WhatBlock, dur, Lanes, NowCard, outcomeOf, QuestionBar, ReqsBar, ReqsSheet, Stepper, Story, Tiles } from "../components/v2";
import { C } from "../theme";

const TABS: [string, string][] = [["story", "Story"], ["office", "Office"], ["agents", "Agents"], ["logs", "Logs"]];

export default function Run() {
  const { name = "" } = useParams();
  const [q, setQ] = useSearchParams();
  const { data: m } = useRun(name);
  const now = useNow(1000);
  const [menu, setMenu] = useState(false);
  const [stopping, setStopping] = useState(false);
  const [stopSent, setStopSent] = useState(false);
  const liveNow = !!m && ["running", "waiting", "no-launcher"].includes(m.state);
  const deflt = liveNow ? "office" : "story";   // the Office is the default while a run is live
  const tab = TABS.some(([k]) => k === q.get("tab")) ? q.get("tab")! : deflt;
  const setParam = (k: string, v: string | null) => { const n = new URLSearchParams(q); if (v) n.set(k, v); else n.delete(k); setQ(n); };
  useEffect(() => { if (stopSent && m && m.state !== "running") setStopSent(false); }, [m?.state]); // eslint-disable-line react-hooks/exhaustive-deps

  if (!m) return <main className="page narrow"><div className="skel" style={{ height: 60 }} /><div className="skel" style={{ height: 240 }} /><div className="skel" style={{ height: 120 }} /></main>;
  const live = m.state === "running";
  const ended = !live && m.state !== "no-launcher";
  const [icon, word, color] = outcomeOf(m.outcome);
  const sub = `${m.short || "Run"} · ${stopSent ? "stopping…" : live ? "running" : m.state === "waiting" ? "waiting for you" : word.toLowerCase()}`;
  const replay = ended && q.get("replay") === "1";

  return (
    <main className="page narrow wide2">
      <div className="bar2">
        <Link to="/" className="icon-btn" aria-label="Back to runs">‹</Link>
        <div className="ttl"><div className="tn">{m.run}</div><div className="ts" style={{ color: live ? C.live : C.mut }}>{sub}</div></div>
        <div className="menu">
          <button className="icon-btn" aria-label="More actions" aria-expanded={menu} onClick={() => setMenu(!menu)}>⋯</button>
          {menu && (
            <div className="menu-pop" onClick={() => setMenu(false)}>
              <Link to={`/runs/${enc(name)}/file?path=${enc("policy/limits.yaml")}`}>Limits (policy/limits.yaml)</Link>
              <Link to="/compare">Compare with other runs</Link>
              <a href={`/run/${enc(name)}/`}>The launcher's own timeline page</a>
              {(live || m.state === "no-launcher") && <button className="danger" onClick={() => setStopping(true)}>Stop this run…</button>}
            </div>
          )}
        </div>
      </div>

      {stopping && <Stop name={name} onClose={() => setStopping(false)} onSent={() => setStopSent(true)} />}
      {stopSent && <div className="strip warn" role="status">Stopping… the launcher is being stopped; this updates when its status changes.</div>}
      {m.state === "no-launcher" && <div className="strip warn">Status files say sessions are running, but no launcher process is running for this run.</div>}
      <QuestionBar name={name} qs={m.questions} />

      {q.get("reqs") === "1" ? <ReqsSheet name={name} onClose={() => setParam("reqs", null)} /> : <div className="run-grid">
        <aside className="run-left">
        <WhatBlock name={name} m={m} />
        {ended && m.summary ? (
          <section className="card2 summary">
            <div className="ob" style={{ color }}>{icon} {word}</div>
            <div className="sh">{m.outcome === "accepted" ? `Your ${(m.short || "product").toLowerCase()} is ready` : m.outcome === "not accepted" ? `Your ${(m.short || "product").toLowerCase()} was not accepted` : m.short || m.run}</div>
            <div className="s13">{m.reqs.total ? <Link to={`/runs/${enc(name)}?reqs=1`}>≈ {m.summary.proven} of {m.summary.total} requirements passing tests</Link> : null}{m.summary.lines?.[0] ? ` · ${m.summary.lines[0]}` : ""}</div>
            {m.summary.headline && <div className="small mut">Acceptance: “{m.summary.headline}”</div>}
            <Tiles m={m} now={now} />
            {m.summary.checks?.length > 0 && (
              <div className="checks"><b>{m.summary.checks.length} thing{m.summary.checks.length > 1 ? "s" : ""} to check yourself:</b>
                <ul>{m.summary.checks.map((c: string, i: number) => <li key={i}>{c}</li>)}</ul></div>
            )}
            {m.code?.length ? <div className="dl">{m.code.map((r: Any) => (
              <a key={r.repo} className="btn block big" href={`/api/runs/${enc(name)}/code/${enc(r.repo)}.zip?ref=${enc(r.ref)}`} download={r.file}>⤓ Download the code{m.code.length > 1 ? ` (${r.repo})` : ""} (.zip)</a>
            ))}<div className="tiny center">{m.code.map((r: Any) => r.label).join(" · ")} · how to run it is in the README{m.code.some((r: Any) => r.github) && <> · <Code name={name} repos={m.code.filter((r: Any) => r.github)} compact /></>}</div></div> : null}
          </section>
        ) : (
          <section className="card2 tracker">
            <Stepper phases={m.phases} />
            <ReqsBar name={name} reqs={m.reqs} verdict={m.acceptance?.line && m.acceptance.line.length < 140 ? m.acceptance.line : null} />
            <Tiles m={m} now={now} />
          </section>
        )}
        {live && <NowCard name={name} m={m} now={now} />}
        {ended && m.summary && (
          <section className="card2">
            <div className="nk" style={{ color: C.mut }}>How it went</div>
            <Stepper phases={m.phases} durations end={m.endedAt} />
            <div className="tiny">How long each phase took · Spec includes waiting for your answers</div>
            <div className="lines">{(m.summary.lines || []).map((l: string, i: number) => <div key={i}>• {l}</div>)}</div>
          </section>
        )}
        </aside>
        <section className="run-right">
        <nav className="seg" aria-label="Run views">
          {TABS.map(([k, l]) => <button key={k} className={tab === k ? "on" : ""} aria-current={tab === k ? "page" : undefined} onClick={() => setParam("tab", k)}>{l}</button>)}
        </nav>
        {ended && !replay && tab !== "logs" && tab !== "office" && <button className="replay-btn" onClick={() => setParam("replay", "1")}>▶ Replay the run</button>}
        {replay ? <Replay name={name} m={m} tab={tab} onExit={() => setParam("replay", null)} /> : <>
          {tab === "story" && <Story name={name} m={m} />}
          {tab === "office" && <Office name={name} m={m} now={now} />}
          {tab === "agents" && <Lanes name={name} m={m} now={now} />}
          {tab === "logs" && <LogsV2 name={name} live={live} />}
        </>}
        </section>
      </div>}
      <div className="tiny center" style={{ marginTop: 8 }}>{m.counts?.sessions} sessions · {m.counts?.roles} roles · {money(m.costUsd)}{m.later?.length ? ` · ${m.later.length} later sessions not counted in the time` : ""}</div>
    </main>
  );
}

/** Replay: the same story and lanes, driven by a clock over the run's time. */
function Replay({ name, m, tab, onExit }: { name: string; m: Any; tab: string; onExit: () => void }) {
  const t0 = m.startedAt, span = Math.max(60, (m.endedAt || t0) - t0);
  const [t, setT] = useState(0);
  const [play, setPlay] = useState(true);
  const [items, setItems] = useState<Any[] | undefined>(undefined);
  useEffect(() => {   // the replay needs the whole story, not just the newest page
    let stop = false;
    (async () => {
      let all: Any[] = [], cur: string | null = null;
      do {
        const d: Any = await getJSON(`/api/v2/runs/${enc(name)}/story?limit=300${cur ? `&before=${enc(cur)}` : ""}`);
        all = all.concat(d.items); cur = d.cursor;
      } while (cur && !stop);
      if (!stop) setItems(all);
    })().catch(() => {});
    return () => { stop = true; };
  }, [name]);
  useEffect(() => {
    if (!play) return;
    const id = window.setInterval(() => setT((x) => { const n = Math.min(span, x + span / 400); if (n >= span) setPlay(false); return n; }), 60);
    return () => clearInterval(id);
  }, [play, span]);
  const at = t0 + t;
  const phases = m.phases.map((p: Any) => ({ ...p, status: p.at && p.at <= at ? (m.phases.filter((x: Any) => x.at && x.at <= at).slice(-1)[0]?.key === p.key ? "current" : "done") : "todo" }));
  return (
    <section className="card2 replay2">
      <div className="head"><b>Replay</b><button className="btn secondary sm" onClick={onExit}>Close</button></div>
      <Stepper phases={phases} />
      <div style={{ display: "flex", gap: 12, alignItems: "center" }}>
        <button className="play" aria-label={play ? "Pause" : "Play"} onClick={() => { if (!play && t >= span) setT(0); setPlay(!play); }}>{play ? "❚❚" : "▶"}</button>
        <label className="small mut" style={{ flex: 1 }}>minute {Math.round(t / 60)} of {dur(span / 60)}<input type="range" min={0} max={span} step={span / 400} value={t} onChange={(e) => { setPlay(false); setT(parseFloat(e.target.value)); }} /></label>
      </div>
      {tab === "agents" ? <Lanes name={name} m={m} now={at} until={at} /> : <Story name={name} m={m} until={at} items={items} />}
    </section>
  );
}

function Stop({ name, onClose, onSent }: { name: string; onClose: () => void; onSent: () => void }) {
  const [typed, setTyped] = useState("");
  const [busy, setBusy] = useState(false);
  const toast = useToast();
  const go = async () => {
    setBusy(true);
    onSent();
    try {
      await postJSON(`/api/runs/${enc(name)}/stop`, { confirm: typed }, crypto.randomUUID?.());
      onClose();
    } catch (e) { toast(String((e as Error).message), true); } finally { setBusy(false); }
  };
  return (
    <section className="card2 f" style={{ borderColor: "var(--danger-line)" }} role="dialog" aria-label={`Stop ${name}`}>
      <h2>Stop {name}?</h2>
      <div className="s13">This stops the run's launcher (as Ctrl-C would) and kills its running containers. A session cut off is charged its whole budget. Type the run's name to confirm.</div>
      <input className="input" type="text" aria-label="Run name" value={typed} onChange={(e) => setTyped(e.target.value)} autoCapitalize="off" autoCorrect="off" />
      <div className="btn-row">
        <button className="btn danger solid" disabled={typed !== name || busy} onClick={go}>{busy ? "Stopping…" : `Stop ${name}`}</button>
        <button className="btn secondary" onClick={onClose}>Cancel</button>
      </div>
    </section>
  );
}
