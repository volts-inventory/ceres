---
kind: question
id: criteria-ledger
role: intake
session: intake-3
refers_to: artifacts/criteria-ledger/draft-2.md
answer_file: policy/approvals/criteria-ledger.yaml
---
# Please approve the criteria ledger for "arena" (one question)

**Draft to approve:** `artifacts/criteria-ledger/draft-2.md` (57 criteria: how to
start it, joining 2–8 players, movement, items, It tag and scoring, rounds and
scoreboard, server authority, the level editor and map files, lag, reconnects,
tests and README).

**One assumption to check:** all three interpreters read "tag each other" as
classic **It tag** (one player is It; touching someone passes It; you score while
not It). If you meant something else, say so in `notes`.

## What agents already decided (no action needed)
- Point-by-point readings where the interpreters differed on tuning or
  convention (port 8080, `/health`, item set speed/shield/points, 2 s no tag-back,
  180 s rounds, map format, lag tool, ...): `artifacts/decision/ledger-draft-1.md`.
- A three-model panel decided by majority (`artifacts/decision/panel.md`):
  join mid-round at once; score +1/s not It, +5 per tag, points item +1; "a bit of
  lag" = smooth at 100 ms round trip, correct at 250 ms; 3 s countdown; 15 s
  reconnect grace; a round ends early only after a disconnected player's grace
  runs out; if It disconnects It passes at once; the editor refuses to save an
  invalid map; Ctrl+Z/Ctrl+Y undo.
- Review fixes (debug readout for testing, countdown leave rule, clearer test
  methods): `artifacts/decision/ledger-draft-2.md`.
  Item spots are generic (the server picks the item type); say so in `notes` if you
  want to place specific item types in the editor.

## Choices left to you (the panel split and called them product-defining)

**C4. How the server's map is chosen.** Default **a** (panel 2–1).
- **a** At server start. `npm start -- --map ring` → the start line says
  `map: ring`; the game page has no map picker; to play another map you restart
  the server with a different `--map`.
- **b** In the lobby. Save `ring` in the editor, reload the join page → `ring` is
  listed; the first player picks it, the round plays on `ring`; between rounds a
  player can pick `arena2` and the next round plays there, no restart.

**C7. A map with fewer spawn points than players.** Default **a** (panel 2–1).
- **a** Players share spawns; up to 8 can always join. Map with 2 spawns, 5 players
  → all 5 play, placed on free floor next to the spawns (never in a wall, never on
  the same tile).
- **b** The spawn count caps the game. Map with 4 spawns → the 5th player sees
  `Game is full (4/4)`.

## How to answer
Write `policy/approvals/criteria-ledger.yaml`:

```yaml
approve: true
C4: a        # a or b
C7: a        # a or b
notes: ""    # optional: any change you want (e.g. a different tag model)
```

When the file appears, an intake session starts by itself, writes the final
ledger (draft-2 with your picks applied exactly), and starts the build.
