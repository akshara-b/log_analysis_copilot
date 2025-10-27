"""
Pytest configuration and fixtures.
"""
import sys
import os
import pytest
from unittest.mock import Mock, patch

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))


@pytest.fixture
def mock_chroma_client():
    """Mock Chroma client for testing."""
    mock_client = Mock()
    mock_collection = Mock()
    mock_collection.count.return_value = 10
    mock_collection.name = "log_analyzer_index"
    mock_client.get_collection.return_value = mock_collection
    return mock_client


@pytest.fixture
def mock_collection():
    """Mock Chroma collection for testing."""
    mock_coll = Mock()
    mock_coll.count.return_value = 10
    mock_coll.name = "log_analyzer_index"
    mock_coll.query.return_value = {
        'documents': [['Test log content']],
        'metadatas': [[{
            'file_name': 'test.log',
            'file_path': '/path/to/test.log',
            'start_line': 1,
            'end_line': 10
        }]],
        'distances': [[0.5]]
    }
    return mock_coll


@pytest.fixture
def mock_ollama_embeddings():
    """Mock Ollama embeddings."""
    with patch('ollama.embeddings') as mock:
        mock.return_value = {'embedding': [0.1] * 768}
        yield mock


@pytest.fixture
def mock_ollama_generate():
    """Mock Ollama generate."""
    with patch('ollama.generate') as mock:
        mock.return_value = {
            'response': 'This is a test response from the LLM.'
        }
        yield mock


@pytest.fixture
def sample_query_results():
    """Sample query results from Chroma."""
    return {
        'documents': [[
            'Log entry 1: Error occurred',
            'Log entry 2: Warning message'
        ]],
        'metadatas': [[
            {
                'file_name': 'app.log',
                'file_path': '/logs/app.log',
                'start_line': 10,
                'end_line': 20
            },
            {
                'file_name': 'error.log',
                'file_path': '/logs/error.log',
                'start_line': 5,
                'end_line': 15
            }
        ]],
        'distances': [[0.3, 0.5]]
    }


@pytest.fixture
def sample_chat_request():
    """Sample chat request payload."""
    return {"query": "What errors occurred?"}


@pytest.fixture
def empty_query_results():
    """Empty query results."""
    return {
        'documents': [[]],
        'metadatas': [[]],
        'distances': [[]]
    }
