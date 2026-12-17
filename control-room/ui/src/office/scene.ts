import { compile, type Art } from "./pix";
import { BRICK, CLOCK, DOOR, FLOOR, LAMP, RUG, SKIRTING, SKYLINE, WINDOW } from "./tiles";
import * as O from "./objects";
import { characterFrames, type Frames } from "./sprites";

/* The office map: a 16-px tile grid (20×12 landscape, 11×18 portrait), desks placed by role group
 * (a data table), furniture, a walk graph (BFS on free tiles), and the draw pass (depth-sorted by y). */

export type Pt = [number, number];
type Rect = [number, number, number, number];
export type Map = {
  cols: number; rows: number; wallRows: number;
  desks: Record<string, Pt[]>;            // group -> desk tiles (left tile of a 2-tile desk)
  rig: Pt; printer: Pt; shelf: Pt; cooler: Pt; door: Pt; windows: Pt[]; neon: Pt; clock: Pt; board: Pt; bike: Pt;
  lamps: number[]; office: Rect; rug: Rect;
  sofa: Pt; table: Pt; counter: Pt; fridge: Pt; pong: Pt; arcade: Pt; beanbags: Pt[];
  plants: { kind: "monstera" | "cactus"; at: Pt }[]; pothos: Pt[];
  lounge: Pt[]; pongSpots: [Pt, Pt]; coffeeSpot: Pt; party: Pt[]; dog: Pt[]; dogBed: Pt;
};

export const LAND: Map = {
  cols: 20, rows: 12, wallRows: 3,
  desks: {
    spec: [[1, 4], [3, 4], [1, 7], [3, 7]], build: [[6, 4], [8, 4], [6, 7], [8, 7]],
    checks: [[11, 4], [13, 4], [11, 7], [13, 7]], corner: [[16, 4], [18, 4]], ship: [[16, 7], [18, 7]],
    learn: [[1, 10], [3, 10]], hot: [[6, 10]],
  },
  rig: [241, 104], printer: [242, 70], shelf: [82, 144], cooler: [276, 38], door: [6, 16], windows: [[40, 6], [214, 6]], neon: [104, 14],
  clock: [292, 12], board: [176, 8], bike: [256, 30], lamps: [72, 136, 200, 264], office: [252, 56, 68, 44], rug: [152, 156, 72, 36],
  sofa: [158, 154], table: [176, 172], counter: [272, 172], fridge: [304, 140], pong: [226, 140], arcade: [134, 140], beanbags: [[232, 170], [250, 176]],
  plants: [{ kind: "monstera", at: [0, 36] }, { kind: "monstera", at: [292, 100] }, { kind: "cactus", at: [196, 40] }], pothos: [[120, 0], [180, 0]],
  lounge: [[168, 168], [184, 168], [200, 168], [142, 168], [240, 168], [258, 176], [284, 168], [196, 186]],
  pongSpots: [[222, 152], [268, 152]], coffeeSpot: [284, 168],
  party: [[150, 160], [166, 164], [182, 162], [198, 164], [214, 160], [230, 164], [246, 162], [262, 164], [158, 180], [174, 184], [190, 182], [206, 184], [222, 180], [238, 184], [254, 182], [270, 184], [140, 182]],
  dog: [[100, 104], [180, 104], [196, 180], [120, 176]], dogBed: [176, 182],
};
export const PORT: Map = {
  cols: 11, rows: 18, wallRows: 3,
  desks: {
    spec: [[1, 4], [3, 4], [6, 4], [8, 4]], corner: [[1, 7], [3, 7]], build: [[6, 7], [8, 7]],
    checks: [[1, 10], [3, 10], [6, 10], [8, 10]], ship: [[1, 13], [3, 13]], learn: [[6, 13], [8, 13]], hot: [],
  },
  rig: [161, 152], printer: [161, 116], shelf: [148, 14], cooler: [10, 30], door: [2, 16], windows: [[30, 6], [100, 6]], neon: [64, 40],
  clock: [76, 14], board: [0, 0], bike: [120, 30], lamps: [40, 88, 136], office: [8, 104, 72, 44], rug: [24, 252, 72, 32],
  sofa: [6, 250], table: [24, 268], counter: [120, 270], fridge: [160, 248], pong: [62, 240], arcade: [104, 240], beanbags: [[70, 268], [86, 274]],
  plants: [{ kind: "monstera", at: [158, 196] }, { kind: "cactus", at: [168, 40] }], pothos: [[64, 0]],
  lounge: [[16, 266], [32, 266], [48, 266], [60, 252], [104, 252], [136, 266], [80, 282], [56, 280]],
  pongSpots: [[58, 252], [104, 252]], coffeeSpot: [136, 266],
  party: [[16, 262], [30, 266], [44, 262], [58, 266], [72, 262], [86, 266], [100, 262], [114, 266], [128, 262], [142, 266], [24, 280], [40, 284], [56, 280], [72, 284], [88, 280], [104, 284], [120, 280]],
  dog: [[40, 208], [140, 208], [60, 280], [20, 236]], dogBed: [44, 276],
};

// ---- desks for the roles a run actually has ------------------------------------------------------
/** Desk columns of an extra row below the lounge (the "annex"), per layout. */
const ANNEX_X: Record<number, number[]> = { 20: [1, 3, 6, 8, 11, 13, 16, 18], 11: [1, 3, 6, 8] };
/** Place each role's desk: its group's slot, else a free hot desk, else an annex desk. The map grows by
 * one desk row (3 tiles, plus a margin row) per row of annex desks the run needs, so no two roles ever share a desk. */
export function placeDesks(base: Map, desks: { role: string; group: string; slot: number }[]): { M: Map; tiles: Record<string, Pt> } {
  const taken = new Set<string>();
  const want: [string, Pt | null][] = desks.map((d) => {
    if (d.group === "rig") return [d.role, [Math.floor(base.rig[0] / 16), Math.floor(base.rig[1] / 16)]];
    const t = base.desks[d.group]?.[d.slot];
    if (t && !taken.has(`${t}`)) { taken.add(`${t}`); return [d.role, t]; }
    return [d.role, null];
  });
  const free = (base.desks.hot || []).filter((t) => !taken.has(`${t}`));
  const over = want.filter(([, t]) => !t).length;
  const xs = ANNEX_X[base.cols] || ANNEX_X[11];
  const nRows = Math.ceil(Math.max(0, over - free.length) / xs.length);
  const annex: Pt[] = [];
  for (let r = 0; r < nRows; r++) for (const x of xs) annex.push([x, base.rows + 1 + r * 3]);
  const pool = [...free, ...annex];
  const tiles: Record<string, Pt> = {};
  for (const [role, t] of want) tiles[role] = t || pool.shift()!;
  const M = nRows ? { ...base, rows: base.rows + nRows * 3 + 1, desks: { ...base.desks, annex } } : base;
  return { M, tiles };
}

// ---- the walk graph: BFS over free floor tiles ---------------------------------------------
export function grid(M: Map): boolean[][] {
  const g = Array.from({ length: M.rows }, (_, y) => Array.from({ length: M.cols }, () => y >= M.wallRows));
  const block = (x: number, y: number, w: number, h: number) => {   // block the tiles a pixel rect stands on
    for (let ty = Math.floor(y / 16); ty <= Math.floor((y + h - 1) / 16); ty++)
      for (let tx = Math.floor(x / 16); tx <= Math.floor((x + w - 1) / 16); tx++) if (g[ty]?.[tx] !== undefined) g[ty][tx] = false;
  };
  for (const spots of Object.values(M.desks)) for (const [tx, ty] of spots) { g[ty][tx] = false; g[ty][tx + 1] = false; }
  block(M.rig[0], M.rig[1] + 10, 14, 8); block(M.printer[0], M.printer[1] + 4, 13, 4); block(M.shelf[0], M.shelf[1] + 10, 22, 6);
  block(M.counter[0], M.counter[1] + 2, 40, 6); block(M.fridge[0], M.fridge[1] + 20, 14, 8); block(M.pong[0] + 4, M.pong[1] + 2, 30, 6);
  block(M.arcade[0], M.arcade[1] + 16, 15, 6);
  return g;
}
const paths = new Map<string, Pt[]>();
export function path(M: Map, g: boolean[][], a: Pt, b: Pt): Pt[] {
  const key = `${M.cols}|${M.rows}|${a}|${b}`;
  const hit = paths.get(key);
  if (hit) return hit;
  const s: Pt = [Math.floor(a[0] / 16), Math.floor(a[1] / 16)], t: Pt = [Math.floor(b[0] / 16), Math.floor(b[1] / 16)];
  const prev = new Map<string, string>();
  const q: Pt[] = [s];
  prev.set(`${s}`, "");
  while (q.length) {
    const [x, y] = q.shift()!;
    if (x === t[0] && y === t[1]) break;
    for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const nx = x + dx, ny = y + dy;
      if (ny < 0 || nx < 0 || ny >= M.rows || nx >= M.cols || prev.has(`${nx},${ny}`)) continue;
      if (!g[ny][nx] && !(nx === t[0] && ny === t[1])) continue;
      prev.set(`${nx},${ny}`, `${x},${y}`);
      q.push([nx, ny]);
    }
  }
  const out: Pt[] = [b];
  let cur = prev.has(`${t}`) ? prev.get(`${t}`)! : "";
  while (cur) {
    const [x, y] = cur.split(",").map(Number);
    out.unshift([x * 16 + 8, y * 16 + 12]);
    cur = prev.get(cur)!;
  }
  out.unshift(a);
  paths.set(key, out);
  return out;
}

// ---- pixel text (3×5) for the neon sign, the whiteboard and the banner ---------------------------
const F: Record<string, string> = {
  A: "010101111101101", B: "110101110101110", C: "011100100100011", D: "110101101101110", E: "111100110100111", F: "111100110100100",
  G: "011100101101011", H: "101101111101101", I: "111010010010111", J: "001001001101010", K: "101101110101101", L: "100100100100111",
  M: "101111111101101", N: "110101101101101", O: "010101101101010", P: "110101110100100", Q: "010101101110011", R: "110101110101101",
  S: "011100010001110", T: "111010010010010", U: "101101101101111", V: "101101101101010", W: "101101111111101", X: "101101010101101",
  Y: "101101010010010", Z: "111001010100111", "0": "111101101101111", "1": "010110010010111", "2": "110001010100111", "3": "110001010001110",
  "4": "101101111001001", "5": "111100110001110", "6": "011100111101111", "7": "111001010010010", "8": "111101111101111", "9": "111101111001110",
  "?": "111001011000010", "!": "010010010000010", "/": "001001010100100", ".": "000000000000010", "@": "011100101100011", " ": "000000000000000",
  "+": "000010111010000", "-": "000000111000000", $: "011110010011110", "Ë": "101111110100111",
};
export function pixText(c: CanvasRenderingContext2D, s: string, x: number, y: number, col: string, k = 1) {
  c.fillStyle = col;
  let cx = x;
  for (const ch of s.toUpperCase()) {
    const g = F[ch] || F[" "];
    for (let i = 0; i < 15; i++) if (g[i] === "1") c.fillRect(cx + (i % 3) * k, y + Math.floor(i / 3) * k, k, k);
    cx += 4 * k;
  }
}
export const textWidth = (s: string, k = 1) => s.length * 4 * k - k;

// ---- drawing ---------------------------------------------------------------------------------
export type Actor = { role: string; model: string; x: number; y: number; frame: string; state: "working" | "done" | "idle"; failed: boolean; carry?: boolean };
export type DeskInfo = { role: string; tile: Pt; state: "working" | "done" | "idle"; failed: boolean; job?: boolean; jobFailed?: boolean };
export type SceneState = {
  f: number; reduced: boolean; desks: DeskInfo[]; actors: Actor[]; planes: { a: Pt; b: Pt; p: number }[];
  printing: boolean; celebrate: boolean; accepted: boolean; question: boolean; quiet: boolean; board: string; now: Date;
  pongPlay: boolean; coffee: boolean; dog: { x: number; y: number; sleep: boolean; frame: number };
};

const img = (key: string, art: Art, map: Record<string, string> = {}, outline = false, flip = false) => compile(key, art, map, outline, flip);
const SCREEN: Record<string, Record<string, string>> = { off: { "#": "#0a222c" }, dim: { "#": "#155e75" }, lit: { "#": "#5fd7ef" }, red: { "#": "#f2667f" } };
const charCache = new Map<string, Frames>();
export function framesOf(role: string, model: string): Frames {
  const k = `${role}|${model}`;
  let f = charCache.get(k);
  if (!f) { f = characterFrames(role, model); charCache.set(k, f); }
  return f;
}
function hash(s: string): number {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619);
  return h >>> 0;
}

export function draw(c: CanvasRenderingContext2D, M: Map, S: SceneState) {
  const W = M.cols * 16, H = M.rows * 16, f = S.f;
  c.imageSmoothingEnabled = false;
  // floor and wall tiles
  for (let ty = 0; ty < M.rows; ty++) for (let tx = 0; tx < M.cols; tx++) {
    if (ty < M.wallRows) c.drawImage(img(`brick${(tx * 7 + ty * 3) % 5 === 0 ? 1 : 0}`, BRICK[(tx * 7 + ty * 3) % 5 === 0 ? 1 : 0]), tx * 16, ty * 16);
    else c.drawImage(img("floor", FLOOR), tx * 16, ty * 16);
  }
  for (let tx = 0; tx < M.cols; tx++) c.drawImage(img("skirt", SKIRTING), tx * 16, M.wallRows * 16 - 3);
  const [rx, ry, rw, rh] = M.rug;
  c.save(); c.beginPath(); c.rect(rx, ry, rw, rh); c.clip();
  for (let y = ry; y < ry + rh; y += 16) for (let x = rx; x < rx + rw; x += 16) c.drawImage(img("rug", RUG), x, y);
  c.restore();
  c.fillStyle = "#937acf"; c.fillRect(rx, ry, rw, 1); c.fillRect(rx, ry + rh - 1, rw, 1);
  // wall decor: windows with a twinkling skyline, door, clock, neon, whiteboard, bike, string lights, lamps
  for (const [wx, wy] of M.windows) {
    c.drawImage(img("window", WINDOW), wx, wy);
    SKYLINE.forEach((bh, i) => {
      const x = wx + 2 + i * 2 - (i % 2), h = Math.min(28, bh);
      c.fillStyle = i % 3 ? "#1b1832" : "#231d3f"; c.fillRect(x, wy + 30 - h, 2, h);
      if (!S.reduced ? (f + i * 7) % 23 < 15 : i % 2) { c.fillStyle = (i + Math.floor(f / 30)) % 4 ? "#f2b13c" : "#fde68a"; c.fillRect(x, wy + 32 - h + ((i * 3) % 6), 1, 1); }
    });
    c.fillStyle = "#f3f0fb"; c.fillRect(wx + 8 + (Math.floor(f / 50) % 4), wy + 4, 1, 1); c.fillRect(wx + 25, wy + 7, 1, 1);
  }
  c.drawImage(img("door", DOOR, {}, true), M.door[0], M.door[1]);
  c.drawImage(img("clock", CLOCK), M.clock[0], M.clock[1]);
  const hr = (S.now.getHours() % 12 + S.now.getMinutes() / 60) / 12 * Math.PI * 2, mn = S.now.getMinutes() / 60 * Math.PI * 2;
  c.fillStyle = "#140e20";
  for (let r = 0; r < 4; r++) c.fillRect(Math.round(M.clock[0] + 6 + Math.sin(mn) * r), Math.round(M.clock[1] + 6 - Math.cos(mn) * r), 1, 1);
  for (let r = 0; r < 3; r++) c.fillRect(Math.round(M.clock[0] + 6 + Math.sin(hr) * r), Math.round(M.clock[1] + 6 - Math.cos(hr) * r), 1, 1);
  const neon = S.celebrate ? (S.accepted ? "SHIPPED" : "NOT SHIPPED") : "CERES";
  const room = M.board[0] > M.neon[0] ? M.board[0] - M.neon[0] - 4 : W - M.neon[0] - 4;   // the neon never runs under the whiteboard
  const k = M.cols >= 20 && textWidth(neon, 2) <= room ? 2 : 1;
  const nx = M.neon[0];
  const flick = !S.reduced && (f < 14 ? f % 3 === 1 : f % 97 === 0);
  if (!flick) {
    const col = S.celebrate && !S.accepted ? "#f2667f" : "#e45aa3";
    c.globalAlpha = 0.25; pixText(c, neon, nx - 1, M.neon[1] - 1, col, k); pixText(c, neon, nx + 1, M.neon[1] + 1, col, k); c.globalAlpha = 1;
    pixText(c, neon, nx, M.neon[1], S.celebrate && !S.accepted ? "#fecdd3" : "#fbc7e4", k);
  }
  if (M.board[1] > 0 || M.board[0] > 0) {
    c.drawImage(img("board", O.WHITEBOARD, {}, true), M.board[0], M.board[1]);
    pixText(c, S.board.slice(0, 8), M.board[0] + 4, M.board[1] + 5, "#6a4ea6");
    c.fillStyle = "#2a6f8a"; c.fillRect(M.board[0] + 4, M.board[1] + 13, 20, 1); c.fillRect(M.board[0] + 4, M.board[1] + 15, 14, 1);
  }
  c.drawImage(img("bike", O.BIKE, {}, false), M.bike[0], M.bike[1]);
  for (let x = 2; x < W; x += 7) {
    const on = S.reduced ? (x / 7) % 2 < 1 : (Math.floor(x / 7) + Math.floor(f / 6)) % 5 !== 0;
    c.fillStyle = "#3a2f5a"; c.fillRect(x, 2 + Math.round(Math.sin(x / 9) * 1.5), 7, 1);
    c.fillStyle = on ? ((x / 7) % 2 < 1 ? "#fde68a" : "#fbc7e4") : "#6a4ea6"; c.fillRect(x + 3, 3 + Math.round(Math.sin(x / 9) * 1.5), 1, 1);
  }
  for (const lx of M.lamps) {
    c.drawImage(img("lamp", LAMP), lx, -1);
    c.globalAlpha = 0.07; c.fillStyle = "#fde68a"; c.beginPath(); c.moveTo(lx + 1, 6); c.lineTo(lx + 7, 6); c.lineTo(lx + 22, 44); c.lineTo(lx - 14, 44); c.fill(); c.globalAlpha = 1;
  }
  for (const [px, py] of M.pothos) c.drawImage(img(`pothos${S.reduced ? 0 : Math.floor(f / 12) % 2}`, O.POTHOS[S.reduced ? 0 : Math.floor(f / 12) % 2], {}, true), px, py);
  // corner office glass
  const [ox, oy, ow, oh] = M.office;
  c.globalAlpha = 0.3; c.fillStyle = "#5fd7ef"; c.fillRect(ox, oy, ow, 1); c.fillRect(ox, oy, 1, oh); c.fillRect(ox, oy + oh, ow, 1); c.globalAlpha = 0.05; c.fillRect(ox, oy, ow, oh); c.globalAlpha = 1;

  // everything that stands on the floor, depth-sorted by its foot y
  const items: { y: number; draw: () => void }[] = [];
  const put = (y: number, d: () => void) => items.push({ y, draw: d });
  const obj = (key: string, art: Art, x: number, y: number, outline = true, map: Record<string, string> = {}, flip = false) => {
    const im = img(key, art, map, outline, flip);
    put(y + im.height, () => c.drawImage(im, x, y));
  };
  obj("shelf", O.BOOKSHELF, M.shelf[0], M.shelf[1], true, O.BOOK_COLORS);
  obj("cooler", O.COOLER, M.cooler[0], M.cooler[1]);
  obj("fridge", O.FRIDGE, M.fridge[0], M.fridge[1]);
  obj("arcade", O.ARCADE, M.arcade[0], M.arcade[1], true, { "#": !S.reduced && f % 4 < 2 ? "#5fd7ef" : "#e45aa3" });
  obj("sofa", O.SOFA, M.sofa[0], M.sofa[1]);
  obj("table", O.COFFEE_TABLE, M.table[0], M.table[1]);
  for (const [bx, by] of M.beanbags) obj("beanbag", O.BEANBAG, bx, by);
  obj("counter", O.COUNTER, M.counter[0], M.counter[1]);
  put(M.counter[1] + 1, () => {
    c.drawImage(img("espresso", O.ESPRESSO, {}, true), M.counter[0] + 4, M.counter[1] - 11);
    c.drawImage(img("mug", O.MUG, {}, true), M.counter[0] + 22, M.counter[1] - 4);
    if (S.coffee && !S.reduced) c.drawImage(img(`steam${Math.floor(f / 3) % 2}`, O.STEAM[Math.floor(f / 3) % 2]), M.counter[0] + 8, M.counter[1] - 16);
  });
  obj("pong", O.PINGPONG, M.pong[0], M.pong[1]);
  if (S.pongPlay && !S.reduced) put(M.pong[1] + 7, () => {
    const t = (f % 16) / 16, p = t < 0.5 ? t * 2 : 2 - t * 2;
    c.fillStyle = "#fde68a"; c.fillRect(Math.round(M.pong[0] + 4 + p * 30), Math.round(M.pong[1] - 2 - Math.sin(p * Math.PI * 2) * 3), 1, 1);
  });
  for (const pl of M.plants) obj(pl.kind === "cactus" ? "cactus" : `monstera${S.reduced ? 0 : Math.floor((f + pl.at[0]) / 15) % 2}`,
    pl.kind === "cactus" ? O.CACTUS : O.MONSTERA[S.reduced ? 0 : Math.floor((f + pl.at[0]) / 15) % 2], pl.at[0], pl.at[1]);
  // tech: the test rig (fast blink while a job runs, red while one fails) and the printer
  const rigDesk = S.desks.find((d) => d.job);
  put(M.rig[1] + 18, () => {
    c.drawImage(img("rack", O.RACK, {}, true), M.rig[0], M.rig[1]);
    for (let i = 0; i < 6; i++) {
      const running = rigDesk?.state === "working";
      const on = S.reduced ? i % 2 === 0 : running ? (f + i * 3) % 3 !== 0 : (Math.floor(f / 8) + i) % 4 === 0;
      c.fillStyle = rigDesk?.jobFailed ? "#f2667f" : on ? "#7cc978" : "#3f4560"; c.fillRect(M.rig[0] + 11, M.rig[1] + 3 + i * 2, 1, 1);
      if (running && on) { c.fillStyle = "#5fd7ef"; c.fillRect(M.rig[0] + 12, M.rig[1] + 3 + i * 2, 1, 1); }
    }
  });
  put(M.printer[1] + 8, () => {
    c.drawImage(img("printer", O.PRINTER, {}, true), M.printer[0], M.printer[1]);
    if (S.printing && !S.reduced) c.drawImage(img("page", O.PAGE, {}, true), M.printer[0] + 4, M.printer[1] + 6 + (f % 6));
  });
  // desks: desk, monitor, keyboard and desk clutter; a chair (turned when someone sits)
  for (const d of S.desks) {
    if (d.job) continue;
    const [tx, ty] = d.tile, x = tx * 16 + 1, y = ty * 16 + 2, h = hash(d.role);
    const sitting = d.state === "working";
    put(y + 12, () => {
      c.drawImage(img("desk", O.DESK, {}, true), x, y);
      const scr = d.failed ? "red" : d.state === "working" ? "lit" : d.state === "done" ? "dim" : "off";
      c.drawImage(img(`mon-${scr}`, O.MONITOR, SCREEN[scr], true), x + 9, y - 7);
      if (scr === "lit") for (let i = 0; i < 4; i++) {   // scrolling code
        const w = 2 + ((h + i * 5 + (S.reduced ? 0 : f)) % 7);
        c.fillStyle = i % 2 ? "#b5f5ff" : "#155e75"; c.fillRect(x + 11 + ((i * 3) % 2), y - 5 + i, w, 1);
      }
      c.drawImage(img("kb", O.KEYBOARD, {}, true), x + 11, y + 3);
      const clutter = [["mug", O.MUG], ["sticky", O.STICKY], ["deskphones", O.PHONES_ON_DESK], ["lampd", O.DESKLAMP], ["plantd", O.PLANT_SMALL], ["laptop", O.LAPTOP]] as const;
      const [ck, ca] = clutter[h % clutter.length];
      c.drawImage(img(ck, ca as Art, ck === "laptop" ? SCREEN[scr] : {}, true), x + 22, y - (ck === "lampd" || ck === "plantd" ? 4 : 0));
      if ((h >>> 4) % 3 === 0) c.drawImage(img("sticky", O.STICKY, {}, true), x + 3, y + 1);
      if (d.failed) c.drawImage(img("bang", O.BANG, {}, true), x + 11, y - 22);
    });
    put(y + 21, () => c.drawImage(img(sitting ? "chair-back" : "chair-side", sitting ? O.CHAIR_BACK : O.CHAIR_SIDE, {}, true), x + 9, y + 12));
  }
  // people
  for (const a of S.actors) {
    const fr = framesOf(a.role, a.model)[a.frame] || framesOf(a.role, a.model).down0;
    const sx = Math.round(a.x - fr.width / 2), sy = Math.round(a.y - fr.height + 2);
    put(a.frame.startsWith("sit") ? a.y + 6 : a.y, () => {
      c.drawImage(fr, sx, sy);
      if (a.carry) c.drawImage(img("doc", O.DOC, {}, true), sx + 12, sy + 12);
      if (a.frame === "sign") c.drawImage(img("signq", O.SIGN_Q, {}, true), sx + 4, sy - 9);
    });
  }
  // the office dog
  put(S.dog.y, () => {
    const art = S.dog.sleep ? O.DOG_SLEEP : O.DOG[S.dog.frame % 2];
    c.drawImage(img(S.dog.sleep ? "dogz" : `dog${S.dog.frame % 2}`, art, {}, true), Math.round(S.dog.x - 8), Math.round(S.dog.y - art.length));
    if (S.dog.sleep && !S.reduced) pixText(c, "z", S.dog.x + 6, S.dog.y - 12 - (Math.floor(f / 6) % 3), "#bdb6d3");
  });
  items.sort((a, b) => a.y - b.y).forEach((i) => i.draw());

  // handovers: paper planes along an arc; confetti and a quiet "zzz"
  for (const p of S.planes) {
    const x = p.a[0] + (p.b[0] - p.a[0]) * p.p, y = p.a[1] + (p.b[1] - p.a[1]) * p.p - Math.sin(p.p * Math.PI) * 14;
    c.drawImage(img("plane", O.PLANE, {}, true, p.b[0] < p.a[0]), Math.round(x), Math.round(y));
  }
  if (S.celebrate && S.accepted) for (let i = 0; i < 46; i++) {
    const h = hash(`c${i}`), x = h % W, y = (((h >>> 8) % H) + (S.reduced ? 0 : f * (1 + (h % 3)))) % H;
    c.fillStyle = ["#e45aa3", "#5fd7ef", "#f2b13c", "#937acf", "#7cc978"][h % 5]; c.fillRect(x, y, 1 + (h % 2), 2 - (h % 2));
  }
  if (S.quiet) {
    const lead = S.actors.find((a) => a.role === "lead") || S.actors[0];
    if (lead) pixText(c, "zzz", lead.x + 6, lead.y - 30 - (S.reduced ? 0 : Math.floor(f / 5) % 3), "#bdb6d3");
  }
}
