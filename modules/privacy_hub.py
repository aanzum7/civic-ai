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

# Exact data used & where each safeguard is implemented in CivicAssistant
DATA_USAGE_COVERAGE_CARDS: list[tuple[str, str, str]] = [
    (
        "Covered in Home",
        "Origin city, current city & diet only · Art. 5(1)(c), 5(1)(d), 11, 16",
        "Used: home city/country, current city/country, and Veg/Non-Veg choice only (no real name, email, phone, or street address). "
        "Where covered: editable anytime on Home (`Your details`), validated by strict Pydantic schema (`SharedContext`), and kept in volatile Guest RAM by default until you close the tab or tap Erase everything.",
    ),
    (
        "Covered in Letters",
        "RAM-only OCR, local PII masking & human gate · Art. 4(5), 5(1)(e), 5(1)(f), 25",
        "Used: uploaded PDF/TXT/image (max 10 MB), camera photo (off until you tap Allow & open camera), or pasted text. "
        "Where covered: Letters reads bytes strictly in RAM via PyMuPDF + RapidOCR, zeros & wipes raw bytes immediately (`gc.collect()`), masks names/IBAN/BIC/email/phone/Steuer-ID/SVNR/passport/MRZ/addresses/IDs locally into `<TOKEN_N>` placeholders, lets you manually mask extra words, and blocks AI until you tick 'I checked the masked text' and pass the outbound PII firewall (`PIILeakGuardError`).",
    ),
    (
        "Covered in Food",
        "Cities, diet & non-personal food labels · Art. 5(1)(b), 5(1)(c), 13",
        "Used: your cities + diet (for 5 dish ideas, cached 24h in memory) and uploaded/photographed food package or menu text (for English summary & allergen list). "
        "Where covered: Food wipes uploaded label/menu bytes from RAM right after OCR and uses an offline fallback DB if AI is unavailable. Only non-personal food items should be scanned here.",
    ),
    (
        "Covered in Cues",
        "Current city & country only · Art. 5(1)(b), 5(1)(c)",
        "Used: your current city and country only to generate 5 local cultural cues (cached 24h in memory). "
        "Where covered: Cues never sends personal identifiers; learned progress and XP stay in Guest RAM (or your optional saved ID).",
    ),
    (
        "Covered in Privacy",
        "Self-service Export, 2-step Erasure & Optional Random ID · Art. 15, 17, 20, 32",
        "Used: your session state JSON (`civicassistant-data.json`) and—only if you opt in below—a random ID (`USR-XXXX-XXXX`) + 4-digit PIN hashed with 16-byte random salt & PBKDF2-HMAC-SHA256 (100,000 iterations) in local SQLite (`civicassistant_local.db`, never storing raw PINs or documents). "
        "Where covered: live JSON inspection/download (Art. 15/20), backup restore, irreversible 2-step Delete my data (Art. 17), and regex-sanitized failure-only error logs.",
    ),
    (
        "Covered in AI Gateway",
        "Sanitized 3-tier AI pipeline · Art. 13, 25, 32",
        "Used: only user-approved masked letter text (Letters), cities/diet (Food & Cues), or food label text (Food). "
        "Where covered: `core/gemini_service.py` enforces the pre-egress PII firewall before calling Tier 1 Google Gemini Free Tier or Tier 2 optional Hugging Face Inference Router, with Tier 3 built-in offline fallback (`core/fallback_data.py`).",
    ),
]

# GDPR principles & rights actively implemented in this build
GDPR_COVERED_RIGHTS_ITEMS: list[tuple[str, str, str]] = [
    (
        "Covered · Art. 5(1)(a)–(f)",
        "Data minimisation, accuracy & RAM-only storage",
        "No sign-up required (Guest mode by default), 10 MB upload cap, immediate RAM byte wipe after OCR, and instant correction on Home.",
    ),
    (
        "Covered · Art. 12–13 & 25",
        "Plain-language transparency & privacy by design",
        "In-flow notices before camera, file upload, and AI calls; mandatory human approval checkbox + outbound PII firewall on Letters.",
    ),
    (
        "Covered · Art. 15, 16, 17 & 20",
        "Access, Correction, Erasure & Portability",
        "Edit details on Home (Art. 16), preview & download `civicassistant-data.json` (Art. 15 & 20), restore JSON backups, or wipe all session & SQLite data via 2-step Delete my data (Art. 17).",
    ),
    (
        "Covered · Art. 32",
        "Technical security controls",
        "16-byte salted PBKDF2-HMAC-SHA256 PIN hashing (100k iterations), constant-time verification, TLS HTTPS API transport, and zero hardcoded secrets.",
    ),
]

# Transparent list of GDPR / production items NOT yet covered in this prototype
FUTURE_SCOPE_PRIVACY_ITEMS: list[tuple[str, str, str]] = [
    (
        "Future scope · Art. 13(1)(a)–(b)",
        "Legal controller identity & Data Protection Officer (DPO) contact",
        "Not covered yet: this prototype does not publish a registered legal controller entity, postal address, or dedicated DPO email/imprint.",
    ),
    (
        "Future scope · Art. 6 & Art. 7",
        "Verified lawful-basis register & consent audit ledger",
        "Not covered yet: formal legal-counsel lawful-basis documentation per processing activity and timestamped consent withdrawal logs are planned for production launch.",
    ),
    (
        "Future scope · Art. 18 & Art. 21",
        "Granular processing restriction & formal objection workflows",
        "Not covered yet: beyond clearing or deleting your session, there is no per-module processing pause switch or formal objection request queue yet.",
    ),
    (
        "Future scope · Art. 28 & Art. 44–46",
        "EU-resident AI hosting & signed Data Processing Agreements (DPAs)",
        "Not covered yet: free-tier Google Gemini / Hugging Face APIs may process anonymized prompts outside the EEA without a production enterprise DPA or EU-only sovereign LLM endpoint.",
    ),
    (
        "Future scope · Art. 32",
        "End-to-end encrypted multi-device sync & passkey/OIDC auth",
        "Not covered yet: optional saved IDs currently use local/ephemeral SQLite (`civicassistant_local.db`, which resets on cloud container restarts) rather than encrypted cloud persistence.",
    ),
    (
        "Future scope · Art. 5(2), 22 & 77",
        "Independent DPIA, compliance certification & authority complaint portal",
        "Not covered yet: formal Data Protection Impact Assessment (DPIA), external GDPR audit certification, and direct supervisory-authority (e.g., HmbBfDI Hamburg) filing integration are planned for production.",
    ),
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
                    icon=":material/key:",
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
                    if st.form_submit_button(
                        "Login",
                        icon=":material/login:",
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
                            st.toast(f"Welcome back · {loaded.user_id}", icon=":material/check_circle:")
                            st.rerun()
        else:
            st.markdown(f"Signed in as `{state.user_id}`")
            if st.button(
                "Log out to Guest mode",
                icon=":material/logout:",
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
                icon=":material/download:",
                data=portable_json.encode("utf-8"),
                file_name="civicassistant-data.json",
                mime="application/json",
                key="privacy_export_json_btn",
                width="stretch",
            )
            if st.button(
                "Back to Privacy",
                icon=":material/arrow_back:",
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
                    icon=":material/delete_forever:",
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
                icon=":material/close:",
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
                icon=":material/restart_alt:",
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
            icon=":material/download:",
            type="primary",
            key="privacy_open_download_btn",
            width="stretch",
        ):
            st.session_state["privacy_subview"] = "download"
            st.rerun()

        with st.container(key="danger_pill_privacy_delete"):
            if st.button(
                "Delete my data",
                icon=":material/delete_forever:",
                type="secondary",
                key="gdpr_purge_all_btn",
                width="stretch",
            ):
                st.session_state["privacy_subview"] = "confirm"
                st.rerun()

    with st.container(border=True, key="white_card_privacy_coverage"):
        render_card_heading(
            "Where your data is used & covered",
            "Exact data flow across every tab in CivicAssistant.",
        )
        for badge, title, desc in DATA_USAGE_COVERAGE_CARDS:
            render_tint_card(title, desc, title_size=14, badge=badge, badge_tone="covered")

    with st.container(border=True, key="white_card_privacy_rights"):
        render_card_heading(
            "GDPR controls covered here",
            "Safeguards actively enforced in this app build.",
        )
        for badge, title, desc in GDPR_COVERED_RIGHTS_ITEMS:
            render_tint_card(title, desc, title_size=14, badge=badge, badge_tone="covered")

    with st.container(border=True, key="white_card_privacy_future_scope"):
        render_card_heading(
            "Future scope (not yet covered)",
            "Items intentionally outside this prototype that are planned before production rollout.",
        )
        for badge, title, desc in FUTURE_SCOPE_PRIVACY_ITEMS:
            render_tint_card(title, desc, title_size=14, badge=badge, badge_tone="future")
        st.caption("Prototype transparency notice — not legal advice or a formal GDPR compliance certification.")

    _render_optional_account_and_restore(state=state, store=store)
