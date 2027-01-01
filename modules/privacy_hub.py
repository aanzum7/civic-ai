"""Privacy & Data Control — Exact Figma Privacy Screens (Download, 2-Step Delete, GDPR Cards)."""

from __future__ import annotations

import streamlit as st

from core.auth_storage import (
    GUEST_USER_ID,
    StateStorageBackend,
    authenticate_account,
    create_pseudonymous_account,
    export_user_data_json,
    import_user_data_json,
    persist_if_tracked,
    purge_user_data,
    validate_pin,
)
from core.error_logger import log_error
from core.figma_ui import render_card_heading, render_tint_card
from core.gdpr_notices import format_global_gdpr_status
from core.models import UserState
from modules.navigation import active_theme_label

GDPR_PRINCIPLES_ITEMS: list[tuple[str, str]] = [
    ("Lawful, fair, transparent · 5(1)(a)", "We say what is used and why."),
    ("Purpose limitation · 5(1)(b)", "Data is used only for the help you ask for."),
    ("Data minimisation · 5(1)(c)", "Only cities, diet and what you upload."),
    ("Accuracy · 5(1)(d)", "You can correct your details on Home."),
    ("Storage limitation · 5(1)(e)", "Closing the app clears your session."),
    (
        "Integrity and confidentiality · 5(1)(f)",
        "Personal details in letter text are masked for review.",
    ),
    ("Accountability · 5(2)", "The app owner must be able to show compliance."),
]

GDPR_RIGHTS_ITEMS: list[tuple[str, str]] = [
    ("Clear information · Art. 12–13", "Plain explanation before data is used."),
    ("Access · Art. 15", "See the data held about you."),
    ("Correction · Art. 16", "Fix wrong data."),
    ("Erasure · Art. 17", "Delete your data."),
    ("Restriction · Art. 18", "Ask to pause processing."),
    (
        "Portability · Art. 20",
        "Get data you provided in a machine-readable file.",
    ),
    ("Objection · Art. 21", "Object to certain processing."),
    (
        "Automated decisions · Art. 22",
        "Protection against solely automated decisions with legal or similar effect.",
    ),
    (
        "Complaint · Art. 77",
        "Complain to a data protection authority, e.g. in Hamburg.",
    ),
]

GDPR_PROTECTION_ITEMS: list[tuple[str, str]] = [
    ("Lawful basis · Art. 6", "To be confirmed by the app owner."),
    ("By design and default · Art. 25", "Guest use and masking are built into the flow."),
    (
        "Security · Art. 32",
        "Appropriate technical and organisational measures are required.",
    ),
    ("Transfers · Art. 44–46", "AI providers outside the EU need valid safeguards."),
    ("Contact", "Add the app owner’s name and email here."),
]


def _render_optional_account_and_restore(
    state: UserState,
    store: StateStorageBackend,
) -> None:
    """Keep optional Pseudonymous ID (Create/Login/Logout) & Art. 20 JSON restore accessible."""
    with st.expander("Optional: Saved ID & backup restore", expanded=False):
        if state.is_guest:
            st.caption("Currently in Guest mode (RAM-only). Optionally create or sign in with a random ID.")
            opt_mode = st.segmented_control(
                "Account mode",
                options=["Login", "Create ID"],
                default="Login",
                key="privacy_opt_id_mode",
                label_visibility="collapsed",
                width="stretch",
            )
            if opt_mode == "Create ID":
                new_pin = st.text_input(
                    "4-digit PIN",
                    type="password",
                    max_chars=4,
                    placeholder="••••",
                    key="privacy_new_pin_input",
                )
                if st.button(
                    "Create random ID",
                    type="primary",
                    key="privacy_create_id_btn",
                    width="stretch",
                ):
                    if not validate_pin(new_pin):
                        st.error("Enter 4 digits (0000–9999).")
                    else:
                        new_uid, new_state = create_pseudonymous_account(
                            pin=new_pin,
                            store=store,
                            current_state=state,
                        )
                        st.session_state["user_state"] = new_state
                        st.session_state["is_guest"] = False
                        st.session_state["user_id"] = new_uid
                        st.session_state["pending_new_user_id"] = new_uid
                        st.session_state["active_nav"] = "Home"
                        st.session_state["onboarding_completed"] = False
                        st.rerun()
            else:
                with st.form("privacy_login_form", border=False):
                    login_uid = st.text_input(
                        "Random ID",
                        placeholder="USR-XXXX-XXXX",
                        key="privacy_login_uid",
                    )
                    login_pin = st.text_input(
                        "4-digit PIN",
                        type="password",
                        max_chars=4,
                        placeholder="••••",
                        key="privacy_login_pin",
                    )
                    if st.form_submit_button("Login", type="primary", width="stretch"):
                        loaded = authenticate_account(login_uid, login_pin, store)
                        if loaded is None:
                            st.error("Invalid ID or PIN.")
                        else:
                            st.session_state["user_state"] = loaded
                            st.session_state["is_guest"] = False
                            st.session_state["user_id"] = loaded.user_id
                            st.session_state["onboarding_completed"] = True
                            st.session_state["context_confirmed"] = True
                            st.toast(f"Welcome back · {loaded.user_id}", icon=":material/check_circle:")
                            st.rerun()
        else:
            st.markdown(f"Signed in as `{state.user_id}`")
            if st.button(
                "Log out to Guest mode",
                type="secondary",
                key="acct_logout_btn",
                width="stretch",
            ):
                st.session_state["user_state"] = UserState(user_id=GUEST_USER_ID, is_guest=True)
                st.session_state["is_guest"] = True
                st.session_state["user_id"] = GUEST_USER_ID
                st.session_state["onboarding_completed"] = False
                st.session_state["context_confirmed"] = False
                st.session_state["active_nav"] = "Home"
                st.toast("Logged out.", icon=":material/logout:")
                st.rerun()

        st.divider()
        st.caption("Restore a previously downloaded `civicassistant-data.json` backup (Art. 20):")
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

        theme_name = active_theme_label()
        st.caption(f"Active theme: {theme_name} (switch via ⋮ → Settings → Choose app theme).")


def render_privacy_hub(
    state: UserState,
    store: StateStorageBackend,
) -> None:
    """Render exact Figma Privacy screens (`privacy`, `privacyDownload`, `privacyConfirm`, `privacyDeleted`)."""
    st.session_state.setdefault("privacy_subview", "main")
    subview = str(st.session_state.get("privacy_subview", "main"))

    # ── SUBVIEW: DOWNLOAD MY DATA (`privacyDownload` frame) ───────────────────────
    if subview == "download":
        portable_json = export_user_data_json(state)
        with st.container(border=True, key="white_card_privacy_download"):
            render_card_heading(
                "Your data file is ready",
                "Live preview of civicassistant-data.json (Art. 15 and 20)",
            )
            st.code(portable_json, language="json")
            st.download_button(
                label="Download civicassistant-data.json",
                data=portable_json.encode("utf-8"),
                file_name="civicassistant-data.json",
                mime="application/json",
                key="privacy_export_json_btn",
                width="stretch",
            )
            if st.button(
                "Back to Privacy",
                type="secondary",
                key="privacy_back_from_download_btn",
                width="stretch",
            ):
                st.session_state["privacy_subview"] = "main"
                st.rerun()
        return

    # ── SUBVIEW: DELETE CONFIRMATION (`privacyConfirm` frame) ─────────────────────
    if subview == "confirm":
        with st.container(border=True, key="white_card_privacy_confirm"):
            render_card_heading(
                "Delete your data?",
                "This removes your details, letter, results and points. It cannot be undone (Art. 17).",
            )
            with st.container(key="danger_pill_privacy_confirm"):
                if st.button(
                    "Yes, delete",
                    type="secondary",
                    key="gdpr_purge_confirm_btn",
                    width="stretch",
                ):
                    purge_user_data(st.session_state, store=store)
                    st.session_state["active_nav"] = "Privacy"
                    st.session_state["onboarding_completed"] = True
                    st.session_state["privacy_subview"] = "deleted"
                    st.rerun()

            if st.button(
                "Cancel",
                type="secondary",
                key="privacy_cancel_delete_btn",
                width="stretch",
            ):
                st.session_state["privacy_subview"] = "main"
                st.rerun()
        return

    # ── SUBVIEW: DELETED CONFIRMATION (`privacyDeleted` frame) ────────────────────
    if subview == "deleted":
        with st.container(border=True, key="white_card_privacy_deleted"):
            render_card_heading(
                "Your data is deleted",
                "The session is now empty.",
            )
            if st.button(
                "Start again",
                type="primary",
                key="privacy_start_again_btn",
                width="stretch",
            ):
                st.session_state["privacy_subview"] = "main"
                st.session_state["active_nav"] = "Home"
                st.session_state["onboarding_completed"] = False
                st.rerun()
        return

    # ── SUBVIEW: MAIN PRIVACY SCREEN (`privacy` frame) ────────────────────────────
    with st.container(border=True, key="white_card_privacy_control"):
        render_card_heading(
            "Privacy & data control",
            "No name or ID is asked. Your entries are not saved after you close the app (Art. 5(1)(c), 11, 25).",
        )
        st.caption(format_global_gdpr_status(is_guest=state.is_guest, user_id=state.user_id))

        if st.button(
            "Download my data",
            type="primary",
            key="privacy_open_download_btn",
            width="stretch",
        ):
            st.session_state["privacy_subview"] = "download"
            st.rerun()

        with st.container(key="danger_pill_privacy_delete"):
            if st.button(
                "Delete my data",
                type="secondary",
                key="gdpr_purge_all_btn",
                width="stretch",
            ):
                st.session_state["privacy_subview"] = "confirm"
                st.rerun()

    with st.container(border=True, key="white_card_privacy_principles"):
        render_card_heading("GDPR principles · Art. 5")
        for title, desc in GDPR_PRINCIPLES_ITEMS:
            render_tint_card(title, desc, title_size=14)

    with st.container(border=True, key="white_card_privacy_rights"):
        render_card_heading("Your rights")
        for title, desc in GDPR_RIGHTS_ITEMS:
            render_tint_card(title, desc, title_size=14)

    with st.container(border=True, key="white_card_privacy_protection"):
        render_card_heading("Protection and AI processing")
        for title, desc in GDPR_PROTECTION_ITEMS:
            render_tint_card(title, desc, title_size=14)
        st.caption("Prototype information, not legal advice or a certification of compliance.")

    _render_optional_account_and_restore(state=state, store=store)
