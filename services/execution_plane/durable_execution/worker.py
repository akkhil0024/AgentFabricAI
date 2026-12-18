import asyncio
from temporalio.worker import Worker
from .client import connect, TASK_QUEUE
from .workflows import AgentWorkflow
from .activities import classify_activity, specialist_activity, release_activity

async def main():
    client = await connect()
    await Worker(client, task_queue=TASK_QUEUE, workflows=[AgentWorkflow],
                 activities=[classify_activity, specialist_activity, release_activity],
                 max_concurrent_activities=10).run()

if __name__ == "__main__":
    asyncio.run(main())
