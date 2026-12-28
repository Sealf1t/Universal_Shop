from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator,
)


class OrderItemCreate(BaseModel):
    product_id: int = Field(gt=0)
    quantity: int = Field(gt=0)


class OrderCreate(BaseModel):
    items: list[OrderItemCreate] = Field(min_length=1)


class CheckoutCreate(BaseModel):
    customer_name: str = Field(min_length=2, max_length=150)
    
    customer_phone: str = Field(min_length=5, max_length=30)

    delivery_method: Literal["pickup", "delivery"]
    delivery_address: str | None = Field(
        default=None,
        max_length=500,
    )
    comment: str | None = Field(
        default=None,
        max_length=1000,
    )

    @model_validator(mode="after")
    def validate_delivery_address(self):
        if self.delivery_method == "delivery":
            if not self.delivery_address or not self.delivery_address.strip():
                raise ValueError(
                    "Delivery address is required for delivery"
                )

        return self


class OrderItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: int | None
    product_name: str
    quantity: int
    price: Decimal



class OrderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    customer_name: str
    customer_email: str
    customer_phone: str
    delivery_method: str
    delivery_address: str | None
    comment: str | None
    total_price: Decimal
    status: str
    created_at: datetime
    items: list[OrderItemResponse]