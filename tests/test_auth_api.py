import pytest


@pytest.mark.asyncio
async def test_get_csrf_token(auth_client):
    response = await auth_client.get("/auth/csrf")

    assert response.status_code == 200

    data = response.json()

    assert "csrf_token" in data
    assert data["csrf_token"]

    # Проверяем, что токен также установлен в cookie
    assert response.cookies.get("csrf_token") == data["csrf_token"]

@pytest.mark.asyncio
async def test_register_user(auth_client):
    # Получаем CSRF-токен
    csrf_response = await auth_client.get("/auth/csrf")
    csrf_token = csrf_response.json()["csrf_token"]

    # Регистрируем пользователя
    response = await auth_client.post(
        "/auth/register",
        headers={
            "X-CSRF-Token": csrf_token
        },
        json={
            "email": "test@example.com",
            "password": "TestPassword123"
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] > 0
    assert data["email"] == "test@example.com"
    assert data["is_admin"] is False

    # Проверяем, что сервер выдал access_token
    assert "access_token" in response.cookies

@pytest.mark.asyncio
async def test_register_duplicate_email(auth_client):
    csrf_response = await auth_client.get("/auth/csrf")
    csrf_token = csrf_response.json()["csrf_token"]

    headers = {
        "X-CSRF-Token": csrf_token
    }

    user_data = {
        "email": "duplicate@example.com",
        "password": "TestPassword123"
    }

    first_response = await auth_client.post(
        "/auth/register",
        headers=headers,
        json=user_data
    )

    assert first_response.status_code == 200

    second_response = await auth_client.post(
        "/auth/register",
        headers=headers,
        json=user_data
    )

    assert second_response.status_code == 409
    assert second_response.json()["detail"] == (
        "This email is already registered"
    )


@pytest.mark.asyncio
async def test_register_rejects_invalid_csrf(auth_client):
    await auth_client.get("/auth/csrf")

    response = await auth_client.post(
        "/auth/register",
        headers={
            "X-CSRF-Token": "invalid-token"
        },
        json={
            "email": "csrf@example.com",
            "password": "TestPassword123"
        }
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "CSRF validation failed"

@pytest.mark.asyncio
async def test_login_success(auth_client):
    csrf_response = await auth_client.get("/auth/csrf")
    csrf_token = csrf_response.json()["csrf_token"]

    headers = {"X-CSRF-Token": csrf_token}

    # Сначала регистрируем пользователя
    await auth_client.post(
        "/auth/register",
        headers=headers,
        json={
            "email": "login@example.com",
            "password": "TestPassword123"
        }
    )

    # Затем выполняем вход
    response = await auth_client.post(
        "/auth/login",
        headers=headers,
        json={
            "email": "login@example.com",
            "password": "TestPassword123"
        }
    )

    assert response.status_code == 200
    assert response.json()["email"] == "login@example.com"
    assert response.json()["is_admin"] is False
    assert "access_token" in response.cookies


@pytest.mark.asyncio
async def test_login_wrong_password(auth_client):
    csrf_response = await auth_client.get("/auth/csrf")
    csrf_token = csrf_response.json()["csrf_token"]

    headers = {"X-CSRF-Token": csrf_token}

    await auth_client.post(
        "/auth/register",
        headers=headers,
        json={
            "email": "wrongpass@example.com",
            "password": "TestPassword123"
        }
    )

    response = await auth_client.post(
        "/auth/login",
        headers=headers,
        json={
            "email": "wrongpass@example.com",
            "password": "WrongPassword123"
        }
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Incorrect email or password"


@pytest.mark.asyncio
async def test_login_unknown_email(auth_client):
    csrf_response = await auth_client.get("/auth/csrf")
    csrf_token = csrf_response.json()["csrf_token"]

    response = await auth_client.post(
        "/auth/login",
        headers={"X-CSRF-Token": csrf_token},
        json={
            "email": "unknown@example.com",
            "password": "TestPassword123"
        }
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Incorrect email or password"


@pytest.mark.asyncio
async def test_get_me_authenticated_user(auth_client):
    csrf_response = await auth_client.get("/auth/csrf")
    csrf_token = csrf_response.json()["csrf_token"]

    # Регистрируем пользователя
    await auth_client.post(
        "/auth/register",
        headers={"X-CSRF-Token": csrf_token},
        json={
            "email": "me@example.com",
            "password": "TestPassword123"
        }
    )

    # Получаем данные текущего пользователя
    response = await auth_client.get("/auth/me")

    assert response.status_code == 200
    assert response.json()["email"] == "me@example.com"
    assert response.json()["is_admin"] is False


@pytest.mark.asyncio
async def test_get_me_without_authentication(auth_client):
    response = await auth_client.get("/auth/me")

    assert response.status_code == 401
    assert response.json()["detail"] == "Authentication required"

@pytest.mark.asyncio
async def test_logout_success(auth_client):
    csrf_response = await auth_client.get("/auth/csrf")
    csrf_token = csrf_response.json()["csrf_token"]

    # Регистрируем пользователя
    await auth_client.post(
        "/auth/register",
        headers={"X-CSRF-Token": csrf_token},
        json={
            "email": "logout@example.com",
            "password": "TestPassword123"
        }
    )

    # Выполняем выход
    response = await auth_client.post(
        "/auth/logout",
        headers={"X-CSRF-Token": csrf_token}
    )

    assert response.status_code == 200
    assert response.json()["message"] == "Logged out"

    # После выхода пользователь больше не авторизован
    me_response = await auth_client.get("/auth/me")

    assert me_response.status_code == 401


@pytest.mark.asyncio
async def test_logout_rejects_invalid_csrf(auth_client):
    await auth_client.get("/auth/csrf")

    response = await auth_client.post(
        "/auth/logout",
        headers={"X-CSRF-Token": "invalid-token"}
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "CSRF validation failed"

@pytest.mark.asyncio
async def test_create_product_without_authentication(auth_client):
    response = await auth_client.post(
        "/products/",
        json={
            "name": "Unauthorized Product",
            "price": "25.00",
            "description": "Test",
            "category_id": None
        }
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Authentication required"


@pytest.mark.asyncio
async def test_regular_user_cannot_create_product(auth_client):
    csrf_response = await auth_client.get("/auth/csrf")
    csrf_token = csrf_response.json()["csrf_token"]

    # Регистрируем обычного пользователя
    await auth_client.post(
        "/auth/register",
        headers={"X-CSRF-Token": csrf_token},
        json={
            "email": "regular@example.com",
            "password": "TestPassword123"
        }
    )

    # Пытаемся создать товар
    response = await auth_client.post(
        "/products/",
        json={
            "name": "Unauthorized Product",
            "price": "25.00",
            "description": "Test",
            "category_id": None
        }
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Administrator access required"


@pytest.mark.asyncio
async def test_register_rejects_invalid_email(auth_client):
    csrf_response = await auth_client.get("/auth/csrf")
    csrf_token = csrf_response.json()["csrf_token"]

    response = await auth_client.post(
        "/auth/register",
        headers={"X-CSRF-Token": csrf_token},
        json={
            "email": "not-an-email",
            "password": "TestPassword123"
        }
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_register_rejects_short_password(auth_client):
    csrf_response = await auth_client.get("/auth/csrf")
    csrf_token = csrf_response.json()["csrf_token"]

    response = await auth_client.post(
        "/auth/register",
        headers={"X-CSRF-Token": csrf_token},
        json={
            "email": "short@example.com",
            "password": "1234567"
        }
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_login_rejects_missing_csrf_header(auth_client):
    csrf_response = await auth_client.get("/auth/csrf")
    csrf_token = csrf_response.json()["csrf_token"]

    # Создаём пользователя
    await auth_client.post(
        "/auth/register",
        headers={"X-CSRF-Token": csrf_token},
        json={
            "email": "missingcsrf@example.com",
            "password": "TestPassword123"
        }
    )

    # Пытаемся войти без CSRF-заголовка
    response = await auth_client.post(
        "/auth/login",
        json={
            "email": "missingcsrf@example.com",
            "password": "TestPassword123"
        }
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "CSRF validation failed"


@pytest.mark.asyncio
async def test_register_normalizes_email(auth_client):
    csrf_response = await auth_client.get("/auth/csrf")
    csrf_token = csrf_response.json()["csrf_token"]

    response = await auth_client.post(
        "/auth/register",
        headers={"X-CSRF-Token": csrf_token},
        json={
            "email": "TestUser@Example.com",
            "password": "TestPassword123"
        }
    )

    assert response.status_code == 200
    assert response.json()["email"] == "testuser@example.com"


@pytest.mark.asyncio
async def test_register_duplicate_email_different_case(auth_client):
    csrf_response = await auth_client.get("/auth/csrf")
    csrf_token = csrf_response.json()["csrf_token"]

    headers = {"X-CSRF-Token": csrf_token}

    first_response = await auth_client.post(
        "/auth/register",
        headers=headers,
        json={
            "email": "User@Example.com",
            "password": "TestPassword123"
        }
    )

    assert first_response.status_code == 200

    second_response = await auth_client.post(
        "/auth/register",
        headers=headers,
        json={
            "email": "user@example.com",
            "password": "TestPassword123"
        }
    )

    assert second_response.status_code == 409


@pytest.mark.asyncio
async def test_get_me_with_invalid_token(auth_client):
    auth_client.cookies.set(
        "access_token",
        "invalid-token"
    )

    response = await auth_client.get("/auth/me")

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid or expired token"


@pytest.mark.asyncio
async def test_register_sets_httponly_access_cookie(auth_client):
    csrf_response = await auth_client.get("/auth/csrf")
    csrf_token = csrf_response.json()["csrf_token"]

    response = await auth_client.post(
        "/auth/register",
        headers={"X-CSRF-Token": csrf_token},
        json={
            "email": "cookie@example.com",
            "password": "TestPassword123"
        }
    )

    assert response.status_code == 200

    set_cookie_header = response.headers["set-cookie"]

    assert "access_token=" in set_cookie_header
    assert "httponly" in set_cookie_header.lower()


@pytest.mark.asyncio
async def test_login_rejects_invalid_email(auth_client):
    csrf_response = await auth_client.get("/auth/csrf")
    csrf_token = csrf_response.json()["csrf_token"]

    response = await auth_client.post(
        "/auth/login",
        headers={"X-CSRF-Token": csrf_token},
        json={
            "email": "not-an-email",
            "password": "TestPassword123"
        }
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_login_rejects_empty_password(auth_client):
    csrf_response = await auth_client.get("/auth/csrf")
    csrf_token = csrf_response.json()["csrf_token"]

    response = await auth_client.post(
        "/auth/login",
        headers={"X-CSRF-Token": csrf_token},
        json={
            "email": "test@example.com",
            "password": ""
        }
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_get_me_with_token_for_missing_user(auth_client):
    from app.services.auth import create_access_token

    token = create_access_token(999999)

    auth_client.cookies.set(
        "access_token",
        token
    )

    response = await auth_client.get("/auth/me")

    assert response.status_code == 401
    assert response.json()["detail"] == "User not found"


@pytest.mark.asyncio
async def test_login_email_case_insensitive(auth_client):
    csrf_response = await auth_client.get("/auth/csrf")
    csrf_token = csrf_response.json()["csrf_token"]

    headers = {"X-CSRF-Token": csrf_token}

    await auth_client.post(
        "/auth/register",
        headers=headers,
        json={
            "email": "CaseUser@example.com",
            "password": "TestPassword123"
        }
    )

    response = await auth_client.post(
        "/auth/login",
        headers=headers,
        json={
            "email": "CASEUSER@EXAMPLE.COM",
            "password": "TestPassword123"
        }
    )

    assert response.status_code == 200
    assert response.json()["email"] == "caseuser@example.com"


@pytest.mark.asyncio
async def test_register_rejects_missing_csrf_cookie(auth_client):
    csrf_response = await auth_client.get("/auth/csrf")
    csrf_token = csrf_response.json()["csrf_token"]

    # Удаляем CSRF-cookie, но оставляем токен в заголовке
    auth_client.cookies.delete("csrf_token")

    response = await auth_client.post(
        "/auth/register",
        headers={"X-CSRF-Token": csrf_token},
        json={
            "email": "missingcookie@example.com",
            "password": "TestPassword123"
        }
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "CSRF validation failed"