from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from services.control_plane.policy_registry.schemas import (
    Identifier
)


class ChatMessage(BaseModel):

    model_config = ConfigDict(extra="forbid")

    role: Literal["system", "user", "assistant"]
    content: str = Field(min_length=1)


class ModelRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    tenant_id: Identifier
    agent_id: Identifier

    agent_version: str = Field(
        max_length=30,
        pattern=r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$"
    )

    model_id: Identifier

    messages: list[ChatMessage] = Field(
        min_length=1,
        max_length=100
    )

    max_tokens: int = Field(
        default=512,
        gt=0
    )


class ModelResponse(BaseModel):

    model_id: str
    provider: str
    policy_id: str

    content: str

    input_tokens: int | None = None
    output_tokens: int | None = None
    total_tokens: int | None = None

    latency_ms: float