"""Change a picture on this machine: cover parts, cut a part, drop hidden data, make a PDF."""
import io, os
from . import find as _find, reader


def _open(path):
    from PIL import Image, ImageOps
    with open(path, "rb") as fh:
        im = ImageOps.exif_transpose(Image.open(io.BytesIO(fh.read())))
    im.load()
    return im


def _clean(im):
    """The same pixels in a new picture: no EXIF, no GPS, no comments, no colour profile."""
    from PIL import Image
    if im.mode not in ("RGB", "L"):
        im = im.convert("RGB")
    out = Image.new(im.mode, im.size)
    out.paste(im)
    return out


def _save(im, out):
    if os.path.splitext(out)[1].lower() not in (".png", ".jpg", ".jpeg", ".pdf"):
        raise ValueError("the output name must end in .png, .jpg or .pdf")
    _clean(im).save(out)


def hidden(path):
    """What a picture file carries besides its pixels: {"format", "size", "exif", "gps", "other"}."""
    from PIL import Image
    with Image.open(path) as im:
        exif = im.getexif()
        gps = bool(exif.get_ifd(0x8825)) if exif else False
        other = sorted(k for k in im.info if k not in ("exif", "dpi", "jfif", "jfif_version", "jfif_unit", "jfif_density"))
        return {"format": im.format, "size": list(im.size), "exif": len(exif), "gps": gps, "other": [str(k) for k in other]}


def strip(path, out):
    """Save the picture again with its pixels only."""
    _save(_open(path), out)


def crop(path, out, box):
    """Save one part of the picture: box = (left, top, right, bottom) in pixels."""
    _save(_open(path).crop(tuple(int(v) for v in box)), out)


def _png(im):
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return buf.getvalue()


def _cover_image(im, pats, boxes, pad, languages, check):
    """(covered picture, hits, values still read afterwards or None)."""
    from PIL import ImageDraw
    if im.mode not in ("RGB", "L"):
        im = im.convert("RGB")
    hits = _find.find(reader.read_bytes(_png(im), languages), pats) if pats else []
    draw = ImageDraw.Draw(im)
    for l, t, r, b in [b for h in hits for b in h["boxes"]] + [list(b) for b in boxes]:
        draw.rectangle((l - pad, t - pad, r + pad, b + pad), fill=0 if im.mode == "L" else (0, 0, 0))
    left = len(_find.find(reader.read_bytes(_png(im), languages), pats)) if check and pats else None
    return im, hits, left


def cover(path, out, kinds=(), words=(), regexes=(), boxes=(), pad=4, languages=(), check=True, pages=None, dpi=None):
    """Cover values in a picture or a PDF with black boxes and save the result without hidden data.

    kinds/words/regexes: what to look for in the text (see find.KINDS).
    boxes: extra areas to cover, each (left, top, right, bottom); for a PDF they apply to every page taken.
    A PDF is saved as a PDF of pictures only (no text layer); pages: text like '1-3,5', default all.
    Returns {"covered": counts by kind, "boxes": number of black boxes, "left": values still read
    afterwards, "pages": pages written}. With check=True each covered page is read again; "left"
    must be 0. The values themselves are never returned.
    For a PDF the check reads the saved PDF file itself, page by page, and the result also has
    "text_layer" (whether the saved PDF holds text; False, or None when it cannot be told) and
    "by_page": [{"page": page of the input, "covered": counts, "left": values still read}].
    """
    from PIL import Image
    from . import pdf
    pats = _find.patterns(kinds, words, regexes)
    is_pdf = pdf.is_pdf(path)
    if is_pdf != out.lower().endswith(".pdf"):
        raise ValueError("a PDF is saved as .pdf, a picture as .png or .jpg")
    if is_pdf:
        nums = pdf.numbers(pages, pdf.info(path)["pages"])
        ims = [Image.open(io.BytesIO(pdf.render(path, n, dpi or pdf.DPI))) for n in nums]
    else:
        ims = [_open(path)]
    done, hits, left, per_page = [], [], None, []
    for im in ims:
        # a PDF is checked below, from the saved file
        im, h, l = _cover_image(im, pats, boxes, pad, languages, check and not is_pdf)
        done.append(im); hits += h; per_page.append(h)
        left = l if left is None else left + (l or 0)
    if is_pdf:
        pages_rgb = [_clean(i).convert("RGB") for i in done]
        pages_rgb[0].save(out, "PDF", save_all=True, append_images=pages_rgb[1:], resolution=float(dpi or pdf.DPI))
    else:
        _save(done[0], out)
    result = {"covered": _find.counts(hits), "boxes": sum(len(h["boxes"]) for h in hits) + len(boxes) * len(done),
              "left": left, "pages": len(done)}
    if is_pdf:
        result.update(_check_pdf(out, nums, per_page, pats if check else None, languages, dpi or pdf.DPI))
    return result


def _check_pdf(out, nums, per_page, pats, languages, dpi):
    """Read the saved PDF again: {"left", "text_layer", "by_page"}. pats None: no reading."""
    from . import pdf
    chars = pdf.info(out)["text"]
    by_page = []
    for i, (n, h) in enumerate(zip(nums, per_page), 1):
        left = None
        if pats:
            page = reader.read_bytes(pdf.render(out, i, dpi), languages)
            left = len(_find.find(page, pats))
        by_page.append({"page": n, "covered": _find.counts(h), "left": left})
    return {"left": sum(p["left"] for p in by_page) if pats else None,
            "text_layer": None if chars is None else any(chars), "by_page": by_page}


def to_pdf(paths, out):
    """One PDF made of pictures only: no text layer, no hidden data from the pictures."""
    pages = [_clean(_open(p)).convert("RGB") for p in paths]
    if not pages:
        raise ValueError("no pictures given")
    pages[0].save(out, "PDF", save_all=True, append_images=pages[1:])
