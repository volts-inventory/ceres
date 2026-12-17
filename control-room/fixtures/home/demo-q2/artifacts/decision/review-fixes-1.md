---
kind: decision
id: review-fixes-1
role: intake
session: intake-3
refers_to: [ledger-review-1 (artifacts/review/ledger-1.md), artifacts/criteria-ledger/draft-1.md, artifacts/criteria-ledger/draft-2.md]
---
# ledger-review-1 findings and what intake-3 did

Source note: artifacts/review/ is not among the intake role's mounted reads, so intake-3 worked from
ledger-review-1's final message in /aule/status/ledger-review-1.json, which lists every finding R1-R9 with its fix.
No choice was renumbered or removed (the panel voted on CH-1..CH-18 during the review).

| finding | severity | what was done in draft-2 |
|---|---|---|
| R1 I1 4/address blocks 8 players on one machine | blocking | I1: loopback may hold up to 10 connections; non-loopback stays 4 (an address holds at most 4 of 8 seats); examples moved to LAN addresses. |
| R2 H6 still target can't tell rewind from none; 200 ms cap < 350-450 ms the tagger sees at L | blocking | H6 now has a moving-target example (full speed) plus the still one; cap raised to 500 ms in H6, I7 and CH-16 A. CH-16's substance (bounded server rewind vs none) is unchanged, so the unanimous panel vote for A still applies. |
| R3 disagreements decided by intake, not offered as choices | blocking | Not added as choices: adding them now would change frozen options after the vote. Recorded here instead, each a tuning number (the panel marked every comparable tuning choice, CH-5, CH-8, CH-12, not product-defining): scoreboard 15 s (H,O) vs 10 s (S), majority; fps floor 30 (lower bound; any build meeting 50 meets 30, the check is a floor not a target); tag cooldown 1 s and a miss costs it (O; stops Space-spamming, which a 1.5 s miss-free cooldown would not); shield 10 s (O,S majority) vs 8 s; score formula +1 per tag is CH-6 A, which the panel picked unanimously, H's 2/tag +1/item is a variant of it and items stay visible on the scoreboard (E5); item spawns 1-16 per map (a map without items would lose the "pick up items" part of the idea). Draft-2's Z section points here. |
| R4 scoreboard grows without bound by churn; suffix length | should fix | New I14 (5 joins per 10 s per address, ≤32 scoreboard rows, which rows are dropped); B1 shortens names so name + suffix ≤16 chars, with example. |
| R5 saved-map limits incomplete | should fix | I9: server-side validation, behaviour at 200 files (new names refused, overwrite allowed), loading caps (>100 KB or invalid skipped with message), map list ≤200 names; examples added. |
| R6 HTTP header/URL size, other bodies, join rate, upgrade timeout | should fix | New I13 (URL 2 KB/414, headers 16 KB/431, other bodies 1 KB/413, upgrade under I10's 10 s); join rate in I14, cross-referenced from I5. |
| R7 no total HTTP cap; do WebSockets count against 20 | should fix | I11: 100 total; upgraded WebSockets count under I1, not I11. |
| R8 reconnect token and held seats not closed | should fix | I7: token ≥128 random bits, server-issued, single use, one seat, expires with the window; wrong tokens count as malformed (I6); held seats count toward I1 and toward 8. |
| R9 where lag applies, HTTP excluded, silent server, packet loss | should fix | L header: delay on WebSocket messages both ways, HTTP not delayed, no packet-loss simulation (out of scope). B10: client declares the server gone after 3 s with no message; SIGSTOP example. |
