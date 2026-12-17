import { createContext, ReactNode, useCallback, useContext, useState } from "react";
import { Link } from "react-router-dom";

const STATE_WORDS: Record<string, string> = {
  running: "running", ended: "ended", waiting: "needs you", paused: "paused (plan limit)",
  "no-launcher": "no launcher", finished: "finished", refused: "refused", "waiting-limit": "paused (plan limit)",
};

export function Pill({ state, text }: { state: string | null | undefined; text?: string }) {
  const s = state || "plain";
  return <span className={`pill ${s.replace(/\s+/g, "-")}`}>{s === "running" && <span className="dot beat" />}{text || STATE_WORDS[s] || s}</span>;
}

const OUTCOME: Record<string, [string, string]> = {
  running: ["running", "running"], accepted: ["accepted", "kept"], "not accepted": ["not accepted", "restored"],
  stopped: ["stopped", "waiting"], ended: ["ended", "ended"],
};
/** The run's outcome as its records say: running, accepted, not accepted, stopped, ended. */
export function Outcome({ o }: { o: string }) {
  const [text, cls] = OUTCOME[o] || [o, "plain"];
  return <span className={`pill ${cls}`}>{o === "running" && <span className="dot beat" />}{text}</span>;
}

/** Long text cut to `n` characters, with "show more". */
export function Clip({ text, n = 1500, className }: { text: string; n?: number; className?: string }) {
  const [all, setAll] = useState(false);
  const long = text.length > n;
  return (
    <>
      <pre className={className}>{all || !long ? text : text.slice(0, n) + "…"}</pre>
      {long && <button className="link-btn" onClick={() => setAll(!all)}>{all ? "show less" : `show more (${(text.length / 1000).toFixed(1)}k chars)`}</button>}
    </>
  );
}

/** Loading skeleton, or the error with a way on. */
export function Loading({ error, rows = 3 }: { error?: string | null; rows?: number }) {
  if (error) return <main className="page"><ErrorState error={error} /></main>;
  return (
    <main className="page" aria-busy="true">
      <div className="skel" style={{ height: 34, width: "45%" }} />
      {Array.from({ length: rows }, (_, i) => <div key={i} className="skel" style={{ height: i === 0 ? 220 : 110 }} />)}
    </main>
  );
}

export function Skeleton({ h = 120 }: { h?: number }) {
  return <div className="skel" style={{ height: h }} aria-busy="true" />;
}

export function ErrorState({ error, retry }: { error: string; retry?: () => void }) {
  return (
    <div className="card empty">
      <div className="err">Couldn't load this: {error}</div>
      <div style={{ display: "flex", gap: 10, flexWrap: "wrap", justifyContent: "center" }}>
        {retry ? <button className="btn secondary" onClick={retry}>Try again</button> : <button className="btn secondary" onClick={() => location.reload()}>Reload</button>}
        <Link className="btn secondary" to="/">All runs</Link>
      </div>
    </div>
  );
}

export function Empty({ children, action }: { children: ReactNode; action?: ReactNode }) {
  return <div className="empty"><div>{children}</div>{action}</div>;
}

// ---- toasts ---------------------------------------------------------------------
type Toast = { id: number; text: string; bad?: boolean };
const ToastCtx = createContext<(text: string, bad?: boolean) => void>(() => {});
export const useToast = () => useContext(ToastCtx);

export function ToastProvider({ children }: { children: ReactNode }) {
  const [items, setItems] = useState<Toast[]>([]);
  const push = useCallback((text: string, bad = false) => {
    const id = Date.now() + Math.random();
    setItems((xs) => [...xs, { id, text, bad }]);
    setTimeout(() => setItems((xs) => xs.filter((x) => x.id !== id)), bad ? 8000 : 5000);
  }, []);
  return (
    <ToastCtx.Provider value={push}>
      {children}
      <div className="toasts" role="status" aria-live="polite">
        {items.map((t) => (
          <div key={t.id} className={`toast ${t.bad ? "bad" : ""}`}>
            <span>{t.text}</span>
            <button className="link-btn" onClick={() => setItems((xs) => xs.filter((x) => x.id !== t.id))}>OK</button>
          </div>
        ))}
      </div>
    </ToastCtx.Provider>
  );
}
