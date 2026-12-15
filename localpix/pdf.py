"""PDF pages as pictures, made on this machine.

macOS: Apple's PDFKit through the small program built from pdfpage.swift.
Any system: the Python package pypdfium2 (pip install pypdfium2), or the poppler programs
(pdfinfo, pdftoppm, pdftotext), when installed.
The PDF goes in through a pipe (PDFKit) and the page comes back through a pipe.
"""
import json, re, shutil, subprocess
from . import reader

DPI = 200


def is_pdf(path):
    with open(path, "rb") as fh:
        return fh.read(5) == b"%PDF-"


def _data(path):
    with open(path, "rb") as fh:
        return fh.read()


def _kit(args, data):
    r = subprocess.run([reader.helper("pdfpage")] + args, input=data, capture_output=True, timeout=600)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode("utf-8", "replace").strip() or "the PDF could not be read")
    return r.stdout


def _pdfium():
    try:
        import pypdfium2
        return pypdfium2
    except ImportError:
        return None


def info(path):
    """{"pages": n, "text": [characters in the text layer of each page] or None when unknown}."""
    if reader.helper("pdfpage"):
        return json.loads(_kit(["info"], _data(path)).decode("utf-8"))
    if _pdfium():
        doc = _pdfium().PdfDocument(path)
        try:
            return {"pages": len(doc), "text": [len(doc[i].get_textpage().get_text_range().strip()) for i in range(len(doc))]}
        finally:
            doc.close()
    if not shutil.which("pdfinfo"):
        raise reader.NoReader("no PDF reader. Any system: pip install pypdfium2. Or macOS: xcode-select --install; "
                              "Linux: install poppler-utils; Windows: install poppler and put it on PATH")
    r = subprocess.run(["pdfinfo", path], capture_output=True, timeout=120)
    m = re.search(rb"^Pages:\s+(\d+)", r.stdout, re.M)
    if r.returncode != 0 or not m:
        raise RuntimeError("the PDF could not be read")
    n, chars = int(m.group(1)), None
    if shutil.which("pdftotext"):
        t = subprocess.run(["pdftotext", path, "-"], capture_output=True, timeout=600).stdout.decode("utf-8", "replace")
        chars = [len(p.strip()) for p in t.split("\f")][:n]
        chars += [0] * (n - len(chars))
    return {"pages": n, "text": chars}


def render(path, page, dpi=DPI):
    """Page number `page` (from 1) as PNG bytes."""
    if reader.helper("pdfpage"):
        return _kit(["render", str(page), str(dpi)], _data(path))
    if _pdfium():
        import io
        doc = _pdfium().PdfDocument(path)
        try:
            buf = io.BytesIO()
            doc[page - 1].render(scale=dpi / 72).to_pil().convert("RGB").save(buf, "PNG")
            return buf.getvalue()
        finally:
            doc.close()
    if not shutil.which("pdftoppm"):
        raise reader.NoReader("no PDF reader: install poppler (pdftoppm)")
    r = subprocess.run(["pdftoppm", "-png", "-r", str(dpi), "-f", str(page), "-l", str(page), path],
                       capture_output=True, timeout=600)
    if r.returncode != 0 or not r.stdout:
        raise RuntimeError("the page could not be made into a picture")
    return r.stdout


def numbers(spec, total):
    """Page numbers for a text like '1-3,5'; all pages when spec is empty."""
    if not spec:
        return list(range(1, total + 1))
    out = []
    for part in str(spec).replace(" ", "").split(","):
        m = re.fullmatch(r"(\d+)(?:-(\d+))?", part)
        if not m:
            raise ValueError("pages are given like 1-3,5")
        a, b = int(m.group(1)), int(m.group(2) or m.group(1))
        if not 1 <= a <= b <= total:
            raise ValueError("the PDF has %d page(s)" % total)
        out += [n for n in range(a, b + 1) if n not in out]
    return out
