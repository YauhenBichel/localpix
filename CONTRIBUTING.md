# Contributing

Thank you for helping. A few rules keep the promise of this library.

## Rules that do not bend

1. **No network.** No code path may open a connection. No telemetry, no model
   download at run time, no update check.
2. **No real documents.** Tests, examples, issues and pull requests use
   made-up pictures only. A pull request with a real document is closed and
   the file removed.
3. **Counts, not text.** `report` and error messages never show the text of a
   picture.
4. **Small core.** The core needs Python 3.9+ and Pillow only. Anything else is
   an optional extra and is imported only when used.

## Set up

```
git clone https://github.com/YauhenBichel/localpix
cd localpix
python3 -m pip install -e ".[all]"
python3 -m localpix doctor
python3 -m unittest discover -s tests
```

## A change

- Open an issue first for anything larger than a small fix.
- Add or change a test for every change in behaviour.
- A new kind of value (in `localpix/find.py`) needs: the pattern, its place in
  `ORDER`, a test with a value that must match and one that must not.
- A new reader or PDF backend needs: a line in `doctor`, a line in the README
  table, and a test that is skipped when the reader is not installed.
- Keep the three tool forms (MCP, OpenAI-style, Anthropic-style) the same:
  change `localpix/tools.py` only.
- Write the change in `CHANGELOG.md` under "Unreleased".

Every merged pull request puts you on the contributors wall in the README.

## Style

Plain Python, standard library first, short functions, simple English in
messages and documents.
