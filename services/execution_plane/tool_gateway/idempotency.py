from services.execution_plane.ledger.service import record_intent, record_outcome

def execute_once(db, tenant_id, operation_id, workflow_id, tool_id, args, effect):
    """Only for effects in this SAME DB transaction, or pure computation.
    Caller must authorize before entering and commit the transaction.
    External I/O is not permitted in this callback.
    """
    row = record_intent(db, tenant_id, operation_id, workflow_id, tool_id, args)
    if row.status == "SUCCEEDED":
        return row.result
    if row.status != "INTENT":
        raise ValueError("Operation is terminal or requires reconciliation")
    result = effect(db)
    record_outcome(row, "SUCCEEDED", result)
    return result
