"""Tests for Story 2: View automatic classification."""
import os
import tempfile
import json
from fastapi.testclient import TestClient
from app.main import app
from app.database import get_db_path, init_db, update_complaint_classification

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


def test_view_classification_story_2():
    """Test the main requirement from Story 2."""
    # First, log a complaint
    response = client.post("/log-complaint", data={
        "complaint_text": "Customer was charged $50 overdraft fee without authorization",
        "received_date": "2027-01-10",
        "channel": "web"
    })
    
    assert response.status_code == 200
    assert "Ticket Number: CLK-2027-0001" in response.text
    
    # Manually add classification (since we're testing the display, not the classification logic)
    classification_data = {
        "product": "chequing_savings",
        "issue_type": "fees_charges",
        "urgency": "medium",
        "flags": {
            "vulnerability": False,
            "regulatory_risk": False,
            "systemic": False
        },
        "reasons": "Classified as chequing_savings/fees_charges/medium based on keyword matching",
        "key_facts": ["Overdraft fee mentioned"]
    }
    
    update_complaint_classification("CLK-2027-0001", classification_data)
    
    # View the complaint to check classification
    response = client.get("/complaint?ticket_number=CLK-2027-0001")
    assert response.status_code == 200
    assert "CLK-2027-0001" in response.text
    assert "chequing_savings" in response.text
    assert "fees_charges" in response.text
    assert "medium" in response.text
    # Should not have any flags set
    assert "Vulnerability" not in response.text
    assert "Regulatory Risk" not in response.text
    assert "Systemic" not in response.text


def test_view_classification_with_flags():
    """Test viewing a complaint with flags set."""
    # First, log a complaint
    response = client.post("/log-complaint", data={
        "complaint_text": "Elderly customer had money stolen from account, FCAC mentioned",
        "received_date": "2027-01-10",
        "channel": "phone"
    })
    
    assert response.status_code == 200
    assert "Ticket Number: CLK-2027-0001" in response.text
    
    # Manually add classification with flags
    classification_data = {
        "product": "chequing_savings",
        "issue_type": "fraud_unauthorized",
        "urgency": "high",
        "flags": {
            "vulnerability": True,
            "regulatory_risk": True,
            "systemic": False
        },
        "reasons": "High urgency due to fraud and vulnerable customer",
        "key_facts": ["Fraud mentioned", "Elderly customer"]
    }
    
    update_complaint_classification("CLK-2027-0001", classification_data)
    
    # View the complaint to check classification
    response = client.get("/complaint?ticket_number=CLK-2027-0001")
    assert response.status_code == 200
    assert "CLK-2027-0001" in response.text
    assert "chequing_savings" in response.text
    assert "fraud_unauthorized" in response.text
    assert "high" in response.text
    # Should have flags set
    assert "Vulnerability" in response.text
    assert "Regulatory Risk" in response.text
    assert "Systemic" not in response.text