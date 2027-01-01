"""Figma-matched 5-pill top navigation bar (Home | Letters | Food | Cues | Privacy) — Zero sidebar."""

from __future__ import annotations

import streamlit as st

NAV_OPTIONS: list[str] = ["Home", "Letters", "Food", "Cues", "Privacy"]

TOP_NAV_ITEMS: list[tuple[str, str]] = [
    ("Home", "Home"),
    ("Letters", "Letters"),
    ("Food", "Food"),
    ("Cues", "Cues"),
    ("Privacy", "Privacy"),
]


def active_theme_label() -> str:
    """Return active Streamlit theme ('Light' or 'Dark')."""
    try:
        theme_type = st.context.theme.type
        if theme_type:
            return str(theme_type).capitalize()
    except Exception:
        pass
    return "Light"


def navigate_to(target_key: str) -> None:
    """Callback-safe navigation matching exact Figma 5-tab top pill transitions."""
    if target_key not in NAV_OPTIONS:
        target_key = "Home"

    prev_key = str(st.session_state.get("active_nav", "Home"))
    if not st.session_state.get("onboarding_completed", False) and prev_key != "Privacy":
        prev_key = "Home"
    prev_idx = NAV_OPTIONS.index(prev_key) if prev_key in NAV_OPTIONS else 0
    next_idx = NAV_OPTIONS.index(target_key)
    st.session_state["nav_transition_dir"] = "prev" if next_idx < prev_idx else "next"

    st.session_state["active_nav"] = target_key
    if target_key == "Home":
        st.session_state["onboarding_completed"] = False
    else:
        st.session_state["onboarding_completed"] = True
        st.session_state["context_confirmed"] = True
        st.session_state["home_erased_notice"] = False
    if target_key != "Privacy":
        st.session_state["privacy_subview"] = "main"


def step_nav(delta: int) -> None:
    """Step to the previous (-1) or next (+1) tab via the `<` / `>` carousel buttons."""
    current = str(st.session_state.get("active_nav", "Home"))
    if not st.session_state.get("onboarding_completed", False) and current != "Privacy":
        current = "Home"
    idx = NAV_OPTIONS.index(current) if current in NAV_OPTIONS else 0
    next_idx = max(0, min(len(NAV_OPTIONS) - 1, idx + delta))
    navigate_to(NAV_OPTIONS[next_idx])


def render_top_pill_nav(active_tab: str) -> None:
    """Render touch-slideable 5-pill top nav flanked by modern `<` and `>` controls."""
    active_idx = NAV_OPTIONS.index(active_tab) if active_tab in NAV_OPTIONS else 0
    at_start = active_idx <= 0
    at_end = active_idx >= len(NAV_OPTIONS) - 1

    with st.container(
        key="top_nav_carousel",
        horizontal=True,
        wrap=False,
        vertical_alignment="center",
        gap="small",
    ):
        with st.container(key="nav_arrow_prev", width="content"):
            st.button(
                "‹",
                type="secondary",
                key="top_nav_prev",
                on_click=step_nav,
                args=(-1,),
                disabled=at_start,
                help="Previous tab",
            )

        with st.container(
            key="top_nav_strip",
            horizontal=True,
            wrap=False,
            vertical_alignment="center",
            gap="small",
            width="stretch",
        ):
            for nav_key, label in TOP_NAV_ITEMS:
                is_active = active_tab == nav_key
                if is_active:
                    with st.container(key=f"navy_pill_top_nav_{nav_key.lower()}", width="content"):
                        st.button(
                            label,
                            type="secondary",
                            key=f"top_nav_{nav_key.lower()}",
                            on_click=navigate_to,
                            args=(nav_key,),
                            width="content",
                        )
                else:
                    st.button(
                        label,
                        type="secondary",
                        key=f"top_nav_{nav_key.lower()}",
                        on_click=navigate_to,
                        args=(nav_key,),
                        width="content",
                    )

        with st.container(key="nav_arrow_next", width="content"):
            st.button(
                "›",
                type="secondary",
                key="top_nav_next",
                on_click=step_nav,
                args=(1,),
                disabled=at_end,
                help="Next tab",
            )
