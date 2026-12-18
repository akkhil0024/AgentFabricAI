from uuid import uuid4
import asyncio
from fastapi import HTTPException
from shared.config import get_settings
from services.execution_plane.admission_control.service import acquire, release
from redis.exceptions import RedisError
from fastapi import APIRouter, Depends
from shared.security.authentication import authenticate
from shared.security.identity import ExecutionIdentity, execution_context
from shared.security.guards import validate_input
from .schemas import AgentRequest, AgentResponse
from .workflow import run_workflow

router = APIRouter(prefix="/runtime/agents", tags=["Agent Orchestration"])

@router.post("/run", response_model=AgentResponse)
async def run_agent(request: AgentRequest, principal=Depends(authenticate)):
    principal.require("AgentFabric.Execute")
    request_id = str(uuid4())
    identity = ExecutionIdentity(principal, "supervisor", "1.0.0", request_id)
    await acquire(principal.tenant_id, request_id)
    with execution_context(identity):
        try:
            async with asyncio.timeout(get_settings().max_workflow_seconds):
                result = await run_workflow(principal.tenant_id, request_id,
                                          validate_input(request.message))
            try:
                await release(principal.tenant_id, request_id)
            except RedisError:
                pass
            return result
        except TimeoutError:
            raise HTTPException(504, "Workflow deadline exceeded") from None
