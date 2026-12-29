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


async def add_to_cart(auth_client, product_id, quantity):
    response = await auth_client.post(
        "/cart/items",
        json={
            "product_id": product_id,
            "quantity": quantity,
        },
    )
    assert response.status_code == 200
    return response


async def create_checkout(auth_client):
    return await auth_client.post(
        "/orders/",
        json={
            "customer_name": "Test Customer",
            "customer_phone": "+79990000000",
            "delivery_method": "pickup",
            "delivery_address": None,
            "comment": "Test order",
        },
    )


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

    await add_to_cart(auth_client, product.id, 2)

    response = await create_checkout(auth_client)

    assert response.status_code == 201

    data = response.json()

    assert data["id"] > 0
    assert data["customer_name"] == "Test Customer"
    assert data["customer_email"] == "order@example.com"
    assert data["customer_phone"] == "+79990000000"
    assert data["delivery_method"] == "pickup"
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

    await add_to_cart(auth_client, socks.id, 2)
    await add_to_cart(auth_client, t_shirt.id, 1)

    response = await create_checkout(auth_client)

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
async def test_create_order_rejects_empty_cart(auth_client):
    await register_test_user(
        auth_client,
        "empty_cart@example.com"
    )

    response = await create_checkout(auth_client)

    assert response.status_code == 400
    assert response.json()["detail"] == "Cart is empty"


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

    await add_to_cart(auth_client, product.id, 1)

    product.is_active = False
    await db_session.commit()

    response = await create_checkout(auth_client)

    assert response.status_code == 400
    assert response.json()["detail"] == (
        f"Product {product.id} is unavailable"
    )


@pytest.mark.asyncio
async def test_create_order_without_authentication(auth_client):
    response = await auth_client.post(
        "/orders/",
        json={
            "customer_name": "Test Customer",
            "customer_phone": "+79990000000",
            "delivery_method": "pickup",
            "delivery_address": None,
            "comment": None,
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

    await add_to_cart(auth_client, product.id, 2)

    checkout_data = {
        "customer_name": "Test Customer",
        "customer_phone": "+79990000000",
        "delivery_method": "pickup",
        "delivery_address": None,
        "comment": None,
        "price": "0.01",
        "total_price": "0.01",
    }

    response = await auth_client.post(
        "/orders/",
        json=checkout_data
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

    await add_to_cart(auth_client, product.id, 2)

    response = await create_checkout(auth_client)

    assert response.status_code == 201

    order_id = response.json()["id"]

    # Изменяем исходный товар после оформления заказа.
    product.name = "Updated Socks"
    product.price = Decimal("99.00")

    await db_session.commit()

    # Проверяем сохранённые данные заказа.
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

    await add_to_cart(auth_client, product.id, 2)

    # Делаем товар недоступным после добавления в корзину.
    product.is_active = False
    await db_session.commit()

    response = await create_checkout(auth_client)

    assert response.status_code == 400

    result = await db_session.execute(select(Order))
    orders = result.scalars().all()

    assert orders == []


@pytest.mark.asyncio
async def test_get_my_orders_returns_only_current_user_orders(
    auth_client,
    db_session
):
    await register_test_user(
        auth_client,
        "orders_owner@example.com"
    )

    product = await create_test_product(
        db_session,
        "Test Socks",
        "25.00"
    )

    # Создаём заказ текущего пользователя через корзину.
    await add_to_cart(auth_client, product.id, 2)
    response = await create_checkout(auth_client)

    assert response.status_code == 201

    # Создаём заказ другого пользователя напрямую в тестовой БД.
    other_order = Order(
        customer_name="Another Customer",
        customer_email="another_user@example.com",
        customer_phone="+79991111111",
        delivery_method="pickup",
        delivery_address=None,
        comment=None,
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
    await register_test_user(
        auth_client,
        "get_order@example.com"
    )

    product = await create_test_product(
        db_session,
        "Test Product",
        "30.00"
    )

    await add_to_cart(auth_client, product.id, 2)

    create_response = await create_checkout(auth_client)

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

    await add_to_cart(auth_client, product.id, 1)
    create_response = await create_checkout(auth_client)

    assert create_response.status_code == 201
    order_id = create_response.json()["id"]

    csrf_response = await auth_client.get("/auth/csrf")
    csrf_token = csrf_response.json()["csrf_token"]

    logout_response = await auth_client.post(
        "/auth/logout",
        headers={"X-CSRF-Token": csrf_token},
    )

    assert logout_response.status_code == 200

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

    await add_to_cart(auth_client, product.id, 1)
    create_response = await create_checkout(auth_client)

    assert create_response.status_code == 201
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

    await add_to_cart(auth_client, product.id, 1)
    create_response = await create_checkout(auth_client)

    assert create_response.status_code == 201
    order_id = create_response.json()["id"]

    csrf_response = await auth_client.get("/auth/csrf")
    csrf_token = csrf_response.json()["csrf_token"]

    logout_response = await auth_client.post(
        "/auth/logout",
        headers={"X-CSRF-Token": csrf_token},
    )

    assert logout_response.status_code == 200

    await register_test_user(
        auth_client,
        "other_cancel_user@example.com"
    )

    response = await auth_client.patch(
        f"/orders/{order_id}/cancel"
    )

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_cancel_order_with_non_pending_status_returns_400(
    auth_client,
    db_session
):
    await register_test_user(auth_client, "paid_order@example.com")

    product = await create_test_product(
        db_session, "Paid Product", "50.00"
    )

    await add_to_cart(auth_client, product.id, 1)

    create_response = await create_checkout(auth_client)

    assert create_response.status_code == 201

    order_id = create_response.json()["id"]

    order = await db_session.get(Order, order_id)
    order.status = "paid"
    await db_session.commit()

    response = await auth_client.patch(
        f"/orders/{order_id}/cancel"
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Order cannot be cancelled"


@pytest.mark.asyncio
async def test_checkout_clears_cart(
    auth_client,
    db_session
):
    await register_test_user(
        auth_client,
        "checkout_cart@example.com"
    )

    product = await create_test_product(
        db_session,
        "Checkout Socks",
        "25.00"
    )

    await add_to_cart(auth_client, product.id, 2)

    checkout_response = await create_checkout(auth_client)

    assert checkout_response.status_code == 201
    assert len(checkout_response.json()["items"]) == 1

    cart_response = await auth_client.get("/cart/")

    assert cart_response.status_code == 200
    assert cart_response.json()["items"] == []
    assert Decimal(cart_response.json()["total_price"]) == Decimal("0.00")


@pytest.mark.asyncio
async def test_get_my_orders_returns_empty_list(auth_client):
    await register_test_user(
        auth_client,
        "no_orders@example.com",
    )

    response = await auth_client.get("/orders/")

    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.asyncio
async def test_get_my_orders_sorted_newest_first(
    auth_client,
    db_session,
):
    await register_test_user(
        auth_client,
        "order_sort@example.com",
    )

    first_order = Order(
        customer_name="First Customer",
        customer_email="order_sort@example.com",
        customer_phone="+79990000001",
        delivery_method="pickup",
        delivery_address=None,
        comment=None,
        total_price=Decimal("100.00"),
        status="pending",
    )

    second_order = Order(
        customer_name="Second Customer",
        customer_email="order_sort@example.com",
        customer_phone="+79990000002",
        delivery_method="pickup",
        delivery_address=None,
        comment=None,
        total_price=Decimal("200.00"),
        status="pending",
    )

    db_session.add(first_order)
    await db_session.commit()

    db_session.add(second_order)
    await db_session.commit()

    response = await auth_client.get("/orders/")

    assert response.status_code == 200

    orders = response.json()

    assert len(orders) == 2
    assert orders[0]["id"] == second_order.id
    assert orders[1]["id"] == first_order.id
