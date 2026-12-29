import pytest


@pytest.mark.asyncio
async def test_get_categories_empty(client):
    response = await client.get("/categories/")

    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.asyncio
async def test_create_category(client):
    response = await client.post(
        "/categories/",
        json={
            "name": "Electronics",
            "slug": "electronics"
        }
    )

    assert response.status_code == 201

    data = response.json()

    assert data["id"] > 0
    assert data["name"] == "Electronics"
    assert data["slug"] == "electronics"


@pytest.mark.asyncio
async def test_get_category_by_slug(client):
    create_response = await client.post(
        "/categories/",
        json={
            "name": "Electronics",
            "slug": "electronics"
        }
    )

    response = await client.get(
        "/categories/electronics"
    )

    assert response.status_code == 200
    assert response.json()["id"] == create_response.json()["id"]
    assert response.json()["name"] == "Electronics"


@pytest.mark.asyncio
async def test_update_category(client):
    create_response = await client.post(
        "/categories/",
        json={
            "name": "Electronics",
            "slug": "electronics"
        }
    )

    category_id = create_response.json()["id"]

    response = await client.patch(
        f"/categories/{category_id}",
        json={
            "name": "Computer Equipment",
            "slug": "computer-equipment"
        }
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Computer Equipment"
    assert response.json()["slug"] == "computer-equipment"


@pytest.mark.asyncio
async def test_delete_category(client):
    create_response = await client.post(
        "/categories/",
        json={
            "name": "Electronics",
            "slug": "electronics"
        }
    )

    category_id = create_response.json()["id"]

    response = await client.delete(
        f"/categories/{category_id}"
    )

    assert response.status_code == 204

    get_response = await client.get(
        "/categories/electronics"
    )

    assert get_response.status_code == 404



@pytest.mark.asyncio
async def test_create_category_duplicate_slug(client):
    category_data = {
        "name": "Electronics",
        "slug": "electronics"
    }

    first_response = await client.post(
        "/categories/",
        json=category_data
    )

    assert first_response.status_code == 201

    second_response = await client.post(
        "/categories/",
        json=category_data
    )

    assert second_response.status_code == 409
    assert second_response.json()["detail"] == (
        "Category slug already exists"
    )


@pytest.mark.asyncio
async def test_get_category_not_found(client):
    response = await client.get(
        "/categories/nonexistent-category"
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Category not found"


@pytest.mark.asyncio
async def test_update_category_not_found(client):
    response = await client.patch(
        "/categories/999999",
        json={"name": "New Category"}
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Category not found"


@pytest.mark.asyncio
async def test_update_category_duplicate_slug(client):
    first = await client.post(
        "/categories/",
        json={
            "name": "Electronics",
            "slug": "electronics"
        }
    )

    await client.post(
        "/categories/",
        json={
            "name": "Clothing",
            "slug": "clothing"
        }
    )

    category_id = first.json()["id"]

    response = await client.patch(
        f"/categories/{category_id}",
        json={"slug": "clothing"}
    )

    assert response.status_code == 409
    assert response.json()["detail"] == (
        "Category slug already exists"
    )


@pytest.mark.asyncio
async def test_delete_category_not_found(client):
    response = await client.delete(
        "/categories/999999"
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Category not found"



@pytest.mark.asyncio
async def test_category_list_is_public(auth_client):
    response = await auth_client.get("/categories/")

    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.asyncio
async def test_category_write_requires_authentication(auth_client):
    create_response = await auth_client.post(
        "/categories/",
        json={
            "name": "Electronics",
            "slug": "electronics"
        }
    )

    update_response = await auth_client.patch(
        "/categories/1",
        json={"name": "New Electronics"}
    )

    delete_response = await auth_client.delete(
        "/categories/1"
    )

    assert create_response.status_code == 401
    assert update_response.status_code == 401
    assert delete_response.status_code == 401


@pytest.mark.asyncio
async def test_regular_user_cannot_modify_categories(auth_client):
    csrf_response = await auth_client.get("/auth/csrf")
    csrf_token = csrf_response.json()["csrf_token"]

    # Регистрируем обычного пользователя
    register_response = await auth_client.post(
        "/auth/register",
        headers={"X-CSRF-Token": csrf_token},
        json={
            "email": "category_user@example.com",
            "password": "TestPassword123"
        }
    )

    assert register_response.status_code == 200

    # Пытаемся создать категорию
    create_response = await auth_client.post(
        "/categories/",
        json={
            "name": "Electronics",
            "slug": "electronics"
        }
    )

    # Пытаемся изменить категорию
    update_response = await auth_client.patch(
        "/categories/1",
        json={"name": "New Electronics"}
    )

    # Пытаемся удалить категорию
    delete_response = await auth_client.delete(
        "/categories/1"
    )

    assert create_response.status_code == 403
    assert update_response.status_code == 403
    assert delete_response.status_code == 403

@pytest.mark.asyncio
async def test_filter_products_by_category(client):
    category_response = await client.post(
        "/categories/",
        json={
            "name": "Electronics",
            "slug": "electronics"
        }
    )
    category_id = category_response.json()["id"]

    await client.post(
        "/products/",
        json={
            "name": "Gaming Keyboard",
            "description": "Keyboard",
            "price": "100.00",
            "category_id": category_id
        }
    )

    await client.post(
        "/products/",
        json={
            "name": "Regular Socks",
            "description": "Socks",
            "price": "20.00",
            "category_id": None
        }
    )

    response = await client.get(
        f"/products/?category_id={category_id}"
    )

    assert response.status_code == 200

    products = response.json()["items"]

    assert len(products) == 1
    assert products[0]["name"] == "Gaming Keyboard"
    assert products[0]["category_id"] == category_id


@pytest.mark.asyncio
async def test_filter_products_returns_empty_for_unused_category(client):
    category_response = await client.post(
        "/categories/",
        json={
            "name": "Clothing",
            "slug": "clothing"
        }
    )
    category_id = category_response.json()["id"]

    response = await client.get(
        f"/products/?category_id={category_id}"
    )

    assert response.status_code == 200
    assert response.json()["items"] == []
    assert response.json()["total"] == 0


@pytest.mark.asyncio
async def test_search_products_with_category_filter(client):
    category_response = await client.post(
        "/categories/",
        json={
            "name": "Electronics",
            "slug": "electronics"
        }
    )
    category_id = category_response.json()["id"]

    await client.post(
        "/products/",
        json={
            "name": "Gaming Keyboard",
            "description": "Keyboard",
            "price": "100.00",
            "category_id": category_id
        }
    )

    await client.post(
        "/products/",
        json={
            "name": "Gaming Mouse",
            "description": "Mouse",
            "price": "50.00",
            "category_id": None
        }
    )

    response = await client.get(
        f"/products/?search=Gaming&category_id={category_id}"
    )

    assert response.status_code == 200

    products = response.json()["items"]

    assert len(products) == 1
    assert products[0]["name"] == "Gaming Keyboard"