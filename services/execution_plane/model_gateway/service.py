from time import perf_counter
from shared.security.identity import require_identity
from shared.security.enforcement import authorize, require_allow
from shared.security.guards import sanitize
from shared.security.audit import audit

import litellm
from services.execution_plane.resilience.retry import transient_status, activity_retryable
from services.execution_plane.resilience.circuit import Circuit, model_candidates
from redis import Redis
from redis.exceptions import RedisError

from fastapi import HTTPException
from sqlalchemy.orm import Session

from shared.config import get_settings

from services.control_plane.policy_registry.service import (
    PolicyService
)

from services.control_plane.policy_registry.schemas import (
    PolicyDecisionRequest
)

from services.control_plane.policy_registry.models import (
    AgentPolicy
)

from services.control_plane.resource_registry.repository import (
    ResourceRepository
)

from services.control_plane.resource_registry.models import (
    ModelDeployment
)

from services.control_plane.tenant_registry.models import (
    Tenant
)

from .providers import resolve_provider
from .schemas import ModelRequest, ModelResponse


class ModelGatewayService:

    def __init__(self, db: Session):

        self.db = db

        self.settings = get_settings()

        self.policy_service = PolicyService(db)

        self.model_repository = ResourceRepository(
            db, ModelDeployment
        )

    def generate(self, request: ModelRequest) -> ModelResponse:
        # Every candidate uses the full original registry/OPA/limit checks.
        require_identity(request.tenant_id, request.agent_id, request.agent_version)
        try:
            with Redis.from_url(self.settings.redis_url, socket_timeout=3, socket_connect_timeout=3) as redis:
                for candidate in model_candidates(request.model_id, self.settings.model_fallbacks):
                    circuit = Circuit(redis, candidate, self.settings.circuit_failure_threshold,
                                      self.settings.circuit_cooldown_seconds)
                    if not circuit.available():
                        continue
                    try:
                        result = self._generate(request.model_copy(update={"model_id": candidate}))
                    except HTTPException as exc:
                        if not activity_retryable(exc.status_code, exc.detail):
                            raise
                        circuit.failed()
                        continue
                    circuit.succeeded()
                    if candidate != request.model_id:
                        audit("MODEL_FALLBACK", resource_id=candidate, decision="ALLOW")
                    return result
        except RedisError:
            raise HTTPException(503, "Circuit state unavailable") from None
        raise HTTPException(502, "Transient model provider failure")

    def _generate(
        self,
        request: ModelRequest
    ) -> ModelResponse:

        identity = require_identity(request.tenant_id, request.agent_id, request.agent_version)
        # 1. Evaluate existing AF-007 policy

        decision = self.policy_service.evaluate(
            PolicyDecisionRequest(
                tenant_id=request.tenant_id,
                agent_id=request.agent_id,
                agent_version=request.agent_version,
                resource_type="model",
                resource_id=request.model_id
            )
        )

        if decision.decision != "ALLOW":

            raise HTTPException(
                status_code=403,
                detail=decision.reason
            )

        # 2. Retrieve approved model

        model = self.model_repository.get(
            request.model_id
        )

        if not model or not model.approved or not model.enabled:

            raise HTTPException(
                403,
                "Model unavailable"
            )

        # 3. Retrieve applicable policy and tenant

        policy = self.db.get(
            AgentPolicy,
            decision.policy_id
        )

        tenant = self.db.get(
            Tenant,
            request.tenant_id
        )

        if not policy or not policy.enabled or not tenant or not tenant.enabled:

            raise HTTPException(
                403,
                "Runtime configuration unavailable"
            )

        require_allow(authorize(
            identity, resource_id=model.model_id, approved=model.approved,
            enabled=model.enabled, allowed=policy.allowed_models,
            scope="AgentFabric.Execute", risk="LOW",
            registry_decision=decision.decision,
            max_steps=min(policy.max_agent_steps, tenant.max_agent_steps,
                          self.settings.max_agent_steps),
            max_tool_calls=0,
        ))

        # 4. Determine effective token limits

        max_output = min(
            policy.max_output_tokens,
            model.max_output_tokens
        )

        max_context = min(
            policy.max_context_tokens,
            tenant.max_context_tokens,
            model.max_context_tokens,
            self.settings.max_context_tokens
        )

        if request.max_tokens > max_output:

            raise HTTPException(
                400,
                "Output token limit exceeded"
            )

        messages = [
            {"role": message.role, "content": (
                message.content if message.role == "system" else sanitize(message.content)
            )}
            for message in request.messages
        ]

        # 5. Estimate input token count

        try:

            input_tokens = litellm.token_counter(
                model=model.model_name.split("/")[-1],
                messages=messages
            )

        except Exception:

            raise HTTPException(
                503,
                "Unable to estimate input tokens"
            ) from None

        if input_tokens + request.max_tokens > max_context:

            raise HTTPException(
                400,
                "Context token limit exceeded"
            )

        # 6. Resolve provider configuration

        provider_config = resolve_provider(
            model,
            self.settings
        )

        # 7. Invoke the LLM

        start = perf_counter()

        try:

            response = litellm.completion(
                **provider_config,
                messages=messages,
                max_tokens=request.max_tokens,
                timeout=self.settings.request_timeout_seconds,
                num_retries=0
            )

            content = response.choices[0].message.content

            if content is None:
                raise ValueError("Missing text response")

            usage = getattr(response, "usage", None)

        except Exception as exc:
            retryable = transient_status(getattr(exc, "status_code", None)) or isinstance(
                exc, (litellm.Timeout, litellm.APIConnectionError))
            raise HTTPException(502 if retryable else 424,
                "Transient model provider failure" if retryable else "Model provider invocation failed") from None

        content = sanitize(content)
        audit("MODEL_INVOKED", resource_id=model.model_id, decision="ALLOW")

        # 8. Return normalized response

        return ModelResponse(
            model_id=model.model_id,
            provider=model.provider,
            policy_id=decision.policy_id,
            content=content,
            input_tokens=getattr(
                usage, "prompt_tokens", None
            ),
            output_tokens=getattr(
                usage, "completion_tokens", None
            ),
            total_tokens=getattr(
                usage, "total_tokens", None
            ),
            latency_ms=round(
                (perf_counter() - start) * 1000,
                2
            )
        )