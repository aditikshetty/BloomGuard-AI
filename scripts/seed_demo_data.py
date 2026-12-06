"""Seed realistic demo records for local development and testing."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR / "backend"))

from app import create_app  # noqa: E402
from app.extensions import db  # noqa: E402
from app.models import DiseaseAlert, DiseaseDetection, User, VillageReport, WeatherReport  # noqa: E402
from app.services.recommendation_service import RecommendationService  # noqa: E402
from app.utils.security import hash_password  # noqa: E402


def main() -> None:
    app = create_app("development")
    with app.app_context():
        db.create_all()

        if User.query.filter_by(username="demo_farmer").first() is None:
            farmer = User(
                username="demo_farmer",
                email="farmer@bloomguard.local",
                password_hash=hash_password("BloomGuard123!"),
                full_name="Asha Gowda",
                role="farmer",
                village="Devanahalli",
                district="Bengaluru Rural",
                preferred_language="kn",
            )
            db.session.add(farmer)
            db.session.flush()
        else:
            farmer = User.query.filter_by(username="demo_farmer").first()

        if WeatherReport.query.count() == 0:
            weather = WeatherReport(
                location_name="Devanahalli Cluster",
                village="Devanahalli",
                latitude=13.2473,
                longitude=77.7126,
                temperature_c=21.8,
                humidity_pct=87.0,
                rainfall_mm=5.4,
                wind_speed_kmh=6.2,
                leaf_wetness_hours=9.6,
                condition_summary="Humid Morning Drizzle",
                source="seed-demo",
                disease_risk_index=81.4,
                risk_level="critical",
                favourable_diseases=[
                    {"disease": "Botrytis Blight (Gray Mold)", "risk_score": 84.0}
                ],
            )
            db.session.add(weather)

        if DiseaseDetection.query.count() == 0:
            plan = RecommendationService.get_treatment_plan(
                "Botrytis Blight (Gray Mold)", "rose", "high"
            )
            detection = DiseaseDetection(
                user_id=farmer.id,
                crop_type="rose",
                image_filename="demo_rose_sample.jpg",
                image_path="instance/uploads/demo_rose_sample.jpg",
                image_hash="0" * 64,
                predicted_disease="Botrytis Blight (Gray Mold)",
                disease_category="fungal",
                confidence=0.84,
                severity="high",
                risk_score=80.2,
                recommendation_summary=str(plan["summary"]),
                treatment_plan=plan,
                inference_metadata={
                    "model_name": "bloomguard-blossom-v1",
                    "model_version": "1.0.0",
                },
                village="Devanahalli",
                latitude=13.2473,
                longitude=77.7126,
            )
            db.session.add(detection)

        if VillageReport.query.count() == 0:
            report = VillageReport(
                reporter_id=farmer.id,
                village="Devanahalli",
                district="Bengaluru Rural",
                crop_type="rose",
                disease_name="Botrytis Blight (Gray Mold)",
                affected_area_acres=2.5,
                severity="high",
                cases_count=6,
                latitude=13.2473,
                longitude=77.7126,
                notes="Fuzzy gray lesions observed on polyhouse rose buds after rain.",
                verified=True,
                status="open",
            )
            db.session.add(report)

        if DiseaseAlert.query.count() == 0:
            alert = DiseaseAlert(
                user_id=farmer.id,
                village="Devanahalli",
                disease_name="Botrytis Blight (Gray Mold)",
                severity="critical",
                risk_score=81.4,
                title="Critical Early Warning: Botrytis Blight (Gray Mold) in Devanahalli",
                message="High morning humidity (87%) and wet petals are driving rapid gray mold risk.",
                recommended_action="Switch to drip irrigation and apply Trichoderma bio-fungicide.",
                status="active",
            )
            db.session.add(alert)

        db.session.commit()
        print("Demo data seeded successfully.")


if __name__ == "__main__":
    main()
