# Log Copilot Frontend

A Streamlit-based web interface for querying and analyzing logs using natural language.

## Overview

The frontend provides an intuitive chat interface that allows users to ask questions about their logs in natural language. It communicates with the backend API to retrieve relevant log entries and AI-generated responses.

## Features

- 💬 **Chat Interface**: Natural conversation flow for log queries
- 📚 **Source Citations**: View the exact log entries that informed each response
- 🔍 **Context Display**: See file names, line numbers, and paths for all sources
- 🎨 **Modern UI**: Clean, responsive interface built with Streamlit

## Requirements

- Python 3.8+
- Streamlit 1.31.0
- Requests 2.31.0

## Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

## Running the Frontend

1. Ensure the backend API is running on `http://localhost:8443`

2. Start the Streamlit app:
```bash
streamlit run src/app.py
```

3. Open your browser to `http://localhost:8501`

## Configuration

The backend URL is configured in `src/app.py`:
```python
BACKEND_URL = "http://localhost:8443"
```

Modify this if your backend is running on a different host/port.

## Usage

1. Type your question about the logs in the chat input
2. Press Enter to submit
3. View the AI-generated response
4. Click "Sources" to see the relevant log entries that informed the response

## Example Queries

- "Show me all error logs from today"
- "What caused the system crash yesterday?"
- "Find authentication failures in the last hour"
- "Show me database connection errors"

## Project Structure

```
frontend/
├── src/
│   └── app.py          # Main Streamlit application
├── requirements.txt     # Python dependencies
└── README.md           # This file
```

## Troubleshooting

### Cannot connect to backend
- Ensure the backend service is running
- Check the `BACKEND_URL` configuration
- Verify no firewall is blocking port 8443

### Streamlit errors
- Ensure all dependencies are installed: `pip install -r requirements.txt`
- Check Python version compatibility (3.8+)

## Development

To modify the frontend:
1. Edit `src/app.py`
2. Streamlit will auto-reload changes in development mode
3. Refresh your browser to see updates

## API Integration

The frontend communicates with the backend via REST API:
- **Endpoint**: `POST /query`
- **Payload**: `{"query": "your question"}`
- **Response**: JSON with answer and source documents
