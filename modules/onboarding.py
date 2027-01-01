"""Page 1 (Home) — Exact Figma 'Your details' & 'Everything erased' screens (no sidebar)."""

from __future__ import annotations

import streamlit as st

from core.auth_storage import (
    GUEST_USER_ID,
    StateStorageBackend,
    persist_if_tracked,
    purge_user_data,
)
from core.figma_ui import render_card_heading
from core.models import SharedContext, UserState

_CITY_TO_COUNTRY: dict[str, str] = {
    "hamburg": "Germany",
    "berlin": "Germany",
    "munich": "Germany",
    "münchen": "Germany",
    "frankfurt": "Germany",
    "cologne": "Germany",
    "köln": "Germany",
    "stuttgart": "Germany",
    "düsseldorf": "Germany",
    "dusseldorf": "Germany",
    "leipzig": "Germany",
    "dresden": "Germany",
    "bremen": "Germany",
    "hannover": "Germany",
    "london": "United Kingdom",
    "manchester": "United Kingdom",
    "edinburgh": "United Kingdom",
    "paris": "France",
    "lyon": "France",
    "amsterdam": "Netherlands",
    "rotterdam": "Netherlands",
    "vienna": "Austria",
    "wien": "Austria",
    "zurich": "Switzerland",
    "zürich": "Switzerland",
    "geneva": "Switzerland",
    "toronto": "Canada",
    "vancouver": "Canada",
    "new york": "United States",
    "san francisco": "United States",
    "dhaka": "Bangladesh",
    "chattogram": "Bangladesh",
    "pune": "India",
    "mumbai": "India",
    "delhi": "India",
    "bengaluru": "India",
}


def parse_origin_field(
    raw: str,
    fallback_city: str = "Dhaka",
    fallback_country: str = "Bangladesh",
) -> tuple[str, str]:
    """Parse Figma single 'Home city and country' field (e.g. 'Dhaka, Bangladesh')."""
    cleaned = raw.strip()
    if not cleaned:
        return fallback_city, fallback_country
    if "," in cleaned:
        city_part, country_part = cleaned.split(",", 1)
        city = city_part.strip() or fallback_city
        country = country_part.strip() or fallback_country
        return city, country
    return cleaned, _CITY_TO_COUNTRY.get(cleaned.lower(), fallback_country)


def parse_current_city_field(
    raw: str,
    fallback_city: str = "Hamburg",
    fallback_country: str = "Germany",
) -> tuple[str, str]:
    """Parse Figma single 'City you live in now' field (e.g. 'Hamburg' or 'Berlin, Germany')."""
    cleaned = raw.strip()
    if not cleaned:
        return fallback_city, fallback_country
    if "," in cleaned:
        city_part, country_part = cleaned.split(",", 1)
        city = city_part.strip() or fallback_city
        country = country_part.strip() or fallback_country
        return city, country
    inferred = _CITY_TO_COUNTRY.get(cleaned.lower(), fallback_country)
    return cleaned, inferred


def apply_context_change(
    state: UserState,
    origin_country: str,
    origin_city: str,
    current_country: str,
    current_city: str,
    diet: str | None,
) -> None:
    """Update SharedContext and reset cached Cues/Food results if city or diet changed."""
    new_ctx = SharedContext(
        origin_country=origin_country.strip() or "Bangladesh",
        origin_city=origin_city.strip() or "Dhaka",
        current_country=current_country.strip() or "Germany",
        current_city=current_city.strip() or "Hamburg",
        diet=diet if diet in {"Veg", "Non-Veg"} else state.context.diet,  # type: ignore[arg-type]
    )
    if new_ctx != state.context:
        state.m2_norms = []
        state.m2_learned_ids = []
        state.m3_dishes = []
        state.m3_tried_ids = []
    state.context = new_ctx


def render_onboarding_screen(
    state: UserState,
    store: StateStorageBackend,
) -> None:
    """Render exact Figma Home screen (`home`, `homeVeg`, `erased`)."""
    # Exact Figma `erased` confirmation card after tapping 'Erase everything'
    if st.session_state.get("home_erased_notice", False):
        with st.container(border=True, key="white_card_home_erased"):
            render_card_heading(
                "Everything erased",
                "Nothing was saved. Tap to start again.",
            )
            if st.button(
                "Start again",
                icon=":material/restart_alt:",
                type="primary",
                key="home_start_again_btn",
                width="stretch",
            ):
                st.session_state["home_erased_notice"] = False
                st.rerun()
        return

    # Optional newly-created pseudonymous ID display (from Privacy -> Saved ID)
    pending_uid: str | None = st.session_state.get("pending_new_user_id")
    if pending_uid:
        with st.container(border=True, key="white_card_home_pending_uid"):
            render_card_heading(
                "Save your random ID",
                "No email stored — keep this ID safe.",
            )
            st.code(pending_uid, language=None)
            if st.button(
                "Continue to app",
                icon=":material/arrow_forward:",
                type="primary",
                key="onboard_enter_created_btn",
                width="stretch",
            ):
                st.session_state["pending_new_user_id"] = None
                st.session_state["onboarding_completed"] = True
                st.session_state["context_confirmed"] = True
                st.session_state["active_nav"] = "Letters"
                st.toast(f"Signed in · {pending_uid}", icon=":material/check_circle:")
                st.rerun()
        return

    ctx = state.context
    origin_default = (
        f"{ctx.origin_city}, {ctx.origin_country}"
        if ctx.origin_country
        else ctx.origin_city
    )

    with st.container(border=True, key="white_card_home_details"):
        render_card_heading("Your details")

        origin_raw = st.text_input(
            "Home city and country",
            value=origin_default,
            key="onboard_origin_combined",
            placeholder="Dhaka, Bangladesh",
        )
        current_raw = st.text_input(
            "City you live in now",
            value=ctx.current_city,
            key="onboard_current_city",
            placeholder="Hamburg",
        )
        diet_options = ["Non-Veg", "Veg"]
        diet = st.selectbox(
            "Diet",
            options=diet_options,
            index=diet_options.index(ctx.diet) if ctx.diet in diet_options else 0,
            key="onboard_diet",
        )

        if st.button(
            "Save and continue",
            icon=":material/check_circle:",
            type="primary",
            key="onboard_skip_btn",
            width="stretch",
        ):
            origin_city, origin_country = parse_origin_field(
                origin_raw,
                fallback_city=ctx.origin_city,
                fallback_country=ctx.origin_country,
            )
            current_city, current_country = parse_current_city_field(
                current_raw,
                fallback_city=ctx.current_city,
                fallback_country=ctx.current_country,
            )
            updated = state.model_copy(deep=True)
            updated.user_id = GUEST_USER_ID if state.is_guest else state.user_id
            apply_context_change(
                updated,
                origin_country,
                origin_city,
                current_country,
                current_city,
                diet,
            )
            st.session_state["user_state"] = updated
            st.session_state["is_guest"] = updated.is_guest
            st.session_state["user_id"] = updated.user_id
            st.session_state["onboarding_completed"] = True
            st.session_state["context_confirmed"] = True
            st.session_state["active_nav"] = "Letters"
            persist_if_tracked(updated, store)
            st.toast(
                f"Saved · {updated.context.origin_city} to {updated.context.current_city}, {updated.context.diet}",
                icon=":material/check_circle:",
            )
            st.rerun()

        if st.button(
            "Erase everything",
            icon=":material/delete_sweep:",
            type="secondary",
            key="onboard_erase_btn",
            width="stretch",
        ):
            purge_user_data(st.session_state, store=store)
            st.session_state["active_nav"] = "Home"
            st.session_state["home_erased_notice"] = True
            st.rerun()
