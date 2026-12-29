import pytest

from io import BytesIO

from PIL import Image

import app.services.image_service as image_service

def make_test_image(format="PNG"):
    buffer = BytesIO()

    Image.new(
        "RGB",
        (100, 100),
        color="blue"
    ).save(buffer, format=format)

    return buffer.getvalue()


@pytest.mark.asyncio
async def test_get_products_empty(client):
    response = await client.get("/products/")

    assert response.status_code == 200
    data = response.json()
    assert data["items"] == []
    assert data["total"] == 0
    assert data["limit"] == 10
    assert data["offset"] == 0

@pytest.mark.asyncio
async def test_create_product(client):
    response = await client.post(
        "/products/",
        json={
            "name": "Test Socks",
            "description": "Test product",
            "price": "25.00",
            "category_id": None
        }
    )

    assert response.status_code == 201

    data = response.json()

    assert data["name"] == "Test Socks"
    assert data["description"] == "Test product"
    assert data["price"] == "25.00"
    assert data["is_active"] is True


@pytest.mark.asyncio
async def test_get_products_returns_created_product(client):
    await client.post(
        "/products/",
        json={
            "name": "Test Socks",
            "description": "Test product",
            "price": "25.00",
            "category_id": None
        }
    )

    response = await client.get("/products/")

    assert response.status_code == 200

    data = response.json()
    products = data["items"]

    assert len(products) == 1
    assert products[0]["name"] == "Test Socks"
    assert products[0]["price"] == "25.00"
    assert data["total"] == 1


@pytest.mark.asyncio
async def test_get_product_by_id(client):
    create_response = await client.post(
        "/products/",
        json={
            "name": "Blue T-Shirt",
            "description": "Cotton T-Shirt",
            "price": "35.00",
            "category_id": None
        }
    )

    product_id = create_response.json()["id"]

    response = await client.get(f"/products/{product_id}")

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == product_id
    assert data["name"] == "Blue T-Shirt"
    assert data["price"] == "35.00"


@pytest.mark.asyncio
async def test_update_product(client):
    create_response = await client.post(
        "/products/",
        json={
            "name": "Old Socks",
            "description": "Old description",
            "price": "25.00",
            "category_id": None
        }
    )

    product_id = create_response.json()["id"]

    response = await client.patch(
        f"/products/{product_id}",
        json={
            "name": "New Socks",
            "price": "30.00"
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["name"] == "New Socks"
    assert data["price"] == "30.00"
    assert data["description"] == "Old description"

@pytest.mark.asyncio
async def test_deactivate_product(client):
    create_response = await client.post(
        "/products/",
        json={
            "name": "Delete Me",
            "description": "Test product",
            "price": "20.00",
            "category_id": None
        }
    )

    product_id = create_response.json()["id"]

    response = await client.delete(
        f"/products/{product_id}"
    )

    assert response.status_code == 204

    # Удалённый товар больше не должен отображаться
    get_response = await client.get(
        f"/products/{product_id}"
    )

    assert get_response.status_code == 404

    # В списке активных товаров его тоже быть не должно
    list_response = await client.get("/products/")

    assert list_response.status_code == 200
    assert list_response.json()["items"] == []
    assert list_response.json()["total"] == 0

@pytest.mark.asyncio
async def test_get_product_not_found(client):
    response = await client.get("/products/999999")

    assert response.status_code == 404
    assert response.json() == {
        "detail": "Product not found"
    }

@pytest.mark.asyncio
async def test_create_product_rejects_empty_name(client):
    response = await client.post(
        "/products/",
        json={
            "name": "   ",
            "description": "Test product",
            "price": "25.00",
            "category_id": None
        }
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_product_rejects_zero_price(client):
    response = await client.post(
        "/products/",
        json={
            "name": "Test Socks",
            "description": "Test product",
            "price": "0.00",
            "category_id": None
        }
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_product_rejects_invalid_category(client):
    response = await client.post(
        "/products/",
        json={
            "name": "Test Socks",
            "description": "Test product",
            "price": "25.00",
            "category_id": 999999
        }
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Category not found"

@pytest.mark.asyncio
async def test_update_product_not_found(client):
    response = await client.patch(
        "/products/999999",
        json={"name": "New Product"}
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Product not found"


@pytest.mark.asyncio
async def test_update_product_rejects_null_name(client):
    response = await client.patch(
        "/products/1",
        json={"name": None}
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_update_product_rejects_null_price(client):
    response = await client.patch(
        "/products/1",
        json={"price": None}
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_update_product_rejects_empty_name(client):
    response = await client.patch(
        "/products/1",
        json={"name": "   "}
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_update_product_rejects_zero_price(client):
    response = await client.patch(
        "/products/1",
        json={"price": "0.00"}
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_update_product_rejects_invalid_category(client):
    create_response = await client.post(
        "/products/",
        json={
            "name": "Test Socks",
            "description": "Test product",
            "price": "25.00",
            "category_id": None
        }
    )

    product_id = create_response.json()["id"]

    response = await client.patch(
        f"/products/{product_id}",
        json={"category_id": 999999}
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Category not found"


@pytest.mark.asyncio
async def test_deactivate_product_not_found(client):
    response = await client.delete("/products/999999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Product not found"


@pytest.mark.asyncio
async def test_deactivate_product_twice_returns_not_found(client):
    create_response = await client.post(
        "/products/",
        json={
            "name": "Test Socks",
            "description": "Test product",
            "price": "25.00",
            "category_id": None
        }
    )

    product_id = create_response.json()["id"]

    first_response = await client.delete(
        f"/products/{product_id}"
    )

    assert first_response.status_code == 204

    second_response = await client.delete(
        f"/products/{product_id}"
    )

    assert second_response.status_code == 404

@pytest.mark.asyncio
async def test_upload_product_image(client, tmp_path, monkeypatch):
    monkeypatch.setattr(
        image_service,
        "UPLOAD_DIR",
        tmp_path
    )

    create_response = await client.post(
        "/products/",
        json={
            "name": "Image Test Product",
            "description": "Test",
            "price": "25.00",
            "category_id": None
        }
    )

    product_id = create_response.json()["id"]

    response = await client.post(
        f"/products/{product_id}/images",
        files={
            "file": (
                "test.png",
                make_test_image(),
                "image/png"
            )
        }
    )

    assert response.status_code == 200
    assert response.json()["message"] == "Image uploaded"

    filename = response.json()["image"].split("/")[-1]

    assert (tmp_path / filename).is_file()


@pytest.mark.asyncio
async def test_upload_product_image_converts_to_jpeg(
    client,
    tmp_path,
    monkeypatch
):
    monkeypatch.setattr(
        image_service,
        "UPLOAD_DIR",
        tmp_path
    )

    create_response = await client.post(
        "/products/",
        json={
            "name": "JPEG Test Product",
            "description": "Test",
            "price": "25.00",
            "category_id": None
        }
    )

    product_id = create_response.json()["id"]

    response = await client.post(
        f"/products/{product_id}/images",
        files={
            "file": (
                "test.png",
                make_test_image("PNG"),
                "image/png"
            )
        }
    )

    assert response.status_code == 200

    filename = response.json()["image"].split("/")[-1]

    saved_image = Image.open(tmp_path / filename)

    assert saved_image.format == "JPEG"

@pytest.mark.asyncio
async def test_upload_product_rejects_invalid_image(
    client, tmp_path, monkeypatch
):
    monkeypatch.setattr(image_service, "UPLOAD_DIR", tmp_path)

    create_response = await client.post(
        "/products/",
        json={
            "name": "Test Product",
            "price": "25.00",
            "description": "Test",
            "category_id": None
        }
    )

    product_id = create_response.json()["id"]

    response = await client.post(
        f"/products/{product_id}/images",
        files={
            "file": ("test.txt", b"not an image", "text/plain")
        }
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid image"


@pytest.mark.asyncio
async def test_upload_product_rejects_unsupported_format(
    client, tmp_path, monkeypatch
):
    monkeypatch.setattr(image_service, "UPLOAD_DIR", tmp_path)

    create_response = await client.post(
        "/products/",
        json={
            "name": "Test Product",
            "price": "25.00",
            "description": "Test",
            "category_id": None
        }
    )

    product_id = create_response.json()["id"]

    response = await client.post(
        f"/products/{product_id}/images",
        files={
            "file": (
                "test.bmp",
                make_test_image("BMP"),
                "image/bmp"
            )
        }
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Unsupported image format"


@pytest.mark.asyncio
async def test_upload_product_rejects_large_image(
    client, tmp_path, monkeypatch
):
    monkeypatch.setattr(image_service, "UPLOAD_DIR", tmp_path)

    create_response = await client.post(
        "/products/",
        json={
            "name": "Test Product",
            "price": "25.00",
            "description": "Test",
            "category_id": None
        }
    )

    product_id = create_response.json()["id"]

    large_file = b"x" * (5 * 1024 * 1024 + 1)

    response = await client.post(
        f"/products/{product_id}/images",
        files={
            "file": ("large.png", large_file, "image/png")
        }
    )

    assert response.status_code == 413
    assert response.json()["detail"] == "Image is too large"


@pytest.mark.asyncio
async def test_upload_image_product_not_found(
    client, tmp_path, monkeypatch
):
    monkeypatch.setattr(image_service, "UPLOAD_DIR", tmp_path)

    response = await client.post(
        "/products/999999/images",
        files={
            "file": ("test.png", make_test_image(), "image/png")
        }
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Product not found"

@pytest.mark.asyncio
async def test_get_product_images(client, tmp_path, monkeypatch):
    monkeypatch.setattr(image_service, "UPLOAD_DIR", tmp_path)

    create_response = await client.post(
        "/products/",
        json={
            "name": "Image Test Product",
            "price": "25.00",
            "description": "Test",
            "category_id": None
        }
    )

    product_id = create_response.json()["id"]

    await client.post(
        f"/products/{product_id}/images",
        files={
            "file": ("test.png", make_test_image(), "image/png")
        }
    )

    response = await client.get(
        f"/products/{product_id}/images"
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["image_path"].startswith("/uploads/")


@pytest.mark.asyncio
async def test_get_product_images_not_found(client):
    response = await client.get("/products/999999/images")

    assert response.status_code == 404
    assert response.json()["detail"] == "Product not found"


@pytest.mark.asyncio
async def test_delete_product_image(client, tmp_path, monkeypatch):
    upload_dir = tmp_path / "uploads"
    upload_dir.mkdir()

    monkeypatch.setattr(
        image_service,
        "UPLOAD_DIR",
        upload_dir
    )

    monkeypatch.chdir(tmp_path)

    create_response = await client.post(
        "/products/",
        json={
            "name": "Image Delete Test",
            "price": "25.00",
            "description": "Test",
            "category_id": None
        }
    )

    product_id = create_response.json()["id"]

    await client.post(
        f"/products/{product_id}/images",
        files={
            "file": ("test.png", make_test_image(), "image/png")
        }
    )

    images_response = await client.get(
        f"/products/{product_id}/images"
    )

    image_data = images_response.json()[0]
    image_id = image_data["id"]
    filename = image_data["image_path"].split("/")[-1]

    assert (upload_dir / filename).is_file()

    response = await client.delete(
        f"/products/{product_id}/images/{image_id}"
    )

    assert response.status_code == 204
    assert not (upload_dir / filename).exists()

    remaining_images = await client.get(
        f"/products/{product_id}/images"
    )

    assert remaining_images.json() == []


@pytest.mark.asyncio
async def test_delete_product_image_not_found(client):
    create_response = await client.post(
        "/products/",
        json={
            "name": "Test Product",
            "price": "25.00",
            "description": "Test",
            "category_id": None
        }
    )

    product_id = create_response.json()["id"]

    response = await client.delete(
        f"/products/{product_id}/images/999999"
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Image not found"


@pytest.mark.asyncio
async def test_delete_image_from_wrong_product(
    client, tmp_path, monkeypatch
):
    upload_dir = tmp_path / "uploads"
    upload_dir.mkdir()

    monkeypatch.setattr(image_service, "UPLOAD_DIR", upload_dir)
    monkeypatch.chdir(tmp_path)

    # Создаём первый товар
    first_product = await client.post(
        "/products/",
        json={
            "name": "First Product",
            "price": "25.00",
            "category_id": None
        }
    )

    first_id = first_product.json()["id"]

    # Создаём второй товар
    second_product = await client.post(
        "/products/",
        json={
            "name": "Second Product",
            "price": "30.00",
            "category_id": None
        }
    )

    second_id = second_product.json()["id"]

    # Загружаем изображение первому товару
    await client.post(
        f"/products/{first_id}/images",
        files={
            "file": ("test.png", make_test_image(), "image/png")
        }
    )

    images = await client.get(
        f"/products/{first_id}/images"
    )

    image_id = images.json()[0]["id"]

    # Пытаемся удалить изображение через ID второго товара
    response = await client.delete(
        f"/products/{second_id}/images/{image_id}"
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Image not found"

    # Проверяем, что изображение первого товара осталось
    remaining = await client.get(
        f"/products/{first_id}/images"
    )

    assert len(remaining.json()) == 1

@pytest.mark.asyncio
async def test_search_products_by_name(client):
    await client.post(
        "/products/",
        json={
            "name": "Gaming Keyboard",
            "description": "Test keyboard",
            "price": "100.00",
            "category_id": None
        }
    )

    await client.post(
        "/products/",
        json={
            "name": "Wireless Mouse",
            "description": "Test mouse",
            "price": "50.00",
            "category_id": None
        }
    )

    response = await client.get(
        "/products/?search=Keyboard"
    )

    assert response.status_code == 200

    products = response.json()["items"]

    assert len(products) == 1
    assert products[0]["name"] == "Gaming Keyboard"


@pytest.mark.asyncio
async def test_search_products_is_case_insensitive(client):
    await client.post(
        "/products/",
        json={
            "name": "Gaming Keyboard",
            "description": "Test keyboard",
            "price": "100.00",
            "category_id": None
        }
    )

    response = await client.get(
        "/products/?search=gaming"
    )

    assert response.status_code == 200
    products = response.json()["items"]
    assert len(products) == 1
    assert products[0]["name"] == "Gaming Keyboard"


@pytest.mark.asyncio
async def test_search_products_returns_empty_list_when_not_found(client):
    await client.post(
        "/products/",
        json={
            "name": "Gaming Keyboard",
            "description": "Test keyboard",
            "price": "100.00",
            "category_id": None
        }
    )

    response = await client.get(
        "/products/?search=Phone"
    )

    assert response.status_code == 200
    assert response.json()["items"] == []
    assert response.json()["total"] == 0


@pytest.mark.asyncio
async def test_sort_products_by_price_ascending(client):
    await client.post(
        "/products/",
        json={
            "name": "Expensive Product",
            "description": "Test",
            "price": "300.00",
            "category_id": None
        }
    )

    await client.post(
        "/products/",
        json={
            "name": "Cheap Product",
            "description": "Test",
            "price": "50.00",
            "category_id": None
        }
    )

    response = await client.get(
        "/products/?sort=price_asc"
    )

    assert response.status_code == 200

    products = response.json()["items"]

    assert products[0]["name"] == "Cheap Product"
    assert products[1]["name"] == "Expensive Product"


@pytest.mark.asyncio
async def test_sort_products_by_price_descending(client):
    await client.post(
        "/products/",
        json={
            "name": "Cheap Product",
            "description": "Test",
            "price": "50.00",
            "category_id": None
        }
    )

    await client.post(
        "/products/",
        json={
            "name": "Expensive Product",
            "description": "Test",
            "price": "300.00",
            "category_id": None
        }
    )

    response = await client.get(
        "/products/?sort=price_desc"
    )

    assert response.status_code == 200

    products = response.json()["items"]

    assert products[0]["name"] == "Expensive Product"
    assert products[1]["name"] == "Cheap Product"


@pytest.mark.asyncio
async def test_sort_products_with_category_filter(client):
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
            "name": "Expensive Keyboard",
            "description": "Test",
            "price": "300.00",
            "category_id": category_id
        }
    )

    await client.post(
        "/products/",
        json={
            "name": "Cheap Keyboard",
            "description": "Test",
            "price": "50.00",
            "category_id": category_id
        }
    )

    await client.post(
        "/products/",
        json={
            "name": "Other Product",
            "description": "Test",
            "price": "10.00",
            "category_id": None
        }
    )

    response = await client.get(
        f"/products/?category_id={category_id}&sort=price_asc"
    )

    assert response.status_code == 200

    products = response.json()["items"]

    assert len(products) == 2
    assert products[0]["name"] == "Cheap Keyboard"
    assert products[1]["name"] == "Expensive Keyboard"

@pytest.mark.asyncio
async def test_get_products_with_limit(client):
    for i in range(5):
        await client.post(
            "/products/",
            json={
                "name": f"Product {i}",
                "description": "Test",
                "price": "25.00",
                "category_id": None
            }
        )

    response = await client.get("/products/?limit=2")

    assert response.status_code == 200
    data = response.json()
    assert len(data["items"]) == 2
    assert data["total"] == 5
    assert data["limit"] == 2
    assert data["offset"] == 0


@pytest.mark.asyncio
async def test_get_products_with_offset(client):
    for i in range(5):
        await client.post(
            "/products/",
            json={
                "name": f"Product {i}",
                "description": "Test",
                "price": "25.00",
                "category_id": None
            }
        )

    response = await client.get("/products/?offset=2")

    assert response.status_code == 200
    data = response.json()
    assert len(data["items"]) == 3
    assert data["items"][0]["name"] == "Product 2"
    assert data["total"] == 5
    assert data["offset"] == 2


@pytest.mark.asyncio
async def test_get_products_with_limit_and_offset(client):
    for i in range(5):
        await client.post(
            "/products/",
            json={
                "name": f"Product {i}",
                "description": "Test",
                "price": "25.00",
                "category_id": None
            }
        )

    response = await client.get(
        "/products/?limit=2&offset=2"
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["items"]) == 2
    assert data["items"][0]["name"] == "Product 2"
    assert data["items"][1]["name"] == "Product 3"
    assert data["total"] == 5
    assert data["limit"] == 2
    assert data["offset"] == 2

@pytest.mark.asyncio
async def test_get_products_rejects_zero_limit(client):
    response = await client.get("/products/?limit=0")
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_get_products_rejects_too_large_limit(client):
    response = await client.get("/products/?limit=101")
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_get_products_rejects_negative_offset(client):
    response = await client.get("/products/?offset=-1")
    assert response.status_code == 422

@pytest.mark.asyncio
async def test_filter_products_by_min_price(client):
    for name, price in [
        ("Cheap Product", "50.00"),
        ("Medium Product", "150.00"),
        ("Expensive Product", "300.00"),
    ]:
        await client.post(
            "/products/",
            json={
                "name": name,
                "description": "Test",
                "price": price,
                "category_id": None
            }
        )

    response = await client.get("/products/?min_price=100")

    assert response.status_code == 200
    products = response.json()["items"]
    assert len(products) == 2
    assert all(float(p["price"]) >= 100 for p in products)


@pytest.mark.asyncio
async def test_filter_products_by_max_price(client):
    for name, price in [
        ("Cheap Product", "50.00"),
        ("Medium Product", "150.00"),
        ("Expensive Product", "300.00"),
    ]:
        await client.post(
            "/products/",
            json={
                "name": name,
                "description": "Test",
                "price": price,
                "category_id": None
            }
        )

    response = await client.get("/products/?max_price=100")

    assert response.status_code == 200
    products = response.json()["items"]
    assert len(products) == 1
    assert float(products[0]["price"]) == 50


@pytest.mark.asyncio
async def test_filter_products_by_price_range(client):
    for name, price in [
        ("Cheap Product", "50.00"),
        ("Medium Product", "150.00"),
        ("Expensive Product", "300.00"),
    ]:
        await client.post(
            "/products/",
            json={
                "name": name,
                "description": "Test",
                "price": price,
                "category_id": None
            }
        )

    response = await client.get(
        "/products/?min_price=100&max_price=200"
    )

    assert response.status_code == 200
    products = response.json()["items"]
    assert len(products) == 1
    assert float(products[0]["price"]) == 150

@pytest.mark.asyncio
async def test_filter_products_invalid_price_range(client):
    response = await client.get(
        "/products/?min_price=500&max_price=100"
    )

    assert response.status_code == 422