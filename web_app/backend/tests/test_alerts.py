import pytest
from fastapi.testclient import TestClient
from main import app
from database import SessionLocal
from models.models import User, AlertLog, UserSettings
from services.whatsapp_service import WhatsAppAlertService

client = TestClient(app)


@pytest.fixture(autouse=True)
def mock_twilio_dispatch(monkeypatch):
    monkeypatch.setattr(
        WhatsAppAlertService,
        "send_via_twilio",
        lambda *args, **kwargs: (True, "Mocked Twilio Dispatch (SID: SM_MOCK_123)", "SM_MOCK_123")
    )
    monkeypatch.setattr(
        WhatsAppAlertService,
        "send_via_telegram",
        lambda *args, **kwargs: (True, "Mocked Telegram Dispatch (Message ID: 999)", "999")
    )


def test_get_alert_config():
    response = client.get("/api/alerts/config")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "config" in data
    assert data["config"]["threshold"] == 0.68


def test_update_alert_config():
    response = client.post("/api/alerts/config", json={
        "whatsapp_enabled": True,
        "whatsapp_number": "+919876543210",
        "stress_alert_threshold": 0.68,
        "whatsapp_provider": "twilio"
    })
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["config"]["to_number"] == "+919876543210"
    assert data["config"]["threshold"] == 0.68


def test_send_test_alert():
    client.post("/api/alerts/config", json={
        "whatsapp_enabled": True,
        "whatsapp_number": "+919876543210",
        "whatsapp_provider": "twilio"
    })
    response = client.post("/api/alerts/test", json={
        "phone_number": "+919876543210",
        "custom_message": "Test Stress Alert message"
    })
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["recipient"] == "+919876543210"
    assert "alert_log_id" in data


def test_alert_history():
    client.post("/api/alerts/config", json={
        "whatsapp_enabled": True,
        "whatsapp_number": "+919876543210",
        "whatsapp_provider": "twilio"
    })
    # Send a test alert first so history has at least 1 record
    client.post("/api/alerts/test", json={
        "phone_number": "+919876543210",
        "custom_message": "History test message"
    })
    response = client.get("/api/alerts/history")
    assert response.status_code == 200
    logs = response.json()
    assert isinstance(logs, list)
    assert len(logs) >= 1
    assert logs[0]["recipient"] == "+919876543210"


def test_whatsapp_service_threshold_trigger():
    from conftest import TestingSessionLocal
    db = TestingSessionLocal()
    try:
        # Below threshold (0.50 < 0.68, PSS-10 Moderate 20/40) -> should NOT trigger
        alert_below = WhatsAppAlertService.check_and_send_stress_alert(
            stress_score=0.50,
            dominant_emotion="sadness",
            source="unit_test",
            db=db,
            force=False
        )
        assert alert_below is None

        # Above threshold (0.75 >= 0.68, PSS-10 High 30/40) -> should trigger alert
        alert_above = WhatsAppAlertService.check_and_send_stress_alert(
            stress_score=0.75,
            dominant_emotion="fear",
            source="unit_test_stress",
            db=db,
            force=True
        )
        assert alert_above is not None
        assert alert_above.stress_score == 0.75
        assert alert_above.threshold == 0.68
        assert "STRESS ALERT" in alert_above.message_content
    finally:
        db.close()


def test_telegram_alert_config_and_test(monkeypatch):
    monkeypatch.setattr(
        WhatsAppAlertService,
        "send_via_telegram",
        lambda *args, **kwargs: (True, "Mocked Telegram Dispatch (Message ID: 999)", "999")
    )
    update_res = client.post("/api/alerts/config", json={
        "whatsapp_enabled": True,
        "whatsapp_provider": "telegram",
        "telegram_bot_token": "123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11",
        "telegram_chat_id": "987654321",
        "stress_alert_threshold": 0.68
    })
    assert update_res.status_code == 200
    cfg = update_res.json()["config"]
    assert cfg["provider"] == "telegram"
    assert cfg["telegram_chat"] == "987654321"
    assert cfg["is_telegram_configured"] is True

    test_res = client.post("/api/alerts/test", json={
        "custom_message": "🚨 HIGH STRESS ALERT Test"
    })
    assert test_res.status_code == 200
    test_data = test_res.json()
    assert test_data["status"] == "ok"
    assert test_data["provider"] == "telegram"
    assert test_data["recipient"] == "tg:987654321"


def test_interactive_alerts_ignore_polling_cooldown():
    from conftest import TestingSessionLocal
    from services.whatsapp_service import _RECENT_ALERTS

    db = TestingSessionLocal()
    try:
        _RECENT_ALERTS.clear()
        client.post("/api/alerts/config", json={
            "whatsapp_enabled": True,
            "whatsapp_provider": "telegram",
            "telegram_bot_token": "123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11",
            "telegram_chat_id": "987654321",
            "stress_alert_threshold": 0.68,
        })
        first = WhatsAppAlertService.check_and_send_stress_alert(
            stress_score=0.70,
            dominant_emotion="sadness",
            source="manual_text",
            db=db,
        )
        second = WhatsAppAlertService.check_and_send_stress_alert(
            stress_score=0.72,
            dominant_emotion="fear",
            source="manual_text",
            db=db,
        )
        assert first is not None and first.status == "sent"
        assert second is not None and second.status == "sent"

        poll1 = WhatsAppAlertService.check_and_send_stress_alert(
            stress_score=0.75,
            dominant_emotion="anger",
            source="screen_analysis",
            db=db,
        )
        poll2 = WhatsAppAlertService.check_and_send_stress_alert(
            stress_score=0.76,
            dominant_emotion="anger",
            source="screen_analysis",
            db=db,
        )
        assert poll1 is not None and poll1.status == "sent"
        assert poll2 is None
    finally:
        _RECENT_ALERTS.clear()
        db.close()

