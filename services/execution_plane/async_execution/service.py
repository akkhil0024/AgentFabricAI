import logging
from shared.security.identity import Principal, ExecutionIdentity, execution_context
from shared.security.authentication import refresh_principal
from shared.security.audit import audit
from shared.security.guards import validate_input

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
        tenant_id: str,
        owner_id: str
    ) -> WorkflowRecord:

        now = datetime.now(timezone.utc)

        record = WorkflowRecord(
            workflow_id=str(uuid4()),
            tenant_id=tenant_id,
            owner_id=owner_id,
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
        message: str,
        principal: Principal
    ):

        record = await self.repository.get(
            tenant_id,
            workflow_id
        )

        if record is None:
            return

        if record.owner_id != principal.user_id or record.status != WorkflowStatus.SUBMITTED:
            return

        expected = record.model_copy(deep=True)
        record.status = WorkflowStatus.RUNNING
        record.updated_at = datetime.now(timezone.utc)

        if not await self.repository.claim(expected, record):
            return

        try:

            # Reuse existing AF-013 orchestration
            import asyncio
            principal = await asyncio.to_thread(refresh_principal, principal)
            identity = ExecutionIdentity(principal, "supervisor", "1.0.0", workflow_id)
            with execution_context(identity):
                result = await run_workflow(
                    tenant_id=tenant_id, request_id=workflow_id,
                    message=validate_input(message)
                )

            record.status = WorkflowStatus.COMPLETED
            record.result = result.model_dump(mode="json")

        except Exception:

            logger.warning(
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