# Spec: Day 56 Complaint Clock Keeper (team grp01)
Status: draft | agreed (Spec Owner initials + time)

## Story 1: Log a complaint and see it saved
As a complaint analyst, I want to enter a complaint's text, received date, and channel, so that I can track it with a unique ID.
### Checks
- [x] Given I entered "Customer was charged $50 overdraft fee without authorization" as complaint text, 2027-01-10 as received date, and "web" as channel, when I save it, then I see confirmation with ticket number "CLK-2027-0001".
### Not in this story
- Classification of the complaint
- Deadline calculation
- Draft letter generation

## Story 2: View automatic classification
As a complaint analyst, I want to see the complaint automatically classified, so that I can prioritize and route it appropriately.
### Checks
- [x] Given a complaint about unauthorized overdraft fees received on 2027-01-10, when I view it, then I see product="chequing_savings", issue_type="fees_charges", urgency="medium", and no flags set.
### Not in this story
- Deadline calculation
- Letter drafting
- Work queue sorting

## Story 3: See the 56-day deadline
As a complaint analyst, I want to see the correct 56-day deadline calculated automatically in code (never by AI), so that I don't miss regulatory response deadlines.
### Checks
- [ ] Given a complaint received on 2027-01-10, when I view it on 2027-01-15, then I see "Deadline: 2027-03-07 · 51 days left".
- [ ] Given a complaint received on 2028-01-10 (leap year), when I view it, then I see "Deadline: 2028-03-06 · 55 days left".
- [ ] Given a complaint received on 2027-01-10, when I view it on 2027-03-10, then I see "Deadline: 2027-03-07 · OVERDUE by 3 days" in red text.
### Not in this story
- Classification of complaints
- Draft letter generation
- Approval workflow

## Story 4: Get a draft acknowledgment letter
As a complaint analyst, I want a draft acknowledgment letter, so that I can quickly respond to the customer.
### Checks
- [ ] Given a complaint with ticket number CLK-2027-0001 received on 2027-01-10, when I request a draft letter, then I see a letter stating we acknowledge receipt, will investigate within 56 days (deadline 2027-03-07), and provide a reference to ticket CLK-2027-0001.
### Not in this story
- Editing or approving the letter
- Sending the letter
- Customizing letter content

## Story 5: Approve, edit or reject draft letters and sort work queue
As a complaint analyst, I want to approve/edit/reject letters with audit logging and see my work queue sorted by deadline pressure, so that urgent complaints are handled first.
### Checks
- [ ] Given three complaints with deadlines 10, 5, and 15 days away respectively, when I view the work queue, then they are ordered with 5 days, 10 days, then 15 days remaining.
- [ ] Given a draft letter for ticket CLK-2027-0001, when I click "Approve" as reviewer "analyst-001", then my action is logged with timestamp and reviewer identifier, and the complaint status changes to "Approved".
- [ ] Given a draft letter for ticket CLK-2027-0002, when I click "Reject" with comment "Missing key facts" as reviewer "analyst-001", then my action is logged with timestamp, reviewer identifier and comment, and I can revise and resubmit the draft.
- [ ] Given a draft letter for ticket CLK-2027-0003, when I click "Edit" and modify the content, then I can save the changes and proceed with approval.
### Not in this story
- Generating final response letters
- Email notifications
- External system integration

## Not now (parking lot)
- Final response letter drafting
- Multi-analyst assignment and collaboration
- Performance metrics dashboard
- Integration with external CRM systems
- Escalation notifications

## Open questions
(none)