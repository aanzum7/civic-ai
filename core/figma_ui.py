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
    """Inject mobile-first Figma styling with zero sidebar, 5-pill top nav & exact cards."""
    dark = is_dark_theme()
    canvas_bg = "#0E1330" if dark else "#F4F5FF"
    card_bg = "#171E3E" if dark else "#FFFFFF"
    card_border = "#29325C" if dark else "#E2E5F6"
    tint_bg = "#1D244B" if dark else "#EEF0FF"
    input_bg = "#121836" if dark else "#F4F5FF"
    text_primary = "#F4F5FF" if dark else "#141B3C"
    text_secondary = "#CBD5E1" if dark else "#515A7A"
    disabled_bg = "#333D66" if dark else "#B9BEDA"
    disabled_text = "#E2E8F0" if dark else "#FFFFFF"
    card_shadow = "0 4px 18px rgba(0, 0, 0, 0.28)" if dark else "0 2px 10px rgba(20, 27, 60, 0.04)"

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
        /* Centered mobile phone column matching 390px Figma frames (Streamlit 1.57–1.69+) */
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
        /* White 22px bordered section cards (keyed + legacy fallback) */
        div[class*="st-key-white_card_"],
        div[data-testid="stVerticalBlockBorderWrapper"] {{
            background-color: {card_bg} !important;
            border: 1px solid {card_border} !important;
            border-radius: 22px !important;
            box-shadow: {card_shadow} !important;
        }}
        div[class*="st-key-white_card_"] {{
            padding: 16px 16px !important;
        }}
        /* Soft indigo #EEF0FF 16px inner cards (action items, dishes, cues, privacy items) */
        div[class*="st-key-tint_card_"] {{
            background-color: {tint_bg} !important;
            border: none !important;
            border-radius: 16px !important;
            padding: 14px 14px 12px 14px !important;
            margin-bottom: 4px !important;
            box-shadow: none !important;
        }}
        div[class*="st-key-tint_card_"] div[data-testid="stVerticalBlockBorderWrapper"] {{
            background-color: transparent !important;
            border: none !important;
            padding: 0 !important;
            box-shadow: none !important;
        }}
        /* Inputs & selectboxes: #F4F5FF fill, 1px #E2E5F6 border, 14px radius */
        div[data-baseweb="input"] > div,
        div[data-baseweb="base-input"],
        div[data-baseweb="textarea"] > div,
        div[data-baseweb="select"] > div {{
            background-color: {input_bg} !important;
            border: 1px solid {card_border} !important;
            border-radius: 14px !important;
            color: {text_primary} !important;
        }}
        div[data-baseweb="input"] input,
        div[data-baseweb="textarea"] textarea {{
            color: {text_primary} !important;
            font-size: 15px !important;
        }}
        /* Widget labels match Figma 13px #515A7A captions */
        label[data-testid="stWidgetLabel"] p {{
            font-size: 13px !important;
            font-weight: 400 !important;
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
            transition: opacity 0.16s ease, transform 0.12s ease;
        }}
        div.stButton > button[data-testid="stBaseButton-primary"] p,
        div.stButton > button[kind="primary"] p,
        div.stFormSubmitButton > button[data-testid="stBaseButton-primaryFormSubmit"] p,
        div[data-testid="stDownloadButton"] button p {{
            color: #FFFFFF !important;
            font-weight: 600 !important;
        }}
        div.stButton > button[data-testid="stBaseButton-primary"]:hover,
        div.stButton > button[kind="primary"]:hover,
        div.stFormSubmitButton > button[data-testid="stBaseButton-primaryFormSubmit"]:hover,
        div.stFormSubmitButton > button[kind="primary"]:hover,
        div[data-testid="stDownloadButton"] button:hover,
        div.stDownloadButton > button:hover {{
            opacity: 0.93 !important;
        }}
        /* Disabled primary CTA (#B9BEDA matching Figma `rev` locked button) */
        div.stButton > button[data-testid="stBaseButton-primary"]:disabled,
        div.stButton > button[kind="primary"]:disabled {{
            background: {disabled_bg} !important;
            color: {disabled_text} !important;
            opacity: 1 !important;
            cursor: not-allowed !important;
        }}
        div.stButton > button[data-testid="stBaseButton-primary"]:disabled p,
        div.stButton > button[kind="primary"]:disabled p {{
            color: {disabled_text} !important;
        }}
        /* Secondary pill CTA (#FFFFFF, 1px #E2E5F6, #141B3C) */
        div.stButton > button[data-testid="stBaseButton-secondary"],
        div.stButton > button[kind="secondary"] {{
            background: {card_bg} !important;
            color: {text_primary} !important;
            border: 1px solid {card_border} !important;
            border-radius: 99px !important;
            font-family: Inter, sans-serif !important;
            font-weight: 600 !important;
            font-size: 14px !important;
            padding: 0.60rem 0.75rem !important;
            min-height: 43px !important;
        }}
        div.stButton > button[data-testid="stBaseButton-secondary"] p,
        div.stButton > button[kind="secondary"] p {{
            color: {text_primary} !important;
            font-weight: 600 !important;
        }}
        div.stButton > button[data-testid="stBaseButton-secondary"]:hover,
        div.stButton > button[kind="secondary"]:hover {{
            border-color: #4F46E5 !important;
        }}
        /* Active dark-navy + neon-teal border pill (Top Nav active, Scanner active, Toggled item) */
        div[class*="st-key-navy_pill_"] button {{
            background: #141B3C !important;
            color: #FFFFFF !important;
            border: 1.5px solid #2EE6C5 !important;
            border-radius: 99px !important;
            font-family: Inter, sans-serif !important;
            font-weight: 600 !important;
            font-size: 14px !important;
            padding: 0.58rem 0.45rem !important;
            min-height: 43px !important;
        }}
        div[class*="st-key-navy_pill_"] button p {{
            color: #FFFFFF !important;
            font-weight: 600 !important;
        }}
        /* Top 5-pill nav row compact sizing so all 5 pills fit cleanly in 390–430px */
        div[class*="st-key-top_nav_wrap"] [data-testid="stHorizontalBlock"] {{
            gap: 0.35rem !important;
        }}
        div[class*="st-key-top_nav_wrap"] button {{
            font-size: 12.5px !important;
            padding: 0.48rem 0.15rem !important;
            min-height: 40px !important;
            white-space: nowrap !important;
        }}
        div[class*="st-key-top_nav_wrap"] button p {{
            font-size: 12.5px !important;
            white-space: nowrap !important;
        }}
        /* Destructive red CTA (#B91C1C matching Figma Privacy Delete buttons) */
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
        }}
        div[class*="st-key-danger_pill_"] button p {{
            color: #FFFFFF !important;
            font-weight: 600 !important;
        }}
        div[class*="st-key-danger_pill_"] button:hover {{
            background: #991B1B !important;
        }}
        /* Clean checkbox text alignment */
        div[data-testid="stCheckbox"] label p {{
            font-size: 15px !important;
            color: {text_primary} !important;
        }}
        /* Subtle expander styling inside cards */
        div[data-testid="stExpander"] {{
            border-radius: 14px !important;
            border: 1px solid {card_border} !important;
            background-color: {card_bg} !important;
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


def render_tint_card(title: str, body: str | None = None, title_size: int = 15) -> None:
    """Render Figma `#EEF0FF` soft-indigo card (16px radius) for static info / results."""
    dark = is_dark_theme()
    bg = "#1D244B" if dark else "#EEF0FF"
    title_color = "#F4F5FF" if dark else "#141B3C"
    body_color = "#CBD5E1" if dark else "#515A7A"

    safe_title = html.escape(title)
    if body is not None:
        safe_body = html.escape(body)
        inner = (
            f'<div style="font-family:Inter,sans-serif;font-weight:700;font-size:{title_size}px;'
            f'color:{title_color};line-height:1.3;margin-bottom:5px;">{safe_title}</div>'
            f'<div style="font-family:Inter,sans-serif;font-weight:400;font-size:13px;'
            f'color:{body_color};line-height:1.42;">{safe_body}</div>'
        )
    else:
        inner = (
            f'<div style="font-family:Inter,sans-serif;font-weight:400;font-size:15px;'
            f'color:{title_color};line-height:1.42;">{safe_title}</div>'
        )

    st.markdown(
        f"""
        <div style="
            background: {bg};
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
