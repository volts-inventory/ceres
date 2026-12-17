import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Any, enc, money, useApi, useWidth } from "../api";
import { ErrorState, Outcome, Skeleton } from "../components/bits";
import { C, LINE_COLORS } from "../theme";

const KEY = "metro-runs";
function saved(): string[] | null {
  try { const v = localStorage.getItem(KEY); return v ? JSON.parse(v) : null; } catch { return null; }
}

/** Runs as metro lines: each station is a stage reached, at minutes after the approval. */
export default function Compare() {
  const [pick, setPick] = useState<string[] | null>(saved());
  const { data, error, reload } = useApi<Any>(`/api/metro${pick && pick.length ? `?runs=${enc(pick.join(","))}` : ""}`, "*");
  useEffect(() => {
    try { if (pick) localStorage.setItem(KEY, JSON.stringify(pick)); else localStorage.removeItem(KEY); } catch { /* ignore */ }
  }, [pick]);
  const lines: Any[] = data?.lines || [];
  const shown: string[] = lines.map((l) => l.run);
  const toggle = (run: string) => {
    const cur = pick && pick.length ? pick : shown;
    setPick(cur.includes(run) ? cur.filter((r) => r !== run) : [...cur, run].slice(-6));
  };

  return (
    <main className="page">
      <div className="head">
        <div><h1>Compare runs</h1><div className="s13 mut">Each line is a run; each station a stage it reached, at minutes after your approval (0′).</div></div>
      </div>
      <div className="legend">
        <span><svg width="12" height="12"><circle cx="6" cy="6" r="4" fill={C.bg} stroke={C.fg} strokeWidth="2" /></svg> stage</span>
        <span><svg width="12" height="12"><circle cx="6" cy="6" r="4" fill={C.warnBg} stroke={C.warn} strokeWidth="2" /></svg> fix round</span>
        <span><b style={{ color: C.danger }}>✕</b> merge refused</span>
        <span>line end: minutes · cost</span>
      </div>
      <MetroMap data={data} error={error} reload={reload} />
      <div className="learn-grid">
      {data && lines.length > 0 && (
        <section className="card" style={{ padding: 0 }}>
          <div className="scroll-x">
            <table className="t">
              <thead><tr><th>Run</th><th>Outcome</th><th>Minutes</th><th>Spent</th><th>Sessions</th><th>Practice</th><th>Fix rounds</th></tr></thead>
              <tbody>
                {lines.map((l, i) => (
                  <tr key={l.run}>
                    <td><Link to={`/runs/${enc(l.run)}`} style={{ fontWeight: 600, color: LINE_COLORS[i % LINE_COLORS.length] }}>{l.run}</Link></td>
                    <td><Outcome o={l.outcome} /></td>
                    <td className="num">{l.minutes != null ? Math.round(l.minutes) : "—"}</td>
                    <td className="num">{money(l.cost)}</td>
                    <td className="num">{l.sessions}</td>
                    <td className="num">{l.practice ? `v${l.practice}` : "—"}</td>
                    <td className="num">{l.fixes ?? "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
      {data && (
        <section className="card">
          <div className="label">Runs on the map · {data.chosen_by === "picked" ? "your pick" : `by default, ${data.chosen_by}`}</div>
          <div className="small mut" style={{ marginBottom: 10 }}>Highlighted runs are on the map; tap a grey one to add it, a highlighted one to remove it (up to 6). Minutes count from your approval, to the end of the run's last session before close-out.</div>
          <div className="chips">
            {data.available.map((a: Any) => (
              <button key={a.run} className={`chip ${shown.includes(a.run) ? "sel" : "off"}`} aria-pressed={shown.includes(a.run)} onClick={() => toggle(a.run)}>{a.run}</button>
            ))}
            <button className="btn secondary sm" onClick={() => setPick(null)}>Reset</button>
          </div>
        </section>
      )}
      </div>
    </main>
  );
}

/** The metro map itself (used by Compare and by Home on wide screens). */
export function MetroMap({ data, error, reload }: { data: Any; error?: string | null; reload?: () => void }) {
  const [wrap, width] = useWidth<HTMLDivElement>();
  const lines: Any[] = data?.lines || [];
  const phone = width > 0 && width < 640;
  const W = Math.max(320, width || 900);
  const X0 = phone ? 14 : 140, X1 = W - (phone ? 70 : 150), ROW = phone ? 104 : 112, TOP = phone ? 70 : 66;
  const max = Math.ceil(Math.max(20, ...lines.map((l) => l.minutes || 0)) / 20) * 20;
  const px = (m: number) => X0 + ((X1 - X0) * m) / max;
  const H = TOP + Math.max(1, lines.length) * ROW;
  const nTicks = phone ? 4 : 7, step = Math.max(10, Math.ceil(max / nTicks / 10) * 10);
  const ticks: number[] = [];
  for (let m = 0; m <= max; m += step) ticks.push(m);

  return (
    <section className="card" ref={wrap} style={{ padding: phone ? "10px 0" : 16 }}>
        {error ? <ErrorState error={error} retry={reload} /> : !data ? <Skeleton h={360} /> : (
          <svg className="metro" viewBox={`0 0 ${W} ${H}`} width={W} height={H} role="img" aria-label="Runs compared as metro lines">
            {ticks.map((m) => (
              <g key={m}>
                <line x1={px(m)} x2={px(m)} y1={TOP - 46} y2={H - 22} stroke={C.line} />
                <text x={px(m)} y={H - 6} fontSize="11" fill={C.mut} textAnchor="middle" className="mono">{m}′</text>
              </g>
            ))}
            {lines.map((l, i) => {
              const y = TOP + i * ROW + (phone ? 26 : 22), color = LINE_COLORS[i % LINE_COLORS.length];
              const st: Any[] = l.stations || [];
              let lastX = -999;
              return (
                <g key={l.run}>
                  <Link to={`/runs/${enc(l.run)}`}>
                    <text x={phone ? X0 : 0} y={phone ? y - 40 : y - 4} fontSize="15" fontWeight="700" fill={color}>{l.run}
                      <tspan fontSize="11" fontWeight="400" fill={C.mut}>{phone ? `  practice v${l.practice ?? "?"}${l.live ? " · live" : ""}` : ""}</tspan></text>
                    {!phone && <text x={0} y={y + 13} fontSize="11" fill={C.mut}>{l.practice ? `practice v${l.practice}` : ""}{l.live ? " · live" : ""}</text>}
                  </Link>
                  {l.minutes != null && <rect x={X0} y={y - 4} width={Math.max(2, px(l.minutes) - X0)} height={8} rx={4} fill={color} opacity={l.live ? 0.7 : 1} />}
                  {st.map((s, j) => {
                    const cx = px(s.minute), end = j === st.length - 1;
                    const show = s.label !== "approved" && s.label !== "start" && cx - lastX >= (phone ? 30 : 26);
                    if (show) lastX = cx;
                    const lc = s.kind === "fix" ? C.warn : s.kind === "refused" ? C.danger : C.fg2;
                    return (
                      <g key={j}>
                        <title>{`${s.label} · ${s.minute}′${s.session ? ` · ${s.session}` : ""}`}</title>
                        {s.kind === "refused"
                          ? <text x={cx} y={y + 6} fontSize="17" fontWeight="700" fill={C.danger} textAnchor="middle">✕</text>
                          : <circle cx={cx} cy={y} r={end ? 8 : 6} fill={s.kind === "fix" ? C.warnBg : C.bg} stroke={s.kind === "fix" ? C.warn : end ? color : C.fg} strokeWidth={2.5} />}
                        {show && <text x={cx + 2} y={y - 12} fontSize={phone ? 10 : 11} fill={lc} transform={`rotate(-40 ${cx + 2} ${y - 12})`}>{s.label}</text>}
                      </g>
                    );
                  })}
                  {l.minutes != null ? (
                    <text x={px(l.minutes) + 12} y={y + 4} fontSize={phone ? 11 : 13} fill={C.fg} className="mono">
                      {Math.round(l.minutes)}′{phone ? <tspan x={px(l.minutes) + 12} dy="14">{money(l.cost, 0)}</tspan> : ` · ${money(l.cost)}`}
                    </text>
                  ) : <text x={X0} y={y + 4} fontSize="12" fill={C.mut}>no stages yet</text>}
                </g>
              );
            })}
          </svg>
        )}
    </section>
  );
}
