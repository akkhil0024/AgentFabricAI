from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from shared.database import get_db

from .schemas import ModelRequest, ModelResponse
from .service import ModelGatewayService


router = APIRouter(
    prefix="/runtime/models",
    tags=["Model Gateway"]
)


@router.post(
    "/generate",
    response_model=ModelResponse
)
def generate(
    request: ModelRequest,
    db: Session = Depends(get_db)
):

    return ModelGatewayService(db).generate(
        request
    )