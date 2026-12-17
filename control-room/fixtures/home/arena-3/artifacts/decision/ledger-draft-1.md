---
kind: decision
id: ledger-draft-1
role: intake
session: intake-2
refers_to: artifacts/criteria-ledger/draft-1.md
---
# Agent decisions in ledger draft 1

Inputs: all three interpreters finished and wrote their files
(status/interp-opus.json $0.365, interp-sonnet.json $0.159, interp-haiku.json
$0.010; all `stop: success`). None failed, so all three are used.

Rule used: where interpreters disagree on **behaviour a player would see**, the
draft offers a choice (C1–C11) for the panel. Where they disagree only on a
**tuning number or convention** any reasonable value satisfies, the draft takes
the majority (or the median, if all three differ) and records it here. Where only
one interpreter raised a point, it is included if it makes the idea's own
promises testable, else left out.

| id | Point | Readings | Decision | Why |
|---|---|---|---|---|
| D-1 | Health endpoint | O `/health` JSON, H `/health` `ok`, S `/status` JSON | `/health` JSON with players, max, phase, map | Name 2 of 3; JSON lets the evaluator check counts (S, O). |
| D-2 | Clean Ctrl+C exit | S only | Included | Cheap, makes restarts in tests reliable. |
| D-3 | Duplicate names | O, H suffix; S "reject or suffix" | Suffix `Ann (2)` | All three accept suffixing. |
| D-4 | Item spot types | O, H generic spots; S typed spots | Generic spots, server picks type at random | 2 of 3; keeps editor to four tools. |
| D-5 | Item numbers | speed 1.5×/5 s (O,S) vs 1.4× (H); shield 8/10/3 s; respawn 15/15/10 s | 1.5× for 5 s; shield 8 s (median); respawn 15 s | Majority / median of tuning values. Points-item amount is tied to scoring, so it is in C2. |
| D-6 | Tag range, no-tag-back | range 1 tile (O,S) vs 24 px (H); cooldown 2/2/1.5 s | 32 px centre distance; 2 s | Majority. |
| D-7 | Round length | all 180 s; O,S configurable | 180 s, `ROUND_SECONDS` 30–600 | All agree on 180; configurability lets evaluators test in 60 s. |
| D-8 | Scoreboard contents and time | columns: tags (O,H), items (H); time 10/10/20 s; left players: always (O,H) vs only if ≥ half the round (S) | rank, name, score, tags, items; 10 s; left players always shown `(left)` | Majority; extra columns cost little. |
| D-9 | Tick rate | O 20 Hz; S 30 Hz sim, 20–30 snapshots; H 30 Hz | Fixed documented rate ≥ 20 Hz, snapshots ≥ 20 Hz | All three readings satisfy it; exact rate is the builder's tuning. |
| D-10 | Editor grid size | default 32×24 (O) / 40×30 (H); limits 10–100 (O) / 10–64 (S) | default 32×24, limits 10×10–64×64 | 32×24 at 32 px fits a laptop screen; 64 bounds the message size for 8 players. |
| D-11 | Map file format | rows of characters (O, S) vs coordinate lists (H) | rows of characters, versioned, documented | 2 of 3; hand-editable, as O asks. |
| D-12 | Server on invalid map | O exit at start; S refuse + fallback or exit if named; H skip and keep running | named explicitly → exit non-zero with reason; merely present in `maps/` → skipped with log | Combines all three without contradiction. |
| D-13 | Lag simulation tool | O devtools/tc/proxy; S proxy (devtools can't delay WS); H server flag | Product ships a documented lag tool | Needed so an evaluator can run criterion 47 at all; S is right that browser throttling misses WS frames. |
| D-14 | Ping display, "connection poor" | O only | Included | Lets a player and the evaluator see the lag level the game is at. |
| D-15 | Reconnect identity and look | token (O localStorage, S sessionStorage) vs rejoin by name (H); avatar stays frozen (O,H) vs removed (S) | browser token; avatar stays greyed, frozen, untaggable | 2 of 3 each; name-matching would let anyone take a slot. |
| D-16 | 8-player load, `npm test`, README | O / O,S / S | Included | They make "2 to 8 players" and "run it on my own computer" checkable. |
| D-17 | Port | 8080 (O,H) vs 3000 (S) | 8080 default, `PORT` overrides | Majority; all agree it is configurable. |
| D-18 | Base speed | 5 tiles/s (O) vs 200 px/s (S,H) | 200 px/s at 32 px tiles | Majority. |

Left out (raised by one interpreter only, not needed by the idea): H's map
picker as a separate join-page element is folded into C4(b); S's 5% packet-loss
criterion (WebSocket is TCP, so loss shows as latency already covered by C3);
H's 60-messages/s processing cap (criterion 34 tests the effect, not the number);
H's "instant start at 8" is kept inside C5(c).
