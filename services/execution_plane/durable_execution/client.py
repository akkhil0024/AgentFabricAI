from temporalio.client import Client
from shared.config import get_settings

TASK_QUEUE = "agentfabric-workflows"

async def connect():
    settings = get_settings()
    return await Client.connect(settings.temporal_address, namespace=settings.temporal_namespace)
