import asyncio
from shared.security.identity import require_identity, execution_context
from shared.security.audit import audit

from .supervisor import classify_request
from .gateway_adapter import invoke_agent
from .schemas import AgentResponse


SPECIALISTS = {
    "knowledge": ("knowledge-agent", "1.0.0"),
    "analytics": ("analytics-agent", "1.0.0"),
    "compliance": ("compliance-agent", "1.0.0")
}


async def run_workflow(
    tenant_id: str,
    request_id: str,
    message: str
) -> AgentResponse:

    identity = require_identity(tenant_id, "supervisor", "1.0.0")
    decision = await asyncio.to_thread(
        classify_request,
        tenant_id,
        message
    )

    target = SPECIALISTS.get(decision.target_agent)

    if target is None:
        return AgentResponse(
            request_id=request_id,
            status="clarification",
            response="Please clarify your request.",
            execution_steps=1
        )

    agent_id, version = target

    child = identity.delegate(agent_id, version)
    with execution_context(child):
        audit("AGENT_DELEGATED", resource_id=agent_id, decision="ALLOW")
        response = await asyncio.to_thread(
            invoke_agent, tenant_id=tenant_id, agent_id=agent_id,
            version=version, message=message
        )

    return AgentResponse(
        request_id=request_id,
        delegated_agent=agent_id,
        status="completed",
        response=response,
        execution_steps=2
    )