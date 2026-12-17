---
kind: decision
id: lead-1
role: lead
session: lead-1
---
# Decisions by lead-1
1. QA before build, not in parallel. Options: (a) parallel, builder invents protocol, tests adapt later;
   (b) QA first, writes INTERFACE.md for details the ledger leaves open, builder implements it. Chose (b):
   avoids a test/product protocol mismatch fix cycle (sensor-1 notes: invalid tests cost cycles); costs ~10 min.
2. Single repo `arena`, single team, opus main builder (see org.md).
3. Optional checks: reviewer, brief-only evaluator, one mutation run on the final candidate; skipped plan check,
   smoke, canary, progress (reasons in org.md).
