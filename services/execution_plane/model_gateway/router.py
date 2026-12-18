from fastapi import APIRouter, Depends, HTTPException
from shared.security.authentication import authenticate
from .schemas import ModelRequest, ModelResponse

router = APIRouter(prefix="/runtime/models", tags=["Model Gateway"])

@router.post("/generate", response_model=ModelResponse)
def generate(request: ModelRequest, principal=Depends(authenticate)):
    # Direct caller-supplied agent identity and system messages are unsafe.
    raise HTTPException(403, "Use the governed agent workflow API")
