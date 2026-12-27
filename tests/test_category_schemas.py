import pytest
from types import SimpleNamespace
from pydantic import ValidationError

from app.schemas.categories import (
    CategoryCreate,
    CategoryUpdate,
    CategoryResponse,
)


def test_category_create_valid():
    category = CategoryCreate(
        name="Electronics",
        slug="electronics"
    )

    assert category.name == "Electronics"
    assert category.slug == "electronics"


def test_category_create_strips_and_normalizes():
    category = CategoryCreate(
        name="  Electronics  ",
        slug="  ELECTRONICS  "
    )

    assert category.name == "Electronics"
    assert category.slug == "electronics"


def test_category_create_rejects_empty_name():
    with pytest.raises(ValidationError):
        CategoryCreate(
            name="   ",
            slug="electronics"
        )


def test_category_create_rejects_empty_slug():
    with pytest.raises(ValidationError):
        CategoryCreate(
            name="Electronics",
            slug="   "
        )


def test_category_update_allows_omitted_fields():
    category = CategoryUpdate()

    assert category.name is None
    assert category.slug is None


def test_category_update_rejects_null_name():
    with pytest.raises(ValidationError):
        CategoryUpdate(name=None)


def test_category_update_rejects_empty_slug():
    with pytest.raises(ValidationError):
        CategoryUpdate(slug="   ")


def test_category_response_from_attributes():
    category_data = SimpleNamespace(
        id=1,
        name="Electronics",
        slug="electronics"
    )

    category = CategoryResponse.model_validate(category_data)

    assert category.id == 1
    assert category.name == "Electronics"
    assert category.slug == "electronics"