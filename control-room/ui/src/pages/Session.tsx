import { useEffect, useState } from "react";
import { Link, useLocation, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { Any, clock, elapsed, enc, getJSON, mins, money, shortModel, useApi, useNow } from "../api";
import { Clip, Empty, Loading, Pill } from "../components/bits";
import { Markdown } from "../md";

/** One agent: a full-screen sheet on the phone, with its info, conversation, commands, prompt and raw log. */
export default function Session() {
  const { name = "", sid = "" } = useParams();
  const [q, setQ] = useSearchParams();
  const nav = useNavigate();
  const loc = useLocation();
  const base = useApi<Any>(`/api/runs/${enc(name)}/sessions/${enc(sid)}`, name);
  const running = base.data?.state === "running";
  const poll = useApi<Any>(running ? `/api/runs/${enc(name)}/sessions/${enc(sid)}?live=1` : null, null, 8000);
  const d = poll.data || base.data;
  const now = useNow(1000);
  const at = q.get("at");
  if (!d) return <Loading error={base.error} />;
  const isJob = d.kind === "job";
  const end = d.finished || (running ? now : null);
  const total = d.started && end ? end - d.started : null;
  const waited = (d.waits || []).reduce((n: number, w: number[]) => n + w[1], 0);
  const tabs: [string, string][] = isJob
    ? [["job", "Job output"], ["info", "Info"], ["prompt", "Command"], ["raw", "Raw log"]]
    : [["conv", "Conversation"], ["info", "Info"], ["cmds", `Commands ${d.commands.length}`], ["prompt", "Prompt"], ["raw", "Raw log"]];
  const want = q.get("tab") || (isJob ? "job" : "conv");
  const tab = tabs.some(([k]) => k === want) ? want : tabs[0][0];
  const setTab = (t: string) => { const n = new URLSearchParams(q); n.set("tab", t); n.delete("at"); setQ(n, { replace: true }); };
  const back = () => (loc.key !== "default" ? nav(-1) : nav(`/runs/${enc(name)}`));

  const info = (
    <div className="f">
      <div className="card kv">
        <div><div className="k">Role</div><div className="v">{d.role_file ? <Link to={roleLink(name, d.role_file)}>{d.role}</Link> : d.role}</div></div>
        <div><div className="k">Model</div><div className="v">{isJob ? "none (job)" : shortModel(d.model)}<div className="small mut mono">{d.model || ""}</div></div></div>
        <div><div className="k">Cost / budget</div><div className="v mono">{isJob ? "free" : `${money(d.cost)} / ${money(d.budget)}`}</div></div>
        <div><div className="k">Time</div><div className="v mono">{running && d.started ? elapsed(now - d.started) : mins(total)}</div></div>
        <div><div className="k">Started by</div><div className="v">{["user", "launcher"].includes(d.parent) ? d.parent : <Link to={`/runs/${enc(name)}/s/${enc(d.parent)}`}>{d.parent}</Link>}</div></div>
        <div><div className="k">Started</div><div className="v">{clock(d.started)}</div></div>
        <div><div className="k">Stage · task</div><div className="v">{d.stage} · {d.task_type || "—"}</div></div>
        <div><div className="k">Team</div><div className="v">{d.team || "—"}</div></div>
        {d.status?.repo && <div style={{ gridColumn: "1 / -1" }}><div className="k">Repo</div><div className="v mono small">{d.status.repo} ({d.status.repo_mode || "—"}) @ {d.status.ref || "—"}{d.status.commit ? ` · ${String(d.status.commit).slice(0, 10)}` : ""}</div></div>}
        {d.handed_off_to && <div><div className="k">Handed off to</div><div className="v"><Link to={`/runs/${enc(name)}/s/${enc(d.handed_off_to)}`}>{d.handed_off_to}</Link></div></div>}
        {d.continues && <div><div className="k">Continues</div><div className="v"><Link to={`/runs/${enc(name)}/s/${enc(d.continues)}`}>{d.continues}</Link></div></div>}
        {d.status?.repo_note && <div style={{ gridColumn: "1 / -1" }}><div className="k">Repo note (launcher)</div><div className="v mono small">{d.status.repo_note}</div></div>}
        {d.reason_refused && <div style={{ gridColumn: "1 / -1" }}><div className="k">Refused by the launcher</div><div className="v err">{d.reason_refused}</div></div>}
      </div>
      {d.reason && <div className="card"><div className="label">Why this agent, this model</div><div className="s13" style={{ whiteSpace: "pre-wrap" }}>{d.reason}</div></div>}
      <div className="card">
        <div className="label">Wrote</div>
        <div className="list mono" style={{ fontSize: 12 }}>
          {d.wrote_detail.length ? d.wrote_detail.map((w: Any) => (
            <Link className="it" key={w.path} to={`/runs/${enc(name)}/file?path=${enc(w.path)}`}>
              <span>{w.path.replace(/^artifacts\//, "")}</span><span className="mut">{({ A: "new", M: "changed", D: "deleted" } as Record<string, string>)[w.change] || w.change}</span>
            </Link>
          )) : <span className="mut">No artifacts recorded.</span>}
        </div>
        {d.children.length > 0 && <><div className="label" style={{ marginTop: 12 }}>Started</div>
          <div className="chips">{d.children.map((c: string) => <Link key={c} className="chip" to={`/runs/${enc(name)}/s/${enc(c)}`}>{c}</Link>)}</div></>}
      </div>
      {!isJob && total ? (
        <div className="card">
          <div className="label">Where the time went</div>
          <div className="split"><div style={{ width: `${100 * Math.max(0, 1 - waited / total)}%`, background: "var(--accent)" }} /><div style={{ width: `${100 * Math.min(1, waited / total)}%`, background: "var(--wait)" }} /></div>
          <div className="head small mut" style={{ marginTop: 8 }}><span>thinking + editing {mins(Math.max(0, total - waited))}</span><span>waiting on commands {mins(waited)}</span></div>
        </div>
      ) : null}
      <Link className="btn secondary" to={`/runs/${enc(name)}?tab=logs&agent=${enc(sid)}`}>This agent in the run's log</Link>
    </div>
  );

  return (
    <main className="page">
      <div className="sheet-head">
        <div className="head" style={{ flexWrap: "nowrap" }}>
          <div className="l" style={{ flexWrap: "nowrap", minWidth: 0 }}>
            <button className="icon-btn" aria-label="Back" onClick={back}>‹</button>
            <div style={{ minWidth: 0 }}>
              <h1 className="mono" style={{ fontSize: 17, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{d.id}</h1>
              <div className="small mut"><Link to={`/runs/${enc(name)}`}>{name}</Link> · {d.role} · {isJob ? "job" : shortModel(d.model)}</div>
            </div>
          </div>
          <Pill state={d.state} text={`${d.state}${d.stop && d.stop !== "success" ? ` · ${d.stop}` : ""}`} />
        </div>
        <div className="tabs" role="tablist">
          {tabs.map(([k, l]) => (
            <button key={k} role="tab" aria-selected={tab === k} className={`tab ${tab === k ? "on" : ""} ${k === "info" ? "only-sm" : ""}`} onClick={() => setTab(k)}>{l}</button>
          ))}
        </div>
      </div>
      <div className="row" style={{ alignItems: "flex-start" }}>
        <aside className="hide-sm" style={{ flex: "1 1 300px", minWidth: 0 }}>{info}</aside>
        <section className="wide" style={{ display: "flex", flexDirection: "column", gap: 14, minWidth: 0 }}>
          {tab === "info" && <div className="only-sm">{info}</div>}
          {tab !== "info" && (
            <div className="card">
              {tab === "conv" && <Conversation items={d.transcript} at={at ? parseFloat(at) : null} cmds={q.get("cmds") === "1" || !!at}
                onCmds={(v) => { const n = new URLSearchParams(q); if (v) n.set("cmds", "1"); else n.delete("cmds"); setQ(n, { replace: true }); }} />}
              {tab === "cmds" && <Commands items={d.commands} />}
              {tab === "prompt" && (
                <div className="f">
                  <pre className="out" style={{ maxHeight: "none" }}>{d.prompt || "(not recorded)"}</pre>
                  {Object.keys(d.request || {}).length > 0 && <><div className="label">The request</div><pre className="out">{JSON.stringify(d.request, null, 2)}</pre></>}
                </div>
              )}
              {tab === "job" && <pre className="out" style={{ maxHeight: "none" }}>{d.job_output || "(no output yet)"}{d.status?.exit_code != null ? `\n\nexit code ${d.status.exit_code}` : ""}</pre>}
              {tab === "raw" && <RawLog name={name} sid={sid} />}
            </div>
          )}
          {tab === "info" && <div className="hide-sm" />}
          {d.final_full && tab !== "raw" && <div className="card"><div className="label">Final message</div><Markdown text={d.final_full} /></div>}
        </section>
      </div>
    </main>
  );
}

function roleLink(run: string, role: string): string {
  if (role.startsWith("library/")) return `/file?area=library&path=${enc(role.slice(8))}`;
  return `/runs/${enc(run)}/file?path=${enc(role)}`;
}

function Conversation({ items: all, at, cmds, onCmds }: { items: Any[]; at: number | null; cmds: boolean; onCmds: (v: boolean) => void }) {
  const items = cmds ? all : all.filter((it) => it.kind !== "tool" && it.kind !== "thinking");
  const hidden = all.length - items.length;
  const target = at == null ? -1 : items.findIndex((it) => it.at != null && it.at >= at - 0.5 && it.kind !== "init");
  useEffect(() => {
    if (target < 0) return;
    const el = document.getElementById(`it-${target}`);
    if (el) {
      if (el.tagName === "DETAILS") (el as HTMLDetailsElement).open = true;
      setTimeout(() => el.scrollIntoView({ block: "center" }), 50);
    }
  }, [target]);
  if (!all.length) return <Empty>No transcript.</Empty>;
  return (
    <div className="conv">
      <label className="toggle"><input type="checkbox" checked={cmds} onChange={(e) => onCmds(e.target.checked)} /> show commands and thinking{!cmds && hidden ? ` (${hidden} hidden)` : ""}</label>
      {items.map((it, i) => {
        const sub = it.sub ? "sub" : "", hl = i === target ? "hl-item" : "";
        if (it.kind === "text") return (
          <div key={i} id={`it-${i}`} className={`msg ${it.role} ${sub} ${hl}`}><span className="who">{it.role === "user" ? "prompt" : "assistant"}</span>
            {it.role === "assistant" ? <Markdown text={it.text} /> : <Clip text={it.text} n={800} />}</div>
        );
        if (it.kind === "thinking") return (
          <details key={i} id={`it-${i}`} className={`tool ${sub} ${hl}`}><summary><span className="nm">thinking</span></summary><div className="sec"><Clip text={it.text} /></div></details>
        );
        if (it.kind === "tool") return (
          <details key={i} id={`it-${i}`} className={`tool ${sub} ${it.is_error ? "error" : ""} ${hl}`}>
            <summary><span className="nm"><b>{it.name}</b> · {it.summary}</span>{it.seconds != null ? <span className="secs">{it.seconds} s</span> : it.output == null ? <span className="secs">…</span> : null}</summary>
            <div className="sec">
              <div className="lb">input</div><Clip text={it.input} n={600} />
              <div className="lb">{it.is_error ? "error" : "result"}{it.cut ? " (cut in the middle)" : ""}</div>
              <Clip text={it.output ?? "(no result yet)"} n={1200} />
            </div>
          </details>
        );
        if (it.kind === "result") return <div key={i} className="small mut">— call ended: {it.subtype}{it.is_error ? " (error)" : ""} · {money(it.cost)}{it.turns ? ` · ${it.turns} turns` : ""}</div>;
        if (it.kind === "init") return <div key={i} className="small mut">— session started on {it.model}</div>;
        return null;
      })}
    </div>
  );
}

function Commands({ items }: { items: Any[] }) {
  if (!items.length) return <Empty>No shell commands recorded.</Empty>;
  return (
    <div className="conv">
      {items.map((c, i) => (
        <details key={i} className={`tool ${c.is_error ? "error" : ""}`}>
          <summary><span className="nm"><b>$</b> {String(c.command || "").split("\n")[0].slice(0, 200)}</span>{c.seconds != null && <span className="secs">{c.seconds} s</span>}</summary>
          <div className="sec"><div className="lb">command</div><Clip text={String(c.command || "")} n={600} /><div className="lb">output</div><Clip text={String(c.output ?? "(none)")} n={1200} /></div>
        </details>
      ))}
    </div>
  );
}

function RawLog({ name, sid }: { name: string; sid: string }) {
  const [page, setPage] = useState<Any | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const load = (offset: number) => getJSON(`/api/runs/${enc(name)}/sessions/${enc(sid)}/log?offset=${offset}&limit=100`).then(setPage).catch((e) => setErr(e.message));
  useEffect(() => { load(0); }, [name, sid]); // eslint-disable-line react-hooks/exhaustive-deps
  if (err) return <span className="err">{err}</span>;
  if (!page) return <div className="skel" style={{ height: 200 }} />;
  return (
    <div className="f">
      <div className="head small mut">
        <span>lines {page.offset + 1}–{Math.min(page.total, page.offset + page.limit)} of {page.total}</span>
        <span style={{ display: "flex", gap: 8 }}>
          <button className="btn secondary sm" disabled={page.offset === 0} onClick={() => load(Math.max(0, page.offset - page.limit))}>← Earlier</button>
          <button className="btn secondary sm" disabled={page.offset + page.limit >= page.total} onClick={() => load(page.offset + page.limit)}>Later →</button>
        </span>
      </div>
      <pre className="out" style={{ maxHeight: "70vh" }}>{page.lines.map((l: string, i: number) => `${page.offset + i + 1}  ${l}`).join("\n")}</pre>
    </div>
  );
}
