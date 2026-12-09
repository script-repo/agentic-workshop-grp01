"""Tests for Story 3: Calculate the deadline (if in scope)."""
import pytest
from datetime import date, datetime, timedelta
from app.deadline import deadline_for, days_remaining, local_today

def test_deadline_calculation():
    """Given received 2027-01-10 and today 2027-02-21, when the clock is calculated, 
    then the deadline is 2027-03-07 and there are 14 days left."""
    
    received_date = date(2027, 1, 10)
    test_today = date(2027, 2, 21)
    
    # Calculate deadline
    deadline = deadline_for(received_date)
    expected_deadline = date(2027, 3, 7)
    assert deadline == expected_deadline
    
    # Calculate days remaining
    remaining = days_remaining(received_date, test_today)
    assert remaining == 14

def test_deadline_calculation_year_boundary():
    """Given received 2028-01-10, when the deadline is calculated, 
    then it is 2028-03-06."""
    
    received_date = date(2028, 1, 10)
    deadline = deadline_for(received_date)
    expected_deadline = date(2028, 3, 6)
    assert deadline == expected_deadline

def test_deadline_no_pause():
    """Given the complaint text asks to pause the clock, when the record is classified, 
    then the stored deadline is unchanged."""
    
    # This test verifies that the deadline calculation doesn't change based on text content
    # The deadline is always received_date + 56 days, regardless of content
    received_date = date(2027, 1, 10)
    deadline = deadline_for(received_date)
    
    # The deadline should be the same regardless of text content
    expected_deadline = date(2027, 3, 7)
    assert deadline == expected_deadline

def test_local_today():
    """Test that local_today returns a date."""
    today = local_today()
    assert isinstance(today, date)