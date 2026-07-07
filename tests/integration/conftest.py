import pytest
from fastapi.testclient import TestClient

from src.main import app
from src.db.session import SessionLocal
from src.db.deps import get_db


# 🔹 override DB dependency
def override_get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture
def client():
    return TestClient(app)
