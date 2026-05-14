import time
import os
from contextlib import asynccontextmanager
from loguru import logger
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from core.kafka_client import KafkaLogProducer
from ml.rag_pipeline import RAGPipeline
from schemas.payload import (
    QueryRequest,
    QueryResponse,
    DocumentUpload,
    DocumentUploadResponse,
    HealthResponse,
)

API_VERSION = "1.0.0"

rag: RAGPipeline | None = None
kafka: KafkaLogProducer | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global rag, kafka

    chroma_dir = os.getenv("CHROMA_PERSIST_DIRECTORY", "./data/chroma")
    rag = RAGPipeline(chroma_persist_directory=chroma_dir)

    kafka = KafkaLogProducer(
        bootstrap_servers=os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka:29092")
    )
    await kafka.start()

    yield

    if kafka:
        await kafka.stop()


app = FastAPI(
    title="DocSearch API",
    version=API_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", response_model=HealthResponse)
async def health():
    stats = rag.get_collection_stats() if rag else {}
    return HealthResponse(
        status="healthy",
        version=API_VERSION,
        chromadb_connected=bool(rag),
        model_loaded=bool(rag and rag._embedding_model),
        collection_stats=stats,
    )


@app.post("/api/v1/search", response_model=QueryResponse)
async def search(req: QueryRequest):
    if not rag:
        raise HTTPException(status_code=503, detail="RAG not initialized")

    start = time.time()
    docs = rag.search_similar(req.text, limit=3)
    result = rag.generate_answer(req.text)
    elapsed_ms = (time.time() - start) * 1000

    if kafka:
        await kafka.send_log("search", {
            "query": req.text,
            "response_time_ms": elapsed_ms,
            "results_count": len(docs),
        })

    return QueryResponse(
        answer=result["answer"],
        sources=result["sources"],
        query=req.text,
        context_used=result["context_used"],
    )


@app.post("/api/v1/upload", response_model=DocumentUploadResponse)
async def upload(doc: DocumentUpload):
    if not rag:
        raise HTTPException(status_code=503, detail="RAG not initialized")

    result = rag.add_documents(texts=[doc.text], metadatas=[doc.metadata])
    doc_id = doc.metadata.get("source", "unknown")

    if kafka:
        await kafka.send_log("document_upload", {
            "document_id": doc_id,
            "chunks_added": result.get("chunks_added", 0),
        })

    return DocumentUploadResponse(
        status=result.get("status", "success"),
        chunks_added=result.get("chunks_added", 0),
        documents_processed=1,
        collection_count=result.get("collection_count", 0),
        document_id=doc_id,
    )


if __name__ == "__main__":
    import uvicorn

    logger.remove()
    logger.add(lambda msg: print(msg, end=""), level="INFO")

    uvicorn.run(
        "main:app",
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", 8000)),
        reload=os.getenv("RELOAD", "false").lower() == "true",
    )
