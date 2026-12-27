
import pytest
from pydantic import ValidationError

from app.schemas.payments import PaymentCreate, PaymentResponse


def test_payment_create_valid():
    payment = PaymentCreate(order_id=1)

    assert payment.order_id == 1


@pytest.mark.parametrize("order_id", [0, -1])
def test_payment_create_rejects_invalid_order_id(order_id):
    with pytest.raises(ValidationError):
        PaymentCreate(order_id=order_id)


def test_payment_response_valid():
    payment = PaymentResponse(
        id=1,
        order_id=2,
        provider_payment_id=None,
        status="pending",
    )

    assert payment.id == 1
    assert payment.order_id == 2
    assert payment.provider_payment_id is None
    assert payment.status == "pending"
