# Sprint 4 (AG-4) — review prototype
Base: cumulative Sprint 3 security branch. Consolidate that branch into main before release.
## AG-37
Start existing Compose infrastructure and run
`python -m services.execution_plane.durable_execution.worker` beside the API.
POST /runtime/workflows uses authenticated owner-scoped Temporal IDs.
For recovery: start a workflow, stop the worker during a specialist activity, restart it on the same task queue, poll GET /runtime/workflows/{id}. Completed classification is replayed, not invoked again. A partially executed activity may retry, including billable LLM calls. Use a disposable test tenant and mock provider. Legacy Redis IDs are not migrated.
Temporal history contains sanitized requests, results and bounded grant metadata; restrict server access, configure retention/encryption and use TLS/auth before deployment. User grant expiry may terminate a recovered workflow; no token refresh or raw tokens in history. Local SDK/live failure injection required; do not treat this as production-ready.

## AG-38
Validate the existing supervisor-to-specialist plan prior to delegation. The reusable validator rejects unknown dependencies, cycles, duplicate IDs, unknown agents and oversized plans. Existing model/agent registry and OPA still authorize each actual call. Arbitrary user-supplied graph execution is not exposed.

## AG-40
Apply the reviewed migration with the migration owner; grant restricted runtime role SELECT/INSERT/UPDATE on execution_operations. The approval demo records intent with submission and outcome with approval resolution. RLS uses the Sprint 3 tenant transaction context. No raw arguments stored in ledger. Legacy approval records are created on resolution if necessary; external tools remain unsupported.

## AG-39
The unique composite key and row lock serialize concurrent requests. Existing approval authorization runs first; synthetic preview uses execute_once and commits in the same transaction. Repeat approvals remain rejected by the approval API. For real MCP/REST effects, downstream idempotency and UNKNOWN reconciliation are required; do not wrap arbitrary network effects in execute_once. Run concurrent DB integration tests before release.

## AG-41
Temporal controls bounded retries (3 attempts, 1s exponential backoff capped at 8s, activity 60s / total 180s and workflow 300s). LiteLLM retries remain disabled. Authorization, data guard and validation failures are not retried. Timeouts cannot guarantee that remote inference stopped; provider charges may still occur.

## AG-42
Set MODEL_FALLBACKS to a JSON mapping of primary model IDs to approved alternative IDs (default none). Each candidate runs the existing model registry, OPA and token checks. Only transient provider failures trigger fallback; other denials fail closed. Shared Redis deployment cooldown after threshold. Prototype uses timed reopening rather than a dedicated half-open probe, and no automatic cross-region data policy beyond the existing allowlist; configure only equivalent approved deployments.

## AG-43
Set MODEL_TOKEN_RATES_MICROUSD (JSON model ID -> [input, output] integer micro-USD/token, conservatively rounded up); missing prices fail closed. Atomic Lua reserves tenant daily tokens and micro-USD together, then settles known usage once. Ambiguous calls retain estimate. Provider token estimates can be wrong, and Redis loss or failover may lose usage; use persistence, no-eviction and durable billing reconciliation. Counters are UTC daily, not customer-local billing periods.

## AG-44
MAX_WORKFLOW_TOKENS and MAX_WORKFLOW_SECONDS configure conservative workflow-wide reservations and deadline. Model gateway checks effective policy/tenant/platform step limits at each model call; the supervisor flow is a bounded two-step plan. Workflow token reservations are intentionally not refunded across model calls. No general autonomous loop or arbitrary tool graph exists yet; synthetic approval is the sole tool operation. Sync timeout cannot terminate an already-running blocking provider thread; use durable endpoint for recovery.

## AG-45
Atomic Redis ZSET leases enforce tenant and global admission caps, using server time. Both agent execution routes acquire before work; durable terminal cleanup and status polling release leases; ambiguous submissions and failures retain a bounded lease. Workflow timeout + 120s grace guards against worker failure; leases alone cannot fence an external provider that runs past its declared timeout. Shared Temporal queue with capped worker activities is a logical bulkhead, not dedicated tenant compute or fairness scheduling. Test on disposable Redis.

## AG-46
Approval resolution updates the ledger and writes a sanitized event in the same SQL transaction. Grant the restricted runtime role appropriate privileges on execution_outbox and execution_consumed_events. Relay holds a row claim while sending (prototype; short timeout, no long-running external effect). Set EVENT_HUB_CONNECTION_STRING and EVENT_HUB_NAME outside source, then run `python -m services.execution_plane.outbox.worker --tenant YOUR_REGISTERED_TENANT`. Publisher is at-least-once; use consume_once in a consumer's same DB transaction as its effect. Five failed attempts leave the event pending for operator reconciliation. Event Hubs and real consumer integration are not verified.
## Verification
`python -m unittest discover -s tests/sprint4 -v`
Set DATABASE_URL to a disposable DB and SPRINT4_REDIS_URL to a disposable Redis to enable additional tests. SDK/DB integration, migrations against a real database, worker termination, full regression tests, and published-event consumer dedup need live acceptance before merging. No secrets committed. Temporal and Redis must be on trusted restricted networks.
