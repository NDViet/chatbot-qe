# QE RAG Chatbot - AI-Powered Quality Engineering Assistant

A **100% self-hosted**, production-ready RAG (Retrieval-Augmented Generation) chatbot for Quality Engineering teams. Features automated Git repository ingestion and seamless containerized deployment with **zero cloud dependencies**.

## ✨ Features

### 🤖 Intelligent Q&A
- **RAG-powered responses** with source citations
- **Context-aware conversations** with memory
- **Streaming responses** for better UX
- **Multi-format support** (Markdown, PDF, HTML, RST)

### 📚 Automated Knowledge Ingestion
- **Git repository worker** - Clone and index repos automatically
- **Incremental updates** - Only process changed files
- **Scheduled sync** - Hourly repository updates
- **Multi-source support** - GitHub, GitLab, Bitbucket
- **Smart categorization** - Auto-detect document types

### 🐳 100% Self-Hosted & Containerized
- **No cloud dependencies** - runs on any server with Docker
- **One-command setup** - `make init` and you're running
- **All services containerized** - Backend, workers, databases, monitoring, UI
- **Complete observability stack** - Prometheus, Grafana, Loki included
- **Hot reload** in development
- **Production-ready** with multi-stage builds
- **S3-compatible storage** - MinIO for backups (no AWS needed)

### 🎯 QE-Specific Use Cases
1. Test automation guidance (Selenium, Katalon, Playwright)
2. Best practices and patterns
3. Tool support and troubleshooting
4. Test strategy and planning
5. Quality metrics and reporting

## 🚀 Quick Start

### Prerequisites
- Docker & Docker Compose (only external dependency)
- OpenAI API key (for LLM - can be replaced with local models)
- 16GB RAM minimum (32GB recommended for production)
- Linux/Mac/Windows with WSL2

### Installation

```bash
# 1. Clone repository
git clone https://github.com/NDViet/chatbot-qe.git
cd chatbot-qe

# 2. Initialize (creates .env, builds containers, starts services)
make init

# 3. Add your OpenAI API key to .env
echo "OPENAI_API_KEY=sk-your-key-here" >> .env

# 4. Restart to apply changes
make restart

# 5. Ingest your documentation
make ingest-repo URL=https://github.com/your-org/docs
```

**That's it!** Visit http://localhost:3000 to start chatting.

## 📖 Documentation

- **[Presentation.md](./Presentation.md)** - Project overview, tech stack, evaluation frameworks
- **[Planning.md](./Planning.md)** - 10-week implementation plan with detailed tasks
- **[Architecture.md](./Architecture.md)** - Technical design, component details, code examples
- **[DEPLOYMENT_GUIDE.md](./DEPLOYMENT_GUIDE.md)** - Quick deployment reference

## 🏗️ Architecture

```
┌─────────────┐
│   React UI  │ ← User Interface
└──────┬──────┘
       │
┌──────▼──────┐
│   FastAPI   │ ← REST API
└──────┬──────┘
       │
┌──────▼──────────────────┐
│   RAG Service           │ ← LangChain Orchestration
│   (LangChain)           │
└──────┬──────────────────┘
       │
   ┌───┴────┬──────────┬──────────┐
   │        │          │          │
┌──▼──┐ ┌──▼──┐ ┌─────▼─────┐ ┌─▼──┐
│ LLM │ │Vector│ │  Celery   │ │Cache│
│GPT-4│ │  DB  │ │  Workers  │ │Redis│
└─────┘ └──────┘ └───────────┘ └────┘
                      │
                 ┌────▼─────┐
                 │   Git    │
                 │ Ingestion│
                 └──────────┘
```

## 🔧 Key Components

### Backend (FastAPI)
- RESTful API with async support
- JWT authentication
- WebSocket for streaming
- Prometheus metrics

### Worker System (Celery)
- **Git Ingestion Worker** - Clone repos and extract docs
- **Document Processing Worker** - Parse and chunk files
- **Embedding Worker** - Generate and index embeddings
- **Scheduled Tasks** - Hourly repo sync

### Frontend (React + TypeScript)
- Modern chat interface
- Source citations display
- Code syntax highlighting
- Feedback collection

### Databases
- **PostgreSQL** - User data, conversations, feedback
- **Weaviate** - Vector embeddings for semantic search
- **Redis** - Caching and message broker

## 📋 Common Commands

```bash
# Start services
make up

# View logs
make logs
make logs-backend
make logs-worker

# Run tests
make test

# Database migrations
make migrate
make migrate-create MSG="add new table"

# Access containers
make shell-backend
make shell-worker
make shell-db

# Stop services
make down

# Clean everything
make clean

# Ingest repository
make ingest-repo URL=https://github.com/user/repo
```

## 🌐 Service URLs

| Service | URL | Description |
|---------|-----|-------------|
| Frontend | http://localhost:3000 | Chat interface |
| Backend API | http://localhost:8000 | REST API |
| API Docs | http://localhost:8000/docs | Swagger UI |
| Flower | http://localhost:5555 | Celery monitoring |
| Weaviate | http://localhost:8080 | Vector DB |

## 🔐 Configuration

Edit `.env` file:

```bash
# Required
OPENAI_API_KEY=sk-your-openai-key

# Optional: Private repos
GITHUB_TOKEN=ghp_your-github-token

# Optional: Slack integration
SLACK_BOT_TOKEN=xoxb-your-slack-token
SLACK_SIGNING_SECRET=your-signing-secret

# Database (defaults work for local)
DATABASE_URL=postgresql://chatbot_user:chatbot_pass@postgres:5432/chatbot_db
REDIS_URL=redis://redis:6379/0
WEAVIATE_URL=http://weaviate:8080
```

## 🧪 Testing

```bash
# Run all tests
make test

# Test specific module
docker-compose exec backend pytest tests/test_rag_service.py

# Test Git ingestion
curl -X POST http://localhost:8000/api/v1/admin/ingest-repo \
  -H "Content-Type: application/json" \
  -d '{"repo_url": "https://github.com/test/repo", "target_paths": ["docs/"]}'

# Check ingestion status
curl http://localhost:8000/api/v1/admin/ingestion-status/{task_id}
```

## 📊 Monitoring

### Celery Tasks (Flower)
Visit http://localhost:5555 to monitor:
- Active workers
- Task queue
- Success/failure rates
- Task history

### Application Logs
```bash
# All services
make logs

# Specific service
docker-compose logs -f worker
docker-compose logs -f backend
```

### Database Queries
```bash
make shell-db
# Then run SQL:
SELECT COUNT(*) FROM documents;
SELECT * FROM feedback WHERE rating = 1;
```

## 🚢 Production Deployment

### Docker Compose (Simple)
```bash
docker-compose -f docker-compose.prod.yml up -d
```

### AWS ECS (Scalable)
See [Architecture.md](./Architecture.md#4-infrastructure-aws) for:
- Terraform/CloudFormation templates
- ECS task definitions
- Load balancer configuration
- Auto-scaling setup

### Cost Estimate
- **Small scale** (100 users): ~$400/month
- **Medium scale** (1000 users): ~$2,500/month
- See [Presentation.md](./Presentation.md#cost-estimation-monthly) for details

## 🎯 Use Cases

### 1. Test Automation Help
```
User: "How do I handle dynamic elements in Selenium?"
Bot: "To handle dynamic elements in Selenium, use explicit waits with WebDriverWait..."
[Source: selenium-best-practices.md]
```

### 2. Tool Guidance
```
User: "How do I set up Katalon Studio?"
Bot: "Here's how to set up Katalon Studio: 1. Download from..."
[Source: katalon-setup-guide.md]
```

### 3. Troubleshooting
```
User: "Why is my test flaky?"
Bot: "Test flakiness can be caused by several factors..."
[Source: debugging-flaky-tests.md]
```

## 🔄 Git Repository Ingestion

### Automatic Ingestion
The worker automatically:
1. Clones the repository (shallow clone)
2. Extracts files from target paths
3. Parses documents (MD, RST, PDF, HTML)
4. Chunks text semantically
5. Generates embeddings
6. Indexes in vector database
7. Syncs hourly for updates

### Manual Trigger
```bash
# Via Makefile
make ingest-repo URL=https://github.com/your-org/docs

# Via API
curl -X POST http://localhost:8000/api/v1/admin/ingest-repo \
  -H "Content-Type: application/json" \
  -d '{
    "repo_url": "https://github.com/your-org/docs",
    "target_paths": ["docs/", "wiki/"],
    "branch": "main",
    "file_patterns": ["*.md", "*.rst", "*.txt"],
    "exclude_patterns": ["**/node_modules/**", "**/vendor/**"]
  }'
```

### Private Repositories
Add GitHub token to `.env`:
```bash
GITHUB_TOKEN=ghp_your_personal_access_token
```

## 🛠️ Development

### Project Structure
```
chatbot-qe/
├── backend/
│   ├── app/
│   │   ├── api/          # API endpoints
│   │   ├── services/     # Business logic
│   │   ├── models/       # Database models
│   │   └── core/         # Config, auth
│   ├── workers/
│   │   └── git_ingestion_worker.py  # Git worker
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/   # React components
│   │   ├── services/     # API client
│   │   └── hooks/        # Custom hooks
│   ├── Dockerfile
│   └── package.json
├── docker-compose.yml
├── Makefile
└── .env
```

### Adding New Features

**1. Add API endpoint:**
```python
# backend/app/api/v1/endpoints/new_feature.py
@router.post("/new-feature")
async def new_feature(request: Request):
    # Implementation
    pass
```

**2. Add worker task:**
```python
# backend/workers/new_worker.py
@celery_app.task(name='workers.new_task')
def new_task(param: str):
    # Implementation
    pass
```

**3. Add frontend component:**
```typescript
// frontend/src/components/NewFeature.tsx
export const NewFeature: React.FC = () => {
    // Implementation
};
```

## 🐛 Troubleshooting

### Services won't start
```bash
make ps              # Check status
make logs            # View logs
make restart         # Restart all
```

### Worker not processing
```bash
make logs-worker     # Check worker logs
docker-compose exec redis redis-cli ping  # Test Redis
docker-compose restart worker  # Restart worker
```

### Database issues
```bash
make shell-db        # Access PostgreSQL
make migrate         # Run migrations
```

### Out of memory
```bash
docker system prune -a --volumes  # Clean up
# Adjust memory limits in docker-compose.yml
```

## 📈 Performance

- **Response time**: <3 seconds (with caching)
- **Concurrent users**: 100+ (with 2 backend replicas)
- **Throughput**: 1000+ queries/day
- **Cache hit rate**: 50%+ (reduces costs)

## 🔒 Security

- JWT authentication
- Rate limiting
- Input sanitization
- PII detection and masking
- Secrets in environment variables
- Non-root containers in production

## 🤝 Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open Pull Request

## 📝 License

MIT License - see LICENSE file for details

## 🙏 Acknowledgments

- **LangChain** - RAG orchestration
- **OpenAI** - LLM and embeddings
- **Weaviate** - Vector database
- **FastAPI** - Backend framework
- **React** - Frontend framework
- **Celery** - Distributed task queue

## 📧 Support

- **Issues**: https://github.com/NDViet/chatbot-qe/issues
- **Discussions**: https://github.com/NDViet/chatbot-qe/discussions
- **Email**: support@your-org.com

---

**Built with ❤️ for QE teams**

*Last updated: 2025-10-06*
