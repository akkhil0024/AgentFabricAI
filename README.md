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
