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
    st.session_state["active_nav"] = target_key
    if target_key == "Home":
        st.session_state["onboarding_completed"] = False
    else:
        st.session_state["onboarding_completed"] = True
        st.session_state["context_confirmed"] = True
        st.session_state["home_erased_notice"] = False
    if target_key != "Privacy":
        st.session_state["privacy_subview"] = "main"


def render_top_pill_nav(active_tab: str) -> None:
    """Render Figma 5-pill top navigation row (`Home | Letters | Food | Cues | Privacy`) with active indicator."""
    with st.container(key="top_nav_wrap"):
        cols = st.columns(5, gap="small", wrap=False)
        for col, (nav_key, label) in zip(cols, TOP_NAV_ITEMS):
            is_active = active_tab == nav_key
            with col:
                if is_active:
                    with st.container(key=f"navy_pill_top_nav_{nav_key.lower()}"):
                        st.button(
                            label,
                            type="secondary",
                            key=f"top_nav_{nav_key.lower()}",
                            on_click=navigate_to,
                            args=(nav_key,),
                            width="stretch",
                        )
                else:
                    st.button(
                        label,
                        type="secondary",
                        key=f"top_nav_{nav_key.lower()}",
                        on_click=navigate_to,
                        args=(nav_key,),
                        width="stretch",
                    )

    # Animated current-tab indicator bar aligned cleanly beneath the active pill
    active_idx = NAV_OPTIONS.index(active_tab) if active_tab in NAV_OPTIONS else 0
    left_pct = active_idx * 20
    st.markdown(
        f"""
        <div style="
            position: relative;
            width: 100%;
            height: 4px;
            background: rgba(79, 70, 229, 0.12);
            border-radius: 99px;
            margin: 2px 0 10px 0;
            overflow: hidden;
        ">
            <div style="
                position: absolute;
                top: 0;
                left: {left_pct}%;
                width: 20%;
                height: 100%;
                background: linear-gradient(90deg, #4F46E5 0%, #2EE6C5 50%, #0F766E 100%);
                background-size: 200% 100%;
                border-radius: 99px;
                transition: left 0.24s cubic-bezier(0.22, 1, 0.36, 1);
                animation: civicTabLoaderShimmer 2.8s ease infinite;
            "></div>
        </div>
        """,
        unsafe_allow_html=True,
    )
