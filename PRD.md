# Product Requirements Document (PRD)

**Product Name:** CivicAssistant — GDPR-by-Design Newcomer & Expat Companion  
**Document Version:** 4.1 (Full GDPR Compliance, Mobile-First & Multi-Tier Free AI Edition)  
**Target Stack:** Python 3.11+, Streamlit (>= 1.57), Open-Source Libraries, Google Gemini Free Tier + Free Hugging Face Router + Local Fallback DB  
**Regulatory Alignment:** EU General Data Protection Regulation (Regulation (EU) 2016/679)  
**Infrastructure & AI Cost Target:** \$0.00 / month  

---

## 1. Executive Summary & GDPR-by-Design Philosophy

### 1.1 Product Vision

**CivicAssistant** helps students, expats, and migrants adapt to a new city across three core workflows—**Document Action Planning (M1)**, **Local Cultural Norms (M2)**, and **Local-Ingredient Home Cuisine (M3)**—while embedding **EU GDPR compliance directly into the software architecture** rather than treating privacy as an afterthought.

### 1.2 Core Privacy-by-Design Architecture

Unlike traditional AI apps that ask users to upload raw documents directly to a cloud LLM, CivicAssistant implements **Privacy by Design and by Default (GDPR Article 25)** and **Pseudonymization (GDPR Article 4(5))** at every layer:

1. **Zero-Identity Default:** Users can skip registration entirely (**Article 11** — Processing which does not require identification).
2. **Volatile RAM-Only Document Processing:** Uploaded PDFs and images are parsed in memory (`io.BytesIO`), stripped of Personally Identifiable Information (PII) locally via Python (`Microsoft Presidio` + `spaCy`), and discarded immediately—never saved to disk or sent raw to external AI APIs (**Article 5(1)(c)** Data Minimisation & **Article 5(1)(e)** Storage Limitation).
3. **Live In-App GDPR Transparency:** Every screen surfaces clear, plain-language **GDPR Protection Badges** showing the user *what happens to their data at that exact step* and citing the exact **GDPR Article** enforcing it (**Article 12 & Article 13**).

---

## 2. Step-by-Step User Journey & In-App GDPR Protection Matrix

The UI must display an expandable or inline **"🛡️ How Your Data Is Protected (GDPR)"** indicator at each step below so users see real-time legal and technical guarantees.

| User Step | App Action & Technical Safeguard | User-Facing UI Privacy Notice | Enforced GDPR Articles |
| --- | --- | --- | --- |
| **Step 1: App Launch & Onboarding** | **Guest Mode by Default:** User can tap *"Skip (Guest Mode)"* without providing email, name, or phone number. Data stays in volatile session RAM only. | *"No account, email, or name required. Guest sessions vanish automatically when you close this tab."* | **Art. 25(2)** (Data Protection by Default)<br>**Art. 11** (Processing Not Requiring Identification)<br>**Art. 5(1)(c)** (Data Minimisation) |
| **Step 2: Optional `user_id` + 4-Digit PIN** | **Pseudonymous Identity & Cryptographic Hashing:** Generates random `USR-XXXX-XXXX` (no real name/email). 4-digit PIN is salted (`os.urandom(16)`) and hashed via `PBKDF2-HMAC-SHA256`. | *"Your progress is linked only to a random ID—never your real name. Your 4-digit PIN is cryptographically hashed and unreadable to us."* | **Art. 4(5)** (Pseudonymization)<br>**Art. 32(1)(a)** (Security of Processing — Encryption/Pseudonymization)<br>**Art. 25(1)** (Privacy by Design) |
| **Step 3: Shared Context (Origin, City, Diet)** | **Purpose-Limited Input:** Collects only city/country names and `Veg / Non-Veg` preference—no street address or birthdate. | *"We only ask for your city and diet—never your street address. Used solely to tailor local norms and recipes."* | **Art. 5(1)(b)** (Purpose Limitation)<br>**Art. 5(1)(c)** (Data Minimisation)<br>**Art. 13(1)(c)** (Transparent Purpose Notice) |
| **Step 4: M1 Document Upload & OCR** | **RAM-Only Extraction:** PDF/Image bytes are extracted in RAM via `PyMuPDF` / `RapidOCR`. Raw file bytes are wiped immediately after text extraction. | *"Your file is read in temporary memory and immediately deleted. The original file never leaves this server or touches cloud AI."* | **Art. 5(1)(e)** (Storage Limitation)<br>**Art. 5(1)(f)** (Integrity & Confidentiality)<br>**Art. 32** (Security of Processing) |
| **Step 5: M1 Local PII Redaction & Review** | **Local Tokenization + Human Audit:** `Presidio` replaces names, IBANs, IDs, and phones with `<PERSON_1>`, `<IBAN_1>`. User inspects masked text before sending. | *"Personal details were masked locally. Review the redacted text below—only anonymized placeholders go to Gemini AI."* | **Art. 25(1)** (Data Protection by Design)<br>**Art. 4(5)** (Pseudonymization)<br>**Art. 12(1)** (Transparent Communication) |
| **Step 6: M1/M2/M3 Gemini AI Processing** | **Sanitized Cross-Border API Call:** Sends only masked text (M1) or generic city/diet strings (M2/M3) over TLS 1.3 to Gemini Free API (`no-data-retention` / non-PII payload). | *"Zero personal identifiers are transmitted to Google Gemini. Only masked text or public city names are processed over encrypted HTTPS."* | **Art. 44–46** (Safe International Transfers via Anonymized/Minimized Data)<br>**Art. 32(1)** (Encryption in Transit) |
| **Step 7: Progress & Data Control** | **Self-Service Export & Instant Erasure:** Users can download their JSON state anytime or click **"Delete All My Data"** to purge session/DB records immediately. | *"You own your data. Export a portable copy or permanently erase your ID and progress in one click."* | **Art. 15** (Right of Access)<br>**Art. 17** (Right to Erasure / 'Right to be Forgotten')<br>**Art. 20** (Right to Data Portability) |

---

## 3. Privacy-by-Design UI & UX Requirements

To satisfy **GDPR Articles 12, 13, and 25** without overwhelming the user with dense legal text, the Streamlit interface must implement **Layered Transparency**:

1. **Global Privacy Status Header (`st.caption` / Custom Badge):**
   - Always visible at the top of the app:
     `🛡️ GDPR Privacy-by-Design Active | Mode: Guest (RAM-Only) / Pseudonymous ID | Raw PII Cloud Transmission: BLOCKED`

2. **Contextual Step-Level GDPR Drawers (`st.expander`):**
   - Each module screen embeds a compact, plain-language expander explaining:
     - **What data is used here** (Data Minimisation — Art. 5(1)(c))
     - **How it is protected technically** (Security & Pseudonymization — Art. 25 & Art. 32)
     - **Where it goes** (Recipient & Transfer Transparency — Art. 13(1)(e)–(f))

3. **Interactive PII Redaction Gate (M1 Mandatory Checkpoint):**
   - Users **cannot** call the Gemini API in Module 1 until the local PII scrubber completes and renders the **Redaction Summary Pill** (e.g., `Masked: 2 Names, 1 Address, 1 IBAN`) alongside an editable text box where users can manually mask additional terms.

4. **Dedicated "My Privacy & GDPR Rights" Drawer (Sidebar):**
   - Implements user rights directly in code (not via email requests):
     - **View Stored Data (`Art. 15`):** Renders raw JSON of everything currently stored under `user_id`.
     - **Export Portable Data (`Art. 20`):** One-click `st.download_button` exporting machine-readable `.json`.
     - **Erase Everything (`Art. 17`):** One-click **"Purge My Account & Data"** button that wipes `st.session_state`, deletes any saved DB record, and resets the app.

---

## 4. Functional Module Specifications (Python + Streamlit)

### 4.1 Authentication & State Management (`core/auth_storage.py`)

- **Guest Mode (Default — Art. 25(2)):** Initializes `st.session_state.is_guest = True` and `user_id = "GUEST-SESSION"`. No persistent storage is written.
- **Tracked Mode (`user_id` + 4-Digit Passcode):**
  - Generates `USR-{uuid.uuid4().hex[:4].upper()}-{uuid.uuid4().hex[:4].upper()}`.
  - Validates 4-digit numeric PIN (`0000`–`9999`) and hashes via `hashlib.pbkdf2_hmac('sha256', pin.encode(), salt, 100_000)`.
  - Supports zero-cost persistence via encrypted/portable JSON download/upload or free **Turso** (SQLite) / **Supabase** (Postgres) storing **only** `user_id`, `pin_salt`, `pin_hash`, and progress JSON (zero real names or emails).

### 4.2 Letter & Form Guide (`modules/letter_guide.py`)

- **Input:** `.pdf`, `.png`, `.jpg`, `.jpeg` via `st.file_uploader`.
- **In-Memory Extraction:** `PyMuPDF` (`pymupdf` / `fitz`) for digital PDFs; `RapidOCR` (`rapidocr-onnxruntime`) for scanned pages/images. Uploaded byte stream is cleared immediately (`del uploaded_bytes; gc.collect()`) per **Art. 5(1)(e)**.
- **Local PII Redaction (`core/pii_engine.py`):**
  - Uses `Presidio AnalyzerEngine` (`en_core_web_sm`) + custom RegEx recognizers (EU IBANs, German *Steuer-ID*, passport numbers, phone numbers, postal addresses).
  - Replaces detected entities with indexed tokens (`<PERSON_1>`, `<IBAN_1>`, `<LOCATION_1>`) per **Art. 4(5)** & **Art. 25(1)**.
- **Next Action Cards & Progress Bar:**
  - Sends **only masked text** to `gemini-3.5-flash-lite` (Google AI Studio Free Tier) returning structured JSON steps (`step_number`, `title`, `description`, `required_items`).
  - Renders sequential cards with `st.checkbox("Done")` and updates `st.progress(done_count / total_steps)`.

### 4.3 Cultural Cues (`modules/cultural_cues.py`)

- **Inputs:** `current_country`, `current_city` (minimized location context per **Art. 5(1)(c)**).
- **Output:** Cached (`@st.cache_data(ttl=86400)`) Top 5 cultural/civic norms generated by `gemini-3.8-flash` (e.g., *Ruhezeit*, Sunday closures, *Pfand*, waste sorting, punctuality).
- **Progress Tracking:** Each card displays **Title**, **Why It Matters**, and **Do / Don't**, plus a `"Learned / Check Yes"` toggle updating a `0/5` to `5/5` readiness bar.

### 4.4 Safe Food Advice (`modules/safe_food.py`)

- **Inputs:** `origin_country`, `origin_city`, `current_country`, `current_city`, `diet` (`Veg` / `Non-Veg`).
- **Output:** Top 5 origin dishes generated by `gemini-3.8-flash` mapped to **local supermarket ingredients** and **smart local substitutions**.
- **Feedback & Favorites Loop:**
  - `"Tried It"` checkbox (`X/5 Tried`)
  - `"Love This" ❤️ / "Not For Me" 👎` feedback (refines subsequent dish generations)
  - `"Add to Favorites ⭐"` toggle saving dishes to a dedicated **Favorites** tab.

---

## 5. Free GitHub & Cloud Resource Stack (\$0.00/Month)

| Layer | Free Open-Source / Cloud Tool | GDPR & Cost Role |
| --- | --- | --- |
| **App Framework** | `streamlit` (Apache 2.0) | Renders interactive cards, progress bars, and privacy drawers in pure Python. |
| **Hosting** | **Streamlit Community Cloud** (Free Tier) | Deploys directly from GitHub; keeps API keys isolated in `st.secrets`. |
| **OCR & PDF Engine** | `pymupdf` + `rapidocr-onnxruntime` | Runs 100% locally in container RAM—no third-party OCR cloud API needed. |
| **PII Redaction** | `presidio-analyzer` + `presidio-anonymizer` + `spacy` (`en_core_web_sm`) | Enforces **Art. 4(5)** pseudonymization & **Art. 25** privacy by design locally (~150 MB RAM). |
| **AI Reasoning** | `google-genai` (`gemini-3.5-flash-lite` & `gemini-3.8-flash`) | Google AI Studio Free Tier (~10–15 RPM, ~1,500 RPD); receives zero raw PII. |
| **State Storage** | Portable JSON (`Art. 20`) + optional free **Turso** / **Supabase** | Zero-cost persistence of pseudonymous `user_id` + PBKDF2 PIN hash. |

---

## 6. Repository Structure

```text
civicassistant-gdpr/
├── app.py                      # Thin Streamlit runner dispatching to dedicated feature modules
├── requirements.txt            # streamlit, google-genai, presidio-analyzer, presidio-anonymizer, spacy, pymupdf, rapidocr-onnxruntime, pydantic
├── .streamlit/
│   └── config.toml             # Theme & upload limits (maxUploadSize = 10MB)
├── core/
│   ├── models.py               # Pydantic schemas & typed contracts
│   ├── gdpr_notices.py         # Centralized step-by-step GDPR Article explanations & UI badges
│   ├── auth_storage.py         # Guest mode, USR-ID generator, PBKDF2 PIN hash, Art. 15/17/20 export & erase
│   ├── pii_engine.py           # RAM-only PyMuPDF/RapidOCR + Presidio PII tokenization
│   └── gemini_service.py       # google-genai structured output client + caching + 429 retry
└── modules/
    ├── navigation.py           # Sidebar, top pill nav & Prev/Home/Next footer
    ├── onboarding.py           # Page 1: Zero-login Save & Go + optional saved ID
    ├── letter_guide.py         # Upload -> Local PII Audit Gate -> Action Cards & Progress
    ├── cultural_cues.py        # Top 5 Cultural Cues + "Learned" progress tracker
    ├── safe_food.py            # Top 5 Local-Ingredient Dishes + Tried/Love/Favorites
    └── privacy_hub.py          # Privacy & Account Hub (Account, Data Sovereignty, Privacy & GDPR)
```

---

## 7. Implementation Milestones

1. **Phase 1 — GDPR Core, Auth & Rights Drawer (`core/gdpr_notices.py`, `core/auth_storage.py`, `app.py`):** Build Guest-by-default entry, pseudonymous `user_id` + 4-digit PBKDF2 PIN, global GDPR status header, and self-service Art. 15 (View), Art. 17 (Erase), and Art. 20 (Export) controls.
2. **Phase 2 — M2 & M3 Modules (`modules/m2_*`, `modules/m3_*`):** Implement cached `gemini-3.8-flash` queries with inline GDPR Data Minimisation notices (Art. 5(1)(c)), Cultural Norm "Check Yes" cards, and Local Cuisine "Tried / Love / Favorites" cards.
3. **Phase 3 — M1 RAM-Only OCR & PII Gate (`core/pii_engine.py`, `modules/m1_*`):** Implement in-memory PDF/OCR extraction, Presidio PII masking, mandatory user inspection gate (Art. 25), and `gemini-3.5-flash-lite` step-by-step action cards.
4. **Phase 4 — Verification & Free Cloud Deployment:** Verify RAM stays under 450 MB via `@st.cache_resource`, audit network payloads to confirm zero raw PII leaves the server, and deploy free on Streamlit Community Cloud.

---

## 8. Shipped v4.1 Implementation Enhancements

- **Direct Mobile-First Launch (`Save & Go`):** Opens directly into Guest Mode (zero login friction) with editable default context (`Dhaka, Bangladesh → Hamburg, Germany · Non-Veg`) and optional collapsed saved-ID access (`USR-XXXX-XXXX` + PBKDF2 4-digit PIN persisted to `data/civicassistant_local.db`).
- **Clear Feature Naming & Modular Runner:** `app.py` acts purely as a thin runner (~80 lines) routing to real-named modules: `Letters` (**Letter & Form Guide** — `letter_guide.py`) · `Cues` (**Cultural Cues** — `cultural_cues.py`) · `Food` (**Safe Food Advice** — `safe_food.py`) · `Privacy` (**Privacy & Account** — `privacy_hub.py`), plus `onboarding.py` and `navigation.py`, with per-page **Clear**, **Regenerate**, isolated per-page XP progress, and **`← Prev · Home · Next →`** footer navigation.
- **3-Layer PII Scrubbing & Audit Transparency (M1):** Local German/EU rules (including unlabeled SVNR like `0 970198 A 235` & passport MRZ lines) + auto-detected local Ollama LLM + translate-then-mask exact-span audit, surfaced in a collapsible **What was found & masked** table + manual term masker + non-legal disclaimer.
- **Local Shelf Names & Store Sources (M3):** Every dish lists `Ingredient · Local name · Where to buy` for local supermarkets.
- **3-Tier Free AI Resilience:** Fast Gemini Free Tier multi-model fallback → Free Hugging Face Inference Router (5 open-source models) → Instant Built-In Local Fallback DB, plus lazy failure-only `logs/error/errors.log` and Dark (default) / Light switchable theme.

