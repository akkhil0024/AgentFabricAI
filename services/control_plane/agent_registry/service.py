
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from .repository import AgentRepository
from .schemas import AgentCreate


class AgentNotFoundError(Exception):
    pass


class DuplicateAgentVersionError(Exception):
    pass


class AgentRegistryService:

    def __init__(self, db: Session):

        self.db = db

        self.repository = AgentRepository(db)


    def register(self, definition: AgentCreate):

        try:

            agent = self.repository.create(
                definition
            )

            self.db.commit()

            return agent

        except IntegrityError as exc:

            self.db.rollback()

            if getattr(
                exc.orig, "sqlstate", None
            ) == "23505":

                raise DuplicateAgentVersionError(
                    "Agent version already exists"
                ) from exc

            raise

        except Exception:

            self.db.rollback()

            raise


    def get(self, agent_id: str, version: str):

        agent = self.repository.get(
            agent_id,
            version
        )

        if agent is None:

            raise AgentNotFoundError(
                "Agent version not found"
            )

        return agent


    def list_versions(
        self,
        agent_id: str,
        active_only: bool = False
    ):

        return self.repository.list_versions(
            agent_id,
            active_only
        )


    def deactivate(
        self,
        agent_id: str,
        version: str
    ):

        try:

            agent = self.repository.deactivate(
                agent_id,
                version
            )

            if agent is None:

                raise AgentNotFoundError(
                    "Agent version not found"
                )

            self.db.commit()

            return agent

        except Exception:

            self.db.rollback()

            raise



def register(self, definition):

    try:

        agent = self.repository.create(
            definition
        )

        AuditService(self.db).record(

            event_type=(
                AuditEventType.AGENT_REGISTERED
            ),

            resource_type="agent",

            resource_id=(
                f"{agent.agent_id}:{agent.version}"
            ),

            new_state={

                "agent_id": agent.agent_id,

                "version": agent.version,

                "name": agent.name,

                "model_name": agent.model_name,

                "capabilities": agent.capabilities,

                "allowed_tools": agent.allowed_tools,

                "active": agent.active
            }
        )

        self.db.commit()

        return agent

    except Exception:

        self.db.rollback()

        raise
