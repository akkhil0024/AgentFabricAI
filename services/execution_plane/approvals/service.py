from datetime import datetime, timezone
from dataclasses import asdict
from hashlib import sha256
import json
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import text, select
from shared.database import SessionLocal
from shared.config import get_settings
from shared.security.authentication import refresh_principal
from shared.security.identity import Principal, ExecutionIdentity, execution_context
from shared.security.enforcement import authorize
from shared.security.audit import audit
from services.control_plane.policy_registry.service import PolicyService
from services.control_plane.policy_registry.schemas import PolicyDecisionRequest
from services.control_plane.policy_registry.models import AgentPolicy
from services.control_plane.resource_registry.models import Tool
from services.control_plane.tenant_registry.models import Tenant
from .models import Approval
from services.execution_plane.ledger.service import record_intent, record_outcome
from services.execution_plane.tool_gateway.idempotency import execute_once
from services.execution_plane.outbox.service import enqueue

TOOL_ID = "approval-preview"
AGENT = "analytics-agent"
VERSION = "1.0.0"

def digest(args):
    return sha256(json.dumps(args, sort_keys=True, separators=(",", ":")).encode()).hexdigest()

def set_tenant(db, tenant_id):
    # Reject a runtime database role that bypasses RLS.
    bypass = db.execute(text(
        "SELECT rolsuper OR rolbypassrls FROM pg_roles WHERE rolname=current_user"
    )).scalar_one()
    if bypass:
        raise HTTPException(503, "Runtime database role bypasses RLS")
    db.execute(text("SELECT set_config('app.tenant_id', :tenant, true)"),
               {"tenant": tenant_id})

def tool_decision(db, principal, workflow_id):
    if AGENT not in principal.agents:
        raise HTTPException(403, "Agent not permitted")
    identity = ExecutionIdentity(principal, AGENT, VERSION, workflow_id)
    with execution_context(identity):
        decision = PolicyService(db).evaluate(PolicyDecisionRequest(
            tenant_id=principal.tenant_id, agent_id=AGENT,
            agent_version=VERSION, resource_type="tool", resource_id=TOOL_ID))
        policy = db.get(AgentPolicy, decision.policy_id) if decision.policy_id else None
        tenant = db.get(Tenant, principal.tenant_id)
        tool = db.get(Tool, TOOL_ID)
        if not policy or not tenant or not tool or tool.risk_level != "HIGH":
            raise HTTPException(403, "Preview tool not configured")
        return authorize(identity, resource_id=TOOL_ID, approved=tool.approved,
            enabled=tool.enabled, allowed=policy.allowed_tools,
            scope="AgentFabric.Execute", risk=tool.risk_level,
            registry_decision=decision.decision, operation="tool",
            max_steps=min(policy.max_agent_steps, tenant.max_agent_steps,
                          get_settings().max_agent_steps),
            max_tool_calls=min(policy.max_tool_calls, tenant.max_tool_calls,
                               get_settings().max_tool_calls))

def view(row):
    return {"workflow_id": row.workflow_id, "status": row.state,
            "expires_at": row.expires_at.isoformat(), "result": row.result}

def submit(principal: Principal):
    principal.require("AgentFabric.Execute")
    workflow_id = str(uuid4())
    # No external operation, user data or arbitrary arguments are accepted.
    args = {"operation": TOOL_ID, "format": "summary"}
    with SessionLocal.begin() as db:
        set_tenant(db, principal.tenant_id)
        if tool_decision(db, principal, workflow_id) != "APPROVAL":
            raise HTTPException(403, "Preview requires approval policy")
        data = asdict(principal)
        data["scopes"] = sorted(principal.scopes)
        data["agents"] = sorted(principal.agents)
        row = Approval(workflow_id=workflow_id, tenant_id=principal.tenant_id,
                       requested_by=principal.user_id, state="WAITING_FOR_APPROVAL",
                       arguments=args, arguments_hash=digest(args), identity=data,
                       expires_at=datetime.fromtimestamp(principal.expires_at, timezone.utc))
        db.add(row)
        record_intent(db, principal.tenant_id, workflow_id, workflow_id, TOOL_ID, args)
        audit("APPROVAL_REQUESTED", tenant_id=principal.tenant_id,
              user_id=principal.user_id, workflow_id=workflow_id, resource_id=TOOL_ID)
        return view(row)

def retrieve(principal, workflow_id):
    with SessionLocal.begin() as db:
        set_tenant(db, principal.tenant_id)
        row = db.get(Approval, workflow_id)
        if not row or row.tenant_id != principal.tenant_id or (row.requested_by != principal.user_id
                       and "AgentFabric.Approve" not in principal.scopes):
            raise HTTPException(404, "Workflow not found")
        if row.requested_by == principal.user_id:
            principal.require("AgentFabric.Execute")
        else:
            principal.require("AgentFabric.Approve")
        return view(row)

def decide(principal, workflow_id, approved):
    principal.require("AgentFabric.Approve")
    with SessionLocal.begin() as db:
        set_tenant(db, principal.tenant_id)
        row = db.execute(select(Approval).where(
            Approval.workflow_id == workflow_id).with_for_update()).scalar_one_or_none()
        if not row or row.tenant_id != principal.tenant_id:
            raise HTTPException(404, "Workflow not found")
        if row.requested_by == principal.user_id:
            raise HTTPException(403, "Self-approval forbidden")
        if row.state != "WAITING_FOR_APPROVAL":
            raise HTTPException(409, "Workflow already resolved")
        if row.expires_at <= datetime.now(timezone.utc):
            row.state = "EXPIRED"
        elif not approved:
            row.state = "REJECTED"
        else:
            try:
                data = dict(row.identity)
                data["scopes"] = frozenset(data["scopes"])
                data["agents"] = frozenset(data["agents"])
                original = refresh_principal(Principal(**data))
                if (original.tenant_id != principal.tenant_id
                        or original.user_id != row.requested_by
                        or digest(row.arguments) != row.arguments_hash
                        or row.arguments != {"operation": TOOL_ID, "format": "summary"}
                        or tool_decision(db, original, workflow_id) != "APPROVAL"):
                    raise HTTPException(403, "Approval no longer valid")
                # Atomic, deterministic, side-effect-free demo checkpoint.
                # Actual external tools need a transactional outbox/idempotency ledger.
                row.result = execute_once(db, principal.tenant_id, workflow_id, workflow_id,
                                          TOOL_ID, row.arguments,
                                          lambda _: {"preview": "Approved synthetic campaign summary"})
                row.state = "COMPLETED"
                row.approved_by = principal.user_id
            except HTTPException:
                row.state = "FAILED"
        operation = record_intent(db, principal.tenant_id, workflow_id, workflow_id, TOOL_ID, row.arguments)
        if operation.status == "INTENT":
            record_outcome(operation, "FAILED", row.result)
        enqueue(db, principal.tenant_id, workflow_id, "approval.resolved",
                {"workflow_id":workflow_id,"status":row.state})
        audit("APPROVAL_RESOLVED", tenant_id=principal.tenant_id,
              user_id=principal.user_id, workflow_id=workflow_id,
              resource_id=TOOL_ID, decision=row.state)
        return view(row)
