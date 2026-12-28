from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.schemas.cart import (
    CartItemCreate,
    CartItemUpdate,
    CartItemResponse,
    CartResponse,
)


@pytest.mark.parametrize(
    "product_id, quantity",
    [
        (1, 1),
        (10, 5),
    ],
)
def test_cart_item_create_valid(product_id, quantity):
    item = CartItemCreate(
        product_id=product_id,
        quantity=quantity,
    )

    assert item.product_id == product_id
    assert item.quantity == quantity


@pytest.mark.parametrize(
    "data",
    [
        {"product_id": 0, "quantity": 1},
        {"product_id": -1, "quantity": 1},
        {"product_id": 1, "quantity": 0},
        {"product_id": 1, "quantity": -1},
    ],
)
def test_cart_item_create_invalid(data):
    with pytest.raises(ValidationError):
        CartItemCreate(**data)


@pytest.mark.parametrize(
    "quantity",
    [1, 2, 10],
)
def test_cart_item_update_valid(quantity):
    item = CartItemUpdate(quantity=quantity)

    assert item.quantity == quantity


@pytest.mark.parametrize(
    "quantity",
    [0, -1],
)
def test_cart_item_update_invalid(quantity):
    with pytest.raises(ValidationError):
        CartItemUpdate(quantity=quantity)


def test_cart_item_response():
    item = CartItemResponse(
        id=1,
        product_id=10,
        product_name="Coffee",
        quantity=2,
        price=Decimal("5.50"),
    )

    assert item.id == 1
    assert item.product_id == 10
    assert item.product_name == "Coffee"
    assert item.quantity == 2
    assert item.price == Decimal("5.50")


def test_cart_response():
    item = CartItemResponse(
        id=1,
        product_id=10,
        product_name="Coffee",
        quantity=2,
        price=Decimal("5.50"),
    )

    cart = CartResponse(
        items=[item],
        total_price=Decimal("11.00"),
    )

    assert len(cart.items) == 1
    assert cart.total_price == Decimal("11.00")


def test_cart_response_empty():
    cart = CartResponse(
        items=[],
        total_price=Decimal("0.00"),
    )

    assert cart.items == []
    assert cart.total_price == Decimal("0.00")