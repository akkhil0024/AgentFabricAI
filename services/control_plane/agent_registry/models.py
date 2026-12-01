from datetime import datetime

from sqlalchemy import(
    String,
    Boolean,
    JSON,
    Text,
    DateTime,
    func
)

from sqlalchemy.orm import(
    Mapped,
    mapped_column
)

from shared.database import Base

class Agent(Base):
    __tablename__ = "agents"
    agent_id : Mapped[str] = mapped_column(
        String(100),
        primary_key=True
    )

    version: Mapped[str] = mapped_column(
        String(30),
        primary_key=True
    )

    name: Mapped[str] = mapped_column(
        String(200),
        nullable=False
    )

    description: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    capabilities: Mapped[list[str]] = mapped_column(
        JSON,
        nullable=False,
        default=list
    )

    allowed_tools: Mapped[list[str]] = mapped_column(
        JSON,
        nullable=False,
        default=list
    )

    system_prompt: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    model_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    deactivated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )