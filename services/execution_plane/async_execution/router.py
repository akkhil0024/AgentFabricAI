import os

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


def get_tenant_id() -> str:

    settings = get_settings()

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

    return tenant_id


async def execute_background(
    tenant_id: str,
    workflow_id: str,
    message: str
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
            message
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
    tenant_id: str = Depends(get_tenant_id)
):

    settings = get_settings()

    async with Redis.from_url(
        settings.redis_url,
        decode_responses=True
    ) as redis_client:

        repository = WorkflowRepository(redis_client)

        service = AsyncExecutionService(repository)

        record = await service.submit(tenant_id)

    background_tasks.add_task(
        execute_background,
        tenant_id,
        record.workflow_id,
        request.message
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
    tenant_id: str = Depends(get_tenant_id)
):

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

    if record is None:

        raise HTTPException(
            status_code=404,
            detail="Workflow not found"
        )

    return record