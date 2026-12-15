"""localpix: handle pictures on your own machine, without sending them to any online or LLM system.

    import localpix
    page = localpix.read("shot.png")                     # text, lines, words, boxes
    localpix.report("shot.png")                          # what is in it: counts only, no values
    localpix.cover("shot.png", "safe.png", kinds=["all"])  # black boxes over private values
    localpix.report("scan.pdf", pages="1-3")             # PDFs too: each page is read as a picture
"""
from .reader import read, read_bytes, text, backend, NoReader
from .find import find as find_values, patterns, counts, covered_text, KINDS
from . import find, reader, edit, pdf
from .reader import read_pages
from .edit import cover, crop, strip, hidden, to_pdf

__version__ = "0.1.0"


def report(path, kinds=("all",), words=(), regexes=(), languages=(), pages=None):
    """What a picture or a PDF holds, without any of its text: size, hidden data, and how many
    private values of each kind the reader sees. Safe to hand to an assistant."""
    pats = patterns(kinds, words, regexes)
    if pdf.is_pdf(path):
        inf = pdf.info(path)
        nums = pdf.numbers(pages, inf["pages"])
        out = {"format": "PDF", "pages": inf["pages"], "pages_read": nums,
               "text_layer": None if inf["text"] is None else any(inf["text"]), "by_page": []}
        total = []
        for n in nums:
            page = read(path, languages, n)
            hits = find_values(page, pats)
            total += hits
            out["reader"] = page["reader"]
            out["by_page"].append({"page": n, "size": [page["width"], page["height"]], "lines": len(page["lines"]),
                                   "characters": sum(len(l["text"]) for l in page["lines"]), "found": counts(hits)})
        out["found"] = counts(total)
        return out
    page = read(path, languages)
    out = hidden(path)
    out.update({"reader": page["reader"], "lines": len(page["lines"]),
                "characters": sum(len(l["text"]) for l in page["lines"]),
                "found": counts(find_values(page, pats))})
    return out
from . import tools  # noqa: E402  (needs report)
