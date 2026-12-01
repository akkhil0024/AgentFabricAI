from sqlalchemy import create_engine

from sqlalchemy.orm import(
    DeclarativeBase,
    sessionmaker
)

from shared.config import get_settings

settings = get_settings()

if settings.database_url is None:
    raise RuntimeError(
        "DATABASE_URL is not configured"
    )

engine = create_engine(
    settings.database_url.get_secret_value(),
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=10,
    pool_timeout=30,
    pool_recycle=1800
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False
)

class Base(DeclarativeBase):
    pass

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()    