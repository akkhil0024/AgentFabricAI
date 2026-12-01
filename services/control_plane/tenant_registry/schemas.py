
from datetime import datetime

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator
)

from shared.config import get_settings


class TenantCreate(BaseModel):

    model_config = ConfigDict(
        extra="forbid"
    )

    tenant_id: str = Field(
        min_length=1,
        max_length=100,
        pattern=r"^[a-z0-9][a-z0-9_-]*$"
    )

    name: str = Field(
        min_length=1,
        max_length=200
    )

    enabled: bool = True

    max_concurrent_runs: int = Field(
        default_factory=lambda: (
            get_settings().tenant_defaults.max_concurrent_runs
        ),
        gt=0,
        le=10000
    )

    daily_token_limit: int = Field(
        default_factory=lambda: (
            get_settings().tenant_defaults.daily_token_limit
        ),
        gt=0,
        le=10**12
    )

    max_agent_steps: int = Field(
        default_factory=lambda: (
            get_settings().tenant_defaults.max_agent_steps
        ),
        gt=0,
        le=1000
    )

    max_tool_calls: int = Field(
        default_factory=lambda: (
            get_settings().tenant_defaults.max_tool_calls
        ),
        ge=0,
        le=1000
    )

    max_context_tokens: int = Field(
        default_factory=lambda: (
            get_settings().tenant_defaults.max_context_tokens
        ),
        gt=0,
        le=10**7
    )

    daily_budget_cents: int = Field(
        default_factory=lambda: (
            get_settings().tenant_defaults.daily_budget_cents
        ),
        ge=0,
        le=10**9
    )

    require_human_approval: bool = Field(
        default_factory=lambda: (
            get_settings().tenant_defaults.require_human_approval
        )
    )


class TenantUpdate(BaseModel):

    model_config = ConfigDict(
        extra="forbid"
    )

    name: str | None = Field(
        default=None,
        min_length=1,
        max_length=200
    )

    enabled: bool | None = None

    max_concurrent_runs: int | None = Field(
        default=None, gt=0, le=10000
    )

    daily_token_limit: int | None = Field(
        default=None, gt=0, le=10**12
    )

    max_agent_steps: int | None = Field(
        default=None, gt=0, le=1000
    )

    max_tool_calls: int | None = Field(
        default=None, ge=0, le=1000
    )

    max_context_tokens: int | None = Field(
        default=None, gt=0, le=10**7
    )

    daily_budget_cents: int | None = Field(
        default=None, ge=0, le=10**9
    )

    require_human_approval: bool | None = None

    @model_validator(mode="after")
    def validate_update(self):

        changes = self.model_dump(
            exclude_unset=True
        )

        if not changes:
            raise ValueError(
                "At least one field is required"
            )

        if any(
            value is None
            for value in changes.values()
        ):
            raise ValueError(
                "Configuration fields cannot be null"
            )

        return self


class TenantResponse(TenantCreate):

    model_config = ConfigDict(
        from_attributes=True
    )

    created_at: datetime

    updated_at: datetime
