"""
Unit tests for dependencies (embeddings, vectorstore, LLM).
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
import sys
import os

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))


@pytest.mark.unit
@patch('chromadb.PersistentClient')
def test_get_chroma_client(mock_client_class):
    """Test getting Chroma client singleton."""
    from deps import get_chroma_client
    
    mock_instance = Mock()
    mock_client_class.return_value = mock_instance
    
    # First call should create client
    client1 = get_chroma_client()
    assert client1 is not None
    
    # Second call should return same instance
    client2 = get_chroma_client()
    assert client1 is client2


@pytest.mark.unit
@patch('deps.get_chroma_client')
def test_get_collection_success(mock_get_client, mock_collection):
    """Test getting collection successfully."""
    from deps import get_collection
    
    mock_client = Mock()
    mock_client.get_collection.return_value = mock_collection
    mock_get_client.return_value = mock_client
    
    collection = get_collection()
    
    assert collection is not None
    assert collection.name == "log_analyzer_index"


@pytest.mark.unit
@patch('deps.get_chroma_client')
def test_get_collection_not_found(mock_get_client):
    """Test handling missing collection."""
    from deps import get_collection
    
    mock_client = Mock()
    mock_client.get_collection.side_effect = Exception("Collection not found")
    mock_get_client.return_value = mock_client
    
    collection = get_collection()
    
    assert collection is None


@pytest.mark.unit
@patch('ollama.embeddings')
def test_get_embeddings(mock_embeddings):
    """Test getting embeddings from Ollama."""
    from deps import get_embeddings
    
    mock_embeddings.return_value = {'embedding': [0.1, 0.2, 0.3]}
    
    result = get_embeddings("test text")
    
    assert result == [0.1, 0.2, 0.3]
    mock_embeddings.assert_called_once()


@pytest.mark.unit
@patch('deps.get_collection')
@patch('deps.get_embeddings')
def test_query_vectorstore_success(mock_embeddings, mock_get_collection, mock_collection, sample_query_results):
    """Test querying vectorstore successfully."""
    from deps import query_vectorstore
    
    mock_embeddings.return_value = [0.1] * 768
    mock_collection.query.return_value = sample_query_results
    mock_get_collection.return_value = mock_collection
    
    results = query_vectorstore("test query")
    
    assert results is not None
    assert 'documents' in results
    assert len(results['documents'][0]) == 2


@pytest.mark.unit
@patch('deps.get_collection')
def test_query_vectorstore_no_collection(mock_get_collection):
    """Test querying when collection doesn't exist."""
    from deps import query_vectorstore
    
    mock_get_collection.return_value = None
    
    results = query_vectorstore("test query")
    
    assert results['documents'] == [[]]
    assert results['metadatas'] == [[]]


@pytest.mark.unit
@patch('deps.get_collection')
@patch('deps.get_embeddings')
def test_query_vectorstore_empty_collection(mock_embeddings, mock_get_collection):
    """Test querying empty collection."""
    from deps import query_vectorstore
    
    mock_embeddings.return_value = [0.1] * 768
    mock_collection = Mock()
    mock_collection.count.return_value = 0
    mock_get_collection.return_value = mock_collection
    
    results = query_vectorstore("test query")
    
    assert results['documents'] == [[]]


@pytest.mark.unit
@patch('ollama.generate')
def test_generate_completion(mock_generate):
    """Test generating completion from Ollama."""
    from deps import generate_completion
    
    mock_generate.return_value = {'response': 'Test response'}
    
    result = generate_completion("Test prompt")
    
    assert result == 'Test response'
    mock_generate.assert_called_once()


@pytest.mark.unit
@patch('deps.get_embeddings')
def test_query_vectorstore_custom_n_results(mock_embeddings, mock_collection):
    """Test querying vectorstore with custom n_results."""
    from deps import query_vectorstore
    
    with patch('deps.get_collection', return_value=mock_collection):
        mock_embeddings.return_value = [0.1] * 768
        
        query_vectorstore("test query", n_results=10)
        
        # Check that query was called with correct n_results
        call_args = mock_collection.query.call_args
        assert call_args[1]['n_results'] == 10
