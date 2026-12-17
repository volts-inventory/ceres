---
kind: decision
id: ledger-draft-1
role: intake
session: intake-2
refers_to: artifacts/criteria-ledger/draft-1.md
---
# How draft-1 was made, and what agents decided

Inputs: all three interpretations ended and are present (interp-haiku, interp-sonnet, interp-opus); none missing.

Rule used (practice v13 step 1): a point all readings agree on in substance is a criterion; any point where
two readings conflict is a choice CH-1..CH-18 with option A = the draft's default text. Points only one
interpreter raised that add product behaviour were made choices too (CH-11, CH-15, CH-17), so the panel
decides them rather than intake.

Decided by intake (conventions or agreed in substance; reason each):
- Name suffix format " (2)" (O and S use it; H's "Ann 2" is the same idea) - convention.
- Bundled default map (A3): S asks for it, O's `--map` default implies it; otherwise a fresh install can't play.
- Spawn sharing when players exceed spawns (G7): from O; needed under CH-13 A, moot under B.
- Scoreboard shown 15 s (H, O; S 10 s): majority, convention.
- 30 fps floor (H silent, O 30, S 50): the lower bound, any reasonable product meets it; not product-defining.
- Pickup radius left to the contract: all three put pickup on "walking over" the item.
- Response times (B7 3 s, B10 5 s, F2 1 s/1.5 s at L, I2 10 s): taken from O/S readings; they hold at L
  per the ledger header so the contract can sum internal delays against them (practice v6).
- Abuse rows I1-I12 come from practice v10/v13 and v8 (framing floods), not from the idea; numbers chosen
  by intake: 4 WS connections per address (lets two players share a NAT'd machine with spare), 16 total,
  2 s ping / 10 s silence, 1 KB messages, 60 inputs/s, 10 malformed per 10 s, 200 ms max rewind,
  30 s max reconnect window, 16 fragments, 1 MB send queue, 100 KB map body, 1 save/s/address, 200 maps,
  HTTP headers 10 s / request 30 s / keep-alive 5 s, 20 HTTP connections per address.
- Lag compensation check in H6 uses 1.2 tiles (O) inside the 1.5 tile tag radius and 18/20 (H's 90%).
