import pytest
from fastapi.testclient import TestClient
from main import app
from database import get_db, Base
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from services.auth_service import get_current_user
from models.models import User, Report, JournalEntry
import json

SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)

@pytest.fixture(scope="module")
def setup_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)

def test_empty_report_fails(setup_db):
    db = TestingSessionLocal()
    user = User(name="Report User", email="report@test.com", password_hash="test")
    db.add(user)
    db.commit()
    
    app.dependency_overrides[get_current_user] = lambda: user
    
    # Generate 7d report without any journal entries should fail with 400 Insufficient data
    response = client.post("/api/reports/generate", json={"period": "7d"})
    assert response.status_code == 400
    assert "Not enough data" in response.json()["detail"]

def test_report_generation(setup_db):
    db = TestingSessionLocal()
    user = db.query(User).filter(User.email=="report@test.com").first()
    app.dependency_overrides[get_current_user] = lambda: user
    
    # Add dummy journal entry
    je = JournalEntry(user_id=user.id, text="I feel very happy today!")
    db.add(je)
    db.commit()
    db.refresh(je)
    
    from models.models import NLPAnalysis
    nlp = NLPAnalysis(
        user_id=user.id,
        source_type="journal",
        source_id=je.id,
        sentiment="positive",
        sentiment_score=0.9,
        dominant_emotion="joy",
        emotion_confidence=0.9,
        emotion_scores="{}"
    )
    db.add(nlp)
    db.commit()
    
    response = client.post("/api/reports/generate", json={"period": "7d", "include_ai_reflection": False})
    assert response.status_code == 200
    data = response.json()
    assert data["report_type"] == "7d"
    assert "id" in data
    
    report_id = data["id"]
    
    # Fetch report list
    response = client.get("/api/reports")
    assert response.status_code == 200
    assert len(response.json()) >= 1
    
    # Fetch specific report json
    response = client.get(f"/api/reports/{report_id}")
    assert response.status_code == 200
    assert response.json()["id"] == report_id
    
    # Download JSON
    response = client.get(f"/api/reports/{report_id}/download?format=json")
    assert response.status_code == 200
    dl_data = response.json()
    assert "product" in dl_data
    assert "data_sources" in dl_data
    assert dl_data["data_sources"]["journal"] == 1
    
    # Download PDF
    response = client.get(f"/api/reports/{report_id}/download?format=pdf")
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    
    # User isolation
    user2 = User(name="User2", email="user2@test.com", password_hash="hash")
    db.add(user2)
    db.commit()
    app.dependency_overrides[get_current_user] = lambda: user2
    
    response = client.get(f"/api/reports/{report_id}")
    assert response.status_code == 404
    
    # Delete report
    app.dependency_overrides[get_current_user] = lambda: user
    response = client.delete(f"/api/reports/{report_id}")
    assert response.status_code == 204
    
    response = client.get(f"/api/reports/{report_id}")
    assert response.status_code == 404

def test_valid_custom_report_uses_selected_range(setup_db):
    db = TestingSessionLocal()
    user = db.query(User).filter(User.email == "report@test.com").first()
    app.dependency_overrides[get_current_user] = lambda: user

    # Add dummy journal entry within range
    import datetime
    je = JournalEntry(user_id=user.id, text="I feel very happy today!")
    db.add(je)
    db.commit()
    db.refresh(je)
    
    from models.models import NLPAnalysis
    nlp = NLPAnalysis(
        user_id=user.id,
        source_type="journal",
        source_id=je.id,
        sentiment="positive",
        sentiment_score=0.9,
        dominant_emotion="joy",
        emotion_confidence=0.9,
        emotion_scores="{}"
    )
    db.add(nlp)
    db.commit()
    
    response = client.post("/api/reports/generate", json={
        "period": "custom",
        "start_date": "2020-01-01T00:00:00Z",
        "end_date": "2030-01-01T00:00:00Z"
    })
    assert response.status_code == 200
    report_id = response.json()["id"]

    download = client.get(f"/api/reports/{report_id}/download?format=json")
    assert download.status_code == 200
    assert download.json()["report_period"]["type"] == "custom"
    assert download.json()["data_sources"]["total"] >= 1


def test_custom_report_invalid_dates(setup_db):
    user = TestingSessionLocal().query(User).first()
    app.dependency_overrides[get_current_user] = lambda: user
    
    response = client.post("/api/reports/generate", json={
        "period": "custom",
        "start_date": "2026-09-24T00:00:00Z",
        "end_date": "2026-09-20T00:00:00Z" # Before start
    })
    assert response.status_code == 400
    assert "Start date must be before end date" in response.json()["detail"]
