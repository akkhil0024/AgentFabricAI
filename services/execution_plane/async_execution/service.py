import logging

from datetime import datetime, timezone
from uuid import uuid4

from services.execution_plane.orchestration.workflow import (
    run_workflow
)

from .repository import WorkflowRepository

from .schemas import (
    WorkflowRecord,
    WorkflowStatus
)


logger = logging.getLogger(__name__)


class AsyncExecutionService:

    def __init__(self, repository: WorkflowRepository):

        self.repository = repository

    async def submit(
        self,
        tenant_id: str
    ) -> WorkflowRecord:

        now = datetime.now(timezone.utc)

        record = WorkflowRecord(
            workflow_id=str(uuid4()),
            tenant_id=tenant_id,
            status=WorkflowStatus.SUBMITTED,
            created_at=now,
            updated_at=now
        )

        await self.repository.save(record)

        return record

    async def execute(
        self,
        tenant_id: str,
        workflow_id: str,
        message: str
    ):

        record = await self.repository.get(
            tenant_id,
            workflow_id
        )

        if record is None:
            return

        if record.status != WorkflowStatus.SUBMITTED:
            return

        record.status = WorkflowStatus.RUNNING
        record.updated_at = datetime.now(timezone.utc)

        await self.repository.save(record)

        try:

            # Reuse existing AF-013 orchestration
            result = await run_workflow(
                tenant_id=tenant_id,
                request_id=workflow_id,
                message=message
            )

            record.status = WorkflowStatus.COMPLETED
            record.result = result.model_dump(mode="json")

        except Exception:

            logger.exception(
                "Workflow execution failed: %s",
                workflow_id
            )

            record.status = WorkflowStatus.FAILED
            record.error = "Workflow execution failed"

        finally:

            record.updated_at = datetime.now(
                timezone.utc
            )

            await self.repository.save(record)