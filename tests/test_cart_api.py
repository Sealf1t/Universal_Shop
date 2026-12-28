from decimal import Decimal

import pytest

from app.database.models import Cart, Product
from sqlalchemy import select


async def register_test_user(auth_client, email):
    csrf_response = await auth_client.get("/auth/csrf")
    csrf_token = csrf_response.json()["csrf_token"]

    response = await auth_client.post(
        "/auth/register",
        headers={"X-CSRF-Token": csrf_token},
        json={
            "email": email,
            "password": "TestPassword123",
        },
    )

    assert response.status_code == 200


async def create_test_product(db_session, name, price):
    product = Product(
        name=name,
        description="Test product",
        price=Decimal(price),
        is_active=True,
    )

    db_session.add(product)
    await db_session.commit()
    await db_session.refresh(product)

    return product


@pytest.mark.asyncio
async def test_get_empty_cart(auth_client, db_session):
    await register_test_user(
        auth_client,
        "empty_cart@example.com",
    )

    response = await auth_client.get("/cart/")

    assert response.status_code == 200
    assert response.json()["items"] == []
    assert Decimal(response.json()["total_price"]) == Decimal("0.00")


@pytest.mark.asyncio
async def test_get_cart_requires_authentication(client):
    response = await client.get("/cart/")

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_get_cart_creates_cart_for_new_user(
    auth_client,
    db_session,
):
    await register_test_user(
        auth_client,
        "new_cart@example.com",
    )

    response = await auth_client.get("/cart/")

    assert response.status_code == 200

    result = await db_session.execute(
        select(Cart)
    )

    carts = result.scalars().all()

    assert len(carts) == 1


@pytest.mark.asyncio
async def test_add_product_to_cart(auth_client, db_session):
    await register_test_user(auth_client, "add_product@example.com")
    product = await create_test_product(
        db_session,
        "Keyboard",
        "100.00",
    )

    response = await auth_client.post(
        "/cart/items",
        json={
            "product_id": product.id,
            "quantity": 2,
        },
    )

    assert response.status_code == 200

    data = response.json()
    assert len(data["items"]) == 1
    assert data["items"][0]["product_id"] == product.id
    assert data["items"][0]["quantity"] == 2
    assert Decimal(data["total_price"]) == Decimal("200.00")


@pytest.mark.asyncio
async def test_add_same_product_increases_quantity(auth_client, db_session):
    await register_test_user(auth_client, "repeat_product@example.com")
    product = await create_test_product(
        db_session,
        "Mouse",
        "50.00",
    )

    await auth_client.post(
        "/cart/items",
        json={
            "product_id": product.id,
            "quantity": 2,
        },
    )

    response = await auth_client.post(
        "/cart/items",
        json={
            "product_id": product.id,
            "quantity": 3,
        },
    )

    assert response.status_code == 200

    data = response.json()
    assert len(data["items"]) == 1
    assert data["items"][0]["quantity"] == 5
    assert Decimal(data["total_price"]) == Decimal("250.00")


@pytest.mark.asyncio
async def test_add_nonexistent_product_to_cart(auth_client):
    await register_test_user(
        auth_client,
        "missing_product@example.com",
    )

    response = await auth_client.post(
        "/cart/items",
        json={
            "product_id": 9999,
            "quantity": 1,
        },
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Product not found or inactive"


@pytest.mark.asyncio
async def test_add_inactive_product_to_cart(auth_client, db_session):
    await register_test_user(
        auth_client,
        "inactive_product@example.com",
    )

    product = await create_test_product(
        db_session,
        "Inactive keyboard",
        "100.00",
    )

    product.is_active = False
    await db_session.commit()

    response = await auth_client.post(
        "/cart/items",
        json={
            "product_id": product.id,
            "quantity": 1,
        },
    )

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_update_cart_item_quantity(auth_client, db_session):
    await register_test_user(
        auth_client,
        "update_cart@example.com",
    )

    product = await create_test_product(
        db_session,
        "Monitor",
        "200.00",
    )

    add_response = await auth_client.post(
        "/cart/items",
        json={
            "product_id": product.id,
            "quantity": 2,
        },
    )

    item_id = add_response.json()["items"][0]["id"]

    response = await auth_client.patch(
        f"/cart/items/{item_id}",
        json={"quantity": 5},
    )

    assert response.status_code == 200

    data = response.json()
    assert data["items"][0]["quantity"] == 5
    assert Decimal(data["total_price"]) == Decimal("1000.00")


#Попытка изменить чужой товар 
@pytest.mark.asyncio
async def test_update_other_users_cart_item(auth_client, db_session):
    await register_test_user(
        auth_client,
        "owner_cart@example.com",
    )

    product = await create_test_product(
        db_session,
        "Keyboard",
        "100.00",
    )

    add_response = await auth_client.post(
        "/cart/items",
        json={
            "product_id": product.id,
            "quantity": 2,
        },
    )

    item_id = add_response.json()["items"][0]["id"]

    await auth_client.post("/auth/logout")

    await register_test_user(
        auth_client,
        "another_user@example.com",
    )

    response = await auth_client.patch(
        f"/cart/items/{item_id}",
        json={"quantity": 10},
    )

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_remove_cart_item(auth_client, db_session):
    await register_test_user(
        auth_client,
        "remove_item@example.com",
    )

    product = await create_test_product(
        db_session,
        "Headphones",
        "150.00",
    )

    add_response = await auth_client.post(
        "/cart/items",
        json={
            "product_id": product.id,
            "quantity": 2,
        },
    )

    item_id = add_response.json()["items"][0]["id"]

    response = await auth_client.delete(
        f"/cart/items/{item_id}"
    )

    assert response.status_code == 200

    data = response.json()
    assert data["items"] == []
    assert Decimal(data["total_price"]) == Decimal("0.00")


@pytest.mark.asyncio
async def test_remove_other_users_cart_item(auth_client, db_session):
    await register_test_user(
        auth_client,
        "remove_owner@example.com",
    )

    product = await create_test_product(
        db_session,
        "Keyboard",
        "100.00",
    )

    add_response = await auth_client.post(
        "/cart/items",
        json={
            "product_id": product.id,
            "quantity": 1,
        },
    )

    item_id = add_response.json()["items"][0]["id"]

    await auth_client.post("/auth/logout")

    await register_test_user(
        auth_client,
        "remove_another@example.com",
    )

    response = await auth_client.delete(
        f"/cart/items/{item_id}"
    )

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_clear_cart(auth_client, db_session):
    await register_test_user(
        auth_client,
        "clear_cart@example.com",
    )

    product = await create_test_product(
        db_session,
        "Keyboard",
        "100.00",
    )

    await auth_client.post(
        "/cart/items",
        json={
            "product_id": product.id,
            "quantity": 2,
        },
    )

    response = await auth_client.delete("/cart/items")

    assert response.status_code == 200

    data = response.json()
    assert data["items"] == []
    assert data["total_price"] == "0.00"


@pytest.mark.asyncio
async def test_clear_empty_cart(auth_client):
    await register_test_user(
        auth_client,
        "clear_empty_cart@example.com",
    )

    response = await auth_client.delete("/cart/items")

    assert response.status_code == 200

    data = response.json()
    assert data["items"] == []
    assert data["total_price"] == "0.00"


@pytest.mark.asyncio
async def test_clear_cart_requires_authentication(client):
    response = await client.delete("/cart/items")

    assert response.status_code == 401