"""Day 56 - Lab 2 FastAPI app.

Replaces the Lab 0 hello app. Keep the contract:
  * `python -m app.main` starts the server on 0.0.0.0:8000
  * GET /health returns 200 "ok"
"""
import html
import os
import json
from fastapi import FastAPI, Request, Form, Depends, BackgroundTasks
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from typing import Optional
from app.database import save_complaint, get_complaint_by_ticket, update_complaint_classification, init_db
from app.classifier import classify_complaint

TEAM = "grp01"
GREETING = "Complaint Clock Keeper | Team Purple Fox"  # Lab 0 smoke test: change only this heading.

app = FastAPI()

# Initialize database on startup
@app.on_event("startup")
async def startup_event():
    init_db()

# For now, we'll embed the template directly since we don't have a templates directory yet
def page(title: str, content: str) -> str:
    env = html.escape(os.getenv("APP_ENV", "local"))
    version = html.escape(os.getenv("APP_VERSION") or "local")
    number = os.getenv("APP_BUILD_NUMBER", "").strip()
    attempt = os.getenv("APP_BUILD_ATTEMPT", "1").strip()
    build = f"{number}.{attempt}" if number and attempt.isdigit() and int(attempt) > 1 else number
    build_label = f"Build {html.escape(build)}" if build else "Local build"
    return (
        "<!doctype html><html lang='en'><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width, initial-scale=1'>"
        "<title>Day 56 - " + html.escape(title) + "</title><style>"
        "body{font-family:system-ui,sans-serif;margin:clamp(1rem,5vw,3rem);padding-bottom:7rem}"
        "form{margin:1rem 0;display:flex;flex-direction:column;gap:1rem;max-width:600px}"
        "input,textarea,select{padding:.5rem;font:inherit;border:1px solid #ccc;border-radius:4px}"
        "button{padding:.75rem 1rem;background:#4f46e5;color:white;border:none;border-radius:4px;cursor:pointer;width:fit-content}"
        "button:hover{background:#4338ca}"
        ".confirmation{padding:1rem;background:#ecfdf5;border:1px solid #4ade80;border-radius:4px;margin:1rem 0}"
        ".error{padding:1rem;background:#fee2e2;border:1px solid #f87171;border-radius:4px;margin:1rem 0}"
        ".ticket-display{font-size:1.5rem;font-weight:bold;color:#0f766e}"
        ".classification{padding:1rem;background:#f0f9ff;border:1px solid #7dd3fc;border-radius:4px;margin:1rem 0}"
        ".flag{display:inline-block;padding:.25rem .5rem;background:#fecaca;border:1px solid #f87171;border-radius:4px;margin-right:.5rem;margin-bottom:.5rem;font-size:.8rem}"
        ".build-badge{position:fixed;left:max(1rem,env(safe-area-inset-left));"
        "bottom:max(1rem,env(safe-area-inset-bottom));z-index:10;box-sizing:border-box;"
        "max-width:calc(100vw - 2rem);padding:.65rem .85rem;border:1px solid #bfb0ea;"
        "border-radius:.65rem;background:#21163a;color:#fff;line-height:1.35;"
        "box-shadow:0 3px 14px #21163a30;font-size:.8rem;overflow-wrap:anywhere}"
        ".build-badge code{font-size:.83rem;color:#f0e6ff}"
        "</style></head><body>"
        f"<h1>{html.escape(GREETING)}</h1>"
        f"<h2>{html.escape(title)}</h2>"
        f"<p>Team: <b>{html.escape(TEAM)}</b></p>"
        "<p><i>Fictional workshop app. Synthetic data only.</i></p>"
        f"{content}"
        f"<footer class='build-badge' aria-label='Running build' title='Image tag: {version}'>"
        f"<b>{env}</b> &middot; <code>{build_label}</code></footer>"
        "</body></html>"
    )

@app.get("/health")
async def health():
    return "ok"

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    content = """
    <p>Welcome to the Complaint Clock Keeper application.</p>
    <p><a href="/log-complaint">Log a new complaint</a></p>
    <p><a href="/view-complaint">View an existing complaint</a></p>
    """
    return HTMLResponse(content=page("Home", content), headers={"Cache-Control": "no-store"})

@app.get("/log-complaint", response_class=HTMLResponse)
async def log_complaint_form(request: Request):
    content = """
    <form method="POST" action="/log-complaint">
        <div>
            <label for="complaint_text">Complaint Text:</label>
            <textarea id="complaint_text" name="complaint_text" rows="4" required></textarea>
        </div>
        <div>
            <label for="received_date">Received Date:</label>
            <input type="date" id="received_date" name="received_date" required>
        </div>
        <div>
            <label for="channel">Channel:</label>
            <select id="channel" name="channel" required>
                <option value="">Select a channel</option>
                <option value="web">Web</option>
                <option value="email">Email</option>
                <option value="phone">Phone</option>
                <option value="mail">Mail</option>
                <option value="in_person">In Person</option>
            </select>
        </div>
        <button type="submit">Log Complaint</button>
    </form>
    <script>
        // Set default date to today
        document.getElementById('received_date').valueAsDate = new Date();
    </script>
    """
    return HTMLResponse(content=page("Log Complaint", content), headers={"Cache-Control": "no-store"})

def classify_and_save_complaint(ticket_number: str, complaint_text: str):
    """Background task to classify a complaint and save the classification."""
    try:
        classification = classify_complaint(complaint_text)
        update_complaint_classification(ticket_number, classification)
    except Exception as e:
        # Log error but don't fail the request
        print(f"Error classifying complaint {ticket_number}: {e}")

@app.post("/log-complaint", response_class=HTMLResponse)
async def log_complaint(
    request: Request,
    background_tasks: BackgroundTasks,
    complaint_text: str = Form(...),
    received_date: str = Form(...),
    channel: str = Form(...)
):
    try:
        ticket_number = save_complaint(complaint_text, received_date, channel)
        
        # Start background task to classify the complaint
        background_tasks.add_task(classify_and_save_complaint, ticket_number, complaint_text)
        
        content = f"""
        <div class="confirmation">
            <p>Complaint logged successfully!</p>
            <p class="ticket-display">Ticket Number: {html.escape(ticket_number)}</p>
            <p>Classification will be processed in the background.</p>
        </div>
        <p><a href="/complaint?ticket_number={html.escape(ticket_number)}">View Complaint</a></p>
        <p><a href="/log-complaint">Log another complaint</a></p>
        <p><a href="/">Return to home</a></p>
        """
        return HTMLResponse(content=page("Complaint Logged", content), headers={"Cache-Control": "no-store"})
    except Exception as e:
        content = f"""
        <div class="error">
            <p>Error logging complaint: {html.escape(str(e))}</p>
        </div>
        <p><a href="/log-complaint">Try again</a></p>
        """
        return HTMLResponse(content=page("Error", content), headers={"Cache-Control": "no-store"})

@app.get("/view-complaint", response_class=HTMLResponse)
async def view_complaint_form(request: Request):
    content = """
    <form method="GET" action="/complaint">
        <div>
            <label for="ticket_number">Ticket Number:</label>
            <input type="text" id="ticket_number" name="ticket_number" placeholder="CLK-2027-0001" required>
        </div>
        <button type="submit">View Complaint</button>
    </form>
    """
    return HTMLResponse(content=page("View Complaint", content), headers={"Cache-Control": "no-store"})

@app.get("/complaint", response_class=HTMLResponse)
async def view_complaint(ticket_number: str):
    complaint = get_complaint_by_ticket(ticket_number)
    if complaint:
        # Format the classification display
        classification_section = ""
        if complaint.get("product") and complaint.get("issue_type") and complaint.get("urgency"):
            classification_html = f"""
            <div class="classification">
                <h4>Classification</h4>
                <p><strong>Product:</strong> {html.escape(complaint['product'])}</p>
                <p><strong>Issue Type:</strong> {html.escape(complaint['issue_type'])}</p>
                <p><strong>Urgency:</strong> {html.escape(complaint['urgency'])}</p>
                """
            
            # Add flags if any are set
            flags = []
            if complaint.get("vulnerability_flag"):
                flags.append('<span class="flag">Vulnerability</span>')
            if complaint.get("regulatory_risk_flag"):
                flags.append('<span class="flag">Regulatory Risk</span>')
            if complaint.get("systemic_flag"):
                flags.append('<span class="flag">Systemic</span>')
            
            if flags:
                classification_html += f'<p><strong>Flags:</strong> {" ".join(flags)}</p>'
            
            if complaint.get("classification_reasons"):
                classification_html += f'<p><strong>Reasons:</strong> {html.escape(complaint["classification_reasons"])}</p>'
            
            if complaint.get("key_facts"):
                try:
                    key_facts = complaint["key_facts"]
                    if isinstance(key_facts, str):
                        key_facts = json.loads(key_facts)
                    if key_facts:
                        facts_html = "".join([f"<li>{html.escape(str(fact))}</li>" for fact in key_facts])
                        classification_html += f'<p><strong>Key Facts:</strong><ul>{facts_html}</ul></p>'
                except:
                    pass
            
            classification_html += "</div>"
            classification_section = classification_html
        
        content = f"""
        <div>
            <h3>Ticket: {html.escape(complaint['ticket_number'])}</h3>
            <p><strong>Received Date:</strong> {html.escape(complaint['received_date'])}</p>
            <p><strong>Channel:</strong> {html.escape(complaint['channel'])}</p>
            {classification_section}
            <p><strong>Complaint Text:</strong></p>
            <div style="padding:1rem;background:#f5f5f5;border-radius:4px;white-space:pre-wrap;">{html.escape(complaint['complaint_text'])}</div>
        </div>
        <p><a href="/view-complaint">View another complaint</a></p>
        <p><a href="/">Return to home</a></p>
        """
        return HTMLResponse(content=page("Complaint Details", content), headers={"Cache-Control": "no-store"})
    else:
        content = f"""
        <div class="error">
            <p>Complaint with ticket number "{html.escape(ticket_number)}" not found.</p>
        </div>
        <p><a href="/view-complaint">Try again</a></p>
        <p><a href="/">Return to home</a></p>
        """
        return HTMLResponse(content=page("Complaint Not Found", content), headers={"Cache-Control": "no-store"})

def main():
    import uvicorn
    port = int(os.getenv("PORT", "8000"))
    print(f"Day 56 ({TEAM}) listening on :{port}", flush=True)
    uvicorn.run("app.main:app", host="0.0.0.0", port=port, log_level="info")

if __name__ == "__main__":
    main()