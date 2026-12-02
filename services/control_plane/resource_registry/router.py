
from fastapi import APIRouter, Depends, Query

from sqlalchemy.orm import Session

from shared.database import get_db

from .models import Tool, ModelDeployment

from .schemas import (
    ToolCreate,
    ToolResponse,
    ModelCreate,
    ModelResponse,
    ApprovalUpdate,
    AvailabilityUpdate
)

from .service import ResourceService


router = APIRouter(
    prefix="/control",
    tags=["Resource Registry"]
)


# TOOL REGISTRY

@router.post(
    "/tools",
    response_model=ToolResponse,
    status_code=201
)
def register_tool(
    definition: ToolCreate,
    db: Session = Depends(get_db)
):

    return ResourceService(
        db, Tool
    ).create(definition)


@router.get(
    "/tools",
    response_model=list[ToolResponse]
)
def list_tools(
    approved_only: bool = False,
    limit: int = Query(100, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db)
):

    return ResourceService(
        db, Tool
    ).list_all(approved_only, limit, offset)


@router.get(
    "/tools/{tool_id}",
    response_model=ToolResponse
)
def get_tool(
    tool_id: str,
    db: Session = Depends(get_db)
):

    return ResourceService(
        db, Tool
    ).get(tool_id)


@router.patch(
    "/tools/{tool_id}/approval",
    response_model=ToolResponse
)
def approve_tool(
    tool_id: str,
    definition: ApprovalUpdate,
    db: Session = Depends(get_db)
):

    return ResourceService(
        db, Tool
    ).approve(tool_id, definition.approved)


@router.patch(
    "/tools/{tool_id}/availability",
    response_model=ToolResponse
)
def update_tool_availability(
    tool_id: str,
    definition: AvailabilityUpdate,
    db: Session = Depends(get_db)
):

    return ResourceService(
        db, Tool
    ).set_availability(tool_id, definition.enabled)


# MODEL REGISTRY

@router.post(
    "/models",
    response_model=ModelResponse,
    status_code=201
)
def register_model(
    definition: ModelCreate,
    db: Session = Depends(get_db)
):

    return ResourceService(
        db, ModelDeployment
    ).create(definition)


@router.get(
    "/models",
    response_model=list[ModelResponse]
)
def list_models(
    approved_only: bool = False,
    limit: int = Query(100, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db)
):

    return ResourceService(
        db, ModelDeployment
    ).list_all(approved_only, limit, offset)


@router.get(
    "/models/{model_id}",
    response_model=ModelResponse
)
def get_model(
    model_id: str,
    db: Session = Depends(get_db)
):

    return ResourceService(
        db, ModelDeployment
    ).get(model_id)


@router.patch(
    "/models/{model_id}/approval",
    response_model=ModelResponse
)
def approve_model(
    model_id: str,
    definition: ApprovalUpdate,
    db: Session = Depends(get_db)
):

    return ResourceService(
        db, ModelDeployment
    ).approve(model_id, definition.approved)


@router.patch(
    "/models/{model_id}/availability",
    response_model=ModelResponse
)
def update_model_availability(
    model_id: str,
    definition: AvailabilityUpdate,
    db: Session = Depends(get_db)
):

    return ResourceService(
        db, ModelDeployment
    ).set_availability(model_id, definition.enabled)
