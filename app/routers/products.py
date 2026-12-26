
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    UploadFile,
    File,
)
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.connection import get_db
from app.database.models import Product, ProductImage
from app.services.dependencies import get_current_admin
from app.services.image_service import save_image


router = APIRouter(
    prefix="/products",
    tags=["Products"],
)


@router.get("/")
async def get_products(
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Product).where(Product.is_active.is_(True))
    )

    products = result.scalars().all()

    return [
        {
            "id": product.id,
            "name": product.name,
            "description": product.description,
            "price": str(product.price),
            "category_id": product.category_id,
        }
        for product in products
    ]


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
