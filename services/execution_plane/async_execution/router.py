from datetime import timedelta
from uuid import UUID, uuid4
from fastapi import APIRouter, HTTPException, Depends, Response
from temporalio.service import RPCError, RPCStatusCode
from temporalio.client import WorkflowExecutionStatus
from shared.config import get_settings
from services.execution_plane.admission_control.service import acquire, release
from redis.exceptions import RedisError
from shared.security.authentication import authenticate
from shared.security.identity import Principal
from shared.security.guards import validate_input, sanitize
from services.execution_plane.durable_execution.client import connect, TASK_QUEUE
from services.execution_plane.durable_execution.identity import scoped_id, grant
from .schemas import WorkflowRequest, WorkflowSubmission, WorkflowRecord, WorkflowStatus

router = APIRouter(prefix="/runtime/workflows", tags=["Asynchronous Execution"])

@router.post("", response_model=WorkflowSubmission, status_code=202)
async def submit_workflow(request: WorkflowRequest, response: Response,
                          principal: Principal = Depends(authenticate)):
    principal.require("AgentFabric.Execute")
    message = sanitize(validate_input(request.message))
    workflow_id = str(uuid4())
    await acquire(principal.tenant_id, workflow_id)
    try:
        client = await connect()
        await client.start_workflow("AgentWorkflow",
            {"grant": grant(principal), "message": message, "workflow_id": workflow_id},
            id=scoped_id(principal.tenant_id, principal.user_id, workflow_id),
            task_queue=TASK_QUEUE, execution_timeout=timedelta(seconds=get_settings().max_workflow_seconds))
    except RPCError:
        raise HTTPException(503, "Workflow service unavailable") from None
    url = f"/runtime/workflows/{workflow_id}"
    response.headers["Location"] = url
    return WorkflowSubmission(workflow_id=workflow_id, status=WorkflowStatus.SUBMITTED,
                              status_url=url)

@router.get("/{workflow_id}", response_model=WorkflowRecord)
async def get_workflow_status(workflow_id: UUID, principal: Principal = Depends(authenticate)):
    principal.require("AgentFabric.Execute")
    try:
        client = await connect()
        handle = client.get_workflow_handle(scoped_id(principal.tenant_id, principal.user_id, str(workflow_id)))
        description = await handle.describe()
        state = description.status
        result = await handle.result() if state == WorkflowExecutionStatus.COMPLETED else None
    except RPCError as exc:
        raise HTTPException(404 if exc.status == RPCStatusCode.NOT_FOUND else 503,
                            "Workflow unavailable") from None
    status = (WorkflowStatus.COMPLETED if state == WorkflowExecutionStatus.COMPLETED else
              WorkflowStatus.RUNNING if state == WorkflowExecutionStatus.RUNNING else WorkflowStatus.FAILED)
    if status != WorkflowStatus.RUNNING:
        try:
            await release(principal.tenant_id, str(workflow_id))
        except RedisError:
            pass  # lease expires even if release fails
    return WorkflowRecord(workflow_id=str(workflow_id), tenant_id=principal.tenant_id,
        owner_id=principal.user_id, status=status, created_at=description.start_time,
        updated_at=description.close_time or description.start_time, result=result,
        error="Workflow execution failed" if status == WorkflowStatus.FAILED else None)
