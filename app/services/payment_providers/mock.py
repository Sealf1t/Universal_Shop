
from decimal import Decimal

from app.services.payment_providers.base import PaymentProvider


class MockPaymentProvider(PaymentProvider):
    """Тестовый провайдер для имитации создания платежей."""

    async def create_payment(
        self,
        payment_id: int,
        order_id: int,
        amount: Decimal,
    ) -> dict:
        return {
            "provider": "mock",
            "provider_payment_id": f"mock-payment-{payment_id}",
            "payment_url": f"http://localhost:8000/mock-payments/{payment_id}",
            "status": "pending",
        }

    def verify_webhook(self, payload: dict) -> bool:
        return payload.get("test_signature") == "valid-test-signature"

    def parse_webhook(self, payload: dict) -> dict:
        return {
            "provider_payment_id": payload.get("provider_payment_id"),
            "status": payload.get("status"),
        }
