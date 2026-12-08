
from datetime import datetime
from uuid import uuid4

from sqlalchemy import (
    String,
    Integer,
    DateTime,
    Index,
    CheckConstraint,
    func
)

from sqlalchemy.dialects.postgresql import JSONB

from sqlalchemy.orm import Mapped, mapped_column

from shared.database import Base


class AuditEvent(Base):

    __tablename__ = "audit_events"

    event_id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid4())
    )

    event_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    actor_id: Mapped[str] = mapped_column(
        String(200),
        nullable=False
    )

    tenant_id: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    resource_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    resource_id: Mapped[str] = mapped_column(
        String(250),
        nullable=False
    )

    correlation_id: Mapped[str] = mapped_column(
        String(36),
        nullable=False
    )

    previous_revision: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True
    )

    new_revision: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True
    )

    previous_state: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True
    )

    new_state: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True
    )

    change_reason: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True
    )

    outcome: Mapped[str] = mapped_column(
        String(20),
        default="SUCCESS",
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    __table_args__ = (

        CheckConstraint(
            "outcome IN ('SUCCESS', 'FAILURE', 'DENIED')",
            name="ck_audit_outcome"
        ),

        Index(
            "ix_audit_resource",
            "resource_type",
            "resource_id",
            "created_at"
        ),

        Index(
            "ix_audit_tenant",
            "tenant_id",
            "created_at"
        ),

        Index(
            "ix_audit_correlation",
            "correlation_id"
        ),

        Index(
            "ix_audit_actor",
            "actor_id",
            "created_at"
        ),
    )
