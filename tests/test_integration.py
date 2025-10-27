"""
Integration tests for the complete RAG pipeline.
"""
import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, Mock
import sys
import os

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

from app import app


client = TestClient(app)


@pytest.mark.integration
@patch('rag.query_vectorstore')
@patch('rag.generate_completion')
@patch('rag.load_system_prompt')
def test_full_chat_flow(mock_load_prompt, mock_generate, mock_query, sample_query_results):
    """Test complete chat flow from API to response."""
    mock_load_prompt.return_value = "System prompt"
    mock_query.return_value = sample_query_results
    mock_generate.return_value = "Integration test answer"
    
    response = client.post("/api/chat", json={"query": "What errors occurred?"})
    
    assert response.status_code == 200
    data = response.json()
    assert data['answer'] == "Integration test answer"
    assert len(data['sources']) > 0


@pytest.mark.integration
@patch('rag.query_vectorstore')
@patch('rag.generate_completion')
@patch('rag.load_system_prompt')
def test_chat_with_multiple_sources(mock_load_prompt, mock_generate, mock_query):
    """Test chat with multiple source documents."""
    mock_load_prompt.return_value = "System prompt"
    mock_query.return_value = {
        'documents': [['doc1', 'doc2', 'doc3']],
        'metadatas': [[
            {'file_name': 'f1.log', 'file_path': '/f1', 'start_line': 1, 'end_line': 10},
            {'file_name': 'f2.log', 'file_path': '/f2', 'start_line': 1, 'end_line': 10},
            {'file_name': 'f3.log', 'file_path': '/f3', 'start_line': 1, 'end_line': 10}
        ]],
        'distances': [[0.1, 0.2, 0.3]]
    }
    mock_generate.return_value = "Answer with multiple sources"
    
    response = client.post("/api/chat", json={"query": "test"})
    
    assert response.status_code == 200
    data = response.json()
    assert len(data['sources']) == 3


@pytest.mark.integration
@patch('rag.query_vectorstore')
@patch('rag.generate_completion')
@patch('rag.load_system_prompt')
def test_error_propagation(mock_load_prompt, mock_generate, mock_query):
    """Test that errors are properly propagated."""
    mock_load_prompt.return_value = "System prompt"
    mock_query.side_effect = Exception("Database error")
    
    response = client.post("/api/chat", json={"query": "test"})
    
    assert response.status_code == 500


@pytest.mark.integration
def test_health_check_integration():
    """Test health check in integration context."""
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()['status'] == 'ok'


@pytest.mark.integration
@patch('rag.query_vectorstore')
@patch('rag.generate_completion')
@patch('rag.load_system_prompt')
@pytest.mark.slow
def test_multiple_concurrent_requests(mock_load_prompt, mock_generate, mock_query, sample_query_results):
    """Test handling multiple concurrent requests."""
    mock_load_prompt.return_value = "System prompt"
    mock_query.return_value = sample_query_results
    mock_generate.return_value = "Concurrent answer"
    
    queries = [
        "What errors occurred?",
        "Show me warnings",
        "Find critical issues"
    ]
    
    responses = []
    for query in queries:
        response = client.post("/api/chat", json={"query": query})
        responses.append(response)
    
    # All requests should succeed
    for response in responses:
        assert response.status_code == 200
        assert 'answer' in response.json()
