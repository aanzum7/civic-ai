"""AIDLC Phase 1 Step Check Tests — GDPR Core, Auth & Self-Service Rights Drawer."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest

from core.auth_storage import (
    GUEST_USER_ID,
    USER_ID_PATTERN,
    InMemoryStateStore,
    authenticate_account,
    create_pseudonymous_account,
    export_user_data_json,
    generate_pseudonymous_user_id,
    get_accessible_user_data,
    hash_pin,
    import_user_data_json,
    init_session_state,
    purge_user_data,
    validate_pin,
    verify_pin,
)
from core.gdpr_notices import (
    GDPR_STEP_NOTICES,
    format_global_gdpr_status,
    get_notice,
)

ROOT = Path(__file__).resolve().parent.parent


class TestPhase1GDPRAuth(unittest.TestCase):
    """Automated verification gates for Phase 1 (P1.T1, P1.T2, P1.T3)."""

    def test_p1_t1_st1_s1_all_seven_gdpr_steps_defined(self) -> None:
        """Step P1.T1.ST1.S1: Verify all 7 user journey steps have notices and GDPR articles."""
        self.assertEqual(set(GDPR_STEP_NOTICES.keys()), {1, 2, 3, 4, 5, 6, 7})
        for step_id in range(1, 8):
            notice = get_notice(step_id)
            self.assertTrue(notice.user_notice)
            self.assertTrue(notice.data_used)
            self.assertTrue(notice.technical_protection)
            self.assertTrue(notice.destination)
            self.assertGreaterEqual(len(notice.articles), 2)

    def test_p1_t1_st1_s2_global_status_header_modes(self) -> None:
        """Step P1.T1.ST1.S2: Verify Global GDPR Status header formats Guest and Tracked modes."""
        guest_banner = format_global_gdpr_status(is_guest=True, user_id=GUEST_USER_ID)
        self.assertIn("GDPR Privacy-by-Design Active", guest_banner)
        self.assertIn("Guest (RAM-Only)", guest_banner)
        self.assertIn("Raw PII Cloud Transmission: BLOCKED", guest_banner)

        tracked_banner = format_global_gdpr_status(is_guest=False, user_id="USR-1A2B-3C4D")
        self.assertIn("Pseudonymous ID (USR-1A2B-3C4D)", tracked_banner)
        self.assertIn("Raw PII Cloud Transmission: BLOCKED", tracked_banner)

    def test_p1_t2_st1_s1_guest_mode_default(self) -> None:
        """Step P1.T2.ST1.S1: Verify default session initializes in Guest Mode (Art. 25(2), 11)."""
        session: dict = {}
        state = init_session_state(session)
        self.assertTrue(state.is_guest)
        self.assertEqual(state.user_id, GUEST_USER_ID)
        self.assertTrue(session["is_guest"])
        self.assertEqual(session["user_id"], GUEST_USER_ID)

    def test_p1_t2_st1_s2_pseudonymous_id_format(self) -> None:
        """Step P1.T2.ST1.S2: Verify generated pseudonymous IDs match USR-XXXX-XXXX (Art. 4(5))."""
        generated = {generate_pseudonymous_user_id() for _ in range(25)}
        self.assertEqual(len(generated), 25, "Generated USR IDs should be unique.")
        for uid in generated:
            self.assertRegex(uid, USER_ID_PATTERN)

    def test_p1_t2_st2_s1_pin_validation_rules(self) -> None:
        """Step P1.T2.ST2.S1: Enforce strict 4-digit numeric PIN validation."""
        for valid in ("0000", "1234", "9999", "0427"):
            self.assertTrue(validate_pin(valid))
        for invalid in ("", "123", "12345", "12a4", "abcd", "12 4", None):
            self.assertFalse(validate_pin(invalid))  # type: ignore[arg-type]

    def test_p1_t2_st2_s2_pbkdf2_hash_and_verify(self) -> None:
        """Step P1.T2.ST2.S2: Verify PBKDF2-HMAC-SHA256 salting, hashing & constant-time check."""
        salt1, hash1 = hash_pin("2468")
        salt2, hash2 = hash_pin("2468")
        self.assertEqual(len(bytes.fromhex(salt1)), 16)
        self.assertNotEqual(salt1, salt2, "Each account must get a fresh random salt.")
        self.assertNotEqual(hash1, hash2, "Same PIN with different salts must produce different hashes.")
        self.assertNotIn("2468", hash1)

        self.assertTrue(verify_pin("2468", salt1, hash1))
        self.assertFalse(verify_pin("2469", salt1, hash1))
        self.assertFalse(verify_pin("abcd", salt1, hash1))

    def test_p1_t3_st1_s1_art15_art20_export_import(self) -> None:
        """Step P1.T3.ST1.S1: Verify Art. 15 inspection & Art. 20 portable JSON exclude hashes."""
        store = InMemoryStateStore()
        uid, state = create_pseudonymous_account("4815", store=store)
        state.context.current_city = "Munich"
        store.update_state(uid, state)

        accessible = get_accessible_user_data(state)
        self.assertEqual(accessible["user_id"], uid)
        self.assertEqual(accessible["context"]["current_city"], "Munich")
        self.assertNotIn("pin_hash", accessible)
        self.assertNotIn("pin_salt", accessible)

        exported_json = export_user_data_json(state)
        parsed = json.loads(exported_json)
        self.assertEqual(parsed["schema_version"], "4.0")
        self.assertNotIn("4815", exported_json)

        restored = import_user_data_json(exported_json)
        self.assertEqual(restored.user_id, uid)
        self.assertEqual(restored.context.current_city, "Munich")

    def test_p1_t3_st1_s2_art17_complete_purge(self) -> None:
        """Step P1.T3.ST1.S2: Verify Art. 17 purge wipes DB record and resets session to Guest."""
        store = InMemoryStateStore()
        uid, state = create_pseudonymous_account("7777", store=store)
        self.assertIsNotNone(authenticate_account(uid, "7777", store))

        session: dict = {
            "user_state": state,
            "is_guest": False,
            "user_id": uid,
            "m1_edited_redacted_text": "Redacted <PERSON_1>",
            "m1_redaction_approved": True,
        }
        fresh = purge_user_data(session, store=store)

        self.assertTrue(fresh.is_guest)
        self.assertEqual(fresh.user_id, GUEST_USER_ID)
        self.assertIsNone(store.get_account(uid))
        self.assertIsNone(authenticate_account(uid, "7777", store))
        self.assertEqual(session["m1_edited_redacted_text"], "")
        self.assertFalse(session["m1_redaction_approved"])

    def test_p1_t3_st2_s1_apptest_home_and_rights_drawer(self) -> None:
        """Step P1.T3.ST2.S1: Verify app.py renders cleanly via AppTest with Guest & GDPR Privacy tab."""
        at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=15).run()
        self.assertFalse(at.exception, f"Unexpected Streamlit exception: {at.exception}")
        self.assertTrue(at.session_state["is_guest"])
        self.assertEqual(at.session_state["user_id"], GUEST_USER_ID)
        self.assertEqual(len(at.sidebar), 0, "Sidebar must not be rendered in Figma UI.")

        # Navigate directly to Privacy tab via 5-pill top bar and verify live GDPR status
        at.button(key="top_nav_privacy").click().run()
        self.assertFalse(at.exception, f"Privacy tab render failed: {at.exception}")
        captions = " ".join(c.value for c in at.caption)
        self.assertIn("GDPR Privacy-by-Design Active", captions)
        self.assertIn("Guest (RAM-Only)", captions)
        self.assertIn("Raw PII Cloud Transmission: BLOCKED", captions)


if __name__ == "__main__":
    unittest.main()
