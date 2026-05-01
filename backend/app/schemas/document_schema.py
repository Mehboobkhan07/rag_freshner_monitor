from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ChunkRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    version: int
    chunk_index: int
    section_title: str | None = None
    page_number: int | None = None
    text: str
    token_count: int
    freshness_score: float
    is_stale: bool
    created_at: datetime


class DocumentVersionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    version: int
    file_hash: str
    created_at: datetime


class DocumentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    source_type: str | None = None
    source_url: str | None = None
    file_path: str | None = None
    file_hash: str | None = None
    version: int
    status: str
    freshness_score: float
    last_indexed_at: datetime | None = None
    last_checked_at: datetime | None = None
    archived_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class DocumentDetail(DocumentRead):
    versions: list[DocumentVersionRead] = []
    chunks: list[ChunkRead] = []


class DocumentUploadResponse(BaseModel):
    document: DocumentRead
    created_new_document: bool
    created_new_version: bool
    chunks_indexed: int
    message: str
