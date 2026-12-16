"""Find private values in the text of a picture, with their boxes.

A value can run over several words (a phone number, a card number), so the
search runs on each line of the picture and the result is mapped back to the
words it touches.
"""
import re

MONTHS = "Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec"
KINDS = {
    "email": r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+",
    "link": r"(?:https?://|www\.)\S+",
    "card": r"(?<!\d)(?:\d[ -]?){12,18}\d(?!\d)",
    "iban": r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){2,7}(?: ?[A-Z0-9]{1,3})?\b",
    "phone": r"(?<![\w.])\+\d{8,15}(?!\w)|(?<![\w.])\+?\(?\d{2,5}\)?(?:[ .-]\d{2,5}){2,4}(?!\w)",
    "date": r"\b\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}\b|\b\d{4}-\d{2}-\d{2}\b|\b\d{1,2} (?:%s)[a-z]* \d{4}\b" % MONTHS,
    # sign before or after the amount, a code after it, or no sign at all for 1,250.00 (a sign the
    # reader missed): thousands with commas and two decimals
    "money": r"[£$€¥₹] ?\d[\d,]*(?:\.\d+)?|\b\d[\d,]*(?:\.\d+)? ?(?:[£$€¥₹]|(?:GBP|USD|EUR)\b)"
             r"|\b\d{1,3}(?:,\d{3})+\.\d{2}\b",
    "number": r"\d{6,}",
    "uk-postcode": r"\b[A-Z]{1,2}\d[A-Z\d]? ?\d[A-Z]{2}\b",
    "uk-ni": r"\b[A-CEGHJ-PR-TW-Z]{2} ?\d{2} ?\d{2} ?\d{2} ?[A-D]\b",
}
ORDER = ["email", "link", "iban", "card", "uk-ni", "date", "phone", "money", "uk-postcode", "number"]


def patterns(kinds=(), words=(), regexes=()):
    """[(label, compiled pattern)]. kinds: names from KINDS, or 'all'."""
    out = []
    names = ORDER if "all" in kinds else [k for k in ORDER if k in kinds]
    unknown = [k for k in kinds if k != "all" and k not in KINDS]
    if unknown:
        raise ValueError("unknown kind: %s (known: %s)" % (", ".join(unknown), ", ".join(ORDER)))
    out += [(k, re.compile(KINDS[k], 0 if k.startswith("uk-") or k == "iban" else re.I)) for k in names]
    out += [("word", re.compile(re.escape(w), re.I)) for w in words if w]
    out += [("regex", re.compile(r)) for r in regexes if r]
    return out


def _line(line):
    """(text of the line rebuilt from its words, [(start, end, box)])."""
    text, spans = "", []
    for w in line.get("words") or [{"text": line["text"], "box": line["box"]}]:
        if text:
            text += " "
        spans.append((len(text), len(text) + len(w["text"]), w["box"]))
        text += w["text"]
    return text, spans


def find(page, pats):
    """[{"kind", "text", "boxes", "line"}]: each value found, once (first kind in ORDER wins)."""
    hits = []
    for n, line in enumerate(page["lines"]):
        text, spans = _line(line)
        taken = []
        for kind, pat in pats:
            for m in pat.finditer(text):
                a, b = m.span()
                if a == b or any(a < y and x < b for x, y in taken):
                    continue
                taken.append((a, b))
                hits.append({"kind": kind, "text": m.group(0), "line": n,
                             "boxes": [box for s, e, box in spans if s < b and a < e]})
    return hits


def counts(hits):
    out = {}
    for h in hits:
        out[h["kind"]] = out.get(h["kind"], 0) + 1
    return out


def covered_text(page, pats):
    """The text of the page with every value found replaced by [kind]."""
    out = []
    for line in page["lines"]:
        text, _ = _line(line)
        marks = []
        for kind, pat in pats:
            for m in pat.finditer(text):
                a, b = m.span()
                if a < b and not any(a < y and x < b for x, y, _ in marks):
                    marks.append((a, b, kind))
        for a, b, kind in sorted(marks, reverse=True):
            text = text[:a] + "[%s]" % kind + text[b:]
        out.append(text)
    return "\n".join(out)
