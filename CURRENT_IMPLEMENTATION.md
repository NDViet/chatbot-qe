# Current Implementation Summary

## System Overview

**100% Self-Hosted RAG Chatbot** with Ollama for local LLM inference (CPU-only, no GPU required).

## Tech Stack (As Implemented)

### Core Components
- **LLM**: Ollama with `llama3.2:1b` (minimal RAM usage)
- **Embeddings**: Ollama with `all-minilm` model
- **Vector DB**: Weaviate 3.26.0 (self-hosted)
- **Backend**: FastAPI (Python 3.10+)
- **Workers**: Celery + Redis
- **Frontend**: React + TypeScript + Tailwind CSS
- **Database**: PostgreSQL
- **Cache**: Redis
- **Monitoring**: Flower (Celery task monitoring)

### Key Features Implemented

#### 1. Git Repository Ingestion
- Clone public/private GitHub repositories
- Extract documents from specific paths
- Support for MD, RST, TXT, PDF, HTML files
- Incremental updates (detect changes)
- Event-driven cleanup (temp files removed after processing)
- Parallel processing with Celery workers

#### 2. Document Processing Pipeline
```
Git Clone → Extract Files → Parse Documents → Chunk Text → 
Generate Embeddings → Index in Weaviate → Cleanup
```

#### 3. Chat Interface
- React UI with markdown rendering
- Syntax highlighting for code blocks
- Conversation history (last 10 exchanges)
- Context-aware responses
- Source citations
- Multiple conversations support

#### 4. Intelligent Context Management
- Conversation history stored in Redis
- LLM sees last 3 exchanges for context
- No semantic caching (fresh answers every time)
- Smart context window (20 messages max)

#### 5. Performance Optimizations
- Async processing with Celery
- Redis caching for conversations
- Event-driven temp file cleanup
- Batch embedding generation
- Optimized for CPU inference

## Architecture

### Data Flow

**Query Processing:**
```
User → Frontend → FastAPI → 
  ├─ Get conversation history (Redis)
  ├─ Generate query embedding (Ollama)
  ├─ Search vector DB (Weaviate)
  ├─ Build context + history
  ├─ Generate response (Ollama LLM)
  ├─ Update conversation (Redis)
  └─ Return formatted markdown
```

**Document Ingestion:**
```
UI Trigger → FastAPI → Celery Task →
  ├─ Clone Git repo (temp dir)
  ├─ Queue process_document tasks (1 per file)
  │   ├─ Parse document
  │   ├─ Extract metadata
  │   └─ Queue embed_and_index task
  │       ├─ Chunk document
  │       ├─ Generate embeddings (Ollama)
  │       └─ Index in Weaviate
  └─ Cleanup temp dir (after last file)
```

### Services

**Backend Services:**
- `backend` - FastAPI application
- `worker` - Celery worker (document processing)
- `beat` - Celery beat (scheduled tasks)
- `flower` - Task monitoring UI

**Data Services:**
- `postgres` - Relational database
- `redis` - Cache & message broker
- `weaviate` - Vector database
- `ollama` - Local LLM inference

**Frontend:**
- `frontend` - React application (Nginx in production)

## API Endpoints

### Chat
- `POST /api/v1/chat/query` - Send chat message
- `GET /api/v1/chat/conversations` - List conversations
- `GET /api/v1/chat/history/{id}` - Get conversation history
- `POST /api/v1/chat/feedback` - Submit feedback

### Admin
- `POST /api/v1/admin/ingest-repo` - Trigger Git ingestion
- `GET /api/v1/admin/ingestion-status/{task_id}` - Check status
- `GET /api/v1/admin/repositories` - List repositories
- `GET /api/v1/admin/ingestion-jobs` - List jobs
- `DELETE /api/v1/admin/repository/{hash}` - Delete repository

### Health
- `GET /api/v1/health` - Health check

## Configuration

### Environment Variables

**LLM Configuration:**
```bash
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://ollama:11434
OLLAMA_MODEL=llama3.2:1b
EMBEDDING_MODEL=all-minilm
```

**Database:**
```bash
DATABASE_URL=postgresql://chatbot_user:chatbot_pass@postgres:5432/chatbot_db
REDIS_URL=redis://redis:6379/0
WEAVIATE_URL=http://weaviate:8080
```

**Celery:**
```bash
CELERY_BROKER_URL=redis://redis:6379/0
CELERY_RESULT_BACKEND=redis://redis:6379/0
```

## Deployment

### Quick Start
```bash
# Build all services
make build

# Start all services
make up

# Setup Ollama models
make ollama-setup

# Run database migrations
make migrate

# Access
# Frontend: http://localhost:3000
# API: http://localhost:8000
# Flower: http://localhost:5555
```

### Docker Compose Services

All services run in Docker containers:
- No external cloud dependencies (except LLM API if using OpenAI)
- One-command deployment
- Easy scaling (add more workers)
- Portable (runs anywhere Docker runs)

## Resource Usage

**Minimal Configuration:**
- Ollama (llama3.2:1b): 2-3GB RAM
- Backend: 1-2GB RAM
- Worker: 1-2GB RAM
- PostgreSQL: 1-2GB RAM
- Weaviate: 2-4GB RAM
- Redis: 512MB RAM
- Frontend: 100MB RAM

**Total: ~8-12GB RAM** (suitable for 16GB systems)

## Key Implementation Details

### 1. Markdown Rendering
- Backend enforces markdown output format
- Frontend uses `react-markdown` with syntax highlighting
- Custom styled components for all markdown elements

### 2. Event-Driven Cleanup
- Temp directories preserved during processing
- Cleanup triggered when last file completes
- Fallback: hourly cleanup task for orphaned files

### 3. Context-Aware Chat
- Conversation history passed to LLM
- Understands references ("it", "that", "this")
- No semantic caching (prevents wrong answers)
- Fresh retrieval for each query

### 4. Celery Task Queues
- `git_ingestion` - Repository cloning
- `document_processing` - File parsing
- `embedding` - Embedding generation
- `default` - General tasks

### 5. Error Handling
- Authentication errors don't retry
- Network errors retry after 5 minutes
- Failed tasks logged to database
- Graceful degradation

## Monitoring

### Flower UI (http://localhost:5555)
- View active/completed tasks
- Monitor worker health
- See task execution times
- Retry failed tasks
- View task arguments and results

### Logs
```bash
make logs              # All services
make logs-backend      # Backend only
make logs-worker       # Worker only
make logs-ollama       # Ollama only
make logs-frontend     # Frontend only
```

## Database Schema

### Tables
- `repositories` - Tracked Git repositories
- `ingestion_jobs` - Ingestion task history
- Conversation data stored in Redis (temporary)

### Weaviate Schema
- Class: `QEDocument`
- Properties: content, title, category, source, file_path, commit_sha, etc.
- Vector index with cosine similarity

## Future Enhancements

### Planned
- [ ] Persistent conversation storage (PostgreSQL)
- [ ] User authentication & authorization
- [ ] Fine-tuning embeddings on QE data
- [ ] Hybrid search (semantic + keyword)
- [ ] Re-ranking retrieved documents
- [ ] Streaming responses (SSE/WebSocket)
- [ ] Multi-language support
- [ ] Export conversations

### Under Consideration
- [ ] Fine-tune LLM on QE domain
- [ ] Slack integration
- [ ] JIRA/TestOps integration
- [ ] Voice input/output
- [ ] Mobile app

## Development Workflow

### Making Changes
1. Edit code in `backend/` or `frontend/`
2. Changes auto-reload (hot reload enabled)
3. View logs: `make logs-backend` or `make logs-frontend`

### Adding Dependencies

**Backend:**
```bash
echo "new-package==1.0.0" >> backend/requirements.txt
docker-compose build backend
docker-compose restart backend
```

**Frontend:**
```bash
docker-compose exec frontend npm install new-package
# Or rebuild
docker-compose build frontend
```

### Running Tests
```bash
make test              # All tests
make test-worker       # Worker tests only
```

## Troubleshooting

### Common Issues

**Ollama not starting:**
```bash
make logs-ollama
make ollama-setup
```

**Worker not processing:**
```bash
make logs-worker
docker-compose restart worker
```

**Frontend build errors:**
```bash
docker-compose build frontend
make logs-frontend
```

**Database migration issues:**
```bash
make shell-db
# Check tables manually
```

## Performance Metrics

**Current Performance:**
- Query response time: 2-3 seconds (first query)
- Embedding generation: ~200ms
- Vector search: ~100ms
- LLM generation: 1.5-2s (CPU)
- Document ingestion: ~1 file/second

**Scalability:**
- Tested with 1100+ files
- Supports multiple concurrent users
- Can scale workers horizontally
- Vector DB handles millions of documents

---

*Last Updated: 2025-10-07*
*Version: 1.0.0*
