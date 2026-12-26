# CivicAssistant — Ethical Design & Signifier vs. Affordance Specification

## 1. Ethical Design Principles (Anti-Dark-Pattern Architecture)

CivicAssistant aligns with the **Ethics & GenAI by Design** framework: **Data Sovereignty**, **Open-Source Transparency**, **Equity & Inclusion**, and **Bounded GenAI Utility**.

| Ethical Principle | Anti-Pattern Avoided | CivicAssistant Implementation |
| --- | --- | --- |
| **Zero-Friction / No Coercion** | Mandatory sign-up wall or hiding "Skip" in fine print | Page 1 opens directly in **Guest Mode (No Login · RAM-Only)** with a single primary **`Save & Go`** CTA; saved IDs are tucked in an optional collapsed expander. |
| **Honest System Status** | Disguising offline fallback data as live AI | Every generated view displays an explicit source signifier: `:green-badge[Live AI]` vs `:orange-badge[Local DB Fallback]`. |
| **Transparent Privacy Audit** | Hiding what was redacted from the user | M1 shows an inspectable **`What was found & masked`** table (`Field (English)` · `Original value` · `Sent to LLM as`) + exact LLM text preview + manual mask input. |
| **Positive, Isolated Gamification** | Guilt-tripping streaks or confusing mixed cross-tab scores | Each page (**Letters**, **Cues**, **Food**) computes its **own separate XP & progress bar** with positive micro-celebrations (`st.toast`) and zero dark-pattern penalties. |
| **Fail-Closed Privacy & Easy Exit** | Silently leaking PII or making deletion difficult ("Roach Motel") | Outbound `PIILeakGuardError` always blocks; **Clear** resets any page in one tap; **Delete all my data · Art. 17** erases everything immediately. |

---

## 2. Signifier vs. Affordance Mapping (Flat 2.0 / Material 3)

CivicAssistant intentionally uses **Modern Flat Design (Flat 2.0 / Material 3)**—clean flat surfaces paired with subtle `12px` card borders, clear button hierarchy, and universal Material Symbols icons—avoiding culturally biased Skeuomorphism and low-affordance Flat 1.0.

| UI Element | Affordance (What It Does) | Signifier (How It Signals Action & State) |
| --- | --- | --- |
| **Primary CTA (`type="primary"`)** | Executes the single main action (`Save & Go`, `Generate action plan`, `Load Top 5`) | Filled civic teal accent + action verb + Material icon |
| **Secondary & Tertiary Actions** | Page-level **`Regenerate`** (`secondary`), **`Clear`** (`tertiary`), sidebar feature links (`tertiary`) | Clear visual weight hierarchy so primary action always stands out |
| **Collapsible M1 Audit Sections** | Keeps mobile viewport short after scan & generation | `st.expander` auto-collapses upload after scan and findings after action steps render |
| **M1 Mandatory PII Gate** | Blocks AI call until human inspects & approves masked text | Triple-coded `:orange-badge[Gate Locked]` → `:green-badge[Gate Unlocked]` + lock icon + disabled button + tooltip |
| **Page Footer Navigation** | Moves cleanly across pages or back to Home | Distributed **`← Prev` · `Home` · `Next →`** bar with explicit destination labels (`← Letters`, `Cues →`) |
| **M3 Shopping Cards** | Shows exactly what to look for on local supermarket shelves | **`Local ingredients & where to buy`** table (`Ingredient` · `Local name` · `Where to buy`) + `❤️` / `👎` / `⭐` tooltips |
