
import pytest

from fastapi.testclient import TestClient
from pydantic import ValidationError

from services.control_plane.main import app as control_app
from services.execution_plane.main import app as execution_app
from shared.config import Settings


control_client = TestClient(control_app)
execution_client = TestClient(execution_app)


def test_control_plane_health():

    response = control_client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "UP"
    assert response.json()["service"] == "control-plane"


def test_execution_plane_health():

    response = execution_client.get("/health")

    assert response.status_code == 200
    assert response.json()["service"] == "execution-plane"


def test_runtime_limits():

    response = execution_client.get("/runtime/limits")

    assert response.status_code == 200
    assert response.json()["max_agent_steps"] > 0
    assert response.json()["max_context_tokens"] > 0


def test_invalid_configuration():

    with pytest.raises(ValidationError):
        Settings(max_agent_steps=-1)


def test_environment_override(monkeypatch):

    monkeypatch.setenv("MAX_AGENT_STEPS", "20")

    settings = Settings()

    assert settings.max_agent_steps == 20


def test_secret_masking():

    settings = Settings(
        openrouter_api_key="synthetic-test-secret"
    )

    assert "synthetic-test-secret" not in str(settings)
