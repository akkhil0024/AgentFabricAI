import pytest
from time import time
from shared.security.identity import Principal

def principal_fixture():
    return Principal("user-1", "tenant-001", frozenset({"AgentFabric.Execute"}),
                     int(time()) + 100, frozenset({"supervisor", "analytics-agent"}))

import fakeredis.aioredis

from unittest.mock import AsyncMock, patch

from services.execution_plane.async_execution.repository import (
    WorkflowRepository
)

from services.execution_plane.async_execution.service import (
    AsyncExecutionService
)

from services.execution_plane.async_execution.schemas import (
    WorkflowStatus
)

from services.execution_plane.orchestration.schemas import (
    AgentResponse
)


@pytest.mark.asyncio
async def test_workflow_submission():

    async with fakeredis.aioredis.FakeRedis() as redis:

        repository = WorkflowRepository(redis)

        service = AsyncExecutionService(repository)

        record = await service.submit("tenant-001", "user-1")

        assert record.workflow_id is not None

        assert record.status == WorkflowStatus.SUBMITTED

        saved = await repository.get(
            "tenant-001",
            record.workflow_id
        )

        assert saved is not None
        assert saved.status == WorkflowStatus.SUBMITTED


@pytest.mark.asyncio
async def test_workflow_completion():

    async with fakeredis.aioredis.FakeRedis() as redis:

        repository = WorkflowRepository(redis)
        service = AsyncExecutionService(repository)

        record = await service.submit("tenant-001", "user-1")

        mock_result = AgentResponse(
            request_id=record.workflow_id,
            delegated_agent="analytics-agent",
            status="completed",
            response="Analysis completed",
            execution_steps=2
        )

        with patch("services.execution_plane.async_execution.service.refresh_principal",
                   side_effect=lambda p: p), patch(
            "services.execution_plane.async_execution.service.run_workflow",
            new_callable=AsyncMock
        ) as mock_workflow:

            mock_workflow.return_value = mock_result

            await service.execute(
                "tenant-001",
                record.workflow_id,
                "Analyze campaign", principal_fixture()
            )

            mock_workflow.assert_awaited_once()

        saved = await repository.get(
            "tenant-001",
            record.workflow_id
        )

        assert saved.status == WorkflowStatus.COMPLETED
        assert saved.result["response"] == "Analysis completed"


@pytest.mark.asyncio
async def test_workflow_failure():

    async with fakeredis.aioredis.FakeRedis() as redis:

        repository = WorkflowRepository(redis)
        service = AsyncExecutionService(repository)

        record = await service.submit("tenant-001", "user-1")

        with patch("services.execution_plane.async_execution.service.refresh_principal",
                   side_effect=lambda p: p), patch(
            "services.execution_plane.async_execution.service.run_workflow",
            new_callable=AsyncMock
        ) as mock_workflow:

            mock_workflow.side_effect = RuntimeError(
                "Provider unavailable"
            )

            await service.execute(
                "tenant-001",
                record.workflow_id,
                "Analyze campaign", principal_fixture()
            )

        saved = await repository.get(
            "tenant-001",
            record.workflow_id
        )

        assert saved.status == WorkflowStatus.FAILED
        assert saved.error is not None


@pytest.mark.asyncio
async def test_tenant_isolation():

    async with fakeredis.aioredis.FakeRedis() as redis:

        repository = WorkflowRepository(redis)
        service = AsyncExecutionService(repository)

        record = await service.submit("tenant-001", "user-1")

        result = await repository.get(
            "tenant-002",
            record.workflow_id
        )

        assert result is None