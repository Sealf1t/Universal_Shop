import pytest


@pytest.mark.asyncio
async def test_home_page_returns_success(client):
    response = await client.get("/api/")

    assert response.status_code == 200

    data = response.json()

    assert isinstance(data, list)
    assert len(data) == 1


@pytest.mark.asyncio
async def test_home_page_contains_main_content(client):
    response = await client.get("/api/")

    assert response.status_code == 200

    content = response.text

    assert "Добро пожаловать!" in content
    assert "Универсальный интернет-магазин." in content
    assert "Популярные товары" in content
    assert "Перейти в каталог" in content


@pytest.mark.asyncio
async def test_home_page_contains_navigation(client):
    response = await client.get("/api/")

    assert response.status_code == 200

    content = response.text

    assert "Главная" in content
    assert "Каталог" in content
    assert "Категории" in content
    assert "О нас" in content
    assert "Контакты" in content


@pytest.mark.asyncio
async def test_root_endpoint(client):
    response = await client.get("/")

    assert response.status_code == 200

    data = response.json()

    assert data["message"] == "Welcome to Universal Shop!"
    assert data["status"] == "running"


@pytest.mark.asyncio
async def test_health_endpoint(client):
    response = await client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok"
    }