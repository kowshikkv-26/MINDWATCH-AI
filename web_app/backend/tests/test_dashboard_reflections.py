import json
from unittest.mock import MagicMock, patch
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from models.models import User, NLPAnalysis, StressSignal
from services.auth_service import get_current_user
from database import get_db
from main import app


def test_analytics_all_sources_includes_external_and_mixed(client, db_session=None):
    """Verify that apply_source_filters includes all sources when source='all'."""
    from conftest import TestingSessionLocal
    db = TestingSessionLocal()
    try:
        user = User(email="dash_test@example.com", name="Dash User", password_hash="pw")
        db.add(user)
        db.commit()
        db.refresh(user)

        # Create analyses from different sources and content origins
        sources = [
            ("manual_text", "USER_AUTHORED", "joy", 0.8, 0.15, "low"),
            ("image_analysis", "USER_AUTHORED", "anger", -0.7, 0.75, "high"),
            ("audio", "USER_AUTHORED", "sadness", -0.5, 0.55, "moderate"),
            ("youtube_video", "EXTERNAL_CONTENT", "fear", -0.6, 0.70, "high"),
            ("youtube_channel", "EXTERNAL_CONTENT", "joy", 0.9, 0.10, "low"),
            ("youtube_live", "EXTERNAL_CONTENT", "surprise", 0.2, 0.40, "moderate"),
            ("comparison", "MIXED", "neutral", 0.0, 0.20, "low"),
        ]

        for s_type, origin, emotion, sent_score, stress_score, stress_level in sources:
            rec = NLPAnalysis(
                user_id=user.id,
                source_type=s_type,
                content_origin=origin,
                dominant_emotion=emotion,
                emotion_confidence=0.9,
                sentiment="positive" if sent_score > 0 else "negative" if sent_score < 0 else "neutral",
                sentiment_score=sent_score,
                emotion_scores=json.dumps({emotion: 0.9}),
            )
            db.add(rec)
            db.flush()
            db.add(StressSignal(
                analysis_id=rec.id,
                stress_score=stress_score,
                stress_level=stress_level,
                signals_json=json.dumps([{"type": "test", "score": stress_score}])
            ))
        db.commit()

        app.dependency_overrides[get_current_user] = lambda: user

        # Test sentiment endpoint
        resp = client.get("/api/analytics/sentiment?period=7d&source=all")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "ok"
        # Total entries should include all 7 sources
        assert data["current"]["total"] == 7
        for s_type, _, _, _, _, _ in sources:
            assert s_type in data["current"]["sources"]

        # Test stress endpoint
        resp_stress = client.get("/api/analytics/stress?period=7d&source=all")
        assert resp_stress.status_code == 200
        stress_data = resp_stress.json()
        assert stress_data["status"] == "ok"
        assert stress_data["distribution"]["high"] == 2  # anger, fear
        assert stress_data["distribution"]["moderate"] == 2 # sadness, surprise
        assert stress_data["distribution"]["low"] == 3 # joy, joy, neutral

        # Test emotions endpoint
        resp_emotions = client.get("/api/analytics/emotions?period=7d&source=all")
        assert resp_emotions.status_code == 200
        emotions_data = resp_emotions.json()
        assert emotions_data["total_entries"] == 7

        # Test trends endpoint
        resp_trends = client.get("/api/analytics/trends?period=7d&source=all")
        assert resp_trends.status_code == 200
        trends_data = resp_trends.json()
        assert len(trends_data["data"]) == 7

        # Test source filtering by specific source (e.g. image_analysis)
        resp_img = client.get("/api/analytics/sentiment?period=7d&source=image_analysis")
        assert resp_img.status_code == 200
        assert resp_img.json()["current"]["total"] == 1

        # Test activity recent endpoint includes tool analyses
        resp_act = client.get("/api/activity/recent?limit=20")
        assert resp_act.status_code == 200
        act_items = resp_act.json()
        categories = [item.get("category") for item in act_items]
        assert "image_analysis" in categories
        assert "comparison" in categories
        assert "youtube_video" in categories

    finally:
        db.close()


def test_analyze_image_persists_reflection_and_stress(client, monkeypatch):
    """Verify POST /analyze/image saves NLPAnalysis and StressSignal to DB."""
    from conftest import TestingSessionLocal
    from app.services import image_processor
    import io

    class MockImageProcessor:
        def detect_emotion(self, image_path, enforce_detection=True):
            return {
                "success": True,
                "face_detected": True,
                "dominant_emotion": "joy",
                "emotions": {"joy": 85.0, "neutral": 15.0},
                "confidence": 0.85,
            }

    monkeypatch.setattr(image_processor, "ImageProcessor", MockImageProcessor)

    db = TestingSessionLocal()
    try:
        user = User(email="img_test@example.com", name="Img User", password_hash="pw")
        db.add(user)
        db.commit()
        db.refresh(user)

        app.dependency_overrides[get_current_user] = lambda: user

        file_payload = {"file": ("test_face.jpg", io.BytesIO(b"dummy image data"), "image/jpeg")}
        resp = client.post("/analyze/image", files=file_payload)
        assert resp.status_code == 200
        data = resp.json()
        assert data["dominant_emotion"] == "joy"
        assert data["sentiment_label"] == "positive"
        assert "stress_score" in data

        # Check DB records
        nlp = db.query(NLPAnalysis).filter(NLPAnalysis.user_id == user.id, NLPAnalysis.source_type == "image_analysis").first()
        assert nlp is not None
        assert nlp.dominant_emotion == "joy"
        assert nlp.sentiment == "positive"

        stress = db.query(StressSignal).filter(StressSignal.analysis_id == nlp.id).first()
        assert stress is not None
        assert stress.stress_level == "low"
    finally:
        db.close()

