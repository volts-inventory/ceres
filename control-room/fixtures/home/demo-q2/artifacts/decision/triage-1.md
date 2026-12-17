---
kind: decision
id: triage-1
role: lead
session: lead-2
refers_to: arena e810ce9e6470a9fd5868d7a2fb471631911998f4; jobs suite-fast-1 (exit 0, 47 PASS), suite-slow-1 (exit 1, 24 PASS, 5 FAIL), offline-a1-1 (exit 0, A1_OK); tests-1
---
# Triage of suite-slow-1 failures on e810ce9

1. **C2 "wall stops..."** - server refused the test's map `open.json`: "Spawn at (21,13) is not reachable".
   Ledger G3 makes every spawn reachable from every other a validity rule, and I9's map-loading clause lets the
   server skip invalid maps. **Test fault**: the test map must satisfy G3. Fix the map; C2's check is unchanged.
2. **E1 item coords / E2 Shield "could not acquire shield"** - state `items` holds `{"x":10,"y":6}` for tile (10,6);
   the test expects tile centre 10.5. Contract-1 section 3 gives `"items":[{"x","y","type"}]` with no unit.
   Options: (a) product reports centres; (b) tests accept the tile's integer coordinates. **Decision: (b)** - the
   contract does not fix the unit, the product's reading (tile index, as map files use) is consistent with G5's
   map format, and a test is not allowed to require what the contract leaves open. The test accepts an item whose
   floor(x),floor(y) equals the item tile (either integer or centre form) and walks to floor(x)+0.5, floor(y)+0.5.
   This changes the unit the test reads, not what E1/E2 measure (items on item tiles; shield behaviour), so no row's
   check changes. Shield failures are expected to follow from walking to the tile corner; if Shield still cannot
   be acquired after the fix, it is a product question for the next round.
3. **H6 standing target: "timeout (6000 ms) waiting for ack 54 (last seen ack 52)"** - unclassified. The running
   variant passed in the same file. Threshold written before measuring (practice v7): run lag.js alone on e810ce9
   (job lag-alone-1). If the test sends <= 60 inputs/s and any input seq stays un-acked > 2 s while the tagger is in
   phase playing and not gone/frozen, it is a **product fault** (contract 3: `ack` = last input seq processed). If
   the test sends more than 60/s, or waits for an ack of an input the server is allowed to drop, it is a **test
   fault**. If lag.js alone passes H6-standing 18/20 and the failure does not repeat, it is recorded as
   environment flake (load from 3 slow files in parallel) and the row rests on the passing run.

## Result of lag-alone-1 (job, commit e810ce9, exit 1)
lag.js alone: every H row passes except H6 standing target again: "timeout (6000 ms) waiting for ack 128 (last seen
ack 126, id 2) phase=playing clock=2798". The test's bot sends inputs on change and every ~100 ms (well under 60/s),
and an input stays un-acked for 6 s in phase playing, twice in two runs. **Classified product fault** under the
threshold above, with this contract reading (lead decides; contract 3 leaves it open): **every input message the
server receives and does not drop under I5 is "processed" and advances `ack`, also while the sender is gone,
frozen, protected or in countdown** (the input may be ignored for movement, but `ack` must not stall). The builder
round (build-2) gets H6-standing with this reading; if the builder shows the stall is caused by the test (e.g. the
server never received seq 127-128), it reports that with evidence and the test goes back to QA.
