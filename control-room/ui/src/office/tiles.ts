import type { Art } from "./pix";

// 16×16 tiles for the room (original pixel art, palette.ts characters). Light comes from the top left.

export const FLOOR: Art = [
  "cccccccbcccccccc",
  "cdcccccbccccccdc",
  "cccccccbcccccccc",
  "bbbbbbbbbbbbbbbb",
  "ccccbccccccccccc",
  "ccccbcccccdccccc",
  "ccccbccccccccccc",
  "bbbbbbbbbbbbbbbb",
  "cccccccccccbcccc",
  "ccdccccccccbcccc",
  "cccccccccccbcccc",
  "bbbbbbbbbbbbbbbb",
  "cccccbcccccccccc",
  "cccccbccccccdccc",
  "cccccbcccccccccc",
  "bbbbbbbbbbbbbbbb",
];

export const RUG: Art = [
  "WVVVVVVVWVVVVVVV",
  "VVVwVVVVVVVwVVVV",
  "VVVVVVVVVVVVVVVV",
  "VwVVVVVwVVVVVwVV",
  "VVVVVVVVVVVVVVVV",
  "VVVVwVVVVVVwVVVV",
  "VVVVVVVVVVVVVVVV",
  "VVwVVVVVwVVVVVVw",
  "WVVVVVVVWVVVVVVV",
  "VVVwVVVVVVVwVVVV",
  "VVVVVVVVVVVVVVVV",
  "VwVVVVVwVVVVVwVV",
  "VVVVVVVVVVVVVVVV",
  "VVVVwVVVVVVwVVVV",
  "VVVVVVVVVVVVVVVV",
  "VVwVVVVVwVVVVVVw",
];

export const BRICK: Art[] = [[
  "gggggggmgggggggm",
  "fffffffmfffffffm",
  "fffffffmfffffffm",
  "mmmmmmmmmmmmmmmm",
  "gggmgggggggmgggg",
  "fffmfffffffmffff",
  "fffmfffffffmffff",
  "mmmmmmmmmmmmmmmm",
  "gggggggmgggggggm",
  "fffffffmfffffffm",
  "fffffffmfffffffm",
  "mmmmmmmmmmmmmmmm",
  "gggmgggggggmgggg",
  "fffmfffffffmffff",
  "fffmfffffffmffff",
  "mmmmmmmmmmmmmmmm",
], [
  "gggggggmgggggggm",
  "fffffffmffeffffm",
  "fffffffmfeeffffm",
  "mmmmmmmmmmmmmmmm",
  "gggmgggggggmgggg",
  "fefmfffffffmffff",
  "eefmfffffffmffff",
  "mmmmmmmmmmmmmmmm",
  "gggggggmgggggggm",
  "fffffffmfffffffm",
  "ffffeffmfffffffm",
  "mmmmmmmmmmmmmmmm",
  "gggmgggggggmgggg",
  "fffmfffffffmfeff",
  "fffmfffffffmffff",
  "mmmmmmmmmmmmmmmm",
]];

export const SKIRTING: Art = ["aaaaaaaaaaaaaaaa", "bbbbbbbbbbbbbbbb", "aaaaaaaaaaaaaaaa"];

// A big window, 32×32: frame plus night sky; the skyline and its lit windows are drawn on top each frame.
export const WINDOW: Art = [
  "uUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUu",
  "UONNNNNNNNNNNNNOONNNNNNNNNNNNNOU",
  ...Array(13).fill("UONNNNNNNNNNNNNOONNNNNNNNNNNNNOU"),
  "UOnnnnnnnnnnnnnOOnnnnnnnnnnnnnOU",
  "UOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOU",
  "UOnnnnnnnnnnnnnOOnnnnnnnnnnnnnOU",
  ...Array(12).fill("UOnnnnnnnnnnnnnOOnnnnnnnnnnnnnOU"),
  "uUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUu",
  ".ooooooooooooooooooooooooooooooo",
];
export const SKYLINE: number[] = [9, 14, 7, 18, 11, 22, 8, 16, 12, 20, 6, 15, 10, 19, 13, 24];   // building heights

export const DOOR: Art = [
  "aaaaaaaaaaaaaaaa",
  "abbbbbbbbbbbbbba",
  "abcccccaacccccba",
  "abcdddcaacdddcba",
  "abcdccaaacdccba.",
  "abccccaacccccba.",
  ...Array(8).fill("abccccaaccccccba"),
  "abccccaacccxccba",
  "abccccaacccxccba",
  ...Array(12).fill("abccccaaccccccba"),
  "abbbbbbbbbbbbbba",
  "aaaaaaaaaaaaaaaa",
];

export const CLOCK: Art = [
  "...kkkkkk...",
  "..kPPPPPPk..",
  ".kPPPPPPPPk.",
  "kPPPPPPPPPPk",
  "kPPPPPPPPPPk",
  "kPPPPPPPPPPk",
  "kPPPPPPPPPPk",
  "kPPPPPPPPPPk",
  "kPPPPPPPPPPk",
  ".kPPPPPPPPk.",
  "..kPPPPPPk..",
  "...kkkkkk...",
];

export const LAMP: Art = [
  "...o....",
  "...o....",
  "...o....",
  "..OOO...",
  ".OuUuO..",
  "OuuUuuO.",
  "yYYYYYy.",
];
