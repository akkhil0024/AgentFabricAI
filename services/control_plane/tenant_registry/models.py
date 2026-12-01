
from datetime import datetime

from sqlalchemy import (
    String,
    Boolean,
    Integer,
    BigInteger,
    DateTime,
    CheckConstraint,
    func
)

from sqlalchemy.orm import (
    Mapped,
    mapped_column
)

from shared.database import Base


class Tenant(Base):

    __tablename__ = "tenants"

    tenant_id: Mapped[str] = mapped_column(
        String(100),
        primary_key=True
    )

    name: Mapped[str] = mapped_column(
        String(200),
        nullable=False
    )

    enabled: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )

    max_concurrent_runs: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    daily_token_limit: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False
    )

    max_agent_steps: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    max_tool_calls: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    max_context_tokens: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    daily_budget_cents: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False
    )

    require_human_approval: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    __table_args__ = (

        CheckConstraint(
            "max_concurrent_runs > 0",
            name="ck_tenant_concurrent_runs"
        ),

        CheckConstraint(
            "daily_token_limit > 0",
            name="ck_tenant_daily_tokens"
        ),

        CheckConstraint(
            "max_agent_steps > 0",
            name="ck_tenant_agent_steps"
        ),

        CheckConstraint(
            "max_tool_calls >= 0",
            name="ck_tenant_tool_calls"
        ),

        CheckConstraint(
            "max_context_tokens > 0",
            name="ck_tenant_context_tokens"
        ),

        CheckConstraint(
            "daily_budget_cents >= 0",
            name="ck_tenant_budget"
        )
    )
