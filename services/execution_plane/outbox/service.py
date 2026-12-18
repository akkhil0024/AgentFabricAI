from datetime import datetime, timezone
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from .models import OutboxEvent, ConsumedEvent
from .identity import event_id

def enqueue(db, tenant, operation, kind, payload):
    db.execute(insert(OutboxEvent).values(tenant_id=tenant, event_id=event_id(tenant,operation,kind),
        event_type=kind, payload=payload, attempts=0, created_at=datetime.now(timezone.utc)
        ).on_conflict_do_nothing(index_elements=["tenant_id","event_id"]))

def publish_one(db, tenant, publisher, max_attempts=5):
    row = db.execute(select(OutboxEvent).where(OutboxEvent.tenant_id==tenant,
        OutboxEvent.published_at.is_(None), OutboxEvent.attempts<max_attempts
        ).order_by(OutboxEvent.created_at).limit(1).with_for_update(skip_locked=True)).scalar_one_or_none()
    if row is None:
        return False
    row.attempts += 1
    try:
        publisher.publish({"event_id":row.event_id,"tenant_id":row.tenant_id,
                           "event_type":row.event_type,"payload":row.payload})
    except Exception:
        return False  # persist attempt in caller transaction
    row.published_at = datetime.now(timezone.utc)
    return True

def consume_once(db, tenant, consumer, event, effect):
    if tenant != event["tenant_id"]:
        raise ValueError("Tenant mismatch")
    inserted = db.execute(insert(ConsumedEvent).values(tenant_id=tenant, consumer=consumer,
        event_id=event["event_id"]).on_conflict_do_nothing().returning(ConsumedEvent.event_id)).scalar_one_or_none()
    if inserted is None:
        return False
    effect(db,event)  # local transactional effect only
    return True
