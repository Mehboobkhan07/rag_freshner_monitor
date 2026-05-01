from pydantic import BaseModel, Field


class ChatQuery(BaseModel):
    query: str = Field(min_length=2)
    top_k: int = Field(default=5, ge=1, le=10)


class ChatSource(BaseModel):
    document_id: str
    document: str
    version: int
    chunk_id: str
    chunk_text: str
    freshness_score: float
    is_stale: bool
    score: float


class ChatResponse(BaseModel):
    answer: str
    sources: list[ChatSource]
    warnings: list[str]

