from decimal import Decimal

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)

from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.connection import get_db
from app.database.models import Order, OrderItem, Product, User

from app.schemas.orders import (
    OrderCreate,
    OrderResponse,
)

from app.services.dependencies import get_current_user


router = APIRouter(
    prefix="/orders",
    tags=["Orders"],
)


@router.post(
    "/",
    response_model=OrderResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_order(
    order_data: OrderCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    total_price = Decimal("0.00")
    order_items = []

    for item_data in order_data.items:
        product = await db.get(
            Product,
            item_data.product_id
        )

        if product is None or not product.is_active:
            raise HTTPException(
                status_code=404,
                detail=f"Product {item_data.product_id} not found",
            )

        item_price = product.price

        total_price += item_price * item_data.quantity

        order_items.append(
            OrderItem(
                product_id=product.id,
                product_name=product.name,
                quantity=item_data.quantity,
                price=item_price,
            )
        )

    order = Order(
        customer_email=user.email,
        total_price=total_price,
        status="pending",
        items=order_items,
    )

    db.add(order)

    await db.commit()

    result = await db.execute(
        select(Order)
        .options(selectinload(Order.items))
        .where(Order.id == order.id)
    )

    order = result.scalar_one()

    return order


@router.get("/", response_model=list[OrderResponse])
async def get_my_orders(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Order)
        .options(selectinload(Order.items))
        .where(Order.customer_email == user.email)
        .order_by(Order.created_at.desc())
    )

    return result.scalars().all()

@router.get("/{order_id}", response_model=OrderResponse)
async def get_order(
    order_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Order)
        .options(selectinload(Order.items))
        .where(
            Order.id == order_id,
            Order.customer_email == user.email,
        )
    )

    order = result.scalar_one_or_none()

    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found",
        )

    return order


@router.patch("/{order_id}/cancel", response_model=OrderResponse)
async def cancel_order(
    order_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Order)
        .options(selectinload(Order.items))
        .where(
            Order.id == order_id,
            Order.customer_email == user.email,
        )
    )

    order = result.scalar_one_or_none()

    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found",
        )

    if order.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Order cannot be cancelled",
        )

    order.status = "cancelled"

    await db.commit()
    await db.refresh(order)

    return order