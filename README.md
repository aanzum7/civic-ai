# CivicAssistant — Privacy-First Civic AI Companion

> **Civic AI Project · Privacy-First Integration** — Built with an **AI-Driven Development Lifecycle (AIDLC)** (`29/29` verified AIDLC step gates + `38/38` automated tests).

**CivicAssistant** helps students, migrants, and newcomers safely navigate civic bureaucracy and daily life in a new city without leaking personal data to cloud translators:

- **Letters (`Letter & Form Guide`):** RAM-only PDF/photo OCR (`PyMuPDF` + cached `RapidOCR`) → 3-Layer PII scrubbing (German/EU local rules + auto-detected local Ollama LLM + translate-then-mask exact-span audit) → collapsible **Found & Masked** audit table (`Original value → Sent to LLM as`) → bounded GenAI step-by-step action cards with non-legal disclaimer.
- **Cues (`Cultural Cues`):** Cached (`24h`) Top 5 local civic & cultural norms with interactive filters (`All · To learn · Learned`), Clear/Regenerate, and isolated Cues XP progress.
- **Food (`Safe Food Advice`):** Top 5 home-cuisine dishes adapted to local supermarkets—including **Local Shelf Name** and **Where to Buy (Source)** for every ingredient—with `Tried it`, `❤️` / `👎` feedback, `⭐` Favorites, and isolated Food XP progress.
- **Privacy (`Privacy & Account`):** Dedicated hub for Account (optional `USR-XXXX-XXXX` + PBKDF2 4-digit PIN), **Data Sovereignty** (`Art. 15` View, `Art. 20` Export/Restore JSON, `Art. 17` Instant Erasure), and **Privacy & GDPR** transparency.

## Resilient 3-Tier Free AI Stack (\$0.00 / month)

1. **Tier 1 — Fast Google Gemini Free Tier:** `gemini-3.5-flash-lite` → `gemini-3.1-flash-lite` → `gemini-flash-lite-latest` → `gemini-3-flash-preview`
2. **Tier 2 — Free Open-Source Hugging Face Router** *(optional `HF_TOKEN`)*: `Qwen2.5-7B-Instruct` → `Llama-3.1-8B-Instruct` → `Mistral-7B-Instruct-v0.3` → `gemma-2-9b-it` → `zephyr-7b-beta`
3. **Tier 3 — Instant Built-In Local Fallback DB:** Full offline support tailored for `Dhaka, Bangladesh → Hamburg, Germany` (`Non-Veg` & `Veg`) so the app never fails even offline.

## Repository Structure

```text
├── app.py                              # Thin application runner (~80 lines) routing cleanly to feature modules
├── PRD.md                              # Product Requirements Document (v4.1)
├── requirements.txt                    # Runtime dependencies
├── .streamlit/
│   ├── config.toml                     # Slide-matched Dark (default) + Light dual theme & 10 MB upload cap
│   └── secrets.toml.example            # Template for GEMINI_API_KEY & optional HF_TOKEN
├── core/
│   ├── models.py                       # Pydantic v2 domain models (SharedContext, MaskedFinding, IngredientItem, UserState)
│   ├── auth_storage.py                 # Guest-by-default RAM mode, USR-ID + PBKDF2 PIN, SQLite store, Art. 15/17/20
│   ├── context_ui.py                   # Reusable City & Diet confirmation gate
│   ├── pii_engine.py                   # RAM-only PyMuPDF/RapidOCR + German/EU rules + local Ollama LLM + manual mask
│   ├── gemini_service.py               # Multi-provider Free AI client (Gemini + HF Router) + outbound PII firewall
│   ├── fallback_data.py                # Complete offline fallback DB for M1, M2, and M3 (Non-Veg & Veg)
│   ├── gamification.py                 # Isolated per-page progress, XP & positive nudges (Letters / Cues / Food)
│   ├── gdpr_notices.py                 # Centralized Step 1–7 GDPR Article notices & global status formatter
│   └── error_logger.py                 # Lazy failure-only `logs/error/errors.log` + console log & WinError 10054 silencer
├── modules/
│   ├── navigation.py                   # Sidebar, top pill nav (Letters · Cues · Food · Privacy) & Prev/Home/Next footer
│   ├── onboarding.py                   # Page 1: Zero-login Save & Go + optional saved ID login/create
│   ├── letter_guide.py                 # Letter & Form Guide (collapsible audit gate, Found & Masked table, Clear/Regen)
│   ├── cultural_cues.py                # Cultural Cues (24h cache, filter pills, isolated XP, Clear/Regen)
│   ├── safe_food.py                    # Safe Food Advice (local shelf names & store sources, Favorites, Clear/Regen)
│   └── privacy_hub.py                  # Privacy & Account Hub (Account · Data Sovereignty · Privacy & GDPR)
├── docs/
│   ├── TECHNICAL_DOCUMENTATION.md      # System architecture, 3-layer PII, 3-tier AI fallback & deployment runbook
│   ├── DATA_MODELS_AND_CONTRACTS.md    # Pydantic schemas & portable JSON contracts
│   ├── GDPR_COMPLIANCE_ARCHITECTURE.md # Article-by-Article GDPR matrix & PII firewall invariants
│   └── ETHICAL_UX_DESIGN.md            # Ethical design, Signifier vs. Affordance & Flat 2.0 rationale
├── aidlc/
│   ├── AIDLC_FRAMEWORK.md              # AIDLC methodology & gate rules
│   ├── EXECUTION_TRACKER.md            # Live 29/29 [OK] phase tracker
│   ├── phases/                         # Phase 0–4 Task → Subtask → Step → Check Test specs
│   └── scripts/run_aidlc_checks.py     # Automated AIDLC Step-Gate Runner
└── tests/                              # 38 automated unit, GDPR, fallback & Streamlit AppTest checks
```

## Quick Start

```powershell
# 1. Install dependencies
pip install -r requirements.txt

# 2. Configure API key (optional — works offline via local fallback DB too)
Copy-Item .streamlit\secrets.toml.example .streamlit\secrets.toml
# Edit .streamlit\secrets.toml and add GEMINI_API_KEY (and optional HF_TOKEN)

# 3. Run the app
streamlit run app.py

# 4. Run full verification suite
python -m unittest discover -s tests
python aidlc/scripts/run_aidlc_checks.py --sync-docs
```
