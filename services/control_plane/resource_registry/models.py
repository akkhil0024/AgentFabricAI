
from datetime import datetime

from sqlalchemy import (
    String,
    Text,
    Boolean,
    Integer,
    JSON,
    DateTime,
    CheckConstraint,
    func
)

from sqlalchemy.orm import Mapped, mapped_column

from shared.database import Base


class Tool(Base):

    __tablename__ = "tools"

    tool_id: Mapped[str] = mapped_column(
        String(100), primary_key=True
    )

    name: Mapped[str] = mapped_column(
        String(200), nullable=False
    )

    description: Mapped[str] = mapped_column(
        Text, nullable=False
    )

    protocol: Mapped[str] = mapped_column(
        String(20), nullable=False
    )

    endpoint: Mapped[str] = mapped_column(
        String(500), nullable=False
    )

    risk_level: Mapped[str] = mapped_column(
        String(20), nullable=False
    )

    input_schema: Mapped[dict] = mapped_column(
        JSON, default=dict, nullable=False
    )

    credential_ref: Mapped[str | None] = mapped_column(
        String(300), nullable=True
    )

    approved: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )

    enabled: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            "protocol IN ('MCP', 'REST')",
            name="ck_tool_protocol"
        ),
        CheckConstraint(
            "risk_level IN ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL')",
            name="ck_tool_risk"
        ),
    )


class ModelDeployment(Base):

    __tablename__ = "model_deployments"

    model_id: Mapped[str] = mapped_column(
        String(100), primary_key=True
    )

    provider: Mapped[str] = mapped_column(
        String(50), nullable=False
    )

    model_name: Mapped[str] = mapped_column(
        String(200), nullable=False
    )

    deployment_name: Mapped[str] = mapped_column(
        String(200), nullable=False
    )

    endpoint: Mapped[str] = mapped_column(
        String(500), nullable=False
    )

    credential_ref: Mapped[str | None] = mapped_column(
        String(300), nullable=True
    )

    max_context_tokens: Mapped[int] = mapped_column(
        Integer, nullable=False
    )

    max_output_tokens: Mapped[int] = mapped_column(
        Integer, nullable=False
    )

    supports_tool_calling: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )

    approved: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )

    enabled: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            "max_context_tokens > 0",
            name="ck_model_context"
        ),
        CheckConstraint(
            "max_output_tokens > 0 AND "
            "max_output_tokens <= max_context_tokens",
            name="ck_model_output"
        ),
        CheckConstraint(
            "provider IN ('azure_openai', 'openrouter', 'foundry')",
            name="ck_model_provider"
        ),
    )
