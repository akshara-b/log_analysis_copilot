"""
Unit tests for the log indexer.
"""
import pytest
import os
import tempfile
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path

# Mock ollama and chromadb before importing indexer
import sys
sys.modules['ollama'] = MagicMock()
sys.modules['chromadb'] = MagicMock()

from indexer import LogIndexer


@pytest.fixture
def temp_log_dir():
    """Create temporary log directory."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield tmpdir


@pytest.fixture
def mock_collection():
    """Mock Chroma collection."""
    mock = Mock()
    mock.count.return_value = 0
    mock.get.return_value = {'ids': [], 'metadatas': []}
    return mock


@pytest.fixture
def mock_chroma_client(mock_collection):
    """Mock Chroma client."""
    mock = Mock()
    mock.get_collection.return_value = mock_collection
    return mock


@pytest.mark.unit
def test_calculate_file_hash(temp_log_dir):
    """Test file hash calculation."""
    with patch('indexer.LOGS_DIR', temp_log_dir):
        indexer = LogIndexer()
        
        # Create test file
        test_file = os.path.join(temp_log_dir, 'test.log')
        with open(test_file, 'w') as f:
            f.write('test content')
        
        hash1 = indexer._calculate_file_hash(test_file)
        assert hash1 != ""
        assert len(hash1) == 64  # SHA256 hex length
        
        # Same content should produce same hash
        hash2 = indexer._calculate_file_hash(test_file)
        assert hash1 == hash2


@pytest.mark.unit
def test_chunk_text():
    """Test text chunking."""
    with patch('indexer.CHUNK_SIZE', 50):
        with patch('indexer.CHUNK_OVERLAP', 10):
            indexer = LogIndexer()
            
            text = "Line 1\nLine 2\nLine 3\nLine 4\nLine 5"
            chunks = indexer._chunk_text(text)
            
            assert len(chunks) > 0
            assert all(isinstance(c, str) for c in chunks)


@pytest.mark.unit
def test_scan_for_files(temp_log_dir):
    """Test file scanning."""
    with patch('indexer.LOGS_DIR', temp_log_dir):
        with patch('indexer.FILE_EXTENSIONS', ['.log']):
            indexer = LogIndexer()
            
            # Create test files
            log_file = os.path.join(temp_log_dir, 'test.log')
            txt_file = os.path.join(temp_log_dir, 'test.txt')
            
            with open(log_file, 'w') as f:
                f.write('log content')
            with open(txt_file, 'w') as f:
                f.write('txt content')
            
            files = indexer._scan_for_files()
            
            # Should find .log file only
            assert len(files) == 1
            assert log_file in files


@pytest.mark.unit
@patch('indexer.ollama.embeddings')
def test_get_embeddings(mock_embeddings):
    """Test embedding generation."""
    mock_embeddings.return_value = {'embedding': [0.1, 0.2, 0.3]}
    
    indexer = LogIndexer()
    result = indexer._get_embeddings("test text")
    
    assert result == [0.1, 0.2, 0.3]
    mock_embeddings.assert_called_once()


@pytest.mark.unit
def test_remove_file_from_index(mock_collection):
    """Test file removal from index."""
    mock_collection.get.return_value = {
        'ids': ['file1_0', 'file1_1'],
        'metadatas': []
    }
    
    indexer = LogIndexer()
    indexer.collection = mock_collection
    indexer.indexed_files = {'/path/to/file'}
    indexer.file_hashes = {'/path/to/file': 'hash123'}
    
    indexer._remove_file_from_index('/path/to/file')
    
    mock_collection.delete.assert_called_once()
    assert '/path/to/file' not in indexer.indexed_files
    assert '/path/to/file' not in indexer.file_hashes


@pytest.mark.unit
def test_indexer_initialization():
    """Test indexer initialization."""
    indexer = LogIndexer()
    
    assert indexer.indexed_files is not None
    assert indexer.file_hashes is not None
    assert isinstance(indexer.indexed_files, set)
    assert isinstance(indexer.file_hashes, dict)
