"""Safe Food Advice — Exact Figma Flow (5 Dishes Card + Inline Label/Menu Scanner Card)."""

from __future__ import annotations

import html

import streamlit as st

from core.auth_storage import StateStorageBackend, persist_if_tracked
from core.error_logger import log_error
from core.fallback_data import get_fallback_cuisine, get_fallback_food_label_translation
from core.figma_ui import (
    is_dark_theme,
    render_card_heading,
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

MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB upload cap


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


def _format_dish_buy_line(dish: DishRecommendation) -> str:
    """Build concise Figma 'Origin + Buy' summary from origin_note and ingredient_details."""
    if dish.ingredient_details:
        top_items = [
            f"{item.name} ({item.local_name})"
            if item.local_name.lower() != item.name.lower()
            else item.name
            for item in dish.ingredient_details[:3]
        ]
        source_hint = dish.ingredient_details[0].source
        return f"{dish.origin_note} Buy: {', '.join(top_items)} ({source_hint})."
    return f"{dish.origin_note} Buy: {', '.join(dish.local_ingredients[:4])}."


def _render_dish_card(
    dish: DishRecommendation,
    state: UserState,
    store: StateStorageBackend | None,
    key_prefix: str,
) -> None:
    """Render exact Figma `#EEF0FF` dish card with Mark as tried & Add to favourites pills."""
    tried_set = set(state.m3_tried_ids)
    fav_names = {f.name for f in state.m3_favorites}
    is_tried = dish.id in tried_set
    is_fav = dish.name in fav_names

    dark = is_dark_theme()
    title_color = "#F4F5FF" if dark else "#141B3C"
    body_color = "#CBD5E1" if dark else "#515A7A"

    badges: list[str] = []
    if is_tried:
        badges.append(
            '<span style="display:inline-block;background:#0F766E;color:#FFFFFF;'
            'font-size:11px;font-weight:700;padding:2px 8px;border-radius:99px;'
            'margin-right:5px;">✓ Tried</span>'
        )
    if is_fav:
        badges.append(
            '<span style="display:inline-block;background:#4F46E5;color:#FFFFFF;'
            'font-size:11px;font-weight:700;padding:2px 8px;border-radius:99px;">★ Favourite</span>'
        )
    badges_html = (
        f'<div style="margin-bottom:6px;">{"".join(badges)}</div>' if badges else ""
    )

    if is_tried:
        card_key = f"tint_card_done_{key_prefix}_dish_{dish.id}"
    elif is_fav:
        card_key = f"tint_card_fav_{key_prefix}_dish_{dish.id}"
    else:
        card_key = f"tint_card_{key_prefix}_dish_{dish.id}"

    with st.container(key=card_key):
        st.markdown(
            f'{badges_html}'
            f'<div style="font-family:Inter,sans-serif;font-weight:700;font-size:15px;'
            f'color:{title_color};line-height:1.3;margin-bottom:4px;">'
            f'{html.escape(dish.name)} · {dish.prep_time_minutes} min</div>'
            f'<div style="font-family:Inter,sans-serif;font-weight:400;font-size:13px;'
            f'color:{body_color};line-height:1.42;margin-bottom:6px;">'
            f'{html.escape(_format_dish_buy_line(dish))}</div>',
            unsafe_allow_html=True,
        )

        if dish.ingredient_details or dish.smart_substitutions:
            with st.expander("Ingredients & smart swaps", expanded=False):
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
                if dish.smart_substitutions:
                    st.caption("Swaps: " + " · ".join(dish.smart_substitutions))

        # Full-width pill 1: Mark as tried <-> Tried · +15 XP
        if is_tried:
            with st.container(key=f"marked_done_pill_{key_prefix}_tried_{dish.id}"):
                if st.button(
                    "Tried · +15 XP",
                    icon=":material/check_circle:",
                    type="secondary",
                    key=f"{key_prefix}_tried_btn_{dish.id}",
                    width="stretch",
                ):
                    tried_set.discard(dish.id)
                    state.m3_tried_ids = sorted(tried_set)
                    persist_if_tracked(state, store)
                    st.rerun()
        else:
            if st.button(
                "Mark as tried",
                icon=":material/restaurant:",
                type="secondary",
                key=f"{key_prefix}_tried_btn_{dish.id}",
                width="stretch",
            ):
                tried_set.add(dish.id)
                state.m3_tried_ids = sorted(tried_set)
                persist_if_tracked(state, store)
                st.toast(f"Tried {dish.name}! +15 XP", icon=":material/restaurant:")
                st.rerun()

        # Full-width pill 2: Add to favourites <-> In favourites · +10 XP
        if is_fav:
            with st.container(key=f"marked_fav_pill_{key_prefix}_fav_{dish.id}"):
                if st.button(
                    "In favourites · +10 XP",
                    icon=":material/star:",
                    type="secondary",
                    key=f"{key_prefix}_fav_btn_{dish.id}",
                    width="stretch",
                ):
                    toggle_favorite_dish(state, dish)
                    persist_if_tracked(state, store)
                    st.rerun()
        else:
            if st.button(
                "Add to favourites",
                icon=":material/favorite_border:",
                type="secondary",
                key=f"{key_prefix}_fav_btn_{dish.id}",
                width="stretch",
            ):
                toggle_favorite_dish(state, dish)
                record_dish_feedback(state, dish.name, "love")
                persist_if_tracked(state, store)
                st.toast("Added to favourites (+10 XP)", icon=":material/star:")
                st.rerun()


def _set_food_scan_mode(mode: str) -> None:
    st.session_state["food_scan_mode"] = mode
    if mode != "camera":
        st.session_state["food_camera_allowed"] = False


def _set_food_camera_allowed(allowed: bool) -> None:
    st.session_state["food_camera_allowed"] = allowed


def _render_food_scanner_card(service: GeminiService) -> None:
    """Render exact Figma FoodScanner card (`Translate a food label or menu`)."""
    st.session_state.setdefault("food_scan_mode", "file")
    st.session_state.setdefault("food_camera_allowed", False)
    scan_mode = st.session_state["food_scan_mode"]
    translation: FoodLabelTranslation | None = st.session_state.get("food_label_translation")

    with st.container(border=True, key="white_card_food_scanner"):
        render_card_heading(
            "Translate a food label or menu",
            "The photo or PDF is sent to AI to translate. Scan food items only, not personal documents.",
        )

        c1, c2 = st.columns(2, gap="small", wrap=False)
        with c1:
            if scan_mode == "camera":
                with st.container(key="navy_pill_food_scan_cam"):
                    st.button(
                        "Camera scanner",
                        icon=":material/photo_camera:",
                        type="secondary",
                        key="food_scan_mode_camera_btn",
                        on_click=_set_food_scan_mode,
                        args=("camera",),
                        width="stretch",
                    )
            else:
                st.button(
                    "Camera scanner",
                    icon=":material/photo_camera:",
                    type="secondary",
                    key="food_scan_mode_camera_btn",
                    on_click=_set_food_scan_mode,
                    args=("camera",),
                    width="stretch",
                )
        with c2:
            if scan_mode == "file":
                with st.container(key="navy_pill_food_scan_file"):
                    st.button(
                        "File upload",
                        icon=":material/upload_file:",
                        type="secondary",
                        key="food_scan_mode_file_btn",
                        on_click=_set_food_scan_mode,
                        args=("file",),
                        width="stretch",
                    )
            else:
                st.button(
                    "File upload",
                    icon=":material/upload_file:",
                    type="secondary",
                    key="food_scan_mode_file_btn",
                    on_click=_set_food_scan_mode,
                    args=("file",),
                    width="stretch",
                )

        if scan_mode == "file":
            st.caption("Drag & drop a label/menu file below or click Browse (PDF, TXT, JPG, PNG, WEBP · max 10 MB).")
            label_file = st.file_uploader(
                "Drag and drop label or menu, or browse",
                type=["pdf", "txt", "png", "jpg", "jpeg", "webp"],
                key="food_label_uploader",
                label_visibility="collapsed",
            )
            if label_file is not None:
                if label_file.size > MAX_UPLOAD_BYTES:
                    render_tint_card("File is over 10 MB", "Choose a smaller file.")
                else:
                    sig = f"ffile:{label_file.name}:{label_file.size}"
                    if st.session_state.get("food_last_scan_sig") != sig:
                        with st.status("Reading and translating…", expanded=False) as status:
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
            if not st.session_state.get("food_camera_allowed", False):
                st.caption(
                    "Allow camera access to scan a food label or menu. Photos are processed "
                    "in temporary RAM only and wiped immediately."
                )
                st.button(
                    "Allow & open camera",
                    icon=":material/videocam:",
                    type="primary",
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
                    icon=":material/videocam_off:",
                    type="secondary",
                    key="food_close_camera_btn",
                    on_click=_set_food_camera_allowed,
                    args=(False,),
                    width="stretch",
                )
                if label_photo is not None:
                    sig = f"fcam:{label_photo.name}:{label_photo.size}"
                    if st.session_state.get("food_last_scan_sig") != sig:
                        with st.status("Reading and translating…", expanded=False) as status:
                            try:
                                ext = extract_text_ram_only(
                                    label_photo.getvalue(), label_photo.name or "label.jpg"
                                )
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

        # Translation result `#EEF0FF` box (always visible just like Figma FoodScanner)
        if translation is not None:
            summary_lines = translation.english_summary
            if translation.ingredients:
                summary_lines += f" Ingredients: {', '.join(translation.ingredients)}."
            if translation.allergens and "allergen" not in summary_lines.lower():
                summary_lines += f" Allergens: {', '.join(translation.allergens)}."
            render_tint_card(translation.dish_or_product, summary_lines)
        else:
            render_tint_card("The English translation appears here.")

        st.caption(
            "AI can misread. For allergies or halal, check the original label or ask staff."
        )

        if translation is None:
            if st.button(
                "Try sample label translation",
                icon=":material/translate:",
                type="secondary",
                key="food_sample_label_btn",
                width="stretch",
            ):
                st.session_state["food_label_translation"] = get_fallback_food_label_translation("")
                st.session_state["food_last_scan_sig"] = "__sample_label__"
                st.rerun()

        if st.button(
            "Clear translation",
            icon=":material/restart_alt:",
            type="secondary",
            key="food_clear_translation_btn",
            width="stretch",
        ):
            st.session_state["food_label_translation"] = None
            st.session_state["food_last_scan_sig"] = None
            st.session_state["food_camera_allowed"] = False
            st.rerun()


def render_safe_food(
    state: UserState,
    service: GeminiService,
    store: StateStorageBackend | None = None,
) -> None:
    """Render Figma-matched Food page: XP Card + Dishes Card + Always-Visible Scanner Card."""
    ctx = state.context
    prog = compute_food_progress(state)
    tried_count = prog.done
    fav_count = len(state.m3_favorites)
    xp_pct = int(round(min(prog.xp / 125.0, 1.0) * 100)) if prog.xp > 0 else 0

    render_xp_card(
        "Food progress",
        xp=prog.xp,
        pct=xp_pct,
        subtext=f"{tried_count} dishes tried, {fav_count} favourites",
    )

    # ── CARD 1: DISHES CARD (`No dishes yet` OR `Your 5 dishes`) ──────────────────
    with st.container(border=True, key="white_card_food_dishes"):
        if not state.m3_dishes:
            render_card_heading(
                "No dishes yet",
                "Only your cities and diet are sent to AI.",
            )
            if st.button(
                "Generate 5 dishes",
                icon=":material/auto_awesome:",
                type="primary",
                key="food_generate_btn",
                width="stretch",
            ):
                with st.status("Generating 5 dishes…", expanded=False) as status:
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
                    status.update(label="5 dishes ready", state="complete")
                st.rerun()
        else:
            src_prefix = (
                "Live AI list."
                if st.session_state.get("m3_source") == "live"
                else "Offline sample list."
            )
            render_card_heading(
                "Your 5 dishes",
                f"{src_prefix} Saved until you clear it or close the page.",
            )

            for dish in state.m3_dishes:
                _render_dish_card(dish, state=state, store=store, key_prefix="disc")

            if st.button(
                "Regenerate",
                icon=":material/refresh:",
                type="primary",
                key="food_regen_btn",
                width="stretch",
            ):
                _cached_cuisine_payload.clear()
                next_variant = int(st.session_state.get("food_variant", 0)) + 1
                st.session_state["food_variant"] = next_variant
                with st.status("Generating 5 dishes…", expanded=False) as status:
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
                "Refresh order",
                icon=":material/shuffle:",
                type="secondary",
                key="food_refresh_order_btn",
                width="stretch",
            ):
                if len(state.m3_dishes) > 1:
                    state.m3_dishes = state.m3_dishes[1:] + state.m3_dishes[:1]
                    persist_if_tracked(state, store)
                st.rerun()

            if st.button(
                "Clear saved dishes",
                icon=":material/delete_outline:",
                type="secondary",
                key="food_clear_btn",
                width="stretch",
            ):
                state.m3_dishes = []
                state.m3_tried_ids = []
                st.session_state["m3_source"] = None
                persist_if_tracked(state, store)
                st.toast("Saved dishes cleared.", icon=":material/restart_alt:")
                st.rerun()

        if state.m3_favorites:
            with st.expander(f"Saved favourites ({len(state.m3_favorites)})", expanded=False):
                for fav_dish in list(state.m3_favorites):
                    _render_dish_card(fav_dish, state=state, store=store, key_prefix="fav")

    # ── CARD 2: INLINE LABEL / MENU SCANNER (`FoodScanner`) ───────────────────────
    _render_food_scanner_card(service=service)
