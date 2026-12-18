
from fastapi import FastAPI
from shared.config import get_settings

settings = get_settings()

app = FastAPI(
    title=f"{settings.app_name} - Execution Plane",
    version=settings.app_version
)

from services.execution_plane.model_gateway.router import (
    router as model_gateway_router
)

app.include_router(model_gateway_router)


from services.execution_plane.orchestration.router import (
    router as orchestration_router
)

app.include_router(orchestration_router)

from services.execution_plane.async_execution.router import (
    router as async_execution_router
)

app.include_router(async_execution_router)

@app.get("/health")
def health():

    return {
        "status": "UP",
        "service": "execution-plane",
        "version": settings.app_version
    }


@app.get("/runtime/limits")
def runtime_limits():

    return {
        "max_agent_steps": settings.max_agent_steps,
        "max_tool_calls": settings.max_tool_calls,
        "max_context_tokens": settings.max_context_tokens,
        "request_timeout_seconds":
            settings.request_timeout_seconds
    }


from services.execution_plane.approvals.router import router as approvals_router
app.include_router(approvals_router)
