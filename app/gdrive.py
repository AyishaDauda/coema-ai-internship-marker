"""Google Drive Importer for COEMA-AI.

Supports importing student reports (.pdf, .docx, or Google Docs exported as .docx) from:
1. A shared Google Drive Folder URL (https://drive.google.com/drive/folders/<ID>)
2. A shared Google Drive File / Google Doc URL (https://drive.google.com/file/d/<ID> or /document/d/<ID>)

Uses official Google Drive API v3 if an optional free API key is provided (supports 100s+ files
with pagination), and seamlessly falls back to `gdown` (zero setup) for public/shared links.
"""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Any

import httpx

logger = logging.getLogger(__name__)

VALID_EXTS = {".pdf", ".docx"}
GDOC_MIME = "application/vnd.google-apps.document"
PDF_MIME = "application/pdf"
DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


def parse_gdrive_url(url: str) -> tuple[str, str]:
    """Return (kind, resource_id) where kind is 'folder', 'gdoc', or 'file'."""
    u = url.strip()
    m_folder = re.search(r"/folders/([a-zA-Z0-9_-]{10,})", u)
    if m_folder:
        return "folder", m_folder.group(1)

    m_gdoc = re.search(r"docs\.google\.com/document/d/([a-zA-Z0-9_-]{10,})", u)
    if m_gdoc:
        return "gdoc", m_gdoc.group(1)

    m_file = re.search(r"/file/d/([a-zA-Z0-9_-]{10,})", u)
    if m_file:
        return "file", m_file.group(1)

    m_id = re.search(r"[?&]id=([a-zA-Z0-9_-]{10,})", u)
    if m_id:
        return "file", m_id.group(1)

    raise ValueError(
        "Could not recognize Google Drive URL. Please paste a valid Google Drive folder or file link "
        "(shared as 'Anyone with the link can view')."
    )


def _safe_filename(name: str, default_ext: str = ".pdf") -> str:
    clean = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name).strip(" .")
    if not clean:
        clean = f"gdrive_report{default_ext}"
    if not Path(clean).suffix:
        clean += default_ext
    return clean


async def _download_folder_via_api(folder_id: str, api_key: str, dest_dir: Path) -> list[Path]:
    """Use Google Drive API v3 (supports unlimited files via pagination) for public/shared folders."""
    downloaded: list[Path] = []
    page_token: str | None = None

    async with httpx.AsyncClient(timeout=90.0, follow_redirects=True) as client:
        files_meta: list[dict[str, Any]] = []
        while True:
            params: dict[str, Any] = {
                "q": f"'{folder_id}' in parents and trashed = false",
                "fields": "nextPageToken, files(id, name, mimeType)",
                "pageSize": 100,
                "key": api_key,
            }
            if page_token:
                params["pageToken"] = page_token
            resp = await client.get("https://www.googleapis.com/drive/v3/files", params=params)
            resp.raise_for_status()
            data = resp.json()
            files_meta.extend(data.get("files", []))
            page_token = data.get("nextPageToken")
            if not page_token:
                break

        for f in files_meta:
            fid = f["id"]
            fname = f.get("name", f"{fid}.pdf")
            mime = f.get("mimeType", "")
            ext = Path(fname).suffix.lower()

            if mime == GDOC_MIME:
                out_name = _safe_filename(Path(fname).stem + ".docx", ".docx")
                dl_url = f"https://www.googleapis.com/drive/v3/files/{fid}/export"
                dl_params = {"mimeType": DOCX_MIME, "key": api_key}
            elif ext in VALID_EXTS or mime in (PDF_MIME, DOCX_MIME):
                default_ext = ".docx" if mime == DOCX_MIME else ".pdf"
                out_name = _safe_filename(fname, default_ext)
                dl_url = f"https://www.googleapis.com/drive/v3/files/{fid}"
                dl_params = {"alt": "media", "key": api_key}
            else:
                continue

            out_path = dest_dir / out_name
            r = await client.get(dl_url, params=dl_params)
            if r.status_code == 200 and r.content:
                out_path.write_bytes(r.content)
                downloaded.append(out_path)

    return downloaded


async def _download_single_gdoc(doc_id: str, dest_dir: Path) -> list[Path]:
    """Export a shared Google Doc directly as .docx (no API key required)."""
    url = f"https://docs.google.com/document/d/{doc_id}/export?format=docx"
    async with httpx.AsyncClient(timeout=60.0, follow_redirects=True) as client:
        resp = await client.get(url)
        resp.raise_for_status()
        # Try to extract filename from Content-Disposition
        cd = resp.headers.get("content-disposition", "")
        m = re.search(r'filename\*?=(?:UTF-8\'\')?"?([^";\n]+)"?', cd, re.IGNORECASE)
        fname = _safe_filename(m.group(1) if m else f"gdoc_{doc_id}.docx", ".docx")
        out_path = dest_dir / fname
        out_path.write_bytes(resp.content)
        return [out_path]


async def _download_single_direct(file_id: str, dest_dir: Path) -> list[Path] | None:
    """Try Google's direct usercontent download endpoint before falling back to gdown."""
    url = f"https://drive.usercontent.google.com/download?id={file_id}&export=download&confirm=t"
    async with httpx.AsyncClient(timeout=60.0, follow_redirects=True) as client:
        resp = await client.get(url)
        if resp.status_code != 200 or not resp.content:
            return None
        ctype = (resp.headers.get("content-type") or "").lower()
        head = resp.content[:8]
        # If Google redirected to a sign-in or HTML warning page, it's not a direct binary file
        if "text/html" in ctype and not (head.startswith(b"%PDF") or head.startswith(b"PK")):
            body_preview = resp.text[:2000].lower()
            if "accounts.google.com" in str(resp.url).lower() or "sign in" in body_preview or "access denied" in body_preview:
                raise PermissionError(
                    "This Google Drive file is private or restricted to your organization. "
                    "Change sharing to 'Anyone with the link → Viewer', or download the folder as a .zip from Google Drive and upload it using 'Upload All Files'."
                )
            return None

        cd = resp.headers.get("content-disposition", "")
        m = re.search(r'filename\*?=(?:UTF-8\'\')?"?([^";\n]+)"?', cd, re.IGNORECASE)
        default_ext = ".docx" if head.startswith(b"PK") else ".pdf"
        fname = _safe_filename(m.group(1) if m else f"gdrive_{file_id}{default_ext}", default_ext)
        if Path(fname).suffix.lower() not in VALID_EXTS:
            fname = Path(fname).stem + default_ext
        out_path = dest_dir / fname
        out_path.write_bytes(resp.content)
        return [out_path]


def _download_with_gdown_sync(kind: str, resource_id: str, url: str, dest_dir: Path) -> list[Path]:
    """Fallback zero-auth download via gdown for shared Drive folders & files."""
    import gdown
    from gdown.exceptions import FileURLRetrievalError

    before = {p.resolve() for p in dest_dir.rglob("*") if p.is_file()}
    retrieval_err: Exception | None = None

    try:
        if kind == "folder":
            gdown.download_folder(
                id=resource_id,
                output=str(dest_dir),
                quiet=True,
                use_cookies=False,
                remaining_ok=True,
            )
        else:
            gdown.download(
                id=resource_id,
                output=str(dest_dir) + "/",
                quiet=True,
                fuzzy=True,
            )
    except FileURLRetrievalError as exc:
        retrieval_err = exc

    after = [p for p in dest_dir.rglob("*") if p.is_file()]
    new_valid: list[Path] = []
    for p in after:
        if p.resolve() not in before and p.suffix.lower() in VALID_EXTS and not p.name.startswith("~$"):
            new_valid.append(p)

    # If some files succeeded before a restricted/Google-Doc file triggered an error, keep them!
    if new_valid:
        return sorted(new_valid)

    if retrieval_err is not None:
        raise PermissionError(
            "Google Drive blocked public download for this link. Make sure sharing is set to "
            "'Anyone with the link → Viewer' (not restricted to your university/domain). "
            "Tip: For private folders, right-click the folder in Google Drive → Download (.zip), "
            "then upload that .zip file directly with 'Upload All Files'."
        ) from retrieval_err

    return sorted(
        p for p in after if p.suffix.lower() in VALID_EXTS and not p.name.startswith("~$")
    )


async def import_from_gdrive(
    url: str,
    dest_dir: Path,
    gdrive_api_key: str = "",
) -> list[Path]:
    """Download .pdf / .docx internship reports from a shared Google Drive link."""
    import asyncio

    dest_dir.mkdir(parents=True, exist_ok=True)
    kind, resource_id = parse_gdrive_url(url)

    if kind == "gdoc":
        return await _download_single_gdoc(resource_id, dest_dir)

    if kind == "file":
        direct = await _download_single_direct(resource_id, dest_dir)
        if direct:
            return direct

    if kind == "folder" and gdrive_api_key.strip():
        try:
            files = await _download_folder_via_api(resource_id, gdrive_api_key.strip(), dest_dir)
            if files:
                return files
        except Exception as exc:
            logger.warning("Drive API v3 download failed (%s), falling back to gdown...", exc)

    # Zero-auth gdown download in worker thread so FastAPI event loop stays responsive
    return await asyncio.to_thread(_download_with_gdown_sync, kind, resource_id, url, dest_dir)
