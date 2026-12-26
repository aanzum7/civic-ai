"""Page 1 (Home) — Figma-matched 'Your details' direct zero-login screen."""

from __future__ import annotations

import streamlit as st

from core.auth_storage import (
    GUEST_USER_ID,
    StateStorageBackend,
    authenticate_account,
    create_pseudonymous_account,
    persist_if_tracked,
    validate_pin,
)
from core.figma_ui import render_gdpr_pill_card, render_hero_header
from core.models import SharedContext, UserState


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
    """Render Figma Home screen (`node 14:57`): Gradient Hero, Your details card & GDPR pill."""
    render_hero_header("Safe civic navigation")

    pending_uid: str | None = st.session_state.get("pending_new_user_id")
    if pending_uid:
        with st.container(border=True):
            st.markdown("**Save your random ID**")
            st.code(pending_uid, language=None)
            st.caption("No email stored—keep this ID safe.")
            if st.button(
                "Continue to app",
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
    with st.container(border=True):
        st.markdown("#### Your details")

        c1, c2 = st.columns(2)
        with c1:
            origin_city = st.text_input(
                "Home city",
                value=ctx.origin_city,
                key="onboard_origin_city",
            )
            current_city = st.text_input(
                "City you live in now",
                value=ctx.current_city,
                key="onboard_current_city",
            )
        with c2:
            origin_country = st.text_input(
                "Home country",
                value=ctx.origin_country,
                key="onboard_origin_country",
            )
            current_country = st.text_input(
                "Country you live in now",
                value=ctx.current_country,
                key="onboard_current_country",
            )

        diet = st.segmented_control(
            "Diet",
            options=["Veg", "Non-Veg"],
            default=ctx.diet,
            key="onboard_diet",
            width="stretch",
        )

        if st.button(
            "Save and continue",
            type="primary",
            key="onboard_skip_btn",
            width="stretch",
        ):
            updated = state.model_copy(deep=True)
            updated.user_id = GUEST_USER_ID if state.is_guest else state.user_id
            apply_context_change(
                updated, origin_country, origin_city, current_country, current_city, diet
            )
            st.session_state["user_state"] = updated
            st.session_state["is_guest"] = updated.is_guest
            st.session_state["user_id"] = updated.user_id
            st.session_state["onboarding_completed"] = True
            st.session_state["context_confirmed"] = True
            st.session_state["active_nav"] = "Letters"
            persist_if_tracked(updated, store)
            st.toast(
                f"Saved · {updated.context.origin_city} → {updated.context.current_city} ({updated.context.diet})",
                icon=":material/check_circle:",
            )
            st.rerun()

    render_gdpr_pill_card("No name or ID needed. GDPR Art. 5(1)(c), 11 and 25.")

    with st.expander("Optional: sign in or create a saved ID", expanded=False, icon=":material/vpn_key:"):
        opt_tab = st.segmented_control(
            "Saved ID option",
            options=["Login", "Create ID"],
            default="Login",
            key="onboard_optional_id_mode",
            label_visibility="collapsed",
            width="stretch",
        )
        if opt_tab == "Create ID":
            new_pin = st.text_input(
                "4-digit PIN",
                type="password",
                max_chars=4,
                placeholder="••••",
                key="new_pin_input",
            )
            if st.button(
                "Save details & create ID",
                key="onboard_create_btn",
                width="stretch",
            ):
                if not validate_pin(new_pin):
                    st.error("Enter 4 digits (0000–9999).")
                else:
                    apply_context_change(
                        state, origin_country, origin_city, current_country, current_city, diet
                    )
                    new_uid, new_state = create_pseudonymous_account(
                        pin=new_pin,
                        store=store,
                        current_state=state,
                    )
                    st.session_state["user_state"] = new_state
                    st.session_state["is_guest"] = False
                    st.session_state["user_id"] = new_uid
                    st.session_state["pending_new_user_id"] = new_uid
                    st.rerun()
        else:
            with st.form("login_pseudonymous_form", border=False):
                login_uid = st.text_input(
                    "Random ID",
                    placeholder="USR-XXXX-XXXX",
                    key="login_uid_input",
                )
                login_pin = st.text_input(
                    "4-digit PIN",
                    type="password",
                    max_chars=4,
                    placeholder="••••",
                    key="login_pin_input",
                )
                if st.form_submit_button(
                    "Login",
                    type="primary",
                    width="stretch",
                ):
                    loaded = authenticate_account(login_uid, login_pin, store)
                    if loaded is None:
                        st.error("Invalid ID or PIN.")
                    else:
                        st.session_state["user_state"] = loaded
                        st.session_state["is_guest"] = False
                        st.session_state["user_id"] = loaded.user_id
                        st.session_state["onboarding_completed"] = True
                        st.session_state["context_confirmed"] = True
                        st.session_state["active_nav"] = "Letters"
                        st.toast(f"Welcome back · {loaded.user_id}", icon=":material/check_circle:")
                        st.rerun()
