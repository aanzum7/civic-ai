"""Reusable first-run City & Diet confirmation gate for Cultural Cues & Safe Food."""

from __future__ import annotations

from core.auth_storage import StateStorageBackend, persist_if_tracked
from core.models import SharedContext, UserState


def render_context_confirmation_gate(
    state: UserState,
    store: StateStorageBackend | None,
    key_prefix: str,
) -> bool:
    """Require user to explicitly confirm default city/diet OR enter their own before loading Cues or Food.

    Returns True once context is confirmed and the module should render.
    """
    import streamlit as st

    if st.session_state.get("context_confirmed", False):
        return True

    ctx = state.context
    with st.container(border=True):
        st.markdown("**Confirm your city & diet first**")
        st.caption("Save the suggested default or update it to personalize your results.")

        with st.form(f"{key_prefix}_confirm_ctx_form", border=False):
            origin_country = st.text_input("From country", value=ctx.origin_country)
            origin_city = st.text_input("From city", value=ctx.origin_city)
            current_country = st.text_input("Now in country", value=ctx.current_country)
            current_city = st.text_input("Now in city", value=ctx.current_city)
            diet = st.segmented_control(
                "Diet",
                options=["Veg", "Non-Veg"],
                default=ctx.diet,
                key=f"{key_prefix}_confirm_diet",
                width="stretch",
            )
            save_custom = st.form_submit_button(
                "Save & continue",
                type="primary",
                icon=":material/check:",
                width="stretch",
            )
            if save_custom:
                new_ctx = SharedContext(
                    origin_country=origin_country.strip() or "Bangladesh",
                    origin_city=origin_city.strip() or "Dhaka",
                    current_country=current_country.strip() or "Germany",
                    current_city=current_city.strip() or "Hamburg",
                    diet=diet if diet in {"Veg", "Non-Veg"} else ctx.diet,  # type: ignore[arg-type]
                )
                if new_ctx != state.context:
                    state.m2_norms = []
                    state.m2_learned_ids = []
                    state.m3_dishes = []
                    state.m3_tried_ids = []
                state.context = new_ctx
                st.session_state["context_confirmed"] = True
                persist_if_tracked(state, store)
                st.toast(
                    f"Saved · {new_ctx.origin_city} → {new_ctx.current_city} ({new_ctx.diet})",
                    icon=":material/check_circle:",
                )
                st.rerun()

        if st.button(
            f"Keep default ({ctx.origin_city} → {ctx.current_city} · {ctx.diet})",
            type="secondary",
            icon=":material/bolt:",
            key=f"{key_prefix}_keep_default_btn",
            width="stretch",
        ):
            st.session_state["context_confirmed"] = True
            persist_if_tracked(state, store)
            st.toast("Using default city & diet.", icon=":material/check_circle:")
            st.rerun()

    return False
