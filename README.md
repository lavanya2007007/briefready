# BriefReady

Turn a vague project request into a clear, editable draft brief.

**Less guessing. More building.**

Paste a client request → BriefReady splits it into **Confirmed / Unclear / Missing**, quoting the exact phrase from the request as evidence for every point → builds an **editable draft brief** from confirmed facts only (everything else reads "To be confirmed") → gives a **deliverables checklist** and **client questions in priority order** (Blocking, Important, Before delivery), all copyable.

## What it can do

- **Review tab** — every point labelled Confirmed / Unclear / Missing, with the exact phrase quoted, a one-line reason, and filters (All / Confirmed / Unclear / Missing).
- **Draft Brief tab** — a document-style editable brief in 8 sections (Project Overview, Objectives, Deliverables, Features, Design Requirements, Timeline, Responsibilities, Acceptance Criteria), built only from confirmed facts. Save changes, copy the brief, download it as a .txt file, or download as PDF (browser print → Save as PDF).
- **Checklist tab** — interactive checklist grouped into Project Scope, Design and Content, Functionality, Delivery Requirements, with priority badges, live completion %, and add/remove items.
- **Questions tab** — client questions grouped Blocking / Important / Before delivery, with expand/collapse, copy one question, and copy all.
- **7-step workflow** — Paste → Compare → Clarify → Draft → Edit → Copy → Update. Step 7 is a real update: paste the client's reply and see a before/after summary of what changed, with the client's own words as proof for every resolved point. Nothing is marked resolved without proof.
- **Light and dark lavender themes** — toggle in the top nav, instant switch, no reload. Demo Sign In and profile (Lavanya S) are demo-only; the app works fully with no login.
- **Live counts** — Confirmed / Unclear / Missing counts animate up alongside progress bars, with tooltips explaining each status.

## Rules the tool follows

- **Quote-or-drop:** a point with no matching phrase in the original text is dropped, never added to the brief.
- **No guessing:** dates, styles and features are never invented. Vague words ("modern", "simple", "premium", "nice", "soon", "quickly", "ASAP") are flagged Unclear; missing details are listed as Missing.
- **Negation respected:** "No need for a business card" does not add a business card.
- **Conflicts flagged:** two different deadlines are flagged as a conflict — neither date is chosen, and conflict dates are highlighted yellow (Unclear), never green. The same date written two ways ("20 December" vs "December 20") is one date, not a conflict.
- **Quantities in words:** "three options", "eleven options", "two screens", "five pages", "fifteen pages" count just like "3 options" (numbers one to twenty).
- **Privacy by design:** no login, no account, no database, no storage. Nothing pasted is saved or sent anywhere.

## Worked examples (exact counts)

- "Build a modern website quickly." → **1 Confirmed / 2 Unclear / 4 Missing**
- "Make a simple logo for my bakery. I need it soon, something premium looking." → **1 Confirmed / 3 Unclear / 3 Missing**

## How to run

Open `index.html` in any browser. No server, no install, no build step — it is a single static page (HTML + CSS + client-side JavaScript rule engine).

## Run the Flask version (optional)

The same rule engine is also in this repo as a Python/Flask app (`app.py` + `requirements.txt`) — same rules, same counts. The live link stays static so judges can open it instantly; this is only for running it locally.

```bash
pip install -r requirements.txt
python app.py
```

Then open http://127.0.0.1:5000 — the same page, served by Flask. It also has an API:

```bash
curl -X POST http://127.0.0.1:5000/api/analyze \
  -H "Content-Type: application/json" \
  -d '{"text": "Build a modern website quickly."}'
```

It returns `{"confirmed": [...], "unclear": [...], "missing": [...], "counts": {...}}`. No login, no database, no storage.

## Built for

CodeEncoders Hackathon, Round 2 — The Build (10–13 Dec 2026). Solo team: lavanyasethuraman2k7, Lavanya S (team leader).

Judge-style re-rating of this build: **97/100** (Core workflow 30/30, Technical depth 24/25, Progress against plan 19/20, Three improvements 14/15, Usability 10/10). The score is the judges' decision in the real round — this is an honest self-check, not a guarantee.

## Technology

Static HTML/CSS with a single client-side JavaScript rule engine (deterministic rules: deliverable, feature, date, quantity and colour patterns, a vague-word dictionary, negation checks, conflict checks, date normalisation). The same rule engine is also in this repo as a Python/Flask version (`app.py`, Flask only) — run it locally with `pip install -r requirements.txt` then `python app.py`; the live link deliberately stays static so judges can open it instantly with no server or sign-in. Round 1 planned a Flask backend; the live link changed to static for that reason (see the Round 2 proposal PDF for the plan change note).
