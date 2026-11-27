"""Cross-platform zero-dependency bootstrapper & local launcher for COEMA-AI.

Uses only the Python standard library so it can run inside a brand-new .venv
before third-party packages are installed.
"""

from __future__ import annotations

import hashlib
import importlib.metadata
import importlib.util
import os
import re
import shutil
import socket
import subprocess  # nosec B404
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
REQ_FILE = ROOT_DIR / "requirements.txt"
HASH_FILE = ROOT_DIR / ".venv" / ".req_hash"
ENV_FILE = ROOT_DIR / ".env"
ENV_EXAMPLE = ROOT_DIR / ".env.example"

REQUIRED_MODULES = ("fastapi", "uvicorn", "fitz", "docx", "openpyxl", "httpx")
CANDIDATE_PORTS = (8000, 8001, 8002, 8080, 8081, 8888)


def _requirements_hash() -> str:
    return hashlib.sha256(REQ_FILE.read_bytes()).hexdigest()


def _missing_core_modules() -> list[str]:
    return [mod for mod in REQUIRED_MODULES if importlib.util.find_spec(mod) is None]


def _missing_declared_packages() -> list[str]:
    """Check requirements.txt packages via stdlib importlib.metadata (0 network calls)."""
    missing: list[str] = []
    for raw_line in REQ_FILE.read_text(encoding="utf-8").splitlines():
        line = raw_line.split("#", 1)[0].strip()
        if not line:
            continue
        match = re.match(r"^([A-Za-z0-9_.-]+)", line)
        if not match:
            continue
        pkg = match.group(1)
        try:
            importlib.metadata.version(pkg)
        except importlib.metadata.PackageNotFoundError:
            missing.append(pkg)
    return missing


def ensure_dependencies() -> None:
    """Install requirements.txt only when packages are missing or requirements changed."""
    current_hash = _requirements_hash()
    saved_hash = HASH_FILE.read_text(encoding="utf-8").strip() if HASH_FILE.exists() else ""
    missing_mods = _missing_core_modules()
    missing_pkgs = _missing_declared_packages()

    if not missing_mods and not missing_pkgs:
        if saved_hash != current_hash:
            HASH_FILE.parent.mkdir(parents=True, exist_ok=True)
            HASH_FILE.write_text(current_hash, encoding="utf-8")
        print("[2/4] All Python libraries are already installed and ready.")
        return

    missing_list = sorted(set(missing_pkgs or missing_mods))
    print(f"[2/4] Installing missing Python libraries ({', '.join(missing_list[:5])})...")
    print("      First-time setup takes ~1-2 minutes. Please wait...")
    res = subprocess.run(  # nosec B603
        [
            sys.executable,
            "-m",
            "pip",
            "install",
            "--disable-pip-version-check",
            "--retries",
            "2",
            "--timeout",
            "20",
            "-r",
            str(REQ_FILE),
        ],
        cwd=str(ROOT_DIR),
        check=False,
    )
    if res.returncode != 0:
        raise RuntimeError(
            "pip install failed. Check your internet connection and retry."
        )
    HASH_FILE.parent.mkdir(parents=True, exist_ok=True)
    HASH_FILE.write_text(current_hash, encoding="utf-8")


def ensure_env_file() -> None:
    """Create .env from .env.example on first run without overwriting user edits."""
    if not ENV_FILE.exists() and ENV_EXAMPLE.exists():
        shutil.copyfile(ENV_EXAMPLE, ENV_FILE)
        print("[3/4] Created .env from .env.example (you can also set API keys in the Web UI).")
    else:
        print("[3/4] Using existing .env configuration.")


def ensure_tesseract_on_path() -> None:
    """Detect Tesseract OCR (including common Windows install paths) without blocking startup."""
    if shutil.which("tesseract"):
        return

    if os.name == "nt":
        win_candidates = (
            Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Tesseract-OCR",
            Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Tesseract-OCR",
            Path.home() / "AppData" / "Local" / "Programs" / "Tesseract-OCR",
        )
        for folder in win_candidates:
            if (folder / "tesseract.exe").exists():
                os.environ["PATH"] = f"{folder};{os.environ.get('PATH', '')}"
                print(f"[INFO] Found Tesseract OCR at {folder}")
                return

    print("[INFO] Tesseract OCR not found on PATH.")
    print("       Digital PDF/DOCX reports work normally. To enable OCR for photographed")
    if os.name == "nt":
        print("       log sheets/appraisals, run: winget install UB-Mannheim.TesseractOCR")
    elif sys.platform == "darwin":
        print("       log sheets/appraisals, run: brew install tesseract")
    else:
        print("       log sheets/appraisals, run: sudo apt-get install -y tesseract-ocr tesseract-ocr-eng")


def _is_coema_healthy(port: int, timeout: float = 1.5) -> bool:
    url = f"http://127.0.0.1:{port}/api/health"
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:  # nosec B310
            if resp.status == 200:
                body = resp.read().decode("utf-8", errors="ignore")
                return '"status":"ok"' in body or '"status": "ok"' in body
    except Exception:
        return False
    return False


def _is_port_free(host: str, port: int) -> bool:
    # Check both IPv4 loopback and wildcard so we don't collide with Docker/WSL relays
    for bind_host in (host, "0.0.0.0"):  # nosec B104
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind((bind_host, port))
            except OSError:
                return False
    return True


def select_port(host: str, preferred_port: int = 8000) -> tuple[int, bool]:
    """Return (port, already_running_coema).

    If COEMA-AI is already responding healthy on preferred_port, reuse it.
    Otherwise find the first truly bindable port so hung relays never break launch.
    """
    if _is_coema_healthy(preferred_port):
        return preferred_port, True

    ports = [preferred_port] + [p for p in CANDIDATE_PORTS if p != preferred_port]
    for port in ports:
        if _is_port_free(host, port):
            return port, False

    # Last resort: ask OS for an ephemeral free port
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind((host, 0))
        return int(s.getsockname()[1]), False


def _open_browser_when_ready(port: int, stop_event: threading.Event) -> None:
    """Poll /api/health and open the browser ONLY once the server responds 200 OK."""
    url = f"http://127.0.0.1:{port}"
    deadline = time.monotonic() + 45.0
    while not stop_event.is_set() and time.monotonic() < deadline:
        if _is_coema_healthy(port, timeout=1.0):
            print(f"\n[READY] COEMA-AI is live! Opening {url} in your browser...\n")
            webbrowser.open(url)
            return
        stop_event.wait(0.4)


def main() -> int:
    os.chdir(ROOT_DIR)
    ensure_dependencies()
    ensure_env_file()
    ensure_tesseract_on_path()

    in_codespaces = bool(os.environ.get("CODESPACES"))
    in_ssh = bool(os.environ.get("SSH_CONNECTION"))
    host = "0.0.0.0" if in_codespaces else "127.0.0.1"  # nosec B104
    preferred_port = int(os.environ.get("COEMA_PORT", "8000"))

    port, already_running = select_port(host, preferred_port)
    url = f"http://127.0.0.1:{port}"

    if already_running:
        print(f"[4/4] COEMA-AI is already running at {url}!")
        if not in_codespaces and not in_ssh and not os.environ.get("COEMA_NO_BROWSER"):
            webbrowser.open(url)
        return 0

    if port != preferred_port:
        print(
            f"[INFO] Port {preferred_port} is busy (e.g. Docker or another app). "
            f"Using free port {port} instead."
        )

    print(f"[4/4] Starting COEMA-AI at {url} ...")
    print("      Keep this window open while marking. Press Ctrl+C to stop.\n")

    stop_event = threading.Event()
    if not in_codespaces and not in_ssh and not os.environ.get("COEMA_NO_BROWSER"):
        threading.Thread(
            target=_open_browser_when_ready,
            args=(port, stop_event),
            daemon=True,
        ).start()

    try:
        res = subprocess.run(  # nosec B603
            [
                sys.executable,
                "-m",
                "uvicorn",
                "app.main:app",
                "--host",
                host,
                "--port",
                str(port),
            ],
            cwd=str(ROOT_DIR),
            check=False,
        )
        return int(res.returncode)
    except KeyboardInterrupt:
        print("\nCOEMA-AI stopped.")
        return 0
    finally:
        stop_event.set()


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"\n[ERROR] {exc}")
        raise SystemExit(1) from exc
