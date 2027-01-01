"""CivicAssistant — Thin Streamlit Application Runner (Exact Figma 5-Tab Mobile UI, No Sidebar).

Routes cleanly to dedicated feature modules under `modules/`:
  - `modules.onboarding`     -> Home: Your details (Home city & country, City now, Diet) + Save / Erase
  - `modules.letter_guide`   -> Letters: Camera/File/Text input -> PII review & gate -> Action Plan
  - `modules.safe_food`      -> Food: Top 5 local dishes + always-visible Label/Menu Translator
  - `modules.cultural_cues`  -> Cues: Top 5 local cultural cues with Learned XP toggles & Regenerate
  - `modules.privacy_hub`    -> Privacy: Download data, 2-step Delete data, GDPR Principles/Rights/AI cards
  - `modules.navigation`     -> Exact Figma 5-pill top navigation bar (Home | Letters | Food | Cues | Privacy)
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Callable

import streamlit as st

from core.auth_storage import (
    InMemoryStateStore,
    SQLiteStateStore,
    StateStorageBackend,
    init_session_state,
)
from core.error_logger import silence_noisy_library_logs
from core.figma_ui import format_context_subtitle, inject_figma_styles, render_hero_header
from core.gemini_service import GeminiService
from core.models import UserState
from modules.cultural_cues import render_cultural_cues
from modules.letter_guide import render_letter_guide
from modules.navigation import NAV_OPTIONS, render_top_pill_nav
from modules.onboarding import render_onboarding_screen
from modules.privacy_hub import render_privacy_hub
from modules.safe_food import render_safe_food


@st.cache_resource
def get_state_store() -> StateStorageBackend:
    """Return process-scoped local SQLite store ($0.00/mo); Guest mode never writes rows.

    Falls back cleanly to system tempdir or in-memory storage on read-only cloud mounts.
    """
    db_path = os.environ.get("CIVICASSISTANT_DB_PATH", "").strip()
    if db_path.lower() == ":memory:":
        return InMemoryStateStore()

    candidates = [
        Path(db_path) if db_path else Path(__file__).resolve().parent / "data" / "civicassistant_local.db",
        Path(tempfile.gettempdir()) / "civicassistant_local.db",
    ]
    for candidate in candidates:
        try:
            return SQLiteStateStore(candidate)
        except OSError:
            continue
        except Exception:
            continue
    return InMemoryStateStore()


@st.cache_resource
def get_gemini_service() -> GeminiService:
    """Return process-scoped multi-provider free AI client (Gemini + Hugging Face)."""
    return GeminiService()


def _resolve_active_tab() -> str:
    """Resolve active 5-tab view while staying compatible with onboarding_completed state."""
    active_view = str(st.session_state.get("active_nav", "Home"))
    if not st.session_state.get("onboarding_completed", False) and active_view not in {"Privacy"}:
        return "Home"
    if active_view not in NAV_OPTIONS:
        active_view = "Home"
        st.session_state["active_nav"] = active_view
    return active_view


def _dispatch_page(
    active_view: str,
    state: UserState,
    service: GeminiService,
    store: StateStorageBackend,
) -> None:
    """Dispatch the active navigation route to its dedicated feature module."""
    routes: dict[str, Callable[[], None]] = {
        "Home": lambda: render_onboarding_screen(state=state, store=store),
        "Letters": lambda: render_letter_guide(state=state, service=service, store=store),
        "Food": lambda: render_safe_food(state=state, service=service, store=store),
        "Cues": lambda: render_cultural_cues(state=state, service=service, store=store),
        "Privacy": lambda: render_privacy_hub(state=state, store=store),
    }
    routes.get(active_view, routes["Home"])()


def main() -> None:
    """Bootstrap CivicAssistant and render the persistent Figma Header + 5-Pill Top Nav."""
    silence_noisy_library_logs()
    st.set_page_config(
        page_title="CivicAssistant",
        page_icon=":material/shield:",
        layout="centered",
        initial_sidebar_state="collapsed",
    )
    inject_figma_styles()

    store = get_state_store()
    service = get_gemini_service()
    state = init_session_state(st.session_state)

    active_view = _resolve_active_tab()

    # Persistent Figma Gradient Hero Header + Touch-Slideable < > Top Bar (no sidebar!)
    render_hero_header(format_context_subtitle(state.context))
    render_top_pill_nav(active_tab=active_view)

    nav_dir = str(st.session_state.get("nav_transition_dir", "next"))
    stage_dir = "prev" if nav_dir == "prev" else "next"
    with st.container(key=f"page_stage_{stage_dir}_{active_view.lower()}"):
        _dispatch_page(active_view=active_view, state=state, service=service, store=store)


if __name__ == "__main__":
    main()
