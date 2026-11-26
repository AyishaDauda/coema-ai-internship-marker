# Contributing to COEMA-AI

Thank you for helping improve **COEMA-AI**!

## Privacy & Security Rules
- **NEVER commit student reports** (`.pdf`, `.docx`, `.zip`), SQLite databases (`data/grades.db`), exported marksheets (`exports/`), or `.env` API keys. Our CI workflow automatically fails PRs if any sensitive files are tracked.
- Keep all automated tests offline and deterministic using synthetic PDFs/DOCX and mocked HTTP responses (`tests/conftest.py`).

## Local Development Workflow
1. Create a virtual environment and install dev dependencies:
   ```bash
   python -m venv .venv
   # Windows: .\.venv\Scripts\activate  |  macOS/Linux: source .venv/bin/activate
   pip install -r requirements-dev.txt
   ```
2. Run linting & security checks:
   ```bash
   ruff check app tests
   bandit -r app -ll
   ```
3. Run the full `pytest` suite:
   ```bash
   pytest --cov=app --cov-report=term-missing
   ```
4. Verify Docker container build & healthcheck:
   ```bash
   docker compose up --build -d
   ```
