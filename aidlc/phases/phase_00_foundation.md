# Phase 0 — AIDLC Foundation & Product Skeleton (`P0`)

**Objective:** Establish authoritative PRD v4.0, technical & GDPR compliance specifications, full repository skeleton, and Streamlit 1.63 configuration limits (`maxUploadSize = 10 MB`).

---

## Task `P0.T1`: Requirements & Technical Specifications

### Subtask `P0.T1.ST1`: PRD & Architecture Documentation

| Step ID | Atomic Step Description | Deliverable | Check Test | Status |
| --- | --- | --- | --- | --- |
| `P0.T1.ST1.S1` | Author `PRD.md` containing full v4.0 scope, Step 1–7 GDPR matrix, M1–M3 specs, free stack & milestones | `PRD.md` | `tests.test_aidlc_phase0_foundation.TestPhase0Foundation.test_p0_t1_st1_s1_prd_present_and_complete` | `[OK]` |
| `P0.T1.ST1.S2` | Author Technical Architecture, Data Contracts & GDPR Compliance Architecture docs | `docs/TECHNICAL_DOCUMENTATION.md`, `docs/DATA_MODELS_AND_CONTRACTS.md`, `docs/GDPR_COMPLIANCE_ARCHITECTURE.md` | `tests.test_aidlc_phase0_foundation.TestPhase0Foundation.test_p0_t1_st1_s2_technical_docs_complete` | `[OK]` |

---

## Task `P0.T2`: Product Skeleton & Runtime Config

### Subtask `P0.T2.ST1`: Repository Layout, Dependencies & Upload Limits

| Step ID | Atomic Step Description | Deliverable | Check Test | Status |
| --- | --- | --- | --- | --- |
| `P0.T2.ST1.S1` | Scaffold full repository skeleton (`app.py`, `core/*`, `modules/*`, `requirements.txt`, `aidlc/*`) | Complete repo tree | `tests.test_aidlc_phase0_foundation.TestPhase0Foundation.test_p0_t2_st1_s1_skeleton_files_exist` | `[OK]` |
| `P0.T2.ST1.S2` | Configure `.streamlit/config.toml` with `maxUploadSize = 10`, `gatherUsageStats = false`, and brand theme | `.streamlit/config.toml` | `tests.test_aidlc_phase0_foundation.TestPhase0Foundation.test_p0_t2_st1_s2_streamlit_config_limits` | `[OK]` |
