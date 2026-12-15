# Package managers

What works now.

| Where | State | Install line |
|---|---|---|
| PyPI | released by the workflow `publish.yml` on each GitHub release (trusted publishing) | `pip install localpix` |
| Git (uv, pipx, pip) | newest code from `main` | `uv tool install git+https://github.com/YauhenBichel/localpix` |
| Homebrew | formula in the tap [YauhenBichel/homebrew-tap](https://github.com/YauhenBichel/homebrew-tap), built from the PyPI sdist | `brew install yauhenbichel/tap/localpix` |
| Docker | `Dockerfile`, built and run in the tests | `docker build -t localpix .` |
| Docker image on ghcr.io | workflow `image.yml`, runs on a release or by hand (with a tag) | `docker pull ghcr.io/yauhenbichel/localpix` |
| MCP Registry | `server.json`; `publish.yml` sends it after the PyPI upload | - |
| conda-forge | not yet: `grayskull pypi localpix`, then a pull request to `conda-forge/staged-recipes` | `conda install -c conda-forge localpix` |

`homebrew/localpix.rb` here is a copy of the tap formula.

Each new release, in order:

1. raise the version in `pyproject.toml`, `server.json` and `CHANGELOG.md` in a pull request;
2. publish a GitHub release with the tag `vX.Y.Z`: `publish.yml` uploads to PyPI and the MCP Registry, `image.yml` pushes the Docker image;
3. check `pip install localpix==X.Y.Z` in a new environment;
4. in the tap, set `url` and `sha256` of the formula to the new sdist from https://pypi.org/project/localpix/#files, and copy it here.
