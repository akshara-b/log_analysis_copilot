# Log Copilot - Docker & Testing Setup

This folder now includes comprehensive Docker, Testing, and Monitoring capabilities.

## 🐳 Docker Setup

### Quick Start

```powershell
# Build and start all services
docker-compose up -d

# Or use the helper script
.\docker-manager.ps1 up
```

### Available Services

- **Frontend (Streamlit)**: http://localhost:8501
- **Backend (FastAPI)**: http://localhost:8000
- **Grafana**: http://localhost:3000 (admin/admin)
- **Prometheus**: http://localhost:9090

### Docker Commands

```powershell
# Using docker-compose directly
docker-compose build          # Build images
docker-compose up -d          # Start services
docker-compose down           # Stop services
docker-compose logs -f        # View logs
docker-compose ps             # Check status

# Using the helper script
.\docker-manager.ps1 build    # Build images
.\docker-manager.ps1 up       # Start services
.\docker-manager.ps1 down     # Stop services
.\docker-manager.ps1 logs     # View logs
.\docker-manager.ps1 status   # Check status
.\docker-manager.ps1 restart  # Restart services
.\docker-manager.ps1 clean    # Remove everything
```

## 🧪 Testing with PyTest

### Setup

```powershell
# Install test dependencies
pip install -r tests/requirements.txt
```

### Running Tests

```powershell
# Run all tests with coverage
pytest tests/ -v --cov=backend --cov-report=html

# Or use the helper script
.\run_tests.ps1

# Or use the task runner
python tasks.py test

# Run specific test types
pytest tests/ -v -m unit           # Unit tests only
pytest tests/ -v -m integration    # Integration tests only
pytest tests/ -v -m slow           # Slow tests only

# Run specific test file
pytest tests/test_api.py -v

# Run with coverage report
pytest tests/ --cov=backend --cov-report=term-missing
```

### Test Structure

```
tests/
├── conftest.py              # Shared fixtures and configuration
├── test_api.py              # API endpoint tests
├── test_rag.py              # RAG pipeline tests
├── test_deps.py             # Dependencies tests
├── test_integration.py      # Integration tests
└── requirements.txt         # Test dependencies
```

### Coverage Reports

After running tests with coverage, open `htmlcov/index.html` in your browser to view detailed coverage reports.

## 📊 Monitoring with Prometheus & Grafana

### Prometheus

Access Prometheus at http://localhost:9090

**Available Metrics:**
- HTTP request rates
- Response times (histograms)
- Error rates by status code
- Custom application metrics

**Example Queries:**
```promql
# Request rate per second
rate(http_requests_total[5m])

# 95th percentile response time
histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m]))

# Error rate
sum(rate(http_requests_total{status_code=~"5.."}[5m]))
```

### Grafana

Access Grafana at http://localhost:3000
- **Default credentials**: admin/admin
- **Pre-configured dashboard**: "Log Copilot Dashboard"

**Dashboard Panels:**
1. Request Rate - Real-time request throughput
2. Response Time (P95) - 95th percentile latency
3. HTTP Status Codes - Status code distribution
4. Total Requests - Request counter

### Monitoring Configuration

- **Prometheus config**: `monitoring/prometheus.yml`
- **Grafana datasource**: `monitoring/grafana/provisioning/datasources/`
- **Grafana dashboards**: `monitoring/grafana/dashboards/`

## 🔧 Task Runner

Use the Python task runner for common operations:

```powershell
python tasks.py help                # Show all available tasks
python tasks.py test                # Run all tests
python tasks.py test-unit           # Run unit tests
python tasks.py test-integration    # Run integration tests
python tasks.py docker-build        # Build Docker images
python tasks.py docker-up           # Start Docker services
python tasks.py docker-down         # Stop Docker services
python tasks.py install             # Install dependencies
python tasks.py clean               # Clean generated files
```

## 📁 New Files & Directories

```
log-copilot/
├── Dockerfile                      # Multi-stage Docker build
├── docker-compose.yml              # Docker services orchestration
├── .dockerignore                   # Docker ignore file
├── pytest.ini                      # PyTest configuration
├── run_tests.ps1                   # Test runner script (Windows)
├── run_tests.sh                    # Test runner script (Linux/Mac)
├── docker-manager.ps1              # Docker helper script
├── tasks.py                        # Task runner
├── DOCKER_SETUP.md                 # This file
├── tests/
│   ├── conftest.py                 # Test fixtures
│   ├── test_api.py                 # API tests
│   ├── test_rag.py                 # RAG pipeline tests
│   ├── test_deps.py                # Dependencies tests
│   ├── test_integration.py         # Integration tests
│   └── requirements.txt            # Test dependencies
└── monitoring/
    ├── prometheus.yml              # Prometheus configuration
    └── grafana/
        ├── provisioning/
        │   ├── datasources/        # Datasource configs
        │   └── dashboards/         # Dashboard configs
        └── dashboards/
            └── log-copilot-dashboard.json
```

## 🚀 Development Workflow

### 1. Local Development

```powershell
# Install dependencies
pip install -r backend/requirements.txt
pip install -r requirements.txt
pip install -r tests/requirements.txt

# Run tests
.\run_tests.ps1

# Start backend
cd backend
python app.py

# Start frontend (new terminal)
streamlit run app.py
```

### 2. Docker Development

```powershell
# Build and start all services
docker-compose up -d

# View logs
docker-compose logs -f backend

# Run tests inside container
docker-compose exec backend pytest tests/

# Stop services
docker-compose down
```

### 3. Continuous Integration

```yaml
# Example CI/CD pipeline
- Install dependencies
- Run tests: pytest tests/ --cov=backend
- Build Docker images: docker-compose build
- Push images to registry
- Deploy to production
```

## 📊 Metrics Endpoint

The backend now exposes Prometheus metrics at `/metrics`:

```powershell
curl http://localhost:8000/metrics
```

Metrics include:
- Request count by endpoint and status code
- Request duration histograms
- Active requests
- Python process metrics

## 🔍 Health Checks

Both services include health checks:

- **Backend**: http://localhost:8000/api/health
- **Frontend**: http://localhost:8501/_stcore/health

Docker will automatically restart unhealthy containers.

## 🛠 Troubleshooting

### Tests failing?
- Ensure Ollama is not required for tests (mocked)
- Check that backend dependencies are installed
- Review test output for specific errors

### Docker issues?
- Ensure Docker Desktop is running
- Check port conflicts (8000, 8501, 3000, 9090)
- Review logs: `docker-compose logs`

### Monitoring not working?
- Verify all services are running: `docker-compose ps`
- Check Prometheus targets: http://localhost:9090/targets
- Verify Grafana datasource: Settings → Data Sources

## 📚 Additional Resources

- [PyTest Documentation](https://docs.pytest.org/)
- [Docker Compose Documentation](https://docs.docker.com/compose/)
- [Prometheus Documentation](https://prometheus.io/docs/)
- [Grafana Documentation](https://grafana.com/docs/)
