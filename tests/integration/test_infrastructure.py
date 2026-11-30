
import asyncio

import httpx
import redis

from sqlalchemy import create_engine, text
from temporalio.client import Client

from shared.config import get_settings


settings = get_settings()


def test_postgres_connection():

    assert settings.database_url is not None

    engine = create_engine(
        settings.database_url.get_secret_value(),
        pool_pre_ping=True,
        connect_args={"connect_timeout": 5}
    )

    try:
        with engine.connect() as connection:

            result = connection.execute(
                text("SELECT 1")
            )

            assert result.scalar() == 1

    finally:
        engine.dispose()


def test_redis_connection():

    client = redis.Redis.from_url(
        settings.redis_url,
        socket_connect_timeout=5,
        socket_timeout=5
    )

    try:
        assert client.ping() is True

    finally:
        client.close()


def test_opa_health():

    response = httpx.get(
        f"{settings.opa_url}/health",
        timeout=5
    )

    assert response.status_code == 200


def test_opa_authorized_action():

    response = httpx.post(
        f"{settings.opa_url}/v1/data/agentfabric/authz/allow",
        json={
            "input": {
                "role": "platform_admin",
                "action": "register_agent"
            }
        },
        timeout=5
    )

    response.raise_for_status()

    assert response.json()["result"] is True


def test_opa_unauthorized_action():

    response = httpx.post(
        f"{settings.opa_url}/v1/data/agentfabric/authz/allow",
        json={
            "input": {
                "role": "agent",
                "action": "delete_agent"
            }
        },
        timeout=5
    )

    response.raise_for_status()

    assert response.json()["result"] is False


def test_temporal_connection():

    async def check():

        client = await Client.connect(
            settings.temporal_address,
            namespace=settings.temporal_namespace
        )

        return await client.service_client.check_health()

    assert asyncio.run(
        asyncio.wait_for(check(), timeout=15)
    )
