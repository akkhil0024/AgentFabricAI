from datetime import datetime
from sqlalchemy import String, DateTime, JSON, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column
from shared.database import Base

class Approval(Base):
    __tablename__ = "workflow_approvals"
    workflow_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    tenant_id: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    requested_by: Mapped[str] = mapped_column(String(100), nullable=False)
    approved_by: Mapped[str | None] = mapped_column(String(100))
    state: Mapped[str] = mapped_column(String(32), nullable=False)
    arguments: Mapped[dict] = mapped_column(JSON, nullable=False)
    arguments_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    identity: Mapped[dict] = mapped_column(JSON, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    result: Mapped[dict | None] = mapped_column(JSON)
    __table_args__ = (CheckConstraint(
        "state IN ('WAITING_FOR_APPROVAL','COMPLETED','REJECTED','EXPIRED','FAILED')",
        name="ck_approval_state"),)
