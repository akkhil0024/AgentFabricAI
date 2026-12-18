# Sprint 4 (AG-4) — review prototype
Base: cumulative Sprint 3 security branch. Consolidate that branch into main before release.
## AG-37
Start existing Compose infrastructure and run
`python -m services.execution_plane.durable_execution.worker` beside the API.
POST /runtime/workflows uses authenticated owner-scoped Temporal IDs.
For recovery: start a workflow, stop the worker during a specialist activity, restart it on the same task queue, poll GET /runtime/workflows/{id}. Completed classification is replayed, not invoked again. A partially executed activity may retry, including billable LLM calls. Use a disposable test tenant and mock provider. Legacy Redis IDs are not migrated.
Temporal history contains sanitized requests, results and bounded grant metadata; restrict server access, configure retention/encryption and use TLS/auth before deployment. User grant expiry may terminate a recovered workflow; no token refresh or raw tokens in history. Local SDK/live failure injection required; do not treat this as production-ready.
