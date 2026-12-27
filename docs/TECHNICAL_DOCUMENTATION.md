# CivicAssistant — Technical Documentation & System Architecture

**Version:** 2.1 (Aligned to Current Shipped Implementation)  
**Target Runtime:** Python 3.11+ | Streamlit >= 1.57 | `google-genai` + Optional Hugging Face Router + Optional Local Ollama  
**Cost Envelope:** \$0.00 / month  
**Memory Ceiling:** < 450 MB RSS (Streamlit Community Cloud safe margin)

---

## 1. System Architecture Overview

CivicAssistant uses a **Zero-Raw-PII-Egress Mobile-First Architecture** combining RAM-only extraction, 3-layer PII scrubbing, a 3-tier free AI fallback gateway, and isolated per-page progress tracking.

```mermaid
flowchart TD
    U["User Browser (Light Default / Dark Switchable)"] --> P1["Home: Your details (modules/onboarding.py)"]
    P1 --> APP["Thin Runner (app.py + modules/navigation.py)"]

    APP --> M1["Letters: Letter & Form Guide (modules/letter_guide.py)"]
    APP --> M3["Food: Safe Food & Label Translator (modules/safe_food.py)"]
    APP --> M2["Cues: Cultural Cues (modules/cultural_cues.py)"]
    APP --> PRIV["Privacy & Account Hub (modules/privacy_hub.py)"]

    M1 -->|"File/Camera Bytes (RAM only)"| PII["3-Layer PII Engine (core/pii_engine.py)"]
    PII -->|"1. PyMuPDF / Cached RapidOCR / UTF-8 + Byte Wipe"| L1["Layer 1: German/EU Regex + Presidio"]
    L1 -->|"2. Optional localhost:11434"| L2["Layer 2: Local Ollama LLM (100% On-Device)"]
    L2 -->|"3. Translate & Exact-Span Audit"| GATE["Review Cards + Manual Mask + Mandatory Human Gate (Art. 25)"]
    GATE -->|"User-Approved Masked Payload ONLY"| FW["Outbound PII Firewall (core/gemini_service.py)"]

    M2 -->|"Minimized Context: city, country (24h Cache)"| FW
    M3 -->|"Minimized Context: origin, city, diet, feedback (24h Cache) / Label Text"| FW

    FW -->|"Tier 1 (12s timeout)"| GEM["Gemini Free Models (3.5-flash-lite / 3.1-flash-lite / flash-lite-latest / 3-flash-preview)"]
    GEM -->|"On busy/unavailable"| HF["Tier 2: Hugging Face Router (Qwen2.5 / Llama-3.1 / Mistral / Gemma2 / Zephyr)"]
    HF -->|"On offline/no key"| FB["Tier 3: Built-In Local Fallback DB (core/fallback_data.py)"]

    PRIV -->|"Guest: RAM-only / Optional ID+PIN: PBKDF2"| DB["SQLiteStateStore (data/civicassistant_local.db)"]
```

---

## 2. Module Responsibilities

| File | Layer | Responsibility |
| --- | --- | --- |
| `app.py` | Runner | Thin entrypoint (~100 lines): silences library logs, sets centered page config, injects Figma styles, caches `StateStorageBackend` & `GeminiService`, initializes Guest session, renders sidebar, routes Home / Letters / Food / Cues / Privacy, and renders bottom 4-pill nav |
| `core/figma_ui.py` | UI Primitives | Figma visual system (`6W4g3gwBOYZSl8Sbi93Lzs`): mobile-column CSS (`470px`), gradient hero & primary pill buttons (`#4F46E5 → #0F766E`), peach XP card (`#FFF0EA` / `#FF7A59`), soft-indigo tint cards (`#EEF0FF`), GDPR pill card, dark scanner viewfinder (`#0E1330` / `#2EE6C5` brackets & scan line) |
| `modules/navigation.py` | Navigation | Collapsible iconized sidebar (mode badge, theme, city/diet, Home + feature links, Privacy Shield) & 4-pill bottom bar (`Home \| Letters \| Food \| Cues`) |
| `modules/onboarding.py` | Home | Zero-login `"Your details"` form (`Save and continue`), inline GDPR pill, and collapsed `"Optional: sign in or create a saved ID"` panel (`Login` / `Create ID`) |
| `modules/letter_guide.py` | Letters (M1) | 3-state workflow: (1) File upload (up to 5 files: PDF/TXT/PNG/JPG/JPEG/WEBP) or permission-gated Camera scanner + Sample letter; (2) Masked finding tint cards, full table (>6 items), manual mask & editor, mandatory `I checked the masked text` gate; (3) Action Plan cards (`+25 XP`/step), non-legal disclaimer, `Live AI`/`Local DB` badge, `Regenerate plan` & `Clear and add new document` |
| `modules/safe_food.py` | Food (M3) | 3-state workflow: (1) `Generate 5 food` + File/Camera Food Label & Menu Translator (`Try sample label translation`); (2) `Discover` & `Favorites` tabs with 5 dish cards (Set A/B), `Local ingredients & where to buy` table, `Tried it`, `❤️`/`👎`/`⭐`, `Regenerate` & `Clear`; (3) English label translation card with allergens & allergy disclaimer |
| `modules/cultural_cues.py` | Cues (M2) | Top-level `@st.cache_data(ttl=86400, max_entries=200)` cues loader; 5 bordered cue cards (Set A/B) with checkboxes (`+20 XP`) and `Why it matters & Do / Don't` expander, `Regenerate` & `Clear` |
| `modules/privacy_hub.py` | Privacy Hub | Segmented `Account \| Data Sovereignty \| Privacy & GDPR` hub: session controls, `City & diet` editor, theme indicator, Art. 15/17/20 View/Export/Restore/Erase, 4 pillars & Step 1–7 matrix |
| `core/models.py` | Domain | Pydantic v2 models: `SharedContext` (`extra="forbid"`), `ActionStep`, `ActionPlanResponse`, `CulturalNorm`, `CulturalNormsResponse`, `IngredientItem`, `DishRecommendation`, `CuisineResponse`, `FoodLabelTranslation`, `MaskedFinding`, `RedactionReport`, `UserState` |
| `core/auth_storage.py` | Auth & Storage | Guest-by-default (`GUEST-SESSION`), `USR-XXXX-XXXX` generator, 4-digit PIN validator, 16-byte salted `PBKDF2-HMAC-SHA256` (100k iterations, `hmac.compare_digest`), `InMemoryStateStore`, `SQLiteStateStore` (`@contextmanager`), Art. 15/17/20 helpers |
| `core/context_ui.py` | Shared UI | Reusable first-run `Confirm your city & diet first` gate for Cues & Food when `context_confirmed` is `False` |
| `core/pii_engine.py` | Privacy Core | RAM-only extraction (`PyMuPDF`, cached `RapidOCR`, UTF-8 `.txt`) with byte zeroing & `gc.collect()`; Layer 1 `Presidio` (`en_core_web_sm`) + German/EU regex & address-block heuristics; Layer 2 optional local Ollama (`CIVICASSISTANT_OLLAMA_URL`, `CIVICASSISTANT_OLLAMA_MODEL`); Layer 3 `apply_detected_items_to_report()` & `apply_manual_mask()`; `detect_residual_pii()` |
| `core/gemini_service.py` | AI Gateway | Tier 1 Gemini Free Tier (`12s` HTTP timeout, automatic model fallback, healthy-model pinning, AFC disabled; exponential backoff for injected/rate-limited clients) → Tier 2 Hugging Face Inference Router (`urllib.request`) → error caught by Tier 3 Local DB; fail-closed `assert_no_raw_pii()` (`PIILeakGuardError`) |
| `core/fallback_data.py` | Resilience | Offline DB: Hamburg Anmeldung sample letter + 4-step plan; Hamburg cultural cues (Set A & Set B); 10 Dhaka → Hamburg dishes (5 Non-Veg + 5 Veg, Set A & Set B) with local names & stores; offline food label & allergen fallback |
| `core/gamification.py` | Engagement | Isolated per-page progress & XP (`compute_letters_progress`, `compute_cues_progress`, `compute_food_progress`) |
| `core/gdpr_notices.py` | Compliance | Centralized `GDPR_STEP_NOTICES` (Steps 1–7) and global status header formatter |
| `core/error_logger.py` | Observability | Lazy failure-only `logs/error/errors.log` (PII-sanitized via regex redaction) + `RapidOCR`/`google_genai`/`httpx` log silencer + Windows `WinError 10054` Proactor patch |

---

## 3. Caching, Memory & Runtime Hygiene

- **Process-Cached Resources:** `SQLiteStateStore`, `GeminiService`, `RapidOCR` engine, and `Presidio` `AnalyzerEngine` are initialized once per process, keeping RSS well under the 450 MB limit.
- **24-Hour Data Cache:** M2 (`_cached_norms_payload`) and M3 (`_cached_cuisine_payload`) use `@st.cache_data(ttl=86400, max_entries=200)`; clicking **Regenerate** calls `.clear()` and increments the Set A/B variant counter.
- **Theme Configuration (`.streamlit/config.toml`):** `base = "light"` (`#F4F5FF` / `#4F46E5`) with `[theme.dark]` (`#0E1330` / `#4F46E5`), `Inter` & `JetBrains Mono` fonts, `maxUploadSize = 10`, and `gatherUsageStats = false`.
- **Console & Error Hygiene:** Library INFO logs and Windows `WinError 10054` tab-close resets are silenced; runtime errors append sanitized lines to gitignored `logs/error/errors.log` on demand only.

---

## 4. Environment Variables & Secrets

| Key | Source | Purpose |
| --- | --- | --- |
| `GEMINI_API_KEY` | Env or `.streamlit/secrets.toml` | Primary Tier-1 Google Gemini Free Tier key |
| `HF_TOKEN` / `HUGGINGFACEHUB_API_TOKEN` | Env or `.streamlit/secrets.toml` | Optional Tier-2 Hugging Face Inference Router fallback token |
| `CIVICASSISTANT_DB_PATH` | Env | Optional SQLite DB path (defaults to `data/civicassistant_local.db`; `:memory:` selects `InMemoryStateStore`) |
| `CIVICASSISTANT_OLLAMA_URL` | Env | Optional local Ollama endpoint (default `http://127.0.0.1:11434`) |
| `CIVICASSISTANT_OLLAMA_MODEL` | Env | Optional preferred local Ollama model name |

---

## 5. Deployment & Verification Runbook

1. Push repository to GitHub (`.gitignore` excludes `.streamlit/secrets.toml`, `data/`, `logs/`, `*.db`).
2. Deploy `app.py` on Streamlit Community Cloud with Python `3.11+` and configure secrets (`GEMINI_API_KEY`, optional `HF_TOKEN`).
3. Run all verification checks before release:
   ```powershell
   python -m unittest discover -s tests -v
   python aidlc/scripts/run_aidlc_checks.py --sync-docs
   ```
