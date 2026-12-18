package agentfabric.sprint3

import rego.v1

default decision := "DENY"

authorized if {
    input.resource.approved == true
    input.resource.enabled == true
    input.resource.id in input.allowed_resources
    input.required_scope in input.identity.scopes
    input.identity.depth <= 1
    input.steps < input.max_steps
    input.operation == "model"
    input.resource.risk == "LOW"
}

authorized if {
    input.resource.approved == true
    input.resource.enabled == true
    input.resource.id in input.allowed_resources
    input.required_scope in input.identity.scopes
    input.identity.depth <= 1
    input.steps < input.max_steps
    input.tool_calls < input.max_tool_calls
    input.operation == "tool"
    input.resource.risk in {"LOW", "MEDIUM", "HIGH"}
}
decision := "APPROVAL" if {
    authorized
    input.resource.risk == "HIGH"
}
decision := "ALLOW" if {
    authorized
    input.resource.risk != "HIGH"
}
