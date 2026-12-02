
from types import SimpleNamespace

from unittest.mock import MagicMock

import pytest

from pydantic import ValidationError

from services.control_plane.policy_registry.service import (
    PolicyService,
    Tenant,
    Agent,
    Tool,
    ModelDeployment
)

from services.control_plane.policy_registry.schemas import (
    PolicyCreate,
    PolicyDecisionRequest
)


@pytest.fixture
def service():

    db = MagicMock()

    service = PolicyService(db)

    service.repository = MagicMock()

    service.repository.get_for_agent.return_value = (
        SimpleNamespace(
            policy_id="incident-policy",
            enabled=True,
            allowed_tools=[
                "search_runbook",
                "restart_service"
            ],
            allowed_models=[
                "azure-gpt-4o-mini"
            ],
            approval_required_tools=[
                "restart_service"
            ],
            max_tool_calls=5
        )
    )

    tenant = SimpleNamespace(
        enabled=True,
        require_human_approval=False,
        max_tool_calls=5
    )

    agent = SimpleNamespace(
        active=True,
        allowed_tools=[
            "search_runbook",
            "restart_service"
        ]
    )

    def get_record(model, identifier):

        if model is Tenant:

            return tenant

        if model is Agent:

            return agent

        if model is Tool:

            return SimpleNamespace(
                approved=True,
                enabled=True,
                risk_level=(
                    "HIGH"
                    if identifier == "restart_service"
                    else "LOW"
                )
            )

        if model is ModelDeployment:

            return SimpleNamespace(
                approved=True,
                enabled=True
            )

    db.get.side_effect = get_record

    return service


def request(resource_type, resource_id):

    return PolicyDecisionRequest(
        tenant_id="it-ops",
        agent_id="incident-agent",
        agent_version="1.0.0",
        resource_type=resource_type,
        resource_id=resource_id
    )


@pytest.mark.parametrize(
    "resource_type, resource_id, expected",
    [
        ("tool", "search_runbook", "ALLOW"),

        ("tool", "restart_service", "HUMAN_APPROVAL"),

        ("tool", "delete_database", "DENY"),

        ("model", "azure-gpt-4o-mini", "ALLOW"),

        ("model", "unknown-model", "DENY")
    ]
)
def test_policy_decisions(
    service,
    resource_type,
    resource_id,
    expected
):

    result = service.evaluate(
        request(resource_type, resource_id)
    )

    assert result.decision == expected


def test_missing_policy(service):

    service.repository.get_for_agent.return_value = None

    result = service.evaluate(
        request("tool", "search_runbook")
    )

    assert result.decision == "DENY"


def test_disabled_policy(service):

    service.repository.get_for_agent.return_value.enabled = False

    result = service.evaluate(
        request("tool", "search_runbook")
    )

    assert result.decision == "DENY"


def test_revoked_model(service):

    original = service.db.get.side_effect

    def get_record(model, identifier):

        if model is ModelDeployment:

            return SimpleNamespace(
                approved=False,
                enabled=True
            )

        return original(model, identifier)

    service.db.get.side_effect = get_record

    result = service.evaluate(
        request("model", "azure-gpt-4o-mini")
    )

    assert result.decision == "DENY"


def test_invalid_approval_configuration():

    with pytest.raises(ValidationError):

        PolicyCreate(
            policy_id="invalid-policy",
            tenant_id="it-ops",
            agent_id="incident-agent",
            agent_version="1.0.0",
            allowed_tools=["search_runbook"],
            allowed_models=["azure-gpt-4o-mini"],
            approval_required_tools=["restart_service"]
        )


def test_invalid_token_limits():

    with pytest.raises(ValidationError):

        PolicyCreate(
            policy_id="invalid-policy",
            tenant_id="it-ops",
            agent_id="incident-agent",
            agent_version="1.0.0",
            allowed_models=["azure-gpt-4o-mini"],
            limits={
                "max_context_tokens": 4096,
                "max_output_tokens": 8192
            }
        )
