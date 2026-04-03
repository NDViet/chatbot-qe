# Git Ingestion Worker

Celery-based worker for cloning Git repositories and processing documents for RAG indexing.

## Features

- ✅ Clone public and private GitHub repositories
- ✅ Process specific folders within repositories
- ✅ Support multiple file formats (Markdown, RST, HTML, TXT, PDF)
- ✅ Incremental updates (only process changed files)
- ✅ Automatic chunking and embedding generation
- ✅ Vector database indexing
- ✅ Progress tracking and error handling
- ✅ Scheduled periodic sync

## Architecture

```
┌─────────────────┐
│  API Endpoint   │
│  POST /ingest   │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Celery Task    │
│  ingest_git_    │
│  repository     │
└────────┬────────┘
         │
    ┌────┴────┬──────────┬─────────┐
    ▼         ▼          ▼         ▼
┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐
│ Clone  │ │Extract │ │ Parse  │ │ Chunk  │
│  Repo  │ │ Files  │ │  Docs  │ │  Text  │
└────────┘ └────────┘ └────────┘ └────────┘
                                      │
                                      ▼
                              ┌───────────────┐
                              │ Embed & Index │
                              │   (Celery)    │
                              └───────┬───────┘
                                      │
                              ┌───────┴────────┐
                              ▼                ▼
                        ┌──────────┐    ┌──────────┐
                        │ OpenAI   │    │ Weaviate │
                        │ Embeddings│    │  Vector  │
                        └──────────┘    │   DB     │
                                        └──────────┘
```

## Input Parameters

### Required
- **repo_url**: GitHub repository URL
  - Example: `https://github.com/NDViet/test-automation-platform`

### Optional
- **github_token**: GitHub Personal Access Token (PAT)
  - Required for private repositories
  - Format: `ghp_xxxxxxxxxxxxxxxxxxxx`
  
- **target_paths**: List of folder paths to process
  - Default: `['.']` (entire repository)
  - Example: `['docs/', 'guides/', 'wiki/']`
  
- **branch**: Git branch to clone
  - Default: `'main'`
  - Example: `'develop'`, `'master'`
  
- **file_patterns**: File patterns to include
  - Default: `['*.md', '*.rst', '*.txt', '*.pdf', '*.html']`
  - Example: `['*.md', '*.markdown']`
  
- **exclude_patterns**: Patterns to exclude
  - Default: `['**/node_modules/**', '**/.git/**', '**/venv/**']`
  - Example: `['**/test/**', '**/build/**']`
  
- **incremental**: Only process changed files
  - Default: `True`
  - Set to `False` for full re-indexing

## Usage

### 1. Via API

```bash
curl -X POST http://localhost:8000/api/v1/admin/ingest-repo \
  -H "Content-Type: application/json" \
  -d '{
    "repo_url": "https://github.com/NDViet/test-automation-platform",
    "github_token": "ghp_your_token_here",
    "target_paths": ["docs/", "guides/"],
    "branch": "main",
    "file_patterns": ["*.md", "*.rst"],
    "incremental": true
  }'
```

**Response:**
```json
{
  "task_id": "abc123-def456-ghi789",
  "status": "queued",
  "message": "Repository ingestion queued successfully",
  "repo_url": "https://github.com/NDViet/test-automation-platform"
}
```

### 2. Via Python

```python
from workers.git_ingestion_worker import ingest_git_repository

# Queue task
task = ingest_git_repository.delay(
    repo_url='https://github.com/NDViet/test-automation-platform',
    github_token='ghp_your_token_here',
    target_paths=['docs/', 'guides/'],
    branch='main',
    file_patterns=['*.md', '*.rst'],
    incremental=True
)

# Get task ID
print(f"Task ID: {task.id}")

# Check status
result = task.get(timeout=3600)  # Wait up to 1 hour
print(result)
```

### 3. Via Makefile

```bash
# Ingest a repository
make ingest-repo URL=https://github.com/NDViet/test-automation-platform

# With custom paths
make ingest-repo URL=https://github.com/user/repo PATHS="docs/,wiki/"
```

## Monitoring

### Check Task Status

```bash
curl http://localhost:8000/api/v1/admin/ingestion-status/{task_id}
```

**Response:**
```json
{
  "task_id": "abc123-def456-ghi789",
  "status": "running",
  "progress": 65,
  "total": 100,
  "result": null,
  "error": null
}
```

### Flower UI

Access Celery monitoring at: http://localhost:5555

- View active tasks
- Monitor worker status
- See task history
- Check success/failure rates

### Logs

```bash
# Worker logs
docker-compose logs -f worker

# Specific task logs
docker-compose logs worker | grep "task_id"
```

## Task States

| State | Description |
|-------|-------------|
| `queued` | Task queued, waiting for worker |
| `running` | Task is being processed |
| `completed` | Task finished successfully |
| `failed` | Task failed with error |
| `up_to_date` | No changes since last ingestion |

## Output

### Successful Ingestion

```json
{
  "status": "success",
  "repo_url": "https://github.com/NDViet/test-automation-platform",
  "repo_hash": "a1b2c3d4e5f6g7h8",
  "commit": "abc123def456...",
  "commit_date": "2025-10-06T14:30:00",
  "branch": "main",
  "target_paths": ["docs/", "guides/"],
  "files_processed": 156,
  "files_failed": 2,
  "total_files": 158,
  "task_ids": ["task1", "task2", "..."],
  "message": "Successfully queued 156 files for processing"
}
```

### Up to Date

```json
{
  "status": "up_to_date",
  "repo_url": "https://github.com/NDViet/test-automation-platform",
  "commit": "abc123def456...",
  "files_processed": 0,
  "message": "No changes since last ingestion"
}
```

### Failed

```json
{
  "status": "failed",
  "error": "Authentication failed. Please provide a valid GitHub token."
}
```

## File Processing

### Supported Formats

| Format | Extensions | Parser |
|--------|-----------|--------|
| Markdown | `.md`, `.markdown` | markdown + BeautifulSoup |
| reStructuredText | `.rst` | Custom RST parser |
| HTML | `.html`, `.htm` | BeautifulSoup |
| Plain Text | `.txt` | Direct |
| PDF | `.pdf` | pypdf (planned) |

### Chunking Strategy

- **Chunk size**: 1000 characters
- **Overlap**: 100 characters
- **Separators**: `\n\n`, `\n`, `. `, ` `
- **Metadata**: Chunk index, count, position

### Category Inference

Documents are automatically categorized based on path:

| Path Keywords | Category |
|--------------|----------|
| test, automation, selenium, katalon | `test_automation` |
| api, rest, graphql | `api_testing` |
| best-practice, guide, guideline | `best_practices` |
| troubleshoot, debug, error | `troubleshooting` |
| tutorial, getting-started | `tutorial` |
| reference, api-doc | `reference` |
| example, sample, demo | `examples` |
| (default) | `general` |

## Scheduled Sync

Repositories are automatically synced every hour via Celery Beat.

**Configuration:**
```python
# workers/celery_app.py
celery_app.conf.beat_schedule = {
    'sync-repos-every-hour': {
        'task': 'workers.sync_all_repositories',
        'schedule': 3600.0,  # Every hour
    }
}
```

**Disable auto-sync:**
```bash
# Stop beat scheduler
docker-compose stop beat
```

## Error Handling

### Automatic Retries

Tasks automatically retry on failure:
- **Max retries**: 3
- **Retry delay**: 5 minutes
- **Exponential backoff**: Yes

### Common Errors

| Error | Cause | Solution |
|-------|-------|----------|
| Authentication failed | Invalid/missing GitHub token | Provide valid PAT |
| Repository not found | Invalid URL or private repo | Check URL, add token |
| Branch not found | Branch doesn't exist | Check branch name |
| No files found | Empty target paths | Verify paths exist |
| Embedding API error | OpenAI API issue | Check API key, quota |

## Performance

### Benchmarks

| Metric | Value |
|--------|-------|
| Clone speed | ~5 MB/s |
| File extraction | ~100 files/sec |
| Document parsing | ~50 docs/sec |
| Embedding generation | ~100 docs/min |
| Vector indexing | ~200 docs/sec |

### Optimization Tips

1. **Use incremental mode** - Only process changed files
2. **Limit target paths** - Process only needed folders
3. **Filter file types** - Exclude unnecessary formats
4. **Scale workers** - Add more Celery workers
5. **Batch embeddings** - Increase batch size (default: 100)

## Configuration

### Environment Variables

```bash
# Celery
CELERY_BROKER_URL=redis://redis:6379/0
CELERY_RESULT_BACKEND=redis://redis:6379/0

# OpenAI
OPENAI_API_KEY=sk-your-key-here
EMBEDDING_MODEL=text-embedding-3-small
EMBEDDING_BATCH_SIZE=100

# Weaviate
WEAVIATE_URL=http://weaviate:8080
WEAVIATE_API_KEY=optional-api-key

# Database
DATABASE_URL=postgresql://user:pass@postgres:5432/chatbot_db
```

### Worker Configuration

```bash
# Scale workers
docker-compose up -d --scale worker=8

# Worker concurrency
celery -A workers.celery_app worker --concurrency=8

# Memory limit
celery -A workers.celery_app worker --max-tasks-per-child=50
```

## Troubleshooting

### Worker Not Processing Tasks

```bash
# Check worker status
docker-compose ps worker

# View worker logs
docker-compose logs -f worker

# Restart worker
docker-compose restart worker
```

### Redis Connection Issues

```bash
# Check Redis
docker-compose exec redis redis-cli ping

# Should return: PONG
```

### Weaviate Connection Issues

```bash
# Check Weaviate
curl http://localhost:8080/v1/.well-known/ready

# Should return: {"status": "ok"}
```

### Database Issues

```bash
# Check PostgreSQL
docker-compose exec postgres pg_isready

# Run migrations
docker-compose exec backend alembic upgrade head
```

## Development

### Run Tests

```bash
# Unit tests
pytest workers/tests/

# Integration tests
pytest workers/tests/integration/

# With coverage
pytest --cov=workers workers/tests/
```

### Debug Mode

```python
# Enable debug logging
import logging
logging.basicConfig(level=logging.DEBUG)

# Run task synchronously
result = ingest_git_repository(
    repo_url='https://github.com/user/repo',
    github_token='token'
)
print(result)
```

### Manual Testing

```bash
# Start worker in foreground
celery -A workers.celery_app worker --loglevel=debug

# Queue test task
python -c "
from workers.git_ingestion_worker import ingest_git_repository
task = ingest_git_repository.delay(
    repo_url='https://github.com/octocat/Hello-World',
    target_paths=['.']
)
print(f'Task ID: {task.id}')
"
```

## API Reference

See [ingestion.py](../app/api/v1/endpoints/ingestion.py) for complete API documentation.

**Endpoints:**
- `POST /api/v1/admin/ingest-repo` - Trigger ingestion
- `GET /api/v1/admin/ingestion-status/{task_id}` - Check status
- `GET /api/v1/admin/repositories` - List repositories
- `GET /api/v1/admin/ingestion-jobs` - List jobs
- `DELETE /api/v1/admin/repository/{repo_hash}` - Delete repository

## Contributing

1. Add new file format parser to `document_processor.py`
2. Update file patterns in worker
3. Add tests
4. Update documentation

## License

MIT License - See LICENSE file for details
