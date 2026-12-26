"""AIDLC Phase 2 Step Check Tests — Domain Schemas, Gemini Service, M2 Norms & M3 Cuisine."""

from __future__ import annotations

import unittest
from types import SimpleNamespace

from pydantic import ValidationError

from core.gemini_service import (
    MODEL_M1_DOCUMENT,
    MODEL_M2_NORMS,
    MODEL_M3_CUISINE,
    GeminiService,
)
from core.models import (
    ActionPlanResponse,
    ActionStep,
    CulturalNorm,
    CulturalNormsResponse,
    CuisineResponse,
    DishRecommendation,
    SharedContext,
    UserState,
)
from modules.cultural_cues import compute_norms_readiness
from modules.safe_food import (
    compute_tried_progress,
    record_dish_feedback,
    toggle_favorite_dish,
)


class _FlakyMockModels:
    """Mock `genai.Client().models` simulating 429 rate-limit before succeeding."""

    def __init__(self, fail_times: int, response_obj: object) -> None:
        self.fail_times = fail_times
        self.calls = 0
        self.response_obj = response_obj
        self.last_model: str | None = None

    def generate_content(self, *, model: str, contents: str, config: object) -> object:
        self.calls += 1
        self.last_model = model
        if self.calls <= self.fail_times:
            raise RuntimeError("429 RESOURCE_EXHAUSTED: Free tier quota temporarily reached")
        return SimpleNamespace(parsed=self.response_obj, text="")


class TestPhase2NormsCuisine(unittest.TestCase):
    """Automated verification gates for Phase 2 (P2.T1, P2.T2, P2.T3)."""

    def test_p2_t1_st1_s1_shared_context_minimization(self) -> None:
        """Step P2.T1.ST1.S1: SharedContext enforces Veg/Non-Veg and rejects extra PII fields."""
        ctx = SharedContext(
            origin_country="India",
            origin_city="Pune",
            current_country="Germany",
            current_city="Berlin",
            diet="Veg",
        )
        self.assertEqual(ctx.diet, "Veg")

        with self.assertRaises(ValidationError):
            SharedContext(diet="Vegan")  # type: ignore[arg-type]

        with self.assertRaises(ValidationError):
            SharedContext(street_address="Alexanderplatz 1")  # type: ignore[call-arg]

    def test_p2_t1_st1_s2_gemini_models_and_429_retry(self) -> None:
        """Step P2.T1.ST1.S2: Verify M1/M2/M3 model routing and HTTP 429 exponential backoff."""
        sample_plan = ActionPlanResponse(
            document_summary="Registration reminder.",
            steps=[
                ActionStep(
                    step_number=1,
                    title="Book appointment",
                    description="Reserve a municipal slot online.",
                    required_items=["Passport"],
                )
            ],
        )
        sleeps: list[float] = []
        mock_models = _FlakyMockModels(fail_times=2, response_obj=sample_plan)
        service = GeminiService(
            api_key="test-key",
            client=SimpleNamespace(models=mock_models),
            sleep_fn=sleeps.append,
            max_retries=3,
            base_backoff_seconds=1.0,
        )

        result = service.generate_document_action_plan(
            redacted_text="Dear <PERSON_1>, please register at the city hall.",
            current_city="Berlin",
            current_country="Germany",
        )
        self.assertEqual(result.steps[0].step_number, 1)
        self.assertEqual(mock_models.last_model, MODEL_M1_DOCUMENT)
        self.assertEqual(mock_models.calls, 3)
        self.assertEqual(sleeps, [1.0, 2.0])
        self.assertEqual(MODEL_M1_DOCUMENT, "gemini-3.5-flash-lite")
        self.assertEqual(MODEL_M2_NORMS, "gemini-3.8-flash")
        self.assertEqual(MODEL_M3_CUISINE, "gemini-3.8-flash")

    def test_p2_t2_st1_s1_cultural_norms_structure(self) -> None:
        """Step P2.T2.ST1.S1: Verify M2 returns structured Top 5 cultural norms via gemini-3.8-flash."""
        norms_payload = CulturalNormsResponse(
            city="Berlin",
            country="Germany",
            norms=[
                CulturalNorm(
                    id=f"norm_{i}",
                    title=f"Norm {i}",
                    why_it_matters="Important civic expectation.",
                    do_tip="Follow local schedule.",
                    dont_tip="Avoid loud noise on Sundays.",
                )
                for i in range(1, 6)
            ],
        )
        mock_models = _FlakyMockModels(fail_times=0, response_obj=norms_payload)
        service = GeminiService(api_key="test-key", client=SimpleNamespace(models=mock_models))
        resp = service.generate_cultural_norms(current_country="Germany", current_city="Berlin")

        self.assertEqual(len(resp.norms), 5)
        self.assertEqual(mock_models.last_model, MODEL_M2_NORMS)
        for norm in resp.norms:
            self.assertTrue(norm.title and norm.why_it_matters and norm.do_tip and norm.dont_tip)

    def test_p2_t2_st1_s2_norms_readiness_progress(self) -> None:
        """Step P2.T2.ST1.S2: Verify M2 Learned / Check Yes progress computes 0/5 to 5/5."""
        norms = [
            CulturalNorm(
                id=f"norm_{i}",
                title=f"Norm {i}",
                why_it_matters="Why",
                do_tip="Do",
                dont_tip="Dont",
            )
            for i in range(1, 6)
        ]
        self.assertEqual(compute_norms_readiness(norms, []), (0, 5, 0.0))
        self.assertEqual(compute_norms_readiness(norms, ["norm_1", "norm_3"]), (2, 5, 0.4))
        self.assertEqual(
            compute_norms_readiness(norms, [f"norm_{i}" for i in range(1, 6)]),
            (5, 5, 1.0),
        )

    def test_p2_t3_st1_s1_cuisine_dishes_and_substitutions(self) -> None:
        """Step P2.T3.ST1.S1: Verify M3 returns Top 5 dishes with local ingredients & substitutions."""
        cuisine_payload = CuisineResponse(
            dishes=[
                DishRecommendation(
                    id=f"dish_{i}",
                    name=f"Home Dish {i}",
                    origin_note="Classic dish adapted for German supermarkets.",
                    local_ingredients=["Onions", "Tomatoes", "Lentils"],
                    smart_substitutions=["Use REWE jalapeños instead of Indian green chilies."],
                    prep_time_minutes=25,
                    diet="Veg",
                )
                for i in range(1, 6)
            ]
        )
        mock_models = _FlakyMockModels(fail_times=0, response_obj=cuisine_payload)
        service = GeminiService(api_key="test-key", client=SimpleNamespace(models=mock_models))
        ctx = SharedContext(
            origin_country="India",
            origin_city="Pune",
            current_country="Germany",
            current_city="Berlin",
            diet="Veg",
        )
        resp = service.generate_local_cuisine(ctx, loved_dishes=["Poha"], disliked_dishes=["Upma"])

        self.assertEqual(len(resp.dishes), 5)
        self.assertEqual(mock_models.last_model, MODEL_M3_CUISINE)
        self.assertIn("Poha", service.last_prompt_sent or "")
        self.assertIn("Upma", service.last_prompt_sent or "")
        for dish in resp.dishes:
            self.assertGreaterEqual(len(dish.local_ingredients), 1)
            self.assertGreaterEqual(len(dish.smart_substitutions), 1)

    def test_p2_t3_st1_s2_cuisine_tried_feedback_favorites(self) -> None:
        """Step P2.T3.ST1.S2: Verify M3 Tried It progress, Love/Not For Me loop & Favorites toggle."""
        dishes = [
            DishRecommendation(
                id=f"dish_{i}",
                name=f"Dish {i}",
                origin_note="Note",
                local_ingredients=["Rice"],
                smart_substitutions=["Sub"],
                diet="Veg",
            )
            for i in range(1, 6)
        ]
        state = UserState(m3_dishes=dishes, m3_tried_ids=["dish_1", "dish_2"])
        self.assertEqual(compute_tried_progress(state.m3_dishes, state.m3_tried_ids), (2, 5, 0.4))

        record_dish_feedback(state, "Dish 1", "love")
        self.assertIn("Dish 1", state.m3_loved_names)
        record_dish_feedback(state, "Dish 1", "dislike")
        self.assertNotIn("Dish 1", state.m3_loved_names)
        self.assertIn("Dish 1", state.m3_disliked_names)

        added = toggle_favorite_dish(state, dishes[0])
        self.assertTrue(added)
        self.assertEqual(len(state.m3_favorites), 1)
        removed = toggle_favorite_dish(state, dishes[0])
        self.assertFalse(removed)
        self.assertEqual(len(state.m3_favorites), 0)


if __name__ == "__main__":
    unittest.main()
