from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database.connection import get_db
from app.database.models import Cart, CartItem, Product, User
from app.schemas.cart import (
    CartItemCreate,
    CartItemUpdate,
    CartItemResponse,
    CartResponse,
)
from app.services.dependencies import get_current_user

router = APIRouter(
    prefix="/cart",
    tags=["Cart"],
)


async def get_or_create_cart(
    user_id: int,
    db: AsyncSession,
):
    result = await db.execute(
        select(Cart)
        .where(Cart.user_id == user_id)
        .options(
            selectinload(Cart.items).selectinload(CartItem.product)
        )
    )

    cart = result.scalar_one_or_none()

    if cart is None:
        cart = Cart(user_id=user_id)

        db.add(cart)
        await db.commit()

        result = await db.execute(
            select(Cart)
            .where(Cart.user_id == user_id)
            .options(
                selectinload(Cart.items).selectinload(CartItem.product)
            )
        )

        cart = result.scalar_one()

    return cart


def build_cart_response(cart: Cart) -> CartResponse:
    items = [
        CartItemResponse(
            id=item.id,
            product_id=item.product_id,
            product_name=item.product.name,
            quantity=item.quantity,
            price=item.product.price,
        )
        for item in cart.items
    ]

    total_price = sum(
        (item.price * item.quantity for item in items),
        Decimal("0.00"),
    )

    return CartResponse(
        items=items,
        total_price=total_price,
    )


@router.get("/", response_model=CartResponse)
async def get_cart(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    cart = await get_or_create_cart(
        current_user.id,
        db,
    )

    return build_cart_response(cart)


@router.post("/items", response_model=CartResponse)
async def add_cart_item(
    item_data: CartItemCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    cart = await get_or_create_cart(current_user.id, db)

    result = await db.execute(
        select(Product).where(
            Product.id == item_data.product_id,
            Product.is_active.is_(True),
        )
    )
    product = result.scalar_one_or_none()

    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found or inactive",
        )

    existing_item = next(
        (
            item for item in cart.items
            if item.product_id == item_data.product_id
        ),
        None,
    )

    if existing_item:
        existing_item.quantity += item_data.quantity
    else:
        cart.items.append(
            CartItem(
                product_id=product.id,
                quantity=item_data.quantity,
            )
        )

    await db.commit()

    result = await db.execute(
        select(Cart)
        .where(Cart.id == cart.id)
        .options(
            selectinload(Cart.items).selectinload(CartItem.product)
        )
    )
    cart = result.scalar_one()

    return build_cart_response(cart)


@router.patch("/items/{item_id}", response_model=CartResponse)
async def update_cart_item(
    item_id: int,
    item_data: CartItemUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    cart = await get_or_create_cart(current_user.id, db)

    result = await db.execute(
        select(CartItem).where(
            CartItem.id == item_id,
            CartItem.cart_id == cart.id,
        )
    )

    cart_item = result.scalar_one_or_none()

    if cart_item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cart item not found",
        )

    cart_item.quantity = item_data.quantity

    await db.commit()

    result = await db.execute(
        select(Cart)
        .where(Cart.id == cart.id)
        .options(
            selectinload(Cart.items).selectinload(CartItem.product)
        )
    )

    cart = result.scalar_one()

    return build_cart_response(cart)


@router.delete("/items/{item_id}", response_model=CartResponse)
async def remove_cart_item(
    item_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    cart = await get_or_create_cart(current_user.id, db)

    result = await db.execute(
        select(CartItem).where(
            CartItem.id == item_id,
            CartItem.cart_id == cart.id
        )
    )

    cart_item = result.scalar_one_or_none()

    if cart_item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cart item not found"
        )

    cart.items.remove(cart_item)
    await db.commit()

    result = await db.execute(
        select(Cart)
        .where(Cart.id == cart.id)
        .options(
            selectinload(Cart.items).selectinload(CartItem.product)
)
    )


    cart = result.scalar_one()

    return build_cart_response(cart)


@router.delete("/items")
async def clear_cart(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    cart = await get_or_create_cart(current_user.id, db)

    for item in cart.items:
        await db.delete(item)

    await db.commit()


    return CartResponse(
        items=[],
        total_price=Decimal("0.00")
    )
