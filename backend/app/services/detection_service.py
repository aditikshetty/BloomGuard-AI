"""Detection orchestration service combining image validation, ML, risk fusion, and DB persistence."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from flask import current_app
from werkzeug.datastructures import FileStorage

from app.ml.prediction import predict_blossom_disease
from app.ml.validation import validate_image_bytes
from app.models.alert import DiseaseAlert
from app.models.detection import DiseaseDetection
from app.repositories.detection_repository import DetectionRepository
from app.repositories.report_repository import ReportRepository
from app.services.recommendation_service import RecommendationService
from app.services.risk_service import RiskService
from app.utils.error_handlers import AppError
from app.utils.security import build_safe_upload_path, compute_sha256_bytes
from app.utils.validators import sanitize_text, validate_coordinates, validate_crop_type


class DetectionService:
    """Coordinates end-to-end blossom disease inspection and early warning generation."""

    @staticmethod
    def run_detection(
        file_storage: FileStorage | None,
        crop_type: str | None = None,
        village: str | None = None,
        latitude: float | None = None,
        longitude: float | None = None,
        user_id: int | None = None,
    ) -> dict[str, Any]:
        if file_storage is None or not file_storage.filename:
            raise AppError(
                "An image file ('image') is required.", status_code=400, code="MISSING_IMAGE"
            )

        normalized_crop = validate_crop_type(crop_type)
        resolved_village = sanitize_text(
            village or current_app.config.get("DEFAULT_VILLAGE", "Bengaluru Rural"), 120
        )
        lat, lon = validate_coordinates(latitude, longitude)

        raw_bytes = file_storage.read()
        max_bytes = int(current_app.config.get("MAX_CONTENT_LENGTH", 10 * 1024 * 1024))
        validated = validate_image_bytes(raw_bytes, file_storage.filename, max_bytes=max_bytes)

        registry_path = current_app.config.get("MODEL_REGISTRY_PATH")
        prediction = predict_blossom_disease(
            validated,
            crop_type=normalized_crop,
            registry_path=registry_path,
        )

        latest_weather = ReportRepository.get_latest_weather_for_village(resolved_village)
        weather_risk = latest_weather.disease_risk_index if latest_weather else None
        combined_risk = RiskService.combine_detection_and_weather_risk(
            predicted_disease=prediction.predicted_disease,
            confidence=prediction.confidence,
            severity=prediction.severity,
            weather_risk_index=weather_risk,
            is_reliable=prediction.is_reliable,
        )

        treatment_plan = RecommendationService.get_treatment_plan(
            disease_name=prediction.predicted_disease,
            crop_type=normalized_crop,
            severity=prediction.severity,
            is_reliable=prediction.is_reliable,
            verified_support=prediction.is_verified_diagnosis,
        )

        unique_name, destination_path = build_safe_upload_path(
            current_app.config["UPLOAD_FOLDER"],
            file_storage.filename,
            validated.extension,
        )
        destination_path.write_bytes(validated.raw_bytes)
        image_hash = compute_sha256_bytes(validated.raw_bytes)

        record = DiseaseDetection(
            user_id=user_id,
            crop_type=normalized_crop,
            image_filename=unique_name,
            image_path=str(destination_path),
            image_hash=image_hash,
            predicted_disease=prediction.predicted_disease,
            disease_category=prediction.disease_category,
            confidence=prediction.confidence,
            severity=prediction.severity,
            risk_score=combined_risk,
            recommendation_summary=str(treatment_plan["summary"]),
            treatment_plan=treatment_plan,
            inference_metadata={
                "model_name": prediction.model_name,
                "model_version": prediction.model_version,
                "is_trained_model": prediction.is_trained_model,
                "is_verified_diagnosis": prediction.is_verified_diagnosis,
                "is_reliable": prediction.is_reliable,
                "unreliable_reason": prediction.unreliable_reason,
                "training_status": prediction.training_status,
                "top_candidate_class": prediction.top_candidate_class,
                "dimensions": list(prediction.image_dimensions),
                "class_probabilities": prediction.class_probabilities,
                "class_index_mapping": prediction.class_index_mapping,
                "preprocessing_spec": prediction.preprocessing_spec,
                "quality_metrics": prediction.quality_metrics,
                "extracted_features": prediction.features,
                "weather_risk_used": weather_risk,
                "risk_status": "evaluated" if prediction.is_reliable else "unknown",
                "development_mode": bool(current_app.debug or current_app.testing),
            },
            village=resolved_village,
            latitude=lat,
            longitude=lon,
        )
        saved = DetectionRepository.create(record)

        triggered_alert = None
        if (
            prediction.is_reliable
            and prediction.predicted_disease != "Healthy Blossom"
            and (prediction.severity in {"high", "critical"} or combined_risk >= 70.0)
        ):
            alert = DiseaseAlert(
                user_id=user_id,
                detection_id=saved.id,
                village=resolved_village,
                disease_name=prediction.predicted_disease,
                severity="critical" if combined_risk >= 85.0 else "high",
                risk_score=combined_risk,
                title=f"Visual Screening Alert: {prediction.predicted_disease} signs in {resolved_village}",
                message=(
                    f"{normalized_crop.replace('_', ' ').title()} scan flagged visual signs of "
                    f"{prediction.predicted_disease} ({prediction.confidence * 100:.1f}% score, "
                    f"risk {combined_risk:.1f}/100). Expert confirmation recommended."
                ),
                recommended_action=str(treatment_plan["summary"]),
                status="active",
            )
            triggered_alert = ReportRepository.create_alert(alert).to_dict()

        return {
            "detection": saved.to_dict(),
            "alert_triggered": triggered_alert,
        }

    @staticmethod
    def list_detections(filters: dict[str, Any]) -> dict[str, Any]:
        page = int(filters.get("page", 1))
        per_page = int(filters.get("per_page", 20))
        items, total = DetectionRepository.list_paginated(
            page=page,
            per_page=per_page,
            crop_type=filters.get("crop_type"),
            disease=filters.get("disease"),
            severity=filters.get("severity"),
            village=filters.get("village"),
        )
        return {
            "items": [item.to_dict() for item in items],
            "total": total,
            "page": page,
            "per_page": per_page,
        }

    @staticmethod
    def get_detection(detection_id: int) -> dict[str, Any]:
        record = DetectionRepository.get_by_id(detection_id)
        if not record:
            raise AppError(
                f"Detection #{detection_id} not found.", status_code=404, code="DETECTION_NOT_FOUND"
            )
        return record.to_dict()

    @staticmethod
    def _remove_upload_if_local(filename: str | None) -> None:
        if not filename:
            return
        upload_root = Path(current_app.config["UPLOAD_FOLDER"]).resolve()
        candidate = (upload_root / filename).resolve()
        if upload_root in candidate.parents and candidate.is_file():
            candidate.unlink(missing_ok=True)

    @classmethod
    def delete_detection(cls, detection_id: int) -> dict[str, Any]:
        deleted = DetectionRepository.delete_by_id(detection_id)
        if not deleted:
            raise AppError(
                f"Detection #{detection_id} not found.", status_code=404, code="DETECTION_NOT_FOUND"
            )
        cls._remove_upload_if_local(deleted.image_filename)
        return {"deleted_id": detection_id}

    @classmethod
    def clear_history(cls) -> dict[str, Any]:
        filenames = DetectionRepository.delete_all()
        for name in filenames:
            cls._remove_upload_if_local(name)
        return {"deleted_count": len(filenames)}
