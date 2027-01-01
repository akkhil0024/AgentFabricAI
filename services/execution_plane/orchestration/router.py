from uuid import uuid4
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
    with execution_context(identity):
        return await run_workflow(principal.tenant_id, request_id,
                                  validate_input(request.message))


from .brand_workflow import BrandRequest, run_brand_workflow

@router.post("/brand/run", response_model=AgentResponse)
async def run_brand(request: BrandRequest, principal=Depends(authenticate)):
    principal.require("AgentFabric.Execute")
    request_id = str(uuid4())
    identity = ExecutionIdentity(principal, "brand-supervisor", "1.0.0", request_id)
    with execution_context(identity):
        return await run_brand_workflow(principal.tenant_id, request_id, request)
