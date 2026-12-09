# Problem
## Who has the problem
Complaint analysts at a fictional bank receive customer complaints across multiple channels (phone, web, email, branches) and need to process them consistently.

## What happens today (in their words)
We manually classify each complaint by product area and issue type, calculate the 56-day deadline using a calculator or spreadsheet, determine priority based on urgency flags, and type up individualized acknowledgment letters. It's repetitive work that takes time away from actually investigating and resolving the complaints.

## Why it matters (cite only the FCAC rule in deadline-rules; no invented numbers)
According to the FCAC Guideline on Complaint-Handling Procedures for Banks and Authorized Foreign Banks, banks are expected to resolve complaints or give a final response within 56 calendar days of receiving them. Missing this deadline or calculating it incorrectly creates compliance risk.

## What "better" looks like by end of day
An analyst can paste a complaint's text, enter when it was received and by what channel, and immediately see:
- Automatic classification (product, issue type, urgency level)
- The correct 56-day deadline computed automatically
- A draft acknowledgment letter with ticket number and next steps
- A work queue sorted by deadline pressure (soonest first)

## Out of scope (non-goals)
- Sending emails or any external communication
- Using real customer data or integrating with live systems
- Login/SSO or user management
- Final response letters (this is only for acknowledgments)
- French translation
- Historical data migration or reporting

## Assumptions
- Complaint volume is low enough that each can be individually processed
- All complaints come in as text that can be copy-pasted
- Analysts review and approve all generated content before any external use
- The system only handles the acknowledgment stage, not investigation or resolution