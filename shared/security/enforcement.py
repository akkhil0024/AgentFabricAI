import httpx
from fastapi import HTTPException
from shared.config import get_settings
from .audit import audit

def evaluate_opa(payload: dict):
    try:
        response = httpx.post(
            get_settings().opa_url.rstrip("/") + "/v1/data/agentfabric/sprint3/decision",
            json={"input": payload}, timeout=3)
        response.raise_for_status()
        decision = response.json()["result"]
        if decision in ("ALLOW", "DENY", "APPROVAL"):
            return decision
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        pass
    return "DENY"

def combine(registry: str, opa: str):
    states = {"ALLOW", "DENY", "APPROVAL", "HUMAN_APPROVAL"}
    if registry not in states or opa not in states or "DENY" in (registry, opa):
        return "DENY"
    if registry == opa == "ALLOW":
        return "ALLOW"
    return "APPROVAL"

def authorize(identity, *, resource_id, approved, enabled, allowed, scope,
              risk, registry_decision, max_steps, max_tool_calls, tool_calls=0,
              operation="model"):
    identity.principal.require(scope)
    result = combine(registry_decision, evaluate_opa({
        "identity": {"tenant_id": identity.principal.tenant_id,
                     "scopes": sorted(identity.principal.scopes),
                     "agent_id": identity.agent_id, "depth": identity.depth},
        "resource": {"id": resource_id, "approved": approved, "enabled": enabled,
                     "risk": risk},
        "allowed_resources": allowed, "required_scope": scope,
        "steps": identity.steps, "max_steps": max_steps,
        "tool_calls": tool_calls, "max_tool_calls": max_tool_calls,
        "operation": operation,
    }))
    audit("POLICY_DECISION", resource_id=resource_id, decision=result)
    return result

def require_allow(decision):
    if decision != "ALLOW":
        raise HTTPException(403, "Operation not authorized")
