"""Cultural Cues — Exact Figma Flow (Generate 5 Cues -> Clean Cue Cards -> Regenerate Set A/B & Clear)."""

from __future__ import annotations

import streamlit as st

from core.auth_storage import StateStorageBackend, persist_if_tracked
from core.context_ui import render_context_confirmation_gate
from core.error_logger import log_error
from core.fallback_data import get_fallback_cultural_norms
from core.figma_ui import render_hero_header, render_xp_card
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
    """Render Figma-matched Cues page: Empty Generate CTA -> 5 Clean Cue Cards -> Regenerate & Clear."""
    ctx = state.context
    prog = compute_cues_progress(state)
    has_norms = bool(state.m2_norms)

    if has_norms:
        set_label = "set B" if st.session_state.get("cues_variant", 0) % 2 == 1 else "set A"
        subtitle = f"Your 5 cues · {ctx.current_city} ({set_label})"
    else:
        subtitle = "Nothing generated yet"

    render_hero_header(subtitle)
    render_xp_card("Cues progress", xp=prog.xp, pct=prog.pct)

    if not render_context_confirmation_gate(state=state, store=store, key_prefix="cues"):
        return

    if not has_norms:
        if st.button(
            f"Generate 5 cues · {ctx.current_city}",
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

    learned_set = set(state.m2_learned_ids)
    for norm in state.m2_norms:
        is_learned = norm.id in learned_set
        with st.container(border=True):
            toggled = st.checkbox(
                norm.title,
                value=is_learned,
                key=f"cues_learned_{norm.id}",
            )
            if toggled != is_learned:
                if toggled:
                    learned_set.add(norm.id)
                    st.toast(f"Learned! +20 XP · {norm.title}", icon=":material/verified:")
                else:
                    learned_set.discard(norm.id)
                state.m2_learned_ids = sorted(learned_set)
                persist_if_tracked(state, store)
                st.rerun()

            with st.expander("Why it matters & Do / Don't", expanded=False):
                st.caption(norm.why_it_matters)
                st.markdown(f":material/check_circle: **Do:** {norm.do_tip}")
                st.markdown(f":material/cancel: **Don't:** {norm.dont_tip}")

    if st.button(
        "Regenerate",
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
        "Clear",
        type="secondary",
        key="cues_clear_btn",
        width="stretch",
    ):
        state.m2_norms = []
        state.m2_learned_ids = []
        st.session_state["m2_source"] = None
        persist_if_tracked(state, store)
        st.toast("Cues cleared.", icon=":material/restart_alt:")
        st.rerun()
