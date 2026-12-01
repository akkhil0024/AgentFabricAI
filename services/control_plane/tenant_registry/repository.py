
from sqlalchemy import select

from sqlalchemy.orm import Session

from .models import Tenant

from .schemas import (
    TenantCreate,
    TenantUpdate
)


class TenantRepository:

    def __init__(self, db: Session):

        self.db = db


    def create(self, definition: TenantCreate):

        tenant = Tenant(
            **definition.model_dump()
        )

        self.db.add(tenant)

        self.db.flush()

        self.db.refresh(tenant)

        return tenant


    def get(self, tenant_id: str):

        return self.db.get(
            Tenant,
            tenant_id
        )


    def list_all(
        self,
        enabled_only: bool = False,
        limit: int = 100,
        offset: int = 0
    ):

        statement = select(Tenant)

        if enabled_only:

            statement = statement.where(
                Tenant.enabled.is_(True)
            )

        statement = (
            statement
            .order_by(Tenant.tenant_id)
            .limit(limit)
            .offset(offset)
        )

        return list(
            self.db.scalars(statement).all()
        )


    def update(
        self,
        tenant: Tenant,
        definition: TenantUpdate
    ):

        changes = definition.model_dump(
            exclude_unset=True
        )

        for key, value in changes.items():

            setattr(
                tenant,
                key,
                value
            )

        self.db.flush()

        self.db.refresh(tenant)

        return tenant
