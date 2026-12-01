
import os
import subprocess
import sys

import pytest

from sqlalchemy import create_engine, inspect
from sqlalchemy.engine import make_url


def test_database_migrations():

    database_url = os.getenv(
        "TEST_DATABASE_URL"
    )

    if not database_url:

        pytest.skip(
            "TEST_DATABASE_URL is not configured"
        )

    url = make_url(database_url)

    assert url.database == (
        "agentfabric_migration_test"
    ), "Use a dedicated migration test database"

    environment = {
        **os.environ,
        "DATABASE_URL": database_url
    }

    engine = create_engine(database_url)

    def migrate(*arguments):

        subprocess.run(
            [
                sys.executable,
                "-m",
                "alembic",
                *arguments
            ],
            env=environment,
            check=True
        )

    try:

        # Start from the baseline.

        migrate("downgrade", "base")

        # Test schema creation.

        migrate("upgrade", "head")

        inspector = inspect(engine)

        assert "agents" in (
            inspector.get_table_names()
        )

        columns = {
            column["name"]
            for column in inspector.get_columns(
                "agents"
            )
        }

        assert "agent_id" in columns

        assert "version" in columns

        assert "owner_team" in columns

        # Test repeatable upgrade.

        migrate("upgrade", "head")

        # Test schema downgrade.

        migrate("downgrade", "-1")

        columns = {
            column["name"]
            for column in inspect(
                engine
            ).get_columns("agents")
        }

        assert "owner_team" not in columns

        # Test schema upgrade again.

        migrate("upgrade", "head")

        columns = {
            column["name"]
            for column in inspect(
                engine
            ).get_columns("agents")
        }

        assert "owner_team" in columns

        # Check for schema drift.

        migrate("check")

    finally:

        engine.dispose()
