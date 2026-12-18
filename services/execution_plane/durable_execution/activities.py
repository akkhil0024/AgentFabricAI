import asyncio
from fastapi import HTTPException
from temporalio import activity
from temporalio.exceptions import ApplicationError
from shared.security.authentication import refresh_principal
from shared.security.identity import Principal, ExecutionIdentity, execution_context
from services.execution_plane.orchestration.supervisor import classify_request
from services.execution_plane.orchestration.plan_validator import validate_plan
from shared.config import get_settings
from services.execution_plane.resilience.retry import activity_retryable
from services.execution_plane.orchestration.workflow import SPECIALISTS
from services.execution_plane.orchestration.gateway_adapter import invoke_agent

def identity(request):
    data = dict(request["grant"])
    data["agents"] = frozenset(data["agents"])
    data["scopes"] = frozenset(data["scopes"])
    principal = refresh_principal(Principal(**data))
    return ExecutionIdentity(principal, "supervisor", "1.0.0", request["workflow_id"])

def classify(request):
    with execution_context(identity(request)) as _:
        result = classify_request(request["grant"]["tenant_id"], request["message"])
    return result.model_dump(mode="json")

def specialist(request):
    root = identity(request)
    target = SPECIALISTS.get(request["routing"]["target_agent"])
    if target is None:
        raise HTTPException(400, "Invalid routing")
    agent, version = target
    try:
        validate_plan([{"id": "supervisor", "agent": "supervisor"},
                       {"id": "specialist", "agent": agent, "depends_on": ["supervisor"]}],
                      max_steps=get_settings().max_agent_steps,
                      allowed_agents=set(root.principal.agents))
    except ValueError:
        raise HTTPException(403, "Invalid execution plan") from None
    with execution_context(root.delegate(agent, version)):
        result = invoke_agent(root.principal.tenant_id, agent, version, request["message"])
    return {"request_id": request["workflow_id"], "delegated_agent": agent,
            "status": "completed", "response": result, "execution_steps": 2}

async def execute(fn, request):
    try:
        return await asyncio.to_thread(fn, request)
    except HTTPException as exc:
        raise ApplicationError("Activity rejected or unavailable", type="ActivityRejected",
                               non_retryable=not activity_retryable(exc.status_code, exc.detail)) from None

@activity.defn(name="agentfabric_classify")
async def classify_activity(request: dict) -> dict:
    return await execute(classify, request)

@activity.defn(name="agentfabric_specialist")
async def specialist_activity(request: dict) -> dict:
    return await execute(specialist, request)

@activity.defn(name="agentfabric_release")
async def release_activity(request: dict) -> None:
    from services.execution_plane.admission_control.service import release
    await release(request["grant"]["tenant_id"], request["workflow_id"])
