# Phase 3 — M1 RAM-Only OCR & Mandatory PII Gate (`P3`)

**PRD Milestone:** Phase 3 (`core/pii_engine.py`, `modules/letter_guide.py`)  
**Enforced GDPR Articles:** Art. 4(5), Art. 5(1)(e), Art. 5(1)(f), Art. 12(1), Art. 25(1), Art. 32

---

## Task `P3.T1`: RAM-Only Document Extraction (`core/pii_engine.py`)

### Subtask `P3.T1.ST1`: In-Memory PDF & Image OCR + Immediate Byte Wipe

| Step ID | Atomic Step Description | Deliverable | Check Test | Status |
| --- | --- | --- | --- | --- |
| `P3.T1.ST1.S1` | Extract text from `.pdf` via `pymupdf.open(stream=...)`, `.txt` via UTF-8 decode, and images via `RapidOCR` strictly inside RAM without writing temp files to disk (Art. 5(1)(e)) | `core/pii_engine.py` | `tests.test_phase3_ocr_pii_gate.TestPhase3OCRPII.test_p3_t1_st1_s1_ram_only_pdf_extraction_no_disk` | `[OK]` |
| `P3.T1.ST1.S2` | Explicitly close `io.BytesIO`, delete raw byte references & invoke `gc.collect()` in a `finally:` block returning `raw_bytes_wiped=True` | `core/pii_engine.py` | `tests.test_phase3_ocr_pii_gate.TestPhase3OCRPII.test_p3_t1_st1_s2_uploaded_bytes_wiped` | `[OK]` |

---

## Task `P3.T2`: Local PII Redaction & Tokenization (`core/pii_engine.py`)

### Subtask `P3.T2.ST1`: Presidio + Custom EU/DE Recognizers + Deterministic Tokenization

| Step ID | Atomic Step Description | Deliverable | Check Test | Status |
| --- | --- | --- | --- | --- |
| `P3.T2.ST1.S1` | Mask EU IBAN, German Steuer-ID, passport numbers, emails, phone numbers, postal addresses & person names with indexed `<ENTITY_N>` tokens (Art. 4(5)) | `core/pii_engine.py` | `tests.test_phase3_ocr_pii_gate.TestPhase3OCRPII.test_p3_t2_st1_s1_pii_tokenization_all_entities` | `[OK]` |
| `P3.T2.ST1.S2` | Produce Redaction Summary Pill string (`Masked: ...`) and preserve consistent token IDs for repeated entities | `core/pii_engine.py` | `tests.test_phase3_ocr_pii_gate.TestPhase3OCRPII.test_p3_t2_st1_s2_redaction_summary_and_consistency` | `[OK]` |

---

## Task `P3.T3`: Mandatory Audit Gate & Next Action Cards (`modules/letter_guide.py`)

### Subtask `P3.T3.ST1`: Human Inspection Gate & Action Card Progress Bar

| Step ID | Atomic Step Description | Deliverable | Check Test | Status |
| --- | --- | --- | --- | --- |
| `P3.T3.ST1.S1` | Block M1 Gemini API calls until local PII redaction completes AND user approves the redacted text gate (`can_send_to_gemini()` invariant — Art. 25(1)) | `modules/letter_guide.py` | `tests.test_phase3_ocr_pii_gate.TestPhase3OCRPII.test_p3_t3_st1_s1_mandatory_pii_audit_gate` | `[OK]` |
| `P3.T3.ST1.S2` | Parse `gemini-3.5-flash-lite` structured `ActionPlanResponse` into sequential cards with `Done` checkboxes and `done / total` progress calculation | `modules/letter_guide.py` | `tests.test_phase3_ocr_pii_gate.TestPhase3OCRPII.test_p3_t3_st1_s2_action_cards_and_progress` | `[OK]` |
