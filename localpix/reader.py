"""Text out of a picture, read on this machine only.

Three readers, tried in this order:
- macOS: Apple's on-device reader (Vision), through the small program made
  from reader.swift the first time it is needed (needs the Xcode command line
  tools once, to build it);
- any system (Linux, Windows, macOS): the `tesseract` program, when it is installed.
  LOCALPIX_NATIVE=0 turns the Apple reader off, so the others are used on a Mac too;
- any system, with pip only: the Python package rapidocr-onnxruntime. Its models come inside
  the package, so nothing is fetched when it runs.
LOCALPIX_READER=vision|tesseract|rapidocr asks for one reader.

The picture goes to the reader through a pipe and the text comes back through
a pipe. Nothing is written to disk and no network call is made.
"""
import io, json, os, shutil, subprocess, sys, tempfile, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
_state = {}


class NoReader(RuntimeError):
    """No on-device reader is available on this machine."""


def _cache_dir():
    d = os.environ.get("LOCALPIX_HOME") or os.path.join(os.path.expanduser("~"), ".cache", "localpix")
    os.makedirs(d, exist_ok=True)
    return d


def helper(name):
    """Path of a helper program (reader, pdfpage), built once from its Swift source; None when it cannot be built."""
    if name not in _state:
        exe = None
        if sys.platform == "darwin" and os.environ.get("LOCALPIX_NATIVE", "1") != "0":
            exe, src = os.path.join(_cache_dir(), name), os.path.join(HERE, name + ".swift")
            try:
                fresh = os.path.exists(exe) and os.path.getmtime(exe) >= os.path.getmtime(src)
                if not fresh and shutil.which("xcrun"):
                    subprocess.run(["xcrun", "swiftc", "-O", src, "-o", exe], capture_output=True, timeout=600)
                if not (os.path.exists(exe) and os.access(exe, os.X_OK)):
                    exe = None
            except (OSError, subprocess.TimeoutExpired):
                exe = None
        _state[name] = exe
    return _state[name]


def _vision():
    return helper("reader")


def _rapid():
    """The pip-only reader (package rapidocr-onnxruntime: its models come inside the package,
    so nothing is fetched when it runs); None when it is not installed."""
    if "rapid" not in _state:
        try:
            from rapidocr_onnxruntime import RapidOCR
            _state["rapid"] = RapidOCR()
        except Exception:
            _state["rapid"] = None
    return _state["rapid"]


def backend():
    """Name of the reader that will be used: 'vision', 'tesseract', 'rapidocr' or None.
    LOCALPIX_READER=name asks for one of them."""
    have = {"vision": _vision, "tesseract": lambda: shutil.which("tesseract"), "rapidocr": _rapid}
    want = os.environ.get("LOCALPIX_READER")
    if want:
        return want if want in have and have[want]() else None
    for name in ("vision", "tesseract", "rapidocr"):
        if have[name]():
            return name
    return None


SIGNS = "£$€¥₹"


def _pieces(word):
    """A word as this reader may give it, cut where two words were joined:
    'Order12345678costs£1,250.00due' -> ['Order', '12345678', 'costs', '£1,250.00', 'due'].
    Cuts between a small letter and a digit, between a digit and two letters, before a currency
    sign that follows a letter or a mark, and after a sign that a letter follows. Emails and links,
    and capitals with digits (IBAN, postcode, NI number), stay whole."""
    if "@" in word or "://" in word or word.lower().startswith("www."):
        return [word]
    out, start = [], 0
    for i in range(1, len(word)):
        a, b = word[i - 1], word[i]
        if ((a.islower() and b.isdigit()) or (a.isdigit() and b.isalpha() and b.islower() and word[i + 1:i + 2].isalpha())
                or (b in SIGNS and not a.isdigit() and a not in SIGNS) or (a in SIGNS and b.isalpha())):
            out.append(word[start:i])
            start = i
    return out + [word[start:]]


def _by_rapid(png, size):
    result = _rapid()(png)[0] or []
    lines = []
    for pts, txt, conf in result:
        txt = unicodedata.normalize("NFKC", txt)  # full-width signs and marks (￡, ＄, ：) as plain ones
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        l, t, r, b = int(min(xs)), int(min(ys)), int(max(xs)) + 1, int(max(ys)) + 1
        # this reader gives one box for a line: the place of each word is worked out from its
        # share of the letters, and widened by two letters on each side to be safe
        per = (r - l) / max(len(txt), 1)
        words, i = [], 0
        for w in [p for t in txt.split() for p in _pieces(t)]:
            i = txt.index(w, i)
            words.append({"text": w, "box": [max(l, int(l + (i - 2) * per)), t, min(r, int(l + (i + len(w) + 2) * per) + 1), b]})
            i += len(w)
        lines.append({"text": txt, "conf": float(conf), "box": [l, t, r, b], "words": words})
    return {"width": size[0], "height": size[1], "lines": lines, "word_boxes": "worked out from the line"}


def _png(data):
    """The picture as PNG bytes, turned upright (EXIF orientation applied)."""
    from PIL import Image, ImageOps
    im = ImageOps.exif_transpose(Image.open(io.BytesIO(data)))
    if im.mode not in ("RGB", "L"):
        im = im.convert("RGB")
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return buf.getvalue(), im.size


def _by_tesseract(png, size, languages):
    args = ["tesseract", "stdin", "stdout"] + (["-l", "+".join(languages)] if languages else []) + ["tsv"]
    r = subprocess.run(args, input=png, capture_output=True, timeout=600)
    if r.returncode != 0:
        raise RuntimeError("tesseract could not read the picture")
    lines = {}
    for row in r.stdout.decode("utf-8", "replace").split("\n")[1:]:
        c = row.split("\t")
        if len(c) < 12 or c[0] != "5" or not c[11].strip():
            continue
        x, y, w, h = (int(v) for v in c[6:10])
        lines.setdefault(tuple(c[1:5]), []).append({"text": c[11].strip(), "box": [x, y, x + w, y + h],
                                                    "conf": max(float(c[10]), 0.0) / 100})
    out = []
    for words in lines.values():
        box = [min(w["box"][0] for w in words), min(w["box"][1] for w in words),
               max(w["box"][2] for w in words), max(w["box"][3] for w in words)]
        out.append({"text": " ".join(w["text"] for w in words), "box": box,
                    "conf": sum(w["conf"] for w in words) / len(words),
                    "words": [{"text": w["text"], "box": w["box"]} for w in words]})
    return {"width": size[0], "height": size[1], "lines": out}


def read_bytes(data, languages=()):
    """Read one picture given as bytes.

    Returns {"width", "height", "reader", "lines": [{"text", "conf", "box", "words": [{"text", "box"}]}]}.
    Boxes are [left, top, right, bottom] in pixels of the upright picture.
    """
    png, size = _png(data)
    name = backend()
    if name == "vision":
        r = subprocess.run([_vision()] + list(languages), input=png, capture_output=True, timeout=600)
        if r.returncode != 0:
            raise RuntimeError("the reader could not read the picture")
        page = json.loads(r.stdout.decode("utf-8"))
    elif name == "tesseract":
        page = _by_tesseract(png, size, languages)
    elif name == "rapidocr":
        page = _by_rapid(png, size)
    else:
        raise NoReader("no on-device reader. Any system: pip install rapidocr-onnxruntime. Or macOS: "
                       "xcode-select --install; Linux: install tesseract-ocr; Windows: install Tesseract on PATH")
    page["reader"] = name
    page["lines"].sort(key=lambda l: (l["box"][1], l["box"][0]))
    return page


def read(path, languages=(), page=1):
    """Read one picture file, or one page of a PDF (page counts from 1). See read_bytes."""
    from . import pdf
    if pdf.is_pdf(path):
        out = read_bytes(pdf.render(path, page), languages)
        out["page"] = page
        return out
    with open(path, "rb") as fh:
        return read_bytes(fh.read(), languages)


def read_pages(path, pages=None, languages=()):
    """Every page asked for, as a list. A picture file is one page. pages: text like '1-3,5'."""
    from . import pdf
    if not pdf.is_pdf(path):
        return [read(path, languages)]
    return [read(path, languages, n) for n in pdf.numbers(pages, pdf.info(path)["pages"])]


def text(page):
    """The plain text of a page, one line of the picture per line."""
    return "\n".join(l["text"] for l in page["lines"])


def heading(page, many):
    """A line that names the page, for a text made of several pages."""
    return "--- page %d ---\n" % page["page"] if many and "page" in page else ""
