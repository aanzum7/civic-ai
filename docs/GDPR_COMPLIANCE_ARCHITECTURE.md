# CivicAssistant — GDPR-by-Design Compliance Architecture

**Regulation:** EU General Data Protection Regulation — Regulation (EU) 2016/679  
**Responsible Architecture Pillars:** Data Sovereignty · Open-Source Transparency · Equity & Inclusion · Bounded GenAI Utility

---

## 1. Article-by-Article Engineering Enforcement Matrix

| GDPR Article | Legal Requirement | Architectural Control | Verification Test |
| --- | --- | --- | --- |
| **Art. 4(5)** | Pseudonymization | Optional random `USR-XXXX-XXXX` IDs (zero email/real name); deterministic `<ENTITY_N>` tokenization before AI calls | `test_phase1_gdpr_auth.py`, `test_phase3_ocr_pii_gate.py` |
| **Art. 5(1)(b)** | Purpose Limitation | `SharedContext` strictly limited to city/country/diet for Cues & Safe Food | `test_phase2_norms_cuisine.py` |
| **Art. 5(1)(c)** | Data Minimisation | Pydantic `extra="forbid"` rejects street address, DOB, email, or phone from user context | `test_phase1_gdpr_auth.py`, `test_phase2_norms_cuisine.py` |
| **Art. 5(1)(e)** | Storage Limitation | Guest mode RAM-only (zero DB writes); M1 upload bytes zeroed & deleted (`del` + `gc.collect()`); `findings` stay strictly in volatile RAM | `test_phase3_ocr_pii_gate.py` |
| **Art. 5(1)(f)** | Integrity & Confidentiality | Local RAM OCR/PII redaction + PBKDF2-HMAC-SHA256 PIN hashing + TLS 1.3 API calls | `test_phase1_gdpr_auth.py`, `test_phase3_ocr_pii_gate.py` |
| **Art. 11** | Processing Not Requiring Identification | Direct **Save & Go** launch in Guest Mode (`GUEST-SESSION`) with zero registration | `test_phase1_gdpr_auth.py`, `test_fallback_resilience.py` |
| **Art. 12 & 13** | Transparent Information | Dedicated **Ethics & GDPR** tab (Steps 1–7 matrix + 4 pillars), sidebar Privacy Shield, and always-inspectable **Found & Masked** audit table | `test_phase1_gdpr_auth.py` |
| **Art. 15** | Right of Access | Ethics → Data Sovereignty → **View stored data · Art. 15** live JSON inspector | `test_phase1_gdpr_auth.py` |
| **Art. 17** | Right to Erasure | One-tap **Delete all my data · Art. 17** wipes SQLite record + session RAM and returns to clean Guest onboarding | `test_phase1_gdpr_auth.py`, `test_phase4_compliance_deploy.py` |
| **Art. 20** | Right to Data Portability | One-tap **Export JSON · Art. 20** + **Restore JSON backup** (excludes PINs, salts, hashes, raw docs) | `test_phase1_gdpr_auth.py` |
| **Art. 25(1)–(2)** | Data Protection by Design & Default | Guest mode default; mandatory M1 human review checkbox before AI generation; hard outbound PII firewall | `test_phase3_ocr_pii_gate.py`, `test_phase4_compliance_deploy.py` |
| **Art. 32** | Security of Processing | 16-byte random salt + 100,000-iteration PBKDF2-HMAC-SHA256 + `hmac.compare_digest` + deterministic SQLite connection close + PII-sanitized lazy `logs/error/errors.log` | `test_phase1_gdpr_auth.py`, `test_fallback_resilience.py` |
| **Art. 44–46** | International Transfers | Outbound firewall blocks IBAN, email, Steuer-ID, unlabeled German SVNR (`0 970198 A 235`), MRZ lines, passports, and phone numbers before any external AI call | `test_phase4_compliance_deploy.py`, `test_fallback_resilience.py` |

---

## 2. Outbound PII Firewall Invariant

Every outbound call to Google Gemini or Hugging Face Router passes through `assert_no_raw_pii()` in `core/gemini_service.py`:
1. **Fail-Closed Enforcement:** Any unmasked IBAN, email, Steuer-ID, German SVNR (`0 970198 A 235`), passport/MRZ line, or phone number immediately raises `PIILeakGuardError`—**never silently bypassed or converted into a fallback**.
2. **Optional 100% On-Device LLM:** When Ollama is running locally (`http://127.0.0.1:11434`), `detect_pii_via_local_ollama()` performs LLM-grade PII detection strictly on localhost.
3. **Bounded GenAI Disclaimer:** Every M1 letter digest displays *"Bounded GenAI summary — informational only, not legal advice."*
