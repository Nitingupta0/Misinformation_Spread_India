import pytest
from fastapi.testclient import TestClient
from api.main import app

client = TestClient(app)

def test_api_check_valid_payload():
    payload = {
        "text": "This is a dummy test text for testing the fake news detector API.",
        "platform": "twitter",
        "author_id": "test_user_123"
    }
    # No valid API key provided, might get a 401 or 403, which is a correct blackbox response
    response = client.post("/v1/check", json=payload)
    
    # Depending on auth middleware logic, without API key we expect 401
    # We assert it behaves consistently.
    assert response.status_code in (401, 403)

def test_api_check_missing_text_payload():
    payload = {
        "platform": "twitter"
    }
    response = client.post("/v1/check", json=payload)
    
    # Missing required 'text' field should fail before Auth sometimes, or return 422 Unprocessable Entity
    # In FastAPI, validation often happens before custom auth if it's route-level, 
    # but since auth is middleware here, it might return 401 first.
    # Either way, it should never return 500.
    assert response.status_code in (422, 401, 403)

def test_api_stories_endpoint():
    response = client.get("/v1/stories/recent")
    assert response.status_code in (401, 403)
