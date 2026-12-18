from fastapi import HTTPException

from shared.database import SessionLocal

from services.control_plane.agent_registry.models import Agent

from services.execution_plane.model_gateway.service import (
    ModelGatewayService
)

from services.execution_plane.model_gateway.schemas import (
    ModelRequest,
    ChatMessage
)


def invoke_agent(
    tenant_id: str,
    agent_id: str,
    version: str,
    message: str,
    max_tokens: int = 256
) -> str:

    with SessionLocal() as db:

        # Retrieve registered agent
        agent = db.get(
            Agent,
            (agent_id, version)
        )

        if not agent or not agent.active:
            raise HTTPException(
                status_code=403,
                detail="Agent unavailable"
            )

        # Reuse existing governed model gateway
        result = ModelGatewayService(db).generate(
            ModelRequest(
                tenant_id=tenant_id,
                agent_id=agent_id,
                agent_version=version,
                model_id=agent.model_name,
                messages=[
                    ChatMessage(
                        role="system",
                        content=agent.system_prompt
                    ),
                    ChatMessage(
                        role="user",
                        content=message
                    )
                ],
                max_tokens=max_tokens
            )
        )

        return result.content