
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


settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):

    # Temporary bootstrap for AF-003.
    # Replace with Alembic migrations in AF-004.

    Base.metadata.create_all(bind=engine)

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
