"""CLI evaluation script comparing Prompt v1 vs. Prompt v2 live on Sarvam AI."""

from __future__ import annotations

import getpass
import os
from typing import Any

from dotenv import load_dotenv

from extractor import (
    PROMPT_V1,
    SAMPLE_TRANSCRIPTS,
    call_sarvam_json,
    evaluate_analysis_checks,
    extract_with_llm,
)

EVAL_SPECS: list[dict[str, Any]] = [
    {
        "label": "BrightCart (24m)",
        "expected_buyer_terms": ["priya", "cfo"],
        "forbidden_price_terms": ["$30k/yr", "30k quoted", "$30,000"],
        "expected_price_terms": ["$45k", "$38k"],
        "expected_timeline_terms": ["20", "march"],
    },
    {
        "label": "Northstar Logistics (18m)",
        "expected_buyer_terms": ["elena", "supply chain"],
        "forbidden_price_terms": ["$25k", "$30k", "$45k", "$50k"],
        "expected_price_terms": ["not stated"],
        "expected_timeline_terms": ["tuesday", "2 week"],
    },
    {
        "label": "VeloHealth (31m)",
        "expected_buyer_terms": ["marcus", "general counsel"],
        "forbidden_price_terms": ["quoted $60k"],
        "expected_price_terms": ["$72k", "$64k"],
        "expected_timeline_terms": ["may 1", "out next week"],
    },
]


def _format_transcript(turns: list[dict[str, str]]) -> str:
    return "\n".join(f"{t['speaker']}: {t['text']}" for t in turns)


def _v1_prompt_for_eval(raw_text: str) -> str:
    return (
        f"{PROMPT_V1}\n\n"
        "Return JSON with keys: summary, decision_maker, pricing, timeline, health_score.\n\n"
        f"TRANSCRIPT:\n{raw_text}"
    )


def _v1_json_to_eval_dict(data: dict[str, Any]) -> dict[str, Any]:
    return {
        "summary": str(data.get("summary") or ""),
        "fields": [
            {"label": "Economic Decision Maker", "output": str(data.get("decision_maker") or "")},
            {"label": "Pricing & Commercials", "output": str(data.get("pricing") or "")},
            {"label": "Timeline & Blockers", "output": str(data.get("timeline") or "")},
        ],
    }


def evaluate_live_pair(raw_text: str, spec: dict[str, Any], api_key: str) -> dict[str, Any]:
    """Run both Prompt v1 and Prompt v2 on Sarvam for one transcript and score the 5 checks."""
    v1_raw = call_sarvam_json(_v1_prompt_for_eval(raw_text), api_key)
    v1_dict = _v1_json_to_eval_dict(v1_raw)
    v2_analysis = extract_with_llm(raw_text, "Sarvam", api_key)

    v1_checks = evaluate_analysis_checks(
        None,
        expected_buyer_terms=spec["expected_buyer_terms"],
        forbidden_price_terms=spec["forbidden_price_terms"],
        expected_price_terms=spec["expected_price_terms"],
        expected_timeline_terms=spec["expected_timeline_terms"],
        v1_output=v1_dict,
    )
    v2_checks = evaluate_analysis_checks(
        v2_analysis,
        expected_buyer_terms=spec["expected_buyer_terms"],
        forbidden_price_terms=spec["forbidden_price_terms"],
        expected_price_terms=spec["expected_price_terms"],
        expected_timeline_terms=spec["expected_timeline_terms"],
    )
    return {
        "call": spec["label"],
        "v1_fields": v1_dict["fields"],
        "v2_signals": v2_analysis.signals,
        "v1_checks": v1_checks,
        "v2_checks": v2_checks,
        "v1_score": sum(v1_checks.values()),
        "v2_score": sum(v2_checks.values()),
    }


def main() -> None:
    load_dotenv()
    api_key = os.environ.get("SARVAM_API_KEY", "").strip()
    if not api_key:
        api_key = getpass.getpass("Enter Sarvam API Key (input hidden): ").strip()
    if not api_key:
        raise SystemExit("SARVAM_API_KEY is required.")

    v1_total = 0
    v2_total = 0
    for spec in EVAL_SPECS:
        label = spec["label"]
        raw_text = _format_transcript(SAMPLE_TRANSCRIPTS[label]["transcript"])
        print(f"\n=== {label} ===")
        res = evaluate_live_pair(raw_text, spec, api_key)
        v1_total += res["v1_score"]
        v2_total += res["v2_score"]

        print("\n[Prompt v1 Output]")
        for f in res["v1_fields"]:
            print(f"  - {f['label']}: {f['output']}")

        print("\n[Prompt v2 Output (Evidence-Grounded)]")
        for s in res["v2_signals"]:
            quote_flag = "VERIFIED" if s.evidence_verified else "UNVERIFIED"
            print(f"  - {s.title}: {s.detected} [{quote_flag}: \"{s.evidence}\"]")

        print(f"\nScore -> Prompt v1: {res['v1_score']}/5 | Prompt v2: {res['v2_score']}/5")
        for check in res["v2_checks"]:
            c1 = "PASS" if res["v1_checks"][check] else "FAIL"
            c2 = "PASS" if res["v2_checks"][check] else "FAIL"
            print(f"  {check:55s} v1={c1:4s}  v2={c2:4s}")

    max_score = 5 * len(EVAL_SPECS)
    print(f"\n=== TOTAL ACROSS {len(EVAL_SPECS)} TRANSCRIPTS ===")
    print(f"Prompt v1: {v1_total}/{max_score} | Prompt v2: {v2_total}/{max_score}")


if __name__ == "__main__":
    main()
