import pytest


@pytest.mark.asyncio
async def test_admin_profile_success(client):
    response = await client.get("/admin/me")

    assert response.status_code == 200

    data = response.json()

    assert data["message"] == "Administrator access granted"
    assert data["id"] == 1
    assert data["email"] == "admin@example.com"


@pytest.mark.asyncio
async def test_admin_profile_without_authentication(auth_client):
    response = await auth_client.get("/admin/me")

    assert response.status_code == 401
    assert response.json()["detail"] == "Authentication required"


@pytest.mark.asyncio
async def test_regular_user_cannot_access_admin_profile(auth_client):
    csrf_response = await auth_client.get("/auth/csrf")
    csrf_token = csrf_response.json()["csrf_token"]

    await auth_client.post(
        "/auth/register",
        headers={"X-CSRF-Token": csrf_token},
        json={
            "email": "user@example.com",
            "password": "TestPassword123"
        }
    )

    response = await auth_client.get("/admin/me")

    assert response.status_code == 403
    assert response.json()["detail"] == "Administrator access required"


