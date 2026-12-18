from contextvars import ContextVar
from contextlib import contextmanager
from dataclasses import dataclass
from time import time
from fastapi import HTTPException

@dataclass(frozen=True)
class Principal:
    user_id: str
    tenant_id: str
    scopes: frozenset[str]
    expires_at: int
    agents: frozenset[str]

    def require(self, scope: str):
        if self.expires_at <= time():
            raise HTTPException(401, "Identity expired")
        if scope not in self.scopes:
            raise HTTPException(403, "Permission denied")

@dataclass(frozen=True)
class ExecutionIdentity:
    principal: Principal
    agent_id: str
    version: str
    workflow_id: str
    depth: int = 0
    steps: int = 0

    def delegate(self, agent_id: str, version: str):
        self.principal.require("AgentFabric.Execute")
        if self.depth != 0 or agent_id not in self.principal.agents:
            raise HTTPException(403, "Delegation denied")
        narrowed = Principal(self.principal.user_id, self.principal.tenant_id,
                             self.principal.scopes & {"AgentFabric.Execute"},
                             self.principal.expires_at, frozenset({agent_id}))
        return ExecutionIdentity(narrowed, agent_id, version,
                                 self.workflow_id, self.depth + 1, self.steps + 1)

current_identity: ContextVar[ExecutionIdentity | None] = ContextVar(
    "execution_identity", default=None
)

@contextmanager
def execution_context(identity: ExecutionIdentity):
    token = current_identity.set(identity)
    try:
        yield
    finally:
        current_identity.reset(token)

def require_identity(tenant_id: str, agent_id: str, version: str):
    identity = current_identity.get()
    if (identity is None or identity.principal.tenant_id != tenant_id
            or identity.agent_id != agent_id or identity.version != version
            or agent_id not in identity.principal.agents):
        raise HTTPException(403, "Execution identity mismatch")
    identity.principal.require("AgentFabric.Execute")
    return identity
