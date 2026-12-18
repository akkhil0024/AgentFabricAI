from pydantic import ValidationError
from .schemas import RoutingDecision
from .gateway_adapter import invoke_agent


def classify_request(
    tenant_id: str,
    message: str
) -> RoutingDecision:

    content = invoke_agent(
        tenant_id=tenant_id,
        agent_id="supervisor",
        version="1.0.0",
        message=message,
        max_tokens=128
    )

    try:
        return RoutingDecision.model_validate_json(content)

    except ValidationError:
        return RoutingDecision(
            target_agent="clarification",
            reason="Invalid routing decision"
        )