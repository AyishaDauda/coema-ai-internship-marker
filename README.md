# COEMA-AI — Token-Smart Internship Report Marking Assistant

[![CI — Lint, Security, Pytest & Docker](https://github.com/emmakowu3579-ui/coema-ai-internship-marker/actions/workflows/ci.yml/badge.svg)](https://github.com/emmakowu3579-ui/coema-ai-internship-marker/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

A production-ready, containerized, human-in-the-loop AI marking platform built for the **KNUST College of Engineering — Department of Computer and Biomedical Engineering (BMED) Calibrated C.O.E.MA Marking Scheme** (`100%`).

Designed to run reliably on **free-tier AI quotas** by combining **zero-token local document forensics, OCR, and Turnitin-style similarity highlighting** with **section-aware compression** and a **resilient multi-provider AI router**.

---

## Core Capabilities

### 1. Hybrid Zero-Token Pre-Audit (40–90% Token Savings)
- **Student Metadata Extraction**: Extracts Student Name, Index Number, Reference Number, Programme, Host Facility, Academic Year, and Training Period — then verifies them inside the single AI call.
- **Direct Embedded-Photo OCR (`Tesseract`)**: Automatically detects phone-photographed **KNUST `CoE-VACT` Vacation Training Log Sheets**, **Supervisor Appraisal Forms**, and **Online Course Certificates of Completion** without spending any AI vision tokens.
- **3-Track Placement Classification**: Distinguishes **In-Person**, **Hybrid**, and **Online Course (Exempt)** reports using a physical-forms override + cover/intro analysis + AI confirmation, plus a **1-click Lecturer Track Toggle** in the UI.
- **AI-Generated Document Forensics**: Flags whole-document AI templates (repeating student-name running headers, scripted PDF generators like Ghostscript/ReportLab/WeasyPrint, heavy em-dash `—` overuse, web-AI zero-width spaces, and raw Markdown leakage) and applies an automatic **Expression ≤ 4.0/10** cap.
- **Turnitin-Style Cross-Report Similarity Highlighter (0 Tokens)**: Compares passages across all reports in the batch (ignoring KNUST boilerplate) and renders **toggleable translucent colored highlight boxes** with numbered source badges directly onto the original PDF pages and Clean Text view, plus one-click page jump chips.
- **IEEE Referencing & Layout Audit**: Handles decimal/trailing-period headings (`6.0 REFERENCES`, `5.0 REFERENCES.`), multi-line IEEE entries, 1:1 citation matching, sequential Figure/Table captions, corrupted/blacked-out visual blocks, and table-to-text ratios.

### 2. Resilient Free-Tier Multi-Provider AI Router
- **Single Structured JSON Call** per report using strict Gemini `responseSchema`, trailing-comma JSON repair, automatic network-error retries (`httpx.RequestError` + `5xx`), and seamless fallback:
  - **Google Gemini (Free Tier)**: `gemini-3.5-flash-lite` → `gemini-3.8-flash` → `gemini-3.5-flash` → `gemini-3.1-flash-lite`
  - **Groq (Free Tier)**: `llama-3.3-70b-versatile`
  - **OpenRouter (Free Models)**: `openrouter/free`
- **Lecturer-to-Lecturer Marking Brief**: Generates Examiner-facing rationales, **Examiner’s 5-Point Rapid Audit Checklist**, live **High Rigor / Partial / Lazy-Flawed** band pills, and programmatic **Hard Anti-Summary Ceilings** (`Activities ≤ 13.5/30`, `Results ≤ 7.5/20` strictly for truly lazy table dumps/rehashes).
- **SHA-256 SQLite Cache**: Unchanged files are never re-graded or charged tokens twice.

### 3. Minimalist Frosted-Glass Studio & Batch Workflow
- **Batch Upload**: Multi-file upload, folder picker, **`.zip` archive upload** (great for private Google Drive folders), **Google Drive Link import**, and `./reports` folder scan.
- **Side-by-Side Glass Studio**: Read exact visual PDF pages (zoomable PNG rendering that works in every browser & webview) alongside tactile `−`/`+` steppers, smooth sliders, live AI deltas, **Retry Failed**, **Clear All**, and **2-Tab KNUST Excel Marksheet (`.xlsx`) & CSV export**.

---

## Quick Start (Docker — Recommended)

### 1. Launch the Container
```bash
docker compose up --build -d
```
Visit **http://localhost:8000** in your browser.

### 2. Configure 1–3 Free AI Keys
Click **AI Keys** in the top bar (or copy `.env.example` to `.env`) and paste at least one free API key:
- **Google Gemini (Recommended Primary)**: https://aistudio.google.com/apikey
- **Groq (Fast Secondary Failover)**: https://console.groq.com/keys
- **OpenRouter (Free Fallback)**: https://openrouter.ai/keys

Click **Test AI** in the header to verify live connectivity.

---

## Testing, Linting & CI/CD

GitHub Actions automatically runs on every push and pull request (`.github/workflows/ci.yml`):
1. **Privacy & Secret Guard**: Blocks commits containing student reports (`reports/*.pdf|docx|zip`), `data/`, `exports/`, or `.env`.
2. **Lint & Security**: `ruff check` + `bandit -r app -ll`.
3. **Automated Pytest Suite**: Full offline unit & integration tests with coverage (`pytest --cov=app`).
4. **Docker Smoke Test**: Builds the hardened non-root container and verifies `GET /api/health` returns `200 OK`.
5. **Release CD (`.github/workflows/release-docker.yml`)**: Pushing a version tag (`git tag v2.0.0 && git push --tags`) builds and publishes the Docker image to GitHub Container Registry (`ghcr.io`).

### Run Checks Locally
```bash
pip install -r requirements-dev.txt
ruff check app tests
bandit -r app -ll
pytest --cov=app --cov-report=term-missing
```

---

## Project Structure
```text
├── app/
│   ├── config.py           # Settings & BMED C.O.E.MA rubric bands
│   ├── database.py         # SQLite cache, settings, migrations & overrides
│   ├── extractor.py        # PDF/DOCX extraction, embedded-photo OCR & forensics
│   ├── deterministic.py    # Zero-token rubric audit, 3-mode Track & AI forensics
│   ├── compressor.py       # Section-aware digest builder (40-90% token savings)
│   ├── similarity.py       # Turnitin-style 6-word shingle passage matcher
│   ├── llm_router.py       # Multi-provider AI router with strict JSON & failover
│   ├── grader.py           # End-to-end hybrid grading orchestrator
│   ├── gdrive.py           # Google Drive folder/file/Docs importer
│   ├── exporter.py         # 2-tab KNUST Excel (.xlsx) & CSV marksheet exporter
│   ├── main.py             # FastAPI backend, visual PDF renderer & batch worker
│   └── static/index.html   # Minimalist frosted-glass Dashboard & Studio UI
├── tests/                  # Automated offline pytest suite
├── .github/workflows/      # GitHub Actions CI & GHCR Docker release CD
├── Dockerfile              # Non-root Python 3.11 + Tesseract OCR + HEALTHCHECK
└── docker-compose.yml
```
