import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.security import validate_password_strength, sanitize_html, SlideWindowRateLimiter
from app.routers.stadium import _stadium_status_cache
from app.database import db_instance
import time

client = TestClient(app)

# 1. Test HTML XSS Sanitization
def test_html_sanitizer():
    xss_payload = "<script>alert('xss')</script>Hello & Welcome"
    sanitized = sanitize_html(xss_payload)
    # Output should have stripped the script tag and escaped '&'
    assert "<script>" not in sanitized
    assert "&amp;" in sanitized
    assert "Hello" in sanitized

# 2. Test Password Complexity Rules
def test_password_strength_validator():
    # Weak passwords should fail
    with pytest.raises(ValueError, match="at least 8 characters"):
        validate_password_strength("Short1!")
        
    with pytest.raises(ValueError, match="at least one uppercase letter"):
        validate_password_strength("nouppercase12@")
        
    with pytest.raises(ValueError, match="at least one number"):
        validate_password_strength("NoNumbersAtAll@")
        
    with pytest.raises(ValueError, match="at least one special character"):
        validate_password_strength("NoSpecialSymbols12")
        
    # Strong password should pass
    try:
        validate_password_strength("StrongPassword123!")
    except ValueError:
        pytest.fail("Strong password raised ValueError unexpectedly!")

# 3. Test In-Memory Sliding-Window Rate Limiter
def test_rate_limiter_exceeded():
    limiter = SlideWindowRateLimiter(limit=5, window=10)
    # 5 requests should pass
    for _ in range(5):
        limiter.check_rate("192.168.1.1")
    
    # 6th request should raise HTTP 429
    from fastapi import HTTPException
    with pytest.raises(HTTPException) as exc_info:
        limiter.check_rate("192.168.1.1")
    assert exc_info.value.status_code == 429

# 4. Test Stadium Status Response Caching
def test_stadium_status_caching():
    # Clear cache first
    _stadium_status_cache.clear()
    
    # First request calculates and caches
    res1 = client.get("/api/v1/stadium/status?state=live_match")
    assert res1.status_code == 200
    assert "live_match" in _stadium_status_cache
    
    # Second request should fetch from cache instantly
    # We alter cache directly to test if it is fetched
    _stadium_status_cache["live_match"] = {"cached": True}
    res2 = client.get("/api/v1/stadium/status?state=live_match")
    assert res2.json().get("cached") is True

    # Bypassing cache should recalculate
    res3 = client.get("/api/v1/stadium/status?state=live_match&bypass_cache=true")
    assert res3.status_code == 200
    assert "gates" in res3.json()

# 5. Test AI Emergency Incident Auto-Reporting
@pytest.mark.asyncio
async def test_ai_emergency_incident_auto_report():
    emergency_query = {
        "message": "Someone collapsed near food court taco goal, they are bleeding",
        "role": "Fan",
        "language": "en",
        "lat": 19.4326,
        "lng": -99.1332,
        "accessibility": False,
        "stadium_state": "live_match"
    }
    # Send request
    res = client.post("/api/v1/ai/chat", json=emergency_query)
    assert res.status_code == 200
    assert "dispatched" in res.json()["response"].lower() or "emergencia" in res.json()["response"].lower() or "emergency" in res.json()["response"].lower()
    
    # Check if incident is auto-registered in DB
    incidents = await db_instance.get_collection_data("incidents")
    assert len(incidents) > 0
    # At least one should match category medical and severity critical
    assert any(i["category"] == "medical" and i["severity"] == "critical" for i in incidents)

# 6. Test Navigation Edge Cases
def test_navigation_edge_cases():
    # Identical start/end coordinates (should resolve to start/end node instantly)
    req = {
        "start_lat": 19.4326,
        "start_lng": -99.1332,
        "end_lat": 19.4326,
        "end_lng": -99.1332,
        "accessibility": False
    }
    res = client.post("/api/v1/navigation/route", json=req)
    assert res.status_code == 200
    data = res.json()
    assert data["distance_meters"] == 0
    assert "arrived" in data["steps"][-1].lower()

# 7. Test AI Multilingual Presets
def test_ai_presets():
    # Check Spanish Preset response
    es_req = {
        "message": "¿Dónde está la Puerta 5?",
        "role": "Fan",
        "language": "es",
        "lat": 19.4326,
        "lng": -99.1332,
        "stadium_state": "pre_match"
    }
    res = client.post("/api/v1/ai/chat", json=es_req)
    assert res.status_code == 200
    assert "Puerta 5" in res.json()["response"] or "asiento" in res.json()["response"] or "congestión" in res.json()["response"]

# 8. Test Volunteer Recommendations Sorting Priority
@pytest.mark.asyncio
async def test_volunteer_recommendations_sorting():
    # Check pre_match recommendations
    res = client.get("/api/v1/volunteers/recommendations?stadium_state=pre_match")
    assert res.status_code == 200
    recs = res.json()["recommendations"]
    assert len(recs) > 0
    
    # Priority order should be: CRITICAL -> HIGH -> MEDIUM -> LOW
    priorities = [r["priority"] for r in recs]
    # Check sorted correctness (no LOW should come before CRITICAL)
    for idx, p in enumerate(priorities):
        if p == "LOW":
            # Ensure no CRITICAL or HIGH comes after it
            assert all(x not in ["CRITICAL", "HIGH"] for x in priorities[idx:])

# 9. Test Auth Duplication Rules
def test_auth_registration_duplication():
    # Register duplicate user name
    reg_payload = {
        "username": "duplicate_user_test",
        "password": "StrongPassword123!",
        "role": "Fan",
        "preferred_language": "en",
        "accessibility_needed": False
    }
    # First registration
    client.post("/api/v1/auth/register", json=reg_payload)
    # Second should fail
    res = client.post("/api/v1/auth/register", json=reg_payload)
    assert res.status_code == 400
    assert "Username already registered" in res.json()["detail"]

# 10. Test Rate Limiter Integration
def test_endpoint_rate_limiter_integration():
    # Rapid fire requests on status endpoint
    over_limit = False
    for _ in range(120):
        res = client.get("/api/v1/stadium/status?state=pre_match")
        if res.status_code == 429:
            over_limit = True
            break
    # Since client limit is 100 per minute, it should trigger 429
    assert over_limit is True
