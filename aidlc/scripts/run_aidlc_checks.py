"""AIDLC Automated Step-Gate Runner for CivicAssistant.

Executes every Phase -> Task -> Subtask -> Step check test individually, prints a
structured audit report, and optionally updates `[PENDING]` / `[FAILED]` -> `[OK]`
markers inside `aidlc/phases/*.md` and `aidlc/EXECUTION_TRACKER.md`.

Usage:
    python aidlc/scripts/run_aidlc_checks.py
    python aidlc/scripts/run_aidlc_checks.py --phase P1
    python aidlc/scripts/run_aidlc_checks.py --sync-docs
"""

from __future__ import annotations

import argparse
import io
import re
import sys
import unittest
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


@dataclass(frozen=True)
class AIDLCStepSpec:
    phase: str
    task: str
    subtask: str
    step_id: str
    test_path: str
    phase_doc: str


AIDLC_STEPS: list[AIDLCStepSpec] = [
    # Phase 0 — Foundation & Skeleton
    AIDLCStepSpec("P0", "P0.T1", "P0.T1.ST1", "P0.T1.ST1.S1", "tests.test_aidlc_phase0_foundation.TestPhase0Foundation.test_p0_t1_st1_s1_prd_present_and_complete", "aidlc/phases/phase_00_foundation.md"),
    AIDLCStepSpec("P0", "P0.T1", "P0.T1.ST1", "P0.T1.ST1.S2", "tests.test_aidlc_phase0_foundation.TestPhase0Foundation.test_p0_t1_st1_s2_technical_docs_complete", "aidlc/phases/phase_00_foundation.md"),
    AIDLCStepSpec("P0", "P0.T2", "P0.T2.ST1", "P0.T2.ST1.S1", "tests.test_aidlc_phase0_foundation.TestPhase0Foundation.test_p0_t2_st1_s1_skeleton_files_exist", "aidlc/phases/phase_00_foundation.md"),
    AIDLCStepSpec("P0", "P0.T2", "P0.T2.ST1", "P0.T2.ST1.S2", "tests.test_aidlc_phase0_foundation.TestPhase0Foundation.test_p0_t2_st1_s2_streamlit_config_limits", "aidlc/phases/phase_00_foundation.md"),
    # Phase 1 — GDPR Core, Auth & Rights Drawer
    AIDLCStepSpec("P1", "P1.T1", "P1.T1.ST1", "P1.T1.ST1.S1", "tests.test_phase1_gdpr_auth.TestPhase1GDPRAuth.test_p1_t1_st1_s1_all_seven_gdpr_steps_defined", "aidlc/phases/phase_01_gdpr_core_auth.md"),
    AIDLCStepSpec("P1", "P1.T1", "P1.T1.ST1", "P1.T1.ST1.S2", "tests.test_phase1_gdpr_auth.TestPhase1GDPRAuth.test_p1_t1_st1_s2_global_status_header_modes", "aidlc/phases/phase_01_gdpr_core_auth.md"),
    AIDLCStepSpec("P1", "P1.T2", "P1.T2.ST1", "P1.T2.ST1.S1", "tests.test_phase1_gdpr_auth.TestPhase1GDPRAuth.test_p1_t2_st1_s1_guest_mode_default", "aidlc/phases/phase_01_gdpr_core_auth.md"),
    AIDLCStepSpec("P1", "P1.T2", "P1.T2.ST1", "P1.T2.ST1.S2", "tests.test_phase1_gdpr_auth.TestPhase1GDPRAuth.test_p1_t2_st1_s2_pseudonymous_id_format", "aidlc/phases/phase_01_gdpr_core_auth.md"),
    AIDLCStepSpec("P1", "P1.T2", "P1.T2.ST2", "P1.T2.ST2.S1", "tests.test_phase1_gdpr_auth.TestPhase1GDPRAuth.test_p1_t2_st2_s1_pin_validation_rules", "aidlc/phases/phase_01_gdpr_core_auth.md"),
    AIDLCStepSpec("P1", "P1.T2", "P1.T2.ST2", "P1.T2.ST2.S2", "tests.test_phase1_gdpr_auth.TestPhase1GDPRAuth.test_p1_t2_st2_s2_pbkdf2_hash_and_verify", "aidlc/phases/phase_01_gdpr_core_auth.md"),
    AIDLCStepSpec("P1", "P1.T3", "P1.T3.ST1", "P1.T3.ST1.S1", "tests.test_phase1_gdpr_auth.TestPhase1GDPRAuth.test_p1_t3_st1_s1_art15_art20_export_import", "aidlc/phases/phase_01_gdpr_core_auth.md"),
    AIDLCStepSpec("P1", "P1.T3", "P1.T3.ST1", "P1.T3.ST1.S2", "tests.test_phase1_gdpr_auth.TestPhase1GDPRAuth.test_p1_t3_st1_s2_art17_complete_purge", "aidlc/phases/phase_01_gdpr_core_auth.md"),
    AIDLCStepSpec("P1", "P1.T3", "P1.T3.ST2", "P1.T3.ST2.S1", "tests.test_phase1_gdpr_auth.TestPhase1GDPRAuth.test_p1_t3_st2_s1_apptest_home_and_rights_drawer", "aidlc/phases/phase_01_gdpr_core_auth.md"),
    # Phase 2 — M2 Cultural Norms & M3 Local Cuisine
    AIDLCStepSpec("P2", "P2.T1", "P2.T1.ST1", "P2.T1.ST1.S1", "tests.test_phase2_norms_cuisine.TestPhase2NormsCuisine.test_p2_t1_st1_s1_shared_context_minimization", "aidlc/phases/phase_02_norms_cuisine.md"),
    AIDLCStepSpec("P2", "P2.T1", "P2.T1.ST1", "P2.T1.ST1.S2", "tests.test_phase2_norms_cuisine.TestPhase2NormsCuisine.test_p2_t1_st1_s2_gemini_models_and_429_retry", "aidlc/phases/phase_02_norms_cuisine.md"),
    AIDLCStepSpec("P2", "P2.T2", "P2.T2.ST1", "P2.T2.ST1.S1", "tests.test_phase2_norms_cuisine.TestPhase2NormsCuisine.test_p2_t2_st1_s1_cultural_norms_structure", "aidlc/phases/phase_02_norms_cuisine.md"),
    AIDLCStepSpec("P2", "P2.T2", "P2.T2.ST1", "P2.T2.ST1.S2", "tests.test_phase2_norms_cuisine.TestPhase2NormsCuisine.test_p2_t2_st1_s2_norms_readiness_progress", "aidlc/phases/phase_02_norms_cuisine.md"),
    AIDLCStepSpec("P2", "P2.T3", "P2.T3.ST1", "P2.T3.ST1.S1", "tests.test_phase2_norms_cuisine.TestPhase2NormsCuisine.test_p2_t3_st1_s1_cuisine_dishes_and_substitutions", "aidlc/phases/phase_02_norms_cuisine.md"),
    AIDLCStepSpec("P2", "P2.T3", "P2.T3.ST1", "P2.T3.ST1.S2", "tests.test_phase2_norms_cuisine.TestPhase2NormsCuisine.test_p2_t3_st1_s2_cuisine_tried_feedback_favorites", "aidlc/phases/phase_02_norms_cuisine.md"),
    # Phase 3 — M1 RAM-Only OCR & Mandatory PII Gate
    AIDLCStepSpec("P3", "P3.T1", "P3.T1.ST1", "P3.T1.ST1.S1", "tests.test_phase3_ocr_pii_gate.TestPhase3OCRPII.test_p3_t1_st1_s1_ram_only_pdf_extraction_no_disk", "aidlc/phases/phase_03_m1_ocr_pii_gate.md"),
    AIDLCStepSpec("P3", "P3.T1", "P3.T1.ST1", "P3.T1.ST1.S2", "tests.test_phase3_ocr_pii_gate.TestPhase3OCRPII.test_p3_t1_st1_s2_uploaded_bytes_wiped", "aidlc/phases/phase_03_m1_ocr_pii_gate.md"),
    AIDLCStepSpec("P3", "P3.T2", "P3.T2.ST1", "P3.T2.ST1.S1", "tests.test_phase3_ocr_pii_gate.TestPhase3OCRPII.test_p3_t2_st1_s1_pii_tokenization_all_entities", "aidlc/phases/phase_03_m1_ocr_pii_gate.md"),
    AIDLCStepSpec("P3", "P3.T2", "P3.T2.ST1", "P3.T2.ST1.S2", "tests.test_phase3_ocr_pii_gate.TestPhase3OCRPII.test_p3_t2_st1_s2_redaction_summary_and_consistency", "aidlc/phases/phase_03_m1_ocr_pii_gate.md"),
    AIDLCStepSpec("P3", "P3.T3", "P3.T3.ST1", "P3.T3.ST1.S1", "tests.test_phase3_ocr_pii_gate.TestPhase3OCRPII.test_p3_t3_st1_s1_mandatory_pii_audit_gate", "aidlc/phases/phase_03_m1_ocr_pii_gate.md"),
    AIDLCStepSpec("P3", "P3.T3", "P3.T3.ST1", "P3.T3.ST1.S2", "tests.test_phase3_ocr_pii_gate.TestPhase3OCRPII.test_p3_t3_st1_s2_action_cards_and_progress", "aidlc/phases/phase_03_m1_ocr_pii_gate.md"),
    # Phase 4 — Verification, Privacy Audit & Deployment
    AIDLCStepSpec("P4", "P4.T1", "P4.T1.ST1", "P4.T1.ST1.S1", "tests.test_phase4_compliance_deploy.TestPhase4ComplianceDeploy.test_p4_t1_st1_s1_outbound_pii_firewall_blocks_leaks", "aidlc/phases/phase_04_verification_deploy.md"),
    AIDLCStepSpec("P4", "P4.T1", "P4.T1.ST1", "P4.T1.ST1.S2", "tests.test_phase4_compliance_deploy.TestPhase4ComplianceDeploy.test_p4_t1_st1_s2_memory_budget_under_450mb", "aidlc/phases/phase_04_verification_deploy.md"),
    AIDLCStepSpec("P4", "P4.T2", "P4.T2.ST1", "P4.T2.ST1.S1", "tests.test_phase4_compliance_deploy.TestPhase4ComplianceDeploy.test_p4_t2_st1_s1_e2e_streamlit_apptest_smoke", "aidlc/phases/phase_04_verification_deploy.md"),
    AIDLCStepSpec("P4", "P4.T2", "P4.T2.ST1", "P4.T2.ST1.S2", "tests.test_phase4_compliance_deploy.TestPhase4ComplianceDeploy.test_p4_t2_st1_s2_deployment_and_code_hygiene", "aidlc/phases/phase_04_verification_deploy.md"),
]


def run_single_step(spec: AIDLCStepSpec) -> tuple[bool, str]:
    """Run one atomic AIDLC step check test and return `(passed, detail)`."""
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromName(spec.test_path)
    stream = io.StringIO()
    runner = unittest.TextTestRunner(stream=stream, verbosity=1)
    result = runner.run(suite)
    passed = result.wasSuccessful() and result.testsRun == 1
    return passed, stream.getvalue().strip()


def sync_phase_markdown(results: dict[str, bool]) -> None:
    """Update status badges inside `aidlc/phases/*.md` and `aidlc/EXECUTION_TRACKER.md`."""
    docs_by_path: dict[Path, list[AIDLCStepSpec]] = {}
    for spec in AIDLC_STEPS:
        docs_by_path.setdefault(ROOT / spec.phase_doc, []).append(spec)

    for doc_path, specs in docs_by_path.items():
        text = doc_path.read_text(encoding="utf-8")
        for spec in specs:
            if spec.step_id not in results:
                continue
            badge = "`[OK]`" if results[spec.step_id] else "`[FAILED]`"
            pattern = re.compile(
                rf"(\|\s*`{re.escape(spec.step_id)}`\s*\|[^\n]*\|\s*)`\[[A-Z_]+\]`(\s*\|)"
            )
            text = pattern.sub(rf"\g<1>{badge}\g<2>", text)
        doc_path.write_text(text, encoding="utf-8")

    # Regenerate EXECUTION_TRACKER.md summary counts cleanly
    phase_meta = [
        ("P0", "AIDLC Foundation & Product Skeleton", "phases/phase_00_foundation.md"),
        ("P1", "GDPR Core, Auth & Rights Drawer", "phases/phase_01_gdpr_core_auth.md"),
        ("P2", "M2 Cultural Norms & M3 Local Cuisine", "phases/phase_02_norms_cuisine.md"),
        ("P3", "M1 RAM-Only OCR & Mandatory PII Gate", "phases/phase_03_m1_ocr_pii_gate.md"),
        ("P4", "Verification, Privacy Audit & Deployment", "phases/phase_04_verification_deploy.md"),
    ]
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    rows: list[str] = []
    total_tasks = 0
    total_subtasks = 0
    total_steps = 0
    total_passed = 0

    for phase_id, name, rel_link in phase_meta:
        p_specs = [s for s in AIDLC_STEPS if s.phase == phase_id]
        t_cnt = len({s.task for s in p_specs})
        st_cnt = len({s.subtask for s in p_specs})
        step_cnt = len(p_specs)
        passed_cnt = sum(1 for s in p_specs if results.get(s.step_id, False))
        status = "`[OK]`" if passed_cnt == step_cnt else "`[FAILED]`"
        rows.append(
            f"| **{phase_id}** | {name} | {t_cnt} | {st_cnt} | {step_cnt} | "
            f"{passed_cnt} / {step_cnt} | {status} | [{Path(rel_link).name}]({rel_link}) |"
        )
        total_tasks += t_cnt
        total_subtasks += st_cnt
        total_steps += step_cnt
        total_passed += passed_cnt

    overall_status = "`[OK]`" if total_passed == total_steps else "`[FAILED]`"
    tracker_md = (
        "# CivicAssistant — AIDLC Master Execution Tracker\n\n"
        "**Product:** CivicAssistant (PRD v4.0 — GDPR-by-Design)  \n"
        "**Verification Gate Runner:** `python aidlc/scripts/run_aidlc_checks.py --sync-docs`  \n"
        f"**Last Audit Run:** `{now_iso}`\n\n"
        "---\n\n"
        "## Phase Summary Dashboard\n\n"
        "| Phase | Name | Tasks | Subtasks | Atomic Steps | Passed | Status | Plan File |\n"
        "| --- | --- | --- | --- | --- | --- | --- | --- |\n"
        + "\n".join(rows)
        + f"\n| **TOTAL** | **All Phases** | **{total_tasks}** | **{total_subtasks}** | "
        f"**{total_steps}** | **{total_passed} / {total_steps}** | {overall_status} | — |\n"
    )
    (ROOT / "aidlc" / "EXECUTION_TRACKER.md").write_text(tracker_md, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Run CivicAssistant AIDLC step check tests.")
    parser.add_argument("--phase", help="Optional phase filter (e.g., P0, P1, P2, P3, P4)")
    parser.add_argument(
        "--sync-docs",
        action="store_true",
        help="Update [OK]/[FAILED] badges in aidlc/phases/*.md and aidlc/EXECUTION_TRACKER.md",
    )
    args = parser.parse_args()

    selected = [
        spec for spec in AIDLC_STEPS if not args.phase or spec.phase == args.phase.upper()
    ]
    if not selected:
        print(f"No AIDLC steps matched phase filter: {args.phase}")
        return 1

    results: dict[str, bool] = {}
    failures: list[tuple[AIDLCStepSpec, str]] = []

    print("=" * 78)
    print("CivicAssistant AIDLC Step-Gate Verification Report")
    print("=" * 78)
    for spec in selected:
        passed, detail = run_single_step(spec)
        results[spec.step_id] = passed
        badge = "[OK]" if passed else "[FAILED]"
        print(f"{badge:8s} | {spec.phase} | {spec.step_id:14s} | {spec.test_path.rsplit('.', 1)[-1]}")
        if not passed:
            failures.append((spec, detail))

    print("=" * 78)
    passed_count = sum(1 for ok in results.values() if ok)
    print(f"Summary: {passed_count}/{len(selected)} atomic steps verified OK.")

    if args.sync_docs and not args.phase:
        sync_phase_markdown(results)
        print("Synced [OK]/[FAILED] markers into aidlc/phases/*.md and aidlc/EXECUTION_TRACKER.md.")

    if failures:
        print("\nFailure details:")
        for spec, detail in failures:
            print(f"\n--- {spec.step_id} ({spec.test_path}) ---\n{detail}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
