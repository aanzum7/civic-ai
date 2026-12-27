# Product Requirements Document (PRD)

**Product Name:** CivicAssistant — GDPR-by-Design Newcomer & Expat Companion  
**Document Version:** 4.2 (Aligned to Current Shipped Implementation)  
**Target Stack:** Python 3.11+, Streamlit (>= 1.57), Pydantic v2, `PyMuPDF`, `RapidOCR`, `Presidio`/`spaCy`, `google-genai` + Optional Hugging Face Router + Optional Local Ollama  
**Regulatory Alignment:** EU General Data Protection Regulation (Regulation (EU) 2016/679)  
**Infrastructure & AI Cost Target:** \$0.00 / month  

---

## 1. Executive Summary & GDPR-by-Design Philosophy

### 1.1 Product Vision

**CivicAssistant** helps students, expats, and migrants adapt to a new city across three core workflows—**Document Action Planning (M1)**, **Local Cultural Norms (M2)**, and **Local-Ingredient Home Cuisine (M3)**—with **EU GDPR compliance** built directly into runtime state, OCR extraction, PII redaction, and API egress.

### 1.2 Core Privacy-by-Design Architecture

1. **Zero-Identity Default:** Opens directly in Guest Mode (`GUEST-SESSION`) with no registration required (**Art. 11**, **Art. 25(2)**).
2. **Volatile RAM-Only Document Processing:** Uploaded files and camera captures (`.pdf`, `.txt`, `.png`, `.jpg`, `.jpeg`, `.webp`) are extracted in memory (`io.BytesIO` / `bytearray`), scrubbed locally via regex/heuristics + `Presidio` + optional local Ollama, and zeroed/garbage-collected immediately (**Art. 5(1)(c)**, **Art. 5(1)(e)**).
3. **Layered GDPR Transparency & Self-Service Rights:** Displays a persistent Privacy Shield status bar in the sidebar, an inline GDPR notice on Home, a mandatory M1 human-approval gate (**Art. 25(1)**), and a dedicated **Privacy & Account** hub implementing **Art. 12, 13, 15, 17, and 20**.

---

## 2. Step-by-Step User Journey & In-App GDPR Protection Matrix

All 7 steps are centralized in `core/gdpr_notices.py` (`GDPR_STEP_NOTICES`) and rendered inside **Privacy & Account → Privacy & GDPR**:

| Step | Journey Stage | Technical Safeguard | Enforced GDPR Articles |
| --- | --- | --- | --- |
| **1** | App Launch & Onboarding | Guest Mode by default in volatile RAM (`GUEST-SESSION`); zero DB writes. | **Art. 25(2)**, **Art. 11**, **Art. 5(1)(c)** |
| **2** | Optional Pseudonymous ID + 4-Digit PIN | Random `USR-XXXX-XXXX` ID; 16-byte random salt + `PBKDF2-HMAC-SHA256` (100,000 iterations) + constant-time `hmac.compare_digest`. | **Art. 4(5)**, **Art. 32(1)(a)**, **Art. 25(1)** |
| **3** | Shared Context (Origin, City, Diet) | Strict Pydantic `SharedContext` (`extra="forbid"`) accepting only origin/current city & country and `Veg / Non-Veg`. | **Art. 5(1)(b)**, **Art. 5(1)(c)**, **Art. 13(1)(c)** |
| **4** | Letter & Form Upload & OCR | In-memory `PyMuPDF` / `RapidOCR` / UTF-8 text decode followed by explicit byte zeroing, buffer close, and `gc.collect()`. | **Art. 5(1)(e)**, **Art. 5(1)(f)**, **Art. 32** |
| **5** | Local PII Redaction & Review | Local German/EU regex + Presidio + optional local Ollama LLM + deterministic span audit; mandatory `I checked the masked text` gate. | **Art. 25(1)**, **Art. 4(5)**, **Art. 12(1)** |
| **6** | Sanitized AI Processing | Pre-egress `assert_no_raw_pii()` firewall raises `PIILeakGuardError` on unmasked PII before any HTTPS call to Gemini or Hugging Face. | **Art. 44–46**, **Art. 32(1)** |
| **7** | Progress & Data Control | In-app JSON view (`Art. 15`), portable JSON export/restore (`Art. 20`), and one-tap account & session purge (`Art. 17`). | **Art. 15**, **Art. 17**, **Art. 20** |

---

## 3. UI & Navigation Architecture

- **Theme & Layout (`.streamlit/config.toml` + `core/figma_ui.py`):** Mobile-first centered column (`max-width: 470px`), **Light theme default** (`#F4F5FF` canvas, `#FFFFFF` cards, `#4F46E5 → #0F766E` gradient hero & primary pill CTAs, `20px` card radius, `30px` button radius) with switchable **Dark theme** (`#0E1330` canvas).
- **Navigation (`modules/navigation.py`):**
  - **Bottom 4-Pill Bar:** `Home | Letters | Food | Cues`
  - **Collapsible Iconized Sidebar:** Active mode badge (`Guest Mode` / `User Mode`), active theme, city & diet summary, feature links (`Home`, `Letters`, `Food`, `Cues`, `Privacy & Account`), and the `Privacy Shield` status card.
- **Isolated Per-Page XP (`core/gamification.py`):** Each module renders its own warm-peach XP card (`#FFF0EA` / `#FF7A59` progress bar) without mixing scores across tabs.

---

## 4. Functional Module Specifications

### 4.1 Home & Onboarding (`modules/onboarding.py`)

- Displays `"Your details"` with defaults (`Dhaka`, `Bangladesh` → `Hamburg`, `Germany`, `Non-Veg`) and primary **`Save and continue`** CTA (enters Guest Mode immediately).
- Displays inline GDPR pill: `"No name or ID needed. GDPR Art. 5(1)(c), 11 and 25."`
- Collapsed expander **`Optional: sign in or create a saved ID`** supports `Login` (`USR-XXXX-XXXX` + 4-digit PIN) and `Create ID` (generates `USR-XXXX-XXXX`, saves to SQLite store).

### 4.2 Authentication & State Storage (`core/auth_storage.py`)

- **Guest Mode (Default):** `is_guest = True`, `user_id = "GUEST-SESSION"`, zero disk writes.
- **Tracked Mode:** Random `USR-XXXX-XXXX` + 4-digit numeric PIN (`0000`–`9999`) hashed with 16-byte salt + 100k-iteration `PBKDF2-HMAC-SHA256`.
- **Persistence Backends:** `SQLiteStateStore` (default `data/civicassistant_local.db`, configurable via `CIVICASSISTANT_DB_PATH`) and `InMemoryStateStore` (`CIVICASSISTANT_DB_PATH=:memory:` and unit tests).

### 4.3 Document Action Planning (M1) — Letters (`modules/letter_guide.py`)

- **Input Modes:**
  - **File upload (default):** Up to 5 files (`.pdf`, `.txt`, `.png`, `.jpg`, `.jpeg`, `.webp`, max 10 MB per Streamlit config).
  - **Camera scanner:** Requires explicit **`Allow & open camera`** click before mounting `st.camera_input`, with **`Close camera`** control.
  - **Sample letter:** One-tap `Try sample letter` (Hamburg Anmeldung letter).
- **3-Layer PII Scrubbing (`core/pii_engine.py`):**
  1. Local `Presidio` (`en_core_web_sm`, if installed) + German/EU regex & address-block heuristics (`PERSON`, `IBAN_CODE`, `BIC_CODE`, `EMAIL_ADDRESS`, `DE_STEUER_ID`, labeled & unlabeled German `SOCIAL_SECURITY` SVNR, `PASSPORT_NUMBER` & MRZ lines, `DATE_OF_BIRTH`, `BIRTH_PLACE`, `NATIONALITY`, `ID_NUMBER`, `PHONE_NUMBER`, `POSTAL_ADDRESS`, `POSTAL_CODE_CITY`).
  2. Optional 100% on-device Ollama LLM (`http://127.0.0.1:11434`, 0.4s fail-fast probe).
  3. Background structured LLM audit (`scrub_residual_pii`) producing an English `document_type_en` and verbatim spans masked deterministically.
- **Review & Mandatory Gate:** Shows masked findings as tint cards (`Label: original → <TOKEN>`), expandable full table when > 6 findings, manual term masker + editable redacted text area, and **`I checked the masked text`** checkbox unlocking **`Generate action plan`**.
- **Action Plan:** Calls `gemini-3.5-flash-lite` (with multi-tier fallback) returning `ActionPlanResponse`. Renders summary card, non-legal disclaimer, `Live AI` / `Local DB` badge, sequential step checkboxes (`+25 XP` each, `+20 XP` for scanning), `Regenerate plan`, and `Clear and add new document`.

### 4.4 Local-Ingredient Home Cuisine (M3) — Food (`modules/safe_food.py`)

- **City & Diet Gate (`core/context_ui.py`):** Prompts confirmation if entering directly without confirming context on Home.
- **Top 5 Local-Ingredient Dishes:** Cached (`@st.cache_data(ttl=86400, max_entries=200)`) via `gemini-3.8-flash` (with Set A / Set B local fallback). Each dish includes `Ingredient · Local name · Where to buy` table, smart substitutions, `Tried it` (`+15 XP`), `❤️` / `👎` feedback, and `⭐` Favorites (`+10 XP` up to 5) across `Discover` and `Favorites` tabs, plus `Regenerate` and `Clear`.
- **Food Label / Menu Translator:** File upload (`.pdf`, `.txt`, `.png`, `.jpg`, `.jpeg`, `.webp`) or permission-gated camera scanner → RAM-only extraction → `translate_food_label()` (with offline allergen fallback) → English summary, ingredients, allergens, allergy disclaimer, and `Clear and scan again`.

### 4.5 Local Cultural Norms (M2) — Cues (`modules/cultural_cues.py`)

- **City & Diet Gate (`core/context_ui.py`):** Ensures confirmed location context.
- **Top 5 Cultural Cues:** Cached (`@st.cache_data(ttl=86400, max_entries=200)`) via `gemini-3.8-flash` (with Set A / Set B local fallback). Renders 5 bordered cue cards with checkboxes (`+20 XP` each), expandable `Why it matters & Do / Don't`, `Regenerate` (clears cache and toggles Set A/B), and `Clear`.

### 4.6 Privacy & Account Hub (`modules/privacy_hub.py`)

- Segmented into three sections:
  - **Account:** Guest / `USR-XXXX-XXXX` session control, expandable `City & diet` editor, active theme badge & switch guide.
  - **Data Sovereignty:** `View stored data · Art. 15`, `Export JSON · Art. 20`, `Restore JSON backup`, `Delete all my data · Art. 17`.
  - **Privacy & GDPR:** Global GDPR status card, 4 Responsible AI pillars, and Step 1–7 expanders.

---

## 5. Free Runtime & AI Stack (\$0.00 / Month)

| Layer | Technology | Role |
| --- | --- | --- |
| **App Framework** | `streamlit>=1.57.0` | Mobile-first UI, state management, caching, `AppTest` verification |
| **Validation** | `pydantic>=2.0.0` | Strict domain models & structured AI response schemas |
| **OCR & PDF** | `pymupdf>=1.24.0`, `rapidocr-onnxruntime>=1.3.0`, `pillow>=10.0.0` | RAM-only PDF and image text extraction |
| **Local PII** | `presidio-analyzer`, `presidio-anonymizer`, `spacy` + regex + optional local Ollama | Local PII detection & deterministic `<ENTITY_N>` tokenization |
| **AI Reasoning** | `google-genai>=1.0.0` (`gemini-3.5-flash-lite`, `gemini-3.8-flash` + fallback chain) → Hugging Face Router → Local Fallback DB | 3-tier zero-cost AI resilience with fail-closed outbound PII firewall |
| **Persistence** | Local SQLite (`sqlite3`) / `InMemoryStateStore` + Portable JSON | Optional pseudonymous state storage (zero PII/emails) |

---

## 6. Repository Structure

```text
├── app.py
├── PRD.md
├── requirements.txt
├── requirements-dev.txt
├── .streamlit/
│   ├── config.toml
│   └── secrets.toml.example
├── core/
│   ├── auth_storage.py
│   ├── context_ui.py
│   ├── error_logger.py
│   ├── fallback_data.py
│   ├── figma_ui.py
│   ├── gamification.py
│   ├── gdpr_notices.py
│   ├── gemini_service.py
│   ├── models.py
│   └── pii_engine.py
├── modules/
│   ├── cultural_cues.py
│   ├── letter_guide.py
│   ├── navigation.py
│   ├── onboarding.py
│   ├── privacy_hub.py
│   └── safe_food.py
├── docs/
│   ├── TECHNICAL_DOCUMENTATION.md
│   ├── DATA_MODELS_AND_CONTRACTS.md
│   ├── GDPR_COMPLIANCE_ARCHITECTURE.md
│   └── ETHICAL_UX_DESIGN.md
├── aidlc/
│   ├── AIDLC_FRAMEWORK.md
│   ├── EXECUTION_TRACKER.md
│   ├── phases/phase_00..04_*.md
│   └── scripts/run_aidlc_checks.py
└── tests/
    ├── test_aidlc_phase0_foundation.py
    ├── test_phase1_gdpr_auth.py
    ├── test_phase2_norms_cuisine.py
    ├── test_phase3_ocr_pii_gate.py
    ├── test_phase4_compliance_deploy.py
    └── test_fallback_resilience.py
```

---

## 7. Delivery Milestones (All Verified `[OK]`)

1. **Phase 0 — Foundation & Skeleton (`P0`):** PRD, technical/GDPR/contract docs, repo skeleton, `.streamlit/config.toml` limits.
2. **Phase 1 — GDPR Core, Auth & Rights (`P1`):** `core/gdpr_notices.py`, `core/auth_storage.py`, Guest default, `USR-XXXX-XXXX` + PBKDF2 PIN, Art. 15/17/20 controls.
3. **Phase 2 — Cultural Cues & Safe Food (`P2`):** `core/models.py`, `core/gemini_service.py`, `modules/cultural_cues.py`, `modules/safe_food.py`.
4. **Phase 3 — RAM-Only OCR & Mandatory PII Gate (`P3`):** `core/pii_engine.py`, `modules/letter_guide.py`.
5. **Phase 4 — Verification & Deployment Hygiene (`P4`):** Outbound PII firewall audit, < 450 MB RSS budget check, headless `AppTest` E2E verification, secret & API hygiene.
