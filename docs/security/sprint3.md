# Sprint 3 / AG-3 — installation and verification

## Scope
Source changes are based on the retrieved default-branch files in akkhil0024/AgentFabricAI (AG-27–AG-36). Apply on a clean local branch after reviewing changes. **Do not deploy to public production** as-is. Existing Sprint 1 control-plane registries, AF-011 gateway and AF-013/014 orchestration are retained. The raw model route is disabled to prevent direct bypass. Existing Redis records without an owner are intentionally hidden. Admin scope is global platform administration; grant only to designated operators.

## Setup
1. Activate your existing virtual environment; install Sprint 3 dependencies:
   `python -m pip install "PyJWT[crypto]" presidio-analyzer presidio-anonymizer spacy pytest-asyncio fakeredis`.
   Install the model with `python -m spacy download en_core_web_lg`. Confirm Presidio analyzer model compatibility.
2. In Entra register a single-directory v2 resource API and a separate calling client. Expose delegated scopes AgentFabric.Execute, AgentFabric.Approve, AgentFabric.Admin (admin consent/restricted appropriately). Use a delegated access token, not an ID token or client credentials. For local testing obtain tokens through an authorized client using interactive MSAL or a configured client app; never paste tokens into code.
3. Add ENTRA_TENANT_ID, ENTRA_CLIENT_ID (API app ID) and ENTRA_ALLOWED_CLIENT_ID (calling app ID) to ignored .env. Set SECURITY_MEMBERSHIPS_FILE to the trusted local configuration path, default configs/security-memberships.local.yaml. Copy the example, edit an explicit membership per Entra oid. Example placeholder:
   ```yaml
   memberships:
     REPLACE_WITH_REQUESTER_OID:
       tenant_id: registered-application-tenant
       scopes: [AgentFabric.Execute]
       agents: [supervisor, analytics-agent, knowledge-agent, compliance-agent]
     REPLACE_WITH_APPROVER_OID:
       tenant_id: registered-application-tenant
       scopes: [AgentFabric.Approve]
       agents: []
   ```
   Put the distinct platform admin in the map with AgentFabric.Admin; configure another tenant and user for isolation testing. Keep file read-only to the runtime and never commit actual identities.
4. Start existing local Docker Compose infrastructure. The existing OPA 1.0.0 container already mounts the policy directory; restart it after applying patch. Run `docker exec agentfabric-opa opa test /policies -v` (or local `opa test infrastructure/opa/policies -v`).
5. The checked-in migration attaches to the latest migration found in main history (4e8bf55412c5). Confirm with `alembic heads` and review the migration before `alembic upgrade head` using a migration-owner database connection. Existing audit/config schema migrations appear incomplete in the retrieved history; check legacy schema prerequisites first. Back up disposable development database first. Do not autogenerate duplicate revision.
6. Create a distinct PostgreSQL runtime login (NOSUPERUSER NOBYPASSRLS), with password managed outside source control. Grant CONNECT to database, USAGE on schema, appropriate SELECT/INSERT/UPDATE/DELETE on application tables (approval runtime needs SELECT/INSERT/UPDATE; test cleanup DELETE in test DB only), and sequence privileges where necessary. Use separate restricted execution/control-plane users in deployment; migration connection must be separate. Set DATABASE_URL to runtime role before starting services. The new approval service refuses a bypass-RLS role. Existing transactional set_config makes RLS fail closed if tenant context is not set. Scope this migration to new approvals table; do not claim full database isolation.
7. Register supervisor/specialists and model policies as before. Register a Tool with tool_id approval-preview, risk_level HIGH, approved=true, enabled=true, protocol REST, input_schema an empty object. Endpoint is required metadata only: use a local non-routable placeholder (e.g. https://example.invalid/preview), never invoked. Add approval-preview to analytics-agent allowed_tools and tenant agent policy allowed_tools + approval_required_tools. All token and tool limits must be positive. Configure a synthetic demo only.
8. Start control and execution services from repo root:
   ```bash
   python -m uvicorn services.control_plane.main:app --port 8000
   python -m uvicorn services.execution_plane.main:app --port 8001
   ```

## APIs
Use Authorization: Bearer (authorized user access token). POST /runtime/agents/run and POST /runtime/workflows accept {"message":"Analyze campaign performance"}. GET /runtime/workflows/{id} is owner-only. POST /runtime/models/generate is intentionally blocked.
Approval API: POST /runtime/approval-workflows with no body creates a persisted synthetic operation and returns WAITING_FOR_APPROVAL. GET /runtime/approval-workflows/{id} returns status. POST /runtime/approval-workflows/{id}/approve or /reject uses a different authorized human. Approval is exact-args, time-limited to requester token expiry, single use, re-evaluates registry/OPA and membership, and executes the pure preview atomically inside the DB transaction. No external side effect. This separate approval workflow is not a generic pause/resume of arbitrary LLM graphs.

## Tests
```bash
python -m unittest discover -s tests/security -v
python -m pytest tests/ -v
```
Opt-in live tests: on a disposable seeded DB/API only, set SPRINT3_LIVE_TESTS=1, SPRINT3_TEST_API=http://localhost:8001, SPRINT3_REQUESTER_TOKEN, SPRINT3_APPROVER_TOKEN, SPRINT3_OTHER_TENANT_TOKEN. Run `python -m unittest discover -s tests/security -v`. Use distinct users and tenants. Test tokens should be short lived and never committed. Live tests create approval records.

| Story | Implementation | Verification |
|---|---|---|
| AG-27 | authentication.py and runtime routes, admin middleware | JWT unit tests and live missing token |
| AG-28 | identity.py; registry policies constrain resources; child scope/agent narrowed | identity tests |
| AG-29 | sprint3.rego, enforcement.py | decision unit tests and OPA test |
| AG-30 | gateway service and synthetic tool boundary | mocked allow/deny tests; live policy denial before provider pending |
| AG-31 | guards.py and submissions | input test; indirect injection security evaluation pending |
| AG-32 | Presidio model egress/output | failure unit test, opt-in masking test |
| AG-33 | Rego risk and budget rules | OPA test, registered high-risk preview |
| AG-34 | approval routes/service/model and migration | live approve, reject and replay tests |
| AG-35 | owner-scoped Redis and RLS new approvals | unit identity mismatch, live tenant and RLS tests |
| AG-36 | structured security audit, existing control-plane audit, threat model | inspect metadata log, verify no secret/PII |

## Limitations and remaining work
The current implementation is an MVP, not a security certification. No real Entra token, OPA container, Redis, PostgreSQL, external LLM provider, or Presidio model was available in the packaging environment. Existing full repository tests cannot be run from a partial connector snapshot. Real tool/A2A integration, generic human approval/checkpointing for Microsoft Agent Framework, Redis job durability/recovery, revocation checks, distributed budgets, domain PII recognizers, runtime durable audit sink, and RLS for all tenant-owned legacy data are pending. Approval records retain a bounded principal grant snapshot, not access tokens; current membership is checked before approval. No automatic retry of external side effects. Authenticated admin role is global. Existing provider supports Azure OpenAI/OpenRouter; native Foundry provider remains unsupported in retrieved source. Regex is not a security boundary. No real sensitive data in demo. Review dependencies and pin after testing.

## Commit only after verification
```bash
git diff --check
git status
python -m pytest tests/ -v
alembic check
git add shared services migrations configs infrastructure tests docs requirements.txt README.md .gitignore
git diff --cached
git commit -m "AG-3: add governed identity, authorization, guards and approval MVP"
```
No push or Jira update has been performed.
