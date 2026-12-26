# CivicAssistant — Data Models & API Contracts

**Version:** 2.0  
**Validation Engine:** Pydantic v2 (`pydantic >= 2.0`)

---

## 1. Domain Schemas (`core/models.py`)

### 1.1 `SharedContext` (GDPR Art. 5(1)(b)–(c) Minimized Input)
Strict schema (`extra="forbid"`) accepting only public city/country names and `Veg` / `Non-Veg` diet. Defaults: **Dhaka, Bangladesh → Hamburg, Germany · Non-Veg**.

```json
{
  "origin_country": "Bangladesh",
  "origin_city": "Dhaka",
  "current_country": "Germany",
  "current_city": "Hamburg",
  "diet": "Non-Veg"
}
```

### 1.2 `MaskedFinding` & `RedactionReport` (M1 Volatile RAM Audit Output)
Lives **strictly in volatile `st.session_state`** for local human inspection—never stored in `UserState`, SQLite, or exported JSON.

```json
{
  "document_type_en": "German social security card issued by Deutsche Rentenversicherung Nord.",
  "redacted_text": "Versicherungsnummer <SOCIAL_SECURITY_1>, Familienname: <PERSON_1>",
  "entity_counts": { "SOCIAL_SECURITY": 1, "PERSON": 1 },
  "total_redacted": 2,
  "engine_mode": "local-regex-fallback",
  "raw_bytes_wiped": true,
  "token_count": 2,
  "findings": [
    {
      "entity_type": "SOCIAL_SECURITY",
      "label": "Social Security / Pension ID",
      "original": "0 970198 A 235",
      "masked_as": "<SOCIAL_SECURITY_1>"
    }
  ]
}
```

### 1.3 `ActionStep` & `ActionPlanResponse` (M1 Structured AI Output)

```json
{
  "document_summary": "Official residency registration notice for Hamburg, Germany requiring an appointment within 14 days.",
  "steps": [
    {
      "step_number": 1,
      "title": "Book Hamburg citizen office slot",
      "description": "Reserve an Anmeldung slot online on the Hamburg Service portal.",
      "required_items": ["Passport", "Wohnungsgeberbestätigung"]
    }
  ]
}
```

### 1.4 `CulturalNorm` & `CulturalNormsResponse` (M2 Structured AI Output)

```json
{
  "city": "Hamburg",
  "country": "Germany",
  "norms": [
    {
      "id": "norm_1",
      "title": "Ruhezeit (Quiet Hours)",
      "why_it_matters": "Quiet hours (22:00–06:00 and all day Sunday) are strictly observed.",
      "do_tip": "Run laundry and vacuuming Monday–Saturday between 07:00 and 20:00.",
      "dont_tip": "Avoid drilling or glass recycling on Sundays."
    }
  ]
}
```

### 1.5 `IngredientItem`, `DishRecommendation` & `CuisineResponse` (M3 Structured AI Output)
Includes both quick `local_ingredients` and structured `ingredient_details` mapping each ingredient to its **local shelf name** and **where to buy**.

```json
{
  "dishes": [
    {
      "id": "dish_nv_1",
      "name": "Dhaka Chicken Bhuna",
      "origin_note": "Rich, dry-spiced Bangladeshi chicken curry adapted for Hamburg stores.",
      "local_ingredients": ["Chicken thighs (Hähnchenschenkel)", "Red onions"],
      "ingredient_details": [
        {
          "name": "Chicken thighs",
          "local_name": "Hähnchenschenkel / Hähnchenoberkeulen",
          "source": "REWE · EDEKA · Halal butcher (Steindamm)"
        }
      ],
      "smart_substitutions": ["Use Sonnenblumenöl instead of mustard oil."],
      "prep_time_minutes": 35,
      "diet": "Non-Veg"
    }
  ]
}
```

### 1.6 `ModuleProgress` (`core/gamification.py`)
Isolated per-page progress contract (`compute_letters_progress`, `compute_cues_progress`, `compute_food_progress`)—never mixed across modules:
- `module_name`, `done`, `total`, `ratio`, `pct`, `xp`, `badge_label`, `nudge`.

### 1.7 `UserState` & Portable Export Schema (GDPR Art. 15 & Art. 20)
Excludes raw document bytes, raw OCR text, `RedactionReport.findings`, PINs, salts, hashes, and API keys:

```json
{
  "schema_version": "4.0",
  "user_id": "GUEST-SESSION",
  "is_guest": true,
  "context": {
    "origin_country": "Bangladesh",
    "origin_city": "Dhaka",
    "current_country": "Germany",
    "current_city": "Hamburg",
    "diet": "Non-Veg"
  },
  "m1_document_summary": "",
  "m1_action_steps": [],
  "m1_completed_steps": [],
  "m2_norms": [],
  "m2_learned_ids": [],
  "m3_dishes": [],
  "m3_tried_ids": [],
  "m3_loved_names": [],
  "m3_disliked_names": [],
  "m3_favorites": []
}
```

---

## 2. Optional Tracked Persistence Record (`data/civicassistant_local.db`)

| Column | Type | GDPR Classification |
| --- | --- | --- |
| `user_id` | `TEXT PRIMARY KEY` | Pseudonymous ID (`USR-XXXX-XXXX`, Art. 4(5)) |
| `pin_salt` | `TEXT NOT NULL` | 16-byte random hex salt (Art. 32) |
| `pin_hash` | `TEXT NOT NULL` | PBKDF2-HMAC-SHA256 digest, 100k iterations (Art. 32) |
| `state_json` | `TEXT NOT NULL` | Minimized `UserState` JSON (Art. 5(1)(c)) |
| `updated_at` | `TEXT NOT NULL` | UTC ISO-8601 timestamp |
