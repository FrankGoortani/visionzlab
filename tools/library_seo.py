"""Search titles and buyer questions for the generated use-case library pages.

CASES: case slug -> (title, question, answer). The title is at most 52 characters, so "title | VisionzLab" stays
within 65. The question is what an owner or manager would type into Google or ChatGPT. The answer restates the case's
own tagline and flow in two or three sentences: no results, savings, accuracy or speed claims, and it always says what
stays with a person.
HUBS: (facet kind, facet id) -> (question, answer), and INDEXES: facet kind -> (question, answer), same rules.

tools/build.py fails when a live page has no entry, so a new library wave needs its entries written first.
"""

CASES = {
    "acct-document-intake": (
        "AI Document Intake for Accounting Firms",
        "How can an accounting firm sort client documents without renaming every file by hand?",
        "An AI agent splits combined PDFs and phone photos, reads and names each document, and files it by client and "
        "year. It also compares the file with last year's and lists what hasn't arrived. Your staff approve every "
        "filing and every reminder."),
    "acct-tb-analysis": (
        "AI Trial Balance Review for Accountants",
        "Can AI do a first review of a trial balance?",
        "Yes, as a first look. An AI agent applies your firm's rules to the trial balance, GL detail and journal "
        "entries, such as movements above materiality or entries near year end, and drafts observations. The "
        "accountant decides what matters and signs off."),
    "acct-vouching": (
        "AI Vouching Support for Audit Teams",
        "Can AI help an audit team find and compare supporting documents?",
        "Yes. After your team picks the sample, an AI agent finds each supporting document, compares vendor, date, "
        "amount and period, and builds the vouching worksheet. The auditor judges every difference and concludes."),
    "acct-flexible-reporting": (
        "AI Client Reporting for Accounting Firms",
        "How can an accounting firm build monthly report packs in each client's own layout?",
        "An AI agent maps the client's ledger to the layout they asked for, builds each section, checks that it ties "
        "and drafts the cover note. The accountant reviews every number and sends the pack."),
    "bk-reconciliation-prep": (
        "AI Bank Reconciliation Prep for Bookkeepers",
        "Can AI match receipts to bank transactions for a bookkeeper?",
        "Yes. An AI agent matches receipts to bank lines, suggests categories from your rules and prepares the "
        "reconciliation, with the unmatched items listed. The bookkeeper approves every entry before anything is "
        "posted."),
    "ins-pending-requirements": (
        "AI Tracking for Pending Insurance Requirements",
        "How can an insurance office keep track of pending requirements on new business?",
        "An AI agent matches each carrier, MGA and exam-booking notice to its case, keeps one pending list per case "
        "and drafts the follow-up. The case manager sends every follow-up and talks to the client."),
    "ins-file-completeness": (
        "AI Completeness Check for Life Applications",
        "How can an advisor check that a life insurance application is complete before submitting it?",
        "An AI agent cross-checks the needs analysis, reason-why letter, KYC, application and the advisor's licence "
        "and E&O dates against each other, then lists the gaps. It never judges suitability: the advisor fixes the "
        "gaps and compliance signs off."),
    "ins-edocs-desk": (
        "AI Carrier eDocs Processing for Brokers",
        "How can a brokerage process carrier eDocs without opening each one to see what it needs?",
        "An AI agent reads each eDoc and service email, including the attachment itself, says what action is needed "
        "and drafts the activity in your broker management system. A CSR approves every reply and policy change."),
    "ins-submission-package": (
        "AI Commercial Submission Packages for Brokers",
        "Can AI put together a commercial insurance submission from applications and loss runs?",
        "Yes. An AI agent pulls the details out of the application, loss runs and schedule of values, lists what's "
        "missing and assembles the package. The broker picks the markets and sends it."),
    "ins-adjuster-report": (
        "AI First Draft of a Property Adjuster's Report",
        "Can AI draft the first report on a property claim from an adjuster's field notes?",
        "Yes, as a first draft. An AI agent reads the field notes, photo captions and contractor estimates, drafts "
        "the first sections and compares the estimates with the observed scope. The licensed adjuster edits every "
        "word, sets the reserve and signs."),
    "ins-benefits-renewal": (
        "AI Group Benefits Renewal Packs for Advisors",
        "How can a benefits advisor prepare a group renewal pack from the carrier's letter?",
        "An AI agent turns the renewal letter and the plan's aggregated claims experience into rate and experience "
        "tables, plus a list of questions to ask. It uses totals by benefit only, never individual claims. The "
        "advisor makes any recommendation."),
    "ins-commission-recon": (
        "AI Insurance Commission Reconciliation",
        "How can a brokerage reconcile carrier commission statements that all use different formats?",
        "An AI agent matches each statement line to a policy in your broker management system, checks the rate and "
        "split, and lists the exceptions. Finance approves every adjustment and query."),
    "ins-inforce-change": (
        "AI for In-Force Policy Change Paperwork",
        "Can AI prepare beneficiary, address and ownership change forms for a life policy?",
        "Yes. An AI agent prepares the carrier's form from the client's request and checks that it is complete. The "
        "advisor reviews it with the client, and the client signs."),
    "ins-policy-check": (
        "AI Policy Checking for Insurance Brokers",
        "Can AI check an issued policy against the binder and quote?",
        "Yes. An AI agent compares the issued policy with the binder and the quote line by line, flags every "
        "difference and prepares a comparison with last year's terms. The broker reviews each difference and asks "
        "the insurer to correct it."),
    "ins-policy-change-intake": (
        "AI Agent for Insurance Policy Change Requests",
        "How can an AI agent handle endorsement and policy change requests?",
        "It reads each broker email asking to add a vehicle, add an insured, cancel or renew with changes, prepares "
        "the change record and lists what's missing. An underwriter or licensed staff member approves every change."),
    "ins-coi-requests": (
        "AI for Certificate of Insurance (COI) Requests",
        "Can AI prepare certificates of insurance from emailed requests?",
        "Yes, as drafts. An AI agent reads the request, drafts the certificate from the policy record and flags "
        "anything that record doesn't show. Licensed staff approve every certificate before it is issued."),
    "ins-group-enrolment": (
        "AI Group Benefits Enrolment Processing",
        "How can a benefits administrator stop retyping enrolment forms into the carrier's system?",
        "An AI agent reads paper forms, spreadsheets of changes and termination emails, checks eligibility dates and "
        "prepares the entries for the carrier's admin system. The administrator approves every entry."),
    "ins-bordereaux": (
        "AI Bordereaux Processing for MGAs",
        "How can an MGA check bordereaux that arrive in different layouts?",
        "An AI agent maps every column to the insurer's required schema, checks each row and reports the errors. MGA "
        "finance fixes or accepts each error and approves the checked bordereau."),
    "ins-uw-triage": (
        "AI Underwriting Submission Triage",
        "How can AI help an underwriter sort a queue of broker submissions?",
        "An AI agent summarises each submission, checks it against your appetite guide, lists what's missing and "
        "suggests an order to work in. The underwriter decides what to quote, refer or decline."),
    "ins-renewal-remarketing": (
        "AI Renewal and Remarketing Lists for P&C Brokers",
        "How can a P&C brokerage decide which renewals to remarket?",
        "An AI agent builds the renewal list from your book export, compares each renewal offer with the expiring "
        "term and drafts remarketing notes. The broker decides what to remarket and advises every client."),
    "mtg-doc-checklist": (
        "AI Mortgage Document Collection and Checking",
        "How can a mortgage agent keep track of which documents each client still owes?",
        "An AI agent checks each pay stub, letter and statement against the lender's conditions, keeps a "
        "missing-items list for every file and drafts the reminders. The licensed agent sends them and verifies ID."),
    "mtg-renewals": (
        "AI Mortgage Renewal Pipeline for Brokers",
        "How can a mortgage broker stay ahead of clients' renewal dates?",
        "An AI agent builds a renewal calendar from your book of maturity dates, checks consent before any email and "
        "drafts the outreach. The licensed agent advises every client and makes every decision."),
}

HUBS = {
    ("functions", "finance"): (
        "What can AI do for a small company's finance team?",
        "It can do the first pass on invoices, statements, reconciliations and month-end packs: read the paperwork, "
        "match it to orders and payments, and list what doesn't tie. Your controller or bookkeeper approves every "
        "posting and payment."),
    ("functions", "sales"): (
        "How can AI help a sales team answer quote requests?",
        "An AI agent reads the request, matches the items to your catalogue and price rules, and drafts the quote "
        "with any gaps called out. A salesperson sets the price and decides what goes out."),
    ("functions", "service"): (
        "Can AI help with customer emails without sending anything on its own?",
        "Yes. An AI agent can log and sort each message, find the order or account behind it and draft a reply from "
        "your policies. Your service staff read, change and send every reply."),
    ("functions", "operations"): (
        "What operations paperwork can AI check?",
        "Orders, receiving counts, delivery tickets, schedules and work orders that have to agree with each other. An "
        "AI agent compares them and holds whatever doesn't line up, and a supervisor settles each exception."),
    ("functions", "compliance"): (
        "Can AI check files against our compliance checklist?",
        "Yes. An AI agent can test each file against your own checklist and policies, cite where each finding came "
        "from and mark what it can't confirm. Your compliance lead judges each finding and signs off."),
    ("functions", "leadership"): (
        "Can AI prepare a weekly or monthly management report?",
        "Yes, as a draft. An AI agent gathers the figures from your systems, lays them out against goals and budget, "
        "and marks any number it couldn't verify. The owner of each figure checks it before anyone relies on it."),
    ("skills", "extract"): (
        "Can AI pull data out of PDFs, scans and emails?",
        "Yes. An AI agent reads each document, pulls out the fields your system needs and links every value to its "
        "place on the page. It marks anything it's unsure of, and a person confirms those values."),
    ("skills", "match"): (
        "Can AI compare two sets of records, such as invoices and orders?",
        "Yes. An AI agent lines the records up, explains each difference and proposes how to resolve it. Your team "
        "decides which differences are acceptable and approves every posting or correction."),
    ("skills", "check"): (
        "Can AI review documents against a checklist?",
        "Yes, when the rules are written down. An AI agent tests each file against your required documents, dates and "
        "limits, and shows the evidence behind every pass or flag. A person makes the final call on each flag."),
    ("skills", "triage"): (
        "Can AI sort a shared queue and send each request to the right person?",
        "Yes. An AI agent reads each item, tags its type and priority using your rules and routes it with a suggested "
        "next step. Staff can change any routing, and nothing is closed without them."),
    ("skills", "draft"): (
        "Can AI draft emails and quotes, then wait for approval?",
        "Yes. An AI agent can write the draft from your templates, past examples and the facts in the file, then "
        "leave it in a queue. With no permission to send, it has to wait until someone on your team approves the "
        "draft."),
    ("skills", "report"): (
        "Can AI build a recurring report from several systems?",
        "Yes. An AI agent collects the figures, lays out the tables and charts, works out the variances and drafts "
        "the notes, each tied to its source. The person responsible reviews the numbers and wording first."),
    ("skills", "schedule"): (
        "Can AI track renewal dates and deadlines across our files?",
        "Yes. An AI agent reads the dates out of your documents, builds one calendar of what's due and drafts the "
        "reminders. A person confirms each date and approves every reminder before it goes out."),
    ("tasks", "shared-inbox"): (
        "Is it safe to let an AI tool read a shared mailbox that receives client requests?",
        "It can be, if you limit what the tool can do. Give it access to that mailbox only, let it read and draft but "
        "not send, use an AI service that doesn't train on your data, and have your team review every draft."),
    ("tasks", "applications"): (
        "How can AI help with applications that have missing documents?",
        "An AI agent checks each file against the requirement list, compares names, dates and figures across the "
        "documents and drafts the request for what's missing. The person responsible decides when the file is "
        "complete."),
    ("tasks", "renewals"): (
        "How can AI help with renewals and follow-ups?",
        "An AI agent lists what's coming due or overdue, checks consent before any outreach and drafts each reminder. "
        "Your staff decide who is contacted, and regulated advice comes only from the licensed person."),
    ("tasks", "statements"): (
        "Can AI reconcile statements with our books?",
        "Yes. An AI agent compares each statement with your ledger line by line, lists missing items, duplicates and "
        "rate differences, and drafts a query for each one. Finance decides every adjustment."),
    ("tasks", "month-end"): (
        "What can AI do in the month-end close?",
        "It can track the close checklist, find account movements above your threshold, draft explanations from the "
        "documents behind them and fill the report template. The controller reviews the explanations and signs off."),
    ("tasks", "report-packs"): (
        "Can AI write the first draft of a monthly report pack?",
        "Yes. An AI agent gathers the figures, compares them with plan or last period, and drafts a narrative that "
        "links every number to its source. The report owner edits it and decides who receives it."),
}

INDEXES = {
    "industries": (
        "Which businesses can use AI agents for office work?",
        "Businesses where similar documents, requests and deadlines arrive every day. An insurance brokerage might "
        "start with certificate requests, a mortgage broker with missing documents and an accounting firm with "
        "year-end files. The agent prepares the work and your people approve it."),
    "functions": (
        "Which part of the business should start with AI?",
        "Start where the same paperwork arrives every day, the rules are clear and someone already checks the result, "
        "such as quoting, order entry, a shared inbox or month-end. Pick one workflow, prove it, then move to the "
        "next."),
    "skills": (
        "What can an AI agent do in an office workflow?",
        "It can read documents and pull out data, match records, check files against your rules, sort requests, write "
        "first drafts, build reports and track dates. A person still makes the decisions and approves what goes out."),
    "tasks": (
        "Which office tasks can an AI agent take on?",
        "Repeated tasks with clear inputs and rules: sorting a shared inbox, chasing missing documents, tracking "
        "renewals, reconciling statements and drafting report packs. Tasks that depend on judgment, negotiation or "
        "licensed advice stay with your people."),
}
