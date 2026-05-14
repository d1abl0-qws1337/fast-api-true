from pydantic import BaseModel, Field
from typing import Any


class QueryRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=2000)


class QueryResponse(BaseModel):
    answer: str
    sources: list[str] = []
    query: str
    context_used: bool = True


class DocumentUpload(BaseModel):
    text: str = Field(..., min_length=10)
    metadata: dict[str, Any] = {}


class DocumentUploadResponse(BaseModel):
    status: str
    chunks_added: int
    documents_processed: int
    collection_count: int
    document_id: str | None = None


class HealthResponse(BaseModel):
    status: str
    version: str
    chromadb_connected: bool
    model_loaded: bool
    collection_stats: dict[str, Any] = {}
