"""Day 56 - Complaint Clock Keeper (MVP - Stories 1 & 2).

Story 1: Record a complaint
Story 2: Classify the complaint
"""
import os
import json
import sqlite3
from datetime import date, datetime
from fastapi import FastAPI, Form, HTTPException
from fastapi.responses import HTMLResponse, PlainTextResponse
from jinja2 import Environment, FileSystemLoader, select_autoescape
from pathlib import Path

# Import our modules
from app.inference import classify
from app.store import db

TEAM = "grp01"
GREETING = "Complaint Clock Keeper | Team grp01"
app = FastAPI()
templates = Environment(
    loader=FileSystemLoader(Path(__file__).parent / "templates"), 
    autoescape=select_autoescape()
)

def render(**context):
    number = os.getenv("APP_BUILD_NUMBER", "").strip()
    attempt = os.getenv("APP_BUILD_ATTEMPT", "1").strip()
    build = f"{number}.{attempt}" if number and attempt.isdigit() and int(attempt)>1 else number
    return HTMLResponse(
        templates.get_template("page.html").render(
            greeting=GREETING, 
            team=TEAM, 
            version=os.getenv("APP_VERSION") or "local",
            env=os.getenv("APP_ENV","local"), 
            build=f"Build {build}" if build else "Local build", 
            **context
        ),
        headers={"Cache-Control":"no-store"}
    )

@app.get("/health")
def health():
    return PlainTextResponse("ok")

@app.get("/")
@app.get("/index.html")
def home():
    with db() as conn:
        rows = conn.execute("SELECT COUNT(*) as count FROM complaints").fetchone()
        complaint_count = rows[0] if rows else 0
    
    return render(
        form_enabled=True,
        complaint_count=complaint_count
    )

@app.post("/complaints")
def create(
    text: str = Form(), 
    received_date: date = Form(), 
    channel: str = Form()
):
    if received_date > date.today():
        response = render(
            form_enabled=True, 
            error="Received date cannot be in the future."
        )
        response.status_code = 422
        return response
    
    # Record the complaint
    with db() as conn:
        cid = conn.execute(
            "INSERT INTO complaints(text, received_date, channel) VALUES(?, ?, ?)",
            (text, received_date.isoformat(), channel)
        ).lastrowid
    
    # Classify the complaint
    classification = classify(text)
    
    # Update with classification
    with db() as conn:
        conn.execute(
            "UPDATE complaints SET classification = ? WHERE id = ?",
            (json.dumps(classification), cid)
        )
    
    return render(
        success_message=f"Complaint recorded successfully with ID {cid}",
        form_enabled=True,
        complaint_id=cid
    )

@app.get("/complaints/{cid}")
def detail(cid: int):
    with db() as conn:
        record = conn.execute(
            "SELECT * FROM complaints WHERE id = ?", 
            (cid,)
        ).fetchone()
    
    if not record:
        raise HTTPException(404)
    
    # Parse classification
    classification_data = {}
    if record["classification"]:
        try:
            classification_data = json.loads(record["classification"])
        except:
            pass
    
    return render(
        record=dict(record),
        classification=classification_data
    )

@app.get("/api/complaints")
def api_complaints():
    with db() as conn:
        rows = [dict(x) for x in conn.execute(
            "SELECT id, text, received_date, channel, classification FROM complaints ORDER BY received_date ASC, id ASC"
        )]
    
    # Parse classifications
    for row in rows:
        if row["classification"]:
            try:
                row["classification"] = json.loads(row["classification"])
            except:
                row["classification"] = {}
        else:
            row["classification"] = {}
    
    return rows

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", "8000")))