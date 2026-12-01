
import pytest

from uuid import uuid4

from fastapi.testclient import TestClient

from sqlalchemy import create_engine, delete
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from shared.config import get_settings
from shared.database import Base, get_db

from services.control_plane.main import app

from services.control_plane.agent_registry.models import Agent


settings = get_settings()

test_url = make_url(
    settings.database_url.get_secret_value()
).set(database="agentfabric_test")


test_engine = create_engine(test_url)

TestSession = sessionmaker(
    bind=test_engine,
    expire_on_commit=False
)


@pytest.fixture(scope="module")
def client():

    Base.metadata.create_all(test_engine)

    def override_get_db():

        with TestSession() as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db

    try:

        # Requests use the test database.
        # No application lifespan is started here.

        yield TestClient(app)

    finally:

        app.dependency_overrides.pop(get_db, None)

        test_engine.dispose()


@pytest.fixture
def payload():

    agent_id = f"test-{uuid4().hex}"

    definition = {
        "agent_id": agent_id,
        "version": "1.0.0",
        "name": "Test Agent",
        "description": "Test registry operations",
        "capabilities": ["incident_analysis"],
        "allowed_tools": ["search_runbook"],
        "system_prompt": "Analyze incidents",
        "model_name": "gpt-4o-mini"
    }

    yield definition

    with TestSession.begin() as db:

        db.execute(
            delete(Agent).where(
                Agent.agent_id == agent_id
            )
        )


def test_register_agent(client, payload):

    response = client.post(
        "/agents",
        json=payload
    )

    assert response.status_code == 201

    assert response.json()["active"] is True


def test_duplicate_version(client, payload):

    client.post("/agents", json=payload)

    response = client.post(
        "/agents",
        json=payload
    )

    assert response.status_code == 409


def test_multiple_versions(client, payload):

    client.post("/agents", json=payload)

    second = {
        **payload,
        "version": "1.1.0"
    }

    response = client.post(
        "/agents",
        json=second
    )

    assert response.status_code == 201

    agent_id = payload["agent_id"]

    result = client.get(
        f"/agents/{agent_id}/versions"
    )

    assert len(result.json()) == 2


def test_retrieve_agent(client, payload):

    client.post("/agents", json=payload)

    agent_id = payload["agent_id"]

    response = client.get(
        f"/agents/{agent_id}/versions/1.0.0"
    )

    assert response.status_code == 200

    assert response.json()["version"] == "1.0.0"


def test_deactivate_agent(client, payload):

    client.post("/agents", json=payload)

    agent_id = payload["agent_id"]

    response = client.patch(
        f"/agents/{agent_id}/versions/1.0.0/deactivate"
    )

    assert response.status_code == 200

    assert response.json()["active"] is False


def test_deactivation_is_idempotent(client, payload):

    client.post("/agents", json=payload)

    agent_id = payload["agent_id"]

    url = (
        f"/agents/{agent_id}"
        "/versions/1.0.0/deactivate"
    )

    first = client.patch(url)

    second = client.patch(url)

    assert first.status_code == 200

    assert second.status_code == 200

    assert (
        first.json()["deactivated_at"]
        == second.json()["deactivated_at"]
    )


def test_active_versions_filter(client, payload):

    client.post("/agents", json=payload)

    client.post(
        "/agents",
        json={**payload, "version": "1.1.0"}
    )

    agent_id = payload["agent_id"]

    client.patch(
        f"/agents/{agent_id}/versions/1.0.0/deactivate"
    )

    response = client.get(
        f"/agents/{agent_id}/versions",
        params={"active_only": True}
    )

    assert response.status_code == 200

    assert len(response.json()) == 1

    assert response.json()[0]["version"] == "1.1.0"


def test_agent_not_found(client):

    response = client.get(
        f"/agents/missing-{uuid4().hex}/versions/1.0.0"
    )

    assert response.status_code == 404


def test_invalid_version(client, payload):

    payload["version"] = "invalid-version"

    response = client.post(
        "/agents",
        json=payload
    )

    assert response.status_code == 422
