# CivicAssistant — GDPR-by-Design Compliance Architecture

**Regulation:** EU General Data Protection Regulation — Regulation (EU) 2016/679  
**Responsible Architecture Pillars:** Data Sovereignty · Open-Source Transparency · Equity & Inclusion · Bounded GenAI Utility

---

## 1. Article-by-Article Engineering Enforcement Matrix

| GDPR Article | Legal Requirement | Architectural Control | Verification Test |
| --- | --- | --- | --- |
| **Art. 4(5)** | Pseudonymization | Optional random `USR-XXXX-XXXX` IDs (zero email/real name); deterministic `<ENTITY_N>` tokenization before AI calls | `test_phase1_gdpr_auth.py`, `test_phase3_ocr_pii_gate.py` |
| **Art. 5(1)(b)** | Purpose Limitation | `SharedContext` strictly limited to origin/current city & country + `Veg / Non-Veg` diet | `test_phase2_norms_cuisine.py` |
| **Art. 5(1)(c)** | Data Minimisation | Pydantic `ConfigDict(extra="forbid")` rejects street address, DOB, email, or phone in user context | `test_phase1_gdpr_auth.py`, `test_phase2_norms_cuisine.py` |
| **Art. 5(1)(e)** | Storage Limitation | Guest mode RAM-only (zero DB writes); M1/Food upload & camera bytes zeroed and deleted (`del` + `gc.collect()`); `RedactionReport.findings` stay strictly in volatile RAM | `test_phase3_ocr_pii_gate.py`, `test_fallback_resilience.py` |
| **Art. 5(1)(f)** | Integrity & Confidentiality | Local RAM OCR/PII redaction + PBKDF2-HMAC-SHA256 PIN hashing + TLS 1.3 API calls | `test_phase1_gdpr_auth.py`, `test_phase3_ocr_pii_gate.py` |
| **Art. 11** | Processing Not Requiring Identification | Direct **`Save and continue`** launch in Guest Mode (`GUEST-SESSION`) with zero registration | `test_phase1_gdpr_auth.py`, `test_fallback_resilience.py` |
| **Art. 12 & 13** | Transparent Information | Home GDPR pill, sidebar Privacy Shield, **Privacy & Account → Privacy & GDPR** (4 pillars + Step 1–7 matrix), and visible M1 masked-finding review cards | `test_phase1_gdpr_auth.py` |
| **Art. 15** | Right of Access | **Privacy & Account → Data Sovereignty → View stored data · Art. 15** live JSON inspector | `test_phase1_gdpr_auth.py` |
| **Art. 17** | Right to Erasure | One-tap **Delete all my data · Art. 17** deletes SQLite record, clears `st.session_state`, and resets to Guest onboarding | `test_phase1_gdpr_auth.py`, `test_phase4_compliance_deploy.py` |
| **Art. 20** | Right to Data Portability | One-tap **Export JSON · Art. 20** + **Restore JSON backup** (excludes PINs, salts, hashes, raw documents, API keys) | `test_phase1_gdpr_auth.py` |
| **Art. 25(1)–(2)** | Data Protection by Design & Default | Guest mode default; explicit camera permission gate (`Allow & open camera`); mandatory M1 human approval checkbox (`I checked the masked text`); fail-closed outbound PII firewall | `test_phase3_ocr_pii_gate.py`, `test_phase4_compliance_deploy.py`, `test_fallback_resilience.py` |
| **Art. 32** | Security of Processing | 16-byte random salt + 100,000-iteration `PBKDF2-HMAC-SHA256` + `hmac.compare_digest` + deterministic SQLite connection close + PII-sanitized lazy `logs/error/errors.log` | `test_phase1_gdpr_auth.py`, `test_fallback_resilience.py` |
| **Art. 44–46** | International Transfers | Outbound firewall blocks IBAN, email, Steuer-ID, unlabeled German SVNR (`0 970198 A 235`), MRZ lines, passport numbers, and phone numbers before any external AI call | `test_phase4_compliance_deploy.py`, `test_fallback_resilience.py` |

---

## 2. Outbound PII Firewall & Camera Privacy Invariants

1. **Fail-Closed Outbound Firewall (`core/gemini_service.py`):** Every M1 letter call (`scrub_residual_pii`, `generate_document_action_plan`) and M2/M3 structured call passes through `assert_no_raw_pii()`. Unmasked IBAN, email, Steuer-ID, German SVNR, passport/MRZ line, or phone number raises `PIILeakGuardError` before any network call—never silently bypassed or converted into a fallback.
2. **Optional 100% On-Device LLM (`core/pii_engine.py`):** When Ollama is running locally (`http://127.0.0.1:11434`), `detect_pii_via_local_ollama()` performs additional PII extraction strictly on localhost.
3. **Explicit Camera Permission Gate (`modules/letter_guide.py`, `modules/safe_food.py`):** File upload is the default mode; switching to Camera scanner requires an explicit **`Allow & open camera`** action before mounting `st.camera_input`, and resets to off after capture or mode switch.
4. **Bounded GenAI Disclaimers:** M1 Action Plans display *"Bounded GenAI summary — informational only, not legal advice."* and Food Label translations display *"Check the original label for allergies."*
