from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.connection import get_db
from app.database.models import Order, Payment, User
from app.schemas.payments import PaymentCreate, PaymentResponse
from app.services.dependencies import get_current_user, get_current_admin

from app.services.payment_providers.mock import MockPaymentProvider
from app.schemas.payments import PaymentCreate, PaymentResponse, PaymentWebhook


router = APIRouter(prefix="/payments", tags=["Payments"])


@router.post(
    "/",
    response_model=PaymentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_payment(
    payment_data: PaymentCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Order).where(
            Order.id == payment_data.order_id,
            Order.customer_email == user.email,
        )
    )
    order = result.scalar_one_or_none()

    if order is None:
        raise HTTPException(
            status_code=404,
            detail="Order not found",
        )

    if order.status != "pending":
        raise HTTPException(
            status_code=400,
            detail="Order cannot be paid",
        )

    existing_payment = await db.execute(
        select(Payment).where(Payment.order_id == order.id)
    )

    if existing_payment.scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=409,
            detail="Payment already exists",
        )

    payment = Payment(
        order_id=order.id,
        provider="mock",
        status="pending",
    )

    db.add(payment)
    await db.commit()
    await db.refresh(payment)

    provider = MockPaymentProvider()

    payment_data_from_provider = await provider.create_payment(
        payment_id=payment.id,
        order_id=order.id,
        amount=order.total_price,
    )

    payment.provider_payment_id = payment_data_from_provider[
        "provider_payment_id"
    ]
    payment.payment_url = payment_data_from_provider["payment_url"]

    await db.commit()
    await db.refresh(payment)

    return payment


@router.patch(
    "/{payment_id}/simulate-success",
    response_model=PaymentResponse,
)
async def simulate_payment_success(
    payment_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Payment).options(selectinload(Payment.order)).join(Order).where(
            Payment.id == payment_id,
            Order.customer_email == user.email,
        )
    )
    payment = result.scalar_one_or_none()

    if payment is None:
        raise HTTPException(
            status_code=404,
            detail="Payment not found",
        )

    if payment.status != "pending":
        raise HTTPException(
            status_code=400,
            detail="Payment has already been processed",
        )

    payment.status = "succeeded"
    payment.order.status = "paid"

    await db.commit()
    await db.refresh(payment)

    return payment


@router.patch(
    "/{payment_id}/simulate-failure",
    response_model=PaymentResponse,
)
async def simulate_payment_failure(
    payment_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Payment)
        .join(Order)
        .where(
            Payment.id == payment_id,
            Order.customer_email == user.email,
        )
    )
    payment = result.scalar_one_or_none()

    if payment is None:
        raise HTTPException(
            status_code=404,
            detail="Payment not found",
        )

    if payment.status != "pending":
        raise HTTPException(
            status_code=400,
            detail="Payment has already been processed",
        )

    payment.status = "failed"

    await db.commit()
    await db.refresh(payment)

    return payment


@router.get("/", response_model=list[PaymentResponse])
async def get_my_payments(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Payment).join(Order).where(Order.customer_email == user.email).order_by(Payment.id.desc())
    )

    return result.scalars().all()


@router.get("/admin/all", response_model=list[PaymentResponse])
async def get_all_payments(
    admin: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Payment).order_by(Payment.id.desc())
    )
    return result.scalars().all()


@router.get(
    "/{payment_id}",
    response_model=PaymentResponse,
)
async def get_payment(
    payment_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Payment)
        .join(Order)
        .where(
            Payment.id == payment_id,
            Order.customer_email == user.email,
        )
    )

    payment = result.scalar_one_or_none()

    if payment is None:
        raise HTTPException(
            status_code=404,
            detail="Payment not found",
        )

    return payment


@router.post("/webhook/mock")
async def mock_payment_webhook(
    webhook_data: PaymentWebhook,
    db: AsyncSession = Depends(get_db),
):
    provider = MockPaymentProvider()

    payload = webhook_data.model_dump()

    if not provider.verify_webhook(payload):
        raise HTTPException(
            status_code=400,
            detail="Invalid webhook signature",
        )

    webhook_result = provider.parse_webhook(payload)

    result = await db.execute(
        select(Payment).options(
            selectinload(Payment.order)
        ).where(
            Payment.provider_payment_id
            == webhook_result["provider_payment_id"],
            Payment.provider == "mock",
        )
    )
    payment = result.scalar_one_or_none()

    if payment is None:
        raise HTTPException(
            status_code=404,
            detail="Payment not found",
        )

    if payment.status != "pending":
        raise HTTPException(
            status_code=409,
            detail="Payment has already been processed",
        )

    if webhook_result["status"] not in {"succeeded", "failed"}:
        raise HTTPException(
            status_code=400,
            detail="Invalid payment status",
        )

    payment.status = webhook_result["status"]

    if payment.status == "succeeded":
        payment.order.status = "paid"

    await db.commit()

    return {"message": "Webhook processed"}
