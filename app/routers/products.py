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
