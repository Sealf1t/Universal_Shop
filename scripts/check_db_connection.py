import asyncio
import os

import asyncpg


async def main():
    conn = await asyncpg.connect(
        host=os.environ["DB_HOST"],
        port=int(os.getenv("DB_PORT", "5432")),
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        database=os.environ["DB_NAME"],
    )

    try:
        print(await conn.fetchval("SELECT version()"))
    finally:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(main())