from types import SimpleNamespace
import pytest
from pydantic import ValidationError
from decimal import Decimal
from app.schemas.products import ProductCreate, ProductUpdate, ProductResponse



def test_product_update_valid():
    product = ProductUpdate(
        name="  New Socks  ",
        price=Decimal("30.00")
    )

    assert product.name == "New Socks"
    assert product.price == Decimal("30.00")


def test_product_update_rejects_null_name():
    with pytest.raises(ValidationError):
        ProductUpdate(name=None)


def test_product_update_rejects_null_price():
    with pytest.raises(ValidationError):
        ProductUpdate(price=None)


def test_product_update_rejects_empty_name():
    with pytest.raises(ValidationError):
        ProductUpdate(name="   ")


def test_product_update_rejects_zero_price():
    with pytest.raises(ValidationError):
        ProductUpdate(price=Decimal("0.00"))


def test_product_update_rejects_too_many_decimal_places():
    with pytest.raises(ValidationError):
        ProductUpdate(price=Decimal("12.345"))


def test_product_update_rejects_too_many_digits():
    with pytest.raises(ValidationError):
        ProductUpdate(price=Decimal("123456789.12"))


def test_product_update_rejects_too_long_name():
    with pytest.raises(ValidationError):
        ProductUpdate(name="A" * 151)


def test_product_response_from_attributes():
    product_data = SimpleNamespace(
        id=1,
        name="Socks",
        description="Test product",
        price=Decimal("25.00"),
        is_active=True,
        category_id=None
    )

    product = ProductResponse.model_validate(product_data)

    assert product.id == 1
    assert product.name == "Socks"
    assert product.price == Decimal("25.00")
    assert product.is_active is True
    assert product.category_id is None

def test_product_create_valid():
    product = ProductCreate(
        name="Socks",
        description="Test product",
        price=Decimal("25.00"),
        category_id=None
    )

    assert product.name == "Socks"
    assert product.price == Decimal("25.00")


def test_product_create_strips_name():
    product = ProductCreate(
        name="  Socks  ",
        price=Decimal("25.00")
    )

    assert product.name == "Socks"


def test_product_create_rejects_empty_name():
    with pytest.raises(ValidationError):
        ProductCreate(
            name="   ",
            price=Decimal("25.00")
        )