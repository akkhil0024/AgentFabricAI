"""Serializable, bounded grants; never serialize a bearer token."""
from hashlib import sha256
import json

def scoped_id(tenant: str, owner: str, workflow_id: str) -> str:
    scope = sha256(json.dumps([tenant, owner], separators=(",", ":")).encode()).hexdigest()
    return f"agentfabric-{scope}-{workflow_id}"

def grant(principal):
    return {"tenant_id": principal.tenant_id, "user_id": principal.user_id,
            "agents": sorted(principal.agents), "scopes": sorted(principal.scopes),
            "expires_at": principal.expires_at}
