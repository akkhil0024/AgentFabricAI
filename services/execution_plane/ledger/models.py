from datetime import datetime, timezone
from sqlalchemy import String, JSON, DateTime, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column
from shared.database import Base

def now():
    return datetime.now(timezone.utc)

class ExecutionOperation(Base):
    __tablename__ = "execution_operations"
    tenant_id: Mapped[str] = mapped_column(String(100), primary_key=True)
    operation_id: Mapped[str] = mapped_column(String(150), primary_key=True)
    workflow_id: Mapped[str] = mapped_column(String(36), nullable=False)
    tool_id: Mapped[str] = mapped_column(String(100), nullable=False)
    arguments_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="INTENT", nullable=False)
    result: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    __table_args__ = (CheckConstraint("status IN ('INTENT','SUCCEEDED','FAILED','UNKNOWN')"),)
