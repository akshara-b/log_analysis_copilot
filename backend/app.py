"""
FastAPI application for Log RAG Chatbot.
"""
import time
import logging
from typing import List
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from prometheus_fastapi_instrumentator import Instrumentator
from rag import run_rag_chain

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Log RAG Chatbot API",
    description="RAG-powered chatbot for log analysis",
    version="1.0.0"
)

# Enable CORS - allow all origins for development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize Prometheus metrics
Instrumentator().instrument(app).expose(app)


# Request/Response models
class ChatRequest(BaseModel):
    query: str = Field(..., min_length=1, description="User's question")


class Source(BaseModel):
    file_name: str
    file_path: str
    start_line: int
    end_line: int


class ChatResponse(BaseModel):
    answer: str
    sources: List[Source]


@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "ok"}


@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Process a chat query and return answer with sources.
    
    Args:
        request: ChatRequest with user's query
        
    Returns:
        ChatResponse with answer and sources
    """
    logger.info("=== Received POST /api/chat request ===")
    logger.info(f"Request body: {request}")
    
    # Validate and clean query
    query = request.query.strip()
    if not query:
        logger.error("Empty query received")
        raise HTTPException(status_code=400, detail="Query cannot be empty")
    
    logger.info(f"Processing query: {query[:100]}...")
    start_time = time.time()
    
    try:
        # Run RAG pipeline
        logger.info("Calling run_rag_chain...")
        answer, sources = run_rag_chain(query)
        logger.info(f"RAG chain completed. Answer length: {len(answer)}, Sources: {len(sources)}")
        
        # Log metrics
        elapsed = time.time() - start_time
        logger.info(
            f"Query processed in {elapsed:.2f}s, "
            f"retrieved {len(sources)} sources"
        )
        
        response = ChatResponse(
            answer=answer,
            sources=[Source(**src) for src in sources]
        )
        logger.info("Sending response to client")
        return response
        
    except ConnectionError as e:
        logger.error(f"Failed to connect to Ollama: {e}", exc_info=True)
        raise HTTPException(
            status_code=503,
            detail="Cannot connect to Ollama. Please ensure Ollama is running at http://localhost:11434"
        )
    except Exception as e:
        logger.error(f"Error processing query: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Error processing query: {str(e)}"
        )


if __name__ == "__main__":
    import uvicorn
    logger.info("Starting FastAPI server on http://127.0.0.1:8443")
    uvicorn.run(app, host="localhost", port=8443, log_level="info")
