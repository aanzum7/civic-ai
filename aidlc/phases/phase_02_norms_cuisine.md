# Phase 2 — M2 Cultural Norms & M3 Local Cuisine (`P2`)

**PRD Milestone:** Phase 2 (`core/models.py`, `core/gemini_service.py`, `modules/cultural_cues.py`, `modules/safe_food.py`)  
**Enforced GDPR Articles:** Art. 5(1)(b), Art. 5(1)(c), Art. 13(1)(c), Art. 32(1), Art. 44–46

---

## Task `P2.T1`: Domain Schemas & Gemini AI Gateway (`core/models.py`, `core/gemini_service.py`)

### Subtask `P2.T1.ST1`: Data-Minimized Context & Gemini Free-Tier Service

| Step ID | Atomic Step Description | Deliverable | Check Test | Status |
| --- | --- | --- | --- | --- |
| `P2.T1.ST1.S1` | Define Pydantic `SharedContext` accepting strictly `origin_country`, `origin_city`, `current_country`, `current_city`, and `diet` (`Veg`/`Non-Veg`) (Art. 5(1)(c)) | `core/models.py` | `tests.test_phase2_norms_cuisine.TestPhase2NormsCuisine.test_p2_t1_st1_s1_shared_context_minimization` | `[OK]` |
| `P2.T1.ST1.S2` | Implement `GeminiService` using `gemini-3.5-flash-lite` (M1) & `gemini-3.8-flash` (M2/M3) with structured JSON schemas and HTTP 429 exponential backoff retry | `core/gemini_service.py` | `tests.test_phase2_norms_cuisine.TestPhase2NormsCuisine.test_p2_t1_st1_s2_gemini_models_and_429_retry` | `[OK]` |

---

## Task `P2.T2`: Module 2 — Top 5 Local Cultural Norms (`modules/cultural_cues.py`)

### Subtask `P2.T2.ST1`: Cached Norm Generation & Readiness Tracker

| Step ID | Atomic Step Description | Deliverable | Check Test | Status |
| --- | --- | --- | --- | --- |
| `P2.T2.ST1.S1` | Generate cached (`ttl=86400`) Top 5 cultural/civic norms containing `title`, `why_it_matters`, `do_tip`, and `dont_tip` | `modules/cultural_cues.py` | `tests.test_phase2_norms_cuisine.TestPhase2NormsCuisine.test_p2_t2_st1_s1_cultural_norms_structure` | `[OK]` |
| `P2.T2.ST1.S2` | Implement `"Learned / Check Yes"` state tracking computing accurate `0/5` to `5/5` readiness ratio | `modules/cultural_cues.py` | `tests.test_phase2_norms_cuisine.TestPhase2NormsCuisine.test_p2_t2_st1_s2_norms_readiness_progress` | `[OK]` |

---

## Task `P2.T3`: Module 3 — Local-Ingredient Home Cuisine Finder (`modules/safe_food.py`)

### Subtask `P2.T3.ST1`: Local Supermarket Mapping, Substitutions & Feedback Loop

| Step ID | Atomic Step Description | Deliverable | Check Test | Status |
| --- | --- | --- | --- | --- |
| `P2.T3.ST1.S1` | Generate Top 5 origin dishes mapped to local supermarket ingredients & smart local substitutions filtered by `diet` | `modules/safe_food.py` | `tests.test_phase2_norms_cuisine.TestPhase2NormsCuisine.test_p2_t3_st1_s1_cuisine_dishes_and_substitutions` | `[OK]` |
| `P2.T3.ST1.S2` | Implement `"Tried It"` (`X/5`), `"Love This" / "Not For Me"` feedback refinement state, and `"Add to Favorites"` collection | `modules/safe_food.py` | `tests.test_phase2_norms_cuisine.TestPhase2NormsCuisine.test_p2_t3_st1_s2_cuisine_tried_feedback_favorites` | `[OK]` |
