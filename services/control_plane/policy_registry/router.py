
from fastapi import (
    APIRouter,
    Depends,
    Query
)

from sqlalchemy.orm import Session

from shared.database import get_db

from .service import PolicyService

from .schemas import (
    PolicyCreate,
    PolicyResponse,
    PolicyDecisionRequest,
    PolicyDecisionResponse
)


router = APIRouter(
    prefix="/control/policies",
    tags=["Policy Registry"]
)


@router.post(
    "",
    response_model=PolicyResponse,
    status_code=201
)
def create_policy(
    definition: PolicyCreate,
    db: Session = Depends(get_db)
):

    return PolicyService(db).create(
        definition
    )


@router.get(
    "",
    response_model=list[PolicyResponse]
)
def list_policies(
    limit: int = Query(100, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db)
):

    return PolicyService(
        db
    ).repository.list_all(limit, offset)


@router.post(
    "/evaluate",
    response_model=PolicyDecisionResponse
)
def evaluate_policy(
    request: PolicyDecisionRequest,
    db: Session = Depends(get_db)
):

    return PolicyService(db).evaluate(
        request
    )


@router.get(
    "/{policy_id}",
    response_model=PolicyResponse
)
def get_policy(
    policy_id: str,
    db: Session = Depends(get_db)
):

    return PolicyService(db).get(
        policy_id
    )


@router.patch(
    "/{policy_id}/deactivate",
    response_model=PolicyResponse
)
def deactivate_policy(
    policy_id: str,
    db: Session = Depends(get_db)
):

    return PolicyService(db).deactivate(
        policy_id
    )
