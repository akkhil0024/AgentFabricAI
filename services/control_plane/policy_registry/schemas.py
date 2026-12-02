
from datetime import datetime
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator
)


Identifier = Annotated[
    str,
    Field(
        min_length=1,
        max_length=100,
        pattern=r"^[a-z0-9][a-z0-9_-]*$"
    )
]


class PolicyLimits(BaseModel):

    model_config = ConfigDict(extra="forbid")

    max_agent_steps: int = Field(
        default=10, gt=0, le=1000
    )

    max_tool_calls: int = Field(
        default=5, ge=0, le=1000
    )

    max_context_tokens: int = Field(
        default=8192, gt=0, le=10**7
    )

    max_output_tokens: int = Field(
        default=2048, gt=0, le=10**7
    )

    @model_validator(mode="after")
    def validate_limits(self):

        if self.max_output_tokens > self.max_context_tokens:

            raise ValueError(
                "Output limit exceeds context limit"
            )

        return self


class PolicyCreate(BaseModel):

    model_config = ConfigDict(extra="forbid")

    policy_id: Identifier

    tenant_id: Identifier

    agent_id: Identifier

    agent_version: str = Field(
        max_length=30,
        pattern=r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$"
    )

    allowed_tools: list[Identifier] = Field(
        default_factory=list,
        max_length=50
    )

    allowed_models: list[Identifier] = Field(
        min_length=1,
        max_length=20
    )

    approval_required_tools: list[Identifier] = Field(
        default_factory=list,
        max_length=50
    )

    limits: PolicyLimits = Field(
        default_factory=PolicyLimits
    )

    enabled: bool = True

    @model_validator(mode="after")
    def validate_policy(self):

        if not set(self.approval_required_tools).issubset(
            self.allowed_tools
        ):

            raise ValueError(
                "Approval tools must be in allowed_tools"
            )

        for values in [
            self.allowed_tools,
            self.allowed_models,
            self.approval_required_tools
        ]:

            if len(values) != len(set(values)):

                raise ValueError(
                    "Duplicate resource identifiers"
                )

        return self


class PolicyResponse(BaseModel):

    model_config = ConfigDict(
        from_attributes=True
    )

    policy_id: str

    tenant_id: str

    agent_id: str

    agent_version: str

    allowed_tools: list[str]

    allowed_models: list[str]

    approval_required_tools: list[str]

    max_agent_steps: int

    max_tool_calls: int

    max_context_tokens: int

    max_output_tokens: int

    enabled: bool

    created_at: datetime

    updated_at: datetime


class PolicyDecisionRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    tenant_id: Identifier

    agent_id: Identifier

    agent_version: str

    resource_type: Literal["tool", "model"]

    resource_id: Identifier


class PolicyDecisionResponse(BaseModel):

    decision: Literal[
        "ALLOW",
        "DENY",
        "HUMAN_APPROVAL"
    ]

    reason: str

    policy_id: str | None = None
