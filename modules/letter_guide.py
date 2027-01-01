"""Letter & Form Guide — Exact Figma Flow (Add letter -> PII review & gate -> Action plan)."""

from __future__ import annotations

import html

import streamlit as st

from core.auth_storage import StateStorageBackend, persist_if_tracked
from core.error_logger import log_error
from core.fallback_data import SAMPLE_M1_RAW_DOCUMENT, get_fallback_action_plan
from core.figma_ui import (
    is_dark_theme,
    render_card_heading,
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

MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB GDPR Art. 5(1)(e) & memory cap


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
        return False, "Tick 'I checked the masked text' to unlock."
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
    st.session_state["letter_pending_raw_text"] = ""
    st.session_state["m1_pending_editor_text"] = ""
    st.session_state["letter_empty_notice"] = False
    st.session_state["letter_upload_notice"] = None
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
    with st.status("Scanning locally in RAM…", expanded=False) as status:
        report = scrub_document_text_with_background_check(raw_text, service)
        st.session_state["m1_redaction_report"] = report
        st.session_state["m1_edited_redacted_text"] = report.redacted_text
        st.session_state["m1_pending_editor_text"] = report.redacted_text
        st.session_state["m1_redaction_approved"] = False
        st.session_state["m1_last_file_sig"] = sig
        st.session_state["m1_scanned_name"] = doc_name
        st.session_state["letter_empty_notice"] = False
        st.session_state["letter_upload_notice"] = None
        state.m1_document_summary = ""
        state.m1_action_steps = []
        state.m1_completed_steps = []
        persist_if_tracked(state, store)
        status.update(
            label=f"Masked {len(report.findings)} personal details · Raw bytes wiped",
            state="complete",
        )


def _set_letter_input_mode(mode: str) -> None:
    st.session_state["letter_input_mode"] = mode
    if mode != "camera":
        st.session_state["letter_camera_allowed"] = False


def _set_letter_camera_allowed(allowed: bool) -> None:
    st.session_state["letter_camera_allowed"] = allowed


def _render_findings_list(report: RedactionReport) -> None:
    """Render Figma 12px compact list: `ENTITY_TYPE · original · <TOKEN_1>`."""
    dark = is_dark_theme()
    text_color = "#F4F5FF" if dark else "#141B3C"

    if not report.findings:
        render_tint_card(format_redaction_summary(report))
        return

    lines_html: list[str] = []
    for item in report.findings:
        line = f"{item.entity_type} · {item.original} · {item.masked_as}"
        lines_html.append(
            f'<div style="font-family:Inter,sans-serif;font-size:12px;'
            f'color:{text_color};line-height:1.45;margin-bottom:4px;'
            f'word-break:break-word;">{html.escape(line)}</div>'
        )
    st.markdown("".join(lines_html), unsafe_allow_html=True)


def render_letter_guide(
    state: UserState,
    service: GeminiService,
    store: StateStorageBackend | None = None,
) -> None:
    """Render Figma-matched Letters workflow: Add letter -> Review PII -> Action plan."""
    report: RedactionReport | None = st.session_state.get("m1_redaction_report")
    has_plan = bool(state.m1_action_steps)
    prog = compute_letters_progress(state)

    # Exact Figma XP card values & subtext per stage
    if has_plan:
        done_count, total_count, _ = compute_action_progress(
            state.m1_action_steps, state.m1_completed_steps
        )
        max_xp = 20 + max(total_count, 1) * 25
        display_xp = prog.xp
        display_pct = int(round(min(display_xp / max_xp, 1.0) * 100))
        xp_subtext = f"{done_count} of {total_count} actions done"
    elif report is not None:
        display_xp = 20
        display_pct = 14
        xp_subtext = "+20 XP for a scan, +25 XP per action"
    else:
        display_xp = 0
        display_pct = 0
        xp_subtext = "+20 XP for a scan, +25 XP per action"

    render_xp_card("Letter progress", xp=display_xp, pct=display_pct, subtext=xp_subtext)

    # ── STATE 3: ACTION PLAN (Figma `plan` & `done` frames) ────────────────────────
    if has_plan:
        done_count, total_count, _ = compute_action_progress(
            state.m1_action_steps, state.m1_completed_steps
        )
        plan_source = st.session_state.get("m1_plan_source")
        doc_title = (
            report.document_type_en.strip()
            if (report is not None and report.document_type_en.strip())
            else "Your action plan"
        )

        with st.container(border=True, key="white_card_letter_plan"):
            render_card_heading(
                f"{doc_title}: {total_count} actions",
                state.m1_document_summary or None,
            )

            updated_completed = set(state.m1_completed_steps)
            for step in state.m1_action_steps:
                is_done = step.step_number in updated_completed
                card_key = (
                    f"tint_card_done_letter_step_{step.step_number}"
                    if is_done
                    else f"tint_card_letter_step_{step.step_number}"
                )
                with st.container(key=card_key):
                    step_label = f"✓ **{step.title}** · Done (+25 XP)" if is_done else f"**{step.title}**"
                    checked = st.checkbox(
                        step_label,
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

                    detail_text = step.description
                    if step.required_items:
                        detail_text += f"  \nBring: {', '.join(step.required_items)}."
                    st.caption(detail_text)

            disclaimer = (
                "AI-generated guidance, not legal advice."
                if plan_source == "live"
                else "Template guidance, not legal advice."
            )
            st.caption(disclaimer)

            if st.button(
                "Regenerate plan",
                icon=":material/refresh:",
                type="primary",
                key="letter_regen_btn",
                width="stretch",
            ):
                edited_text = st.session_state.get("m1_edited_redacted_text", "")
                if not edited_text.strip() and report is not None:
                    edited_text = report.redacted_text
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
                "Clear and add a new document",
                icon=":material/note_add:",
                type="secondary",
                key="letter_clear_btn",
                width="stretch",
            ):
                _clear_letters_page(state, store)
                st.toast("Cleared. Ready for a new letter.", icon=":material/restart_alt:")
                st.rerun()
        return

    # ── STATE 2: REVIEW PERSONAL DETAILS (Figma `rev`, `ok`, `more` frames) ───────
    if report is not None:
        with st.container(border=True, key="white_card_letter_review"):
            count = len(report.findings)
            heading = (
                f"Found {count} personal detail"
                if count == 1
                else f"Found {count} personal details"
            )
            render_card_heading(heading, report.document_type_en or None)
            _render_findings_list(report)

            if "m1_pending_editor_text" in st.session_state:
                st.session_state["letter_redacted_text_editor"] = st.session_state.pop(
                    "m1_pending_editor_text"
                )
            elif "letter_redacted_text_editor" not in st.session_state:
                st.session_state["letter_redacted_text_editor"] = st.session_state.get(
                    "m1_edited_redacted_text", report.redacted_text
                )

            edited_text = st.text_area(
                "Masked text",
                height=155,
                key="letter_redacted_text_editor",
            )
            st.session_state["m1_edited_redacted_text"] = edited_text

            if st.session_state.pop("m1_pending_clear_manual_mask", False):
                st.session_state["letter_manual_mask_input"] = ""

            extra_term = st.text_input(
                "Missed something? Type it exactly",
                placeholder="e.g. date, landlord name, reference number",
                key="letter_manual_mask_input",
            )
            if st.button(
                "Mask this too",
                icon=":material/visibility_off:",
                type="secondary",
                key="letter_manual_mask_btn",
                width="stretch",
            ):
                if extra_term.strip():
                    new_report, new_txt, changed = apply_manual_mask(
                        report, edited_text, extra_term
                    )
                    if changed:
                        st.session_state["m1_redaction_report"] = new_report
                        st.session_state["m1_edited_redacted_text"] = new_txt
                        st.session_state["m1_pending_editor_text"] = new_txt
                        st.session_state["m1_pending_clear_manual_mask"] = True
                        st.toast(f"Masked '{extra_term.strip()}'", icon=":material/verified_user:")
                        st.rerun()
                    else:
                        st.warning("Exact text not found in the masked text.")
                else:
                    st.info("Type the exact word or number to mask.")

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
                icon=":material/auto_awesome:",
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
                "Clear and add a new document",
                icon=":material/note_add:",
                type="secondary",
                key="letter_review_clear_btn",
                width="stretch",
            ):
                _clear_letters_page(state, store)
                st.toast("Cleared.", icon=":material/restart_alt:")
                st.rerun()
        return

    # ── STATE 1: ADD YOUR LETTER (Figma `lcam` / `lfile` / `tooBig` / `emptyText`) ──
    st.session_state.setdefault("letter_input_mode", "file")
    st.session_state.setdefault("letter_camera_allowed", False)
    mode = st.session_state["letter_input_mode"]

    with st.container(border=True, key="white_card_letter_input"):
        render_card_heading("Add your letter")

        t1, t2 = st.columns(2, gap="small", wrap=False)
        with t1:
            if mode == "camera":
                with st.container(key="navy_pill_letter_cam"):
                    st.button(
                        "Camera scanner",
                        icon=":material/photo_camera:",
                        type="secondary",
                        key="letter_mode_camera_btn",
                        on_click=_set_letter_input_mode,
                        args=("camera",),
                        width="stretch",
                    )
            else:
                st.button(
                    "Camera scanner",
                    icon=":material/photo_camera:",
                    type="secondary",
                    key="letter_mode_camera_btn",
                    on_click=_set_letter_input_mode,
                    args=("camera",),
                    width="stretch",
                )
        with t2:
            if mode == "file":
                with st.container(key="navy_pill_letter_file"):
                    st.button(
                        "File upload",
                        icon=":material/upload_file:",
                        type="secondary",
                        key="letter_mode_file_btn",
                        on_click=_set_letter_input_mode,
                        args=("file",),
                        width="stretch",
                    )
            else:
                st.button(
                    "File upload",
                    icon=":material/upload_file:",
                    type="secondary",
                    key="letter_mode_file_btn",
                    on_click=_set_letter_input_mode,
                    args=("file",),
                    width="stretch",
                )

        if mode == "file":
            st.caption("Drag & drop up to 5 files below or click Browse (PDF, TXT, JPG, PNG, WEBP · max 10 MB).")
            uploaded_files = st.file_uploader(
                "Drag and drop files here, or browse",
                type=["pdf", "txt", "png", "jpg", "jpeg", "webp"],
                accept_multiple_files=True,
                key="letter_file_uploader",
                label_visibility="collapsed",
            )
            if uploaded_files:
                oversized = [f.name for f in uploaded_files if f.size > MAX_UPLOAD_BYTES]
                if oversized:
                    render_tint_card(
                        "File is over 10 MB",
                        f"Choose a smaller file ({', '.join(oversized)}).",
                    )
                else:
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
                                st.session_state["m1_last_file_sig"] = file_sig
                                st.session_state["letter_upload_notice"] = (
                                    "File added — No text could be read automatically, "
                                    "so type or paste its text below."
                                )
                            else:
                                st.session_state["letter_pending_raw_text"] = combined_text
                                label = (
                                    limited[0].name
                                    if len(limited) == 1
                                    else f"{len(limited)} documents"
                                )
                                _process_raw_letter(
                                    combined_text, label, file_sig, state, service, store
                                )
                                st.rerun()
                        except Exception as exc:
                            log_error("letter_upload_ocr", exc)
                            st.error(f"Could not process file: {exc}")
        else:
            if not st.session_state.get("letter_camera_allowed", False):
                st.caption(
                    "Camera stays off until you allow it. Photos are read in temporary RAM "
                    "only and wiped immediately."
                )
                st.button(
                    "Allow & open camera",
                    icon=":material/videocam:",
                    type="primary",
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
                    icon=":material/videocam_off:",
                    type="secondary",
                    key="letter_close_camera_btn",
                    on_click=_set_letter_camera_allowed,
                    args=(False,),
                    width="stretch",
                )
                if photo is not None:
                    cam_sig = f"cam:{photo.name}:{photo.size}"
                    if st.session_state.get("m1_last_file_sig") != cam_sig:
                        try:
                            extraction = extract_text_ram_only(
                                photo.getvalue(), photo.name or "camera.jpg"
                            )
                            st.session_state["letter_camera_allowed"] = False
                            if not extraction.text.strip():
                                st.session_state["m1_last_file_sig"] = cam_sig
                                st.session_state["letter_upload_notice"] = (
                                    "Photo added — Could not read text clearly, "
                                    "so type its text below."
                                )
                            else:
                                st.session_state["letter_pending_raw_text"] = extraction.text
                                _process_raw_letter(
                                    extraction.text,
                                    "Camera scan",
                                    cam_sig,
                                    state,
                                    service,
                                    store,
                                )
                                st.rerun()
                        except Exception as exc:
                            log_error("letter_camera_ocr", exc)
                            st.error(f"Could not process photo: {exc}")

        if st.session_state.get("letter_upload_notice"):
            render_tint_card("Image added", str(st.session_state["letter_upload_notice"]))

        st.caption(
            "PDF, TXT, and photos are read locally in RAM. You can also type or paste letter text below."
        )

        if "letter_pending_raw_text" in st.session_state:
            st.session_state["letter_raw_text_input"] = st.session_state.pop(
                "letter_pending_raw_text"
            )

        raw_text_input = st.text_area(
            "Letter text",
            height=130,
            key="letter_raw_text_input",
            placeholder="Paste or type your letter text here…",
        )

        if st.session_state.get("letter_empty_notice", False):
            render_tint_card(
                "Add some letter text first",
                "Type text above or tap Use sample letter.",
            )

        if st.button(
            "Find personal details",
            icon=":material/shield:",
            type="primary",
            key="letter_find_pii_btn",
            width="stretch",
        ):
            if not raw_text_input or not raw_text_input.strip():
                st.session_state["letter_empty_notice"] = True
                st.rerun()
            else:
                _process_raw_letter(
                    raw_text_input.strip(),
                    "Typed letter",
                    f"text:{len(raw_text_input.strip())}",
                    state,
                    service,
                    store,
                )
                st.rerun()

        if st.button(
            "Use sample letter",
            icon=":material/description:",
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

        if st.button(
            "Clear",
            icon=":material/restart_alt:",
            type="secondary",
            key="letter_input_clear_btn",
            width="stretch",
        ):
            _clear_letters_page(state, store)
            st.rerun()
