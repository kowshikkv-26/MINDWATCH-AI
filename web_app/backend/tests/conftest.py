import os

# The normal test suite must never make an external LLM call. Provider tests
# instantiate HuggingFaceProvider with a mock client explicitly; the opt-in
# integration test constructs its own provider.
os.environ["AI_PROVIDER"] = "fallback"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from database import Base, get_db
from models.models import User, JournalEntry, UserSettings, NLPAnalysis
from main import app

SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)

def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c

@pytest.fixture(scope="function", autouse=True)
def restore_dependency_overrides():
    """Prevent temporary auth overrides from leaking across test modules."""
    original_overrides = app.dependency_overrides.copy()
    yield
    app.dependency_overrides.clear()
    app.dependency_overrides.update(original_overrides)


@pytest.fixture(scope="function", autouse=True)
def setup_db():
    # Some integration tests temporarily override authentication. Restore the
    # dependency registry after every test so overrides cannot leak into the
    # next test module.
    original_overrides = app.dependency_overrides.copy()

    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    try:
        yield
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(original_overrides)
