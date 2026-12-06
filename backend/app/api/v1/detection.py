"""Detection API endpoints under /api/v1/detections."""

from __future__ import annotations

from pathlib import Path

from flask import Blueprint, current_app, g, jsonify, request, send_file

from app.repositories.detection_repository import DetectionRepository
from app.schemas.detection import DetectionListQuerySchema, DetectionUploadQuerySchema
from app.services.detection_service import DetectionService
from app.utils.error_handlers import AppError
from app.utils.security import optional_auth

detection_bp = Blueprint("detection_v1", __name__, url_prefix="/detections")

_upload_schema = DetectionUploadQuerySchema()
_list_schema = DetectionListQuerySchema()


@detection_bp.post("")
@optional_auth
def create_detection():
    """Run AI/ML blossom disease inference on an uploaded flower image."""
    meta = _upload_schema.load(request.form.to_dict())
    image_file = request.files.get("image")
    result = DetectionService.run_detection(
        file_storage=image_file,
        crop_type=meta.get("crop_type"),
        village=meta.get("village"),
        latitude=meta.get("latitude"),
        longitude=meta.get("longitude"),
        user_id=getattr(g, "current_user_id", None),
    )
    return jsonify({"success": True, "data": result}), 201


@detection_bp.get("")
def list_detections():
    """Return paginated blossom disease detections."""
    filters = _list_schema.load(request.args.to_dict())
    result = DetectionService.list_detections(filters)
    return jsonify({"success": True, "data": result}), 200


@detection_bp.get("/<int:detection_id>")
def get_detection(detection_id: int):
    """Fetch a single detection record by ID."""
    result = DetectionService.get_detection(detection_id)
    return jsonify({"success": True, "data": result}), 200


@detection_bp.delete("/<int:detection_id>")
def delete_detection(detection_id: int):
    """Delete a single detection record from history."""
    result = DetectionService.delete_detection(detection_id)
    return jsonify({"success": True, "data": result}), 200


@detection_bp.get("/<int:detection_id>/image")
def get_detection_image(detection_id: int):
    """Serve the stored uploaded flower image safely for thumbnail and result preview."""
    record = DetectionRepository.get_by_id(detection_id)
    if not record:
        raise AppError(
            f"Detection #{detection_id} not found.", status_code=404, code="DETECTION_NOT_FOUND"
        )
    upload_root = Path(current_app.config["UPLOAD_FOLDER"]).resolve()
    candidate = (upload_root / record.image_filename).resolve()
    if upload_root not in candidate.parents or not candidate.is_file():
        raise AppError(
            "Detection image file is unavailable.", status_code=404, code="IMAGE_NOT_FOUND"
        )
    return send_file(candidate)
