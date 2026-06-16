.PHONY: help up down restart build logs ps \
        shell bash dbshell migrate makemigrations createsuperuser \
        worker beat test check frontend-install frontend-dev \
        secrets env

COMPOSE = docker compose
WEB = $(COMPOSE) exec web
MANAGE = $(WEB) python manage.py

help: ## Show available commands
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-18s\033[0m %s\n", $$1, $$2}'

env: ## Copy .env.example to .env if missing
	@test -f .env || cp .env.example .env
	@echo ".env ready"

secrets: ## Print commands to generate FERNET_KEY and VAPID keys
	@echo "FERNET_KEY=$$(python3 -c 'from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())' 2>/dev/null || echo '<run after: pip install cryptography>')"
	@echo ""
	@echo "VAPID keys: npx web-push generate-vapid-keys"

up: env ## Start all services (foreground)
	$(COMPOSE) up

upd: env ## Start all services (detached)
	$(COMPOSE) up -d

down: ## Stop and remove containers
	$(COMPOSE) down

down-v: ## Stop containers and remove volumes (destroys DB)
	$(COMPOSE) down -v

restart: ## Restart all services
	$(COMPOSE) restart

build: ## Build Docker images
	$(COMPOSE) build

logs: ## Tail logs from all services
	$(COMPOSE) logs -f

logs-web: ## Tail web service logs
	$(COMPOSE) logs -f web

logs-worker: ## Tail Celery worker logs
	$(COMPOSE) logs -f worker

ps: ## List running containers
	$(COMPOSE) ps

shell: ## Django shell
	$(MANAGE) shell

bash: ## Bash shell in web container
	$(WEB) bash

dbshell: ## PostgreSQL shell
	$(COMPOSE) exec db psql -U priora -d priora

migrate: ## Run database migrations
	$(MANAGE) migrate

makemigrations: ## Create new migrations
	$(MANAGE) makemigrations

createsuperuser: ## Create Django admin user
	$(MANAGE) createsuperuser

check: ## Run Django system checks
	$(MANAGE) check

test: ## Run Django tests
	$(MANAGE) test

worker: ## Run Celery worker locally (requires Redis)
	cd backend && celery -A config worker -l info

beat: ## Run Celery beat locally (requires Redis)
	cd backend && celery -A config beat -l info

frontend-install: ## Install frontend npm dependencies
	cd frontend && npm install

frontend-dev: ## Run frontend dev server locally
	cd frontend && npm run dev

frontend-build: ## Build frontend for production
	cd frontend && npm run build
