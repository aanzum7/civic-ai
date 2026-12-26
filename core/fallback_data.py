"""Default local fallback database for CivicAssistant (M1, M2, M3).

Ensures the full mobile UI remains 100% workable offline or whenever the Gemini API
fails, rate-limits (429), or has no configured key.

Ethical Design guarantee: callers explicitly surface an honest `Offline fallback`
signifier badge whenever this local dataset is used instead of Live AI.
"""

from __future__ import annotations

from core.models import (
    ActionPlanResponse,
    ActionStep,
    CulturalNorm,
    CulturalNormsResponse,
    CuisineResponse,
    DishRecommendation,
    FoodLabelTranslation,
    IngredientItem,
    SharedContext,
)

SAMPLE_M1_RAW_DOCUMENT = """Bezirksamt Hamburg-Mitte — Einwohnermeldeamt
Datum: 12.11.2026

Sehr geehrte Herr Rahim Ahmed,
Adresse: Mönckebergstraße 18, 20095 Hamburg
E-Mail: rahim.ahmed@example.de
Telefon: +49 176 55443322
Steuer-ID: 44 821 903 115
IBAN: DE89 3704 0044 0532 0130 00
Passport No: BX0948217

Bitte melden Sie Ihren Wohnsitz innerhalb von 14 Tagen nach Einzug beim Hamburg Service vor Ort an.
Bringen Sie Ihren Reisepass, die ausgefüllte Wohnungsgeberbestätigung sowie das Anmeldeformular mit.
Nach erfolgreicher Anmeldung erhalten Sie Ihre Meldebestätigung und anschließend Ihre Steuer-ID per Post.
"""


def get_fallback_action_plan(current_city: str, current_country: str) -> ActionPlanResponse:
    """Return a realistic offline M1 Action Plan when Gemini API is unavailable."""
    city = current_city.strip() or "Hamburg"
    country = current_country.strip() or "Germany"
    return ActionPlanResponse(
        document_summary=(
            f"Official residency registration notice for {city}, {country} requiring "
            "an in-person municipal appointment within 14 days."
        ),
        steps=[
            ActionStep(
                step_number=1,
                title=f"Book {city} citizen office slot",
                description=(
                    f"Reserve an Anmeldung appointment online on the {city} Service portal "
                    "(check early mornings around 07:00 for same-week cancellations)."
                ),
                required_items=["Booking confirmation", "Valid email"],
            ),
            ActionStep(
                step_number=2,
                title="Collect signed landlord confirmation",
                description=(
                    "Ask your landlord or housing provider to sign the Wohnungsgeberbestätigung "
                    "confirming your move-in date."
                ),
                required_items=["Wohnungsgeberbestätigung", "Rental contract"],
            ),
            ActionStep(
                step_number=3,
                title="Attend appointment & get Meldebestätigung",
                description=(
                    "Arrive 10 minutes early with your passport and completed registration form "
                    "to receive your stamped registration certificate on the spot."
                ),
                required_items=["Passport", "Registration form", "Wohnungsgeberbestätigung"],
            ),
            ActionStep(
                step_number=4,
                title="Watch mailbox for your Tax ID",
                description=(
                    "Make sure your surname is clearly labeled on your apartment mailbox so your "
                    "Steuer-ID letter arrives within 2–3 weeks."
                ),
                required_items=["Labeled mailbox", "Meldebestätigung copy"],
            ),
        ],
    )


def get_fallback_cultural_norms(
    current_country: str,
    current_city: str,
    variant: int = 0,
) -> CulturalNormsResponse:
    """Return Top 5 local cultural/civic norms (Set A when variant%2==0, Set B when odd)."""
    city = current_city.strip() or "Hamburg"
    country = current_country.strip() or "Germany"
    if variant % 2 == 1:
        return CulturalNormsResponse(
            city=city,
            country=country,
            norms=[
                CulturalNorm(
                    id="norm_b1",
                    title="Greetings (Moin & Sie/Du)",
                    why_it_matters=f"In {city}, 'Moin' works any time of day, while formal 'Sie' is expected at offices.",
                    do_tip="Say 'Moin' in shops and use 'Sie' with landlords, doctors, and civic staff until invited to use 'Du'.",
                    dont_tip="Don't switch to first names or informal 'Du' automatically in official appointments.",
                ),
                CulturalNorm(
                    id="norm_b2",
                    title="Bike Lanes (Radwege)",
                    why_it_matters="Red-paved bike paths sit right next to sidewalks and cyclists ride fast.",
                    do_tip="Check both ways before stepping onto red bike lanes and stay on the pedestrian side.",
                    dont_tip="Don't walk or stop to check your phone on marked cycle paths.",
                ),
                CulturalNorm(
                    id="norm_b3",
                    title="Cash & Card Etiquette",
                    why_it_matters="Many small bakeries, kiosks, and cafés still prefer cash (Bargeld) or German Girocard.",
                    do_tip="Keep €20–€30 in cash alongside your card for small purchases.",
                    dont_tip="Don't assume every bakery or street stall accepts foreign credit cards under €10.",
                ),
                CulturalNorm(
                    id="norm_b4",
                    title="Appointments (Terminkultur)",
                    why_it_matters="Doctors, banks, and Bürgeramt offices almost always require a pre-booked Termin.",
                    do_tip="Book online early and cancel at least 24 hours ahead if your plans change.",
                    dont_tip="Don't walk in without checking whether open consultation hours exist.",
                ),
                CulturalNorm(
                    id="norm_b5",
                    title="Shopping Bags & Fast Checkout",
                    why_it_matters="Supermarket cashiers scan rapidly and bags are not free.",
                    do_tip="Bring a reusable tote bag and pack items quickly into your bag or cart.",
                    dont_tip="Don't expect the cashier to bag your groceries for you.",
                ),
            ],
        )
    return CulturalNormsResponse(
        city=city,
        country=country,
        norms=[
            CulturalNorm(
                id="norm_1",
                title="Ruhezeit (Quiet Hours)",
                why_it_matters=(
                    f"In {city}, quiet hours (22:00–06:00 and all day Sunday) are strictly "
                    "respected in apartment buildings."
                ),
                do_tip="Run laundry, vacuuming, and DIY tasks Monday–Saturday between 07:00 and 20:00.",
                dont_tip="Avoid drilling, loud music, or tossing glass bottles into street bins on Sundays.",
            ),
            CulturalNorm(
                id="norm_2",
                title="Sonntagsruhe (Sunday Store Closures)",
                why_it_matters=(
                    f"Supermarkets and retail stores across {country} are closed by law on Sundays "
                    "and public holidays."
                ),
                do_tip="Finish grocery shopping by Saturday evening; use Hauptbahnhof shops only for emergencies.",
                dont_tip="Don't wait until Sunday afternoon to buy essentials or cooking ingredients.",
            ),
            CulturalNorm(
                id="norm_3",
                title="Pfand (Bottle Deposit System)",
                why_it_matters=(
                    "Most plastic bottles, cans, and beer bottles carry a €0.08–€0.25 refundable "
                    "deposit you reclaim at any supermarket."
                ),
                do_tip="Return uncrushed bottles with intact barcodes to the Pfandautomat machine for a voucher.",
                dont_tip="Don't crush plastic deposit bottles or throw Pfand containers into regular trash.",
            ),
            CulturalNorm(
                id="norm_4",
                title="Mülltrennung (Waste Sorting)",
                why_it_matters=(
                    f"Landlords and neighbors in {city} take recycling bins seriously—wrong sorting "
                    "can lead to extra building fees."
                ),
                do_tip="Separate Yellow (packaging), Blue (paper), Brown (organic), Black (residual), and street glass bins.",
                dont_tip="Don't put plastic bags in the organic bin or leave cardboard boxes unflattened.",
            ),
            CulturalNorm(
                id="norm_5",
                title="Pünktlichkeit & Directness",
                why_it_matters=(
                    "Arriving on time and communicating plainly are seen as signs of respect, "
                    "not rudeness."
                ),
                do_tip="Arrive 5 minutes early for appointments and greet people politely with 'Moin' in Hamburg.",
                dont_tip="Don't take brief, direct answers personally—clear communication is standard.",
            ),
        ],
    )


_FALLBACK_NON_VEG_DISHES: list[DishRecommendation] = [
    DishRecommendation(
        id="dish_nv_1",
        name="Dhaka Chicken Bhuna",
        origin_note="Rich, dry-spiced Bangladeshi chicken curry easy to cook with Hamburg supermarket staples.",
        local_ingredients=[
            "Chicken thighs (Hähnchenschenkel)",
            "Red onions (Rote Zwiebeln)",
            "Ginger & garlic (Ingwer & Knoblauch)",
            "Crushed tomatoes (Gehackte Tomaten)",
            "Garam masala & turmeric (Kurkuma)",
        ],
        ingredient_details=[
            IngredientItem(name="Chicken thighs", local_name="Hähnchenschenkel / Hähnchenoberkeulen", source="REWE · EDEKA · Halal butcher (Steindamm)"),
            IngredientItem(name="Red onions", local_name="Rote Zwiebeln", source="Aldi · Lidl · REWE"),
            IngredientItem(name="Ginger & garlic", local_name="Frischer Ingwer & Knoblauch", source="REWE · EDEKA · Lidl"),
            IngredientItem(name="Crushed tomatoes", local_name="Gehackte Tomaten (Dose)", source="Aldi · Lidl · REWE"),
            IngredientItem(name="Turmeric & Garam Masala", local_name="Kurkuma & Garam Masala", source="REWE spice aisle · Asian shop (Steindamm)"),
        ],
        smart_substitutions=[
            "Use Lidl/REWE sunflower (Sonnenblumenöl) or rapeseed oil instead of mustard oil.",
            "Swap green Bangladeshi chilies with fresh jalapeños or Turkish mild peppers (Peperoni).",
        ],
        prep_time_minutes=35,
        diet="Non-Veg",
    ),
    DishRecommendation(
        id="dish_nv_2",
        name="Shorshe Salmon (Mustard Fish)",
        origin_note="Classic Dhaka mustard-gravy fish reimagined with fresh Hamburg supermarket salmon.",
        local_ingredients=[
            "Salmon fillet (Lachsfilet)",
            "Hot mustard (Scharfer Senf)",
            "Turmeric (Kurkuma)",
            "Green chilies (Grüne Peperoni)",
            "Basmati rice (Basmatireis)",
        ],
        ingredient_details=[
            IngredientItem(name="Salmon fillet", local_name="Lachsfilet (frisch / TK)", source="Aldi · Lidl · REWE · EDEKA"),
            IngredientItem(name="Mustard paste & seeds", local_name="Scharfer Senf & Senfkörner", source="REWE · EDEKA · Aldi"),
            IngredientItem(name="Turmeric powder", local_name="Kurkuma gemahlen", source="REWE · dm · Asian market"),
            IngredientItem(name="Green chilies", local_name="Grüne Peperoni / Chili", source="Turkish supermarket · REWE"),
            IngredientItem(name="Basmati rice", local_name="Basmatireis", source="Lidl · Aldi · Asian shop (Steindamm)"),
        ],
        smart_substitutions=[
            "Use salmon (Lachsfilet) or mackerel (Makrele) from Aldi/REWE in place of Hilsa (Ilish).",
            "Blend German Scharfer Senf + a pinch of Senfkörner for quick shorshe paste.",
        ],
        prep_time_minutes=25,
        diet="Non-Veg",
    ),
    DishRecommendation(
        id="dish_nv_3",
        name="Dim Bhuna (Spiced Egg Curry)",
        origin_note="Fast student-favorite Dhaka comfort dish made in under 20 minutes.",
        local_ingredients=[
            "Free-range eggs (Freilandeier)",
            "Onions (Speisezwiebeln)",
            "Tomato paste (Tomatenmark)",
            "Cumin & chili (Kreuzkümmel & Chili)",
            "Fresh cilantro (Frischer Koriander)",
        ],
        ingredient_details=[
            IngredientItem(name="Eggs", local_name="Freilandeier / Bodenhaltung Eier", source="Aldi · Lidl · REWE · Penny"),
            IngredientItem(name="Yellow onions", local_name="Speisezwiebeln", source="Aldi · Lidl · REWE"),
            IngredientItem(name="Tomato paste", local_name="Tomatenmark (dreifach konzentriert)", source="Aldi · Lidl · EDEKA"),
            IngredientItem(name="Ground cumin", local_name="Kreuzkümmel (Cumin) gemahlen", source="REWE · EDEKA · Turkish market"),
            IngredientItem(name="Fresh cilantro", local_name="Frischer Koriander (Bund)", source="Turkish supermarket · EDEKA · REWE"),
        ],
        smart_substitutions=[
            "Turkish markets on Steindamm/Altona sell large fresh Koriander bundles for ~€1.",
            "Add a splash of Zitronensaft (lemon juice) if fresh tomatoes are not tangy enough.",
        ],
        prep_time_minutes=20,
        diet="Non-Veg",
    ),
    DishRecommendation(
        id="dish_nv_4",
        name="Quick Beef Kala Bhuna",
        origin_note="Deep, peppery Bangladeshi braised beef using affordable German stewing cuts.",
        local_ingredients=[
            "Beef goulash cubes (Rindergulasch)",
            "Yellow onions (Zwiebeln)",
            "Black pepper & cardamom (Pfeffer & Kardamom)",
            "Garlic & ginger (Knoblauch & Ingwer)",
            "Bay leaves (Lorbeerblätter)",
        ],
        ingredient_details=[
            IngredientItem(name="Stewing beef cubes", local_name="Rindergulasch", source="Lidl · Aldi · Halal butcher (Steindamm)"),
            IngredientItem(name="Yellow onions", local_name="Speisezwiebeln", source="Aldi · Lidl · REWE"),
            IngredientItem(name="Cardamom & cloves", local_name="Kardamomkapseln & Nelken", source="REWE · EDEKA · Asian shop"),
            IngredientItem(name="Bay leaves", local_name="Lorbeerblätter getrocknet", source="Aldi · Lidl · REWE"),
            IngredientItem(name="Dark soy sauce", local_name="Dunkle Sojasauce", source="REWE · Asian supermarket (Altona/Steindamm)"),
        ],
        smart_substitutions=[
            "Buy pre-cut Rindergulasch to save prep time.",
            "Caramelize onions deeply with 1 tsp Dunkle Sojasauce for signature dark color.",
        ],
        prep_time_minutes=55,
        diet="Non-Veg",
    ),
    DishRecommendation(
        id="dish_nv_5",
        name="Old Dhaka Chicken Tehari",
        origin_note="Aromatic one-pot spiced chicken and rice adapted for busy weeknights.",
        local_ingredients=[
            "Chicken breast or thighs (Hähnchenbrust / Schenkel)",
            "Basmati rice (Basmatireis)",
            "Plain yogurt (Naturjoghurt 3,5%)",
            "Whole cardamom & cloves (Kardamom & Nelken)",
            "Green peas (TK Erbsen)",
        ],
        ingredient_details=[
            IngredientItem(name="Chicken pieces", local_name="Hähnchenbrustfilet / Hähnchenkeulen", source="REWE · Lidl · Halal butcher"),
            IngredientItem(name="Basmati rice", local_name="Basmatireis", source="Aldi · Lidl · Asian shop"),
            IngredientItem(name="Plain yogurt", local_name="Naturjoghurt (3,5% oder Griechischer Joghurt)", source="Aldi · Lidl · Turkish market"),
            IngredientItem(name="Whole spices", local_name="Kardamom, Zimtstangen & Nelken", source="REWE · Asian/Turkish shop"),
            IngredientItem(name="Green peas", local_name="Junge Erbsen (Tiefkühl)", source="Aldi · Lidl · REWE"),
        ],
        smart_substitutions=[
            "Use Turkish/Greek 3.5% Naturjoghurt instead of local doi.",
            "Swap Chinigura rice with fragrant supermarket Basmatireis soaked 20 minutes.",
        ],
        prep_time_minutes=40,
        diet="Non-Veg",
    ),
]

_FALLBACK_VEG_DISHES: list[DishRecommendation] = [
    DishRecommendation(
        id="dish_v_1",
        name="Bangladeshi Masoor Dal",
        origin_note="Everyday Dhaka red lentil comfort soup with crispy garlic-onion tadka.",
        local_ingredients=[
            "Red lentils (Rote Linsen)",
            "Garlic & onion (Knoblauch & Zwiebeln)",
            "Turmeric (Kurkuma)",
            "Tomatoes (Tomaten)",
            "Fresh cilantro (Koriander)",
        ],
        ingredient_details=[
            IngredientItem(name="Red lentils", local_name="Rote Linsen (geschält)", source="dm · REWE · Aldi · Lidl · Turkish market"),
            IngredientItem(name="Garlic & onions", local_name="Knoblauch & Speisezwiebeln", source="Aldi · Lidl · REWE"),
            IngredientItem(name="Turmeric", local_name="Kurkuma gemahlen", source="REWE · dm · Asian shop"),
            IngredientItem(name="Tomatoes", local_name="Strauchtomaten", source="Aldi · Lidl · EDEKA"),
            IngredientItem(name="Fresh cilantro", local_name="Frischer Koriander", source="Turkish market · EDEKA · REWE"),
        ],
        smart_substitutions=[
            "Rote Linsen are stocked in every REWE, Aldi, dm, and Lidl aisle.",
            "Use dried chili flakes (Chiliflocken) if whole dry chilies are unavailable.",
        ],
        prep_time_minutes=25,
        diet="Veg",
    ),
    DishRecommendation(
        id="dish_v_2",
        name="Aloo Bhorta (Spiced Mashed Potato)",
        origin_note="Beloved Dhaka side dish requiring only 5 everyday German pantry ingredients.",
        local_ingredients=[
            "Floury potatoes (Mehligkochende Kartoffeln)",
            "Red onion (Rote Zwiebeln)",
            "Chili flakes (Chiliflocken)",
            "Fresh cilantro (Koriander)",
            "Mustard or olive oil (Senföl / Olivenöl)",
        ],
        ingredient_details=[
            IngredientItem(name="Floury potatoes", local_name="Mehligkochende Kartoffeln", source="Aldi · Lidl · REWE · Penny"),
            IngredientItem(name="Red onion", local_name="Rote Zwiebeln", source="Aldi · Lidl · REWE"),
            IngredientItem(name="Chili flakes", local_name="Chiliflocken / Pul Biber", source="REWE · Turkish market"),
            IngredientItem(name="Fresh cilantro", local_name="Frischer Koriander", source="Turkish market · REWE"),
            IngredientItem(name="Cooking oil", local_name="Senföl oder Natives Olivenöl", source="Asian shop (Steindamm) · REWE"),
        ],
        smart_substitutions=[
            "Choose 'mehligkochend' bags at supermarkets for fluffy mash texture.",
            "Use Turkish Pul Biber + a drop of sharp Senf if mustard oil isn't on hand.",
        ],
        prep_time_minutes=20,
        diet="Veg",
    ),
    DishRecommendation(
        id="dish_v_3",
        name="Begun Bhaja (Crisp Spiced Eggplant)",
        origin_note="Golden pan-seared eggplant rounds spiced with turmeric and chili.",
        local_ingredients=[
            "Eggplant (Aubergine)",
            "Turmeric & paprika (Kurkuma & Paprikapulver)",
            "Wheat flour (Weizenmehl Type 405)",
            "Sunflower oil (Sonnenblumenöl)",
            "Salt & sugar (Salz & Zucker)",
        ],
        ingredient_details=[
            IngredientItem(name="Eggplant", local_name="Aubergine", source="Aldi · Lidl · REWE · Turkish market"),
            IngredientItem(name="Turmeric & paprika", local_name="Kurkuma & Paprika Edelsüß", source="Aldi · Lidl · REWE"),
            IngredientItem(name="All-purpose flour", local_name="Weizenmehl Type 405", source="Aldi · Lidl · REWE"),
            IngredientItem(name="Sunflower oil", local_name="Sonnenblumenöl", source="Aldi · Lidl · Penny"),
        ],
        smart_substitutions=[
            "Slice European Aubergine slightly thinner (1 cm) so the center cooks creamy.",
            "Dust lightly with Weizenmehl Type 405 or Reismehl for crisp edges.",
        ],
        prep_time_minutes=15,
        diet="Veg",
    ),
    DishRecommendation(
        id="dish_v_4",
        name="Rainy-Day Bhuna Khichuri",
        origin_note="Fragrant Dhaka rice-and-lentil one-pot meal perfect for Hamburg's rainy days.",
        local_ingredients=[
            "Basmati rice (Basmatireis)",
            "Red lentils (Rote Linsen)",
            "Potatoes & carrots (Kartoffeln & Möhren)",
            "Ginger & bay leaves (Ingwer & Lorbeerblätter)",
            "Clarified butter (Butterschmalz)",
        ],
        ingredient_details=[
            IngredientItem(name="Basmati rice", local_name="Basmatireis", source="Aldi · Lidl · REWE · Asian shop"),
            IngredientItem(name="Red lentils", local_name="Rote Linsen", source="dm · REWE · Aldi · Lidl"),
            IngredientItem(name="Potatoes & carrots", local_name="Kartoffeln & Möhren / Karotten", source="Aldi · Lidl · EDEKA"),
            IngredientItem(name="Clarified butter / Ghee", local_name="Butterschmalz (z. B. Butaris)", source="REWE · EDEKA · Lidl dairy aisle"),
            IngredientItem(name="Bay leaves & ginger", local_name="Lorbeerblätter & Frischer Ingwer", source="REWE · EDEKA"),
        ],
        smart_substitutions=[
            "Use German Butterschmalz (refrigerated dairy aisle) as a 1:1 ghee substitute.",
            "Substitute moong dal with all Rote Linsen for faster cooking.",
        ],
        prep_time_minutes=35,
        diet="Veg",
    ),
    DishRecommendation(
        id="dish_v_5",
        name="Cholar Dal (Spiced Chickpea Lentils)",
        origin_note="Slightly sweet, aromatic split-chickpea stew great with flatbread or rice.",
        local_ingredients=[
            "Chickpeas (Kichererbsen)",
            "Cumin & cinnamon (Kreuzkümmel & Zimt)",
            "Ginger (Ingwer)",
            "Coconut flakes (Kokosraspel)",
            "Bay leaf (Lorbeerblatt)",
        ],
        ingredient_details=[
            IngredientItem(name="Chickpeas / Chana dal", local_name="Kichererbsen (Dose oder trocken)", source="Aldi · Lidl · REWE · Asian shop"),
            IngredientItem(name="Cumin & cinnamon", local_name="Kreuzkümmel & Zimtstangen", source="REWE · EDEKA · Turkish market"),
            IngredientItem(name="Shredded coconut", local_name="Kokosraspel (Backabteilung)", source="Aldi · Lidl · REWE baking aisle"),
            IngredientItem(name="Ginger & bay leaf", local_name="Frischer Ingwer & Lorbeerblätter", source="REWE · Lidl"),
        ],
        smart_substitutions=[
            "Use canned Kichererbsen lightly mashed if dry chana dal isn't nearby.",
            "Supermarket baking-aisle Kokosraspel adds authentic Dhaka richness.",
        ],
        prep_time_minutes=30,
        diet="Veg",
    ),
]


def get_fallback_cuisine(
    context: SharedContext,
    loved_dishes: list[str] | None = None,
    disliked_dishes: list[str] | None = None,
    variant: int = 0,
) -> CuisineResponse:
    """Return Top 5 local-ingredient dishes from local fallback DB honoring diet, feedback & Set A/B."""
    pool = list(_FALLBACK_VEG_DISHES if context.diet == "Veg" else _FALLBACK_NON_VEG_DISHES)
    loved = set(loved_dishes or [])
    disliked = set(disliked_dishes or [])

    ordered = sorted(
        pool,
        key=lambda d: (
            0 if d.name in loved else 2 if d.name in disliked else 1,
            d.id,
        ),
    )
    if variant % 2 == 1 and not loved and not disliked:
        ordered = list(reversed(ordered))
    return CuisineResponse(dishes=ordered[:5])


def get_fallback_food_label_translation(raw_label_text: str = "") -> FoodLabelTranslation:
    """Return an honest sample/offline English food label & allergen summary."""
    snippet = raw_label_text.strip()
    if snippet and len(snippet) > 12:
        lower = snippet.lower()
        found_allergens = [
            name
            for keyword, name in (
                ("sellerie", "celery"),
                ("celery", "celery"),
                ("gluten", "gluten"),
                ("weizen", "wheat / gluten"),
                ("milch", "milk"),
                ("laktose", "lactose / milk"),
                ("soja", "soy"),
                ("erdnuss", "peanuts"),
                ("nuss", "tree nuts"),
                ("senf", "mustard"),
                ("sesam", "sesame"),
                ("ei", "egg"),
                ("fisch", "fish"),
            )
            if keyword in lower
        ]
        return FoodLabelTranslation(
            dish_or_product="Scanned food label",
            english_summary=(
                f"Detected text: {snippet[:260]}"
                + ("..." if len(snippet) > 260 else "")
            ),
            ingredients=["See detected label text above"],
            allergens=found_allergens or ["None detected automatically — verify original package"],
        )
    return FoodLabelTranslation(
        dish_or_product="Lentil soup (Linsensuppe)",
        english_summary="Lentil soup. Ingredients: red lentils, onion, celery. Allergen: celery.",
        ingredients=["Red lentils (Rote Linsen)", "Onion (Zwiebeln)", "Celery (Sellerie)"],
        allergens=["Celery (Sellerie)"],
    )
