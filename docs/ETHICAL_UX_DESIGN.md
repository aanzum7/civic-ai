# CivicAssistant — Ethical UX Design & Signifier Mapping

## 1. Ethical Design Principles (Anti-Dark-Pattern Architecture)

CivicAssistant implements four Responsible AI pillars—**Data Sovereignty**, **Open-Source Transparency**, **Equity & Inclusion**, and **Bounded GenAI Utility**:

| Ethical Principle | Anti-Pattern Avoided | CivicAssistant Implementation |
| --- | --- | --- |
| **Zero-Friction / No Coercion** | Mandatory sign-up wall or buried "Skip" link | Home opens directly in **Guest Mode (RAM-Only)** with **`Save and continue`** as the primary CTA; saved IDs live inside a collapsed expander (`Optional: sign in or create a saved ID`). |
| **Explicit Hardware Consent** | Auto-opening the user's webcam on tab switch | Both **Letters** and **Food** default to **File upload**; **Camera scanner** requires an explicit **`Allow & open camera`** click with a RAM-only wipe notice and a **`Close camera`** control. |
| **Honest System Status** | Disguising offline fallback data as live AI | M1 Action Plans explicitly display `:green-badge[Live AI]` vs `:orange-badge[Local DB]` alongside *"Bounded GenAI summary — informational only, not legal advice."* Food translations display *"Check the original label for allergies."* |
| **Transparent Privacy Audit** | Hiding what was redacted before AI processing | M1 displays each masked finding as a readable tint card (`Label: original → <TOKEN>`), expandable full table (> 6 items), manual term masker, and editable redacted text preview before unlocking AI generation. |
| **Positive, Isolated Gamification** | Guilt-tripping streaks or mixed cross-tab scores | **Letters**, **Food**, and **Cues** each render their own isolated warm-peach XP progress card (`core/gamification.py`) with positive `st.toast` feedback and zero penalties. |
| **Fail-Closed Privacy & Easy Exit** | Silently leaking PII or making deletion hard ("Roach Motel") | Outbound `PIILeakGuardError` blocks unmasked PII; **`Clear`** resets any module in one tap; **`Delete all my data · Art. 17`** erases all data immediately. |

---

## 2. Visual System & Signifier vs. Affordance Mapping

Implemented in `.streamlit/config.toml` and `core/figma_ui.py` (matched to Figma file `6W4g3gwBOYZSl8Sbi93Lzs`): Light theme default (`#F4F5FF` canvas, `#FFFFFF` cards, `20px` card radius, `30px` pill buttons, `#4F46E5 → #0F766E` gradient hero & primary CTAs, `#FFF0EA` / `#FF7A59` XP cards, `#EEF0FF` tint cards, `#0E1330` / `#2EE6C5` scanner viewfinder) with switchable Dark theme (`#0E1330` canvas).

| UI Element | Affordance (What It Does) | Signifier (How It Signals Action & State) |
| --- | --- | --- |
| **Primary Pill CTA (`type="primary"`)** | Executes the single main action (`Save and continue`, `Generate action plan`, `Generate 5 food`, `Generate 5 cues`, `Regenerate`) | Indigo-to-teal gradient fill (`#4F46E5 → #0F766E`), `30px` pill radius, clear verb label |
| **Secondary Pill Action (`type="secondary"`)** | Resets view, switches mode, or loads sample (`Clear`, `Try sample letter`, `Close camera`, inactive nav pills) | White bordered pill (`#E2E5F6` border) visually subordinate to primary CTA |
| **Scanner Viewfinder (`render_scanner_viewfinder`)** | Shows active File upload vs Camera scan state | Dark `#0E1330` frame with neon-teal `#2EE6C5` corner brackets, animated scan line, and concise supported-format subtitle |
| **M1 Mandatory PII Gate** | Blocks Action Plan generation until user inspects & approves masked text | Bordered checkbox card (`I checked the masked text`) paired with disabled `Generate action plan` primary button until checked and clean |
| **Bottom 4-Pill Bar & Sidebar** | Navigates cleanly across core screens (`Home \| Letters \| Food \| Cues`) and `Privacy & Account` | Active bottom pill highlighted in gradient primary style; collapsible sidebar exposes `Privacy & Account`, active mode badge, preferences, and Privacy Shield |
| **M3 Ingredient Shopping Table** | Shows exact local supermarket names & stores for every dish | Expandable `Local ingredients & where to buy` table (`Ingredient · Local name · Where to buy`) + `❤️`, `👎`, `⭐` controls with tooltips |
