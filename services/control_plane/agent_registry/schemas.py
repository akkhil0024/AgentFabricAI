from datetime import datetime

from pydantic import (
    BaseModel,
    ConfigDict,
    Field
)

class AgentCreate(BaseModel):
    model_config = ConfigDict(
        extra="forbid"
    )

    agent_id: str = Field(
        min_length=1,
        max_length=100,
        pattern=r"^[a-z0-9][a-z0-9_-]*$"
    )

    version: str = Field(
        max_length=30,
        pattern=r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$"
    )

    name: str = Field(
        min_length=1,
        max_length=200
    )

    description: str = Field(
        min_length=1,
        max_length=5000
    )

    capabilities: list[str] = Field(
        default_factory=list,
        max_length=50
    )

    allowed_tools: list[str] = Field( 
        default_factory=list,
        max_length=50
    )

    system_prompt: str = Field(
        min_length=1,
        max_length=20000
    )

    model_name: str = Field(
        min_length=1,
        max_length=100
    )


class AgentResponse(AgentCreate):

    model_config = ConfigDict(
        from_attributes=True
    )

    active: bool

    created_at: datetime

    deactivated_at: datetime | None = None