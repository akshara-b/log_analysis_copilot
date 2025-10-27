"""
RAG pipeline for retrieval and prompt assembly.
"""
import logging
from typing import List, Dict, Any
from jinja2 import Template
from deps import query_vectorstore, generate_completion, TOP_K, APP_NAME

# Configure logging
logger = logging.getLogger(__name__)


def load_system_prompt() -> str:
    """Load and render the system prompt from Jinja2 template."""
    with open("prompts/system_prompt.j2", "r", encoding="utf-8") as f:
        template = Template(f.read())
    
    return template.render(
        app_name=APP_NAME,
        top_k=TOP_K
    )


def extract_sources(results: dict) -> List[Dict[str, Any]]:
    """
    Extract source metadata from retrieved documents.
    
    Args:
        results: Query results from Chroma
        
    Returns:
        List of source dictionaries with file_name, file_path, start_line, end_line
    """
    sources = []
    if results and 'metadatas' in results and results['metadatas']:
        for metadata_list in results['metadatas']:
            for metadata in metadata_list:
                sources.append({
                    "file_name": metadata.get("file_name", "unknown"),
                    "file_path": metadata.get("file_path", "unknown"),
                    "start_line": metadata.get("start_line", 0),
                    "end_line": metadata.get("end_line", 0)
                })
    return sources


def build_context(results: dict) -> str:
    """
    Build context string from retrieved documents.
    
    Args:
        results: Query results from Chroma
        
    Returns:
        Concatenated context string with source annotations
    """
    context_parts = []
    
    if results and 'documents' in results and 'metadatas' in results:
        documents = results['documents'][0] if results['documents'] else []
        metadatas = results['metadatas'][0] if results['metadatas'] else []
        
        for i, (doc, metadata) in enumerate(zip(documents, metadatas), 1):
            file_name = metadata.get("file_name", "unknown")
            start_line = metadata.get("start_line", 0)
            end_line = metadata.get("end_line", 0)
            
            context_parts.append(
                f"[Source {i}: {file_name}, lines {start_line}-{end_line}]\n{doc}\n"
            )
    
    return "\n".join(context_parts)


def build_prompt(system_prompt: str, question: str, context: str) -> str:
    """
    Build the final prompt for the LLM.
    
    Args:
        system_prompt: Rendered system prompt
        question: User's question
        context: Retrieved context
        
    Returns:
        Complete prompt string
    """
    # If no context, just use system prompt and question
    if not context or context.strip() == "":
        logger.info("No context available, using direct question mode")
        return f"""{system_prompt}

User question: {question}

Note: No relevant log context was found. Please provide a helpful response based on the question."""
    
    return f"""{system_prompt}

User question: {question}

<context>
{context}
</context>

Provide a concise answer based only on the context above. Cite sources by file name and line ranges."""


def run_rag_chain(question: str) -> tuple[str, List[Dict[str, Any]]]:
    """
    Execute the RAG pipeline.
    
    Args:
        question: User's question
        
    Returns:
        Tuple of (answer, sources)
    """
    logger.info(f"Starting RAG chain for question: {question[:100]}...")
    
    # Load system prompt
    logger.info("Loading system prompt...")
    system_prompt = load_system_prompt()
    logger.info(f"System prompt loaded, length: {len(system_prompt)}")
    
    # Retrieve documents
    logger.info("Querying vector store...")
    results = query_vectorstore(question)
    logger.info(f"Vector store query complete. Results keys: {results.keys() if results else 'None'}")
    
    # Extract sources
    logger.info("Extracting sources...")
    sources = extract_sources(results)
    logger.info(f"Extracted {len(sources)} sources")
    
    # Build context
    logger.info("Building context...")
    context = build_context(results)
    
    # Check if we have any context
    if not context or context.strip() == "":
        logger.warning("No context available from vector store, using direct LLM query")
        # Use simplified prompt without context
        prompt = f"""{system_prompt}

User question: {question}

"""
    else:
        logger.info(f"Context built, length: {len(context)}")
        # Build final prompt with context
        logger.info("Building final prompt...")
        prompt = build_prompt(system_prompt, question, context)
    
    logger.info(f"Prompt built, length: {len(prompt)}")
    
    # Get LLM response
    logger.info("Calling LLM...")
    answer = generate_completion(prompt)
    logger.info(f"LLM response received, length: {len(answer)}")
    
    return answer, sources
