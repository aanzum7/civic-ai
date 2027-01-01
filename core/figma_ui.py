"""Figma-matched UI primitives for CivicAssistant (Figma file `XLflu9521hR4E8F38LADbI`).

Exact visual tokens extracted from the CivicAssistant Figma design:
  - Canvas: `#F4F5FF` (Light) / `#0E1330` (Dark)
  - Gradient Hero & Primary Pill CTA: `linear-gradient(90deg, #4F46E5 0%, #0F766E 100%)`
  - Active Nav & Toggle Pills: `#141B3C` fill + `1.5px solid #2EE6C5` border + `#FFFFFF` text
  - Secondary Pills: `#FFFFFF` fill + `1px solid #E2E5F6` border + `#141B3C` text
  - Disabled Primary CTA: `#B9BEDA` fill + `#FFFFFF` text
  - Destructive Red CTA: `#B91C1C` fill + `#FFFFFF` text
  - White Section Cards: `#FFFFFF`, `1px solid #E2E5F6`, `22px` border-radius
  - Soft Indigo Inner Cards: `#EEF0FF`, `16px` border-radius
  - XP Progress Card: `#FFF0EA` with `#FF7A59 -> #FFB84D` gradient bar over `#E2E5F6` track
  - Scanner Viewfinder: `#0E1330` with `#2EE6C5` corner brackets & animated scan laser
  - Zero Sidebar: sidebar and collapsed sidebar control are hidden completely.
"""

from __future__ import annotations

import html

import streamlit as st

from core.models import SharedContext


def is_dark_theme() -> bool:
    """Return True when Streamlit is currently rendering in Dark mode."""
    try:
        return str(st.context.theme.type or "").lower() == "dark"
    except Exception:
        return False


def format_context_subtitle(ctx: SharedContext) -> str:
    """Format exact Figma header subtitle: 'Dhaka, Bangladesh to Hamburg, Non-Veg'."""
    origin_parts = [p for p in (ctx.origin_city.strip(), ctx.origin_country.strip()) if p]
    origin_str = ", ".join(origin_parts) if origin_parts else "Dhaka, Bangladesh"
    current_city = ctx.current_city.strip() or "Hamburg"
    return f"{origin_str} to {current_city}, {ctx.diet}"


def inject_figma_styles() -> None:
    """Inject interactive mobile-first Figma styling with hover, transitions & marked states."""
    dark = is_dark_theme()
    canvas_bg = "#0E1330" if dark else "#F4F5FF"
    card_bg = "#171E3E" if dark else "#FFFFFF"
    card_border = "#29325C" if dark else "#E2E5F6"
    tint_bg = "#1D244B" if dark else "#EEF0FF"
    tint_done_bg = "#13313B" if dark else "#E7F9F5"
    tint_done_border = "#2EE6C5" if dark else "#0F766E"
    tint_fav_bg = "#2A244A" if dark else "#F3EEFF"
    tint_fav_border = "#A78BFA" if dark else "#4F46E5"
    input_bg = "#121836" if dark else "#F4F5FF"
    dropzone_bg = "#151D40" if dark else "#F6F7FF"
    dropzone_hover_bg = "#1B2652" if dark else "#EAEFFF"
    text_primary = "#F4F5FF" if dark else "#141B3C"
    text_secondary = "#CBD5E1" if dark else "#515A7A"
    disabled_bg = "#333D66" if dark else "#B9BEDA"
    disabled_text = "#E2E8F0" if dark else "#FFFFFF"
    secondary_hover_bg = "#202A54" if dark else "#F5F7FF"
    card_shadow = "0 4px 18px rgba(0, 0, 0, 0.28)" if dark else "0 2px 10px rgba(20, 27, 60, 0.04)"
    card_hover_shadow = (
        "0 8px 24px rgba(0, 0, 0, 0.36)" if dark else "0 6px 18px rgba(79, 70, 229, 0.09)"
    )

    st.markdown(
        f"""
        <style>
        /* Hide sidebar completely — no sidebar in CivicAssistant Figma design */
        [data-testid="stSidebar"],
        [data-testid="stSidebarCollapsedControl"],
        [data-testid="stExpandSidebarButton"],
        [data-testid="collapsedControl"] {{
            display: none !important;
        }}
        header[data-testid="stHeader"] {{
            background: transparent !important;
        }}

        /* Subtle live loader pill when Streamlit is processing a tab/action */
        div[data-testid="stStatusWidget"] {{
            background: rgba(20, 27, 60, 0.92) !important;
            border: 1.5px solid #2EE6C5 !important;
            border-radius: 99px !important;
            padding: 4px 12px !important;
            box-shadow: 0 4px 14px rgba(46, 230, 197, 0.22) !important;
        }}
        div[data-testid="stStatusWidget"] * {{
            color: #FFFFFF !important;
        }}

        /* Smooth directional screen transitions & subtle animations */
        html,
        body,
        [data-testid="stAppViewContainer"] {{
            scrollbar-gutter: stable !important;
            overflow-x: hidden !important;
        }}
        @keyframes civicScreenEnterNext {{
            0%   {{ opacity: 0; transform: translate3d(16px, 2px, 0) scale(0.994); }}
            100% {{ opacity: 1; transform: translate3d(0, 0, 0) scale(1); }}
        }}
        @keyframes civicScreenEnterPrev {{
            0%   {{ opacity: 0; transform: translate3d(-16px, 2px, 0) scale(0.994); }}
            100% {{ opacity: 1; transform: translate3d(0, 0, 0) scale(1); }}
        }}
        div[class*="st-key-page_stage_next_"] {{
            animation: civicScreenEnterNext 0.28s cubic-bezier(0.22, 1, 0.36, 1) both;
            will-change: opacity, transform;
        }}
        div[class*="st-key-page_stage_prev_"] {{
            animation: civicScreenEnterPrev 0.28s cubic-bezier(0.22, 1, 0.36, 1) both;
            will-change: opacity, transform;
        }}
        /* Soften Streamlit stale-rerun fade so tab switches feel silky instead of flashing */
        [data-stale="true"] {{
            transition: opacity 0.16s ease !important;
            opacity: 0.72 !important;
        }}
        @keyframes civicFadeSlideIn {{
            0%   {{ opacity: 0; transform: translateY(6px); }}
            100% {{ opacity: 1; transform: translateY(0px); }}
        }}
        @keyframes civicPulseDot {{
            0%, 100% {{ opacity: 1; transform: scale(1); }}
            50%      {{ opacity: 0.55; transform: scale(0.82); }}
        }}
        @keyframes civicTabLoaderShimmer {{
            0%   {{ background-position: 0% 50%; }}
            50%  {{ background-position: 100% 50%; }}
            100% {{ background-position: 0% 50%; }}
        }}

        /* Centered mobile phone column matching 390–430px Figma frames (Streamlit 1.57–1.69+) */
        .stApp {{
            background-color: {canvas_bg} !important;
        }}
        section[data-testid="stMain"] .block-container,
        div[data-testid="stMainBlockContainer"],
        section.main .block-container {{
            max-width: 430px !important;
            padding-top: 2.5rem !important;
            padding-left: 0.75rem !important;
            padding-right: 0.75rem !important;
            padding-bottom: 2.5rem !important;
            margin-left: auto !important;
            margin-right: auto !important;
        }}

        /* White 22px bordered section cards */
        div[class*="st-key-white_card_"],
        div[data-testid="stVerticalBlockBorderWrapper"] {{
            background-color: {card_bg} !important;
            border: 1px solid {card_border} !important;
            border-radius: 22px !important;
            box-shadow: {card_shadow} !important;
            transition: border-color 0.18s ease, box-shadow 0.2s ease !important;
        }}
        div[class*="st-key-white_card_"] {{
            padding: 16px 16px !important;
        }}

        /* Soft indigo #EEF0FF 16px inner cards with gentle hover elevation */
        div[class*="st-key-tint_card_"] {{
            background-color: {tint_bg} !important;
            border: 1.5px solid transparent !important;
            border-radius: 16px !important;
            padding: 14px 14px 12px 14px !important;
            margin-bottom: 6px !important;
            box-shadow: none !important;
            transition: transform 0.16s ease, border-color 0.18s ease, background-color 0.2s ease, box-shadow 0.18s ease !important;
        }}
        div[class*="st-key-tint_card_"]:hover {{
            border-color: rgba(79, 70, 229, 0.32) !important;
            transform: translateY(-1px);
            box-shadow: {card_hover_shadow} !important;
        }}
        div[class*="st-key-tint_card_"] div[data-testid="stVerticalBlockBorderWrapper"] {{
            background-color: transparent !important;
            border: none !important;
            padding: 0 !important;
            box-shadow: none !important;
        }}

        /* Marked / completed inner cards (Tried dish, Learned cue, Done action step) */
        div[class*="st-key-tint_card_"][class*="_done_"] {{
            background-color: {tint_done_bg} !important;
            border: 1.5px solid {tint_done_border} !important;
        }}
        div[class*="st-key-tint_card_"][class*="_fav_"] {{
            background-color: {tint_fav_bg} !important;
            border: 1.5px solid {tint_fav_border} !important;
        }}

        /* Inputs & selectboxes: smooth focus ring */
        div[data-baseweb="input"] > div,
        div[data-baseweb="base-input"],
        div[data-baseweb="textarea"] > div,
        div[data-baseweb="select"] > div {{
            background-color: {input_bg} !important;
            border: 1px solid {card_border} !important;
            border-radius: 14px !important;
            color: {text_primary} !important;
            transition: border-color 0.16s ease, box-shadow 0.16s ease !important;
        }}
        div[data-baseweb="input"] > div:focus-within,
        div[data-baseweb="textarea"] > div:focus-within,
        div[data-baseweb="select"] > div:focus-within {{
            border-color: #4F46E5 !important;
            box-shadow: 0 0 0 3px rgba(79, 70, 229, 0.16) !important;
        }}
        div[data-baseweb="input"] input,
        div[data-baseweb="textarea"] textarea {{
            color: {text_primary} !important;
            font-size: 15px !important;
        }}

        /* Native Drag & Drop File Uploader styled as clean interactive dropzone */
        section[data-testid="stFileUploaderDropzone"],
        div[data-testid="stFileUploaderDropzone"] {{
            background-color: {dropzone_bg} !important;
            border: 2px dashed #4F46E5 !important;
            border-radius: 18px !important;
            padding: 20px 16px !important;
            transition: border-color 0.18s ease, background-color 0.18s ease, transform 0.16s ease, box-shadow 0.18s ease !important;
            cursor: pointer !important;
        }}
        section[data-testid="stFileUploaderDropzone"]:hover,
        div[data-testid="stFileUploaderDropzone"]:hover {{
            background-color: {dropzone_hover_bg} !important;
            border-color: #0F766E !important;
            box-shadow: 0 6px 18px rgba(15, 118, 110, 0.14) !important;
            transform: translateY(-1px);
        }}
        section[data-testid="stFileUploaderDropzone"] button,
        div[data-testid="stFileUploaderDropzone"] button {{
            background: linear-gradient(90deg, #4F46E5 0%, #0F766E 100%) !important;
            color: #FFFFFF !important;
            border: none !important;
            border-radius: 99px !important;
            font-weight: 600 !important;
            font-size: 13px !important;
            padding: 0.45rem 1rem !important;
            transition: transform 0.14s ease, box-shadow 0.16s ease, opacity 0.16s ease !important;
        }}
        section[data-testid="stFileUploaderDropzone"] button:hover,
        div[data-testid="stFileUploaderDropzone"] button:hover {{
            opacity: 0.94 !important;
            transform: translateY(-1px);
            box-shadow: 0 4px 12px rgba(79, 70, 229, 0.28) !important;
        }}

        /* Widget labels match Figma 13px #515A7A captions */
        label[data-testid="stWidgetLabel"] p {{
            font-size: 13px !important;
            font-weight: 500 !important;
            color: {text_secondary} !important;
        }}

        /* Primary gradient pill CTA (#4F46E5 -> #0F766E, 99px radius) */
        div.stButton > button[data-testid="stBaseButton-primary"],
        div.stButton > button[kind="primary"],
        div.stFormSubmitButton > button[data-testid="stBaseButton-primaryFormSubmit"],
        div.stFormSubmitButton > button[kind="primary"],
        div[data-testid="stDownloadButton"] button,
        div.stDownloadButton > button {{
            background: linear-gradient(90deg, #4F46E5 0%, #0F766E 100%) !important;
            color: #FFFFFF !important;
            border: none !important;
            border-radius: 99px !important;
            font-family: Inter, sans-serif !important;
            font-weight: 600 !important;
            font-size: 14px !important;
            padding: 0.62rem 0.75rem !important;
            min-height: 43px !important;
            box-shadow: 0 3px 10px rgba(79, 70, 229, 0.22) !important;
            transition: transform 0.15s cubic-bezier(0.22, 1, 0.36, 1), box-shadow 0.18s ease, filter 0.16s ease !important;
        }}
        div.stButton > button[data-testid="stBaseButton-primary"] p,
        div.stButton > button[kind="primary"] p,
        div.stFormSubmitButton > button[data-testid="stBaseButton-primaryFormSubmit"] p,
        div[data-testid="stDownloadButton"] button p,
        div.stButton > button[data-testid="stBaseButton-primary"] span[data-testid="stIconMaterial"],
        div.stButton > button[kind="primary"] span[data-testid="stIconMaterial"],
        div.stFormSubmitButton > button[data-testid="stBaseButton-primaryFormSubmit"] span[data-testid="stIconMaterial"],
        div[data-testid="stDownloadButton"] button span[data-testid="stIconMaterial"] {{
            color: #FFFFFF !important;
            font-weight: 600 !important;
        }}
        div.stButton > button[data-testid="stBaseButton-primary"]:hover,
        div.stButton > button[kind="primary"]:hover,
        div.stFormSubmitButton > button[data-testid="stBaseButton-primaryFormSubmit"]:hover,
        div.stFormSubmitButton > button[kind="primary"]:hover,
        div[data-testid="stDownloadButton"] button:hover,
        div.stDownloadButton > button:hover {{
            transform: translateY(-1.5px) !important;
            box-shadow: 0 7px 18px rgba(15, 118, 110, 0.32) !important;
            filter: brightness(1.05) !important;
        }}
        div.stButton > button[data-testid="stBaseButton-primary"]:active,
        div.stButton > button[kind="primary"]:active,
        div[data-testid="stDownloadButton"] button:active {{
            transform: translateY(0px) scale(0.98) !important;
        }}

        /* Disabled primary CTA (#B9BEDA matching Figma `rev` locked button) */
        div.stButton > button[data-testid="stBaseButton-primary"]:disabled,
        div.stButton > button[kind="primary"]:disabled {{
            background: {disabled_bg} !important;
            color: {disabled_text} !important;
            opacity: 1 !important;
            box-shadow: none !important;
            transform: none !important;
            filter: none !important;
            cursor: not-allowed !important;
        }}
        div.stButton > button[data-testid="stBaseButton-primary"]:disabled p,
        div.stButton > button[kind="primary"]:disabled p,
        div.stButton > button[data-testid="stBaseButton-primary"]:disabled span[data-testid="stIconMaterial"],
        div.stButton > button[kind="primary"]:disabled span[data-testid="stIconMaterial"] {{
            color: {disabled_text} !important;
        }}

        /* Secondary pill CTA (#FFFFFF, 1px #E2E5F6, #141B3C) */
        div.stButton > button[data-testid="stBaseButton-secondary"],
        div.stButton > button[kind="secondary"] {{
            background: {card_bg} !important;
            color: {text_primary} !important;
            border: 1.5px solid {card_border} !important;
            border-radius: 99px !important;
            font-family: Inter, sans-serif !important;
            font-weight: 600 !important;
            font-size: 14px !important;
            padding: 0.60rem 0.75rem !important;
            min-height: 43px !important;
            transition: transform 0.15s cubic-bezier(0.22, 1, 0.36, 1), border-color 0.16s ease, background-color 0.16s ease, box-shadow 0.18s ease !important;
        }}
        div.stButton > button[data-testid="stBaseButton-secondary"] p,
        div.stButton > button[kind="secondary"] p {{
            color: {text_primary} !important;
            font-weight: 600 !important;
        }}
        div.stButton > button[data-testid="stBaseButton-secondary"] span[data-testid="stIconMaterial"],
        div.stButton > button[kind="secondary"] span[data-testid="stIconMaterial"] {{
            color: {text_secondary} !important;
            font-size: 18px !important;
            transition: color 0.16s ease !important;
        }}
        div.stButton > button[data-testid="stBaseButton-secondary"]:hover span[data-testid="stIconMaterial"],
        div.stButton > button[kind="secondary"]:hover span[data-testid="stIconMaterial"] {{
            color: #4F46E5 !important;
        }}
        div.stButton > button[data-testid="stBaseButton-secondary"]:hover,
        div.stButton > button[kind="secondary"]:hover {{
            background: {secondary_hover_bg} !important;
            border-color: #4F46E5 !important;
            transform: translateY(-1.5px) !important;
            box-shadow: 0 4px 12px rgba(79, 70, 229, 0.14) !important;
        }}
        div.stButton > button[data-testid="stBaseButton-secondary"]:active,
        div.stButton > button[kind="secondary"]:active {{
            transform: translateY(0px) scale(0.98) !important;
        }}

        /* HIGH-SPECIFICITY Active dark-navy + neon-teal border pill (Active Top Nav, Active Mode Toggle) */
        div[class*="st-key-navy_pill_"] div.stButton > button[data-testid="stBaseButton-secondary"],
        div[class*="st-key-navy_pill_"] div[data-testid="stButton"] > button[data-testid="stBaseButton-secondary"],
        div[class*="st-key-navy_pill_"] button[data-testid="stBaseButton-secondary"],
        div[class*="st-key-navy_pill_"] div.stButton > button[kind="secondary"],
        div[class*="st-key-navy_pill_"] button {{
            background: #141B3C !important;
            color: #FFFFFF !important;
            border: 2px solid #2EE6C5 !important;
            border-radius: 99px !important;
            font-family: Inter, sans-serif !important;
            font-weight: 700 !important;
            font-size: 14px !important;
            padding: 0.56rem 0.45rem !important;
            min-height: 43px !important;
            box-shadow: 0 4px 14px rgba(46, 230, 197, 0.28) !important;
            transition: transform 0.15s ease, box-shadow 0.18s ease, background-color 0.16s ease !important;
        }}
        div[class*="st-key-navy_pill_"] button p,
        div[class*="st-key-navy_pill_"] button span[data-testid="stIconMaterial"] {{
            color: #FFFFFF !important;
            font-weight: 700 !important;
        }}
        div[class*="st-key-navy_pill_"] button:hover span[data-testid="stIconMaterial"] {{
            color: #2EE6C5 !important;
        }}
        div[class*="st-key-navy_pill_"] button:hover {{
            background: #1D2754 !important;
            border-color: #2EE6C5 !important;
            transform: translateY(-1.5px) !important;
            box-shadow: 0 6px 18px rgba(46, 230, 197, 0.42) !important;
        }}

        /* HIGH-SPECIFICITY Marked Tried / Learned Pill (Emerald-Teal Selected State) */
        div[class*="st-key-marked_done_pill_"] div.stButton > button[data-testid="stBaseButton-secondary"],
        div[class*="st-key-marked_done_pill_"] div[data-testid="stButton"] > button[data-testid="stBaseButton-secondary"],
        div[class*="st-key-marked_done_pill_"] button[data-testid="stBaseButton-secondary"],
        div[class*="st-key-marked_done_pill_"] div.stButton > button[kind="secondary"],
        div[class*="st-key-marked_done_pill_"] button {{
            background: linear-gradient(90deg, #0F766E 0%, #0D9488 100%) !important;
            color: #FFFFFF !important;
            border: 2px solid #2EE6C5 !important;
            border-radius: 99px !important;
            font-weight: 700 !important;
            box-shadow: 0 4px 14px rgba(15, 118, 110, 0.30) !important;
        }}
        div[class*="st-key-marked_done_pill_"] button p,
        div[class*="st-key-marked_done_pill_"] button span[data-testid="stIconMaterial"] {{
            color: #FFFFFF !important;
            font-weight: 700 !important;
        }}
        div[class*="st-key-marked_done_pill_"] button:hover {{
            filter: brightness(1.06) !important;
            transform: translateY(-1.5px) !important;
            box-shadow: 0 6px 18px rgba(15, 118, 110, 0.42) !important;
        }}

        /* HIGH-SPECIFICITY Marked Favourite Pill (Indigo-Violet Selected State) */
        div[class*="st-key-marked_fav_pill_"] div.stButton > button[data-testid="stBaseButton-secondary"],
        div[class*="st-key-marked_fav_pill_"] div[data-testid="stButton"] > button[data-testid="stBaseButton-secondary"],
        div[class*="st-key-marked_fav_pill_"] button[data-testid="stBaseButton-secondary"],
        div[class*="st-key-marked_fav_pill_"] div.stButton > button[kind="secondary"],
        div[class*="st-key-marked_fav_pill_"] button {{
            background: linear-gradient(90deg, #4F46E5 0%, #6366F1 100%) !important;
            color: #FFFFFF !important;
            border: 2px solid #C4B5FD !important;
            border-radius: 99px !important;
            font-weight: 700 !important;
            box-shadow: 0 4px 14px rgba(79, 70, 229, 0.32) !important;
        }}
        div[class*="st-key-marked_fav_pill_"] button p,
        div[class*="st-key-marked_fav_pill_"] button span[data-testid="stIconMaterial"] {{
            color: #FFFFFF !important;
            font-weight: 700 !important;
        }}
        div[class*="st-key-marked_fav_pill_"] button:hover {{
            filter: brightness(1.06) !important;
            transform: translateY(-1.5px) !important;
            box-shadow: 0 6px 18px rgba(79, 70, 229, 0.44) !important;
        }}

        /* Native-app 5-tab icon + mini-label dock (equal 5-column grid, zero clipping on 360px+) */
        div[class*="st-key-top_nav_dock"] {{
            display: grid !important;
            grid-template-columns: repeat(5, minmax(0, 1fr)) !important;
            gap: 4px !important;
            width: 100% !important;
            background: {card_bg} !important;
            border: 1px solid {card_border} !important;
            border-radius: 20px !important;
            padding: 5px !important;
            margin: 0 0 12px 0 !important;
            box-shadow: {card_shadow} !important;
            position: sticky !important;
            top: 0.45rem !important;
            z-index: 40 !important;
        }}
        div[class*="st-key-top_nav_dock"] > div {{
            width: 100% !important;
            min-width: 0 !important;
        }}
        div[class*="st-key-top_nav_dock"] div.stButton {{
            width: 100% !important;
        }}
        div[class*="st-key-top_nav_dock"] div.stButton > button[data-testid="stBaseButton-secondary"],
        div[class*="st-key-top_nav_dock"] div[data-testid="stButton"] > button[data-testid="stBaseButton-secondary"],
        div[class*="st-key-top_nav_dock"] div.stButton > button {{
            box-sizing: border-box !important;
            width: 100% !important;
            min-width: 0 !important;
            height: 54px !important;
            min-height: 54px !important;
            padding: 6px 2px !important;
            border-radius: 15px !important;
            border: 1.5px solid transparent !important;
            background: transparent !important;
            box-shadow: none !important;
            display: flex !important;
            flex-direction: column !important;
            align-items: center !important;
            justify-content: center !important;
            gap: 3px !important;
            transition: background-color 0.18s ease, border-color 0.18s ease, box-shadow 0.18s ease, transform 0.14s cubic-bezier(0.22, 1, 0.36, 1) !important;
        }}
        div[class*="st-key-top_nav_dock"] div.stButton > button:hover {{
            background: {secondary_hover_bg} !important;
            border-color: rgba(79, 70, 229, 0.35) !important;
            transform: translateY(-1px) !important;
            box-shadow: 0 3px 10px rgba(79, 70, 229, 0.12) !important;
        }}
        div[class*="st-key-top_nav_dock"] div.stButton > button:active {{
            transform: scale(0.96) !important;
        }}
        div[class*="st-key-top_nav_dock"] div.stButton > button > div,
        div[class*="st-key-top_nav_dock"] div.stButton > button [data-has-shortcut] {{
            display: flex !important;
            flex-direction: column !important;
            align-items: center !important;
            justify-content: center !important;
            gap: 2px !important;
            width: 100% !important;
        }}
        div[class*="st-key-top_nav_dock"] div.stButton > button span[data-testid="stIconMaterial"] {{
            font-size: 20px !important;
            line-height: 1 !important;
            margin: 0 !important;
            color: {text_secondary} !important;
            transition: color 0.18s ease, transform 0.18s ease !important;
        }}
        div[class*="st-key-top_nav_dock"] div.stButton > button:hover span[data-testid="stIconMaterial"] {{
            color: #4F46E5 !important;
        }}
        div[class*="st-key-top_nav_dock"] div.stButton > button p {{
            font-size: 11px !important;
            font-weight: 600 !important;
            line-height: 1.1 !important;
            margin: 0 !important;
            white-space: nowrap !important;
            letter-spacing: -0.01em !important;
            color: {text_secondary} !important;
        }}
        /* Active tab inside 5-tab icon dock: dark navy + neon-teal border & glowing teal icon */
        div[class*="st-key-top_nav_dock"] div[class*="st-key-navy_pill_"] div.stButton > button[data-testid="stBaseButton-secondary"],
        div[class*="st-key-top_nav_dock"] div[class*="st-key-navy_pill_"] div[data-testid="stButton"] > button[data-testid="stBaseButton-secondary"],
        div[class*="st-key-top_nav_dock"] div[class*="st-key-navy_pill_"] button {{
            background: #141B3C !important;
            border: 1.5px solid #2EE6C5 !important;
            border-radius: 15px !important;
            box-shadow: 0 4px 14px rgba(46, 230, 197, 0.28) !important;
        }}
        div[class*="st-key-top_nav_dock"] div[class*="st-key-navy_pill_"] button span[data-testid="stIconMaterial"] {{
            color: #2EE6C5 !important;
            transform: scale(1.06) !important;
        }}
        div[class*="st-key-top_nav_dock"] div[class*="st-key-navy_pill_"] button p {{
            color: #FFFFFF !important;
            font-weight: 700 !important;
        }}
        div[class*="st-key-top_nav_dock"] div[class*="st-key-navy_pill_"] button:hover {{
            background: #1B244E !important;
            border-color: #2EE6C5 !important;
            box-shadow: 0 5px 16px rgba(46, 230, 197, 0.40) !important;
        }}

        /* HIGH-SPECIFICITY Destructive red CTA (#B91C1C matching Figma Privacy Delete buttons) */
        div[class*="st-key-danger_pill_"] div.stButton > button[data-testid="stBaseButton-secondary"],
        div[class*="st-key-danger_pill_"] div[data-testid="stButton"] > button[data-testid="stBaseButton-secondary"],
        div[class*="st-key-danger_pill_"] button[data-testid="stBaseButton-secondary"],
        div[class*="st-key-danger_pill_"] div.stButton > button[kind="secondary"],
        div[class*="st-key-danger_pill_"] button {{
            background: #B91C1C !important;
            color: #FFFFFF !important;
            border: none !important;
            border-radius: 99px !important;
            font-family: Inter, sans-serif !important;
            font-weight: 600 !important;
            font-size: 14px !important;
            padding: 0.62rem 0.75rem !important;
            min-height: 43px !important;
            box-shadow: 0 3px 10px rgba(185, 28, 28, 0.24) !important;
        }}
        div[class*="st-key-danger_pill_"] button p,
        div[class*="st-key-danger_pill_"] button span[data-testid="stIconMaterial"] {{
            color: #FFFFFF !important;
            font-weight: 600 !important;
        }}
        div[class*="st-key-danger_pill_"] button:hover {{
            background: #991B1B !important;
            transform: translateY(-1.5px) !important;
            box-shadow: 0 6px 16px rgba(185, 28, 28, 0.36) !important;
        }}

        /* Clean checkbox text alignment & smooth hover */
        div[data-testid="stCheckbox"] label {{
            transition: opacity 0.14s ease !important;
            cursor: pointer !important;
        }}
        div[data-testid="stCheckbox"] label p {{
            font-size: 15px !important;
            color: {text_primary} !important;
        }}

        /* Subtle expander styling inside cards */
        div[data-testid="stExpander"] {{
            border-radius: 14px !important;
            border: 1px solid {card_border} !important;
            background-color: {card_bg} !important;
            transition: border-color 0.16s ease !important;
        }}
        div[data-testid="stExpander"]:hover {{
            border-color: rgba(79, 70, 229, 0.38) !important;
        }}

        @keyframes civicScanSweep {{
            0%   {{ transform: translateY(0px); opacity: 0.95; }}
            50%  {{ transform: translateY(102px); opacity: 0.55; }}
            100% {{ transform: translateY(0px); opacity: 0.95; }}
        }}
        .civic-scan-line {{
            animation: civicScanSweep 2.6s ease-in-out infinite;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_hero_header(subtitle: str) -> None:
    """Render exact Figma rounded-bottom gradient header (`CivicAssistant` + live context)."""
    safe_sub = html.escape(subtitle)
    st.markdown(
        f"""
        <div style="
            background: linear-gradient(90deg, #4F46E5 0%, #0F766E 100%);
            border-radius: 24px;
            padding: 20px 20px 20px 20px;
            margin: 0 0 12px 0;
        ">
            <div style="
                font-family: Inter, sans-serif;
                font-weight: 700;
                font-size: 28px;
                line-height: 1.2;
                color: #FFFFFF;
                margin-bottom: 3px;
            ">CivicAssistant</div>
            <div style="
                font-family: Inter, sans-serif;
                font-weight: 400;
                font-size: 15px;
                line-height: 1.3;
                color: #FFFFFF;
                opacity: 0.95;
            ">{safe_sub}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_card_heading(title: str, subtitle: str | None = None) -> None:
    """Render exact Figma 18px Bold card heading and optional 13px `#515A7A` subtitle."""
    dark = is_dark_theme()
    title_color = "#F4F5FF" if dark else "#141B3C"
    sub_color = "#CBD5E1" if dark else "#515A7A"
    sub_html = (
        f'<div style="font-family:Inter,sans-serif;font-weight:400;font-size:13px;'
        f'color:{sub_color};line-height:1.4;margin-top:4px;">{html.escape(subtitle)}</div>'
        if subtitle
        else ""
    )
    st.markdown(
        f"""
        <div style="margin-bottom: 4px;">
            <div style="
                font-family: Inter, sans-serif;
                font-weight: 700;
                font-size: 18px;
                line-height: 1.25;
                color: {title_color};
            ">{html.escape(title)}</div>
            {sub_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_xp_card(label: str, xp: int, pct: int, subtext: str | None = None) -> None:
    """Render exact Figma warm-peach `#FFF0EA` XP card with `#FF7A59 -> #FFB84D` progress bar."""
    clamped = max(0, min(100, int(pct)))
    dark = is_dark_theme()
    bg = "#2A1F2D" if dark else "#FFF0EA"
    title_color = "#F4F5FF" if dark else "#141B3C"
    track_bg = "#353D66" if dark else "#E2E5F6"
    sub_color = "#CBD5E1" if dark else "#515A7A"

    safe_label = html.escape(label)
    sub_html = (
        f'<div style="font-family:Inter,sans-serif;font-weight:400;font-size:13px;'
        f'color:{sub_color};margin-top:8px;">{html.escape(subtext)}</div>'
        if subtext
        else ""
    )
    fill_html = (
        f'<div style="background:linear-gradient(90deg, #FF7A59 0%, #FFB84D 100%);'
        f'height:12px;width:{clamped}%;border-radius:6px;transition:width 0.25s ease;"></div>'
        if clamped > 0
        else ""
    )
    st.markdown(
        f"""
        <div style="
            background: {bg};
            border-radius: 22px;
            padding: 18px;
            margin-bottom: 12px;
        ">
            <div style="
                font-family: Inter, sans-serif;
                font-weight: 700;
                font-size: 18px;
                line-height: 1.25;
                color: {title_color};
                margin-bottom: 8px;
            ">{safe_label}: {xp} XP</div>
            <div style="
                background: {track_bg};
                height: 12px;
                border-radius: 6px;
                overflow: hidden;
                width: 100%;
            ">
                {fill_html}
            </div>
            {sub_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_tint_card(
    title: str,
    body: str | None = None,
    title_size: int = 15,
    badge: str | None = None,
    badge_tone: str = "covered",
) -> None:
    """Render Figma `#EEF0FF` soft-indigo card (16px radius) with optional status badge."""
    dark = is_dark_theme()
    if badge_tone == "future":
        bg = "#251E3F" if dark else "#F6F2FF"
        border_css = "border: 1px dashed rgba(139, 92, 246, 0.45);"
        badge_bg = "#6D28D9" if dark else "#EDE9FE"
        badge_fg = "#F5F3FF" if dark else "#5B21B6"
    else:
        bg = "#1D244B" if dark else "#EEF0FF"
        border_css = "border: 1px solid transparent;"
        badge_bg = "#0F766E" if dark else "#CCFBF1"
        badge_fg = "#FFFFFF" if dark else "#0F766E"

    title_color = "#F4F5FF" if dark else "#141B3C"
    body_color = "#CBD5E1" if dark else "#515A7A"

    badge_html = (
        f'<div style="margin-bottom:6px;">'
        f'<span style="display:inline-block;background:{badge_bg};color:{badge_fg};'
        f'font-family:Inter,sans-serif;font-size:11px;font-weight:700;'
        f'padding:2px 9px;border-radius:99px;letter-spacing:0.01em;">'
        f'{html.escape(badge)}</span></div>'
        if badge
        else ""
    )

    safe_title = html.escape(title)
    if body is not None:
        safe_body = html.escape(body)
        inner = (
            f'{badge_html}'
            f'<div style="font-family:Inter,sans-serif;font-weight:700;font-size:{title_size}px;'
            f'color:{title_color};line-height:1.3;margin-bottom:5px;">{safe_title}</div>'
            f'<div style="font-family:Inter,sans-serif;font-weight:400;font-size:13px;'
            f'color:{body_color};line-height:1.45;">{safe_body}</div>'
        )
    else:
        inner = (
            f'{badge_html}'
            f'<div style="font-family:Inter,sans-serif;font-weight:400;font-size:15px;'
            f'color:{title_color};line-height:1.42;">{safe_title}</div>'
        )

    st.markdown(
        f"""
        <div style="
            background: {bg};
            {border_css}
            border-radius: 16px;
            padding: 13px 14px;
            margin-bottom: 8px;
        ">{inner}</div>
        """,
        unsafe_allow_html=True,
    )


def render_gdpr_pill_card(message: str) -> None:
    """Render subtle rounded GDPR note card."""
    dark = is_dark_theme()
    bg = "#171E3E" if dark else "#FFFFFF"
    border = "#29325C" if dark else "#E2E5F6"
    text_color = "#CBD5E1" if dark else "#515A7A"

    st.markdown(
        f"""
        <div style="
            background: {bg};
            border: 1px solid {border};
            border-radius: 20px;
            padding: 12px 14px;
            margin-top: 6px;
            margin-bottom: 8px;
            font-size: 12.5px;
            color: {text_color};
        ">{html.escape(message)}</div>
        """,
        unsafe_allow_html=True,
    )


def render_scanner_viewfinder(title: str, subtitle: str) -> None:
    """Render exact Figma `#0E1330` dark scanner viewfinder (`160px`, `#2EE6C5` brackets & laser)."""
    safe_title = html.escape(title)
    safe_sub = html.escape(subtitle)
    st.markdown(
        f"""
        <div style="
            position: relative;
            background: #0E1330;
            border-radius: 22px;
            height: 160px;
            margin: 4px 0 8px 0;
            overflow: hidden;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            text-align: center;
            padding: 18px;
        ">
            <div style="position:absolute;top:14px;left:14px;width:30px;height:4px;background:#2EE6C5;"></div>
            <div style="position:absolute;top:14px;left:14px;width:4px;height:30px;background:#2EE6C5;"></div>
            <div style="position:absolute;top:14px;right:14px;width:30px;height:4px;background:#2EE6C5;"></div>
            <div style="position:absolute;top:14px;right:14px;width:4px;height:30px;background:#2EE6C5;"></div>
            <div style="position:absolute;bottom:14px;left:14px;width:30px;height:4px;background:#2EE6C5;"></div>
            <div style="position:absolute;bottom:14px;left:14px;width:4px;height:30px;background:#2EE6C5;"></div>
            <div style="position:absolute;bottom:14px;right:14px;width:30px;height:4px;background:#2EE6C5;"></div>
            <div style="position:absolute;bottom:14px;right:14px;width:4px;height:30px;background:#2EE6C5;"></div>
            <div class="civic-scan-line" style="
                position:absolute;top:28px;left:24px;right:24px;height:2px;background:#2EE6C5;
                box-shadow: 0 0 8px #2EE6C5;
            "></div>
            <div style="
                font-family: Inter, sans-serif;
                font-weight: 700;
                font-size: 15px;
                color: #FFFFFF;
                margin-bottom: 4px;
                position: relative;
                z-index: 2;
            ">{safe_title}</div>
            <div style="
                font-family: Inter, sans-serif;
                font-weight: 400;
                font-size: 13px;
                color: #B9C0E8;
                position: relative;
                z-index: 2;
            ">{safe_sub}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
