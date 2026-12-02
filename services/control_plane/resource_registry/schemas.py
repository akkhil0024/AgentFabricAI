
from datetime import datetime
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    HttpUrl,
    field_validator,
    model_validator
)


class ResourceBase(BaseModel):

    model_config = ConfigDict(
        extra="forbid"
    )

    endpoint: HttpUrl

    credential_ref: str | None = Field(
        default=None,
        pattern=r"^(keyvault|env)://[A-Za-z0-9_./-]+$",
        max_length=300
    )

    enabled: bool = True

    @field_validator("endpoint")
    @classmethod
    def validate_endpoint(cls, value):

        if value.username or value.password or value.query or value.fragment:

            raise ValueError(
                "Endpoint must not contain credentials, "
                "query parameters or fragments"
            )

        return value


class ToolCreate(ResourceBase):

    tool_id: str = Field(
        min_length=1,
        max_length=100,
        pattern=r"^[a-z0-9][a-z0-9_-]*$"
    )

    name: str = Field(
        min_length=1, max_length=200
    )

    description: str = Field(
        min_length=1, max_length=5000
    )

    protocol: Literal["MCP", "REST"]

    risk_level: Literal[
        "LOW", "MEDIUM", "HIGH", "CRITICAL"
    ]

    input_schema: dict = Field(
        default_factory=dict
    )


class ModelCreate(ResourceBase):

    model_id: str = Field(
        min_length=1,
        max_length=100,
        pattern=r"^[a-z0-9][a-z0-9_-]*$"
    )

    provider: Literal[
        "azure_openai",
        "openrouter",
        "foundry"
    ]

    model_name: str = Field(
        min_length=1, max_length=200
    )

    deployment_name: str = Field(
        min_length=1, max_length=200
    )

    max_context_tokens: int = Field(
        gt=0, le=10**7
    )

    max_output_tokens: int = Field(
        gt=0, le=10**7
    )

    supports_tool_calling: bool = False

    @model_validator(mode="after")
    def validate_token_limits(self):

        if self.max_output_tokens > self.max_context_tokens:

            raise ValueError(
                "Output tokens cannot exceed context tokens"
            )

        return self


class ToolResponse(ToolCreate):

    model_config = ConfigDict(
        from_attributes=True
    )

    approved: bool

    created_at: datetime


class ModelResponse(ModelCreate):

    model_config = ConfigDict(
        from_attributes=True
    )

    approved: bool

    created_at: datetime


class ApprovalUpdate(BaseModel):

    model_config = ConfigDict(
        extra="forbid"
    )

    approved: bool


class AvailabilityUpdate(BaseModel):

    model_config = ConfigDict(
        extra="forbid"
    )

    enabled: bool
