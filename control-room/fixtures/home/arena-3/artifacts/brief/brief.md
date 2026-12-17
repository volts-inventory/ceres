---
kind: brief
id: brief-1
role: intake
session: intake-1
refers_to: artifacts/idea/idea.md (as of 2026-11-18)
---
# Brief: browser arena game (run "arena")

## Goal
A small online multiplayer arena game, played in a web browser, that the user
runs entirely on their own computer. Three parts:
1. **Game server** - holds the authoritative game state (positions, items, tags,
   scores, round clock); clients only send inputs and render what the server says.
2. **Browser client** - joins a game, moves a player around a top-down map, picks
   up items, tags other players, shows the end-of-round scoreboard.
3. **Level editor** - the user draws maps and saves them so the server can load them.

## Users
- The user (host): starts everything locally, draws maps in the editor, plays.
- 2 to 8 players in browsers (the host's machine, or others on the same network
  reaching it), each in their own tab/window.

## What the idea fixes
- 2 to 8 players per game; top-down map; movement, item pickups, tagging.
- A round lasts "a few minutes" and ends with a scoreboard.
- Server holds the real state (server-authoritative).
- Levels drawn in an editor, saved, and loadable by the server.
- Stays playable with "a bit of" network lag (implies client-side smoothing such
  as prediction/interpolation; exact tolerance is open).
- Runs locally on the user's computer; no hosted services required.

## What the idea leaves open (for interpreters and the panel)
Tagging rules (who is "it", what a tag does, how scoring works), what items do,
round length, lobby/join flow, map format and editor tools, how many lag ms count
as "a bit", reconnect behaviour, what happens below 2 or above 8 players.

## Out of scope (unless the ledger adds it)
Accounts, persistence of player profiles, matchmaking across the internet,
hosting/deployment to cloud, mobile/touch controls, sound/music, anti-cheat
beyond server authority, monetization.

## What done means
On the user's machine, from the repo's documented commands, with no network
access beyond localhost/LAN: the server starts; 2-8 browser clients join one
game and play a round to a scoreboard; a map drawn and saved in the editor is
loaded by the server and played on; play stays smooth under simulated added lag
of the size the ledger fixes. Each of these is an approved ledger criterion with
an example an evaluator can run.
