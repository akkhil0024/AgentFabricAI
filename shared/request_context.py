
from contextvars import ContextVar
from uuid import uuid4


correlation_id_context: ContextVar[str | None] = (
    ContextVar(
        "correlation_id",
        default=None
    )
)


actor_id_context: ContextVar[str] = (
    ContextVar(
        "actor_id",
        default="local-dev-admin"
    )
)


def get_correlation_id() -> str:

    return (
        correlation_id_context.get()
        or str(uuid4())
    )


def get_actor_id() -> str:

    return actor_id_context.get()
