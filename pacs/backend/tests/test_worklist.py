from fastapi.testclient import TestClient
from app.main import app
from app.auth.oidc_handler import get_current_user, CurrentUser

client = TestClient(app)
app.dependency_overrides[get_current_user] = lambda: CurrentUser(sub="test_sub", email="test@test.com", groups=["PACS-Admin"])

def test_create_worklist_validation():
    # Should fail due to missing DB/validation
    response = client.post("/api/worklist", json={"priority": "ROUTINE"})
    assert response.status_code == 422 # Missing study_id
