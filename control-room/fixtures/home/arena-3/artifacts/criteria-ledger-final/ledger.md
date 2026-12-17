---
kind: criteria-ledger-final
id: ledger
role: intake
session: intake-4
derived_from: artifacts/criteria-ledger/draft-2.md (approved as written, with the user's picks C4 = a, C7 = a applied; notes empty, so no other change)
approval: policy/approvals/criteria-ledger.yaml (approve: true, C4: a, C7: a, notes: "", 2026-11-18)
refers_to: artifacts/idea/idea.md (2026-11-18), artifacts/brief/brief.md (brief-1)
sources: artifacts/interpretation/interp-opus.md (O), interp-sonnet.md (S), interp-haiku.md (H)
decisions: artifacts/decision/ledger-draft-1.md (D-1..D-18), artifacts/decision/panel.md (C1-C11 votes), artifacts/decision/ledger-draft-2.md (review fixes, D-19..D-22)
frozen: true
---
# Criteria ledger (final, approved): browser arena game (run "arena")

**Assumption to check:** the idea says players "tag each other" without saying
how. All three interpreters independently read it as classic **It tag** (one
player is It; touching someone passes It; you score while not It). This ledger
is built on that reading. If you meant something else (e.g. everyone tags
everyone for points), say so in `notes`.

Tags after each criterion name the interpreters it comes from: O = interp-opus
(idea only), S = interp-sonnet, H = interp-haiku. "D-n" names an agent
decision in `artifacts/decision/ledger-draft-1.md` or `ledger-draft-2.md`; "P-Cn"
names a choice the panel settled (`artifacts/decision/panel.md`), now written
in as a criterion. Section B records the user's picks for C4 and C7, which are
applied in the criteria that depend on them.

Defaults used in examples: server at `http://localhost:8080` (HTTP + WebSocket
on one port), game page `/`, editor `/editor`, tile = 32 px, base speed
200 px/s, round 180 s. "Tab" = one browser tab joined as one player.

## A. Criteria

### Starting locally
1. **One command starts it all.** (O S H) Start: fresh clone, install done per
   README, no internet. Action: run the documented start command (e.g.
   `npm start`). Expected: within 10 s the terminal prints the URL
   (`http://localhost:8080`) and the loaded map name; the process keeps running;
   `curl -i http://localhost:8080/` returns 200 with HTML.
2. **Port is configurable; busy port fails clearly.** (O S H) `PORT=9090 npm start`
   serves on 9090 and prints that URL. If the port is in use, the process exits
   non-zero within 5 s with a message naming the port (no hang).
3. **Same server serves the client and the editor.** (O S H) `/` shows a name box
   and a Join button; `/editor` shows the editor (criterion 37). No browser
   console errors.
4. **LAN play.** (O S H; D-21) The server listens on all interfaces and its start
   line prints the LAN URL(s) as well (e.g. `http://192.168.1.20:8080`). Opening
   that LAN URL loads the same page and that player joins the same game as a
   `localhost` tab. Checked from another device on the LAN if one is available;
   otherwise from a tab on the host using the LAN address (which proves the
   server is not bound to loopback only).
5. **Nothing remote.** (O S H) With only loopback/LAN available, every criterion
   here works; the browser's network panel shows requests only to the server
   (no CDN scripts or fonts).
6. **Health endpoint.** (O H; S `/status`; D-1, D-19) `GET /health` returns 200 JSON
   with at least `players`, `max` (8), `phase`
   (`waiting|countdown|playing|scoreboard`), `map`, `tick` (server ticks simulated
   since start) and `tickRate` (Hz). Example: idle server →
   `{"players":0,"max":8,"phase":"waiting","map":"default","tick":4210,"tickRate":30,...}`;
   two requests 10 s apart differ in `tick` by `10 × tickRate` (±5%).
7. **Clean shutdown.** (S; D-2) Ctrl+C closes sockets and exits 0 within 3 s.
7a. **Debug readout for checking.** (review; D-19) Pressing `F3` in the game tab (or
   opening `/?debug=1`), documented in the README, shows a text overlay with: own
   position as rendered and as last received from the server (px and tile), each
   other player's rendered position, current ping (ms), last snapshot age (ms),
   snapshots received per second, frame time (ms), server tick, and the active
   item effects with seconds left. The same values are readable from the console as
   `window.__arenaDebug`. Criteria below that measure positions, timings or ping
   are checked with this readout. It is off by default and changes nothing in play.

### Joining and player counts
8. **Join with a name.** (O S H) Start: server running, empty. Action: tab A types
   `Ann`, clicks Join. Expected: A sees the arena with own avatar labelled `Ann`, a
   HUD showing `1/8 players` (max 8 on every map, C7) and `Waiting for at least 2 players`; no round timer runs.
9. **Names.** (O S H; D-3) Names are 1–16 characters after trimming; empty is
   refused with a message on the page. A duplicate is accepted with a suffix:
   second `Ann` shows as `Ann (2)`; scoreboard names are unique.
10. **One player never plays a scored round.** (O S H) Ann alone for 60 s: still
    "Waiting for at least 2 players", no timer, no score change; Ann may walk around.
11. **Two players start a round.** (O S H; P-C5) Start: Ann waiting. Action: tab B
    joins as `Ben`. Expected: both tabs show a 3 s countdown (`3, 2, 1`), then the
    round timer starts at `3:00` on both; each player is on a different spawn.
11a. **Leaving during the countdown.** (review; D-20) If, during the countdown,
    fewer than 2 players remain connected, the countdown stops and every tab
    shows `Waiting for at least 2 players` again; no round starts and no score
    changes. Example: Ann and Ben in countdown at `2`, Ben closes his tab → within
    1 s Ann sees waiting; Ben reopens → a new 3 s countdown starts. A player who
    joins during the countdown is in the round that follows.
12. **Up to 8** (on any valid map; extra players share spawns, C7 and criterion 19). (O S H) 8 tabs joined: every tab shows all 8 avatars with distinct
    colours and names, `8/8`; `/health` reports `"players":8`.
13. **The 9th is refused.** (O S H) Start: 8 joined. Action: a 9th tab clicks Join.
    Expected: within 2 s the 9th sees `Game is full (8/8)` and is not on the map; the
    other 8 still show `8/8` and nothing changes for them; the server answers the
    join with an error message (e.g. `{"type":"error","code":"full"}`) and closes
    the socket. After one player leaves for good, the 9th's new Join succeeds.
14. **Joining while a round runs.** (O S; P-C1) The newcomer joins at once at a free
    spawn with score 0 and plays the rest of the round. Example: round at 1:30
    left, 3 players; Dan joins → Dan's avatar appears within 1 s in every tab, HUD
    `4/8`, Dan's score 0; Dan can be tagged and scores from then on; Dan appears on
    this round's scoreboard.

### Movement and map
15. **Keyboard movement.** (O S H) WASD and arrow keys both move. Holding `D` for 1 s
    moves the avatar 200 px (±10%, read from the debug readout, 7a) right in its own tab and in every other tab;
    releasing stops it within 100 ms. Holding `W`+`D` for 1 s covers ~200 px of
    straight-line distance (not ~283): diagonals are normalised.
16. **Walls block, with sliding.** (O S H) Avatar 2 tiles left of a wall, hold `D`
    2 s: it stops flush with the wall, never overlaps it or appears beyond it, in
    any tab. Holding `D`+`W` against the wall slides it upward along the wall.
17. **Map edges block.** (O S H) Even a map with no border walls cannot be left; no
    server snapshot ever has a position outside the map.
18. **Players pass through each other.** (O S H) Walking into another avatar has no
    effect except a tag (criterion 24).
19. **Spawns.** (O S H) At round start players appear on distinct spawn tiles, never
    in a wall. With more players than spawns (C7), players share spawns and max
    players stays 8: each extra player is placed on the nearest free floor tile to
    a spawn (spiral search outward), never in a wall, never on the same tile as
    another player. Example: map with 2 spawns, 5 players join → all 5 appear
    within 1 s at round start, HUD `5/8`, `/health` `"max":8`; every avatar is on a
    floor tile within 3 tiles of a spawn and no two share a tile. Pass if all of
    that holds; fail if anyone is refused, in a wall, or stacked on another player.
20. **Others' movement is visible and smooth.** (S H) On localhost with no added lag,
    tab B sees A's movement within 150 ms (debug readout: B's rendered position of A
    starts changing; snapshot age < 150 ms) and with no jumps larger than one tick's
    movement.

### Items
21. **Items on item spots.** (O S H; D-4) A map's item spots each hold one item at
    round start, visible in every tab within 1 s. The server picks each item's type
    at random from the set below.
22. **Pickup by walking over.** (O S H) Ann walks onto an item: it vanishes in every
    tab within 200 ms (localhost; snapshot age in the debug readout) and Ann's HUD shows the effect and its seconds
    left. If two players reach it in the same tick exactly one gets it (server
    decides). The spot gets a new item 15 s (±1 s) later (D-5).
23. **The item set: speed, shield, points.** (O S H; D-5)
    - **Speed:** 1.5× speed for 5 s. Holding `D` for 1 s covers ~300 px, not 200;
      HUD counts 5→0.
    - **Shield:** the next tag against the holder within 8 s does nothing and uses
      up the shield; a visible ring shows on the avatar in all tabs. (Tag outcome
      per criterion 26.)
    - **Points:** instant +1 score bonus (P-C2), shown as floating `+1`.
    Effects apply on pickup; no inventory or use key. Picking up the same type again
    restarts its timer instead of stacking; different types coexist.

### Tagging and scoring
24. **"It" tag.** (O S H) At round start the server picks one player at random to be
    **It**, shown in every tab with a red outline and `IT` over the avatar. It tags
    by contact: when the server's positions put It's centre within 32 px (1 tile) of
    another player's centre (D-6), that player becomes It and the old It does not,
    in all tabs within 200 ms on localhost. Ann sees `You tagged Ben`.
25. **No tag-back for 2 s.** (O S H; D-6) After Ann tags Ben, Ben cannot tag Ann for
    2 s: touching at t+1 s does nothing; at t+2.1 s it tags.
26. **Shield blocks a tag.** (O S H) Ben is shielded, Ann (It) touches him: the shield
    ring vanishes, Ann stays It, nobody gets a tag bonus. For the next 2 s Ann
    cannot tag Ben (so the broken shield isn't followed by an instant tag); Ann can
    still tag anyone else. Example: shield breaks at t; Ann touches Ben at t+1 s →
    nothing; at t+2.1 s → Ben becomes It.
27. **Scoring.** (O; P-C2) +1 per whole second not It; +5 to the tagger per tag;
    points item +1. Example: 180 s round, Ben never It, no tags, no items → 180
    (±1); Ann It for 30 s total and made 2 tags → 150 + 10 = 160. Scores are shown live on the HUD as a sorted list,
    updated within 200 ms of a change; only the server computes them.

### Round and scoreboard
28. **Round length.** (O S H; D-7) 180 s by default, shown counting down from `3:00`,
    ended by the server's clock; two tabs' timers differ by ≤ 1 s. Settable at start
    (`ROUND_SECONDS=60 npm start` → timer starts at `1:00`; round lasts 60 ±1 s);
    allowed 30–600.
29. **Scoreboard.** (O S H; D-8) At `0:00` every tab shows within 1 s an overlay of
    every player who played the round, sorted by score descending: rank, name,
    score, tags made, items picked; the winner is highlighted; ties share a rank
    (scores 30,25,25,10 → ranks 1,2,2,4). Players who left show as `Ann (left)` with
    the score they had. Movement input is ignored while it shows.
30. **Next round.** (O S H; D-8) The scoreboard shows 10 s with a visible countdown.
    Then, if ≥ 2 players are connected, the next round starts (3 s countdown,
    same map: the map is fixed at server start, C4), scores reset to 0, a new random It. With fewer
    than 2, the game returns to waiting. Nothing is kept across rounds or restarts.
31. **Dropping below 2 mid-round.** (O; P-C8; D-20) A player counts as **present**
    while connected or within their reconnect grace (49). The round ends early with
    the scoreboard (reason `not enough players`), then waiting, only when fewer than
    2 players are present, i.e. once a disconnected player's grace runs out without
    them returning. Example: Ann and Ben playing, Ben's tab closes → Ann keeps
    playing (Ben frozen, greyed) for up to 15 s; Ben back at 10 s → the round
    continues; Ben not back → at 15 s (±1 s) Ann sees the scoreboard. So a reload in
    a 2-player round does not end it (consistent with 48 and 49).

### Server authority
32. **Clients send only input.** (O S H) In devtools' WS frames, client→server frames
    are only join, input (direction state, with a sequence number) and ping.
    Positions, scores, It status and items appear only in server→client frames.
33. **Forged state is ignored.** (O S H) From the console or `wscat`, send
    `{"type":"state","x":0,"y":0,"score":9999}`, `{"type":"score","value":999}`,
    `{"type":"tag","target":"<Ben's id>"}` or a pickup claim. Expected: no tab shows a
    changed position, score, It or item; the server stays up; next snapshots show
    the sender only where its inputs could have taken it.
34. **Input flooding and oversize vectors don't speed you up.** (O S H) A script sends
    1000 inputs/s, or a direction vector `(50,50)`: over 2 s of server positions the
    avatar moves ≤ 200 px/s (300 with speed). Excess inputs are dropped or clamped.
35. **Malformed messages don't hurt others.** (O S H) Non-JSON, unknown types, or a
    1 MB frame: the server stays up (`/health` is 200 afterwards), other tabs keep
    playing; the sender may be disconnected.
36. **Fixed tick.** (O S H; D-9) The server simulates at a fixed documented rate of at
    least 20 Hz and sends state snapshots to each client at ≥ 20 Hz. Counted over
    10 s in devtools or the debug readout, one client receives ≥ 190 state frames;
    `/health`'s `tick` advances at the documented rate (criterion 6).

### Level editor and maps
37. **Editor.** (O S H; D-10) `/editor` shows a tile grid (default 32×24, settable
    from 10×10 to 64×64) with tools **wall**, **floor/erase**, **spawn**, **item spot**.
    Click or drag paints: select wall, drag across tiles (2,2)→(10,2) → 9 wall
    tiles appear. It looks like the game's top-down view.
38. **Save.** (O S H) Draw a map, type `ring`, click Save: the page says
    `Saved ring` and `maps/ring.json` exists in the project folder. Saving an
    existing name asks `Overwrite?` first. Names match `[a-z0-9_-]{1,32}`: `../evil`
    is refused and nothing is written outside `maps/` (an HTTP save of that name
    gets a 400).
39. **Documented, hand-editable format.** (O S; D-11) The README documents the JSON:
    `version`, `name`, `width`, `height`, `rows` (strings: `#` wall, `.` floor,
    `S` spawn, `I` item spot). A map written by hand following the doc loads like an
    editor-made one.
40. **Reopen in the editor.** (O S) The editor lists saved maps; opening `ring`
    redraws exactly the saved tiles, spawns and item spots.
41. **Validation.** (O S H) A map is invalid if: not valid JSON or missing fields;
    rows of unequal length or unknown characters; size outside 10×10–64×64; fewer
    than 2 spawns; a spawn with no floor path to the other spawns. In the editor
    (P-C10), Save on an invalid map is refused: it shows the reasons and writes
    nothing (one spawn, Save → `map needs at least 2 spawn points`, no file). The server: started with an invalid
    map named explicitly → exits non-zero with the reason (`maps/bad.json` = `{`,
    `--map bad` → `invalid map bad: not valid JSON`); an invalid file merely present
    in `maps/` is skipped with a log line naming it and the reason, and the server
    keeps running (D-12).
42. **The server plays a saved map.** (O S H) After saving `ring`, start the server with it
    (C4): `npm start -- --map ring` (or `MAP=ring`); changing map means restarting
    the server. The start line says `map: ring`, `/health` says `"map":"ring"`, and
    the game page has no map picker; to play `arena2`, stop the server and start it
    with `--map arena2`. Expected: the start line names `ring`; the arena matches the
    editor drawing tile for tile; walls block where drawn; players spawn on drawn
    spawns; items sit on drawn item spots.
43. **Bundled default map.** (O S) A valid default map ships and is used when no map
    is chosen, so 2–8 players can play without the editor.
44. **Editor undo.** (S H; P-C11) Ctrl+Z undoes the last stroke (at least one level;
    a drag is one stroke), Ctrl+Y redoes. Example: drag 9 wall tiles, Ctrl+Z → all 9
    gone; Ctrl+Y → back.

### Network lag
45. **Lag can be simulated with a documented command.** (S H; D-13) The product ships
    a way to add delay to every message in both directions (e.g.
    `npm run lag-proxy -- --rtt 100 --jitter 20` that clients connect through, or a
    server flag `--added-latency-ms 50`), documented in the README. (Browser
    throttling does not delay WebSocket frames, so it doesn't count.)
46. **Ping display.** (O; D-14) The HUD (and the debug readout) shows the current round-trip time in ms,
    refreshed ≥ once a second; on localhost with no added lag it shows < 20 ms;
    with the lag tool at the required level it shows that level ±20 ms. Above
    1000 ms it shows `Connection poor`.
47. **Smooth at the required lag.** (O S; P-C3) With the lag tool at 100 ms added
    round trip and ±20 ms jitter (ping HUD ~100 ms), all of these hold, timings
    read from the debug readout (7a):
    (a) own avatar starts moving within 50 ms of the key press (client-side
    prediction), with no visible wait for the round trip;
    (b) other avatars move without stalls > 100 ms and no jumps > 1 tile over 30 s
    of continuous movement (interpolation);
    (c) walking into a wall never shows the avatar through it and snapping back by
    more than 8 px (0.25 tile);
    (d) once everyone stops for 1 s, every tab shows each avatar on the same tile;
    (e) a tag made when avatars visibly touch on the It player's screen counts in
    at least 9 of 10 attempts; the server decides using its own positions.
48. **Correct at the stress lag.** (O; P-C3) With the lag tool at 250 ms added round
    trip: a full round completes with no
    disconnect, every tab shows the same final scoreboard, no crash; smoothness may
    degrade.

### Disconnects and reconnects
49. **Reconnect keeps your place.** (O S H; D-15, D-21; P-C6) Ann (score 40) reloads
    her tab, or her connection is cut by the lag tool's documented disconnect
    switch (e.g. stopping and restarting the proxy) — not browser "offline" mode,
    which may not close an open WebSocket. Other tabs show her avatar greyed, frozen and untaggable,
    marked `(reconnecting)`. If she is back within the 15 s grace, she
    is in the same round, same name, score ≥ 40, without retyping her name: a token
    kept in the browser identifies her (matching by name alone is not enough).
    When the connection is cut and restored (not reloaded), the client reconnects by
    itself within 3 s of it returning. Example: offline at t=60 s, back at t=74 s →
    restored; back at t=76 s → fresh player (50).
50. **Gone after the grace.** (O S H) After the grace, her avatar vanishes from all
    tabs, the count drops (`3/8`→`2/8`), her slot is free; she stays on this round's
    scoreboard as `(left)`; a later join is a fresh player with score 0.
51. **If It disconnects.** (S; P-C9) It passes at once to a random connected player.
    Example: Ann (It) disconnects → within 1 s every tab shows Ben as It; if Ann
    returns within the grace she is not It.
52. **Server restart.** (O S H) Stop the server with clients open: each shows
    `Disconnected from server, retrying` within 5 s and retries every ≤ 2 s; when the
    server is back they rejoin a fresh game; no round state survives.

### Quality
53. **8-player load.** (O; D-16) 8 clients (tabs or a documented bot script) moving
    constantly for a full round: the tick stays at its rate ±5%, the round ends on
    time, no client disconnects.
54. **Offline automated tests.** (O S; D-16) `npm test` (or the documented command)
    runs offline and exits 0.
55. **README.** (S; D-16) Prerequisites, install, start, URLs, editor use, choosing a
    map, simulating lag, running tests; following it literally on a clean machine works.

## B. The user's choices (applied)

The panel settled C1–C3, C5, C6 and C8–C11 (written in above as P-Cn; tally in
`artifacts/decision/panel.md`). The user picked these two
(`policy/approvals/criteria-ledger.yaml`):

**C4. How the server's map is chosen: at server start (a).**
`npm start -- --map ring` (or `MAP=ring`); changing map means restarting the
server. Example: start with `--map ring` → start line says `map: ring`,
`/health` says `"map":"ring"`; the game page has no map picker; to play
`arena2`, stop the server and start it with `--map arena2`.

**C7. A map with fewer spawns than players: players share spawns; max players
stays 8 (a).** Each extra player is placed on the nearest free floor tile to a
spawn (spiral search outward), never in a wall, never on the same tile as
another player. Example: map with 2 spawns, 5 players join → all 5 appear within
1 s at round start, HUD `5/8`, `/health` `"max":8`; every avatar is on a floor
tile within 3 tiles of a spawn and no two share a tile. Pass if all of that
holds; fail if anyone is refused, in a wall, or stacked on another player.

## C. Out of scope
Accounts and passwords; persistent profiles, stats or leaderboards; internet
matchmaking, hosting, cloud or container deployment; several rooms per server
(one game per server); spectator mode and join queues; chat and voice;
mobile/touch, gamepad, mouse aiming; sound and music; polished art (simple shapes
and colours suffice); anti-cheat beyond server authority; HTTPS; AI bots as a
player feature (a test-bot script is fine); online map sharing; game modes other
than It tag; monetization.
