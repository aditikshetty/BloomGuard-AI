"""API v1 and web route end-to-end tests."""

from __future__ import annotations

import io


def test_health_and_web_pages(client) -> None:
    health = client.get("/api/v1/health")
    assert health.status_code == 200
    assert health.get_json()["data"]["status"] == "healthy"

    for path in (
        "/",
        "/dashboard",
        "/detection",
        "/early-warning",
        "/outbreak-radar",
        "/voice-assistant",
        "/history",
    ):
        page = client.get(path)
        assert page.status_code == 200


def test_detection_page_includes_camera_capture_and_gallery_upload(client) -> None:
    html = client.get("/detection").get_data(as_text=True)
    assert 'id="camera-btn"' in html
    assert "Take Photo" in html
    assert 'id="camera-file"' in html
    assert 'accept="image/*"' in html
    assert 'capture="environment"' in html
    assert 'id="pick"' in html
    assert "Upload from Gallery" in html


def test_auth_register_login_and_me(client) -> None:
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "username": "ananya_grower",
            "email": "ananya@example.com",
            "password": "StrongPassword123",
            "village": "Mysuru",
        },
    )
    assert reg.status_code == 201
    token = reg.get_json()["data"]["access_token"]

    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.get_json()["data"]["username"] == "ananya_grower"

    login = client.post(
        "/api/v1/auth/login",
        json={"identifier": "ananya_grower", "password": "StrongPassword123"},
    )
    assert login.status_code == 200


def test_detection_api_upload_list_and_detail(client, sample_image_bytes: bytes) -> None:
    create_resp = client.post(
        "/api/v1/detections",
        data={
            "crop_type": "rose",
            "village": "Bengaluru Rural",
            "image": (io.BytesIO(sample_image_bytes), "bloom.png"),
        },
        content_type="multipart/form-data",
    )
    assert create_resp.status_code == 201
    det_id = create_resp.get_json()["data"]["detection"]["id"]

    list_resp = client.get("/api/v1/detections")
    assert list_resp.status_code == 200
    assert list_resp.get_json()["data"]["total"] == 1

    detail_resp = client.get(f"/api/v1/detections/{det_id}")
    assert detail_resp.status_code == 200
    assert detail_resp.get_json()["data"]["crop_type"] == "rose"

    missing_resp = client.get("/api/v1/detections/9999")
    assert missing_resp.status_code == 404

    img_resp = client.get(f"/api/v1/detections/{det_id}/image")
    assert img_resp.status_code == 200
    img_resp.close()

    del_resp = client.delete(f"/api/v1/detections/{det_id}")
    assert del_resp.status_code == 200
    assert client.get("/api/v1/detections").get_json()["data"]["total"] == 0

    client.post(
        "/api/v1/detections",
        data={
            "crop_type": "rose",
            "village": "Mysuru",
            "image": (io.BytesIO(sample_image_bytes), "b2.png"),
        },
        content_type="multipart/form-data",
    )
    clear_resp = client.delete("/api/v1/history")
    assert clear_resp.status_code == 200
    assert clear_resp.get_json()["data"]["deleted_count"] == 1
    assert client.get("/api/v1/detections").get_json()["data"]["total"] == 0


def test_weather_reports_dashboard_history_and_voice_endpoints(client) -> None:
    weather_get = client.get("/api/v1/weather?village=Devanahalli")
    assert weather_get.status_code == 200
    assert "current" in weather_get.get_json()["data"]

    weather_post = client.post(
        "/api/v1/weather/analyse",
        json={
            "village": "Devanahalli",
            "temperature_c": 21.5,
            "humidity_pct": 89.0,
            "rainfall_mm": 6.5,
        },
    )
    assert weather_post.status_code == 201
    alert = weather_post.get_json()["data"]["alert_triggered"]
    assert alert is not None

    report_post = client.post(
        "/api/v1/reports",
        json={
            "village": "Devanahalli",
            "crop_type": "rose",
            "disease_name": "Botrytis Blight (Gray Mold)",
            "cases_count": 4,
            "severity": "moderate",
        },
    )
    assert report_post.status_code == 201

    report_get = client.get("/api/v1/reports")
    assert report_get.status_code == 200
    assert report_get.get_json()["data"]["total"] == 1

    dashboard = client.get("/api/v1/dashboard")
    assert dashboard.status_code == 200
    assert dashboard.get_json()["data"]["metrics"]["active_alerts_count"] >= 1

    ack = client.patch(f"/api/v1/dashboard/alerts/{alert['id']}/acknowledge")
    assert ack.status_code == 200
    assert ack.get_json()["data"]["status"] == "acknowledged"

    history = client.get("/api/v1/history")
    assert history.status_code == 200

    voice = client.post(
        "/api/v1/voice/query",
        json={"transcript": "How do I treat powdery mildew?", "language": "en"},
    )
    assert voice.status_code == 200
    assert voice.get_json()["data"]["intent"] == "disease_treatment"
