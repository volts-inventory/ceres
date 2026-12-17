---
kind: merge
id: merge-1
role: merger (merge-1)
refers_to: build-4/main 4418865
---
# Merge-1: NOT merged
Commit: 441886588683ecc268b8d1f55f17d4be68c23677 (build-4/main). Verdict relied on: artifacts/verdict/eval-3.md, which names this sha.

Gate (ticket merge-4418865): eval-3 must PASS both C54 and product-unchanged.
- C54 `npm test` exits 0: **FAIL**. eval-3 ran it 3 times and got exit 1 each time (97 tests, 40 pass, 57 fail). The failures were deterministic. eval-3 says it did not rule out an environment effect (CHROMIUM_PATH or port).
- Product unchanged since 500b25f: PASS. Only README.md, the package.json test script and test/ changed.

Action: main was not moved. It stays at its prior commit. eval-2 and review-2 on 500b25f don't override a failed C54 gate.
Next step: a new evaluation after the test failures are diagnosed (is it the environment or the tests?) and fixed. Then merge again.
