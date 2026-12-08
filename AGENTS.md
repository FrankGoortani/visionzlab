# VisionzLab Agent Instructions

## Site generator (added 2026-10-06)

The site is now multi-page. **Do not hand-edit generated pages.** All pages (`index.html` and every
`*/index.html`), `sitemap.xml` and `llms.txt` are written by `python3 tools/build.py` (stdlib only) from
the content in that script; shared styles live in `site.css`. Edit content in `tools/build.py`, run it,
and commit the generated output — GitHub Pages serves the files as-is, there is no deploy-time build.
Contact URL and analytics host are constants at the top of `tools/build.py`.

Booking form (added 2026-10-14): every "Book" button goes to `/book/`, which embeds VisionzLab's HubSpot form
(portal `343785035`, region `na3`, form `b480b50f-caa3-41e0-954c-d94193f284e3`; constants `HUBSPOT_*` in
`tools/build.py`). The page passes the lead source to HubSpot as `?vzl_ref=<ref>`, which fills the form's hidden
`vzl_ref` contact field, and the `ref` names on buttons (`home-nav`, `sprint`, ...) are the values that land in
HubSpot. Don't rename `vzl_ref`, drop the `data-ref` values, or replace the embed without updating the HubSpot form
and its record (`foundation/visionzlab/crm/HUBSPOT_ACCOUNT.md` in the VisionzLab business repo). Setting
`HUBSPOT_FORM_ID = ""` falls back to `CONTACT_URL`.
After a successful submission (`hs-form-event:on-submission:success`), `/book/` reveals a scheduler below the form so
the visitor books a time in the same visit (added 2026-11-02). `HUBSPOT_MEETINGS_URL` (HubSpot Meetings, Frank's
`frank-goortani` link, 60 min, synced to his Google Calendar) wins: the booking is logged on the HubSpot contact,
and name/email are prefilled from the form. `BOOKING_CALENDAR_URL` (Google appointment page) is the fallback;
`""` on both turns it off. umami logs `booking_calendar_shown`.

Positioning rule: the site is brand-led. No individual's name, employer or personal contact details
appear on it, except the team pages under `/team/` (`TEAM` in `tools/build.py`; linked from the footer and About).
Frank's page never says "CTO" and never names his current employer. The homepage client ribbon (`CLIENTS`) is the
one place past clients and employers are named; its logos live in `public/clients/`, recoloured to ink.


This repository contains the static VisionzLab marketing website. It is primarily HTML and CSS, with reusable snippets in `components/` and assets in `public/`. Use `CLAUDE.md` for background, but follow this file first for Codex workflow.

## Adding a use case or industry page (added 2026-11-01)

Use cases (`USE_CASES`) and industry pages (`PLAYS`) are added continuously. Each new entry needs:

1. **`"question": (question, answer)`**: the question an owner would type into ChatGPT or Google, in their words
   ("How can a distributor stop retyping orders from email into the ERP?"), answered directly in 1–3 sentences.
   It becomes the page's first FAQ and FAQPage entry. `check_questions()` fails the build without it.
2. The usual fields (`title` ≤ 52 chars so the full title stays ≤ 65, `description` 120–155 chars, `lead`, `for`,
   `does`, `people`, `tiers`, `faq`). Name what stays with people; describe practice, never client history.
3. A `FINDER` entry with the words a visitor might type, and the page in the relevant `PLAYS[...]["uses"]`.
4. Run `python3 tools/build.py`, then the GEO audit, and after the deploy regenerate the probe set:
   `python3 -I ../_analytics/scripts/prompts-from-site.py https://visionzlab.com > ../_analytics/prompts/visionzlab-pages.tsv`
   (see the career workspace skill `ai-visibility`).

**Landing page for a library case** (added 2026-12-08): add an entry to `LANDINGS`. It replaces the generated page at
the same URL, so the two never compete in search. Link it from the industry page's `uses` and add a `FINDER` entry.
Landings stay out of the footer and the featured list, and their analytics locations start with `lp-`.

Who we serve (`WHO_WE_SERVE`) and the pricing model (`PRICING_SUMMARY`, per-tier `priced`) are stated once and reused.
Never publish rates.

## Project Map

- `index.html` - main single-page site.
- `site.css` - all styles (generated pages share it).
- `tools/build.py` - generates every page, `sitemap.xml` and `llms.txt`.
- `public/` - icons and static assets.
- `CNAME`, `sitemap.xml`, `robots.txt`, `llms.txt` - deployment and discovery metadata.

## Coding Style

- Indent using **two spaces**; do not use tabs.
- Keep line length under **120 characters** when possible.
- File and directory names should use **kebab-case**.
- Place all images and icons in the `public/` folder.
- Keep the site static unless the user explicitly asks for a build pipeline.
- Preserve relative asset paths for GitHub Pages compatibility.
- Preserve SEO, CNAME, sitemap, robots, and tracking snippets unless the task is about those files.

## Contribution Guidelines

- Avoid committing the `node_modules/` directory or other generated files.
- Keep commits small and descriptive.
- Add or change pages in `tools/build.py`, run it, and commit the generated output.
- Nothing private in this repo: it is public and GitHub Pages serves it.
- Check mobile responsiveness when changing layout or navigation.

## Testing / Build

There are currently no automated tests or build scripts. If you add a build step or other checks in the future, run them locally before committing.

For manual validation:

```bash
python3 -m http.server 8000
```

Then inspect `http://localhost:8000` for desktop/mobile layout, links, console errors, and CTA behavior.

## Design DNA (2026-10-06)

Acid-lime editorial neo-brutalism with isometric technical line-art.

- Palette: lime `#E1FF3F`, ink `#16052D`, paper `#FAFAF7` (plus white). No gradients, glows, glass or soft shadows.
- 2.5px ink borders; hard offset shadow only on hover. Large Inter headings at weight 600 (not heavier) with a lime highlight bar; wordmark at 500. Logo: lime four-point star plus small sparkle, ink outline (`public/logo.svg`).
- Alternate paper and lime sections; ink for the stats strip and CTA band.
- Illustrations live in `public/art/`: off-white background, ink outlines, lime/white fills, halftone dot shadows, no text.
  New ones are generated with Codex using the existing art as the style reference, then converted to WebP.
- Never: generic robots, neural-brain imagery, purple/blue AI aesthetics, stock photos or invented metrics. Client logos appear only in the homepage ribbon, in ink.
