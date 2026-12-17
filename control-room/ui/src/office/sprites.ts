import { compile, shift, stack, type Art } from "./pix";
import { HAIR, PANTS, SHIRT, SKIN } from "./palette";

/* Characters: 16×24, chibi proportions, built from a base body plus swappable layers (hair style,
 * glasses, headphones, beard). Placeholders: 1-3 skin (dark→light), 4-6 hair, 7-9 shirt, A-B pants,
 * E eye, P highlight, k shoes. A 1-px coloured outline is added when compiled. Original art. */

const B = "................";
const pad = (rows: Art, top: number) => [...Array(top).fill(B), ...rows];

// ---- base body ---------------------------------------------------------------------------
const HEAD_FRONT: Art = pad([
  ".....223322.....",
  "....23333332....",
  "...2333333332...",
  "...23P3333P32...",
  "...23E3333E32...",
  "....23333332....",
  ".....222222.....",
], 3);
const HEAD_BLINK: Art = pad([
  ".....223322.....",
  "....23333332....",
  "...2333333332...",
  "...2333333332...",
  "...2313333132...",
  "....23333332....",
  ".....222222.....",
], 3);
const HEAD_BACK: Art = pad([
  ".....222222.....",
  "....22222222....",
  "...2222222222...",
  "...2222222222...",
  "...2222222222...",
  "....22222222....",
  ".....222222.....",
], 3);
const HEAD_SIDE: Art = pad([
  ".....223322.....",
  "....23333332....",
  "...2333333332...",
  "...2P33333332...",
  "...2E33333332...",
  "....23333332....",
  ".....222222.....",
], 3);
const TORSO_FRONT: Art = pad([
  "......7887......",
  "....78899887....",
  "...7899999887...",
  "...7899998887...",
  "..278888888872..",
  "..3.AAAAAAAA.3..",
  "....ABBBBBBA....",
], 10);
const TORSO_SIDE: Art = pad([
  "......7887......",
  ".....788887.....",
  ".....789988.....",
  ".....789988.....",
  ".....3888887....",
  ".....AAAAAA.....",
  ".....ABBBBA.....",
], 10);
const TORSO_SIT_A: Art = pad([
  "......7887......",
  "....78888887....",
  "..378888888873..",
  "..278888888872..",
  "....78888887....",
], 10);
const TORSO_SIT_B: Art = pad([
  "......7887......",
  "....78888887....",
  "...7888888887...",
  "..378888888873..",
  "....78888887....",
], 10);
const TORSO_UP: Art = pad([
  "..3...7887...3..",
  "..7..788887..7..",
  "...7789999877...",
  "....78999887....",
  "....78888887....",
  "....AAAAAAAA....",
  "....ABBBBBBA....",
], 8);
const LEGS = {
  stand: pad(["....ABBAABBA....", "....ABB..BBA....", "....ABB..BBA....", "....AB....BA....", "....kk....kk...."], 17),
  stepL: pad(["....ABBAABBA....", "....ABB..BBA....", "....ABB..BBA....", "....AB....kk....", "....kk.........."], 17),
  stepR: pad(["....ABBAABBA....", "....ABB..BBA....", "....ABB..BBA....", "....kk....BA....", "..........kk...."], 17),
  side: pad([".....ABBBBA.....", ".....ABBBBA.....", ".....AB..BA.....", ".....AB..BA.....", "....kkk.kkk....."], 17),
  sideStep: pad([".....ABBBBA.....", ".....ABB.BA.....", ".....AB...BA....", "....AB.....BA...", "...kkk.....kkk.."], 17),
};

// ---- layers --------------------------------------------------------------------------------
type Style = { front: Art; back: Art; side: Art };
const HAIRSTYLES: Record<string, Style> = {
  short: {
    front: pad([".....455554.....", "....45666654....", "...4556665554...", "...45......54...", "...4........4..."], 2),
    back: pad([".....455554.....", "....45566554....", "...4556655554...", "...4555555554...", "...4555555554...", "....45555554...."], 2),
    side: pad([".....455554.....", "....45666654....", "...4556665554...", "...45..455554...", "........45554...", ".........4554..."], 2),
  },
  bun: {
    front: pad(["......4554......", ".....456654.....", "....45666654....", "...4556665554...", "...45......54...", "...4........4..."], 0),
    back: pad(["......4554......", ".....456654.....", "....45555554....", "...4556655554...", "...4555555554...", "...4555555554...", "....45555554...."], 0),
    side: pad(["........4554....", ".......45664....", "....45666654....", "...4556665554...", "...45..455554...", "........45554...", ".........4554..."], 0),
  },
  curly: {
    front: pad(["....45545554....", "...4566566654...", "..455666665554..", "..45........54..", "..45........54..", "...4........4..."], 1),
    back: pad(["....45545554....", "...4566566654...", "..455555555554..", "..455565565554..", "..455555555554..", "...4555555554...", "....45555554...."], 1),
    side: pad(["....45545554....", "...4566566654...", "..455666665554..", "..45...4555554..", ".......4555554..", "........45554...", "........4554...."], 1),
  },
  long: {
    front: pad([".....455554.....", "....45666654....", "...4556665554...", "...45......54...", "...45......54...", "...45......54...", "...45......54...", "...4........4..."], 2),
    back: pad([".....455554.....", "....45566554....", "...4556655554...", "...4555555554...", "...4555555554...", "...4555555554...", "...4555555554...", "....45555554...."], 2),
    side: pad([".....455554.....", "....45666654....", "...4556665554...", "...45..455554...", "........45554...", "........45554...", "........45554...", "........4554...."], 2),
  },
  beanie: {   // knit beanie, drawn with the hair colours set to the beanie's colour
    front: pad([".......66.......", ".....455554.....", "....45666654....", "...4555555554...", "...4646464644...", "...4........4..."], 0),
    back: pad([".......66.......", ".....455554.....", "....45555554....", "...4555555554...", "...4646464644...", "...4........4..."], 0),
    side: pad([".......66.......", ".....455554.....", "....45666654....", "...4555555554...", "...4646464644...", "........4554...."], 0),
  },
  fade: {
    front: pad([".....455554.....", "....45555554....", "...4........4..."], 3),
    back: pad([".....455554.....", "....45555554....", "...4555555554...", "...4444444444..."], 3),
    side: pad([".....455554.....", "....45555554....", "........4554...."], 3),
  },
};
const GLASSES: Art = pad(["....C.CCCC.C....", "....C.C..C.C...."], 6);
const PHONES = {
  front: pad(["....FFFFFFFF....", B, B, "..FF........FF..", "..FF........FF..", "..F..........F.."], 2),
  back: pad(["....FFFFFFFF....", B, B, "..FF........FF..", "..FF........FF..", "..F..........F.."], 2),
  side: pad([".....FFFFFF.....", B, B, ".......FF.......", ".......FF.......", ".......F........"], 2),
};
const BEARD = { front: pad(["....45555554....", ".....455554....."], 8), side: pad(["...455555.......", "....4554........"], 8) };

export type Look = { skin: string[]; hair: string[]; style: string; glasses: boolean; phones: boolean; beard: boolean; pants: string[] };

function hash(s: string): number {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619);
  return h >>> 0;
}

/** A role's look: stable per role, so each reads as its own member of the crew. */
export function lookOf(role: string): Look {
  const h = hash(role);
  const styles = ["short", "bun", "curly", "long", "beanie", "fade"];
  const acc = (h >>> 9) % 5;
  return { skin: SKIN[h % SKIN.length], hair: HAIR[(h >>> 3) % HAIR.length], style: styles[(h >>> 6) % styles.length],
    glasses: acc === 1 || acc === 4, phones: acc === 2, beard: acc === 3 || acc === 4, pants: PANTS[(h >>> 12) % PANTS.length] };
}

export type Frames = Record<string, HTMLCanvasElement>;

/** All frames of one character: walk (down/up/left/right × 3), sit (2), idle (2), celebrate (2), sign. */
export function characterFrames(role: string, model: string): Frames {
  const L = lookOf(role);
  const shirt = SHIRT[model] || SHIRT.other;
  const map: Record<string, string> = {
    "1": L.skin[0], "2": L.skin[1], "3": L.skin[2], "4": L.hair[0], "5": L.hair[1], "6": L.hair[2],
    "7": shirt[0], "8": shirt[1], "9": shirt[2], A: L.pants[0], B: L.pants[1], E: "#140e20", C: "#2a2238", F: "#2c2a40",
  };
  // outlines: the darkest shade of each local colour
  for (const [k, v] of Object.entries({ "1": L.skin[0], "2": L.skin[0], "3": L.skin[0], "4": L.hair[0], "5": L.hair[0], "6": L.hair[0],
    "7": shirt[0], "8": shirt[0], "9": shirt[0], A: L.pants[0], B: L.pants[0], k: "#140e20", P: L.skin[0], E: L.skin[0], C: "#140e20", F: "#140e20" })) {
    map[`outline:${k}`] = darken(v);
  }
  const hs = HAIRSTYLES[L.style];
  const face = (head: Art, view: "front" | "back" | "side") => stack(
    head, hs[view], L.glasses && view === "front" ? GLASSES : undefined, L.beard && view !== "back" ? BEARD[view === "side" ? "side" : "front"] : undefined,
    L.phones ? PHONES[view] : undefined);
  const key = `${role}|${model}`;
  const f: Frames = {};
  const put = (name: string, art: Art, flip = false) => { f[name] = compile(`${key}|${name}`, art, map, true, flip); };
  const front = face(HEAD_FRONT, "front"), back = face(HEAD_BACK, "back"), side = face(HEAD_SIDE, "side");
  for (const [n, legs] of [["0", LEGS.stand], ["1", LEGS.stepL], ["2", LEGS.stepR]] as const) {
    put(`down${n}`, stack(legs, TORSO_FRONT, front));
    put(`up${n}`, stack(legs, TORSO_FRONT, back));
  }
  for (const [n, legs] of [["0", LEGS.side], ["1", LEGS.sideStep], ["2", LEGS.sideStep]] as const) {
    put(`left${n}`, stack(legs, TORSO_SIDE, side));
    put(`right${n}`, stack(legs, TORSO_SIDE, side), true);
  }
  put("sit0", stack(TORSO_SIT_A, back));
  put("sit1", stack(TORSO_SIT_B, back));
  put("idle0", stack(LEGS.stand, TORSO_FRONT, front));
  put("idle1", stack(LEGS.stand, TORSO_FRONT, face(HEAD_BLINK, "front")));
  const up = stack(LEGS.stand, TORSO_UP, front);
  put("cheer0", up);
  put("cheer1", shift(up, -1));
  put("sign", up);
  return f;
}

function darken(hex: string): string {
  const n = parseInt(hex.slice(1), 16);
  const r = Math.round(((n >> 16) & 255) * 0.55), g = Math.round(((n >> 8) & 255) * 0.5), b = Math.round((n & 255) * 0.62);
  return `#${((1 << 24) | (r << 16) | (g << 8) | b).toString(16).slice(1)}`;
}
