from sqlalchemy import (
    Column, Integer, String, DateTime,
    Boolean, UniqueConstraint, Index, text
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql import func

from shared.database import Base


class ConfigVersion(Base):
    __tablename__ = "config_versions"

    id = Column(Integer, primary_key=True)

    tenant_id = Column(String(100), nullable=False)
    config_key = Column(String(100), nullable=False)

    version = Column(Integer, nullable=False)
    payload = Column(JSONB, nullable=False)

    status = Column(
        String(20), nullable=False, default="draft"
    )

    is_active = Column(
        Boolean, nullable=False, default=False
    )

    created_by = Column(String(100), nullable=False)
    approved_by = Column(String(100), nullable=True)

    restored_from = Column(Integer, nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "config_key", "version",
            name="uq_config_version"
        ),
        Index(
            "uq_active_config",
            "tenant_id",
            "config_key",
            unique=True,
            postgresql_where=text("is_active = true")
        ),
    )