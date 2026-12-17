---
kind: decision
id: panel-1
role: intake
session: intake-3
refers_to: artifacts/criteria-ledger/draft-1.md choices CH-1..CH-18 (unchanged in draft-2)
---
# Panel tally (panel-haiku, panel-sonnet, panel-opus; all three finished, votes = final messages in /aule/status/panel-*.json)

Rule: a choice goes to the user only if a majority marked it product_defining (PD) AND the picks were not unanimous.
Otherwise the majority pick is applied as an agents' decision.

| choice | haiku | sonnet | opus | majority | PD marks (H/S/O) | to user? |
|---|---|---|---|---|---|---|
| CH-1 lag amount | A | A | A | A | Y/N/Y | no (unanimous) |
| CH-2 round start | A | A | B | A | Y/Y/Y | **yes** |
| CH-3 mid-round join | A | A | A | A | Y/Y/Y | no (unanimous) |
| CH-4 reconnect | A | A | B | A | Y/N/Y | **yes** |
| CH-5 base speed | A | A | A | A | N/N/N | no |
| CH-6 tag meaning | A | A | A | A | Y/Y/Y | no (unanimous) |
| CH-7 tagged player | A | A | A | A | Y/N/N | no |
| CH-8 item respawn | A | A | A | A | N/N/N | no |
| CH-9 item set | A | A | A | A | Y/N/N | no |
| CH-10 item use | A | A | A | A | Y/Y/N | no (unanimous) |
| CH-11 live top-3 | A | A | A | A | Y/N/N | no |
| CH-12 map size | A | A | A | A | N/N/N | no |
| CH-13 min spawns | A | A | A | A | Y/N/N | no |
| CH-14 who picks map | A | A | B | A | Y/Y/Y | **yes** |
| CH-15 who may save | B | A | B | B | Y/N/Y | **yes** |
| CH-16 lag compensation | A | A | A | A | Y/Y/Y | no (unanimous) |
| CH-17 editor undo | A | B | B | B | N/Y/N | no (majority not PD) |
| CH-18 map file layout | A | A | A | A | N/N/N | no |

Applied as agents' decisions: CH-1 A, CH-3 A, CH-5 A, CH-6 A, CH-7 A, CH-8 A, CH-9 A, CH-10 A, CH-11 A, CH-12 A,
CH-13 A, CH-16 A, CH-17 **B** (undo/redo ≥20 steps), CH-18 A.
Sent to the user: CH-2, CH-4, CH-14, CH-15 (panel majorities A, A, A, B, shown as the recommended default).

Note: CH-16 A's rewind cap is 500 ms in draft-2 (review R2), not the 200 ms the panel read; the option's
substance (bounded server rewind vs none) is the same and the vote was unanimous, so it stands.
