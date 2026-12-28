from datetime import datetime
from decimal import Decimal
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from app.schemas.orders import (
    OrderCreate,
    OrderItemCreate,
    OrderItemResponse,
    OrderResponse,
)


def test_order_item_create_valid():
    item = OrderItemCreate(
        product_id=1,
        quantity=2
    )

    assert item.product_id == 1
    assert item.quantity == 2


def test_order_item_rejects_zero_product_id():
    with pytest.raises(ValidationError):
        OrderItemCreate(
            product_id=0,
            quantity=2
        )


def test_order_item_rejects_zero_quantity():
    with pytest.raises(ValidationError):
        OrderItemCreate(
            product_id=1,
            quantity=0
        )


def test_order_item_rejects_negative_quantity():
    with pytest.raises(ValidationError):
        OrderItemCreate(
            product_id=1,
            quantity=-2
        )


def test_order_create_valid():
    order = OrderCreate(
        items=[
            OrderItemCreate(product_id=1, quantity=2),
            OrderItemCreate(product_id=5, quantity=1),
        ]
    )

    assert len(order.items) == 2
    assert order.items[0].quantity == 2


def test_order_create_rejects_empty_items():
    with pytest.raises(ValidationError):
        OrderCreate(items=[])


def test_order_item_response_from_attributes():
    item_data = SimpleNamespace(
        id=1,
        product_id=5,
        product_name="Socks",
        quantity=2,
        price=Decimal("25.00")
    )

    item = OrderItemResponse.model_validate(item_data)

    assert item.id == 1
    assert item.product_name == "Socks"
    assert item.quantity == 2
    assert item.price == Decimal("25.00")


def test_order_response_from_attributes():
    item_data = SimpleNamespace(
        id=1,
        product_id=5,
        product_name="Socks",
        quantity=2,
        price=Decimal("25.00")
    )

    order_data = SimpleNamespace(
    id=1,
    customer_name="Test Customer",
    customer_email="customer@example.com",
    customer_phone="+79990000000",
    delivery_method="pickup",
    delivery_address=None,
    comment=None,
    total_price=Decimal("50.00"),
    status="pending",
    created_at=datetime(2026, 1, 1),
    items=[item_data]
)

    order = OrderResponse.model_validate(order_data)

    assert order.id == 1
    assert order.customer_email == "customer@example.com"
    assert order.total_price == Decimal("50.00")
    assert len(order.items) == 1
    assert order.items[0].product_name == "Socks"