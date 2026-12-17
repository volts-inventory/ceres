// The Office palette: one character per colour, grouped in 3-4 shade ramps (dark -> light), lit from the
// top left. Pixel art in sprites.ts / tiles.ts / objects.ts uses these characters; "." is transparent.
// Characters 0-9, A, B, E are placeholders a character's own colours replace (skin, hair, shirt, pants, eyes).

export const PAL: Record<string, string> = {
  K: "#140e20", k: "#241a33",                               // ink: deepest violet, never pure black
  a: "#3b2418", b: "#6a412b", c: "#93603f", d: "#bd8a5c",   // wood
  e: "#3a1f33", f: "#5e2f45", g: "#7d4256", m: "#28192f",   // brick + mortar
  n: "#0b1430", N: "#16224a", y: "#f2b13c", Y: "#fde68a",   // night sky, lit windows / warm light
  o: "#22253a", O: "#3f4560", u: "#6f7894", U: "#aab3cb",   // metal / plastic
  s: "#0a222c", z: "#155e75", S: "#5fd7ef", Z: "#b5f5ff",   // screens: off, dim, lit, highlight
  R: "#7a1c2e", r: "#f2667f",                               // red
  v: "#2b1c4d", V: "#46307b", w: "#6a4ea6", W: "#937acf",   // violet fabric
  l: "#12321e", L: "#215f37", i: "#3c9452", I: "#7cc978",   // leaves
  t: "#56291b", T: "#8b4a2b", X: "#b96d40",                 // terracotta
  p: "#bdb6d3", P: "#f3f0fb",                               // paper / white
  q: "#e45aa3", Q: "#fbc7e4",                               // neon pink
  G: "#174f3b", H: "#24785a", J: "#3aa57c",                 // table green
  h: "#2a6f8a", j: "#4fa3c4",                               // blue (water, jeans)
  x: "#d0a23a",                                             // brass
};

// Each colour's outline: the darkest shade of its own ramp (selective, coloured outlines).
export const OUTLINE: Record<string, string> = {
  a: "a", b: "a", c: "a", d: "b", e: "m", f: "e", g: "e", m: "m", n: "n", N: "n", y: "c", Y: "c",
  o: "K", O: "o", u: "o", U: "O", s: "K", z: "s", S: "z", Z: "z", R: "K", r: "R", v: "K", V: "v", w: "v", W: "V",
  l: "K", L: "l", i: "l", I: "L", t: "K", T: "t", X: "t", p: "u", P: "p", q: "R", Q: "q", G: "K", H: "G", J: "G",
  h: "o", j: "h", x: "a", K: "K", k: "K",
};

// Character colour sets (dark, mid, light). The model shows as the shirt: opus violet, sonnet blue, haiku green.
export const SKIN: string[][] = [
  ["#8a4f36", "#c98a62", "#f0c19a"], ["#6e3d28", "#a8694a", "#d79a73"], ["#4a2a1c", "#7a4a33", "#a86f4f"],
  ["#9a6a4e", "#e2ad86", "#ffd9ba"], ["#5c3423", "#93583c", "#c4825b"],
];
export const HAIR: string[][] = [
  ["#1c1210", "#3a2618", "#6a4a32"], ["#3a2312", "#6e4524", "#a8743e"], ["#7a5a1a", "#c9a03c", "#f2d27a"],
  ["#5a1a14", "#9a3424", "#d0603e"], ["#16162a", "#2c2c4e", "#5a5a8a"], ["#7a7090", "#c4bcd8", "#f0ecfa"],
  ["#3a1c5a", "#6a3a9a", "#a070d8"], ["#0e3a3a", "#1f7070", "#48b0a8"],
];
export const SHIRT: Record<string, string[]> = {
  opus: ["#3b2470", "#6a4ec0", "#a68cf0"], sonnet: ["#1e3f72", "#3f7fd0", "#8cbcf4"],
  haiku: ["#1e5a34", "#3f9a5a", "#90d890"], job: ["#3a3a4a", "#6a6a80", "#a0a0b8"], other: ["#4a3a2a", "#8a6a4a", "#c0a080"],
};
export const PANTS: string[][] = [["#1c2236", "#34405e"], ["#2a1c14", "#4e3424"], ["#1a2a2a", "#2e4a4a"], ["#2a2a2a", "#4a4a4a"]];
