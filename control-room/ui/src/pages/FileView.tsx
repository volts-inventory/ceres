import { Link, useParams, useSearchParams } from "react-router-dom";
import { Any, clock, enc, useApi } from "../api";
import { Loading } from "../components/bits";
import { Markdown, splitFront } from "../md";

/** An artifact, approval, library or records file: rendered, with its versions from history.git. */
export default function FileView() {
  const { name } = useParams();
  const [q, setQ] = useSearchParams();
  const path = q.get("path") || "";
  const rev = q.get("rev");
  const area = q.get("area");
  const url = name
    ? `/api/runs/${enc(name)}/artifact?path=${enc(path)}${rev ? `&rev=${enc(rev)}` : ""}`
    : `/api/${area === "records" ? "records" : "library"}/file?path=${enc(path)}`;
  const { data, error } = useApi<Any>(url, name || null);
  if (!data) return <Loading error={error} />;
  const back = name ? <Link to={`/runs/${enc(name)}`} className="mut s13">← {name}</Link>
    : <Link to={area === "records" ? "/records" : "/library"} className="mut s13">← {area === "records" ? "Records" : "Library"}</Link>;
  return (
    <main className="page">
      <div className="head">
        <div className="l">{back}<h1 className="mono" style={{ fontSize: 16, wordBreak: "break-all" }}>{data.path}</h1>
          {rev && <span className="pill waiting">version {rev.slice(0, 8)}</span>}</div>
        {data.truncated && <span className="small mut">shown in part ({Math.round(data.size / 1024)} KB)</span>}
      </div>
      <div className="row" style={{ alignItems: "flex-start" }}>
        <section className="card wide"><Body path={path} text={data.text || ""} /></section>
        {name && (
          <aside className="card">
            <div className="label">Versions (history.git)</div>
            <div className="list s13">
              {data.history?.length ? data.history.map((h: Any, i: number) => (
                <div key={h.rev} className="it">
                  <button className={`chip ${(rev ? rev === h.rev : i === 0) ? "sel" : ""}`} onClick={() => { const n = new URLSearchParams(q); if (i === 0) n.delete("rev"); else n.set("rev", h.rev); setQ(n); }}>
                    {i === 0 ? "latest" : h.rev.slice(0, 8)}</button>
                  <span className="mut"><Link to={`/runs/${enc(name)}/s/${enc(h.session)}`}>{h.session}</Link> · {clock(h.at)}</span>
                </div>
              )) : <span className="mut">No recorded versions.</span>}
            </div>
          </aside>
        )}
      </div>
    </main>
  );
}

function Body({ path, text }: { path: string; text: string }) {
  if (/\.(md|markdown)$/i.test(path)) {
    const { front, body } = splitFront(text);
    return <>{front && <pre className="front">{front}</pre>}<Markdown text={body} /></>;
  }
  if (/\.json$/i.test(path)) {
    try { return <pre className="out" style={{ maxHeight: "none" }}>{JSON.stringify(JSON.parse(text), null, 2)}</pre>; } catch { /* show as is */ }
  }
  if (/\.jsonl$/i.test(path)) {
    const lines = text.split("\n").filter(Boolean).map((l) => { try { return JSON.stringify(JSON.parse(l), null, 2); } catch { return l; } });
    return <pre className="out" style={{ maxHeight: "none" }}>{lines.join("\n\n")}</pre>;
  }
  return <pre className="out mono" style={{ maxHeight: "none" }}>{text}</pre>;
}
