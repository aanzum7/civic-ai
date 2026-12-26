# CivicAssistant — AI-Driven Development Lifecycle (AIDLC) Framework

## 1. AIDLC Hierarchy & Decomposition Model

Every engineering deliverable in **CivicAssistant** follows a strict 5-level verifiable hierarchy:

```text
Phase (P0–P4)
 └── Task (Px.Ty)
      └── Subtask (Px.Ty.STz)
           └── Atomic Step (Px.Ty.STz.Sw)
                ├── Implementation Deliverable (code / config / doc)
                ├── Automated Check Test (tests/test_*.py::<test_method>)
                └── Verification Gate Status: [PENDING] -> [IN_PROGRESS] -> [OK]
```

## 2. Verification Gate Rules

1. **No Unverified Step:** A step cannot transition to `[OK]` until its designated automated check test executes and passes with exit code `0`.
2. **GDPR Invariant Priority:** Any failure in a GDPR step (`Art. 4(5)`, `Art. 5`, `Art. 15`, `Art. 17`, `Art. 20`, `Art. 25`, `Art. 32`, `Art. 44–46`) blocks phase sign-off.
3. **Deterministic Re-Verification:** Running `python aidlc/scripts/run_aidlc_checks.py` executes every registered step check test across all phases and outputs a step-by-step audit matrix.
4. **Traceability:** Every step cites the exact PRD section and GDPR article(s) it satisfies.

## 3. Status Legend

| Badge | Meaning |
| --- | --- |
| `[PENDING]` | Step defined; implementation or check test not yet run |
| `[IN_PROGRESS]` | Actively being built or verified |
| `[FAILED]` | Check test failed; remediation required before continuing |
| `[OK]` | Deliverable implemented and automated check test passed |

## 4. Running the AIDLC Gate Runner

```bash
# Run all phases and print full step-by-step OK matrix
python aidlc/scripts/run_aidlc_checks.py

# Run a single phase (e.g. Phase 1 or Phase 3)
python aidlc/scripts/run_aidlc_checks.py --phase P1
python aidlc/scripts/run_aidlc_checks.py --phase P3

# Run via standard unittest or pytest
python -m unittest discover -s tests -v
```
