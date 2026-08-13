import pytest
from fastapi.testclient import TestClient

from api.main import app
from db.postgres_store import shared_store
from db.redis_cache import RedisCache

client = TestClient(app)

def test_api_health_check_responds_200():
    response = client.get("/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["api_version"] == "v1"
    assert "postgres" in data
    assert "redis" in data

@pytest.mark.asyncio
async def test_infrastructure_sanity():
    # Attempt to connect to stores to ensure environment is mostly sane
    await shared_store.connect()
    # It might be degraded if no DB is running, but it shouldn't crash the app
    assert shared_store.available in (True, False)
    
    cache = RedisCache()
    await cache.connect()
    assert cache.available in (True, False)
    
    await shared_store.close()
    await cache.close()
