
import os
from uuid import uuid4

import pytest

from fastapi.testclient import TestClient

from sqlalchemy import create_engine, delete

from sqlalchemy.engine import make_url

from sqlalchemy.orm import sessionmaker

from shared.database import get_db

from services.control_plane.main import app

from services.control_plane.resource_registry.models import (
    Tool,
    ModelDeployment
)


@pytest.fixture
def client():

    url = os.getenv("TEST_DATABASE_URL")

    if not url:

        pytest.skip("TEST_DATABASE_URL not configured")

    assert make_url(url).database == (
        "agentfabric_resource_test"
    )

    engine = create_engine(url)

    TestSession = sessionmaker(
        bind=engine,
        expire_on_commit=False
    )

    prefix = f"test-{uuid4().hex}-"

    def override_get_db():

        with TestSession() as db:

            yield db

    app.dependency_overrides[get_db] = override_get_db

    try:

        with TestClient(app) as api:

            yield api, prefix

    finally:

        app.dependency_overrides.pop(get_db, None)

        try:

            with TestSession.begin() as db:

                db.execute(
                    delete(Tool).where(
                        Tool.tool_id.startswith(prefix)
                    )
                )

                db.execute(
                    delete(ModelDeployment).where(
                        ModelDeployment.model_id.startswith(prefix)
                    )
                )

        finally:

            engine.dispose()


def tool_payload(tool_id):

    return {
        "tool_id": tool_id,
        "name": "Runbook Search",
        "description": "Search approved runbooks",
        "protocol": "MCP",
        "endpoint": "http://localhost:9000/mcp",
        "risk_level": "LOW"
    }


def model_payload(model_id):

    return {
        "model_id": model_id,
        "provider": "azure_openai",
        "model_name": "gpt-4o-mini",
        "deployment_name": "gpt-4o-mini",
        "endpoint": "https://example.openai.azure.com/",
        "max_context_tokens": 8192,
        "max_output_tokens": 1024
    }


def test_register_tool(client):

    api, prefix = client

    response = api.post(
        "/control/tools",
        json=tool_payload(prefix + "search")
    )

    assert response.status_code == 201

    assert response.json()["approved"] is False


def test_duplicate_tool(client):

    api, prefix = client

    payload = tool_payload(prefix + "duplicate")

    assert api.post(
        "/control/tools", json=payload
    ).status_code == 201

    assert api.post(
        "/control/tools", json=payload
    ).status_code == 409


def test_tool_approval_and_revocation(client):

    api, prefix = client

    tool_id = prefix + "approval"

    assert api.post(
        "/control/tools",
        json=tool_payload(tool_id)
    ).status_code == 201

    for approved in [True, False]:

        response = api.patch(
            f"/control/tools/{tool_id}/approval",
            json={"approved": approved}
        )

        assert response.status_code == 200

        assert response.json()["approved"] is approved


def test_approved_tool_discovery(client):

    api, prefix = client

    tool_id = prefix + "discovery"

    assert api.post(
        "/control/tools",
        json=tool_payload(tool_id)
    ).status_code == 201

    assert api.patch(
        f"/control/tools/{tool_id}/approval",
        json={"approved": True}
    ).status_code == 200

    response = api.get(
        "/control/tools?approved_only=true"
    )

    assert response.status_code == 200

    assert any(
        item["tool_id"] == tool_id
        for item in response.json()
    )

    assert api.patch(
        f"/control/tools/{tool_id}/availability",
        json={"enabled": False}
    ).status_code == 200

    response = api.get(
        "/control/tools?approved_only=true"
    )

    assert all(
        item["tool_id"] != tool_id
        for item in response.json()
    )


def test_invalid_tool_risk(client):

    api, prefix = client

    payload = tool_payload(prefix + "invalid")

    payload["risk_level"] = "UNKNOWN"

    assert api.post(
        "/control/tools",
        json=payload
    ).status_code == 422


def test_register_and_approve_model(client):

    api, prefix = client

    model_id = prefix + "model"

    response = api.post(
        "/control/models",
        json=model_payload(model_id)
    )

    assert response.status_code == 201

    assert response.json()["approved"] is False

    response = api.patch(
        f"/control/models/{model_id}/approval",
        json={"approved": True}
    )

    assert response.status_code == 200

    assert response.json()["approved"] is True


def test_invalid_model_token_limits(client):

    api, prefix = client

    payload = model_payload(prefix + "invalid")

    payload["max_output_tokens"] = 10000

    assert api.post(
        "/control/models",
        json=payload
    ).status_code == 422


def test_registration_cannot_self_approve(client):

    api, prefix = client

    payload = tool_payload(prefix + "approval")

    payload["approved"] = True

    assert api.post(
        "/control/tools",
        json=payload
    ).status_code == 422


def test_unknown_resource(client):

    api, prefix = client

    assert api.get(
        f"/control/tools/{prefix}missing"
    ).status_code == 404
