# Sprint 3 threat model (reference MVP)
Assets: authenticated identities, tenant configuration, prompts, model deployments, workflow results, approvals, credentials. Boundaries: browser/API, API/Entra JWKS, runtime/OPA, runtime/Redis, runtime/PostgreSQL, gateway/provider. Registry and membership file are trusted administrative inputs. Model output and user text are not.

| Threat | Control | Residual risk |
|---|---|---|
| Forged or wrong-audience JWT | RS256, issuer, audience, exp, tenant, client and delegated scope validation | Entra compromise, revocation not instantly checked |
| Confused deputy | Context-local agent identity, explicit grants, registry and OPA intersection | No workload identity or external token exchange |
| Prompt injection | Baseline input patterns, typed routing, deterministic PEP | Novel/indirect injection; no arbitrary tool execution provided |
| PII exposure | Presidio before model egress and result return | False negatives; custom domain recognizers required |
| Cross-tenant reads | Owner-scoped Redis lookup; RLS approval table, application tenant map | Shared DB registry, Redis service identity, other data stores need independent isolation |
| Approval replay | Row locking, terminal state, exact argument hash, distinct human approver, policy recheck | No external side effects or recovery ledger implemented |
| Resource exhaustion | Per-workflow one-hop graph, gateway token limits, OPA counters | Distributed quotas/concurrency and durable execution pending |
| Audit tampering | Existing control-plane audit; structured runtime metadata logs | Runtime logs require protected external sink and retention |
| Tool/SSRF | Fixed local synthetic preview, model provider existing fixed endpoint rules | Real MCP/A2A adapter requires endpoint allowlists, secure transport and independent authorization |

Audit operations: authentication failure, delegation, policy decisions, model invocation, input detection, redaction, approval creation/resolution. Never log raw token, input, result or tool args. Restrict audit logs, configure access/retention, and assess runtime telemetry (including LiteLLM/provider logs) before sensitive-data use.
