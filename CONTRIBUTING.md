# Contributing to PeerShare

Thanks for considering a contribution! This project welcomes issues, bug
reports, and pull requests.

## Getting Started

1. Fork the repository and clone your fork.
2. Create a virtual environment and install dev dependencies:
   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements-dev.txt
   ```
3. Copy `.env.example` to `.env` and adjust values as needed.
4. Run the test suite to confirm a clean baseline:
   ```bash
   pytest
   ```

## Development Workflow

1. Create a feature branch: `git checkout -b feature/short-description`
2. Make your changes, with tests for any new behavior.
3. Run the linter and tests before pushing:
   ```bash
   ruff check src tests
   pytest --cov=src/peershare
   ```
4. Commit using clear, descriptive messages (conventional commits, e.g.
   `fix: correct proof-of-work difficulty check`, are appreciated but not
   required).
5. Open a pull request against `main` describing the change and the
   motivation behind it. Link any related issues.

## Code Style

- Follow PEP 8; `ruff` enforces this automatically (`ruff check --fix`).
- Type hints are encouraged for new code.
- Keep functions small and focused; prefer composing small functions in
  `services.py` over adding logic directly into route handlers.
- No `TODO`s, placeholder implementations, or commented-out dead code in
  submitted PRs.

## Reporting Bugs

Please use the "Bug report" issue template and include:
- Steps to reproduce
- Expected vs. actual behavior
- Your environment (OS, Python version, storage backend)

## Suggesting Enhancements

Open an issue using the "Feature request" template describing the
motivation and, if possible, a rough approach.

## Security Issues

Please see [SECURITY.md](SECURITY.md) — do not open a public issue for
vulnerabilities.
