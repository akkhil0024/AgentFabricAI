import logging
import json
from datetime import datetime, timezone
from .identity import current_identity

logger = logging.getLogger("agentfabric.security")

def audit(event: str, *, tenant_id=None, user_id=None, workflow_id=None,
          resource_id=None, decision=None):
    identity = current_identity.get()
    if identity:
        tenant_id = identity.principal.tenant_id
        user_id = identity.principal.user_id
        workflow_id = identity.workflow_id
    logger.warning(json.dumps({
        "event": event, "at": datetime.now(timezone.utc).isoformat(),
        "tenant_id": tenant_id, "user_id": user_id,
        "agent_id": identity.agent_id if identity else None,
        "workflow_id": workflow_id, "resource_id": resource_id,
        "decision": decision,
    }))
