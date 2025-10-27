# Log File Indexer

A Python CLI tool that watches a directory for log files and indexes them into a Chroma vector database using LangChain and Ollama embeddings.

## Prerequisites

1. Python 3.10+
2. Ollama installed and running locally
3. `nomic-embed-text` model pulled in Ollama

## Setup

1. Ensure Ollama is running and the required model is available:
```bash
ollama pull nomic-embed-text
```

2. Install dependencies:
```bash
pip install langchain langchain-community langchain-text-splitters chromadb watchdog tqdm
```

## Usage

Basic usage:
```bash
python index_logs.py --watch-dir ./logs --persist-dir ./chroma --collection log_analyzer_index
```

### Arguments

- `--watch-dir` (required): Directory to monitor for new/updated files
- `--persist-dir` (default: ./chroma): Chroma persistence directory
- `--collection` (default: log_analyzer_index): Chroma collection name
- `--patterns` (default: *.log,*.txt): Comma-separated glob patterns
- `--poll-interval` (default: 1.0): Filesystem watch interval in seconds

## Features

- Continuously watches for new/changed log files
- Processes .log and .txt files (configurable via --patterns)
- Chunks files using RecursiveCharacterTextSplitter
- Indexes chunks with metadata (file path, line numbers, etc.)
- Uses nomic-embed-text model for embeddings
- Maintains a manifest of processed files to avoid duplicate work
- Re-indexes files when they change
- Preserves line number information for each chunk

## Notes

- The process runs indefinitely until interrupted with Ctrl+C
- Files are chunked with 2000-character chunks and 200-character overlap
- Metadata includes file path, name, modification time, and line numbers
- Uses a persistent Chroma database for vector storage
- Maintains a .processed.json manifest in the persist directory