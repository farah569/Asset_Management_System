#Async SQLAlchemy engine + session factory for PostgreSQL

import os
from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from models import Base

# Configuration

DATABASE_URL: str = os.environ.get(
    "DATABASE_URL",
    "postgresql+asyncpg://postgres:postgres@localhost:5432/assets_db",
)
# Engine & session factory

engine = create_async_engine(
    DATABASE_URL,
    echo=False,          # Set True to log all SQL statements 
    pool_pre_ping=True,  
    pool_size=10,
    max_overflow=20,
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,  # Keeps ORM objects usable after commit
    autoflush=False,
    autocommit=False,
)

# Helpers

async def init_db() -> None:
    """Create all tables that don't exist yet (idempotent)."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def get_db() -> AsyncGenerator[AsyncSession, None]:

    #FastAPI dependency that yields an AsyncSession and guarantees cleanup.

    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()