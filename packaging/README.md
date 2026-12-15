# Package managers

What works now, and what waits for the first release on PyPI.

| Where | State | Install line |
|---|---|---|
| Git (uv, pipx, pip) | works now | `uv tool install git+https://github.com/YauhenBichel/localpix` |
| Homebrew | formula in the tap [YauhenBichel/homebrew-tap](https://github.com/YauhenBichel/homebrew-tap), pinned to a commit of `main` | `brew install yauhenbichel/tap/localpix` |
| Docker | `Dockerfile`, built and run in the tests | `docker build -t localpix .` |
| Docker image on ghcr.io | workflow `image.yml`, runs on a release or by hand | `docker pull ghcr.io/yauhenbichel/localpix` |
| PyPI | workflow `publish.yml`, runs on a release; needs a trusted publisher on pypi.org once | `pip install localpix` |
| MCP Registry | `server.json`; `publish.yml` sends it after the PyPI upload | - |
| conda-forge | after the PyPI release: `grayskull pypi localpix`, then a pull request to `conda-forge/staged-recipes` | `conda install -c conda-forge localpix` |

`homebrew/localpix.rb` here is a copy of the tap formula. After the PyPI release,
switch its `url` and `sha256` to the sdist from https://pypi.org/project/localpix/#files.

First release, in order:

1. on pypi.org add a trusted publisher: repository `YauhenBichel/localpix`, workflow `publish.yml`, environment `pypi`;
2. publish a GitHub release with the tag `v0.1.0`;
3. check `pip install localpix` in a new environment, then update the Homebrew formula.
