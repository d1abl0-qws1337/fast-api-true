# Production-Ready Enterprise RAG Pipeline with Real-Time Streaming & Big Data Analytics

Enterprise-grade Retrieval-Augmented Generation system for intelligent documentation search with full-stack monitoring, streaming analytics, and Kubernetes-ready deployment.

---

## Tech Stack

- **API**: FastAPI (Python async)
- **Streaming**: Apache Kafka + Zookeeper
- **ML/AI**: sentence-transformers, ChromaDB, LangChain
- **Orchestration**: Apache Airflow
- **Big Data**: Apache Spark (PySpark)
- **Storage**: MinIO (S3-compatible), PostgreSQL
- **Containerization**: Docker, Docker Compose
- **Orchestration**: Kubernetes
- **UI**: Streamlit

---

## Architecture

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│  Streamlit  │────▶│   FastAPI   │────▶│  ChromaDB   │
│      UI     │     │   Backend   │     │  (Vectors)  │
└─────────────┘     └──────┬──────┘     └─────────────┘
                           │
                           ▼
                    ┌─────────────┐
                    │    Kafka    │
                    │  (Streaming)│
                    └──────┬──────┘
                           │
                           ▼
                    ┌─────────────┐     ┌─────────────┐
                    │   MinIO     │────▶│   Spark     │
                    │   (S3)      │     │ (Analytics) │
                    └─────────────┘     └──────┬──────┘
                                                │
                                                ▼
                                         ┌─────────────┐
                                         │ PostgreSQL  │
                                         │ (Analytics) │
                                         └─────────────┘
```

---

## Project Structure

```
docsearch-enterprise/
├── src/
│   ├── core/
│   │   └── kafka_client.py
│   ├── ml/
│   │   └── rag_pipeline.py
│   ├── schemas/
│   │   └── payload.py
│   ├── ui/
│   │   └── app.py
│   └── main.py
├── scripts/
│   └── spark/
│       └── spark_aggregate.py
├── airflow/
│   └── dags/
│       └── daily_analytics.py
├── deploy/
│   └── k8s/
│       └── deployment.yaml
├── data/
│   └── chroma/
├── docker-compose.yml
├── requirements.txt
└── README.md
```

---

## How to Run

### Local Development (Docker Compose)

```bash
# Clone and navigate to project
cd docsearch-enterprise

# Start all services
docker-compose up -d

# Verify services
docker-compose ps

# View logs
docker-compose logs -f backend

# Access services
# - FastAPI: http://localhost:8000
# - Streamlit UI: http://localhost:8501
# - Airflow: http://localhost:8090 (admin/admin123)
# - Kafka UI: http://localhost:8081
# - MinIO Console: http://localhost:9001 (minioadmin/minioadmin123)
```

### Deploy to Kubernetes

```bash
# Build image
docker build -t docsearch-backend:latest .

# Apply deployment
kubectl apply -f deploy/k8s/deployment.yaml

# Check status
kubectl get pods -l app=docsearch-backend

# View logs
kubectl logs -f deployment/docsearch-backend

# Scale
kubectl scale deployment docsearch-backend --replicas=3
```

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| POST | `/api/v1/search` | Semantic search |
| POST | `/api/v1/upload` | Upload document |

---

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `KAFKA_BOOTSTRAP_SERVERS` | `kafka:29092` | Kafka broker |
| `CHROMA_PERSIST_DIRECTORY` | `./data/chroma` | ChromaDB path |
| `POSTGRES_HOST` | `postgres` | PostgreSQL host |
| `MINIO_ENDPOINT` | `http://minio:9000` | MinIO endpoint |
| `EMBEDDING_MODEL` | `sentence-transformers/all-MiniLM-L6-v2` | Embedding model |

---

## Testing

```bash
# Run unit tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=src --cov-report=html
```

---

## License

MIT
