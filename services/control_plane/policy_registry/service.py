
from fastapi import HTTPException

from sqlalchemy.exc import IntegrityError

from sqlalchemy.orm import Session

from shared.config import get_settings

from services.control_plane.agent_registry.models import (
    Agent
)

from services.control_plane.tenant_registry.models import (
    Tenant
)

from services.control_plane.resource_registry.models import (
    Tool,
    ModelDeployment
)

from .repository import PolicyRepository

from .schemas import (
    PolicyCreate,
    PolicyDecisionRequest,
    PolicyDecisionResponse
)


class PolicyService:

    def __init__(self, db: Session):

        self.db = db

        self.repository = PolicyRepository(db)


    def reject(self, reason: str):

        raise HTTPException(
            status_code=422,
            detail=reason
        )


    def validate(self, definition: PolicyCreate):

        tenant = self.db.get(
            Tenant,
            definition.tenant_id
        )

        if not tenant or not tenant.enabled:

            self.reject(
                "Tenant missing or disabled"
            )

        agent = self.db.get(
            Agent,
            (
                definition.agent_id,
                definition.agent_version
            )
        )

        if not agent or not agent.active:

            self.reject(
                "Agent version missing or inactive"
            )

        if not set(definition.allowed_tools).issubset(
            agent.allowed_tools
        ):

            self.reject(
                "Policy exceeds agent tool capabilities"
            )

        if agent.model_name not in definition.allowed_models:

            self.reject(
                "Primary agent model is not allowed"
            )

        for tool_id in definition.allowed_tools:

            tool = self.db.get(Tool, tool_id)

            if not tool or not tool.approved or not tool.enabled:

                self.reject(
                    f"Tool unavailable: {tool_id}"
                )

            requires_approval = (
                tenant.require_human_approval
                or tool.risk_level in {"HIGH", "CRITICAL"}
            )

            if requires_approval and (
                tool_id not in definition.approval_required_tools
            ):

                self.reject(
                    f"Human approval required: {tool_id}"
                )

        for model_id in definition.allowed_models:

            model = self.db.get(
                ModelDeployment,
                model_id
            )

            if not model or not model.approved or not model.enabled:

                self.reject(
                    f"Model unavailable: {model_id}"
                )

            if (
                definition.limits.max_context_tokens
                > model.max_context_tokens
            ):

                self.reject(
                    f"Context limit exceeds model: {model_id}"
                )

            if (
                definition.limits.max_output_tokens
                > model.max_output_tokens
            ):

                self.reject(
                    f"Output limit exceeds model: {model_id}"
                )

        settings = get_settings()

        limits = definition.limits

        if limits.max_agent_steps > min(
            tenant.max_agent_steps,
            settings.max_agent_steps
        ):

            self.reject(
                "Agent step limit exceeds permitted limit"
            )

        if limits.max_tool_calls > min(
            tenant.max_tool_calls,
            settings.max_tool_calls
        ):

            self.reject(
                "Tool call limit exceeds permitted limit"
            )

        if limits.max_context_tokens > min(
            tenant.max_context_tokens,
            settings.max_context_tokens
        ):

            self.reject(
                "Context limit exceeds permitted limit"
            )


    def create(self, definition: PolicyCreate):

        try:

            self.validate(definition)

            policy = self.repository.create(
                definition
            )

            self.db.commit()

            return policy

        except IntegrityError as exc:

            self.db.rollback()

            if getattr(
                exc.orig, "sqlstate", None
            ) == "23505":

                raise HTTPException(
                    status_code=409,
                    detail="Policy already exists"
                ) from exc

            raise

        except Exception:

            self.db.rollback()

            raise


    def get(self, policy_id: str):

        policy = self.repository.get(policy_id)

        if not policy:

            raise HTTPException(
                status_code=404,
                detail="Policy not found"
            )

        return policy


    def deactivate(self, policy_id: str):

        try:

            policy = self.get(policy_id)

            policy = self.repository.deactivate(
                policy
            )

            self.db.commit()

            return policy

        except Exception:

            self.db.rollback()

            raise


    def evaluate(self, request: PolicyDecisionRequest):

        policy = self.repository.get_for_agent(
            request.tenant_id,
            request.agent_id,
            request.agent_version
        )

        def result(decision, reason):

            return PolicyDecisionResponse(
                decision=decision,
                reason=reason,
                policy_id=(
                    policy.policy_id
                    if policy else None
                )
            )

        if not policy or not policy.enabled:

            return result(
                "DENY",
                "No enabled policy"
            )

        tenant = self.db.get(
            Tenant,
            request.tenant_id
        )

        agent = self.db.get(
            Agent,
            (
                request.agent_id,
                request.agent_version
            )
        )

        if not tenant or not tenant.enabled:

            return result(
                "DENY",
                "Tenant unavailable"
            )

        if not agent or not agent.active:

            return result(
                "DENY",
                "Agent unavailable"
            )

        if request.resource_type == "tool":

            if (
                request.resource_id not in policy.allowed_tools
                or request.resource_id not in agent.allowed_tools
            ):

                return result(
                    "DENY",
                    "Tool not permitted"
                )

            if min(
                policy.max_tool_calls,
                tenant.max_tool_calls,
                get_settings().max_tool_calls
            ) == 0:

                return result(
                    "DENY",
                    "Tool execution disabled by limits"
                )

            tool = self.db.get(
                Tool,
                request.resource_id
            )

            if not tool or not tool.approved or not tool.enabled:

                return result(
                    "DENY",
                    "Tool unavailable"
                )

            if (
                request.resource_id in policy.approval_required_tools
                or tenant.require_human_approval
                or tool.risk_level in {"HIGH", "CRITICAL"}
            ):

                return result(
                    "HUMAN_APPROVAL",
                    "Human approval required"
                )

        else:

            if request.resource_id not in policy.allowed_models:

                return result(
                    "DENY",
                    "Model not permitted"
                )

            model = self.db.get(
                ModelDeployment,
                request.resource_id
            )

            if not model or not model.approved or not model.enabled:

                return result(
                    "DENY",
                    "Model unavailable"
                )

        return result(
            "ALLOW",
            "Resource permitted by current policy"
        )
