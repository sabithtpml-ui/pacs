from fastapi.testclient import TestClient
from app.main import app
from app.auth.oidc_handler import get_current_user, CurrentUser

client = TestClient(app)
app.dependency_overrides[get_current_user] = lambda: CurrentUser(sub="test_sub", email="test@test.com", groups=["PACS-Admin"])

def test_export_audit_csv_format():
    # Calling without DB mock will fail, but we can verify the parameter validation
    response = client.get("/api/audit/export?format=json")
    assert response.status_code == 400
    assert "Only CSV" in response.json()["detail"]
