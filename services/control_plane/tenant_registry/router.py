
from fastapi import (
    APIRouter,
    Depends,
    Query
)

from sqlalchemy.orm import Session

from shared.database import get_db

from .service import TenantService

from .schemas import (
    TenantCreate,
    TenantUpdate,
    TenantResponse
)


router = APIRouter(
    prefix="/control/tenants",
    tags=["Tenant Registry"]
)


@router.post(
    "",
    response_model=TenantResponse,
    status_code=201
)
def create_tenant(
    definition: TenantCreate,
    db: Session = Depends(get_db)
):

    return TenantService(db).create(
        definition
    )


@router.get(
    "",
    response_model=list[TenantResponse]
)
def list_tenants(
    enabled_only: bool = False,
    limit: int = Query(
        default=100, ge=1, le=100
    ),
    offset: int = Query(
        default=0, ge=0
    ),
    db: Session = Depends(get_db)
):

    return TenantService(db).list_all(
        enabled_only,
        limit,
        offset
    )


@router.get(
    "/{tenant_id}",
    response_model=TenantResponse
)
def get_tenant(
    tenant_id: str,
    db: Session = Depends(get_db)
):

    return TenantService(db).get(
        tenant_id
    )


@router.patch(
    "/{tenant_id}",
    response_model=TenantResponse
)
def update_tenant(
    tenant_id: str,
    definition: TenantUpdate,
    db: Session = Depends(get_db)
):

    return TenantService(db).update(
        tenant_id,
        definition
    )


@router.patch(
    "/{tenant_id}/deactivate",
    response_model=TenantResponse
)
def deactivate_tenant(
    tenant_id: str,
    db: Session = Depends(get_db)
):

    return TenantService(db).deactivate(
        tenant_id
    )
