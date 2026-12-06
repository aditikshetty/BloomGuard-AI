"""Agronomic treatment and preventive recommendation service."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class TreatmentGuidance:
    """Structured organic, cultural, and targeted interventions for a disease."""

    summary: str
    immediate_actions: list[str]
    organic_remedies: list[str]
    chemical_options: list[str]
    prevention_tips: list[str]

    def to_dict(self) -> dict[str, object]:
        return {
            "summary": self.summary,
            "immediate_actions": self.immediate_actions,
            "organic_remedies": self.organic_remedies,
            "chemical_options": self.chemical_options,
            "prevention_tips": self.prevention_tips,
        }


_TREATMENT_CATALOG: dict[str, TreatmentGuidance] = {
    "Healthy Blossom": TreatmentGuidance(
        summary="No visible lesions flagged in preliminary visual screening. Maintain morning root-zone irrigation and routine scouting.",
        immediate_actions=["Continue normal pollination and flower-harvest observation."],
        organic_remedies=[],
        chemical_options=[],
        prevention_tips=[
            "Water at root zone before 9:00 AM so petals dry quickly.",
            "Keep bed spacing open for morning airflow.",
        ],
    ),
    "Botrytis Blight (Gray Mold)": TreatmentGuidance(
        summary="Remove visibly infected blooms, reduce canopy humidity, and protect unopened buds.",
        immediate_actions=[
            "Prune and bag all spotted or fuzzy-gray blooms—do not compost them.",
            "Stop overhead misting immediately and switch to drip/base watering.",
        ],
        organic_remedies=[
            "Spray Trichoderma harzianum or Bacillus subtilis bio-fungicide at dusk.",
            "Apply diluted potassium bicarbonate solution (5 g/L) on surrounding foliage.",
        ],
        chemical_options=[
            "Rotate captan or fenhexamid label-rate blossom protectant if humidity stays above 85%."
        ],
        prevention_tips=[
            "Ventilate shade nets/polyhouses before nightfall to avoid condensation on petals.",
            "Space plants to shorten leaf and petal wetness duration.",
        ],
    ),
    "Powdery Mildew": TreatmentGuidance(
        summary="Improve sunlight exposure and airflow around buds showing white powdery patches.",
        immediate_actions=[
            "Snip heavily coated shoots and wipe tools with 70% alcohol between beds.",
        ],
        organic_remedies=[
            "Spray cold-pressed neem oil (3 ml/L + mild soap emulsifier) in late afternoon.",
            "Apply wettable sulfur (2 g/L) when daytime temperatures are below 30°C.",
        ],
        chemical_options=[
            "Use myclobutanil or azoxystrobin targeted rotation only for severe bud infection."
        ],
        prevention_tips=[
            "Avoid excess nitrogen fertilizer that triggers soft, mildew-prone shoots.",
            "Ensure at least 6 hours of direct morning sunlight.",
        ],
    ),
    "Black Spot": TreatmentGuidance(
        summary="Prune spotted petals and leaves, clear fallen debris, and prevent soil-splash wetting.",
        immediate_actions=[
            "Collect and destroy infected petals and fallen leaves around the stem base.",
            "Apply clean straw or coco-peat mulch to block soil splash during rain.",
        ],
        organic_remedies=[
            "Spray copper oxychloride (organic-approved rate) or neem + baking soda foliar wash.",
        ],
        chemical_options=[
            "Alternate chlorothalonil or mancozeb protectant sprays every 7–10 days during monsoon."
        ],
        prevention_tips=[
            "Irrigate strictly at soil level; avoid wetting buds late in the day.",
        ],
    ),
    "Petal Rust": TreatmentGuidance(
        summary="Isolate rust-pustule stems promptly and keep flower foliage dry.",
        immediate_actions=[
            "Remove rust-spotted sepals and lower leaves before orange spores blow across beds.",
        ],
        organic_remedies=[
            "Dust or spray wettable sulfur (2 g/L) over leaf undersides in cool morning hours.",
            "Use garlic-clove + neem botanical extract every 7 days.",
        ],
        chemical_options=[
            "Apply propiconazole or tebuconazole at recommended floriculture dilution if spreading."
        ],
        prevention_tips=[
            "Inspect nursery cuttings before transplanting into main flower rows.",
        ],
    ),
    "Bacterial Petal Spot": TreatmentGuidance(
        summary="Halt overhead irrigation and sanitize pruning shears between plants.",
        immediate_actions=[
            "Avoid working in wet flower beds so bacteria are not carried between plants.",
            "Disinfect secateurs after every row with diluted bleach or alcohol.",
        ],
        organic_remedies=[
            "Apply fixed copper hydroxide spray at low bud-safe concentration.",
            "Introduce Pseudomonas fluorescens bio-control drench around roots.",
        ],
        chemical_options=[
            "Consult local horticulture officer before using copper + bactericide rotations."
        ],
        prevention_tips=[
            "Install rain shelters over high-value cut-flower beds during heavy showers.",
        ],
    ),
}


class RecommendationService:
    """Provides treatment guidance only when disease-specific evidence is verified."""

    @staticmethod
    def get_treatment_plan(
        disease_name: str,
        crop_type: str = "general_flower",
        severity: str = "moderate",
        is_reliable: bool = True,
        verified_support: bool = False,
    ) -> dict[str, object]:
        if not is_reliable or severity == "unknown":
            return {
                "summary": (
                    "Unable to identify reliably. Upload a sharp, well-lit close-up of the flower "
                    "or consult a local agricultural expert before applying any treatment."
                ),
                "immediate_actions": [
                    "Retake the photo in bright daylight with the blossom sharply in focus.",
                    "Consult a local horticulture officer or plant clinic for laboratory confirmation.",
                ],
                "organic_remedies": [],
                "chemical_options": [],
                "prevention_tips": [
                    "Avoid spraying neem oil or fungicides without confirming the causal pathogen."
                ],
                "crop_type": crop_type,
                "urgency": "consult_expert",
                "treatment_advisory_status": "abstained_no_reliable_match",
            }

        if disease_name == "Healthy Blossom":
            plan = _TREATMENT_CATALOG["Healthy Blossom"].to_dict()
            plan["crop_type"] = crop_type
            plan["urgency"] = "none"
            plan["treatment_advisory_status"] = "healthy_observation_only"
            return plan

        guidance = _TREATMENT_CATALOG.get(disease_name)
        if guidance is None:
            return RecommendationService.get_treatment_plan(
                disease_name,
                crop_type=crop_type,
                severity="unknown",
                is_reliable=False,
                verified_support=False,
            )

        # Do not dispense automatic neem-oil or chemical pesticide prescriptions without a verified trained model.
        if not verified_support:
            return {
                "summary": (
                    f"Visual screening indicates symptoms resembling {disease_name} "
                    "(unverified heuristic baseline — not a confirmed diagnosis). "
                    "Confirm with an agricultural expert before applying neem oil or fungicides."
                ),
                "immediate_actions": list(guidance.immediate_actions),
                "organic_remedies": [],
                "chemical_options": [],
                "prevention_tips": list(guidance.prevention_tips),
                "crop_type": crop_type,
                "urgency": "consult_expert",
                "treatment_advisory_status": "screening_cultural_hygiene_only",
            }

        plan = guidance.to_dict()
        plan["crop_type"] = crop_type
        plan["urgency"] = "urgent" if severity in {"high", "critical"} else "routine"
        plan["treatment_advisory_status"] = "verified_model_supported"
        if crop_type == "jasmine":
            plan["crop_note"] = (
                "Harvest open jasmine buds before spraying; observe a 48-hour safe harvest interval."
            )
        elif crop_type == "rose" and disease_name == "Black Spot":
            plan["crop_note"] = (
                "Prune inner rose canopy canes to boost airflow around emerging buds."
            )
        return plan
