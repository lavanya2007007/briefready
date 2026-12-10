"""BriefReady — Python / Flask version of the rule-based analyser.

Same rules as the live static page (index.html): paste a vague client
request, get Confirmed / Unclear / Missing with the exact quoted phrase
as evidence, never inventing dates, styles or features.

Run it:
    pip install -r requirements.txt
    python app.py
Then open http://127.0.0.1:5000

- GET  /              serves index.html (the same static page)
- POST /api/analyze   JSON {"text": "..."} ->
                      {"confirmed": [...], "unclear": [...], "missing": [...],
                       "counts": {"confirmed": n, "unclear": n, "missing": n},
                       "limited_review": true/false, "category": "digital"|"design"|"generic"}

No login, no database, no storage. Nothing pasted is saved.
"""

import json
import os
import re
from flask import Flask, jsonify, request, send_from_directory

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MAX_CHARS = 4000

app = Flask(__name__)

# ---------------------------------------------------------------------------
# Data tables (identical to the JavaScript analyser in index.html)
# ---------------------------------------------------------------------------

VAGUE_WORDS = [
    ("user-friendly", "style", "\u201cUser-friendly\u201d is a goal, not a specification \u2014 it needs the tasks users must be able to complete."),
    ("a few", "quantity", "\u201cA few\u201d is not an exact number \u2014 the exact count is needed."),
    ("modern", "style", "\u201cModern\u201d can mean a different style to each person \u2014 it needs an example or reference."),
    ("simple", "style", "\u201cSimple\u201d does not say what to include or what to leave out."),
    ("soon", "time", "\u201cSoon\u201d is not a date \u2014 an exact deadline date is needed."),
    ("quickly", "time", "\u201cQuickly\u201d is not a date \u2014 an exact deadline date is needed."),
    ("asap", "time", "ASAP is not a date \u2014 an exact deadline date is needed."),
    ("urgent", "time", "\u201cUrgent\u201d shows priority but gives no actual date."),
    ("fast", "time", "\u201cFast\u201d gives no exact time or date."),
    ("premium", "style", "\u201cPremium\u201d is a quality claim, not a specification \u2014 it needs examples of what premium means here."),
    ("clean", "style", "\u201cClean\u201d is a style opinion \u2014 it needs a reference example."),
    ("attractive", "style", "\u201cAttractive\u201d is a matter of taste \u2014 it needs a reference example."),
    ("some", "quantity", "\u201cSome\u201d does not say how much or how many."),
    ("good", "style", "\u201cGood\u201d does not define a standard that can be checked."),
    ("best", "style", "\u201cBest\u201d does not define a standard that can be checked."),
    ("professional", "style", "\u201cProfessional\u201d is a general impression, not a specification."),
    ("nice", "style", "\u201cNice\u201d is a matter of taste \u2014 it needs a reference example."),
    ("great", "style", "\u201cGreat\u201d does not define a standard that can be checked."),
    ("beautiful", "style", "\u201cBeautiful\u201d is a matter of taste \u2014 it needs a reference example."),
    ("elegant", "style", "\u201cElegant\u201d is a style opinion \u2014 it needs a reference example."),
    ("stylish", "style", "\u201cStylish\u201d is a style opinion \u2014 it needs a reference example."),
    ("sleek", "style", "\u201cSleek\u201d is a style opinion \u2014 it needs a reference example."),
    ("minimal", "style", "\u201cMinimal\u201d does not say what to include or what to leave out."),
    ("creative", "style", "\u201cCreative\u201d does not describe a checkable result \u2014 it needs an example."),
    ("unique", "style", "\u201cUnique\u201d does not say what should be different \u2014 it needs an example."),
    ("trendy", "style", "\u201cTrendy\u201d changes with time and taste \u2014 it needs a reference example."),
    ("fancy", "style", "\u201cFancy\u201d is a matter of taste \u2014 it needs a reference example."),
    ("catchy", "style", "\u201cCatchy\u201d is a matter of taste \u2014 it needs a reference example."),
    ("awesome", "style", "\u201cAwesome\u201d does not define a standard that can be checked."),
    ("cool", "style", "\u201cCool\u201d is a matter of taste \u2014 it needs a reference example."),
    ("decent", "style", "\u201cDecent\u201d does not define a standard that can be checked."),
    ("proper", "style", "\u201cProper\u201d does not say what the correct result looks like."),
    ("basic", "style", "\u201cBasic\u201d does not say what to include or what to leave out."),
    ("standard", "style", "\u201cStandard\u201d does not name which standard \u2014 it needs the details."),
    ("flexible", "style", "\u201cFlexible\u201d does not say what can change and what cannot."),
    ("several", "quantity", "\u201cSeveral\u201d is not an exact number \u2014 the exact count is needed."),
    ("various", "quantity", "\u201cVarious\u201d does not list what is included \u2014 the exact items are needed."),
    ("multiple", "quantity", "\u201cMultiple\u201d is not an exact number \u2014 the exact count is needed."),
    ("many", "quantity", "\u201cMany\u201d is not an exact number \u2014 the exact count is needed."),
    ("a lot of", "quantity", "\u201cA lot of\u201d is not an exact amount \u2014 the exact count is needed."),
    ("lots of", "quantity", "\u201cLots of\u201d is not an exact amount \u2014 the exact count is needed."),
    ("shortly", "time", "\u201cShortly\u201d is not a date \u2014 an exact deadline date is needed."),
    ("immediately", "time", "\u201cImmediately\u201d is not a date \u2014 an exact deadline date is needed."),
    ("right away", "time", "\u201cRight away\u201d is not a date \u2014 an exact deadline date is needed."),
]

DELIVERABLES = [
    (r"mobile app", "Mobile app", "digital"),
    (r"landing page", "Landing page", "digital"),
    (r"online store|e-?commerce (site|website|store)", "Online store", "digital"),
    (r"website|web site|webpage|web page", "Website", "digital"),
    (r"\bapp\b", "App", "digital"),
    (r"business card", "Business card", "design"),
    (r"\blogo\b", "Logo", "design"),
    (r"\bposter\b", "Poster", "design"),
    (r"\bbanner\b", "Banner", "design"),
    (r"\bbrochure\b", "Brochure", "design"),
    (r"\bflyer\b", "Flyer", "design"),
    (r"\bpresentation\b", "Presentation", "design"),
]

FEATURES = [
    (r"contact form", "Contact form"),
    (r"booking system", "Booking system"),
    (r"\bbookings?\b", "Bookings"),
    (r"online payments?|payment gateway", "Online payments"),
    (r"\blog ?in\b", "Login"),
    (r"sign[- ]?up", "Sign-up"),
    (r"\bgallery\b", "Gallery"),
    (r"\bblog\b", "Blog"),
    (r"live chat", "Live chat"),
    (r"\bsearch\b", "Search"),
    (r"shopping cart", "Shopping cart"),
    (r"\bcheckout\b", "Checkout"),
    (r"\bnewsletter\b", "Newsletter signup"),
    (r"\bappointments?\b", "Appointments"),
]

COLOURS = ["red", "blue", "green", "gold", "golden", "black", "white", "pink",
           "purple", "orange", "yellow", "silver", "brown", "grey", "gray",
           "navy", "teal", "maroon", "cream"]

MONTH_RE = ("january|february|march|april|may|june|july|august|september|october|"
            "november|december|jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec")

NUMWORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
            "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11,
            "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15,
            "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19,
            "twenty": 20}

MONTH_NUM = {"january": 1, "february": 2, "march": 3, "april": 4, "may": 5,
             "june": 6, "july": 7, "august": 8, "september": 9, "october": 10,
             "november": 11, "december": 12, "jan": 1, "feb": 2, "mar": 3,
             "apr": 4, "jun": 6, "jul": 7, "aug": 8, "sep": 9, "sept": 9,
             "oct": 10, "nov": 11, "dec": 12}

# ---------------------------------------------------------------------------
# Helpers (mirrors the JavaScript functions of the same names)
# ---------------------------------------------------------------------------

def normalize_date_key(quote):
    """One canonical key per calendar date, so '20 December' and
    'December 20' are the same date, not a conflict."""
    s = re.sub(r"\s+", " ", (quote or "").lower()).strip()
    m = re.match(r"^(\d{1,2})[/\-](\d{1,2})(?:[/\-](\d{2,4}))?$", s)
    if m:
        year = ""
        if m.group(3):
            year = ("20" + m.group(3)) if len(m.group(3)) == 2 else m.group(3)
        return "%d-%d-%s" % (int(m.group(1)), int(m.group(2)), year)
    day_m = re.search(r"\b(\d{1,2})(?:st|nd|rd|th)?\b", s)
    month_m = re.search(r"\b(" + MONTH_RE + r")\b", s, re.I)
    if day_m and month_m:
        year_m = re.search(r"\b(\d{4})\b", s)
        mn = MONTH_NUM.get(month_m.group(1).lower())
        if mn:
            return "%d-%d-%s" % (int(day_m.group(1)), mn,
                                 year_m.group(1) if year_m else "")
    return s


def find_dates(text):
    out, seen = [], set()
    patterns = [
        r"\b\d{1,2}(?:st|nd|rd|th)?\s+(?:" + MONTH_RE + r")\b(?:\s*,?\s*\d{4})?",
        r"\b(?:" + MONTH_RE + r")\s+\d{1,2}(?:st|nd|rd|th)?\b(?:\s*,\s*\d{4})?",
        r"\b\d{1,2}[/\-]\d{1,2}(?:[/\-]\d{2,4})?\b",
    ]
    for pat in patterns:
        for m in re.finditer(pat, text, re.I):
            key = normalize_date_key(m.group(0))
            if key not in seen:
                seen.add(key)
                out.append({"quote": m.group(0), "index": m.start()})
    out.sort(key=lambda d: d["index"])
    filtered = []
    for d in out:
        overlaps = any(d["index"] < e["index"] + len(e["quote"])
                       and e["index"] < d["index"] + len(d["quote"])
                       for e in filtered)
        if not overlaps:
            filtered.append(d)
    return filtered


def find_rel_dates(text):
    """Weekday names and relative phrases ('Friday', 'next Friday',
    'this week', 'end of month') are deadline hints, not exact dates."""
    out, seen = [], set()
    pat = (r"\b(?:(?:next|this|coming)\s+)?(?:monday|tuesday|wednesday|thursday|"
           r"friday|saturday|sunday)\b|\b(?:this week|next week|end of (?:the )?"
           r"(?:month|week)|tomorrow|today|tonight)\b")
    for m in re.finditer(pat, text, re.I):
        key = re.sub(r"\s+", " ", m.group(0).lower()).strip()
        if key not in seen:
            seen.add(key)
            out.append({"quote": m.group(0), "index": m.start()})
    out.sort(key=lambda d: d["index"])
    return out


def find_page_counts(text):
    out, seen = [], set()
    num_alt = r"\d+|" + "|".join(NUMWORDS.keys())
    pat = (r"\b(" + num_alt + r")\s*-\s*(pages?|screens?)\b|"
           r"\b(" + num_alt + r")\s+(pages?|screens?)\b")
    for m in re.finditer(pat, text, re.I):
        num_word = (m.group(1) or m.group(3)).lower()
        num = NUMWORDS.get(num_word) or int(num_word)
        unit = (m.group(2) or m.group(4)).lower().rstrip("s")
        key = "%d %s" % (num, unit)
        if key not in seen:
            seen.add(key)
            value = "%d %s%s" % (num, unit, "" if num == 1 else "s")
            out.append({"quote": m.group(0), "value": value, "num": num,
                        "index": m.start()})
    return out


def is_negated(text, index):
    """True when the match is negated ('No need for a business card')."""
    before = text[max(0, index - 34):index].lower()
    first = re.search(
        r"(no need for|don'?t need|do not need|doesn'?t need|not need|no|not|"
        r"never|without)\s+(a\s+|an\s+|the\s+)?$", before)
    second = (re.search(
        r"(no need for|don'?t need|do not need)\s+(a\s+|an\s+|the\s+)?"
        r"[a-z ]{0,20}$", before) is not None
        and len(before) > 0 and "need" in before)
    return bool(first) or second


# ---------------------------------------------------------------------------
# The analyser
# ---------------------------------------------------------------------------

def analyze(raw_text):
    """Analyse one pasted request. Returns a dict with confirmed / unclear /
    missing lists (each item carries the exact quoted phrase as evidence),
    plus counts, category, date_conflict and limited_review flags."""
    text = (raw_text or "").strip()
    lower = text.lower()
    confirmed, unclear, missing = [], [], []

    def quote_ok(q):
        return bool(q) and q.lower() in lower

    def add_confirmed(label, quote, **extra):
        if not quote_ok(quote):      # quote-or-drop
            return None
        item = {"label": label, "quote": quote}
        item.update(extra)
        confirmed.append(item)
        return item

    # --- Vague words -> Unclear (one per distinct word) ---
    vague_found = []
    for word, kind, reason in VAGUE_WORDS:
        m = re.search(r"\b" + re.escape(word) + r"\b", text, re.I)
        if m:
            vague_found.append({"word": word, "kind": kind, "reason": reason,
                                "quote": m.group(0), "index": m.start()})
    for v in vague_found:
        unclear.append({"label": "Vague wording: \u201c%s\u201d" % v["quote"],
                        "quote": v["quote"], "reason": v["reason"],
                        "kind": v["kind"], "vagueKind": v["kind"]})

    # --- Deliverables (negation-aware) ---
    deliverables, seen_del = [], set()
    for pattern, label, cat in DELIVERABLES:
        m = re.search(pattern, text, re.I)
        if m and label not in seen_del and not is_negated(text, m.start()):
            seen_del.add(label)
            f = add_confirmed("Deliverable: " + label, m.group(0),
                              type="deliverable", cat=cat, value=label)
            if f:
                deliverables.append(f)
    if any(d["cat"] == "digital" for d in deliverables):
        category = "digital"
    elif any(d["cat"] == "design" for d in deliverables):
        category = "design"
    else:
        category = "generic"

    # --- Dates (conflict-aware, incl. weekday & relative mentions) ---
    mentions = ([{"quote": d["quote"], "index": d["index"], "absolute": True}
                 for d in find_dates(text)] +
                [{"quote": d["quote"], "index": d["index"], "absolute": False}
                 for d in find_rel_dates(text)])
    mentions.sort(key=lambda d: d["index"])
    dates = mentions
    date_conflict = len(mentions) > 1
    date_confirmed = None
    if len(mentions) == 1 and mentions[0]["absolute"]:
        date_confirmed = add_confirmed("Deadline: " + mentions[0]["quote"],
                                       mentions[0]["quote"],
                                       type="date", value=mentions[0]["quote"])
    elif len(mentions) == 1:
        # A lone weekday / relative phrase is a deadline hint, not an exact
        # date: it goes to Unclear and never becomes the brief's deadline.
        rel = mentions[0]
        rel_reason = ("\u201c%s\u201d is not an exact calendar date \u2014 "
                      "the exact deadline date is needed." % rel["quote"])
        vague_found.append({"word": rel["quote"].lower(), "kind": "time",
                            "reason": rel_reason, "quote": rel["quote"],
                            "index": rel["index"]})
        unclear.append({"label": "Vague wording: \u201c%s\u201d" % rel["quote"],
                        "quote": rel["quote"], "reason": rel_reason,
                        "kind": "time", "vagueKind": "time"})
    elif date_conflict:
        unclear.append({
            "label": "Conflict: two different deadlines were given",
            "quote": "  \u00b7  ".join(d["quote"] for d in mentions),
            "reason": ("Both deadlines appear in the request. BriefReady does "
                       "not choose between them \u2014 the client must confirm "
                       "the correct deadline."),
            "kind": "conflict", "conflict": True})

    # --- Page / screen counts (conflict-aware) ---
    counts = find_page_counts(text)
    count_conflict = len(counts) > 1
    count_confirmed = None
    if len(counts) == 1:
        count_confirmed = add_confirmed("Size: " + counts[0]["value"],
                                        counts[0]["quote"],
                                        type="count", value=counts[0]["value"])
    elif count_conflict:
        unclear.append({
            "label": "Conflict: two different page/screen counts were given",
            "quote": "  \u00b7  ".join(c["quote"] for c in counts),
            "reason": ("Both counts appear in the request. BriefReady does not "
                       "choose between them \u2014 the client must confirm the "
                       "correct count."),
            "kind": "conflict", "conflict": True})

    # --- Features ---
    features, seen_feat = [], set()
    for pattern, label in FEATURES:
        m = re.search(pattern, text, re.I)
        if m and label not in seen_feat and not is_negated(text, m.start()):
            seen_feat.add(label)
            f = add_confirmed("Feature: " + label, m.group(0),
                              type="feature", value=label)
            if f:
                features.append(f)

    # --- Quantities (e.g. 3 variants, three options, 100 copies) ---
    quantities = []
    num_alt = r"\d+|" + "|".join(NUMWORDS.keys())
    qre = re.compile(r"\b(?:" + num_alt + r")\s+"
                     r"(copies|variants|versions|designs|pieces|items|options|choices)\b",
                     re.I)
    for qm in qre.finditer(text):
        if is_negated(text, qm.start()):
            continue
        qf = add_confirmed("Quantity: " + qm.group(0), qm.group(0),
                           type="quantity", value=qm.group(0))
        if qf:
            quantities.append(qf)

    # --- Content owner / responsibility ---
    content_owner = None
    owner_patterns = [
        (r"\bI will (give|provide|send|supply|share)\b[^.,;]*",
         "The client will provide materials"),
        (r"\bI have (the )?(photos|images|pictures|logo|text|content|videos|files)\b[^.,;]*",
         "The client already has materials"),
        (r"\bclient will (give|provide|send|supply|share)\b[^.,;]*",
         "The client will provide materials"),
        (r"\byou (will|need to|have to) (create|write|design|make|provide)\b[^.,;]*",
         "The supplier creates the content"),
        (r"\bwe will (give|provide|send|supply|share)\b[^.,;]*",
         "The client will provide materials"),
    ]
    for pattern, who in owner_patterns:
        om = re.search(pattern, text, re.I)
        if om:
            content_owner = add_confirmed("Content & materials: " + who,
                                          om.group(0).strip(),
                                          type="content", value=who)
            break

    # --- Colours (concrete) ---
    colours_found = []
    for c in COLOURS:
        m = re.search(r"\b" + c + r"\b", text, re.I)
        if m and not is_negated(text, m.start()):
            f = add_confirmed("Colour mentioned: " + c, m.group(0),
                              type="colour", value=c)
            if f:
                colours_found.append(f)

    # --- Size / file format (concrete) ---
    format_found = None
    fm = re.search(r"\b(A4|A5|PNG|JPG|JPEG|PDF|SVG)\b", text, re.I)
    if fm:
        format_found = add_confirmed("Format mentioned: " + fm.group(0).upper(),
                                     fm.group(0),
                                     type="format", value=fm.group(0).upper())

    # --- Missing: checklist depends on project type ---
    # A vague time word ("quickly", "soon", "ASAP") already puts the deadline
    # in Unclear, so it is not counted again as Missing.
    has_vague_time = any(v["kind"] == "time" for v in vague_found)
    has_vague_style = any(v["kind"] == "style" for v in vague_found)
    deadline_missing = not date_confirmed and not date_conflict and not has_vague_time
    acceptance_stated = bool(re.search(
        r"\b(done when|accepted when|complete when|finished when|sign[- ]?off|"
        r"acceptance criteria)\b", text, re.I))
    name_given = bool(re.search(
        r"(\"[^\"]{2,}\"|'[^']{2,}'|\bcalled\b|\bnamed\b|\bname is\b|"
        r"\bshop name\b|\bbusiness name\b|\bbrand name\b)", text, re.I))

    def add_missing(key, label, field_checked):
        missing.append({"key": key, "label": label, "fieldChecked": field_checked})

    if not deliverables:
        add_missing("deliverable", "Deliverable \u2014 what exactly needs to be made",
                    "Deliverable")
    if category == "digital":
        if deadline_missing:
            add_missing("deadline", "Exact deadline date", "Deadline")
        if not count_confirmed and not count_conflict:
            add_missing("pages", "Number of pages / screens", "Pages / screens")
        if not features:
            add_missing("features", "Features / functionality", "Features")
        if not content_owner:
            add_missing("content", "Content & materials \u2014 who provides them",
                        "Content owner")
        if not has_vague_style and not colours_found:
            add_missing("style", "Style / look \u2014 what it should look like",
                        "Style / look")
        if not acceptance_stated:
            add_missing("acceptance",
                        "Definition of done \u2014 what counts as finished and accepted",
                        "Definition of done")
    elif category == "design":
        if deadline_missing:
            add_missing("deadline", "Exact deadline date", "Deadline")
        if not name_given:
            add_missing("nametext", "Name / exact text the design must carry",
                        "Name / logo text")
        if not format_found:
            add_missing("size", "Size / file format for the final files",
                        "Size / format")
        if not colours_found:
            add_missing("colours", "Colours / brand details", "Colours")
    else:
        if deadline_missing:
            add_missing("deadline", "Exact deadline date", "Deadline")
        if not quantities and not count_confirmed:
            add_missing("quantity", "Quantity / scope \u2014 how many are needed",
                        "Quantity")
        if not features:
            add_missing("features", "Details / features it must have", "Features")
        if not content_owner:
            add_missing("content", "Content & materials \u2014 who provides them",
                        "Content owner")
        if not acceptance_stated:
            add_missing("acceptance",
                        "Definition of done \u2014 what counts as finished and accepted",
                        "Definition of done")

    return {
        "text": text,
        "confirmed": confirmed,
        "unclear": unclear,
        "missing": missing,
        "deliverables": [d["value"] for d in deliverables],
        "features": [f["value"] for f in features],
        "quantities": [q["value"] for q in quantities],
        "date_confirmed": date_confirmed["value"] if date_confirmed else None,
        "date_conflict": date_conflict,
        "dates": [d["quote"] for d in dates],
        "count_confirmed": count_confirmed["value"] if count_confirmed else None,
        "count_conflict": count_conflict,
        "content_owner": content_owner["value"] if content_owner else None,
        "colours": [c["value"] for c in colours_found],
        "format": format_found["value"] if format_found else None,
        "category": category,
        "limited_review": len(deliverables) == 0,
        "counts": {"confirmed": len(confirmed),
                   "unclear": len(unclear),
                   "missing": len(missing)},
    }


# ---------------------------------------------------------------------------
# Flask routes
# ---------------------------------------------------------------------------

@app.route("/")
def home():
    """Serve the same static page judges open from the live link."""
    return send_from_directory(BASE_DIR, "index.html")


@app.route("/api/analyze", methods=["POST"])
def api_analyze():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not isinstance(data.get("text"), str):
        return jsonify({"error": "Send JSON like {\"text\": \"...\"}."}), 400
    text = data["text"].strip()
    if not text:
        return jsonify({"error": "Please paste a project request first."}), 400
    if len(text) > MAX_CHARS:
        return jsonify({"error": "That request is over %d characters. "
                                 "Please shorten it and try again."
                                 % MAX_CHARS}), 400
    result = analyze(text)
    return jsonify({
        "confirmed": result["confirmed"],
        "unclear": result["unclear"],
        "missing": result["missing"],
        "counts": result["counts"],
        "limited_review": result["limited_review"],
        "category": result["category"],
    })


if __name__ == "__main__":
    # No login, no database, no storage — just the analyser on localhost.
    app.run(host="127.0.0.1", port=5000, debug=False)
