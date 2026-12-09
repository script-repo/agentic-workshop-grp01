"""Test configuration and fixtures."""
import os
import tempfile
import pytest
from app.main import app
from app.store import db

@pytest.fixture
def client():
    """Test client fixture."""
    from fastapi.testclient import TestClient
    with TestClient(app) as c:
        yield c

@pytest.fixture
def temp_db():
    """Temporary database for testing."""
    # Create a temporary database file
    temp_db_path = tempfile.mktemp(suffix='.db')
    old_db_path = os.getenv('DB_PATH')
    
    # Set the DB_PATH environment variable
    os.environ['DB_PATH'] = temp_db_path
    
    # Initialize the database
    with db() as conn:
        pass  # This will create the tables
    
    yield temp_db_path
    
    # Cleanup
    if old_db_path:
        os.environ['DB_PATH'] = old_db_path
    else:
        os.environ.pop('DB_PATH', None)
    
    try:
        os.unlink(temp_db_path)
    except:
        pass

@pytest.fixture
def mock_llm_env():
    """Set MOCK_LLM environment variable for testing."""
    old_value = os.getenv('MOCK_LLM')
    os.environ['MOCK_LLM'] = '1'
    yield
    if old_value:
        os.environ['MOCK_LLM'] = old_value
    else:
        os.environ.pop('MOCK_LLM', None)