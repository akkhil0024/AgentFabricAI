
from contextlib import asynccontextmanager

from fastapi import FastAPI

from shared.config import get_settings

from shared.database import Base, engine

from services.control_plane.agent_registry.models import Agent

from services.control_plane.agent_registry.router import (
    router as agent_router
)

from services.control_plane.tenant_registry.router import (
    router as tenant_router
)

from services.control_plane.resource_registry.router import (
    router as resource_router
)

from services.control_plane.policy_registry.router import (
    router as policy_router
)

from uuid import uuid4

from fastapi import Request, HTTPException
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool
from shared.security.authentication import authenticate_token

from shared.request_context import (
    correlation_id_context,
    actor_id_context
)


settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):

    # Temporary bootstrap for AF-003.
    # Replace with Alembic migrations in AF-004.

    # Schema changes are migration-only. Do not bypass RLS migrations.

    try:
        yield

    finally:
        engine.dispose()


app = FastAPI(
    title=f"{settings.app_name} - Control Plane",
    version=settings.app_version,
    lifespan=lifespan
)


app.include_router(agent_router)
app.include_router(tenant_router)
app.include_router(resource_router)
app.include_router(policy_router)



@app.middleware("http")
async def request_context_middleware(
    request: Request,
    call_next
):

    correlation_id = str(uuid4())

    correlation_token = (
        correlation_id_context.set(
            correlation_id
        )
    )

    actor = "anonymous"
    if request.url.path not in {"/health", "/docs", "/openapi.json", "/redoc"}:
        try:
            scheme, _, token = request.headers.get("Authorization", "").partition(" ")
            if scheme.lower() != "bearer" or not token:
                raise HTTPException(401, "Bearer token required")
            principal = await run_in_threadpool(authenticate_token, token)
            principal.require("AgentFabric.Admin")
            actor = principal.user_id
        except HTTPException as exc:
            correlation_id_context.reset(correlation_token)
            return JSONResponse({"detail": exc.detail}, status_code=exc.status_code)
    actor_token = actor_id_context.set(actor)

    try:

        response = await call_next(request)

        response.headers[
            "X-Correlation-ID"
        ] = correlation_id

        return response

    finally:

        correlation_id_context.reset(
            correlation_token
        )

        actor_id_context.reset(
            actor_token
        )



@app.get("/")
def root():

    return {
        "platform": settings.app_name,
        "service": "control-plane",
        "documentation": "/docs"
    }


@app.get("/health")
def health():

    return {
        "status": "UP",
        "service": "control-plane",
        "version": settings.app_version
    }


@app.get("/platform/info")
def platform_info():

    return {
        "platform": settings.app_name,
        "environment": settings.environment,
        "version": settings.app_version
    }
