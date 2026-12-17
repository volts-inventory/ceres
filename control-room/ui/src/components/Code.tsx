import { Any, enc, useApi } from "../api";

/** "Get the code": a zip of each product repo (main, or the newest branch), and the GitHub link if one was recorded. */
export default function Code({ name, repos: given, compact }: { name: string; repos?: Any[]; compact?: boolean }) {
  const { data } = useApi<Any>(given ? null : `/api/runs/${enc(name)}/code`, null);
  const repos: Any[] = given || data?.repos || [];
  if (!repos.length) return null;
  return (
    <div className={compact ? "code-row compact" : "code-row"}>
      {repos.map((r) => (
        <div key={r.repo} className="code-item">
          <a className="btn secondary sm" href={`/api/runs/${enc(name)}/code/${enc(r.repo)}.zip?ref=${enc(r.ref)}`} download={r.file}>
            ⤓ Download {repos.length > 1 ? r.repo : "code"} (.zip)
          </a>
          {!compact && <span className="small mut mono">{r.label}</span>}
          {r.github && <a className="btn secondary sm" href={r.github} target="_blank" rel="noopener noreferrer">Open on GitHub ↗</a>}
        </div>
      ))}
    </div>
  );
}
