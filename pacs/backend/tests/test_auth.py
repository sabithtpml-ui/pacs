from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_login_redirect():
    response = client.get("/api/auth/login", follow_redirects=False)
    assert response.status_code == 307
    assert "application/o/authorize" in response.headers["location"]

def test_logout():
    response = client.post("/api/auth/logout")
    assert response.status_code == 200
    assert response.json() == {"status": "logged out"}
