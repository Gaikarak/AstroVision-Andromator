# Contributing

```bash
pip install -r requirements-dev.txt
pre-commit install          # optional: runs ruff on each commit
ruff check . && python -m pytest
```

The suite needs no phone and no API key: `tests/conftest.py` installs a recording fake for `uiautomator2`, and the agent tests use a scripted vision client.

- Work on a branch and open a pull request; CI must pass on Python 3.11 and 3.12.
- A bug fix starts with a failing test that reproduces it.
- Commit messages are imperative and say why, for example `Fix back-arrow clicks being read as a Back key press`.
- Keep console output ASCII (a test enforces it).
