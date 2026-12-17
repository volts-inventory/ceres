---
kind: decision
id: ledger-draft-2
role: intake
session: intake-3
refers_to: artifacts/criteria-ledger/draft-2.md (from draft-1, unchanged); review artifacts/review/ledger-1.md (ledger-review-1, sonnet)
---
# Review fixes and panel picks applied in draft-2

Intake's role cannot read `artifacts/review/`; the findings were taken from
ledger-review-1's final message (`status/ledger-review-1.json`, field `final`),
which lists all 12 (2 blocking, 10 minor).

## Panel picks written in as criteria (artifacts/decision/panel.md)
C1a → 14; C2a → 23 (points +1), 27; C3a → 47, 48; C5a → 11, 30; C6a → 49;
C8b → 31; C9a → 51; C10a → 41; C11a → 44. Marked `P-Cn`. Only C4 and C7 stay open.

## Findings
| # | Finding | Applied? | What / why |
|---|---|---|---|
| B1 | Positions, frame times, ping not observable in a canvas client (15, 20, 22, 46, 47) | Applied | New 7a debug readout (`F3` / `?debug=1`, `window.__arenaDebug`) and `tick`/`tickRate` in `/health` (6, 36). D-19. |
| B2 | C8(a) ends a 2-player round on a reload, contradicting 48/49 | Applied | Panel picked C8b; 31 now defines **present** = connected or in grace, with the example. D-20. |
| M | C3 credits S with 250 ms (S said 200) | Applied by removal | C3 is decided (a: 100 ms / 250 ms), so the option text is gone; 47/48 cite O S for smooth and O for 250. Panel's pick unaffected (both O and S favour ~100 ms smooth). |
| M | C9(b) credited H and invented "nobody is It" | Applied by removal | Panel picked C9a (S); option (b) no longer in the ledger. The panel voted with (b) as written; its pick of (a) was 3/3, so a fairer (b) would not change it. |
| M | C5, C6 are number disagreements and should be settled by the draft's own rule | Partly | C6: rule gives 15 s (majority) = panel pick. C5: the median rule would give 5 s; the panel (which voted after) chose 3 s by majority. Kept 3 s: the panel decides choices it was given, both values are tuning, and re-voting is not allowed. |
| M | D-4 (generic vs typed item spots) might be a user choice | Rejected | 2 of 3 interpreters chose generic spots; it is editor detail, not what the product is. The user can still override in `notes`; the question says so. No new panel. |
| M | C11 undo weak as a choice | Moot | Panel decided C11a; written in as 44. |
| M | C7(a) example has no pass/fail | Applied | C7(a) now has the placement rule and pass/fail (D-22: nearest free floor tile by outward search, no shared tile, within 3 tiles). The **options are unchanged** in substance (share spawns, max 8 vs spawns cap); the panel's vote stands. |
| M | 6 and 13 hard-code `max: 8`, conflicting with C7(b) | Applied | 6, 8, 12, 13 say "8, or per C7". |
| M | 26: the 2 s cooldown doesn't say whom it protects | Applied | 26: Ann cannot tag Ben for 2 s after his shield breaks; she can tag others; example. |
| M | Nothing covers leaving during the countdown | Applied | New 11a: countdown stops if fewer than 2 remain connected (D-20; grace isn't used before a round starts, since there's no score to keep). |
| M | 4 needs a second device; 49's "go offline" unreliable | Applied | 4: start line prints LAN URL; checked from a second device if available, else via the LAN address on the host. 49: reload, or the lag tool's documented disconnect switch, not browser offline mode. D-21. |
| M | Tell the user the It-tag model is an assumption | Applied | Header note at the top of draft-2. |

## New agent decisions
- **D-19** debug readout + tick in `/health`: needed so evaluators can check measured criteria; off by default, so it doesn't change play.
- **D-20** "present" = connected or in grace for the mid-round check (follows from C8b); countdown uses "connected" (nothing to protect yet, and it keeps a dead tab from holding a countdown).
- **D-21** LAN and disconnect test methods as above (testability only).
- **D-22** C7(a) placement rule (only applies if the user keeps C7a).

## New choices
None. No fix created a product-defining disagreement; C4's options are
unchanged and C7's only gained a testable example. So no extra panel was run.
