# Phase 1 — GDPR Core, Auth & Rights Drawer (`P1`)

**PRD Milestone:** Phase 1 (`core/gdpr_notices.py`, `core/auth_storage.py`, `app.py`)  
**Enforced GDPR Articles:** Art. 4(5), Art. 5(1)(c), Art. 11, Art. 12, Art. 13, Art. 15, Art. 17, Art. 20, Art. 25(1)–(2), Art. 32(1)(a)

---

## Task `P1.T1`: Centralized GDPR Transparency Engine (`core/gdpr_notices.py`)

### Subtask `P1.T1.ST1`: Step 1–7 GDPR Matrix & Layered UI Badges

| Step ID | Atomic Step Description | Deliverable | Check Test | Status |
| --- | --- | --- | --- | --- |
| `P1.T1.ST1.S1` | Define centralized Step 1–7 GDPR notices with plain-language guarantees, data used, technical safeguards, destination & exact GDPR articles | `core/gdpr_notices.py` | `tests.test_phase1_gdpr_auth.TestPhase1GDPRAuth.test_p1_t1_st1_s1_all_seven_gdpr_steps_defined` | `[OK]` |
| `P1.T1.ST1.S2` | Implement Global GDPR Status Header formatter dynamically reflecting `Guest (RAM-Only)` vs `Pseudonymous ID` and `Raw PII Cloud Transmission: BLOCKED` | `core/gdpr_notices.py` | `tests.test_phase1_gdpr_auth.TestPhase1GDPRAuth.test_p1_t1_st1_s2_global_status_header_modes` | `[OK]` |

---

## Task `P1.T2`: Pseudonymous Auth & Cryptographic PIN Security (`core/auth_storage.py`)

### Subtask `P1.T2.ST1`: Guest-by-Default & Random `USR-XXXX-XXXX` Generation

| Step ID | Atomic Step Description | Deliverable | Check Test | Status |
| --- | --- | --- | --- | --- |
| `P1.T2.ST1.S1` | Initialize default session in Guest Mode (`is_guest = True`, `user_id = "GUEST-SESSION"`) with zero DB writes (Art. 25(2), Art. 11) | `core/auth_storage.py` | `tests.test_phase1_gdpr_auth.TestPhase1GDPRAuth.test_p1_t2_st1_s1_guest_mode_default` | `[OK]` |
| `P1.T2.ST1.S2` | Generate random pseudonymous IDs matching `USR-[0-9A-F]{4}-[0-9A-F]{4}` with no real name/email (Art. 4(5)) | `core/auth_storage.py` | `tests.test_phase1_gdpr_auth.TestPhase1GDPRAuth.test_p1_t2_st1_s2_pseudonymous_id_format` | `[OK]` |

### Subtask `P1.T2.ST2`: 4-Digit PIN Validation & PBKDF2-HMAC-SHA256 Hashing

| Step ID | Atomic Step Description | Deliverable | Check Test | Status |
| --- | --- | --- | --- | --- |
| `P1.T2.ST2.S1` | Validate 4-digit numeric PIN (`0000`–`9999`), rejecting non-digits and wrong lengths | `core/auth_storage.py` | `tests.test_phase1_gdpr_auth.TestPhase1GDPRAuth.test_p1_t2_st2_s1_pin_validation_rules` | `[OK]` |
| `P1.T2.ST2.S2` | Salt PIN via `os.urandom(16)`, hash via `PBKDF2-HMAC-SHA256` (100,000 iterations), and verify with constant-time `hmac.compare_digest` (Art. 32) | `core/auth_storage.py` | `tests.test_phase1_gdpr_auth.TestPhase1GDPRAuth.test_p1_t2_st2_s2_pbkdf2_hash_and_verify` | `[OK]` |

---

## Task `P1.T3`: Self-Service GDPR Rights & Main App Shell (`core/auth_storage.py`, `app.py`)

### Subtask `P1.T3.ST1`: Right of Access (Art. 15), Portability (Art. 20) & Erasure (Art. 17)

| Step ID | Atomic Step Description | Deliverable | Check Test | Status |
| --- | --- | --- | --- | --- |
| `P1.T3.ST1.S1` | Implement Art. 15 JSON snapshot view & Art. 20 portable JSON export/import omitting `pin_salt`/`pin_hash`/secrets | `core/auth_storage.py` | `tests.test_phase1_gdpr_auth.TestPhase1GDPRAuth.test_p1_t3_st1_s1_art15_art20_export_import` | `[OK]` |
| `P1.T3.ST1.S2` | Implement Art. 17 one-click `purge_user_data()` wiping persistent store record & resetting session to clean Guest state | `core/auth_storage.py` | `tests.test_phase1_gdpr_auth.TestPhase1GDPRAuth.test_p1_t3_st1_s2_art17_complete_purge` | `[OK]` |

### Subtask `P1.T3.ST2`: Main Streamlit App, Sidebar & Privacy Hub

| Step ID | Atomic Step Description | Deliverable | Check Test | Status |
| --- | --- | --- | --- | --- |
| `P1.T3.ST2.S1` | Render `app.py` via `st.testing.v1.AppTest` verifying Global GDPR Status Bar, Guest default, and Privacy & Account Hub (Art. 15/17/20) | `app.py`, `modules/privacy_hub.py` | `tests.test_phase1_gdpr_auth.TestPhase1GDPRAuth.test_p1_t3_st2_s1_apptest_home_and_rights_drawer` | `[OK]` |
