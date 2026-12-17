---
kind: decision
copy_of: artifacts/contract/contract-1.md
id: contract-1
role: lead
session: lead-1
refers_to: artifacts/criteria-ledger-final/ledger.md (ledger-final, frozen)
repo: arena (one repo: server, client, editor)
---

# Contract: arena game (server + browser client + editor), one repo `arena`

Lead's decisions where the ledger is silent. The ledger wins on any conflict; where this file sets a number
it says which row it serves ("src"). A copy is at artifacts/decision/contract-1.md for roles that cannot read
artifacts/contract (QA). Builders build to it; QA tests against it and the ledger; never against the code.

## 1. Layout and commands
- Node 22, no build step. `npm start` = `node server/index.js`. Runtime dependency: `ws` only (current release,
  practice v13), **committed with node_modules/ws** so a fresh clone runs offline with no `npm install`.
  No other runtime deps. Test-only deps may be devDependencies but `npm test` must run offline in the
  toolchain image `arena-node` (global `playwright-core`, `ws`; `CHROMIUM_PATH=/usr/bin/chromium`, `NODE_PATH`).
- Server serves client at `/`, editor at `/editor`, static files under `/static/...`, WebSocket at `/ws`.
- Flags (also env vars): `--port N` / `PORT` (default 8080, A2); `--host H` / `HOST` (default `0.0.0.0`);
  `--round-seconds N` / `ROUND_SECONDS` (default 180, A4); `--simulate-lag MS` / `SIMULATE_LAG` (one-way ms,
  jitter ±20 ms when MS>0, L/H1); `--maps-dir DIR` / `MAPS_DIR` (default `./maps`); `--time-scale X` /
  `TIME_SCALE` (default 1; see 4).
- On start, prints exactly lines containing `http://localhost:<port>/` and `http://localhost:<port>/editor`
  and a line `READY` once listening (QA waits for `READY`). Bundled maps in `maps/` (at least `arena1`,
  24x16, ≥4 player spawns, ≥3 item spawns; A3). Loopback test for G8 and I1: `req.socket.remoteAddress`
  in 127.0.0.0/8 or ::1 or ::ffff:127.x.
- Test hook for multi-address tests from one machine: env `TRUST_TEST_ADDR=1` makes the server take the
  client address from header `X-Test-Addr` (HTTP and WS upgrade). Off by default; README says test-only.

## 2. HTTP API (sizes and limits per I9-I13)
- `GET /api/maps` -> `200 {"maps":["arena1",...]}` (names only, ≤200, valid files only).
- `GET /api/maps/<name>` -> `200 <map json>` or `404 {"error":...}`.
- `POST /api/maps/<name>` body = map JSON (G5). Responses: `201 {"ok":true,"message":"Saved <name>"}` new;
  `200` same for overwrite only when query `?overwrite=1`, else `409 {"error":"exists"}` (editor then asks to
  confirm and re-posts with overwrite=1, G3); `400 {"errors":["...", ...]}` one string per problem (G3/G5);
  `403 {"error":"Saving is only allowed on the host"}` from non-loopback (G8); `413` body >100 KB; `429` >1
  save attempt/s per address (every POST counts toward rate); `507 {"error":"Map limit reached (200)"}` new
  name when 200 files exist (only accepted saves count). Error message texts (G3): "Needs at least 2 player
  spawns", "Needs 1-16 item spawns", "Spawn at (x,y) is not on floor", "Spawn at (x,y) is not reachable",
  "Width must be 10-64", "Height must be 10-64", "Row N has M chars, expected W", "Invalid name".
- Server-side validation is the same module the editor uses, but the server always runs it (I9).

## 3. WebSocket protocol (JSON text frames, ≤1 KB each, I4)
Client -> server:
- `{"t":"join","name":"Ana"}` once. Reply `{"t":"welcome","id":<int>,"name":"Ana (2)","map":<map json>,"you":<id>}`
  or `{"t":"refused","reason":"Game is full (8/8)"|"Enter a name"|"Name too long"|"Too many joins, wait"}`.
- `{"t":"input","seq":<int>,"dx":-1|0|1,"dy":-1|0|1,"tag":true|false}` sent on change and at least every
  100 ms while a key is held; ≤60/s honoured (I5). Server applies the latest input each tick; `tag:true`
  is a press edge (one tag attempt per press). Any other fields (x, y, tags, time, ping) are ignored (C4, I3).
- `{"t":"pong","n":<int>}` in answer to ping. `{"t":"map","name":"arena2"}` lobby map choice (G6), only between rounds.
Server -> client:
- `{"t":"state","tick":<int>,"now":<server ms>,"phase":"waiting"|"countdown"|"playing"|"scoreboard",
  "clock":<seconds left, int>,"map":"arena1","players":[{"id","name","x","y","color","prot":bool,"gone":bool,
  "effect":null|"speed"|"shield"|"freeze","effectLeft":s,"frozen":s,"cooldown":s,"score","tags","tagged","items"}],
  "items":[{"x","y","type"}],"ack":<last input seq processed for this client>}` at 20 Hz real time (H7).
  Positions in tiles (floats; tile (5,5) centre = 5.5,5.5).
- `{"t":"event","kind":"tag","by":id,"target":id}` / `"pickup"` / `"join"` / `"left"`; `{"t":"scoreboard","rows":[...]}`
  rows sorted per D4: `{"rank","name","score","tags","tagged","items","left":bool}`; `{"t":"ping","n":<int>}` every 2 s (I2).
- Server tick: 30 Hz simulation (33.3 ms), state broadcast every 50 ms.

## 4. Time scale (practice v5)
`TIME_SCALE=X` makes game time run X times faster than real time: every game timer (countdown, round clock,
respawn, protection, cooldown, item effects, item respawn, scoreboard display) and movement (5 tiles per
game-second, so 5X tiles per real second) scale together. Movement/tag/lag rows (C1, H2-H6) are tested at 1. Network rules (broadcast 20 Hz,
ping 2 s, 10 s silence, 3 s client silence, rate limits, HTTP timeouts, lag) stay in real time. QA uses
TIME_SCALE for long timers; at least one test per timing rule (D2, E1, F1, B5) runs at TIME_SCALE=1.

## 5. Entry points for placing a player (practice v11 "one rule per entry")
| entry | rule | example |
|---|---|---|
| join while waiting/countdown | placed at a random player spawn at round start | 2 players -> both at spawns when clock shows 3:00 |
| join mid-round (B6) | placed at once at a random player spawn, all scores 0 | joins at 1:30 -> visible within 1 s |
| respawn after tag (D2) | hidden 2 s, then random spawn, protected 2 s | tagged at 2:00 -> back 1:58, taggable 1:56 |
| next round start (B5) | every connected player re-placed at random spawns, scores reset (F4) | |
| rejoin after drop (B9) | treated as fresh join; old row stays "(left)" | |
Spawn tiles are shared when players > spawns (G7). "(left)" rows: kept per I14 (≤32 rows).

## 6. Lag and response-time sums (practice v6 margins)
Delays that add to each timed rule, at L (150 ms one-way ±20):
- D1 tag shown ≤0.5 s with no lag: input send (≤16 ms) + tick ≤33 ms + broadcast ≤50 ms + render ≤17 ms ≈ 116 ms.
- F2 scoreboard ≤1.5 s at L: tick 33 + send 170 = ~205 ms. B7 removal ≤3 s: close detected at once + 50 + 170 ≈ 0.25 s.
- B10 client "Disconnected from server" ≤5 s: 3 s silence + check every 250 ms + render = 3.27 s.
- I2 silent client closed 10-12 s: last pong + 10 s, checked every 500 ms.
- H2 own avatar moves ≤100 ms: local prediction on keydown, next animation frame (~17 ms), no network.
- H6 rewind: server keeps 1 s of position history per tick; rewind = min(500, measured RTT/2 from server's own
  ping timing + client interpolation delay 100 ms). Client interpolation delay for others: 100 ms (H4).
QA's timing tests fail under a 10% margin of the ledger limit.

## 7. DOM / test hooks (for black-box browser tests)
Client: `#name` input, `#join` button, `#message` (texts: "Enter a name", "Game is full (8/8)", "Waiting for players (1/2)",
"Round starts in N", "Disconnected from server"), `#clock` (mm:ss), `#hud-score`, `#hud-effect`, `#top3`,
`#scoreboard` table (rows `tr.row`, cells in ledger F3 order; `.left` for "(left)"; `.winner`), `#map-select`
(lobby dropdown), `canvas#game`. `window.__arena` read-only debug object: `{me, players, ownPos, fps, ping,
corrections:[{t,dist}], renderedPos(id)}` updated every frame (H2-H4 measurement).
Editor: `#width`, `#height`, `#resize`, palette buttons `[data-tool=floor|wall|spawn|item|eraser]`, `canvas#grid`
(cell = 24 px, cell (x,y) at pixel x*24+12, y*24+12), `#map-name`, `#save`, `#open` + `#map-list`, `#editor-message`,
confirm via `window.confirm`. Undo Ctrl+Z, redo Ctrl+Y, ≥20 steps (G9).
