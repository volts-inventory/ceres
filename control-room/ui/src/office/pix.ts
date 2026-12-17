import { OUTLINE, PAL } from "./palette";

// A sprite: rows of palette characters ("." transparent). compile() turns it into a canvas once.
export type Art = string[];
const cache = new Map<string, HTMLCanvasElement>();

function hexToRgb(h: string): [number, number, number] {
  const n = parseInt(h.slice(1), 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}

/** Compile rows to a canvas. `map` overrides colours per character (a character's skin, hair, shirt...).
 * `outline` adds a 1-px coloured outline (the darkest shade of the touching colour) around the shape. */
export function compile(key: string, rows: Art, map: Record<string, string> = {}, outline = false, flip = false): HTMLCanvasElement {
  const hit = cache.get(key);
  if (hit) return hit;
  const h = rows.length, w = Math.max(...rows.map((r) => r.length));
  const grid: (string | null)[][] = rows.map((r) => Array.from({ length: w }, (_, i) => (r[i] && r[i] !== "." && r[i] !== " " ? r[i] : null)));
  if (flip) grid.forEach((r) => r.reverse());
  const col = (ch: string) => map[ch] || PAL[ch] || "#ff00ff";
  const out: (string | null)[][] = grid.map((r) => r.map((ch) => (ch ? col(ch) : null)));
  if (outline) {
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      if (grid[y][x]) continue;
      const nb = [grid[y - 1]?.[x], grid[y + 1]?.[x], grid[y]?.[x - 1], grid[y]?.[x + 1]].find(Boolean);
      if (nb) out[y][x] = map[`outline:${nb}`] || col(OUTLINE[nb] || "K");
    }
  }
  const c = document.createElement("canvas");
  c.width = w; c.height = h;
  const ctx = c.getContext("2d")!;
  const img = ctx.createImageData(w, h);
  out.forEach((r, y) => r.forEach((hex, x) => {
    if (!hex) return;
    const [R, G, B] = hexToRgb(hex);
    const i = (y * w + x) * 4;
    img.data[i] = R; img.data[i + 1] = G; img.data[i + 2] = B; img.data[i + 3] = 255;
  }));
  ctx.putImageData(img, 0, 0);
  cache.set(key, c);
  return c;
}

/** Overlay art layers (later layers win where they aren't transparent). */
export function stack(...layers: (Art | undefined)[]): Art {
  const ls = layers.filter(Boolean) as Art[];
  const h = Math.max(...ls.map((l) => l.length));
  const w = Math.max(...ls.flatMap((l) => l.map((r) => r.length)));
  const out: string[][] = Array.from({ length: h }, () => Array(w).fill("."));
  for (const l of ls) l.forEach((r, y) => [...r].forEach((ch, x) => { if (ch !== "." && ch !== " ") out[y][x] = ch; }));
  return out.map((r) => r.join(""));
}

/** Shift art down by n rows (keeps the height). */
export function shift(a: Art, n: number): Art {
  if (n === 0) return a;
  const w = a[0].length, blank = ".".repeat(w);
  return n > 0 ? [...Array(n).fill(blank), ...a.slice(0, a.length - n)] : [...a.slice(-n), ...Array(-n).fill(blank)];
}
