
from sqlalchemy import select

from sqlalchemy.orm import Session


class ResourceRepository:

    def __init__(self, db: Session, model):

        self.db = db

        self.model = model


    def create(self, definition):

        resource = self.model(
            **definition.model_dump(mode="json")
        )

        self.db.add(resource)

        self.db.flush()

        self.db.refresh(resource)

        return resource


    def get(self, resource_id: str):

        return self.db.get(
            self.model,
            resource_id
        )


    def list_all(
        self,
        approved_only: bool = False,
        limit: int = 100,
        offset: int = 0
    ):

        statement = select(self.model)

        if approved_only:

            statement = statement.where(
                self.model.approved.is_(True),
                self.model.enabled.is_(True)
            )

        statement = (
            statement
            .order_by(*self.model.__table__.primary_key.columns)
            .limit(limit)
            .offset(offset)
        )

        return list(
            self.db.scalars(statement).all()
        )


    def update_approval(
        self,
        resource,
        approved: bool
    ):

        resource.approved = approved

        self.db.flush()

        self.db.refresh(resource)

        return resource


    def update_availability(
        self,
        resource,
        enabled: bool
    ):

        resource.enabled = enabled

        self.db.flush()

        self.db.refresh(resource)

        return resource
