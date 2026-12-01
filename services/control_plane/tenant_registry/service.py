
from fastapi import HTTPException

from sqlalchemy.exc import IntegrityError

from sqlalchemy.orm import Session

from .repository import TenantRepository

from .schemas import (
    TenantCreate,
    TenantUpdate
)


class TenantService:

    def __init__(self, db: Session):

        self.db = db

        self.repository = TenantRepository(db)


    def create(self, definition: TenantCreate):

        if self.repository.get(
            definition.tenant_id
        ):

            raise HTTPException(
                status_code=409,
                detail="Tenant already exists"
            )

        try:

            tenant = self.repository.create(
                definition
            )

            self.db.commit()

            return tenant

        except IntegrityError as exc:

            self.db.rollback()

            sqlstate = getattr(
                exc.orig,
                "sqlstate",
                None
            )

            if sqlstate == "23505":

                raise HTTPException(
                    status_code=409,
                    detail="Tenant already exists"
                ) from exc

            raise


    def get(self, tenant_id: str):

        tenant = self.repository.get(
            tenant_id
        )

        if tenant is None:

            raise HTTPException(
                status_code=404,
                detail="Tenant not found"
            )

        return tenant


    def list_all(
        self,
        enabled_only=False,
        limit=100,
        offset=0
    ):

        return self.repository.list_all(
            enabled_only,
            limit,
            offset
        )


    def update(
        self,
        tenant_id: str,
        definition: TenantUpdate
    ):

        tenant = self.get(tenant_id)

        try:

            tenant = self.repository.update(
                tenant,
                definition
            )

            self.db.commit()

            return tenant

        except Exception:

            self.db.rollback()

            raise


    def deactivate(self, tenant_id: str):

        return self.update(
            tenant_id,
            TenantUpdate(enabled=False)
        )
