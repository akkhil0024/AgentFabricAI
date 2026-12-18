from enum import Enum
from datetime import datetime

from pydantic import BaseModel, Field, ConfigDict


class WorkflowStatus(str, Enum):

    SUBMITTED = "SUBMITTED"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class WorkflowRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    message: str = Field(
        min_length=1,
        max_length=4000
    )


class WorkflowSubmission(BaseModel):

    workflow_id: str
    status: WorkflowStatus
    status_url: str


class WorkflowRecord(BaseModel):

    workflow_id: str
    tenant_id: str
    owner_id: str | None = None
    status: WorkflowStatus

    created_at: datetime
    updated_at: datetime

    result: dict | None = None
    error: str | None = None