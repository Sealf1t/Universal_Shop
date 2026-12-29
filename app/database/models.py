from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import (
    String,
    Integer,
    Boolean,
    Text,
    ForeignKey,
    Numeric,
    DateTime,
    UniqueConstraint
)

from sqlalchemy.orm import (
    Mapped,
    mapped_column,
    relationship
)

from app.database.connection import Base


class ShopSettings(Base):
    __tablename__ = "shop_settings"

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    name: Mapped[str] = mapped_column(
        String(150),
        default="My Shop"
    )

    description: Mapped[str] = mapped_column(
        Text,
        default=""
    )

    theme: Mapped[str] = mapped_column(
        String(50),
        default="coffee"
    )

    primary_color: Mapped[str] = mapped_column(
        String(20),
        default="#795548"
    )

    currency: Mapped[str] = mapped_column(
        String(3),
        default="EUR"
    )


class Category(Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    name: Mapped[str] = mapped_column(
        String(100)
    )

    slug: Mapped[str] = mapped_column(
        String(120),
        unique=True
    )

    products = relationship(
        "Product",
        back_populates="category"
    )


class Product(Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    name: Mapped[str] = mapped_column(
        String(150)
    )

    description: Mapped[str] = mapped_column(
        Text,
        default=""
    )

    price: Mapped[Decimal] = mapped_column(
        Numeric(10, 2)
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True
    )

    category_id: Mapped[int | None] = mapped_column(
        ForeignKey("categories.id"),
        nullable=True
    )

    category = relationship(
        "Category",
        back_populates="products"
    )

    images = relationship(
        "ProductImage",
        back_populates="product",
        cascade="all, delete-orphan"
    )


class ProductImage(Base):
    __tablename__ = "product_images"

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    image_path: Mapped[str] = mapped_column(
        String(500)
    )

    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id")
    )

    product = relationship(
        "Product",
        back_populates="images"
    )


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    email: Mapped[str] = mapped_column(
        String(255),
        unique=True
    )

    password_hash: Mapped[str] = mapped_column(
        String(255)
    )

    is_admin: Mapped[bool] = mapped_column(
        Boolean,
        default=False
    )


class Cart(Base):
    __tablename__ = "carts"

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        unique=True
    )

    user = relationship("User")

    items = relationship(
        "CartItem",
        back_populates="cart",
        cascade="all, delete-orphan"
    )


class CartItem(Base):
    __tablename__ = "cart_items"

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    cart_id: Mapped[int] = mapped_column(
        ForeignKey("carts.id")
    )

    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id")
    )

    quantity: Mapped[int] = mapped_column(
        Integer,
        default=1
    )

    cart = relationship(
        "Cart",
        back_populates="items"
    )

    product = relationship("Product")


class Favorite(Base):
    __tablename__ = "favorites"

    id: Mapped[int] = mapped_column(
        primary_key=True
    )


    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id")
    )

    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id")
    )

    user = relationship(User)

    product = relationship(Product)

    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "product_id",
            name="uq_user_favorite_product"
        ),
    )



class Order(Base):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    customer_name: Mapped[str] = mapped_column(
        String(150)
    )

    customer_email: Mapped[str] = mapped_column(
        String(255)
    )

    customer_phone: Mapped[str] = mapped_column(
        String(30)
    )

    delivery_method: Mapped[str] = mapped_column(
        String(20)
    )

    delivery_address: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    comment: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    total_price: Mapped[Decimal] = mapped_column(
        Numeric(10, 2)
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default="pending"
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc)
    )

    items = relationship(
        "OrderItem",
        back_populates="order",
        cascade="all, delete-orphan"
    )

    payments = relationship(
        "Payment",
        back_populates="order",
        cascade="all, delete-orphan"
    )


class OrderItem(Base):
    __tablename__ = "order_items"

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    order_id: Mapped[int] = mapped_column(
        ForeignKey("orders.id")
    )

    product_id: Mapped[int | None] = mapped_column(
        ForeignKey("products.id"),
        nullable=True
    )

    product_name: Mapped[str] = mapped_column(
        String(150)
    )

    quantity: Mapped[int] = mapped_column(
        Integer
    )

    price: Mapped[Decimal] = mapped_column(
        Numeric(10, 2)
    )

    order = relationship(
        "Order",
        back_populates="items"
    )


class Payment(Base):
    __tablename__ = "payments"

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    order_id: Mapped[int] = mapped_column(
        ForeignKey("orders.id")
    )

    provider: Mapped[str] = mapped_column(
        String(50),
        default="mock"
    )

    payment_url: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True
    )

    provider_payment_id: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        unique=True
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default="pending"
    )

    order = relationship(
        "Order",
        back_populates="payments"
    )