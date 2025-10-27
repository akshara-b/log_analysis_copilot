import argparse
import os
import json
import time
import hashlib
import logging
import bisect
import traceback
from pathlib import Path
from typing import List, Dict
from tqdm import tqdm
from watchdog.observers import Observer
from watchdog.events import PatternMatchingEventHandler
from langchain_community.embeddings import OllamaEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_text_splitters import RecursiveCharacterTextSplitter

MANIFEST_NAME = ".processed.json"

# Configure a simple logger
logger = logging.getLogger("log_indexer")
handler = logging.StreamHandler()
formatter = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
handler.setFormatter(formatter)
logger.addHandler(handler)
logger.setLevel(logging.INFO)

def load_manifest(persist_dir: Path) -> Dict[str, float]:
    manifest_path = persist_dir / MANIFEST_NAME
    if not manifest_path.exists():
        return {}
    try:
        with open(manifest_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        logger.warning("Could not load manifest: %s", e)
        logger.debug(traceback.format_exc())
        return {}

def save_manifest(persist_dir: Path, data: Dict[str, float]) -> None:
    manifest_path = persist_dir / MANIFEST_NAME
    try:
        # Write atomically: write to temp then replace
        tmp = manifest_path.with_suffix('.tmp')
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2)
        os.replace(str(tmp), str(manifest_path))
    except Exception as e:
        logger.warning("Could not save manifest: %s", e)
        logger.debug(traceback.format_exc())

def make_vectorstore(persist_dir: Path, collection: str) -> Chroma:
    embeddings = OllamaEmbeddings(model="nomic-embed-text")
    return Chroma(
        persist_directory=str(persist_dir),
        collection_name=collection,
        embedding_function=embeddings,
    )

def compute_line_offsets(text: str) -> List[int]:
    """Compute character offsets for each line in the text."""
    offsets = [0]  # Start of first line
    for i, char in enumerate(text):
        if char == '\n':
            offsets.append(i + 1)  # Start of next line
    return offsets

def chunk_text_with_metadata(text: str, file_path: str, mtime: float):
    splitter = RecursiveCharacterTextSplitter(
        separators=["\n\n", "\n", " ", ""],
        chunk_size=2000,
        chunk_overlap=200,
    )
    
    # Compute line offsets for tracking start_line/end_line
    # Compute line offsets for tracking start_line/end_line
    line_offsets = compute_line_offsets(text)
    chunks = splitter.split_text(text)

    # Prepare metadata and IDs for each chunk
    texts, metadatas, ids = [], [], []

    # We'll search forward for each chunk to get a stable character offset even if same text appears
    search_pos = 0
    for chunk in chunks:
        try:
            idx = text.find(chunk, search_pos)
            if idx == -1:
                # Fallback: try from start
                idx = text.find(chunk)
            if idx == -1:
                # As a last resort, use current search_pos
                idx = search_pos

            chunk_start = idx
            chunk_end = idx + len(chunk)
            search_pos = chunk_end

            # Map to line numbers using bisect on line_offsets
            # bisect_right gives the number of offsets <= position, which is the 1-based line index
            start_line = bisect.bisect_right(line_offsets, chunk_start)
            # For end_line use chunk_end-1 to get the line containing the last character
            end_line = bisect.bisect_right(line_offsets, max(chunk_end - 1, 0))

            # Ensure at least 1
            if start_line == 0:
                start_line = 1
            if end_line == 0:
                end_line = 1

            metadata = {
                "file_path": str(file_path),
                "file_name": Path(file_path).name,
                "mtime": int(mtime),
                "start_line": int(start_line),
                "end_line": int(end_line),
                "size_bytes": len(chunk.encode('utf-8'))
            }

            # Generate stable ID
            chunk_id = stable_id(str(file_path), int(start_line), int(end_line))

            texts.append(chunk)
            metadatas.append(metadata)
            ids.append(chunk_id)
        except Exception:
            logger.exception("Error while creating metadata for a chunk")

    return texts, metadatas, ids

def stable_id(file_path: str, start_line: int, end_line: int) -> str:
    return hashlib.sha1(f"{file_path}:{start_line}:{end_line}".encode()).hexdigest()

def index_file(vs: Chroma, manifest: Dict[str, float], persist_dir: Path, path: Path):
    abs_path = str(path.absolute())
    
    try:
        # Check if file needs indexing
        current_mtime = path.stat().st_mtime
        last_indexed = manifest.get(abs_path, 0)
        
        if current_mtime <= last_indexed:
            return  # File hasn't changed
        
        logger.info("Indexing: %s", path.name)
        
        # Read file content
        try:
            with open(path, 'r', encoding='utf-8', errors='ignore') as f:
                text = f.read()
        except Exception as e:
            logger.exception("Error reading %s", path.name)
            return
        
        # Delete existing chunks for this file
        try:
            vs.delete(where={"file_path": abs_path})
        except Exception:
            logger.exception("Error deleting previous chunks for %s", abs_path)
        
        # Create new chunks with metadata
        texts, metadatas, ids = chunk_text_with_metadata(text, abs_path, current_mtime)
        
        # Add to vectorstore
        if texts:
            try:
                vs.add_texts(texts=texts, metadatas=metadatas, ids=ids)
            except Exception:
                logger.exception("Error adding texts for %s", abs_path)
                return

            logger.info("Added %d chunks from %s", len(texts), path.name)

            # Persist if available
            try:
                persist_fn = getattr(vs, "persist", None)
                if callable(persist_fn):
                    persist_fn()
            except Exception:
                logger.debug("Vectorstore persist failed or not supported: %s", traceback.format_exc())

            # Update manifest
            manifest[abs_path] = current_mtime
            save_manifest(persist_dir, manifest)
    
    except Exception as e:
        # Log full exception with traceback
        logger.exception("Error processing %s", path.name)

def initial_sweep(vs: Chroma, manifest: Dict[str, float], persist_dir: Path, watch_dir: Path, patterns: List[str]):
    files = []
    for pattern in patterns:
        files.extend(watch_dir.glob(f"**/{pattern}"))

    if not files:
        logger.info("No matching files found in %s", watch_dir)
        return

    logger.info("Initial indexing of %d files...", len(files))
    for file in tqdm(files):
        index_file(vs, manifest, persist_dir, file)

class LogHandler(PatternMatchingEventHandler):
    def __init__(self, patterns, vs, manifest, persist_dir):
        super().__init__(patterns=patterns)
        self.vs = vs
        self.manifest = manifest
        self.persist_dir = persist_dir
        self.pending = set()
    
    def on_any_event(self, event):
        if event.is_directory:
            return
        
        path = Path(event.src_path)
        if event.event_type in ['created', 'modified']:
            self.pending.add(path)
    
    def process_pending(self):
        if not self.pending:
            return
        
        for path in self.pending:
            time.sleep(0.2)  # Brief debounce
            if path.exists():  # Check if file still exists
                index_file(self.vs, self.manifest, self.persist_dir, path)
        
        self.pending.clear()

def watch_loop(vs: Chroma, manifest: Dict[str, float], persist_dir: Path, watch_dir: Path, 
               patterns: List[str], poll_interval: float):
    # Convert glob patterns to watchdog patterns
    watchdog_patterns = [f"*{p[1:] if p.startswith('*') else p}" for p in patterns]
    
    handler = LogHandler(watchdog_patterns, vs, manifest, persist_dir)
    observer = Observer()
    observer.schedule(handler, str(watch_dir), recursive=True)
    observer.start()
    
    logger.info("\nWatching %s for changes (Ctrl+C to stop)...", watch_dir)
    try:
        while True:
            handler.process_pending()
            time.sleep(poll_interval)
    except KeyboardInterrupt:
        logger.info("\nStopping file watcher...")
        observer.stop()
    observer.join()

def main():
    parser = argparse.ArgumentParser(description="Log file indexer using LangChain and Chroma")
    parser.add_argument("--watch-dir", required=True, type=str, help="Directory to monitor for log files")
    parser.add_argument("--persist-dir", type=str, default="./chroma", help="Chroma persistence directory")
    parser.add_argument("--collection", type=str, default="log_analyzer_index", help="Chroma collection name")
    parser.add_argument("--patterns", type=str, default="*.log,*.txt", help="Comma-separated glob patterns")
    parser.add_argument("--poll-interval", type=float, default=1.0, help="Filesystem watch interval (seconds)")
    
    args = parser.parse_args()
    
    # Convert paths to Path objects
    watch_dir = Path(args.watch_dir).absolute()
    persist_dir = Path(args.persist_dir).absolute()
    
    # Ensure directories exist
    watch_dir.mkdir(parents=True, exist_ok=True)
    persist_dir.mkdir(parents=True, exist_ok=True)
    
    # Load manifest of processed files
    manifest = load_manifest(persist_dir)
    
    # Initialize vectorstore
    vs = make_vectorstore(persist_dir, args.collection)
    
    # Split patterns
    patterns = [p.strip() for p in args.patterns.split(",")]
    
    # Initial indexing of existing files
    initial_sweep(vs, manifest, persist_dir, watch_dir, patterns)
    
    # Start watching for changes
    watch_loop(vs, manifest, persist_dir, watch_dir, patterns, args.poll_interval)

if __name__ == "__main__":
    main()