# CivicAssistant — Privacy-First Civic AI Companion

> **GDPR-by-Design Civic AI MVP** — Verified with **AIDLC** (`29/29` step gates + `39/39` automated tests).

**CivicAssistant** helps students, migrants, and newcomers navigate bureaucracy and daily life in a new city without sending raw personal data to cloud AI:

- **Home (`Your details`):** Zero-login Guest Mode by default (RAM-only) with editable home/current city, country, and `Veg / Non-Veg` diet (`Save and continue`), plus an optional collapsed saved-ID login/create panel (`USR-XXXX-XXXX` + PBKDF2 4-digit PIN).
- **Letters (`Letter & Form Guide`):** File upload (up to 5 files: `.pdf`, `.txt`, `.png`, `.jpg`, `.jpeg`, `.webp`) or permission-gated camera scanner → RAM-only OCR (`PyMuPDF` + cached `RapidOCR`) with immediate byte wipe → 3-layer PII redaction (German/EU regex & Presidio + optional local Ollama LLM + exact-span LLM audit) → masked review cards & manual mask editor → mandatory human approval gate (`I checked the masked text`) → step-by-step Action Plan with isolated Letters XP (`+20 XP` scan, `+25 XP` per step).
- **Food (`Safe Food Advice`):** Top 5 home-cuisine dishes adapted to local supermarkets (Set A / Set B) with **Local name** & **Where to buy** tables, `Tried it`, `❤️` / `👎` feedback, `⭐` Favorites, isolated Food XP (`+15 XP` tried, `+10 XP` favorite up to 5), plus a **Food Label / Menu Translator** (file upload or permission-gated camera scan → English summary + allergens).
- **Cues (`Cultural Cues`):** 24h-cached Top 5 local civic & cultural cues (Set A / Set B) with `Why it matters & Do / Don't`, Regenerate / Clear, and isolated Cues XP (`+20 XP` per cue).
- **Privacy (`Privacy & Account`):** Sidebar-linked hub with **Account** (session status, city & diet editor, Light/Dark theme indicator), **Data Sovereignty** (`Art. 15` View, `Art. 20` Export/Restore JSON, `Art. 17` Instant Erasure), and **Privacy & GDPR** (4 pillars + Step 1–7 transparency matrix).

## Resilient 3-Tier Free AI Stack (\$0.00 / month)

1. **Tier 1 — Google Gemini Free Tier:** `gemini-3.5-flash-lite` → `gemini-3.1-flash-lite` → `gemini-flash-lite-latest` → `gemini-3-flash-preview`
2. **Tier 2 — Hugging Face Inference Router** *(optional `HF_TOKEN`)*: `Qwen/Qwen2.5-7B-Instruct` → `meta-llama/Llama-3.1-8B-Instruct` → `mistralai/Mistral-7B-Instruct-v0.3` → `google/gemma-2-9b-it` → `HuggingFaceH4/zephyr-7b-beta`
3. **Tier 3 — Built-In Local Fallback DB:** Offline fallback for M1 (sample letter & action plan), M2 (Hamburg Set A & Set B cues), and M3 (10 Dhaka → Hamburg Non-Veg & Veg dishes + food label allergen fallback).

## Repository Structure

```text
├── app.py                              # Thin Streamlit runner (~100 lines) dispatching to modules/
├── PRD.md                              # Product Requirements Document
├── requirements.txt                    # Runtime dependencies
├── requirements-dev.txt                # Dev/test dependencies (pytest, ruff, psutil)
├── .streamlit/
│   ├── config.toml                     # Figma Light (default) + Dark theme & 10 MB upload cap
│   └── secrets.toml.example            # Template for GEMINI_API_KEY, HF_TOKEN & CIVICASSISTANT_DB_PATH
├── core/
│   ├── models.py                       # Pydantic v2 domain models & AI response contracts
│   ├── auth_storage.py                 # Guest RAM mode, USR-ID + PBKDF2 PIN, SQLite/InMemory store, Art. 15/17/20
│   ├── context_ui.py                   # First-run City & Diet confirmation gate for Cues & Food
│   ├── pii_engine.py                   # RAM-only PyMuPDF/RapidOCR + 3-layer PII detection & manual masking
│   ├── gemini_service.py               # Multi-provider AI client (Gemini + HF Router) + outbound PII firewall
│   ├── fallback_data.py                # Offline fallback DB for M1, M2 (Set A/B), M3 (Non-Veg/Veg) & label translation
│   ├── figma_ui.py                     # Figma UI primitives (gradient hero, peach XP card, tint cards, scanner viewfinder)
│   ├── gamification.py                 # Isolated per-page progress & XP calculators (Letters / Cues / Food)
│   ├── gdpr_notices.py                 # Step 1–7 GDPR Article notices & global status formatter
│   └── error_logger.py                 # Lazy failure-only logs/error/errors.log + noisy log & WinError 10054 silencer
├── modules/
│   ├── navigation.py                   # Iconized sidebar & 4-pill bottom bar (Home | Letters | Food | Cues)
│   ├── onboarding.py                   # Home: Your details (Save and continue) + optional saved ID
│   ├── letter_guide.py                 # Letters: File/Camera scan -> PII review cards -> Gate -> Action Plan
│   ├── safe_food.py                    # Food: Top 5 dishes (Set A/B) + Favorites + File/Camera Label Translator
│   ├── cultural_cues.py                # Cues: Top 5 cultural cues (Set A/B) + Regenerate & Clear
│   └── privacy_hub.py                  # Privacy & Account: Account | Data Sovereignty | Privacy & GDPR
├── docs/
│   ├── TECHNICAL_DOCUMENTATION.md      # Architecture, module map, 3-layer PII, 3-tier AI & deployment runbook
│   ├── DATA_MODELS_AND_CONTRACTS.md    # Pydantic v2 schemas, SQLite table & portable JSON contract
│   ├── GDPR_COMPLIANCE_ARCHITECTURE.md # Article-by-article GDPR enforcement matrix & firewall invariants
│   └── ETHICAL_UX_DESIGN.md            # Anti-dark-pattern design & signifier/affordance mapping
├── aidlc/
│   ├── AIDLC_FRAMEWORK.md              # AIDLC hierarchy & verification gate rules
│   ├── EXECUTION_TRACKER.md            # Live 29/29 [OK] phase tracker
│   ├── phases/                         # Phase 0–4 step specifications
│   └── scripts/run_aidlc_checks.py     # Automated AIDLC Step-Gate Runner
└── tests/                              # 39 automated unit, GDPR, fallback & Streamlit AppTest checks
```

## Quick Start

```powershell
# 1. Install dependencies
pip install -r requirements.txt

# 2. Configure API key (optional — works offline via local fallback DB)
Copy-Item .streamlit\secrets.toml.example .streamlit\secrets.toml
# Edit .streamlit\secrets.toml and set GEMINI_API_KEY (and optional HF_TOKEN)

# 3. Run the app
streamlit run app.py

# 4. Run full verification suite
python -m unittest discover -s tests -v
python aidlc/scripts/run_aidlc_checks.py --sync-docs
```
