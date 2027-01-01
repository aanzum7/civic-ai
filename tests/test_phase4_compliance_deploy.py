"""AIDLC Phase 4 Step Check Tests — Outbound PII Firewall, RAM Budget, E2E Smoke & Hygiene."""

from __future__ import annotations

import ctypes
import os
import re
import unittest
from pathlib import Path
from types import SimpleNamespace

from streamlit.testing.v1 import AppTest

from core.auth_storage import GUEST_USER_ID
from core.gemini_service import GeminiService, PIILeakGuardError

ROOT = Path(__file__).resolve().parent.parent


def _get_process_rss_mb() -> float:
    """Measure current process Resident Set Size (RSS) in MB without external dependencies."""
    if os.name == "nt":
        class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
            _fields_ = [
                ("cb", ctypes.c_ulong),
                ("PageFaultCount", ctypes.c_ulong),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t),
            ]

        counters = PROCESS_MEMORY_COUNTERS()
        counters.cb = ctypes.sizeof(PROCESS_MEMORY_COUNTERS)
        handle = ctypes.windll.kernel32.GetCurrentProcess()
        ctypes.windll.psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb)
        return counters.WorkingSetSize / (1024 * 1024)

    import resource

    usage = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return usage / 1024.0


class TestPhase4ComplianceDeploy(unittest.TestCase):
    """Automated verification gates for Phase 4 (P4.T1 & P4.T2)."""

    def test_p4_t1_st1_s1_outbound_pii_firewall_blocks_leaks(self) -> None:
        """Step P4.T1.ST1.S1: Verify GeminiService blocks unmasked PII BEFORE any network call."""
        called = {"network_invoked": False}

        class _ShouldNeverBeCalledModels:
            def generate_content(self, **kwargs: object) -> object:
                called["network_invoked"] = True
                raise AssertionError("Network call should never execute on raw PII!")

        service = GeminiService(
            api_key="test-key",
            client=SimpleNamespace(models=_ShouldNeverBeCalledModels()),
        )

        leaky_payloads = [
            "Please transfer rent to DE89 3704 0044 0532 0130 00",
            "Contact user at secret.user@berlin.de",
            "Steuer-ID: 12 345 678 901",
            "Call me on +49 170 9876543",
        ]
        for payload in leaky_payloads:
            with self.assertRaises(PIILeakGuardError):
                service.generate_document_action_plan(payload, "Berlin", "Germany")
            self.assertFalse(called["network_invoked"])

    def test_p4_t1_st1_s2_memory_budget_under_450mb(self) -> None:
        """Step P4.T1.ST1.S2: Verify process memory stays under the 450 MB cloud RSS budget."""
        rss_mb = _get_process_rss_mb()
        self.assertLess(
            rss_mb,
            450.0,
            f"Process RSS {rss_mb:.1f} MB exceeded 450 MB Streamlit Cloud budget.",
        )

    def test_p4_t2_st1_s1_e2e_streamlit_apptest_smoke(self) -> None:
        """Step P4.T2.ST1.S1: Run full headless AppTest across Home, 5-pill top nav & 2-step Art. 17 purge."""
        at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=15).run()
        self.assertFalse(at.exception, f"Initial onboarding render failed: {at.exception}")
        self.assertFalse(at.session_state["onboarding_completed"])
        self.assertEqual(len(at.sidebar), 0, "Sidebar must not be rendered.")

        # Step 1: Tap 'Save and continue' on Home to enter Letters
        at.button(key="onboard_skip_btn").click().run()
        self.assertFalse(at.exception, f"Home save & continue flow failed: {at.exception}")
        self.assertTrue(at.session_state["onboarding_completed"])
        self.assertTrue(at.session_state["is_guest"])

        # Step 2: Navigate via 5-pill top navigation bar (Cues -> Food -> Privacy)
        for nav_key in ("cues", "food", "privacy"):
            at.button(key=f"top_nav_{nav_key}").click().run()
            self.assertFalse(at.exception, f"Top nav '{nav_key}' failed: {at.exception}")

        # Step 3: Trigger 2-step Art. 17 Purge (Delete my data -> Yes, delete -> Start again)
        at.button(key="gdpr_purge_all_btn").click().run()
        self.assertFalse(at.exception, f"Delete confirmation view failed: {at.exception}")
        self.assertEqual(at.session_state["privacy_subview"], "confirm")

        at.button(key="gdpr_purge_confirm_btn").click().run()
        self.assertFalse(at.exception, f"Purge confirmation flow failed: {at.exception}")
        self.assertTrue(at.session_state["is_guest"])
        self.assertEqual(at.session_state["user_id"], GUEST_USER_ID)
        self.assertEqual(at.session_state["privacy_subview"], "deleted")

        at.button(key="privacy_start_again_btn").click().run()
        self.assertFalse(at.exception, f"Start again after delete failed: {at.exception}")
        self.assertFalse(at.session_state["onboarding_completed"])

    def test_p4_t2_st1_s2_deployment_and_code_hygiene(self) -> None:
        """Step P4.T2.ST1.S2: Verify secret hygiene, .gitignore protection & Streamlit 1.63 APIs."""
        gitignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
        self.assertIn(".streamlit/secrets.toml", gitignore)

        secret_pattern = re.compile(r"AIza[0-9A-Za-z\-_]{35}")
        example_secrets = (ROOT / ".streamlit" / "secrets.toml.example").read_text(encoding="utf-8")
        self.assertIsNone(
            secret_pattern.search(example_secrets),
            "Real Google API key must not be stored in .streamlit/secrets.toml.example",
        )
        py_files = [
            ROOT / "app.py",
            *(ROOT / "core").glob("*.py"),
            *(ROOT / "modules").glob("*.py"),
        ]
        for py_file in py_files:
            src = py_file.read_text(encoding="utf-8")
            self.assertIsNone(
                secret_pattern.search(src),
                f"Hardcoded Google API key detected in {py_file.name}",
            )
            self.assertNotIn(
                "use_container_width",
                src,
                f"Deprecated `use_container_width` found in {py_file.name}; use width='stretch'/'content'.",
            )

    def test_streamlit_cloud_deploy_readiness_requirements_packages_and_no_runtime_pip(self) -> None:
        """Verify Streamlit Cloud readiness: spaCy wheel in requirements.txt, packages.txt, safe Presidio guard & 1.69 CSS."""
        reqs = (ROOT / "requirements.txt").read_text(encoding="utf-8")
        self.assertIn("en-core-web-sm @ https://github.com/explosion/spacy-models/", reqs)
        self.assertIn("spacy>=3.8.0,<3.9.0", reqs)

        pkgs_path = ROOT / "packages.txt"
        self.assertTrue(pkgs_path.is_file(), "packages.txt must exist for OpenCV/RapidOCR on Streamlit Cloud.")
        pkgs = pkgs_path.read_text(encoding="utf-8")
        self.assertIn("libgl1", pkgs)
        self.assertIn("libglib2.0-0", pkgs)

        figma_src = (ROOT / "core" / "figma_ui.py").read_text(encoding="utf-8")
        for selector in (
            'stMainBlockContainer',
            'stBaseButton-primary',
            'stBaseButton-secondary',
            'st-key-white_card_',
            'stExpandSidebarButton',
        ):
            self.assertIn(selector, figma_src, f"Missing modern Streamlit selector: {selector}")

        # Ensure Presidio builder never attempts runtime pip install if en_core_web_sm is absent
        import sys
        from unittest.mock import patch

        from core.pii_engine import _try_build_presidio_analyzer

        fake_spacy = SimpleNamespace(util=SimpleNamespace(is_package=lambda name: False))
        with patch.dict(sys.modules, {"spacy": fake_spacy}):
            self.assertIsNone(_try_build_presidio_analyzer())

    def test_icon_tab_dock_navigation_and_privacy_coverage_future_scope_cards(self) -> None:
        """Verify 5-tab icon dock navigates cleanly with directional transitions and Privacy shows coverage + future scope."""
        from modules.privacy_hub import DATA_USAGE_COVERAGE_CARDS, FUTURE_SCOPE_PRIVACY_ITEMS

        self.assertGreaterEqual(len(DATA_USAGE_COVERAGE_CARDS), 5)
        self.assertGreaterEqual(len(FUTURE_SCOPE_PRIVACY_ITEMS), 5)

        at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=15).run()
        self.assertFalse(at.exception)

        # Navigate forward across Letters -> Food -> Cues -> Privacy
        for key_suffix, expected_tab in (
            ("letters", "Letters"),
            ("food", "Food"),
            ("cues", "Cues"),
            ("privacy", "Privacy"),
        ):
            at.button(key=f"top_nav_{key_suffix}").click().run()
            self.assertFalse(at.exception)
            self.assertEqual(at.session_state["active_nav"], expected_tab)
            self.assertEqual(at.session_state["nav_transition_dir"], "next")

        # Verify Privacy renders both Coverage & Future Scope cards
        rendered_md = " ".join(m.value for m in at.markdown)
        self.assertIn("Where your data is used &amp; covered", rendered_md)
        self.assertIn("Future scope (not yet covered)", rendered_md)

        # Navigate backward: Privacy -> Cues
        at.button(key="top_nav_cues").click().run()
        self.assertFalse(at.exception)
        self.assertEqual(at.session_state["active_nav"], "Cues")
        self.assertEqual(at.session_state["nav_transition_dir"], "prev")


if __name__ == "__main__":
    unittest.main()
