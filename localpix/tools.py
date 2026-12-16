"""The tools of localpix in one place, for any assistant.

- schemas("mcp" | "openai" | "anthropic"): the tool list in the form that provider expects;
- call(name, arguments): run one tool and get the text to hand back to the model.

The model gets counts and text, never the picture. Works the same with any provider, because
the tools run in your own program on your own machine: the provider only sees the tool names,
their descriptions and what call() returns.
"""
import json, os
from . import edit, find, reader, report

KINDS = {"type": "array", "items": {"type": "string", "enum": ["all"] + find.ORDER},
         "description": "Kinds of private values. Default: all."}
WORDS = {"type": "array", "items": {"type": "string"}, "description": "Exact words or phrases to treat as private."}
PATH = {"type": "string", "description": "Absolute path of the picture or PDF on this machine."}
PAGES = {"type": "string", "description": "For a PDF: pages like 1-3,5. Default: all pages."}
OUT = {"type": "string", "description": "Absolute path to save to (.png or .jpg). An existing file is not replaced unless overwrite is true."}
OVER = {"type": "boolean", "description": "Replace an existing output file. Default false."}
BOX = {"type": "array", "items": {"type": "integer"}, "minItems": 4, "maxItems": 4, "description": "left, top, right, bottom in pixels"}


def _tool(name, text, props, need):
    return {"name": name, "description": text,
            "inputSchema": {"type": "object", "properties": props, "required": need, "additionalProperties": False}}


TOOLS = [
    _tool("picture_report", "What a picture or PDF on this machine holds, WITHOUT its text: size, hidden data (EXIF, GPS), "
          "number of text lines, and how many private values of each kind are in it. Use this first.",
          {"path": PATH, "kinds": KINDS, "words": WORDS, "pages": PAGES}, ["path"]),
    _tool("picture_read", "The text of a picture or of PDF pages, read on this machine. Private values are replaced by [kind] "
          "unless covered is false. The picture itself is not returned.",
          {"path": PATH, "covered": {"type": "boolean", "description": "Default true. false returns the plain text, private values included."},
           "kinds": KINDS, "words": WORDS, "pages": PAGES}, ["path"]),
    _tool("picture_cover", "Save a copy of a picture (.png/.jpg) or PDF (.pdf, pictures only, no text layer) with black boxes over private values, given words and given areas, "
          "without hidden data. The copy is read again as a check; a covered PDF is read again from the saved file, page by page, "
          "and the answer says per page what is left and whether a text layer is left. Returns counts only, never the values. "
          "A person must still look at the copy before sharing it.",
          {"path": PATH, "out": dict(OUT, description="Absolute path to save to: .png or .jpg for a picture, .pdf for a PDF. "
                                       "An existing file is not replaced unless overwrite is true."),
           "kinds": KINDS, "words": WORDS,
           "boxes": {"type": "array", "items": BOX, "description": "Extra areas to cover."}, "pages": PAGES, "overwrite": OVER}, ["path", "out"]),
    _tool("picture_strip", "Save a copy of a picture without EXIF, GPS and other hidden data.",
          {"path": PATH, "out": OUT, "overwrite": OVER}, ["path", "out"]),
    _tool("picture_crop", "Save one part of a picture, without hidden data.",
          {"path": PATH, "out": OUT, "box": BOX, "overwrite": OVER}, ["path", "out", "box"]),
    _tool("pictures_to_pdf", "Make one PDF from pictures: pictures only, no text layer, no hidden data.",
          {"paths": {"type": "array", "items": PATH, "minItems": 1}, "out": {"type": "string", "description": "Absolute path ending in .pdf"},
           "overwrite": OVER}, ["paths", "out"]),
]


def _out(a, src):
    out = os.path.abspath(os.path.expanduser(a["out"]))
    if out in [os.path.abspath(os.path.expanduser(s)) for s in src]:
        raise ValueError("the output must not be the input file")
    if os.path.exists(out) and not a.get("overwrite"):
        raise ValueError("the output file exists already; give another name or set overwrite")
    return out


def call(name, a):
    """Run one tool; returns the text for the assistant."""
    p = os.path.expanduser(a["path"]) if "path" in a else None
    kinds, words = a.get("kinds") or ["all"], a.get("words") or []
    if name == "picture_report":
        return json.dumps(report(p, kinds, words, pages=a.get("pages")))
    if name == "picture_read":
        got = reader.read_pages(p, a.get("pages"))
        pats = find.patterns(kinds, words)
        return "\n".join(reader.heading(g, len(got) > 1) + (find.covered_text(g, pats) if a.get("covered", True) else reader.text(g))
                         for g in got)
    if name == "picture_cover":
        out = _out(a, [p])
        r = edit.cover(p, out, a.get("kinds") or ([] if (words or a.get("boxes")) else ["all"]), words, (), a.get("boxes") or (), pages=a.get("pages"))
        r["saved"] = out
        warn = (["the check still reads %d value(s) in the saved file" % r["left"]] if r["left"] else []) + \
               (["the saved PDF still has a text layer"] if r.get("text_layer") else [])
        if warn:
            r["warning"] = "; ".join(warn)
        return json.dumps(r)
    if name == "picture_strip":
        out = _out(a, [p]); edit.strip(p, out)
        return json.dumps({"saved": out, "hidden": edit.hidden(out)})
    if name == "picture_crop":
        out = _out(a, [p]); edit.crop(p, out, a["box"])
        return json.dumps({"saved": out})
    if name == "pictures_to_pdf":
        src = [os.path.expanduser(s) for s in a["paths"]]
        out = _out(a, src)
        if not out.lower().endswith(".pdf"):
            raise ValueError("the output name must end in .pdf")
        edit.to_pdf(src, out)
        return json.dumps({"saved": out, "pages": len(src)})
    raise ValueError("unknown tool: %s" % name)


def schemas(form="mcp"):
    """The tool list. form: "mcp" (also plain JSON Schema), "openai" (function calling,
    used by most providers and local model servers), "anthropic"."""
    if form == "mcp":
        return TOOLS
    if form == "anthropic":
        return [{"name": t["name"], "description": t["description"], "input_schema": t["inputSchema"]} for t in TOOLS]
    if form == "openai":
        return [{"type": "function", "function": {"name": t["name"], "description": t["description"],
                                                  "parameters": t["inputSchema"]}} for t in TOOLS]
    raise ValueError("form is mcp, openai or anthropic")


def call_text(name, arguments):
    """Like call, but never raises and also takes the arguments as a JSON text
    (as providers send them). Returns (text, ok)."""
    try:
        if isinstance(arguments, str):
            arguments = json.loads(arguments or "{}")
        return call(name, arguments or {}), True
    except Exception as e:
        return "localpix: %s" % e, False
