from datetime import timedelta
from temporalio import workflow
from temporalio.common import RetryPolicy

@workflow.defn
class AgentWorkflow:
    @workflow.run
    async def run(self, request: dict) -> dict:
        try:
            return await self.execute(request)
        finally:
            try:
                await workflow.execute_activity("agentfabric_release", request,
                    start_to_close_timeout=timedelta(seconds=5),
                    schedule_to_close_timeout=timedelta(seconds=10),
                    retry_policy=RetryPolicy(maximum_attempts=1))
            except Exception:
                pass  # bounded admission lease is fallback

    async def execute(self, request: dict) -> dict:
        routing = await workflow.execute_activity(
            "agentfabric_classify", request,
            start_to_close_timeout=timedelta(seconds=60),
            schedule_to_close_timeout=timedelta(seconds=180),
            retry_policy=RetryPolicy(initial_interval=timedelta(seconds=1), backoff_coefficient=2,
                                     maximum_interval=timedelta(seconds=8), maximum_attempts=3))
        if routing["target_agent"] == "clarification":
            return {"request_id": request["workflow_id"], "status": "clarification",
                    "response": "Please clarify your request.", "execution_steps": 1}
        return await workflow.execute_activity(
            "agentfabric_specialist", {**request, "routing": routing},
            start_to_close_timeout=timedelta(seconds=60),
            schedule_to_close_timeout=timedelta(seconds=180),
            retry_policy=RetryPolicy(initial_interval=timedelta(seconds=1), backoff_coefficient=2,
                                     maximum_interval=timedelta(seconds=8), maximum_attempts=3))
