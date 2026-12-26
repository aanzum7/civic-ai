"""CivicAssistant — Thin Streamlit Application Runner (Figma Clickable MVP Architecture).

Routes cleanly to dedicated feature modules under `modules/`:
  - `modules.onboarding`     -> Home: Direct zero-login 'Your details' + Save and continue
  - `modules.letter_guide`   -> Letters: Camera / File scan, PII review cards, Gate & Action Plan
  - `modules.safe_food`      -> Food: 5 local dishes (with shelf names & stores) + Label/Menu Translator
  - `modules.cultural_cues`  -> Cues: 5 local cultural cues with Regenerate (Set A/B) & Clear
  - `modules.privacy_hub`    -> Privacy & Account (Session, GDPR Art. 15/17/20, Transparency)
  - `modules.navigation`     -> Iconized sidebar & exact Figma 4-pill bottom bar (Home | Letters | Food | Cues)
"""

from __future__ import annotations

import os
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
from core.figma_ui import inject_figma_styles
from core.gemini_service import GeminiService
from core.models import UserState
from modules.cultural_cues import render_cultural_cues
from modules.letter_guide import render_letter_guide
from modules.navigation import NAV_OPTIONS, render_bottom_pill_nav, render_sidebar
from modules.onboarding import render_onboarding_screen
from modules.privacy_hub import render_privacy_hub
from modules.safe_food import render_safe_food


@st.cache_resource
def get_state_store() -> StateStorageBackend:
    """Return process-scoped local SQLite store ($0.00/mo); Guest mode never writes rows."""
    db_path = os.environ.get("CIVICASSISTANT_DB_PATH", "").strip()
    if db_path.lower() == ":memory:":
        return InMemoryStateStore()
    resolved = Path(db_path) if db_path else Path(__file__).resolve().parent / "data" / "civicassistant_local.db"
    return SQLiteStateStore(resolved)


@st.cache_resource
def get_gemini_service() -> GeminiService:
    """Return process-scoped multi-provider free AI client (Gemini + Hugging Face)."""
    return GeminiService()


def _dispatch_page(
    active_view: str,
    state: UserState,
    service: GeminiService,
    store: StateStorageBackend,
) -> None:
    """Dispatch the active navigation route to its dedicated feature module."""
    routes: dict[str, Callable[[], None]] = {
        "Letters": lambda: render_letter_guide(state=state, service=service, store=store),
        "Food": lambda: render_safe_food(state=state, service=service, store=store),
        "Cues": lambda: render_cultural_cues(state=state, service=service, store=store),
        "Privacy": lambda: render_privacy_hub(state=state, store=store),
    }
    routes.get(active_view, routes["Letters"])()


def main() -> None:
    """Bootstrap CivicAssistant and route between Home and the feature screens."""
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

    render_sidebar(state=state)

    if not st.session_state.get("onboarding_completed", False):
        render_onboarding_screen(state=state, store=store)
        render_bottom_pill_nav(active_tab="Home")
        return

    active_view = str(st.session_state.get("active_nav", "Letters"))
    if active_view not in NAV_OPTIONS:
        active_view = "Letters"
        st.session_state["active_nav"] = active_view

    _dispatch_page(active_view=active_view, state=state, service=service, store=store)
    render_bottom_pill_nav(active_tab=active_view)


if __name__ == "__main__":
    main()
