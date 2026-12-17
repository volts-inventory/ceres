import { useRef, useState } from "react";
import { Link } from "react-router-dom";
import { Any, enc, postJSON, useApi } from "../api";
import { Markdown } from "../md";
import { useToast } from "./bits";
import { store } from "../store";

/** The open questions of one run, each answerable once: writes the run's answer file. */
export default function AnswerPanels({ name }: { name: string }) {
  const { data, error, reload } = useApi<Any>(`/api/runs/${enc(name)}/questions`, name);
  const shown = useRef(new Set<string>());
  if (error) return <div className="err s13">{error}</div>;
  if (!data) return <div className="skel" style={{ height: 160 }} />;
  // Keep a panel up after its answer is written, so its confirmation stays on screen.
  const open = data.questions.filter((q: Any) => q.valid && (!q.answered || shown.current.has(q.path)));
  open.forEach((q: Any) => shown.current.add(q.path));
  return <>{open.map((q: Any) => <Panel key={q.path} name={name} q={q} onDone={reload} />)}</>;
}

/** "Needs you": a compact card that opens the answer form in place. */
export function NeedsYou({ runs }: { runs: Any[] }) {
  const waiting = runs.flatMap((r) => (r.questions || []).map((q: Any) => ({ run: r.name, q })));
  const [open, setOpen] = useState<string | null>(null);
  if (!waiting.length) return null;
  return (
    <>
      {waiting.map(({ run, q }) => (
        <section key={run + q.path} className="card warn-card f">
          <div className="l"><span className="pill waiting">needs you</span> <Link to={`/runs/${enc(run)}`} style={{ fontWeight: 600 }}>{run}</Link></div>
          <div style={{ fontWeight: 600 }}>{q.title}</div>
          {open === run + q.path ? <AnswerPanels name={run} /> : <button className="btn warn block" onClick={() => setOpen(run + q.path)}>Answer now</button>}
        </section>
      ))}
    </>
  );
}

/** Whether the answer may be written: every choice picked, or a note saying what to do. */
export function canApprove(ids: string[], picks: Record<string, string>, notes: string): boolean {
  return ids.every((id) => (picks[id] || "").trim()) || notes.trim().length > 0;
}

function Panel({ name, q, onDone }: { name: string; q: Any; onDone: () => void }) {
  const [picks, setPicks] = useState<Record<string, string>>({});
  const [extra, setExtra] = useState("");
  const [notes, setNotes] = useState("");
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);
  const [review, setReview] = useState<boolean | null>(null);   // null: editing; true/false: reviewing an approve / send-back
  const [written, setWritten] = useState<string | null>(null);
  const keyRef = useRef(`answer-${Math.random().toString(36).slice(2)}`);
  const toast = useToast();
  const choices: Any[] = q.choices.choices;
  const ids: string[] = choices.map((c) => c.id);
  const picked = ids.filter((id) => (picks[id] || "").trim()).length;
  const ok = canApprove(ids, picks, notes);

  const parseExtra = (): Record<string, string> | null => {
    const ex: Record<string, string> = {};
    for (const line of extra.split("\n")) {
      const m = /^\s*([A-Za-z0-9][A-Za-z0-9_.-]*)\s*:\s*(.*)$/.exec(line);
      if (m) ex[m[1]] = m[2].trim();
      else if (line.trim()) { setMsg(`Advanced: "${line}" isn't "key: value"`); return null; }
    }
    return ex;
  };
  const submit = async (approve: boolean) => {
    const ex = parseExtra();
    if (!ex) return;
    setBusy(true); setMsg(null);
    const st = store(`run:${name}`), before = st.data;
    if (before?.questions) st.set({ ...before, questions: before.questions.filter((x: Any) => x.path !== q.path) });   // optimistic
    try {
      const r = await postJSON(`/api/runs/${enc(name)}/answer`, { question: q.path, approve, picks, extra: ex, notes }, keyRef.current);
      setWritten(r.content);
      setReview(null);
      toast(`${approve ? "Approved" : "Sent back"}. The waiting session starts by itself.`);
      onDone();
    } catch (e) { if (before) st.set(before); setMsg(String((e as Error).message)); } finally { setBusy(false); }
  };

  if (written) return <div className="f"><div className="ok s13">Answer written to {q.answer_file}. The run continues by itself.</div><pre className="out">{written}</pre></div>;

  if (review !== null) return (
    <div className="f review">
      <h2>{review ? "Approve with these answers?" : "Send it back?"}</h2>
      <div className="list">
        {choices.map((c) => {
          const o = c.options.find((x: Any) => x.id === picks[c.id]);
          return <div key={c.id} className="it"><span><b>{c.id}</b> {c.title}</span><span className={picks[c.id] ? "" : "warn"}>{picks[c.id] ? `${picks[c.id]}${o ? ` · ${o.text.slice(0, 60)}${o.text.length > 60 ? "…" : ""}` : ""}` : "left to the agents"}</span></div>;
        })}
        {notes.trim() && <div className="it"><span>Your note</span><span>{notes}</span></div>}
      </div>
      <div className="small mut">Written once to {q.answer_file}; it can't be changed here afterwards.</div>
      {msg && <div className="banner-err">{msg}</div>}
      <div className="btn-row">
        <button className={`btn ${review ? "warn" : "secondary"}`} disabled={busy} onClick={() => submit(review)}>{busy ? "Writing…" : review ? "Write approval" : "Write send-back"}</button>
        <button className="btn secondary" disabled={busy} onClick={() => setReview(null)}>Change answers</button>
      </div>
    </div>
  );

  return (
    <div className="f">
      <details><summary className="link-btn">Read the whole question</summary><Markdown text={q.markdown} /></details>
      <div className="head"><span className="label" style={{ margin: 0 }}>Your choices</span><span className={`small ${picked === ids.length ? "ok" : "warn"}`}>{picked} of {ids.length} picked</span></div>
      {choices.map((c) => (
        <fieldset key={c.id} className="choice">
          <legend>{c.id}{c.title ? ` · ${c.title}` : ""}</legend>
          {c.options.length ? c.options.map((o: Any) => (
            <label key={o.id} className={`opt-card ${picks[c.id] === o.id ? "on" : ""}`}>
              <input type="radio" name={`${name}-${q.path}-${c.id}`} checked={picks[c.id] === o.id} onChange={() => setPicks({ ...picks, [c.id]: o.id })} />
              <span className="letter">{o.id}</span>
              <span className="otext">{o.text.replace(/^\((panel majority|recommended)[^)]*\):?\s*/i, "")}</span>
              {c.recommended === o.id && <span className="rec">Recommended</span>}
            </label>
          )) : <input className="input" type="text" aria-label={`${c.id} answer`} value={picks[c.id] || ""} onChange={(e) => setPicks({ ...picks, [c.id]: e.target.value })} />}
        </fieldset>
      ))}
      <label className="f"><span className="small mut">Note (your words, saved with the answer). Needed to send it back, or to approve with choices left open.</span>
        <textarea className="input" rows={2} value={notes} onChange={(e) => setNotes(e.target.value)} />
      </label>
      <details><summary className="link-btn">Advanced: other keys</summary>
        <label className="f"><span className="small mut">One "key: value" per line, written as given.</span><textarea className="input" rows={2} value={extra} onChange={(e) => setExtra(e.target.value)} /></label>
      </details>
      {msg && <div className="banner-err">{msg}</div>}
      <div className="btn-row">
        <button className="btn warn" disabled={!ok} onClick={() => { if (parseExtra()) setReview(true); }}>{ok ? "Review and approve" : `Pick ${ids.length - picked} more, or write a note`}</button>
        <button className="btn secondary" disabled={!notes.trim()} onClick={() => { if (parseExtra()) setReview(false); }}>Send back</button>
      </div>
    </div>
  );
}
