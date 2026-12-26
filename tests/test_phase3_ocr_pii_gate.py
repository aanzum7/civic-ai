"""AIDLC Phase 3 Step Check Tests — M1 RAM-Only OCR, PII Tokenization & Mandatory Audit Gate."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pymupdf

from core.models import ActionStep, RedactionReport
from core.pii_engine import (
    extract_text_ram_only,
    format_redaction_summary,
    redact_pii,
)
from modules.letter_guide import can_send_to_gemini, compute_action_progress


def _build_in_memory_pdf(text: str) -> bytes:
    """Create a real digital PDF strictly in RAM via PyMuPDF for deterministic testing."""
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


class TestPhase3OCRPII(unittest.TestCase):
    """Automated verification gates for Phase 3 (P3.T1, P3.T2, P3.T3)."""

    def test_p3_t1_st1_s1_ram_only_pdf_extraction_no_disk(self) -> None:
        """Step P3.T1.ST1.S1: Extract PDF text via PyMuPDF strictly in RAM without temp files."""
        sample_pdf = _build_in_memory_pdf("Bürgeramt Berlin Anmeldung confirmation letter.")
        with patch.object(tempfile, "NamedTemporaryFile", side_effect=AssertionError("Disk temp file forbidden")):
            result = extract_text_ram_only(sample_pdf, "anmeldung.pdf")

        self.assertIn("Anmeldung confirmation letter", result.text)
        self.assertEqual(result.method, "pymupdf")
        self.assertEqual(result.page_count, 1)

    def test_p3_t1_st1_s2_uploaded_bytes_wiped(self) -> None:
        """Step P3.T1.ST1.S2: Confirm RAM byte buffer wipe flag and unsupported file rejection."""
        sample_pdf = _build_in_memory_pdf("Test GDPR Art. 5(1)(e) storage limitation.")
        result = extract_text_ram_only(sample_pdf, "letter.pdf")
        self.assertTrue(result.raw_bytes_wiped)

        with self.assertRaises(ValueError):
            extract_text_ram_only(b"raw", "malware.exe")

    def test_p3_t2_st1_s1_pii_tokenization_all_entities(self) -> None:
        """Step P3.T2.ST1.S1: Mask EU IBAN, Steuer-ID, email, phone, passport, address & name."""
        raw_doc = (
            "Dear Max Mustermann,\n"
            "Address: Hauptstraße 42, 10115 Berlin\n"
            "Email: max.mustermann@example.de\n"
            "Phone: +49 170 1234567\n"
            "IBAN: DE89 3704 0044 0532 0130 00\n"
            "Steuer-ID: 12 345 678 901\n"
            "Passport No: C01X00T47\n"
        )
        report = redact_pii(raw_doc)

        # Ensure zero raw PII remains in redacted text
        for sensitive in (
            "Max Mustermann",
            "Hauptstraße 42",
            "max.mustermann@example.de",
            "+49 170 1234567",
            "DE89 3704 0044 0532 0130 00",
            "12 345 678 901",
            "C01X00T47",
        ):
            self.assertNotIn(sensitive, report.redacted_text)

        self.assertIn("<PERSON_1>", report.redacted_text)
        self.assertIn("<IBAN_1>", report.redacted_text)
        self.assertIn("<EMAIL_ADDRESS_1>", report.redacted_text)
        self.assertIn("<DE_STEUER_ID_1>", report.redacted_text)
        self.assertIn("<PASSPORT_NUMBER_1>", report.redacted_text)
        self.assertGreaterEqual(report.total_redacted, 6)

    def test_p3_t2_st1_s2_redaction_summary_and_consistency(self) -> None:
        """Step P3.T2.ST1.S2: Verify Redaction Summary Pill & deterministic repeated tokens."""
        raw_text = (
            "Dear Max Mustermann, please pay to DE89 3704 0044 0532 0130 00. "
            "Thank you, Herr Max Mustermann."
        )
        report = redact_pii(raw_text)
        self.assertEqual(report.redacted_text.count("<PERSON_1>"), 2)
        self.assertIn("<IBAN_1>", report.redacted_text)

        summary = format_redaction_summary(report)
        self.assertTrue(summary.startswith("Masked: "))
        self.assertIn("IBAN", summary)
        self.assertIn("Name", summary)

    def test_p3_t3_st1_s1_mandatory_pii_audit_gate(self) -> None:
        """Step P3.T3.ST1.S1: Verify M1 gate blocks Gemini until reviewed, approved & clean."""
        report = RedactionReport(
            redacted_text="Dear <PERSON_1>, submit your form at Bürgeramt.",
            entity_counts={"PERSON": 1},
            total_redacted=1,
            raw_bytes_wiped=True,
        )

        # Blocked without report
        allowed, _ = can_send_to_gemini(None, report.redacted_text, True)
        self.assertFalse(allowed)

        # Blocked without explicit human approval checkbox (Art. 25)
        allowed, _ = can_send_to_gemini(report, report.redacted_text, False)
        self.assertFalse(allowed)

        # Blocked if user accidentally pasted raw PII back into the editor
        allowed, reason = can_send_to_gemini(report, "Email me at leak@example.com", True)
        self.assertFalse(allowed)
        self.assertIn("EMAIL_ADDRESS", reason)

        # Allowed only when approved AND residual PII check passes
        allowed, _ = can_send_to_gemini(report, report.redacted_text, True)
        self.assertTrue(allowed)

    def test_p3_t3_st1_s2_action_cards_and_progress(self) -> None:
        """Step P3.T3.ST1.S2: Verify M1 Action Cards progress calculation (done / total)."""
        steps = [
            ActionStep(step_number=1, title="Book slot", description="Online", required_items=["ID"]),
            ActionStep(step_number=2, title="Sign form", description="Landlord", required_items=[]),
            ActionStep(step_number=3, title="Attend", description="Bring docs", required_items=[]),
            ActionStep(step_number=4, title="Save cert", description="Keep copy", required_items=[]),
        ]
        self.assertEqual(compute_action_progress(steps, []), (0, 4, 0.0))
        self.assertEqual(compute_action_progress(steps, [1, 3]), (2, 4, 0.5))
        self.assertEqual(compute_action_progress(steps, [1, 2, 3, 4]), (4, 4, 1.0))


if __name__ == "__main__":
    unittest.main()
