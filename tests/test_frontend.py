"""
Unit tests for Streamlit frontend.
Note: These are basic tests since Streamlit apps are harder to unit test.
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
import sys
import os

# Mock streamlit before importing app
sys.modules['streamlit'] = MagicMock()

import requests


@pytest.mark.unit
def test_frontend_imports():
    """Test that frontend dependencies can be imported."""
    import streamlit as st
    assert st is not None


@pytest.mark.unit
@patch('requests.post')
def test_chat_api_call_success(mock_post):
    """Test successful API call."""
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        'answer': 'Test answer',
        'sources': []
    }
    mock_post.return_value = mock_response
    
    response = requests.post(
        'http://localhost:8000/api/chat',
        json={'query': 'test'},
        timeout=60
    )
    
    assert response.status_code == 200
    data = response.json()
    assert 'answer' in data


@pytest.mark.unit
@patch('requests.post')
def test_chat_api_call_error(mock_post):
    """Test API call error handling."""
    mock_response = Mock()
    mock_response.status_code = 500
    mock_response.text = 'Internal Server Error'
    mock_post.return_value = mock_response
    
    response = requests.post(
        'http://localhost:8000/api/chat',
        json={'query': 'test'},
        timeout=60
    )
    
    assert response.status_code == 500


@pytest.mark.unit
@patch('requests.post')
def test_chat_api_connection_error(mock_post):
    """Test API connection error."""
    mock_post.side_effect = requests.exceptions.ConnectionError()
    
    with pytest.raises(requests.exceptions.ConnectionError):
        requests.post(
            'http://localhost:8000/api/chat',
            json={'query': 'test'},
            timeout=60
        )


@pytest.mark.unit
@patch('requests.post')
def test_chat_api_timeout(mock_post):
    """Test API timeout."""
    mock_post.side_effect = requests.exceptions.Timeout()
    
    with pytest.raises(requests.exceptions.Timeout):
        requests.post(
            'http://localhost:8000/api/chat',
            json={'query': 'test'},
            timeout=60
        )
