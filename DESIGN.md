---
name: VisionzLab
description: A workflow studio in deep purple ink, acid lime and warm paper.
colors:
  lime: "#e1ff3f"
  ink: "#16052d"
  paper: "#fafaf7"
  white: "#fff"
  muted: "#51485e"
  line: "#d9d5df"
  studio-copy: "#e0d9ec"
  duration: "#cbc0d8"
  lavender: "#f0ecf8"
  ink-hover: "#432667"
typography:
  display:
    fontFamily: "Manrope, Inter, sans-serif"
    fontSize: "clamp(3.7rem, 6.05vw, 5.85rem)"
    fontWeight: 780
    lineHeight: 1.025
    letterSpacing: "-.04em"
  headline:
    fontFamily: "Manrope, Inter, sans-serif"
    fontSize: "clamp(2rem, 3.65vw, 3.35rem)"
    fontWeight: 750
    lineHeight: 1.1
    letterSpacing: "-.035em"
  title:
    fontFamily: "Manrope, Inter, sans-serif"
    fontSize: "1.4rem"
    fontWeight: 750
    lineHeight: 1.2
    letterSpacing: "-.025em"
  body:
    fontFamily: 'Inter, "Inter Fallback", ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif'
    fontSize: "17px"
    fontWeight: 400
    lineHeight: 1.6
  action:
    fontFamily: "Inter, sans-serif"
    fontSize: "1rem"
    fontWeight: 650
    lineHeight: 1.4
  request:
    fontFamily: "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
    fontSize: "0.84rem"
    fontWeight: 400
    lineHeight: 1.55
rounded:
  input: "10px"
  calendar: "12px"
  panel: "18px"
  portrait: "20px"
  illustration: "24px"
  pill: "999px"
spacing:
  chip-gap: "8px"
  control-gap: "12px"
  card-gap: "20px"
  gutter: "clamp(20px, 5vw, 68px)"
  section: "clamp(52px, 6vw, 88px)"
components:
  booking-on-ink:
    backgroundColor: "{colors.lime}"
    textColor: "{colors.ink}"
    typography: "{typography.action}"
    rounded: "{rounded.pill}"
    padding: "16px 24px"
  booking-on-paper:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.white}"
    typography: "{typography.action}"
    rounded: "{rounded.pill}"
    padding: "16px 24px"
  navigation:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.white}"
  finder-input:
    backgroundColor: "{colors.white}"
    textColor: "{colors.ink}"
    rounded: "{rounded.input}"
    padding: "12px 14px"
  example-chip:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    rounded: "{rounded.pill}"
    padding: "6px 12px"
---

# Design System: VisionzLab

## Overview

**Creative North Star: "The Workflow Studio"**

A sculpted paper processor gives automation a physical form. The lime star, machine and headline share a dark ground.
Technical drawings sit on warm paper so the ink outlines stay crisp.

Wide bands of colour separate subjects. Within each band, aligned headings and short paragraphs leave room for the
documents, screens and controls that show how the work gets done.

**Key Characteristics:**

- Lime accents on deep purple ink
- Tight Manrope headings above open Inter text
- Physical objects and legible document examples

## Colors

### Primary

Acid lime picks out the closing phrase of a dark headline, booking actions on ink and full-width section breaks.

### Secondary

Dark purple signals hover on ink buttons. Pale lavender sets off the workflow finder. On ink, lighter lilac carries
supporting copy and a slightly deeper tint distinguishes the film duration.

### Neutral

Deep purple ink doubles as text and a dark canvas. Warm paper carries long passages. White separates fields and cards
from paper and lights up headings on ink. Muted purple supports secondary text on light surfaces. Pale grey rules
divide sections and outline controls.

**The Focus Rule.** Use a lime focus ring on ink and an ink ring on light surfaces.

## Typography

Use the display size for the studio headline. Standard page headings use Manrope at 750 with a smaller range
(2.4rem to 4.65rem). Section headlines and card titles step down in size and loosen the tracking.
Stage cards lead with the names Strategy, Solution, Scale and Sustain. Keep Inter prose
to 62ch and use the heavier action weight for booking links. Set sample requests in monospace
to retain the line breaks and spacing of the original email.

## Layout

Centre the page within 1360px including fluid gutters. The studio splits copy and illustration 51/49.
At 1080px the menu collapses and the finder stacks. At 860px the studio and film stack, with studio type scaling
from 2.45rem to 4.7rem. At 600px the two studio actions sit on separate lines.

## Elevation & Depth

The machine carries its own shading. Thin rules (1px) define the flat film panel. On hover, booking links rise
2px and linked cards rise 4px. Reduced motion removes both lifts and smooth scrolling.

## Shapes

Use pill ends for actions and example chips, smaller corners for text fields and broader curves for cards and film.
Keep the four-point star and its smaller sparkle together. Clip arrows from the text colour, rotating the header
arrow up 45 degrees. FAQ controls use the same technique to switch from a plus to a minus when expanded.

## Components

- **Booking links** end in a right arrow. On ink, lime turns white on hover. On paper, ink lightens to purple.
- **Navigation** stays at the top. Links turn lime on hover and a lime underline marks the current page.
  The compact menu opens a scrollable paper panel.
- **Finder fields** share a wrapping row with the submit button. The focus outline sits 3px outside the field.
- **Example chips** wrap below the field and turn lime on hover. Selecting one runs that search.

## Do's and Don'ts

### Do

- Do keep the team experience label beside the single-colour logos.
- Do label concept examples and invented data where they appear.

### Don't

- Don't put lime text on warm paper.
- Don't replace the workflow illustrations with stock photos or generic robots.

**Artwork provenance.** `public/art/workflow-machine.webp` is an original ImageGen illustration made for VisionzLab
using `public/art/hero-agents.webp` as reference. `public/art/workflow-machine-800.webp` is its smaller rendition.
All other imagery is reused from the existing site.
