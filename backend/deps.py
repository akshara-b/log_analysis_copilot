"""
Shared dependencies for the RAG chatbot.
Initializes embeddings, vector store, retriever, and LLM as singletons.
"""
import os
import logging
from typing import Optional
from dotenv import load_dotenv
import chromadb
from chromadb.config import Settings
import ollama

# Configure logging
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

# Configuration
PERSIST_DIR = os.getenv("PERSIST_DIR", "./chroma")
COLLECTION_NAME = os.getenv("COLLECTION_NAME", "log_analyzer_index")
EMBED_MODEL = os.getenv("EMBED_MODEL", "nomic-embed-text")
LLM_MODEL = os.getenv("LLM_MODEL", "llama3.1")
TOP_K = int(os.getenv("TOP_K", "5"))
TEMPERATURE = float(os.getenv("TEMPERATURE", "0.2"))
APP_NAME = os.getenv("APP_NAME", "Log Analyzer Copilot")

# Singletons
_chroma_client: Optional[chromadb.PersistentClient] = None
_collection = None


def get_chroma_client() -> chromadb.PersistentClient:
    """Get or create the Chroma client singleton."""
    global _chroma_client
    if _chroma_client is None:
        _chroma_client = chromadb.PersistentClient(path=PERSIST_DIR)
    return _chroma_client


def get_collection():
    """Get or create the collection singleton."""
    global _collection
    if _collection is None:
        try:
            client = get_chroma_client()
            _collection = client.get_collection(name=COLLECTION_NAME)
            logger.info(f"Collection '{COLLECTION_NAME}' loaded successfully")
        except Exception as e:
            logger.warning(f"Collection '{COLLECTION_NAME}' not found: {e}")
            _collection = None
    return _collection


def get_embeddings(text: str) -> list[float]:
    """Get embeddings for text using Ollama."""
    response = ollama.embeddings(model=EMBED_MODEL, prompt=text)
    return response['embedding']


def query_vectorstore(query: str, n_results: int = None) -> dict:
    """Query the vector store and return results."""
    if n_results is None:
        n_results = TOP_K
    
    logger.info(f"Querying vectorstore for: '{query[:50]}...' with n_results={n_results}")
    
    try:
        collection = get_collection()
        
        # If collection doesn't exist, return empty results
        if collection is None:
            logger.warning("No collection available, returning empty results")
            return {'documents': [[]], 'metadatas': [[]], 'distances': [[]]}
        
        try:
            count = collection.count()
            logger.info(f"Collection retrieved: {collection.name}, count: {count}")
        except Exception as e:
            logger.warning(f"Could not get collection count: {e}")
        
        # If collection is empty, return empty results
        if collection.count() == 0:
            logger.warning("Collection is empty, returning empty results")
            return {'documents': [[]], 'metadatas': [[]], 'distances': [[]]}
        
        logger.info("Generating query embedding...")
        query_embedding = get_embeddings(query)
        logger.info(f"Query embedding generated, dimension: {len(query_embedding)}")
        
        logger.info("Executing collection query...")
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results,
            include=['documents', 'metadatas', 'distances']
        )
        logger.info(f"Query results: {len(results.get('documents', [[]])[0])} documents retrieved")
        
        return results
    except Exception as e:
        logger.error(f"Error querying vectorstore: {e}", exc_info=True)
        # Return empty results instead of crashing
        return {'documents': [[]], 'metadatas': [[]], 'distances': [[]]}


def generate_completion(prompt: str) -> str:
    """Generate completion using Ollama LLM."""
    logger.info(f"Generating completion with model: {LLM_MODEL}, prompt length: {len(prompt)}")
    
    try:
        response = ollama.generate(
            model=LLM_MODEL,
            prompt=prompt,
            options={
                'temperature': TEMPERATURE
            }
        )
        answer = response['response']
        logger.info(f"Completion generated, response length: {len(answer)}")
        return answer
    except Exception as e:
        logger.error(f"Error generating completion: {e}", exc_info=True)
        raise

