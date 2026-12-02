
from pathlib import Path

import yaml

from shared.database import SessionLocal

from services.control_plane.policy_registry.schemas import (
    PolicyCreate
)

from services.control_plane.policy_registry.service import (
    PolicyService
)


def seed_policies():

    path = (
        Path(__file__).resolve().parents[1]
        / "configs"
        / "agent_policies.yaml"
    )

    with path.open() as file:

        configuration = yaml.safe_load(file)

    with SessionLocal() as db:

        service = PolicyService(db)

        for item in configuration["policies"]:

            definition = PolicyCreate.model_validate(
                item
            )

            existing = service.repository.get(
                definition.policy_id
            )

            if existing:

                print(
                    f"Already registered: {definition.policy_id}"
                )

                continue

            service.create(definition)

            print(
                f"Published: {definition.policy_id}"
            )


if __name__ == "__main__":

    seed_policies()
