"""RAM-only document extraction (PyMuPDF / RapidOCR) and hybrid local PII redaction.

3-Layer Privacy Architecture (GDPR Art. 4(5), Art. 5(1)(e), Art. 25):
  Layer 1: Local RAM-only regex + German/EU address-block heuristics + Presidio (if installed)
  Layer 2: Optional 100% local LLM via Ollama (`http://127.0.0.1:11434`) or LM Studio if running
  Layer 3: Deterministic span application for any extra items found by background LLM audit
"""

from __future__ import annotations

import gc
import io
import json
import os
import re
import urllib.request
from dataclasses import dataclass
from typing import Any

from core.models import MaskedFinding, RedactionReport

# Comprehensive German / EU / International PII regex rules
REGEX_PII_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (
        "IBAN_CODE",
        re.compile(r"\b[A-Z]{2}\d{2}(?:[ -]?[A-Z0-9]{4}){3,7}(?:[ -]?[A-Z0-9]{1,4})?\b"),
    ),
    (
        "BIC_CODE",
        re.compile(
            r"(?:BIC|SWIFT(?:-?Code)?)\s*[:#]?\s*([A-Z]{6}[A-Z0-9]{2}(?:[A-Z0-9]{3})?)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "EMAIL_ADDRESS",
        re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
    ),
    (
        "DE_STEUER_ID",
        re.compile(
            r"(?:Steuer(?:-?ID|identifikationsnummer|nummer|nr\.?)|Tax\s*ID|IdNr\.?)\s*[:#]?\s*(\d{2}\s?\d{3}\s?\d{3}\s?\d{3}|\d{2,3}/\d{3}/\d{4,5}|\d{11})\b",
            re.IGNORECASE,
        ),
    ),
    # Unlabeled spaced 11-digit German Steuer-ID (e.g. 44 821 903 115)
    (
        "DE_STEUER_ID",
        re.compile(r"\b\d{2}[ \t]\d{3}[ \t]\d{3}[ \t]\d{3}\b"),
    ),
    # Labeled Social Security / Rentenversicherungsnummer
    (
        "SOCIAL_SECURITY",
        re.compile(
            r"(?:Sozialversicherungsnummer|Rentenversicherungsnummer|Versicherungsnummer|SV-?Nr\.?|RV-?Nr\.?|SSN)\s*[:#]?\s*([0-9A-Z][0-9A-Z \t\-]{8,20})\b",
            re.IGNORECASE,
        ),
    ),
    # Unlabeled German Rentenversicherungsnummer / SVNR (even with OCR spacing like `0 970198 A 235` or `12 140595 A 235`)
    (
        "SOCIAL_SECURITY",
        re.compile(r"\b\d{1,2}[ \t]?\d{6}[ \t]?[A-Z][ \t]?\d{3}\b"),
    ),
    # Machine-Readable Zone (MRZ) lines on Passports / ID Cards / Residence Permits
    (
        "PASSPORT_NUMBER",
        re.compile(r"(?m)^[A-Z0-9<]{24,}$"),
    ),
    (
        "PASSPORT_NUMBER",
        re.compile(
            r"(?:Passport(?:\s*(?:No\.?|Number))?|Reisepass(?:-?Nr\.?)?|Ausweis(?:-?Nr\.?|nummer)?|Personalausweis(?:-?Nr\.?)?|Aufenthaltstitel(?:-?Nr\.?)?|Dokumentennummer|Visum(?:-?Nr\.?)?)\s*[:#]?\s*([A-Z0-9]{7,12})\b",
            re.IGNORECASE,
        ),
    ),
    (
        "DATE_OF_BIRTH",
        re.compile(
            r"(?:Geburtsdatum|geb(?:oren)?\.?\s*(?:am)?|Date\s+of\s+Birth|DOB|Born)\s*[:#]?\s*(\d{1,2}[./-]\d{1,2}[./-]\d{2,4}|\d{4}-\d{2}-\d{2})\b",
            re.IGNORECASE,
        ),
    ),
    (
        "BIRTH_PLACE",
        re.compile(
            r"(?:Geburtsort|Place\s+of\s+Birth)\s*[:#]?\s*([A-ZÄÖÜ][A-Za-zÄÖÜäöüß\- ]{2,40}?)(?=\s*(?:\n|,|;|$))",
            re.IGNORECASE,
        ),
    ),
    (
        "NATIONALITY",
        re.compile(
            r"(?:Staatsangehörigkeit|Nationalität|Nationality)\s*[:#]?\s*([A-ZÄÖÜ][A-Za-zÄÖÜäöüß\- ]{2,35}?)(?=\s*(?:\n|,|;|$))",
            re.IGNORECASE,
        ),
    ),
    (
        "ID_NUMBER",
        re.compile(
            r"(?:Kundennummer|Kunden-?Nr\.?|Vertragsnummer|Vertrags-?Nr\.?|Mitgliedsnummer|Aktenzeichen|Geschäftszeichen|Krankenkassennummer|Versichertennummer|Vorgangsnummer|Bearbeitungsnummer|Matrikelnummer|Beitragsnummer|Mandatsreferenz|Gläubiger-?ID|Rechnungsnummer|Kontonummer|Personalnummer|Customer\s*(?:ID|No\.?)|Reference\s*No\.?|Contract\s*(?:ID|No\.?))\s*[:#]?\s*([A-Z0-9][A-Z0-9\-/ .]{4,24}?)(?=\s*(?:\n|,|;|\||$))",
            re.IGNORECASE,
        ),
    ),
    (
        "PHONE_NUMBER",
        re.compile(
            r"(?<!\w)(?:\+\d{1,3}[\s./-]?|0\d{2,4}[\s./-])(?:\(?\d+\)?[\s./-]?){5,12}\d\b"
        ),
    ),
    (
        "POSTAL_ADDRESS",
        re.compile(
            r"\b(?:[A-ZÄÖÜ][a-zäöüß-]+[ \t]+){0,2}[A-ZÄÖÜ][a-zäöüß-]+(?:straße|strasse|str\.|weg|allee|platz|gasse|ring|damm|ufer|chaussee|stieg|kamp|hof|twiete|berg|markt|tor|wall|street|st\.|avenue|ave\.|road|rd\.|lane|blvd)[ \t]+\d+[a-zA-Z]?(?:(?:,[ \t]*|[ \t]*\n[ \t]*)(?:(?:D-)?\d{5}[ \t]+[A-ZÄÖÜ][a-zäöüß-]+(?:[ \t]+[A-ZÄÖÜ][a-zäöüß-]+)?|(?:Whg\.?|Wohnung|Apt\.?|App\.?|EG|OG)[ \t]*[A-Z0-9.-]+))?",
            re.IGNORECASE,
        ),
    ),
    (
        "POSTAL_CODE_CITY",
        re.compile(
            r"(?m)^[ \t]*((?:D-)?\d{5}[ \t]+[A-ZÄÖÜ][a-zäöüß-]+(?:[ \t]+[A-ZÄÖÜ][a-zäöüß-]+)?)[ \t]*$"
        ),
    ),
    (
        "PERSON",
        re.compile(
            r"(?:(?:Dear|Sehr[ \t]+geehrte[r]?[ \t]+(?:Herr|Frau)|Guten[ \t]+Tag[ \t]+(?:Herr|Frau)|Herrn?|Frau|Mr\.?|Mrs\.?|Ms\.?|Dr\.?|Prof\.?|Name[ \t]*:|Vorname[ \t]*:|Nachname[ \t]*:|Empfänger[ \t]*:|Absender[ \t]*:|Inhaber[ \t]*:|Kontoinhaber[ \t]*:|Mieter(?:in)?[ \t]*:|Vermieter(?:in)?[ \t]*:|Antragsteller(?:in)?[ \t]*:|Versicherte[r]?[ \t]*:|c/o)[ \t]+)([A-ZÄÖÜ][a-zäöüß-]+(?:[ \t]+[A-ZÄÖÜ][a-zäöüß-]+){1,2})"
        ),
    ),
    # German postal recipient/sender name line directly above a street address or c/o line
    (
        "PERSON",
        re.compile(
            r"(?m)^([A-ZÄÖÜ][a-zäöüß-]+[ \t]+[A-ZÄÖÜ][a-zäöüß-]+(?:[ \t]+[A-ZÄÖÜ][a-zäöüß-]+)?)[ \t]*\n(?=(?:c/o[ \t]+|(?:[A-ZÄÖÜ][a-zäöüß-]+[ \t]+){0,2}[A-ZÄÖÜ][a-zäöüß-]+(?:straße|strasse|str\.|weg|allee|platz|gasse|ring|damm|ufer|chaussee|stieg|kamp|hof|street|road|avenue)[ \t]+\d))",
            re.IGNORECASE,
        ),
    ),
]

# High-confidence residual PII checks executed by the outbound AI PII firewall
RESIDUAL_PII_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("IBAN_CODE", re.compile(r"\b[A-Z]{2}\d{2}(?:[ -]?[A-Z0-9]{4}){3,7}(?:[ -]?[A-Z0-9]{1,4})?\b")),
    ("EMAIL_ADDRESS", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
    (
        "DE_STEUER_ID",
        re.compile(
            r"(?:Steuer(?:-?ID|identifikationsnummer)|Tax\s*ID|IdNr\.?)\s*[:#]?\s*(?:\d{2}\s?\d{3}\s?\d{3}\s?\d{3}|\d{11})\b",
            re.IGNORECASE,
        ),
    ),
    ("SOCIAL_SECURITY", re.compile(r"\b\d{1,2}[ \t]?\d{6}[ \t]?[A-Z][ \t]?\d{3}\b")),
    ("PASSPORT_NUMBER", re.compile(r"(?m)^[A-Z0-9<]{24,}$")),
    (
        "PASSPORT_NUMBER",
        re.compile(
            r"(?:Passport(?:\s*(?:No\.?|Number))?|Reisepass(?:-?Nr\.?)?)\s*[:#]?\s*[A-Z0-9]{7,10}\b",
            re.IGNORECASE,
        ),
    ),
    (
        "PHONE_NUMBER",
        re.compile(r"(?<!\w)(?:\+\d{1,3}[\s./-]?|0\d{2,4}[\s./-])(?:\(?\d+\)?[\s./-]?){5,12}\d\b"),
    ),
]

ENTITY_DISPLAY_LABELS: dict[str, str] = {
    "PERSON": "Name",
    "IBAN_CODE": "IBAN",
    "BIC_CODE": "BIC / SWIFT",
    "EMAIL_ADDRESS": "Email",
    "DE_STEUER_ID": "Steuer-ID",
    "SOCIAL_SECURITY": "Social Security / Pension ID",
    "PASSPORT_NUMBER": "Passport / ID Card No.",
    "PHONE_NUMBER": "Phone",
    "POSTAL_ADDRESS": "Address",
    "POSTAL_CODE_CITY": "Postal / City",
    "DATE_OF_BIRTH": "Birth Date",
    "BIRTH_PLACE": "Place of Birth",
    "NATIONALITY": "Nationality",
    "ID_NUMBER": "ID / Reference",
    "ORGANIZATION": "Organization",
    "FINANCIAL": "Financial",
    "LOCATION": "Location",
    "CUSTOM": "Custom",
}

# Common non-personal German civic headers so address-block heuristic never masks office titles
_NON_PERSON_BLACKLIST = {
    "bezirksamt hamburg",
    "einwohnermeldeamt hamburg",
    "finanzamt hamburg",
    "hamburg service",
    "bundesagentur für",
    "mit freundlichen grüßen",
    "sehr geehrte damen",
    "sehr geehrter herr",
    "sehr geehrte frau",
    "deutsche post",
}


@dataclass(frozen=True)
class ExtractionResult:
    """Result of in-memory document parsing confirming immediate byte wipe."""

    text: str
    method: str
    page_count: int
    raw_bytes_wiped: bool


def _import_pymupdf() -> Any:
    """Import PyMuPDF preferring the modern `pymupdf` namespace."""
    try:
        import pymupdf  # type: ignore[import-not-found]

        return pymupdf
    except ImportError:
        import fitz  # type: ignore[import-not-found]

        return fitz


_RAPIDOCR_ENGINE: Any | None = None


def _load_rapidocr_engine() -> Any:
    """Lazily load and cache RapidOCR once per process (avoids reloading ONNX models per page)."""
    global _RAPIDOCR_ENGINE
    if _RAPIDOCR_ENGINE is not None:
        return _RAPIDOCR_ENGINE

    from core.error_logger import silence_noisy_library_logs

    silence_noisy_library_logs()
    try:
        from rapidocr import RapidOCR  # type: ignore[import-not-found]

        try:
            _RAPIDOCR_ENGINE = RapidOCR(params={"Global.log_level": "error"})
        except TypeError:
            _RAPIDOCR_ENGINE = RapidOCR()
    except ImportError:
        from rapidocr_onnxruntime import RapidOCR  # type: ignore[import-not-found]

        _RAPIDOCR_ENGINE = RapidOCR()
    return _RAPIDOCR_ENGINE


def _extract_ocr_text_from_image_bytes(image_bytes: bytes) -> str:
    """Run local RapidOCR on in-memory image bytes without touching disk."""
    engine = _load_rapidocr_engine()
    result = engine(image_bytes)

    if hasattr(result, "txts") and result.txts:
        return "\n".join(str(t) for t in result.txts)
    if isinstance(result, tuple) and result and result[0]:
        lines: list[str] = []
        for item in result[0]:
            if isinstance(item, (list, tuple)) and len(item) >= 2:
                lines.append(str(item[1]))
        return "\n".join(lines)
    return ""


def extract_text_ram_only(file_bytes: bytes, filename: str) -> ExtractionResult:
    """Extract text from PDF or image strictly in RAM and immediately wipe raw bytes."""
    ext = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
    buf = io.BytesIO(file_bytes)
    local_bytes = bytearray(buf.getvalue())
    extracted_parts: list[str] = []
    method = "unknown"
    page_count = 0

    try:
        if ext == "pdf":
            pymupdf = _import_pymupdf()
            doc = pymupdf.open(stream=bytes(local_bytes), filetype="pdf")
            try:
                page_count = len(doc)
                for page in doc:
                    page_text = page.get_text("text").strip()
                    if page_text:
                        extracted_parts.append(page_text)
                        method = "pymupdf"
                    else:
                        pix = page.get_pixmap(dpi=150)
                        png_bytes = pix.tobytes("png")
                        ocr_text = _extract_ocr_text_from_image_bytes(png_bytes)
                        del png_bytes
                        if ocr_text.strip():
                            extracted_parts.append(ocr_text.strip())
                            method = "pymupdf+rapidocr"
            finally:
                doc.close()
        elif ext in {"png", "jpg", "jpeg", "webp"}:
            page_count = 1
            ocr_text = _extract_ocr_text_from_image_bytes(bytes(local_bytes))
            extracted_parts.append(ocr_text.strip())
            method = "rapidocr"
        elif ext == "txt":
            page_count = 1
            decoded = bytes(local_bytes).decode("utf-8", errors="replace").strip()
            extracted_parts.append(decoded)
            method = "text"
        else:
            raise ValueError(
                f"Unsupported file format: .{ext}. Allowed: .pdf, .txt, .png, .jpg, .jpeg, .webp"
            )
    finally:
        for idx in range(len(local_bytes)):
            local_bytes[idx] = 0
        local_bytes.clear()
        buf.close()
        del local_bytes
        del buf
        del file_bytes
        gc.collect()

    return ExtractionResult(
        text="\n\n".join(part for part in extracted_parts if part).strip(),
        method=method or "pymupdf",
        page_count=page_count,
        raw_bytes_wiped=True,
    )


def _try_build_presidio_analyzer() -> Any | None:
    """Build Presidio AnalyzerEngine with spaCy `en_core_web_sm` and EU/DE recognizers.

    Never attempts a runtime `pip install` / `spacy download` (which fails with
    PermissionError on read-only Streamlit Community Cloud virtualenvs).
    """
    try:
        import spacy  # type: ignore[import-not-found]

        if not spacy.util.is_package("en_core_web_sm"):
            return None

        from presidio_analyzer import AnalyzerEngine, Pattern, PatternRecognizer  # type: ignore[import-not-found]
        from presidio_analyzer.nlp_engine import NlpEngineProvider  # type: ignore[import-not-found]

        provider = NlpEngineProvider(
            nlp_configuration={
                "nlp_engine_name": "spacy",
                "models": [{"lang_code": "en", "model_name": "en_core_web_sm"}],
            }
        )
        nlp_engine = provider.create_engine()
        analyzer = AnalyzerEngine(nlp_engine=nlp_engine, supported_languages=["en"])

        steuer_recognizer = PatternRecognizer(
            supported_entity="DE_STEUER_ID",
            patterns=[
                Pattern(
                    name="de_steuer_id",
                    regex=r"(?:Steuer(?:-?ID|identifikationsnummer)|Tax\s*ID|IdNr\.?)\s*[:#]?\s*(?:\d{2}\s?\d{3}\s?\d{3}\s?\d{3}|\d{11})",
                    score=0.85,
                )
            ],
        )
        passport_recognizer = PatternRecognizer(
            supported_entity="PASSPORT_NUMBER",
            patterns=[
                Pattern(
                    name="eu_passport",
                    regex=r"(?:Passport(?:\s*(?:No\.?|Number))?|Reisepass(?:-?Nr\.?)?)\s*[:#]?\s*[A-Z0-9]{7,10}",
                    score=0.8,
                )
            ],
        )
        analyzer.registry.add_recognizer(steuer_recognizer)
        analyzer.registry.add_recognizer(passport_recognizer)
        return analyzer
    except Exception:
        return None


_PRESIDIO_ANALYZER: Any | None = None
_PRESIDIO_CHECKED = False


def get_presidio_analyzer() -> Any | None:
    """Return process-cached Presidio AnalyzerEngine or None if unavailable."""
    global _PRESIDIO_ANALYZER, _PRESIDIO_CHECKED
    if not _PRESIDIO_CHECKED:
        _PRESIDIO_ANALYZER = _try_build_presidio_analyzer()
        _PRESIDIO_CHECKED = True
    return _PRESIDIO_ANALYZER


def detect_pii_via_local_ollama(text: str) -> tuple[list[tuple[str, str, str]], str | None]:
    """If Ollama is running locally on localhost:11434, run 100% on-device LLM PII extraction.

    Returns `(items, model_name)` where each item is `(entity_type, label, exact_text)`.
    Fails fast (< 0.4s) when Ollama is not running, and skips immediately on Streamlit Cloud.
    """
    if os.environ.get("CIVICASSISTANT_DISABLE_OLLAMA", "").strip().lower() in {"1", "true", "yes"}:
        return [], None
    explicit_url = os.environ.get("CIVICASSISTANT_OLLAMA_URL", "").strip()
    if not explicit_url and os.path.isdir("/mount/src"):
        return [], None

    base_url = (explicit_url or "http://127.0.0.1:11434").rstrip("/")
    try:
        with urllib.request.urlopen(f"{base_url}/api/tags", timeout=0.4) as resp:
            tags_data = json.loads(resp.read().decode("utf-8"))
        models = [m.get("name", "") for m in tags_data.get("models", []) if m.get("name")]
        if not models:
            return [], None
    except Exception:
        return [], None

    preferred_model = os.environ.get("CIVICASSISTANT_OLLAMA_MODEL", "").strip() or models[0]
    prompt = (
        "Extract EVERY personal or sensitive detail from the document below. "
        "Include: person names (recipient, sender, landlord, tenant, advisor), street addresses, "
        "postal codes, apartment numbers, emails, phone/fax numbers, IBAN, BIC, bank names, "
        "tax IDs, passport/visa numbers, birth dates, customer/contract/case/insurance IDs, "
        "and personal salary/rent amounts. "
        "Return ONLY valid JSON: {\"items\": [{\"entity_type\": \"PERSON|POSTAL_ADDRESS|IBAN_CODE|"
        "EMAIL_ADDRESS|PHONE_NUMBER|DE_STEUER_ID|PASSPORT_NUMBER|DATE_OF_BIRTH|ID_NUMBER|"
        "ORGANIZATION|FINANCIAL\", \"label\": \"Human label\", \"exact_text\": \"verbatim substring\"}]}.\n\n"
        f"DOCUMENT:\n{text[:6000]}"
    )

    payload = json.dumps(
        {
            "model": preferred_model,
            "prompt": prompt,
            "format": "json",
            "stream": False,
            "options": {"temperature": 0.0},
        }
    ).encode("utf-8")

    req = urllib.request.Request(
        f"{base_url}/api/generate",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15.0) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        parsed = json.loads(body.get("response", "{}"))
        extracted: list[tuple[str, str, str]] = []
        for entry in parsed.get("items", []):
            exact = str(entry.get("exact_text", "")).strip()
            etype = str(entry.get("entity_type", "CUSTOM")).strip().upper() or "CUSTOM"
            label = str(entry.get("label", "")).strip() or ENTITY_DISPLAY_LABELS.get(etype, "Personal Info")
            if len(exact) >= 2 and exact in text and not (exact.startswith("<") and exact.endswith(">")):
                extracted.append((etype, label, exact))
        return extracted, preferred_model
    except Exception:
        return [], None


def _collect_regex_spans(text: str) -> list[tuple[int, int, str]]:
    """Collect (start, end, entity_type) spans using deterministic German/EU regex rules."""
    spans: list[tuple[int, int, str]] = []
    for entity_type, pattern in REGEX_PII_PATTERNS:
        for match in pattern.finditer(text):
            if match.lastindex:
                start, end = match.span(1)
            else:
                start, end = match.span(0)
            snippet = text[start:end].strip()
            if entity_type == "PERSON" and snippet.lower() in _NON_PERSON_BLACKLIST:
                continue
            spans.append((start, end, entity_type))
    return spans


def _merge_non_overlapping_spans(spans: list[tuple[int, int, str]]) -> list[tuple[int, int, str]]:
    """Resolve overlapping spans by preferring longer matches first."""
    ordered = sorted(spans, key=lambda item: (item[0], -(item[1] - item[0])))
    merged: list[tuple[int, int, str]] = []
    last_end = -1
    for start, end, entity_type in ordered:
        if start >= last_end and end > start:
            merged.append((start, end, entity_type))
            last_end = end
    return merged


def apply_detected_items_to_report(
    report: RedactionReport,
    items: list[tuple[str, str, str]],
) -> RedactionReport:
    """Deterministically mask a list of `(entity_type, label, exact_text)` items into `report`.

    Sorts longest strings first so partial substrings never break longer matches,
    and guarantees every masked item appears in `report.findings`.
    """
    if not items or not report.redacted_text:
        return report

    # Sort longest exact_text first to avoid partial overlapping replacements
    unique_items: list[tuple[str, str, str]] = []
    seen_originals = {f.original.strip().lower() for f in report.findings}
    for etype, label, exact in sorted(items, key=lambda x: -len(x[2])):
        cleaned = exact.strip()
        if (
            len(cleaned) < 2
            or (cleaned.startswith("<") and cleaned.endswith(">"))
            or cleaned.lower() in seen_originals
            or cleaned not in report.redacted_text
        ):
            continue
        seen_originals.add(cleaned.lower())
        unique_items.append((etype, label, cleaned))

    if not unique_items:
        return report

    updated_text = report.redacted_text
    # Count existing tokens per entity type so numbering stays sequential
    type_counts: dict[str, int] = {}
    for f in report.findings:
        type_counts[f.entity_type] = type_counts.get(f.entity_type, 0) + 1

    for etype, label, exact in unique_items:
        if exact not in updated_text:
            continue
        norm_type = re.sub(r"[^A-Z0-9_]", "_", etype.upper()) or "PERSONAL"
        type_counts[norm_type] = type_counts.get(norm_type, 0) + 1
        token_prefix = "IBAN" if norm_type == "IBAN_CODE" else norm_type
        token = f"<{token_prefix}_{type_counts[norm_type]}>"

        occurrences = updated_text.count(exact)
        updated_text = updated_text.replace(exact, token)

        display_label = label or ENTITY_DISPLAY_LABELS.get(
            norm_type, norm_type.replace("_", " ").title()
        )
        report.findings.append(
            MaskedFinding(
                entity_type=norm_type,
                label=display_label,
                original=exact,
                masked_as=token,
            )
        )
        report.entity_counts[norm_type] = report.entity_counts.get(norm_type, 0) + occurrences
        report.total_redacted += occurrences

    report.redacted_text = updated_text
    report.token_count = len(report.findings)
    return report


def redact_pii(
    text: str,
    use_presidio: bool = True,
    use_local_ollama: bool = True,
) -> RedactionReport:
    """Locally detect and replace PII with deterministic `<ENTITY_N>` placeholders."""
    if not text:
        return RedactionReport(
            redacted_text="",
            entity_counts={},
            total_redacted=0,
            engine_mode="local-regex-fallback",
            raw_bytes_wiped=True,
            token_count=0,
        )

    spans: list[tuple[int, int, str]] = []
    engine_mode: str = "local-regex-fallback"

    analyzer = get_presidio_analyzer() if use_presidio else None
    if analyzer is not None:
        engine_mode = "presidio"
        presidio_entities = [
            "PERSON",
            "IBAN_CODE",
            "EMAIL_ADDRESS",
            "PHONE_NUMBER",
            "DE_STEUER_ID",
            "PASSPORT_NUMBER",
            "POSTAL_ADDRESS",
            "LOCATION",
        ]
        results = analyzer.analyze(text=text, entities=presidio_entities, language="en")
        for res in results:
            spans.append((int(res.start), int(res.end), str(res.entity_type)))

    spans.extend(_collect_regex_spans(text))
    merged = _merge_non_overlapping_spans(spans)

    token_map: dict[tuple[str, str], str] = {}
    entity_counters: dict[str, int] = {}
    entity_occurrence_counts: dict[str, int] = {}
    findings: list[MaskedFinding] = []

    out_parts: list[str] = []
    cursor = 0
    for start, end, entity_type in merged:
        out_parts.append(text[cursor:start])
        raw_value = text[start:end]
        key = (entity_type, raw_value.strip().lower())
        if key not in token_map:
            entity_counters[entity_type] = entity_counters.get(entity_type, 0) + 1
            token_prefix = "IBAN" if entity_type == "IBAN_CODE" else entity_type
            token = f"<{token_prefix}_{entity_counters[entity_type]}>"
            token_map[key] = token
            findings.append(
                MaskedFinding(
                    entity_type=entity_type,
                    label=ENTITY_DISPLAY_LABELS.get(
                        entity_type, entity_type.replace("_", " ").title()
                    ),
                    original=raw_value.strip(),
                    masked_as=token,
                )
            )
        out_parts.append(token_map[key])
        entity_occurrence_counts[entity_type] = entity_occurrence_counts.get(entity_type, 0) + 1
        cursor = end

    out_parts.append(text[cursor:])
    redacted_text = "".join(out_parts)

    # Propagate every detected finding across the entire text so repeated occurrences
    # (e.g. an unprefixed name in header + salutation) are ALWAYS consistently masked.
    for f in sorted(findings, key=lambda item: -len(item.original)):
        if len(f.original) >= 3 and f.original in redacted_text:
            extra_hits = redacted_text.count(f.original)
            redacted_text = redacted_text.replace(f.original, f.masked_as)
            entity_occurrence_counts[f.entity_type] = (
                entity_occurrence_counts.get(f.entity_type, 0) + extra_hits
            )

    report = RedactionReport(
        redacted_text=redacted_text,
        entity_counts=entity_occurrence_counts,
        total_redacted=sum(entity_occurrence_counts.values()),
        engine_mode="presidio" if engine_mode == "presidio" else "local-regex-fallback",
        raw_bytes_wiped=True,
        token_count=len(token_map),
        findings=findings,
    )

    # Layer 2: If a local Ollama LLM is running on localhost, enrich accuracy 100% on-device
    if use_local_ollama:
        ollama_items, _ = detect_pii_via_local_ollama(report.redacted_text)
        if ollama_items:
            apply_detected_items_to_report(report, ollama_items)

    return report


def detect_residual_pii(text: str) -> list[str]:
    """Scan outbound text for high-confidence unmasked PII before any external AI call."""
    if not text:
        return []
    found: list[str] = []
    for entity_type, pattern in RESIDUAL_PII_PATTERNS:
        if pattern.search(text):
            found.append(entity_type)
    return found


def apply_manual_mask(
    report: RedactionReport,
    current_text: str,
    term: str,
    label: str = "Custom",
) -> tuple[RedactionReport, str, bool]:
    """Mask an additional user-specified term locally and append it to `report.findings`."""
    cleaned = term.strip()
    if not cleaned or cleaned not in current_text:
        return report, current_text, False

    report.redacted_text = current_text
    before = len(report.findings)
    apply_detected_items_to_report(report, [("CUSTOM", label, cleaned)])
    return report, report.redacted_text, len(report.findings) > before


def format_redaction_summary(report: RedactionReport) -> str:
    """Format the M1 Redaction Summary Pill (e.g., `Masked: 2 Names, 1 Address, 1 IBAN`)."""
    if report.total_redacted == 0:
        return "Masked: 0 personal identifiers detected (please review manually below)"

    parts: list[str] = []
    for entity_type, count in sorted(report.entity_counts.items()):
        base_label = ENTITY_DISPLAY_LABELS.get(entity_type, entity_type.replace("_", " ").title())
        plural = f"{base_label}s" if count != 1 and not base_label.endswith("s") else base_label
        parts.append(f"{count} {plural}")
    return f"Masked: {', '.join(parts)}"
