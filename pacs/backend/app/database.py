from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import declarative_base

from app.config import settings

Base = declarative_base()

# Initialize the async engine
engine = create_async_engine(settings.DATABASE_URL, echo=True)

# Create a sessionmaker
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

async def get_db():
    async with async_session() as session:
        yield session
