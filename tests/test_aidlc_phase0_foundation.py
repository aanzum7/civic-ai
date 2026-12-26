"""AIDLC Phase 0 Step Check Tests — Foundation, PRD, Technical Docs & Skeleton."""

from __future__ import annotations

import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class TestPhase0Foundation(unittest.TestCase):
    """Automated verification gates for Phase 0 (P0.T1 & P0.T2)."""

    def test_p0_t1_st1_s1_prd_present_and_complete(self) -> None:
        """Step P0.T1.ST1.S1: Verify PRD.md exists and contains all core v4.0 sections."""
        prd_path = ROOT / "PRD.md"
        self.assertTrue(prd_path.is_file(), "PRD.md must exist at repository root.")
        content = prd_path.read_text(encoding="utf-8")
        required_markers = [
            "CivicAssistant",
            "Regulation (EU) 2016/679",
            "Document Action Planning (M1)",
            "Local Cultural Norms (M2)",
            "Local-Ingredient Home Cuisine (M3)",
            "Art. 25",
            "Art. 17",
            "gemini-3.5-flash-lite",
            "gemini-3.8-flash",
        ]
        for marker in required_markers:
            self.assertIn(marker, content, f"Missing required PRD section/marker: {marker}")

    def test_p0_t1_st1_s2_technical_docs_complete(self) -> None:
        """Step P0.T1.ST1.S2: Verify technical, data contract & GDPR compliance docs exist."""
        expected_docs = [
            ROOT / "docs" / "TECHNICAL_DOCUMENTATION.md",
            ROOT / "docs" / "DATA_MODELS_AND_CONTRACTS.md",
            ROOT / "docs" / "GDPR_COMPLIANCE_ARCHITECTURE.md",
            ROOT / "aidlc" / "AIDLC_FRAMEWORK.md",
            ROOT / "aidlc" / "EXECUTION_TRACKER.md",
        ]
        for doc in expected_docs:
            self.assertTrue(doc.is_file(), f"Missing documentation file: {doc}")
            self.assertGreater(len(doc.read_text(encoding="utf-8")), 500)

    def test_p0_t2_st1_s1_skeleton_files_exist(self) -> None:
        """Step P0.T2.ST1.S1: Verify full product skeleton files exist per PRD §6."""
        expected_files = [
            "app.py",
            "requirements.txt",
            ".streamlit/config.toml",
            ".streamlit/secrets.toml.example",
            "core/models.py",
            "core/gdpr_notices.py",
            "core/auth_storage.py",
            "core/pii_engine.py",
            "core/gemini_service.py",
            "modules/navigation.py",
            "modules/onboarding.py",
            "modules/letter_guide.py",
            "modules/cultural_cues.py",
            "modules/safe_food.py",
            "modules/privacy_hub.py",
        ]
        for rel_path in expected_files:
            full_path = ROOT / rel_path
            self.assertTrue(full_path.is_file(), f"Missing product skeleton file: {rel_path}")

    def test_p0_t2_st1_s2_streamlit_config_limits(self) -> None:
        """Step P0.T2.ST1.S2: Verify .streamlit/config.toml enforces 10 MB upload cap & dark/light theme."""
        config_path = ROOT / ".streamlit" / "config.toml"
        data = tomllib.loads(config_path.read_text(encoding="utf-8"))
        self.assertEqual(data["server"]["maxUploadSize"], 10)
        self.assertIs(data["browser"]["gatherUsageStats"], False)
        self.assertIn(data["theme"]["base"], {"light", "dark"})
        self.assertIn("primaryColor", data["theme"]["dark"])
        self.assertIn("primaryColor", data["theme"]["light"])


if __name__ == "__main__":
    unittest.main()
