# AgentFabric AI — Azure Edition

An enterprise Agentic AI reference platform designed for secure, governed, scalable and resilient multi-agent execution.

## Architecture

- **Control Plane:** Agent registry, tenant configuration, tool registry and model policies.
- **Execution Plane:** Agent orchestration, model invocation, MCP integration and durable workflows.
- **Shared Libraries:** Configuration, contracts, logging and security.
- **Infrastructure:** PostgreSQL, Redis, Temporal, OPA and Azure Kubernetes Service.

## Technology Stack

Python, FastAPI, Pydantic, PostgreSQL, SQLAlchemy, Alembic, Docker, Microsoft Foundry, Azure AKS and Terraform.

## Local Setup

1. Create and activate a Python virtual environment.
2. Install dependencies using `pip install -r requirements.lock.txt`.
3. Copy `.env.example` to `.env`.
4. Start the control plane using `python -m uvicorn services.control_plane.main:app --port 8000`.
5. Start the execution plane using `python -m uvicorn services.execution_plane.main:app --port 8001`.

## Testing

Execute `python -m pytest tests/ -v`.

## Current Milestone

AF-001: Platform repository initialization and shared configuration.

## Current Limitations

- Authentication and authorization are not implemented.
- Database connectivity and migrations are pending.
- Runtime limits are configured but not enforced.
- Health endpoints indicate process availability only.
- Azure deployment and managed secret integration are pending.
- This is a production-oriented reference implementation, not a production-certified platform.


## Local Infrastructure — AF-002

AgentFabric AI uses Docker Compose to provision its local infrastructure.

| Component | Port | Responsibility |
|---|---:|---|
| PostgreSQL | 5432 | Durable platform metadata |
| Redis | 6379 | Cache and runtime state |
| OPA | 8181 | Policy decision engine |
| Temporal | 7233 | Durable workflow orchestration |
| Temporal UI | 8080 | Workflow visualization |

### Start infrastructure

```bash
docker compose --env-file .env -f infrastructure/docker/compose.yaml up -d
```

### Run integration tests

```bash
python -m pytest tests/integration/ -v
```

### Stop infrastructure

```bash
docker compose --env-file .env -f infrastructure/docker/compose.yaml down
```

### Current limitations

- Single-node local infrastructure without high availability.
- PostgreSQL is shared between the platform and Temporal.
- Redis authentication and service-to-service TLS are not configured.
- OPA uses a demonstration policy with simulated identity inputs.
- Temporal auto-setup is intended for local development.
- Database application schemas and Alembic migrations are pending.
- Azure Key Vault and workload identity integration are pending.
- Local credentials must not be committed to Git.