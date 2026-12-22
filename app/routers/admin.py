
from fastapi import APIRouter, Depends

from app.database.models import User
from app.services.dependencies import get_current_admin


router = APIRouter(
    prefix="/admin",
    tags=["Administration"],
)


@router.get("/me")
async def admin_profile(
    admin: User = Depends(get_current_admin),
):
    return {
        "message": "Administrator access granted",
        "id": admin.id,
        "email": admin.email,
    }
