"""Tests for FreeTierAIRouter: JSON repair, safeguard ceilings, clamping, and multi-provider failover."""

from __future__ import annotations

import json
from typing import Any

import httpx
import pytest

from app.deterministic import DeterministicReport
from app.llm_router import FreeTierAIRouter, NoProvidersConfiguredError


def _valid_ai_payload(**overrides: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "student_details": {
            "student_name": "Kwame Mensah",
            "index_number": "7284512",
            "reference_number": "20945120",
            "programme": "BSc. Biomedical Engineering",
            "company_name": "KATH",
            "academic_year": "2025/2026",
            "training_period": "Sept - Oct 2026",
        },
        "internship_mode": "in_person",
        "safeguard_caps": {
            "activities_table_summary_cap": False,
            "results_rehash_cap": False,
            "swap_test_ai_padding": False,
            "ai_generated_document": False,
            "logbook_contradiction_found": False,
        },
        "examiner_checklist": {
            "narrative_vs_table": {"status": "Pass", "note": "Strong narrative prose."},
            "mechanism_verification": {"status": "Pass", "note": "Clear troubleshooting steps."},
            "generic_ai_padding": {"status": "Pass", "note": "Authentic site specifics."},
            "logbook_appraisal_audit": {"status": "Pass", "note": "Both forms attached."},
            "visual_ieee_citation": {"status": "Pass", "note": "IEEE 1:1 matched."},
        },
        "scores": {
            "content_title": 4.5,
            "content_intro": 8.5,
            "content_activities": 25.0,
            "content_results": 17.0,
            "organisation": 13.0,
            "expression": 8.5,
            "mechanical_accuracy": 4.5,
            "conclusion": 2.5,
            "reference": 2.0,
        },
        "justifications": {k: "Solid evidence for examiner." for k in (
            "content_title", "content_intro", "content_activities", "content_results",
            "organisation", "expression", "mechanical_accuracy", "conclusion", "reference",
        )},
        "ai_content_assessment": "Low - Authentic site voice.",
        "overall_remarks": "Strong BMED report; examiner may confirm log sheet signatures.",
    }
    base.update(overrides)
    return base


def test_parse_json_repairs_trailing_commas_and_markdown_fences() -> None:
    malformed = '```json\n{"scores": {"content_title": 4.5,}, "overall_remarks": "Good",}\n```'
    parsed = FreeTierAIRouter._parse_json_response(malformed)
    assert parsed["scores"]["content_title"] == 4.5
    assert parsed["overall_remarks"] == "Good"


def test_validate_enforces_hard_safeguard_ceilings_and_clamping() -> None:
    payload = _valid_ai_payload(
        safeguard_caps={
            "activities_table_summary_cap": True,
            "results_rehash_cap": True,
            "swap_test_ai_padding": False,
            "ai_generated_document": True,
            "logbook_contradiction_found": False,
        },
        scores={
            "content_title": 99.0,  # exceeds max 5.0
            "content_intro": -3.0,  # below min 0.0
            "content_activities": 26.0,  # must be capped at 13.5
            "content_results": 16.0,  # must be capped at 7.5
            "organisation": 12.0,
            "expression": 9.0,  # must be capped at 4.0 due to ai_generated_document
            "mechanical_accuracy": 4.0,
            "conclusion": 2.5,
            "reference": 2.0,
        },
    )
    _, _, caps, _, scores, _, _, _ = FreeTierAIRouter._validate_and_clamp(payload)
    assert caps["ai_generated_document"] is True
    assert scores["content_title"] == 5.0
    assert scores["content_intro"] == 0.0
    assert scores["content_activities"] == 13.5
    assert scores["content_results"] == 7.5
    assert scores["expression"] == 4.0


@pytest.mark.asyncio
async def test_router_raises_when_no_keys_configured(isolated_env) -> None:
    r = FreeTierAIRouter()
    with pytest.raises(NoProvidersConfiguredError):
        await r.grade_report("digest", DeterministicReport(), {"max_similarity": 0.0}, key_overrides={})


@pytest.mark.asyncio
async def test_router_fails_over_from_gemini_503_to_groq(isolated_env, monkeypatch: pytest.MonkeyPatch) -> None:
    r = FreeTierAIRouter()
    calls: list[str] = []

    async def fake_post(self: httpx.AsyncClient, url: str, *args: Any, **kwargs: Any) -> httpx.Response:
        calls.append(url)
        req = httpx.Request("POST", url)
        if "generativelanguage.googleapis.com" in url:
            return httpx.Response(503, json={"error": {"message": "high demand"}}, request=req)
        if "api.groq.com" in url:
            body = {
                "choices": [{"message": {"content": json.dumps(_valid_ai_payload())}}],
                "usage": {"prompt_tokens": 1200, "completion_tokens": 350},
            }
            return httpx.Response(200, json=body, request=req)
        raise AssertionError(f"Unexpected URL: {url}")

    monkeypatch.setattr(httpx.AsyncClient, "post", fake_post)
    res = await r.grade_report(
        "compressed report text",
        DeterministicReport(),
        {"max_similarity": 5.0},
        key_overrides={"gemini_api_key": "fake-gem", "groq_api_key": "fake-groq"},
    )
    assert res.provider == "groq"
    assert res.total_tokens == 1550
    assert any("generativelanguage.googleapis.com" in u for u in calls)
    assert any("api.groq.com" in u for u in calls)
