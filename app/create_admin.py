
import asyncio
import sys

from sqlalchemy import select

from app.database.connection import AsyncSessionLocal
from app.database.models import User


async def create_admin(email: str):
    email = email.strip().lower()

    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(User).where(User.email == email)
        )

        user = result.scalar_one_or_none()

        if user is None:
            print(f"User not found: {email}")
            return

        if user.is_admin:
            print(f"{email} is already an administrator.")
            return

        confirmation = input(
            f"Grant administrator access to {email}? Type YES: "
        )

        if confirmation != "YES":
            print("Operation cancelled.")
            return

        user.is_admin = True

        await db.commit()

        print(f"Administrator access granted to {email}.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(
            "Usage: python -m app.create_admin user@example.com"
        )
        sys.exit(1)

    asyncio.run(create_admin(sys.argv[1]))
