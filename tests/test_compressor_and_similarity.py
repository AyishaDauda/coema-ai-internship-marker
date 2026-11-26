"""Tests for section-aware token compressor and Turnitin-style similarity highlighter."""

from __future__ import annotations

from pathlib import Path

import fitz

from app.compressor import compress_report
from app.extractor import extract_document
from app.main import _draw_similarity_highlights
from app.similarity import analyze_report_similarities
from tests.conftest import make_good_bmed_pdf


def test_compressor_captures_knust_decimal_headings(isolated_env: Path) -> None:
    pdf_path = make_good_bmed_pdf(isolated_env / "good_bmed.pdf")
    doc = extract_document(pdf_path, run_ocr=False)
    comp = compress_report(doc)

    assert "intro" in comp.sections_found
    assert "activities" in comp.sections_found
    assert "results" in comp.sections_found
    assert "conclusion" in comp.sections_found
    assert "references" in comp.sections_found
    assert "infusion pumps" in comp.compressed_text.lower()


def test_turnitin_similarity_detects_copied_passages_and_ignores_boilerplate(isolated_env: Path) -> None:
    p1 = isolated_env / "student_a.pdf"
    p2 = isolated_env / "student_b.pdf"
    shared_para = (
        "During week three we calibrated the infusion pumps using a digital flow analyzer "
        "and verified that occlusion alarm thresholds stayed within manufacturer safety limits."
    )
    for path, unique_intro in [
        (p1, "Student A performed preventive checks on anaesthetic machines in theatre one."),
        (p2, "Student B audited ultrasound probes in the maternity radiology suite."),
    ]:
        d = fitz.open()
        pg = d.new_page()
        pg.insert_text(
            (72, 80),
            "KWAME NKRUMAH UNIVERSITY OF SCIENCE AND TECHNOLOGY\n"
            "COLLEGE OF ENGINEERING\n\n"
            f"{unique_intro}\n\n{shared_para}\n",
            fontsize=11,
        )
        d.save(str(path))
        d.close()

    doc_a = extract_document(p1, run_ocr=False)
    doc_b = extract_document(p2, run_ocr=False)

    sim = analyze_report_similarities(
        {"id": 1, "file_path": str(p1), "file_hash": "ha", "student_name": "Student A", "filename": "a.pdf", "updated_at": "1"},
        [
            {"id": 1, "file_path": str(p1), "file_hash": "ha", "student_name": "Student A", "filename": "a.pdf", "plagiarism_body": doc_a.full_text, "updated_at": "1"},
            {"id": 2, "file_path": str(p2), "file_hash": "hb", "student_name": "Student B", "filename": "b.pdf", "plagiarism_body": doc_b.full_text, "updated_at": "1"},
        ],
        target_doc=doc_a,
    )

    assert sim["total_matched_passages"] >= 1
    assert sim["pages_with_matches"] == [1]
    assert sim["sources"][0]["student_name"] == "Student B"
    # Verify KNUST boilerplate is NOT highlighted
    matched_texts = " ".join(m["text"].lower() for m in sim["matches_by_page"]["1"])
    assert "infusion pumps" in matched_texts
    assert "kwame nkrumah university" not in matched_texts

    # Verify drawing translucent highlights modifies rendered PDF PNG pixels
    d1 = fitz.open(str(p1))
    before = d1[0].get_pixmap(dpi=120).tobytes("png")
    _draw_similarity_highlights(d1[0], sim["matches_by_page"]["1"])
    after = d1[0].get_pixmap(dpi=120).tobytes("png")
    d1.close()
    assert before != after
