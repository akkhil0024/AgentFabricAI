
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status
)

from sqlalchemy.orm import Session

from shared.database import get_db

from .schemas import (
    AgentCreate,
    AgentResponse
)

from .service import (
    AgentRegistryService,
    AgentNotFoundError,
    DuplicateAgentVersionError
)


router = APIRouter(
    prefix="/agents",
    tags=["Agent Registry"]
)


@router.post(
    "",
    response_model=AgentResponse,
    status_code=status.HTTP_201_CREATED
)
def register_agent(
    definition: AgentCreate,
    db: Session = Depends(get_db)
):

    service = AgentRegistryService(db)

    try:

        return service.register(definition)

    except DuplicateAgentVersionError as exc:

        raise HTTPException(
            status_code=409,
            detail=str(exc)
        ) from exc


@router.get(
    "/{agent_id}/versions",
    response_model=list[AgentResponse]
)
def list_agent_versions(
    agent_id: str,
    active_only: bool = False,
    db: Session = Depends(get_db)
):

    service = AgentRegistryService(db)

    return service.list_versions(
        agent_id,
        active_only
    )


@router.get(
    "/{agent_id}/versions/{version}",
    response_model=AgentResponse
)
def get_agent(
    agent_id: str,
    version: str,
    db: Session = Depends(get_db)
):

    service = AgentRegistryService(db)

    try:

        return service.get(agent_id, version)

    except AgentNotFoundError as exc:

        raise HTTPException(
            status_code=404,
            detail=str(exc)
        ) from exc


@router.patch(
    "/{agent_id}/versions/{version}/deactivate",
    response_model=AgentResponse
)
def deactivate_agent(
    agent_id: str,
    version: str,
    db: Session = Depends(get_db)
):

    service = AgentRegistryService(db)

    try:

        return service.deactivate(
            agent_id,
            version
        )

    except AgentNotFoundError as exc:

        raise HTTPException(
            status_code=404,
            detail=str(exc)
        ) from exc
