import asyncio
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import declarative_base
from sqlalchemy.pool import NullPool
import logging

from app.core.config import settings

logger = logging.getLogger(__name__)

# Create async engine
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    future=True,
    pool_pre_ping=True,  # Verify connections before using
    # For SQLite, use NullPool
    # poolclass=NullPool if "sqlite" in settings.DATABASE_URL else None,
)

# Create async session factory
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)

# Declarative Base
Base = declarative_base()


# Dependency for FastAPI routes
async def get_db() -> AsyncSession:
    """
    Dependency that provides a database session.
    Automatically handles session lifecycle and cleanup.
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


# Create database tables
async def create_database():
    """Create all database tables"""
    try:
        async with engine.begin() as conn:
            # Import all models to ensure they're registered
            from app.models import (
                User, OAuthAccount, Session, Persona, Chat, 
                Message, Reflection, Action, Topic, UploadedFile
            )
            
            logger.info("Creating database tables...")
            await conn.run_sync(Base.metadata.create_all)
            logger.info("✅ Database tables created successfully")
    except Exception as e:
        logger.error(f"❌ Error creating database tables: {e}")
        raise


# Drop all tables (use with caution!)
async def drop_database():
    """Drop all database tables - USE WITH CAUTION!"""
    async with engine.begin() as conn:
        logger.warning("⚠️ Dropping all database tables...")
        await conn.run_sync(Base.metadata.drop_all)
        logger.info("✅ Database tables dropped")


# For manual execution
if __name__ == "__main__":
    asyncio.run(create_database())
