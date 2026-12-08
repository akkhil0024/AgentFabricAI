
from datetime import datetime
from enum import Enum
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field
)


class AuditEventType(str, Enum):

    AGENT_REGISTERED = "AGENT_REGISTERED"

    AGENT_DEACTIVATED = "AGENT_DEACTIVATED"

    TENANT_CREATED = "TENANT_CREATED"

    TENANT_UPDATED = "TENANT_UPDATED"

    TOOL_REGISTERED = "TOOL_REGISTERED"

    TOOL_APPROVED = "TOOL_APPROVED"

    TOOL_REVOKED = "TOOL_REVOKED"

    MODEL_REGISTERED = "MODEL_REGISTERED"

    MODEL_APPROVED = "MODEL_APPROVED"

    MODEL_REVOKED = "MODEL_REVOKED"

    POLICY_CREATED = "POLICY_CREATED"

    POLICY_UPDATED = "POLICY_UPDATED"

    POLICY_DEACTIVATED = "POLICY_DEACTIVATED"

    CONFIG_INITIALIZED = "CONFIG_INITIALIZED"

    CONFIG_CREATED = "CONFIG_CREATED"

    CONFIG_APPROVED = "CONFIG_APPROVED"

    CONFIG_PUBLISHED = "CONFIG_PUBLISHED"

    CONFIG_RESTORED = "CONFIG_RESTORED"


class AuditCreate(BaseModel):

    model_config = ConfigDict(extra="forbid")

    event_type: AuditEventType

    actor_id: str = Field(
        min_length=1,
        max_length=200
    )

    tenant_id: str | None = Field(
        default=None,
        max_length=100
    )

    resource_type: str = Field(
        min_length=1,
        max_length=50
    )

    resource_id: str = Field(
        min_length=1,
        max_length=250
    )

    correlation_id: str = Field(
        min_length=1,
        max_length=36
    )

    previous_revision: int | None = Field(
        default=None,
        ge=0
    )

    new_revision: int | None = Field(
        default=None,
        ge=0
    )

    previous_state: dict | None = None

    new_state: dict | None = None

    change_reason: str | None = Field(
        default=None,
        max_length=500
    )

    outcome: Literal[
        "SUCCESS",
        "FAILURE",
        "DENIED"
    ] = "SUCCESS"


class AuditResponse(AuditCreate):

    model_config = ConfigDict(
        from_attributes=True
    )

    event_id: str

    created_at: datetime
