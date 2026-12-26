"""Letter & Form Guide — Exact Figma Flow (Camera/File Scan -> PII Review Cards -> Gate -> Action Plan)."""

from __future__ import annotations

import streamlit as st

from core.auth_storage import StateStorageBackend, persist_if_tracked
from core.error_logger import log_error
from core.fallback_data import SAMPLE_M1_RAW_DOCUMENT, get_fallback_action_plan
from core.figma_ui import (
    render_hero_header,
    render_scanner_viewfinder,
    render_tint_card,
    render_xp_card,
)
from core.gamification import compute_letters_progress
from core.gemini_service import GeminiService, PIILeakGuardError
from core.models import ActionPlanResponse, ActionStep, RedactionReport, UserState
from core.pii_engine import (
    apply_detected_items_to_report,
    apply_manual_mask,
    detect_residual_pii,
    extract_text_ram_only,
    format_redaction_summary,
    redact_pii,
)


def can_send_to_gemini(
    redaction_report: RedactionReport | None,
    edited_text: str,
    user_approved: bool,
) -> tuple[bool, str]:
    """Enforce the Mandatory PII Redaction Audit Gate (GDPR Art. 25(1))."""
    if redaction_report is None:
        return False, "Scan or upload a letter first."
    if not edited_text or not edited_text.strip():
        return False, "Redacted text is empty."
    if not user_approved:
        return False, "Check 'I checked the masked text' to unlock."
    residual = detect_residual_pii(edited_text)
    if residual:
        return False, f"Unmasked PII detected: {', '.join(residual)}"
    return True, "Ready for anonymized processing."


def compute_action_progress(
    steps: list[ActionStep],
    completed_step_numbers: list[int],
) -> tuple[int, int, float]:
    """Compute `(done_count, total_count, ratio)` for sequential Action Cards."""
    total = len(steps)
    if total == 0:
        return 0, 0, 0.0
    valid_numbers = {step.step_number for step in steps}
    done = len(valid_numbers.intersection(completed_step_numbers))
    return done, total, done / total


def scrub_document_text_with_background_check(
    raw_text: str,
    service: GeminiService,
) -> RedactionReport:
    """Run local RAM + Ollama PII redaction, then deterministic LLM span-audit for maximum recall."""
    report = redact_pii(raw_text)
    if not report.redacted_text.strip():
        return report

    try:
        verified = service.scrub_residual_pii(report.redacted_text)
        if verified.document_type_en and verified.document_type_en.strip():
            report.document_type_en = verified.document_type_en.strip()
        if verified.detected_items:
            tuples = [
                (item.entity_type, item.label, item.exact_text)
                for item in verified.detected_items
            ]
            apply_detected_items_to_report(report, tuples)
    except Exception:
        pass

    return report


def generate_action_plan_with_fallback(
    redacted_text: str,
    current_city: str,
    current_country: str,
    service: GeminiService,
) -> tuple[ActionPlanResponse, str]:
    """Generate Letter Action Plan via AI, falling back to local DB on outage.

    Privacy invariant: `PIILeakGuardError` is NEVER swallowed or bypassed.
    """
    try:
        plan = service.generate_document_action_plan(
            redacted_text=redacted_text,
            current_city=current_city,
            current_country=current_country,
        )
        return plan, "live"
    except PIILeakGuardError:
        raise
    except Exception as exc:
        log_error("letter_guide_action_plan", exc)
        return get_fallback_action_plan(current_city, current_country), "fallback"


def _clear_letters_page(state: UserState, store: StateStorageBackend | None) -> None:
    """Reset the Letter & Form Guide state cleanly so user can scan a fresh letter."""
    state.m1_document_summary = ""
    state.m1_action_steps = []
    state.m1_completed_steps = []
    st.session_state["m1_redaction_report"] = None
    st.session_state["m1_edited_redacted_text"] = ""
    st.session_state["m1_redaction_approved"] = False
    st.session_state["m1_last_file_sig"] = None
    st.session_state["m1_plan_source"] = None
    st.session_state["m1_scanned_name"] = ""
    st.session_state["letter_camera_allowed"] = False
    persist_if_tracked(state, store)


def _process_raw_letter(
    raw_text: str,
    doc_name: str,
    sig: str,
    state: UserState,
    service: GeminiService,
    store: StateStorageBackend | None,
) -> None:
    """Run local RAM PII scrubbing + store report in volatile session RAM."""
    with st.status("Scanning locally in RAM…", expanded=True) as status:
        st.write(":material/privacy_tip: Detecting & masking personal details on device…")
        report = scrub_document_text_with_background_check(raw_text, service)
        st.session_state["m1_redaction_report"] = report
        st.session_state["m1_edited_redacted_text"] = report.redacted_text
        st.session_state["m1_redaction_approved"] = False
        st.session_state["m1_last_file_sig"] = sig
        st.session_state["m1_scanned_name"] = doc_name
        state.m1_document_summary = ""
        state.m1_action_steps = []
        state.m1_completed_steps = []
        persist_if_tracked(state, store)
        status.update(
            label=f"Masked {len(report.findings)} personal items · Raw bytes wiped",
            state="complete",
            expanded=False,
        )


def _set_letter_input_mode(mode: str) -> None:
    st.session_state["letter_input_mode"] = mode
    if mode != "camera":
        st.session_state["letter_camera_allowed"] = False


def _set_letter_camera_allowed(allowed: bool) -> None:
    st.session_state["letter_camera_allowed"] = allowed


def render_letter_guide(
    state: UserState,
    service: GeminiService,
    store: StateStorageBackend | None = None,
) -> None:
    """Render Figma-matched Letters workflow: Add -> Review personal details -> Action plan."""
    report: RedactionReport | None = st.session_state.get("m1_redaction_report")
    has_plan = bool(state.m1_action_steps)
    prog = compute_letters_progress(state)

    # Dynamic Figma Hero Subtitle & Isolated XP calculation (20 XP upon scan, +25 XP per step done)
    if has_plan:
        subtitle = f"Your action plan · {len(state.m1_action_steps)} actions"
        display_xp = prog.xp
        display_pct = max(16, prog.pct) if prog.xp > 0 else 0
    elif report is not None:
        subtitle = "Review personal details"
        display_xp = max(20, prog.xp)
        display_pct = 16
    else:
        subtitle = "Add your letter"
        display_xp = 0
        display_pct = 0

    render_hero_header(subtitle)
    render_xp_card("Letters progress", xp=display_xp, pct=display_pct)

    # ── STATE 3: ACTION PLAN (Figma `plan` & `done` frames) ────────────────────────
    if has_plan:
        done_count, total_count, _ = compute_action_progress(
            state.m1_action_steps, state.m1_completed_steps
        )
        plan_source = st.session_state.get("m1_plan_source")
        if state.m1_document_summary:
            render_tint_card(
                f"Summary · {done_count}/{total_count} done",
                state.m1_document_summary,
            )
            badge_col1, badge_col2 = st.columns([2, 1])
            with badge_col1:
                st.caption("Bounded GenAI summary — informational only, not legal advice.")
            with badge_col2:
                if plan_source == "live":
                    st.badge("Live AI", icon=":material/auto_awesome:", color="green")
                elif plan_source == "fallback":
                    st.badge("Local DB", icon=":material/offline_bolt:", color="orange")

        updated_completed = set(state.m1_completed_steps)
        for step in state.m1_action_steps:
            is_done = step.step_number in updated_completed
            with st.container(border=True):
                checked = st.checkbox(
                    f"{step.title}",
                    value=is_done,
                    key=f"letter_step_done_{step.step_number}",
                )
                if checked != is_done:
                    if checked:
                        updated_completed.add(step.step_number)
                        st.toast(f"Done! +25 XP · {step.title}", icon=":material/check_circle:")
                    else:
                        updated_completed.discard(step.step_number)
                    state.m1_completed_steps = sorted(updated_completed)
                    persist_if_tracked(state, store)
                    st.rerun()
                with st.expander("Details & items to bring", expanded=False):
                    st.caption(step.description)
                    if step.required_items:
                        st.caption("**Bring:** " + " · ".join(step.required_items))

        if st.button(
            "Regenerate plan",
            type="secondary",
            key="letter_regen_btn",
            width="stretch",
        ):
            edited_text = st.session_state.get("m1_edited_redacted_text", "")
            if edited_text.strip():
                with st.status("Regenerating action plan…", expanded=False) as status:
                    try:
                        plan, source = generate_action_plan_with_fallback(
                            redacted_text=edited_text,
                            current_city=state.context.current_city,
                            current_country=state.context.current_country,
                            service=service,
                        )
                        state.m1_document_summary = plan.document_summary
                        state.m1_action_steps = plan.steps
                        state.m1_completed_steps = []
                        st.session_state["m1_plan_source"] = source
                        persist_if_tracked(state, store)
                        status.update(label="Fresh action plan ready", state="complete")
                    except PIILeakGuardError as exc:
                        status.update(label="Blocked by privacy firewall", state="error")
                        st.error(str(exc))
                        return
                st.rerun()

        if st.button(
            "Clear and add new document",
            type="secondary",
            key="letter_clear_btn",
            width="stretch",
        ):
            _clear_letters_page(state, store)
            st.toast("Cleared. Ready for a new letter.", icon=":material/restart_alt:")
            st.rerun()
        return

    # ── STATE 2: REVIEW PERSONAL DETAILS (Figma `lock` & `ok` frames) ─────────────
    if report is not None:
        if report.document_type_en:
            st.caption(f":material/description: **{report.document_type_en}**")

        # Show each masked finding as a clean Figma `#EEF0FF` pill card
        if report.findings:
            for item in report.findings[:6]:
                render_tint_card(f"{item.label}: {item.original} → {item.masked_as}")
            if len(report.findings) > 6:
                with st.expander(f"View all {len(report.findings)} masked items", expanded=False):
                    rows = [
                        {
                            "Field": f.label,
                            "Original (device only)": f.original,
                            "Sent to LLM as": f.masked_as,
                        }
                        for f in report.findings
                    ]
                    st.dataframe(rows, width="stretch", hide_index=True)
        else:
            render_tint_card(format_redaction_summary(report))

        with st.expander("Edit masked text or mask another word", expanded=False, icon=":material/tune:"):
            mc1, mc2 = st.columns([3, 1], vertical_alignment="bottom")
            with mc1:
                extra_term = st.text_input(
                    "Mask another word or number",
                    placeholder="e.g. landlord name, account number…",
                    key="letter_manual_mask_input",
                )
            with mc2:
                if st.button("Mask", key="letter_manual_mask_btn", width="stretch"):
                    if extra_term.strip():
                        current_txt = st.session_state.get("m1_edited_redacted_text", report.redacted_text)
                        new_report, new_txt, changed = apply_manual_mask(report, current_txt, extra_term)
                        if changed:
                            st.session_state["m1_redaction_report"] = new_report
                            st.session_state["m1_edited_redacted_text"] = new_txt
                            st.toast(f"Masked '{extra_term.strip()}'", icon=":material/verified_user:")
                            st.rerun()
                        else:
                            st.warning("Not found in the masked text.")

            edited_text = st.text_area(
                "Text that will be sent to AI (placeholders only)",
                value=st.session_state.get("m1_edited_redacted_text", report.redacted_text),
                height=130,
                key="letter_redacted_text_editor",
            )
            st.session_state["m1_edited_redacted_text"] = edited_text

        edited_text = st.session_state.get("m1_edited_redacted_text", report.redacted_text)

        # Exact Figma white rounded card checkbox ("I checked the masked text")
        with st.container(border=True):
            approved = st.checkbox(
                "I checked the masked text",
                value=bool(st.session_state.get("m1_redaction_approved", False)),
                key="letter_gate_approval_checkbox",
            )
            st.session_state["m1_redaction_approved"] = approved

        allowed, gate_reason = can_send_to_gemini(report, edited_text, approved)
        if not allowed and approved:
            st.warning(gate_reason)

        if st.button(
            "Generate action plan",
            type="primary",
            disabled=not allowed,
            key="letter_generate_plan_btn",
            width="stretch",
        ):
            with st.status("Building your action plan…", expanded=False) as status:
                try:
                    plan, source = generate_action_plan_with_fallback(
                        redacted_text=edited_text,
                        current_city=state.context.current_city,
                        current_country=state.context.current_country,
                        service=service,
                    )
                    state.m1_document_summary = plan.document_summary
                    state.m1_action_steps = plan.steps
                    state.m1_completed_steps = []
                    st.session_state["m1_plan_source"] = source
                    persist_if_tracked(state, store)
                    status.update(label="Action plan ready", state="complete")
                except PIILeakGuardError as exc:
                    status.update(label="Blocked by privacy firewall", state="error")
                    st.error(str(exc))
                    return
            st.rerun()

        if st.button(
            "Clear",
            type="secondary",
            key="letter_review_clear_btn",
            width="stretch",
        ):
            _clear_letters_page(state, store)
            st.toast("Cleared.", icon=":material/restart_alt:")
            st.rerun()
        return

    # ── STATE 1: ADD YOUR LETTER (File upload default; Camera requires explicit permission) ─
    st.session_state.setdefault("letter_input_mode", "file")
    st.session_state.setdefault("letter_camera_allowed", False)
    mode = st.session_state["letter_input_mode"]

    t1, t2 = st.columns(2, gap="small")
    with t1:
        st.button(
            "File upload",
            type="primary" if mode == "file" else "secondary",
            key="letter_mode_file_btn",
            on_click=_set_letter_input_mode,
            args=("file",),
            width="stretch",
        )
    with t2:
        st.button(
            "Camera scanner",
            type="primary" if mode == "camera" else "secondary",
            key="letter_mode_camera_btn",
            on_click=_set_letter_input_mode,
            args=("camera",),
            width="stretch",
        )

    if mode == "file":
        render_scanner_viewfinder("Choose files", "Up to 5: PDF, TXT, JPG, PNG, WEBP")
        uploaded_files = st.file_uploader(
            "Choose files",
            type=["pdf", "txt", "png", "jpg", "jpeg", "webp"],
            accept_multiple_files=True,
            key="letter_file_uploader",
            label_visibility="collapsed",
        )
        if uploaded_files:
            limited = uploaded_files[:5]
            file_sig = "|".join(f"{f.name}:{f.size}" for f in limited)
            if st.session_state.get("m1_last_file_sig") != file_sig:
                parts: list[str] = []
                try:
                    for uf in limited:
                        extraction = extract_text_ram_only(uf.getvalue(), uf.name)
                        if extraction.text.strip():
                            parts.append(extraction.text.strip())
                    combined_text = "\n\n---\n\n".join(parts)
                    if not combined_text.strip():
                        st.warning("No readable text found in the uploaded file(s).")
                    else:
                        label = limited[0].name if len(limited) == 1 else f"{len(limited)} documents"
                        _process_raw_letter(
                            combined_text, label, file_sig, state, service, store
                        )
                        st.rerun()
                except Exception as exc:
                    log_error("letter_upload_ocr", exc)
                    st.error(f"Could not process file: {exc}")
    else:
        render_scanner_viewfinder("Scan with camera", "Take a photo of your letter")
        if not st.session_state.get("letter_camera_allowed", False):
            with st.container(border=True):
                st.markdown(":material/photo_camera: **Camera permission needed**")
                st.caption(
                    "Allow camera access to scan your letter. Your photo is read in temporary "
                    "RAM only and wiped immediately — never saved to disk."
                )
                st.button(
                    "Allow & open camera",
                    type="primary",
                    icon=":material/photo_camera:",
                    key="letter_allow_camera_btn",
                    on_click=_set_letter_camera_allowed,
                    args=(True,),
                    width="stretch",
                )
        else:
            photo = st.camera_input(
                "Take a photo of your letter",
                key="letter_camera_input",
                label_visibility="collapsed",
            )
            st.button(
                "Close camera",
                type="secondary",
                icon=":material/videocam_off:",
                key="letter_close_camera_btn",
                on_click=_set_letter_camera_allowed,
                args=(False,),
                width="stretch",
            )
            if photo is not None:
                cam_sig = f"cam:{photo.name}:{photo.size}"
                if st.session_state.get("m1_last_file_sig") != cam_sig:
                    try:
                        extraction = extract_text_ram_only(photo.getvalue(), photo.name or "camera.jpg")
                        if not extraction.text.strip():
                            st.warning("Could not read text from photo. Try better lighting or upload a file.")
                        else:
                            st.session_state["letter_camera_allowed"] = False
                            _process_raw_letter(
                                extraction.text, "Camera scan", cam_sig, state, service, store
                            )
                            st.rerun()
                    except Exception as exc:
                        log_error("letter_camera_ocr", exc)
                        st.error(f"Could not process photo: {exc}")

    if st.button(
        "Try sample letter",
        type="secondary",
        key="letter_load_sample_btn",
        width="stretch",
    ):
        _process_raw_letter(
            SAMPLE_M1_RAW_DOCUMENT,
            "Sample Hamburg Anmeldung Letter",
            "__sample_letter__",
            state,
            service,
            store,
        )
        st.rerun()
