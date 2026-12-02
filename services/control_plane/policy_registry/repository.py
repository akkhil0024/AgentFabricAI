
from sqlalchemy import select

from sqlalchemy.orm import Session

from .models import AgentPolicy

from .schemas import PolicyCreate


class PolicyRepository:

    def __init__(self, db: Session):

        self.db = db


    def create(self, definition: PolicyCreate):

        values = definition.model_dump(
            exclude={"limits"}
        )

        values.update(
            definition.limits.model_dump()
        )

        policy = AgentPolicy(**values)

        self.db.add(policy)

        self.db.flush()

        self.db.refresh(policy)

        return policy


    def get(self, policy_id: str):

        return self.db.get(
            AgentPolicy,
            policy_id
        )


    def get_for_agent(
        self,
        tenant_id: str,
        agent_id: str,
        agent_version: str
    ):

        statement = select(AgentPolicy).where(

            AgentPolicy.tenant_id == tenant_id,

            AgentPolicy.agent_id == agent_id,

            AgentPolicy.agent_version == agent_version
        )

        return self.db.scalars(
            statement
        ).one_or_none()


    def list_all(
        self,
        limit: int = 100,
        offset: int = 0
    ):

        statement = (
            select(AgentPolicy)
            .order_by(AgentPolicy.policy_id)
            .limit(limit)
            .offset(offset)
        )

        return list(
            self.db.scalars(statement).all()
        )


    def deactivate(self, policy: AgentPolicy):

        policy.enabled = False

        self.db.flush()

        self.db.refresh(policy)

        return policy
