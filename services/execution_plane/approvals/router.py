from uuid import UUID
from fastapi import APIRouter, Depends
from shared.security.authentication import authenticate
from .service import submit, retrieve, decide

router = APIRouter(prefix="/runtime/approval-workflows", tags=["Approval workflows"])

@router.post("", status_code=202)
def create(principal=Depends(authenticate)):
    return submit(principal)

@router.get("/{workflow_id}")
def status(workflow_id: UUID, principal=Depends(authenticate)):
    return retrieve(principal, str(workflow_id))

@router.post("/{workflow_id}/approve")
def approve(workflow_id: UUID, principal=Depends(authenticate)):
    return decide(principal, str(workflow_id), True)

@router.post("/{workflow_id}/reject")
def reject(workflow_id: UUID, principal=Depends(authenticate)):
    return decide(principal, str(workflow_id), False)
