# Log RAG Chatbot

A minimal RAG-powered chatbot for analyzing log files using FastAPI, Chroma, Ollama, and Streamlit.

## Architecture

- **Backend**: Python FastAPI + Chroma + Ollama
- **Frontend**: Streamlit (simple chat interface)
- **Indexer**: Automated log file monitoring and indexing (cron/daemon)
- **Vector Store**: Chroma with `log_analyzer_index` collection
- **Embeddings**: `nomic-embed-text` via Ollama
- **LLM**: Configurable (default: `llama3.2:1b`) via Ollama

## Features

- ✅ Retrieval-Augmented Generation (RAG) for log analysis
- ✅ Context-aware responses with source citations
- ✅ Simple Streamlit chat UI with chat history
- ✅ Source display with file names and line ranges
- ✅ Backend health monitoring in sidebar
- ✅ **Automated log indexing** with indexer pipeline
- ✅ **NFS/shared folder support** for log monitoring
- ✅ **Docker support** with docker-compose
- ✅ **Comprehensive testing** with PyTest
- ✅ **Monitoring** with Prometheus & Grafana
- ✅ **CI/CD pipeline** with GitHub Actions

## Prerequisites

1. **Ollama** must be installed and running at `http://localhost:11434`
2. Required Ollama models must be pulled:
   ```bash
   ollama pull nomic-embed-text
   ollama pull llama3.1
   ```
3. **Logs must be indexed** using the indexer pipeline (see below) or the existing indexer in the parent directory

## Project Structure

```
log-copilot/
├── backend/
│   ├── app.py                 # FastAPI application
│   ├── deps.py                # Shared dependencies (embeddings, vectorstore, LLM)
│   ├── rag.py                 # RAG pipeline and prompt assembly
│   ├── prompts/
│   │   └── system_prompt.j2   # Jinja2 system prompt template
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── App.tsx           # Main app component
│   │   ├── Chat.tsx          # Chat UI component
│   │   ├── api.ts            # API client
│   │   └── main.tsx          # Entry point
│   ├── index.html
│   ├── package.json
│   ├── vite.config.ts
│   └── tsconfig.json
└── README.md
```

## Quick Start

### 1. Ensure Prerequisites

```bash
# Check if Ollama is running
ollama list

# Pull required models
ollama pull nomic-embed-text
ollama pull llama3.2:1b
```

### 2. Start Backend

```bash
cd backend
pip install -r requirements.txt
python app.py
# Or use: start.bat
```

Backend runs on http://localhost:8000

### 3. Start Streamlit Frontend

In a new terminal:

```bash
cd log-copilot
pip install -r requirements.txt
streamlit run app.py
# Or use: start_app.bat
```

Streamlit opens automatically in your browser (usually http://localhost:8501)

### 4. Start Indexer (Optional)

To automatically index new log files:

```bash
cd indexer
pip install -r requirements.txt
cp .env.example .env
# Edit .env to point to your logs directory
python indexer.py
```

The indexer monitors a shared folder (e.g., NFS mount) and automatically indexes new/modified log files.

### 5. Start Chatting!

Ask questions about your logs in the chat interface. The chatbot will:
- Search through your indexed logs
- Provide answers based on relevant context
- Show source citations with file names and line numbers

## Usage

1. Open your browser to `http://localhost:5173`
2. Type a question about your logs in the input box
3. Click "Ask" to submit
4. View the answer and source citations

### Example Questions

- "What errors occurred in the last hour?"
- "Show me authentication failures"
- "What is causing the timeout errors?"
- "Summarize the warnings in app.log"

## Configuration

Edit `backend/.env` to customize:

| Variable | Default | Description |
|----------|---------|-------------|
| `PERSIST_DIR` | `./chroma` | Path to Chroma database |
| `COLLECTION_NAME` | `log_analyzer_index` | Chroma collection name |
| `EMBED_MODEL` | `nomic-embed-text` | Ollama embedding model |
| `LLM_MODEL` | `llama3.1` | Ollama LLM model |
| `TOP_K` | `5` | Number of chunks to retrieve |
| `TEMPERATURE` | `0.2` | LLM temperature (0-1) |
| `APP_NAME` | `Log Analyzer Copilot` | Application name in prompts |

## API Endpoints

### GET /api/health
Health check endpoint.

**Response:**
```json
{
  "status": "ok"
}
```

### POST /api/chat
Submit a query and get an answer with sources.

**Request:**
```json
{
  "query": "What errors occurred?"
}
```

**Response:**
```json
{
  "answer": "Based on the logs...",
  "sources": [
    {
      "file_name": "app.log",
      "file_path": "/logs/app.log",
      "start_line": 100,
      "end_line": 110
    }
  ]
}
```

## How It Works

1. **User submits a question** via the React frontend
2. **Frontend POSTs** to `/api/chat` (proxied to backend)
3. **Backend**:
   - Loads the Jinja2 system prompt template
   - Retrieves top-k relevant log chunks from Chroma using embeddings
   - Assembles a prompt with: system instructions + user question + retrieved context
   - Calls Ollama LLM to generate an answer
   - Extracts source metadata (file name, path, line ranges) from chunks
4. **Frontend receives** the answer and sources, displays them in the UI

## System Prompt

The system prompt is defined in `backend/prompts/system_prompt.j2` and sets the behavior for the LLM:

- Answer only from retrieved context
- Explicitly state when context is insufficient
- Cite sources by file name and line ranges
- Provide concise, actionable answers
- Structure responses with root cause + remediation when applicable

## Troubleshooting

### "Cannot connect to Ollama"
- Ensure Ollama is running: `ollama list`
- Check that Ollama is accessible at `http://localhost:11434`

### "No results found" or empty answers
- Verify the Chroma database exists at `PERSIST_DIR`
- Confirm the collection `log_analyzer_index` is populated
- Check that you're pointing to the same database used by the indexer

### Port already in use
- Backend: Change port in `app.py` (default: 8000)
- Frontend: Change port in `vite.config.ts` (default: 5173)

### Import errors (backend)
- Ensure all dependencies are installed: `pip install -r requirements.txt`
- Activate your Python environment if using venv/conda

## 🐳 Docker Deployment

### Quick Start with Docker

```bash
# Build and start all services (backend, frontend, Prometheus, Grafana)
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

**Access Points:**
- Frontend (Streamlit): http://localhost:8501
- Backend (FastAPI): http://localhost:8000
- Grafana: http://localhost:3000 (admin/admin)
- Prometheus: http://localhost:9090

**Services:**
- `backend` - FastAPI REST API
- `frontend` - Streamlit chat interface
- `indexer` - Automated log file indexer
- `prometheus` - Metrics collection
- `grafana` - Monitoring dashboards

For detailed Docker instructions, see [DOCKER_SETUP.md](DOCKER_SETUP.md)

## 🔄 Log Indexer Pipeline

The indexer automatically monitors a shared folder (e.g., NFS mount) for new log files and indexes them to Chroma DB.

### Features

- ✅ Automatic detection of new log files
- ✅ File change detection using hashing
- ✅ Incremental indexing (only new/modified files)
- ✅ Configurable scan intervals
- ✅ Runs as cron job, daemon, or Docker container
- ✅ NFS/network share support

### Quick Start

```bash
# Configure
cd indexer
cp .env.example .env
# Edit LOGS_DIR to point to your shared folder

# Run as daemon
python indexer.py

# Run once (for cron)
python indexer_cli.py --once

# Run with Docker
docker-compose up -d indexer
```

### Configuration

Edit `indexer/.env`:

```bash
LOGS_DIR=/logs              # Shared folder to monitor (NFS mount)
SCAN_INTERVAL=60            # Seconds between scans
FILE_EXTENSIONS=.log,.txt   # File types to index
```

### Usage Modes

**1. Daemon Mode** (continuous monitoring)
```bash
python indexer.py
```

**2. Cron Job** (scheduled runs)
```bash
# Add to crontab (crontab -e)
*/5 * * * * cd /path/to/indexer && python indexer_cli.py --once
```

**3. Systemd Service** (Linux production)
```bash
sudo cp indexer/indexer.service /etc/systemd/system/
sudo systemctl enable indexer
sudo systemctl start indexer
```

**4. Docker Container**
```bash
docker-compose up -d indexer
```

For detailed indexer documentation, see [indexer/README.md](indexer/README.md)

## 🧪 Testing

### Run Tests

```bash
# Install test dependencies
pip install -r tests/requirements.txt

# Run all tests with coverage
pytest tests/ -v --cov=backend --cov-report=html

# Or use the helper script (Windows)
.\run_tests.ps1

# Or use the task runner
python tasks.py test
```

### Test Types

```bash
# Unit tests only
pytest tests/ -v -m unit

# Integration tests only
pytest tests/ -v -m integration

# Run specific test file
pytest tests/test_api.py -v
```

**Coverage Report:** After running tests, open `htmlcov/index.html` for detailed coverage.

## 📊 Monitoring

The application includes built-in monitoring with **Prometheus** and **Grafana**:

### Prometheus Metrics
- HTTP request rates and response times
- Error rates by status code
- Custom application metrics
- Access: http://localhost:9090

### Grafana Dashboards
- Pre-configured "Log Copilot Dashboard"
- Real-time request visualization
- Latency monitoring (P95)
- Status code distribution
- Access: http://localhost:3000 (admin/admin)

For monitoring setup details, see [DOCKER_SETUP.md](DOCKER_SETUP.md#-monitoring-with-prometheus--grafana)

## Development

### Backend Development

The backend uses:
- **FastAPI** for HTTP endpoints
- **LangChain** for RAG pipeline orchestration
- **Chroma** for vector storage and retrieval
- **Ollama** for embeddings and LLM inference
- **Jinja2** for templating system prompts

Key files:
- `app.py`: Main FastAPI application with endpoints
- `deps.py`: Singleton initialization for shared resources
- `rag.py`: RAG pipeline logic (retrieval, prompt assembly, LLM invocation)
- `prompts/system_prompt.j2`: System prompt template

### Frontend Development

The frontend is a simple React app with:
- **Vite** for fast development and building
- **TypeScript** for type safety
- **Inline styles** for simplicity (no CSS frameworks required)

Key files:
- `Chat.tsx`: Main chat UI component
- `api.ts`: API client functions
- `vite.config.ts`: Vite configuration with API proxy

## License

MIT
