# Phase 4 — Verification, Privacy Audit & Free Cloud Deployment (`P4`)

**PRD Milestone:** Phase 4 (RAM < 450 MB, Outbound Zero-Raw-PII Audit, Streamlit Community Cloud Readiness)  
**Enforced GDPR Articles:** Art. 25, Art. 32, Art. 44–46

---

## Task `P4.T1`: Outbound Zero-Raw-PII Firewall & Memory Budget Audit

### Subtask `P4.T1.ST1`: Payload Inspection & RSS Budget Check

| Step ID | Atomic Step Description | Deliverable | Check Test | Status |
| --- | --- | --- | --- | --- |
| `P4.T1.ST1.S1` | Verify `GeminiService` outbound PII firewall raises `PIILeakGuardError` on any unmasked IBAN, email, Steuer-ID, or phone before any network call (Art. 44–46) | `core/gemini_service.py` | `tests.test_phase4_compliance_deploy.TestPhase4ComplianceDeploy.test_p4_t1_st1_s1_outbound_pii_firewall_blocks_leaks` | `[OK]` |
| `P4.T1.ST1.S2` | Verify application process RSS stays safely under 450 MB memory budget | Runtime audit | `tests.test_phase4_compliance_deploy.TestPhase4ComplianceDeploy.test_p4_t1_st1_s2_memory_budget_under_450mb` | `[OK]` |

---

## Task `P4.T2`: End-to-End Streamlit Verification & Deployment Hygiene

### Subtask `P4.T2.ST1`: Headless AppTest Smoke & Cloud Config Hygiene

| Step ID | Atomic Step Description | Deliverable | Check Test | Status |
| --- | --- | --- | --- | --- |
| `P4.T2.ST1.S1` | Run full headless `st.testing.v1.AppTest` across onboarding, shared context, M1/M2/M3 views, and Art. 17 purge with zero exceptions | `app.py` | `tests.test_phase4_compliance_deploy.TestPhase4ComplianceDeploy.test_p4_t2_st1_s1_e2e_streamlit_apptest_smoke` | `[OK]` |
| `P4.T2.ST1.S2` | Verify zero hardcoded secrets, `.gitignore` protects `.streamlit/secrets.toml`, and codebase uses modern Streamlit APIs (`>= 1.57`, no deprecated `use_container_width`) | Repo audit | `tests.test_phase4_compliance_deploy.TestPhase4ComplianceDeploy.test_p4_t2_st1_s2_deployment_and_code_hygiene` | `[OK]` |
