
from fastapi import HTTPException

from sqlalchemy.exc import IntegrityError

from sqlalchemy.orm import Session

from .repository import ResourceRepository


class ResourceService:

    def __init__(self, db: Session, model):

        self.db = db

        self.repository = ResourceRepository(
            db, model
        )


    def create(self, definition):

        try:

            resource = self.repository.create(
                definition
            )

            self.db.commit()

            return resource

        except IntegrityError as exc:

            self.db.rollback()

            if getattr(
                exc.orig, "sqlstate", None
            ) == "23505":

                raise HTTPException(
                    status_code=409,
                    detail="Resource already exists"
                ) from exc

            raise

        except Exception:

            self.db.rollback()

            raise


    def get(self, resource_id: str):

        resource = self.repository.get(
            resource_id
        )

        if resource is None:

            raise HTTPException(
                status_code=404,
                detail="Resource not found"
            )

        return resource


    def list_all(
        self,
        approved_only=False,
        limit=100,
        offset=0
    ):

        return self.repository.list_all(
            approved_only, limit, offset
        )


    def approve(
        self,
        resource_id: str,
        approved: bool
    ):

        try:

            resource = self.get(resource_id)

            resource = self.repository.update_approval(
                resource, approved
            )

            self.db.commit()

            return resource

        except Exception:

            self.db.rollback()

            raise


    def set_availability(
        self,
        resource_id: str,
        enabled: bool
    ):

        try:

            resource = self.get(resource_id)

            resource = self.repository.update_availability(
                resource, enabled
            )

            self.db.commit()

            return resource

        except Exception:

            self.db.rollback()

            raise
