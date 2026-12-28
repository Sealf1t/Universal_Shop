
from decimal import Decimal

import pytest

from app.services.payment_providers.mock import MockPaymentProvider


@pytest.mark.asyncio
async def test_mock_provider_creates_payment():
    provider = MockPaymentProvider()

    result = await provider.create_payment(
        payment_id=1,
        order_id=10,
        amount=Decimal("1500.00"),
    )

    assert result["provider"] == "mock"
    assert result["provider_payment_id"] == "mock-payment-1"
    assert result["payment_url"] == "http://localhost:8000/mock-payments/1"
    assert result["status"] == "pending"


def test_mock_provider_rejects_webhook():
    provider = MockPaymentProvider()

    assert provider.verify_webhook({}) is False
