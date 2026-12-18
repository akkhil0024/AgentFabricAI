from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class AgentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: str = Field(min_length=1, max_length=4000)


class RoutingDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")

    target_agent: Literal[
        "knowledge",
        "analytics",
        "compliance",
        "clarification"
    ]

    reason: str = Field(max_length=500)


class AgentResponse(BaseModel):
    request_id: str
    delegated_agent: str | None = None
    status: Literal["completed", "clarification"]
    response: str
    execution_steps: int