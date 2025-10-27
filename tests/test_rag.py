"""
Unit tests for RAG pipeline functionality.
"""
import pytest
from unittest.mock import Mock, patch, mock_open
import sys
import os

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

from rag import (
    load_system_prompt,
    extract_sources,
    build_context,
    build_prompt,
    run_rag_chain
)


@pytest.mark.unit
def test_load_system_prompt():
    """Test loading and rendering system prompt."""
    mock_template = "{{ app_name }} - Top K: {{ top_k }}"
    
    with patch('builtins.open', mock_open(read_data=mock_template)):
        with patch('rag.APP_NAME', 'Test App'):
            with patch('rag.TOP_K', 5):
                result = load_system_prompt()
                assert 'Test App' in result
                assert '5' in result


@pytest.mark.unit
def test_extract_sources_with_data(sample_query_results):
    """Test extracting sources from query results."""
    sources = extract_sources(sample_query_results)
    
    assert len(sources) == 2
    assert sources[0]['file_name'] == 'app.log'
    assert sources[0]['start_line'] == 10
    assert sources[1]['file_name'] == 'error.log'


@pytest.mark.unit
def test_extract_sources_empty(empty_query_results):
    """Test extracting sources from empty results."""
    sources = extract_sources(empty_query_results)
    assert len(sources) == 0


@pytest.mark.unit
def test_extract_sources_none():
    """Test extracting sources from None results."""
    sources = extract_sources(None)
    assert len(sources) == 0


@pytest.mark.unit
def test_build_context_with_data(sample_query_results):
    """Test building context from query results."""
    context = build_context(sample_query_results)
    
    assert 'Log entry 1' in context
    assert 'Log entry 2' in context
    assert 'app.log' in context
    assert 'error.log' in context
    assert '10-20' in context


@pytest.mark.unit
def test_build_context_empty(empty_query_results):
    """Test building context from empty results."""
    context = build_context(empty_query_results)
    assert context == ""


@pytest.mark.unit
def test_build_context_none():
    """Test building context from None results."""
    context = build_context(None)
    assert context == ""


@pytest.mark.unit
def test_build_prompt_with_context():
    """Test building prompt with context."""
    system_prompt = "You are a helpful assistant."
    question = "What errors occurred?"
    context = "Error log entry 1\nError log entry 2"
    
    prompt = build_prompt(system_prompt, question, context)
    
    assert system_prompt in prompt
    assert question in prompt
    assert context in prompt
    assert '<context>' in prompt


@pytest.mark.unit
def test_build_prompt_without_context():
    """Test building prompt without context."""
    system_prompt = "You are a helpful assistant."
    question = "What errors occurred?"
    context = ""
    
    prompt = build_prompt(system_prompt, question, context)
    
    assert system_prompt in prompt
    assert question in prompt
    assert "No relevant log context" in prompt


@pytest.mark.unit
@patch('rag.load_system_prompt')
@patch('rag.query_vectorstore')
@patch('rag.generate_completion')
def test_run_rag_chain_success(mock_generate, mock_query, mock_load_prompt, sample_query_results):
    """Test complete RAG chain execution."""
    mock_load_prompt.return_value = "System prompt"
    mock_query.return_value = sample_query_results
    mock_generate.return_value = "Generated answer"
    
    answer, sources = run_rag_chain("Test question")
    
    assert answer == "Generated answer"
    assert len(sources) == 2
    assert mock_load_prompt.called
    assert mock_query.called
    assert mock_generate.called


@pytest.mark.unit
@patch('rag.load_system_prompt')
@patch('rag.query_vectorstore')
@patch('rag.generate_completion')
def test_run_rag_chain_no_results(mock_generate, mock_query, mock_load_prompt, empty_query_results):
    """Test RAG chain with no search results."""
    mock_load_prompt.return_value = "System prompt"
    mock_query.return_value = empty_query_results
    mock_generate.return_value = "No context available"
    
    answer, sources = run_rag_chain("Test question")
    
    assert "No context available" in answer
    assert len(sources) == 0


@pytest.mark.unit
def test_build_prompt_escapes_special_chars():
    """Test that special characters are handled correctly."""
    system_prompt = "System"
    question = "What about <script>alert('xss')</script>?"
    context = "Some context"
    
    prompt = build_prompt(system_prompt, question, context)
    
    assert question in prompt
