---
kind: brief
id: brief-1
role: intake
session: intake-1
refers_to: artifacts/idea/idea.md (as given at run start)
---
# Brief: small online multiplayer arena game

## Goals
- A browser game for 2 to 8 players in one match: top-down map, players move, pick up items, and tag each other.
- A round lasts a few minutes and ends with a scoreboard.
- A game server holds the authoritative game state; browser clients send input and render what the server says.
- A level editor in which the user draws maps and saves them so the server can load them.
- Play stays acceptable with some network lag (e.g. tens to a couple of hundred ms).
- Everything (server, client, editor) runs on the user's own computer.

## Users
- The user (host): runs the server locally, makes maps in the editor, plays.
- Up to 7 other players joining from browsers (same machine or reachable network).

## Out of scope (unless the ledger decides otherwise)
- Accounts, login, persistent profiles, matchmaking across the internet, hosting/cloud deployment.
- Monetisation, chat moderation, anti-cheat beyond the server being authoritative.
- Mobile-native apps; sound and polished art are not required.

## What done means
- One documented command (or a few) starts the server locally; opening the client URL in 2-8 browser tabs lets players join one match, move, pick items up, tag each other, and see a scoreboard when the round timer ends.
- The editor can draw a map, save it, and the server can load that saved map for a round.
- With artificial lag added, the game remains playable (inputs take effect, movement stays smooth, the server's state wins).
- Every approved ledger criterion has a passing verdict from an evaluator who built nothing.
