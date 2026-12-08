
from copy import deepcopy

from sqlalchemy import select
from sqlalchemy.orm import Session

from services.control_plane.audit_registry.service import (
    AuditService
)

from services.control_plane.audit_registry.schemas import (
    AuditEventType
)

from shared.request_context import (
    get_actor_id,
    get_correlation_id
)

from .models import AuditEvent

from .schemas import (
    AuditCreate,
    AuditEventType
)


SENSITIVE_FIELDS = {

    "password",

    "api_key",

    "access_token",

    "refresh_token",

    "client_secret",

    "secret",

    "authorization",

    "database_url",

    "private_key",

    "system_prompt",

    "connection_string"
}


def redact_sensitive_data(value):

    if isinstance(value, dict):

        result = {}

        for key, item in value.items():

            normalized_key = (
                key.lower()
                .replace("-", "_")
            )

            if (
                normalized_key in SENSITIVE_FIELDS
                or normalized_key.endswith("_api_key")
                or normalized_key.endswith("_password")
                or normalized_key.endswith("_secret")
                or normalized_key.endswith("_token")
            ):

                result[key] = "[REDACTED]"

            else:

                result[key] = (
                    redact_sensitive_data(item)
                )

        return result

    if isinstance(value, list):

        return [
            redact_sensitive_data(item)
            for item in value
        ]

    return value


class AuditService:

    def __init__(self, db: Session):

        self.db = db


    def record(
        self,
        event_type: AuditEventType,
        resource_type: str,
        resource_id: str,
        tenant_id: str | None = None,
        previous_state: dict | None = None,
        new_state: dict | None = None,
        previous_revision: int | None = None,
        new_revision: int | None = None,
        change_reason: str | None = None
    ):

        payload = AuditCreate(

            event_type=event_type,

            actor_id=get_actor_id(),

            correlation_id=get_correlation_id(),

            tenant_id=tenant_id,

            resource_type=resource_type,

            resource_id=resource_id,

            previous_revision=previous_revision,

            new_revision=new_revision,

            previous_state=redact_sensitive_data(
                deepcopy(previous_state)
            ),

            new_state=redact_sensitive_data(
                deepcopy(new_state)
            ),

            change_reason=change_reason,

            outcome="SUCCESS"
        )

        event = AuditEvent(
            **payload.model_dump(mode="json")
        )

        self.db.add(event)

        self.db.flush()

        return event


    def list_events(
        self,
        resource_type: str | None = None,
        resource_id: str | None = None,
        tenant_id: str | None = None,
        event_type: str | None = None,
        correlation_id: str | None = None,
        actor_id: str | None = None,
        limit: int = 50,
        offset: int = 0
    ):

        statement = select(AuditEvent)

        filters = {

            "resource_type": resource_type,

            "resource_id": resource_id,

            "tenant_id": tenant_id,

            "event_type": event_type,

            "correlation_id": correlation_id,

            "actor_id": actor_id
        }

        for field, value in filters.items():

            if value is not None:

                statement = statement.where(
                    getattr(AuditEvent, field)
                    == value
                )

        statement = (

            statement

            .order_by(
                AuditEvent.created_at.desc(),
                AuditEvent.event_id.desc()
            )

            .offset(offset)

            .limit(limit)
        )

        return list(
            self.db.scalars(statement).all()
        )


    def get_event(self, event_id: str):

        return self.db.get(
            AuditEvent,
            event_id
        )
