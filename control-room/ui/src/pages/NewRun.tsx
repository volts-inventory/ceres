import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Any, enc, postJSON, useApi } from "../api";
import { NeedsYou } from "../components/Answer";
import { useToast } from "../components/bits";

const NAME_RE = /^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$/;
const AUTHOR_RE = /^([^<>\n]+?)\s*<([^<>\s]+@[^<>\s]+)>$/;
const NUMS: [string, string, string][] = [
  ["run_usd_max", "Run budget ($)", "The most the whole run may spend."],
  ["session_usd_max", "Most one session may spend ($)", "No single session's budget may go over this."],
  ["concurrency", "Sessions at once", "How many sessions and jobs may run at the same time."],
  ["session_minutes", "Minutes before a session is stopped", "Wall-clock limit per session; it is killed after this."],
  ["depth", "Session depth", "How many levels of sessions may start sessions (intake → lead → builder is 3)."],
  ["team_depth", "Team depth", "How many levels of sub-teams the lead may form below the run's own team."],
];

export default function NewRun() {
  const pre = useApi<Any>("/api/new-run", null);
  const runs = useApi<Any>("/api/v2/home");
  const settings = useApi<Any>("/api/settings");
  const ghSet = !!settings.data?.tokens?.github?.set;
  const [f, setF] = useState<Record<string, string>>({ name: "", idea: "", from: "", src: "", model: "", budget: "", network: "", release: "", commit_author: "", local_models: "" });
  const [touched, setTouched] = useState<Record<string, boolean>>({});
  const [filled, setFilled] = useState(false);
  const [busy, setBusy] = useState(false);
  const [banner, setBanner] = useState<string | null>(null);
  const [done, setDone] = useState<Any | null>(null);
  const toast = useToast();

  useEffect(() => {
    const p = pre.data;
    if (!p || filled) return;
    const l = p.limits || {};
    const v: Record<string, string> = { ...f, model: p.model || "", budget: p.budget != null ? String(p.budget) : "",
      network: Array.isArray(l.network) ? l.network.join(", ") : "", release: l.release || "", commit_author: l.commit_author || "", local_models: l.local_models || "" };
    for (const [k] of NUMS) v[k] = l[k] != null ? String(l[k]) : "";
    setF(v);
    setFilled(true);
  }, [pre.data]); // eslint-disable-line react-hooks/exhaustive-deps

  const names = new Set((runs.data?.runs || []).map((r: Any) => r.name));
  const withCode = (runs.data?.runs || []).filter((r: Any) => r.code?.length);
  const fromRun = withCode.find((r: Any) => r.name === f.from);
  const srcKind = f.from === "@github" ? "github" : f.from === "@path" ? "path" : "";
  const isChange = !!f.from;
  const errs: Record<string, string> = {};
  if (!f.name.trim()) errs.name = "Give the run a name.";
  else if (!NAME_RE.test(f.name.trim()) || ["library", "records"].includes(f.name.trim())) errs.name = "Letters, digits, '.', '_' and '-', starting with a letter or digit.";
  else if (names.has(f.name.trim())) errs.name = `${f.name.trim()} already exists; pick a new name.`;
  if (!f.idea.trim()) errs.idea = isChange ? "Describe the change." : "Describe what to build.";
  if (srcKind === "github" && !/^[A-Za-z0-9-]{1,39}\/[A-Za-z0-9._-]{1,100}(@[A-Za-z0-9._\/-]+)?$/.test(f.src.trim())) errs.src = "OWNER/NAME, optionally @branch.";
  if (srcKind === "path" && !/^\/[^@\s]*(@[A-Za-z0-9._\/-]+)?$/.test(f.src.trim())) errs.src = "A full folder path starting with /, optionally @branch.";
  if (!f.model.trim()) errs.model = "Name the model intake runs on, e.g. claude-opus-5-5.";
  const num = (k: string) => Number(f[k]);
  if (!(num("budget") > 0)) errs.budget = "A positive number of dollars.";
  for (const [k] of NUMS) if (!(num(k) > 0)) errs[k] = "A positive number.";
  if (!errs.budget && !errs.session_usd_max && num("budget") > num("session_usd_max")) errs.budget = "Over the per-session limit below.";
  if (!f.network.split(/[\s,]+/).filter(Boolean).every((d) => /^[a-z0-9.-]+$/i.test(d)) || !f.network.trim()) errs.network = "Plain domains, separated by commas or spaces.";
  if (!["github", "update", "none"].includes(f.release) || (f.release === "update" && srcKind !== "github")) errs.release = "Choose one.";
  else if (f.release !== "none" && settings.data && !ghSet) errs.release = "No GitHub token is set: add one in Settings, or turn this off.";
  if (!AUTHOR_RE.test(f.commit_author.trim())) errs.commit_author = 'In the form Name <email>.';
  const ok = Object.keys(errs).length === 0;

  const set = (k: string) => (e: { target: { value: string } }) => { setF({ ...f, [k]: e.target.value }); setTouched({ ...touched, [k]: true }); };
  const err = (k: string) => (touched[k] || touched._submit) && errs[k] ? <span className="field-err">{errs[k]}</span> : null;
  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setTouched({ ...touched, _submit: true });
    if (!ok) return;
    setBusy(true); setBanner(null);
    const limits: Record<string, unknown> = { network: f.network.split(/[\s,]+/).filter(Boolean), release: f.release, commit_author: f.commit_author.trim() };
    if (f.local_models.trim()) limits.local_models = f.local_models.trim();
    for (const [k] of NUMS) limits[k] = Number(f[k]);
    try {
      const r = await postJSON("/api/runs", { name: f.name.trim(), idea: f.idea, from: srcKind ? null : f.from || null, source: srcKind ? `${srcKind}:${f.src.trim()}` : null, model: f.model.trim(), budget: Number(f.budget), limits });
      setDone(r);
      toast(`Started ${r.started}.`);
    } catch (err) { setBanner(String((err as Error).message)); } finally { setBusy(false); }
  };
  const waiting = (runs.data?.runs || []).filter((r: Any) => r.questions?.length);

  return (
    <main className="page">
      <div className="head"><div className="l"><Link to="/" className="icon-btn" aria-label="All runs">‹</Link><h1>New run</h1></div></div>
      <div className="row" style={{ alignItems: "flex-start" }}>
        <form className="card f" onSubmit={submit} noValidate>
          {done ? (
            <div className="f">
              <div className="ok">Started {done.started}. Intake begins in a few seconds.</div>
              <pre className="out">{done.command.join(" ")}</pre>
              <div className="small mut">Launcher output goes to {done.log} in the runs folder.</div>
              <Link className="btn" to={`/runs/${enc(done.started)}`}>Open {done.started}</Link>
            </div>
          ) : (<>
            <label>Run name<input className="input" type="text" value={f.name} onChange={set("name")} autoCapitalize="off" autoCorrect="off" aria-invalid={!!err("name")} />
              <span className="hint">A new folder in the runs folder, e.g. arena-11.</span>{err("name")}</label>
            <label>Start from<select className="input" value={f.from} onChange={(e) => { const v = e.target.value; setF({ ...f, from: v, release: f.release === "update" && v !== "@github" ? "none" : f.release }); setTouched({ ...touched, from: true }); }}>
                <option value="">Nothing: build something new</option>
                <option value="@github">A GitHub repo…</option>
                <option value="@path">A folder on this Mac…</option>
                {withCode.map((r: Any) => (
                  <option key={r.name} value={r.name}>{r.name}: {r.code.map((c: Any) => c.repo).join(", ")}{r.outcome === "accepted" ? " (accepted)" : ""}</option>
                ))}
              </select>
              <span className="hint">{fromRun
                ? `Changes ${fromRun.name}'s code (${fromRun.code.map((c: Any) => `${c.repo} at ${String(c.sha).slice(0, 7)}`).join(", ")}). Agents read it and its approved ledger, and must keep what it promised unless your change says otherwise.`
                : srcKind ? "Agents read the code as it is, with its history, and must keep what works unless your change says otherwise."
                : "Or pick existing code to change: an earlier run's product, a GitHub repo or a folder."}</span></label>
            {srcKind ? <label>{srcKind === "github" ? "GitHub repo" : "Folder"}<input className="input" type="text" value={f.src} onChange={set("src")} autoCapitalize="off" autoCorrect="off" placeholder={srcKind === "github" ? "owner/name or owner/name@branch" : "/Users/you/code/app"} />
              <span className="hint">{srcKind === "github" ? "Fetched with your GitHub token by the launcher; agents never see the token." : "Must be a git repo. Copied as-is; the folder itself is not changed."}</span>{err("src")}</label> : null}
            <label>{isChange ? "Change request" : "Idea"}<textarea className="input" rows={6} value={f.idea} onChange={set("idea")} />
              <span className="hint">{isChange
                ? "What to add, fix or change, in your words. Intake turns it into criteria, with what must keep working, and asks you once."
                : "What to build, in your words. Saved as idea.md; intake turns it into criteria and asks you once."}</span>{err("idea")}</label>
            <label className="switch-row">
              <input type="checkbox" role="switch" checked={f.release !== "none" && !!f.release} onChange={(e) => { setF({ ...f, release: e.target.checked ? (srcKind === "github" ? "update" : "github") : "none" }); setTouched({ ...touched, release: true }); }} />
              <span><b>{srcKind === "github" ? "Push back to that repo when accepted" : "Push to GitHub when accepted"}</b><span className="hint">{f.release === "update"
                ? "The accepted main is pushed back to the branch it started from: fast-forward only, never forced."
                : f.release === "github"
                ? "The accepted code goes to a new private repo on your GitHub. The token stays with the launcher, never with the agents."
                : "Off: the code stays on this Mac; download it as a zip from the run page."}
                {!ghSet && settings.data ? <> No GitHub token yet: <Link to="/settings">add one in Settings</Link>.</> : null}</span></span>
            </label>{(touched.release || touched._submit) && errs.release ? <span className="field-err">{errs.release}</span> : null}
            <div className="grid2">
              <label>Intake model<input className="input" type="text" value={f.model} onChange={set("model")} autoCapitalize="off" />
                <span className="hint">The first session's model; agents choose every later one.</span>{err("model")}</label>
              <label>Intake budget ($)<input className="input" type="number" inputMode="decimal" step="any" min="0" value={f.budget} onChange={set("budget")} />
                <span className="hint">The first session's budget.</span>{err("budget")}</label>
              {NUMS.map(([k, l, h]) => (
                <label key={k}>{l}<input className="input" type="number" inputMode="decimal" step="any" min="0" value={f[k] || ""} onChange={set(k)} />
                  <span className="hint">{h}</span>{err(k)}</label>
              ))}
              <label>Commit author<input className="input" type="text" value={f.commit_author} onChange={set("commit_author")} autoCapitalize="off" />
                <span className="hint">Name &lt;email&gt; on every commit in the product.</span>{err("commit_author")}</label>
              <label>Local model server<input className="input" type="text" value={f.local_models} onChange={set("local_models")} autoCapitalize="off" placeholder="host.docker.internal:11434" />
                <span className="hint">Optional. Lets agents choose models on this Mac (Ollama) as local:&lt;name&gt;.</span></label>
            </div>
            <label>Network<textarea className="input" rows={3} value={f.network} onChange={set("network")} autoCapitalize="off" />
              <span className="hint">Domains sessions may reach (each includes its subdomains). Must include anthropic.com.</span>{err("network")}</label>
            <div className="small mut">{pre.data?.from ? `Filled in from ${pre.data.from}, the newest run, so you can start from its limits. Change anything; what you see is written to policy/limits.yaml.` : "Every field is written to policy/limits.yaml as you set it."}</div>
            {banner && <div className="banner-err" role="alert"><b>Couldn't start the run.</b> {banner}</div>}
            {touched._submit && !ok && <div className="banner-err" role="alert">Fix the {Object.keys(errs).length} field{Object.keys(errs).length > 1 ? "s" : ""} marked above.</div>}
            <button className="btn block" type="submit" disabled={busy}>{busy ? "Starting…" : "Start run"}</button>
          </>)}
        </form>
        <div style={{ flex: "1 1 320px", display: "flex", flexDirection: "column", gap: 16, minWidth: 0 }}>
          <NeedsYou runs={waiting} />
        </div>
      </div>
    </main>
  );
}
