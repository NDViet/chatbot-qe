# Makefile for RAG Chatbot
.PHONY: help build up down logs shell test clean init

help: ## Show this help message
	@echo 'Usage: make [target]'
	@echo ''
	@echo 'Available targets:'
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-20s\033[0m %s\n", $$1, $$2}'

build: ## Build all containers
	docker-compose build

up: ## Start all services
	docker-compose up -d
	@echo ""
	@echo "=========================================="
	@echo "Services starting..."
	@echo "=========================================="
	@echo "Frontend:        http://localhost:3000"
	@echo "Backend API:     http://localhost:8000"
	@echo "API Docs:        http://localhost:8000/docs"
	@echo "Flower (Celery): http://localhost:5555"
	@echo "Ollama:          http://localhost:11434"
	@echo "=========================================="
	@echo ""
	@echo "⏳ Waiting for services to be ready..."
	@sleep 5
	@echo "✓ Services started!"
	@echo ""
	@echo "Next steps:"
	@echo "  1. Pull Ollama models: make ollama-setup"
	@echo "  2. Run migrations: make migrate"
	@echo "  3. Ingest docs: make ingest-repo URL=<repo-url>"

down: ## Stop all services
	docker-compose down

restart: ## Restart all services
	docker-compose restart

logs: ## Show logs for all services
	docker-compose logs -f

logs-backend: ## Show backend logs
	docker-compose logs -f backend

logs-worker: ## Show worker logs
	docker-compose logs -f worker

logs-ollama: ## Show Ollama logs
	docker-compose logs -f ollama

logs-frontend: ## Show frontend logs
	docker-compose logs -f frontend

shell-backend: ## Open shell in backend container
	docker-compose exec backend /bin/bash

shell-worker: ## Open shell in worker container
	docker-compose exec worker /bin/bash

shell-db: ## Open PostgreSQL shell
	docker-compose exec postgres psql -U chatbot_user -d chatbot_db

test: ## Run tests
	docker-compose exec backend pytest

test-worker: ## Test Git ingestion worker
	docker-compose exec backend python test_worker.py --repo-url https://github.com/octocat/Hello-World

migrate: ## Run database migrations
	docker-compose exec backend alembic upgrade head

migrate-create: ## Create new migration (usage: make migrate-create MSG="description")
	docker-compose exec backend alembic revision --autogenerate -m "$(MSG)"

clean: ## Remove all containers, volumes, and images
	docker-compose down -v --rmi all

ps: ## Show running containers
	docker-compose ps

stats: ## Show container resource usage
	docker stats

init: ## Initialize project (first time setup)
	@echo "=========================================="
	@echo "Initializing RAG Chatbot..."
	@echo "=========================================="
	@if [ ! -f .env ]; then \
		cp .env.example .env; \
		echo "✓ Created .env file"; \
	else \
		echo "✓ .env file already exists"; \
	fi
	@echo ""
	@echo "Building containers..."
	@make build
	@echo ""
	@echo "Starting services..."
	@make up
	@echo ""
	@echo "Waiting for services to be ready..."
	@sleep 15
	@echo ""
	@echo "Setting up Ollama models..."
	@make ollama-setup
	@echo ""
	@echo "Running database migrations..."
	@make migrate || echo "⚠ Migrations will run on first backend start"
	@echo ""
	@echo "=========================================="
	@echo "✅ Initialization complete!"
	@echo "=========================================="
	@echo ""
	@echo "Access your chatbot:"
	@echo "  Frontend: http://localhost:3000"
	@echo "  API Docs: http://localhost:8000/docs"
	@echo "  Flower:   http://localhost:5555"
	@echo ""
	@echo "Next steps:"
	@echo "  1. Configure data sources in the UI"
	@echo "  2. Or ingest via CLI: make ingest-repo URL=<repo-url>"

ollama-setup: ## Pull required Ollama models (minimal RAM usage)
	@echo "Pulling Ollama models (this may take a few minutes)..."
	@echo ""
	@echo "1. Pulling llama3.2:1b (LLM model - ~1.3GB, minimal RAM)..."
	@docker-compose exec ollama ollama pull llama3.2:1b
	@echo ""
	@echo "2. Pulling all-minilm (embedding model - ~45MB)..."
	@docker-compose exec ollama ollama pull all-minilm
	@echo ""
	@echo "✓ Ollama models ready!"
	@docker-compose exec ollama ollama list

ollama-list: ## List available Ollama models
	docker-compose exec ollama ollama list

ollama-pull: ## Pull a specific model (usage: make ollama-pull MODEL=llama3.2:3b)
	docker-compose exec ollama ollama pull $(MODEL)

ollama-rm: ## Remove a model (usage: make ollama-rm MODEL=llama3.2:3b)
	docker-compose exec ollama ollama rm $(MODEL)

ingest-repo: ## Ingest a Git repository (usage: make ingest-repo URL=https://github.com/user/repo)
	@if [ -z "$(URL)" ]; then \
		echo "Error: URL parameter required"; \
		echo "Usage: make ingest-repo URL=https://github.com/user/repo"; \
		exit 1; \
	fi
	@echo "Starting ingestion for: $(URL)"
	@curl -X POST http://localhost:8000/api/v1/admin/ingest-repo \
		-H "Content-Type: application/json" \
		-d '{"repo_url": "$(URL)", "target_paths": ["."], "branch": "main"}' \
		2>/dev/null | python3 -m json.tool || echo "Note: Install jq for formatted output"

ingest-repo-token: ## Ingest private repo (usage: make ingest-repo-token URL=<url> TOKEN=<token>)
	@if [ -z "$(URL)" ] || [ -z "$(TOKEN)" ]; then \
		echo "Error: URL and TOKEN parameters required"; \
		echo "Usage: make ingest-repo-token URL=https://github.com/user/repo TOKEN=ghp_xxx"; \
		exit 1; \
	fi
	@echo "Starting ingestion for: $(URL)"
	@curl -X POST http://localhost:8000/api/v1/admin/ingest-repo \
		-H "Content-Type: application/json" \
		-d '{"repo_url": "$(URL)", "github_token": "$(TOKEN)", "target_paths": ["."], "branch": "main"}' \
		2>/dev/null | python3 -m json.tool

health: ## Check health of all services
	@echo "Checking service health..."
	@echo ""
	@echo "Backend API:"
	@curl -s http://localhost:8000/api/v1/health | python3 -m json.tool || echo "  ✗ Not responding"
	@echo ""
	@echo "Ollama:"
	@curl -s http://localhost:11434/api/tags | python3 -m json.tool || echo "  ✗ Not responding"
	@echo ""
	@echo "PostgreSQL:"
	@docker-compose exec -T postgres pg_isready -U chatbot_user || echo "  ✗ Not responding"
	@echo ""
	@echo "Redis:"
	@docker-compose exec -T redis redis-cli ping || echo "  ✗ Not responding"
	@echo ""
	@echo "Weaviate:"
	@curl -s http://localhost:8080/v1/.well-known/ready || echo "  ✗ Not responding"

backup: ## Backup all data
	@echo "Creating backup..."
	@mkdir -p ./backups
	@docker-compose exec -T postgres pg_dump -U chatbot_user chatbot_db | gzip > ./backups/db_$$(date +%Y%m%d_%H%M%S).sql.gz
	@echo "✓ Database backed up to ./backups/"

restore: ## Restore from backup (usage: make restore FILE=./backups/db_xxx.sql.gz)
	@if [ -z "$(FILE)" ]; then \
		echo "Error: FILE parameter required"; \
		echo "Usage: make restore FILE=./backups/db_20250106.sql.gz"; \
		exit 1; \
	fi
	@echo "Restoring from $(FILE)..."
	@gunzip < $(FILE) | docker-compose exec -T postgres psql -U chatbot_user chatbot_db
	@echo "✓ Database restored"

dev: ## Start in development mode with logs
	docker-compose up

prod: ## Start in production mode
	docker-compose -f docker-compose.prod.yml up -d

stop-prod: ## Stop production services
	docker-compose -f docker-compose.prod.yml down

reset: ## Reset all data (WARNING: deletes all data)
	@echo "⚠️  WARNING: This will delete all data!"
	@read -p "Are you sure? (yes/no): " confirm; \
	if [ "$$confirm" = "yes" ]; then \
		make down; \
		docker volume rm chatbot-qe_postgres_data chatbot-qe_weaviate_data chatbot-qe_ollama_data 2>/dev/null || true; \
		echo "✓ All data deleted"; \
	else \
		echo "Cancelled"; \
	fi

update: ## Update all containers to latest images
	docker-compose pull
	docker-compose up -d --build

scale-workers: ## Scale workers (usage: make scale-workers N=8)
	@if [ -z "$(N)" ]; then \
		echo "Error: N parameter required"; \
		echo "Usage: make scale-workers N=8"; \
		exit 1; \
	fi
	docker-compose up -d --scale worker=$(N)
	@echo "✓ Scaled workers to $(N)"
