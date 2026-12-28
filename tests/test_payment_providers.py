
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

def test_provider_parses_webhook():
    provider = MockPaymentProvider()

    payload = {
        "provider_payment_id": "mock-payment-1",
        "status": "succeeded"
    }

    result = provider.parse_webhook(payload)


    assert result["provider_payment_id"] == "mock-payment-1"
    assert result["status"] == "succeeded"


def test_mock_provider_parses_incomplete_webhook():
    provider = MockPaymentProvider()

    result = provider.parse_webhook({})

    assert result["provider_payment_id"] is None
    assert result["status"] is None


def test_mock_provider_accepts_valid_test_signature():
    provider = MockPaymentProvider()

    payload = {
        "provider_payment_id": "mock-payment-1",
        "status": "succeeded",
        "test_signature": "valid-test-signature",
    }

    assert provider.verify_webhook(payload) is True


def test_mock_provider_rejects_invalid_test_signature():
    provider = MockPaymentProvider()

    payload = {
        "provider_payment_id": "mock-payment-1",
        "status": "succeeded",
        "test_signature": "wrong-signature",
    }

    assert provider.verify_webhook(payload) is False

