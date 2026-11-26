"""Token-Saving Section Router & Condenser for Internship Reports.

Reduces LLM input tokens by 70-90% by:
1. Stripping non-gradable boilerplate (TOC, List of Figures/Tables, Declaration,
   Acknowledgements, Appendices, OCR-scanned logbook/appraisal pages, repeated headers).
2. Segmenting the report into KNUST C.O.E.MA rubric sections (Title, Intro/Background,
   Weekly Activities, Results & Observations, Conclusion, References).
3. Applying smart per-section character budgets that preserve Week 1..8 boundaries
   and high-signal technical sentences.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.config import settings
from app.extractor import ExtractedDocument

# Heading patterns for KNUST internship reports
SECTION_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (
        "boilerplate",
        re.compile(
            r"^(?:TABLE\s+OF\s+CONTENTS|LIST\s+OF\s+(?:FIGURES|TABLES|ABBREVIATIONS|ACRONYMS)|"
            r"DECLARATION|DEDICATION|ACKNOWLEDGEMENT[S]?|ABSTRACT|EXECUTIVE\s+SUMMARY)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "intro",
        re.compile(
            r"^(?:CHAPTER\s*(?:1|ONE)\b.*|1(?:\.\d+)*\.?\s+(?:INTRODUCTION|BACKGROUND)\b|"
            r"INTRODUCTION(?:\s+AND\s+BACKGROUND)?|BACKGROUND\s+OF\s+THE\s+STUDY|"
            r"OBJECTIVES\s+OF\s+THE\s+(?:TRAINING|INTERNSHIP|COURSE))\b",
            re.IGNORECASE,
        ),
    ),
    (
        "activities",
        re.compile(
            r"^(?:CHAPTER\s*(?:2|3|TWO|THREE)\b.*(?:ACTIVIT|TRAINING|WORK|DUTIES|EXPERIENCE|WEEK|ROTATION|HOSPITAL|FACILITY)|"
            r"(?:2|3)(?:\.\d+)*\.?\s+(?:DETAIL(?:ED)?\s+)?(?:INTERNSHIP\s+)?(?:ACTIVITIES|WEEKS?|TRAINING|WORK\s+DONE|EXPERIENCE|DUTIES|ROTATIONS?|TASKS?|OPERATIONS?)|"
            r"WEEKLY\s+(?:ACTIVITIES|REPORT|LOG|SUMMARY|TASKS?|SCHEDULE)|"
            r"INTERNSHIP\s+(?:WEEKS?|ACTIVITIES|EXPERIENCE|DUTIES)|"
            r"WORK\s+EXPERIENCE|TRAINING\s+ACTIVITIES|DUTIES\s+PERFORMED)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "results",
        re.compile(
            r"^(?:CHAPTER\s*(?:3|4|THREE|FOUR)\b.*(?:RESULT|OBSERVATION|FINDING|DISCUSSION|CHALLENGE|SKILL|KNOWLEDGE|LESSON|OUTCOME)|"
            r"(?:3|4)(?:\.\d+)*\.?\s+(?:RESULTS?(?:\s+AND\s+OBSERVATIONS?)?|OBSERVATIONS?|FINDINGS?|(?:KNOWLEDGE\s+AND\s+)?SKILLS?(?:SET)?\s+(?:ACQUIRED|GAINED|LEARNT|DEVELOPED)|CHALLENGES?(?:\s+AND\s+SOLUTIONS?)?|LESSONS?\s+LEARNT|OUTCOMES?|DISCUSSION))\b",
            re.IGNORECASE,
        ),
    ),
    (
        "conclusion",
        re.compile(
            r"^(?:CHAPTER\s*(?:4|5|6|FOUR|FIVE|SIX)\b.*(?:CONCLUSION|RECOMMENDATION)|"
            r"(?:4|5|6)(?:\.\d+)*\.?\s+(?:CONCLUSION[S]?(?:\s+AND\s+RECOMMENDATIONS?)?|RECOMMENDATIONS?))\b",
            re.IGNORECASE,
        ),
    ),
    (
        "references",
        re.compile(
            r"^(?:CHAPTER\s*(?:\d+|FIVE|SIX|SEVEN)\s*[:.\-–]?\s*|\d+(?:\.\d+)*\.?\s+)?(?:REFERENCES?|BIBLIOGRAPHY|WORKS\s+CITED)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "appendix",
        re.compile(
            r"^(?:\d+(?:\.\d+)*\.?\s+)?(?:APPENDIX|APPENDICES|LOG[\s\-]?IN\s+SHEET|VACATION\s+TRAINING\s+LOG|APPRAISAL\s+FORM|SUPERVISOR'?S?\s+APPRAISAL)\b",
            re.IGNORECASE,
        ),
    ),
]


@dataclass
class CompressedReport:
    compressed_text: str
    raw_tokens_est: int
    compressed_tokens_est: int
    token_savings_pct: float
    sections_found: list[str]
    clean_body_for_plagiarism: str


def _clean_text(raw: str) -> str:
    """Remove page dividers, OCR attachment blocks, TOC dot-leaders, and excess whitespace."""
    # Drop OCR scanned attachment chunks (already handled by deterministic.py)
    text = re.sub(r"\[OCR_[^\]]+\][\s\S]*?(?=\n--- PAGE |\Z)", "", raw)
    # Drop page markers
    text = re.sub(r"--- PAGE \d+ ---", "", text)

    cleaned_lines: list[str] = []
    for line in text.splitlines():
        s = line.strip()
        if not s:
            cleaned_lines.append("")
            continue
        # Skip standalone page numbers (e.g., "12" or "iv")
        if re.fullmatch(r"(?:\d{1,3}|[ivxlcdm]{1,5})", s, re.IGNORECASE):
            continue
        # Skip TOC lines with dot leaders
        if re.search(r"\.{4,}\s*\d+\s*$", s):
            continue
        cleaned_lines.append(s)

    joined = "\n".join(cleaned_lines)
    joined = re.sub(r"\n{3,}", "\n\n", joined)
    return joined.strip()


def _trim_preserving_boundaries(text: str, max_chars: int) -> str:
    """Trim text to max_chars while keeping the start, middle markers (e.g. Week N), and end."""
    text = text.strip()
    if len(text) <= max_chars:
        return text

    # If this section has Week headings, allocate budget evenly across weeks!
    week_splits = re.split(r"(?=(?:^|\n)\s*Week\s+(?:\d+|One|Two|Three|Four|Five|Six|Seven|Eight)\b)", text, flags=re.IGNORECASE)
    week_chunks = [w.strip() for w in week_splits if w.strip()]
    if len(week_chunks) >= 3:
        per_chunk = max(250, max_chars // len(week_chunks))
        trimmed = []
        for ch in week_chunks:
            if len(ch) <= per_chunk:
                trimmed.append(ch)
            else:
                trimmed.append(ch[: per_chunk - 12].rstrip() + " [...trimmed]")
        result = "\n\n".join(trimmed)
        return result[:max_chars]

    # Otherwise keep 70% from start + 30% from end so conclusions/summaries aren't lost
    head_len = int(max_chars * 0.70)
    tail_len = max_chars - head_len - 20
    return text[:head_len].rstrip() + "\n[...condensed...]\n" + text[-tail_len:].lstrip()


def compress_report(doc: ExtractedDocument, max_chars: int | None = None) -> CompressedReport:
    """Build a token-efficient structured digest of the internship report for LLM grading."""
    budget = max_chars or settings.max_llm_input_chars
    cleaned = _clean_text(doc.full_text)

    # Split into rubric buckets based on heading lines
    buckets: dict[str, list[str]] = {
        "cover": [],
        "intro": [],
        "activities": [],
        "results": [],
        "conclusion": [],
        "references": [],
    }
    current_bucket = "cover"

    for line in cleaned.splitlines():
        stripped = line.strip()
        if 2 <= len(stripped) <= 95:
            matched_section = None
            for sec_name, pattern in SECTION_PATTERNS:
                if pattern.match(stripped):
                    matched_section = sec_name
                    break
            if matched_section:
                current_bucket = matched_section
                if current_bucket in buckets:
                    buckets[current_bucket].append(stripped)
                continue

        if current_bucket in buckets:
            buckets[current_bucket].append(line)

    sections_found = [k for k, v in buckets.items() if len("\n".join(v).strip()) > 40]

    # Allocate strict character budgets proportional to KNUST C.O.E.MA weights
    # Total weights: Title 5%, Intro 10%, Activities 30%, Results 20%, Conclusion 3%, Refs 2%
    allocations = {
        "cover": int(budget * 0.06),
        "intro": int(budget * 0.16),
        "activities": int(budget * 0.44),
        "results": int(budget * 0.22),
        "conclusion": int(budget * 0.08),
        "references": int(budget * 0.04),
    }

    # If heading detection missed 'activities' (the 30% core section) or found < 2 core sections,
    # fall back to whole-body condensation so the AI NEVER misses the student's actual weekly work!
    core_found = [s for s in ("intro", "activities", "results", "conclusion") if s in sections_found]
    if "activities" not in sections_found or len(core_found) < 2:
        compressed_text = (
            "=== REPORT DIGEST (UNSTRUCTURED HEADINGS) ===\n"
            + _trim_preserving_boundaries(cleaned, budget)
        )
    else:
        # Redistribute unused budget from empty sections to activities/results
        unused = 0
        for sec, alloc in allocations.items():
            sec_len = len("\n".join(buckets[sec]).strip())
            if sec_len < alloc:
                unused += alloc - sec_len
        if unused > 0:
            allocations["activities"] += int(unused * 0.6)
            allocations["results"] += int(unused * 0.4)

        parts: list[str] = []
        labels = {
            "cover": "TITLE PAGE & DETAILS",
            "intro": "INTRODUCTION & BACKGROUND",
            "activities": "DETAILED INTERNSHIP ACTIVITIES",
            "results": "RESULTS & OBSERVATIONS",
            "conclusion": "CONCLUSION",
            "references": "REFERENCES (SAMPLE)",
        }
        for sec in ("cover", "intro", "activities", "results", "conclusion", "references"):
            body = "\n".join(buckets[sec]).strip()
            if body:
                parts.append(f"=== {labels[sec]} ===\n{_trim_preserving_boundaries(body, allocations[sec])}")
        compressed_text = "\n\n".join(parts)

    # Append compact OCR excerpt from scanned logbook/appraisal pages for BMED Rule 3 & 4 cross-checking
    ocr_excerpts: list[str] = []
    for p in doc.pages:
        if p.ocr_text and len(p.ocr_text.strip()) > 30:
            ocr_excerpts.append(f"[Page {p.page_number} OCR]: {p.ocr_text.strip()[:350]}")
    if ocr_excerpts:
        log_snippet = "\n".join(ocr_excerpts)[:900]
        compressed_text += f"\n\n=== SCANNED LOGBOOK / APPRAISAL OCR EXCERPT (FOR CROSS-CHECK) ===\n{log_snippet}"

    # Hard cap to guarantee token budget compliance
    if len(compressed_text) > budget + 1300:
        compressed_text = compressed_text[: budget + 1300]

    raw_tokens = max(1, doc.estimated_raw_tokens)
    comp_tokens = max(1, len(compressed_text) // 4)
    savings = max(0.0, round((1.0 - (comp_tokens / raw_tokens)) * 100.0, 1))

    # Clean body text (without cover/references) for cross-report plagiarism comparison
    plag_body = "\n".join(
        "\n".join(buckets[k]) for k in ("intro", "activities", "results", "conclusion") if buckets[k]
    ).strip()
    if len(plag_body) < 300:
        plag_body = cleaned

    return CompressedReport(
        compressed_text=compressed_text,
        raw_tokens_est=raw_tokens,
        compressed_tokens_est=comp_tokens,
        token_savings_pct=savings,
        sections_found=sections_found,
        clean_body_for_plagiarism=plag_body[:120000],
    )
