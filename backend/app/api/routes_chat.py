from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.chat_schema import ChatQuery, ChatResponse
from app.services.chat_service import answer_query


router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("/query", response_model=ChatResponse)
def query(payload: ChatQuery, db: Session = Depends(get_db)):
    return answer_query(db, payload.query, payload.top_k)

