"""Database utilities for the Day 56 Complaint Clock Keeper."""
import sqlite3
import os
from typing import Optional
from datetime import datetime


def get_db_path() -> str:
    """Get the database path from environment or use default."""
    return os.getenv("DB_PATH", "/tmp/day56.db")


def init_db() -> None:
    """Initialize the database with the complaints table."""
    db_path = get_db_path()
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Create complaints table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS complaints (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticket_number TEXT UNIQUE NOT NULL,
            complaint_text TEXT NOT NULL,
            received_date DATE NOT NULL,
            channel TEXT NOT NULL,
            product TEXT,
            issue_type TEXT,
            urgency TEXT,
            vulnerability_flag BOOLEAN DEFAULT FALSE,
            regulatory_risk_flag BOOLEAN DEFAULT FALSE,
            systemic_flag BOOLEAN DEFAULT FALSE,
            classification_reasons TEXT,
            key_facts TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Create index on ticket_number for faster lookups
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_ticket_number ON complaints(ticket_number)")
    
    conn.commit()
    conn.close()


def save_complaint(complaint_text: str, received_date: str, channel: str) -> str:
    """Save a complaint and return the generated ticket number."""
    # Initialize DB if needed
    init_db()
    
    db_path = get_db_path()
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Generate ticket number: CLK-YEAR-XXXX
    year = received_date.split("-")[0]
    
    # Find the next sequential number for this year
    cursor.execute("""
        SELECT COALESCE(MAX(CAST(SUBSTR(ticket_number, -4) AS INTEGER)), 0) + 1 
        FROM complaints 
        WHERE ticket_number LIKE ?
    """, (f"CLK-{year}-%",))
    
    seq_num = cursor.fetchone()[0]
    ticket_number = f"CLK-{year}-{seq_num:04d}"
    
    # Insert the complaint
    cursor.execute("""
        INSERT INTO complaints (ticket_number, complaint_text, received_date, channel)
        VALUES (?, ?, ?, ?)
    """, (ticket_number, complaint_text, received_date, channel))
    
    conn.commit()
    conn.close()
    
    return ticket_number


def update_complaint_classification(ticket_number: str, classification: dict) -> None:
    """Update a complaint with its classification."""
    init_db()
    
    db_path = get_db_path()
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    cursor.execute("""
        UPDATE complaints SET
            product = ?,
            issue_type = ?,
            urgency = ?,
            vulnerability_flag = ?,
            regulatory_risk_flag = ?,
            systemic_flag = ?,
            classification_reasons = ?,
            key_facts = ?
        WHERE ticket_number = ?
    """, (
        classification.get("product"),
        classification.get("issue_type"),
        classification.get("urgency"),
        classification.get("flags", {}).get("vulnerability", False),
        classification.get("flags", {}).get("regulatory_risk", False),
        classification.get("flags", {}).get("systemic", False),
        classification.get("reasons"),
        str(classification.get("key_facts", [])),
        ticket_number
    ))
    
    conn.commit()
    conn.close()


def get_complaint_by_ticket(ticket_number: str) -> Optional[dict]:
    """Retrieve a complaint by its ticket number."""
    init_db()
    
    db_path = get_db_path()
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT ticket_number, complaint_text, received_date, channel, 
               product, issue_type, urgency,
               vulnerability_flag, regulatory_risk_flag, systemic_flag,
               classification_reasons, key_facts, created_at
        FROM complaints
        WHERE ticket_number = ?
    """, (ticket_number,))
    
    row = cursor.fetchone()
    conn.close()
    
    if row:
        result = dict(row)
        # Convert string representation of key_facts back to list
        if result.get("key_facts"):
            try:
                import ast
                result["key_facts"] = ast.literal_eval(result["key_facts"])
            except:
                result["key_facts"] = []
        else:
            result["key_facts"] = []
        return result
    return None