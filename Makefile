.PHONY: help install dev test lint format clean docker

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-18s\033[0m %s\n", $$1, $$2}'

# ---------------------------------------------------------------------------
# Backend
# ---------------------------------------------------------------------------

install-backend: ## Install backend dependencies
	cd backend && pip install -r requirements.txt

run-backend: ## Start the Flask API server
	cd backend && python app.py

test-backend: ## Run backend tests
	cd backend && python -m pytest tests/ -v

lint-backend: ## Lint backend code
	cd backend && flake8 . && pylint news_service/ app.py

format-backend: ## Format backend code
	cd backend && black . && isort .

# ---------------------------------------------------------------------------
# Frontend
# ---------------------------------------------------------------------------

install-frontend: ## Install frontend dependencies
	cd frontend && npm install

run-frontend: ## Start the Vite dev server
	cd frontend && npm run dev

test-frontend: ## Run frontend tests
	cd frontend && npm test

lint-frontend: ## Lint frontend code
	cd frontend && npm run lint

format-frontend: ## Format frontend code
	cd frontend && npm run format

# ---------------------------------------------------------------------------
# All-in-one
# ---------------------------------------------------------------------------

install: install-backend install-frontend ## Install all dependencies

test: test-backend test-frontend ## Run all tests

lint: lint-backend lint-frontend ## Lint everything

format: format-backend format-frontend ## Format everything

# ---------------------------------------------------------------------------
# Docker
# ---------------------------------------------------------------------------

docker: ## Build & run with Docker Compose
	docker-compose up --build

clean: ## Remove generated artifacts
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	rm -rf backend/.pytest_cache frontend/node_modules frontend/dist
