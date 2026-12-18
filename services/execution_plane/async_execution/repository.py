from redis.asyncio import Redis
from redis.exceptions import WatchError

from shared.config import get_settings

from .schemas import WorkflowRecord


class WorkflowRepository:

    def __init__(self, redis_client: Redis):

        self.redis = redis_client
        self.settings = get_settings()

    def key(
        self,
        tenant_id: str,
        workflow_id: str
    ) -> str:

        return f"workflow:{tenant_id}:{workflow_id}"

    async def save(self, record: WorkflowRecord):

        await self.redis.set(
            self.key(
                record.tenant_id,
                record.workflow_id
            ),
            record.model_dump_json(),
            ex=self.settings.workflow_ttl_seconds
        )

    async def get(
        self,
        tenant_id: str,
        workflow_id: str
    ) -> WorkflowRecord | None:

        data = await self.redis.get(
            self.key(tenant_id, workflow_id)
        )

        if data is None:
            return None

        record = WorkflowRecord.model_validate_json(data)
        if record.tenant_id != tenant_id or record.workflow_id != workflow_id:
            return None
        return record
    async def claim(self, expected: WorkflowRecord, running: WorkflowRecord) -> bool:
        key = self.key(expected.tenant_id, expected.workflow_id)
        async with self.redis.pipeline(transaction=True) as pipe:
            try:
                await pipe.watch(key)
                raw = await pipe.get(key)
                if raw is None or WorkflowRecord.model_validate_json(raw) != expected:
                    return False
                pipe.multi()
                pipe.set(key, running.model_dump_json(), ex=self.settings.workflow_ttl_seconds)
                await pipe.execute()
                return True
            except WatchError:
                return False
