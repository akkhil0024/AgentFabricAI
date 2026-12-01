
from datetime import datetime, timezone

from sqlalchemy import select, update, func
from sqlalchemy.orm import Session

from .models import Agent
from .schemas import AgentCreate


class AgentRepository:

    def __init__(self, db: Session):

        self.db = db


    def create(self, definition: AgentCreate):

        agent = Agent(
            **definition.model_dump()
        )

        self.db.add(agent)

        self.db.flush()

        self.db.refresh(agent)

        return agent


    def get(self, agent_id: str, version: str):

        return self.db.get(
            Agent,
            (agent_id, version)
        )


    def list_versions(
        self,
        agent_id: str,
        active_only: bool = False
    ):

        statement = select(Agent).where(
            Agent.agent_id == agent_id
        )

        if active_only:

            statement = statement.where(
                Agent.active.is_(True)
            )

        statement = statement.order_by(
            Agent.created_at.desc(),
            Agent.version.desc()
        )

        return list(
            self.db.scalars(statement).all()
        )


    def deactivate(
        self,
        agent_id: str,
        version: str
    ):

        statement = (
            update(Agent)
            .where(
                Agent.agent_id == agent_id,
                Agent.version == version
            )
            .values(
                active=False,
                deactivated_at=func.coalesce(
                    Agent.deactivated_at,
                    datetime.now(timezone.utc)
                )
            )
            .returning(Agent)
        )

        return self.db.scalars(
            statement
        ).one_or_none()
