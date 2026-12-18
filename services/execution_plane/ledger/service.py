from hashlib import sha256
import json
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from .models import ExecutionOperation, now

def digest(args):
    return sha256(json.dumps(args, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()

def record_intent(db, tenant_id, operation_id, workflow_id, tool_id, args):
    hashed = digest(args)
    db.execute(insert(ExecutionOperation).values(
        tenant_id=tenant_id, operation_id=operation_id, workflow_id=workflow_id,
        tool_id=tool_id, arguments_hash=hashed, status="INTENT",
        created_at=now(), updated_at=now()).on_conflict_do_nothing(
            index_elements=["tenant_id", "operation_id"]))
    row = db.execute(select(ExecutionOperation).where(
        ExecutionOperation.tenant_id == tenant_id,
        ExecutionOperation.operation_id == operation_id).with_for_update()).scalar_one()
    if (row.arguments_hash, row.tool_id, row.workflow_id) != (hashed, tool_id, workflow_id):
        raise ValueError("Operation identifier conflict")
    return row

def record_outcome(row, status, result=None):
    if row.status != "INTENT" or status not in ("SUCCEEDED", "FAILED", "UNKNOWN"):
        raise ValueError("Invalid operation transition")
    row.status, row.result, row.updated_at = status, result, now()
