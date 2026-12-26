"""Privacy & Account Hub — Account Management, Data Sovereignty (Art. 15/17/20) & GDPR Policy."""

from __future__ import annotations

import streamlit as st

from core.auth_storage import (
    GUEST_USER_ID,
    StateStorageBackend,
    export_user_data_json,
    get_accessible_user_data,
    import_user_data_json,
    persist_if_tracked,
    purge_user_data,
)
from core.error_logger import log_error
from core.figma_ui import render_hero_header, render_tint_card
from core.gdpr_notices import GDPR_STEP_NOTICES, format_global_gdpr_status
from core.models import UserState
from modules.navigation import active_theme_label
from modules.onboarding import apply_context_change


def _render_context_editor(
    state: UserState,
    store: StateStorageBackend,
    form_key: str,
) -> None:
    """Compact City & Diet preference editor."""
    ctx = state.context
    with st.form(form_key, border=False):
        c1, c2 = st.columns(2)
        with c1:
            origin_city = st.text_input("Home city", value=ctx.origin_city)
            current_city = st.text_input("City you live in now", value=ctx.current_city)
        with c2:
            origin_country = st.text_input("Home country", value=ctx.origin_country)
            current_country = st.text_input("Country you live in now", value=ctx.current_country)
        diet = st.segmented_control(
            "Diet",
            options=["Veg", "Non-Veg"],
            default=ctx.diet,
            key=f"{form_key}_diet",
            width="stretch",
        )
        if st.form_submit_button("Save", type="primary", width="stretch"):
            apply_context_change(
                state, origin_country, origin_city, current_country, current_city, diet
            )
            st.session_state["context_confirmed"] = True
            persist_if_tracked(state, store)
            st.toast("Saved.", icon=":material/check_circle:")
            st.rerun()


def _render_data_sovereignty_controls(
    state: UserState,
    store: StateStorageBackend,
) -> None:
    """Render self-service GDPR Art. 15 (View), Art. 20 (Export/Restore) & Art. 17 (Erase)."""
    with st.expander("View stored data · Art. 15", expanded=False, icon=":material/visibility:"):
        st.json(get_accessible_user_data(state), expanded=False)

    portable_json = export_user_data_json(state)
    st.download_button(
        label="Export JSON · Art. 20",
        data=portable_json.encode("utf-8"),
        file_name=f"civicassistant_{state.user_id.lower()}.json",
        mime="application/json",
        icon=":material/download:",
        key="privacy_export_json_btn",
        width="stretch",
    )

    with st.expander("Restore JSON backup", expanded=False, icon=":material/upload:"):
        imported_file = st.file_uploader(
            "Upload exported JSON",
            type=["json"],
            key="privacy_import_json_uploader",
            label_visibility="collapsed",
        )
        if imported_file is not None:
            try:
                restored = import_user_data_json(imported_file.getvalue().decode("utf-8"))
                st.session_state["user_state"] = restored
                st.session_state["is_guest"] = restored.is_guest
                st.session_state["user_id"] = restored.user_id
                st.session_state["onboarding_completed"] = True
                st.session_state["context_confirmed"] = True
                persist_if_tracked(restored, store)
                st.toast("Backup restored.", icon=":material/check_circle:")
                st.rerun()
            except Exception as exc:
                log_error("backup_restore", exc)
                st.error(f"Invalid JSON: {exc}")

    if st.button(
        "Delete all my data · Art. 17",
        type="primary",
        icon=":material/delete_forever:",
        key="gdpr_purge_all_btn",
        width="stretch",
    ):
        purge_user_data(st.session_state, store=store)
        st.toast("All data erased.", icon=":material/delete_forever:")
        st.rerun()


def render_privacy_hub(
    state: UserState,
    store: StateStorageBackend,
) -> None:
    """Render Privacy & Account Hub with Figma gradient header & clean rounded cards."""
    render_hero_header("Privacy & account")

    st.session_state.setdefault("privacy_hub_section", "Account")
    section = st.segmented_control(
        "Section",
        options=["Account", "Data Sovereignty", "Privacy & GDPR"],
        key="privacy_hub_section",
        label_visibility="collapsed",
        width="stretch",
    )

    if section == "Data Sovereignty":
        _render_data_sovereignty_controls(state=state, store=store)
        return

    if section == "Privacy & GDPR":
        render_tint_card(
            "GDPR Privacy-by-Design Active",
            format_global_gdpr_status(is_guest=state.is_guest, user_id=state.user_id),
        )
        with st.container(border=True):
            st.markdown(
                ":material/lock: **Data Sovereignty** — GDPR compliance via strict local/RAM processing  \n"
                ":material/account_tree: **Open-Source Transparency** — Auditable local models prevent black-box surveillance  \n"
                ":material/balance: **Equity & Inclusion** — Bridges civic barriers for newcomers  \n"
                ":material/verified: **Bounded GenAI Utility** — Grounded summaries with clear non-legal disclaimers"
            )
        for step_id in range(1, 8):
            notice = GDPR_STEP_NOTICES[step_id]
            articles = ", ".join(notice.articles)
            with st.expander(f"{step_id}. {notice.step_title} · {articles}", expanded=False):
                st.caption(notice.user_notice)
                st.markdown(
                    f"- **Data:** {notice.data_used}\n"
                    f"- **Protection:** {notice.technical_protection}\n"
                    f"- **Destination:** {notice.destination}"
                )
        return

    with st.container(border=True):
        if state.is_guest:
            st.markdown("**Session:** :green-badge[Guest · RAM-Only]")
            if st.button(
                "Login or create ID",
                type="primary",
                icon=":material/login:",
                key="acct_login_create_btn",
                width="stretch",
            ):
                st.session_state["onboarding_completed"] = False
                st.rerun()
        else:
            st.markdown(f"**Signed in:** :blue-badge[{state.user_id}]")
            if st.button(
                "Log out (Guest mode)",
                icon=":material/logout:",
                key="acct_logout_btn",
                width="stretch",
            ):
                st.session_state["user_state"] = UserState(user_id=GUEST_USER_ID, is_guest=True)
                st.session_state["is_guest"] = True
                st.session_state["user_id"] = GUEST_USER_ID
                st.session_state["onboarding_completed"] = False
                st.session_state["context_confirmed"] = False
                st.toast("Logged out.", icon=":material/logout:")
                st.rerun()

    with st.expander(
        f"City & diet · {state.context.current_city} ({state.context.diet})",
        expanded=False,
        icon=":material/tune:",
    ):
        _render_context_editor(state=state, store=store, form_key="acct_context_form")

    with st.container(border=True):
        theme_name = active_theme_label()
        theme_icon = ":material/dark_mode:" if theme_name == "Dark" else ":material/light_mode:"
        st.badge(f"{theme_name} theme", icon=theme_icon, color="violet")
        st.caption("Switch Light / Dark anytime in **⋮ → Settings → Choose app theme**.")
