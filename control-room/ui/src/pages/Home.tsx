import { Link } from "react-router-dom";
import { Any, enc, money, useNow } from "../api";
import { useStore } from "../store";
import { dur, outcomeOf, PhaseBar } from "../components/v2";
import { MetroMap } from "./Compare";
import { useApi } from "../api";
import { C } from "../theme";

/** Home: a question first, then what is running, then recent runs as one-line rows. */
export default function Home() {
  const h = useStore("home");
  const now = useNow(1000);
  const wide = typeof window !== "undefined" && window.innerWidth >= 1024;
  if (!h) return <main className="page narrow"><div className="skel" style={{ height: 70 }} /><div className="skel" style={{ height: 160 }} /><div className="skel" style={{ height: 240 }} /></main>;
  const waiting: Any[] = (h.questionsAll || []).filter((q: Any) => !q.answered);
  const live: Any[] = h.live || [];
  const recent: Any[] = (h.runs || []).filter((r: Any) => !live.some((l) => l.run === r.name)).slice(0, 6);
  return (
    <main className="page narrow wide2">
      <div className="home-grid">
      <div className="home-left">
      {waiting.map((q) => (
        <div key={q.run + q.path} className="qbar">
          <div style={{ flex: 1, minWidth: 0 }}><div className="qt">{q.run} has a question</div><div className="qs">{q.title} · asked {Math.max(1, Math.round((now - q.at) / 60))} min ago</div></div>
          <Link className="btn warn" to={`/runs/${enc(q.run)}/answer`}>Answer</Link>
        </div>
      ))}
      {live.length > 0 && <div className="sec-k">Running</div>}
      {live.map((r) => {
        const cur = (r.phases || []).find((p: Any) => p.status === "current");
        return (
          <Link key={r.run} to={`/runs/${enc(r.run)}`} className="card2 runcard">
            <div className="rh"><span className="rn">{r.run}</span><span className="rp" style={{ color: C.live }}><span className="dot live" />{cur ? `${cur.label}${cur.loops ? ` ↺${cur.loops}` : ""}` : "running"}</span></div>
            {r.description && <div className="rdesc">{r.description}</div>}
            {r.phases && <PhaseBar phases={r.phases} />}
            {r.leadLine && <div className="rl">{r.leadLine}</div>}
            <div className="rm mono">{r.reqs?.total ? `${r.reqs.passing}/${r.reqs.total} passing · ` : ""}{r.startedAt ? dur((now - r.startedAt) / 60) : ""} · {money(r.costUsd)}</div>
          </Link>
        );
      })}
      {!live.length && !waiting.length && <div className="card2 head"><span className="mut">Nothing is running.</span><Link className="btn sm" to="/new">Start a run</Link></div>}
      <div className="sec-k">Recent</div>
      <div className="card2 rows">
        {recent.map((r) => {
          const [icon, word, color] = outcomeOf(r.outcome);
          const bits = [word, r.minutes ? dur(r.minutes) + (r.minutesFrom === "approval" && wide ? " after approval" : "") : null, money(r.cost), r.checks ? `${r.checks} thing${r.checks > 1 ? "s" : ""} to check` : null].filter(Boolean);
          return (
            <Link key={r.name} to={`/runs/${enc(r.name)}`} className="rrow">
              <span className="ri" style={{ color, borderColor: color }}>{icon}</span>
              <span className="rb"><span className="rt">{r.name}{!r.description && r.short ? ` · ${r.short}` : ""}</span>{r.description && <span className="rdesc">{r.description}</span>}<span className="rs">{bits.join(" · ")}</span></span>
              <span className="mut">›</span>
            </Link>
          );
        })}
        <Link to="/compare" className="rrow all">All runs · Compare</Link>
      </div>
      <div className="tiny center phone-only">practice v{h.practice?.version ?? "?"} · {h.plan?.windows?.map((w: Any) => `${Math.round((w.used || 0) * 100)}% of the ${w.name === "five_hour" ? "5-hour" : "7-day"} plan window`).join(" · ")}</div>
      </div>
      <aside className="home-right">
        <HomeMetro />
        <div className="tiles2">
          <Link className="t2" to="/learning"><div className="k">Playbook</div><div className="v">practice v{h.practice?.version ?? "?"}</div><div className="n">{h.practice?.status}</div></Link>
          <div className="t2"><div className="k">Claude plan usage</div>{(h.plan?.windows || []).map((w: Any) => <div key={w.name} className="n">{Math.round((w.used || 0) * 100)}% of the {w.name === "five_hour" ? "5-hour" : "7-day"} window</div>)}</div>
        </div>
      </aside>
      </div>
    </main>
  );
}

/** Compare's metro map of the recent same-idea runs (wide screens only). */
function HomeMetro() {
  const { data, error } = useApi<Any>("/api/metro");
  return (
    <section className="card2">
      <div className="head"><span className="sec-k">Recent runs compared · minutes after approval</span><Link className="s13" to="/compare">Compare →</Link></div>
      <MetroMap data={data} error={error} />
    </section>
  );
}
