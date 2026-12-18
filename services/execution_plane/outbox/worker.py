"""Service operator supplies a trusted tenant ID; no public endpoint."""
import argparse
import time
from shared.database import SessionLocal
from services.execution_plane.approvals.service import set_tenant
from .publisher import EventHubsPublisher
from .service import publish_one

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--tenant", required=True)
    args = parser.parse_args()
    publisher = EventHubsPublisher()
    try:
        while True:
            with SessionLocal.begin() as db:
                set_tenant(db,args.tenant)
                sent = publish_one(db,args.tenant,publisher)
            if not sent:
                time.sleep(2)
    finally:
        publisher.close()

if __name__ == "__main__":
    main()
