from app.routers.admin import router as admin_router
from fastapi import FastAPI

from app.config import settings
from app.routers.auth import router as auth_router
from app.routers import products

from app.routers.pages import router as pages_router
from app.routers.categories import router as categories_router
from app.routers.cart import router as cart_router

from app.routers.orders import router as orders_router
from app.routers.payments import router as payments_router

from app.routers.favorites import router as favorites_router


app = FastAPI(
    title=settings.app_name,
    debug=settings.debug,
    version="1.0.0",
)

app.include_router(admin_router)
app.include_router(auth_router)
app.include_router(products.router)
app.include_router(pages_router)
app.include_router(categories_router)
app.include_router(orders_router)
app.include_router(payments_router)
app.include_router(cart_router)
app.include_router(favorites_router)


@app.get("/")
async def home():
    return {
        "message": "Welcome to Universal Shop!",
        "status": "running",
    }


@app.get("/health")
async def health():
    return {
        "status": "ok",
    }
