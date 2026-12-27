
import secrets
from hmac import compare_digest

from fastapi import (
    APIRouter,
    Depends,
    Header,
    HTTPException,
    Request,
    Response,
    status,
)
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database.connection import get_db
from app.database.models import User
from app.schemas.auth import UserLogin, UserRegister, UserResponse
from app.services.auth import (
    create_access_token,
    hash_password,
    verify_password,
)
from app.services.dependencies import get_current_user


router = APIRouter(prefix="/auth", tags=["Authentication"])

COOKIE_MAX_AGE = 30 * 60


def set_auth_cookie(response: Response, user_id: int) -> None:
    response.set_cookie(
        key="access_token",
        value=create_access_token(user_id),
        max_age=COOKIE_MAX_AGE,
        httponly=True,
        secure=not settings.debug,
        samesite="lax",
        path="/",
    )


def verify_csrf(
    request: Request,
    header_token: str | None = None,
) -> None:
    cookie_token = request.cookies.get("csrf_token")

    if (
        not cookie_token
        or not header_token
        or not compare_digest(cookie_token, header_token)
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="CSRF validation failed",
        )


@router.get("/csrf")
async def get_csrf_token(response: Response):
    token = secrets.token_urlsafe(32)

    response.set_cookie(
        key="csrf_token",
        value=token,
        max_age=COOKIE_MAX_AGE,
        httponly=False,
        secure=not settings.debug,
        samesite="lax",
        path="/",
    )

    return {"csrf_token": token}


@router.post("/register", response_model=UserResponse)
async def register(
    data: UserRegister,
    request: Request,
    response: Response,
    csrf_token: str | None = Header(default=None, alias="X-CSRF-Token"),
    db: AsyncSession = Depends(get_db),
):
    verify_csrf(request, csrf_token)

    email = str(data.email).lower()

    result = await db.execute(
        select(User).where(User.email == email)
    )

    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This email is already registered",
        )

    user = User(
        email=email,
        password_hash=hash_password(data.password),
        is_admin=False,
    )

    db.add(user)

    try:
        await db.commit()
        await db.refresh(user)
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This email is already registered",
        )

    set_auth_cookie(response, user.id)

    return UserResponse(
        id=user.id,
        email=user.email,
        is_admin=user.is_admin,
    )


@router.post("/login", response_model=UserResponse)
async def login(
    data: UserLogin,
    request: Request,
    response: Response,
    csrf_token: str | None = Header(default=None, alias="X-CSRF-Token"),
    db: AsyncSession = Depends(get_db),
):
    verify_csrf(request, csrf_token)

    email = str(data.email).lower()

    result = await db.execute(
        select(User).where(User.email == email)
    )
    user = result.scalar_one_or_none()

    if user is None or not verify_password(
        data.password,
        user.password_hash,
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
        )

    set_auth_cookie(response, user.id)

    return UserResponse(
        id=user.id,
        email=user.email,
        is_admin=user.is_admin,
    )


@router.post("/logout")
async def logout(
    request: Request,
    response: Response,
    csrf_token: str | None = Header(default=None, alias="X-CSRF-Token"),
):
    verify_csrf(request, csrf_token)

    response.delete_cookie(
        key="access_token",
        path="/",
        httponly=True,
        secure=not settings.debug,
        samesite="lax",
    )

    response.delete_cookie(
        key="csrf_token",
        path="/",
        secure=not settings.debug,
        samesite="lax",
    )

    return {"message": "Logged out"}


@router.get("/me", response_model=UserResponse)
async def get_me(
    user: User = Depends(get_current_user),
):
    return UserResponse(
        id=user.id,
        email=user.email,
        is_admin=user.is_admin,
    )
