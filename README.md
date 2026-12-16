# localpix

<!-- mcp-name: io.github.YauhenBichel/localpix -->

[![tests](https://github.com/YauhenBichel/localpix/actions/workflows/tests.yml/badge.svg)](https://github.com/YauhenBichel/localpix/actions/workflows/tests.yml)

Handle pictures on your own machine. Nothing is sent to an online service or an LLM system.

![Before and after: a made-up picture with its private values covered](docs/demo.png)

Try it: `sh examples/demo.sh` (uses the made-up picture in `examples/`).

What it does:

- **read** the text of a picture (screenshot, photo, scan), with the place of each word;
- **report** what a picture holds without showing its text: size, hidden data, and how many
  private values of each kind are in it (email, phone, card, IBAN, date, money, long number,
  link, UK postcode, UK NI number);
- **cover** those values, chosen words or chosen areas with black boxes, then read the saved
  picture again to check that nothing is left;
- **strip** hidden data (EXIF, GPS, comments), **crop**, and make a **PDF** of pictures only
  (no text layer).

An assistant can call the tool and get back only the report or the covered text. The picture
itself stays on the machine.

## Install

Pick one. Each gives the two commands `localpix` and `localpix-mcp`.

| With | Command |
|---|---|
| uv | `uv tool install localpix` |
| pipx | `pipx install localpix` |
| pip | `pip install localpix` |
| Homebrew (macOS, Linux) | `brew install yauhenbichel/tap/localpix` |
| Docker | `docker build -t localpix https://github.com/YauhenBichel/localpix.git` |
| no install | `uvx --from localpix localpix doctor` |

The package is on PyPI: https://pypi.org/project/localpix/. For the newest code from `main`
use the Git address: `uv tool install git+https://github.com/YauhenBichel/localpix`.

Then check what the machine has:

    localpix doctor

With Docker, mount the folder with your files and keep the network off:

    docker run --rm --network none -v "$PWD:/work" localpix report file.png

## Needs

- Python 3.9 or later and Pillow (`pip install Pillow`).
- A reader on the machine:
  - macOS: Apple's own reader (Vision). The small helper is built once from
    `localpix/reader.swift`; that needs the Xcode command line tools (`xcode-select --install`).
    The built helper is kept in `~/.cache/localpix` (or `$LOCALPIX_HOME`).
  - other systems: `tesseract`, if installed; for PDFs also poppler (`pdfinfo`, `pdftoppm`).
- Without a reader, `strip`, `crop`, `pdf` and `cover --box` still work.

## Command line

Run from this folder, or `pip install .` and use `localpix` in place of `python3 -m localpix`.

    python3 -m localpix report shot.png
    python3 -m localpix read shot.png --covered
    python3 -m localpix cover shot.png safe.png --kind all
    python3 -m localpix cover shot.png safe.png --kind email --word "Anna Smith" --box 0,0,400,60
    python3 -m localpix strip photo.jpg clean.jpg
    python3 -m localpix crop shot.png part.png 100,200,900,600
    python3 -m localpix pdf out.pdf page1.png page2.png
    python3 -m localpix kinds

PDFs work in `report`, `read`, `boxes` and `cover`. Each page is made into a picture on the machine
and read; `--pages 1-3,5` takes some pages. The report also says whether the PDF has a text layer.

    python3 -m localpix report scan.pdf
    python3 -m localpix read scan.pdf --pages 2 --covered
    python3 -m localpix cover scan.pdf safe.pdf --kind all

`cover` prints counts only, never the values. It ends with code 1 when the check still reads a
value in the saved picture.

### Cover a PDF

`cover` takes a PDF and writes a PDF in one command. The saved PDF is made of pictures only: black
boxes over private values, no text layer, no hidden data. `--pages 1-3,5` keeps only those pages.

    python3 -m localpix cover scan.pdf safe.pdf --kind all

After saving, `safe.pdf` itself is read again, page by page. The command prints counts only:
`covered` (by kind), `left` (values still read in `safe.pdf`), `text_layer` (whether `safe.pdf`
holds text) and `by_page`, one entry per page of `scan.pdf`:

    {"covered": {"email": 1, "phone": 1}, "boxes": 4, "left": 0, "pages": 2, "text_layer": false,
     "by_page": [{"page": 1, "covered": {"email": 1, "phone": 1}, "left": 0},
                 {"page": 2, "covered": {}, "left": 0}]}

It ends with code 1 when a value is still read on a page (the pages are named on stderr) or when
the saved PDF still has a text layer. The tool `picture_cover` does the same when `out` ends in
`.pdf`, and returns the same fields. A person must still look at `safe.pdf` before sharing it.

## As a tool for an assistant

`python3 -m localpix.mcp` is a small tool server (Model Context Protocol, stdio, standard library
only). The assistant gets counts and text back, never the picture. Text comes back with private
values covered unless the plain text is asked for. Output files never replace an existing file
unless `overwrite` is set.

Tools: `picture_report`, `picture_read`, `picture_cover`, `picture_strip`, `picture_crop`,
`pictures_to_pdf`.

After an install the server is the command `localpix-mcp`. Add it once to each assistant
you use. If the assistant does not find the command, give its full path (`which localpix-mcp`).

Claude Code, for every project:

    claude mcp add --scope user localpix -- localpix-mcp

Claude desktop (`claude_desktop_config.json`), Cursor (`~/.cursor/mcp.json`) and Gemini CLI
(`~/.gemini/settings.json`) use the same block:

    {"mcpServers": {"localpix": {"command": "localpix-mcp", "args": []}}}

Codex (`~/.codex/config.toml`):

    [mcp_servers.localpix]
    command = "localpix-mcp"
    args = []

Continue (`~/.continue/config.yaml`):

    mcpServers:
      - name: localpix
        command: localpix-mcp

Without an install, any of them can start it with uv:
`uvx --from git+https://github.com/YauhenBichel/localpix localpix-mcp`.

Note: what a tool returns is read by the assistant. `picture_report` and the covered text keep
private values on the machine; `picture_read` with `covered: false` does not.

## On any system

Nothing leaves the machine on any of these paths. Pick what the system has:

| System | Picture reading | PDF pages |
|---|---|---|
| macOS | built in (Apple Vision; needs the Xcode command line tools once) | built in (PDFKit) |
| Windows, Linux, macOS | `pip install "localpix[ocr]"` (rapidocr, models inside the package; Python 3.12 or older) | `pip install "localpix[pdf]"` (pypdfium2) |
| Windows, Linux, macOS | tesseract on the PATH | poppler on the PATH (`pdfinfo`, `pdftoppm`) |

`pip install "localpix[all]"` takes both pip parts. Then ask what was found:

```
python3 -m localpix doctor
```

Switches (environment):

- `LOCALPIX_READER=vision|tesseract|rapidocr` picks the picture reader.
- `LOCALPIX_NATIVE=0` turns the Apple helpers off.
- `LOCALPIX_HOME` is the folder for the built helpers.

The Apple reader and tesseract give a box for every word. rapidocr gives a box
for every line only; localpix works out the word places inside the line and
covers a little wider. It can also join words ("Total:$99.50due12/03/2026");
localpix cuts them again between small letters and digits and around currency
signs, and reads full-width signs (￡, ＄) as plain ones. Words joined without a
digit or sign between them ("Writetoanna@example.org") stay joined, and such a
value is covered with the words stuck to it. Check the `found` and `left`
numbers, and give your own `--word` or `--box` for what a pattern misses.

## With any model provider

The six tools exist as plain data plus one call function, so any tool-calling
model can use them. The model sees only the tool result, never the picture.

```
python3 -m localpix tools openai       # function-calling form
python3 -m localpix tools anthropic    # input_schema form
python3 -m localpix tools mcp          # MCP form
python3 -m localpix call picture_report '{"path": "examples/sample.png"}'
```

In Python:

```python
from localpix import tools

defs = tools.schemas("openai")          # or "anthropic", "mcp"
# give defs to the model; for each tool call it asks for:
result = tools.call_text(name, arguments_json)   # text to hand back; never raises
```

Any MCP client can start the server over stdio:

```json
{"mcpServers": {"localpix": {"command": "python3", "args": ["-m", "localpix.mcp"]}}}
```

(after `pip install`, the command `localpix-mcp` does the same).

## In Python

    import localpix
    page = localpix.read("shot.png")          # {"lines": [{"text", "box", "words": [...]}], ...}
    localpix.text(page)
    localpix.report("shot.png")               # counts only, safe to pass on
    localpix.cover("shot.png", "safe.png", kinds=["all"], words=["Anna Smith"])

## Limits

- The reader can misread or miss text (small print, handwriting, low contrast). A covered
  picture must still be looked at by a person before it is shared.
- The kinds are patterns, not understanding: names and addresses are not found by themselves;
  give them with `--word` or `--box`.
- A box hides what the reader saw. Text the reader did not see is not covered.
- A PDF page is read as a picture at 200 dpi. Covering a PDF gives a PDF of pictures only: its text
  can no longer be selected or searched, and the file is larger.
- A PDF locked with a password is refused.

## Tests

    python3 -m unittest discover -s tests

The tests use made-up pictures only.

Tested by the automatic runs on every change (made-up pictures only):

| System | Picture reader | PDF reader |
|---|---|---|
| macOS | Apple Vision | PDFKit |
| Linux | rapidocr; tesseract | pypdfium2; poppler |
| Windows | rapidocr | pypdfium2 |

Python 3.10, 3.12 and 3.13. On Python 3.13 the rapidocr package does not
install yet, so on Linux and Windows use tesseract there. Not tested: rotated
PDF pages, tesseract on Windows.

## Project

- Licence: MIT, see `LICENSE`.
- Security faults: see `SECURITY.md` (private report, never a public issue).
- Changes: `CONTRIBUTING.md`. History: `CHANGELOG.md`.
- For assistants and indexers: `llms.txt`, `server.json` (MCP Registry),
  `.claude-plugin/` (Claude Code plugin).
- Other package managers: `packaging/README.md`.

## Contributors

Thank you to everyone who has helped.

<!-- readme: contributors,bots/- -start -->
<!-- readme: contributors,bots/- -end -->

Filled from the GitHub contributors API (bots omitted) by
[readme-contributors](https://github.com/YauhenBichel/readme-contributors).
