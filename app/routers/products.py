from decimal import Decimal

from pathlib import Path

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    UploadFile,
    File,
    Query,
)
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.connection import get_db
from app.database.models import Product, ProductImage, Category
from app.schemas.products import (
    ProductCreate,
    ProductUpdate,
    ProductResponse,
)
from app.services.dependencies import get_current_admin
from app.services.image_service import save_image


router = APIRouter(
    prefix="/products",
    tags=["Products"],
)


@router.patch("/{product_id}", response_model=ProductResponse)
async def update_product(
    product_id: int,
    product_data: ProductUpdate,
    admin=Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    product = await db.get(Product, product_id)

    if product is None:
        raise HTTPException(
            status_code=404,
            detail="Product not found",
        )

    update_data = product_data.model_dump(exclude_unset=True)

    if "category_id" in update_data and update_data["category_id"] is not None:
        category = await db.get(Category, update_data["category_id"])

        if category is None:
            raise HTTPException(
                status_code=404,
                detail="Category not found",
            )

    for field, value in update_data.items():
        if field == "name" and value is not None:
            value = value.strip()

        setattr(product, field, value)

    await db.commit()
    await db.refresh(product)

    return product


@router.delete("/{product_id}", status_code=204)
async def deactivate_product(
    product_id: int,
    admin=Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    product = await db.get(Product, product_id)

    if product is None or not product.is_active:
        raise HTTPException(
            status_code=404,
            detail="Product not found",
        )

    product.is_active = False

    await db.commit()


@router.post("/", response_model=ProductResponse, status_code=201)
async def create_product(
    product_data: ProductCreate,
    admin=Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    if product_data.category_id is not None:
        category = await db.get(Category, product_data.category_id)

        if category is None:
            raise HTTPException(
                status_code=404,
                detail="Category not found",
            )

    product = Product(
        name=product_data.name.strip(),
        description=product_data.description,
        price=product_data.price,
        category_id=product_data.category_id,
    )

    db.add(product)
    await db.commit()
    await db.refresh(product)

    return product



@router.get("/")
async def get_products(
    search: str | None = None,
    category_id: int | None = None,
    sort: str | None = None,
    min_price: Decimal | None = None,
    max_price: Decimal | None = None,
    limit: int = Query(default=10, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    if (
        min_price is not None
        and max_price is not None
        and min_price > max_price
    ):
        raise HTTPException(
            status_code=422,
            detail="min_price cannot be greater than max_price"
        )

    query = select(Product).where(
        Product.is_active.is_(True)
    )

    if search and search.strip():
        query = query.where(
            Product.name.ilike(f"%{search.strip()}%")
        )

    if category_id is not None:
        query = query.where(
            Product.category_id == category_id
        )

    if min_price is not None:
        query = query.where(Product.price >= min_price)

    if max_price is not None:
        query = query.where(Product.price <= max_price)

    # Считаем общее количество товаров до пагинации.
    count_query = select(func.count()).select_from(
        query.order_by(None).subquery()
    )

    count_result = await db.execute(count_query)
    total = count_result.scalar_one()

    # Применяем сортировку и пагинацию.
    if sort == "price_asc":
        query = query.order_by(Product.price.asc())
    elif sort == "price_desc":
        query = query.order_by(Product.price.desc())

    query = query.limit(limit).offset(offset)

    result = await db.execute(query)
    products = result.scalars().all()

    return {
        "items": [
            {
                "id": product.id,
                "name": product.name,
                "description": product.description,
                "price": str(product.price),
                "category_id": product.category_id,
            }
            for product in products
        ],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.get("/{product_id}")
async def get_product(
    product_id: int,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Product).where(
            Product.id == product_id,
            Product.is_active.is_(True),
        )
    )

    product = result.scalar_one_or_none()

    if product is None:
        raise HTTPException(
            status_code=404,
            detail="Product not found",
        )

    return {
        "id": product.id,
        "name": product.name,
        "description": product.description,
        "price": str(product.price),
    }


@router.post("/{product_id}/images")
async def upload_product_image(
    product_id: int,
    file: UploadFile = File(...),
    admin=Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    product = await db.get(Product, product_id)

    if product is None:
        raise HTTPException(
            status_code=404,
            detail="Product not found",
        )

    filename = await save_image(file)

    image = ProductImage(
        product_id=product_id,
        image_path=f"/uploads/{filename}",
    )

    db.add(image)
    await db.commit()
    await db.refresh(image)

    return {
        "message": "Image uploaded",
        "image": image.image_path,
    }


@router.get("/{product_id}/images")
async def get_product_images(
    product_id: int,
    admin=Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    product = await db.get(Product, product_id)

    if product is None:
        raise HTTPException(
            status_code=404,
            detail="Product not found",
        )

    result = await db.execute(
        select(ProductImage).where(
            ProductImage.product_id == product_id
        )
    )

    images = result.scalars().all()

    return [
        {
            "id": image.id,
            "image_path": image.image_path,
        }
        for image in images
    ]


@router.delete("/{product_id}/images/{image_id}", status_code=204)
async def delete_product_image(
    product_id: int,
    image_id: int,
    admin=Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(ProductImage).where(
            ProductImage.id == image_id,
            ProductImage.product_id == product_id,
        )
    )

    image = result.scalar_one_or_none()

    if image is None:
        raise HTTPException(
            status_code=404,
            detail="Image not found",
        )

    image_path = Path("uploads") / Path(image.image_path).name

    await db.delete(image)
    await db.commit()

    if image_path.is_file():
        image_path.unlink()
