# Makefile for Log Copilot

.PHONY: help install test test-unit test-integration test-watch lint format docker-build docker-up docker-down docker-logs clean dev-setup

help:
	@echo "Available commands:"
	@echo "  make install           - Install all dependencies"
	@echo "  make test              - Run all tests with coverage"
	@echo "  make test-unit         - Run unit tests only"
	@echo "  make test-integration  - Run integration tests only"
	@echo "  make test-watch        - Run tests in watch mode"
	@echo "  make lint              - Run linting checks"
	@echo "  make format            - Format code with black"
	@echo "  make docker-build      - Build Docker images"
	@echo "  make docker-up         - Start Docker services"
	@echo "  make docker-down       - Stop Docker services"
	@echo "  make docker-logs       - View Docker logs"
	@echo "  make clean             - Clean generated files"
	@echo "  make dev-setup         - Setup development environment"

install:
	pip install -r backend/requirements.txt
	pip install -r requirements.txt
	pip install -r tests/requirements.txt

test:
	pytest tests/ -v --cov=backend --cov-report=html --cov-report=term-missing

test-unit:
	pytest tests/ -v -m unit

test-integration:
	pytest tests/ -v -m integration

test-watch:
	pytest-watch tests/

lint:
	flake8 backend/ tests/ --max-line-length=120

format:
	black backend/ tests/

docker-build:
	docker-compose build

docker-up:
	docker-compose up -d
	@echo "Services started!"
	@echo "Frontend: http://localhost:8501"
	@echo "Backend: http://localhost:8000"
	@echo "Grafana: http://localhost:3000"
	@echo "Prometheus: http://localhost:9090"

docker-down:
	docker-compose down

docker-logs:
	docker-compose logs -f

clean:
	rm -rf .pytest_cache htmlcov .coverage
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete

dev-setup:
	bash setup-dev.sh
