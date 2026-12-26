"""Pydantic v2 domain models and API contracts for CivicAssistant (PRD v4.0)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


DietPreference = Literal["Veg", "Non-Veg"]


class SharedContext(BaseModel):
    """Data-minimized user location and dietary context (GDPR Art. 5(1)(b)-(c)).

    Intentionally excludes street addresses, dates of birth, names, or contact info.
    """

    model_config = ConfigDict(extra="forbid")

    origin_country: str = Field(default="Bangladesh", max_length=80)
    origin_city: str = Field(default="Dhaka", max_length=80)
    current_country: str = Field(default="Germany", max_length=80)
    current_city: str = Field(default="Hamburg", max_length=80)
    diet: DietPreference = Field(default="Non-Veg")


class ActionStep(BaseModel):
    """Single actionable step extracted from a redacted newcomer document (M1)."""

    step_number: int = Field(ge=1)
    title: str = Field(min_length=1)
    description: str = Field(min_length=1)
    required_items: list[str] = Field(default_factory=list)


class ActionPlanResponse(BaseModel):
    """Structured Gemini output for Module 1 Document Action Planning."""

    document_summary: str = Field(min_length=1)
    steps: list[ActionStep] = Field(min_length=1)


class CulturalNorm(BaseModel):
    """Single local cultural or civic norm card (M2)."""

    id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    why_it_matters: str = Field(min_length=1)
    do_tip: str = Field(min_length=1)
    dont_tip: str = Field(min_length=1)


class CulturalNormsResponse(BaseModel):
    """Structured Gemini output for Module 2 Top 5 Local Cultural Norms."""

    city: str = Field(min_length=1)
    country: str = Field(min_length=1)
    norms: list[CulturalNorm] = Field(min_length=1, max_length=5)


class IngredientItem(BaseModel):
    """Single ingredient with its local-language shelf name and where to buy it."""

    name: str = Field(min_length=1)
    local_name: str = Field(min_length=1)
    source: str = Field(min_length=1)


class DishRecommendation(BaseModel):
    """Single local-ingredient home cuisine recommendation (M3)."""

    id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    origin_note: str = Field(min_length=1)
    local_ingredients: list[str] = Field(min_length=1)
    ingredient_details: list[IngredientItem] = Field(default_factory=list)
    smart_substitutions: list[str] = Field(default_factory=list)
    prep_time_minutes: int = Field(ge=5, le=240, default=30)
    diet: DietPreference = Field(default="Veg")


class CuisineResponse(BaseModel):
    """Structured Gemini output for Module 3 Top 5 Home Cuisine Dishes."""

    dishes: list[DishRecommendation] = Field(min_length=1, max_length=5)


class FoodLabelTranslation(BaseModel):
    """English translation and allergen highlight for a scanned food label or menu."""

    dish_or_product: str = Field(min_length=1)
    english_summary: str = Field(min_length=1)
    ingredients: list[str] = Field(default_factory=list)
    allergens: list[str] = Field(default_factory=list)


class MaskedFinding(BaseModel):
    """Single PII finding shown strictly locally to the user during M1 audit review."""

    entity_type: str = Field(min_length=1)
    label: str = Field(min_length=1)
    original: str = Field(min_length=1)
    masked_as: str = Field(min_length=1)


class RedactionReport(BaseModel):
    """Output of the local RAM-only PII redaction pass (GDPR Art. 4(5) & Art. 25)."""

    redacted_text: str
    entity_counts: dict[str, int] = Field(default_factory=dict)
    total_redacted: int = Field(ge=0, default=0)
    engine_mode: Literal["presidio", "local-regex-fallback"] = "local-regex-fallback"
    raw_bytes_wiped: bool = True
    token_count: int = Field(ge=0, default=0)
    findings: list[MaskedFinding] = Field(default_factory=list)
    document_type_en: str = Field(default="")


class UserState(BaseModel):
    """Portable, pseudonymous user progress state (GDPR Art. 15 & Art. 20).

    Never contains raw document bytes, unredacted text, PINs, salts, hashes, or API keys.
    """

    schema_version: str = Field(default="4.0")
    user_id: str = Field(default="GUEST-SESSION")
    is_guest: bool = Field(default=True)
    context: SharedContext = Field(default_factory=SharedContext)

    # Module 1 state (only anonymized action cards — never raw documents)
    m1_document_summary: str = Field(default="")
    m1_action_steps: list[ActionStep] = Field(default_factory=list)
    m1_completed_steps: list[int] = Field(default_factory=list)

    # Module 2 state
    m2_norms: list[CulturalNorm] = Field(default_factory=list)
    m2_learned_ids: list[str] = Field(default_factory=list)

    # Module 3 state
    m3_dishes: list[DishRecommendation] = Field(default_factory=list)
    m3_tried_ids: list[str] = Field(default_factory=list)
    m3_loved_names: list[str] = Field(default_factory=list)
    m3_disliked_names: list[str] = Field(default_factory=list)
    m3_favorites: list[DishRecommendation] = Field(default_factory=list)
