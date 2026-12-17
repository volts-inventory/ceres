import { useState } from "react";
import { Link } from "react-router-dom";
import { Any, postJSON, useApi } from "../api";
import { useToast } from "../components/bits";

/* Tokens, write-only: the page shows whether each is set and when it changed, never the value.
 * Replacing one writes <data>/config/<name>-token (mode 600) on the Mac running the control room. */

const LABEL: Record<string, string> = { claude: "Claude token", github: "GitHub token" };
const HELP: Record<string, string> = {
  claude: "From `claude setup-token` on any machine signed in to your Max plan. Starts with sk-ant-.",
  github: "A GitHub token that can create private repos and push (classic: repo scope; fine-grained: Administration + Contents write). Starts with ghp_ or github_pat_.",
};

function TokenCard({ k, t, onSaved }: { k: string; t: Any; onSaved: (s: Any) => void }) {
  const [v, setV] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const toast = useToast();
  const save = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true); setErr(null);
    try {
      const s = await postJSON("/api/settings/token", { name: k, value: v });
      setV(""); onSaved(s); toast(`${LABEL[k]} saved. New sessions use it.`);
    } catch (x) { setErr(String((x as Error).message)); } finally { setBusy(false); }
  };
  return (
    <form className="card f" onSubmit={save} autoComplete="off">
      <div className="head"><b>{LABEL[k] || k}</b>
        <span className={t.set ? "ok small" : "field-err"}>{t.set ? `✓ set · changed ${new Date(t.changed * 1000).toLocaleString()}` : "not set"}</span></div>
      <div className="small mut">{t.what}</div>
      <label>{t.set ? "Replace it" : "Set it"}
        <input className="input" type="password" value={v} onChange={(e) => setV(e.target.value)} autoCapitalize="off" autoCorrect="off" spellCheck={false}
          autoComplete="new-password" placeholder={k === "claude" ? "sk-ant-…" : "ghp_… or github_pat_…"} />
        <span className="hint">{HELP[k]} Saved to {t.file}; never shown again.</span>
        {err && <span className="field-err">{err}</span>}</label>
      <button className="btn" type="submit" disabled={busy || !v.trim()}>{busy ? "Saving…" : "Save"}</button>
    </form>
  );
}

export default function Settings() {
  const api = useApi<Any>("/api/settings");
  const [s, setS] = useState<Any | null>(null);
  const data = s || api.data;
  return (
    <main className="page narrow">
      <div className="head"><div className="l"><Link to="/" className="icon-btn" aria-label="All runs">‹</Link><h1>Settings</h1></div></div>
      <div className="small mut" style={{ marginBottom: 12 }}>Tokens are stored on this Mac and are write-only here: the control room never shows them back.
        On your home Wi-Fi they travel unencrypted; over Tailscale they are encrypted.</div>
      {!data ? <div className="skel" style={{ height: 200 }} /> :
        <div className="f">{Object.entries(data.tokens).map(([k, t]) => <TokenCard key={k} k={k} t={t} onSaved={setS} />)}</div>}
    </main>
  );
}
