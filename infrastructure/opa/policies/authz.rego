package agentfabric.authz

import rego.v1

default allow:= false

allow if {
    input.role=="platform_admin"
input.action == "register_agent"
}

allow if {
    input.role == "agent"
    input.action == "read_runbook"
}