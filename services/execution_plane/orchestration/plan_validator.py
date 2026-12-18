from graphlib import TopologicalSorter, CycleError

def validate_plan(steps: list[dict], *, max_steps: int, allowed_agents: set[str]) -> list[str]:
    if not steps or len(steps) > max_steps:
        raise ValueError("Invalid plan size")
    graph = {}
    for step in steps:
        sid = step.get("id")
        if not isinstance(sid, str) or not sid or sid in graph:
            raise ValueError("Invalid or duplicate step ID")
        if step.get("agent") not in allowed_agents:
            raise ValueError("Unauthorized agent")
        deps = step.get("depends_on", [])
        if not isinstance(deps, list) or any(not isinstance(x, str) for x in deps):
            raise ValueError("Invalid dependencies")
        graph[sid] = set(deps)
    if any(not deps.issubset(graph) for deps in graph.values()):
        raise ValueError("Unknown dependency")
    try:
        # Stable insertion order, independent of hash randomization.
        return list(TopologicalSorter({k: sorted(v) for k, v in graph.items()}).static_order())
    except CycleError:
        raise ValueError("Cyclic plan") from None
