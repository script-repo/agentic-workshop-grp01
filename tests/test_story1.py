"""Tests for Story 1: Log a complaint and see it saved."""
import os
import tempfile
import sqlite3
from fastapi.testclient import TestClient
from app.main import app
from app.database import get_db_path, init_db

client = TestClient(app)


def setup_function():
    """Ensure clean database for each test."""
    # Create a new temporary database file for each test
    temp_db_fd, temp_db_path = tempfile.mkstemp(suffix='.db')
    os.environ['DB_PATH'] = temp_db_path
    init_db()
    
    # Close the file descriptor
    os.close(temp_db_fd)


def teardown_function():
    """Clean up the temporary database file after each test."""
    db_path = os.environ.get('DB_PATH')
    if db_path and os.path.exists(db_path):
        os.unlink(db_path)


def test_log_complaint_story_1():
    """Test the main requirement from Story 1."""
    # Test the example from the spec
    response = client.post("/log-complaint", data={
        "complaint_text": "Customer was charged $50 overdraft fee without authorization",
        "received_date": "2027-01-10",
        "channel": "web"
    })
    
    # Should redirect to confirmation page
    assert response.status_code == 200
    assert "Complaint logged successfully!" in response.text
    assert "Ticket Number: CLK-2027-0001" in response.text
    
    # Verify we can retrieve the complaint
    response = client.get("/complaint?ticket_number=CLK-2027-0001")
    assert response.status_code == 200
    assert "CLK-2027-0001" in response.text
    assert "2027-01-10" in response.text
    assert "web" in response.text
    assert "Customer was charged $50 overdraft fee without authorization" in response.text


def test_log_multiple_complaints_same_year():
    """Test that multiple complaints in the same year get sequential numbers."""
    # Log first complaint
    response = client.post("/log-complaint", data={
        "complaint_text": "First complaint",
        "received_date": "2027-01-15",
        "channel": "email"
    })
    assert response.status_code == 200
    assert "Ticket Number: CLK-2027-0001" in response.text
    
    # Log second complaint
    response = client.post("/log-complaint", data={
        "complaint_text": "Second complaint",
        "received_date": "2027-01-16",
        "channel": "phone"
    })
    assert response.status_code == 200
    assert "Ticket Number: CLK-2027-0002" in response.text


def test_log_complaint_different_years():
    """Test that complaints in different years restart numbering."""
    # Log complaint in 2027
    response = client.post("/log-complaint", data={
        "complaint_text": "2027 complaint",
        "received_date": "2027-01-10",
        "channel": "web"
    })
    assert response.status_code == 200
    assert "Ticket Number: CLK-2027-0001" in response.text
    
    # Log complaint in 2028
    response = client.post("/log-complaint", data={
        "complaint_text": "2028 complaint",
        "received_date": "2028-01-10",
        "channel": "web"
    })
    assert response.status_code == 200
    assert "Ticket Number: CLK-2028-0001" in response.text


def test_view_nonexistent_complaint():
    """Test viewing a complaint that doesn't exist."""
    response = client.get("/complaint?ticket_number=CLK-9999-9999")
    assert response.status_code == 200
    assert "not found" in response.text.lower()


def test_view_complaint_form():
    """Test that the view complaint form loads."""
    response = client.get("/view-complaint")
    assert response.status_code == 200
    assert "Ticket Number" in response.text


def test_log_complaint_form():
    """Test that the log complaint form loads."""
    response = client.get("/log-complaint")
    assert response.status_code == 200
    assert "Complaint Text" in response.text