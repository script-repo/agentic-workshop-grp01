"""
Day 56 - Complaint Clock Keeper (Full Implementation)
Stories 1-5: Complete complaint tracking system
"""
import html
import os
import json
import sqlite3
import re
from datetime import date, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs
from zoneinfo import ZoneInfo

TEAM = "grp01"
GREETING = "Complaint Clock Keeper | Team grp01"

def init_db():
    """Initialize the database with all required tables."""
    db_path = os.getenv("DB_PATH", "/tmp/day56.db")
    conn = sqlite3.connect(db_path)
    conn.execute("""CREATE TABLE IF NOT EXISTS complaints(
        id INTEGER PRIMARY KEY, 
        text TEXT NOT NULL, 
        received_date TEXT NOT NULL, 
        channel TEXT NOT NULL,
        classification TEXT,
        draft TEXT,
        status TEXT DEFAULT 'pending'
    )""")
    conn.execute("""CREATE TABLE IF NOT EXISTS audit(
        id INTEGER PRIMARY KEY,
        complaint_id INTEGER,
        actor TEXT,
        ts TEXT,
        action TEXT,
        before TEXT,
        after TEXT
    )""")
    conn.commit()
    conn.close()

def deadline_for(received_date_str):
    """Calculate the deadline as received date + 56 calendar days."""
    received = date.fromisoformat(received_date_str)
    return received + timedelta(days=56)

def days_remaining(received_date_str, today=None):
    """Calculate days remaining until deadline."""
    if today is None:
        today = date.today()
    elif isinstance(today, str):
        today = date.fromisoformat(today)
    
    received = date.fromisoformat(received_date_str)
    deadline = deadline_for(received_date_str)
    return (deadline - today).days

def local_today():
    """Get today's date in the local timezone (America/Toronto)."""
    return datetime.now(ZoneInfo("America/Toronto")).date()

def mock_classify(text):
    """Mock classification based on keywords."""
    # Product classification
    product = "general_services"
    if re.search(r'\b(card|credit)\b', text, re.IGNORECASE):
        product = "credit_card"
    elif re.search(r'\b(loan|line of credit)\b', text, re.IGNORECASE):
        product = "loans"
    elif re.search(r'\bmortgage\b', text, re.IGNORECASE):
        product = "mortgages"
    elif re.search(r'\b(account|banking|chequing|savings)\b', text, re.IGNORECASE):
        product = "personal_banking"
    elif re.search(r'\b(investment|rrsp|gic)\b', text, re.IGNORECASE):
        product = "investments"
    
    # Issue type classification
    issue_type = "service_delays"
    if re.search(r'\b(bill|charge|fee|billing)\b', text, re.IGNORECASE):
        issue_type = "fees_charges"
    elif re.search(r'\b(access|login|password|online)\b', text, re.IGNORECASE):
        issue_type = "access_online"
    elif re.search(r'\b(policy|term|rate|interest)\b', text, re.IGNORECASE):
        issue_type = "policy_disputes"
    elif re.search(r'\b(website|app|technical|error)\b', text, re.IGNORECASE):
        issue_type = "technical_issues"
    elif re.search(r'\b(staff|representative|rude|unprofessional)\b', text, re.IGNORECASE):
        issue_type = "staff_conduct"
    
    # Urgency classification
    urgency = "low"
    if re.search(r'\b(urgent|emergency|immediately|asap)\b', text, re.IGNORECASE):
        urgency = "high"
    elif re.search(r'\b(complaint|dispute|problem)\b', text, re.IGNORECASE):
        urgency = "medium"
    elif re.search(r'\b(legal|lawyer|court)\b', text, re.IGNORECASE):
        urgency = "critical"
    
    # Flags
    flags = []
    if re.search(r'\b(legal|lawyer|court)\b', text, re.IGNORECASE):
        flags.append("legal_risk")
    if re.search(r'\b(vulnerable|elderly|disabled|financial hardship)\b', text, re.IGNORECASE):
        flags.append("vulnerable_client")
    if re.search(r'\b(regulator|ombudsman|complaint to)\b', text, re.IGNORECASE):
        flags.append("regulatory_mention")
    
    # Key facts extraction
    key_facts = extract_key_facts(text)
    
    return {
        "product": product,
        "issue_type": issue_type,
        "urgency": urgency,
        "flags": flags,
        "reasons": f"Classified based on keywords in text",
        "key_facts": key_facts
    }

def extract_key_facts(text):
    """Extract key facts from complaint text."""
    facts = []
    
    # Extract amounts
    amounts = re.findall(r'\$([0-9,]+\.?[0-9]*)', text)
    if amounts:
        facts.append(f"Amounts mentioned: {', '.join(amounts)}")
    
    # Extract dates
    dates = re.findall(r'\b(\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{4})\b', text)
    if dates:
        facts.append(f"Dates mentioned: {', '.join(dates)}")
    
    # Extract account numbers (masked)
    accounts = re.findall(r'\b(\d{4,})\b', text)
    if accounts:
        facts.append(f"Account references: {len(accounts)} found")
    
    return "; ".join(facts) if facts else "No specific facts identified"

def draft_acknowledgement(complaint_data):
    """Generate draft acknowledgement letter."""
    received_date = complaint_data['received_date']
    deadline = deadline_for(received_date).isoformat()
    remaining = days_remaining(received_date)
    
    return f"""Dear Customer,

Thank you for your complaint received on {received_date}.

We acknowledge your complaint and confirm it has been assigned for review. Our team will investigate your concerns and provide a formal response within our regulatory timeframe.

Your complaint reference number is: COMPLAINT-{complaint_data['id']}

Please note that we are required to respond to your complaint by {deadline} ({remaining} days from now) in accordance with the 56-calendar day regulatory requirement. This timeline cannot be paused or extended.

We appreciate your patience as we work to resolve your concerns promptly.

Sincerely,
Customer Relations Team
Day 56 Bank"""

def page(title="Day 56", content="", show_nav=True):
    """Generate HTML page with BMO styling."""
    env = html.escape(os.getenv("APP_ENV", "local"))
    version = html.escape(os.getenv("APP_VERSION") or "local")
    number = os.getenv("APP_BUILD_NUMBER", "").strip()
    attempt = os.getenv("APP_BUILD_ATTEMPT", "1").strip()
    build = f"{number}.{attempt}" if number and attempt.isdigit() and int(attempt) > 1 else number
    build_label = f"Build {html.escape(build)}" if build else "Local build"
    
    # Handle proxy prefix for links
    proxy_prefix = os.getenv("PROXY_PREFIX", "")
    
    def url(path):
        """Generate a URL with the proxy prefix if needed."""
        if path.startswith("/"):
            return proxy_prefix + path
        return path
    
    nav_html = f'''<nav style="background: #0079C1; padding: 1rem; margin-bottom: 2rem; border-radius: 8px;">
        <div style="max-width: 1200px; margin: 0 auto; display: flex; gap: 2rem; flex-wrap: wrap;">
            <a href="{url("/")}" style="color: white; text-decoration: none; font-weight: bold; font-size: 1.2rem;">🏠 Home</a>
            <a href="{url("/complaints/new")}" style="color: white; text-decoration: none; font-weight: bold;">➕ New Complaint</a>
            <a href="{url("/queue")}" style="color: white; text-decoration: none; font-weight: bold;">📋 Queue</a>
            <a href="{url("/dashboard")}" style="color: white; text-decoration: none; font-weight: bold;">📊 Dashboard</a>
        </div>
    </nav>''' if show_nav else ''
    
    return (
        "<!doctype html><html lang='en'><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width, initial-scale=1'>"
        "<title>" + html.escape(title) + "</title><style>"
        ":root{"
        "--bmo-blue: #0079C1;"
        "--bmo-red: #ED1C24;"
        "--bmo-light-blue: #E3F2FD;"
        "--bmo-dark-blue: #005B9A;"
        "--bmo-gray: #F5F5F5;"
        "--text-dark: #21163a;"
        "--text-light: #666;"
        "}"
        "*{box-sizing:border-box;margin:0;padding:0}"
        "body{font-family:'Segoe UI',Tahoma,Geneva,Verdana,sans-serif;"
        "background:linear-gradient(135deg,#f5f7fa 0%,#e4e7f1 100%);"
        "color:var(--text-dark);line-height:1.6;padding:0;margin:0}"
        ".container{max-width:1200px;margin:0 auto;padding:0 1rem}"
        "header{background:white;box-shadow:0 2px 10px rgba(0,0,0,0.1);"
        "padding:1.5rem 0;margin-bottom:2rem}"
        "header h1{color:var(--bmo-blue);margin-bottom:0.5rem;font-size:2.2rem}"
        "header p{color:var(--text-light);font-size:1.1rem}"
        "nav{background:var(--bmo-blue);padding:1rem;margin-bottom:2rem;border-radius:8px}"
        "nav a{color:white;text-decoration:none;font-weight:bold;"
        "margin-right:2rem;display:inline-block}"
        "nav a:hover{text-decoration:underline}"
        ".card{background:white;border-radius:12px;box-shadow:0 4px 15px rgba(0,0,0,0.08);"
        "padding:2rem;margin-bottom:2rem;transition:transform 0.2s ease,box-shadow 0.2s ease}"
        ".card:hover{transform:translateY(-2px);box-shadow:0 6px 20px rgba(0,0,0,0.12)}"
        ".card-header{border-bottom:2px solid var(--bmo-light-blue);"
        "padding-bottom:1rem;margin-bottom:1.5rem}"
        ".card-header h2{color:var(--bmo-dark-blue);font-size:1.8rem}"
        ".btn{background:var(--bmo-blue);color:white;border:none;"
        "border-radius:6px;padding:0.8rem 1.5rem;font-size:1rem;"
        "font-weight:600;cursor:pointer;text-decoration:none;"
        "display:inline-block;transition:all 0.2s ease;"
        "box-shadow:0 2px 5px rgba(0,121,193,0.2)}"
        ".btn:hover{background:var(--bmo-dark-blue);"
        "transform:translateY(-1px);box-shadow:0 4px 8px rgba(0,121,193,0.3)}"
        ".btn-danger{background:var(--bmo-red)}"
        ".btn-danger:hover{background:#c11a20;"
        "box-shadow:0 4px 8px rgba(237,28,36,0.3)}"
        ".btn-secondary{background:#6c757d}"
        ".btn-secondary:hover{background:#5a6268}"
        ".btn-success{background:#28a745}"
        ".btn-success:hover{background:#218838}"
        ".form-group{margin-bottom:1.5rem}"
        "label{display:block;font-weight:600;margin-bottom:0.5rem;"
        "color:var(--text-dark)}"
        "input,textarea,select{width:100%;padding:0.8rem;font-size:1rem;"
        "border:2px solid #e1e5eb;border-radius:6px;"
        "transition:border-color 0.2s ease}"
        "input:focus,textarea:focus,select:focus{outline:none;"
        "border-color:var(--bmo-blue);"
        "box-shadow:0 0 0 3px rgba(0,121,193,0.1)}"
        "textarea{min-height:120px;resize:vertical}"
        ".stats-grid{display:grid;"
        "grid-template-columns:repeat(auto-fit,minmax(250px,1fr));"
        "gap:1.5rem;margin-bottom:2rem}"
        ".stat-card{background:white;border-radius:12px;padding:1.5rem;"
        "text-align:center;box-shadow:0 4px 10px rgba(0,0,0,0.05)}"
        ".stat-value{font-size:2.5rem;font-weight:700;margin:0.5rem 0}"
        ".stat-label{color:var(--text-light);font-size:1.1rem}"
        ".priority-1{color:var(--bmo-red);font-weight:bold}"
        ".priority-2{color:#FF8C00;font-weight:bold}"
        ".priority-3{color:#FFD700;font-weight:bold}"
        ".priority-4{color:#32CD32}"
        ".priority-5{color:#808080}"
        ".deadline-overdue{color:var(--bmo-red);font-weight:bold}"
        ".deadline-warning{color:#FF8C00;font-weight:bold}"
        ".deadline-normal{color:var(--bmo-blue)}"
        "table{width:100%;border-collapse:collapse;margin:1rem 0}"
        "th{background:var(--bmo-light-blue);padding:1rem;"
        "text-align:left;font-weight:600}"
        "td{padding:1rem;border-bottom:1px solid #eee}"
        "tr:hover{background:var(--bmo-light-blue)}"
        "blockquote{background:var(--bmo-light-blue);padding:1.5rem;"
        "border-left:4px solid var(--bmo-blue);margin:1.5rem 0;"
        "border-radius:0 8px 8px 0}"
        "pre{background:#f8f9fa;padding:1.5rem;"
        "border:1px solid #e9ecef;border-radius:8px;"
        "overflow-x:auto;font-family:'Courier New',monospace;"
        "font-size:0.9rem}"
        ".alert{padding:1rem;border-radius:6px;margin:1rem 0}"
        ".alert-danger{background:#f8d7da;color:#721c24;"
        "border:1px solid #f5c6cb}"
        ".alert-success{background:#d4edda;color:#155724;"
        "border:1px solid #c3e6cb}"
        ".build-badge{position:fixed;left:1rem;bottom:1rem;"
        "background:var(--text-dark);color:white;"
        "padding:0.65rem 0.85rem;border-radius:0.65rem;z-index:10;"
        "box-shadow:0 3px 14px rgba(33,22,58,0.3);"
        "font-size:0.8rem}"
        ".build-badge code{font-size:0.83rem;color:#f0e6ff}"
        ".level-badge{display:inline-block;padding:0.25rem 0.75rem;"
        "border-radius:20px;font-weight:bold;font-size:0.85rem}"
        ".level-1{background:var(--bmo-red);color:white}"
        ".level-2{background:#FF8C00;color:white}"
        ".level-3{background:#FFD700;color:black}"
        ".level-4{background:#32CD32;color:white}"
        ".level-5{background:#808080;color:white}"
        ".classification-card{border-left:4px solid var(--bmo-blue);"
        "background:var(--bmo-light-blue);padding:1rem;margin:1rem 0}"
        ".flag{background:#fff3cd;color:#856404;padding:0.25rem 0.5rem;"
        "border-radius:4px;font-size:0.85rem;margin-right:0.5rem}"
        "</style></head><body>"
        "<header><div class='container'>"
        f"<h1>{html.escape(GREETING)}</h1>"
        f"<p>Team: <b>{html.escape(TEAM)}</b> | "
        "<i>Fictional workshop app. Synthetic data only.</i></p>"
        "</div></header>"
        f"{nav_html}"
        "<main class='container'>"
        f"{content}"
        "</main>"
        f"<footer class='build-badge' aria-label='Running build' title='Image tag: {version}'>"
        f"<b>{env}</b> &middot; <code>{build_label}</code></footer>"
        "</body></html>"
    )

class Handler(BaseHTTPRequestHandler):
    def url(self, path):
        """Generate a URL with the proxy prefix if needed."""
        proxy_prefix = os.getenv("PROXY_PREFIX", "")
        if path.startswith("/"):
            return proxy_prefix + path
        return path
    
    def get_complaint_stats(self):
        """Get complaint statistics."""
        db_path = os.getenv("DB_PATH", "/tmp/day56.db")
        conn = sqlite3.connect(db_path)
        try:
            cursor = conn.execute("SELECT COUNT(*) FROM complaints")
            total = cursor.fetchone()[0] or 0
            
            cursor = conn.execute("SELECT COUNT(*) FROM complaints WHERE status='pending'")
            pending = cursor.fetchone()[0] or 0
            
            cursor = conn.execute("SELECT COUNT(*) FROM complaints WHERE status='approved'")
            approved = cursor.fetchone()[0] or 0
            
            cursor = conn.execute("SELECT COUNT(*) FROM complaints WHERE status='rejected'")
            rejected = cursor.fetchone()[0] or 0
            
            # Overdue complaints
            today = date.today().isoformat()
            cursor = conn.execute("""
                SELECT COUNT(*) FROM complaints 
                WHERE date(received_date, '+56 days') < ? AND status != 'approved'
            """, (today,))
            overdue = cursor.fetchone()[0] or 0
            
            return {
                'total': total,
                'pending': pending,
                'approved': approved,
                'rejected': rejected,
                'overdue': overdue
            }
        finally:
            conn.close()
    
    def do_GET(self):
        # Strip proxy prefix from path for routing
        proxy_prefix = os.getenv("PROXY_PREFIX", "")
        original_path = self.path
        if proxy_prefix and self.path.startswith(proxy_prefix):
            self.path = self.path[len(proxy_prefix):]
            if not self.path:
                self.path = "/"
        
        if self.path == "/health":
            body, ctype, code = b"ok", "text/plain", 200
        elif self.path in ("/", "/index.html"):
            stats = self.get_complaint_stats()
            
            content = f"""
            <div class='stats-grid'>
                <div class='stat-card'>
                    <div class='stat-value'>{stats['total']}</div>
                    <div class='stat-label'>Total Complaints</div>
                </div>
                <div class='stat-card'>
                    <div class='stat-value'>{stats['pending']}</div>
                    <div class='stat-label'>Pending Review</div>
                </div>
                <div class='stat-card'>
                    <div class='stat-value'>{stats['approved']}</div>
                    <div class='stat-label'>Approved</div>
                </div>
                <div class='stat-card'>
                    <div class='stat-value'>{stats['overdue']}</div>
                    <div class='stat-label'>Overdue</div>
                </div>
            </div>
            
            <div class='card'>
                <div class='card-header'>
                    <h2>Quick Actions</h2>
                </div>
                <div style='display: flex; gap: 1rem; flex-wrap: wrap;'>
                    <a href='{self.url("/complaints/new")}' class='btn'>➕ Record New Complaint</a>
                    <a href='{self.url("/queue")}' class='btn'>📋 View All Complaints</a>
                    <a href='{self.url("/dashboard")}' class='btn'>📊 View Full Dashboard</a>
                </div>
            </div>
            """
            
            body, ctype, code = page("Day 56 - Home", content).encode(), "text/html; charset=utf-8", 200
        elif self.path == "/dashboard":
            stats = self.get_complaint_stats()
            
            # Get recent complaints
            conn = sqlite3.connect('/tmp/day56.db')
            try:
                cursor = conn.execute("""
                    SELECT id, received_date, status 
                    FROM complaints 
                    ORDER BY received_date DESC 
                    LIMIT 10
                """)
                recent_complaints = cursor.fetchall()
            finally:
                conn.close()
            
            content = """
            <div class='card'>
                <div class='card-header'>
                    <h2>Complaint Dashboard</h2>
                </div>
                
                <div class='stats-grid'>
                    <div class='stat-card'>
                        <div class='stat-value'>{total}</div>
                        <div class='stat-label'>Total Complaints</div>
                    </div>
                    <div class='stat-card'>
                        <div class='stat-value'>{pending}</div>
                        <div class='stat-label'>Pending Review</div>
                    </div>
                    <div class='stat-card'>
                        <div class='stat-value'>{approved}</div>
                        <div class='stat-label'>Approved</div>
                    </div>
                    <div class='stat-card'>
                        <div class='stat-value'>{overdue}</div>
                        <div class='stat-label'>Overdue</div>
                    </div>
                </div>
            </div>
            
            <div class='card'>
                <div class='card-header'>
                    <h2>Recent Activity</h2>
                </div>
                <table>
                    <thead>
                        <tr>
                            <th>ID</th>
                            <th>Date</th>
                            <th>Status</th>
                            <th>Action</th>
                        </tr>
                    </thead>
                    <tbody>
            """.format(total=stats['total'], pending=stats['pending'], approved=stats['approved'], overdue=stats['overdue'])
            
            if recent_complaints:
                for complaint in recent_complaints:
                    cid, received_date, status = complaint
                    content += f"""
                        <tr>
                            <td>{cid}</td>
                            <td>{received_date}</td>
                            <td>{status.title()}</td>
                            <td><a href='{self.url(f"/complaints/{cid}")}' class='btn' style='padding: 0.4rem 0.8rem; font-size: 0.9rem;'>View</a></td>
                        </tr>
                    """
            else:
                content += "<tr><td colspan='4' style='text-align: center;'>No complaints yet</td></tr>"
            
            content += f"""
                    </tbody>
                </table>
                <div style='margin-top: 1rem; text-align: center;'>
                    <a href='{self.url("/queue")}' class='btn'>View All Complaints</a>
                </div>
            </div>
            """
            
            body, ctype, code = page("Day 56 - Dashboard", content).encode(), "text/html; charset=utf-8", 200
        elif self.path == "/complaints/new":
            content = f"""
            <div class='card'>
                <div class='card-header'>
                    <h2>Record New Complaint</h2>
                </div>
                <form method='POST' action='{self.url("/complaints")}'>
                    <div class='form-group'>
                        <label for='text'>Synthetic complaint text *</label>
                        <textarea id='text' name='text' required placeholder='Enter the complaint details...'></textarea>
                    </div>
                    <div class='form-group'>
                        <label for='received_date'>Received date *</label>
                        <input type='date' id='received_date' name='received_date' required>
                    </div>
                    <div class='form-group'>
                        <label for='channel'>Channel *</label>
                        <select id='channel' name='channel' required>
                            <option value=''>Select a channel</option>
                            <option value='web'>🌐 Web</option>
                            <option value='phone'>📞 Phone</option>
                            <option value='email'>📧 Email</option>
                            <option value='mail'>✉️ Mail</option>
                            <option value='branch'>🏪 Branch</option>
                        </select>
                    </div>
                    <button type='submit' class='btn'>💾 Record Complaint</button>
                    <a href='{self.url("/")}' class='btn btn-secondary' style='margin-left: 1rem;'>Cancel</a>
                </form>
                <script>
                    document.getElementById('received_date').valueAsDate = new Date();
                </script>
            </div>
            """
            body, ctype, code = page("Day 56 - New Complaint", content).encode(), "text/html; charset=utf-8", 200
        elif self.path == "/queue":
            # Get complaints from database
            db_path = os.getenv("DB_PATH", "/tmp/day56.db")
            conn = sqlite3.connect(db_path)
            try:
                cursor = conn.execute("SELECT * FROM complaints ORDER BY received_date ASC")
                complaints = cursor.fetchall()
            finally:
                conn.close()
            
            content = f"""
            <div class='card'>
                <div class='card-header'>
                    <h2>Complaint Queue</h2>
                </div>
                <div style='margin-bottom: 1.5rem;'>
                    <a href='{self.url("/complaints/new")}' class='btn'>➕ Record New Complaint</a>
                </div>
            """
            
            if complaints:
                content += """
                <table>
                    <thead>
                        <tr>
                            <th>ID</th>
                            <th>Date</th>
                            <th>Channel</th>
                            <th>Status</th>
                            <th>Days Left</th>
                            <th>Action</th>
                        </tr>
                    </thead>
                    <tbody>
                """
                for complaint in complaints:
                    cid, text, received_date, channel, classification, draft, status = complaint
                    
                    remaining = days_remaining(received_date)
                    
                    # Color coding for deadline
                    deadline_class = "deadline-normal"
                    deadline_text = f"{remaining} days"
                    if remaining < 0:
                        deadline_class = "deadline-overdue"
                        deadline_text = f"Overdue by {-remaining}"
                    elif remaining < 7:
                        deadline_class = "deadline-warning"
                        deadline_text = f"{remaining} days"
                    
                    content += f"""
                        <tr>
                            <td>{cid}</td>
                            <td>{received_date}</td>
                            <td>{channel.title()}</td>
                            <td>{status.title()}</td>
                            <td class='{deadline_class}'>{deadline_text}</td>
                            <td>
                                <a href='{self.url(f"/complaints/{cid}")}' class='btn' style='padding: 0.4rem 0.8rem; font-size: 0.9rem;'>👁️ View</a>
                            </td>
                        </tr>
                    """
                content += """
                    </tbody>
                </table>
                """
            else:
                content += f"""
                <div style='text-align: center; padding: 2rem;'>
                    <h3>📭 No complaints recorded yet</h3>
                    <p>Get started by recording your first complaint.</p>
                    <a href='{self.url("/complaints/new")}' class='btn' style='margin-top: 1rem;'>➕ Record New Complaint</a>
                </div>
                """
            
            content += "</div>"
            body, ctype, code = page("Day 56 - Complaint Queue", content).encode(), "text/html; charset=utf-8", 200
        elif self.path.startswith("/complaints/"):
            try:
                complaint_id = int(self.path.split("/")[2])
                # Get complaint from database
                db_path = os.getenv("DB_PATH", "/tmp/day56.db")
                conn = sqlite3.connect(db_path)
                try:
                    cursor = conn.execute("SELECT * FROM complaints WHERE id=?", (complaint_id,))
                    complaint = cursor.fetchone()
                    
                    # Get audit trail
                    cursor = conn.execute(
                        "SELECT * FROM audit WHERE complaint_id=? ORDER BY ts DESC", 
                        (complaint_id,)
                    )
                    audit_trail = cursor.fetchall()
                finally:
                    conn.close()
                
                if complaint:
                    cid, text, received_date, channel, classification, draft, status = complaint
                    
                    # Parse classification
                    try:
                        class_data = json.loads(classification) if classification else {}
                        product = class_data.get('product', 'Not classified')
                        issue_type = class_data.get('issue_type', 'Not classified')
                        urgency = class_data.get('urgency', 'Not classified')
                        flags = class_data.get('flags', [])
                        reasons = class_data.get('reasons', '')
                        key_facts = class_data.get('key_facts', '')
                    except:
                        product = issue_type = urgency = reasons = key_facts = 'Error parsing classification'
                        flags = []
                    
                    deadline = deadline_for(received_date).isoformat()
                    remaining = days_remaining(received_date)
                    
                    # Color coding for deadline
                    deadline_text = f"{remaining} days left"
                    deadline_class = "deadline-normal"
                    if remaining < 0:
                        deadline_text = f"OVERDUE by {-remaining} days"
                        deadline_class = "deadline-overdue"
                    elif remaining < 7:
                        deadline_text = f"{remaining} days left (WARNING)"
                        deadline_class = "deadline-warning"
                    
                    content = f"""
                    <div class='card'>
                        <div class='card-header'>
                            <h2>Complaint #{cid}</h2>
                        </div>
                        
                        <div style='display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 2rem; margin-bottom: 2rem;'>
                            <div>
                                <h3>📋 Basic Information</h3>
                                <p><strong>ID:</strong> {cid}</p>
                                <p><strong>Received:</strong> {received_date} via {channel.title()}</p>
                                <p><strong>Status:</strong> <span style='padding: 0.2rem 0.5rem; border-radius: 4px; background: #e9ecef;'>{status.title()}</span></p>
                                <p><strong>Deadline:</strong> {deadline} <span class='{deadline_class}'>{deadline_text}</span></p>
                            </div>
                        </div>
                        
                        <div class='card' style='background: #f8f9fa;'>
                            <h3>📝 Original Complaint</h3>
                            <blockquote>
                                {html.escape(text)}
                            </blockquote>
                        </div>
                        
                        <div class='card'>
                            <h3>🔍 Classification</h3>
                            <div style='display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 1rem; margin-top: 1rem;'>
                                <div style='background: var(--bmo-light-blue); padding: 1rem; border-radius: 8px;'>
                                    <strong>Product</strong><br>
                                    {product.replace('_', ' ').title()}
                                </div>
                                <div style='background: var(--bmo-light-blue); padding: 1rem; border-radius: 8px;'>
                                    <strong>Issue Type</strong><br>
                                    {issue_type.replace('_', ' ').title()}
                                </div>
                                <div style='background: var(--bmo-light-blue); padding: 1rem; border-radius: 8px;'>
                                    <strong>Urgency</strong><br>
                                    {urgency.title()}
                                </div>
                            </div>
                            
                            {f"<p><strong>Flags:</strong> " + " ".join([f"<span class='flag'>{flag}</span>" for flag in flags]) + "</p>" if flags else ""}
                            
                            <p style='margin-top: 1rem;'><strong>Classification Reasons:</strong> {reasons}</p>
                            <p><strong>Key Facts:</strong> {key_facts}</p>
                        </div>
                        
                        <div class='card'>
                            <h3>✉️ Draft Acknowledgement</h3>
                            <pre>{html.escape(draft or 'Not generated')}</pre>
                            
                            {f'''
                            <div style='margin-top: 1rem; padding: 1rem; background: #fff3cd; border-left: 4px solid #ffc107;'>
                                <h4>📝 Draft Review Required</h4>
                                <p>This draft needs to be reviewed by a team lead.</p>
                                <form method='POST' action='{self.url(f"/complaints/{cid}/decision")}' style='margin-top: 1rem;'>
                                    <div class='form-group'>
                                        <label for='actor'>Reviewer Name:</label>
                                        <input type='text' id='actor' name='actor' required placeholder='Enter your name'>
                                    </div>
                                    <div>
                                        <button type='submit' name='action' value='approve' class='btn btn-success'>✅ Approve</button>
                                        <button type='submit' name='action' value='edit' class='btn' style='margin: 0 1rem;'>✏️ Edit</button>
                                        <button type='submit' name='action' value='reject' class='btn btn-danger'>❌ Reject</button>
                                    </div>
                                </form>
                            </div>
                            ''' if status == 'pending' and draft else ''}
                        </div>
                        
                        <div class='card'>
                            <h3>📋 Audit Trail</h3>
                            {f'''
                            <table>
                                <thead>
                                    <tr>
                                        <th>Date/Time</th>
                                        <th>Actor</th>
                                        <th>Action</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {"".join([
                                        f"<tr><td>{audit[3]}</td><td>{audit[2]}</td><td>{audit[4].title()}</td></tr>"
                                        for audit in audit_trail
                                    ])}
                                </tbody>
                            </table>
                            ''' if audit_trail else '<p>No audit trail entries yet.</p>'}
                        </div>
                        
                        <div style='margin-top: 2rem; display: flex; gap: 1rem; flex-wrap: wrap;'>
                            <a href='{self.url("/queue")}' class='btn'>📋 Back to Queue</a>
                            <a href='{self.url("/complaints/new")}' class='btn'>➕ Record Another</a>
                        </div>
                    </div>
                    """
                    body, ctype, code = page(f"Day 56 - Complaint {cid}", content).encode(), "text/html; charset=utf-8", 200
                else:
                    content = f"""
                    <div class='card'>
                        <div class='card-header'>
                            <h2>❌ Complaint Not Found</h2>
                        </div>
                        <p>The requested complaint could not be found.</p>
                        <div style='margin-top: 1rem;'>
                            <a href='{self.url("/queue")}' class='btn'>📋 Back to Queue</a>
                            <a href='{self.url("/complaints/new")}' class='btn'>➕ Record New Complaint</a>
                        </div>
                    </div>
                    """
                    body, ctype, code = page("Day 56 - Not Found", content).encode(), "text/html; charset=utf-8", 404
            except (ValueError, IndexError):
                content = f"""
                <div class='card'>
                    <div class='card-header'>
                        <h2>❌ Invalid Complaint ID</h2>
                    </div>
                    <p>The complaint ID provided is invalid.</p>
                    <div style='margin-top: 1rem;'>
                        <a href='{self.url("/queue")}' class='btn'>📋 Back to Queue</a>
                        <a href='{self.url("/complaints/new")}' class='btn'>➕ Record New Complaint</a>
                    </div>
                </div>
                """
                body, ctype, code = page("Day 56 - Invalid ID", content).encode(), "text/html; charset=utf-8", 404
        else:
            content = f"""
            <div class='card'>
                <div class='card-header'>
                    <h2>❌ Page Not Found</h2>
                </div>
                <p>The requested page could not be found.</p>
                <div style='margin-top: 1rem;'>
                    <a href='{self.url("/")}' class='btn'>🏠 Home</a>
                </div>
            </div>
            """
            body, ctype, code = page("Day 56 - Not Found", content).encode(), "text/html; charset=utf-8", 404
            
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        if ctype.startswith("text/html"):
            self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        # Strip proxy prefix from path for routing
        proxy_prefix = os.getenv("PROXY_PREFIX", "")
        if proxy_prefix and self.path.startswith(proxy_prefix):
            self.path = self.path[len(proxy_prefix):]
            if not self.path:
                self.path = "/"
        if self.path == "/complaints":
            # Read form data
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length).decode('utf-8')
            params = parse_qs(post_data)
            
            text = params.get('text', [''])[0].strip()
            received_date = params.get('received_date', [''])[0].strip()
            channel = params.get('channel', [''])[0].strip()
            
            # Validate input
            if not text or not received_date or not channel:
                content = """
                <div class='card'>
                    <div class='card-header'>
                        <h2>❌ Error</h2>
                    </div>
                    <div class='alert alert-danger'>
                        <strong>All fields are required.</strong>
                        <p>Please fill in the complaint text, received date, and channel.</p>
                    </div>
                    <div style='margin-top: 1rem;'>
                        <a href='{self.url("/complaints/new")}' class='btn'>🔄 Try Again</a>
                        <a href='{self.url("/")}' class='btn btn-secondary' style='margin-left: 1rem;'>🏠 Home</a>
                    </div>
                </div>
                """
                body, ctype, code = page("Day 56 - Error", content).encode(), "text/html; charset=utf-8", 422
            else:
                try:
                    # Validate date
                    received_date_obj = date.fromisoformat(received_date)
                    if received_date_obj > date.today():
                        content = """
                        <div class='card'>
                            <div class='card-header'>
                                <h2>❌ Error</h2>
                            </div>
                            <div class='alert alert-danger'>
                                <strong>Received date cannot be in the future.</strong>
                                <p>Please enter a valid received date.</p>
                            </div>
                            <div style='margin-top: 1rem;'>
                                <a href='{self.url("/complaints/new")}' class='btn'>🔄 Try Again</a>
                                <a href='{self.url("/")}' class='btn btn-secondary' style='margin-left: 1rem;'>🏠 Home</a>
                            </div>
                        </div>
                        """
                        body, ctype, code = page("Day 56 - Error", content).encode(), "text/html; charset=utf-8", 422
                        self.send_response(code)
                        self.send_header("Content-Type", ctype)
                        self.send_header("Content-Length", str(len(body)))
                        self.end_headers()
                        self.wfile.write(body)
                        return
                    
                    # Classify complaint
                    classification = mock_classify(text)
                    
                    # Save to database first to get ID
                    db_path = os.getenv("DB_PATH", "/tmp/day56.db")
                    conn = sqlite3.connect(db_path)
                    try:
                        cursor = conn.execute(
                            "INSERT INTO complaints(text, received_date, channel, classification) VALUES(?,?,?,?)",
                            (text, received_date, channel, json.dumps(classification))
                        )
                        complaint_id = cursor.lastrowid
                        conn.commit()
                        
                        # Generate draft letter with the actual ID
                        draft = draft_acknowledgement({'text': text, 'received_date': received_date, 'id': complaint_id})
                        
                        # Update draft in database
                        conn.execute(
                            "UPDATE complaints SET draft=? WHERE id=?", 
                            (draft, complaint_id)
                        )
                        conn.commit()
                    finally:
                        conn.close()
                    
                    # Success message
                    content = f"""
                    <div class='card'>
                        <div class='card-header'>
                            <h2>✅ Success!</h2>
                        </div>
                        <div class='alert alert-success'>
                            <strong>Complaint recorded successfully!</strong>
                            <p>Your complaint has been saved with ID #{complaint_id}.</p>
                        </div>
                        <div style='margin-top: 1rem;'>
                            <a href='{self.url(f"/complaints/{complaint_id}")}' class='btn'>👁️ View Complaint</a>
                            <a href='{self.url("/complaints/new")}' class='btn' style='margin-left: 1rem;'>➕ Record Another</a>
                            <a href='{self.url("/queue")}' class='btn btn-secondary' style='margin-left: 1rem;'>📋 View Queue</a>
                        </div>
                    </div>
                    """
                    body, ctype, code = page("Day 56 - Success", content).encode(), "text/html; charset=utf-8", 200
                except Exception as e:
                    content = f"""
                    <div class='card'>
                        <div class='card-header'>
                            <h2>❌ Error</h2>
                        </div>
                        <div class='alert alert-danger'>
                            <strong>Failed to save complaint:</strong>
                            <p>{str(e)}</p>
                        </div>
                        <div style='margin-top: 1rem;'>
                            <a href='{self.url("/complaints/new")}' class='btn'>🔄 Try Again</a>
                            <a href='{self.url("/")}' class='btn btn-secondary' style='margin-left: 1rem;'>🏠 Home</a>
                        </div>
                    </div>
                    """
                    body, ctype, code = page("Day 56 - Error", content).encode(), "text/html; charset=utf-8", 500
        elif self.path.startswith("/complaints/") and "/decision" in self.path:
            try:
                # Extract complaint ID from path
                complaint_id = int(self.path.split("/")[2])
                
                # Read form data
                content_length = int(self.headers['Content-Length'])
                post_data = self.rfile.read(content_length).decode('utf-8')
                params = parse_qs(post_data)
                
                actor = params.get('actor', [''])[0].strip()
                action = params.get('action', [''])[0].strip()
                
                if not actor or not action:
                    # Redirect back with error
                    self.send_response(303)
                    self.send_header("Location", self.url(f"/complaints/{complaint_id}"))
                    self.end_headers()
                    return
                
                # Get current complaint
                db_path = os.getenv("DB_PATH", "/tmp/day56.db")
                conn = sqlite3.connect(db_path)
                try:
                    cursor = conn.execute("SELECT * FROM complaints WHERE id=?", (complaint_id,))
                    complaint = cursor.fetchone()
                    
                    if not complaint:
                        # Redirect back with error
                        self.send_response(303)
                        self.send_header("Location", self.url(f"/complaints/{complaint_id}"))
                        self.end_headers()
                        return
                    
                    cid, text, received_date, channel, classification, draft, status = complaint
                    
                    # Validate action
                    if action not in ['approve', 'edit', 'reject']:
                        # Redirect back with error
                        self.send_response(303)
                        self.send_header("Location", self.url(f"/complaints/{complaint_id}"))
                        self.end_headers()
                        return
                    
                    # Determine new status
                    new_status = {
                        'approve': 'approved',
                        'edit': 'pending',
                        'reject': 'rejected'
                    }[action]
                    
                    # Log audit trail
                    timestamp = datetime.now().isoformat()
                    conn.execute("""
                        INSERT INTO audit(complaint_id, actor, ts, action, before, after)
                        VALUES(?, ?, ?, ?, ?, ?)
                    """, (complaint_id, actor, timestamp, action, draft, draft))
                    
                    # Update complaint status
                    conn.execute("""
                        UPDATE complaints SET status=? WHERE id=?
                    """, (new_status, complaint_id))
                    conn.commit()
                finally:
                    conn.close()
                
                # Redirect to complaint view
                self.send_response(303)
                self.send_header("Location", self.url(f"/complaints/{complaint_id}"))
                self.end_headers()
                return
            except Exception as e:
                # Redirect back with error
                try:
                    complaint_id = int(self.path.split("/")[2])
                    self.send_response(303)
                    self.send_header("Location", self.url(f"/complaints/{complaint_id}"))
                except:
                    self.send_response(303)
                    self.send_header("Location", self.url("/"))
                self.end_headers()
                return
        else:
            content = """
            <div class='card'>
                <div class='card-header'>
                    <h2>❌ Page Not Found</h2>
                </div>
                <p>The requested page could not be found.</p>
                <div style='margin-top: 1rem;'>
                    <a href='{self.url("/")}' class='btn'>🏠 Home</a>
                </div>
            </div>
            """
            body, ctype, code = page("Day 56 - Not Found", content).encode(), "text/html; charset=utf-8", 404
            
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