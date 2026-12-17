// The one place the colours live. applyTheme() writes them as CSS variables (styles.css uses only
// var(--…)); SVG drawings read the same values from C.
export const C = {
  bg: "#0D0B14", card: "#15121F", raised: "#1C1829", line: "#2A2438", line2: "#3A3350",
  accent: "#A78BFA", accentDark: "#7C3AED", onAccent: "#120E1F", accentBg: "#251C3D", accentLine: "#4C3A7A",
  live: "#67E8F9", liveGlow: "rgba(103,232,249,.45)", liveBg: "#0F2A33", liveLine: "#1F5563",
  warn: "#FBBF24", warnBg: "#2E2410", warnLine: "#5C4714",
  done: "#8B85A8", doneBg: "#1A1726", doneLine: "#3A3552",
  danger: "#FB7185", dangerBg: "#331520", dangerLine: "#6B2A3A",
  fg: "#ECEAF3", fg2: "#CFCBDD", mut: "#A49FB6", dim: "#6F6888",
  job: "#94A3B8", wait: "#2A5560",
  opus: "#F0ABFC", sonnet: "#93C5FD", haiku: "#BEF264",
};

// Model families on the org map's beads (not a role colour).
export const FAMILY: Record<string, string> = { opus: C.opus, sonnet: C.sonnet, haiku: C.haiku, job: C.job, other: C.mut };

// Metro lines: distinct hues that read on violet, in a stable order.
export const LINE_COLORS = ["#67E8F9", "#A78BFA", "#FBBF24", "#F472B6", "#86EFAC", "#93C5FD"];

export function applyTheme() {
  const root = document.documentElement.style;
  for (const [k, v] of Object.entries(C)) root.setProperty(`--${k.replace(/[A-Z]/g, (m) => "-" + m.toLowerCase())}`, v);
  const meta = document.querySelector('meta[name="theme-color"]');
  if (meta) meta.setAttribute("content", C.bg);
}
