
from datetime import datetime

from sqlalchemy import (
    String,
    Boolean,
    Integer,
    JSON,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    UniqueConstraint,
    CheckConstraint,
    func
)

from sqlalchemy.orm import Mapped, mapped_column

from shared.database import Base


class AgentPolicy(Base):

    __tablename__ = "agent_policies"

    policy_id: Mapped[str] = mapped_column(
        String(100),
        primary_key=True
    )

    tenant_id: Mapped[str] = mapped_column(
        ForeignKey("tenants.tenant_id"),
        nullable=False
    )

    agent_id: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    agent_version: Mapped[str] = mapped_column(
        String(30),
        nullable=False
    )

    allowed_tools: Mapped[list[str]] = mapped_column(
        JSON,
        default=list,
        nullable=False
    )

    allowed_models: Mapped[list[str]] = mapped_column(
        JSON,
        default=list,
        nullable=False
    )

    approval_required_tools: Mapped[list[str]] = mapped_column(
        JSON,
        default=list,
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

    max_output_tokens: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    enabled: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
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

        ForeignKeyConstraint(
            ["agent_id", "agent_version"],
            ["agents.agent_id", "agents.version"],
            name="fk_policy_agent_version"
        ),

        UniqueConstraint(
            "tenant_id",
            "agent_id",
            "agent_version",
            name="uq_tenant_agent_policy"
        ),

        CheckConstraint(
            "max_agent_steps > 0",
            name="ck_policy_steps"
        ),

        CheckConstraint(
            "max_tool_calls >= 0",
            name="ck_policy_tool_calls"
        ),

        CheckConstraint(
            "max_context_tokens > 0",
            name="ck_policy_context"
        ),

        CheckConstraint(
            "max_output_tokens > 0 AND "
            "max_output_tokens <= max_context_tokens",
            name="ck_policy_output"
        )
    )
