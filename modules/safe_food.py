"""Safe Food Advice — Exact Figma Flow (Generate 5 Food + Camera/File Label Translator)."""

from __future__ import annotations

import streamlit as st

from core.auth_storage import StateStorageBackend, persist_if_tracked
from core.context_ui import render_context_confirmation_gate
from core.error_logger import log_error
from core.fallback_data import get_fallback_cuisine, get_fallback_food_label_translation
from core.figma_ui import (
    render_hero_header,
    render_scanner_viewfinder,
    render_tint_card,
    render_xp_card,
)
from core.gamification import compute_food_progress
from core.gemini_service import GeminiService
from core.models import (
    CuisineResponse,
    DishRecommendation,
    FoodLabelTranslation,
    SharedContext,
    UserState,
)
from core.pii_engine import extract_text_ram_only


def compute_tried_progress(
    dishes: list[DishRecommendation],
    tried_ids: list[str],
) -> tuple[int, int, float]:
    """Compute `(tried_count, total_count, ratio)` for Safe Food Advice."""
    total = len(dishes)
    if total == 0:
        return 0, 0, 0.0
    valid_ids = {dish.id for dish in dishes}
    tried = len(valid_ids.intersection(tried_ids))
    return tried, total, tried / total


def record_dish_feedback(state: UserState, dish_name: str, sentiment: str) -> None:
    """Record 'love' or 'dislike' feedback cleanly without duplicates or conflicts."""
    if sentiment == "love":
        if dish_name not in state.m3_loved_names:
            state.m3_loved_names.append(dish_name)
        if dish_name in state.m3_disliked_names:
            state.m3_disliked_names.remove(dish_name)
    elif sentiment == "dislike":
        if dish_name not in state.m3_disliked_names:
            state.m3_disliked_names.append(dish_name)
        if dish_name in state.m3_loved_names:
            state.m3_loved_names.remove(dish_name)
    else:
        raise ValueError(f"Unknown sentiment: {sentiment}")


def toggle_favorite_dish(state: UserState, dish: DishRecommendation) -> bool:
    """Toggle a dish in `state.m3_favorites`. Returns True if now favorited."""
    existing_idx = next(
        (idx for idx, fav in enumerate(state.m3_favorites) if fav.name == dish.name),
        None,
    )
    if existing_idx is not None:
        state.m3_favorites.pop(existing_idx)
        return False
    state.m3_favorites.append(dish)
    return True


@st.cache_data(ttl=86400, max_entries=200, show_spinner=False)
def _cached_cuisine_payload(
    origin_country: str,
    origin_city: str,
    current_country: str,
    current_city: str,
    diet: str,
    loved: tuple[str, ...],
    disliked: tuple[str, ...],
    _service: GeminiService,
) -> dict:
    ctx = SharedContext(
        origin_country=origin_country,
        origin_city=origin_city,
        current_country=current_country,
        current_city=current_city,
        diet=diet,  # type: ignore[arg-type]
    )
    resp = _service.generate_local_cuisine(
        context=ctx,
        loved_dishes=list(loved),
        disliked_dishes=list(disliked),
    )
    return resp.model_dump(mode="json")


def fetch_local_cuisine_cached(
    context: SharedContext,
    loved_dishes: list[str],
    disliked_dishes: list[str],
    service: GeminiService,
) -> CuisineResponse:
    """Fetch Top 5 local-ingredient home dishes via top-level 24h Streamlit cache."""
    payload = _cached_cuisine_payload(
        context.origin_country.strip(),
        context.origin_city.strip(),
        context.current_country.strip(),
        context.current_city.strip(),
        context.diet,
        tuple(sorted(loved_dishes)),
        tuple(sorted(disliked_dishes)),
        service,
    )
    return CuisineResponse.model_validate(payload)


def fetch_local_cuisine_with_fallback(
    context: SharedContext,
    loved_dishes: list[str],
    disliked_dishes: list[str],
    service: GeminiService,
    variant: int = 0,
) -> tuple[CuisineResponse, str]:
    """Return `(CuisineResponse, source)` falling back to local DB if all AI models fail."""
    try:
        resp = fetch_local_cuisine_cached(
            context=context,
            loved_dishes=loved_dishes,
            disliked_dishes=disliked_dishes,
            service=service,
        )
        return resp, "live"
    except Exception as exc:
        log_error("safe_food", exc)
        return (
            get_fallback_cuisine(
                context=context,
                loved_dishes=loved_dishes,
                disliked_dishes=disliked_dishes,
                variant=variant,
            ),
            "fallback",
        )


def translate_food_label_with_fallback(
    raw_label_text: str,
    service: GeminiService,
) -> tuple[FoodLabelTranslation, str]:
    """Translate a scanned food label or menu into English + allergens with instant offline fallback."""
    try:
        res = service.translate_food_label(raw_label_text)
        return res, "live"
    except Exception as exc:
        log_error("food_label_translate", exc)
        return get_fallback_food_label_translation(raw_label_text), "fallback"


def _render_dish_card(
    dish: DishRecommendation,
    state: UserState,
    store: StateStorageBackend | None,
    key_prefix: str,
) -> None:
    """Render Figma-clean rounded dish card expanding to shelf names, stores & interactive buttons."""
    tried_set = set(state.m3_tried_ids)
    fav_names = {f.name for f in state.m3_favorites}
    is_tried = dish.id in tried_set
    is_fav = dish.name in fav_names
    is_loved = dish.name in state.m3_loved_names
    is_disliked = dish.name in state.m3_disliked_names

    with st.container(border=True):
        st.markdown(f"**{dish.name}** · {dish.prep_time_minutes} min")
        st.caption(dish.origin_note)

        with st.expander("Local ingredients & where to buy", expanded=False):
            if dish.ingredient_details:
                rows = [
                    {
                        "Ingredient": item.name,
                        "Local name": item.local_name,
                        "Where to buy": item.source,
                    }
                    for item in dish.ingredient_details
                ]
                st.dataframe(rows, width="stretch", hide_index=True)
            else:
                st.markdown(" · ".join(f"`{ing}`" for ing in dish.local_ingredients))

            if dish.smart_substitutions:
                st.caption("**Smart swaps:** " + " · ".join(dish.smart_substitutions))

        c_tried, c_love, c_dis, c_fav = st.columns([2, 1, 1, 1], vertical_alignment="center")
        with c_tried:
            toggled_tried = st.checkbox(
                "Tried it",
                value=is_tried,
                key=f"{key_prefix}_tried_{dish.id}",
            )
            if toggled_tried != is_tried:
                if toggled_tried:
                    tried_set.add(dish.id)
                    st.toast(f"Tried {dish.name}! +15 XP", icon=":material/restaurant:")
                else:
                    tried_set.discard(dish.id)
                state.m3_tried_ids = sorted(tried_set)
                persist_if_tracked(state, store)
                st.rerun()

        with c_love:
            if st.button(
                "❤️",
                type="primary" if is_loved else "secondary",
                key=f"{key_prefix}_love_{dish.id}",
                help="More like this",
                width="stretch",
            ):
                record_dish_feedback(state, dish.name, "love")
                persist_if_tracked(state, store)
                st.toast("Saved preference.", icon=":material/favorite:")
                st.rerun()

        with c_dis:
            if st.button(
                "👎",
                type="primary" if is_disliked else "secondary",
                key=f"{key_prefix}_dislike_{dish.id}",
                help="Show less like this",
                width="stretch",
            ):
                record_dish_feedback(state, dish.name, "dislike")
                persist_if_tracked(state, store)
                st.toast("Noted.", icon=":material/thumb_down:")
                st.rerun()

        with c_fav:
            if st.button(
                "⭐" if is_fav else "☆",
                type="primary" if is_fav else "secondary",
                key=f"{key_prefix}_fav_{dish.id}",
                help="Save favorite",
                width="stretch",
            ):
                now_fav = toggle_favorite_dish(state, dish)
                persist_if_tracked(state, store)
                st.toast(
                    "Added to Favorites (+10 XP)" if now_fav else "Removed from Favorites",
                    icon=":material/star:",
                )
                st.rerun()


def _set_food_scan_mode(mode: str) -> None:
    st.session_state["food_scan_mode"] = mode
    if mode != "camera":
        st.session_state["food_camera_allowed"] = False


def _set_food_camera_allowed(allowed: bool) -> None:
    st.session_state["food_camera_allowed"] = allowed


def render_safe_food(
    state: UserState,
    service: GeminiService,
    store: StateStorageBackend | None = None,
) -> None:
    """Render Figma-matched Food page: Generate 5 food + Camera/File Label/Menu Translator."""
    ctx = state.context
    prog = compute_food_progress(state)
    translation: FoodLabelTranslation | None = st.session_state.get("food_label_translation")
    has_dishes = bool(state.m3_dishes)

    if translation is not None:
        subtitle = "English translation"
    elif has_dishes:
        set_label = "set B" if st.session_state.get("food_variant", 0) % 2 == 1 else "set A"
        subtitle = f"Your 5 food · {ctx.current_city} ({set_label})"
    else:
        subtitle = "Nothing generated yet"

    render_hero_header(subtitle)
    render_xp_card("Food progress", xp=prog.xp, pct=prog.pct)

    if not render_context_confirmation_gate(state=state, store=store, key_prefix="food"):
        return

    # ── STATE A: ENGLISH LABEL / MENU TRANSLATION RESULT (Figma `tr` frame) ───────
    if translation is not None:
        summary_lines = translation.english_summary
        if translation.allergens:
            allergens_text = ", ".join(translation.allergens)
            if "allergen" not in summary_lines.lower():
                summary_lines = f"{summary_lines} Allergens: {allergens_text}."

        render_tint_card(translation.dish_or_product, summary_lines)
        if translation.ingredients:
            with st.expander("Detected ingredients", expanded=False):
                st.markdown(" · ".join(f"`{i}`" for i in translation.ingredients))

        st.caption("Check the original label for allergies.")

        if st.button(
            "Clear and scan again",
            type="secondary",
            key="food_clear_translation_btn",
            width="stretch",
        ):
            st.session_state["food_label_translation"] = None
            st.session_state["food_last_scan_sig"] = None
            st.session_state["food_camera_allowed"] = False
            st.rerun()
        return

    # ── STATE B: GENERATED 5 FOOD LIST (Figma `foodA` / `foodB` frames) ───────────
    if has_dishes:
        tab_discover, tab_favorites = st.tabs(
            [f"Discover ({len(state.m3_dishes)})", f"Favorites ({len(state.m3_favorites)})"]
        )
        with tab_discover:
            for dish in state.m3_dishes:
                _render_dish_card(dish, state=state, store=store, key_prefix="disc")
        with tab_favorites:
            if not state.m3_favorites:
                st.info("Tap ☆ on any dish to save favorites.")
            else:
                for fav_dish in state.m3_favorites:
                    _render_dish_card(fav_dish, state=state, store=store, key_prefix="fav")

        if st.button(
            "Regenerate",
            type="primary",
            key="food_regen_btn",
            width="stretch",
        ):
            _cached_cuisine_payload.clear()
            next_variant = int(st.session_state.get("food_variant", 0)) + 1
            st.session_state["food_variant"] = next_variant
            with st.status("Generating 5 food…", expanded=False) as status:
                resp, source = fetch_local_cuisine_with_fallback(
                    context=ctx,
                    loved_dishes=state.m3_loved_names,
                    disliked_dishes=state.m3_disliked_names,
                    service=service,
                    variant=next_variant,
                )
                state.m3_dishes = resp.dishes
                state.m3_tried_ids = []
                st.session_state["m3_source"] = source
                persist_if_tracked(state, store)
                status.update(label="Fresh 5 dishes ready", state="complete")
            st.rerun()

        if st.button(
            "Clear",
            type="secondary",
            key="food_clear_btn",
            width="stretch",
        ):
            state.m3_dishes = []
            state.m3_tried_ids = []
            st.session_state["m3_source"] = None
            persist_if_tracked(state, store)
            st.toast("Food list cleared.", icon=":material/restart_alt:")
            st.rerun()
        return

    # ── STATE C: INITIAL FOOD HUB (Figma `food` & `ffile` frames) ─────────────────
    if st.button(
        "Generate 5 food",
        type="primary",
        key="food_generate_btn",
        width="stretch",
    ):
        with st.status("Generating 5 food…", expanded=False) as status:
            resp, source = fetch_local_cuisine_with_fallback(
                context=ctx,
                loved_dishes=state.m3_loved_names,
                disliked_dishes=state.m3_disliked_names,
                service=service,
                variant=int(st.session_state.get("food_variant", 0)),
            )
            state.m3_dishes = resp.dishes
            st.session_state["m3_source"] = source
            persist_if_tracked(state, store)
            status.update(label="5 food dishes ready", state="complete")
        st.rerun()

    # Label / Menu Translator toggle (File upload default first; Camera second with explicit permission)
    st.session_state.setdefault("food_scan_mode", "file")
    st.session_state.setdefault("food_camera_allowed", False)
    scan_mode = st.session_state["food_scan_mode"]

    c1, c2 = st.columns(2, gap="small")
    with c1:
        st.button(
            "File upload",
            type="primary" if scan_mode == "file" else "secondary",
            key="food_scan_mode_file_btn",
            on_click=_set_food_scan_mode,
            args=("file",),
            width="stretch",
        )
    with c2:
        st.button(
            "Camera scanner",
            type="primary" if scan_mode == "camera" else "secondary",
            key="food_scan_mode_camera_btn",
            on_click=_set_food_scan_mode,
            args=("camera",),
            width="stretch",
        )

    if scan_mode == "file":
        render_scanner_viewfinder("Choose files", "PDF, TXT or images")
        label_file = st.file_uploader(
            "Upload label or menu",
            type=["pdf", "txt", "png", "jpg", "jpeg", "webp"],
            key="food_label_uploader",
            label_visibility="collapsed",
        )
        if label_file is not None:
            sig = f"ffile:{label_file.name}:{label_file.size}"
            if st.session_state.get("food_last_scan_sig") != sig:
                with st.status("Translating file…", expanded=False) as status:
                    try:
                        ext = extract_text_ram_only(label_file.getvalue(), label_file.name)
                        tr, _ = translate_food_label_with_fallback(ext.text, service)
                        st.session_state["food_label_translation"] = tr
                        st.session_state["food_last_scan_sig"] = sig
                        status.update(label="English translation ready", state="complete")
                    except Exception as exc:
                        log_error("food_file_ocr", exc)
                        st.error(f"Could not read file: {exc}")
                        return
                st.rerun()
    else:
        render_scanner_viewfinder("Scan with camera", "Translate a label or menu")
        if not st.session_state.get("food_camera_allowed", False):
            with st.container(border=True):
                st.markdown(":material/photo_camera: **Camera permission needed**")
                st.caption(
                    "Allow camera access to scan a food label or menu. Your photo stays in "
                    "temporary RAM only and is wiped right after translation."
                )
                st.button(
                    "Allow & open camera",
                    type="primary",
                    icon=":material/photo_camera:",
                    key="food_allow_camera_btn",
                    on_click=_set_food_camera_allowed,
                    args=(True,),
                    width="stretch",
                )
        else:
            label_photo = st.camera_input(
                "Translate a label or menu",
                key="food_camera_input",
                label_visibility="collapsed",
            )
            st.button(
                "Close camera",
                type="secondary",
                icon=":material/videocam_off:",
                key="food_close_camera_btn",
                on_click=_set_food_camera_allowed,
                args=(False,),
                width="stretch",
            )
            if label_photo is not None:
                sig = f"fcam:{label_photo.name}:{label_photo.size}"
                if st.session_state.get("food_last_scan_sig") != sig:
                    with st.status("Translating label…", expanded=False) as status:
                        try:
                            ext = extract_text_ram_only(label_photo.getvalue(), label_photo.name or "label.jpg")
                            tr, _ = translate_food_label_with_fallback(ext.text, service)
                            st.session_state["food_camera_allowed"] = False
                            st.session_state["food_label_translation"] = tr
                            st.session_state["food_last_scan_sig"] = sig
                            status.update(label="English translation ready", state="complete")
                        except Exception as exc:
                            log_error("food_camera_ocr", exc)
                            st.error(f"Could not read photo: {exc}")
                            return
                    st.rerun()

    if st.button(
        "Try sample label translation",
        type="secondary",
        key="food_sample_label_btn",
        width="stretch",
    ):
        st.session_state["food_label_translation"] = get_fallback_food_label_translation("")
        st.session_state["food_last_scan_sig"] = "__sample_label__"
        st.rerun()
