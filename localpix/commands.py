"""Handlers and help for the localpix command line."""

import argparse
import json
import sys
from dataclasses import dataclass
from typing import Callable

from . import edit, find, reader, report


@dataclass(frozen=True)
class Command:
    name: str
    arguments: str
    description: str
    options: str
    min_args: int
    run: Callable[[argparse.Namespace, list[str]], int]
    summary: str = "{usage:<31}{description}"

    @property
    def usage(self):
        return (self.name + " " + self.arguments).rstrip()

    def overview(self):
        """One entry in the long help, which uses shorter examples for some commands."""
        return self.summary.format(usage=self.usage, name=self.name, description=self.description)


def box(s):
    v = [int(x) for x in s.split(",")]
    if len(v) != 4:
        raise argparse.ArgumentTypeError("a box is L,T,R,B (four integers separated by commas)")
    return v


def _report(args, rest):
    print(json.dumps(report(rest[0], args.kind or ["all"], args.word, args.regex, args.lang, args.pages), indent=1))
    return 0


def _read(args, rest):
    got = reader.read_pages(rest[0], args.pages, args.lang)
    pats = find.patterns(args.kind or ["all"], args.word, args.regex)
    for page in got:
        text = find.covered_text(page, pats) if args.covered else reader.text(page)
        print(reader.heading(page, len(got) > 1) + text)
    return 0


def _boxes(args, rest):
    print(json.dumps(reader.read_pages(rest[0], args.pages, args.lang)))
    return 0


def _cover(args, rest):
    if not (args.kind or args.word or args.regex or args.box):
        raise argparse.ArgumentError(None, "cover needs --kind, --word, --regex or --box (try --kind all)")
    out = edit.cover(rest[0], rest[1], args.kind, args.word, args.regex, args.box,
                     languages=args.lang, pages=args.pages)
    print(json.dumps(out))
    if out["left"]:
        pages = [str(g["page"]) for g in out.get("by_page", []) if g["left"]]
        print("CHECK: %d value(s) are still read in the saved %s" % (
            out["left"], "PDF, page(s) " + ",".join(pages) if pages else "picture"), file=sys.stderr)
        return 1
    if out.get("text_layer"):
        print("CHECK: the saved PDF still has a text layer", file=sys.stderr)
        return 1
    return 0


def _strip(args, rest):
    edit.strip(rest[0], rest[1])
    return 0


def _crop(args, rest):
    edit.crop(rest[0], rest[1], box(rest[2]))
    return 0


def _pdf(args, rest):
    edit.to_pdf(rest[1:], rest[0])
    return 0


def _kinds(args, rest):
    print("\n".join(find.ORDER))
    return 0


def _doctor(args, rest):
    import platform
    import shutil
    from . import pdf

    pdf_by = ("pdfkit" if reader.helper("pdfpage") else "pypdfium2" if pdf._pdfium()
              else "poppler" if shutil.which("pdftoppm") and shutil.which("pdfinfo") else None)
    print(json.dumps({"system": platform.system(), "python": platform.python_version(),
                      "picture_reader": reader.backend(), "pdf_reader": pdf_by,
                      "missing": [m for m, ok in (("a picture reader: pip install rapidocr-onnxruntime (or install tesseract)", reader.backend()),
                                                  ("a PDF reader: pip install pypdfium2", pdf_by)) if not ok]}, indent=1))
    return 0


def _tools(args, rest):
    from . import tools

    print(json.dumps(tools.schemas(rest[0] if rest else "mcp"), indent=1))
    return 0


def _call(args, rest):
    from . import tools

    text, ok = tools.call_text(rest[0], rest[1] if len(rest) > 1 else "{}")
    print(text)
    return 0 if ok else 2


COMMANDS = {command.name: command for command in (
    Command("report", "PICTURE",
            "Show metadata and counts, not picture text. Default: all kinds and all PDF pages.",
            "--kind KIND, --word TEXT, --regex RE, --lang LANG, --pages PAGES", min_args=1, run=_report,
            summary="{usage:<31}what is in it: size, hidden data, counts of private values (no text shown)"),
    Command("read", "PICTURE",
            "Read picture text. By default, private values are visible. Use --covered to replace them.",
            "--covered, --kind KIND, --word TEXT, --regex RE, --lang LANG, --pages PAGES", min_args=1, run=_read,
            summary="{name} PICTURE [--covered]       the text of the picture; --covered replaces private values by [kind]"),
    Command("boxes", "PICTURE",
            "Print lines and word boxes as JSON. By default, include all PDF pages.",
            "--lang LANG, --pages PAGES", min_args=1, run=_boxes,
            summary="{usage:<31}JSON: lines and words with their boxes"),
    Command("cover", "PICTURE OUT",
            "Cover matching values or selected boxes. Supply at least one selector. Use OUT.pdf for PDF input.",
            "--kind KIND, --word TEXT, --regex RE, --box L,T,R,B, --lang LANG, --pages PAGES", min_args=2, run=_cover,
            summary="{name} PICTURE OUT [--kind all|email|phone|...] [--word TEXT] [--regex RE] [--box L,T,R,B]\n"
            "                                 black boxes over what is found; OUT has no hidden data; read again as a check\n"
            "  {name} FILE.pdf OUT.pdf [...]   the same for a PDF: OUT.pdf holds pictures only (no text layer) and is\n"
            "                                 read again page by page; prints what is left on each page"),
    Command("strip", "PICTURE OUT",
            "Save a copy without EXIF, GPS or other hidden data.",
            "", min_args=2, run=_strip,
            summary="{usage:<31}the same picture without EXIF, GPS and other hidden data"),
    Command("crop", "PICTURE OUT L,T,R,B",
            "Save the part bounded by left, top, right and bottom pixel coordinates.",
            "", min_args=3, run=_crop,
            summary="{usage:<31}one part of the picture"),
    Command("pdf", "OUT.pdf PICTURE [PICTURE ...]",
            "Write a picture-only PDF without a text layer.",
            "", min_args=2, run=_pdf,
            summary="{name} OUT.pdf PICTURE...         one PDF of pictures only (no text layer)"),
    Command("kinds", "",
            "List the known kinds of private values, one per line.",
            "", min_args=0, run=_kinds,
            summary="{usage:<31}the kinds of private values that are known"),
    Command("doctor", "",
            "Show available picture and PDF readers and what to install if one is missing.",
            "", min_args=0, run=_doctor,
            summary="{usage:<31}which readers this machine has, and what to install if one is missing"),
    Command("tools", "[mcp|openai|anthropic]",
            "Print tool schemas as JSON. Default: mcp.",
            "", min_args=0, run=_tools,
            summary="{usage:<31}the tool list as JSON, in the form an LLM provider expects"),
    Command("call", "TOOL [JSON]",
            "Run a named tool with JSON arguments. Default arguments: {}.",
            "", min_args=1, run=_call,
            summary="{name} TOOL 'JSON'               run one tool with JSON arguments (what a model asked for); prints the answer"),
)}
