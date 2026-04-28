from fastapi.testclient import TestClient
from app.main import app
from app.auth.oidc_handler import get_current_user, CurrentUser

client = TestClient(app)

# Override auth for test
app.dependency_overrides[get_current_user] = lambda: CurrentUser(sub="test_sub", email="test@test.com", groups=["PACS-Admin"])

def test_search_studies_unauthorized():
    # Remove override to test unauthorized
    app.dependency_overrides.pop(get_current_user)
    response = client.get("/api/studies")
    assert response.status_code == 401
    # Restore
    app.dependency_overrides[get_current_user] = lambda: CurrentUser(sub="test", email="test@test.com", groups=["PACS-Admin"])

# The studies endpoint requires DB, so without a test DB it will fail with 500 or 404.
# A full test suite would mock get_db.
