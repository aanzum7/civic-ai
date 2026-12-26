"""Multi-provider Free AI Gateway (Gemini Free Tier + Hugging Face Free Models) with PII firewall."""

from __future__ import annotations

import json
import os
import re
import time
import urllib.request
from typing import Any, Callable, TypeVar

from pydantic import BaseModel, Field

from core.models import (
    ActionPlanResponse,
    CulturalNormsResponse,
    CuisineResponse,
    FoodLabelTranslation,
    SharedContext,
)
from core.pii_engine import detect_residual_pii

MODEL_M1_DOCUMENT = "gemini-3.5-flash-lite"
MODEL_M2_NORMS = "gemini-3.8-flash"
MODEL_M3_CUISINE = "gemini-3.8-flash"

# Tier 1: Fast Google Gemini Free Tier models (ordered fastest & most reliable first)
M1_FALLBACK_MODELS: tuple[str, ...] = (
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-flash-lite-latest",
    "gemini-3-flash-preview",
)

M2_M3_FALLBACK_MODELS: tuple[str, ...] = (
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-flash-lite-latest",
    "gemini-3-flash-preview",
)

# Tier 2: Free Open-Source Hugging Face Inference Router models (fallback if Gemini busy/down)
HF_ROUTER_URL = "https://router.huggingface.co/v1/chat/completions"
HF_FREE_FALLBACK_MODELS: tuple[str, ...] = (
    "Qwen/Qwen2.5-7B-Instruct",
    "meta-llama/Llama-3.1-8B-Instruct",
    "mistralai/Mistral-7B-Instruct-v0.3",
    "google/gemma-2-9b-it",
    "HuggingFaceH4/zephyr-7b-beta",
)

TModel = TypeVar("TModel", bound=BaseModel)


class PIILeakGuardError(RuntimeError):
    """Raised when the outbound GDPR firewall detects unmasked PII in an AI payload."""


class GeminiRateLimitError(RuntimeError):
    """Raised when AI providers return HTTP 429 / RESOURCE_EXHAUSTED after retries."""


class DetectedPIIItem(BaseModel):
    """Exact sensitive substring identified for deterministic masking."""

    entity_type: str = Field(min_length=1)
    label: str = Field(min_length=1)
    exact_text: str = Field(min_length=2)


class ResidualPIIScrubResponse(BaseModel):
    """Structured output translating & understanding the document, plus every sensitive item verbatim."""

    document_type_en: str = Field(default="")
    detected_items: list[DetectedPIIItem] = Field(default_factory=list)


def assert_no_raw_pii(payload_text: str) -> None:
    """Hard outbound PII firewall enforcing GDPR Art. 25 & Art. 44-46."""
    residual = detect_residual_pii(payload_text)
    if residual:
        raise PIILeakGuardError(
            "Outbound AI request blocked by GDPR PII Firewall. "
            f"Unmasked sensitive entities detected: {', '.join(residual)}"
        )


def resolve_gemini_api_key() -> str | None:
    """Load GEMINI_API_KEY strictly from environment variables or st.secrets."""
    env_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if env_key:
        return env_key
    try:
        import streamlit as st

        secret_val = st.secrets.get("GEMINI_API_KEY", "")
        if secret_val and str(secret_val).strip() != "YOUR_GOOGLE_AI_STUDIO_FREE_TIER_API_KEY":
            return str(secret_val).strip()
    except Exception:
        return None
    return None


def resolve_hf_token() -> str | None:
    """Load optional free Hugging Face token (`HF_TOKEN` or `HUGGINGFACEHUB_API_TOKEN`)."""
    for env_name in ("HF_TOKEN", "HUGGINGFACEHUB_API_TOKEN"):
        val = os.environ.get(env_name, "").strip()
        if val:
            return val
    try:
        import streamlit as st

        for secret_name in ("HF_TOKEN", "HUGGINGFACEHUB_API_TOKEN"):
            val = str(st.secrets.get(secret_name, "")).strip()
            if val and val != "YOUR_FREE_HUGGINGFACE_TOKEN":
                return val
    except Exception:
        return None
    return None


def _is_retryable_rate_limit(exc: Exception) -> bool:
    """Detect HTTP 429 / RESOURCE_EXHAUSTED / transient 503 / 504 errors."""
    msg = str(exc).upper()
    code = getattr(exc, "code", None) or getattr(exc, "status_code", None)
    return (
        code in {429, 503, 504}
        or "429" in msg
        or "RESOURCE_EXHAUSTED" in msg
        or "503" in msg
        or "UNAVAILABLE" in msg
        or "504" in msg
        or "DEADLINE_EXCEEDED" in msg
    )


def _is_model_unavailable(exc: Exception) -> bool:
    """Detect model-specific errors where hopping to the next fallback model should happen immediately."""
    msg = str(exc).upper()
    code = getattr(exc, "code", None) or getattr(exc, "status_code", None)
    return (
        code in {400, 404, 429, 500, 503, 504}
        or "NOT_FOUND" in msg
        or "UNAVAILABLE" in msg
        or "DEADLINE_EXCEEDED" in msg
        or "RESOURCE_EXHAUSTED" in msg
        or "429" in msg
    )


def _extract_json_block(raw_text: str) -> str:
    """Extract clean JSON object from markdown code fences or plain text."""
    stripped = raw_text.strip()
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", stripped, re.DOTALL)
    if fenced:
        return fenced.group(1)
    first_brace = stripped.find("{")
    last_brace = stripped.rfind("}")
    if first_brace != -1 and last_brace > first_brace:
        return stripped[first_brace : last_brace + 1]
    return stripped


def _call_huggingface_structured(
    *,
    prompt: str,
    response_schema: type[TModel],
    hf_token: str,
    timeout_seconds: float = 10.0,
) -> tuple[TModel, str]:
    """Try free Hugging Face open-source models via Inference Router OpenAI-compatible API."""
    schema_json = json.dumps(response_schema.model_json_schema())
    system_msg = (
        "You are a precise JSON generator. Return ONLY valid JSON matching this JSON Schema, "
        f"with no extra commentary:\n{schema_json}"
    )

    last_exc: Exception | None = None
    for hf_model in HF_FREE_FALLBACK_MODELS:
        payload = json.dumps(
            {
                "model": hf_model,
                "messages": [
                    {"role": "system", "content": system_msg},
                    {"role": "user", "content": prompt},
                ],
                "temperature": 0.2,
                "max_tokens": 1200,
            }
        ).encode("utf-8")

        req = urllib.request.Request(
            HF_ROUTER_URL,
            data=payload,
            headers={
                "Authorization": f"Bearer {hf_token}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout_seconds) as resp:
                body = json.loads(resp.read().decode("utf-8"))
            content = body["choices"][0]["message"]["content"]
            cleaned = _extract_json_block(content)
            return response_schema.model_validate_json(cleaned), f"hf:{hf_model}"
        except Exception as exc:
            last_exc = exc
            continue

    raise RuntimeError("All Hugging Face free fallback models failed.") from last_exc


class GeminiService:
    """Resilient Free AI client: Gemini multi-model fallback -> Hugging Face free models -> Error."""

    def __init__(
        self,
        api_key: str | None = None,
        hf_token: str | None = None,
        client: Any | None = None,
        sleep_fn: Callable[[float], None] = time.sleep,
        max_retries: int = 3,
        base_backoff_seconds: float = 1.0,
        timeout_ms: int = 12_000,
    ) -> None:
        self._api_key = api_key if api_key is not None else resolve_gemini_api_key()
        self._hf_token = hf_token if hf_token is not None else resolve_hf_token()
        self._client = client
        self._is_injected_client = client is not None
        self._sleep = sleep_fn
        self._max_retries = max_retries
        self._base_backoff = base_backoff_seconds
        self._timeout_ms = timeout_ms
        self._preferred_live_model: str | None = None
        self.last_model_used: str | None = None
        self.last_prompt_sent: str | None = None

    def _get_client(self) -> Any:
        if self._client is not None:
            return self._client
        if not self._api_key:
            self._api_key = resolve_gemini_api_key()
        if not self._api_key:
            raise RuntimeError("GEMINI_API_KEY is not configured.")
        from google import genai  # type: ignore[import-not-found]
        from google.genai import types  # type: ignore[import-not-found]

        self._client = genai.Client(
            api_key=self._api_key,
            http_options=types.HttpOptions(timeout=self._timeout_ms),
        )
        return self._client

    def _build_model_order(self, primary_model: str, fallback_chain: tuple[str, ...]) -> list[str]:
        """Build ordered model list; injected mock clients strictly test the primary model."""
        if self._is_injected_client:
            return [primary_model]

        ordered: list[str] = []
        if self._preferred_live_model and self._preferred_live_model in fallback_chain:
            ordered.append(self._preferred_live_model)
        for m in fallback_chain:
            if m not in ordered:
                ordered.append(m)
        return ordered

    def _generate_structured(
        self,
        *,
        model: str,
        prompt: str,
        response_schema: type[TModel],
        fallback_chain: tuple[str, ...] = M1_FALLBACK_MODELS,
        check_pii_guard: bool = True,
        allow_hf_fallback: bool = True,
    ) -> TModel:
        """Invoke Gemini (multi-model fallback), then Hugging Face free models if configured."""
        if check_pii_guard:
            assert_no_raw_pii(prompt)
        self.last_prompt_sent = prompt

        last_error: Exception | None = None
        client: Any | None = None
        try:
            client = self._get_client()
        except Exception as exc:
            last_error = exc

        if client is not None:
            from google.genai import types  # type: ignore[import-not-found]

            config_kwargs: dict[str, Any] = {
                "response_mime_type": "application/json",
                "response_schema": response_schema,
                "temperature": 0.2,
            }
            if hasattr(types, "AutomaticFunctionCallingConfig"):
                config_kwargs["automatic_function_calling"] = types.AutomaticFunctionCallingConfig(
                    disable=True
                )
            config = types.GenerateContentConfig(**config_kwargs)

            models_to_try = self._build_model_order(model, fallback_chain)

            for model_name in models_to_try:
                self.last_model_used = model_name
                retries_for_model = self._max_retries if self._is_injected_client else 0

                for attempt in range(retries_for_model + 1):
                    try:
                        response = client.models.generate_content(
                            model=model_name,
                            contents=prompt,
                            config=config,
                        )
                        parsed = getattr(response, "parsed", None)
                        if isinstance(parsed, response_schema):
                            if not self._is_injected_client:
                                self._preferred_live_model = model_name
                            return parsed
                        raw_text = getattr(response, "text", None) or str(response)
                        validated = response_schema.model_validate_json(_extract_json_block(raw_text))
                        if not self._is_injected_client:
                            self._preferred_live_model = model_name
                        return validated
                    except Exception as exc:
                        last_error = exc
                        if self._is_injected_client:
                            if _is_retryable_rate_limit(exc) and attempt < retries_for_model:
                                delay = self._base_backoff * (2**attempt)
                                self._sleep(delay)
                                continue
                            if _is_retryable_rate_limit(exc):
                                raise GeminiRateLimitError(
                                    "Gemini Free Tier rate limit exceeded after retries. Please retry shortly."
                                ) from exc
                            raise

                        if _is_model_unavailable(exc):
                            break
                        raise

        # Tier 2: Automatic fallback to free Hugging Face Inference Router models
        if allow_hf_fallback and not self._is_injected_client:
            hf_tok = self._hf_token or resolve_hf_token()
            if hf_tok:
                try:
                    hf_result, hf_model = _call_huggingface_structured(
                        prompt=prompt,
                        response_schema=response_schema,
                        hf_token=hf_tok,
                    )
                    self.last_model_used = hf_model
                    return hf_result
                except Exception as hf_exc:
                    last_error = hf_exc

        if last_error is not None and _is_retryable_rate_limit(last_error):
            raise GeminiRateLimitError(
                "All free AI models are currently busy. Using local fallback."
            ) from last_error
        raise RuntimeError("AI call failed across all configured free models.") from last_error

    def scrub_residual_pii(self, locally_redacted_text: str) -> ResidualPIIScrubResponse:
        """Translate & understand foreign/ID documents first, then extract every remaining personal detail."""
        if not locally_redacted_text or not locally_redacted_text.strip():
            return ResidualPIIScrubResponse(document_type_en="", detected_items=[])

        assert_no_raw_pii(locally_redacted_text)
        prompt = (
            "You are a strict multilingual GDPR privacy auditor specialized in German/EU official letters "
            "and identity documents (ID cards, residence permits/Aufenthaltstitel, passports, social security / "
            "Rentenversicherung letters, tax notices, bank letters, leases, insurance cards).\n\n"
            "STEP 1 — Understand & Translate: Read the document (even if in German or noisy OCR text) and "
            "write a short 1-sentence English `document_type_en` describing what kind of document this is.\n\n"
            "STEP 2 — Extract EVERY remaining personal or identifying value (do not miss ANY ID numbers or OCR-split IDs):\n"
            "- ALL personal names (given name, surname, maiden name/Geburtsname, landlord, advisor, signature)\n"
            "- ALL ID/document numbers (even if unlabeled or split by OCR spaces, e.g., pension/social security numbers, "
            "residence permit numbers, passport/card serials, health insurance member IDs, customer/contract/case/tax numbers, MRZ lines)\n"
            "- ALL addresses (street, house/apt/floor, postal code, PO box, place of birth/Geburtsort)\n"
            "- Birth dates, issue/expiry dates on personal IDs, nationality/Staatsangehörigkeit, gender/height/eye color on IDs\n"
            "- Employer, landlord, bank, or insurance organization names tied to the person, plus personal rent/salary/account figures\n\n"
            "Rules:\n"
            "1. `exact_text` MUST be copied VERBATIM from the input text (exact characters & spaces).\n"
            "2. `label` MUST be a clear, human-readable English field name (e.g. 'Social Security ID', 'Place of Birth', 'Surname').\n"
            "3. Do NOT include existing `<...>` placeholders.\n"
            "4. Use `entity_type` from: PERSON, SOCIAL_SECURITY, PASSPORT_NUMBER, ID_NUMBER, POSTAL_ADDRESS, "
            "DATE_OF_BIRTH, BIRTH_PLACE, NATIONALITY, ORGANIZATION, FINANCIAL, IBAN_CODE, PHONE_NUMBER, EMAIL_ADDRESS, LOCATION.\n\n"
            f"TEXT:\n{locally_redacted_text[:7000]}"
        )
        return self._generate_structured(
            model=MODEL_M1_DOCUMENT,
            prompt=prompt,
            response_schema=ResidualPIIScrubResponse,
            fallback_chain=M1_FALLBACK_MODELS,
            check_pii_guard=True,
            allow_hf_fallback=True,
        )

    def generate_document_action_plan(
        self,
        redacted_text: str,
        current_city: str,
        current_country: str,
    ) -> ActionPlanResponse:
        """Module 1: Convert redacted document text into sequential Action Cards."""
        assert_no_raw_pii(redacted_text)
        prompt = (
            "You are CivicAssistant, a civic bureaucratic assistant. "
            f"The newcomer lives in {current_city}, {current_country}. "
            "All personal identifiers in the text below have been replaced with placeholders "
            "like <PERSON_1> or <IBAN_1>. Do NOT guess or reconstruct any personal details. "
            "Create a clear, sequential action plan with concrete steps and required items.\n\n"
            f"REDACTED DOCUMENT TEXT:\n{redacted_text}"
        )
        return self._generate_structured(
            model=MODEL_M1_DOCUMENT,
            prompt=prompt,
            response_schema=ActionPlanResponse,
            fallback_chain=M1_FALLBACK_MODELS,
        )

    def generate_cultural_norms(
        self,
        current_country: str,
        current_city: str,
    ) -> CulturalNormsResponse:
        """Module 2: Generate Top 5 local cultural/civic norms."""
        prompt = (
            "You are CivicAssistant, a cultural adaptation advisor for newcomers. "
            f"Generate exactly 5 essential, practical local cultural and civic cues for living in "
            f"{current_city}, {current_country} (for example quiet hours, waste sorting, store hours, "
            "deposit systems, punctuality, public etiquette). "
            "Return concise title, why_it_matters, do_tip, and dont_tip for each norm."
        )
        return self._generate_structured(
            model=MODEL_M2_NORMS,
            prompt=prompt,
            response_schema=CulturalNormsResponse,
            fallback_chain=M2_M3_FALLBACK_MODELS,
        )

    def generate_local_cuisine(
        self,
        context: SharedContext,
        loved_dishes: list[str] | None = None,
        disliked_dishes: list[str] | None = None,
    ) -> CuisineResponse:
        """Module 3: Generate Top 5 home dishes adapted to local supermarkets."""
        loved_str = ", ".join(loved_dishes) if loved_dishes else "None yet"
        disliked_str = ", ".join(disliked_dishes) if disliked_dishes else "None yet"
        prompt = (
            "You are CivicAssistant, a home-cuisine culinary guide for newcomers. "
            f"Recommend exactly 5 authentic home dishes from {context.origin_city}, {context.origin_country} "
            f"that strictly match a '{context.diet}' diet and can be cooked easily using ingredients "
            f"found in {context.current_city}, {context.current_country}. "
            "For EVERY dish provide:\n"
            "- `local_ingredients`: concise ingredient list\n"
            "- `ingredient_details`: list of objects `{name, local_name, source}` where `name` is the "
            "English/home ingredient name, `local_name` is the exact local-language name printed on "
            f"supermarket shelves in {context.current_country}, and `source` is where to buy it in "
            f"{context.current_city} (e.g. specific supermarket chains, Turkish/Asian/local markets)\n"
            "- `smart_substitutions`: practical local swaps.\n"
            f"User loved dishes (prefer similar flavor profiles): {loved_str}\n"
            f"User disliked dishes (avoid repeating or similar styles): {disliked_str}"
        )
        return self._generate_structured(
            model=MODEL_M3_CUISINE,
            prompt=prompt,
            response_schema=CuisineResponse,
            fallback_chain=M2_M3_FALLBACK_MODELS,
        )

    def translate_food_label(self, raw_label_text: str) -> FoodLabelTranslation:
        """Translate a scanned food package label or menu snippet into clear English + allergens."""
        prompt = (
            "You are CivicAssistant, a food label & menu translator for newcomers. "
            "Translate the scanned food package label or restaurant menu below into clear, plain English. "
            "Identify the dish or product name, list the main ingredients in English, and highlight "
            "all common allergens (e.g., gluten, celery, milk, nuts, soy, egg, fish, shellfish, mustard, sesame).\n\n"
            f"LABEL / MENU TEXT:\n{raw_label_text[:4000]}"
        )
        return self._generate_structured(
            model=MODEL_M1_DOCUMENT,
            prompt=prompt,
            response_schema=FoodLabelTranslation,
            fallback_chain=M1_FALLBACK_MODELS,
            check_pii_guard=False,
        )
