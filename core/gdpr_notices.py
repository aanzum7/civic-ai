"""Centralized GDPR transparency notices, badges, and compact mobile popovers (Art. 12 & 13)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class GDPRStepNotice:
    """Structured GDPR protection notice for one user journey step."""

    step_id: int
    step_title: str
    safeguard_title: str
    user_notice: str
    data_used: str
    technical_protection: str
    destination: str
    articles: tuple[str, ...]


GDPR_STEP_NOTICES: dict[int, GDPRStepNotice] = {
    1: GDPRStepNotice(
        step_id=1,
        step_title="App Launch & Onboarding",
        safeguard_title="Guest Mode by Default",
        user_notice="No account or email needed. Guest data vanishes when you close this tab.",
        data_used="Temporary session state in RAM only.",
        technical_protection="Zero persistent writes and zero personal identifiers.",
        destination="Stays in volatile RAM only.",
        articles=("Art. 25(2)", "Art. 11", "Art. 5(1)(c)"),
    ),
    2: GDPRStepNotice(
        step_id=2,
        step_title="Optional Pseudonymous ID + 4-Digit PIN",
        safeguard_title="Pseudonymous Identity & Cryptographic Hashing",
        user_notice="Linked only to a random ID—never your name. PIN is salted & PBKDF2-hashed.",
        data_used="Random USR-XXXX-XXXX ID + 4-digit PIN.",
        technical_protection="16-byte random salt + PBKDF2-HMAC-SHA256 (100k iterations).",
        destination="Only ID, salt, hash, and progress JSON.",
        articles=("Art. 4(5)", "Art. 32(1)(a)", "Art. 25(1)"),
    ),
    3: GDPRStepNotice(
        step_id=3,
        step_title="Shared Context (Origin, City, Diet)",
        safeguard_title="Purpose-Limited Input",
        user_notice="City, country, and diet only—never your street address.",
        data_used="Origin/current city & country, Veg/Non-Veg preference.",
        technical_protection="Strict Pydantic schema rejects addresses and contact fields.",
        destination="Public city and diet strings sent to AI for Cultural Cues & Safe Food.",
        articles=("Art. 5(1)(b)", "Art. 5(1)(c)", "Art. 13(1)(c)"),
    ),
    4: GDPRStepNotice(
        step_id=4,
        step_title="Letter & Form Upload & OCR",
        safeguard_title="RAM-Only Extraction",
        user_notice="File is read in RAM and wiped immediately—never saved to disk or sent raw.",
        data_used="Uploaded PDF/image bytes during local extraction.",
        technical_protection="In-memory PyMuPDF/RapidOCR followed by immediate byte wipe + GC.",
        destination="Never leaves this server.",
        articles=("Art. 5(1)(e)", "Art. 5(1)(f)", "Art. 32"),
    ),
    5: GDPRStepNotice(
        step_id=5,
        step_title="Local PII Redaction & Review",
        safeguard_title="Local Tokenization + Human Audit",
        user_notice="Personal details are masked locally. Review before sending placeholders to AI.",
        data_used="Locally extracted text prior to masking.",
        technical_protection="Local Presidio + EU/DE regex tokenization + mandatory human gate.",
        destination="Only user-approved anonymized text proceeds.",
        articles=("Art. 25(1)", "Art. 4(5)", "Art. 12(1)"),
    ),
    6: GDPRStepNotice(
        step_id=6,
        step_title="Sanitized AI Processing",
        safeguard_title="Sanitized Cross-Border API Call",
        user_notice="Zero personal identifiers sent to cloud AI—only masked text or city/diet over HTTPS.",
        data_used="Anonymized placeholders (Letters) or public city/diet (Cues & Food).",
        technical_protection="Pre-egress PII firewall + TLS 1.3.",
        destination="Google Gemini Free API Tier.",
        articles=("Art. 44–46", "Art. 32(1)"),
    ),
    7: GDPRStepNotice(
        step_id=7,
        step_title="Progress & Data Control",
        safeguard_title="Self-Service Export & Instant Erasure",
        user_notice="View, export JSON, or erase everything in one tap.",
        data_used="Your pseudonymous progress JSON.",
        technical_protection="Instant in-app access, portability export, and total state purge.",
        destination="Downloaded to your device or erased immediately.",
        articles=("Art. 15", "Art. 17", "Art. 20"),
    ),
}


def get_notice(step_id: int) -> GDPRStepNotice:
    """Return the GDPRStepNotice for a given journey step (1..7)."""
    if step_id not in GDPR_STEP_NOTICES:
        raise KeyError(f"Unknown GDPR journey step_id: {step_id}")
    return GDPR_STEP_NOTICES[step_id]


def format_global_gdpr_status(is_guest: bool, user_id: str) -> str:
    """Format the global always-visible GDPR Privacy-by-Design status banner text."""
    mode_label = "Guest (RAM-Only)" if is_guest else f"Pseudonymous ID ({user_id})"
    return (
        f"🛡️ GDPR Privacy-by-Design Active | Mode: {mode_label} | "
        "Raw PII Cloud Transmission: BLOCKED"
    )


def render_global_gdpr_header(is_guest: bool, user_id: str) -> None:
    """Render a slim single-line GDPR status bar with zero box clutter."""
    import streamlit as st

    st.caption(
        format_global_gdpr_status(is_guest=is_guest, user_id=user_id),
        text_alignment="center",
    )
