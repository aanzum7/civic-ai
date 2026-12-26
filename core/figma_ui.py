"""Figma-matched UI primitives for CivicAssistant Clickable MVP.

Visual tokens directly extracted from Figma file `6W4g3gwBOYZSl8Sbi93Lzs`:
  - Gradient Hero & Primary Pill CTA: linear-gradient(90deg, #4F46E5 0%, #0F766E 100%)
  - Canvas: #F4F5FF (Light) / #0E1330 (Dark)
  - Cards: #FFFFFF with 1px solid #E2E5F6, 20px border-radius
  - XP Progress Card: #FFF0EA with #FF7A59 coral progress fill
  - PII / Translation Pill Cards: #EEF0FF with 1px solid #E2E5F6, 20px radius
  - Camera / File Scanner Viewfinder: #0E1330 with neon-teal #2EE6C5 corner brackets & scan line
"""

from __future__ import annotations

import html

import streamlit as st


def is_dark_theme() -> bool:
    """Return True when Streamlit is currently rendering in Dark mode."""
    try:
        return str(st.context.theme.type or "").lower() == "dark"
    except Exception:
        return False


def inject_figma_styles() -> None:
    """Inject focused, mobile-first Figma styling for cards, gradient pill buttons, and layout."""
    dark = is_dark_theme()
    card_bg = "#171E3E" if dark else "#FFFFFF"
    card_border = "#29325C" if dark else "#E2E5F6"
    text_primary = "#F4F5FF" if dark else "#141B3C"
    disabled_bg = "#252E54" if dark else "#E2E5F6"
    disabled_text = "#94A3B8" if dark else "#141B3C"

    st.markdown(
        f"""
        <style>
        /* Mobile-first phone-column rhythm matching 390px-460px Figma frames */
        section.main .block-container {{
            max-width: 470px;
            padding-top: 0.5rem;
            padding-bottom: 1.5rem;
        }}
        /* Gradient primary pill buttons (#4F46E5 -> #0F766E, 30px radius) */
        div.stButton > button[kind="primary"],
        div.stFormSubmitButton > button[kind="primary"],
        div.stDownloadButton > button {{
            background: linear-gradient(90deg, #4F46E5 0%, #0F766E 100%) !important;
            color: #FFFFFF !important;
            border: none !important;
            border-radius: 30px !important;
            font-weight: 600 !important;
            padding-top: 0.58rem !important;
            padding-bottom: 0.58rem !important;
            transition: opacity 0.16s ease, transform 0.12s ease;
        }}
        div.stButton > button[kind="primary"]:hover,
        div.stFormSubmitButton > button[kind="primary"]:hover {{
            opacity: 0.94;
        }}
        div.stButton > button[kind="primary"]:disabled {{
            background: {disabled_bg} !important;
            color: {disabled_text} !important;
            opacity: 0.85 !important;
        }}
        /* Clean Figma secondary pill buttons */
        div.stButton > button[kind="secondary"] {{
            background: {card_bg} !important;
            color: {text_primary} !important;
            border: 1px solid {card_border} !important;
            border-radius: 30px !important;
            font-weight: 600 !important;
            padding-top: 0.55rem !important;
            padding-bottom: 0.55rem !important;
        }}
        /* Rounded 20px bordered containers */
        div[data-testid="stVerticalBlockBorderWrapper"] {{
            border-radius: 20px !important;
        }}
        @keyframes civicScanSweep {{
            0%   {{ transform: translateY(0px); opacity: 0.95; }}
            50%  {{ transform: translateY(84px); opacity: 0.55; }}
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
    """Render exact Figma rounded-bottom gradient header (`CivicAssistant` + page subtitle)."""
    safe_sub = html.escape(subtitle)
    st.markdown(
        f"""
        <div style="
            background: linear-gradient(90deg, #4F46E5 0%, #0F766E 100%);
            border-radius: 0 0 28px 28px;
            padding: 18px 20px 18px 20px;
            margin: -8px 0 12px 0;
        ">
            <div style="
                font-family: Inter, sans-serif;
                font-weight: 800;
                font-size: 24px;
                line-height: 1.2;
                color: #FFFFFF;
                margin-bottom: 3px;
            ">CivicAssistant</div>
            <div style="
                font-family: Inter, sans-serif;
                font-weight: 400;
                font-size: 12.5px;
                color: #E0E3FF;
            ">{safe_sub}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_xp_card(label: str, xp: int, pct: int, nudge: str | None = None) -> None:
    """Render exact Figma warm-peach XP card (`#FFF0EA`) with `#FF7A59` progress bar."""
    clamped = max(0, min(100, int(pct)))
    dark = is_dark_theme()
    bg = "#2A1F2D" if dark else "#FFF0EA"
    border = "#3F2D42" if dark else "#E2E5F6"
    title_color = "#F4F5FF" if dark else "#141B3C"
    track_bg = "#353D66" if dark else "#E2E5F6"
    sub_color = "#CBD5E1" if dark else "#515A7A"

    safe_label = html.escape(label)
    nudge_html = (
        f'<div style="font-size:11.5px;color:{sub_color};margin-top:5px;">{html.escape(nudge)}</div>'
        if nudge
        else ""
    )
    st.markdown(
        f"""
        <div style="
            background: {bg};
            border: 1px solid {border};
            border-radius: 20px;
            padding: 12px 14px;
            margin-bottom: 10px;
        ">
            <div style="
                font-family: Inter, sans-serif;
                font-weight: 700;
                font-size: 15px;
                color: {title_color};
                margin-bottom: 7px;
            ">{safe_label}: {xp} XP</div>
            <div style="
                background: {track_bg};
                height: 10px;
                border-radius: 5px;
                overflow: hidden;
                width: 100%;
            ">
                <div style="
                    background: #FF7A59;
                    height: 10px;
                    width: {clamped}%;
                    border-radius: 5px;
                    transition: width 0.25s ease;
                "></div>
            </div>
            {nudge_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_tint_card(title: str, body: str | None = None) -> None:
    """Render Figma `#EEF0FF` soft-indigo card used for masked PII items & translation results."""
    dark = is_dark_theme()
    bg = "#1D244B" if dark else "#EEF0FF"
    border = "#313B70" if dark else "#E2E5F6"
    text_color = "#F4F5FF" if dark else "#141B3C"

    safe_title = html.escape(title)
    if body:
        safe_body = html.escape(body)
        inner = (
            f'<div style="font-weight:700;font-size:15px;color:{text_color};margin-bottom:4px;">'
            f"{safe_title}</div>"
            f'<div style="font-weight:400;font-size:13px;color:{text_color};line-height:1.4;">'
            f"{safe_body}</div>"
        )
    else:
        inner = (
            f'<div style="font-weight:500;font-size:12.5px;color:{text_color};line-height:1.38;">'
            f"{safe_title}</div>"
        )

    st.markdown(
        f"""
        <div style="
            background: {bg};
            border: 1px solid {border};
            border-radius: 20px;
            padding: 11px 14px;
            margin-bottom: 8px;
        ">{inner}</div>
        """,
        unsafe_allow_html=True,
    )


def render_gdpr_pill_card(message: str) -> None:
    """Render Figma white rounded GDPR note card (`No name or ID needed. GDPR Art. 5(1)(c), 11 and 25.`)."""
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
    """Render exact Figma `#0E1330` dark scanner card with `#2EE6C5` corner brackets & scan laser."""
    safe_title = html.escape(title)
    safe_sub = html.escape(subtitle)
    st.markdown(
        f"""
        <div style="
            position: relative;
            background: #0E1330;
            border-radius: 22px;
            height: 146px;
            margin: 6px 0 10px 0;
            overflow: hidden;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            text-align: center;
            padding: 18px;
        ">
            <!-- Top-left neon teal bracket -->
            <div style="position:absolute;top:14px;left:14px;width:28px;height:4px;background:#2EE6C5;"></div>
            <div style="position:absolute;top:14px;left:14px;width:4px;height:28px;background:#2EE6C5;"></div>
            <!-- Top-right neon teal bracket -->
            <div style="position:absolute;top:14px;right:14px;width:28px;height:4px;background:#2EE6C5;"></div>
            <div style="position:absolute;top:14px;right:14px;width:4px;height:28px;background:#2EE6C5;"></div>
            <!-- Bottom-left neon teal bracket -->
            <div style="position:absolute;bottom:14px;left:14px;width:28px;height:4px;background:#2EE6C5;"></div>
            <div style="position:absolute;bottom:14px;left:14px;width:4px;height:28px;background:#2EE6C5;"></div>
            <!-- Bottom-right neon teal bracket -->
            <div style="position:absolute;bottom:14px;right:14px;width:28px;height:4px;background:#2EE6C5;"></div>
            <div style="position:absolute;bottom:14px;right:14px;width:4px;height:28px;background:#2EE6C5;"></div>
            <!-- Animated scan laser -->
            <div class="civic-scan-line" style="
                position:absolute;top:30px;left:28px;right:28px;height:2px;background:#2EE6C5;
                box-shadow: 0 0 8px #2EE6C5;
            "></div>
            <div style="
                font-family: Inter, sans-serif;
                font-weight: 700;
                font-size: 16px;
                color: #FFFFFF;
                margin-bottom: 4px;
                position: relative;
                z-index: 2;
            ">{safe_title}</div>
            <div style="
                font-family: Inter, sans-serif;
                font-weight: 400;
                font-size: 12.5px;
                color: #B9C0E8;
                position: relative;
                z-index: 2;
            ">{safe_sub}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
