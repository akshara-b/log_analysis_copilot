"""
Unit tests for the backend API endpoints.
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


@pytest.mark.unit
def test_health_check():
    """Test the health check endpoint."""
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.unit
@patch('app.run_rag_chain')
def test_chat_endpoint_success(mock_rag_chain, sample_chat_request):
    """Test successful chat request."""
    # Mock RAG chain response
    mock_rag_chain.return_value = (
        "Test answer",
        [{
            'file_name': 'test.log',
            'file_path': '/logs/test.log',
            'start_line': 1,
            'end_line': 10
        }]
    )
    
    response = client.post("/api/chat", json=sample_chat_request)
    
    assert response.status_code == 200
    data = response.json()
    assert 'answer' in data
    assert 'sources' in data
    assert data['answer'] == "Test answer"
    assert len(data['sources']) == 1
    assert data['sources'][0]['file_name'] == 'test.log'


@pytest.mark.unit
def test_chat_endpoint_empty_query():
    """Test chat endpoint with empty query."""
    response = client.post("/api/chat", json={"query": ""})
    assert response.status_code == 400
    assert "empty" in response.json()['detail'].lower()


@pytest.mark.unit
def test_chat_endpoint_whitespace_query():
    """Test chat endpoint with whitespace-only query."""
    response = client.post("/api/chat", json={"query": "   "})
    assert response.status_code == 400


@pytest.mark.unit
@patch('app.run_rag_chain')
def test_chat_endpoint_no_sources(mock_rag_chain):
    """Test chat response with no sources."""
    mock_rag_chain.return_value = ("Answer without sources", [])
    
    response = client.post("/api/chat", json={"query": "test query"})
    
    assert response.status_code == 200
    data = response.json()
    assert data['answer'] == "Answer without sources"
    assert len(data['sources']) == 0


@pytest.mark.unit
@patch('app.run_rag_chain')
def test_chat_endpoint_exception_handling(mock_rag_chain):
    """Test error handling in chat endpoint."""
    mock_rag_chain.side_effect = Exception("Test error")
    
    response = client.post("/api/chat", json={"query": "test query"})
    
    assert response.status_code == 500


@pytest.mark.unit
def test_chat_endpoint_invalid_json():
    """Test chat endpoint with invalid JSON."""
    response = client.post(
        "/api/chat",
        data="invalid json",
        headers={"Content-Type": "application/json"}
    )
    assert response.status_code == 422


@pytest.mark.unit
def test_metrics_endpoint_exists():
    """Test that Prometheus metrics endpoint exists."""
    response = client.get("/metrics")
    assert response.status_code == 200
    assert "python_info" in response.text or "process_" in response.text


@pytest.mark.unit
@patch('app.run_rag_chain')
def test_chat_endpoint_long_query(mock_rag_chain):
    """Test chat endpoint with very long query."""
    mock_rag_chain.return_value = ("Long answer", [])
    
    long_query = "test query " * 1000
    response = client.post("/api/chat", json={"query": long_query})
    
    assert response.status_code == 200
    assert mock_rag_chain.called


@pytest.mark.unit
@patch('app.run_rag_chain')
def test_chat_endpoint_special_characters(mock_rag_chain):
    """Test chat endpoint with special characters in query."""
    mock_rag_chain.return_value = ("Test answer", [])
    
    special_query = "What about @#$%^&*() errors?"
    response = client.post("/api/chat", json={"query": special_query})
    
    assert response.status_code == 200
