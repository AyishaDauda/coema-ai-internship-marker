"""Shared pytest fixtures and synthetic PDF/DOCX report generators (zero student PII)."""

from __future__ import annotations

from pathlib import Path

import fitz
import pytest
from docx import Document as DocxDocument

from app import database as db
from app.config import settings
from app.similarity import _SIM_CACHE


@pytest.fixture()
def isolated_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Isolate SQLite DB, reports, and exports per test so real user data is never touched."""
    monkeypatch.setattr(settings, "data_dir", str(tmp_path / "data"))
    monkeypatch.setattr(settings, "reports_dir", str(tmp_path / "reports"))
    monkeypatch.setattr(settings, "exports_dir", str(tmp_path / "exports"))
    monkeypatch.setattr(settings, "enable_ocr", False)
    monkeypatch.setattr(settings, "rate_limit_delay_seconds", 0.0)
    settings.reports_path.mkdir(parents=True, exist_ok=True)
    settings.data_path.mkdir(parents=True, exist_ok=True)
    settings.exports_path.mkdir(parents=True, exist_ok=True)
    _SIM_CACHE.clear()
    db.init_db()
    return tmp_path


def make_good_bmed_pdf(path: Path) -> Path:
    doc = fitz.open()
    p1 = doc.new_page()
    p1.insert_text(
        (72, 90),
        "KWAME NKRUMAH UNIVERSITY OF SCIENCE AND TECHNOLOGY\n"
        "COLLEGE OF ENGINEERING\n\n"
        "AN INTERNSHIP REPORT ON INDUSTRIAL EXPERIENCE AT KOMFO ANOKYE TEACHING HOSPITAL\n\n"
        "Name: Kwame Mensah\n"
        "Index Number: 7284512\n"
        "Reference Number: 20945120\n"
        "Programme: BSc. Biomedical Engineering\n"
        "Academic Year: 2025/2026\n"
        "Training Period: 14th September 2026 to 9th October 2026\n",
        fontsize=11,
    )
    p2 = doc.new_page()
    p2.insert_textbox(
        fitz.Rect(50, 50, 545, 760),
        "1.0 INTRODUCTION\n"
        "The purpose of the vacation training under the College of Engineering, KNUST is to expose biomedical "
        "engineering students to clinical instrumentation maintenance and hospital safety practices [1]. "
        "As shown in Figure 1, the biomedical workshop supports ICU and theatre devices.\n\n"
        "2.0 INTERNSHIP WEEKS\n"
        "Week 1: Health and safety orientation and electrical safety testing of patient monitors.\n"
        "Week 2: Calibrated infusion pumps using a digital flow analyzer and verified occlusion thresholds.\n"
        "Week 3: Replaced faulty power supply capacitors on a suction machine and tested vacuum pressure.\n"
        "Figure 1: Biomedical workshop electrical safety bench.\n"
        "Figure 2: Infusion pump flow calibration graph.\n\n"
        "3.0 KNOWLEDGE AND SKILLS ACQUIRED\n"
        "As illustrated in Figure 2, preventive maintenance reduced pump drift within +/-2% tolerance [2]. "
        "Observed that spare-part delays were the primary cause of ICU equipment downtime.\n\n"
        "4.0 CONCLUSION\n"
        "The clinical engineering attachment strengthened my practical troubleshooting and maintenance skills.\n\n"
        "6.0 REFERENCES\n"
        "[1] B. Yeboah-Akowuah, \"KNUST Vacation Training Guidelines,\" KNUST Press, 2024.\n"
        "[2] J. Smith and A. Doe, \"Infusion Pump Calibration,\" IEEE Trans. Biomed. Eng., vol. 12, pp. 45-50, 2023.\n",
        fontsize=10,
    )
    p3 = doc.new_page()
    p3.insert_text(
        (72, 90),
        "Our Ref: CoE-VACT/2026\n"
        "2025/2026 Vacation Training Log Sheet\n"
        "ACTIVITIES UNDERTAKEN\n"
        "Week Begins: 14th September 2026   Week Ends: 9th October 2026   Week No: 4\n\n"
        "SUPERVISOR APPRAISAL FORM\n"
        "Industrial Supervisor Assessment: Punctuality 5/5, Technical Competence 5/5.\n",
        fontsize=10,
    )
    doc.set_metadata({"creator": "Microsoft® Word 2024", "producer": "Microsoft® Word 2024"})
    doc.save(str(path))
    doc.close()
    return path


def make_online_course_pdf(path: Path) -> Path:
    doc = fitz.open()
    p1 = doc.new_page()
    p1.insert_text(
        (72, 90),
        "KWAME NKRUMAH UNIVERSITY OF SCIENCE AND TECHNOLOGY\n"
        "VACATION INDUSTRIAL TRAINING REPORT\n"
        "UDEMY ONLINE COURSE: PYTHON FOR BIOMEDICAL SIGNAL PROCESSING\n"
        "Name: Akosua Boateng\n"
        "Index Number: 7289001\n"
        "Programme: BSc. Biomedical Engineering\n"
        "Academic Year: 2025/2026\n",
        fontsize=11,
    )
    p2 = doc.new_page()
    p2.insert_text(
        (72, 72),
        "1.0 INTRODUCTION\n"
        "This report documents a self-paced online course completed on Udemy covering ECG filtering in Python.\n\n"
        "2.0 WEEKLY ACTIVITIES\n"
        "Week 1: Completed NumPy and SciPy signal processing modules and built a Butterworth bandpass filter.\n"
        "Week 2: Implemented Pan-Tompkins QRS peak detection on MIT-BIH ECG recordings.\n\n"
        "3.0 CONCLUSION\n"
        "The online course built strong biomedical signal analysis skills.\n\n"
        "5.0 REFERENCES.\n"
        "[1] A. Author, \"ECG Filtering Guide,\" IEEE Access, vol. 8, pp. 10-20, 2022.\n",
        fontsize=10,
    )
    p3 = doc.new_page()
    p3.insert_text(
        (72, 90),
        "CERTIFICATE OF COMPLETION\n"
        "Udemy\n"
        "Certificate no: UC-12345678\n"
        "Akosua Boateng\n"
        "Total hours: 64\n",
        fontsize=11,
    )
    doc.save(str(path))
    doc.close()
    return path


def make_ai_generated_pdf(path: Path) -> Path:
    doc = fitz.open()
    p1 = doc.new_page()
    p1.insert_text(
        (72, 90),
        "KWAME NKRUMAH UNIVERSITY OF SCIENCE AND TECHNOLOGY\n"
        "VACATION INDUSTRIAL TRAINING REPORT\n"
        "Name: Jane Sample Doe\n"
        "Index Number: 7291323\n"
        "Programme: BSc. Biomedical Engineering\n"
        "Academic Year: 2025/2026\n",
        fontsize=11,
    )
    em_block = (
        "In today's rapidly evolving world — it is of paramount importance to delve into "
        "biomedical engineering — a testament to seamless integration — bridging theory and practice — "
        "delivering invaluable insights — across clinical workflows — with precision.\n"
    )
    for page_i in range(2, 7):
        p = doc.new_page()
        # Classic AI-generated running header containing report title + student full name
        p.insert_text((72, 36), "Vacation Industrial Training Report – Jane Sample Doe", fontsize=9)
        p.insert_text((72, 90), f"Section {page_i}\n" + (em_block * 4), fontsize=10)
    doc.set_metadata({"creator": "", "producer": "GPL Ghostscript 10.05.1"})
    doc.save(str(path))
    doc.close()
    return path


def make_flawed_docx(path: Path) -> Path:
    doc = DocxDocument()
    doc.add_heading("VACATION TRAINING REPORT", level=1)
    doc.add_paragraph("Submitted by: Kofi Asante")
    doc.add_paragraph("Index Number: 7289911")
    doc.add_paragraph("Programme: Electrical Engineering")
    doc.add_heading("1. Introduction", level=2)
    doc.add_paragraph(
        "In today's rapidly evolving world, it is of paramount importance to delve into industrial training. "
        "This report is a testament to the seamless integration of theory and practice."
    )
    doc.add_heading("2. Weekly Activities", level=2)
    doc.add_paragraph("Figure 2: Transformer winding diagram.")
    doc.add_paragraph("Figure 1: Substation layout (out of order).")
    doc.add_paragraph("Week 1: Observed transformer maintenance at substation.")
    doc.add_heading("3. Conclusion", level=2)
    doc.add_paragraph("In conclusion, this internship has been an invaluable experience.")
    doc.save(str(path))
    return path
