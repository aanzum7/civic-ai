"""Cultural Cues — Exact Figma Flow (Generate 5 Cues -> #EEF0FF Cards -> Learned +20 XP & Regenerate)."""

from __future__ import annotations

import html

import streamlit as st

from core.auth_storage import StateStorageBackend, persist_if_tracked
from core.error_logger import log_error
from core.fallback_data import get_fallback_cultural_norms
from core.figma_ui import is_dark_theme, render_card_heading, render_xp_card
from core.gamification import compute_cues_progress
from core.gemini_service import GeminiService
from core.models import CulturalNorm, CulturalNormsResponse, UserState


def compute_norms_readiness(
    norms: list[CulturalNorm],
    learned_ids: list[str],
) -> tuple[int, int, float]:
    """Compute `(learned_count, total_count, ratio)` for Cultural Cues."""
    total = len(norms)
    if total == 0:
        return 0, 0, 0.0
    valid_ids = {norm.id for norm in norms}
    learned = len(valid_ids.intersection(learned_ids))
    return learned, total, learned / total


@st.cache_data(ttl=86400, max_entries=200, show_spinner=False)
def _cached_norms_payload(
    country_norm: str,
    city_norm: str,
    _service: GeminiService,
) -> dict:
    resp = _service.generate_cultural_norms(
        current_country=country_norm,
        current_city=city_norm,
    )
    return resp.model_dump(mode="json")


def fetch_cultural_norms_cached(
    current_country: str,
    current_city: str,
    service: GeminiService,
) -> CulturalNormsResponse:
    """Fetch Top 5 local cultural cues via top-level 24h Streamlit cache."""
    payload = _cached_norms_payload(
        current_country.strip(),
        current_city.strip(),
        service,
    )
    return CulturalNormsResponse.model_validate(payload)


def fetch_cultural_norms_with_fallback(
    current_country: str,
    current_city: str,
    service: GeminiService,
    variant: int = 0,
) -> tuple[CulturalNormsResponse, str]:
    """Return `(CulturalNormsResponse, source)` falling back to local DB if all AI models fail."""
    try:
        resp = fetch_cultural_norms_cached(
            current_country=current_country,
            current_city=current_city,
            service=service,
        )
        return resp, "live"
    except Exception as exc:
        log_error("cultural_cues", exc)
        return (
            get_fallback_cultural_norms(
                current_country=current_country,
                current_city=current_city,
                variant=variant,
            ),
            "fallback",
        )


def render_cultural_cues(
    state: UserState,
    service: GeminiService,
    store: StateStorageBackend | None = None,
) -> None:
    """Render Figma-matched Cues page: XP Card + No cues yet / Your 5 cues card."""
    ctx = state.context
    prog = compute_cues_progress(state)
    has_norms = bool(state.m2_norms)

    render_xp_card(
        "Cues progress",
        xp=prog.xp,
        pct=prog.pct,
        subtext=f"{prog.done} cues learned",
    )

    with st.container(border=True, key="white_card_cues_main"):
        if not has_norms:
            render_card_heading(
                "No cues yet",
                f"Only your cities ({ctx.current_city}, {ctx.current_country}) are sent to AI.",
            )
            if st.button(
                "Generate 5 cues",
                icon=":material/auto_awesome:",
                type="primary",
                key="cues_load_btn",
                width="stretch",
            ):
                with st.status("Generating 5 cues…", expanded=False) as status:
                    resp, source = fetch_cultural_norms_with_fallback(
                        current_country=ctx.current_country,
                        current_city=ctx.current_city,
                        service=service,
                        variant=int(st.session_state.get("cues_variant", 0)),
                    )
                    state.m2_norms = resp.norms
                    st.session_state["m2_source"] = source
                    persist_if_tracked(state, store)
                    status.update(label="5 cues ready", state="complete")
                st.rerun()
            return

        src_prefix = (
            "Live AI list."
            if st.session_state.get("m2_source") == "live"
            else "Offline sample list."
        )
        render_card_heading(
            "Your 5 cues",
            f"{src_prefix} Saved until you clear it or close the page.",
        )

        dark = is_dark_theme()
        title_color = "#F4F5FF" if dark else "#141B3C"
        body_color = "#CBD5E1" if dark else "#515A7A"
        learned_set = set(state.m2_learned_ids)

        for norm in state.m2_norms:
            is_learned = norm.id in learned_set
            card_key = f"tint_card_done_cue_{norm.id}" if is_learned else f"tint_card_cue_{norm.id}"
            badge_html = (
                '<div style="margin-bottom:6px;">'
                '<span style="display:inline-block;background:#0F766E;color:#FFFFFF;'
                'font-size:11px;font-weight:700;padding:2px 8px;border-radius:99px;">✓ Learned</span>'
                "</div>"
                if is_learned
                else ""
            )
            with st.container(key=card_key):
                st.markdown(
                    f'{badge_html}'
                    f'<div style="font-family:Inter,sans-serif;font-weight:700;font-size:15px;'
                    f'color:{title_color};line-height:1.3;margin-bottom:4px;">'
                    f'{html.escape(norm.title)}</div>'
                    f'<div style="font-family:Inter,sans-serif;font-weight:400;font-size:13px;'
                    f'color:{body_color};line-height:1.42;margin-bottom:6px;">'
                    f'{html.escape(norm.why_it_matters)}</div>',
                    unsafe_allow_html=True,
                )

                with st.expander("Do & Don't tips", expanded=False):
                    st.markdown(f":material/check_circle: **Do:** {norm.do_tip}")
                    st.markdown(f":material/cancel: **Don't:** {norm.dont_tip}")

                if is_learned:
                    with st.container(key=f"marked_done_pill_cue_{norm.id}"):
                        if st.button(
                            "Learned · +20 XP",
                            icon=":material/verified:",
                            type="secondary",
                            key=f"cues_learned_btn_{norm.id}",
                            width="stretch",
                        ):
                            learned_set.discard(norm.id)
                            state.m2_learned_ids = sorted(learned_set)
                            persist_if_tracked(state, store)
                            st.rerun()
                else:
                    if st.button(
                        "Mark as learned",
                        icon=":material/school:",
                        type="secondary",
                        key=f"cues_learned_btn_{norm.id}",
                        width="stretch",
                    ):
                        learned_set.add(norm.id)
                        state.m2_learned_ids = sorted(learned_set)
                        persist_if_tracked(state, store)
                        st.toast(f"Learned! +20 XP · {norm.title}", icon=":material/verified:")
                        st.rerun()

        if st.button(
            "Regenerate",
            icon=":material/refresh:",
            type="primary",
            key="cues_regen_btn",
            width="stretch",
        ):
            _cached_norms_payload.clear()
            next_variant = int(st.session_state.get("cues_variant", 0)) + 1
            st.session_state["cues_variant"] = next_variant
            with st.status("Generating 5 cues…", expanded=False) as status:
                resp, source = fetch_cultural_norms_with_fallback(
                    current_country=ctx.current_country,
                    current_city=ctx.current_city,
                    service=service,
                    variant=next_variant,
                )
                state.m2_norms = resp.norms
                state.m2_learned_ids = []
                st.session_state["m2_source"] = source
                persist_if_tracked(state, store)
                status.update(label="Fresh 5 cues ready", state="complete")
            st.rerun()

        if st.button(
            "Clear saved cues",
            icon=":material/delete_outline:",
            type="secondary",
            key="cues_clear_btn",
            width="stretch",
        ):
            state.m2_norms = []
            state.m2_learned_ids = []
            st.session_state["m2_source"] = None
            persist_if_tracked(state, store)
            st.toast("Saved cues cleared.", icon=":material/restart_alt:")
            st.rerun()
