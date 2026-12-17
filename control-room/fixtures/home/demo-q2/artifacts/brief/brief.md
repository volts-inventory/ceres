---
kind: brief
id: brief-1
role: intake
session: intake-1
refers_to: artifacts/idea/idea.md
---

# Brief: browser arena game for 2-8 players

## Goals
- A small online multiplayer arena game played in a web browser by 2 to 8 players at once.
- Top-down view of a map; each player moves around it, picks up items, and tags other players.
- A round lasts a few minutes and ends with a scoreboard shown to every player.
- Three parts:
  1. **Game server** - holds the authoritative game state (positions, items, tags, scores, round clock); clients cannot override it.
  2. **Browser client** - joins a game, shows the map and players, sends the player's input, shows the scoreboard.
  3. **Level editor** - the user draws maps and saves them; the server can load a saved map and play rounds on it.
- Stays playable with some network lag (movement still feels responsive and the game state stays consistent for everyone).
- Everything runs on the user's own computer: no cloud services, no accounts with outside providers, no internet needed at play time.

## Users
- The owner (runs the server on their computer, draws maps in the editor).
- 2 to 8 players, each in their own browser, on the same machine or reaching the owner's machine over a network.

## Out of scope (unless the ledger says otherwise)
- Hosting, matchmaking across the internet, user accounts, persistent player profiles or rankings across sessions.
- Mobile app builds, sound design, monetisation, chat.
- Anti-cheat beyond the server being authoritative and enforcing the ledger's abuse limits.

## What done means
- The owner can start the server and open the client and editor locally with documented commands, offline.
- 2 to 8 browsers can join one game, move, pick up items, tag each other; a round ends on its timer with a scoreboard everyone sees.
- A map drawn and saved in the editor can be loaded by the server and played.
- With added network delay (amount fixed in the ledger) the game stays playable as the ledger defines.
- Every approved ledger criterion has a passing verdict from an evaluator that did not build it.
