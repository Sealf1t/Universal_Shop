
from abc import ABC, abstractmethod
from decimal import Decimal


class PaymentProvider(ABC):
    """Базовый интерфейс платёжного провайдера."""

    @abstractmethod
    async def create_payment(
        self,
        payment_id: int,
        order_id: int,
        amount: Decimal,
    ) -> dict:
        """Создаёт платёж и возвращает данные для его проведения."""
        pass

    @abstractmethod
    def verify_webhook(self, payload: dict) -> bool:
        """Проверяет подлинность уведомления от провайдера."""
        pass

    @abstractmethod
    def parse_webhook(self, payload: dict) -> dict:
        """Извлекает данные о результате платежа."""
        pass
