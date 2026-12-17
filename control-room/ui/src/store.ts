import { useEffect, useSyncExternalStore } from "react";
import { Any } from "./api";

/* Live data for v2 screens: one store per scope (home, run:<name>), fed by the server's event
 * stream (snapshot, then RFC 7386 merge patches). Stores are kept in a small LRU so Back is
 * instant, the last snapshot is saved in IndexedDB for a fast first paint, and streams close
 * while the page is hidden and resume (from the last event id) when it is shown again. */

export function mergePatch(doc: Any, patch: Any): Any {
  if (patch === null || typeof patch !== "object" || Array.isArray(patch)) return patch;
  const out: Any = doc && typeof doc === "object" && !Array.isArray(doc) ? { ...doc } : {};
  for (const [k, v] of Object.entries(patch)) {
    if (v === null) delete out[k];
    else out[k] = mergePatch(out[k], v);
  }
  return out;
}

// ---- IndexedDB: the last snapshot per scope --------------------------------------------------
const DB = "ceres-control-room";
function idb(): Promise<IDBDatabase | null> {
  return new Promise((resolve) => {
    try {
      const r = indexedDB.open(DB, 1);
      r.onupgradeneeded = () => r.result.createObjectStore("snap");
      r.onsuccess = () => resolve(r.result);
      r.onerror = () => resolve(null);
    } catch { resolve(null); }
  });
}
async function idbGet(key: string): Promise<Any | null> {
  const db = await idb();
  if (!db) return null;
  return new Promise((resolve) => {
    try {
      const q = db.transaction("snap").objectStore("snap").get(key);
      q.onsuccess = () => resolve(q.result ?? null);
      q.onerror = () => resolve(null);
    } catch { resolve(null); }
  });
}
async function idbPut(key: string, val: Any): Promise<void> {
  const db = await idb();
  try { db?.transaction("snap", "readwrite").objectStore("snap").put(val, key); } catch { /* ignore */ }
}

// ---- stores --------------------------------------------------------------------------------
export class Store {
  data: Any | null = null;
  stale = true;           // shown from IndexedDB until the stream's snapshot arrives
  error: string | null = null;
  private listeners = new Set<() => void>();
  private es: EventSource | null = null;
  private last: string | null = null;
  private saveTimer: number | null = null;
  readonly scope: string;

  constructor(scope: string) {
    this.scope = scope;
    idbGet(scope).then((d) => { if (d && !this.data) { this.data = d; this.emit(); } });
  }
  subscribe = (l: () => void) => {
    this.listeners.add(l);
    if (this.listeners.size === 1) this.open();
    return () => { this.listeners.delete(l); if (!this.listeners.size) this.close(); };
  };
  get = () => this.data;
  private emit() {
    this.listeners.forEach((l) => l());
    if (this.saveTimer) clearTimeout(this.saveTimer);
    this.saveTimer = window.setTimeout(() => this.data && idbPut(this.scope, this.data), 1500);
  }
  set(d: Any) { this.data = d; this.emit(); }
  open() {
    if (this.es || document.hidden) return;
    const url = `/api/v2/stream?scope=${encodeURIComponent(this.scope)}${this.last ? `&last=${encodeURIComponent(this.last)}` : ""}`;
    const es = new EventSource(url);
    this.es = es;
    es.addEventListener("snapshot", (e) => { this.last = (e as MessageEvent).lastEventId || this.last; this.data = JSON.parse((e as MessageEvent).data); this.stale = false; this.error = null; this.emit(); });
    es.addEventListener("patch", (e) => { this.last = (e as MessageEvent).lastEventId || this.last; this.data = mergePatch(this.data, JSON.parse((e as MessageEvent).data)); this.emit(); });
    es.onerror = () => { this.error = "reconnecting"; };
  }
  close() { this.es?.close(); this.es = null; }
  reopen() { this.close(); if (this.listeners.size) this.open(); }
}

const LRU = 10;
const stores = new Map<string, Store>();
export function store(scope: string): Store {
  let s = stores.get(scope);
  if (s) { stores.delete(scope); stores.set(scope, s); return s; }
  s = new Store(scope);
  stores.set(scope, s);
  if (stores.size > LRU) {
    const [old, st] = stores.entries().next().value as [string, Store];
    st.close();
    stores.delete(old);
  }
  return s;
}

if (typeof document !== "undefined") {
  document.addEventListener("visibilitychange", () => {
    stores.forEach((s) => (document.hidden ? s.close() : s.reopen()));
  });
}

export function useStore(scope: string | null): Any | null {
  const s = scope ? store(scope) : null;
  return useSyncExternalStore(s ? s.subscribe : noopSub, s ? s.get : nullGet);
}
const noopSub = () => () => {};
const nullGet = () => null;

/** Run model for a run page; `patchLocal` applies an optimistic change (rolled back by the next snapshot). */
export function useRun(name: string) {
  const data = useStore(`run:${name}`);
  return { data, patchLocal: (p: Any) => store(`run:${name}`).set(mergePatch(store(`run:${name}`).data, p)) };
}

/** "(1) needs you" in the tab title and an amber favicon while a question waits. */
export function useTitleAlert(waiting: number) {
  useEffect(() => {
    document.title = waiting ? `(${waiting}) needs you · Ceres` : "Ceres control room";
    const link = document.querySelector('link[rel="icon"]');
    const color = waiting ? "%23FBBF24" : "%23A78BFA";
    link?.setAttribute("href", `data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='8' fill='${color}'/%3E%3C/svg%3E`);
  }, [waiting]);
}
