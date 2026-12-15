# Other package managers

These files are ready but become usable only after the first release is on PyPI.

- `homebrew/localpix.rb`: formula for a Homebrew tap (a repository named
  `homebrew-tap`). Fill `url` and `sha256` from the PyPI release, then
  `brew install YauhenBichel/tap/localpix`.
- conda-forge: after the PyPI release, run `grayskull pypi localpix` and send
  the recipe to `conda-forge/staged-recipes`.
- Docker: `docker build -t localpix .` then
  `docker run --rm --network none -v "$PWD:/work" localpix report file.png`.
- MCP Registry: `server.json` at the top of the repository; the workflow
  `publish.yml` sends it after the PyPI upload.
