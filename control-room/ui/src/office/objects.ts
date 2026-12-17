import type { Art } from "./pix";

// Furniture, decor, tech and effects: original pixel art in the palette.ts characters ("." transparent).
// "#" is a screen placeholder (off / dim / lit / red), recoloured when compiled. Outlines are added for
// free-standing objects when compiled (see scene.ts).

export const DESK: Art = [
  "dddddddddddddddddddddddddddddd",
  "dccccccccccccccccccccccccccccb",
  "dccccccccccccccccccccccccccccb",
  "dccccccccccccccccccccccccccccb",
  "dccccccccccccccccccccccccccccb",
  "dccccccccccccccccccccccccccccb",
  "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
  "abbbbbbbbbbbbbbbbbbbbbbbbbbbba",
  "ab.........................ba.",
  "ab..........................ba",
  "ab..........................ba",
  "aa..........................aa",
];

export const MONITOR: Art = [
  "OOOOOOOOOOOO",
  "O##########O",
  "O##########O",
  "O##########O",
  "O##########O",
  "O##########O",
  "OOOOOOOOOOOO",
  ".....uu.....",
  "...uuuuuu...",
];
export const KEYBOARD: Art = ["UUUUUUUU", "uUuUuUuU", "uuuuuuuu"];
export const LAPTOP: Art = ["..OOOOOO..", "..O####O..", "..O####O..", "..OOOOOO..", "UUUUUUUUUU", "uuuuuuuuuu"];
export const MUG: Art = ["PPP.", "PPPp", "PPP.", "ppp."];
export const DESKLAMP: Art = ["..qqq.", ".qQQqq", "...o..", "...o..", "..o...", ".ooo.."];
export const STICKY: Art = ["yyy", "yYy", "yyy"];
export const PHONES_ON_DESK: Art = [".oooo.", "o....o", "O....O", "OO..OO"];
export const PLANT_SMALL: Art = ["..iI..", ".iLiI.", "..Li..", ".TXXT.", ".tTTt."];

export const CHAIR_BACK: Art = [
  "..VVVVVVVV..",
  ".VwwwwwwwwV.",
  ".VwWWWWWWwV.",
  ".VwwwwwwwwV.",
  ".VVVVVVVVVV.",
  "....oOOo....",
  "...oOOOOo...",
  "..o..oo..o..",
];
export const CHAIR_SIDE: Art = [
  "....VV......",
  "....VwV.....",
  "....VwV.....",
  "....VwVVVV..",
  "....VwwwwwV.",
  "....VVVVVVV.",
  ".....oOOo...",
  "...o..oo..o.",
];

export const SOFA: Art = [
  "...VVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVV....",
  "..VwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwV..",
  "..VwWWWWWWWWWWWwWWWWWWWWWWWWWwWWWWWWWWWWWWWWwV..",
  "..VwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwV..",
  "VVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVV",
  "VwwVwWWWWWWWWWWWVWWWWWWWWWWWWWWVWWWWWWWWWWWWVwwV",
  "VwwVwwwwwwwwwwwwVwwwwwwwwwwwwwwVwwwwwwwwwwwwVwwV",
  "VwwVwwwwwwwwwwwwVwwwwwwwwwwwwwwVwwwwwwwwwwwwVwwV",
  "VwwVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVwwV",
  "VVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVV",
  ".aa..........................................aa.",
];
export const BEANBAG: Art = ["....qqqq....", "..qqQQqqqq..", ".qqQQqqqqqq.", "qqqqqqqqqqqq", "qqqqqqqqqqqR", ".qqqqqqqqqR.", "..RRRRRRRR.."];
export const COFFEE_TABLE: Art = ["dddddddddddddddd", "dccccccccccccccb", "dccccccccccccccb", "bbbbbbbbbbbbbbbb", "a.a..........a.a", "a.a..........a.a"];
export const COUNTER: Art = [
  "dddddddddddddddddddddddddddddddddddddddd",
  "dccccccccccccccccccccccccccccccccccccccb",
  "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
  "abccccccccbccccccccbccccccccbcccccccccba",
  "abcxccccccbcxcccccbcxccccccbcxccccccccba",
  "abccccccccbccccccccbccccccccbcccccccccba",
  "abccccccccbccccccccbccccccccbcccccccccba",
  "abccccccccbccccccccbccccccccbcccccccccba",
  "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
];
export const ESPRESSO: Art = [
  "OOOOOOOOOOOO",
  "OuUUUUUUUUuO",
  "OuuuuuuuuuuO",
  "OuussssssuuO",
  "OuusSrsSsuuO",
  "OuuuuuuuuuuO",
  "OOOOOuuOOOOO",
  "...ooOOoo...",
  "....oooo....",
  "...PPpPP....",
  "OOOOOOOOOOOO",
];
export const STEAM: Art[] = [["..p.", ".p..", "..p.", ".p.."], [".p..", "..p.", ".p..", "..p."]];
export const FRIDGE: Art = [
  "UUUUUUUUUUUUUU",
  "UuuuuuuuuuuuuU",
  "UuuuuuuuuuuoUU",
  "UuuuuuuuuuuoUU",
  "UuuuuuuuuuuuuU",
  "UuuuuuuuuuuuuU",
  "OOOOOOOOOOOOOO",
  "UuuuuuuuuuuuuU",
  "UuuuuuuuuuuoUU",
  "UuuuuuuuuuuoUU",
  ...Array(10).fill("UuuuuuuuuuuuuU"),
  "UuuuuuuyuuuuuU",
  "OOOOOOOOOOOOOO",
  ".o..........o.",
];
export const COOLER: Art = [
  "..hhhhhh..",
  ".hjjjjjjh.",
  ".hjPjjjjh.",
  ".hjjjjjjh.",
  "..hhhhhh..",
  "UUUUUUUUUU",
  "UuuuuuuuuU",
  "UurruuSSuU",
  "UuuuuuuuuU",
  ...Array(8).fill("UuuuuuuuuU"),
  "OOOOOOOOOO",
];
export const PINGPONG: Art = [
  "JJJJJJJJJJJJJJJJJJPJJJJJJJJJJJJJJJJJJJ",
  "JHHHHHHHHHHHHHHHHHPHHHHHHHHHHHHHHHHHHJ",
  "JHHHHHHHHHHHHHHHHHPHHHHHHHHHHHHHHHHHHJ",
  "PPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPP",
  "JHHHHHHHHHHHHHHHHHPHHHHHHHHHHHHHHHHHHJ",
  "JHHHHHHHHHHHHHHHHHPHHHHHHHHHHHHHHHHHHJ",
  "GGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGGG",
  ".o..................................o.",
  ".o..................................o.",
  ".o..................................o.",
];
export const ARCADE: Art = [
  ".VVVVVVVVVVVVV.",
  "VwqqqqqqqqqqqwV",
  "VwwwwwwwwwwwwwV",
  "Vw#########wwwV",
  "Vw#########wwwV",
  "Vw#########wwwV",
  "Vw#########wwwV",
  "VwwwwwwwwwwwwwV",
  "VVVVVVVVVVVVVVV",
  "VWWWWWWWWWWWWWV",
  "VWWrWWWWSWSWWWV",
  "VVVVVVVVVVVVVVV",
  ...Array(10).fill("VwwwwwwwwwwwwwV"),
  "VVVVVVVVVVVVVVV",
];
export const MONSTERA: Art[] = [[
  "....iI..iI......",
  "...iLLi.LiI.....",
  "..iLiiLiLLLi.I..",
  ".iLLlLiiLlLiiLi.",
  "..LLiiLLLiLLLLi.",
  ".iLlLLiLLiLlLi..",
  "..iLLLlLLLLLi...",
  "....LLLlLLi.....",
  "......lLl.......",
  "....TXXXXXT.....",
  "....tTTTTTt.....",
  ".....tTTTt......",
], [
  "...iI..iI.......",
  "..iLLi.LiI......",
  ".iLiiLiLLLi.I...",
  ".iLLlLiiLlLiiLi.",
  "..LLiiLLLiLLLLi.",
  "..iLlLLiLLiLlLi.",
  "...iLLLlLLLLLi..",
  "....LLLlLLi.....",
  "......lLl.......",
  "....TXXXXXT.....",
  "....tTTTTTt.....",
  ".....tTTTt......",
]];
export const CACTUS: Art = ["...ii...", ".i.iI.i.", ".iiiIii.", "..iiIi..", "...iI...", "...iI...", ".TXXXXT.", "..tTTt.."];
export const POTHOS: Art[] = [[
  "....o.......",
  "....o.......",
  "..TXXXT.....",
  "..tTTTt.....",
  ".iLIiLi.....",
  "iL..Li.I....",
  "L...iL......",
  "i....Li.....",
  ".....iL.....",
  "......i.....",
], [
  "....o.......",
  "....o.......",
  "..TXXXT.....",
  "..tTTTt.....",
  ".iLIiLi.....",
  ".iL..LiI....",
  ".L....iL....",
  "..i....Li...",
  ".......iL...",
  "........i...",
]];
export const BOOKSHELF: Art = [
  "aaaaaaaaaaaaaaaaaaaaaa",
  "ab12345612345612345ba.",
  "ab12345612345612345ba.",
  "ab12345612345612345ba.",
  "abbbbbbbbbbbbbbbbbbbba",
  "ab65432165432165432ba.",
  "ab65432165432165432ba.",
  "ab65432165432165432ba.",
  "abbbbbbbbbbbbbbbbbbbba",
  "ab31524631524631524ba.",
  "ab31524631524631524ba.",
  "ab31524631524631524ba.",
  "abbbbbbbbbbbbbbbbbbbba",
  "ab246135.PP.24613524ba",
  "ab246135.pP.24613524ba",
  "ab246135.pp.24613524ba",
  "aaaaaaaaaaaaaaaaaaaaaa",
];
export const BOOK_COLORS: Record<string, string> = { "1": "#6a4ea6", "2": "#3f7fd0", "3": "#c9a03c", "4": "#9a3424", "5": "#3f9a5a", "6": "#e45aa3" };
export const WHITEBOARD: Art = [
  "UUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUU",
  "UPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPU",
  ...Array(16).fill("UPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPU"),
  "UUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUU",
  "..ooo.....ooooo..........r..h.......",
];
export const DOG: Art[] = [[
  "..........bb....",
  ".........bcdb...",
  "b........bccKb..",
  "bb.......bcccbb.",
  ".bcccccccccdb...",
  "..bdddddddddb...",
  "..bccccccccb....",
  "..b.b....b.b....",
  "..b.b....b.b....",
], [
  "..........bb....",
  ".........bcdb...",
  ".b.......bccKb..",
  "bb.......bcccbb.",
  ".bcccccccccdb...",
  "..bdddddddddb...",
  "..bccccccccb....",
  "...bb...bb......",
  "...b.b..b.b.....",
]];
export const DOG_SLEEP: Art = [
  "................",
  "................",
  "....bbbbbbbb....",
  "..bbccccccccbb..",
  ".bccdddddddccbb.",
  ".bcccccccccbcdb.",
  "..bbbbbbbbbbbb..",
];
export const BIKE: Art = [
  "........OO..........",
  ".........O.....rr...",
  "....OOOOOOOOOOOr....",
  "...O.....O....O.....",
  "..ooo...O.O..ooo....",
  ".o...o.O...Oo...o...",
  ".o.O.oO.....o.O.o...",
  ".o...o......o...o...",
  "..ooo........ooo....",
];
export const RACK: Art = [
  "OOOOOOOOOOOOOO",
  "OooooooooooooO",
  "OoOOOOOOOOOOoO",
  "OoOuuuuuu..OoO",
  "OoOOOOOOOOOOoO",
  "OoOuuuuuu..OoO",
  "OoOOOOOOOOOOoO",
  "OoOuuuuuu..OoO",
  "OoOOOOOOOOOOoO",
  "OoOuuuuuu..OoO",
  "OoOOOOOOOOOOoO",
  "OoOuuuuuu..OoO",
  "OoOOOOOOOOOOoO",
  "OoOuuuuuu..OoO",
  "OoOOOOOOOOOOoO",
  "OooooooooooooO",
  "OOOOOOOOOOOOOO",
  ".o..........o.",
];
export const PRINTER: Art = [
  "...PPPPPP....",
  "..OOOOOOOOO..",
  ".OuUUUUUUUuO.",
  "OuuuuuuuuuuuO",
  "OuussssuuSuuO",
  "OuuuuuuuuuuuO",
  "OOOOOOOOOOOOO",
  ".OppppppppO..",
];
export const PAGE: Art = ["PPPPP", "PpppP", "PPPPP", "PpppP", "PPPPP"];
export const PLANE: Art = ["P.....", "PPP...", "PPPPPP", ".pPP..", "..p..."];
export const DOC: Art = ["PPPP.", "PppPP", "PPPPP", "PpppP", "PPPPP", "PpppP", "PPPPP"];
export const SIGN_Q: Art = [
  "yyyyyyyyyy",
  "yYYYKKYYYy",
  "yYYYYYKYYy",
  "yYYYYKKYYy",
  "yYYYYYYYYy",
  "yYYYYKYYYy",
  "yyyyyyyyyy",
  "....aa....",
  "....aa....",
];
export const BANG: Art = [
  "..rrrr..",
  ".rPPPPr.",
  ".rPrrPr.",
  ".rPrrPr.",
  ".rPrrPr.",
  ".rPPPPr.",
  ".rPrrPr.",
  ".rPPPPr.",
  "..rrrr..",
  "...rr...",
  "....r...",
];
export const BANNER_END: Art = ["qqq", "qQq", "qQq", "qQq", "qqq", "q.q"];
