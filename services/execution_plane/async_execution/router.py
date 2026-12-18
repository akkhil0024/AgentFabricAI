from shared.security.authentication import authenticate
from shared.security.identity import Principal
from shared.security.guards import validate_input

from uuid import UUID

from fastapi import (
    APIRouter,
    BackgroundTasks,
    HTTPException,
    Depends,
    Response
)

from redis.asyncio import Redis

from shared.config import get_settings

from .repository import WorkflowRepository
from .service import AsyncExecutionService

from .schemas import (
    WorkflowRequest,
    WorkflowSubmission,
    WorkflowRecord
)


router = APIRouter(
    prefix="/runtime/workflows",
    tags=["Asynchronous Execution"]
)


async def execute_background(
    tenant_id: str,
    workflow_id: str,
    message: str,
    principal: Principal
):

    settings = get_settings()

    async with Redis.from_url(
        settings.redis_url,
        decode_responses=True
    ) as redis_client:

        repository = WorkflowRepository(redis_client)

        service = AsyncExecutionService(repository)

        await service.execute(
            tenant_id,
            workflow_id,
            message, principal
        )


@router.post(
    "",
    response_model=WorkflowSubmission,
    status_code=202
)
async def submit_workflow(
    request: WorkflowRequest,
    background_tasks: BackgroundTasks,
    response: Response,
    principal: Principal = Depends(authenticate)
):

    principal.require("AgentFabric.Execute")
    tenant_id = principal.tenant_id
    message = validate_input(request.message)
    settings = get_settings()

    async with Redis.from_url(
        settings.redis_url,
        decode_responses=True
    ) as redis_client:

        repository = WorkflowRepository(redis_client)

        service = AsyncExecutionService(repository)

        record = await service.submit(tenant_id, principal.user_id)

    background_tasks.add_task(
        execute_background,
        tenant_id,
        record.workflow_id,
        message, principal
    )

    status_url = (
        f"/runtime/workflows/{record.workflow_id}"
    )

    response.headers["Location"] = status_url

    return WorkflowSubmission(
        workflow_id=record.workflow_id,
        status=record.status,
        status_url=status_url
    )


@router.get(
    "/{workflow_id}",
    response_model=WorkflowRecord
)
async def get_workflow_status(
    workflow_id: UUID,
    principal: Principal = Depends(authenticate)
):

    principal.require("AgentFabric.Execute")
    tenant_id = principal.tenant_id
    settings = get_settings()

    async with Redis.from_url(
        settings.redis_url,
        decode_responses=True
    ) as redis_client:

        repository = WorkflowRepository(redis_client)

        record = await repository.get(
            tenant_id,
            str(workflow_id)
        )

    if record is None or record.owner_id != principal.user_id:

        raise HTTPException(
            status_code=404,
            detail="Workflow not found"
        )

    return record