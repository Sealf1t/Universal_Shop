
from pydantic import BaseModel, ConfigDict, Field


class PaymentCreate(BaseModel):
    order_id: int = Field(gt=0)


class PaymentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    order_id: int
    provider: str = "mock"
    payment_url: str | None = None
    provider_payment_id: str | None = None
    status: str


class PaymentWebhook(BaseModel):
    provider_payment_id: str = Field(min_length=1, max_length=255)
    status: str
    test_signature: str | None = None

