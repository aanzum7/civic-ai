# CivicAssistant — Technical Documentation & System Architecture

**Version:** 2.0 (Shipped End-to-End Implementation — Aligned to PRD v4.1)  
**Target Runtime:** Python 3.11+ | Streamlit >= 1.57 | `google-genai` + Optional Hugging Face Router + Optional Local Ollama  
**Cost Envelope:** \$0.00 / month  
**Memory Ceiling:** < 450 MB RSS (Streamlit Community Cloud safe margin)

---

## 1. System Architecture Overview

CivicAssistant uses a **Zero-Raw-PII-Egress Mobile-First Architecture** combining RAM-only OCR, 3-layer PII detection, a 3-tier free AI fallback gateway, and isolated per-page progress tracking.

```mermaid
flowchart TD
    U["User Browser (Dark Default / Light Switchable)"] --> P1["Page 1: Save & Go (modules/onboarding.py)"]
    P1 --> APP["Thin Runner (app.py + modules/navigation.py)"]

    APP --> M1["Letters: Letter & Form Guide (modules/letter_guide.py)"]
    APP --> M2["Cues: Cultural Cues (modules/cultural_cues.py)"]
    APP --> M3["Food: Safe Food Advice (modules/safe_food.py)"]
    APP --> ETH["Privacy & Account Hub (modules/privacy_hub.py)"]

    M1 -->|"Bytes (RAM only)"| PII["3-Layer PII Engine (core/pii_engine.py)"]
    PII -->|"1. PyMuPDF / Cached RapidOCR + Immediate Byte Wipe"| L1["Layer 1: German/EU Regex + Address Heuristics + Presidio"]
    L1 -->|"2. Optional localhost:11434"| L2["Layer 2: Local Ollama LLM (100% On-Device)"]
    L2 -->|"3. Exact-Span Translate & Audit"| GATE["Collapsible Found & Masked Table + Human Gate (Art. 25)"]
    GATE -->|"User-Approved Masked Payload ONLY"| FW["Outbound PII Firewall (core/gemini_service.py)"]

    M2 -->|"Minimized Context: city, country (24h Cache)"| FW
    M3 -->|"Minimized Context: origin, city, diet, feedback (24h Cache)"| FW

    FW -->|"Tier 1 (12s cap)"| GEM["Gemini Free Models (3.5-flash-lite / 3.1-flash-lite / ...)"]
    GEM -->|"On busy/down"| HF["Tier 2: Free Hugging Face Router (Qwen2.5 / Llama-3.1 / Mistral / Gemma2)"]
    HF -->|"On offline/no key"| FB["Tier 3: Instant Local Fallback DB (core/fallback_data.py)"]

    ETH -->|"Guest: RAM-only / Optional ID+PIN: PBKDF2"| DB["Local SQLite (data/civicassistant_local.db)"]
```

---

## 2. Module Responsibilities

| File | Layer | Responsibility |
| --- | --- | --- |
| `app.py` | Runner | Thin entrypoint (~80 lines): caches `StateStorageBackend` and `GeminiService`, configures page, and dispatches cleanly to `modules/*` |
| `modules/navigation.py` | Navigation | Clean iconized sidebar, 4-pill top navigation (`Letters · Cues · Food · Privacy`), and callback-safe **`← Prev · Home · Next →`** footer |
| `modules/onboarding.py` | Onboarding | Page 1 direct zero-login **Save & Go** screen (editable city & diet) + optional collapsed saved-ID login/create |
| `modules/privacy_hub.py` | Privacy Hub | Dedicated **Privacy & Account** tab (`Account · Data Sovereignty · Privacy & GDPR`) implementing Art. 15/17/20 controls & theme guidance |
| `core/models.py` | Domain | Pydantic v2 contracts: `SharedContext` (default `Dhaka, Bangladesh → Hamburg, Germany · Non-Veg`), `MaskedFinding`, `RedactionReport`, `ActionStep`, `CulturalNorm`, `IngredientItem`, `DishRecommendation`, `UserState` |
| `core/auth_storage.py` | Security & Persistence | Guest-by-default RAM mode (`GUEST-SESSION`), random `USR-XXXX-XXXX` IDs, 16-byte salted `PBKDF2-HMAC-SHA256` (100k iterations, constant-time `hmac.compare_digest`), `SQLiteStateStore` with deterministic connection closing (`@contextmanager`), Art. 15/17/20 View/Export/Import/Purge |
| `core/context_ui.py` | Shared UI | Reusable City & Diet confirmation gate for M2/M3 when user requests a context change |
| `core/pii_engine.py` | Privacy Core | RAM-only `PyMuPDF` + process-cached singleton `RapidOCR` with explicit byte zeroing & `gc.collect()`; German/EU regex + address-block heuristics (names, multi-line addresses, IBAN, BIC, Steuer-ID, unlabeled SVNR like `0 970198 A 235`, MRZ lines, Geburtsort, Nationalität, Kunden-/Vertragsnummer, phones); auto-detected local Ollama LLM (`localhost:11434`); deterministic span replacement (`apply_detected_items_to_report`) & manual masking (`apply_manual_mask`) |
| `core/gemini_service.py` | AI Gateway | 3-tier free AI router: Tier 1 fast Gemini Free Tier (`12s` timeout, automatic model fallback & healthy-model pinning) → Tier 2 free Hugging Face Inference Router (`5` open-source models via stdlib `urllib.request`) → structured error caught by Tier 3 Local DB; hard `PIILeakGuardError` outbound firewall; AFC disabled |
| `core/fallback_data.py` | Resilience | Complete offline database: Hamburg Anmeldung sample letter + 4-step plan, Top 5 Hamburg cultural cues, and 10 Dhaka → Hamburg dishes (5 Non-Veg + 5 Veg) with German shelf names & Hamburg store sources |
| `core/gamification.py` | Engagement | Isolated per-page progress & XP calculators (`compute_letters_progress`, `compute_cues_progress`, `compute_food_progress`) — never mixed across pages |
| `core/gdpr_notices.py` | Compliance | Centralized Step 1–7 GDPR Article explanations and global status formatter |
| `core/error_logger.py` | Observability | Lazy failure-only `logs/error/errors.log` (never created when healthy, PII-sanitized on write) + library log silencer (`RapidOCR`, `google_genai`, `httpx`) + Windows `WinError 10054` Proactor suppression |
| `modules/letter_guide.py` | Letter & Form Guide | Auto-collapsing Upload box, live `st.status` scan loader, collapsible **What was found & masked** table + **Sent to LLM / Edit & mask more**, mandatory approval gate, Clear & Regenerate, non-legal disclaimer, isolated Letters XP |
| `modules/cultural_cues.py` | Cultural Cues | Top-level `@st.cache_data(ttl=86400)` norms loader, `All / To learn / Learned` filter pills, Clear & Regenerate, isolated Cues XP |
| `modules/safe_food.py` | Safe Food Advice | Top-level `@st.cache_data(ttl=86400)` cuisine loader, **Local Ingredients & Where to Buy** table per dish, `All / Quick (≤ 30m) / Untried` filter pills, `❤️` / `👎` / `⭐` Favorites, Clear & Regenerate, isolated Food XP |

---

## 3. Security, Performance & Console Hygiene

- **Process-Cached Heavy Singletons:** `RapidOCR` ONNX models, `Presidio` (if installed), `SQLiteStateStore`, and `GeminiService` are loaded **once per process**, keeping RAM safely under 450 MB and avoiding multi-second page reloads.
- **Top-Level 24h Caching:** M2 and M3 use module-level `@st.cache_data(ttl=86400, max_entries=200)` with `_service` excluded from hashing; tapping **Regenerate** explicitly clears the cache for fresh generation.
- **Clean Console:** RapidOCR INFO logs, GenAI AFC warnings, and Windows `asyncio` `WinError 10054` browser-disconnect tracebacks are cleanly suppressed; real failures are written on demand to gitignored `logs/error/errors.log`.
- **Dual Dark/Light Theme:** `.streamlit/config.toml` sets `base = "dark"` (midnight navy `#0D1520` + civic teal `#0D9488`) alongside `[theme.light]` (`#F8FAFC` + `#0F766E`), enabling instant Dark/Light switching in Streamlit Settings.

---

## 4. Deployment Runbook (Streamlit Community Cloud — \$0.00/mo)

1. Push repository to GitHub (`.gitignore` excludes `.streamlit/secrets.toml`, `data/`, `logs/`, `*.db`).
2. Deploy `app.py` on [share.streamlit.io](https://share.streamlit.io) with Python `3.11+`.
3. Add Secrets in App Settings:
   ```toml
   GEMINI_API_KEY = "your-google-ai-studio-free-tier-key"
   # Optional Tier-2 fallback:
   # HF_TOKEN = "your-free-huggingface-token"
   ```
4. Verify all 38 tests & 29 AIDLC gates pass before release:
   ```powershell
   python -m unittest discover -s tests
   python aidlc/scripts/run_aidlc_checks.py --sync-docs
   ```
