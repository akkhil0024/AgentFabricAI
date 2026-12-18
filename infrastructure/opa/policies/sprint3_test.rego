package agentfabric.sprint3

import rego.v1

base := {
 "identity": {"tenant_id": "demo", "scopes": ["AgentFabric.Execute"], "depth": 0},
 "resource": {"id": "preview", "approved": true, "enabled": true, "risk": "HIGH"},
 "allowed_resources": ["preview"], "required_scope": "AgentFabric.Execute",
 "steps": 0, "max_steps": 2, "tool_calls": 0, "max_tool_calls": 1, "operation": "tool"
}
test_approval if {
 decision == "APPROVAL" with input as base
}
test_deny_unknown if {
 decision == "DENY" with input as object.union(base, {"allowed_resources": []})
}
test_allow_low if {
 arg := object.union(base, {"resource": object.union(base.resource, {"risk": "LOW"})})
 decision == "ALLOW" with input as arg
}
