"""Day 56 - Full Complaint Clock Keeper App (simplified version).

This is a simplified version that demonstrates the core functionality
without requiring external dependencies.
"""
import html
import os
import json
import sqlite3
from datetime import date, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

TEAM = "grp01"
GREETING = "Complaint Clock Keeper | Team grp01"  # Lab 0 smoke test: change only this heading.

# Initialize database
def init_db():
    conn = sqlite3.connect('/tmp/day56.db')
    conn.execute('''CREATE TABLE IF NOT EXISTS complaints 
                    (id INTEGER PRIMARY KEY, 
                     text TEXT NOT NULL, 
                     received_date TEXT NOT NULL, 
                     channel TEXT NOT NULL, 
                     classification TEXT, 
                     draft TEXT, 
                     status TEXT DEFAULT 'pending',
                     bmoc_level INTEGER)''')
    conn.execute('''CREATE TABLE IF NOT EXISTS audit 
                    (id INTEGER PRIMARY KEY, 
                     complaint_id INTEGER, 
                     actor TEXT, 
                     ts TEXT, 
                     action TEXT, 
                     before TEXT, 
                     after TEXT)''')
    conn.commit()
    conn.close()

# Deadline calculation
def deadline_for(received_date_str):
    received = date.fromisoformat(received_date_str)
    return received + timedelta(days=56)

def days_remaining(received_date_str):
    received = date.fromisoformat(received_date_str)
    deadline = deadline_for(received_date_str)
    today = date.today()
    return (deadline - today).days

# Simple mock classification
def mock_classify(text):
    # This is a very simple mock - in reality this would call the AI model
    products = ['credit_card', 'personal_banking', 'loans', 'mortgages', 'investments', 'general_services']
    issues = ['billing', 'service_delays', 'access_issues', 'policy_disputes', 'technical_problems', 'staff_conduct']
    urgencies = ['low', 'medium', 'high', 'critical']
    
    # Simple keyword matching for demo purposes
    product = 'general_services'
    if 'card' in text.lower() or 'credit' in text.lower():
        product = 'credit_card'
    elif 'loan' in text.lower():
        product = 'loans'
    elif 'mortgage' in text.lower():
        product = 'mortgages'
    elif 'account' in text.lower() or 'banking' in text.lower():
        product = 'personal_banking'
    
    issue = 'service_delays'
    if 'bill' in text.lower() or 'charge' in text.lower() or 'fee' in text.lower():
        issue = 'billing'
    elif 'access' in text.lower() or 'login' in text.lower() or 'password' in text.lower():
        issue = 'access_issues'
    elif 'policy' in text.lower() or 'rate' in text.lower():
        issue = 'policy_disputes'
    
    urgency = 'medium'
    if 'urgent' in text.lower() or 'immediately' in text.lower() or 'asap' in text.lower():
        urgency = 'high'
    elif 'complaint' in text.lower() or 'dispute' in text.lower():
        urgency = 'medium'
    
    # Determine BMO-SCHOVILLE-LEVEL (1-5)
    bmo_level = 3  # Default level
    if urgency == 'critical' or 'legal' in text.lower() or 'lawyer' in text.lower():
        bmo_level = 1
    elif urgency == 'high':
        bmo_level = 2
    elif urgency == 'low':
        bmo_level = 4
    else:
        # Check for informational content
        if 'thank' in text.lower() or 'compliment' in text.lower():
            bmo_level = 5
    
    return {
        'product': product,
        'issue_type': issue,
        'urgency': urgency,
        'bmo_schoville_level': bmo_level,
        'flags': [],
        'reasons': f"Automatically classified based on keywords in text"
    }

# Simple mock letter drafting
def draft_letter(complaint_data):
    received_date = complaint_data['received_date']
    deadline = deadline_for(received_date).isoformat()
    bmoc_level = complaint_data.get('bmoc_level', 3)
    
    level_descriptions = {
        1: "Highest Priority - Immediate Attention Required",
        2: "High Priority - Urgent Response Needed",
        3: "Medium Priority - Standard Processing",
        4: "Low Priority - Routine Handling",
        5: "Informational - General Inquiry"
    }
    
    return f"""Dear Customer,

Thank you for your complaint received on {received_date}.

We acknowledge your complaint and have assigned it {level_descriptions.get(bmoc_level, 'Standard')} processing.

Our team will review your complaint and respond within our regulatory timeframe. 
Your reference number is COMPLAINT-{complaint_data['id'] or 'PENDING'}.

Please note that your complaint will be addressed by {deadline} in accordance with 
our 56-day response commitment.

Sincerely,
Customer Relations Team
Day 56 Bank"""

def page(title="Day 56", content="", show_nav=True):
    env = html.escape(os.getenv("APP_ENV", "local"))
    version = html.escape(os.getenv("APP_VERSION") or "local")
    number = os.getenv("APP_BUILD_NUMBER", "").strip()
    attempt = os.getenv("APP_BUILD_ATTEMPT", "1").strip()
    build = f"{number}.{attempt}" if number and attempt.isdigit() and int(attempt) > 1 else number
    build_label = f"Build {html.escape(build)}" if build else "Local build"
    
    nav_html = '<nav><a href="/">Home</a> | <a href="/complaints/new">New Complaint</a> | <a href="/queue">Queue</a></nav>' if show_nav else ''
    
    return (
        "<!doctype html><html lang='en'><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width, initial-scale=1'>"
        "<title>" + html.escape(title) + "</title><style>"
        "body{font-family:system-ui,sans-serif;margin:clamp(1rem,5vw,3rem);padding-bottom:7rem;"
        "background:#f7f5fb;color:#21163a}"
        "header{color:#0079C1;margin-bottom:2rem}"
        "nav{margin-bottom:2rem}"
        "a{color:#0079C1;text-decoration:none}"
        "a:hover{text-decoration:underline}"
        ".btn{background:#0079C1;color:white;border:0;border-radius:.3rem;padding:.5rem 1rem;"
        "cursor:pointer;text-decoration:none;display:inline-block;margin:.5rem .2rem}"
        ".btn-danger{background:#ED1C24 !important}"
        ".card{background:white;padding:1.5rem;border:1px solid #ded6ed;border-radius:.8rem;"
        "margin:1rem 0}"
        ".form-group{margin:1rem 0}"
        "label{display:block;font-weight:bold;margin-bottom:.5rem}"
        "input,textarea,select{width:100%;padding:.5rem;font:inherit;border:1px solid #ccc;"
        "border-radius:.3rem}"
        "textarea{min-height:8rem}"
        ".deadline-critical{color:#ED1C24;font-weight:bold}"
        ".deadline-warning{color:#FFA500;font-weight:bold}"
        ".deadline-normal{color:#0079C1}"
        ".build-badge{position:fixed;left:max(1rem,env(safe-area-inset-left));"
        "bottom:max(1rem,env(safe-area-inset-bottom));z-index:10;box-sizing:border-box;"
        "max-width:calc(100vw - 2rem);padding:.65rem .85rem;border:1px solid #bfb0ea;"
        "border-radius:.65rem;background:#21163a;color:#fff;line-height:1.35;"
        "box-shadow:0 3px 14px #21163a30;font-size:.8rem;overflow-wrap:anywhere}"
        ".build-badge code{font-size:.83rem;color:#f0e6ff}"
        "</style></head><body>"
        f"<header><h1>{html.escape(GREETING)}</h1>"
        f"<p>Team: <b>{html.escape(TEAM)}</b> | "
        "<i>Fictional workshop app. Synthetic data only.</i></p>"
        f"{nav_html}</header>"
        f"<main>{content}</main>"
        f"<footer class='build-badge' aria-label='Running build' title='Image tag: {version}'>"
        f"<b>{env}</b> &middot; <code>{build_label}</code></footer>"
        "</body></html>"
    )

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/health":
            body, ctype, code = b"ok", "text/plain", 200
        elif self.path in ("/", "/index.html"):
            content = "<div class='card'><h2>Welcome to Complaint Clock Keeper</h2>"
            content += "<p>This application tracks customer complaints against a 56-day regulatory deadline.</p>"
            content += "<p><a href='/complaints/new' class='btn'>Record New Complaint</a></p>"
            content += "<p><a href='/queue' class='btn'>View Complaint Queue</a></p></div>"
            body, ctype, code = page("Day 56 - Home", content).encode(), "text/html; charset=utf-8", 200
        elif self.path == "/complaints/new":
            content = """
            <div class='card'>
                <h2>Record New Complaint</h2>
                <form method='POST' action='/complaints'>
                    <div class='form-group'>
                        <label for='text'>Complaint Text:</label>
                        <textarea id='text' name='text' required placeholder='Paste the synthetic complaint text here...'></textarea>
                    </div>
                    <div class='form-group'>
                        <label for='received_date'>Received Date:</label>
                        <input type='date' id='received_date' name='received_date' required>
                    </div>
                    <div class='form-group'>
                        <label for='channel'>Channel:</label>
                        <select id='channel' name='channel'>
                            <option value='email'>Email</option>
                            <option value='phone'>Phone</option>
                            <option value='web'>Web</option>
                            <option value='mail'>Mail</option>
                            <option value='branch'>Branch</option>
                        </select>
                    </div>
                    <button type='submit' class='btn'>Record Complaint</button>
                </form>
                <script>
                    document.getElementById('received_date').valueAsDate = new Date();
                </script>
            </div>
            """
            body, ctype, code = page("Day 56 - New Complaint", content).encode(), "text/html; charset=utf-8", 200
        elif self.path == "/queue":
            # Get complaints from database
            conn = sqlite3.connect('/tmp/day56.db')
            cursor = conn.execute("SELECT * FROM complaints ORDER BY received_date ASC")
            complaints = cursor.fetchall()
            conn.close()
            
            content = "<div class='card'><h2>Complaint Queue</h2>"
            if complaints:
                content += "<table style='width:100%;border-collapse:collapse;'>"
                content += "<tr><th>ID</th><th>Date</th><th>Product</th><th>Level</th><th>Status</th><th>Days Left</th><th>Action</th></tr>"
                for complaint in complaints:
                    cid, text, received_date, channel, classification, draft, status, bmo_level = complaint
                    
                    # Parse classification
                    try:
                        class_data = json.loads(classification) if classification else {}
                        product = class_data.get('product', 'Unknown')
                    except:
                        product = 'Unknown'
                    
                    remaining = days_remaining(received_date)
                    
                    # Color coding for deadline
                    deadline_class = "deadline-normal"
                    if remaining < 0:
                        deadline_class = "deadline-critical"
                    elif remaining < 7:
                        deadline_class = "deadline-warning"
                    
                    content += f"<tr><td>{cid}</td><td>{received_date}</td><td>{product}</td>"
                    content += f"<td>{bmo_level or 'N/A'}</td><td>{status}</td>"
                    content += f"<td class='{deadline_class}'>{remaining if remaining >= 0 else f'Overdue by {-remaining}'}</td>"
                    content += f"<td><a href='/complaints/{cid}' class='btn'>View</a></td></tr>"
                content += "</table>"
            else:
                content += "<p>No complaints recorded yet.</p>"
            content += "</div>"
            body, ctype, code = page("Day 56 - Complaint Queue", content).encode(), "text/html; charset=utf-8", 200
        elif self.path.startswith("/complaints/"):
            try:
                complaint_id = int(self.path.split("/")[2])
                # Get complaint from database
                conn = sqlite3.connect('/tmp/day56.db')
                cursor = conn.execute("SELECT * FROM complaints WHERE id=?", (complaint_id,))
                complaint = cursor.fetchone()
                conn.close()
                
                if complaint:
                    cid, text, received_date, channel, classification, draft, status, bmo_level = complaint
                    
                    # Parse classification
                    try:
                        class_data = json.loads(classification) if classification else {}
                        product = class_data.get('product', 'Not classified')
                        issue_type = class_data.get('issue_type', 'Not classified')
                        urgency = class_data.get('urgency', 'Not classified')
                        reasons = class_data.get('reasons', '')
                        bmo_schoville_level = class_data.get('bmo_schoville_level', bmo_level or 'Not set')
                    except:
                        product = issue_type = urgency = reasons = 'Error parsing classification'
                        bmo_schoville_level = bmo_level or 'Not set'
                    
                    deadline = deadline_for(received_date).isoformat()
                    remaining = days_remaining(received_date)
                    
                    # Color coding for deadline
                    deadline_text = f"{remaining} days left"
                    if remaining < 0:
                        deadline_text = f"OVERDUE by {-remaining} days"
                    elif remaining < 7:
                        deadline_text = f"{remaining} days left (WARNING)"
                    
                    content = f"""
                    <div class='card'>
                        <h2>Complaint Details</h2>
                        <p><strong>ID:</strong> {cid}</p>
                        <p><strong>Received:</strong> {received_date} via {channel}</p>
                        <p><strong>Deadline:</strong> {deadline} <span class='deadline-critical'>{deadline_text}</span></p>
                        
                        <h3>BMO-SCHOVILLE-LEVEL: {bmo_schoville_level}</h3>
                        
                        <h3>Original Complaint</h3>
                        <blockquote style='background:#f0f0f0;padding:1rem;border-left:4px solid #0079C1;'>
                            {html.escape(text)}
                        </blockquote>
                        
                        <h3>Classification</h3>
                        <p><strong>Product:</strong> {product}</p>
                        <p><strong>Issue Type:</strong> {issue_type}</p>
                        <p><strong>Urgency:</strong> {urgency}</p>
                        <p><strong>Reasons:</strong> {reasons}</p>
                        
                        <h3>Draft Acknowledgement</h3>
                        <pre style='background:#f8f8f8;padding:1rem;border:1px solid #ddd;'>{html.escape(draft or 'Not generated')}</pre>
                        
                        <p><strong>Status:</strong> {status}</p>
                        
                        <div style='margin-top:2rem'>
                            <a href='/queue' class='btn'>Back to Queue</a>
                            <a href='/complaints/new' class='btn'>Record Another</a>
                        </div>
                    </div>
                    """
                    body, ctype, code = page(f"Day 56 - Complaint {cid}", content).encode(), "text/html; charset=utf-8", 200
                else:
                    body, ctype, code = page("Day 56 - Not Found", "<div class='card'><h2>Complaint Not Found</h2><p>The requested complaint could not be found.</p></div>").encode(), "text/html; charset=utf-8", 404
            except (ValueError, IndexError):
                body, ctype, code = page("Day 56 - Not Found", "<div class='card'><h2>Complaint Not Found</h2><p>Invalid complaint ID.</p></div>").encode(), "text/html; charset=utf-8", 404
        else:
            body, ctype, code = page("Day 56 - Not Found", "<div class='card'><h2>Page Not Found</h2><p>The requested page could not be found.</p></div>").encode(), "text/html; charset=utf-8", 404
            
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        if ctype.startswith("text/html"):
            self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path == "/complaints":
            # Read form data
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length).decode('utf-8')
            params = parse_qs(post_data)
            
            text = params.get('text', [''])[0]
            received_date = params.get('received_date', [''])[0]
            channel = params.get('channel', ['web'])[0]
            
            # Validate input
            if not text or not received_date:
                content = "<div class='card'><h2>Error</h2><p class='deadline-critical'>Text and received date are required.</p><p><a href='/complaints/new' class='btn'>Try Again</a></p></div>"
                body, ctype, code = page("Day 56 - Error", content).encode(), "text/html; charset=utf-8", 422
            else:
                try:
                    # Classify complaint
                    classification = mock_classify(text)
                    bmo_level = classification.get('bmo_schoville_level', 3)
                    
                    # Generate draft letter
                    draft = draft_letter({
                        'text': text,
                        'received_date': received_date,
                        'channel': channel,
                        'id': None  # Will be set after insert
                    })
                    
                    # Save to database
                    conn = sqlite3.connect('/tmp/day56.db')
                    cursor = conn.execute(
                        "INSERT INTO complaints(text, received_date, channel, classification, draft, bmoc_level) VALUES(?,?,?,?,?,?)",
                        (text, received_date, channel, json.dumps(classification), draft, bmo_level)
                    )
                    complaint_id = cursor.lastrowid
                    conn.commit()
                    conn.close()
                    
                    # Update draft with complaint ID
                    draft_with_id = draft.replace('COMPLAINT-PENDING', f'COMPLAINT-{complaint_id}')
                    conn = sqlite3.connect('/tmp/day56.db')
                    conn.execute("UPDATE complaints SET draft=? WHERE id=?", (draft_with_id, complaint_id))
                    conn.commit()
                    conn.close()
                    
                    # Redirect to complaint detail page
                    self.send_response(303)
                    self.send_header("Location", f"/complaints/{complaint_id}")
                    self.end_headers()
                    return
                except Exception as e:
                    content = f"<div class='card'><h2>Error</h2><p class='deadline-critical'>Failed to save complaint: {str(e)}</p><p><a href='/complaints/new' class='btn'>Try Again</a></p></div>"
                    body, ctype, code = page("Day 56 - Error", content).encode(), "text/html; charset=utf-8", 500
        else:
            body, ctype, code = page("Day 56 - Not Found", "<div class='card'><h2>Page Not Found</h2><p>The requested page could not be found.</p></div>").encode(), "text/html; charset=utf-8", 404
            
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        if ctype.startswith("text/html"):
            self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        print("%s %s" % (self.address_string(), fmt % args), flush=True)

def serve(port: int = 8000) -> ThreadingHTTPServer:
    return ThreadingHTTPServer(("0.0.0.0", port), Handler)

if __name__ == "__main__":
    # Initialize database
    init_db()
    
    port = int(os.getenv("PORT", "8000"))
    print(f"Day 56 ({TEAM}) listening on :{port}", flush=True)
    print(f"Access the application at: http://localhost:{port}", flush=True)
    print(f"Health check endpoint: http://localhost:{port}/health", flush=True)
    serve(port).serve_forever()