---
kind: decision
id: panel
role: intake
session: intake-2
refers_to: artifacts/criteria-ledger/draft-1.md (choices C1-C11)
---
# Panel tally on draft-1

Panelists (library/seed/panelist.yaml, told only the draft's path; votes are the
final messages in status/panel-*.json): panel-opus (claude-opus-5-5, $0.171),
panel-sonnet (claude-sonnet-5-5, $0.090), panel-haiku (claude-haiku-5-5, $0.005).
Votes were cast on draft-1 before the ledger review; any later change to a
choice's options is noted by the intake session that applies review fixes.

Rule (practice v3 step 1): the majority pick decides; a choice goes to the user
only if a majority marked it product_defining AND the picks were not unanimous.

| Choice | opus | sonnet | haiku | Majority pick | product_defining (T/F) | Outcome |
|---|---|---|---|---|---|---|
| C1 mid-round join | a T | a T | a T | a (join at once) | 3/0 | decided a (unanimous) |
| C2 scoring | a T | a T | a T | a (+1/s not It, +5/tag, item +1) | 3/0 | decided a (unanimous) |
| C3 lag level | a F | a F | a T | a (100 ms RTT ±20 smooth, 250 correct) | 1/2 | decided a |
| C4 map selection | b T | a F | a T | a (at server start) | 2/1 | **to the user** (split, majority product-defining) |
| C5 countdown | a F | b F | a F | a (3 s) | 0/3 | decided a |
| C6 grace | a F | a F | a T | a (15 s) | 1/2 | decided a |
| C7 fewer spawns than players | a T | b T | a T | a (share spawns, max 8) | 3/0 | **to the user** (split, product-defining) |
| C8 early end timing | b F | a F | b T | b (after the grace) | 1/2 | decided b |
| C9 It disconnects | a F | a T | a T | a (pass at once) | 2/1 | decided a (unanimous) |
| C10 invalid map save | a F | a T | a T | a (refused) | 2/1 | decided a (unanimous) |
| C11 editor undo | a T | a T | a T | a (Ctrl+Z/Ctrl+Y) | 3/0 | decided a (unanimous) |

To the user: C4 and C7 (the panel's majority pick is shown as the default).
