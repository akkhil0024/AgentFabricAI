
from logging.config import fileConfig

from sqlalchemy import create_engine, pool

from alembic import context

from shared.config import get_settings
from shared.database import Base

# Import models so SQLAlchemy registers their metadata.

from services.control_plane.agent_registry import models

from services.control_plane.tenant_registry import (
    models as tenant_models
)

from services.control_plane.resource_registry import (
    models as resource_models
)

from services.control_plane.policy_registry import (
    models as policy_models
)

from services.control_plane.audit_registry import (
    models as audit_models
)

from services.control_plane.models import config_version
from services.execution_plane.approvals import models as approval_models
from services.execution_plane.ledger import models as ledger_models
from services.execution_plane.outbox import models as outbox_models


config = context.config


if config.config_file_name is not None:

    fileConfig(config.config_file_name)


target_metadata = Base.metadata


settings = get_settings()


if settings.database_url is None:

    raise RuntimeError(
        "DATABASE_URL is not configured"
    )


database_url = (
    settings.database_url.get_secret_value()
)


def run_migrations_offline():

    context.configure(
        url=database_url,
        target_metadata=target_metadata,
        literal_binds=True,
        compare_type=True
    )

    with context.begin_transaction():

        context.run_migrations()


def run_migrations_online():

    connectable = create_engine(
        database_url,
        poolclass=pool.NullPool
    )

    try:

        with connectable.connect() as connection:

            context.configure(
                connection=connection,
                target_metadata=target_metadata,
                compare_type=True
            )

            with context.begin_transaction():

                context.run_migrations()

    finally:

        connectable.dispose()


if context.is_offline_mode():

    run_migrations_offline()

else:

    run_migrations_online()
