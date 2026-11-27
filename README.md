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

## Fork, Clone & Run Locally

Anyone can fork and run **COEMA-AI** locally in under 3 minutes using **Docker** (recommended — zero OS setup) or a **local Python virtual environment**.

### Prerequisites
- **Git**
- **One of the following runtimes:**
  - **Docker Desktop** (Windows/macOS) or Docker Engine + Compose (Linux) — *recommended, includes Tesseract OCR pre-configured*
  - **OR** **Python 3.10+** and **Tesseract OCR** (optional if you only grade digital text PDFs, required for photographed log sheets & appraisal forms)
- **At least one free AI API key** (no credit card required):
  - **Google Gemini (Recommended Primary):** https://aistudio.google.com/apikey
  - **Groq (Fast Secondary Failover):** https://console.groq.com/keys
  - **OpenRouter (Free Fallback):** https://openrouter.ai/keys

---

### Step 1: Fork & Clone the Repository
1. Click **Fork** at the top-right of https://github.com/emmakowu3579-ui/coema-ai-internship-marker to create your own copy on GitHub.
2. Clone your fork locally (replace `<your-username>` with your GitHub username):
   ```bash
   git clone https://github.com/<your-username>/coema-ai-internship-marker.git
   cd coema-ai-internship-marker
   ```
3. *(Optional)* Add the original repo as `upstream` so you can pull future updates easily:
   ```bash
   git remote add upstream https://github.com/emmakowu3579-ui/coema-ai-internship-marker.git
   ```

---

### Step 2: Configure Environment Variables (Optional Pre-Setup)
You can configure your free AI API keys **either** via the Web UI after startup (click **AI Keys** in the top bar) **or** ahead of time in a `.env` file:

**macOS / Linux:**
```bash
cp .env.example .env
```
**Windows (PowerShell):**
```powershell
Copy-Item .env.example .env
```
Open `.env` and paste at least one key (`GEMINI_API_KEY`, `GROQ_API_KEY`, or `OPENROUTER_API_KEY`).  
> **Privacy Note:** `.env`, `data/`, `exports/`, and student reports in `reports/` are strictly excluded by `.gitignore` and guarded by CI so your API keys and student files are never committed to Git.

---

### Step 3: Run the App Locally

#### Option A — Docker Compose (Recommended)
Everything (Python 3.11, PyMuPDF, Tesseract OCR, FastAPI) is bundled inside the container:
```bash
docker compose up --build -d
```
Verify the container is healthy:
```bash
docker compose ps
```
Open **http://localhost:8000** in your browser.

To view logs or stop the server:
```bash
docker compose logs -f coema-ai
docker compose down
```

#### Option B — Local Python Virtual Environment (Without Docker)
1. **Install Tesseract OCR** (for photographed KNUST log sheets, appraisals & certificates):
   - **Windows:** `winget install UB-Mannheim.TesseractOCR` (then ensure `C:\Program Files\Tesseract-OCR` is in your system `PATH`)
   - **macOS:** `brew install tesseract`
   - **Ubuntu / Debian:** `sudo apt-get update && sudo apt-get install -y tesseract-ocr tesseract-ocr-eng`
2. **Create and activate a virtual environment:**
   - **Windows (PowerShell):**
     ```powershell
     python -m venv .venv
     .\.venv\Scripts\Activate.ps1
     ```
   - **macOS / Linux:**
     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     ```
3. **Install dependencies:**
   ```bash
   pip install --upgrade pip
   pip install -r requirements.txt
   ```
4. **Start the local server:**
   ```bash
   uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
   ```
5. Open **http://localhost:8000** in your browser.

---

### Step 4: Verify & Grade Your First Batch
1. Open **http://localhost:8000**.
2. If you skipped `.env`, click **AI Keys** in the top bar, paste 1–3 free API keys, and click **Save Keys**.
3. Click **Test AI** in the header — you should see a green `OK` latency badge for each configured provider.
4. Load reports using any of the 4 supported inputs:
   - **Upload Reports:** Select `.pdf`, `.docx`, or a `.zip` archive of reports.
   - **Import Google Drive:** Paste a public Drive folder/file link (or download a private folder as `.zip` and upload it).
   - **Drop into `./reports`:** Copy `.pdf`/`.docx` files into the local `reports/` folder and click **Scan Folder**.
   - **Read Single Report:** Quickly inspect & grade one local file or Drive link.
5. Open any graded report in the **Side-by-Side Glass Studio** to inspect visual PDF pages, toggle **Highlight Similarities**, adjust criterion sliders or Track (`In-Person | Hybrid | Online Course`), and export the final **Excel (`.xlsx`)** or **CSV** marksheet.

---

### Troubleshooting
- **Port `8000` is already in use:** In `docker-compose.yml`, change `"8000:8000"` to `"8080:8000"` (or run `uvicorn app.main:app --port 8080`) and visit `http://localhost:8080`.
- **Docker permission error on Linux bind mounts (`./data` or `./reports`):** Run `mkdir -p data exports reports && chmod 777 data exports reports` before `docker compose up -d`.
- **OCR skipped when running without Docker on Windows:** Confirm `tesseract --version` works in a new terminal, or set `ENABLE_OCR=false` in `.env` if you only grade digital text PDFs.
- **Want a fresh slate without losing your API keys:** Use the **Clear All** button in the Web UI (preserves saved API keys while removing all graded reports from SQLite).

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
