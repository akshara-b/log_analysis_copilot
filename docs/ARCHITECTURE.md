# Architecture Diagrams

## System Overview

```
┌──────────────────────────────────────────────────────────────────────┐
│                         Log Copilot System                            │
├──────────────────────────────────────────────────────────────────────┤
│                                                                       │
│  ┌─────────────┐         ┌──────────────┐         ┌──────────────┐  │
│  │   Browser   │────────▶│  Streamlit   │────────▶│   FastAPI    │  │
│  │             │         │  Frontend    │         │   Backend    │  │
│  │ Port: 8501  │         │ Port: 8501   │         │  Port: 8000  │  │
│  └─────────────┘         └──────────────┘         └──────┬───────┘  │
│                                                            │          │
│                                                            ▼          │
│                          ┌──────────────┐         ┌──────────────┐  │
│                          │   Chroma DB  │◀────────│    Ollama    │  │
│                          │  (Vector DB) │         │   (LLM/Emb)  │  │
│                          └──────┬───────┘         └──────┬───────┘  │
│                                 ▲                        ▲          │
│                                 │                        │          │
│                          ┌──────┴───────┐                │          │
│                          │   Indexer    │────────────────┘          │
│                          │  Pipeline    │                           │
│                          │ (Cron/Daemon)│                           │
│                          └──────┬───────┘                           │
│                                 │                                    │
│                                 ▼                                    │
│                          ┌──────────────┐                           │
│                          │ Shared Logs  │                           │
│                          │  (NFS/Mount) │                           │
│                          └──────────────┘                           │
│                                                                       │
└──────────────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────────────┐
│                       Monitoring Stack                                │
├──────────────────────────────────────────────────────────────────────┤
│                                                                       │
│  ┌─────────────┐  scrapes  ┌──────────────┐  queries  ┌──────────┐  │
│  │  Prometheus │◀──────────│   Backend    │           │ Grafana  │  │
│  │  Port: 9090 │           │   /metrics   │◀──────────│Port: 3000│  │
│  └─────────────┘           └──────────────┘           └──────────┘  │
│                                                                       │
└──────────────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────────────┐
│                    Indexer Pipeline (Cron/Daemon)                     │
├──────────────────────────────────────────────────────────────────────┤
│                                                                       │
│  Shared Logs (NFS) ──scan──▶ Indexer ──chunk──▶ Ollama Embeddings   │
│       │                        │                        │             │
│       │                        │                        ▼             │
│       │                        └──────────────▶ Chroma DB             │
│       │                                                               │
│       └─ Detects new/modified files every N seconds                  │
│                                                                       │
└──────────────────────────────────────────────────────────────────────┘
```

## Docker Container Architecture

```
docker-compose.yml
├── log-copilot-backend (Container)
│   ├── Image: log-copilot:backend
│   ├── Port: 8000
│   ├── Volumes: 
│   │   └── ../chroma:/app/chroma (read-only)
│   └── Environment:
│       ├── PERSIST_DIR=/app/chroma
│       ├── COLLECTION_NAME=log_analyzer_index
│       ├── EMBED_MODEL=nomic-embed-text
│       └── LLM_MODEL=llama3.1
│
├── log-copilot-frontend (Container)
│   ├── Image: log-copilot:frontend
│   ├── Port: 8501
│   ├── Depends on: backend
│   └── Environment:
│       └── BACKEND_URL=http://backend:8000
│
├── log-copilot-indexer (Container) ⭐ NEW
│   ├── Image: log-copilot:indexer
│   ├── No exposed ports (internal service)
│   ├── Volumes:
│   │   ├── ../chroma:/app/chroma (read-write)
│   │   ├── ../logs:/logs (read-only, NFS mount)
│   │   └── ./indexer:/app/indexer
│   ├── Environment:
│   │   ├── LOGS_DIR=/logs
│   │   ├── SCAN_INTERVAL=60
│   │   └── FILE_EXTENSIONS=.log,.txt
│   └── Function: Monitors shared folder, indexes new logs
│
├── log-copilot-prometheus (Container)
│   ├── Image: prom/prometheus:latest
│   ├── Port: 9090
│   ├── Volumes:
│   │   ├── ./monitoring/prometheus.yml:/etc/prometheus/prometheus.yml
│   │   └── prometheus-data:/prometheus
│   └── Scrapes: backend:8000/metrics
│
└── log-copilot-grafana (Container)
    ├── Image: grafana/grafana:latest
    ├── Port: 3000
    ├── Volumes:
    │   ├── grafana-data:/var/lib/grafana
    │   ├── ./monitoring/grafana/provisioning:/etc/grafana/provisioning
    │   └── ./monitoring/grafana/dashboards:/var/lib/grafana/dashboards
    ├── Depends on: prometheus
    └── Credentials: admin/admin

Networks:
└── log-copilot-network (Bridge)
    └── Connects all containers

Volumes:
├── prometheus-data (Persistent)
└── grafana-data (Persistent)
```

## Testing Architecture

```
tests/
├── conftest.py (Fixtures & Config)
│   ├── mock_chroma_client
│   ├── mock_collection
│   ├── mock_ollama_embeddings
│   ├── mock_ollama_generate
│   ├── sample_query_results
│   └── empty_query_results
│
├── test_api.py (API Tests - 10 tests)
│   ├── ✓ health_check
│   ├── ✓ chat_endpoint_success
│   ├── ✓ chat_endpoint_empty_query
│   ├── ✓ chat_endpoint_whitespace_query
│   ├── ✓ chat_endpoint_no_sources
│   ├── ✓ chat_endpoint_exception_handling
│   ├── ✓ chat_endpoint_invalid_json
│   ├── ✓ metrics_endpoint_exists
│   ├── ✓ chat_endpoint_long_query
│   └── ✓ chat_endpoint_special_characters
│
├── test_rag.py (RAG Tests - 12 tests)
│   ├── ✓ load_system_prompt
│   ├── ✓ extract_sources_with_data
│   ├── ✓ extract_sources_empty
│   ├── ✓ extract_sources_none
│   ├── ✓ build_context_with_data
│   ├── ✓ build_context_empty
│   ├── ✓ build_context_none
│   ├── ✓ build_prompt_with_context
│   ├── ✓ build_prompt_without_context
│   ├── ✓ run_rag_chain_success
│   ├── ✓ run_rag_chain_no_results
│   └── ✓ build_prompt_escapes_special_chars
│
├── test_deps.py (Dependency Tests - 10 tests)
│   ├── ✓ get_chroma_client
│   ├── ✓ get_collection_success
│   ├── ✓ get_collection_not_found
│   ├── ✓ get_embeddings
│   ├── ✓ query_vectorstore_success
│   ├── ✓ query_vectorstore_no_collection
│   ├── ✓ query_vectorstore_empty_collection
│   ├── ✓ generate_completion
│   └── ✓ query_vectorstore_custom_n_results
│
├── test_integration.py (Integration Tests - 5 tests)
│   ├── ✓ full_chat_flow
│   ├── ✓ chat_with_multiple_sources
│   ├── ✓ error_propagation
│   ├── ✓ health_check_integration
│   └── ✓ multiple_concurrent_requests
│
└── test_frontend.py (Frontend Tests - 4 tests)
    ├── ✓ frontend_imports
    ├── ✓ chat_api_call_success
    ├── ✓ chat_api_call_error
    ├── ✓ chat_api_connection_error
    └── ✓ chat_api_timeout

Total: 41 tests
Markers: @unit, @integration, @slow, @asyncio
```

## Monitoring Flow

```
1. Request Flow:
   User → Frontend → Backend → Ollama
                        │
                        ▼
                   /metrics endpoint
                   (Prometheus client)

2. Metrics Collection:
   Backend /metrics ← Prometheus (scrapes every 10s)

3. Metrics Storage:
   Prometheus → Time-series database

4. Visualization:
   Prometheus ← Grafana (queries) → Dashboard

5. Dashboard Panels:
   ┌─────────────────────────────────────┐
   │ Request Rate         │ P95 Latency  │
   ├─────────────────────────────────────┤
   │ Status Codes         │ Total Reqs   │
   └─────────────────────────────────────┘
```

## CI/CD Pipeline Flow

```
GitHub Push/PR
      │
      ▼
┌─────────────────────────────────────┐
│   GitHub Actions Workflow (ci.yml)   │
├─────────────────────────────────────┤
│                                      │
│  Job 1: Test (Matrix)                │
│  ├── Python 3.9                      │
│  ├── Python 3.10                     │
│  └── Python 3.11                     │
│      ├── Setup Python                │
│      ├── Cache pip                   │
│      ├── Install dependencies        │
│      ├── Run pytest + coverage       │
│      └── Upload to Codecov           │
│                                      │
│  Job 2: Lint                         │
│  ├── Setup Python 3.11               │
│  ├── Install linting tools           │
│  ├── Run flake8                      │
│  └── Run black check                 │
│                                      │
│  Job 3: Docker                       │
│  ├── Setup Docker Buildx             │
│  ├── Build backend image             │
│  ├── Build frontend image            │
│  └── Test docker-compose             │
│                                      │
└─────────────────────────────────────┘
      │
      ▼
✓ All checks pass → Ready to merge
✗ Any check fails → Review required
```

## Development Workflow

```
Local Development:
┌─────────────────────────────────────┐
│  1. Setup                            │
│     .\setup-dev.ps1                  │
│     ├── Create venv                  │
│     ├── Install dependencies         │
│     └── Check Ollama                 │
└─────────────────────────────────────┘
      │
      ▼
┌─────────────────────────────────────┐
│  2. Code Changes                     │
│     Edit backend/app.py, etc.        │
└─────────────────────────────────────┘
      │
      ▼
┌─────────────────────────────────────┐
│  3. Test                             │
│     .\run_tests.ps1                  │
│     └── pytest tests/ --cov          │
└─────────────────────────────────────┘
      │
      ▼
┌─────────────────────────────────────┐
│  4. Run Locally                      │
│     Terminal 1: cd backend; python app.py
│     Terminal 2: streamlit run app.py │
└─────────────────────────────────────┘
      │
      ▼
┌─────────────────────────────────────┐
│  5. Docker Test                      │
│     docker-compose up -d             │
│     └── Test all services            │
└─────────────────────────────────────┘
      │
      ▼
┌─────────────────────────────────────┐
│  6. Commit & Push                    │
│     git commit -m "feat: ..."        │
│     git push                         │
│     └── CI runs automatically        │
└─────────────────────────────────────┘
```

## Directory Structure (Visual Tree)

```
log-copilot/
│
├── 🐳 Docker Files
│   ├── Dockerfile
│   ├── docker-compose.yml
│   └── .dockerignore
│
├── 🧪 Testing
│   ├── pytest.ini
│   └── tests/
│       ├── conftest.py
│       ├── test_api.py
│       ├── test_rag.py
│       ├── test_deps.py
│       ├── test_integration.py
│       ├── test_frontend.py
│       └── requirements.txt
│
├── 📊 Monitoring
│   └── monitoring/
│       ├── prometheus.yml
│       └── grafana/
│           ├── provisioning/
│           │   ├── datasources/
│           │   └── dashboards/
│           └── dashboards/
│               └── log-copilot-dashboard.json
│
├── 🔧 Backend
│   └── backend/
│       ├── app.py (FastAPI + Prometheus)
│       ├── deps.py
│       ├── rag.py
│       ├── requirements.txt
│       ├── .env.example
│       └── prompts/
│           └── system_prompt.j2
│
├── 💻 Frontend
│   ├── app.py (Streamlit)
│   └── requirements.txt
│
├── � Indexer (NEW)
│   └── indexer/
│       ├── indexer.py (Main indexer)
│       ├── indexer_cli.py (CLI interface)
│       ├── requirements.txt
│       ├── .env.example
│       ├── crontab.example (Cron config)
│       └── indexer.service (Systemd service)
│
├── �🛠 Developer Tools
│   ├── tasks.py (Task runner)
│   ├── Makefile
│   ├── run_tests.ps1 / .sh
│   ├── docker-manager.ps1
│   └── setup-dev.ps1 / .sh
│
├── 🔄 CI/CD
│   └── .github/
│       └── workflows/
│           └── ci.yml
│
└── 📚 Documentation
    ├── README.md (Updated)
    ├── DOCKER_SETUP.md
    ├── PROJECT_OVERVIEW.md
    ├── IMPLEMENTATION_SUMMARY.md
    └── ARCHITECTURE.md (This file)
```

## Port Mapping Reference

```
┌────────────────┬────────┬─────────────────────────┐
│ Service        │ Port   │ URL                     │
├────────────────┼────────┼─────────────────────────┤
│ Streamlit      │ 8501   │ http://localhost:8501   │
│ FastAPI        │ 8000   │ http://localhost:8000   │
│ Prometheus     │ 9090   │ http://localhost:9090   │
│ Grafana        │ 3000   │ http://localhost:3000   │
│ Ollama         │ 11434  │ http://localhost:11434  │
└────────────────┴────────┴─────────────────────────┘
```

## File Type Legend

- 🐳 Docker/Container related
- 🧪 Testing related
- 📊 Monitoring related
- 🔧 Backend code
- 💻 Frontend code
- 🛠 Developer tools
- 🔄 CI/CD automation
- 📚 Documentation
- ⚙️ Configuration
