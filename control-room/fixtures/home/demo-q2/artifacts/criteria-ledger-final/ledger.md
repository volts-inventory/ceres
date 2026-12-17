---
kind: criteria-ledger-final
id: ledger-final
role: intake
session: intake-4
from: [artifacts/criteria-ledger/draft-2.md, artifacts/decision/panel.md, policy/approvals/criteria-ledger.yaml]
refers_to: [artifacts/idea/idea.md, brief-1, interp-haiku, interp-sonnet, interp-opus]
practice: library/process/practice.md v13 (step 1; v6 response-time margins; v10 abuse rows; v13 HTTP rows)
---
<!-- Frozen. draft-2 with every open choice resolved: panel majorities (panel.md) for CH-1,3,5-13,16,17,18;
the user's approval (approve: true) for CH-2 A, CH-4 A, CH-14 B, CH-15 B. Nothing else changed except
the text that named options (row texts carry the chosen option; section Z is the resolved list). -->


# Final criteria ledger: browser arena game, 2-8 players

Units: 1 tile = 32 px; times in s / ms. "Client" = game page, "editor" = editor page, "server" = game server.
Source column: H = interp-haiku, S = interp-sonnet, O = interp-opus, P = rows practice v10/v13 requires
(abuse/HTTP), D = intake decision on a point all readings left open or agreed on in substance (see
artifacts/decision/ledger-draft-1.md). Rows marked **[CH-n: X]** carry the chosen option X of choice CH-n
(section Z lists how each was resolved).

**Lag setting L (all "playable" rows are measured here) [CH-1: A]:** 150 ms added one-way in each
direction (300 ms round trip) with ±20 ms jitter, no packet loss, applied by a documented built-in option
(e.g. `--simulate-lag 150`) so an evaluator can reproduce it on one machine. The server applies the delay to
game (WebSocket) messages it sends and receives, both directions; HTTP page, editor and map requests are not
delayed. Packet loss is not simulated (WebSocket runs over TCP; loss tolerance is out of scope). Every response time in this
ledger must hold both with no added lag and at L, unless the row says otherwise.

## A. Running it locally

| id | criterion | example (input -> expected output) | src |
|---|---|---|---|
| A1 | One documented command starts server, client and editor; works with no internet. | Fresh checkout, deps installed per README, network off; run the start command (e.g. `npm start`) -> within 10 s it prints `http://localhost:8080/` (client) and `http://localhost:8080/editor`; both load and the browser makes no request to any non-local host. | HSO |
| A2 | Reachable from other machines on the LAN; port default 8080, overridable by a documented flag or env var. | Server on 192.168.1.20; a second computer opens `http://192.168.1.20:8080/` -> client loads and joins the same game. `PORT=9000 npm start` -> served on 9000. | SO |
| A3 | At least one valid bundled map so the game is playable without the editor. | Fresh checkout, no maps drawn -> two browsers can play a full round. | S, D |
| A4 | Round length configurable for testing by a documented server option; default 180 s. | `--round-seconds 30` -> clock starts at 0:30. | HSO |

## B. Joining, rounds, leaving

| id | criterion | example | src |
|---|---|---|---|
| B1 | Join with a name: 1-16 chars after trimming; empty rejected with a visible message; duplicate gets suffix ` (2)`, ` (3)`; the name is shortened so name plus suffix stays ≤16 chars. | Open client, name `Ana`, Join -> within 1 s Ana sees the map and her own highlighted avatar with name. Second `Ana` -> shown as `Ana (2)`. Name `   ` -> "Enter a name", not joined. Second `Annabelle_Smith1` -> `Annabelle_Sm (2)` (16 chars). | HSO |
| B2 | Names are shown as plain text. | Name `<b>x</b>` -> those 7 characters appear literally; nothing bold, no script runs. | O, P |
| B3 | 2 to 8 players; the 9th is refused and nothing changes for the 8. | 8 connected; 9th presses Join -> "Game is full (8/8)", not placed; the 8 see no change. | HSO |
| B4 | A round never starts with fewer than 2 players. | One player connected -> "Waiting for players (1/2)" and no round clock. | HSO |
| B5 | Round start and next round **[CH-2: A]**. a 5 s countdown starts automatically when a 2nd player is present; after the scoreboard, the next round starts automatically the same way. | Ana waiting; Ben joins -> both see "Round starts in 5..1", then clock 3:00. | O / S / H |
| B6 | Joining mid-round **[CH-3: A]**. joins at once as a full player with 0 in every column. | Round at 1:30 with 3 players; Dee joins -> within 1 s Dee appears at a spawn on all 4 screens, can move, scoreboard row of 0s; Dee's clock matches others ±1 s. | HO / S |
| B7 | Leaving mid-round: avatar removed from other screens within 3 s of the tab closing; the leaver's row stays on the scoreboard marked "(left)" with the scores they had. | Cy closes his tab at 1:00 -> Cy gone from Ana's and Ben's screens within 3 s; final scoreboard row "Cy ... (left)". | HSO |
| B8 | If fewer than 2 players remain, the round ends at once with the scoreboard. | Ana and Ben playing; Ben leaves -> Ana sees the scoreboard within 3 s, Ben marked "(left)", then "Waiting for players (1/2)". | SO |
| B9 | Reconnect **[CH-4: A]**. none; reopening the tab joins as a new player with 0 scores (the old row stays as "(left)"). | Cy's tab crashes, he reopens and joins as `Cy` -> new avatar, 0 scores. | O / S / H |
| B10 | Server stopped or silent -> each client shows "Disconnected from server" within 5 s instead of freezing. A client treats the server as gone when the socket closes or no message arrives for 3 s (the server sends ≥20 updates/s, H7, and pings, I2). | Kill the server mid-round -> message on every client within 5 s. Freeze the server process (SIGSTOP) -> message within 5 s. | HO, D |

## C. Movement

| id | criterion | example | src |
|---|---|---|---|
| C1 | Keyboard movement, WASD and arrows, 8 directions, base speed **[CH-5: A]** 5 tiles/s; diagonals normalised. | Hold Right 2.0 s on open floor from (5,5) -> ends at (15,5) ±0.5 tile. Hold Right+Down 2.0 s -> ~10 tiles along the diagonal (~7.1 per axis), not 14.1. | HSO |
| C2 | Avatars are circles of radius 0.4 tile; walls and the map edge block them; moving diagonally into a wall slides along it. | Ana at (3,3) centre, wall tile at x=4; hold Right 1 s -> stops with centre x ≤ 3.6, never overlaps the wall. | HSO |
| C3 | Players pass through each other; only walls block. | Ana and Ben walk into each other -> they overlap, neither is pushed. | HSO |
| C4 | The server decides positions from inputs; clients never send positions. | A crafted message `{"x":999,"y":999}` -> ignored; Ana does not move on any screen. | HSO |

## D. Tagging and scoring **[CH-6: A]**

Rows D1-D4 are free-for-all tag-to-score (CH-6 A).

| id | criterion | example | src |
|---|---|---|---|
| D1 | Any player can tag any other by pressing Space; the server tags every opponent whose centre is within 1.5 tiles at that moment, unless protected (D2) or shielded (E2). The tagger then has a 1 s cooldown (shown on the avatar), whether or not anyone was hit. | Ana (10,10), Ben (11,10); Ana presses Space -> within 0.5 s (no added lag) every screen shows "Ana tagged Ben"; Ana tags 1, Ben tagged 1. Ben at (13,10) -> nothing happens to Ben. Ana presses Space again 0.5 s later -> no tag. | HO |
| D2 | What a tag does to the tagged player **[CH-7: A]**. disappears, reappears at a random player spawn 2 s later, then 2 s protected (blinking, cannot be tagged); pressing Space while protected ends protection. | Ben tagged at 2:00 -> reappears at a spawn at 1:58, cannot be tagged until 1:56. | O / H |
| D3 | Score = +1 per tag made; being tagged costs nothing. | Ana 5 tags, tagged 2 times -> score 5. | O (H: 2/tag +1/item) |
| D4 | Ranking: higher score first; tie -> fewer times tagged; still tied -> same rank. | Ana 5/2, Ben 5/4, Cy 2/1 -> 1 Ana, 2 Ben, 3 Cy. | HO |

## E. Items

| id | criterion | example | src |
|---|---|---|---|
| E1 | Items appear on the map's item-spawn tiles at round start, one per tile, drawn with a distinct icon per type; an empty tile spawns a new random item **[CH-8: A]** 15 s after pickup. | Map has 3 item spawns -> round start shows 3 items; Ana picks one at 2:30 -> a new item on that tile at 2:15 ±0.5 s. | HSO |
| E2 | Item types **[CH-9: A]**. Speed (×1.5 speed for 5 s), Shield (blocks the next tag against you; lasts until used or 10 s; the tagger's cooldown still starts), Freeze (every other player within 4 tiles cannot move or tag for 2 s). | Ana with Speed holds Right 2 s -> ~15 tiles ±0.5. Ana tags shielded Ben -> no tag, Ben's shield icon gone, Ana's tags unchanged. | HSO |
| E3 | How an item is used **[CH-10: A]**. applied at once on pickup; a player has at most one active effect and a new pickup replaces it. The active effect and seconds left are shown above the avatar or on the HUD. | Ana has Speed (3 s left), walks over Shield -> Speed ends, Shield active. | O,S / H |
| E4 | Pickup is decided by the server; two players reaching one item together -> exactly one gets it, and every screen agrees which. | Ana and Ben step on the item in the same tick -> one of them has it on all screens; the other has nothing. | HSO |
| E5 | Items picked count per player is on the scoreboard. | Ana picks 3 -> "Items 3". | HSO |

## F. Round clock, HUD, scoreboard

| id | criterion | example | src |
|---|---|---|---|
| F1 | A round lasts 180 s after the countdown (A4 for tests); all clients show the same remaining time ±1 s as mm:ss. | Start -> "3:00"; 60 s later every client shows "2:00" ±1 s. | HSO |
| F2 | At 0:00 movement, tags and pickups stop; every connected client shows the same scoreboard within 1 s (at L: within 1.5 s). | 3 clients -> identical scoreboards. | HSO |
| F3 | Scoreboard columns: rank, name, score, tags made, times tagged, items picked, "(left)" marker; sorted per D4; winner highlighted. Shown for 15 s. | Ana 5/2/3, Ben 5/4/1, Cy 2/1/0 -> same rows, same order on every screen. | HSO (S: 10 s) |
| F4 | Scores reset each round and are not kept across server restarts. | New round -> every row 0. | HSO |
| F5 | HUD during a round shows the clock, own score and own active item effect **[CH-11: A]** plus a live top-3 (names + scores). | Ana leads with 4 -> top-3 shows "Ana 4" first. | O / H,S |
| F6 | Rendering: simple 2D shapes and colours; each player has a distinct colour and name label; ≥30 fps with 8 players on a typical laptop, current desktop Chrome and Firefox. | 8 players, Chrome -> devtools fps meter ≥30. | HSO (S: 50 fps) |

## G. Level editor and maps

| id | criterion | example | src |
|---|---|---|---|
| G1 | The editor at `/editor` shows a grid (default 24×16 floor tiles) and a palette: Floor, Wall, Player spawn, Item spawn, Eraser (= floor). Click or click-drag paints at once. | Choose Wall, drag across 5 tiles -> those 5 become walls. | HSO |
| G2 | Width and height each settable within **[CH-12: A]** 10 to 64 tiles; out-of-range values show an error and keep the old size; resizing keeps tiles that still fit. | Width 65 -> "Width must be 10-64", size unchanged. | HSO (8/10/16 min) |
| G3 | Save validates; a valid map is written to `maps/<name>.json`; an invalid one is refused with a message naming each problem and nothing is written. Rules: within size limits; player spawns **[CH-13: A]** at least 2; 1-16 item spawns; spawns on floor; every spawn reachable from every other by walking. Name 1-32 chars of `a-z 0-9 - _`. Saving over an existing name asks to confirm. | 1 player spawn -> "Needs at least 2 player spawns", no file. `arena1` valid -> "Saved arena1", file exists. Name `../x` -> rejected. | HSO |
| G4 | Open a saved map from a list; the grid shows exactly the saved tiles; editing and saving again updates it. Loading and saving unchanged gives the same tiles. | Open `arena1`, Save -> file content equal (same tiles). | HSO |
| G5 | Map file: human-readable JSON, `{"format":1,"name":"arena1","width":12,"height":10,"tiles":["############","#S........I#",...]}`; `#` wall, `.` floor, `S` player spawn, `I` item spawn; exactly `height` rows of `width` chars. | Hand-edited file with a row of 11 chars -> server refuses it with a message naming the row; does not crash. | HO (S: separate spawn arrays) |
| G6 | Map choice **[CH-14: B]**. A lobby dropdown of valid maps in `maps/`; any player may change it between rounds; newly saved maps appear without restart. | Ben picks `arena2` in the lobby -> next round on `arena2`. | H,S |
| G7 | More players than spawns: players share spawn tiles (overlap allowed, C3). | Map with 2 spawns, 8 players -> all 8 placed. | O, D |
| G8 | Who may save maps **[CH-15: B]**. Saving only from the owner's own machine (localhost); other machines can open the editor but Save answers "Saving is only allowed on the host". Limits in I9 apply. | A LAN browser saves `lan1` -> "Saving is only allowed on the host", no file. | D |
| G9 | Editor undo/redo **[CH-17: B]**: undo/redo of at least 20 steps (Ctrl+Z / Ctrl+Y). | Draw 5 walls, Ctrl+Z -> they are gone. | S |

## H. Network lag ("stays playable with a bit of lag")

All H rows are measured at L with 4 players unless stated.

| id | criterion | example | src |
|---|---|---|---|
| H1 | L is a documented built-in option; with it on, a client's measured round trip is L's round trip ±30 ms. | `--simulate-lag 150` -> client ping ~300 ms. | HSO |
| H2 | Own movement responds immediately (client prediction): the own avatar starts moving within 100 ms of the key press, not after the round trip. | Press Right -> avatar moves on screen within 100 ms. | HSO |
| H3 | No rubber-banding in normal play: in a 60 s walk around the map and along walls, the own avatar is never snapped back by more than 0.5 tile. | Scripted 60 s walk -> max correction ≤0.5 tile. | HSO |
| H4 | Other players move smoothly (interpolated): never jump more than 1 tile between frames except at respawn; shown within 1 tile of their server position. | Ben walks in a circle -> Ana sees a smooth path. | HSO |
| H5 | Consistency: every tag and pickup shown on one screen is shown on all; scoreboards at round end are identical. | 4 clients after a round -> identical tables. | HSO |
| H6 | Tag fairness under lag **[CH-16: A]**. the server checks a tag against positions as the tagger saw them (the tagger's round trip plus interpolation delay), rewinding at most 500 ms (bound, see I7): a target within 1.2 tiles on the tagger's screen at the moment of the press is tagged in ≥18 of 20 tries, also when the target is moving at full speed. | At L, Ben walks at 5 tiles/s past Ana; whenever Ben is 1.1 tiles from Ana on her screen Ana presses Space (20 tries, spaced past cooldown and protection) -> ≥18 tags. (Without rewind Ben would be ~1.5-2 tiles further on the server and most tries miss.) Same with Ben standing still -> ≥18 tags. | O,H / S |
| H7 | The server sends state ≥20 updates/s. | Count messages over 10 s -> ≥200. | HSO |

## I. Abuse limits (practice v10 and v13; each names one attacker alone and what others still get)

Unless stated, "others unaffected" means: the other connected players keep moving with the H2-H4 behaviour, and
a normal page load `GET /` from another address answers within 1 s.

| id | criterion | example | src |
|---|---|---|---|
| I1 | Connections per address: at most 4 open game connections (WebSocket) per IP, except loopback (127.0.0.0/8, ::1, the owner's own machine) which may hold up to 10, so all 8 players can play from tabs on one machine; at most 16 in total (8 seats + slack for waiting/refused). Held reconnect seats (CH-4 B/C) count toward their address's cap. Over a cap -> refused at once. Seats are first come: one non-loopback address can hold at most 4 of the 8. | One script opens 20 WebSockets from 192.168.1.50 -> the 5th onwards are closed within 1 s; a player from 192.168.1.51 can still join. 8 tabs on the server machine (localhost) -> all 8 join. | P |
| I2 | Silent or dropped clients: the server pings every 2 s; a connection that answers nothing for 10 s is closed and its seat freed (its row becomes "(left)"). Joining without ever sending a name holds no seat and is closed after 10 s. | Script joins, then stops reading and replying -> within 10-12 s its avatar is gone and an 8-full game has a free seat. | P, S |
| I3 | Values the client reports are not trusted: position, time, ping, score, item, tag target. The server uses only input direction and button presses and its own clock. | Message claiming `{"tags":99}` or a timestamp 10 s in the future -> no effect; tags unchanged. | P, O, S |
| I4 | Message size: any game message over 1 KB is dropped (not parsed). | Send a 64 KB frame -> dropped; sender's state unchanged; server alive. | O, P |
| I5 | Message rate (join messages also fall under I14): more than 60 input messages/s from one connection are dropped beyond 60; the sender cannot move faster than C1/E2 speeds by sending more. | Send 600 inputs/s for 5 s -> sender's speed on others' screens ≤5 tiles/s (7.5 with Speed). | O, P |
| I6 | Malformed messages: ignored; a connection sending more than 10 malformed messages in 10 s is disconnected. The server never crashes on any input. | Send 11 invalid-JSON frames in 2 s -> that socket is closed; others unaffected. | O, S, P |
| I7 | Grace and look-back bounds: any lag-compensation rewind (H6) is at most 500 ms regardless of the ping the client claims or shows; any reconnect window (CH-4) is at most 30 s and holds at most one seat per departed player, and held seats count toward 8 and toward I1. A reconnect token is ≥128 random bits issued by the server, valid only for that one held seat until the window ends, single use, and never derived from the name; a wrong token is treated as a malformed message (I6). | Client delays its own replies to look like 2 s ping -> tags are still checked against positions ≤500 ms old. Guessing tokens -> disconnected after 10 tries (I6), no seat taken. | P |
| I8 | WebSocket framing: a fragmented message whose total exceeds 1 KB, or more than 16 fragments, is dropped and the connection closed; a client that sends without reading has at most 1 MB queued to it, then is closed. Floods of zero-length frames do not raise others' update interval above 100 ms. | Send 100,000 zero-length continuation frames -> connection closed; other clients keep ≥20 updates/s; server memory back within 20 MB of before after 10 s. | P (v8) |
| I9 | Saved files: the server validates every save against G3/G5 itself (the editor's checks are not trusted); map save request body ≤100 KB (larger -> 413, nothing written); at most 1 save per second per address; at most 200 map files in total: at 200 a save under a new name is refused with "Map limit reached (200)" and nothing written, overwriting an existing name still works; names restricted per G3 so no path escapes `maps/`. When loading (server start, editor open, CH-14 list) a map file over 100 KB or invalid is skipped with a message naming it, never crashing; the map list returns names only, at most 200. | POST a 1 MB map -> 413; 20 saves in 1 s -> 1 accepted, others 429. POST a valid-looking body with 0 spawns, bypassing the editor -> refused, no file. 201st new name -> refused. A 5 MB file copied into `maps/` -> skipped with a message, server runs. | P, S |
| I10 | HTTP timeouts (slow-loris): request headers must arrive within 10 s and the whole request within 30 s, else the connection is closed; idle keep-alive connections closed after 5 s. | Open a socket to :8080, send one header byte every 5 s -> closed by 10-11 s; meanwhile `GET /` from another address answers within 1 s. | P (v13) |
| I11 | HTTP open-connection cap: at most 20 open HTTP connections per address (loopback included) and 100 in total; upgraded WebSockets count under I1, not here. More are refused while a normal request from another address still answers. | Open 200 idle TCP connections from 192.168.1.50 -> beyond 20 closed at once; `GET /editor` from 192.168.1.51 answers within 1 s. | P (v13) |
| I13 | HTTP sizes: URL ≤2 KB (else 414), all request headers together ≤16 KB (else 431), request bodies other than map saves ≤1 KB (else 413); the WebSocket upgrade is an HTTP request and falls under I10's 10 s header limit. | `GET /` with a 100 KB header -> 431, connection closed; server alive. | P (review R6) |
| I14 | Join churn: at most 5 join attempts per 10 s per address (more -> "Too many joins, wait", no seat); a round's scoreboard keeps at most 32 rows: beyond that the oldest "(left)" rows with score 0 are dropped first, then the oldest "(left)" rows. | Script joins and leaves 1000 times from one address -> at most 5 joins per 10 s succeed; scoreboard ≤32 rows; others unaffected. | P (review R4) |
| I12 | Name and field limits: name over 16 chars after trimming is rejected; control characters removed. | Name of 500 chars -> rejected with a message. | O, P |

## Out of scope

Internet hosting, matchmaking, NAT traversal, HTTPS; more than one game per server; accounts, passwords,
persistent profiles or rankings; chat, sound, music; mobile/touch, gamepads; AI bots in the shipped game;
packet-loss tolerance beyond what WebSocket/TCP gives; editor extras beyond G9 (CH-17 B) (tile art, layers, map
sharing beyond copying files); graphics beyond simple shapes and colours.

## Z. Resolved choices

Options not chosen were removed. "panel" = majority of panel-haiku, panel-sonnet, panel-opus
(artifacts/decision/panel.md); "user" = policy/approvals/criteria-ledger.yaml (approve: true).
Tuning points the interpreters differed on but that were not made choices (scoreboard 15 s vs 10 s, 30 vs 50 fps,
tag cooldown, shield length, score per item, item-spawn minimum) are listed with reasons in
artifacts/decision/review-fixes-1.md (R3).

| choice | chosen | by | chosen text | rows |
|---|---|---|---|---|
| CH-1 lag amount | A | panel (unanimous) | 150 ms one-way each direction (300 ms RTT), ±20 ms jitter. Ex: H2-H6 run with `--simulate-lag 150`. | L, H1 |
| CH-2 round start | A | user | auto: 5 s countdown when ≥2 present; after the 15 s scoreboard the next round auto-starts. Ex: Ben joins Ana -> countdown with no clicks. | B5 |
| CH-3 mid-round join | A | panel (unanimous) | play at once with 0 scores. Ex: Dee joins at 1:30 -> plays now. | B6 |
| CH-4 reconnect | A | user | none; a dropped player rejoins as new (old row "(left)"). | B9 (I1/I7 reconnect clauses have nothing to bound) |
| CH-5 base speed | A | panel | 5 tiles/s. Ex: hold Right 1 s -> 5 tiles. | C1 |
| CH-6 tag meaning | A | panel (unanimous) | free-for-all: anyone tags anyone with Space within 1.5 tiles, +1 per tag. Ex: Ana tags Ben and Cy in one round -> Ana 2. | D1-D4 |
| CH-7 tagged player | A | panel | vanishes, reappears at a random spawn 2 s later, then 2 s protected. Ex: Ben tagged -> gone 2 s, then blinking 2 s. | D2 |
| CH-8 item respawn | A | panel | 15 s. Ex: pickup at 2:30 -> new item at 2:15. | E1 |
| CH-9 item set | A | panel | Speed, Shield, Freeze (others within 4 tiles frozen 2 s). Ex: Ana takes Freeze next to Ben -> Ben cannot move 2 s. | E2 |
| CH-10 item use | A | panel (unanimous) | applied at once on pickup. Ex: walk over Speed -> faster now. | E3 |
| CH-11 live top-3 | A | panel | own score plus live top-3. Ex: HUD shows "1 Ana 4, 2 Ben 3, 3 Cy 1". | F5 |
| CH-12 map size | A | panel | 10-64. Ex: width 12 -> allowed. | G2 |
| CH-13 min spawns | A | panel | at least 2, players share spawns (G7). Ex: 2-spawn map with 6 players -> all placed. | G3, G7 |
| CH-14 who picks map | B | user | a lobby dropdown of valid maps in `maps/`, any player may change it between rounds, newly saved maps appear without restart. Ex: Ben picks `arena2` in the lobby -> next round on `arena2`. | G6, I9 |
| CH-15 who may save | B | user | saving only from the owner's own machine (localhost); other machines can open the editor but Save answers "Saving is only allowed on the host". Ex: LAN save -> refused, no file. | G8 |
| CH-16 lag compensation | A | panel (unanimous) | server rewinds ≤500 ms (H6 text). Ex: Ben walking at full speed, 1.1 tiles from Ana on her screen at L -> ≥18/20 tags. | H6, I7 |
| CH-17 editor undo | B | panel (majority, not product-defining) | undo/redo of at least 20 steps (Ctrl+Z / Ctrl+Y). Ex: draw 5 walls, Ctrl+Z -> they are gone. | G9 |
| CH-18 map file layout | A | panel (unanimous) | spawns as `S`/`I` characters in `tiles` (G5). | G5 |
