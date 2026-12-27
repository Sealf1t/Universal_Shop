from decimal import Decimal

import pytest

from app.database.models import Product

from sqlalchemy import select
from sqlalchemy.orm import selectinload
from app.database.models import Order


async def register_test_user(auth_client, email):
    csrf_response = await auth_client.get("/auth/csrf")
    csrf_token = csrf_response.json()["csrf_token"]

    response = await auth_client.post(
        "/auth/register",
        headers={"X-CSRF-Token": csrf_token},
        json={
            "email": email,
            "password": "TestPassword123"
        }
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
async def test_create_order_success(auth_client, db_session):
    await register_test_user(
        auth_client,
        "order@example.com"
    )

    product = await create_test_product(
        db_session,
        "Test Socks",
        "25.00"
    )

    response = await auth_client.post(
        "/orders/",
        json={
            "items": [
                {
                    "product_id": product.id,
                    "quantity": 2
                }
            ]
        }
    )

    assert response.status_code == 201

    data = response.json()

    assert data["id"] > 0
    assert data["customer_email"] == "order@example.com"
    assert Decimal(data["total_price"]) == Decimal("50.00")
    assert data["status"] == "pending"

    assert len(data["items"]) == 1
    assert data["items"][0]["product_name"] == "Test Socks"
    assert data["items"][0]["quantity"] == 2
    assert Decimal(data["items"][0]["price"]) == Decimal("25.00")


@pytest.mark.asyncio
async def test_create_order_with_multiple_products(
    auth_client,
    db_session
):
    await register_test_user(
        auth_client,
        "multiple@example.com"
    )

    socks = await create_test_product(
        db_session,
        "Socks",
        "15.00"
    )

    t_shirt = await create_test_product(
        db_session,
        "T-Shirt",
        "20.00"
    )

    response = await auth_client.post(
        "/orders/",
        json={
            "items": [
                {
                    "product_id": socks.id,
                    "quantity": 2
                },
                {
                    "product_id": t_shirt.id,
                    "quantity": 1
                }
            ]
        }
    )

    assert response.status_code == 201

    data = response.json()

    assert Decimal(data["total_price"]) == Decimal("50.00")
    assert len(data["items"]) == 2

    products = {
        item["product_name"]: item
        for item in data["items"]
    }

    assert products["Socks"]["quantity"] == 2
    assert products["T-Shirt"]["quantity"] == 1

    assert Decimal(products["Socks"]["price"]) == Decimal("15.00")
    assert Decimal(products["T-Shirt"]["price"]) == Decimal("20.00")


@pytest.mark.asyncio
async def test_create_order_rejects_nonexistent_product(
    auth_client
):
    await register_test_user(
        auth_client,
        "missing_product@example.com"
    )

    response = await auth_client.post(
        "/orders/",
        json={
            "items": [
                {
                    "product_id": 999999,
                    "quantity": 1
                }
            ]
        }
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Product 999999 not found"


@pytest.mark.asyncio
async def test_create_order_rejects_inactive_product(
    auth_client,
    db_session
):
    await register_test_user(
        auth_client,
        "inactive_product@example.com"
    )

    product = await create_test_product(
        db_session,
        "Inactive Socks",
        "25.00"
    )

    product.is_active = False
    await db_session.commit()

    response = await auth_client.post(
        "/orders/",
        json={
            "items": [
                {
                    "product_id": product.id,
                    "quantity": 1
                }
            ]
        }
    )

    assert response.status_code == 404
    assert response.json()["detail"] == (
        f"Product {product.id} not found"
    )


@pytest.mark.asyncio
async def test_create_order_without_authentication(
    auth_client
):
    response = await auth_client.post(
        "/orders/",
        json={
            "items": [
                {
                    "product_id": 1,
                    "quantity": 1
                }
            ]
        }
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Authentication required"


@pytest.mark.asyncio
async def test_create_order_ignores_client_price(
    auth_client,
    db_session
):
    await register_test_user(
        auth_client,
        "price_check@example.com"
    )

    product = await create_test_product(
        db_session,
        "Price Check Socks",
        "25.00"
    )

    response = await auth_client.post(
        "/orders/",
        json={
            "items": [
                {
                    "product_id": product.id,
                    "quantity": 2,
                    "price": "0.01"
                }
            ]
        }
    )

    assert response.status_code == 201

    data = response.json()

    assert Decimal(data["total_price"]) == Decimal("50.00")
    assert Decimal(data["items"][0]["price"]) == Decimal("25.00")


@pytest.mark.asyncio
async def test_order_preserves_product_price_snapshot(
    auth_client,
    db_session
):
    await register_test_user(
        auth_client,
        "snapshot@example.com"
    )

    product = await create_test_product(
        db_session,
        "Original Socks",
        "25.00"
    )

    response = await auth_client.post(
        "/orders/",
        json={
            "items": [
                {
                    "product_id": product.id,
                    "quantity": 2
                }
            ]
        }
    )

    assert response.status_code == 201

    order_id = response.json()["id"]

    # Изменяем исходный товар после покупки
    product.name = "Updated Socks"
    product.price = Decimal("99.00")

    await db_session.commit()

    # Получаем сохранённый заказ из базы
    result = await db_session.execute(
        select(Order)
        .options(selectinload(Order.items))
        .where(Order.id == order_id)
    )

    order = result.scalar_one()

    assert order.total_price == Decimal("50.00")
    assert order.items[0].product_name == "Original Socks"
    assert order.items[0].price == Decimal("25.00")


@pytest.mark.asyncio
async def test_failed_order_is_not_saved(
    auth_client,
    db_session
):
    await register_test_user(
        auth_client,
        "failed_order@example.com"
    )

    product = await create_test_product(
        db_session,
        "Valid Socks",
        "25.00"
    )

    response = await auth_client.post(
        "/orders/",
        json={
            "items": [
                {
                    "product_id": product.id,
                    "quantity": 2
                },
                {
                    "product_id": 999999,
                    "quantity": 1
                }
            ]
        }
    )

    assert response.status_code == 404

    # Проверяем, что заказ не попал в базу
    result = await db_session.execute(
        select(Order)
    )

    orders = result.scalars().all()

    assert orders == []


@pytest.mark.asyncio
async def test_get_my_orders_returns_only_current_user_orders(
    auth_client, db_session
):
    await register_test_user(auth_client, "orders_owner@example.com")

    product = await create_test_product(
        db_session, "Test Socks", "25.00"
    )

    # Создаём заказ текущего пользователя через API.
    response = await auth_client.post(
        "/orders/",
        json={
            "items": [
                {"product_id": product.id, "quantity": 2}
            ]
        },
    )
    assert response.status_code == 201

    # Добавляем заказ другого пользователя напрямую в тестовую БД.
    other_order = Order(
        customer_email="another_user@example.com",
        total_price=Decimal("100.00"),
        status="pending",
    )
    db_session.add(other_order)
    await db_session.commit()

    response = await auth_client.get("/orders/")

    assert response.status_code == 200
    orders = response.json()

    assert len(orders) == 1
    assert orders[0]["customer_email"] == "orders_owner@example.com"
    assert orders[0]["total_price"] == "50.00"


@pytest.mark.asyncio
async def test_get_my_orders_requires_authentication(client):
    response = await client.get("/orders/")

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_get_order_success(auth_client, db_session):
    await register_test_user(auth_client, "get_order@example.com")

    product = await create_test_product(
        db_session, "Test Product", "30.00"
    )

    create_response = await auth_client.post(
        "/orders/",
        json={
            "items": [
                {"product_id": product.id, "quantity": 2}
            ]
        },
    )

    assert create_response.status_code == 201
    order_id = create_response.json()["id"]

    response = await auth_client.get(f"/orders/{order_id}")

    assert response.status_code == 200
    assert response.json()["id"] == order_id
    assert response.json()["customer_email"] == "get_order@example.com"
    assert response.json()["total_price"] == "60.00"
    assert len(response.json()["items"]) == 1


@pytest.mark.asyncio
async def test_get_nonexistent_order_returns_404(auth_client):
    await register_test_user(auth_client, "missing_order@example.com")

    response = await auth_client.get("/orders/999999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Order not found"


@pytest.mark.asyncio
async def test_user_cannot_get_another_users_order(
    auth_client, db_session
):
    await register_test_user(auth_client, "order_owner@example.com")

    product = await create_test_product(
        db_session, "Private Product", "40.00"
    )

    create_response = await auth_client.post(
        "/orders/",
        json={
            "items": [
                {"product_id": product.id, "quantity": 1}
            ]
        },
    )

    order_id = create_response.json()["id"]

    # Выходим из аккаунта.
    csrf_response = await auth_client.get("/auth/csrf")
    csrf_token = csrf_response.json()["csrf_token"]

    logout_response = await auth_client.post(
        "/auth/logout",
        headers={"X-CSRF-Token": csrf_token},
    )

    assert logout_response.status_code == 200

    # Регистрируем другого пользователя.
    await register_test_user(auth_client, "other_user@example.com")

    response = await auth_client.get(f"/orders/{order_id}")

    assert response.status_code == 404
    assert response.json()["detail"] == "Order not found"

# Отмена заказов
@pytest.mark.asyncio
async def test_cancel_order_success(auth_client, db_session):
    await register_test_user(auth_client, "cancel_order@example.com")

    product = await create_test_product(
        db_session, "Cancel Product", "30.00"
    )

    create_response = await auth_client.post(
        "/orders/",
        json={"items": [{"product_id": product.id, "quantity": 1}]},
    )

    order_id = create_response.json()["id"]

    response = await auth_client.patch(
        f"/orders/{order_id}/cancel"
    )

    assert response.status_code == 200
    assert response.json()["status"] == "cancelled"


@pytest.mark.asyncio
async def test_cancel_nonexistent_order_returns_404(auth_client):
    await register_test_user(auth_client, "missing_cancel@example.com")

    response = await auth_client.patch("/orders/999999/cancel")

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_user_cannot_cancel_another_users_order(
    auth_client, db_session
):
    await register_test_user(auth_client, "cancel_owner@example.com")

    product = await create_test_product(
        db_session, "Private Cancel Product", "40.00"
    )

    create_response = await auth_client.post(
        "/orders/",
        json={"items": [{"product_id": product.id, "quantity": 1}]},
    )

    order_id = create_response.json()["id"]

    csrf_response = await auth_client.get("/auth/csrf")
    csrf_token = csrf_response.json()["csrf_token"]

    logout_response = await auth_client.post(
        "/auth/logout",
        headers={"X-CSRF-Token": csrf_token},
    )
    assert logout_response.status_code == 200

    await register_test_user(auth_client, "other_cancel_user@example.com")

    response = await auth_client.patch(
        f"/orders/{order_id}/cancel"
    )

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_cancel_order_with_non_pending_status_returns_400(
    auth_client, db_session
):
    await register_test_user(auth_client, "paid_order@example.com")

    product = await create_test_product(
        db_session, "Paid Product", "50.00"
    )

    create_response = await auth_client.post(
        "/orders/",
        json={"items": [{"product_id": product.id, "quantity": 1}]},
    )

    order_id = create_response.json()["id"]

    order = await db_session.get(Order, order_id)
    order.status = "paid"
    await db_session.commit()

    response = await auth_client.patch(
        f"/orders/{order_id}/cancel"
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Order cannot be cancelled"