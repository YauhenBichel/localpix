# Changelog

## Unreleased

- CLI: keep each command's help, argument count and handler together in one registry (#17).
- CLI: give each command its own plain-text help with arguments and relevant options.
- CLI: added `--help` descriptions for all options (`--kind`, `--word`, `--regex`, `--box`, `--lang`,
  `--covered`, `--pages`) and clearer next-step hints on missing arguments, `cover` filter flags,
  and `--box` format errors (#12).
- README: an Install section (uv, pipx, pip, Homebrew, Docker) and the settings block for
  Claude Code, Claude desktop, Cursor, Gemini CLI, Codex and Continue.
- Tests: the package is built, checked and installed from the wheel; the Docker image is
  built and run with the network off.
- New workflow `image.yml`: Docker image on ghcr.io on a release or by hand.
- Homebrew formula in `YauhenBichel/homebrew-tap`; copy in `packaging/homebrew/`.
- 0.1.0 is on PyPI; README and packaging notes use `pip install localpix`.
- Homebrew formula built from the PyPI sdist.
- `image.yml` started by hand takes a tag, so a release image can be pushed again.
- README: a Contributors wall, filled by the new workflow `contributors.yml`
  (readme-contributors) after every merge and once a week.
- New workflow `merge-cheer.yml`: a thank-you comment on every merged pull request from an
  outside contributor (merge-cheer).
- `cover` of a PDF reads the saved PDF again, page by page, and reports `left` and `covered` for
  each page (`by_page`) and whether the saved PDF has a text layer (`text_layer`). It ends with
  code 1 when a value or a text layer is left. Same fields from the tool `picture_cover`.
  README: a "Cover a PDF" section (#10).
- rapidocr: words the reader gives joined are cut again (small letter and digit, around a
  currency sign), and full-width signs are read as plain ones, so more values are found by
  pattern. `money` also finds a sign after the amount (`40 €`), `¥` and `₹`, and an amount like
  `1,250.00` whose sign the reader missed (#4).

## 0.1.0

First release.

- Read the text of pictures and PDF pages on the machine, with word boxes.
- Report counts of private values without showing text.
- Cover values, words or areas, with a re-read as check.
- Strip hidden data, crop, make picture-only PDFs.
- Readers: Apple Vision, tesseract, rapidocr. PDF: PDFKit, pypdfium2, poppler.
- Command line, tool list for any model provider, MCP server over stdio.
