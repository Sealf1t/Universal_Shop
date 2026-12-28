import pytest
from decimal import Decimal

from sqlalchemy import select
from app.database.models import Order

from app.database.models import User, Order, Payment


@pytest.mark.asyncio
async def test_create_payment_success(payment_client, db_session):
    user = User(
        email="payment@example.com",
        password_hash="hashed_password",
        is_admin=False,
    )
    db_session.add(user)
    await db_session.flush()

    order = Order(
        customer_email=user.email,
        total_price=Decimal("100.00"),
        status="pending",
    )
    db_session.add(order)
    await db_session.commit()
    await db_session.refresh(order)

    response = await payment_client.post(
        "/payments/",
        json={"order_id": order.id},
    )

    assert response.status_code == 201
    data = response.json()
    assert data["order_id"] == order.id
    assert data["status"] == "pending"
    assert data["provider_payment_id"] is None


@pytest.mark.asyncio
async def test_create_payment_rejects_nonexistent_order(payment_client):
    response = await payment_client.post(
        "/payments/",
        json={"order_id": 999999},
    )

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_create_payment_requires_authentication(client, db_session):
    response = await client.post(
        "/payments/",
        json={"order_id": 1},
    )

    assert response.status_code in (401, 403)


@pytest.mark.asyncio
async def test_get_payment_success(payment_client, db_session):
    user = User(
        email="payment@example.com",
        password_hash="hashed_password",
        is_admin=False,
    )
    db_session.add(user)
    await db_session.flush()

    order = Order(
        customer_email=user.email,
        total_price=Decimal("75.00"),
        status="pending",
    )
    db_session.add(order)
    await db_session.flush()

    payment = Payment(
        order_id=order.id,
        status="pending",
    )
    db_session.add(payment)
    await db_session.commit()
    await db_session.refresh(payment)

    response = await payment_client.get(f"/payments/{payment.id}")

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == payment.id
    assert data["order_id"] == order.id
    assert data["status"] == "pending"


@pytest.mark.asyncio
async def test_get_nonexistent_payment_returns_404(payment_client):
    response = await payment_client.get("/payments/999999")

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_user_cannot_create_payment_for_another_users_order(
    payment_client,
    db_session,
):
    other_user = User(
        email="other@example.com",
        password_hash="hashed_password",
        is_admin=False,
    )
    db_session.add(other_user)
    await db_session.flush()

    order = Order(
        customer_email=other_user.email,
        total_price=Decimal("100.00"),
        status="pending",
    )
    db_session.add(order)
    await db_session.commit()
    await db_session.refresh(order)

    response = await payment_client.post(
        "/payments/",
        json={"order_id": order.id},
    )

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_user_cannot_get_another_users_payment(
    payment_client,
    db_session,
):
    other_user = User(
        email="otherpayment@example.com",
        password_hash="hashed_password",
        is_admin=False,
    )
    db_session.add(other_user)
    await db_session.flush()

    order = Order(
        customer_email=other_user.email,
        total_price=Decimal("100.00"),
        status="pending",
    )
    db_session.add(order)
    await db_session.flush()

    payment = Payment(
        order_id=order.id,
        status="pending",
    )
    db_session.add(payment)
    await db_session.commit()
    await db_session.refresh(payment)

    response = await payment_client.get(
        f"/payments/{payment.id}"
    )

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_create_payment_rejects_duplicate(
    payment_client,
    db_session,
):
    user = User(
        email="payment@example.com",
        password_hash="hashed_password",
        is_admin=False,
    )
    db_session.add(user)
    await db_session.flush()

    order = Order(
        customer_email=user.email,
        total_price=Decimal("100.00"),
        status="pending",
    )
    db_session.add(order)
    await db_session.flush()

    existing_payment = Payment(
        order_id=order.id,
        status="pending",
    )
    db_session.add(existing_payment)
    await db_session.commit()
    await db_session.refresh(order)

    response = await payment_client.post(
        "/payments/",
        json={"order_id": order.id},
    )

    assert response.status_code == 409


@pytest.mark.asyncio
async def test_create_payment_rejects_cancelled_order(
    payment_client,
    db_session,
):
    user = User(
        email="payment@example.com",
        password_hash="hashed_password",
        is_admin=False,
    )
    db_session.add(user)
    await db_session.flush()

    order = Order(
        customer_email=user.email,
        total_price=Decimal("100.00"),
        status="cancelled",
    )
    db_session.add(order)
    await db_session.commit()
    await db_session.refresh(order)

    response = await payment_client.post(
        "/payments/",
        json={"order_id": order.id},
    )

    assert response.status_code == 400


@pytest.mark.asyncio
async def test_payment_success_simulation(payment_client, db_session):
    user = User(
        email="payment@example.com",
        password_hash="hashed_password",
        is_admin=False,
    )
    db_session.add(user)
    await db_session.flush()

    order = Order(
        customer_email=user.email,
        total_price=Decimal("100.00"),
        status="pending",
    )
    db_session.add(order)
    await db_session.flush()

    payment = Payment(
        order_id=order.id,
        status="pending",
    )
    db_session.add(payment)
    await db_session.commit()
    await db_session.refresh(payment)

    response = await payment_client.patch(
        f"/payments/{payment.id}/simulate-success"
    )

    assert response.status_code == 200
    assert response.json()["status"] == "succeeded"

    await db_session.refresh(order)

    assert order.status == "paid"


@pytest.mark.asyncio
async def test_payment_failure_simulation(payment_client, db_session):
    user = User(
        email="payment@example.com",
        password_hash="hashed_password",
        is_admin=False,
    )
    db_session.add(user)
    await db_session.flush()

    order = Order(
        customer_email=user.email,
        total_price=Decimal("100.00"),
        status="pending",
    )
    db_session.add(order)
    await db_session.flush()

    payment = Payment(
        order_id=order.id,
        status="pending",
    )
    db_session.add(payment)
    await db_session.commit()
    await db_session.refresh(payment)

    response = await payment_client.patch(
        f"/payments/{payment.id}/simulate-failure"
    )

    assert response.status_code == 200
    assert response.json()["status"] == "failed"


@pytest.mark.asyncio
async def test_completed_payment_cannot_be_processed_again(payment_client, db_session):
    order = Order(
        customer_email="payment@example.com",
        total_price=Decimal("100.00"),
        status="paid",
    )
    db_session.add(order)
    await db_session.flush()

    payment = Payment(
        order_id=order.id,
        status="succeeded",
    )
    db_session.add(payment)
    await db_session.commit()
    await db_session.refresh(payment)

    response = await payment_client.patch(
        f"/payments/{payment.id}/simulate-failure"
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Payment has already been processed"


@pytest.mark.asyncio
async def test_get_my_payments(payment_client, db_session):
    user = User(
        email="payment@example.com",
        password_hash="hashed_password",
        is_admin=False,
    )
    db_session.add(user)
    await db_session.flush()

    order = Order(
        customer_email=user.email,
        total_price=Decimal("100.00"),
        status="pending",
    )
    db_session.add(order)
    await db_session.flush()

    payment = Payment(
        order_id=order.id,
        status="pending",
    )
    db_session.add(payment)
    await db_session.commit()

    response = await payment_client.get("/payments/")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["status"] == "pending"


@pytest.mark.asyncio
async def test_get_my_payments_excludes_other_users(
    payment_client,
    db_session,
):
    user = User(
        email="payment@example.com",
        password_hash="hashed_password",
        is_admin=False,
    )
    other_user = User(
        email="other@example.com",
        password_hash="hashed_password",
        is_admin=False,
    )
    db_session.add_all([user, other_user])
    await db_session.flush()

    order = Order(
        customer_email=other_user.email,
        total_price=Decimal("100.00"),
        status="pending",
    )
    db_session.add(order)
    await db_session.flush()

    payment = Payment(
        order_id=order.id,
        status="pending",
    )
    db_session.add(payment)
    await db_session.commit()

    response = await payment_client.get("/payments/")

    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.asyncio
async def test_get_my_payments_requires_auth(client):
    response = await client.get("/payments/")

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_admin_can_get_all_payments(client, db_session):
    order = Order(
        customer_email="customer@example.com",
        total_price=Decimal("100.00"),
        status="pending",
    )
    db_session.add(order)
    await db_session.flush()

    payment = Payment(
        order_id=order.id,
        status="pending",
    )
    db_session.add(payment)
    await db_session.commit()

    response = await client.get("/payments/admin/all")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["status"] == "pending"


@pytest.mark.asyncio
async def test_regular_user_cannot_get_all_payments(payment_client):
    response = await payment_client.get("/payments/admin/all")

    assert response.status_code == 403