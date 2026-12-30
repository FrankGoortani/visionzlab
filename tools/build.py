#!/usr/bin/env python3
"""Generate the static VisionzLab site.

Pages are plain HTML written into the repo and served by GitHub Pages as-is;
this script only removes the need to hand-copy the header, footer, analytics
and structured data across pages. Python 3 standard library only.

    python3 tools/build.py        # rewrite every page, sitemap.xml and llms.txt
"""
import datetime
import html
import html.parser
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = "https://visionzlab.com"
BRAND = "VisionzLab"
TODAY = datetime.date.today().isoformat()

# Contact and analytics endpoints. Both are personal-account hostnames for now;
# swap them here once brand-neutral replacements exist.
CONTACT_URL = "https://frankgoortani.typeform.com/to/VaoYV6iJ"
UMAMI_HOST = "https://nas.tailb423d6.ts.net"
UMAMI_SITE_ID = "571a5a54-c7bd-41d4-969d-3026dae95234"

# HubSpot booking form (VisionzLab account, form "VisionzLab - Book a discovery session"). Once HUBSPOT_FORM_ID
# is set, every "Book" button goes to the site's own /book/ page instead of CONTACT_URL; the form there creates
# the contact in HubSpot with the lead source in the hidden `vzl_ref` property. Values are from the form's embed code.
HUBSPOT_PORTAL_ID = "343785035"
HUBSPOT_REGION = "na3"
HUBSPOT_FORM_ID = "b480b50f-caa3-41e0-954c-d94193f284e3"
BOOK_SLUG = "book/"
# Frank's Google Calendar appointment schedule "AI Consultation" (60 min, Google Meet), the same booking page the
# outreach emails link to (calendar.app.google/yr17btY8j1g5b4BR8). /book/ shows it right after the HubSpot form is
# submitted, so a visitor requests and books in one visit. `?gv=true` is Google's embeddable view. "" turns it off.
BOOKING_CALENDAR_URL = ("https://calendar.google.com/calendar/appointments/schedules/"
                        "AcZssZ2_bzCYAv1rz3IjgukgLGWdTnOVV1FZv3tWqkG6UfWNOCVAJ-DWqKypeErih1wy5DE7hlsbq85K?gv=true")
# HubSpot Meetings scheduling page (Sales > Meetings in the VisionzLab portal), synced to the same Google Calendar.
# When set it replaces BOOKING_CALENDAR_URL: the booking is logged as a meeting on the HubSpot contact and still
# lands in Google Calendar. The page prefills name and email from the form just submitted.
HUBSPOT_MEETINGS_URL = "https://meetings-na3.hubspot.com/frank-goortani"

LEGAL_NAME = "VisionZone One Consulting Inc."

# Illustrations (generated in the site's isometric line-art style). Missing files fall back to computer.webp.
# Any further items are smaller copies, (path, width) from narrowest up, offered through srcset.
ART = {
    "machine": ("public/art/workflow-machine.webp", 1448, 1086, ("public/art/workflow-machine-660.webp", 660),
                ("public/art/workflow-machine-800.webp", 800)),
    "hero": ("public/art/hero-agents.webp", 1200, 800, ("public/art/hero-agents-800.webp", 800)),
    "sprint": ("public/art/sprint.webp", 900, 900, ("public/art/sprint-660.webp", 660)),
    "lab": ("public/art/lab.webp", 900, 900, ("public/art/lab-660.webp", 660)),
    "teach": ("public/art/tier-teach.webp", 900, 900, ("public/art/tier-teach-660.webp", 660)),
    "setup": ("public/art/tier-setup.webp", 900, 900, ("public/art/tier-setup-660.webp", 660)),
    "build": ("public/art/tier-build.webp", 900, 900, ("public/art/tier-build-660.webp", 660)),
    "employee": ("public/art/tier-employee.webp", 900, 900, ("public/art/tier-employee-660.webp", 660)),
    "team": ("public/art/tier-team.webp", 900, 900, ("public/art/tier-team-660.webp", 660)),
    "security": ("public/art/security.webp", 900, 900, ("public/art/security-660.webp", 660)),
}
EMAIL_GENERAL = "hello@visionzlab.com"  # alias on frank@ (Workspace, 2026-11-01): no extra mailbox
EMAIL_FRANK = "frank@visionzlab.com"
EMAIL_SALES = "asal@visionzlab.com"
EMAIL_OUTREACH = "asal@getvisionzlab.com"  # alias of EMAIL_SALES, used for first emails to new leads
# Lets someone who got a first email confirm the sender on our own site (Frank, 2026-12-21).
OUTREACH_NOTE = (f'Our first email to you may come from {EMAIL_OUTREACH}. That address is ours. To check, write to '
                 f'<a class="link" href="mailto:{EMAIL_GENERAL}">{EMAIL_GENERAL}</a>.')

# Brand search: "visionzlab" is one word that Google readily "corrects" to "vision lab". These spellings tell it
# (WebSite + Organization alternateName) that the variants all mean this site, so a brand query resolves here.
ALT_NAMES = ["Visionz Lab", "VisionZ Lab", "VisionzLab AI", "visionzlab.com"]
# Official profiles of the company itself (not of people). Add each one here once it is confirmed to be ours.
# Instagram is "visionzlabs" because @visionzlab is held by another agency; the others are "visionzlab".
# The footer lists them under Company in this order; the URLs alone become the Organization's sameAs.
SOCIAL_PROFILES = [
    ("LinkedIn", "https://www.linkedin.com/company/visionzlab-ai/"),  # confirmed ours 2026-10-31 (Asal listed, website field set)
    ("YouTube", "https://www.youtube.com/@visionzlab"),               # set up 2026-11-08
    ("Instagram", "https://www.instagram.com/visionzlabs/"),          # set up 2026-11-08, connected to the Facebook Page 11-12
    ("Facebook", "https://www.facebook.com/visionzlab"),              # Page, set up 2026-11-08
    ("TikTok", "https://www.tiktok.com/@visionzlab"),                 # set up 2026-11-09
]
SAME_AS = [url for _, url in SOCIAL_PROFILES]

# Who we serve, stated the same way everywhere. AI engines recommend vendors whose pages say who they serve and
# where (GEO study 2026-11-01). Size mirrors asal references/ICP.md: normally 75-1,000 staff, a heuristic, not a
# cutoff. Pricing is described by model only; rates are never published.
WHO_WE_SERVE = ("Businesses from owner-run firms up to about 1,000 people, usually without an in-house AI team, "
                "across Canada and the United States. We're based in Ontario and work online or on site.")

ORG_ID = f"{SITE}/#organization"
WEBSITE_ID = f"{SITE}/#website"
ORG = {
    "@type": "ProfessionalService",
    "@id": ORG_ID,
    "name": BRAND,
    "alternateName": ALT_NAMES,
    "slogan": "AI that takes work off your team's plate.",
    "url": f"{SITE}/",
    "logo": {"@type": "ImageObject", "url": f"{SITE}/public/logo.png"},
    "image": f"{SITE}/public/og/home.png",
    "knowsAbout": ["AI agents", "Business process automation", "AI training for small businesses",
                   "Document intake automation", "Order entry automation", "AI workflow design",
                   "Cybersecurity reviews for small businesses", "Vulnerability remediation",
                   "AI tool security and data access"],
    **({"sameAs": SAME_AS} if SAME_AS else {}),
    "description": "VisionzLab helps small and mid-sized businesses put AI to work — "
                   "from teaching teams to build their own agents to building and running AI employees.",
    "legalName": "VisionZone One Consulting Inc.",
    "email": EMAIL_GENERAL,
    "areaServed": ["CA", "US"],
    "founder": {"@id": f"{SITE}/team/frank-goortani/#person"},
    "address": {"@type": "PostalAddress", "addressRegion": "ON", "addressCountry": "CA"},
    "contactPoint": [
        {"@type": "ContactPoint", "contactType": "sales", "email": "asal@visionzlab.com",
         "areaServed": ["CA", "US"], "availableLanguage": ["en"]},
        {"@type": "ContactPoint", "contactType": "customer support", "email": EMAIL_GENERAL,
         "areaServed": ["CA", "US"], "availableLanguage": ["en"]},
    ],
}
WEBSITE = {"@type": "WebSite", "@id": WEBSITE_ID, "name": BRAND, "alternateName": ALT_NAMES, "url": f"{SITE}/",
           "inLanguage": "en", "publisher": {"@id": ORG_ID}}

e = html.escape

# --------------------------------------------------------------------------
# Content
# --------------------------------------------------------------------------

PRICING_SUMMARY = ("The first discovery call is free. The Discovery Sprint is a fixed fee agreed before it starts. "
                   "Builds are fixed-price for a fixed scope; managed AI employees and AI teams are monthly. "
                   "We don't publish rates: we quote a defined first step after the discovery call.")

# How a client's own person grows into running their agents (Frank, 2026-12-02: "Apprenticeship line"). Our own
# watch-one, build-one, run-one shape; deliberately not a named multi-verb framework. Shown on tiers with
# "apprentice": True and in the 4S Sustain stage.
APPRENTICE_LEAD = "The person on your team who knows the work learns by doing."
APPRENTICE = [
    ("Watch us build one", "We build the first workflow with that person beside us, so nothing is a black box."),
    ("Build the next one with us", "They shape the second one with us, and we check it before it goes live."),
    ("Run the one after that yourselves", "Your team spots the next workflow, sets it up and keeps it running."),
]

TIERS = [
    {
        "slug": "services/ai-training/", "priced": "Quoted for the agreed sessions before work starts.", "art": "teach",
        "apprentice": True,
        "tier": "Teach",
        "nav": "AI Training",
        "title": "AI Agent Training for Small Businesses",
        "description": "Hands-on workshops and coaching that teach your team to set up and run "
                       "their own AI agents and automations with tools you already pay for.",
        "lead": "We teach your team to build and run their own AI agents — so the know-how stays in-house.",
        "for": "Owners and teams who want to do it themselves and need someone to show them how.",
        "get": [
            "A hands-on workshop built around your own day-to-day work, not generic demos",
            "Your team sets up its first working agents during the session",
            "A written playbook: which tools, which tasks, which guardrails",
            "Follow-up coaching sessions as your team takes on more",
        ],
        "how": [
            ("Pick the work", "We spend a short call finding the repetitive tasks worth automating first."),
            ("Workshop", "A half-day or full-day session where your team builds, with us beside them."),
            ("Coach", "Short check-ins while your team rolls agents out to real work."),
        ],
        "next": "services/ai-agent-setup/",
        "faq": [
            ("Do we need technical staff?", "No. The workshops are designed for business teams. "
             "If you have technical people, we go deeper with them."),
            ("Which tools do you teach?", "The ones that fit your business — usually the AI assistants and "
             "automation tools you already have access to. We don't sell software licences."),
            ("Can you do it remotely?", "Yes. Workshops run online or on site."),
        ],
    },
    {
        "slug": "services/ai-agent-setup/", "priced": "Quoted for the agreed scope before work starts.", "art": "setup",
        "apprentice": True,
        "tier": "Guided setup",
        "nav": "Agent Setup",
        "title": "AI Agent Setup Service",
        "description": "We set up your first AI agent with your team, connect it to your tools, "
                       "and hand it over with a playbook so you can run it yourselves.",
        "lead": "We set up your first AI agent alongside your team, then hand it over with everything you need to run it.",
        "for": "Businesses that want a working agent quickly, and want to own it afterwards.",
        "get": [
            "One agent configured for a real task in your business",
            "Connected to the tools and data it needs, with sensible permissions",
            "Your team trained on running, adjusting and checking it",
            "A handover playbook and a short support window after go-live",
        ],
        "how": [
            ("Scope", "We agree one task, what good looks like, and what the agent may and may not do."),
            ("Set up together", "We configure it with your team in the room, so nothing is a black box."),
            ("Hand over", "You run it. We stay on call for a short window to tune it."),
        ],
        "next": "services/ai-development/",
        "faq": [
            ("How long does setup take?", "Usually days, not months, for a single well-defined task."),
            ("Who owns the agent?", "You do. It runs on your accounts and tools."),
            ("What if it needs more than off-the-shelf tools?", "Then it's a build — see AI Agent Development."),
        ],
    },
    {
        "slug": "services/ai-development/", "priced": "A fixed price for a fixed scope, agreed before work starts.", "art": "build",
        "tier": "Build",
        "nav": "AI Development",
        "title": "Custom AI Agent Development",
        "description": "Fixed-scope, fixed-price development of production AI agents and automations, "
                       "built to your requirements and handed over to your team.",
        "lead": "We design and build a production AI agent or automation to your requirements, at a fixed price, and hand it over.",
        "for": "Businesses with a clear use case that off-the-shelf tools can't handle.",
        "get": [
            "A production-grade AI agent or automation, integrated with your systems",
            "Human approval steps, audit logs and guardrails where they matter",
            "Fixed scope and fixed price agreed before work starts",
            "Documentation and a handover so your team can own it",
        ],
        "how": [
            ("Discovery", "A short paid sprint that ends in a working prototype and a costed plan."),
            ("Build", "Milestone-based delivery with demos along the way."),
            ("Hand over", "Production release, documentation and training for your team."),
        ],
        "next": "services/ai-employee/",
        "faq": [
            ("How long does a build take?", "Most first builds take 4–12 weeks depending on scope and integrations."),
            ("Do you work with our existing systems?", "Yes. Integration with what you already run is the point."),
            ("What happens after handover?", "You own your data and everything specific to your business, and you can keep using the system for good. If you'd rather we keep it running, see AI Employee."),
        ],
    },
    {
        "slug": "services/ai-employee/", "priced": "One monthly plan based on your team size, with setup included. "
                                           "We agree it before work starts.", "art": "employee",
        "trust": [
            "Only approved business AI plans, whose terms exclude training on your data",
            "Built inside accounts you own wherever possible, and you can switch our access off at any time",
            "Every step is logged, and a person approves every action that matters",
        ],
        "tier": "Build & maintain",
        "nav": "AI Employee",
        "title": "Always-On AI Employee for Your Business",
        "description": "An always-on AI employee for one defined role, working from a company brain you own. "
                       "We build it and keep it working for a monthly fee.",
        "lead": "We organize how your company runs into a company brain you own, then put an always-on AI employee "
                "to work on one defined role and keep it working for a monthly fee.",
        "for": "Owner-led businesses that want the result without having to maintain the technology.",
        "get": [
            "A company brain: your offers, customers, suppliers, who decides what and how you do things, in one "
            "place you own, with a source and owner on each entry",
            "An always-on AI employee for one defined role, such as a daily operations brief, document intake, "
            "inbox triage, follow-ups, a first pass on quotes, or order entry",
            "Research skills written for your industry",
            "Regular maintenance: updates, fixes and improvements on a schedule",
            "A monthly report on what it did and where a person had to step in",
            "People stay in charge of anything that needs judgment or sign-off",
        ],
        "how": [
            ("Define the role", "We map the tasks, the rules, and where a person must approve."),
            ("Build the brain", "We connect your tools, write down how you work, and set who can see what."),
            ("Build and launch", "We build it, run it alongside your team, then hand it the work."),
            ("Maintain", "We look after it month to month so it keeps doing the job well."),
        ],
        "next": "services/ai-team/",
        "faq": [
            ("Does it really work around the clock?", "Yes. It keeps working when nobody is at a computer, and "
             "anything that matters waits for a person to approve it. Our own support is scheduled, within business days."),
            ("How is this different from ChatGPT or Copilot?", "Those tools only know what someone gives them. We organize "
             "what your company knows, keep it current and put it to work on a defined job."),
            ("Is an AI employee the same as an AI agent or an AI worker?", "Yes. AI employee, AI worker, AI agent and "
             "digital worker are different names for the same idea: software that does a defined job rather than just "
             "answering questions. Ours does one role in your business, inside the tools you already use, and your team "
             "approves the decisions that matter."),
            ("Who owns the company brain?", "You do. It lives in accounts you control wherever possible, and it stays with "
             "you if you change AI provider or stop working with us."),
            ("Which AI does it use?", "You choose from our approved list of business plans whose terms exclude training "
             "on your data."),
            ("Is this cheaper than hiring?", "It depends on the scope, usage and human review needed. We agree one monthly "
             "plan based on your team size, with setup included, so you can compare the total cost with your alternatives."),
            ("What does maintenance include?", "Scheduled care: updates, fixes within business days, and "
             "improvements. It is not a 24/7 on-call service."),
            ("Who checks its work?", "Your team approves anything sensitive. The AI employee prepares; people decide."),
        ],
    },
    {
        "slug": "services/ai-team/", "priced": "A monthly retainer sized to the work.", "art": "team",
        "tier": "Embedded capacity",
        "nav": "AI Team",
        "title": "An AI Engineering Team Instead of a New Hire",
        "description": "Before you hire a software or AI engineer, consider senior AI engineering capacity on "
                       "retainer, building what the role would build with an AI-first stack.",
        "lead": "Senior AI engineering capacity on retainer — building what a new hire would build, without the hire.",
        "for": "Companies about to hire for software, automation or AI work.",
        "get": [
            "Senior architects and engineers working as an extension of your team",
            "An AI-first delivery stack, so small teams ship what larger ones used to",
            "Flexible monthly capacity you can scale up or down",
            "Agreed scope, onboarding and monthly capacity without adding permanent headcount",
        ],
        "how": [
            ("Share the role", "Send us the job description. We tell you which parts we can take on."),
            ("Agree capacity", "A monthly retainer or flexible capacity, agreed together and sized to the work."),
            ("Ship", "We work in your tools and rhythm, with regular demos and reviews."),
        ],
        "next": None,
        "faq": [
            ("Is this staff augmentation?", "Partly. You get senior people, but we also bring the AI tooling "
             "and delivery approach that make a small team go further."),
            ("Can we start small?", "Yes. We recommend starting with one defined project and reviewing the results before expanding."),
            ("Where is the team?", "Based in Ontario, Canada. We work with businesses across Canada and the US."),
        ],
    },
]

# Security Review (added 2026-11-03). A separate service, not a sixth rung on the AI ladder: it sells to the same
# businesses for a different reason. Research and claim limits: asal repo
# foundation/visionzlab/SECURITY_REVIEW_OFFER_2026-11-03.md. Claim rules: never "penetration test", never "certified",
# never a guarantee, never an insurer's decision; nothing runs on a client system without written authorisation.
SECURITY = {
    "slug": "services/security-review/", "art": "security",
    "alt": "Isometric illustration of a magnifying glass checking a laptop beside a server, "
           "with padlock and email icons",
    "tier": "Security",
    "nav": "Security Review",
    "title": "AI-Assisted Security Review for Small Businesses",
    "description": "A fixed-scope security review for small businesses: AI-assisted scans and settings checks, "
                   "a plain-English fix list, and help closing the gaps that matter.",
    "lead": "We find the gaps attackers try first, explain them in plain English and help you close them, with a "
            "senior engineer checking every finding.",
    "for": "Businesses without a security team, especially those facing a cyber insurance application, a customer "
           "security questionnaire or a supplier certification.",
    "question": ("How can a small business check its security now that AI is finding software flaws faster?",
                 "Start with the gaps attackers try first: internet-facing systems that are behind on patches, "
                 "email accounts without multi-factor sign-in, admin accounts, untested backups and files shared "
                 "too widely. A security review checks those against a recognised baseline and gives you a short, "
                 "ordered fix list."),
    "checks": [
        ("Internet-facing systems", "Firewalls, VPN and remote access, websites and exposed services, checked for "
         "known exploited flaws and out-of-date software."),
        ("Email and sign-in", "Multi-factor sign-in, admin accounts, password reuse risk, and the SPF, DKIM and "
         "DMARC records that stop others sending email as you."),
        ("Microsoft 365 or Google Workspace", "Your settings compared with published secure baselines, read-only."),
        ("Devices, patches and backups", "Patch status from the tools you already use, and whether backups are "
         "kept apart from your network and have actually been restored."),
        ("AI tools and agents", "Which AI tools your team uses, what data goes into them, and what files and "
         "inboxes an AI assistant or agent can reach."),
    ],
    "get": [
        "A review of your internet-facing systems, email and cloud settings, under a written authorisation you sign",
        "A check of the AI tools your team already uses: what data goes into them and who can see what",
        "A plain-English fix list in priority order, mapped to recognised baselines for small organisations",
        "Help patching and hardening the top items, alongside your IT person or provider",
        "Dated records of what was checked and fixed, for your insurer or a customer questionnaire",
    ],
    "how": [
        ("Agree scope in writing", "We agree which systems we may check and how. Nothing runs until you've signed "
         "a written authorisation."),
        ("Review", "AI tools scan and compare your settings with security baselines. A senior engineer checks every "
         "finding and removes the false alarms."),
        ("Fix", "We work through the top items with your team or IT provider and record each change."),
        ("Keep watch", "Optional: a monthly check for new flaws in the software you run, with a short report."),
    ],
    "priced": "A fixed fee for the review, agreed before work starts. Fixes are quoted from the findings; "
              "monthly monitoring is optional.",
    "faq": [
        ("Why does AI change our security risk?", "AI makes it faster and cheaper to find and exploit known software "
         "flaws, and to write convincing phishing emails. Most small-business breaches still start with the basics: "
         "an unpatched system, a reused password, an email account without multi-factor sign-in. We check those "
         "first."),
        ("Is this a penetration test?", "No. It's a review of the ways small businesses most often get breached. If "
         "your insurer, a customer or a certification asks for a formal penetration test, we'll say so and help "
         "you scope one."),
        ("Do you need access to our systems?", "Read-only access for the review, under a written authorisation that "
         "names what we may check. We don't keep copies of your business data, and every change is made with your "
         "team and recorded."),
        ("Can this help with our cyber insurance application?", "Yes. The fix list covers the controls insurers "
         "usually ask about, such as multi-factor sign-in, endpoint protection and tested backups, and you keep "
         "dated records of each. The insurer's decision is still theirs."),
        ("Is it safe to connect AI assistants to our email and files?", "It can be, once permissions are right. An "
         "AI assistant sees whatever the signed-in person can see, so files shared too widely become easy to "
         "find. We check sharing and permissions before you switch it on."),
        ("Will this make us unhackable?", "No one can honestly promise that. The review closes the gaps attackers "
         "try first and gives you a plan for the rest."),
    ],
    "ref": "security",
}

PLAYS = [
    {
        "slug": "for/distributors-manufacturers/",
        "question": ('How are distributors and manufacturers using AI agents for quotes and orders?',
                     'Mostly for the reading and re-keying. Agents read emailed RFQs and purchase orders, match items to the catalogue, draft the quote or enter the order in the ERP, and flag anything unusual. Inside sales and customer service approve each one before it goes out.'), "art": "build",
        "nav": "Distributors & Manufacturers",
        "title": "AI Quote & Order Automation for Distributors",
        "description": "AI agents that read incoming RFQs, purchase orders and supplier documents, draft quotes "
                       "and enter orders for your team to approve — built around your ERP.",
        "lead": "AI agents that turn emailed RFQs and purchase orders into draft quotes and entered orders, "
                "for your team to approve.",
        "body": [
            "Requests arrive as emails, PDFs and spreadsheets. Someone reads each one, looks up part numbers and "
            "pricing, re-keys it into the ERP, and chases what's missing. When volume spikes, quotes go out late "
            "and orders wait.",
            "We build agents that do the reading and the re-keying: they match items to your catalogue, draft the "
            "quote or the order, and flag anything unusual. Your inside sales and customer service teams approve "
            "the decisions that matter, such as what goes to a customer.",
            "Most engagements start with a discovery sprint on one workflow, usually quotes or order entry, using "
            "your real documents.",
        ],
        "tiers": [1, 2, 3],
        "uses": ["use-cases/quote-rfq-intake/", "use-cases/order-entry/", "use-cases/document-intake/"],
        "faq": [("A customer sent us a cyber security questionnaire. Can you help?", "Yes. Our Security Review "
                 "checks the controls these questionnaires and supplier certifications usually ask about, such as "
                 "multi-factor sign-in, patching and backups, fixes the gaps with your team, and leaves you dated "
                 "records to answer from."),
                ("Who can build an AI quote and order intake agent for a manufacturer in Canada?", "VisionzLab does. "
                 "We're based in Ontario and work with manufacturers and distributors across Canada and the US. We "
                 "build agents that read emailed RFQs and purchase orders, then draft the quote or the order for "
                 "your team to check."),
                ("Will it work with our ERP?", "That's one of the first things we check. The discovery sprint looks "
                 "at how orders get into your ERP today, before you commit to a build.")],
        "demo": "order-entry",
        "ref": "play-industrial",
    },
    {
        "slug": "for/machine-shops/",
        "question": ("How can a machine shop use AI to quote jobs faster from drawings and 3D models?",
                     "An AI quoting assistant reads the RFQ email, drawings, sketches and STEP files, lists what the "
                     "buyer left out, and drafts a cost from the shop's own rates, machines and past jobs. The "
                     "estimator checks it, sets the price and sends the quote."),
        "art": "lab",
        "nav": "Machine Shops & Fabricators",
        "title": "AI Quoting for Machine Shops and Fabricators",
        "description": "AI that reads RFQs, drawings, sketches and 3D models, asks the buyer what's missing and "
                       "drafts the quote for your estimator to approve.",
        "lead": "An AI first pass on every RFQ: it reads the drawings and models, lists the missing details and "
                "drafts the quote, and your estimator approves it.",
        "body": [
            "In most job shops, one or two busy people quote everything. Each RFQ arrives as an email with a "
            "PDF print, a STEP file, or sometimes a phone photo of a sketch. Someone works out the material, "
            "stock size, setups and outside processes, writes back for the missing tolerance or quantity, and "
            "prices it. Most of those quotes don't win, and buyers compare every reply with an instant-quote "
            "website.",
            "We build quoting assistants that do the first pass. They read the request and its files, measure "
            "the model, list the questions the buyer still needs to answer, and draft a cost from your own rates, "
            "machines and past jobs. Your estimator reviews it, sets the price and the date, and sends it.",
            "If an off-the-shelf quoting tool already fits your parts, we'll tell you, and help you set it up. "
            "Most engagements start with a discovery sprint on twenty of your recent, non-controlled RFQs, "
            "measured against what you actually quoted.",
        ],
        "guide": "guides/ai-quoting-for-machine-shops/",
        "tiers": [1, 2, 3],
        "uses": ["use-cases/quote-rfq-intake/", "use-cases/document-intake/", "use-cases/inbox-triage/"],
        "faq": [
            ("We already use a quoting tool. Do we need you?",
             "Maybe not. If your tool handles your parts and your team trusts its numbers, keep it. We help where "
             "requests are messy (sketches, PDFs with no model), where you want the draft calibrated on your own "
             "past jobs, or where quoting has to fit your inbox, your ERP and your quote template."),
            ("Can we keep customer drawings in Canada?",
             "Yes. We can host in Canada, delete files on a schedule you set, and keep your drawings out of model "
             "training. Drawings under the Controlled Goods Program or ITAR stay out of the system entirely."),
            ("Does it set our prices?",
             "No. It drafts a cost from the rates and rules you give it and shows its working. Your estimator "
             "sets the price, the delivery date and whether to quote at all."),
        ],
        "demo": "quote-rfq-intake",
        "ref": "play-machine-shops",
    },
    {
        "slug": "for/insurance-brokers/",
        "question": ('How can an insurance brokerage use AI agents without losing the personal touch?',
                     'Give the agents the paperwork, not the relationships: reading submissions and certificates, tracking renewal dates, preparing follow-ups and sorting the inbox. Brokers review and send every client message.'), "art": "employee",
        "nav": "Insurance Brokers",
        "title": "AI Automation for P&C Insurance Brokers",
        "description": "AI agents for commercial and property & casualty brokerages and MGAs: submission intake, "
                       "certificates, renewals and claims intake, with brokers in control.",
        "lead": "AI agents that take submission, certificate and renewal paperwork off your brokers' desks.",
        "body": [
            "A commercial submission means pulling details out of emails, applications and loss runs and re-keying "
            "them for every market. Certificate requests and renewal prep repeat the same work all year.",
            "We build agents that extract and organise that information, prepare market-ready submission packages "
            "and renewal files, draft certificates for review, and sort incoming claims notices so the right person "
            "sees them first.",
            "Your licensed brokers stay in charge of advice, placement and every coverage decision. Agents prepare "
            "the paperwork; they never bind coverage or give advice. We work with commercial and P&C lines.",
        ],
        "faq": [("Can you help clients who struggle with cyber insurance applications?", "We work with the "
                 "business directly: our Security Review checks the controls insurers usually ask about and helps "
                 "close the gaps, with dated records of what changed. The application and the coverage advice "
                 "stay with the broker.")],
        "tiers": [1, 2, 3],
        "uses": ["use-cases/document-intake/", "use-cases/renewals-follow-up/", "use-cases/inbox-triage/"],
        "demo": "ins-coi-requests",
        "ref": "play-insurance",
    },
    {
        "slug": "for/accountants-bookkeepers/",
        "question": ('What can AI automate for a small accounting or bookkeeping firm?',
                     'The routine, rules-based work: reading receipts, invoices and statements, entering and matching the data, preparing monthly reports with draft commentary, and sorting client email. Your accountants review the output and keep the client relationships.'), "art": "employee",
        "nav": "Accountants & Bookkeepers",
        "title": "AI Bookkeeping Automation for Accounting Firms",
        "description": "An AI employee that handles routine bookkeeping tasks for accounting and bookkeeping "
                       "practices — or training so your team can build it themselves.",
        "lead": "An AI employee for the routine bookkeeping work — so your team spends its time on clients.",
        "body": [
            "Categorising transactions, chasing missing receipts, reconciling, preparing month-end packages: "
            "rules-based work that eats hours every week.",
            "We can teach your team to automate it, set it up with you, or build and maintain an AI employee "
            "that does it for a monthly fee. Your accountants stay in charge of every judgment and every sign-off.",
            "Client financial data is handled under clear privacy and security terms in every engagement.",
        ],
        "tiers": [0, 1, 3],
        "uses": ["use-cases/acct-year-end-chase/", "use-cases/document-intake/", "use-cases/financial-reporting/",
                 "use-cases/inbox-triage/"],
        "faq": [("Can you check our firm's security too?", "Yes. Accounting firms hold exactly the data attackers "
                 "want. Our Security Review checks email and sign-in, cloud settings, client portals and backups, "
                 "and gives you a plain-English fix list. In the US it also helps you prepare the written "
                 "information security plan tax preparers are expected to keep.")],
        "demo": "acct-year-end-chase",
        "ref": "play-c",
    },
    {
        "slug": "for/real-estate-brokerages/",
        "question": ("What office work can AI take off a real estate brokerage's staff?",
                     "The first pass on paperwork: checking deal packages against your checklist, reading condition "
                     "dates into one calendar, drafting listing entries and sorting agent requests. Your staff and "
                     "broker of record confirm, submit and sign off."),
        "art": "employee",
        "nav": "Real Estate Brokerages",
        "title": "AI for Real Estate Brokerage Offices",
        "h1": "Still sending deal packages back to agents?",
        "accent": "back to agents?",
        "description": "Incomplete deal packages, condition dates, listing paperwork: see how AI does the first pass "
                       "for a brokerage office, and your people sign off.",
        "lead": "We take the checking, chasing and re-keying off your office, so agents get faster answers and your "
                "broker of record reviews complete files.",
        "demo": "re-deal-check",
        "checklist": {
            "title": "Deal package check",
            "client": "Sample deal · residential purchase · 3 of 6 ready",
            "cols": ("On your checklist", "In the package"),
            "rows": [("Purchase agreement", "Ready", "ok"), ("Buyer representation form", "Ready", "ok"),
                     ("Deposit receipt", "Ready", "ok"), ("Financing waiver", "Not due yet", "info"),
                     ("Amendment", "Initials missing", "check"), ("Client ID record", "Missing", "check")],
            "flag": "The closing date differs between the agreement and the amendment. Ask the agent which is right.",
        },
        "example": {
            "title": "One long PDF in. A checked deal file out.",
            "accent": "checked deal file out.",
            "in": ("What the agent sends", "Subject: new deal!!\n\nHi, firm deal attached.\nEverything is in the one "
                   "PDF.\nThe amendment is at the back.\n\n- deal docs FINAL.pdf"),
            "rules": ("What your office already has", ["Your deal checklist", "Your required forms and fields",
                      "Your file names and folders"]),
            "out": ("What your team gets to check", [("Agreement", "Split and named", "ok"),
                    ("Deposit receipt", "Split and named", "ok"), ("Amendment", "Initials missing", "check"),
                    ("Client ID record", "Not in the package", "check")],
                    "A note to the agent is drafted with the two open items. Your staff read it, change it and send it."),
        },
        "problems": [
            ("re-deal-check", "Deal packages come back two or three times",
             "Every package is checked against your list the first time, with the missing-items note drafted."),
            ("re-status-watch", "Condition dates live in people's heads",
             "Dates are read from offers, waivers and amendments into one calendar, with reminders drafted."),
            ("re-listing-draft", "Listing paperwork gets typed twice",
             "The listing entry is drafted from the signed paperwork and the gaps are listed. The agent submits it."),
            ("re-agent-request-desk", "Agent requests arrive from everywhere",
             "Forms, emails and texts land in one log, go to the right person and get a drafted reply."),
            ("re-design-request", "Marketing requests arrive half complete",
             "Missing details are asked for up front, and the first draft follows your templates and brand rules."),
            ("re-commission-statement", "Commission statements wait for month-end",
             "Statements and co-op invoices are drafted when a deal closes. Accounting settles what doesn't match."),
        ],
        "people": ["The broker of record's review and sign-off", "Interpreting the agreement and advising clients",
                   "Submitting to the board, with their own account", "Trust money: the system never touches it"],
        "faq": [("Our franchise or back-office system already does some of this. Do we need you?", "Maybe not. If a tool "
                 "you already pay for does the job, keep it. We look at what still gets done by hand around it, and "
                 "tell you on the discovery call if there isn't enough left to be worth a build."),
                ("Does it submit listings or deals on its own?", "No. It prepares drafts and lists what's missing. Your "
                 "agents and staff submit with their own accounts, and the broker of record signs off."),
                ("Where do our clients' documents go?", "Only to accounts and AI services you approve before we start, "
                 "and they're never used to train an AI model. Where you need it, data is processed in Canada.")],
        "ref": "play-real-estate",
    },
    {
        "slug": "for/small-business/",
        "question": ('Where should a small business start with AI?',
                     'With one repetitive workflow that takes hours every week, such as answering the same emails or re-keying documents. Try it with tools you already pay for, keep a person approving the output, and measure the hours saved before doing more.'), "art": "teach",
        "nav": "Small Business",
        "title": "AI for Small Business",
        "description": "Practical AI for owner-run businesses: learn to build your own agents, get one set up "
                       "with you, or have us build and run one.",
        "lead": "Practical AI for owner-run businesses — start small, keep control, grow from there.",
        "body": [
            "You don't need an AI strategy deck. You need the repetitive work off your team's plate.",
            "Most small businesses start by learning to set up a few agents themselves. When something "
            "needs more than off-the-shelf tools, we build it. If you'd rather not look after it, we run it for you.",
        ],
        "tiers": [0, 1, 3],
        "demo": "inbox-triage",
        "ref": "play-a",
    },
    {
        "slug": "for/mortgage-brokers/",
        "question": ('How can mortgage brokers use AI to track renewals and document requests?',
                     'An agent tracks renewal and maturity dates, organises document requests and prepares follow-ups for your team to review, so clients hear from you at the right time and nothing is sent without your approval.'), "art": "setup",
        "nav": "Mortgage Brokers",
        "title": "AI Automation for Mortgage Brokers and Agents",
        "description": "AI tools for mortgage brokerages and agents: renewal tracking and outreach, document "
                       "collection, lead follow-up and AI search visibility, in several languages.",
        "lead": "Track renewals, organise document requests and prepare follow-ups for your team to review.",
        "body": [
            "Renewals are the business you already earned, and they are easy to lose when maturity dates live in "
            "a spreadsheet. Document collection and lead follow-up take the rest of the week.",
            "We set up tools that track the maturity dates in your records and prompt timely outreach, send clients a clear "
            "checklist of what to gather, follow up with new enquiries, and help your website show up when "
            "people ask AI assistants for a broker. Client messages can be prepared in the languages your clients speak.",
            "You stay in charge of every recommendation and every application. The tools organise and remind; "
            "they don't quote rates or give mortgage advice.",
        ],
        "tiers": [0, 1, 3],
        "uses": ["use-cases/renewals-follow-up/", "use-cases/document-intake/", "use-cases/inbox-triage/"],
        "demo": "mtg-doc-checklist",
        "ref": "play-mortgage",
    },
    {
        "slug": "instead-of-hiring/",
        "question": ('Should we hire an operations assistant or set up an AI agent instead?',
                     'Split the role first. Reading, re-keying and chasing are often agent work; relationships, judgement and exceptions need a person. If most of the hours sit in the first group, test an agent with a person approving its work before you hire.'), "art": "team",
        "nav": "Before You Hire",
        "title": "Hiring for Order Entry, AR or an Engineer? Try This",
        "description": "Hiring for order entry, AR, data entry or an engineer? See which parts of the role an AI "
                       "agent can take on, and which really need a person, before you hire.",
        "lead": "Before you fill an operations or engineering role, find out which parts AI can take on, and "
                "which really need a person.",
        "body": [
            "Hiring takes months, and every new role starts with ramp-up. Before you post the job, or while you "
            "interview, it's worth knowing which parts of it need a person.",
            "Send us the job description. We'll tell you plainly which parts we can take on, how long it would "
            "take, and what it would cost — and which parts really do need a permanent hire.",
        ],
        "moments": [
            ("You've posted an order-entry, AR or data-entry role", [
                "Much of the job is the same steps every day: reading purchase orders, invoices and remittances, "
                "keying them into the ERP or accounting system, matching payments and chasing what's missing. "
                "Underwriting-assistant and inside-sales roles have their own version: submissions to assemble, "
                "quotes to prepare, follow-ups to send.",
                "An AI agent can take that repetitive part. It reads the documents, enters the data and flags "
                "anything unusual. Your team, or the person you hire, checks its work and spends the day on "
                "customers, exceptions and the calls that need a person.",
            ]),
            ("You're hiring a software or AI engineer", [
                "Much of what a new software or AI hire is asked to build — integrations, internal tools, "
                "automations, AI agents — we can deliver as a defined project or as ongoing capacity, without "
                "the hiring cycle or the ramp-up.",
            ]),
        ],
        "tiers": [2, 3, 4],
        "uses": ["use-cases/order-entry/", "use-cases/document-intake/", "use-cases/quote-rfq-intake/"],
        "ref": "play-b",
    },
]

USE_CASES = [
    {
        "slug": "use-cases/quote-rfq-intake/",
        "guide": "guides/human-approval-for-ai-agents/",
        "question": ('Can AI read RFQs and supplier quotes and draft the quote for our sales team?',
                     'Yes. An intake agent reads requests from email, PDFs and spreadsheets, matches the items to your catalogue, applies your pricing rules and drafts the quote. A salesperson reviews and sends it.'),
        "nav": "Quote & RFQ Intake",
        "title": "AI Quote and RFQ Intake Agent",
        "description": "An AI agent that reads incoming requests for quote, matches items to your catalogue and "
                       "pricing, and drafts the quote for your team to approve.",
        "lead": "An AI agent that reads incoming RFQs, matches items to your catalogue and drafts quotes for your team to review.",
        "for": "Distributors, manufacturers and brokers whose inside sales team re-keys requests from email, PDF and spreadsheets.",
        "does": [
            "Reads requests from email, PDFs, spreadsheets and web forms",
            "Matches items to your catalogue, including customer part numbers and substitutes",
            "Applies your pricing rules and flags anything outside them",
            "Drafts the quote in your system and lists what is missing or unclear",
        ],
        "people": "Your team checks and approves every quote before it is sent. The agent prepares; it never "
                  "commits to a price or a delivery date on its own.",
        "role": "Quoting and inside sales work",
        "posting": ("an inside sales associate or quoting coordinator", [
            "Prepare accurate quotations from customer requests, drawings and specifications",
            "Look up part numbers, prices and stock across the ERP and supplier lists",
            "Keep customer and quote records up to date in the ERP and CRM",
            "Follow up on open quotes",
        ]),
        "sample": {
            "in": ("RFQ from Lakeshore Mechanical", "Email · 3 lines",
                   "From: buyer@lakeshore-sample.example\nPlease quote:\n40 x 3/4 in ball valve, brass\n"
                   "120 ft 1 in type L copper\n6 x pressure gauge 0-100\nNeed by Friday."),
            "head": ["Requested", "Catalogue match", "Qty", "Sample price", "Status"],
            "rows": [["3/4 in ball valve, brass", "BV-075-BR", "40", "$18.40", "ok"],
                     ["1 in type L copper", "CP-100-L", "120 ft", "$9.10/ft", "ok"],
                     ["Pressure gauge 0-100", "Two possible: PG-100-25, PG-100-40", "6", "—", "check"]],
            "flags": ["Gauge face size is missing, so the line can't be matched.",
                      "Friday delivery needs a person to confirm stock."],
            "draft": "Hi, thanks for the request. Could you confirm the gauge face size, 2.5 in or 4 in? "
                     "The other two lines are ready to quote.",
        },
        "tiers": [2, 3],
        "faq": [
            ("Does it work with our ERP?", "Yes, where the ERP has an API, an import or a usable screen workflow. "
             "We confirm this in the discovery session."),
            ("What about unusual requests?", "It flags them for a person instead of guessing. You set the limits."),
            ("How do we know it's working?", "We measure quote turnaround and accuracy on your real requests "
             "during the discovery sprint, before you commit to a build."),
        ],
    },
    {
        "slug": "use-cases/order-entry/",
        "guide": "guides/human-approval-for-ai-agents/",
        "question": ('How can a distributor stop retyping customer orders from email into the ERP?',
                     "An order-entry agent reads each emailed or PDF purchase order, enters it in the ERP as a draft, checks it against the quote, price list and stock, and sends anything that doesn't match to a person. Your team approves instead of re-keying."),
        "nav": "Order Entry & Exceptions",
        "title": "AI Order Entry and Exceptions Agent",
        "description": "An AI agent that turns emailed and PDF purchase orders into entered orders, checks them "
                       "against price, stock and terms, and flags exceptions for your team.",
        "lead": "An AI agent that enters purchase orders from email and PDF, and flags the ones that need a person.",
        "for": "Customer service and order desk teams who re-key purchase orders and chase mismatches every day.",
        "does": [
            "Reads purchase orders from email, PDF and customer portals",
            "Enters them into your ERP or order system",
            "Checks price, quantity, stock and terms against what was quoted",
            "Routes exceptions to the right person with the reason attached",
        ],
        "people": "Your team handles every exception and approves anything outside the rules. Clean orders can be "
                  "held for approval or released automatically — your choice.",
        "role": "Order entry clerk work",
        "posting": ("an order entry clerk or customer service representative", [
            "Enter customer purchase orders into the ERP accurately and on time",
            "Check prices, quantities and terms against quotes and price lists",
            "Resolve order discrepancies with customers and the sales team",
            "Keep order status up to date for customers and colleagues",
        ]),
        "sample": {
            "in": ("PO 90077, Orchard Supply", "Email · 1 line",
                   "Please ship 25 units FX-310 at $36.50.\nSame terms as usual."),
            "head": ["Check", "On the PO", "Your records", "Status"],
            "rows": [["Price", "$36.50", "$38.90 on the current list", "bad"],
                     ["Terms", "\"As usual\"", "Net 45", "check"],
                     ["Credit", "Within limit", "Within limit", "ok"]],
            "flags": ["Price is $2.40 below the current list.", "Order is held until a person decides."],
            "draft": "Reason held: price mismatch on FX-310.",
        },
        "tiers": [2, 3],
        "faq": [
            ("Can it release orders automatically?", "Only if you want it to, and only within limits you set. "
             "Many teams start with every order held for a quick approval."),
            ("What counts as an exception?", "Whatever you decide: price differences, unknown items, credit holds, "
             "short stock or unusual terms."),
            ("Who maintains it?", "Your team, after hand-over, or us on a scheduled maintenance plan."),
        ],
    },
    {
        "slug": "use-cases/document-intake/",
        "question": ('Can AI pull data out of invoices, forms and PDFs and enter it into our system?',
                     'Yes. A document-intake agent reads PDFs, scans, emails and spreadsheets, extracts the fields your system needs, checks them against rules you set and writes them in. Anything missing or mismatched goes to a person to resolve.'),
        "nav": "Document Intake",
        "title": "AI Document Intake and Data Extraction Agent",
        "description": "An AI agent that reads invoices, applications, shipping documents and forms, extracts the "
                       "data your systems need, and checks it before anyone re-keys it.",
        "lead": "An AI agent that reads the documents your team re-keys, and puts the data where it belongs.",
        "for": "Any team that copies information out of invoices, applications, forms or shipping documents by hand.",
        "does": [
            "Reads PDFs, scans, emails and spreadsheets",
            "Extracts the fields your systems need and checks them against rules you set",
            "Files the document and writes the data to your system",
            "Lists what is missing or doesn't match, for a person to resolve",
        ],
        "people": "Your team reviews anything the agent isn't sure about, and owns every decision made on the data.",
        "role": "Data entry work",
        "posting": ("a data entry clerk or accounts payable clerk", [
            "Enter invoices, forms and shipping documents into the system accurately",
            "Match documents to purchase orders and existing records",
            "Scan, file and maintain digital records",
            "Flag missing or incorrect information and follow up on it",
        ]),
        "sample": {
            "in": ("Invoice INV-3381", "Scan · 1 page",
                   "INVOICE INV-3381\nVendor: Prairie Packaging Ltd\nDate: 2026-10-14\nTotal: $1,284.50\nPO ref: (smudged)"),
            "head": ["Field", "Value", "Found", "Status"],
            "rows": [["Invoice number", "INV-3381", "Top of page", "ok"],
                     ["Vendor", "Prairie Packaging Ltd", "Header", "ok"],
                     ["Date", "2026-10-14", "Header", "ok"],
                     ["Total", "$1,284.50", "Totals box", "ok"],
                     ["PO reference", "Left blank", "Smudged on the scan", "check"]],
            "flags": ["PO reference left blank instead of guessed."],
            "draft": "The other four fields are ready to accept.",
        },
        "tiers": [1, 2, 3],
        "faq": [
            ("Which documents can it handle?", "Most business documents with a recognisable structure: invoices, "
             "purchase orders, applications, bills of lading, statements and forms."),
            ("What if a scan is poor?", "It flags low-confidence fields for a person instead of guessing."),
            ("Where does our data go?", "It runs on accounts and storage you control, under clear privacy and "
             "security terms in every engagement."),
        ],
    },
    {
        "slug": "use-cases/inbox-triage/",
        "guide": "guides/human-approval-for-ai-agents/",
        "question": ('Can AI sort a shared inbox and draft replies for my team?',
                     "Yes. An inbox agent reads incoming messages, sorts them by type and urgency, routes each one to the right person and drafts a reply from your templates and past answers. Urgent messages are flagged straight away, and your team reviews replies before they're sent."),
        "nav": "Inbox Triage",
        "title": "AI Shared Inbox Triage and Reply Drafting Agent",
        "description": "An AI agent that sorts a shared inbox, routes each message to the right person and drafts "
                       "replies for review, with routing rules agreed with your team.",
        "lead": "An AI agent that sorts incoming messages, routes them using agreed rules and drafts replies for review.",
        "for": "Teams working out of a shared inbox — sales, service, orders, claims or admin — where messages wait or get missed.",
        "does": [
            "Reads messages and supported attachments from the inboxes you connect",
            "Sorts by type and urgency, and routes to the right person or queue",
            "Drafts replies from your templates, policies and past answers",
            "Flags anything urgent or unusual straight away",
        ],
        "people": "Your team reads and sends every reply, or approves which simple ones can go automatically.",
        "tiers": [0, 1, 3],
        "faq": [
            ("Does it send replies on its own?", "Not unless you decide it should, for message types you choose."),
            ("Which email systems?", "Google Workspace and Microsoft 365, plus most help-desk tools."),
            ("Can we set it up ourselves?", "Often, yes. We can teach your team or set it up with you."),
        ],
    },
    {
        "slug": "use-cases/renewals-follow-up/",
        "guide": "guides/human-approval-for-ai-agents/",
        "question": ('How can AI help us stay on top of renewals and client follow-ups?',
                     'A renewals agent tracks renewal and maturity dates in your client records, prepares outreach at the right time with what the client needs to gather, and reminds your team when a lead goes quiet. Your team approves every message.'),
        "nav": "Renewals & Follow-up",
        "title": "AI Renewal Tracking and Client Follow-up Agent",
        "description": "An AI agent that tracks renewal and maturity dates, prepares timely outreach and follows "
                       "up with leads and clients, so no renewal or enquiry slips.",
        "lead": "An AI agent that tracks renewal dates in your records and prepares follow-ups for your team to approve.",
        "for": "Brokers, agents and service firms whose revenue depends on renewals and fast follow-up.",
        "does": [
            "Tracks renewal and maturity dates from your client records",
            "Prepares outreach at the right time, with what the client needs to gather",
            "Follows up with new enquiries and reminds your team when a lead goes quiet",
            "Prepares messages in the languages your clients speak",
        ],
        "people": "You decide who is contacted and what is said. The agent reminds and drafts; advice and "
                  "recommendations stay with you.",
        "tiers": [1, 3],
        "faq": [
            ("Does it contact clients directly?", "Only with messages you approve, through channels you choose, "
             "and in line with the consent rules that apply to you."),
            ("Does it work with our CRM?", "Yes, or with a spreadsheet if that's where your client list lives."),
            ("What does it cost to run?", "A setup fee, then a monthly fee if we maintain it. We agree both before we start."),
        ],
    },
    {
        "slug": "use-cases/market-intelligence/",
        "question": ('Can an AI agent monitor our competitors and send us a weekly market brief?',
                     'Yes. It tracks competitor websites, pricing pages, releases, job postings and news, plus the publications you point it at, and delivers a weekly brief on what changed and why it may matter, with a source linked for every point.'),
        "nav": "Market Intelligence",
        "title": "AI Market Intelligence Agent",
        "description": "An AI agent that tracks competitors, pricing, news and market signals and delivers a "
                       "weekly brief your leadership team can act on.",
        "lead": "An AI agent that watches your market and competitors, and turns it into a brief your team reads every week.",
        "for": "Leadership, strategy and product teams that need to know what competitors and the market are doing.",
        "does": [
            "Tracks competitor websites, pricing pages, product releases, job postings and news",
            "Reads public filings, industry publications and reports you point it at",
            "Flags what changed, why it may matter, and what to watch next",
            "Delivers a weekly brief, with sources linked for every point",
        ],
        "people": "Your team decides what it means and what to do about it. The agent gathers, summarises "
                  "and cites; it doesn't set strategy.",
        "tiers": [1, 2, 3],
        "faq": [
            ("Which sources can it use?", "Public sources plus any subscriptions and internal documents you "
             "give it access to. Every point in a brief links back to its source."),
            ("How is this different from a news alert?", "It reads, compares and summarises across sources, "
             "and tells you what changed since last week instead of sending every mention."),
            ("Can we start small?", "Yes. Most teams start with a handful of competitors and one weekly brief."),
        ],
    },
    {
        "slug": "use-cases/prospect-research/",
        "question": ('Can AI research target accounts and prepare account plans for our sales team?',
                     'Yes. A research agent profiles each target account from public sources, finds recent events worth a conversation, maps the roles that matter and drafts an account plan with first-call questions for your team to edit.'),
        "nav": "Prospect Research",
        "title": "AI Prospect Research and Account Planning Agent",
        "description": "An AI agent that researches target accounts, maps buying teams and drafts account plans, "
                       "so your business development team spends its time selling.",
        "lead": "An AI agent that researches target accounts and drafts account plans, so your team spends its time selling.",
        "for": "Business development and sales teams who lose hours to research before every conversation.",
        "does": [
            "Builds a profile of each target account from public sources",
            "Finds recent events worth starting a conversation about",
            "Maps likely decision-makers and the roles that matter",
            "Drafts an account plan and first-call questions for your team to edit",
        ],
        "people": "Your team chooses the accounts, checks the research and owns every conversation. "
                  "The agent prepares; it never contacts anyone on its own.",
        "tiers": [1, 2, 3],
        "faq": [
            ("Does it send emails or messages?", "No. It researches and drafts. Your team reviews, decides and sends."),
            ("Does it work with our CRM?", "Yes. It can read from and write research back to the CRM you use."),
            ("How accurate is it?", "Every fact links to its source, so your team can check before using it."),
        ],
    },
    {
        "slug": "use-cases/planning-okrs/",
        "question": ('Can AI help us set OKRs and track progress without buying new software?',
                     'Yes. An assistant helps turn goals into objectives, key results and owners, collects progress from the tools your team already uses, flags what is behind or blocked before the review, and drafts the monthly update for leadership.'),
        "nav": "Planning & OKRs",
        "title": "AI Planning and OKR Assistant",
        "description": "An AI assistant that turns leadership goals into tracked objectives and key results, "
                       "collects progress from your tools, and writes the monthly update.",
        "lead": "An AI assistant that turns your goals into tracked objectives, and keeps everyone current on progress.",
        "for": "Leadership teams who set goals well and then lose track of them between planning sessions.",
        "does": [
            "Helps turn goals into clear objectives, key results and owners",
            "Collects progress from the tools your team already uses",
            "Flags what is behind, blocked or at risk, before the review meeting",
            "Drafts the monthly progress update for leadership to review",
        ],
        "people": "Leadership sets the goals and makes the calls. The assistant keeps the plan current and "
                  "the reporting done.",
        "tiers": [0, 1, 2],
        "faq": [
            ("Do we need OKR software?", "No. It can work from spreadsheets, documents and project tools you already have."),
            ("Can you facilitate the planning session?", "We help your team set it up so the assistant has a "
             "clear plan to track. Your leadership team owns the goals."),
            ("Who sees the data?", "Only the people you choose. It runs on your accounts and permissions."),
        ],
    },
    {
        "slug": "use-cases/financial-reporting/",
        "question": ('Can AI prepare our monthly management reports and variance commentary?',
                     'Yes. A reporting agent pulls figures from your accounting and business systems, prepares the monthly reports and drafts the variance commentary: what moved, by how much and the likely drivers. Your finance team reviews and signs off.'),
        "nav": "Financial Reporting",
        "title": "AI Financial Reporting Agent",
        "description": "An AI agent that pulls numbers from your accounting and business systems, prepares "
                       "monthly reports and drafts variance commentary for review.",
        "lead": "An AI agent that prepares your monthly reporting and drafts the commentary, for your finance team to review.",
        "for": "Owners and finance teams who spend days every month assembling the same reports.",
        "does": [
            "Pulls figures from your accounting and business systems",
            "Prepares monthly management reports and dashboards",
            "Drafts variance commentary: what moved, by how much, and the likely drivers",
            "Prepares the inputs for forecasts and budget reviews",
        ],
        "people": "Your finance team reviews every report and owns every number and decision. The agent "
                  "prepares; it does not give financial advice or sign off.",
        "tiers": [1, 2, 3],
        "faq": [
            ("Which systems does it work with?", "Common accounting and spreadsheet tools, plus other business "
             "systems with an export or an API. We confirm this in the discovery session."),
            ("Is our financial data safe?", "It runs on your accounts with the permissions you set, under clear "
             "privacy and security terms in every engagement."),
            ("Does it replace our accountant?", "No. It takes the assembly work off your team so they can focus "
             "on judgment and advice."),
        ],
    },
]

# Library cases promoted to a hand-written landing page at the same URL (first one 2026-12-08, roadmap item 2), so a
# case never competes with its own landing page. Not in USE_CASES: these stay out of the footer and featured lists.
LANDINGS = [
    {
        "slug": "use-cases/acct-year-end-chase/",
        "question": ("How can an accounting firm chase clients for missing year-end documents with AI?",
                     "An agent compares what each client has sent this year with last year's file, lists what's still "
                     "missing and drafts a reminder that names those items. A staff member reads, edits and sends "
                     "every reminder, and tax questions go to the accountant."),
        "proof": "proof/year-end-document-check/",
        "nav": "Year-End Document Chase",
        "title": "AI Document Chasing for Accounting Firms",
        "description": "See which year-end documents each client still owes you. An AI agent builds the checklist from "
                       "last year's file and drafts reminders your staff send.",
        "lead": "See what each client still owes you for year end, with a reminder drafted for your staff to read "
                "and send.",
        "eyebrow": "For accounting and bookkeeping firms",
        "checklist": {
            "title": "Missing-documents checklist",
            "client": "Sample client · personal return · 3 of 6 received",
            "rows": [("T4 slip", "Received", "ok"), ("T5 slip", "Received", "ok"),
                     ("RRSP receipt, March to December", "Received", "ok"),
                     ("RRSP receipt, first 60 days", "Not issued yet", "info"),
                     ("Donation receipt", "Missing", "check"),
                     ("T5008 slip", "May not apply", "check")],
            "flag": "Last year had one investment sale. Ask whether there was one this year.",
        },
        "reminders": [
            ("First reminder", "Friendly",
             "Hi,\n\nThanks for the documents you've sent so far. Compared with last year, we're still waiting on:\n\n"
             "- your donation receipt\n- a T5008, only if you sold investments this year\n"
             "- your first-60-days RRSP receipt, when it arrives\n\nYou can upload them to the portal."),
            ("Second reminder", "Firmer",
             "Hi,\n\nA quick reminder: we still need your donation receipt and, if it applies, a T5008.\n\n"
             "Could you upload them this week so we can keep your return on schedule? If something doesn't apply, "
             "just tell us."),
        ],
        "staff": ["Read and edit each reminder, then send it or hold it",
                  "Decide who gets a phone call instead",
                  "Take a client off the list when the document is already in",
                  "Pass every tax question to the client's accountant"],
        "does": ["Reads your client list and last year's files",
                 "Compares them with what has arrived this year, item by item",
                 "Marks what's missing, what isn't issued yet and what may not apply",
                 "Drafts a first and a second reminder in your firm's wording",
                 "Puts each reminder on a calendar that works back from your target date"],
        "faq": [
            ("Does it email our clients on its own?",
             "No. Each reminder is a draft in a staff member's task list. Someone at your firm reads it and sends it."),
            ("What if a client's situation changed since last year?",
             "Last year's file is the starting point, so something new this year won't be on the list. When a client "
             "mentions a change, such as a property sale, the agent flags it and the accountant decides what to ask for."),
            ("Will it work with our practice management software?",
             "Usually, if it can export your client list or has an API or an import. We check your own setup on the "
             "discovery call."),
            ("Does it work for US firms?",
             "Yes. The example uses Canadian slips. The checklist comes from your own files, so a US firm would see "
             "W-2s and 1099s instead."),
            ("Who can see our clients' documents?",
             "The agent gets only the accounts and permissions you give it. We agree what data is used, and who can "
             "see it, before any work starts."),
        ],
    },
]

FAQ_SPRINT = [
    ("What does an AI discovery sprint include, and what should it deliver?",
     "One workflow, tested on your own documents over two to four weeks. It should deliver a working prototype, "
     "a success measure checked on real examples, a costed build plan including what your team needs to run it, "
     "and a go/no-go recommendation with the reasons."),
    ("What does the sprint cost?", "It's a fixed fee agreed before we start, based on the size of the workflow."),
    ("What if the answer is no-go?", "Then you've spent a few weeks, not a budget, finding out — and you keep the findings."),
    ("Is there a free option?", "Yes. The first call is free, and so is the memo afterwards: up to one page "
     "on the workflow we'd start with, and why. Solution design, the prototype, costing and the build plan are part "
     "of the paid Discovery Sprint."),
]

# The 4S check. Mirrors foundation/VISIONZLAB_4S_MATURITY_2026-10-14.md in the asal repo: change a stage or a
# question there and here in the same week. Each stage has two yes/no checks; the first "no" is the stage.
MATURITY_SLUG = "ai-maturity/"
STAGES = [
    {
        "code": "S1", "name": "Strategy", "question": "Why AI, and where first?",
        "here": "People use AI tools on their own, but nobody has picked one piece of work for AI to take on, "
                "or nobody owns it. There's no number for what better would look like.",
        "next": "Choose one workflow, one owner and one number. A free discovery session does that with you; "
                "a discovery sprint then tests it on your own documents.",
        "link": "discovery-sprint/",
        "checks": ["There's one piece of work we'd most like AI to take on, and one person who owns it.",
                   "We know how we'd measure success: hours saved, fewer errors or faster turnaround."],
    },
    {
        "code": "S2", "name": "Solution", "question": "Does it work on our work?",
        "here": "You've chosen the work and maybe tried a tool, a trial or an automation. It hasn't been tested on "
                "your real documents, or nobody compared the result with how the work is done today.",
        "next": "Test it on your real work and measure it against today. That's what the discovery sprint is for: "
                "a working prototype, measured results and a clear go/no-go.",
        "link": "discovery-sprint/",
        "checks": ["We've tried an AI tool or automation on that work, using our real documents, not a demo.",
                   "We've compared the result with how the work is done today."],
    },
    {
        "code": "S3", "name": "Scale", "question": "Is it part of the day?",
        "here": "It works and you've measured it, but it's still a side experiment: one keen person uses it, or "
                "someone copies the results into your systems by hand.",
        "next": "Connect it to the system where the work ends up, and roll it out to the people who do the work.",
        "link": "services/ai-development/",
        "checks": ["The people who do that work use it as part of their normal week.",
                   "The result goes straight into the system where the work ends up, without anyone copying it across."],
    },
    {
        "code": "S4", "name": "Sustain", "question": "Will it keep working?",
        "here": "It's in daily use and connected. What's missing is an owner: someone who fixes and updates it when "
                "things change, checks what it produces, and keeps clear rules on what it may do alone.",
        "next": "Give it an owner and a schedule: regular checks, fixes and updates, with people approving what matters. "
                "If the owner is on your team, they learn by doing: watch us build one, build the next with us, run the "
                "one after that.",
        "link": "services/ai-employee/",
        "checks": ["Someone is responsible for fixing it, updating it and checking what it produces.",
                   "It's written down what it may do on its own, what needs a person's approval, and what "
                   "information it may use."],
    },
]
PAST_S4 = {
    "code": "done", "name": "Past stage four",
    "here": "That workflow is in good shape: chosen, measured, part of the day, and looked after.",
    "next": "The useful question now is which workflow comes next (it starts again at Strategy), or whether you "
            "need more building capacity than your team has.",
    "link": "services/ai-team/",
}
FAQ_MATURITY = [
    ("Is this an AI maturity assessment?", "It's a quick self-check, not an audit. Eight yes-or-no questions place "
     "one piece of work at one of four stages, so you know which step comes next."),
    ("Why one workflow and not the whole company?", "Because businesses are rarely at one stage everywhere. You can "
     "run invoicing smoothly with AI and still be deciding where to start on everything else. Start with the work "
     "that matters most."),
    ("What happens to my answers?", "We don't store them. Our analytics counts which stage people land on, without "
     "anything that identifies you. If you book a session, we'll go through the same questions together."),
    ("What if we're past stage four?", "Then that workflow is in good shape, and we'll say so. The useful question "
     "becomes which workflow is next."),
]

# Team pages. Positioning rule: these are the only pages that name a person. Never call Frank "CTO" here and
# never name his employer; the public record ends VisionzLab in 2023, so the copy stays timeless.
FRANK = {
    "slug": "team/frank-goortani/",
    "name": "Frank Goortani",
    "first": "Frank",
    "role": "Founder & Technical Principal",
    "email": EMAIL_FRANK,
    "photo": "frank",
    "description": "Frank Goortani founded VisionzLab and leads the technical side of every engagement. "
                   "Solution architect and technical lead at Uber, TD Bank and Canada Life.",
    "bio": ["Frank founded VisionzLab and leads the technical side of every engagement: what gets built, how "
            "it's built, and the agents themselves.",
            "He has spent more than twenty years designing and building software for startups and large "
            "enterprises, as a solution architect and technical lead at organisations including Uber, TD Bank, "
            "Canada Life and CAA. At Uber he led an award-winning AI initiative; at Canada Life he formed and "
            "scaled an in-house mobile team. He is TOGAF and PMP certified.",
            "Much of his work has been for security and privacy teams: data-request automation, enterprise "
            "sign-in built to OpenID and OAuth 2.0 guidelines, and handling of sensitive data to PCI standards. "
            "He leads VisionzLab's Security Review.",
            "On every project he makes sure the agents are safe to run: approval steps, audit trails and clear "
            "limits on what they may do."],
}
ASAL = {
    "slug": "team/asal-matin/",
    "name": "Asal Matin",
    "first": "Asal",
    "role": "VP Business Development",
    "email": EMAIL_SALES,
    "photo": "asal",
    "description": "Asal Matin is VP Business Development at VisionzLab, the first point of contact for new clients.",
    "bio": ["Asal leads business development at VisionzLab. She is the first person you'll speak to, and "
            "stays your point of contact from the first conversation through delivery and beyond.",
            "She works with owners and leadership teams to find where AI can take real work off their people — "
            "and is just as quick to say when it can't. Her job is to make sure every engagement starts at the "
            "right size, with a clear outcome both sides can measure."],
}
TEAM = [FRANK, ASAL]

# Experience page (tracker 3.3). VisionzLab has no client work of its own yet, so every card is the team's
# background from roles held at other companies, at the level of Frank's public record on goortani.com. The
# positioning rule still applies: no employer or client is named here (they're on the homepage ribbon and the
# team page), no internal system names, no metrics beyond the public record, nothing in legal or clinics.
EXPERIENCE_SLUG = "experience/"
EXPERIENCE = [
    {
        "tag": "AI decision engine · Global technology platform",
        "title": "An AI decision engine for privacy reviews",
        "work": "Privacy reviews across a global technology platform.",
        "built": "An AI decision engine that automates privacy reviews. Our founder created it and led the "
                 "cross-functional engineering team that built it.",
        "outcome": "Adopted company-wide, and recognised with several internal awards, including the company's "
                   "Engineering Excellence Award in 2024.",
    },
    {
        "tag": "Security and privacy engineering · Technology, insurance, finance",
        "title": "Security and privacy built into production systems",
        "work": "Security and privacy teams at a global technology platform, a major Canadian insurer, and the "
                "finance systems of a large Canadian membership organisation.",
        "built": "Our founder led the development of data-request (DSAR) automation for the platform's security and "
                 "privacy teams, built enterprise sign-in to OpenID and OAuth 2.0 security guidelines at the "
                 "insurer, and designed a tokenised portal for sensitive information to PCI standards.",
        "outcome": "Security and privacy treated as part of the build, not an afterthought. It's the background "
                   "behind our Security Review.",
    },
    {
        "tag": "AI automation · Four industries",
        "title": "AI automation for growing businesses",
        "work": "Startups and established businesses in manufacturing, accounting, e-commerce and hospitality, "
                "each with its own AI automation project.",
        "built": "As a generative AI lead, our founder worked on the architecture of those projects.",
        "outcome": "AI automation delivered for clients in all four industries: the same kind of work our "
                   "services are built around.",
    },
    {
        "tag": "Teams and delivery · Insurance and retail",
        "title": "Engineering teams that ship",
        "work": "A major Canadian insurer building its own mobile capability, and a national retailer's "
                "e-commerce website with a large, distributed development team.",
        "built": "At the insurer, our founder established and led an in-house mobile development and architecture "
                 "team, from technical interviews to coaching and DevOps automation. At the retailer, he steered "
                 "more than sixty onshore and offshore developers.",
        "outcome": "A shared component library that streamlined front-end development across the insurer's teams.",
    },
    {
        "tag": "Teaching · Colleges and corporate programs",
        "title": "Teaching technical teams",
        "work": "Organisations moving to the cloud, and students learning to build software.",
        "built": "Hands-on cloud migration courses for organisations, data warehousing courses, and college "
                 "courses in software, mobile, web and business intelligence, often with the curriculum written "
                 "from scratch.",
        "outcome": "Courses delivered online and in person across North America. It's why our AI Training is "
                   "hands-on and built around your own work.",
    },
]
TRUST = [
    ("People approve what matters", "Approval steps, audit trails and clear limits on what an agent may do are "
     "part of every build. The agent prepares; people decide."),
    ("Proof on your own work first", "The Discovery Sprint takes one workflow and two to four weeks, and ends with "
     "a working prototype, a costed build plan and a clear go/no-go — before you commit to anything bigger."),
    ("Built on your accounts", "What we build runs on your accounts and tools, with the permissions you set. "
     "You own your data and everything specific to your business, and you can keep using the system for good."),
    ("We use it ourselves", "We run AI assistants in our own day-to-day work, and our team approves the decisions "
     "that matter."),
]
FAQ_EXPERIENCE = [
    ("Is this VisionzLab's client work?", "No. It's our team's background, from roles held at other companies. "
     "VisionzLab's own case studies will be added here as engagements complete."),
    ("Do you have client references?", "Not yet, and we'd rather say so than borrow someone else's. The Discovery "
     "Sprint is how you test us: a working prototype on your own work, and a clear go/no-go, before a bigger "
     "commitment."),
    ("Who would build our project?", "Every build is led by our founder, and every engagement starts with our "
     "business development lead, who stays your point of contact."),
]

# Retired URLs. GitHub Pages has no server redirects, so each old path gets a noindex page that points search
# engines at the new canonical and forwards visitors. Kept out of the sitemap and llms.txt.
# asal/ is the short address on Asal's printed and lock-screen QR (https://visionzlab.com/asal?src=qr); the redirect keeps
# the query. Her card itself is imported by tools/import_asal_card.py, not generated here.
ASAL_CARD_SLUG = ASAL["slug"] + "card/"
REDIRECTS = {"team/asal-matinsadeghy/": ASAL["slug"], "asal/": ASAL_CARD_SLUG}

# --------------------------------------------------------------------------
# Resources: guides, free tools, privacy (added 2026-10-31)
# --------------------------------------------------------------------------

GUIDES_SLUG = "guides/"
TOOLS_SLUG = "free-tools/"
CALC_SLUG = "free-tools/hours-back-calculator/"
PRIVACY_SLUG = "privacy/"

# Security and privacy in the AI systems we build (added 2026-11-04). Source text, kept in step with this:
# foundation/visionzlab/SECURITY_AND_PRIVACY.md in the VisionzLab business repo. Wording rules: frameworks are
# "practices we follow", never certifications we hold; data is "never public", not "never touches the internet".
DATA_TRUST_SLUG = "security-and-privacy/"
DATA_TRUST = {
    "title": "How We Protect Your Data in AI Systems",
    "h1": "How we protect your data",
    "description": ("Approved AI models only, your data never used for training, nothing public, your team approves "
                    "what matters. How VisionzLab keeps client data safe."),
    "lead": ("When you let an AI system work on your documents, the first question is the right one: where does my "
             "data go, and who can see it? Here is our answer for every system we build."),
    "sections": [
        ("Only approved AI models",
         "We use AI models from an approved list, never whatever tool is handy. A model is approved only if it "
         "meets all of these:",
         [("Business-grade terms", "We use the enterprise or API service, not the consumer app. Under those terms "
           "the provider does not use your data to train its models."),
          ("Known retention", "We know how long the provider keeps a request, if at all, and we pick the shortest "
           "setting available."),
          ("Independent audits at the provider", "The provider's own infrastructure is independently audited, for "
           "example with SOC 2 Type II or ISO 27001 reports, and we can share those reports with you."),
          ("A choice of region", "Where you need it, data is processed in a region you choose, such as Canada or "
           "the US."),
          ("You approve the models", "You approve which models touch your data before we start. To keep everything "
           "inside your own environment, we can run an open-weight model privately in your cloud account or on "
           "your own server. Free and consumer AI tools are never used with client data.")]),
        ("Your data is never used for training",
         "Your documents are used for one thing: doing your work.",
         [("No training", "They are not used to train or improve any AI model, ours or a provider's."),
          ("No shared datasets", "We don't build datasets from client material, and nothing from one client is "
           "ever used for another.")]),
        ("Your data stays private", None,
         [("Never public", "Client data is never published, shared, or reachable from the open internet. It isn't "
           "pasted into public chat tools or kept on personal devices."),
          ("Encrypted in transit and at rest", "Data moves only over encrypted connections between your systems "
           "and the approved model service, and it is encrypted wherever it's stored."),
          ("Your accounts where possible", "We prefer to build inside accounts you own and control: your Microsoft "
           "365, Google Workspace or cloud tenant. You keep the keys and can switch our access off at any time."),
          ("Least access", "The system and our team get only the access the work needs, read-only wherever that's "
           "enough, and access is removed when the work ends."),
          ("Kept only as long as needed", "Working copies are deleted or returned when the engagement ends, as "
           "agreed with you in writing.")]),
        ("People stay in charge", None,
         [("Your team approves the decisions that matter", "You choose which steps wait for someone to say yes, "
           "such as sending, paying or deleting. Anything it does on its own stays within what you agreed, and "
           "it is logged."),
          ("When unsure, it asks", "Anything the system isn't confident about is set aside for a person. It is "
           "never guessed."),
          ("Every step is logged", "What came in, what the system proposed, who approved or changed it, and when. "
           "You can review it at any time."),
          ("Stop at any time", "Every system can be paused or switched off, and your work carries on the way it "
           "did before.")]),
        ("Guardrails built in", None,
         [("Defined boundaries", "Each system can reach only the folders, mailboxes and tools named in its scope."),
          ("Protection against manipulation", "Text inside a document is treated as content, never as an "
           "instruction, so a document can't tell the system to do something it shouldn't."),
          ("Sensitive details handled with care", "Personal identifiers can be masked or left out wherever the "
           "work doesn't need them."),
          ("Tested before it goes live", "We test each system on agreed samples, with results you can check, "
           "before it handles real work.")]),
    ],
    "standards": ("We design and run our work using the practices behind recognised security and privacy "
                  "frameworks, including SOC 2 (security, availability and confidentiality controls), GDPR (data "
                  "minimisation, purpose limitation, the rights of the people the data is about) and HIPAA "
                  "(safeguards for sensitive personal information), along with Canada's PIPEDA and the "
                  "confidentiality rules of your profession. These are practices we follow, not certifications we "
                  "claim. Where you need a certified party, the certification belongs to the model and cloud "
                  "providers we use, and we'll show you their reports."),
    "incident": ("If we ever find a problem that affects your data, we tell you promptly, explain what happened and "
                 "what we know, stop the affected system if needed, and work with you on the fix. Your contract "
                 "sets out the details."),
    "faq": [
        ("Is our data used to train AI models?",
         "No. We use only business-grade AI services whose terms exclude training on customer data, or open-weight "
         "models run privately in your own environment. Your documents are used only to do your work."),
        ("Which AI models do you use?",
         "Models from an approved list: enterprise services from major providers with no-training terms, known "
         "retention and independent audits, or a private open-weight model. You approve which ones touch your data "
         "before we start."),
        ("Is VisionzLab SOC 2 or HIPAA certified?",
         "No. We follow the practices behind SOC 2, GDPR, HIPAA and PIPEDA in how we design and run systems, but "
         "we don't claim those certifications. The model and cloud providers we use hold their own, and we can "
         "share their reports."),
        ("Can the AI act on its own?",
         "Not on anything that matters. It proposes, a person approves, and every step is logged. Anything it "
         "isn't sure about goes to a person."),
        ("Can we keep everything in Canada?",
         "Where you need it, we choose services that process data in Canada, or run the system inside your own "
         "cloud account in a Canadian region."),
    ],
}

# Homepage data-and-control strip (added 2026-12-02, 27 Nov critique P2). Each entry points at a DATA_TRUST
# (section, item) so the strip can't promise more than the security page; the build fails if either is renamed.
# (section, item, shown title, short text taken from that item)
# Accounting proof (site roadmap item 5): one real AI run on an invented client file. The run record is kept
# privately. Quotes are verbatim from run 1 except where
# square brackets replace an invented person's name. No page may say a person or an accountant reviewed this run
# unless one has, and it supports no accuracy or time-saving claim.
PROOF_SLUG = "proof/year-end-document-check/"
PROOF_PAGE = {
    "title": "An AI Year-End Document Check, Mistakes Included",
    "h1": "One real AI run on an invented client file",
    "accent": "invented client file",
    "description": ("See what an AI model really wrote when it checked an invented company's year-end documents, which "
                    "two lines were wrong and how we corrected them."),
    "lead": ("We gave an AI model a small set of year-end documents and asked it to find what was missing and draft the "
             "reminder. Here is what it wrote, and what had to change."),
    "setup": [("The file", "Last year's list, the firm's rules and 12 client files. The company, the accounting firm and "
               "every name and amount are invented."),
              ("The traps", "A statement with the wrong month inside, a tax form for the wrong year, a loan account closed "
               "in March and a photo too blurred to read."),
              ("The run", "We wrote the answer key first, then ran the same task three times. This is the first run, "
               "chosen before we read any of them.")],
    "rows": [("Bank statements, 12 months", "Partial", "November is missing. The file named \"november\" holds the October statement."),
             ("Line of credit statements", "Received", "The account closed on 31 March, so no later statements are needed."),
             ("T4 Summary", "Missing", "The file sent is for 2024. There is no 2025 summary."),
             ("Walk-in cooler lease", "Received", "The term covers all of 2025."),
             ("Insurance invoice", "Missing", "The client wrote \"same as last year\", which is not a document."),
             ("Delivery van log", "Partial", "October to December is missing."),
             ("Inventory count", "Ask a person", "Counted on 28 December. A large delivery on 30 December was not counted."),
             ("GST/HST returns", "Received", "All four are listed as filed, but the file shows dates only. It asked whether that is enough."),
             ("New oven invoice", "Ask a person", "The photo is blurred. The date and the full total can't be read."),
             ("Second van lease", "Missing", "Mentioned in the client's email. No agreement was sent.")],
    "fixes": [("It said something was done that wasn't",
               "We've passed your question about the oven to our accountant, [name].",
               "Your question about the oven is one for our accountant, [name].",
               "Nobody had passed it on yet."),
              ("It asked for something nobody had decided to ask for",
               "Invoice or delivery note for the 30 December stock delivery",
               "Line removed until the accountant decides.",
               "The AI had marked this as a question for the accountant, then put it in the client's reminder anyway.")],
    "score": [("Items given the right status", "10 of 10 in this run", "One small, clean, typed set. Real scans are harder. On the tax returns it asked a question our answer key had missed."),
              ("Documents wrongly marked as received", "0 in three runs", "Three runs are too few for an error rate."),
              ("Reminder lines that needed correcting", "2 in this run", "Another reviewer may find more."),
              ("Tax questions the AI answered itself", "0 of 1 in each run", "There was only one question."),
              ("Staff time saved", "Not measured", "That needs a person doing the same work against a clock.")],
    "faq": [("Did an accountant check this?",
             "No. An AI assistant we use compared the run with the answer key and corrected the two lines. No accountant "
             "has reviewed it. In a client project, your own staff would check the drafts."),
            ("Is this the same as your walkthroughs?",
             "No. The walkthroughs are clickable examples with pre-written results, and no AI runs in them. On this page "
             "the client is invented, but an AI model wrote the results."),
            ("Would it do this well on our files?",
             "We can't tell from this. The set was small, clean and typed. A discovery sprint tests one workflow on your "
             "own documents, with your own staff checking the results.")],
}

# For the technical reader (Frank, 18 Dec 2026: "should show our capability and flexibility so dont tie us down to one
# or two stacks"). Every product named here is in the founder's public record or confirmed by Frank; always offer a
# range per layer, never a house stack, and keep the setups labelled as illustrations.
BUILD_SLUG = "how-we-build/"
BUILD = {
    "title": "How We Build AI Agents and Automations",
    "h1": "We build around your systems, not our favourite tools",
    "accent": "not our favourite tools",
    "description": ("For technical readers: what we build, the models, clouds and tools we can work with, how the parts "
                    "fit together and how we test before go-live."),
    "lead": ("This page is for the person who asks how it works. We don't sell a platform, so every design starts "
             "with what you already run, what your data allows and what your team can look after."),
    "can": [
        ("Read messy documents", "PDFs, scans, phone photos, spreadsheets and emails turned into checked, structured "
         "data, with a link back to the source."),
        ("Answer from your own knowledge", "Search and answers over your policies, files and records. Each answer "
         "shows where it came from and respects who may see what."),
        ("Match and check", "Compare orders, invoices, statements and files against each other and against your "
         "rules, then list the exceptions."),
        ("Run multi-step work", "Agents that look things up, use your tools, draft the result and stop where a person "
         "needs to decide."),
        ("Connect systems", "APIs, webhooks, databases, shared mailboxes, file drops and exports, including older "
         "systems that were never built for AI."),
        ("Give people a place to approve", "Review steps in the tools your team already has open, or a small web app "
         "when the work needs one."),
    ],
    "layers": [
        ("AI models", "Commercial models from providers such as OpenAI, Anthropic, Google and Mistral, or open-weight "
         "models run privately. One system can use several.", "Accuracy on your samples, privacy, speed, running cost"),
        ("Workflow", "Low-code such as Microsoft Power Platform and Copilot Studio, agent frameworks such as LangGraph, "
         "durable workflow engines such as Temporal, or plain code.", "Who will look after it, and how complex the steps are"),
        ("Where it runs", "Your Microsoft 365 or Google Workspace, your Azure, AWS or Google Cloud account, or your "
         "own server.", "Where your data may live, and what you already pay for"),
        ("Connections", "An API where there is one. Otherwise a database view, a scheduled export and import, or a "
         "watched folder or mailbox.", "What your system allows, and how fresh the data must be"),
        ("Custom code", "Python, TypeScript, C#/.NET, Java or Go, with web screens where they're needed.",
         "What your own developers or IT provider can maintain"),
        ("Approvals and logs", "Email, chat, a spreadsheet, your existing system or a small review screen.",
         "Where your team already works, and what your auditors ask for"),
    ],
    "setups": [
        ("Inside Microsoft 365", "Orders arrive in a shared mailbox. A low-code flow reads them, checks them against "
         "your price list and asks for approval in the tools your team already uses.",
         "Suits a team with an IT provider and no developers."),
        ("In your own cloud", "A small service in your cloud account reads the order, calls your ERP's API and shows "
         "exceptions on a review screen.", "Suits higher volume, or rules that change often."),
        ("Fully private", "An open-weight model runs on your own server or private cloud, and approved orders go to "
         "the ERP as an import file.", "Suits data that can't go to an outside AI provider."),
    ],
    "choose": [
        ("Start with what you own", "If a tool you already pay for does the job, we use it."),
        ("Use the simplest thing that works", "Some steps need an AI model. Many need a plain rule, which is cheaper "
         "and behaves the same way every time."),
        ("Let your samples pick the model", "We compare options on your real examples, not on published benchmarks."),
        ("Keep the parts replaceable", "We keep the model, the rules and the connections separate, so one can change "
         "without rebuilding the rest."),
        ("Build it to be handed over", "You get the code, prompts, configuration and documentation, in your accounts."),
    ],
    "test": [
        ("Agree what good looks like", "One success measure and a set of real examples with known answers."),
        ("Measure before go-live", "We run the examples, show you what was right, wrong and unsure, and fix what matters."),
        ("Start with close review", "Your team checks more at the beginning. Approval steps loosen only where your own "
         "results support it and you agree."),
        ("Re-test on change", "A new model, prompt or rule is run against the same examples before it replaces the old one."),
    ],
    "faq": [
        ("Which technology stack do you use?", "The one that fits. We work across the main AI model providers, the major "
         "clouds, Microsoft's low-code tools and custom code. The discovery call covers what you run today, and the "
         "Discovery Sprint ends with a written design you can show your IT team."),
        ("Are we locked in to one AI model or vendor?", "We design to avoid it. The model is a replaceable part, and "
         "the system runs in your accounts, and you can keep using it for good, with or without us. Low-code tools do tie a flow to their platform, and we tell "
         "you that before you choose one."),
        ("What if our system has no API?", "There's often another way in, such as an export and import, a database "
         "view or a watched folder. If there's no safe way to connect, we say so before you spend money on a build."),
        ("Can our IT team or provider be involved?", "Please bring them. They can join the discovery call, review the "
         "design and the permissions, and take over the running if you want that."),
    ],
}

HOME_CONTROL = [
    ("People stay in charge", "Your team approves the decisions that matter", "You approve what matters",
     "You choose which steps wait for someone to say yes, such as sending, paying or deleting."),
    ("People stay in charge", "Every step is logged", "Every step is logged",
     "What came in, what the system proposed, who approved or changed it, and when."),
    ("Your data is never used for training", "No training", "No training on your data",
     "Your documents are used to do your work, not to train any AI model."),
    ("Your data stays private", "Your accounts where possible", "Your accounts where possible",
     "We prefer to build inside accounts you own, and you can switch our access off at any time."),
]
GUIDES_PUBLISHED = "2026-10-31"

# Evergreen answers to questions owners search for. Each section is (heading, paragraphs, bullets).
GUIDES = [
    {
        "slug": "guides/choose-an-ai-automation-partner/",
        "nav": "Choosing an AI partner",
        "title": "How to Choose an AI Automation Partner",
        "h1": "How to choose an AI automation partner",
        "accent": "AI automation partner",
        "description": "Eight questions to ask before you hire an AI automation company or consultant, the "
                       "red flags to watch for, and how to keep the first project small.",
        "lead": "Most small businesses only buy AI help once or twice, so it's hard to tell a good partner from a "
                "good pitch. These are the questions that separate them.",
        "sections": [
            ("Start with one workflow, not a strategy", [
                "The best first project is one piece of work your team does every week: reading supplier quotes, "
                "keying orders, sorting a shared inbox, chasing renewals. It has inputs you can show a partner, a "
                "result you can check, and a person who knows when the output is wrong.",
                "A partner who wants to start with a company-wide AI strategy before touching any real work is "
                "asking you to pay for a document. Ask them to pick the workflow with you instead.",
            ], []),
            ("Eight questions to ask", [], [
                "Will you show it working on our own documents before we commit to a full build?",
                "Who approves what the AI produces, and where does that step sit in the workflow?",
                "Which accounts and permissions does it need, and can we turn them off ourselves?",
                "Who owns the prompts, code, configuration and accounts when the project ends?",
                "What does it cost to run each month after it's built: software, AI usage and support?",
                "How will we measure whether it worked, and who measures it?",
                "What happens when it meets something it hasn't seen before?",
                "If we stop working together, how do we keep it running or switch it off cleanly?",
            ]),
            ("Red flags", [], [
                "A demo on the vendor's sample data, but no offer to test on yours.",
                "Accuracy or savings figures quoted before anyone has seen your work.",
                "No named person on your side who approves the AI's output.",
                "Accounts, keys or code held by the vendor with no handover plan.",
                "A large up-front build with no smaller first step you can judge.",
            ]),
            ("Make the first step small enough to judge", [
                "Ask for a short, paid first step with a defined deliverable: a prototype on a sample of your real "
                "inputs, a measure of success you agree up front, and a costed plan for what comes next. If it "
                "doesn't work, you've spent a little and learned a lot. If it does, you have evidence for the "
                "bigger decision.",
                "That is how our own Discovery Sprint works, and it's a fair test to apply to any partner, including us.",
            ], []),
        ],
        "faq": [
            ("Which AI automation company is best for a small business?",
             "The one that will test on your own work before you commit, names who approves the output, hands over "
             "ownership of what it builds, and can tell you the monthly running cost. Use the eight questions above "
             "to compare any shortlist."),
            ("How much should an AI automation project cost?",
             "It depends on the workflow and how much help you want, from training your team to having a partner "
             "build and run it. Ask for a fixed price for a defined first step, and for the monthly running cost, "
             "before you sign anything larger."),
            ("Do we need a technical person on staff?",
             "Not to start. You need someone who knows the work well enough to judge the output. A good partner "
             "sets up the technical side and leaves you a playbook, or runs it for you."),
            ("Should we just use ChatGPT or Copilot ourselves?",
             "Often, yes, for individual tasks. A partner earns their fee when the work runs across systems, needs "
             "approval steps, or has to run reliably every day without someone prompting it."),
        ],
    },
    {
        "slug": "guides/ai-agent-vs-automation-vs-hire/",
        "nav": "Agent, automation or hire?",
        "title": "AI Agent, Automation or a New Hire? How to Decide",
        "h1": "AI agent, automation tool or a new hire?",
        "accent": "or a new hire?",
        "description": "A plain decision guide for small businesses: when rules-based automation is enough, when "
                       "an AI agent with human approval fits, and when the work needs a person.",
        "lead": "Three different tools for three different kinds of work. Picking the wrong one is the most common "
                "reason automation projects disappoint.",
        "sections": [
            ("Rules-based automation: fixed inputs, fixed rules", [
                "If the information arrives in the same shape every time and the steps never change, a rules-based "
                "tool is cheaper and more predictable than AI. Moving form submissions into a spreadsheet, sending "
                "a reminder three days before a due date, or copying a new customer into your CRM are rules-based "
                "jobs. Tools such as Zapier, Make, Power Automate or your own software's built-in rules do this well.",
            ], []),
            ("An AI agent: messy inputs, judgement within limits", [
                "If the work starts with reading something written for people (emails, PDFs, scanned forms, "
                "supplier quotes) and needs judgement inside clear limits, that is where an AI agent helps. It can "
                "read the request, match it to your catalogue or records, draft the reply or the entry, and flag "
                "what it isn't sure about.",
                "The safe pattern is that the agent prepares and a person approves. Your team stops re-keying and "
                "starts checking, which is faster and keeps the decisions with them.",
            ], []),
            ("A person: relationships, accountability, rare cases", [
                "Negotiating with a key customer, deciding on an exception that sets a precedent, or owning the "
                "result when something goes wrong is work for a person. So is any task that happens a few times a "
                "year: it isn't worth automating.",
            ], []),
            ("Signs a workflow is ready for an agent", [], [
                "It happens every week, often enough that the time adds up.",
                "Someone re-keys or copies information from documents or email into a system.",
                "You can show twenty real examples of the input and the correct result.",
                "A person on the team can tell quickly whether the output is right.",
                "The systems involved have an API, an import, or a usable screen workflow.",
            ]),
            ("Most real workflows use all three", [
                "A typical result: rules move the files, an agent reads them and drafts the entry, and a person "
                "approves the exceptions. Deciding which step belongs to which is most of the design work.",
            ], []),
        ],
        "faq": [
            ("Is an AI agent cheaper than hiring?",
             "Sometimes, for the reading and re-keying part of a role, but not for the judgement and relationships. "
             "Compare the agent's build and monthly running cost with the hours it takes back, measured on your "
             "own work. Our hours-back calculator is a quick first estimate."),
            ("What is the difference between an AI agent and automation?",
             "Automation follows fixed rules on structured data. An AI agent can read unstructured input such as "
             "email and documents, and decide within limits you set. Many workflows combine both."),
            ("Can an AI agent make mistakes?",
             "Yes. That's why the agent should flag uncertain cases and a person should approve anything that "
             "matters before it is sent or saved."),
        ],
    },
    {
        "slug": "guides/human-approval-for-ai-agents/",
        "nav": "Keeping a person in the loop",
        "title": "Human Approval for AI Agents: Emails and Quotes",
        "h1": "Keeping a person in the loop when an AI agent drafts",
        "accent": "in the loop",
        "published": "2026-11-01",
        "updated": "2026-12-26",
        "uses": ["use-cases/inbox-triage/", "use-cases/quote-rfq-intake/", "use-cases/order-entry/",
                 "use-cases/renewals-follow-up/"],
        "description": "Should an AI agent email customers itself, or only draft? What needs a person's approval, what the "
                       "reviewer must see, and what to record.",
        "lead": "Let the agent prepare and a person send. The agent puts its draft quote or email in a review "
                "queue, and nothing reaches a customer until someone with authority approves it.",
        "sections": [
            ("The rule: the agent drafts, a person sends", [
                "The simplest safe design gives the agent permission to create drafts and nothing more. It can read "
                "the request, look up your catalogue, prices and history, and write the quote or reply. Sending, "
                "committing a price, promising a date or changing a customer record stays with your team.",
                "Enforce this with permissions as well as instructions. If the agent's account can only save "
                "drafts, a bad prompt or an odd email can't make it send anything.",
            ], []),
            ("Should an AI agent email customers, or only draft?", [
                "Start with drafts only, for every customer-facing message. Let the agent send by itself only for a type "
                "of message you have named, where the approval record shows people rarely change the draft and a wrong "
                "one would be cheap to put right. A receipt confirmation can get there. A price, a promise or a reply to "
                "a complaint should keep its approval step.",
            ], []),
            ("Where to put the approval step", [
                "Approve everything at first. As your team learns where the agent is reliable, keep the approval "
                "step on the work where a mistake is expensive or hard to undo:",
            ], [
                "Anything that commits a price, a discount, a delivery date or credit terms.",
                "First contact with a new customer or supplier.",
                "Anything outside your rules: unknown items, substitutes, unusual quantities or terms.",
                "Complaints, cancellations and anything with legal or safety wording.",
            ]),
            ("What the reviewer needs to see", [
                "An approval is only useful if the reviewer can check the draft quickly. Show these next to it:",
            ], [
                "The real recipients, final wording, links and attachments, exactly as they will go out.",
              "The original request, so the draft can be compared with what the customer asked for.",
                "What the agent matched and where it came from: the item, the price list, the past order.",
                "What it wasn't sure about, flagged at the top rather than buried in the draft.",
                "Anything that differs from your standard terms.",
                "Approve, edit or reject in one step, with a short reason when they reject.",
            ]),
            ("Human review requirements for AI-drafted quotes", [
                "A quote commits you to a price, so give it a stricter check than an email. This applies whether the "
                "agent works in your ERP, your CRM or a shared mailbox. Before a quote goes out, a person confirms:",
            ], [
                "The customer, the items and the quantities match the request, including any substitute the agent chose.",
                "The price comes from the current price list or the customer's agreement, and the source is shown.",
                "Any discount is within the limit that reviewer is allowed to approve. Above it, a manager decides.",
                "Delivery dates, freight, tax and payment terms are ones you can keep.",
                "The version approved is the version sent. Any later change goes back for approval.",
            ]),
            ("What to record for each approval", [
                "A reliable record answers one question later: who approved exactly what? Keep one line per version, in "
                "a spreadsheet, your CRM or the approval tool itself, with:",
            ], [
                "The original request, and when it arrived.",
                "The version number and the full text or file the reviewer saw.",
                "Who approved, edited or rejected it, and when.",
                "What they changed, with a short reason.",
                "When it was sent, from which account and to whom.",
            ]),
            ("Building it with the tools you already have", [
                "You rarely need new software for the review step. Drafts can sit in a shared mailbox's drafts "
                "folder, quotes can be saved in your ERP or CRM with a draft status, and a short message in Teams "
                "or Slack can point the reviewer to each one. What matters is that every draft, approval, edit and "
                "rejection is recorded.",
            ], []),
            ("When it's safe to loosen it", [
                "Use the approval record to decide. For each type of work, track how often drafts are approved "
                "without edits. Where that stays high and the cost of a mistake is small, such as a repeat order "
                "of standard items at list price, you can let the agent release within limits you set. Keep "
                "checking a sample of what it releases.",
            ], []),
            ("Red flags", [], [
                "The agent sends from a mailbox with full send rights \"just for now\".",
                "Reviewers approve without seeing the original request.",
                "Nothing records who approved what.",
                "Nobody can say which work the agent is allowed to release on its own.",
            ]),
        ],
        "faq": [
            ("Should AI agents be allowed to email customers, or only draft messages for approval?",
             "Only draft, to begin with. Let an agent send by itself later for low-risk message types you have named, once "
             "your approval record shows its drafts rarely need changes. Keep a person on prices, promises and complaints."),
            ("What should a reviewer see before an AI agent sends an email?",
             "The actual recipients, the final message, and every link and attachment, next to the original request. The "
             "agent's own summary or a confidence score isn't enough, because it describes the message instead of "
             "showing it."),
            ("How do I stop an AI agent from sending emails without approval?",
             "Don't give it permission to send. Let its account save drafts only, and let a person's account do the "
             "sending. An instruction such as \"always ask first\" helps, but the permission is what enforces it."),
            ("How do we keep approvals from getting lost in an inbox?",
             "Put every draft in one queue with a named owner and a status, and remind the owner when one waits too "
             "long. Record who approved which version, so a later edit needs a new approval."),
            ("Doesn't approving every draft cancel out the time saved?",
             "Checking a prepared draft against the original request is quicker than reading the request, looking "
             "everything up and typing the reply from scratch. The agent does the reading and matching; the "
             "decision stays with your team."),
            ("Can an AI agent ever send emails or quotes on its own?",
             "Only if you decide it should, within limits you set, for low-risk work where its approval record "
             "shows it is reliable. Keeping a person on every customer-facing message is also a sound permanent choice."),
            ("What should be logged?",
             "The incoming request, the agent's draft, who approved or changed it, what they changed, and when it "
             "was sent. That record is how you find problems and decide when to loosen the rules."),
        ],
    },
    {
        "slug": "guides/ai-quoting-for-machine-shops/",
        "nav": "AI quoting for machine shops",
        "eyebrow": "White paper",
        "title": "AI Quoting for Machine Shops: A 2026 Field Guide",
        "h1": "AI quoting for machine shops",
        "accent": "machine shops",
        "published": "2026-11-03",
        "description": "What AI quoting tools for CNC and fabrication shops do today, what they cost, where they "
                       "fall short on messy RFQs, and how to test one on your own work.",
        "lead": "Quoting takes up estimator hours in most job shops, and in 2026 AI quoting tools arrived in "
                "force. This paper covers what they do, what they cost, where they still fall short, and how a "
                "shop or a shop network can test one on its own requests.",
        "sections": [
            ("Why quoting is the bottleneck", [
                "In a typical job shop, a few people quote everything, usually the same people who run the floor. "
                "Every RFQ has to be read, the print checked against the model, the material and stock size "
                "worked out, setups and outside processes estimated, and the missing details chased. Most quotes "
                "don't win, so most of that time goes to work the shop never makes.",
                "Buyers have also changed. An engineer who needs a bracket tomorrow can upload a model to an "
                "instant-quote website and see a price in seconds. A local shop that takes three days to answer, "
                "or replies with a list of questions, loses that job before anyone compares quality.",
                "Not every shop feels this. An owner who quotes a handful of jobs a week, mostly for repeat "
                "customers, may spend very little time on it. The pain sits with shops that quote often: dozens "
                "of parts a week, many of them from new buyers.",
            ], []),
            ("What's on the market (October 2026)", [
                "There are two different markets, and it's easy to mix them up.",
                "Shop-side estimating tools work for the shop's estimator. They read the model and the print, "
                "estimate cycle time and cost, and build the quote. Examples: CloudNC Quote Agent, which launched "
                "in October 2026 (forward the RFQ or upload drawings and models, and it drafts a manufacturing "
                "plan, routing times and costs, and asks about anything missing), Paperless Parts, Machine "
                "Research, Toolpath, up2parts, Spanflug and DigiFabster (instant quoting on a shop's own website).",
                "Buyer-side instant-quote platforms work for the buyer. SendCutSend, Xometry and Protolabs Network "
                "give an instant price on upload, then make the part themselves or send it to their own suppliers. "
                "For a local shop, they are competitors, not tools.",
                "Published prices for shop-side tools, as listed by the vendors in October 2026:",
            ], [
                "Free for manual quoting, and US$2.50 a part for an AI agent (CloudNC).",
                "About US$75–125 a month for small-shop quoting tools.",
                "US$2,000–50,000 a year for white-label or enterprise quoting.",
                "Many vendors don't publish prices and quote after a demo.",
            ]),
            ("If a tool already fits, use it", [
                "If your requests arrive as clean STEP files and your parts are mostly milled or turned, trial one "
                "of the shop-side tools before you build anything. They are good and cheap, and they improve "
                "quickly. We'd tell a shop that, and help it set one up.",
            ], []),
            ("Where off-the-shelf tools fall short", [
                "The gaps we see are less about the estimating maths and more about everything around it:",
            ], [
                "Messy input. Real requests include a phone photo of a sketch, a PDF with no model, or an email "
                "with three attachments and a revision in the body. Most tools are built around clean CAD.",
                "Questions asked too late. The missing tolerance, finish or quantity is usually found by the "
                "estimator, days in. The questions should go to the buyer first, before anyone prices the job.",
                "Your own history. A draft is only as good as the rates, machines and past jobs behind it. Without "
                "your won and lost quotes and your actual hours, any tool is guessing.",
                "Where files live. Several tools host in the United States only. Shops under Canada's Controlled "
                "Goods Program, or with customers who ask, may need Canadian hosting and clear deletion rules.",
                "How it fits the day. Quotes have to come out of your inbox, into your quote template and your "
                "ERP (JobBOSS², ProShop, E2 or a spreadsheet), not into another login nobody opens.",
                "Shop networks. No tool we found sits between one buyer and many local shops, cleaning up the "
                "request and routing it to the shops that fit.",
            ]),
            ("How an AI quoting assistant works", [
                "The design we build is a first pass that prepares the quote, with a person approving it:",
            ], [
                "Reads the request wherever it arrives: email, web form, PDF print, sketch photo or STEP file.",
                "Pulls out the spec: material, quantity, tolerances, finish, outside processes and due date.",
                "Measures the model with an open-source CAD kernel: bounding box, stock size, volume, material "
                "removed and basic features.",
                "Lists what is missing or unclear, worded as questions the buyer can answer in one reply.",
                "Drafts a cost from your machines, rates, materials and markups, and finds similar past jobs.",
                "Puts the draft, its working and its doubts in front of your estimator to approve, edit or reject.",
            ]),
            ("What stays with the estimator", [
                "The assistant prepares; it never quotes on its own. The price, the delivery date, the decision "
                "not to quote, and anything it flags as uncertain stay with your people. Its account can save "
                "drafts and nothing more, so an odd request can't make it send anything.",
            ], []),
            ("For shop networks and associations", [
                "A regional network of shops can put the same first pass at its front door. A buyer uploads a "
                "sketch, PDF or model once. The assistant asks the buyer for what's missing, produces a clean "
                "request package and suggests the member shops that fit. Each shop still sets its own price. That "
                "makes the local route almost as easy as an instant-quote website, without a markup.",
                "A network can also fund the build the way many associations launch member services: members "
                "pledge a founding rate, and nothing is charged unless enough shops sign up by a set date.",
            ], []),
            ("How to test it on your own requests", [
                "Don't judge any quoting tool, ours included, on a vendor's sample part. Run a small test on your "
                "own work:",
            ], [
                "Pick twenty recent RFQs where you know what you quoted, whether you won, and the actual hours.",
                "Leave out anything under the Controlled Goods Program, ITAR or a customer NDA that forbids it.",
                "Measure the time to a first draft, the share of missing details it caught, and how close its "
                "cost came to your own quote.",
                "Decide from the numbers: buy a tool, build around your workflow, or keep quoting by hand.",
            ]),
            ("Red flags", [], [
                "Accuracy or savings figures before anyone has run your parts.",
                "No clear answer on where drawings are stored, who can see them and when they're deleted.",
                "Your drawings used to train the vendor's model by default.",
                "Quotes sent to customers without a person approving them.",
                "No way to use your own rates, machines and past jobs.",
            ]),
        ],
        "faq": [
            ("Can AI quote a CNC part from a sketch or a 3D model?",
             "It can draft one. From a STEP model it can measure stock size, volume and features and estimate "
             "cycle time; from a sketch or PDF it pulls out what it can and lists the questions for the buyer. An "
             "estimator should approve every price."),
            ("How much does AI quoting software cost for a machine shop?",
             "Published prices in October 2026 ran from free for manual quoting and US$2.50 a part for an AI agent, "
             "to about US$75–125 a month for small-shop tools and US$2,000–50,000 a year for white-label or "
             "enterprise quoting. A custom build is priced on scope."),
            ("Is it safe to upload customer drawings to an AI tool?",
             "Ask where files are stored, who can see them, whether they train the vendor's model and when they're "
             "deleted. Keep Controlled Goods Program and ITAR drawings out of any tool that isn't approved for them."),
            ("Will AI replace our estimator?",
             "No. It takes over the reading, measuring and chasing so your estimator spends their time on the "
             "judgement: the price, the risk and whether the job is worth taking."),
        ],
    },
]

# Workflow finder (homepage and /tools/): words a visitor might type, mapped to the page that answers them.
FINDER = {
    "use-cases/quote-rfq-intake/": ["quote", "quotation", "rfq", "rfp", "estimate", "pricing", "price list",
                                    "tender", "bid", "bids"],
    "for/machine-shops/": ["machin", "cnc", "job shop", "fabricat", "sheet metal", "sketch", "drawing", "step file",
                           "3d model", "cad", "cycle time", "estimator"],
    "for/distributors-manufacturers/": ["distribut", "wholesal", "manufactur", "inventory", "warehouse", "stock"],
    "for/insurance-brokers/": ["insurance", "broker", "certific", "coi", "policy", "policies", "claim", "carrier"],
    "for/accountants-bookkeepers/": ["accountant", "accounting firm", "accounting practice", "bookkeep", "cpa",
                                     "tax"],
    "use-cases/acct-year-end-chase/": ["year-end", "year end", "tax season", "tax document", "client document",
                                       "missing document"],
    "for/real-estate-brokerages/": ["real estate", "realt", "brokerage", "listing", "mls", "deal package", "commission"],
    "for/mortgage-brokers/": ["mortgage", "lender", "pre-approval", "preapproval", "refinanc"],
    "use-cases/order-entry/": ["order", "purchase order", "po", "erp", "re-key", "rekey", "retyp", "re-typ",
                               "re-enter", "typing", "copying", "data entry", "sales order"],
    "use-cases/document-intake/": ["invoice", "pdf", "document", "paperwork", "scan", "form", "application",
                                   "receipt", "bill", "shipping", "packing", "slip", "quickbooks",
                                   "sage", "xero"],
    "use-cases/inbox-triage/": ["email", "inbox", "mailbox", "e-mail", "customer service", "support", "enquir",
                                "inquir"],
    "use-cases/renewals-follow-up/": ["renewal", "follow up", "follow-up", "remind", "chas", "overdue",
                                      "collection", "expir"],
    "use-cases/market-intelligence/": ["competitor", "market", "news", "monitor", "industry"],
    "use-cases/prospect-research/": ["lead", "prospect", "outreach", "research", "crm", "sales list"],
    "use-cases/planning-okrs/": ["okr", "planning", "goal", "meeting", "strategy", "priorit"],
    "use-cases/financial-reporting/": ["report", "month-end", "month end", "reconcil", "bookkeep", "financial",
                                       "spreadsheet", "excel", "budget"],
    "services/ai-training/": ["learn", "train", "teach", "workshop", "chatgpt", "copilot", "staff", "course"],
    "services/security-review/": ["security", "secure", "cyber", "hack", "breach", "phishing", "ransomware",
                                  "vulnerab", "patch", "mfa", "password", "insurance questionnaire", "firewall"],
    "instead-of-hiring/": ["hire", "hiring", "developer", "engineer", "build an app", "software", "headcount"],
}
FINDER_EXAMPLES = ["Typing supplier quotes into our system", "Answering the shared inbox",
                   "Chasing renewals and overdue invoices", "Month-end reports in Excel"]

FAQ_HOME = [
    ("What is VisionzLab?",
     "VisionzLab (visionzlab.com, sometimes written Visionz Lab) is an AI studio based in Ontario, Canada. We help "
     "small and mid-sized businesses in Canada and the US put AI agents to work on everyday workflows such as "
     "documents, quotes, orders, email and follow-up, with people approving the decisions that matter."),
    ("Who do you work with?", WHO_WE_SERVE),
    ("Do we need technical staff to work with you?",
     "No. You need someone who knows the work and can check the output. We set up the technical side with your "
     "team and hand over a playbook, or build and run it for you."),
    ("How much does it cost?",
     "It depends on the workflow and how much help you want. We don't publish rates. After a free discovery "
     "session we quote a defined first step, usually the Discovery Sprint, before you commit to anything bigger."),
    ("How do you keep our data and decisions under control?",
     "Agents get only the accounts and permissions you give them, and approval steps, audit trails and limits on "
     "what an agent may do are part of every build. We agree what data is used, and who can see it, before work starts."),
    ("Can you check our security, not just build AI?",
     "Yes. Our Security Review checks the gaps attackers try first, including internet-facing systems, email and "
     "sign-in, cloud settings and the AI tools your team uses, and gives you a plain-English fix list. We then help "
     "you close the top items with your IT person or provider."),
    ("What if AI isn't the right answer for our problem?",
     "Then we'll say so. Some work is better handled by a simple rules-based automation or by a person, and the "
     "discovery session is where we tell you which."),
]

FAQ_BOOK = [
    ("What happens on the discovery call?",
     "We talk for 60–90 minutes about the workflow taking up your team's time, where AI could help and where people "
     "should stay in control. Afterwards you get a memo of up to one page on where we'd start, and why."),
    ("Does the discovery call cost anything?",
     "No. The call and the memo are free, and there's no obligation. If a Discovery Sprint makes sense, its fixed fee "
     "is agreed before it starts."),
]

FAQ_TOOLS = [
    ("Do these tools send what I type anywhere?",
     "No. The workflow finder and the calculator run in your browser. We record only that a tool was used, not "
     "what you entered."),
    ("Are the calculator's results a quote or a promise?",
     "No. They're your own numbers multiplied out. The Discovery Sprint measures the real effect on a sample of "
     "your work."),
]

# --------------------------------------------------------------------------
# Rendering
# --------------------------------------------------------------------------


def url(slug):
    return f"{SITE}/{slug}"


def rel(from_slug, to_slug):
    """Relative link between two page slugs (directory-style)."""
    depth = from_slug.count("/")
    return "../" * depth + to_slug if to_slug else ("../" * depth or "./")


SECTION_NAMES = {"services/": "Services", "use-cases/": "Use Cases", "guides/": "Guides", "free-tools/": "Free tools"}


def breadcrumbs_ld(slug, title):
    crumbs = [("", "Home")]
    section = slug.split("/")[0] + "/"
    if slug.count("/") > 1 and section in SECTION_NAMES:
        crumbs.append((section, SECTION_NAMES[section]))
    parts = slug.split("/")
    if section == "use-cases/" and len(parts) > 3 and parts[1] in HUB_KINDS:
        crumbs.append((f"use-cases/{parts[1]}/", f"Use cases {HUB_KINDS[parts[1]][1].lower()}"))
    crumbs.append((slug, title))
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": url(s)} for i, (s, n) in enumerate(crumbs)]}


NUM_WORDS = {2: "Two", 3: "Three", 4: "Four", 5: "Five", 6: "Six", 7: "Seven", 8: "Eight"}


def contact(ref, label="Book a free discovery call", cls="btn", inner=None):
    """inner: pre-built HTML for the link body (the label is escaped otherwise)."""
    external = '' if CONTACT_URL.startswith(SITE) else ' target="_blank" rel="noopener"'
    return (f'<a class="{cls}" href="{CONTACT_URL}#ref={e(ref)}" data-contact data-ref="{e(ref)}" '
            f'data-umami-event="contact_click" data-umami-event-location="{e(ref)}"{external}>'
            f'{inner if inner is not None else e(label)}</a>')


def answer_first(qa):
    """The page's buyer question and its direct answer, straight under the hero (idea 13, answer-first).
    The pair stays first in FAQPage JSON-LD; the visible FAQ below lists only the follow-up questions."""
    q, a = qa
    return (f'<section class="section answer-first"><div class="wrap narrow"><p class="eyebrow">The short answer</p>'
            f'<h2>{e(q)}</h2><p class="big">{e(a)}</p></div></section>')


def faq_section(faq):
    return f'<section class="section"><div class="wrap">{faq_html(faq)}</div></section>' if faq else ""


def faq_html(faq):
    items = "".join(f"<details><summary>{e(q)}</summary><p>{e(a)}</p></details>" for q, a in faq)
    return f'<div class="faq-block"><h2>Questions</h2><div class="faq">{items}</div></div>'


def faq_ld(faq):
    return {"@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}


def art(slug, key, alt="", eager=False):
    path, w, h, *small = ART[key]
    if not (ROOT / path).exists():
        path, w, h, small = "public/computer.webp", 640, 540, []
    load = 'fetchpriority="high"' if eager else 'loading="lazy"'
    copies = ", ".join(f"{rel(slug, p)} {pw}w" for p, pw in [*small, (path, w)])
    srcset = f' srcset="{copies}" sizes="(max-width: 860px) calc(100vw - 40px), 50vw"' if small else ""
    return (f'<img src="{rel(slug, path)}"{srcset} alt="{e(alt)}" width="{w}" height="{h}" {load} '
            'decoding="async" />')


def ladder(slug, highlight=None, only=None):
    cards = []
    for i, t in enumerate(TIERS):
        if only is not None and i not in only:
            continue
        on = " card-on" if t["slug"] == highlight else ""
        cards.append(
            f'<a class="card tier{on}" href="{rel(slug, t["slug"])}">'
            f'<span class="num">0{len(cards) + 1}</span><span class="tag">{e(t["tier"])}</span>'
            f'<div class="thumb">{art(slug, t["art"])}</div>'
            f'<h3>{e(t["nav"])}</h3><p>{e(t["lead"])}</p><span class="arrow" aria-hidden="true"></span></a>')
    return f'<div class="cards cards-tiers">{"".join(cards)}</div>'


# Social headlines are shorter than search titles. The bar marks where the lime emphasis starts.
# Library pages can supply their own wording without changing their search titles or metadata.
OG_HEADLINES = {
    "": "AI that takes work|off your team’s plate.",
    "services/": "Five ways to put|AI to work",
    "discovery-sprint/": "The Discovery|Sprint",
    "ai-maturity/": "Where is your team|with AI?",
    "services/ai-training/": "AI training for|your team",
    "services/ai-agent-setup/": "Set up your|first AI agent",
    "services/ai-development/": "Custom AI|agent development",
    "services/ai-employee/": "An AI employee for|one defined role",
    "services/ai-team/": "An AI engineering team|instead of a new hire",
    "services/security-review/": "AI security for|small businesses",
    "use-cases/": "What can an|AI agent do?",
    "use-cases/quote-rfq-intake/": "From an RFQ to|a draft quote",
    "use-cases/order-entry/": "AI order entry and|exception handling",
    "use-cases/document-intake/": "Turn documents into|structured data",
    "use-cases/inbox-triage/": "Sort and route|a shared inbox",
    "use-cases/renewals-follow-up/": "Track renewals and|draft follow-ups",
    "use-cases/market-intelligence/": "Track competitors|and market changes",
    "use-cases/prospect-research/": "Research prospects|and plan accounts",
    "use-cases/planning-okrs/": "Turn goals into|measurable OKRs",
    "use-cases/financial-reporting/": "Draft financial|reports with AI",
    "use-cases/acct-year-end-chase/": "Chase missing|year‑end documents",
    "for/distributors-manufacturers/": "Quotes and orders|for distributors",
    "for/machine-shops/": "AI quoting for|machine shops and fabricators",
    "for/insurance-brokers/": "AI for|insurance brokers",
    "for/accountants-bookkeepers/": "AI for accountants|and bookkeepers",
    "for/real-estate-brokerages/": "AI for real estate|brokerage offices",
    "for/small-business/": "AI for|small businesses",
    "for/mortgage-brokers/": "AI for|mortgage brokers",
    "instead-of-hiring/": "Before you hire,|look at the work",
    "about/": "About|VisionzLab",
    "experience/": "What our team|has built",
    "guides/": "AI guides for|small businesses",
    "guides/choose-an-ai-automation-partner/": "Choosing an AI|automation partner",
    "guides/ai-agent-vs-automation-vs-hire/": "AI agent, automation|or a new hire?",
    "guides/human-approval-for-ai-agents/": "Where AI agents need|human approval",
    "guides/ai-quoting-for-machine-shops/": "AI quoting for|machine shops",
    "free-tools/": "Free tools for|planning AI projects",
    "free-tools/hours-back-calculator/": "How many hours|could you get back?",
    "security-and-privacy/": "How we protect|your data",
    "how-we-build/": "Built around|your systems",
    "proof/year-end-document-check/": "Real AI output,|mistakes included",
    "privacy/": "Website|privacy policy",
    "book/": "Book a free|discovery call",
    "use-cases/industries/": "AI use cases|by industry",
    "use-cases/functions/": "AI use cases|by business area",
    "use-cases/skills/": "AI use cases|by skill",
    "use-cases/tasks/": "AI use cases|by type of work",
}

# Complete sentences for library previews where the search description is shortened with an ellipsis.
# Each pair is based on the linked workflow or hub's introduction.
OG_WORKFLOWS = {
    "acct-document-intake": ("Sort incoming|client documents",
        "Split combined PDFs, read slips and statements, and file each document by client and tax year."),
    "acct-tb-analysis": ("Review a client’s|trial balance",
        "Flag large movements and unusual entries in a client’s trial balance using your firm’s review rules."),
    "acct-vouching": ("Find the evidence|for an audit sample",
        "Match supporting documents to the audit sample and check the vendor, date, amount and accounting period."),
    "acct-flexible-reporting": ("Build reports in|your client’s format",
        "Map ledger entries to each client’s preferred layout and check that the monthly report adds up."),
    "bk-reconciliation-prep": ("Match receipts to|bank transactions",
        "Pair receipts with bank statement entries and suggest categories using your bookkeeping rules."),
    "ins-pending-requirements": ("Track insurance|requirements",
        "Match notices to the right case, keep one list of outstanding items and draft follow-ups for review."),
    "ins-file-completeness": ("Check a life insurance|application",
        "Cross-check the application, needs analysis and advisor documents before a file goes to the carrier."),
    "ins-edocs-desk": ("Triage carrier eDocs|and service requests",
        "Read carrier attachments alongside client emails, identify what needs attention and draft a response."),
    "ins-submission-package": ("Commercial insurance|submissions",
        "Pull renewal details from the application, loss runs and schedule of values into a draft submission."),
    "ins-adjuster-report": ("Draft a property|claims report",
        "Turn the adjuster’s field notes, photo captions and contractor invoices into a first draft for review."),
    "ins-benefits-renewal": ("Prepare a group|benefits renewal",
        "Build a draft renewal pack from the carrier’s letter and the plan’s aggregated claims experience."),
    "ins-commission-recon": ("Reconcile carrier|commissions",
        "Match statement lines to policies in the broker management system and check the commission rates."),
    "ins-inforce-change": ("Prepare changes to|an existing policy",
        "Draft carrier forms for address, ownership or beneficiary changes and check them before advisor review."),
    "ins-policy-check": ("Compare the policy|with the binder",
        "Check the issued policy against the binder and quote, and flag differences for a broker to review."),
    "ins-policy-change-intake": ("Sort incoming|policy changes",
        "Read broker emails about vehicles, insured parties and cancellations, then prepare the change record."),
    "ins-coi-requests": ("Draft certificates|of insurance",
        "Draft each certificate from the policy record and flag requests that go beyond the policy’s coverage."),
    "ins-group-enrolment": ("Process group|enrolment forms",
        "Extract details from enrolment forms, spreadsheets and termination emails to prepare carrier entries."),
    "ins-bordereaux": ("Check monthly|premium bordereaux",
        "Map each administrator’s columns to the insurer’s required format and flag entries that need review."),
    "ins-uw-triage": ("Triage underwriting|submissions",
        "Summarise each broker submission or change request and check it against the underwriting appetite guide."),
    "ins-renewal-remarketing": ("Plan renewals and|remarketing",
        "Build a 90-day renewal list, compare offers with expiring terms and draft notes for remarketing."),
    "mtg-doc-checklist": ("Track missing|mortgage documents",
        "Check pay stubs, letters and statements against the lender’s conditions to see what’s still missing."),
    "mtg-renewals": ("Track upcoming|mortgage renewals",
        "Build a renewal calendar, check consent and draft outreach for the mortgage agent to review."),
    "functions/finance": ("AI for finance|and accounting",
        "Explore ways to match invoices, reconcile statements and prepare reports for your finance team."),
    "functions/sales": ("AI for sales|and quoting",
        "See how to turn requests from emails, PDFs and spreadsheets into draft quotes and orders."),
    "functions/service": ("AI for|customer service",
        "Explore ways to log incoming messages, route them to the right person and draft replies for approval."),
    "functions/operations": ("AI for operations|and fulfilment",
        "Compare orders, receiving counts and delivery tickets to catch discrepancies before fulfilment."),
    "functions/compliance": ("AI for compliance,|quality and risk",
        "See how teams check file completeness, compare records with rules and flag expired documents."),
    "functions/leadership": ("AI for leadership|and reporting",
        "Gather figures across systems and prepare the weekly or monthly reports that leaders need."),
    "skills/extract": ("Read and extract|document data",
        "Find the fields you need in invoices, forms, scans and emails, even when each layout is different."),
    "skills/match": ("Match records|across systems",
        "Compare invoices with orders, payments with open items and statements with the ledger."),
    "skills/check": ("Check records|against your rules",
        "Apply the same checklist to every file and flag missing fields or entries that break your rules."),
    "skills/triage": ("Route requests to|the right person",
        "Identify the type and urgency of each request in a shared queue and decide where it should go."),
    "skills/draft": ("Draft replies|and documents",
        "Use your templates and examples to prepare replies, notices, reminders and quotes for review."),
    "skills/report": ("Build recurring|reports with AI",
        "Pull figures from several sources, assemble tables and charts, and explain what changed."),
    "skills/schedule": ("Schedule work|and reminders",
        "Turn dates buried in documents into reminders for renewals, deadlines and service visits."),
    "tasks/shared-inbox": ("Manage a|shared inbox",
        "Sort questions, complaints, requests and documents by urgency and send each to its owner."),
    "tasks/applications": ("Check applications|for missing details",
        "Catch missing signatures, pages and supporting documents before an application stalls."),
    "tasks/renewals": ("Stay ahead|of renewals",
        "Collect dates from your files and spreadsheets, see what’s coming due and prepare follow-ups."),
    "tasks/statements": ("Reconcile statements|with your books",
        "Compare statements and remittances with your ledger and identify the differences worth checking."),
    "tasks/month-end": ("Manage the|month‑end close",
        "Track open items, explain changes and prepare the recurring reports your team needs at close."),
    "tasks/report-packs": ("Prepare management|report packs",
        "Gather results and compare them with plan or prior periods for weekly briefs and quarterly reviews."),
}

OG_CARDS = {}  # filename -> (renderable HTML, content version)


def og_card_name(slug):
    return (slug.strip("/").replace("/", "--") or "home") + ".png"


def share_preview(slug, title, description, portrait):
    """Return the social copy, a versioned image URL and the image text equivalent."""
    headline = OG_HEADLINES.get(slug, title)
    if slug.startswith("use-cases/"):
        key = slug.removeprefix("use-cases/").rstrip("/")
        headline, description = OG_WORKFLOWS.get(key, (headline, description))
    if portrait:
        headline = title.replace(", ", "|", 1)
    if not slug:
        description = ("We build AI agents that handle paperwork, quotes, orders and follow-ups. "
                       "Your team approves the decisions that matter.")
    copy = headline.replace("|", " ")
    social_title = f"{copy} | {BRAND}"
    if not slug:
        social_title = f"{BRAND} | AI agents and automation for small businesses"
    elif slug == "about/":
        social_title = copy
    elif portrait or slug == "experience/":
        social_title = f"{title} | {BRAND}"
    if description.endswith("…"):
        # New library entries may arrive before their short social copy.
        complete = re.split(r"(?<=[.!?]) +", description)
        if len(complete) > 1:
            description = " ".join(complete[:-1])
    name = og_card_name(slug)
    doc, version = card_document(slug, headline, portrait)
    OG_CARDS[name] = (doc, version)
    alt = f"{BRAND}. {title if portrait else copy}"
    if not portrait:
        if not alt.endswith((".", "?")):
            alt += "."
        alt += " A yellow machine turns paperwork into a checked document."
    return social_title, description, f"{SITE}/public/og/{name}?v={version}", alt


def page(slug, title, description, main, ld=None, ref="site", portrait=None, og_type="website"):
    share_title, share_desc, image, image_alt = share_preview(slug, title, description, portrait)
    canonical = url(slug)
    full_title = f"{title} | {BRAND}" if slug else f"{BRAND} | {title}"
    nav = [("services/", "Services"), ("use-cases/", "Use Cases"), ("discovery-sprint/", "Discovery Sprint"),
           ("experience/", "Experience"), ("about/", "About")]
    def cur(s):
        return ' aria-current="page"' if slug == s else (' aria-current="true"' if slug.startswith(s) else "")
    nav_html = "".join(f'<a href="{rel(slug, s)}"{cur(s)}>{e(n)}</a>' for s, n in nav)
    foot_tiers = "".join(f'<li><a href="{rel(slug, t["slug"])}">{e(t["nav"])}</a></li>' for t in TIERS)
    foot_plays = "".join(f'<li><a href="{rel(slug, p["slug"])}">{e(p["nav"])}</a></li>' for p in PLAYS)
    foot_team = "".join(f'<li><a href="{rel(slug, m["slug"])}">{e(m["name"])}</a></li>' for m in TEAM)
    foot_guides = "".join(f'<li><a href="{rel(slug, g["slug"])}">{e(g["nav"])}</a></li>' for g in GUIDES)
    foot_social = "".join(f'<li><a href="{url}" rel="noopener">{label}</a></li>' for label, url in SOCIAL_PROFILES)
    foot_uses = "".join(f'<li><a href="{rel(slug, u["slug"])}">{e(u["nav"])}</a></li>' for u in USE_CASES)
    graph = [ORG] + ([WEBSITE] if not slug else []) + (ld or []) + ([breadcrumbs_ld(slug, title)] if slug else [])
    css = rel(slug, "site.css")
    return f"""<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>{e(full_title)}</title>
    <meta name="description" content="{e(description)}" />
    <meta name="robots" content="index, follow" />
    <link rel="canonical" href="{canonical}" />
    <link rel="alternate" type="application/rss+xml" title="{BRAND} guides" href="{SITE}/{GUIDES_SLUG}feed.xml" />
    <meta property="og:type" content="{og_type}" />
    <meta property="og:locale" content="en_CA" />
    <meta property="og:site_name" content="{BRAND}" />
    <meta property="og:title" content="{e(share_title)}" />
    <meta property="og:description" content="{e(share_desc)}" />
    <meta property="og:url" content="{canonical}" />
    <meta property="og:image" content="{image}" />
    <meta property="og:image:secure_url" content="{image}" />
    <meta property="og:image:type" content="image/png" />
    <meta property="og:image:width" content="1200" />
    <meta property="og:image:height" content="630" />
    <meta property="og:image:alt" content="{e(image_alt)}" />
    <meta name="twitter:card" content="summary_large_image" />
    <meta name="twitter:title" content="{e(share_title)}" />
    <meta name="twitter:description" content="{e(share_desc)}" />
    <meta name="twitter:image" content="{image}" />
    <meta name="twitter:image:alt" content="{e(image_alt)}" />
    <link rel="icon" type="image/svg+xml" href="data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%20100%20100%22%3E%3Cg%20fill%3D%22%23E1FF3F%22%20stroke%3D%22%2316052D%22%20stroke-width%3D%223.5%22%20stroke-linejoin%3D%22round%22%3E%3Cpath%20d%3D%22M38%2027%20Q49.22%2048.78%2071%2060%20Q49.22%2071.22%2038%2093%20Q26.78%2071.22%205%2060%20Q26.78%2048.78%2038%2027%20Z%22/%3E%3Cpath%20d%3D%22M79%209%20Q84.1%2018.9%2094%2024%20Q84.1%2029.1%2079%2039%20Q73.9%2029.1%2064%2024%20Q73.9%2018.9%2079%209%20Z%22/%3E%3C/g%3E%3C/svg%3E" />
    <link rel="apple-touch-icon" href="{SITE}/public/logo.png" />
    <link rel="preload" href="{rel(slug, "public/fonts/inter-latin.woff2")}" as="font" type="font/woff2" crossorigin />
    <link rel="preload" href="{rel(slug, "public/fonts/manrope-latin.woff2")}" as="font" type="font/woff2" crossorigin />
    <link rel="stylesheet" href="{css}" />
    <script type="application/ld+json">{json.dumps({"@context": "https://schema.org", "@graph": graph}, indent=None)}</script>
  </head>
  <body>
    <a class="skip-link" href="#main-content">Skip to content</a>
    <header class="top">
      <div class="wrap top-in">
        <a class="brand" href="{rel(slug, '')}"><svg class="mark" viewBox="0 0 100 100" aria-hidden="true"><g fill="#E1FF3F" stroke="#16052D" stroke-width="3.5" stroke-linejoin="round"><path d="M38 27 Q49.22 48.78 71 60 Q49.22 71.22 38 93 Q26.78 71.22 5 60 Q26.78 48.78 38 27 Z"/><path d="M79 9 Q84.1 18.9 94 24 Q84.1 29.1 79 39 Q73.9 29.1 64 24 Q73.9 18.9 79 9 Z"/></g></svg>{BRAND}</a>
        <nav class="nav" aria-label="Main navigation">{nav_html}{contact(ref + '-nav', 'Book a free discovery call', 'btn btn-sm')}</nav>
        <details class="mobile-menu"><summary>Menu</summary>
          <nav aria-label="Mobile navigation">{nav_html}{contact(ref + '-nav', 'Book a free discovery call', 'btn btn-sm')}</nav>
        </details>
      </div>
    </header>
    <main id="main-content" tabindex="-1">
{main}
    </main>
    <footer class="foot">
      <div class="wrap foot-in">
        <div><a class="brand" href="{rel(slug, '')}"><svg class="mark" viewBox="0 0 100 100" aria-hidden="true"><g fill="#E1FF3F" stroke="#16052D" stroke-width="3.5" stroke-linejoin="round"><path d="M38 27 Q49.22 48.78 71 60 Q49.22 71.22 38 93 Q26.78 71.22 5 60 Q26.78 48.78 38 27 Z"/><path d="M79 9 Q84.1 18.9 94 24 Q84.1 29.1 79 39 Q73.9 29.1 64 24 Q73.9 18.9 79 9 Z"/></g></svg>{BRAND}</a>
          <p class="muted">AI agents and automation for small and mid-sized businesses.<br />
          Based in Ontario, Canada · serving Canada and the US.</p></div>
        <div><h2>Services</h2><ul>{foot_tiers}<li><a href="{rel(slug, SECURITY["slug"])}">{SECURITY["nav"]}</a></li>
          <li><a href="{rel(slug, 'discovery-sprint/')}">Discovery Sprint</a></li>
          <li><a href="{rel(slug, MATURITY_SLUG)}">The 4S check</a></li></ul></div>
        <div><h2>Use cases</h2><ul>{foot_uses}<li><a href="{rel(slug, 'use-cases/')}#all">All use cases</a></li></ul></div>
        <div><h2>Who we help</h2><ul>{foot_plays}</ul></div>
        <div><h2>Resources</h2><ul><li><a href="{rel(slug, GUIDES_SLUG)}">Guides</a></li>
          {foot_guides}<li><a href="{rel(slug, TOOLS_SLUG)}">Free tools</a></li>
          <li><a href="{rel(slug, CALC_SLUG)}">Hours-back calculator</a></li></ul></div>
        <div><h2>Company</h2><ul><li><a href="{rel(slug, 'about/')}">About</a></li>
          <li><a href="{rel(slug, EXPERIENCE_SLUG)}">Our experience</a></li>
          <li><a href="{rel(slug, BUILD_SLUG)}">How we build</a></li>
          <li><a href="{rel(slug, DATA_TRUST_SLUG)}">Security and privacy</a></li>
          {foot_team}
          {foot_social}
          <li><a href="mailto:{EMAIL_SALES}">{EMAIL_SALES}</a></li>
          <li><a href="mailto:{EMAIL_GENERAL}">{EMAIL_GENERAL}</a></li></ul></div>
      </div>
      <div class="legal"><div class="wrap muted">© {datetime.date.today().year} {LEGAL_NAME} · {BRAND} is a brand of
        {LEGAL_NAME}, an Ontario corporation. · <a href="{rel(slug, PRIVACY_SLUG)}">Privacy</a></div></div>
    </footer>
    <script>
{TRACKER_JS}
    </script>
  </body>
</html>
"""


TRACKER_JS = """      (function () {
        // Carry ?ref= from the landing URL into every contact link so the lead
        // source survives to the booking form (lead-source rules, section 3).
        var params = new URLSearchParams(location.search);
        // vzl_ref= is the HubSpot field's own name; some shared links use it instead of ref=.
        var inbound = params.get('ref') || params.get('vzl_ref');
        // Social and newsletter links carry UTM tags instead (career/_analytics/UTM.md):
        // ?utm_source=linkedin&utm_campaign=order-entry becomes ref "utm-linkedin-order-entry".
        var utmSource = params.get('utm_source');
        if (!inbound && utmSource) {
          var utmLabel = params.get('utm_campaign') || params.get('utm_content') || params.get('utm_medium');
          inbound = ['utm', utmSource, utmLabel].filter(Boolean).join('-').slice(0, 80);
        }
        if (inbound) { try { sessionStorage.setItem('vz_ref', inbound); } catch (_) {} }
        var stored = null;
        try { stored = sessionStorage.getItem('vz_ref'); } catch (_) {}
        document.querySelectorAll('[data-contact]').forEach(function (a) {
          var ref = stored ? stored + '~' + a.getAttribute('data-ref') : a.getAttribute('data-ref');
          a.href = a.href.split('#')[0] + '#ref=' + encodeURIComponent(ref);
        });

        var UMAMI_HOST = '__UMAMI_HOST__';
        var UMAMI_ID = '__UMAMI_ID__';
        var queue = [];
        function track(name, data) {
          if (window.umami && typeof window.umami.track === 'function') {
            try { window.umami.track(name, data || {}); } catch (_) {}
          } else { queue.push([name, data || {}]); }
        }
        function load() {
          if (!UMAMI_ID) return;
          var s = document.createElement('script');
          s.defer = true; s.src = UMAMI_HOST + '/script.js';
          s.setAttribute('data-website-id', UMAMI_ID);
          s.onload = function () { queue.splice(0).forEach(function (q) { track(q[0], q[1]); }); };
          document.head.appendChild(s);
        }
        document.addEventListener('click', function (ev) {
          var el = ev.target.closest && ev.target.closest('[data-umami-event]');
          if (el) track(el.getAttribute('data-umami-event'), {
            location: el.getAttribute('data-umami-event-location') || '', ref: stored || '' });
        }, { capture: true });
        if (document.readyState === 'complete') load();
        else window.addEventListener('load', load, { once: true });
      })();"""


def headline(text, accent=None):
    """Mark the accent phrase for the current section palette."""
    if accent is None and " for " in text:
        accent = text.split(" for ", 1)[1]
    if accent and text.endswith(accent):
        head = text[: -len(accent)]
        return f'{e(head)}<span class="hl">{e(accent)}</span>'
    return e(text)


def hero(h1, lead, ref, eyebrow=None, cta="Book a free discovery call", slug="", img=None, alt="",
         accent=None, tone="paper", second=None, task=None, visual=None):
    """task=(href, label): tool and index pages lead with their own action (D11). The task link becomes the
    filled primary, the discovery call drops to a ghost button, and the hero is compact so content shows."""
    eb = f'<p class="eyebrow">{e(eyebrow)}</p>' if eyebrow else ""
    sec = second or ""  # (href, label), or a link that is already built
    if isinstance(second, tuple):
        sec = f'<a class="btn btn-ghost" href="{rel(slug, second[0])}">{e(second[1])}</a>'
    if task:
        href = task[0] if task[0].startswith("#") else rel(slug, task[0])
        primary = "btn btn-ink" if tone == "lime" else "btn"
        actions = (f'<a class="{primary}" href="{href}" data-umami-event="page_task" data-umami-event-location="{e(ref)}">'
                   f'{e(task[1])}</a>{contact(ref, cta, "btn btn-ghost")}')
    else:
        # On lime a plain .btn looks like the ghost button, so beside a second action the call is filled.
        primary = "btn btn-ink" if tone == "lime" and second else "btn"
        actions = f"{contact(ref, cta, primary)}{sec}"
    tone = f"{tone} hero-compact" if task else tone
    if visual is None:
        visual = f'<div class="frame">{art(slug, img, alt, eager=True)}</div>' if img else ""
    cls = "hero-split" if visual else "hero-solo"
    return (f'<section class="hero tone-{tone}"><div class="wrap {cls}"><div class="hero-copy">{eb}'
            f'<h1>{headline(h1, accent)}</h1><p class="lead">{e(lead)}</p>'
            f'<div class="actions">{actions}</div></div>{visual}</div></section>')


def section_head(eyebrow, title, intro=None, accent=None):
    i = f'<p class="intro">{e(intro)}</p>' if intro else ""
    label = f'<p class="eyebrow">{e(eyebrow)}</p>' if eyebrow else ""
    return f'<div class="sec-head">{label}<h2>{headline(title, accent)}</h2>{i}</div>'


def sec_head_split(title, side, accent=None):
    """Section opener: the statement on the left, the short explanation on the right."""
    return (f'<div class="sec-split"><div><h2>{headline(title, accent)}</h2></div>'
            f'<p class="side">{e(side)}</p></div>')


def sec_foot(label, href=None, ref=None, slug="", second=None):
    """Section closing row: this section's own next step. href links within the site; ref makes it a tracked
    contact link instead. (The 01 / 06 position counters were dropped in the 2026-12-01 refine pass.)"""
    body = f'<span>{e(label)}</span><b class="go-box" aria-hidden="true"></b>'
    go = contact(ref, cls="go", inner=body) if ref else f'<a class="go" href="{rel(slug, href)}">{body}</a>'
    sec = (f'<a class="link" href="{rel(slug, second[0])}">{e(second[1])}&nbsp;'
           '<span class="arrow" aria-hidden="true"></span></a>') if second else ""
    return f'<div class="sec-foot"><div class="sec-go">{sec}{go}</div></div>'


# Homepage proof grid: screens from the concept mocks in the asal repo (foundation/visionzlab/demos), run once and
# cropped to the review panel. Invented names and numbers only, and a person approves each step: never swap in a
# screen from a real client or employer system.
PROOF = [
    ("use-cases/quote-rfq-intake/", "quote-rfq-intake", "big",
     "Concept demo: an RFQ's three lines matched to the catalogue, one flagged for a person to check, and a draft reply"),
    ("use-cases/order-entry/", "order-entry", "small",
     "Concept demo: a purchase order checked against price, terms and ship-to, waiting for a person to release it"),
    ("use-cases/document-intake/", "document-intake", "big",
     "Concept demo: invoice fields extracted with their source, and a smudged PO reference left for a person"),
]


# Phones get a tight crop of each screen, cut from the desktop screen, so its text renders at about 12-14 px instead
# of 5 px (2026-12-01 refine pass). File public/proof/<shot>-phone.webp, size in px.
PROOF_PHONE = {"quote-rfq-intake": (400, 153), "order-entry": (400, 260), "document-intake": (470, 205)}


def proof_phone(slug, shot):
    w, h = PROOF_PHONE[shot]
    return (f'<source media="(max-width: 640px)" srcset="{rel(slug, f"public/proof/{shot}-phone.webp")}" '
            f'width="{w}" height="{h}" />')


def proof_bento(slug):
    by_slug = {u["slug"]: u for u in USE_CASES}
    tiles = []
    for s, shot, size, alt in PROOF:
        u = by_slug[s]
        tiles.append(
            f'<a class="tile tile-{size}" href="{rel(slug, s)}"><div class="tile-copy">'
            f'<h3>{e(u["nav"])}</h3><p>{e(u["lead"])}</p></div>'
            f'<div class="tile-shot"><picture>{proof_phone(slug, shot)}'
            f'<img src="{rel(slug, f"public/proof/{shot}.webp")}" alt="{e(alt)}" width="1200" height="750" '
            'loading="lazy" decoding="async" /></picture>'
            f'<span class="tile-cap">Concept demo · invented data</span></div></a>')
    fast = (f'<a class="tile tile-small tile-fast" href="{rel(slug, "discovery-sprint/")}">'
            '<p class="fast-num">2–4<small> weeks</small></p><p>From the start of a Discovery Sprint to a '
            'working prototype on your own documents, with a costed build plan and a clear go/no‑go.</p>'
            '<span class="arrow" aria-hidden="true"></span></a>')
    # Row 1: big, small. Row 2: small, big — so the grid alternates like a page spread.
    return f'<div class="bento">{tiles[0]}{tiles[1]}{fast}{tiles[2]}</div>'


def hero_demo(slug, case="use-cases/quote-rfq-intake/"):
    """Use the same invented RFQ as the quote intake page for the text example beside the film."""
    u = next(x for x in USE_CASES if x["slug"] == case)
    s = u["sample"]
    ask = s["in"][2].partition("\n")[2]  # drop the From: line; the panel title names the sender

    def code(x):
        # Catalogue codes (e.g. AB-1234) are wrapped so they never break mid-code
        return re.sub(r"\b[A-Z]{2}-[\w-]+", lambda m: f'<span class="code">{m.group(0)}</span>', e(x))

    rows = "".join(f'<tr><td>{e(r[0])}</td><td>{code(r[1])}</td>'
                   f'<td><span class="st st-{r[-1]}">{SAMPLE_STATUS[r[-1]]}</span></td></tr>' for r in s["rows"])
    cols = "".join(f'<th scope="col">{c}</th>' for c in ("Requested", "Catalogue match", "Status"))
    cap = ('<figcaption class="hero-demo-top"><span class="tag">Incoming RFQ</span>'
           '<span class="demo-pill">Concept example · invented data</span></figcaption>')
    return f"""<div class="frame hero-demo-frame"><figure class="hero-demo">
  {cap}
  <pre>{e(ask)}</pre>
  <div class="tbl"><table><thead><tr>{cols}</tr></thead>
  <tbody>{rows}</tbody></table></div>
  <p class="hero-demo-flag"><strong>For a person:</strong> {e(s["flags"][0])}</p>
  <p class="hero-demo-foot"><a class="link" href="{rel(slug, case)}">See how quote intake works&nbsp;<span class="arrow" aria-hidden="true"></span></a>
  {demo_button(slug, "quote-rfq-intake", "home-example", cls="link")}</p>
</figure></div>"""


def control_strip(slug):
    """Homepage strip: how data and decisions stay under the client's control, sourced from DATA_TRUST."""
    items = {(sec, a) for sec, _, lis in DATA_TRUST["sections"] for a, _ in lis}
    missing = [(sec, a) for sec, a, _, _ in HOME_CONTROL if (sec, a) not in items]
    assert not missing, f"HOME_CONTROL points at DATA_TRUST items that don't exist: {missing}"
    lis = "".join(f"<li><strong>{e(t)}.</strong><span>{e(d)}</span></li>" for _, _, t, d in HOME_CONTROL)
    return (f'<div class="control-strip"><div class="control-head"><h3>How you stay in control</h3>'
            f'<a class="link" href="{rel(slug, DATA_TRUST_SLUG)}">How we protect your data&nbsp;<span class="arrow" aria-hidden="true"></span></a></div>'
            f'<ul>{lis}</ul></div>')


def approach_4s(slug):
    cards = "".join(
        f'<a class="card pillar" href="{rel(slug, s["link"])}">'
        f'<h3>{e(s["name"])}</h3><p><strong>{e(s["question"])}</strong></p>'
        f'<p>{e(s["next"])}</p><span class="arrow" aria-hidden="true"></span></a>' for s in STAGES)
    return f'<div class="cards cards-4">{cards}</div>'


# Logos are recoloured to ink and cropped to their artwork; h is the display height in px, tuned per mark
# so wordmarks and square badges read at the same visual weight.
CLIENTS = [("Uber", "uber", 927, 322, 24), ("TD Bank", "td-bank", 400, 358, 36),
           ("Canada Life", "canada-life", 834, 288, 30), ("The Home Depot", "the-home-depot", 226, 226, 40),
           ("CAA", "caa", 295, 203, 32)]


def clients(slug=""):
    """Past team experience, explicitly distinguished from VisionzLab client work."""
    li = "".join(f'<li><img src="{rel(slug, f"public/clients/{f}.svg")}" alt="{e(n)}" width="{w}" height="{h}" '
                 f'style="--h: {px}px" loading="lazy" decoding="async" /></li>' for n, f, w, h, px in CLIENTS)
    return (f'<section class="clients" aria-label="Organisations our team has worked for"><div class="wrap">'
            f'<div class="clients-heading"><p>Where our team has worked</p>'
            f'<a class="link" href="{rel(slug, EXPERIENCE_SLUG)}">Our experience&nbsp;<span class="arrow" aria-hidden="true"></span></a></div>'
            f'<ul class="client-logos">{li}</ul></div></section>')


def cta_band(ref):
    return (f'<section class="band"><div class="wrap band-in"><div><h2>Not sure where to <span class="hl">start?</span></h2>'
            f'<p>Book a free discovery call. We\'ll look at your work together and tell you plainly '
            f'where AI would help — and where it wouldn\'t.</p></div>{contact(ref)}</div></section>')


def service_ld(slug, name, description):
    return {"@type": "Service", "@id": url(slug) + "#service", "name": name, "description": description,
            "provider": {"@id": ORG_ID}, "areaServed": ["CA", "US"], "url": url(slug)}


def rows(slug, items, *, heading="h3"):
    """Use h2 for rows directly under the page title, h3 inside a named section."""
    li = "".join(f'<a class="row" href="{rel(slug, s)}"><{heading}>{e(t)}</{heading}>'
                 f'<p>{e(d)}</p><span class="arrow" aria-hidden="true"></span></a>'
                 for s, t, d in items)
    return f'<div class="rows">{li}</div>'


# --------------------------------------------------------------------------
# Pages
# --------------------------------------------------------------------------


# Homepage film (added 2026-12-03): click to play, nothing loads until then (preload="none"). Captions are burned
# into the video, and the transcript sits under the player. The end card is an HTML overlay with a real link,
# shown on "ended", because a button drawn into the video can't be clicked. umami gets film_play and
# film_progress (25/50/75/100); bookings carry ref home-film / home-film-end.
FILM = {
    "src": "public/film/what-we-do.mp4",
    "poster": "public/film/what-we-do-poster.webp",  # shown on the page
    "thumbnail": "public/film/what-we-do-poster.jpg",  # named in structured data
    "length": "1:20",
    "iso": "PT1M20S",
    "uploaded": "2026-12-03",
    "name": "What VisionzLab does, in 80 seconds",
    "description": ("One quote request, start to finish: the assistant drafts, a person approves, and a project "
                    "starts with one workflow and a free discovery call."),
    "transcript": [
        "Every day, your team retypes the same quotes, orders and renewals. Sound familiar? It's slow, it's "
        "draining, and it's not what you hired great people to do.",
        "Here's the good news. We build AI that takes that work off their plate, for businesses without an AI "
        "team.",
        "Picture a quote request landing in your inbox. The assistant reads the email, matches each line to your "
        "catalogue, and drafts the quote for you. Not sure about something? It doesn't guess: it sets it aside "
        "for a person. Your team approves what matters, and every step is logged. You stay in control.",
        "And here's the best part. You don't start with a big project. You start with one workflow. A free "
        "discovery call picks it. Then, in two to four weeks, a Discovery Sprint gives you a working prototype "
        "and a clear go or no-go, before you commit to anything bigger. No big bet, no guesswork.",
        "If it's a go, we build it into your systems, and your team takes over. Watch us build one. Build the "
        "next with us. Run the one after that.",
        "Your data stays private. It runs in your accounts where possible, and it's never used for training.",
        "So let's find it together. Book your free discovery call today, and we'll find the one workflow worth "
        "starting with.",
    ],
}


def film_ld():
    return {"@type": "VideoObject", "name": FILM["name"], "description": FILM["description"],
            "thumbnailUrl": f'{SITE}/{FILM["thumbnail"]}', "contentUrl": f'{SITE}/{FILM["src"]}',
            "uploadDate": FILM["uploaded"], "duration": FILM["iso"], "inLanguage": "en",
            "transcript": " ".join(FILM["transcript"])}


FILM_JS = """      (function () {
        var box = document.querySelector('[data-film]');
        if (!box) return;
        var v = box.querySelector('video'), play = box.querySelector('.film-play');
        var end = box.querySelector('.film-end'), again = box.querySelector('.film-again');
        var sent = {};
        function track(name, data) {
          if (window.umami && typeof window.umami.track === 'function') {
            try { window.umami.track(name, data || {}); } catch (_) {}
          }
        }
        function start() {
          end.hidden = true; play.hidden = true; v.controls = true;
          var p = v.play(); if (p && p.catch) p.catch(function () {});
        }
        play.addEventListener('click', function () {
          if (!sent.play) { sent.play = 1; track('film_play', { location: 'home' }); }
          start();
        });
        var shortcut = document.querySelector('[data-watch]');
        if (shortcut) shortcut.addEventListener('click', function (event) {
          event.preventDefault();
          box.scrollIntoView({ block: 'center' });
          if (v.paused) play.click();
          v.focus({ preventScroll: true });
        });
        again.addEventListener('click', function () { v.currentTime = 0; start(); });
        v.addEventListener('timeupdate', function () {
          if (!v.duration) return;
          [25, 50, 75].forEach(function (q) {
            if (!sent[q] && v.currentTime / v.duration >= q / 100) {
              sent[q] = 1; track('film_progress', { percent: String(q) });
            }
          });
        });
        v.addEventListener('ended', function () {
          if (!sent[100]) { sent[100] = 1; track('film_progress', { percent: '100' }); }
          if (document.fullscreenElement && document.exitFullscreen) document.exitFullscreen().catch(function () {});
          if (v.webkitDisplayingFullscreen && v.webkitExitFullscreen) v.webkitExitFullscreen();
          v.controls = false; end.hidden = false;
          var link = end.querySelector('a'); if (link) link.focus({ preventScroll: true });
        });
      })();"""


def film(slug):
    paras = "".join(f"<p>{e(p)}</p>" for p in FILM["transcript"])
    return f"""<section class="section tone-paper" id="film"><div class="wrap">
  <div class="film-copy">
    <h2>One quote request, start to finish.</h2>
    <p class="big">Watch one request go from an email to a draft quote. The assistant matches items
    to your catalogue and flags the one that needs a person to check it.</p>
    <a class="link" href="{rel(slug, MATURITY_SLUG)}#check">Take the free 4S check&nbsp;<span class="arrow" aria-hidden="true"></span></a>
  </div>
  <div class="player">
  <div class="film" data-film>
    <video src="{rel(slug, FILM["src"])}" poster="{rel(slug, FILM["poster"])}" preload="none" playsinline
      width="1920" height="1080" aria-label="{e(FILM["name"])}"></video>
    <button class="film-play" type="button" aria-label="What we do · {FILM["length"]}, play the film">
      <span class="film-tri" aria-hidden="true"></span><span>What we do · {FILM["length"]}</span></button>
    <div class="film-end" hidden>
      <p class="film-end-h">Find the one workflow <span class="hl">worth starting with.</span></p>
      {contact("home-film-end")}
      <button class="film-again link" type="button">Watch again</button>
    </div>
  </div>
  <div class="film-foot">
    <details class="film-text"><summary>Read the transcript</summary>{paras}</details>
    <details class="film-text"><summary>Inspect the sample quote</summary>{hero_demo(slug)}</details>
  </div>
  <p class="film-note small muted">Captions are burned in. The narration, music and illustrations are AI-generated; the animation was built in code. The quote example uses invented data.</p>
  </div>
  <div class="film-call">{contact("home-film")}</div>
</div></section>
<script>
{FILM_JS}
</script>"""


def build_home():
    slug = ""
    main = f"""
<section class="studio">
  <div class="wrap">
    <div class="studio-copy">
      <h1>AI that takes<br />work <span>off your<br />team’s plate.</span></h1>
      <p>We build AI agents that handle paperwork, quotes, orders and follow-ups. Your team approves the decisions that matter.</p>
      <div class="actions">
        {contact("home")}
        {demo_button(slug, "quote-rfq-intake", "home-hero", "Try a walkthrough", "btn btn-line")}
        <a href="#film" class="watch" data-watch>
          <svg width="32" height="32" viewBox="0 0 32 32" aria-hidden="true">
            <circle cx="16" cy="16" r="15" fill="none" stroke="currentColor" stroke-width="1.5"/>
            <path d="M13 10.5 22 16l-9 5.5Z" fill="currentColor"/>
          </svg>Watch the film <span>1:20</span>
        </a>
      </div>
    </div>
    {art(slug, "machine", "A yellow paper processor sorts incoming documents for review.", eager=True)}
  </div>
</section>
{clients()}
{film(slug)}
{finder(slug, accent="")}

<section class="section tone-paper" id="proof"><div class="wrap">
  {sec_head_split("Start with one practical workflow.",
                  "Three workflows we build often, shown as concept demos with invented data. In each one the "
                  "assistant prepares the work and a person approves it.", accent="")}
  {proof_bento(slug)}
  {control_strip(slug)}
  {sec_foot("See all use cases", href="use-cases/")}
</div></section>
<section class="section tone-lime"><div class="wrap">
  <div class="split">
  <div class="frame frame-paper">{art(slug, "sprint", "Isometric illustration of a laptop prototype, a roadmap and a checklist")}</div>
  <div><h2>The Discovery <span class="hl">Sprint</span></h2>
  <p class="big">A short, paid sprint on one of your workflows. In 2–4 weeks you get a working prototype, a costed
  build plan and a clear go/no-go — before you commit to anything bigger.</p></div>
  </div>
  {sec_foot("How the sprint works", href="discovery-sprint/")}
</div></section>
<section class="section tone-paper"><div class="wrap">
  {sec_head_split("Built for businesses without an AI team.",
                  "Businesses where the same paperwork lands every day: quotes, orders, renewals and month-end. "
                  "Pick yours to see the workflows we'd start with.", accent="")}
  {rows(slug, [(p["slug"], p["nav"], p["lead"]) for p in PLAYS])}
  {sec_foot("Talk to us about your business", ref="home-who")}
</div></section>
<section class="section tone-lime" id="approach"><div class="wrap">
  {sec_head_split("Four stages, one workflow at a time.",
                  "We place each workflow at one of four stages, then pick the step that moves it to the next. "
                  "The 4S check tells you where yours is: eight questions, about two minutes.",
                  accent="")}
  {approach_4s(slug)}
  {sec_foot("Take the 4S check", href=MATURITY_SLUG + "#check", second=("services/", "Compare the five services"))}
</div></section>
<section class="section tone-paper"><div class="wrap">
  <div class="split">
  <div><h2>Worried about AI-powered attacks?</h2>
  <p class="big">{e(SECURITY["lead"])} A fixed-scope review of your internet-facing systems, email, cloud
  settings and the AI tools your team already uses.</p></div>
  <div class="frame">{art(slug, SECURITY["art"], SECURITY["alt"])}</div>
  </div>
  {sec_foot("How the security review works", href=SECURITY["slug"])}
</div></section>
<section class="section tone-lime"><div class="wrap">
  <div class="split">
  <div><h2>An AI studio for businesses without an AI team</h2></div>
  <div><p class="big">{BRAND} is an AI studio based in Ontario, Canada, working with small and mid-sized businesses
  across Canada and the US. We teach teams to run their own agents, build agents with them, or build and run them
  for you, always with your people approving the decisions that matter.</p></div>
  </div>
  {sec_foot("About " + BRAND, href="about/", second=(GUIDES_SLUG, "Read our guides"))}
</div></section>
<section class="section"><div class="wrap">{faq_html(FAQ_HOME)}</div></section>
{cta_band("home-band")}"""
    return page(slug, "AI Agents & Automation for Small Businesses",
                ORG["description"], main, ld=[faq_ld(FAQ_HOME), film_ld()], ref="home")


def build_services():
    slug = "services/"
    desc = ("Five ways to put AI to work: AI training, guided agent setup, custom AI development, "
            "a managed AI employee, or an AI engineering team instead of a hire.")
    main = f"""
{hero("Five ways to work with us", "From teaching your team to building and running it for you. "
      "Pick the level of help that fits — and change it as you go.", "services", "Services", slug=slug,
      accent="work with us")}
<section class="section"><div class="wrap">{section_head("At a glance", "The five services", intro=(
    "AI Training teaches your team; AI Agent Setup configures agents with you; AI Development builds a custom "
    "agent you own; an AI Employee is built and run for you for a monthly fee; an AI Team gives you engineering "
    "capacity instead of a hire. The usual first step is a Discovery Sprint."), accent="services")}{ladder(slug)}</div></section>
<section class="section tone-paper"><div class="wrap split">
  <div><p class="eyebrow">Also</p><h2>{e(SECURITY["nav"])}</h2><p class="big">{e(SECURITY["lead"])}</p>
  <a class="link" href="{rel(slug, SECURITY["slug"])}">How the security review works&nbsp;<span class="arrow" aria-hidden="true"></span></a></div>
  <div class="frame">{art(slug, SECURITY["art"], SECURITY["alt"])}</div>
</div></section>
<section class="section tone-lime"><div class="wrap split">
  <div>{section_head("Pricing", "How pricing works", intro=PRICING_SUMMARY, accent="pricing")}</div>
  <div class="panel"><ul class="ticks"><li><strong>Discovery call:</strong> free, with a memo of up to one page on where to start, and why</li>
  <li><strong>Discovery Sprint:</strong> a fixed fee agreed before it starts</li>{"".join(
      f'<li><strong>{e(t["nav"])}:</strong> {e(t["priced"][0].lower() + t["priced"][1:].rstrip("."))}</li>' for t in TIERS + [SECURITY])}</ul></div>
</div></section>
<section class="section"><div class="wrap narrow prose big"><h2>Who we work with</h2><p>{e(WHO_WE_SERVE)}</p></div></section>
{cta_band("services-band")}"""
    return page(slug, "AI Agent & Automation Services", desc, main, ref="services")


def build_tier(i):
    t = TIERS[i]
    slug = t["slug"]
    get = "".join(f"<li>{e(x)}</li>" for x in t["get"])
    how = "".join(f'<li><strong>{e(a)}</strong><span>{e(b)}</span></li>' for a, b in t["how"])
    nxt = ""
    if t["next"]:
        n = next(x for x in TIERS if x["slug"] == t["next"])
        nxt = f'<p class="more"><a class="link" href="{rel(slug, n["slug"])}">Need more? See {e(n["nav"])}&nbsp;<span class="arrow" aria-hidden="true"></span></a></p>'
    trust = ""
    if t.get("trust"):
        lis = "".join(f"<li>{e(x)}</li>" for x in t["trust"])
        trust = (f'<h2>Your data</h2><ul class="ticks">{lis}</ul><p><a class="link" '
                 f'href="{rel(slug, DATA_TRUST_SLUG)}">How we protect your data&nbsp;<span class="arrow" aria-hidden="true"></span></a></p>')
    grow = ""
    if t.get("apprentice"):
        lis = "".join(f'<li><strong>{e(a)}</strong><span>{e(b)}</span></li>' for a, b in APPRENTICE)
        grow = f'<h2>How your team takes over</h2><p>{e(APPRENTICE_LEAD)}</p><ol class="steps">{lis}</ol>'
    ref = slug.split("/")[1]
    main = f"""
{hero(t["title"], t["lead"], ref, f'Service 0{i + 1} · {t["tier"]}', slug=slug, img=t["art"],
      alt=f'Isometric illustration for {t["nav"]}')}
<section class="section tone-lime"><div class="wrap split">
  <div class="panel"><h2>Who it's for</h2><p class="big">{e(t["for"])}</p><h2>What you get</h2><ul class="ticks">{get}</ul><h2>How it's priced</h2><p class="big">{e(t["priced"])}</p>{trust}{nxt}</div>
  <div class="panel"><h2>How it works</h2><ol class="steps">{how}</ol>{grow}</div>
</div></section>
<section class="section"><div class="wrap">{faq_html(t["faq"])}</div></section>
<section class="section tone-lime"><div class="wrap">{section_head("All services", "Five ways to work with us", accent="work with us")}{ladder(slug, highlight=slug)}</div></section>
{cta_band(ref + "-band")}"""
    return page(slug, t["title"], t["description"], main,
                ld=[service_ld(slug, t["title"], t["description"]), faq_ld(t["faq"])], ref=ref)


def build_security():
    s = SECURITY
    slug = s["slug"]
    faq = [s["question"]] + s["faq"]
    checks = "".join(f'<li><strong>{e(a)}</strong><span>{e(b)}</span></li>' for a, b in s["checks"])
    get = "".join(f"<li>{e(x)}</li>" for x in s["get"])
    how = "".join(f'<li><strong>{e(a)}</strong><span>{e(b)}</span></li>' for a, b in s["how"])
    main = f"""
{hero(s["title"], s["lead"], s["ref"], f'Service · {s["tier"]}', slug=slug, img=s["art"], alt=s["alt"])}
{answer_first(s["question"])}
<section class="section tone-lime"><div class="wrap narrow prose big">
  <h2>Why now</h2>
  <p>AI has made it cheaper to find software flaws and quicker to exploit them, and phishing emails now read like
  they came from a colleague. Large companies have security teams to keep up. Most small businesses have an IT
  person, a provider, or nobody.</p>
  <p>The good news is that most breaches still start with a short list of basics. A review that checks those
  properly, and a plan to fix them in order, removes most of the easy ways in.</p>
</div></section>
<section class="section"><div class="wrap split">
  <div class="panel"><h2>What we check</h2><ol class="steps">{checks}</ol></div>
  <div class="panel"><h2>Who it's for</h2><p class="big">{e(s["for"])}</p><h2>What you get</h2><ul class="ticks">{get}</ul>
  <h2>How it's priced</h2><p class="big">{e(s["priced"])}</p></div>
</div></section>
<section class="section tone-lime"><div class="wrap split">
  <div class="panel"><h2>How it works</h2><ol class="steps">{how}</ol></div>
  <div class="panel"><h2>What stays with people</h2><ul class="ticks">
  <li>A senior engineer reviews every finding before you see it</li>
  <li>Nothing changes on your systems without your approval</li>
  <li>Your team or IT provider stays in charge of your systems; we work alongside them</li>
  <li>We tell you plainly when you need a specialist we're not, such as a formal penetration test or an
  incident response firm</li></ul>
  <p class="more"><a class="link" href="{rel(slug, EXPERIENCE_SLUG)}">Our security and privacy background&nbsp;<span class="arrow" aria-hidden="true"></span></a></p></div>
</div></section>
{faq_section(s["faq"])}
<section class="section tone-lime"><div class="wrap">{section_head("AI services", "Five ways to put AI to work", accent="put AI to work")}{ladder(slug)}</div></section>
{cta_band(s["ref"] + "-band")}"""
    return page(slug, s["title"], s["description"], main,
                ld=[service_ld(slug, s["title"], s["description"]), faq_ld(faq)], ref=s["ref"])


def check_questions():
    """Every use case and industry page leads with the question a buyer would type into an AI engine.
    _analytics/scripts/prompts-from-site.py reads it back from FAQPage to keep the answer-share probe in sync."""
    for x in USE_CASES + LANDINGS + PLAYS:
        q, a = x.get("question") or (None, None)
        assert q and q.endswith("?") and len(q) > 25 and a, f'{x["slug"]}: add "question": (buyer question, answer)'
    import library_seo as seo  # the same rule for every live library page, browse page and index
    missing = [f'CASES[{c["slug"]!r}]' for c in LIB["cases"] if c["own"] and c["slug"] not in seo.CASES]
    missing += [f"HUBS[{k!r}]" for k in LIB["hubs"] if k not in seo.HUBS]
    missing += [f"INDEXES[{k!r}]" for k in HUB_KINDS if k not in seo.INDEXES]
    if missing:
        raise SystemExit("add a title, question and answer in tools/library_seo.py for:\n  " + "\n  ".join(missing))


def play_example(slug, x):
    """Input + the firm's own rules = output, as a labelled concept example with invented data."""
    status = {"ok": "Ready", "check": "Check"}
    out = "".join(f'<tr><td>{e(a)}</td><td><span class="st st-{t}">{status[t]}</span> {e(b)}</td></tr>'
                  for a, b, t in x["out"][1])
    rules = "".join(f"<li>{e(r)}</li>" for r in x["rules"][1])
    return f"""<section class="section tone-lime"><div class="wrap">
{section_head("Concept example · invented data", x["title"], accent=x["accent"])}
<div class="sample sample-sum">
  <div class="panel"><p class="tag">{e(x["in"][0])}</p><pre>{e(x["in"][1])}</pre></div>
  <span class="sum" aria-hidden="true">+</span>
  <div class="panel"><p class="tag">{e(x["rules"][0])}</p><ul class="ticks">{rules}</ul></div>
  <span class="sum" aria-hidden="true">=</span>
  <div class="panel"><p class="tag">{e(x["out"][0])}</p><div class="tbl"><table><thead><tr><th scope="col">Document</th>
  <th scope="col">Status</th></tr></thead><tbody>{out}</tbody></table></div><p class="sum-note">{e(x["out"][2])}</p></div>
</div></div></section>"""


def build_problem_play(p):
    """Industry page led by the buyer's problems (2026-12-18): problem, example, more problems with a walkthrough
    each, what stays with people, how to start. Services and technology come last."""
    slug, ref = p["slug"], p["ref"]
    pages = {c["slug"]: c["page"] for c in LIB["cases"]}
    cards = "".join(
        f'<div class="card"><h3>{e(t)}</h3><p>{e(d)}</p><div class="card-links">'
        f'{demo_button(slug, case, f"{ref}-{case}", cls="btn btn-sm btn-ink")}'
        + (f'<a class="link" href="{rel(slug, pages[case])}">How it works</a>' if case in pages else "") + '</div></div>'
        for case, t, d in p["problems"])
    shown = {case for case, *_ in p["problems"]}
    rest = [c for c in LIB["cases"] if facet_link("industries", c["ind"], c) == slug and c["slug"] not in shown]
    more = ", ".join(f'<a class="link" href="{rel(slug, c["page"])}">{e(c["title"])}</a>' for c in rest)
    more = f'<p class="more">Also in the library: {more}</p>' if rest else ""
    people = "".join(f"<li>{e(x)}</li>" for x in p["people"])
    fig = checklist_figure(p.get("checklist") or next(u for u in LANDINGS if u["slug"] == p["checklist_from"])["checklist"])
    main = f"""
{hero(p["h1"], p["lead"], ref, "For " + p["nav"].replace("&", "and").lower(), slug=slug, accent=p["accent"],
      visual=fig, second=demo_button(slug, p["demo"], ref + "-hero"))}
{play_example(slug, p["example"])}
<section class="section"><div class="wrap">{section_head("Sound familiar?", "Pick the one that costs you the most time",
    "Each walkthrough takes you from the first document to the finished work, with invented data. No sign-up.",
    accent="most time")}
<div class="cards cards-problems">{cards}</div>{more}</div></section>
<section class="section tone-lime"><div class="wrap split">
  <div><h2>What stays with your people</h2><ul class="ticks">{people}</ul>
  <p><a class="link" href="{rel(slug, DATA_TRUST_SLUG)}">How we protect client data&nbsp;<span class="arrow" aria-hidden="true"></span></a></p></div>
  <div class="panel"><h2>How to start</h2><ul class="ticks">
    <li><strong>Now:</strong> click through a walkthrough.</li>
    <li><strong>Free:</strong> a discovery call, then a memo of up to one page on where we'd start, and why.</li>
    <li><strong>Then, if it makes sense:</strong> a paid <a class="link" href="{rel(slug, 'discovery-sprint/')}">Discovery
    Sprint</a>. A working prototype on your own documents in 2–4 weeks, and a clear go/no-go.</li></ul>
  <p>{contact(ref + "-start")}</p></div>
</div></section>
{answer_first(p["question"])}
{faq_section(p["faq"])}
{cta_band(ref + "-band")}"""
    return page(slug, p["title"], p["description"], main, ld=[faq_ld([p["question"]] + p["faq"])], ref=ref)


def build_play(p):
    if p.get("problems"):
        return build_problem_play(p)
    slug = p["slug"]
    body = "".join(f"<p>{e(x)}</p>" for x in p["body"])
    if p.get("guide"):
        g = next(x for x in GUIDES if x["slug"] == p["guide"])
        body += (f'<p><a class="link" href="{rel(slug, g["slug"])}">Read the {e(g.get("eyebrow", "guide").lower())}: '
                 f'{e(g["title"])}&nbsp;<span class="arrow" aria-hidden="true"></span></a></p>')
    moments = "".join(f'<div class="panel"><h2>{e(h)}</h2>{"".join(f"<p>{e(x)}</p>" for x in ps)}</div>'
                      for h, ps in p.get("moments", []))
    moments = f'<div class="wrap split moments">{moments}</div>' if moments else ""
    uses = ""
    if p.get("uses"):
        assert set(p["uses"]) <= {u["slug"] for u in LANDINGS + USE_CASES}, f'unknown use case in {slug}: {p["uses"]}'
        uses = (f'<section class="section tone-lime"><div class="wrap">'
                f'{section_head("Use cases", "What we usually build first", accent="build first")}'
                f'{use_case_cards(slug, only=p["uses"])}</div></section>')
    lib = [c for c in LIB["cases"] if facet_link("industries", c["ind"], c) == slug and c["page"] not in p.get("uses", [])]
    if lib:
        uses += (f'<section class="section"><div class="wrap">'
                 f'{section_head("More use cases", "Workflows we can automate for you", accent="for you")}'
                 f'{lib_cards(slug, lib)}</div></section>')
    main = f"""
{hero(p["title"], p["lead"], p["ref"], "Who we help", slug=slug, img=p["art"], alt=f'Isometric illustration for {p["nav"]}',
      second=demo_button(slug, p["demo"], p["ref"] + "-hero") if p.get("demo") else None)}
{answer_first(p["question"])}
<section class="section tone-lime"><div class="wrap narrow prose big">{body}</div>{moments}</section>
<section class="section"><div class="wrap">{section_head("Where to start", "A recommended starting point", accent="starting point")}{ladder(slug, only=p["tiers"])}
<p class="more"><a class="link" href="{rel(slug, 'services/')}">See all five services&nbsp;<span class="arrow" aria-hidden="true"></span></a></p></div></section>
{uses}
{faq_section(p.get("faq", []))}
{cta_band(p["ref"] + "-band")}"""
    return page(slug, p["title"], p["description"], main, ld=[faq_ld([p["question"]] + p.get("faq", []))],
                ref=p["ref"])


def use_case_cards(slug, exclude=None, only=None):
    """The featured use cases, or just the pages in `only`, which may include landings."""
    pool = USE_CASES if only is None else [u for u in LANDINGS + USE_CASES if u["slug"] in only]
    cards = "".join(
        f'<a class="card" href="{rel(slug, u["slug"])}"><span class="tag">Use case</span>'
        f'<h3>{e(u["nav"])}</h3><p>{e(u["lead"])}</p><span class="arrow" aria-hidden="true"></span></a>'
        for u in pool if u["slug"] != exclude)
    return f'<div class="cards cards-uc">{cards}</div>'


def build_use_cases():
    slug = "use-cases/"
    desc = ("AI agents for operations, sales and finance teams: RFQ and order intake, document intake, inbox "
            "triage, renewals, research, planning and financial reporting.")
    main = f"""
{hero("AI agents for operations, growth and finance teams", "Agents that do the reading, re-keying, tracking "
      "and reporting — so your people can spend their time on the decisions.", "use-cases",
      "Use cases", slug=slug, tone="lime", task=("#list", "Browse the use cases"))}
<section class="section" id="list"><div class="wrap">{section_head("Where most teams start", "The workflows most teams start with", intro=(
    "Each one is a repetitive workflow where an agent reads, drafts or reconciles, and a person approves "
    "anything that reaches a customer, a supplier or the books."), accent="start with")}{use_case_cards(slug)}
<p class="more">Every use case can be taught, set up with you, built, or built and run for you.
<a class="link" href="{rel(slug, 'services/')}">See the five ways to work with us&nbsp;<span class="arrow" aria-hidden="true"></span></a></p></div></section>
<section class="section tone-lime"><div class="wrap">{section_head("Browse", "Find yours by industry, business area, skill or type of work", accent="type of work")}
{browse_block(slug)}</div></section>
<section class="section" id="all"><div class="wrap">{section_head("The library", "Every use case, by industry", intro=(
    "Each page explains the workflow, what a person decides and what you end up with, and links to a "
    "clickable concept walkthrough with invented data."), accent="by industry")}{library_list(slug)}</div></section>
{cta_band("use-cases-band")}"""
    return page(slug, "AI Agent Use Cases", desc, main, ref="use-cases")


SAMPLE_STATUS = {"ok": "OK", "check": "Check", "bad": "Mismatch"}


def posting_block(slug, u):
    """'Sound familiar?': duties typical of the job posting for the role this agent covers (marblism pattern 4).
    Generic wording on purpose: never quote a prospect's real posting on the site."""
    if not u.get("posting"):
        return ""
    who, duties = u["posting"]
    lis = "".join(f"<li>{e(x)}</li>" for x in duties)
    return f"""<section class="section tone-lime"><div class="wrap split">
  <div><p class="eyebrow">Sound familiar?</p><h2>The job posting usually says</h2>
  <p class="big">Postings for {e(who)} often list duties like these.</p></div>
  <div class="panel"><ul class="ticks">{lis}</ul>
  <p>This agent takes on the repetitive part of that list. The judgment calls stay with your people.</p>
  <p><a class="link" href="{rel(slug, 'instead-of-hiring/')}">Hiring for this role? Read this first&nbsp;<span class="arrow" aria-hidden="true"></span></a></p></div>
</div></section>"""


def sample_block(u):
    """A labelled concept example: invented data and a pre-written result from the internal concept mocks
    (proof ladder rung 1, marblism pattern 3). Never call it a demo."""
    if not u.get("sample"):
        return ""
    s = u["sample"]
    title, kind, text = s["in"]
    head = "".join(f'<th scope="col">{e(h)}</th>' for h in s["head"])
    body = "".join(f'<tr>{"".join(f"<td>{e(c)}</td>" for c in cells)}'
                   f'<td><span class="st st-{status}">{SAMPLE_STATUS[status]}</span></td></tr>'
                   for *cells, status in s["rows"])
    flags = "".join(f"<li>{e(x)}</li>" for x in s["flags"])
    return f"""<section class="section"><div class="wrap">
{section_head("What it looks like", "A concept example", "Invented data and a pre-written result. Nothing here is "
              "connected to a real system, and no AI is running. The full walkthrough is linked below.",
              accent="concept example")}
<div class="sample">
  <div class="panel"><p class="tag">What comes in</p><h3>{e(title)}</h3><p class="muted small">{e(kind)}</p><pre>{e(text)}</pre></div>
  <div class="panel"><p class="tag">What the agent prepares</p><div class="tbl"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div></div>
  <div class="panel panel-lime"><p class="tag">What goes to a person</p><ul class="ticks flags">{flags}</ul><p>{e(s["draft"])}</p></div>
</div></div></section>"""


def demo_button(slug, case, location, label="Try the walkthrough", cls="btn btn-ghost"):
    """A walkthrough button for pages that aren't the case's own page (homepage, industry pages). Works for a case
    whose library wave isn't out yet, because the walkthrough itself is already live and noindex."""
    assert (ROOT / "demo" / case / "index.html").exists(), f"no walkthrough demo/{case}/"
    return walkthrough_link(slug, {"slug": case}, location, cls).replace("Open the walkthrough", e(label))


def walkthrough_link(slug, c, location, cls="btn btn-ink"):
    """The "Open the walkthrough" button. Walkthroughs are noindex: link them one at a time, never the gallery."""
    href = rel(slug, f"demo/{c['slug']}/")
    return (f'<a class="{cls}" href="{href}" data-umami-event="demo_open" '
            f'data-umami-event-location="{e(location)}">Open the walkthrough</a>')


def walkthrough_panel(slug, c, location):
    return f"""<div class="panel panel-lime"><h2>Try the concept walkthrough</h2>
  <p>A clickable walkthrough of this workflow with invented data and pre-written results. Nothing in it is connected
  to a real system, no AI runs, and nothing you add is uploaded.</p>
  <p>{walkthrough_link(slug, c, location)}</p></div>"""


def walkthrough_block(slug):
    c = next((c for c in LIB["cases"] if c["page"] == slug), None)
    if c is None:
        return ""
    return f"""<section class="section"><div class="wrap split">
  {walkthrough_panel(slug, c, "uc-" + c["slug"])}
  <div><h2>Related use cases</h2><div class="facets">{facet_chips(slug, c)}</div></div>
</div></section>"""


def guide_link(slug, u):
    """Text link from a use case to the guide named in its "guide" field."""
    if not u.get("guide"):
        return ""
    g = next(x for x in GUIDES if x["slug"] == u["guide"])
    return (f'<p><a class="link" href="{rel(slug, g["slug"])}">Guide: {e(g["title"])}&nbsp;'
            '<span class="arrow" aria-hidden="true"></span></a></p>')


def build_use_case(u):
    slug = u["slug"]
    does = "".join(f"<li>{e(x)}</li>" for x in u["does"])
    ref = "uc-" + slug.split("/")[1]
    eyebrow = f'Use case · {u["role"]}' if u.get("role") else "Use case"
    main = f"""
{hero(u["title"], u["lead"], ref, eyebrow, slug=slug, tone="lime")}
{answer_first(u["question"])}{posting_block(slug, u)}
<section class="section"><div class="wrap split">
  <div><h2>Who it's for</h2><p class="big">{e(u["for"])}</p><h2>What the agent does</h2><ul class="ticks">{does}</ul></div>
  <div class="panel panel-lime"><h2>What stays with your people</h2><p class="big">{e(u["people"])}</p>{guide_link(slug, u)}</div>
</div></section>{sample_block(u)}{walkthrough_block(slug)}
<section class="section tone-lime"><div class="wrap">{section_head("How to get it", "Pick the level of help that fits", accent="that fits")}{ladder(slug, only=u["tiers"])}</div></section>
{faq_section(u["faq"])}
<section class="section tone-lime"><div class="wrap">{section_head("More", "More use cases", accent="use cases")}{use_case_cards(slug, exclude=slug)}</div></section>
{cta_band(ref + "-band")}"""
    return page(slug, u["title"], u["description"], main,
                ld=[service_ld(slug, u["title"], u["description"]), faq_ld([u["question"]] + u["faq"])], ref=ref)


def checklist_figure(k):
    """Hero visual for a landing or industry page: a labelled concept checklist with invented data."""
    cols = k.get("cols", ("On last year's file", "This year"))
    rows_ = "".join(f'<tr><td>{e(item)}</td><td><span class="st st-{tone}">{e(status)}</span></td></tr>'
                    for item, status, tone in k["rows"])
    return f"""<div class="frame hero-demo-frame"><figure class="hero-demo">
  <figcaption class="hero-demo-top"><span class="tag">{e(k["title"])}</span><span class="demo-pill">Concept example · invented data</span></figcaption>
  <p class="muted small">{e(k["client"])}</p>
  <div class="tbl"><table><thead><tr><th scope="col">{e(cols[0])}</th><th scope="col">{e(cols[1])}</th></tr></thead>
  <tbody>{rows_}</tbody></table></div>
  <p class="hero-demo-flag"><strong>For a person:</strong> {e(k["flag"])}</p>
</figure></div>"""


def build_landing(u):
    slug = u["slug"]
    c = next(c for c in LIB["cases"] if c["page"] == slug)
    ref = "lp-" + c["slug"]  # its own prefix, so calls and walkthroughs from landings can be counted apart
    does = "".join(f"<li>{e(x)}</li>" for x in u["does"])
    staff = "".join(f"<li>{e(x)}</li>" for x in u["staff"])
    reminders = "".join(f'<div class="panel"><p class="tag">{e(tone)}</p><h3>{e(name)}</h3><pre>{e(text)}</pre></div>'
                        for name, tone, text in u["reminders"])
    proof = (f'<p class="more"><a class="link" href="{rel(slug, u["proof"])}">See one real AI run, mistakes included&nbsp;'
             '<span class="arrow" aria-hidden="true"></span></a></p>') if u.get("proof") else ""
    main = f"""
{hero(u["title"], u["lead"], ref, u["eyebrow"], slug=slug, tone="lime", visual=checklist_figure(u["checklist"]),
      second=walkthrough_link(slug, c, ref + "-hero", "btn btn-ghost"))}
{answer_first(u["question"])}
<section class="section"><div class="wrap">
{section_head("The reminder", "Drafted for you, sent by your staff", "Invented example. The wording, the timing and the "
              "number of reminders are yours to set.", accent="sent by your staff")}
<div class="sample sample-even">{reminders}
  <div class="panel panel-lime"><p class="tag">Your staff</p><h3>What stays with your people</h3><ul class="ticks">{staff}</ul></div>
</div>{proof}</div></section>
<section class="section tone-lime"><div class="wrap split">
  <div><h2>What the agent does</h2><ul class="ticks">{does}</ul>
  <p><a class="link" href="{rel(slug, 'security-and-privacy/')}">How we handle your data&nbsp;<span class="arrow" aria-hidden="true"></span></a></p></div>
  {walkthrough_panel(slug, c, ref + "-panel")}
</div></section>
{faq_section(u["faq"])}
<section class="section"><div class="wrap">{section_head("Browse", "Related use cases", accent="use cases")}
<div class="facets">{facet_chips(slug, c)}</div>{lib_cards(slug, related(c))}</div></section>
{cta_band(ref + "-band")}"""
    return page(slug, u["title"], u["description"], main, ref=ref,
                ld=[service_ld(slug, u["title"], u["description"]), faq_ld([u["question"]] + u["faq"])])


# --------------------------------------------------------------------------
# Use-case library (added 2026-11-25): one indexed page per demo case in tools/mocks/cases, plus browse hubs by
# industry, business area, skill and type of work (facets in tools/mocks/taxonomy.py). Pages use only the generic
# fields of a case (title, tagline, flow, process steps, send-back reasons, outputs, `next`). Document contents,
# company and person names stay inside the noindex walkthrough at /demo/<slug>/; check_library() enforces that.
# --------------------------------------------------------------------------
HUB_KINDS = {"industries": ("Industry", "By industry"), "functions": ("Business area", "By business area"),
             "skills": ("What the AI does", "By skill"), "tasks": ("Type of work", "By type of work")}
HUB_MIN = 3  # a hub needs at least this many use cases, or it isn't built (no thin pages)
# Industries that already have a hand-written "Who we help" page: that page is their landing, not a second hub.
INDUSTRY_LANDING = {"real_estate": "for/real-estate-brokerages/", "insurance": "for/insurance-brokers/", "accounting": "for/accountants-bookkeepers/",
                    "manufacturing": "for/machine-shops/", "distribution": "for/distributors-manufacturers/"}
PREFIX_LANDING = {"mtg-": "for/mortgage-brokers/"}
NO_INDUSTRY_HUB = {"core"}  # the nine site use cases are the featured list on /use-cases/
LIB = {}  # filled by load_library()
# Gradual launch (plan: career/_active/visionzlab-use-case-library-rollout-2026-11.md). Only industries in released
# waves get pages, hub listings and links; the rest stay as noindex walkthroughs until their wave. To release the
# next wave: check its gates in the plan, bump LIBRARY_RELEASED, build, push. Never lower it to roll back: that
# 404s indexed pages (see the plan's rollback section).
LIBRARY_WAVES = [
    ("Wave 1: industries with live conversations", ["core", "insurance", "accounting"]),
    ("Wave 2: back-office finance and industrial", ["finance_ops", "manufacturing", "distribution"]),
    ("Wave 3: real estate and food service", ["real_estate", "food"]),
    ("Wave 4: services, logistics, retail and property", ["field_service", "professional", "knowledge", "public_sector",
                                                          "logistics_3pl", "freight_customs", "retail", "hospitality",
                                                          "auto_dealers", "property_mgmt"]),
    ("Wave 5: primary industries, education and services", ["agriculture", "fuel_distribution", "education", "nonprofit",
                                                            "staffing", "agencies", "lending"]),
    ("Wave 6: regulated and technical industries", ["pharmacy", "med_device", "wealth", "msp", "saas", "environmental",
                                                    "beverage"]),
]
LIBRARY_RELEASED = 1  # number of waves live


def load_library():
    import importlib
    import pkgutil
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(ROOT / "tools" / "mocks"))
    import cases  # noqa: E402  (tools/mocks/cases)
    import taxonomy  # noqa: E402  (tools/mocks/taxonomy.py)
    inds, all_cases = {}, []
    for m in sorted(pkgutil.iter_modules(cases.__path__), key=lambda m: m.name):
        mod = importlib.import_module(f"cases.{m.name}")
        inds[m.name] = dict(mod.INDUSTRY, id=m.name)
        all_cases += [dict(c, ind=m.name) for c in mod.CASES]
    waves = [ind for _, inds_ in LIBRARY_WAVES for ind in inds_]
    if sorted(waves) != sorted(inds):  # inds keys are unique, so this also rejects duplicates
        dupes = sorted({w for w in waves if waves.count(w) > 1})
        raise SystemExit(f"LIBRARY_WAVES must list every industry exactly once: missing or unknown "
                         f"{sorted(set(inds) ^ set(waves))}, repeated {dupes}")
    live = {ind for _, inds_ in LIBRARY_WAVES[:LIBRARY_RELEASED] for ind in inds_}
    all_cases = [c for c in all_cases if c["ind"] in live]
    site = {u["slug"] for u in USE_CASES + LANDINGS}
    for c in all_cases:
        c["page"] = f"use-cases/{c['slug']}/"
        c["own"] = c["page"] not in site  # False for the hand-written use cases and landings
        f = taxonomy.MAP[c["slug"]]
        c["facets"] = {"industries": [c["ind"]], "functions": f["fn"], "skills": f["skills"], "tasks": f["tasks"]}
    vocab = {"industries": {k: dict(name=v["name"], **taxonomy.INDUSTRY_SEO[k]) for k, v in inds.items()},
             "functions": taxonomy.FUNCTIONS, "skills": taxonomy.SKILLS, "tasks": taxonomy.TASKS}
    hubs = {}
    for kind in HUB_KINDS:
        for fid in vocab[kind]:
            if kind == "industries" and (fid in NO_INDUSTRY_HUB or fid in INDUSTRY_LANDING):
                continue
            members = [c for c in all_cases if fid in c["facets"][kind]]
            if len(members) >= HUB_MIN:
                hubs[(kind, fid)] = members
    order = {k: (v.get("order", 50), v["name"]) for k, v in inds.items()}
    all_cases.sort(key=lambda c: order[c["ind"]])
    inds = {k: v for k, v in inds.items() if k in live}
    LIB.update(cases=all_cases, inds=inds, vocab=vocab, hubs=hubs, order=order)


def hub_slug(kind, fid):
    return f"use-cases/{kind}/{fid}/"


def facet_link(kind, fid, c=None):
    """Where a facet chip points: the hub, the industry's own landing page, or nowhere (None)."""
    if kind == "industries":
        if c is not None:
            for pre, target in PREFIX_LANDING.items():
                if c["slug"].startswith(pre):
                    return target
        if fid in INDUSTRY_LANDING:
            return INDUSTRY_LANDING[fid]
    return hub_slug(kind, fid) if (kind, fid) in LIB["hubs"] else None


def hub_title(kind, fid):
    v = LIB["vocab"][kind][fid]
    if kind == "industries":
        return f"AI Use Cases for {v['audience'][0].upper()}{v['audience'][1:]}"
    if kind == "functions":
        return f"AI Use Cases in {v['name']}"
    if kind == "skills":
        return f"AI Agents for {v['name']}"
    return f"AI for {v['name']}"


def lib_seo(c):
    """(title, question, answer) for a generated library page."""
    import library_seo
    return library_seo.CASES[c["slug"]]


def lead_and_rule(text):
    """Split a browse page's intro into what the agent does (the hero lead) and its last sentence, which always says
    what stays with a person. Answer engines lift the first paragraph, so it stays short."""
    cut = text.rindex(". ") + 1
    return text[:cut], text[cut:].strip()


def describe(text, lo=70, hi=158):
    """Meta description: as many whole sentences as fit; shortened with an ellipsis only if none does."""
    ends = [m.end() for m in re.finditer(r"[.?!](?= |$)", text) if lo <= m.end() <= hi]
    return text[:ends[-1]] if ends else clip(text, hi)


def clip(text, n=158):
    return text if len(text) <= n else text[: text.rfind(" ", 0, n - 1)].rstrip(",;:") + "…"


def lib_cards(slug, cs):
    cards = "".join(f'<a class="card" href="{rel(slug, c["page"])}"><span class="tag">{e(LIB["inds"][c["ind"]]["name"])}</span>'
                    f'<h3>{e(c["title"])}</h3><p>{e(clip(c["tagline"], 140))}</p><span class="arrow" aria-hidden="true"></span></a>' for c in cs)
    return f'<div class="cards cards-uc">{cards}</div>'


def facet_chips(slug, c):
    groups = []
    for kind, (label, _) in HUB_KINDS.items():
        links = []
        for fid in c["facets"][kind]:
            target = facet_link(kind, fid, c)
            name = LIB["vocab"][kind][fid]["name"]
            if target:
                links.append(f'<a class="facet" href="{rel(slug, target)}">{e(name)}</a>')
        if links:
            groups.append(f'<div class="facet-row"><span class="muted small">{e(label)}</span>{"".join(links)}</div>')
    return "".join(groups)


def related(c, n=6):
    def score(o):
        return sum(len(set(c["facets"][k]) & set(o["facets"][k])) for k in ("skills", "tasks", "functions")) + \
               (1.5 if o["ind"] == c["ind"] else 0)
    others = sorted((o for o in LIB["cases"] if o["slug"] != c["slug"]), key=lambda o: -score(o))
    return others[:n]


OUTPUT_TEXT = {
    "draft": "Drafts written in your voice, ready for a person to edit and send",
    "calendar": "A schedule of what is due next, with reminders",
    "ask": "Answers to follow-up questions, each linked to the document it came from",
    "compare": "A side-by-side comparison with every difference marked",
    "exceptions": "A short list of exceptions for your team to decide, each with the reason",
    "feed": "A running log of what changed and where it was seen",
}


def lib_outputs(c):
    out = [c["flow"]["end"]]
    for st in c["stages"]:
        t = st["type"]
        if t == "write":
            system = re.sub(r"\s*\(.*?\)", "", st["system"]).strip()
            if system[:2] != system[:2].upper():  # lower-case the first letter unless it starts an acronym
                system = system[0].lower() + system[1:]
            out.append(f"Approved records saved in your {system}")
        elif t == "report":
            doc = (st.get("format") or "report").lower()
            out.append(f"{'An' if doc[0] in 'aeiou' else 'A'} {doc} you can read, print or share")
        elif t in OUTPUT_TEXT:
            out.append(OUTPUT_TEXT[t])
    seen, uniq = set(), []
    for x in out:
        if x.lower() not in seen:
            seen.add(x.lower())
            uniq.append(x)
    return uniq


def process_steps(c):
    """(label, detail) for each step of the case's process stage."""
    for st in c["stages"]:
        if st["type"] == "process" and st.get("steps"):
            return [step[:2] for step in st["steps"]]
    return []


def review_reasons(c):
    """The send-back reasons offered in the case's first review stage."""
    rv = next((st for st in c["stages"] if st["type"] == "review"), {})
    return rv.get("reasons") or []


def build_lib_case(c):
    slug = c["page"]
    ref = "ucl-" + c["slug"]
    ind = LIB["inds"][c["ind"]]
    title, *qa = lib_seo(c)
    fl = c["flow"]
    flow = "".join(f"<li><strong>{e(h)}</strong>{e(t)}</li>" for h, t in
                   (("It starts with", fl["start"]), ("The AI agent", fl["agent"]),
                    ("Your team", fl["person"]), ("It ends with", fl["end"])))
    steps = "".join(f"<li><strong>{e(a)}</strong> {e(b)}</li>" if b else f"<li>{e(a)}</li>" for a, b in process_steps(c))
    reasons = review_reasons(c)
    reasons_html = (f'<p>Anything can be sent back with a reason, for example:</p>'
                    f'<ul class="ticks">{"".join(f"<li>{e(r)}</li>" for r in reasons)}</ul>') if reasons else ""
    role = c["persona"].get("role")
    who = f'<p class="big">Built around the person who does this work today: <strong>{e(role)}</strong>.</p>' if role else ""
    outputs = "".join(f"<li>{e(x)}</li>" for x in lib_outputs(c))
    nxt = "".join(f"<li>{e(x)}</li>" for x in c.get("next", []))
    main = f"""
{hero(title, c["tagline"], ref, f"Use case · {ind['name']}", slug=slug, tone="lime")}
{answer_first(qa)}
<section class="section"><div class="wrap split">
  <div><h2>How it works</h2><ol class="steps">{flow}</ol></div>
  <div><h2>What the agent does, step by step</h2>{f'<ul class="ticks">{steps}</ul>' if steps else f'<p class="big">{e(fl["agent"])}</p>'}</div>
</div></section>
<section class="section tone-lime"><div class="wrap split">
  <div><h2>What stays with your people</h2><p class="big">{e(fl["person"])}</p>{reasons_html}</div>
  <div class="panel"><h2>What you end up with</h2><ul class="ticks">{outputs}</ul>{who}</div>
</div></section>
<section class="section"><div class="wrap split">
  <div><h2>In a real setup</h2><ul class="ticks">{nxt}</ul>
  <p><a class="link" href="{rel(slug, 'security-and-privacy/')}">How we handle your data&nbsp;<span class="arrow" aria-hidden="true"></span></a></p></div>
  {walkthrough_panel(slug, c, ref)}
</div></section>
<section class="section"><div class="wrap">{section_head("Browse", "Related use cases", accent="use cases")}
<div class="facets">{facet_chips(slug, c)}</div>{lib_cards(slug, related(c))}</div></section>
{cta_band(ref + "-band")}"""
    desc = describe(c["tagline"])
    return page(slug, title, desc, main, ld=[service_ld(slug, title, desc), faq_ld([qa])], ref=ref), title, desc


def build_hub(kind, fid):
    import library_seo
    slug = hub_slug(kind, fid)
    v = LIB["vocab"][kind][fid]
    members = LIB["hubs"][(kind, fid)]
    title = hub_title(kind, fid)
    ref = f"hub-{kind}-{fid}"
    lead, rule = lead_and_rule(v["intro"])
    qa = library_seo.HUBS[(kind, fid)]
    # Other hubs that share the most use cases with this one: the cross-links between entry points.
    near = {}
    for c in members:
        for k2 in HUB_KINDS:
            for f2 in c["facets"][k2]:
                if (k2, f2) != (kind, fid) and (k2, f2) in LIB["hubs"]:
                    near[(k2, f2)] = near.get((k2, f2), 0) + 1
    near = sorted(near, key=lambda x: -near[x])[:10]
    chips = "".join(f'<a class="facet" href="{rel(slug, hub_slug(k2, f2))}">{e(LIB["vocab"][k2][f2]["name"])}</a>' for k2, f2 in near)
    main = f"""
{hero(title, lead, ref, f"Use cases · {HUB_KINDS[kind][0]}", slug=slug, tone="lime", task=("#list", "See the use cases"))}
<section class="section" id="list"><div class="wrap">{section_head(HUB_KINDS[kind][0], v["name"], intro=rule)}{lib_cards(slug, members)}
{f'<div class="facets"><div class="facet-row"><span class="muted small">Related</span>{chips}</div></div>' if chips else ''}
<p class="more"><a class="link" href="{rel(slug, 'use-cases/')}">All use cases&nbsp;<span class="arrow" aria-hidden="true"></span></a></p></div></section>
{answer_first(qa)}
{cta_band(ref + "-band")}"""
    desc = describe(v["intro"])
    ld = [collection_ld(slug, title, [(c["page"], lib_name(c)) for c in members]), faq_ld([qa])]
    return page(slug, title, desc, main, ld=ld, ref=ref), title, desc


def lib_name(c):
    return lib_seo(c)[0] if c["own"] else c["title"]


def collection_ld(slug, name, items):
    """CollectionPage listing the pages a browse page links to, in order."""
    return {"@type": "CollectionPage", "@id": url(slug) + "#page", "url": url(slug), "name": name,
            "isPartOf": {"@id": WEBSITE_ID}, "mainEntity": {"@type": "ItemList", "itemListElement": [
                {"@type": "ListItem", "position": i + 1, "name": n, "url": url(s)} for i, (s, n) in enumerate(items)]}}


def build_hub_index(kind):
    import library_seo
    slug = f"use-cases/{kind}/"
    browse = HUB_KINDS[kind][1]
    items =[(hub_slug(k, f), LIB["vocab"][k][f]["name"], f'{len(m)} use cases. {clip(LIB["vocab"][k][f]["intro"], 120)}')
             for (k, f), m in LIB["hubs"].items() if k == kind]
    if kind == "industries":
        for fid, target in INDUSTRY_LANDING.items():
            if fid in LIB["inds"]:
                items.append((target, LIB["inds"][fid]["name"], next(p["lead"] for p in PLAYS if p["slug"] == target)))
        items.sort(key=lambda x: x[1])
    # An industry with its own landing page has no hub, so its use cases are listed here.
    by_industry = "".join(
        f'<h2>{e(LIB["inds"][fid]["name"])} use cases</h2>'
        f'{lib_cards(slug, [c for c in LIB["cases"] if c["ind"] == fid])}'
        for fid in INDUSTRY_LANDING if fid in LIB["inds"]) if kind == "industries" else ""
    qa = library_seo.INDEXES[kind]
    title = "AI Use Cases by " + browse[3:].title().replace(" Of ", " of ")
    desc = f"Browse AI agent use cases {browse.lower()}: each page explains the workflow, what a person decides and what you end up with."
    main = f"""
{hero(title, desc, "hubs-" + kind, "Use cases", slug=slug, tone="lime", task=("#list", "Browse"))}
<section class="section" id="list"><div class="wrap">{rows(slug, items, heading="h2")}{by_industry}
<p class="more"><a class="link" href="{rel(slug, 'use-cases/')}">All use cases&nbsp;<span class="arrow" aria-hidden="true"></span></a></p></div></section>
{answer_first(qa)}
{cta_band("hubs-" + kind + "-band")}"""
    ld = [collection_ld(slug, title, [(s, n) for s, n, _ in items]), faq_ld([qa])]
    return page(slug, title, desc, main, ld=ld, ref="hubs-" + kind), title, desc


def browse_block(slug):
    blocks = []
    for kind, (label, _) in HUB_KINDS.items():
        links = []
        for (k, f), m in LIB["hubs"].items():
            if k == kind:
                links.append((LIB["vocab"][k][f]["name"], hub_slug(k, f), len(m)))
        if kind == "industries":
            for fid, target in INDUSTRY_LANDING.items():
                if fid in LIB["inds"]:
                    links.append((LIB["inds"][fid]["name"], target, None))
        links.sort()
        chips = "".join(f'<a class="facet" href="{rel(slug, t)}">{e(n)}{f" <span>{c}</span>" if c else ""}</a>' for n, t, c in links)
        blocks.append(f'<div class="facet-row"><a class="muted small" href="{rel(slug, f"use-cases/{kind}/")}">{e(label)}</a>{chips}</div>')
    return f'<div class="facets browse">{"".join(blocks)}</div>'


def library_list(slug):
    out = []
    for ind_id, ind in sorted(LIB["inds"].items(), key=lambda x: LIB["order"][x[0]]):
        cs = [c for c in LIB["cases"] if c["ind"] == ind_id]
        target = facet_link("industries", ind_id)
        head = f'<a href="{rel(slug, target)}">{e(ind["name"])}</a>' if target else e(ind["name"])
        lis = "".join(f'<li><a href="{rel(slug, c["page"])}">{e(c["title"])}</a></li>' for c in cs)
        out.append(f'<div class="lib-group"><h3>{head}</h3><ul>{lis}</ul></div>')
    return f'<div class="lib-list">{"".join(out)}</div>'


LEAK_ALLOW = {"Winter LTO"}  # generic phrases the proper-name heuristic catches; review before adding one
# Amounts, percentages, dates and counts from a demo's invented batch ("Below your $50,000 minimum", "412 lines").
# On an indexed page they read as facts about the reader's business. Write the rule instead ("the minimum you set").
DEMO_FIGURE = re.compile(
    r"\$\d|\d%|\bno\. ?\d|\bweek \d|\bv\d|\b20\d\d\b|^\d[\d,]* [a-z]|\b\d+(?:\.\d+)?x\b"
    r"|\b\d{1,2} (?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"
    r"|\b(?:January|February|March|April|June|July|August|September|October|November|December)\b")


def check_library(built):
    """Fail the build if a library page leaks a case's invented names or figures, or its walkthrough is missing."""
    names_by_page, figures = {}, []
    for c in (c for c in LIB["cases"] if c["own"]):  # hand-written pages carry their own labelled concept example
        copy = [c["title"], c["tagline"], *c["flow"].values(), *c.get("next", []), *lib_outputs(c), *review_reasons(c),
                *(x for step in process_steps(c) for x in step if x)]
        figures += [f"  {c['slug']}: {t}" for t in dict.fromkeys(copy) if DEMO_FIGURE.search(t)]
        names = {c["persona"]["name"]}
        for d in c["docs"]:  # proper names in document labels: two or more capitalised words, e.g. "Lakeshore Mechanical"
            for part in re.split(r"\s*[·:,(/]\s*|\s+-\s+", d.get("label", "")):
                if sum(w[:1].isupper() for w in part.split()) >= 2:
                    names.add(part.strip())
        names_by_page[c["page"]] = {n for n in names if len(n) > 3}
    if figures:
        raise SystemExit("demo figures on indexed pages; reword them in tools/mocks/cases:\n" + "\n".join(figures))
    for slug, body in built.items():
        main = body.split('<main id="main-content"', 1)[1].split("</main>", 1)[0]
        for n in names_by_page.get(slug, ()):
            if n in main and n not in LEAK_ALLOW:
                raise SystemExit(f"{slug}: case name {n!r} leaked into an indexed page")
    for c in LIB["cases"]:
        if not (ROOT / "demo" / c["slug"] / "index.html").exists():
            raise SystemExit(f"missing walkthrough demo/{c['slug']}/ (run tools/mocks/build.py first)")


def build_sprint():
    slug = "discovery-sprint/"
    desc = ("A short, paid AI discovery sprint on one workflow: a working prototype, a costed build plan "
            "and a clear go/no-go in 2–4 weeks.")
    steps = [("Free discovery call", "A 60–90 minute conversation about your work, then a memo of up to one "
              "page on the workflow we'd start with, and why. Both are free."),
             ("Sprint kickoff", "We agree one workflow, the success measure, and access to what we need."),
             ("Prototype", "We build a working prototype on your real process."),
             ("Plan and decision", "You get a costed build plan and our honest go/no-go recommendation.")]
    how = "".join(f'<li><strong>{e(a)}</strong><span>{e(b)}</span></li>' for a, b in steps)
    main = f"""
{hero("The Discovery Sprint", "One workflow. Two to four weeks. A working prototype, a costed build plan "
      "and a clear go/no-go — before you commit to anything bigger.", "sprint", "Start here", slug=slug,
      img="sprint", alt="Isometric illustration of a laptop prototype, a roadmap and a checklist", accent="Sprint",
      second=(MATURITY_SLUG, "Not sure? Take the 4S check"))}
<section class="section tone-lime"><div class="wrap split">
  <div class="panel"><h2>What you walk away with</h2><ul class="ticks">
    <li>A working prototype on your own process</li>
    <li>A success measure we agree at kickoff and check on your own documents</li>
    <li>A costed, phased build plan, including what your team would need to run it</li>
    <li>A clear go/no-go, with the reasons</li><li>A view of the risks and what would need to be true</li></ul></div>
  <div class="panel"><h2>How it works</h2><ol class="steps">{how}</ol></div>
</div></section>
<section class="section"><div class="wrap">{faq_html(FAQ_SPRINT)}</div></section>
<section class="section tone-lime"><div class="wrap">{section_head("After the sprint", "Build it yourselves, or pick the help that fits", accent="the help that fits")}{ladder(slug, only=[0, 2, 3, 4])}</div></section>
{cta_band("sprint-band")}"""
    return page(slug, "AI Discovery Sprint", desc, main,
                ld=[service_ld(slug, "AI Discovery Sprint", desc), faq_ld(FAQ_SPRINT)], ref="sprint")


def stage_cards(slug):
    cards = "".join(
        f'<a class="card" href="{rel(slug, MATURITY_SLUG)}#{s["code"].lower()}"><span class="num">{s["code"]}</span>'
        f'<span class="tag">{e(s["question"])}</span><h3>{e(s["name"])}</h3><p>{e(s["here"])}</p>'
        f'<span class="arrow" aria-hidden="true"></span></a>' for s in STAGES)
    return f'<div class="cards cards-4">{cards}</div>'


MATURITY_JS = """      (function () {
        // First unticked box decides the stage (two boxes per stage); a tick after it means a skipped stage.
        var form = document.getElementById('check-form');
        form.addEventListener('submit', function (ev) {
          ev.preventDefault();
          var boxes = Array.prototype.slice.call(form.querySelectorAll('input[type=checkbox]'));
          var first = boxes.findIndex(function (b) { return !b.checked; });
          var stage = first < 0 ? boxes.length / 2 : Math.floor(first / 2);
          var skipped = first >= 0 && boxes.slice(first).some(function (b) { return b.checked; });
          document.querySelectorAll('[data-result]').forEach(function (el) {
            el.hidden = Number(el.getAttribute('data-result')) !== stage;
          });
          document.getElementById('check-skip').hidden = !skipped;
          var out = document.getElementById('check-result');
          out.hidden = false;
          var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
          out.scrollIntoView({ behavior: reduce ? 'auto' : 'smooth', block: 'start' });
          var heading = out.querySelector('[data-result]:not([hidden]) h3');
          if (heading) { heading.setAttribute('tabindex', '-1'); heading.focus({ preventScroll: true }); }
          if (window.umami && typeof window.umami.track === 'function') {
            try { window.umami.track('maturity_result', { stage: String(stage + 1), skipped: skipped }); } catch (_) {}
          }
        });
      })();"""


def build_maturity():
    slug = MATURITY_SLUG
    desc = ("The 4S check: where is your business with AI? Eight yes-or-no questions place one workflow at "
            "Strategy, Solution, Scale or Sustain, and show the next step.")
    tiers = {t["slug"]: t["nav"] for t in TIERS}

    def label(target):
        if target == "discovery-sprint/":
            return "How the Discovery Sprint works"
        return f'See {tiers[target]}'  # KeyError on an unknown target: fail the build, don't mislabel

    def heading(stage):
        return stage["name"] if stage is PAST_S4 else f'{stage["code"]} {stage["name"]}'

    stages = "".join(
        f'<div class="card" id="{s["code"].lower()}"><span class="num">{s["code"]}</span>'
        f'<span class="tag">{e(s["question"])}</span><h3>{e(s["name"])}</h3>'
        f'<p><strong>You\'re here if:</strong> {e(s["here"])}</p>'
        f'<p><strong>What helps next:</strong> {e(s["next"])}</p>'
        f'<a class="link" href="{rel(slug, s["link"])}">{e(label(s["link"]))}&nbsp;<span class="arrow" aria-hidden="true"></span></a></div>' for s in STAGES)
    questions = [(s, text) for s in STAGES for text in s["checks"]]
    checks = "".join(
        f'<label><input type="checkbox" name="q{n}" /><span><span class="tag">{s["code"]} '
        f'{e(s["name"])}</span>{e(text)}</span></label>' for n, (s, text) in enumerate(questions, 1))
    results = "".join(
        f'<div data-result="{i}" hidden><p class="eyebrow">Your stage</p>'
        f'<h3>{e(heading(s))}</h3><p class="big">{e(s["here"])}</p>'
        f'<p class="big"><strong>What helps next:</strong> {e(s["next"])}</p>'
        f'<div class="actions">{contact("maturity-" + s["code"].lower(), "Talk it through with us")}'
        f'<a class="btn btn-ghost" href="{rel(slug, s["link"])}">{e(label(s["link"]))}</a></div></div>'
        for i, s in enumerate(STAGES + [PAST_S4]))
    main = f"""
{hero("Where is your business with AI?", "The 4S check: four stages, eight yes-or-no questions, about two minutes. "
      "It shows where you are on one piece of work, and the one step that moves you forward.", "maturity",
      "The 4S check", slug=slug, img="lab", alt="Isometric illustration of a small AI studio workspace",
      accent="with AI?", task=("#check", "Take the check"))}
<section class="section tone-lime"><div class="wrap">
  {section_head("Four stages", "Strategy, Solution, Scale, Sustain",
                "Each stage answers one question, and each depends on the one before.", accent="Sustain")}
  <div class="cards cards-4">{stages}</div>
</div></section>
<section class="section"><div class="wrap narrow prose big">
  <h2>Why the order <span class="hl">matters</span></h2>
  <p>A tool bought before anyone chose the work. A pilot nobody measured. An automation that one person set up and
  nobody looks after. Each is a skipped stage, and a skipped stage is where AI projects stall.</p>
  <p>So the check looks for the first gap, not the most advanced thing you've tried. Close that gap and the next
  stage gets much easier.</p>
</div></section>
<section class="section tone-lime" id="check"><div class="wrap narrow">
  {section_head("Take the check", "Pick one piece of work.", "Think of the work you'd most like AI to help with. "
                "Tick each statement that's true for it today. If it's only partly true, leave it unticked.",
                accent="one piece of work.")}
  <form class="panel check" id="check-form">{checks}
    <div class="actions"><button class="btn btn-ink" type="submit">See where you are</button></div>
    <noscript><p class="muted">Your stage is the first statement you left unticked: statements 1–2 are Strategy,
    3–4 Solution, 5–6 Scale and 7–8 Sustain. All ticked means that work is past stage four.</p></noscript>
  </form>
  <div class="panel result" id="check-result" hidden>
    <p class="skip" id="check-skip" hidden>You ticked a later statement but not an earlier one. That usually means
    a stage was skipped, and it's the first thing to fix.</p>
    {results}
  </div>
</div></section>
<section class="section"><div class="wrap">{faq_html(FAQ_MATURITY)}</div></section>
{cta_band("maturity-band")}
<script>
{MATURITY_JS}
</script>"""
    return page(slug, "The 4S Check: Where Is Your Business With AI?", desc, main, ld=[faq_ld(FAQ_MATURITY)],
                ref="maturity")


def build_about():
    slug = "about/"
    desc = ("VisionzLab is an AI studio that helps small and mid-sized businesses put AI agents to work, "
            "with senior architects and an AI-first way of building.")
    principles = [("Senior people", "Architects with more than two decades of software and architecture experience, "
                   "who have shipped production AI systems."),
                  ("AI-first delivery", "We build with AI ourselves, so small projects stay small and larger ones move fast."),
                  ("People stay in charge", "Approval steps, audit trails and clear limits on what an agent may do are "
                   "part of every build."),
                  ("Honest scoping", "Fixed prices where the scope is clear, and a plain answer when AI isn't the right tool.")]
    cards = "".join(f'<div class="card card-static"><span class="num">0{i + 1}</span><h3>{e(a)}</h3><p>{e(b)}</p></div>'
                    for i, (a, b) in enumerate(principles))
    main = f"""
{hero("About VisionzLab", "We help businesses without an AI team put AI to work — practically, "
      "safely, and at a size that makes sense for them.", "about", "About", slug=slug, img="lab",
      alt="Isometric illustration of a small AI studio workspace", accent="VisionzLab")}
<section class="section tone-lime"><div class="wrap narrow prose big">
  <h2>What we believe</h2>
  <p>Most businesses don't need an AI strategy. They need specific work taken off their team's plate, by
  something they can trust and understand.</p>
  <p>So we meet clients where they are. Some want to learn to do it themselves. Some want it built.
  Some want it built and looked after. We're comfortable with all three, and we'd rather start small
  and earn the next project than sell something too big.</p>
</div></section>
<section class="section"><div class="wrap">{section_head("How we work", "Four things we hold to", accent="hold to")}
<div class="cards cards-uc">{cards}</div>
<p class="more"><a class="link" href="{rel(slug, EXPERIENCE_SLUG)}">See what our team has built&nbsp;<span class="arrow" aria-hidden="true"></span></a></p></div></section>
<section class="section tone-lime"><div class="wrap split">
  <div><h2>Where we work</h2><p class="big">We're based in Ontario, Canada, and work with businesses across Canada and
  the United States, online or on site.</p></div>
  <div><h2>Who you'll talk to</h2><p class="big">Every engagement starts with our business development lead, and
  every build is led by our founder.</p>
  <p>{OUTREACH_NOTE}</p>
  <div class="actions"><a class="btn btn-ink" href="{rel(slug, ASAL['slug'])}">Meet our VP of Business Development&nbsp;<span class="arrow" aria-hidden="true"></span></a>
  <a class="btn" href="{rel(slug, FRANK['slug'])}">Meet our founder&nbsp;<span class="arrow" aria-hidden="true"></span></a></div></div>
</div></section>
{cta_band("about-band")}"""
    return page(slug, "About", desc, main, ref="about")


def build_experience():
    slug = EXPERIENCE_SLUG
    desc = ("The experience behind VisionzLab: AI systems and software our team built at other companies, "
            "and how we earn trust before we have case studies of our own.")
    labels = [("work", "The work"), ("built", "What was built"), ("outcome", "The outcome")]
    cards = "".join(
        f'<article class="card card-static proof"><span class="tag">{e(x["tag"])}</span><h3>{e(x["title"])}</h3>'
        f'<dl>{"".join(f"<dt>{e(n)}</dt><dd>{e(x[k])}</dd>" for k, n in labels)}</dl></article>'
        for x in EXPERIENCE)
    trust = "".join(f'<div class="card card-static"><span class="num">0{i + 1}</span><h3>{e(a)}</h3><p>{e(b)}</p></div>'
                    for i, (a, b) in enumerate(TRUST))
    main = f"""
{hero("What our team has built", "VisionzLab's AI practice is new, so this page is about the people. Our team "
      "spent more than twenty years building production software for large enterprises and "
      "startups, the last four of them building production AI systems.", "experience", "Our experience",
      slug=slug, img="build", alt="Isometric illustration of an AI system being assembled", accent="has built",
      second=(FRANK["slug"], "Meet our founder"))}
<section class="section tone-lime"><div class="wrap">
  {section_head("At other companies", "Experience behind the work", f"{NUM_WORDS[len(EXPERIENCE)]} examples from roles our founder held at other "
                "companies, at the level of his public record. Most of the organisations appear on our homepage and on his page.",
                accent="the work")}
  <div class="cards cards-2">{cards}</div>
</div></section>
<section class="section"><div class="wrap split">
  <div><h2>Our own case studies are <span class="hl">coming</span></h2>
  <p class="big">VisionzLab doesn't have client case studies of its own yet, and we won't borrow anyone else's.
  As our engagements complete, we'll add them here, with each client's permission and with results measured on
  their own work.</p></div>
  <div class="panel panel-lime"><h2>Until then</h2><p class="big">Test us on your own work. A Discovery Sprint gives
  you a working prototype and a clear go/no-go in two to four weeks.</p>
  <div class="actions"><a class="btn btn-ink" href="{rel(slug, 'discovery-sprint/')}">How the sprint works&nbsp;<span class="arrow" aria-hidden="true"></span></a></div></div>
</div></section>
<section class="section tone-lime"><div class="wrap">
  {section_head("How we work", "What you can hold us to", accent="hold us to")}
  <div class="cards cards-4">{trust}</div>
</div></section>
<section class="section"><div class="wrap">{faq_html(FAQ_EXPERIENCE)}</div></section>
{cta_band("experience-band")}"""
    return page(slug, "Our Team's Experience", desc, main, ld=[faq_ld(FAQ_EXPERIENCE)], ref="experience")


def build_person(m):
    slug, name, role, photo = m["slug"], m["name"], m["role"], m["photo"]
    canonical = url(slug)
    person = {"@type": "Person", "@id": canonical + "#person", "name": name, "jobTitle": role,
              "email": f"mailto:{m['email']}", "affiliation": {"@id": ORG_ID},
              "image": f"{SITE}/public/team/{photo}.jpg", "url": canonical}
    profile = {"@type": "ProfilePage", "@id": canonical + "#page", "url": canonical, "name": f"{name}, {role}",
               "mainEntity": {"@id": person["@id"]}}
    lead, *rest = m["bio"]
    body = "".join(f'<p class="big">{e(t)}</p>' for t in rest)
    ref = photo
    main = f"""
<section class="hero tone-paper"><div class="wrap hero-split person">
  <div class="hero-copy">
    <p class="eyebrow">{e(role)}</p>
    <h1>{e(name)}</h1>
    <p class="lead">{e(lead)}</p>
    {body}
    <div class="actions">{contact(ref, inner=f'Book a free discovery call <span class="btn-sub">with {e(m["first"])}</span>')}
      <a class="btn btn-ghost" href="mailto:{m['email']}">{m['email']}</a></div>
  </div>
  <div class="frame frame-photo"><picture><source srcset="{rel(slug, f'public/team/{photo}.webp')}" type="image/webp" />
  <img src="{rel(slug, f'public/team/{photo}.jpg')}" alt="{e(name)}, {e(role)} at {BRAND}" width="720" height="900" fetchpriority="high" /></picture></div>
</div></section>
{cta_band(f"{ref}-band")}"""
    return page(slug, f"{name}, {role}", m["description"], main, ld=[person, profile], ref=ref,
                portrait=f"public/team/{photo}.jpg", og_type="profile")


BOOK_JS = """      (function () {
        // Lead source: #ref= from a site button; else what this URL arrived with (?ref=, UTM tags turned into
        // "utm-<source>-<campaign>" as on every other page, or ?vzl_ref= itself); else what the visitor arrived
        // with earlier in the visit. This runs before the footer tracker, so it reads the URL itself.
        // HubSpot fills the hidden vzl_ref field from ?vzl_ref=. replaceState drops the hash, so on a reload
        // the ?vzl_ref= written here is read back unchanged.
        var q = new URLSearchParams(location.search);
        var h = new URLSearchParams(location.hash.slice(1));
        var stored = null;
        try { stored = sessionStorage.getItem('vz_ref'); } catch (_) {}
        var utm = q.get('utm_source') && ['utm', q.get('utm_source'),
          q.get('utm_campaign') || q.get('utm_content') || q.get('utm_medium')].filter(Boolean).join('-').slice(0, 80);
        var inbound = q.get('ref') || utm;
        var ref = h.get('ref') ? (inbound ? inbound + '~' + h.get('ref') : h.get('ref'))
          : q.get('vzl_ref') || inbound || stored || 'direct';
        q.set('vzl_ref', ref);
        history.replaceState(null, '', location.pathname + '?' + q.toString());
        var s = document.createElement('script');
        s.src = 'https://js-__REGION__.hsforms.net/forms/embed/__PORTAL__.js';
        s.defer = true;
        s.onerror = function () { document.getElementById('hs-form-fallback').hidden = false; };
        document.head.appendChild(s);
        // The embed dispatches this on the form container and it bubbles (checked in its script, 2026-10-20).
        // HubSpot Meetings: prefill name and email from the submitted form, then load the embed script, which
        // reads data-src from the container. Prefill is a convenience; the scheduler works without it.
        function showMeetings(meet, ev) {
          var load = function (vals) {
            var u = new URL(meet.getAttribute('data-src'));
            u.searchParams.set('embed', 'true');
            ['firstName', 'lastName', 'email'].forEach(function (k) { if (vals[k]) u.searchParams.set(k, vals[k]); });
            meet.setAttribute('data-src', u.toString());
            var m = document.createElement('script');
            m.src = 'https://static.hsappstatic.net/MeetingsEmbed/ex/MeetingsEmbedCode.js';
            document.body.appendChild(m);
          };
          try {
            var form = window.HubSpotFormsV4.getFormFromEvent(ev);
            Promise.resolve(form.getFormFieldValues()).then(function (fields) {
              var map = { '0-1/firstname': 'firstName', '0-1/lastname': 'lastName', '0-1/email': 'email' };
              var vals = {};
              (fields || []).forEach(function (f) { if (map[f.name]) vals[map[f.name]] = f.value; });
              load(vals);
            }, function () { load({}); });
          } catch (_) { load({}); }
        }
        document.addEventListener('hs-form-event:on-submission:success', function (ev) {
          var shown = false;
          // After the request goes in, show the appointment calendar so the visitor can book a time at once.
          // The iframe only loads now, so visitors who never submit don't load Google Calendar.
          var box = document.getElementById('pick-a-time');
          if (box && box.hidden) {
            var frame = box.querySelector('iframe');
            var meet = box.querySelector('.meetings-iframe-container');
            if (frame) frame.src = frame.getAttribute('data-src');
            if (meet) showMeetings(meet, ev);
            box.hidden = false;
            shown = true;
            var still = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
            setTimeout(function () { box.scrollIntoView({ behavior: still ? 'auto' : 'smooth', block: 'start' }); }, 300);
          }
          if (window.umami && typeof window.umami.track === 'function') {
            try {
              window.umami.track('booking_submitted', { ref: ref });
              if (shown) window.umami.track('booking_calendar_shown', { ref: ref });
            } catch (_) {}
          }
        });
      })();"""


def build_book():
    slug = BOOK_SLUG
    desc = ("Book a free discovery call with VisionzLab. Tell us a little about your business and "
            "we'll find a time to talk.")
    js = BOOK_JS.replace("__REGION__", HUBSPOT_REGION).replace("__PORTAL__", HUBSPOT_PORTAL_ID)
    if HUBSPOT_MEETINGS_URL:
        picker = f"""<div class="meetings-iframe-container book-meetings" data-src="{HUBSPOT_MEETINGS_URL}"></div>
  <p class="muted small">Scheduler not showing? <a class="link" href="{HUBSPOT_MEETINGS_URL}"
    target="_blank" rel="noopener">Open it in a new tab</a>.</p>"""
    elif BOOKING_CALENDAR_URL:
        picker = f"""<iframe class="book-calendar" title="Pick a time for your discovery session"
    data-src="{BOOKING_CALENDAR_URL}" loading="lazy"></iframe>
  <p class="muted small">Calendar not showing? <a class="link" href="{BOOKING_CALENDAR_URL.split('?')[0]}"
    target="_blank" rel="noopener">Open it in a new tab</a>.</p>"""
    else:
        picker = ""
    if picker:
        book_next = ("Send the form, then pick a time from the calendar that appears, and the session is booked. "
                     "If none of the times suit you, we'll reply within one business day to find one.")
        calendar = f"""
<section class="tone-paper book-time" id="pick-a-time" hidden><div class="wrap">
  <h2>Thanks. Now pick a time.</h2>
  <p class="lead">Choose a slot and the session is booked: the invitation and Google Meet link arrive by email.
  If none of these times suit you, skip this step and we'll reply within one business day.</p>
  {picker}
</div></section>"""
    else:
        book_next = ("Send a request and we'll reply within one business day to arrange a time. "
                     "This form does not reserve an appointment.")
        calendar = ""
    main = f"""
<section class="hero tone-paper"><div class="wrap hero-split">
  <div class="hero-copy">
    <p class="eyebrow">Free discovery call</p>
    <h1>{headline("Let's talk about your work.", "your work.")}</h1>
    <p class="lead">A 60–90 minute conversation about where AI could take work off your team, and where it
    shouldn't. No preparation needed, and no obligation.</p>
    <p class="big">{book_next}</p>
    <h2 class="call-heading">What we'll cover</h2>
    <ul class="ticks"><li>The workflow taking up your team's time</li>
      <li>Where AI could help and where people should stay in control</li>
      <li>Whether a Discovery Sprint is a useful next step</li></ul>
    <p>Prefer email? <a class="link" href="mailto:{EMAIL_SALES}">{EMAIL_SALES}</a></p>
    <p class="muted small">{OUTREACH_NOTE}</p>
  </div>
  <div class="panel book-form">
    <div class="book-who">
      <img src="{rel(slug, "public/team/asal-160.webp")}" alt="" width="64" height="80" loading="lazy" />
      <div><p class="book-who-name">You'll talk to Asal Matin</p>
      <p class="muted small">VP Business Development. She reads every request and stays your point of contact
      from the first call on. <a class="link" href="{rel(slug, "team/asal-matin/")}">About Asal</a></p></div>
    </div>
    <p class="small book-privacy">We use these details only to reply to you and arrange the call.</p>
    <div class="hs-form-frame" data-region="{HUBSPOT_REGION}" data-form-id="{HUBSPOT_FORM_ID}"
      data-portal-id="{HUBSPOT_PORTAL_ID}"></div>
    <p id="hs-form-fallback" hidden>The form didn't load. Email <a href="mailto:{EMAIL_SALES}">{EMAIL_SALES}</a>
    and we'll set up a time.</p>
    <noscript><p>Email <a href="mailto:{EMAIL_SALES}">{EMAIL_SALES}</a> and we'll set up a time.</p></noscript>
  </div>
</div></section>{calendar}
{faq_section(FAQ_BOOK)}
<script>
{js}
</script>"""
    return page(slug, "Book a free discovery call", desc, main, ld=[faq_ld(FAQ_BOOK)], ref="book")


def page_title(slug):
    """Short name and lead for any finder target, from the content that owns it."""
    for u in USE_CASES + LANDINGS:
        if u["slug"] == slug:
            return u["nav"], u["lead"]
    for t in TIERS + [SECURITY]:
        if t["slug"] == slug:
            return t["nav"], t["lead"]
    for p in PLAYS:
        if p["slug"] == slug:
            return p["nav"], p["lead"]
    raise KeyError(slug)  # a finder target with no page: fail the build


FINDER_JS = """      (function () {
        // Matches what the visitor typed against keyword lists, in the browser. The text is never sent anywhere;
        // analytics records only which page matched.
        var root = document.getElementById('finder');
        var data = JSON.parse(document.getElementById('finder-data').textContent);
        var input = root.querySelector('input');
        var out = root.querySelector('.finder-out');
        var cta = root.querySelector('[data-finder-cta]');
        var status = root.querySelector('[data-finder-status]');
        var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
        var base = cta.href.split('#')[0];
        function show(ev) {
          if (ev) ev.preventDefault();
          // Keywords match at the start of a word ("reconcil" finds "reconciling"; "chase" doesn't match
          // "purchase"); keywords of three letters or fewer ("po", "erp") must be the whole word.
          var text = ' ' + input.value.toLowerCase().replace(/[^a-z0-9-]+/g, ' ') + ' ';
          // A one-word keyword of five letters or more that ends in "e" also matches its stem, so "quote" finds
          // "quoting" and "invoice" finds "invoicing".
          function hit(k) {
            if (text.indexOf(' ' + k + (k.length <= 3 ? ' ' : '')) >= 0) return true;
            return k.length > 4 && k.slice(-1) === 'e' && k.indexOf(' ') < 0 && text.indexOf(' ' + k.slice(0, -1)) >= 0;
          }
          var hits = data.map(function (d) {
            var score = d.k.filter(hit).length;
            return { d: d, score: score };
          }).filter(function (h) { return h.score > 0; })
            .sort(function (a, b) { return b.score - a.score; }).slice(0, 3);
          var list = out.querySelector('.finder-hits');
          list.innerHTML = '';
          hits.forEach(function (h) {
            var a = document.createElement('a');
            a.className = 'card'; a.href = h.d.u;
            a.innerHTML = '<span class="tag">Start here</span><h3></h3><p></p><span class="arrow" aria-hidden="true"></span>';
            a.querySelector('h3').textContent = h.d.n; a.querySelector('p').textContent = h.d.l;
            list.appendChild(a);
          });
          out.querySelector('[data-none]').hidden = hits.length > 0;
          out.hidden = false;
          var msg = hits.length
            ? (hits.length === 1 ? 'Closest match: ' : 'Closest matches: ') +
              hits.map(function (h) { return h.d.n; }).join(', ') + '.'
            : "We don't have a page for that yet. You can book a free discovery call to tell us about it.";
          status.textContent = '';
          setTimeout(function () { status.textContent = msg; }, 60);
          var top = out.getBoundingClientRect().top;
          if (top < 0 || top > window.innerHeight * 0.7) {
            out.scrollIntoView({ behavior: reduce ? 'auto' : 'smooth', block: 'nearest' });
          }
          var match = hits.length ? h0(hits) : 'none';
          var stored = null;
          try { stored = sessionStorage.getItem('vz_ref'); } catch (_) {}
          var ref = 'finder-' + match;
          cta.href = base + '#ref=' + encodeURIComponent(stored ? stored + '~' + ref : ref);
          if (window.umami && typeof window.umami.track === 'function') {
            try { window.umami.track('finder_used', { match: match }); } catch (_) {}
          }
        }
        function h0(hits) { return hits[0].d.u.split('/').filter(Boolean).pop(); }
        root.querySelector('form').addEventListener('submit', show);
        root.querySelectorAll('[data-example]').forEach(function (b) {
          b.addEventListener('click', function () { input.value = b.textContent; show(); });
        });
      })();"""


def finder(slug, tone="paper", accent="your team's time?"):
    data = [{"u": rel(slug, s), "n": page_title(s)[0], "l": page_title(s)[1], "k": k} for s, k in FINDER.items()]
    blob = json.dumps(data).replace("</", "<\\/")
    chips = "".join(f'<button type="button" class="chip" data-example>{e(x)}</button>' for x in FINDER_EXAMPLES)
    return f"""<section class="section tone-{tone}" id="finder"><div class="wrap narrow">
  {section_head(None, "What's taking your team's time?",
                "Describe the task in a few words. We'll point you to the closest thing we build. Nothing you type "
                "leaves your browser.", accent=accent)}
  <form class="panel finder" role="search" aria-label="Workflow finder">
    <label for="finder-q-{slug.count('/')}" class="tag">The work you'd like off your plate</label>
    <div class="finder-row"><input id="finder-q-{slug.count('/')}" type="text" maxlength="200" autocomplete="off"
      placeholder="Enter orders from email" />
      <button class="btn btn-ink" type="submit">Find it</button></div>
    <div class="chips"><span class="muted small">Try:</span>{chips}</div>
  </form>
  <p class="sr-only" role="status" aria-live="polite" data-finder-status></p>
  <div class="finder-out" hidden><div class="cards cards-uc finder-hits"></div>
    <p class="big" data-none hidden>We don't have a page for that yet, which doesn't mean we can't help.
    Tell us about it.</p>
    <div class="actions">{contact("finder", "Book a free discovery call").replace("<a ", "<a data-finder-cta ", 1)}
    <a class="btn btn-ghost" href="{rel(slug, CALC_SLUG)}">Estimate the hours it takes</a></div></div>
  <script type="application/json" id="finder-data">{blob}</script>
</div></section>
<script>
{FINDER_JS}
</script>"""


CALC_JS = """      (function () {
        var form = document.getElementById('calc');
        function num(name) { var v = parseFloat(form.elements[name].value); return isFinite(v) && v > 0 ? v : 0; }
        function fmt(n) { return Math.round(n).toLocaleString(); }
        var tracked = false;
        function run(ev) {
          if (ev) ev.preventDefault();
          var weekly = num('items') * num('minutes') / 60;
          var yearly = weekly * num('weeks');
          var back = yearly * num('share') / 100;
          var rate = num('rate');
          document.getElementById('share-out').textContent = num('share') + '%';
          document.getElementById('r-weekly').textContent = fmt(weekly);
          document.getElementById('r-yearly').textContent = fmt(yearly);
          document.getElementById('r-back').textContent = fmt(back);
          document.getElementById('r-weeks').textContent = (back / 37.5).toFixed(1);
          var money = document.getElementById('r-money-row');
          money.hidden = !rate;
          document.getElementById('r-money').textContent = fmt(back * rate);
          if (ev && ev.type === 'submit' && !tracked && window.umami && typeof window.umami.track === 'function') {
            tracked = true;
            try { window.umami.track('calculator_used', { bucket: back < 100 ? '<100' : back < 500 ? '100-500' : '500+' }); } catch (_) {}
          }
        }
        form.addEventListener('input', run);
        form.addEventListener('submit', run);
        run();
      })();"""


def build_calculator():
    slug = CALC_SLUG
    desc = ("Free calculator: estimate the hours a year one repetitive workflow takes your team, and how many an "
            "AI agent with human review could give back.")
    fields = [("items", "How many times does it happen a week?", "e.g. orders, quotes, documents or emails", 60, 1),
              ("minutes", "Minutes of handling each time", "reading, re-keying, checking, filing", 6, 1),
              ("weeks", "Working weeks a year", "", 48, 1),
              ("rate", "Loaded hourly cost of the person doing it (optional)", "wage plus overhead, any currency", "", 1)]
    inputs = "".join(
        f'<label class="field"><span><strong>{e(lab)}</strong>{f"<span class=muted> {e(hint)}</span>" if hint else ""}'
        f'</span><input type="number" name="{n}" min="0" step="{st}" inputmode="decimal" value="{v}" /></label>'
        for n, lab, hint, v, st in fields)
    faq = [("How is this calculated?",
            "Times per week × minutes each ÷ 60 gives weekly hours; × working weeks gives yearly hours; × the share "
            "you expect back gives the hours an agent could return. A 37.5-hour week converts hours to working weeks."),
           ("What share should I use?",
            "Start low. The agent prepares and a person still reviews, so the time that comes back is the reading "
            "and re-keying, not the checking. 30% is a cautious first guess; the Discovery Sprint measures the "
            "real figure on your own work.")] + FAQ_TOOLS
    main = f"""
{hero("How many hours could come back?", "A two-minute estimate of what one repetitive workflow costs your team "
      "each year, and how much of it an AI agent with human review could give back.", "calc", "Hours-back calculator",
      slug=slug, accent="come back?", task=("#calc", "Use the calculator"))}
<section class="section tone-lime" id="calc-wrap"><div class="wrap split calc-split">
  <form class="panel calc" id="calc">{inputs}
    <label class="field"><span><strong>Share of that time an agent could give back</strong>
      <span class="muted"> after your team reviews its work</span></span>
      <span class="range"><input type="range" name="share" min="0" max="90" step="5" value="30" />
      <output id="share-out">30%</output></span></label>
    <div class="actions"><button class="btn btn-ink" type="submit">Work it out</button></div>
    <noscript><p class="muted">Times per week × minutes ÷ 60 × working weeks × share = hours back a year.</p></noscript>
  </form>
  <div class="panel result calc-out" aria-live="polite">
    <p class="eyebrow">Your estimate</p>
    <dl class="stats">
      <div><dt>Hours a week on this today</dt><dd id="r-weekly">0</dd></div>
      <div><dt>Hours a year</dt><dd id="r-yearly">0</dd></div>
      <div><dt>Hours that could come back each year</dt><dd id="r-back">0</dd></div>
      <div><dt>That's about this many working weeks</dt><dd id="r-weeks">0</dd></div>
      <div id="r-money-row" hidden><dt>Worth, at your hourly cost</dt><dd id="r-money">0</dd></div>
    </dl>
    <p class="muted small">Your own numbers multiplied out: an estimate, not a quote or a promise.</p>
    <div class="actions">{contact("calc")}
      <a class="btn btn-ghost" href="{rel(slug, 'discovery-sprint/')}">How the sprint measures it</a></div>
  </div>
</div></section>
<section class="section"><div class="wrap">{faq_html(faq)}</div></section>
{cta_band("calc-band")}
<script>
{CALC_JS}
</script>"""
    app = {"@type": "WebApplication", "@id": url(slug) + "#app", "name": "Hours-back calculator",
           "url": url(slug), "applicationCategory": "BusinessApplication", "operatingSystem": "Any",
           "isAccessibleForFree": True, "description": desc, "publisher": {"@id": ORG_ID},
           "offers": {"@type": "Offer", "price": "0", "priceCurrency": "CAD"}}
    return page(slug, "Hours-Back Calculator for AI Automation", desc, main,
                ld=[app, faq_ld(faq)], ref="calc")


def build_tools():
    slug = TOOLS_SLUG
    desc = ("Free tools from VisionzLab for small businesses weighing AI: a workflow finder, an hours-back "
            "calculator and the 4S check. They run in your browser; no sign-up.")
    cards = [(CALC_SLUG, "Calculator", "Hours-back calculator",
              "Estimate what one repetitive workflow costs a year, and how much an agent could give back."),
             (MATURITY_SLUG, "Self-check", "The 4S check",
              "Eight yes-or-no questions place one workflow at Strategy, Solution, Scale or Sustain."),
             ("#finder", "Finder", "Workflow finder", "Describe a task in a few words and see the closest thing we build.")]
    html_cards = "".join(
        f'<a class="card" href="{h if h.startswith("#") else rel(slug, h)}"><span class="tag">{e(t)}</span>'
        f'<h3>{e(n)}</h3><p>{e(d)}</p><span class="arrow" aria-hidden="true"></span></a>' for h, t, n, d in cards)
    main = f"""
{hero("Free tools for deciding where AI fits", "No sign-up and nothing to install. Each one takes a couple of "
      "minutes and runs in your browser.", "tools", "Free tools", slug=slug, accent="where AI fits", tone="lime",
      task=("#tools", "Pick a tool"))}
<section class="section" id="tools"><div class="wrap">{section_head("Tools", "Three free tools", intro=(
    "A workflow finder, an hours-back calculator and the 4S check. Each runs in your browser, with no sign-up "
    "and nothing to install."), accent="free tools")}<div class="cards cards-uc">{html_cards}</div></div></section>
{finder(slug, tone="lime")}
<section class="section"><div class="wrap">{faq_html(FAQ_TOOLS)}</div></section>
{cta_band("tools-band")}"""
    return page(slug, "Free AI Tools for Small Businesses", desc, main, ld=[faq_ld(FAQ_TOOLS)], ref="tools")


def article_ld(g):
    return {"@type": "Article", "@id": url(g["slug"]) + "#article", "headline": g["title"],
            "description": g["description"], "url": url(g["slug"]), "mainEntityOfPage": url(g["slug"]),
            "datePublished": g.get("published", GUIDES_PUBLISHED),
            "dateModified": g.get("updated", g.get("published", GUIDES_PUBLISHED)), "inLanguage": "en",
            "author": {"@id": ORG_ID}, "publisher": {"@id": ORG_ID}, "image": f"{SITE}/public/og/{og_card_name(g['slug'])}"}


def build_guide(g):
    slug = g["slug"]
    ref = "guide-" + slug.split("/")[1]
    body = []
    for head, paras, bullets in g["sections"]:
        ps = "".join(f"<p>{e(p)}</p>" for p in paras)
        cls = "ticks flags" if head.lower().startswith("red flag") else "ticks"
        ul = f'<ul class="{cls}">{"".join(f"<li>{e(b)}</li>" for b in bullets)}</ul>' if bullets else ""
        body.append(f"<h2>{e(head)}</h2>{ps}{ul}")
    uses = ""
    if g.get("uses"):
        assert set(g["uses"]) <= {u["slug"] for u in LANDINGS + USE_CASES}, f'unknown use case in {slug}: {g["uses"]}'
        uses = (f'<section class="section"><div class="wrap">'
                f'{section_head("Use cases", "Where this approval step is used", accent="approval step")}'
                f'{use_case_cards(slug, only=g["uses"])}</div></section>')
    others = [x for x in GUIDES if x["slug"] != slug]
    more = rows(slug, [(x["slug"], x["nav"], x["description"]) for x in others] +
                [(CALC_SLUG, "Hours-back calculator", "Estimate what one workflow costs a year, and what could come back.")])
    main = f"""
{hero(g["h1"], g["lead"], ref, g.get("eyebrow", "Guide"), slug=slug, accent=g["accent"], tone="lime")}
<section class="section"><div class="wrap narrow prose big guide">
  <p class="muted small">Published {g.get("published", GUIDES_PUBLISHED)} by {BRAND}{
      f' · Updated {g["updated"]}' if g.get("updated") else ""}</p>
  {"".join(body)}
</div></section>
<section class="section tone-paper"><div class="wrap">{faq_html(g["faq"])}</div></section>{uses}
<section class="section tone-lime"><div class="wrap">{section_head("Keep reading", "More guides and tools", accent="and tools")}{more}</div></section>
{cta_band(ref + "-band")}"""
    return page(slug, g["title"], g["description"], main, ld=[article_ld(g), faq_ld(g["faq"])], ref=ref,
                og_type="article")


def build_guides():
    slug = GUIDES_SLUG
    desc = ("Plain-English guides from VisionzLab for small and mid-sized businesses deciding where AI agents and "
            "automation fit, and how to buy them well.")
    items = [(g["slug"], g["nav"], g["description"]) for g in GUIDES]
    items += [(MATURITY_SLUG, "The 4S check", "Where is your business with AI? Eight questions, about two minutes."),
              ("instead-of-hiring/", "AI capacity instead of a hire", "When an AI engineering team beats adding headcount.")]
    main = f"""
{hero("Guides for putting AI to work", "Short answers to the questions owners ask us most, written so you can "
      "use them with or without us.", "guides", "Guides", slug=slug, accent="to work", tone="lime",
      task=("#library", "Browse the guides"))}
<section class="section" id="library"><div class="wrap">{section_head("Library", "All guides", intro=(
    "Each guide answers one buying question in plain English: what to ask, what it involves, and the red "
    "flags. No sign-up."), accent="guides")}{rows(slug, items)}</div></section>
{cta_band("guides-band")}"""
    return page(slug, "AI Automation Guides for Small Businesses", desc, main, ref="guides")


def build_privacy():
    slug = PRIVACY_SLUG
    desc = f"How the {BRAND} website handles the information you share with it: the enquiry form, analytics and email."
    main = f"""
{hero("Privacy", "What this website collects, why, and how to reach us about it.", "privacy", "Privacy notice",
      slug=slug, cta="Book a free discovery call")}
<section class="section"><div class="wrap narrow prose big">
  <p>{BRAND} is a brand of {LEGAL_NAME}, an Ontario corporation. This notice covers visionzlab.com. Work we do for
  a client is covered by the agreement for that engagement.</p>
  <h2>The enquiry form</h2>
  <p>When you book a call, the form collects the details you type in, plus the page or link you came from, so
  we know which part of the site was useful. The form is provided by HubSpot, which stores your submission for us
  and may set its own cookies; see <a class="link" href="https://legal.hubspot.com/privacy-policy" rel="noopener">HubSpot's
  privacy policy</a>. We use these details to reply to you and arrange the call, and we don't sell them.</p>
  <h2>Analytics</h2>
  <p>We count page views and button clicks with Umami, a privacy-focused analytics tool we host ourselves. It does
  not use cookies. The free tools on this site record only that they were used, never what you type into them.</p>
  <h2>Email</h2>
  <p>If you email us, we keep the conversation so we can reply and follow up.</p>
  <h2>Hosting</h2>
  <p>The site is served by GitHub Pages, which may log technical data such as IP addresses to run and protect the
  service. Fonts and images are served from this site, not from third parties.</p>
  <h2>Your choices</h2>
  <p>To see, correct or delete what we hold about you, email <a class="link" href="mailto:{EMAIL_GENERAL}">{EMAIL_GENERAL}</a>.</p>
  <p class="muted small">Last updated {GUIDES_PUBLISHED}.</p>
</div></section>"""
    return page(slug, "Privacy", desc, main, ref="privacy")


def build_data_trust():
    t, slug = DATA_TRUST, DATA_TRUST_SLUG
    blocks = []
    for i, (head, intro, items) in enumerate(t["sections"]):
        lis = "".join(f"<li><strong>{e(a)}.</strong> {e(b)}</li>" for a, b in items)
        p = f'<p class="big">{e(intro)}</p>' if intro else ""
        tone = " tone-lime" if i % 2 == 0 else ""
        blocks.append(f'<section class="section{tone}"><div class="wrap narrow prose big"><h2>{e(head)}</h2>{p}'
                      f'<ul class="ticks">{lis}</ul></div></section>')
    main = f"""
{hero(t["h1"], t["lead"], "trust", "Security and privacy", slug=slug, accent="your data")}
{"".join(blocks)}
<section class="section"><div class="wrap narrow prose big">
  <h2>The standards we follow</h2><p>{e(t["standards"])}</p>
  <h2>If something goes wrong</h2><p>{e(t["incident"])}</p>
  <h2>Ask us anything</h2><p>On request, we'll give you the list of providers that would handle your data, their
  audit reports, and a written description of how your system is set up. Email
  <a class="link" href="mailto:{EMAIL_GENERAL}">{EMAIL_GENERAL}</a>.</p>
  <p><a class="link" href="{rel(slug, BUILD_SLUG)}">How we choose models, clouds and tools&nbsp;<span class="arrow" aria-hidden="true"></span></a></p>
  <p class="muted small">This page covers the AI systems we build for clients. For this website itself, see our
  <a class="link" href="{rel(slug, PRIVACY_SLUG)}">privacy notice</a>. Last updated 2026-11-04.</p>
</div></section>
<section class="section"><div class="wrap">{faq_html(t["faq"])}</div></section>
{cta_band("trust-band")}"""
    return page(slug, t["title"], t["description"], main, ld=[faq_ld(t["faq"])], ref="trust")


def build_how():
    t, slug = BUILD, BUILD_SLUG
    static = lambda items: "".join(f'<div class="card card-static"><h3>{e(a)}</h3><p>{e(b)}</p></div>' for a, b in items)
    layers = "".join(f'<tr><th scope="row">{e(a)}</th><td data-label="Options">{e(b)}</td>'
                     f'<td data-label="What decides it">{e(c)}</td></tr>' for a, b, c in t["layers"])
    setups = "".join(f'<div class="panel"><h3>{e(a)}</h3><p>{e(b)}</p><p><strong>{e(c)}</strong></p></div>'
                     for a, b, c in t["setups"])
    ticks = lambda items: "".join(f"<li><strong>{e(a)}.</strong> {e(b)}</li>" for a, b in items)
    main = f"""
{hero(t["h1"], t["lead"], "how", "How we build", slug=slug, accent=t["accent"], img="lab",
      alt="Isometric illustration of a small AI studio workspace",
      second=demo_button(slug, "quote-rfq-intake", "how-hero", "Try a walkthrough"))}
<section class="section tone-lime"><div class="wrap">{section_head("Capabilities", "What we can build", accent="can build")}
<div class="cards cards-problems">{static(t["can"])}</div></div></section>
<section class="section"><div class="wrap">{section_head("Flexibility", "A choice at every layer", "The names are examples our team "
    "has the background to work with, not a fixed list. If you run something else, ask.", accent="every layer")}
<div class="layers-wrap"><table class="layers"><thead><tr><th scope="col">Layer</th><th scope="col">Options</th>
<th scope="col">What decides it</th></tr></thead><tbody>{layers}</tbody></table></div></div></section>
<section class="section tone-lime"><div class="wrap">{section_head("Same job, different setups", "One workflow, built three ways",
    "Take order entry: orders arrive by email and end up in your ERP. These are illustrations, not client projects.",
    accent="three ways")}
<div class="sample sample-even">{setups}</div></div></section>
<section class="section"><div class="wrap split">
  <div><h2>How we choose</h2><ul class="ticks">{ticks(t["choose"])}</ul></div>
  <div class="panel panel-lime"><h2>How we know it works</h2><ul class="ticks">{ticks(t["test"])}</ul></div>
</div>
<div class="wrap"><p class="more"><a class="link" href="{rel(slug, DATA_TRUST_SLUG)}">How we protect your data&nbsp;<span class="arrow" aria-hidden="true"></span></a></p></div></section>
{faq_section(t["faq"])}
{cta_band("how-band")}"""
    return page(slug, t["title"], t["description"], main, ld=[faq_ld(t["faq"])], ref="how")


def build_proof_page():
    t, slug = PROOF_PAGE, PROOF_SLUG
    static = "".join(f'<div class="card card-static"><h3>{e(a)}</h3><p>{e(b)}</p></div>' for a, b in t["setup"])
    def table(cols, items):
        head = "".join(f'<th scope="col">{e(c)}</th>' for c in cols)
        body = "".join(f'<tr><th scope="row">{e(a)}</th><td data-label="{e(cols[1])}">{e(b)}</td>'
                       f'<td data-label="{e(cols[2])}">{e(c)}</td></tr>' for a, b, c in items)
        return f'<div class="layers-wrap"><table class="layers"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'
    fixes = "".join(f'<div class="panel"><h3>{e(a)}</h3><p><strong>The AI wrote:</strong> {e(b)}</p>'
                    f'<p><strong>Corrected:</strong> {e(c)}</p><p>{e(d)}</p></div>' for a, b, c, d in t["fixes"])
    main = f"""
{hero(t["h1"], t["lead"], "proof", "Invented client, real AI output", slug=slug, accent=t["accent"],
      second=("use-cases/acct-year-end-chase/", "How the workflow works"))}
<section class="section tone-lime"><div class="wrap">{section_head("The test", "What we gave it", accent="gave it")}
<div class="cards cards-problems">{static}</div></div></section>
<section class="section"><div class="wrap">{section_head("The output", "What it found, item by item",
    "Shortened from the AI's own table. The statuses are unchanged.", accent="item by item")}
{table(("Document", "Status", "What the AI reported"), t["rows"])}
<p class="more">The client also asked a tax question about the oven. The AI listed it for the accountant and did not answer it.</p></div></section>
<section class="section tone-lime"><div class="wrap">{section_head("The mistakes", "Two lines we had to correct",
    "Both were in the draft reminder to the client. An AI assistant made these corrections, not an accountant.", accent="had to correct")}
<div class="split">{fixes}</div></div></section>
<section class="section"><div class="wrap">{section_head("Sample scorecard", "What this shows, and what it doesn't",
    "A sprint on your own workflow can be scored the same way.", accent="what it doesn't")}
{table(("Measure", "Result", "What it doesn't show"), t["score"])}</div></section>
{faq_section(t["faq"])}
{cta_band("proof-band")}"""
    return page(slug, t["title"], t["description"], main, ld=[faq_ld(t["faq"])], ref="proof")


def build_llms(pages):
    lines = [f"# {BRAND}", "",
             "> AI studio helping small and mid-sized businesses in Canada and the US put AI agents to work: "
             "training, guided agent setup, custom AI development, managed AI employees, and AI engineering "
             "capacity instead of a new hire. Also an AI-assisted security review for small businesses.", "",
             f"{BRAND} (also written {', '.join(ALT_NAMES[:2])}) is based in Ontario, Canada, and serves "
             "Canada and the United States.", "",
             f"Who we serve: {WHO_WE_SERVE}", "", f"Pricing: {PRICING_SUMMARY}", "", "## Pages", ""]
    lines += [f"- [{t}]({url(s)}): {d}" for s, t, d in pages]
    lines += ["", "## Full text and feeds", "", f"- [Full text of every page]({SITE}/llms-full.txt)",
              f"- [Guides RSS feed]({url(GUIDES_SLUG)}feed.xml)"]
    lines += ["", "## Contact", "", f"- New business: {EMAIL_SALES}", f"- General: {EMAIL_GENERAL}",
              f"- Book a free discovery call: {CONTACT_URL}", "",
              f"{BRAND} is a brand of {LEGAL_NAME}, an Ontario corporation.", ""]
    return "\n".join(lines)


class _Text(html.parser.HTMLParser):
    """The readable text of a page's <main>, as light Markdown, for llms-full.txt."""
    SKIP = {"script", "style", "svg", "noscript", "template", "button", "select"}
    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
    PREFIX = {"h1": "# ", "h2": "## ", "h3": "### ", "h4": "#### ", "li": "- ", "summary": "Q: "}
    BLOCK = {"p", "li", "h1", "h2", "h3", "h4", "dt", "dd", "summary", "tr", "blockquote", "figcaption",
             "div", "label", "section", "article", "ul", "ol", "dl", "form", "header", "footer", "nav"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.buf, self.prefix = [], [], ""
        self.stack, self.skip_at = [], None  # open tags inside <main>; depth where a skipped subtree began

    def handle_starttag(self, tag, attrs):
        if tag == "main":
            self.stack = ["main"]
            return
        if not self.stack or tag in self.VOID:
            return
        self.stack.append(tag)
        a = dict(attrs)
        # aria-live regions are calculator outputs: placeholder zeros until someone uses the tool
        if self.skip_at is None and (tag in self.SKIP or a.get("aria-hidden") == "true" or "hidden" in a
                                     or "aria-live" in a):
            self.skip_at = len(self.stack)
        if self.skip_at is None and tag in self.BLOCK:
            self.flush()
            self.prefix = self.PREFIX.get(tag, "")

    def handle_endtag(self, tag):
        if not self.stack or tag not in self.stack:
            return
        while self.stack:  # pop to the matching tag (tolerates unclosed children)
            top = self.stack.pop()
            if self.skip_at is not None and len(self.stack) < self.skip_at:
                self.skip_at = None
            if top == tag:
                break
        if tag in self.BLOCK or tag == "main":
            self.flush()

    def handle_data(self, data):
        if self.stack and self.skip_at is None:
            self.buf.append(data)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)

    def updatepos(self, i, j):  # a tag boundary separates words ("calculator" + "Book"), never joins them
        if self.stack and self.skip_at is None and self.buf and not self.buf[-1].endswith(" "):
            self.buf.append(" ")
        return super().updatepos(i, j)

    def flush(self):
        text = re.sub(r" ([.,;:!?)])", r"\1", " ".join("".join(self.buf).split()))
        if text:
            self.out.append(self.prefix + text)
        self.buf, self.prefix = [], ""


def page_text(body):
    t = _Text()
    t.feed(body)
    t.flush()
    lines, prev = [], None
    for line in t.out:
        if line != prev:  # drop repeats such as a heading echoed by a visual label
            lines.append(line)
        prev = line
    return "\n\n".join(lines)


def build_llms_full(pages):
    """Every indexed page's readable text in one file, for answer engines that read llms-full.txt."""
    head = build_llms([]).split("## Pages")[0].rstrip()
    parts = [head, "", f"This file holds the full text of every page on {SITE}. The index is {SITE}/llms.txt.", ""]
    for slug, body, title, _ in pages:
        parts += [f"---\n\n# {title}\n\nURL: {url(slug)}", "", page_text(body), ""]
    return "\n".join(parts) + "\n"


def build_guides_feed():
    """RSS 2.0 feed of the guides, newest first."""
    def rfc822(d):
        return datetime.datetime.strptime(d, "%Y-%m-%d").strftime("%a, %d %b %Y 12:00:00 +0000")
    items = sorted(GUIDES, key=lambda g: g.get("published", GUIDES_PUBLISHED), reverse=True)
    rows = "".join(
        f"    <item>\n      <title>{e(g['title'])}</title>\n      <link>{url(g['slug'])}</link>\n"
        f"      <guid isPermaLink=\"true\">{url(g['slug'])}</guid>\n"
        f"      <pubDate>{rfc822(g.get('published', GUIDES_PUBLISHED))}</pubDate>\n"
        f"      <description>{e(g['description'])}</description>\n    </item>\n" for g in items)
    newest = rfc822(max(g.get("updated", g.get("published", GUIDES_PUBLISHED)) for g in GUIDES))
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">\n  <channel>\n'
            f"    <title>{BRAND} guides</title>\n    <link>{url(GUIDES_SLUG)}</link>\n"
            f'    <atom:link href="{url(GUIDES_SLUG)}feed.xml" rel="self" type="application/rss+xml" />\n'
            "    <description>Plain-English guides on where AI agents and automation fit in a small or "
            "mid-sized business.</description>\n    <language>en-ca</language>\n"
            f"    <lastBuildDate>{newest}</lastBuildDate>\n{rows}  </channel>\n</rss>\n")


OG_TEMPLATE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><style>
@font-face {{ font-family: Manrope; src: url("{font}") format("woff2"); font-weight: 200 800; }}
* {{ box-sizing: border-box; margin: 0 }}
body {{ width: 1200px; height: 630px; background: #16052d; color: white; font-family: Manrope, sans-serif;
  display: flex; align-items: center; padding-left: 68px; position: relative }}
main {{ width: 590px; position: relative; z-index: 1 }}
.brand {{ display: flex; align-items: center; gap: 12px; font-weight: 750; font-size: 38px;
  letter-spacing: -.035em; margin-bottom: 42px }}
h1 {{ font-size: {size}px; font-weight: 780; line-height: 1.045; letter-spacing: -.04em; text-wrap: balance }}
span {{ color: #e1ff3f }}
img {{ position: absolute; width: 578px; right: 20px }}
.profile img {{ width: 388px; height: 485px; object-fit: cover; right: 86px; border-radius: 24px }}
.profile span {{ display: block; font-size: 46px; margin-top: 20px; line-height: 1.14; letter-spacing: -.025em }}
</style></head><body class="{kind}">
<main><div class="brand"><svg width="52" height="52" viewBox="0 0 100 100">{mark}</svg>VisionzLab</div>
<h1>{heading}</h1></main><img src="{art}" alt="">
</body></html>"""
OG_MARK = ('<g fill="#E1FF3F" stroke="#16052D" stroke-width="3.5" stroke-linejoin="round">'
           '<path d="M38 27 Q49.22 48.78 71 60 Q49.22 71.22 38 93 Q26.78 71.22 5 60 Q26.78 48.78 38 27 Z"/>'
           '<path d="M79 9 Q84.1 18.9 94 24 Q84.1 29.1 79 39 Q73.9 29.1 64 24 Q73.9 18.9 79 9 Z"/></g>')
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def card_document(slug, headline, portrait):
    """Hash the template and asset contents, independent of the local checkout path."""
    import hashlib
    font = ROOT / "public/fonts/manrope-latin.woff2"
    art = ROOT / (portrait or "public/art/workflow-machine.webp")
    plain, _, accent = headline.partition("|")
    heading = e(plain) + (f' <span>{e(accent)}</span>' if accent else "")
    length = len(headline)
    size = 88 if length <= 22 else 80 if length <= 31 else 74 if length <= 40 else 66 if length <= 52 else 54
    if portrait:
        size = 82
    if not slug:
        heading = heading.replace(" work ", "<br>work ").replace("your team", "your<br>team")
        size = 90
    template = OG_TEMPLATE.format(font="FONT_URL", art="ART_URL", heading=heading, size=size,
                                  mark=OG_MARK, kind="profile" if portrait else "studio")
    version = hashlib.sha256(template.encode() + font.read_bytes() + art.read_bytes()).hexdigest()[:16]
    return template.replace("FONT_URL", font.as_uri()).replace("ART_URL", art.as_uri()), version


def render_og_cards():
    """Render only cards whose layout, text, font or artwork changed since the previous build."""
    import struct
    import tempfile
    out_dir = ROOT / "public" / "og"
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = out_dir / "manifest.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    rendered = 0
    for name, (doc, digest) in sorted(OG_CARDS.items()):
        target = out_dir / name
        if manifest.get(name) == digest and target.exists():
            continue
        if not pathlib.Path(CHROME).exists():
            raise SystemExit(f"OG card {name} needs rendering but Chrome is not at {CHROME}")
        with tempfile.TemporaryDirectory() as tmp:
            src = pathlib.Path(tmp) / "card.html"
            src.write_text(doc)
            png = pathlib.Path(tmp) / name
            subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                            "--window-size=1200,630", f"--screenshot={png}", src.as_uri()],
                           check=True, capture_output=True, timeout=60)
            data = png.read_bytes()
            if not data.startswith(b"\x89PNG\r\n\x1a\n") or struct.unpack(">II", data[16:24]) != (1200, 630):
                raise SystemExit(f"Expected a 1200x630 PNG for {name}")
            target.write_bytes(data)
        manifest[name] = digest
        rendered += 1
    for stale in set(manifest) - set(OG_CARDS):
        (out_dir / stale).unlink(missing_ok=True)
        del manifest[stale]
    manifest_path.write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n")
    return rendered


def committed(path):
    """The file's text at HEAD, or None if git has no committed version of it."""
    res = subprocess.run(["git", "show", f"HEAD:{path}"], cwd=ROOT, capture_output=True, text=True)
    return res.stdout if res.returncode == 0 else None


def lastmods(pages):
    """Each page's lastmod: the committed sitemap's date if its HTML matches HEAD, otherwise today.
    <script> blocks, font preloads and the shared footer are ignored, so a tracking change, a speed fix or a new
    footer link doesn't re-date every page."""
    prev = dict(re.findall(r"<loc>(.*?)</loc>\s*<lastmod>(.*?)</lastmod>", committed("sitemap.xml") or ""))
    strip = lambda h: re.sub(r"<(script|footer)\b.*?</\1>|\s*<link rel=\"preload\"[^>]*>", "", h or "", flags=re.S)
    return {slug: prev.get(url(slug), TODAY) if strip(body) == strip(committed(f"{slug}index.html")) else TODAY
            for slug, body in pages}


def build_sitemap(dates):
    rows = "".join(f"  <url>\n    <loc>{url(s)}</loc>\n    <lastmod>{d}</lastmod>\n  </url>\n"
                   for s, d in dates.items())
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + rows + "</urlset>\n")


def build_redirect(from_slug, to_slug):
    target, here = url(to_slug), rel(from_slug, to_slug)
    return f"""<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <title>Moved | {BRAND}</title>
    <meta name="robots" content="noindex, follow" />
    <link rel="canonical" href="{target}" />
    <meta http-equiv="refresh" content="0; url={here}" />
    <script>location.replace({json.dumps(here)} + location.search + location.hash);</script>
  </head>
  <body><p>This page has moved to <a href="{here}">{target}</a>.</p></body>
</html>
"""


def main():
    global TRACKER_JS, CONTACT_URL
    load_library()
    check_questions()
    if HUBSPOT_FORM_ID:
        CONTACT_URL = url(BOOK_SLUG)
    TRACKER_JS = (TRACKER_JS.replace("__UMAMI_HOST__", UMAMI_HOST)
                  .replace("__UMAMI_ID__", UMAMI_SITE_ID or ""))
    out = [("", build_home(), "Home", ORG["description"]),
           ("services/", build_services(), "Services", "The five ways to work with us."),
           ("discovery-sprint/", build_sprint(), "Discovery Sprint", "The paid sprint most engagements start with."),
           (MATURITY_SLUG, build_maturity(), "The 4S check",
            "Where is your business with AI? Eight questions place one workflow at Strategy, Solution, Scale or "
            "Sustain.")]
    out += [(t["slug"], build_tier(i), t["title"], t["description"]) for i, t in enumerate(TIERS)]
    out += [(SECURITY["slug"], build_security(), SECURITY["title"], SECURITY["description"])]
    out += [("use-cases/", build_use_cases(), "AI Agent Use Cases", "Agents for operations, growth and finance teams.")]
    out += [(u["slug"], build_use_case(u), u["title"], u["description"]) for u in USE_CASES]
    out += [(u["slug"], build_landing(u), u["title"], u["description"]) for u in LANDINGS]
    out += [(p["slug"], build_play(p), p["title"], p["description"]) for p in PLAYS]
    out += [("about/", build_about(), "About", "Who we are and how we work.")]
    out += [(EXPERIENCE_SLUG, build_experience(), "Our team's experience",
             "What our team built at other companies, and how we earn trust before we have case studies of our own.")]
    out += [(m["slug"], build_person(m), f"{m['name']}, {m['role']}", m["description"]) for m in TEAM]
    out += [(GUIDES_SLUG, build_guides(), "Guides", "Plain-English guides on where AI agents and automation fit.")]
    out += [(g["slug"], build_guide(g), g["title"], g["description"]) for g in GUIDES]
    out += [(TOOLS_SLUG, build_tools(), "Free tools", "Workflow finder, hours-back calculator and the 4S check.")]
    out += [(CALC_SLUG, build_calculator(), "Hours-back calculator",
             "Estimate how many hours a year one workflow takes, and how many an AI agent could give back.")]
    out += [(DATA_TRUST_SLUG, build_data_trust(), "Security and privacy",
             "How we protect client data in the AI systems we build: approved models, no training, people approve.")]
    out += [(BUILD_SLUG, build_how(), "How we build",
             "What we build, the models, clouds and tools we can work with, and how we test before go-live.")]
    out += [(PROOF_SLUG, build_proof_page(), PROOF_PAGE["title"], PROOF_PAGE["description"])]
    out += [(PRIVACY_SLUG, build_privacy(), "Privacy", "What this website collects and why.")]
    if HUBSPOT_FORM_ID:
        out += [(BOOK_SLUG, build_book(), "Book a free discovery call", "Book a free discovery call.")]
    # Use-case library: generated pages and hubs. Listed in the sitemap; llms.txt lists the hubs, not every page.
    lib_pages = [(c["page"], *build_lib_case(c)) for c in LIB["cases"] if c["own"]]
    hub_pages = [(f"use-cases/{k}/", *build_hub_index(k)) for k in HUB_KINDS]
    hub_pages += [(hub_slug(k, f), *build_hub(k, f)) for (k, f) in LIB["hubs"]]
    out += lib_pages + hub_pages
    check_library({s: b for s, b, *_ in out})
    for tag, end in (("<title>", "</title>"), ('<meta name="description" content="', '"'),
                     ('<meta property="og:title" content="', '"'), ('<meta property="og:description" content="', '"'),
                     ('<meta property="og:image" content="', '"')):
        seen = {}
        for s_, b, *_ in out:
            v = b.split(tag, 1)[1].split(end, 1)[0]
            if v in seen:
                raise SystemExit(f"duplicate {tag!r} on {s_} and {seen[v]}: {v}")
            seen[v] = s_
    limits = []  # the GEO audit's limits, so a long title fails here instead of on the live site
    for s_, b, *_ in out:
        for what, tag, end, lo, hi in (("title", "<title>", "</title>", 15, 65),
                                       ("description", '<meta name="description" content="', '"', 70, 160)):
            n = len(html.unescape(b.split(tag, 1)[1].split(end, 1)[0]))
            if not lo <= n <= hi:
                limits.append(f"  {s_ or '/'}: {what} is {n} characters, not {lo}-{hi}")
    if limits:
        raise SystemExit("titles or descriptions outside search limits:\n" + "\n".join(limits))
    lib_only = {s_ for s_, *_ in lib_pages}
    # The weekly analytics job (career/_analytics fetch-gsc) inspects these URLs for the rollout gates.
    wave_of = {ind: i + 1 for i, (_, inds_) in enumerate(LIBRARY_WAVES) for ind in inds_}
    landings = {u["slug"] for u in LANDINGS}  # still part of their wave, so its gates keep counting them
    lib_urls = [(c["page"], f"wave{wave_of[c['ind']]}") for c in LIB["cases"] if c["own"] or c["page"] in landings]
    lib_urls += [(s_, "hub") for s_, *_ in hub_pages] + [("use-cases/", "hub")]
    (ROOT / "tools" / "library-urls.txt").write_text(
        f"# Live use-case library URLs and their wave, waves 1-{LIBRARY_RELEASED} (written by tools/build.py)\n"
        + "".join(f"{url(x)}\t{w}\n" for x, w in lib_urls))
    curated = [x for x in out if x[0] not in lib_only]
    # Every page under use-cases/ is generated: remove the ones this build no longer makes (unreleased waves,
    # renamed or deleted cases), so they can't linger on the site outside the sitemap.
    written = {slug for slug, *_ in out}
    for f in sorted((ROOT / "use-cases").glob("**/index.html"), reverse=True):
        slug = str(f.parent.relative_to(ROOT)) + "/"
        if slug not in written:
            f.unlink()
            for d in (f.parent, *f.parent.parents):
                if d == ROOT / "use-cases" or any(d.iterdir()):
                    break
                d.rmdir()
    for slug, body, _, _ in out:
        path = ROOT / slug / "index.html"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body)
    card = (ROOT / ASAL_CARD_SLUG / "index.html").read_text()
    if '<meta name="robots" content="noindex' not in card:
        raise SystemExit(f"{ASAL_CARD_SLUG}index.html must be noindex: re-run tools/import_asal_card.py")
    for old, new in REDIRECTS.items():
        path = ROOT / old / "index.html"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(build_redirect(old, new))
    (ROOT / "sitemap.xml").write_text(build_sitemap(lastmods([(s, b) for s, b, *_ in out])))
    (ROOT / "llms.txt").write_text(build_llms([(s, t, d) for s, _, t, d in curated]))
    (ROOT / "llms-full.txt").write_text(build_llms_full(curated))
    cards = render_og_cards()
    (ROOT / GUIDES_SLUG / "feed.xml").write_text(build_guides_feed())
    print(f"wrote {len(out)} pages, sitemap.xml, llms.txt, llms-full.txt, {GUIDES_SLUG}feed.xml; "
          f"{len(OG_CARDS)} social cards ({cards} re-rendered)")


if __name__ == "__main__":
    main()
