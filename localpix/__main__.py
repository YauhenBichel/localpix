"""Command line:  python3 -m localpix <command>

  report PICTURE                 what is in it: size, hidden data, counts of private values (no text shown)
  read PICTURE [--covered]       the text of the picture; --covered replaces private values by [kind]
  boxes PICTURE                  JSON: lines and words with their boxes
  cover PICTURE OUT [--kind all|email|phone|...] [--word TEXT] [--regex RE] [--box L,T,R,B]
                                 black boxes over what is found; OUT has no hidden data; read again as a check
  cover FILE.pdf OUT.pdf [...]   the same for a PDF: OUT.pdf holds pictures only (no text layer) and is
                                 read again page by page; prints what is left on each page
  strip PICTURE OUT              the same picture without EXIF, GPS and other hidden data
  crop PICTURE OUT L,T,R,B       one part of the picture
  pdf OUT.pdf PICTURE...         one PDF of pictures only (no text layer)
  kinds                          the kinds of private values that are known
  doctor                         which readers this machine has, and what to install if one is missing
  tools [mcp|openai|anthropic]   the tool list as JSON, in the form an LLM provider expects
  call TOOL 'JSON'               run one tool with JSON arguments (what a model asked for); prints the answer

PICTURE can also be a PDF: each page is read as a picture; --pages 1-3,5 takes some pages.

Everything runs on this machine. No network call is made.
"""
import argparse, json, sys
from . import edit, find, reader, report


_COMMAND_HELP = {
    "report": ("PICTURE", "Show metadata and counts, not picture text. Default: all kinds and all PDF pages.",
               "--kind KIND, --word TEXT, --regex RE, --lang LANG, --pages PAGES"),
    "read": ("PICTURE", "Read picture text. By default, private values are visible. Use --covered to replace them.",
             "--covered, --kind KIND, --word TEXT, --regex RE, --lang LANG, --pages PAGES"),
    "boxes": ("PICTURE", "Print lines and word boxes as JSON. By default, include all PDF pages.",
              "--lang LANG, --pages PAGES"),
    "cover": ("PICTURE OUT", "Cover matching values or selected boxes. Supply at least one selector. Use OUT.pdf for PDF input.",
              "--kind KIND, --word TEXT, --regex RE, --box L,T,R,B, --lang LANG, --pages PAGES"),
    "strip": ("PICTURE OUT", "Save a copy without EXIF, GPS or other hidden data.", ""),
    "crop": ("PICTURE OUT L,T,R,B", "Save the part bounded by left, top, right and bottom pixel coordinates.", ""),
    "pdf": ("OUT.pdf PICTURE [PICTURE ...]", "Write a picture-only PDF without a text layer.", ""),
    "kinds": ("", "List the known kinds of private values, one per line.", ""),
    "doctor": ("", "Show available picture and PDF readers and what to install if one is missing.", ""),
    "tools": ("[mcp|openai|anthropic]", "Print tool schemas as JSON. Default: mcp.", ""),
    "call": ("TOOL [JSON]", "Run a named tool with JSON arguments. Default arguments: {}.", ""),
}


def _print_command_help(command):
    arguments, description, options = _COMMAND_HELP[command]
    usage = ("localpix " + command + " " + arguments).rstrip()
    print("Usage: " + usage)
    print()
    print(description)
    if options:
        print()
        print("Options: " + options)
    print("Use localpix --help for the full command list.")


def _box(s):
    v = [int(x) for x in s.split(",")]
    if len(v) != 4:
        raise argparse.ArgumentTypeError("a box is L,T,R,B (four integers separated by commas)")
    return v


def main(argv=None):
    argv = sys.argv[1:] if argv is None else list(argv)
    if len(argv) == 2 and argv[0] in _COMMAND_HELP and argv[1] in ("-h", "--help"):
        _print_command_help(argv[0])
        return 0
    p = argparse.ArgumentParser(prog="localpix", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("command", choices=list(_COMMAND_HELP))
    p.add_argument("args", nargs="*")
    p.add_argument("--kind", action="append", default=[], help="private value kind to find or cover (see 'kinds'; repeatable)")
    p.add_argument("--word", action="append", default=[], help="text to find or cover, any case (repeatable)")
    p.add_argument("--regex", action="append", default=[], help="regular expression to find or cover (repeatable)")
    p.add_argument("--box", action="append", default=[], type=_box, help="box L,T,R,B in pixels to cover (repeatable)")
    p.add_argument("--lang", action="append", default=[], help="reader language, e.g. en-US (Vision) or eng (Tesseract) (repeatable)")
    p.add_argument("--covered", action="store_true", help="replace private values with [kind] in 'read' output")
    p.add_argument("--pages", default=None, help="for a PDF: pages like 1-3,5 (default all)")
    a = p.parse_args(argv)
    c, r = a.command, a.args
    need = {"report": 1, "read": 1, "boxes": 1, "cover": 2, "strip": 2, "crop": 3, "pdf": 2, "kinds": 0, "doctor": 0, "tools": 0, "call": 1}[c]
    if len(r) < need:
        p.error("%s needs %d argument(s); run 'localpix --help' for usage" % (c, need))
    try:
        if c == "doctor":
            import shutil, platform
            from . import pdf
            pdf_by = ("pdfkit" if reader.helper("pdfpage") else "pypdfium2" if pdf._pdfium()
                      else "poppler" if shutil.which("pdftoppm") and shutil.which("pdfinfo") else None)
            print(json.dumps({"system": platform.system(), "python": platform.python_version(),
                              "picture_reader": reader.backend(), "pdf_reader": pdf_by,
                              "missing": [m for m, ok in (("a picture reader: pip install rapidocr-onnxruntime (or install tesseract)", reader.backend()),
                                                          ("a PDF reader: pip install pypdfium2", pdf_by)) if not ok]}, indent=1))
        elif c == "tools":
            from . import tools
            print(json.dumps(tools.schemas(r[0] if r else "mcp"), indent=1))
        elif c == "call":
            from . import tools
            text, ok = tools.call_text(r[0], r[1] if len(r) > 1 else "{}")
            print(text)
            return 0 if ok else 2
        elif c == "kinds":
            print("\n".join(find.ORDER))
        elif c == "report":
            print(json.dumps(report(r[0], a.kind or ["all"], a.word, a.regex, a.lang, a.pages), indent=1))
        elif c == "read":
            got = reader.read_pages(r[0], a.pages, a.lang)
            pats = find.patterns(a.kind or ["all"], a.word, a.regex)
            for page in got:
                print(reader.heading(page, len(got) > 1) + (find.covered_text(page, pats) if a.covered else reader.text(page)))
        elif c == "boxes":
            print(json.dumps(reader.read_pages(r[0], a.pages, a.lang)))
        elif c == "cover":
            if not (a.kind or a.word or a.regex or a.box):
                p.error("cover needs --kind, --word, --regex or --box (try --kind all)")
            out = edit.cover(r[0], r[1], a.kind, a.word, a.regex, a.box, languages=a.lang, pages=a.pages)
            print(json.dumps(out))
            if out["left"]:
                pages = [str(g["page"]) for g in out.get("by_page", []) if g["left"]]
                print("CHECK: %d value(s) are still read in the saved %s" % (
                    out["left"], "PDF, page(s) " + ",".join(pages) if pages else "picture"), file=sys.stderr)
                return 1
            if out.get("text_layer"):
                print("CHECK: the saved PDF still has a text layer", file=sys.stderr)
                return 1
        elif c == "strip":
            edit.strip(r[0], r[1])
        elif c == "crop":
            edit.crop(r[0], r[1], _box(r[2]))
        elif c == "pdf":
            edit.to_pdf(r[1:], r[0])
    except (reader.NoReader, ValueError, OSError, RuntimeError) as e:
        print("localpix: %s" % e, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
