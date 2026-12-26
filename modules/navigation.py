"""Figma-matched navigation: iconized sidebar + 4-pill Home / Letters / Food / Cues bottom bar."""

from __future__ import annotations

import streamlit as st

from core.gdpr_notices import render_global_gdpr_header
from core.models import UserState

NAV_OPTIONS: list[str] = ["Letters", "Food", "Cues", "Privacy"]

SIDEBAR_FEATURES: list[tuple[str, str, str]] = [
    ("Letters", "Letters", ":material/description:"),
    ("Food", "Food", ":material/restaurant:"),
    ("Cues", "Cues", ":material/explore:"),
    ("Privacy", "Privacy & Account", ":material/shield:"),
]

BOTTOM_NAV_ITEMS: list[tuple[str, str]] = [
    ("Home", "Home"),
    ("Letters", "Letters"),
    ("Food", "Food"),
    ("Cues", "Cues"),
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
    """Callback-safe navigation matching Figma prototype transitions."""
    if target_key == "Home":
        st.session_state["onboarding_completed"] = False
        return
    st.session_state["onboarding_completed"] = True
    st.session_state["context_confirmed"] = True
    st.session_state["active_nav"] = target_key


def render_sidebar(state: UserState) -> None:
    """Clean iconized sidebar with active mode, preferences, feature links & Privacy Shield."""
    theme_name = active_theme_label()
    theme_icon = ":material/dark_mode:" if theme_name == "Dark" else ":material/light_mode:"

    with st.sidebar:
        st.markdown("### :material/shield_lock: CivicAssistant")

        with st.container(border=True):
            if state.is_guest:
                st.markdown(":material/person_off: **Guest Mode** :green-badge[Active]")
                st.caption(":material/memory: RAM-only · No tracking")
            else:
                st.markdown(":material/vpn_key: **User Mode** :blue-badge[Active]")
                st.markdown(f":material/badge: `{state.user_id}`")

            st.markdown(
                f"{theme_icon} {theme_name}  \n"
                f":material/location_on: {state.context.current_city}, {state.context.current_country}  \n"
                f":material/restaurant: {state.context.diet}"
            )

        st.caption(":material/apps: Features")
        st.button(
            "Home",
            icon=":material/home:",
            type="tertiary",
            key="sidebar_nav_home",
            on_click=navigate_to,
            args=("Home",),
            width="stretch",
        )
        for nav_key, label, icon in SIDEBAR_FEATURES:
            st.button(
                label,
                icon=icon,
                type="tertiary",
                key=f"sidebar_nav_{nav_key.lower()}",
                on_click=navigate_to,
                args=(nav_key,),
                width="stretch",
            )

        with st.container(border=True):
            st.markdown(":material/verified_user: **Privacy Shield** :green-badge[ON]")
            render_global_gdpr_header(is_guest=state.is_guest, user_id=state.user_id)


def render_bottom_pill_nav(active_tab: str) -> None:
    """Render exact Figma 4-pill bottom navigation bar: Home | Letters | Food | Cues."""
    st.space("small")
    with st.container(border=True):
        cols = st.columns(4, gap="small")
        for col, (nav_key, label) in zip(cols, BOTTOM_NAV_ITEMS):
            is_active = active_tab == nav_key
            with col:
                st.button(
                    label,
                    type="primary" if is_active else "secondary",
                    key=f"bottom_nav_{nav_key.lower()}",
                    on_click=navigate_to,
                    args=(nav_key,),
                    width="stretch",
                )
