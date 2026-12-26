"""Verification tests for offline local fallback database, SQLite store & ethical signifiers."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from core.auth_storage import (
    SQLiteStateStore,
    authenticate_account,
    create_pseudonymous_account,
)
from core.fallback_data import SAMPLE_M1_RAW_DOCUMENT
from core.gemini_service import GeminiService, PIILeakGuardError
from core.models import SharedContext
from core.pii_engine import redact_pii
from modules.cultural_cues import fetch_cultural_norms_with_fallback
from modules.letter_guide import generate_action_plan_with_fallback
from modules.safe_food import fetch_local_cuisine_with_fallback


class _AlwaysFailModels:
    """Mock Gemini client that always simulates an API outage."""

    def generate_content(self, **kwargs: object) -> object:
        raise RuntimeError("Simulated Gemini API outage")


class TestFallbackResilience(unittest.TestCase):
    """Verify the entire product remains workable offline when Gemini API fails."""

    def _failing_service(self) -> GeminiService:
        return GeminiService(
            api_key="test-key",
            client=SimpleNamespace(models=_AlwaysFailModels()),
            max_retries=0,
        )

    def test_m1_fallback_works_on_api_failure_and_preserves_pii_firewall(self) -> None:
        """M1 falls back to local DB on API failure, but NEVER bypasses PIILeakGuardError."""
        service = self._failing_service()
        sample_report = redact_pii(SAMPLE_M1_RAW_DOCUMENT)
        self.assertGreaterEqual(sample_report.total_redacted, 5)

        with patch("modules.letter_guide.log_error"):
            plan, source = generate_action_plan_with_fallback(
                redacted_text=sample_report.redacted_text,
                current_city="Hamburg",
                current_country="Germany",
                service=service,
            )
        self.assertEqual(source, "fallback")
        self.assertGreaterEqual(len(plan.steps), 4)
        self.assertIn("Hamburg", plan.document_summary)

        # Privacy invariant: unmasked PII MUST still raise PIILeakGuardError
        with self.assertRaises(PIILeakGuardError):
            generate_action_plan_with_fallback(
                redacted_text="Transfer to DE89 3704 0044 0532 0130 00",
                current_city="Hamburg",
                current_country="Germany",
                service=service,
            )

    def test_m2_fallback_returns_top_5_hamburg_norms(self) -> None:
        """M2 returns Top 5 local norms with honest 'fallback' source on API failure."""
        service = self._failing_service()
        with patch("modules.cultural_cues.log_error"):
            resp, source = fetch_cultural_norms_with_fallback("Germany", "Hamburg", service)
        self.assertEqual(source, "fallback")
        self.assertEqual(len(resp.norms), 5)
        self.assertEqual(resp.city, "Hamburg")

    def test_m3_fallback_returns_dhaka_hamburg_dishes_for_non_veg_and_veg(self) -> None:
        """M3 returns Top 5 Dhaka->Hamburg dishes matching diet & feedback on API failure."""
        service = self._failing_service()
        ctx_nv = SharedContext()  # Defaults: Dhaka, Bangladesh -> Hamburg, Germany · Non-Veg
        with patch("modules.safe_food.log_error"):
            resp_nv, source_nv = fetch_local_cuisine_with_fallback(
                ctx_nv,
                loved_dishes=["Old Dhaka Chicken Tehari"],
                disliked_dishes=["Dhaka Chicken Bhuna"],
                service=service,
            )
        self.assertEqual(source_nv, "fallback")
        self.assertEqual(len(resp_nv.dishes), 5)
        self.assertEqual(resp_nv.dishes[0].name, "Old Dhaka Chicken Tehari")
        self.assertEqual(resp_nv.dishes[-1].name, "Dhaka Chicken Bhuna")
        for d in resp_nv.dishes:
            self.assertGreaterEqual(len(d.ingredient_details), 4)
            for item in d.ingredient_details:
                self.assertTrue(item.name and item.local_name and item.source)

        ctx_v = SharedContext(diet="Veg")
        with patch("modules.safe_food.log_error"):
            resp_v, source_v = fetch_local_cuisine_with_fallback(ctx_v, [], [], service)
        self.assertEqual(source_v, "fallback")
        self.assertTrue(all(d.diet == "Veg" for d in resp_v.dishes))
        self.assertTrue(all(len(d.ingredient_details) >= 4 for d in resp_v.dishes))

    def test_default_sqlite_store_persists_and_deletes_cleanly(self) -> None:
        """SQLiteStateStore creates directories, persists USR account, and deletes on erasure."""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "nested" / "civicassistant_local.db"
            store = SQLiteStateStore(db_path)
            uid, _ = create_pseudonymous_account("2468", store=store)
            self.assertTrue(db_path.is_file())
            self.assertIsNotNone(authenticate_account(uid, "2468", store))
            self.assertTrue(store.delete_account(uid))
            self.assertIsNone(authenticate_account(uid, "2468", store))

    def test_e2e_page1_user_data_first_then_all_modules_work(self) -> None:
        """Verify Page 1 collects user city/diet first, then unlocks M1, M2, and M3 cleanly."""
        from streamlit.testing.v1 import AppTest

        root = Path(__file__).resolve().parent.parent
        at = AppTest.from_file(str(root / "app.py"), default_timeout=15).run()
        self.assertFalse(at.exception)
        self.assertFalse(at.session_state["onboarding_completed"])

        # Page 1 has user city/diet inputs right on the welcome page before entering modules
        at.text_input(key="onboard_current_city").set_value("Munich").run()
        at.button(key="onboard_skip_btn").click().run()
        self.assertFalse(at.exception)
        self.assertTrue(at.session_state["onboarding_completed"])
        self.assertTrue(at.session_state["context_confirmed"])
        self.assertEqual(at.session_state["user_state"].context.current_city, "Munich")

        # Switch to Cultural Cues: directly unlocked with user's Page 1 city ("Munich")
        at.button(key="sidebar_nav_cues").click().run()
        self.assertFalse(at.exception)
        self.assertIn("Munich", at.button(key="cues_load_btn").label)

        # Switch to Safe Food Advice: directly unlocked
        at.button(key="sidebar_nav_food").click().run()
        self.assertFalse(at.exception)
        self.assertIsNotNone(at.button(key="food_generate_btn"))

    def test_huggingface_free_model_fallback_invoked_when_gemini_key_missing(self) -> None:
        """Verify Tier 2 Hugging Face free router fallback activates when Gemini is unavailable."""
        from core.fallback_data import get_fallback_cultural_norms

        sample = get_fallback_cultural_norms("Germany", "Hamburg")
        with (
            patch("core.gemini_service.resolve_gemini_api_key", return_value=None),
            patch(
                "core.gemini_service._call_huggingface_structured",
                return_value=(sample, "hf:Qwen/Qwen2.5-7B-Instruct"),
            ) as mock_hf,
        ):
            service = GeminiService(api_key="", hf_token="hf_test_token")
            resp = service.generate_cultural_norms("Germany", "Hamburg")
        mock_hf.assert_called_once()
        self.assertEqual(len(resp.norms), 5)
        self.assertEqual(service.last_model_used, "hf:Qwen/Qwen2.5-7B-Instruct")

    def test_pii_report_lists_each_finding_and_how_it_was_masked(self) -> None:
        """Verify RedactionReport exposes structured findings (Name, Address, IBAN, Email) + manual mask."""
        from core.pii_engine import apply_manual_mask

        report = redact_pii(SAMPLE_M1_RAW_DOCUMENT)
        self.assertGreaterEqual(len(report.findings), 6)
        mapped = {f.masked_as: (f.label, f.original) for f in report.findings}
        self.assertIn("<PERSON_1>", mapped)
        self.assertEqual(mapped["<PERSON_1>"], ("Name", "Rahim Ahmed"))
        self.assertIn("<POSTAL_ADDRESS_1>", mapped)
        self.assertIn("Mönckebergstraße 18", mapped["<POSTAL_ADDRESS_1>"][1])
        self.assertIn("<IBAN_1>", mapped)
        self.assertIn("DE89 3704", mapped["<IBAN_1>"][1])
        self.assertIn("<EMAIL_ADDRESS_1>", mapped)
        self.assertEqual(mapped["<EMAIL_ADDRESS_1>"], ("Email", "rahim.ahmed@example.de"))

        # Interactive manual mask adds custom finding cleanly
        updated_report, updated_text, changed = apply_manual_mask(
            report, report.redacted_text, "Hamburg-Mitte"
        )
        self.assertTrue(changed)
        self.assertIn("<CUSTOM_1>", updated_text)
        self.assertEqual(updated_report.findings[-1].original, "Hamburg-Mitte")
        self.assertEqual(updated_report.findings[-1].masked_as, "<CUSTOM_1>")

    def test_unlabeled_german_id_and_svnr_like_0_970198_A_235_are_masked_and_blocked(self) -> None:
        """Verify unlabeled German SVNR (`0 970198 A 235`), MRZ lines, Geburtsort & Nationalität are masked."""
        from core.pii_engine import detect_residual_pii

        id_doc = (
            "Deutsche Rentenversicherung\n"
            "0 970198 A 235\n"
            "Geburtsort: Dhaka\n"
            "Staatsangehörigkeit: Bangladeschisch\n"
            "IDD<<L01X00T471<<<<<<<<<<<<<<<\n"
        )
        # Firewall MUST block raw SVNR before any outbound call
        self.assertIn("SOCIAL_SECURITY", detect_residual_pii("0 970198 A 235"))

        report = redact_pii(id_doc)
        self.assertNotIn("0 970198 A 235", report.redacted_text)
        self.assertNotIn("Dhaka", report.redacted_text)
        self.assertNotIn("Bangladeschisch", report.redacted_text)
        self.assertNotIn("IDD<<L01X00T471", report.redacted_text)
        self.assertIn("<SOCIAL_SECURITY_1>", report.redacted_text)
        self.assertIn("<BIRTH_PLACE_1>", report.redacted_text)
        self.assertIn("<NATIONALITY_1>", report.redacted_text)
        self.assertEqual(detect_residual_pii(report.redacted_text), [])

    def test_gamification_xp_levels_and_sidebar_usage_stats(self) -> None:
        """Verify separate per-page XP/progress calculations never mix across modules."""
        from core.fallback_data import (
            get_fallback_action_plan,
            get_fallback_cuisine,
            get_fallback_cultural_norms,
        )
        from core.gamification import (
            compute_cues_progress,
            compute_food_progress,
            compute_letters_progress,
        )
        from core.models import UserState

        state = UserState()
        # Completing M2 Cues must NOT affect Letters or Food calculations
        state.m2_norms = get_fallback_cultural_norms("Germany", "Hamburg").norms
        state.m2_learned_ids = ["norm_1", "norm_2", "norm_3"]
        self.assertEqual(compute_letters_progress(state).xp, 0)
        self.assertEqual(compute_food_progress(state).xp, 0)
        self.assertEqual(compute_cues_progress(state).xp, 60)
        self.assertEqual(compute_cues_progress(state).pct, 60)

        # Now add Letters & Food progress independently
        state.m1_action_steps = get_fallback_action_plan("Hamburg", "Germany").steps
        state.m1_completed_steps = [1, 2]
        state.m3_dishes = get_fallback_cuisine(state.context).dishes
        state.m3_tried_ids = [state.m3_dishes[0].id]
        state.m3_favorites = [state.m3_dishes[0]]

        self.assertEqual(compute_letters_progress(state).xp, 70)   # 20 + 2*25
        self.assertEqual(compute_cues_progress(state).xp, 60)      # 3*20
        self.assertEqual(compute_food_progress(state).xp, 25)      # 1*15 + 1*10

    def test_figma_prototype_flows_txt_ocr_label_translation_and_bottom_nav(self) -> None:
        """Verify Figma MVP flows: TXT extraction, Food label translation, and 4-pill bottom nav."""
        from streamlit.testing.v1 import AppTest

        from core.pii_engine import extract_text_ram_only
        from modules.safe_food import translate_food_label_with_fallback

        txt_res = extract_text_ram_only(
            "Linsensuppe. Zutaten: Rote Linsen, Sellerie.".encode("utf-8"),
            "label.txt",
        )
        self.assertEqual(txt_res.method, "text")
        self.assertTrue(txt_res.raw_bytes_wiped)

        with patch("modules.safe_food.log_error"):
            tr, src = translate_food_label_with_fallback(txt_res.text, self._failing_service())
        self.assertEqual(src, "fallback")
        self.assertIn("celery", " ".join(tr.allergens).lower())

        root = Path(__file__).resolve().parent.parent
        at = AppTest.from_file(str(root / "app.py"), default_timeout=15).run()
        self.assertFalse(at.exception)
        # Figma Home -> Letters (default File upload) -> Camera permission gate -> Sample Letter -> Gate Unlock
        at.button(key="onboard_skip_btn").click().run()
        self.assertFalse(at.exception)
        self.assertEqual(at.session_state["letter_input_mode"], "file")
        self.assertFalse(at.session_state["letter_camera_allowed"])
        at.button(key="letter_mode_camera_btn").click().run()
        self.assertFalse(at.exception)
        self.assertFalse(at.session_state["letter_camera_allowed"])
        self.assertIsNotNone(at.button(key="letter_allow_camera_btn"))
        at.button(key="letter_allow_camera_btn").click().run()
        self.assertFalse(at.exception)
        self.assertTrue(at.session_state["letter_camera_allowed"])
        at.button(key="letter_mode_file_btn").click().run()
        self.assertFalse(at.exception)
        self.assertFalse(at.session_state["letter_camera_allowed"])
        at.button(key="letter_load_sample_btn").click().run()
        self.assertFalse(at.exception)
        at.checkbox(key="letter_gate_approval_checkbox").check().run()
        self.assertFalse(at.exception)
        at.button(key="bottom_nav_food").click().run()
        self.assertFalse(at.exception)
        self.assertEqual(at.session_state["food_scan_mode"], "file")
        self.assertFalse(at.session_state["food_camera_allowed"])
        at.button(key="food_scan_mode_camera_btn").click().run()
        self.assertFalse(at.exception)
        self.assertIsNotNone(at.button(key="food_allow_camera_btn"))
        at.button(key="food_sample_label_btn").click().run()
        self.assertFalse(at.exception)
        at.button(key="food_clear_translation_btn").click().run()
        self.assertFalse(at.exception)
        at.button(key="bottom_nav_cues").click().run()
        self.assertFalse(at.exception)
        at.button(key="bottom_nav_home").click().run()
        self.assertFalse(at.exception)
        self.assertFalse(at.session_state["onboarding_completed"])


if __name__ == "__main__":
    unittest.main()
