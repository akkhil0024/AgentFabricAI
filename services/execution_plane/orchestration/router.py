import os
from uuid import uuid4

from fastapi import APIRouter, HTTPException

from shared.config import get_settings

from .schemas import AgentRequest, AgentResponse
from .workflow import run_workflow


router = APIRouter(
    prefix="/runtime/agents",
    tags=["Agent Orchestration"]
)


@router.post("/run", response_model=AgentResponse)
async def run_agent(request: AgentRequest):

    settings = get_settings()

    # Development-only tenant resolution
    if settings.environment != "development":
        raise HTTPException(
            status_code=503,
            detail="Authentication integration required"
        )

    tenant_id = os.getenv("DEV_TENANT_ID")

    if not tenant_id:
        raise HTTPException(
            status_code=503,
            detail="Development tenant not configured"
        )

    request_id = str(uuid4())

    return await run_workflow(
        tenant_id=tenant_id,
        request_id=request_id,
        message=request.message
    )