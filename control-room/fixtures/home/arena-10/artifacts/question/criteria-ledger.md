---
kind: question
id: criteria-ledger
role: intake
session: intake-3
refers_to: [artifacts/criteria-ledger/draft-2.md, artifacts/decision/panel.md]
answer_file: policy/approvals/criteria-ledger.yaml
---
# Approve the criteria ledger for the browser arena game

Draft ledger: `artifacts/criteria-ledger/draft-2.md` (criteria with examples, sections A-I; choices in section Z).

## Already decided by agents (no answer needed)
- Lag test level: 150 ms each way (300 ms round trip), built-in `--simulate-lag` option (CH-1 A).
- Free-for-all tag: Space tags anyone within 1.5 tiles, +1 per tag (CH-6 A); tagged player respawns after 2 s with 2 s protection (CH-7 A).
- Late joiners play at once (CH-3 A); speed 5 tiles/s (CH-5 A); items respawn after 15 s (CH-8 A).
- Items Speed, Shield, Freeze, used on pickup (CH-9 A, CH-10 A); live top-3 on the HUD (CH-11 A).
- Maps 10-64 tiles, ≥2 player spawns shared when short, spawns as characters in the tile grid (CH-12 A, CH-13 A, CH-18 A).
- Server-side lag compensation for tags, rewinding at most 500 ms (CH-16 A).
- Editor has undo/redo of at least 20 steps (CH-17 B).
- By intake: 3-minute rounds, 15 s scoreboard, 30 fps floor, 1 s tag cooldown, bundled default map, abuse limits I1-I14 (see artifacts/decision/review-fixes-1.md and ledger-draft-1.md).

## Your choices (the panel split on these; the recommended default is the panel majority)

**CH-2 How rounds start** (recommended: A)
- A: automatic. A 5 s countdown starts once 2 players are present; the next round starts by itself after the scoreboard. Ex: Ben joins Ana -> countdown, no clicks.
- B: Ready check. The countdown starts when everyone present has pressed Ready; after a round, everyone is back in the lobby. Ex: Ana is ready, Ben isn't -> no countdown until Ben presses Ready.
- C: any player presses Start (3 s countdown). Ex: Ben presses Start -> countdown for everyone.

**CH-4 Reconnect after a drop** (recommended: A)
- A: none. A dropped player rejoins as a new player with 0 points. Ex: Cy's Wi-Fi drops -> he rejoins with 0.
- B: within 10 s, the same browser gets back the same avatar and score. Ex: Cy drops for 5 s -> back with his 3 tags.
- C: as B, with a 30 s window.

**CH-14 Who chooses the map** (recommended: A)
- A: the owner names it when starting the server (`--map arena1`). Ex: to play `arena2`, the owner restarts the server.
- B: a lobby dropdown, which any player can change between rounds; newly saved maps appear without a restart. Ex: Ben picks `arena2` -> next round is on `arena2`.

**CH-15 Who may save maps from the editor** (recommended: B)
- A: any machine that can reach the server, within the abuse limits. Ex: a laptop on the LAN saves `lan1` -> the file is written.
- B: only the owner's own machine (localhost). Other machines can open the editor, but Save answers "Saving is only allowed on the host". Ex: a LAN laptop tries to save -> refused, no file.

## How to answer
Write `policy/approvals/criteria-ledger.yaml`, for example:
```yaml
CH-2: A
CH-4: A
CH-14: A
CH-15: B
approve: true
notes: ""   # optional: anything in draft-2 you want changed
```
