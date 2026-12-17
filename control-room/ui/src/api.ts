import { useCallback, useEffect, useRef, useState } from "react";

/* eslint-disable @typescript-eslint/no-explicit-any */
export type Any = any;

export async function getJSON<T = Any>(url: string): Promise<T> {
  const r = await fetch(url, { cache: "no-store" });
  const data = await r.json().catch(() => ({ error: `HTTP ${r.status}` }));
  if (!r.ok) throw new Error(data?.error || `HTTP ${r.status}`);
  return data as T;
}

export async function postJSON<T = Any>(url: string, body: unknown, key?: string): Promise<T> {
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  if (key) headers["Idempotency-Key"] = key;
  const r = await fetch(url, { method: "POST", headers, body: JSON.stringify(body) });
  const data = await r.json().catch(() => ({ error: `HTTP ${r.status}` }));
  if (!r.ok) throw new Error(data?.error || `HTTP ${r.status}`);
  return data as T;
}

/** The width of an element, kept current. Returns a callback ref, so it follows the element even when it is replaced. */
export function useWidth<T extends HTMLElement>(): [(el: T | null) => void, number] {
  const [w, setW] = useState(0);
  const ro = useRef<ResizeObserver | null>(null);
  const ref = useCallback((el: T | null) => {
    ro.current?.disconnect();
    if (!el) return;
    setW(el.clientWidth);
    ro.current = new ResizeObserver(() => setW(el.clientWidth));
    ro.current.observe(el);
  }, []);
  return [ref, w];
}

export function elapsed(sec: number): string {
  if (!isFinite(sec) || sec < 0) return "—";
  const s = Math.floor(sec), h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), r = s % 60;
  return h ? `${h}:${String(m).padStart(2, "0")}:${String(r).padStart(2, "0")}` : `${m}:${String(r).padStart(2, "0")}`;
}

/** Fetch a URL (refetched every `pollMs` if given). Live screens use store.ts instead. */
// The last answer per URL, so a screen you come Back to renders at once (and keeps its scroll).
const memo = new Map<string, unknown>();

export function useApi<T = Any>(url: string | null, _scope: string | null = null, pollMs = 0) {
  const [data, setData] = useState<T | null>(url ? (memo.get(url) as T) ?? null : null);
  const [error, setError] = useState<string | null>(null);
  const urlRef = useRef(url);
  urlRef.current = url;
  const load = useCallback(() => {
    if (!urlRef.current) return;
    const u = urlRef.current;
    getJSON<T>(u).then((d) => { memo.set(u, d); if (urlRef.current === u) { setData(d); setError(null); } })
      .catch((e) => { if (urlRef.current === u) setError(String(e.message || e)); });
  }, []);
  useEffect(() => { setData(url ? (memo.get(url) as T) ?? null : null); load(); }, [url, load]);
  useEffect(() => {
    if (!pollMs) return;
    const t = setInterval(load, pollMs);
    return () => clearInterval(t);
  }, [pollMs, load]);
  return { data, error, reload: load };
}

/** The current time in seconds, updated every `ms`. */
export function useNow(ms = 1000): number {
  const [now, setNow] = useState(Date.now() / 1000);
  useEffect(() => {
    const t = setInterval(() => setNow(Date.now() / 1000), ms);
    return () => clearInterval(t);
  }, [ms]);
  return now;
}

export const money = (x: number | null | undefined, d = 2) => (x == null ? "—" : `$${x.toFixed(d)}`);
export const mins = (s: number | null | undefined) => (s == null ? "—" : s < 60 ? `${Math.round(s)} s` : `${(s / 60).toFixed(s < 600 ? 1 : 0)} min`);
export const clock = (t: number | null | undefined) =>
  t ? new Date(t * 1000).toLocaleString(undefined, { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" }) : "—";
export const hhmm = (t: number | null | undefined) =>
  t ? new Date(t * 1000).toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit", hour12: false }) : "—";
export function shortModel(m: string | null | undefined): string {
  if (!m) return "—";
  const r = /claude-([a-z]+)-(\d+)-(\d+)/.exec(m);
  return r ? r[1] : m;
}
export const enc = encodeURIComponent;
