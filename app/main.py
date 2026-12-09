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
        "/* BMO Brand Styling */"
        "body{font-family:Arial,sans-serif;margin:0;padding:0;background-color:#f5f5f5;color:#333}"
        "header{background-color:#003E7E;color:white;padding:1rem;box-shadow:0 2px 4px rgba(0,0,0,0.1)}"
        "header h1{margin:0;font-size:1.5rem}"
        ".container{max-width:1200px;margin:0 auto;padding:2rem}"
        "h2{color:#003E7E;margin-top:0}"
        "form{background:white;padding:2rem;border-radius:4px;box-shadow:0 2px 4px rgba(0,0,0,0.1);margin:1rem 0}"
        "form div{margin-bottom:1rem}"
        "label{display:block;margin-bottom:0.5rem;font-weight:bold;color:#003E7E}"
        "input,textarea,select{width:100%;padding:0.75rem;font:inherit;border:1px solid #ccc;border-radius:4px;box-sizing:border-box}"
        "input:focus,textarea:focus,select:focus{outline:none;border-color:#67B3E6;box-shadow:0 0 0 2px rgba(103,179,230,0.2)}"
        "button{padding:0.75rem 1.5rem;background-color:#003E7E;color:white;border:none;border-radius:4px;cursor:pointer;font-weight:bold;width:fit-content;margin-top:1rem}"
        "button:hover{background-color:#002d5b}"
        "button.secondary{background-color:#67B3E6}"
        "button.secondary:hover{background-color:#50a0d9}"
        "a{color:#003E7E;text-decoration:none}"
        "a:hover{text-decoration:underline}"
        ".confirmation{padding:1.5rem;background-color:#e8f5e9;border:1px solid #6ECB63;border-radius:4px;margin:1rem 0;box-shadow:0 2px 4px rgba(0,0,0,0.1)}"
        ".confirmation p{margin:0 0 0.5rem 0}"
        ".confirmation p:last-child{margin-bottom:0}"
        ".error{padding:1.5rem;background-color:#ffebee;border:1px solid #f44336;border-radius:4px;margin:1rem 0;box-shadow:0 2px 4px rgba(0,0,0,0.1)}"
        ".ticket-display{font-size:1.5rem;font-weight:bold;color:#003E7E}"
        ".classification{padding:1.5rem;background-color:#e3f2fd;border:1px solid #67B3E6;border-radius:4px;margin:1rem 0;box-shadow:0 2px 4px rgba(0,0,0,0.1)}"
        ".flag{display:inline-block;padding:0.25rem 0.75rem;background-color:#ffebee;border:1px solid #f44336;border-radius:4px;margin-right:0.5rem;margin-bottom:0.5rem;font-size:0.8rem;color:#c62828}"
        ".build-badge{position:fixed;left:max(1rem,env(safe-area-inset-left));"
        "bottom:max(1rem,env(safe-area-inset-bottom));z-index:10;box-sizing:border-box;"
        "max-width:calc(100vw - 2rem);padding:0.65rem 0.85rem;border:1px solid #003E7E;"
        "border-radius:4px;background:#003E7E;color:#fff;line-height:1.35;"
        "box-shadow:0 3px 14px rgba(0,62,126,0.3);font-size:0.8rem;overflow-wrap:anywhere}"
        ".build-badge code{font-size:0.83rem;color:#e3f2fd}"
        ".navigation{background-color:white;padding:1rem;margin-bottom:2rem;border-radius:4px;box-shadow:0 2px 4px rgba(0,0,0,0.1)}"
        ".navigation a{margin-right:1rem;display:inline-block}"
        ".complaint-details{background:white;padding:2rem;border-radius:4px;box-shadow:0 2px 4px rgba(0,0,0,0.1);margin:1rem 0}"
        ".complaint-meta{display:flex;flex-wrap:wrap;gap:1rem;margin-bottom:1rem;padding-bottom:1rem;border-bottom:1px solid #eee}"
        ".complaint-meta-item{flex:1;min-width:200px}"
        ".complaint-meta-item strong{display:block;color:#003E7E}"
        "</style></head><body>"
        "<header>"
        f"<h1>{html.escape(GREETING)}</h1>"
        "</header>"
        "<div class='container'>"
        f"<h2>{html.escape(title)}</h2>"
        f"<p>Team: <b>{html.escape(TEAM)}</b></p>"
        "<p><i>Fictional workshop app. Synthetic data only.</i></p>"
        f"{content}"
        "</div>"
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
    <div class="navigation">
        <a href="/log-complaint">Log a New Complaint</a>
        <a href="/view-complaint">View Existing Complaint</a>
    </div>
    <div class="complaint-details">
        <h3>About This Application</h3>
        <p>Welcome to the Complaint Clock Keeper application. This system helps track and manage customer complaints 
        with automatic classification and regulatory deadline tracking.</p>
        <p><strong>Key Features:</strong></p>
        <ul>
            <li>Unique complaint tracking with CLK-YYYY-XXXX ticket numbers</li>
            <li>Automatic classification by product, issue type, and urgency</li>
            <li>56-day regulatory deadline monitoring</li>
            <li>Draft acknowledgment letter generation</li>
        </ul>
    </div>
    """
    return HTMLResponse(content=page("Home", content), headers={"Cache-Control": "no-store"})

@app.get("/log-complaint", response_class=HTMLResponse)
async def log_complaint_form(request: Request):
    content = """
    <form method="POST" action="/log-complaint">
        <h3>Log New Complaint</h3>
        <div>
            <label for="complaint_text">Complaint Text:</label>
            <textarea id="complaint_text" name="complaint_text" rows="6" required placeholder="Please describe the customer's complaint in detail..."></textarea>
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
        <button type="button" class="secondary" onclick="window.location.href='/'">Cancel</button>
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
        <div style="margin-top:1rem;">
            <button onclick="window.location.href='/complaint?ticket_number={html.escape(ticket_number)}'">View Complaint</button>
            <button class="secondary" onclick="window.location.href='/log-complaint'">Log Another Complaint</button>
            <button class="secondary" onclick="window.location.href='/'">Return to Home</button>
        </div>
        """
        return HTMLResponse(content=page("Complaint Logged", content), headers={"Cache-Control": "no-store"})
    except Exception as e:
        content = f"""
        <div class="error">
            <p>Error logging complaint: {html.escape(str(e))}</p>
        </div>
        <div style="margin-top:1rem;">
            <button onclick="window.location.href='/log-complaint'">Try Again</button>
            <button class="secondary" onclick="window.location.href='/'">Return to Home</button>
        </div>
        """
        return HTMLResponse(content=page("Error", content), headers={"Cache-Control": "no-store"})

@app.get("/view-complaint", response_class=HTMLResponse)
async def view_complaint_form(request: Request):
    content = """
    <form method="GET" action="/complaint">
        <h3>View Existing Complaint</h3>
        <div>
            <label for="ticket_number">Ticket Number:</label>
            <input type="text" id="ticket_number" name="ticket_number" placeholder="CLK-2027-0001" required>
        </div>
        <button type="submit">View Complaint</button>
        <button type="button" class="secondary" onclick="window.location.href='/'">Cancel</button>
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
                <div class="complaint-meta">
                    <div class="complaint-meta-item">
                        <strong>Product</strong>
                        <span>{html.escape(complaint['product'])}</span>
                    </div>
                    <div class="complaint-meta-item">
                        <strong>Issue Type</strong>
                        <span>{html.escape(complaint['issue_type'])}</span>
                    </div>
                    <div class="complaint-meta-item">
                        <strong>Urgency</strong>
                        <span>{html.escape(complaint['urgency'])}</span>
                    </div>
                </div>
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
                classification_html += f'<div><strong>Flags:</strong> {" ".join(flags)}</div>'
            
            if complaint.get("classification_reasons"):
                classification_html += f'<div><strong>Reasons:</strong> {html.escape(complaint["classification_reasons"])}</div>'
            
            if complaint.get("key_facts"):
                try:
                    key_facts = complaint["key_facts"]
                    if isinstance(key_facts, str):
                        key_facts = json.loads(key_facts)
                    if key_facts:
                        facts_html = "".join([f"<li>{html.escape(str(fact))}</li>" for fact in key_facts])
                        classification_html += f'<div><strong>Key Facts:</strong><ul>{facts_html}</ul></div>'
                except:
                    pass
            
            classification_html += "</div>"
            classification_section = classification_html
        
        content = f"""
        <div class="complaint-details">
            <h3>Complaint Details: {html.escape(complaint['ticket_number'])}</h3>
            <div class="complaint-meta">
                <div class="complaint-meta-item">
                    <strong>Received Date</strong>
                    <span>{html.escape(complaint['received_date'])}</span>
                </div>
                <div class="complaint-meta-item">
                    <strong>Channel</strong>
                    <span>{html.escape(complaint['channel'])}</span>
                </div>
            </div>
            {classification_section}
            <div>
                <strong>Complaint Text:</strong>
                <div style="padding:1rem;background:#f5f5f5;border-radius:4px;white-space:pre-wrap;margin-top:0.5rem;">{html.escape(complaint['complaint_text'])}</div>
            </div>
            <div style="margin-top:2rem;">
                <button onclick="window.location.href='/view-complaint'">View Another Complaint</button>
                <button class="secondary" onclick="window.location.href='/'">Return to Home</button>
            </div>
        </div>
        """
        return HTMLResponse(content=page("Complaint Details", content), headers={"Cache-Control": "no-store"})
    else:
        content = f"""
        <div class="error">
            <p>Complaint with ticket number "{html.escape(ticket_number)}" not found.</p>
        </div>
        <div style="margin-top:1rem;">
            <button onclick="window.location.href='/view-complaint'">Try Again</button>
            <button class="secondary" onclick="window.location.href='/'">Return to Home</button>
        </div>
        """
        return HTMLResponse(content=page("Complaint Not Found", content), headers={"Cache-Control": "no-store"})

def main():
    import uvicorn
    port = int(os.getenv("PORT", "8000"))
    print(f"Day 56 ({TEAM}) listening on :{port}", flush=True)
    uvicorn.run("app.main:app", host="0.0.0.0", port=port, log_level="info")

if __name__ == "__main__":
    main()